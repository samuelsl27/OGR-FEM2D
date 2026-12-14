# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.108 (spec 025, part C) — the jointed rock and the ubiquitous joints in
the window:

* **the materials dialog**: the group «Planes of weakness» with up to three
  families (an inclination and a joint property with a strength); enabled
  only with an elastic, Mohr-Coulomb or Hoek-Brown law, and why; Apply sends
  the families and the model takes them; an inclination that is not a number
  is said, not sent; a family is taken away; with an elastic matrix and
  families the strength reduction can be marked (D9);
* **the interpretation**: Joints > Ubiquitous Joints... writes the
  post-process (one step of undo; the results stay valid) and shows its
  quantity, offered only when defined; the quantities of a jointed rock only
  with one; the planes that yield drawn in their own colour (D19);
* **the bench**: the free shear only in plane strain, and sent;
* **in Spanish**: the new words.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QTableWidgetItem  # noqa: E402

from ogr_ui import i18n as ui_i18n  # noqa: E402
from _settings import recent_kept  # noqa: E402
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
    mat = w.do("material_set", name="Roca", E=1e6, nu=0.25, law=md.MOHR_COULOMB,
               cohesion=300.0, phi=35.0)["material"]
    w.do("material_assign", material=mat, x=5.0, y=3.0)
    w.do("joint_property_set", name="Estratos", criterion="mohr_coulomb",
         values={"cohesion": 20.0, "phi": 28.0})
    w.do("joint_property_set", name="Elástica")
    return w, mat


def _close(w):
    w.confirm_discard = lambda: True
    w.close()


class TestTheMaterialsDialog:

    def test_the_families(self):
        w, mat = _window()
        try:
            props = w.session.model.joint_properties
            strong = next(p.id for p in props if p.criterion != md.JOINT_ELASTIC)
            d = w.materials_dialog(mat)
            assert d.families.isEnabled() and d.family_add.isEnabled()
            d.family_add.click()
            d.family_add.click()
            combo = d.families.cellWidget(0, 1)
            # only the properties with a strength are offered
            assert [combo.itemData(k) for k in range(combo.count())] == [strong]
            d.families.setItem(0, 0, QTableWidgetItem("30"))
            d.families.setItem(1, 0, QTableWidgetItem("x"))
            assert not d.apply_shown() and "Family 2" in d.error.text()
            d.families.setItem(1, 0, QTableWidgetItem("-60"))
            assert d.apply_shown(), d.error.text()
            x = w.session.model.material(mat)
            assert x.families == (md.JointFamily(30.0, strong), md.JointFamily(-60.0, strong))
            assert md.problems(w.session.model) == []
            d.fill(mat)
            assert d.families.rowCount() == 2 and d.changes() == {}
            d.family_add.click()
            assert d.families.rowCount() == 3 and not d.family_add.isEnabled()   # at most 3
            d.family_add.click()
            assert d.families.rowCount() == 3
            d.families.setCurrentCell(2, 0)
            d.family_remove.click()
            d.families.setCurrentCell(1, 0)
            d.family_remove.click()
            assert d.apply_shown(), d.error.text()
            assert w.session.model.material(mat).families == (md.JointFamily(30.0, strong),)
            # another law cannot be the matrix: the group is disabled, and why
            d.law.setCurrentIndex(d.law.findData(md.DRUCKER_PRAGER))
            assert not d.families.isEnabled() and "Hoek-Brown" in d.families.toolTip()
            d.law.setCurrentIndex(d.law.findData(md.ELASTIC_LAW))
            assert d.families.isEnabled()
            assert d.ssr.isEnabled()                 # its planes have a strength to reduce
        finally:
            _close(w)


class TestTheInterpretation:

    def test_the_ubiquitous_joints(self):
        from ogr_fem2d.results import calculate as calc
        with recent_kept(), tempfile.TemporaryDirectory() as tmp:
            w, mat = _window()
            try:
                path = Path(tmp) / "m.ogrfem2d"
                w.do("mesh_settings", boundary_nodes=16)
                w.do("mesh_generate")
                w.do("project_save", path=str(path))
                calc.calculate(w.session.model, path)
                w.interpret()
                win = w.interpret_window
                ids = [win.quantity_box.itemData(k) for k in range(win.quantity_box.count())]
                assert qt.UBIQUITOUS not in ids and "jr_slip_1" not in ids
                titles = [a.text() for a in win.menuBar().actions()]
                joints = next(a.menu() for a in win.menuBar().actions()
                              if a.text() == "Joints")
                assert "Ubiquitous Joints..." in [a.text() for a in joints.actions()], titles
                strong = next(p.id for p in w.session.model.joint_properties
                              if p.criterion != md.JOINT_ELASTIC)
                d = win.ubiquitous_dialog()
                d.add()
                d.table.setItem(0, 0, QTableWidgetItem("45"))
                d.joints_and_rock.setChecked(True)
                assert d.apply(), d.error.text()
                assert w.session.model.ubiquitous == md.Ubiquitous(
                    (md.JointFamily(45.0, strong),), True)
                win.show_ubiquitous()
                assert win.quantity == qt.UBIQUITOUS
                assert w.session.call("results_open")["state"] == "valid"
                # undone in one step
                w.do("project_history", action="undo")
                assert w.session.model.ubiquitous == md.Ubiquitous()
            finally:
                _close(w)

    def test_the_planes_have_their_colour_and_the_quantities_their_kind(self):
        assert iw.JOINT_PLANE_PEN not in (iw.YIELD_PEN, iw.RESIDUAL_PEN, iw.DRY_PEN,
                                          iw.SOFTENING_PEN)
        ids = [q.id for q in qt.CATALOGUE if q.kind == qt.JOINTED_ROCK]
        assert ids == list(qt.JOINTED_ROCK_QUANTITIES)


class TestTheBench:

    def test_the_free_shear(self):
        w, mat = _window()
        try:
            from ogr_fem2d.gui.dialogs.laboratory import LaboratoryDialog
            d = LaboratoryDialog(w.session.model, w.do, w)
            assert not d.free_shear.isEnabled()                # axisymmetry
            d.analysis.setCurrentIndex(d.analysis.findData(md.PLANE_STRAIN))
            assert d.free_shear.isEnabled()
            d.free_shear.setChecked(True)
            assert d.arguments()["shear"] == "free"
            d.analysis.setCurrentIndex(d.analysis.findData(md.AXISYMMETRIC))
            assert not d.free_shear.isChecked() and d.arguments()["shear"] == "held"
        finally:
            _close(w)


class TestInSpanish:

    def test_the_words(self):
        ui_i18n.set_language("es")
        try:
            w, mat = _window()
            try:
                d = w.materials_dialog(mat)
                assert d.family_add.text() == "Añadir familia"
                assert d.families.horizontalHeaderItem(1).text() == "Propiedad de junta"
                from ogr_fem2d.gui.dialogs.ubiquitous import UbiquitousDialog
                u = UbiquitousDialog(w.session.model, lambda *a, **k: (None, None), w)
                assert u.windowTitle() == "Juntas ubicuas" and u.joints_only.text() == "Solo juntas"
            finally:
                _close(w)
        finally:
            ui_i18n.set_language("en")
