# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
Entering geometry, without Qt (spec 006, T22; D10, D12; guide §8): what a
typed point means, a boundary being drawn, and finding the vertex or the
segment under the cursor.

**A typed point** is read by the status bar's X, Y field
(``ogr_ui.point_entry.read_point``, OGR GUI 0.1.3, which took this
program's reading of D10 and D12): absolute (``x, y``), relative to the
reference the tools give (``@dx, dy``) or polar from it (``@d<angle``,
degrees anticlockwise from +x). Since OGR GUI 0.2.0 the comma parts x from
y and the point is the decimal mark, nothing else (D12 as the owner
modified it on 2026-11-28). Until v0.0.15 the reading was here
(``parse_point``).

**A boundary being drawn** (``BoundaryDrawing``) collects vertices by clicks
or typed points, and arcs by three points (the last vertex, one through
which it passes, its end); an arc of half a circle or more is two segments
(``model.shapes``). A point on the first vertex closes it. Each step can be
undone. What it gives is what ``boundary_add`` takes.

**Picking** (``pick_vertex``, ``pick_segment``) works in pixels of the
screen, turned into model units by the zoom: a click 2 px off a segment
when zoomed out picks it (the reference program picked nothing, and said
nothing, P13).

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from ...model import model as md
from ...model import shapes

Point = tuple[float, float]

#: how far from a vertex or a segment a click still picks it, in pixels
PICK_PX = 8.0


class EntryError(ValueError):
    """A step of drawing that cannot be taken; ``message`` is English for
    ``tr()``."""


@dataclass
class BoundaryDrawing:
    """A boundary being drawn (see the module's notes)."""
    kind: str
    states: list = field(default_factory=list)      # the Drawn after each step
    arc_through: Point | None = None
    arc_mode: bool = False

    @property
    def drawn(self) -> shapes.Drawn | None:
        return self.states[-1] if self.states else None

    @property
    def vertices(self) -> tuple[Point, ...]:
        return self.drawn.vertices if self.drawn else ()

    @property
    def last(self) -> Point | None:
        return self.vertices[-1] if self.vertices else None

    @property
    def closed(self) -> bool:
        return bool(self.drawn and self.drawn.closed)

    def start_arc(self) -> None:
        """The next two points draw an arc from the last vertex: through the
        first, ending at the second."""
        if self.last is None:
            raise EntryError("An arc starts at a vertex: give the first vertex before it.")
        self.arc_mode, self.arc_through = True, None

    def add(self, p: Point) -> str:
        """Add a point; what it did: ``vertex``, ``through`` (the middle of
        an arc), ``arc`` or ``closed``. A point on the first vertex closes
        the boundary (three vertices at least)."""
        p = (float(p[0]), float(p[1]))
        if self.closed:
            raise EntryError("The boundary is closed: finish it, or undo the last step.")
        if self.drawn is None:
            self.states.append(shapes.Drawn.start(p))
            return "vertex"
        if self.arc_mode:
            if self.arc_through is None:
                if p == self.last:
                    raise EntryError("The point an arc goes through cannot be its start.")
                self.arc_through = p
                return "through"
            piece = shapes.arc_three_points(self.last, self.arc_through, p)
            self.states.append(self.drawn.arc_to(piece))
            self.arc_mode, self.arc_through = False, None
            return "closed" if self.closed else "arc"
        if p == self.last:
            raise EntryError("That point is the last vertex already.")
        if p == self.vertices[0] and len(self.vertices) >= 3:
            self.states.append(shapes.Drawn(self.drawn.vertices, self.drawn.segments, True))
            return "closed"
        if p in self.vertices:
            raise EntryError("That point is a vertex of this boundary already.")
        self.states.append(self.drawn.line_to(p))
        return "vertex"

    def undo(self) -> bool:
        if self.arc_mode:
            self.arc_mode, self.arc_through = False, None
            return True
        if self.states:
            self.states.pop()
            return True
        return False

    def result(self) -> dict:
        """The arguments of ``boundary_add`` for what is drawn."""
        d = self.drawn
        if d is None:
            raise EntryError("Nothing is drawn yet.")
        closed = d.closed or self.kind in md.CLOSED_KINDS
        need = 3 if closed else 2
        if len(d.vertices) < need:
            raise EntryError("A closed boundary needs three vertices, an open one two.")
        return {"type": self.kind, "points_xy": [list(v) for v in d.vertices],
                "closed": closed,
                "arcs": [{"segment": s.index, "centre": list(s.arc)} for s in d.segments]}


# ------------------------------------------------------------- picking
def pick_vertex(m: md.Model, p: Point, tol: float):
    """(boundary id, index, vertex) of the vertex nearest ``p`` within
    ``tol`` model units, or None."""
    best = None
    for b in m.boundaries:
        for i, v in enumerate(b.vertices):
            d = math.dist(v, p)
            if d <= tol and (best is None or d < best[0]):
                best = (d, b.id, i, v)
    return None if best is None else best[1:]


def _on_segment(a: Point, b: Point, arc: Point | None, p: Point) -> tuple[float, Point] | None:
    """(distance, foot) of ``p`` to the segment (or its arc), or None when
    the foot falls outside it."""
    if arc is None:
        dx, dy = b[0] - a[0], b[1] - a[1]
        L2 = dx * dx + dy * dy
        if L2 == 0.0:
            return None
        t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2
        if not 0.0 < t < 1.0:
            return None
        foot = (a[0] + t * dx, a[1] + t * dy)
        return math.dist(p, foot), foot
    r = math.dist(a, arc)
    ang = math.atan2(p[1] - arc[1], p[0] - arc[0])
    foot = (arc[0] + r * math.cos(ang), arc[1] + r * math.sin(ang))
    t0 = math.atan2(a[1] - arc[1], a[0] - arc[0])
    t1 = math.atan2(b[1] - arc[1], b[0] - arc[0])
    sweep = (t1 - t0 + math.pi) % (2 * math.pi) - math.pi
    rel = (ang - t0 + math.pi) % (2 * math.pi) - math.pi
    if not (0.0 < rel / sweep < 1.0 if sweep else False):
        return None
    return math.dist(p, foot), foot


def pick_segment(m: md.Model, p: Point, tol: float):
    """(boundary id, segment index, the point on it nearest ``p``) of the
    segment nearest ``p`` within ``tol``, or None. The point is on the arc
    of an arc segment."""
    best = None
    for b in m.boundaries:
        for k in range(b.n_segments):
            a, c = b.segment(k)
            attr = b.attr(k)
            got = _on_segment(a, c, attr.arc if attr is not None else None, p)
            if got is not None and got[0] <= tol and (best is None or got[0] < best[0]):
                best = (got[0], b.id, k, got[1])
    return None if best is None else best[1:]


#: how far from a boundary a typed point is still on it, of the model's size
#: (spec 040, D24: a point typed with two or three decimals on a sloping side)
TYPED_TOL = 1e-4


def typed_tol(m: md.Model) -> float:
    """``TYPED_TOL`` of the diagonal of the model's box, in model units."""
    pts = [v for b in m.boundaries for v in b.vertices]
    if not pts:
        return 0.0
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return TYPED_TOL * math.hypot(max(xs) - min(xs), max(ys) - min(ys))


# ------------------------------------------------------ transforming by clicks
#: what two points do to the boundaries selected (spec 040, D26)
TRANSLATE, COPY, ROTATE, SCALE = "translate", "copy", "rotate", "scale"


@dataclass
class Transforming:
    """A transformation by clicks: what it does and its first point (the base
    point of a move or a copy, the pivot of a turn or a scale)."""
    what: str
    base: Point | None = None

    def angle(self, p: Point) -> float:
        """The angle of the line from the pivot to ``p``, degrees from +x,
        counter-clockwise: how much the second point of a turn turns."""
        return math.degrees(math.atan2(p[1] - self.base[1], p[0] - self.base[0]))

    def arguments(self, p: Point | None = None, number: float | None = None) -> dict | None:
        """What ``boundary_edit`` takes with the second point ``p`` or with a
        number typed (the angle of a turn, the factor of a scale); None when
        what was given does not say it."""
        if self.what in (TRANSLATE, COPY):
            return None if p is None else {"dx": p[0] - self.base[0], "dy": p[1] - self.base[1]}
        if self.what == ROTATE:
            if number is None and (p is None or p == self.base):
                return None
            return {"centre": list(self.base), "angle": self.angle(p) if number is None else number}
        return (None if number is None or not number > 0.0 else
                {"centre": list(self.base), "sx": number})

    def moved(self, v: Point, p: Point) -> Point:
        """Where the point ``v`` goes with the cursor at ``p``, to draw it."""
        bx, by = self.base
        if self.what in (TRANSLATE, COPY):
            return v[0] + p[0] - bx, v[1] + p[1] - by
        if self.what == ROTATE:
            a = math.radians(self.angle(p))
            c, s = math.cos(a), math.sin(a)
            return (bx + c * (v[0] - bx) - s * (v[1] - by), by + s * (v[0] - bx) + c * (v[1] - by))
        return v


# ------------------------------------------------- the areas of the strength reduction
#: the kinds a drawing may have for an area of the SSR (spec 009, T16), and the area's kind
AREA_KINDS = {"ssr_search": md.SSR_SEARCH, "ssr_exclusion": md.SSR_EXCLUSION}


def pick_bolt(m: md.Model, p: Point, tol: float) -> int | None:
    """The bolt (its index) nearest ``p`` within ``tol``, the last placed
    first when two are as near (spec 014)."""
    best, found = tol, None
    for k in range(len(m.bolts) - 1, -1, -1):
        (ax, ay), (bx, by) = m.bolts[k].head, m.bolts[k].tail
        dx, dy = bx - ax, by - ay
        size = dx * dx + dy * dy
        t = 0.0 if size == 0.0 else min(1.0, max(0.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / size))
        d = math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)
        if d < best:
            best, found = d, k
    return found


