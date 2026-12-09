# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Small models of the transient flow (spec 018) the tests share (not a test
file: the runner only collects test_*.py).

* ``aquifer``: a confined aquifer 0 <= x <= L, -D <= y <= 0 (saturated with
  heads >= 0), one material of the flow with its retention and mv, a head
  on its left side and another on its right in each stage (``left`` and
  ``right``, one value per stage), the stages at ``times``;
* ``RETENTION``: a retention of van Genuchten (1980) for the tests.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from dataclasses import replace

import _flow
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import model as md

RETENTION = dict(wc_sat=0.4, wc_res=0.05, wc_alpha=1.0, wc_n=2.0)
KS = 1.0e-5
MV = 1.0e-3


def hydraulic(**changes) -> md.Hydraulic:
    return md.Hydraulic(**dict(dict(ks=KS, mv=MV, **RETENTION), **changes))


def aquifer(times=(0.0, 100.0, 1000.0), left=None, right=None, length: float = 10.0,
            depth: float = 1.0, top: float = 0.0, nodes: int = 80, npe: int = 3,
            hyd: md.Hydraulic | None = None, flow: md.FlowSettings | None = None) -> md.Model:
    n = len(times)
    left = left or (2.0,) + (5.0,) * (n - 1)
    right = right or (2.0,) * n
    L, y0, y1 = length, top - depth, top
    ext = md.Boundary("ext", md.EXTERNAL, ((0.0, y0), (0.5 * L, y0), (L, y0), (L, y1),
                                           (0.5 * L, y1), (0.0, y1)), True, name="Exterior")
    mat = md.Material("soil", "Suelo", 1.0e4, 0.3, 20.0, md.BODY_FORCE,
                      pore_pressure=md.PORE_FEM, hydraulic=hyd or hydraulic())
    conds = (replace(_flow.cond(md.TOTAL_HEAD, md.Span("ext", (0.0, y1), (0.0, y0)), stages=n,
                                value=0.0, name="Izquierda"), values=tuple(left)),
             replace(_flow.cond(md.TOTAL_HEAD, md.Span("ext", (L, y0), (L, y1)), stages=n,
                                value=0.0, name="Derecha"), values=tuple(right)))
    return md.Model(
        boundaries=(ext,), materials=(mat,),
        stages=tuple(md.Stage(str(k + 1), f"Fase {k + 1}", t) for k, t in enumerate(times)),
        assignments=(md.Assignment((0.5 * L, 0.5 * (y0 + y1)), "soil", (False,) * n),),
        default_restraint=md.XY, flow_conditions=conds,
        flow=flow or md.FlowSettings(transient=True, relaxation=1.0, time_steps=20),
        mesh_settings=g.MeshSettings(boundary_nodes=nodes, nodes_per_element=npe))
