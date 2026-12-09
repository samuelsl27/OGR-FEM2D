# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The models of the cases of spec 018 (not a test file: the runner only
collects test_*.py), with what each measures against the solutions of
spec/features/018-flujo-no-saturado-y-transitorio/comprobaciones/.

* ``column_042``: VER-GW-14, the column of Gardner (q > 0 infiltration, q <
  0 exfiltration); ``measure_042`` the largest error of the pressure head
  along the axis over its value at the top;
* ``column_043``: VER-GW-17 (case 1 drained at both faces, case 2 at the
  top only); ``measure_043`` the largest error of ue/u0 along the axis at
  each time;
* ``column_044``: VER-GW-18 (A, A over B, B over A); ``measure_044`` as 043;
* ``aquifer_045``: VER-GW-23 (cases 1 and 2); ``measure_045`` the largest
  error of h over dH for x <= 50 ft at each time;
* ``column_046``: VER-CON-09 with a chi; ``measure_046`` the largest error
  of sigma'_v over its greatest (30.19 kPa).

Each with its mesh and its step as parameters: the studies of the cases fix
them (rule 9).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

import _flow
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import model as md
from ogr_fem2d.model import translate
from ogr_fem2d.results import flow as rflow

CHECKS = Path(__file__).resolve().parents[1] / "spec" / "features" / \
    "018-flujo-no-saturado-y-transitorio" / "comprobaciones"
if str(CHECKS) not in sys.path:
    sys.path.insert(0, str(CHECKS))
import acuifero  # noqa: E402
import bishop  # noqa: E402
import columna_gardner as gardner  # noqa: E402
import disipacion  # noqa: E402

#: the retention of CON-09, given to the saturated cases (it is not read
#: there: every point stays saturated)
RETENTION = dict(wc_sat=0.36, wc_res=0.0, wc_alpha=2.24, wc_n=2.286)


def _views(m: md.Model) -> dict:
    """The flow of every stage of a meshed model, as FlowViews."""
    flows = _flow.solve(m)
    out = {}
    for k, sf in flows.items():
        data = rflow.as_stored(sf, len(m.mesh.nodes), m)
        out[k] = rflow.FlowView(None, k, data, m.mesh.nodes, [0] * len(m.mesh.elements))
    return out


def _cond(kind, span, n, value=None, values=None):
    vals = () if kind not in md.FLOW_VALUED else (values or (value,) * n)
    return md.FlowCondition(kind, span, None, (True,) * n, tuple(vals))


def _column(width, height, materials, assignments, flow_conditions, stages, flow, size, npe,
            extra=(), mid=None, gamma_w=9.81, window=None):
    """A column; ``mid``: a height where the sides have a vertex (for a line
    across)."""
    right = ((width, 0.0),) + (((width, mid),) if mid is not None else ()) + ((width, height),)
    left = ((0.0, height),) + (((0.0, mid),) if mid is not None else ())
    ext = md.Boundary("ext", md.EXTERNAL, ((0.0, 0.0),) + right + left, True)
    return translate.mesh(md.Model(
        boundaries=(ext,) + tuple(extra), materials=tuple(materials),
        stages=stages, assignments=tuple(assignments), flow_conditions=flow_conditions,
        flow=flow, water=md.WaterSettings(gamma_w=gamma_w),
        mesh_settings=(g.MeshSettings(kind="uniform", size=size, nodes_per_element=npe)
                       if window is None else g.MeshSettings(
                           max_size=size, nodes_per_element=npe,
                           boundary_nodes=int(2.0 * (width + height) / size),
                           windows=(g.Window(((0.0, height - window[0]), (width, height - window[0]),
                                              (width, height), (0.0, height)), window[1]),)))))


# ------------------------------------------------------------ 042, GW-14
WIDTH_042 = 0.05