def area_result(drawing: BoundaryDrawing) -> dict:
    """The arguments of ``ssr_area_set`` for an area drawn: a closed polygon
    of straight sides (spec 009, D12)."""
    d = drawing.drawn
    if d is None:
        raise EntryError("Nothing is drawn yet.")
    if len(d.vertices) < 3:
        raise EntryError("An area needs three vertices.")
    return {"kind": AREA_KINDS[drawing.kind], "vertices": [list(v) for v in d.vertices]}


def pick_area_vertex(m: md.Model, p: Point, tol: float):
    """(area id, index, vertex) of the vertex of an area nearest ``p``
    within ``tol``, or None."""
    best = None
    for a in m.ssr_areas:
        for i, v in enumerate(a.vertices):
            d = math.dist(v, p)
            if d <= tol and (best is None or d < best[0]):
                best = (d, a.id, i, v)
    return None if best is None else best[1:]


def _inside(poly, p: Point) -> bool:
    """Whether ``p`` is inside the polygon (crossing number)."""
    inside = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > p[1]) != (y1 > p[1]):
            if p[0] < x0 + (p[1] - y0) * (x1 - x0) / (y1 - y0):
                inside = not inside
    return inside


def _area(poly) -> float:
    return 0.5 * abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])))


# ------------------------------------------------------------- the water
#: the kinds a drawing may have for a water surface (spec 010, T11), and its kind
WATER_KINDS = {"water_table": md.WATER_TABLE, "piezometric": md.PIEZOMETRIC}


