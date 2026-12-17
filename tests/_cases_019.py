# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The models of the cases of spec 019 (not a test file: the runner only
collects test_*.py), with what each measures against the solutions of
spec/completed/019-no-drenado-y-consolidacion/comprobaciones/.

* ``column_048``: VER-CON-01, the column of Terzaghi; ``measure_048`` the
  largest error of p/q along the axis and of U at each Tv of the ficha;
* ``layer_049``: VER-CON-02, the layer of Mandel under a rigid smooth
  plate; ``measure_049`` the largest error of p/q at the centre and along
  the middle line;
* ``cylinder_050``: VER-CON-04, the thick cylinder, undrained or drained;
* ``footing_051``: VER-CON-05, the undrained strip footing.

Each with its mesh and its steps as parameters: the studies of the cases fix
them (rule 9).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import model as md
from ogr_fem2d.model import translate

CHECKS = Path(__file__).resolve().parents[1] / "spec" / "completed" / \
    "019-no-drenado-y-consolidacion" / "comprobaciones"
if str(CHECKS) not in sys.path:
    sys.path.insert(0, str(CHECKS))
import cilindro  # noqa: E402
import mandel  # noqa: E402
import terzaghi as tz  # noqa: E402


def _every(n, value=True):
    return (value,) * n


# ------------------------------------------------------------ 048, CON-01
TV_048 = tz.TIMES
WIDTH_048 = 1.0


def column_048(top: float = 0.05, middle: float = 0.25, coarse: float = 0.5,
               steps: int = 40, theta: float = 1.0) -> md.Model:
    """The column of 10 m x 1 m (D17): rollers on the sides, fixed at the
    base, free and drained (zero pressure) at the top, q = 1 kPa on it; the
    first stage an instant (undrained), then a consolidation to each Tv.
    The mesh: ``top`` in the upper metre, ``middle`` down to 4 m, ``coarse``
    below (windows of the mesher)."""
    H, W = tz.H, WIDTH_048
    ext = md.Boundary("ext", md.EXTERNAL, ((0.0, 0.0), (W, 0.0), (W, H), (0.0, H)), True)
    scale = H * H / tz.cv()
    n = 1 + len(TV_048)
    stages = (md.Stage("1", "Carga"),) + tuple(
        md.Stage(str(k + 2), f"Tv = {tv:g}", tv * scale, consolidation=True)
        for k, tv in enumerate(TV_048))
    soil = md.Material("soil", "Arcilla", tz.E, tz.NU, 0.0, md.NO_LOADING,
                       hydraulic=md.Hydraulic(ks=tz.K), drainage=md.UNDRAINED)
    every = _every(n)
    top_span = md.Span("ext", (W, H), (0.0, H))
    conditions = (md.Condition(md.X, md.Span("ext", (0.0, H), (0.0, 0.0)), active=every),
                  md.Condition(md.X, md.Span("ext", (W, 0.0), (W, H)), active=every),
                  md.Condition(md.FREE, top_span, active=every))
    windows = (g.Window(((0.0, H - 1.0), (W, H - 1.0), (W, H), (0.0, H)), top),
               g.Window(((0.0, H - 4.0), (W, H - 4.0), (W, H - 1.0), (0.0, H - 1.0)), middle))
    m = md.Model(boundaries=(ext,), materials=(soil,), stages=stages,
                 assignments=(md.Assignment((0.5 * W, 0.5 * H), "soil", _every(n, False)),),
                 conditions=conditions,
                 loads=(md.DistributedLoad(top_span, tz.Q, tz.Q, factors=_every(n, 1.0)),),
                 flow_conditions=(md.FlowCondition(md.ZERO_PRESSURE, top_span, None, every),),
                 water=md.WaterSettings(gamma_w=tz.GAMMA_W),
                 solver=md.SolverSettings(steps=steps, theta=theta),
                 mesh_settings=g.MeshSettings(max_size=coarse, nodes_per_element=6,
                                              boundary_nodes=int(2 * (W + H) / coarse),
                                              windows=windows))
    return translate.mesh(m)


