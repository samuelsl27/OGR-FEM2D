# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.216 (spec 042, part D) — what an XFEM joint goes with, and the excess of
the pore water inside a joint.

Invariants protected:

* **the excess inside the joints** (D26; de Borst 2017, Eqs. 31, 47 and 48, p.
  13): the law of a joint between coupled elements acts on the effective
  traction. Case 102, a block that slides on a joint: the load added at once
  goes to the water and the plateau is c + sigma0' tan phi; once it is out,
  c + (sigma0' + q) tan phi; with a joint the mesh follows and an XFEM one,
  with and without the water of the stage. With dilatancy and no time the
  water that fills the joint as it opens comes out of the ground beside it
  (Eq. 64, its last term): the volume of the whole does not change. An excess
  kept by an element that is no longer coupled stays inside the joint too;
* **a thermal strain** (D24): a free body that is heated with a linear
  temperature stretches with no stress and its joint carries nothing; the
  points of a cut element take the temperature of their own place;
* **the dynamic sides a joint crosses** (D25): with the joint not installed, the
  absorbing side, the wave that comes in and the traction are those of the
  mesh without it, to rounding; with it in, the dampers of the parts of a side
  add up to those of the side and their pieces move apart. A free field on a
  side that is cut is still refused;
* **infinite elements** (D23): the joint inside the model, not installed, is the
  mesh without it, and one that stiffens comes closer to it; one that reaches the
  infinite boundary is refused;
* Rust = the reference.
"""
from __future__ import annotations

import math
import sys
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import _cases_042 as c42
import _xfem
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import dynamic as dn
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.initial_stress import integration_point_coordinates
from ogr_fem2d.engine.reference import dynamics as dy
from ogr_fem2d.engine.reference import joint as jt
from ogr_fem2d.engine.reference import loads
from ogr_fem2d.engine.reference.elastic import Elastic
from validacion import registro

OBLIQUE = [(-0.1, 0.13), (1.1, 0.87)]
#: crosses the base and the top, cutting their sides
UPRIGHT = [(0.33, -0.1), (0.47, 1.1)]


def _values(o, k):
    return [v[k] for vs in o.joint_values if vs is not None for v in vs]


def _rules(m):
    try:
        em.validate(m)
    except em.InputError as err:
        return {p.rule for p in err.problems}
    return set()


def _close(a, b, n, tol=1e-9):
    scale = max(abs(x) for x in b.displacement)
    assert scale > 0.0
    got = max(abs(x - y) for x, y in zip(a.displacement[:2 * n], b.displacement)) / scale
    assert got < tol, got


# ------------------------------------------------ the excess inside the joints
class TestTheExcessInsideAJoint:
    def _plateaus(self, **more):
        w = c42.WET
        t = math.tan(w["phi"])
        for conforming in (True, False):
            outs = list(analysis.run(c42.block_102(conforming, **more), RUST))
            want = [(w["stress"], 0.0, w["added"]),
                    (w["stress"], w["cohesion"] + w["stress"] * t, w["added"]),
                    (w["stress"] + w["added"], None, 0.0),
                    (w["stress"] + w["added"], w["cohesion"]
                     + (w["stress"] + w["added"]) * t, 0.0)]
            for o, (sigma, tau, p) in zip(outs, want):
                assert np.allclose(_values(o, 0), -sigma, rtol=1e-6), conforming
                assert np.allclose(o.excess_nodes, p, rtol=0, atol=1e-5 * w["added"])
                if tau is not None:
                    assert np.allclose(np.abs(_values(o, 1)), tau, rtol=1e-6, atol=1e-6), conforming

    @registro.caso("102-bloque-que-desliza-sobre-una-junta-con-agua")
    def test_the_two_plateaus_of_the_block(self):
        self._plateaus()
        case = c42.case("102")
        for conforming in (True, False):
            outs = list(analysis.run(c42.block_102(conforming), RUST))
            for row, o in zip(case["comparaciones"], (outs[1], outs[3])):
                err = max(abs(abs(t) / row["valor"] - 1.0) for t in _values(o, 1))
                press = max(abs(-s / row["sigma_n_efectiva"] - 1.0) for s in _values(o, 0))
                registro.mide(conforme=conforming, magnitud=row["magnitud"], error=max(err, press))
                assert max(err, press) <= case["tolerancia_relativa"]

    def test_an_elastic_joint_holds_it_too(self):
        # v0.0.218 (pending 042-01): an elastic joint and one that does not
        # reach its strength are the same joint; until then the first took the
        # total traction
        for conforming in (True, False):
            m = c42.block_102(conforming, criterion=jt.ELASTIC)
            o = list(analysis.run(m, RUST))[0]
            assert np.allclose(_values(o, 0), -c42.WET["stress"], rtol=1e-6), conforming
            strong = replace(m, joint_laws=tuple(replace(
                x, criterion=jt.MOHR_COULOMB, cohesion=1e6, phi=0.5) for x in m.joint_laws))
            for a, b in zip(analysis.run(m, RUST), analysis.run(strong, RUST)):
                for k in (0, 1, 2):
                    assert np.allclose(_values(a, k), _values(b, k), rtol=1e-9, atol=1e-9)

    def test_with_the_water_of_the_stage_too(self):
        self._plateaus(water=50.0)

    def test_the_water_of_a_joint_that_opens_comes_out_of_the_ground(self):
        for conforming in (True, False):
            m = c42.block_102(conforming, psi=math.radians(5.0))
            o = list(analysis.run(replace(m, stages=m.stages[:2]), RUST))[-1]
            opening = min(_values(o, 2))
            assert opening > 5e-4                       # it opens as it slips
            assert max(_values(o, 0)) < -c42.WET["stress"] * 1.2        # and is pressed more
            v, out = o.displacement, 0.0
            for el in m.elements:
                for k in range(3):
                    a, b, c = el[k], el[(k + 1) % 3], el[3 + k]
                    if m.nodes[a][1] == m.nodes[b][1] == 1.0:
                        out += abs(m.nodes[a][0] - m.nodes[b][0]) * (
                            v[2 * a + 1] + v[2 * b + 1] + 4.0 * v[2 * c + 1]) / 6.0
            # no water in or out and no strain in x: the top, on the whole, does not move
            assert abs(out) < 1e-9 * opening, out

    def test_an_excess_that_is_kept_stays_in_the_joint(self):
        # the ground stops being coupled: the excess it had is part of its water
        m = c42.block_102(True)
        dry = replace(m.materials[0], undrained=False)
        m = replace(m, materials=(m.materials[0], dry), stages=(
            m.stages[0], replace(m.stages[1], element_material=(1,) * len(m.elements))))
        for x in (m, self._as_xfem(m)):
            o = list(analysis.run(x, RUST))[-1]
            t = math.tan(c42.WET["phi"])
            assert np.allclose(_values(o, 0), -c42.WET["stress"], rtol=1e-6)
            assert np.allclose(np.abs(_values(o, 1)), 5.0 + 100.0 * t, rtol=1e-6)

    @staticmethod
    def _as_xfem(m):
        x = c42.block_102(False)
        return replace(x, materials=m.materials, stages=(
            x.stages[0], replace(x.stages[1], element_material=(1,) * len(x.elements))))

    def test_the_reference_is_rust(self):
        m = c42.block_102(False)
        m = replace(m, stages=m.stages[:2])
        for a, b in zip(analysis.run(m), analysis.run(m, RUST)):
            assert np.allclose(_values(a, 1), _values(b, 1), rtol=1e-9, atol=1e-9)


# ------------------------------------------------------------ the thermal strain
class TestAThermalStrain:
    def test_a_free_body_stretches_with_no_stress(self):
        # T linear: eps = a + b y in the plane with u_x = eps x and
        # u_y = a y + b (y^2 - x^2) / 2: compatible, so free of stress but out
        # of the plane (Jaeger et al. 2007, Sec. 7.8)
        nu, a, b = 0.25, 1e-3, 2e-3
        for npe, slope in ((3, 0.0), (6, b)):
            s = _xfem.square([OBLIQUE], npe)
            assert s.ex.cut_elements
            m = _xfem.patch(s, p=0.0, nu=nu)
            xy = integration_point_coordinates(m)
            eps = tuple(a + slope * y for _x, y in xy)
            free = lambda x, y: ((1 + nu) * (a + slope * y) * x,            # noqa: E731
                                 (1 + nu) * (a * y + slope * (y * y - x * x) / 2.0))
            base = [n for n, q in enumerate(m.nodes) if q[1] == 0.0]
            st = replace(m.stages[0], thermal_strains=eps, restraints=(), imposed=tuple(
                em.ImposedDisplacement(n, k, free(*m.nodes[n])[k]) for n in base for k in (0, 1)))
            m = replace(m, stages=(st,))
            assert not _rules(m)
            for variant in ({}, {"variant": RUST}):
                o = list(analysis.run(m, **variant))[0]
                want = [v for q in m.nodes for v in free(*q)]
                assert np.allclose(o.displacement, want, rtol=0, atol=1e-10), npe
                assert max(abs(v) for v in _values(o, 0) + _values(o, 1)) < 1e-7
                sz = np.array([x[2] for x in o.stresses])
                assert np.allclose(sz, -1000.0 * np.array(eps), rtol=1e-8)
                assert max(abs(x[k]) for x in o.stresses for k in (0, 1, 3)) < 1e-7

    def test_the_points_of_a_cut_element_take_the_temperature_of_their_place(self):
        from test_xfem_heat_v0173 import _xfem_column
        from ogr_fem2d.model import model as md
        from ogr_fem2d.model import thermal as mt
        from ogr_fem2d.model import translate
        m = _xfem_column(2.55)
        alpha = 1e-5
        m = replace(m, stages=(md.Stage("1", "Columna"), md.Stage("2", "Caliente")),
                    assignments=tuple(replace(x, excavated=(False, False)) for x in m.assignments),
                    joints=tuple(replace(j, installed=(True, True), slips=(True, True))
                                 for j in m.joints),
                    thermal_conditions=tuple(replace(
                        c, active=(True, True), values=c.values * 2) for c in m.thermal_conditions),
                    materials=tuple(replace(x, thermal=replace(x.thermal, expansion=alpha))
                                    for x in m.materials))
        ctx = translate.context(m)
        engine = translate.to_engine(m)
        heights = np.array(ctx.mesh.nodes)[:, 1]
        none = np.zeros(0)
        heat = [mt.StageThermal(k, SimpleNamespace(converged=True), t, none, none, none, none)
                for k, t in enumerate((0.0 * heights, 3.0 * heights))]
        out = mt.with_strains(m, engine, heat, ctx)
        xy = integration_point_coordinates(engine)
        assert engine.cut_elements and len(xy) == engine.n_points
        assert np.allclose(out.stages[1].thermal_strains, [alpha * 3.0 * y for _x, y in xy],
                           rtol=1e-9)


# ------------------------------------------------------------- the dynamic sides
GROUND = em.Material(Elastic(1000.0, 0.25), 0.0, inertia=20.0)
PULSE = dy.TimeFunction(points=((0.0, 0.0), (0.02, 1.0), (0.05, 0.0)))


def _moving(s, **patch):
    """The square on an absorbing base with a wave that comes in through it and
    a traction on its top, both on sides the joint crosses."""
    m = _xfem.patch(s, p=0.0, **patch)
    base = _xfem.sides_on(s, lambda q: abs(q[1]) < 1e-12)
    top = _xfem.sides_on(s, lambda q: abs(q[1] - 1.0) < 1e-12)
    d = dn.Dynamic(
        0.05, absorbing=tuple(dn.AbsorbingSide(e, k) for e, k, *_r in base),
        inputs=tuple(dn.WaveInput(e, k, (0.1, 0.05), dy.VELOCITY, PULSE) for e, k, *_r in base),
        side_forces=tuple(dn.SideForce(e, k, (0.0, -10.0), (3.0, -20.0), PULSE)
                          for e, k, *_r in top))
    return replace(m, materials=(GROUND,), stages=(
        replace(m.stages[0], restraints=(), edge_loads=(), steps=10, dynamic=d),))


class TestTheDynamicSides:
    def test_not_installed_it_is_the_mesh_without_it(self):
        for npe in (3, 6):
            s, plain = _xfem.square([UPRIGHT], npe), _xfem.square([], npe)
            m = _moving(s, xfem_active=(False,))
            cut = {c.element for c in s.ex.cut_elements}
            d = m.stages[0].dynamic
            assert cut & {a.element for a in d.absorbing} and cut & {f.element
                                                                     for f in d.side_forces}
            a, b = list(analysis.run(m))[0], list(analysis.run(_moving(plain)))[0]
            _close(a, b, len(plain.nodes))

    def test_installed_its_two_sides_part(self):
        # a very stiff joint comes close to the mesh without it; a soft one does not
        for npe in (3, 6):
            s, plain = _xfem.square([UPRIGHT], npe), _xfem.square([], npe)
            b = list(analysis.run(_moving(plain)))[0]
            gaps = []
            for k in (1e2, 1e5, 1e7):
                a = list(analysis.run(_moving(s, kn=k, ks=k)))[0]
                scale = max(abs(x) for x in b.displacement)
                gaps.append(max(abs(x - y) for x, y in zip(
                    a.displacement[:2 * len(plain.nodes)], b.displacement)) / scale)
            assert gaps[0] > gaps[1] > gaps[2] and gaps[2] < 0.05 < gaps[0], (npe, gaps)

    def test_the_parts_of_a_side_make_the_side(self):
        for npe in (3, 6):
            s = _xfem.square([UPRIGHT], npe)
            m = _xfem.patch(s)
            crossed = 0
            for e, k, *_r in _xfem.sides_on(s, lambda q: abs(q[1]) < 1e-12):
                if m.cut(e) is None:
                    continue
                parts = analysis.cut_side(m, e, k)
                crossed += len(parts) == 2
                assert parts[0][1] == 0.0 and parts[-1][2] == 1.0
                xy = [s.nodes[s.elements[e][n]] for n in loads.side_nodes(npe, k)]
                whole = dy.side_matrix(xy, 7.0, 3.0)
                added = sum(dy.side_matrix(xy, 7.0, 3.0, False, s0, s1) for _n, s0, s1 in parts)
                assert np.allclose(added, whole, rtol=1e-12)
            assert crossed == 1

    def test_a_free_field_on_a_cut_side_is_refused(self):
        s = _xfem.square([OBLIQUE], 3)
        m = _xfem.patch(s)
        right = [(e, k) for e, k, *_r in _xfem.sides_on(s, lambda q: abs(q[0] - 1.0) < 1e-12)]
        d = dn.Dynamic(0.05, free_fields=(dn.FreeField(tuple(right)),))
        assert "xfem" in _rules(replace(m, materials=(GROUND,), stages=(
            replace(m.stages[0], dynamic=d),)))


# ---------------------------------------------------------- the infinite elements
def _far(s, **patch):
    """The square with its four sides infinite and its base loads at the points
    of its top half: a force on a node inside."""
    m = _xfem.patch(s, p=0.0, **patch)
    outer = _xfem.sides_on(s, lambda q: min(q[0], q[1], 1.0 - q[0], 1.0 - q[1]) < 1e-12)
    outer = [x for x in outer if min(abs(p - q) for p, q in zip(s.nodes[x[2]],
                                                               s.nodes[x[3]])) < 1e-12]
    sides = tuple(em.Infinite((a, b) + ((mid,) if mid is not None else ()), e)
                  for e, _k, a, b, mid in outer)
    at = min(range(len(s.nodes)), key=lambda n: math.dist(s.nodes[n], (0.4, 0.8)))
    return replace(m, infinites=sides, infinite_pole=(0.5, 0.5), stages=(replace(
        m.stages[0], restraints=(), edge_loads=(), nodal_loads=(em.NodalLoad(at, 5.0, -10.0),)),))


class TestWithInfiniteElements:
    INSIDE = [(0.33, 0.27), (0.71, 0.66)]

    def test_inside_the_model(self):
        for npe in (3, 6):
            s, plain = _xfem.square([self.INSIDE], npe), _xfem.square([], npe)
            assert s.ex.cut_elements and s.ex.segments
            b = list(analysis.run(_far(plain)))[0]
            n = len(plain.nodes)
            _close(list(analysis.run(_far(s, xfem_active=(False,))))[0], b, n)
            gaps = []
            for k in (1e2, 1e4, 1e6):
                a = list(analysis.run(_far(s, kn=k, ks=k)))[0]
                gaps.append(max(abs(x - y) for x, y in zip(a.displacement[:2 * n],
                                                           b.displacement)))
            assert gaps[0] > gaps[1] > gaps[2], (npe, gaps)

    def test_one_that_reaches_the_infinite_boundary_is_refused(self):
        assert "xfem" in _rules(_far(_xfem.square([OBLIQUE], 3)))
        assert not _rules(_far(_xfem.square([self.INSIDE], 3)))
