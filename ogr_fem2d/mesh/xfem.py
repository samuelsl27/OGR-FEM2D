# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The joints that cut the elements (spec 031, XFEM): the geometry. Given a mesh
of three- or six-node triangles and the polylines of the XFEM joints, this
module finds the pieces into which the joints cut the support of every node,
gives every piece but the node's own a COPY of the node, and returns the
elements renumbered with the copies, the elements that a joint cuts with the
points of their parts, and the stretches of joint that the engine integrates.
No Qt, no model: nodes, elements and lines.

Sources (spec/completed/031-xfem/plan.md, "Formulación"):

* Belytschko, T., Moës, N., Usui, S. and Parimi, C. (2001). "Arbitrary
  discontinuities in finite elements". Int. J. Numer. Meth. Engng 50,
  993-1013: the Heaviside enrichment u = sum N_I (u_I + a_I H) (Eqs. 1,
  4-6), the crossings H(f1), H(f2), H(f1 f2) (Eq. 12), the branches (Eq.
  13); the shifted function H(x) - H(x_I), nought at the nodes, and the
  enriched dofs carried by extra nodes superimposed on the element's (p. 14
  of the preprint); the elements cut, divided to integrate (p. 15).
* Daux, C., Moës, N., Dolbow, J., Sukumar, N. and Belytschko, T. (2000).
  "Arbitrary branched and intersecting cracks with the extended finite
  element method". Int. J. Numer. Meth. Engng 48, 1741-1760: the exact
  equivalence of the mesh that follows a branch and the enrichment (Eqs.
  10-14); "the same number of degrees of freedom per node as twice the
  number of pieces its support are cut into" (Sec. 3.2); the triangles to
  integrate (Sec. 3.3); the slivers, Eqs. (18)-(19), tau = 1e-4 "typically
  used"; the holes, whose integral is omitted (Sec. 4).
* Moës, N., Dolbow, J. and Belytschko, T. (1999). "A finite element method
  for crack growth without remeshing". Int. J. Numer. Meth. Engng 46,
  131-150: a node is enriched if its support is cut into two disjoint
  pieces (p. 5); with the Heaviside alone the crack is shortened to the side
  of the element where it ends (Fig. 5); higher order elements (Sec. 3.2);
  the sub-polygons (Sec. 3.3, Fig. 10).
* Wells, G. N. (2001). Discontinuous modelling of strain localisation and
  failure. Doctoral thesis, TU Delft, ch. 5: the sliver criterion (5.25),
  the side touched by a tip is not enriched (Sec. 5.4.1), the cut six-node
  triangle integrated with three points per sub-triangle (Sec. 5.4.3).

The basis of the copies (D2). If the joints cut the support of node I into
the pieces P_1 ... P_m, the span of the enrichments of the sources on it is
that of N_I chi_p (chi_p the indicator of P_p), and

    u = sum_I N_I sum_p chi_Ip u_Ip,   u_I1 = u_I,  u_Ip = u_I + a_Ip,

a change of basis: u_Ip is a copy of node I, with its two dofs, used by
the part of an element that lies in P_p. A point of that part is then an
ordinary point: the element's shape functions with the copies as nodes.

The pieces. Every element touched by a joint is divided into its FACES by
the joints clipped to it (in the element's coordinates, xi = L2, eta = L3,
the corners mapped affinely: the chords of a curved six-node triangle, D5);
a stretch that ends inside the element (the tip) divides nothing (D3). Two
faces of neighbouring elements touch if they share a stretch of their
common side that no joint covers. The pieces of the support of a node are
the connected sets of the faces of its elements, through its inner sides.
The node's own piece is the one that holds it (the largest one, when it is
on a joint).

