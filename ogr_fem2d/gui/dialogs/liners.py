# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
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

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDialog, QDialogButtonBox,
                               QFormLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
                               QListWidget, QListWidgetItem, QPushButton, QSpinBox, QTableWidget,
                               QTableWidgetItem, QVBoxLayout)

from ogr_core.units import Quantity as Q
from PySide6.QtCore import QSize
from ogr_ui.dialog_size import open_at_content_size
from ogr_ui.i18n import tr

from ...model import model as md
from .. import units
from .coordinates import TableError, read_number
from .materials import swatch

FORMULATION_NAMES = ((md.EULER_BERNOULLI, "Euler-Bernoulli"), (md.TIMOSHENKO, "Timoshenko"),
                     (md.GEOSYNTHETIC, "Geosynthetic"))
#: the columns of the table of components: (key, title, quantity)
COLUMNS = (("E", "E", Q.PRESSURE), ("nu", "ν", Q.DIMENSIONLESS),
           ("thickness", "Thickness", Q.LENGTH), ("area", "Area (per metre)", None),
           ("inertia", "Inertia (per metre)", None),
           ("tension", "Tensile strength", Q.PRESSURE),
           ("compression", "Compressive strength", Q.PRESSURE),
           ("unit_weight", "Unit weight", Q.UNIT_WEIGHT))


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


class LinerPropertiesDialog(QDialog):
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
        self.tensile_stiffness = QLineEdit()
        self.tensile_stiffness.setToolTip(tr(
            "The axial stiffness J of a geosynthetic, per metre of width. It has no default: it "
            "moves the result."))
        form.addRow(tr("J of a geosynthetic"), self.tensile_stiffness)
        self.tensile_strength = QLineEdit()
        self.tensile_strength.setToolTip(tr("Empty: elastic."))
        form.addRow(tr("Tensile strength"), self.tensile_strength)
        self.tensile_residual = QLineEdit()
        self.tensile_residual.setToolTip(tr("Empty: the strength itself (perfectly plastic)."))
        form.addRow(tr("Residual tensile strength"), self.tensile_residual)
        # spec 030 (D9): the thermal expansion of its beams
        self.expansion = QLineEdit()
        self.expansion.setToolTip(tr(
            "The linear thermal expansion α of its beams: with the thermal analysis, every "
            "component stretches (1 + ν) α ΔT from the temperature at the end of the first "
            "stage. 0: none; a geosynthetic has none."))
        form.addRow(tr("Thermal expansion α (1/°C)"), self.expansion)
        right.addLayout(form)
        note = QLabel(tr(
            "Per metre of tunnel, in plane strain (modulus E/(1 - ν²)). A component is given by "
            "its thickness, or by its area and inertia; with a tensile and a compressive "
            "strength it yields by layers (only with a thickness)."))
        note.setWordWrap(True)
        right.addWidget(note)
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels([self._title(t, q) for _k, t, q in COLUMNS])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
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
        self.list.currentRowChanged.connect(self._show)
        self._colour = "#1f4e79"
        self.current: Optional[str] = None
        self.refill()
        open_at_content_size(self, QSize(640, 380))

    def _title(self, text, q) -> str:
        if q is None:
            return tr(text)
        label = units.label(self._model(), q)
        return f"{tr(text)} ({label})" if label else tr(text)

    def refill(self, chosen: Optional[str] = None) -> None:
        m = self._model()
        self.list.blockSignals(True)
        self.list.clear()
        for p in m.liner_properties:
            item = QListWidgetItem(swatch(p.color), p.name or p.id)
            item.setData(256, p.id)
            self.list.addItem(item)
        self.list.blockSignals(False)
        ids = [p.id for p in m.liner_properties]
        k = ids.index(chosen) if chosen in ids else (0 if ids else -1)
        self.list.setCurrentRow(k)
        self._show(k)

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
            self.table.setRowCount(0)
            return
        p = m.liner_properties[k]
        self.current = p.id
        self.name.setText(p.name)
        self._colour = p.color
        self.colour.setIcon(swatch(p.color))
        self.formulation.setCurrentIndex(max(self.formulation.findData(p.formulation), 0))
        self.layers.setValue(p.layers)
        for w, v in ((self.tensile_stiffness, p.tensile_stiffness),
                     (self.tensile_strength, p.tensile_strength),
                     (self.tensile_residual, p.tensile_residual), (self.expansion, p.expansion)):
            w.setText("" if v is None else units.number(v, ".6g"))
        self.table.setRowCount(len(p.components))
        for r, c in enumerate(p.components):
            for col, (key, _t, q) in enumerate(COLUMNS):
                self.table.setItem(r, col, QTableWidgetItem(_shown(m, getattr(c, key), q)))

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
                item = self.table.item(r, col)
                v = _kept(m, item.text() if item is not None else "", q)
                if v is not None:
                    row[key] = v
            if row:
                out.append(row)
        return out

    def say(self, text: str) -> None:
        self.message.setText(text)

    def add(self) -> None:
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
        self.refill()

    def apply(self) -> bool:
        if self.current is None:
            return False
        try:
            comps = self.components()
        except TableError as err:
            self.say(tr("Not a number: %s") % err.args[0])
            return False
        geo = {}
        for key, w in (("tensile_stiffness", self.tensile_stiffness),
                       ("tensile_strength", self.tensile_strength),
                       ("tensile_residual", self.tensile_residual),
                       ("expansion", self.expansion)):
            text = w.text().strip()
            if text:
                try:
                    geo[key] = float(text.replace(",", "."))
                except ValueError:
                    self.say(tr("Not a number: %s") % text)
                    return False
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
        self.model, self._do = m, do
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
        lay.addWidget(self.message)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Apply
                                   | QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(self.apply)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        open_at_content_size(self, QSize(640, 380))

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
