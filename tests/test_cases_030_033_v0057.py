# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.57 (spec 015, T18, T19; D16) — the cases of the joints, with the meshes
of their studies (validacion/casos/030-…, 031-…, 032-…, 033-…).

Invariants protected:

* **case 032, VER-JNT-23** (an identity of the law, RF-7): a direct shear
  test with uniform stresses, the four stages of the card, psi = 0, 10, 20
  and 30 degrees, a residual and Barton-Bandis, every pair of nodes of the
  joint against the law in closed form (comprobaciones/corte_uniforme.py)
  within 1e-5 of p and of the jump; Rust is the reference;
* **case 033, VER-STR-26** (a validation, Jaeger, Cook and Zimmerman 2007,
  Eq. 12.15): columns with one and two horizontal joints, drawn in a model
  and meshed by the general mesher, the shortening at each side of each
  joint and at the top within 1e-6 of the top's; Rust is the reference.
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import json
import math
import sys
from dataclasses import replace
from pathlib import Path

import _jointed
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import joint as jt
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import model as md
from ogr_fem2d.model import translate

CASES = Path(__file__).resolve().parents[1] / "validacion" / "casos"
_CHECKS = Path(__file__).resolve().parents[1] / "spec" / "completed" / "015-juntas" / "comprobaciones"
if str(_CHECKS) not in sys.path:
    sys.path.insert(0, str(_CHECKS))
import kirsch_junta  # noqa: E402
KPA = 1000.0                     # kPa per MPa: the models are in kPa
D = math.radians


def _case(name):
    return json.loads((CASES / name / "esperado.json").read_text(encoding="utf-8"))


def _runs(m):
    """The outcomes of the reference and of Rust."""
    return [analysis.run(m), analysis.run(m, RUST)]


# ------------------------------------------------------------------- 030
def _tunnel(case, kn):
    """The quarter annulus of the case, its nodes split along the radial line
    at beta (open at both ends), rollers on the axes, the outer boundary
    fixed (every copy of a node held as the node), the field in the ring and
    nothing in the hole (its force is the stage's load); one stage."""
    from ogr_fem2d.engine.mesh_radial import quarter_annulus
    from ogr_fem2d.mesh.joints import JointChain, split
    c, mesh = case["modelo"], case["modelo"]["malla"]
    a, b, beta = c["geometria"]["a"], c["geometria"]["b"], c["geometria"]["beta_grados"]
    raw = quarter_annulus(a, b, mesh["n_radial"], mesh["n_theta"], mesh["crecimiento"], 6)
    on = sorted((n for n, (x, y) in enumerate(raw.nodes)
                 if abs(math.degrees(math.atan2(y, x)) - beta) < 1e-9
                 and any(abs(math.hypot(x, y) - r) < 1e-9 * r for r in raw.radii)),
                key=lambda n: math.hypot(*raw.nodes[n]))
    assert len(on) == mesh["n_radial"] + 1
    sp = split(raw.nodes, raw.elements, [JointChain(tuple(on), True, True)])

    def every(ns):
        return [k for n in ns for k in (n, *sp.copies.get(n, ()))]
    held = {}
    for k in every(raw.x_axis):
        held.setdefault(k, [False, False])[1] = True
    for k in every(raw.y_axis):
        held.setdefault(k, [False, False])[0] = True
    for k in every(raw.outer):
        held[k] = [True, True]
    n = len(sp.elements)
    rock, field = c["roca"], c["campo"]
    sx, sy = -field["sigma_h"], -field["sigma_v"]          # tension positive
    stage = em.Stage((True,) * n, tuple(em.Restraint(k, *f) for k, f in sorted(held.items())),
                     steps=1, tolerance=1e-9, max_iterations=5)
    m = em.EngineModel(em.PLANE_STRAIN, tuple(sp.nodes), tuple(sp.elements),
                       (em.Material(Elastic(rock["E"], rock["nu"])),), (0,) * n, (stage,),
                       ((sx, sy, rock["nu"] * (sx + sy), 0.0),) * (3 * n),
                       joint_laws=(jt.JointLaw(kn, kn),),
                       joints=tuple(em.Joint(j.minus, j.plus, j.elements, 0, 0)
                                    for j in sp.joints))
    return sp, m


