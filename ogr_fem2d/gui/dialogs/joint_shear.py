# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
Analysis > Joint Shear Test... (spec 042, D18): the direct shear of a joint
property, at a point and between two blocks (``model/joint_shear.py``;
``docs/motor/ensayos.md``). As the laboratory test of a material (spec 022,
D17): what decides the test is on view, Calculate is the operation
``joint_shear_run``, its answer says whether the two levels agree, the
curves open as charts that do not block and Export writes the table.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QSize
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFormLayout, QGroupBox,
                               QHBoxLayout, QHeaderView, QLabel, QPushButton, QSpinBox,
                               QTableWidget, QVBoxLayout)

from ogr_core.units import Quantity as Q
from ogr_ui.i18n import tr

from ...model import joint_shear as sh
from ...model import model as md
from .. import files, units
from .fields import DecimalBox, Number
from .frame import fit
from .laboratory import LEVELS

CONTROLS = ((sh.STRESS, "Stress (+ compression)"), (sh.OPENING, "Opening (+ opens)"))
#: the curves: (key, title, x column, y column)
CURVES = (("tau", "τ – slide", "d_s", "tau"), ("dn", "Opening – slide", "d_s", "d_n"),
          ("path", "τ – σn", "sigma_n", "tau"))
COLUMN_NAMES = {"d_s": "Slip d_s", "d_n": "Opening d_n", "tau": "τ", "sigma_n": "σn"}


class JointShearDialog(QDialog):
    """``do(op, **kwargs)`` gives (the result, None) or (None, the
    refusal's text); ``model`` is the project's model."""

    def __init__(self, model: md.Model, do: Callable, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Joint Shear Test"))
        self.model, self._do = model, do
        self.result: Optional[dict] = None
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.property = QComboBox()
        for p in model.joint_properties:
            self.property.addItem(p.name or p.id, p.id)
        form.addRow(tr("Joint property"), self.property)
        self.sigma0 = Number(model, 100.0, Q.PRESSURE, lo=0.0)
        form.addRow(tr("Normal stress it is first loaded to (+ compression)"), self.sigma0.box)
        self.level = QComboBox()
        for key, text in LEVELS:
            self.level.addItem(tr(text), key)
        form.addRow(tr("Level"), self.level)
        self.element = QComboBox()
        for key in ("T6", "T3"):
            self.element.addItem(key, key)
        form.addRow(tr("Element of the specimen"), self.element)
        lay.addLayout(form)
        legs = QGroupBox(tr("Legs (totals at the end of each leg)"))
        ll = QVBoxLayout(legs)
        length, pressure = units.label(model, Q.LENGTH), units.label(model, Q.PRESSURE)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([
            tr("Normal direction"), tr("Its target (%s or %s)") % (pressure, length),
            f"{tr('Slip d_s')} ({length})", tr("Steps")])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        ll.addWidget(self.table)
        row = QHBoxLayout()
        self.add_leg = QPushButton(tr("Add Leg"))
        self.add_leg.clicked.connect(self.add)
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
        self.calculate_button.setDefault(True)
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
        self.status = QLabel()
        self.status.setWordWrap(True)
        lay.addWidget(self.status)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.append(sh.ShearLeg(sh.STRESS, 100.0, 0.01))
        on = bool(model.joint_properties)
        self.calculate_button.setEnabled(on)
        first = tr("Define a joint property first: Properties > Joint Properties.")
        self.calculate_button.setToolTip("" if on else first)
        self.status.setText(tr("Define the legs and press Calculate.") if on else first)
        fit(self, QSize(700, 480))

    # ------------------------------------------------------------ the legs
    def append(self, leg: sh.ShearLeg) -> None:
        r = self.table.rowCount()
        self.table.insertRow(r)
        box = QComboBox()
        for key, text in CONTROLS:
            box.addItem(tr(text), key)
        box.setCurrentIndex(box.findData(leg.normal))
        self.table.setCellWidget(r, 0, box)
        q = Q.PRESSURE if leg.normal == sh.STRESS else Q.LENGTH
        for col, value, quantity in ((1, leg.normal_value, q), (2, leg.shear, Q.LENGTH)):
            number = DecimalBox()
            number.setDecimals(7)
            number.setRange(-1e12, 1e12)
            number.setValue(units.to_user_value(self.model, value, quantity))
            self.table.setCellWidget(r, col, number)
        steps = QSpinBox()
        steps.setRange(1, 10000)
        steps.setValue(leg.steps)
        self.table.setCellWidget(r, 3, steps)
        self._done(None)

    def add(self) -> None:
        """A leg that goes on from the last one."""
        got = self.legs()
        self.append(sh.ShearLeg(**got[-1]) if got else sh.ShearLeg(sh.STRESS, self._s0(), 0.01))

    def remove(self) -> None:
        r = self.table.currentRow()
        r = self.table.rowCount() - 1 if r < 0 else r
        if r >= 0:
            self.table.removeRow(r)
            self._done(None)

    def _s0(self) -> float:
        return self.sigma0.value() or 0.0

    def legs(self) -> list[dict]:
        """The legs of the table for the operation, in kPa and m."""
        out = []
        for r in range(self.table.rowCount()):
            control = self.table.cellWidget(r, 0).currentData()
            q = Q.PRESSURE if control == sh.STRESS else Q.LENGTH
            value = lambda col, kind: units.from_user_value(                # noqa: E731
                self.model, self.table.cellWidget(r, col).value(), kind)
            out.append({"normal": control, "normal_value": value(1, q),
                        "shear": value(2, Q.LENGTH), "steps": self.table.cellWidget(r, 3).value()})
        return out

    def arguments(self) -> dict:
        return dict(property=self.property.currentData(), sigma0=self._s0(), legs=self.legs(),
                    level=self.level.currentData(), element=self.element.currentData())

    # ------------------------------------------------------------ the run
    def calculate(self) -> bool:
        got, refused = self._do("joint_shear_run", **self.arguments())
        self._done(None if refused else got)
        if refused:
            self.status.setText(refused)
            return False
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
        return True

    def _done(self, result: Optional[dict]) -> None:
        self.result = result
        on = result is not None
        for b in list(self.curve_buttons.values()) + [self.export_button]:
            b.setEnabled(on)
            b.setToolTip("" if on else tr("Calculate first."))

    def series(self, key: str) -> list:
        """[(label, xs, ys)] of a curve, a series per level, in the units of
        the model."""
        _k, _title, xc, yc = next(c for c in CURVES if c[0] == key)
        out = []
        for level, label in (("point", tr("Point")), ("element", tr("Specimen"))):
            got = (self.result or {}).get(level) or []
            if got:
                out.append((label, *([units.to_user_value(self.model, r[c], sh.QUANTITIES[c])
                                      for r in got] for c in (xc, yc))))
        return out

    def _axis(self, column: str) -> str:
        return f"{tr(COLUMN_NAMES[column])} ({units.label(self.model, sh.QUANTITIES[column])})"

    def chart(self, key: str):
        from ..charts import show_chart
        if self.result is None:
            return None
        _k, title, xc, yc = next(c for c in CURVES if c[0] == key)
        return show_chart(self, tr(title), self.series(key), self._axis(xc), self._axis(yc),
                          marker="o")

    def export(self, path: Optional[str] = None) -> bool:
        if path is None:
            path = files.ask_save(self, tr("Export the Test"), tr("CSV table (*.csv)"))
        if not path:
            return False
        _got, refused = self._do("joint_shear_run", path=path, overwrite=True, **self.arguments())
        self.status.setText(refused or tr("Written: %s") % path)
        return not refused
