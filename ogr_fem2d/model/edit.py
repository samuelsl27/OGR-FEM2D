# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The edits of a model, as pure functions: a model in, a new model out (spec
006, RF-1, RF-7). The operations and the interface apply them through
``history.Document.edit``, which makes each one a step to undo (RF-8).

A model being drawn is not yet a valid model (it may have no external
boundary, or a region without its material): an edit checks what it is
given and what it touches, and leaves the problems of the whole model to
``model.problems``, which the interface lists. What an edit refuses, it
refuses with ``ModelError`` naming the argument or the object.

The boundaries and their vertices (T2):

* ``add_boundary``, ``delete_boundary``, ``rename_boundary``,
  ``set_boundary_kind``, ``set_closed``, ``translate_boundary``;
* ``move_vertex``, ``insert_vertex``, ``delete_vertex``;
* ``set_arc``, ``set_divisions``: the attributes of one segment.

The rest (T5): ``add_material``, ``set_material``, ``delete_material``;
``set_field``; ``add_condition``, ``set_condition``, ``delete_condition``,
``set_default_restraint``; ``add_distributed_load``, ``add_point_load``,
``set_load``, ``delete_load``; ``set_mesh_settings``; ``set_solver`` (spec
007, D9); ``set_analysis``,
``set_units``, ``set_summary``; the water (spec 010, D3):
``set_water_surface``, ``delete_water_surface``, ``set_hydraulic`` (the
water of a material), ``set_water``, ``set_water_grid``; and the free ids of
what is new. The stages
and the assignments are ``stages``'s. These are refused when they add a
problem to the model (``model.refuse_new_problems``), not because the model
had one before.

Boundaries meet only at the vertices they share (spec 004, D15), and a
vertex is shared by having the same coordinates. So:

* moving a vertex moves it in every boundary that has it, and with it every
  span end, vertex condition and point load that names it: the boundaries
  stay joined and nothing is left pointing at a point that is gone;
* a vertex inserted on a side goes into every boundary that has that side;
* an edit that would pull shared geometry apart (translating a boundary that
  shares a vertex, deleting a vertex next to a shared side) is refused, and
  the error names the other boundary;
* an edit that would leave an arc off its circle (moving a vertex of an
  arc, deleting a vertex next to one) is refused: the arc is taken off first
  with ``set_arc``, so nothing changes shape without being asked;
* nothing that depends on a boundary is removed without being asked:
  deleting a boundary with conditions or loads on it is refused unless
  ``with_dependents`` says to take them too.

The mesh is kept: an edit of the geometry makes it the mesh of another
geometry, which ``translate.context`` refuses to calculate with, saying so
(spec 004, RF-11; the reference program deleted it, P10).

Author: Samuel Sáez López
"""
from __future__ import annotations

from dataclasses import replace

from ogr_core.materials.palette import next_material_color

from ..engine.model import Problem
from ..mesh import geometry as g
from ..mesh import _trig
from . import model as md

Point = tuple[float, float]

#: The rules of what the edits refuse (the model's own, md.RULES, besides).
RULES = ("boundary_unknown", "vertex_unknown", "segment_unknown", "not_on_segment",
         "vertex_taken", "shared_vertex", "shared_side", "arc_vertex", "divisions_vertex",
         "in_use", "argument", "material_unknown", "condition_unknown", "load_unknown",
         "water_surface_unknown")

#: The prefix of the ids ``next_id`` gives, by kind of boundary.
ID_PREFIX = {md.EXTERNAL: "ext", md.MATERIAL: "mat", md.EXCAVATION: "exc", md.STAGE: "stg",
             md.JOINT: "jnt", md.TENSION_CRACK: "crk"}


def _fail(rule: str, where: str, message: str):
    raise md.ModelError([Problem(rule, where, message)])


def _pt(p) -> Point:
    return (float(p[0]), float(p[1]))


def _boundary(m: md.Model, boundary_id: str) -> md.Boundary:
    b = m.boundary(boundary_id)
    if b is None:
        known = ", ".join(repr(x.id) for x in m.boundaries) or "none"
        _fail("boundary_unknown", f"boundary {boundary_id!r}",
              f"does not exist (the boundaries are: {known})")
    return b


def _put(m: md.Model, b: md.Boundary) -> md.Model:
    return replace(m, boundaries=tuple(b if x.id == b.id else x for x in m.boundaries))


def _check(m: md.Model, b: md.Boundary) -> md.Boundary:
    """The problems of ``b`` alone (its kind, vertices, closure, segment
    attributes, the axis), with the model's own rules; and its id unique."""
    found: list[Problem] = []
    add = lambda rule, where, message: found.append(Problem(rule, where, message))
    md._boundary_problems(md.Model(analysis=m.analysis, boundaries=(b,),
                                   interfaces=tuple(x for x in m.interfaces
                                                    if x.boundary == b.id)), add)
    found = [p for p in found if p.rule != "external"]
    if sum(1 for x in m.boundaries if x.id == b.id) > 1:
        found.append(Problem("boundary_id", md.boundary_name(b), "the id is repeated"))
    if found:
        raise md.ModelError(found)
    return b


def _segment(b: md.Boundary, k) -> int:
    if not (md._int(k) and 0 <= k < b.n_segments):
        _fail("segment_unknown", f"{md.boundary_name(b)}, segment {k!r}",
              f"there is no such segment (it has {b.n_segments}, from 0)")
    return k


def _vertex_index(b: md.Boundary, index) -> int:
    if not (md._int(index) and 0 <= index < len(b.vertices)):
        _fail("vertex_unknown", f"{md.boundary_name(b)}, vertex {index!r}",
              f"there is no such vertex (it has {len(b.vertices)}, from 0)")
    return index


def _scale(m: md.Model, *extra: Point) -> float:
    pts = [v for b in m.boundaries for v in b.vertices] + list(extra)
    if not pts:
        return 1.0
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return _trig.norm(max(xs) - min(xs), max(ys) - min(ys)) or 1.0


def _segments_touching(b: md.Boundary, i: int) -> list[int]:
    """The segments of ``b`` that have vertex i at an end."""
    n = len(b.vertices)
    out = []
    if b.closed or i > 0:
        out.append((i - 1) % n)
    if b.closed or i < n - 1:
        out.append(i)
    return sorted(set(out))


def _side(b: md.Boundary, k: int) -> frozenset:
    p, q = b.segment(k)
    return frozenset((_pt(p), _pt(q)))


def _attrs_renumbered(b: md.Boundary, change) -> tuple[md.SegmentAttr, ...]:
    """The segment attributes of ``b`` with ``change(attr)`` giving a list of
    the attributes it becomes (renumbered, or split, or none)."""
    out = []
    for s in b.segments:
        out.extend(change(s))
    return tuple(sorted(out, key=lambda s: s.index))


# ---------------------------------------------------------- the boundaries
def next_id(m: md.Model, kind: str) -> str:
    """A free id for a new boundary of ``kind``: its prefix and the first
    number not taken (``ext1``, ``exc2``…)."""
    prefix = ID_PREFIX.get(kind, "b")
    taken = {b.id for b in m.boundaries}
    k = 1
    while f"{prefix}{k}" in taken:
        k += 1
    return f"{prefix}{k}"


def add_boundary(m: md.Model, kind: str, vertices, closed: bool | None = None,
                 segments=(), boundary_id: str | None = None, name: str = "") -> md.Model:
    """A new boundary at the end of the model. ``closed`` by default as its
    kind asks (external and excavation closed, the others open); the id, by
    default ``next_id``. Refused if the boundary breaks a rule of its own
    (the model's rules), or if its id is taken."""
    if closed is None:
        closed = kind in md.CLOSED_KINDS
    bid = next_id(m, kind) if boundary_id is None else boundary_id
    b = md.Boundary(bid, kind, tuple(_pt(v) for v in vertices), bool(closed),
                    tuple(segments), name)
    out = replace(m, boundaries=m.boundaries + (b,))
    _check(out, b)
    return out


def add_external_around(m: md.Model, left: float, right: float, bottom: float, top: float,
                        boundary_id: str | None = None) -> md.Model:
    """The external boundary as a rectangle around every boundary drawn, its
    arcs included, at the margins given (spec 042, D12). None of them has a
    default: how far the boundary is changes the result, and there is no
    source for a rule (006, D18)."""
    if any(b.kind == md.EXTERNAL for b in m.boundaries):
        _fail("external", "the model", "has an external boundary already")
    if not m.boundaries:
        _fail("external", "the model", "has no boundary to put the external one around")
    for name, v in (("left", left), ("right", right), ("bottom", bottom), ("top", top)):
        if not (md._finite(v) and v >= 0.0):
            _fail("external", f"the margin {name!r}", f"{v!r} is not a number >= 0")
    xs, ys = [], []
    for b in m.boundaries:
        for k in range(b.n_segments):
            p, q = (_pt(v) for v in b.segment(k))
            xs += [p[0], q[0]]
            ys += [p[1], q[1]]
            attr = b.attr(k)
            if attr is None or attr.arc is None:
                continue
            arc = g._ArcGeo(p, q, _pt(attr.arc))
            for dx, dy in ((1.0, 0.0), (-1.0, 0.0), (0.0, 1.0), (0.0, -1.0)):
                e = (arc.c[0] + arc.r * dx, arc.c[1] + arc.r * dy)
                if arc.on_open_arc(e, 0.0):
                    xs.append(e[0])
                    ys.append(e[1])
    x0, x1 = min(xs) - left, max(xs) + right
    y0, y1 = min(ys) - bottom, max(ys) + top
    return add_boundary(m, md.EXTERNAL, ((x0, y0), (x1, y0), (x1, y1), (x0, y1)),
                        boundary_id=boundary_id)


def _dependents(m: md.Model, b: md.Boundary) -> tuple[list[int], list[int]]:
    """The conditions and the loads that would be left without ``b``: those
    on a span of it, and those at a vertex that only it has."""
    only = _only(m, b)
    conds = [k for k, c in enumerate(m.conditions) if _on(b, c, only)]
    lds = [k for k, ld in enumerate(m.loads)
           if (isinstance(ld, md.DistributedLoad) and ld.span.boundary == b.id)
           or (isinstance(ld, md.PointLoad) and ld.vertex in only)]
    return conds, lds


def _only(m: md.Model, b: md.Boundary) -> set:
    """The vertices of ``b`` no other boundary has."""
    others = {v for x in m.boundaries if x.id != b.id for v in x.vertices}
    return set(b.vertices) - others


def _on(b: md.Boundary, c, only: set) -> bool:
    """Whether a condition (mechanical or of the flow) is on a span of
    ``b`` or at a vertex only it has."""
    return (c.span is not None and c.span.boundary == b.id) or c.vertex in only


def _flow_on(m: md.Model, b: md.Boundary) -> list[int]:
    """The flow conditions on a span of ``b`` or at a vertex only it has
    (spec 017)."""
    only = _only(m, b)
    return [k for k, c in enumerate(m.flow_conditions) if _on(b, c, only)]


def _dynamics_on(m: md.Model, b: md.Boundary) -> tuple[list[int], list[int]]:
    """The dynamic loads and the dynamic boundaries on a span of ``b`` or
    at a vertex only it has (spec 028)."""
    only = _only(m, b)
    return tuple([k for k, c in enumerate(items) if _on(b, c, only)]
                 for items in (m.dynamics.loads, m.dynamics.boundaries))


def _heat_on(m: md.Model, b: md.Boundary) -> list[int]:
    """The thermal conditions on a span of ``b`` or at a vertex only it has
    (spec 029)."""
    only = _only(m, b)
    return [k for k, c in enumerate(m.thermal_conditions) if _on(b, c, only)]


def _liners_on(m: md.Model, b: md.Boundary) -> list[int]:
    """The liners on a span of ``b`` (spec 013)."""
    return [k for k, ln in enumerate(m.liners) if ln.span.boundary == b.id]