def column_042(q: float, size: float = 0.01, npe: int = 3) -> md.Model:
    """The column of 1 m x 0.05 m, the table of two points that is the
    exponential (D7), the head 0 at its base, the infiltration q on its
    top."""
    hyd = md.Hydraulic(model="user", user_curve=gardner.table())
    soil = md.Material("soil", "Suelo", 1.0e4, 0.3, 20.0, md.BODY_FORCE,
                       pore_pressure=md.PORE_FEM, hydraulic=hyd)
    W, H = WIDTH_042, gardner.L
    return _column(W, H, (soil,), (md.Assignment((0.5 * W, 0.5 * H), "soil", (False,)),),
                   (_cond(md.TOTAL_HEAD, md.Span("ext", (0.0, 0.0), (W, 0.0)), 1, 0.0),
                    _cond(md.INFILTRATION, md.Span("ext", (W, H), (0.0, H)), 1, q)),
                   (md.Stage("1", "Fase 1"),),
                   md.FlowSettings(tolerance=1e-8, max_iterations=500), size, npe)


def measure_042(m: md.Model, q: float) -> dict:
    v = _views(m)[0]
    top = gardner.pressure_head(gardner.L, q)
    ys = np.linspace(0.0, gardner.L, 41)
    err = max(abs(v.at("pressure_head", 0.5 * WIDTH_042, y) - gardner.pressure_head(y, q))
              for y in ys)
    return {"error": err / abs(top), "top": v.at("pressure_head", 0.5 * WIDTH_042, gardner.L),
            "converged": bool(v.data["converged"]), "nodes": len(m.mesh.nodes)}


# ------------------------------------------------------------ 043, GW-17
TIMES_043 = (100.0, 200.0, 300.0, 400.0, 500.0, 600.0, 700.0, 800.0, 900.0, 1000.0, 1250.0,
             1500.0, 1750.0, 2000.0)
K_043, MV_043, GW_043, U0_043 = 1.0e-5, 0.01, 9.81, 100.0
WIDTH_043 = 0.25


def column_043(case: int, size: float = 0.02, steps: int = 50, npe: int = 3) -> md.Model:
    hyd = md.Hydraulic(ks=K_043, mv=MV_043, **RETENTION)
    soil = md.Material("soil", "Suelo", 1.0e4, 0.3, 20.0, md.BODY_FORCE,
                       pore_pressure=md.PORE_FEM, hydraulic=hyd)
    n, W = len(TIMES_043), WIDTH_043
    conds = [_cond(md.TOTAL_HEAD, md.Span("ext", (W, 1.0), (0.0, 1.0)), n, 1.0)]
    if case == 1:
        conds.append(_cond(md.TOTAL_HEAD, md.Span("ext", (0.0, 0.0), (W, 0.0)), n, 0.0))
    return _column(W, 1.0, (soil,), (md.Assignment((0.5 * W, 0.5), "soil", (False,) * n),),
                   tuple(conds),
                   tuple(md.Stage(str(k + 1), f"{t:g} s", t) for k, t in enumerate(TIMES_043)),
                   md.FlowSettings(transient=True, initial="pressure_head",
                                   initial_pressure_head=U0_043, relaxation=1.0,
                                   time_steps=steps, tolerance=1e-9),
                   size, npe)


def exact_043(case: int, y: float, t: float) -> float:
    """ue/u0 at the height y and time t (comprobaciones/disipacion.py)."""
    cv = K_043 / (MV_043 * GW_043)
    z = 1.0 - y
    if case == 1:                                       # drained at both: H = 0.5
        return disipacion.terzaghi(min(z, 1.0 - z), t, cv, 0.5)
    e0 = (lambda s: (U0_043 - s) / U0_043)              # over the hydrostatic 1 - y
    return disipacion.terzaghi(z, t, cv, 1.0, e0=e0, terms=200)


