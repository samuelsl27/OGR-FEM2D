# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.63 (spec 017, part A: T3; D1, D3, D5, D7, D8, D18) — the flow of a
model on the mesh of its stage (model/flow.py), with the core's solver.

Invariants protected (each against its closed form, written here; Darcy and
continuity, div(K grad h) = 0):

* **the mesh of the flow**: a three-node triangle as it is; a six-node one
  in four, anticlockwise, of a quarter of its area each when its sides are
  straight, every node of the mesh in it; the copies of a node a joint
  splits are one node (the joint does not cut the water);
* **the 1-D confined flow** (heads at the two ends, the rest impermeable):
  h linear, exact to rounding with three and with six nodes, and with a
  joint across it; the velocity k dh/dx; the balance closes;
* **a linear field with an anisotropic and rotated tensor** (heads given on
  every node of the boundary): exact, and the velocity is -K grad h with K
  of K1 at the angle from x, anticlockwise, and K2 = K2/K1 K1 across it;
* **two layers in series** (the head at the contact by the harmonic sum)
  **and in parallel** (the discharge, the sum of k d);
* **the conditions on the nodes**: a vertex rules over a span; a head over
  the unknown condition and over a flux; two heads at a node refused naming
  both; a pressure head is y + hp and zero pressure y; an infiltration q
  over a span of length L brings q L; the box of the seepage face holds an
  injected node at P = 0; a condition where the flow of the stage is not is
  said;
* **refusals**: no head at all (singular, RF-3); an active material with no
  hydraulic property (D8); axisymmetry (D2, until the core has it);
* **stages** (D7): a stage with the data of the one before takes its result,
  one that changes is solved again.

Teeth (mutations, each caught): the split of the six-node triangle with a
wrong corner; the copies kept apart; the vertex below the span; the unknown
kept on a head node; the infiltration of half the length; the angle of K1
clockwise; the reuse of a stage whose conditions changed.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

import _flow
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import flow, translate
from ogr_fem2d.model import model as md

L, D, H1, H2 = 10.0, 4.0, 8.0, 5.0


def _exact_1d(xs):
    return H1 + (H2 - H1) * np.asarray(xs) / L


def _refused(m, *words):
    try:
        _flow.solve(m)
    except md.ModelError as err:
        assert all(w in str(err) for w in words), (words, str(err))
    else:
        raise AssertionError(words)


class TestTheMesh:
    def test_six_nodes_in_four(self):
        m = _flow.meshed(_flow.rectangle(npe=6))
        f = _flow.solve(m)[0]
        core = f.mesh.core
        assert len(core.elements) == 4 * len(m.mesh.elements)
        assert len(core.nodes) == len(m.mesh.nodes)
        for e, el in enumerate(m.mesh.elements):
            xy = [m.mesh.nodes[n] for n in el[:3]]
            area = 0.5 * ((xy[1][0] - xy[0][0]) * (xy[2][1] - xy[0][1])
                          - (xy[2][0] - xy[0][0]) * (xy[1][1] - xy[0][1]))
            for t in range(4 * e, 4 * e + 4):
                a = core.elements[t].area(core)
                sub = [core.nodes[n] for n in core.elements[t].nodes]
                signed = 0.5 * ((sub[1].x - sub[0].x) * (sub[2].y - sub[0].y)
                                - (sub[2].x - sub[0].x) * (sub[1].y - sub[0].y))
                assert signed > 0.0 and abs(a - area / 4.0) < 1e-12 * area, (e, t)

    def test_three_nodes_as_they_are(self):
        m = _flow.meshed(_flow.rectangle(npe=3))
        f = _flow.solve(m)[0]
        assert len(f.mesh.core.elements) == len(m.mesh.elements)
        assert f.mesh.core.target_size > 0.0

    def test_a_joint_does_not_cut_the_water(self):
        m = _flow.rectangle(npe=6)
        m = ed.add_joint_property(m, None, criterion="mohr_coulomb", cohesion=0.0, phi=30.0)
        m = ed.add_joint(m, m.joint_properties[0].id, [(5.0, 0.0), (5.0, 4.0)])
        m = _flow.meshed(m)
        assert m.mesh.copies
        f = _flow.solve(m)[0]
        assert len(f.mesh.core.nodes) < len(m.mesh.nodes)
        h = f.head_at_nodes(len(m.mesh.nodes))
        xs = [p[0] for p in m.mesh.nodes]
        assert np.nanmax(abs(h - _exact_1d(xs))) < 1e-11


