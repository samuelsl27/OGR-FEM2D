# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
A coarse slope for the identities of the strength reduction (spec 009, T6),
built for the engine (not a test file: the runner only collects test_*.py).

The geometry is that of Griffiths and Lane (1999), Fig. 2: a slope of height
H = 10 m at 2:1, here with a layer of 5 m below the toe (D = 1.5), a crest of
12 m and a toe of 20 m. It is not a case: it validates nothing by its value,
only identities between runs of itself.

The mesh: mesh_structured.rectangle on (x, eta), 0 <= eta <= 1, mapped
column by column to (x, eta s(x)), s the height of the surface over the
base; the lines of x include the crest and the toe, so every side on the
surface is straight, and every mid-side node is put back at the midpoint
of its corners after the mapping (a diagonal of a cell is not mapped to a
straight side through its own midpoint). Alternate diagonals.

The boundary: the base held in x and y, the two sides in x. The self weight
loaded from zero in one stage (the stage of the SSR, as Griffiths and Lane),
with ``steps`` equal increments.
"""
from __future__ import annotations

import math

from ogr_fem2d.engine import model as m
from ogr_fem2d.engine.mesh_structured import rectangle
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb

H, DEPTH, CREST, RUN, TOE = 10.0, 5.0, 12.0, 20.0, 20.0
E, NU, GAMMA = 1.0e5, 0.3, 20.0
C, PHI = 10.0, math.radians(20.0)              # c / (gamma H) = 0.05
ASSOCIATED = MohrCoulomb(E, NU, C, PHI, PHI)
SETTINGS = dict(tolerance=1e-7, max_iterations=50, steps=10, max_cuts=4)


def surface(x: float, depth: float = DEPTH) -> float:
    """The height of the surface over the base at x."""
    if x <= CREST:
        return depth + H
    if x >= CREST + RUN:
        return depth
    return depth + H * (1.0 - (x - CREST) / RUN)


def _lines(a: float, b: float, n: int) -> list[float]:
    return [a + (b - a) * k / n for k in range(n + 1)]


def mesh(columns=(3, 6, 4), rows: int = 5, depth: float = DEPTH, scale: float = 1.0):
    """The mapped mesh: ``columns`` cells on the crest, the slope and the
    toe, ``rows`` in height; every length times ``scale``."""
    xs = (_lines(0.0, CREST, columns[0]) + _lines(CREST, CREST + RUN, columns[1])[1:]
          + _lines(CREST + RUN, CREST + RUN + TOE, columns[2])[1:])
    grid = rectangle(xs, _lines(0.0, 1.0, rows), 6, "alternate")
    nodes = [[x, eta * surface(x, depth)] for x, eta in grid.nodes]
    for element in grid.elements:
        for k in range(3):
            a, b = nodes[element[k]], nodes[element[(k + 1) % 3]]
            nodes[element[3 + k]] = [0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])]
    grid.nodes[:] = [(scale * x, scale * y) for x, y in nodes]
    return grid


def model(grid, materials=(m.Material(ASSOCIATED, GAMMA),), element_material=None,
          settings=None) -> m.EngineModel:
    """One stage: the self weight from zero."""
    held: dict[int, list[bool]] = {}
    for side, flags in (("left", (True, False)), ("right", (True, False)),
                        ("bottom", (True, True))):
        for n in grid.boundary[side]:
            old = held.setdefault(n, [False, False])
            old[0], old[1] = old[0] or flags[0], old[1] or flags[1]
    restraints = tuple(m.Restraint(n, x, y) for n, (x, y) in sorted(held.items()))
    stage = m.Stage(active=(True,) * len(grid.elements), restraints=restraints,
                    **dict(SETTINGS if settings is None else settings))
    return m.EngineModel(m.PLANE_STRAIN, tuple(grid.nodes), tuple(grid.elements),
                         tuple(materials),
                         element_material or (0,) * len(grid.elements), (stage,))


def centroid(grid, e: int) -> tuple[float, float]:
    xs = [grid.nodes[n] for n in grid.elements[e][:3]]
    return sum(p[0] for p in xs) / 3.0, sum(p[1] for p in xs) / 3.0
