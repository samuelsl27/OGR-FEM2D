# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The liners (spec 013, part C).

* ``LinerPropertiesDialog`` (Support > Liner Properties...): the list of
  the properties on the left, the one chosen on the right, as the materials'
  dialog: name, colour, the beam (Euler-Bernoulli by default, D1: the
  program of reference takes Timoshenko, and the result says which), the
  layers of the plastic components (100 by default, D6) and a table of
  components, one row each: E, nu, thickness or area and inertia, the
  strengths in tension and in compression (both or neither: elastic) and
  the unit weight. Each action is its operation (``liner_property_set``,
  ``liner_property_delete``), one step to undo each; what the model refuses
  is said. The values are shown in the model's units and kept in SI.
* Support > Liner Hinge: a click on a vertex inside a liner puts a hinge
  there (D7), or takes it away (the window, ``place_hinge``).
* ``LinersDialog`` (Support > Liners...): a row per liner, its property,
  the stage it is installed in and the one it is taken out in (D9: changed
  without deleting it), whether the rotation of each end is held (D7), its
  name; Apply writes what changed with ``liner_edit``.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDialog, QDialogButtonBox,
                               QFormLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
                               QListWidget, QListWidgetItem, QPushButton, QSpinBox, QTableWidget,
                               QTableWidgetItem, QVBoxLayout)

from PySide6.QtCore import QSize
from ogr_ui.i18n import tr

from ...model import model as md
from .. import units
from .coordinates import TableError
from .fields import KeptEdit, KeptItem, read_item
from .materials import swatch
from .frame import Unapplied, fit, following, not_a_number, numbers_in, row_on

FORMULATION_NAMES = ((md.EULER_BERNOULLI, "Euler-Bernoulli"), (md.TIMOSHENKO, "Timoshenko"),
                     (md.GEOSYNTHETIC, "Geosynthetic"))
#: the columns of the table of components: (key, title, magnitude: ``units.measure``)
COLUMNS = (("E", "E", "pressure"), ("nu", "ν", ""), ("thickness", "Thickness", "length"),
           ("area", "Area", "area_rate"), ("inertia", "Inertia", "inertia_rate"),
           ("tension", "Tensile strength", "pressure"),
           ("compression", "Compressive strength", "pressure"),
           ("unit_weight", "Unit weight", "unit_weight"))


