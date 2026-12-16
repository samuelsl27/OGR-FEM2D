# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The forces of the liners in the interpretation (spec 013, D13; brought
forward from spec 016 by the owner): Liners > Liner Forces....

From the operation ``liner_forces`` of the stage shown: a table per liner,
a row per beam along it (its distance from the start of the liner at each
end, N, V and M at each end, whether it yielded), and the diagram of N, V
or M against the distance along the liner (``ogr_ui.xy_chart``, a window
that does not block), each beam from its start to its end, so that a jump
between two beams is seen. N is COMPRESSION POSITIVE; M positive pulls the
face on the right of the liner's direction, V = dM/ds (D2): the dialog says
it, as the diagram's axis does.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QHeaderView,
                               QLabel, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout)

from ogr_core.units import Quantity as Q
from PySide6.QtCore import QSize
from ogr_ui.dialog_size import open_at_content_size
from ogr_ui.i18n import tr

from .. import units

#: the quantities of a diagram: (key, its name, its unit)
QUANTITIES = (("N", "Axial force N (compression positive)", Q.FORCE),
              ("V", "Shear force V", Q.FORCE),
              ("M", "Bending moment M", Q.MOMENT))


class LinerForcesDialog(QDialog):
    """``got`` is the answer of ``liner_forces``; ``model`` the model."""

    def __init__(self, got: dict, model, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Liner Forces"))
        self.got, self.model = got, model
        lay = QVBoxLayout(self)
        note = QLabel(tr(
            "Stage %s. N compression positive; a positive moment pulls the face on the right "
            "of the liner's direction (from the start of its stretch to its end); V = dM/ds. "
            "At a node between two beams, N and V on the bisector of the two. Per metre out of "
            "plane.") % got.get("stage", ""))
        note.setWordWrap(True)
        lay.addWidget(note)
        if got.get("state", "valid") != "valid":
            # stale or incomplete: impossible to take for valid (the guide's list)
            state = QLabel(tr("State of the results: %s") % tr(got["state"]))
            state.setStyleSheet("color: #b00020; font-weight: bold")
            lay.addWidget(state)
        row = QHBoxLayout()
        self.liner = QComboBox()
        for k in sorted({r["liner"] for r in got["rows"]}):
            ln = model.liners[k] if model is not None and k < len(model.liners) else None
            self.liner.addItem((ln.name if ln is not None and ln.name else tr("Liner %d") % k), k)
        row.addWidget(QLabel(tr("Liner")))
        row.addWidget(self.liner, 1)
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
        self.liner.currentIndexChanged.connect(self.fill)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.fill()
        open_at_content_size(self, QSize(640, 380))

    def rows(self) -> list[dict]:
        k = self.liner.currentData()
        return [r for r in self.got["rows"] if r["liner"] == k]

    def fill(self, *_a) -> None:
        m = self.model
        length, force, moment = (units.label(m, Q.LENGTH), units.label(m, Q.FORCE),
                                 units.label(m, Q.MOMENT))
        self.table.setHorizontalHeaderLabels([
            tr("From (%s)") % length, tr("To (%s)") % length,
            tr("N start (%s)") % force, tr("V start (%s)") % force,
            tr("M start (%s)") % moment, tr("N end (%s)") % force, tr("V end (%s)") % force,
            tr("M end (%s)") % moment, tr("Yielded")])
        rows = self.rows()
        self.table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            values = [units.to_user_value(m, r["s_start"], Q.LENGTH),
                      units.to_user_value(m, r["s_end"], Q.LENGTH)]
            values += [units.to_user_value(m, r[k], q) for k, q in
                       (("N_start", Q.FORCE), ("V_start", Q.FORCE), ("M_start", Q.MOMENT),
                        ("N_end", Q.FORCE), ("V_end", Q.FORCE), ("M_end", Q.MOMENT))]
            for c, v in enumerate(values):
                self.table.setItem(i, c, QTableWidgetItem(units.number(v, ".6g")))
            self.table.setItem(i, 8, QTableWidgetItem(tr("yes") if r["yielded"] else tr("no")))

    def series(self, key: str) -> tuple[list[float], list[float]]:
        """The diagram of ``key``: each beam from its start to its end, in
        the units shown."""
        m = self.model
        q = dict((k, qq) for k, _t, qq in QUANTITIES)[key]
        xs, ys = [], []
        for r in self.rows():
            xs += [units.to_user_value(m, r["s_start"], Q.LENGTH),
                   units.to_user_value(m, r["s_end"], Q.LENGTH)]
            ys += [units.to_user_value(m, r[key + "_start"], q),
                   units.to_user_value(m, r[key + "_end"], q)]
        return xs, ys

    def chart(self):
        from ..charts import show_chart as show_xy_chart
        key = self.quantity.currentData()
        text = dict((k, t) for k, t, _q in QUANTITIES)[key]
        q = dict((k, qq) for k, _t, qq in QUANTITIES)[key]
        xs, ys = self.series(key)
        return show_xy_chart(self, tr("Liner Forces"), [(self.liner.currentText(), xs, ys)],
                             tr("Distance along the liner (%s)") % units.label(self.model, Q.LENGTH),
                             f"{tr(text)} ({units.label(self.model, q)})", marker="")
