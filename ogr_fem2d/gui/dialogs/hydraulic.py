# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The water of the materials (spec 010, T12; D3, D8, D11; the guide, §2, §8,
§10): Groundwater > Hydraulic Properties.

One material at a time, chosen at the top:

* **the method** of its pore pressure, the core's (``water_rules``): none,
  a water table, a piezometric line, Ru or a constant u;
* **its water surface in each stage** (as "Stage Piezo Lines" of the
  reference program, P07): a table with one row per stage; none in a stage
  is no water in it. There is no "first of its kind" (D11): the dialog
  proposes the first surface of the kind and writes it;
* **Hu**: the model's (``Water Settings``), its own, or the automatic one
  (cos² of the slope of the surface: seepage parallel to it, D8);
* ru, the constant u, and whether the grid of pressures governs it.

What it gives is ONE ``hydraulic_set`` for the material shown, only what
changed (one step to undo). A refusal is said in the dialog, which stays
open. The saturated unit weight, K and Kz are in Define Materials.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QSize
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
                               QGroupBox, QLabel, QRadioButton, QTableWidget, QVBoxLayout)

from ogr_core.units import Quantity as Q
from ogr_ui.i18n import tr

from ...model import model as md
from .fields import Number
from .frame import Unapplied, fit

#: the methods, as the dialog says them
METHODS = ((md.PORE_NONE, "None (dry)"), (md.WATER_TABLE, "Water table"),
           (md.PIEZOMETRIC, "Piezometric line"), (md.PORE_RU, "Ru coefficient"),
           (md.PORE_CONSTANT, "Constant pore pressure"),
           (md.PORE_FEM, "Finite-element flow"))
SURFACE_METHODS = (md.WATER_TABLE, md.PIEZOMETRIC)


#: the methods of chi (spec 018, D9), as the dialog names them
CHIS = (("none", "None: the suction is cut"), ("bishop", "Bishop (1959): χ = Sr"),
        ("bolzon", "Bolzon et al. (1996): χ = Se"), ("gudehus", "Gudehus (1995): χ = Sr (2 − Sr)"),
        ("khalili", "Khalili et al. (2004): χ = (s/se)^−0.55"))


def _note(text: str) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    return label