class LinerPropertiesDialog(Unapplied, QDialog):
    """``do(op, **kwargs)`` gives (the result, the refusal or None);
    ``model()`` gives the model as it is now."""

    def __init__(self, model: Callable[[], md.Model], do: Callable, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Liner Properties"))
        self._model, self._do = model, do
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
        self.formulation = QComboBox()
        for key, text in FORMULATION_NAMES:
            self.formulation.addItem(tr(text), key)
        self.formulation.setToolTip(tr(
            "Euler-Bernoulli by default; the program of reference takes Timoshenko. The "
            "result says which (rule 12)."))
        form.addRow(tr("Beam"), self.formulation)
        self.layers = QSpinBox()
        self.layers.setRange(1, 10000)
        self.layers.setToolTip(tr(
            "Layers of the plastic components: their elastic EI is 1 - 1/n² of that of the "
            "section."))
        form.addRow(tr("Layers"), self.layers)
        # a geosynthetic (spec 016, D5): no bending, tension only
        m = model()
        self.tensile_stiffness = KeptEdit()
        self.tensile_stiffness.setToolTip(tr(
            "The axial stiffness J of a geosynthetic, per metre of width. It has no default: it "
            "moves the result."))
        form.addRow(units.titled(m, "J of a geosynthetic", "force_rate"), self.tensile_stiffness)
        self.tensile_strength = KeptEdit()
        self.tensile_strength.setToolTip(tr("Empty: elastic."))
        form.addRow(units.titled(m, "Tensile strength", "force_rate"), self.tensile_strength)
        self.tensile_residual = KeptEdit()
        self.tensile_residual.setToolTip(tr("Empty: the strength itself (perfectly plastic)."))
        form.addRow(units.titled(m, "Residual tensile strength", "force_rate"),
                    self.tensile_residual)
        # spec 030 (D9): the thermal expansion of its beams
        self.expansion = KeptEdit()
        self.expansion.setToolTip(tr(
            "The linear thermal expansion α of its beams: with the thermal analysis, every "
            "component stretches (1 + ν) α ΔT from the temperature at the end of the first "
            "stage. 0: none; a geosynthetic has none."))
        form.addRow(tr("Thermal expansion α (1/°C)"), self.expansion)
        right.addLayout(form)
        self.form = form
        self.formulation.currentIndexChanged.connect(self._enable)
        note = QLabel(tr(
            "Per metre of tunnel, in plane strain (modulus E/(1 - ν²)). A component is given by "
            "its thickness, or by its area and inertia; with a tensile and a compressive "
            "strength it yields by layers (only with a thickness)."))
        note.setWordWrap(True)
        right.addWidget(note)
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels([units.titled(m, t, q) for _k, t, q in COLUMNS])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        numbers_in(self.table, *range(len(COLUMNS)))
        right.addWidget(self.table, 1)
        rows = QHBoxLayout()
        self.add_component = QPushButton(tr("Add Component"))
        self.remove_component = QPushButton(tr("Remove Component"))
        rows.addWidget(self.add_component)
        rows.addWidget(self.remove_component)
        rows.addStretch(1)
        right.addLayout(rows)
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
        self.add_component.clicked.connect(lambda: self.table.insertRow(self.table.rowCount()))
        self.remove_component.clicked.connect(self._remove_component)
        self.list.currentRowChanged.connect(self.turn_to)
        self._colour = "#1f4e79"
        self.current: Optional[str] = None
        self.refill()
        fit(self, QSize(640, 380), right)

    def refill(self, chosen: Optional[str] = None) -> None:
        m = self._model()
        self.list.blockSignals(True)
        self.list.clear()
        for p in m.liner_properties:
            item = QListWidgetItem(swatch(p.color), p.name or p.id)
            item.setData(256, p.id)
            self.list.addItem(item)
        ids = [p.id for p in m.liner_properties]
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
        ids = [p.id for p in self._model().liner_properties]
        return ids.index(self.current) if self.current in ids else -1

    def discard(self) -> None:
        self._show(self.shown_row())

    def _show(self, k: int) -> None:
        m = self._model()
        on = 0 <= k < len(m.liner_properties)
        for w in (self.name, self.colour, self.formulation, self.layers, self.table,
                  self.add_component, self.remove_component, self.delete_button,
                  self.tensile_stiffness, self.tensile_strength, self.tensile_residual,
                  self.expansion):
            w.setEnabled(on)
        if not on:
            self.current = None
            self.forget()
            self.table.setRowCount(0)
            return
        p = m.liner_properties[k]
        self.current = p.id
        self.name.setText(p.name)
        self._colour = p.color
        self.colour.setIcon(swatch(p.color))
        self.formulation.setCurrentIndex(max(self.formulation.findData(p.formulation), 0))
        self.layers.setValue(p.layers)
        per = units.measure(m, "force_rate")[0]
        for w, v, f in ((self.tensile_stiffness, p.tensile_stiffness, per),
                        (self.tensile_strength, p.tensile_strength, per),
                        (self.tensile_residual, p.tensile_residual, per),
                        (self.expansion, p.expansion, 1.0)):
            w.put(v, f)
        self.table.setRowCount(0)                       # no cell of the property before stays
        self.table.setRowCount(len(p.components))
        for r, c in enumerate(p.components):
            for col, (key, _t, q) in enumerate(COLUMNS):
                self.table.setItem(r, col, KeptItem(getattr(c, key), units.measure(m, q)[0]))
        self.table.horizontalScrollBar().setValue(0)     # from its first column (D16)
        self._enable()
        self.mark()

    def _enable(self, *_a) -> None:
        """What the formulation takes; the rest disabled, saying why (spec 040,
        D13)."""
        if self.current is None:
            return
        geo = self.formulation.currentData() == md.GEOSYNTHETIC
        why = tr("Only a geosynthetic takes it: choose it in Beam.")
        for w in (self.tensile_stiffness, self.tensile_strength, self.tensile_residual):
            row_on(self.form, w, geo, why)
        no = tr("A geosynthetic has no bending and no components: its stiffness is J.")
        for w in (self.layers, self.expansion):
            row_on(self.form, w, not geo, no)
        for w in (self.table, self.add_component, self.remove_component):
            w.setEnabled(not geo)
            w.setToolTip(no if geo else "")

    def _pick_colour(self) -> None:
        from PySide6.QtGui import QColor
        c = QColorDialog.getColor(QColor(self._colour), self, tr("Colour"))
        if c.isValid():
            self._colour = c.name()
            self.colour.setIcon(swatch(self._colour))

    def _remove_component(self) -> None:
        r = self.table.currentRow()
        if r >= 0:
            self.table.removeRow(r)

    def components(self) -> list[dict]:
        """The rows of the table as the operation takes them (TableError for
        a cell that is not a number)."""
        m = self._model()
        out = []
        for r in range(self.table.rowCount()):
            row = {}
            for col, (key, _t, q) in enumerate(COLUMNS):
                v = read_item(self.table.item(r, col), units.measure(m, q)[0])
                if v is not None:
                    row[key] = v
            if row:
                out.append(row)
        return out

    def say(self, text: str) -> None:
        self.message.setText(text)

    def add(self) -> None:
        if not self.settle():
            return
        got, why = self._do("liner_property_set", name=tr("Liner"))
        if why:
            self.say(why)
            return
        self.refill(got["property"])

    def delete(self) -> None:
        if self.current is None:
            return
        _got, why = self._do("liner_property_delete", property=self.current)
        self.say(why or "")
        if not why:
            self.refill()

    def apply(self) -> bool:
        if self.current is None:
            return False
        try:
            comps = self.components()
        except TableError:
            not_a_number(self)
            return False
        geo = {}
        for key, w in (("tensile_stiffness", self.tensile_stiffness),
                       ("tensile_strength", self.tensile_strength),
                       ("tensile_residual", self.tensile_residual),
                       ("expansion", self.expansion)):
            if not w.isEnabled():
                if w is self.expansion:
                    geo[key] = 0.0                       # a geosynthetic has none
                continue
            try:
                value = w.read()
            except ValueError:
                not_a_number(self)
                return False
            if value is not None:
                geo[key] = value
        _got, why = self._do("liner_property_set", property=self.current,
                             name=self.name.text(), color=self._colour,
                             formulation=self.formulation.currentData(),
                             layers=self.layers.value(), components=comps, **geo)
        self.say(why or tr("Applied."))
        if not why:
            self.refill(self.current)
        return why is None


class LinersDialog(QDialog):
    """A row per liner: property, installed from, taken out in, ends held,
    name."""

    def __init__(self, m: md.Model, do: Callable, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Liners"))
        self.model, self._do = m, following(self, do)
        lay = QVBoxLayout(self)
        note = QLabel(tr(
            "A liner runs along its stretch from its start to its end: a positive moment pulls "
            "the face on its right. Its stages are changed here without deleting it; taken out, "
            "its force comes back as load."))
        note.setWordWrap(True)
        lay.addWidget(note)
        self.table = QTableWidget(len(m.liners), 7)
        self.table.setHorizontalHeaderLabels([tr("Name"), tr("Property"), tr("Boundary"),
                                              tr("Installed in"), tr("Taken out in"),
                                              tr("Start held"), tr("End held")])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        from ...model import stages as st
        self.widgets = []
        for k, ln in enumerate(m.liners):
            install, remove = st.liner_stages(m, k)
            self.table.setItem(k, 0, QTableWidgetItem(ln.name))
            prop = QComboBox()
            for p in m.liner_properties:
                prop.addItem(p.name or p.id, p.id)
            prop.setCurrentIndex(max(prop.findData(ln.property), 0))
            boundary = QTableWidgetItem(ln.span.boundary)
            boundary.setFlags(boundary.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(k, 2, boundary)
            first, last = QComboBox(), QComboBox()
            last.addItem(tr("never"), None)
            for s in m.stages:
                first.addItem(s.name or s.id, s.id)
                last.addItem(s.name or s.id, s.id)
            first.setCurrentIndex(max(first.findData(install), 0))
            last.setCurrentIndex(max(last.findData(remove), 0))
            start, end = QCheckBox(), QCheckBox()
            start.setChecked(ln.fixed_start)
            end.setChecked(ln.fixed_end)
            for col, w in ((1, prop), (3, first), (4, last), (5, start), (6, end)):
                self.table.setCellWidget(k, col, w)
            self.widgets.append((prop, first, last, start, end))
        lay.addWidget(self.table, 1)
        self.message = QLabel("")
        self.message.setWordWrap(True)
        if not m.liners:
            self.message.setText(tr("No liners: Support > Add Liner."))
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
        for k, (prop, first, last, start, end) in enumerate(self.widgets):
            ln = m.liners[k]
            install, remove = st.liner_stages(m, k)
            name = self.table.item(k, 0).text() if self.table.item(k, 0) else ln.name
            changes = {}
            if prop.currentData() != ln.property:
                changes["property"] = prop.currentData()
            if name != ln.name:
                changes["name"] = name
            if start.isChecked() != ln.fixed_start:
                changes["fixed_start"] = start.isChecked()
            if end.isChecked() != ln.fixed_end:
                changes["fixed_end"] = end.isChecked()
            if first.currentData() != install:
                changes["install"] = first.currentData()
            if last.currentData() != remove:
                changes["remove"] = last.currentData()
            if not changes:
                continue
            _got, why = self._do("liner_edit", liner=k, **changes)
            if why:
                self.message.setText(why)
                return False
        self.message.setText(tr("Applied."))
        return True
