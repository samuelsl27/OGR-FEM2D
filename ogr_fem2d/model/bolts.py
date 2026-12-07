# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The bolts on the mesh (spec 014, D2; docs/motor/bulones.md).

A bolt is a straight segment from its head to its tail that does not touch
the mesh: the engine gets it as a chain of bars between its points (rule
11). ``path`` finds them:

* **the crossings** of the segment with the sides of the mesh: for every side
  (two nodes, or three on a six-node triangle, whose curve is the quadratic
  of its shape functions, Zienkiewicz and Taylor 2000, p. 182), the
  parameters where the side meets the line of the bolt, the roots of
  n . (X(s) - head) = 0 (linear, or quadratic on a curved side), kept when
  they fall on the side and inside the bolt. A crossing at a node (several
  sides) is one point; a side along the bolt crosses it nowhere (its bars
  then lie on it and have two candidates);
* **the points**: the head, the crossings and the tail, in order, with any
  other points asked for (where the free length of a tieback ends);
* **the candidates**: the elements that contain each point and the middle of
  each bar (``results.locate.Locator``, the element's own map inverted, so a
  point between the chord and the arc of a curved side is in the element
  whose side is the arc). A point or a bar in no element is out of the mesh:
  ``BoltPathError``.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from ..engine.reference import loads
from ..results.locate import IN, Locator

#: parameters closer than this (times the bolt's length) are one point
MERGE = 1e-9


class BoltPathError(ValueError):
    """A bolt that leaves the mesh, or of no length."""


@dataclass(frozen=True)
class BoltPath:
    """The points of a bolt from its head, their parameter t (0 at the head,
    1 at the tail), the elements containing each, and those containing the
    middle of each bar."""
    points: tuple[tuple[float, float], ...]
    t: tuple[float, ...]
    hosts: tuple[tuple[int, ...], ...]
    bars: tuple[tuple[int, ...], ...]


def _sides(elements):
    """Every side once: (first corner, last corner, its nodes in order)."""
    seen = {}
    for element in elements:
        n = len(element)
        for k in range(3):
            nodes = tuple(element[i] for i in loads.side_nodes(n, k))
            key = (min(nodes[0], nodes[-1]), max(nodes[0], nodes[-1]))
            seen.setdefault(key, nodes)
    return list(seen.values())


def crossings(nodes, elements, head, tail) -> list[float]:
    """The parameters t in (0, 1) where the bolt from ``head`` to ``tail``
    crosses a side of the mesh, in order, merged."""
    (x0, y0), (x1, y1) = head, tail
    length = math.hypot(x1 - x0, y1 - y0)
    if length == 0.0:
        raise BoltPathError("a bolt of no length")
    ex, ey = (x1 - x0) / length, (y1 - y0) / length
    nx, ny = -ey, ex
    lo_x, hi_x = min(x0, x1), max(x0, x1)
    lo_y, hi_y = min(y0, y1), max(y0, y1)
    found = []
    for side in _sides(elements):
        xy = [nodes[i] for i in side]
        xs, ys = [p[0] for p in xy], [p[1] for p in xy]
        pad = 0.25 * (max(xs) - min(xs) + max(ys) - min(ys))
        if max(xs) + pad < lo_x or min(xs) - pad > hi_x or max(ys) + pad < lo_y \
                or min(ys) - pad > hi_y:
            continue
        f = [nx * (p[0] - x0) + ny * (p[1] - y0) for p in xy]
        scale = max(abs(v) for v in f) or 1.0
        if scale <= MERGE * length:
            continue                                   # the side lies on the bolt
        if len(xy) == 2:
            roots = [] if f[0] == f[1] else [f[0] / (f[0] - f[1])]
        else:
            f0, fm, f1 = f
            a, b, c = 2 * f0 - 4 * fm + 2 * f1, -3 * f0 + 4 * fm - f1, f0
            if abs(a) <= 1e-12 * scale:
                roots = [] if b == 0.0 else [-c / b]
            else:
                disc = b * b - 4 * a * c
                if disc < 0.0:
                    disc = 0.0 if disc > -1e-12 * scale * scale else None
                if disc is None:
                    roots = []
                else:
                    q = -0.5 * (b + math.copysign(math.sqrt(disc), b))
                    roots = [q / a] + ([c / q] if q != 0.0 else [])
        for s in roots:
            if not -1e-12 <= s <= 1.0 + 1e-12:
                continue
            s = min(max(s, 0.0), 1.0)
            h, _dh = loads.side_functions(len(xy), s)
            px = sum(hi * p[0] for hi, p in zip(h, xy))
            py = sum(hi * p[1] for hi, p in zip(h, xy))
            t = ((px - x0) * ex + (py - y0) * ey) / length
            if MERGE < t < 1.0 - MERGE:
                found.append(t)
    found.sort()
    out = []
    for t in found:
        if not out or (t - out[-1]) > MERGE:
            out.append(t)
    return out