The slivers (D4, corrected in v0.0.191). A joint that passes at a hair's
breadth from a corner of the mesh cuts a sliver off its support, and the
sources join it to the rest: the node gets no copy (area <= 1e-4 of the
support's). The sliver's area is negligible, but its stiffness is not: tied
to both sides of the joint, it is a strut across it, and the more the joint
slips the more it carries (stress E u / h, on the sliver's height). With a
rock that yields under friction it does not even break in compression, and a
joint at its limit went on holding. So a joint that passes within NEAR of a
corner goes THROUGH it: there is no sliver, and the node's pieces are the
ones on each side. Only the cut of the elements bends to the corner; the
stretches keep their ends, their length and their normal on the line as it
is drawn, because a kink there, however small, would lock the slip. TAU
stays for what the sources wanted it for, a system that is not singular, at
the precision of this solver: what NEAR leaves is larger, and only several
joints that almost meet at a point can make a piece below it.

One tolerance of coincidence (D4): a point within EPS of a line, in the
coordinates of an element (whose sides are 1 or sqrt 2 long), is on it.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon

#: one geometric tolerance, in the coordinates of an element (D4); a stretch
#: of a side shorter than SHORT (derived from it) is a point
EPS = 1e-9
SHORT = 1e3 * EPS
#: a joint that passes nearer than NEAR of a corner of the mesh goes through
#: it (D4), in the size of the largest element of the corner (the side of the
#: square of twice its area). Between two errors: the joint moves at most
#: this, and a thinner sliver costs its own stress more in the rounding of the
#: LU; here both stay below 1e-3 of the stress applied (measured:
#: docs/motor/xfem.md, "Las astillas")
NEAR = 3e-4
#: the sliver criterion of Daux et al. (2000), Eqs. (18)-(19), and Wells
#: (2001), Eq. (5.25): a piece of the support of a node whose area is at
#: most TAU times the support's is joined to the largest (D4). It is there
#: so that the system is not singular and "is dependent on the precision of
#: the solver" (Wells, Sec. 5.4.1): theirs, 1e-4, ties the two sides of the
#: joint; the piece of a corner that NEAR leaves is of the order of NEAR^2
TAU = 1e-10

#: the corners of the reference triangle, (xi, eta)
_CORNERS = ((0.0, 0.0), (1.0, 0.0), (0.0, 1.0))
#: (xi, eta) of the nodes of a six-node triangle: corners, then mid-sides
#: 4 (1-2), 5 (2-3), 6 (3-1) (Zienkiewicz and Taylor 2000, Fig. 8.15(b))
_NODE_LOCAL = {3: _CORNERS,
               6: _CORNERS + ((0.5, 0.0), (0.5, 0.5), (0.0, 0.5))}
#: the sides of an element: (first corner, second corner, mid-side node)
_SIDES = ((0, 1, 3), (1, 2, 4), (2, 0, 5))


class GeometryError(ValueError):
    """The joints cannot be laid on the mesh (RF-2): what and where."""


@dataclass(frozen=True)
class CutPart:
    """A part of an element that the joints cut: the k nodes it uses (copies
    or not, in the element's order) and its triangles, in the element's
    coordinates (xi, eta)."""
    nodes: tuple[int, ...]
    triangles: tuple[tuple[tuple[float, float], ...], ...]


@dataclass(frozen=True)
class CutElement:
    """An element the joints cut into parts that use different copies."""
    element: int
    parts: tuple[CutPart, ...]


@dataclass(frozen=True)
class Segment:
    """A stretch of joint between two parts (D6, D7): the joint it comes from;
    the element and the nodes of the part on its right (minus) and on its
    left (plus); its ends, from the joint's first vertex towards its last;
    and the coordinates (xi, eta) of its points of integration in the element
    of each side: the two ends, and the middle with six-node triangles. A
    stretch along a side of the mesh has a different element on each side;
    one inside an element, the same."""
    joint: int
    minus_element: int
    minus: tuple[int, ...]
    plus_element: int
    plus: tuple[int, ...]
    start: tuple[float, float]
    end: tuple[float, float]
    minus_local: tuple[tuple[float, float], ...]
    plus_local: tuple[tuple[float, float], ...]

    @property
    def length(self) -> float:
        return math.dist(self.start, self.end)


@dataclass(frozen=True)
class Enrichment:
    """The mesh with the XFEM joints laid on it.

    ``nodes``: those of the mesh, then the copies; ``origin[n]``, the node
    of the mesh that n copies (itself for those of the mesh). ``elements``:
    each element with the copies its single part uses; a cut element keeps
    its own nodes there, and its parts are in ``cut``. ``separated``: (a,
    b, joint), two copies of one node whose pieces the joint separates
    (before the joint is installed they are one, D9). ``drawn`` and
    ``represented``: the length of every joint and the length its stretches
    cover (D3). ``merged``: how many slivers were joined (D4); ``through``:
    how many corners of the mesh a joint is taken through, being nearer than
    ``near`` to it and not on it (D4)."""
    nodes: tuple[tuple[float, float], ...]
    origin: tuple[int, ...]
    elements: tuple[tuple[int, ...], ...]
    cut: tuple[CutElement, ...]
    segments: tuple[Segment, ...]
    separated: tuple[tuple[int, int, int], ...]
    drawn: tuple[float, ...]
    represented: tuple[float, ...]
    merged: int = 0
    tau: float = TAU
    #: for every node with copies and for each copy: the sides of the mesh
    #: through the node, (a, b) with a < b its corners, that its piece
    #: borders; a condition on a side holds the copies that border it (D9)
    borders: tuple[tuple[int, frozenset], ...] = ()
    through: int = 0
    near: float = NEAR

    def bordering(self, node: int, side: tuple[int, int]) -> tuple[int, ...]:
        """The node and its copies whose piece borders the mesh ``side``
        (corner nodes of the mesh, in any order): those a condition on that
        side holds. A node with no copies: itself."""
        key = (min(side), max(side))
        table = dict(self.borders)
        group = (node,) + self.copies.get(node, ())
        if not any(n in table for n in group):
            return (node,)
        return tuple(n for n in group if key in table.get(n, frozenset()))

    @property
    def copies(self) -> dict[int, tuple[int, ...]]:
        """Node of the mesh -> its copies."""
        out: dict[int, list[int]] = {}
        for n, o in enumerate(self.origin):
            if n != o:
                out.setdefault(o, []).append(n)
        return {k: tuple(v) for k, v in out.items()}


# ------------------------------------------------------------ an element
@dataclass
class _Face:
    polygon: Polygon
    #: per side 0, 1, 2: the intervals of t (from its first corner) it borders
    sides: list[list[tuple[float, float]]] = field(default_factory=lambda: [[], [], []])


@dataclass
class _Element:
    e: int
    corners: tuple[tuple[float, float], ...]
    faces: list[_Face]
    #: per side: (t0, t1, joint) of the stretches of joint along it
    along: list[list[tuple[float, float, int]]]
    #: (joint, (xi, eta) start, end) of the stretches inside it
    inside: list[tuple[int, tuple[float, float], tuple[float, float]]]


def _affine(corners):
    (x0, y0), (x1, y1), (x2, y2) = corners
    a, b, c, d = x1 - x0, x2 - x0, y1 - y0, y2 - y0
    det = a * d - b * c
    return x0, y0, a, b, c, d, det


def to_local(corners, xy) -> tuple[float, float]:
    """(xi, eta) of a point by the affine map of the corners."""
    x0, y0, a, b, c, d, det = _affine(corners)
    px, py = xy[0] - x0, xy[1] - y0
    return ((d * px - b * py) / det, (-c * px + a * py) / det)


def to_global(corners, local) -> tuple[float, float]:
    """(x, y) of (xi, eta) by the affine map of the corners."""
    x0, y0, a, b, c, d, _ = _affine(corners)
    xi, eta = local
    return (x0 + a * xi + b * eta, y0 + c * xi + d * eta)


def _side_value(k: int, p) -> float:
    """The signed distance-like value of p to side k (>= 0 inside)."""
    xi, eta = p
    return (eta, 1.0 - xi - eta, xi)[k]


def _side_t(k: int, p) -> float:
    """The parameter of p along side k, from its first corner."""
    xi, eta = p
    return (xi, eta, 1.0 - eta)[k]


def _clip(a, b):
    """The part of the segment a-b (local coordinates) in the reference
    triangle, with EPS, its ends snapped onto the sides they touch; or None."""
    t0, t1 = 0.0, 1.0
    for k in range(3):
        va, vb = _side_value(k, a), _side_value(k, b)
        # where it crosses the side; EPS beyond it only if it hardly comes in:
        # with a small angle to the side, EPS beyond is far along it, and the
        # element across it would see the crossing at another place
        slack = 0.0 if max(va, vb) > EPS else EPS
        ga, gb = va + slack, vb + slack
        if va + EPS < 0.0 and vb + EPS < 0.0:
            return None
        if ga < 0.0:
            t0 = max(t0, ga / (ga - gb))
        elif gb < 0.0:
            t1 = min(t1, ga / (ga - gb))
    if t1 - t0 <= 0.0:
        return None
    p = [(a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])) for t in (t0, t1)]
    out = []
    for q in p:
        xi, eta = q
        if abs(xi) <= 2.0 * EPS:
            xi = 0.0
        if abs(eta) <= 2.0 * EPS:
            eta = 0.0
        if abs(1.0 - xi - eta) <= 2.0 * EPS:
            if xi == 0.0:
                eta = 1.0
            elif eta == 0.0:
                xi = 1.0
            else:
                eta = 1.0 - xi
        out.append((min(max(xi, 0.0), 1.0), min(max(eta, 0.0), 1.0)))
    if math.dist(out[0], out[1]) <= SHORT:
        return None
    return out[0], out[1]


