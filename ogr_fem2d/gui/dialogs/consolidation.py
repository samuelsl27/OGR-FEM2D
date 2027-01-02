# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The consolidation of the results, stage by stage (spec 041, D7; the guide,
§2, §8): Flow > Consolidation..., in the interpretation.

A table to read of what ``consolidation_results`` says, one row per stage
coupled to its pore water: its time of consolidation, in the unit of the
project, the elements coupled, the largest excess at its end and the degree
of consolidation U, with the stage it is counted from. A stage without U
says why: an instant, or no excess to dissipate.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QSize
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QDialogButtonBox, QHeaderView,
                               QLabel, QTableWidget, QTableWidgetItem, QVBoxLayout)

from ogr_ui.i18n import tr

from ...model import model as md
from .. import units
from .frame import fit


def degree_text(row: dict) -> str:
    """The U of a row of ``consolidation_results``, or why it has none."""
    if row["degree"] is not None:
        return units.number(row["degree"], ".4f")
    return tr("none: an instant") if row["since"] is None else tr("none: no excess at the start")


class ConsolidationDialog(QDialog):
    def __init__(self, got: dict, m: Optional[md.Model] = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Consolidation"))
        lay = QVBoxLayout(self)
        note = QLabel(tr(
            "U = 1 − ∫pₑ dV / ∫pₑ₀ dV, with pₑ the excess of the coupled ground at the end of the "
            "stage and pₑ₀ that at the start of the first of the consolidations in a row. It is "
            "that of the dissipation, not of the settlement. With excesses of both signs, or "
            "loads that go in along the way, it may leave 0 to 1."))
        note.setWordWrap(True)
        lay.addWidget(note)
        names = {s.id: s.name or s.id for s in m.stages} if m is not None else {}
        factor, unit = units.measure(m, "pressure")
        rows = got["stages"]
        self.table = QTableWidget(len(rows), 6)
        self.table.setHorizontalHeaderLabels([
            tr("Stage"), tr("Duration (%s)") % units.time_label(m), tr("Elements coupled"),
            f"{tr('Largest excess')} ({unit})", tr("Degree of consolidation U"),
            tr("Counted from")])
        for k, r in enumerate(rows):
            since = r["since"]
            for col, text in enumerate((
                    names.get(r["stage"], r["stage"]),
                    units.number(units.time_to_user(m, r["duration"]), ".6g"),
                    str(r["coupled"]), units.number(r["excess"] * factor), degree_text(r),
                    "-" if since is None else names.get(since, since))):
                self.table.setItem(k, col, QTableWidgetItem(text))
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents)
        lay.addWidget(self.table, 1)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(self.reject)
        lay.addWidget(close)
        fit(self, QSize(720, 320))
