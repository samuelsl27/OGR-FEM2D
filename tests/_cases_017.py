# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The models of the cases of spec 017 (not a test file: the runner only
collects test_*.py), with what each measures.

* ``dam_038``: VER-GW-03, the stratum of 40 x 10 m under the base of a dam
  (A = (0, 0), B = (8, 0), C = (20, 0)): heads 5 m on A-B and 0 on C-D, the
  rest impermeable; ``measure_038`` gives the largest error of the head on
  the lines 1-1 (y = -4) and 2-2 (x = 20) over H, and that of the flux
  across the vertical x = 14 over Q (the closed form of
  spec/completed/017-flujo-estacionario/comprobaciones/presa_confinada.py);
* ``dam_040``: the rectangular dam of Charnyi (``tests/_flow.dam`` with the
  Gardner function of the case), ``measure_040`` the discharge that enters
  by the upstream face against k (H1^2 - H2^2)/(2L);
* ``slope_041``: the slope of VER-SLP-36 with its flow, for the strength
  reduction (a comparison).

Each with its mesh as a parameter: the studies of the cases fix it (rule 9).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import sys

import numpy as np
from pathlib import Path

import _flow
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import model as md
from ogr_fem2d.model import translate
from ogr_fem2d.results import flow as rflow

CHECKS = Path(__file__).resolve().parents[1] / "spec" / "completed" / "017-flujo-estacionario" \
    / "comprobaciones"
if str(CHECKS) not in sys.path:
    sys.path.insert(0, str(CHECKS))
import pozo_y_dique  # noqa: E402
import presa_confinada  # noqa: E402

H = 5.0
K_038 = 1.0e-5


def dam_038(npe: int = 3, size: float = 1.0, window: float | None = None) -> md.Model:
    """The stratum, meshed uniform (``window`` None) or graded with the size
    ``window`` in a band around the base of the dam."""
    ext = md.Boundary("ext", md.EXTERNAL, ((0.0, -10.0), (40.0, -10.0), (40.0, 0.0), (20.0, 0.0),
                                           (8.0, 0.0), (0.0, 0.0)), True)
    soil = md.Material("soil", "Suelo", 1.0e4, 0.3, 20.0, md.BODY_FORCE,
                       pore_pressure=md.PORE_FEM, hydraulic=md.Hydraulic(ks=K_038))
    windows = () if window is None else (
        g.Window(((4.0, -6.0), (24.0, -6.0), (24.0, 0.0), (4.0, 0.0)), window),)
    settings = (g.MeshSettings(kind="uniform", size=size, nodes_per_element=npe)
                if window is None else
                g.MeshSettings(max_size=size, nodes_per_element=npe, windows=windows,
                               boundary_nodes=int(100 / size)))
    return translate.mesh(md.Model(
        boundaries=(ext,), materials=(soil,),
        assignments=(md.Assignment((20.0, -5.0), "soil", (False,)),),
        flow_conditions=(_flow.cond(md.TOTAL_HEAD, md.Span("ext", (8.0, 0.0), (0.0, 0.0)),
                                    value=H),
                         _flow.cond(md.TOTAL_HEAD, md.Span("ext", (40.0, 0.0), (20.0, 0.0)),
                                    value=0.0)),
        mesh_settings=settings))


def view_of(m: md.Model, stage: int = 0) -> rflow.FlowView:
    """The flow of a stage of a model, solved and not written."""
    sf = _flow.solve(m)[stage]
    data = rflow.as_stored(sf, len(m.mesh.nodes), m)
    return rflow.FlowView(None, stage, data, m.mesh.nodes, [0] * len(m.mesh.elements))


_REFERENCE = {}


def reference_038() -> dict:
    """The closed form on the lines and the flux (computed once)."""
    if not _REFERENCE:
        dam = presa_confinada.ConfinedDam()
        _REFERENCE["line_1_1"] = presa_confinada.line_1_1(dam)
        _REFERENCE["line_2_2"] = presa_confinada.line_2_2(dam)
        _REFERENCE["q"] = dam.discharge_over_k() * K_038
    return _REFERENCE


