# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The lined tunnel of spec 013 (tests/_lined.py) with a STRUCTURAL INTERFACE
between the liner and the ground (spec 016, D4, D9), for the tests (not a
test file: the runner only collects test_*.py).

The wall's nodes are split: the ground keeps them, the fan of the hole and
the liner take copies; a joint element per side of the wall, its minus face
on the ground (the ring's triangle), its plus face the liner's (the fan's
triangle, out in the stage the liner enters: the contact starts unloaded,
model.Joint). Two stages: the hole full and no liner; the hole out and the
liner in. The fan's nodes on the axes take the rollers of the axes (they
carry the hole in the first stage).

Units of the case: MPa and m.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from dataclasses import replace

import _lined
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.reference.joint import JointLaw


def _axis_rollers(eng, a):
    out = []
    for q, (x, y) in enumerate(eng.nodes):
        if abs(x) < 1e-12 and abs(y) < 1e-12:
            out.append(em.Restraint(q, True, True))
        elif abs(y) < 1e-12 and x < a - 1e-9:
            out.append(em.Restraint(q, False, True))
        elif abs(x) < 1e-12 and y < a - 1e-9:
            out.append(em.Restraint(q, True, False))
    return out


def bonded(n_theta=8, b=250.0, field=(30.0, 15.0, 15.0), a=2.5):
    """The liner sharing the wall's nodes, in the two stages."""
    mesh, eng = _lined.tunnel(a=a, b=b, n_radial=2 * n_theta, n_theta=n_theta,
                              growth=1.3 ** (8 / n_theta), field=field,
                              stages=(dict(liner=False, removed=True), dict(liner=True)))
    extra = _axis_rollers(eng, a)
    gone = {r.node for r in extra}
    stages = tuple(replace(st, restraints=tuple(sorted(
        [r for r in st.restraints if r.node not in gone] + extra, key=lambda r: r.node)))
        for st in eng.stages)
    return mesh, replace(eng, stages=stages)


def interface(kn, ks, n_theta=8, b=250.0, field=(30.0, 15.0, 15.0), a=2.5, law=None):
    """(mesh, EngineModel) with the liner on copies of the wall's nodes and a
    joint element per side of the wall."""
    mesh, eng = bonded(n_theta, b, field, a)
    nodes = list(eng.nodes)
    n_ring = len(mesh.elements)
    hole = list(mesh.hole)
    copy = {}
    for q in hole:
        copy[q] = len(nodes)
        nodes.append(nodes[q])
    elements = [tuple(copy.get(q, q) if e >= n_ring else q for q in el)
                for e, el in enumerate(eng.elements)]
    beams = tuple(replace(bm, nodes=tuple(copy[q] for q in bm.nodes)) for bm in eng.beams)
    joints = []
    for j in range(n_theta):
        p, q, mid = hole[2 * j], hole[2 * j + 2], hole[2 * j + 1]
        ring = next(e for e in range(n_ring) if {p, q, mid} <= set(elements[e]))
        fan = next(e for e in range(n_ring, len(elements))
                   if {copy[p], copy[q], copy[mid]} <= set(elements[e]))
        joints.append(em.Joint((p, q, mid), (copy[p], copy[q], copy[mid]), (ring, fan), 0,
                               liner="plus"))
    stages = []
    for st in eng.stages:
        rs = list(st.restraints) + [em.Restraint(copy[r.node], r.x, r.y)
                                    for r in st.restraints if r.node in copy]
        stages.append(replace(st, restraints=tuple(sorted(rs, key=lambda r: r.node)),
                              joints_active=(st.beams_active[0],) * n_theta))
    out = replace(eng, nodes=tuple(nodes), elements=tuple(elements), beams=beams,
                  stages=tuple(stages), joint_laws=(law or JointLaw(kn, ks),),
                  joints=tuple(joints))
    return mesh, out