class TestCase030:
    @registro.caso("030-junta-tunel-kirsch")
    def test_the_tractions_of_the_joint_against_kirsch(self):
        case = _case("030-junta-tunel-kirsch")
        a = case["modelo"]["geometria"]["a"]
        cmp = case["comparaciones"][0]
        tmax = cmp["max_abs_tau"]
        for v in case["variantes"]:
            tol = case["tolerancias"][v["nombre"]]
            sp, m = _tunnel(case, v["kn"])
            for outs in _runs(m):
                seen = 0
                for j, values in zip(sp.joints, outs[0].joint_values, strict=True):
                    for k, got in enumerate(values):
                        r = math.hypot(*sp.nodes[j.minus[k]])
                        if r > 10.0 * a * (1.0 + 1e-12):
                            continue
                        sn, tau = kirsch_junta.joint(r)
                        assert abs(got[0] / sn - 1.0) <= tol["sigma_n"]["valor"], (v, r, got)
                        # the pair at the wall: the finding of T19 (esperado.json)
                        wall = abs(r - a) < 1e-9 * a
                        limit = tol["tau"].get("en_la_pared", tol["tau"]["valor"]) if wall                             else tol["tau"]["valor"]
                        assert abs(got[1] - tau) <= limit * tmax, (v, r, got)
                        seen += 1
                assert seen >= 20, seen          # the pairs inside 10 a were read


# ------------------------------------------------------------------- 031
#: the load factors of the stages of STR-27 (displacement): up to three
#: times the estimated failure
_SHORTENING = (0.5, 1.0, 1.5, 2.0, 2.5, 3.0)


