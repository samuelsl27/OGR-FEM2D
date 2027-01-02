# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The dialogs of the conditions and the loads (spec 006, T27; RF-14, RF-16;
spec 004, D6, D7 and D10): what an imposed displacement, a distributed load
or a point load is, before it is put on the boundary by clicks; and the
factors of every load and condition in every stage.

* **the convention is written next to each value** (RF-16): a normal load
  is positive when it pushes into the ground; the other orientations are
  positive along their direction (vertical: downward); a point load is per
  metre out of the plane (in axisymmetry, of the whole ring); a
  displacement is along +x and +y;
* **the factors by stage** (D10): the total in a stage is factor x value; a
  restraint is active or not (its tick and its word); an imposed
  displacement whose factor is empty does not act there. A column per stage
  by its number, the name in the tooltip, and the table scrolls (spec 040,
  D6). Each change is one operation
  (``load_stage``, ``condition_stage``) in that stage only.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QEvent, QSize, Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QDialogButtonBox,
                               QFormLayout, QHeaderView, QLabel, QTableWidget,
                               QTableWidgetItem, QVBoxLayout)

from ogr_core.units import Quantity as Q
from ogr_ui.i18n import tr

from ...model import model as md
from .. import units
from .coordinates import TableError, read_number
from .fields import KeptBox, Number
from .frame import fit

ORIENTATION_NAMES = {
    md.NORMAL: "Normal to the boundary (+ into the ground)",
    md.VERTICAL: "Vertical (+ downward)",
    md.HORIZONTAL: "Horizontal (+ towards +x)",
    md.ANGLE_FROM_HORIZONTAL: "At an angle from the horizontal (anticlockwise)",
    "angle_to_boundary": "At an angle to the boundary (anticlockwise)",
}


def _buttons(dialog: QDialog, verb: str) -> QDialogButtonBox:
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                               | QDialogButtonBox.StandardButton.Cancel)
    buttons.button(QDialogButtonBox.StandardButton.Ok).setText(verb)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    return buttons