def delete_boundary(m: md.Model, boundary_id: str, with_dependents: bool = False) -> md.Model:
    """The model without the boundary. If conditions or loads depend on it,
    refused, unless ``with_dependents``: then they go too."""
    b = _boundary(m, boundary_id)
    conds, lds = _dependents(m, b)
    lns = _liners_on(m, b)
    flows = _flow_on(m, b)
    dyn, bounds = _dynamics_on(m, b)
    heat = _heat_on(m, b)
    if (conds or lds or lns or flows or dyn or bounds or heat) and not with_dependents:
        names = ([f"condition {k}" for k in conds] + [f"load {k}" for k in lds]
                 + [f"liner {k}" for k in lns] + [f"flow condition {k}" for k in flows]
                 + [f"dynamic load {k}" for k in dyn]
                 + [f"dynamic boundary {k}" for k in bounds]
                 + [f"thermal condition {k}" for k in heat])
        _fail("in_use", md.boundary_name(b),
              f"{', '.join(names)} depend on it: delete them first, or delete it with "
              "its dependents")
    return replace(m, boundaries=tuple(x for x in m.boundaries if x.id != b.id),
                   joints=tuple(j for j in m.joints if j.boundary != b.id),
                   interfaces=tuple(x for x in m.interfaces if x.boundary != b.id),
                   piles=tuple(x for x in m.piles if x.boundary != b.id),
                   conditions=tuple(c for k, c in enumerate(m.conditions) if k not in conds),
                   loads=tuple(ld for k, ld in enumerate(m.loads) if k not in lds),
                   liners=tuple(ln for k, ln in enumerate(m.liners) if k not in lns),
                   flow_conditions=tuple(c for k, c in enumerate(m.flow_conditions)
                                         if k not in flows),
                   tension_cracks=tuple(c for c in m.tension_cracks if c.boundary != b.id),
                   thermal_conditions=tuple(c for k, c in enumerate(m.thermal_conditions)
                                            if k not in heat),
                   dynamics=replace(
                       m.dynamics,
                       loads=tuple(x for k, x in enumerate(m.dynamics.loads) if k not in dyn),
                       boundaries=tuple(x for k, x in enumerate(m.dynamics.boundaries)
                                        if k not in bounds)))


def rename_boundary(m: md.Model, boundary_id: str, name: str) -> md.Model:
    return _put(m, replace(_boundary(m, boundary_id), name=str(name)))


def set_boundary_kind(m: md.Model, boundary_id: str, kind: str) -> md.Model:
    """The boundary becomes one of another kind (an open one cannot become
    external or an excavation: those are closed)."""
    b = replace(_boundary(m, boundary_id), kind=kind)
    out = _put(m, b)
    if kind != md.TENSION_CRACK:
        # the water of a crack goes with it (spec 020)
        out = replace(out, tension_cracks=tuple(c for c in out.tension_cracks
                                                if c.boundary != b.id))
    _check(out, b)
    return out


def set_closed(m: md.Model, boundary_id: str, closed: bool) -> md.Model:
    """Close an open boundary (a segment from its last vertex to its first)
    or open a closed one (its last segment goes, and with it its
    attributes). External and excavation boundaries stay closed."""
    b = _boundary(m, boundary_id)
    if bool(closed) == b.closed:
        return m
    last = len(b.vertices) - 1
    segs = b.segments if closed else tuple(s for s in b.segments if s.index != last)
    nb = replace(b, closed=bool(closed), segments=segs)
    out = _put(m, nb)
    _check(out, nb)
    return out


def translate_boundary(m: md.Model, boundary_id: str, dx: float, dy: float) -> md.Model:
    """The boundary moved by (dx, dy), its arc centres with it, and the span
    ends, vertex conditions and point loads at its vertices. Refused if it
    shares a vertex with another boundary (moving it would pull them
    apart)."""
    b = _boundary(m, boundary_id)
    if not md._finite(dx, dy):
        _fail("boundary", md.boundary_name(b), f"({dx!r}, {dy!r}) is not two finite numbers")
    return _transformed(m, b, lambda p: (p[0] + float(dx), p[1] + float(dy)))


def _transformed(m: md.Model, b: md.Boundary, f) -> md.Model:
    """``b`` with every vertex and arc centre taken through ``f`` (a
    similarity: arcs stay arcs), and what is at its vertices with them
    (spec 037, D10). Refused if it shares a vertex with another boundary."""
    for x in m.boundaries:
        if x.id != b.id and set(x.vertices) & set(b.vertices):
            _fail("shared_vertex", md.boundary_name(b),
                  f"shares a vertex with {md.boundary_name(x)}: moving it would pull them apart")
    moved = {v: f(v) for v in b.vertices}
    nb = replace(b, vertices=tuple(moved[v] for v in b.vertices),
                 segments=tuple(replace(s, arc=None if s.arc is None else f(s.arc))
                                for s in b.segments))
    out = _moved_references(_put(m, nb), moved, only=b.id)
    _check(out, nb)
    return out


def rotate_boundary(m: md.Model, boundary_id: str, pivot, angle_deg: float) -> md.Model:
    """The boundary turned ``angle_deg`` (counter-clockwise) about
    ``pivot``, with what is at its vertices (spec 037, D10)."""
    import math
    b = _boundary(m, boundary_id)
    px, py = _pt(pivot)
    if not md._finite(px, py, angle_deg):
        _fail("boundary", md.boundary_name(b), "the pivot and the angle must be finite numbers")
    quarter = float(angle_deg) / 90.0
    if quarter == round(quarter):                # a right angle: exact, no 6e-16 left
        c, s = ((1.0, 0.0), (0.0, 1.0), (-1.0, 0.0), (0.0, -1.0))[int(round(quarter)) % 4]
    else:
        c, s = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))
    return _transformed(m, b, lambda p: (px + c * (p[0] - px) - s * (p[1] - py),
                                         py + s * (p[0] - px) + c * (p[1] - py)))


def scale_boundary(m: md.Model, boundary_id: str, pivot, sx: float,
                   sy: float | None = None) -> md.Model:
    """The boundary scaled by ``sx`` along x and ``sy`` along y (``sx`` when
    not given) about ``pivot`` (spec 037, D10). An arc stays an arc only
    under a uniform factor: with arcs, ``sx`` and ``sy`` must be equal."""
    b = _boundary(m, boundary_id)
    sy = sx if sy is None else sy
    px, py = _pt(pivot)
    if not md._finite(px, py, sx, sy) or sx <= 0.0 or sy <= 0.0:
        _fail("boundary", md.boundary_name(b), "the factors must be positive numbers")
    if sx != sy and any(s.arc is not None for s in b.segments):
        _fail("boundary", md.boundary_name(b),
              "has arcs: only a uniform factor keeps an arc an arc")
    return _transformed(m, b, lambda p: (px + sx * (p[0] - px), py + sy * (p[1] - py)))


def copy_boundary(m: md.Model, boundary_id: str, dx: float, dy: float) -> tuple[md.Model, str]:
    """A copy of the boundary moved by (dx, dy), with its arcs and its
    segment attributes, a new boundary of the same kind (spec 037, D10):
    the model and the copy's id. Nothing at its vertices is copied."""
    b = _boundary(m, boundary_id)
    if not md._finite(dx, dy):
        _fail("boundary", md.boundary_name(b), f"({dx!r}, {dy!r}) is not two finite numbers")
    shift = lambda p: (p[0] + float(dx), p[1] + float(dy))
    bid = next_id(m, b.kind)
    out = add_boundary(m, b.kind, [shift(v) for v in b.vertices], b.closed,
                       tuple(replace(s, arc=None if s.arc is None else shift(s.arc))
                             for s in b.segments), bid, "")
    return out, bid


def set_vertices(m: md.Model, boundary_id: str, vertices) -> md.Model:
    """The boundary's vertices written again, as a table gives them (spec
    037, D10: Edit Coordinates). With as many vertices as before, each keeps
    its segment attributes and what is at it moves with it; with another
    number, the segment attributes go (arcs, divisions), and it is refused
    if a condition or a load is on it (they would lose their place)."""
    b = _boundary(m, boundary_id)
    new = tuple(_pt(v) for v in vertices)
    if len(new) == len(b.vertices):
        moved = dict(zip(b.vertices, new))
        for x in m.boundaries:
            if x.id != b.id and any(v in moved and moved[v] != v for v in x.vertices):
                _fail("shared_vertex", md.boundary_name(b),
                      f"shares a moved vertex with {md.boundary_name(x)}")
        nb = replace(b, vertices=new)
        out = _moved_references(_put(m, nb), moved, only=b.id)
        _check(out, nb)
        return out
    conds, lds = _dependents(m, b)
    if conds or lds:
        _fail("boundary", md.boundary_name(b),
              "has conditions or loads on it: change its vertices one by one, or delete them")
    nb = replace(b, vertices=new, segments=())
    out = _put(m, nb)
    _check(out, nb)
    return out


# ------------------------------------------------------------- the vertices
def _moved_references(m: md.Model, moved: dict, only: str | None = None) -> md.Model:
    """Span ends, vertex conditions and point loads at a moved vertex follow
    it (span ends of boundary ``only`` alone, when it is given)."""
    def span(s: md.Span) -> md.Span:
        if only is not None and s.boundary != only:
            return s
        return replace(s, start=moved.get(s.start, s.start), end=moved.get(s.end, s.end))

    conds = tuple(replace(c, span=span(c.span)) if c.span is not None
                  else replace(c, vertex=moved.get(c.vertex, c.vertex)) for c in m.conditions)
    lds = tuple(replace(ld, span=span(ld.span)) if isinstance(ld, md.DistributedLoad)
                else replace(ld, vertex=moved.get(ld.vertex, ld.vertex)) for ld in m.loads)
    lns = tuple(replace(ln, span=span(ln.span),
                        hinges=tuple(moved.get(h, h) for h in ln.hinges)) for ln in m.liners)
    flows = tuple(replace(c, span=span(c.span)) if c.span is not None
                  else replace(c, vertex=moved.get(c.vertex, c.vertex)) for c in m.flow_conditions)
    def placed(c):
        return (replace(c, span=span(c.span)) if c.span is not None
                else replace(c, vertex=moved.get(c.vertex, c.vertex)))
    dynamics = replace(m.dynamics, loads=tuple(placed(c) for c in m.dynamics.loads),
                       boundaries=tuple(placed(c) for c in m.dynamics.boundaries))
    return replace(m, conditions=conds, loads=lds, liners=lns, flow_conditions=flows,
                   dynamics=dynamics,
                   thermal_conditions=tuple(placed(c) for c in m.thermal_conditions))


def move_vertex(m: md.Model, point, to) -> md.Model:
    """The vertex at ``point`` moved to ``to``, in every boundary that has
    it, with the span ends, vertex conditions and point loads that name it.
    Refused if no boundary has it, if a vertex is at ``to`` already, or if a
    segment of an arc ends at it (the arc would leave its circle)."""
    p, q = _pt(point), _pt(to)
    if not md._finite(*q):
        _fail("boundary", f"vertex {p}", f"the new place {to!r} is not two finite numbers")
    holders = [b for b in m.boundaries if p in b.vertices]
    if not holders:
        _fail("vertex_unknown", f"vertex {p}", "is not a vertex of any boundary")
    if q == p:
        return m
    if any(q in b.vertices for b in m.boundaries):
        _fail("vertex_taken", f"vertex {p}",
              f"there is a vertex at {q} already: two vertices cannot be put in one place")
    for b in holders:
        i = b.vertices.index(p)
        for k in _segments_touching(b, i):
            a = b.attr(k)
            if a is not None and a.arc is not None:
                _fail("arc_vertex", f"{md.boundary_name(b)}, vertex {i}",
                      f"segment {k} is an arc: moving its end would take it off its circle "
                      "(take the arc off first)")
    out = replace(m, boundaries=tuple(
        replace(b, vertices=tuple(q if v == p else v for v in b.vertices)) for b in m.boundaries))
    out = _moved_references(out, {p: q})
    for b in out.boundaries:
        if q in b.vertices:
            _check(out, b)
    return out


def _on_segment(m: md.Model, b: md.Boundary, k: int, p: Point) -> bool:
    """``p`` lies on segment k of ``b``, away from its ends: on the straight
    segment or on its arc, within the geometric tolerance of the mesher
    (``ARC_TOL`` of the size of the model)."""
    a, c = (_pt(v) for v in b.segment(k))
    if p in (a, c):
        return False
    tol = g.ARC_TOL * _scale(m, p)
    attr = b.attr(k)
    if attr is None or attr.arc is None:
        ab = _trig.length(a, c)
        if abs(g._cross(a, c, p)) > tol * ab:
            return False
        t = ((p[0] - a[0]) * (c[0] - a[0]) + (p[1] - a[1]) * (c[1] - a[1])) / (ab * ab)
        return 0.0 < t < 1.0
    arc = g._ArcGeo(a, c, _pt(attr.arc))
    if abs(_trig.length(p, arc.c) - arc.r) > tol:
        return False
    return arc.on_open_arc(p, tol)


