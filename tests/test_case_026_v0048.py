# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.48 (spec 013, T14; D15) — case 026, the five classical beams of
VER-STR-16 against their statics (validacion/casos/026-…), with the
numbers of beams of its study.

Invariants protected:

* **the straight beams** (1 to 4), V and M at every node of 1 m, both ends
  that meet there: Euler-Bernoulli within 1e-9 of the largest value of its
  beam, exact (consistent loads, the end forces by the equilibrium of the
  element); Timoshenko within 1 % (its propped cantilever differs from the
  table's by its shear flexibility, 2e-5);
* **the two arcs**, of Timoshenko beams (curved, three nodes) and of
  Euler-Bernoulli ones (chords), with 12 beams each, within 1 %: M every
  15 degrees; N and V at every vertex inside, read in the axes of the
  bisector of the two beams (D17, the owner's decision of 2026-12-07: in
  the axes of each chord they converged only with h); and at the
  springings, which have no neighbour, the reactions of the supports (H and
  V, axes of their own);
* **Rust is the reference** in all of them.
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import json
import math
from pathlib import Path

import _lined
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import beam as bm
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.results.liners import at_vertices

CASE = (Path(__file__).resolve().parents[1] / "validacion" / "casos" / "026-vigas-clasicas"
        / "esperado.json")
SUPPORTS = {1: {0.0: (True, True, False), 10.0: (False, True, False)},
            2: {0.0: (True, True, True)},
            3: {0.0: (True, True, True), 10.0: (False, True, False)},
            4: {0.0: (True, True, True), 10.0: (False, True, False)}}


def _case():
    return json.loads(CASE.read_text(encoding="utf-8"))


def _ends(eng, out, bisector=False):
    """node -> the (N, V, M) of the beam ends that meet there; with
    ``bisector``, N and V at the vertices read in the axes of the bisector
    (D17, results/liners.at_vertices)."""
    ends = [f.ends for f in out.beam_forces]
    if bisector:
        ends = at_vertices([[eng.nodes[n] for n in b.nodes] for b in eng.beams], ends)
    at: dict[int, list] = {}
    for b, e in zip(eng.beams, ends):
        at.setdefault(b.nodes[0], []).append(e[:3])
        at.setdefault(b.nodes[-1], []).append(e[3:])
    return at


def _tolerance(case, form, arc=False):
    t = case["tolerancias"]
    if form == bm.TIMOSHENKO:
        return t["timoshenko"]["valor"]
    return t["euler_bernoulli_arco" if arc else "euler_bernoulli_rectas"]["valor"]


class TestCase026:
    @registro.caso("026-vigas-clasicas")
    def test_the_straight_beams(self):
        case = _case()
        for form in bm.FORMULATIONS:
            n = case["modelo"]["malla"]["rectas_" + form]
            for k, supports in SUPPORTS.items():
                eng = _lined.straight_beam(n, form, supports, hinge=8.0 if k == 4 else None)
                at = _ends(eng, analysis.run(eng, RUST)[0])
                rows = case["vigas"][k - 1]["muestras"]
                scale = max(max(abs(r["V"]), abs(r["M"])) for r in rows)
                for r in rows:
                    node = min(at, key=lambda nd: abs(eng.nodes[nd][0] - r["x"]))
                    assert abs(eng.nodes[node][0] - r["x"]) < 1e-12
                    for _n, v, m in at[node]:
                        assert abs(v - r["V"]) <= _tolerance(case, form) * scale, (form, k, r, v)
                        assert abs(m - r["M"]) <= _tolerance(case, form) * scale, (form, k, r, m)

    @registro.caso("026-vigas-clasicas")
    def test_the_arcs(self):
        case = _case()
        rows = case["vigas"][4]["muestras"]
        scale = max(max(abs(r["V"]), abs(r["M"])) for r in rows)
        h, v_a = -rows[0]["V"], -rows[0]["N"]                 # the left support's reaction
        for form in bm.FORMULATIONS:
            n = case["modelo"]["malla"]["arco_" + form]
            tol = _tolerance(case, form, arc=True)
            eng = _lined.arc_beam(n, form)
            out = analysis.run(eng, RUST)[0]
            registro.mide(out)
            at = _ends(eng, out, bisector=True)
            for r in rows:
                a = math.radians(r["phi"])
                p = (-5.0 * math.cos(a), 5.0 * math.sin(a))
                node = min(at, key=lambda nd: math.dist(eng.nodes[nd], p))
                assert math.dist(eng.nodes[node], p) < 1e-9
                for nn, v, m in at[node]:
                    assert abs(m - r["M"]) <= tol * scale, (form, r, m)
                    if r["phi"] in (0, 180):
                        continue                              # no neighbour: the reaction
                    assert abs(nn - r["N"]) <= tol * scale, (form, r, nn)
                    assert abs(v - r["V"]) <= tol * scale, (form, r, v)
            left, right = out.reactions[0], out.reactions[len(eng.nodes) - 1]
            for got, want in ((left[0], h), (left[1], v_a), (right[0], -h), (right[1], v_a)):
                assert abs(got - want) <= tol * scale, (form, got, want)

    def test_rust_is_the_reference(self):
        for form in bm.FORMULATIONS:
            eng = _lined.straight_beam(10, form, SUPPORTS[4], hinge=8.0)
            a, b = (analysis.run(eng, v)[0] for v in (solver.REFERENCE, RUST))
            fa = [x for f in a.beam_forces for x in f.ends]
            fb = [x for f in b.beam_forces for x in f.ends]
            assert max(abs(x - y) for x, y in zip(fa, fb)) <= 1e-9 * max(abs(x) for x in fa)
