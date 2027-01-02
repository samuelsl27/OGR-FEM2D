# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The probabilistic analysis (spec 027, T8; D1, D3, D4, D9, D11, D13-D15; the
guide, §2, §8, §10, §11): Statistics > Probabilistic Settings and Statistics
> Random Variables.

* **The settings** (``StatisticsSettingsDialog``): whether it is done when
  computing (not until the model has a random variable: the check box says
  so); the method, one of four, each with what it reads; the samples and
  the seed of Monte Carlo and the Latin hypercube, the points of the
  sensitivity, each only where its method reads it (the others disabled
  with why); **how many calculations** they make, after the base, and the
  warning above 200 (D14); the program's defaults written and put back by
  a button. What it gives (``changes``) is the arguments of ONE
  ``statistics_configure``, only what the user changed (one step to undo).
* **The random variables** (``RandomVariablesDialog``): a table, one row per
  variable: the object and its parameter, **its mean, the model's value**
  (not edited here, D4), the distribution, the standard deviation and the
  relative minimum and maximum (distances below and above the mean), in the
  model's units, and the correlation with another parameter of the same
  object. A parameter of those the model offers (D3) is added with a
  deviation of a tenth of its mean and the limits at three deviations (the
  three-sigma rule): written in the row and said, to be changed; Apply
  gives every row changed to ``random_variable_set``, Delete takes the row
  chosen away (``random_variable_delete``). A refusal is said in the dialog,
  which stays open.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QSize
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
                               QGroupBox, QHBoxLayout, QHeaderView, QLabel, QPushButton,
                               QRadioButton, QSpinBox, QTableWidget, QTableWidgetItem,
                               QVBoxLayout)

from ogr_core.units import Quantity as Q
from ogr_ui.i18n import tr

from ...model import model as md
from ...model import statistics as stx
from .. import units
from .fields import DecimalBox
from .frame import fit

#: the methods, their name and what each one reads (D1, D8, D9)
METHODS = (
    (md.POINT_ESTIMATE, "Point estimates (Rosenblueth)",
     "Two points per variable, mean - sigma and mean + sigma: 2^n calculations. It reads the "
     "standard deviation only, and takes independent variables."),
    (md.MONTE_CARLO, "Monte Carlo",
     "Samples drawn from each distribution, truncated by the relative limits; the seed makes "
     "them the same every time."),
    (md.LATIN_HYPERCUBE, "Latin hypercube",
     "As Monte Carlo, each variable's range in equal strata, one sample in each: smoother "
     "with fewer samples."),
    (md.SENSITIVITY, "Sensitivity",
     "Every variable alone from its minimum to its maximum, the others at their means: the "
     "curve of the factor and of the largest displacement."),
)
METHOD_NAMES = {k: name for k, name, _ in METHODS}
DISTRIBUTION_NAMES = {"normal": "Normal", "uniform": "Uniform", "triangular": "Triangular",
                      "beta": "Beta", "exponential": "Exponential", "lognormal": "Lognormal",
                      "gamma": "Gamma"}
#: the unit of each parameter (shown in the model's units; the rest are stresses)
_ANGLES = {"phi", "psi", "residual_phi", "phi_r", "max_angle", "angle", "aniso_angle", "sh_phi",
           "sh_psi", "dc_dphi"}
_PLAIN = {"nu", "k", "kz", "mb", "s", "a", "gsi", "mi", "disturbance", "mg", "residual_mb",
          "residual_s", "residual_a", "residual_gsi", "pc_a", "pc_b", "pc_dilation", "dc_k",
          "dc_kur", "dc_n", "dc_rf", "dc_m", "dc_kb", "cc_m", "cc_lambda", "cc_kappa", "cc_n",
          "cc_ocr", "cc_g_ratio", "hs_m", "hs_rf", "hs_k0", "hs_ocr", "hs_alpha", "hs_kskc", "nu12", "nu13",
          "nu23", "jrc", "sh_ef", "sh_ec"}
COLUMNS = ("Random variable", "Mean (the model's)", "Distribution", "Standard deviation",
           "Relative minimum", "Relative maximum", "Correlated with", "Correlation")


