# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The joints in the interpretation (spec 015, D8; brought forward from spec
016, as the liners' and the bolts' were): Joints > Joint Values....

From the operation ``joint_values`` of the stage shown: a table per joint,
a row per pair of nodes along it from its first vertex (its distance, its
place, sigma_n COMPRESSION POSITIVE, tau, the jumps d_n, positive when it
opens, and d_s, the plastic slip, its state and whether it is on its
residual), and the chart of a quantity against the distance
(``ogr_ui.xy_chart``, a window that does not block). The dialog says the
convention, as the chart's axis does. What is not in the stage is not in
the table: no data, never a number in its place.

Author: Samuel Sáez López
"""
from __future__ import annotations

from PySide6.QtCore import QSize
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QHeaderView,
                               QLabel, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout)

from ogr_core.units import Quantity as Q
from ogr_ui.i18n import tr

from .. import units
from ..dialogs.frame import fit

#: what a chart shows: (key, its name, its quantity)
QUANTITIES = (("sigma_n", "Normal stress sigma_n (compression positive)", Q.PRESSURE),
              ("tau", "Shear stress tau", Q.PRESSURE),
              ("d_n", "Normal jump d_n (opening positive)", Q.SMALL_LENGTH),
              ("d_s", "Shear jump d_s", Q.SMALL_LENGTH),
              ("pressure", "Pressure of the water inside", Q.PRESSURE))      # spec 040, D37
#: the states of a pair, as the table says them
STATE_TEXT = {"elastic": "elastic", "slipping": "slipping", "open": "open"}


class JointValuesDialog(QDialog):
    """``got`` is the answer of ``joint_values``; ``model`` the model."""

    def __init__(self, got: dict, model, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Joint Values"))
        self.got, self.model = got, model
        lay = QVBoxLayout(self)
        note = QLabel(tr(
            "Stage %s. sigma_n compression positive; tau positive when the face on the left of "
            "the joint slides towards its end; d_n positive when it opens. The distance from "
            "its first vertex.") % got.get("stage", ""))
        note.setWordWrap(True)
        lay.addWidget(note)
        if got.get("state", "valid") != "valid":
            state = QLabel(tr("State of the results: %s") % tr(got["state"]))
            state.setStyleSheet("color: #b00020; font-weight: bold")
            lay.addWidget(state)
        row = QHBoxLayout()
        self.joint = QComboBox()
        for j in got["joints"]:
            k = j["joint"]
            name = ""
            if model is not None and k < len(model.joints):
                b = model.boundary(model.joints[k].boundary)
                name = b.name if b is not None else ""
            self.joint.addItem(name or tr("Joint %d") % k, k)
        row.addWidget(QLabel(tr("Joint")))
        row.addWidget(self.joint, 1)
        self.quantity = QComboBox()
        for key, text, _q in QUANTITIES:
            self.quantity.addItem(tr(text), key)
        row.addWidget(self.quantity, 1)
        self.chart_button = QPushButton(tr("Chart..."))
        self.chart_button.clicked.connect(self.chart)
        row.addWidget(self.chart_button)
        lay.addLayout(row)
        self.table = QTableWidget(0, 9)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        lay.addWidget(self.table, 1)
        self.joint.currentIndexChanged.connect(self.fill)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.fill()
        fit(self, QSize(720, 380))

    def current(self) -> dict:
        k = self.joint.currentData()
        return next(j for j in self.got["joints"] if j["joint"] == k)

    def fill(self, *_a) -> None:
        m = self.model
        length, stress = units.label(m, Q.LENGTH), units.label(m, Q.PRESSURE)
        small = units.label(m, Q.SMALL_LENGTH)
        self.table.setHorizontalHeaderLabels([
            tr("Distance (%s)") % length, tr("sigma_n (%s)") % stress, tr("tau (%s)") % stress,
            tr("d_n (%s)") % small, tr("d_s (%s)") % small, tr("Plastic slip (%s)") % small,
            tr("State"), tr("Residual"), tr("Water pressure (%s)") % stress])
        points = self.current()["points"]
        self.table.setRowCount(len(points))
        for i, p in enumerate(points):
            values = [units.to_user_value(m, p["s"], Q.LENGTH),
                      units.to_user_value(m, p["sigma_n"], Q.PRESSURE),
                      units.to_user_value(m, p["tau"], Q.PRESSURE),
                      units.to_user_value(m, p["d_n"], Q.SMALL_LENGTH),
                      units.to_user_value(m, p["d_s"], Q.SMALL_LENGTH),
                      units.to_user_value(m, p["plastic_slip"], Q.SMALL_LENGTH)]
            for c, v in enumerate(values):
                self.table.setItem(i, c, QTableWidgetItem(units.number(v, ".6g")))
            self.table.setItem(i, 6, QTableWidgetItem(tr(STATE_TEXT.get(p["state"], p["state"]))))
            self.table.setItem(i, 7, QTableWidgetItem(tr("yes") if p["residual"] else tr("no")))
            u = p.get("pressure")
            self.table.setItem(i, 8, QTableWidgetItem("" if u is None else units.number(
                units.to_user_value(m, u, Q.PRESSURE), ".6g")))

    def series(self, key: str) -> list:
        """The chart of ``key`` along the joint, in the units shown."""
        m, j = self.model, self.current()
        q = next(qq for k, _t, qq in QUANTITIES if k == key)
        points = [p for p in j["points"] if p.get(key) is not None]
        xs = [units.to_user_value(m, p["s"], Q.LENGTH) for p in points]
        ys = [units.to_user_value(m, p[key], q) for p in points]
        return [(self.joint.currentText(), xs, ys)]

    def chart(self):
        from ..charts import show_chart as show_xy_chart
        key = self.quantity.currentData()
        text, q = next((t, qq) for k, t, qq in QUANTITIES if k == key)
        return show_xy_chart(self, tr("Joint Values"), self.series(key),
                             tr("Distance along the joint (%s)") % units.label(self.model, Q.LENGTH),
                             f"{tr(text)} ({units.label(self.model, q)})", marker="o")