def _on_side(p, q) -> int | None:
    for k in range(3):
        if abs(_side_value(k, p)) <= 2.0 * EPS and abs(_side_value(k, q)) <= 2.0 * EPS:
            return k
    return None


def _element(e: int, corners, joints) -> _Element | None:
    """The faces of element e cut by ``joints`` (j, polyline), or None when
    no joint touches it."""
    along: list[list[tuple[float, float, int]]] = [[], [], []]
    inside = []
    for j, line in joints:
        local = [to_local(corners, p) for p in line]
        for a, b in zip(local, local[1:]):
            got = _clip(a, b)
            if got is None:
                continue
            p, q = got
            k = _on_side(p, q)
            if k is None:
                inside.append((j, p, q))
            else:
                t0, t1 = sorted((_side_t(k, p), _side_t(k, q)))
                along[k].append((t0, t1, j))
    if not inside and not any(along):
        return None
    inside = _split_at_crossings(inside)
    ring = LineString(_CORNERS + (_CORNERS[0],))
    if inside:
        # each stretch a little longer than it is (1e-7 of the element), so
        # that one that ends on a side crosses the ring and is noded with it:
        # the snapped end can be 1e-17 off the side's line
        lines = shapely.union_all([ring] + [LineString(_longer(p, q)) for _, p, q in inside])
        polygons = [g for g in shapely.get_parts(shapely.polygonize(shapely.get_parts(lines)))
                    if g.area > EPS * EPS]
    else:
        polygons = [Polygon(_CORNERS)]
    faces = []
    for poly in polygons:
        face = _Face(poly)
        xy = list(poly.exterior.coords)
        for p, q in zip(xy, xy[1:]):
            k = _on_side(p, q)
            if k is not None:
                t0, t1 = sorted((_side_t(k, p), _side_t(k, q)))
                if t1 - t0 > EPS:
                    face.sides[k].append((t0, t1))
        faces.append(face)
    return _Element(e, corners, faces, along, inside)


