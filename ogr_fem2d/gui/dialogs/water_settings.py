# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The water settings of the model and its grid of pressures (spec 010, T12;
D3, D8, D9, D10): Groundwater > Water Settings and Groundwater > Pore
Pressure Grid.

* **Water Settings**: the unit weight of the water (9.81 kN/m³ by default,
  the core's), the Hu of a material that gives none, and the automatic Hu
  for every material. ONE ``water_settings``, only what changed.
* **Pore Pressure Grid**: its points (x, y, value), typed in the table or
  pasted as text (the core's reader, ``parse_grid_csv_text``: commas,
  semicolons or tabs), what the values are (a total head, a pressure head
  or a pore pressure), and the interpolator of the core (the thin plate
  spline, which reproduces a plane exactly, or the inverse distance, D9).
  ONE ``water_grid_set``, or ``water_grid_delete``. Suction is cut to 0
  (D10), said in the dialog.

A refusal is said in the dialog, which stays open.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QSize
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
                               QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QTableWidget,
                               QTableWidgetItem, QVBoxLayout)

from ogr_core.hydraulic.water_pressure_grid import parse_grid_csv_text
from ogr_core.units import Quantity as Q
from ogr_ui.dialog_size import open_at_content_size
from ogr_ui.i18n import tr

from ...model import model as md
from .. import units
from .fields import Number

KINDS = (("total_head", "Total head", "length"), ("pressure_head", "Pressure head", "length"),
         ("pore_pressure", "Pore pressure", "pressure"))
INTERPOLATIONS = (("tps", "Thin plate spline (reproduces a plane)"),
                  ("idw", "Inverse distance"))


def _note(text: str) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    return label


def _buttons(dialog, accept) -> QDialogButtonBox:
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                               | QDialogButtonBox.StandardButton.Cancel)
    buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("Apply"))
    buttons.accepted.connect(accept)
    buttons.rejected.connect(dialog.reject)
    return buttons


