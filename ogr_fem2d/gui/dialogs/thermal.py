# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The heat of the model (spec 029, T8; D6, D8-D16, D19, D22): the dialogs of
the menu Thermal.

* **Thermal Settings**: whether there is a thermal analysis, steady or
  transient, where it starts, theta, the capacity, the steps of a stage and
  how they grow, and the iteration of a table, with the defaults said. ONE
  ``thermal_settings``.
* **Thermal Properties**: of one material at a time, its conductivity k1,
  k2/k1 and the angle of k1, or a table of k1 with the temperature; its
  heat capacity rho c, its source and its own initial temperature; and
  **the water that freezes** (spec 033, D18): its water, the curve of its
  unfrozen fraction, the latent heat, the capacity and the law of its
  conductivity. ONE ``thermal_property_set``. The Thermal Settings carry the
  constants of the water and of the ice (D13).
* **Add Thermal Condition**: its kind, its value, the coefficient of a
  convection and a function of time; the condition goes where the next
  clicks put it (a segment or a vertex), as the restraints.
* **Thermal Conditions**: every condition with its value and whether it
  acts in the stage shown; a change is ONE ``thermal_condition_set`` from
  that stage on (or in it only), with the value at the end of the span of a
  temperature (spec 041, D9); a row is deleted with
  ``thermal_condition_delete``.
* **Heat Transfer Sections**: the sections drawn, deleted with
  ``heat_section_delete``.
* **Compute Heat Only** and **Heat of the Stage**: what ``thermal_run`` or
  ``thermal_results`` said, to read.
* **Temperature Grids** and **Climates** (spec 035, D25): a grid of
  temperatures (its points and its method), ONE ``temperature_grid_set`` or
  ``temperature_grid_delete``; a climate of the surface balance, ONE
  ``climate_set`` or ``climate_delete``. The static temperature in Thermal
  Settings, the grid of a material in Thermal Properties, the thermosyphon,
  the surface balance, the n-factors and the function of h in Add Thermal
  Condition.

Units: SI (D12). A refusal is said in the dialog, which stays open.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QSize
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
                               QGroupBox, QLabel, QPlainTextEdit, QPushButton,
                               QTableWidget, QTableWidgetItem, QVBoxLayout)

from ogr_ui.i18n import tr

from ...model import model as md
from ...model.report_messages import thermal_warnings
from .. import i18n as fem_i18n
from .flow import _buttons, _checked, _note, _text
from .fields import KeptEdit, PointsEdit, fixed_item
from .frame import RowsDeleted, Unapplied, fit, not_a_number, numbers_in

#: the kinds of a thermal condition, as the dialog says them
KINDS = ((md.THERMAL_TEMPERATURE, "Temperature (°C)"),
         (md.THERMAL_FLUX, "Heat flux on a segment (W/m², positive into the ground)"),
         (md.THERMAL_NODAL_FLUX, "Heat flux at a vertex (W per metre, of the whole ring in "
                                 "axisymmetry; positive into the ground)"),
         (md.THERMAL_CONVECTION, "Convection on a segment (temperature of the medium, °C)"),
         (md.THERMAL_THERMOSYPHON, "Thermosyphon on a segment (temperature of the air, °C)"),
         (md.THERMAL_SURFACE, "Surface energy balance on a segment (its climate)"))
#: the methods of a temperature grid (spec 035, D7), as the dialog says them
GRID_METHODS = (("inverse_distance", "Inverse distance"),
                ("tin", "Triangles (TIN)"),
                ("thin_plate_spline", "Thin plate spline (reproduces a plane)"),
                ("linear_by_elevation", "Linear with the elevation"))
#: the numbers of a climate (spec 035, D19), as the dialog says them: (key, label,
#: the key of its function of time or None)
CLIMATE_NUMBERS = (
    ("air", "Air temperature (°C)", "air_function"),
    ("wind", "Wind speed at the reference height (m/s)", "wind_function"),
    ("albedo", "Albedo", "albedo_function"),
    ("emissivity_soil", "Emissivity of the soil ε_s", None),
    ("emissivity_air", "Emissivity of the air ε_a", None),
    ("air_capacity", "Heat capacity of the air C_a (J/m³/°C)", None),
    ("reference_height", "Reference height z_ref (m)", None),
    ("displacement", "Displacement d (m)", None),
    ("roughness_heat", "Roughness for the heat z_H (m)", None),
    ("roughness_momentum", "Roughness for the momentum z_m (m)", None),
    ("solar", "Solar radiation measured (W/m²)", "solar_function"),
    ("latitude", "Latitude (degrees, north positive)", None),
    ("day", "Day of the year at t = 0", None),
    ("sunshine", "Fraction of sunshine n/N", "sunshine_function"),
    ("a_s", "Ångström's a_s", None),
    ("b_s", "Ångström's b_s", None),
    ("evaporation", "Evaporation (m/s of water)", "evaporation_function"))
STABILITIES = (("richardson", "Corrected by the Richardson number"),
               ("neutral", "Neutral"))
SOLAR = (("measured", "Measured"), ("calculated", "Calculated by the FAO-56"))
#: the constants of the water and of the ice (spec 033, D13), as the dialog says them
CONSTANTS = (("water_density", "Density of water ρ_w (kg/m³)"),
             ("latent_heat", "Latent heat of fusion L (J/kg)"),
             ("water_heat", "Specific heat of water c_w (J/kg/°C)"),
             ("ice_heat", "Specific heat of ice c_i (J/kg/°C)"),
             ("water_conductivity", "Conductivity of water k_w (W/m/°C)"),
             ("ice_conductivity", "Conductivity of ice k_i (W/m/°C)"))
