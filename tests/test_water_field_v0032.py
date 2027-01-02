# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.32 (spec 010, T7; D6, D16-7) — the gravitational field with the real
ground surface (``TI-GRAV``) and the water in the gravitational fields.

Invariants protected:

* **flat ground, the strata field**: on the two horizontal layers the field
  with the real surface is the field of horizontal strata with the same
  unit weights, K and Kz (JCZ 2007, Eqs. 13.1 and 13.5), at every point;
* **identity 7, elastic**: with K = Kz = nu / (1 - nu) of each material
  (Davis and Selvadurai 2002, Eq. 2.29 and p. 38) the field is in
  equilibrium with the weight and the sides held, and the first stage, with
  field and weight, moves nothing: dry; with a water table on the contact
  and the saturated weight below it; with water ponded over the ground;
* **K on the effective stress** (D6): in the field of strata with water,
  sigma'_h = K sigma'_v and sigma'_v = sigma_v - u at every point;
* **identity 7, the strength reduction** (Griffiths and Lane 1999, p. 390;
  spec 009, D13): on the slope of case 019, coarse, associated, the weight as
  the field with the real surface and the weight loaded from zero give the
  same interval;
* **the initial state is before any excavation**: a layer excavated in the
  first stage weighs in the field;
* **what it needs is said**: a material that starts with the field and has
  no K or Kz is refused by name; the field is of plane strain;
* **the file, the operation and the report** keep it and say it;
* **rule 7**: K and Kz of a material move its points' stresses, and only
  theirs.