def measure_043(m: md.Model, case: int) -> dict:
    views = _views(m)
    ys = np.linspace(0.0, 1.0, 21)
    out = {}
    for k, t in enumerate(TIMES_043):
        v = views[k]
        worst = 0.0
        for y in ys:
            p = v.at("pressure_head", 0.5 * WIDTH_043, y)
            final = 0.0 if case == 1 else 1.0 - y
            worst = max(worst, abs((p - final) / U0_043 - exact_043(case, y, t)))
        out[t] = worst
    return {"errors": out, "worst": max(out.values()), "nodes": len(m.mesh.nodes)}


# ------------------------------------------------------------ 044, GW-18
TIMES_044 = (0.0005, 0.005, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0)
U0_044 = 1000.0
SOILS_044 = {"A": (1.0, 1.0), "B": (10.0, 10.0)}          # k, mv
CASES_044 = {1: ("A", "A"), 2: ("A", "B"), 3: ("B", "A")}  # top, bottom


def column_044(case: int, size: float = 0.02, steps: int = 50, npe: int = 3,
               window=None) -> md.Model:
    """``window``: (depth, size) of a finer band under the drained top."""
    top, bottom = CASES_044[case]
    mats = [md.Material(name, name, 1.0e4, 0.3, 20.0, md.BODY_FORCE,
                        pore_pressure=md.PORE_FEM,
                        hydraulic=md.Hydraulic(ks=k, mv=mv, **RETENTION))
            for name, (k, mv) in SOILS_044.items()]
    n, W = len(TIMES_044), WIDTH_043
    cut = md.Boundary("cut", md.MATERIAL, ((0.0, 0.5), (W, 0.5)), False)
    m = _column(W, 1.0, mats, (md.Assignment((0.5 * W, 0.75), top, (False,) * n),
                               md.Assignment((0.5 * W, 0.25), bottom, (False,) * n)),
                (_cond(md.ZERO_PRESSURE, md.Span("ext", (W, 1.0), (0.0, 1.0)), n),),
                tuple(md.Stage(str(k + 1), f"{t:g} s", t) for k, t in enumerate(TIMES_044)),
                md.FlowSettings(transient=True, initial="pressure_head",
                                initial_pressure_head=U0_044, relaxation=1.0, time_steps=steps,
                                tolerance=1e-7),
                size, npe, extra=(cut,), mid=0.5, gamma_w=1.0, window=window)
    return m


_EXACT_044 = {}


def exact_044(case: int):
    """The column of two layers and its coefficients for the initial excess
    1000 - z over the hydrostatic final state (computed once)."""
    if case not in _EXACT_044:
        top, bottom = CASES_044[case]
        col = disipacion.TwoLayers(SOILS_044[top] + (0.5,), SOILS_044[bottom] + (0.5,), 1.0,
                                   n_modes=150)
        _EXACT_044[case] = (col, col.coefficients(lambda z: (U0_044 - z) / U0_044))
    return _EXACT_044[case]


def measure_044(m: md.Model, case: int) -> dict:
    col, c = exact_044(case)
    views = _views(m)
    ys = np.linspace(0.0, 1.0, 21)
    out = {}
    for k, t in enumerate(TIMES_044):
        v = views[k]
        worst = 0.0
        for y in ys:
            p = v.at("pressure_head", 0.5 * WIDTH_043, y)
            worst = max(worst, abs((p - (1.0 - y)) / U0_044 - col.excess(1.0 - y, t, c)))
        out[t] = worst
    return {"errors": out, "worst": max(out.values()), "nodes": len(m.mesh.nodes)}


# ------------------------------------------------------------ 045, GW-23
FT = acuifero.FT
HOUR = acuifero.HOUR