def measure_038(m: md.Model) -> dict:
    """The largest error of the head on 1-1 and on 2-2 over H, and the
    error of the flux across x = 14 over Q (signed)."""
    ref = reference_038()
    v = view_of(m)
    e11 = max(abs(v.at("total_head", x, -4.0) - h) for x, h in ref["line_1_1"]) / H
    e22 = max(abs(v.at("total_head", 20.0, -d) - h) for d, h in ref["line_2_2"]) / H
    q = v.section([(14.0, 0.0), (14.0, -10.0)])          # left of downwards: +x
    return {"line_1_1": e11, "line_2_2": e22, "flux": q / ref["q"] - 1.0, "q": q,
            "nodes": len(m.mesh.nodes)}


def dam_040(npe: int = 3, nodes: int = 64, a: float = 1.0e4, n: float = 5.0) -> md.Model:
    hyd = md.Hydraulic(ks=pozo_y_dique.K_DAM, model="gardner", gardner_a=a, gardner_n=n,
                       kr_min=1e-8)
    return translate.mesh(_flow.dam(hydraulic=hyd, npe=npe, nodes=nodes,
                                    flow=md.FlowSettings(tolerance=1e-5, relaxation=0.4,
                                                         max_iterations=250)))


def measure_040(m: md.Model) -> dict:
    """The discharge that enters by the upstream face (the reactions of its
    nodes of given head): the one that crosses every vertical section. A
    section cut by the triangles is not conservative where the free surface
    crosses them (spec 017, T13)."""
    v = view_of(m)
    x = v.nodes[v.data["fixed_nodes"], 0]
    q = float(v.data["fixed_flux"][x < 1e-9].sum())
    return {"q": q, "error": q / pozo_y_dique.charnyi() - 1.0,
            "converged": bool(v.data["converged"]), "iterations": int(v.data["iterations"]),
            "nodes": len(m.mesh.nodes)}


# ------------------------------------------------------------- case 041
FT = 0.3048
PSF = 0.047880258980335835
PCF = 0.15708746384624617
#: the slope of VER-SLP-36 in ft, with a vertex where the water stands on the
#: right side (75 ft)
CONTOUR_041 = ((0.0, 0.0), (440.0, 0.0), (440.0, 75.0), (440.0, 80.0), (200.0, 80.0),
               (120.0, 40.0), (0.0, 40.0))


def slope_041(h: float, npe: int = 6) -> md.Model:
    """The slope of SLP-36 in SI (1 ft = 0.3048 m exactly): c = 200 psf,
    phi = 20 degrees, psi = phi, gamma = 125 pcf, E and nu of case 022;
    the weight from nothing; the flow: 75 ft of total head on the right side
    below that level, zero pressure on the plain at the toe, the unknown
    condition on the slope, the crest and the right side above 75 ft, the
    base and the left side impermeable; k = 1e-6 m/s with the Gardner
    function of case 040; gamma_w 62.4 pcf. A uniform mesh of bound h."""
    import _cases_model as cm
    pts = [(x * FT, y * FT) for x, y in CONTOUR_041]
    mat = {"E": 1.0e5, "nu": 0.3, "c": 200.0 * PSF, "phi": 20.0, "psi": 20.0,
           "gamma": 125.0 * PCF, "ssr": True}
    stage = {"tolerancia": 1e-7, "iteraciones_max": 50, "escalones": 20, "particiones_max": 4,
             "busqueda_lineal": True}
    ssr = {"modo": "busqueda", "inicial": 1.0, "paso": 0.5, "tolerancia": 0.002, "f_min": 0.01,
           "f_max": 100.0, "pruebas_max": 40}
    m = cm.slope(pts, mat, h, stage, ssr, "VER-SLP-36 con el flujo", "validacion/casos/041")
    hyd = md.Hydraulic(ks=1e-6, model="gardner", gardner_a=1e4, gardner_n=5.0, kr_min=1e-8)
    soil = m.materials[0]
    span = lambda a, b: md.Span("ext", (a[0] * FT, a[1] * FT), (b[0] * FT, b[1] * FT))  # noqa
    flow = (_flow.cond(md.TOTAL_HEAD, span((440.0, 0.0), (440.0, 75.0)), value=75.0 * FT,
                       name="Derecha"),
            _flow.cond(md.ZERO_PRESSURE, span((120.0, 40.0), (0.0, 40.0)), name="Llanura"),
            _flow.cond(md.UNKNOWN, span((440.0, 75.0), (120.0, 40.0)), name="Talud"))
    from dataclasses import replace
    return replace(m, materials=(replace(soil, pore_pressure=md.PORE_FEM, hydraulic=hyd),),
                   water=md.WaterSettings(gamma_w=62.4 * PCF), flow_conditions=flow,
                   flow=md.FlowSettings(tolerance=1e-5, relaxation=0.4, max_iterations=250),
                   mesh_settings=replace(m.mesh_settings, nodes_per_element=npe))


