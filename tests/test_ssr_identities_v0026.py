# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.26 (spec 009, T6; RF-6, D8, D11, D12) — the identities of the strength
reduction in the engine, on a coarse slope with its weight loaded from zero
(_slope.py, 130 T6, Mohr-Coulomb associated, phi = 20 degrees, c / (gamma H)
= 0.05) and on the flexible footing of case 008 (coarse mesh, 532 T6,
Tresca, 0.9 (2 + pi) c, weightless).

Each identity compares two searches. Both bracket the critical factor F* of
their discrete problem, [lo, hi] with hi - lo <= the tolerance (0.01), so
an identity F*_b = k F*_a holds when [k lo_a, k hi_a] and [lo_b, hi_b]
overlap; a factor that rises does when lo_b > hi_a.

Invariants protected (spec 009, "Validación numérica", the identities):

* **scale**: with c / k and tan(phi) / k (and tan(psi) / k), the factor is
  F / k: a trial with F' of the scaled model is the trial with k F' of the
  first (Griffiths and Lane 1999, Eqs. 4-5); on the slope and on the
  footing (c / 2 alone, Tresca);
* **similarity**: gamma, c and E times k give the same F (the stresses and
  the strengths scale together, the strains do not change);
* **Mohr-Coulomb associated = Drucker-Prager with the plane-strain match**
  (de Souza Neto et al. 2008, Eq. 6.124; Drucker and Prager 1952, Eq. 10:
  the same collapse load in plane strain with associated flow), with the
  match made again on the reduced angles (D8); on both;
* **the weight in 1, 10 or 20 increments**, the same F with associated flow
  (Griffiths and Lane 1999, p. 390 and Fig. 3: the collapse load does not
  depend on the path);
* **marks and areas** (D11, D12): the far ends of the slope (x < 4 or x >
  40 m) are out of the mechanism (between the trial with F = 1 and the
  critical one they move less than 5 % of the largest move, which is on
  the face); a material there not marked, or elastic, or left out of an
  area of search (its elements on an elastic copy), does not move F; the
  same on the face of the slope raises it, and the face left out of the
  area is the face of an elastic material;
* **Rust = the reference**: the same trials, with the same answers, and
  the fields of the converged ones the same within rounding;
* **every trial from the state kept**: each row of a run is the trial
  computed alone from the state at the end of the stage before.

