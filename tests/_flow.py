# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Small models of the flow (spec 017) the tests share (not a test file: the
runner only collects test_*.py).

* ``rectangle``: 0 <= x <= L, 0 <= y <= D, one material of the flow, a head
  on its left side and another on its right (a 1-D confined flow), its top
  and base impermeable (no condition); a vertex in the middle of the top
  and of the base, for the conditions of the tests;
* ``column``: a column 0 <= x <= W, 0 <= y <= Hc, its head given on the
  top and on the base (a vertical flow), rollers on its sides and its base
  fixed, the weight from nothing: the identity of the coupling;
* ``solve``: the flow of every stage of a meshed model (``model/flow.py``).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from dataclasses import replace

from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import flow, translate
from ogr_fem2d.model import model as md

B = md.Boundary
KS = 1.0e-5


def _cond(kind, span=None, vertex=None, value=None, stages=1, face=False, name=""):
    values = (value,) * stages if kind in md.FLOW_VALUED else ()
    return md.FlowCondition(kind, span, vertex, (True,) * stages, values, face, name)


def rectangle(length: float = 10.0, depth: float = 4.0, h_left: float = 8.0,
              h_right: float = 5.0, npe: int = 3, nodes: int = 40,
              hydraulic: md.Hydraulic | None = None, gamma: float = 20.0,
              loading: str = md.BODY_FORCE) -> md.Model:
    L, D = length, depth
    ext = B("ext", md.EXTERNAL, ((0.0, 0.0), (0.5 * L, 0.0), (L, 0.0), (L, D), (0.5 * L, D),
                                 (0.0, D)), True, name="Exterior")
    mat = md.Material("soil", "Suelo", 1.0e4, 0.3, gamma, loading, pore_pressure=md.PORE_FEM,
                      hydraulic=hydraulic or md.Hydraulic(ks=KS))
    return md.Model(
        boundaries=(ext,), materials=(mat,),
        assignments=(md.Assignment((0.5 * L, 0.5 * D), "soil", (False,)),),
        default_restraint=md.XY,
        flow_conditions=(_cond(md.TOTAL_HEAD, md.Span("ext", (0.0, D), (0.0, 0.0)), value=h_left,
                               name="Izquierda"),
                         _cond(md.TOTAL_HEAD, md.Span("ext", (L, 0.0), (L, D)), value=h_right,
                               name="Derecha")),
        mesh_settings=g.MeshSettings(boundary_nodes=nodes, nodes_per_element=npe))


def column(width: float = 1.0, height: float = 10.0, h_top: float = 10.0,
           h_base: float = 5.0, gamma: float = 20.0, npe: int = 6,
           nodes: int = 44) -> md.Model:
    W, H = width, height
    ext = B("ext", md.EXTERNAL, ((0.0, 0.0), (W, 0.0), (W, H), (0.0, H)), True, name="Exterior")
    mat = md.Material("soil", "Suelo", 1.0e4, 0.3, gamma, md.BODY_FORCE,
                      pore_pressure=md.PORE_FEM, hydraulic=md.Hydraulic(ks=KS))
    return md.Model(
        boundaries=(ext,), materials=(mat,),
        assignments=(md.Assignment((0.5 * W, 0.5 * H), "soil", (False,)),),
        default_restraint=md.XY,
        conditions=(md.Condition(md.X, md.Span("ext", (W, 0.0), (W, H)), active=(True,)),
                    md.Condition(md.X, md.Span("ext", (0.0, H), (0.0, 0.0)), active=(True,)),
                    md.Condition(md.FREE, md.Span("ext", (W, H), (0.0, H)), active=(True,))),
        flow_conditions=(_cond(md.TOTAL_HEAD, md.Span("ext", (W, H), (0.0, H)), value=h_top),
                         _cond(md.TOTAL_HEAD, md.Span("ext", (0.0, 0.0), (W, 0.0)),
                               value=h_base)),
        mesh_settings=g.MeshSettings(boundary_nodes=nodes, nodes_per_element=npe))


def dam(length: float = 20.0, height: float = 12.0, h1: float = 10.0, h2: float = 2.0,
        hydraulic: md.Hydraulic | None = None, npe: int = 3, nodes: int = 64,
        flow: md.FlowSettings | None = None) -> md.Model:
    """The rectangular dam of Charnyi (case 040): heads h1 and h2 on the
    faces under the water, the unknown condition on the faces above it and
    on the crest, the base impermeable. By default a Gardner k(psi), a = 1,
    n = 3 (the core's test)."""
    L, H = length, height
    ext = B("ext", md.EXTERNAL, ((0.0, 0.0), (L, 0.0), (L, h2), (L, H), (0.0, H), (0.0, h1)),
            True, name="Exterior")
    hyd = hydraulic or md.Hydraulic(ks=KS, model="gardner", gardner_a=1.0, gardner_n=3.0)
    mat = md.Material("soil", "Suelo", 1.0e4, 0.3, 20.0, md.BODY_FORCE,
                      pore_pressure=md.PORE_FEM, hydraulic=hyd)
    return md.Model(
        boundaries=(ext,), materials=(mat,),
        assignments=(md.Assignment((0.5 * L, 0.5 * H), "soil", (False,)),),
        flow_conditions=(_cond(md.TOTAL_HEAD, md.Span("ext", (0.0, h1), (0.0, 0.0)), value=h1),
                         _cond(md.TOTAL_HEAD, md.Span("ext", (L, 0.0), (L, h2)), value=h2),
                         _cond(md.UNKNOWN, md.Span("ext", (L, h2), (0.0, h1)))),
        flow=flow or md.FlowSettings(),
        mesh_settings=g.MeshSettings(boundary_nodes=nodes, nodes_per_element=npe))


def meshed(m: md.Model) -> md.Model:
    return translate.mesh(m)


def solve(m: md.Model) -> dict:
    """The flow of every stage of ``m`` (meshed if it is not)."""
    if m.mesh is None:
        m = translate.mesh(m)
    ctx = translate.context(m)
    index = {x.id: k for k, x in enumerate(m.materials)}
    return flow.stage_flows(ctx, lambda k: ctx.element_materials(k, index))


def with_condition(m: md.Model, c: md.FlowCondition) -> md.Model:
    return replace(m, flow_conditions=m.flow_conditions + (c,))


cond = _cond
