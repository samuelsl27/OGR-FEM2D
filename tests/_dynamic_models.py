# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Small dynamic models of the engine for the tests of spec 028. Not a test
file: the runner only collects test_*.py.

``block(...)`` is a rectangle of elastic ground (or of any law) on a
structured mesh, with the restraints of its sides by name and one dynamic
stage; ``column`` is the one of case 070.
"""
from __future__ import annotations

from ogr_fem2d.engine import dynamic as dn
from ogr_fem2d.engine import mesh_structured as ms
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.reference.dynamics import HARMONIC, Scheme, TimeFunction
from ogr_fem2d.engine.reference.elastic import Elastic

STEP = TimeFunction()                                  # 1 for ever


def table(*points) -> TimeFunction:
    return TimeFunction(points=tuple((float(t), float(v)) for t, v in points))


def sine(frequency, amplitude=1.0, **more) -> TimeFunction:
    return TimeFunction(HARMONIC, amplitude=amplitude, frequency=frequency, **more)


def lines(start, end, n):
    return ms.graded(start, end, n)


def mesh(width, height, nx, ny, kind=6, diagonal="up"):
    return ms.rectangle(lines(0.0, width, nx), lines(0.0, height, ny), kind, diagonal)


def restraints(grid, held: dict) -> tuple[em.Restraint, ...]:
    """``held``: side -> "x", "y" or "xy"; a corner takes those of its two."""
    out: dict[int, set] = {}
    for side, what in held.items():
        for n in grid.boundary[side]:
            out.setdefault(n, set()).update(what)
    return tuple(em.Restraint(n, "x" in w, "y" in w) for n, w in sorted(out.items()))


def stage(grid, held, dynamic, steps, **more) -> em.Stage:
    return em.Stage(active=(True,) * len(grid.elements), restraints=restraints(grid, held),
                    steps=steps, dynamic=dynamic, **more)


def model(grid, stages, young=10000.0, poisson=0.0, unit_weight=9.81, analysis=em.PLANE_STRAIN,
          law=None, weightless=False, **more) -> em.EngineModel:
    """``weightless``: the ground has its mass and its weight does not act."""
    materials = (em.Material(law or Elastic(young, poisson), 0.0 if weightless else unit_weight,
                             inertia=unit_weight if weightless else None),)
    return em.EngineModel(analysis, tuple(grid.nodes), tuple(grid.elements), materials,
                          (0,) * len(grid.elements), tuple(stages), **more)


def record(grid, x, y) -> dn.Record:
    """The point (x, y) in the first element that has it."""
    from ogr_fem2d.engine.reference import dynamics as dy
    from ogr_fem2d.engine.reference import loads
    for e, element in enumerate(grid.elements):
        try:
            loads.local_coordinates(dy.SHAPES[len(element)], [grid.nodes[n] for n in element],
                                    x, y)
        except ValueError:
            continue
        return dn.Record(e, x, y)
    raise ValueError(f"({x}, {y}) is in no element")


def absorbing(grid, side, medium=None) -> tuple[dn.AbsorbingSide, ...]:
    return tuple(dn.AbsorbingSide(e, k, medium) for e, k in grid.boundary_sides[side])


def moved(grid, side, component, drives, function, factor=1.0) -> tuple[dn.NodeMotion, ...]:
    return tuple(dn.NodeMotion(n, component, drives, function, factor)
                 for n in grid.boundary[side])


def incoming(grid, side, motion, function, drives="velocity", outcrop=True):
    return tuple(dn.WaveInput(e, k, motion, drives, function, outcrop)
                 for e, k in grid.boundary_sides[side])


__all__ = ["STEP", "Scheme", "absorbing", "dn", "em", "incoming", "lines", "mesh", "model",
           "moved", "record", "restraints", "sine", "stage", "table"]