def _column_031(case, v):
    """The column of 5 x 10 m crossed through its centre by the joint of
    ``v``, open at both ends; the base on rollers and a point fixed, the
    sides and the top free. STR-06 (sigma_3 = 0): the rock Mohr-Coulomb, a
    pressure on top by stages, (0.5, 0.9, 1 - tol, 1 + tol) sigma_1 (the
    finding of T19: by load, as the card). STR-27: the rock elastic, the
    field sigma_3 and sigma_3 on the sides, the top pushed down by stages
    to three times the estimated failure."""
    geo, mesh = case["modelo"]["geometria"], case["modelo"]["malla"]
    w, h = geo["ancho"], geo["alto"]
    s27 = v["nombre"].startswith("str27")
    d = case["modelo"]["str27" if s27 else "str06"]
    r, j = d["roca"], d["junta"]
    unit = KPA if s27 else 1.0                   # STR-06 in kPa, STR-27 in MPa
    s1, s3 = unit * v["sigma_1"], KPA * v.get("sigma_3", 0.0)
    ext = "ext"
    top = md.Span(ext, (w, h), (0.0, h))
    conds = [md.Condition(md.FREE, md.Span(ext, (w, 0.0), (w, h)), active=(True,)),
             md.Condition(md.FREE, md.Span(ext, (0.0, h), (0.0, 0.0)), active=(True,)),
             md.Condition(md.FREE, top, active=(True,)),
             md.Condition(md.Y, md.Span(ext, (0.0, 0.0), (w, 0.0)), active=(True,)),
             md.Condition(md.XY, vertex=(0.0, 0.0), active=(True,))]
    loads = []
    if s27:
        rock = md.Material("r", "Roca", KPA * r["E"], r["nu"], 0.0, md.FIELD_STRESS)
        fail = (s1 - s3) * h / (KPA * r["E"]) + (s1 - s3) / (KPA * j["kn"])
        conds.append(md.Condition(md.DISPLACEMENT, top, uy=-fail, factors=(1.0,)))
        loads += [md.DistributedLoad(md.Span(ext, (w, 0.0), (w, h)), s3, s3, factors=(1.0,)),
                  md.DistributedLoad(md.Span(ext, (0.0, h), (0.0, 0.0)), s3, s3, factors=(1.0,))]
        stages = _SHORTENING
    else:
        rock = md.Material("r", "Roca", KPA * r["E"], r["nu"], 0.0, md.NO_LOADING,
                           law=md.MOHR_COULOMB, cohesion=KPA * r["c"], phi=r["phi"],
                           psi=r["psi"])
        loads.append(md.DistributedLoad(top, s1, s1, factors=(1.0,)))
        tol = v["tolerancia"]
        stages = (0.5, 0.9, 1.0 - tol, 1.0 + tol)
    m = md.Model(
        boundaries=(md.Boundary(ext, md.EXTERNAL, ((0.0, 0.0), (w, 0.0), (w, h), (0.0, h)),
                                True),),
        materials=(rock,), assignments=(md.Assignment((0.5 * w, 0.25 * h), "r", (False,)),),
        conditions=tuple(conds), loads=tuple(loads),
        field=md.ConstantField(s3, s3, s3, 0.0),
        mesh_settings=g.MeshSettings(kind="uniform", size=mesh["h"],
                                     nodes_per_element=mesh["nudos_por_elemento"]))
    t = math.tan(math.radians(v["buzamiento"]))
    m = ed.add_joint_property(m, None, criterion="mohr_coulomb", kn=KPA * j["kn"],
                              ks=KPA * j["ks"], cohesion=KPA * v.get("c_junta", j.get("c", 0.0)),
                              phi=j["phi"], psi=j["psi"], tension=KPA * j["tension"])
    m = ed.add_joint(m, "j1", [(0.0, 0.5 * h - 0.5 * w * t), (w, 0.5 * h + 0.5 * w * t)],
                     True, True)
    m = stages_of(m, stages)
    assert md.problems(m) == []
    return translate.mesh(m), s1, unit


def stages_of(m, factors):
    """``m`` with one stage per factor: the displacement on top or the
    pressure on it is that factor times its value."""
    from ogr_fem2d.model import stages as st
    for k in range(1, len(factors)):
        m = st.insert_stage(m, len(m.stages), str(k + 1), f"Stage {k + 1}")
    return replace(m, conditions=tuple(replace(c, factors=tuple(factors))
                                       if c.kind == md.DISPLACEMENT else c
                                       for c in m.conditions),
                   loads=tuple(replace(ld, factors=tuple(factors))
                               if ld.span.start[1] == ld.span.end[1] else ld
                               for ld in m.loads))


class TestCase031:
    @registro.caso("031-columna-con-junta-plano-de-debilidad")
    def test_str06_by_load_as_the_card(self):
        # converges at (1 - tol) sigma_1 and fails before (1 + tol) sigma_1
        from ogr_fem2d.engine.reference.solver import INCREMENT_FAILURES
        case = _case("031-columna-con-junta-plano-de-debilidad")
        for v in case["variantes"]:
            if not v["nombre"].startswith("str06"):
                continue
            mm, _s1, _unit = _column_031(case, v)
            solved = []
            try:
                for out in analysis.stages(translate.to_engine(mm), RUST):
                    solved.append(out)
            except INCREMENT_FAILURES as err:
                failed = err
            else:
                failed = None
            assert len(solved) == 3 and failed is not None, (v["nombre"], len(solved))

    @registro.caso("031-columna-con-junta-plano-de-debilidad")
    def test_str27_the_plateau_of_the_reaction(self):
        case = _case("031-columna-con-junta-plano-de-debilidad")
        w = case["modelo"]["geometria"]["ancho"]
        h = case["modelo"]["geometria"]["alto"]
        first = True
        for v in case["variantes"]:
            if not v["nombre"].startswith("str27"):
                continue
            mm, s1, _unit = _column_031(case, v)
            top = [n for n, (_x, y) in enumerate(mm.mesh.nodes) if abs(y - h) < 1e-9]
            m = translate.to_engine(mm)
            for outs in (_runs(m) if first else [analysis.run(m, RUST)]):
                for out in outs[-2:]:                       # the plateau
                    got = -sum(out.reactions.get(n, (0.0, 0.0))[1] for n in top) / w
                    registro.mide(got)
                    assert abs(got / s1 - 1.0) <= v["tolerancia"], (v["nombre"], got, s1)
            first = False


