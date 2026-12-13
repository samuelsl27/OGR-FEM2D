# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.94 (spec 022, part F2) — the Duncan-Chang material in the window:

* **the materials dialog**: the type «Duncan-Chang (hyperbolic)» with its
  page; E and the variations with depth disabled with it, ν enabled with ν
  constant and disabled with the bulk modulus, whose Kb and m rows show
  only then (rule 7, D24, D29); the strength reduction disabled, and why;
  Apply sends the law and its parameters, the model takes them (E goes;
  with the bulk modulus ν goes too); pa shows 1 atm until given; the list
  marks a material without its parameters;
* **in Spanish**: the new words of the page.
"""
from __future__ import annotations

import os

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
    mat = w.do("material_set", name="Arena", E=3e4, nu=0.3)["material"]
    w.do("material_assign", material=mat, x=5.0, y=3.0)
    return w, mat


def _close(w):
    w.confirm_discard = lambda: True
    w.close()


class TestTheMaterialsDialog:

    def test_the_duncan_chang_page(self):
        w, mat = _window()
        try:
            d = w.materials_dialog(mat)
            d.law.setCurrentIndex(d.law.findData(md.DUNCAN_CHANG))
            assert d.pages.currentIndex() == d.law.findData(md.DUNCAN_CHANG)
            assert not d.E.box.isEnabled() and d.nu.box.isEnabled()
            assert not d.variations_button.isEnabled() and not d.ssr.isEnabled()
            assert "not reduced" in d.ssr_note.text()
            dc = d.f[md.DUNCAN_CHANG]
            assert dc["dc_pa"].value() == md.DC_PA
            assert not d.dc_form.isRowVisible(dc["dc_kb"].box)
            for name, value in (("cohesion", 0.0), ("phi", 35.5), ("dc_k", 300.0),
                                ("dc_kur", 600.0), ("dc_n", 0.55), ("dc_rf", 0.83),
                                ("dc_ef", 0.5)):
                dc[name].box.setValue(value)
            d.E.box.setValue(50000.0)              # disabled; even touched, not sent (rule 7)
            got = d.changes()
            assert got["law"] == md.DUNCAN_CHANG and "E" not in got
            assert got["dc_k"] == 300.0 and got["phi"] == 35.5
            assert d.apply_shown(), d.error.text()
            x = w.session.model.material(mat)
            assert (x.law, x.dc_k, x.dc_n, x.nu) == (md.DUNCAN_CHANG, 300.0, 0.55, 0.3)
            assert x.E is None and x.complete and x.dc_pa == md.DC_PA
            # the bulk modulus: Kb and m show, nu goes; without them, the list says so
            d.dc_poisson.setCurrentIndex(d.dc_poisson.findData(md.DC_BULK))
            assert d.dc_form.isRowVisible(dc["dc_kb"].box) and not d.nu.box.isEnabled()
            assert d.apply_shown(), d.error.text()
            x = w.session.model.material(mat)
            assert x.dc_poisson == md.DC_BULK and x.nu is None and not x.complete
            assert "parameters to be given" in d.list.item(0).text()
            dc["dc_kb"].box.setValue(200.0)
            dc["dc_m"].box.setValue(0.25)
            assert d.apply_shown(), d.error.text()
            x = w.session.model.material(mat)
            assert (x.dc_kb, x.dc_m) == (200.0, 0.25) and x.complete
            assert md.problems(w.session.model) == []
        finally:
            _close(w)


class TestInSpanish:

    def test_the_words(self):
        ui_i18n.set_language("es")
        try:
            w, mat = _window()
            try:
                d = w.materials_dialog(mat)
                names = [d.law.itemText(k) for k in range(d.law.count())]
                assert "Duncan-Chang (hiperbólico)" in names, names
                assert d.dc_poisson.itemText(1) == "Módulo volumétrico B"
            finally:
                _close(w)
        finally:
            ui_i18n.set_language("en")