def aquifer_045(case: int, size: float = 1.0 * 0.3048, steps: int = 40, npe: int = 3,
                window=None) -> md.Model:
    """``window``: (length, size) of a finer band along the left side."""
    h0, h1 = acuifero.CASES[case]
    L, b = acuifero.LENGTH, acuifero.THICKNESS
    ext = md.Boundary("ext", md.EXTERNAL, ((0.0, -b), (L, -b), (L, 0.0), (0.0, 0.0)), True)
    hyd = md.Hydraulic(ks=acuifero.K, mv=acuifero.MV, **RETENTION)
    soil = md.Material("soil", "Acuífero", 1.0e4, 0.3, 20.0, md.BODY_FORCE,
                       pore_pressure=md.PORE_FEM, hydraulic=hyd)
    times = (0.0,) + tuple(t * HOUR for t in acuifero.TIMES_H)
    n = len(times)
    return translate.mesh(md.Model(
        boundaries=(ext,), materials=(soil,),
        stages=tuple(md.Stage(str(k + 1), f"{t / HOUR:g} h", t) for k, t in enumerate(times)),
        assignments=(md.Assignment((0.5 * L, -0.5 * b), "soil", (False,) * n),),
        water=md.WaterSettings(gamma_w=acuifero.GAMMA_W),
        flow_conditions=(_cond(md.TOTAL_HEAD, md.Span("ext", (0.0, 0.0), (0.0, -b)), n,
                               values=(h0,) + (h1,) * (n - 1)),
                         _cond(md.TOTAL_HEAD, md.Span("ext", (L, -b), (L, 0.0)), n, h0)),
        flow=md.FlowSettings(transient=True, relaxation=1.0, time_steps=steps, tolerance=1e-9),
        mesh_settings=(g.MeshSettings(kind="uniform", size=size, nodes_per_element=npe)
                       if window is None else g.MeshSettings(
                           max_size=size, nodes_per_element=npe,
                           boundary_nodes=int(2.0 * (L + b) / size),
                           windows=(g.Window(((0.0, -b), (window[0], -b), (window[0], 0.0),
                                              (0.0, 0.0)), window[1]),)))))


def measure_045(m: md.Model, case: int) -> dict:
    views = _views(m)
    xs = np.linspace(0.0, 50.0 * FT, 51)
    y = -0.5 * acuifero.THICKNESS
    out = {}
    for k, th in enumerate(acuifero.TIMES_H, start=1):
        v = views[k]
        out[th] = max(abs(v.at("total_head", x, y) - acuifero.head(x, th * HOUR, case))
                      for x in xs) / acuifero.DH
    return {"errors": out, "worst": max(out.values()), "nodes": len(m.mesh.nodes)}


# ------------------------------------------------------------ 046, CON-09
def column_046(chi: str, size: float = 0.05, npe: int = 6) -> md.Model:
    """The column of 1 x 2 m (y from -1 to 1), the water table at y = 0 a line
    of the mesh, the head 0 at its base, elastic, the weight from nothing,
    rollers on its sides and its base fixed."""
    W = 1.0
    ext = md.Boundary("ext", md.EXTERNAL, ((0.0, -1.0), (W, -1.0), (W, 0.0), (W, 1.0),
                                           (0.0, 1.0), (0.0, 0.0)), True)
    table = md.Boundary("table", md.MATERIAL, ((0.0, 0.0), (W, 0.0)), False)
    hyd = md.Hydraulic(ks=1e-6, wc_sat=bishop.THETA_S, wc_res=bishop.THETA_R,
                       wc_alpha=bishop.ALPHA, wc_n=bishop.N)
    soil = md.Material("soil", "Suelo", 1.0e4, 0.2, bishop.GAMMA, md.BODY_FORCE,
                       pore_pressure=md.PORE_FEM, hydraulic=hyd, chi=chi,
                       chi_se=bishop.SE if chi == "khalili" else None)
    return translate.mesh(md.Model(
        boundaries=(ext, table), materials=(soil,),
        assignments=(md.Assignment((0.5, 0.5), "soil", (False,)),
                     md.Assignment((0.5, -0.5), "soil", (False,))),
        default_restraint=md.XY,
        conditions=(md.Condition(md.X, md.Span("ext", (W, -1.0), (W, 1.0)), active=(True,)),
                    md.Condition(md.X, md.Span("ext", (0.0, 1.0), (0.0, -1.0)), active=(True,)),
                    md.Condition(md.FREE, md.Span("ext", (W, 1.0), (0.0, 1.0)), active=(True,))),
        flow_conditions=(_cond(md.TOTAL_HEAD, md.Span("ext", (0.0, -1.0), (W, -1.0)), 1, 0.0),),
        water=md.WaterSettings(gamma_w=bishop.GAMMA_W),
        mesh_settings=g.MeshSettings(kind="uniform", size=size, nodes_per_element=npe)))


