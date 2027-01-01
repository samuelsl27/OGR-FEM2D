# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The bolts (spec 014, part C).

* ``BoltPropertiesDialog`` (Support > Bolt Properties...): the list of the
  properties on the left, the one chosen on the right, as the liners':
  name, colour, the kind (end anchored, also a strut; fully bonded; with an
  interface, a friction bolt or a soil nail; tieback) and its numbers, in
  three blocks: the bar (E, the diameter or the area, the capacity and the
  residual in tension, the spacing out of the plane), the interface (its
  stiffness, force per length of bolt and per length of slip, and its
  strength; the plate on the head) and, for a tieback, its bonded length,
  and the pretension and its mode. The fields a kind does not take are
  disabled, saying why. Each action is its operation
  (``bolt_property_set``, ``bolt_property_delete``), one step to undo each;
  what the model refuses is said. The values are shown in the model's units
  and kept in SI. The defaults (those of the program of reference) change
  the result and go with it (rule 12).
* ``BoltPatternDialog`` (Support > Add Bolt Pattern...): the property, the
  length, the spacing along the boundary, the orientation (normal to the
  segment, radial from a point, or at an angle), into the ground or the
  other way, and its stages; the stretch is then picked on the canvas, from
  a vertex to another along the boundary's order (the same vertex twice:
  the whole closed boundary, no bolt twice).
* ``BoltsDialog`` (Support > Bolts...): a row per bolt, its property, the
  stage it is installed in and the one it is taken out in (D8: changed
  without deleting it), its pull-out force (D9), its pattern and its name;
  Apply writes what changed with ``bolt_edit``.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDialog, QDialogButtonBox,
                               QFormLayout, QGroupBox, QHBoxLayout, QHeaderView, QLabel,
                               QLineEdit, QListWidget, QListWidgetItem, QPushButton,
                               QTableWidget, QTableWidgetItem, QVBoxLayout)

from ogr_core.units import Quantity as Q
from ogr_ui.i18n import tr

from ...model import model as md
from .. import units
from .coordinates import TableError, read_number
from .materials import swatch
from .fields import KeptEdit
from .frame import Unapplied, fit, following, not_a_number

KIND_NAMES = ((md.END_ANCHORED, "End anchored (also a strut)"),
              (md.FULLY_BONDED, "Fully bonded"),
              (md.INTERFACE, "With an interface (friction bolt, soil nail)"),
              (md.TIEBACK, "Tieback (free and bonded lengths)"))
#: the numbers of a property: (key, its name, its quantity; None: as kept)
NUMBERS = (("E", "Young's modulus E", Q.PRESSURE),
           ("diameter", "Diameter", Q.VERY_SMALL_LENGTH),
           ("area", "Area (instead of the diameter)", Q.VERY_SMALL_AREA),
           ("capacity", "Tensile capacity", Q.FORCE),
           ("residual", "Residual tensile capacity", Q.FORCE),
           ("spacing", "Spacing out of the plane", Q.LENGTH),
           ("bond_stiffness", "Bond stiffness (per length of bolt and of slip)", Q.PRESSURE),
           ("bond_strength", "Bond strength (per length of bolt)", Q.BOND_STRENGTH),
           ("bonded_length", "Bonded length (instead of the percent)", Q.LENGTH),
           ("bonded_percent", "Bonded length (% of the bolt)", None),
           ("pretension", "Pretension", Q.FORCE))
BAR = ("E", "diameter", "area", "capacity", "residual", "spacing")
BOND = ("bond_stiffness", "bond_strength")
TIE = ("bonded_length", "bonded_percent")


def _shown(m, value, q) -> str:
    if value is None:
        return ""
    return units.number(value if q is None else units.to_user_value(m, value, q), ".6g")


def _kept(m, text, q) -> Optional[float]:
    text = (text or "").strip()
    if not text:
        return None
    v = read_number(text)
    return v if q is None else units.from_user_value(m, v, q)


