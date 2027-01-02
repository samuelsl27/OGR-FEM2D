# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.209 (spec 041, D3, D13) — the water of a tension crack up to a water
table or a piezometric line, and the version 36 of the file.

Invariants protected:

* **a horizontal surface at y is «filled below the elevation» y**, bit for
  bit, with a water table and with a piezometric line;
* **an inclined one**, point by point: gamma_w (y_s(x) - y) above the
  bottom of the crack, never above the ground nor below the crack;
* **the crack does not take the water of the surface outside its zone**: a
  material that names no surface stays dry under it (the mode moves only
  the crack, and is not the water of the ground);
* **refused**: a surface that does not exist, of the other kind, none with a
  mode that needs it, one with a mode that does not, one that does not
  cover the zone; and deleting a surface that a crack uses;
* **the file**: read back the same; of version 35, without it; the
  fingerprint does not move with the id of the surface, and does with its
  heights;
* **the opening of Slip2D** brings both modes, with its first water table or
  the line it names; a line that is not there leaves the crack dry, said;
* **the operation and the dialog** set it, and the dialog says it in
  Spanish.
"""
from __future__ import annotations

import os
from dataclasses import replace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np  # noqa: E402

import _format  # noqa: E402
import test_ssr_complements_model_v0079 as tm  # noqa: E402
from ogr_core.geometry.boundary import Boundary  # noqa: E402
from ogr_core.geometry.boundary_type import BoundaryType  # noqa: E402
from ogr_core.geometry.primitives import Polyline, Vertex  # noqa: E402
from ogr_core.geometry.tension_crack import WaterLevelMode  # noqa: E402
from ogr_fem2d.engine.initial_stress import integration_point_coordinates  # noqa: E402
from ogr_fem2d.model import cracks, fingerprint, ogr_file, translate  # noqa: E402
from ogr_fem2d.model import edit as ed  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402

KINDS = ((md.CRACK_WATER_TABLE, md.WATER_TABLE), (md.CRACK_PIEZOMETRIC, md.PIEZOMETRIC))
LEVEL = ((15.0, 30.0), (75.0, 30.0))
SLOPED = ((15.0, 21.0), (75.0, 36.0))


def _model(mode, kind, vertices=LEVEL):
    m = ed.set_water_surface(tm._slope(crack=True), "s1", kind, vertices)
    return ed.set_tension_crack(m, md.TensionCrack("crk1", mode, surface="s1"))


def _pressures(m):
    e = translate.to_engine(m)
    return e, e.stages[0].pore_pressures


def _refused(rule, call):
    try:
        call()
    except md.ModelError as err:
        assert any(p.rule == rule for p in err.problems), err.problems
        return str(err)
    raise AssertionError("not refused")


class TestThePressure:
    def test_a_horizontal_one_is_an_elevation_bit_for_bit(self):
        _e, want = _pressures(tm._slope(crack=True, water=md.TensionCrack(
            "crk1", md.CRACK_ELEVATION, elevation=30.0)))
        assert max(want) > 10.0
        for mode, kind in KINDS:
            assert _pressures(_model(mode, kind))[1] == want, mode

    def test_an_inclined_one_point_by_point(self):
        for mode, kind in KINDS:
            m = _model(mode, kind, SLOPED)
            e, p = _pressures(m)
            zone = cracks.zone(m, e.nodes, e.elements)
            elem, wet = e.point_elements(), 0
            for g, (x, y) in enumerate(integration_point_coordinates(e)):
                if zone[elem[g]] is None:
                    assert p[g] == 0.0
                    continue
                bottom = 21.0 if x <= 30.0 else min(31.0, 21.0 + 0.5 * (x - 30.0))
                top = 25.0 if x <= 30.0 else min(35.0, 25.0 + 0.5 * (x - 30.0))
                level = min(max(21.0 + 15.0 * (x - 15.0) / 60.0, bottom), top)
                want = m.water.gamma_w * max(0.0, level - y)
                assert abs(p[g] - want) < 1e-9, (x, y)
                wet += want > 0.0
            assert wet > 20

    def test_it_moves_the_number(self):
        dry = translate.to_engine(tm._slope(crack=True)).stages[0].pore_pressures
        a = _pressures(_model(*KINDS[0]))[1]
        b = _pressures(_model(*KINDS[0], SLOPED))[1]
        assert (dry is None or not np.any(dry)) and a != b


class TestWhatIsRefused:
    def test_the_surface(self):
        m = _model(*KINDS[0])

        def crack(**kw):
            return lambda: ed.set_tension_crack(m, md.TensionCrack("crk1", **kw))
        _refused("crack", crack(water=md.CRACK_WATER_TABLE, surface="other"))
        _refused("crack", crack(water=md.CRACK_WATER_TABLE))
        _refused("crack", crack(water=md.CRACK_PIEZOMETRIC, surface="s1"))
        _refused("crack", crack(water=md.CRACK_FILLED, surface="s1"))

    def test_one_that_does_not_cover_the_zone(self):
        m = _model(*KINDS[0], ((15.0, 30.0), (60.0, 30.0)))
        said = _refused("crack", lambda: translate.to_engine(m))
        assert "s1" in said and "crk1" in said and "cover" in said

    def test_deleting_it(self):
        said = _refused("in_use", lambda: ed.delete_water_surface(_model(*KINDS[0]), "s1"))
        assert "crk1" in said


class TestTheFile:
    def test_both_modes_are_read_back(self):
        for mode, kind in KINDS:
            m = _model(mode, kind)
            text = ogr_file.dumps(m)
            assert '"format_version": 37' in text
            assert ogr_file.loads(text) == m

    def test_one_of_version_35(self):
        import json
        m = tm._slope(crack=True, water=md.TensionCrack("crk1", md.CRACK_FILLED))
        d = _format.without_36(json.loads(ogr_file.dumps(m)))
        d["format_version"] = 35
        assert "surface" not in d["tension_cracks"][0]
        assert ogr_file.loads(json.dumps(d)) == m

    def test_the_fingerprint(self):
        m = _model(*KINDS[0])
        name = replace(m, water_surfaces=(replace(m.water_surfaces[0], id="z9"),),
                       tension_cracks=(replace(m.tension_cracks[0], surface="z9"),))
        assert fingerprint.model_fingerprint(name) == fingerprint.model_fingerprint(m)
        assert fingerprint.model_fingerprint(_model(*KINDS[0], SLOPED)) != fingerprint.model_fingerprint(m)


class TestOpeningSlip2D:
    def _project(self, mode, lines=(BoundaryType.WATER_TABLE,)):
        p = tm._project()
        ids = []
        for k, kind in enumerate(lines):
            b = Boundary(polyline=Polyline([Vertex(15.0, 30.0 + k), Vertex(75.0, 30.0 + k)],
                                           closed=False), btype=kind)
            p.add_boundary(b)
            ids.append(b.id)
        p.tension_crack_properties.mode = mode
        return p, ids

    def test_its_water_table(self):
        p, _ids = self._project(WaterLevelMode.USE_WATER_TABLE)
        m, _report = tm._open(p)
        c = m.tension_cracks[0]
        assert c.water == md.CRACK_WATER_TABLE
        assert m.water_surface(c.surface).vertices == LEVEL

    def test_the_piezometric_line_it_names(self):
        kind = BoundaryType.PIEZOMETRIC
        p, ids = self._project(WaterLevelMode.USE_PIEZOMETRIC, (kind, kind))
        p.tension_crack_properties.piezo_id = ids[1]
        m, _report = tm._open(p)
        c = m.tension_cracks[0]
        assert c.water == md.CRACK_PIEZOMETRIC
        assert m.water_surface(c.surface).vertices == ((15.0, 31.0), (75.0, 31.0))

    def test_a_line_that_is_not_there(self):
        p, _ids = self._project(WaterLevelMode.USE_PIEZOMETRIC)
        p.tension_crack_properties.piezo_id = "gone"
        m, report = tm._open(p)
        assert [c.water for c in m.tension_cracks] == [md.CRACK_DRY]
        assert any("crack" in str(x).lower() for x in report.not_brought), report.not_brought


class TestTheOperationAndTheDialog:
    def test_the_operation(self):
        from ogr_fem2d import api
        from ogr_fem2d.api.workspace import Held  # noqa: F401
        ws = api.workspace()
        pid = api.call(ws, "project_new", name="Grieta")["project_id"]

        def c(name, /, **kw):
            return api.call(ws, name, project_id=pid, **kw)
        c("boundary_add", type="external", boundary="ext",
          points_xy=[list(p) for p in tm.CONTOUR])
        crack = c("boundary_add", type="tension_crack",
                  points_xy=[list(p) for p in tm.CRACK])["boundary"]
        sid = c("water_surface_set", kind="water_table",
                vertices=[list(p) for p in LEVEL])["surface"]
        c("tension_crack_set", boundary=crack, water="use_water_table", surface=sid)
        got = ws.get(pid).project.model.tension_cracks
        assert got == (md.TensionCrack(crack, md.CRACK_WATER_TABLE, surface=sid),)

    def test_the_dialog(self):
        from test_gui_flow_v0065 import _Open
        m = ed.set_water_surface(tm._slope(crack=True), "s1", md.WATER_TABLE, LEVEL)
        with _Open(m) as o:
            d = o.w.crack_water_dialog()
            assert not d.surfaces[0].isEnabled() and d.surfaces[0].toolTip()
            d.modes[0].setCurrentIndex(d.modes[0].findData(md.CRACK_PIEZOMETRIC))
            assert not d.surfaces[0].isEnabled() and "Piezometric" in d.surfaces[0].toolTip()
            d.modes[0].setCurrentIndex(d.modes[0].findData(md.CRACK_WATER_TABLE))
            assert d.surfaces[0].isEnabled() and d.surfaces[0].currentData() == "s1"
            assert d.changes() == [{"boundary": "crk1", "water": md.CRACK_WATER_TABLE,
                                    "surface": "s1"}]
            d._accept()
            assert o.model.tension_cracks == (
                md.TensionCrack("crk1", md.CRACK_WATER_TABLE, surface="s1"),)
            d = o.w.crack_water_dialog()
            assert d.surfaces[0].currentData() == "s1" and d.changes() == []

    def test_in_spanish(self):
        from ogr_fem2d.gui import i18n as fem_i18n
        fem_i18n.install()
        from ogr_ui import i18n
        from ogr_ui.i18n import tr
        try:
            i18n.set_language("es")
            for text in ("Up to a water table", "Up to a piezometric line", "Water surface"):
                assert tr(text) != text
        finally:
            i18n.set_language("en")
