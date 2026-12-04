# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.20 (spec 008, T20; RF-16, RF-17; rules 2, 3, 7) — the law in the
materials dialog, and the yielded points in the interpretation.

Invariants protected:

* **the law** is chosen in the dialog, with a page per law, and every
  field of every page moves the model by one ``material_set`` (rule 7):
  Mohr-Coulomb c, phi, psi, the tension cut-off and the residual values;
  Drucker-Prager c, phi, psi and the match; Hoek-Brown sigma_ci, m_b, s, a,
  GSI, m_i, D, m_g and the residual values;
* **an optional value emptied goes back to none** (the tension cut-off:
  «no limit»), by ``clear``; **the defaults are shown** (psi = 0, no limit,
  the plane strain match);
* **GSI says what the core gives** (m_b, s, a of Hoek et al. 2002) without
  writing it;
* **the yielded points** are in View (rule 3), and after a plastic
  calculation they are drawn: crosses and circles on the canvas.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from _settings import recent_kept  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402

APP = QApplication.instance() or QApplication([])
_KEEP = []


def _window():
    w = MainWindow()
    _KEEP.append(w)
    w.act_new()
    w.do("boundary_add", type=md.EXTERNAL, closed=True,
         points_xy=[[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0]])
    return w


def _close(w):
    w.confirm_discard = lambda: True
    w.close()


class TestTheLawInTheDialog:
    def test_every_field_of_every_page_moves_the_model(self):
        w = _window()
        try:
            dlg = w.materials_dialog()
            dlg.add()
            calls = []
            do = dlg._do
            dlg._do = lambda op, **kw: (calls.append((op, kw)), do(op, **kw))[1]
            pages = {
                md.MOHR_COULOMB: {"cohesion": 50.0, "phi": 30.0, "psi": 5.0, "tension": 10.0,
                                  "residual_cohesion": 10.0, "residual_phi": 28.0,
                                  "residual_tension": 1.0},
                md.DRUCKER_PRAGER: {"cohesion": 40.0, "phi": 25.0, "psi": 2.0},
                md.HOEK_BROWN: {"sigma_ci": 50000.0, "mb": 2.0, "s": 0.004, "a": 0.55,
                                "gsi": 60.0, "mi": 12.0, "disturbance": 0.3, "mg": 1.0,
                                "residual_mb": 1.0, "residual_s": 0.001, "residual_a": 0.6,
                                "residual_gsi": 30.0},
            }
            for law, fields in pages.items():
                dlg.law.setCurrentIndex(dlg.law.findData(law))
                assert dlg.pages.currentIndex() == dlg.law.currentIndex()
                for name, value in fields.items():
                    before = len(calls)
                    dlg.f[law][name].box.setValue(value)
                    assert dlg.apply_shown()
                    mat = w.session.model.materials[0]
                    assert mat.law == law and abs(getattr(mat, name) - value) < 1e-9 * max(1, value), \
                        (law, name)
                    # one material_set, with what changed (the history shows only the last ten)
                    assert [op for op, _ in calls[before:]] == ["material_set"], (law, name)
                    assert name in calls[-1][1], (law, name)
            dlg.law.setCurrentIndex(dlg.law.findData(md.DRUCKER_PRAGER))
            dlg.fit.setCurrentIndex(dlg.fit.findData("inner"))
            assert dlg.apply_shown() and w.session.model.materials[0].fit == "inner"
        finally:
            _close(w)

    def test_none_and_the_defaults(self):
        w = _window()
        try:
            dlg = w.materials_dialog()
            dlg.add()
            dlg.law.setCurrentIndex(dlg.law.findData(md.MOHR_COULOMB))
            mc = dlg.f[md.MOHR_COULOMB]
            assert mc["tension"].box.text() == "(no limit)" and mc["psi"].value() == 0.0
            assert dlg.fit.currentData() == "plane_strain"
            mc["cohesion"].box.setValue(10.0)
            mc["phi"].box.setValue(30.0)
            mc["tension"].box.setValue(2.0)
            assert dlg.apply_shown() and w.session.model.materials[0].tension == 2.0
            mc["tension"].set(None)
            assert dlg.apply_shown() and w.session.model.materials[0].tension is None
        finally:
            _close(w)

    def test_gsi_says_what_the_core_gives(self):
        from ogr_core.materials import calculate_hoek_brown
        w = _window()
        try:
            dlg = w.materials_dialog()
            dlg.add()
            dlg.law.setCurrentIndex(dlg.law.findData(md.HOEK_BROWN))
            hb = dlg.f[md.HOEK_BROWN]
            hb["gsi"].box.setValue(70.0)
            hb["mi"].box.setValue(15.0)
            hb["disturbance"].box.setValue(0.0)
            r = calculate_hoek_brown(70.0, 15.0, 0.0)
            assert f"{r.mb:.4g}" in dlg.from_gsi.text() and hb["mb"].value() is None
        finally:
            _close(w)


class TestTheYieldedPoints:
    def test_in_view_and_drawn(self):
        from dataclasses import replace
        import _models
        from ogr_fem2d.model import ogr_file
        from ogr_fem2d.results import calculate as calc
        from ogr_fem2d.engine.compiled import RUST
        m = _models.meshed(_models.tunnel())
        rock = replace(m.materials[0], law=md.MOHR_COULOMB, cohesion=3000.0, phi=30.0, psi=30.0)
        m = replace(m, materials=(rock,), solver=replace(m.solver, steps=5))
        w = MainWindow()
        _KEEP.append(w)
        try:
            with tempfile.TemporaryDirectory() as d:
                path = Path(d) / "t.ogrfem2d"
                ogr_file.write(m, path)
                calc.calculate(m, path, RUST)
                with recent_kept():
                    w.open_path(str(path))
                win = w.interpret_window
                win.open()
                menus = {a.text(): a for a in win.menuBar().actions()}
                view_menu = menus[next(t for t in menus if t.replace("&", "") in ("View", "Ver"))]
                assert win.actions_by_key["show_yielded"] in view_menu.menu().actions()
                win.actions_by_key["show_yielded"].setChecked(True)
                assert win.act_show_yielded(True) is None
                assert win.view.yielded and win.view.yielded_items
                assert all(mode for _xy, mode in win.view.yielded)
                win.close()
        finally:
            _close(w)