def _insert_into(b: md.Boundary, k: int, p: Point) -> md.Boundary:
    """``b`` with ``p`` between vertex k and k + 1 (segment k split in two;
    an arc keeps its centre in both halves; divisions are refused before)."""
    def renumber(s):
        if s.index < k:
            return [s]
        if s.index > k:
            return [replace(s, index=s.index + 1)]
        return [replace(s, index=k), replace(s, index=k + 1)]
    return replace(b, vertices=b.vertices[:k + 1] + (p,) + b.vertices[k + 1:],
                   segments=_attrs_renumbered(b, renumber))


def insert_vertex(m: md.Model, boundary_id: str, segment: int, point) -> md.Model:
    """A vertex at ``point`` on segment ``segment`` of the boundary, and in
    every other boundary that has that side. Refused if the point is not on
    the segment (or its arc), or if the segment has forced divisions (they
    are of the whole side: split, they would have to be invented)."""
    b = _boundary(m, boundary_id)
    k = _segment(b, segment)
    p = _pt(point)
    if not md._finite(*p):
        _fail("boundary", f"{md.boundary_name(b)}, segment {k}",
              f"{point!r} is not two finite numbers")
    if not _on_segment(m, b, k, p):
        _fail("not_on_segment", f"{md.boundary_name(b)}, segment {k}",
              f"{p} is not on it, away from its ends")
    side = _side(b, k)
    out = m
    for x in m.boundaries:
        for j in range(x.n_segments):
            if _side(x, j) != side:
                continue
            a = x.attr(j)
            if a is not None and a.divisions is not None:
                _fail("divisions_vertex", f"{md.boundary_name(x)}, segment {j}",
                      f"has {a.divisions} forced divisions: take them off before splitting it")
            nx = _insert_into(x, j, p)
            out = _put(out, nx)
            _check(out, nx)
            break
    return out


def delete_vertex(m: md.Model, boundary_id: str, index: int) -> md.Model:
    """The boundary without its vertex ``index`` (its two segments become
    one). Refused if a segment that ends at it is an arc or has divisions, or
    is a side of another boundary; if a span of the boundary ends at it; or
    if a vertex condition or point load is at it and no other boundary has
    it."""
    b = _boundary(m, boundary_id)
    i = _vertex_index(b, index)
    p = b.vertices[i]
    where = f"{md.boundary_name(b)}, vertex {i}"
    touching = _segments_touching(b, i)
    for k in touching:
        a = b.attr(k)
        if a is not None and a.arc is not None:
            _fail("arc_vertex", where, f"segment {k} is an arc: take the arc off first")
        if a is not None and a.divisions is not None:
            _fail("divisions_vertex", where,
                  f"segment {k} has forced divisions: take them off first")
        side = _side(b, k)
        for x in m.boundaries:
            if x.id != b.id and any(_side(x, j) == side for j in range(x.n_segments)):
                _fail("shared_side", where,
                      f"segment {k} is also a side of {md.boundary_name(x)}: deleting the "
                      "vertex would pull them apart")
    users = [f"condition {k}" for k, c in enumerate(m.conditions)
             if c.span is not None and c.span.boundary == b.id and p in (c.span.start, c.span.end)]
    users += [f"load {k}" for k, ld in enumerate(m.loads)
              if isinstance(ld, md.DistributedLoad) and ld.span.boundary == b.id
              and p in (ld.span.start, ld.span.end)]
    users += [f"flow condition {k}" for k, c in enumerate(m.flow_conditions)
              if c.span is not None and c.span.boundary == b.id and p in (c.span.start, c.span.end)]
    moving = [(f"dynamic load {k}", c) for k, c in enumerate(m.dynamics.loads)]
    moving += [(f"dynamic boundary {k}", c) for k, c in enumerate(m.dynamics.boundaries)]
    moving += [(f"thermal condition {k}", c) for k, c in enumerate(m.thermal_conditions)]
    users += [name for name, c in moving if c.span is not None and c.span.boundary == b.id
              and p in (c.span.start, c.span.end)]
    if not any(x.id != b.id and p in x.vertices for x in m.boundaries):
        users += [f"condition {k}" for k, c in enumerate(m.conditions) if c.vertex == p]
        users += [f"flow condition {k}" for k, c in enumerate(m.flow_conditions)
                  if c.vertex == p]
        users += [f"load {k}" for k, ld in enumerate(m.loads)
                  if isinstance(ld, md.PointLoad) and ld.vertex == p]
        users += [name for name, c in moving if c.vertex == p]
    if users:
        _fail("in_use", where, f"{', '.join(users)} name it: change or delete them first")

    # the segment that remains takes the index of the first of the two
    n = len(b.vertices)
    if b.closed and i == 0:
        def renumber(s):
            return [] if s.index in (n - 1, 0) else [replace(s, index=s.index - 1)]
    else:
        def renumber(s):
            if s.index < i - 1:
                return [s]
            if s.index in (i - 1, i):
                return []
            return [replace(s, index=s.index - 1)]
    nb = replace(b, vertices=b.vertices[:i] + b.vertices[i + 1:],
                 segments=_attrs_renumbered(b, renumber))
    out = _put(m, nb)
    _check(out, nb)
    return out


# ------------------------------------------------------------ the segments
def set_arc(m: md.Model, boundary_id: str, segment: int, centre) -> md.Model:
    """Segment ``segment`` becomes the minor arc about ``centre``, or
    straight with None. Refused if its two ends are not on one circle about
    the centre, or if the centre is on the chord (half a circle or more is
    split by a vertex: spec 003, D4), with the tolerance of the model's
    rule ``arc``."""
    b = _boundary(m, boundary_id)
    k = _segment(b, segment)
    old = b.attr(k)
    arc = None if centre is None else _pt(centre)
    if arc is not None and md._finite(*arc):
        a, c = (_pt(v) for v in b.segment(k))
        ra, rc = _trig.length(a, arc), _trig.length(c, arc)
        scale = _scale(m, arc)
        where = f"{md.boundary_name(b)}, segment {k}"
        if abs(ra - rc) > g.ARC_TOL * max(ra, rc, scale):
            _fail("arc", where, f"its ends are at {ra!r} and {rc!r} from the centre {arc}: "
                                "not on one circle")
        if abs(g._cross(a, c, arc)) <= g.ARC_TOL * scale * _trig.length(a, c):
            _fail("arc", where, "the centre is on the chord: half a circle or more must be "
                                "split by a vertex (spec 003, D4)")
    div = None if old is None else old.divisions
    growth = 1.0 if old is None else old.growth
    rest = tuple(s for s in b.segments if s.index != k)
    new = () if arc is None and div is None else (md.SegmentAttr(k, arc, div, growth),)
    nb = replace(b, segments=tuple(sorted(rest + new, key=lambda s: s.index)))
    out = _put(m, nb)
    _check(out, nb)
    return out


def set_divisions(m: md.Model, boundary_id: str, segment: int, divisions: int | None,
                  growth: float = 1.0) -> md.Model:
    """Segment ``segment`` divided in ``divisions`` by the mesher, or as the
    mesher decides with None; each division ``growth`` times the one before,
    in the direction of the boundary (spec 042, D11)."""
    b = _boundary(m, boundary_id)
    k = _segment(b, segment)
    old = b.attr(k)
    arc = None if old is None else old.arc
    rest = tuple(s for s in b.segments if s.index != k)
    new = () if arc is None and divisions is None and growth == 1.0 else (md.SegmentAttr(k, arc, divisions, float(growth)),)
    nb = replace(b, segments=tuple(sorted(rest + new, key=lambda s: s.index)))
    out = _put(m, nb)
    _check(out, nb)
    return out


# ================================================================ the rest
def _changed(obj, changes: dict, what: str, allowed: tuple[str, ...]):
    """``obj`` with ``changes``; a name it does not have is refused."""
    unknown = [k for k in changes if k not in allowed]
    if unknown:
        _fail("argument", what, f"has no {', '.join(map(repr, unknown))} "
                                f"(it has {', '.join(allowed)})")
    return replace(obj, **changes)


def _fields(cls, drop=()) -> tuple[str, ...]:
    return tuple(f for f in cls.__dataclass_fields__ if f not in drop)


def _index(items: tuple, index, what: str) -> int:
    if not (md._int(index) and 0 <= index < len(items)):
        _fail(f"{what}_unknown", f"{what} {index!r}",
              f"there is no such {what} (there are {len(items)}, from 0)")
    return index


# ------------------------------------------------------------- materials
def next_material_id(m: md.Model) -> str:
    """A free id for a new material: ``m`` and the first number not taken."""
    taken = {x.id for x in m.materials}
    k = 1
    while f"m{k}" in taken:
        k += 1
    return f"m{k}"


def _material(m: md.Model, material_id: str) -> md.Material:
    mat = m.material(material_id)
    if mat is None:
        known = ", ".join(repr(x.id) for x in m.materials) or "none"
        _fail("material_unknown", f"material {material_id!r}",
              f"does not exist (the materials are: {known})")
    return mat


def add_material(m: md.Model, material_id: str | None = None, **values) -> md.Model:
    """A new material at the end of the list, with ``values`` (name, E, nu,
    unit_weight, initial_loading, color). E and nu stay None until given
    (spec 004, D16): the model is a valid document without them, and the
    translation to the engine says which material lacks them."""
    mid = next_material_id(m) if material_id is None else material_id
    # a colour of the palette no material has yet, as the other programs (I-33)
    values.setdefault("color", next_material_color(x.color for x in m.materials))
    mat = _changed(md.Material(mid), values, f"material {mid!r}", _fields(md.Material, ("id",)))
    return md.refuse_new_problems(m, replace(m, materials=m.materials + (mat,)))


def duplicate_material(m: md.Model, material_id: str, name: str | None = None
                       ) -> tuple[md.Model, str]:
    """A copy of a material with every property, a new id and ``name`` (by
    default the original's with " (copy)"); no region takes it (spec 037,
    D19). The model and the new id."""
    x = _material(m, material_id)
    new = next_material_id(m)
    copy = replace(x, id=new, name=name if name is not None
                   else (x.name or x.id) + " (copy)")
    return md.refuse_new_problems(m, replace(m, materials=m.materials + (copy,))), new


def set_material(m: md.Model, material_id: str, **changes) -> md.Model:
    mat = _changed(_material(m, material_id), changes, f"material {material_id!r}",
                   _fields(md.Material, ("id",)))
    return md.refuse_new_problems(m, replace(m, materials=tuple(
        mat if x.id == material_id else x for x in m.materials)))


def set_ubiquitous(m: md.Model, families=(), rock: bool = False) -> md.Model:
    """The post-process of ubiquitous joints (spec 025, D21): its families
    (JointFamily, up to three) and whether the rock takes part. It changes
    no result (out of the fingerprint)."""
    u = md.Ubiquitous(tuple(families), rock)
    return md.refuse_new_problems(m, replace(m, ubiquitous=u))


def set_tension_crack(m: md.Model, crack: md.TensionCrack) -> md.Model:
    """The water of a tension crack (spec 020, D3): replaces the one of its
    boundary; a dry one with no values is taken away (the default)."""
    b = _boundary(m, crack.boundary)
    if b.kind != md.TENSION_CRACK:
        _fail("crack", f"boundary {crack.boundary!r}", "is not a tension crack")
    rest = tuple(c for c in m.tension_cracks if c.boundary != crack.boundary)
    keep = crack != md.TensionCrack(crack.boundary)
    return md.refuse_new_problems(m, replace(m, tension_cracks=rest + ((crack,) if keep else ())))


def delete_material(m: md.Model, material_id: str) -> md.Model:
    """Refused while a region has it."""
    _material(m, material_id)
    users = [f"assignment at {a.point}" for a in m.assignments if a.material == material_id]
    if users:
        _fail("in_use", f"material {material_id!r}",
              f"{', '.join(users)} have it: assign another material first")
    # nor does a stage added later take it (spec 038, D29)
    kept = tuple(a if material_id not in a.materials_under else replace(a, materials_under=tuple(
        None if x == material_id else x for x in a.materials_under)) for a in m.assignments)
    return replace(m, materials=tuple(x for x in m.materials if x.id != material_id),
                   assignments=kept)


