# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.170 (spec 036, part A: T2 to T5) — the water inside the joints, and the
XFEM joints with water, consolidation and dynamics, in the engine.

Invariants protected:

* **the water inside a joint** (D2; de Borst 2017, Sec. 3.1, Eq. 48): with a
  uniform pore pressure a block crossed by a joint (conforming, or XFEM
  oblique, in X, with three- and six-node triangles) does not move and the
  tractions of the joint are those without water: the force of the water of
  the joint cancels what the elements' own leaves on its faces. Without
  that force (taken out on purpose) the joint closes: the test has teeth;
* **the hydrostatic water with six-node triangles**: a weightless skeleton
  saturated with gamma_sat = 2 gamma_w under a hydrostatic p, the joint
  horizontal across the elements: sigma'_n of the joint = -gamma' (top - y)
  at every point (the effective vertical stress), exact;
* **the XFEM joint along the sides is the conforming joint** with water, in
  a consolidation and in a dynamic stage, to rounding (the copies of both
  are the same nodes);
* **an XFEM joint not installed is the mesh without it** in a consolidation
  (the excess of the copies, one) and in a dynamic stage (the masses of the
  parts make the element's), with the elements cut;
* **the mass of the parts** (D6; Wells 2001, Eq. 5.23): the parts of a cut
  element add up to the mass of the element, consistent and lumped;
* the rules: a plastic XFEM joint next to a coupled element, and a dynamic
  boundary on a side of a cut element, are refused; Rust = the reference.
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np

import _xfem
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import dynamic as dn
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.initial_stress import integration_point_coordinates
from ogr_fem2d.engine.mesh_structured import rectangle
from ogr_fem2d.engine.reference import dynamics as dy
from ogr_fem2d.engine.reference import joint as jt
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.mesh.joints import JointChain, split

OBLIQUE = [(-0.1, 0.13), (1.1, 0.87)]
FALLING = [(-0.1, 0.93), (1.1, 0.23)]
ACROSS = [(-0.1, 0.5), (1.1, 0.5)]
U = 50.0


def _wet(m: em.EngineModel, p, weights=None) -> em.EngineModel:
    """``m`` with the pore pressure p (a number, or a function of (x, y)) at
    every point of its stages, and their unit weights."""
    xy = integration_point_coordinates(m)
    values = tuple(float(p(x, y)) if callable(p) else float(p) for x, y in xy)
    more = {} if weights is None else {"unit_weights": (float(weights),) * m.n_points}
    return replace(m, stages=tuple(replace(s, pore_pressures=values, **more) for s in m.stages))


def _conforming(npe: int, y: float = 0.4, **patch):
    """(the XFEM patch with a horizontal joint at y along the sides, the same
    with the joint of spec 015 that the mesh follows, its nodes' origin)."""
    xs = [i / 5 for i in range(6)]
    raw = rectangle(xs, xs, npe, "alternate")
    chain = sorted((n for n, (x, yy) in enumerate(raw.nodes)
                    if abs(yy - y) < 1e-12 and any(abs(x - v) < 1e-12 for v in xs)),
                   key=lambda n: raw.nodes[n][0])
    sp = split(raw.nodes, raw.elements, [JointChain(tuple(chain), True, True)])
    s = _xfem.square([[(-0.1, y), (1.1, y)]], npe)
    x_model = _xfem.patch(s, **patch)
    origin = list(range(len(raw.nodes))) + [None] * (len(sp.nodes) - len(raw.nodes))
    for n, cs in sp.copies.items():
        for c in cs:
            origin[c] = n
    held = {}
    for r in x_model.stages[0].restraints:
        o = s.en.origin[r.node]
        for c in (o, *sp.copies.get(o, ())):
            held[c] = em.Restraint(c, r.x, r.y)
    c_stages = tuple(replace(st, restraints=tuple(held.values()), xfem_active=None)
                     for st in x_model.stages)
    c_model = em.EngineModel(em.PLANE_STRAIN, tuple(sp.nodes), tuple(sp.elements),
                             x_model.materials, x_model.element_material, c_stages,
                             joint_laws=x_model.joint_laws,
                             joints=tuple(em.Joint(j.minus, j.plus, j.elements, 0, 0)
                                          for j in sp.joints))
    return x_model, c_model, s, sp, origin


def _groups(values, origin, width=2, digits=9):
    out: dict[int, list] = {}
    for n, o in enumerate(origin):
        out.setdefault(o, []).append(tuple(round(values[width * n + c], digits)
                                           for c in range(width)))
    return {k: sorted(v, key=lambda t: tuple(round(x, 6) for x in t)) for k, v in out.items()}


def _same_groups(a, origin_a, b, origin_b, width, tol):
    """The values of every node and its copies, sorted, equal within tol."""
    ga, gb = _groups(a, origin_a, width, 15), _groups(b, origin_b, width, 15)
    assert ga.keys() == gb.keys()
    for k in ga:
        assert len(ga[k]) == len(gb[k]), k
        assert np.allclose(np.array(ga[k]), np.array(gb[k]), rtol=0, atol=tol), (k, ga[k], gb[k])


def _outer_water(m: em.EngineModel, s, p) -> em.EngineModel:
    """``m`` with the water outside on its four sides, the pressure p (a
    number or a function of (x, y)) as edge loads normal to them: the body
    is under water."""
    at = (lambda x, y: float(p(x, y))) if callable(p) else (lambda x, y: float(p))
    edges = []
    for e, k, a, b, _mid in _xfem.sides_on(s, lambda q: min(q[0], q[1], 1.0 - q[0],
                                                           1.0 - q[1]) < 1e-12):
        (xa, ya), (xb, yb) = s.nodes[a], s.nodes[b]
        if not (abs(xa - xb) < 1e-12 and min(xa, 1.0 - xa) < 1e-12
                or abs(ya - yb) < 1e-12 and min(ya, 1.0 - ya) < 1e-12):
            continue
        edges.append(em.EdgeLoad(e, k, (-at(xa, ya), 0.0), (-at(xb, yb), 0.0), True))
    return replace(m, stages=tuple(replace(st, edge_loads=st.edge_loads + tuple(edges))
                                   for st in m.stages))


def _without_force():
    """A context that takes the force of the water of the joints out (the
    teeth of the identities), and puts it back."""
    class _Off:
        def __enter__(self):
            self.saved = analysis.joint_water_force
            analysis.joint_water_force = lambda m, i: np.zeros(2 * len(m.nodes))

        def __exit__(self, *exc):
            analysis.joint_water_force = self.saved
    return _Off()


def _patch_models(npe):
    """The patches with no load but the water outside (a body under water):
    XFEM oblique, XFEM in X, and the conforming joint (with its XFEM twin
    along the sides)."""
    out = []
    for lines in ([OBLIQUE], [OBLIQUE, FALLING]):
        s = _xfem.square(lines, npe)
        out.append(_outer_water(_xfem.patch(s, p=0.0), s, U))
    x_model, c_model, s, sp, _origin = _conforming(npe, p=0.0)
    out.append(_outer_water(x_model, s, U))
    # the conforming mesh: the same sides, its own elements (the split keeps
    # the elements and their order; only the nodes of the joint change)
    out.append(replace(c_model, stages=tuple(replace(st, edge_loads=xs.edge_loads)
                                             for st, xs in zip(c_model.stages,
                                                               out[-1].stages))))
    return out


# ----------------------------------------------------- the water in the joint
class TestTheUniformPressure:
    def test_it_moves_nothing_and_leaves_the_tractions_nought(self):
        for npe in (3, 6):
            for m in _patch_models(npe):
                wet = _wet(m, U)
                out = analysis.run(wet)[0]
                # to the rounding of the small parts of the cut elements (spec 031):
                # 1e-6 of the strain p / E of the skeleton if it took the water
                assert max(abs(x) for x in out.displacement) < 1e-6 * U / 1000.0, npe
                assert all(abs(v[0]) < 1e-6 * U and abs(v[1]) < 1e-6 * U
                           for vs in out.joint_values for v in vs), npe

    def test_without_the_force_of_the_joint_it_closes(self):
        # the teeth: the force of the elements alone presses the faces together
        for npe in (3, 6):
            for m in _patch_models(npe):
                with _without_force():
                    out = analysis.run(_wet(m, U))[0]
                assert max(abs(x) for x in out.displacement) > 1e-3 * U / 500.0, npe
                assert any(v[0] < -0.1 * U for vs in out.joint_values for v in vs), npe

    def test_under_a_load_the_joint_takes_the_effective_stress(self):
        # sigma' does not change with a uniform p: the tractions are those of the dry patch
        for npe in (3, 6):
            for line in (OBLIQUE, FALLING):
                s = _xfem.square([line], npe)
                m = _xfem.patch(s)
                dry = analysis.run(m)[0]
                wet = analysis.run(_wet(_outer_water(m, s, U), U))[0]
                assert np.allclose(wet.displacement, dry.displacement, rtol=0,
                                   atol=1e-6 * max(abs(x) for x in dry.displacement))
                for va, vb in zip(wet.joint_values, dry.joint_values):
                    for a, b in zip(va, vb):
                        assert abs(a[0] - b[0]) < 1e-5 and abs(a[1] - b[1]) < 1e-5, (npe, a, b)


class TestTheHydrostaticWater:
    def test_the_joint_takes_the_effective_vertical_stress(self):
        # the joint horizontal: an oblique one under a stress that varies takes a
        # jump that varies, and the field is no longer that of the ground alone
        gamma_w, top = 10.0, 1.0
        s = _xfem.square([ACROSS], 6)
        # nu = 0: with the base on rollers the uniaxial field is in the space
        m = _xfem.patch(s, p=0.0, kn=1e5, ks=1e5, nu=0.0)
        level = lambda x, y: gamma_w * (2.0 - y)
        wet = _wet(_outer_water(m, s, level), level, weights=2.0 * gamma_w)
        for variant in (solver.REFERENCE, RUST):
            out = analysis.run(wet, variant)[0]
            values = [v for vs in out.joint_values for v in vs]
            assert len(values) >= 10
            for v in values:
                # gamma' = gamma_sat - gamma_w = gamma_w, from the top at 1 to 0.5
                assert abs(v[0] + gamma_w * (top - 0.5)) < 1e-6 * gamma_w, v
                assert abs(v[1]) < 1e-6 * gamma_w, v
        with _without_force():
            out = analysis.run(wet)[0]
        assert any(abs(v[0] + gamma_w * (top - 0.5)) > 0.5 for vs in out.joint_values
                   for v in vs)


# ------------------------------------------------------- along the sides
class TestAlongTheSides:
    def test_with_water_it_is_the_conforming_joint(self):
        for npe in (3, 6):
            x_model, c_model, s, sp, origin = _conforming(npe)
            ramp = lambda x, y: 20.0 * (1.5 - y) + 5.0 * x
            a = analysis.run(_wet(x_model, ramp, weights=15.0))[0]
            b = analysis.run(_wet(c_model, ramp, weights=15.0))[0]
            assert _groups(a.displacement, s.en.origin) == _groups(b.displacement, origin), npe
            ta = sorted((round(v[0], 6), round(v[1], 6)) for vs in a.joint_values for v in vs)
            tb = sorted((round(v[0], 6), round(v[1], 6)) for vs in b.joint_values for v in vs)
            assert ta == tb, npe

    def test_in_a_consolidation_it_is_the_conforming_joint(self):
        soil = em.Material(Elastic(1000.0, 0.25), 0.0, permeability=(1e-3, 1e-3, 0.0),
                           undrained=True)
        x_model, c_model, s, sp, origin = _conforming(6)
        top_x = [n for n, (_x, y) in enumerate(x_model.nodes) if abs(y - 1.0) < 1e-12]
        top_c = [n for n, (_x, y) in enumerate(c_model.nodes) if abs(y - 1.0) < 1e-12]

        def coupled(m, top):
            first = m.stages[0]
            return replace(m, materials=(soil,), stages=(
                first, replace(first, duration=0.5, drained=tuple(top), steps=5)))
        a = analysis.run(coupled(x_model, top_x), RUST)
        b = analysis.run(coupled(c_model, top_c), RUST)
        for oa, ob in zip(a, b):
            scale = max(abs(x) for x in ob.displacement)
            _same_groups(oa.displacement, s.en.origin, ob.displacement, origin, 2, 1e-9 * scale)
            _same_groups(oa.excess_nodes, s.en.origin, ob.excess_nodes, origin, 1, 1e-6)
        # the joint is impermeable: below it the excess has not fallen. With a
        # joint that hardly closes: this one, as soft as half a metre of the
        # ground, gives and takes the water of its closure (v0.0.218)
        m = coupled(c_model, top_c)
        a = analysis.run(replace(m, joint_laws=tuple(
            replace(x, kn=1e7) for x in m.joint_laws)), RUST)
        assert max(a[-1].excess_nodes) > 0.99 * max(a[0].excess_nodes)

    def test_in_a_dynamic_stage_it_is_the_conforming_joint(self):
        ground = em.Material(Elastic(1000.0, 0.25), 0.0, inertia=20.0)
        for npe in (3, 6):
            x_model, c_model, s, sp, origin = _conforming(npe)

            def moving(m):
                return replace(m, materials=(ground,), stages=(
                    replace(m.stages[0], steps=10, dynamic=dn.Dynamic(0.05)),))
            a = analysis.run(moving(x_model))[0]
            b = analysis.run(moving(c_model))[0]
            assert _groups(a.displacement, s.en.origin) == _groups(b.displacement, origin), npe
            assert max(abs(x) for x in a.displacement) > 1e-3


# ------------------------------------------------ cut, the joint not installed
class TestNotInstalled:
    def test_in_a_consolidation_it_is_the_mesh_without_it(self):
        soil = em.Material(Elastic(1000.0, 0.25), 0.0, permeability=(1e-3, 1e-3, 0.0),
                           undrained=True)
        s = _xfem.square([OBLIQUE], 6)
        plain = _xfem.square([], 6)

        def coupled(m):
            top = [n for n, (_x, y) in enumerate(m.nodes) if abs(y - 1.0) < 1e-12]
            first = m.stages[0]
            return replace(m, materials=(soil,), stages=(
                first, replace(first, duration=0.5, drained=tuple(top), steps=5)))
        a = analysis.run(coupled(_xfem.patch(s, xfem_active=(False,))), RUST)
        b = analysis.run(coupled(_xfem.patch(plain)), RUST)
        assert s.en.cut
        n = len(plain.nodes)
        for oa, ob in zip(a, b):
            # two systems of different size (the copies stay): equal to the
            # rounding of the factorisation, not bit for bit (1.4e-11 here)
            scale = max(abs(x) for x in ob.displacement)
            assert max(abs(x - y) for x, y in zip(oa.displacement[:2 * n],
                                                  ob.displacement)) < 1e-10 * scale
            assert np.allclose(oa.excess_nodes[:n], ob.excess_nodes, rtol=0, atol=1e-6)
        # installed, it is impermeable: the excess differs
        c = analysis.run(coupled(_xfem.patch(s)), RUST)
        assert max(abs(x - y) for x, y in zip(c[-1].excess_nodes[:n], b[-1].excess_nodes)) > 1.0

    def test_in_a_dynamic_stage_it_is_the_mesh_without_it(self):
        ground = em.Material(Elastic(1000.0, 0.25), 0.0, inertia=20.0)
        for npe in (3, 6):
            for lumped in (False, True):
                s = _xfem.square([OBLIQUE, FALLING], npe)
                plain = _xfem.square([], npe)

                def moving(m):
                    return replace(m, materials=(ground,), stages=(
                        replace(m.stages[0], steps=10, dynamic=dn.Dynamic(0.05, lumped=lumped)),))
                a = analysis.run(moving(_xfem.patch(s, xfem_active=(False, False))))[0]
                b = analysis.run(moving(_xfem.patch(plain)))[0]
                n = len(plain.nodes)
                scale = max(abs(x) for x in b.displacement)
                if lumped:
                    # the lumped mass is scaled part by part: not the element's
                    assert max(abs(x - y) for x, y in zip(a.displacement[:2 * n],
                                                          b.displacement)) < 0.2 * scale
                    continue
                assert max(abs(x - y) for x, y in zip(a.displacement[:2 * n],
                                                      b.displacement)) < 1e-10 * scale, npe


# ---------------------------------------------------------------- the mass
class TestTheMassOfTheParts:
    def test_the_parts_make_the_element(self):
        for npe in (3, 6):
            s = _xfem.square([OBLIQUE, FALLING], npe)
            for c in s.ex.cut_elements:
                xy = [s.ex.nodes[n] for n in s.ex.elements[c.element]]
                whole = dy.element_masses(xy, [tuple(range(npe))], [2.0])[0]
                merged = np.zeros((npe, npe))
                total = 0.0
                for nodes, triangles in c.parts:
                    part = dy.part_mass(xy, triangles, 2.0)
                    merged += part             # the copies of a node at its place
                    total += dy.part_mass(xy, triangles, 2.0, lumped=True).sum()
                assert np.allclose(merged, whole, rtol=0, atol=1e-13), npe
                assert abs(total - whole.sum()) < 1e-13, npe


# ---------------------------------------------------------------- the rules
class TestTheRules:
    def _rules(self, m):
        try:
            em.validate(m)
        except em.InputError as err:
            return {p.rule for p in err.problems}
        return set()

    def test_a_plastic_xfem_joint_next_to_a_coupled_element(self):
        soil = em.Material(Elastic(1000.0, 0.25), 0.0, permeability=(1e-3, 1e-3, 0.0),
                           undrained=True)
        s = _xfem.square([OBLIQUE], 6)
        law = jt.JointLaw(500.0, 300.0, jt.MOHR_COULOMB, 1.0, 0.5)
        # refused until the v0.0.215; since spec 042 (D26) the joint holds the excess
        assert not self._rules(replace(_xfem.patch(s, law=law), materials=(soil,)))
        assert not self._rules(replace(_xfem.patch(s), materials=(soil,)))

    def test_a_dynamic_boundary_on_a_cut_element(self):
        s = _xfem.square([OBLIQUE], 6)
        m = _xfem.patch(s)
        cut = s.ex.cut_elements[0].element
        side = replace(m.stages[0], dynamic=dn.Dynamic(0.05, absorbing=(dn.AbsorbingSide(cut, 0),)))
        # refused until the v0.0.215; fine since spec 042 (D25)
        assert "xfem" not in self._rules(replace(m, stages=(side,)))
        fine = replace(m.stages[0], dynamic=dn.Dynamic(0.05))
        assert "xfem" not in self._rules(replace(m, stages=(fine,)))


class TestRust:
    def test_rust_is_the_reference_with_water(self):
        s = _xfem.square([OBLIQUE, FALLING], 6)
        m = _wet(_xfem.patch(s), lambda x, y: 30.0 * (1.2 - y), weights=12.0)
        a, b = analysis.run(m)[0], analysis.run(m, RUST)[0]
        scale = max(abs(x) for x in a.displacement)
        assert max(abs(x - y) for x, y in zip(a.displacement, b.displacement)) < 1e-7 * scale