def measure_048(m: md.Model, variant=RUST) -> dict:
    """The largest |p/q - series| along the axis (x = 0) and |U - series|
    at each Tv; U from the settlement of the top over q H / Eoed."""
    out = analysis.run(translate.to_engine(m), variant)
    nodes = m.mesh.nodes
    axis = [n for n, (x, _y) in enumerate(nodes) if x == 0.0]
    tops = [n for n, (_x, y) in enumerate(nodes) if y == tz.H]
    s_inf = tz.Q * tz.H / tz.oedometric(tz.E, tz.NU)
    p_err, u_err = {}, {}
    instant = max(abs(out[0].excess_nodes[n] - tz.Q) for n in axis)
    for k, tv in enumerate(TV_048):
        o = out[k + 1]
        p_err[tv] = max(abs(o.excess_nodes[n] / tz.Q - tz.excess(tz.H - nodes[n][1], tv))
                        for n in axis)
        settle = -float(np.mean([o.displacement[2 * n + 1] for n in tops]))
        u_err[tv] = abs(settle / s_inf - tz.degree(tv))
    return {"p": p_err, "U": u_err, "instant": instant, "nodes": len(nodes),
            "elements": len(m.mesh.elements)}


def excess_at(m: md.Model, outcome, x: float, y: float) -> float:
    """The excess at (x, y): linear on the corners of the element that holds
    the point (D3; straight sides), of the elements coupled in the stage."""
    nodes = m.mesh.nodes
    best = None
    for e, element in enumerate(m.mesh.elements):
        if outcome.coupled and not outcome.coupled[e]:
            continue
        (x1, y1), (x2, y2), (x3, y3) = (nodes[n] for n in element[:3])
        det = (x2 - x1) * (y3 - y1) - (x3 - x1) * (y2 - y1)
        l2 = ((x - x1) * (y3 - y1) - (x3 - x1) * (y - y1)) / det
        l3 = ((x2 - x1) * (y - y1) - (x - x1) * (y2 - y1)) / det
        l1 = 1.0 - l2 - l3
        low = min(l1, l2, l3)
        if best is None or low > best[0]:
            best = (low, e, (l1, l2, l3))
        if low >= -1e-12:
            break
    _low, e, ls = best
    corners = [outcome.excess_nodes[n] for n in m.mesh.elements[e][:3]]
    return float(sum(lv * c for lv, c in zip(ls, corners)))


# ------------------------------------------------------------ 049, CON-02
TV_049 = (1e-4, 3e-4, 1e-3, 3e-3, 1e-2, 3e-2, 0.1, 0.3, 1.0)
PROFILE_049 = (1e-4, 1e-3, 1e-2, 1e-1, 1.0)
X_049 = (0.0, 0.25, 0.5, 0.75, 0.9)