#: the names of the parameters most often random (the others by their key)
PARAMETER_NAMES = {
    "E": "Young's modulus E", "nu": "Poisson's ratio ν", "unit_weight": "Unit weight γ",
    "k": "K (in plane)", "kz": "Kz (out of plane)", "cohesion": "Cohesion c",
    "phi": "Friction angle φ", "psi": "Dilation angle ψ", "tension": "Tensile strength σt",
    "residual_cohesion": "Residual cohesion", "residual_phi": "Residual friction angle",
    "residual_tension": "Residual tensile strength", "sigma_1": "σ1 (major, in plane)",
    "sigma_3": "σ3 (minor, in plane)", "sigma_z": "σz (out of plane)",
    "angle": "Angle of σ1 from x", "kn": "Normal stiffness kn", "ks": "Shear stiffness ks",
    "jrc": "JRC", "jcs": "JCS", "phi_r": "Residual friction angle φr",
    "sigma_ci": "Uniaxial compressive strength σci", "gsi": "GSI", "mi": "mi",
    "disturbance": "Disturbance D",
}


def variable_label(m: md.Model, target: str, target_id: str, parameter: str) -> str:
    """The variable as the window names it: its object and its parameter."""
    if target == md.VARIABLE_MATERIAL:
        mat = m.material(target_id)
        obj = tr("Material %s") % ((mat.name or mat.id) if mat is not None else target_id)
    elif target == md.VARIABLE_JOINT:
        jp = m.joint_property(target_id)
        obj = tr("Joint property %s") % ((jp.name or jp.id) if jp is not None else target_id)
    elif target_id:
        obj = tr("Field stress, stratum %s") % target_id
    else:
        obj = tr("Field stress")
    name = PARAMETER_NAMES.get(parameter)
    return f"{obj}: " + (tr(name) if name else parameter)


def quantity_of(parameter: str) -> Q:
    if parameter in _ANGLES:
        return Q.ANGLE
    if parameter in _PLAIN:
        return Q.DIMENSIONLESS
    if parameter == "unit_weight":
        return Q.UNIT_WEIGHT
    if parameter in ("kn", "ks"):
        return Q.JOINT_STIFFNESS
    return Q.PRESSURE


def _note(text: str) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    return label


