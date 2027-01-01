# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.202 (spec 040, T10; D6; REP-15, I-22, I-23) — Factors by Stage with many
stages.

Invariants protected:

* with 17 stages no column is narrower than its value and the table scrolls;
  the heading is the number of the stage and its tooltip, its name;
* a restraint says where it acts with its tick AND its word, is not typed
  over, and its tick is what is written; its row does not show the internal
  kind, in English or in Spanish;
* a block copied from a sheet, its columns parted by tabs, goes to its
  stages; what falls outside is said.
"""
from __future__ import annotations

import os
from dataclasses import replace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from ogr_ui import i18n as ui_i18n  # noqa: E402

import _flow  # noqa: E402
from ogr_fem2d.gui import i18n as fem_i18n  # noqa: E402
from ogr_fem2d.gui.dialogs import loads  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402

APP = QApplication.instance() or QApplication([])
N = 17


def model() -> md.Model:
    m = _flow.rectangle()
    span = md.Span("ext", (0.0, 0.0), (5.0, 0.0))
    return replace(
        m, stages=tuple(md.Stage(str(k + 1), f"Excavation {k + 1}") for k in range(N)),
        conditions=(md.Condition(md.XY, span, active=tuple(k < 3 for k in range(N))),),
        loads=(md.DistributedLoad(md.Span("ext", (0.0, 4.0), (5.0, 4.0)), 10.0, 10.0,
                                  factors=(1.0,) * N),))


class TestManyStages:
    def test_what_acts_is_seen(self):
        d = loads.StageFactorsDialog(model(), lambda op, **kw: (None, None))
        t = d.table
        assert t.columnCount() == N
        room = t.fontMetrics().horizontalAdvance("-0000.000")
        assert all(t.columnWidth(c) > room for c in range(N))
        assert t.horizontalHeaderItem(4).text() == "5"
        assert t.horizontalHeaderItem(4).toolTip() == "Excavation 5"
        words = [t.item(1, c).text() for c in range(N)]
        assert words == ["yes"] * 3 + ["no"] * (N - 3)
        assert not t.item(1, 0).flags() & Qt.ItemFlag.ItemIsEditable
        assert t.verticalHeaderItem(1).text() == "1. restraint: x and y fixed"
        assert d.changes() == []

    def test_the_tick_is_what_is_written(self):
        d = loads.StageFactorsDialog(model(), lambda op, **kw: (None, None))
        d.table.item(1, 5).setCheckState(Qt.CheckState.Checked)
        assert d.table.item(1, 5).text() == "yes"
        assert d.changes() == [("condition_stage", {"condition": 0, "stage": "6", "active": True,
                                                    "this_stage_only": True})]

    def test_a_block_of_a_sheet(self):
        d = loads.StageFactorsDialog(model(), lambda op, **kw: (None, None))
        d.table.setCurrentCell(0, 14)
        d.paste("0\t0.5\t2\t9\n1\t0\tno\n")
        assert [d.table.item(0, c).text() for c in (14, 15, 16)] == ["0", "0.5", "2"]
        assert [d.table.item(1, c).text() for c in (14, 15, 16)] == ["yes", "no", "no"]
        assert d.error.text().startswith("1 values")
        ops = d.changes()
        assert [(op, kw["stage"]) for op, kw in ops] == [
            ("load_stage", "15"), ("load_stage", "16"), ("load_stage", "17"),
            ("condition_stage", "15")]

    def test_in_spanish(self):
        fem_i18n.install()
        try:
            ui_i18n.set_language("es")
            d = loads.StageFactorsDialog(model(), lambda op, **kw: (None, None))
            assert d.table.verticalHeaderItem(1).text() == "1. restricción: x e y fijas"
            assert d.table.item(1, 0).text() == "sí"
        finally:
            ui_i18n.set_language("en")
