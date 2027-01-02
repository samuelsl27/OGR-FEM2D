# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.139 (spec 031, part A: T1 to T4) — the XFEM joints in the engine.

Invariants protected:

* **the geometry** (mesh/xfem.py; D2-D5): a joint that crosses the mesh
  gives every node whose support it cuts one copy; one that ends inside an
  element stops at the last side it crosses and the nodes of that side get
  none (Moës et al. 1999, Fig. 5; Wells 2001, Sec. 5.4.1); at a crossing in
  X the node whose support holds it gets three (Belytschko et al. 2001,
  Eq. 12); a joint along the sides of the mesh cuts no element; the weights
  of a cut element add up to 1 and its points are in it; a piece below tau
  of its support is joined (Daux et al. 2000, Eqs. 18-19), and tau moves
  the number (rule 7); what the program does with a joint near a corner, in
  test_xfem_slivers_v0191.py;
* **the patch** (identity, plan): a block under a uniform pressure with an
  elastic joint that cuts the elements obliquely (and two in X, and one
  that ends on the loaded top) gives the uniform stress and the exact
  tractions of the joint at every point, with three- and six-node
  triangles, the reference and Rust;
* **the joint along the sides is the joint of spec 015** to rounding (D4);
* **a joint not installed is the mesh without it** (D9), also when a cut
  element is excavated; a stiffer joint comes closer to the mesh without it
  (not an identity: a finding of T4);
