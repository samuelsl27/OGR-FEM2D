# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.100 (spec 023, part C) — the Cam-Clay material in the window:

* **the materials dialog**: the type «Modified Cam-Clay» with its page; E
  and the variations with depth disabled with it; ν enabled only with ν
  constant, whose G row hides; the OCR or pc row by the initial surface
  (rule 7, D2, D7); the strength reduction disabled, and why; Apply sends the
  law and its parameters, the model takes them (E and ν go with G
  constant); p_ref shows 1 kPa until given; the list marks a material
  without its parameters;
* **the interpretation**: the quantities of the state of Cam-Clay offered
  only with a Cam-Clay material; the points on the dry side drawn in their
  own colour (D12);
* **in Spanish**: the new words.
"""
from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from ogr_ui import i18n as ui_i18n  # noqa: E402
from ogr_fem2d.gui.interpret import window as iw  # noqa: E402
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
    mat = w.do("material_set", name="Arcilla", E=3e4, nu=0.3)["material"]
    w.do("material_assign", material=mat, x=5.0, y=3.0)
    return w, mat


def _close(w):
    w.confirm_discard = lambda: True
    w.close()


class TestTheMaterialsDialog:

    def test_the_cam_clay_page(self):
        w, mat = _window()
        try:
            d = w.materials_dialog(mat)
            d.law.setCurrentIndex(d.law.findData(md.CAM_CLAY))
            assert d.pages.currentIndex() == d.law.findData(md.CAM_CLAY)
            assert not d.E.box.isEnabled() and not d.nu.box.isEnabled()
            assert not d.variations_button.isEnabled() and not d.ssr.isEnabled()
            assert "not reduced" in d.ssr_note.text()
            cc = d.f[md.CAM_CLAY]
            assert cc["cc_pref"].value() == md.CC_PREF
            assert d.cc_form.isRowVisible(cc["cc_g"].box)
            assert d.cc_form.isRowVisible(cc["cc_ocr"].box)
            assert not d.cc_form.isRowVisible(cc["cc_pc"].box)
            for name, value in (("cc_m", 1.2), ("cc_lambda", 0.066), ("cc_kappa", 0.0077),
                                ("cc_n", 1.788), ("cc_g", 20000.0), ("cc_ocr", 1.5)):
                cc[name].box.setValue(value)
            d.E.box.setValue(50000.0)              # disabled; even touched, not sent (rule 7)
            got = d.changes()
            assert got["law"] == md.CAM_CLAY and "E" not in got and "nu" not in got
            assert got["cc_m"] == 1.2 and got["cc_ocr"] == 1.5
            assert d.apply_shown(), d.error.text()
            x = w.session.model.material(mat)
            assert (x.law, x.cc_m, x.cc_g, x.cc_ocr) == (md.CAM_CLAY, 1.2, 20000.0, 1.5)
            assert x.E is None and x.nu is None and x.complete and x.cc_pref == md.CC_PREF
            # nu constant and the preconsolidation pressure: G and the OCR go
            d.cc_shear.setCurrentIndex(d.cc_shear.findData(md.CC_NU))
            d.cc_initial.setCurrentIndex(d.cc_initial.findData(md.CC_PC))
            assert d.nu.box.isEnabled() and not d.cc_form.isRowVisible(cc["cc_g"].box)
            assert d.cc_form.isRowVisible(cc["cc_pc"].box)
            assert d.apply_shown(), d.error.text()
            x = w.session.model.material(mat)
            assert x.cc_shear == md.CC_NU and x.cc_g is None and x.cc_ocr is None
            assert not x.complete and "parameters to be given" in d.list.item(0).text()
            d.nu.box.setValue(0.3)
            cc["cc_pc"].box.setValue(400.0)
            assert d.apply_shown(), d.error.text()
            x = w.session.model.material(mat)
            assert (x.nu, x.cc_pc) == (0.3, 400.0) and x.complete
            assert md.problems(w.session.model) == []
        finally:
            _close(w)


class TestTheInterpretation:

    def test_the_dry_side_has_its_colour(self):
        assert iw.DRY_PEN not in (iw.YIELD_PEN, iw.RESIDUAL_PEN)


class TestInSpanish:

    def test_the_words(self):
        ui_i18n.set_language("es")
        try:
            w, mat = _window()
            try:
                d = w.materials_dialog(mat)
                names = [d.law.itemText(k) for k in range(d.law.count())]
                assert "Cam-Clay modificado" in names, names
                assert d.cc_shear.itemText(1) == "Coeficiente de Poisson ν constante"
                assert d.cc_initial.itemText(1) == "Presión de preconsolidación pc"
            finally:
                _close(w)
        finally:
            ui_i18n.set_language("en")
