# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The infinite boundary of the model on its mesh (spec 016, D1, D2;
docs/motor/infinitos.md).

* **Which segments**: those of the external boundary an ``infinite``
  condition covers, and, when the model's default is ``infinite``, those of
  the external boundary no span condition covers in any stage (D2: an
  infinite boundary is so in every stage).
* **The sides**: every side of the mesh on them, with its nodes as its
  triangle has them (copies included) in the order that leaves the triangle
  on their left (the side k of an anticlockwise triangle, from its corner k
  to k + 1, then its middle node).
* **The pole**: the model's, or the centroid of the area of the external
  boundary's polygon (D2), which goes with the result (rule 12).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from ..engine import model as em
from . import model as md


def infinite_segments(ctx) -> list[int]:
    m = ctx.model
    external = next(b.id for b in m.boundaries if b.kind == md.EXTERNAL)
    told: set[int] = set()
    infinite: set[int] = set()
    for c in m.conditions:
        if c.kind == md.DISPLACEMENT or c.span is None:
            continue
        segs = ctx.segments_of_span(c.span)
        told.update(segs)
        if c.kind == md.INFINITE:
            infinite.update(segs)
    if m.default_restraint == md.INFINITE:
        for s, seg in enumerate(ctx.geometry.segments):
            if s not in told and any(b == external for b, _k in seg.origin):
                infinite.add(s)
    return sorted(infinite)


def pole_of(m: md.Model) -> tuple[float, float]:
    """The model's pole, or the centroid of the external boundary's polygon
    (the shoelace formula on its vertices)."""
    if m.infinite_pole is not None:
        return (float(m.infinite_pole[0]), float(m.infinite_pole[1]))
    b = next(b for b in m.boundaries if b.kind == md.EXTERNAL)
    v = b.vertices
    a = cx = cy = 0.0
    for (x0, y0), (x1, y1) in zip(v, v[1:] + v[:1]):
        c = x0 * y1 - x1 * y0
        a += c
        cx += (x0 + x1) * c
        cy += (y0 + y1) * c
    return (cx / (3.0 * a), cy / (3.0 * a))


def engine_infinites(ctx) -> tuple[tuple[em.Infinite, ...], tuple[float, float] | None]:
    segs = infinite_segments(ctx)
    if not segs:
        return (), None
    elements = ctx.mesh.elements
    out = []
    for s in segs:
        bd = ctx.mesh_boundary[s]
        for piece in bd.sides:
            e, k = piece[0]
            el = elements[e]
            nodes = (el[k], el[(k + 1) % 3]) + ((el[3 + k],) if len(el) == 6 else ())
            out.append(em.Infinite(nodes, e))
    return tuple(out), pole_of(ctx.model)
