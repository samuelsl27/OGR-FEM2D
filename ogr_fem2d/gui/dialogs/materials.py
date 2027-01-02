# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The materials (spec 006, T26; RF-14; spec 004, D9, D11 and D16): the list
of the model's materials on the left, each with its colour, and the one
chosen on the right, as the reference program's dialog had them.

* **each action is an operation, done at once** (one step to undo each):
  Add (``material_set`` without an id), Delete (``material_delete``, which
  refuses a material a region has, and the dialog says so), Apply
  (``material_set`` with only what changed). Choosing another material, or
  closing, with something not applied asks once (spec 040, D14);
* **E and nu have no default** (D16): a new material shows them «to be
  given», and the list marks a material without them, which calculating
  refuses naming it;
* **the unit weight acts only with self weight** (D11): the field is
  enabled only with an initial loading that has the body force, and says
  why when it is not;
* the values are shown in the model's units and kept in kPa and kN/m³
  (``dialogs.fields``);
* **the law** (spec 008, RF-17, D15): elastic, Mohr-Coulomb, Drucker-Prager
  or generalized Hoek-Brown, each with its parameters on a page of its
  own; the defaults written (dilatancy 0, no tension cut-off, the plane
  strain match), an empty optional value says «none»; Hoek-Brown by m_b, s
  and a or by GSI, m_i and D, the latter showing the m_b, s and a the core
  gives (Hoek, Carranza-Torres and Corkum 2002), for peak and residual;
* **«Apply the strength reduction»** (spec 009, D11): marked by default;
  disabled in an elastic material, which has no strength to reduce; with
  Hoek-Brown, the dialog says it cannot be reduced (D9) and that the
  calculation refuses it marked;
* **the anisotropic elasticity** (spec 022, D2-D9): a material type of its
  own, with its kind (transversely isotropic or orthotropic), the constants
  each kind asks (E3 and ν23 only in the orthotropic one) and the angle of
  axis 1 from x; the words say what each ν is (νij = −εj/εi under σi), which
  axis is out of the plane, and that it is slower with the Rust engine. E
  and ν are disabled with it: its stiffness is its constants;
