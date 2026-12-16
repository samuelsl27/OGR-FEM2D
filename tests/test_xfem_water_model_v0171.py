# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.171 (spec 036, part B: T7 and T8) — the XFEM joints with the water of
the model, and what is said with the result.

Invariants protected:

* **the flow with an XFEM joint** (D5; spec 017, D17: the joint does not
  cut the water): the copies of the XFEM joint are one node of the flow
  (the flow has the nodes of the stored mesh), and the pressure at every
  point, those of the cut elements too, is gamma_w (h - y) with the head of
  the flow there: exact for the 1-D confined flow, whose head is linear;
* **a water table and a constant pressure** with an XFEM joint: the
  pressure of every point where it is, the model computes and the joint
  takes the water (``joint_water_force`` not nought);
* **what is said** (D12; rule 12): with joints and water, the note of the
  water inside them; with XFEM joints in a consolidation, that they are
  impermeable; neither without.
"""
from __future__ import annotations

import numpy as np

import _flow
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.initial_stress import integration_point_coordinates
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import translate
from ogr_fem2d.model import model as md
from ogr_fem2d.model.report_messages import say

GW = 9.81


def _with_xfem(m: md.Model, line=((-1.0, 0.7), (11.0, 3.3))) -> md.Model:
    m = ed.add_joint_property(m, "jp", kn=1e5, ks=1e5)
    m = ed.add_joint(m, "jp", list(line), True, True, xfem=True)
    return translate.mesh(m)


class TestTheFlow:
    def test_the_copies_are_one_node_of_the_flow_and_the_pressure_is_exact(self):
        for npe in (3, 6):
            m = _with_xfem(_flow.rectangle(npe=npe))
            ctx = translate.context(m)
            assert ctx.xfem is not None and ctx.xfem.enrichment.cut
            engine, flows = translate.to_engine_with_flow(m)
            core = flows[0].mesh.core
            # the nodes of the flow: those of the stored mesh, none of the copies (a
            # six-node triangle is four of the flow, spec 017)
            assert len(core.nodes) == len(m.mesh.nodes) < len(ctx.mesh.nodes), npe
            xy = integration_point_coordinates(engine)
            cut = {c.element for c in engine.cut_elements}
            elem = engine.point_elements()
            seen = 0
            for g, (x, y) in enumerate(xy):
                h = 8.0 + (5.0 - 8.0) * x / 10.0
                assert abs(engine.stages[0].pore_pressures[g] - GW * (h - y)) < 1e-9 * GW, (npe, g)
                seen += elem[g] in cut
            assert seen > 10

    def test_it_computes_and_the_joint_takes_the_water(self):
        m = _with_xfem(_flow.rectangle(npe=6))
        engine = translate.to_engine(m)
        assert np.abs(analysis.joint_water_force(engine, 0)).max() > 1.0
        out = analysis.run(engine)[0]
        assert out.joint_values and any(vs for vs in out.joint_values if vs)


class TestTheWaterTable:
    def test_a_water_table_and_a_constant_pressure(self):
        base = _flow.rectangle(npe=6)
        soil = base.materials[0]
        for method, values, expected in (
                (md.WATER_TABLE, {}, lambda x, y: GW * max(3.0 - y, 0.0)),
                (md.PORE_CONSTANT, {"constant_u": 25.0}, lambda x, y: 25.0)):
            m = base
            if method == md.WATER_TABLE:
                m = ed.set_water_surface(m, "w1", md.WATER_TABLE, [(-1.0, 3.0), (11.0, 3.0)])
                m = ed.set_hydraulic(m, soil.id, "w1", pore_pressure=method)
            else:
                m = ed.set_hydraulic(m, soil.id, None, pore_pressure=method, **values)
            m = _with_xfem(m)
            engine = translate.to_engine(m)
            assert engine.cut_elements
            xy = integration_point_coordinates(engine)
            for g, (x, y) in enumerate(xy):
                assert abs(engine.stages[0].pore_pressures[g] - expected(x, y)) < 1e-9 * GW, method
            out = analysis.run(engine)[0]
            assert any(vs for vs in out.joint_values if vs)


class TestWhatIsSaid:
    def _names(self, m):
        return [name for name, _v, _w in translate.joint_values(m)]

    def test_the_note_of_the_water_in_the_joints(self):
        wet = _with_xfem(_flow.rectangle(npe=6))
        assert say("fem.deciding.joint_water") in self._names(wet)
        dry = ed.set_hydraulic(_flow.rectangle(npe=6), "soil", None, pore_pressure=md.PORE_NONE)
        assert say("fem.deciding.joint_water") not in self._names(_with_xfem(dry))
        assert say("fem.deciding.joint_xfem_coupled") not in self._names(wet)