#: the curves, the capacities and the laws of the water that freezes (spec 033), said
CURVES = (("linear", "Linear between the liquidus and the solidus"),
          ("exponential", "Exponential (McKenzie et al. 2007)"),
          ("table", "A table of the unfrozen fraction"),
          ("anderson_tice", "Anderson and Tice, of the specific surface (Côté and Konrad 2005)"),
          ("retention", "From the retention of its hydraulic property (Dall'Amico et al. 2011)"))
#: where its water content comes from (spec 041, D10)
CONTENTS = ((md.CONTENT_GIVEN, "Given"), (md.CONTENT_FLOW, "That of the flow of the stage"))
CAPACITIES = (("constant", "The heat capacity ρc above, frozen or not"),
              ("components", "By components: solids, water and ice (TM 5-852-6)"))
LAWS = (("", "The conductivity above (constant or its table)"),
        ("johansen", "Johansen's law"), ("cote_konrad", "Côté and Konrad's law"))
TEXTURES = (("coarse", "Coarse"), ("fine", "Fine"))
DRY = (("natural", "Natural soil"), ("crushed", "Crushed rock"))
#: the boxes of numbers of the water, with their labels
WATER_NUMBERS = (("porosity", "Porosity n"), ("content", "Water content θ (water and ice, ≤ n)"),
                 ("dry_density", "Dry density ρ_d (kg/m³)"), ("liquidus", "Liquidus T_f (°C)"),
                 ("solidus", "Solidus T_s (°C)"), ("width", "Width w (°C)"),
                 ("residual", "Residual unfrozen fraction"),
                 ("solid_heat", "Specific heat of the solids c_s (J/kg/°C)"),
                 ("solid_conductivity", "Conductivity of the particles k_s (W/m/°C)"),
                 ("kappa_unfrozen", "κ unfrozen"), ("kappa_frozen", "κ frozen"),
                 ("chi", "χ of the dry soil (W/m/°C)"), ("eta", "η of the dry soil"),
                 ("quartz", "Quartz content q (0 to 1; in place of k_s)"),
                 ("surface", "Specific surface S_s (m²/g)"))
#: their short names on the canvas
SHORT = {md.THERMAL_TEMPERATURE: "T", md.THERMAL_FLUX: "q", md.THERMAL_NODAL_FLUX: "Q",
         md.THERMAL_CONVECTION: "h", md.THERMAL_THERMOSYPHON: "TS", md.THERMAL_SURFACE: "G"}


