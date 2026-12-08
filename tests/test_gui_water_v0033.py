# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.33 (spec 010, part C: T11 to T13) — the water in the window: the
Groundwater menu, the water surfaces on the canvas, the dialogs of the water
of the materials, of the water settings and of the grid, the water fields of
Define Materials, the field with the real surface, and the quantities of the
interpretation.

Invariants protected:

* **the Groundwater menu has its entries** (no longer the disabled one of
  spec 006, D4), each mapped to its operation (D13), in Spanish too (rules
  2 and 3); the moving and deleting tools are disabled while there is no
  water surface, and say how to add one;
* **a water surface drawn reaches the model by its operation**
  (``water_surface_set``), one step to undo, of the kind of the action;
  open and of straight sides (an arc is refused, and one vertex is not
  enough, each said); by clicks or by the table of coordinates; when it
  ends, the materials that take it are asked (as P07) and go in the SAME
  step (``materials``), in every stage, with the method of its kind; a
  vertex moved and a surface deleted by a click on
  it, by their operations; it is drawn with its kind (the item's data) and
  its tooltip says which materials use it; its symbol is an inverted
  triangle over the line, and its id is written; the water ponded under a
  water table is filled, and only there (D4);
* **Hydraulic Properties** shows the water of the material chosen and gives
  ONE ``hydraulic_set`` with what changed: the method with the surface of
  each stage, Hu of its own or the automatic one; the method's values
  only; a refusal is said in the dialog;
* **Water Settings** and **Pore Pressure Grid** give one ``water_settings``
  and one ``water_grid_set`` (the points typed or pasted, the kind and the
  interpolation), or ``water_grid_delete``;
* **Define Materials** gives the saturated weight, whether it is used, K and
  Kz by ``material_set``, and takes them away (``clear``);
* **Field Stress** offers the field with the real surface (``field_set``
  ``gravity_surface``) and shows it when the model has it;
* **the interpretation** offers the effective stresses and the pore
  pressure only for a model with water.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from ogr_ui import i18n as ui_i18n  # noqa: E402

import _models  # noqa: E402
from _settings import recent_kept  # noqa: E402
from ogr_fem2d.gui import inventory, menus  # noqa: E402
from ogr_fem2d.gui.canvas import controller as tc  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import ogr_file  # noqa: E402

APP = QApplication.instance() or QApplication([])
KEYS = ("water_table_add", "piezo_add", "water_move_vertex", "water_delete", "hydraulic",
        "water_settings", "water_grid")
LINE = ((0.0, -2.0), (10.0, -3.0), (20.0, -2.0))


class _Open:
    def __init__(self, m=None):
        self.m = m or _models.with_stages(_models.layers(), 2)

    def __enter__(self):
        self._recent = recent_kept()
        self._recent.__enter__()
        self.dir = tempfile.TemporaryDirectory()
        path = Path(self.dir.name) / "modelo.ogrfem2d"
        ogr_file.write(self.m, path)
        self.w = MainWindow()
        self.asked = []
        self.answer = []                 # the materials chosen when a surface is drawn

        def ask(kind):
            self.asked.append(kind)
            return self.answer
        self.w.ask_water_materials = ask
        self.w.open_path(str(path))
        return self

    def __exit__(self, *exc):
        self.w.confirm_discard = lambda: True
        self.w.close()
        self.dir.cleanup()
        self._recent.__exit__(*exc)

    @property
    def model(self) -> md.Model:
        return self.w.session.model

    def draw(self, key, points):
        self.w.actions_by_key[key].trigger()
        for p in points:
            self.w.tools.typed_point(*p)
        self.w.tools.key(Qt.Key.Key_Return)

    def status(self) -> str:
        return self.w.statusBar().currentMessage()


class TestTheMenu:
    def test_its_entries_and_their_operations(self):
        assert "Groundwater" not in menus.FUTURE
        # the first entries (the flow follows them since spec 017)
        assert list(KEYS) == [k for k in menus.MENUS["Groundwater"] if k != "-"][:len(KEYS)]
        assert {inventory.MAPPED[k] for k in KEYS} == {
            "water_surface_set", "water_surface_delete", "hydraulic_set", "water_settings",
            "water_grid_set"}
        with _Open() as o:
            acts = o.w.actions_by_key
            assert "soon_groundwater" not in acts
            for key in ("water_move_vertex", "water_delete"):
                assert not acts[key].isEnabled() and "no water surfaces" in acts[key].statusTip()
            o.draw("water_table_add", LINE)
            assert all(acts[k].isEnabled() for k in KEYS)

    def test_in_spanish(self):
        try:
            ui_i18n.set_language("es")
            w = MainWindow()
            w.act_new()
            assert w.actions_by_key["water_table_add"].text() == "Añadir nivel freático"
            assert all(w.actions_by_key[k] in w._menus["Groundwater"].actions() for k in KEYS)
            texts = [w.actions_by_key[k].text() for k in KEYS]
            assert len(set(texts)) == len(KEYS)
        finally:
            ui_i18n.set_language("en")
            w.confirm_discard = lambda: True
            w.close()


class TestTheSurfaces:
    def test_drawn_moved_and_deleted(self):
        with _Open() as o:
            o.draw("water_table_add", LINE)
            (s,) = o.model.water_surfaces
            assert (s.kind, s.vertices) == (md.WATER_TABLE, LINE)
            assert o.w.session.history()[0] == ["Water surface"]
            o.draw("piezo_add", ((0.0, 1.0), (20.0, 1.0)))
            assert o.model.water_surfaces[1].kind == md.PIEZOMETRIC
            item = o.w.view.water_items["w1"]
            assert item.data(0) == ("water", "w1", md.WATER_TABLE)
            assert "No material uses it" in item.toolTip()
            o.w.actions_by_key["water_move_vertex"].trigger()
            assert o.w.tools.mode == tc.MOVE_WATER_VERTEX
            o.w.tools.clicked(10.0, -3.0, Qt.MouseButton.LeftButton)
            o.w.tools.typed_point(10.0, -4.0)
            assert o.model.water_surfaces[0].vertices[1] == (10.0, -4.0)
            o.w.actions_by_key["water_delete"].trigger()
            o.w.tools.clicked(5.0, 1.0, Qt.MouseButton.LeftButton)
            assert [s.id for s in o.model.water_surfaces] == ["w1"]
            o.w.act_undo()
            assert len(o.model.water_surfaces) == 2

    def test_open_and_straight(self):
        with _Open() as o:
            o.w.actions_by_key["water_table_add"].trigger()
            o.w.tools.typed_point(0.0, -2.0)
            o.w.tools.start_arc()
            assert "no arcs" in o.status()
            o.w.tools.key(Qt.Key.Key_Return)
            assert "two vertices" in o.status() and o.model.water_surfaces == ()


class TestTheAssignment:
    def test_the_materials_in_the_same_step(self):
        with _Open() as o:
            o.answer = ["top"]
            o.draw("piezo_add", LINE)
            assert o.asked == [md.PIEZOMETRIC]
            top, bottom = o.model.material("top"), o.model.material("bottom")
            assert (top.pore_pressure, top.water_surfaces) == (md.PIEZOMETRIC, ("w1", "w1"))
            assert bottom.pore_pressure == md.PORE_NONE
            assert o.w.session.history()[0] == ["Water surface"]
            assert "taken by: top" in o.status()
            o.w.act_undo()
            assert o.model.water_surfaces == () and o.model.material("top").water_surfaces == ()

    def test_cancelled_it_goes_in_alone(self):
        with _Open() as o:
            o.answer = None
            o.draw("water_table_add", LINE)
            assert len(o.model.water_surfaces) == 1
            assert all(x.pore_pressure == md.PORE_NONE for x in o.model.materials)

    def test_by_the_table(self):
        with _Open() as o:
            o.w.actions_by_key["water_table_add"].trigger()
            o.w.tools.points(LINE)
            o.w.tools.key(Qt.Key.Key_Return)
            assert o.model.water_surfaces[0].vertices == LINE

    def test_the_dialog_checks_the_dry_ones(self):
        from ogr_fem2d.gui.dialogs.hydraulic import WaterMaterialsDialog
        with _Open() as o:
            o.answer = ["top"]
            o.draw("water_table_add", LINE)
            d = WaterMaterialsDialog(o.model, md.WATER_TABLE, o.w)
            assert d.chosen() == ["bottom"]
            assert d.boxes[0][1].toolTip() and not d.boxes[1][1].toolTip()

    def test_the_operation_refuses_a_bad_list(self):
        from ogr_core.api import OgrApiError
        with _Open() as o:
            for bad in ("top", ["nobody"]):
                try:
                    o.w.session.call("water_surface_set", kind=md.WATER_TABLE,
                                     vertices=[list(v) for v in LINE], materials=bad)
                except OgrApiError:
                    pass
                else:
                    raise AssertionError(bad)
            assert o.model.water_surfaces == ()


class TestTheDrawing:
    def test_symbol_label_and_ponded_water(self):
        from ogr_fem2d.gui.canvas import paths
        with _Open() as o:
            o.draw("water_table_add", ((-5.0, 2.0), (25.0, 2.0)))
            symbol, label = o.w.view.water_labels["w1"]
            box = symbol.path().boundingRect()
            assert box.bottom() == 0.0 and box.top() < 0.0     # pixels, y down: over the line
            assert label.text() == "w1" and (label.pos().x(), label.pos().y()) == (-5.0, 2.0)
            (pond,) = o.w.view.ponded_items
            (poly,) = paths.ponded_regions(o.model)
            import shapely
            assert abs(shapely.Polygon(poly).area - 20.0 * 2.0) < 1e-9
            assert pond.data(0) == ("ponded",)
            o.w.act_undo()
            o.draw("water_table_add", LINE)                       # under the ground
            assert o.w.view.ponded_items == [] and paths.ponded_regions(o.model) == []
            o.w.act_undo()
            o.draw("piezo_add", ((-5.0, 2.0), (25.0, 2.0)))      # a piezometric line: none
            assert o.w.view.ponded_items == []


def _surface(o, kind=md.WATER_TABLE, vertices=LINE):
    o.w.session.call("water_surface_set", kind=kind, vertices=[list(v) for v in vertices])


class TestHydraulicProperties:
    def test_one_operation_with_what_changed(self):
        with _Open() as o:
            _surface(o)
            d = o.w.hydraulic_dialog("top")
            assert d.material.currentData() == "top" and d.method.currentData() == md.PORE_NONE
            d.method.setCurrentIndex(d.method.findData(md.WATER_TABLE))
            assert [c.currentData() for c in d.combos] == ["w1", "w1"]   # proposed, written
            d.combos[1].setCurrentIndex(d.combos[1].findData(None))
            d.hu_own.setChecked(True)
            d.hu_value.box.setValue(0.8)
            assert d.changes() == {"material": "top", "method": md.WATER_TABLE,
                                   "surfaces": ["w1", None], "hu": 0.8}
            d._accept()
            top = o.model.material("top")
            assert (top.pore_pressure, top.water_surfaces, top.hu) == (md.WATER_TABLE,
                                                                        ("w1", None), 0.8)
            assert o.w.session.history()[0][-1] == "Water of a material"
            d = o.w.hydraulic_dialog("top")
            d.hu_auto.setChecked(True)
            assert d.changes() == {"material": "top", "auto_hu": True, "clear": ["hu"]}
            d = o.w.hydraulic_dialog("bottom")
            d.method.setCurrentIndex(d.method.findData(md.PORE_RU))
            d.ru.box.setValue(0.3)
            assert d.changes() == {"material": "bottom", "method": md.PORE_RU, "ru": 0.3}

    def test_refused_in_the_dialog(self):
        with _Open() as o:
            d = o.w.hydraulic_dialog("top")
            d.method.setCurrentIndex(d.method.findData(md.PIEZOMETRIC))
            assert "no water surface of this kind" in d.error.text()
            d._accept()
            assert d.error.text() and o.model.material("top").pore_pressure == md.PORE_NONE


class TestWaterSettingsAndGrid:
    def test_settings(self):
        with _Open() as o:
            d = o.w.water_settings_dialog()
            d.gamma_w.box.setValue(10.0)
            d.auto_hu.setChecked(True)
            assert d.changes() == {"gamma_w": 10.0, "auto_hu": True}
            d._accept()
            assert (o.model.water.gamma_w, o.model.water.auto_hu) == (10.0, True)

    def test_the_grid(self):
        with _Open() as o:
            d = o.w.water_grid_dialog()
            d.paste.setPlainText("0, -10, 3\n20, -10, 4\n10, 0, 1\n")
            d._read_paste()
            d.kind.setCurrentIndex(d.kind.findData("pressure_head"))
            d.interpolation.setCurrentIndex(d.interpolation.findData("idw"))
            d._accept()
            g = o.model.water.grid
            assert g == md.WaterGrid("pressure_head", "idw", ((0.0, -10.0, 3.0),
                                                              (20.0, -10.0, 4.0),
                                                              (10.0, 0.0, 1.0)))
            d = o.w.water_grid_dialog()
            assert d.table.rowCount() == 3 and d.changes() == {}
            d._delete()
            assert o.model.water.grid is None


class TestDefineMaterials:
    def test_the_water_fields(self):
        with _Open() as o:
            d = o.w.materials_dialog("top")
            d.sat_unit_weight.box.setValue(20.0)
            d.use_sat.setChecked(True)
            d.k.box.setValue(0.5)
            d.kz.box.setValue(0.55)
            assert d.apply_shown()
            top = o.model.material("top")
            assert (top.sat_unit_weight, top.use_sat_unit_weight, top.k, top.kz) == (
                20.0, True, 0.5, 0.55)
            d.use_sat.setChecked(False)
            d.k.box.setValue(d.k.box.minimum())                    # (not given)
            assert d.changes() == {"use_sat_unit_weight": False, "clear": ["k"]}


class TestFieldStress:
    def test_the_real_surface(self):
        with _Open() as o:
            d = o.w.field_stress_dialog()
            d.surface_gravity.setChecked(True)
            assert d.pages.currentIndex() == 2
            assert d.changes() == {"kind": "gravity_surface"}
            d._accept()
            assert o.model.field == md.SurfaceGravityField()
            assert o.w.field_stress_dialog().surface_gravity.isChecked()


class TestTheInterpretation:
    def test_the_water_quantities_only_with_water(self):
        from ogr_fem2d.gui.interpret.window import InterpretWindow
        from ogr_fem2d.model import edit
        from ogr_fem2d.results import quantities as qt
        water_ids = {q.id for q in qt.CATALOGUE
                     if q.kind in (qt.EFFECTIVE, qt.PORE) and q.id not in qt.NEEDS_LAW}
        assert {"pore_pressure", "sigma_1_eff"} <= water_ids
        wet = edit.set_water_surface(_models.layers(), None, vertices=[(0, -2), (20, -2)])
        wet = edit.set_hydraulic(wet, "top", "w1", pore_pressure=md.WATER_TABLE)
        with _Open(_models.layers()) as o:
            win = InterpretWindow(o.w)
            win._fill_quantities(_models.layers())
            dry = {win.quantity_box.itemData(k) for k in range(win.quantity_box.count())}
            win._fill_quantities(wet)
            got = {win.quantity_box.itemData(k) for k in range(win.quantity_box.count())}
            win.close()
        assert not dry & water_ids and water_ids <= got
        assert got - water_ids == dry
