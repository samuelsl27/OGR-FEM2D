# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The model of the case 099 of spec 041 (CON-07) and what is measured of it
(not a test file: the runner only collects test_*.py).

The consolidation of the case 048 solved without its coupling: the transient
flow alone (spec 018), with the mv that comes from the elasticity of the
material (D5), from the head of a water table q/gamma_w over the drained top
(D18), which is the hydrostatic pressure and an excess q in the whole
column. In one dimension the total stress does not change, so the uncoupled
equation is that of Terzaghi, exactly.

Author: Samuel Sáez López
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

from _cases_018 import _column, _cond, _views
from ogr_fem2d.model import model as md

CHECKS = (Path(__file__).resolve().parents[1]
          / "spec/completed/019-no-drenado-y-consolidacion/comprobaciones")
if str(CHECKS) not in sys.path:
    sys.path.insert(0, str(CHECKS))
import terzaghi as tz  # noqa: E402

TV_099 = (1e-3, 1e-2, 1e-1, 1.0)
WIDTH_099 = 0.25
#: the water of the two variants: n and Kw (kPa), or none
WATER_099 = {"incompresible": (None, None), "compresible": (0.4, 200.0)}


def column_099(water: str, size: float = 0.25, steps: int = 40, window=(2.0, 0.05)) -> md.Model:
    W, H = WIDTH_099, tz.H
    n, kw = WATER_099[water]
    cv = tz.cv(n=n or 0.0, kw=kw)
    hyd = md.Hydraulic(ks=tz.K, mv_source=md.MV_ELASTICITY)
    soil = md.Material("soil", "Arcilla", tz.E, tz.NU, 20.0, md.BODY_FORCE,
                       pore_pressure=md.PORE_FEM, hydraulic=hyd, porosity=n, fluid_bulk=kw)
    k = len(TV_099)
    level = H + tz.Q / tz.GAMMA_W
    top = _cond(md.TOTAL_HEAD, md.Span("ext", (W, H), (0.0, H)), k, H)
    m = _column(W, H, (soil,), (md.Assignment((0.5 * W, 0.5 * H), "soil", (False,) * k),),
                (top,), tuple(md.Stage(str(i + 1), f"Tv = {tv:g}", tv * H * H / cv)
                              for i, tv in enumerate(TV_099)),
                md.FlowSettings(transient=True, relaxation=1.0, time_steps=steps,
                                tolerance=1e-9), size, 3, gamma_w=tz.GAMMA_W, window=window)
    from dataclasses import replace
    line = md.WaterSurface("w0", md.WATER_TABLE, ((-1.0, level), (W + 1.0, level)), "Partida")
    return md.validate(replace(m, water_surfaces=(line,), flow=replace(
        m.flow, initial="water_table", initial_surface="w0")))


def measure_099(m: md.Model) -> dict:
    """The largest |p/q - series| along the axis and |U - series| at each Tv,
    with p = gamma_w (h - H), the excess, and U of its integral."""
    views = _views(m)
    nodes = np.array(m.mesh.nodes)
    axis = [n for n, (x, _y) in enumerate(nodes) if abs(x) < 1e-12]
    out = {"p": {}, "U": {}, "nodes": len(nodes)}
    for k, tv in enumerate(TV_099):
        d = views[k].data
        p = tz.GAMMA_W * (d["head"] - tz.H) / tz.Q
        out["p"][tv] = max(abs(p[n] - tz.excess(tz.H - nodes[n][1], tv)) for n in axis)
        tri = d["triangles"]
        a, b, c = (nodes[tri[:, i]] for i in range(3))
        area = 0.5 * ((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1])
                      - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1]))
        left = float(np.sum(area * p[tri].mean(axis=1)) / np.sum(area))
        out["U"][tv] = abs(1.0 - left - tz.degree(tv))
    return out