# ---------------------------------------------------------------- liners
def next_liner_property_id(m: md.Model) -> str:
    """A free id for a new liner property: ``l`` and the first number not
    taken (spec 013)."""
    taken = {x.id for x in m.liner_properties}
    k = 1
    while f"l{k}" in taken:
        k += 1
    return f"l{k}"


def _liner_property(m: md.Model, property_id: str) -> md.LinerProperty:
    p = m.liner_property(property_id)
    if p is None:
        known = ", ".join(repr(x.id) for x in m.liner_properties) or "none"
        _fail("liner_property_unknown", f"liner property {property_id!r}",
              f"does not exist (the liner properties are: {known})")
    return p


def add_liner_property(m: md.Model, property_id: str | None = None, **values) -> md.Model:
    """A new liner property at the end of the list, with ``values`` (name,
    color, formulation, components, layers)."""
    pid = next_liner_property_id(m) if property_id is None else property_id
    p = _changed(md.LinerProperty(pid), values, f"liner property {pid!r}",
                 _fields(md.LinerProperty, ("id",)))
    return md.refuse_new_problems(m, replace(m, liner_properties=m.liner_properties + (p,)))


def set_liner_property(m: md.Model, property_id: str, **changes) -> md.Model:
    p = _changed(_liner_property(m, property_id), changes, f"liner property {property_id!r}",
                 _fields(md.LinerProperty, ("id",)))
    return md.refuse_new_problems(m, replace(m, liner_properties=tuple(
        p if x.id == property_id else x for x in m.liner_properties)))


def delete_liner_property(m: md.Model, property_id: str) -> md.Model:
    """Refused while a liner has it."""
    _liner_property(m, property_id)
    users = [f"liner {k}" for k, ln in enumerate(m.liners) if ln.property == property_id]
    users += [f"interface {k}" for k, x in enumerate(m.interfaces) if x.liner == property_id]
    users += [f"pile {k}" for k, x in enumerate(m.piles) if x.section == property_id]
    if users:
        _fail("in_use", f"liner property {property_id!r}",
              f"{', '.join(users)} have it: give them another first")
    return replace(m, liner_properties=tuple(x for x in m.liner_properties
                                             if x.id != property_id))


def add_liner(m: md.Model, property_id: str, span: md.Span, name: str = "",
              hinges=(), fixed_start: bool = False, fixed_end: bool = False) -> md.Model:
    """A liner of ``property_id`` on ``span``, installed in every stage
    (``stages.set_liner_stages`` changes it; spec 013, D9)."""
    _liner_property(m, property_id)
    ln = md.Liner(property_id, span, md.every_stage(m, True), tuple(_pt(h) for h in hinges),
                  bool(fixed_start), bool(fixed_end), name)
    return md.refuse_new_problems(m, replace(m, liners=m.liners + (ln,)))


def set_liner(m: md.Model, index: int, **changes) -> md.Model:
    k = _index(m.liners, index, "liner")
    if "hinges" in changes:
        changes["hinges"] = tuple(_pt(h) for h in changes["hinges"])
    ln = _changed(m.liners[k], changes, f"liner {k}", _fields(md.Liner))
    return md.refuse_new_problems(m, replace(m, liners=m.liners[:k] + (ln,) + m.liners[k + 1:]))


def delete_liner(m: md.Model, index: int) -> md.Model:
    k = _index(m.liners, index, "liner")
    return replace(m, liners=m.liners[:k] + m.liners[k + 1:])


# ----------------------------------------------------------------- bolts
def next_bolt_property_id(m: md.Model) -> str:
    """A free id for a new bolt property: ``b`` and the first number not
    taken (spec 014)."""
    taken = {x.id for x in m.bolt_properties}
    k = 1
    while f"b{k}" in taken:
        k += 1
    return f"b{k}"


def _bolt_property(m: md.Model, property_id: str) -> md.BoltProperty:
    p = m.bolt_property(property_id)
    if p is None:
        known = ", ".join(repr(x.id) for x in m.bolt_properties) or "none"
        _fail("bolt_property_unknown", f"bolt property {property_id!r}",
              f"does not exist (the bolt properties are: {known})")
    return p


def add_bolt_property(m: md.Model, property_id: str | None = None, **values) -> md.Model:
    """A new bolt property at the end of the list, with ``values`` (the
    fields of ``BoltProperty``)."""
    pid = next_bolt_property_id(m) if property_id is None else property_id
    p = _changed(md.BoltProperty(pid), values, f"bolt property {pid!r}",
                 _fields(md.BoltProperty, ("id",)))
    return md.refuse_new_problems(m, replace(m, bolt_properties=m.bolt_properties + (p,)))


def set_bolt_property(m: md.Model, property_id: str, **changes) -> md.Model:
    p = _changed(_bolt_property(m, property_id), changes, f"bolt property {property_id!r}",
                 _fields(md.BoltProperty, ("id",)))
    return md.refuse_new_problems(m, replace(m, bolt_properties=tuple(
        p if x.id == property_id else x for x in m.bolt_properties)))


def delete_bolt_property(m: md.Model, property_id: str) -> md.Model:
    """Refused while a bolt has it."""
    _bolt_property(m, property_id)
    users = [f"bolt {k}" for k, b in enumerate(m.bolts) if b.property == property_id]
    if users:
        _fail("in_use", f"bolt property {property_id!r}",
              f"{', '.join(users[:8])}{', ...' if len(users) > 8 else ''} have it: give them "
              "another first")
    return replace(m, bolt_properties=tuple(x for x in m.bolt_properties if x.id != property_id))


def _installed(m: md.Model, install: str | None, remove: str | None) -> tuple[bool, ...]:
    first = 0 if install is None else m.stage_index(install)
    last = len(m.stages) if remove is None else m.stage_index(remove)
    if last <= first:
        _fail("bolt", "bolt", "is taken out after it is installed (spec 014, D8)")
    return tuple(first <= i < last for i in range(len(m.stages)))


def add_bolt(m: md.Model, property_id: str, head, tail, name: str = "",
             install: str | None = None, remove: str | None = None) -> md.Model:
    """A bolt of ``property_id`` from ``head`` to ``tail``, installed from
    stage ``install`` (None: the first) to ``remove`` (None: never taken out;
    spec 014, D8)."""
    _bolt_property(m, property_id)
    b = md.Bolt(property_id, _pt(head), _pt(tail), _installed(m, install, remove), name=name)
    return md.refuse_new_problems(m, replace(m, bolts=m.bolts + (b,)))


def _span_ok(m: md.Model, span: md.Span) -> None:
    b = _boundary(m, span.boundary)
    if md.span_indices(b, span) is None:
        _fail("span", f"span {span!r}", f"is not a stretch of {md.boundary_name(b)}")


def next_pattern_id(m: md.Model) -> str:
    taken = {b.pattern for b in m.bolts}
    k = 1
    while f"p{k}" in taken:
        k += 1
    return f"p{k}"


def add_bolt_pattern(m: md.Model, property_id: str, span: md.Span, spacing: float,
                     length: float, orientation: str = "normal", point=None, angle: float = 0.0,
                     flip: bool | None = None, install: str | None = None,
                     remove: str | None = None) -> md.Model:
    """A row of bolts along ``span`` (spec 014, D7; ``bolts.pattern``), one
    pattern id for all of them so it can be ungrouped."""
    from . import bolts as mbolts
    _bolt_property(m, property_id)
    _span_ok(m, span)
    installed = _installed(m, install, remove)
    try:
        rows = mbolts.pattern(m, span, float(spacing), float(length), orientation,
                              None if point is None else _pt(point), float(angle), flip,
                              installed.index(True))
    except ValueError as err:
        _fail("bolt", "bolt pattern", str(err))
    if not rows:
        _fail("bolt", "bolt pattern", "the span holds no bolt")
    pid = next_pattern_id(m)
    new = tuple(md.Bolt(property_id, _pt(h), _pt(tl), installed, pattern=pid) for h, tl in rows)
    return md.refuse_new_problems(m, replace(m, bolts=m.bolts + new))


def set_bolt(m: md.Model, index: int, **changes) -> md.Model:
    k = _index(m.bolts, index, "bolt")
    for key in ("head", "tail"):
        if key in changes:
            changes[key] = _pt(changes[key])
    if changes.get("pull") and not m.bolts[k].pull_factors and "pull_factors" not in changes:
        changes["pull_factors"] = md.every_stage(m, 1.0)
    b = _changed(m.bolts[k], changes, f"bolt {k}", _fields(md.Bolt))
    return md.refuse_new_problems(m, replace(m, bolts=m.bolts[:k] + (b,) + m.bolts[k + 1:]))


def delete_bolt(m: md.Model, index: int) -> md.Model:
    k = _index(m.bolts, index, "bolt")
    return replace(m, bolts=m.bolts[:k] + m.bolts[k + 1:])


def ungroup_bolts(m: md.Model, pattern: str) -> md.Model:
    """The bolts of ``pattern`` on their own (spec 014, D7)."""
    if not pattern or not any(b.pattern == pattern for b in m.bolts):
        _fail("bolt_pattern_unknown", f"pattern {pattern!r}", "no bolt has it")
    return replace(m, bolts=tuple(replace(b, pattern="") if b.pattern == pattern else b
                                  for b in m.bolts))


# ----------------------------------------------------- the field stress
# ---------------------------------------------------------------- joints
def next_joint_property_id(m: md.Model) -> str:
    taken = {x.id for x in m.joint_properties}
    k = 1
    while f"j{k}" in taken:
        k += 1
    return f"j{k}"


def _joint_property(m: md.Model, property_id: str) -> md.JointProperty:
    p = m.joint_property(property_id)
    if p is None:
        known = ", ".join(repr(x.id) for x in m.joint_properties) or "none"
        _fail("joint_property_unknown", f"joint property {property_id!r}",
              f"does not exist (the joint properties are: {known})")
    return p


def add_joint_property(m: md.Model, property_id: str | None = None, **values) -> md.Model:
    """A new joint property at the end of the list, with ``values`` (the
    fields of ``JointProperty``; spec 015, D9)."""
    pid = next_joint_property_id(m) if property_id is None else property_id
    p = _changed(md.JointProperty(pid), values, f"joint property {pid!r}",
                 _fields(md.JointProperty, ("id",)))
    return md.refuse_new_problems(m, replace(m, joint_properties=m.joint_properties + (p,)))


def set_joint_property(m: md.Model, property_id: str, **changes) -> md.Model:
    p = _changed(_joint_property(m, property_id), changes, f"joint property {property_id!r}",
                 _fields(md.JointProperty, ("id",)))
    return md.refuse_new_problems(m, replace(m, joint_properties=tuple(
        p if x.id == property_id else x for x in m.joint_properties)))


def delete_joint_property(m: md.Model, property_id: str) -> md.Model:
    """Refused while a joint or a network has it."""
    _joint_property(m, property_id)
    users = ([f"joint {k}" for k, j in enumerate(m.joints) if j.property == property_id]
             + [f"joint network {x.id!r}" for x in m.joint_networks if x.property == property_id]
             + [f"interface {k}" for k, x in enumerate(m.interfaces)
                if property_id in (x.joint_plus, x.joint_minus)]
             + [f"pile {k}" for k, x in enumerate(m.piles) if x.shaft == property_id]
             # the families of a jointed rock and of the ubiquitous joints (spec 025)
             + [f"material {x.id!r}" for x in m.materials
                if any(f.property == property_id for f in x.families)]
             + (["the ubiquitous joints"] if any(f.property == property_id
                                                 for f in m.ubiquitous.families) else []))
    if users:
        _fail("in_use", f"joint property {property_id!r}",
              f"{', '.join(users[:8])}{', ...' if len(users) > 8 else ''} have it: give them "
              "another first")
    return replace(m, joint_properties=tuple(x for x in m.joint_properties
                                             if x.id != property_id))


def joint_stages(m: md.Model, install: str | None = None,
                 slip: str | None = None) -> tuple[tuple[bool, ...], tuple[bool, ...]]:
    """(installed, slips) of a joint installed from stage ``install`` (None:
    the first) and slipping from ``slip`` (None: from its installation;
    spec 015, D7)."""
    first = 0 if install is None else m.stage_index(install)
    slips_from = first if slip is None else m.stage_index(slip)
    if slips_from < first:
        _fail("joint", "joint", "slips from a stage before it is installed (spec 015, D7)")
    n = len(m.stages)
    return tuple(i >= first for i in range(n)), tuple(i >= slips_from for i in range(n))


