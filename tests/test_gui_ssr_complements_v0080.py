# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.80 (spec 020, part C: T9, T10; D17) — the seismic, the tension cracks,
the power curve and the variations with depth in the window.

Invariants protected:

* **the menus** (rule 3): Loading > Seismic Loading does ``stage_seismic``;
  Boundaries > Add Tension Crack draws a ``tension_crack`` boundary and
  Boundaries > Tension Crack Water does ``tension_crack_set``, disabled while
  there is no crack and saying why; in Spanish too;
* **Seismic Loading**: a row per stage with kh and kv; one call per stage
  that changed; a cell that is not a number is said and nothing is done;
* **Tension Crack Water**: a row per crack with its mode; the value only
  its mode reads goes;
* **Define Materials**: the power curve has its page and its parameters
  reach ``material_set``; Variation with Depth gives the list of
  ``material_set`` and an empty rate takes a variation away;
* **the canvas**: a crack is drawn with its own pen and the seismic arrow
  of the stage shown is there, along (kh, kv), and not without them.
"""
from __future__ import annotations

import os
from dataclasses import replace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from ogr_ui import i18n as ui_i18n  # noqa: E402

import test_ssr_complements_model_v0079 as tm  # noqa: E402
from ogr_fem2d.gui import inventory, menus  # noqa: E402
from ogr_fem2d.gui.canvas import view as cv  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from test_gui_flow_v0065 import _Open  # noqa: E402

APP = QApplication.instance() or QApplication([])


class TestTheMenus:
    def test_the_entries(self):
        assert "seismic" in menus.MENUS["Loading"]
        assert {"add_tension_crack", "tension_crack_water"} <= set(menus.MENUS["Boundaries"])
        assert inventory.MAPPED["seismic"] == "stage_seismic"
        assert inventory.MAPPED["tension_crack_water"] == "tension_crack_set"
        try:
            ui_i18n.set_language("es")
            w = MainWindow()
            w.act_new()
            assert w.actions_by_key["seismic"].text() == "Carga sísmica..."
            assert w.actions_by_key["add_tension_crack"].text() == "Añadir grieta de tracción"
            water = w.actions_by_key["tension_crack_water"]
            assert not water.isEnabled() and "grieta" in water.toolTip().lower()
        finally:
            ui_i18n.set_language("en")
            w.confirm_discard = lambda: True
            w.close()

    def test_the_crack_water_opens_with_a_crack(self):
        with _Open(tm._slope(crack=True)) as o:
            o.w.refresh()
            assert o.w.actions_by_key["tension_crack_water"].isEnabled()


class TestTheDialogs:
    def test_seismic(self):
        with _Open(tm._slope(kh=-0.1)) as o:
            d = o.w.seismic_dialog()
            assert d.table.item(0, 1).text() == "-0.1" and d.changes() == []
            d.table.item(0, 2).setText("0.05")
            assert d.changes() == [{"stage": "1", "kh": -0.1, "kv": 0.05}]
            d._accept()
            assert (o.model.stages[0].kh, o.model.stages[0].kv) == (-0.1, 0.05)
            d = o.w.seismic_dialog()
            d.table.item(0, 1).setText("abc")
            d._accept()
            assert d.error.text() and o.model.stages[0].kh == -0.1

    def test_crack_water(self):
        with _Open(tm._slope(crack=True)) as o:
            d = o.w.crack_water_dialog()
            assert d.modes[0].currentData() == md.CRACK_DRY and d.changes() == []
            d.modes[0].setCurrentIndex(d.modes[0].findData(md.CRACK_DEPTH))
            d.table.item(0, 4).setText("1.5")
            d.table.item(0, 3).setText("99")               # not its mode's: does not go
            assert d.changes() == [{"boundary": "crk1", "water": md.CRACK_DEPTH, "depth": 1.5}]
            d._accept()
            assert o.model.tension_cracks == (md.TensionCrack("crk1", md.CRACK_DEPTH, depth=1.5),)

    def test_the_power_curve_page(self):
        with _Open(tm._slope()) as o:
            d = o.w.materials_dialog("soil")
            d.law.setCurrentIndex(d.law.findData(md.POWER_CURVE))
            pc = d.f[md.POWER_CURVE]
            pc["pc_a"].box.setValue(2.0)
            pc["pc_b"].box.setValue(0.7)
            pc["pc_d"].box.setValue(0.5)
            pc["pc_dilation"].box.setValue(0.5)
            got = d.changes()
            assert got["law"] == md.POWER_CURVE
            assert (got["pc_a"], got["pc_b"], got["pc_dilation"]) == (2.0, 0.7, 0.5)
            assert abs(got["pc_d"] - 0.5) < 1e-12
            assert d.apply_shown(), d.error.text()
            x = o.model.material("soil")
            assert (x.law, x.pc_a, x.pc_b) == (md.POWER_CURVE, 2.0, 0.7)

    def test_the_variations(self):
        from ogr_fem2d.gui.dialogs.complements import VariationsDialog
        with _Open(tm._slope()) as o:
            calls = []

            def apply(kwargs):
                calls.append(kwargs)
                return o.w._applying("material_set")(kwargs)
            d = VariationsDialog(o.model, "soil", apply, o.w)
            d.table.item(0, 2).setText("35")
            d.table.item(0, 3).setText("1000")
            d.table.item(1, 1 + 2).setText("2")
            d.references[1].setCurrentIndex(d.references[1].findData(md.LAYER_TOP))
            d.table.item(1, 4).setText("60")
            d._accept()
            assert o.model.material("soil").variations == (
                md.Variation("E", md.DATUM, 35.0, 1000.0, None),
                md.Variation("cohesion", md.LAYER_TOP, None, 2.0, 60.0))
            d = VariationsDialog(o.model, "soil", apply, o.w)
            d.table.item(0, 3).setText("")
            d._accept()
            assert [v.parameter for v in o.model.material("soil").variations] == ["cohesion"]


class TestTheCanvas:
    def test_the_crack_and_the_arrow(self):
        with _Open(tm._slope(crack=True, kh=-0.2)) as o:
            view = o.w.view
            item = view.boundary_items["crk1"]
            assert item.pen().color().name() in {c for c in cv.KIND_PENS[md.TENSION_CRACK][:2]}
            assert view.seismic_item is not None
            assert view.seismic_item.data(0) == ("seismic", (-0.2, 0.0))
        with _Open(tm._slope()) as o:
            assert o.w.view.seismic_item is None