def path(nodes, elements, head, tail, extra=(), locator: Locator | None = None) -> BoltPath:
    """The points of the bolt from ``head`` to ``tail`` on the mesh, with the
    parameters ``extra`` added (each in (0, 1))."""
    locator = locator or Locator(nodes, elements)
    ts = sorted(set([0.0, 1.0] + crossings(nodes, elements, head, tail) + list(extra)))
    merged = []
    for t in ts:
        if not merged or t - merged[-1] > MERGE:
            merged.append(t)
        elif t in extra:
            merged[-1] = t
    merged[-1] = 1.0
    (x0, y0), (x1, y1) = head, tail
    at = lambda t: (x0 + t * (x1 - x0), y0 + t * (y1 - y0))
    points = [at(t) for t in merged]
    hosts = []
    for k, p in enumerate(points):
        status, hits = locator.find(*p)
        if status != IN:
            where = "head" if k == 0 else "tail" if k == len(points) - 1 else f"point {k}"
            raise BoltPathError(f"its {where} ({p[0]:.6g}, {p[1]:.6g}) is out of the mesh")
        hosts.append(tuple(e for e, _lc in hits))
    bars = []
    for k in range(len(points) - 1):
        mid = at(0.5 * (merged[k] + merged[k + 1]))
        status, hits = locator.find(*mid)
        if status != IN:
            raise BoltPathError(f"it leaves the mesh near ({mid[0]:.6g}, {mid[1]:.6g})")
        bars.append(tuple(e for e, _lc in hits))
    return BoltPath(tuple(points), tuple(merged), tuple(hosts), tuple(bars))


# ----------------------------------------------------------- the four kinds
END_ANCHORED, FULLY_BONDED, INTERFACE, TIEBACK = (
    "end_anchored", "fully_bonded", "interface", "tieback")
KINDS = (END_ANCHORED, FULLY_BONDED, INTERFACE, TIEBACK)


def engine_bolt(nodes, elements, head, tail, kind: str, section: int, first_dof: int,
                plate: bool = True, bonded: float = 1.0, locator: Locator | None = None):
    """(the engine's ``Bolt``, the dofs it takes) of a bolt of ``kind`` from
    ``head`` to ``tail`` (D2), its own dofs numbered from ``first_dof``:

    * end anchored: one bar, its two ends tied, tensioned (only its ends
      need be in the mesh: a strut may span a void);
    * fully bonded: a bar between every two crossings, every point tied;
    * with an interface: every point its own dof (the head tied with a
      ``plate``), the interface on every bar;
    * tieback: the head tied (its plate), one free bar, tensioned, to where
      the ``bonded`` fraction of the length from the tail begins, and from
      there the bolt with an interface."""
    from ..engine import model as em
    locator = locator or Locator(nodes, elements)
    if kind == END_ANCHORED:
        # a spring between its two ends: only they are in the rock (a strut may span a void)
        if math.hypot(tail[0] - head[0], tail[1] - head[1]) == 0.0:
            raise BoltPathError("a bolt of no length")
        hosts = []
        for name, p in (("head", head), ("tail", tail)):
            status, hits = locator.find(*p)
            if status != IN:
                raise BoltPathError(f"its {name} ({p[0]:.6g}, {p[1]:.6g}) is out of the mesh")
            hosts.append(tuple(e for e, _lc in hits))
        bolt = em.Bolt((tuple(head), tuple(tail)), (None, None), tuple(hosts), ((),), (True,),
                       section)
        return bolt, 0
    if kind == FULLY_BONDED:
        p = path(nodes, elements, head, tail, locator=locator)
        n = len(p.points)
        return em.Bolt(p.points, (None,) * n, p.hosts, ((),) * (n - 1), (False,) * (n - 1),
                       section), 0
    if kind == INTERFACE:
        p = path(nodes, elements, head, tail, locator=locator)
        n = len(p.points)
        dofs, k = [], first_dof
        for i in range(n):
            if i == 0 and plate:
                dofs.append(None)
            else:
                dofs.append(k)
                k += 1
        hosts = tuple(h if d is None else () for h, d in zip(p.hosts, dofs))
        return em.Bolt(p.points, tuple(dofs), hosts, p.bars, (False,) * (n - 1), section), \
            k - first_dof
    if kind == TIEBACK:
        if not 0.0 < bonded < 1.0:
            raise BoltPathError("the bonded length of a tieback is above 0 and below its length")
        start = 1.0 - bonded
        p = path(nodes, elements, head, tail, extra=(start,), locator=locator)
        i0 = p.t.index(start)
        points = (p.points[0],) + p.points[i0:]
        n = len(points)
        dofs = (None,) + tuple(range(first_dof, first_dof + n - 1))
        hosts = (p.hosts[0],) + ((),) * (n - 1)
        bars = ((),) + p.bars[i0:]
        return em.Bolt(points, dofs, hosts, bars, (True,) + (False,) * (n - 2), section), n - 1
    raise ValueError(f"the kind {kind!r} is not one of {KINDS}")