def _split_at_crossings(inside):
    """The stretches inside an element split where they cross one another
    (an X or a T inside it): each piece then has one face on each side."""
    out = []
    for i, (j, p, q) in enumerate(inside):
        ts = {0.0, 1.0}
        dx, dy = q[0] - p[0], q[1] - p[1]
        for k, (_j2, a, b) in enumerate(inside):
            if k == i:
                continue
            ex, ey = b[0] - a[0], b[1] - a[1]
            den = dx * ey - dy * ex
            if abs(den) <= EPS * EPS:
                continue
            t = ((a[0] - p[0]) * ey - (a[1] - p[1]) * ex) / den
            u = ((a[0] - p[0]) * dy - (a[1] - p[1]) * dx) / den
            if -EPS <= u <= 1.0 + EPS and SHORT < t < 1.0 - SHORT:
                ts.add(t)
        ts = sorted(ts)
        for t0, t1 in zip(ts, ts[1:]):
            out.append((j, (p[0] + t0 * dx, p[1] + t0 * dy), (p[0] + t1 * dx, p[1] + t1 * dy)))
    return out


def _longer(p, q, d: float = 1e-7):
    """The segment p-q lengthened by d at each end."""
    L = math.dist(p, q)
    ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    return [(p[0] - d * ux, p[1] - d * uy), (q[0] + d * ux, q[1] + d * uy)]


def _whole(e: int, corners) -> _Element:
    return _Element(e, corners, [_Face(Polygon(_CORNERS), [[(0.0, 1.0)], [(0.0, 1.0)], [(0.0, 1.0)]])],
                    [[], [], []], [])


def _locate(faces: list[_Face], p, slack: float = EPS) -> list[int]:
    """The faces that hold the point p (within ``slack``)."""
    pt = Point(p)
    return [i for i, f in enumerate(faces) if f.polygon.distance(pt) <= slack]


def _intervals_minus(lo: float, hi: float, covered) -> float:
    """The length of [lo, hi] that ``covered`` (intervals) leaves."""
    if hi - lo <= 0.0:
        return 0.0
    pieces = sorted((max(a, lo), min(b, hi)) for a, b in covered if min(b, hi) > max(a, lo))
    free, at = 0.0, lo
    for a, b in pieces:
        if a > at:
            free += a - at
        at = max(at, b)
    return free + max(0.0, hi - at)