# ------------------------------------------------------------- case 039
def well_039(npe: int = 6, size: float = 2.0, window: float = 0.05,
             near: float = 2.0) -> md.Model:
    """VER-GW-15 in axisymmetry: the aquifer from the wall of the well (r =
    rw) to re, b thick; the infiltration -Q/(2 pi rw b) on the wall (water
    leaving, the box of the seepage face unmarked: D3), the head H on r =
    re, the roof and the floor impermeable; k isotropic. A graded mesh: the
    bound ``size`` and a window of ``window`` up to r = ``near``."""
    rw, re, b = pozo_y_dique.RW, pozo_y_dique.RE, pozo_y_dique.B
    ext = md.Boundary("ext", md.EXTERNAL, ((rw, 0.0), (re, 0.0), (re, b), (rw, b)), True)
    soil = md.Material("soil", "Acuífero", 1.0e4, 0.3, 20.0, md.BODY_FORCE,
                       pore_pressure=md.PORE_FEM, hydraulic=md.Hydraulic(ks=pozo_y_dique.K_WELL))
    import math
    q = -pozo_y_dique.Q / (2.0 * math.pi * rw * b)
    windows = (g.Window(((rw, 0.0), (near, 0.0), (near, b), (rw, b)), window),)
    return translate.mesh(md.Model(
        analysis=md.AXISYMMETRIC, boundaries=(ext,), materials=(soil,),
        assignments=(md.Assignment((0.5 * (rw + re), 0.5 * b), "soil", (False,)),),
        flow_conditions=(_flow.cond(md.INFILTRATION, md.Span("ext", (rw, b), (rw, 0.0)), value=q,
                                    name="Pozo"),
                         _flow.cond(md.TOTAL_HEAD, md.Span("ext", (re, 0.0), (re, b)),
                                    value=pozo_y_dique.H, name="Contorno")),
        mesh_settings=g.MeshSettings(max_size=size, nodes_per_element=npe, windows=windows,
                                     boundary_nodes=int(100 / size))))


def measure_039(m: md.Model) -> dict:
    """The error of h over Thiem's (relative to it): the mean head of the
    wall of the well (its nodes), and the largest at r = 0.5, 1, 2, 5, 10
    and 20 m along mid-height; the flux across r = 10 m (the whole ring)
    against Q."""
    v = view_of(m)
    rw, b = pozo_y_dique.RW, pozo_y_dique.B
    nodes = v.nodes
    wall = [n for n in range(len(nodes)) if abs(nodes[n][0] - rw) < 1e-9
            and not np.isnan(v.data["head"][n])]
    mean_wall = float(np.mean(v.data["head"][wall]))
    e_wall = mean_wall / pozo_y_dique.thiem(rw) - 1.0
    e_r = max(abs(v.at("total_head", r, 0.5 * b) / pozo_y_dique.thiem(r) - 1.0)
              for r in (0.5, 1.0, 2.0, 5.0, 10.0, 20.0))
    q = v.section([(10.0, 0.0), (10.0, b)])                # left of upwards: -x, towards the well
    return {"wall": e_wall, "r": e_r, "flux": q / pozo_y_dique.Q - 1.0, "q": q,
            "nodes": len(nodes)}
