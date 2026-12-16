# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The display options (spec 037, D15) and the limits to zoom to (D16), as
dialogs. The options are those of ``gui.display``; the limits are four
numbers in the units shown.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from PySide6.QtWidgets import (QCheckBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout,
                               QGroupBox, QPushButton, QSpinBox, QVBoxLayout)
from ogr_ui.i18n import tr

from .. import display as dsp
from .boundary_edit import ValuesDialog


class DisplayOptionsDialog(QDialog):
    """What the canvases draw, and how; kept on this machine."""

    def __init__(self, options: dsp.DisplayOptions, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Display Options"))
        lay = QVBoxLayout(self)
        group = QGroupBox(tr("Drawn on the canvas"))
        box = QVBoxLayout(group)
        self.boxes: dict[str, QCheckBox] = {}
        for key, text in dsp.LAYER_TEXT:
            check = QCheckBox(tr(text))
            self.boxes[key] = check
            box.addWidget(check)
        lay.addWidget(group)
        form = QFormLayout()
        self.arrow_scale = QDoubleSpinBox()
        self.arrow_scale.setRange(*dsp.ARROW_SCALE)
        self.arrow_scale.setSingleStep(0.25)
        self.arrow_scale.setDecimals(2)
        form.addRow(tr("Size of the arrows of the loads (times)"), self.arrow_scale)
        self.decimals = QSpinBox()
        self.decimals.setRange(*dsp.DECIMALS)
        form.addRow(tr("Decimals of the coordinates"), self.decimals)
        lay.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        defaults = QPushButton(tr("Defaults"))
        buttons.addButton(defaults, QDialogButtonBox.ButtonRole.ResetRole)
        defaults.clicked.connect(lambda: self.set_options(dsp.DisplayOptions()))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.set_options(options)

    def set_options(self, options: dsp.DisplayOptions) -> None:
        for key, check in self.boxes.items():
            check.setChecked(getattr(options, key))
        self.arrow_scale.setValue(options.arrow_scale)
        self.decimals.setValue(options.decimals)

    def options(self) -> dsp.DisplayOptions:
        return dsp.DisplayOptions(**{k: c.isChecked() for k, c in self.boxes.items()},
                                  arrow_scale=float(self.arrow_scale.value()),
                                  decimals=int(self.decimals.value()))


class LimitsDialog(ValuesDialog):
    """The rectangle to show, in the units shown (D16)."""

    def __init__(self, box, length: str = "m", parent=None):
        super().__init__(tr("Zoom to Limits"), tr("The rectangle to fit in the view."),
                         (("x0", tr("X min (%s)") % length, box[0]),
                          ("y0", tr("Y min (%s)") % length, box[1]),
                          ("x1", tr("X max (%s)") % length, box[2]),
                          ("y1", tr("Y max (%s)") % length, box[3])), parent)

    def check(self, values: dict) -> str:
        if values["x1"] <= values["x0"] or values["y1"] <= values["y0"]:
            return tr("The maximum must be greater than the minimum.")
        return ""


class DeformationScaleDialog(QDialog):
    """The factor of the deformed shape (spec 037, D12): automatic (the
    largest displacement drawn as 5 % of the mesh) or the one typed."""

    def __init__(self, scale, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Deformation Scale"))
        lay = QVBoxLayout(self)
        self.automatic = QCheckBox(tr("Automatic: the largest displacement drawn as 5 % of the "
                                      "model"))
        self.automatic.setChecked(scale is None)
        lay.addWidget(self.automatic)
        form = QFormLayout()
        self.factor = QDoubleSpinBox()
        self.factor.setRange(0.0, 1.0e9)
        self.factor.setDecimals(3)
        self.factor.setValue(1.0 if scale is None else float(scale))
        self.factor.setEnabled(scale is not None)
        self.automatic.toggled.connect(lambda on: self.factor.setEnabled(not on))
        form.addRow(tr("Displacements drawn times"), self.factor)
        lay.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def scale(self):
        return None if self.automatic.isChecked() else float(self.factor.value())


class ReferenceStageDialog(QDialog):
    """The stage whose values are taken from those shown (spec 037, D14)."""

    def __init__(self, stages, current, parent=None):
        from PySide6.QtWidgets import QComboBox
        super().__init__(parent)
        self.setWindowTitle(tr("Reference Stage"))
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.combo = QComboBox()
        self.combo.addItem(tr("None: the values of the stage"), None)
        for sid, name in stages:
            self.combo.addItem(name, sid)
        k = self.combo.findData(current)
        self.combo.setCurrentIndex(max(k, 0))
        form.addRow(tr("Less the values of"), self.combo)
        lay.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def stage(self):
        return self.combo.currentData()
