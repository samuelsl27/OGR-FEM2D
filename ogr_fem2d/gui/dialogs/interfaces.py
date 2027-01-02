# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The structural interfaces, the piles and the infinite boundary (spec 016,
part D).

* ``InterfaceDialog``: what a new interface is (asked when its line has
  been drawn with Boundaries > Add Structural Interface): its liner (a liner
  property, a geosynthetic too), the joint of its plus face (on the left of
  the line, from its first vertex) and of its minus face, or none; its ends;
  whether its line closes (a ring: the wall of a tunnel); the stage it is
  installed in.
* ``InterfacesDialog`` (Properties > Structural Interfaces...): a row per
  interface, its liner, its two joints, its ends and its stage; Apply writes
  what changed with ``interface_edit``.
* ``PileDialog``: what a new pile is (Boundaries > Add Pile): its section (a
  liner property of beams, per pile), the joint of its shaft, its spacing
  out of the plane, its diameter and perimeter, its tip, whether its head
  is open, its stage.
* ``PilesDialog`` (Properties > Piles...): a row per pile, its numbers and
  the force at its head in the stage shown; Apply writes with ``pile_edit``.
* ``InfiniteDialog`` (Boundaries > Infinite Boundary...): whether the
  external boundary goes on to infinity where no condition says otherwise
  (``condition_default``), and its pole (``infinite_pole_set``): the
  centroid of the external boundary, or a point given. Both go with the
  result (rule 12).

Each action is its operation, one step to undo each; what the model refuses
is said.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QSize
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
                               QFormLayout, QHeaderView, QLabel, QTableWidget, QTableWidgetItem,
                               QVBoxLayout)

from ogr_ui.i18n import tr

from ...model import model as md
from .. import units
from .fields import KeptCells, KeptEdit
from .frame import fit, following, not_a_number
from .loads import is_paste, paste_block, stage_columns

NONE = ""


def _joint_combo(m: md.Model, chosen: str, empty: bool = True) -> QComboBox:
    box = QComboBox()
    if empty:
        box.addItem(tr("None"), NONE)
    for p in m.joint_properties:
        box.addItem(p.name or p.id, p.id)
    box.setCurrentIndex(max(box.findData(chosen), 0))
    return box


def _liner_combo(m: md.Model, chosen: str, beams_only: bool = False) -> QComboBox:
    box = QComboBox()
    for p in m.liner_properties:
        if beams_only and p.formulation not in md.BEAM_FORMULATIONS:
            continue
        box.addItem(p.name or p.id, p.id)
    box.setCurrentIndex(max(box.findData(chosen), 0))
    return box


def _stage_combo(m: md.Model, k: int) -> QComboBox:
    box = QComboBox()
    box.addItems([s.name or s.id for s in m.stages])
    box.setCurrentIndex(k)
    return box