* Rust = the reference (D11); the rules of the engine (D1).
"""
from __future__ import annotations

import math
from dataclasses import replace

import _xfem
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.mesh_structured import rectangle
from ogr_fem2d.engine.reference import joint as jt
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.mesh import xfem as xf
from ogr_fem2d.mesh.joints import JointChain, split

P = 100.0
#: lines that leave no sliver on the 5 x 5 square (the patch checks it)
OBLIQUE = [(-0.1, 0.13), (1.1, 0.87)]
FALLING = [(-0.1, 0.93), (1.1, 0.23)]
TO_THE_TOP = [(-0.1, 0.33), (0.73, 1.1)]


def _exact(line):
    """(sigma_n, tau) of a straight joint under sigma = (0, -P): n . sigma n
    and s . sigma n, s from its first vertex to its last, n to its left."""
    (x0, y0), (x1, y1) = line
    L = math.hypot(x1 - x0, y1 - y0)
    s = ((x1 - x0) / L, (y1 - y0) / L)
    n = (-s[1], s[0])
    return -P * n[1] ** 2, -P * s[1] * n[1]


def _without(s: _xfem.Square, **stage) -> em.EngineModel:
    """The same mesh and patch with no joint."""
    plain = _xfem.square([], s.npe)
    return _xfem.patch(plain, **stage)


# ----------------------------------------------------------------- geometry
class TestTheGeometry:
    def test_a_joint_across_gives_one_copy_to_every_node_whose_support_it_cuts(self):
        for npe, copies in ((3, 12), (6, 33)):
            s = _xfem.square([[(-0.1, 0.5), (1.1, 0.5)]], npe)
            # y = 0.5 is between the rows 0.4 and 0.6: the six nodes of each,
            # and with six nodes the middles of the sides that cross it and
            # of those of the two rows
            assert len(s.en.nodes) - len(s.nodes) == copies, (npe, len(s.en.nodes) - len(s.nodes))
            assert len(s.en.cut) == 10
            assert abs(s.en.represented[0] - 1.0) < 1e-8

    def test_a_tip_stops_at_the_last_side_and_its_nodes_get_no_copy(self):
        s = _xfem.square([[(-0.1, 0.5), (0.45, 0.5)]], 3)
        # the tip is inside the first element of the column 0.4 <= x <= 0.6
        assert abs(s.en.represented[0] - 0.4) < 1e-8, s.en.represented
        copied = set(s.en.copies)
        for n, (x, y) in enumerate(s.nodes):
            if abs(x - 0.4) < 1e-12:
                assert n not in copied, n            # the side the tip touches
            if x < 0.39 and abs(y - 0.4) < 1e-12:
                assert n in copied, n

    def test_a_crossing_in_x_gives_three_copies_to_the_node_whose_support_holds_it(self):
        s = _xfem.square([OBLIQUE, FALLING], 3)
        assert max(len(c) for c in s.en.copies.values()) == 3

    def test_a_joint_along_the_sides_cuts_no_element(self):
        for npe in (3, 6):
            s = _xfem.square([[(-0.1, 0.4), (1.1, 0.4)]], npe)
            assert not s.en.cut and len(s.en.segments) == 5
            assert all(sg.minus_element != sg.plus_element for sg in s.en.segments)

    def test_the_points_of_a_cut_element_are_in_it_and_weigh_one(self):
        for npe in (3, 6):
            s = _xfem.square([OBLIQUE, FALLING], npe)
            for c in s.ex.cut_elements:
                assert abs(sum(q.weight for q in c.points) - 1.0) < 1e-14
                for q in c.points:
                    assert min(q.local) > -1e-12 and abs(sum(q.local) - 1.0) < 1e-14

    def test_tau_joins_a_sliver_and_moves_the_number(self):
        line = [(-0.1, 0.4 - 1e-6), (1.1, 0.4 - 1e-6)]
        joined = _xfem.square([line], 3, tau=1e-4, near=0.0)
        kept = _xfem.square([line], 3, tau=0.0, near=0.0)
        assert joined.en.merged > 0 and kept.en.merged == 0
        assert len(kept.en.nodes) > len(joined.en.nodes)
        a = analysis.run(_xfem.patch(joined))[0]
        b = analysis.run(_xfem.patch(kept))[0]
        n = len(joined.nodes)
        assert max(abs(x - y) for x, y in zip(a.displacement[:2 * n], b.displacement[:2 * n])) > 0.0

    def test_a_joint_on_the_outer_boundary_is_refused(self):
        try:
            _xfem.square([[(-0.1, 0.0), (1.1, 0.0)]], 3)
        except xf.GeometryError as err:
            assert "outer boundary" in str(err)
        else:
            raise AssertionError("a joint along the outer boundary was laid")


# ----------------------------------------------------------------- the patch
class TestThePatch:
    def _check(self, lines):
        for npe in (3, 6):
            s = _xfem.square(lines, npe)
            assert s.en.merged == 0
            m = _xfem.patch(s)
            for variant in (None, RUST):
                out = (analysis.run(m) if variant is None else analysis.run(m, variant))[0]
                for st in out.stresses:
                    assert max(abs(st[0]), abs(st[1] + P), abs(st[3])) < 1e-7 * P, (npe, st)
                values = out.joint_values[len(m.joints):]
                assert len(values) == len(m.xfem_segments)
                for sg, vs in zip(m.xfem_segments, values):
                    sn, tau = _exact(lines[sg.joint])
                    for v in vs:
                        assert abs(v[0] - sn) < 1e-7 * P and abs(v[1] - tau) < 1e-7 * P, (npe, v)

    def test_an_oblique_joint(self):
        self._check([OBLIQUE])

    def test_two_joints_in_x(self):
        self._check([OBLIQUE, FALLING])

    def test_a_joint_that_ends_on_the_loaded_top(self):
        self._check([TO_THE_TOP])

    def test_the_self_weight_with_six_nodes(self):
        """The column confined at its sides (u = 0) on rollers (v = 0) under
        its weight, with a horizontal joint: sigma_yy = -gamma (1 - y) and
        sigma_xx = nu / (1 - nu) sigma_yy (the oedometric field), the jump a
        constant closure (tau = 0, sigma_n constant on the joint), so the
        field of each block is quadratic in y, in the space of the six-node
        triangles: exact at every point. Through the weight of the cut
        elements, on the copies of their parts."""
        from ogr_fem2d.engine.initial_stress import integration_point_coordinates
        gamma, nu = 20.0, 0.25
        s = _xfem.square([[(-0.1, 0.53), (1.1, 0.53)]], 6)
        m = _xfem.patch(s, p=0.0, unit_weight=gamma, nu=nu)
        held = {r.node: r for r in _xfem.held_on(s, lambda q: abs(q[1]) < 1e-12, False, True)}
        for r in _xfem.held_on(s, lambda q: abs(q[0]) < 1e-12 or abs(q[0] - 1.0) < 1e-12,
                               True, False):
            old = held.get(r.node)
            held[r.node] = em.Restraint(r.node, True, bool(old and old.y))
        m = replace(m, stages=(replace(m.stages[0], edge_loads=(),
                                       restraints=tuple(held.values())),))
        out = analysis.run(m)[0]
        k0 = nu / (1 - nu)
        for (x, y), st in zip(integration_point_coordinates(m), out.stresses):
            syy = -gamma * (1 - y)
            assert max(abs(st[0] - k0 * syy), abs(st[1] - syy), abs(st[3])) < 1e-7 * gamma, st
        for sg, vs in zip(m.xfem_segments, out.joint_values[len(m.joints):]):
            for v in vs:
                assert abs(v[0] + gamma * (1 - 0.53)) < 1e-7 * gamma and abs(v[1]) < 1e-7 * gamma, v

    def test_rust_is_the_reference(self):
        s = _xfem.square([OBLIQUE, FALLING], 6)
        m = _xfem.patch(s)
        a, b = analysis.run(m)[0], analysis.run(m, RUST)[0]
        # the two linear solvers, on a system with the small parts of the cut
        # elements: to 1e-7 of the largest displacement
        scale = max(abs(x) for x in a.displacement)
        assert max(abs(x - y) for x, y in zip(a.displacement, b.displacement)) < 1e-7 * scale
        for va, vb in zip(a.joint_values, b.joint_values):
            for x, y in zip(va, vb):
                assert max(abs(p - q) for p, q in zip(x[:5], y[:5])) < 1e-9


# ----------------------------------------------------------------- identities
def _groups(displacement, nodes, origin):
    """Per node of the mesh: the sorted displacements of it and its copies."""
    out: dict[int, list] = {}
    for n, o in enumerate(origin):
        out.setdefault(o, []).append((round(displacement[2 * n], 9), round(displacement[2 * n + 1], 9)))
    return {k: sorted(v) for k, v in out.items()}


class TestIdentities:
    def test_the_joint_along_the_sides_is_the_joint_of_spec_015(self):
        for npe in (3, 6):
            xs = [i / 5 for i in range(6)]
            raw = rectangle(xs, xs, npe, "alternate")
            chain = sorted((n for n, (x, y) in enumerate(raw.nodes)
                            if abs(y - 0.4) < 1e-12 and any(abs(x - v) < 1e-12 for v in xs)),
                           key=lambda n: raw.nodes[n][0])
            sp = split(raw.nodes, raw.elements, [JointChain(tuple(chain), True, True)])
            s = _xfem.square([[(-0.1, 0.4), (1.1, 0.4)]], npe)
            # a load that is not uniform: a triangular pressure on the top
            x_model = _xfem.patch(s)
            top = x_model.stages[0].edge_loads
            ramp = tuple(replace(q, start=(-P * (1 - raw.nodes[raw.elements[q.element][q.side]][0]), 0.0),
                                 end=(-P * (1 - raw.nodes[raw.elements[q.element][(q.side + 1) % 3]][0]),
                                      0.0)) for q in top)
            x_model = replace(x_model, stages=(replace(x_model.stages[0], edge_loads=ramp),))
            origin = list(range(len(raw.nodes))) + [None] * (len(sp.nodes) - len(raw.nodes))
            for n, cs in sp.copies.items():
                for c in cs:
                    origin[c] = n
            held = {}
            for r in x_model.stages[0].restraints:
                o = s.en.origin[r.node]
                for c in (o, *sp.copies.get(o, ())):
                    held[c] = em.Restraint(c, r.x, r.y)
            c_stage = replace(x_model.stages[0], restraints=tuple(held.values()), xfem_active=None)
            c_model = em.EngineModel(em.PLANE_STRAIN, tuple(sp.nodes), tuple(sp.elements),
                                     x_model.materials, x_model.element_material, (c_stage,),
                                     joint_laws=x_model.joint_laws,
                                     joints=tuple(em.Joint(j.minus, j.plus, j.elements, 0, 0)
                                                  for j in sp.joints))
            a = analysis.run(x_model)[0]
            b = analysis.run(c_model)[0]
            ga = _groups(a.displacement, s.en.nodes, s.en.origin)
            gb = _groups(b.displacement, sp.nodes, origin)
            assert ga == gb, npe
            # the same tractions, point by point at the same places
            ta = sorted((round(v[0], 6), round(v[1], 6)) for vs in a.joint_values for v in vs)
            tb = sorted((round(v[0], 6), round(v[1], 6)) for vs in b.joint_values for v in vs)
            assert ta == tb, npe

    def test_a_joint_not_installed_is_the_mesh_without_it(self):
        for npe in (3, 6):
            s = _xfem.square([OBLIQUE, FALLING], npe)
            a = analysis.run(_xfem.patch(s, xfem_active=(False, False)))[0]
            b = analysis.run(_without(s))[0]
            n = len(s.nodes)
            assert max(abs(x - y) for x, y in zip(a.displacement[:2 * n], b.displacement)) < 1e-12
            # and the copies move with their nodes
            for c, o in enumerate(s.en.origin):
                assert a.displacement[2 * c] == a.displacement[2 * o]

    def test_a_cut_element_excavated_with_the_joint_not_installed(self):
        for npe in (3, 6):
            s = _xfem.square([OBLIQUE], npe)
            cut = s.ex.cut_elements[3].element
            m = _xfem.patch(s, xfem_active=(False,), unit_weight=20.0)
            st = m.stages[0]
            out_stage = replace(st, active=tuple(e != cut for e in range(len(st.active))))
            m = replace(m, stages=(st, out_stage))
            plain = _without(s, unit_weight=20.0)
            pst = plain.stages[0]
            plain = replace(plain, stages=(pst, replace(pst, active=out_stage.active)))
            a, b = analysis.run(m), analysis.run(plain)
            n = len(s.nodes)
            for k in (0, 1):
                assert max(abs(x - y) for x, y in zip(a[k].displacement[:2 * n],
                                                     b[k].displacement)) < 1e-12, (npe, k)

    def test_a_stiffer_joint_comes_closer_to_the_mesh_without_it(self):
        """Not an identity (a finding of T4): with no jump on the joint the
        enriched space still lets the strain jump across it, one dof more in
        every cut element, so a very stiff joint is the mesh without it to
        the error of the discretization (case 081 checks it against the
        continuum). Here: the difference falls as the joint stiffens."""
        def ramp(model, mesh):
            top = model.stages[0].edge_loads
            loads = tuple(replace(q, start=(-P * (1 - mesh.nodes[mesh.elements[q.element][q.side]][0]),
                                            0.0),
                                  end=(-P * (1 - mesh.nodes[mesh.elements[q.element][(q.side + 1) % 3]][0]),
                                       0.0)) for q in top)
            return replace(model, stages=(replace(model.stages[0], edge_loads=loads),))
        for npe in (3, 6):
            s = _xfem.square([OBLIQUE, FALLING], npe)
            b = analysis.run(ramp(_without(s), s))[0]
            n = len(s.nodes)
            scale = max(abs(x) for x in b.displacement)
            gaps = []
            for k in (1e4, 1e6, 1e8):
                a = analysis.run(ramp(_xfem.patch(s, kn=k, ks=k), s))[0]
                gaps.append(max(abs(x - y) for x, y in zip(a.displacement[:2 * n],
                                                           b.displacement)) / scale)
            assert gaps[0] > gaps[1] > gaps[2], (npe, gaps)
            assert gaps[0] > 0.1 and gaps[2] < (1e-2 if npe == 3 else 1e-4), (npe, gaps)


# ----------------------------------------------------------------- the rules
class TestTheRules:
    def _rules(self, m):
        try:
            em.validate(m)
        except em.InputError as err:
            return {p.rule for p in err.problems}
        return set()

    def test_axisymmetry_is_refused(self):
        m = _xfem.patch(_xfem.square([OBLIQUE], 3))
        assert "xfem" in self._rules(replace(m, analysis=em.AXISYMMETRIC))

    def test_neither_the_water_nor_a_thermal_strain_is_refused(self):
        # the water, since spec 036 (D5); a thermal strain, since spec 042 (D24)
        m = _xfem.patch(_xfem.square([OBLIQUE], 3))
        wet = replace(m, stages=(replace(m.stages[0], pore_pressures=(0.0,) * m.n_points),))
        assert "xfem" not in self._rules(wet)
        hot = replace(m, stages=(replace(m.stages[0], thermal_strains=(1e-4,) * m.n_points),))
        assert "xfem" not in self._rules(hot)

    def test_a_valid_model_passes(self):
        assert not self._rules(_xfem.patch(_xfem.square([OBLIQUE, FALLING], 6)))
