# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
Analysis > Laboratory Test... (spec 022, D17): a test of a homogeneous
state on a material of the project, at a point and in a specimen
(``model/laboratory.py``; ``docs/motor/ensayos.md``).

* **what decides the test is on view**: the material, the analysis
  (axisymmetry, the triaxial specimen, or plane strain), the initial
  isotropic stress, the legs (each direction controlled by its stress or
  by its strain, TOTAL targets, compression and shortening positive), the
  level and the element of the specimen;
* **the named tests fill a leg** (triaxial compression and extension,
  constant volume, oedometer, uniaxial, a p-q path), which can then be
  changed: recognition, not recall;
* **Calculate** is the operation ``laboratory_run``; the answer says the
  identity of the two levels and whether the bench is good (D15), or the
  refusal with its leg and step;
* **the curves** open as charts that do not block (``ogr_ui.xy_chart``),
  the point and the specimen as two series; **Export** writes the steps as a
  CSV table with the operation, in the units of the model.

The test is not kept in the project (D12).

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QSize
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
                               QGroupBox, QHBoxLayout, QHeaderView, QLabel, QPushButton,
                               QSpinBox, QTableWidget, QVBoxLayout)

from ogr_core.units import Quantity as Q
from ogr_ui.i18n import tr

from ...model import laboratory as lab
from ...model import model as md
from .. import files, units
from .fields import DecimalBox, Number
from .frame import fit

ANALYSES = ((md.AXISYMMETRIC, "Axisymmetric (triaxial specimen)"),
            (md.PLANE_STRAIN, "Plane strain (biaxial specimen)"))
LEVELS = ((lab.BOTH, "Point and specimen"), (lab.POINT, "Point only"),
          (lab.ELEMENT, "Specimen only"))
CONTROLS = ((lab.STRESS, "Stress"), (lab.STRAIN, "Strain"))
PRESET_NAMES = (("triaxial_compression", "Triaxial compression (axial strain)"),
                ("triaxial_extension", "Triaxial extension (axial strain)"),
                ("constant_volume", "Constant volume (axial strain)"),
                ("oedometer", "Oedometer (axial stress)"),
                ("uniaxial", "Uniaxial (axial strain)"),
                ("pq", "p-q path (q at p = initial stress)"))
#: the curves: (key, title, x column, y column)
CURVES = (("q", "q – axial strain", "eps_axial", "q"),
          ("ev", "Volumetric strain – axial strain", "eps_axial", "eps_v"),
          ("pq", "p – q", "p", "q"),
          ("ratio", "σ1/σ3 – axial strain", "eps_axial", "sigma1_over_sigma3"))
COLUMN_NAMES = {"eps_axial": "Axial strain", "eps_v": "Volumetric strain", "p": "p", "q": "q",
                "sigma1_over_sigma3": "σ1/σ3"}


