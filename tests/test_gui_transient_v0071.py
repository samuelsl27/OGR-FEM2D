# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.71 (spec 018, part C: T10, T11; D15) — the transient flow and the
suction in the window.

Invariants protected:

* **Stage Times** (Groundwater menu, ``stage_time``): the table of the
  stages with their times; a changed cell is one call; an empty one takes
  the time away; a cell that is not a number is said; in Spanish too;
* **Flow Settings** gives the transient, the initial field and its pressure
  head (only with that field), the steps and the passes, by
  ``flow_settings``;
* **Hydraulic Property (Flow)** shows and gives the retention and mv, the
  alpha and n of its own hidden with the van Genuchten function;
* **the water of a material** gives chi and se (se only with Khalili's, chi
  only with the method fem), by ``hydraulic_set``;
* **the interpretation** offers the water content and the degree of
  saturation of a transient, and says the time of each stage in its tab.
"""
from __future__ import annotations

import os
from dataclasses import replace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from ogr_ui import i18n as ui_i18n  # noqa: E402

import _transient as tr  # noqa: E402
from ogr_fem2d.gui import inventory, menus  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import translate  # noqa: E402
from test_gui_flow_v0065 import _Open  # noqa: E402

APP = QApplication.instance() or QApplication([])


def _model(**flow):
    return translate.mesh(tr.aquifer(flow=md.FlowSettings(**flow)))


class TestTheMenu:
    def test_stage_times(self):
        assert "stage_times" in menus.MENUS["Groundwater"]
        assert inventory.MAPPED["stage_times"] == "stage_time"
        try:
            ui_i18n.set_language("es")
            w = MainWindow()
            w.act_new()
            assert w.actions_by_key["stage_times"].text() == "Tiempos de las fases..."
        finally:
            ui_i18n.set_language("en")
            w.confirm_discard = lambda: True
            w.close()


class TestTheDialogs:
    def test_stage_times(self):
        with _Open(_model(transient=True)) as o:
            d = o.w.stage_times_dialog()
            # in the unit of time of the project, 12 figures (spec 037, D19): s by default
            assert [d.table.item(k, 1).text() for k in range(3)] == ["0", "100", "1000"]
            d.table.item(1, 1).setText("250")
            d.table.item(2, 1).setText("abc")
            d._accept()
            assert "number" in d.error.text()
            d.table.item(2, 1).setText("")
            d._accept()
            assert [s.time for s in o.model.stages] == [0.0, 250.0, None]

    def test_flow_settings(self):
        with _Open(_model()) as o:
            d = o.w.flow_settings_dialog()
            assert not d.initial.isEnabled() and not d.p0.isEnabled()
            d.transient.setChecked(True)
            assert d.initial.isEnabled() and not d.p0.isEnabled()
            d.initial.setCurrentIndex(d.initial.findData("pressure_head"))
            assert d.p0.isEnabled()
            d.p0.setText("3.5")
            d.time_steps.box.setValue(12)
            d.step_iterations.box.setValue(15)
            d._accept()
            f = o.model.flow
            assert (f.transient, f.initial, f.initial_pressure_head, f.time_steps,
                    f.step_iterations) == (True, "pressure_head", 3.5, 12, 15)
            d = o.w.flow_settings_dialog()
            d.initial.setCurrentIndex(d.initial.findData("steady"))
            d._accept()
            assert o.model.flow.initial_pressure_head is None

    def test_the_retention(self):
        with _Open(_model()) as o:
            d = o.w.hydraulic_property_dialog("soil")
            assert d.retention["mv"].text() == repr(tr.MV)
            assert d.form.isRowVisible(d.retention["wc_alpha"])
            d.retention["wc_sat"].setText("0.45")
            d._accept()
            assert o.model.material("soil").hydraulic.wc_sat == 0.45
            d = o.w.hydraulic_property_dialog("soil")
            d.function.setCurrentIndex(d.function.findData("van_genuchten"))
            assert not d.form.isRowVisible(d.retention["wc_alpha"])
            d.params["vg_alpha"].setText("1.0")
            d.params["vg_n"].setText("2.0")
            d._accept()
            h = o.model.material("soil").hydraulic
            assert h.model == "van_genuchten" and h.wc_alpha is None and h.has_retention()

    def test_chi(self):
        with _Open(_model()) as o:
            d = o.w.hydraulic_dialog("soil")
            assert d.chi.isEnabled() and not d.chi_se.box.isEnabled()
            d.chi.setCurrentIndex(d.chi.findData("khalili"))
            assert d.chi_se.box.isEnabled()
            d.chi_se.set(7.0)
            d._accept()
            mat = o.model.material("soil")
            assert (mat.chi, mat.chi_se) == ("khalili", 7.0)
            d = o.w.hydraulic_dialog("soil")
            d.method.setCurrentIndex(d.method.findData(md.PORE_CONSTANT))
            assert not d.chi.isEnabled()


class TestTheInterpretation:
    def test_the_water_and_the_times(self):
        m = translate.mesh(tr.aquifer(times=(0.0, 500.0), left=(0.2, 1.0), right=(0.2, 0.2),
                                      depth=2.5, top=1.5))
        with _Open(m, calculated=True) as o:
            o.w.act_interpret()
            iw = o.w.interpret_window
            box = iw.quantity_box
            ids = [box.itemData(k) for k in range(box.count())]
            assert "saturation" in ids and "water_content" in ids
            labels = [iw.stage_tabs.tabText(k) for k in range(iw.stage_tabs.count())]
            assert labels[1].endswith("(t = 500 s)"), labels
            iw.set_stage(1)
            iw.set_quantity("saturation")
            assert iw.quantity == "saturation"
