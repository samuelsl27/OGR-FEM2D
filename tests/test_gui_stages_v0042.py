# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.42 (spec 012, part C: T12 to T14) — the construction by stages in the
window: each region drawn with its material in the stage shown, the dialog
of the excavation relaxation, the summary of the stages, and what the
results say of what entered and what is held.

Invariants protected:

* **the canvas draws the material of the stage shown** (T12): a region that
  takes another material from stage 3 shows it in stage 3 and its first in
  stage 1;
* **the relaxation dialog** (T13): a row per region excavated in some
  stage; the cells of the stages where it is not excavated cannot be
  edited; Apply writes each changed cell in its stage only, by
  ``region_release``, in an order that keeps each step valid (a fraction
  that goes up and one that goes down at once); a text that is not a
  number, and what the model refuses (a fraction going down), are said in
  the dialog;
* **the summary of the stages** (T14) says, stage by stage, what the
  operation gives: the region excavated, the change of material, the
  fraction released, and "nothing changes" for a stage that changes
  nothing;
* **the actions are in their menus** (rule 3): Loading > Excavation
  Relaxation..., Analysis > Stage Summary..., and in the tabs' menu;
* **what the results say** (T14; rule 12): ``results_open`` gives, by
  stage, how many nodes entered and how many elements hold part of their
  excavation force, which the interpretation says by the stage shown.
"""
from __future__ import annotations

import os
import tempfile
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

import _models  # noqa: E402
from ogr_fem2d import api  # noqa: E402
from ogr_fem2d.gui import menus  # noqa: E402
from ogr_fem2d.gui.dialogs.stages import StageSummaryDialog  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import ogr_file, stages  # noqa: E402
from ogr_fem2d.results import calculate  # noqa: E402

APP = QApplication.instance() or QApplication([])
_KEEP = []


def _window():
    w = MainWindow()
    w.resize(900, 700)
    w.show()
    _KEEP.append(w)
    w.act_new()
    w.do("boundary_add", type=md.EXTERNAL, closed=True,
         points_xy=[[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0]])
    w.do("boundary_add", type=md.EXCAVATION, closed=True,
         points_xy=[[4.0, 4.0], [6.0, 4.0], [6.0, 6.0], [4.0, 6.0]])
    rock = w.do("material_set", name="Roca", E=1.0e7, nu=0.2)["material"]
    soft = w.do("material_set", name="Blanda", E=1.0e6, nu=0.3)["material"]
    w.do("material_assign", material=rock, x=1.0, y=1.0)
    w.do("material_assign", material=rock, x=5.0, y=5.0)
    w.do("stage_add")
    w.do("stage_add")
    w.do("region_excavate", x=5.0, y=5.0, stage="2")
    w.view.zoom_all()
    return w, rock, soft


def _close(w):
    w.confirm_discard = lambda: True
    w.close()


def _material_drawn(w, k):
    found = [i.data(0) for i in w.view.region_items if i.data(0)[1] == k]
    assert len(found) == 1, found
    return found[0][2]


class TestTheCanvas:
    def test_the_material_of_the_stage_shown(self):
        w, rock, soft = _window()
        try:
            w.do("material_assign", material=soft, x=1.0, y=1.0, stage="3")
            k = next(i for i, a in enumerate(w.session.model.assignments) if a.point == (1.0, 1.0))
            w.stage_tabs.setCurrentIndex(0)
            assert _material_drawn(w, k) == rock
            w.stage_tabs.setCurrentIndex(2)
            assert _material_drawn(w, k) == soft
        finally:
            _close(w)


class TestTheRelaxationDialog:
    def test_rows_cells_and_apply(self):
        w, _rock, _soft = _window()
        try:
            dlg = w.relaxation_dialog()
            hole = next(i for i, a in enumerate(w.session.model.assignments)
                        if a.point == (5.0, 5.0))
            assert dlg.rows == [hole]
            from PySide6.QtCore import Qt
            assert not dlg.table.item(0, 0).flags() & Qt.ItemFlag.ItemIsEditable
            assert dlg.table.item(0, 1).flags() & Qt.ItemFlag.ItemIsEditable
            dlg.table.item(0, 1).setText("0.4")
            dlg._accept()
            assert w.session.model.assignments[hole].released == (1.0, 0.4, 1.0)
            # one up and one down at once
            dlg = w.relaxation_dialog()
            dlg.table.item(0, 1).setText("0.6")
            dlg.table.item(0, 2).setText("0.7")
            dlg._accept()
            assert w.session.model.assignments[hole].released == (1.0, 0.6, 0.7)
            # both up: the last stage first, or the first step would go down
            dlg = w.relaxation_dialog()
            dlg.table.item(0, 1).setText("0.75")
            dlg.table.item(0, 2).setText("0.9")
            dlg._accept()
            assert dlg.error.text() == ""
            assert w.session.model.assignments[hole].released == (1.0, 0.75, 0.9)
            # not a number; refused by the model
            dlg = w.relaxation_dialog()
            dlg.table.item(0, 1).setText("x")
            dlg._accept()
            assert "from 0 to 1" in dlg.error.text()
            dlg = w.relaxation_dialog()
            dlg.table.item(0, 2).setText("0.5")
            dlg._accept()
            assert "goes down" in dlg.error.text(), dlg.error.text()
            assert w.session.model.assignments[hole].released == (1.0, 0.75, 0.9)
        finally:
            _close(w)


class TestTheSummary:
    def test_what_each_stage_changes(self):
        w, _rock, soft = _window()
        try:
            w.do("material_assign", material=soft, x=1.0, y=1.0, stage="3")
            w.do("region_release", x=5.0, y=5.0, stage="2", released=0.4,
                 this_stage_only=True)
            dlg = w.stage_summary_dialog()
            text = dlg.text.toPlainText()
            for line in ("excavated: region at (5, 5)", "region at (5, 5): 0.4 of its excavation "
                         "force released", "region at (1, 1): material ", " to " + soft):
                assert line in text, (line, text)
            m = w.session.model
            quiet = StageSummaryDialog.describe(m, stages.summary(replace(
                m, assignments=tuple(replace(a, excavated=(False,) * 3, materials=(),
                                             released=()) for a in m.assignments))))
            assert quiet.count("nothing changes") == 3
        finally:
            _close(w)

    def test_the_actions_are_in_their_menus(self):
        assert "relaxation" in menus.MENUS["Loading"]
        assert "stage_summary" in menus.MENUS["Analysis"]
        w, _rock, _soft = _window()
        try:
            texts = [a.text() for a in w.stage_menu().actions()]
            assert w.actions_by_key["stage_summary"].text() in texts
        finally:
            _close(w)


class TestWhatTheResultsSay:
    def test_entered_and_held_by_stage(self):
        m = _models.meshed(_models.with_stages(_models.tunnel(), 4))
        hole = replace(m.assignments[1], excavated=(False, True, True, False))
        m = replace(m, assignments=(m.assignments[0], hole))
        m = stages.set_released(m, (0.0, 0.0), "2", 0.5, this_stage_only=True)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fases.ogrfem2d"
            ogr_file.write(m, path)
            calculate.calculate(m, path)
            ws = api.workspace()
            pid = api.call(ws, "project_open", path=str(path))["project_id"]
            got = api.call(ws, "results_open", project_id=pid)["stages"]
            api.call(ws, "project_close", project_id=pid)
        assert [s["entered_nodes"] > 0 for s in got] == [False, False, False, True]
        assert [s["entered_elements"] > 0 for s in got] == [False, False, False, True]
        assert [s["holding"] > 0 for s in got] == [False, True, False, False]
