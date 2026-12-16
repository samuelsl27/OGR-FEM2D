# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.168 (spec 035, part C, T11 and T12; D25; the guide, §4, §6, §10) — the
special thermal boundaries in the window.

Invariants protected:

* **Thermal > Temperature Grids** and **Thermal > Climates**: a grid and a
  climate in ONE operation each, read back from the model; a delete
  refused while used, said in the dialog;
* **Thermal Settings**: the static temperature in ONE ``thermal_settings``;
* **Thermal Properties**: the grid of a material;
* **Add Thermal Condition**: the thermosyphon, the surface balance, the
  n-factors and the function of h, only the boxes of the kind chosen (rule
  7), as the arguments of ``thermal_condition_set``;
* **Joint Properties**: the insulation and its conductance;
* **in Spanish** (rule 2): every text of these dialogs.

Mutations (v0.0.168, by hand, each makes a test fail): (1) the static box not
read; (2) the n-factors given for a convection; (3) the conductance sent with
the insulation «perfect»; (4) the grid of a material not set from the model.
"""
from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

import _boundaries_models as bm  # noqa: E402
import test_gui_thermal_v0132 as gt  # noqa: E402
from ogr_ui import i18n as ui_i18n  # noqa: E402
from ogr_ui.i18n import tr  # noqa: E402

from ogr_fem2d.model import edit  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402

APP = QApplication.instance() or QApplication([])


class TestTheGridsAndTheClimates:
    def test_a_grid_in_one_step(self):
        with gt._Open(bm.column090("none")) as o:
            before = len(o.steps())
            dlg = o.w.temperature_grids_dialog()
            dlg.grid.setEditText("g1")
            dlg.method.setCurrentIndex(dlg.method.findData("linear_by_elevation"))
            dlg.points.setPlainText("0, 0, 1\n0, 3, 4")
            dlg._accept()
            assert len(o.steps()) == before + 1
            (g,) = o.model.temperature_grids
            assert (g.id, g.method, g.points) == ("g1", "linear_by_elevation",
                                                  ((0.0, 0.0, 1.0), (0.0, 3.0, 4.0)))
            prop = o.w.thermal_property_dialog("bajo")
            prop.grid.setCurrentIndex(prop.grid.findData("g1"))
            prop.initial.setText("")
            assert prop.changes()["grid"] == "g1"
            prop._accept()
            assert o.model.material("bajo").thermal.grid == "g1"
            again = o.w.thermal_property_dialog("bajo")
            assert again.grid.currentData() == "g1"
            refused = o.w.temperature_grids_dialog()
            refused.grid.setCurrentIndex(refused.grid.findData("g1"))
            refused._delete()
            assert "bajo" in refused.error.text()

    def test_a_climate_in_one_step(self):
        with gt._Open(bm.column090("none")) as o:
            dlg = o.w.climates_dialog()
            dlg.climate.setEditText("c")
            dlg.solar_method.setCurrentIndex(dlg.solar_method.findData("calculated"))
            for key, value in bm.CLIMATE.items():
                if key in dlg.boxes:
                    dlg.boxes[key].setText(repr(value))
            assert not dlg.boxes["solar"].isEnabled()            # rule 7
            dlg._accept()
            assert dlg.error.text() == "", dlg.error.text()
            (c,) = o.model.climates
            assert (c.id, c.latitude, c.solar_method, c.stability) == ("c", 65.0, "calculated",
                                                                       "richardson")
            assert (c.a_s, c.b_s) == (0.25, 0.50)

    def test_the_static_temperature(self):
        from dataclasses import replace
        m = bm.column090("none")
        with gt._Open(replace(m, thermal_conditions=())) as o:
            dlg = o.w.thermal_settings_dialog()
            assert not dlg.static.isChecked()
            dlg.static.setChecked(True)
            assert dlg.changes() == {"static": True}


class TestTheConditionAndTheJoint:
    def test_only_the_boxes_of_the_kind(self):
        with gt._Open(edit.set_climate(bm.column090("none"), "c", **bm.CLIMATE)) as o:
            dlg = o.w.thermal_condition_dialog()
            kind = lambda k: dlg.kind.setCurrentIndex(dlg.kind.findData(k))
            kind(md.THERMAL_TEMPERATURE)
            dlg.value.setText("-10")
            dlg.n_freezing.setText("0.6")
            assert dlg.params() == {"kind": "temperature", "value": -10.0, "n_freezing": 0.6,
                                    "n_thawing": 1.0}
            kind(md.THERMAL_CONVECTION)
            dlg.h.setText("3")
            assert not dlg.n_freezing.isEnabled()
            assert dlg.params() == {"kind": "convection", "value": -10.0, "h": 3.0}
            kind(md.THERMAL_THERMOSYPHON)
            dlg.maximum.setText("-0.5")
            dlg.difference.setText("1")
            assert dlg.params() == {"kind": "thermosyphon", "value": -10.0, "h": 3.0,
                                    "maximum": -0.5, "difference": 1.0}
            kind(md.THERMAL_SURFACE)
            assert not dlg.value.isEnabled() and dlg.climate.isEnabled()
            assert dlg.params() == {"kind": "surface_balance", "value": 0.0, "climate": "c"}

    def test_the_insulation_of_a_joint(self):
        with gt._Open(bm.column090("none")) as o:
            dlg = o.w.joint_properties_dialog()
            dlg.conductance.setText("7.0")                       # left over from before
            dlg.insulation.setCurrentIndex(dlg.insulation.findData("perfect"))
            assert not dlg.conductance.isEnabled()
            v = dlg.values()
            assert v["insulation"] == "perfect" and v["conductance"] is None
            dlg.insulation.setCurrentIndex(dlg.insulation.findData("conductance"))
            dlg.conductance.setText("2.5")
            assert dlg.apply()
            p = o.model.joint_properties[0]
            assert (p.insulation, p.conductance) == ("conductance", 2.5)


class TestInSpanish:
    def test_every_text(self):
        ui_i18n.set_language("es")
        try:
            with gt._Open(bm.column090("none")) as o:
                for dlg in (o.w.temperature_grids_dialog(), o.w.climates_dialog(),
                            o.w.thermal_condition_dialog(), o.w.thermal_settings_dialog(),
                            o.w.joint_properties_dialog()):
                    assert dlg.windowTitle() == tr(dlg.windowTitle())
                assert tr("Temperature Grids") == "Rejillas de temperatura"
                assert tr("Thermosyphon on a segment (temperature of the air, °C)").startswith(
                    "Termosifón")
                assert tr("Insulation") == "Aislamiento"
                assert tr("Climates...") == "Climas..."
        finally:
            ui_i18n.set_language("en")
