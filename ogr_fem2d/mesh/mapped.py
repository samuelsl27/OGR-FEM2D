# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The mapped mesh (spec 021, D8): every region of four corners meshed by
blending functions, quadrilaterals or triangles.

Source: Zienkiewicz, O. C. and Taylor, R. L. (2000). *The Finite Element
Method*, 5th ed., vol. 1, §9.12, "Generation of finite element meshes by
mapping. Blending functions", Eqs. (9.45)-(9.49), pp. 226-229 (Gordon and
Hall's blending): with the linear interpolations N1 = (1 - xi)/2, N2 = (1 +
xi)/2 between opposite sides, P_xi + P_eta - P_xi P_eta interpolates the
four sides exactly (Eq. 9.49), so the mesh follows a curved side with no
geometric error.

How it is applied here, on the input of spec 003 (``geometry.MeshInput``)
with ``settings.kind = "mapped"``:

1. **The corners of a region.** Along its outline (anticlockwise), a point
   between two straight segments that go on in the same direction is not a
   corner: |(p - q) x (r - p)| <= 1e-9 |p - q| |r - p| and (p - q).(r - p)
   > 0. Every other point is (an arc always ends a side). A region needs
   exactly four corners and no hole (``mapped_region``). Its sides are the
   pieces of the outline between consecutive corners, each of one segment
   or more.
2. **The divisions.** Those of step 1: the forced ones of a segment, or
   max(the least of its arc, ceil(L / h)) with the ``size`` h of the
   settings (D5 of spec 003). Then the opposite sides of every region are
   made equal: the sides of one segment are joined with their opposite of
   one segment (a union of sets); a group takes the forced divisions of its
   segments when it has them (two forced numbers that differ:
   ``mapped_divisions``) or the largest of its own. Then, as long as
   something changes, a group of one free segment opposite a side of
   several segments takes that side's total. At the end every region checks
   that its opposite sides add up alike; if not, ``mapped_divisions`` names
   the region, the sides and their divisions (RF-2).
3. **The nodes of the sides**: the input points, then the new nodes segment
   by segment in the order of ``geometry.segments`` (equal lengths on a
   straight segment, equal angles on an arc), as ``discretize``.
4. **The interior** of a region, its corners c0 to c3 in the order of its
   outline starting at the one of least point index; B(i) the nodes of the
   side c0 -> c1 (i = 0..n), R(j) those of c1 -> c2 (j = 0..m), T(i) those of
   c3 -> c2 (the side c2 -> c3 reversed) and L(j) those of c0 -> c3 (the
   side c3 -> c0 reversed); with u = i / n and v = j / m, Eq. (9.49) with
   the index of each node as the parameter of its side (our choice: it gives
   back every node of the outline, and on a region of four straight sides
   with equal divisions on opposite sides, the bilinear map of its corners):

       P(i, j) = (1 - u) L(j) + u R(j) + (1 - v) B(i) + v T(i)
                 - [(1 - u)(1 - v) c0 + u (1 - v) c1 + u v c2 + (1 - u) v c3]

   The cells (i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1), anticlockwise.
5. **The elements**: four nodes, the cells; eight, the cells with the
   mid-side nodes of ``quadratic.promote`` (in the middle of the side, or on
   the arc); three, every cell cut by its shorter diagonal (a tie, the one
   from its first corner); six, those promoted.
6. **The numbering**: the points of step 3, then the interior nodes region
   by region (j, then i), then the mid-side nodes in the order of
   ``promote``: the same input gives the same mesh (D11 of spec 003).
7. **The checks** of spec 003 (``checks.check``: det J > 0 everywhere, a
   conforming mesh) and the mesh of ``mesher.Mesh``, with its notes (rule
   12): the kind, the elements, the size, the divisions of every segment
   asked and given, the corners and the cells of every region.
8. **The joints** (spec 015), with triangles only and along the sides of the
   regions (the mesh has no other lines): split as in the other meshes
   (``mesher._split_joints``).

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from ..engine.model import Problem
from . import _trig, checks, discretize, quadratic
from . import geometry as g

#: How far from straight a point between two straight segments may be and
#: still not be a corner, relative to the lengths of the two (rounding).
STRAIGHT = 1e-9


@dataclass(frozen=True)
class _Side:
    """A side of a region: its segments in the order of the outline, each
    as (segment index, forward), forward when the outline goes from the
    segment's a to its b."""
    pieces: tuple[tuple[int, bool], ...]


def _seg_index(segs) -> dict:
    return {g._key(s.a, s.b): k for k, s in enumerate(segs)}


def corners_of(m: g.MeshInput, r: int, segs, index) -> list[int]:
    """The positions in the outline of region r of its corners."""
    ring = m.regions[r].outline
    n = len(ring)
    out = []
    for t in range(n):
        q, p, s = ring[t - 1], ring[t], ring[(t + 1) % n]
        a = segs[index[g._key(q, p)]]
        b = segs[index[g._key(p, s)]]
        if a.arc is None and b.arc is None:
            (qx, qy), (px, py), (sx, sy) = m.points[q], m.points[p], m.points[s]
            ux, uy, vx, vy = px - qx, py - qy, sx - px, sy - py
            cross = ux * vy - uy * vx
            if (abs(cross) <= STRAIGHT * math.hypot(ux, uy) * math.hypot(vx, vy)
                    and ux * vx + uy * vy > 0.0):
                continue
        out.append(t)
    return out


