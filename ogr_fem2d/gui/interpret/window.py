# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The interpretation's window (spec 006, T31; RF-12, RF-19, RF-20; D11, D15;
the guide, §4 and §6).

The results of the model open in a window of their own, over the same
session, and are read only through the operations (``results_open``,
``results_field``, ``results_query``):

* **the selector is the catalogue** of spec 005 (``results.quantities``),
  with its names in axisymmetry when the model is axisymmetric (RF-6);
* **a tab per stage of the results** (RF-19); the stage shown is the one
  drawn and the one asked;
* **the field** is ``results_field``'s triangles contoured by
  ``drawn.draw`` and painted in one item (``FieldItem``); **its legend**
  says the quantity, the unit shown, the convention, the stage and where
  the values come from (recovered at the nodes, or the finite-element
  field), and paints with the settings' colours, the canvas's (guide §6);
* **its options**: the range (this stage, all stages, or the user's), the
  intervals, the palette and the mode (OGR-GUI's Contour Options), and the
  absolute value. «Fit to results» fits to the whole range of the values
  drawn (``fit_percentile=1``, OGR GUI 0.1.1): a percentile would hide the
  peak of a stress (T19), and the range is the one the drawing takes;
* **the value under the cursor** is the query's (``results_query``, kind
  ``at``), interpolated exactly, not read off the colours (D11);
* **the yielded points** (spec 008, D11; I02 §11 of the interface analysis):
  in View, «Yielded Points» marks the integration points that yielded in
  the last step of the stage, a cross for shear, a circle for tension
  (both where both), in a darker colour those at their residual strength
  and in blue those yielding on the dry side of Cam-Clay (spec 023, D12),
  in orange those softening with a hardening-softening law (spec 024, D9);
  a green diamond where a family of planes of a jointed rock slips or opens
  (spec 025, D19); with Hardening Soil (spec 026, D12, D19), the cross of
  the cone in the usual colour, that of the failure in purple, and a teal
  square on the cap; from ``results_yielded``;
* **the ubiquitous joints** (spec 025, D8, D21): Joints > Ubiquitous
  Joints... defines up to three families of planes and whether the rock
  takes part, kept with the model (a step of undo, no result changed), and
  shows their factor, the quantity «Ubiquitous joints (factor)»;
* **a trial of the strength reduction** (spec 009, T18; RF-11, D14): with
  results that have an SSR, the selector «Trial» chooses one of the trials
  that converged (or the stages), each marked when it converged by the
  regularized path (spec 011, D21); by default, the critical one, with the
  maximum shear strain. A trial is asked as a stage is (the operations'
  ``trial``), its displacement from the start of its stage, and the legend
  says which trial it is and its factor; the areas are drawn with it;
* **the curve of the strength reduction** (Results > Strength Reduction
  Curve, spec 009, T19; RF-11): the factor of every trial against the
  largest displacement of a node during it, the trials that converged as a
  line, each that did not as a horizontal line at its factor (it has no
  displacement: no state was found), the critical marked; OGR GUI's XY
  chart, not modal;
* **the displacement vectors** (View): an arrow per node, the largest drawn
  as a twentieth of the model, its scale said in the legend;
* **the probabilistic analysis** (spec 027, T8; D19): with results that
  have one, the selector «Statistic» draws, instead of the calculation with
  the means (the base), the mean, the standard deviation or the
  coefficient of variation of the quantity, or the probability of yielding
  of each element (the same in Interpret > Statistics); the legend says
  which, with the method and the samples; Statistics > Summary says the
  method, the samples and those that failed, and with a strength reduction
  the two probabilities of failure, each with its method (the threshold
  asked: 1 by default), and the histogram; Statistics > Sensitivity Plot,
  the factor and the largest displacement of every variable swept;
* **results that are not valid are said**, above the canvas and in the
  legend and the title: stale (of another model), incomplete or cancelled
  (only the stages written). They are shown, as the operations show them
  with ``allow_invalid``, never as if valid (RF-12).

Values come from the operations in m, kN and kPa and are shown in the
model's units (``gui/units.py``, the window's one place for that).