class TestClosedForms:
    def test_the_1d_flow(self):
        for npe in (3, 6):
            m = _flow.meshed(_flow.rectangle(npe=npe))
            f = _flow.solve(m)[0]
            h = f.head_at_nodes(len(m.mesh.nodes))
            xs = [p[0] for p in m.mesh.nodes]
            assert np.nanmax(abs(h - _exact_1d(xs))) < 1e-11, npe
            v = np.array(f.result.velocity)
            k_grad = _flow.KS * (H1 - H2) / L
            assert np.max(abs(v[:, 0] - k_grad)) < 1e-12 * k_grad + 1e-20
            assert np.max(abs(v[:, 1])) < 1e-12 * k_grad
            # the balance: what enters on the left leaves on the right
            r = f.result.reactions
            fixed = list(f.conditions.heads)
            inflow = sum(r[n] for n in fixed if f.mesh.core.nodes[n].x < 1e-9)
            outflow = sum(r[n] for n in fixed if f.mesh.core.nodes[n].x > L - 1e-9)
            assert abs(inflow - k_grad * D) < 1e-10 * k_grad * D
            assert abs(inflow + outflow) < 1e-12 * inflow

    def test_a_linear_field_with_a_rotated_tensor(self):
        a, b, c = 0.3, -0.7, 20.0
        for angle in (0.0, 30.0, 120.0):
            hyd = md.Hydraulic(ks=1e-5, k2_k1=0.2, angle=angle)
            m = _flow.meshed(_flow.rectangle(npe=6, hydraulic=hyd))
            ctx = translate.context(m)
            fm = flow.flow_mesh(ctx.mesh, ctx.active_elements(0), ("soil",) * len(m.mesh.elements))
            boundary = fm.core.boundary_node_ids()
            heads = {n: a * fm.core.nodes[n].x + b * fm.core.nodes[n].y + c for n in boundary}
            sc = flow.StageConditions(heads, frozenset(), {}, (), frozenset(), ())
            res = flow.solve(m, fm, sc)
            for n, h in enumerate(res.total_head):
                nd = fm.core.nodes[n]
                assert abs(h - (a * nd.x + b * nd.y + c)) < 1e-10, (angle, n)
            t = math.radians(angle)
            k1, k2 = 1e-5, 0.2e-5
            kxx = k1 * math.cos(t) ** 2 + k2 * math.sin(t) ** 2
            kyy = k1 * math.sin(t) ** 2 + k2 * math.cos(t) ** 2
            kxy = (k1 - k2) * math.sin(t) * math.cos(t)
            vx, vy = -(kxx * a + kxy * b), -(kxy * a + kyy * b)
            for v in res.velocity:
                assert abs(v[0] - vx) < 1e-9 * k1 and abs(v[1] - vy) < 1e-9 * k1, angle

    def _two(self, parallel: bool, k_a=1e-5, k_b=4e-6):
        """The rectangle in two materials, split at x = 5 (series) or at
        y = 2 (parallel)."""
        m = _flow.rectangle(npe=3, nodes=60)
        cut = ((5.0, 0.0), (5.0, D)) if not parallel else ((0.0, 2.0), (L, 2.0))
        ext = m.boundaries[0]
        if parallel:
            ext = replace(ext, vertices=((0.0, 0.0), (5.0, 0.0), (L, 0.0), (L, 2.0), (L, D),
                                         (5.0, D), (0.0, D), (0.0, 2.0)))
        line = md.Boundary("cut", md.MATERIAL, cut, False)
        a = replace(m.materials[0], hydraulic=md.Hydraulic(ks=k_a))
        b = replace(m.materials[0], id="b", hydraulic=md.Hydraulic(ks=k_b))
        pa, pb = ((2.5, 2.0), (7.5, 2.0)) if not parallel else ((5.0, 1.0), (5.0, 3.0))
        conds = m.flow_conditions
        if parallel:
            conds = (_flow.cond(md.TOTAL_HEAD, md.Span("ext", (0.0, D), (0.0, 0.0)), value=H1),
                     _flow.cond(md.TOTAL_HEAD, md.Span("ext", (L, 0.0), (L, D)), value=H2))
        return _flow.meshed(replace(m, boundaries=(ext, line), materials=(a, b),
                                    assignments=(md.Assignment(pa, a.id, (False,)),
                                                 md.Assignment(pb, "b", (False,))),
                                    flow_conditions=conds))

    def test_layers_in_series(self):
        k_a, k_b = 1e-5, 4e-6
        m = self._two(False)
        f = _flow.solve(m)[0]
        q = (H1 - H2) / (5.0 / k_a + 5.0 / k_b)
        h_contact = H1 - q * 5.0 / k_a
        h = f.head_at_nodes(len(m.mesh.nodes))
        on = [n for n, p in enumerate(m.mesh.nodes) if abs(p[0] - 5.0) < 1e-12]
        assert on and max(abs(h[n] - h_contact) for n in on) < 1e-10
        v = np.array(f.result.velocity)
        assert np.max(abs(v[:, 0] - q)) < 1e-10 * q

    def test_layers_in_parallel(self):
        k_a, k_b = 1e-5, 4e-6
        m = self._two(True)
        f = _flow.solve(m)[0]
        r = f.result.reactions
        inflow = sum(r[n] for n in f.conditions.heads if f.mesh.core.nodes[n].x < 1e-9)
        expected = (k_a * 2.0 + k_b * 2.0) * (H1 - H2) / L
        assert abs(inflow - expected) < 1e-10 * expected