def _sides(m: g.MeshInput, r: int, segs, index, corners: list[int]) -> list[_Side]:
    """The four sides of region r, from its corner of least point index."""
    ring = m.regions[r].outline
    n = len(ring)
    first = min(range(4), key=lambda k: ring[corners[k]])
    order = corners[first:] + corners[:first]
    out = []
    for k in range(4):
        start, end = order[k], order[(k + 1) % 4]
        pieces = []
        t = start
        while t != end:
            a, b = ring[t], ring[(t + 1) % n]
            s = index[g._key(a, b)]
            pieces.append((s, segs[s].a == a))
            t = (t + 1) % n
        out.append(_Side(tuple(pieces)))
    return out


def problems_of(m: g.MeshInput) -> list[Problem]:
    """The regions a mapped mesh cannot mesh (``mapped_region``)."""
    segs = g.segments(m)
    index = _seg_index(segs)
    out = []
    for r, region in enumerate(m.regions):
        if region.holes:
            out.append(Problem("mapped_region", f"region {r}",
                               "has holes: a mapped mesh needs regions of four sides and no hole "
                               "(spec 021, D8); divide it into blocks of four sides"))
            continue
        found = corners_of(m, r, segs, index)
        if len(found) != 4:
            out.append(Problem("mapped_region", f"region {r}",
                               f"has {len(found)} corners (points where its outline turns), not "
                               "four: a mapped mesh needs regions of four sides (spec 021, D8); "
                               "divide it into blocks of four sides"))
    return out