class StatisticsSettingsDialog(QDialog):
    """``apply(kwargs)`` does ``statistics_configure`` and gives the
    refusal's text, or None; the dialog closes only when there is none."""

    def __init__(self, m: md.Model, apply: Callable[[dict], Optional[str]], parent=None,
                 results_bytes: Optional[int] = None):
        super().__init__(parent)
        self.setWindowTitle(tr("Probabilistic Settings"))
        self.model, self._apply, self.results_bytes = m, apply, results_bytes
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr("The probabilistic analysis calculates the model again with its "
                               "random variables (Statistics > Random Variables) and gives the "
                               "mean and the standard deviation of every quantity and, with a "
                               "strength reduction, the probability of failure. The calculation "
                               "with the means is the one of always.")))
        self.active = QCheckBox(tr("Do the probabilistic analysis when computing"))
        lay.addWidget(self.active)
        box = QGroupBox(tr("Method"))
        form = QFormLayout(box)
        self.method_buttons: dict[str, QRadioButton] = {}
        for key, name, what in METHODS:
            b = QRadioButton(tr(name))
            b.setToolTip(tr(what))
            self.method_buttons[key] = b
            form.addRow(b)
            form.addRow("", _note(tr(what)))
        lay.addWidget(box)
        box = QGroupBox(tr("Samples"))
        form = QFormLayout(box)
        self.samples = QSpinBox()
        self.samples.setRange(stx.MIN_SAMPLES, stx.MAX_SAMPLES)
        self.seed = QSpinBox()
        self.seed.setRange(0, 2 ** 31 - 1)
        self.points = QSpinBox()
        self.points.setRange(stx.MIN_POINTS, stx.MAX_POINTS)
        form.addRow(tr("Samples (Monte Carlo, Latin hypercube)"), self.samples)
        form.addRow(tr("Seed of the generator"), self.seed)
        form.addRow(tr("Points per variable (sensitivity)"), self.points)
        lay.addWidget(box)
        # the samples kept (spec 027, D33)
        self.keep = QCheckBox(tr("Keep every sample (its results, to open it in Interpret)"))
        lay.addWidget(self.keep)
        self.size = _note("")
        lay.addWidget(self.size)
        self.count = QLabel()
        self.warning = _note("")
        self.warning.setStyleSheet("QLabel { color: #8a4b00; }")
        lay.addWidget(self.count)
        lay.addWidget(self.warning)
        d = md.Statistics()
        lay.addWidget(_note(tr("Defaults of the program: %s, %d samples, seed %d, %d points.")
                            % (tr(METHOD_NAMES[d.method]), d.samples, d.seed, d.points)))
        self.error = _note("")
        lay.addWidget(self.error)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("Apply"))
        self.defaults_button = QPushButton(tr("Restore Defaults"))
        self.defaults_button.setToolTip(tr("Writes the defaults of the program in the dialog; "
                                           "Apply puts them in the model."))
        buttons.addButton(self.defaults_button, QDialogButtonBox.ButtonRole.ResetRole)
        self.defaults_button.clicked.connect(lambda: self.show_settings(
            replace_settings(md.Statistics(), active=self.active.isChecked())))
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        for b in self.method_buttons.values():
            b.toggled.connect(self._show_method)
        for box_ in (self.samples, self.points):
            box_.valueChanged.connect(self._show_method)
        self.active.toggled.connect(self._show_method)
        self.keep.toggled.connect(self._show_method)
        self.show_settings(m.statistics)
        if not m.statistics.variables:
            self.active.setEnabled(m.statistics.active)
            self.active.setToolTip(tr("The model has no random variable yet: Statistics > "
                                      "Random Variables."))
        fit(self, QSize(560, 640))

    def method(self) -> str:
        return next(k for k, b in self.method_buttons.items() if b.isChecked())

    def show_settings(self, s: md.Statistics) -> None:
        # the method first: each change calls _show_method, which needs one checked
        self.method_buttons.get(s.method, self.method_buttons[md.LATIN_HYPERCUBE]).setChecked(True)
        self.active.setChecked(s.active)
        self.samples.setValue(s.samples)
        self.seed.setValue(s.seed)
        self.points.setValue(s.points)
        self.keep.setChecked(s.keep_samples)
        self._show_method()

    def settings(self) -> md.Statistics:
        return md.Statistics(self.active.isChecked(), self.method(), self.samples.value(),
                             self.seed.value(), self.points.value(),
                             self.model.statistics.variables, self.keep.isChecked())

    def calculations(self) -> int:
        from dataclasses import replace
        return stx.calculations(replace(self.model, statistics=self.settings()))

    def _show_method(self) -> None:
        method = self.method()
        sampled = method in (md.MONTE_CARLO, md.LATIN_HYPERCUBE)
        for w, on, why in ((self.samples, sampled, tr("Only Monte Carlo and the Latin "
                                                      "hypercube draw samples.")),
                           (self.seed, sampled, tr("Only Monte Carlo and the Latin hypercube "
                                                   "use the generator.")),
                           (self.points, method == md.SENSITIVITY,
                            tr("Only the sensitivity sweeps the variables."))):
            w.setEnabled(on)
            w.setToolTip("" if on else why)
        n = self.calculations()
        self.count.setText(tr("Calculations after the base: %d (%d random variables).")
                           % (n, len(self.model.statistics.variables)))
        self.warning.setText(tr("More than %d calculations: each takes about the time of the "
                                "calculation with the means, divided among the processes of "
                                "Analysis > Calculation Settings.") % stx.WARN_CALCULATIONS
                             if n > stx.WARN_CALCULATIONS else "")
        if not self.keep.isChecked():
            self.size.setText("")
        elif self.results_bytes is None:
            self.size.setText(tr("Each sample takes about what the results of a calculation "
                                 "take on disk; compute once to know how much."))
        else:
            self.size.setText(tr("The samples would take about %s MB on disk (%d of the "
                                 "results, %s MB each).") % (
                units.number(self.results_bytes * n / 1e6), n,
                units.number(self.results_bytes / 1e6)))

    def changes(self) -> dict:
        was, now = self.model.statistics, self.settings()
        return {k: getattr(now, k) for k in ("active", "method", "samples", "seed", "points",
                                             "keep_samples")
                if getattr(now, k) != getattr(was, k)}

    def _accept(self) -> None:
        changes = self.changes()
        refused = self._apply(changes) if changes else None
        if refused:
            self.error.setText(refused)
            return
        self.accept()


