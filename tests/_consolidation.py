# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Models of spec 019 at the level of the model (not a test file: the runner
only collects test_*.py): a column loaded on its top, rollers on its sides
and fixed at its base, of a material coupled to its pore water, drained at
its top by a condition of zero pressure of the flow.

* ``column``: the first stage an instant (the load, the material undrained),
  then a consolidation to each of ``times``.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import model as md
from ogr_fem2d.model import translate

E, NU, K, Q = 200.0, 0.3, 0.01, 1.0


def column(width: float = 1.0, height: float = 10.0, times=(10.0, 100.0), size: float = 1.0,
           npe: int = 6, drainage: str = md.UNDRAINED, k: float | None = K, porosity=None,
           fluid_bulk=None, theta: float = 1.0, steps: int = 4, drained: bool = True,
           mesh: bool = True) -> md.Model:
    W, H = width, height
    ext = md.Boundary("ext", md.EXTERNAL, ((0.0, 0.0), (W, 0.0), (W, H), (0.0, H)), True)
    n = 1 + len(times)
    stages = (md.Stage("1", "Carga"),) + tuple(
        md.Stage(str(i + 2), f"{t:g} s", t, consolidation=True) for i, t in enumerate(times))
    soil = md.Material("soil", "Arcilla", E, NU, 0.0, md.NO_LOADING,
                       hydraulic=None if k is None else md.Hydraulic(ks=k),
                       drainage=drainage, porosity=porosity, fluid_bulk=fluid_bulk)
    every = (True,) * n
    conditions = (md.Condition(md.X, md.Span("ext", (0.0, H), (0.0, 0.0)), active=every),
                  md.Condition(md.X, md.Span("ext", (W, 0.0), (W, H)), active=every),
                  md.Condition(md.FREE, md.Span("ext", (W, H), (0.0, H)), active=every))
    load = md.DistributedLoad(md.Span("ext", (W, H), (0.0, H)), Q, Q, factors=(1.0,) * n)
    flow = ((md.FlowCondition(md.ZERO_PRESSURE, md.Span("ext", (W, H), (0.0, H)), None, every),)
            if drained else ())
    m = md.Model(boundaries=(ext,), materials=(soil,), stages=stages,
                 assignments=(md.Assignment((0.5 * W, 0.5 * H), "soil", (False,) * n),),
                 conditions=conditions, loads=(load,), flow_conditions=flow,
                 solver=md.SolverSettings(steps=steps, theta=theta),
                 mesh_settings=g.MeshSettings(kind="uniform", size=size, nodes_per_element=npe))
    return translate.mesh(m) if mesh else m