def _with_joints(m: md.Model, lines, property_id: str, open_start: bool, open_end: bool,
                 installed, slips, network: str = "", name: str = "",
                 xfem: bool = False) -> md.Model:
    """``m`` with a joint on every polyline of ``lines``, each cut with the
    other boundaries (cuts.cut). An end given as None opens where it reaches
    the external boundary (spec 042, D5), once it is trimmed there; the ends
    of an XFEM joint are the geometry's."""
    from . import cuts
    _joint_property(m, property_id)
    out = m
    ids = []
    for vertices in lines:
        bid = next_id(out, md.JOINT)
        b = md.Boundary(bid, md.JOINT, tuple(_pt(v) for v in vertices), False, (), name)
        _check(replace(out, boundaries=out.boundaries + (b,)), b)
        out = replace(out, boundaries=out.boundaries + (b,),
                      joints=out.joints + (md.Joint(bid, property_id, bool(open_start),
                                                    bool(open_end), tuple(installed),
                                                    tuple(slips), network, bool(xfem)),))
        ids.append(bid)
    out = md.refuse_new_problems(m, out)
    for bid in ids:
        out = cuts.cut(out, bid).model
        out = _trimmed(out, bid)
    if (open_start is None or open_end is None) and not xfem:
        out = replace(out, joints=tuple(_opened(out, j, open_start, open_end)
                                        if j.boundary in ids else j for j in out.joints))
    return out


def _opened(m: md.Model, j: md.Joint, open_start, open_end) -> md.Joint:
    from . import terrain
    v = m.boundary(j.boundary).vertices
    first, last = (terrain.reaches_free_boundary(m, p) if given is None else given
                   for given, p in ((open_start, v[0]), (open_end, v[-1])))
    return replace(j, open_start=bool(first), open_end=bool(last))


def _trimmed(m: md.Model, bid: str) -> md.Model:
    """The joint on boundary ``bid`` without its stretches outside the
    external boundary (it is cut first, so its ends there are vertices of
    both): a joint drawn beyond the model ends on it (spec 015, D3; the
    program of reference cuts it alike, D07)."""
    from . import networks
    ext = next((b for b in m.boundaries if b.kind == md.EXTERNAL), None)
    if ext is None:
        return m
    poly = [(float(v[0]), float(v[1])) for v in ext.vertices]
    b = m.boundary(bid)
    keep = [networks._inside(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), poly)
            for p, q in zip(b.vertices, b.vertices[1:])]
    if all(keep):
        return m
    if not any(keep):
        _fail("joint", md.boundary_name(b), "is outside the external boundary")
    first, last = keep.index(True), len(keep) - 1 - keep[::-1].index(True)
    if not all(keep[first:last + 1]):
        _fail("joint", md.boundary_name(b), "leaves the external boundary and enters it again: "
                                            "draw it as two joints")
    return _put(m, replace(b, vertices=b.vertices[first:last + 2]))


def add_joint(m: md.Model, property_id: str, vertices, open_start: bool | None = None,
              open_end: bool | None = None, install: str | None = None, slip: str | None = None,
              name: str = "", xfem: bool = False) -> md.Model:
    """A joint of ``property_id`` along the polyline ``vertices`` (spec 015,
    D3, D9): a boundary of kind joint, cut with those it crosses as any
    boundary, installed from ``install`` and slipping from ``slip``; an end
    not given is open where it reaches the external boundary and closed
    elsewhere (spec 042, D5); with ``xfem``, one the mesh does not follow (spec 031, D16)."""
    installed, slips = joint_stages(m, install, slip)
    return _with_joints(m, [vertices], property_id, open_start, open_end, installed, slips,
                        name=name, xfem=xfem)


def set_joint(m: md.Model, index: int, **changes) -> md.Model:
    """Its property, its ends, its stages (``installed``, ``slips``)."""
    k = _index(m.joints, index, "joint")
    j = _changed(m.joints[k], changes, f"joint {k}", _fields(md.Joint, ("boundary",)))
    return md.refuse_new_problems(m, replace(m, joints=m.joints[:k] + (j,) + m.joints[k + 1:]))


def delete_joint(m: md.Model, index: int) -> md.Model:
    """The joint and its boundary (the vertices it put in others stay)."""
    k = _index(m.joints, index, "joint")
    bid = m.joints[k].boundary
    return replace(m, joints=m.joints[:k] + m.joints[k + 1:],
                   boundaries=tuple(b for b in m.boundaries if b.id != bid))


def next_network_id(m: md.Model) -> str:
    taken = {x.id for x in m.joint_networks}
    k = 1
    while f"net{k}" in taken:
        k += 1
    return f"net{k}"


def _network(m: md.Model, network_id: str) -> md.JointNetwork:
    for x in m.joint_networks:
        if x.id == network_id:
            return x
    known = ", ".join(repr(x.id) for x in m.joint_networks) or "none"
    _fail("joint_network_unknown", f"joint network {network_id!r}",
          f"does not exist (the networks are: {known})")


def _generate(m: md.Model, x: md.JointNetwork) -> md.Model:
    from . import networks
    lines = networks.segments(m, x)
    if not lines:
        _fail("joint_network", f"joint network {x.id!r}", "no joint falls inside its boundary")
    return _with_joints(m, lines, x.property, x.open_ends, x.open_ends, x.installed, x.slips,
                        network=x.id, xfem=x.xfem)


def add_joint_network(m: md.Model, region: str, angle: float, spacing: float, property_id: str,
                      origin=(0.0, 0.0), length: float | None = None, bridge: float = 0.0,
                      shift: float = 0.0, open_ends: bool | None = None,
                      install: str | None = None,
                      slip: str | None = None, network_id: str | None = None,
                      xfem: bool = False) -> md.Model:
    """A family of parallel joints inside the closed boundary ``region``
    (spec 015, D10; ``networks.segments``), its joints in the model with the
    network's id."""
    installed, slips = joint_stages(m, install, slip)
    x = md.JointNetwork(next_network_id(m) if network_id is None else network_id, region,
                        float(angle), float(spacing), property_id, _pt(origin),
                        None if length is None else float(length), float(bridge), float(shift),
                        None if open_ends is None else bool(open_ends), installed, slips,
                        bool(xfem))
    checked = md.refuse_new_problems(m, replace(m, joint_networks=m.joint_networks + (x,)))
    return _generate(checked, x)


def _without_network_joints(m: md.Model, network_id: str) -> md.Model:
    mine = {j.boundary for j in m.joints if j.network == network_id}
    return replace(m, joints=tuple(j for j in m.joints if j.network != network_id),
                   boundaries=tuple(b for b in m.boundaries if b.id not in mine))


def set_joint_network(m: md.Model, network_id: str, **changes) -> md.Model:
    """The network with ``changes`` (its fields), its joints made again."""
    x = _changed(_network(m, network_id), changes, f"joint network {network_id!r}",
                 _fields(md.JointNetwork, ("id",)))
    out = _without_network_joints(m, network_id)
    out = replace(out, joint_networks=tuple(x if y.id == network_id else y
                                            for y in out.joint_networks))
    return _generate(out, x)


def delete_joint_network(m: md.Model, network_id: str) -> md.Model:
    """The network and its joints."""
    _network(m, network_id)
    out = _without_network_joints(m, network_id)
    return replace(out, joint_networks=tuple(x for x in out.joint_networks
                                             if x.id != network_id))


def ungroup_joints(m: md.Model, network_id: str) -> md.Model:
    """The joints of the network on their own (spec 015, D10)."""
    _network(m, network_id)
    return replace(m, joints=tuple(replace(j, network="") if j.network == network_id else j
                                   for j in m.joints),
                   joint_networks=tuple(x for x in m.joint_networks if x.id != network_id))


def set_field(m: md.Model, field: md.ConstantField | md.GravityField | md.SurfaceGravityField
              ) -> md.Model:
    """The field stress: constant, or gravitational with its strata;
    compression positive, as the model keeps it (spec 004, D6)."""
    return md.refuse_new_problems(m, replace(m, field=field))


# ----------------------------------------------------------- conditions
def add_condition(m: md.Model, kind: str, span: md.Span | None = None, vertex=None,
                  ux: float | None = None, uy: float | None = None, name: str = "",
                  kx: float = 0.0, ky: float = 0.0) -> md.Model:
    """A restraint (x, y, xy) or a release (free) acting in every stage, or
    an imposed displacement (ux and/or uy) with factor 1 in every stage, on
    a span or at a vertex (spec 004, D7, D10), or a spring (kx and/or ky) at
    a vertex, installed in every stage (spec 042, D14). Its state stage by stage is
    changed afterwards with ``stages.set_condition_active`` and
    ``set_condition_factor``."""
    v = None if vertex is None else _pt(vertex)
    if kind == md.DISPLACEMENT:
        c = md.Condition(kind, span, v, (), ux, uy, md.every_stage(m, 1.0), name)
    else:
        c = md.Condition(kind, span, v, md.every_stage(m, True), ux, uy, (), name, kx, ky)
    return md.refuse_new_problems(m, replace(m, conditions=m.conditions + (c,)))


def set_condition(m: md.Model, index: int, **changes) -> md.Model:
    k = _index(m.conditions, index, "condition")
    c = _changed(m.conditions[k], changes, f"condition {k}", _fields(md.Condition))
    return md.refuse_new_problems(m, replace(
        m, conditions=m.conditions[:k] + (c,) + m.conditions[k + 1:]))


def delete_condition(m: md.Model, index: int) -> md.Model:
    k = _index(m.conditions, index, "condition")
    return replace(m, conditions=m.conditions[:k] + m.conditions[k + 1:])


def set_default_restraint(m: md.Model, kind: str) -> md.Model:
    """The condition of the external boundary where nothing else is said
    (spec 004, D16)."""
    return md.refuse_new_problems(m, replace(m, default_restraint=kind))


# ----------------------------------------------------------------- loads
def add_distributed_load(m: md.Model, span: md.Span, start_value: float,
                         end_value: float | None = None, orientation: str = md.NORMAL,
                         angle: float = 0.0, name: str = "") -> md.Model:
    """A load per unit length along a span, from ``start_value`` to
    ``end_value`` (uniform when it is not given), with factor 1 in every
    stage. Normal: positive pushes into the ground (spec 004, D6)."""
    end = start_value if end_value is None else end_value
    ld = md.DistributedLoad(span, start_value, end, orientation, angle,
                            md.every_stage(m, 1.0), name)
    return md.refuse_new_problems(m, replace(m, loads=m.loads + (ld,)))


def add_point_load(m: md.Model, vertex, magnitude: float, orientation: str = md.VERTICAL,
                   angle: float = 0.0, name: str = "") -> md.Model:
    """A force at a vertex, with factor 1 in every stage."""
    ld = md.PointLoad(_pt(vertex), magnitude, orientation, angle, md.every_stage(m, 1.0), name)
    return md.refuse_new_problems(m, replace(m, loads=m.loads + (ld,)))


def set_load(m: md.Model, index: int, **changes) -> md.Model:
    k = _index(m.loads, index, "load")
    ld = _changed(m.loads[k], changes, f"load {k}", _fields(type(m.loads[k])))
    return md.refuse_new_problems(m, replace(m, loads=m.loads[:k] + (ld,) + m.loads[k + 1:]))


def delete_load(m: md.Model, index: int) -> md.Model:
    k = _index(m.loads, index, "load")
    return replace(m, loads=m.loads[:k] + m.loads[k + 1:])


# -------------------------------------------------------- mesh settings
def set_mesh_settings(m: md.Model, **changes) -> md.Model:
    """The settings of the mesher (spec 003), checked with its own rules.
    The mesh already made stays, and becomes the mesh of other settings:
    calculating says so (spec 004, RF-11)."""
    st = _changed(m.mesh_settings, changes, "mesh settings", _fields(g.MeshSettings))
    found: list[Problem] = []
    g._settings_problems(g.MeshInput(m.analysis, (), (), (), st),
                         lambda rule, where, message: found.append(Problem(rule, where, message)))
    if found:
        raise md.ModelError(found)
    return replace(m, mesh_settings=st)


# ----------------------------------------------------- solver settings
#: the three ways of stepping a stage (spec 007, D3)
STEPPING = ("steps", "factors", "automatic")


