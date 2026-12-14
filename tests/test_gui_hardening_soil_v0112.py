# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.112 (spec 026, part C) — the Hardening Soil material in the window:

* **the materials dialog**: the type «Hardening Soil» with its page; E and
  the variations with depth disabled, and why (its stiffness is E_ur at
  p_ref; D15), ν enabled (ν_ur); the strength reduction marked by default
  and the note that says it is refused marked; calibrated shows E50, Eoed
  and K0nc and hides Ei, α and Ks/Kc, given the other way round (rule 7,
  D7); Apply sends the law and its parameters, the model takes them; the
  internal parameters calibrated on demand (RF-4), said, not written; the
  list marks a material without its parameters;
* **the interpretation**: the quantities of the state offered only with a
  material of the law; the points on the failure and on the cap drawn in
  their own colours and marks (D12, D19);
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
from ogr_fem2d.results import quantities as qt  # noqa: E402
from ogr_fem2d.engine import hardening_soil_calibration as hc  # noqa: E402

APP = QApplication.instance() or QApplication([])
_KEEP = []


def _window():
    w = MainWindow()
    _KEEP.append(w)
    w.act_new()
    w.do("boundary_add", type=md.EXTERNAL, closed=True,
         points_xy=[[0.0, 0.0], [10.0, 0.0], [10.0, 6.0], [0.0, 6.0]])
    mat = w.do("material_set", name="Arena", E=3e4, nu=0.25)["material"]
    w.do("material_assign", material=mat, x=5.0, y=3.0)
    return w, mat


def _close(w):
    w.confirm_discard = lambda: True
    w.close()



def _fresh(test):
    """The calibration keeps what it found in memory (per material and data):
    a test that calibrates takes it away after it (rule 5)."""
    import functools

    @functools.wraps(test)
    def run(*args, **kwargs):
        try:
            return test(*args, **kwargs)
        finally:
            hc._calibrate.cache_clear()
    return run

class TestTheMaterialsDialog:

    @_fresh
    def test_the_page_given_and_calibrated(self):
        w, mat = _window()
        try:
            d = w.materials_dialog(mat)
            d.law.setCurrentIndex(d.law.findData(md.HARDENING_SOIL))
            assert d.pages.currentIndex() == d.law.findData(md.HARDENING_SOIL)
            assert not d.E.box.isEnabled() and d.nu.box.isEnabled()
            assert "Eur at p_ref" in d.E.box.toolTip()
            assert not d.variations_button.isEnabled() and d.ssr.isEnabled()
            assert "not reduced" in d.ssr_note.text()
            hs = d.f[md.HARDENING_SOIL]
            assert d.hs_form.isRowVisible(hs["hs_e50"].box)
            assert not d.hs_form.isRowVisible(hs["hs_ei"].box)
            for name, value in (("hs_eur", 60000.0), ("hs_m", 0.5), ("cohesion", 50.0),
                                ("phi", 35.0), ("psi", 5.0), ("hs_e50", 20000.0),
                                ("hs_eoed", 20000.0)):
                hs[name].box.setValue(value)
            got = d.changes()
            assert got["law"] == md.HARDENING_SOIL and got["hs_e50"] == 20000.0
            assert "E" not in got and "hs_ei" not in got
            d.ssr.setChecked(False)
            assert d.apply_shown(), d.error.text()
            x = w.session.model.material(mat)
            assert (x.law, x.hs_eur, x.hs_m, x.cohesion, x.phi, x.psi, x.hs_e50, x.hs_eoed) == \
                (md.HARDENING_SOIL, 60000.0, 0.5, 50.0, 35.0, 5.0, 20000.0, 20000.0)
            assert x.E is None and x.nu == 0.25 and x.complete and not x.ssr
            assert md.problems(w.session.model) == [], md.problems(w.session.model)
            # given: E50, Eoed and K0nc go, Ei, alpha and Ks/Kc come
            d.hs_internal.setCurrentIndex(d.hs_internal.findData(md.HS_GIVEN))
            assert not d.hs_form.isRowVisible(hs["hs_e50"].box)
            assert d.hs_form.isRowVisible(hs["hs_ei"].box)
            assert not d.hs_form.isRowVisible(d.hs_calibrate)
            for name, value in (("hs_ei", 40000.0), ("hs_alpha", 1.5), ("hs_kskc", 2.0)):
                hs[name].box.setValue(value)
            assert d.apply_shown(), d.error.text()
            x = w.session.model.material(mat)
            assert x.hs_internal == md.HS_GIVEN and x.hs_e50 is None and x.hs_eoed is None
            assert (x.hs_ei, x.hs_alpha, x.hs_kskc) == (40000.0, 1.5, 2.0) and x.complete
            assert md.problems(w.session.model) == []
            d.fill(mat)
            assert d.changes() == {}
        finally:
            _close(w)

    @_fresh
    def test_the_calibration_on_demand(self):
        w, mat = _window()
        try:
            w.do("material_set", material=mat, law=md.HARDENING_SOIL, cohesion=0.0, phi=42.0,
                 psi=16.0, hs_e50=30000.0, hs_eoed=30000.0, hs_eur=90000.0, hs_m=0.55,
                 hs_k0=0.40, ssr=False)
            d = w.materials_dialog(mat)
            assert d.hs_form.isRowVisible(d.hs_calibrate)
            assert d._calibrate_hs() is None, d.hs_calibrated.text()
            text = d.hs_calibrated.text()
            assert text.startswith("Ei = 652") and "α = 1.47" in text, text  # Benz, Table D.1
            assert w.session.model.material(mat).hs_ei is None          # said, not written
        finally:
            _close(w)

    def test_a_material_without_its_parameters_is_marked(self):
        w, mat = _window()
        try:
            w.do("material_set", material=mat, law=md.HARDENING_SOIL, hs_m=0.5)
            d = w.materials_dialog(mat)
            assert "parameters to be given" in d.list.item(0).text()
            assert d._calibrate_hs() == "Give every parameter of the material first."
        finally:
            _close(w)


