# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.79 (spec 020, part B: T5 to T8) — the seismic, the tension cracks, the
power curve and the variations with depth in the model, the file, the
translation, the opening of OGR Slip2D and the operations.

Invariants protected:

* **the file** (version 15, D16): kh and kv, the variations, the power curve
  and the cracks with their water are written and read back the same; a
  file of version 14 is read with none of them; the fingerprint of a model
  without them does not move, and each of them moves it;
* **the rules**: a crack closed or with x going back, the water of a crack
  that does not exist or with a value that does nothing, a variation of a
  parameter that does not vary, without its datum or with a rate of nought,
  the power curve out of its ranges, a seismic coefficient not finite;
* **the translation**: kh and kv reach the stages of the engine; a variation
  gives every point its value (a datum and the top of a horizontal stratum,
  the same; the core's cut-off; a negative value refused with its point);
  the zone above a crack takes sigma_t = 0 (the same laws as a material with
  sigma_t = 0 in the band), and its water the pressure gamma_w (y_w - y), the
  larger with that of a water table; another law in the zone is refused;
  rule 7: each mode of the water moves the pressure;
* **the opening of Slip2D** (D20): the seismic with the sign of the direction
  of failure and kv turned, the crack with its water and the band assigned,
  the power curve, the undrained strengths as Mohr-Coulomb with phi = 0 and
  their variation;
* **the operations**: stage_seismic (and onward), tension_crack_set, the
  boundary of kind tension_crack, material_set with the power curve and
  the variations; the water of a crack goes with its boundary.
"""
from __future__ import annotations

import math
import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np

import _format
from ogr_core.geometry.boundary import Boundary
from ogr_core.geometry.boundary_type import BoundaryType
from ogr_core.geometry.primitives import Polyline, Vertex
from ogr_core.materials import Material
from ogr_core.materials.builtin_models import (MohrCoulomb, PowerCurve,
                                               UndrainedDepthFromLayerTop)
from ogr_core.project.project import Project

from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.initial_stress import integration_point_coordinates
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import fingerprint, import_slip2d, ogr_file, translate
from ogr_fem2d.model import model as md

CONTOUR = ((20.0, 20.0), (70.0, 20.0), (70.0, 35.0), (50.0, 35.0), (30.0, 25.0), (20.0, 25.0))
CRACK = ((20.0, 21.0), (30.0, 21.0), (50.0, 31.0), (70.0, 31.0))


def _slope(crack=False, water=None, law=md.MOHR_COULOMB, h=2.5, kh=0.0, variations=(),
           band_material=None) -> md.Model:
    """The slope of ACADS 1(b) (the case 056), meshed: with the crack line
    (kind tension_crack, or a material boundary with ``band_material`` in the
    band) and its water."""
    boundaries = [md.Boundary("ext", md.EXTERNAL, CONTOUR, True)]
    assignments = [md.Assignment((45.0, 21.0), "soil", (False,))]
    if crack or band_material:
        kind = md.TENSION_CRACK if crack else md.MATERIAL
        boundaries[0] = replace(boundaries[0], vertices=CONTOUR[:5] + ((20.0, 25.0),))
        ext = list(CONTOUR)
        ext = [(20.0, 20.0), (70.0, 20.0), (70.0, 31.0), (70.0, 35.0), (50.0, 35.0),
               (30.0, 25.0), (20.0, 25.0), (20.0, 21.0)]
        boundaries = [md.Boundary("ext", md.EXTERNAL, tuple(ext), True),
                      md.Boundary("crk1", kind, CRACK, False)]
        assignments.append(md.Assignment((40.0, 29.0), band_material or "soil", (False,)))
    params = dict(cohesion=32.0, phi=10.0, psi=10.0) if law == md.MOHR_COULOMB else dict(
        pc_a=3.39344, pc_b=0.6, pc_d=0.152, pc_dilation=1.0)
    soil = md.Material("soil", "Terreno", 1e5, 0.3, unit_weight=20.0,
                       initial_loading=md.BODY_FORCE, law=law, variations=variations, **params)
    materials = [soil]
    if band_material:
        materials.append(replace(soil, id=band_material, tension=0.0))
    m = md.Model(boundaries=tuple(boundaries), materials=tuple(materials),
                 stages=(md.Stage("1", "Stage 1", kh=kh),), assignments=tuple(assignments),
                 tension_cracks=(water,) if water else (),
                 mesh_settings=g.MeshSettings(kind=g.UNIFORM, size=h))
    return translate.mesh(m)


# ----------------------------------------------------------------- the file
class TestTheFile:
    def _full(self) -> md.Model:
        m = _slope(crack=True, water=md.TensionCrack("crk1", md.CRACK_PERCENT, 50.0), kh=-0.15,
                   variations=(md.Variation("E", md.DATUM, 35.0, 1000.0, 3e5),
                               md.Variation("cohesion", md.LAYER_TOP, None, 2.0, None)))
        return replace(m, stages=(replace(m.stages[0], kv=0.05),))

    def test_it_is_read_back_the_same(self):
        m = self._full()
        text = ogr_file.dumps(m)
        assert '"format_version": 31' in text
        back = ogr_file.loads(text)
        assert back == m
        assert ogr_file.dumps(back) == text
        pc = _slope(law=md.POWER_CURVE)
        assert ogr_file.loads(ogr_file.dumps(pc)) == pc

    def test_a_file_of_version_14_has_none_of_it(self):
        import json
        m = _slope()
        d = ogr_file.to_dict(m)
        d["format_version"] = 14
        d.pop("tension_cracks")
        d.pop("ubiquitous")                             # spec 025
        d.pop("statistics")                             # spec 027
        _format.without_25(d)                           # spec 028
        for s in d["stages"]:
            s.pop("kh"), s.pop("kv")
        for x in d["materials"]:
            x.pop("variations")
            x.pop("families")
        back = ogr_file.from_dict(json.loads(json.dumps(d)))
        assert back == m

    def test_the_fingerprint(self):
        m = _slope(crack=True)
        base = fingerprint.model_fingerprint(m)
        # a model without them keeps the fingerprint: the keys are out
        d = ogr_file.to_dict(_slope())
        assert "stage_seismic" not in str(base)
        moved = [replace(m, stages=(replace(m.stages[0], kh=0.1),)),
                 replace(m, tension_cracks=(md.TensionCrack("crk1", md.CRACK_FILLED),)),
                 replace(m, materials=(replace(m.materials[0], variations=(
                     md.Variation("E", md.DATUM, 30.0, 10.0),)),))]
        for x in moved:
            assert fingerprint.model_fingerprint(x) != base
        renamed = replace(m, boundaries=(m.boundaries[0], replace(m.boundaries[1], name="z")))
        assert fingerprint.model_fingerprint(renamed) == base
        assert d["tension_cracks"] == []


# ----------------------------------------------------------------- the rules
def _rules(m) -> set:
    return {p.rule for p in md.problems(m)}


class TestTheRules:
    def test_the_crack_lines(self):
        m = _slope(crack=True)
        back = replace(m.boundaries[1], vertices=((20.0, 21.0), (30.0, 21.0), (25.0, 26.0)))
        assert "crack" in _rules(replace(m, boundaries=(m.boundaries[0], back), mesh=None))
        closed = replace(m.boundaries[1], closed=True)
        assert "crack" in _rules(replace(m, boundaries=(m.boundaries[0], closed), mesh=None))

    def test_the_water_of_a_crack(self):
        m = _slope(crack=True)
        for bad in (md.TensionCrack("nope", md.CRACK_FILLED),
                    md.TensionCrack("crk1", "flooded"),
                    md.TensionCrack("crk1", md.CRACK_ELEVATION),
                    md.TensionCrack("crk1", md.CRACK_FILLED, elevation=30.0),
                    md.TensionCrack("crk1", md.CRACK_PERCENT, 120.0)):
            assert "crack" in _rules(replace(m, tension_cracks=(bad,))), bad

    def test_the_variations(self):
        m = _slope()
        soil = m.materials[0]
        for bad in (md.Variation("phi", md.DATUM, 30.0, 1.0),
                    md.Variation("E", md.DATUM, None, 1.0),
                    md.Variation("E", md.DATUM, 30.0, 0.0),
                    md.Variation("E", md.LAYER_TOP, 30.0, 1.0),
                    md.Variation("E", "surface", None, 1.0)):
            assert "variation" in _rules(replace(m, materials=(replace(soil, variations=(bad,)),)))
        twice = (md.Variation("E", md.DATUM, 30.0, 1.0),) * 2
        assert "variation" in _rules(replace(m, materials=(replace(soil, variations=twice),)))
        hb = replace(soil, law=md.ELASTIC_LAW, cohesion=None, phi=None, psi=0.0,
                     variations=(md.Variation("cohesion", md.DATUM, 30.0, 1.0),))
        assert "variation" in _rules(replace(m, materials=(hb,)))

    def test_the_power_curve_and_the_seismic(self):
        m = _slope(law=md.POWER_CURVE)
        soil = m.materials[0]
        for bad in (dict(pc_b=0.5), dict(pc_b=1.1), dict(pc_a=-1.0), dict(pc_d=-0.1),
                    dict(pc_dilation=2.0)):
            assert "material" in _rules(replace(m, materials=(replace(soil, **bad),))), bad
        assert "seismic" in _rules(replace(m, stages=(replace(m.stages[0], kh=math.nan),)))


# ------------------------------------------------------------ the translation
def _points(engine):
    return integration_point_coordinates(engine)


class TestTheTranslation:
    def test_the_seismic_reaches_the_engine(self):
        m = _slope(kh=-0.2)
        m = replace(m, stages=(replace(m.stages[0], kv=0.1),))
        assert translate.to_engine(m).stages[0].seismic == (-0.2, 0.1)
        assert translate.to_engine(_slope()).stages[0].seismic == (0.0, 0.0)

    def test_a_datum_and_the_top_of_a_horizontal_layer_agree(self):
        # the top of the band below the crack is not horizontal; a model of one
        # horizontal layer: the region from y = 20 to 35 at x >= 50 has its top at 35
        flat = (md.Variation("E", md.DATUM, 35.0, 2000.0),)
        top = (md.Variation("E", md.LAYER_TOP, None, 2000.0),)
        a = translate.to_engine(_slope(variations=flat))
        b = translate.to_engine(_slope(variations=top))
        xy = _points(a)
        ya = dict(a.materials[0].point_values)["young"]
        yb = dict(b.materials[0].point_values)["young"]
        for g_, (x, y) in enumerate(xy):
            if x > 50.0:
                assert math.isclose(ya[g_], yb[g_], rel_tol=1e-12), (x, y)
                assert math.isclose(ya[g_], 1e5 + 2000.0 * (35.0 - y), rel_tol=1e-12)
            elif 30.0 < x < 50.0:
                # under the slope the layer's top is the slope, lower than 35
                assert yb[g_] < ya[g_]

    def test_the_cut_off_and_a_negative_value(self):
        capped = (md.Variation("cohesion", md.DATUM, 35.0, 1.0, 40.0),)
        e = translate.to_engine(_slope(variations=capped))
        cs = [v for v in dict(e.materials[0].point_values)["cohesion"] if v is not None]
        assert max(cs) == 40.0 and min(cs) >= 32.0
        falling = (md.Variation("cohesion", md.DATUM, 35.0, -5.0),)
        try:
            translate.to_engine(_slope(variations=falling))
        except md.ModelError as err:
            assert any("point" in p.where and "cannot be negative" in p.message
                       for p in err.problems), err.problems
        else:
            raise AssertionError("a negative cohesion was not refused")
        floor = (md.Variation("cohesion", md.DATUM, 35.0, -5.0, 1.0),)
        e = translate.to_engine(_slope(variations=floor))
        assert min(v for v in dict(e.materials[0].point_values)["cohesion"]
                   if v is not None) == 1.0

    def test_a_dry_crack_is_a_band_with_no_tension(self):
        a = translate.to_engine(_slope(crack=True))
        b = translate.to_engine(_slope(band_material="band"))
        assert a.nodes == b.nodes and a.elements == b.elements
        per = a.n_points // len(a.elements)
        for e in range(len(a.elements)):
            for g_ in range(e * per, (e + 1) * per):
                la = em.law_at(a.materials[a.element_material[e]], g_)
                lb = em.law_at(b.materials[b.element_material[e]], g_)
                assert la == lb, (e, la, lb)
        assert a.stages[0].pore_pressures is None

    def test_a_filled_crack_is_the_hydrostatic_pressure_of_its_column(self):
        m = _slope(crack=True, water=md.TensionCrack("crk1", md.CRACK_FILLED))
        e = translate.to_engine(m)
        p = e.stages[0].pore_pressures
        xy = _points(e)
        per = e.n_points // len(e.elements)
        from ogr_fem2d.model import cracks
        zone = cracks.zone(m, e.nodes, e.elements)
        ground = lambda x: 25.0 if x <= 30 else (35.0 if x >= 50 else 25.0 + (x - 30) / 2)
        checked = 0
        for g_, (x, y) in enumerate(xy):
            if zone[g_ // per] is None:
                assert p[g_] == 0.0
            else:
                # the ground is found on the mesh a hair to each side of x (water._Mesh)
                assert math.isclose(p[g_], 9.81 * max(ground(x) - y, 0.0), rel_tol=1e-6,
                                    abs_tol=1e-5), (x, y, p[g_])
                checked += 1
        assert checked > 50

    def test_every_mode_of_the_water_moves_the_pressure(self):
        def total(water):
            e = translate.to_engine(_slope(crack=True, water=water))
            return sum(e.stages[0].pore_pressures or ())
        values = [total(None), total(md.TensionCrack("crk1", md.CRACK_FILLED)),
                  total(md.TensionCrack("crk1", md.CRACK_PERCENT, 50.0)),
                  total(md.TensionCrack("crk1", md.CRACK_ELEVATION, elevation=33.0)),
                  total(md.TensionCrack("crk1", md.CRACK_DEPTH, depth=1.0))]
        assert values[0] == 0.0
        assert len(set(values)) == len(values), values

    def test_the_crack_water_and_a_water_table_take_the_larger(self):
        m = _slope(crack=True, water=md.TensionCrack("crk1", md.CRACK_FILLED))
        soil = replace(m.materials[0], pore_pressure=md.WATER_TABLE, water_surfaces=("w",))
        wt = md.WaterSurface("w", md.WATER_TABLE, ((20.0, 30.0), (70.0, 30.0)))
        both = replace(m, materials=(soil,), water_surfaces=(wt,))
        only_wt = replace(both, tension_cracks=())
        p_both = translate.to_engine(both).stages[0].pore_pressures
        p_wt = translate.to_engine(only_wt).stages[0].pore_pressures
        p_crack = translate.to_engine(m).stages[0].pore_pressures
        assert np.allclose(p_both, np.maximum(p_wt, p_crack), rtol=0, atol=1e-9)

    def test_another_law_in_the_zone_is_refused(self):
        m = _slope(crack=True)
        elastic = replace(m.materials[0], law=md.ELASTIC_LAW, cohesion=None, phi=None, psi=0.0)
        try:
            translate.to_engine(replace(m, materials=(elastic,)))
        except md.ModelError as err:
            assert any(p.rule == "crack" for p in err.problems)
        else:
            raise AssertionError("an elastic material in the zone was not refused")

    def test_the_power_curve_in_the_zone_has_no_d(self):
        e = translate.to_engine(_slope(crack=True, law=md.POWER_CURVE))
        d = dict(e.materials[0].point_values)["d"]
        assert {v for v in d if v is not None} == {0.0}
        assert e.materials[0].law.d == 0.152

    def test_what_decides_the_result_says_it(self):
        m = _slope(crack=True, water=md.TensionCrack("crk1", md.CRACK_FILLED), kh=-0.1,
                   variations=(md.Variation("E", md.DATUM, 35.0, 10.0),))
        text = " ".join(str(w) + " " + str(v) for w, v, _why in translate.deciding_values(m))
        for word in ("kh, kv", "tension crack", "with depth"):
            assert word in text, word


# ----------------------------------------------------------- opening Slip2D
V = Vertex


def _project(direction="R2L", crack=True, strength=None):
    p = Project("talud")
    for b in (Boundary(polyline=Polyline([V(*q) for q in CONTOUR], closed=True),
                       btype=BoundaryType.EXTERNAL),):
        p.add_boundary(b)
    if crack:
        p.add_boundary(Boundary(polyline=Polyline([V(*q) for q in CRACK], closed=False),
                                btype=BoundaryType.TENSION_CRACK))
    soil = Material(name="suelo", strength=strength or MohrCoulomb(cohesion=32,
                                                                    friction_angle=10),
                    unit_weight=20)
    p.materials = [soil]
    p.assign_material_at(45, 22, soil.id)
    p.seismic.kh, p.seismic.kv, p.seismic.enabled = 0.15, 0.05, True
    from ogr_core.project.units import FailureDirection
    p.settings.units.failure_direction = FailureDirection(direction)
    from ogr_core.geometry.tension_crack import WaterLevelMode
    p.tension_crack_properties.mode = WaterLevelMode.FILLED
    return p


def _open(project):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "talud.ogr"
        project.save(path)
        return import_slip2d.open_slip2d(path)


class TestOpeningSlip2D:
    def test_the_seismic_with_its_sign(self):
        m, report = _open(_project("R2L", crack=False))
        assert (m.stages[0].kh, m.stages[0].kv) == (-0.15, -0.05)
        m, _ = _open(_project("L2R", crack=False))
        assert m.stages[0].kh == 0.15

    def test_the_crack_its_water_and_its_band(self):
        m, report = _open(_project())
        cracks_ = [b for b in m.boundaries if b.kind == md.TENSION_CRACK]
        assert len(cracks_) == 1 and m.tension_cracks[0].water == md.CRACK_FILLED
        assert len(m.assignments) == 2
        e = translate.to_engine(translate.mesh(replace(m, materials=tuple(
            replace(x, E=1e5, nu=0.3) for x in m.materials),
            mesh_settings=g.MeshSettings(kind=g.UNIFORM, size=2.5))))
        assert e.stages[0].pore_pressures is not None

    def test_the_power_curve_and_the_undrained(self):
        m, _ = _open(_project(crack=False, strength=PowerCurve(a=2.0, b=0.7, c=0.0, d=0.5,
                                                               waviness=0.0)))
        x = m.materials[0]
        assert (x.law, x.pc_a, x.pc_b, x.pc_d) == (md.POWER_CURVE, 2.0, 0.7, 0.5)
        m, report = _open(_project(crack=False, strength=PowerCurve(a=2.0, b=0.7, c=3.0, d=0.5,
                                                                    waviness=0.0)))
        assert m.materials[0].law == md.ELASTIC_LAW
        layer = UndrainedDepthFromLayerTop(cohesion_top=20.0, cohesion_change=2.0, cutoff=60.0,
                                           cutoff_enabled=True)
        m, _ = _open(_project(crack=False, strength=layer))
        x = m.materials[0]
        assert (x.law, x.phi, x.cohesion) == (md.MOHR_COULOMB, 0.0, 20.0)
        assert x.variations == (md.Variation("cohesion", md.LAYER_TOP, None, 2.0, 60.0),)


# ------------------------------------------------------------ the operations
class TestTheOperations:
    def test_the_operations(self):
        from ogr_fem2d import api
        ws = api.workspace()

        def c(name, /, **kw):
            return api.call(ws, name, project_id=pid, **kw)
        pid = api.call(ws, "project_new", name="Grieta")["project_id"]
        c("boundary_add", type="external", boundary="ext",
          points_xy=[list(p) for p in CONTOUR])
        got = c("boundary_add", type="tension_crack", points_xy=[list(p) for p in CRACK])
        crack = got["boundary"]
        assert crack.startswith("crk")
        soil = c("material_set", name="Suelo", E=1e5, nu=0.3, law="power_curve", pc_a=2.0,
                 pc_b=0.7, pc_d=0.5, pc_dilation=0.5,
                 variations=[{"parameter": "E", "reference": "datum", "datum": 35.0,
                              "rate": 100.0}])["material"]
        c("stage_add")
        c("stage_add")
        c("stage_seismic", stage="2", kh=-0.1, kv=0.02, onward=True)
        c("tension_crack_set", boundary=crack, water="percent_filled", percent=40.0)
        m = ws.get(pid).project.model
        assert [(s.kh, s.kv) for s in m.stages] == [(0.0, 0.0), (-0.1, 0.02), (-0.1, 0.02)]
        assert m.tension_cracks == (md.TensionCrack(crack, md.CRACK_PERCENT, 40.0),)
        x = m.material(soil)
        assert (x.law, x.pc_a, x.pc_b, x.pc_d, x.pc_dilation) == (md.POWER_CURVE, 2.0, 0.7,
                                                                   0.5, 0.5)
        assert x.variations == (md.Variation("E", md.DATUM, 35.0, 100.0, None),)
        c("material_set", material=soil, variations=[])
        assert ws.get(pid).project.model.material(soil).variations == ()
        # another law takes the curve away, its ratio back to its default
        c("material_set", material=soil, law="mohr_coulomb", cohesion=10.0, phi=30.0)
        x = ws.get(pid).project.model.material(soil)
        assert (x.pc_a, x.pc_b, x.pc_d) == (None, None, None)

    def test_the_edits(self):
        m = _slope(crack=True)
        m2 = ed.set_tension_crack(m, md.TensionCrack("crk1", md.CRACK_DEPTH, depth=2.0))
        assert m2.tension_cracks == (md.TensionCrack("crk1", md.CRACK_DEPTH, depth=2.0),)
        assert ed.set_tension_crack(m2, md.TensionCrack("crk1")).tension_cracks == ()
        gone = ed.delete_boundary(replace(m2, mesh=None), "crk1")
        assert gone.tension_cracks == ()
        kind = ed.set_boundary_kind(replace(m2, mesh=None), "crk1", md.MATERIAL)
        assert kind.tension_cracks == ()
        try:
            ed.set_tension_crack(m, md.TensionCrack("ext", md.CRACK_FILLED))
        except md.ModelError:
            pass
        else:
            raise AssertionError("the water of a crack on the external boundary")
