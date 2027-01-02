# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The tables and charts of the supports in the interpretation (spec 016, D12;
RF-6, RF-7): Liners > Liner Table and Charts..., Bolts > Bolt Table and
Charts..., Joints > Joint Table and Charts..., Liners > Geosynthetics and
Pile Tips..., and View > Support Diagram.

* ``SupportsDialog``: from the operation ``support_table`` of the stage
  shown, the rows of a kind of support, those with no value in the stage
  with their reason (not installed, excavated), never a number in their
  place; a support, or all of them; a chart of a quantity against the
  distance along the support, x, y or another quantity (N against M of a
  liner), one series per support; the evolution of a point stage by stage
  (``support_evolution``); and the table exported as CSV (``support_table``
  with a path), the same numbers. The conventions, said as the table and
  the charts give them.
* ``diagram_paths``: the diagram of a quantity drawn on the model along the
  liners, the joints or the links of the stage, offset normal to each by its
  value, the largest a twentieth of the model.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from typing import Callable

from PySide6.QtCore import QSize
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox,
                               QHBoxLayout, QHeaderView, QLabel, QPushButton,
                               QTableWidget, QTableWidgetItem, QVBoxLayout)

from ogr_ui.i18n import tr

from .. import files, units
from ..dialogs.frame import fit

#: the numbers each kind charts: (column, its name)
QUANTITIES = {
    "liners": (("N_start", "Axial force N (compression positive)"),
               ("V_start", "Shear force V"), ("M_start", "Bending moment M")),
    "bolts": (("N", "Axial force N per bolt (tension positive)"),),
    "joints": (("sigma_n", "Normal stress sigma_n (compression positive)"),
               ("tau", "Shear stress tau"), ("d_n", "Normal jump d_n (opening positive)"),
               ("d_s", "Shear jump d_s"), ("pressure", "Pressure of the water inside")),
    "links": (("N", "Axial force N (tension positive)"), ("strain", "Strain")),
}
#: the magnitude (``units.measure``) of the columns of the tables (spec 040, D4)
MEASURES = {**{key: "length" for key in ("x0", "y0", "x1", "y1", "x", "y", "s", "s_start",
                                         "s_end", "d_n", "d_s", "plastic_slip")},
            **{key: "force_rate" for key in ("N_start", "V_start", "N_end", "V_end", "N")},
            "M_start": "moment_rate", "M_end": "moment_rate",
            "sigma_n": "pressure", "tau": "pressure", "pressure": "pressure"}


def column_measure(kind: str, key: str) -> str:
    """The magnitude of a column: the N of a bolt is per bolt."""
    return "force" if (kind, key) == ("bolts", "N") else MEASURES.get(key, "")


TITLES = {"liners": "Liner Table and Charts", "bolts": "Bolt Table and Charts",
          "joints": "Joint Table and Charts", "links": "Geosynthetics, Pile Tips and Springs"}
#: the reasons a row has no value, as the table says them
REASONS = {"not installed": "not installed", "excavated": "excavated"}


def owner_names(kind: str, model) -> Callable[[int], str]:
    """The name of an owner of a kind of support, from the model."""
    def name(k: int) -> str:
        if model is None:
            return str(k)
        try:
            if kind in ("liners", "links"):
                from ...model.liners import owner_name
                return owner_name(model, k)
            if kind == "joints":
                from ...model.joints import owner_name
                return owner_name(model, k)
            return tr("Bolt %d") % k
        except (IndexError, KeyError):
            return str(k)
    return name


def _distance(kind: str, row: dict):
    if kind == "joints":
        return row.get("s")
    if row.get("s_start") is None:
        return None
    return 0.5 * (row["s_start"] + row["s_end"])


def _place(row: dict, axis: str):
    if axis == "x":
        return row.get("x", None) if "x" in row else (
            None if row.get("x0") is None else 0.5 * (row["x0"] + row["x1"]))
    return row.get("y", None) if "y" in row else (
        None if row.get("y0") is None else 0.5 * (row["y0"] + row["y1"]))


