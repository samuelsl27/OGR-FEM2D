# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The conditions of the model on the nodes of the mesh, stage by stage (spec
004, RF-9, D7, D16).

For every stage:

1. **Each segment of the geometry** takes the union of the restraints of the
   span conditions that act on it in that stage; a release (``free``)
   contributes nothing but says the segment has a condition. A segment of the
   external boundary that no acting condition covers takes the default
   (``Model.default_restraint``, written in the model, rule 12): the same on
   every side, or the one of its laterals, its base and its surface
   (``sides_base``, spec 042, D2; ``terrain``).
2. **Each node** takes the union of the segments it lies on: corners and
   mid-side nodes of their chains in the mesh. So freeing a segment does not
   free the corner it shares with a restrained one (P14:82 of the interface
   analysis).
3. **A vertex condition** replaces, at its node, what the segments gave it
   (the vertex comes first, D16); several acting at one vertex join.
4. **Imposed displacements**: total = factor x value (D10); a factor None
   does not act. Those of spans go first, then those of vertices, which
   replace them at their node. Two that ask different values of the same
   degree of freedom at the same level are an error that names both. An
   imposed component replaces the restraint of that component at that node.
   An imposed displacement at a node with no active element is an error
   (the engine would lose it).

5. **In a dynamic stage** (spec 028) the dynamic boundaries of a span take
   the place of the restraints of its segments (those of the vertices stay),
   and an imposed motion, of the restraint of its component at its nodes.

The engine's restraints come sorted by node, and its imposed displacements by
node and component.

