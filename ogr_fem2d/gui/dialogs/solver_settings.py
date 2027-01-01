# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The calculation settings (spec 007, T14; D9; the guide, §2, §8, §10): how
every stage of the model is solved, the same for all its stages.

* **convergence**: the tolerance (the norm of the unbalanced force over that
  of the stage's load, a number without unit; de Souza Neto et al. 2008,
  Eq. 4.77), the iterations allowed in one increment, and the line search
  of Crisfield (1991), §9.2;
* **the steps of a stage**, one of three (D3): that many equal ones; the
  load factors given (de Souza Neto et al. 2008, §5.4.1); or the automatic
  size of Crisfield (1991), Eq. (9.40), with its desired iterations and its
  first, largest and smallest increment, which have **no default**: empty
  fields are said, not filled in (guide §10). And how many times an
  increment that fails is cut in two, in the whole stage (§5.4.3).

What it shows comes from the model; the program's defaults (those of the
engine, ``model.SolverSettings``, from the study of spec 007) are written in
the dialog and put back by a button. What it gives (``changes``) is the
arguments of ONE ``analysis_configure``, only what the user changed (one
step to undo); a value not touched goes back as it was. A refusal is said
in the dialog, which stays open.

Every one of these settings moves the number once a material yields; in a
model whose materials are all elastic none does, and every stage is solved
in one step whatever the steps say. The dialog says so, and the results
carry what the engine was given (rule 12).

**Processors to use** (spec 009, D18): the share of the computer's logical
processors the trials of the strength reduction may use, 50 % by default,
with how many that is on this computer by the core's rule
(``ogr_core.processes.workers_for_share``). It changes no number, and the
dialog says so.

**Non-associated flow** (spec 011, H1; D14, D17, D18): the regularized path
of a stage with a material of psi < phi that does not converge, on by
default, with its kappa and the relaxations allowed, the defaults of the
study of spec 011 (G3). It moves the number of such a stage, and the
results say it.

**Consolidation** (spec 019, D4): theta of the scheme in time of a
consolidation, 1/2 to 1, 1 (backward Euler) by default. It moves the number
of a consolidation only, and the results say it.

