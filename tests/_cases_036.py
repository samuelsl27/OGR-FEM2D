# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The models of the cases of spec 036 (not a test file: the runner only
collects test_*.py), with what each measures against the solutions of
spec/completed/036-xfem-agua-y-dinamico/comprobaciones/.

* ``column_092``: VER-STR-27 with a constant pore pressure, the column of
  case 031 with its joint conforming or XFEM; ``plateau_092`` the total
  sigma_1 of the last two stages;
* ``column_093``: the shear column with a horizontal joint at 20.25 m,
  conforming (the mesh with a row of nodes there) or XFEM (rows of 0.5 m),
  built for the engine as cases 081 and 083; ``head_093`` the horizontal
  velocity of the head against time;
* ``column_094``: VER-CON-01 drained at both ends with an impermeable XFEM
  joint at 3.1 m; ``measure_094`` the errors of p/q and U at each stage.

Author: Samuel Sáez López
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

import test_cases_030_033_v0057 as c015
from _two_layers_094 import Column
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import dynamic as dn
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.mesh_structured import rectangle
from ogr_fem2d.engine.reference import joint as jt
from ogr_fem2d.engine.reference.dynamics import TimeFunction
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.mesh import xfem as xf
from ogr_fem2d.mesh.joints import JointChain, split
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import model as md
from ogr_fem2d.model import translate
from ogr_fem2d.model import xfem as mx

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "validacion" / "casos"
CHECKS = ROOT / "spec" / "completed" / "036-xfem-agua-y-dinamico" / "comprobaciones"
for folder in (CHECKS, ROOT / "spec" / "completed" / "019-no-drenado-y-consolidacion"
               / "comprobaciones"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))
import onda_por_junta as wave  # noqa: E402

KPA = 1000.0
IDS = {"092": "092-columna-con-junta-y-presion-de-poro",
       "093": "093-onda-de-corte-a-traves-de-una-junta",
       "094": "094-terzaghi-con-junta-xfem-impermeable"}


