# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The volume loss of an excavation, in the interpretation (spec 040, D33): the
excavation chosen, what ``volume_loss`` answers of it in the stage shown (or
since the reference stage), and the chart of the settlement of the surface.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Optional

from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel,
                               QPushButton, QVBoxLayout)

from ogr_ui.i18n import tr

from .. import units


class VolumeLossDialog(QDialog):
    """``ask(boundary)`` gives (the answer of ``volume_loss``, None) or
    (None, the refusal said)."""

    def __init__(self, model, ask, stage: str, reference: Optional[str] = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Volume Loss"))
        self.model, self.ask, self.got = model, ask, None
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.boundary = QComboBox()
        for b in excavations(model):
            self.boundary.addItem(f"{b.name or b.id} ({b.id})", b.id)
        form.addRow(tr("Excavation:"), self.boundary)
        form.addRow(tr("Stage:"), QLabel(
            stage if reference is None else tr("%s, since %s") % (stage, reference)))
        self.values = {}
        for key, text in (("settlement", "Settlement volume V_s:"),
                          ("lost", "Area the excavation loses:"),
                          ("area", "Area of the excavation A_0:"),
                          ("ratio", "Volume loss V_s / A_0:"),
                          ("largest", "Largest settlement of the surface:")):
            self.values[key] = QLabel("")
            self.values[key].setTextInteractionFlags(
                self.values[key].textInteractionFlags().TextSelectableByMouse)
            form.addRow(tr(text), self.values[key])
        lay.addLayout(form)
        self.note = QLabel(tr(
            "Per metre out of the plane. V_s is the net settlement of the whole ground surface "
            "along x; the area lost, the displacement of the walls into the hole. They are the "
            "same in a ground that does not change its volume, with base and sides that do not "
            "move along their normal; their difference is the volume the ground gains."))
        self.note.setWordWrap(True)
        lay.addWidget(self.note)
        self.message = QLabel("")
        self.message.setWordWrap(True)
        lay.addWidget(self.message)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self.chart_button = QPushButton(tr("Chart of the Surface..."))
        buttons.addButton(self.chart_button, QDialogButtonBox.ButtonRole.ActionRole)
        self.chart_button.clicked.connect(lambda _c=False: self.chart())
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.boundary.currentIndexChanged.connect(self.read)
        self.read()

    def read(self, *_a) -> None:
        self.got, why = self.ask(self.boundary.currentData())
        self.message.setText(why or "")
        self.chart_button.setEnabled(self.got is not None)
        for key, label in self.values.items():
            label.setText("" if self.got is None else self._text(key))

    def _text(self, key: str) -> str:
        m, v = self.model, self.got[key]
        if key == "ratio":
            return f"{units.number(100.0 * v, '.4g')} %"
        f, unit = units.length_factor(m), units.length_label(m)
        if key == "largest":
            return f"{units.number(v * f, '.4g')} {unit}"
        return f"{units.number(v * f * f, '.4g')} {unit}²"

    def series(self) -> list:
        f = units.length_factor(self.model)
        return [("", [x * f for x, _s in self.got["surface"]],
                 [-s * f for _x, s in self.got["surface"]])]

    def chart(self):
        """The vertical displacement of the surface against x (down, below 0)."""
        from ..charts import show_chart
        unit = units.length_label(self.model)
        return show_chart(self, tr("Settlement of the Surface"), self.series(), f"x ({unit})",
                          tr("Vertical displacement of the surface (%s)") % unit)


def excavations(m) -> list:
    """The closed boundaries of the model but the external one."""
    return [b for b in m.boundaries if b.closed and b.kind != "external"]
