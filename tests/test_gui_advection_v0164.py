# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.164 (spec 034, part C, T10 and T11; D13; the guide, §4, §6, §10) — the
heat the water carries in the window.

Invariants protected:

* **the thermal settings dialog** (Thermal menu): the box «Advection» shows
  the setting and gives it in ONE ``thermal_settings``; without a flow in
  the model it is kept, and the calculation refuses it naming the stage
  (the model may get its flow afterwards);
* **in Spanish** (rule 2): the box and its note.

Mutations (v0.0.164, by hand, each makes a test fail): (1) the box not read
from the dialog; (2) the box not set from the model.
"""
from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from dataclasses import replace  # noqa: E402

from PySide6.QtWidgets import QApplication  # noqa: E402

import _advection_models as am  # noqa: E402
import test_gui_thermal_v0132 as gt  # noqa: E402
from ogr_ui import i18n as ui_i18n  # noqa: E402
from ogr_ui.i18n import tr  # noqa: E402

from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import thermal as mt  # noqa: E402

APP = QApplication.instance() or QApplication([])


class TestTheDialog:
    def test_the_advection_in_one_step(self):
        with gt._Open(am.thm07("down", advection=False)) as o:
            before = len(o.steps())
            dlg = o.w.thermal_settings_dialog()
            assert not dlg.advection.isChecked()
            assert dlg.changes() == {}
            dlg.advection.setChecked(True)
            assert dlg.changes() == {"advection": True}
            dlg._accept()
            assert o.model.thermal.advection is True
            assert len(o.steps()) == before + 1
            again = o.w.thermal_settings_dialog()
            assert again.advection.isChecked()

    def test_without_a_flow_it_is_said(self):
        m = am.thm07("down", advection=False)
        dry = replace(m, materials=(replace(m.materials[0], pore_pressure=md.PORE_NONE),))
        with gt._Open(dry) as o:
            dlg = o.w.thermal_settings_dialog()
            dlg.advection.setChecked(True)
            dlg._accept()
            # the setting is kept (the model may get its flow later); the calculation
            # refuses it, saying the stage (spec 034, D7)
            assert o.model.thermal.advection is True and dlg.error.text() == ""
            try:
                mt.check(o.model)
            except md.ModelError as exc:
                assert "stage '1'" in str(exc) and "has none" in str(exc)
            else:
                raise AssertionError("refused")


class TestInSpanish:
    def test_the_words(self):
        from ogr_fem2d.gui import i18n as fem_i18n
        fem_i18n.install()
        ui_i18n.set_language("es")
        try:
            assert tr("The water that flows") == "El agua que se mueve"
            assert tr("Advection: the flow of the water carries heat (forced convection)") == \
                "Advección: el flujo del agua lleva calor (convección forzada)"
        finally:
            ui_i18n.set_language("en")
