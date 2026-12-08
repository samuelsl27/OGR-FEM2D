# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.63 (spec 017, part A: T4, T5; D6, D7, D9, rule 7, rule 12) — the
pressures of the flow in the analysis (model/water.py, model/translate.py).

Invariants protected (each against its closed form, written here):

* **a column with a vertical flow** (the identity of D6): a column of height
  Hc and unit weight gamma, the head given on its top (h = Hc: p = 0 there)
  and on its base, rollers on its sides, the weight from nothing; the
  gradient i = (h_top - h_base)/Hc is constant, p = gamma_w (h - y), and
  the vertical equilibrium of the column gives sigma_v = gamma z, so

      sigma'_v = (gamma - gamma_w) z + i gamma_w z

  at the depth z: the seepage force is in, with the total weight and the
  force of the pressure (Zienkiewicz and Taylor 2000, Eqs. 4.44-4.46; spec
  010, D1). Exact to rounding with six-node triangles (p and sigma'_v are
  linear in y), downwards and upwards;
* **a flow without gradient is the horizontal water table** of spec 010:
  the same pressure at every point, max(gamma_w (L - y), 0), and the same
  displacements of an elastic stage;
* **the saturated unit weight** of a material of the flow where p > 0, the
  natural one above; **the suction cut and counted** (u >= 0, D6);
* **nothing changes without the flow**: a hydraulic property and conditions
  of the flow in a model whose materials do not take it give the engine the
  same input, bit for bit;
* **the gravitational field with the real surface** refuses a material of
  the flow that weighs saturated (the column is not split at its free
  surface);
* **rule 7**: Ks (with two materials), K2/K1 and the angle of K1, the
  function k(psi) and its parameters, kr_min, the tolerance, the passes,
  the relaxation, the switches, the box of the seepage face and gamma_w
  move the number;
* **rule 12**: what decides the flow is said with the result.

Teeth (mutations, each caught): the suction not cut; the pressure taken from
a sub-triangle that does not hold the point; the saturated weight with the
sign of p the other way; the relaxation not passed to the core.
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np

import _flow
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.initial_stress import integration_point_coordinates
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import translate, water
from ogr_fem2d.model import model as md

GW = 9.81


def _engine(m):
    return translate.to_engine_with_flow(_flow.meshed(m))


class TestTheColumn:
    def test_a_vertical_flow(self):
        for h_base in (5.0, 15.0, 10.0):                  # down, up, none
            eng, flows = _engine(_flow.column(h_base=h_base))
            out = analysis.run(eng)[0]
            xy = integration_point_coordinates(eng)
            i = (10.0 - h_base) / 10.0
            p = eng.stages[0].pore_pressures
            for (x, y), s, pp in zip(xy, out.stresses, p):
                z = 10.0 - y
                assert abs(pp - GW * (10.0 - i * z - y)) < 1e-11, (h_base, y)
                expected = -((20.0 - GW) * z + i * GW * z)
                assert abs(s[1] - expected) < 1e-10 * 200.0, (h_base, y, s[1], expected)
            assert flows[0].converged


class TestWithoutGradient:
    def test_the_water_table(self):
        level = 3.0
        m = _flow.rectangle(h_left=level, h_right=level, npe=6, loading=md.BODY_FORCE)
        eng, _f = _engine(m)
        wt = replace(m, materials=(replace(m.materials[0], pore_pressure=md.WATER_TABLE,
                                           water_surfaces=("w",), hydraulic=None),),
                     flow_conditions=(),
                     water_surfaces=(md.WaterSurface("w", md.WATER_TABLE,
                                                     ((-1.0, level), (11.0, level))),))
        dry = translate.to_engine(_flow.meshed(wt))
        p, q = eng.stages[0].pore_pressures, dry.stages[0].pore_pressures
        assert max(abs(a - b) for a, b in zip(p, q)) < 1e-11
        assert max(q) > 20.0 and min(q) == 0.0
        a, b = analysis.run(eng)[0], analysis.run(dry)[0]
        assert np.max(abs(np.array(a.displacement) - np.array(b.displacement))) \
            < 1e-9 * np.max(abs(np.array(b.displacement)))