def case(k: str) -> dict:
    return json.loads((CASES / IDS[k] / "esperado.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------------ 092
def column_092(v: dict, xfem: bool) -> md.Model:
    """The column of case 031 for the STR-27 variant ``v``, the rock with the
    constant pore pressure p of the variant; the joint XFEM or not. The top
    pushed down to three times the failure estimated without water (the
    plateau with water comes earlier)."""
    base = json.loads((CASES / "031-columna-con-junta-plano-de-debilidad" / "esperado.json")
                      .read_text(encoding="utf-8"))
    m, _s1, _unit = c015._column_031(base, dict(v, sigma_1=v["sigma_1_sin_agua"]))
    m = ed.set_hydraulic(m, "r", None, pore_pressure=md.PORE_CONSTANT,
                         constant_u=KPA * v["p"])
    if xfem:
        m = ed.set_joint(m, 0, xfem=True)
    return translate.mesh(m)


def plateau_092(m: md.Model) -> list[float]:
    """sigma_1 (MPa, total, compression positive) of the last two stages:
    the reaction of the top over the width."""
    engine = translate.to_engine(m)
    w = 5.0
    h = 10.0
    top = [n for n, (_x, y) in enumerate(engine.nodes) if abs(y - h) < 1e-9]
    return [-sum(out.reactions.get(n, (0.0, 0.0))[1] for n in top) / w / KPA
            for out in analysis.run(engine, RUST)[-2:]]


# ------------------------------------------------------------------------ 093
def _rows(conforming: bool) -> list[float]:
    """The lines of the rows: 0.5 m; the conforming one, with a line at the
    joint, the row cut there in two of 0.25 m."""
    ys = [0.5 * j for j in range(81)]
    if conforming:
        ys = sorted(set(ys) | {wave.H_J})
    return ys


def column_093(variant: dict, conforming: bool) -> tuple[em.EngineModel, int]:
    """(the engine's model of the shear column of case 093 with the joint of
    ``variant``, the node of the head where the velocity is read)."""
    c = case("093")["modelo"]
    xs = [0.5 * i for i in range(5)]
    raw = rectangle(xs, _rows(conforming), 6, "alternate")
    if variant["ley"] == "elastica":
        law = jt.JointLaw(variant["kn"], variant["ks"])
    else:
        law = jt.JointLaw(variant["kn"], variant["ks"], jt.MOHR_COULOMB, variant["c"], 0.0, 0.0,
                          variant["tension"])
    if conforming:
        chain = sorted((n for n, (_x, y) in enumerate(raw.nodes)
                        if abs(y - wave.H_J) < 1e-9 and abs(_x - round(_x * 2) / 2) < 1e-9),
                       key=lambda n: raw.nodes[n][0])
        sp = split(raw.nodes, raw.elements, [JointChain(tuple(chain), True, True)])
        nodes, elements = sp.nodes, sp.elements
        copies = lambda n: (n, *sp.copies.get(n, ()))
        extra = dict(joints=tuple(em.Joint(j.minus, j.plus, j.elements, 0, 0) for j in sp.joints))
    else:
        en = xf.enrich(raw.nodes, raw.elements, [[(-0.1, wave.H_J), (2.1, wave.H_J)]])
        ex = mx.to_engine(en, 6, [0], [0])
        nodes, elements = ex.nodes, ex.elements
        copies = lambda n: (n, *en.copies.get(n, ()))
        extra = dict(cut_elements=ex.cut_elements, xfem_segments=ex.segments,
                     xfem_separated=ex.separated, n_xfem_joints=ex.n_joints)
    # the vertical held on the whole boundary (every copy of a node on it: the
    # joint goes from side to side, and both pieces border the sides)
    held = {}
    for side in ("left", "right", "top", "bottom"):
        for n in raw.boundary[side]:
            for k in copies(n):
                held[k] = em.Restraint(k, False, True)
    ramp = TimeFunction(points=((0.0, 0.0), (wave.T_R, 1.0), (10.0, 1.0)))
    motions = tuple(dn.NodeMotion(n, 0, "velocity", ramp, wave.V0) for n in raw.boundary["bottom"])
    top = max(y for _x, y in raw.nodes)
    head = min((n for n, (x, y) in enumerate(raw.nodes) if abs(y - top) < 1e-9),
               key=lambda n: abs(raw.nodes[n][0] - 1.0))
    steps = int(round(c["hasta"] / c["paso"]))
    dynamic = dn.Dynamic(c["hasta"], gravity=c["g"],
                         absorbing=tuple(dn.AbsorbingSide(e, k)
                                         for e, k in raw.boundary_sides["top"]),
                         motions=motions,
                         records=(dn.Record(_element_of(raw, raw.nodes[head]), *raw.nodes[head]),))
    stage = em.Stage((True,) * len(elements), tuple(held.values()), steps=steps,
                     tolerance=1e-9, max_iterations=30, dynamic=dynamic)
    ground = em.Material(Elastic(c["E"], c["nu"]), 0.0, inertia=c["gamma"])
    m = em.EngineModel(em.PLANE_STRAIN, tuple(nodes), tuple(elements), (ground,),
                       (0,) * len(elements), (stage,), joint_laws=(law,), **extra)
    return m, head


def _element_of(raw, xy) -> int:
    x, y = xy
    for e, el in enumerate(raw.elements):
        pts = [raw.nodes[n] for n in el[:3]]
        (x1, y1), (x2, y2), (x3, y3) = pts
        det = (x2 - x1) * (y3 - y1) - (x3 - x1) * (y2 - y1)
        l2 = ((x - x1) * (y3 - y1) - (x3 - x1) * (y - y1)) / det
        l3 = ((x2 - x1) * (y - y1) - (x - x1) * (y2 - y1)) / det
        if min(1.0 - l2 - l3, l2, l3) >= -1e-9:
            return e
    raise ValueError("no element")


def head_093(variant: dict, conforming: bool) -> tuple[np.ndarray, np.ndarray]:
    """(times, the horizontal velocity of the head)."""
    m, _head = column_093(variant, conforming)
    out = analysis.run(m, RUST)[0]
    d = out.dynamic
    k = dn.CHANNELS.index("vx")
    return np.asarray(d.times), np.asarray(d.records)[0, :, k]


def error_093(variant: dict, conforming: bool) -> float:
    """The largest |v_head - closed form| in the window, over v0."""
    c = case("093")["modelo"]
    t, v = head_093(variant, conforming)
    lo, hi = c["ventana"]
    sel = (t >= lo) & (t <= hi)
    law = "elastic" if variant["ley"] == "elastica" else "coulomb"
    exact = np.array([wave.head(x, law, variant["ks"], variant.get("c")) for x in t[sel]])
    return float(np.max(np.abs(v[sel] - exact)) / wave.V0)


# ------------------------------------------------------------------------ 094
def column_094(h: float = 0.25, steps: int = 100, xfem: bool = True) -> md.Model:
    """The column of case 048 drained at the top and the base, with the
    elastic joint across it at 3.1 m (XFEM by default)."""
    c = case("094")["modelo"]
    H, W = c["alto"], c["ancho"]
    ext = md.Boundary("ext", md.EXTERNAL, ((0.0, 0.0), (W, 0.0), (W, H), (0.0, H)), True)
    times = c["fases"]["t"]
    n = 1 + len(times)
    stages = (md.Stage("1", "Carga"),) + tuple(
        md.Stage(str(k + 2), f"t = {t:g} s", t, consolidation=True) for k, t in enumerate(times))
    soil = md.Material("soil", "Arcilla", c["E"], c["nu"], 0.0, md.NO_LOADING,
                       hydraulic=md.Hydraulic(ks=c["k"]), drainage=md.UNDRAINED)
    every = (True,) * n
    top = md.Span("ext", (W, H), (0.0, H))
    base = md.Span("ext", (0.0, 0.0), (W, 0.0))
    conditions = (md.Condition(md.X, md.Span("ext", (0.0, H), (0.0, 0.0)), active=every),
                  md.Condition(md.X, md.Span("ext", (W, 0.0), (W, H)), active=every),
                  md.Condition(md.FREE, top, active=every))
    m = md.Model(boundaries=(ext,), materials=(soil,), stages=stages,
                 assignments=(md.Assignment((0.5 * W, 0.5 * H), "soil", (False,) * n),),
                 conditions=conditions,
                 loads=(md.DistributedLoad(top, c["q"], c["q"], factors=(1.0,) * n),),
                 flow_conditions=(md.FlowCondition(md.ZERO_PRESSURE, top, None, every),
                                  md.FlowCondition(md.ZERO_PRESSURE, base, None, every)),
                 water=md.WaterSettings(gamma_w=c["gamma_w"]),
                 solver=md.SolverSettings(steps=steps, theta=c["fases"]["theta"]),
                 mesh_settings=g.MeshSettings(kind="uniform", size=h, nodes_per_element=6))
    j = c["junta"]
    m = ed.add_joint_property(m, "j", criterion=md.JOINT_ELASTIC, kn=j["kn"], ks=j["ks"])
    m = ed.add_joint(m, "j", [(0.0, j["y"]), (W, j["y"])], True, True, xfem=xfem)
    return translate.mesh(m)


def solution_094() -> Column:
    """The column of case 094 in closed form."""
    c = case("094")["modelo"]
    j = c["junta"]
    eoed = c["E"] * (1.0 - c["nu"]) / (1.0 + c["nu"]) / (1.0 - 2.0 * c["nu"])
    return Column(j["y"], c["alto"] - j["y"], j["kn"], c["q"], c["k"], c["gamma_w"], eoed)


def measure_094(m: md.Model) -> dict:
    """The largest |p/q - solution| on the axis, out of the band of the cut
    elements, and |U - solution| at each stage, U = s / s_inf; the instant's
    p/q and settlement, which is nought: the water takes it all (_two_layers_094)."""
    c = case("094")["modelo"]
    engine = translate.to_engine(m)
    out = analysis.run(engine, RUST)
    nodes = engine.nodes
    origin = translate.context(m).xfem.enrichment.origin if m.joints[0].xfem else None
    band = 0.25 + 1e-9
    axis = [n for n, (x, y) in enumerate(nodes) if x == 0.0 and abs(y - c["junta"]["y"]) > band
            and (origin is None or origin[n] == n)]
    tops = [n for n, (_x, y) in enumerate(nodes) if y == c["alto"]]
    q = c["q"]
    want = solution_094()
    settle = lambda o: -float(np.mean([o.displacement[2 * n + 1] for n in tops]))
    res = {"instante_p": max(abs(out[0].excess_nodes[n] / q - 1.0) for n in axis),
           "instante_asiento": abs(settle(out[0])), "p": [], "U": []}
    for o, t in zip(out[1:], c["fases"]["t"]):
        res["p"].append(max(abs(o.excess_nodes[n] / q - want.at(nodes[n][1], t) / q)
                            for n in axis))
        res["U"].append(abs(settle(o) - want.settlement(t)) / want.final())
    return res