def replace_settings(s: md.Statistics, **kw) -> md.Statistics:
    from dataclasses import replace
    return replace(s, **kw)


class RandomVariablesDialog(QDialog):
    """The random variables (the module's notes). ``model()`` gives the
    session's model now; ``said(op, **kw)`` does an operation and gives
    (its result, None) or (None, the refusal's text)."""

    def __init__(self, model: Callable[[], md.Model], said, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Random Variables"))
        self._model, self._said = model, said
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr("The mean of every random variable is the model's value "
                               "(Properties, Loading > Field Stress): it is not edited here. The "
                               "relative minimum and maximum are distances below and above the "
                               "mean. The point estimates read the standard deviation only; the "
                               "sensitivity sweeps from the minimum to the maximum.")))
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels([tr(c) for c in COLUMNS])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        lay.addWidget(self.table, 1)
        row = QHBoxLayout()
        self.offered = QComboBox()
        self.add_button = QPushButton(tr("Add"))
        self.add_button.clicked.connect(self._add)
        self.delete_button = QPushButton(tr("Delete"))
        self.delete_button.clicked.connect(self._delete)
        row.addWidget(QLabel(tr("Parameter:")))
        self.offered.setAccessibleName(tr("Parameter:"))
        row.addWidget(self.offered, 1)
        row.addWidget(self.add_button)
        row.addWidget(self.delete_button)
        lay.addLayout(row)
        lay.addWidget(_note(tr("A parameter is added with a standard deviation of a tenth of its "
                               "mean and its limits at three deviations (the three-sigma rule): "
                               "change them to your data.")))
        self.problems = _note("")
        self.problems.setStyleSheet("QLabel { color: #8a4b00; }")
        lay.addWidget(self.problems)
        self.error = _note("")
        lay.addWidget(self.error)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Apply
                                   | QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Apply).setText(tr("Apply"))
        buttons.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(self.apply)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.rows: list[dict] = []
        self.fill()
        fit(self, QSize(980, 520))

    # ------------------------------------------------------------ the table
    def fill(self) -> None:
        got, _err = self._said("random_variable_list")
        m = self._model()
        self.listing = got or {"variables": [], "offered": [], "problems": []}
        variables = self.listing["variables"]
        self.table.setRowCount(len(variables))
        self.rows = []
        for r, v in enumerate(variables):
            q = quantity_of(v["parameter"])
            self.table.setItem(r, 0, QTableWidgetItem(variable_label(
                m, v["target"], v["target_id"], v["parameter"])))
            mean = QTableWidgetItem(self._shown(m, v["mean"], q))
            self.table.setItem(r, 1, mean)
            dist = QComboBox()
            for key, name in DISTRIBUTION_NAMES.items():
                dist.addItem(tr(name), key)
            dist.setCurrentIndex(max(dist.findData(v["distribution"]), 0))
            self.table.setCellWidget(r, 2, dist)
            boxes = []
            for c, key in ((3, "std_dev"), (4, "rel_min"), (5, "rel_max")):
                b = DecimalBox()
                b.setDecimals(6)
                b.setRange(0.0, 1e15)
                label = units.label(m, q)
                if label:
                    b.setSuffix(" " + label)
                b.setValue(units.to_user_value(m, v[key], q))
                self.table.setCellWidget(r, c, b)
                boxes.append(b)
            partner = QComboBox()
            partner.addItem(tr("None"), "")
            for w in variables:
                if (w["target"], w["target_id"]) == (v["target"], v["target_id"]) \
                        and w["parameter"] != v["parameter"]:
                    name = PARAMETER_NAMES.get(w["parameter"])
                    partner.addItem(tr(name) if name else w["parameter"], w["parameter"])
            partner.setCurrentIndex(max(partner.findData(v["correlated_with"] or ""), 0))
            self.table.setCellWidget(r, 6, partner)
            rho = DecimalBox()
            rho.setDecimals(3)
            rho.setRange(-1.0, 1.0)
            rho.setValue(v["correlation"])
            self.table.setCellWidget(r, 7, rho)
            self.rows.append({"variable": v, "q": q, "distribution": dist, "std_dev": boxes[0],
                              "rel_min": boxes[1], "rel_max": boxes[2], "partner": partner,
                              "rho": rho, "shown": [b.value() for b in boxes]})
        used = {(v["target"], v["target_id"], v["parameter"]) for v in variables}
        self.offered.clear()
        for o in self.listing["offered"]:
            if (o["target"], o["target_id"], o["parameter"]) not in used:
                self.offered.addItem(variable_label(m, o["target"], o["target_id"],
                                                    o["parameter"]), o)
        self.add_button.setEnabled(self.offered.count() > 0)
        self.add_button.setToolTip("" if self.offered.count() else tr(
            "Every parameter the model uses has its variable, or the model uses none yet."))
        self.delete_button.setEnabled(bool(variables))
        self.delete_button.setToolTip("" if variables else tr("There is no random variable."))
        problems = self.listing.get("problems") or []
        self.problems.setText("\n".join(f"{p['where']}: {p['why']}" for p in problems))

    @staticmethod
    def _shown(m, value, q) -> str:
        if value is None:
            return "-"
        label = units.label(m, q)
        return units.number(units.to_user_value(m, value, q)) + (f" {label}" if label else "")

    def row_changes(self, r: int) -> dict:
        """The arguments of ``random_variable_set`` that row ``r`` changes."""
        row, m = self.rows[r], self._model()
        v = row["variable"]
        out = {}
        dist = row["distribution"].currentData()
        if dist != v["distribution"]:
            out["distribution"] = dist
        for key, shown in zip(("std_dev", "rel_min", "rel_max"), row["shown"]):
            value = row[key].value()
            if value != shown:
                out[key] = units.from_user_value(m, value, row["q"])
        partner = row["partner"].currentData() or None
        if partner != v["correlated_with"]:
            if partner is None:
                out["uncorrelated"] = True
            else:
                out["correlated_with"] = partner
        if row["rho"].value() != v["correlation"] and partner is not None:
            out["correlation"] = row["rho"].value()
        return out

    def apply(self) -> Optional[str]:
        """Every row changed, to ``random_variable_set``; the first refusal's
        text, or None."""
        for r, row in enumerate(self.rows):
            changes = self.row_changes(r)
            if not changes:
                continue
            v = row["variable"]
            _got, err = self._said("random_variable_set", target=v["target"],
                                   target_id=v["target_id"], parameter=v["parameter"], **changes)
            if err:
                self.error.setText(err)
                return err
        self.error.setText("")
        self.fill()
        return None

    def _add(self) -> Optional[str]:
        o = self.offered.currentData()
        if o is None:
            return None
        sigma = abs(o["value"]) / 10.0 or 1.0
        _got, err = self._said("random_variable_set", target=o["target"],
                               target_id=o["target_id"], parameter=o["parameter"],
                               std_dev=sigma, rel_min=3.0 * sigma, rel_max=3.0 * sigma)
        self.error.setText(err or "")
        if not err:
            self.fill()
        return err

    def _delete(self) -> Optional[str]:
        rows = self.table.selectionModel().selectedRows()
        r = rows[0].row() if rows else self.table.currentRow()
        if not 0 <= r < len(self.rows):
            return None
        v = self.rows[r]["variable"]
        _got, err = self._said("random_variable_delete", target=v["target"],
                               target_id=v["target_id"], parameter=v["parameter"])
        self.error.setText(err or "")
        if not err:
            self.fill()
        return err
