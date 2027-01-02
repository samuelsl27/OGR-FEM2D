# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The canvas: the model drawn, and moving about it (spec 006, T21; RF-15;
guide §3, §4, §6).

* **y up**, as the model: the view is scaled (1, -1), so a scene point is
  a model point;
* **what is drawn**: every boundary with the colour and line of its kind
  (``KIND_PENS``, the same in the canvas, the legend and the help), the
  regions filled with their material's colour, an excavated region of the
  stage shown left empty and dashed, a region still without its material
  left empty, and the mesh as ONE item that draws every edge at once (case
  005 has 28 066 T6: an item each would not be fluid, D15);
* **moving about**: the wheel zooms about the cursor, the middle button
  pans, ``zoom_all`` fits the model; the grid follows the zoom
  (``ogr_core.numbers.nice_step``, as Slip2D's) and is drawn with the theme's
  colours; the cursor's model coordinates go to the status bar;
* the pens are cosmetic: a line is as thick on screen at any zoom.

The view draws the session's model again when the session says it changed
(``refresh``); the stage shown is the one edited (RF-15), chosen in the tabs
under it.

Author: Samuel Sáez López
"""
from __future__ import annotations

import dataclasses
import math

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QGraphicsEllipseItem, QGraphicsItem, QGraphicsLineItem,
                               QGraphicsPathItem,
                               QGraphicsScene, QGraphicsSimpleTextItem, QGraphicsView)

from ogr_core.numbers import nice_step
from ogr_ui.i18n import tr
from ogr_ui.themes import current_theme, theme_color

from ...engine import topology as tp
from ...model import model as md
from .. import display as dsp
from .. import units
from . import marks, paths

#: kind -> (colour in the light theme, in the dark one, dashed)
KIND_PENS = {
    md.EXTERNAL: ("#2c2c2c", "#e0e0e0", False),
    md.MATERIAL: ("#8b4513", "#d2915a", False),
    md.EXCAVATION: ("#b03a2e", "#ff7b6e", False),
    md.STAGE: ("#2e6fb0", "#7fb2ea", True),
    md.JOINT: ("#7a3db8", "#c39bea", False),
    md.TENSION_CRACK: ("#dc143c", "#ff6f8a", True),
}
#: the arrow of the seismic coefficients of the stage (spec 020, D17)
SEISMIC_PEN = ("#6a1b9a", "#ce93d8")
MESH_PEN = ("#8a9399", "#6b7378")
#: a mesh of another geometry (spec 004, RF-11): kept, and drawn so that it is not taken
#: for the model's (P10: the reference program deleted it)
MESH_STALE_PEN = ("#c08a2b", "#d9a54a")
#: the conditions (light, dark), the default restraint of the external, the loads
CONDITION_PEN = ("#2e7d32", "#81c784")
DEFAULT_PEN = ("#9e9e9e", "#757575")
LOAD_PEN = ("#c62828", "#ef9a9a")
#: the size of a condition's mark, in pixels
MARK_PX = 7.0
#: the nodes the boundaries will have (Mesh > Discretize)
DISCRETIZATION_PEN = ("#1f78b4", "#7fb8e6")
#: the field stress's block, surface and strata (light, dark)
FIELD_PEN = ("#6a3d9a", "#c3a5e6")
#: the areas of the strength reduction (spec 009, D12; light, dark): of search, of exclusion
SSR_AREA_PENS = {md.SSR_SEARCH: ("#00838f", "#4dd0e1"), md.SSR_EXCLUSION: ("#ad1457", "#f48fb1")}
#: the water surfaces (spec 010; light, dark): a water table, a piezometric line
WATER_PENS = {md.WATER_TABLE: ("#1565c0", "#64b5f6"), md.PIEZOMETRIC: ("#00897b", "#4db6ac")}
#: the size of the water symbol (an inverted triangle), in pixels
WATER_MARK_PX = 7.0
#: the flow (spec 017; light, dark): its conditions and the discharge sections
FLOW_PEN = ("#0277bd", "#4fc3f7")
#: the dynamic analysis (spec 028, T13): its boundaries and loads, and its history points
DYNAMIC_PEN = ("#e65100", "#ffb74d")
HISTORY_PEN = ("#4e342e", "#bcaaa4")
SECTION_PEN = ("#2e7d32", "#a5d6a7")
#: the heat (spec 029, T8; light, dark): its conditions and the heat transfer sections
THERMAL_PEN = ("#b71c1c", "#ff8a80")
REGION_ALPHA = 0.55
ZOOM_STEP = 1.15
#: what the canvas shows of a model with nothing drawn yet, in metres
EMPTY_EXTENT = (-10.0, -10.0, 60.0, 40.0)


def kind_pen(kind: str, width: float = 2.0) -> QPen:
    light, dark, dashed = KIND_PENS[kind]
    pen = QPen(QColor(dark if current_theme() == "dark" else light), width)
    pen.setCosmetic(True)
    if dashed:
        pen.setStyle(Qt.PenStyle.DashLine)
    return pen


def _path(points, closed: bool) -> QPainterPath:
    path = QPainterPath()
    if not points:
        return path
    path.moveTo(QPointF(*points[0]))
    for p in points[1:]:
        path.lineTo(QPointF(*p))
    if closed:
        path.closeSubpath()
    return path


class MeshItem(QGraphicsItem):
    """Every edge of the mesh in one path, drawn at once; ``sides``, others
    that are not of two nodes of it (the parts an XFEM joint cuts an element
    into, on the deformed shape: spec 040, D38)."""

    def __init__(self, mesh: md.StoredMesh, stale: bool = False, sides=()):
        super().__init__()
        self.stale = stale
        nodes = mesh.nodes
        seen = set()
        self._path = QPainterPath()
        for e in mesh.elements:
            # the polygon of corners and mid-side nodes, of any kind (spec 021)
            ring = tp.ring(e)
            for k in range(len(ring)):
                a, b = ring[k], ring[(k + 1) % len(ring)]
                key = (a, b) if a < b else (b, a)
                if key in seen:
                    continue
                seen.add(key)
                self._path.moveTo(QPointF(*nodes[a]))
                self._path.lineTo(QPointF(*nodes[b]))
        for a, b in sides:
            self._path.moveTo(QPointF(*a))
            self._path.lineTo(QPointF(*b))
        self.edges = len(seen) + len(sides)
        self._rect = self._path.boundingRect()
        light, dark = MESH_STALE_PEN if stale else MESH_PEN
        self._pen = QPen(QColor(dark if current_theme() == "dark" else light), 0.0)
        self._pen.setCosmetic(True)
        if stale:
            self._pen.setStyle(Qt.PenStyle.DashLine)
        self.setZValue(1)
        self.setCacheMode(QGraphicsItem.CacheMode.DeviceCoordinateCache)

    def boundingRect(self) -> QRectF:  # noqa: N802 - Qt's name
        return self._rect

    def paint(self, painter: QPainter, option, widget=None) -> None:
        painter.setPen(self._pen)
        painter.drawPath(self._path)


#: the numbers of the nodes and of the elements (D15)
NODE_NUMBER_PEN, ELEMENT_NUMBER_PEN = "#1565c0", "#6d4c41"


class NumbersItem(QGraphicsItem):
    """Labels at model points, of a fixed size on screen: each is drawn in
    the device's coordinates, so the view's flip of y does not turn them
    upside down."""

    def __init__(self, labels, tone=lambda c: c):
        super().__init__()
        self.labels = [(p, text, tone(QColor(colour))) for p, text, colour in labels]
        xs = [p[0] for p, _t, _c in self.labels]
        ys = [p[1] for p, _t, _c in self.labels]
        self._rect = QRectF(min(xs), min(ys), max(max(xs) - min(xs), 1e-9),
                            max(max(ys) - min(ys), 1e-9))
        self.setZValue(15)

    def boundingRect(self) -> QRectF:  # noqa: N802 - Qt's name
        return self._rect.adjusted(-1e3, -1e3, 1e3, 1e3) if self._rect.width() < 1e-6 \
            else self._rect.adjusted(-0.1 * self._rect.width(), -0.1 * self._rect.height(),
                                     0.1 * self._rect.width(), 0.1 * self._rect.height())

    def paint(self, painter: QPainter, option, widget=None) -> None:
        to_device = painter.transform()
        painter.save()
        painter.resetTransform()
        font = painter.font()
        font.setPointSizeF(7.5)
        painter.setFont(font)
        for (x, y), text, colour in self.labels:
            q = to_device.map(QPointF(x, y))
            painter.setPen(colour)
            painter.drawText(QPointF(q.x() + 2, q.y() - 2), text)
        painter.restore()


class ModelView(QGraphicsView):
    """The canvas of a model (see the module's notes)."""

    #: the cursor's model coordinates
    cursor_moved = Signal(float, float)
    #: a left or right click, at its model coordinates
    clicked = Signal(float, float, object)
    #: a key pressed on the canvas (the tools take Esc, Enter, Backspace)
    key_pressed = Signal(object)
    #: a character typed on the canvas that is no key of the tools (spec 040, D23)
    text_typed = Signal(str)
    #: the left button let go, at its model coordinates (spec 037, D9, D11:
    #: the end of a drag, a window of selection or a vertex dragged)
    released = Signal(float, float)
    #: two points measured (spec 037, D16): x0, y0, x1, y1
    measured = Signal(float, float, float, float)
    #: the mode of navigating or measuring changed (its name, or None)
    nav_changed = Signal(object)
    #: the points of an annotation placed (spec 037, D17): its kind and its points
    annotated = Signal(str, object)
    #: a point clicked in the mode of picking (an annotation to edit or delete)
    picked = Signal(float, float)

    #: the modes of navigating and measuring (spec 037, D16), the view's own:
    #: a window to zoom to, the left button panning, two clicks measured
    ZOOM_WINDOW, PAN, MEASURE = "zoom_window", "pan", "measure"
    #: placing an annotation: its points clicked (spec 037, D17)
    ANNOTATE = "annotate"
    #: one click picks a point (``picked``), and the mode ends
    PICK = "pick"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setScene(QGraphicsScene(self))
        self.scale(1.0, -1.0)
        self.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.NoAnchor)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.SmartViewportUpdate)
        self.setMouseTracking(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.show_grid = True
        self.show_mesh = True
        #: the rulers along the top and the left of the canvas (spec 037, D7)
        self.show_ruler = False
        #: the boundaries selected, drawn over the model (spec 037, D9)
        self.selected: tuple = ()
        self.selection_items: list = []
        #: the window of selection being dragged, and the vertex being dragged
        self.band_item = None
        self.drag_item = None
        self.hover_item = None
        self.copy_items: list = []
        self.stage = 0
        self.model: md.Model | None = None
        self.boundary_items: dict[str, QGraphicsPathItem] = {}
        self.region_items: list[QGraphicsPathItem] = []
        self.mesh_item: MeshItem | None = None
        self.axis_item: QGraphicsLineItem | None = None
        self.field_item: QGraphicsPathItem | None = None
        self.discretization_item: QGraphicsPathItem | None = None
        self.condition_items: list[QGraphicsPathItem] = []
        self.load_items: list[QGraphicsPathItem] = []
        #: the water surfaces drawn (spec 010), by id
        self.water_items: dict[str, QGraphicsPathItem] = {}
        self.water_labels: dict = {}
        self.ponded_items: list[QGraphicsPathItem] = []
        #: whether the model's mesh is of another geometry (the window says)
        self.mesh_stale = False
        #: the units shown in one metre (``gui.units``): the grid is round in them
        self.length_factor = 1.0
        self._pan_from = None
        #: what is drawn and how (spec 037, D15), the preferences' (``gui.display``)
        self.display = dsp.DisplayOptions()
        self.number_items: list = []
        #: the mode of navigating or measuring, and its first point
        self.nav_mode = None
        self._nav_from = None
        #: the annotation being placed: its kind and the points clicked
        self.annotate_kind = None
        self._annotate_points: list = []
        self.annotation_items: list = []
        self.setBackgroundBrush(QBrush(QColor(theme_color("canvas_bg"))))

    # ------------------------------------------------------------ drawing
    def set_model(self, m: md.Model | None, stage: int | None = None) -> None:
        """Draw ``m`` (its stage ``stage``, or the one shown). A model seen
        for the first time is fitted; one with nothing drawn yet shows
        ``EMPTY_EXTENT``, so that the grid and the snap are of a size an
        engineer draws at (at one pixel per metre the grid was of 50 m, and
        every click went to its nearest node)."""
        first = m is not None and (self.model is None or not self.model.boundaries)
        self.model = m
        if stage is not None:
            self.stage = stage
        if m is not None:
            self.stage = min(self.stage, len(m.stages) - 1)
        self._draw()
        if first:
            if m.boundaries:
                self.zoom_all()
            else:
                self.show_extent(*EMPTY_EXTENT)

    # ------------------------------------------------------------ selection (spec 037)
    #: on the light canvas and on the dark one: 3.3 and 6.6 to 1 (spec 040, D40; the
    #: guide, «enough contrast»: 3 to 1 for what is not text, WCAG 2.1, 1.4.11)
    SELECTION_COLOURS = ("#d46f00", "#f08c00")
    #: a boundary that divides nothing yet: the ids are put by the window (spec 040, D8)
    LOOSE_COLOUR = "#c92a2a"
    loose: tuple = ()

    def selection_colour(self) -> QColor:
        return QColor(self.SELECTION_COLOURS[1 if current_theme() == "dark" else 0])

    def set_selection(self, ids) -> None:
        """Draw the boundaries ``ids`` as selected (over the model)."""
        self.selected = tuple(ids)
        scene = self.scene()
        for item in self.selection_items:
            if item.scene() is scene:
                scene.removeItem(item)
        self.selection_items = []
        if self.model is None:
            return
        pen = QPen(self.selection_colour(), 4.0)
        pen.setCosmetic(True)
        for b in self.model.boundaries:
            if b.id in self.selected:
                item = QGraphicsPathItem(_path(paths.boundary_line(b), False))
                item.setPen(pen)
                item.setZValue(20)
                scene.addItem(item)
                self.selection_items.append(item)

    def show_band(self, corner, other) -> None:
        """The window of selection from ``corner`` to ``other`` (None: off)."""
        scene = self.scene()
        if self.band_item is not None and self.band_item.scene() is scene:
            scene.removeItem(self.band_item)
        self.band_item = None
        if other is None:
            return
        from PySide6.QtWidgets import QGraphicsRectItem
        r = QRectF(QPointF(*corner), QPointF(*other)).normalized()
        item = QGraphicsRectItem(r)
        pen = QPen(self.selection_colour(), 1.0, Qt.PenStyle.DashLine)
        pen.setCosmetic(True)
        item.setPen(pen)
        item.setZValue(21)
        scene.addItem(item)
        self.band_item = item

    HOVER_COLOUR = "#1c7ed6"

    def show_hover(self, line=None, vertex=None) -> None:
        """What a click would pick (spec 040, D24): the points of a segment
        (or of a whole boundary) drawn thick, or a ring at a vertex; off
        without either."""
        scene = self.scene()
        if self.hover_item is not None and self.hover_item.scene() is scene:
            scene.removeItem(self.hover_item)
        self.hover_item = None
        if line is None and vertex is None:
            return
        pen = QPen(QColor(self.HOVER_COLOUR), 4.0 if vertex is None else 2.0)
        pen.setCosmetic(True)
        if vertex is None:
            item = QGraphicsPathItem(_path(line, False))
        else:
            r = 6.0 / (self.pixels_per_unit() or 1.0)
            path = QPainterPath()
            path.addEllipse(QPointF(*vertex), r, r)
            item = QGraphicsPathItem(path)
        item.setPen(pen)
        item.setZValue(22)
        scene.addItem(item)
        self.hover_item = item

    def show_drag(self, start, end) -> None:
        """A dashed line from a dragged vertex to where it goes (None: off)."""
        scene = self.scene()
        if self.drag_item is not None and self.drag_item.scene() is scene:
            scene.removeItem(self.drag_item)
        self.drag_item = None
        if end is None:
            return
        item = QGraphicsLineItem(start[0], start[1], end[0], end[1])
        pen = QPen(self.selection_colour(), 2.0, Qt.PenStyle.DashLine)
        pen.setCosmetic(True)
        item.setPen(pen)
        item.setZValue(21)
        scene.addItem(item)
        self.drag_item = item

    def show_extent(self, x0: float, y0: float, x1: float, y1: float) -> None:
        """Fit the rectangle (x0, y0)-(x1, y1) in the view."""
        self.fitInView(QRectF(x0, y0, x1 - x0, y1 - y0), Qt.AspectRatioMode.KeepAspectRatio)

    def set_stage(self, stage: int) -> None:
        self.stage = stage
        self._draw()

    def _draw(self) -> None:
        scene = self.scene()
        scene.clear()
        self.boundary_items, self.region_items, self.mesh_item = {}, [], None
        self.axis_item = None
        self.field_item = None
        self.discretization_item = None
        self.condition_items, self.load_items = [], []
        self.flow_items = []
        self.dynamic_items = []
        self.liner_items = []
        self.bolt_items = []
        self.ssr_area_items = {}
        self.seismic_item = None
        self.water_items, self.water_labels, self.ponded_items = {}, {}, []
        self.selection_items, self.band_item, self.drag_item = [], None, None
        self.hover_item = None
        self.annotation_items = []
        m = self.model
        if m is None:
            return
        colours = {mat.id: mat.color for mat in m.materials}
        for r in paths.region_shapes(m, self.stage):
            path = _path(r.outline, True)
            for h in r.holes:
                path.addPath(_path(h, True))
            path.setFillRule(Qt.FillRule.OddEvenFill)
            item = QGraphicsPathItem(path)
            item.setPen(QPen(Qt.PenStyle.NoPen))
            if r.material is not None and not r.excavated:
                c = QColor(colours.get(r.material, "#cccccc"))
                c.setAlphaF(REGION_ALPHA)
                item.setBrush(QBrush(self.tone(c)))
            else:
                item.setBrush(QBrush(Qt.BrushStyle.NoBrush))
            item.setData(0, ("region", r.assignment, r.material, r.excavated))
            item.setZValue(0)
            scene.addItem(item)
            self.region_items.append(item)
        if self.show_mesh and m.mesh is not None:
            self.mesh_item = MeshItem(m.mesh, stale=self.mesh_stale)
            scene.addItem(self.mesh_item)
            self._draw_copies()
        for b in m.boundaries:
            item = QGraphicsPathItem(_path(paths.boundary_line(b), False))
            pen = kind_pen(b.kind)
            pen.setColor(self.tone(pen.color()))
            if b.id in self.loose:                 # it divides nothing yet (spec 040, D8)
                pen.setStyle(Qt.PenStyle.DashLine)
                pen.setColor(self.tone(QColor(self.LOOSE_COLOUR)))
                item.setToolTip(tr("This boundary does not divide a region yet: its ends have to "
                                   "meet another boundary."))
            item.setPen(pen)
            item.setData(0, ("boundary", b.id))
            item.setZValue(2)
            scene.addItem(item)
            self.boundary_items[b.id] = item
        box = paths.bounds(m)
        if box is not None:
            x0, y0, x1, y1 = box
            w, h = max(x1 - x0, 1e-9), max(y1 - y0, 1e-9)
            scene.setSceneRect(QRectF(x0 - 10 * w, y0 - 10 * h, 21 * w, 21 * h))
        if m.analysis == md.AXISYMMETRIC:
            self._draw_axis(box)
        d = self.display
        if d.field:
            self._draw_field()
        if d.supports:
            self._draw_liners()
            self._draw_bolts()
        if d.joints:
            self._draw_joints()
        if d.conditions:
            self._draw_conditions()
        if d.loads:
            self._draw_loads()
        self._draw_ssr_areas()
        if d.water:
            self._draw_water()
        self._draw_flow()
        self._draw_thermal()
        self._draw_dynamic()
        self._draw_seismic(box)
        self._draw_numbers()
        if d.annotations:
            self._draw_annotations()
        if self.selected:
            self.set_selection(self.selected)

    # ------------------------------------------------------------ display options (spec 037, D15)
    def tone(self, colour: QColor) -> QColor:
        """``colour``, in grey when the grey scale is on."""
        return dsp.grey(colour) if self.display.grayscale else colour

    def set_display(self, options: dsp.DisplayOptions) -> None:
        self.display = options
        self._draw()

    def _draw_annotations(self) -> None:
        from .annotations import annotation_items
        for k, a in enumerate(self.model.annotations):
            for item in annotation_items(self.model, a, self.tone):
                item.setData(0, ("annotation", k))
                self.scene().addItem(item)
                self.annotation_items.append(item)

    def _draw_numbers(self) -> None:
        """The numbers of the nodes and of the elements of the mesh (from 1,
        as the tables say them), each a label of a fixed size on screen."""
        self.number_items = []
        m = self.model
        if m is None or m.mesh is None:
            return
        mesh = m.mesh
        labels = []
        if self.display.node_numbers:
            labels += [(p, str(k + 1), NODE_NUMBER_PEN) for k, p in enumerate(mesh.nodes)]
        if self.display.element_numbers:
            for k, e in enumerate(mesh.elements):
                corners = [mesh.nodes[i] for i in tp.ring(e)]
                c = (sum(p[0] for p in corners) / len(corners),
                     sum(p[1] for p in corners) / len(corners))
                labels.append((c, str(k + 1), ELEMENT_NUMBER_PEN))
        if labels:
            item = NumbersItem(labels, self.tone)
            self.scene().addItem(item)
            self.number_items.append(item)

    def _draw_seismic(self, box) -> None:
        """The arrow of kh and kv of the stage shown (spec 020, D17), over
        the top right corner of the model, along (kh, kv), with its values."""
        if box is None or not (0 <= self.stage < len(self.model.stages)):
            return
        s = self.model.stages[self.stage]
        if not (s.kh or s.kv):
            return
        x0, y0, x1, y1 = box
        size = max(x1 - x0, y1 - y0, 1e-9)
        n = (s.kh * s.kh + s.kv * s.kv) ** 0.5
        ux, uy = s.kh / n, s.kv / n
        length = 0.08 * size
        tail = (x1 - 0.06 * size, y1 + 0.08 * size)
        tip = (tail[0] + length * ux, tail[1] + length * uy)
        path = QPainterPath()
        path.moveTo(QPointF(*tail))
        path.lineTo(QPointF(*tip))
        h = 0.25 * length
        for side in (1.0, -1.0):
            path.moveTo(QPointF(tip[0] - h * ux - side * 0.5 * h * uy,
                                tip[1] - h * uy + side * 0.5 * h * ux))
            path.lineTo(QPointF(*tip))
        item = QGraphicsPathItem(path)
        item.setPen(self._pen(SEISMIC_PEN))
        item.setData(0, ("seismic", (s.kh, s.kv)))
        item.setZValue(6)
        self.scene().addItem(item)
        self.seismic_item = item

    def _draw_flow(self) -> None:
        """The flow (spec 017): every condition acting in the stage, a thick
        light line along its span or a diamond at its vertex, with its kind
        and its value; the discharge sections, a green polyline with a tick
        at its start, their name at the start. They do not enter the mesh."""
        self.flow_items = []
        m, k = self.model, self.stage or 0
        conditions = m.flow_conditions if getattr(self, "flow_conditions_shown", True) else ()
        names = {md.TOTAL_HEAD: "H", md.PRESSURE_HEAD: "hp", md.ZERO_PRESSURE: "P=0",
                 md.NODAL_FLOW: "Q", md.INFILTRATION: "q", md.UNKNOWN: "P=0|Q=0"}
        measures = {md.TOTAL_HEAD: "length", md.PRESSURE_HEAD: "length",
                    md.NODAL_FLOW: "flow", md.INFILTRATION: "permeability"}
        pen = self._pen(FLOW_PEN, 5.0)
        colour = QColor(pen.color())
        colour.setAlphaF(0.55)
        pen.setColor(colour)
        for i, c in enumerate(conditions):
            if k >= len(c.active) or not c.active[k]:
                continue
            text = names.get(c.kind, c.kind)
            if c.values:
                factor, unit = units.measure(m, measures[c.kind])       # spec 040, D4
                text += f"={units.number(c.values[k] * factor)} {unit}"
            if c.span is not None:
                b = m.boundary(c.span.boundary)
                segs = (md.span_indices(b, c.span) or []) if b is not None else []
                if not segs:
                    continue
                pts = [b.segment(j)[0] for j in segs] + [b.segment(segs[-1])[1]]
                item = QGraphicsPathItem(_path(pts, False))
                item.setPen(pen)
                at = pts[len(pts) // 2] if len(pts) > 2 else (
                    0.5 * (pts[0][0] + pts[1][0]), 0.5 * (pts[0][1] + pts[1][1]))
            else:
                diamond = QPainterPath()
                s = MARK_PX
                diamond.moveTo(0.0, -s)
                diamond.lineTo(s, 0.0)
                diamond.lineTo(0.0, s)
                diamond.lineTo(-s, 0.0)
                diamond.closeSubpath()
                item = QGraphicsPathItem(diamond)
                item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations)
                item.setPos(QPointF(*c.vertex))
                item.setPen(self._pen(FLOW_PEN, 2.0))
                at = c.vertex
            item.setData(0, ("flow_condition", i, c.kind))
            item.setToolTip(tr("Flow condition %d: %s") % (i, text)
                            + (" — " + tr("Seepage face: the head may not rise above the "
                                          "elevation") if c.seepage_face else ""))
            item.setZValue(5)
            self.scene().addItem(item)
            label = QGraphicsSimpleTextItem(text)
            label.setBrush(QBrush(self._pen(FLOW_PEN).color()))
            label.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations, True)
            label.setPos(*at)
            label.setZValue(5)
            self.scene().addItem(label)
            self.flow_items.append((item, label))
        for i, d in enumerate(m.discharge_sections):
            pen = self._pen(SECTION_PEN, 2.0)
            item = QGraphicsPathItem(_path(d.vertices, False))
            item.setPen(pen)
            item.setData(0, ("discharge_section", i))
            item.setToolTip(tr("Discharge section %s: the flux across it is positive to its "
                               "left") % (d.name or i))
            item.setZValue(4)
            self.scene().addItem(item)
            label = QGraphicsSimpleTextItem(d.name or str(i + 1))
            label.setBrush(QBrush(pen.color()))
            label.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations, True)
            label.setPos(*d.vertices[0])
            label.setZValue(4)
            self.scene().addItem(label)
            self.flow_items.append((item, label))

    def _draw_thermal(self) -> None:
        """The heat (spec 029, T8): every thermal condition acting in the
        stage, a thick light red line along its span or a diamond at its
        vertex, with its kind and its value; the heat transfer sections, a
        red polyline with their name at the start."""
        from ..dialogs.thermal import SHORT
        self.thermal_items = []
        m, k = self.model, self.stage or 0
        pen = self._pen(THERMAL_PEN, 5.0)
        colour = QColor(pen.color())
        colour.setAlphaF(0.5)
        pen.setColor(colour)
        for i, c in enumerate(m.thermal_conditions):
            if k >= len(c.active) or not c.active[k]:
                continue
            text = f"{SHORT.get(c.kind, c.kind)}={c.values[k]:g}" + (
                f" → {c.end_values[k]:g}" if c.end_values else "") + (    # spec 041, D9
                f" ({c.function})" if c.function else "")
            if c.span is not None:
                b = m.boundary(c.span.boundary)
                segs = (md.span_indices(b, c.span) or []) if b is not None else []
                if not segs:
                    continue
                pts = [b.segment(j)[0] for j in segs] + [b.segment(segs[-1])[1]]
                item = QGraphicsPathItem(_path(pts, False))
                item.setPen(pen)
                at = pts[len(pts) // 2] if len(pts) > 2 else (
                    0.5 * (pts[0][0] + pts[1][0]), 0.5 * (pts[0][1] + pts[1][1]))
            else:
                diamond = QPainterPath()
                s = MARK_PX
                diamond.moveTo(0.0, -s)
                diamond.lineTo(s, 0.0)
                diamond.lineTo(0.0, s)
                diamond.lineTo(-s, 0.0)
                diamond.closeSubpath()
                item = QGraphicsPathItem(diamond)
                item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations)
                item.setPos(QPointF(*c.vertex))
                item.setPen(self._pen(THERMAL_PEN, 2.0))
                at = c.vertex
            item.setData(0, ("thermal_condition", i, c.kind))
            item.setToolTip(tr("Thermal condition %d: %s") % (i, text))
            item.setZValue(5)
            self.scene().addItem(item)
            label = QGraphicsSimpleTextItem(text)
            label.setBrush(QBrush(self._pen(THERMAL_PEN).color()))
            label.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations, True)
            label.setPos(*at)
            label.setZValue(5)
            self.scene().addItem(label)
            self.thermal_items.append((item, label))
        for i, d in enumerate(m.heat_sections):
            item = QGraphicsPathItem(_path(d.vertices, False))
            item.setPen(self._pen(THERMAL_PEN, 2.0))
            item.setData(0, ("heat_section", i))
            item.setToolTip(tr("Heat transfer section %s: the heat across it is positive to its "
                               "left") % (d.name or i))
            item.setZValue(4)
            self.scene().addItem(item)
            label = QGraphicsSimpleTextItem(d.name or str(i + 1))
            label.setBrush(QBrush(self._pen(THERMAL_PEN).color()))
            label.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations, True)
            label.setPos(*d.vertices[0])
            label.setZValue(4)
            self.scene().addItem(label)

    def _draw_dynamic(self) -> None:
        """The dynamic analysis (spec 028, T13): in a dynamic stage, every
        boundary and load acting in it, a dashed orange line along its
        stretch or a square at its vertex, with its kind (abs, ff, tied,
        u(t), a(t)...); the history points, a cross with their name, in
        every stage."""
        self.dynamic_items = []
        s = MARK_PX
        for mk in marks.dynamic_marks(self.model, self.stage or 0):
            point = mk.what == "point"
            if len(mk.line) > 1:
                pen = self._pen(DYNAMIC_PEN, 3.0)
                pen.setStyle(Qt.PenStyle.DashLine)
                item = QGraphicsPathItem(_path(list(mk.line), False))
                item.setPen(pen)
                at = mk.line[len(mk.line) // 2]
            else:
                shape = QPainterPath()
                if point:
                    shape.moveTo(-s, -s)
                    shape.lineTo(s, s)
                    shape.moveTo(-s, s)
                    shape.lineTo(s, -s)
                else:
                    shape.addRect(QRectF(-s / 2, -s / 2, s, s))
                item = QGraphicsPathItem(shape)
                item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations)
                item.setPos(QPointF(*mk.line[0]))
                item.setPen(self._pen(HISTORY_PEN if point else DYNAMIC_PEN, 2.0))
                at = mk.line[0]
            item.setData(0, ("dynamic_" + mk.what, mk.index, mk.kind))
            item.setToolTip((tr("History point %s") if point else
                             tr("Dynamic boundary %s") if mk.what == "boundary" else
                             tr("Dynamic load %s")) % mk.text)
            item.setZValue(5)
            self.scene().addItem(item)
            label = QGraphicsSimpleTextItem(mk.text)
            label.setBrush(QBrush(self._pen(HISTORY_PEN if point else DYNAMIC_PEN).color()))
            label.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations, True)
            label.setPos(*at)
            label.setZValue(5)
            self.scene().addItem(label)
            self.dynamic_items.append((item, label))

    def _draw_water(self) -> None:
        """The water surfaces (spec 010): a line in the colour of its kind
        (a piezometric line dashed), with the water symbol, an inverted
        triangle with its tip on the middle of its first side, and its id at
        its first vertex; the water ponded over the ground under a water
        table (``paths.ponded_regions``), filled light. They are not
        boundaries: they do not enter the mesh."""
        for poly in paths.ponded_regions(self.model):
            pond = QGraphicsPathItem(_path(poly, True))
            colour = QColor(WATER_PENS[md.WATER_TABLE][1 if current_theme() == "dark" else 0])
            colour.setAlphaF(0.18)
            pond.setBrush(QBrush(colour))
            pond.setPen(QPen(Qt.PenStyle.NoPen))
            pond.setData(0, ("ponded",))
            pond.setToolTip(tr("Ponded water: a normal pressure on the ground under it"))
            pond.setZValue(1)
            self.scene().addItem(pond)
            self.ponded_items.append(pond)
        for s in self.model.water_surfaces:
            pen = self._pen(WATER_PENS.get(s.kind, WATER_PENS[md.WATER_TABLE]), 2.0)
            if s.kind == md.PIEZOMETRIC:
                pen.setStyle(Qt.PenStyle.DashLine)
            item = QGraphicsPathItem(_path(s.vertices, False))
            item.setPen(pen)
            item.setData(0, ("water", s.id, s.kind))
            users = [x.id for x in self.model.materials if s.id in x.water_surfaces]
            item.setToolTip((tr("Water table %s") if s.kind == md.WATER_TABLE
                             else tr("Piezometric line %s")) % (s.name or s.id)
                            + "\n" + (tr("Used by: %s") % ", ".join(users) if users
                                      else tr("No material uses it.")))
            item.setZValue(4)
            self.scene().addItem(item)
            a, b = s.vertices[0], s.vertices[1]
            mark = QPainterPath()
            k = WATER_MARK_PX
            mark.moveTo(-k, -k)              # in pixels, y down: the base above the tip
            mark.lineTo(k, -k)
            mark.lineTo(0.0, 0.0)
            mark.closeSubpath()
            symbol = QGraphicsPathItem(mark)
            symbol.setPen(pen)
            symbol.setFlag(QGraphicsPathItem.GraphicsItemFlag.ItemIgnoresTransformations, True)
            symbol.setPos(0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]))
            symbol.setZValue(4)
            self.scene().addItem(symbol)
            label = QGraphicsSimpleTextItem(s.name or s.id)
            label.setBrush(QBrush(pen.color()))
            label.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations, True)
            label.setPos(*s.vertices[0])
            label.setZValue(4)
            self.scene().addItem(label)
            self.water_items[s.id] = item
            self.water_labels[s.id] = (symbol, label)

    def _draw_ssr_areas(self) -> None:
        """The areas of the strength reduction (spec 009, D12): a dashed
        outline in the colour of its kind, a light hatch inside, and its kind
        written at its first vertex. They are not boundaries: they do not
        enter the mesh."""
        for a in self.model.ssr_areas:
            colours = SSR_AREA_PENS.get(a.kind, SSR_AREA_PENS[md.SSR_SEARCH])
            pen = self._pen(colours, 1.5)
            pen.setStyle(Qt.PenStyle.DashDotLine)
            item = QGraphicsPathItem(_path(a.vertices, True))
            item.setPen(pen)
            c = QColor(pen.color())
            item.setBrush(QBrush(c, Qt.BrushStyle.BDiagPattern if a.kind == md.SSR_SEARCH
                                 else Qt.BrushStyle.DiagCrossPattern))
            item.setData(0, ("ssr_area", a.id, a.kind))
            item.setToolTip(tr("Area of search %s: the elements wholly outside every area are "
                               "elastic in the trials") % a.id if a.kind == md.SSR_SEARCH else
                            tr("Area of exclusion %s: the elements wholly inside it are elastic "
                               "in the trials") % a.id)
            item.setZValue(3)
            self.scene().addItem(item)
            self.ssr_area_items[a.id] = item

    def _pen(self, colours, width: float = 1.5) -> QPen:
        pen = QPen(self.tone(QColor(colours[1] if current_theme() == "dark" else colours[0])),
                   width)
        pen.setCosmetic(True)
        return pen

    def _draw_conditions(self) -> None:
        """A mark per place (``marks.condition_marks``), drawn in pixels
        whatever the zoom: x a horizontal bar between ticks, y a vertical
        one, xy both, free a ring, infinite its sign, an imposed displacement an arrow; the
        external's default restraint in grey."""
        s = MARK_PX
        for mk in marks.condition_marks(self.model, self.stage):
            path = QPainterPath()
            if mk.kind in (md.X, md.XY):
                path.moveTo(-s, 0.0)
                path.lineTo(s, 0.0)
                for x in (-s, s):
                    path.moveTo(x, -s / 2)
                    path.lineTo(x, s / 2)
            if mk.kind in (md.Y, md.XY):
                path.moveTo(0.0, -s)
                path.lineTo(0.0, s)
                for y in (-s, s):
                    path.moveTo(-s / 2, y)
                    path.lineTo(s / 2, y)
            if mk.kind == md.INFINITE:                  # the sign of the infinite (I-21)
                for x in (-s / 2, s / 2):
                    path.addEllipse(QPointF(x, 0.0), s / 2, s / 3)
            if mk.kind == md.FREE:
                path.addEllipse(QPointF(0.0, 0.0), s / 2, s / 2)
            if mk.kind == md.SPRING:                    # a zigzag to the ground (spec 042, D14)
                for along, k in zip(((-1.0, 0.0), (0.0, 1.0)), mk.direction or (0.0, 0.0)):
                    if not k:
                        continue
                    across = (along[1], along[0])
                    path.moveTo(0.0, 0.0)
                    for step in range(1, 7):
                        side = 0.0 if step in (1, 6) else (0.5 if step % 2 else -0.5) * s
                        path.lineTo(0.4 * step * s * along[0] + side * across[0],
                                    0.4 * step * s * along[1] + side * across[1])
                    end = (2.4 * s * along[0], 2.4 * s * along[1])
                    path.moveTo(end[0] - 0.7 * s * across[0], end[1] - 0.7 * s * across[1])
                    path.lineTo(end[0] + 0.7 * s * across[0], end[1] + 0.7 * s * across[1])
            if mk.kind == md.DISPLACEMENT:
                dx, dy = mk.direction or (0.0, 0.0)
                n = (dx * dx + dy * dy) ** 0.5 or 1.0
                ux, uy = 2 * s * dx / n, -2 * s * dy / n      # y down on the screen
                path.moveTo(0.0, 0.0)
                path.lineTo(ux, uy)
                path.addEllipse(QPointF(ux, uy), 1.5, 1.5)
            item = QGraphicsPathItem(path)
            item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations)
            item.setPos(QPointF(*mk.at))
            item.setPen(self._pen(DEFAULT_PEN if mk.default else CONDITION_PEN, 2.0))
            item.setData(0, ("condition", mk.kind, mk.default))
            item.setZValue(5)
            self.scene().addItem(item)
            self.condition_items.append(item)

    def _draw_liners(self) -> None:
        """Each liner (spec 013): a thick line of its property's colour along
        its stretch, faint in a stage it is not installed in; an arrow at its
        middle with its direction (D2: a positive moment pulls the face on
        its right); a ring at each hinge."""
        self.liner_items = []
        s = MARK_PX
        for ln in marks.liner_lines(self.model, self.stage):
            colour = QColor(ln.colour)
            if not ln.installed:
                colour.setAlphaF(0.3)
            pen = QPen(colour, 5.0)
            pen.setCosmetic(True)
            item = QGraphicsPathItem(_path(ln.line, False))
            item.setPen(pen)
            item.setData(0, ("liner", ln.liner, ln.installed))
            item.setZValue(3)
            self.scene().addItem(item)
            self.liner_items.append(item)
            tx, ty = ln.tangent[0], -ln.tangent[1]               # y down on the screen
            arrow = QPainterPath()
            arrow.moveTo(-s * tx, -s * ty)
            arrow.lineTo(s * tx, s * ty)
            arrow.lineTo(s * tx - 0.6 * s * (tx + ty), s * ty - 0.6 * s * (ty - tx))
            arrow.moveTo(s * tx, s * ty)
            arrow.lineTo(s * tx - 0.6 * s * (tx - ty), s * ty - 0.6 * s * (ty + tx))
            marks_item = QGraphicsPathItem(arrow)
            marks_item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations)
            marks_item.setPos(QPointF(*ln.middle))
            arrow_pen = QPen(colour, 2.0)
            arrow_pen.setCosmetic(True)
            marks_item.setPen(arrow_pen)
            marks_item.setData(0, ("liner_direction", ln.liner))
            marks_item.setZValue(5)
            self.scene().addItem(marks_item)
            self.liner_items.append(marks_item)
            for h in ln.hinges:
                ring = QGraphicsPathItem()
                path = QPainterPath()
                path.addEllipse(QPointF(0.0, 0.0), s / 2, s / 2)
                ring.setPath(path)
                ring.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations)
                ring.setPos(QPointF(*h))
                ring.setPen(arrow_pen)
                ring.setData(0, ("liner_hinge", ln.liner))
                ring.setZValue(5)
                self.scene().addItem(ring)
                self.liner_items.append(ring)

    def _draw_bolts(self) -> None:
        """Each bolt (spec 014): a line from its head to its tail in its
        property's colour, faint in a stage it is not installed in, and a
        bar across its head (its plate, where it is put in)."""
        self.bolt_items = []
        s = MARK_PX
        for bl in marks.bolt_lines(self.model, self.stage):
            colour = QColor(bl.colour)
            if not bl.installed:
                colour.setAlphaF(0.3)
            pen = QPen(colour, 2.5)
            pen.setCosmetic(True)
            item = QGraphicsPathItem(_path([bl.head, bl.tail], False))
            item.setPen(pen)
            item.setData(0, ("bolt", bl.bolt, bl.installed))
            item.setZValue(4)
            self.scene().addItem(item)
            self.bolt_items.append(item)
            dx, dy = bl.tail[0] - bl.head[0], -(bl.tail[1] - bl.head[1])   # y down on screen
            size = (dx * dx + dy * dy) ** 0.5 or 1.0
            nx, ny = -dy / size, dx / size
            plate = QPainterPath()
            plate.moveTo(-0.5 * s * nx, -0.5 * s * ny)
            plate.lineTo(0.5 * s * nx, 0.5 * s * ny)
            head = QGraphicsPathItem(plate)
            head.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations)
            head.setPos(QPointF(*bl.head))
            head.setPen(pen)
            head.setData(0, ("bolt_head", bl.bolt))
            head.setZValue(5)
            self.scene().addItem(head)
            self.bolt_items.append(head)

    def _draw_copies(self) -> None:
        """The nodes with copies of the XFEM joints (spec 031, D14): a ring on
        each, over the mesh; nothing when the joints cannot be laid."""
        self.copy_items = []
        m = self.model
        if self.mesh_stale or not any(j.xfem for j in m.joints):
            return
        from ...model import xfem as mx
        try:
            laid = mx.laid(m, m.mesh)
        except (md.ModelError, ValueError):
            return
        if laid is None:
            return
        box = paths.bounds(m)
        r = 0.004 * max(box[2] - box[0], box[3] - box[1]) if box else 0.05
        pen = QPen(QColor(theme_color("accent")), 1.5)
        pen.setCosmetic(True)
        for n in sorted(laid.enrichment.copies):
            x, y = m.mesh.nodes[n]
            item = QGraphicsEllipseItem(x - r, y - r, 2 * r, 2 * r)
            item.setPen(pen)
            item.setData(0, ("xfem_copy", n))
            item.setZValue(3.6)
            self.scene().addItem(item)
            self.copy_items.append(item)

    def _draw_joints(self) -> None:
        """Each joint (spec 015) over its boundary, thicker, in its
        property's colour, faint in a stage it is not installed in."""
        self.joint_items = []
        colours = {p.id: p.color for p in self.model.joint_properties}
        for k, j in enumerate(self.model.joints):
            b = self.model.boundary(j.boundary)
            if b is None:
                continue
            colour = QColor(colours.get(j.property, KIND_PENS[md.JOINT][0]))
            on = self.stage < len(j.installed) and j.installed[self.stage]
            if not on:
                colour.setAlphaF(0.3)
            pen = QPen(colour, 3.0)
            pen.setCosmetic(True)
            if j.xfem:
                # an XFEM joint (spec 031, D14): the mesh does not follow it
                pen.setStyle(Qt.PenStyle.DashLine)
            item = QGraphicsPathItem(_path(paths.boundary_line(b), False))
            item.setPen(pen)
            item.setData(0, ("joint", k, on))
            item.setZValue(3.5)
            self.scene().addItem(item)
            self.joint_items.append(item)

    def _draw_loads(self) -> None:
        """Each load's arrows (``marks.load_arrows``), one item a load; their
        length times the scale of the display options (D15), from the tip."""
        paths_of: dict[int, QPainterPath] = {}
        s = self.display.arrow_scale
        for a in marks.load_arrows(self.model, self.stage):
            if s != 1.0:
                a = dataclasses.replace(a, tail=(a.tip[0] + s * (a.tail[0] - a.tip[0]),
                                     a.tip[1] + s * (a.tail[1] - a.tip[1])))
            path = paths_of.setdefault(a.load, QPainterPath())
            path.moveTo(QPointF(*a.tail))
            path.lineTo(QPointF(*a.tip))
            dx, dy = a.tip[0] - a.tail[0], a.tip[1] - a.tail[1]
            n = (dx * dx + dy * dy) ** 0.5 or 1.0
            h = 0.25 * n
            ux, uy = dx / n, dy / n
            for side in (1.0, -1.0):
                path.moveTo(QPointF(a.tip[0] - h * ux - side * 0.5 * h * uy,
                                    a.tip[1] - h * uy + side * 0.5 * h * ux))
                path.lineTo(QPointF(*a.tip))
        for k, path in sorted(paths_of.items()):
            item = QGraphicsPathItem(path)
            item.setPen(self._pen(LOAD_PEN))
            item.setData(0, ("load", k))
            item.setZValue(5)
            self.scene().addItem(item)
            self.load_items.append(item)

    def show_discretization(self, points) -> None:
        """A small cross at each node the boundaries will have (gone at
        the next change of the model)."""
        if self.discretization_item is not None:
            self.scene().removeItem(self.discretization_item)
            self.discretization_item = None
        if not points:
            return
        s = 3.0 / max(self.pixels_per_unit(), 1e-12)          # 3 pixels
        path = QPainterPath()
        for x, y in points:
            path.moveTo(QPointF(x - s, y - s))
            path.lineTo(QPointF(x + s, y + s))
            path.moveTo(QPointF(x - s, y + s))
            path.lineTo(QPointF(x + s, y - s))
        item = QGraphicsPathItem(path)
        pen = QPen(QColor(DISCRETIZATION_PEN[1] if current_theme() == "dark"
                          else DISCRETIZATION_PEN[0]), 1.5)
        pen.setCosmetic(True)
        item.setPen(pen)
        item.setData(0, ("discretization", len(points)))
        item.setZValue(4)
        self.scene().addItem(item)
        self.discretization_item = item

    def _draw_field(self) -> None:
        """The field stress as it is kept (``paths.field_marks``): the block
        of a constant field, the surface and strata of a gravitational one."""
        marks = paths.field_marks(self.model)
        if marks is None:
            return
        path = QPainterPath()
        for line in marks.lines:
            path.addPath(_path(line, False))
        item = QGraphicsPathItem(path)
        pen = QPen(QColor(FIELD_PEN[1] if current_theme() == "dark" else FIELD_PEN[0]), 1.5)
        pen.setCosmetic(True)
        if marks.kind == "gravity":
            pen.setStyle(Qt.PenStyle.DashLine)
        item.setPen(pen)
        item.setData(0, ("field", marks.kind))
        item.setZValue(3)
        self.scene().addItem(item)
        self.field_item = item

    def _draw_axis(self, box) -> None:
        """The axis of revolution, x = 0, dash-dot, longer than the model
        (the case limit of the spec: axisymmetry, the axis drawn)."""
        y0, y1 = EMPTY_EXTENT[1], EMPTY_EXTENT[3]
        if box is not None:
            h = max(box[3] - box[1], 1.0)
            y0, y1 = box[1] - h, box[3] + h
        item = QGraphicsLineItem(0.0, y0, 0.0, y1)
        pen = QPen(QColor(theme_color("status_text")), 1.0)
        pen.setCosmetic(True)
        pen.setStyle(Qt.PenStyle.DashDotLine)
        item.setPen(pen)
        item.setData(0, ("axis",))
        item.setZValue(1)
        self.scene().addItem(item)
        self.axis_item = item

    # ------------------------------------------------------------ moving about
    def pixels_per_unit(self) -> float:
        return abs(self.transform().m11())

    def zoom_all(self, margin: float = 0.08) -> None:
        """Fit the model's boundaries in the view, and the field's block
        beside them."""
        box = None if self.model is None else paths.bounds(self.model)
        if box is None:
            return
        x0, y0, x1, y1 = box
        marks = paths.field_marks(self.model)
        if marks is not None and marks.kind == "constant":
            xs = [p[0] for line in marks.lines for p in line]
            ys = [p[1] for line in marks.lines for p in line]
            x0, y0, x1, y1 = min(x0, *xs), min(y0, *ys), max(x1, *xs), max(y1, *ys)
        w, h = max(x1 - x0, 1e-9), max(y1 - y0, 1e-9)
        self.fitInView(QRectF(x0 - margin * w, y0 - margin * h, w * (1 + 2 * margin),
                              h * (1 + 2 * margin)), Qt.AspectRatioMode.KeepAspectRatio)

    def zoom_by(self, factor: float, about: QPointF | None = None) -> None:
        """Zoom by ``factor`` keeping the scene point ``about`` (the view's
        centre by default) under the same pixel."""
        if about is None:
            about = self.mapToScene(self.viewport().rect().center())
        before = self.mapFromScene(about)
        self.scale(factor, factor)
        after = self.mapFromScene(about)
        d = after - before
        self.translate_pixels(d.x(), d.y())

    def translate_pixels(self, dx: float, dy: float) -> None:
        s = self.pixels_per_unit()
        if s > 0:
            self.translate(-dx / s, dy / s)

    def start_annotation(self, kind: str) -> None:
        """Place an annotation of ``kind``: its points clicked, then
        ``annotated`` is said and the mode ends."""
        self.set_nav_mode(self.ANNOTATE)
        self.annotate_kind = kind

    def set_nav_mode(self, mode) -> None:
        """Start (or, with None, end) a mode of navigating or measuring."""
        self.nav_mode, self._nav_from = mode, None
        self.annotate_kind, self._annotate_points = None, []
        self._pan_from = None
        self.show_band(None, None)
        self.show_drag(None, None)
        self.setCursor(Qt.CursorShape.OpenHandCursor if mode == self.PAN
                       else Qt.CursorShape.CrossCursor if mode else Qt.CursorShape.ArrowCursor)
        self.nav_changed.emit(mode)

    def nav_press(self, x: float, y: float) -> None:
        if self.nav_mode == self.PICK:
            self.set_nav_mode(None)
            self.picked.emit(x, y)
            return
        if self.nav_mode == self.ANNOTATE:
            self._annotate_points.append((x, y))
            self._nav_from = (x, y)
            if len(self._annotate_points) >= md.ANNOTATION_POINTS[self.annotate_kind]:
                kind, points = self.annotate_kind, list(self._annotate_points)
                self.set_nav_mode(None)
                self.annotated.emit(kind, points)
            return
        if self.nav_mode == self.ZOOM_WINDOW:
            self._nav_from = (x, y)
        elif self.nav_mode == self.MEASURE:
            if self._nav_from is None:
                self._nav_from = (x, y)
            else:
                (x0, y0), self._nav_from = self._nav_from, None
                self.show_drag(None, None)
                self.measured.emit(x0, y0, x, y)

    def nav_move(self, x: float, y: float) -> None:
        if self._nav_from is None:
            return
        if self.nav_mode == self.ZOOM_WINDOW:
            self.show_band(self._nav_from, (x, y))
        elif self.nav_mode in (self.MEASURE, self.ANNOTATE):
            self.show_drag(self._nav_from, (x, y))

    def nav_release(self, x: float, y: float) -> None:
        """The end of a window to zoom to: fitted, and the mode ends; a
        window of less than 4 pixels is a click, and zooms in about it."""
        if self.nav_mode != self.ZOOM_WINDOW or self._nav_from is None:
            return
        (x0, y0), self._nav_from = self._nav_from, None
        self.show_band(None, None)
        if math.dist((x0, y0), (x, y)) * self.pixels_per_unit() > 4.0:
            self.show_extent(min(x0, x), min(y0, y), max(x0, x), max(y0, y))
        else:
            self.zoom_by(ZOOM_STEP ** 2, QPointF(x, y))
        self.set_nav_mode(None)

    def model_point(self, pos) -> tuple[float, float]:
        p = self.mapToScene(pos.toPoint() if hasattr(pos, "toPoint") else pos)
        return p.x(), p.y()

    # ------------------------------------------------------------ events
    def wheelEvent(self, event) -> None:  # noqa: N802
        # one step each notch (120), less for the fine turns of a touchpad; a turn to the
        # side, or none, zooms nothing (spec 040, D24: I-28)
        notches = event.angleDelta().y() / 120.0
        if notches:
            self.zoom_by(ZOOM_STEP ** notches, self.mapToScene(event.position().toPoint()))
        event.accept()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        pan = self.nav_mode == self.PAN and event.button() == Qt.MouseButton.LeftButton
        if event.button() == Qt.MouseButton.MiddleButton or pan:
            self._pan_from = event.position()
            event.accept()
            return
        if self.nav_mode is not None:
            if event.button() == Qt.MouseButton.RightButton:
                self.set_nav_mode(None)               # a right click ends it
            elif event.button() == Qt.MouseButton.LeftButton:
                self.nav_press(*self.model_point(event.position()))
            event.accept()
            return
        if event.button() in (Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton):
            x, y = self.model_point(event.position())
            self.clicked.emit(x, y, event.button())
            event.accept()
            return
        super().mousePressEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if self.nav_mode is not None and event.key() == Qt.Key.Key_Escape:
            self.set_nav_mode(None)
            event.accept()
            return
        self.key_pressed.emit(event.key())
        text, held = event.text(), event.modifiers()
        if text and text.isprintable() and not held & (
                Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier
                | Qt.KeyboardModifier.MetaModifier):
            self.text_typed.emit(text)
        super().keyPressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        x, y = self.model_point(event.position())
        self.cursor_moved.emit(x, y)
        if self._pan_from is not None:
            d = event.position() - self._pan_from
            self._pan_from = event.position()
            self.translate_pixels(-d.x(), -d.y())
            event.accept()
            return
        if self.nav_mode is not None:
            self.nav_move(x, y)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.MiddleButton or self._pan_from is not None:
            self._pan_from = None
            event.accept()
            return
        if self.nav_mode is not None:
            if event.button() == Qt.MouseButton.LeftButton:
                self.nav_release(*self.model_point(event.position()))
            event.accept()
            return
        if event.button() == Qt.MouseButton.LeftButton:
            x, y = self.model_point(event.position())
            self.released.emit(x, y)
        super().mouseReleaseEvent(event)

    def drawBackground(self, painter: QPainter, rect: QRectF) -> None:  # noqa: N802
        super().drawBackground(painter, rect)
        if self.show_grid:
            self.draw_grid(painter, rect)

    #: the rulers' width, in pixels
    RULER_PX = 22

    def drawForeground(self, painter: QPainter, rect: QRectF) -> None:  # noqa: N802
        super().drawForeground(painter, rect)
        if self.show_ruler:
            self.draw_rulers(painter)

    def ruler_ticks(self) -> tuple[list, list]:
        """The ticks of the two rulers: [(pixel, value in the units shown)]
        along the top (x) and along the left (y), at the grid's step (spec
        037, D7)."""
        import math
        step = self.grid_step()
        vp = self.viewport().rect()
        if step <= 0 or vp.width() <= 0:
            return [], []
        top_left = self.mapToScene(vp.topLeft())
        bottom_right = self.mapToScene(vp.bottomRight())
        x0, x1 = sorted((top_left.x(), bottom_right.x()))
        y0, y1 = sorted((top_left.y(), bottom_right.y()))
        xs, ys = [], []
        x = math.ceil(x0 / step) * step
        while x <= x1 and len(xs) < 500:
            xs.append((self.mapFromScene(QPointF(x, y0)).x(), x * self.length_factor))
            x += step
        y = math.ceil(y0 / step) * step
        while y <= y1 and len(ys) < 500:
            ys.append((self.mapFromScene(QPointF(x0, y)).y(), y * self.length_factor))
            y += step
        return xs, ys

    def draw_rulers(self, painter: QPainter) -> None:
        from ..units import number
        xs, ys = self.ruler_ticks()
        w = self.RULER_PX
        vp = self.viewport().rect()
        painter.save()
        painter.resetTransform()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        back = QColor(theme_color("canvas_bg")).darker(108)
        ink = QColor(theme_color("grid_major")).darker(180)
        painter.fillRect(QRectF(0, 0, vp.width(), w), back)
        painter.fillRect(QRectF(0, 0, w, vp.height()), back)
        painter.setPen(QPen(ink, 1.0))
        font = painter.font()
        font.setPointSizeF(7.5)
        painter.setFont(font)
        for px, value in xs:
            if px > w:
                painter.drawLine(QPointF(px, w - 6), QPointF(px, w))
                painter.drawText(QPointF(px + 2, w - 8), number(value, ".4g"))
        for py, value in ys:
            if py > w:
                painter.drawLine(QPointF(w - 6, py), QPointF(w, py))
                painter.save()
                painter.translate(w - 8, py - 2)
                painter.rotate(-90)
                painter.drawText(QPointF(0, 0), number(value, ".4g"))
                painter.restore()
        painter.restore()

    def grid_step(self) -> float:
        """The grid's spacing in metres: about 60 pixels, rounded to 1-2-5
        in the units shown (in feet, a round number of feet)."""
        s, f = self.pixels_per_unit(), self.length_factor
        return nice_step(60.0 * f / s) / f if s > 0 else 0.0

    def draw_grid(self, painter: QPainter, rect: QRectF) -> None:
        step = self.grid_step()
        if step <= 0 or rect.width() / step > 2000 or rect.height() / step > 2000:
            return
        import math
        minor = QPen(QColor(theme_color("grid_minor")), 0.0)
        major = QPen(QColor(theme_color("grid_major")), 0.0)
        minor.setCosmetic(True)
        major.setCosmetic(True)
        x = math.floor(rect.left() / step) * step
        while x <= rect.right():
            painter.setPen(major if abs(round(x / (5 * step)) * 5 * step - x) < 1e-9 * step else minor)
            painter.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))
            x += step
        y = math.floor(rect.top() / step) * step
        while y <= rect.bottom():
            painter.setPen(major if abs(round(y / (5 * step)) * 5 * step - y) < 1e-9 * step else minor)
            painter.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))
            y += step
