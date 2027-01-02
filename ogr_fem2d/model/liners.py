# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The liners of the model as beams of the engine (spec 013, D1, D3, D7, D9,
D14; docs/motor/vigas.md).

* **The nodes of a liner**: the mesh nodes of the segments of its span, in
  the order of the span (from its start to its end: the direction of D2),
  corners and, with six-node triangles, the mid-side nodes between them.
  A span round a whole closed boundary is a ring: its last node is its
  first.
* **Its beams**: Euler-Bernoulli, one between every two consecutive nodes
  (two per side of a six-node triangle); Timoshenko, one per side of the
  mesh, of three nodes with six-node triangles and of two with three-node
  ones (D1).
* **The rotations**: one per node with beams, shared by every beam that
  reaches it, of any liner (a rigid joint, D3); at a hinge (a vertex of a
  liner's span), every beam that reaches the node has its own (D7).
* **The stages**: a liner's beams are installed in the stages it is (D9);
  a held end holds the rotation of its node while the liner is installed.
* **The sections**: one per property of a liner, its components in the
  engine's units (kPa, m, kN/m3), as the model keeps them; a component
  without E or nu is refused, naming the property (spec 004, D16).
* **Spec 016** (D4, D5, D7): the OWNERS of the beams are the liners, then
  the structural interfaces, then the piles (``owner_name``); the liner of
  an interface or a pile is on the nodes the mesh gave its line
  (``StoredMesh.liners``); a pile's section is per pile, divided by its
  spacing (its area and inertia); a geosynthetic has no beams (its links,
  model/interfaces.py).

Author: Samuel Sáez López
"""
from __future__ import annotations

from dataclasses import dataclass

from ..engine import model as em
from ..engine.reference import beam as bm
from . import model as md


@dataclass(frozen=True)
class EngineLiners:
    """What the liners give the engine: its sections and beams, and per
    stage which beams are installed and which rotations are held; and the
    liner of every beam (to name the engine's problems)."""
    sections: tuple
    beams: tuple
    beams_active: tuple
    rotation_restraints: tuple
    beam_liner: tuple


def span_nodes(ctx, span: md.Span) -> list[int]:
    """The mesh nodes of a span, in its order, corners and mid-side nodes."""
    b = ctx.model.boundary(span.boundary)
    out: list[int] = []
    for k in md.span_indices(b, span):
        bd = ctx.mesh_boundary[ctx.segment_of[(b.id, k)]]
        corners, mids = list(bd.nodes), list(bd.mids)
        if corners[0] != ctx.node_of(b.segment(k)[0]):
            corners.reverse()
            mids.reverse()
        chain = [corners[0]]
        for i in range(len(corners) - 1):
            if mids:
                chain.append(mids[i])
            chain.append(corners[i + 1])
        out += chain if not out else chain[1:]
    return out


def section_of(p: md.LinerProperty) -> bm.Section:
    missing = [k for k, c in enumerate(p.components) if c.E is None or c.nu is None]
    if missing:
        raise md.ModelError([em.Problem(
            "liner_property", f"liner property {p.id!r}" + (f" ({p.name})" if p.name else ""),
            f"component {missing[0]} has no E or nu yet: give them before calculating "
            "(spec 004, D16)")])
    return bm.Section(tuple(bm.Component(c.E, c.nu, c.thickness, c.area, c.inertia, c.tension,
                                         c.compression, c.unit_weight) for c in p.components),
                      p.formulation, p.layers)


def scaled_section(p: md.LinerProperty, factor: float) -> bm.Section:
    """The section of ``p`` with its area and its inertia multiplied by
    ``factor`` (a pile's, 1 / S; spec 016, D7): elastic components only (the
    model's rule)."""
    s = section_of(p)
    comps = []
    for c in s.components:
        area = c.area if c.area is not None else c.thickness
        inertia = c.inertia if c.inertia is not None else c.thickness ** 3 / 12.0
        comps.append(bm.Component(c.young, c.poisson, None, area * factor, inertia * factor,
                                  None, None, c.unit_weight))
    return bm.Section(tuple(comps), s.formulation, s.layers)


def runs(ctx) -> list[tuple]:
    """(owner, property, nodes, installed, held start, held end, section
    factor) of every run of beams: the liners (their spans), then the
    interfaces and the piles (their lines); geosynthetics have no beams."""
    from .joints import line_of
    m = ctx.model
    out = []
    for k, ln in enumerate(m.liners):
        prop = m.liner_property(ln.property)
        if prop.formulation == md.GEOSYNTHETIC:
            continue
        out.append((k, prop, span_nodes(ctx, ln.span), ln.installed, ln.fixed_start,
                    ln.fixed_end, None))
    base = len(m.liners)
    for k, x in enumerate(m.interfaces):
        prop = m.liner_property(x.liner)
        if prop.formulation == md.GEOSYNTHETIC:
            continue
        out.append((base + k, prop, list(ctx.mesh.liners[line_of(m, "interface", k)]),
                    x.installed, False, False, None))
    base += len(m.interfaces)
    for k, x in enumerate(m.piles):
        out.append((base + k, m.liner_property(x.section),
                    list(ctx.mesh.liners[line_of(m, "pile", k)]), x.installed, False, False,
                    1.0 / x.spacing))
    return out


def owner_name(m: md.Model, k: int) -> str:
    """The owner of beams (or of links) ``k``: a liner, an interface, a
    pile (spec 016) or a component of a spring (spec 042, D14)."""
    if k < len(m.liners):
        return liner_name(m, k)
    k -= len(m.liners)
    if k < len(m.interfaces):
        x = m.interfaces[k]
        return f"interface {k}" + (f" ({x.name})" if x.name else "")
    k -= len(m.interfaces)
    if k >= len(m.piles):
        from .interfaces import springs
        i, comp, c = springs(m)[k - len(m.piles)]
        return f"spring k{'xy'[comp]} of condition {i}" + (f" ({c.name})" if c.name else "")
    x = m.piles[k]
    return f"pile {k}" + (f" ({x.name})" if x.name else "")


def engine_liners(ctx) -> EngineLiners:
    m = ctx.model
    n_stages = len(m.stages)
    todo = runs(ctx)
    if not todo:
        return EngineLiners((), (), (None,) * n_stages, ((),) * n_stages, ())
    section_index: dict = {}
    sections = []
    six = len(ctx.mesh.elements[0]) == 6
    hinge_nodes = {ctx.node_of(h) for ln in m.liners for h in ln.hinges}
    shared: dict[int, int] = {}
    count = [0]

    def rotation(node: int) -> int:
        if node in hinge_nodes:
            count[0] += 1
            return count[0] - 1
        if node not in shared:
            shared[node] = count[0]
            count[0] += 1
        return shared[node]

    beams, beam_liner, ends, installed = [], [], [], {}
    for k, prop, nodes, inst, fixed_start, fixed_end, factor in todo:
        key = (prop.id, factor)
        if key not in section_index:
            section_index[key] = len(sections)
            sections.append(section_of(prop) if factor is None else scaled_section(prop, factor))
        installed[k] = inst
        if prop.formulation == md.TIMOSHENKO and six:
            pieces = [tuple(nodes[i:i + 3]) for i in range(0, len(nodes) - 1, 2)]
        else:
            pieces = [tuple(nodes[i:i + 2]) for i in range(len(nodes) - 1)]
        first_rot = last_rot = None
        for j, piece in enumerate(pieces):
            rots = tuple(rotation(n) for n in piece)
            if j == 0:
                first_rot = rots[0]
            last_rot = rots[-1]
            beams.append(em.Beam(piece, rots, section_index[key]))
            beam_liner.append(k)
        held = (([first_rot] if fixed_start else []) + ([last_rot] if fixed_end else []))
        ends.append((k, held))
    active, held = [], []
    for s in range(n_stages):
        active.append(tuple(installed[beam_liner[j]][s] for j in range(len(beams))))
        held.append(tuple(sorted({r for k, rs in ends if installed[k][s] for r in rs})))
    return EngineLiners(tuple(sections), tuple(beams), tuple(active), tuple(held),
                        tuple(beam_liner))


def liner_name(m: md.Model, k: int) -> str:
    ln = m.liners[k]
    return f"liner {k}" + (f" ({ln.name})" if ln.name else "")
