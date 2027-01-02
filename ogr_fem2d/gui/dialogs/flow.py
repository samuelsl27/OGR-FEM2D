# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The flow of the model (spec 017, T10 and T11; D3 to D5, D8, D9, D11, D13):
the dialogs of Groundwater.

* **Hydraulic Property (Flow)**: of one material at a time, its Ks (m/s, no
  default), K2/K1, the angle of K1 and its permeability function k(psi) with
  the parameters of that function (the core's: constant by default; Brooks
  and Corey, Fredlund and Xing, Gardner, van Genuchten, the table of the
  user) and its floor kr_min. ONE ``hydraulic_property_set``.
* **Add Flow Condition**: its kind, its value and the box of the seepage
  face (unmarked by default, said); the condition goes where the next
  clicks put it (a segment or a vertex), as the restraints.
* **Flow Conditions**: every condition with its value and whether it acts
  in the stage shown; a change is ONE ``flow_condition_stage`` from that
  stage on (or in it only); a row is deleted with ``flow_condition_delete``.
* **Flow Settings**: the core's settings of the solver, with their defaults
  said. ONE ``flow_settings``.
* **Discharge Sections**: the sections drawn, with their names, deleted with
  ``discharge_section_delete``.
* **Compute Flow Only**: what ``flow_run`` said, stage by stage.

Small numbers (a permeability of 1e-8 m/s) are typed as text, in any form
Python reads (``2e-6``). A refusal is said in the dialog, which stays open.