class HydraulicDialog(Unapplied, QDialog):
    """``apply(kwargs)`` does ``hydraulic_set`` and gives the refusal's
    text, or None; the dialog closes only when there is none."""

    def __init__(self, m: md.Model, apply: Callable[[dict], Optional[str]], parent=None,
                 material: Optional[str] = None,
                 again: Optional[Callable[[], md.Model]] = None):
        super().__init__(parent)
        self.setWindowTitle(tr("Hydraulic Properties"))
        self.model, self._apply, self._again = m, apply, again
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr("The pore pressure of every point of a material, with the "
                               "methods and the meaning of OGR Slip2D. The laws work in "
                               "effective stresses.")))
        head = QFormLayout()
        self.material = QComboBox()
        for x in m.materials:
            self.material.addItem(x.name or x.id, x.id)
        head.addRow(tr("Material"), self.material)
        self.method = QComboBox()
        for key, text in METHODS:
            self.method.addItem(tr(text), key)
        head.addRow(tr("Pore pressure"), self.method)
        lay.addLayout(head)

        self.surface_box = QGroupBox(tr("Water surface in each stage"))
        sl = QVBoxLayout(self.surface_box)
        self.table = QTableWidget(len(m.stages), 1)
        self.table.setHorizontalHeaderLabels([tr("Water surface")])
        self.table.setVerticalHeaderLabels([s.name or s.id for s in m.stages])
        self.combos: list[QComboBox] = []
        for k in range(len(m.stages)):
            c = QComboBox()
            self.table.setCellWidget(k, 0, c)
            self.combos.append(c)
        sl.addWidget(self.table)
        sl.addWidget(_note(tr("None in a stage: no water in it. Water surfaces are drawn with "
                              "Groundwater > Add Water Table or Add Piezometric Line.")))
        hu = QFormLayout()
        self.hu_default = QRadioButton(tr("The model's (Water Settings)"))
        self.hu_own = QRadioButton(tr("Its own"))
        self.hu_auto = QRadioButton(tr("Automatic: cos² of the slope of the surface"))
        self.hu_value = Number(m, 1.0, Q.DIMENSIONLESS, decimals=3, lo=0.0, hi=1.0)
        hu.addRow(tr("Hu"), self.hu_default)
        hu.addRow("", self.hu_own)
        hu.addRow(tr("Hu of its own"), self.hu_value.box)
        hu.addRow("", self.hu_auto)
        hu.addRow("", _note(tr("u = γw · Hu · h, h the vertical distance to the surface. The "
                               "automatic Hu is that of seepage parallel to the surface (Duncan, "
                               "Wright and Brandon 2014, Eq. 7.15).")))
        sl.addLayout(hu)
        lay.addWidget(self.surface_box)

        other = QFormLayout()
        self.ru = Number(m, 0.0, Q.DIMENSIONLESS, decimals=3, lo=0.0, hi=10.0)
        other.addRow(tr("Ru coefficient"), self.ru.box)
        self.constant_u = Number(m, 0.0, Q.PRESSURE, lo=0.0)
        other.addRow(tr("Constant pore pressure"), self.constant_u.box)
        self.use_grid = QCheckBox(tr("The grid of pressures governs it, when there is one"))
        other.addRow(self.use_grid)
        # the suction of the flow in the effective stress (spec 018, D8, D9)
        self.chi = QComboBox()
        for key, text in CHIS:
            self.chi.addItem(tr(text), key)
        other.addRow(tr("Suction in the effective stress"), self.chi)
        self.chi_se = Number(m, 5.0, Q.PRESSURE, lo=1e-6)
        other.addRow(tr("Air-entry suction se"), self.chi_se.box)
        other.addRow("", _note(tr("Bishop's σ′ = σ − χu over the free surface of the flow: the "
                                  "analysis takes χp where p < 0. A χ needs the retention of the "
                                  "material (Groundwater > Hydraulic Property (Flow)).")))
        lay.addLayout(other)

        self.error = QLabel("")
        self.error.setWordWrap(True)
        lay.addWidget(self.error)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("Apply"))
        buttons.accepted.connect(self._accept)
        # Cancel leaves what was typed; Esc and the cross ask (spec 040, D14)
        buttons.rejected.connect(self.dismiss)
        lay.addWidget(buttons)
        self.method.currentIndexChanged.connect(lambda _k: self._show_method())
        self.chi.currentIndexChanged.connect(lambda _k: self._show_method())
        for b in (self.hu_default, self.hu_own, self.hu_auto):
            b.toggled.connect(self._show_hu)
        if material is not None:
            self.material.setCurrentIndex(max(self.material.findData(material), 0))
        self.material.currentIndexChanged.connect(lambda _k: self.turn_combo(self.material))
        self.turn_combo(self.material)
        fit(self, QSize(520, 560))

    # --------------------------------------------- what is not applied (spec 040, D14)
    def chooser(self) -> tuple:
        return (self.material,)

    def typed_name(self) -> str:
        return self.material.currentText()

    def show_chosen(self) -> None:
        self.show_material()

    def apply_typed(self) -> bool:
        """Apply, and go on with the model as it is then."""
        if not self._applied():
            return False
        if self._again is not None:
            self.model = self._again()
        self.mark()
        return True

    # ------------------------------------------------------------ showing
    def shown(self) -> Optional[md.Material]:
        mid = self.material.currentData()
        return None if mid is None else self.model.material(mid)

    def show_material(self) -> None:
        mat = self.shown()
        if mat is None:
            return
        self.method.setCurrentIndex(max(self.method.findData(mat.pore_pressure), 0))
        self._fill_surfaces(mat.water_surfaces)
        (self.hu_auto if mat.auto_hu else self.hu_default if mat.hu is None
         else self.hu_own).setChecked(True)
        self.hu_value.set(1.0 if mat.hu is None else mat.hu)
        self.ru.set(mat.ru)
        self.constant_u.set(mat.constant_u)
        self.use_grid.setChecked(mat.use_grid)
        self.chi.setCurrentIndex(max(self.chi.findData(mat.chi), 0))
        self.chi_se.set(5.0 if mat.chi_se is None else mat.chi_se)
        self.error.setText("")
        self._show_method()
        self.mark()

    def _fill_surfaces(self, chosen=()) -> None:
        kind = self.method.currentData()
        ids = [s for s in self.model.water_surfaces if s.kind == kind]
        first = ids[0].id if ids else None
        for k, c in enumerate(self.combos):
            c.blockSignals(True)
            c.clear()
            c.addItem(tr("None"), None)
            for s in ids:
                c.addItem(s.name or s.id, s.id)
            want = chosen[k] if k < len(chosen) else first
            c.setCurrentIndex(max(c.findData(want), 0) if want is not None else 0)
            c.blockSignals(False)

    def _show_method(self) -> None:
        method = self.method.currentData()
        mat = self.shown()
        same = mat is not None and mat.pore_pressure == method
        self._fill_surfaces(mat.water_surfaces if same else ())
        surface = method in SURFACE_METHODS
        self.surface_box.setEnabled(surface)
        self.ru.box.setEnabled(method == md.PORE_RU)
        self.constant_u.box.setEnabled(method == md.PORE_CONSTANT)
        self.chi.setEnabled(method == md.PORE_FEM)
        self.chi_se.box.setEnabled(method == md.PORE_FEM and self.chi.currentData() == "khalili")
        if surface and not any(s.kind == method for s in self.model.water_surfaces):
            self.error.setText(tr("The model has no water surface of this kind: draw one first "
                                  "(Groundwater > Add Water Table or Add Piezometric Line)."))
        elif method == md.PORE_FEM and (mat is None or mat.hydraulic is None):
            self.error.setText(tr("The flow needs the hydraulic property of the material, "
                                  "given before it is calculated: Groundwater > Hydraulic "
                                  "Property (Flow)."))
        else:
            self.error.setText("")
        self._show_hu()

    def _show_hu(self) -> None:
        self.hu_value.box.setEnabled(self.surface_box.isEnabled() and self.hu_own.isChecked())

    # ------------------------------------------------------------ what it gives
    def changes(self) -> dict:
        """The arguments of ``hydraulic_set`` that changed for the material
        shown (the material included)."""
        mat = self.shown()
        if mat is None:
            return {}
        method = self.method.currentData()
        out = {}
        if method != mat.pore_pressure:
            out["method"] = method
        if method in SURFACE_METHODS:
            surfaces = [c.currentData() for c in self.combos]
            if tuple(surfaces) != mat.water_surfaces:
                out["surfaces"] = surfaces
            auto = self.hu_auto.isChecked()
            if auto != mat.auto_hu:
                out["auto_hu"] = auto
            if self.hu_own.isChecked():
                if self.hu_value.value() != mat.hu:
                    out["hu"] = self.hu_value.value()
            elif mat.hu is not None:
                out["clear"] = ["hu"]
        elif method == md.PORE_RU and (self.ru.value() != mat.ru or "method" in out):
            out["ru"] = self.ru.value()
        elif method == md.PORE_CONSTANT and (self.constant_u.value() != mat.constant_u
                                             or "method" in out):
            out["constant_u"] = self.constant_u.value()
        if self.use_grid.isChecked() != mat.use_grid:
            out["use_grid"] = self.use_grid.isChecked()
        if method == md.PORE_FEM:
            chi = self.chi.currentData()
            if chi != mat.chi:
                out["chi"] = chi
            if chi == "khalili" and (self.chi_se.value() != mat.chi_se or "chi" in out):
                out["chi_se"] = self.chi_se.value()
        return dict(out, material=mat.id) if out else {}

    def _applied(self) -> bool:
        changes = self.changes()
        refused = self._apply(changes) if changes else None
        if refused:
            self.error.setText(refused)
        return not refused

    def _accept(self) -> None:
        if self._applied():
            self.accept()


class WaterMaterialsDialog(QDialog):
    """When a water surface is drawn (as P07): the materials that take it,
    in every stage, with the method of its kind. Checked, those that have
    no water yet. Cancel: the surface is added and no material takes it
    (Hydraulic Properties gives it later)."""

    def __init__(self, m: md.Model, kind: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Assign the Water Surface"))
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr("The materials that take the new water table, in every stage:")
                            if kind == md.WATER_TABLE else
                            tr("The materials that take the new piezometric line, in every "
                               "stage:")))
        self.boxes: list[tuple[str, QCheckBox]] = []
        for x in m.materials:
            box = QCheckBox(x.name or x.id)
            box.setChecked(x.pore_pressure == md.PORE_NONE)
            if x.pore_pressure != md.PORE_NONE:
                box.setToolTip(tr("It has water already: checked, it takes this surface "
                                  "instead."))
            lay.addWidget(box)
            self.boxes.append((x.id, box))
        lay.addWidget(_note(tr("The surface of each stage, Hu and the other values are in "
                               "Groundwater > Hydraulic Properties.")))
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("Assign"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        fit(self, QSize(360, 260))

    def chosen(self) -> list[str]:
        return [mid for mid, box in self.boxes if box.isChecked()]
