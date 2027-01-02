# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The joints (spec 015, part D).

* ``JointPropertiesDialog`` (Properties > Joint Properties...): the list of the
  properties on the left, the one chosen on the right, as the bolts': name,
  colour, the criterion (elastic; Mohr-Coulomb; Barton-Bandis), the
  stiffnesses kn and ks, the strength of each criterion (c, phi and the
  tension cut-off; JRC, JCS, phi_r and phi_max), the dilatancy psi, the
  residual (in Barton-Bandis, JRC = 0) and the mark of the strength
  reduction. The fields a criterion does not take are disabled, saying why.
  Each action is its operation (``joint_property_set``,
  ``joint_property_delete``), one step to undo each; what the model refuses
  is said. The values are shown in the model's units and kept in SI. The
  defaults (those of the program of reference) change the result and go
  with it (rule 12).
* ``JointsDialog`` (Properties > Joints...): a row per joint, its name, its
  property, its two ends (open or closed), the stage it is installed in and
  the one it slips from (D7); Apply writes what changed with ``joint_edit``.
* ``JointNetworksDialog`` (Boundaries > Joint Networks...): a family of
  parallel joints in a closed boundary (D10): new, or one of the model's to
  edit (its joints made again), ungroup or delete.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QSize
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

CRITERION_NAMES = ((md.JOINT_ELASTIC, "None (elastic)"),
                   (md.JOINT_MOHR_COULOMB, "Mohr-Coulomb"),
                   (md.JOINT_BARTON_BANDIS, "Barton-Bandis"))
#: the numbers of a property: (key, its name, its quantity; None: degrees or as kept)
NUMBERS = (("kn", "Normal stiffness kn", Q.JOINT_STIFFNESS),
           ("ks", "Shear stiffness ks", Q.JOINT_STIFFNESS),
           ("cohesion", "Cohesion c", Q.PRESSURE),
           ("phi", "Friction angle phi (deg)", None),
           ("tension", "Tensile strength", Q.PRESSURE),
           ("jrc", "JRC", None),
           ("jcs", "JCS", Q.PRESSURE),
           ("phi_r", "Residual friction angle phi_r (deg)", None),
           ("max_angle", "Largest angle phi_max (deg)", None),
           ("psi", "Dilatancy angle psi (deg)", None),
           ("residual_cohesion", "Residual cohesion", Q.PRESSURE),
           ("residual_phi", "Residual friction angle (deg)", None),
           ("residual_tension", "Residual tensile strength", Q.PRESSURE))
MC = ("cohesion", "phi", "tension")
BB = ("jrc", "jcs", "phi_r", "max_angle")
MC_RESIDUAL = ("residual_cohesion", "residual_phi", "residual_tension")
#: how the joint lets the heat cross (spec 035, D3), as the dialog says it
INSULATIONS = (("none", "None: the heat crosses as if there were no joint"),
               ("perfect", "Perfect: no heat crosses"),
               ("conductance", "Through a conductance"))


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
    unit = "" if q is None else units.label(m, q)
    return f"{tr(text)} ({unit})" if unit else tr(text)