def layer_049(size: float = 0.05, steps: int = 20, plate: float = 0.2, plate_e: float = 1e10,
              kn: float = 1e8, theta: float = 1.0) -> md.Model:
    """The half layer of Mandel (D17): 0 <= x <= a, 0 <= y <= 1, under a
    plate ``plate`` thick of E = ``plate_e`` and nu = 0 (not porous: not
    coupled), on an elastic joint of ``kn`` and ks = 0 (smooth); x = 0 held
    in x (symmetry), the base in y; the end x = a free and drained (zero
    pressure); q = 1 kPa on the plate. The first stage an instant
    (undrained), then a consolidation to each Tv of TV_049."""
    from ogr_fem2d.model import edit as ed
    a, h, t = mandel.A, 1.0, plate
    ext = md.Boundary("ext", md.EXTERNAL, ((0.0, 0.0), (a, 0.0), (a, h), (a, h + t),
                                            (0.0, h + t), (0.0, h)), True)
    line = md.Boundary("m1", md.MATERIAL, ((0.0, h), (a, h)), False)
    c = mandel.consolidation()
    n = 1 + len(TV_049)
    stages = (md.Stage("1", "Carga"),) + tuple(
        md.Stage(str(k + 2), f"Tv = {tv:g}", tv * 3.0 * a * a / c, consolidation=True)
        for k, tv in enumerate(TV_049))
    soil = md.Material("soil", "Suelo", mandel.E, mandel.NU, 0.0, md.NO_LOADING,
                       hydraulic=md.Hydraulic(ks=mandel.K), drainage=md.UNDRAINED)
    rigid = md.Material("plate", "Placa", plate_e, 0.0, 0.0, md.NO_LOADING, color="#888888")
    every = _every(n)
    top = md.Span("ext", (a, h + t), (0.0, h + t))
    conditions = (md.Condition(md.X, md.Span("ext", (0.0, h + t), (0.0, 0.0)), active=every),
                  md.Condition(md.Y, md.Span("ext", (0.0, 0.0), (a, 0.0)), active=every),
                  md.Condition(md.FREE, md.Span("ext", (a, 0.0), (a, h + t)), active=every),
                  md.Condition(md.FREE, top, active=every))
    m = md.Model(boundaries=(ext, line), materials=(soil, rigid), stages=stages,
                 assignments=(md.Assignment((0.5 * a, 0.5 * h), "soil", _every(n, False)),
                              md.Assignment((0.5 * a, h + 0.5 * t), "plate", _every(n, False))),
                 conditions=conditions,
                 loads=(md.DistributedLoad(top, mandel.Q, mandel.Q, factors=_every(n, 1.0)),),
                 flow_conditions=(md.FlowCondition(md.ZERO_PRESSURE,
                                                   md.Span("ext", (a, 0.0), (a, h)), None,
                                                   every),),
                 water=md.WaterSettings(gamma_w=mandel.GAMMA_W),
                 solver=md.SolverSettings(steps=steps, theta=theta),
                 mesh_settings=g.MeshSettings(kind="uniform", size=size, nodes_per_element=6))
    m = ed.add_joint_property(m, None, kn=kn, ks=0.0)
    m = ed.add_joint(m, m.joint_properties[-1].id, [(0.0, h), (a, h)], True, True)
    return translate.mesh(m)


def measure_049(m: md.Model, variant=RUST) -> dict:
    """The largest |p/q - series| at the centre (0, 1/2) at each Tv of TV_049,
    and along the middle line (y = 1/2, x/a of X_049) at each of PROFILE_049;
    the instant's p/q at the centre."""
    out = analysis.run(translate.to_engine(m), variant)
    a, c = mandel.A, mandel.consolidation()
    centre, line = {}, {}
    for k, tv in enumerate(TV_049):
        o, t = out[k + 1], tv * 3.0 * a * a / c
        centre[tv] = abs(excess_at(m, o, 0.0, 0.5) / mandel.Q - float(mandel.pressure(0.0, t)))
        if tv in PROFILE_049:
            line[tv] = max(abs(excess_at(m, o, f * a, 0.5) / mandel.Q
                               - float(mandel.pressure(f * a, t))) for f in X_049)
    return {"centre": centre, "line": line, "instant": excess_at(m, out[0], 0.0, 0.5),
            "nodes": len(m.mesh.nodes)}


def _stages_of(values, consolidation_times=None):
    """One stage per value (an instant), or a consolidation to each time."""
    if consolidation_times is None:
        return tuple(md.Stage(str(k + 1), f"q = {v:g}") for k, v in enumerate(values))
    return tuple(md.Stage(str(k + 1), f"q = {v:g}", t, consolidation=True)
                 for k, (v, t) in enumerate(zip(values, consolidation_times)))