# ------------------------------------------------------------------- 032
def _law_032(c, v):
    kn, ks = c["junta"]["kn"], c["junta"]["ks"]
    if v["ley"] == "mohr_coulomb":
        r = v.get("residual")
        return jt.JointLaw(kn, ks, jt.MOHR_COULOMB, v["c"], D(v["phi"]), D(v["psi"]), 0.0,
                           residual_cohesion=r and r["c"], residual_phi=r and D(r["phi"]),
                           residual_tension=r and r["tension"])
    return jt.JointLaw(kn, ks, jt.BARTON_BANDIS, jrc=v["jrc"], jcs=v["jcs"],
                       phi_r=D(v["phi_r"]), psi=D(v["psi"]), max_angle=D(v["tope"]))


class TestCase032:
    @registro.caso("032-corte-directo-junta-uniforme")
    def test_every_pair_follows_the_law(self):
        case = _case("032-corte-directo-junta-uniforme")
        c, mesh, tol = case["modelo"], case["modelo"]["malla"], case["tolerancia_relativa"]
        b = _jointed.blocks(6 if mesh["elemento"] == "T6" else 3, nx=mesh["nx"],
                            ny_below=mesh["ny_por_bloque"], ny_above=mesh["ny_por_bloque"],
                            width=c["geometria"]["bloque"][0],
                            height=2.0 * c["geometria"]["bloque"][1],
                            joint_at=c["geometria"]["bloque"][1])
        rock = em.Material(Elastic(c["bloques"]["E"], c["bloques"]["nu"]))
        stages = []
        for f in c["fases"]:
            # the lower block: u = 0 everywhere, v = 0 at the base; the upper
            # one: u imposed at every node, v free; the pressure on top
            held = tuple(em.Restraint(n, True, n in b.base) for n in b.lower_nodes)
            slid = tuple(em.ImposedDisplacement(n, 0, f["u"]) for n in b.upper_nodes)
            stages.append(em.Stage((True,) * len(b.elements), held, slid,
                                   edge_loads=_jointed.pressure(b, f["p"])))
        series = case["comparaciones"][0]["series"]
        for v in case["variantes"]:
            m = _jointed.model(b, [rock], stages, [_law_032(c, v)])
            for outs in _runs(m):
                for out, want in zip(outs, series[v["nombre"]], strict=True):
                    p = -want["sigma_n"]
                    jump = max(abs(want["d_n"]), abs(want["d_s"]))
                    keys = ("sigma_n", "tau", "d_n", "d_s", "d_s_plastico")
                    scale = (p, p, jump, jump, jump)
                    for values in out.joint_values:
                        for got in values:
                            for k, key in enumerate(keys):
                                err = abs(got[k] - want[key]) / scale[k]
                                registro.mide(err)
                                assert err <= tol, (v["nombre"], want["fase"], key, got[k],
                                                    want[key])


