# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The dialogs of the complements of the slope analysis (spec 020, D17).

* ``SeismicDialog`` (Loading > Seismic Loading...): a table of the stages
  with kh and kv of each, x to the right and y up, as the program's axes
  (D5); a row changed calls ``stage_seismic`` for its stage. What it says:
  the force is gamma (kh, kv - 1) on the weight of the ground, not on the
  loads, the ponded water or the supports (D6), and the coefficients are
  totals by stage: a stage left at 0 has none.
* ``CrackWaterDialog`` (Boundaries > Tension Crack Water...): the tension
  cracks of the model, each with its water (dry, filled, a percentage,
  below an elevation, to a depth, and up to a water table or a piezometric
  line, which its last cell names: the core's modes, D3 and spec 041, D3); a
  row changed
  calls ``tension_crack_set``.
* ``VariationsDialog`` (the button of Define Materials): the variations
  with depth of a material, one row per parameter (E, c), with its
  reference (a datum or the top of the layer), the datum, the rate with
  the depth and the cut-off (D13); Apply calls ``material_set`` with the
  whole list.

The lengths, the cut-off and the rate are shown and read in the units of the
model (spec 040, D4); a cell not touched gives its value back as it was.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QGroupBox, QHBoxLayout,
                               QHeaderView, QLabel, QPushButton, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)

from ogr_ui.i18n import tr

from ...model import model as md
from .. import units
from .fields import KeptCells, fixed_item
from .frame import fit, not_a_number, numbers_in


def _note(text: str) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    return label


def _read(text: str, allow_empty: bool = True) -> Optional[float]:
    text = text.strip()
    if not text:
        if allow_empty:
            return None
        raise ValueError("empty")
    return float(text)


def _buttons(dialog, accept) -> QDialogButtonBox:
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                               | QDialogButtonBox.StandardButton.Cancel)
    buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("Apply"))
    buttons.accepted.connect(accept)
    buttons.rejected.connect(dialog.reject)
    return buttons


# ------------------------------------------------------------------ the seismic
class SeismicDialog(QDialog):
    """kh and kv of every stage (spec 020, D5, D6). ``apply(kwargs)`` does
    ``stage_seismic`` for one stage; the refusal's text, or None."""

    def __init__(self, m: md.Model, apply: Callable[[dict], Optional[str]], parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Seismic Loading"))
        self.model, self._apply = m, apply
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr(
            "The pseudo-static coefficients of each stage, in the axes of the model: kh positive "
            "to the right (+x), kv positive up (+y). The body force of every point of the ground "
            "is γ (kh, kv − 1), with the unit weight its stage gives it; the loads, the ponded "
            "water and the supports carry none. They are totals by stage: a stage at 0 has "
            "none. A slope that fails to the left takes kh < 0.")))
        self.table = QTableWidget(len(m.stages), 3)
        self.table.setHorizontalHeaderLabels([tr("Stage"), tr("kh"), tr("kv")])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        for k, s in enumerate(m.stages):
            self.table.setItem(k, 0, fixed_item(s.name or s.id))
            self.table.setItem(k, 1, QTableWidgetItem(units.number(s.kh, "g")))
            self.table.setItem(k, 2, QTableWidgetItem(units.number(s.kv, "g")))
        numbers_in(self.table, 1, 2, needed=(1, 2))
        lay.addWidget(self.table)
        self.error = QLabel("")
        self.error.setWordWrap(True)
        lay.addWidget(self.error)
        lay.addWidget(_buttons(self, self._accept))
        fit(self, QSize(420, 300))

    def changes(self) -> list[dict]:
        """The ``stage_seismic`` calls, one per stage that changed
        (ValueError when a cell does not hold a number)."""
        out = []
        for k, s in enumerate(self.model.stages):
            kh = _read(self.table.item(k, 1).text(), allow_empty=False)
            kv = _read(self.table.item(k, 2).text(), allow_empty=False)
            if (kh, kv) != (s.kh, s.kv):
                out.append({"stage": s.id, "kh": kh, "kv": kv})
        return out

    def _accept(self) -> None:
        try:
            changes = self.changes()
        except ValueError:
            not_a_number(self)
            return
        for c in changes:
            refused = self._apply(c)
            if refused:
                self.error.setText(refused)
                return
        self.accept()


# ---------------------------------------------------------------- the cracks
#: the water of a crack (D3), as shown
CRACK_WATER_NAMES = ((md.CRACK_DRY, "Dry"), (md.CRACK_FILLED, "Filled"),
                     (md.CRACK_PERCENT, "Percentage filled"),
                     (md.CRACK_ELEVATION, "Filled below an elevation"),
                     (md.CRACK_DEPTH, "Filled to a depth"),
                     (md.CRACK_WATER_TABLE, "Up to a water table"),
                     (md.CRACK_PIEZOMETRIC, "Up to a piezometric line"))