def set_solver(m: md.Model, **changes) -> md.Model:
    """The settings of the solution (spec 007, D9), checked with the
    engine's rules. A stage is stepped in one of three ways, and the one
    given is the one taken: ``steps`` (that many equal ones), ``factors``
    (the load factors) or ``automatic`` (desired iterations, first, largest
    and smallest increment). Giving one clears the other two; two at once
    are refused."""
    given = [k for k in STEPPING if changes.get(k) is not None]
    if len(given) > 1:
        _fail("argument", "solver settings",
              f"{' and '.join(given)} are different ways of stepping a stage: give one")
    for name in ("factors", "automatic"):
        if isinstance(changes.get(name), list):
            changes[name] = tuple(changes[name])
        if given and name != given[0]:
            changes[name] = None
    sv = _changed(m.solver, changes, "solver settings", _fields(md.SolverSettings))
    return md.refuse_new_problems(m, replace(m, solver=sv))


# ------------------------------------------------- the strength reduction
def set_ssr(m: md.Model, **changes) -> md.Model:
    """The settings of the strength reduction (spec 009, D15): whether it
    is done, its stage (an id, or None for the last) and how the factor is
    searched, checked with the engine's rules."""
    s = _changed(m.ssr, changes, "strength reduction", _fields(md.SsrSettings))
    return md.refuse_new_problems(m, replace(m, ssr=s))


def next_ssr_area_id(m: md.Model) -> str:
    """A free id for a new area of the strength reduction."""
    taken = {a.id for a in m.ssr_areas}
    k = 1
    while f"a{k}" in taken:
        k += 1
    return f"a{k}"


def set_ssr_area(m: md.Model, area_id: str | None, kind: str | None = None,
                 vertices=None) -> md.Model:
    """A new area of the strength reduction (``area_id`` None: the next
    free id, of search by default) or one changed: its kind, its vertices
    (spec 009, D12). Areas of the two kinds at once are refused."""
    vs = None if vertices is None else tuple(_pt(v) for v in vertices)
    if area_id is None or all(a.id != area_id for a in m.ssr_areas):
        if vs is None:
            _fail("ssr_area", "ssr area", "a new area needs its vertices")
        area = md.SsrArea(next_ssr_area_id(m) if area_id is None else area_id,
                          md.SSR_SEARCH if kind is None else kind, vs)
        return md.refuse_new_problems(m, replace(m, ssr_areas=m.ssr_areas + (area,)))
    changes = {k: v for k, v in (("kind", kind), ("vertices", vs)) if v is not None}
    areas = tuple(replace(a, **changes) if a.id == area_id else a for a in m.ssr_areas)
    return md.refuse_new_problems(m, replace(m, ssr_areas=areas))


def delete_ssr_area(m: md.Model, area_id: str) -> md.Model:
    if all(a.id != area_id for a in m.ssr_areas):
        known = ", ".join(repr(a.id) for a in m.ssr_areas) or "none"
        _fail("ssr_area", f"ssr area {area_id!r}", f"does not exist (the areas are: {known})")
    return replace(m, ssr_areas=tuple(a for a in m.ssr_areas if a.id != area_id))


# ----------------------------------------------- the probabilistic analysis
def set_statistics(m: md.Model, **changes) -> md.Model:
    """The settings of the probabilistic analysis (spec 027, D1, D13, D14):
    whether it is done, its method, the samples, the seed and the points of
    the sensitivity, checked with its rules (D15)."""
    s = _changed(m.statistics, changes, "probabilistic analysis",
                 _fields(md.Statistics, drop=("variables",)))
    return md.refuse_new_problems(m, replace(m, statistics=s))


def set_random_variable(m: md.Model, target: str, target_id: str, parameter: str,
                        **changes) -> md.Model:
    """A random variable added, or changed (the one of that object and
    parameter), with its scatter (spec 027, D3, D9): checked for the model's
    method even when the analysis is off, so that a variable that could
    never be random is said when it is given."""
    from . import statistics as stx
    s = m.statistics
    allowed = _fields(md.RandomVariable, drop=("target", "target_id", "parameter"))
    key = (target, target_id, parameter)
    old = next((v for v in s.variables if v.key == key), None)
    v = _changed(old if old is not None else md.RandomVariable(*key), changes,
                 "random variable", allowed)
    why = stx.variable_problems(m, v, s.method)
    if why:
        md.raise_problems("statistics", stx.variable_name(v), why)
    variables = (tuple(v if x.key == key else x for x in s.variables) if old is not None
                 else s.variables + (v,))
    return md.refuse_new_problems(m, replace(m, statistics=replace(s, variables=variables)))


def delete_random_variable(m: md.Model, target: str, target_id: str, parameter: str) -> md.Model:
    """The random variable of that object and parameter taken away (spec
    027); a correlation with it is taken away too."""
    s = m.statistics
    key = (target, target_id, parameter)
    if all(v.key != key for v in s.variables):
        from . import statistics as stx
        known = ", ".join(stx.variable_name(v) for v in s.variables) or "none"
        _fail("statistics", stx.variable_name(md.RandomVariable(*key)),
              f"does not exist (the random variables are: {known})")
    kept = []
    for v in s.variables:
        if v.key == key:
            continue
        if v.correlated_with == parameter and (v.target, v.target_id) == (target, target_id):
            v = replace(v, correlated_with=None, correlation=0.0)
        kept.append(v)
    return md.refuse_new_problems(m, replace(m, statistics=replace(s, variables=tuple(kept))))


# --------------------------------------------------------------- the water
def next_water_surface_id(m: md.Model) -> str:
    """A free id for a new water surface."""
    taken = {s.id for s in m.water_surfaces}
    k = 1
    while f"w{k}" in taken:
        k += 1
    return f"w{k}"


def _water_surface(m: md.Model, surface_id: str) -> md.WaterSurface:
    s = m.water_surface(surface_id)
    if s is None:
        known = ", ".join(repr(x.id) for x in m.water_surfaces) or "none"
        _fail("water_surface_unknown", f"water surface {surface_id!r}",
              f"does not exist (the water surfaces are: {known})")
    return s


def set_water_surface(m: md.Model, surface_id: str | None, kind: str | None = None,
                      vertices=None, name: str | None = None) -> md.Model:
    """A new water surface (``surface_id`` None: the next free id; a water
    table by default) or one changed: its kind, its vertices, its name
    (spec 010, D3)."""
    vs = None if vertices is None else tuple(_pt(v) for v in vertices)
    if surface_id is None or m.water_surface(surface_id) is None:
        if vs is None:
            _fail("water_surface", "water surface", "a new water surface needs its vertices")
        s = md.WaterSurface(next_water_surface_id(m) if surface_id is None else surface_id,
                            md.WATER_TABLE if kind is None else kind, vs,
                            "" if name is None else name)
        return md.refuse_new_problems(m, replace(m, water_surfaces=m.water_surfaces + (s,)))
    changes = {k: v for k, v in (("kind", kind), ("vertices", vs), ("name", name))
               if v is not None}
    surfaces = tuple(replace(s, **changes) if s.id == surface_id else s
                     for s in m.water_surfaces)
    return md.refuse_new_problems(m, replace(m, water_surfaces=surfaces))


def delete_water_surface(m: md.Model, surface_id: str) -> md.Model:
    """Refused while a material uses it in some stage, or the water of a
    tension crack or the start of the transient flow does (spec 041)."""
    _water_surface(m, surface_id)
    users = [repr(x.id) for x in m.materials if surface_id in x.water_surfaces]
    if users:
        _fail("in_use", f"water surface {surface_id!r}",
              f"the materials {', '.join(users)} use it: give them another first")
    cracks = [repr(c.boundary) for c in m.tension_cracks if c.surface == surface_id]
    if cracks:
        _fail("in_use", f"water surface {surface_id!r}",
              f"the water of the tension cracks {', '.join(cracks)} reaches it: give them "
              "another first")
    if m.flow.initial_surface == surface_id:
        _fail("in_use", f"water surface {surface_id!r}",
              "the transient flow starts from it: give it another initial field first")
    return replace(m, water_surfaces=tuple(s for s in m.water_surfaces if s.id != surface_id))


#: the water of a material (spec 010, D3) and what a method keeps: a change
#: of method sets what the new one does not read back to its default
_WATER_FIELDS = ("pore_pressure", "water_surfaces", "hu", "auto_hu", "ru", "constant_u",
                 "use_grid", "sat_unit_weight", "use_sat_unit_weight", "k", "kz", "chi", "chi_se")


def set_hydraulic(m: md.Model, material_id: str, surface: str | None = None,
                  **changes) -> md.Model:
    """The water of a material (spec 010, D3): its method and its values.
    ``surface``: the water surface of every stage (one id; the surface of
    each stage is ``stages.set_water_surface``'s). A change of method puts
    back to their defaults the values the new method does not read (rule 7:
    an entry that does nothing is a problem of the model)."""
    mat = _material(m, material_id)
    allowed = _WATER_FIELDS
    unknown = [k for k in changes if k not in allowed]
    if unknown:
        _fail("argument", f"material {material_id!r}",
              f"has no water value {', '.join(map(repr, unknown))} (it has "
              f"{', '.join(allowed)})")
    method = changes.get("pore_pressure", mat.pore_pressure)
    if method != mat.pore_pressure:
        for name, default, methods in md._WATER_DEFAULTS:
            if method not in methods and name not in changes:
                changes[name] = default
    if surface is not None:
        _water_surface(m, surface)
        changes["water_surfaces"] = md.every_stage(m, surface)
    new = replace(mat, **changes)
    return md.refuse_new_problems(m, replace(m, materials=tuple(
        new if x.id == material_id else x for x in m.materials)))


def set_water(m: md.Model, **changes) -> md.Model:
    """The water settings of the model: gamma_w, the default Hu, the
    automatic Hu (spec 010, D3, D8). The grid is ``set_water_grid``'s."""
    w = _changed(m.water, changes, "water settings", _fields(md.WaterSettings, ("grid",)))
    return md.refuse_new_problems(m, replace(m, water=w))


def set_water_grid(m: md.Model, points=None, kind: str | None = None,
                   interpolation: str | None = None, delete: bool = False) -> md.Model:
    """The grid of pressures (spec 010, D9): a new one (``points`` needed),
    one changed, or deleted."""
    if delete:
        return replace(m, water=replace(m.water, grid=None))
    pts = None if points is None else tuple((float(x), float(y), float(v))
                                            for x, y, v in points)
    old = m.water.grid
    if old is None and pts is None:
        _fail("grid", "water grid", "a new grid needs its points")
    base = md.WaterGrid() if old is None else old
    changes = {k: v for k, v in (("kind", kind), ("interpolation", interpolation),
                                 ("points", pts)) if v is not None}
    return md.refuse_new_problems(m, replace(m, water=replace(m.water,
                                                              grid=replace(base, **changes))))


# ---------------------------------------------------------------- the flow
#: the hydraulic property of a material (spec 017, D4, D8)
_HYDRAULIC_FIELDS = _fields(md.Hydraulic)


def set_material_hydraulic(m: md.Model, material_id: str, clear: bool = False,
                           **changes) -> md.Model:
    """The hydraulic property of a material for the flow (spec 017, D8): a
    new one from the changes (Ks at least), one changed, or none
    (``clear``). A change of the function k(psi) puts back to None the
    parameters the new one does not read (rule 7), and its table empty."""
    mat = _material(m, material_id)
    if clear:
        new = replace(mat, hydraulic=None)
    else:
        unknown = [k for k in changes if k not in _HYDRAULIC_FIELDS]
        if unknown:
            _fail("argument", f"material {material_id!r}",
                  f"has no hydraulic value {', '.join(map(repr, unknown))} (it has "
                  f"{', '.join(_HYDRAULIC_FIELDS)})")
        if "user_curve" in changes:
            changes["user_curve"] = tuple((float(a), float(b)) for a, b in changes["user_curve"])
        h = mat.hydraulic or md.Hydraulic()
        model = changes.get("model", h.model)
        if model != h.model:
            own = md.K_PSI_PARAMETERS.get(model, ())
            for names in md.K_PSI_PARAMETERS.values():
                for name in names:
                    if name not in own and name not in changes:
                        changes[name] = None
            if model != "user" and "user_curve" not in changes:
                changes["user_curve"] = ()
            if model == "user" and "ks" not in changes:
                changes["ks"] = None
            if model == "van_genuchten":
                # its alpha and n are the retention's (spec 018, D3)
                for name in md.RETENTION_OWN:
                    changes.setdefault(name, None)
        # an mv given and one from the elasticity leave no room for the other
        # (spec 041, D5)
        if changes.get("mv_source") == md.MV_ELASTICITY:
            changes.setdefault("mv", None)
        elif changes.get("mv") is not None:
            changes.setdefault("mv_source", md.MV_GIVEN)
        new = replace(mat, hydraulic=replace(h, **changes))
    return md.refuse_new_problems(m, replace(m, materials=tuple(
        new if x.id == material_id else x for x in m.materials)))