class TestTheConditions:
    def test_a_vertex_rules_over_the_span(self):
        m = _flow.with_condition(_flow.rectangle(), _flow.cond(md.TOTAL_HEAD,
                                                               vertex=(0.0, 4.0), value=9.0))
        f = _flow.solve(m)[0]
        n = int(f.mesh.flow_node[translate.context(_flow.meshed(m)).node_of((0.0, 4.0))])
        assert f.conditions.heads[n] == 9.0

    def test_two_heads_at_a_node(self):
        m = _flow.with_condition(_flow.rectangle(), _flow.cond(
            md.TOTAL_HEAD, md.Span("ext", (L, D), (5.0, D)), value=1.0, name="Arriba"))
        _refused(m, "flow condition 1 (Derecha)", "flow condition 2 (Arriba)", "total head")

    def test_heads_rule_over_the_unknown_and_the_fluxes(self):
        m = _flow.rectangle()
        m = _flow.with_condition(m, _flow.cond(md.UNKNOWN, md.Span("ext", (L, D), (0.0, D))))
        m = _flow.with_condition(m, _flow.cond(md.NODAL_FLOW, vertex=(0.0, D), value=1.0))
        f = _flow.solve(m)[0]
        sc = f.conditions
        assert not (sc.unknown & set(sc.heads)) and not (set(sc.flows) & set(sc.heads))
        assert len(sc.unknown) > 0

    def test_pressure_heads_and_zero_pressure(self):
        m = _flow.rectangle()
        m = replace(m, flow_conditions=(
            _flow.cond(md.PRESSURE_HEAD, md.Span("ext", (0.0, D), (0.0, 0.0)), value=2.0),
            _flow.cond(md.ZERO_PRESSURE, md.Span("ext", (L, 0.0), (L, D)))))
        f = _flow.solve(m)[0]
        for n, h in f.conditions.heads.items():
            nd = f.mesh.core.nodes[n]
            assert h == (nd.y + 2.0 if nd.x < 1e-9 else nd.y)

    def test_an_infiltration_brings_q_l(self):
        q = 2e-6
        m = _flow.rectangle()
        m = _flow.with_condition(m, _flow.cond(md.INFILTRATION,
                                               md.Span("ext", (L, D), (0.0, D)), value=q))
        f = _flow.solve(m)[0]
        r = f.result.reactions
        net = sum(r[n] for n in f.conditions.heads)
        assert abs(net + q * L) < 1e-10 * q * L, (net, q * L)
        assert abs(sum(s[2] * math.dist(*[(f.mesh.core.nodes[i].x, f.mesh.core.nodes[i].y)
                                          for i in s[:2]]) for s in f.conditions.sides)
                   - q * L) < 1e-12

    def test_the_box_of_the_seepage_face(self):
        m = _flow.rectangle(h_left=4.0, h_right=4.0)
        inject = _flow.cond(md.NODAL_FLOW, vertex=(5.0, D), value=1e-4)
        free = _flow.solve(_flow.with_condition(m, inject))[0]
        held = _flow.solve(_flow.with_condition(m, replace(inject, seepage_face=True)))[0]
        n = next(iter(held.conditions.face))
        assert free.result.pressure_head[n] > 0.1
        assert abs(held.result.pressure_head[n]) < 1e-9 and n in held.result.seepage_nodes

    def test_a_condition_where_the_flow_is_not(self):
        """A hole excavated, split by a line with a vertex in its middle: a
        flow at that vertex has no active triangle, and is said; a head on
        the wall of the hole is in the flow."""
        m = _flow.rectangle()
        hole = md.Boundary("hole", md.EXCAVATION, ((4.0, 1.0), (5.0, 1.0), (6.0, 1.0),
                                                   (6.0, 3.0), (5.0, 3.0), (4.0, 3.0)), True)
        inner = md.Boundary("inner", md.STAGE, ((5.0, 1.0), (5.0, 2.0), (5.0, 3.0)), False)
        m = replace(m, boundaries=m.boundaries + (hole, inner),
                    assignments=(md.Assignment((1.0, 2.0), "soil", (False,)),
                                 md.Assignment((4.5, 2.0), "soil", (True,)),
                                                 md.Assignment((5.5, 2.0), "soil", (True,))))
        f = _flow.solve(_flow.with_condition(m, _flow.cond(md.NODAL_FLOW, vertex=(5.0, 2.0),
                                                           value=1.0)))[0]
        assert f.notes["ignored"] == (2,) and f.conditions.flows == {}
        g = _flow.solve(_flow.with_condition(m, _flow.cond(
            md.TOTAL_HEAD, md.Span("hole", (4.0, 3.0), (4.0, 1.0)), value=6.0)))[0]
        assert g.notes["ignored"] == () and 6.0 in g.conditions.heads.values()