class ThermalSettingsDialog(QDialog):
    """``apply(kwargs)`` does ``thermal_settings``; the refusal's text, or
    None."""

    def __init__(self, m: md.Model, apply: Callable[[dict], Optional[str]], parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Thermal Settings"))
        self.model, self._apply = m, apply
        s = m.thermal
        lay = QVBoxLayout(self)
        self.enabled = QCheckBox(tr("Thermal analysis: the heat of every stage is solved with "
                                    "the calculation"))
        self.enabled.setChecked(s.enabled)
        lay.addWidget(self.enabled)
        box = QGroupBox(tr("Transient"))
        form = QFormLayout(box)
        self.transient = QCheckBox(tr("Each stage evolves over its time from the stage before"))
        self.transient.setChecked(s.transient)
        form.addRow(self.transient)
        self.initial = QComboBox()
        self.initial.addItem(tr("A uniform temperature"), md.THERMAL_UNIFORM)
        self.initial.addItem(tr("The steady state of the first stage"), md.THERMAL_STEADY)
        self.initial.setCurrentIndex(max(self.initial.findData(s.initial), 0))
        form.addRow(tr("Initial field"), self.initial)
        self.t0 = KeptEdit(s.initial_temperature)
        form.addRow(tr("Initial temperature (°C; no default)"), self.t0)
        self.theta = KeptEdit(s.theta, needed=True)
        form.addRow(tr("θ of the scheme (1/2 to 1)"), self.theta)
        self.lumped = QCheckBox(tr("Lumped capacity (at the nodes)"))
        self.lumped.setChecked(s.lumped)
        form.addRow(self.lumped)
        self.steps = KeptEdit(s.steps, needed=True, whole=True)
        form.addRow(tr("Steps of a stage"), self.steps)
        self.growth = KeptEdit(s.growth, needed=True)
        form.addRow(tr("Growth of each step over the one before"), self.growth)
        form.addRow(_note(tr("The time of each stage is in Analysis > Stages; every "
                             "material of a transient needs its heat capacity.")))
        lay.addWidget(box)
        picard = QGroupBox(tr("A conductivity given by a table"))
        pf = QFormLayout(picard)
        self.tolerance = KeptEdit(s.tolerance, needed=True)
        pf.addRow(tr("Tolerance (°C)"), self.tolerance)
        self.iterations = KeptEdit(s.max_iterations, needed=True, whole=True)
        pf.addRow(tr("Passes"), self.iterations)
        lay.addWidget(picard)
        # spec 033 (D13): the constants of the water and of the ice, with their source
        water = QGroupBox(tr("The water and the ice (the water that freezes)"))
        wf = QFormLayout(water)
        self.constants = {}
        for key, label in CONSTANTS:
            self.constants[key] = KeptEdit(getattr(s, key), needed=True)
            wf.addRow(tr(label), self.constants[key])
        wf.addRow(_note(tr("ρ_w, L, c_w and c_i: Tubini et al. (2021), Table E1; k_w and k_i: "
                           "Côté and Konrad (2004). They go with the result.")))
        lay.addWidget(water)
        # spec 034 (D13): the heat the water carries
        flowing = QGroupBox(tr("The water that flows"))
        ff = QFormLayout(flowing)
        self.advection = QCheckBox(tr("Advection: the flow of the water carries heat (forced "
                                      "convection)"))
        self.advection.setChecked(s.advection)
        ff.addRow(self.advection)
        ff.addRow(_note(tr("With the Darcy velocity of the flow of each stage (Groundwater) and "
                           "ρ_w c_w of the constants above; every stage of the heat needs its flow. "
                           "Where the cell Péclet number passes 1 the temperatures may oscillate, "
                           "and it is said. It goes with the result.")))
        lay.addWidget(flowing)
        # spec 035 (D10): the static temperature
        still = QGroupBox(tr("Without heat transfer"))
        sf = QFormLayout(still)
        self.static = QCheckBox(tr("Static temperature: no heat is solved"))
        self.static.setChecked(s.static)
        sf.addRow(self.static)
        sf.addRow(_note(tr("Every stage takes the temperature given by its materials (their "
                           "grid, their own initial temperature, or the model's), for the "
                           "results and the thermal strain. Not transient, without advection "
                           "and without active thermal conditions.")))
        lay.addWidget(still)
        d = md.ThermalSettings()
        lay.addWidget(_note(tr("The defaults: θ = %g (implicit), the consistent capacity, %d "
                               "equal steps, tolerance %g °C and %d passes. A boundary without a "
                               "thermal condition is adiabatic. They go with the result.")
                            % (d.theta, d.steps, d.tolerance, d.max_iterations)))
        self.error = QLabel("")
        self.error.setWordWrap(True)
        lay.addWidget(self.error)
        lay.addWidget(_buttons(self, self._accept))
        self.transient.toggled.connect(self._visible)
        self.initial.currentIndexChanged.connect(self._visible)
        self._visible()
        fit(self, QSize(480, 520))

    def _visible(self) -> None:
        on = self.transient.isChecked()
        for w in (self.initial, self.theta, self.lumped, self.steps, self.growth):
            w.setEnabled(on)
        self.t0.setEnabled(on and self.initial.currentData() == md.THERMAL_UNIFORM)

    def changes(self) -> dict:
        s = self.model.thermal
        out = {"enabled": self.enabled.isChecked(), "transient": self.transient.isChecked(),
               "initial": self.initial.currentData(), "theta": self.theta.read(empty=False),
               "lumped": self.lumped.isChecked(), "steps": int(self.steps.read(empty=False)),
               "growth": self.growth.read(empty=False),
               "tolerance": self.tolerance.read(empty=False),
               "max_iterations": int(self.iterations.read(empty=False)),
               "advection": self.advection.isChecked(), "static": self.static.isChecked()}
        for key, box in self.constants.items():
            out[key] = box.read(empty=False)
        t0 = self.t0.read()
        if t0 is not None:
            out["initial_temperature"] = t0
        return {k: v for k, v in out.items() if v != getattr(s, k)}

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


class ThermalPropertyDialog(Unapplied, QDialog):
    """``apply(kwargs)`` does ``thermal_property_set``; the refusal's text,
    or None."""

    def __init__(self, m: md.Model, apply: Callable[[dict], Optional[str]], parent=None,
                 material: Optional[str] = None,
                 again: Optional[Callable[[], md.Model]] = None):
        super().__init__(parent)
        self.setWindowTitle(tr("Thermal Properties"))
        self.model, self._apply, self._again = m, apply, again
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr("The conduction of heat of a material. Every material in the "
                               "domain of a stage needs its conductivity, which has no default; "
                               "a transient needs its heat capacity too.")))
        form = QFormLayout()
        self.material = QComboBox()
        for x in m.materials:
            self.material.addItem(x.name or x.id, x.id)
        form.addRow(tr("Material"), self.material)
        # above what it empties (spec 040, D16): marked, there is nothing to write
        self.clear = QCheckBox(tr("No thermal property"))
        form.addRow(self.clear)
        self.clear.toggled.connect(self._clear_visible)
        self.conductivity = KeptEdit()
        form.addRow(tr("Conductivity k1 (W/m/°C)"), self.conductivity)
        self.ratio = KeptEdit()
        form.addRow(tr("Ratio k2/k1"), self.ratio)
        self.angle = KeptEdit()
        form.addRow(tr("Angle of k1 from x (degrees, anticlockwise)"), self.angle)
        self.table = PointsEdit("T", "k1")
        self.table.setPlaceholderText(tr("T (°C), k1 (W/m/°C): one point per line; empty, k1 "
                                         "constant"))
        form.addRow(tr("Conductivity with the temperature"), self.table)
        self.capacity = KeptEdit()
        form.addRow(tr("Heat capacity ρc (J/m³/°C)"), self.capacity)
        self.source = KeptEdit()
        form.addRow(tr("Source of heat (W/m³)"), self.source)
        self.initial = KeptEdit()
        form.addRow(tr("Its own initial temperature (°C; empty, the model's)"), self.initial)
        # spec 035 (D7, D8): its temperature from a grid
        self.grid = QComboBox()
        self.grid.addItem(tr("None"), "")
        for g in m.temperature_grids:
            self.grid.addItem(g.name or g.id, g.id)
        self.grid.setToolTip(tr("The temperature given by a grid (Thermal > Temperature Grids): "
                                "the start of a transient, or the static one, in place of its "
                                "own initial temperature."))
        form.addRow(tr("Its temperature from a grid"), self.grid)
        # spec 030 (D5, D10): the thermal expansion of the material
        self.expansion = KeptEdit()
        self.expansion.setToolTip(tr(
            "The linear thermal expansion α. With it the temperature of every stage after the "
            "first strains the material in the stress analysis, measured from the end of the "
            "first stage; in plane strain with its component out of the plane. 0: none."))
        form.addRow(tr("Thermal expansion α (1/°C)"), self.expansion)
        lay.addLayout(form)
        # spec 033 (D6-D10, D18): the water that freezes
        self.water = QGroupBox(tr("Water that freezes"))
        self.water.setCheckable(True)
        self.water.setToolTip(tr(
            "Its latent heat and its unfrozen water make a front of freezing or of thawing "
            "advance; a transient with it needs θ = 1 and the lumped capacity (Thermal "
            "Settings)."))
        wf = QFormLayout(self.water)
        self.boxes = {}
        self.combos = {}
        for key, items in (("curve", CURVES), ("capacity", CAPACITIES), ("law", LAWS),
                           ("texture", TEXTURES), ("dry", DRY), ("content_source", CONTENTS)):
            combo = QComboBox()
            for value, label in items:
                combo.addItem(tr(label), value)
            self.combos[key] = combo
        for key, label in WATER_NUMBERS:
            self.boxes[key] = KeptEdit()
        self.combos["content_source"].setToolTip(tr(
            "With that of the flow, each element takes the water content its retention gives at "
            "the pressure of the flow of the stage (of a transient flow, at its end): the "
            "material needs its retention (Hydraulic Properties), and every stage its flow."))
        rows = (("porosity", None), ("content_source", "Water content"), ("content", None),
                ("dry_density", None),
                ("curve", "Curve of the unfrozen fraction"), ("liquidus", None),
                ("solidus", None), ("width", None), ("surface", None), ("residual", None),
                ("table", "Unfrozen fraction with the temperature"),
                ("latent", None), ("capacity", "Heat capacity"), ("solid_heat", None),
                ("law", "Conductivity"), ("solid_conductivity", None), ("quartz", None),
                ("texture", "Johansen's texture"), ("dry", "Johansen's dry soil"),
                ("kappa_unfrozen", None), ("kappa_frozen", None), ("chi", None), ("eta", None))
        labels = dict(WATER_NUMBERS)
        self.water_table = PointsEdit("T", "f")
        self.water_table.setPlaceholderText(tr("T (°C), f (0 to 1): one point per line"))
        self.latent = QCheckBox(tr("Latent heat"))
        self._rows = {}
        for key, label in rows:
            widget = (self.boxes.get(key) or self.combos.get(key)
                      or {"table": self.water_table, "latent": self.latent}[key])
            if key == "latent":
                wf.addRow(widget)
            else:
                wf.addRow(tr(label or labels[key]), widget)
            self._rows[key] = widget
        wf.addRow(_note(tr("Frozen is a fraction below one. The liquidus is 0 °C and the "
                           "residual fraction 0 by default; they go with the result.")))
        lay.addWidget(self.water)
        for combo in self.combos.values():
            combo.currentIndexChanged.connect(self._water_visible)
        self.error = QLabel("")
        self.error.setWordWrap(True)
        lay.addWidget(self.error)
        lay.addWidget(_buttons(self, self._accept))
        if material is not None and self.material.findData(material) >= 0:
            self.material.setCurrentIndex(self.material.findData(material))
        self.material.currentIndexChanged.connect(lambda _k: self.turn_combo(self.material))
        self.turn_combo(self.material)
        fit(self, QSize(480, 480))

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

    def _clear_visible(self, *_a) -> None:
        """Without a thermal property there is nothing to write (rule 7)."""
        on = not self.clear.isChecked()
        why = "" if on else tr("The material has no thermal property: unmark it to give one.")
        for w in (self.conductivity, self.ratio, self.angle, self.table, self.capacity,
                  self.source, self.initial, self.grid, self.expansion, self.water):
            told = w.property("tooltip_of_its_own")
            if told is None:
                told = w.toolTip()
                w.setProperty("tooltip_of_its_own", told)
            w.setEnabled(on)
            w.setToolTip(told if on else why)

    def _show(self) -> None:
        x = self.model.material(self.material.currentData()) if self.material.count() else None
        p = (x.thermal if x is not None else None) or md.ThermalProperty()
        self.conductivity.put(p.conductivity)
        self.ratio.put(p.ratio)
        self.angle.put(p.angle)
        self.table.setPlainText("\n".join(f"{a!r}, {b!r}" for a, b in p.table))
        self.capacity.put(p.capacity)
        self.source.put(p.source)
        self.initial.put(p.initial)
        self.grid.setCurrentIndex(max(self.grid.findData(p.grid or ""), 0))
        self.expansion.put(p.expansion)
        self.clear.setChecked(x is not None and x.thermal is None)
        w = p.freezing
        self.water.setChecked(w is not None)
        w = w or md.FreezingWater()
        for key, box in self.boxes.items():
            box.put(getattr(w, key))
        for key, combo in self.combos.items():
            combo.setCurrentIndex(max(combo.findData(getattr(w, key)), 0))
        self.water_table.setPlainText("\n".join(f"{a!r}, {b!r}" for a, b in w.table))
        self.latent.setChecked(w.latent)
        self._water_visible()
        self._clear_visible()
        self.error.setText("")
        self.mark()

    def _water_visible(self) -> None:
        """Only the boxes of the curve, the capacity and the law chosen (rule 7)."""
        curve, capacity, law = (self.combos[k].currentData() for k in
                                ("curve", "capacity", "law"))
        own = curve in ("anderson_tice", "retention")     # the liquidus is of the curve
        shown = {"content": self.combos["content_source"].currentData() == md.CONTENT_GIVEN,
                 "solidus": curve == "linear", "width": curve == "exponential",
                 "table": curve == "table", "surface": curve == "anderson_tice",
                 "liquidus": not own, "residual": not own,
                 "solid_heat": capacity == "components",
                 "solid_conductivity": bool(law), "quartz": bool(law),
                 "texture": law == "johansen",
                 "dry": law == "johansen",
                 **{k: law == "cote_konrad" for k in ("kappa_unfrozen", "kappa_frozen", "chi",
                                                      "eta")}}
        for key, on in shown.items():
            self._rows[key].setEnabled(on)

    def changes(self) -> dict:
        """The arguments of ``thermal_property_set`` (ValueError when a box
        does not hold a number)."""
        out = {"material": self.material.currentData()}
        if self.clear.isChecked():
            return dict(out, clear=True)
        for key in ("conductivity", "ratio", "angle", "capacity", "source", "initial",
                    "expansion"):
            value = getattr(self, key).read()
            if value is not None:
                out[key] = value
        out["table"] = self.table.points()
        w = self.model.material(out["material"]).thermal if self.material.count() else None
        if self.grid.currentData() or (w is not None and w.grid):
            out["grid"] = self.grid.currentData()
        had = w is not None and w.freezing is not None
        if self.water.isChecked():
            out["freezing"] = self.water_changes()
        elif had:
            out["freezing"] = {}
        return out

    def water_changes(self) -> dict:
        """Every value of the water: those of the curve, the capacity and the law
        not chosen, empty (rule 7)."""
        out = {k: c.currentData() for k, c in self.combos.items()}
        for key, box in self.boxes.items():
            out[key] = box.read() if self._rows[key].isEnabled() else None
        defaults = md.FreezingWater()
        for key in ("liquidus", "residual"):           # empty: the model's default
            if out[key] is None:
                out[key] = getattr(defaults, key)
        if out["law"] != "johansen":
            out["texture"], out["dry"] = "coarse", "natural"
        out["table"] = self.water_table.points() if out["curve"] == "table" else []
        out["latent"] = self.latent.isChecked()
        return out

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


