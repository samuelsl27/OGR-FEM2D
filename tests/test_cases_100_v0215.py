# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.215 (spec 042, T19; D17) — case 100: a ring under the water of its
ground.

Invariants protected:

* **a joint that holds no tension opens and the ring takes the whole
  pressure**, N = p r, whatever the ground is, and the ground, in
  equilibrium with its water, does not move;
* **one that holds it pulls the ground in**: N = (p - q) r with q from the
  thin ring, the joint and Lame's ground, for two stiffnesses;
* the expected values of the case are those of its closed form; with no
  water the ring takes nothing. Rust = the reference.
"""
from __future__ import annotations

from dataclasses import replace

import _cases_042 as c042
import _lined
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import solver
from validacion import registro

CASE = c042.case("100")
WANT = CASE["comparaciones"][0]["valores"]


def _n(eng, variant=RUST):
    out = analysis.run(eng, variant)[0]
    return out, [n for _theta, n, _m in _lined.liner_values(eng, out)]


class TestCase100:
    @registro.caso("100-anillo-con-presion-de-agua-exterior")
    def test_the_ring_takes_the_water(self):
        n = CASE["modelo"]["malla"]["n_theta"]
        for v in CASE["variantes"]:
            want = WANT[v["nombre"]]
            assert abs(c042.ring_solution(v) - want) < 1e-12 * abs(want)
            out, got = _n(c042.ring_100(v, n))
            for value in got:
                err = abs(value / want - 1.0)
                registro.mide(err)
                assert err <= CASE["tolerancia_relativa"], (v["nombre"], value, want)
            if v["nombre"] == "sin_traccion":
                wall = out.displacement[:2 * (2 * n + 1)]
                assert max(abs(u) for u in wall) < 1e-12
                assert all(p[5] == 2 for joint in out.joint_values for p in joint)

    def test_with_no_water_it_takes_nothing(self):
        eng = c042.ring_100(CASE["variantes"][1], 4)
        dry = replace(eng, stages=(replace(eng.stages[0], pore_pressures=None),))
        assert max(abs(x) for x in _n(dry)[1]) < 1e-12

    def test_rust_is_the_reference(self):
        for v in CASE["variantes"]:
            eng = c042.ring_100(v, 4)
            a, b = _n(eng)[1], _n(eng, solver.REFERENCE)[1]
            assert max(abs(x - y) for x, y in zip(a, b)) < 1e-11
