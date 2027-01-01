# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The stages, in one table (v0.0.205, spec 040, D17-D19).

Invariants:

* a stage put in or taken out lengthens or shortens what the interfaces and the piles
  have per stage, as the rest of the model (D17, REP-27); a census of the model finds
  every tuple per stage of its parts;
* the force at the head of a pile is written in a table with a column per stage, and a
  block of a sheet is pasted in it;
* the table of the stages is applied as one step to undo, and Cancel leaves the model
  as it was; the three entries of the menus open it (D18);
* a stage put in has a name; its ticks are seen and change with a click anywhere in
  the cell; what is being typed in a cell is not lost when OK is pressed;
* a value put back after Apply is written (``frame.following``).
"""
from __future__ import annotations

import os
import sys
from dataclasses import fields, is_dataclass, replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QPoint, Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import (QApplication, QDialogButtonBox, QLineEdit, QTableWidget)  # noqa

import _flow  # noqa: E402
import test_gui_flow_v0065 as tg  # noqa: E402
import test_gui_interfaces_v0061 as ti  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import stages  # noqa: E402


def _with_lines(w):
    """An interface and a pile with a force at its head, in the model of 0061."""
    if len(w.session.model.stages) < 2:
        w.do("stage_add", name="two")
    w.do("interface_add", liner="l1", vertices=[[0.0, 4.0], [10.0, 4.0]], joint_plus="j1",
         open_start=True, open_end=True)
    w.do("pile_add", section="l2", shaft="j1", vertices=[[5.0, 10.0], [5.0, 6.0]])
    first = w.session.model.stages[0].id
    w.do("pile_edit", pile=0, head_loads={first: [3.0, -40.0]})


def _per_stage(thing, n, where=""):
    """(the path, the length) of every tuple of ``n`` of a part of the model."""
    if is_dataclass(thing):
        for f in fields(thing):
            yield from _per_stage(getattr(thing, f.name), n, f"{where}.{f.name}")
    elif isinstance(thing, tuple):
        if len(thing) == n and where.rsplit(".", 1)[-1] in PER_STAGE:
            yield where
        for k, x in enumerate(thing):
            yield from _per_stage(x, n, f"{where}[{k}]")


#: the names of what has a value per stage
PER_STAGE = ("installed", "slips", "head_loads", "active", "factors", "values", "released",
             "excavated", "pull_factors", "water_surfaces", "materials")


class TestThePiles:
    def test_a_stage_in_and_out(self):
        w = ti._window()
        try:
            _with_lines(w)
            n = len(w.session.model.stages)
            w.do("stage_add", index=1, name="between")
            m = w.session.model
            assert len(m.stages) == n + 1
            (x,), (p,) = m.interfaces, m.piles
            assert x.installed == p.installed == (True,) * (n + 1)
            # as stage_add says: it takes what the stage before it has
            assert p.head_loads[:2] == ((3.0, -40.0), (3.0, -40.0))
            w.do("stage_delete", stage=m.stages[0].id)
            m = w.session.model
            assert m.piles[0].head_loads == ((3.0, -40.0),) + ((0.0, 0.0),) * (n - 1)
            assert len(m.interfaces[0].installed) == n
        finally:
            ti._close(w)

    def test_nothing_per_stage_is_left_behind(self):
        """Every class of the model with something per stage: ``_each_stage_table``
        names them one by one, and a new one would be forgotten."""
        import inspect
        source = inspect.getsource(stages._each_stage_table)
        for name, cls in inspect.getmembers(md, inspect.isclass):
            if not is_dataclass(cls) or cls.__module__ != md.__name__:
                continue
            for f in fields(cls):
                if f.name in ("installed", "slips", "head_loads", "active", "released",
                              "pull_factors", "excavated", "water_surfaces"):
                    assert f"{f.name}=" in source, (name, f.name)
        for part in ("m.interfaces", "m.piles", "m.liners", "m.bolts", "m.joints",
                     "m.joint_networks", "m.flow_conditions", "m.thermal_conditions",
                     "d.loads", "d.boundaries"):
            assert part in source, part

    def test_the_head_by_stage(self):
        w = ti._window()
        try:
            _with_lines(w)
            d = w.piles_dialog()
            n = len(w.session.model.stages)
            assert (d.heads.rowCount(), d.heads.columnCount()) == (2, n) and n >= 2
            assert [d.heads.item(r, 0).text() for r in range(2)] == ["3", "-40"]
            steps = w.session.history()[0]
            d.heads.setCurrentCell(0, 0)
            QApplication.clipboard().setText("1\t2\n-10\t-20\n")
            QTest.keyClick(d.heads, Qt.Key.Key_V, Qt.KeyboardModifier.ControlModifier)
            assert d.apply(), d.message.text()
            assert w.session.model.piles[0].head_loads[:2] == ((1.0, -10.0), (2.0, -20.0))
            assert w.session.history()[0] != steps         # written, as one more step
            # put back after Apply, it is written again
            d.heads.item(0, 0).setText("3")
            assert d.apply() and w.session.model.piles[0].head_loads[0] == (3.0, -10.0)
            d.heads.item(0, 0).setText("x")
            assert not d.apply() and "«x»" in d.message.text()
        finally:
            ti._close(w)


class TestTheTable:
    def _open(self, n=2):
        m = _flow.rectangle(npe=6)
        for k in range(len(m.stages), n):
            m = stages.insert_stage(m, k, str(k + 1), f"Stage {k + 1}")
        return tg._Open(m, calculated=False)

    def test_one_step_and_cancel(self):
        with self._open() as o:
            w = o.w
            was = w.session.model
            d = w.stages_table_dialog()
            names = [s.name for s in was.stages]
            d.table.setCurrentCell(1, 0)
            d.insert(1)
            d.insert(1)
            assert [d.table.item(k, 0).text() for k in range(4)] == names + ["Stage 3", "Stage 4"]
            d.table.setCurrentCell(0, 0)
            d.delete()
            d.table.item(0, d.NAME).setText("first")
            d.table.item(1, d.TIME).setText("3600")
            assert w.session.model is was                    # nothing until OK
            d.reject()
            assert w.session.model is was
            steps = len(w.session.history()[0])
            d._accept()
            m = w.session.model
            assert d.result() == 1, d.error.text()
            assert [(s.name, s.time) for s in m.stages] == [
                ("first", None), ("Stage 3", 3600.0), ("Stage 4", None)]
            assert len(w.session.history()[0]) == steps + 1
            w.do("project_history", action="undo")
            assert w.session.model == was

    def test_it_copies_as_stage_add(self):
        """The same model as the operations one by one."""
        with self._open(3) as o:
            w = o.w
            d = w.stages_table_dialog()
            d.table.setCurrentCell(1, 0)
            d.insert(0)
            d.table.setCurrentCell(0, 0)
            d.delete()
            m = w.session.model
            want = stages.delete_stage(stages.insert_stage(m, 1, "4", "Stage 4"), m.stages[0].id)
            d._accept()
            assert w.session.model == want

    def test_the_three_entries(self):
        with self._open() as o:
            w = o.w
            for d, column in ((w.stages_table_dialog(), 0), (w.stage_times_dialog(), 1),
                              (w.dynamic_dialog("dynamic_stages"), 3)):
                assert type(d).__name__ == "StagesTableDialog"
                assert d.table.currentColumn() == column

    def test_the_step_of_time_with_its_stage(self):
        """I-54: a dynamic stage and its step, without going to another dialog."""
        with self._open() as o:
            w = o.w
            d = w.stages_table_dialog()
            assert not d.step.isEnabled() and d.step.toolTip()
            d.table.item(1, d.DYNAMIC).setCheckState(Qt.CheckState.Checked)
            d.table.item(1, d.TIME).setText("0.5")
            assert d.step.isEnabled()
            d._accept()
            assert d.result() == 0 and "step of time" in d.error.text()
            d.step.setText("0.01")
            steps = len(w.session.history()[0])
            d._accept()
            assert d.result() == 1, d.error.text()
            m = w.session.model
            assert m.stages[1].dynamic and m.dynamics.time_step == 0.01
            assert len(w.session.history()[0]) == steps + 1

    def test_a_click_anywhere_in_the_cell(self):
        with self._open() as o:
            d = o.w.stages_table_dialog()
            d.show()
            QApplication.processEvents()
            at = d.table.visualItemRect(d.table.item(1, d.CONSOLIDATION))
            on = lambda: d.table.item(1, d.CONSOLIDATION).checkState() == Qt.CheckState.Checked
            for where in (at.center(), at.topLeft() + QPoint(8, at.height() // 2)):
                was = on()
                QTest.mouseClick(d.table.viewport(), Qt.MouseButton.LeftButton, pos=where)
                assert on() != was, where
            d.table.setCurrentCell(1, d.CONSOLIDATION)
            was = on()
            QTest.keyClick(d.table, Qt.Key.Key_Space)
            assert on() != was

    def test_what_is_being_typed_is_not_lost(self):
        with self._open() as o:
            d = o.w.stages_table_dialog()
            d.show()
            d.insert(1)
            d.table.setCurrentCell(1, d.TIME)
            d.table.editItem(d.table.item(1, d.TIME))
            assert d.table.state() == QTableWidget.State.EditingState
            editor = [e for e in d.table.viewport().findChildren(QLineEdit)][-1]
            editor.setText("86400")
            d.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
            assert d.result() == 1, d.error.text()
            assert o.w.session.model.stages[1].time == 86400.0

    def test_insert_from_the_menu_has_a_name(self):
        with self._open() as o:
            o.w.act_stage_insert()
            assert o.w.session.model.stages[1].name == "Stage 3"


class TestTheOperation:
    def test_what_it_refuses(self):
        with tg._Open(_flow.rectangle(npe=6), calculated=False) as o:
            call = o.w.said
            was = o.w.session.model
            n = len(was.stages)
            for kwargs, word in (({"edits": [{"move": 1}]}, "edits[0]"),
                                 ({"edits": [{"insert": 99}]}, "99"),
                                 ({"edits": [{"delete": n}]}, str(n)),
                                 ({"stages_values": [{}] * (n + 1)}, str(n + 1)),
                                 ({"stages_values": [{"colour": 1}] * n}, "stages_values[0]"),
                                 ({"stages_values": [{"time": -1.0}] * n}, "time")):
                got, why = call("stage_table", **kwargs)
                assert got is None and word in why, (kwargs, why)
            assert o.w.session.model is was