# ------------------------------------------------------- the pattern (D7)
NORMAL, RADIAL, ANGLE = "normal", "radial", "angle"
ORIENTATIONS = (NORMAL, RADIAL, ANGLE)


class _Piece:
    """A segment of a span, straight or the minor arc of its centre (the
    mesher's, spec 003, D3): its length, and its point and its normal (on
    the left of the way the span goes) at a length s from its start."""

    def __init__(self, a, b, centre=None):
        self.a, self.b, self.centre = a, b, centre
        if centre is None:
            self.length = math.dist(a, b)
            return
        self.r = 0.5 * (math.dist(a, centre) + math.dist(b, centre))
        self.start = math.atan2(a[1] - centre[1], a[0] - centre[0])
        sweep = math.atan2(b[1] - centre[1], b[0] - centre[0]) - self.start
        sweep = (sweep + math.pi) % (2.0 * math.pi) - math.pi
        self.sweep = sweep
        self.length = self.r * abs(sweep)

    def at(self, s: float):
        """(point, unit normal on the left) at length s."""
        if self.centre is None:
            tx, ty = ((self.b[0] - self.a[0]) / self.length, (self.b[1] - self.a[1]) / self.length)
            return (self.a[0] + s * tx, self.a[1] + s * ty), (-ty, tx)
        angle = self.start + math.copysign(s / self.r, self.sweep)
        c, d = math.cos(angle), math.sin(angle)
        point = (self.centre[0] + self.r * c, self.centre[1] + self.r * d)
        # the tangent is sign(sweep) (-sin, cos); its left normal, -sign(sweep) (cos, sin)
        sign = 1.0 if self.sweep > 0.0 else -1.0
        return point, (-sign * c, -sign * d)


def span_pieces(m, span) -> tuple[list[_Piece], bool]:
    """The pieces of a span in its order, and whether it is a whole closed
    boundary (a ring)."""
    from . import model as md
    b = m.boundary(span.boundary)
    indices = md.span_indices(b, span)
    if b is None or indices is None:
        raise ValueError(f"the span {span!r} is not a stretch of a boundary")
    pieces = []
    for k in indices:
        a, c = b.segment(k)
        attr = b.attr(k)
        pieces.append(_Piece(a, c, attr.arc if attr is not None else None))
    ring = b.closed and span.start is None and span.end is None
    return pieces, ring


def _ground_side(m, head, d, stage: int) -> bool | None:
    """Whether a point a little along ``d`` from ``head`` is in a region not
    excavated in ``stage`` (None: in no region)."""
    from . import model as md
    from . import regions
    eps = 1e-4 * max(1.0, abs(head[0]), abs(head[1]))
    try:
        k = regions.region_of(m, (head[0] + eps * d[0], head[1] + eps * d[1]))
    except md.ModelError:
        return None
    if k is None:
        return True
    return not m.assignments[k].excavated[stage]