class JointPropertiesDialog(Unapplied, QDialog):
    """``do(op, **kwargs)`` gives (the result, the refusal or None);
    ``model()`` gives the model as it is now."""

    def __init__(self, model: Callable[[], md.Model], do: Callable, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Joint Properties"))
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
        self.criterion = QComboBox()
        for key, text in CRITERION_NAMES:
            self.criterion.addItem(tr(text), key)
        form.addRow(tr("Criterion"), self.criterion)
        right.addLayout(form)
        self.fields: dict[str, KeptEdit] = {}
        for title, keys in (("Stiffness", ("kn", "ks")), ("Mohr-Coulomb", MC),
                            ("Barton-Bandis", BB), ("Dilatancy", ("psi",)),
                            ("Residual", MC_RESIDUAL)):
            box = QGroupBox(tr(title))
            box_form = QFormLayout(box)
            if title == "Residual":
                self.residual = QCheckBox(tr("A residual strength after its peak (Barton-Bandis: "
                                             "JRC = 0)"))
                box_form.addRow(self.residual)
            for key in keys:
                text, q = next((t, qq) for k, t, qq in NUMBERS if k == key)
                edit = KeptEdit()
                self.fields[key] = edit
                box_form.addRow(_label(m, text, q), edit)
            if title == "Stiffness":                                     # spec 042, D16
                self.max_closure = KeptEdit()
                self.max_closure.setPlaceholderText(tr("none: kn constant"))
                self.max_closure.setToolTip(tr(
                    "The closure the joint cannot go past. With it, kn is the stiffness with no "
                    "stress and grows as the joint closes (Bandis, Lumsden and Barton, 1983): "
                    "σ = kn δ / (1 − δ/δm)."))
                box_form.addRow(_label(m, "Largest closure δm", Q.LENGTH), self.max_closure)
            right.addWidget(box)
        self.ssr = QCheckBox(tr("The strength reduction (SSR) reduces it"))
        right.addWidget(self.ssr)
        # spec 035 (D3, D25): the heat across the joint
        heat = QGroupBox(tr("The heat (thermal analysis)"))
        heat_form = QFormLayout(heat)
        self.insulation = QComboBox()
        for key, text in INSULATIONS:
            self.insulation.addItem(tr(text), key)
        heat_form.addRow(tr("Insulation"), self.insulation)
        self.conductance = KeptEdit()
        heat_form.addRow(tr("Conductance h_j (W/m²/°C; no default)"), self.conductance)
        right.addWidget(heat)
        note = QLabel(tr(
            "Tension positive in the engine; an open joint carries no traction. The stiffnesses "
            "by default are those of the program of reference, and go with the result."))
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
        self.criterion.currentIndexChanged.connect(self._enable)
        self.insulation.currentIndexChanged.connect(self._enable)
        self.residual.toggled.connect(self._enable)
        self._colour = md.JointProperty("").color
        self.current: Optional[str] = None
        self.refill()
        fit(self, QSize(620, 640), right)

    def refill(self, chosen: Optional[str] = None) -> None:
        m = self._model()
        self.list.blockSignals(True)
        self.list.clear()
        for p in m.joint_properties:
            item = QListWidgetItem(swatch(p.color), p.name or p.id)
            item.setData(256, p.id)
            self.list.addItem(item)
        ids = [p.id for p in m.joint_properties]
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
        ids = [p.id for p in self._model().joint_properties]
        return ids.index(self.current) if self.current in ids else -1

    def discard(self) -> None:
        self._show(self.shown_row())

    def _show(self, k: int) -> None:
        m = self._model()
        on = 0 <= k < len(m.joint_properties)
        for w in (self.name, self.colour, self.criterion, self.residual, self.ssr,
                  self.delete_button, self.insulation, self.conductance, self.max_closure,
                  *self.fields.values()):
            w.setEnabled(on)
        if not on:
            self.current = None
            self.forget()
            return
        p = m.joint_properties[k]
        self.current = p.id
        self.name.setText(p.name)
        self._colour = p.color
        self.colour.setIcon(swatch(p.color))
        self.criterion.setCurrentIndex(max(self.criterion.findData(p.criterion), 0))
        for key, _t, q in NUMBERS:
            self.fields[key].setText(_shown(m, getattr(p, key), q))
        self.residual.setChecked(p.residual)
        self.ssr.setChecked(p.ssr)
        self.insulation.setCurrentIndex(max(self.insulation.findData(p.insulation), 0))
        self.conductance.setText("" if p.conductance is None else repr(p.conductance))
        self.max_closure.setText(_shown(m, p.max_closure, Q.LENGTH))
        self._enable()
        self.mark()

    def _enable(self, *_a) -> None:
        """The fields the criterion takes, the others disabled saying why."""
        if self.current is None:
            return
        criterion = self.criterion.currentData()
        mc, bb = criterion == md.JOINT_MOHR_COULOMB, criterion == md.JOINT_BARTON_BANDIS
        for key in MC:
            self.fields[key].setEnabled(mc)
            self.fields[key].setToolTip("" if mc else tr("Only Mohr-Coulomb takes it."))
        for key in BB:
            self.fields[key].setEnabled(bb)
            self.fields[key].setToolTip("" if bb else tr("Only Barton-Bandis takes it."))
        self.fields["psi"].setEnabled(mc or bb)
        for w in (self.fields["psi"], self.residual, self.ssr):
            w.setToolTip("" if mc or bb else tr("An elastic joint has no strength."))
        self.conductance.setToolTip("" if self.insulation.currentData() == "conductance" else tr(
            "Only the insulation by a conductance takes it."))
        self.residual.setEnabled(mc or bb)
        self.ssr.setEnabled(mc or bb)
        self.conductance.setEnabled(self.insulation.currentData() == "conductance")
        for key in MC_RESIDUAL:
            on = mc and self.residual.isChecked()
            self.fields[key].setEnabled(on)
            self.fields[key].setToolTip("" if on else tr(
                "A Mohr-Coulomb joint with a residual strength takes it."))

    def _pick_colour(self) -> None:
        from PySide6.QtGui import QColor
        c = QColorDialog.getColor(QColor(self._colour), self, tr("Colour"))
        if c.isValid():
            self._colour = c.name()
            self.colour.setIcon(swatch(self._colour))

    def values(self) -> dict:
        """The numbers as the operation takes them, those of the fields
        enabled (TableError for a text that is not a number)."""
        m = self._model()
        out = {}
        for key, _t, q in NUMBERS:
            edit = self.fields[key]
            if not edit.isEnabled():
                continue
            v = _kept(m, edit.text(), q)
            if v is not None:
                out[key] = v
        out["residual"] = self.residual.isChecked() if self.residual.isEnabled() else False
        out["ssr"] = self.ssr.isChecked()
        out["max_closure"] = _kept(m, self.max_closure.text(), Q.LENGTH)
        out["insulation"] = self.insulation.currentData()
        text = self.conductance.text().strip()
        if out["insulation"] == "conductance" and text:
            try:
                out["conductance"] = float(text)
            except ValueError:
                raise TableError(text) from None
        else:
            out["conductance"] = None
        return out

    def say(self, text: str) -> None:
        self.message.setText(text)

    def add(self) -> None:
        if not self.settle():
            return
        got, why = self._do("joint_property_set", name=tr("Joint"))
        if why:
            self.say(why)
            return
        self.refill(got["property"])

    def delete(self) -> None:
        if self.current is None:
            return
        _got, why = self._do("joint_property_delete", property=self.current)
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
        _got, why = self._do("joint_property_set", property=self.current, name=self.name.text(),
                             color=self._colour, criterion=self.criterion.currentData(),
                             values=values)
        self.say(why or tr("Applied."))
        if not why:
            self.refill(self.current)
        return why is None


class JointsDialog(QDialog):
    """The joints of the model; ``do(op, **kwargs)`` writes a change."""

    COLUMNS = ("Joint", "Property", "First end open", "Last end open", "Installed in",
               "Slips from", "Network", "XFEM")

    def __init__(self, m: md.Model, do: Callable, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Joints"))
        self.model, self._do = m, following(self, do)
        lay = QVBoxLayout(self)
        note = QLabel(tr("A joint is drawn with Boundaries > Add Joint and deleted with Boundaries > "
                         "Delete Joint. Closed ends: its two faces are one node there; open, "
                         "where it reaches a free boundary or another joint. A joint is drawn "
                         "open where it reaches the external boundary. Before the stage it "
                         "slips from, it is elastic. XFEM: the mesh does not follow the joint, which "
                         "cuts the elements; its ends are then what the geometry gives (one inside "
                         "the material stops at the last side of an element it crosses)."))
        note.setWordWrap(True)
        lay.addWidget(note)
        self.table = QTableWidget(len(m.joints), len(self.COLUMNS))
        self.table.setHorizontalHeaderLabels([tr(c) for c in self.COLUMNS])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        stage_names = [s.name or s.id for s in m.stages]
        self.rows = []
        for k, j in enumerate(m.joints):
            b = m.boundary(j.boundary)
            self.table.setItem(k, 0, QTableWidgetItem(b.name if b is not None and b.name
                                                      else tr("Joint %d") % k))
            prop = QComboBox()
            for p in m.joint_properties:
                prop.addItem(p.name or p.id, p.id)
            prop.setCurrentIndex(max(prop.findData(j.property), 0))
            first, last = QCheckBox(), QCheckBox()
            first.setChecked(j.open_start)
            last.setChecked(j.open_end)
            install, slip = QComboBox(), QComboBox()
            install.addItems(stage_names)
            slip.addItems(stage_names)
            install.setCurrentIndex(j.installed.index(True) if True in j.installed else 0)
            slip.setCurrentIndex(j.slips.index(True) if True in j.slips else 0)
            for c, w in ((1, prop), (2, first), (3, last), (4, install), (5, slip)):
                self.table.setCellWidget(k, c, w)
            self.table.setItem(k, 6, QTableWidgetItem(j.network or "-"))
            xfem = QCheckBox()
            xfem.setChecked(j.xfem)
            self.table.setCellWidget(k, 7, xfem)
            # the ends of an XFEM joint are the geometry's (spec 031, D3)
            for box in (first, last):
                box.setEnabled(not j.xfem)
            xfem.toggled.connect(lambda on, f=first, la=last: (f.setEnabled(not on),
                                                                la.setEnabled(not on)))
            self.rows.append((prop, first, last, install, slip, xfem))
        lay.addWidget(self.table, 1)
        self.message = QLabel("")
        self.message.setWordWrap(True)
        lay.addWidget(self.message)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Apply
                                   | QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(self.apply)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        fit(self, QSize(720, 320))

    def changes(self) -> list[tuple[int, dict]]:
        """(joint, the arguments of ``joint_edit``) of the rows changed."""
        m = self.model
        out = []
        for k, (prop, first, last, install, slip, xfem) in enumerate(self.rows):
            j = m.joints[k]
            args = {}
            if prop.currentData() != j.property:
                args["property"] = prop.currentData()
            if first.isChecked() != j.open_start:
                args["open_start"] = first.isChecked()
            if last.isChecked() != j.open_end:
                args["open_end"] = last.isChecked()
            if xfem.isChecked() != j.xfem:
                args["xfem"] = xfem.isChecked()
            was_i = j.installed.index(True) if True in j.installed else 0
            was_s = j.slips.index(True) if True in j.slips else was_i
            if install.currentIndex() != was_i or slip.currentIndex() != was_s:
                args["install"] = m.stages[install.currentIndex()].id
                args["slip"] = m.stages[slip.currentIndex()].id
            if args:
                out.append((k, args))
        return out

    def apply(self) -> bool:
        for k, args in self.changes():
            _got, why = self._do("joint_edit", joint=k, **args)
            if why:
                self.message.setText(why)
                return False
        self.message.setText(tr("Applied."))
        return True


class JointNetworksDialog(QDialog):
    """A network of parallel joints, new or of the model; ``do(op,
    **kwargs)`` writes it."""

    NEW = "__new__"

    def __init__(self, m: md.Model, stage: int, do: Callable, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Joint Networks"))
        self.model, self._do, self.stage = m, do, stage
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.network = QComboBox()
        self.network.addItem(tr("New network"), self.NEW)
        for x in m.joint_networks:
            self.network.addItem(x.id, x.id)
        form.addRow(tr("Network"), self.network)
        self.region = QComboBox()
        for b in m.boundaries:
            if b.closed:
                self.region.addItem(b.name or b.id, b.id)
        form.addRow(tr("Inside the boundary"), self.region)
        self.property = QComboBox()
        for p in m.joint_properties:
            self.property.addItem(p.name or p.id, p.id)
        form.addRow(tr("Joint property"), self.property)
        self.angle, self.spacing = QLineEdit("0"), QLineEdit("")
        self.x, self.y = QLineEdit("0"), QLineEdit("0")
        self.length, self.bridge, self.shift = QLineEdit(""), QLineEdit("0"), QLineEdit("0")
        length = units.label(m, Q.LENGTH)
        form.addRow(tr("Angle from the horizontal (deg)"), self.angle)
        form.addRow(tr("Spacing (%s)") % length, self.spacing)
        form.addRow(tr("A joint passes through x (%s)") % length, self.x)
        form.addRow(tr("A joint passes through y (%s)") % length, self.y)
        form.addRow(tr("Length (%s; empty: infinite)") % length, self.length)
        form.addRow(tr("Bridge between two of a line (%s)") % length, self.bridge)
        form.addRow(tr("Shift from a line to the next (fraction)"), self.shift)
        self.open_ends = QComboBox()                     # spec 042, D5
        for text, value in ((tr("Open where they reach the external boundary"), None),
                            (tr("All closed"), False), (tr("All open"), True)):
            self.open_ends.addItem(text, value)
        form.addRow(tr("Ends"), self.open_ends)
        self.xfem = QCheckBox(tr("XFEM: the mesh does not follow its joints (they cut the elements)"))
        form.addRow(self.xfem)
        stage_names = [s.name or s.id for s in m.stages]
        self.install, self.slip = QComboBox(), QComboBox()
        self.install.addItems(stage_names)
        self.slip.addItems(stage_names)
        self.install.setCurrentIndex(stage)
        self.slip.setCurrentIndex(stage)
        form.addRow(tr("Installed in"), self.install)
        form.addRow(tr("Slips from"), self.slip)
        lay.addLayout(form)
        row = QHBoxLayout()
        self.ungroup_button = QPushButton(tr("Ungroup"))
        self.delete_button = QPushButton(tr("Delete"))
        self.ungroup_button.clicked.connect(self.ungroup)
        self.delete_button.clicked.connect(self.delete)
        row.addWidget(self.ungroup_button)
        row.addWidget(self.delete_button)
        lay.addLayout(row)
        note = QLabel(tr("Parallel joints with no randomness: the same data, the same network. "
                         "Editing a network makes its joints again."))
        note.setWordWrap(True)
        lay.addWidget(note)
        self.message = QLabel("")
        self.message.setWordWrap(True)
        lay.addWidget(self.message)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Apply
                                   | QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(self.apply)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.network.currentIndexChanged.connect(self._show)
        self._show()
        fit(self, QSize(460, 480))

    def _current(self) -> Optional[md.JointNetwork]:
        nid = self.network.currentData()
        return next((x for x in self.model.joint_networks if x.id == nid), None)

    def _show(self, *_a) -> None:
        x = self._current()
        self.ungroup_button.setEnabled(x is not None)
        self.delete_button.setEnabled(x is not None)
        if x is None:
            return
        m = self.model
        self.region.setCurrentIndex(max(self.region.findData(x.region), 0))
        self.property.setCurrentIndex(max(self.property.findData(x.property), 0))
        self.angle.setText(units.number(x.angle, ".6g"))
        for edit, value in ((self.spacing, x.spacing), (self.x, x.origin[0]),
                            (self.y, x.origin[1]), (self.bridge, x.bridge)):
            edit.setText(units.number(units.to_user_value(m, value, Q.LENGTH), ".6g"))
        self.length.setText("" if x.length is None else
                            units.number(units.to_user_value(m, x.length, Q.LENGTH), ".6g"))
        self.shift.setText(units.number(x.shift, ".6g"))
        self.open_ends.setCurrentIndex((None, False, True).index(x.open_ends))
        self.xfem.setChecked(x.xfem)

    def arguments(self) -> dict:
        """What ``joint_network_add`` takes (TableError: not a number)."""
        m = self.model

        def length(edit):
            text = edit.text().strip()
            return None if not text else units.from_user_value(m, read_number(text), Q.LENGTH)
        return {"region": self.region.currentData(), "property": self.property.currentData(),
                "angle": read_number(self.angle.text()), "spacing": length(self.spacing),
                "origin": [length(self.x) or 0.0, length(self.y) or 0.0],
                "length": length(self.length), "bridge": length(self.bridge) or 0.0,
                "shift": read_number(self.shift.text() or "0"),
                "open_ends": self.open_ends.currentData(), "xfem": self.xfem.isChecked(),
                "install": m.stages[self.install.currentIndex()].id,
                "slip": m.stages[self.slip.currentIndex()].id}

    def apply(self) -> bool:
        try:
            args = self.arguments()
        except TableError as err:
            self.message.setText(tr("Not a number: %s") % err.args[0])
            return False
        x = self._current()
        if x is None:
            got, why = self._do("joint_network_add", **args)
            if not why:
                self.message.setText(tr("%d joints added.") % len(got["joints"]))
            else:
                self.message.setText(why)
            return why is None
        values = {k: args[k] for k in ("angle", "spacing", "origin", "length", "bridge", "shift",
                                       "open_ends", "property", "xfem")}
        _got, why = self._do("joint_network_edit", network=x.id, values=values)
        self.message.setText(why or tr("Applied."))
        return why is None

    def ungroup(self) -> None:
        x = self._current()
        if x is not None:
            _got, why = self._do("joint_ungroup", network=x.id)
            self.message.setText(why or tr("Its joints are on their own now."))

    def delete(self) -> None:
        x = self._current()
        if x is not None:
            _got, why = self._do("joint_network_delete", network=x.id)
            self.message.setText(why or tr("Deleted, with its joints."))