class ImposeDialog(QDialog):
    """An imposed displacement: ux and/or uy (an empty one is not imposed)."""

    def __init__(self, m: md.Model, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Impose Displacement"))
        lay = QVBoxLayout(self)
        form = self.form = QFormLayout()
        # what is not imposed is not freed (spec 042, D4)
        said = tr("(not imposed: the restraint of the segment holds)")
        self.ux = Number(m, None, Q.LENGTH, decimals=6, lo=-1e9, none_text=said)
        self.uy = Number(m, None, Q.LENGTH, decimals=6, lo=-1e9, none_text=said)
        form.addRow(tr("ux (+ towards +x)"), self.ux.box)
        form.addRow(tr("uy (+ upward)"), self.uy.box)
        lay.addLayout(form)
        lay.addWidget(QLabel(tr("Then click the segments or vertices where it goes.")))
        lay.addWidget(_buttons(self, tr("Choose where")))

    def params(self) -> dict:
        out = {"kind": md.DISPLACEMENT}
        for name, box in (("ux", self.ux), ("uy", self.uy)):
            v = box.value()
            if v is not None:
                out[name] = v
        return out


class SpringDialog(QDialog):
    """A static spring to the ground (spec 042, D14): kx and ky."""

    def __init__(self, m: md.Model, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Add Spring"))
        lay = QVBoxLayout(self)
        form = self.form = QFormLayout()
        self.kx, self.ky = (KeptBox(m, 0.0, 0.0, 1e15, decimals=3, measure="spring")
                            for _c in "xy")
        form.addRow(tr("Horizontal stiffness kx"), self.kx)
        form.addRow(tr("Vertical stiffness ky"), self.ky)
        lay.addLayout(form)
        note = QLabel(tr("It has no force when it is installed: its force is that of the "
                         "displacement since then. Factors by Stage, in the Loading menu, says in "
                         "which stages it is. In axisymmetry it is that of the whole ring. Then "
                         "click the vertices where it goes."))
        note.setWordWrap(True)
        lay.addWidget(note)
        buttons = _buttons(self, tr("Choose where"))
        self.ok = buttons.button(QDialogButtonBox.StandardButton.Ok)
        lay.addWidget(buttons)
        for box in (self.kx, self.ky):
            box.valueChanged.connect(self._enable)
        self._enable()

    def _enable(self, *_a) -> None:
        on = bool(self.kx.si() or self.ky.si())
        self.ok.setEnabled(on)
        self.ok.setToolTip("" if on else tr("Give kx or ky a stiffness above 0."))

    def params(self) -> dict:
        return {"kind": md.SPRING, "kx": self.kx.si(), "ky": self.ky.si()}


class LoadDialog(QDialog):
    """A distributed load (from its start to its end) or a point load."""

    def __init__(self, m: md.Model, kind: str, parent=None):
        super().__init__(parent)
        self.kind = kind
        point = kind == "point"
        self.setWindowTitle(tr("Add Point Load") if point else tr("Add Distributed Load"))
        lay = QVBoxLayout(self)
        form = self.form = QFormLayout()
        q = Q.FORCE if point else Q.PRESSURE
        self.magnitude = Number(m, 0.0, q)
        self.magnitude_end = None
        if point:
            per = (tr("of the whole ring") if m.analysis == md.AXISYMMETRIC
                   else tr("per metre out of the plane"))
            form.addRow(tr("Magnitude (%s)") % per, self.magnitude.box)
        else:
            self.magnitude_end = Number(m, None, q, lo=-1e12 - 1.0,
                                        none_text=tr("(as at the start)"))
            form.addRow(tr("Magnitude at the start"), self.magnitude.box)
            form.addRow(tr("Magnitude at the end"), self.magnitude_end.box)
        self.orientation = QComboBox()
        for key in (md.POINT_ORIENTATIONS if point else md.ORIENTATIONS):
            self.orientation.addItem(tr(ORIENTATION_NAMES.get(key, key)), key)
        form.addRow(tr("Orientation"), self.orientation)
        self.angle = Number(m, 0.0, Q.ANGLE)
        form.addRow(tr("Angle"), self.angle.box)
        self.orientation.currentIndexChanged.connect(self._show_angle)
        self._show_angle()
        lay.addLayout(form)
        lay.addWidget(QLabel(tr("Then click the vertices where it goes.") if point else
                             tr("Then click the segments where it goes (start to end, in the "
                                "order of the boundary's vertices).")))
        lay.addWidget(_buttons(self, tr("Choose where")))

    def _show_angle(self) -> None:
        on = "angle" in (self.orientation.currentData() or "")
        self.angle.box.setEnabled(on)
        self.angle.box.setToolTip("" if on else tr("Only for an orientation at an angle."))

    def params(self) -> dict:
        out = {"kind": self.kind, "magnitude": self.magnitude.value(),
               "orientation": self.orientation.currentData()}
        if "angle" in out["orientation"]:
            out["angle"] = self.angle.value()
        if self.magnitude_end is not None and self.magnitude_end.value() is not None:
            out["magnitude_end"] = self.magnitude_end.value()
        return out


#: the restraints, said (the names of the conditions of the Displacements menu)
RESTRAINT_NAMES = {md.X: "x fixed", md.Y: "y fixed", md.XY: "x and y fixed", md.FREE: "free",
                   md.INFINITE: "infinite", md.SPRING: "spring"}
#: the room a tick takes in a cell, pixels
CHECK_PX = 28


def stage_columns(table: QTableWidget, m: md.Model) -> None:
    """A column per stage: its number, and its name in the tooltip. Many stages are
    many narrow columns, and the table scrolls (spec 040, D6)."""
    table.setColumnCount(len(m.stages))
    for s, stage in enumerate(m.stages):
        head = QTableWidgetItem(str(s + 1))
        head.setToolTip(stage.name or tr("Stage %s") % stage.id)
        table.setHorizontalHeaderItem(s, head)
    header = table.horizontalHeader()
    width = header.fontMetrics().horizontalAdvance("-0000.000") + CHECK_PX
    header.setMinimumSectionSize(width)
    header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
    header.setDefaultSectionSize(width)


def is_paste(event) -> bool:
    return event.type() == QEvent.Type.KeyPress and event.matches(QKeySequence.StandardKey.Paste)


def paste_block(table: QTableWidget, text: str, write: Callable | None = None) -> str:
    """Values by rows, a column per tab, from the cell chosen: what a sheet copies.
    The cells past the table are left out, and what is given back says so."""
    write = write or (lambda item, cell: item.setText(cell.strip()))
    row0, col0 = max(table.currentRow(), 0), max(table.currentColumn(), 0)
    left = 0
    for i, line in enumerate(text.rstrip("\r\n").splitlines()):
        for j, cell in enumerate(line.split("\t")):
            item = table.item(row0 + i, col0 + j)
            if item is None:
                left += 1
            else:
                write(item, cell)
    return tr("%d values fall outside the table and were left out.") % left if left else ""


class StageFactorsDialog(QDialog):
    """Every load and condition by stage: a factor, or active or not."""

    def __init__(self, m: md.Model, do: Callable, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Factors by Stage"))
        self.model, self._do = m, do
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(tr("The total in a stage is factor × value (0 takes a load off); a "
                                "restraint is ticked where it acts; an imposed displacement with "
                                "no factor does not act there.")))
        self.rows: list[tuple[str, int]] = [("load", k) for k in range(len(m.loads))]
        self.rows += [("condition", k) for k in range(len(m.conditions))]
        n = len(m.stages)
        self.table = QTableWidget(len(self.rows), n)
        stage_columns(self.table, m)
        self.table.setVerticalHeaderLabels([self._name(kind, k) for kind, k in self.rows])
        self.table.installEventFilter(self)
        self.table.itemChanged.connect(self._ticked)
        for r, (kind, k) in enumerate(self.rows):
            for s in range(n):
                self.table.setItem(r, s, self._cell(kind, k, s))
        lay.addWidget(self.table)
        self.error = QLabel("")
        self.error.setWordWrap(True)
        lay.addWidget(self.error)
        buttons = _buttons(self, tr("Apply"))
        buttons.accepted.disconnect()
        buttons.accepted.connect(self._accept)
        lay.addWidget(buttons)
        fit(self, QSize(560, 320))

    def _name(self, kind: str, k: int) -> str:
        if kind == "load":
            ld = self.model.loads[k]
            what = tr("point load") if isinstance(ld, md.PointLoad) else tr("distributed load")
        else:
            c = self.model.conditions[k]
            what = tr("imposed displacement") if c.kind == md.DISPLACEMENT else \
                tr("spring") if c.kind == md.SPRING else tr("restraint: %s") % tr(RESTRAINT_NAMES.get(c.kind, c.kind))
        return f"{k + 1}. {what}"

    def _cell(self, kind: str, k: int, s: int) -> QTableWidgetItem:
        if kind == "load":
            f = self.model.loads[k].factors
            return QTableWidgetItem(units.number(f[s] if s < len(f) else 1.0, "g"))
        c = self.model.conditions[k]
        if c.kind == md.DISPLACEMENT:
            f = c.factors[s] if s < len(c.factors) else 1.0
            return QTableWidgetItem("" if f is None else units.number(f, "g"))
        active = c.active[s] if s < len(c.active) else True
        item = QTableWidgetItem(tr("yes") if active else tr("no"))
        item.setFlags((item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                      & ~Qt.ItemFlag.ItemIsEditable)
        item.setCheckState(Qt.CheckState.Checked if active else Qt.CheckState.Unchecked)
        return item

    def _checks(self, r: int) -> bool:
        kind, k = self.rows[r]
        return kind == "condition" and self.model.conditions[k].kind != md.DISPLACEMENT

    def _ticked(self, item: QTableWidgetItem) -> None:
        """The word of a restraint goes with its tick."""
        if self._checks(item.row()):
            text = tr("yes") if item.checkState() == Qt.CheckState.Checked else tr("no")
            if item.text() != text:
                item.setText(text)

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 (Qt API)
        if obj is self.table and is_paste(event):
            self.paste(QApplication.clipboard().text())
            return True
        return super().eventFilter(obj, event)

    def paste(self, text: str) -> None:
        """``paste_block``; in a restraint, 0 or no is not active and anything else
        is."""
        def write(item, cell):
            if self._checks(item.row()):
                off = cell.strip().lower() in ("", "0", "no", tr("no").lower())
                item.setCheckState(Qt.CheckState.Unchecked if off else Qt.CheckState.Checked)
            else:
                item.setText(cell.strip())
        self.error.setText(paste_block(self.table, text, write))

    def changes(self) -> list[tuple[str, dict]]:
        """The operations that make the table the model's, in order."""
        out = []
        for r, (kind, k) in enumerate(self.rows):
            for s, stage in enumerate(self.model.stages):
                item = self.table.item(r, s)
                was = self._cell(kind, k, s)
                if kind == "condition" and self.model.conditions[k].kind != md.DISPLACEMENT:
                    now = item.checkState() == Qt.CheckState.Checked
                    if now != (was.checkState() == Qt.CheckState.Checked):
                        out.append(("condition_stage", {"condition": k, "stage": stage.id,
                                                        "active": now, "this_stage_only": True}))
                    continue
                text = item.text().strip()
                if text == was.text():
                    continue
                if kind == "condition" and text == "":
                    value = None
                else:
                    try:
                        value = read_number(text)
                    except TableError:
                        raise TableError(tr("Row %d, %s: write a number.") % (
                            r + 1, stage.name or tr("Stage %s") % stage.id)) from None
                if kind == "load":
                    out.append(("load_stage", {"load": k, "stage": stage.id, "factor": value,
                                               "this_stage_only": True}))
                else:
                    out.append(("condition_stage", {"condition": k, "stage": stage.id,
                                                    "factor": value, "this_stage_only": True}))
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