Author: Samuel Sáez López
"""
from __future__ import annotations

import os
from typing import Callable, Optional

from ogr_core.processes import workers_for_share

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QGridLayout,
                               QGroupBox, QLabel, QLineEdit, QPushButton, QRadioButton, QSpinBox,
                               QVBoxLayout)

from ogr_ui.i18n import tr

from ...model import model as md
from ...model.ogr_file import AUTOMATIC
from .coordinates import TableError, read_number
from .fields import DecimalBox
from .frame import fit


def _note(text: str) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    return label


def shown(value: float) -> str:
    """A number as the dialog writes it: the shortest text that reads back
    to the same number, with a point."""
    return repr(float(value))


class SolverSettingsDialog(QDialog):
    """``apply(kwargs)`` does ``analysis_configure`` and gives the refusal's
    text, or None; the dialog closes only when there is none."""

    def __init__(self, m: md.Model, apply: Callable[[dict], Optional[str]], parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Calculation Settings"))
        self.model, self._apply = m, apply
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr("How every stage of the model is solved. These settings change "
                               "the result once a material yields, and go with it.")))

        # ---- convergence
        box = QGroupBox(tr("Convergence"))
        form = QFormLayout(box)
        self.tolerance = QLineEdit()
        form.addRow(tr("Tolerance"), self.tolerance)
        form.addRow("", _note(tr("The unbalanced force over the load of the stage (no unit).")))
        self.max_iterations = QSpinBox()
        self.max_iterations.setRange(1, 100_000)
        form.addRow(tr("Iterations allowed in one increment"), self.max_iterations)
        self.line_search = QCheckBox(tr("Line search (Crisfield 1991)"))
        form.addRow("", self.line_search)
        lay.addWidget(box)

        # ---- the steps
        box = QGroupBox(tr("Steps of a stage"))
        grid = QGridLayout(box)
        self.by_steps = QRadioButton(tr("Equal steps"))
        self.steps = QSpinBox()
        self.steps.setRange(1, 1_000_000)
        grid.addWidget(self.by_steps, 0, 0)
        grid.addWidget(self.steps, 0, 1)
        self.by_factors = QRadioButton(tr("Load factors"))
        self.factors = QLineEdit()
        self.factors.setPlaceholderText(tr("(to be given)"))
        grid.addWidget(self.by_factors, 1, 0)
        grid.addWidget(self.factors, 1, 1)
        grid.addWidget(_note(tr("Increasing, between 0 and 1, the last one 1, with spaces "
                                "between them: 0.25 0.5 1")), 2, 1)
        self.by_automatic = QRadioButton(tr("Automatic size (Crisfield 1991)"))
        grid.addWidget(self.by_automatic, 3, 0, Qt.AlignmentFlag.AlignTop)
        self.automatic_box = QGroupBox()
        af = QFormLayout(self.automatic_box)
        self.desired = self._fraction(1000.0, 1, tr("(to be given)"))
        self.first = self._fraction(1.0, 6, tr("(to be given)"))
        self.largest = self._fraction(1.0, 6, tr("(to be given)"))
        self.smallest = self._fraction(1.0, 6, tr("(none)"))
        af.addRow(tr("Iterations desired in an increment"), self.desired)
        af.addRow(tr("First increment"), self.first)
        af.addRow(tr("Largest increment"), self.largest)
        af.addRow(tr("Smallest increment"), self.smallest)
        af.addRow(_note(tr("The increments, as fractions of the load of the stage. Each one is "
                           "sized by the iterations the one before took.")))
        grid.addWidget(self.automatic_box, 3, 1)
        self.max_cuts = QSpinBox()
        self.max_cuts.setRange(0, 1000)
        grid.addWidget(QLabel(tr("Cuts allowed in a stage")), 4, 0)
        grid.addWidget(self.max_cuts, 4, 1)
        for field, named in ((self.steps, self.by_steps.text()),
                             (self.factors, self.by_factors.text()),
                             (self.max_cuts, tr("Cuts allowed in a stage"))):
            field.setAccessibleName(named)
        grid.addWidget(_note(tr("An increment that does not converge is cut in two, this many "
                                "times at most in the whole stage.")), 5, 1)
        lay.addWidget(box)

        # ---- the processors (spec 009, D18)
        box = QGroupBox(tr("Processors"))
        pf = QFormLayout(box)
        self.cpu_percent = QSpinBox()
        self.cpu_percent.setRange(1, 100)
        self.cpu_percent.setSuffix(" %")
        pf.addRow(tr("Processors to use"), self.cpu_percent)
        self.cpu_count = QLabel("")
        pf.addRow("", self.cpu_count)
        pf.addRow("", _note(tr("The trials of the strength reduction run at once in that many "
                               "processes. It changes no number, only the time.")))
        self.cpu_percent.valueChanged.connect(self._show_cpus)
        lay.addWidget(box)

        # ---- the regularized path (spec 011)
        box = QGroupBox(tr("Non-associated flow (psi < phi)"))
        rf = QFormLayout(box)
        self.regularized = QCheckBox(tr("Regularized path when a stage does not converge"))
        rf.addRow("", self.regularized)
        self.regularized_kappa = DecimalBox()
        self.regularized_kappa.setDecimals(3)
        self.regularized_kappa.setRange(0.001, 1000.0)
        self.regularized_kappa.setSingleStep(0.25)
        rf.addRow(tr("Viscous term over its threshold (kappa)"), self.regularized_kappa)
        self.regularized_relaxations = QSpinBox()
        self.regularized_relaxations.setRange(1, 1_000_000)
        rf.addRow(tr("Relaxations allowed"), self.regularized_relaxations)
        rf.addRow("", _note(tr("A stage with a material of psi < phi that does not converge is "
                               "solved again with a viscous term in its return, relaxed with the "
                               "load held and closed without it. A stage above the collapse load "
                               "still does not converge.")))
        self.regularized.toggled.connect(self._show_path)
        lay.addWidget(box)

        # ---- the consolidation (spec 019, D4)
        box = QGroupBox(tr("Consolidation"))
        cf = QFormLayout(box)
        self.theta = DecimalBox()
        self.theta.setDecimals(3)
        self.theta.setRange(0.5, 1.0)
        self.theta.setSingleStep(0.05)
        cf.addRow(tr("Theta of the scheme in time (1/2 to 1)"), self.theta)
        cf.addRow("", _note(tr("1 is backward Euler, the default: it does not oscillate in a "
                               "short first step. The steps of a consolidation are its steps "
                               "of time, even when every material is elastic.")))
        lay.addWidget(box)

        self.elastic_note = _note(tr("In a model whose materials are all elastic, every stage is "
                                     "solved in one step and none of these settings changes the "
                                     "result."))
        lay.addWidget(self.elastic_note)
        d = md.SolverSettings()
        self.defaults_note = _note(
            tr("Defaults of the program: tolerance %s, %d iterations, %d equal steps, %d cuts, "
               "line search %s.") % (shown(d.tolerance), d.max_iterations, d.steps, d.max_cuts,
                                     tr("on") if d.line_search else tr("off"))
            + " " + tr("Regularized path %s, kappa %s, %d relaxations.")
            % (tr("on") if d.regularized else tr("off"), shown(d.regularized_kappa),
               d.regularized_relaxations))
        lay.addWidget(self.defaults_note)

        self.error = QLabel("")
        self.error.setWordWrap(True)
        lay.addWidget(self.error)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("Apply"))
        self.defaults_button = QPushButton(tr("Restore Defaults"))
        self.defaults_button.setToolTip(tr("Writes the defaults of the program in the dialog; "
                                           "Apply puts them in the model."))
        buttons.addButton(self.defaults_button, QDialogButtonBox.ButtonRole.ResetRole)
        self.defaults_button.clicked.connect(lambda: self.show_settings(md.SolverSettings()))
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        for radio in (self.by_steps, self.by_factors, self.by_automatic):
            radio.toggled.connect(self._show_mode)
        self.show_settings(m.solver)
        fit(self, QSize(560, 600))

    # ------------------------------------------------------------ pieces
    @staticmethod
    def _fraction(top: float, decimals: int, none_text: str) -> DecimalBox:
        """A number that may be missing: its box says so at 0."""
        box = DecimalBox()
        box.setDecimals(decimals)
        box.setRange(0.0, top)
        box.setSingleStep(1.0 if top > 1.0 else 0.01)
        box.setSpecialValueText(none_text)
        return box

    def show_settings(self, s: md.SolverSettings) -> None:
        """Write ``s`` in the dialog (the model's, or the defaults)."""
        self.tolerance.setText(shown(s.tolerance))
        self.max_iterations.setValue(s.max_iterations)
        self.line_search.setChecked(s.line_search)
        self.steps.setValue(s.steps)
        self.factors.setText("" if s.factors is None else " ".join(shown(f) for f in s.factors))
        boxes = (self.desired, self.first, self.largest, self.smallest)
        for box, value in zip(boxes, s.automatic or (0.0,) * 4):
            box.setValue(value)
        self.max_cuts.setValue(s.max_cuts)
        self.cpu_percent.setValue(s.cpu_percent)
        self._show_cpus()
        self.regularized.setChecked(s.regularized)
        self.regularized_kappa.setValue(s.regularized_kappa)
        self.regularized_relaxations.setValue(s.regularized_relaxations)
        self.theta.setValue(s.theta)
        self._show_path()
        {"equal": self.by_steps, "factors": self.by_factors,
         "automatic": self.by_automatic}[s.mode].setChecked(True)
        #: what was written, to give back untouched what the user did not touch
        self._written = (s, self.tolerance.text(), self.factors.text(),
                         tuple(box.value() for box in boxes))
        self._show_mode()

    def _show_cpus(self) -> None:
        """How many processes the share is on this computer (the core's
        rule)."""
        total = os.cpu_count() or 1
        self.cpu_count.setText(tr("On this computer: %d of %d")
                               % (workers_for_share(self.cpu_percent.value(), total), total))

    def _show_path(self) -> None:
        on = self.regularized.isChecked()
        self.regularized_kappa.setEnabled(on)
        self.regularized_relaxations.setEnabled(on)

    def _show_mode(self) -> None:
        self.steps.setEnabled(self.by_steps.isChecked())
        self.factors.setEnabled(self.by_factors.isChecked())
        self.automatic_box.setEnabled(self.by_automatic.isChecked())

    def mode(self) -> str:
        return "factors" if self.by_factors.isChecked() else (
            "automatic" if self.by_automatic.isChecked() else "equal")

    # ------------------------------------------------------------ what it gives
    def settings(self) -> md.SolverSettings:
        """What the dialog says, as settings; TableError with what is not a
        number or is still to be given."""
        was, tolerance_text, factors_text, automatic_values = self._written
        if self.tolerance.text() == tolerance_text:
            tolerance = was.tolerance
        else:
            try:
                tolerance = read_number(self.tolerance.text())
            except TableError:
                raise TableError(tr("The tolerance must be a number, as 1e-7.")) from None
        factors = automatic = None
        mode = self.mode()
        if mode == "factors":
            if self.factors.text() == factors_text and was.factors is not None:
                factors = was.factors
            else:
                try:
                    factors = tuple(read_number(t) for t in self.factors.text().split())
                except TableError:
                    raise TableError(tr("The load factors must be numbers with spaces between "
                                        "them, as 0.25 0.5 1.")) from None
                if not factors:
                    raise TableError(tr("The load factors are still to be given."))
        elif mode == "automatic":
            values = tuple(box.value() for box in (self.desired, self.first, self.largest,
                                                   self.smallest))
            if values == automatic_values and was.automatic is not None:
                automatic = was.automatic
            elif 0.0 in values[:3]:
                raise TableError(tr("The automatic size needs its desired iterations and its "
                                    "first and largest increments."))
            else:
                automatic = values
        return md.SolverSettings(tolerance, self.max_iterations.value(), self.max_cuts.value(),
                                 self.steps.value() if mode == "equal" else was.steps,
                                 factors, automatic, self.line_search.isChecked(),
                                 self.cpu_percent.value(), self.regularized.isChecked(),
                                 (was.regularized_kappa
                                  if self.regularized_kappa.value() == round(was.regularized_kappa, 3)
                                  else self.regularized_kappa.value()),
                                 self.regularized_relaxations.value(),
                                 was.theta if self.theta.value() == round(was.theta, 3)
                                 else self.theta.value())

    def changes(self) -> dict:
        """The arguments of ``analysis_configure`` that the user changed."""
        was, now = self.model.solver, self.settings()
        out = {k: getattr(now, k) for k in ("tolerance", "max_iterations", "max_cuts",
                                            "line_search", "cpu_percent", "regularized",
                                            "regularized_kappa", "regularized_relaxations",
                                            "theta")
               if getattr(now, k) != getattr(was, k)}
        if (now.mode, now.steps, now.factors, now.automatic) != (was.mode, was.steps, was.factors,
                                                                was.automatic):
            if now.mode == "factors":
                out["factors"] = list(now.factors)
            elif now.mode == "automatic":
                out["automatic"] = dict(zip(AUTOMATIC, now.automatic))
            else:
                out["steps"] = now.steps
        return out

    def _accept(self) -> None:
        try:
            changes = self.changes()
        except TableError as err:
            self.error.setText(str(err))
            return
        refused = self._apply(changes) if changes else None
        if refused:
            self.error.setText(refused)
            return
        self.accept()