class WaterSettingsDialog(QDialog):
    """``apply(kwargs)`` does ``water_settings``; the refusal's text, or
    None."""

    def __init__(self, m: md.Model, apply: Callable[[dict], Optional[str]], parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Water Settings"))
        self.model, self._apply = m, apply
        lay = QVBoxLayout(self)
        form = QFormLayout()
        w = m.water
        self.gamma_w = Number(m, w.gamma_w, Q.UNIT_WEIGHT, lo=0.001)
        form.addRow(tr("Unit weight of the water"), self.gamma_w.box)
        self.default_hu = Number(m, w.default_hu, Q.DIMENSIONLESS, decimals=3, lo=0.0, hi=1.0)
        form.addRow(tr("Hu of a material that gives none"), self.default_hu.box)
        self.auto_hu = QCheckBox(tr("Automatic Hu for every material"))
        self.auto_hu.setChecked(w.auto_hu)
        form.addRow(self.auto_hu)
        lay.addLayout(form)
        d = md.WaterSettings()
        lay.addWidget(_note(tr("Defaults: γw %s %s, Hu %g. Suction is cut to 0: the pore "
                               "pressure is never negative here.")
                            % (units.number(units.to_user_value(m, d.gamma_w, Q.UNIT_WEIGHT)),
                               units.label(m, Q.UNIT_WEIGHT), d.default_hu)))
        self.error = QLabel("")
        self.error.setWordWrap(True)
        lay.addWidget(self.error)
        lay.addWidget(_buttons(self, self._accept))
        open_at_content_size(self, QSize(420, 220))

    def changes(self) -> dict:
        w = self.model.water
        out = {"gamma_w": self.gamma_w.value(), "default_hu": self.default_hu.value(),
               "auto_hu": self.auto_hu.isChecked()}
        return {k: v for k, v in out.items() if v != getattr(w, k)}

    def _accept(self) -> None:
        changes = self.changes()
        refused = self._apply(changes) if changes else None
        if refused:
            self.error.setText(refused)
            return
        self.accept()


class WaterGridDialog(QDialog):
    """``apply(op, kwargs)`` does ``water_grid_set`` or
    ``water_grid_delete``; the refusal's text, or None."""

    def __init__(self, m: md.Model, apply: Callable[[str, dict], Optional[str]], parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Pore Pressure Grid"))
        self.model, self._apply = m, apply
        g = m.water.grid
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr("A grid governs every material that does not switch it off "
                               "(Hydraulic Properties) but those of Ru and of a constant u; a "
                               "water table cuts it to 0 above itself; suction is cut to 0.")))
        form = QFormLayout()
        self.kind = QComboBox()
        for key, text, measure in KINDS:
            self.kind.addItem(units.titled(m, text, measure), key)
        form.addRow(tr("The values are"), self.kind)
        self.interpolation = QComboBox()
        for key, text in INTERPOLATIONS:
            self.interpolation.addItem(tr(text), key)
        form.addRow(tr("Interpolation"), self.interpolation)
        lay.addLayout(form)
        self.table = QTableWidget(0, 3)
        metre = units.label(m, Q.LENGTH)
        self.table.setHorizontalHeaderLabels([tr("X (%s)") % metre, tr("Y (%s)") % metre,
                                              tr("Value")])
        lay.addWidget(self.table, 1)
        row = QHBoxLayout()
        self.add_row = QPushButton(tr("Add Row"))
        self.remove_row = QPushButton(tr("Remove Row"))
        row.addWidget(self.add_row)
        row.addWidget(self.remove_row)
        lay.addLayout(row)
        self.paste = QPlainTextEdit()
        self.paste.setPlaceholderText(tr("Or paste the points here: x, y, value per line"))
        self.paste.setMaximumHeight(80)
        lay.addWidget(self.paste)
        self.read_paste = QPushButton(tr("Read the Pasted Points"))
        lay.addWidget(self.read_paste)
        self.error = QLabel("")
        self.error.setWordWrap(True)
        lay.addWidget(self.error)
        buttons = _buttons(self, self._accept)
        self.delete_button = QPushButton(tr("Delete Grid"))
        self.delete_button.setEnabled(g is not None)
        buttons.addButton(self.delete_button, QDialogButtonBox.ButtonRole.DestructiveRole)
        lay.addWidget(buttons)
        self.add_row.clicked.connect(lambda: self.table.insertRow(self.table.rowCount()))
        self.remove_row.clicked.connect(
            lambda: self.table.removeRow(max(self.table.currentRow(), self.table.rowCount() - 1)))
        self.read_paste.clicked.connect(self._read_paste)
        self.shown_points, self.kept_points, self.shown_kind = [], [], None
        self.delete_button.clicked.connect(self._delete)
        if g is not None:
            self.kind.setCurrentIndex(max(self.kind.findData(g.kind), 0))
            self.interpolation.setCurrentIndex(max(self.interpolation.findData(g.interpolation), 0))
            self.set_points(g.points)
        open_at_content_size(self, QSize(460, 520))

    def _factors(self, kind: Optional[str] = None) -> tuple[float, float, float]:
        """Units shown in one kept, of x, y and the value of ``kind`` (the one
        chosen)."""
        length = units.measure(self.model, "length")[0]
        kind = kind or self.kind.currentData()
        return length, length, next(units.measure(self.model, measure)[0]
                                    for key, _text, measure in KINDS if key == kind)

    def set_points(self, points, user: bool = False) -> None:
        """The points in the table: kept ones, or ``user``, already in the units
        of the model (those pasted)."""
        self.table.setRowCount(0)
        factors = self._factors()
        #: what the grid of the model shows, and its values: a table whose texts are the same
        #: gives them back as they were
        self.shown_points, self.kept_points = [], [list(p) for p in points]
        for p in points:
            k = self.table.rowCount()
            self.table.insertRow(k)
            texts = [units.shown(float(v) if user else float(v) * f)
                     for v, f in zip(p, factors)]
            self.shown_points.append(texts)
            for j, text in enumerate(texts):
                self.table.setItem(k, j, QTableWidgetItem(text))
        self.shown_kind = None if user else self.kind.currentData()

    def points(self) -> list:
        """The rows of the table in the units the model keeps; ValueError
        naming a row that is not three numbers."""
        out, shown = [], []
        factors = self._factors()
        for k in range(self.table.rowCount()):
            cells = [self.table.item(k, j) for j in range(3)]
            texts = [c.text().strip() if c is not None else "" for c in cells]
            if not any(texts):
                continue
            try:
                out.append([float(t) / f for t, f in zip(texts, factors)])
                shown.append(texts)
            except ValueError:
                raise ValueError(tr("Row %d is not three numbers.") % (k + 1)) from None
        if shown == self.shown_points and self.kind.currentData() == self.shown_kind:
            return self.kept_points
        return out

    def _read_paste(self) -> None:
        try:
            rows = parse_grid_csv_text(self.paste.toPlainText())
        except ValueError as err:
            self.error.setText(str(err))
            return
        self.set_points(rows, user=True)
        self.error.setText(tr("%d points read.") % len(rows))

    def changes(self) -> dict:
        """The arguments of ``water_grid_set``: what changed."""
        g = self.model.water.grid
        pts = self.points()
        out = {"points_xyv": pts, "kind": self.kind.currentData(),
               "interpolation": self.interpolation.currentData()}
        if g is None:
            return out
        if [list(p) for p in g.points] == pts:
            out.pop("points_xyv")
        if g.kind == out["kind"]:
            out.pop("kind")
        if g.interpolation == out["interpolation"]:
            out.pop("interpolation")
        return out

    def _delete(self) -> None:
        refused = self._apply("water_grid_delete", {})
        if refused:
            self.error.setText(refused)
            return
        self.accept()

    def _accept(self) -> None:
        try:
            changes = self.changes()
        except ValueError as err:
            self.error.setText(str(err))
            return
        refused = self._apply("water_grid_set", changes) if changes else None
        if refused:
            self.error.setText(refused)
            return
        self.accept()