Mutations (v0.0.26, by hand on strength_reduction.py): a material not
marked reduced as well; the elastic copy with the plastic law; each trial
from the state the trial before left, not from the one kept. Each one makes
a test fail.
"""
from __future__ import annotations

import math

import numpy as np

import _footing as ft
import _slope as sl
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.drucker_prager import DruckerPrager
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb

SETTINGS = sr.Settings(tolerance=0.01)
GRID = sl.mesh()
CENTRES = [sl.centroid(GRID, e) for e in range(len(GRID.elements))]
FAR = tuple(x < 4.0 or x > 40.0 for x, _ in CENTRES)
FACE = tuple(12.0 < x < 32.0 and y > sl.surface(x) - 4.0 for x, y in CENTRES)
FOOTING_MESH = ft.mesh_for(30.0, 30.0, 0.5, 1.5 ** 0.5)
FOOTING = dict(tolerance=1e-7, max_iterations=50, steps=20, max_cuts=4)


def _interval(model, variant=RUST, **kw):
    result = sr.run(model, 0, SETTINGS, variant=variant, **kw).result
    assert result.reason == sr.FOUND, result.reason
    return result.interval


def _same(a, b, k=1.0):
    """[k lo_a, k hi_a] and [lo_b, hi_b] overlap: the same F*, times k."""
    assert max(k * a[0], b[0]) <= min(k * a[1], b[1]), (a, b, k)


def _rises(a, b):
    assert b[0] > a[1], (a, b)


def _slope_law(law, gamma=sl.GAMMA):
    return sl.model(GRID, (em.Material(law, gamma),))


def _two(other, where):
    return sl.model(GRID, (em.Material(sl.ASSOCIATED, sl.GAMMA), em.Material(other, sl.GAMMA)),
                    tuple(1 if w else 0 for w in where))


BASE = None


def _base():
    global BASE
    if BASE is None:
        BASE = _interval(sl.model(GRID))
    return BASE


class TestScaleAndSimilarity:
    def test_scale_on_the_slope(self):
        k = 2.0
        t = math.atan(math.tan(sl.PHI) / k)
        _same(_base(), _interval(_slope_law(MohrCoulomb(sl.E, sl.NU, sl.C / k, t, t))), 1 / k)

    def test_scale_on_the_footing(self):
        a = _interval(ft.flexible(FOOTING_MESH, [0.9 * ft.P_LIM], FOOTING))
        b = _interval(ft.flexible(FOOTING_MESH, [0.9 * ft.P_LIM], FOOTING,
                                  ft.TRESCA.replace(cohesion=ft.C / 2)))
        _same(a, b, 0.5)
        assert 1.0 < a[0] < 1.2                    # the footing at 0.9 of its limit

    def test_similarity(self):
        k = 3.0
        _same(_base(), _interval(_slope_law(MohrCoulomb(k * sl.E, sl.NU, k * sl.C, sl.PHI,
                                                        sl.PHI), k * sl.GAMMA)))


class TestDruckerPragerMatched:
    def test_on_the_slope(self):
        _same(_base(), _interval(_slope_law(DruckerPrager(sl.E, sl.NU, sl.C, sl.PHI, sl.PHI))))

    def test_on_the_footing(self):
        a = _interval(ft.flexible(FOOTING_MESH, [0.9 * ft.P_LIM], FOOTING))
        b = _interval(ft.flexible(FOOTING_MESH, [0.9 * ft.P_LIM], FOOTING,
                                  DruckerPrager(ft.E, ft.NU, ft.C, 0.0, 0.0)))
        _same(a, b)


class TestTheWeight:
    def test_in_one_or_twenty_increments(self):
        for steps in (1, 20):
            _same(_base(), _interval(sl.model(GRID, settings=dict(sl.SETTINGS, steps=steps))))


class TestMarksAndAreas:
    def test_the_far_ends_are_out_of_the_mechanism(self):
        model = sl.model(GRID)
        one = sr.trial(model, 0, None, 1.0, variant=RUST).outcome
        critical = sr.trial(model, 0, None, _base()[0], variant=RUST).outcome
        moved = [math.hypot(critical.displacement[2 * n] - one.displacement[2 * n],
                            critical.displacement[2 * n + 1] - one.displacement[2 * n + 1])
                 for n in range(len(GRID.nodes))]
        far = {n for e, f in enumerate(FAR) if f for n in GRID.elements[e]}
        face = {n for e, f in enumerate(FACE) if f for n in GRID.elements[e]}
        assert max(moved[n] for n in far) < 0.05 * max(moved)
        assert max(moved[n] for n in face) == max(moved)
        assert sum(FAR) > 20 and sum(FACE) > 20

    def test_not_marked(self):
        _same(_base(), _interval(_two(sl.ASSOCIATED, FAR), reduce=(True, False)))
        _rises(_base(), _interval(_two(sl.ASSOCIATED, FACE), reduce=(True, False)))

    def test_elastic(self):
        _same(_base(), _interval(_two(Elastic(sl.E, sl.NU), FAR)))
        _rises(_base(), _interval(_two(Elastic(sl.E, sl.NU), FACE)))

    def test_an_area_of_search(self):
        model = sl.model(GRID)
        _same(_base(), _interval(model, elastic=FAR))
        left_out = _interval(model, elastic=FACE)
        _rises(_base(), left_out)
        # the elements left out are elastic: as if their material were
        _same(_interval(_two(Elastic(sl.E, sl.NU), FACE)), left_out)


class TestRustAndTheReference:
    def test_the_same_trials(self):
        model = sl.model(GRID, settings=dict(sl.SETTINGS, steps=5))
        rust = sr.run(model, 0, SETTINGS, variant=RUST).result
        ref = sr.run(model, 0, SETTINGS, variant=solver.REFERENCE).result
        assert [(t.factor, t.converged) for t in rust.trials] == [
            (t.factor, t.converged) for t in ref.trials]
        assert rust.factor == ref.factor and rust.interval == ref.interval
        assert any(not t.converged for t in rust.trials)
        scale = max(abs(u) for u in rust.trials[0].payload.outcome.displacement)
        for a, b in zip(rust.trials, ref.trials):
            if a.converged:
                assert np.allclose(a.payload.outcome.displacement,
                                   b.payload.outcome.displacement, rtol=1e-7,
                                   atol=1e-9 * scale)


class TestEveryTrialFromTheStateKept:
    def test_each_row_is_the_trial_alone(self):
        model = ft.flexible(FOOTING_MESH, [0.9 * ft.P_LIM] * 2, FOOTING)
        before = analysis.stage_from(model, 0, None, RUST)
        run = sr.run(model, 1, sr.Settings(tolerance=0.05), variant=RUST, before=before)
        assert len(run.result.trials) >= 4
        for t in run.result.trials:
            assert t.payload.row == sr.trial(model, 1, before, t.factor, variant=RUST).row
