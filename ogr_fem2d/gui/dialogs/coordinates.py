# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The table of coordinates (spec 006, T22; D10): the vertices of a boundary
typed as rows of X and Y, which the reference program's prompt opened with
``t`` and which its users found more reliable than typing fast (P05).

A cell takes a number with a point as its decimal mark, never a comma (D12,
modified by the owner on 2026-11-28); an empty row is skipped; a cell that
is not a number is said, naming its row, and no point is taken.

The table goes to a CSV and comes from one (spec 040, D27), in the unit shown,
which its header says: a file in another unit is refused.

Author: Samuel Sáez López
"""
from __future__ import annotations

import csv
import re

from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QHBoxLayout, QHeaderView, QLabel,
                               QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout)

from ogr_ui.i18n import tr

_NUMBER = re.compile(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?")


class TableError(ValueError):
    pass


def read_number(text: str) -> float:
    """A number with a point as its decimal mark (D12); TableError if it is
    not one, a comma included."""
    text = (text or "").strip()
    if not _NUMBER.fullmatch(text):
        raise TableError(text)
    return float(text)


def read_rows(rows) -> list[tuple[float, float]]:
    """The points of ``[(x text, y text)]`` (see the module's notes)."""
    out = []
    for k, (x, y) in enumerate(rows):
        x, y = (x or "").strip(), (y or "").strip()
        if not x and not y:
            continue
        if not (_NUMBER.fullmatch(x) and _NUMBER.fullmatch(y)):
            raise TableError(tr("Row %d: X and Y must be numbers.") % (k + 1))
        out.append((float(x), float(y)))
    return out


def number_text(v: float) -> str:
    """A coordinate as a table shows it: every digit it has, but for the
    last of its double, which is rounding (0.30000000000000004: 0.3)."""
    return f"{v:.15g}"


def write_csv(path, rows, length: str) -> None:
    """The texts of ``rows`` ((x, y) each) as a CSV, a header with the unit
    first (spec 040, D27)."""
    with open(path, "w", encoding="utf-8", newline="") as f:
        out = csv.writer(f)
        out.writerow([f"x ({length})", f"y ({length})"])
        out.writerows(rows)


def read_csv(path, length: str) -> list[tuple[str, str]]:
    """The (x, y) texts of a CSV: columns parted by a comma, a semicolon or
    a tab, with a header or without; TableError when its header says another
    unit than ``length``, or a row is not of two numbers (said with its
    line)."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        text = f.read()
    first = next((line for line in text.splitlines() if line.strip()), "")
    mark = "\t" if "\t" in first else ";" if ";" in first else ","
    lines = [(k, [c.strip() for c in row]) for k, row in
             enumerate(csv.reader(text.splitlines(), delimiter=mark), 1)
             if any(c.strip() for c in row)]
    if lines and not any(_NUMBER.fullmatch(c) for c in lines[0][1]):
        for cell in lines.pop(0)[1]:
            unit = re.search(r"\(([^()]+)\)", cell)
            if unit and unit.group(1).strip() != length:
                raise TableError(tr("The file is in %s and the model is shown in %s.")
                                 % (unit.group(1).strip(), length))
    for k, row in lines:
        if len(row) != 2 or not all(_NUMBER.fullmatch(c) for c in row):
            raise TableError(tr("Line %d of the file: it must be two numbers, x and y, with a "
                                "decimal point.") % k)
    if not lines:
        raise TableError(tr("The file has no points."))
    return [(x, y) for _k, (x, y) in lines]


class CsvTable:
    """Importing and exporting the table of a dialog (spec 040, D27). The
    dialog gives ``table``, ``error``, ``length`` and ``ask_path(save)``;
    what the import replaced comes back with Undo, until the dialog is
    applied."""

    def csv_buttons(self) -> QHBoxLayout:
        row = QHBoxLayout()
        self.import_button = QPushButton(tr("Import CSV..."))
        self.export_button = QPushButton(tr("Export CSV..."))
        self.undo_button = QPushButton(tr("Undo Import"))
        self.undo_button.setEnabled(False)
        self.import_button.clicked.connect(lambda _c=False: self.import_csv())
        self.export_button.clicked.connect(lambda _c=False: self.export_csv())
        self.undo_button.clicked.connect(lambda _c=False: self.undo_import())
        for b in (self.import_button, self.export_button, self.undo_button):
            row.addWidget(b)
        row.addStretch(1)
        self._replaced = None
        return row

    def _path(self, save: bool, path):
        return path if path is not None else (self.ask_path(save) if self.ask_path else None)

    def import_csv(self, path=None) -> bool:
        path = self._path(False, path)
        if not path:
            return False
        try:
            rows = read_csv(path, self.length)
        except (OSError, UnicodeDecodeError, csv.Error, TableError) as err:
            self.error.setText(str(err))
            return False
        self._replaced = self._cells()
        self._put(rows)
        self.undo_button.setEnabled(True)
        self.error.setText(tr("%d points read.") % len(rows))
        return True

    def undo_import(self) -> None:
        if self._replaced is not None:
            self.table.setRowCount(len(self._replaced))
            for k, row in enumerate(self._replaced):
                for j, item in enumerate(row):
                    self.table.setItem(k, j, item)
            self._replaced = None
            self.undo_button.setEnabled(False)
            self.error.setText("")

    def export_csv(self, path=None) -> bool:
        try:
            read_rows(self.rows())                      # only numbers are written
            rows = [(x.strip(), y.strip()) for x, y in self.rows() if x.strip() or y.strip()]
            if not rows:
                raise TableError(tr("The table has no points."))
            path = self._path(True, path)
            if not path:
                return False
            write_csv(path, rows, self.length)
        except (OSError, TableError) as err:
            self.error.setText(str(err))
            return False
        self.error.setText(tr("Written: %s") % path)
        return True

    def _cells(self) -> list:
        """The cells there are, with what they keep."""
        return [[self.table.takeItem(k, j) for j in range(2)]
                for k in range(self.table.rowCount())]

    def _put(self, rows) -> None:
        self.table.setRowCount(len(rows))
        for k, row in enumerate(rows):
            for j, text in enumerate(row):
                self.table.setItem(k, j, QTableWidgetItem(text))


class CoordinatesDialog(CsvTable, QDialog):
    def __init__(self, parent=None, rows: int = 8, length: str = "m", ask_path=None):
        super().__init__(parent)
        self.length, self.ask_path = length, ask_path
        self.setWindowTitle(tr("Enter Coordinates"))
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(tr("The vertices in order; an empty row is skipped.")))
        self.table = QTableWidget(rows, 2)
        self.table.setHorizontalHeaderLabels([tr("X (%s)") % length, tr("Y (%s)") % length])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        lay.addWidget(self.table)
        more = QPushButton(tr("Add Row"))
        more.clicked.connect(lambda: self.table.insertRow(self.table.rowCount()))
        lay.addWidget(more)
        lay.addLayout(self.csv_buttons())
        self.error = QLabel("")
        lay.addWidget(self.error)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("Add the vertices"))
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.result_points: list[tuple[float, float]] = []

    def set_rows(self, rows) -> None:
        self.table.setRowCount(max(len(rows), 1))
        for k, (x, y) in enumerate(rows):
            self.table.setItem(k, 0, QTableWidgetItem(str(x)))
            self.table.setItem(k, 1, QTableWidgetItem(str(y)))

    def rows(self):
        cell = lambda r, c: self.table.item(r, c).text() if self.table.item(r, c) else ""
        return [(cell(r, 0), cell(r, 1)) for r in range(self.table.rowCount())]

    def _accept(self) -> None:
        try:
            self.result_points = read_rows(self.rows())
        except TableError as err:
            self.error.setText(str(err))
            return
        self.accept()