class ThermalConditionDialog(QDialog):
    """The condition to put: ``params()`` for ``thermal_condition_set``."""

    def __init__(self, m: md.Model, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Add Thermal Condition"))
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.kind = QComboBox()
        for key, text in KINDS:
            self.kind.addItem(tr(text), key)
        # its texts are long: the list opens as wide as they are, not the dialog
        self.kind.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.kind.setMinimumContentsLength(44)
        self.kind.view().setMinimumWidth(self.kind.view().sizeHintForColumn(0) + 30)
        form.addRow(tr("Kind"), self.kind)
        self.value = KeptEdit(0.0, needed=True)
        form.addRow(tr("Value"), self.value)
        # spec 041 (D9): a temperature that varies along the segments
        self.end_value = KeptEdit()
        self.end_value.setToolTip(tr(
            "Between the value, at the start of each segment clicked, and this one, at its end, "
            "the temperature is linear along it. Its start and its end are those of the boundary "
            "as it was drawn. Empty: the same value all along."))
        form.addRow(tr("Value at the end of the segment (empty: the same)"), self.end_value)
        self.h = KeptEdit(0.0, needed=True)
        form.addRow(tr("Coefficient h (W/m²/°C)"), self.h)
        self.function = QComboBox()
        self.function.addItem(tr("None: constant"), None)
        for f in m.dynamics.functions:
            self.function.addItem(f.name or f.id, f.id)
        form.addRow(tr("Function of time (it multiplies the value)"), self.function)
        # spec 035 (D9, D12, D13, D15)
        self.h_function = QComboBox()
        self.h_function.addItem(tr("None: constant"), None)
        for f in m.dynamics.functions:
            self.h_function.addItem(f.name or f.id, f.id)
        form.addRow(tr("Function of time of h (it multiplies h)"), self.h_function)
        self.n_freezing = KeptEdit(1.0, needed=True)
        form.addRow(tr("n-factor of freezing n_f (the value is the air's)"), self.n_freezing)
        self.n_thawing = KeptEdit(1.0, needed=True)
        form.addRow(tr("n-factor of thawing n_t"), self.n_thawing)
        self.maximum = KeptEdit(needed=True)
        form.addRow(tr("It works with the air at or below (°C; no default)"), self.maximum)
        self.difference = KeptEdit(needed=True)
        form.addRow(tr("and the ground warmer than the air by (°C; no default)"),
                    self.difference)
        self.climate = QComboBox()
        for c in m.climates:
            self.climate.addItem(c.name or c.id, c.id)
        form.addRow(tr("Climate (Thermal > Climates)"), self.climate)
        lay.addLayout(form)
        lay.addWidget(_note(tr("A boundary without a thermal condition is adiabatic; a vertex "
                               "rules over a segment at its node. Then click the segments or the "
                               "vertices [Esc: stop].")))
        self.error = QLabel("")
        lay.addWidget(self.error)
        lay.addWidget(_buttons(self, self._accept, "Place"))
        self.kind.currentIndexChanged.connect(self._visible)
        self._visible()
        fit(self, QSize(460, 260))

    def _visible(self) -> None:
        """Only the boxes of the kind chosen (rule 7)."""
        kind = self.kind.currentData()
        exchange = kind in (md.THERMAL_CONVECTION, md.THERMAL_THERMOSYPHON)
        self.h.setEnabled(exchange)
        self.h_function.setEnabled(exchange)
        for w in (self.n_freezing, self.n_thawing):
            w.setEnabled(kind == md.THERMAL_TEMPERATURE)
        self.end_value.setEnabled(kind == md.THERMAL_TEMPERATURE)
        for w in (self.maximum, self.difference):
            w.setEnabled(kind == md.THERMAL_THERMOSYPHON)
        surface = kind == md.THERMAL_SURFACE
        self.climate.setEnabled(surface)
        self.value.setEnabled(not surface)
        self.function.setEnabled(not surface)

    def params(self) -> dict:
        kind = self.kind.currentData()
        surface = kind == md.THERMAL_SURFACE
        out = {"kind": kind, "value": 0.0 if surface else float(self.value.text())}
        if kind in (md.THERMAL_CONVECTION, md.THERMAL_THERMOSYPHON):
            out["h"] = float(self.h.text())
            if self.h_function.currentData() is not None:
                out["h_function"] = self.h_function.currentData()
        if self.function.currentData() is not None and not surface:
            out["function"] = self.function.currentData()
        if kind == md.THERMAL_TEMPERATURE:
            nf, nt = float(self.n_freezing.text()), float(self.n_thawing.text())
            if (nf, nt) != (1.0, 1.0):
                out.update(n_freezing=nf, n_thawing=nt)
            end = self.end_value.read()
            if end is not None and end != out["value"]:
                out["end_value"] = end
        if kind == md.THERMAL_THERMOSYPHON:
            out.update(maximum=float(self.maximum.text()),
                       difference=float(self.difference.text()))
        if surface:
            if self.climate.currentData() is None:
                raise ValueError("no climate")
            out["climate"] = self.climate.currentData()
        return out

    def _accept(self) -> None:
        try:
            self.params()
        except ValueError:
            if self.climate.isEnabled() and self.climate.currentData() is None:
                self.error.setText(tr("No climate is chosen: give one in Thermal > Climates."))
            else:
                not_a_number(self)
            return
        self.accept()


class ThermalConditionsDialog(RowsDeleted, QDialog):
    """``apply(op, kwargs)`` does ``thermal_condition_set`` or
    ``thermal_condition_delete``; the refusal's text, or None."""
    KIND, WHERE, VALUE, ACTS, END = range(5)

    def __init__(self, m: md.Model, stage: int, apply: Callable[[str, dict], Optional[str]],
                 parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Thermal Conditions"))
        self.model, self.stage, self._apply = m, stage, apply
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr("In the stage %s: a change acts from it on, or in it only.")
                            % m.stages[stage].id))
        self.table = QTableWidget(len(m.thermal_conditions), 5)
        self.table.setHorizontalHeaderLabels([tr("Kind"), tr("Where"), tr("Value"), tr("Acts"),
                                              tr("Value at the end")])
        names = dict(KINDS)
        for k, c in enumerate(m.thermal_conditions):
            where = (f"{c.span.boundary} {c.span.start}-{c.span.end}" if c.span is not None
                     else str(c.vertex))
            self.table.setItem(k, 0, fixed_item(tr(names[c.kind])))
            self.table.setItem(k, 1, fixed_item(where))
            self.table.setItem(k, 2, QTableWidgetItem(_text(c.values[stage])))
            box = QTableWidgetItem()
            box.setCheckState(_checked(c.active[stage]))
            self.table.setItem(k, self.ACTS, box)
            # spec 041 (D9): only a temperature on a span has another value at its end
            if c.kind == md.THERMAL_TEMPERATURE and c.span is not None:
                self.table.setItem(k, self.END, QTableWidgetItem(
                    _text(c.end_values[stage]) if c.end_values
                    and c.end_values[stage] != c.values[stage] else ""))
            else:
                self.table.setItem(k, self.END, fixed_item(""))
        self.table.horizontalHeaderItem(self.END).setToolTip(tr(
            "Of a temperature on a segment: linear along it from its value, at its start. "
            "Empty: the same value all along."))
        self.table.horizontalHeader().moveSection(self.END, self.ACTS)     # by its value
        numbers_in(self.table, self.VALUE, self.END, needed=(self.VALUE,))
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
        """One ``thermal_condition_set`` per row that changed. What the table
        does not show (h, a climate, the n-factors, the rule of a
        thermosyphon) is not given: the operation keeps it."""
        m, k0 = self.model, self.stage
        ids = [s.id for s in m.stages]
        last = k0 + 1 if self.only.isChecked() else len(ids)
        out = []
        for k, c in enumerate(m.thermal_conditions):
            if self.table.isRowHidden(k):
                continue
            on = self.table.item(k, self.ACTS).checkState() == _checked(True)
            value = float(self.table.item(k, self.VALUE).text())
            typed = self.table.item(k, self.END).text().strip()
            end, had = float(typed) if typed else value, c.end_values or c.values
            if (on, value, end) == (c.active[k0], c.values[k0], had[k0]):
                continue
            active = [a if not (k0 <= i < last) else on for i, a in enumerate(c.active)]
            values = {ids[i]: value for i in range(k0, last)}
            where = ({"vertex": list(c.vertex)} if c.vertex is not None else
                     {"boundary": c.span.boundary, "start": list(c.span.start),
                      "end": list(c.span.end)})
            args = dict(condition=k, kind=c.kind, values=values, function=c.function,
                        name=c.name, active_stages=[i for i, a in zip(ids, active) if a],
                        **where)
            if c.end_values or end != value:
                ends = [end if k0 <= i < last else v for i, v in enumerate(had)]
                now = [value if k0 <= i < last else v for i, v in enumerate(c.values)]
                args["end_values"] = dict(zip(ids, ends)) if ends != now else {}
            out.append(args)
        return out

    def _accept(self) -> None:
        try:
            changes = self.changes()
        except ValueError:
            not_a_number(self)
            return
        for args in changes:
            refused = self._apply("thermal_condition_set", args)
            if refused:
                self.error.setText(refused)
                return
        for k in self.deleted():
            refused = self._apply("thermal_condition_delete", {"condition": k})
            if refused:
                self.error.setText(refused)
                return
        self.accept()