Author: Samuel Sáez López
"""
from __future__ import annotations

from dataclasses import replace
from typing import Optional

import numpy as np

from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QAction, QActionGroup, QColor, QPainterPath, QPen
from PySide6.QtWidgets import (QComboBox, QDockWidget, QGraphicsPathItem, QInputDialog, QLabel,
                               QLineEdit, QMainWindow, QTabBar, QTextBrowser, QVBoxLayout, QWidget)

from ogr_core.api import OgrApiError
from ogr_core.units import Quantity as Q
from ogr_ui.contours import ContourMode, ContourSettings
from ogr_ui.i18n import tr
from ogr_ui.widgets.legend import ColourScaleLegend

from ...results import calculate as calc
from ...results import drawing
from ...results import quantities as qt
from .. import i18n as fem_i18n
from .. import navigation, units
from ..canvas.view import ModelView
from . import legend
from .drawn import Drawn, draw, merging
from .field_item import FieldItem

#: the quantity shown first
FIRST = "sigma_1"
#: the palette a field starts with (D5; the guide, §12): its lightness grows with the value,
#: so the order of the values reads in grey and to those who do not tell red from green
#: (OGR GUI's automatic settings start with a diverging one, light in the middle)
DEFAULT_PALETTE = "Viridis"
#: the core's quantity of each unit of the catalogue (None: shown as it is)
UNIT_Q = {qt.PRESSURE: Q.PRESSURE, qt.LENGTH: Q.LENGTH, qt.DIMENSIONLESS: None,
          qt.ANGLE: None, "flux": Q.FLUX,
          # the heat, in SI in every system (spec 029, D12)
          "temperature": None, "heat_flux": None, "temperature_gradient": None,
          # the thermal strain (spec 030, D14), dimensionless
          "thermal_strain": None,
          # the water that freezes (spec 033, D15), dimensionless
          "water_state": None,
          # the velocity and the acceleration: a length per s and per s² (spec 040, D4)
          qt.SPEED: Q.FLUX, qt.RATE: None}
#: the quantities shown in the unit of permeability of the project (spec 037, D19); the
#: discharge is a velocity of the water: the unit of length of the system per second
PERMEABILITIES = ("permeability_x", "permeability_y")
#: the units of those kept as they are
OWN_UNIT = {qt.ANGLE: "°",
            "temperature": "°C", "heat_flux": "W/m²", "temperature_gradient": "°C/m",
            "thermal_strain": "—", "water_state": "—"}
#: the ranges, as the window offers them
RANGES = ((drawing.AUTO_STAGE, "This stage"), (drawing.AUTO_ALL, "All stages"),
          (drawing.CUSTOM, "Custom (Contour Options)"))
#: where the values come from, by kind
SOURCE_TEXT = {qt.STRESS: "Recovered at the nodes (SPR, material by material)",
               qt.EFFECTIVE: "Recovered at the nodes (SPR, material by material)",
               qt.PORE: "Recovered at the nodes (SPR, material by material)",
               qt.EXCESS: "Recovered at the nodes (SPR, material by material)",
               qt.STRAIN: "Recovered at the nodes (SPR, material by material)",
               # the states of the laws (specs 023 to 026): values of the integration points,
               # recovered as the stresses (queries.View.recovered)
               qt.CAM_CLAY: "Recovered at the nodes (SPR, material by material)",
               qt.STRAIN_HARDENING: "Recovered at the nodes (SPR, material by material)",
               qt.HARDENING_SOIL: "Recovered at the nodes (SPR, material by material)",
               qt.JOINTED_ROCK: "Recovered at the nodes (SPR, material by material)",
               qt.DISPLACEMENT: "At the nodes (the finite-element field)",
               # the dynamic stages (spec 028): at the nodes, at the end of the stage or
               # the largest of its steps
               qt.VELOCITY: "At the nodes (the finite-element field)",
               qt.ACCELERATION: "At the nodes (the finite-element field)",
               qt.LARGEST_U: "At the nodes: the largest of every step of the stage",
               qt.LARGEST_V: "At the nodes: the largest of every step of the stage",
               qt.LARGEST_A: "At the nodes: the largest of every step of the stage",
               "flow": "The flow of the stage: linear in its triangles (heads), constant in "
                       "each (velocities)",
               # the heat (spec 029): the temperature of the element's shape functions,
               # the flux of its centre
               "thermal": "The heat of the stage: the temperature with the shape functions of "
                          "each element, the flux and the gradient of its centre",
               # the thermal strain (spec 030, D14)
               "thermal_strain": "α ΔT since the end of the first stage (or since its element "
                                 "entered): the mean of the points of each element",
               # the water that freezes (spec 033, D15)
               "water_state": "The water of the stage: the unfrozen fraction at the temperature of the centre of each element"}
#: the conventions of the catalogue, said
CONVENTION_TEXT = {"compression positive": "Compression positive",
                   "shortening positive": "Shortening positive",
                   "along +x and +y": "Positive along +x and +y",
                   "from +x, anticlockwise, degrees": "From +x, anticlockwise",
                   "degrees; kappa the effective plastic strain":
                       "Angles in degrees; κ the effective plastic strain",
                   "plastic strains of the planes: the slip along the trace of the family (its "
                   "sign, anticlockwise from it), the opening positive":
                       "Plastic strains of the planes: the slip along the trace of the family, "
                       "the opening positive",
                   "p_p compression positive; phi_m in degrees":
                       "p_p compression positive; φm in degrees",
                   "heads in m; pressure compression positive; velocities along +x and +y":
                       "Heads in m; pressure compression positive; velocities along +x and +y",
                   # the dynamic stages (spec 028)
                   "along +x and +y, m/s": "Positive along +x and +y",
                   "along +x and +y, m/s2": "Positive along +x and +y",
                   "without sign": "The largest of the stage, without sign",
                   "without sign, m/s": "The largest of the stage, without sign",
                   "without sign, m/s2": "The largest of the stage, without sign",
                   # the heat (spec 029)
                   "temperature in C; the heat flux q = -k grad T along +x and +y, W/m2; the "
                   "gradient in C/m": "Temperature in °C; heat flux q = −k∇T along +x and +y",
                   # the thermal strain (spec 030)
                   "positive when it lengthens (a heating, alpha > 0)":
                       "Positive when it lengthens (a heating, α > 0)",
                   # the water that freezes (spec 033)
                   "contents of water and of ice by volume, the ice as the water it comes from; the fraction from 0 to 1":
                       "Contents by volume; the ice as the water it comes from; the fraction "
                       "from 0 to 1"}
#: results that are not valid, said above the canvas
STATE_TEXT = {
    calc.STALE: "These results are of another model: it changed after the calculation. "
                "Calculate again: Analysis > Compute.",
    "incomplete": "Incomplete results: a stage could not be solved; only the stages "
                  "before it are shown.",
    "cancelled": "Cancelled results: only the stages solved before the cancel are shown.",
}
#: the states of the results, as the panel of what decided it says them
STATE_WORD = {"valid": "Valid", "stale": "Stale", "incomplete": "Incomplete",
              "cancelled": "Cancelled"}
#: the statistics of the probabilistic analysis (spec 027, D19), as the window offers them
STATISTIC_NAMES = (("base", "Base (the calculation with the means)"), ("mean", "Mean"),
                   ("std", "Standard deviation"), ("cv", "Coefficient of variation"),
                   ("yield", "Probability of yielding"), ("condition", "μ + kσ"))
#: the menus of the interpretation window, in order: (title, entries); "-" a
#: separator (the help describes every entry: spec 032, D8)
INTERPRET_MENUS = (("Results", ("contour_options", "absolute", "-", "range_" + drawing.AUTO_STAGE,
                                 "range_" + drawing.AUTO_ALL, "range_" + drawing.CUSTOM, "-",
                                 "reference_stage", "-", "refresh", "report", "-", "export_image",
                                 "copy_image", "-",
                                 "ssr_curve", "-", "close")),
                   ("Query", ("query_line", "query_polyline", "query_boundary", "query_nodes",
                              "-", "query_normal", "query_shear", "-", "query_history", "-",
                              "volume_loss", "-", "query_delete", "query_clear")),
                   ("Liners", ("liner_forces", "liner_table", "-", "link_table")),
                   ("Bolts", ("bolt_forces", "bolt_table")),
                   ("Joints", ("joint_values", "joint_table", "show_joint_states", "-",
                               "ubiquitous")),
                   ("Flow", ("flow_field", "show_flow", "flow_results", "-",
                             "consolidation_results")),
                   ("Heat", ("heat_results",)),
                   ("Statistics", tuple("statistic_" + k for k, _t in STATISTIC_NAMES)
                    + ("three_sigma", "-", "statistics_summary", "sensitivity_plot", "-",
                       "error_curve", "liner_statistics", "bolt_statistics",
                       "joint_statistics", "-", "export_samples", "export_curve")),
                   ("Dynamic", ("dynamic_histories", "dynamic_solved", "-", "export_histories")),
                   ("View", ("zoom_all", "zoom_window", "pan", "limits", "-", "previous_stage",
                             "next_stage", "-", "show_mesh", "deformed_mesh", "deformed_contours",
                             "deformation_scale", "-", "show_yielded", "show_vectors",
                             "support_diagram", "-", "measure", "-", "display_options")),
                   ("Window", ("window_model",)))
#: the groups of the list of quantities, always in this order, and their kinds
#: (spec 040, D29)
QUANTITY_GROUPS = (("Stresses", (qt.STRESS,)),
                   ("Effective stresses and water", (qt.EFFECTIVE, qt.PORE, qt.EXCESS)),
                   ("Displacements", (qt.DISPLACEMENT,)),
                   ("Dynamic stages", qt.DYNAMIC),
                   ("Strains", (qt.STRAIN,)),
                   ("Flow", ("flow",)),
                   ("Heat", ("thermal", "thermal_strain", "water_state")),
                   ("State of the material", (qt.CAM_CLAY, qt.STRAIN_HARDENING,
                                              qt.JOINTED_ROCK, qt.HARDENING_SOIL)))
#: what may be drawn over the field, which the legend says (spec 040, D29)
LAYERS = ("show_mesh", "deformed_mesh", "show_yielded", "show_vectors", "show_flow",
          "show_joint_states", "support_diagram")


def group_kind(q) -> str:
    """The kind a quantity is listed with: the factors of the strength, with
    the stresses."""
    return qt.STRESS if q.kind == qt.EFFECTIVE and q.id in qt.NEEDS_LAW else q.kind


#: the methods, as the legend says them
METHOD_TEXT = {"point_estimate": "point estimates", "monte_carlo": "Monte Carlo",
               "latin_hypercube": "Latin hypercube", "sensitivity": "sensitivity"}
#: the queries drawn on the canvas
QUERY_PEN = "#111111"
#: the marks of the yielded points, of those at their residual strength and
#: of those on the dry side of Cam-Clay (spec 023, D12), and of those softening
#: with a hardening-softening law (spec 024, D9)
YIELD_PEN, RESIDUAL_PEN, DRY_PEN = "#b00020", "#4a0010", "#1565c0"
SOFTENING_PEN = "#e65100"
#: the points where a family of planes of a jointed rock yields (spec 025, D19)
JOINT_PLANE_PEN = "#2e7d32"
#: Hardening Soil (spec 026, D12, D19): the points on its failure, on its cap
FAILURE_PEN, CAP_PEN = "#7b1fa2", "#00838f"
#: the marks of the joints (spec 015, D8): slipping, open
JOINT_SLIP_PEN, JOINT_OPEN_PEN = "#c05800", "#0060a0"
#: the diagram of the supports on the model (spec 016, D12)
SUPPORT_PEN = "#6a1b9a"
#: the displacement vectors (spec 009, T18), and the size of the largest, of the model's
VECTOR_PEN = "#1a1a1a"
VECTOR_SHARE = 0.05
#: the deformed mesh (spec 037, D12)
DEFORMED_PEN = "#8e24aa"
#: what a query picks on the canvas, said on the status bar
PICK_TEXT = {"line": "Click the two ends of the line (Esc: cancel).",
             "polyline": "Click the vertices of the polyline; right click or Enter ends it "
                         "(Esc: cancel).",
             "history": "Click the point (Esc: cancel).",
             "delete": "Click the query to delete (Esc: cancel)."}
#: why a point has no value
REASON_TEXT = {"outside": "outside the mesh", "excavated": "in an excavated region",
               "removed": "no active element", "no_flow": "no flow in this stage"}
#: the flow drawn over the field (spec 017, T12): its lines, its free surface, its
#: seepage face
FLOW_LINE_PEN = "#01579b"
FREE_SURFACE_PEN = "#0288d1"
FACE_PEN = "#e65100"
#: how many flow lines «Flow Lines and Free Surface» draws
FLOW_LINES = 12


class ResultsView(ModelView):
    """The model's canvas with a field over it: the regions, the mesh and
    the boundaries; not the field stress, the conditions nor the loads,
    which are of the modelling."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.show_mesh = False
        self.result_item: Optional[FieldItem] = None
        self.drawn: Optional[Drawn] = None
        self.opacity = 1.0
        #: the queries drawn: polylines of model points
        self.queries: list[list] = []
        self.query_items: list[QGraphicsPathItem] = []
        #: the yielded points shown, ((x, y), mode), and their marks
        self.yielded: list = []
        self.yielded_items: list[QGraphicsPathItem] = []
        self.mark_size = 0.0
        #: the pairs of the joints that slip or are open, ((x, y), state) (spec 015, D8)
        self.joint_marks: list = []
        #: the diagram of the supports: polylines of model points (spec 016, D12)
        self.support_lines: list = []
        #: the displacement vectors shown: ((x, y), (dx, dy)) already scaled (spec 009, T18)
        self.vectors: list = []
        self.vector_item: Optional[QGraphicsPathItem] = None
        #: the flow shown (spec 017, T12): its lines, the pieces of its free surface and
        #: the nodes of its seepage face; the conditions of the flow are of the modelling
        self.flow_lines: list = []
        self.free_surface: list = []
        self.face_nodes: list = []
        self.flow_conditions_shown = False
        #: fitted again when the view changes size, until the user moves it
        #: (spec 040, D29)
        self.following = True
        #: the deformed mesh shown (spec 037, D12): its nodes, at x + f u, and the
        #: corners of its elements; and its item
        self.deformed_mesh = None
        self.deformed_item = None

    def zoom_all(self, margin: float = 0.08) -> None:
        super().zoom_all(margin)
        self.following = True

    def translate_pixels(self, dx: float, dy: float) -> None:
        super().translate_pixels(dx, dy)            # a pan, and the end of a zoom
        self.following = False

    def show_extent(self, x0: float, y0: float, x1: float, y1: float) -> None:
        super().show_extent(x0, y0, x1, y1)
        self.following = False

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        if self.following:
            self.zoom_all()

    def _draw_deformed(self) -> None:
        self.deformed_item = None
        if self.deformed_mesh is None:
            return
        from types import SimpleNamespace
        from ..canvas.view import MeshItem
        nodes, elements, *parts = self.deformed_mesh
        item = MeshItem(SimpleNamespace(nodes=nodes, elements=elements),
                        sides=[s for p in (parts[0] if parts else ()) for s in p])
        pen = QPen(self.tone(QColor(DEFORMED_PEN)), 0.0)
        pen.setCosmetic(True)
        item._pen = pen
        item.setZValue(2.9)
        self.scene().addItem(item)
        self.deformed_item = item

    def _draw(self) -> None:
        super()._draw()
        self.result_item = None
        if self.drawn is not None and self.model is not None:
            self.result_item = FieldItem(self.drawn, self.opacity)
            self.scene().addItem(self.result_item)
        self.query_items = []
        if self.model is None:
            return
        self._draw_yielded()
        if self.display.joints:
            self._draw_joint_marks()
        if self.display.supports:
            self._draw_support_lines()
        self._draw_vectors()
        self._draw_deformed()
        self._draw_flow_shown()
        pen = QPen(QColor(QUERY_PEN), 2.0)
        pen.setCosmetic(True)
        for points in self.queries:
            path = QPainterPath(QPointF(*points[0]))
            for p in points[1:]:
                path.lineTo(QPointF(*p))
            item = QGraphicsPathItem(path)
            item.setPen(pen)
            item.setZValue(3)
            self.scene().addItem(item)
            self.query_items.append(item)

    def _draw_flow_shown(self) -> None:
        """The flow lines, the free surface (p = 0) and the nodes of the
        seepage face held at P = 0 (spec 017, T12)."""
        for lines, colour, width in ((self.flow_lines, FLOW_LINE_PEN, 1.0),
                                     (self.free_surface, FREE_SURFACE_PEN, 2.5)):
            if not lines:
                continue
            path = QPainterPath()
            for line in lines:
                path.moveTo(QPointF(*line[0]))
                for p in line[1:]:
                    path.lineTo(QPointF(*p))
            pen = QPen(QColor(colour), width)
            pen.setCosmetic(True)
            item = QGraphicsPathItem(path)
            item.setPen(pen)
            item.setZValue(2.9)
            self.scene().addItem(item)
        if self.face_nodes:
            path = QPainterPath()
            r = self.mark_size or 0.05
            for x, y in self.face_nodes:
                path.addEllipse(QPointF(x, y), r, r)
            pen = QPen(QColor(FACE_PEN), 2.0)
            pen.setCosmetic(True)
            item = QGraphicsPathItem(path)
            item.setPen(pen)
            item.setZValue(2.9)
            self.scene().addItem(item)

    def _draw_vectors(self) -> None:
        """An arrow per node, from the node along its displacement (scaled):
        its head two short strokes at its end."""
        self.vector_item = None
        if not self.vectors:
            return
        path = QPainterPath()
        for (x, y), (dx, dy) in self.vectors:
            length = (dx * dx + dy * dy) ** 0.5
            if length == 0.0:
                continue
            ex, ey = x + dx, y + dy
            path.moveTo(x, y)
            path.lineTo(ex, ey)
            hx, hy = -dx / length * 0.3 * length, -dy / length * 0.3 * length
            for s in (0.5, -0.5):
                path.moveTo(ex, ey)
                path.lineTo(ex + hx - s * hy, ey + hy + s * hx)
        pen = QPen(QColor(VECTOR_PEN), 1.2)
        pen.setCosmetic(True)
        item = QGraphicsPathItem(path)
        item.setPen(pen)
        item.setZValue(2.8)
        self.scene().addItem(item)
        self.vector_item = item

    def _draw_yielded(self) -> None:
        """A cross for shear, a circle for tension (spec 008, D11), darker
        for the points at their residual strength, blue for those on the dry
        side of Cam-Clay (spec 023, D12), orange for those softening with a
        hardening-softening law (spec 024, D9)."""
        self.yielded_items = []
        if not self.yielded:
            return
        r = self.mark_size

        def group(mode):
            return (5 if mode & 128 else 3 if mode & 16 else 2 if mode & 8 else 1 if mode & 4
                    else 0)
        for kind, colour in ((0, YIELD_PEN), (1, RESIDUAL_PEN), (2, DRY_PEN),
                             (3, SOFTENING_PEN), (4, JOINT_PLANE_PEN), (5, FAILURE_PEN),
                             (6, CAP_PEN)):
            path = QPainterPath()
            for (x, y), mode in self.yielded:
                if kind == 6:
                    # the cap of Hardening Soil (spec 026, D19): a square
                    if mode & 64:
                        path.addRect(x - r, y - r, 2 * r, 2 * r)
                    continue
                if kind == 4:
                    # the planes of a jointed rock (spec 025, D19): a diamond
                    if mode & 32:
                        path.moveTo(x, y - r)
                        path.lineTo(x + r, y)
                        path.lineTo(x, y + r)
                        path.lineTo(x - r, y)
                        path.closeSubpath()
                    continue
                if group(mode) != kind:
                    continue
                if mode & 1:
                    path.moveTo(x - r, y - r)
                    path.lineTo(x + r, y + r)
                    path.moveTo(x - r, y + r)
                    path.lineTo(x + r, y - r)
                if mode & 2:
                    path.addEllipse(QPointF(x, y), r, r)
            pen = QPen(QColor(colour), 1.5)
            pen.setCosmetic(True)
            item = QGraphicsPathItem(path)
            item.setPen(pen)
            item.setZValue(2.5)
            self.scene().addItem(item)
            self.yielded_items.append(item)

    def _draw_support_lines(self) -> None:
        """The diagram of the supports (spec 016, D12)."""
        if not self.support_lines:
            return
        path = QPainterPath()
        for line in self.support_lines:
            path.moveTo(QPointF(*line[0]))
            for p in line[1:]:
                path.lineTo(QPointF(*p))
        pen = QPen(QColor(SUPPORT_PEN), 1.5)
        pen.setCosmetic(True)
        item = QGraphicsPathItem(path)
        item.setPen(pen)
        item.setZValue(2.7)
        self.scene().addItem(item)

    def _draw_joint_marks(self) -> None:
        """A square at the pairs of the joints that slip, a circle at those
        that are open (spec 015, D8)."""
        self.joint_mark_items = []
        if not self.joint_marks:
            return
        r = self.mark_size
        for state, colour in (("slipping", JOINT_SLIP_PEN), ("open", JOINT_OPEN_PEN)):
            path = QPainterPath()
            for (x, y), s in self.joint_marks:
                if s != state:
                    continue
                if state == "open":
                    path.addEllipse(QPointF(x, y), r, r)
                else:
                    path.addRect(x - r, y - r, 2 * r, 2 * r)
            pen = QPen(QColor(colour), 1.5)
            pen.setCosmetic(True)
            item = QGraphicsPathItem(path)
            item.setPen(pen)
            item.setZValue(2.6)
            self.scene().addItem(item)
            self.joint_mark_items.append(item)

    def show_field(self, drawn: Optional[Drawn], opacity: float = 1.0) -> None:
        self.drawn, self.opacity = drawn, opacity
        self._draw()

    def _draw_field(self) -> None:          # the field stress: modelling
        pass

    def _draw_conditions(self) -> None:
        pass

    def _draw_loads(self) -> None:
        pass