def run_until_it_fails(m: md.Model, variant=RUST):
    """The stages solved, in order, until one does not converge: (outcomes,
    the index of the one that failed or None)."""
    from ogr_fem2d.engine.reference import solver
    out = []
    try:
        for o in analysis.stages(translate.to_engine(m), variant):
            out.append(o)
    except solver.INCREMENT_FAILURES:
        return out, len(out)
    return out, None


# ------------------------------------------------------------ 050, CON-04
Q_050_UNDRAINED = (0.2, 0.4, 0.6, 0.7, 0.8, 0.9, 1.0, 1.05, 1.1, 1.13, 1.16, 1.18, 1.19, 1.21)
Q_050_DRAINED = (0.2, 0.4, 0.6, 0.8, 0.9, 0.95, 0.98, 1.0, 1.01, 1.04, 1.07)
HEIGHT_050 = 0.1


def cylinder_050(undrained: bool = True, size: float = 0.025, values=None, steps: int = 20,
                 times=None) -> md.Model:
    """The thick cylinder (D17) in axisymmetry: the strip 2 <= r <= 4, 0.1 m
    high, rollers on its top and bottom (eps_z = 0), the inner pressure
    ``values`` (kPa, one stage each), the outside free; drained at r = a
    and r = b (zero pressure; only a consolidation reads it). Mohr-Coulomb
    c' = 1, phi' = 30, psi = 0, E' = 200, nu' = 0, k = 0.01 m/s; undrained or
    drained. ``times``: the stages as consolidations to these times (the
    ramps of the identities)."""
    a, b, h = cilindro.A, cilindro.B, HEIGHT_050
    values = values or (Q_050_UNDRAINED if undrained else Q_050_DRAINED)
    n = len(values)
    ext = md.Boundary("ext", md.EXTERNAL, ((a, 0.0), (b, 0.0), (b, h), (a, h)), True)
    soil = md.Material("soil", "Suelo", cilindro.E, cilindro.NU, 0.0, md.NO_LOADING,
                       law=md.MOHR_COULOMB, cohesion=cilindro.C, phi=cilindro.PHI, psi=0.0,
                       hydraulic=md.Hydraulic(ks=0.01),
                       drainage=md.UNDRAINED if undrained else md.DRAINED)
    every = _every(n)
    inner, outer = md.Span("ext", (a, h), (a, 0.0)), md.Span("ext", (b, 0.0), (b, h))
    conditions = (md.Condition(md.Y, md.Span("ext", (a, 0.0), (b, 0.0)), active=every),
                  md.Condition(md.Y, md.Span("ext", (b, h), (a, h)), active=every),
                  md.Condition(md.FREE, inner, active=every),
                  md.Condition(md.FREE, outer, active=every))
    m = md.Model(analysis=md.AXISYMMETRIC, boundaries=(ext,), materials=(soil,),
                 stages=_stages_of(values, times),
                 assignments=(md.Assignment((0.5 * (a + b), 0.5 * h), "soil", _every(n, False)),),
                 conditions=conditions,
                 loads=(md.DistributedLoad(inner, 1.0, 1.0, factors=tuple(values)),),
                 flow_conditions=(md.FlowCondition(md.ZERO_PRESSURE, inner, None, every),
                                  md.FlowCondition(md.ZERO_PRESSURE, outer, None, every)),
                 solver=md.SolverSettings(steps=steps),
                 mesh_settings=g.MeshSettings(kind="uniform", size=size, nodes_per_element=6))
    return translate.mesh(m)