# ------------------------------------------------------------ the mesh
def enrich(nodes, elements, joints, tau: float = TAU, near: float = NEAR) -> Enrichment:
    """Lay the XFEM ``joints`` (polylines, one per joint, in order) on the
    mesh of three- or six-node triangles (``nodes``, ``elements``), with the
    two numbers of the slivers (D4): ``near``, how near of a corner a joint
    goes through it, and ``tau``, the piece that is joined to the rest."""
    nodes = [tuple(map(float, p)) for p in nodes]
    elements = [tuple(e) for e in elements]
    kinds = {len(e) for e in elements}
    if not kinds <= {3, 6} or len(kinds) > 1:
        raise GeometryError("XFEM joints need one kind of triangle, of three or six nodes "
                            "(spec 031, D1)")
    k_nodes = kinds.pop() if kinds else 3
    lines = [[tuple(map(float, p)) for p in line] for line in joints]
    drawn = tuple(sum(math.dist(a, b) for a, b in zip(line, line[1:])) for line in lines)
    lines = [_reaching(line, nodes, elements) for line in lines]
    straight = lines                     # as they are drawn: the frame of the stretches
    corners_of = _corner_sizes(nodes, elements)
    laid = [_through(line, corners_of, near) for line in lines]
    lines = [line for line, _ in laid]
    bent = [bool(moved) or any(p not in line for p in drawn_line)
            for (line, moved), drawn_line in zip(laid, straight)]
    through = len(set().union(*(moved for _, moved in laid)))

    def frame(j, a, b):
        """The ends of a stretch on the joint as it is drawn (D4)."""
        return (_onto(straight[j], a), _onto(straight[j], b)) if bent[j] else (a, b)
    boxes = [(min(p[0] for p in ln), min(p[1] for p in ln), max(p[0] for p in ln),
              max(p[1] for p in ln)) for ln in lines]

    # the elements the joints touch
    touched: dict[int, _Element] = {}
    for e, element in enumerate(elements):
        corners = tuple(nodes[n] for n in element[:3])
        x0, y0, a, b, c, d, det = _affine(corners)
        if det <= 0.0:
            raise GeometryError(f"element {e} is not counter-clockwise")
        xs, ys = [p[0] for p in corners], [p[1] for p in corners]
        size = math.sqrt(det)
        nearby = [(j, lines[j]) for j, (bx0, by0, bx1, by1) in enumerate(boxes)
                  if bx0 <= max(xs) + EPS * size and bx1 >= min(xs) - EPS * size
                  and by0 <= max(ys) + EPS * size and by1 >= min(ys) - EPS * size]
        if nearby:
            got = _element(e, corners, nearby)
            if got is not None:
                touched[e] = got

    # the sides of the mesh: (corner a, corner b) sorted -> [(element, side)]
    sides: dict[tuple[int, int], list[tuple[int, int]]] = {}
    support: dict[int, list[int]] = {}
    for e, element in enumerate(elements):
        for k, (i, j, _m) in enumerate(_SIDES):
            a, b = element[i], element[j]
            sides.setdefault((min(a, b), max(a, b)), []).append((e, k))
        for n in element:
            support.setdefault(n, []).append(e)
    for key, owners in sides.items():
        if len(owners) == 1 and owners[0][0] in touched:
            e, k = owners[0]
            if touched[e].along[k]:
                raise GeometryError(f"a joint lies on the outer boundary, along a side of element {e} "
                                    "(spec 031, D16)")

    def info(e: int) -> _Element:
        return touched.get(e) or _whole(e, tuple(nodes[n] for n in elements[e][:3]))

    def normalised(e: int, k: int, t0: float, t1: float) -> tuple[float, float]:
        i, j, _m = _SIDES[k]
        a, b = elements[e][i], elements[e][j]
        return (t0, t1) if a < b else (1.0 - t1, 1.0 - t0)

    # the nodes whose support may be cut: those of the elements touched
    candidates = sorted({n for e in touched for n in elements[e]})
    piece_of: dict[tuple[int, int, int], int] = {}   # (node, element, face) -> its copy
    new_nodes = list(nodes)
    origin = list(range(len(nodes)))
    separated: list[tuple[int, int, int]] = []
    borders: list[tuple[int, frozenset]] = []
    merged = 0
    for n in candidates:
        els = support[n]
        if not any(e in touched for e in els):
            continue
        faces = [(e, f) for e in els for f in range(len(info(e).faces))]
        index = {ef: i for i, ef in enumerate(faces)}
        parent = list(range(len(faces)))

        def root(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        across: list[tuple[int, int, int]] = []     # (face, face, joint)
        # inside an element: the faces a stretch of joint separates
        for e in els:
            el = info(e)
            if len(el.faces) < 2:
                continue
            for j, p, q in el.inside:
                mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
                nx, ny = -(q[1] - p[1]), q[0] - p[0]
                h = math.hypot(nx, ny)
                d = 1e3 * EPS / h
                left = _locate(el.faces, (mid[0] + d * nx, mid[1] + d * ny), 0.0)
                right = _locate(el.faces, (mid[0] - d * nx, mid[1] - d * ny), 0.0)
                if left and right and left[0] != right[0]:
                    across.append((index[(e, left[0])], index[(e, right[0])], j))
        # through the inner sides of the support
        for i, e in enumerate(els):
            for e2 in els[i + 1:]:
                common = set(elements[e][:3]) & set(elements[e2][:3])
                if len(common) != 2:
                    continue
                a, b = sorted(common)
                (ea, ka), (eb, kb) = [o for o in sides[(a, b)] if o[0] in (e, e2)]
                ia, ib = info(ea), info(eb)
                cover = ([(*normalised(ea, ka, t0, t1), j) for t0, t1, j in ia.along[ka]]
                         + [(*normalised(eb, kb, t0, t1), j) for t0, t1, j in ib.along[kb]])
                for fa, face_a in enumerate(ia.faces):
                    for fb, face_b in enumerate(ib.faces):
                        for s0, s1 in face_a.sides[ka]:
                            u0, u1 = normalised(ea, ka, s0, s1)
                            for r0, r1 in face_b.sides[kb]:
                                v0, v1 = normalised(eb, kb, r0, r1)
                                lo, hi = max(u0, v0), min(u1, v1)
                                if hi - lo <= SHORT:
                                    continue
                                if _intervals_minus(lo, hi, [(c0, c1) for c0, c1, _ in cover]) > SHORT:
                                    parent[root(index[(ea, fa)])] = root(index[(eb, fb)])
                                for c0, c1, j in cover:
                                    if min(c1, hi) - max(c0, lo) > SHORT:
                                        across.append((index[(ea, fa)], index[(eb, fb)], j))
        # the pieces, their areas, the slivers
        area = {}
        for i, (e, f) in enumerate(faces):
            el = info(e)
            corners = el.corners
            det = _affine(corners)[6]
            area[root(i)] = area.get(root(i), 0.0) + el.faces[f].polygon.area * det
        pieces = sorted(area)
        if len(pieces) < 2:
            continue
        total = sum(area.values())
        while len(area) > 1:
            small = min(area, key=lambda r: (area[r], r))
            if area[small] > tau * total:
                break
            big = max((r for r in area if r != small), key=lambda r: (area[r], -r))
            for i in range(len(faces)):
                if root(i) == small:
                    parent[i] = big
            parent[small] = big
            area[big] += area.pop(small)
            merged += 1
        if len(area) < 2:
            continue
        # the node's own piece
        held = []
        for i, (e, f) in enumerate(faces):
            el = info(e)
            local = _NODE_LOCAL[k_nodes][elements[e].index(n)]
            if el.faces[f].polygon.distance(Point(local)) <= EPS:
                held.append(root(i))
        own = max(set(held) or set(area), key=lambda r: (area[r], -r))
        copy = {own: n}
        for r in sorted(area, key=lambda r: min(i for i in range(len(faces)) if root(i) == r)):
            if r not in copy:
                copy[r] = len(new_nodes)
                new_nodes.append(nodes[n])
                origin.append(n)
        for i, (e, f) in enumerate(faces):
            piece_of[(n, e, f)] = copy[root(i)]
        # the sides of the mesh through n each piece borders
        touch: dict[int, set] = {c: set() for c in copy.values()}
        for i, (e, f) in enumerate(faces):
            face = info(e).faces[f]
            for k, (ci, cj, _m) in enumerate(_SIDES):
                a, b = elements[e][ci], elements[e][cj]
                if n in (a, b) or (k_nodes == 6 and elements[e][_SIDES[k][2]] == n):
                    if any(t1 - t0 > SHORT for t0, t1 in face.sides[k]):
                        touch[copy[root(i)]].add((min(a, b), max(a, b)))
        borders.extend((c, frozenset(s)) for c, s in sorted(touch.items()))
        seen = set()
        for fa, fb, j in across:
            a, b = copy[root(fa)], copy[root(fb)]
            if a != b and (min(a, b), max(a, b), j) not in seen:
                seen.add((min(a, b), max(a, b), j))
                separated.append((min(a, b), max(a, b), j))

    # the elements: renumbered, or cut into parts
    out_elements = list(elements)
    face_nodes: dict[tuple[int, int], tuple[int, ...]] = {}
    cut = []
    for e in sorted(touched):
        el = touched[e]
        tuples = [tuple(piece_of.get((n, e, f), n) for n in elements[e]) for f in range(len(el.faces))]
        for f, t in enumerate(tuples):
            face_nodes[(e, f)] = t
        if len(set(tuples)) == 1:
            out_elements[e] = tuples[0]
            continue
        parts = []
        for f, face in enumerate(el.faces):
            tris = shapely.get_parts(shapely.constrained_delaunay_triangles(face.polygon))
            triangles = []
            for t in tris:
                xy = list(t.exterior.coords)[:3]
                # counter-clockwise, as the reference triangle
                s = ((xy[1][0] - xy[0][0]) * (xy[2][1] - xy[0][1])
                     - (xy[2][0] - xy[0][0]) * (xy[1][1] - xy[0][1]))
                if s < 0.0:
                    xy = [xy[0], xy[2], xy[1]]
                if abs(s) > EPS * EPS:
                    triangles.append(tuple((float(x), float(y)) for x, y in xy))
            parts.append(CutPart(tuples[f], tuple(triangles)))
        cut.append(CutElement(e, tuple(parts)))
    # an untouched element next to a cut support may still need copies: its
    # nodes' pieces were computed with it as one face
    for e in range(len(elements)):
        if e in touched:
            continue
        out_elements[e] = tuple(piece_of.get((n, e, 0), n) for n in elements[e])

    # the stretches of joint
    segments = []
    represented = [0.0] * len(lines)
    mid = k_nodes == 6

    def points(p, q):
        return (p, q, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)) if mid else (p, q)

    for e in sorted(touched):
        el = touched[e]
        if len(el.faces) < 2:
            continue
        for j, p, q in el.inside:
            a, b = to_global(el.corners, p), to_global(el.corners, q)
            line = lines[j]
            # from the joint's first vertex towards its last
            direction = _direction(line, a, b)
            if direction < 0:
                p, q, a, b = q, p, b, a
            m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            nx, ny = -(q[1] - p[1]), q[0] - p[0]
            h = math.hypot(nx, ny)
            d = 1e3 * EPS / h
            left = _locate(el.faces, (m[0] + d * nx, m[1] + d * ny), 0.0)
            right = _locate(el.faces, (m[0] - d * nx, m[1] - d * ny), 0.0)
            if not left or not right or left[0] == right[0]:
                continue
            minus, plus = face_nodes[(e, right[0])], face_nodes[(e, left[0])]
            if minus == plus:
                continue
            local = points(p, q)
            a, b = frame(j, a, b)
            segments.append(Segment(j, e, minus, e, plus, a, b, local, local))
            represented[j] += math.dist(a, b)
    done: dict[tuple, list[tuple[float, float]]] = {}
    for e in sorted(touched):
        el = touched[e]
        for k in range(3):
            i, jj, _m = _SIDES[k]
            key = (min(elements[e][i], elements[e][jj]), max(elements[e][i], elements[e][jj]))
            for t0, t1, j in el.along[k]:
                e2, k2 = [o for o in sides[key] if o[0] != e][0]
                el2 = info(e2)
                # where another joint reaches the side the parts change, on
                # either element: one stretch per pair of parts
                ends = {normalised(e, k, *normalised(e2, k2, r0, r1)) for f in el2.faces
                        for r0, r1 in f.sides[k2]} | {r for f in el.faces for r in f.sides[k]}
                cuts = [t0]
                for t in sorted({t for r in ends for t in r}):
                    if t - cuts[-1] > SHORT and t1 - t > SHORT:
                        cuts.append(t)
                for u0, u1 in zip(cuts, cuts[1:] + [t1]):
                    lo, hi = normalised(e, k, u0, u1)
                    # already laid, from the element on the other side
                    if any(d0 < (lo + hi) / 2 < d1 for d0, d1 in done.get((key, j), ())):
                        continue
                    done.setdefault((key, j), []).append((lo, hi))
                    p, q = _on_t(k, u0), _on_t(k, u1)
                    a, b = to_global(el.corners, p), to_global(el.corners, q)
                    if _direction(lines[j], a, b) < 0:
                        p, q, a, b = q, p, b, a
                    # which of the two elements is on the left of a -> b
                    centre = to_global(el.corners, (1 / 3, 1 / 3))
                    cross = (b[0] - a[0]) * (centre[1] - a[1]) - (b[1] - a[1]) * (centre[0] - a[0])
                    f1 = _locate(el.faces, _inward(k, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2), 1e3 * EPS)
                    pl, ql = to_local(el2.corners, a), to_local(el2.corners, b)
                    k2_mid = ((pl[0] + ql[0]) / 2, (pl[1] + ql[1]) / 2)
                    f2 = _locate(el2.faces, _inward(k2, *k2_mid), 1e3 * EPS)
                    n1 = face_nodes.get((e, f1[0]), out_elements[e]) if f1 else out_elements[e]
                    n2 = face_nodes.get((e2, f2[0]), out_elements[e2]) if f2 else out_elements[e2]
                    (pe, pn, pp_), (me, mn, mp_) = (((e, n1, points(p, q)), (e2, n2, points(pl, ql)))
                                                    if cross > 0 else
                                                    ((e2, n2, points(pl, ql)), (e, n1, points(p, q))))
                    if pn == mn:
                        continue
                    a, b = frame(j, a, b)
                    segments.append(Segment(j, me, mn, pe, pn, a, b, mp_, pp_))
                    represented[j] += math.dist(a, b)
    return Enrichment(tuple(new_nodes), tuple(origin), tuple(out_elements), tuple(cut),
                      tuple(segments), tuple(separated), drawn, tuple(represented), merged, tau,
                      tuple(borders), through, near)