def water_result(drawing: BoundaryDrawing) -> dict:
    """The arguments of ``water_surface_set`` for a water surface drawn:
    an open polyline of straight sides, two vertices or more (spec 010,
    D3)."""
    d = drawing.drawn
    if d is None:
        raise EntryError("Nothing is drawn yet.")
    if d.closed:
        raise EntryError("A water surface is open: undo the last step.")
    if len(d.vertices) < 2:
        raise EntryError("A water surface needs two vertices.")
    return {"kind": WATER_KINDS[drawing.kind], "vertices": [list(v) for v in d.vertices]}


#: the kind a drawing has for a discharge section (spec 017, T11) and for a heat transfer
#: section (spec 029, T8)
SECTION_KIND = "discharge_section"
HEAT_SECTION_KIND = "heat_section"


def section_result(drawing: BoundaryDrawing) -> dict:
    """The arguments of ``discharge_section_set`` (or ``heat_section_set``)
    for a section drawn: an open polyline of straight sides, two vertices or
    more (spec 017, D10; spec 029, D19)."""
    d = drawing.drawn
    if d is None:
        raise EntryError("Nothing is drawn yet.")
    if d.closed:
        raise EntryError("A section is open: undo the last step.")
    if len(d.vertices) < 2:
        raise EntryError("A section needs two vertices.")
    return {"vertices": [list(v) for v in d.vertices]}


def pick_water_vertex(m: md.Model, p: Point, tol: float):
    """(surface id, index, vertex) of the vertex of a water surface
    nearest ``p`` within ``tol``, or None."""
    best = None
    for s in m.water_surfaces:
        for i, v in enumerate(s.vertices):
            d = math.dist(v, p)
            if d <= tol and (best is None or d < best[0]):
                best = (d, s.id, i, v)
    return None if best is None else best[1:]


def water_at(m: md.Model, p: Point, tol: float):
    """The id of the water surface within ``tol`` of ``p`` (the nearest),
    or None."""
    best = None
    for s in m.water_surfaces:
        vs = list(s.vertices)
        for q, r in zip(vs, vs[1:]):
            got = _on_segment(q, r, None, p)
            d = min([math.dist(q, p), math.dist(r, p)] + ([got[0]] if got else []))
            if d <= tol and (best is None or d < best[0]):
                best = (d, s.id)
    return None if best is None else best[1]


def area_at(m: md.Model, p: Point, tol: float):
    """The id of the area under ``p``: on its outline within ``tol``, or
    inside it (the smallest that has it); None."""
    for a in m.ssr_areas:
        vs = list(a.vertices)
        for q, r in zip(vs, vs[1:] + vs[:1]):
            got = _on_segment(q, r, None, p)
            if (got is not None and got[0] <= tol) or math.dist(q, p) <= tol:
                return a.id
    holding = [a for a in m.ssr_areas if _inside(list(a.vertices), p)]
    return min(holding, key=lambda a: _area(list(a.vertices))).id if holding else None