def pattern(m, span, spacing: float, length: float, orientation: str = NORMAL, point=None,
            angle: float = 0.0, flip: bool | None = None, stage: int = 0) -> list:
    """The (head, tail) of every bolt of a row along ``span`` (spec 014, D7):
    heads every ``spacing`` measured along the span from its start, the
    last within it, or, round a whole closed boundary, short of the start
    (no bolt twice where the ring closes); each ``length`` long, normal to
    its segment (at a vertex inside the span, along the bisector of the
    normals of its two segments; on an arc, radial), radial from ``point``,
    or at ``angle`` degrees from the horizontal. Into the ground of stage
    ``stage`` (the side that is not excavated), or the other way with
    ``flip`` (None: the ground's side)."""
    if not (spacing > 0.0 and length > 0.0):
        raise ValueError("the spacing and the length are above 0")
    if orientation not in ORIENTATIONS:
        raise ValueError(f"the orientation {orientation!r} is not one of {ORIENTATIONS}")
    pieces, ring = span_pieces(m, span)
    total = sum(p.length for p in pieces)
    tol = 1e-9 * max(1.0, total)
    out = []
    k = 0
    while True:
        s = k * spacing
        if (ring and s >= total - tol) or (not ring and s > total + tol):
            break
        k += 1
        # the piece of s, and the normal (the bisector of two at a vertex)
        start = 0.0
        for i, p in enumerate(pieces):
            if s <= start + p.length + tol or i == len(pieces) - 1:
                break
            start += p.length
        local = min(max(s - start, 0.0), p.length)
        head, normal_here = p.at(local)
        normals = [normal_here]
        n = len(pieces)
        if local <= tol and (i > 0 or ring):
            before = pieces[(i - 1) % n]
            normals.append(before.at(before.length)[1])
        if local >= p.length - tol and (i < n - 1 or ring):
            normals.append(pieces[(i + 1) % n].at(0.0)[1])
        nx = sum(v[0] for v in normals)
        ny = sum(v[1] for v in normals)
        size = math.hypot(nx, ny) or 1.0
        normal = (nx / size, ny / size)
        if orientation == NORMAL:
            d = normal
        elif orientation == ANGLE:
            d = (math.cos(math.radians(angle)), math.sin(math.radians(angle)))
        else:
            r = math.dist(point, head)
            if r <= tol:
                raise ValueError(f"a bolt of the row starts at the point it is radial from, {head}")
            d = ((head[0] - point[0]) / r, (head[1] - point[1]) / r)
        if orientation != RADIAL and flip is None:
            ahead = _ground_side(m, head, d, stage)
            behind = _ground_side(m, head, (-d[0], -d[1]), stage)
            if behind and not ahead:
                d = (-d[0], -d[1])
        if flip:
            d = (-d[0], -d[1])
        out.append((head, (head[0] + length * d[0], head[1] + length * d[1])))
    return out


# ------------------------------------------------- the model's bolts (B)
@dataclass(frozen=True)
class EngineBolts:
    """What the bolts of a model give the engine (spec 014, D2, D6, D8, D9):
    the sections (one per property a bolt has, per metre out of the plane),
    the bolts in the model's order, and per stage which are installed and
    the pull-out forces."""
    sections: tuple
    bolts: tuple
    bolts_active: tuple
    bolt_loads: tuple


def bolt_name(m, k: int) -> str:
    b = m.bolts[k]
    return f"bolt {k}" + (f" ({b.name})" if b.name else "")


def section_of(p):
    """The engine's section of a property, per metre: EA, the forces and the
    interface divided by the spacing (D6)."""
    from ..engine.reference.bolt import BoltSection
    s = p.spacing
    per = lambda v: None if v is None else v / s
    return BoltSection(p.E * p.section_area / s, per(p.capacity), per(p.residual),
                       (p.bond_stiffness or 0.0) / s, per(p.bond_strength), p.pretension / s,
                       p.constant_force)


def engine_bolts(ctx) -> EngineBolts:
    from ..engine import model as em
    from . import model as md
    m = ctx.model
    n_stages = len(m.stages)
    if not m.bolts:
        return EngineBolts((), (), (None,) * n_stages, ((),) * n_stages)
    locator = Locator(ctx.mesh.nodes, ctx.mesh.elements)
    index: dict[str, int] = {}
    sections, bolts, problems = [], [], []
    first = 0
    for k, b in enumerate(m.bolts):
        p = m.bolt_property(b.property)
        if p.id not in index:
            index[p.id] = len(sections)
            sections.append(section_of(p))
        length = math.dist(b.head, b.tail)
        try:
            bolt, used = engine_bolt(ctx.mesh.nodes, ctx.mesh.elements, b.head, b.tail, p.kind,
                                     index[p.id], first, plate=p.plate,
                                     bonded=md.bonded_fraction(p, length) if p.kind == TIEBACK
                                     else 1.0, locator=locator)
        except BoltPathError as err:
            problems.append(em.Problem("bolt", bolt_name(m, k),
                                       f"{err} (spec 014, RF-10): move it into the model"))
            continue
        first += used
        bolts.append(bolt)
    if problems:
        raise md.ModelError(problems)
    active, pulls = [], []
    for s in range(n_stages):
        active.append(tuple(b.installed[s] for b in m.bolts))
        here = []
        for k, b in enumerate(m.bolts):
            if b.pull and b.installed[s]:
                factor = b.pull_factors[s] if b.pull_factors else 1.0
                if factor:
                    spacing = m.bolt_property(b.property).spacing
                    here.append(em.BoltLoad(k, 0, -b.pull * factor / spacing))
        pulls.append(tuple(here))
    return EngineBolts(tuple(sections), tuple(bolts), tuple(active), tuple(pulls))