#: how much each end of a joint is lengthened, in the size of the element it
#: falls in (D3): beyond the chord of a curved side of the mesh (a sagitta of
#: h / (8 R) of h), and short of crossing the next element
REACH = 0.05


def _reaching(line, nodes, elements):
    """The polyline with each end lengthened by REACH times the size of the
    element nearest to it (D3, D5): an end on a curved boundary of the mesh,
    inside the chord of its element, reaches that side; one inside the
    material stays a tip, which stops at the last side it crosses as
    before."""
    if len(line) < 2:
        return line
    out = list(line)
    for end, before in ((0, 1), (-1, -2)):
        p, q = out[end], out[before]
        L = math.dist(p, q)
        if L == 0.0:
            continue
        best, h = math.inf, 0.0
        for element in elements:
            c = [nodes[n] for n in element[:3]]
            cx, cy = sum(x for x, _ in c) / 3.0, sum(y for _, y in c) / 3.0
            d = math.hypot(cx - p[0], cy - p[1])
            if d < best:
                area = abs((c[1][0] - c[0][0]) * (c[2][1] - c[0][1])
                           - (c[2][0] - c[0][0]) * (c[1][1] - c[0][1])) / 2.0
                best, h = d, math.sqrt(2.0 * area)
        t = REACH * h / L
        out[end] = (p[0] + t * (p[0] - q[0]), p[1] + t * (p[1] - q[1]))
    return out