Author: Samuel Sáez López
"""
from __future__ import annotations

from dataclasses import replace
from typing import Callable, Optional

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
                               QGroupBox, QLabel, QPlainTextEdit, QPushButton, QTableWidget,
                               QTableWidgetItem, QVBoxLayout)

from ogr_core.units import Quantity as Q
from ogr_ui.i18n import tr

from ...model import flow as fl
from ...model import model as md
from .. import units
from .fields import KeptCells, KeptEdit, Number, PointsEdit, fixed_item
from .frame import RowsDeleted, Unapplied, fit, not_a_number, row_on

#: the functions k(psi), as the dialog says them
FUNCTIONS = (("constant", "Constant (the soil conducts with Ks above the free surface)"),
             ("brooks_corey", "Brooks and Corey (1964)"),
             ("fredlund_xing", "Fredlund and Xing (1994)"),
             ("gardner", "Gardner (1958)"), ("van_genuchten", "van Genuchten (1980)"),
             ("user", "Table of the user"))
#: the parameters of each function, as the dialog says them: (key, its name, its magnitude:
#: ``units.measure``); the a of Gardner goes with its n (1/lengthⁿ, ``_gardner``)
PARAMETERS = (("bc_lambda", "λ (pore size index)", ""), ("bc_psi_b", "ψb", "pressure"),
              ("fx_a", "a", "pressure"), ("fx_b", "b", ""), ("fx_c", "c", ""),
              ("gardner_a", "a", "gardner"), ("gardner_n", "n", ""),
              ("vg_alpha", "α", "per_length"), ("vg_n", "n", ""),
              ("vg_m", "m (empty: 1 − 1/n)", ""))
#: the kinds of a condition of the flow, as the dialog says them, and the magnitude of the value
KINDS = ((md.TOTAL_HEAD, "Total head", "length"), (md.PRESSURE_HEAD, "Pressure head", "length"),
         (md.ZERO_PRESSURE, "Zero pressure (P = 0)", ""),
         (md.NODAL_FLOW, "Flow at a vertex, positive into the ground", "flow"),
         (md.INFILTRATION, "Infiltration on a segment, positive into the ground",
          "permeability"),
         (md.UNKNOWN, "Unknown: seepage face (P = 0 or Q = 0)", ""))
KIND_MEASURES = {key: measure for key, _text, measure in KINDS}


#: the retention and the storage (spec 018, D3, D4), as the dialog names them
RETENTION = (("wc_sat", "θs (saturated water content)", ""),
             ("wc_res", "θr (residual water content)", ""),
             ("wc_alpha", "α of the retention", "per_length"), ("wc_n", "n of the retention", ""),
             ("mv", "mv", "per_pressure"))


def _note(text: str) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    return label


def _buttons(dialog, accept, ok: str = "Apply") -> QDialogButtonBox:
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                               | QDialogButtonBox.StandardButton.Cancel)
    buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr(ok))
    buttons.accepted.connect(accept)
    # the button Cancel leaves what was typed; Esc and the cross ask (040, D14)
    buttons.rejected.connect(getattr(dialog, "dismiss", dialog.reject))
    return buttons


def _text(value) -> str:
    return "" if value is None else repr(float(value))


class HydraulicPropertyDialog(Unapplied, QDialog):
    """``apply(kwargs)`` does ``hydraulic_property_set``; the refusal's
    text, or None."""

    def __init__(self, m: md.Model, apply: Callable[[dict], Optional[str]], parent=None,
                 material: Optional[str] = None,
                 again: Optional[Callable[[], md.Model]] = None):
        super().__init__(parent)
        self.setWindowTitle(tr("Hydraulic Property (Flow)"))
        self.model, self._apply, self._again = m, apply, again
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr("The permeability of a material for the flow. Every material "
                               "in the flow of a stage needs its Ks, which has no default.")))
        form = QFormLayout()
        self.material = QComboBox()
        for x in m.materials:
            self.material.addItem(x.name or x.id, x.id)
        form.addRow(tr("Material"), self.material)
        self.ks = KeptEdit()
        form.addRow(tr("Ks (%s)") % units.permeability_label(m), self.ks)
        self.k2_k1 = Number(m, 1.0, Q.DIMENSIONLESS, decimals=4, lo=1e-6, hi=1e6)
        form.addRow(tr("K2/K1"), self.k2_k1.box)
        self.angle = Number(m, 0.0, Q.ANGLE, decimals=2, lo=-360.0, hi=360.0)
        form.addRow(tr("Angle of K1 from x (anticlockwise)"), self.angle.box)
        self.function = QComboBox()
        for key, text in FUNCTIONS:
            self.function.addItem(tr(text), key)
        form.addRow(tr("Permeability function k(ψ)"), self.function)
        self.params = {}
        for key, text, measure in PARAMETERS:
            edit = KeptEdit()
            self.params[key] = edit
            form.addRow(f"{tr(text)} (1/{units.length_label(m)}ⁿ)" if measure == "gardner"
                        else units.titled(m, text, measure), edit)
        self.kr_min = KeptEdit()
        form.addRow(tr("Floor of kr"), self.kr_min)
        self.curve = PointsEdit("ψ", "k")
        self.curve.setPlaceholderText(tr("suction (%s), k (%s): one point per line")
                                      % (units.measure(m, "pressure")[1],
                                         units.permeability_label(m)))
        form.addRow(tr("Table of the user"), self.curve)
        # the retention of van Genuchten (1980) and mv (spec 018, D3, D4): no defaults
        self.retention = {}
        for key, text, measure in RETENTION:
            edit = KeptEdit()
            self.retention[key] = edit
            if key == "mv":                                   # spec 041, D5
                self.mv_source = QComboBox()
                self.mv_source.addItem(tr("Given"), md.MV_GIVEN)
                self.mv_source.addItem(tr("From its elasticity: 1/Eoed + n/Kw"),
                                       md.MV_ELASTICITY)
                form.addRow(tr("Where mv comes from"), self.mv_source)
            form.addRow(units.titled(m, text, measure), edit)
        lay.addLayout(form)
        self.form = form
        lay.addWidget(_note(tr("The functions are the core's; Gardner and van Genuchten read the "
                               "suction as a height of water, the others as a pressure.")))
        lay.addWidget(_note(tr("The retention (van Genuchten 1980; with its function, its α and "
                               "n are those above) and mv have no default: a transient flow "
                               "needs mv, and the retention of every material that may lose its "
                               "saturation; a χ needs the retention. Ss = γw mv, and from the "
                               "elasticity Eoed = E(1 − ν)/((1 + ν)(1 − 2ν)).")))
        self.error = QLabel("")
        self.error.setWordWrap(True)
        lay.addWidget(self.error)
        lay.addWidget(_buttons(self, self._accept))
        self.function.currentIndexChanged.connect(self._visible)
        self.mv_source.currentIndexChanged.connect(self._visible)
        if material is not None and self.material.findData(material) >= 0:
            self.material.setCurrentIndex(self.material.findData(material))
        self.material.currentIndexChanged.connect(lambda _k: self.turn_combo(self.material))
        self.turn_combo(self.material)
        fit(self, QSize(460, 520))

    # --------------------------------------------- what is not applied (spec 040, D14)
    def chooser(self) -> tuple:
        return (self.material,)

    def typed_name(self) -> str:
        return self.material.currentText()

    def show_chosen(self) -> None:
        self._show()

    def apply_typed(self) -> bool:
        """Apply, and go on with the model as it is then."""
        if not self._applied():
            return False
        if self._again is not None:
            self.model = self._again()
        self.mark()
        return True

    def _show(self) -> None:
        x = self.model.material(self.material.currentData()) if self.material.count() else None
        h = (x.hydraulic if x is not None else None) or md.Hydraulic()
        f = units.permeability_factor(self.model)
        self.ks.put(h.ks, f)
        self.k2_k1.set(h.k2_k1)
        self.angle.set(h.angle)
        self.function.setCurrentIndex(self.function.findData(h.model))
        for key, _name, measure in PARAMETERS:
            self.params[key].put(getattr(h, key), self._gardner(h.gardner_n)
                                 if measure == "gardner" else units.measure(self.model, measure)[0])
        self.kr_min.put(h.kr_min)
        for key, _name, measure in RETENTION:
            self.retention[key].put(getattr(h, key), units.measure(self.model, measure)[0])
        self.mv_source.setCurrentIndex(self.mv_source.findData(h.mv_source))
        p = units.measure(self.model, "pressure")[0]
        self.curve_shown = "\n".join(f"{units.shown(a * p)}, {units.shown(b * f)}"
                                     for a, b in h.user_curve)
        self.curve.setPlainText(self.curve_shown)
        self.curve_kept = [list(p) for p in h.user_curve]
        self._visible()
        self.error.setText("")
        self.mark()

    def _gardner(self, n: Optional[float]) -> float:
        """The a of Gardner shown in one of those kept: 1/lengthⁿ."""
        return units.measure(self.model, "per_length")[0] ** (1.0 if n is None else n)

    def _visible(self) -> None:
        model = self.function.currentData()
        own = md.K_PSI_PARAMETERS.get(model, ())
        for key, edit in self.params.items():
            takers = [tr(text) for name, text in FUNCTIONS
                      if key in md.K_PSI_PARAMETERS.get(name, ())]
            row_on(self.form, edit, key in own, tr("Only with the function: %s.")
                   % ", ".join(takers))
        row_on(self.form, self.curve, model == "user", tr("Only with the table of the user."))
        row_on(self.form, self.ks, model != "user",
               tr("The table of the user gives the permeability, Ks included."))
        for key in md.RETENTION_OWN:
            row_on(self.form, self.retention[key], model != "van_genuchten",
                   tr("With the function of van Genuchten, its α and n above are also those of "
                      "the retention."))
        given = self.mv_source.currentData() == md.MV_GIVEN
        x = self.model.material(self.material.currentData()) if self.material.count() else None
        why, value = None, None
        if x is not None and not given:
            x = replace(x, hydraulic=replace(x.hydraulic or md.Hydraulic(), mv=None,
                                             mv_source=md.MV_ELASTICITY))
            why, value = fl.no_elastic_mv(x), fl.storage_mv(x)
        row_on(self.form, self.retention["mv"], given,
               tr("The flow takes it from the elasticity of the material."))
        self.retention["mv"].setPlaceholderText(
            "" if value is None else units.shown(
                value * units.measure(self.model, "per_pressure")[0]))
        self.mv_source.setToolTip("" if why is None else tr(
            "This material has no constant elasticity for it: its law, its E with depth, or no "
            "E and ν. The calculation would refuse it."))

    def changes(self) -> dict:
        """The arguments of ``hydraulic_property_set`` (ValueError when a
        box does not hold a number)."""
        model = self.function.currentData()
        out = {"material": self.material.currentData(), "model": model,
               "k2_k1": self.k2_k1.value(), "angle": self.angle.value(),
               "kr_min": self.kr_min.read()}
        f = units.permeability_factor(self.model)           # spec 037, D19
        if model != "user":
            out["ks"] = self.ks.read()
        for key in md.K_PSI_PARAMETERS.get(model, ()):
            value = self.params[key].read()
            n = self.params["gardner_n"]
            if key == "gardner_a" and value is not None and n.text().strip() != n.kept.text:
                # what the box says is 1/lengthⁿ with the n of the box, not the one kept
                value = float(self.params[key].text()) / self._gardner(n.read())
            if value is not None:
                out[key] = value
        if model == "user":
            p = units.measure(self.model, "pressure")[0]
            out["user_curve"] = (self.curve_kept
                                 if self.curve.toPlainText() == self.curve_shown
                                 else [[a / p, b / f] for a, b in self.curve.points()])
        for key, _name, _measure in RETENTION:
            if key in md.RETENTION_OWN and model == "van_genuchten":
                continue
            if key == "mv" and self.mv_source.currentData() != md.MV_GIVEN:
                continue
            value = self.retention[key].read()
            if value is not None:
                out[key] = value
        x = self.model.material(out["material"])
        source = self.mv_source.currentData()
        if source != (x.hydraulic or md.Hydraulic()).mv_source:
            out["mv_source"] = source
        return {k: v for k, v in out.items() if v is not None}

    def _applied(self) -> bool:
        try:
            changes = self.changes()
        except ValueError:
            not_a_number(self)
            return False
        refused = self._apply(changes)
        self.error.setText(refused or "")
        return not refused

    def _accept(self) -> None:
        if self._applied():
            self.accept()


class FlowConditionDialog(QDialog):
    """The condition to put: ``params()`` for ``flow_condition_set``."""

    def __init__(self, m: md.Model, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Add Flow Condition"))
        self.model = m
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.kind = QComboBox()
        for key, text, measure in KINDS:
            self.kind.addItem(units.titled(m, text, measure), key)
        form.addRow(tr("Kind"), self.kind)
        self.value = KeptEdit(0.0, needed=True)
        form.addRow(tr("Value"), self.value)
        self.face = QCheckBox(tr("Seepage face: the head may not rise above the elevation"))
        form.addRow(self.face)
        lay.addLayout(form)
        lay.addWidget(_note(tr("A boundary without a condition is impermeable. The box of the "
                               "seepage face is unmarked by default: a flow is then a flow. "
                               "Then click the segments or the vertices [Esc: stop].")))
        self.error = QLabel("")
        lay.addWidget(self.error)
        lay.addWidget(_buttons(self, self._accept, "Place"))
        self.kind.currentIndexChanged.connect(self._visible)
        self._visible()
        fit(self, QSize(440, 240))

    def _visible(self) -> None:
        kind = self.kind.currentData()
        self.value.setEnabled(kind in md.FLOW_VALUED)
        self.face.setEnabled(kind in md.FLOW_FLUXES)
        if kind not in md.FLOW_FLUXES:
            self.face.setChecked(False)

    def params(self) -> dict:
        kind = self.kind.currentData()
        out = {"kind": kind, "seepage_face": self.face.isChecked()}
        if kind in md.FLOW_VALUED:
            out["value"] = float(self.value.text()) / units.measure(
                self.model, KIND_MEASURES[kind])[0]
        return out

    def _accept(self) -> None:
        try:
            self.params()
        except ValueError:
            not_a_number(self)
            return
        self.accept()


class FlowConditionsDialog(RowsDeleted, QDialog):
    """``apply(op, kwargs)`` does ``flow_condition_stage`` or
    ``flow_condition_delete``; the refusal's text, or None."""

    def __init__(self, m: md.Model, stage: int, apply: Callable[[str, dict], Optional[str]],
                 parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Flow Conditions"))
        self.model, self.stage, self._apply = m, stage, apply
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr("In the stage %s: a change acts from it on, or in it only.")
                            % m.stages[stage].id))
        self.table = QTableWidget(len(m.flow_conditions), 5)
        self.table.setHorizontalHeaderLabels([tr("Kind"), tr("Where"), tr("Value"),
                                              tr("Acts"), tr("Seepage face")])
        names = {key: units.titled(m, text, measure) for key, text, measure in KINDS}
        self.cells = KeptCells(self.table)
        for k, c in enumerate(m.flow_conditions):
            where = (f"{c.span.boundary} {c.span.start}-{c.span.end}" if c.span is not None
                     else str(c.vertex))
            self.table.setItem(k, 0, fixed_item(names[c.kind]))
            self.table.setItem(k, 1, fixed_item(where))
            if c.values:
                self.cells.put(k, 2, c.values[stage],
                               units.measure(m, KIND_MEASURES[c.kind])[0])
            else:
                self.table.setItem(k, 2, fixed_item("-"))
            box = QTableWidgetItem()
            box.setCheckState(_checked(c.active[stage]))
            self.table.setItem(k, 3, box)
            self.table.setItem(k, 4, fixed_item(tr("yes") if c.seepage_face else tr("no")))
        lay.addWidget(self.table)
        self.only = QCheckBox(tr("In this stage only"))
        lay.addWidget(self.only)
        lay.addWidget(self.delete_button())
        self.error = QLabel("")
        self.error.setWordWrap(True)
        lay.addWidget(self.error)
        lay.addWidget(_buttons(self, self._accept))
        fit(self, QSize(620, 360))

    def changes(self) -> list[dict]:
        """One ``flow_condition_stage`` per row that changed."""
        out = []
        for k, c in enumerate(self.model.flow_conditions):
            if self.table.isRowHidden(k):
                continue
            args = {}
            on = self.table.item(k, 3).checkState() == _checked(True)
            if on != c.active[self.stage]:
                args["active"] = on
            if c.values:
                value = self.cells.read(k, 2, empty=False)
                if value != c.values[self.stage]:
                    args["value"] = value
            if args:
                out.append(dict(condition=k, stage=self.model.stages[self.stage].id,
                                this_stage_only=self.only.isChecked(), **args))
        return out

    def _accept(self) -> None:
        try:
            changes = self.changes()
        except ValueError:
            not_a_number(self)
            return
        for args in changes:
            refused = self._apply("flow_condition_stage", args)
            if refused:
                self.error.setText(refused)
                return
        for k in self.deleted():
            refused = self._apply("flow_condition_delete", {"condition": k})
            if refused:
                self.error.setText(refused)
                return
        self.accept()