class TestTheInterpretation:

    def test_the_failure_and_the_cap_have_their_marks_and_the_quantities_their_kind(self):
        pens = (iw.YIELD_PEN, iw.RESIDUAL_PEN, iw.DRY_PEN, iw.SOFTENING_PEN, iw.JOINT_PLANE_PEN)
        assert iw.FAILURE_PEN not in pens and iw.CAP_PEN not in pens + (iw.FAILURE_PEN,)
        ids = [q.id for q in qt.CATALOGUE if q.kind == qt.HARDENING_SOIL]
        assert ids == list(qt.HARDENING_SOIL_QUANTITIES)
        view = iw.ResultsView.__new__(iw.ResultsView) if hasattr(iw, "ResultsView") else None
        if view is None:
            return
        # the marks: a cross on the cone and on the failure, a square on the cap
        from PySide6.QtWidgets import QGraphicsScene
        scene = QGraphicsScene()
        view.scene = lambda: scene
        view.mark_size = 0.1
        view.yielded = [((0.0, 0.0), 1), ((1.0, 0.0), 1 | 128), ((2.0, 0.0), 64)]
        view._draw_yielded()
        colours = [it.pen().color().name() for it in view.yielded_items
                   if not it.path().isEmpty()]
        assert iw.YIELD_PEN in colours and iw.FAILURE_PEN in colours and iw.CAP_PEN in colours


class TestInSpanish:

    def test_the_words(self):
        ui_i18n.set_language("es")
        try:
            w, mat = _window()
            try:
                d = w.materials_dialog(mat)
                names = [d.law.itemText(k) for k in range(d.law.count())]
                assert "Hardening Soil (Schanz; Benz)" in names, names
                assert d.hs_internal.itemText(0) == "Calibrados con E50, Eoed y K0nc"
                assert d.hs_calibrate.text() == "Calibrar ahora"
            finally:
                _close(w)
        finally:
            ui_i18n.set_language("en")
