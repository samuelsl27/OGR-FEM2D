# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The dynamic analysis in the window (spec 028, T13; D3, D6-D18, D21-D24; the
guide, §2, §8, §10, §11): the dialogs of the Dynamic menu, every change an
operation (one step to undo each), its refusal said in the dialog, which
stays open.

* ``DynamicSettingsDialog``: the step of time (no default: said), Newmark's
  gamma and beta, the damping of Rayleigh (by its coefficients or by two
  frequencies and a ratio, each only where it is read), the mass, the
  gravity and the velocity of the start; the dynamic stages with their
  steps and the elements in the shortest wave (D24), written as they would
  be; the program's defaults by a button. It gives ONE
  ``dynamic_settings`` of what changed.
* ``DynamicStagesDialog``: a row per stage, dynamic or not, and the time of
  its end; ``stage_dynamic`` for each row changed.
* ``TimeFunctionsDialog``: the functions, a table of (t, value) or a
  harmonic one, a record read from a file (``time_function_import``, with
  what is irregular in it said), and its plot.
* ``DynamicLoadsDialog`` and ``DynamicBoundariesDialog``: a table of what
  there is, and a form to add one: its kind, its function, a stretch of a
  boundary (its start and its end chosen among its vertices) or a vertex,
  its components; Delete takes the row chosen away.
* ``HistoryPointsDialog``: the points, one by (x, y) or a line of 2 to 10.
* ``NaturalFrequenciesDialog``: the frequencies of a stage, their periods,
  the share of the mass of each mode and its damping ratio.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QSize
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
                               QFormLayout, QGroupBox, QHBoxLayout, QHeaderView, QLabel,
                               QLineEdit, QListWidget, QPlainTextEdit, QPushButton, QRadioButton,
                               QSpinBox, QTableWidget, QTableWidgetItem, QVBoxLayout)

from ogr_ui.dialog_size import open_at_content_size
from ogr_ui.i18n import tr

from ...model import dynamic as mdy
from ...model import model as md
from .. import units
from .fields import DecimalBox, KeptBox

#: the kinds of a dynamic load: its name and its magnitude (``units.measure``)
LOAD_NAMES = {md.DYN_FORCE: ("Force at a vertex", "force_rate"),
              md.DYN_TRACTION: ("Traction", "pressure"),
              md.DYN_DISPLACEMENT: ("Displacement imposed", "length"),
              md.DYN_VELOCITY: ("Velocity imposed", "speed"),
              md.DYN_ACCELERATION: ("Acceleration imposed", "acceleration"),
              md.DYN_WAVE_VELOCITY: ("Wave coming in, by its velocity", "speed"),
              md.DYN_WAVE_ACCELERATION: ("Wave coming in, by its acceleration",
                                         "acceleration")}
BOUNDARY_NAMES = {md.DYN_ABSORBING: "Absorbing", md.DYN_FREE_FIELD: "Free field",
                  md.DYN_TIED: "Tied laterals", md.DYN_NODE: "Spring, damper and mass at a vertex"}


def _note(text: str = "") -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    return label


def _box(value: float, low: float, high: float, decimals: int = 6, suffix: str = "") -> DecimalBox:
    b = DecimalBox()
    b.setDecimals(decimals)
    b.setRange(low, high)
    b.setValue(value)
    if suffix:
        b.setSuffix(" " + suffix)
    return b


def _buttons(dialog, apply, close_text: str = "Close") -> QDialogButtonBox:
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Apply
                               | QDialogButtonBox.StandardButton.Close)
    buttons.button(QDialogButtonBox.StandardButton.Apply).setText(tr("Apply"))
    buttons.button(QDialogButtonBox.StandardButton.Close).setText(tr(close_text))
    buttons.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(apply)
    buttons.rejected.connect(dialog.reject)
    return buttons