class InterfaceDialog(QDialog):
    """The properties of a new interface; ``values()`` the arguments of
    ``interface_add`` but its vertices."""

    def __init__(self, m: md.Model, stage: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Add Structural Interface"))
        self.model = m
        lay = QVBoxLayout(self)
        note = QLabel(tr(
            "A liner with a joint on its plus face (on the left of the line, from its first "
            "vertex), on its minus face, on both or on none. With one joint the liner rides on the "
            "other face; with two it has nodes of its own. The line parts the mesh, not the "
            "regions. It is not taken out."))
        note.setWordWrap(True)
        lay.addWidget(note)
        form = QFormLayout()
        self.liner = _liner_combo(m, "")
        form.addRow(tr("Liner property"), self.liner)
        self.plus = _joint_combo(m, NONE)
        form.addRow(tr("Joint of the plus face"), self.plus)
        self.minus = _joint_combo(m, NONE)
        form.addRow(tr("Joint of the minus face"), self.minus)
        self.open_start, self.open_end = QCheckBox(), QCheckBox()
        form.addRow(tr("First end open"), self.open_start)
        form.addRow(tr("Last end open"), self.open_end)
        self.closed = QCheckBox()
        self.closed.setToolTip(tr("The line closes from its last vertex to its first: a ring."))
        form.addRow(tr("Closed (a ring)"), self.closed)
        self.install = _stage_combo(m, stage)
        form.addRow(tr("Installed in"), self.install)
        lay.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        fit(self, QSize(460, 300))

    def values(self) -> dict:
        return {"liner": self.liner.currentData(), "joint_plus": self.plus.currentData(),
                "joint_minus": self.minus.currentData(), "closed": self.closed.isChecked(),
                "open_start": self.open_start.isChecked(), "open_end": self.open_end.isChecked(),
                "install": self.model.stages[self.install.currentIndex()].id}


class InterfacesDialog(QDialog):
    """The interfaces of the model; ``do(op, **kwargs)`` writes a change."""

    COLUMNS = ("Interface", "Liner", "Joint plus", "Joint minus", "First end open",
               "Last end open", "Installed in")

    def __init__(self, m: md.Model, do: Callable, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Structural Interfaces"))
        self.model, self._do = m, following(self, do)
        lay = QVBoxLayout(self)
        note = QLabel(tr("An interface is drawn with Boundaries > Add Structural Interface and "
                         "deleted with Boundaries > Delete Boundary, its line."))
        note.setWordWrap(True)
        lay.addWidget(note)
        self.table = QTableWidget(len(m.interfaces), len(self.COLUMNS))
        self.table.setHorizontalHeaderLabels([tr(c) for c in self.COLUMNS])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.rows = []
        for k, x in enumerate(m.interfaces):
            self.table.setItem(k, 0, QTableWidgetItem(x.name or tr("Interface %d") % k))
            liner = _liner_combo(m, x.liner)
            plus, minus = _joint_combo(m, x.joint_plus), _joint_combo(m, x.joint_minus)
            first, last = QCheckBox(), QCheckBox()
            first.setChecked(x.open_start)
            last.setChecked(x.open_end)
            install = _stage_combo(m, x.installed.index(True) if True in x.installed else 0)
            for c, w in ((1, liner), (2, plus), (3, minus), (4, first), (5, last), (6, install)):
                self.table.setCellWidget(k, c, w)
            self.rows.append((liner, plus, minus, first, last, install))
        lay.addWidget(self.table, 1)
        self.message = QLabel("")
        self.message.setWordWrap(True)
        lay.addWidget(self.message)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Apply
                                   | QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(self.apply)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        fit(self, QSize(760, 300))

    def changes(self) -> list[tuple[int, dict]]:
        m = self.model
        out = []
        for k, (liner, plus, minus, first, last, install) in enumerate(self.rows):
            x = m.interfaces[k]
            args = {}
            for key, now, was in (("liner", liner.currentData(), x.liner),
                                  ("joint_plus", plus.currentData(), x.joint_plus),
                                  ("joint_minus", minus.currentData(), x.joint_minus),
                                  ("open_start", first.isChecked(), x.open_start),
                                  ("open_end", last.isChecked(), x.open_end)):
                if now != was:
                    args[key] = now
            was_i = x.installed.index(True) if True in x.installed else 0
            if install.currentIndex() != was_i:
                args["install"] = m.stages[install.currentIndex()].id
            if args:
                out.append((k, args))
        return out

    def apply(self) -> bool:
        for k, args in self.changes():
            _got, why = self._do("interface_edit", interface=k, **args)
            if why:
                self.message.setText(why)
                return False
        self.message.setText(tr("Applied."))
        return True


#: the numbers of a pile: (key, its name, its magnitude (``units.measure``), what it has by
#: default, in the units kept, and empty allowed)
PILE_NUMBERS = (("spacing", "Spacing out of the plane S", "length", 1.0, False),
                ("diameter", "Diameter D", "length", 1.0, False),
                ("perimeter", "Perimeter; empty: pi D", "length", None, True),
                ("tip_stiffness", "Tip stiffness kb", "pressure_rate", 0.0, False),
                ("tip_area", "Tip area; empty: pi D^2 / 4", "area", None, True),
                ("tip_resistance", "Tip resistance per pile; empty: no tip", "force", None,
                 True))


class PileDialog(QDialog):
    """The properties of a new pile; ``values()`` the arguments of
    ``pile_add`` but its vertices (ValueError for a field that is not a
    number)."""

    def __init__(self, m: md.Model, stage: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Add Pile"))
        self.model = m
        lay = QVBoxLayout(self)
        note = QLabel(tr(
            "A row of piles, S apart out of the plane: its head at the first vertex of the line. "
            "Its section is given per pile and divided by S, as its tip and the force at its "
            "head; the joint of its shaft is scaled by perimeter / (2 S)."))
        note.setWordWrap(True)
        lay.addWidget(note)
        form = QFormLayout()
        self.section = _liner_combo(m, "", beams_only=True)
        form.addRow(tr("Section (liner property)"), self.section)
        self.shaft = _joint_combo(m, "", empty=False)
        form.addRow(tr("Joint of the shaft"), self.shaft)
        self.fields = {}
        for key, text, measure, default, _empty in PILE_NUMBERS:
            w = KeptEdit(default, units.measure(m, measure)[0])
            form.addRow(units.titled(m, text, measure), w)
            self.fields[key] = w
        self.open_head = QCheckBox()
        self.open_head.setChecked(True)
        form.addRow(tr("Head open (on a free boundary)"), self.open_head)
        self.install = _stage_combo(m, stage)
        form.addRow(tr("Installed in"), self.install)
        lay.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        fit(self, QSize(460, 380))

    def values(self) -> dict:
        out = {"section": self.section.currentData(), "shaft": self.shaft.currentData(),
               "open_head": self.open_head.isChecked(),
               "install": self.model.stages[self.install.currentIndex()].id}
        for key, _text, _measure, _default, empty in PILE_NUMBERS:
            try:
                v = self.fields[key].read(empty=empty)
            except ValueError:
                raise ValueError(key) from None
            if v is not None:
                out[key] = v
        return out


class PilesDialog(QDialog):
    """The piles of the model, and the force at their heads in every stage (spec
    040, D17: a column per stage); ``do(op, **kwargs)`` writes a change."""

    COLUMNS = (("Pile", ""), ("Section", ""), ("Shaft", ""), ("S", "length"), ("D", "length"),
               ("Tip resistance", "force"))

    def __init__(self, m: md.Model, do: Callable, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Piles"))
        self.model, self._do = m, following(self, do)
        lay = QVBoxLayout(self)
        note = QLabel(tr("A pile is drawn with Boundaries > Add Pile."))
        note.setWordWrap(True)
        lay.addWidget(note)
        self.table = QTableWidget(len(m.piles), len(self.COLUMNS))
        self.table.setHorizontalHeaderLabels([units.titled(m, c, measure)
                                              for c, measure in self.COLUMNS])
        self.cells = KeptCells(self.table)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.rows = []
        for k, x in enumerate(m.piles):
            self.table.setItem(k, 0, QTableWidgetItem(x.name or tr("Pile %d") % k))
            section = _liner_combo(m, x.section, beams_only=True)
            shaft = _joint_combo(m, x.shaft, empty=False)
            self.table.setCellWidget(k, 1, section)
            self.table.setCellWidget(k, 2, shaft)
            for c, v in ((3, x.spacing), (4, x.diameter), (5, x.tip_resistance)):
                self.cells.put(k, c, v, units.measure(m, self.COLUMNS[c][1])[0])
            self.rows.append((section, shaft))
        lay.addWidget(self.table, 1)
        factor, unit = units.measure(m, "force")
        what = QLabel(tr("The force at the head of each pile in each stage (%s, a total):") % unit)
        what.setWordWrap(True)
        lay.addWidget(what)
        self.heads = QTableWidget(2 * len(m.piles), 0)
        stage_columns(self.heads, m)
        self.head_cells = KeptCells(self.heads)
        names = []
        for k, x in enumerate(m.piles):
            for axis in (0, 1):
                names.append(f"{x.name or tr('Pile %d') % k}, {'xy'[axis]}")
                for s in range(len(m.stages)):
                    self.head_cells.put(2 * k + axis, s, self._head(x, s)[axis], factor)
        self.heads.setVerticalHeaderLabels(names)
        self.heads.installEventFilter(self)
        lay.addWidget(self.heads, 1)
        self.message = QLabel("")
        self.message.setWordWrap(True)
        lay.addWidget(self.message)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Apply
                                   | QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(self.apply)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        fit(self, QSize(820, 440))

    @staticmethod
    def _head(x: md.Pile, s: int) -> tuple[float, float]:
        return tuple(x.head_loads[s]) if s < len(x.head_loads) else (0.0, 0.0)

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 (Qt API)
        if obj is self.heads and is_paste(event):
            self.message.setText(paste_block(self.heads, QApplication.clipboard().text()))
            return True
        return super().eventFilter(obj, event)

    def changes(self) -> list[tuple[int, dict]]:
        """(pile, the arguments of ``pile_edit``) of the rows changed
        (ValueError for a cell that is not a number)."""
        m = self.model
        out = []
        for k, (section, shaft) in enumerate(self.rows):
            x = m.piles[k]
            args = {}
            if section.currentData() != x.section:
                args["section"] = section.currentData()
            if shaft.currentData() != x.shaft:
                args["shaft"] = shaft.currentData()
            for c, key in ((3, "spacing"), (4, "diameter"), (5, "tip_resistance")):
                v = self.cells.read(k, c)
                if v != getattr(x, key) and (v is not None or key == "tip_resistance"):
                    args[key] = v
            heads = {}
            for s, stage in enumerate(m.stages):
                head = tuple(self.head_cells.read(2 * k + axis, s) or 0.0 for axis in (0, 1))
                if head != self._head(x, s):
                    heads[stage.id] = list(head)
            if heads:
                args["head_loads"] = heads
            if args:
                out.append((k, args))
        return out

    def apply(self) -> bool:
        try:
            changes = self.changes()
        except ValueError:
            not_a_number(self)
            return False
        for k, args in changes:
            _got, why = self._do("pile_edit", pile=k, **args)
            if why:
                self.message.setText(why)
                return False
        self.message.setText(tr("Applied."))
        return True


class InfiniteDialog(QDialog):
    """The infinite boundary of the model; ``do(op, **kwargs)`` writes it."""

    def __init__(self, m: md.Model, do: Callable, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Infinite Boundary"))
        self.model, self._do = m, following(self, do)
        lay = QVBoxLayout(self)
        note = QLabel(tr(
            "Infinite elements on the external boundary (Zienkiewicz and Taylor 2000, §9.13): "
            "the displacement decays as 1/r from the pole, elastic. A span is free, fixed or "
            "infinite by its condition; this says what the rest is. In plane strain a load "
            "that is not self-equilibrated has no bounded displacement: the result says so."))
        note.setWordWrap(True)
        lay.addWidget(note)
        form = QFormLayout()
        self.infinite = QCheckBox()
        self.infinite.setChecked(m.default_restraint == md.INFINITE)
        self._rest = m.default_restraint                 # what it goes back to
        form.addRow(tr("The rest of the external boundary is infinite"), self.infinite)
        length = units.measure(m, "length")[0]
        x, y = m.infinite_pole if m.infinite_pole is not None else (None, None)
        self.x, self.y = KeptEdit(x, length), KeptEdit(y, length)
        self.x.setPlaceholderText(tr("empty: the centroid"))
        self.y.setPlaceholderText(tr("empty: the centroid"))
        form.addRow(units.titled(m, "Pole x", "length"), self.x)
        form.addRow(units.titled(m, "Pole y", "length"), self.y)
        lay.addLayout(form)
        self.message = QLabel("")
        self.message.setWordWrap(True)
        lay.addWidget(self.message)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Apply
                                   | QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(self.apply)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        fit(self, QSize(460, 260))

    def apply(self) -> bool:
        try:
            x, y = self.x.read(), self.y.read()
        except ValueError:
            not_a_number(self)
            return False
        if (x is None) != (y is None):
            self.message.setText(tr("Give the two coordinates of the pole, or none."))
            return False
        m = self.model
        kind = md.INFINITE if self.infinite.isChecked() else (
            self._rest if self._rest != md.INFINITE else md.SIDES_BASE)
        if kind != m.default_restraint:
            _got, why = self._do("condition_default", kind=kind)
            if why:
                self.message.setText(why)
                return False
        pole = None if x is None else (x, y)
        if pole != m.infinite_pole:
            _got, why = self._do("infinite_pole_set", pole=None if pole is None else list(pole))
            if why:
                self.message.setText(why)
                return False
        self.message.setText(tr("Applied."))
        return True
