# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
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
* ``StagesTableDialog`` (Analysis > Stages...; spec 040, D18): the one table
  of the stages.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QHeaderView,
                               QLabel, QPlainTextEdit, QPushButton, QTableWidget,
                               QTableWidgetItem, QVBoxLayout)

from ogr_ui.i18n import tr

from ...model import model as md
from .. import units
from .coordinates import TableError, read_number
from .fields import KeptEdit, WholeCellCheck
from .frame import commit_cells, fit, not_a_number, numbers_in, row_on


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
        fit(self, QSize(560, 300))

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
        fit(self, QSize(560, 420))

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


class StagesTableDialog(QDialog):
    """The one table of the stages (spec 040, D18), of Analysis > Stages...,
    Groundwater > Stage Times... and Dynamic > Dynamic Stages...: every stage
    in a row, with its name, its time in the unit of the project, whether it
    is a consolidation, whether it is dynamic and the excess a consolidation
    starts with (spec 041, D6); and the step of time of the
    dynamic ones. Insert Before, Insert After and Delete are done in the
    table; OK applies everything as ONE step to undo (``stage_table``) and a
    refusal leaves it as it was typed; Cancel leaves the model untouched.

    ``said(op, **kwargs)`` gives (the result, None) or (None, the refusal)."""

    NAME, TIME, CONSOLIDATION, DYNAMIC, EXCESS = range(5)

    def __init__(self, model: Callable[[], md.Model], said: Callable, parent=None,
                 column: int = NAME):
        super().__init__(parent)
        self.setWindowTitle(tr("Stages"))
        self._model, self._said = model, said
        m = model()
        lay = QVBoxLayout(self)
        note = QLabel(tr(
            "The time is the end of the stage, in the unit of the project (Analysis > Project "
            "Settings), from the start: for a transient flow, the heat, a consolidation or a "
            "dynamic stage. The times grow strictly; only the first may be 0. A consolidation or a "
            "dynamic stage lasts from the end of the one before to its own; the static stages go "
            "before the dynamic ones. The initial excess is added to the pore pressure of the "
            "coupled ground at the start of a consolidation."))
        note.setWordWrap(True)
        lay.addWidget(note)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels([tr("Name"), tr("Time (%s)") % units.time_label(m),
                                              tr("Consolidation"), tr("Dynamic"),
                                              units.titled(m, "Initial excess", "pressure")])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setItemDelegateForColumn(self.CONSOLIDATION, WholeCellCheck(self.table))
        self.table.setItemDelegateForColumn(self.DYNAMIC, WholeCellCheck(self.table))
        numbers_in(self.table, self.TIME, self.EXCESS)
        lay.addWidget(self.table, 1)
        row = QHBoxLayout()
        for text, slot in ((tr("Insert Before"), lambda: self.insert(0)),
                           (tr("Insert After"), lambda: self.insert(1)),
                           (tr("Delete"), lambda: self.delete())):
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        form = QFormLayout()
        self.step = KeptEdit(m.dynamics.time_step)
        form.addRow(tr("Time step Δt of the dynamic stages (s)"), self.step)
        lay.addLayout(form)
        self._form = form
        self.error = QLabel("")
        self.error.setWordWrap(True)
        lay.addWidget(self.error)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        #: of each row: the time of its stage, as it is kept, and as it is shown
        self.times: list[tuple[Optional[float], str]] = []
        self.excesses: list[units.Kept] = []
        self.edits: list[dict] = []
        for k, s in enumerate(m.stages):
            self._put(k, s.name, s.time, s.consolidation, s.dynamic, s.initial_excess)
        self.table.itemChanged.connect(self._ticked)
        self._show_step()
        self.table.setCurrentCell(0, column)
        fit(self, QSize(640, 400))

    def _put(self, k: int, name: str, time: Optional[float] = None, consolidation: bool = False,
             dynamic: bool = False, excess: float = 0.0) -> None:
        text = units.shown(units.time_to_user(self._model(), time))
        self.times.insert(k, (time, text))
        self.table.insertRow(k)
        self.table.setItem(k, self.NAME, QTableWidgetItem(name))
        self.table.setItem(k, self.TIME, QTableWidgetItem(text))
        for col, on in ((self.CONSOLIDATION, consolidation), (self.DYNAMIC, dynamic)):
            flag = QTableWidgetItem("")
            flag.setFlags((flag.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                          & ~Qt.ItemFlag.ItemIsEditable)
            flag.setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)
            self.table.setItem(k, col, flag)
        self.excesses.insert(k, units.Kept(excess, units.measure(self._model(), "pressure")[0]))
        self.table.setItem(k, self.EXCESS, QTableWidgetItem(self.excesses[k].text))
        self._excess_on(k)

    def _excess_on(self, k: int) -> None:
        """The initial excess is only that of a consolidation."""
        on, item = self._on(k, self.CONSOLIDATION), self.table.item(k, self.EXCESS)
        want = (item.flags() | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsEditable) if on \
            else item.flags() & ~(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsEditable)
        if item.flags() != want:
            item.setFlags(want)
            item.setToolTip("" if on else tr("Only in a stage that is a consolidation."))

    def _on(self, k: int, col: int) -> bool:
        item = self.table.item(k, col)
        return item is not None and item.checkState() == Qt.CheckState.Checked

    def _ticked(self, item: QTableWidgetItem) -> None:
        """A stage made static loses the time it had as a dynamic one; made dynamic
        again, it has it back."""
        if item.column() == self.CONSOLIDATION and self.table.item(item.row(), self.EXCESS):
            self._excess_on(item.row())
        if item.column() != self.DYNAMIC:
            return
        time = self.table.item(item.row(), self.TIME)
        if time is not None:
            if self._on(item.row(), self.DYNAMIC):
                if not time.text() and time.data(Qt.ItemDataRole.UserRole):
                    time.setText(time.data(Qt.ItemDataRole.UserRole))
            else:
                time.setData(Qt.ItemDataRole.UserRole, time.text())
                time.setText("")
        self._show_step()

    def _show_step(self) -> None:
        on = any(self._on(k, self.DYNAMIC) for k in range(self.table.rowCount()))
        row_on(self._form, self.step, on, tr("No stage is dynamic."))

    def _row(self) -> int:
        r = self.table.currentRow()
        return r if r >= 0 else self.table.rowCount() - 1

    def insert(self, after: int) -> None:
        """A stage before (0) or after (1) the row chosen: it takes what the one
        before it has, as ``stage_add``."""
        k = self._row() + after
        self.edits.append({"insert": k})
        self._put(k, new_stage_name([self.table.item(r, self.NAME).text()
                                     for r in range(self.table.rowCount())]))
        self.error.setText("")
        self.table.setCurrentCell(k, self.NAME)

    def delete(self) -> None:
        if self.table.rowCount() == 1:
            self.error.setText(tr("The only stage cannot be deleted."))
            return
        k = self._row()
        self.edits.append({"delete": k})
        del self.times[k]
        del self.excesses[k]
        self.table.removeRow(k)
        self.error.setText("")
        self._show_step()

    def changes(self) -> dict:
        """The arguments of ``stage_table``, empty when nothing changed (ValueError
        when a number is not one)."""
        m = self._model()
        rows = []
        for k, (kept, shown) in enumerate(self.times):
            text = self.table.item(k, self.TIME).text().strip()
            rows.append({"name": self.table.item(k, self.NAME).text(),
                         "time": kept if text == shown else
                         units.time_from_user(m, read_number(text)) if text else None,
                         "consolidation": self._on(k, self.CONSOLIDATION),
                         "dynamic": self._on(k, self.DYNAMIC),
                         "initial_excess": self.excesses[k].read(
                             self.table.item(k, self.EXCESS).text() or "0")
                         if self._on(k, self.CONSOLIDATION) else 0.0})
        out = {}
        if self.edits:
            out["edits"] = self.edits
        was = [{key: getattr(s, key) for key in ("name", "time", "consolidation", "dynamic",
                                              "initial_excess")}
               for s in m.stages]
        if self.edits or rows != was:
            out["stages_values"] = rows
        if self.step.isEnabled():
            step = self.step.read()
            if step is not None and step != m.dynamics.time_step:
                out["time_step"] = step
        return out

    def _accept(self) -> None:
        commit_cells(self)
        try:
            kwargs = self.changes()
        except ValueError:
            not_a_number(self)
            return
        if kwargs:
            _got, refused = self._said("stage_table", **kwargs)
            if refused:
                self.error.setText(refused)
                return
        self.accept()


def new_stage_name(names) -> str:
    """«Stage N» (spec 040, D18): N the number of stages with the new one, or the
    first after it that no stage is called by."""
    names = list(names)
    n = len(names) + 1
    while tr("Stage %d") % n in names:
        n += 1
    return tr("Stage %d") % n
