# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Blocks with a joint for the engine (spec 015), not a test file: the runner
only collects test_*.py.

``blocks``: a structured mesh of the rectangle [0, width] x [0, height] with
a grid line at ``joint_at`` (``tests``' own, not the mesher of spec 003),
sheared by y -> y + x tan(slope) so that the joint, the lower and the upper
sides run at ``slope`` (a parallelogram); its nodes split along the joint
(``mesh.joints.split``, open at both ends: they reach the free sides). The
lower block is on the minus face, the upper on the plus one (the joint runs
from x = 0 to x = width: the plus face is on its left, above).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.mesh_structured import rectangle
from ogr_fem2d.mesh.joints import JointChain, split


@dataclass(frozen=True)
class Blocks:
    nodes: tuple
    elements: tuple
    joints: tuple                   # mesh.joints.JointElement
    copies: dict
    upper: tuple[int, ...]          # elements above the joint
    lower: tuple[int, ...]
    base: tuple[int, ...]           # nodes on the bottom side
    top_sides: tuple[tuple[int, int], ...]
    upper_nodes: tuple[int, ...]
    lower_nodes: tuple[int, ...]
    raw: object                     # the mesh before the split


def blocks(npe: int = 6, nx: int = 2, ny_below: int = 2, ny_above: int = 2, width: float = 1.0,
           height: float = 2.0, joint_at: float = 1.0, slope: float = 0.0,
           open_ends: bool = True) -> Blocks:
    xs = [width * i / nx for i in range(nx + 1)]
    ys = ([joint_at * j / ny_below for j in range(ny_below)]
          + [joint_at + (height - joint_at) * j / ny_above for j in range(ny_above + 1)])
    raw = rectangle(xs, ys, npe, "alternate")
    t = math.tan(slope)
    sheared = [(x, y + x * t) for x, y in raw.nodes]
    chain = sorted((n for n, (x, y) in enumerate(raw.nodes)
                    if abs(y - joint_at) < 1e-12 and any(abs(x - v) < 1e-12 for v in xs)),
                   key=lambda n: raw.nodes[n][0])
    sp = split(sheared, raw.elements, [JointChain(tuple(chain), open_ends, open_ends)])
    upper = tuple(e for e, el in enumerate(raw.elements)
                  if sum(raw.nodes[n][1] for n in el[:3]) / 3.0 > joint_at)
    lower = tuple(e for e in range(len(raw.elements)) if e not in upper)
    base = tuple(n for n, (x, y) in enumerate(raw.nodes) if y == 0.0)
    top = []
    for e, el in enumerate(sp.elements):
        for k in range(3):
            a, b = raw.elements[e][k], raw.elements[e][(k + 1) % 3]
            if raw.nodes[a][1] == ys[-1] and raw.nodes[b][1] == ys[-1]:
                top.append((e, k))
    up = tuple(sorted({n for e in upper for n in sp.elements[e]}))
    low = tuple(sorted({n for e in lower for n in sp.elements[e]}))
    return Blocks(sp.nodes, sp.elements, sp.joints, sp.copies, upper, lower, base, tuple(top),
                  up, low, raw)


def engine_joints(b: Blocks, law: int = 0, slip_from: int = 0) -> tuple[em.Joint, ...]:
    return tuple(em.Joint(j.minus, j.plus, j.elements, law, slip_from) for j in b.joints)


def model(b: Blocks, materials, stages, laws, slip_from: int = 0, **extra) -> em.EngineModel:
    return em.EngineModel("plane_strain", b.nodes, b.elements, tuple(materials),
                          (0,) * len(b.elements), tuple(stages), joint_laws=tuple(laws),
                          joints=engine_joints(b, 0, slip_from), **extra)


def pressure(b: Blocks, p: float) -> tuple[em.EdgeLoad, ...]:
    """A uniform pressure p (compression) on the top sides."""
    return tuple(em.EdgeLoad(e, k, (-p, 0.0), (-p, 0.0), True) for e, k in b.top_sides)