# ------------------------------------------------------------------- 033
def _column(case, v):
    rock, mesh = case["modelo"]["roca"], case["modelo"]["malla"]
    w, h, p = v["ancho"], v["alto"], KPA * v["P"]
    ext = "ext"
    m = md.Model(
        boundaries=(md.Boundary(ext, md.EXTERNAL, ((0.0, 0.0), (w, 0.0), (w, h), (0.0, h)),
                                True),),
        materials=(md.Material("r", "Roca", KPA * rock["E"], rock["nu"], 0.0, md.NO_LOADING),),
        assignments=(md.Assignment((0.5 * w, 0.5 * h), "r", (False,)),),
        conditions=(md.Condition(md.FREE, md.Span(ext, (w, 0.0), (w, h)), active=(True,)),
                    md.Condition(md.FREE, md.Span(ext, (0.0, h), (0.0, 0.0)), active=(True,)),
                    md.Condition(md.FREE, md.Span(ext, (w, h), (0.0, h)), active=(True,)),
                    md.Condition(md.Y, md.Span(ext, (0.0, 0.0), (w, 0.0)), active=(True,)),
                    md.Condition(md.XY, vertex=(0.0, 0.0), active=(True,))),
        loads=(md.DistributedLoad(md.Span(ext, (w, h), (0.0, h)), p, p, factors=(1.0,)),),
        mesh_settings=g.MeshSettings(kind="uniform", size=mesh["h_por_ancho"] * w,
                                     nodes_per_element=mesh["nudos_por_elemento"]))
    for j in v["juntas"]:
        m = ed.add_joint_property(m, None, kn=KPA * j["kn"], ks=KPA * j["ks"])
        m = ed.add_joint(m, m.joint_properties[-1].id, [(0.0, j["y"]), (w, j["y"])], True, True)
    assert md.problems(m) == []
    return translate.mesh(m)


class TestCase033:
    @registro.caso("033-columnas-con-juntas-en-serie")
    def test_the_rock_and_the_joints_in_series(self):
        case = _case("033-columnas-con-juntas-en-serie")
        tol = case["tolerancia_relativa"]
        for v in case["variantes"]:
            mm = _column(case, v)
            nodes = mm.mesh.nodes
            assert len(mm.mesh.joints) > 0 and mm.mesh.copies
            want = case["comparaciones"][0]["valores"][v["nombre"]]
            top = max(x["u"] for x in want)
            for outs in _runs(translate.to_engine(mm)):
                u = outs[-1].displacement
                for x in want:
                    if "cara" in x:
                        # the joint elements at that height: the minus face below
                        on = [j for j in mm.mesh.joints
                              if abs(nodes[j.minus[0]][1] - x["y"]) < 1e-12]
                        assert on, x
                        ns = [n for j in on for n in (j.minus if x["cara"] == "abajo"
                                                      else j.plus)]
                    else:
                        ns = [n for n, (_x, y) in enumerate(nodes) if abs(y - x["y"]) < 1e-12]
                    for n in ns:
                        assert abs(-u[2 * n + 1] - x["u"]) <= tol * top, (v["nombre"], x, n)


# ------------------------------------------------------- found in T19
class TestALoadAcrossTheEndOfAJoint:
    def test_a_side_load_reaches_the_elements_beyond_the_joint(self):
        # a pressure on the right side of a column that a joint crosses: the
        # sides of the elements above the joint have the copy of the node at
        # its end, and the load acts on all of them, p times the side's length
        # (before T19 the copy had no place along the span: KeyError)
        case = _case("033-columnas-con-juntas-en-serie")
        v = dict(case["variantes"][0])
        m = _column(case, v)
        w, h, p = v["ancho"], v["alto"], 250.0
        side = md.DistributedLoad(md.Span("ext", (w, 0.0), (w, h)), p, p, factors=(1.0,))
        e = translate.to_engine(replace(m, loads=m.loads + (side,)))
        nodes, elements = e.nodes, e.elements
        total = 0.0
        for ld in e.stages[0].edge_loads:
            a, b = elements[ld.element][ld.side], elements[ld.element][(ld.side + 1) % 3]
            if abs(nodes[a][0] - w) < 1e-12 and abs(nodes[b][0] - w) < 1e-12:
                total += math.dist(nodes[a], nodes[b]) * 0.5 * (ld.start[0] + ld.end[0])
        assert abs(-total - p * h) < 1e-9 * p * h, (total, p * h)
