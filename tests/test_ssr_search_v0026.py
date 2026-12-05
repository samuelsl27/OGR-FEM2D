# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.26 (spec 009, T2; D1, D2, D18; RF-1, RF-2, RF-4) — the search of the
critical factor and the sweep, ``engine/strength_reduction.py``, over
oracles whose answer is known: a trial converges when F < F*.

The algorithm is D1's (Farnsworth 2015, p. 14); its bisection rests on the
monotony of Sysala et al. (2021), Lemma 3.1 (read on the page, p. 6 of the
arXiv copy). The sequences below are written by hand from D1, not taken
from the module.

Invariants protected:

* **the search of D1**: up by the step while it converges, down to the half
  while it does not, bisection until the interval is at most the tolerance;
  the critical factor is the largest that converged; the interval and the
  reason (found, upper bound, none converged, trials exhausted);
* **the sweep of D2**: every factor from the estimate to the final one; the
  critical, the largest that converged before the first that did not;
* **every setting moves the sequence** (rule 7);
* **several processes (D18)**: with widths 1 to 16 and random thresholds,
  the trials, the factor, the interval and the reason are those of width 1;
  no batch is larger than the width; the batches go down with the width;
* settings that cannot be used, and an oracle that does not answer every
  factor, are refused by name.

Mutations (v0.0.26, by hand on strength_reduction.py): the critical as the
smallest that did not converge; the stop with < instead of <=; the way down
by a fixed step; the limit of trials not looked at; a batch larger than the
width; a trial off the path in the table. Each one makes a test fail.
"""
from __future__ import annotations

import random

from ogr_fem2d.engine import strength_reduction as sr


class Threshold:
    """F converges when F < F*; it keeps every batch it was asked."""

    def __init__(self, critical):
        self.critical, self.batches = critical, []

    def __call__(self, factors):
        self.batches.append(list(factors))
        return [f < self.critical for f in factors]


def _factors(result):
    return [(t.factor, t.converged) for t in result.trials]


class TestTheSearch:
    def test_up_then_bisection(self):
        r = sr.search(Threshold(1.37))
        assert _factors(r) == [(1.0, True), (1.5, False), (1.25, True), (1.375, False),
                               (1.3125, True), (1.34375, True), (1.359375, True),
                               (1.3671875, True)]
        assert (r.factor, r.interval, r.reason) == (1.3671875, (1.3671875, 1.375), sr.FOUND)
        assert r.computed == 8 and r.batches == 8 and r.discarded == 0

    def test_down_below_one(self):
        r = sr.search(Threshold(0.3))
        assert _factors(r) == [(1.0, False), (0.5, False), (0.25, True), (0.375, False),
                               (0.3125, False), (0.28125, True), (0.296875, True),
                               (0.3046875, False)]
        assert (r.factor, r.interval, r.reason) == (0.296875, (0.296875, 0.3046875), sr.FOUND)

    def test_the_stop_is_at_most_the_tolerance(self):
        # 1.0 and 1.5, then 1.25, 1.125, 1.0625, 1.03125, 1.015625, 1.0078125: the last
        # interval is 1/128 <= 0.01; with tolerance 1/64 it stops one before, at exactly 1/64
        r = sr.search(Threshold(1.0001), sr.Settings(tolerance=1.0 / 64.0))
        assert r.interval == (1.0, 1.015625) and r.reason == sr.FOUND

    def test_every_trial_converges_up_to_f_max(self):
        r = sr.search(Threshold(10.0), sr.Settings(f_max=3.0))
        assert _factors(r) == [(1.0, True), (1.5, True), (2.0, True), (2.5, True), (3.0, True)]
        assert (r.factor, r.interval, r.reason) == (3.0, (3.0, None), sr.UPPER_BOUND)
        r = sr.search(Threshold(10.0), sr.Settings(f_max=2.2))
        assert [t.factor for t in r.trials][-1] == 2.2 and r.reason == sr.UPPER_BOUND

    def test_no_trial_converges_down_to_f_min(self):
        r = sr.search(Threshold(0.001))
        assert [t.factor for t in r.trials] == [1.0, 0.5, 0.25, 0.125, 0.0625, 0.03125,
                                                0.015625, 0.01]
        assert (r.factor, r.interval, r.reason) == (None, (None, 0.01), sr.NONE_CONVERGED)

    def test_the_trials_run_out(self):
        r = sr.search(Threshold(1.37), sr.Settings(max_trials=3))
        assert _factors(r) == [(1.0, True), (1.5, False), (1.25, True)]
        assert (r.factor, r.interval, r.reason) == (1.25, (1.25, 1.5), sr.TRIALS_EXHAUSTED)
        # the default limit, 40, before 100 by steps of 0.5
        r = sr.search(Threshold(1000.0))
        assert len(r.trials) == 40 and r.reason == sr.TRIALS_EXHAUSTED and r.factor == 20.5

    def test_the_answer_may_carry_the_trial(self):
        r = sr.search(lambda fs: [sr.Answer(f < 1.2, {"F": f}) for f in fs])
        assert all(t.payload == {"F": t.factor} for t in r.trials)


class TestTheSweep:
    def test_every_factor_and_the_critical(self):
        st = sr.Settings(mode=sr.SWEEP, initial=1.0, step=0.25, final=2.0)
        r = sr.sweep(Threshold(1.6), st)
        assert _factors(r) == [(1.0, True), (1.25, True), (1.5, True), (1.75, False), (2.0, False)]
        assert (r.factor, r.interval, r.reason) == (1.5, (1.5, 1.75), sr.FOUND)
        assert sr.run_mode(Threshold(1.6), st) == r

    def test_the_largest_before_the_first_that_did_not(self):
        st = sr.Settings(mode=sr.SWEEP, initial=0.5, step=0.5, final=2.5)
        answers = {0.5: True, 1.0: True, 1.5: False, 2.0: True, 2.5: False}
        r = sr.sweep(lambda fs: [answers[f] for f in fs], st)
        assert (r.factor, r.interval, r.reason) == (1.0, (1.0, 1.5), sr.FOUND)

    def test_the_ends(self):
        st = sr.Settings(mode=sr.SWEEP, initial=1.0, step=0.5, final=2.0)
        assert sr.sweep(Threshold(9.0), st).reason == sr.UPPER_BOUND
        none = sr.sweep(Threshold(0.5), st)
        assert (none.factor, none.reason) == (None, sr.NONE_CONVERGED)
        cut = sr.sweep(Threshold(9.0), sr.Settings(mode=sr.SWEEP, final=3.0, max_trials=2))
        assert [t.factor for t in cut.trials] == [1.0, 1.5] and cut.reason == sr.TRIALS_EXHAUSTED

    def test_the_factors_are_not_added_up(self):
        st = sr.Settings(mode=sr.SWEEP, initial=0.1, step=0.1, final=1.0)
        assert sr.sweep_factors(st) == [0.1 + k * 0.1 for k in range(10)]


class TestEverySettingMovesIt:
    def test_rule_7(self):
        base = _factors(sr.search(Threshold(1.37)))
        for changes in ({"initial": 1.2}, {"step": 0.25}, {"tolerance": 0.05},
                        {"max_trials": 5}):
            assert _factors(sr.search(Threshold(1.37), sr.Settings(**changes))) != base, changes
        assert _factors(sr.search(Threshold(9.0), sr.Settings(f_max=2.0))) != \
            _factors(sr.search(Threshold(9.0), sr.Settings(f_max=3.0)))
        assert _factors(sr.search(Threshold(0.001), sr.Settings(f_min=0.1))) != \
            _factors(sr.search(Threshold(0.001)))
        sweep = sr.Settings(mode=sr.SWEEP, final=3.0)
        assert _factors(sr.run_mode(Threshold(1.37), sweep)) != base
        assert len(sr.sweep(Threshold(1.37), sweep).trials) == 5
        assert len(sr.sweep(Threshold(1.37), sr.Settings(mode=sr.SWEEP, final=2.0)).trials) == 3


class TestSeveralProcesses:
    def test_the_same_result_with_any_width(self):
        rng = random.Random(20261205)
        thresholds = [rng.uniform(0.005, 120.0) for _ in range(30)] + \
            [rng.uniform(0.8, 2.5) for _ in range(30)] + [1.0, 1.5, 0.5, 0.01, 100.0]
        for critical in thresholds:
            for st in (sr.Settings(), sr.Settings(tolerance=0.002), sr.Settings(max_trials=6)):
                one = sr.search(Threshold(critical), st)
                for width in range(1, 17):
                    oracle = Threshold(critical)
                    other = sr.search(oracle, st, width)
                    assert (other.trials, other.factor, other.interval, other.reason) == \
                        (one.trials, one.factor, one.interval, one.reason), (critical, width)
                    assert all(len(b) <= width for b in oracle.batches)
                    assert other.batches == len(oracle.batches)
                    assert other.computed == sum(len(b) for b in oracle.batches)

    def test_fewer_batches_with_more_processes(self):
        rounds = [sr.search(Threshold(1.37), sr.Settings(tolerance=0.002), w).batches
                  for w in (1, 3, 7, 15)]
        assert rounds[0] == 10 and rounds == sorted(rounds, reverse=True) and rounds[-1] <= 4, rounds

    def test_the_sweep_in_batches(self):
        st = sr.Settings(mode=sr.SWEEP, initial=0.5, step=0.1, final=2.0)
        one = sr.sweep(Threshold(1.33), st)
        for width in (2, 5, 16):
            oracle = Threshold(1.33)
            other = sr.sweep(oracle, st, width)
            assert other == sr.Result(one.factor, one.interval, one.reason, one.trials,
                                      one.computed, len(oracle.batches))
            assert all(len(b) <= width for b in oracle.batches)


class TestRefused:
    def test_settings_by_name(self):
        for changes, text in (({"mode": "random"}, "mode"), ({"f_min": 0.0}, "limits"),
                              ({"initial": 200.0}, "estimate"), ({"step": 0.0}, "step"),
                              ({"tolerance": -1.0}, "tolerance"), ({"max_trials": 0}, "trials"),
                              ({"mode": sr.SWEEP, "final": 0.5}, "sweep"),
                              ({"initial": float("nan")}, "finite")):
            try:
                sr.search(Threshold(1.0), sr.Settings(**changes))
            except ValueError as err:
                assert text in str(err), (changes, err)
            else:
                raise AssertionError(f"accepted {changes}")

    def test_a_width_and_an_oracle_that_do_not_fit(self):
        for bad in (0, 1.5):
            try:
                sr.search(Threshold(1.0), width=bad)
            except ValueError as err:
                assert "width" in str(err)
            else:
                raise AssertionError(f"accepted the width {bad!r}")
        try:
            sr.search(lambda fs: [True] * (len(fs) + 1))
        except ValueError as err:
            assert "answered" in str(err)
        else:
            raise AssertionError("an oracle with one answer too many was accepted")
