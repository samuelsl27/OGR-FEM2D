# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.32 (spec 010, T6; D2, D4, D5, D7 to D11) — the water of a model for the
engine (model/water.py): the pressure of every integration point, the unit
weight of every point and the ponded water, with the rules of the core
(``ogr_core.hydraulic.water_rules``), on the two horizontal layers of
tests/_models.py (20 m wide, 10 m deep, the contact at -4) meshed.

Invariants protected (each against its closed form, written here):

* **a water table**: u = gamma_w (L - y) below it, 0 above, at every point;
* **a piezometric line with Hu**: u = gamma_w Hu (L - y); the automatic Hu on
  a straight sloping surface: u = gamma_w h cos^2(alpha) (Duncan, Wright and
  Brandon 2014, Eq. 7.15);
* **Ru with horizontal strata** (identity 10): u = ru gamma z, the column
  found on the mesh, with the ponded water over the ground added;
* **a constant u**;
* **a plane grid with the thin plate spline = a horizontal water table**
  (identity 5): the core's TPS reproduces a plane, the same u to rounding;
  and the points of a grid where the suction is cut are counted (D10);
* **a piezometric line over the ground does not pond, a water table does**
  (identity 6; D4): the ponded water only on the sides of the ground
  surface, gamma_w (L - y) at their ends, none on the sides of the model or
  its base;
