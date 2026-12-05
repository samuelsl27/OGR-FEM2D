# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The strength reduction (spec 009, T15; RF-12; D1, D2, D4, D15; the guide,
§2, §8, §10): Analysis > Strength Reduction.

* **whether it is done**, and **on which stage**: the last by default (its
  trials solve it again from the end of the stage before, D4), or another;
* **how the factor is searched**, one of two: the search (from the first
  factor up by the step while the trials converge, then halving between the
  largest that converges and the smallest that does not, down to the
  tolerance, D1) or the sweep (from the first factor to the last by the
  step, D2); the limits of the factor and the trials allowed;
* what it reduces, said and not edited here: the materials marked (Define
  Materials, «Apply the strength reduction») and the areas.

What it shows comes from the model; the program's defaults (those of the
engine, ``strength_reduction.Settings``) are written in the dialog and put
back by a button. What it gives (``changes``) is the arguments of ONE
``ssr_configure``, only what the user changed (one step to undo). A refusal
is said in the dialog, which stays open. Every setting but whether it is
done and the stage decides only how the factor is bracketed; the tolerance
and the limits go with the result (rule 12).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QSize
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
                               QGroupBox, QLabel, QPushButton, QRadioButton, QSpinBox,
                               QVBoxLayout)

from ogr_ui.dialog_size import open_at_content_size
from ogr_ui.i18n import tr

from ...engine import strength_reduction as sr
from ...model import model as md
from .fields import DecimalBox

#: the numbers of the search, their label, decimals and range
NUMBERS = (("initial", "First factor", 4, 0.0001, 1000.0),
           ("step", "Step", 4, 0.0001, 1000.0),
           ("tolerance", "Tolerance of the factor", 5, 0.00001, 10.0),
           ("final", "Last factor of the sweep", 4, 0.0001, 1000.0),
           ("f_min", "Smallest factor", 4, 0.0001, 1000.0),
           ("f_max", "Largest factor", 4, 0.0001, 10000.0))


def _note(text: str) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    return label


class SsrSettingsDialog(QDialog):
    """``apply(kwargs)`` does ``ssr_configure`` and gives the refusal's
    text, or None; the dialog closes only when there is none."""

    def __init__(self, m: md.Model, apply: Callable[[dict], Optional[str]], parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Strength Reduction"))
        self.model, self._apply = m, apply
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr("The factor of safety by strength reduction: the largest factor F "
                               "that the strengths c / F, tan φ / F and tan ψ / F still carry, "
                               "where a trial that does not converge is a failure.")))

        self.active = QCheckBox(tr("Do the strength reduction when computing"))
        lay.addWidget(self.active)

        box = QGroupBox(tr("Stage"))
        form = QFormLayout(box)
        self.stage = QComboBox()
        last = m.stages[-1]
        self.stage.addItem(tr("The last stage (%s)") % (last.name or last.id), None)
        for s in m.stages:
            self.stage.addItem(s.name or s.id, s.id)
        form.addRow(tr("Stage of the SSR"), self.stage)
        form.addRow("", _note(tr("Every trial solves this stage again, with the strengths "
                                 "reduced, from the end of the stage before it.")))
        lay.addWidget(box)

        box = QGroupBox(tr("How the factor is searched"))
        form = QFormLayout(box)
        self.by_search = QRadioButton(tr("Search: up by the step, then halving"))
        self.by_sweep = QRadioButton(tr("Sweep: every factor from the first to the last"))
        form.addRow(self.by_search)
        form.addRow(self.by_sweep)
        self.numbers: dict[str, DecimalBox] = {}
        for name, text, decimals, lo, hi in NUMBERS:
            b = DecimalBox()
            b.setDecimals(decimals)
            b.setRange(lo, hi)
            self.numbers[name] = b
            form.addRow(tr(text), b)
        self.max_trials = QSpinBox()
        self.max_trials.setRange(1, 1000)
        form.addRow(tr("Trials allowed"), self.max_trials)
        lay.addWidget(box)

        marked = [x for x in m.materials if x.plastic and x.ssr]
        self.reduced_note = _note(
            tr("Materials reduced: %d of %d plastic (Properties > Define Materials). Areas: %d.")
            % (len(marked), sum(x.plastic for x in m.materials), len(m.ssr_areas)))
        lay.addWidget(self.reduced_note)
        d = md.SsrSettings()
        lay.addWidget(_note(tr("Defaults of the program: first factor %g, step %g, tolerance %g, "
                               "factors from %g to %g, %d trials.")
                            % (d.initial, d.step, d.tolerance, d.f_min, d.f_max, d.max_trials)))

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
        self.defaults_button.clicked.connect(
            lambda: self.show_settings(md.SsrSettings(active=self.active.isChecked(),
                                                      stage=self.stage.currentData())))
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        for w in (self.by_search, self.by_sweep, self.active):
            w.toggled.connect(self._show_mode)
        self.show_settings(m.ssr)
        open_at_content_size(self, QSize(520, 560))

    def show_settings(self, s: md.SsrSettings) -> None:
        """Write ``s`` in the dialog (the model's, or the defaults)."""
        self.active.setChecked(s.active)
        self.stage.setCurrentIndex(max(self.stage.findData(s.stage), 0) if s.stage else 0)
        (self.by_sweep if s.mode == sr.SWEEP else self.by_search).setChecked(True)
        for name, box in self.numbers.items():
            box.setValue(getattr(s, name))
        self.max_trials.setValue(s.max_trials)
        #: what was written, to give back untouched what the user did not touch
        self._written = {name: (box.value(), getattr(s, name))
                         for name, box in self.numbers.items()}
        self._show_mode()

    def _show_mode(self) -> None:
        on = self.active.isChecked()
        search = self.by_search.isChecked()
        for w in (self.stage, self.by_search, self.by_sweep, self.max_trials,
                  *self.numbers.values()):
            w.setEnabled(on)
        self.numbers["tolerance"].setEnabled(on and search)
        self.numbers["final"].setEnabled(on and not search)
        for name, why in (("tolerance", tr("Only the search halves the interval.")),
                          ("final", tr("Only the sweep has a last factor."))):
            box = self.numbers[name]
            box.setToolTip("" if box.isEnabled() or not on else why)

    def settings(self) -> md.SsrSettings:
        """What the dialog says, as settings; a value not touched as it was."""
        values = {}
        for name, box in self.numbers.items():
            shown, kept = self._written[name]
            values[name] = kept if box.value() == shown else box.value()
        return md.SsrSettings(self.active.isChecked(), self.stage.currentData(),
                              sr.SWEEP if self.by_sweep.isChecked() else sr.SEARCH,
                              max_trials=self.max_trials.value(), **values)

    def changes(self) -> dict:
        """The arguments of ``ssr_configure`` that the user changed."""
        was, now = self.model.ssr, self.settings()
        out = {k: getattr(now, k) for k in ("active", "mode", "initial", "step", "tolerance",
                                            "final", "f_min", "f_max", "max_trials")
               if getattr(now, k) != getattr(was, k)}
        if now.stage != was.stage:
            if now.stage is None:
                out["last_stage"] = True
            else:
                out["stage"] = now.stage
        return out

    def _accept(self) -> None:
        changes = self.changes()
        refused = self._apply(changes) if changes else None
        if refused:
            self.error.setText(refused)
            return
        self.accept()
