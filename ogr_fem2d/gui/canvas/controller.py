# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The tools of the canvas (spec 006, T22; D10; guide §3, §4, §8): drawing a
boundary, a circle, and editing vertices, on the window's model through the
operations.

* **a mode at a time**: ``draw`` (a boundary of a kind, by clicks, typed
  points, the table or arcs), ``circle`` (its centre, then its radius or a
  point it goes through), ``move_vertex``, ``insert_vertex``,
  ``delete_vertex``, ``delete_boundary``; Esc leaves it, Backspace undoes
  the last point, Enter or the right button finishes a boundary;
* **every click is snapped** (``ogr_ui.canvas.snap_engine``): to a vertex,
  to a segment (an arc by its chords, which are not vertices), to the grid,
  orthogonally; the toggles are those of the status bar. The tolerances are
  in pixels of the screen, and say so;
* **picking** a vertex or a segment works within ``tools.PICK_PX`` pixels;
  a click that picks nothing says so on the status bar (P13);
* **finishing calls the operation** (``boundary_add`` with its cuts,
  ``boundary_circle``, ``boundary_edit``), one step of the history, and the
  status bar says the cuts it put; a refusal is said there too;
* **the water surfaces** (spec 010, T11): water tables and piezometric
  lines, drawn as a boundary is, open and of straight sides (``draw`` with
  the kind ``water_table`` or ``piezometric``; Enter or the right button
  finishes), given by ``water_surface_set``; a vertex of one moved
  (``move_water_vertex``) and one deleted (``delete_water``, a click on it);
* **the areas of the strength reduction** (spec 009, T16; D12): drawn as a
  boundary is, of straight sides only (``draw`` with the kind
  ``ssr_search`` or ``ssr_exclusion``), given by ``ssr_area_set``; a vertex
  of one moved (``move_area_vertex``) and one deleted (``delete_area``, a
  click on it or inside it);
* **the bolts** (spec 014, T12): one placed by two points (``bolt``: its
  head, then its tail, clicked and snapped, or typed; the next bolt starts
  at once, Esc stops); one picked (``bolt_pick``) to delete it or to ungroup
  its row.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen
from PySide6.QtWidgets import QApplication, QGraphicsPathItem

from ogr_ui.canvas.snap_engine import SnapEngine, SnapPoint, SnapSettings, SnapShape
from ogr_ui.i18n import tr
from ogr_ui.themes import theme_color

from ...model import model as md
from .. import units
from . import paths, tools

NONE, DRAW, CIRCLE = "none", "draw", "circle"
#: assigning what the assignment panel chose, by clicks inside regions (T26)
ASSIGN = "assign"
#: putting a condition or a load on what a click picks: a vertex, or a segment (T27)
PLACE = "place"
MOVE, INSERT, DELETE_VERTEX, DELETE_BOUNDARY = ("move_vertex", "insert_vertex", "delete_vertex",
                                                "delete_boundary")
#: the areas of the strength reduction (spec 009, T16)
MOVE_AREA_VERTEX, DELETE_AREA = "move_area_vertex", "delete_area"
#: the water surfaces (spec 010, T11)
MOVE_WATER_VERTEX, DELETE_WATER = "move_water_vertex", "delete_water"
#: the bolts (spec 014, T12): placing one by two points, picking one
BOLT, BOLT_PICK = "bolt", "bolt_pick"