# -------------------------------------------------------------------- the settings
class DynamicSettingsDialog(QDialog):
    """``apply(kwargs)`` does ``dynamic_settings`` and gives the refusal's
    text, or None; the dialog closes only when there is none."""

    def __init__(self, m: md.Model, apply: Callable[[dict], Optional[str]], parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Dynamic Settings"))
        self.model, self._apply = m, apply
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr("A dynamic stage solves the motion with its inertia and its "
                               "damping, step by step in time (Dynamic > Dynamic Stages). What "
                               "is set here changes the result and goes with it.")))
        box = QGroupBox(tr("Time"))
        form = QFormLayout(box)
        self.step = _box(m.dynamics.time_step or 0.0, 0.0, 1e6, 8, "s")
        form.addRow(tr("Step of time"), self.step)
        form.addRow("", _note(tr("There is no default: it decides how well the waves and the "
                                 "vibrations are followed. A step that does not converge is "
                                 "halved.")))
        self.gamma = _box(m.dynamics.gamma, 0.0, 2.0, 4)
        self.beta = _box(m.dynamics.beta, 0.0, 2.0, 4)
        form.addRow(tr("Newmark's γ"), self.gamma)
        form.addRow(tr("Newmark's β"), self.beta)
        form.addRow("", _note(tr("γ = 1/2 and β = 1/4 (the mean acceleration) take nothing from "
                                 "any frequency; γ over 1/2 damps the high ones. Stable with 2β ≥ "
                                 "γ ≥ 1/2.")))
        lay.addWidget(box)
        box = QGroupBox(tr("Damping of Rayleigh, C = αM + βK"))
        form = QFormLayout(box)
        self.by_coefficients = QRadioButton(tr("By its coefficients"))
        self.by_frequencies = QRadioButton(tr("By the ratio at two frequencies"))
        self.alpha = _box(m.dynamics.alpha, 0.0, 1e6, 6, "1/s")
        self.beta_k = _box(m.dynamics.beta_k, 0.0, 1e6, 8, "s")
        self.f1 = _box(m.dynamics.f1, 0.0, 1e6, 4, "Hz")
        self.f2 = _box(m.dynamics.f2, 0.0, 1e6, 4, "Hz")
        self.ratio = _box(m.dynamics.ratio * 100.0, 0.0, 99.0, 3, "%")
        form.addRow(self.by_coefficients)
        form.addRow(tr("α"), self.alpha)
        form.addRow(tr("β"), self.beta_k)
        form.addRow(self.by_frequencies)
        form.addRow(tr("Frequency 1"), self.f1)
        form.addRow(tr("Frequency 2"), self.f2)
        form.addRow(tr("Damping ratio"), self.ratio)
        self.rayleigh_note = _note()
        form.addRow(self.rayleigh_note)
        lay.addWidget(box)
        box = QGroupBox(tr("Mass and start"))
        form = QFormLayout(box)
        self.lumped = QCheckBox(tr("Lumped mass (the consistent one when unmarked)"))
        self.gravity = KeptBox(m, m.dynamics.gravity, 0.0, 1000.0, 5, "acceleration")
        self.vx0 = KeptBox(m, m.dynamics.vx0, -1e6, 1e6, 6, "speed")
        self.vy0 = KeptBox(m, m.dynamics.vy0, -1e6, 1e6, 6, "speed")
        form.addRow(self.lumped)
        form.addRow(tr("Gravity that turns weight into mass"), self.gravity)
        form.addRow(tr("Initial velocity x"), self.vx0)
        form.addRow(tr("Initial velocity y"), self.vy0)
        lay.addWidget(box)
        self.stages_note = _note()
        lay.addWidget(self.stages_note)
        d = md.Dynamics()
        lay.addWidget(_note(tr("Defaults of the program: γ = %g, β = %g, no damping, consistent "
                               "mass, g = %s, at rest.") % (d.gamma, d.beta, " ".join(
                                   (units.number(d.gravity * units.measure(m, "acceleration")[0],
                                                 ".6g"), units.measure(m, "acceleration")[1])))))
        self.error = _note()
        self.error.setStyleSheet("QLabel { color: #8a4b00; }")
        lay.addWidget(self.error)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("Apply"))
        restore = QPushButton(tr("Restore Defaults"))
        restore.setToolTip(tr("Writes the defaults of the program in the dialog, but the step of "
                              "time; Apply puts them in the model."))
        restore.clicked.connect(self.restore)
        buttons.addButton(restore, QDialogButtonBox.ButtonRole.ResetRole)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        (self.by_frequencies if m.dynamics.damping == md.DAMPING_FREQUENCIES
         else self.by_coefficients).setChecked(True)
        self.lumped.setChecked(m.dynamics.lumped)
        for w in (self.by_coefficients, self.by_frequencies):
            w.toggled.connect(self._show)
        for w in (self.alpha, self.beta_k, self.f1, self.f2, self.ratio, self.step):
            w.valueChanged.connect(self._show)
        self._show()
        open_at_content_size(self, QSize(560, 760))

    def restore(self) -> None:
        d = md.Dynamics()
        for box, value in ((self.gamma, d.gamma), (self.beta, d.beta), (self.alpha, d.alpha),
                           (self.beta_k, d.beta_k), (self.f1, d.f1), (self.f2, d.f2),
                           (self.ratio, d.ratio * 100.0)):
            box.setValue(value)
        for box, value in ((self.gravity, d.gravity), (self.vx0, d.vx0), (self.vy0, d.vy0)):
            box.put(value)
        self.lumped.setChecked(d.lumped)
        self.by_coefficients.setChecked(True)

    def settings(self) -> dict:
        return {"time_step": self.step.value() or None, "gamma": self.gamma.value(),
                "beta": self.beta.value(),
                "damping": (md.DAMPING_FREQUENCIES if self.by_frequencies.isChecked()
                            else md.DAMPING_COEFFICIENTS),
                "alpha": self.alpha.value(), "beta_k": self.beta_k.value(),
                "f1": self.f1.value(), "f2": self.f2.value(), "ratio": self.ratio.value() / 100.0,
                "lumped": self.lumped.isChecked(), "gravity": self.gravity.si(),
                "vx0": self.vx0.si(), "vy0": self.vy0.si()}

    def changes(self) -> dict:
        """What changed: a number only when it moved more than the box
        shows (a value of the model with more decimals is not a change)."""
        d = self.model.dynamics
        boxes = {"time_step": self.step, "gamma": self.gamma, "beta": self.beta,
                 "alpha": self.alpha, "beta_k": self.beta_k, "f1": self.f1, "f2": self.f2}
        out = {}
        for k, v in self.settings().items():
            old = getattr(d, k)
            if v is None or v == old:
                continue
            if k == "ratio" and abs(v - old) <= 0.5e-5:      # shown in % with 3 decimals
                continue
            shown = 0.5 * 10.0 ** -boxes[k].decimals() if k in boxes else 0.0
            if k in boxes and old is not None and abs(v - old) <= shown:
                continue
            out[k] = v
        return out

    def _show(self) -> None:
        frequencies = self.by_frequencies.isChecked()
        for w in (self.alpha, self.beta_k):
            w.setEnabled(not frequencies)
            w.setToolTip(tr("Given by the two frequencies.") if frequencies else "")
        for w in (self.f1, self.f2, self.ratio):
            w.setEnabled(frequencies)
            w.setToolTip("" if frequencies else tr("The coefficients are given."))
        if frequencies and 0.0 < self.f1.value() < self.f2.value():
            from ...engine.reference.dynamics import rayleigh
            a, b = rayleigh(self.f1.value(), self.f2.value(), self.ratio.value() / 100.0)
            self.rayleigh_note.setText(tr("α = %s 1/s and β = %s s: the ratio below it between "
                                          "the two frequencies and above it outside.")
                                       % (units.number(a), units.number(b)))
        else:
            self.rayleigh_note.setText("")
        from dataclasses import replace
        trial = replace(self.model, dynamics=replace(self.model.dynamics,
                                                     time_step=self.step.value() or None))
        rows = []
        timed = all(s.time is not None for s in trial.stages if s.dynamic)
        for s, t in zip(trial.stages, mdy.stage_times(trial) if timed else ()):
            if t is not None and t[1] > 0.0 and trial.dynamics.time_step:
                n = mdy.steps_of(t[1], trial.dynamics.time_step)
                rows.append(tr("%s: from %s to %s s, %d steps of %s s")
                            % (s.name or s.id, units.number(t[0]), units.number(t[0] + t[1]), n,
                               units.number(t[1] / n)))
        text = "\n".join(rows) if rows else tr("No stage is dynamic yet: Dynamic > Dynamic "
                                               "Stages.")
        check = mdy.wave_check(trial)
        if check is not None and check["fewest"] is not None:
            text += "\n" + tr("The highest frequency of the harmonic functions, %s Hz: %s elements "
                              "in its shortest shear wave and %s steps in its period.") % (
                units.number(check["frequency"]), units.number(check["fewest"]),
                units.number(check["steps"]))
        self.stages_note.setText(text)

    def _accept(self) -> None:
        changes = self.changes()
        refused = self._apply(changes) if changes else None
        if refused:
            self.error.setText(refused)
            return
        self.accept()