class PointEntry(QLineEdit):
    """The point of a query, typed (spec 040, D29): x, y in the units shown,
    @dx, dy or @distance<angle from the last one. On only while the canvas
    picks. ``typed`` says a point, ``ended`` an Enter with nothing written."""

    typed = Signal(float, float)
    ended = Signal()
    left = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setPlaceholderText("x, y · @dx, dy · @d<a")
        self.setMaximumWidth(190)
        self.reference = None
        self.returnPressed.connect(self._read)
        self.start(False)

    def start(self, on: bool) -> None:
        self.reference = None
        self.clear()
        self.setEnabled(on)
        self.setToolTip(tr(
            "Type a point and press Enter: x, y with a decimal point, "
            "@dx, dy from the last point, or @distance<angle in degrees.") if on else tr(
            "For the points of a query: start one in Query."))

    def _read(self) -> None:
        from ogr_ui.point_entry import PointEntryError, read_point
        text = self.text()
        if not text.strip():
            self.ended.emit()
            return
        try:
            x, y = read_point(text, self.reference)
        except PointEntryError as err:
            self.window().statusBar().showMessage(tr(str(err)), 8000)
            return
        self.clear()
        self.reference = (x, y)
        self.typed.emit(x, y)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() == Qt.Key.Key_Escape:
            self.left.emit()
            return
        super().keyPressEvent(event)


