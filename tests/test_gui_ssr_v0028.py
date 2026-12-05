# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.28 (spec 009, T15; RF-12, D11, D15, D18; the guide, §2, §8, §10) — the
strength reduction in the window: Analysis > Strength Reduction, the mark
of a material in Define Materials, and the processors in Analysis >
Calculation Settings.

Invariants protected:

* **the dialog shows the model and gives ONE ``ssr_configure`` of what
  changed**: with nothing touched, nothing and no step; each field changed
  is an argument; the stage by its id, or the last (``last_stage``); a
  number not touched goes back as it was; a refusal is said in the dialog,
  which stays open;
* **each field with its default in view, and one button writes them**,
  read from ``model.SsrSettings`` (rule 12, guide §10); the tolerance only
  for the search and the last factor only for the sweep, disabled with
  why; everything disabled while the SSR is not done;
* **the mark of a material**: shown, given by ``material_set``; disabled in
  an elastic material with why; with Hoek-Brown, said that it is not
  reduced;
* **the processors**: the model's share, and how many that is on this
  computer by the core's rule; changed, one argument of
  ``analysis_configure``;
* **the actions in their menu, in Spanish too, reaching their operation**
  (rules 2 and 3; D13).
"""
from __future__ import annotations

import os
import tempfile
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from ogr_core.processes import workers_for_share  # noqa: E402
from ogr_ui import i18n as ui_i18n  # noqa: E402

import _models  # noqa: E402
from _settings import recent_kept  # noqa: E402
from ogr_fem2d.engine import strength_reduction as sr  # noqa: E402
from ogr_fem2d.gui import inventory, menus  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import ogr_file  # noqa: E402

APP = QApplication.instance() or QApplication([])
MC = dict(law=md.MOHR_COULOMB, cohesion=20.0, phi=30.0)


class _Open:
    def __init__(self, m: md.Model):
        self.m = m

    def __enter__(self):
        self._recent = recent_kept()
        self._recent.__enter__()
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "modelo.ogrfem2d"
        ogr_file.write(self.m, self.path)
        self.w = MainWindow()
        self.w.open_path(str(self.path))
        return self

    def __exit__(self, *exc):
        self.w.confirm_discard = lambda: True
        self.w.close()
        self.dir.cleanup()
        self._recent.__exit__(*exc)

    @property
    def model(self) -> md.Model:
        return self.w.session.model

    def steps(self) -> list:
        return self.w.session.history()[0]


def _plastic(**ssr):
    m = _models.with_stages(_models.tunnel(), 2)
    return replace(m, materials=(replace(m.materials[0], **MC),), ssr=md.SsrSettings(**ssr))


class TestTheDialog:
    def test_it_shows_the_model_and_gives_what_changed(self):
        s = md.SsrSettings(True, "1", sr.SWEEP, 0.75, 0.125, 0.004, 2.5, 0.05, 20.0, 17)
        with _Open(_plastic(**s.__dict__)) as o:
            dlg = o.w.ssr_settings_dialog()
            assert dlg.windowTitle() == "Strength Reduction"
            assert dlg.active.isChecked() and dlg.stage.currentData() == "1"
            assert dlg.by_sweep.isChecked() and dlg.max_trials.value() == 17
            assert dlg.settings() == s and dlg.changes() == {}
            dlg._accept()
            assert dlg.result() == 1 and o.steps() == []
            dlg = o.w.ssr_settings_dialog()
            dlg.numbers["step"].setValue(0.25)
            dlg.by_search.setChecked(True)
            dlg.stage.setCurrentIndex(0)                       # the last
            assert dlg.changes() == {"step": 0.25, "mode": sr.SEARCH, "last_stage": True}
            dlg._accept()
            assert o.model.ssr == replace(s, step=0.25, mode=sr.SEARCH, stage=None)
            assert len(o.steps()) == 1

    def test_the_defaults_and_what_applies(self):
        with _Open(_plastic()) as o:
            dlg = o.w.ssr_settings_dialog()
            assert not dlg.active.isChecked() and not dlg.numbers["step"].isEnabled()
            dlg.active.setChecked(True)
            assert dlg.numbers["tolerance"].isEnabled() and not dlg.numbers["final"].isEnabled()
            assert "sweep" in dlg.numbers["final"].toolTip()
            dlg.by_sweep.setChecked(True)
            assert dlg.numbers["final"].isEnabled() and not dlg.numbers["tolerance"].isEnabled()
            dlg.numbers["step"].setValue(2.0)
            dlg.defaults_button.click()
            d = md.SsrSettings()
            assert dlg.numbers["step"].value() == d.step and dlg.by_search.isChecked()
            assert dlg.active.isChecked()                     # what is done is not a default
            assert dlg.changes() == {"active": True}
            assert "first factor 1, step 0.5, tolerance 0.01" in " ".join(
                label.text() for label in dlg.findChildren(type(dlg.error)))

    def test_a_refusal_stays_open(self):
        with _Open(_plastic(active=True)) as o:
            dlg = o.w.ssr_settings_dialog()
            dlg.numbers["f_min"].setValue(50.0)
            dlg.numbers["f_max"].setValue(10.0)
            dlg._accept()
            assert dlg.result() == 0 and dlg.error.text() and o.steps() == []


class TestTheMaterial:
    def test_the_mark(self):
        with _Open(_plastic()) as o:
            dlg = o.w.materials_dialog()
            assert dlg.ssr.isChecked() and dlg.ssr.isEnabled()
            dlg.ssr.setChecked(False)
            assert dlg.changes() == {"ssr": False}
            assert dlg.apply_shown() and o.model.materials[0].ssr is False
            dlg.law.setCurrentIndex(dlg.law.findData(md.ELASTIC_LAW))
            assert not dlg.ssr.isEnabled() and "no strength" in dlg.ssr.toolTip()
            dlg.law.setCurrentIndex(dlg.law.findData(md.HOEK_BROWN))
            assert "Hoek-Brown is not reduced" in dlg.ssr_note.text()


class TestTheProcessors:
    def test_the_share_and_this_computer(self):
        m = _plastic()
        m = replace(m, solver=replace(m.solver, cpu_percent=25))
        with _Open(m) as o:
            dlg = o.w.solver_settings_dialog()
            total = os.cpu_count() or 1
            assert dlg.cpu_percent.value() == 25
            assert dlg.cpu_count.text() == f"On this computer: {workers_for_share(25, total)} " \
                                           f"of {total}"
            dlg.cpu_percent.setValue(100)
            assert dlg.cpu_count.text() == f"On this computer: {total} of {total}"
            assert dlg.changes() == {"cpu_percent": 100}
            dlg._accept()
            assert o.model.solver.cpu_percent == 100


class TestTheActions:
    def test_in_their_menu_in_spanish_reaching_their_operation(self):
        assert inventory.MAPPED["ssr_settings"] == "ssr_configure"
        entries = menus.MENUS["Analysis"]
        assert entries.index("ssr_settings") == entries.index("solver_settings") + 2
        w = MainWindow()
        try:
            act = w.actions_by_key["ssr_settings"]
            assert act in w._menus["Analysis"].actions() and act.text() == "Strength Reduction..."
            assert not act.isEnabled() and "File > New" in act.statusTip()
            w.act_new()
            assert act.isEnabled()
        finally:
            w.confirm_discard = lambda: True
            w.close()
        try:
            ui_i18n.set_language("es")
            w = MainWindow()
            w.act_new()
            assert w.actions_by_key["ssr_settings"].text() == "Reducción de resistencia..."
            dlg = w.ssr_settings_dialog()
            assert dlg.windowTitle() == "Reducción de resistencia"
            assert dlg.active.text() == "Hacer la reducción de resistencia al calcular"
            dlg.active.setChecked(True)
            dlg._accept()
            assert w.actions_by_key["undo"].text() == "Deshacer: Reducción de resistencia"
            sd = w.solver_settings_dialog()
            assert sd.cpu_count.text().startswith("En este equipo: ")
        finally:
            ui_i18n.set_language("en")
            w.confirm_discard = lambda: True
            w.close()