class HeatSectionsDialog(QDialog):
    """``apply(kwargs)`` does ``heat_section_delete``; the refusal's text,
    or None."""

    def __init__(self, m: md.Model, apply: Callable[[dict], Optional[str]], parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Heat Transfer Sections"))
        self.model, self._apply = m, apply
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr("A heat transfer section is a polyline: the heat across it is "
                               "positive to the left of the way it was drawn. Draw one with "
                               "Thermal > Add Heat Transfer Section.")))
        self.table = QTableWidget(len(m.heat_sections), 2)
        self.table.setHorizontalHeaderLabels([tr("Name"), tr("Vertices")])
        for k, d in enumerate(m.heat_sections):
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


def heat_text(got: dict) -> str:
    """What ``thermal_run`` or ``thermal_results`` said, as a dialog shows it."""
    lines = []
    for s in got["stages"]:
        n, b = s["notes"], s["balance"]
        lines.append(tr("Stage %s") % s["stage"])
        mode = tr("transient") if n.get("mode") == "transient" else tr("steady")
        lines.append("  " + (tr("%s, converged") if n.get("converged") else
                             tr("%s, NOT converged")) % mode)
        if "steps" in n:
            lines.append("  " + tr("%d steps from %.6g to %.6g s (θ = %g, %s capacity), the "
                                   "shortest %.4g s") % (
                n["steps"], n["start"], n["end"], n["theta"],
                tr("lumped") if n["capacity"] == "lumped" else tr("consistent"),
                n["smallest_step"]))
        if s["temperature"] is not None:
            lines.append("  " + tr("temperature from %.6g to %.6g °C") % tuple(s["temperature"]))
        lines.append("  " + tr("stored %.6g; entered by the temperatures %.6g, by convection "
                               "%.6g, by fluxes %.6g, by sources %.6g")
                     % (b.get("stored", 0.0), b.get("fixed", 0.0), b.get("convection", 0.0),
                        b.get("flux", 0.0), b.get("source", 0.0)))
        for sec in s["sections"]:
            lines.append("  " + tr("section %s: %.6g W per metre") % (sec["name"] or "-",
                                                                     sec["heat"]))
        for w in thermal_warnings(n):
            lines.append("  " + tr("warning: %s") % fem_i18n.say(w))
        for name in n.get("ignored", []):
            lines.append("  " + tr("%s does not touch the domain of the stage") % name)
        lines.append("  " + tr("A boundary without a thermal condition is adiabatic."))
    return "\n".join(lines) if lines else tr("No stage has heat: Thermal > Thermal Settings.")


