# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.158 (spec 033, part C, T10 to T12; D18; the guide, §4, §6, §10) — the
water that freezes in the window.

Invariants protected:

* **the thermal properties dialog** (Thermal menu): its block «Water that
  freezes» shows the water of the material and gives it in ONE
  ``thermal_property_set``; only the boxes of the curve, the capacity and the
  law chosen are enabled, and those not chosen go empty (rule 7); unticked,
  it removes the water; a box that is not a number is said and the dialog
  stays open;
* **the thermal settings dialog**: the constants of the water and of the ice,
  in ONE ``thermal_settings``;
* **the interpretation**: the unfrozen water, the ice and the frozen fraction
  among the thermal quantities, with their unit, drawn on the elements;
* **in Spanish** (rule 2): the boxes and the quantities.

Mutations (v0.0.158, by hand, each makes a test fail): (1) the water not read
from the dialog; (2) the solidus kept when the curve is exponential; (3) a
constant not read from its box; (4) the frozen fraction left out of the
catalogue.
"""
from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

import test_freezing_model_v0157 as fm  # noqa: E402
import test_gui_thermal_v0132 as gt  # noqa: E402
from ogr_ui import i18n as ui_i18n  # noqa: E402
from ogr_ui.i18n import tr  # noqa: E402

from ogr_fem2d.model import model as md  # noqa: E402

APP = QApplication.instance() or QApplication([])


def plain():
    return fm.column(prop=md.ThermalProperty(conductivity=2.0, capacity=2e6))


class TestTheDialogs:
    def test_the_water_of_a_material(self):
        with gt._Open(plain()) as o:
            before = len(o.steps())
            dlg = o.w.thermal_property_dialog("m")
            assert not dlg.water.isChecked()
            assert "freezing" not in dlg.changes()
            dlg.water.setChecked(True)
            dlg.boxes["porosity"].setText("0.4")
            dlg.boxes["content"].setText("0.3")
            dlg.boxes["solidus"].setText("-1")
            assert not dlg.boxes["width"].isEnabled() and dlg.boxes["solidus"].isEnabled()
            got = dlg.changes()["freezing"]
            assert (got["porosity"], got["content"], got["solidus"]) == (0.4, 0.3, -1.0)
            assert got["width"] is None and got["latent"] is True and got["table"] == []
            dlg._accept()
            assert len(o.steps()) == before + 1
            w = o.model.materials[0].thermal.freezing
            assert (w.porosity, w.content, w.solidus) == (0.4, 0.3, -1.0)
            # the exponential curve: the solidus goes empty (rule 7)
            dlg = o.w.thermal_property_dialog("m")
            assert dlg.water.isChecked() and dlg.boxes["solidus"].text() == "-1.0"
            dlg.combos["curve"].setCurrentIndex(dlg.combos["curve"].findData("exponential"))
            dlg.boxes["width"].setText("0.5")
            assert not dlg.boxes["solidus"].isEnabled()
            dlg._accept()
            w = o.model.materials[0].thermal.freezing
            assert (w.curve, w.width, w.solidus) == ("exponential", 0.5, None)
            # unticked, the water goes
            dlg = o.w.thermal_property_dialog("m")
            dlg.water.setChecked(False)
            dlg._accept()
            assert o.model.materials[0].thermal.freezing is None

    def test_a_box_that_is_not_a_number(self):
        with gt._Open(plain()) as o:
            dlg = o.w.thermal_property_dialog("m")
            dlg.water.setChecked(True)
            dlg.boxes["porosity"].setText("x")
            dlg._accept()
            assert dlg.error.text() and dlg.result() == 0

    def test_the_law_and_the_capacity(self):
        with gt._Open(fm.column()) as o:
            dlg = o.w.thermal_property_dialog("m")
            assert dlg.combos["law"].currentData() == "johansen"
            assert dlg.combos["texture"].isEnabled() and not dlg.boxes["chi"].isEnabled()
            dlg.combos["law"].setCurrentIndex(dlg.combos["law"].findData("cote_konrad"))
            for key, value in (("kappa_unfrozen", "4.6"), ("kappa_frozen", "1.7"),
                               ("chi", "0.75"), ("eta", "1.2")):
                dlg.boxes[key].setText(value)
            dlg._accept()
            w = o.model.materials[0].thermal.freezing
            assert (w.law, w.chi, w.texture) == ("cote_konrad", 0.75, "coarse")
            assert w.capacity == "components" and w.solid_heat == 750.0

    def test_the_constants(self):
        with gt._Open(fm.column()) as o:
            dlg = o.w.thermal_settings_dialog()
            assert dlg.constants["latent_heat"].text() == "333700.0"
            dlg.constants["latent_heat"].setText("334000")
            assert dlg.changes() == {"latent_heat": 334000.0}
            dlg._accept()
            assert o.model.thermal.latent_heat == 334000.0


class TestTheInterpretation:
    def test_the_water(self):
        with gt._Open(fm.column(), calculated=True) as o:
            iw = o.w.interpret_window
            assert iw.open() is None
            for q in ("unfrozen_water", "ice_content", "frozen_fraction"):
                assert iw.quantity_box.findData(q) >= 0, q
            iw.set_quantity("frozen_fraction")
            assert iw.unit_text() == "—"


class TestInSpanish:
    def test_the_words(self):
        from ogr_fem2d.gui import i18n as fem_i18n
        fem_i18n.install()
        ui_i18n.set_language("es")
        try:
            assert tr("Water that freezes") == "Agua que se hiela"
            assert tr("Frozen fraction") == "Fracción helada"
            assert tr("Latent heat of fusion L (J/kg)") == "Calor latente de fusión L (J/kg)"
        finally:
            ui_i18n.set_language("en")