* **the saturated unit weight** (D5): below the water table of the stage
  gamma_sat, above it gamma, only when a material asks for it (else no
  weights at all: the materials' own, bit for bit);
* **D11**: a surface that does not cover a point refuses the calculation,
  naming the material, the surface and the stage;
* **the water tables of a stage** are those its materials use in it: one
  that no material uses does not pond;
* **a total field becomes effective** (spec 010, T3): at the points that
  start with the field, sigma_0 + p_1 m; at those that do not, nothing;
* **rule 7**: gamma_w, Hu, the automatic Hu, the default Hu, the saturated
  weight, the interpolator, ru, the constant u and the surface of a stage
  move the numbers;
* **rule 12**: ``deciding_values`` says the water (gamma_w, Hu, suction,
  grid, method, surfaces by stage, saturated weight) and nothing without it.
"""
from __future__ import annotations

import math
from dataclasses import replace

import _models
from ogr_fem2d.engine.initial_stress import integration_point_coordinates
from ogr_fem2d.model import edit, stages, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.model import water

GW = 9.81
MESHED = translate.mesh(_models.layers(loading=md.BODY_FORCE))


def _surface(m, vertices, kind=md.WATER_TABLE, sid=None):
    return edit.set_water_surface(m, sid, kind, vertices)


def _both(m, method, sid, **values):
    for mat in ("top", "bottom"):
        m = edit.set_hydraulic(m, mat, sid, pore_pressure=method, **values)
    return m


def _engine(m):
    e = translate.to_engine(m)
    return e, integration_point_coordinates(e)


def _material_of(e):
    per = e.n_points // len(e.elements)
    return [e.element_material[g // per] for g in range(e.n_points)]


def _close(values, expected, scale):
    worst = max(abs(a - b) for a, b in zip(values, expected))
    assert worst <= 1e-9 * scale, worst / scale


class TestTheMethods:
    def test_a_water_table(self):
        m = _both(_surface(MESHED, [(0, -2), (20, -2)]), md.WATER_TABLE, "w1")
        e, xy = _engine(m)
        _close(e.stages[0].pore_pressures, [GW * max(0.0, -2 - y) for _, y in xy], GW * 10)
        assert e.stages[0].edge_loads == MESHED_LOADS and e.stages[0].unit_weights is None

    def test_a_piezometric_line_with_hu(self):
        m = _both(_surface(MESHED, [(0, -1), (20, -1)], md.PIEZOMETRIC), md.PIEZOMETRIC, "w1",
                  hu=0.7)
        e, xy = _engine(m)
        _close(e.stages[0].pore_pressures, [GW * 0.7 * max(0.0, -1 - y) for _, y in xy], GW * 10)

    def test_the_automatic_hu(self):
        # a straight surface from (0, -1) to (20, -6): alpha = atan(5 / 20)
        m = _both(_surface(MESHED, [(0, -1), (20, -6)]), md.WATER_TABLE, "w1", auto_hu=True)
        e, xy = _engine(m)
        c2 = math.cos(math.atan2(5.0, 20.0)) ** 2
        _close(e.stages[0].pore_pressures,
               [GW * c2 * max(0.0, -1 - 0.25 * x - y) for x, y in xy], GW * 10)

    def test_ru_with_horizontal_strata(self):
        m = edit.set_hydraulic(edit.set_hydraulic(MESHED, "top", pore_pressure=md.PORE_RU, ru=0.5),
                               "bottom", pore_pressure=md.PORE_RU, ru=0.25)
        e, xy = _engine(m)
        expected = [(0.5 * 18.0 * -y) if k == 0 else 0.25 * (18.0 * 4.0 + 24.0 * (-4.0 - y))
                    for (x, y), k in zip(xy, _material_of(e))]
        _close(e.stages[0].pore_pressures, expected, 24.0 * 10)

    def test_ru_with_ponded_water(self):
        # a water table 3 m over the ground ponds: sigma_v takes gamma_w 3 more
        m = _surface(MESHED, [(0, 3), (20, 3)])
        m = edit.set_hydraulic(m, "bottom", "w1", pore_pressure=md.WATER_TABLE)
        m = edit.set_hydraulic(m, "top", pore_pressure=md.PORE_RU, ru=0.5)
        e, xy = _engine(m)
        expected = [0.5 * (18.0 * -y + GW * 3.0) if k == 0 else GW * (3.0 - y)
                    for (x, y), k in zip(xy, _material_of(e))]
        _close(e.stages[0].pore_pressures, expected, 24.0 * 10)

    def test_a_constant(self):
        m = edit.set_hydraulic(MESHED, "top", pore_pressure=md.PORE_CONSTANT, constant_u=12.5)
        e, xy = _engine(m)
        assert e.stages[0].pore_pressures == tuple(12.5 if k == 0 else 0.0
                                                   for k in _material_of(e))


class TestTheGrid:
    def test_a_plane_with_the_spline_is_a_water_table(self):
        table = _engine(_both(_surface(MESHED, [(0, 1), (20, 1)]), md.WATER_TABLE, "w1"))[0]
        # total head 1 everywhere: u = gamma_w (1 - y); the water table cuts nothing below 1
        pts = [(x, y, 1.0) for x in (0.0, 7.0, 20.0) for y in (-10.0, -3.0, 0.0)]
        grid = _engine(edit.set_water_grid(MESHED, pts))[0]
        _close(grid.stages[0].pore_pressures, table.stages[0].pore_pressures, GW * 10)

    def test_the_suction_cut_is_counted(self):
        pts = [(x, y, -3.0) for x in (0.0, 20.0) for y in (-10.0, 0.0)]
        m = edit.set_water_grid(MESHED, pts)                # head -3: suction above y = -3
        e, xy = _engine(m)
        w = water.stage_water(m, replace(e, stages=tuple(
            replace(s, pore_pressures=None, unit_weights=None) for s in e.stages)), 0,
            e.stages[0].active, xy)
        above = sum(1 for _, y in xy if y > -3.0)
        assert w.suction_cut == above > 0
        assert all(u == 0.0 for (x, y), u in zip(xy, w.pressures) if y > -3.0)


def _sides_y(e, loads):
    out = []
    for q in loads:
        el = e.elements[q.element]
        a, b = e.nodes[el[q.side]], e.nodes[el[(q.side + 1) % 3]]
        out.append((a, b, q))
    return out


class TestThePondedWater:
    def test_a_water_table_over_the_ground(self):
        m = _both(_surface(MESHED, [(0, 3), (20, 3)]), md.WATER_TABLE, "w1")
        e, _ = _engine(m)
        loads = e.stages[0].edge_loads[len(MESHED_LOADS):]
        sides = _sides_y(e, loads)
        assert sides and all(a[1] == 0.0 and b[1] == 0.0 for a, b, _ in sides)
        assert all(q.normal and q.start == q.end == (-GW * 3.0, 0.0) for *_, q in sides)
        # they cover the ground, 20 m
        assert abs(sum(abs(b[0] - a[0]) for a, b, _ in sides) - 20.0) < 1e-9

    def test_a_piezometric_line_does_not_pond(self):
        m = _both(_surface(MESHED, [(0, 3), (20, 3)], md.PIEZOMETRIC), md.PIEZOMETRIC, "w1")
        e, xy = _engine(m)
        assert e.stages[0].edge_loads == MESHED_LOADS
        _close(e.stages[0].pore_pressures, [GW * (3.0 - y) for _, y in xy], GW * 10)

    def test_only_the_water_tables_of_the_stage(self):
        m = _surface(MESHED, [(0, 3), (20, 3)])              # nobody uses it
        m = _surface(m, [(0, -2), (20, -2)])
        m = _both(m, md.WATER_TABLE, "w2")
        e, _ = _engine(m)
        assert e.stages[0].edge_loads == MESHED_LOADS


class TestTheSaturatedWeight:
    def test_below_the_water_table(self):
        m = _both(_surface(MESHED, [(0, -2), (20, -2)]), md.WATER_TABLE, "w1")
        m = edit.set_material(m, "top", sat_unit_weight=20.0, use_sat_unit_weight=True)
        e, xy = _engine(m)
        per = e.n_points // len(e.elements)

        def below(g, y):
            # a point on the table takes the side of its element (found in T7)
            centroid = sum(e.nodes[n][1] for n in e.elements[g // per][:3]) / 3.0
            return y < -2.0 or (y == -2.0 and centroid < -2.0)

        expected = [(20.0 if below(g, y) else 18.0) if k == 0 else 24.0
                    for g, ((x, y), k) in enumerate(zip(xy, _material_of(e)))]
        assert e.stages[0].unit_weights == tuple(expected)

    def test_none_when_no_material_asks(self):
        m = _both(_surface(MESHED, [(0, -2), (20, -2)]), md.WATER_TABLE, "w1")
        m = edit.set_material(m, "top", sat_unit_weight=20.0)
        assert _engine(m)[0].stages[0].unit_weights is None


class TestRefused:
    def test_a_surface_that_does_not_cover(self):
        m = _both(_surface(MESHED, [(0, -2), (12, -2)]), md.WATER_TABLE, "w1")
        try:
            translate.to_engine(m)
        except md.ModelError as err:
            p = err.problems[0]
            assert p.rule == "water" and "'w1'" in p.message and "stage '1'" in p.message, p
        else:
            raise AssertionError("accepted")


class TestTheTotalField:
    def test_effective_where_the_field_starts(self):
        # a constant field: the strata field takes K on the effective stress
        # (test_water_field_v0032)
        base = translate.mesh(replace(_models.layers(),
                                      field=md.ConstantField(500.0, 300.0, 400.0, 10.0)))
        m = _both(_surface(base, [(0, -2), (20, -2)]), md.WATER_TABLE, "w1")
        dry, wet = translate.to_engine(base), translate.to_engine(m)
        p = wet.stages[0].pore_pressures
        _close([s[k] for s in wet.initial_stresses for k in range(4)],
               [s[k] + (q if k < 3 else 0.0) for s, q in zip(dry.initial_stresses, p)
                for k in range(4)], 1000.0)
        body = translate.mesh(_models.layers(loading=md.BODY_FORCE))
        m = _both(_surface(body, [(0, -2), (20, -2)]), md.WATER_TABLE, "w1")
        assert translate.to_engine(m).initial_stresses is None


class TestEverySettingMovesIt:
    def test_rule_7(self):
        m = _both(_surface(MESHED, [(0, -1), (20, -6)]), md.WATER_TABLE, "w1")
        m = stages.insert_stage(m, 1, "2")
        base = _engine(m)[0]

        def p(x, stage=0):
            return _engine(x)[0].stages[stage].pore_pressures

        def u(x):
            return _engine(x)[0].stages[0].unit_weights

        ref = base.stages[0].pore_pressures
        assert p(edit.set_water(m, gamma_w=10.0)) != ref
        assert p(edit.set_water(m, default_hu=0.5)) != ref
        assert p(edit.set_water(m, auto_hu=True)) != ref
        assert p(edit.set_hydraulic(m, "top", hu=0.5)) != ref
        assert p(edit.set_hydraulic(m, "top", auto_hu=True)) != ref
        assert p(edit.set_hydraulic(m, "top", pore_pressure=md.PORE_RU, ru=0.3)) != ref
        assert p(edit.set_hydraulic(m, "top", pore_pressure=md.PORE_CONSTANT,
                                    constant_u=5.0)) != ref
        other = _surface(m, [(0, -3), (20, -3)])
        assert p(stages.set_water_surface(other, "top", "2", "w2"), 1) != base.stages[1].pore_pressures
        sat = edit.set_material(m, "top", sat_unit_weight=20.0, use_sat_unit_weight=True)
        assert u(sat) != u(edit.set_material(sat, "top", sat_unit_weight=21.0))
        pts = [(0.0, -10.0, 1.0), (20.0, -10.0, 3.0), (10.0, 0.0, 0.0), (5.0, -5.0, 2.5)]
        g = edit.set_water_grid(MESHED, pts)
        assert p(g) != p(edit.set_water_grid(g, interpolation="idw"))


class TestWhatDecides:
    def test_the_water_is_said(self):
        assert translate.water_values(MESHED) == []
        m = _both(_surface(MESHED, [(0, -2), (20, -2)]), md.WATER_TABLE, "w1")
        m = edit.set_material(m, "top", sat_unit_weight=20.0, use_sat_unit_weight=True)
        m = edit.set_water_grid(m, [(0, 0, 1)])
        said = {str(what): value for what, value, _why in translate.water_values(m)}
        assert said["water: unit weight of the water"] == 9.81
        assert said["material 'top': water surface by stage"] == {"1": "w1"}
        assert said["material 'top': saturated unit weight"] == 20.0
        assert said["water: grid of pressures (total_head, 1 points)"] == "tps"
        assert "water: suction" in said
        assert all(v in [str(w) for w, *_ in translate.deciding_values(m)] for v in said)


MESHED_LOADS = translate.to_engine(MESHED).stages[0].edge_loads