def divisions(m: g.MeshInput) -> tuple[dict[int, int], dict[int, int], list[Problem]]:
    """The divisions of every segment: asked (step 1) and given (made equal
    on opposite sides), and the problems found (``mapped_divisions``)."""
    segs = g.segments(m)
    index = _seg_index(segs)
    st = m.settings
    asked: dict[int, int] = {}
    for k, s in enumerate(segs):
        if s.divisions is not None:
            asked[k] = s.divisions
        else:
            asked[k] = max(g.minimum_divisions(m, s),
                           math.ceil(discretize.segment_length(m, s) / st.size))
    sides = {r: _sides(m, r, segs, index, corners_of(m, r, segs, index))
             for r in range(len(m.regions))}
    parent = list(range(len(segs)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for four in sides.values():
        for a, b in ((four[0], four[2]), (four[1], four[3])):
            if len(a.pieces) == 1 and len(b.pieces) == 1:
                ra, rb = find(a.pieces[0][0]), find(b.pieces[0][0])
                if ra != rb:
                    parent[max(ra, rb)] = min(ra, rb)
    groups: dict[int, list[int]] = {}
    for k in range(len(segs)):
        groups.setdefault(find(k), []).append(k)
    out: list[Problem] = []
    given = dict(asked)
    fixed: set[int] = set()
    name = lambda k: f"segment {segs[k].a}-{segs[k].b}"            # noqa: E731
    for root, members in groups.items():
        forced = sorted({segs[k].divisions for k in members if segs[k].divisions is not None})
        if len(forced) > 1:
            out.append(Problem("mapped_divisions", ", ".join(name(k) for k in members),
                               f"opposite sides with different forced divisions {forced}: a "
                               "mapped mesh needs the same on opposite sides (spec 021, D8)"))
            continue
        value = forced[0] if forced else max(asked[k] for k in members)
        for k in members:
            given[k] = value
        if forced:
            fixed.add(root)

    def total(side):
        return sum(given[k] for k, _f in side.pieces)

    for _round in range(len(groups) + 1):
        changed = False
        for four in sides.values():
            for a, b in ((four[0], four[2]), (four[2], four[0]), (four[1], four[3]),
                         (four[3], four[1])):
                if len(a.pieces) == 1 and len(b.pieces) > 1:
                    root = find(a.pieces[0][0])
                    want = total(b)
                    if root not in fixed and given[a.pieces[0][0]] != want:
                        for k in groups[root]:
                            given[k] = want
                        fixed.add(root)
                        changed = True
        if not changed:
            break
    for r, four in sides.items():
        for a, b in ((four[0], four[2]), (four[1], four[3])):
            if total(a) != total(b):
                out.append(Problem(
                    "mapped_divisions", f"region {r}",
                    f"opposite sides with {total(a)} and {total(b)} divisions "
                    f"({', '.join(name(k) for k, _f in a.pieces)} against "
                    f"{', '.join(name(k) for k, _f in b.pieces)}): a mapped mesh needs the same "
                    "on opposite sides (spec 021, D8)"))
    return asked, given, out


def mesh(m: g.MeshInput):
    """The mapped mesh of a valid input (``geometry.validate`` has passed,
    with ``kind = "mapped"``); MeshInputError with the problems of D8."""
    from .mesher import Mesh, _split_joints, boundary_map
    found = problems_of(m)
    if found:
        raise g.MeshInputError(found)
    asked, given, found = divisions(m)
    if found:
        raise g.MeshInputError(found)
    segs = g.segments(m)
    index = _seg_index(segs)
    points = list(m.points)
    chains: dict[int, tuple[int, ...]] = {}
    arc_edges: dict[tuple[int, int], g.Point] = {}
    for k, s in enumerate(segs):
        n = given[k]
        a, b = m.points[s.a], m.points[s.b]
        inner = (discretize._line_points(a, b, n) if s.arc is None
                 else discretize._arc_points(a, b, s.arc.centre, n))
        ids = list(range(len(points), len(points) + len(inner)))
        points.extend(inner)
        chains[k] = (s.a, *ids, s.b)
        if s.arc is not None:
            for p, q in zip(chains[k], chains[k][1:]):
                arc_edges[quadratic.edge_key(p, q)] = s.arc.centre
    cells, cell_region, regions_notes = [], [], []
    for r, region in enumerate(m.regions):
        corners = corners_of(m, r, segs, index)
        four = _sides(m, r, segs, index, corners)

        def walk(side):
            out = []
            for k, forward in side.pieces:
                chain = chains[k] if forward else tuple(reversed(chains[k]))
                out.extend(chain if not out else chain[1:])
            return out

        bottom, right = walk(four[0]), walk(four[1])
        top = list(reversed(walk(four[2])))
        left = list(reversed(walk(four[3])))
        n, mm = len(bottom) - 1, len(right) - 1
        c = [bottom[0], bottom[-1], top[-1], top[0]]
        xy = [points[q] for q in c]
        grid: dict[tuple[int, int], int] = {}
        for i in range(n + 1):
            grid[(i, 0)], grid[(i, mm)] = bottom[i], top[i]
        for j in range(mm + 1):
            grid[(0, j)], grid[(n, j)] = left[j], right[j]
        for j in range(1, mm):
            v = j / mm
            for i in range(1, n):
                u = i / n
                p = []
                for d in (0, 1):
                    p.append((1 - u) * points[left[j]][d] + u * points[right[j]][d]
                             + (1 - v) * points[bottom[i]][d] + v * points[top[i]][d]
                             - ((1 - u) * (1 - v) * xy[0][d] + u * (1 - v) * xy[1][d]
                                + u * v * xy[2][d] + (1 - u) * v * xy[3][d]))
                grid[(i, j)] = len(points)
                points.append((p[0], p[1]))
        for j in range(mm):
            for i in range(n):
                cells.append((grid[(i, j)], grid[(i + 1, j)], grid[(i + 1, j + 1)],
                              grid[(i, j + 1)]))
                cell_region.append(r)
        regions_notes.append({"region": r, "corners": tuple(c), "cells": (n, mm)})
    npe = m.settings.nodes_per_element
    if npe in (3, 6):
        elements, element_region = [], []
        for cell, r in zip(cells, cell_region):
            p0, p1, p2, p3 = (points[q] for q in cell)
            if _trig.length(p0, p2) <= _trig.length(p1, p3):
                pair = ((cell[0], cell[1], cell[2]), (cell[0], cell[2], cell[3]))
            else:
                pair = ((cell[0], cell[1], cell[3]), (cell[1], cell[2], cell[3]))
            elements.extend(pair)
            element_region.extend((r, r))
    else:
        elements, element_region = list(cells), list(cell_region)
    nodes = points
    if npe in (6, 8):
        quad = quadratic.promote(points, elements, arc_edges)
        nodes, elements = list(quad.nodes), list(quad.elements)
    report = checks.check(nodes, elements, m.analysis)
    name = [f"segment {s.a}-{s.b}" for s in segs]
    notes = {
        "kind": g.MAPPED,
        "nodes_per_element": npe,
        "size": m.settings.size,
        "divisions_asked": tuple((name[k], asked[k]) for k in range(len(segs))),
        "divisions": tuple((name[k], given[k]) for k in range(len(segs))),
        "regions": tuple(regions_notes),
        "source": "Zienkiewicz and Taylor (2000), §9.12, Eqs. (9.45)-(9.49)",
    }
    if m.settings.integration == g.FULL:
        notes["integration"] = g.FULL           # the reduced one is not said: it is the default
    boundaries = boundary_map(elements, [(name[k], chains[k]) for k in range(len(segs))])
    joint_elements, copies, liners = (), {}, {}
    if m.joints:
        # with triangles only (geometry: joints with quadrilaterals refused,
        # D12), along the sides of the regions
        nodes, elements, joint_elements, copies, liners = _split_joints(
            m, segs, nodes, elements, chains, notes)
    return Mesh(m.analysis, tuple(nodes), tuple(tuple(e) for e in elements),
                tuple(element_region),
                tuple(m.regions[r].material for r in element_region),
                boundaries, notes, report.warnings, tuple(joint_elements), dict(copies),
                dict(liners))