class ToolController:
    """The tools of one window's canvas."""

    def __init__(self, window):
        self.w = window
        self.view = window.view
        self.mode = NONE
        self.drawing: tools.BoundaryDrawing | None = None
        self.circle_kind = md.EXCAVATION
        self.circle_centre = None
        self.picked = None                      # (boundary, index, vertex) to move
        self.cursor = None
        self.snap = SnapEngine(SnapSettings(snap=True, ortho=False, osnap=False))
        #: selection (spec 037, D9, D11): where the left button went down
        #: with no tool, and the vertex grabbed there, if any
        self.press = None
        self.grabbed = None
        self._preview = None
        self.action: dict = {}
        self.bolt_head = None                   # the head of the bolt being placed

    # ------------------------------------------------------------ modes
    def start(self, mode: str, kind: str | None = None) -> None:
        self.cancel(quiet=True)
        self.mode = mode
        if mode == DRAW:
            self.drawing = tools.BoundaryDrawing(kind)
            self.say(tr("Click or type the first vertex [Enter: finish, Esc: cancel, "
                        "Backspace: undo]."))
        elif mode == MOVE_AREA_VERTEX:
            self.say(tr("Click the vertex of the area to move."))
        elif mode == DELETE_AREA:
            self.say(tr("Click the area to delete."))
        elif mode == MOVE_WATER_VERTEX:
            self.say(tr("Click the vertex of the water surface to move."))
        elif mode == DELETE_WATER:
            self.say(tr("Click the water surface to delete."))
        elif mode == CIRCLE:
            self.circle_kind = kind or md.EXCAVATION
            self.say(tr("Click or type the centre of the circle."))
        elif mode == MOVE:
            self.say(tr("Click the vertex to move."))
        elif mode == INSERT:
            self.say(tr("Click the segment where the vertex goes."))
        elif mode == DELETE_VERTEX:
            self.say(tr("Click the vertex to delete."))
        elif mode == DELETE_BOUNDARY:
            self.say(tr("Click the boundary to delete."))
        elif mode == PLACE:
            self.say(tr("Click the segments or vertices (within %d pixels) [Esc: stop].")
                     % tools.PICK_PX)
        elif mode == ASSIGN:
            self.say(tr("Click inside the regions [Esc: stop]."))
        elif mode == BOLT:
            self.say(tr("Click or type the head of the bolt [Esc: stop]."))
        elif mode == BOLT_PICK:
            self.say(tr("Click the bolt (within %d pixels) [Esc: stop].") % tools.PICK_PX)
        self.w.refresh_tools()

    def cancel(self, quiet: bool = False) -> None:
        self.mode, self.drawing, self.circle_centre, self.picked = NONE, None, None, None
        self.bolt_head = None
        self._show_preview()
        if not quiet:
            self.say(tr("Cancelled."))
            self.w.refresh_tools()

    def say(self, text: str) -> None:
        self.w.statusBar().showMessage(text, 15000)

    @property
    def tol(self) -> float:
        """``PICK_PX`` pixels, in model units at the current zoom."""
        s = self.view.pixels_per_unit()
        return tools.PICK_PX / s if s > 0 else 0.0

    # ------------------------------------------------------------ snapping
    def shapes(self) -> list:
        m = self.w.session.model
        out = []
        if m is not None:
            for b in m.boundaries:
                line = paths.boundary_line(b)
                segs = tuple((SnapPoint(*line[k]), SnapPoint(*line[k + 1]))
                             for k in range(len(line) - 1))
                out.append(SnapShape(tuple(SnapPoint(*v) for v in b.vertices), segs))
        if self.drawing is not None and self.drawing.vertices:
            out.append(SnapShape.polyline([SnapPoint(*v) for v in self.drawing.vertices]))
        return out

    def snapped(self, x: float, y: float) -> tuple[float, float]:
        self.snap.settings.grid_h = self.snap.settings.grid_v = self.view.grid_step() or 1.0
        last = self.drawing.last if self.drawing is not None else self.circle_centre
        self.snap.set_reference(None if last is None else SnapPoint(*last))
        r = self.snap.resolve(SnapPoint(x, y), self.shapes(), self.view.pixels_per_unit())
        return r.point.x, r.point.y

    # ------------------------------------------------------------ input
    def moved(self, x: float, y: float) -> None:
        self.cursor = self.snapped(x, y) if self.mode in (DRAW, CIRCLE, BOLT) else (x, y)
        self._show_preview()
        if self.mode == NONE and self.press is not None:
            self.dragging_to(x, y)

    # ------------------------------------------------------------ selection (spec 037)
    #: how far (pixels) the button must travel to be a drag and not a click
    DRAG_PX = 4.0

    def _far(self, a, b) -> bool:
        return math.dist(a, b) * self.view.pixels_per_unit() > self.DRAG_PX

    def pressed(self, x: float, y: float) -> None:
        """The left button down with no tool: a vertex of a boundary the
        filter lets be picked is grabbed (to drag it, D11); else the start
        of a click or of a window of selection (D9)."""
        m = self.w.session.model
        self.press, self.grabbed = (x, y), None
        if m is None:
            return
        v = tools.pick_vertex(m, (x, y), self.tol)
        if v is not None and m.boundary(v[0]).kind in self.w.selection_kinds:
            self.grabbed = v

    def dragging_to(self, x: float, y: float) -> None:
        if not self._far(self.press, (x, y)):
            return
        if self.grabbed is not None:
            self.view.show_drag(self.grabbed[2], self.snapped(x, y))
        else:
            self.view.show_band(self.press, (x, y))

    def released(self, x: float, y: float) -> None:
        """The left button up with no tool: a dragged vertex goes where it
        was let go (snapped; one step of undo); a window selects what is
        wholly inside it; a click selects the boundary under it (Shift adds
        or takes away), and a click on nothing clears the selection."""
        if self.mode != NONE or self.press is None:
            return
        start, grabbed = self.press, self.grabbed
        self.press = self.grabbed = None
        self.view.show_drag(None, None)
        self.view.show_band(None, None)
        add = bool(QApplication.keyboardModifiers() & Qt.KeyboardModifier.ShiftModifier)
        m = self.w.session.model
        if m is None:
            return
        far = self._far(start, (x, y))
        if grabbed is not None and far:
            to = self.snapped(x, y)
            self.w.do("boundary_edit", boundary=grabbed[0], op="move_vertex",
                      point_xy=list(grabbed[2]), to_xy=list(to))
            return
        if grabbed is not None:
            self.w.select([grabbed[0]], add=add)
            return
        if far:
            x0, x1 = sorted((start[0], x))
            y0, y1 = sorted((start[1], y))
            inside = [b.id for b in m.boundaries if b.kind in self.w.selection_kinds
                      and all(x0 <= vx <= x1 and y0 <= vy <= y1 for vx, vy in b.vertices)]
            self.w.select(inside, add=add)
            return
        s = tools.pick_segment(m, (x, y), self.tol)
        if s is not None and m.boundary(s[0]).kind in self.w.selection_kinds:
            self.w.select([s[0]], add=add)
        elif not add:
            self.w.select([])

    def start_place(self, action: dict) -> None:
        """Put ``action`` (a condition or a load, the window's) on what
        the next clicks pick."""
        self.start(PLACE)
        self.action = action

    def place_at(self, p) -> None:
        """A vertex within ``PICK_PX`` pixels, else a segment: said if
        neither (P13)."""
        m = self.w.session.model
        v = tools.pick_vertex(m, p, self.tol)
        if v is not None:
            self.w.place(self.action, vertex=v[2])
            return
        s = tools.pick_segment(m, p, self.tol)
        if s is None:
            self.say(tr("No boundary within %d pixels of the click.") % tools.PICK_PX)
            return
        b = m.boundary(s[0])
        start, end = b.segment(s[1])
        self.w.place(self.action, boundary=b.id, start=start, end=end)

    def start_assign(self) -> None:
        self.start(ASSIGN)

    def start_bolt(self, action: dict) -> None:
        """Bolts of ``action`` (its property and its stage) by two points
        each (spec 014)."""
        self.start(BOLT)
        self.action = action

    def start_bolt_pick(self, action: dict) -> None:
        """Do ``action`` (delete, ungroup) on the bolt the next click picks."""
        self.start(BOLT_PICK)
        self.action = action

    def bolt_point(self, p) -> None:
        """The head of a bolt, or its tail: then it is placed."""
        if self.bolt_head is None:
            self.bolt_head = p
            self.say(tr("Click or type the tail of the bolt (or @length<angle) [Esc: stop]."))
            self._show_preview()
            return
        head, self.bolt_head = self.bolt_head, None
        if tuple(head) == tuple(p):
            self.say(tr("The tail is the head: a bolt needs a length."))
            return
        kwargs = {k: v for k, v in self.action.items() if k != "op"}
        if self.w.do("bolt_add", head=list(head), tail=list(p), **kwargs) is not None:
            self.say(tr("Bolt added. Click or type the head of the next one [Esc: stop]."))
        self._show_preview()

    def clicked(self, x: float, y: float, button) -> None:
        if self.mode == NONE:
            if button == Qt.MouseButton.RightButton:
                self.w.canvas_context(x, y)          # the object's menu (spec 037, D3)
            else:
                self.pressed(x, y)                   # select or drag (spec 037, D9, D11)
            return
        if self.mode == PLACE and button == Qt.MouseButton.LeftButton:
            self.place_at((x, y))
            return
        if self.mode == ASSIGN and button == Qt.MouseButton.LeftButton:
            self.w.assign_at(x, y)
            return
        if self.mode == BOLT and button == Qt.MouseButton.LeftButton:
            self.bolt_point(self.snapped(x, y))
            return
        if self.mode == BOLT_PICK and button == Qt.MouseButton.LeftButton:
            k = tools.pick_bolt(self.w.session.model, (x, y), self.tol)
            if k is None:
                self.say(tr("No bolt within %d pixels of the click.") % tools.PICK_PX)
            else:
                self.w.bolt_picked(self.action, k)
            return
        if button == Qt.MouseButton.RightButton:
            if self.mode == DRAW:
                self.w.canvas_context(x, y)          # Finish, Undo, Arc, Cancel (spec 037, D3)
            else:
                self.cancel()
            return
        if self.mode in (DRAW, CIRCLE):
            self.point(self.snapped(x, y))
        elif self.mode in (MOVE_AREA_VERTEX, DELETE_AREA):
            self._area_at((x, y))
        elif self.mode in (MOVE_WATER_VERTEX, DELETE_WATER):
            self._water_at((x, y))
        else:
            self._edit_at((x, y))

    def reference(self):
        """The point a typed ``@...`` is measured from: the last vertex of
        the boundary being drawn, or the centre of the circle; None."""
        return self.drawing.last if self.drawing is not None else self.circle_centre

    def _give_reference(self) -> None:
        """The status bar's X, Y field told the reference, in the units
        shown (ogr_ui 0.1.3), each time it may have changed."""
        last, m = self.reference(), self.w.session.model
        if self.mode == BOLT and self.bolt_head is not None:
            last = self.bolt_head
        self.w.statusBar().set_point_reference(
            None if last is None or m is None else units.to_user(m, last))

    def typed_point(self, x: float, y: float) -> None:
        """A point typed in the status bar's field, read there (absolute,
        relative or polar, from the reference given) in the units shown."""
        if self.mode == BOLT:
            self.bolt_point(units.from_user(self.w.session.model, (x, y)))
            return
        if self.mode not in (DRAW, CIRCLE, MOVE, MOVE_AREA_VERTEX, MOVE_WATER_VERTEX):
            self.say(tr("Typed points are for drawing: Boundaries > Add."))
            return
        p = units.from_user(self.w.session.model, (x, y))     # kept in metres (gui.units)
        if self.mode == MOVE:
            self._edit_at(p, typed=True)
        elif self.mode == MOVE_AREA_VERTEX:
            if self.picked is None:
                self.say(tr("Click the vertex of the area to move."))
            else:
                self._area_at(p)
        elif self.mode == MOVE_WATER_VERTEX:
            if self.picked is None:
                self.say(tr("Click the vertex of the water surface to move."))
            else:
                self._water_at(p)
        else:
            self.point(p)

    def points(self, pts) -> None:
        """Several points, from the table."""
        for p in pts:
            if self.mode not in (DRAW,):
                break
            self.point(units.from_user(self.w.session.model, p))

    def key(self, key) -> bool:
        """A key of the canvas; True if it was a tool's."""
        if self.mode == NONE:
            if key == Qt.Key.Key_Delete and self.w.selection:
                self.w.delete_selected()            # spec 037, D9
                return True
            if key == Qt.Key.Key_Escape and self.w.selection:
                self.w.select([])
                return True
            return False
        if key == Qt.Key.Key_Escape:
            self.cancel()
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and self.mode == DRAW:
            self.finish()
        elif key == Qt.Key.Key_Backspace and self.drawing is not None:
            self.drawing.undo()
            self._show_preview()
        else:
            return False
        return True

    # ------------------------------------------------------------ drawing
    def point(self, p) -> None:
        if self.mode == CIRCLE:
            if self.circle_centre is None:
                self.circle_centre = p
                self.say(tr("Click or type a point of the circle (or @radius<0)."))
                self._show_preview()
                return
            c, self.circle_centre = self.circle_centre, None
            self.mode = NONE
            self._show_preview()
            got = self.w.do("boundary_circle", type=self.circle_kind, centre=list(c),
                            through=list(p))
            if got is not None:
                self._said_cuts(got)
            self.w.refresh_tools()
            return
        try:
            what = self.drawing.add(p)
        except (tools.EntryError, ValueError) as err:
            self.say(tr(str(err)))
            return
        if what == "closed":
            self.finish()
            return
        self.say({"vertex": tr("Next vertex [a: arc, Enter: finish, Esc: cancel]."),
                  "through": tr("Click or type the end of the arc."),
                  "arc": tr("Next vertex [a: arc, Enter: finish, Esc: cancel].")}[what])
        self._show_preview()

    def start_arc(self) -> None:
        if self.drawing is None:
            return
        if self.drawing.kind in (tools.SECTION_KIND, tools.HEAT_SECTION_KIND):
            self.say(tr("A section has straight sides: no arcs."))
            return
        if self.drawing.kind in tools.AREA_KINDS:
            self.say(tr("An area has straight sides: no arcs."))
            return
        if self.drawing.kind in tools.WATER_KINDS:
            self.say(tr("A water surface has straight sides: no arcs."))
            return
        try:
            self.drawing.start_arc()
        except tools.EntryError as err:
            self.say(tr(str(err)))
            return
        self.say(tr("Click or type a point the arc goes through."))

    def finish(self) -> None:
        if self.drawing is None:
            return
        if self.drawing.kind in (tools.SECTION_KIND, tools.HEAT_SECTION_KIND):
            heat = self.drawing.kind == tools.HEAT_SECTION_KIND
            try:
                args = tools.section_result(self.drawing)
            except tools.EntryError as err:
                self.say(tr(str(err)))
                return
            self.cancel(quiet=True)
            if self.w.do("heat_section_set" if heat else "discharge_section_set",
                         **args) is not None:
                self.say(tr("Heat transfer section added: it does not enter the mesh.") if heat
                         else tr("Discharge section added: it does not enter the mesh."))
            self.w.refresh_tools()
            return
        if self.drawing.kind in tools.WATER_KINDS:
            try:
                args = tools.water_result(self.drawing)
            except tools.EntryError as err:
                self.say(tr(str(err)))
                return
            self.cancel(quiet=True)
            chosen = self.w.ask_water_materials(args["kind"])      # as P07
            if chosen:
                args["materials"] = chosen
            if self.w.do("water_surface_set", **args) is not None:
                self.say(tr("Water surface added, taken by: %s") % ", ".join(chosen)
                         if chosen else
                         tr("Water surface added: Groundwater > Hydraulic Properties gives it "
                            "to the materials."))
            self.w.refresh_tools()
            return
        if self.drawing.kind in tools.AREA_KINDS:
            try:
                args = tools.area_result(self.drawing)
            except tools.EntryError as err:
                self.say(tr(str(err)))
                return
            self.cancel(quiet=True)
            if self.w.do("ssr_area_set", **args) is not None:
                self.say(tr("Area added: it does not enter the mesh."))
            self.w.refresh_tools()
            return
        try:
            args = self.drawing.result()
        except tools.EntryError as err:
            self.say(tr(str(err)))
            return
        self.cancel(quiet=True)
        if args["type"] == md.JOINT:
            # a joint (spec 015): its property and stage are the window's
            got = self.w.joint_drawn(args)
            if got is not None:
                self.say(tr("Structural interface added.") if "interface" in got
                         else tr("Pile added.") if "pile" in got
                         else tr("Joint added, cut with the boundaries it crosses."))
            self.w.refresh_tools()
            return
        got = self.w.do("boundary_add", **args)
        if got is not None:
            self._said_cuts(got)
        self.w.refresh_tools()

    def _said_cuts(self, got: dict) -> None:
        n = len({tuple(c["point"]) for c in got.get("cuts", ())})
        self.say(tr("Boundary added.") if not n else
                 tr("Boundary added; vertices put where it cuts others: %d") % n)

    # ------------------------------------------------------------ the areas
    def _area_at(self, p) -> None:
        """A click of the tools of the areas: the vertex to move and where
        it goes, or the area to delete."""
        m = self.w.session.model
        if m is None:
            return
        if self.mode == MOVE_AREA_VERTEX and self.picked is not None:
            aid, i, _v = self.picked
            self.picked, self.mode = None, NONE
            area = next(a for a in m.ssr_areas if a.id == aid)
            vs = [list(v) for v in area.vertices]
            vs[i] = list(p)
            self.w.do("ssr_area_set", area=aid, vertices=vs)
            self.w.refresh_tools()
            return
        if self.mode == MOVE_AREA_VERTEX:
            hit = tools.pick_area_vertex(m, p, self.tol)
            if hit is None:
                self.say(tr("No vertex of an area within %d pixels of the click.")
                         % int(tools.PICK_PX))
                return
            self.picked = hit
            self.say(tr("Click or type where the vertex goes."))
            return
        aid = tools.area_at(m, p, self.tol)
        if aid is None:
            self.say(tr("No area under the click."))
            return
        self.mode = NONE
        self.w.do("ssr_area_delete", area=aid)
        self.w.refresh_tools()

    # ------------------------------------------------------------ the water
    def _water_at(self, p) -> None:
        """A click of the tools of the water surfaces: the vertex to move
        and where it goes, or the surface to delete."""
        m = self.w.session.model
        if m is None:
            return
        if self.mode == MOVE_WATER_VERTEX and self.picked is not None:
            sid, i, _v = self.picked
            self.picked, self.mode = None, NONE
            vs = [list(v) for v in m.water_surface(sid).vertices]
            vs[i] = list(p)
            self.w.do("water_surface_set", surface=sid, vertices=vs)
            self.w.refresh_tools()
            return
        if self.mode == MOVE_WATER_VERTEX:
            hit = tools.pick_water_vertex(m, p, self.tol)
            if hit is None:
                self.say(tr("No vertex of a water surface within %d pixels of the click.")
                         % int(tools.PICK_PX))
                return
            self.picked = hit
            self.say(tr("Click or type where the vertex goes."))
            return
        sid = tools.water_at(m, p, self.tol)
        if sid is None:
            self.say(tr("No water surface within %d pixels of the click.") % int(tools.PICK_PX))
            return
        self.mode = NONE
        self.w.do("water_surface_delete", surface=sid)
        self.w.refresh_tools()

    # ------------------------------------------------------------ editing
    def _edit_at(self, p, typed: bool = False) -> None:
        m = self.w.session.model
        if m is None:
            return
        if self.mode == MOVE and self.picked is not None:
            bid, _i, v = self.picked
            self.picked = None
            self.mode = NONE
            self.w.do("boundary_edit", boundary=bid, op="move_vertex", point_xy=list(v),
                      to_xy=list(p))
            self.w.refresh_tools()
            return
        tol = 0.0 if typed else self.tol
        if self.mode in (MOVE, DELETE_VERTEX):
            hit = tools.pick_vertex(m, p, tol)
            if hit is None:
                self.say(tr("No vertex within %d pixels of the click.") % int(tools.PICK_PX))
                return
            if self.mode == MOVE:
                self.picked = hit
                self.say(tr("Click or type where the vertex goes."))
                return
            self.mode = NONE
            self.w.do("boundary_edit", boundary=hit[0], op="delete_vertex", index=hit[1])
        else:
            hit = tools.pick_segment(m, p, tol)
            if hit is None:
                self.say(tr("No boundary within %d pixels of the click.") % int(tools.PICK_PX))
                return
            mode, self.mode = self.mode, NONE
            if mode == INSERT:
                self.w.do("boundary_edit", boundary=hit[0], op="insert_vertex", segment=hit[1],
                          point_xy=list(hit[2]))
            else:
                self.w.do("boundary_edit", boundary=hit[0], op="delete")
        self.w.refresh_tools()

    # ------------------------------------------------------------ preview
    def _preview_item(self) -> QGraphicsPathItem:
        """The dashed line of what is being drawn; made again when the
        canvas drew the model again (clearing its scene deletes it)."""
        import shiboken6
        if self._preview is None or not shiboken6.isValid(self._preview):
            item = QGraphicsPathItem()
            pen = QPen(QColor(theme_color("accent")), 1.5, Qt.PenStyle.DashLine)
            pen.setCosmetic(True)
            item.setPen(pen)
            item.setZValue(10)
            self.view.scene().addItem(item)
            self._preview = item
        return self._preview

    def _show_preview(self) -> None:
        self._give_reference()
        self._preview_item()
        path = QPainterPath()
        pts = []
        if self.drawing is not None and self.drawing.drawn is not None:
            pts = paths.boundary_line(md.Boundary("", self.drawing.kind, self.drawing.vertices,
                                                  self.drawing.closed, self.drawing.drawn.segments))
        elif self.circle_centre is not None:
            pts = [self.circle_centre]
        elif self.mode == BOLT and self.bolt_head is not None:
            pts = [self.bolt_head]
        if pts:
            path.moveTo(QPointF(*pts[0]))
            for q in pts[1:]:
                path.lineTo(QPointF(*q))
            if self.cursor is not None and not (self.drawing and self.drawing.closed):
                path.lineTo(QPointF(*self.cursor))
        self._preview_item().setPath(path)
