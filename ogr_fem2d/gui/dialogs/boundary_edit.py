# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The dialogs of editing the boundaries selected (spec 037, D9, D10), adapted
from OGR Slip2D's (``ogr_gui/dialogs/boundary_dialogs.py``: Scale, Rotate,
Convert, Edit Coordinates, Selection Filter), which is read and not touched;
here on this program's model, through its operations.

Every length is in the units shown (``units``), as the X, Y field and the
table of coordinates; the window turns it into metres. Every value is read
with a point as its decimal mark (006, D12).

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
                               QFormLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
                               QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout)
from ogr_ui.i18n import tr

from .coordinates import CsvTable, TableError, number_text, read_number, read_rows

#: the kinds a boundary can be turned into, and their names (a joint is not
#: drawn as a boundary of the model: it has its own properties)
KIND_TEXT = {"external": "External", "material": "Material Boundary",
             "excavation": "Excavation", "stage": "Stage Boundary",
             "tension_crack": "Tension Crack"}
#: what the selection filter lets be picked, and its names
FILTER_TEXT = {**KIND_TEXT, "joint": "Joint"}


def _fmt(v: float) -> str:
    return f"{v:.6g}"


class ValuesDialog(QDialog):
    """A dialog of numbers: its fields, read on OK; the reason said if one
    is not a number, and the dialog stays."""

    def __init__(self, title: str, note: str, fields, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        lay = QVBoxLayout(self)
        if note:
            label = QLabel(note)
            label.setWordWrap(True)
            lay.addWidget(label)
        form = QFormLayout()
        self.edits: dict[str, QLineEdit] = {}
        for key, text, value in fields:
            edit = QLineEdit("" if value is None else _fmt(value))
            self.edits[key] = edit
            form.addRow(text, edit)
        lay.addLayout(form)
        self.extra = QVBoxLayout()
        lay.addLayout(self.extra)
        self.error = QLabel("")
        lay.addWidget(self.error)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.values: dict[str, float] = {}

    def read(self) -> Optional[dict]:
        out = {}
        for key, edit in self.edits.items():
            try:
                out[key] = read_number(edit.text())
            except TableError:
                self.error.setText(tr("Not a number: %s") % (edit.text() or "''"))
                return None
        return out

    def _accept(self) -> None:
        got = self.read()
        if got is None:
            return
        problem = self.check(got)
        if problem:
            self.error.setText(problem)
            return
        self.values = got
        self.accept()

    def check(self, values: dict) -> str:
        return ""


class OffsetDialog(ValuesDialog):
    """Move or copy: by how much (dx, dy)."""

    def __init__(self, copy: bool, length: str = "m", parent=None):
        super().__init__(tr("Copy Boundary") if copy else tr("Move Boundary"),
                         tr("The boundaries selected are moved by (dx, dy)") if not copy else
                         tr("A copy of each boundary selected, moved by (dx, dy)"),
                         (("dx", tr("dx (%s)") % length, 0.0),
                          ("dy", tr("dy (%s)") % length, 0.0)), parent)


class RotateDialog(ValuesDialog):
    """Rotate: the angle (degrees, counter-clockwise) and the pivot."""

    def __init__(self, pivot, length: str = "m", parent=None):
        super().__init__(tr("Rotate Boundary"),
                         tr("The angle is counter-clockwise; the pivot, by default the centre of "
                            "the boundaries selected."),
                         (("angle", tr("Angle (°)"), 90.0),
                          ("px", tr("Pivot X (%s)") % length, pivot[0]),
                          ("py", tr("Pivot Y (%s)") % length, pivot[1])), parent)


class ScaleDialog(ValuesDialog):
    """Scale: the factors along x and y (the same with Uniform) and the pivot."""

    def __init__(self, pivot, length: str = "m", parent=None):
        super().__init__(tr("Scale Boundary"),
                         tr("A boundary with arcs can only be scaled by the same factor along x "
                            "and y."),
                         (("sx", tr("Factor along x"), 2.0), ("sy", tr("Factor along y"), 2.0),
                          ("px", tr("Pivot X (%s)") % length, pivot[0]),
                          ("py", tr("Pivot Y (%s)") % length, pivot[1])), parent)
        self.uniform = QCheckBox(tr("Uniform (the factor along x for both)"))
        self.uniform.setChecked(True)
        self.uniform.toggled.connect(lambda on: self.edits["sy"].setEnabled(not on))
        self.edits["sy"].setEnabled(False)
        self.extra.addWidget(self.uniform)

    def check(self, values: dict) -> str:
        if self.uniform.isChecked():
            values["sy"] = values["sx"]
        if values["sx"] <= 0 or values["sy"] <= 0:
            return tr("The factors must be positive.")
        return ""


class ExternalAroundDialog(ValuesDialog):
    """The external boundary around what is drawn: its four margins, empty
    (spec 042, D12)."""

    def __init__(self, length: str = "m", parent=None):
        super().__init__(tr("Add External Around"),
                         tr("A rectangle around every boundary drawn, at these margins. They "
                            "have no default: how far the external boundary is changes the "
                            "result, and the program has no source for a rule."),
                         (("left", tr("Left margin (%s)") % length, None),
                          ("right", tr("Right margin (%s)") % length, None),
                          ("bottom", tr("Bottom margin (%s)") % length, None),
                          ("top", tr("Top margin (%s)") % length, None)), parent)

    def check(self, values: dict) -> str:
        return tr("A margin cannot be negative.") if min(values.values()) < 0.0 else ""


class DivisionsDialog(ValuesDialog):
    """The divisions of a segment and their growth (spec 003, D10; spec
    042, D11)."""

    def __init__(self, parent=None):
        super().__init__(tr("Segment Divisions"),
                         tr("They go on each segment clicked next. The growth is how many times "
                            "each division is longer than the one before, in the direction the "
                            "boundary was drawn: 1, all equal; less than 1, shorter and shorter."),
                         (("divisions", tr("Divisions (0: the mesher decides)"), 8),
                          ("growth", tr("Growth"), 1.0)), parent)

    def check(self, values: dict) -> str:
        n = values["divisions"]
        if n != int(n) or n < 0:
            return tr("The divisions are a whole number, 0 or more.")
        if values["growth"] <= 0:
            return tr("The growth must be positive.")
        if values["growth"] != 1.0 and n < 2:
            return tr("A growth needs two divisions or more.")
        return ""


class ConvertDialog(QDialog):
    """Convert: the kind the boundaries selected become."""

    def __init__(self, current: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Convert Boundary"))
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.kind = QComboBox()
        for key, text in KIND_TEXT.items():
            self.kind.addItem(tr(text), key)
        k = self.kind.findData(current)
        self.kind.setCurrentIndex(max(k, 0))
        form.addRow(tr("Into"), self.kind)
        lay.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def new_kind(self) -> str:
        return self.kind.currentData()


class EditCoordinatesDialog(CsvTable, QDialog):
    """The vertices of one boundary, as a table to edit: add, delete, move
    rows, paste a table copied from a spreadsheet (X and Y separated by a
    tab, a semicolon or spaces)."""

    def __init__(self, vertices, length: str = "m", parent=None, ask_path=None):
        super().__init__(parent)
        self.length, self.ask_path = length, ask_path
        self.setWindowTitle(tr("Edit Coordinates"))
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(tr("The vertices in order; an empty row is skipped.")))
        self.table = QTableWidget(len(vertices), 2)
        self.table.setHorizontalHeaderLabels([tr("X (%s)") % length, tr("Y (%s)") % length])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        for k, vertex in enumerate(vertices):
            for j, v in enumerate(vertex):
                item = QTableWidgetItem(number_text(v))
                item.setData(Qt.ItemDataRole.UserRole, (number_text(v), v))
                self.table.setItem(k, j, item)
        lay.addWidget(self.table)
        row = QHBoxLayout()
        for text, slot in ((tr("Add Row"), self.add_row), (tr("Delete Row"), self.delete_row),
                           (tr("Paste"), self.paste)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        lay.addLayout(row)
        lay.addLayout(self.csv_buttons())
        self.error = QLabel("")
        lay.addWidget(self.error)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.result_points: list[tuple[float, float]] = []

    def add_row(self) -> None:
        self.table.insertRow(max(self.table.currentRow() + 1, self.table.rowCount()
                                 if self.table.currentRow() < 0 else self.table.currentRow() + 1))

    def delete_row(self) -> None:
        if self.table.rowCount() > 0:
            self.table.removeRow(max(self.table.currentRow(), 0))

    def paste(self, text: Optional[str] = None) -> int:
        """Rows from ``text`` (the clipboard's by default), over the table:
        how many were read."""
        import re
        text = QApplication.clipboard().text() if not isinstance(text, str) else text
        rows = [re.split(r"[\t;]+|\s+", line.strip()) for line in text.splitlines()
                if line.strip()]
        rows = [r[:2] for r in rows if len(r) >= 2]
        self.table.setRowCount(len(rows))
        for k, (x, y) in enumerate(rows):
            self.table.setItem(k, 0, QTableWidgetItem(x))
            self.table.setItem(k, 1, QTableWidgetItem(y))
        return len(rows)

    def rows(self):
        cell = lambda r, c: self.table.item(r, c).text() if self.table.item(r, c) else ""
        return [(cell(r, 0), cell(r, 1)) for r in range(self.table.rowCount())]

    def _accept(self) -> None:
        try:
            points = read_rows(self.rows())
        except TableError as err:
            self.error.setText(str(err))
            return
        if len(points) < 2:
            self.error.setText(tr("A boundary needs two vertices or more."))
            return
        self.result_points = self._kept(points)
        self.accept()


    def _kept(self, points) -> list:
        """``points``, with the very number of each cell nobody changed: its
        text is rounded, and the vertex must not move for it."""
        rows = [r for r in range(self.table.rowCount())
                if any(t.strip() for t in self.rows()[r])]
        out = []
        for r, point in zip(rows, points):
            new = list(point)
            for j in range(2):
                kept = self.table.item(r, j).data(Qt.ItemDataRole.UserRole)
                if kept is not None and self.table.item(r, j).text() == kept[0]:
                    new[j] = kept[1]
            out.append(tuple(new))
        return out


class SelectionFilterDialog(QDialog):
    """What a click or a window of selection can pick (spec 037, D9)."""

    def __init__(self, allowed: set, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Selection Filter"))
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(tr("The boundaries a click or a window of selection picks:")))
        self.boxes: dict[str, QCheckBox] = {}
        for key, text in FILTER_TEXT.items():
            box = QCheckBox(tr(text))
            box.setChecked(key in allowed)
            self.boxes[key] = box
            lay.addWidget(box)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def allowed(self) -> set:
        return {k for k, b in self.boxes.items() if b.isChecked()}