def measure_046(m: md.Model, chi: str) -> dict:
    from ogr_fem2d.engine import analysis
    from ogr_fem2d.engine.initial_stress import integration_point_coordinates
    eng, _f = translate.to_engine_with_flow(m)
    out = analysis.run(eng)[0]
    xy = integration_point_coordinates(eng)
    worst, top = 0.0, None
    for (x, y), s in zip(xy, out.stresses):
        want = bishop.effective(chi, y)
        worst = max(worst, abs(-s[1] - want))
    big = bishop.effective(chi, -1.0)
    return {"error": worst / big, "nodes": len(m.mesh.nodes), "top": top}



# ------------------------------------------------------------ 047, SLP-67
#: the dam of Huang and Jia (2009) through VER-SLP-67 (m): its height, crest,
#: slopes, foundation, the ground on each side and the reservoir
H_047, CREST_047, UP_047, DOWN_047 = 21.3, 7.3, 18.0, 23.0
BASE_047, SIDE_047, POOL_047 = 7.3, 33.5, 17.1
#: chosen here and said (the ficha documents none of them): the flow
HYD_047 = dict(ks=1.0e-5, model="van_genuchten", vg_alpha=1.0, vg_n=2.0, wc_sat=0.35,
               wc_res=0.05, mv=1.0e-4)
GW_047 = 9.81


def _points_047():
    import math as _m
    yg, yc, yr = BASE_047, BASE_047 + H_047, BASE_047 + POOL_047
    x_ut = SIDE_047
    x_r = x_ut + POOL_047 / _m.tan(_m.radians(UP_047))
    x_cl = x_ut + H_047 / _m.tan(_m.radians(UP_047))
    x_cr = x_cl + CREST_047
    x_dt = x_cr + H_047 / _m.tan(_m.radians(DOWN_047))
    x_end = x_dt + SIDE_047
    return dict(yg=yg, yc=yc, yr=yr, x_ut=x_ut, x_r=x_r, x_cl=x_cl, x_cr=x_cr, x_dt=x_dt,
                x_end=x_end)


