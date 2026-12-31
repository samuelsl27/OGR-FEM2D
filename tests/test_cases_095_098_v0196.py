# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.196 (spec 053, T9; D14) — cases 095 to 098: the joint that opens and
closes, against their references, with the mesh and the tolerances written
before measuring (validacion/casos/095-…, 096-…, 097-…, 098-…).

* 095, a uniform cycle that opens the joint, moves it open and closes it, by
  stages: the tractions, the jump and the gap in closed form, with four laws,
  the reference and Rust;
* 096, a nearly rigid block pushed, let go and pushed the other way: the
  length in contact and the largest pressure of a rigid block on a base with
  no tension, and back to N/B when it is let go;
* 097, its factor of safety by strength reduction: the cohesion acts only on
  the length in contact (USACE, EM 1110-2-2100, 2005, §5-2.c);
* 098, the same block with a tension cut-off.

With the law before v0.0.196 (an open joint kept its cohesion and forgot its
gap) all four are out of their tolerances: in 097, F = 2.39, 1.79 and 1.54
against 2.20, 1.46 and 1.15 where the base lifts.

Author: Samuel Sáez López
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import _jointed
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import joint as jt
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.elastic import Elastic
from validacion import registro  # spec 032, D9: what each case measures

_CASES = Path(__file__).resolve().parents[1] / "validacion" / "casos"
D = math.radians


def _case(name):
    return json.loads((_CASES / name / "esperado.json").read_text(encoding="utf-8"))


def _law(joint, v):
    """The joint of a case, with what its variant ``v`` says of it."""
    if v.get("ley") == jt.BARTON_BANDIS:
        return jt.JointLaw(joint["kn"], joint["ks"], jt.BARTON_BANDIS, psi=D(joint["psi"]),
                           jrc=v["jrc"], jcs=v["jcs"], phi_r=D(v["phi_r"]))
    q = {**joint, **{k: v[k] for k in ("c", "phi", "tension", "c_r", "phi_r", "tension_r")
                     if k in v}}
    residual = dict(residual_cohesion=q["c_r"], residual_phi=D(q["phi_r"]),
                    residual_tension=q["tension_r"]) if "c_r" in q else {}
    return jt.JointLaw(q["kn"], q["ks"], jt.MOHR_COULOMB, q["c"], D(q["phi"]), D(q["psi"]),
                       q["tension"], **residual)


class TestCase095:
    def _model(self, case, law):
        blocks, mesh = case["modelo"]["bloques"], case["modelo"]["malla"]
        b = _jointed.blocks(6, nx=mesh["nx"], ny_below=mesh["ny_por_bloque"],
                            ny_above=mesh["ny_por_bloque"])
        base = set(b.base)
        top = sorted(n for n in b.upper_nodes if b.nodes[n][1] > 2.0 - 1e-9)
        held = tuple(em.Restraint(n, True, n in base) for n in b.lower_nodes)
        stages = [em.Stage((True,) * len(b.elements), held,
                           tuple(em.ImposedDisplacement(n, 0, f["ux"]) for n in b.upper_nodes)
                           + tuple(em.ImposedDisplacement(n, 1, f["uz"]) for n in top))
                  for f in case["modelo"]["fases"]]
        return _jointed.model(b, [em.Material(Elastic(blocks["E"], blocks["nu"]))], stages, [law])

    @registro.caso("095-junta-que-se-abre-y-se-cierra")
    def test_the_cycle(self):
        case = _case("095-junta-que-se-abre-y-se-cierra")
        tol = case["tolerancia_relativa"]
        most = max(abs(s) for v in case["variantes"] for s in v["sigma"])
        far = max(abs(f[k]) for f in case["modelo"]["fases"] for k in ("ux", "uz"))
        for v in case["variantes"]:
            m = self._model(case, _law(case["modelo"]["junta"], v))
            for name, variant in (("reference", solver.REFERENCE), ("rust", RUST)):
                worst = [0.0, 0.0, 0.0, 0.0]
                for k, out in enumerate(analysis.run(m, variant)):
                    for values, states in zip(out.joint_values, out.joint_states):
                        for p, s in zip(values, states):
                            for i, (got, want, scale) in enumerate((
                                    (p[0], v["sigma"][k], most), (p[1], v["tau"][k], most),
                                    (p[2], v["salto"][k], far), (s[7], v["hueco"][k], far))):
                                worst[i] = max(worst[i], abs(got - want) / scale)
                registro.mide(variante=v["nombre"], motor=name, error_sigma=worst[0],
                              error_tau=worst[1], error_salto=worst[2], error_hueco=worst[3])
                assert max(worst) <= tol, (v["nombre"], name, worst)