class InterpretWindow(QMainWindow):
    """The results of the session's model (see the module's notes)."""

    def __init__(self, main, parent=None):
        super().__init__(parent)
        self.main = main
        self.session = main.session
        self.setWindowTitle(tr("Interpret"))
        self._actions: dict[str, QAction] = {}
        #: quantity -> its settings, kept while the window lives
        self.settings: dict[str, ContourSettings] = {}
        #: the quantities whose figures the user chose in Contour Options: the rest
        #: take those their range asks for (spec 040, D28)
        self.own_figures: set[str] = set()
        self.quantity = FIRST
        self.range_mode = drawing.AUTO_STAGE
        self.absolute = False
        self.state: Optional[str] = None
        self.stages: list[dict] = []
        self.field: Optional[dict] = None
        #: (stage, level) -> the merging of its vertices (``drawn.merging``)
        self._merges: dict = {}
        #: what the canvas is picking for a query: {"kind", "points"}, or None
        self.picking: Optional[dict] = None
        self.query_windows: list = []
        #: the strength reduction of the results (results_open's ``ssr``), the trial shown
        #: (None: the stages), whether the critical one was put by default (spec 009, T18)
        self.ssr: Optional[dict] = None
        self.trial: Optional[int] = None
        self._defaulted = False
        #: the scale of the vectors drawn (model length per unit of displacement), or None
        self.vector_scale: Optional[float] = None
        #: the deformed shape (spec 037, D12): the factor asked (None: the automatic
        #: one) and the one drawn, with the largest displacement
        self.deform_scale: Optional[float] = None
        self.deform_used: Optional[float] = None
        self.deform_largest: Optional[float] = None
        #: the stage whose values are taken from those shown (spec 037, D14), or None
        self.reference: Optional[str] = None
        #: the probabilistic analysis of the results (results_open's ``statistics``), and
        #: the statistic drawn (spec 027)
        self.statistics: Optional[dict] = None
        self.statistic = "base"
        #: k of mu + k sigma, the legend fixed to mu +- 3 sigma, the sample kept shown
        #: (None: the results) and the last line asked (spec 027, ampliación, D30-D33)
        self.k = 0.0
        self.sample: Optional[int] = None
        self.last_line: Optional[list] = None

        self.view = ResultsView()
        self.view.cursor_moved.connect(self.show_value)
        self.view.clicked.connect(self._clicked)
        self.view.key_pressed.connect(self._key)
        self.view.text_typed.connect(self._text_typed)
        self.banner = QLabel()
        self.banner.setWordWrap(True)
        self.banner.setStyleSheet("QLabel { background: #fff3cd; color: #5c4400; "
                                  "padding: 6px; border: 1px solid #e0b000; }")
        self.banner.hide()
        self.stage_tabs = QTabBar()
        self.stage_tabs.setShape(QTabBar.Shape.RoundedSouth)
        self.stage_tabs.currentChanged.connect(lambda _k: self.redraw())
        centre = QWidget()
        lay = QVBoxLayout(centre)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(self.banner)
        lay.addWidget(self.view, 1)
        lay.addWidget(self.stage_tabs)
        self.setCentralWidget(centre)

        self.legend = ColourScaleLegend()
        self.legend_text = QLabel()
        self.legend_text.setWordWrap(True)
        side = QWidget()
        sl = QVBoxLayout(side)
        sl.addWidget(self.legend_text)
        sl.addWidget(self.legend, 1)
        sl.addWidget(QLabel(tr("What decided it")))
        #: the values that decided what is drawn (RF-20, rule 12)
        self.decided = QTextBrowser()
        self.decided.setMinimumWidth(260)
        sl.addWidget(self.decided, 1)
        dock = QDockWidget(tr("Legend"), self)
        dock.setObjectName("legend")
        dock.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
        dock.setWidget(side)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)

        self.quantity_box = QComboBox()
        self.quantity_box.currentIndexChanged.connect(self._quantity_chosen)
        self.range_box = QComboBox()
        for mode, text in RANGES:
            self.range_box.addItem(tr(text), mode)
        self.range_box.currentIndexChanged.connect(self._range_chosen)
        self.trial_box = QComboBox()
        self.trial_box.currentIndexChanged.connect(self._trial_chosen)
        self.statistic_box = QComboBox()
        for key, text in STATISTIC_NAMES:
            self.statistic_box.addItem(tr(text), key)
        self.statistic_box.currentIndexChanged.connect(self._statistic_chosen)
        from PySide6.QtWidgets import QDoubleSpinBox
        self.k_box = QDoubleSpinBox()
        self.k_box.setRange(-3.0, 3.0)
        self.k_box.setSingleStep(0.5)
        self.k_box.setDecimals(2)
        self.k_box.setPrefix("k = ")
        self.k_box.valueChanged.connect(self._k_chosen)
        self.sample_box = QComboBox()
        self.sample_box.currentIndexChanged.connect(self._sample_chosen)
        self.value_label = QLabel()
        self.statusBar().addPermanentWidget(self.value_label, 1)
        self.point_entry = PointEntry()
        self.point_entry.typed.connect(self._point_typed)
        self.point_entry.ended.connect(lambda: self._key(Qt.Key.Key_Return))
        self.point_entry.left.connect(lambda: self._key(Qt.Key.Key_Escape))
        self.statusBar().addPermanentWidget(self.point_entry)
        self._build_actions()
        bar = self.addToolBar(tr("Results"))
        bar.setObjectName("results")
        bar.addWidget(QLabel(tr("Quantity:") + " "))
        bar.addWidget(self.quantity_box)
        bar.addSeparator()
        bar.addWidget(QLabel(tr("Range:") + " "))
        bar.addWidget(self.range_box)
        bar.addAction(self._actions["absolute"])
        bar.addAction(self._actions["contour_options"])
        bar.addSeparator()
        bar.addWidget(QLabel(tr("Trial:") + " "))
        bar.addWidget(self.trial_box)
        bar.addSeparator()
        bar.addWidget(QLabel(tr("Statistic:") + " "))
        bar.addWidget(self.statistic_box)
        bar.addWidget(self.k_box)
        bar.addSeparator()
        bar.addWidget(QLabel(tr("Sample:") + " "))
        bar.addWidget(self.sample_box)
        self.resize(1100, 720)

    # ------------------------------------------------------------ actions
    @property
    def actions_by_key(self) -> dict[str, QAction]:
        return dict(self._actions)

    def _mk(self, key: str, text: str, slot, shortcut: Optional[str] = None) -> QAction:
        act = QAction(tr(text), self)
        if shortcut:
            act.setShortcut(shortcut)
        act.triggered.connect(slot)
        self._actions[key] = act
        return act

    def _build_actions(self) -> None:
        self._mk("contour_options", "Contour Options...", self.act_contour_options)
        self._mk("absolute", "Absolute Value", self.act_absolute).setCheckable(True)
        group = QActionGroup(self)
        for mode, text in RANGES:
            act = self._mk("range_" + mode, text, lambda _c=False, md_=mode: self.set_range(md_))
            act.setCheckable(True)
            group.addAction(act)
        self._actions["range_" + drawing.AUTO_STAGE].setChecked(True)
        self._mk("zoom_all", "Zoom All", self.view.zoom_all, "F2")
        self._mk("show_mesh", "Mesh", self.act_show_mesh).setCheckable(True)
        self._mk("show_yielded", "Yielded Points", self.act_show_yielded).setCheckable(True)
        self._mk("show_vectors", "Displacement Vectors", self.act_show_vectors).setCheckable(True)
        # spec 037 (D12, D14): the deformed shape and the reference stage
        self._mk("deformed_mesh", "Deformed Mesh", self.act_deformed_mesh).setCheckable(True)
        self._mk("deformed_contours", "Contours on the Deformed Shape",
                 lambda _on=False: self.redraw()).setCheckable(True)
        self._mk("deformation_scale", "Deformation Scale...", self.act_deformation_scale)
        self._mk("reference_stage", "Reference Stage...", self.act_reference_stage)
        # spec 017 (T12): the flow
        self._mk("show_flow", "Flow Lines and Free Surface", self.act_show_flow).setCheckable(True)
        self._mk("flow_results", "Flow of the Stage...", self.act_flow_results)
        # spec 041 (D7): the degree of consolidation
        self._mk("consolidation_results", "Consolidation...", self.act_consolidation_results)
        self._mk("flow_field", "Total Head",
                 lambda _c=False: self.set_quantity("total_head"))      # spec 040, D29
        # spec 029 (T9): the heat
        self._mk("heat_results", "Heat of the Stage...", self.act_heat_results)
        self._mk("refresh", "Read the Results Again", self.open, "F5")
        self._mk("ssr_curve", "Strength Reduction Curve...", self.act_ssr_curve)
        self._mk("liner_forces", "Liner Forces...", self.act_liner_forces)
        self._mk("bolt_forces", "Bolt Forces...", self.act_bolt_forces)
        self._mk("joint_values", "Joint Values...", self.act_joint_values)
        self._mk("show_joint_states", "Joints Slipping or Open",
                 self.act_show_joint_states).setCheckable(True)
        # spec 025 (D21): the post-process of the ubiquitous joints
        self._mk("ubiquitous", "Ubiquitous Joints...", self.act_ubiquitous)
        # spec 016 (D12): the tables, the charts and the diagram of the supports
        self._mk("liner_table", "Liner Table and Charts...",
                 lambda: self.act_supports("liners"))
        self._mk("bolt_table", "Bolt Table and Charts...", lambda: self.act_supports("bolts"))
        self._mk("joint_table", "Joint Table and Charts...", lambda: self.act_supports("joints"))
        self._mk("link_table", "Geosynthetics, Pile Tips and Springs...",
                 lambda: self.act_supports("links"))
        self._mk("support_diagram", "Support Diagram",
                 self.act_support_diagram).setCheckable(True)
        self._mk("query_line", "Line...", lambda: self.pick("line"))
        self._mk("query_polyline", "Polyline...", lambda: self.pick("polyline"))
        self._mk("query_boundary", "On a Boundary...", self.act_query_boundary)
        # spec 040 (D32): the stress on a line, which needs its direction
        self._mk("query_normal", "Normal Stress to a Line...",
                 lambda: self.pick("polyline", "line_sigma_n"))
        self._mk("query_shear", "Shear Stress along a Line...",
                 lambda: self.pick("polyline", "line_tau"))
        self._mk("volume_loss", "Volume Loss...", self.act_volume_loss)      # D33
        self._mk("query_nodes", "All Nodes", self.act_query_nodes)
        self._mk("query_history", "Through the Stages at a Point...",
                 lambda: self.pick("history"))
        self._mk("query_delete", "Delete a Query", lambda: self.pick("delete"))
        self._mk("query_clear", "Clear the Queries Drawn", self.act_query_clear)
        # the probabilistic analysis (spec 027, T8)
        group = QActionGroup(self)
        for key, text in STATISTIC_NAMES:
            act = self._mk("statistic_" + key, text,
                           lambda _c=False, k=key: self.set_statistic(k))
            act.setCheckable(True)
            group.addAction(act)
        self._actions["statistic_base"].setChecked(True)
        self._mk("statistics_summary", "Summary...", self.act_statistics_summary)
        # the extension (spec 027, D29-D32)
        self._mk("three_sigma", "Fix the Legend to μ ± 3σ", self.act_three_sigma).setCheckable(True)
        self._mk("error_curve", "Curve of Error of the Last Line...", self.act_error_curve)
        self._mk("liner_statistics", "Liner Statistics...",
                 lambda: self.act_support_statistics("liners"))
        self._mk("bolt_statistics", "Bolt Statistics...",
                 lambda: self.act_support_statistics("bolts"))
        self._mk("joint_statistics", "Joint Statistics...",
                 lambda: self.act_support_statistics("joints"))
        self._mk("export_samples", "Export the Samples...", lambda: self.act_export("samples"))
        self._mk("export_curve", "Export the Curve of Error of the Last Line...",
                 lambda: self.act_export("line"))
        self._mk("sensitivity_plot", "Sensitivity Plot...", self.act_sensitivity_plot)
        # the dynamic stages (spec 028, T14)
        self._mk("dynamic_histories", "Histories and Spectrum...", self.act_dynamic_histories)
        self._mk("dynamic_solved", "How the Dynamic Stages Were Solved...",
                 self.act_dynamic_solved)
        self._mk("export_histories", "Export the Histories...", self.act_export_histories)
        self._mk("window_model", "Model", self.act_model)
        self._mk("report", "Report...", lambda: self.main.act_report())
        # spec 037 (D2): the view as a figure, with its legend
        # spec 037 (D15, D16): navigating, measuring and the display options
        navigation.build(self)
        self._mk("export_image", "Export Image...", self.act_export_image)
        self._mk("copy_image", "Copy Image", self.act_copy_image)
        self._mk("close", "Close", self.close)
        for title, keys in INTERPRET_MENUS:
            m = self.menuBar().addMenu(tr(title))
            for k in keys:
                if k == "-":
                    m.addSeparator()
                else:
                    m.addAction(self._actions[k])
        self._fill_dynamic()
        self._fill_heat()
        for key in LAYERS:                      # the legend says which are on (spec 040, D29)
            self._actions[key].triggered.connect(lambda _c=False: self._relegend())

    # ------------------------------------------------------------ figures
    def act_export_image(self) -> Optional[str]:
        """Results > Export Image…: the results drawn, with their legend
        (spec 037, D2)."""
        from .. import figures
        path, width = figures.ask(self)
        if not path:
            return None
        return self.export_image(path, width)

    def export_image(self, path: str, width: int) -> str:
        from .. import figures
        _ok, said = figures.export(self.view.scene(), path, width, legend=self.legend)
        self.statusBar().showMessage(said, 10000)
        return said

    def act_copy_image(self) -> str:
        from .. import figures
        said = figures.copy(self.view)
        self.statusBar().showMessage(said, 5000)
        return said

    # ------------------------------------------------------------ opening
    def open(self) -> Optional[str]:
        """Read the results of the session's model again: their state and
        their stages, then draw. The refusal's text, or None."""
        try:
            got = self.session.call("results_open")
        except OgrApiError as err:
            return self._said(err)
        shown = self.stage_id
        self.state = got["state"]
        self.stages = got["stages"]
        self.opened_info = got
        self.ssr = got.get("ssr")
        self.statistics = got.get("statistics")
        self._merges.clear()                       # the results may be others
        self._fill_trials()
        self._fill_statistics()
        self._fill_dynamic()
        self._fill_heat()
        if not self.stages:
            text = tr("No results to show: %s") % (got.get("message") or self.state)
            self.statusBar().showMessage(text, 15000)
            return text
        m = self.session.model
        self._fill_quantities(m)
        # the stage shown stays by its id, not by its place (spec 040, D29)
        keep = next((k for k, s in enumerate(self.stages) if s["id"] == shown), -1)
        self.stage_tabs.blockSignals(True)
        while self.stage_tabs.count():
            self.stage_tabs.removeTab(0)
        for s in self.stages:
            self.stage_tabs.addTab(self.stage_label(s))
        self.stage_tabs.setCurrentIndex(keep if 0 <= keep < len(self.stages)
                                        else len(self.stages) - 1)
        self.stage_tabs.blockSignals(False)
        if self.ssr is not None and not self._defaulted:
            self._defaulted = True                 # the critical trial, by default (D14)
            critical = self.critical_trial()
            if critical is not None:
                self.quantity = "gamma_max"
                self.quantity_box.setCurrentIndex(self.quantity_box.findData("gamma_max"))
                self.set_trial(critical)
        said = STATE_TEXT.get(self.state)
        self.banner.setText(tr(said) if said else "")
        self.banner.setVisible(said is not None)
        title = m.summary.title or (self.session.path.stem if self.session.path else "")
        self.setWindowTitle(" — ".join(x for x in (
            tr("Interpret"), title, tr(self.state.capitalize()) if said else "") if x))
        first = self.view.model is None
        self.redraw()
        if first:
            self.view.zoom_all()
        from PySide6.QtCore import QTimer
        QTimer.singleShot(0, self._warm_cursor)
        return None

    def stage_label(self, s: dict) -> str:
        """The name of a stage of the results, with its time in a transient
        flow (spec 018, D14), in the unit of time of the project (spec 040,
        D5)."""
        label, m = s["name"] or tr("Stage %s") % s["id"], self.session.model
        time = (next((x.time for x in m.stages if x.id == s["id"]), None)
                if m is not None and m.flow.transient else None)
        return label if time is None else f"{label} " + tr("(t = %s %s)") % (
            units.shown(units.time_to_user(m, time)), units.time_label(m))

    def _warm_cursor(self) -> None:
        """Ask one value once the field is drawn, so that the mesh's
        locator is made before the cursor needs it (0.24 s with case 005)."""
        m = self.session.model
        if m is not None and m.mesh is not None and m.mesh.nodes and self.stages:
            self.value_at(*m.mesh.nodes[0])

    def note_state(self) -> None:
        """The model changed: if its results changed state (stale, say),
        read them again, so the window says it (RF-12)."""
        try:
            state = self.session.call("results_open")["state"]
        except OgrApiError:
            state = None
        if state != self.state:
            self.open()

    def _quantity_title(self, text: str) -> None:
        """The title of a group of the list of quantities: read, not chosen."""
        self.quantity_box.addItem(tr(text))
        item = self.quantity_box.model().item(self.quantity_box.count() - 1)
        item.setEnabled(False)
        font = item.font()
        font.setBold(True)
        item.setFont(font)

    def _fill_quantities(self, m) -> None:
        """The list, in groups with a title always in the same order
        (``QUANTITY_GROUPS``; spec 040, D29); those of what the model has
        not are left out."""
        self.quantity_box.blockSignals(True)
        self.quantity_box.clear()
        offered = []
        from ...model import model as md
        from ...model import translate, water
        # the excess (spec 019) only in a model coupled to its pore water, and
        # with it the pore pressure and the effective stresses
        coupled = translate.consolidates(m)
        wet = water.has_water(m) or coupled
        # the velocities, the accelerations and the largest values only in a model with a dynamic
        # stage (spec 028)
        moving = any(s.dynamic for s in m.stages)
        # the axes of the material only with an anisotropic material (spec 022, D10)
        aniso = any(x.law == md.ANISOTROPIC for x in m.materials)
        # the state of Cam-Clay only with a material of it (spec 023, D17)
        cam = any(x.law == md.CAM_CLAY for x in m.materials)
        # the state of the hardening-softening law only with a material of it (spec 024)
        sh = any(x.law == md.STRAIN_HARDENING for x in m.materials)
        # the state of Hardening Soil only with a material of it (spec 026)
        hs = any(x.law == md.HARDENING_SOIL for x in m.materials)
        # the state of a jointed rock only with one; the ubiquitous joints, when
        # defined (spec 025)
        jointed = any(x.families for x in m.materials)
        ubiquitous = bool(m.ubiquitous.families)
        for q in qt.CATALOGUE:
            # the effective stresses and the pore pressure only with water (spec 010,
            # D12): without it they are the total stresses and nought
            if not wet and q.kind in (qt.EFFECTIVE, qt.PORE) and q.id not in qt.NEEDS_LAW:
                continue
            if not coupled and q.kind == qt.EXCESS:
                continue
            if not moving and q.kind in qt.DYNAMIC:
                continue
            if not aniso and q.id in qt.MATERIAL_AXES:
                continue
            if not cam and q.kind == qt.CAM_CLAY:
                continue
            if not sh and q.kind == qt.STRAIN_HARDENING:
                continue
            if not hs and q.kind == qt.HARDENING_SOIL:
                continue
            if not jointed and q.kind == qt.JOINTED_ROCK:
                continue
            if not ubiquitous and q.id == qt.UBIQUITOUS:
                continue
            offered.append(q)
        # the flow (spec 017, T12): its quantities, drawn on its triangles
        from ...model import flow as fl
        from ...results import flow as rflow
        if fl.uses_flow(m):
            offered += rflow.CATALOGUE
        from ogr_ui import disabled_reasons
        disabled_reasons.gate(self._actions["flow_field"], fl.uses_flow(m), tr(
            "This model has no flow: Water > Flow Settings, then Compute."))
        from ...model import translate
        disabled_reasons.gate(
            self._actions["consolidation_results"], translate.consolidates(m),
            tr("This model is not coupled to its pore water: Analysis > Stages makes a stage a "
               "consolidation, and Groundwater > Drainage and Pore Water a material undrained."))
        # the heat (spec 029, T9): its quantities, on the elements of its domain
        from ...results import thermal as rthermal
        if m.thermal.enabled:
            offered += rthermal.CATALOGUE
        for title, kinds in QUANTITY_GROUPS:
            own = [q for q in offered if group_kind(q) in kinds]
            if own:
                self._quantity_title(title)
            for q in own:
                self.quantity_box.addItem(tr(q.name(m.analysis)), q.id)
        if self.quantity_box.findData(self.quantity) < 0:       # this model has it no more
            self.quantity = FIRST
        self.quantity_box.setCurrentIndex(self.quantity_box.findData(self.quantity))
        self.quantity_box.blockSignals(False)

    # ------------------------------------------------------------ the trials
    def _fill_trials(self) -> None:
        """The selector of the trials (spec 009, T18): the stages, then each
        trial that converged (the others have no fields); disabled, saying
        why, for results without SSR."""
        self.trial_box.blockSignals(True)
        self.trial_box.clear()
        self.trial_box.addItem(tr("Stages"), None)
        ssr = self.ssr or {}
        for t in ssr.get("trials", ()):
            if t["fields"]:
                text = tr("Trial %d: F = %.6g") % (t["trial"], t["factor"])
                if t["factor"] == ssr.get("factor"):
                    text += " " + tr("(critical)")
                if t.get("regularized"):                 # spec 011, D21 (rule 12)
                    text += " " + tr("(by the regularized path)")
                self.trial_box.addItem(text, t["trial"])
        on = self.trial_box.count() > 1
        self.trial_box.setEnabled(on)
        from ogr_ui import disabled_reasons
        disabled_reasons.gate(self._actions["ssr_curve"], bool(ssr.get("trials")), tr(
            "These results have no strength reduction: Analysis > Strength Reduction, then "
            "Compute."))
        self.trial_box.setToolTip("" if on else tr(
            "These results have no strength reduction with fields: Analysis > Strength "
            "Reduction, then Compute."))
        if self.trial is not None and self.trial_box.findData(self.trial) < 0:
            self.trial = None
        self.trial_box.setCurrentIndex(max(self.trial_box.findData(self.trial), 0)
                                       if self.trial is not None else 0)
        self.trial_box.blockSignals(False)
        self.stage_tabs.setEnabled(self.trial is None)

    def ssr_curve_series(self) -> list:
        """The series of the curve (the module's notes): [(label, xs, ys)],
        the displacements in the units shown."""
        ssr = self.ssr or {}
        m = self.session.model
        f = units.to_user_value(m, 1.0, UNIT_Q[qt.LENGTH])
        ok = sorted((t for t in ssr.get("trials", ()) if t["converged"]
                     and t["max_displacement"] is not None), key=lambda t: t["factor"])
        series = [(tr("Converged"), [t["max_displacement"] * f for t in ok],
                   [t["factor"] for t in ok])]
        right = max((t["max_displacement"] * f for t in ok), default=1.0) or 1.0
        for t in sorted((t for t in ssr.get("trials", ()) if not t["converged"]),
                        key=lambda t: t["factor"]):
            series.append((tr("Not converged: F = %.6g") % t["factor"], [0.0, right],
                           [t["factor"], t["factor"]]))
        crit = next((t for t in ok if t["factor"] == ssr.get("factor")), None)
        if crit is not None:
            series.append((tr("Critical: F = %.6g") % crit["factor"],
                           [crit["max_displacement"] * f], [crit["factor"]]))
        return series

    def act_ssr_curve(self):
        """The curve of the strength reduction in its own window (not
        modal); None without a curve to draw."""
        if not (self.ssr or {}).get("trials"):
            return None
        from ..charts import show_chart as show_xy_chart
        m = self.session.model
        return show_xy_chart(self, tr("Strength Reduction Curve"), self.ssr_curve_series(),
                             tr("Largest displacement during the trial (%s)")
                             % units.length_label(m), tr("Factor of safety F"))

    def liner_forces_dialog(self):
        """The forces of the liners in the stage shown (spec 013, D13), or
        None without liners or without results; the refusal is said."""
        try:
            got = self.session.call("liner_forces", stage=self.stage_id, allow_invalid=True)
        except OgrApiError as err:
            self.statusBar().showMessage(fem_i18n.say(getattr(err, "message", str(err))), 8000)
            return None
        if not got["rows"]:
            self.statusBar().showMessage(tr("No liner is installed in this stage."), 8000)
            return None
        from .liners import LinerForcesDialog
        return LinerForcesDialog(got, self.session.model, self)

    def act_liner_forces(self) -> None:
        dlg = self.liner_forces_dialog()
        if dlg is not None:
            dlg.exec()

    def bolt_forces_dialog(self):
        """The forces of the bolts in the stage shown (spec 014, D13), or
        None without bolts or without results; the refusal is said."""
        try:
            got = self.session.call("bolt_forces", stage=self.stage_id, allow_invalid=True)
        except OgrApiError as err:
            self.statusBar().showMessage(fem_i18n.say(getattr(err, "message", str(err))), 8000)
            return None
        if not got["bolts"]:
            self.statusBar().showMessage(tr("No bolt is installed in this stage."), 8000)
            return None
        from .bolts import BoltForcesDialog
        return BoltForcesDialog(got, self.session.model, self)

    def act_bolt_forces(self) -> None:
        dlg = self.bolt_forces_dialog()
        if dlg is not None:
            dlg.exec()

    def joint_values_dialog(self):
        """The joints in the stage shown (spec 015, D8), or None without
        joints or without results; the refusal is said."""
        try:
            got = self.session.call("joint_values", stage=self.stage_id, allow_invalid=True)
        except OgrApiError as err:
            self.statusBar().showMessage(fem_i18n.say(getattr(err, "message", str(err))), 8000)
            return None
        if not got["joints"]:
            self.statusBar().showMessage(tr("No joint is in this stage."), 8000)
            return None
        from .joints import JointValuesDialog
        return JointValuesDialog(got, self.session.model, self)

    def act_joint_values(self) -> None:
        dlg = self.joint_values_dialog()
        if dlg is not None:
            dlg.exec()

    def _call_said(self, op: str, **kwargs):
        """(the answer, None) or (None, the refusal said)."""
        try:
            return self.session.call(op, **kwargs), None
        except OgrApiError as err:
            return None, fem_i18n.say(getattr(err, "message", str(err)))

    def supports_dialog(self, kind: str):
        """The table and charts of a kind of support in the stage shown
        (spec 016, D12), or None without them; the refusal is said."""
        got, why = self._call_said("support_table", kind=kind, stage=self.stage_id,
                                   allow_invalid=True)
        if why:
            self.statusBar().showMessage(why, 8000)
            return None
        if not got["rows"]:
            self.statusBar().showMessage(tr("There is none in this stage."), 8000)
            return None
        from .supports import SupportsDialog
        return SupportsDialog(got, self.session.model,
                              lambda op, **kw: self._call_said(op, allow_invalid=True, **kw),
                              self)

    def act_supports(self, kind: str) -> None:
        dlg = self.supports_dialog(kind)
        if dlg is not None:
            dlg.exec()

    def act_support_diagram(self, on: bool) -> Optional[str]:
        """The diagram of N of the liners, sigma_n of the joints and N of the
        links in the stage shown, on the model (or take it away)."""
        from .supports import DIAGRAM_KINDS, diagram_paths
        self.view.support_lines = []
        said = None
        if on and self.stage_id is not None:
            tables, quantity = {}, {}
            for kind, first, last in DIAGRAM_KINDS:
                got, why = self._call_said("support_table", kind=kind, stage=self.stage_id,
                                           allow_invalid=True)
                if why:
                    said = why
                    continue
                tables[kind], quantity[kind] = got["rows"], (first, last)
            nodes = np.asarray(self.session.model.mesh.nodes) if self.session.model.mesh else None
            span = float(np.ptp(nodes, axis=0).max()) if nodes is not None and len(nodes) else 1.0
            self.view.support_lines = diagram_paths(tables, quantity, span)
        self.view.show_field(self.view.drawn, self.view.opacity)
        return said

    def act_show_joint_states(self, on: bool) -> Optional[str]:
        """Mark the pairs of the joints that slip or are open in the stage
        shown (or take them away). The refusal's text, or None."""
        self.view.joint_marks = []
        said = None
        if on and self.stage_id is not None:
            try:
                got = self.session.call("joint_values", stage=self.stage_id, allow_invalid=True)
                self.view.joint_marks = [((p["x"], p["y"]), p["state"]) for j in got["joints"]
                                         for p in j["points"] if p["state"] != "elastic"]
            except OgrApiError as err:
                said = self._said(err)
            nodes = np.asarray(self.session.model.mesh.nodes) if self.session.model.mesh else None
            span = float(np.ptp(nodes, axis=0).max()) if nodes is not None and len(nodes) else 1.0
            self.view.mark_size = 0.004 * span
        self.view.show_field(self.view.drawn, self.view.opacity)
        return said

    def critical_trial(self) -> Optional[int]:
        """The index of the trial of the critical factor, or None."""
        ssr = self.ssr or {}
        return next((t["trial"] for t in ssr.get("trials", ())
                     if t["fields"] and t["factor"] == ssr.get("factor")), None)

    def set_trial(self, trial: Optional[int]) -> None:
        self.trial_box.setCurrentIndex(max(self.trial_box.findData(trial), 0)
                                       if trial is not None else 0)
        self._trial_chosen(self.trial_box.currentIndex())

    def _trial_chosen(self, _k: int) -> None:
        self.trial = self.trial_box.currentData()
        self.stage_tabs.setEnabled(self.trial is None)
        if self.statistics is not None:              # a trial is of the base (spec 027)
            self.statistic_box.setEnabled(self.trial is None and bool(self.statistics.get("stages")))
        self.redraw()

    def where(self) -> dict:
        """What the operations are asked of: the trial shown, or the stage
        (of the sample kept shown, spec 027, D33)."""
        if self.trial is not None:
            return {"trial": self.trial}
        if self.sample is not None:
            return {"stage": self.stage_id, "sample": self.sample}
        return {"stage": self.stage_id}

    def _drawn_stage(self) -> int:
        """The stage whose regions are drawn: that of the trial's SSR."""
        if self.trial is not None and self.ssr is not None:
            ids = [s.id for s in self.session.model.stages]
            if self.ssr["stage"] in ids:
                return ids.index(self.ssr["stage"])
        return self.stage_tabs.currentIndex()

    def act_show_flow(self, on: bool) -> Optional[str]:
        """The flow lines (``FLOW_LINES`` of them, across the mean flow),
        the free surface and the nodes of the seepage face of the stage
        shown (spec 017, T12), or take them away. The refusal's text, or
        None."""
        v = self.view
        v.flow_lines, v.free_surface, v.face_nodes = [], [], []
        said = None
        if on and self.stages and self.trial is None:
            try:
                got = self.session.call("flow_lines", count=FLOW_LINES, allow_invalid=True,
                                        stage=self.stage_id)
                summary = self.session.call("flow_results", allow_invalid=True,
                                            stage=self.stage_id)
            except OgrApiError as err:
                said = self._said(err)
            else:
                v.flow_lines = got["lines"]
                v.free_surface = got["free_surface"]
                v.face_nodes = summary["seepage_face"]
        v.show_field(v.drawn, v.opacity)
        return said

    def act_flow_results(self) -> Optional[str]:
        """What the flow of the stage shown said (spec 017, T12): its
        convergence, the balance, the seepage face and the flux of every
        discharge section, in a window to read."""
        from ..dialogs.flow import FlowRunDialog
        try:
            got = self.session.call("flow_results", allow_invalid=True, stage=self.stage_id)
        except OgrApiError as err:
            return self._said(err)
        FlowRunDialog({"stages": [got]}, self, self.session.model, of_results=True).exec()
        return None

    def act_consolidation_results(self) -> Optional[str]:
        """The coupling to the pore water of every stage and its degree of
        consolidation (spec 041, D7), in a table to read."""
        from ..dialogs.consolidation import ConsolidationDialog
        try:
            got = self.session.call("consolidation_results", allow_invalid=True)
        except OgrApiError as err:
            return self._said(err)
        ConsolidationDialog(got, self.session.model, self).exec()
        return None

    def act_heat_results(self) -> Optional[str]:
        """What the heat of the stage shown said (spec 029, T9): how it was
        solved, its range, its balance, the heat across every section and
        the warnings, in a window to read."""
        from ..dialogs.thermal import HeatTextDialog
        try:
            got = self.session.call("thermal_results", allow_invalid=True, stage=self.stage_id)
        except OgrApiError as err:
            return self._said(err)
        HeatTextDialog({"stages": [got]}, "Heat of the Stage", self).exec()
        return None

    # ------------------------------------------------------------ deformed (spec 037, D12, D14)
    def by_reference(self) -> dict:
        """``reference`` for an operation, when it applies: a stage of the
        results (not a trial, a sample nor a statistic) and a quantity of the
        catalogue (not of the flow nor of the heat)."""
        from ...results import flow as rflow
        from ...results import thermal as rthermal
        if (self.reference is None or self.trial is not None or self.sample is not None
                or self.drawn_statistic() != "base" or self.quantity in rflow.BY_ID
                or self.quantity in rthermal.BY_ID or self.reference == self.stage_id):
            return {}
        return {"reference": self.reference}

    def deformable(self) -> bool:
        from ...results import flow as rflow
        from ...results import thermal as rthermal
        return (self.drawn_statistic() == "base" and self.quantity not in rflow.BY_ID
                and self.quantity not in rthermal.BY_ID)

    def act_deformed_mesh(self, on: bool) -> Optional[str]:
        """The mesh at x + f u (or take it away). The refusal's text, or None."""
        self.view.deformed_mesh = None
        said = None
        if on and self.stages:
            try:
                where = ({"trial": self.trial} if self.trial is not None
                         else {"stage": self.stage_id, **self.by_reference()})
                got = self.session.call("results_deformed", allow_invalid=True, as_arrays=True,
                                        scale=self.deform_scale, **where)
            except OgrApiError as err:
                said = self._said(err)
            else:
                mesh = self.session.model.mesh
                self.view.deformed_mesh = (got["nodes"],
                                           [mesh.elements[e] for e in got["elements"]],
                                           got["parts"])
                self.deform_used, self.deform_largest = got["scale"], got["largest_displacement"]
        self.view.show_field(self.view.drawn, self.view.opacity)
        self._legend(self.settings_of(self.quantity))
        return said

    def deformation_dialog(self):
        from ..dialogs.display_options import DeformationScaleDialog
        return DeformationScaleDialog(self.deform_scale, self)

    def act_deformation_scale(self) -> None:
        dlg = self.deformation_dialog()
        if dlg.exec():
            self.deform_scale = dlg.scale()
            self.redraw()

    def reference_dialog(self):
        from ..dialogs.display_options import ReferenceStageDialog
        return ReferenceStageDialog([(s["id"], s["name"] or s["id"]) for s in self.stages],
                                    self.reference, self)

    def act_reference_stage(self) -> None:
        dlg = self.reference_dialog()
        if dlg.exec():
            self.set_reference(dlg.stage())

    def set_reference(self, stage: Optional[str]) -> Optional[str]:
        """Draw and ask the difference with ``stage`` (None: no reference).
        A range of every stage becomes that of the stage shown (D14)."""
        self.reference = stage
        if stage is not None and self.range_mode == drawing.AUTO_ALL:
            self._actions["range_" + drawing.AUTO_STAGE].setChecked(True)
            self.range_mode = drawing.AUTO_STAGE
        return self.redraw()

    def act_show_vectors(self, on: bool) -> Optional[str]:
        """The displacement vectors of what is shown (or take them away):
        the largest drawn as ``VECTOR_SHARE`` of the model. The refusal's
        text, or None."""
        self.view.vectors, self.vector_scale = [], None
        said = None
        if on and self.stages:
            try:
                ux = self.session.call("results_query", quantity="u_x", kind="nodes",
                                       allow_invalid=True, **self.where())["rows"]
                uy = self.session.call("results_query", quantity="u_y", kind="nodes",
                                       allow_invalid=True, **self.where())["rows"]
            except OgrApiError as err:
                said = self._said(err)
            else:
                nodes = np.asarray(self.session.model.mesh.nodes)
                span = float(np.ptp(nodes, axis=0).max()) if len(nodes) else 1.0
                u = [(a["value"] or 0.0, b["value"] or 0.0) for a, b in zip(ux, uy)]
                largest = max((float(np.hypot(*v)) for v in u), default=0.0)
                if largest > 0.0:
                    self.vector_scale = VECTOR_SHARE * span / largest
                    self.view.vectors = [((a["x"], a["y"]), (v[0] * self.vector_scale,
                                                             v[1] * self.vector_scale))
                                         for a, v in zip(ux, u)]
                self.largest_vector = largest
        self.view.show_field(self.view.drawn, self.view.opacity)
        self._legend(self.settings_of(self.quantity))
        return said

    # ------------------------------------------------------------ choosing
    @property
    def stage_id(self) -> Optional[str]:
        k = self.stage_tabs.currentIndex()
        return self.stages[k]["id"] if 0 <= k < len(self.stages) else None

    def set_quantity(self, quantity: str) -> None:
        self.quantity_box.setCurrentIndex(self.quantity_box.findData(quantity))

    def _quantity_chosen(self, _k: int) -> None:
        data = self.quantity_box.currentData()
        if data:
            self.quantity = data
            self.redraw()

    def set_stage(self, k: int) -> None:
        self.stage_tabs.setCurrentIndex(k)

    def set_range(self, mode: str) -> None:
        self.range_box.setCurrentIndex(self.range_box.findData(mode))

    def _range_chosen(self, _k: int) -> None:
        self.range_mode = self.range_box.currentData()
        self._actions["range_" + self.range_mode].setChecked(True)
        self.redraw()

    def act_absolute(self, on: bool) -> None:
        self.absolute = bool(on)
        self.redraw()

    def act_show_mesh(self, on: bool) -> None:
        self.view.show_mesh = bool(on)
        self.view.show_field(self.view.drawn, self.view.opacity)

    def act_show_yielded(self, on: bool) -> Optional[str]:
        """Mark the yielded points of the stage shown (or take them away).
        The refusal's text, or None."""
        self.view.yielded = []
        said = None
        if on and self.stage_id is not None:
            try:
                got = self.session.call("results_yielded", allow_invalid=True,
                                        **self.where())
                self.view.yielded = list(zip(map(tuple, got["points"]), got["modes"]))
            except OgrApiError as err:
                said = self._said(err)
            nodes = np.asarray(self.session.model.mesh.nodes) if self.session.model.mesh else None
            span = float(np.ptp(nodes, axis=0).max()) if nodes is not None and len(nodes) else 1.0
            self.view.mark_size = 0.004 * span
        self.view.show_field(self.view.drawn, self.view.opacity)
        return said

    def ubiquitous_dialog(self):
        """The ubiquitous joints of the model (spec 025, D21)."""
        from ..dialogs.ubiquitous import UbiquitousDialog
        return UbiquitousDialog(self.session.model, self._call_said, self)

    def act_ubiquitous(self) -> None:
        """Define the ubiquitous joints and show their factor."""
        if self.session.model is None:
            return
        if self.ubiquitous_dialog().exec():
            self.show_ubiquitous()

    def show_ubiquitous(self) -> None:
        """The quantity of the ubiquitous joints, offered when defined."""
        m = self.session.model
        self._fill_quantities(m)
        if m.ubiquitous.families:
            self.set_quantity(qt.UBIQUITOUS)
        self.redraw()

    def act_model(self) -> None:
        self.main.raise_()
        self.main.activateWindow()

    def settings_of(self, quantity: str) -> ContourSettings:
        if quantity not in self.settings:
            self.settings[quantity] = replace(ContourSettings.automatic(quantity),
                                              palette=DEFAULT_PALETTE)
        return self.settings[quantity]

    def contour_dialog(self):
        from ogr_ui.contours import ContourField
        from ogr_ui.dialogs.contour_options_dialog import ContourOptionsDialog
        s = self.settings_of(self.quantity)
        s.auto_range = self.range_mode != drawing.CUSTOM
        m = self.session.model
        name = qt.get(self.quantity).name(m.analysis)
        # the whole range (OGR GUI 0.1.1): the fit is then that of the drawing, this stage's
        # least and greatest value drawn, in the units shown; with the percentile at 1 the
        # fit takes only the two ends, and they are what is handed to it
        field = ContourField(self.quantity, name, s, fit_percentile=1.0)
        shown = [] if self.field is None else self.field["values"] * self.factor()
        ends = [] if not len(shown) else [float(np.nanmin(shown)), float(np.nanmax(shown))]
        dlg = ContourOptionsDialog(s, fields=[field], values=ends, parent=self)
        dlg.chk_auto.setToolTip(tr("Left on, the range is the one chosen in the window: "
                                   "this stage or all stages, from the least to the "
                                   "greatest value."))
        return dlg

    def apply_contour_settings(self, s: ContourSettings) -> None:
        """What the Contour Options dialog gave: the settings of the
        quantity; a range of its own (automatic off) is the custom range."""
        before = self.settings_of(self.quantity)
        if (s.decimals, s.scientific) != (before.decimals, before.scientific):
            self.own_figures.add(self.quantity)
        self.settings[self.quantity] = s
        if not s.auto_range:
            self.set_range(drawing.CUSTOM)
        elif self.range_mode == drawing.CUSTOM:
            self.set_range(drawing.AUTO_STAGE)
        self.redraw()

    def act_contour_options(self) -> None:
        dlg = self.contour_dialog()
        if dlg.exec():
            self.apply_contour_settings(dlg.settings)

    # ------------------------------------------------------------ drawing
    def factor(self, quantity: Optional[str] = None) -> float:
        """The units shown in one unit kept, of ``quantity``."""
        if quantity is None and self.drawn_statistic() in ("cv", "yield"):
            return 1.0                       # a ratio (spec 027)
        if (quantity or self.quantity) in PERMEABILITIES:      # spec 037, D19
            return units.permeability_factor(self.session.model)
        unit = qt.get(quantity or self.quantity).unit
        if unit == qt.RATE:
            return units.measure(self.session.model, "acceleration")[0]
        uq = UNIT_Q[unit]
        return 1.0 if uq is None else units.to_user_value(self.session.model, 1.0, uq)

    def unit_text(self, quantity: Optional[str] = None) -> str:
        if quantity is None and self.drawn_statistic() in ("cv", "yield"):
            return tr("dimensionless")
        q = qt.get(quantity or self.quantity)
        if q.id in PERMEABILITIES:                              # spec 037, D19
            return units.permeability_label(self.session.model)
        if q.unit == qt.RATE:
            return units.measure(self.session.model, "acceleration")[1]
        uq = UNIT_Q[q.unit]
        if uq is not None:
            return units.label(self.session.model, uq)
        return OWN_UNIT.get(q.unit) or tr("dimensionless")

    def redraw(self) -> Optional[str]:
        """Ask the field of the quantity in the stage shown, and draw it
        with its legend. The refusal's text, or None."""
        if not self.stages or self.stage_id is None:
            return None
        s = self.settings_of(self.quantity)
        f = self.factor()
        kw = {"quantity": self.quantity, "absolute": self.absolute,
              "range_mode": self.range_mode, "allow_invalid": True, "as_arrays": True,
              **self.where()}
        if self.drawn_statistic() != "base":
            kw.update(statistic=self.statistic, absolute=False)
            if self.statistic == "condition":
                kw["k"] = self.k
            if self._actions["three_sigma"].isChecked():
                kw.update(range_mode="three_sigma")
                kw.pop("low", None), kw.pop("high", None)
        if self.range_mode == drawing.CUSTOM:
            lo, hi = sorted((s.vmin / f, s.vmax / f))
            kw.update(low=lo, high=hi)
        if self.drawn_statistic() == "base":                    # spec 037, D12 and D14
            kw.update(self.by_reference())
            if self._actions["deformed_contours"].isChecked() and self.deformable():
                kw.update(deformed=True, scale=self.deform_scale)
        try:
            got = self.session.call("results_field", **kw)
        except OgrApiError as err:
            return self._said(err)
        self.field = got
        if got.get("scale") is not None:
            self.deform_used = got["scale"]
            self.deform_largest = got["largest_displacement"]
        lo, hi = (v * f for v in got["range"])
        if hi <= lo:                                     # a field of one value
            hi = lo + max(abs(lo) * 0.01, 1e-9)
        s.vmin, s.vmax = (min(lo, hi), max(lo, hi))
        if self.quantity not in self.own_figures:
            s.decimals, s.scientific = legend.figures(s.vmin, s.vmax, s.intervals)
        from ...results import flow as rflow
        # the triangles of the flow are not those of the elements (spec 017)
        from ...results import thermal as rthermal
        key = (got["stage"], got.get("trial"), got["level"], got["quantity"] in rflow.BY_ID,
               got["quantity"] in rthermal.BY_ID, got.get("scale"), got.get("reference"))
        if key not in self._merges:
            self._merges[key] = merging(got["xy"], got["triangles"], got["material"])
        drawn = draw(got["xy"], got["triangles"], got["values"] * f, got["material"], s,
                     self._merges[key])
        k = self._drawn_stage()
        self.view.set_model(self.session.model, k)
        if self._actions["show_yielded"].isChecked():
            self.act_show_yielded(True)
        if self._actions["show_vectors"].isChecked():
            self.act_show_vectors(True)
        if self._actions["deformed_mesh"].isChecked():
            self.act_deformed_mesh(True)
        if self._actions["show_flow"].isChecked():
            self.act_show_flow(True)
        self.view.show_field(drawn, s.opacity)
        self._legend(s)
        self.decided.setHtml(self.decided_html())
        return None

    def decided_parts(self) -> list[tuple[str, list[tuple[str, str]]]]:
        """What decided what is drawn (RF-20, rule 12), by part: the
        results (their state, who wrote them, the engine, how the stage
        shown was solved and, of a stage that did not converge, how far it
        got: spec 007, D11), the mesh (the
        bound B and what the mesher noted, the nodes the engine restrained
        on the axis), what decides the result as it was written with the
        results, and the drawing (its subdivision, its range, its bands)."""
        from ...report import info
        from ..info_window import said
        o = getattr(self, "opened_info", None) or {}
        m = self.session.model
        results = [(tr("State"), tr(STATE_WORD.get(self.state, self.state)))]
        if o.get("other_version"):
            results.append((tr("Written by"), o["other_version"]))
        results.append((tr("Engine"), str(o.get("engine", ""))))
        k = self.stage_tabs.currentIndex()
        if 0 <= k < len(self.stages) and self.stages[k].get("solved"):
            results.append((tr("Solution of the stage"), said(info.solution(self.stages[k]))))
            if self.stages[k].get("regularized"):
                results.append((tr("Regularized path"),
                                said(info.regularized(self.stages[k]["regularized"]))))
            if self.stages[k].get("brittle_repeats"):           # spec 040, D34
                results.append((tr("Increments repeated by the brittle drop"),
                                str(self.stages[k]["brittle_repeats"])))
            if self.stages[k].get("apex_without_dilatancy"):
                results.append((tr("Apex without dilatancy"), said(
                    info.apex_no_dilatancy(self.stages[k]["apex_without_dilatancy"]))))
        if 0 <= k < len(self.stages) and self.stages[k].get("entered_nodes"):
            # spec 012, D2 (rule 12): what the displacement of these nodes means
            results.append((tr("Placed in this stage"), tr(
                "%d nodes: their displacement is that after their placement") %
                self.stages[k]["entered_nodes"]))
        if 0 <= k < len(self.stages) and self.stages[k].get("holding"):
            results.append((tr("Excavation force held"), tr(
                "by %d elements out: part of their force is still on the boundary (spec 012, "
                "D1)") % self.stages[k]["holding"]))
        failed = o.get("failed")
        if failed:
            at = failed.get("stage")
            stage = m.stages[at] if m is not None and at is not None and at < len(m.stages) \
                else None
            name = str((at or 0) + 1) + (f" ({stage.name or stage.id})" if stage is not None
                                         else "")
            results.append((tr("Stage %s: not converged") % name, said(info.not_converged(
                failed["reached"], failed["smallest"], failed["increments"], failed["cuts"]))))
            if failed.get("regularized"):
                results.append((tr("The regularized path"), failed["regularized"]))
        mesh_section, deciding_now = info.decided(m)
        mesh = [(said(a), said(b)) for a, b in mesh_section.rows]
        # the values written with the results; each said in the reader's
        # language when it is one this model also says (always, when valid)
        known = {str(what): what for what, _v in deciding_now.rows}
        whys = {}
        for _w, value in deciding_now.rows:
            for v in (getattr(value, "args", None) or {}).values():
                if isinstance(v, dict) and "text" in v:
                    whys[v["text"]] = v
        deciding = []
        for what, value, why in o.get("deciding", []):
            label = said(known[what]) if what in known else what
            w = whys.get(why)
            from ogr_core.messages import render
            from ...api.messages import FEM_MESSAGES
            why_text = render(FEM_MESSAGES, w["code"], w["args"], w["text"], translate=tr) \
                if w else why
            if isinstance(value, (list, tuple)):
                value = info.listed(value)                 # several numbers, as the report
            deciding.append((label, f"{value} ({why_text})"))
        s = self.settings_of(self.quantity)
        f = self.field or {}
        drawing = [(tr("Subdivision of each element"), str(f.get("level", ""))),
                   (tr("Range"), "%s: %s – %s %s" % (tr(dict(RANGES)[self.range_mode]),
                                                      s.format_value(s.vmin),
                                                      s.format_value(s.vmax), self.unit_text())),
                   (tr("Intervals"), str(s.intervals)),
                   (tr("Palette"), tr(s.palette))]
        return [(tr("The results"), results), (tr("The mesh"), mesh),
                (tr("What decides the result"), deciding), (tr("The drawing"), drawing)]

    def decided_html(self) -> str:
        import html
        out = []
        for title, rows in self.decided_parts():
            out.append(f"<h4>{html.escape(title)}</h4><table>")
            out += [f"<tr><td><b>{html.escape(str(a))}</b></td><td>{html.escape(str(b))}</td></tr>"
                    for a, b in rows]
            out.append("</table>")
        return "".join(out)

    def legend_lines(self) -> list[str]:
        """What the legend says of what is drawn (guide §6, RF-19)."""
        m = self.session.model
        q = qt.get(self.quantity)
        st = self.stages[self.stage_tabs.currentIndex()]
        lines = [f"{tr(q.name(m.analysis))} [{self.unit_text()}]"]
        stat = self.drawn_statistic()
        if stat == "yield":
            lines = [tr("Probability of yielding of each element [dimensionless]")]
        if stat != "base":
            info = self.statistics or {}
            lines.insert(0, tr("%s of the probabilistic analysis: %s, %d samples") % (
                tr(dict(STATISTIC_NAMES)[stat]), tr(METHOD_TEXT.get(info.get("method"), "")),
                int(info.get("computed") or 0)))
            if stat == "condition":
                lines.insert(1, tr("k = %s: the mean plus k standard deviations") %
                             units.number(self.k))
            if self._actions["three_sigma"].isChecked():
                lines.append(tr("Legend fixed to μ ± 3σ"))
        if self.sample is not None:
            lines.insert(0, tr("Sample %d of the probabilistic analysis (kept)") % self.sample)
        if self.absolute and stat == "base":
            lines.append(tr("Absolute value"))
        lines.append(tr(CONVENTION_TEXT[q.convention]))
        trial = None if self.trial is None else next(
            (t for t in (self.ssr or {}).get("trials", ()) if t["trial"] == self.trial), None)
        if trial is not None:
            lines.append(tr("Trial %d of the strength reduction: F = %.6g, stage %s") % (
                trial["trial"], trial["factor"], self.ssr["stage"]))
            if q.kind == qt.DISPLACEMENT:
                lines.append(tr("Displacement from the start of the stage"))
        else:
            lines.append(tr("Stage: %s") % (st["name"] or st["id"]))
        lines.append(tr(SOURCE_TEXT[q.kind]))
        lines.append(tr("Range: %s") % tr(dict(RANGES)[self.range_mode]))
        if self.view.vectors and self.vector_scale:
            lines.append(tr("Vectors: the largest, %s %s, drawn %s times its size") % (
                units.number(units.to_user_value(m, self.largest_vector, UNIT_Q[qt.LENGTH])),
                units.length_label(m), units.number(self.vector_scale)))
        field = self.field or {}
        if field.get("reference"):                              # spec 037, D14
            name = next((s["name"] or s["id"] for s in self.stages
                         if s["id"] == field["reference"]), field["reference"])
            lines.insert(1, tr("Difference with the stage %s: this stage less that one") % name)
        deformed = (field.get("scale") is not None
                    or self.view.deformed_mesh is not None) and self.deform_used is not None
        if deformed:                                            # spec 037, D12
            lines.append(tr("Deformed shape: the displacements drawn %s times (%s); the "
                            "largest, %s %s") % (
                units.number(self.deform_used),
                tr("automatic") if self.deform_scale is None else tr("typed"),
                units.number(units.to_user_value(m, self.deform_largest or 0.0,
                                                 UNIT_Q[qt.LENGTH])),
                units.length_label(m)))
            if self.state == "stale" and (any(j.xfem for j in m.joints)
                                          or any(n.xfem for n in m.joint_networks)):
                lines.append(tr("XFEM joints: with the results of another model the deformed "
                                "shape does not open them (each cut element is drawn whole)"))
        on = [self._actions[key].text() for key in LAYERS if self._actions[key].isChecked()]
        if on:                                                  # spec 040, D29
            lines.append(tr("Also drawn: %s") % ", ".join(on))
        said = STATE_TEXT.get(self.state)
        if said:
            lines.insert(0, tr("NOT VALID: %s") % tr(self.state.capitalize()))
        return lines

    def _relegend(self) -> None:
        if self.stages and self.field is not None:
            self._legend(self.settings_of(self.quantity))

    def _legend(self, s: ContourSettings) -> None:
        self.legend_text.setText("\n".join(self.legend_lines()))
        banded = s.mode in (ContourMode.FILLED, ContourMode.FILLED_LINES, ContourMode.LINES)
        self.legend.configure(s.vmin, s.vmax, s.colour_for, title="",
                              steps=s.intervals, decimals=s.decimals, scientific=s.scientific,
                              bands=s.band_colours() if banded else None,
                              labels=[legend.without_minus_zero(s.format_value(v))
                                      for v in s.levels()] if banded else None)

    # ------------------------------------------------------------ the queries
    def pick(self, kind: str, quantity: Optional[str] = None) -> None:
        """Pick on the canvas the points of a query (a line, a polyline, or
        the point of a history); ``quantity``, of a query of its own (the
        stress on the line; spec 040, D32), None for the one shown."""
        self.picking = {"kind": kind, "points": [], "quantity": quantity}
        self.point_entry.start(True)
        self.statusBar().showMessage(tr(PICK_TEXT[kind]))

    def _text_typed(self, text: str) -> None:
        """What is typed on the canvas while it picks goes to the field."""
        if self.picking is not None and not text.isspace():
            self.point_entry.setFocus()
            self.point_entry.setText(self.point_entry.text() + text)

    def _point_typed(self, x: float, y: float) -> None:
        if self.picking is not None:
            self._clicked(*units.from_user(self.session.model, (x, y)),
                          Qt.MouseButton.LeftButton)

    def _clicked(self, x: float, y: float, button) -> None:
        p = self.picking
        if p is None:
            if button == Qt.MouseButton.RightButton:     # a query's menu (spec 037, D4)
                menu = self.query_menu(x, y)
                if menu is not None:
                    from PySide6.QtGui import QCursor
                    menu.exec(QCursor.pos())
            return
        if p["kind"] == "delete":                         # Query > Delete a Query
            k = self.query_at(x, y)
            if k is None:
                self.statusBar().showMessage(tr("No query within 8 pixels of the click."), 5000)
            else:
                self._pick_ended()
                self.delete_query(k)
            return
        if button == Qt.MouseButton.RightButton:
            if p["kind"] == "polyline" and len(p["points"]) >= 2:
                self._picked()
            return
        p["points"].append((x, y))
        self.point_entry.reference = units.to_user(self.session.model, (x, y))
        if (p["kind"] == "line" and len(p["points"]) == 2) or p["kind"] == "history":
            self._picked()

    def _key(self, key) -> None:
        p = self.picking
        if p is None:
            return
        if key == Qt.Key.Key_Escape:
            self._pick_ended()
            self.statusBar().showMessage(tr("Query cancelled."), 5000)
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and len(p["points"]) >= 2:
            self._picked()

    def _pick_ended(self) -> Optional[dict]:
        """Stop picking; what was picked."""
        p, self.picking = self.picking, None
        self.point_entry.start(False)
        self.view.setFocus()
        return p

    def _picked(self) -> None:
        p = self._pick_ended()
        self.statusBar().clearMessage()
        if p["kind"] == "history":
            self.query_history(*p["points"][0])
            return
        n = self.ask_points()
        if n is not None:
            self.query_line(p["points"], n or None, p.get("quantity"))

    def ask_points(self) -> Optional[int]:
        """How many points along the line (0: at its vertices); None: cancelled."""
        n, ok = QInputDialog.getInt(self, tr("Query"), tr(
            "Points along it (0: at its vertices):"), 50, 0, 100000)
        return n if ok else None

    def _query(self, kind: str, **args):
        """``results_query`` of the quantity in the stage shown, and its
        window; or the refusal's text."""
        args = {"quantity": self.quantity, "kind": kind,
                **{k: v for k, v in args.items() if k != "quantity" or v is not None}}
        if kind != "history":
            args.update(self.where())
            args.update(self.by_reference())                    # spec 037, D14
        try:
            got = self.session.call("results_query", allow_invalid=True, **args)
        except OgrApiError as err:
            return self._said(err)
        from .queries import QueryWindow
        qw = QueryWindow(self, kind, args, got)
        self.query_windows.append(qw)
        qw.show()
        return qw

    def query_line(self, points, n: Optional[int] = None, quantity: Optional[str] = None):
        """Along a line or a polyline: n points, or at its vertices; of
        ``quantity``, or of the one shown."""
        self.last_line = [tuple(map(float, p)) for p in points]
        out = self._query("line", points_xy=[list(map(float, p)) for p in points], n=n,
                          quantity=quantity)
        if not isinstance(out, str):
            drawn = [tuple(p) for p in points]
            self.view.queries.append(drawn)
            out.drawn = drawn                       # its line on the canvas (spec 037, D4)
            self.view.show_field(self.view.drawn, self.view.opacity)
        return out

    def query_boundary(self, boundary: str, n: Optional[int] = None, distance: float = 0.0,
                       side: Optional[str] = None):
        out = self._query("boundary", boundary=boundary, n=n, distance=distance, side=side)
        if not isinstance(out, str):
            self.view.queries.append([(r["x"], r["y"]) for r in out.got["rows"]])
            self.view.show_field(self.view.drawn, self.view.opacity)
        return out

    def query_nodes(self):
        return self._query("nodes")

    def query_history(self, x: float, y: float):
        return self._query("history", x=float(x), y=float(y))

    def volume_loss_dialog(self):
        """The volume loss in the stage shown (spec 040, D33), or None, said,
        with no excavation."""
        from .volume import VolumeLossDialog, excavations
        m = self.session.model
        if not excavations(m):
            self.statusBar().showMessage(tr("The model has no excavation boundary."), 8000)
            return None
        names = {s["id"]: s["name"] or s["id"] for s in self.stages}
        return VolumeLossDialog(
            m, lambda b: self._call_said("volume_loss", boundary=b, stage=self.stage_id,
                                         reference=self.reference, allow_invalid=True),
            names.get(self.stage_id, self.stage_id),
            None if self.reference is None else names.get(self.reference, self.reference), self)

    def act_volume_loss(self) -> None:
        dlg = self.volume_loss_dialog()
        if dlg is not None:
            dlg.exec()

    def boundary_dialog(self):
        from .queries import BoundaryQueryDialog
        return BoundaryQueryDialog(self.session.model, self)

    def act_query_boundary(self) -> None:
        dlg = self.boundary_dialog()
        if dlg.exec():
            self.query_boundary(**dlg.query())

    def act_query_nodes(self) -> None:
        self.query_nodes()

    def act_query_clear(self) -> None:
        self.view.queries = []
        self.view.show_field(self.view.drawn, self.view.opacity)

    # ------------------------------------------------------------ one query (spec 037, D4)
    def query_at(self, x: float, y: float) -> Optional[int]:
        """The index of the query drawn nearest (x, y), within 8 pixels;
        None."""
        import math
        tol = 8.0 / max(self.view.pixels_per_unit(), 1e-12)
        best = None
        for k, points in enumerate(self.view.queries):
            for a, b in zip(points, points[1:]):
                ax, ay = a
                dx, dy = b[0] - ax, b[1] - ay
                length = dx * dx + dy * dy
                s = 0.0 if length == 0 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy)
                                                         / length))
                d = math.hypot(x - ax - s * dx, y - ay - s * dy)
                if d <= tol and (best is None or d < best[0]):
                    best = (d, k)
        return None if best is None else best[1]

    def query_window_of(self, k: int):
        drawn = self.view.queries[k]
        return next((w for w in self.query_windows if getattr(w, "drawn", None) is drawn), None)

    def delete_query(self, k: int) -> None:
        """The query drawn ``k``, off the canvas, and its window closed."""
        w = self.query_window_of(k)
        del self.view.queries[k]
        if w is not None:
            w.close()
            self.query_windows.remove(w)
        self.view.show_field(self.view.drawn, self.view.opacity)
        self.statusBar().showMessage(tr("Query deleted."), 5000)

    def query_menu(self, x: float, y: float):
        """The menu of the query drawn at (x, y): show it, copy its values,
        delete it alone; None if none is there."""
        from PySide6.QtWidgets import QMenu
        k = self.query_at(x, y)
        if k is None:
            return None
        menu = QMenu(self)
        w = self.query_window_of(k)
        show = menu.addAction(tr("Show the Query"))
        show.triggered.connect(lambda: (w.show(), w.raise_()) if w is not None else None)
        copy = menu.addAction(tr("Copy the Query's Values"))
        copy.triggered.connect(lambda: w.copy_values() if w is not None else None)
        for act in (show, copy):
            act.setEnabled(w is not None)
        menu.addSeparator()
        menu.addAction(tr("Delete This Query")).triggered.connect(lambda: self.delete_query(k))
        return menu

    # ------------------------------------------------------------ the cursor
    # ------------------------------------------------- the probabilistic analysis
    def has_dynamic_results(self) -> bool:
        """Whether the results open have a dynamic stage (spec 028)."""
        info = getattr(self, "opened_info", None) or {}
        return any(s.get("dynamic") for s in info.get("stages", ()))

    def _fill_heat(self) -> None:
        """The Heat menu (spec 029, T9): on with a model whose thermal
        analysis is enabled, saying why not."""
        from ogr_ui import disabled_reasons
        m = self.session.model
        disabled_reasons.gate(self._actions["heat_results"], m is not None and m.thermal.enabled,
                              tr("This model has no thermal analysis: Thermal > Thermal "
                                 "Settings in the model, then Compute."))

    def _fill_dynamic(self) -> None:
        """The Dynamic menu (spec 028, T14): on with results of a dynamic
        stage, the histories only with history points, saying why."""
        from ogr_ui import disabled_reasons
        on = self.has_dynamic_results()
        why = tr("These results have no dynamic stage: Analysis > Stages in the model, "
                 "then Compute.")
        points = on and any(s["dynamic"].get("points") for s in self.opened_info["stages"]
                            if s.get("dynamic"))
        disabled_reasons.gate(self._actions["dynamic_solved"], on, why)
        for key in ("dynamic_histories", "export_histories"):
            disabled_reasons.gate(self._actions[key], points, why if not on else tr(
                "These results have no history points: Dynamic > History Points in the model, "
                "then Compute."))

    def act_dynamic_histories(self):
        """The histories and the spectrum of the history points (spec 028,
        T14), in a dialog; None without dynamic results."""
        if not self.has_dynamic_results():
            return None
        from .dynamic import HistoryDialog
        dialog = HistoryDialog(self)
        dialog.show()
        self.query_windows.append(dialog)
        return dialog

    def act_dynamic_solved(self):
        """How the dynamic stages were solved, in a window to read (rule 12);
        None without dynamic results."""
        if not self.has_dynamic_results():
            return None
        from .dynamic import solved_html
        box = QTextBrowser()
        box.setWindowTitle(tr("How the Dynamic Stages Were Solved"))
        box.setHtml(solved_html(self.opened_info, self.session.model))
        box.resize(820, 320)
        box.show()
        self.query_windows.append(box)
        return box

    def act_export_histories(self) -> Optional[str]:
        """The histories as a CSV table; the refusal's text, or None."""
        if not self.has_dynamic_results():
            return None
        path = self.ask_csv_path()
        if not path:
            return None
        from .dynamic import export_histories
        return export_histories(self, path)

    def _fill_statistics(self) -> None:
        """The selector of the statistic (spec 027): on with results that have
        a probabilistic analysis with statistics, off (and the base) without,
        saying why; the summary and the sensitivity plot the same."""
        from ogr_ui import disabled_reasons
        info = self.statistics
        on = bool(info and info.get("stages"))
        why = tr("These results have no probabilistic analysis: Statistics > Probabilistic "
                 "Settings and Statistics > Random Variables, then Compute.")
        if info and not info.get("stages"):
            why = tr("This probabilistic analysis has no statistics of the fields (a "
                     "sensitivity, or samples missing): Statistics > Summary.")
        if not on:
            self.statistic = "base"
        self.statistic_box.blockSignals(True)
        self.statistic_box.setCurrentIndex(max(self.statistic_box.findData(self.statistic), 0))
        self.statistic_box.blockSignals(False)
        self.statistic_box.setEnabled(on and self.trial is None)
        self.statistic_box.setToolTip("" if on else why)
        for key, _t in STATISTIC_NAMES[1:]:
            disabled_reasons.gate(self._actions["statistic_" + key], on, why)
        self._actions["statistic_" + self.statistic].setChecked(True)
        disabled_reasons.gate(self._actions["statistics_summary"], info is not None, tr(
            "These results have no probabilistic analysis: Statistics > Probabilistic "
            "Settings, then Compute."))
        self.k_box.setEnabled(on and self.statistic == "condition")
        self.k_box.setToolTip("" if self.k_box.isEnabled() else tr(
            "k is of the statistic «μ + kσ»."))
        disabled_reasons.gate(self._actions["three_sigma"], on, why)
        for key in ("error_curve", "export_curve", "liner_statistics", "bolt_statistics",
                    "joint_statistics"):
            disabled_reasons.gate(self._actions[key], on, why)
        disabled_reasons.gate(self._actions["export_samples"], info is not None, tr(
            "These results have no probabilistic analysis: Statistics > Probabilistic "
            "Settings, then Compute."))
        self._fill_samples()
        disabled_reasons.gate(self._actions["sensitivity_plot"],
                              bool(info) and info.get("method") == "sensitivity", tr(
                                  "These results have no sensitivity: Statistics > "
                                  "Probabilistic Settings, method Sensitivity, then Compute."))

    def _fill_samples(self) -> None:
        """The selector of the samples kept (D33): the results, then each
        sample kept; disabled with why without them."""
        kept = (self.statistics or {}).get("kept") or []
        self.sample_box.blockSignals(True)
        self.sample_box.clear()
        self.sample_box.addItem(tr("The results (the means)"), None)
        for j in kept:
            self.sample_box.addItem(tr("Sample %d") % j, j)
        if self.sample not in kept:
            self.sample = None
        self.sample_box.setCurrentIndex(max(self.sample_box.findData(self.sample), 0)
                                        if self.sample is not None else 0)
        self.sample_box.blockSignals(False)
        self.sample_box.setEnabled(bool(kept))
        self.sample_box.setToolTip("" if kept else tr(
            "No sample kept: Statistics > Probabilistic Settings, «Keep every sample», then "
            "Compute."))

    def set_sample(self, sample: Optional[int]) -> None:
        self.sample_box.setCurrentIndex(max(self.sample_box.findData(sample), 0)
                                        if sample is not None else 0)

    def _sample_chosen(self, _k: int) -> None:
        self.sample = self.sample_box.currentData()
        self.redraw()

    def set_k(self, k: float) -> None:
        self.k_box.setValue(k)

    def _k_chosen(self, value: float) -> None:
        self.k = float(value)
        if self.statistic == "condition":
            self.redraw()

    def act_three_sigma(self, _on: bool = False) -> None:
        self.redraw()

    def act_error_curve(self):
        """The curve of error of the last line asked (D31); None without one."""
        if not self.last_line:
            self.statusBar().showMessage(tr("Ask a line first: Query > Line..."), 15000)
            return None
        from .statistics import error_curve
        return error_curve(self, self.last_line)

    def act_support_statistics(self, kind: str):
        from .statistics import show_supports
        return show_supports(self, kind)

    def ask_csv_path(self) -> Optional[str]:
        from .. import files
        return files.ask_save(self, tr("Export Table"), "CSV (*.csv)")

    def act_export(self, what: str) -> Optional[str]:
        """A CSV table of the probabilistic analysis (D32): the samples, or
        the curve of error of the last line; the refusal's text, or None."""
        if what == "line" and not self.last_line:
            text = tr("Ask a line first: Query > Line...")
            self.statusBar().showMessage(text, 15000)
            return text
        path = self.ask_csv_path()
        if not path:
            return None
        from .statistics import export
        args = {} if what == "samples" else {
            "quantity": self.quantity, "stage": self.stage_id,
            "points_xy": [list(p) for p in self.last_line], "n": 20}
        said = export(self, what, path, **args)
        if said:
            self.statusBar().showMessage(said, 15000)
        return said

    def drawn_statistic(self) -> str:
        """The statistic drawn: the base with a trial of the strength
        reduction (its trials are of the base) or a sample kept."""
        return self.statistic if self.trial is None and self.sample is None else "base"

    def set_statistic(self, key: str) -> None:
        self.statistic_box.setCurrentIndex(max(self.statistic_box.findData(key), 0))

    def _statistic_chosen(self, _k: int) -> None:
        self.statistic = self.statistic_box.currentData() or "base"
        self._actions["statistic_" + self.statistic].setChecked(True)
        self.k_box.setEnabled(self.statistic == "condition" and self.statistic_box.isEnabled())
        self.redraw()

    def statistic_at(self, x: float, y: float) -> str:
        """The statistic drawn at (x, y), as the status bar says it."""
        try:
            got = self.session.call("statistics_query", quantity=self.quantity,
                                    statistic=self.statistic, x=x, y=y, allow_invalid=True,
                                    stage=self.stage_id, k=self.k)
        except OgrApiError as err:
            return fem_i18n.say(getattr(err, "message", str(err)))
        m = self.session.model
        name = tr(dict(STATISTIC_NAMES)[self.statistic])
        f = self.factor()
        out = []
        for row in got["rows"]:
            if row["value"] is None:
                out.append(f"{name}: " + tr(REASON_TEXT.get(row.get("reason", ""),
                                                           row.get("reason", ""))))
            else:
                out.append(f"{name} = {units.number(row['value'] * f)} {self.unit_text()}")
        ux, uy = units.to_user(m, (x, y))
        return (f"x = {units.number(ux)}, y = {units.number(uy)} {units.length_label(m)}: "
                + "; ".join(out))

    def statistics_summary_html(self, threshold: float = 1.0) -> Optional[str]:
        """The summary of the probabilistic analysis (spec 027, D10, D19), in
        HTML; None without one (said)."""
        from html import escape
        try:
            got = self.session.call("statistics_get", threshold=threshold, allow_invalid=True)
        except OgrApiError as err:
            self._said(err)
            return None
        rows = [(tr("Method"), tr(METHOD_TEXT.get(got["method"], got["method"]))),
                (tr("Samples"), tr("%d of %d computed: %d complete, %d with a stage that did "
                                   "not converge, %d that the program does not take")
                 % (got["computed"], got["planned"], got["counts"]["complete"],
                    got["counts"]["incomplete"], got["counts"]["invalid"]))]
        if got["seed"] is not None:
            rows.append((tr("Seed of the generator"), str(got["seed"])))
        for v in got["variables"]:
            rows.append((tr("Random variable"), f"{v['name']}: {units.number(v['mean'])}"))
        for f_ in got["failed"]:
            rows.append((tr("Sample %d") % f_["sample"], f_["reason"]))
        ssr = got.get("ssr")
        if ssr is not None and got["method"] != "sensitivity":
            mean, std = ssr["mean"], ssr["std"]
            rows.append((tr("Factor of safety"), tr("no factor to combine") if mean is None
                         else tr("mean %s, standard deviation %s (%d samples with a factor)")
                         % (units.number(mean), "-" if std is None else units.number(std),
                            ssr["with_factor"])))
            for key, label in (("pf_normal", "Probability of failure (normal)"),
                               ("pf_fraction", "Probability of failure (fraction)")):
                pf = ssr.get(key)
                if pf is not None and pf["value"] is not None:
                    rows.append((tr(label) + " " + tr("F < %s") % units.number(threshold),
                                 f"{units.number(100 * pf['value'])} % — " + tr(pf["method"])))
            if ssr.get("reliability_index") is not None:
                rows.append((tr("Reliability index β"), units.number(ssr["reliability_index"])))
            hist = ssr.get("histogram") or []
            if hist:
                rows.append((tr("Histogram of the factors"), "; ".join(
                    f"{units.number(c)}: {k}" for c, k in hist if k)))
        body = "".join(f"<tr><td>{escape(a)}</td><td>{escape(b)}</td></tr>" for a, b in rows)
        return f"<table>{body}</table>"

    def act_statistics_summary(self):
        """The summary in its own window, with the threshold asked (1 by
        default, D10); None without a summary."""
        if self.statistics is None:
            return None
        value, ok = QInputDialog.getDouble(self, tr("Probabilistic Summary"),
                                           tr("Threshold of the factor of safety (F < u):"),
                                           1.0, 0.0, 100.0, 3)
        html = self.statistics_summary_html(value if ok else 1.0)
        if html is None:
            return None
        box = QTextBrowser()
        box.setWindowTitle(tr("Probabilistic Summary"))
        box.setHtml(html)
        box.resize(640, 480)
        box.show()
        self.query_windows.append(box)
        return box

    def sensitivity_series(self) -> list:
        """The curves of the sensitivity: [(label, xs, ys)] of the factor of
        each variable (or, without a strength reduction, the largest
        displacement of the last stage, in the units shown)."""
        try:
            got = self.session.call("statistics_get", allow_invalid=True)
        except OgrApiError as err:
            self._said(err)
            return []
        m = self.session.model
        f = units.to_user_value(m, 1.0, UNIT_Q[qt.LENGTH])
        out = []
        for c in got.get("sensitivity") or []:
            if any(v is not None for v in c["factor"]):
                pts = [(x, y) for x, y in zip(c["x"], c["factor"]) if y is not None]
                out.append((c["variable"], [p[0] for p in pts], [p[1] for p in pts]))
            else:
                pts = [(x, ys[-1]) for x, ys in zip(c["x"], c["largest"]) if ys and ys[-1] is not None]
                out.append((c["variable"], [p[0] for p in pts], [p[1] * f for p in pts]))
        return out

    def act_sensitivity_plot(self):
        """The curves of the sensitivity in their own window; None without."""
        series = self.sensitivity_series()
        if not series:
            return None
        from ..charts import show_chart as show_xy_chart
        has_ssr = bool((self.ssr or {}).get("trials"))
        return show_xy_chart(self, tr("Sensitivity Plot"), series,
                             tr("Value of the variable (the model's units)"),
                             tr("Factor of safety F") if has_ssr else
                             tr("Largest displacement of the last stage (%s)")
                             % units.length_label(self.session.model))

    def value_at(self, x: float, y: float) -> str:
        """The value at (x, y) in the stage shown, as the status bar says
        it; the query's, interpolated exactly (D11)."""
        if not self.stages:
            return ""
        if self.drawn_statistic() != "base":
            return self.statistic_at(x, y)
        try:
            got = self.session.call("results_query", quantity=self.quantity, kind="at",
                                    x=x, y=y, allow_invalid=True, **self.where(),
                                    **self.by_reference())
        except OgrApiError as err:
            return fem_i18n.say(getattr(err, "message", str(err)))
        m = self.session.model
        f = self.factor()
        q = qt.get(self.quantity)
        name = tr(q.name(m.analysis))
        out = []
        for row in got["rows"]:
            if row["value"] is None:
                out.append(f"{name}: " + tr(REASON_TEXT.get(row["reason"], row["reason"])))
                continue
            v = abs(row["value"]) if self.absolute else row["value"]
            text = f"{name} = {units.number(v * f)} {self.unit_text()}"
            if row["material"] is not None and q.kind != qt.DISPLACEMENT:
                mat = m.materials[row["material"]]
                text += " (" + tr("material %s") % (mat.name or mat.id) + ")"
            out.append(text)
        ux, uy = units.to_user(m, (x, y))
        return (f"x = {units.number(ux)}, y = {units.number(uy)} {units.length_label(m)}: "
                + "; ".join(out))

    def show_value(self, x: float, y: float) -> None:
        self.value_label.setText(self.value_at(x, y))

    def _said(self, err) -> str:
        text = fem_i18n.say(getattr(err, "message", str(err)))
        hint = getattr(err, "hint", None)
        text += f" {fem_i18n.say(hint)}" if hint else ""
        self.statusBar().showMessage(text, 15000)
        return text