class CrackWaterDialog(QDialog):
    """The water of every tension crack (spec 020, D3). ``apply(kwargs)``
    does ``tension_crack_set``; the refusal's text, or None."""

    def __init__(self, m: md.Model, apply: Callable[[dict], Optional[str]], parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Tension Crack Water"))
        self.model, self._apply = m, apply
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr(
            "Above a tension crack the ground has no tensile strength (σt = 0 of Mohr-Coulomb, "
            "d = 0 of the power curve). The water of the crack is a pore pressure in that zone, "
            "γw times the depth below its level, the larger with any other; the level lies "
            "between the bottom of the crack (its line) and the ground. The zone acts wherever "
            "it is drawn: under the toe it also weakens the passive side, so draw it where "
            "cracks are expected, behind the crest.")))
        self.lines = [b for b in m.boundaries if b.kind == md.TENSION_CRACK]
        given = {c.boundary: c for c in m.tension_cracks}
        self.table = QTableWidget(len(self.lines), 6)
        length, unit = units.measure(m, "length")
        self.table.setHorizontalHeaderLabels([tr("Crack"), tr("Water"), tr("Percentage"),
                                              f"{tr('Elevation')} ({unit})",
                                              f"{tr('Depth')} ({unit})", tr("Water surface")])
        self.cells = KeptCells(self.table)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.modes, self.surfaces = [], []
        for k, b in enumerate(self.lines):
            c = given.get(b.id, md.TensionCrack(b.id))
            self.table.setItem(k, 0, fixed_item(b.name or b.id))
            box = QComboBox()
            for key, text in CRACK_WATER_NAMES:
                box.addItem(tr(text), key)
            box.setCurrentIndex(max(box.findData(c.water), 0))
            self.table.setCellWidget(k, 1, box)
            self.modes.append(box)
            self.table.setItem(k, 2, QTableWidgetItem(units.number(c.percent, "g")))
            self.cells.put(k, 3, c.elevation, length)
            self.cells.put(k, 4, c.depth, length)
            surfaces = QComboBox()
            self.table.setCellWidget(k, 5, surfaces)
            self.surfaces.append(surfaces)
            self._fill_surfaces(k, c.surface)
            box.currentIndexChanged.connect(self._show_modes)
        numbers_in(self.table, 2, 3, 4, needed=(2, 3, 4))
        self._show_modes()
        lay.addWidget(self.table)
        if not self.lines:
            lay.addWidget(_note(tr("There are no tension cracks: Boundaries > Add Tension "
                                   "Crack.")))
        self.error = QLabel("")
        self.error.setWordWrap(True)
        lay.addWidget(self.error)
        lay.addWidget(_buttons(self, self._accept))
        fit(self, QSize(700, 280))

    def _fill_surfaces(self, k: int, chosen: Optional[str]) -> None:
        """The water surfaces of the kind the water of crack ``k`` takes."""
        kind, box = md.CRACK_SURFACE_KINDS.get(self.modes[k].currentData()), self.surfaces[k]
        rows = [s for s in self.model.water_surfaces if s.kind == kind]
        if [box.itemData(i) for i in range(box.count())] != [s.id for s in rows]:
            box.clear()
            for s in rows:
                box.addItem(s.name or s.id, s.id)
        if chosen is not None:
            box.setCurrentIndex(max(box.findData(chosen), 0))
        box.setEnabled(bool(rows))
        if kind is None:
            box.setToolTip(tr("Only with the water of a crack up to a water table or a "
                              "piezometric line."))
        else:
            box.setToolTip("" if rows else tr("The model has no water surface of that kind: "
                                              "Groundwater > Add Water Table or Add "
                                              "Piezometric Line."))

    def _show_modes(self, *_a) -> None:
        """Only the cell the water of each crack reads can be written (D13)."""
        for k, box in enumerate(self.modes):
            mode = box.currentData()
            self._fill_surfaces(k, None)
            for col, key in ((2, md.CRACK_PERCENT), (3, md.CRACK_ELEVATION),
                             (4, md.CRACK_DEPTH)):
                item, on = self.table.item(k, col), mode == key
                flags = item.flags() | Qt.ItemFlag.ItemIsEditable | Qt.ItemFlag.ItemIsEnabled
                item.setFlags(flags if on else flags & ~Qt.ItemFlag.ItemIsEditable
                              & ~Qt.ItemFlag.ItemIsEnabled)
                item.setToolTip("" if on else tr("Only with the water: %s.")
                                % tr(dict(CRACK_WATER_NAMES)[key]))

    def changes(self) -> list[dict]:
        """The ``tension_crack_set`` calls, one per crack that changed; only
        the value its mode reads goes (ValueError when it is not a number)."""
        given = {c.boundary: c for c in self.model.tension_cracks}
        out = []
        for k, b in enumerate(self.lines):
            mode = self.modes[k].currentData()
            call = {"boundary": b.id, "water": mode}
            if mode == md.CRACK_PERCENT:
                call["percent"] = _read(self.table.item(k, 2).text(), allow_empty=False)
            elif mode == md.CRACK_ELEVATION:
                call["elevation"] = self.cells.read(k, 3, empty=False)
            elif mode == md.CRACK_DEPTH:
                call["depth"] = self.cells.read(k, 4, empty=False)
            elif mode in md.CRACK_SURFACE_KINDS:
                call["surface"] = self.surfaces[k].currentData()
            now = md.TensionCrack(b.id, mode, call.get("percent", 100.0), call.get("elevation"),
                                  call.get("depth"), call.get("surface"))
            if now != given.get(b.id, md.TensionCrack(b.id)):
                out.append(call)
        return out

    def _accept(self) -> None:
        try:
            changes = self.changes()
        except ValueError:
            not_a_number(self)
            return
        for c in changes:
            refused = self._apply(c)
            if refused:
                self.error.setText(refused)
                return
        self.accept()


