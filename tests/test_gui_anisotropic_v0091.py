# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.91 (spec 022, part D) — the anisotropic material and the laboratory
test in the window (D17):

* **the materials dialog**: the type «Elastic, anisotropic» with its page;
  the transversely isotropic kind hides E3 and ν23 and the orthotropic one
  shows them (D4); E, ν and the variations with depth disabled with it (rule
  7, D8); the strength reduction disabled (elastic); Apply sends the law and
  its constants, the model takes them, and E and ν go; the list marks a
  material without its constants;
* **Analysis > Laboratory Test...** is in the menu, enabled with a model; its
  dialog starts with a triaxial leg, adds the named legs, calculates through
  ``laboratory_run``, says that point and specimen agree, gives the curves
  as series of the two levels in the model's units, exports the CSV, and
  says a refusal (a material it cannot test) without closing; the curves
  and Export wait for a calculation;
* **in Spanish**: the new words of both dialogs and of the menu.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from ogr_ui import i18n as ui_i18n  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402

APP = QApplication.instance() or QApplication([])
_KEEP = []


def _window():
    w = MainWindow()
    _KEEP.append(w)
    w.act_new()
    w.do("boundary_add", type=md.EXTERNAL, closed=True,
         points_xy=[[0.0, 0.0], [10.0, 0.0], [10.0, 6.0], [0.0, 6.0]])
    mat = w.do("material_set", name="Arena", E=3e4, nu=0.3, law=md.MOHR_COULOMB,
               cohesion=0.0, phi=30.0)["material"]
    w.do("material_assign", material=mat, x=5.0, y=3.0)
    return w, mat


def _close(w):
    w.confirm_discard = lambda: True
    w.close()


class TestTheMaterialsDialog:

    def test_the_anisotropic_page(self):
        w, mat = _window()
        try:
            d = w.materials_dialog(mat)
            d.law.setCurrentIndex(d.law.findData(md.ANISOTROPIC))
            assert d.pages.currentIndex() == d.law.findData(md.ANISOTROPIC)
            assert not d.E.box.isEnabled() and not d.nu.box.isEnabled()
            assert not d.variations_button.isEnabled() and not d.ssr.isEnabled()
            an = d.f[md.ANISOTROPIC]
            d.aniso_kind.setCurrentIndex(d.aniso_kind.findData(md.TRANSVERSE))
            assert not d.aniso_form.isRowVisible(an["e3"].box)
            assert not d.aniso_form.isRowVisible(an["nu23"].box)
            d.aniso_kind.setCurrentIndex(d.aniso_kind.findData(md.ORTHOTROPIC))
            assert d.aniso_form.isRowVisible(an["e3"].box)
            d.aniso_kind.setCurrentIndex(d.aniso_kind.findData(md.TRANSVERSE))
            for name, value in (("e1", 40000.0), ("e2", 20000.0), ("nu12", 0.2), ("nu13", 0.25),
                                ("g12", 4000.0), ("aniso_angle", 30.0)):
                an[name].box.setValue(value)
            d.E.box.setValue(50000.0)              # disabled; even touched, not sent (rule 7)
            got = d.changes()
            assert got["law"] == md.ANISOTROPIC and "E" not in got and "nu" not in got
            assert got["e1"] == 40000.0 and got["aniso_angle"] == 30.0
            assert d.apply_shown(), d.error.text()
            x = w.session.model.material(mat)
            assert (x.law, x.e1, x.nu13, x.aniso_angle) == (md.ANISOTROPIC, 40000.0, 0.25, 30.0)
            assert x.E is None and x.nu is None and x.complete
            # orthotropic without its E3: the list says it lacks its constants
            d.aniso_kind.setCurrentIndex(d.aniso_kind.findData(md.ORTHOTROPIC))
            assert d.apply_shown(), d.error.text()
            assert "constants to be given" in d.list.item(0).text()
        finally:
            _close(w)


class TestTheLaboratoryDialog:

    def test_menu_calculate_curves_and_export(self):
        w, mat = _window()
        try:
            act = w._actions["laboratory_test"]
            analysis_menu = next(a.menu() for a in w.menuBar().actions()
                                 if a.menu() and act in a.menu().actions())
            assert analysis_menu is not None and act.isEnabled()
            d = w.laboratory_dialog()
            assert d.table.rowCount() == 1                        # a triaxial leg to start
            assert not d.export_button.isEnabled() and not d.curve_buttons["q"].isEnabled()
            d.preset.setCurrentIndex(d.preset.findData("triaxial_compression"))
            d.preset_target.setValue(0.03)
            d.add_named()
            assert d.table.rowCount() == 2
            d.level.setCurrentIndex(d.level.findData("both"))
            d.element.setCurrentIndex(d.element.findData("Q8"))
            assert d.calculate(), d.status.text()
            assert "agree" in d.status.text()
            assert d.export_button.isEnabled() and d.curve_buttons["q"].isEnabled()
            series = d.series("q")
            assert [s[0] for s in series] == ["Point", "Specimen"]
            assert abs(max(series[0][2]) - 200.0) < 1e-6           # MC with c = 0, phi = 30
            assert d.chart("pq") is not None
            with tempfile.TemporaryDirectory() as tmp:
                path = str(Path(tmp) / "ensayo.csv")
                assert d.export(path), d.status.text()
                text = Path(path).read_text(encoding="utf-8")
                assert text.startswith("# OGR FEM2D") and "level,leg,step" in text
            # a refusal is said and the dialog stays
            d.material.addItem("nadie", "nadie")
            d.material.setCurrentIndex(d.material.findData("nadie"))
            assert not d.calculate() and "nadie" in d.status.text()
            assert not d.export_button.isEnabled()
        finally:
            _close(w)


class TestInSpanish:

    def test_the_new_words(self):
        w, mat = _window()
        try:
            ui_i18n.set_language("es")
            from ogr_ui.i18n import tr
            assert tr("Laboratory Test...") == "Ensayo de laboratorio..."
            assert tr("Elastic, anisotropic") == "Elástico anisótropo"
            assert tr("Transversely isotropic") == "Transversalmente isótropo"
            assert tr("Point and specimen") == "Punto y probeta"
            assert tr("Add Named Leg") == "Añadir tramo con nombre"
            assert tr("Sigma 11 (material axes)") == "Sigma 11 (ejes del material)"
        finally:
            ui_i18n.set_language("en")
            _close(w)
