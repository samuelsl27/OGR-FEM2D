# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.136 (spec 030, part C, T9; D16; the guide, §4, §6, §10) — the thermal
expansion in the window.

Invariants protected:

* **the thermal properties dialog** (Thermal menu) shows the expansion of
  the material and gives it in ONE ``thermal_property_set``; a box that is
  not a number is said and the dialog stays open;
* **the liner properties dialog** (Support menu) the same with
  ``liner_property_set``;
* **the interpretation**: the thermal strain among the thermal quantities,
  with its unit and where it comes from, drawn on the elements;
* **in Spanish** (rule 2): the boxes and the quantity.

Mutations (v0.0.136, by hand, each makes a test fail): (1) the expansion
not read from the box; (2) the liner's expansion not shown when the
property is selected; (3) the quantity left out of the catalogue.
"""
from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

import test_gui_thermal_v0132 as gt  # noqa: E402
import test_thermal_strain_model_v0135 as tm  # noqa: E402
from ogr_ui import i18n as ui_i18n  # noqa: E402
from ogr_ui.i18n import tr  # noqa: E402

from ogr_fem2d.model import model as md  # noqa: E402

APP = QApplication.instance() or QApplication([])


class TestTheDialogs:
    def test_the_thermal_property(self):
        with gt._Open(tm.column(alpha=0.0)) as o:
            before = len(o.steps())
            dlg = o.w.thermal_property_dialog("m")
            assert dlg.expansion.text() == "0.0"
            dlg.expansion.setText("1.2e-5")
            assert dlg.changes()["expansion"] == 1.2e-5
            dlg._accept()
            assert len(o.steps()) == before + 1
            assert o.model.materials[0].thermal.expansion == 1.2e-5
            dlg = o.w.thermal_property_dialog("m")
            assert dlg.expansion.text() == "1.2e-05"
            dlg.expansion.setText("x")
            dlg._accept()
            assert dlg.error.text() and dlg.result() == 0

    def test_the_liner_property(self):
        with gt._Open(tm.column(npe=6)) as o:
            dlg = o.w.liner_properties_dialog()
            dlg.add()
            from PySide6.QtWidgets import QTableWidgetItem
            dlg.table.setRowCount(1)
            for col, text in enumerate(("200000000", "0", "0.1")):
                dlg.table.setItem(0, col, QTableWidgetItem(text))
            dlg.expansion.setText("5e-5")
            assert dlg.apply(), dlg.message.text()
            p = o.model.liner_properties[0]
            assert p.expansion == 5e-5
            dlg.refill(p.id)
            assert dlg.expansion.text() == "5e-05"


class TestTheInterpretation:
    def test_the_thermal_strain(self):
        with gt._Open(tm.column(), calculated=True) as o:
            iw = o.w.interpret_window
            assert iw.open() is None
            assert iw.quantity_box.findData("thermal_strain") >= 0
            iw.set_quantity("thermal_strain")
            assert iw.unit_text() == "—"
            lines = iw.legend_lines()
            assert any("first stage" in x for x in lines), lines
            assert any("lengthens" in x for x in lines), lines


class TestInSpanish:
    def test_the_words(self):
        from ogr_fem2d.gui import i18n as fem_i18n
        fem_i18n.install()
        ui_i18n.set_language("es")
        try:
            assert tr("Thermal expansion α (1/°C)") == "Dilatación térmica α (1/°C)"
            assert tr("Thermal strain") == "Deformación térmica"
        finally:
            ui_i18n.set_language("en")
        assert md.ThermalProperty().expansion == 0.0