* **the hardening-softening law** (spec 024): its hardening law (the
  source's, with the limit φ, the intact c, εᶠ and εᶜ, or a table of rows
  κ, φ, c with buttons to add and take away rows), the limit ψ and the
  dilatancy (Rowe's, or with no contraction); E and ν are its elasticity.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDialog, QDialogButtonBox,
                               QFormLayout,
                               QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
                               QListWidget, QListWidgetItem, QPushButton, QStackedWidget,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from ogr_core.materials import calculate_hoek_brown

from ogr_core.units import Quantity as Q
from ogr_ui.i18n import tr

from ...model import dynamic
from ...model import model as md
from .. import units
from .fields import Number
from .frame import Unapplied, fit, numbers_in, row_on

#: the initial loadings, as the reference program names them
LOADINGS = ((md.FIELD_STRESS, "Field stress only"),
            (md.FIELD_AND_BODY, "Field stress and body force"),
            (md.BODY_FORCE, "Body force only"),
            (md.NO_LOADING, "None"))
WITH_WEIGHT = (md.FIELD_AND_BODY, md.BODY_FORCE)

#: the laws (spec 008, D15) and the matches of Drucker-Prager, as shown
LAW_NAMES = ((md.ELASTIC_LAW, "Elastic"), (md.MOHR_COULOMB, "Mohr-Coulomb"),
             (md.DRUCKER_PRAGER, "Drucker-Prager"), (md.HOEK_BROWN, "Generalized Hoek-Brown"),
             (md.POWER_CURVE, "Power curve"), (md.ANISOTROPIC, "Elastic, anisotropic"),
             (md.DUNCAN_CHANG, "Duncan-Chang (hyperbolic)"),
             (md.CAM_CLAY, "Modified Cam-Clay"),
             (md.STRAIN_HARDENING, "Hardening-softening (Vermeer and de Borst)"),
             (md.HARDENING_SOIL, "Hardening Soil (Schanz; Benz)"))
#: the two ways of the internal parameters of Hardening Soil (spec 026, D7)
HS_INTERNAL_NAMES = ((md.HS_CALIBRATED, "Calibrated from E50, Eoed and K0nc"),
                     (md.HS_GIVEN, "Given: Ei, α, Ks/Kc"))
#: the two hardening laws and the two dilatancies of the hardening-softening
#: law (spec 024, D3, D4)
SH_HARDENING_NAMES = ((md.SH_SOURCE, "The source's law (φ, c, εᶠ, εᶜ)"),
                      (md.SH_TABLE, "A table of κ, φ, c"))
SH_DILATANCY_NAMES = ((md.SH_ROWE, "Rowe's"), (md.SH_NO_CONTRACTION, "Rowe's, with no contraction"))
#: the two forms of the shear and the two initial surfaces of Cam-Clay (spec 023)
CC_SHEAR_NAMES = ((md.CC_G, "Shear modulus G constant"), (md.CC_NU, "Poisson's ratio ν constant"),
                  (md.CC_RATIO, "Shear modulus G proportional to pc"))
CC_INITIAL_NAMES = ((md.CC_OCR, "Overconsolidation ratio OCR"),
                    (md.CC_PC, "Preconsolidation pressure pc"))
#: the two forms of Poisson's ratio of Duncan-Chang (spec 022, D24)
DC_FORM_NAMES = ((md.DC_CONSTANT, "Constant ν"), (md.DC_BULK, "Bulk modulus B"))
#: the two anisotropic materials (spec 022, D4)
ANISO_NAMES = ((md.TRANSVERSE, "Transversely isotropic"), (md.ORTHOTROPIC, "Orthotropic"))
FIT_NAMES = (("plane_strain", "Plane strain match"), ("outer", "Outer cone (compression)"),
             ("inner", "Inner cone (extension)"))


def swatch(colour: str) -> QIcon:
    pix = QPixmap(14, 14)
    pix.fill(QColor(colour))
    return QIcon(pix)


def incomplete(mat: md.Material) -> bool:
    return not mat.complete


def entry(mat: md.Material) -> str:
    """The material's line in a list: its name, and what it lacks."""
    name = mat.name or mat.id
    if not incomplete(mat):
        return name
    if mat.law == md.ANISOTROPIC:
        return name + "  " + tr("(constants to be given)")
    if mat.law in (md.DUNCAN_CHANG, md.CAM_CLAY, md.STRAIN_HARDENING, md.HARDENING_SOIL):
        return name + "  " + tr("(parameters to be given)")
    return name + "  " + tr("(E and ν to be given)")


def water_text(mat: md.Material) -> str:
    """The water of a material: where its pore pressure comes from and, when it is the
    flow, its permeability function and its chi, or what it lacks."""
    from .flow import FUNCTIONS
    from .hydraulic import CHIS, METHODS
    lines = [tr("Pore pressure: %s") % tr(dict(METHODS)[mat.pore_pressure])]
    h = mat.hydraulic
    if h is not None:
        lines.append(tr("Hydraulic property: %s") % tr(dict(FUNCTIONS)[h.model]))
    elif mat.pore_pressure == md.PORE_FEM:
        lines.append(tr("Hydraulic property: not given; the flow needs it"))
    if mat.pore_pressure == md.PORE_FEM:
        lines.append(tr("Suction in the effective stress: %s") % tr(dict(CHIS)[mat.chi]))
    return "\n".join(lines)


class MaterialsDialog(Unapplied, QDialog):
    """``do(op, **kwargs)`` calls an operation and gives (its result, the
    refusal's text or None); ``model()`` gives the model as it is now."""

    def __init__(self, model: Callable[[], md.Model], do: Callable, parent=None,
                 material: Optional[str] = None,
                 open_water: Optional[Callable[[str, str], None]] = None):
        """``open_water(which, material)`` opens the dialog of the pore
        pressure (``"hydraulic"``) or of the property of the flow
        (``"hydraulic_property"``) of a material (spec 040, D19)."""
        super().__init__(parent)
        self.setWindowTitle(tr("Define Materials"))
        self._open_water = open_water
        self._model, self._do = model, do
        m = model()
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        self.list = QListWidget()
        left.addWidget(self.list, 1)
        row = QHBoxLayout()
        self.add_button = QPushButton(tr("Add"))
        self.delete_button = QPushButton(tr("Delete"))
        self.duplicate_button = QPushButton(tr("Duplicate"))       # spec 037, D19
        row.addWidget(self.add_button)
        row.addWidget(self.duplicate_button)
        row.addWidget(self.delete_button)
        left.addLayout(row)
        lay.addLayout(left)

        right = QVBoxLayout()
        head = QFormLayout()
        self.name = QLineEdit()
        head.addRow(tr("Name"), self.name)
        self.colour = QPushButton()
        self.colour.clicked.connect(self._pick_colour)
        head.addRow(tr("Colour"), self.colour)
        self.loading = QComboBox()
        for key, text in LOADINGS:
            self.loading.addItem(tr(text), key)
        head.addRow(tr("Initial element loading"), self.loading)
        self.unit_weight = Number(m, 0.0, Q.UNIT_WEIGHT, lo=0.0)
        head.addRow(tr("Unit weight"), self.unit_weight.box)
        right.addLayout(head)
        elastic = QGroupBox(tr("Elastic properties (isotropic)"))
        ef = QFormLayout(elastic)
        self.E = Number(m, None, Q.PRESSURE, lo=0.0, none_text=tr("(to be given)"))
        self.nu = Number(m, None, Q.DIMENSIONLESS, decimals=4, lo=-1.0, hi=0.4999,
                         none_text=tr("(to be given)"))
        ef.addRow(tr("Young's modulus E"), self.E.box)
        ef.addRow(tr("Poisson's ratio ν"), self.nu.box)
        right.addWidget(elastic)
        # the water of the material that is not its pore pressure (spec 010, D5 and D6)
        water = QGroupBox(tr("Weight below the water table and field stress"))
        wf = QFormLayout(water)
        self.sat_unit_weight = Number(m, None, Q.UNIT_WEIGHT, lo=0.0, none_text=tr("(not given)"))
        wf.addRow(tr("Saturated unit weight"), self.sat_unit_weight.box)
        self.use_sat = QCheckBox(tr("Use it below the water table"))
        wf.addRow(self.use_sat)
        self.k = Number(m, None, Q.DIMENSIONLESS, decimals=4, lo=0.0, hi=100.0,
                        none_text=tr("(not given)"))
        self.kz = Number(m, None, Q.DIMENSIONLESS, decimals=4, lo=0.0, hi=100.0,
                         none_text=tr("(not given)"))
        wf.addRow(tr("K (field with the real surface)"), self.k.box)
        wf.addRow(tr("Kz (field with the real surface)"), self.kz.box)
        right.addWidget(water)
        right.addWidget(self._water_group())
        right.addWidget(self._strength_group(m))
        right.addWidget(self._families_group(m))
        self.error = QLabel("")
        self.error.setWordWrap(True)
        right.addWidget(self.error)
        right.addStretch(1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self.apply_button = buttons.addButton(tr("Apply"), QDialogButtonBox.ButtonRole.ApplyRole)
        self.apply_button.clicked.connect(self.apply_shown)
        buttons.rejected.connect(self._close)
        right.addWidget(buttons)
        holder = QWidget()
        holder.setLayout(right)
        lay.addWidget(holder, 1)

        self.loading.currentIndexChanged.connect(self._show_weight)
        self.add_button.clicked.connect(self.add)
        self.delete_button.clicked.connect(self.delete)
        self.duplicate_button.clicked.connect(self.duplicate)
        self._shown_id: Optional[str] = None
        self._colour = "#d4a373"
        self.fill(material)
        self.list.currentRowChanged.connect(self.turn_to)
        fit(self, QSize(560, 360), right)

    # --------------------------------------------------------- the water (spec 040, D19)
    def _water_group(self) -> QGroupBox:
        """What the pore pressure of the material is, and the way to each of
        its two dialogs, opened on it."""
        box = QGroupBox(tr("Water"))
        lay = QVBoxLayout(box)
        self.water_said = QLabel("")
        self.water_said.setWordWrap(True)
        lay.addWidget(self.water_said)
        row = QHBoxLayout()
        self.pore_button = QPushButton(tr("Hydraulic Properties..."))
        self.flow_button = QPushButton(tr("Hydraulic Property (Flow)..."))
        self.pore_button.clicked.connect(lambda: self.open_water("hydraulic"))
        self.flow_button.clicked.connect(lambda: self.open_water("hydraulic_property"))
        row.addWidget(self.pore_button)
        row.addWidget(self.flow_button)
        row.addStretch(1)
        lay.addLayout(row)
        return box

    def open_water(self, which: str) -> None:
        """The dialog of ``which`` on the material shown, what was typed here settled
        first; then what it changed, said."""
        if self._shown_id is None or self._open_water is None or not self.settle():
            return
        self._open_water(which, self._shown_id)
        self._show_water()

    def _show_water(self) -> None:
        mat = self.shown()
        on = mat is not None
        self.pore_button.setEnabled(on)
        self.flow_button.setEnabled(on)
        self.water_said.setText(water_text(mat) if on else "")

    # ------------------------------------------------------- the families
    def _families_group(self, m) -> QGroupBox:
        """The planes of weakness of a jointed rock (spec 025, D20): up to
        three families, each an inclination and a joint property."""
        box = QGroupBox(tr("Planes of weakness (jointed rock)"))
        lay = QVBoxLayout(box)
        self.families = QTableWidget(0, 2)
        self.families.setHorizontalHeaderLabels(
            [tr("Inclination from x") + " (" + units.label(m, Q.ANGLE) + ")",
             tr("Joint property")])
        self.families.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.families.setMinimumHeight(90)
        numbers_in(self.families, 0, needed=(0,))
        lay.addWidget(self.families)
        row = QHBoxLayout()
        self.family_add = QPushButton(tr("Add Family"))
        self.family_remove = QPushButton(tr("Remove Family"))
        self.family_add.clicked.connect(lambda: self._add_family())
        self.family_remove.clicked.connect(self._remove_family)
        row.addWidget(self.family_add)
        row.addWidget(self.family_remove)
        row.addStretch(1)
        lay.addLayout(row)
        self.families_note = QLabel(tr(
            "Up to three families of parallel planes along z, smeared over the material, the "
            "inclination of their trace from x, anticlockwise; each slips or opens with the "
            "strength of its joint property (Mohr-Coulomb or Barton-Bandis; Properties > Joint "
            "Properties): its kn and ks do not act. Only with an elastic, Mohr-Coulomb or "
            "Hoek-Brown law, in plane strain; integrated by the reference in Python."))
        self.families_note.setWordWrap(True)
        lay.addWidget(self.families_note)
        return box

    def _property_box(self, chosen: Optional[str] = None) -> QComboBox:
        """The joint properties with a strength, to choose one."""
        combo = QComboBox()
        for p in self._model().joint_properties:
            if p.criterion != md.JOINT_ELASTIC:
                combo.addItem(f"{p.name or p.id} ({p.id})", p.id)
        if chosen is not None and combo.findData(chosen) < 0:
            combo.addItem(chosen, chosen)                  # one the rules will name
        combo.setCurrentIndex(max(combo.findData(chosen), 0) if chosen is not None else 0)
        return combo

    def _add_family(self, family: Optional[md.JointFamily] = None) -> None:
        """A row after the last (at most three, D3)."""
        k = self.families.rowCount()
        if k >= md.MAX_FAMILIES:
            return
        self.families.insertRow(k)
        value = 0.0 if family is None else family.inclination
        self.families.setItem(k, 0, QTableWidgetItem(
            f"{units.to_user_value(self._model(), value, Q.ANGLE):.15g}"))
        self.families.setCellWidget(k, 1, self._property_box(
            None if family is None else family.property))
        self._show_families()

    def _remove_family(self) -> None:
        rows = sorted({i.row() for i in self.families.selectedIndexes()}, reverse=True) or \
            ([self.families.rowCount() - 1] if self.families.rowCount() else [])
        for k in rows:
            self.families.removeRow(k)
        self._show_families()

    def _set_families(self, families) -> None:
        self.families.setRowCount(0)
        for f in families:
            self._add_family(f)

    def families_value(self):
        """The families shown, in the model's units; a string saying the row
        when a cell is not a number or has no property."""
        m = self._model()
        out = []
        for k in range(self.families.rowCount()):
            item = self.families.item(k, 0)
            text = (item.text() if item is not None else "").strip().replace(",", ".")
            combo = self.families.cellWidget(k, 1)
            prop = combo.currentData() if combo is not None else None
            try:
                value = float(text)
            except ValueError:
                return tr("Family %d: its inclination is a number.") % (k + 1)
            if prop is None:
                return tr("Family %d: it needs a joint property with a strength (Properties > "
                          "Joint Properties).") % (k + 1)
            out.append(md.JointFamily(units.from_user_value(m, value, Q.ANGLE), prop))
        return tuple(out)

    def _show_families(self) -> None:
        """The families only with a law that can be the matrix (D11)."""
        on = self._shown_id is not None and self.law.currentData() in md.JOINTED_LAWS
        for w in (self.families, self.family_remove):
            w.setEnabled(on)
        self.family_add.setEnabled(on and self.families.rowCount() < md.MAX_FAMILIES)
        self.families.setToolTip("" if on else tr(
            "Only an elastic, Mohr-Coulomb or Hoek-Brown material has planes of weakness."))
        self._show_ssr()

    # ------------------------------------------------------------ the law
    def _strength_group(self, m) -> QGroupBox:
        """The law and its pages (spec 008, RF-17)."""
        box = QGroupBox(tr("Strength"))
        lay = QVBoxLayout(box)
        self.law = QComboBox()
        for key, text in LAW_NAMES:
            self.law.addItem(tr(text), key)
        row = QFormLayout()
        row.addRow(tr("Material type"), self.law)
        lay.addLayout(row)
        self.pages = QStackedWidget()
        none, nolimit = tr("(none)"), tr("(no limit)")
        p = lambda q, **kw: Number(m, None, q, **kw)                       # noqa: E731
        self.f: dict[str, dict[str, Number]] = {}
        # elastic
        page = QLabel(tr("No strength: the material stays elastic."))
        page.setWordWrap(True)
        self.pages.addWidget(page)
        # Mohr-Coulomb
        mc = {"cohesion": p(Q.PRESSURE, lo=-1.0, none_text=none),
              "phi": p(Q.ANGLE, decimals=2, lo=-1.0, hi=89.99, none_text=none),
              "psi": Number(m, 0.0, Q.ANGLE, decimals=2, lo=0.0, hi=89.99),
              "tension": p(Q.PRESSURE, lo=-1.0, none_text=nolimit),
              "residual_cohesion": p(Q.PRESSURE, lo=-1.0, none_text=none),
              "residual_phi": p(Q.ANGLE, decimals=2, lo=-1.0, hi=89.99, none_text=none),
              "residual_tension": p(Q.PRESSURE, lo=-1.0, none_text=none)}
        self.pages.addWidget(self._page(mc, (("cohesion", "Cohesion c"), ("phi", "Friction angle φ"),
                                             ("psi", "Dilation angle ψ"),
                                             ("tension", "Tensile strength σt"),
                                             ("residual_cohesion", "Residual cohesion"),
                                             ("residual_phi", "Residual friction angle"),
                                             ("residual_tension", "Residual tensile strength"))))
        self.f[md.MOHR_COULOMB] = mc
        # Drucker-Prager
        dp = {"cohesion": p(Q.PRESSURE, lo=-1.0, none_text=none),
              "phi": p(Q.ANGLE, decimals=2, lo=-1.0, hi=89.99, none_text=none),
              "psi": Number(m, 0.0, Q.ANGLE, decimals=2, lo=0.0, hi=89.99)}
        self.fit = QComboBox()
        for key, text in FIT_NAMES:
            self.fit.addItem(tr(text), key)
        dp_page = self._page(dp, (("cohesion", "Cohesion c"), ("phi", "Friction angle φ"),
                                  ("psi", "Dilation angle ψ")))
        dp_page.layout().addRow(tr("Match to Mohr-Coulomb"), self.fit)
        self.pages.addWidget(dp_page)
        self.f[md.DRUCKER_PRAGER] = dp
        # generalized Hoek-Brown
        hb = {"sigma_ci": p(Q.PRESSURE, lo=-1.0, none_text=none),
              "mb": p(Q.DIMENSIONLESS, decimals=4, lo=-1.0, none_text=none),
              "s": p(Q.DIMENSIONLESS, decimals=6, lo=-1.0, hi=1.0, none_text=none),
              "a": p(Q.DIMENSIONLESS, decimals=4, lo=-1.0, hi=0.9999, none_text=none),
              "gsi": p(Q.DIMENSIONLESS, decimals=1, lo=-1.0, hi=100.0, none_text=none),
              "mi": p(Q.DIMENSIONLESS, decimals=2, lo=-1.0, none_text=none),
              "disturbance": p(Q.DIMENSIONLESS, decimals=2, lo=-1.0, hi=1.0, none_text=none),
              "mg": Number(m, 0.0, Q.DIMENSIONLESS, decimals=4, lo=0.0),
              "residual_mb": p(Q.DIMENSIONLESS, decimals=4, lo=-1.0, none_text=none),
              "residual_s": p(Q.DIMENSIONLESS, decimals=6, lo=-1.0, hi=1.0, none_text=none),
              "residual_a": p(Q.DIMENSIONLESS, decimals=4, lo=-1.0, hi=0.9999, none_text=none),
              "residual_gsi": p(Q.DIMENSIONLESS, decimals=1, lo=-1.0, hi=100.0, none_text=none),
              "tension": p(Q.PRESSURE, lo=-1.0, none_text=tr("(the criterion's own)"))}
        hb_page = self._page(hb, (("sigma_ci", "Intact uniaxial compressive strength σci"),
                                  ("mb", "mb"), ("s", "s"), ("a", "a"),
                                  ("gsi", "GSI (instead of mb, s, a)"), ("mi", "mi"),
                                  ("disturbance", "Disturbance factor D"),
                                  ("mg", "Dilation parameter mg"),
                                  ("residual_mb", "Residual mb"), ("residual_s", "Residual s"),
                                  ("residual_a", "Residual a"), ("residual_gsi", "Residual GSI"),
                                  ("tension", "Tensile strength σt")))
        self.from_gsi = QLabel("")
        self.from_gsi.setWordWrap(True)
        hb_page.layout().addRow(self.from_gsi)
        for name in ("sigma_ci", "mb", "s", "gsi", "mi", "disturbance", "residual_gsi"):
            hb[name].box.valueChanged.connect(self._show_gsi)
        self.pages.addWidget(hb_page)
        self.f[md.HOEK_BROWN] = hb
        # the power curve (spec 020, D8-D11)
        pc = {"pc_a": p(Q.DIMENSIONLESS, decimals=5, lo=-1.0, none_text=none),
              "pc_b": p(Q.DIMENSIONLESS, decimals=4, lo=-1.0, hi=1.0, none_text=none),
              "pc_d": p(Q.PRESSURE, lo=-1.0, none_text=none),
              "pc_dilation": Number(m, 0.0, Q.DIMENSIONLESS, decimals=3, lo=0.0, hi=1.0)}
        pc_page = self._page(pc, (("pc_a", "a (stress to the power 1 − b)"), ("pc_b", "b"),
                                  ("pc_d", "d"), ("pc_dilation", "Dilatancy ratio r = ψ/φ")))
        pc_note = QLabel(tr("τ = a (σn + d)^b, compression positive, 1/2 < b ≤ 1: Mohr's "
                            "envelope, with the flow of the Mohr-Coulomb of its tangent "
                            "(ψ = r φ). It is integrated by the reference in Python, also with "
                            "the Rust engine: slower."))
        pc_note.setWordWrap(True)
        pc_page.layout().addRow(pc_note)
        self.pages.addWidget(pc_page)
        self.f[md.POWER_CURVE] = pc
        self.pages.addWidget(self._anisotropic_page(m))
        self.pages.addWidget(self._duncan_chang_page(m))
        self.pages.addWidget(self._cam_clay_page(m))
        self.pages.addWidget(self._strain_hardening_page(m))
        self.pages.addWidget(self._hardening_soil_page(m))
        lay.addWidget(self.pages)
        # the variations with depth (spec 020, D13)
        self.variations_button = QPushButton(tr("Variation with Depth..."))
        self.variations_button.clicked.connect(self._variations)
        lay.addWidget(self.variations_button)
        self.ssr = QCheckBox(tr("Apply the strength reduction (SSR)"))
        lay.addWidget(self.ssr)
        self.ssr_note = QLabel("")
        self.ssr_note.setWordWrap(True)
        lay.addWidget(self.ssr_note)
        self.law.currentIndexChanged.connect(self.pages.setCurrentIndex)
        self.law.currentIndexChanged.connect(self._show_ssr)
        self.law.currentIndexChanged.connect(self._show_stiffness)
        self.law.currentIndexChanged.connect(lambda _k: self._show_families()
                                             if hasattr(self, "families") else None)
        return box

    def _anisotropic_page(self, m) -> QWidget:
        """The anisotropic elasticity (spec 022): its kind, its constants and
        its angle, with the meaning of each ν."""
        none = tr("(to be given)")
        p = lambda q, **kw: Number(m, None, q, none_text=none, **kw)      # noqa: E731
        an = {"e1": p(Q.PRESSURE, lo=-1.0), "e2": p(Q.PRESSURE, lo=-1.0),
              "e3": p(Q.PRESSURE, lo=-1.0),
              "nu12": p(Q.DIMENSIONLESS, decimals=4, lo=-1.0, hi=10.0),
              "nu13": p(Q.DIMENSIONLESS, decimals=4, lo=-1.0, hi=10.0),
              "nu23": p(Q.DIMENSIONLESS, decimals=4, lo=-1.0, hi=10.0),
              "g12": p(Q.PRESSURE, lo=-1.0),
              "aniso_angle": Number(m, 0.0, Q.ANGLE, decimals=2, lo=-360.0, hi=360.0)}
        page = QWidget()
        form = QFormLayout(page)
        self.aniso_kind = QComboBox()
        for key, text in ANISO_NAMES:
            self.aniso_kind.addItem(tr(text), key)
        form.addRow(tr("Kind"), self.aniso_kind)
        for name, text in (("e1", "E1 (along axis 1)"), ("e2", "E2 (along axis 2)"),
                           ("e3", "E3 (out of the plane)"), ("nu12", "ν12"), ("nu13", "ν13"),
                           ("nu23", "ν23"), ("g12", "Shear modulus G12"),
                           ("aniso_angle", "Angle of axis 1 from x (anticlockwise)")):
            form.addRow(tr(text), an[name].box)
        note = QLabel(tr("νij = −εj/εi under a stress along i (Jaeger, Cook and Zimmerman "
                         "2007, §5.10): ν12 is the contraction along 2 over the extension along "
                         "1, loading along 1, and ν21 = ν12 E2/E1. Axes 1 and 2 are in the "
                         "plane, axis 3 out of it (z; θ in axisymmetry). Transversely isotropic: "
                         "the plane 1–3 is the plane of isotropy, so E3 = E1 and ν23 = ν12 "
                         "E2/E1. Elastic only. It is integrated by the reference in Python, also "
                         "with the Rust engine: slower."))
        note.setWordWrap(True)
        form.addRow(note)
        self.aniso_form = form
        self.aniso_kind.currentIndexChanged.connect(self._show_kind)
        self.f[md.ANISOTROPIC] = an
        return page

    def _duncan_chang_page(self, m) -> QWidget:
        """Duncan-Chang (spec 022, part F): its strength, its moduli, pa, the
        modulus past failure and the form of Poisson's ratio."""
        none = tr("(to be given)")
        p = lambda q, **kw: Number(m, None, q, none_text=none, **kw)      # noqa: E731
        dc = {"cohesion": p(Q.PRESSURE, lo=-1.0),
              "phi": p(Q.ANGLE, decimals=2, lo=-1.0, hi=89.99),
              "dc_k": p(Q.DIMENSIONLESS, decimals=2, lo=-1.0),
              "dc_kur": p(Q.DIMENSIONLESS, decimals=2, lo=-1.0),
              "dc_n": p(Q.DIMENSIONLESS, decimals=3, lo=-1.0, hi=5.0),
              "dc_rf": p(Q.DIMENSIONLESS, decimals=3, lo=-1.0, hi=1.0),
              "dc_ef": p(Q.PRESSURE, lo=-1.0),
              "dc_pa": Number(m, md.DC_PA, Q.PRESSURE, lo=0.0),
              "dc_kb": p(Q.DIMENSIONLESS, decimals=2, lo=-1.0),
              "dc_m": p(Q.DIMENSIONLESS, decimals=3, lo=-5.0, hi=5.0),
              "dc_dphi": Number(m, 0.0, Q.ANGLE, decimals=2, lo=0.0, hi=45.0)}
        page = QWidget()
        form = QFormLayout(page)
        for name, text in (("cohesion", "Cohesion c"), ("phi", "Friction angle φ"),
                           ("dc_dphi", "Drop of φ for ten times the confinement Δφ"),
                           ("dc_k", "Modulus number K"),
                           ("dc_kur", "Unloading-reloading modulus number Kur"),
                           ("dc_n", "Modulus exponent n"), ("dc_rf", "Failure ratio Rf"),
                           ("dc_ef", "Modulus past failure E_f"),
                           ("dc_pa", "Reference pressure pa (1 atm)")):
            form.addRow(tr(text), dc[name].box)
        self.dc_poisson = QComboBox()
        for key, text in DC_FORM_NAMES:
            self.dc_poisson.addItem(tr(text), key)
        form.addRow(tr("Poisson's ratio"), self.dc_poisson)
        form.addRow(tr("Bulk modulus number Kb"), dc["dc_kb"].box)
        form.addRow(tr("Bulk modulus exponent m"), dc["dc_m"].box)
        note = QLabel(tr("Duncan and Chang (1970): Et = (1 − Rf S)² K pa (σ3/pa)^n in primary "
                         "loading, with S = (σ1 − σ3)/(σ1 − σ3)f and the strength of "
                         "Mohr-Coulomb; Eur = Kur pa (σ3/pa)^n below the largest deviator so "
                         "far. Past the strength, and with σ3 ≤ 0, the modulus is E_f, with no "
                         "plasticity. ν constant is the ν above; the bulk modulus is B = Kb pa "
                         "(σ3/pa)^m within E/3 and 17 E (Duncan et al. 1980). The result "
                         "depends on the number of steps of each stage. It is integrated by the "
                         "reference in Python, also with the Rust engine: slower."))
        note.setWordWrap(True)
        form.addRow(note)
        angle = QLabel(tr("With a drop Δφ, φ is the one at σ3 = pa and falls with the confining "
                          "pressure, φ = φ0 − Δφ log10(σ3/pa) (Duncan et al. 1980): only with c = "
                          "0, and for the pressures of the tests it was measured at."))
        angle.setWordWrap(True)
        form.addRow(angle)
        self.dc_form = form
        self.dc_poisson.currentIndexChanged.connect(self._show_dc_form)
        self.f[md.DUNCAN_CHANG] = dc
        return page

    def _cam_clay_page(self, m) -> QWidget:
        """Modified Cam-Clay (spec 023): M, lambda, kappa, N and its pressure,
        the form of the shear and the initial surface."""
        none = tr("(to be given)")
        p = lambda q, **kw: Number(m, None, q, none_text=none, **kw)      # noqa: E731
        cc = {"cc_m": p(Q.DIMENSIONLESS, decimals=4, lo=-1.0),
              "cc_lambda": p(Q.DIMENSIONLESS, decimals=5, lo=-1.0),
              "cc_kappa": p(Q.DIMENSIONLESS, decimals=5, lo=-1.0),
              "cc_n": p(Q.DIMENSIONLESS, decimals=4, lo=-1.0),
              "cc_pref": Number(m, md.CC_PREF, Q.PRESSURE, lo=0.0),
              "cc_g": p(Q.PRESSURE, lo=-1.0),
              "cc_g_ratio": p(Q.DIMENSIONLESS, decimals=3, lo=-1.0),
              "cc_ocr": p(Q.DIMENSIONLESS, decimals=3, lo=-1.0),
              "cc_pc": p(Q.PRESSURE, lo=-1.0)}
        page = QWidget()
        form = QFormLayout(page)
        for name, text in (("cc_m", "Slope of the critical state line M"),
                           ("cc_lambda", "Slope of the virgin line λ"),
                           ("cc_kappa", "Slope of the swelling line κ"),
                           ("cc_n", "Specific volume of the virgin line N"),
                           ("cc_pref", "Pressure of N, p_ref")):
            form.addRow(tr(text), cc[name].box)
        self.cc_shear = QComboBox()
        for key, text in CC_SHEAR_NAMES:
            self.cc_shear.addItem(tr(text), key)
        form.addRow(tr("Shear"), self.cc_shear)
        form.addRow(tr("Shear modulus G"), cc["cc_g"].box)
        form.addRow(tr("Ratio G/pc"), cc["cc_g_ratio"].box)
        self.cc_initial = QComboBox()
        for key, text in CC_INITIAL_NAMES:
            self.cc_initial.addItem(tr(text), key)
        form.addRow(tr("Initial surface"), self.cc_initial)
        form.addRow(tr("OCR = pc/p′ at each point"), cc["cc_ocr"].box)
        form.addRow(tr("Preconsolidation pressure pc"), cc["cc_pc"].box)
        note = QLabel(tr("Potts and Zdravković (1999): the yield surface q²/M² + p′(p′ − pc) = 0, "
                         "associated; the virgin line v + λ ln p′ = N, with N the specific "
                         "volume at p′ = p_ref (1 kPa by default); the swelling lines of slope "
                         "κ and the bulk modulus K = v p′/κ. The initial surface is set at each "
                         "point from its stress when it starts; where the stress lies outside it, "
                         "it is enlarged to the stress and the result says so. On the dry side "
                         "it softens, and the result depends on the mesh. It is integrated by "
                         "the reference in Python, also with the Rust engine: slower."))
        note.setWordWrap(True)
        form.addRow(note)
        self.cc_form = form
        self.cc_shear.currentIndexChanged.connect(self._show_cc_form)
        self.cc_initial.currentIndexChanged.connect(self._show_cc_form)
        self.f[md.CAM_CLAY] = cc
        return page

    def _strain_hardening_page(self, m) -> QWidget:
        """The hardening-softening law (spec 024): the hardening law (the
        source's or a table), the limit ψ and the dilatancy."""
        none = tr("(to be given)")
        p = lambda q, **kw: Number(m, None, q, none_text=none, **kw)      # noqa: E731
        sh = {"sh_phi": p(Q.ANGLE, decimals=2, lo=-1.0, hi=89.99),
              "sh_psi": p(Q.ANGLE, decimals=2, lo=-1.0, hi=89.99),
              "sh_c": p(Q.PRESSURE, lo=-1.0),
              "sh_ef": p(Q.DIMENSIONLESS, decimals=6, lo=-1.0),
              "sh_ec": Number(m, None, Q.DIMENSIONLESS, decimals=6, lo=-1.0,
                              none_text=tr("(no softening)"))}
        page = QWidget()
        form = QFormLayout(page)
        self.sh_hardening = QComboBox()
        for key, text in SH_HARDENING_NAMES:
            self.sh_hardening.addItem(tr(text), key)
        form.addRow(tr("Hardening"), self.sh_hardening)
        for name, text in (("sh_phi", "Limit friction angle φ"),
                           ("sh_c", "Cohesion of the intact material c"),
                           ("sh_ef", "Plastic strain of the full friction εᶠ"),
                           ("sh_ec", "Plastic strain of the cohesion softening εᶜ")):
            form.addRow(tr(text), sh[name].box)
        self.sh_table = QTableWidget(0, 3)
        self.sh_table.setHorizontalHeaderLabels(
            [tr("Plastic strain κ"), tr("Friction angle φ") + " (" + units.label(m, Q.ANGLE) + ")",
             tr("Cohesion c") + " (" + units.label(m, Q.PRESSURE) + ")"])
        self.sh_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.sh_table.setMinimumHeight(140)
        numbers_in(self.sh_table, 0, 1, 2, needed=(0, 1, 2))
        form.addRow(self.sh_table)
        buttons = QHBoxLayout()
        self.sh_add_row = QPushButton(tr("Add Row"))
        self.sh_remove_row = QPushButton(tr("Remove Row"))
        self.sh_add_row.clicked.connect(self._add_sh_row)
        self.sh_remove_row.clicked.connect(self._remove_sh_row)
        buttons.addWidget(self.sh_add_row)
        buttons.addWidget(self.sh_remove_row)
        buttons.addStretch(1)
        self.sh_buttons = QWidget()
        self.sh_buttons.setLayout(buttons)
        form.addRow(self.sh_buttons)
        form.addRow(tr("Limit dilation angle ψ"), sh["sh_psi"].box)
        self.sh_dilatancy = QComboBox()
        for key, text in SH_DILATANCY_NAMES:
            self.sh_dilatancy.addItem(tr(text), key)
        form.addRow(tr("Dilatancy"), self.sh_dilatancy)
        note = QLabel(tr("Vermeer and de Borst (1984): Mohr-Coulomb with the friction and the "
                         "cohesion mobilised with κ, the effective plastic strain; the source's "
                         "law hardens sin φ* hyperbolically up to εᶠ and softens c* = c "
                         "exp(−(κ/εᶜ)²), c the cohesion of the intact material; a table gives "
                         "φ and Mohr-Coulomb's c, linear in κ from κ = 0 and its last row "
                         "beyond. The dilatancy is Rowe's, with φcv from the limit φ and ψ: it "
                         "contracts while φ* < φcv. Where it softens, the result depends on the "
                         "mesh. It is integrated by the reference in Python, also with the Rust "
                         "engine: slower."))
        note.setWordWrap(True)
        form.addRow(note)
        self.sh_form = form
        self.sh_hardening.currentIndexChanged.connect(self._show_sh_form)
        self.f[md.STRAIN_HARDENING] = sh
        return page

    def _hardening_soil_page(self, m) -> QWidget:
        """Hardening Soil (spec 026, D20): the stiffnesses, the strength of its
        failure, the internal parameters calibrated or given, and the values
        with a default (said with the result, rule 12)."""
        none = tr("(to be given)")
        p = lambda q, **kw: Number(m, None, q, none_text=none, **kw)      # noqa: E731
        hs = {"hs_e50": p(Q.PRESSURE, lo=-1.0), "hs_eoed": p(Q.PRESSURE, lo=-1.0),
              "hs_eur": p(Q.PRESSURE, lo=-1.0), "hs_m": p(Q.DIMENSIONLESS, decimals=3, lo=-1.0),
              "cohesion": p(Q.PRESSURE, lo=-1.0),
              "phi": p(Q.ANGLE, decimals=2, lo=-1.0, hi=89.99),
              "psi": Number(m, 0.0, Q.ANGLE, decimals=2, lo=-1.0, hi=89.99),
              "hs_pref": Number(m, md.HS_PREF, Q.PRESSURE, lo=0.0),
              "hs_rf": Number(m, md.HS_RF, Q.DIMENSIONLESS, decimals=3, lo=0.0, hi=1.0),
              "hs_k0": Number(m, None, Q.DIMENSIONLESS, decimals=4, lo=-1.0,
                              none_text=tr("(1 − sin φ)")),
              "hs_tension": Number(m, 0.0, Q.PRESSURE, lo=0.0),
              "hs_ocr": Number(m, 1.0, Q.DIMENSIONLESS, decimals=3, lo=0.0),
              "hs_smin": Number(m, None, Q.PRESSURE, lo=-1.0, none_text=tr("(p_ref/100)")),
              "hs_ei": p(Q.PRESSURE, lo=-1.0),
              "hs_alpha": p(Q.DIMENSIONLESS, decimals=4, lo=-1.0),
              "hs_kskc": p(Q.DIMENSIONLESS, decimals=4, lo=-1.0)}
        page = QWidget()
        form = QFormLayout(page)
        for name, text in (("hs_e50", "Triaxial secant stiffness E50 at p_ref"),
                           ("hs_eoed", "Oedometer tangent stiffness Eoed at p_ref"),
                           ("hs_eur", "Unloading-reloading stiffness Eur at p_ref"),
                           ("hs_m", "Power of the stress dependency m"),
                           ("hs_pref", "Reference pressure p_ref"),
                           ("cohesion", "Cohesion c"), ("phi", "Friction angle φ"),
                           ("psi", "Dilation angle ψ"), ("hs_rf", "Failure ratio Rf"),
                           ("hs_k0", "K0 of normal consolidation K0nc"),
                           ("hs_tension", "Tensile strength σt"),
                           ("hs_ocr", "Overconsolidation ratio OCR"),
                           ("hs_smin", "Least σ3 + c cot φ of the stiffness")):
            form.addRow(tr(text), hs[name].box)
        self.hs_internal = QComboBox()
        for key, text in HS_INTERNAL_NAMES:
            self.hs_internal.addItem(tr(text), key)
        form.addRow(tr("Internal parameters"), self.hs_internal)
        for name, text in (("hs_ei", "Initial stiffness Ei at p_ref"),
                           ("hs_alpha", "Steepness of the cap α"),
                           ("hs_kskc", "Bulk stiffness ratio Ks/Kc")):
            form.addRow(tr(text), hs[name].box)
        self.hs_calibrate = QPushButton(tr("Calibrate Now"))
        self.hs_calibrate.clicked.connect(self._calibrate_hs)
        self.hs_calibrated = QLabel("")
        self.hs_calibrated.setWordWrap(True)
        form.addRow(self.hs_calibrate, self.hs_calibrated)
        note = QLabel(tr("Schanz (1998) and Benz (2007); its case of validation, 068: a cone of "
                         "hyperbolic yield loci (the drained triaxial of Kondner, E50 its secant "
                         "at qf/2), the Mohr-Coulomb failure of c and φ with Rowe's dilatancy "
                         "(not below 0), an elliptic cap hardened by the plastic volumetric "
                         "strain, the tension cut-off, and Ei, Eur ∝ ((σ3 + c cot φ)/(p_ref + "
                         "c cot φ))^m. The internal parameters Ei, α and Ks/Kc are calibrated so "
                         "that the law gives E50 in a drained triaxial at σ3 = p_ref and Eoed "
                         "and K0nc in the oedometer at σ1 = p_ref (a calculation of some "
                         "seconds, once per material), or given. At each point the cone and "
                         "the cap start through its initial stress, the cap times the OCR. It "
                         "is integrated by the reference in Python, also with the Rust engine: "
                         "slower."))
        note.setWordWrap(True)
        form.addRow(note)
        self.hs_form = form
        self.hs_internal.currentIndexChanged.connect(self._show_hs_form)
        self.f[md.HARDENING_SOIL] = hs
        return page

    def _hs_hidden(self) -> tuple:
        """The fields of Hardening Soil its way of the internal parameters
        leaves out (rule 7)."""
        return (("hs_e50", "hs_eoed", "hs_k0") if self.hs_internal.currentData() == md.HS_GIVEN
                else ("hs_ei", "hs_alpha", "hs_kskc"))

    def _show_hs_form(self) -> None:
        """E50, Eoed and K0nc to calibrate; Ei, α and Ks/Kc given."""
        hidden = self._hs_hidden()
        calibrated = self.hs_internal.currentData() == md.HS_CALIBRATED
        why = (tr("Only with the internal parameters given.") if calibrated else
               tr("Only with the internal parameters calibrated from E50, Eoed and K0nc."))
        for name in ("hs_e50", "hs_eoed", "hs_k0", "hs_ei", "hs_alpha", "hs_kskc"):
            row_on(self.hs_form, self.f[md.HARDENING_SOIL][name].box, name not in hidden, why)
        row_on(self.hs_form, self.hs_calibrate, calibrated, why)
        self.hs_calibrated.setText("")

    def _calibrate_hs(self) -> Optional[str]:
        """Settle what was changed (D14) and calibrate the material shown: its
        internal parameters said (spec 026, D7, RF-4), not written; the
        refusal's text, or None."""
        if self._shown_id is None or not self.settle():
            return self.error.text() or None
        mat = self.shown()
        if mat is None or not mat.complete or [p for p in md.problems(self._model())
                                               if p.rule == "material" and mat.id in p.where]:
            said = tr("Give every parameter of the material first.")
            self.hs_calibrated.setText(said)
            return said
        from ...engine.hardening_soil_calibration import CalibrationError
        try:
            law = md.hardening_soil_law(mat)
        except (CalibrationError, ValueError, ArithmeticError) as err:
            said = tr("The internal parameters cannot be calibrated: %s") % err
            self.hs_calibrated.setText(said)
            return said
        m = self._model()
        self.hs_calibrated.setText(tr("Ei = %s %s, α = %.4g, Ks/Kc = %.4g") % (
            units.number(units.to_user_value(m, law.e_i_ref, Q.PRESSURE), ".6g"),
            units.label(m, Q.PRESSURE), law.alpha, law.ks_kc))
        return None

    def _add_sh_row(self) -> None:
        """A row after the last: kappa 0 for the first, empty after it."""
        k = self.sh_table.rowCount()
        self.sh_table.insertRow(k)
        for j in range(3):
            self.sh_table.setItem(k, j, QTableWidgetItem("0" if k == 0 else ""))

    def _remove_sh_row(self) -> None:
        rows = sorted({i.row() for i in self.sh_table.selectedIndexes()}, reverse=True) or \
            ([self.sh_table.rowCount() - 1] if self.sh_table.rowCount() else [])
        for k in rows:
            self.sh_table.removeRow(k)

    def _set_sh_table(self, table) -> None:
        """Show a table (kappa, phi, c in the model's units), or none."""
        m = self._model()
        self.sh_table.setRowCount(0)
        for k, (kappa, phi, c) in enumerate(table or ()):
            self.sh_table.insertRow(k)
            for j, v in enumerate((kappa, units.to_user_value(m, phi, Q.ANGLE),
                                   units.to_user_value(m, c, Q.PRESSURE))):
                self.sh_table.setItem(k, j, QTableWidgetItem(f"{v:.15g}"))

    def sh_table_value(self):
        """The table shown, in the model's units; None when empty; a string
        saying the row when a cell is not a number."""
        m = self._model()
        rows = []
        for k in range(self.sh_table.rowCount()):
            values = []
            for j in range(3):
                item = self.sh_table.item(k, j)
                text = (item.text() if item is not None else "").strip().replace(",", ".")
                try:
                    values.append(float(text))
                except ValueError:
                    return tr("Row %d of the table: every cell is a number.") % (k + 1)
            rows.append((values[0], units.from_user_value(m, values[1], Q.ANGLE),
                         units.from_user_value(m, values[2], Q.PRESSURE)))
        return tuple(rows) or None

    def _sh_hidden(self) -> tuple:
        """The fields of the hardening-softening law its form leaves out
        (rule 7)."""
        return (("sh_phi", "sh_c", "sh_ef", "sh_ec")
                if self.sh_hardening.currentData() == md.SH_TABLE else ())

    def _show_sh_form(self) -> None:
        """φ, c, εᶠ and εᶜ with the source's law; the table with a table."""
        table = self.sh_hardening.currentData() == md.SH_TABLE
        for name in ("sh_phi", "sh_c", "sh_ef", "sh_ec"):
            row_on(self.sh_form, self.f[md.STRAIN_HARDENING][name].box, not table,
                   tr("Only with the source's law: the table gives it."))
        for w in (self.sh_table, self.sh_buttons):
            row_on(self.sh_form, w, table, tr("Only with a table of κ, φ, c."))

    def _cc_hidden(self) -> tuple:
        """The fields of Cam-Clay its forms leave out (rule 7)."""
        form = self.cc_shear.currentData()
        out = tuple(value for key, value in md.CC_SHEAR_VALUE.items()
                    if key != form and value != "nu")
        return out + (("cc_ocr",) if self.cc_initial.currentData() == md.CC_PC else ("cc_pc",))

    def _show_cc_form(self) -> None:
        """G only with G constant (ν, above, with ν constant); the OCR or pc
        of the initial surface chosen."""
        hidden = self._cc_hidden()
        for name, why in (("cc_g", tr("Only with the shear modulus G constant.")),
                          ("cc_g_ratio", tr("Only with G proportional to pc.")),
                          ("cc_ocr", tr("Only with the overconsolidation ratio OCR.")),
                          ("cc_pc", tr("Only with the preconsolidation pressure pc."))):
            row_on(self.cc_form, self.f[md.CAM_CLAY][name].box, name not in hidden, why)
        self._show_stiffness()

    def _show_dc_form(self) -> None:
        """Kb and m only with the bulk modulus; ν (above) only with ν
        constant (rule 7)."""
        bulk = self.dc_poisson.currentData() == md.DC_BULK
        for name in ("dc_kb", "dc_m"):
            row_on(self.dc_form, self.f[md.DUNCAN_CHANG][name].box, bulk,
                   tr("Only with the bulk modulus B."))
        self._show_stiffness()

    def _show_kind(self) -> None:
        """E3 and ν23 only in the orthotropic material (D4: in the
        transversely isotropic one they follow from the others)."""
        ortho = self.aniso_kind.currentData() == md.ORTHOTROPIC
        for name in ("e3", "nu23"):
            row_on(self.aniso_form, self.f[md.ANISOTROPIC][name].box, ortho,
                   tr("In a transversely isotropic material it follows from the others."))

    def _show_stiffness(self) -> None:
        """E and ν, not with the anisotropic law, whose stiffness is its
        constants (rule 7); the variations with depth neither (D8). With
        Duncan-Chang, no E (its modulus is K pa (σ3/pa)^n), ν only constant,
        and no variations (D29)."""
        law = self.law.currentData()
        aniso = law == md.ANISOTROPIC
        dc = law == md.DUNCAN_CHANG
        cam = law == md.CAM_CLAY
        hsoil = law == md.HARDENING_SOIL
        bulk = dc and self.dc_poisson.currentData() == md.DC_BULK
        no_nu = cam and self.cc_shear.currentData() != md.CC_NU
        shown = self._shown_id is not None
        why = (tr("The anisotropic law has its own constants: below.") if aniso else
               tr("Duncan-Chang has its own modulus: below.") if dc else
               tr("Cam-Clay has its own stiffness: below.") if cam else
               tr("The hardening-softening law does not vary with depth (spec 024, D14).")
               if law == md.STRAIN_HARDENING else
               tr("Hardening Soil has its own stiffness, Eur at p_ref: below; it does not vary "
                  "with depth (spec 026, D15).") if hsoil else "")
        sh = law == md.STRAIN_HARDENING
        for box, on in ((self.E.box, not (aniso or dc or cam or hsoil)),
                        (self.nu.box, not (aniso or bulk or no_nu)),
                        (self.variations_button, not (aniso or dc or cam or sh or hsoil))):
            box.setEnabled(shown and on)
            box.setToolTip("" if on else why)

    def _variations(self) -> None:
        """The variations with depth of the material shown, applied by
        ``material_set`` (what was changed here is settled first, D14)."""
        if self._shown_id is None or not self.settle():
            return
        from .complements import VariationsDialog

        def apply(kwargs):
            _got, refused = self._do("material_set", **kwargs)
            return refused
        VariationsDialog(self._model(), self._shown_id, apply, self).exec()
        self.fill(self._shown_id)

    def _show_ssr(self) -> None:
        """The mark of the SSR: only a plastic law has a strength to reduce
        (spec 009, D11); Hoek-Brown is not reduced (D9)."""
        law = self.law.currentData()
        # a jointed rock with an elastic matrix has its planes to reduce (spec 025, D9)
        jointed = (law in md.JOINTED_LAWS and hasattr(self, "families")
                   and self.families.rowCount() > 0)
        on = self._shown_id is not None and (jointed or law not in md.ELASTIC_LAWS + (
            md.DUNCAN_CHANG, md.CAM_CLAY, md.STRAIN_HARDENING))
        self.ssr.setEnabled(on)
        self.ssr.setToolTip("" if on else tr("An elastic material has no strength to reduce."))
        self.ssr_note.setText(tr("Hoek-Brown is not reduced (Benz et al. 2008 is not read yet): "
                                 "leave it unmarked; the calculation refuses it marked.")
                              if law == md.HOEK_BROWN else
                              tr("Duncan-Chang is not reduced: the calculation refuses the "
                                 "strength reduction with it (spec 022, D29).")
                              if law == md.DUNCAN_CHANG else
                              tr("Cam-Clay is not reduced: the calculation refuses the "
                                 "strength reduction with it (spec 023, D13).")
                              if law == md.CAM_CLAY else
                              tr("The hardening-softening law is not reduced: the calculation "
                                 "refuses the strength reduction with it (spec 024, D13).")
                              if law == md.STRAIN_HARDENING else
                              tr("Hardening Soil is not reduced: leave it unmarked; the "
                                 "calculation refuses the strength reduction of it marked (spec "
                                 "026, D15).")
                              if law == md.HARDENING_SOIL else "")

    def _page(self, fields: dict, rows) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)
        for name, text in rows:
            form.addRow(tr(text), fields[name].box)
        return page

    def _show_gsi(self) -> None:
        """The m_b, s and a the core gives for the GSI shown (Hoek,
        Carranza-Torres and Corkum 2002, Eqs. 3-5); and, for the tensile
        strength, what the criterion allows by itself and what an intact rock
        has (Hoek and Martin 2014, Fig. 10; spec 042, D31): said, not written."""
        hb = self.f[md.HOEK_BROWN]
        gsi, mi, d = hb["gsi"].value(), hb["mi"].value(), hb["disturbance"].value()
        lines = []
        for label, g in ((tr("Peak values"), gsi), (tr("Residual values"), hb["residual_gsi"].value())):
            if g is not None and mi is not None and d is not None:
                r = calculate_hoek_brown(g, mi, d)
                lines.append(tr("%s from GSI: mb = %.4g, s = %.4g, a = %.4g")
                             % (label, r.mb, r.s, r.a))
        m, sci = self._model(), hb["sigma_ci"].value()
        mb, s = hb["mb"].value(), hb["s"].value()
        if gsi is not None and mi is not None and d is not None:
            r = calculate_hoek_brown(gsi, mi, d)
            mb, s = r.mb, r.s

        def stress(v):
            return (f"{units.number(units.to_user_value(m, v, Q.PRESSURE), '.4g')} "
                    f"{units.label(m, Q.PRESSURE)}")
        if sci is not None and sci > 0.0 and mb and s is not None:
            lines.append(tr("With no tensile strength given, the criterion allows σt = s σci/mb "
                            "= %s.") % stress(s * sci / mb))
        if sci is not None and sci > 0.0 and mi is not None and mi > 0.0:
            from ...engine.reference.hoek_brown_tension import intact_tension
            lines.append(tr("The intact rock, by Hoek and Martin (2014): σci/(8.62 + 0.7 mi) = %s.")
                         % stress(intact_tension(sci, mi)))
        self.from_gsi.setText("\n".join(lines))

    # ------------------------------------------------------------ the list
    def fill(self, choose: Optional[str] = None) -> None:
        m = self._model()
        self.list.blockSignals(True)
        self.list.clear()
        for mat in m.materials:
            item = QListWidgetItem(swatch(mat.color), entry(mat))
            item.setData(Qt.ItemDataRole.UserRole, mat.id)
            self.list.addItem(item)
        self.list.blockSignals(False)
        ids = [mat.id for mat in m.materials]
        target = choose if choose in ids else (self._shown_id if self._shown_id in ids else None)
        k = ids.index(target) if target else (0 if ids else -1)
        self.list.blockSignals(True)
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
        return self.apply_shown()

    def shown_row(self) -> int:
        ids = [mat.id for mat in self._model().materials]
        return ids.index(self._shown_id) if self._shown_id in ids else -1

    def discard(self) -> None:
        self._show(self.shown_row())

    def _show(self, k: int) -> None:
        """The material of the row ``k`` of the list (none: -1)."""
        m = self._model()
        mat = m.materials[k] if 0 <= k < len(m.materials) else None
        self._shown_id = None if mat is None else mat.id
        on = mat is not None
        for w in (self.name, self.colour, self.loading, self.E.box, self.nu.box,
                  self.apply_button, self.delete_button, self.law, self.pages,
                  self.variations_button,
                  self.sat_unit_weight.box, self.use_sat, self.k.box, self.kz.box):
            w.setEnabled(on)
        if mat is None:
            self.unit_weight.box.setEnabled(False)
            self._set_families(())
            self._show_families()
            self._show_water()
            self.forget()
            return
        self._show_water()
        self.ssr.setChecked(mat.ssr)
        self.name.setText(mat.name)
        self._set_colour(mat.color)
        self.loading.setCurrentIndex(max(self.loading.findData(mat.initial_loading), 0))
        self.unit_weight.set(mat.unit_weight)
        self.sat_unit_weight.set(mat.sat_unit_weight)
        self.use_sat.setChecked(mat.use_sat_unit_weight)
        self.k.set(mat.k)
        self.kz.set(mat.kz)
        self.E.set(mat.E)
        self.nu.set(mat.nu)
        self.law.setCurrentIndex(max(self.law.findData(mat.law), 0))
        self.pages.setCurrentIndex(self.law.currentIndex())
        for fields in self.f.values():
            for name, box in fields.items():
                box.set(getattr(mat, name))
        self.fit.setCurrentIndex(max(self.fit.findData(mat.fit), 0))
        self.aniso_kind.setCurrentIndex(max(self.aniso_kind.findData(mat.aniso_kind), 0))
        self.dc_poisson.setCurrentIndex(max(self.dc_poisson.findData(mat.dc_poisson), 0))
        self.cc_shear.setCurrentIndex(max(self.cc_shear.findData(mat.cc_shear), 0))
        self.cc_initial.setCurrentIndex(max(self.cc_initial.findData(mat.cc_initial), 0))
        self.sh_hardening.setCurrentIndex(max(self.sh_hardening.findData(mat.sh_hardening), 0))
        self.sh_dilatancy.setCurrentIndex(max(self.sh_dilatancy.findData(mat.sh_dilatancy), 0))
        self._set_sh_table(mat.sh_table)
        self._show_sh_form()
        self.hs_internal.setCurrentIndex(max(self.hs_internal.findData(mat.hs_internal), 0))
        self._show_hs_form()
        self._show_kind()
        self._show_cc_form()
        self._show_dc_form()
        self._show_stiffness()
        self._show_gsi()
        self._show_weight()
        self._set_families(mat.families)
        self._show_families()
        self._show_ssr()
        self.error.setText("")
        self.mark()

    def _show_weight(self) -> None:
        shown = self._shown_id is not None
        acts = self.loading.currentData() in WITH_WEIGHT
        # its mass in a dynamic stage, without its weight (spec 042, D8)
        mass = not acts and dynamic.has_dynamics(self._model())
        self.unit_weight.box.setEnabled(shown and (acts or mass))
        self.unit_weight.box.setToolTip(
            "" if acts else
            tr("With this initial loading the unit weight does not act: it gives the mass of the "
               "dynamic stages only.") if mass else
            tr("The unit weight acts only with an initial loading that has the body force."))

    def _set_colour(self, colour: str) -> None:
        self._colour = colour
        self.colour.setIcon(swatch(colour))
        self.colour.setText(colour)

    def _pick_colour(self) -> None:
        c = QColorDialog.getColor(QColor(self._colour), self, tr("Colour"))
        if c.isValid():
            self._set_colour(c.name())

    # ------------------------------------------------------------ what it does
    def shown(self) -> Optional[md.Material]:
        return None if self._shown_id is None else self._model().material(self._shown_id)

    def changes(self) -> dict:
        """The arguments of ``material_set`` that changed in the one shown."""
        mat = self.shown()
        if mat is None:
            return {}
        now = {"name": self.name.text(), "color": self._colour,
               "initial_loading": self.loading.currentData(),
               "unit_weight": self.unit_weight.value(), "E": self.E.value(),
               "nu": self.nu.value(), "law": self.law.currentData()}
        if now["law"] == md.ANISOTROPIC:
            # E and nu are not its stiffness (the operation takes them away)
            now.pop("E"), now.pop("nu")
        bulk = self.dc_poisson.currentData() == md.DC_BULK
        if now["law"] == md.DUNCAN_CHANG:
            # E is not its modulus (the operation takes it away); nu, not with B
            now.pop("E")
            if bulk:
                now.pop("nu")
        if now["law"] == md.HARDENING_SOIL:
            # E is not its stiffness (the operation takes it away): E_ur^ref is
            now.pop("E")
        if now["law"] == md.CAM_CLAY:
            # E is not its stiffness (the operation takes it away); nu, only constant
            now.pop("E")
            if self.cc_shear.currentData() != md.CC_NU:
                now.pop("nu")
        out = {k: v for k, v in now.items() if v is not None and v != getattr(mat, k)}
        law = self.law.currentData()
        clear = []
        hidden = (("e3", "nu23") if law == md.ANISOTROPIC
                  and self.aniso_kind.currentData() == md.TRANSVERSE else
                  ("dc_kb", "dc_m") if law == md.DUNCAN_CHANG and not bulk else
                  self._cc_hidden() if law == md.CAM_CLAY else
                  self._sh_hidden() if law == md.STRAIN_HARDENING else
                  self._hs_hidden() if law == md.HARDENING_SOIL else ())
        for name, box in self.f.get(law, {}).items():
            v = None if name in hidden else box.value()
            if v is None and getattr(mat, name) is not None \
                    and name not in md.DEFAULTED_PARAMETERS:
                clear.append(name)
            elif v is not None and v != getattr(mat, name):
                out[name] = v
        if law == md.DRUCKER_PRAGER and self.fit.currentData() != mat.fit:
            out["fit"] = self.fit.currentData()
        if law == md.ANISOTROPIC and self.aniso_kind.currentData() != mat.aniso_kind:
            out["aniso_kind"] = self.aniso_kind.currentData()
        if law == md.DUNCAN_CHANG and self.dc_poisson.currentData() != mat.dc_poisson:
            out["dc_poisson"] = self.dc_poisson.currentData()
        if law == md.CAM_CLAY:
            for key, combo in (("cc_shear", self.cc_shear), ("cc_initial", self.cc_initial)):
                if combo.currentData() != getattr(mat, key):
                    out[key] = combo.currentData()
        if law == md.STRAIN_HARDENING:
            for key, combo in (("sh_hardening", self.sh_hardening),
                               ("sh_dilatancy", self.sh_dilatancy)):
                if combo.currentData() != getattr(mat, key):
                    out[key] = combo.currentData()
            table = (self.sh_table_value() if self.sh_hardening.currentData() == md.SH_TABLE
                     else None)
            if isinstance(table, str):
                out["sh_table"] = table          # said by apply_shown, not sent
            elif table is None and mat.sh_table is not None:
                clear.append("sh_table")
            elif table is not None and table != mat.sh_table:
                out["sh_table"] = [list(r) for r in table]
        if law == md.HARDENING_SOIL and self.hs_internal.currentData() != mat.hs_internal:
            out["hs_internal"] = self.hs_internal.currentData()
        families = self.families_value() if law in md.JOINTED_LAWS else ()
        if isinstance(families, str):
            out["families"] = families           # said by apply_shown, not sent
        elif families != mat.families:
            out["families"] = [{"inclination": f.inclination, "property": f.property}
                               for f in families]
        if self.ssr.isChecked() != mat.ssr:
            out["ssr"] = self.ssr.isChecked()
        for name, box in (("sat_unit_weight", self.sat_unit_weight), ("k", self.k),
                          ("kz", self.kz)):
            v = box.value()
            if v is None and getattr(mat, name) is not None:
                clear.append(name)
            elif v is not None and v != getattr(mat, name):
                out[name] = v
        if self.use_sat.isChecked() != mat.use_sat_unit_weight:
            out["use_sat_unit_weight"] = self.use_sat.isChecked()
        if clear:
            out["clear"] = clear
        return out

    def apply_shown(self) -> bool:
        mat = self.shown()
        lost = [shown for shown, name, box in (("E", "E", self.E), ("ν", "nu", self.nu))
                if mat is not None and box.value() is None and getattr(mat, name) is not None
                and self.law.currentData() not in (md.ANISOTROPIC, md.DUNCAN_CHANG, md.CAM_CLAY,
                                                   md.HARDENING_SOIL)]
        if lost:                        # the operation cannot take them away (D16): said
            self.error.setText(tr("%s cannot be taken away once given: write its value.")
                               % ", ".join(lost))
            return False
        changes = self.changes()
        if not changes:
            return True
        if isinstance(changes.get("sh_table"), str):     # a cell that is not a number
            self.error.setText(changes["sh_table"])
            return False
        if isinstance(changes.get("families"), str):     # a family not well given
            self.error.setText(changes["families"])
            return False
        _got, refused = self._do("material_set", material=self._shown_id, **changes)
        if refused:
            self.error.setText(refused)
            return False
        self.fill(self._shown_id)
        return True

    def add(self) -> None:
        if not self.settle():
            return
        got, refused = self._do("material_set", name=tr("Material %d")
                                % (len(self._model().materials) + 1))
        if refused:
            self.error.setText(refused)
            return
        self.fill(got["material"])

    def duplicate(self) -> None:
        """A copy of the material shown, with what is typed settled first (D14)."""
        if self._shown_id is None or not self.settle():
            return
        got, refused = self._do("material_duplicate", material=self._shown_id)
        if refused:
            self.error.setText(refused)
            return
        self.fill(got["material"])

    def delete(self) -> None:
        if self._shown_id is None:
            return
        _got, refused = self._do("material_delete", material=self._shown_id)
        if refused:
            self.error.setText(refused)
            return
        self._shown_id = None
        self.fill()

    def _close(self) -> None:
        if self.settle():
            self.accept()