def _corner_sizes(nodes, elements) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The corners of the mesh, in order, their places and the size of the
    largest element of each (the side of the square of twice its area)."""
    ids = np.array([element[:3] for element in elements], dtype=int).reshape(-1, 3)
    xy = np.asarray(nodes, dtype=float).reshape(-1, 2)
    a, b, c = xy[ids[:, 0]], xy[ids[:, 1]], xy[ids[:, 2]]
    det = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    size = np.zeros(len(xy))
    np.maximum.at(size, ids.ravel(), np.repeat(np.sqrt(np.abs(det)), 3))
    corners = np.unique(ids)
    return corners, xy[corners], size[corners]


def _through(line, corners, near: float):
    """The polyline taken through the corners of the mesh it passes nearer
    than ``near`` of (D4), and those it was not on: each comes in where it is
    along the line, and a vertex of the line that near of one gives way to
    it."""
    ids, xy, size = corners
    if len(line) < 2 or not len(ids) or near <= 0.0:
        return line, set()
    reach = near * size
    out: list[tuple[float, float]] = []
    moved = set()
    taken: list[tuple[tuple[float, float], float]] = []      # (corner, its reach)
    for k, (p, q) in enumerate(zip(line, line[1:])):
        out.append(p)
        d = np.array([q[0] - p[0], q[1] - p[1]])
        L2 = float(d @ d)
        if L2 == 0.0:
            continue
        r = xy - np.array(p)
        t = np.clip((r @ d) / L2, 0.0, 1.0)
        far = np.hypot(r[:, 0] - t * d[0], r[:, 1] - t * d[1])
        for i in sorted(np.flatnonzero(far <= reach), key=lambda i: (t[i], i)):
            corner = (float(xy[i, 0]), float(xy[i, 1]))
            out.append(corner)
            taken.append((corner, float(reach[i])))
            if far[i] > EPS * size[i]:
                moved.add(int(ids[i]))
    out.append(line[-1])
    if not taken:
        return line, moved
    on = {c for c, _ in taken}
    kept = [p for p in out if p in on or all(math.dist(p, c) > d for c, d in taken)]
    return [p for i, p in enumerate(kept) if i == 0 or p != kept[i - 1]], moved


def _onto(line, p) -> tuple[float, float]:
    """The point of the polyline nearest to p."""
    best, at = math.inf, p
    for u, v in zip(line, line[1:]):
        L2 = (v[0] - u[0]) ** 2 + (v[1] - u[1]) ** 2
        if L2 == 0.0:
            continue
        t = max(0.0, min(1.0, ((p[0] - u[0]) * (v[0] - u[0]) + (p[1] - u[1]) * (v[1] - u[1])) / L2))
        q = (u[0] + t * (v[0] - u[0]), u[1] + t * (v[1] - u[1]))
        d = math.dist(p, q)
        if d < best:
            best, at = d, q
    return at


def _on_t(k: int, t: float) -> tuple[float, float]:
    """The point of side k at parameter t from its first corner."""
    return ((t, 0.0), (1.0 - t, t), (0.0, 1.0 - t))[k]


def _inward(k: int, xi: float, eta: float) -> tuple[float, float]:
    """A point a little inside the element from (xi, eta) on side k."""
    d = 1e3 * EPS
    return ((xi, eta + d), (xi - d, eta - d), (xi + d, eta))[k]


def _direction(line, a, b) -> float:
    """+1 when a -> b runs from the polyline's first vertex towards its last,
    -1 otherwise: by the position along the polyline of the two points."""
    def along(p):
        best, at, s = math.inf, 0.0, 0.0
        for u, v in zip(line, line[1:]):
            L = math.dist(u, v)
            if L == 0.0:
                continue
            t = max(0.0, min(1.0, ((p[0] - u[0]) * (v[0] - u[0]) + (p[1] - u[1]) * (v[1] - u[1])) / L ** 2))
            q = (u[0] + t * (v[0] - u[0]), u[1] + t * (v[1] - u[1]))
            dd = math.dist(p, q)
            if dd < best:
                best, at = dd, s + t * L
            s += L
        return at
    return 1.0 if along(b) >= along(a) else -1.0