class _Block:
    """The block of cases 096 to 098: B wide, its height over the joint, on a
    metre of the same held in all its nodes; N and H on its top."""

    def __init__(self, case):
        self.q = q = case["modelo"]
        mesh = q["malla"]
        self.b = _jointed.blocks(6, nx=mesh["nx"], ny_below=mesh["ny_abajo"],
                                 ny_above=mesh["ny_arriba"], width=q["base"],
                                 height=1.0 + q["alto"], joint_at=1.0)
        assert len({n for j in self.b.joints for n in j.minus}) == mesh["pares_en_la_junta"]

    def model(self, law, pushes):
        b, q = self.b, self.q
        held = tuple(em.Restraint(n, True, True) for n in b.lower_nodes)
        p = q["N"] / q["base"]
        # the second of a load is along the side, which goes round anticlockwise:
        # the top, towards -x; a push H > 0 is towards +x
        stages = [em.Stage((True,) * len(b.elements), held, edge_loads=tuple(
            em.EdgeLoad(e, k, (-p, -h / q["base"]), (-p, -h / q["base"]), True)
            for e, k in b.top_sides), steps=10, max_iterations=60, max_cuts=20) for h in pushes]
        return _jointed.model(b, [em.Material(Elastic(q["E"], q["nu"]))], stages, [law])

    def base(self, out):
        """(x, sigma, tau, d_n, gap) of the pairs of the joint, by x."""
        rows = {}
        for j, values, states in zip(self.b.joints, out.joint_values, out.joint_states):
            for n, v, s in zip(j.minus, values, states):
                rows[n] = (self.b.nodes[n][0], v[0], v[1], v[2], s[7])
        return sorted(rows.values())

    def length(self, rows):
        """From the end in contact to half way between the last closed pair and
        the first open one; the whole base when none is open."""
        x = [r[0] for r in rows]
        shut = [r[4] == 0.0 for r in rows]
        if all(shut):
            return self.q["base"]
        if shut[-1]:
            x, shut = [self.q["base"] - a for a in reversed(x)], shut[::-1]
        first = shut.index(False)
        assert shut[0] and not any(shut[first:]), shut
        return 0.5 * (x[first - 1] + x[first])


class TestCase096:
    @registro.caso("096-bloque-empujado-y-soltado")
    def test_pushed_and_let_go(self):
        case = _case("096-bloque-empujado-y-soltado")
        tol, want = case["tolerancias"], case["esperado"]
        block = _Block(case)
        pushes = [f["H"] for f in case["modelo"]["fases"]]
        outs = analysis.run(block.model(_law(case["modelo"]["junta"], {}), pushes), RUST)
        top = max(range(len(block.b.nodes)), key=lambda n: block.b.nodes[n][1])
        turn = want["giro_del_empuje"]
        for k, (h, out) in enumerate(zip(pushes, outs)):
            rows = block.base(out)
            length, most = block.length(rows), max(-r[1] for r in rows)
            tilt = (rows[0][3] - rows[-1][3]) / case["modelo"]["base"]
            registro.mide(fase=k + 1, H=h, longitud=length, compresion_maxima=most, giro=tilt)
            assert abs(length - want["longitud"][k]) <= tol["longitud"], (k, length)
            if h:
                assert abs(most - want["compresion_maxima"][k]) <= tol["compresion_maxima"], (k, most)
                # it leans on the side it is pushed to
                assert out.displacement[2 * top] * h > 0.0 and tilt * h > 0.0
                assert (rows[-1][1] < rows[0][1]) == (h > 0.0)
                assert all(r[1] == r[2] == 0.0 for r in rows if r[4] > 0.0)
            else:
                assert max(abs(-r[1] - want["compresion_maxima"][k]) for r in rows) \
                    <= tol["compresion_al_soltar"], k
                assert abs(tilt) <= tol["giro_al_soltar_sobre_el_del_empuje"] * turn, (k, tilt)


class TestCase097:
    @registro.caso("097-bloque-que-se-levanta-factor-de-seguridad")
    def test_the_cohesion_acts_where_it_touches(self):
        case = _case("097-bloque-que-se-levanta-factor-de-seguridad")
        block = _Block(case)
        law = _law(case["modelo"]["junta"], {})
        tolerance = case["modelo"]["ssr"]["tolerancia"]
        for v in case["variantes"]:
            m = block.model(law, [v["H"]])
            found = sr.run(m, 0, sr.Settings(initial=1.0, step=0.5, tolerance=tolerance),
                           variant=RUST).result
            registro.mide(variante=v["nombre"], F=found.factor)
            assert abs(found.factor - v["F"]) <= v["tolerancia_absoluta"], (v["nombre"],
                                                                           found.factor)


class TestCase098:
    @registro.caso("098-bloque-que-se-levanta-con-traccion")
    def test_the_tension_holds_until_it_breaks(self):
        case = _case("098-bloque-que-se-levanta-con-traccion")
        block = _Block(case)
        for v in case["variantes"]:
            m = block.model(_law(case["modelo"]["junta"], v),
                            [f["H"] for f in case["modelo"]["fases"]])
            rows = block.base(analysis.run(m, RUST)[-1])
            length, most = block.length(rows), max(-r[1] for r in rows)
            registro.mide(variante=v["nombre"], longitud=length, compresion_maxima=most)
            assert abs(length - v["longitud"]) <= v["tolerancias"]["longitud"], length
            assert abs(most - v["compresion_maxima"]) <= v["tolerancias"]["compresion_maxima"], most
            assert max(r[1] for r in rows) <= v["tension"] * (1 + 1e-9)