class LaboratoryDialog(QDialog):
    """``do(op, **kwargs)`` gives (the result, None) or (None, the
    refusal's text); ``model`` is the project's model."""

    def __init__(self, model: md.Model, do: Callable, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Laboratory Test"))
        self.model, self._do = model, do
        self.result: Optional[dict] = None
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.material = QComboBox()
        for mat in model.materials:
            self.material.addItem(mat.name or mat.id, mat.id)
        form.addRow(tr("Material"), self.material)
        self.analysis = QComboBox()
        for key, text in ANALYSES:
            self.analysis.addItem(tr(text), key)
        form.addRow(tr("Analysis"), self.analysis)
        self.sigma0 = Number(model, 100.0, Q.PRESSURE, lo=-1e9)
        form.addRow(tr("Initial isotropic stress σ0 (compression positive)"), self.sigma0.box)
        self.level = QComboBox()
        for key, text in LEVELS:
            self.level.addItem(tr(text), key)
        form.addRow(tr("Level"), self.level)
        self.element = QComboBox()
        for key in ("T6", "T3", "Q4", "Q8"):
            self.element.addItem(key, key)
        self.element.setToolTip(tr("The element of the specimen 1 × 1: two triangles, one "
                                   "quadrilateral, or 2 × 2 eight-node ones."))
        form.addRow(tr("Element of the specimen"), self.element)
        # spec 025 (D17): the free shear, for a law that couples it
        self.free_shear = QCheckBox(tr("Free shear (τ = 0; plane strain, lateral by stress)"))
        self.free_shear.setToolTip(tr("For a law that couples the shear with the normal strains: "
                                      "the inclined planes of a jointed rock, an anisotropic "
                                      "material off its axes."))
        form.addRow(self.free_shear)
        self.analysis.currentIndexChanged.connect(self._show_shear)
        lay.addLayout(form)

        legs = QGroupBox(tr("Legs (totals at the end of each leg; compression and shortening "
                            "positive)"))
        ll = QVBoxLayout(legs)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels([tr("Lateral"), tr("Lateral target"), tr("Axial"),
                                              tr("Axial target"), tr("Steps")])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        ll.addWidget(self.table)
        row = QHBoxLayout()
        self.preset = QComboBox()
        for key, text in PRESET_NAMES:
            self.preset.addItem(tr(text), key)
        self.preset_target = DecimalBox()
        self.preset_target.setDecimals(5)
        self.preset_target.setRange(-1e9, 1e9)
        self.preset_target.setValue(0.02)
        self.preset.setAccessibleName(tr("Named test"))
        self.preset_target.setAccessibleName(tr("Axial target"))
        self.add_preset = QPushButton(tr("Add Named Leg"))
        self.add_preset.clicked.connect(self.add_named)
        row.addWidget(self.preset, 2)
        row.addWidget(self.preset_target, 1)
        row.addWidget(self.add_preset)
        ll.addLayout(row)
        row = QHBoxLayout()
        self.add_leg = QPushButton(tr("Add Leg"))
        self.add_leg.clicked.connect(lambda: self.append(lab.LabLeg(lab.STRESS, self._s0(),
                                                                    lab.STRAIN, 0.01, 10)))
        self.remove_leg = QPushButton(tr("Remove Leg"))
        self.remove_leg.clicked.connect(self.remove)
        row.addWidget(self.add_leg)
        row.addWidget(self.remove_leg)
        row.addStretch(1)
        ll.addLayout(row)
        lay.addWidget(legs)

        row = QHBoxLayout()
        self.calculate_button = QPushButton(tr("Calculate"))
        self.calculate_button.clicked.connect(self.calculate)
        self.calculate_button.setDefault(True)                  # what Enter does
        row.addWidget(self.calculate_button)
        self.curve_buttons = {}
        for key, title, _x, _y in CURVES:
            b = QPushButton(tr(title))
            b.clicked.connect(lambda _c=False, k=key: self.chart(k))
            self.curve_buttons[key] = b
            row.addWidget(b)
        self.export_button = QPushButton(tr("Export..."))
        self.export_button.clicked.connect(lambda _c=False: self.export())
        row.addWidget(self.export_button)
        lay.addLayout(row)
        self.status = QLabel(tr("Define the legs and press Calculate."))
        self.status.setWordWrap(True)
        lay.addWidget(self.status)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.append(lab.preset("triaxial_compression", md.AXISYMMETRIC, 100.0, 0.02))
        self._show_done()
        self._show_shear()
        fit(self, QSize(760, 520))

    # ------------------------------------------------------------ the legs
    def _s0(self) -> float:
        v = self.sigma0.value()
        return 0.0 if v is None else v

    def append(self, leg: lab.LabLeg) -> None:
        r = self.table.rowCount()
        self.table.insertRow(r)
        for col, control, value in ((0, leg.lateral, leg.lateral_value),
                                    (2, leg.axial, leg.axial_value)):
            box = QComboBox()
            for key, text in CONTROLS:
                box.addItem(tr(text), key)
            box.setCurrentIndex(box.findData(control))
            self.table.setCellWidget(r, col, box)
            number = DecimalBox()
            number.setDecimals(6)
            number.setRange(-1e12, 1e12)
            number.setValue(units.to_user_value(self.model, value, Q.PRESSURE)
                            if control == lab.STRESS else value)
            self.table.setCellWidget(r, col + 1, number)
        steps = QSpinBox()
        steps.setRange(1, 10000)
        steps.setValue(leg.steps)
        self.table.setCellWidget(r, 4, steps)
        self._show_done(False)

    def add_named(self) -> None:
        """A leg of a named test from σ0 to the target (D13)."""
        name = self.preset.currentData()
        target = self.preset_target.value()
        if name in ("oedometer", "pq"):
            target = units.from_user_value(self.model, target, Q.PRESSURE)
        try:
            self.append(lab.preset(name, self.analysis.currentData(), self._s0(), target))
        except ValueError as err:
            self.status.setText(str(err))

    def remove(self) -> None:
        r = self.table.currentRow()
        if r < 0:
            r = self.table.rowCount() - 1
        if r >= 0:
            self.table.removeRow(r)
            self._show_done(False)

    def legs(self) -> list[dict]:
        """The legs of the table for the operation, in kPa."""
        out = []
        for r in range(self.table.rowCount()):
            g = {"steps": self.table.cellWidget(r, 4).value()}
            for col, name in ((0, "lateral"), (2, "axial")):
                control = self.table.cellWidget(r, col).currentData()
                value = self.table.cellWidget(r, col + 1).value()
                g[name] = control
                g[name + "_value"] = (units.from_user_value(self.model, value, Q.PRESSURE)
                                      if control == lab.STRESS else value)
            out.append(g)
        return out

    def _show_shear(self) -> None:
        """The free shear only in plane strain (spec 025, D17)."""
        on = self.analysis.currentData() == md.PLANE_STRAIN
        self.free_shear.setEnabled(on)
        if not on:
            self.free_shear.setChecked(False)

    def arguments(self) -> dict:
        return dict(material=self.material.currentData(), analysis=self.analysis.currentData(),
                    sigma0=self._s0(), legs=self.legs(), level=self.level.currentData(),
                    element=self.element.currentData(),
                    shear="free" if self.free_shear.isChecked() else "held")

    def restore(self, kept: dict) -> None:
        """The test of ``arguments``, back in the boxes (spec 040, D39): the
        last one of this model, while its window is open. A material that is
        no longer there leaves the first."""
        for box, key in ((self.material, "material"), (self.analysis, "analysis"),
                         (self.level, "level"), (self.element, "element")):
            k = box.findData(kept[key])
            if k >= 0:
                box.setCurrentIndex(k)
        self.sigma0.set(kept["sigma0"])
        self.free_shear.setChecked(self.free_shear.isEnabled() and kept["shear"] == "free")
        self.table.setRowCount(0)
        for g in kept["legs"]:
            self.append(lab.LabLeg(g["lateral"], g["lateral_value"], g["axial"],
                                   g["axial_value"], g["steps"]))
        self._show_done(False)

    # ------------------------------------------------------------ the run
    def calculate(self) -> bool:
        got, refused = self._do("laboratory_run", **self.arguments())
        if refused:
            self.result = None
            self.status.setText(refused)
            self._show_done(False)
            return False
        self.result = got
        n = len(got["point"] or got["element"] or ())
        if got["identity"] is None:
            text = tr("%d states calculated.") % n
        elif got["good"]:
            text = tr("%d states calculated. Point and specimen agree: largest relative "
                      "difference %.3g (the bench is good below 1e-8).") % (n, got["identity"])
        else:
            text = tr("%d states calculated. Point and specimen DO NOT agree: largest relative "
                      "difference %.3g, above 1e-8: the bench is no good for this test.") \
                % (n, got["identity"])
        self.status.setText(text)
        self._show_done(True)
        return True

    def _show_done(self, done: Optional[bool] = None) -> None:
        if done is False:
            self.result = None
        on = self.result is not None
        why = tr("Calculate first.")
        for b in list(self.curve_buttons.values()) + [self.export_button]:
            b.setEnabled(on)
            b.setToolTip("" if on else why)

    def series(self, key: str) -> list:
        """[(label, xs, ys)] of a curve, each level a series, in the units
        of the model."""
        _k, _title, xc, yc = next(c for c in CURVES if c[0] == key)
        out = []
        for level, label in (("point", tr("Point")), ("element", tr("Specimen"))):
            rows = (self.result or {}).get(level) or []
            pts = [(r[xc], r[yc]) for r in rows if r[xc] is not None and r[yc] is not None]
            xs = [self._user(xc, x) for x, _y in pts]
            ys = [self._user(yc, y) for _x, y in pts]
            out.append((label, xs, ys))
        return [s for s in out if s[1]]

    def _user(self, column: str, value: float) -> float:
        return (units.to_user_value(self.model, value, Q.PRESSURE)
                if column in lab.STRESS_COLUMNS else value)

    def _axis(self, column: str) -> str:
        text = tr(COLUMN_NAMES[column])
        return f"{text} ({units.label(self.model, Q.PRESSURE)})" \
            if column in lab.STRESS_COLUMNS else text

    def chart(self, key: str):
        from ..charts import show_chart as show_xy_chart
        if self.result is None:
            return None
        _k, title, xc, yc = next(c for c in CURVES if c[0] == key)
        return show_xy_chart(self, tr(title), self.series(key), self._axis(xc), self._axis(yc),
                             marker="o")

    def export(self, path: Optional[str] = None) -> bool:
        if path is None:
            path = files.ask_save(self, tr("Export the Test"), tr("CSV table (*.csv)"))
        if not path:
            return False
        _got, refused = self._do("laboratory_run", path=path, overwrite=True, **self.arguments())
        if refused:
            self.status.setText(refused)
            return False
        self.status.setText(tr("Written: %s") % path)
        return True
