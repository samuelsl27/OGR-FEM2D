# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
What each side of the external boundary is: a lateral, the base or the
surface of the ground (spec 042, D2).

* A LATERAL is a straight vertical side at the least or the greatest x of the
  external boundary; the BASE, its straight horizontal sides at the least y;
  the SURFACE, all the rest (arcs too). Within the geometric tolerance of the
  mesher (``ARC_TOL`` of the size of the boundary).
* The default ``sides_base`` of a model (``Model.default_restraint``) fixes
  the laterals in x, the base in x and y, and leaves the surface free: the
  boundary of Griffiths and Lane (1999), p. 391, "vertical rollers on the left
  boundary and full fixity at the base".
* With a constant field (``uniform_field``) the box has no surface of the
  ground: it is cut out of a rock at depth, the field presses on its four
  sides, and a free one would let it go (the hoop stress of Kirsch in the
  first tutorial came out at -1.6 MPa instead of 25). ``sides_base`` then
  fixes the whole boundary in x and y, as the model had before it.

It is geometry, the same in every stage. Opening a ``.ogr`` of OGR Slip2D
takes the same sides, and the note of a strength reduction whose surface is
fixed (``fixed_surface``, D3) too.

Author: Samuel Sáez López
"""
from __future__ import annotations

from ..mesh import geometry as g
from . import model as md

LATERAL, BASE, SURFACE = "lateral", "base", "surface"

#: the restraint ``sides_base`` gives each
RESTRAINT = {LATERAL: md.X, BASE: md.XY, SURFACE: md.FREE}


def sides(vertices, arcs=()) -> list[str]:
    """What each side of the closed polygon ``vertices`` is; the sides of
    ``arcs`` (their indices) are of the surface."""
    n = len(vertices)
    if n < 3:
        return [SURFACE] * n
    xs, ys = [p[0] for p in vertices], [p[1] for p in vertices]
    xmin, xmax, ymin = min(xs), max(xs), min(ys)
    tol = g.ARC_TOL * max(xmax - xmin, max(ys) - ymin)
    out = []
    for k in range(n):
        a, b = vertices[k], vertices[(k + 1) % n]
        if k in arcs:
            out.append(SURFACE)
        elif all(abs(p[0] - xmin) <= tol for p in (a, b)) or \
                all(abs(p[0] - xmax) <= tol for p in (a, b)):
            out.append(LATERAL)
        elif all(abs(p[1] - ymin) <= tol for p in (a, b)):
            out.append(BASE)
        else:
            out.append(SURFACE)
    return out


def external_sides(b: md.Boundary) -> list[str]:
    """What each segment of the external boundary ``b`` is."""
    arcs = {a.index for a in b.segments if a.arc is not None}
    return sides(b.vertices, arcs)


def uniform_field(m: md.Model) -> bool:
    """Whether the model starts from a constant field that presses on its
    boundary: a material starts from it, and it is not nought."""
    f = m.field
    return (isinstance(f, md.ConstantField) and bool(f.sigma_1 or f.sigma_3)
            and any(x.initial_loading in (md.FIELD_STRESS, md.FIELD_AND_BODY)
                    for x in m.materials))


def default_word(m: md.Model) -> str:
    """The word (``report_messages``) of what the default does here."""
    if m.default_restraint == md.SIDES_BASE and uniform_field(m):
        return "sides_base_uniform"
    return m.default_restraint


def default_kinds(m: md.Model, b: md.Boundary) -> list[str]:
    """The restraint the default of the model gives each segment of the
    external boundary ``b`` (x, y, xy, free or infinite)."""
    if m.default_restraint != md.SIDES_BASE:
        return [m.default_restraint] * b.n_segments
    if uniform_field(m):
        return [md.XY] * b.n_segments
    return [RESTRAINT[s] for s in external_sides(b)]


def reaches_free_boundary(m: md.Model, point) -> bool:
    """Whether ``point`` lies on the external boundary: there an end of a
    joint opens (spec 042, D5). The line of an excavation does not count: the
    mesh has elements on both its sides, and nothing would open it."""
    from . import edit
    b = next((x for x in m.boundaries if x.kind == md.EXTERNAL), None)
    if b is None:
        return False
    p = (float(point[0]), float(point[1]))
    return p in b.vertices or any(edit._on_segment(m, b, k, p) for k in range(b.n_segments))


def fixed_surface(ctx, restraints) -> list[tuple[tuple, tuple, str]]:
    """The stretches of the surface of the ground the ``restraints`` of a
    stage (the engine's) hold: (start, end, components), one per segment of
    the external boundary of the surface with a node, not of a lateral or the
    base, that is held (spec 042, D3). A strength reduction with them has a
    factor of a ground that cannot move there."""
    from . import conditions
    m = ctx.model
    b = next(x for x in m.boundaries if x.kind == md.EXTERNAL)
    kinds = external_sides(b)
    nodes = [set(conditions.segment_nodes(ctx, ctx.segment_of[(b.id, k)]))
             for k in range(b.n_segments)]
    others = set().union(*(nodes[k] for k, s in enumerate(kinds) if s != SURFACE))
    held = {r.node: (r.x, r.y) for r in restraints}
    out = []
    for k, side in enumerate(kinds):
        if side != SURFACE:
            continue
        got = [held[n] for n in nodes[k] - others if n in held]
        fixed = "".join(c for i, c in enumerate("xy") if any(g[i] for g in got))
        if fixed:
            p, q = b.segment(k)
            out.append((tuple(p), tuple(q), fixed))
    return out


def held_by_default(m: md.Model, c: md.Condition) -> str:
    """The component ("x" or "y") that the imposed displacement ``c`` leaves
    free to choose and the default of the external boundary holds on its
    stretch or at its vertex; "" when it does not (spec 042, D4). Only the
    default is looked at: a restraint the user put is drawn and known."""
    if c.kind != md.DISPLACEMENT or (c.ux is None) == (c.uy is None):
        return ""
    comp = 0 if c.ux is None else 1
    b = next((x for x in m.boundaries if x.kind == md.EXTERNAL), None)
    if b is None:
        return ""
    if c.span is not None:
        mine = set(md.span_indices(b, c.span) or []) if c.span.boundary == b.id else set()
    else:
        mine = {k for k in range(b.n_segments) if tuple(c.vertex) in
                (tuple(b.segment(k)[0]), tuple(b.segment(k)[1]))}
    said = set()
    for o in m.conditions:
        if o.kind != md.DISPLACEMENT and o.span is not None and o.span.boundary == b.id:
            said.update(md.span_indices(b, o.span) or [])
    kinds = default_kinds(m, b)
    fixes = {md.X: (True, False), md.Y: (False, True), md.XY: (True, True)}
    return "xy"[comp] if any(fixes.get(kinds[k], (False, False))[comp]
                             for k in mine - said) else ""
