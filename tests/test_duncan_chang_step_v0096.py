# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.96 (spec 022, part F4; D33) — the step of a finite element analysis of
Duncan and Chang (1970), the law's ``increment`` (duncan_chang.source_step),
the one the solver calls:

* **linear within the step** ("the soil is assumed to behave linearly under
  each increment of load", p. 1642): sigma_1 = sigma_0 + D d_eps, the sum of
  two strains the sum of their stresses, and D its tangent;
* **the average stress extrapolated** (p. 1646): D is that of sigma_0 +
  d_sigma_prev / 2, d_sigma_prev the change of the point's previous step
  (none in the first: sigma_0), with the branch decided there; the state
  keeps q_max and the change;
* **in the solver**: every step converges with its first correction, also
  in the model footing of case 064, where the Newton on the exact update did
  not get past 5 psi (CHANGELOG_v0.0.95);
* **its order** at a point, against the hyperbola (Eq. 4): second order in
  the steps on primary loading; a reload past q_max goes with Eur for a whole
  step before the extrapolation sees it, an error of the first order (the
  exact update splits that step, test_duncan_chang_engine_v0093).
"""
from __future__ import annotations

import math

import numpy as np

import _footings_022 as footings
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import laboratory as lab
from ogr_fem2d.engine.reference import duncan_chang as dcm
from ogr_fem2d.engine.reference.duncan_chang import DuncanChang

DENSE = DuncanChang(2000.0, 2120.0, 0.54, 0.91, 0.0, math.radians(36.5), 101.325, 0.5, 0.3)
CLAY = DuncanChang(300.0, 600.0, 0.4, 0.85, 20.0, math.radians(20.0), 101.325, 1.0, 0.35)
BULK = CLAY.replace(bulk=True, kb=200.0, m=0.3)
S3 = 294.2


def _d(law, s, branch, n_eps):
    lam, mu, _a, _b, _mode = dcm.lame(law, list(s), branch)
    full = dcm._matrix(lam, mu, n_eps)
    rows = (0, 1, 2, 3) if n_eps == 4 else (0, 1, 3)
    return np.array([full[i] for i in rows])


class TestTheStep:

    def test_linear_and_its_tangent(self):
        rng = np.random.default_rng(96)
        for law in (CLAY, BULK, DENSE):
            for n_eps in (3, 4):
                s0 = (-200.0, -320.0, -250.0, 25.0)
                state = (150.0, -3.0, -12.0, -5.0, 1.5)
                e1, e2 = 1e-4 * rng.standard_normal(n_eps), 1e-4 * rng.standard_normal(n_eps)
                a = law.increment(s0, state, tuple(e1))
                b = law.increment(s0, state, tuple(e2))
                ab = law.increment(s0, state, tuple(e1 + e2))
                rows = (0, 1, 2, 3) if n_eps == 4 else (0, 1, 3)
                for i in range(4):
                    assert abs((ab.stress[i] - s0[i]) - (a.stress[i] - s0[i])
                               - (b.stress[i] - s0[i])) < 1e-9 * 100.0, (law, n_eps, i)
                change = np.array(a.tangent) @ e1
                for r, i in enumerate(rows):
                    assert abs(change[r] - (a.stress[i] - s0[i])) < 1e-9 * 100.0

    def test_the_modulus_of_the_extrapolated_average(self):
        s0 = (-150.0, -260.0, -150.0, 0.0)
        eps = (2e-5, -1e-4, 2e-5, 0.0)
        for last in ((0.0, 0.0, 0.0, 0.0), (-2.0, -30.0, -2.0, 0.0)):
            got = CLAY.increment(s0, (110.0,) + last, eps)
            sm = [a + 0.5 * b for a, b in zip(s0, last)]
            want = _d(CLAY, sm, dcm.PRIMARY, 4) @ np.array(eps)
            assert got.region == "loading"
            assert np.max(np.abs(np.array(got.stress) - np.array(s0) - want)) < 1e-9 * 100.0
        # the first step of a point (no change kept) takes the modulus of its start
        short = CLAY.increment(s0, (110.0,), eps)
        assert short.stress == CLAY.increment(s0, (110.0, 0.0, 0.0, 0.0, 0.0), eps).stress

    def test_the_branch_at_the_average(self):
        s0 = (-150.0, -260.0, -150.0, 0.0)
        q0 = dcm.deviator(s0)
        eps = (2e-5, -1e-4, 2e-5, 0.0)
        eur = _d(CLAY, s0, dcm.UNLOAD, 4)
        # on its largest q, a previous step that lowered q: unloading, Eur at sigma_m
        down = (0.0, 20.0, 0.0, 0.0)
        got = CLAY.increment(s0, (q0,) + down, eps)
        sm = [a + 0.5 * b for a, b in zip(s0, down)]
        assert got.region == "unloading"
        assert np.allclose(np.array(got.stress) - s0, _d(CLAY, sm, dcm.UNLOAD, 4) @ eps, atol=1e-9)
        # one that raised it: primary loading, Et < Eur
        up = CLAY.increment(s0, (q0, 0.0, -20.0, 0.0, 0.0), eps)
        assert up.region == "loading" and abs(up.stress[1] - s0[1]) < abs((eur @ eps)[1])
        # below its largest q, unloading-reloading whatever it did before
        assert CLAY.increment(s0, (q0 + 50.0, 0.0, -20.0, 0.0, 0.0), eps).region == "unloading"

    def test_the_state(self):
        s0 = (-150.0, -260.0, -150.0, 0.0)
        got = CLAY.increment(s0, (100.0, 0.0, 0.0, 0.0, 0.0), (2e-5, -1e-4, 2e-5, 0.0))
        assert got.state[0] == max(100.0, dcm.deviator(got.stress))
        assert np.allclose(got.state[1:], np.array(got.stress) - s0, atol=1e-12)
        assert DuncanChang.n_state == 5
        # the exact update keeps the same state, the change of its step
        exact = CLAY.integrate(s0, (100.0,), (2e-5, -1e-4, 2e-5, 0.0))
        assert len(exact.state) == 5
        assert np.allclose(exact.state[1:], np.array(exact.stress) - s0, atol=1e-12)


class TestInTheSolver:

    def test_the_model_footing_goes_to_the_end(self):
        c = footings.case("064-zapata-modelo-arena-duncan-chang")
        model, _body = footings.model_064(c, 1, 1)
        out = list(analysis.stages(model))
        assert len(out) == len(model.stages) == 9
        for o in out[1:]:
            assert max(it for _n, it, _r in o.history) == 1, o.history


def _axial(law, legs, steps):
    t = lab.Test("axisymmetric", -S3,
                 tuple(lab.Leg((lab.STRESS, -S3), (lab.STRESS, -(S3 + q)), steps) for q in legs))
    out = lab.point_test(law, t)
    return [-out[(k + 1) * steps].strain[1] for k in range(len(legs))]


class TestTheOrder:

    def test_second_order_on_primary_loading(self):
        q = 6.65 * 98.0665
        ei = DENSE.k * DENSE.pa * (S3 / DENSE.pa) ** DENSE.n
        exact = q / (ei * (1.0 - DENSE.rf * q / dcm.strength(DENSE, S3)))
        errors = [_axial(DENSE, [q], n)[0] / exact - 1.0 for n in (10, 20, 40)]
        for a, b in zip(errors, errors[1:]):
            assert 3.6 < a / b < 4.4, errors

    def test_first_order_at_a_reload_past_the_largest(self):
        # the error times n stays of the order of 0.1 to 1 and does not fall
        # (where the crossing lands in its step moves it): first order
        q3 = 400.0
        ei = DENSE.k * DENSE.pa * (S3 / DENSE.pa) ** DENSE.n
        exact = q3 / (ei * (1.0 - DENSE.rf * q3 / dcm.strength(DENSE, S3)))
        scaled = [abs(_axial(DENSE, [300.0, 50.0, q3], n)[2] / exact - 1.0) * n
                  for n in (200, 400, 800, 1600)]
        assert max(scaled) < 1.0 and min(scaled) > 0.1 and scaled[-1] > 0.1, scaled