# ---------------------------------------------------------------------- the stages
class DynamicStagesDialog(QDialog):
    """A row per stage: dynamic or not, and the time of its end (s from the
    start of the dynamic stages). ``said(op, **kw)`` does an operation."""

    def __init__(self, model: Callable[[], md.Model], said, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Dynamic Stages"))
        self._model, self._said = model, said
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr("A dynamic stage lasts from the end of the dynamic stage before (0 "
                               "for the first) to its own; the static ones go before them. What "
                               "a dynamic stage changes acts at once, and a support it lets go "
                               "leaves its reaction.")))
        m = model()
        self.table = QTableWidget(len(m.stages), 3)
        self.table.setHorizontalHeaderLabels([tr("Stage"), tr("Dynamic"), tr("Time of its end (s)")])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.rows = []
        for r, s in enumerate(m.stages):
            self.table.setItem(r, 0, QTableWidgetItem(s.name or s.id))
            on = QCheckBox()
            on.setChecked(s.dynamic)
            time = _box(s.time if s.dynamic and s.time is not None else 0.0, 0.0, 1e9, 6, "s")
            self.table.setCellWidget(r, 1, on)
            self.table.setCellWidget(r, 2, time)
            on.toggled.connect(lambda checked, b=time: b.setEnabled(checked))
            time.setEnabled(s.dynamic)
            self.rows.append((s, on, time))
        lay.addWidget(self.table, 1)
        self.error = _note()
        lay.addWidget(self.error)
        lay.addWidget(_buttons(self, self.apply))
        open_at_content_size(self, QSize(520, 380))

    def changes(self) -> list[tuple[str, bool, Optional[float]]]:
        """(stage, dynamic, time) of every row changed, in an order that
        passes through no model refused when the end is not (the dynamic
        stages go last, their times increasing): the stages made static
        first to last, the times made shorter first to last, then the
        stages made dynamic and the times made longer last to first."""
        rows = []
        for s, on, time in self.rows:
            now = (on.isChecked(), time.value() if on.isChecked() else None)
            if now != (s.dynamic, s.time if s.dynamic else None):
                rows.append((s, now))
        off = [(s.id, *now) for s, now in rows if not now[0]]
        shorter = [(s.id, *now) for s, now in rows
                   if now[0] and s.dynamic and s.time is not None and now[1] < s.time]
        rest = [(s.id, *now) for s, now in rows
                if (s.id, *now) not in off and (s.id, *now) not in shorter]
        return off + shorter + rest[::-1]

    def apply(self) -> Optional[str]:
        for sid, dynamic, time in self.changes():
            _got, err = self._said("stage_dynamic", stage=sid, dynamic=dynamic, time=time)
            if err:
                self.error.setText(err)
                return err
        self.error.setText("")
        m = self._model()
        self.rows = [(s, on, time) for s, (_o, on, time) in zip(m.stages, self.rows)]
        return None