def dam_047(state: str, h: float = 2.0, npe: int = 6, side: str = "down") -> md.Model:
    """VER-SLP-67 in one of its states: "dry", "steady" (the reservoir at
    17.1 m), "90h" or "1500h" (stage 1, the steady flow at t = 0; stage 2 at
    90 h and stage 3 at 1500 h after the instantaneous drawdown to the
    ground); the strength reduction on the stage of the state, with a search
    area over the downstream or the upstream half (``side``). c = 13.8 kPa,
    phi = psi = 37 degrees, gamma = 18.2, E = 1e5, nu = 0.3, the weight from
    nothing; the flow of HYD_047; the reservoir as a normal load on the
    upstream ground and slope while it stands."""
    import _cases_model as cm
    p = _points_047()
    yg, yc, yr = p["yg"], p["yc"], p["yr"]
    contour = ((0.0, 0.0), (p["x_end"], 0.0), (p["x_end"], yg), (p["x_dt"], yg),
               (p["x_cr"], yc), (p["x_cl"], yc), (p["x_r"], yr), (p["x_ut"], yg), (0.0, yg))
    mat = {"E": 1.0e5, "nu": 0.3, "c": 13.8, "phi": 37.0, "psi": 37.0, "gamma": 18.2,
           "ssr": True}
    stage = {"tolerancia": 1e-6, "iteraciones_max": 60, "escalones": 10, "particiones_max": 4,
             "busqueda_lineal": True}
    ssr = {"modo": "busqueda", "inicial": 1.0, "paso": 0.5, "tolerancia": 0.01, "f_min": 0.01,
           "f_max": 100.0, "pruebas_max": 30}
    m = cm.slope(contour, mat, h, stage, ssr, "VER-SLP-67", "validacion/casos/047")
    from dataclasses import replace
    mid = 0.5 * (p["x_cl"] + p["x_cr"])
    area = (((mid, 0.0), (p["x_end"], 0.0), (p["x_end"], yc + 1.0), (mid, yc + 1.0))
            if side == "down" else ((0.0, 0.0), (mid, 0.0), (mid, yc + 1.0), (0.0, yc + 1.0)))
    m = replace(m, ssr_areas=(md.SsrArea("zona", md.SSR_SEARCH, area),),
                mesh_settings=replace(m.mesh_settings, nodes_per_element=npe))
    if state == "dry":
        return m
    times = {"steady": (None,), "90h": (0.0, 90 * 3600.0, 1500 * 3600.0),
             "1500h": (0.0, 90 * 3600.0, 1500 * 3600.0)}[state]
    n = len(times)
    full = (True,) + (False,) * (n - 1)
    down = tuple(not v for v in full)

    def span(a, b):
        return md.Span("ext", a, b)

    ground_up = span((p["x_ut"], yg), (0.0, yg))
    slope_wet = span((p["x_r"], yr), (p["x_ut"], yg))
    conds = (md.FlowCondition(md.TOTAL_HEAD, ground_up, None, full, (yr,) * n, name="Embalse"),
             md.FlowCondition(md.TOTAL_HEAD, slope_wet, None, full, (yr,) * n, name="Paramento"),
             md.FlowCondition(md.ZERO_PRESSURE, ground_up, None, down, name="Embalse vacío"),
             md.FlowCondition(md.UNKNOWN, slope_wet, None, down, name="Paramento drenado"),
             md.FlowCondition(md.UNKNOWN, span((p["x_cl"], yc), (p["x_r"], yr)), None,
                              (True,) * n, name="Paramento seco"),
             md.FlowCondition(md.UNKNOWN, span((p["x_cr"], yc), (p["x_cl"], yc)), None,
                              (True,) * n, name="Coronación"),
             md.FlowCondition(md.UNKNOWN, span((p["x_dt"], yg), (p["x_cr"], yc)), None,
                              (True,) * n, name="Talud de aguas abajo"),
             md.FlowCondition(md.ZERO_PRESSURE, span((p["x_end"], yg), (p["x_dt"], yg)), None,
                              (True,) * n, name="Aguas abajo"))
    water = GW_047 * POOL_047
    loads = (md.DistributedLoad(ground_up, water, water, md.NORMAL, factors=tuple(
                 1.0 if v else 0.0 for v in full), name="Embalse"),
             md.DistributedLoad(slope_wet, 0.0, water, md.NORMAL, factors=tuple(
                 1.0 if v else 0.0 for v in full), name="Embalse en el paramento"))
    stages = tuple(md.Stage(str(k + 1), f"Fase {k + 1}", t) for k, t in enumerate(times))
    soil = replace(m.materials[0], pore_pressure=md.PORE_FEM, hydraulic=md.Hydraulic(**HYD_047))
    m = replace(m, stages=stages, materials=(soil,),
                assignments=tuple(replace(a, excavated=(False,) * n) for a in m.assignments),
                conditions=tuple(replace(c_, active=(True,) * n) for c_ in m.conditions),
                flow_conditions=conds, loads=loads, water=md.WaterSettings(gamma_w=GW_047),
                flow=md.FlowSettings(transient=state != "steady", tolerance=1e-5,
                                     relaxation=0.4, max_iterations=250, time_steps=40))
    target = {"steady": "1", "90h": "2", "1500h": "3"}[state]
    return replace(m, ssr=replace(m.ssr, stage=target))