class SupportsDialog(QDialog):
    """``got`` is the answer of ``support_table``; ``call(op, **kwargs)``
    asks an operation (the evolution, the export) of the window's results."""

    def __init__(self, got: dict, model, call: Callable, parent=None):
        super().__init__(parent)
        self.kind, self.got, self.model, self._call = got["kind"], got, model, call
        self.setWindowTitle(tr(TITLES[self.kind]))
        self.name = owner_names(self.kind, model)
        lay = QVBoxLayout(self)
        note = QLabel(tr("Stage %s. %s. A row with no value says why: not installed, "
                         "excavated. The file exported keeps %s.")
                      % (got.get("stage", ""), tr(got.get("convention", "")),
                         tr(got.get("units", ""))))
        note.setWordWrap(True)
        lay.addWidget(note)
        row = QHBoxLayout()
        self.owner = QComboBox()
        self.owner.addItem(tr("All"), None)
        for k in sorted({r["owner"] for r in got["rows"]}):
            self.owner.addItem(self.name(k), k)
        row.addWidget(self.owner, 1)
        self.quantity = QComboBox()
        for key, text in QUANTITIES[self.kind]:
            self.quantity.addItem(self._titled(text, key), key)
        row.addWidget(self.quantity, 1)
        self.axis = QComboBox()
        self.axis.addItem(self._titled("against the distance", "s"), "s")
        if self.kind != "bolts":
            self.axis.addItem(self._titled("against x", "x"), "x")
            self.axis.addItem(self._titled("against y", "y"), "y")
        for key, text in QUANTITIES[self.kind]:
            self.axis.addItem(tr("against %s") % self._titled(text, key), key)
        row.addWidget(self.axis, 1)
        lay.addLayout(row)
        buttons_row = QHBoxLayout()
        self.chart_button = QPushButton(tr("Chart..."))
        self.chart_button.clicked.connect(self.chart)
        self.at = QDoubleSpinBox()
        self.at.setRange(0.0, 1e9)
        self.at.setDecimals(3)
        self.at.setSuffix(" " + units.length_label(model))
        self.at.setToolTip(tr("The distance along the support of the point to follow"))
        self.evolution_button = QPushButton(tr("Through the Stages..."))
        self.evolution_button.clicked.connect(self.evolution)
        self.export_button = QPushButton(tr("Export..."))
        self.export_button.clicked.connect(lambda _c=False: self.export())
        for w in (self.chart_button, QLabel(tr("At s =")), self.at, self.evolution_button,
                  self.export_button):
            buttons_row.addWidget(w)
        buttons_row.addStretch(1)
        lay.addLayout(buttons_row)
        self.table = QTableWidget(0, len(got["columns"]))
        self.table.setHorizontalHeaderLabels([self._titled(key, key) for key in got["columns"]])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        lay.addWidget(self.table, 1)
        self.message = QLabel("")
        self.message.setWordWrap(True)
        lay.addWidget(self.message)
        self.owner.currentIndexChanged.connect(self.fill)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(self.reject)
        lay.addWidget(close)
        self.fill()
        fit(self, QSize(860, 420))

    def _titled(self, text: str, key: str) -> str:
        return units.titled(self.model, text, column_measure(self.kind, key))

    def _factor(self, key: str) -> float:
        return units.measure(self.model, column_measure(self.kind, key))[0]

    def rows(self) -> list[dict]:
        k = self.owner.currentData()
        return [r for r in self.got["rows"] if k is None or r["owner"] == k]

    def fill(self, *_a) -> None:
        rows = self.rows()
        cols = self.got["columns"]
        self.table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            for c, key in enumerate(cols):
                v = r.get(key)
                if key == "owner":
                    text = self.name(v)
                elif key == "reason":
                    text = tr(REASONS.get(v, v)) if v else ""
                elif isinstance(v, bool):
                    text = tr("yes") if v else tr("no")
                elif isinstance(v, float):
                    text = units.number(v * self._factor(key), ".6g")
                else:
                    text = "" if v is None else str(v)
                self.table.setItem(i, c, QTableWidgetItem(text))

    def series(self) -> list:
        """[(name, xs, ys)] of what the chart shows: one per support, the
        rows with no value left out (no number in their place)."""
        key, axis = self.quantity.currentData(), self.axis.currentData()
        fx, fy = self._factor("s" if axis in ("s", "x", "y") else axis), self._factor(key)
        out = []
        owners = ([self.owner.currentData()] if self.owner.currentData() is not None
                  else sorted({r["owner"] for r in self.got["rows"]}))
        for k in owners:
            xs, ys = [], []
            for r in self.got["rows"]:
                if r["owner"] != k or r.get(key) is None:
                    continue
                x = (_distance(self.kind, r) if axis == "s" else
                     _place(r, axis) if axis in ("x", "y") else r.get(axis))
                if x is None:
                    continue
                xs.append(x * fx)
                ys.append(r[key] * fy)
            if xs:
                out.append((self.name(k), xs, ys))
        return out

    def chart(self):
        from ..charts import show_chart as show_xy_chart
        series = self.series()
        if not series:
            self.message.setText(tr("Nothing to chart in this stage."))
            return None
        return show_xy_chart(self, tr(TITLES[self.kind]), series, self.axis.currentText(),
                             self.quantity.currentText(), marker="o")

    def evolution(self):
        """The quantity at the point nearest to s of the support chosen, stage
        by stage."""
        from ..charts import show_chart as show_xy_chart
        k = self.owner.currentData()
        if k is None:
            self.message.setText(tr("Choose one support to follow a point of it."))
            return None
        got, why = self._call("support_evolution", kind=self.kind, owner=k, s=self.at.value() / units.length_factor(self.model),
                              quantity=self.quantity.currentData())
        if why:
            self.message.setText(why)
            return None
        xs = [i for i, r in enumerate(got["stages"]) if r["value"] is not None]
        f = self._factor(self.quantity.currentData())
        ys = [r["value"] * f for r in got["stages"] if r["value"] is not None]
        if not xs:
            self.message.setText(tr("The point has no value in any stage."))
            return None
        return show_xy_chart(self, tr("Through the Stages"), [(self.name(k), xs, ys)],
                             tr("Stage (from 0)"), self.quantity.currentText(), marker="o")

    def export(self, path: str | None = None) -> bool:
        if path is None:
            path = files.ask_save(self, tr("Export"), tr("CSV (*.csv)"))
            if not path:
                return False
        _got, why = self._call("support_table", kind=self.kind, stage=self.got["stage"],
                               owner=self.owner.currentData(), path=path, overwrite=True)
        self.message.setText(why or tr("Exported."))
        return why is None