class TestThePoints:
    def test_saturated_where_the_pressure_is_positive(self):
        m = _flow.rectangle(h_left=2.0, h_right=2.0, npe=6)
        m = replace(m, materials=(replace(m.materials[0], sat_unit_weight=22.0,
                                          use_sat_unit_weight=True),))
        eng, _f = _engine(m)
        xy = integration_point_coordinates(eng)
        on = 0
        for (x, y), w in zip(xy, eng.stages[0].unit_weights):
            if abs(y - 2.0) < 1e-9:
                on += 1                   # on the free surface: p of rounding, either is right
                continue
            assert w == (22.0 if y < 2.0 else 20.0), (y, w)
        assert on < len(xy) // 4

    def test_the_suction_is_cut_and_counted(self):
        m = _flow.meshed(_flow.rectangle(h_left=2.0, h_right=2.0, npe=6))
        ctx = translate.context(m)
        base_engine, flows = translate.to_engine_with_flow(m)
        xy = integration_point_coordinates(base_engine)
        per = base_engine.n_points // len(base_engine.elements)
        raw = flows[0].point_pressures(xy, per, GW)
        w = water.stage_water(m, base_engine, 0, base_engine.stages[0].active, xy, raw)
        assert min(raw) < 0.0 and min(w.pressures) == 0.0
        assert w.suction_cut == sum(1 for v in raw if v < 0.0) > 0
        assert ctx is not None

    def test_the_point_is_in_its_triangle(self):
        """A linear field (the 1-D flow) and a curved one (water injected at
        the middle of the base): the pressure of a point is the linear one of
        a triangle of the flow that holds it."""
        m = _flow.meshed(_flow.rectangle(npe=6))
        eng, flows = translate.to_engine_with_flow(m)
        xy = integration_point_coordinates(eng)
        p = eng.stages[0].pore_pressures
        for (x, y), pp in zip(xy, p):
            h = 8.0 - 0.3 * x
            assert abs(pp - GW * (h - y)) < 1e-10, (x, y)
        m = _flow.meshed(_flow.with_condition(_flow.rectangle(npe=6, h_left=3.0, h_right=3.0),
                                              _flow.cond(md.NODAL_FLOW, vertex=(5.0, 0.0),
                                                         value=5e-5)))
        eng, flows = translate.to_engine_with_flow(m)
        core, head = flows[0].mesh.core, flows[0].result.total_head
        xy = integration_point_coordinates(eng)
        per = eng.n_points // len(eng.elements)
        raw = flows[0].point_pressures(xy, per, GW)
        for g, (x, y) in enumerate(xy):
            t0 = flows[0].mesh.first[g // per]
            for t in range(t0, t0 + 4):
                tri = core.elements[t].nodes
                (x1, y1), (x2, y2), (x3, y3) = [(core.nodes[n].x, core.nodes[n].y) for n in tri]
                det = (y2 - y3) * (x1 - x3) + (x3 - x2) * (y1 - y3)
                l1 = ((y2 - y3) * (x - x3) + (x3 - x2) * (y - y3)) / det
                l2 = ((y3 - y1) * (x - x3) + (x1 - x3) * (y - y3)) / det
                lam = (l1, l2, 1.0 - l1 - l2)
                if min(lam) >= -1e-12:
                    h = sum(w * head[n] for w, n in zip(lam, tri))
                    assert abs(raw[g] - GW * (h - y)) < 1e-9, (x, y)
                    break
            else:
                raise AssertionError((x, y))


class TestNothingChanges:
    def test_without_a_material_of_the_flow(self):
        m = _flow.rectangle()
        none = replace(m, materials=(replace(m.materials[0], pore_pressure=md.PORE_NONE),))
        bare = replace(none, flow_conditions=(), materials=(replace(none.materials[0],
                                                                    hydraulic=None),))
        a, fa = translate.to_engine_with_flow(_flow.meshed(none))
        b, fb = translate.to_engine_with_flow(_flow.meshed(bare))
        assert a == b and fa == fb == {}

    def test_the_surface_field_refuses_a_saturated_material_of_the_flow(self):
        m = _flow.rectangle(loading=md.FIELD_AND_BODY)
        m = replace(m, field=md.SurfaceGravityField(),
                    materials=(replace(m.materials[0], k=0.5, kz=0.5, sat_unit_weight=22.0,
                                       use_sat_unit_weight=True),))
        try:
            translate.to_engine(_flow.meshed(m))
        except md.ModelError as err:
            assert "free surface of the flow" in str(err)
        else:
            raise AssertionError("refused")


def _q(m):
    """The discharge entering by the heads of the left face."""
    f = _flow.solve(m)[0]
    return sum(f.result.reactions[n] for n in f.conditions.heads
               if f.mesh.core.nodes[n].x < 1e-9), f


class TestRule7:
    def test_the_hydraulic_property(self):
        base = _flow.rectangle(npe=3)
        q0, f0 = _q(base)
        assert abs(_q(ed.set_material_hydraulic(base, "soil", ks=2e-5))[0] - 2 * q0) < 1e-12 * q0
        rot = _flow.rectangle(npe=3, hydraulic=md.Hydraulic(ks=1e-5, k2_k1=0.2, angle=30.0))
        q1, f1 = _q(rot)
        assert abs(q1 - q0) > 1e-3 * q0
        q2, f2 = _q(ed.set_material_hydraulic(rot, "soil", angle=60.0))
        q3, f3 = _q(ed.set_material_hydraulic(rot, "soil", k2_k1=0.5))
        assert abs(q2 - q1) > 1e-3 * q0 and abs(q3 - q1) > 1e-3 * q0
        h1 = np.array(f1.result.total_head)
        assert np.max(abs(h1 - np.array(f2.result.total_head))) > 1e-3

    def test_the_function_and_the_solver(self):
        base = _flow.dam()
        q0, f0 = _q(base)
        assert f0.converged
        moved = {
            "constant": ed.set_material_hydraulic(base, "soil", model="constant"),
            "gardner_a": ed.set_material_hydraulic(base, "soil", gardner_a=10.0),
            "gardner_n": ed.set_material_hydraulic(base, "soil", gardner_n=2.0),
            "van_genuchten": ed.set_material_hydraulic(base, "soil", model="van_genuchten",
                                                       vg_alpha=1.0, vg_n=2.0),
            "brooks_corey": ed.set_material_hydraulic(base, "soil", model="brooks_corey",
                                                      bc_lambda=0.5, bc_psi_b=1.0),
            "fredlund_xing": ed.set_material_hydraulic(base, "soil", model="fredlund_xing",
                                                       fx_a=5.0, fx_b=2.0, fx_c=1.0),
            "user": ed.set_material_hydraulic(base, "soil", model="user",
                                              user_curve=[(0.0, 1e-5), (5.0, 1e-7)]),
            "gamma_w with suction in kPa": ed.set_water(ed.set_material_hydraulic(
                base, "soil", model="brooks_corey", bc_lambda=0.5, bc_psi_b=1.0), gamma_w=20.0),
        }
        for name, m in moved.items():
            q, f = _q(m)
            if name.startswith("gamma_w"):
                ref, _ = _q(moved["brooks_corey"])
                assert abs(q - ref) > 1e-4 * q0, name
            else:
                assert abs(q - q0) > 1e-4 * q0, (name, q, q0)
        steep = ed.set_material_hydraulic(base, "soil", gardner_a=1e4, gardner_n=5.0)
        assert abs(_q(ed.set_material_hydraulic(steep, "soil", kr_min=1e-3))[0]
                   - _q(steep)[0]) > 1e-4 * q0
        f_tol = _flow.solve(ed.set_flow(base, tolerance=1e-1))[0]
        assert np.max(abs(np.array(f_tol.result.total_head)
                          - np.array(f0.result.total_head))) > 1e-6
        f_one = _flow.solve(ed.set_flow(base, max_iterations=1))[0]
        assert f_one.result.iterations != f0.result.iterations
        f_w = _flow.solve(ed.set_flow(base, relaxation=0.9))[0]
        assert f_w.result.iterations != f0.result.iterations
        f_s = _flow.solve(ed.set_flow(base, max_switches=1))[0]
        assert (f_s.result.iterations, f_s.result.converged) != (f0.result.iterations, True) \
            or np.max(abs(np.array(f_s.result.total_head) - np.array(f0.result.total_head))) > 0

    def test_gamma_w_moves_the_pressure(self):
        m = _flow.rectangle(npe=6)
        a = translate.to_engine(_flow.meshed(m)).stages[0].pore_pressures
        b = translate.to_engine(_flow.meshed(ed.set_water(m, gamma_w=10.0))).stages[0] \
            .pore_pressures
        assert abs(max(b) / max(a) - 10.0 / GW) < 1e-12


class TestRule12:
    def test_what_decides_the_flow_is_said(self):
        m = _flow.with_condition(_flow.dam(), _flow.cond(md.NODAL_FLOW, vertex=(20.0, 12.0),
                                                         value=-1e-7, face=True))
        said = {str(w): v for w, v, _y in translate.deciding_values(m)}
        assert said["flow: tolerance on the change of the heads (m)"] == 1e-4
        assert said["flow: passes of the Picard loop"] == 200
        assert said["flow: relaxation of the Picard loop"] == 0.5
        assert str(said["flow: a boundary without a flow condition"]) == "impermeable"
        assert str(said["flow condition 3: seepage face on its flux"]) == "yes"
        assert said["material 'soil': permeability function k(psi)"] == "gardner"
        dry = replace(m, materials=(replace(m.materials[0], pore_pressure=md.PORE_NONE),))
        assert not any(str(w).startswith("flow") for w, _v, _y in translate.deciding_values(dry))