def add_flow_condition(m: md.Model, kind: str, span: md.Span | None = None, vertex=None,
                       value: float | None = None, seepage_face: bool = False,
                       name: str = "") -> md.Model:
    """A condition of the flow (spec 017, D5) on a span or at a vertex,
    acting in every stage with ``value`` in all of them (for the kinds with
    a value). Its state stage by stage is changed afterwards with
    ``set_flow_condition`` (``active``, ``values``)."""
    v = None if vertex is None else _pt(vertex)
    values = (md.every_stage(m, float(value)) if kind in md.FLOW_VALUED and value is not None
              else ())
    c = md.FlowCondition(kind, span, v, md.every_stage(m, True), values, seepage_face, name)
    return md.refuse_new_problems(m, replace(m, flow_conditions=m.flow_conditions + (c,)))


def set_flow_condition(m: md.Model, index: int, **changes) -> md.Model:
    k = _index(m.flow_conditions, index, "flow condition")
    for key in ("active", "values"):
        if key in changes:
            changes[key] = tuple(changes[key])
    c = _changed(m.flow_conditions[k], changes, f"flow condition {k}",
                 _fields(md.FlowCondition))
    return md.refuse_new_problems(m, replace(
        m, flow_conditions=m.flow_conditions[:k] + (c,) + m.flow_conditions[k + 1:]))


def delete_flow_condition(m: md.Model, index: int) -> md.Model:
    k = _index(m.flow_conditions, index, "flow condition")
    return replace(m, flow_conditions=m.flow_conditions[:k] + m.flow_conditions[k + 1:])


def set_flow(m: md.Model, **changes) -> md.Model:
    """The settings of the flow (spec 017, D9)."""
    f = _changed(m.flow, changes, "flow settings", _fields(md.FlowSettings))
    return md.refuse_new_problems(m, replace(m, flow=f))


def add_discharge_section(m: md.Model, vertices, name: str = "") -> md.Model:
    """A discharge section (spec 017, D10, D11)."""
    d = md.DischargeSection(tuple(_pt(v) for v in vertices), name)
    return md.refuse_new_problems(m, replace(m, discharge_sections=m.discharge_sections + (d,)))


def set_discharge_section(m: md.Model, index: int, vertices=None,
                          name: str | None = None) -> md.Model:
    k = _index(m.discharge_sections, index, "discharge section")
    changes = {}
    if vertices is not None:
        changes["vertices"] = tuple(_pt(v) for v in vertices)
    if name is not None:
        changes["name"] = name
    d = replace(m.discharge_sections[k], **changes)
    return md.refuse_new_problems(m, replace(
        m, discharge_sections=m.discharge_sections[:k] + (d,) + m.discharge_sections[k + 1:]))


def delete_discharge_section(m: md.Model, index: int) -> md.Model:
    k = _index(m.discharge_sections, index, "discharge section")
    return replace(m, discharge_sections=m.discharge_sections[:k]
                   + m.discharge_sections[k + 1:])


# ------------------------------------------------------------ the project
def set_analysis(m: md.Model, analysis: str) -> md.Model:
    """Plane strain or axisymmetry. Refused if the geometry does not allow
    it (a vertex with x < 0 in axisymmetry)."""
    return md.refuse_new_problems(m, replace(m, analysis=analysis))


def set_units_shown(m: md.Model, time_unit: str | None = None,
                    permeability_unit: str | None = None) -> md.Model:
    """The units of time and of permeability shown (spec 037, D19): the
    values do not change."""
    changes = {k: v for k, v in (("time_unit", time_unit),
                                 ("permeability_unit", permeability_unit)) if v is not None}
    return md.refuse_new_problems(m, replace(m, **changes))


def set_units(m: md.Model, units: str) -> md.Model:
    """The unit system shown. The values are kept in m, kN, kPa and kN/m3
    whatever it is, and do not change (spec 004, D5)."""
    return md.refuse_new_problems(m, replace(m, units=units))


def set_summary(m: md.Model, **changes) -> md.Model:
    return replace(m, summary=_changed(m.summary, changes, "summary", _fields(md.Summary)))


def next_stage_id(m: md.Model) -> str:
    """A free id for a new stage: the first whole number from the count of
    stages on that is not taken."""
    taken = {s.id for s in m.stages}
    k = len(m.stages) + 1
    while str(k) in taken:
        k += 1
    return str(k)


# ------------------------------------------------- interfaces and piles
def _installed_from(m: md.Model, install: str | None) -> tuple[bool, ...]:
    """Installed from stage ``install`` (None: the first) to the last: an
    interface or a pile is not taken out (spec 016, D9)."""
    first = 0 if install is None else m.stage_index(install)
    return tuple(i >= first for i in range(len(m.stages)))


def _with_line(m: md.Model, vertices, closed: bool, name: str, put) -> md.Model:
    """``m`` with a boundary of kind joint along ``vertices`` (closed: a
    ring) and the object ``put(bid)`` adds on it, cut with the boundaries
    it crosses and trimmed at the external one (as a joint, spec 015)."""
    from . import cuts
    bid = next_id(m, md.JOINT)
    b = md.Boundary(bid, md.JOINT, tuple(_pt(v) for v in vertices), bool(closed), (), name)
    out = put(replace(m, boundaries=m.boundaries + (b,)), bid)
    _check(out, b)
    out = md.refuse_new_problems(m, out)
    out = cuts.cut(out, bid).model
    if not closed:
        out = _trimmed(out, bid)
    return out


def add_interface(m: md.Model, liner: str, vertices, joint_plus: str = "",
                  joint_minus: str = "", closed: bool = False, open_start: bool = False,
                  open_end: bool = False, install: str | None = None,
                  name: str = "") -> md.Model:
    """A structural interface (spec 016, D4): a liner of ``liner`` along the
    polyline ``vertices`` (a ring when ``closed``), with the joint property
    of its plus face (on its left) and of its minus face ("" for none)."""
    _liner_property(m, liner)
    for side in (joint_plus, joint_minus):
        if side:
            _joint_property(m, side)
    inst = _installed_from(m, install)
    return _with_line(m, vertices, closed, name, lambda mm, bid: replace(
        mm, interfaces=mm.interfaces + (md.Interface(bid, liner, joint_plus, joint_minus,
                                                     bool(open_start), bool(open_end), inst,
                                                     name),)))


def set_interface(m: md.Model, index: int, **changes) -> md.Model:
    k = _index(m.interfaces, index, "interface")
    x = _changed(m.interfaces[k], changes, f"interface {k}", _fields(md.Interface, ("boundary",)))
    return md.refuse_new_problems(m, replace(m, interfaces=m.interfaces[:k] + (x,)
                                             + m.interfaces[k + 1:]))


def delete_interface(m: md.Model, index: int) -> md.Model:
    """The interface and its boundary (the vertices it put in others stay)."""
    k = _index(m.interfaces, index, "interface")
    bid = m.interfaces[k].boundary
    return replace(m, interfaces=m.interfaces[:k] + m.interfaces[k + 1:],
                   boundaries=tuple(b for b in m.boundaries if b.id != bid))


def add_pile(m: md.Model, section: str, shaft: str, vertices, install: str | None = None,
             name: str = "", **numbers) -> md.Model:
    """A pile (spec 016, D7) along the polyline ``vertices``, its head at
    the first: its section (per pile), the joint property of its shaft, and
    its numbers (``md.Pile``: spacing, diameter, perimeter, the tip, the
    head open); no force at its head."""
    _liner_property(m, section)
    _joint_property(m, shaft)
    inst = _installed_from(m, install)
    heads = tuple((0.0, 0.0) for _s in m.stages)
    allowed = _fields(md.Pile, ("boundary", "section", "shaft", "head_loads", "installed", "name"))
    wrong = set(numbers) - set(allowed)
    if wrong:
        _fail("pile", "pile", f"{sorted(wrong)} are not numbers of a pile ({list(allowed)})")
    return _with_line(m, vertices, False, name, lambda mm, bid: replace(
        mm, piles=mm.piles + (md.Pile(bid, section, shaft, head_loads=heads, installed=inst,
                                      name=name, **numbers),)))


def set_pile(m: md.Model, index: int, **changes) -> md.Model:
    k = _index(m.piles, index, "pile")
    x = _changed(m.piles[k], changes, f"pile {k}", _fields(md.Pile, ("boundary",)))
    return md.refuse_new_problems(m, replace(m, piles=m.piles[:k] + (x,) + m.piles[k + 1:]))


def delete_pile(m: md.Model, index: int) -> md.Model:
    k = _index(m.piles, index, "pile")
    bid = m.piles[k].boundary
    return replace(m, piles=m.piles[:k] + m.piles[k + 1:],
                   boundaries=tuple(b for b in m.boundaries if b.id != bid))


def set_infinite_pole(m: md.Model, pole) -> md.Model:
    """The pole of the infinite boundary (spec 016, D2); None: the centroid
    of the external boundary."""
    return md.refuse_new_problems(m, replace(m, infinite_pole=None if pole is None else _pt(pole)))


# --------------------------------------------------- the dynamics (spec 028)
def _with_dynamics(m: md.Model, **changes) -> md.Model:
    return md.refuse_new_problems(m, replace(m, dynamics=replace(m.dynamics, **changes)))


def set_dynamics(m: md.Model, **changes) -> md.Model:
    """The settings of the dynamic analysis (spec 028, D3, D6-D8): the step
    of time, Newmark's beta and gamma, the damping of Rayleigh, the mass,
    the gravity and the velocity of the start."""
    allowed = _fields(md.Dynamics, drop=("functions", "loads", "boundaries", "points"))
    return md.refuse_new_problems(m, replace(
        m, dynamics=_changed(m.dynamics, changes, "dynamic settings", allowed)))


def next_function_id(m: md.Model) -> str:
    """A free id for a new function of time: ``f`` and the first number not
    taken."""
    taken = {f.id for f in m.dynamics.functions}
    k = 1
    while f"f{k}" in taken:
        k += 1
    return f"f{k}"


def set_time_function(m: md.Model, function_id: str, **values) -> md.Model:
    """The function of time ``function_id`` with ``values`` (spec 028, D9):
    a new one at the end, or that one changed."""
    values = {k: (tuple(_pt(p) for p in v) if k == "points" else v) for k, v in values.items()}
    allowed = _fields(md.TimeFunction, drop=("id",))
    old = next((f for f in m.dynamics.functions if f.id == function_id), None)
    new = _changed(old or md.TimeFunction(function_id), values,
                   f"time function {function_id!r}", allowed)
    functions = (m.dynamics.functions + (new,) if old is None else
                 tuple(new if f.id == function_id else f for f in m.dynamics.functions))
    return _with_dynamics(m, functions=functions)


def delete_time_function(m: md.Model, function_id: str) -> md.Model:
    """Refused while a dynamic load follows it."""
    where = f"time function {function_id!r}"
    if not any(f.id == function_id for f in m.dynamics.functions):
        _fail("argument", where, "does not exist")
    users = [f"dynamic load {k}" for k, x in enumerate(m.dynamics.loads)
             if x.function == function_id]
    users += [f"thermal condition {k}" for k, x in enumerate(m.thermal_conditions)
              if x.function == function_id]
    if users:
        _fail("in_use", where, f"{', '.join(users)} follow it: change or delete them first")
    return _with_dynamics(m, functions=tuple(f for f in m.dynamics.functions
                                             if f.id != function_id))


def _dynamic_changes(values: dict) -> dict:
    out = dict(values)
    if out.get("vertex") is not None:
        out["vertex"] = _pt(out["vertex"])
    for k in ("x", "y", "normal", "medium_cl", "medium_ct", "medium_weight", "kx", "ky", "cx", "cy",
              "mass"):
        if out.get(k) is not None:
            out[k] = float(out[k])
    if "active" in out:
        out["active"] = tuple(bool(v) for v in out["active"])
    return out


def add_dynamic_load(m: md.Model, kind: str, function: str, **values) -> md.Model:
    """A dynamic load (spec 028, D10, D14) that acts in every dynamic stage
    unless ``active`` says otherwise."""
    new = _changed(md.DynamicLoad(kind, function, active=md.every_stage(m)),
                   _dynamic_changes(values), "dynamic load", _fields(md.DynamicLoad))
    return _with_dynamics(m, loads=m.dynamics.loads + (new,))


