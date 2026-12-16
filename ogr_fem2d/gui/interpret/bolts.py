# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The forces of the bolts in the interpretation (spec 014, D13; brought
forward from spec 016, as the liners' were): Bolts > Bolt Forces....

From the operation ``bolt_forces`` of the stage shown: a table per bolt, a
row per bar from its head (its distance from the head at each end, N, the
axial stress N / A, whether it is at its limit, broken, or a constant
force), and the chart of the axial force, or of the force per length of
its interface, against the distance from the head (``ogr_ui.xy_chart``, a
window that does not block), each bar from its start to its end; with its
capacity and its residual drawn, as the program of reference offers. PER
BOLT, TENSION POSITIVE (D3, D6): the dialog says it, as the chart's axis
does.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from PySide6.QtCore import QSize
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QHBoxLayout,
                               QHeaderView, QLabel, QPushButton, QTableWidget, QTableWidgetItem,
                               QVBoxLayout)

from ogr_core.units import Quantity as Q
from ogr_ui.dialog_size import open_at_content_size
from ogr_ui.i18n import tr

from .. import units

#: what a chart shows: (key, its name)
QUANTITIES = (("N", "Axial force N (tension positive)"),
              ("tau", "Force per length of the interface (along the bolt)"))


class BoltForcesDialog(QDialog):
    """``got`` is the answer of ``bolt_forces``; ``model`` the model."""

    def __init__(self, got: dict, model, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Bolt Forces"))
        self.got, self.model = got, model
        lay = QVBoxLayout(self)
        note = QLabel(tr(
            "Stage %s. Per bolt (the engine's per metre times the spacing), tension positive; "
            "the distance from the head. The force of the interface acts along the bolt from "
            "its head to its tail: a pull-out gives it negative at the head.")
            % got.get("stage", ""))
        note.setWordWrap(True)
        lay.addWidget(note)
        if got.get("state", "valid") != "valid":
            state = QLabel(tr("State of the results: %s") % tr(got["state"]))
            state.setStyleSheet("color: #b00020; font-weight: bold")
            lay.addWidget(state)
        row = QHBoxLayout()
        self.bolt = QComboBox()
        for b in got["bolts"]:
            k = b["bolt"]
            mb = model.bolts[k] if model is not None and k < len(model.bolts) else None
            self.bolt.addItem(mb.name if mb is not None and mb.name else tr("Bolt %d") % k, k)
        row.addWidget(QLabel(tr("Bolt")))
        row.addWidget(self.bolt, 1)
        self.quantity = QComboBox()
        for key, text in QUANTITIES:
            self.quantity.addItem(tr(text), key)
        row.addWidget(self.quantity, 1)
        self.capacities = QCheckBox(tr("Show the capacities"))
        self.capacities.setChecked(True)
        row.addWidget(self.capacities)
        self.chart_button = QPushButton(tr("Chart..."))
        self.chart_button.clicked.connect(self.chart)
        row.addWidget(self.chart_button)
        lay.addLayout(row)
        self.table = QTableWidget(0, 7)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        lay.addWidget(self.table, 1)
        self.bolt.currentIndexChanged.connect(self.fill)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.fill()
        open_at_content_size(self, QSize(640, 380))

    def current(self) -> dict:
        k = self.bolt.currentData()
        return next(b for b in self.got["bolts"] if b["bolt"] == k)

    def _property(self):
        m, k = self.model, self.bolt.currentData()
        if m is None or k is None or k >= len(m.bolts):
            return None
        return m.bolt_property(m.bolts[k].property)

    def fill(self, *_a) -> None:
        m = self.model
        length, force = units.label(m, Q.LENGTH), units.label(m, Q.FORCE)
        stress = units.label(m, Q.PRESSURE)
        self.table.setHorizontalHeaderLabels([
            tr("From (%s)") % length, tr("To (%s)") % length, tr("N (%s)") % force,
            tr("N / A (%s)") % stress, tr("At its limit"), tr("Broken"), tr("Constant force")])
        bars = self.current()["bars"]
        p = self._property()
        area = None if p is None else p.section_area
        self.table.setRowCount(len(bars))
        for i, r in enumerate(bars):
            values = [units.to_user_value(m, r["s_start"], Q.LENGTH),
                      units.to_user_value(m, r["s_end"], Q.LENGTH),
                      units.to_user_value(m, r["N"], Q.FORCE)]
            for c, v in enumerate(values):
                self.table.setItem(i, c, QTableWidgetItem(units.number(v, ".6g")))
            self.table.setItem(i, 3, QTableWidgetItem(
                "" if not area else units.number(units.to_user_value(m, r["N"] / area,
                                                                     Q.PRESSURE), ".6g")))
            for c, key in ((4, "at_limit"), (5, "marked"), (6, "constant_force")):
                self.table.setItem(i, c, QTableWidgetItem(tr("yes") if r[key] else tr("no")))

    def series(self, key: str) -> list:
        """The chart of ``key`` (N, each bar from its start to its end; tau,
        at the points of the interface), in the units shown, with the
        capacity and the residual when asked."""
        m, b = self.model, self.current()
        if key == "N":
            xs, ys = [], []
            for r in b["bars"]:
                xs += [units.to_user_value(m, r["s_start"], Q.LENGTH),
                       units.to_user_value(m, r["s_end"], Q.LENGTH)]
                ys += [units.to_user_value(m, r["N"], Q.FORCE)] * 2
            out = [(self.bolt.currentText(), xs, ys)]
            p = self._property()
            if self.capacities.isChecked() and p is not None and p.capacity is not None and xs:
                ends = [xs[0], xs[-1]]
                out.append((tr("Capacity"), ends, [units.to_user_value(m, p.capacity, Q.FORCE)] * 2))
                out.append((tr("Residual"), ends, [units.to_user_value(m, p.residual, Q.FORCE)] * 2))
            return out
        xs = [units.to_user_value(m, r["s"], Q.LENGTH) for r in b["interface"]]
        ys = [units.to_user_value(m, r["tau"], Q.BOND_STRENGTH) for r in b["interface"]]
        out = [(self.bolt.currentText(), xs, ys)]
        p = self._property()
        if self.capacities.isChecked() and p is not None and p.bond_strength is not None and xs:
            limit = units.to_user_value(m, p.bond_strength, Q.BOND_STRENGTH)
            out += [(tr("Bond strength"), [xs[0], xs[-1]], [limit, limit]),
                    ("", [xs[0], xs[-1]], [-limit, -limit])]
        return out

    def chart(self):
        from ..charts import show_chart as show_xy_chart
        key = self.quantity.currentData()
        text = dict(QUANTITIES)[key]
        q = Q.FORCE if key == "N" else Q.BOND_STRENGTH
        return show_xy_chart(self, tr("Bolt Forces"), self.series(key),
                             tr("Distance from the head (%s)") % units.label(self.model, Q.LENGTH),
                             f"{tr(text)} ({units.label(self.model, q)})", marker="")