def _checked(on: bool):
    from PySide6.QtCore import Qt
    return Qt.CheckState.Checked if on else Qt.CheckState.Unchecked


class FlowSettingsDialog(QDialog):
    """``apply(kwargs)`` does ``flow_settings``; the refusal's text, or
    None."""

    def __init__(self, m: md.Model, apply: Callable[[dict], Optional[str]], parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Flow Settings"))
        self.model, self._apply = m, apply
        f = m.flow
        lay = QVBoxLayout(self)
        form = QFormLayout()
        length, unit = units.measure(m, "length")
        self.tolerance = KeptEdit(f.tolerance, length, needed=True)
        form.addRow(units.titled(m, "Tolerance on the change of the heads", "length"),
                    self.tolerance)
        self.iterations = Number(m, float(f.max_iterations), Q.DIMENSIONLESS, decimals=0, lo=1,
                                 hi=100000)
        form.addRow(tr("Passes of the Picard loop"), self.iterations.box)
        self.relaxation = Number(m, f.relaxation, Q.DIMENSIONLESS, decimals=3, lo=0.05, hi=1.0)
        form.addRow(tr("Relaxation"), self.relaxation.box)
        self.core_switches = QCheckBox(tr("Switches of a node of a seepage face: the core's"))
        self.core_switches.setChecked(f.max_switches is None)
        form.addRow(self.core_switches)
        self.switches = Number(m, float(f.max_switches or 25), Q.DIMENSIONLESS, decimals=0,
                               lo=1, hi=100000)
        form.addRow(tr("Switches of a node"), self.switches.box)
        lay.addLayout(form)
        # the transient (spec 018, D2, D5)
        box = QGroupBox(tr("Transient flow"))
        tf = QFormLayout(box)
        self.transient = QCheckBox(tr("Each stage evolves over its time from the stage before"))
        self.transient.setChecked(f.transient)
        tf.addRow(self.transient)
        self.initial = QComboBox()
        self.initial.addItem(tr("The steady flow of the first stage"), "steady")
        self.initial.addItem(tr("A uniform pressure head"), "pressure_head")
        self.initial.addItem(tr("The head of a water table"), "water_table")
        self.initial.setCurrentIndex(max(self.initial.findData(f.initial), 0))
        tf.addRow(tr("Initial field"), self.initial)
        self.p0 = KeptEdit(f.initial_pressure_head, length, needed=True)
        tf.addRow(units.titled(m, "Initial pressure head", "length"), self.p0)
        self.surface = QComboBox()                               # spec 041, D18
        for s in m.water_surfaces:
            if s.kind == md.WATER_TABLE:
                self.surface.addItem(s.name or s.id, s.id)
        self.surface.setCurrentIndex(max(self.surface.findData(f.initial_surface), 0))
        tf.addRow(tr("Initial water table"), self.surface)
        self._transient_form = tf
        self.time_steps = Number(m, float(f.time_steps), Q.DIMENSIONLESS, decimals=0, lo=0,
                                 hi=100000)
        tf.addRow(tr("Time steps of a stage (0: automatic)"), self.time_steps.box)
        self.step_iterations = Number(m, float(f.step_iterations), Q.DIMENSIONLESS, decimals=0,
                                      lo=1, hi=100000)
        tf.addRow(tr("Picard passes of a time step"), self.step_iterations.box)
        tf.addRow(_note(tr("The time of each stage is in Analysis > Stages; every "
                           "material of the flow needs its mv, and its retention unless it "
                           "stays saturated.")))
        lay.addWidget(box)
        self.transient.toggled.connect(self._visible)
        self.initial.currentIndexChanged.connect(self._visible)
        self._visible()
        d = md.FlowSettings()
        lay.addWidget(_note(tr("The core's defaults: tolerance %s %s, %d passes, relaxation "
                               "%g, max(25, ⌈10/w⌉) switches. They go with the result.")
                            % (units.number(d.tolerance * length), unit, d.max_iterations,
                               d.relaxation)))
        self.error = QLabel("")
        self.error.setWordWrap(True)
        lay.addWidget(self.error)
        lay.addWidget(_buttons(self, self._accept))
        fit(self, QSize(460, 460))

    def _visible(self) -> None:
        on = self.transient.isChecked()
        for w in (self.initial, self.time_steps.box, self.step_iterations.box):
            w.setEnabled(on)
        self.p0.setEnabled(on and self.initial.currentData() == "pressure_head")
        table = self.initial.currentData() == "water_table"
        row_on(self._transient_form, self.surface, on and table and self.surface.count() > 0,
               tr("The model has no water table: Groundwater > Add Water Table.")
               if on and table else
               tr("Only with the head of a water table as the initial field."))

    def changes(self) -> dict:
        f = self.model.flow
        out = {"tolerance": self.tolerance.read(empty=False),
               "max_iterations": int(round(self.iterations.value())),
               "relaxation": self.relaxation.value(),
               "transient": self.transient.isChecked(),
               "time_steps": int(round(self.time_steps.value())),
               "step_iterations": int(round(self.step_iterations.value()))}
        initial = self.initial.currentData()
        out["initial"] = initial
        if initial == "pressure_head":
            out["initial_pressure_head"] = self.p0.read(empty=False)
        elif initial == "water_table" and self.surface.currentData() is not None:
            out["initial_surface"] = self.surface.currentData()
        out = {k: v for k, v in out.items() if v != getattr(f, k)}
        if self.core_switches.isChecked():
            if f.max_switches is not None:
                out["core_switches"] = True
        else:
            n = int(round(self.switches.value()))
            if n != f.max_switches:
                out["max_switches"] = n
        return out

    def _accept(self) -> None:
        try:
            changes = self.changes()
        except ValueError:
            not_a_number(self)
            return
        refused = self._apply(changes) if changes else None
        if refused:
            self.error.setText(refused)
            return
        self.accept()


class DischargeSectionsDialog(QDialog):
    """``apply(kwargs)`` does ``discharge_section_delete``; the refusal's
    text, or None."""

    def __init__(self, m: md.Model, apply: Callable[[dict], Optional[str]], parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Discharge Sections"))
        self.model, self._apply = m, apply
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr("A discharge section is a polyline out of the mesh: the flux "
                               "across it is positive to the left of the way it was drawn. "
                               "Draw one with Groundwater > Add Discharge Section.")))
        self.table = QTableWidget(len(m.discharge_sections), 2)
        self.table.setHorizontalHeaderLabels([tr("Name"), tr("Vertices")])
        for k, d in enumerate(m.discharge_sections):
            self.table.setItem(k, 0, QTableWidgetItem(d.name or "-"))
            self.table.setItem(k, 1, QTableWidgetItem(", ".join(str(v) for v in d.vertices)))
        lay.addWidget(self.table)
        delete = QPushButton(tr("Delete the section selected"))
        delete.clicked.connect(self._delete)
        lay.addWidget(delete)
        self.error = QLabel("")
        lay.addWidget(self.error)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(self.reject)
        lay.addWidget(close)
        fit(self, QSize(520, 300))

    def _delete(self) -> None:
        k = self.table.currentRow()
        if k < 0:
            self.error.setText(tr("Select a row first."))
            return
        refused = self._apply({"section": k})
        if refused:
            self.error.setText(refused)
            return
        self.accept()