def measure_050(m: md.Model, undrained: bool = True, variant=RUST) -> dict:
    """Per stage converged, (p/c', 2G u_a/(c' a), the closed form's); the
    first that failed; the collapse of the closed form."""
    out, failed = run_until_it_fails(m, variant)
    a = cilindro.A
    k, g_ = cilindro.cu(), cilindro.shear_modulus()
    inner = [n for n, (x, _y) in enumerate(m.mesh.nodes) if x == a]
    values = [ld.factors for ld in m.loads][0]
    rows = []
    for o, p in zip(out, values):
        u = float(np.mean([o.displacement[2 * n] for n in inner]))
        exact = (cilindro.undrained_curve(p, k, g_) if undrained and p < 2 * k * np.log(2)
                 else cilindro.drained_elastic(p) if not undrained else float("nan"))
        rows.append((p, 2 * g_ * u / (cilindro.C * a), 2 * g_ * exact / (cilindro.C * a)))
    collapse = 2 * k * np.log(2) if undrained else cilindro.drained_collapse()
    return {"rows": rows, "failed": None if failed is None else values[failed],
            "collapse": collapse, "nodes": len(m.mesh.nodes)}


# ------------------------------------------------------------ 051, CON-05
Q_051 = (1.0, 2.0, 3.0, 3.5, 4.0, 4.3, 4.5, 4.6, 4.7, 4.75, 4.8, 4.85, 4.9, 5.0, 5.1)
B_051 = 1.0


def footing_051(size: float = 0.1, fine: float = 0.05, values=Q_051, steps: int = 20) -> md.Model:
    """The undrained strip footing (D17): the half layer 16 m wide and 8 m
    deep, the footing of half width b = 1 m at x = 0, a uniform pressure on
    it in stages; x = 0 and x = 16 held in x, the base fixed; Mohr-Coulomb
    c' = 1, phi' = 20, psi = 0, E' = 200, nu' = 0.3, undrained, no weight.
    The mesh ``fine`` in the 2 m x 2 m under the footing, ``size`` up to the
    5 m x 4 m around it, the mesher's grading beyond."""
    W, D, b = 16.0, 8.0, B_051
    n = len(values)
    ext = md.Boundary("ext", md.EXTERNAL, ((0.0, -D), (W, -D), (W, 0.0), (b, 0.0), (0.0, 0.0)),
                      True)
    soil = md.Material("soil", "Arcilla", cilindro.E5, cilindro.NU5, 0.0, md.NO_LOADING,
                       law=md.MOHR_COULOMB, cohesion=cilindro.C5, phi=cilindro.PHI5, psi=0.0,
                       drainage=md.UNDRAINED)
    every = _every(n)
    load_span = md.Span("ext", (b, 0.0), (0.0, 0.0))
    conditions = (md.Condition(md.X, md.Span("ext", (0.0, 0.0), (0.0, -D)), active=every),
                  md.Condition(md.X, md.Span("ext", (W, -D), (W, 0.0)), active=every),
                  md.Condition(md.FREE, md.Span("ext", (W, 0.0), (0.0, 0.0)), active=every))
    windows = (g.Window(((0.0, -2.0), (2.0, -2.0), (2.0, 0.0), (0.0, 0.0)), fine),
               g.Window(((0.0, -4.0), (5.0, -4.0), (5.0, 0.0), (0.0, 0.0)), size))
    m = md.Model(boundaries=(ext,), materials=(soil,), stages=_stages_of(values),
                 assignments=(md.Assignment((0.5 * W, -0.5 * D), "soil", _every(n, False)),),
                 conditions=conditions,
                 loads=(md.DistributedLoad(load_span, 1.0, 1.0, factors=tuple(values)),),
                 solver=md.SolverSettings(steps=steps),
                 mesh_settings=g.MeshSettings(max_size=1.0, nodes_per_element=6,
                                              boundary_nodes=int(2 * (W + D) / 1.0),
                                              windows=windows))
    return translate.mesh(m)


def measure_051(m: md.Model, variant=RUST) -> dict:
    """The last pressure that converged and the first that did not, against
    (2 + pi) c' cos phi'."""
    out, failed = run_until_it_fails(m, variant)
    values = [ld.factors for ld in m.loads][0]
    return {"last": values[len(out) - 1] if out else None,
            "failed": None if failed is None else values[failed],
            "collapse": (2 + np.pi) * cilindro.cu(cilindro.C5, cilindro.PHI5),
            "nodes": len(m.mesh.nodes)}
