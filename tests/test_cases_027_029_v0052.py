# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.52 (spec 014, T14, T15; D15) — the cases of the bolts, with the meshes
of their studies (validacion/casos/027-…, 028-…, 029-…).

Invariants protected:

* **case 027, VER-STR-12** (a validation): the friction bolt pulled with 53,
  84 and 87 kN out of the elastic block of the card, against the bar on a
  rigid medium in closed form (comprobaciones/barra_interfaz.py): N within
  1 % of F at the eleven points (read linearly between the middles of the
  bars) and the head within 2 %, the tolerances written before measuring;
  the interface slips from the head only where the closed solution does;
* **case 028, VER-STR-20** (a validation): the bonded bolt with an elastic
  interface pulled with 0.1 MN, q(s) within 2 % of q(0) at its points and
  the head within 2 %; Farmer's law (the card's) differs by its rounding,
  and is only compared;
* **case 029, VER-STR-21** (a comparison, the owner's choice): the 72 bolts
  against the smeared solution (comprobaciones/carranza_torres.py), with the
  cause written before measuring: end anchored, a force below the smeared
  one and a wall that moves more, both growing as the mesh is refined (the
  ends of a bolt tied at a point are point forces in 2D, which do not
  converge); fully bonded, inside the bolt the discrete force near the
  smeared one, and at its head (where the smeared one puts the force of the
  plate) well below it, more so with the finer mesh;
* **Rust is the reference** in case 027.
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import json
import math
import sys
from pathlib import Path

import _bolted
import numpy as np
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference.bolt import BoltSection
from ogr_fem2d.model import bolts as mb

CASES = Path(__file__).resolve().parents[1] / "validacion" / "casos"
_CHECKS = Path(__file__).resolve().parents[1] / "spec" / "completed" / "014-bulones" / "comprobaciones"
if str(_CHECKS) not in sys.path:
    sys.path.insert(0, str(_CHECKS))
import carranza_torres  # noqa: E402


def _case(name):
    return json.loads((CASES / name / "esperado.json").read_text(encoding="utf-8"))


def _linear(xs, ys, x):
    """ys at x, linear between the xs and extrapolated beyond them."""
    if x <= xs[0]:
        return ys[0] + (ys[1] - ys[0]) * (x - xs[0]) / (xs[1] - xs[0])
    if x >= xs[-1]:
        return ys[-1] + (ys[-1] - ys[-2]) * (x - xs[-1]) / (xs[-1] - xs[-2])
    return float(np.interp(x, xs, ys))


def _block(case, pulls, section=None):
    mesh = case["modelo"]["malla"]
    rock = case["modelo"]["roca"]
    return _bolted.pull_out(pulls, section=section, rigid=False, nx=mesh["nx"], ny=mesh["ny"],
                            rock=(rock["E"], rock["nu"]), shift=mesh["desplazamiento_x"],
                            growth=mesh["crecimiento"])


class TestCase027:
    @registro.caso("027-arranque-bulon-friccion")
    def test_the_bar_with_its_interface(self):
        case = _case("027-arranque-bulon-friccion")
        tol = case["tolerancias"]
        loads = case["comparaciones"][0]["cargas"]
        _mesh, m = _block(case, [c["F"] for c in loads])
        for variant in (None, RUST):
            outs = analysis.run(m) if variant is None else analysis.run(m, variant)
            for c, out in zip(loads, outs):
                f = out.bolt_forces[0]
                mids = [0.5 * (b[0] + b[1]) for b in f.bars]
                ns = [b[2] for b in f.bars]
                for x in c["muestras"]:
                    err = abs(_linear(mids, ns, x["s"]) - x["N"]) / c["F"]
                    registro.mide(err)
                    assert err <= tol["N"]["valor"], (c["F"], x["s"], err)
                head = -f.points[0][1]
                assert abs(head / c["cabeza"] - 1.0) <= tol["cabeza"]["valor"], (c["F"], head)
                bar = max(b[1] - b[0] for b in f.bars)
                ls = c["longitud_deslizante"]
                for s, _tau, _delta, slips in f.interface:
                    if s > ls + bar:
                        assert not slips, (c["F"], s)
                    elif s < ls - bar:
                        assert slips, (c["F"], s)


class TestCase028:
    @registro.caso("028-bulon-adherido-farmer")
    def test_the_elastic_interface(self):
        case = _case("028-bulon-adherido-farmer")
        tol = case["tolerancias"]
        c = case["comparaciones"][0]
        b = case["modelo"]["bulon"]
        section = BoltSection(b["EA"], None, None, b["k"], None)
        _mesh, m = _block(case, (c["F"],), section)
        f = analysis.run(m)[0].bolt_forces[0]
        s = [p[0] for p in f.interface]
        q = [-p[1] for p in f.interface]
        q0 = c["muestras"][0]["q"]
        for x in c["muestras"]:
            err = abs(_linear(s, q, x["s"]) - x["q"]) / q0
            registro.mide(err)
            assert err <= tol["q"]["valor"], (x["s"], err)
        assert abs(-f.points[0][1] / c["cabeza"] - 1.0) <= tol["cabeza"]["valor"]
        # Farmer (the card's law): its rounded numbers, 5.5 % below at the head
        at_head = _linear(s, q, 0.0) / (2.0 * math.pi * b["radio"])
        assert abs(at_head / c["muestras"][0]["farmer_MPa"] - 1.0) > 0.03


class TestCase029:
    @registro.caso("029-tunel-bulonado-carranza-torres")
    def test_the_comparison_with_the_smeared_solution(self):
        case = _case("029-tunel-bulonado-carranza-torres")
        coarse = case["modelo"]["malla"]
        fine = coarse["fina"]
        meshes = [(coarse["n_radial"], coarse["n_theta"], coarse["crecimiento"]),
                  (fine["n_radial"], fine["n_theta"], fine["crecimiento"])]
        smeared = {k: carranza_torres.derived(k, **carranza_torres.CASE)
                   for k in (mb.END_ANCHORED, mb.FULLY_BONDED)}
        measured = case["medido"]
        registro.mide(measured)
        b = case["modelo"]["geometria"]["b"]
        found = {}
        for kind in (mb.END_ANCHORED, mb.FULLY_BONDED):
            ref = smeared[kind]
            for n_radial, n_theta, growth in meshes:
                mesh, m = _bolted.tunnel(kind, n_radial, n_theta, growth, b)
                out = analysis.run(m)[0]
                registro.mide(out)
                u = out.displacement
                ur = np.mean([-(u[2 * n] * mesh.nodes[n][0] + u[2 * n + 1] * mesh.nodes[n][1])
                              for n in mesh.hole])
                heads = np.mean([f.bars[0][2] for f in out.bolt_forces])
                middle = np.mean([f.bars[0][2] if len(f.bars) == 1 else
                                  _linear([0.5 * (x[0] + x[1]) for x in f.bars],
                                          [x[2] for x in f.bars], 0.5) for f in out.bolt_forces])
                found[(kind, n_radial)] = (heads / ref.bolt_force(1.0) - 1.0,
                                           ur / -ref.u(1.0) - 1.0,
                                           middle / ref.bolt_force(1.5) - 1.0)
        key = f"{coarse['n_radial']}x{coarse['n_theta']}"
        (ta, ua, _ma), (tb, ub, _mb) = (found[(mb.END_ANCHORED, n)] for n, _t, _g in meshes)
        # end anchored: a smaller force and a wall that moves more, growing with the mesh
        assert ta < 0.0 and tb < ta and ua > 0.0 and ub > ua, found
        assert abs(ta - measured["anclados"]["T_frente_al_repartido"][key]) < 2e-3
        # fully bonded: inside the bolt near the smeared force, at its head far below it
        (ha, _uba, ma), (hb, _ubb, mb_) = (found[(mb.FULLY_BONDED, n)] for n, _t, _g in meshes)
        assert ha < -0.15 and hb < ha and abs(ma) < 0.03 and abs(mb_) < 0.03, found