def _label(m, text, q) -> str:
    unit = "%" if q is None else units.label(m, q)
    return f"{tr(text)} ({unit})" if unit else tr(text)


class BoltPropertiesDialog(Unapplied, QDialog):
    """``do(op, **kwargs)`` gives (the result, the refusal or None);
    ``model()`` gives the model as it is now."""

    def __init__(self, model: Callable[[], md.Model], do: Callable, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Bolt Properties"))
        self._model, self._do = model, do
        m = model()
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        self.list = QListWidget()
        left.addWidget(self.list, 1)
        row = QHBoxLayout()
        self.add_button = QPushButton(tr("Add"))
        self.delete_button = QPushButton(tr("Delete"))
        row.addWidget(self.add_button)
        row.addWidget(self.delete_button)
        left.addLayout(row)
        lay.addLayout(left)
        right = QVBoxLayout()
        form = QFormLayout()
        self.name = QLineEdit()
        form.addRow(tr("Name"), self.name)
        self.colour = QPushButton()
        self.colour.clicked.connect(self._pick_colour)
        form.addRow(tr("Colour"), self.colour)
        self.kind = QComboBox()
        for key, text in KIND_NAMES:
            self.kind.addItem(tr(text), key)
        form.addRow(tr("Kind"), self.kind)
        right.addLayout(form)
        self.fields: dict[str, KeptEdit] = {}
        for title, keys in (("Bar", BAR), ("Interface", BOND), ("Tieback", TIE),
                            ("Pretension", ("pretension",))):
            box = QGroupBox(tr(title))
            box_form = QFormLayout(box)
            for key in keys:
                text, q = next((t, qq) for k, t, qq in NUMBERS if k == key)
                edit = KeptEdit()
                self.fields[key] = edit
                box_form.addRow(_label(m, text, q), edit)
            if title == "Interface":
                self.plate = QCheckBox(tr("Plate on the head (it moves with the ground)"))
                box_form.addRow(self.plate)
            if title == "Pretension":
                self.constant_force = QCheckBox(tr("A constant force in its stage of "
                                                   "installation"))
                self.constant_force.setToolTip(tr(
                    "Checked (the default of the program of reference): in the stage it is "
                    "installed in, the free length is the force alone, and from the next a bar "
                    "that starts from it. Unchecked: a bar with that force from its "
                    "installation, which loses what the ground gives."))
                box_form.addRow(self.constant_force)
            right.addWidget(box)
        note = QLabel(tr(
            "Per bolt; the engine works per metre out of the plane and divides by the spacing. "
            "Tension positive. Empty capacity and residual: elastic; in compression the bolt is "
            "elastic. An empty bond strength: an elastic interface."))
        note.setWordWrap(True)
        right.addWidget(note)
        self.message = QLabel("")
        self.message.setWordWrap(True)
        right.addWidget(self.message)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Apply
                                   | QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(self.apply)
        buttons.rejected.connect(self.reject)
        right.addWidget(buttons)
        lay.addLayout(right, 1)
        self.add_button.clicked.connect(self.add)
        self.delete_button.clicked.connect(self.delete)
        self.list.currentRowChanged.connect(self.turn_to)
        self.kind.currentIndexChanged.connect(self._enable)
        self._colour = md.BoltProperty("").color
        self.current: Optional[str] = None
        self.refill()
        fit(self, QSize(640, 520), right)

    def refill(self, chosen: Optional[str] = None) -> None:
        m = self._model()
        self.list.blockSignals(True)
        self.list.clear()
        for p in m.bolt_properties:
            item = QListWidgetItem(swatch(p.color), p.name or p.id)
            item.setData(256, p.id)
            self.list.addItem(item)
        ids = [p.id for p in m.bolt_properties]
        k = ids.index(chosen) if chosen in ids else (0 if ids else -1)
        self.list.setCurrentRow(k)
        self.list.blockSignals(False)
        self._show(k)

    # --------------------------------------------- what is not applied (spec 040, D14)
    def chooser(self) -> tuple:
        return (self.list,)

    def typed_name(self) -> str:
        return self.name.text()

    def typed_more(self) -> tuple:
        return (self._colour,)

    def apply_typed(self) -> bool:
        return self.apply()

    def shown_row(self) -> int:
        ids = [p.id for p in self._model().bolt_properties]
        return ids.index(self.current) if self.current in ids else -1

    def discard(self) -> None:
        self._show(self.shown_row())

    def _show(self, k: int) -> None:
        m = self._model()
        on = 0 <= k < len(m.bolt_properties)
        for w in (self.name, self.colour, self.kind, self.plate, self.constant_force,
                  self.delete_button, *self.fields.values()):
            w.setEnabled(on)
        if not on:
            self.current = None
            self.forget()
            return
        p = m.bolt_properties[k]
        self.current = p.id
        self.name.setText(p.name)
        self._colour = p.color
        self.colour.setIcon(swatch(p.color))
        self.kind.setCurrentIndex(max(self.kind.findData(p.kind), 0))
        for key, _t, q in NUMBERS:
            self.fields[key].setText(_shown(m, getattr(p, key), q))
        self.plate.setChecked(p.plate)
        self.constant_force.setChecked(p.constant_force)
        self._enable()
        self.mark()

    def _enable(self, *_a) -> None:
        """The fields the kind takes, the others disabled saying why."""
        if self.current is None:
            return
        kind = self.kind.currentData()
        bonded, tie = kind in md.BONDED_KINDS, kind == md.TIEBACK
        tensioned = kind in md.TENSIONED_KINDS
        for key in BOND:
            self.fields[key].setEnabled(bonded)
            self.fields[key].setToolTip("" if bonded else tr("Only a bolt with an interface or a "
                                                             "tieback has a bond."))
        self.plate.setEnabled(kind == md.INTERFACE)
        for key in TIE:
            self.fields[key].setEnabled(tie)
            self.fields[key].setToolTip("" if tie else tr("Only a tieback has a bonded length."))
        self.fields["pretension"].setEnabled(tensioned)
        self.constant_force.setEnabled(tensioned)
        self.fields["pretension"].setToolTip("" if tensioned else tr(
            "Only an end-anchored bolt or a tieback takes a pretension."))

    def _pick_colour(self) -> None:
        from PySide6.QtGui import QColor
        c = QColorDialog.getColor(QColor(self._colour), self, tr("Colour"))
        if c.isValid():
            self._colour = c.name()
            self.colour.setIcon(swatch(self._colour))

    def values(self) -> dict:
        """The numbers as the operation takes them (TableError for a text
        that is not a number): a kind without an interface, none; without a
        pretension, nought; the bonded length of a tieback only; an empty
        field that must have a number, refused by the operation, said."""
        m = self._model()
        kind = self.kind.currentData()
        out = {}
        for key, _t, q in NUMBERS:
            edit = self.fields[key]
            if not edit.isEnabled():
                if key in BOND:
                    out[key] = None
                elif key == "pretension":
                    out[key] = 0.0
                continue
            out[key] = _kept(m, edit.text(), q)
        out["plate"] = self.plate.isChecked() if kind == md.INTERFACE else True
        out["constant_force"] = self.constant_force.isChecked()
        return out

    def say(self, text: str) -> None:
        self.message.setText(text)

    def add(self) -> None:
        if not self.settle():
            return
        got, why = self._do("bolt_property_set", name=tr("Bolt"))
        if why:
            self.say(why)
            return
        self.refill(got["property"])

    def delete(self) -> None:
        if self.current is None:
            return
        _got, why = self._do("bolt_property_delete", property=self.current)
        self.say(why or "")
        if not why:
            self.refill()

    def apply(self) -> bool:
        if self.current is None:
            return False
        try:
            values = self.values()
        except TableError:
            not_a_number(self)
            return False
        _got, why = self._do("bolt_property_set", property=self.current, name=self.name.text(),
                             color=self._colour, kind=self.kind.currentData(), values=values)
        self.say(why or tr("Applied."))
        if not why:
            self.refill(self.current)
        return why is None


ORIENTATION_NAMES = (("normal", "Normal to the segment"), ("radial", "Radial from a point"),
                     ("angle", "At an angle from the horizontal"))


class BoltPatternDialog(QDialog):
    """The settings of a row of bolts; ``action()`` gives what the canvas
    tool takes (None if a number is not one)."""

    def __init__(self, m: md.Model, stage: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Add Bolt Pattern"))
        self.model = m
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.property = QComboBox()
        for p in m.bolt_properties:
            self.property.addItem(swatch(p.color), p.name or p.id, p.id)
        form.addRow(tr("Bolt property"), self.property)
        self.length = QLineEdit("2")
        form.addRow(_label(m, "Bolt length", Q.LENGTH), self.length)
        self.spacing = QLineEdit("1")
        form.addRow(_label(m, "Spacing along the boundary", Q.LENGTH), self.spacing)
        self.orientation = QComboBox()
        for key, text in ORIENTATION_NAMES:
            self.orientation.addItem(tr(text), key)
        form.addRow(tr("Orientation"), self.orientation)
        self.angle = QLineEdit("0")
        form.addRow(_label(m, "Angle from the horizontal", Q.ANGLE), self.angle)
        self.point = QLineEdit("0, 0")
        form.addRow(tr("Point the bolts are radial from (x, y)"), self.point)
        self.flip = QCheckBox(tr("The other way (not into the ground)"))
        form.addRow(self.flip)
        self.install, self.remove = QComboBox(), QComboBox()
        self.remove.addItem(tr("never"), None)
        for s in m.stages:
            self.install.addItem(s.name or s.id, s.id)
            self.remove.addItem(s.name or s.id, s.id)
        self.install.setCurrentIndex(stage)
        form.addRow(tr("Installed in"), self.install)
        form.addRow(tr("Taken out in"), self.remove)
        lay.addLayout(form)
        note = QLabel(tr(
            "Then click the vertex where the row starts and the one where it ends, along the "
            "boundary's order; the same vertex twice: the whole closed boundary, with no bolt "
            "twice. The heads go every spacing along the boundary from the first vertex."))
        note.setWordWrap(True)
        lay.addWidget(note)
        self.message = QLabel("")
        self.message.setWordWrap(True)
        lay.addWidget(self.message)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("Pick the Stretch"))
        buttons.accepted.connect(self._ok)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.orientation.currentIndexChanged.connect(self._enable)
        self._enable()
        fit(self, QSize(420, 380))

    def _enable(self, *_a) -> None:
        key = self.orientation.currentData()
        self.angle.setEnabled(key == "angle")
        self.point.setEnabled(key == "radial")
        self.flip.setEnabled(key != "radial")

    def action(self) -> Optional[dict]:
        m = self.model
        try:
            out = {"op": "bolt_pattern", "property": self.property.currentData(),
                   "length": _kept(m, self.length.text(), Q.LENGTH),
                   "spacing": _kept(m, self.spacing.text(), Q.LENGTH),
                   "orientation": self.orientation.currentData(),
                   "install": self.install.currentData(), "remove": self.remove.currentData()}
            if out["orientation"] == "angle":
                out["angle"] = _kept(m, self.angle.text(), Q.ANGLE)
            if out["orientation"] == "radial":
                parts = [p for p in self.point.text().split(",")]
                if len(parts) != 2:
                    raise TableError(self.point.text())
                out["point_from"] = list(units.from_user(m, [read_number(p) for p in parts]))
            elif self.flip.isChecked():
                out["flip"] = True
        except TableError as err:
            self.message.setText(tr("Not a number: %s") % err.args[0])
            return None
        if out["property"] is None or not out["length"] or not out["spacing"]:
            self.message.setText(tr("A property, a length and a spacing above 0 are needed."))
            return None
        return out

    def _ok(self) -> None:
        if self.action() is not None:
            self.accept()


class BoltsDialog(QDialog):
    """A row per bolt: name, property, installed from, taken out in, the
    pull-out force on its head, its pattern."""

    def __init__(self, m: md.Model, do: Callable, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Bolts"))
        self.model, self._do = m, following(self, do)
        lay = QVBoxLayout(self)
        note = QLabel(tr(
            "A bolt goes from its head (where it is put in, its plate) to its tail. Its stages "
            "are changed here without deleting it; taken out, its force comes back as load. "
            "The pull-out force acts on the head of a bolt with an interface and no plate, "
            "positive out of the ground, in every stage it is installed in."))
        note.setWordWrap(True)
        lay.addWidget(note)
        self.table = QTableWidget(len(m.bolts), 6)
        self.table.setHorizontalHeaderLabels([tr("Name"), tr("Property"), tr("Installed in"),
                                              tr("Taken out in"),
                                              _label(m, "Pull-out force", Q.FORCE),
                                              tr("Pattern")])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        from ...model import stages as st
        self.widgets = []
        for k, b in enumerate(m.bolts):
            install, remove = st.bolt_stages(m, k)
            self.table.setItem(k, 0, QTableWidgetItem(b.name))
            prop = QComboBox()
            for p in m.bolt_properties:
                prop.addItem(p.name or p.id, p.id)
            prop.setCurrentIndex(max(prop.findData(b.property), 0))
            first, last = QComboBox(), QComboBox()
            last.addItem(tr("never"), None)
            for s in m.stages:
                first.addItem(s.name or s.id, s.id)
                last.addItem(s.name or s.id, s.id)
            first.setCurrentIndex(max(first.findData(install), 0))
            last.setCurrentIndex(max(last.findData(remove), 0))
            self.table.setItem(k, 4, QTableWidgetItem(_shown(m, b.pull, Q.FORCE)))
            pattern = QTableWidgetItem(b.pattern)
            pattern.setFlags(pattern.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(k, 5, pattern)
            for col, w in ((1, prop), (2, first), (3, last)):
                self.table.setCellWidget(k, col, w)
            self.widgets.append((prop, first, last))
        lay.addWidget(self.table, 1)
        self.message = QLabel("")
        self.message.setWordWrap(True)
        if not m.bolts:
            self.message.setText(tr("No bolts: Support > Add Bolt."))
        lay.addWidget(self.message)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Apply
                                   | QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(self.apply)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        fit(self, QSize(640, 380))

    def apply(self) -> bool:
        from ...model import stages as st
        m = self.model
        for k, (prop, first, last) in enumerate(self.widgets):
            b = m.bolts[k]
            install, remove = st.bolt_stages(m, k)
            name = self.table.item(k, 0).text() if self.table.item(k, 0) else b.name
            changes = {}
            if prop.currentData() != b.property:
                changes["property"] = prop.currentData()
            if name != b.name:
                changes["name"] = name
            if first.currentData() != install:
                changes["install"] = first.currentData()
            if last.currentData() != remove:
                changes["remove"] = last.currentData()
            try:
                pull = _kept(m, self.table.item(k, 4).text() if self.table.item(k, 4) else "",
                             Q.FORCE) or 0.0
            except TableError as err:
                self.message.setText(tr("Not a number: %s") % err.args[0])
                return False
            if pull != b.pull:
                changes["pull"] = pull
            if not changes:
                continue
            _got, why = self._do("bolt_edit", bolt=k, **changes)
            if why:
                self.message.setText(why)
                return False
        self.message.setText(tr("Applied."))
        return True