# ------------------------------------------------------------ the variations
#: the parameters and the references of a variation (D13), as shown
VARIATION_NAMES = (("E", "Young's modulus E"), ("cohesion", "Cohesion c"))
REFERENCE_NAMES = ((md.DATUM, "Below a datum"), (md.LAYER_TOP, "Below the top of the layer"),
                   (md.SLOPE_DISTANCE, "Distance to the ground surface"),
                   (md.TABLE, "Table of values by elevation"))


class VariationsDialog(QDialog):
    """The variations with depth of one material (spec 020, D13).
    ``apply(kwargs)`` does ``material_set`` with ``variations``; the
    refusal's text, or None."""

    def __init__(self, m: md.Model, material: str, apply: Callable[[dict], Optional[str]],
                 parent=None):
        super().__init__(parent)
        mat = m.material(material)
        self.setWindowTitle(tr("Variation with Depth"))
        self.material, self._apply, self._model = mat, apply, m
        lay = QVBoxLayout(self)
        lay.addWidget(_note(tr(
            "The value of the material holds at the reference; below it, it grows by the rate "
            "times the depth, up to the cut-off (a minimum if the rate is negative), at every "
            "integration point. Measured from a datum, the depth is signed: above it the value "
            "falls. Leave the rate empty for a parameter that does not vary. A value of E <= 0 "
            "or of c < 0 at a point is refused, not cut. With E near 0 at the ground surface the "
            "points on it are nearly without stiffness and the mesh does not converge: give E a "
            "small value at the surface.")))
        self.table = QTableWidget(len(VARIATION_NAMES), 5)
        (length, lu), (pressure, pu), (rate, ru) = (units.measure(m, key) for key in (
            "length", "pressure", "pressure_rate"))
        self.table.setHorizontalHeaderLabels([tr("Parameter"), tr("Reference"),
                                              f"{tr('Datum')} ({lu})",
                                              f"{tr('Rate with the depth')} ({ru})",
                                              f"{tr('Cut-off')} ({pu})"])
        self.cells = KeptCells(self.table)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        for col in (1, 3):                       # the names of the references and the rate, whole
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setMaximumHeight(130)         # two rows and the header
        self.references = []
        for k, (name, text) in enumerate(VARIATION_NAMES):
            v = mat.variation(name)
            self.table.setItem(k, 0, fixed_item(tr(text)))
            box = QComboBox()
            for key, label in REFERENCE_NAMES:
                box.addItem(tr(label), key)
            box.setCurrentIndex(max(box.findData(v.reference if v else md.DATUM), 0))
            self.table.setCellWidget(k, 1, box)
            self.references.append(box)
            box.currentIndexChanged.connect(self._show_tables)
            self.cells.put(k, 2, v.datum if v else None, length)
            self.cells.put(k, 3, v.rate if v else None, rate)
            self.cells.put(k, 4, v.cutoff if v else None, pressure)
            if name == "cohesion" and mat.law not in md.COHESION_LAWS:
                for col in (2, 3, 4):
                    item = self.table.item(k, col)
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    item.setToolTip(tr("Only the cohesion of Mohr-Coulomb or Drucker-Prager "
                                       "varies."))
                box.setEnabled(False)
        lay.addWidget(self.table)
        # the values by elevation of each parameter (spec 042, D32), shown with
        # the reference that reads them
        self._length = length
        self.by_elevation = {}
        for k, (name, text) in enumerate(VARIATION_NAMES):
            lay.addWidget(self._elevations(name, tr(text), lu, pu, mat.variation(name)))
        self.error = QLabel("")
        self.error.setWordWrap(True)
        lay.addWidget(self.error)
        lay.addWidget(_buttons(self, self._accept))
        self._show_tables()
        fit(self, QSize(720, 320))

    def _elevations(self, name: str, text: str, lu: str, pu: str, v) -> QWidget:
        """The box with the table of elevation and value of a parameter."""
        box = QGroupBox(tr("%s by elevation") % text)
        col = QVBoxLayout(box)
        col.addWidget(_note(tr(
            "Linear between the rows and, outside them, the value of the end row. The value of the "
            "material in the other window is then not used.")))
        table = QTableWidget(0, 2)
        table.setHorizontalHeaderLabels([f"{tr('Elevation')} ({lu})", f"{tr('Value')} ({pu})"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.setMinimumHeight(120)
        numbers_in(table, 0, 1, needed=(0, 1))
        col.addWidget(table)
        row = QHBoxLayout()
        add, remove = QPushButton(tr("Add Row")), QPushButton(tr("Remove Row"))
        row.addWidget(add)
        row.addWidget(remove)
        row.addStretch(1)
        col.addLayout(row)
        held = {"box": box, "table": table, "cells": KeptCells(table)}
        self.by_elevation[name] = held
        length, pressure = self._length, units.measure(self._model, "pressure")[0]
        for k, (y, value) in enumerate((v.table or ()) if v else ()):
            table.insertRow(k)
            held["cells"].put(k, 0, y, length)
            held["cells"].put(k, 1, value, pressure)

        def add_row():
            k = table.rowCount()
            table.insertRow(k)
            held["cells"].put(k, 0, None, length)
            held["cells"].put(k, 1, None, pressure)

        def remove_row():
            if table.rowCount():
                self._remove_last(held)
        add.clicked.connect(add_row)
        remove.clicked.connect(remove_row)
        held["add"], held["remove"] = add, remove
        return box

    def _remove_last(self, held) -> None:
        """The row selected, or the last, out; the values kept of the rows
        below go up with them."""
        table, cells = held["table"], held["cells"]
        k = table.currentRow() if table.selectedIndexes() else table.rowCount() - 1
        for r in range(k, table.rowCount() - 1):
            for c in (0, 1):
                cells.kept[r, c] = cells.kept[r + 1, c]
        for c in (0, 1):
            cells.kept.pop((table.rowCount() - 1, c), None)
        table.removeRow(k)

    def _show_tables(self) -> None:
        """Each table with its reference; the cells of the line that the
        reference does not read, off (rule 7)."""
        if not hasattr(self, "by_elevation") or len(self.references) < len(VARIATION_NAMES):
            return
        for k, (name, _text) in enumerate(VARIATION_NAMES):
            reference = self.references[k].currentData()
            self.by_elevation[name]["box"].setVisible(reference == md.TABLE)
            if not self.references[k].isEnabled():
                continue
            for col, reads in ((2, reference == md.DATUM), (3, reference != md.TABLE),
                               (4, reference != md.TABLE)):
                item = self.table.item(k, col)
                flags = item.flags()
                item.setFlags(flags | Qt.ItemFlag.ItemIsEditable if reads
                              else flags & ~Qt.ItemFlag.ItemIsEditable)
                item.setToolTip("" if reads else tr("This reference does not read it."))

    def variations(self) -> list[dict]:
        """The rows with a rate, as ``material_set`` takes them (ValueError
        when a cell does not hold a number)."""
        out = []
        for k, (name, _text_) in enumerate(VARIATION_NAMES):
            reference = self.references[k].currentData()
            if reference == md.TABLE:
                held = self.by_elevation[name]
                rows = [[held["cells"].read(i, c, empty=False) for c in (0, 1)]
                        for i in range(held["table"].rowCount())]
                out.append({"parameter": name, "reference": reference, "table": rows})
                continue
            rate = self.cells.read(k, 3)
            if rate is None:
                continue
            datum = self.cells.read(k, 2) if reference == md.DATUM else None
            out.append({"parameter": name, "reference": reference, "datum": datum,
                        "rate": rate, "cutoff": self.cells.read(k, 4)})
        return out

    def _accept(self) -> None:
        try:
            rows = self.variations()
        except ValueError:
            not_a_number(self)
            return
        now = tuple(md.Variation(**dict(r, **({"table": tuple(map(tuple, r["table"]))}
                                              if "table" in r else {}))) for r in rows)
        if now != self.material.variations:
            refused = self._apply({"material": self.material.id, "variations": rows})
            if refused:
                self.error.setText(refused)
                return
        self.accept()
