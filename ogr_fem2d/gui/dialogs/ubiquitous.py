# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The ubiquitous joints of the interpretation (spec 025, D8, D21; Joints >
Ubiquitous Joints...): up to three families of planes, each an inclination
of its trace from x (anticlockwise) and a joint property with a strength,
and whether the factor is of the joints only or the least of the joints and
of the rock. It writes ``ubiquitous_set`` (one step of undo) and changes no
result: the factor is read from the stresses already calculated.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QSize
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QHeaderView,
                               QLabel, QPushButton, QRadioButton, QTableWidget, QTableWidgetItem,
                               QVBoxLayout)

from ogr_core.units import Quantity as Q
from ogr_ui.dialog_size import open_at_content_size
from ogr_ui.i18n import tr

from ...model import model as md
from .. import units


class UbiquitousDialog(QDialog):
    """``do(op, **kwargs)`` gives (the answer, the refusal said or None)."""

    def __init__(self, m: md.Model, do: Callable, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Ubiquitous Joints"))
        self.model, self._do = m, do
        lay = QVBoxLayout(self)
        note = QLabel(tr("The factor against slip on planes of each family, from the stresses "
                         "already calculated: the shear strength of its joint property at the "
                         "normal stress over the shear stress on the plane (the peak strength); "
                         "none where a plane is beyond its tension cut-off. It changes no "
                         "result. Joint properties: Properties > Joint Properties."))
        note.setWordWrap(True)
        lay.addWidget(note)
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(
            [tr("Inclination from x") + " (" + units.label(m, Q.ANGLE) + ")",
             tr("Joint property")])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        lay.addWidget(self.table)
        row = QHBoxLayout()
        self.add_button = QPushButton(tr("Add Family"))
        self.remove_button = QPushButton(tr("Remove Family"))
        self.add_button.clicked.connect(lambda: self.add())
        self.remove_button.clicked.connect(self.remove)
        row.addWidget(self.add_button)
        row.addWidget(self.remove_button)
        row.addStretch(1)
        lay.addLayout(row)
        self.joints_only = QRadioButton(tr("Joints only"))
        self.joints_and_rock = QRadioButton(tr("Joints and rock (the least with the strength "
                                               "factor)"))
        (self.joints_and_rock if m.ubiquitous.rock else self.joints_only).setChecked(True)
        lay.addWidget(self.joints_only)
        lay.addWidget(self.joints_and_rock)
        self.error = QLabel("")
        self.error.setWordWrap(True)
        lay.addWidget(self.error)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.apply)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        for f in m.ubiquitous.families:
            self.add(f)
        self._show()
        open_at_content_size(self, QSize(460, 320))

    def _show(self) -> None:
        self.add_button.setEnabled(self.table.rowCount() < md.MAX_FAMILIES)

    def add(self, family: md.JointFamily | None = None) -> None:
        k = self.table.rowCount()
        if k >= md.MAX_FAMILIES:
            return
        self.table.insertRow(k)
        value = 0.0 if family is None else family.inclination
        self.table.setItem(k, 0, QTableWidgetItem(
            f"{units.to_user_value(self.model, value, Q.ANGLE):.15g}"))
        combo = QComboBox()
        for p in self.model.joint_properties:
            if p.criterion != md.JOINT_ELASTIC:
                combo.addItem(f"{p.name or p.id} ({p.id})", p.id)
        if family is not None and combo.findData(family.property) < 0:
            combo.addItem(family.property, family.property)
        if family is not None:
            combo.setCurrentIndex(max(combo.findData(family.property), 0))
        self.table.setCellWidget(k, 1, combo)
        self._show()

    def remove(self) -> None:
        rows = sorted({i.row() for i in self.table.selectedIndexes()}, reverse=True) or \
            ([self.table.rowCount() - 1] if self.table.rowCount() else [])
        for k in rows:
            self.table.removeRow(k)
        self._show()

    def arguments(self):
        """The arguments of ``ubiquitous_set``, or the text of what is wrong."""
        families = []
        for k in range(self.table.rowCount()):
            item = self.table.item(k, 0)
            text = (item.text() if item is not None else "").strip().replace(",", ".")
            combo = self.table.cellWidget(k, 1)
            prop = combo.currentData() if combo is not None else None
            try:
                value = float(text)
            except ValueError:
                return tr("Family %d: its inclination is a number.") % (k + 1)
            if prop is None:
                return tr("Family %d: it needs a joint property with a strength (Properties > "
                          "Joint Properties).") % (k + 1)
            families.append({"inclination": units.from_user_value(self.model, value, Q.ANGLE),
                             "property": prop})
        return {"families": families, "rock": self.joints_and_rock.isChecked()}

    def apply(self) -> bool:
        args = self.arguments()
        if isinstance(args, str):
            self.error.setText(args)
            return False
        _got, refused = self._do("ubiquitous_set", **args)
        if refused:
            self.error.setText(refused)
            return False
        self.accept()
        return True
