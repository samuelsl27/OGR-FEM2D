# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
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

Author: Samuel Sáez López (UPCT)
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


def engine_liners(ctx) -> EngineLiners:
    m = ctx.model
    n_stages = len(m.stages)
    if not m.liners:
        return EngineLiners((), (), (None,) * n_stages, ((),) * n_stages, ())
    section_index: dict[str, int] = {}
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

    beams, beam_liner, ends = [], [], []
    for k, ln in enumerate(m.liners):
        prop = m.liner_property(ln.property)
        if prop.id not in section_index:
            section_index[prop.id] = len(sections)
            sections.append(section_of(prop))
        nodes = span_nodes(ctx, ln.span)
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
            beams.append(em.Beam(piece, rots, section_index[prop.id]))
            beam_liner.append(k)
        held = (([first_rot] if ln.fixed_start else []) + ([last_rot] if ln.fixed_end else []))
        ends.append(held)
    active, held = [], []
    for s in range(n_stages):
        active.append(tuple(m.liners[beam_liner[j]].installed[s] for j in range(len(beams))))
        held.append(tuple(sorted({r for k, ln in enumerate(m.liners) if ln.installed[s]
                                  for r in ends[k]})))
    return EngineLiners(tuple(sections), tuple(beams), tuple(active), tuple(held),
                        tuple(beam_liner))


def liner_name(m: md.Model, k: int) -> str:
    ln = m.liners[k]
    return f"liner {k}" + (f" ({ln.name})" if ln.name else "")