class HeatTextDialog(QDialog):
    """What ``thermal_run`` or ``thermal_results`` said, to read."""

    def __init__(self, got: dict, title: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr(title))
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr("J per metre in a transient, W per metre in a steady state; the "
                               "whole ring in axisymmetry.")))
        self.text = QPlainTextEdit(heat_text(got))
        self.text.setReadOnly(True)
        lay.addWidget(self.text)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(self.reject)
        lay.addWidget(close)
        fit(self, QSize(560, 380))


class TemperatureGridsDialog(QDialog):
    """The grids of temperatures (spec 035, D7, D25): ``apply(op, kwargs)``
    does ``temperature_grid_set`` or ``temperature_grid_delete``; the
    refusal's text, or None."""

    def __init__(self, m: md.Model, apply: Callable[[str, dict], Optional[str]], parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Temperature Grids"))
        self.model, self._apply = m, apply
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr("A grid gives a material its temperature (Thermal Properties): the "
                               "start of a transient, or the static one. Its method has no "
                               "default; outside the hull of a TIN, or where a spline cannot be "
                               "solved, the core's secondary method answers, and it is said.")))
        form = QFormLayout()
        self.grid = QComboBox()
        self.grid.setEditable(True)
        for g in m.temperature_grids:
            self.grid.addItem(g.id, g.id)
        form.addRow(tr("Grid (a new name adds one)"), self.grid)
        self.method = QComboBox()
        self.method.addItem(tr("Choose a method"), "")
        for key, text in GRID_METHODS:
            self.method.addItem(tr(text), key)
        form.addRow(tr("Method"), self.method)
        lay.addLayout(form)
        self.points = PointsEdit("x", "y", "T")
        self.points.setPlaceholderText(tr("x (m), y (m), T (°C): one point per line"))
        lay.addWidget(self.points, 1)
        self.error = QLabel("")
        self.error.setWordWrap(True)
        lay.addWidget(self.error)
        buttons = _buttons(self, self._accept)
        self.delete_button = QPushButton(tr("Delete Grid"))
        buttons.addButton(self.delete_button, QDialogButtonBox.ButtonRole.DestructiveRole)
        self.delete_button.clicked.connect(self._delete)
        lay.addWidget(buttons)
        self.grid.currentIndexChanged.connect(self._show)
        self._show()
        fit(self, QSize(460, 460))

    def _show(self) -> None:
        g = next((x for x in self.model.temperature_grids
                  if x.id == self.grid.currentText().strip()), None)
        self.delete_button.setEnabled(g is not None)
        if g is None:
            return
        self.method.setCurrentIndex(max(self.method.findData(g.method), 0))
        self.points.setPlainText("\n".join(f"{x!r}, {y!r}, {t!r}" for x, y, t in g.points))

    def changes(self) -> dict:
        """The arguments of ``temperature_grid_set`` (ValueError when a line
        is not three numbers)."""
        out = {"grid": self.grid.currentText().strip(), "points_xyt": self.points.points()}
        if self.method.currentData():
            out["method"] = self.method.currentData()
        return out

    def _delete(self) -> None:
        refused = self._apply("temperature_grid_delete", {"grid": self.grid.currentText().strip()})
        if refused:
            self.error.setText(refused)
            return
        self.accept()

    def _accept(self) -> None:
        try:
            changes = self.changes()
        except ValueError:
            not_a_number(self)
            return
        if not changes["grid"]:
            self.error.setText(tr("The grid needs a name."))
            return
        refused = self._apply("temperature_grid_set", changes)
        if refused:
            self.error.setText(refused)
            return
        self.accept()