"""
from __future__ import annotations

import json
from dataclasses import replace

import _cases_model as cm
import _models
from ogr_fem2d import api
from ogr_fem2d.api.workspace import Held
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.initial_stress import Stratum, integration_point_coordinates
from ogr_fem2d.model import edit, ogr_file, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.report import info

K_TOP, K_BOTTOM = 0.3 / 0.7, 0.25 / 0.75        # nu / (1 - nu) of the two layers


def _surface_field(m, k_top=K_TOP, k_bottom=K_BOTTOM, kz_top=None, kz_bottom=None):
    m = edit.set_material(m, "top", k=k_top, kz=k_top if kz_top is None else kz_top)
    m = edit.set_material(m, "bottom", k=k_bottom, kz=k_bottom if kz_bottom is None else kz_bottom)
    return edit.set_field(m, md.SurfaceGravityField())


def _water(m, level, saturated=None):
    m = edit.set_water_surface(m, None, vertices=[(0, level), (20, level)])
    for x in ("top", "bottom"):
        m = edit.set_hydraulic(m, x, "w1", pore_pressure=md.WATER_TABLE)
    if saturated:
        m = edit.set_material(m, "bottom", sat_unit_weight=saturated, use_sat_unit_weight=True)
    return m


def _close(a, b, scale, rel=1e-9):
    worst = max(abs(x - y) for s, t in zip(a, b) for x, y in zip(s, t))
    assert worst <= rel * scale, worst / scale


class TestOnFlatGround:
    def test_the_strata_field(self):
        strata = _models.layers()
        m = _surface_field(strata, 0.6, 0.5, 0.7, 0.45)
        a = translate.to_engine(translate.mesh(strata)).initial_stresses
        b = translate.to_engine(translate.mesh(m)).initial_stresses
        _close(a, b, 24.0 * 10)

    def test_elastic_k_moves_nothing(self):
        for label, m in (("dry", _surface_field(_models.layers())),
                         ("water table on the contact", _water(_surface_field(_models.layers()),
                                                               -4.0, 26.0)),
                         ("ponded water", _water(_surface_field(_models.layers()), 2.0))):
            out = analysis.run(translate.to_engine(translate.mesh(m)))[0]
            assert max(abs(u) for u in out.displacement) <= 1e-12, label

    def test_k_on_the_effective_stress_in_the_strata_field(self):
        m = _water(_models.layers(), -2.0)
        e = translate.to_engine(translate.mesh(m))
        per = e.n_points // len(e.elements)
        p = e.stages[0].pore_pressures
        for g, ((x, y), s) in enumerate(zip(integration_point_coordinates(e), e.initial_stresses)):
            corners = [e.nodes[n][1] for n in e.elements[g // per][:3]]
            k, kz = (0.6, 0.7) if sum(corners) / 3.0 > -4.0 else (0.5, 0.45)
            sv = 18.0 * -y if y >= -4.0 else 18.0 * 4.0 + 24.0 * (-4.0 - y)
            eff = -(sv - p[g])
            _close([s], [(k * eff, eff, kz * eff, 0.0)], 24.0 * 10)


class TestTheInitialState:
    def test_before_any_excavation(self):
        # the top layer excavated in the first stage still weighs on the
        # initial state: the field is of the state before the first stage
        m = _surface_field(_models.layers())
        m = replace(m, assignments=(replace(m.assignments[0], excavated=(True,)),
                                    m.assignments[1]))
        e = translate.to_engine(translate.mesh(m))
        per = e.n_points // len(e.elements)
        for g, ((x, y), s) in enumerate(zip(integration_point_coordinates(e), e.initial_stresses)):
            if e.element_material[g // per] == 1:
                sv = 18.0 * 4.0 + 24.0 * (-4.0 - y)
                _close([s], [(-K_BOTTOM * sv, -sv, -K_BOTTOM * sv, 0.0)], 24.0 * 10)


class TestTheStrengthReduction:
    def test_the_weight_as_the_field_or_from_zero(self):
        name = "019-talud-c-phi-griffiths-lane-ssr"
        base = edit.set_ssr(cm.model_slope(name, 4.0), tolerance=0.01)
        nu = base.materials[0].nu
        k = nu / (1.0 - nu)
        field = edit.set_field(edit.set_material(base, "soil", initial_loading=md.FIELD_AND_BODY,
                                                 k=k, kz=k), md.SurfaceGravityField())
        out = []
        for m in (base, field):
            m = translate.mesh(m)
            si = translate.ssr_input(m)
            r = sr.run(translate.to_engine(m), si.stage, si.settings, si.reduce, si.elastic,
                       variant=RUST).result
            assert r.reason == sr.FOUND
            out.append(r.interval)
        assert out[0] == out[1], out


class TestWhatItNeeds:
    def test_k_and_kz(self):
        m = edit.set_field(_models.layers(), md.SurfaceGravityField())
        try:
            translate.to_engine(translate.mesh(m))
        except md.ModelError as err:
            assert {p.where for p in err.problems} == {"material 'top'", "material 'bottom'"}
            assert all(p.rule == "field" for p in err.problems)
        else:
            raise AssertionError("accepted")
        # a material that does not start with the field needs none
        body = edit.set_field(_models.layers(loading=md.BODY_FORCE), md.SurfaceGravityField())
        assert translate.to_engine(translate.mesh(body)).initial_stresses is None

    def test_axisymmetry_too(self):
        # refused until the v0.0.213 (spec 042, REP-30; its identity, in
        # test_new_model_v0213)
        m = replace(_models.layers(), field=md.SurfaceGravityField(), analysis=md.AXISYMMETRIC)
        assert not any(p.rule == "field" for p in md.problems(m))


class TestKept:
    def test_the_file(self):
        m = _surface_field(_models.layers())
        text = ogr_file.dumps(m)
        assert json.loads(text)["field_stress"] == {"kind": "gravitational_surface"}
        assert ogr_file.loads(text) == m

    def test_the_operation_and_the_report(self):
        ws = api.workspace()
        pid = ws.add(Held(_models.layers())).id
        api.call(ws, "field_set", project_id=pid, kind="gravity_surface")
        api.call(ws, "material_set", project_id=pid, material="top", k=0.5, kz=0.55)
        m = ws.get(pid).project.model
        assert m.field == md.SurfaceGravityField() and m.material("top").k == 0.5
        field = next(s for s in info.report(m) if s.key == "field")
        said = [str(v) for row in field.rows for v in row]
        assert any("real ground surface" in v for v in said), said
        assert any(v == "K 0.5, Kz 0.55" for v in said), said


class TestRule7:
    def test_k_and_kz_move_their_points(self):
        base = _surface_field(_models.layers())
        e = translate.to_engine(translate.mesh(base))
        per = e.n_points // len(e.elements)
        top = [e.element_material[g // per] == 0 for g in range(e.n_points)]
        for change in (dict(k=0.9), dict(kz=0.9)):
            other = translate.to_engine(translate.mesh(edit.set_material(base, "top", **change)))
            moved = [a != b for a, b in zip(e.initial_stresses, other.initial_stresses)]
            # only points of the top layer (on the ground sigma_v = 0: unmoved)
            assert any(moved) and all(t for mv, t in zip(moved, top) if mv), change