# -------------------------------------------------------------- the functions of time
class TimeFunctionsDialog(QDialog):
    """The functions of time: one chosen at the left, edited at the right."""

    def __init__(self, model: Callable[[], md.Model], said, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Time Functions"))
        self._model, self._said = model, said
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        self.list = QListWidget()
        left.addWidget(self.list, 1)
        for text, slot in ((tr("New"), self.new), (tr("Import Record..."), self.import_record),
                           (tr("Delete"), self.delete)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            left.addWidget(b)
        lay.addLayout(left)
        right = QVBoxLayout()
        form = QFormLayout()
        self.name = QLineEdit()
        self.kind = QComboBox()
        self.kind.addItem(tr("Table of times and values"), md.FUNCTION_TABLE)
        self.kind.addItem(tr("Harmonic"), md.FUNCTION_HARMONIC)
        form.addRow(tr("Name"), self.name)
        form.addRow(tr("Kind"), self.kind)
        self.points = QPlainTextEdit()
        self.points.setToolTip(tr("One point per line: the time and the value, from t = 0."))
        self.points_label = QLabel()
        form.addRow(self.points_label, self.points)
        self.amplitude = _box(1.0, -1e9, 1e9, 6)
        self.frequency = _box(1.0, 0.0, 1e6, 6, "Hz")
        self.phase = _box(0.0, -360.0, 360.0, 3, "°")
        self.delay = _box(0.0, 0.0, 1e6, 6, "s")
        self.cycles = _box(0.0, 0.0, 1e6, 3)
        for text, w in ((tr("Amplitude"), self.amplitude), (tr("Frequency"), self.frequency),
                        (tr("Phase"), self.phase), (tr("Delay"), self.delay),
                        (tr("Cycles (0: without end)"), self.cycles)):
            form.addRow(text, w)
        right.addLayout(form)
        right.addWidget(_note(tr("The load that follows a function multiplies it by its "
                                 "components. After the last point of a table, a force and a "
                                 "displacement keep their value; a velocity and an acceleration "
                                 "are nought.")))
        self.notes = _note()
        self.notes.setStyleSheet("QLabel { color: #8a4b00; }")
        right.addWidget(self.notes)
        plot = QPushButton(tr("Plot"))
        plot.clicked.connect(self.plot)
        right.addWidget(plot)
        right.addWidget(_buttons(self, self.apply))
        lay.addLayout(right, 1)
        self.kind.currentIndexChanged.connect(self._show_kind)
        self.list.currentRowChanged.connect(self._show)
        self.fill()
        open_at_content_size(self, QSize(760, 560))

    def fill(self, chosen: Optional[str] = None) -> None:
        m = self._model()
        self.list.blockSignals(True)
        self.list.clear()
        for f in m.dynamics.functions:
            self.list.addItem(f"{f.id}: {f.name}" if f.name else f.id)
        self.list.blockSignals(False)
        ids = [f.id for f in m.dynamics.functions]
        self.list.setCurrentRow(ids.index(chosen) if chosen in ids else (0 if ids else -1))
        self._show(self.list.currentRow())

    def current(self) -> Optional[md.TimeFunction]:
        k = self.list.currentRow()
        functions = self._model().dynamics.functions
        return functions[k] if 0 <= k < len(functions) else None

    def _show(self, _row=None) -> None:
        f = self.current() or md.TimeFunction("")
        self.time, unit = self.time_unit()
        self.points_label.setText(tr("Points (t in %s, value)") % unit)
        self.frequency.setSuffix(" Hz" if unit == "s" else f" 1/{unit}")
        self.delay.setSuffix(f" {unit}")
        self.name.setText(f.name)
        self.kind.setCurrentIndex(max(self.kind.findData(f.kind), 0))
        self.points.setPlainText("\n".join(
            f"{units.shown(t * self.time)} {units.shown(v)}" for t, v in f.points))
        self.kept = (self.points.toPlainText(), [list(p) for p in f.points])
        self.marks = {}
        for key, box, value, factor in (
                ("amplitude", self.amplitude, f.amplitude, 1.0),
                ("frequency", self.frequency, f.frequency, 1.0 / self.time),
                ("phase", self.phase, f.phase, 1.0), ("delay", self.delay, f.delay, self.time),
                ("cycles", self.cycles, f.cycles, 1.0)):
            box.setValue(value * factor)
            self.marks[key] = (box, box.value(), value, factor)
        self._show_kind()

    def time_unit(self) -> tuple[float, str]:
        """(the unit of time in one second, its label) of the function shown:
        seconds for one a dynamic load takes, and for one nothing takes yet in a
        model with a dynamic stage; that of the project for the others, those of
        the heat (spec 040, D5)."""
        m, f = self._model(), self.current()
        dynamic = (any(f is not None and x.function == f.id for x in m.dynamics.loads)
                   or any(s.dynamic for s in m.stages))
        return (1.0, "s") if dynamic else (units.time_to_user(m, 1.0), units.time_label(m))

    def _show_kind(self) -> None:
        table = self.kind.currentData() == md.FUNCTION_TABLE
        self.points.setEnabled(table)
        for w in (self.amplitude, self.frequency, self.phase, self.delay, self.cycles):
            w.setEnabled(not table)

    def values(self) -> dict:
        out = {"name": self.name.text(), "kind": self.kind.currentData()}
        if out["kind"] == md.FUNCTION_TABLE:
            pts = []
            for line in self.points.toPlainText().replace(",", " ").splitlines():
                parts = line.split()
                if len(parts) >= 2:
                    pts.append([float(parts[0]) / self.time, float(parts[1])])
            out["points"] = self.kept[1] if self.points.toPlainText() == self.kept[0] else pts
        else:
            out.update({key: value if box.value() == mark else box.value() / factor
                        for key, (box, mark, value, factor) in self.marks.items()})
        return out

    def apply(self) -> Optional[str]:
        f = self.current()
        try:
            values = self.values()
        except ValueError:
            self.notes.setText(tr("A point of the table is not two numbers."))
            return self.notes.text()
        got, err = self._said("time_function_set", **({} if f is None else {"function": f.id}),
                              **values)
        self.notes.setText(err or "")
        if not err:
            self.fill(got["function"])
        return err

    def new(self) -> Optional[str]:
        got, err = self._said("time_function_set", kind=md.FUNCTION_TABLE,
                              points=[[0.0, 1.0], [1.0, 1.0]])
        self.notes.setText(err or "")
        if not err:
            self.fill(got["function"])
        return err

    def import_record(self, path: Optional[str] = None, quantity: str = "acceleration",
                      unit: str = "g", dt: Optional[float] = None) -> Optional[str]:
        if path is None:
            path, _f = QFileDialog.getOpenFileName(self, tr("Import Record"), "",
                                                   tr("Text (*.txt *.csv *.dat *.acc *.at2);;"
                                                      "Any file (*)"))
            if not path:
                return None
        got, err = self._said("time_function_import", path=path, quantity=quantity, unit=unit,
                              dt=dt)
        if err:
            self.notes.setText(err)
            return err
        self.fill(got["function"])
        self.notes.setText("\n".join(got["notes"]))
        return None

    def delete(self) -> Optional[str]:
        f = self.current()
        if f is None:
            return None
        _got, err = self._said("time_function_delete", function=f.id)
        self.notes.setText(err or "")
        if not err:
            self.fill()
        return err

    def plot(self):
        f = self.current()
        if f is None:
            return None
        import numpy as np
        g = f.engine()
        end = g.end if g.end < float("inf") else g.delay + 4.0 / g.frequency
        ts = np.linspace(0.0, end * 1.1 if end else 1.0, 600)
        from ..charts import show_chart as show_xy_chart
        factor, unit = self.time_unit()
        return show_xy_chart(self, tr("Time Function"), [(f.name or f.id, (ts * factor).tolist(),
                                                          [g.value(t) for t in ts])],
                             tr("Time (%s)") % unit, tr("Value"), marker="")


# ---------------------------------------------------------- the loads and the boundaries
class _Placed(QDialog):
    """A table of what there is and a form to add one more on a stretch of a
    boundary or at a vertex."""
    TITLE = ""
    COLUMNS: tuple = ()

    def __init__(self, model: Callable[[], md.Model], said, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr(self.TITLE))
        self._model, self._said = model, said
        lay = QVBoxLayout(self)
        self.table = QTableWidget(0, len(self.COLUMNS))
        self.table.setHorizontalHeaderLabels([tr(c) for c in self.COLUMNS])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        lay.addWidget(self.table, 1)
        self.delete_button = QPushButton(tr("Delete the Row Chosen"))
        self.delete_button.clicked.connect(self.delete)
        lay.addWidget(self.delete_button)
        box = QGroupBox(tr("Add"))
        self.form = QFormLayout(box)
        self.kind = QComboBox()
        self.form.addRow(tr("Kind"), self.kind)
        self.boundary = QComboBox()
        self.start = QComboBox()
        self.end = QComboBox()
        self.at_vertex = QCheckBox(tr("At a vertex (the start)"))
        self.form.addRow(tr("Boundary"), self.boundary)
        self.form.addRow(tr("From vertex"), self.start)
        self.form.addRow(tr("To vertex"), self.end)
        self.form.addRow(self.at_vertex)
        self.name = QLineEdit()
        self._own_fields()
        self.form.addRow(tr("Name"), self.name)
        add = QPushButton(tr("Add"))
        add.clicked.connect(self.add)
        self.form.addRow(add)
        lay.addWidget(box)
        self.error = _note()
        self.error.setStyleSheet("QLabel { color: #8a4b00; }")
        lay.addWidget(self.error)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(self.reject)
        lay.addWidget(close)
        m = model()
        for b in m.boundaries:
            self.boundary.addItem(b.name or b.id, b.id)
        self.boundary.currentIndexChanged.connect(self._vertices)
        self.at_vertex.toggled.connect(lambda on: self.end.setEnabled(not on))
        self._vertices()
        self.fill()
        open_at_content_size(self, QSize(820, 600))

    def _own_fields(self) -> None:
        raise NotImplementedError

    def _vertices(self) -> None:
        b = self._model().boundary(self.boundary.currentData() or "")
        for box in (self.start, self.end):
            box.clear()
            for v in (b.vertices if b is not None else ()):
                box.addItem("(%s, %s)" % self._at(v), list(v))
        if self.end.count() > 1:
            self.end.setCurrentIndex(1)

    def place(self) -> dict:
        if self.at_vertex.isChecked():
            return {"vertex": self.start.currentData()}
        return {"boundary": self.boundary.currentData(), "start": self.start.currentData(),
                "end": self.end.currentData()}

    def _at(self, v) -> tuple[str, str]:
        """A vertex as it is read, in the unit of length of the model."""
        return tuple(units.number(c, ".8g") for c in units.to_user(self._model(), v))

    def where(self, x) -> str:
        if x.vertex is not None:
            return tr("vertex (%s, %s)") % self._at(x.vertex)
        return tr("boundary %s from (%s, %s) to (%s, %s)") % (
            x.span.boundary, *self._at(x.span.start or (0, 0)),
            *self._at(x.span.end or (0, 0)))

    def _done(self, err) -> Optional[str]:
        self.error.setText(err or "")
        if not err:
            self.fill()
        return err


class DynamicLoadsDialog(_Placed):
    TITLE = "Dynamic Loads"
    COLUMNS = ("Kind", "Function", "Where", "x", "y", "Normal", "Wave given by", "Name")

    def _own_fields(self) -> None:
        self._kind_shown = None
        for key, (name, measure) in LOAD_NAMES.items():
            self.kind.addItem(units.titled(self._model(), name, measure), key)
        self.function = QComboBox()
        self.form.addRow(tr("Function of time"), self.function)
        self.x, self.y = _box(0.0, -1e9, 1e9), _box(0.0, -1e9, 1e9)
        self.use_x, self.use_y = QCheckBox(tr("x")), QCheckBox(tr("y"))
        row = QHBoxLayout()
        for check, box in ((self.use_x, self.x), (self.use_y, self.y)):
            row.addWidget(check)
            row.addWidget(box)
        self.form.addRow(tr("Components"), row)
        self.normal = _box(0.0, -1e9, 1e9)
        self.form.addRow(tr("Normal (a traction, into the ground)"), self.normal)
        self.outcrop = QCheckBox(tr("The function is the motion of an outcrop (unmarked: the "
                                    "wave that goes up, half of it)"))
        self.outcrop.setChecked(True)
        self.form.addRow(self.outcrop)
        self.kind.currentIndexChanged.connect(self._show_kind)

    def _show_kind(self) -> None:
        kind = self.kind.currentData()
        self.normal.setEnabled(kind == md.DYN_TRACTION)
        self.outcrop.setEnabled(kind in md.DYNAMIC_WAVES)
        # a force goes at a vertex, a traction and a wave on a stretch; a motion, either
        # (on a stretch unless chosen)
        if kind != self._kind_shown:
            self.at_vertex.setChecked(kind == md.DYN_FORCE)
        self._kind_shown = kind
        self.at_vertex.setEnabled(kind in md.DYNAMIC_MOTIONS)
        self.at_vertex.setToolTip("" if kind in md.DYNAMIC_MOTIONS else tr(
            "A force goes at a vertex; a traction and a wave, on a stretch of a boundary."))

    def fill(self) -> None:
        m = self._model()
        self.function.clear()
        for f in m.dynamics.functions:
            self.function.addItem(f"{f.id}: {f.name}" if f.name else f.id, f.id)
        loads = m.dynamics.loads
        self.table.setRowCount(len(loads))
        for r, x in enumerate(loads):
            name, measure = LOAD_NAMES.get(x.kind, (x.kind, ""))
            f = units.measure(m, measure)[0]
            cells = (units.titled(m, name, measure), x.function, self.where(x),
                     "-" if x.x is None else units.number(x.x * f),
                     "-" if x.y is None else units.number(x.y * f), units.number(x.normal * f),
                     (tr("its outcrop") if x.outcrop else tr("the wave that goes up"))
                     if x.kind in md.DYNAMIC_WAVES else "", x.name)
            for c, text in enumerate(cells):
                self.table.setItem(r, c, QTableWidgetItem(text))
        self.delete_button.setEnabled(bool(loads))
        self._show_kind()

    def add(self) -> Optional[str]:
        kw = dict(kind=self.kind.currentData(), function=self.function.currentData() or "",
                  name=self.name.text(), **self.place())
        f = units.measure(self._model(), LOAD_NAMES[kw["kind"]][1])[0]
        if self.use_x.isChecked():
            kw["x"] = self.x.value() / f
        if self.use_y.isChecked():
            kw["y"] = self.y.value() / f
        if kw["kind"] == md.DYN_TRACTION:
            kw["normal"] = self.normal.value() / f
        if kw["kind"] in md.DYNAMIC_WAVES:
            kw["outcrop"] = self.outcrop.isChecked()
        _got, err = self._said("dynamic_load_set", **kw)
        return self._done(err)

    def delete(self) -> Optional[str]:
        r = self.table.currentRow()
        if not 0 <= r < len(self._model().dynamics.loads):
            return None
        _got, err = self._said("dynamic_load_delete", load=r)
        return self._done(err)


class DynamicBoundariesDialog(_Placed):
    TITLE = "Dynamic Boundaries"
    COLUMNS = ("Kind", "Where", "Medium behind it", "Springs", "Dampers", "Mass", "Name")

    def _own_fields(self) -> None:
        for key, name in BOUNDARY_NAMES.items():
            self.kind.addItem(tr(name), key)
        self.own_medium = QCheckBox(tr("A medium of its own behind it (unmarked: ground like the "
                                       "one beside it)"))
        m = self._model()
        self.cl = KeptBox(m, 1000.0, 0.0, 1e7, 3, "speed")
        self.ct = KeptBox(m, 500.0, 0.0, 1e7, 3, "speed")
        self.weight = KeptBox(m, 20.0, 0.0, 1e4, 3, "unit_weight")
        self.form.addRow(self.own_medium)
        self.form.addRow(tr("Velocity of the P waves"), self.cl)
        self.form.addRow(tr("Velocity of the S waves"), self.ct)
        self.form.addRow(tr("Unit weight"), self.weight)
        self.kx, self.ky, self.cx, self.cy, self.mass = (
            KeptBox(m, 0.0, 0.0, 1e12, 6, measure, suffix=False)
            for measure in ("spring", "spring", "damper", "damper", "mass"))
        self.form.addRow(units.titled(m, "Springs kx, ky", "spring"),
                         self._pair(self.kx, self.ky))
        self.form.addRow(units.titled(m, "Dampers cx, cy", "damper"),
                         self._pair(self.cx, self.cy))
        self.form.addRow(units.titled(m, "Mass", "mass"), self.mass)
        self.kind.currentIndexChanged.connect(self._show_kind)
        self.own_medium.toggled.connect(self._show_kind)

    @staticmethod
    def _pair(a, b):
        row = QHBoxLayout()
        row.addWidget(a)
        row.addWidget(b)
        return row

    def _show_kind(self) -> None:
        kind = self.kind.currentData()
        node = kind == md.DYN_NODE
        self.at_vertex.setChecked(node)
        self.at_vertex.setEnabled(False)
        self.own_medium.setEnabled(kind == md.DYN_ABSORBING)
        for w in (self.cl, self.ct, self.weight):
            w.setEnabled(kind == md.DYN_ABSORBING and self.own_medium.isChecked())
        for w in (self.kx, self.ky, self.cx, self.cy, self.mass):
            w.setEnabled(node)

    def fill(self) -> None:
        m = self._model()
        bounds = m.dynamics.boundaries
        self.table.setRowCount(len(bounds))
        (speed, su), (weight, wu) = units.measure(m, "speed"), units.measure(m, "unit_weight")
        k, mass = units.measure(m, "spring")[0], units.measure(m, "mass")[0]
        for r, b in enumerate(bounds):
            medium = ("" if b.medium_cl is None else "%s, %s %s, %s %s" % (
                units.number(b.medium_cl * speed), units.number(b.medium_ct * speed), su,
                units.number(b.medium_weight * weight), wu))
            cells = (tr(BOUNDARY_NAMES.get(b.kind, b.kind)), self.where(b), medium,
                     f"{units.number(b.kx * k)}, {units.number(b.ky * k)}",
                     f"{units.number(b.cx * k)}, {units.number(b.cy * k)}",
                     units.number(b.mass * mass), b.name)
            for c, text in enumerate(cells):
                self.table.setItem(r, c, QTableWidgetItem(text))
        self.delete_button.setEnabled(bool(bounds))
        self._show_kind()

    def add(self) -> Optional[str]:
        kind = self.kind.currentData()
        kw = dict(kind=kind, name=self.name.text(), **self.place())
        if kind == md.DYN_ABSORBING and self.own_medium.isChecked():
            kw.update(medium_cl=self.cl.si(), medium_ct=self.ct.si(),
                      medium_weight=self.weight.si())
        if kind == md.DYN_NODE:
            kw.update(kx=self.kx.si(), ky=self.ky.si(), cx=self.cx.si(),
                      cy=self.cy.si(), mass=self.mass.si())
        _got, err = self._said("dynamic_boundary_set", **kw)
        return self._done(err)

    def delete(self) -> Optional[str]:
        r = self.table.currentRow()
        if not 0 <= r < len(self._model().dynamics.boundaries):
            return None
        _got, err = self._said("dynamic_boundary_delete", dynamic_boundary=r)
        return self._done(err)


# ---------------------------------------------------------------- the history points
class HistoryPointsDialog(QDialog):
    """The points whose history the dynamic stages keep."""

    def __init__(self, model: Callable[[], md.Model], said, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("History Points"))
        self._model, self._said = model, said
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr("Every step of a dynamic stage keeps, at these points, the "
                               "displacement, the velocity, the acceleration, the stresses and "
                               "the strains. They are given before computing.")))
        self.table = QTableWidget(0, 3)
        m = model()
        self.table.setHorizontalHeaderLabels([units.titled(m, "x", "length"),
                                              units.titled(m, "y", "length"), tr("Name")])
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        lay.addWidget(self.table, 1)
        form = QFormLayout()
        self.x0, self.y0, self.x1, self.y1 = (
            KeptBox(m, 0.0, -1e9, 1e9, 6, "length") for _k in range(4))
        self.n = QSpinBox()
        self.n.setRange(1, 10)
        self.name = QLineEdit()
        for text, a, b in ((tr("Point (or the start of a line)"), self.x0, self.y0),
                           (tr("End of the line"), self.x1, self.y1)):
            row = QHBoxLayout()
            row.addWidget(a)
            row.addWidget(b)
            form.addRow(text, row)
        form.addRow(tr("Points (1: only the first; 2 to 10: a line)"), self.n)
        form.addRow(tr("Name"), self.name)
        lay.addLayout(form)
        row = QHBoxLayout()
        for text, slot in ((tr("Add"), self.add), (tr("Delete the Row Chosen"), self.delete)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        lay.addLayout(row)
        self.error = _note()
        lay.addWidget(self.error)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(self.reject)
        lay.addWidget(close)
        self.fill()
        open_at_content_size(self, QSize(520, 520))

    def fill(self) -> None:
        pts = self._model().dynamics.points
        self.table.setRowCount(len(pts))
        for r, p in enumerate(pts):
            x, y = units.to_user(self._model(), p.point)
            for c, text in enumerate((units.number(x, ".8g"), units.number(y, ".8g"), p.name)):
                self.table.setItem(r, c, QTableWidgetItem(text))

    def add(self) -> Optional[str]:
        a = [self.x0.si(), self.y0.si()]
        if self.n.value() == 1:
            kw = {"at": a}
        else:
            kw = {"start": a, "end": [self.x1.si(), self.y1.si()], "n": self.n.value()}
        _got, err = self._said("history_point_add", name=self.name.text(), **kw)
        self.error.setText(err or "")
        if not err:
            self.fill()
        return err

    def delete(self) -> Optional[str]:
        r = self.table.currentRow()
        if not 0 <= r < len(self._model().dynamics.points):
            return None
        _got, err = self._said("history_point_delete", index=r)
        self.error.setText(err or "")
        if not err:
            self.fill()
        return err


# ------------------------------------------------------------ the natural frequencies
class NaturalFrequenciesDialog(QDialog):
    """The natural frequencies of a stage, through ``natural_frequencies``."""

    def __init__(self, model: Callable[[], md.Model], said, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Natural Frequencies"))
        self._model, self._said = model, said
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr("With the elastic stiffness, the supports of the stage and the mass "
                               "of the dynamic settings; an absorbing boundary counts as a free "
                               "one. They help to choose the two frequencies of the damping.")))
        form = QFormLayout()
        self.stage = QComboBox()
        for s in model().stages:
            self.stage.addItem(s.name or s.id, s.id)
        self.stage.setCurrentIndex(self.stage.count() - 1)
        self.n = QSpinBox()
        self.n.setRange(1, 50)
        self.n.setValue(6)
        form.addRow(tr("Stage"), self.stage)
        form.addRow(tr("Frequencies"), self.n)
        lay.addLayout(form)
        go = QPushButton(tr("Calculate"))
        go.clicked.connect(self.calculate)
        lay.addWidget(go)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels([tr("Frequency (Hz)"), tr("Period (s)"),
                                              tr("Mass in x (%)"), tr("Mass in y (%)"),
                                              tr("Damping ratio (%)")])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        lay.addWidget(self.table, 1)
        self.error = _note()
        lay.addWidget(self.error)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(self.reject)
        lay.addWidget(close)
        open_at_content_size(self, QSize(600, 480))

    def calculate(self) -> Optional[str]:
        got, err = self._said("natural_frequencies", stage=self.stage.currentData(),
                              n=self.n.value())
        self.error.setText(err or "")
        if err:
            return err
        modes = got["modes"]
        self.table.setRowCount(len(modes))
        for r, x in enumerate(modes):
            cells = (x["frequency"], x["period"], 100.0 * x["mass_x"], 100.0 * x["mass_y"],
                     None if x["damping"] is None else 100.0 * x["damping"])
            for c, v in enumerate(cells):
                self.table.setItem(r, c, QTableWidgetItem("-" if v is None else units.number(v)))
        return None