class ClimatesDialog(QDialog):
    """The climates of the surface energy balance (spec 035, D15-D19, D25):
    ``apply(op, kwargs)`` does ``climate_set`` or ``climate_delete``; the
    refusal's text, or None."""

    def __init__(self, m: md.Model, apply: Callable[[str, dict], Optional[str]], parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Climates"))
        self.model, self._apply = m, apply
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr(
            "The surface energy balance of Saito and Šimůnek (2009): G = (1 − α)S + ε_s ε_a σT_a⁴ − "
            "ε_s σT_s⁴ − C_a(T_s − T_a)/r_a − ρ_w L_w E, the heat into the ground. The values "
            "without a default are given; those of bare soil (d = 0, z_H = z_m = 0.001 m), the "
            "Richardson number, the FAO-56 a_s = 0.25 and b_s = 0.50 and no evaporation go with "
            "the result.")))
        form = QFormLayout()
        self.climate = QComboBox()
        self.climate.setEditable(True)
        for c in m.climates:
            self.climate.addItem(c.id, c.id)
        form.addRow(tr("Climate (a new name adds one)"), self.climate)
        self.stability = QComboBox()
        for key, text in STABILITIES:
            self.stability.addItem(tr(text), key)
        form.addRow(tr("Stability of the air"), self.stability)
        self.solar_method = QComboBox()
        for key, text in SOLAR:
            self.solar_method.addItem(tr(text), key)
        form.addRow(tr("Solar radiation"), self.solar_method)
        self.boxes, self.functions = {}, {}
        for key, label, fkey in CLIMATE_NUMBERS:
            self.boxes[key] = KeptEdit()
            form.addRow(tr(label), self.boxes[key])
            if fkey is not None:
                combo = QComboBox()
                combo.addItem(tr("None: constant"), None)
                for f in m.dynamics.functions:
                    combo.addItem(f.name or f.id, f.id)
                self.functions[fkey] = combo
                form.addRow(tr("   its function of time"), combo)
        lay.addLayout(form)
        self.error = QLabel("")
        self.error.setWordWrap(True)
        lay.addWidget(self.error)
        buttons = _buttons(self, self._accept)
        self.delete_button = QPushButton(tr("Delete Climate"))
        buttons.addButton(self.delete_button, QDialogButtonBox.ButtonRole.DestructiveRole)
        self.delete_button.clicked.connect(self._delete)
        lay.addWidget(buttons)
        self.climate.currentIndexChanged.connect(self._show)
        self.solar_method.currentIndexChanged.connect(self._visible)
        self._show()
        fit(self, QSize(520, 640))

    def _current(self):
        return next((c for c in self.model.climates if c.id == self.climate.currentText().strip()),
                    None)

    def _show(self) -> None:
        c = self._current()
        self.delete_button.setEnabled(c is not None)
        c = c or md.Climate("")
        for key, box in self.boxes.items():
            box.put(getattr(c, key))
        for key, combo in self.functions.items():
            combo.setCurrentIndex(max(combo.findData(getattr(c, key)), 0))
        self.stability.setCurrentIndex(max(self.stability.findData(c.stability), 0))
        self.solar_method.setCurrentIndex(max(self.solar_method.findData(c.solar_method), 0))
        self._visible()

    def _visible(self) -> None:
        """Only the boxes of the solar radiation chosen (rule 7)."""
        measured = self.solar_method.currentData() == "measured"
        self.boxes["solar"].setEnabled(measured)
        self.functions["solar_function"].setEnabled(measured)
        for key in ("latitude", "day", "sunshine", "a_s", "b_s"):
            self.boxes[key].setEnabled(not measured)
        self.functions["sunshine_function"].setEnabled(not measured)

    def changes(self) -> dict:
        """The arguments of ``climate_set`` (ValueError when a box does not
        hold a number)."""
        values = {"stability": self.stability.currentData(),
                  "solar_method": self.solar_method.currentData()}
        for key, box in self.boxes.items():
            values[key] = box.read() if box.isEnabled() else None
        for key in ("a_s", "b_s", "displacement", "roughness_heat", "roughness_momentum",
                    "evaporation"):
            if values[key] is None:                      # empty: the default
                values[key] = getattr(md.Climate(""), key)
        for key, combo in self.functions.items():
            values[key] = combo.currentData() if combo.isEnabled() else None
        return {"climate": self.climate.currentText().strip(), "values": values}

    def _delete(self) -> None:
        refused = self._apply("climate_delete", {"climate": self.climate.currentText().strip()})
        if refused:
            self.error.setText(refused)
            return
        self.accept()

    def _accept(self) -> None:
        try:
            changes = self.changes()
        except ValueError:
            not_a_number(self)
            return
        if not changes["climate"]:
            self.error.setText(tr("The climate needs a name."))
            return
        refused = self._apply("climate_set", changes)
        if refused:
            self.error.setText(refused)
            return
        self.accept()