def set_dynamic_load(m: md.Model, index: int, **changes) -> md.Model:
    k = _index(m.dynamics.loads, index, "dynamic load")
    new = _changed(m.dynamics.loads[k], _dynamic_changes(changes), f"dynamic load {k}",
                   _fields(md.DynamicLoad))
    return _with_dynamics(m, loads=m.dynamics.loads[:k] + (new,) + m.dynamics.loads[k + 1:])


def delete_dynamic_load(m: md.Model, index: int) -> md.Model:
    k = _index(m.dynamics.loads, index, "dynamic load")
    return _with_dynamics(m, loads=m.dynamics.loads[:k] + m.dynamics.loads[k + 1:])


def add_dynamic_boundary(m: md.Model, kind: str, **values) -> md.Model:
    """A dynamic boundary or the springs, dampers and mass of a vertex (spec
    028, D12-D16), in every dynamic stage unless ``active`` says otherwise."""
    new = _changed(md.DynamicBoundary(kind, active=md.every_stage(m)), _dynamic_changes(values),
                   "dynamic boundary", _fields(md.DynamicBoundary))
    return _with_dynamics(m, boundaries=m.dynamics.boundaries + (new,))


def set_dynamic_boundary(m: md.Model, index: int, **changes) -> md.Model:
    k = _index(m.dynamics.boundaries, index, "dynamic boundary")
    new = _changed(m.dynamics.boundaries[k], _dynamic_changes(changes), f"dynamic boundary {k}",
                   _fields(md.DynamicBoundary))
    b = m.dynamics.boundaries
    return _with_dynamics(m, boundaries=b[:k] + (new,) + b[k + 1:])


def delete_dynamic_boundary(m: md.Model, index: int) -> md.Model:
    b = m.dynamics.boundaries
    k = _index(b, index, "dynamic boundary")
    return _with_dynamics(m, boundaries=b[:k] + b[k + 1:])


def add_history_points(m: md.Model, points, name: str = "") -> md.Model:
    """Points whose history the dynamic stages keep (spec 028, D22): one, or
    several with ``name`` and their number."""
    pts = [_pt(p) for p in points]
    new = tuple(md.HistoryPoint(p, name if len(pts) == 1 else f"{name} {k}".strip())
                for k, p in enumerate(pts, 1))
    return _with_dynamics(m, points=m.dynamics.points + new)


def add_history_line(m: md.Model, start, end, n: int, name: str = "") -> md.Model:
    """``n`` history points, 2 to 10, from ``start`` to ``end``, alike
    apart."""
    if not (md._int(n) and 2 <= n <= 10):
        _fail("argument", "history line", f"{n!r} points: a line has from 2 to 10")
    a, b = _pt(start), _pt(end)
    return add_history_points(m, [(a[0] + (b[0] - a[0]) * k / (n - 1),
                                   a[1] + (b[1] - a[1]) * k / (n - 1)) for k in range(n)], name)


def delete_history_point(m: md.Model, index: int) -> md.Model:
    k = _index(m.dynamics.points, index, "history point")
    return _with_dynamics(m, points=m.dynamics.points[:k] + m.dynamics.points[k + 1:])


# ------------------------------------------------------ the heat (spec 029)
#: the thermal property of a material (D9, D10)
_THERMAL_FIELDS = _fields(md.ThermalProperty)
_FREEZING_FIELDS = _fields(md.FreezingWater)


def set_material_thermal(m: md.Model, material_id: str, clear: bool = False,
                         **changes) -> md.Model:
    """The thermal property of a material (spec 029, D9, D10): a new one from
    the changes, one changed, or none (``clear``)."""
    mat = _material(m, material_id)
    if clear:
        new = replace(mat, thermal=None)
    else:
        unknown = [k for k in changes if k not in _THERMAL_FIELDS]
        if unknown:
            _fail("argument", f"material {material_id!r}",
                  f"has no thermal value {', '.join(map(repr, unknown))} (it has "
                  f"{', '.join(_THERMAL_FIELDS)})")
        if "table" in changes:
            changes["table"] = tuple((float(a), float(b)) for a, b in (changes["table"] or ()))
        if isinstance(changes.get("freezing"), dict):
            # spec 033: the values given change those of the water it has (an empty
            # object removes it)
            given = changes["freezing"]
            unknown = [k for k in given if k not in _FREEZING_FIELDS]
            if unknown:
                _fail("argument", f"material {material_id!r}",
                      f"has no value {', '.join(map(repr, unknown))} of the water that freezes "
                      f"(it has {', '.join(_FREEZING_FIELDS)})")
            if "table" in given:
                given = dict(given, table=tuple((float(a), float(b))
                                                for a, b in (given["table"] or ())))
            # spec 041 (D10): a content given and that of the flow exclude each other
            if given.get("content_source") == md.CONTENT_FLOW:
                given = dict(given, content=given.get("content"))
            elif given.get("content") is not None and "content_source" not in given:
                given = dict(given, content_source=md.CONTENT_GIVEN)
            old = mat.thermal.freezing if mat.thermal is not None else None
            changes["freezing"] = (None if not given
                                   else replace(old or md.FreezingWater(), **given))
        new = replace(mat, thermal=replace(mat.thermal or md.ThermalProperty(), **changes))
    return md.refuse_new_problems(m, replace(m, materials=tuple(
        new if x.id == material_id else x for x in m.materials)))


def set_thermal(m: md.Model, **changes) -> md.Model:
    """The settings of the thermal analysis (spec 029, D6, D11, D15)."""
    s = _changed(m.thermal, changes, "thermal settings", _fields(md.ThermalSettings))
    return md.refuse_new_problems(m, replace(m, thermal=s))


def _thermal_changes(values: dict) -> dict:
    out = dict(values)
    if out.get("vertex") is not None:
        out["vertex"] = _pt(out["vertex"])
    if "h" in out:
        out["h"] = float(out["h"])
    if "active" in out:
        out["active"] = tuple(bool(v) for v in out["active"])
    if "values" in out:
        out["values"] = tuple(float(v) for v in out["values"])
    if "end_values" in out:
        out["end_values"] = tuple(float(v) for v in out["end_values"] or ())
    return out


def add_thermal_condition(m: md.Model, kind: str, value: float = 0.0,
                          span: md.Span | None = None, vertex=None, h: float = 0.0,
                          function: str | None = None, name: str = "", **special) -> md.Model:
    """A thermal condition (spec 029, D13, D14) on a span or at a vertex,
    acting in every stage with ``value`` in all of them; its state stage by
    stage is changed afterwards with ``set_thermal_condition`` (``active``,
    ``values``, and ``end_values``, those at the end of the span of a
    temperature: spec 041, D9). ``special``: the fields of spec 035
    (n_freezing, n_thawing, h_function, maximum, difference, climate)."""
    allowed = ("n_freezing", "n_thawing", "h_function", "maximum", "difference", "climate")
    unknown = [k for k in special if k not in allowed]
    if unknown:
        _fail("argument", "thermal condition", f"has no {', '.join(map(repr, unknown))}")
    c = md.ThermalCondition(kind, span, None if vertex is None else _pt(vertex),
                            md.every_stage(m, True), md.every_stage(m, float(value)), float(h),
                            function, name, **special)
    return md.refuse_new_problems(m, replace(m, thermal_conditions=m.thermal_conditions + (c,)))


def set_thermal_condition(m: md.Model, index: int, **changes) -> md.Model:
    k = _index(m.thermal_conditions, index, "thermal condition")
    c = _changed(m.thermal_conditions[k], _thermal_changes(changes), f"thermal condition {k}",
                 _fields(md.ThermalCondition))
    return md.refuse_new_problems(m, replace(
        m, thermal_conditions=m.thermal_conditions[:k] + (c,) + m.thermal_conditions[k + 1:]))


def delete_thermal_condition(m: md.Model, index: int) -> md.Model:
    k = _index(m.thermal_conditions, index, "thermal condition")
    return replace(m, thermal_conditions=m.thermal_conditions[:k]
                   + m.thermal_conditions[k + 1:])


def add_heat_section(m: md.Model, vertices, name: str = "") -> md.Model:
    """A section of heat transfer (spec 029, D19)."""
    x = md.HeatSection(tuple(_pt(v) for v in vertices), name)
    return md.refuse_new_problems(m, replace(m, heat_sections=m.heat_sections + (x,)))


def delete_heat_section(m: md.Model, index: int) -> md.Model:
    k = _index(m.heat_sections, index, "heat section")
    return replace(m, heat_sections=m.heat_sections[:k] + m.heat_sections[k + 1:])



# ------------------------------------------------------------- spec 035: grids and climates
def set_temperature_grid(m: md.Model, grid_id: str, points=None, method: str | None = None,
                         name: str | None = None) -> md.Model:
    """A grid of temperatures (spec 035, D7), new or changed: its points
    (x, y, T) and its method (``TEMPERATURE_GRID_METHODS``)."""
    old = next((g for g in m.temperature_grids if g.id == grid_id), None)
    g = old or md.TemperatureGrid(grid_id)
    if points is not None:
        g = replace(g, points=tuple(tuple(float(v) for v in q) for q in points))
    if method is not None:
        g = replace(g, method=method)
    if name is not None:
        g = replace(g, name=name)
    grids = (tuple(g if x.id == grid_id else x for x in m.temperature_grids) if old
             else m.temperature_grids + (g,))
    return md.refuse_new_problems(m, replace(m, temperature_grids=grids))


def delete_temperature_grid(m: md.Model, grid_id: str) -> md.Model:
    """Delete a grid of temperatures; a material that uses it is refused."""
    if not any(g.id == grid_id for g in m.temperature_grids):
        _fail("argument", f"temperature grid {grid_id!r}", "does not exist")
    users = [x.id for x in m.materials if x.thermal is not None and x.thermal.grid == grid_id]
    if users:
        _fail("argument", f"temperature grid {grid_id!r}",
              f"is the temperature of the materials {', '.join(map(repr, users))}")
    return replace(m, temperature_grids=tuple(g for g in m.temperature_grids if g.id != grid_id))


def set_climate(m: md.Model, climate_id: str, **changes) -> md.Model:
    """A climate of a surface energy balance (spec 035, D15-D19), new or
    changed; None clears a value."""
    old = next((c for c in m.climates if c.id == climate_id), None)
    c = _changed(old or md.Climate(climate_id), changes, f"climate {climate_id!r}",
                 _fields(md.Climate))
    climates = (tuple(c if x.id == climate_id else x for x in m.climates) if old
                else m.climates + (c,))
    return md.refuse_new_problems(m, replace(m, climates=climates))


def delete_climate(m: md.Model, climate_id: str) -> md.Model:
    """Delete a climate; a surface balance that uses it is refused."""
    if not any(c.id == climate_id for c in m.climates):
        _fail("argument", f"climate {climate_id!r}", "does not exist")
    if any(c.climate == climate_id for c in m.thermal_conditions):
        _fail("argument", f"climate {climate_id!r}", "is the climate of a surface balance")
    return replace(m, climates=tuple(c for c in m.climates if c.id != climate_id))


# ------------------------------------------------------------- annotations (spec 037, D17)
def add_annotation(m: md.Model, kind: str, points, text: str = "",
                   colour: str = md.ANNOTATION_COLOUR, size: float = 10.0) -> md.Model:
    """Add an annotation: it takes no part in the analysis (the model's
    fingerprint does not move)."""
    a = md.Annotation(kind, tuple(_pt(v) for v in points), text, colour, size)
    return md.refuse_new_problems(m, replace(m, annotations=m.annotations + (a,)))


def set_annotation(m: md.Model, index: int, points=None, text=None, colour=None,
                   size=None) -> md.Model:
    k = _index(m.annotations, index, "annotation")
    changes = {key: v for key, v in (("text", text), ("colour", colour), ("size", size))
               if v is not None}
    if points is not None:
        changes["points"] = tuple(_pt(v) for v in points)
    a = replace(m.annotations[k], **changes)
    return md.refuse_new_problems(m, replace(
        m, annotations=m.annotations[:k] + (a,) + m.annotations[k + 1:]))


def delete_annotation(m: md.Model, index: int) -> md.Model:
    k = _index(m.annotations, index, "annotation")
    return replace(m, annotations=m.annotations[:k] + m.annotations[k + 1:])