Author: Samuel Sáez López
"""
from __future__ import annotations

from ..engine import model as em
from . import model as md
from . import terrain

_FLAGS = {md.X: (True, False), md.Y: (False, True), md.XY: (True, True), md.FREE: (False, False),
          md.INFINITE: (False, False)}         # spec 016: the infinite elements hold it


def _name(m: md.Model, k: int) -> str:
    c = m.conditions[k]
    return f"condition {k}" + (f" ({c.name})" if c.name else "")


def segment_nodes(ctx, seg: int) -> list[int]:
    """The corner and mid-side nodes of a segment of the geometry, and the
    copies of those a joint splits (spec 015: a condition holds them all)."""
    bd = ctx.mesh_boundary[seg]
    nodes = list(bd.nodes) + list(bd.mids)
    copies = ctx.mesh.copies
    out = nodes + [c for n in nodes for c in copies.get(n, ())] if copies else nodes
    xfem = getattr(ctx, "xfem", None)
    if xfem is not None:
        # the copies of an XFEM joint whose piece borders a side of the
        # segment (spec 031, D25)
        en = xfem.enrichment
        seen = set(out)
        for k, (a, b) in enumerate(zip(bd.nodes, bd.nodes[1:])):
            for n in (a, b) + ((bd.mids[k],) if bd.mids else ()):
                for c in en.bordering(n, (a, b)):
                    if c not in seen:
                        seen.add(c)
                        out.append(c)
    return out


def outer_sides(ctx) -> set[tuple[int, int]]:
    """The sides of the stored mesh with one element: its boundary, (a, b)
    with a < b."""
    count: dict = {}
    for element in ctx.model.mesh.elements:
        for i in range(3 if len(element) in (3, 6) else 4):
            a, b = element[i], element[(i + 1) % (3 if len(element) in (3, 6) else 4)]
            key = (min(a, b), max(a, b))
            count[key] = count.get(key, 0) + 1
    return {k for k, v in count.items() if v == 1}


def _active_nodes(ctx, active) -> set[int]:
    out = {n for e, on in zip(ctx.mesh.elements, active) if on for n in e}
    xfem = getattr(ctx, "xfem", None)
    if xfem is not None:
        # the nodes of the parts of the cut elements (spec 031)
        for c in xfem.engine.cut_elements:
            if active[c.element]:
                out.update(n for q in c.points for n in q.nodes)
    return out


def stage_conditions(ctx, k: int, active) -> tuple[tuple, tuple]:
    m = ctx.model
    stage = m.stages[k]
    external = next(b for b in m.boundaries if b.kind == md.EXTERNAL)
    # 1. the segments
    said: dict[int, list[bool]] = {}
    for c in m.conditions:
        if c.kind == md.DISPLACEMENT or c.span is None or not c.active[k]:
            continue
        fx, fy = _FLAGS[c.kind]
        for s in ctx.segments_of_span(c.span):
            flags = said.setdefault(s, [False, False])
            flags[0], flags[1] = flags[0] or fx, flags[1] or fy
    default = [_FLAGS[kind] for kind in terrain.default_kinds(m, external)]
    from . import dynamic as _dynamic
    replaced = _dynamic.replaced_segments(ctx, k)
    flags_of: dict[int, list[bool]] = {}
    for s, seg in enumerate(ctx.geometry.segments):
        if s in replaced:
            continue
        if s in said:
            fx, fy = said[s]
        else:
            of = next((k for b, k in seg.origin if b == external.id), None)
            if of is None:
                continue
            fx, fy = default[of]
        # 2. the nodes: the union of their segments
        for n in segment_nodes(ctx, s):
            flags = flags_of.setdefault(n, [False, False])
            flags[0], flags[1] = flags[0] or fx, flags[1] or fy
    # 3. the vertices
    at_vertex: dict[int, list[bool]] = {}
    for c in m.conditions:
        if c.kind in (md.DISPLACEMENT, md.SPRING) or c.vertex is None or not c.active[k]:
            continue                            # a spring holds nothing by itself (spec 042, D14)
        fx, fy = _FLAGS[c.kind]
        for n in ctx.nodes_of(c.vertex):
            flags = at_vertex.setdefault(n, [False, False])
            flags[0], flags[1] = flags[0] or fx, flags[1] or fy
    flags_of.update(at_vertex)
    # 4. the imposed displacements
    imposed: dict[tuple[int, int], tuple[float, int]] = {}
    problems = []
    for level in ("span", "vertex"):
        here: dict[tuple[int, int], tuple[float, int]] = {}
        for i, c in enumerate(m.conditions):
            if c.kind != md.DISPLACEMENT or c.factors[k] is None:
                continue
            if (level == "span") != (c.span is not None):
                continue
            nodes = ([n for s in ctx.segments_of_span(c.span) for n in segment_nodes(ctx, s)]
                     if c.span is not None else ctx.nodes_of(c.vertex))
            for comp, value in ((0, c.ux), (1, c.uy)):
                if value is None:
                    continue
                total = c.factors[k] * value
                for n in nodes:
                    old = here.get((n, comp))
                    if old is not None and old[0] != total:
                        problems.append(em.Problem(
                            "condition_conflict",
                            f"stage {stage.id!r}, {_name(m, old[1])} and {_name(m, i)}",
                            f"ask u{'xy'[comp]} = {old[0]} and {total} at node {n} "
                            f"{ctx.mesh.nodes[n]}"))
                    here[(n, comp)] = (total, i)
        imposed.update(here)
    alive = _active_nodes(ctx, active)
    for (n, comp), (value, i) in sorted(imposed.items()):
        if n not in alive:
            problems.append(em.Problem(
                "condition_inactive", f"stage {stage.id!r}, {_name(m, i)}",
                f"imposes a displacement at node {n} {ctx.mesh.nodes[n]}, which has no active "
                "element in this stage: the engine would lose it"))
        flags = flags_of.get(n)
        if flags is not None:
            flags[comp] = False
    for n, comp in _dynamic.moved_components(ctx, k):
        if n in flags_of:
            flags_of[n][comp] = False
        if (n, comp) in imposed:
            problems.append(em.Problem(
                "condition_conflict", f"stage {stage.id!r}, {_name(m, imposed[(n, comp)][1])}",
                f"imposes u{'xy'[comp]} at node {n} {ctx.mesh.nodes[n]}, which a dynamic load "
                "moves"))
    for i, c in enumerate(m.conditions):
        if c.kind != md.SPRING or not c.active[k]:
            continue
        n = ctx.node_of(c.vertex)
        where = f"stage {stage.id!r}, {_name(m, i)}"
        if n not in alive:
            problems.append(em.Problem(
                "condition_inactive", where,
                f"a spring at {ctx.mesh.nodes[n]}, which has no active element in this stage: take "
                "it out with its ground"))
        held = flags_of.get(n, (False, False))
        for comp, stiffness in enumerate((c.kx, c.ky)):
            if stiffness > 0.0 and (held[comp] or (n, comp) in imposed):
                problems.append(em.Problem(
                    "condition_conflict", where,
                    f"its k{'xy'[comp]} would do nothing: u{'xy'[comp]} of {ctx.mesh.nodes[n]} is "
                    "held or imposed in this stage. Free the vertex, or give it 0"))
    if problems:
        raise md.ModelError(problems)
    restraints = tuple(em.Restraint(n, fx, fy) for n, (fx, fy) in sorted(flags_of.items())
                       if fx or fy)
    displacements = tuple(em.ImposedDisplacement(n, comp, value)
                          for (n, comp), (value, _i) in sorted(imposed.items()))
    return restraints, displacements
