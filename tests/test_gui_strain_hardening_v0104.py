# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.104 (spec 024, part C) — the hardening-softening material in the window:

* **the materials dialog**: the type «Hardening-softening» with its page; E
  and ν enabled (its elasticity), the variations with depth and the strength
  reduction disabled, and why; the source's law shows φ, c, εᶠ and εᶜ and
  hides the table, the table the other way round (rule 7, D3); Apply sends
  the law, its parameters and its table, the model takes them; a table cell
  that is not a number is said, not sent; rows are added and taken away; the
  list marks a material without its parameters;
* **the interpretation**: the quantities of the state offered only with a
  material of the law; the points softening drawn in their own colour (D9);
* **in Spanish**: the new words.
"""
from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QTableWidgetItem  # noqa: E402

from ogr_ui import i18n as ui_i18n  # noqa: E402
from ogr_fem2d.gui.interpret import window as iw  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.results import quantities as qt  # noqa: E402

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

    def test_the_page_the_source_s_law_and_the_table(self):
        w, mat = _window()
        try:
            d = w.materials_dialog(mat)
            d.law.setCurrentIndex(d.law.findData(md.STRAIN_HARDENING))
            assert d.pages.currentIndex() == d.law.findData(md.STRAIN_HARDENING)
            assert d.E.box.isEnabled() and d.nu.box.isEnabled()
            assert not d.variations_button.isEnabled() and not d.ssr.isEnabled()
            assert "not reduced" in d.ssr_note.text()
            sh = d.f[md.STRAIN_HARDENING]
            assert d.sh_form.isRowVisible(sh["sh_phi"].box)
            assert not d.sh_form.isRowVisible(d.sh_table)
            for name, value in (("sh_phi", 30.0), ("sh_psi", 5.0), ("sh_c", 20.0),
                                ("sh_ef", 0.005), ("sh_ec", 0.02)):
                sh[name].box.setValue(value)
            got = d.changes()
            assert got["law"] == md.STRAIN_HARDENING and got["sh_phi"] == 30.0
            assert got["sh_ec"] == 0.02 and "sh_table" not in got
            assert d.apply_shown(), d.error.text()
            x = w.session.model.material(mat)
            assert (x.law, x.sh_phi, x.sh_psi, x.sh_c, x.sh_ef, x.sh_ec) == \
                (md.STRAIN_HARDENING, 30.0, 5.0, 20.0, 0.005, 0.02)
            assert x.E == 3e4 and x.complete and md.problems(w.session.model) == []
            # the table: phi, c, eps_f and eps_c go; a bad cell is said
            d.sh_hardening.setCurrentIndex(d.sh_hardening.findData(md.SH_TABLE))
            assert not d.sh_form.isRowVisible(sh["sh_phi"].box)
            assert d.sh_form.isRowVisible(d.sh_table) and d.sh_form.isRowVisible(d.sh_buttons)
            d.sh_add_row.click()
            d.sh_add_row.click()
            d.sh_add_row.click()
            assert d.sh_table.rowCount() == 3 and d.sh_table.item(0, 0).text() == "0"
            for k, row in enumerate(((0.0, 10.0, 20.0), (0.004, 30.0, 20.0), ("x", 33.0, 0.0))):
                for j, v in enumerate(row):
                    d.sh_table.setItem(k, j, QTableWidgetItem(str(v)))
            assert not d.apply_shown() and "Row 3" in d.error.text()
            d.sh_table.setItem(2, 0, QTableWidgetItem("0.02"))
            d.sh_dilatancy.setCurrentIndex(d.sh_dilatancy.findData(md.SH_NO_CONTRACTION))
            assert d.apply_shown(), d.error.text()
            x = w.session.model.material(mat)
            assert x.sh_hardening == md.SH_TABLE and x.sh_dilatancy == md.SH_NO_CONTRACTION
            assert x.sh_table == ((0.0, 10.0, 20.0), (0.004, 30.0, 20.0), (0.02, 33.0, 0.0))
            assert x.sh_phi is None and x.sh_c is None and x.sh_ef is None and x.sh_ec is None
            assert x.complete and md.problems(w.session.model) == []
            # shown again as it is; nothing to send
            d.fill(mat)
            assert d.sh_table.rowCount() == 3 and d.changes() == {}
            # a row taken away
            d.sh_table.setCurrentCell(2, 0)
            d.sh_remove_row.click()
            assert d.apply_shown(), d.error.text()
            assert w.session.model.material(mat).sh_table == ((0.0, 10.0, 20.0),
                                                               (0.004, 30.0, 20.0))
        finally:
            _close(w)

    def test_a_material_without_its_parameters_is_marked(self):
        w, mat = _window()
        try:
            w.do("material_set", material=mat, law=md.STRAIN_HARDENING, sh_psi=5.0)
            d = w.materials_dialog(mat)
            assert "parameters to be given" in d.list.item(0).text()
        finally:
            _close(w)


class TestTheInterpretation:

    def test_softening_has_its_colour_and_the_quantities_their_kind(self):
        assert iw.SOFTENING_PEN not in (iw.YIELD_PEN, iw.RESIDUAL_PEN, iw.DRY_PEN)
        ids = [q.id for q in qt.CATALOGUE if q.kind == qt.STRAIN_HARDENING]
        assert ids == list(qt.STRAIN_HARDENING_QUANTITIES)


class TestInSpanish:

    def test_the_words(self):
        ui_i18n.set_language("es")
        try:
            w, mat = _window()
            try:
                d = w.materials_dialog(mat)
                names = [d.law.itemText(k) for k in range(d.law.count())]
                assert "Endurecimiento y ablandamiento (Vermeer y de Borst)" in names, names
                assert d.sh_hardening.itemText(1) == "Una tabla de κ, φ, c"
                assert d.sh_dilatancy.itemText(1) == "La de Rowe, sin contracción"
                assert d.sh_add_row.text() == "Añadir fila"
            finally:
                _close(w)
        finally:
            ui_i18n.set_language("en")