def flow_run_text(got: dict, m: Optional[md.Model] = None) -> str:
    """What ``flow_run`` said, as the dialog shows it, in the units of ``m``."""
    lines = []
    (length, lu), (flow, fu) = units.measure(m, "length"), units.measure(m, "flow")
    for s in got["stages"]:
        b = s["balance"]
        lines.append(tr("Stage %s") % s["stage"])
        lines.append("  " + (tr("converged in %d passes") if s["converged"]
                             else tr("NOT converged after %d passes")) % s["iterations"])
        if s["head"] is not None:
            lines.append("  " + tr("total head from %.6g to %.6g %s")
                         % (*(h * length for h in s["head"]), lu))
        lines.append("  " + tr("in %.6g, out %.6g, imbalance %.3g %s")
                     % (b["inflow"] * flow, b["outflow"] * flow, b["imbalance"] * flow, fu))
        lines.append("  " + tr("nodes of the seepage face held at P = 0: %d")
                     % len(s["seepage_face"]))
        for sec in s["sections"]:
            lines.append("  " + tr("section %s: %.6g %s") % (sec["name"] or "-",
                                                            sec["flux"] * flow, fu))
    return "\n".join(lines) if lines else tr(
        "No stage has flow: no material takes its pore pressure from it. Choose Finite-element "
        "flow as the pore pressure of a material (Groundwater > Hydraulic Properties, or Water in "
        "Properties > Define Materials).")


class FlowRunDialog(QDialog):
    """What ``flow_run`` said, to read."""

    def __init__(self, got: dict, parent=None, model: Optional[md.Model] = None,
                 of_results: bool = False):
        super().__init__(parent)
        self.setWindowTitle(tr("Flow of the Stage") if of_results else tr("Compute Flow Only"))
        lay = QVBoxLayout(self)
        lay.addWidget(_note(
            tr("The flow of the stage shown. Its fields: Flow > Total Head, and the group Flow "
               "of the list of quantities.") if of_results else
            tr("The flow of every stage, without the stresses. Nothing is written: to see its "
               "fields, Analysis > Compute, and then Flow > Total Head in Interpret.")))
        self.text = QPlainTextEdit(flow_run_text(got, model))
        self.text.setReadOnly(True)
        lay.addWidget(self.text)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(self.reject)
        lay.addWidget(close)
        fit(self, QSize(520, 360))
