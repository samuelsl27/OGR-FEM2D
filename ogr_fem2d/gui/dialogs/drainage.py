# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The coupling of the materials to their pore water (spec 019, D6, D7; the
guide, §2, §8, §10): Groundwater > Drainage and Pore Water.

One material at a time, chosen at the top:

* **drainage**: drained (the default) or undrained: in a stage that is an
  instant the excess of an undrained material builds up with its volumetric
  strain, its strength and stiffness the effective ones;
* **the water**: the porosity n and the bulk modulus of the water Kw, 1/M =
  n/Kw; with no Kw (the box at its least) the water is incompressible, the
  default, and the dialog says so. n needs Kw (alone it does nothing).

The permeability of a consolidation is the material's hydraulic property
(Groundwater > Hydraulic Property (Flow)); which stages are consolidations,
in Groundwater > Stage Times. What it gives is ONE ``drainage_set`` for the
material shown, only what changed (one step to undo). A refusal is said in
the dialog, which stays open.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QSize
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel,
                               QVBoxLayout)

from ogr_core.units import Quantity as Q
from ogr_ui.dialog_size import open_at_content_size
from ogr_ui.i18n import tr

from ...model import model as md
from .fields import Number

#: the drainages, as the dialog says them
DRAINAGES = ((md.DRAINED, "Drained"), (md.UNDRAINED, "Undrained"))


def _note(text: str) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    return label


class DrainageDialog(QDialog):
    """``apply(kwargs)`` does ``drainage_set`` and gives the refusal's text,
    or None; the dialog closes only when there is none."""

    def __init__(self, m: md.Model, apply: Callable[[dict], Optional[str]], parent=None,
                 material: Optional[str] = None):
        super().__init__(parent)
        self.setWindowTitle(tr("Drainage and Pore Water"))
        self.model, self._apply = m, apply
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr("The coupling of a material to its pore water: in a stage that "
                               "is an instant an undrained material builds up an excess with "
                               "its volumetric strain; in a consolidation every material with "
                               "a hydraulic property is coupled, with its permeability.")))
        form = QFormLayout()
        self.material = QComboBox()
        for x in m.materials:
            self.material.addItem(x.name or x.id, x.id)
        form.addRow(tr("Material"), self.material)
        self.drainage = QComboBox()
        for key, text in DRAINAGES:
            self.drainage.addItem(tr(text), key)
        form.addRow(tr("Drainage"), self.drainage)
        none = tr("None")
        self.porosity = Number(m, None, Q.DIMENSIONLESS, decimals=3, lo=0.0, hi=1.0,
                               none_text=none)
        form.addRow(tr("Porosity n"), self.porosity.box)
        self.fluid_bulk = Number(m, None, Q.PRESSURE, decimals=0, lo=0.0, hi=1e12,
                                 none_text=tr("Incompressible"))
        form.addRow(tr("Bulk modulus of the water Kw"), self.fluid_bulk.box)
        lay.addLayout(form)
        lay.addWidget(_note(tr("1/M = n/Kw, the grains incompressible. With no Kw the water is "
                               "incompressible, the default; the results say it. The "
                               "permeability is that of the hydraulic property; which stages "
                               "are consolidations, in Groundwater > Stage Times.")))
        self.error = QLabel("")
        self.error.setWordWrap(True)
        lay.addWidget(self.error)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("Apply"))
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.material.currentIndexChanged.connect(self._show)
        if material is not None and self.material.findData(material) >= 0:
            self.material.setCurrentIndex(self.material.findData(material))
        self._show()
        open_at_content_size(self, QSize(460, 320))

    def _shown(self) -> md.Material | None:
        return self.model.material(self.material.currentData())

    def _show(self) -> None:
        x = self._shown()
        if x is None:
            return
        self.drainage.setCurrentIndex(self.drainage.findData(x.drainage))
        self.porosity.set(x.porosity)
        self.fluid_bulk.set(x.fluid_bulk)

    def changes(self) -> dict:
        """The arguments of ``drainage_set`` that changed for the material
        shown (``clear`` for a value taken back to none)."""
        x = self._shown()
        if x is None:
            return {}
        out: dict = {}
        if self.drainage.currentData() != x.drainage:
            out["drainage"] = self.drainage.currentData()
        clear = []
        for name, box in (("porosity", self.porosity), ("fluid_bulk", self.fluid_bulk)):
            value = box.value()
            if value != getattr(x, name):
                if value is None:
                    clear.append(name)
                else:
                    out[name] = value
        if clear:
            out["clear"] = clear
        return {"material": x.id, **out} if out else {}

    def _accept(self) -> None:
        changes = self.changes()
        refused = self._apply(changes) if changes else None
        if refused:
            self.error.setText(refused)
            return
        self.accept()