class TestRefusals:
    def test_no_head(self):
        m = replace(_flow.rectangle(), flow_conditions=(
            _flow.cond(md.NODAL_FLOW, vertex=(5.0, 0.0), value=1e-6),))
        _refused(m, "cannot be solved", "Dirichlet")

    def test_a_material_without_its_property(self):
        m = _flow.rectangle()
        dry = replace(m.materials[0], id="dry", pore_pressure=md.PORE_NONE, hydraulic=None)
        m = replace(m, materials=m.materials + (dry,),
                    boundaries=m.boundaries + (md.Boundary("cut", md.MATERIAL,
                                                           ((5.0, 0.0), (5.0, D)), False),),
                    assignments=(md.Assignment((2.5, 2.0), "soil", (False,)),
                                 md.Assignment((7.5, 2.0), "dry", (False,))))
        _refused(m, "material 'dry'", "hydraulic property")

    def test_axisymmetry_waits_for_the_core(self):
        """Refused with a core that does not solve in axisymmetry (before
        v0.2.24); with one that does, solved by it (D2: case 039)."""
        m = replace(_flow.rectangle(), analysis=md.AXISYMMETRIC)
        if not flow.CORE_AXISYMMETRIC:
            _refused(m, "axisymmetry", "D2")
            return
        f = _flow.solve(m)[0]
        assert f.result.notes.get("axisymmetric") and f.converged


class TestStages:
    def test_the_same_data_the_same_result(self):
        m = _flow.rectangle()
        two = replace(m, stages=(md.Stage("1"), md.Stage("2"), md.Stage("3")),
                      assignments=(replace(m.assignments[0], excavated=(False,) * 3),),
                      flow_conditions=tuple(replace(c, active=(True,) * 3, values=c.values * 3)
                                            for c in m.flow_conditions))
        two = replace(two, flow_conditions=(replace(two.flow_conditions[0],
                                                    values=(8.0, 8.0, 9.0)),
                                            two.flow_conditions[1]))
        flows = _flow.solve(two)
        assert [flows[k].solved_in for k in range(3)] == [0, 0, 2]
        assert flows[1].result is flows[0].result
        h2 = flows[2].head_at_nodes(len(flows[2].mesh.flow_node))
        assert np.nanmax(h2) == 9.0
