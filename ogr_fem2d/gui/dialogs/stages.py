# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The dialogs of the construction by stages (spec 012, part C).

* ``RelaxationDialog`` (Loading > Excavation Relaxation...): a table with a
  row per region excavated in some stage and a column per stage, the
  fraction of its excavation force released by the end of that stage (a
  total, 0 to 1; D1). A cell where the region is not excavated is not
  editable (rule 7: there it would do nothing). Apply writes each changed
  cell with ``region_release`` in that stage only, in an order that keeps
  every step valid when the fractions go one way (up: from the last stage;
  down: from the first); what the model refuses is said and nothing after
  it is written.
* ``StageSummaryDialog`` (Analysis > Stage Summary...): what changes in
  each stage (``stage_summary``, D8), as text, read only.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QHeaderView, QLabel, QPlainTextEdit,
                               QTableWidget, QTableWidgetItem, QVBoxLayout)

from ogr_ui.dialog_size import open_at_content_size
from ogr_ui.i18n import tr

from ...model import model as md
from .. import units
from .coordinates import TableError, read_number


def _point(p) -> str:
    return f"({units.number(p[0], 'g')}, {units.number(p[1], 'g')})"


class RelaxationDialog(QDialog):
    """The fractions of the excavation force released, region by stage."""

    def __init__(self, m: md.Model, do: Callable, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Excavation Relaxation"))
        self.model, self._do = m, do
        lay = QVBoxLayout(self)
        note = QLabel(tr(
            "The fraction of the excavation force of each region released by the end of each "
            "stage (0 to 1, a total): the rest is held on its boundary, as a pressure on the "
            "wall brought down from the initial one. 1 releases it all. A region that comes "
            "back must have released it all in the stage before."))
        note.setWordWrap(True)
        lay.addWidget(note)
        self.rows = [k for k, a in enumerate(m.assignments) if any(a.excavated)]
        n = len(m.stages)
        self.table = QTableWidget(len(self.rows), n)
        self.table.setHorizontalHeaderLabels([s.name or tr("Stage %s") % s.id for s in m.stages])
        self.table.setVerticalHeaderLabels(
            [tr("Region at %s") % _point(m.assignments[k].point) for k in self.rows])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        for r, k in enumerate(self.rows):
            for s in range(n):
                self.table.setItem(r, s, self._cell(k, s))
        lay.addWidget(self.table)
        if not self.rows:
            lay.addWidget(QLabel(tr("No region is excavated in any stage.")))
        self.error = QLabel("")
        self.error.setWordWrap(True)
        lay.addWidget(self.error)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("Apply"))
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        open_at_content_size(self, QSize(560, 300))

    def _cell(self, k: int, s: int) -> QTableWidgetItem:
        a = self.model.assignments[k]
        item = QTableWidgetItem(units.number(a.released_in(s), "g") if a.excavated[s] else "")
        if not a.excavated[s]:
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            item.setToolTip(tr("The region is not excavated in this stage."))
        return item

    def changes(self) -> list[tuple[str, dict]]:
        """The operations that make the table the model's, in order."""
        out = []
        for r, k in enumerate(self.rows):
            a = self.model.assignments[k]
            row = []
            for s, stage in enumerate(self.model.stages):
                if not a.excavated[s]:
                    continue
                text = self.table.item(r, s).text().strip()
                try:
                    value = read_number(text)
                except TableError:
                    raise TableError(tr("Row %d, %s: write a number from 0 to 1.") % (
                        r + 1, self.table.horizontalHeaderItem(s).text())) from None
                if value != a.released_in(s):
                    row.append((s, stage.id, value, value > a.released_in(s)))
            # up: from the last stage; down: from the first (each step valid)
            row.sort(key=lambda c: -c[0] if c[3] else c[0])
            out += [("region_release", {"x": a.point[0], "y": a.point[1], "stage": sid,
                                        "released": value, "this_stage_only": True})
                    for _s, sid, value, _up in row]
        return out

    def _accept(self) -> None:
        try:
            changes = self.changes()
        except TableError as err:
            self.error.setText(str(err))
            return
        for op, kwargs in changes:
            _got, refused = self._do(op, **kwargs)
            if refused:
                self.error.setText(refused)
                return
        self.accept()


class StageSummaryDialog(QDialog):
    """What changes in each stage, read only (spec 012, D8)."""

    def __init__(self, m: md.Model, rows: list[dict], parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Stage Summary"))
        lay = QVBoxLayout(self)
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.text.setPlainText(self.describe(m, rows))
        lay.addWidget(self.text)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText(tr("Close"))
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        open_at_content_size(self, QSize(560, 420))

    @staticmethod
    def describe(m: md.Model, rows: list[dict]) -> str:
        """The summary as text, a block per stage."""
        lines = []
        for row in rows:
            title = tr("Stage %s") % row["stage"] + (f" ({row['name']})" if row["name"] else "")
            lines.append(title)
            said = []
            for p in row["excavated"]:
                said.append(tr("excavated: region at %s") % _point(p))
            for p in row["entered"]:
                said.append(tr("enters, unstressed: region at %s") % _point(p))
            for p, old, new in row["materials"]:
                said.append(tr("region at %s: material %s to %s") % (_point(p), old, new))
            for p, value in row["released"]:
                said.append(tr("region at %s: %s of its excavation force released") % (
                    _point(p), units.number(value, "g")))
            for k in row["conditions_on"]:
                said.append(tr("condition %d acts") % (k + 1))
            for k in row["conditions_off"]:
                said.append(tr("condition %d stops acting") % (k + 1))
            for kind, k, old, new in row["factors"]:
                what = tr("load %d") if kind == "load" else tr("imposed displacement %d")
                said.append(tr("%s: factor %s to %s") % (what % (k + 1),
                                                         "-" if old is None else
                                                         units.number(old, "g"),
                                                         "-" if new is None else
                                                         units.number(new, "g")))
            lines += ["  " + s for s in (said or [tr("nothing changes")])]
            lines.append("")
        return "\n".join(lines).rstrip() + "\n"