#: what a diagram draws, by kind: the value of a row and where it is
DIAGRAM_KINDS = (("liners", "N_start", "N_end"), ("joints", "sigma_n", None),
                 ("links", "N", None))


def diagram_paths(tables: dict, quantity: dict, span: float) -> list[list[tuple[float, float]]]:
    """The polylines of a diagram: per support, its values offset normal to
    it from its line, the largest ``span`` / 20. ``tables``: kind -> rows of
    ``support_table``; ``quantity``: kind -> (the column at the start of a
    row, the one at its end or None)."""
    values = [abs(r[c]) for kind, rows in tables.items() for r in rows
              for c in quantity[kind] if c and r.get(c) is not None]
    top = max(values, default=0.0)
    if top <= 0.0:
        return []
    scale = span / 20.0 / top
    out = []
    for kind, rows in tables.items():
        first, last = quantity[kind]
        by_owner: dict[int, list] = {}
        for r in rows:
            if r.get(first) is None:
                continue
            by_owner.setdefault(r["owner"], []).append(r)
        for _owner, own in by_owner.items():
            line = []
            if kind == "joints":
                pts = [(r["x"], r["y"], r[first]) for r in own]
                for i, (x, y, v) in enumerate(pts):
                    a = pts[max(i - 1, 0)]
                    b = pts[min(i + 1, len(pts) - 1)]
                    dx, dy = b[0] - a[0], b[1] - a[1]
                    n = math.hypot(dx, dy) or 1.0
                    line.append((x - dy / n * v * scale, y + dx / n * v * scale))
            else:
                for r in own:
                    dx, dy = r["x1"] - r["x0"], r["y1"] - r["y0"]
                    n = math.hypot(dx, dy) or 1.0
                    v0 = r[first]
                    v1 = r[last] if last and r.get(last) is not None else v0
                    line.append((r["x0"] - dy / n * v0 * scale, r["y0"] + dx / n * v0 * scale))
                    line.append((r["x1"] - dy / n * v1 * scale, r["y1"] + dx / n * v1 * scale))
            if len(line) > 1:
                out.append(line)
    return out
