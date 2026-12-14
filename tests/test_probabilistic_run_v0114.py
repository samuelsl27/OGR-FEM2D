# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.114 (spec 027, T2-T4; D5-D8, D10-D13, D16, D18) — the probabilistic
analysis computed (``results/probabilistic.py``), in ``calculate`` and in
``/statistics``.

The models: the tunnel of tests/_models.py (elastic, 0.2 s a sample) with
the constant field 30 / 15 / 10 MPa; the strip of the SSR's tests (Tresca, c
= 21.6 kPa, q = 0.9 of Prandtl's load, the search with a tolerance of 0.05).

Invariants protected:

* **a sample at the means is the base, bit for bit** (the identity of the
  zero deviation: a plan given to the run, as the rules refuse sigma = 0):
  every mean is the base's value and every deviation 0;
* **the processes and the seed** (D13): with 1 and with 3 processes, the
  same statistics bit for bit; the same seed, the same; another, others;
* **the point estimates of a linear output**: the mean is the base (to
  rounding) and the deviation that of T08's Eq. 2 on the samples' values;
* **the samples that fail** (D6): an invalid one (nu over 0.5) counted with
  its reason and out of the statistics; with the point estimates, a stage
  that lacks a point has none;
* **the strength reduction of every sample** and the two probabilities of
  failure (D10): the normal is Phi((u - mean)/std) (P06's mean 1.03 and
  deviation 0.1095 give 39.2 %, not its 35.21 %), the fraction counts the
  samples without a trial that converged as failures;
* **the sensitivity** (D11): in elasticity the displacement is
  proportional to 1/E, exactly; with Tresca, the factor is proportional to
  c to the tolerance of the search; the crossing of u;
* **a stop** leaves the base written and valid and ``/statistics``
  cancelled;
* **``/statistics`` read back** as written: the rows of the samples, the
  arrays of a stage (the mean of the corners is the mean of the samples'),
  the variables with their means; a file without it reads as before.

Mutations (v0.0.114, on probabilistic.py, by a script): the samples added in
the order they end; the population divisor for Monte Carlo; the
none-converged not counted as a failure; the deviation of the point
estimates with n - 1. Each one makes a test fail (the second, since the
test of the deviation with n - 1).
"""
from __future__ import annotations

import math
import tempfile
from dataclasses import replace
from pathlib import Path

import _models
import numpy as np

from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.model import model as md
from ogr_fem2d.model import ogr_file, statistics as st, translate
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import probabilistic as pr
from ogr_fem2d.results import store

RV = md.RandomVariable
S1 = RV(md.VARIABLE_FIELD, "", "sigma_1", std_dev=5000.0, rel_min=10000.0, rel_max=10000.0)
S3 = RV(md.VARIABLE_FIELD, "", "sigma_3", std_dev=2000.0, rel_min=4000.0, rel_max=4000.0)
_CACHE: dict = {}


def _tunnel(**stats) -> md.Model:
    if "tunnel" not in _CACHE:
        _CACHE["tunnel"] = translate.mesh(replace(
            _models.tunnel(), field=md.ConstantField(30000.0, 15000.0, 10000.0, 0.0)))
    return replace(_CACHE["tunnel"], statistics=md.Statistics(True, **stats))


def _strip(**stats) -> md.Model:
    if "strip" not in _CACHE:
        m = _models.strip()
        m = replace(m, mesh_settings=replace(m.mesh_settings, boundary_nodes=20))
        m = replace(m, materials=(replace(m.materials[0], law=md.MOHR_COULOMB, cohesion=21.6,
                                          phi=0.0),),
                    ssr=md.SsrSettings(active=True, tolerance=0.05),
                    solver=replace(m.solver, cpu_percent=1))
        _CACHE["strip"] = translate.mesh(m)
    return replace(_CACHE["strip"], statistics=md.Statistics(True, **stats))


def _calculated(m, d, **kw):
    path = Path(d) / "modelo.ogrfem2d"
    ogr_file.write(m, path)
    return path, calc.calculate(m, path, RUST, **kw)


def _same(a: pr.StageMoments, b: pr.StageMoments) -> bool:
    for place in ("points", "corners", "nodes", "tensors"):
        x, y = getattr(a, place), getattr(b, place)
        if x.keys() != y.keys():
            return False
        for q in x:
            if not (np.array_equal(x[q].mean, y[q].mean, equal_nan=True)
                    and np.array_equal(x[q].m2, y[q].m2, equal_nan=True)):
                return False
    return True


class TestAtTheMeans:
    def test_every_sample_is_the_base_bit_for_bit(self):
        m = _tunnel(variables=(S1, S3))
        p = st.Plan(md.LATIN_HYPERCUBE, (S1, S3), (30000.0, 15000.0),
                    np.array([[30000.0, 15000.0]] * 3), st.SAMPLE, 1, None)
        r = pr.run(m, RUST, plan=p)
        assert [s.status for s in r.samples] == [pr.COMPLETE] * 3
        with tempfile.TemporaryDirectory() as d:
            _, done = _calculated(replace(m, statistics=md.Statistics()), d)
            base = store.read(done.path)
            from ogr_fem2d.results.queries import View
            want = pr.stage_values(View(base, 0))
        sm = r.stages[0]
        assert sm.n == 3
        for q, mo in sm.points.items():
            finite = np.isfinite(want.points[q])          # an elastic point has no strength factor
            assert np.array_equal(mo.mean[finite], want.points[q][finite]), q
            assert not finite.any() or np.max(mo.std(st.SAMPLE)[finite]) == 0.0, q
        for q, mo in sm.corners.items():
            finite = np.isfinite(want.corners[q])
            assert np.array_equal(mo.mean[finite], want.corners[q][finite]), q
        assert np.array_equal(sm.nodes["u"].mean, want.nodes["u"])
        assert np.array_equal(sm.tensors["stress"].mean, want.tensors["stress"], equal_nan=True)


class TestTheProcessesAndTheSeed:
    def test_one_and_three_processes_the_same_bits(self):
        m = _tunnel(method=md.LATIN_HYPERCUBE, samples=5, seed=3, variables=(S1, S3))
        one, three = pr.run(m, RUST, 1), pr.run(m, RUST, 3)
        assert three.workers == 3 and one.workers == 1
        assert _same(one.stages[0], three.stages[0])
        assert [s.index for s in three.samples] == list(range(5))

    def test_the_seed(self):
        m = _tunnel(method=md.MONTE_CARLO, samples=3, seed=3, variables=(S1,))
        a, b = pr.run(m, RUST), pr.run(m, RUST)
        assert _same(a.stages[0], b.stages[0])
        c = pr.run(replace(m, statistics=replace(m.statistics, seed=4)), RUST)
        assert not _same(a.stages[0], c.stages[0])


class TestThePointEstimates:
    def test_a_linear_output(self):
        m = _tunnel(method=md.POINT_ESTIMATE, variables=(S1, S3))
        with tempfile.TemporaryDirectory() as d:
            _, done = _calculated(m, d)
            assert done.statistics_status == store.COMPLETE
            r = store.read(done.path)
            sd = r.statistics()
            base = -r.field(0, "stress")[:, 1]                  # sigma_yy, the user's sign
            mean = r.statistic(0, "points/sigma_yy/mean")
            std = r.statistic(0, "points/sigma_yy/std")
        live = ~np.isnan(base)
        assert np.max(np.abs(mean[live] - base[live])) <= 1e-9 * np.max(np.abs(base[live]))
        assert sd.attrs["deviation"] == st.POPULATION and sd.stages[0][:2] == (4, True)
        p = pr.run(m, RUST)
        values = np.array([s.stages[0].points["sigma_yy"] for s in _samples(m)])
        _, want = st.point_moments(values)
        assert np.nanmax(np.abs(std - want)) <= 1e-9 * np.nanmax(want)
        assert np.array_equal(p.stages[0].points["sigma_yy"].std(st.POPULATION), std,
                              equal_nan=True)


class TestTheSampleDeviation:
    def test_with_n_minus_one(self):
        m = _tunnel(method=md.LATIN_HYPERCUBE, samples=3, seed=2, variables=(S1, S3))
        r = pr.run(m, RUST)
        values = np.array([x.stages[0].points["sigma_1"] for x in _samples(m)])
        got = r.stages[0].points["sigma_1"].std(st.SAMPLE)
        want = values.std(axis=0, ddof=1)
        live = np.isfinite(want)
        assert np.max(np.abs(got[live] - want[live])) <= 1e-9 * np.max(want[live])
        mean = r.stages[0].points["sigma_1"].mean
        assert np.max(np.abs(mean[live] - values.mean(axis=0)[live])) <= 1e-9 * np.max(
            np.abs(mean[live]))


def _samples(m):
    p = st.plan(m)
    return [pr.sample(i, st.with_values(m, p.variables, row), RUST)
            for i, row in enumerate(p.values)]


class TestTheSamplesThatFail:
    def test_an_invalid_one_counted_and_out(self):
        nu = RV("material", "rock", "nu", "uniform", rel_min=0.1, rel_max=0.4)
        m = _tunnel(method=md.LATIN_HYPERCUBE, samples=6, seed=1, variables=(nu,))
        r = pr.run(m, RUST)
        bad = [s for s in r.samples if s.status == pr.INVALID]
        good = [s for s in r.samples if s.status == pr.COMPLETE]
        assert bad and good and len(bad) + len(good) == 6
        assert all("nu" in s.reason for s in bad)
        assert r.stages[0].n == len(good)
        attrs, rows, stages = pr.written(m, r)
        assert rows["status"].count(pr.INVALID) == len(bad) and stages[0][:2] == (len(good), True)

    def test_the_point_estimates_without_a_point_give_nothing(self):
        m = _tunnel(method=md.POINT_ESTIMATE, variables=(S1,))
        nu = RV("material", "rock", "nu", std_dev=0.2)
        p = st.Plan(md.POINT_ESTIMATE, (nu,), (0.2,), np.array([[0.0], [0.6]]), st.POPULATION,
                    None, None)
        r = pr.run(m, RUST, plan=p)
        assert [s.status for s in r.samples] == [pr.COMPLETE, pr.INVALID]
        _, _, stages = pr.written(m, r)
        assert stages[0] == (1, False, {})

    def test_refused_before_anything_is_written(self):
        nu = RV("material", "rock", "nu", std_dev=0.35, rel_min=0.1, rel_max=0.1)
        m = _tunnel(method=md.POINT_ESTIMATE, variables=(nu,))
        with tempfile.TemporaryDirectory() as d:
            try:
                _calculated(m, d)
            except md.ModelError as err:
                assert "point 2" in str(err) and err.problems[0].rule == "statistics"
                assert not (Path(d) / "modelo.h5").exists()
            else:
                raise AssertionError("accepted")


class TestTheFailure:
    def test_the_normal(self):
        assert math.isclose(pr.pf_normal(1.03, 0.1095), 0.3920528, abs_tol=1e-7)
        assert math.isclose(pr.pf_normal(1.0, 0.2), 0.5)
        assert math.isclose(pr.pf_normal(1.5, 0.25, 1.2), 0.5 * math.erfc(1.2 / math.sqrt(2)))
        assert pr.pf_normal(0.9, 0.0) == 1.0 and pr.pf_normal(1.1, 0.0) == 0.0
        assert pr.pf_normal(None, 0.1) is None

    def test_the_fraction(self):
        f = [0.8, 1.2, None, None, 1.0]
        why = ["found", "found", pr.NONE_CONVERGED, "not done", "found"]
        assert pr.pf_fraction(f, why) == 2 / 4
        assert pr.pf_fraction(f, why, 1.25) == 4 / 4
        assert pr.pf_fraction([None], ["not done"]) is None

    def test_the_factor_of_every_sample(self):
        c = RV("material", "soil", "cohesion", std_dev=3.0, rel_min=6.0, rel_max=6.0)
        m = _strip(method=md.LATIN_HYPERCUBE, samples=4, seed=1, variables=(c,))
        r = pr.run(m, RUST)
        f = [s.factor for s in r.samples]
        assert all(x is not None and x > 0.5 for x in f) and len(set(f)) > 1
        assert all(s.factor_reason == "found" for s in r.samples)
        cs = [row[0] for row in r.plan.values]
        k = [x / y for x, y in zip(f, cs)]
        assert max(k) / min(k) < 1.0 + 0.05 / min(f) + 0.02         # F ~ c (Tresca), D11


class TestTheSensitivity:
    def test_the_displacement_is_one_over_e(self):
        e = RV("material", "rock", "E", rel_min=5.0e6, rel_max=5.0e6)
        m = _tunnel(method=md.SENSITIVITY, points=4, variables=(e,))
        r = pr.run(m, RUST)
        es = r.plan.values[:, 0]
        prod = [s.stages[0].largest * x for s, x in zip(r.samples, es)]
        assert max(prod) - min(prod) <= 1e-9 * max(prod)
        assert es.tolist() == [5.0e6, 5.0e6 + 1.0e7 / 3, 5.0e6 + 2.0e7 / 3, 1.5e7]

    def test_the_crossing(self):
        assert pr.crossings([1, 2, 3], [0.8, 1.2, 1.4]) == [1.5]
        assert pr.crossings([1, 2, 3], [0.8, 1.0, 1.4]) == [2.0]
        assert pr.crossings([1, 2], [1.1, 1.4]) == []
        assert pr.crossings([1, 2, 3], [0.8, None, 1.2]) == [2.0]
        assert pr.crossings([1, 2], [0.5, 1.5], 1.25) == [1.75]


class TestTheCalculation:
    def test_written_and_read(self):
        m = _tunnel(method=md.LATIN_HYPERCUBE, samples=3, seed=5, variables=(S1, S3))
        heard = []
        with tempfile.TemporaryDirectory() as d:
            path, done = _calculated(m, d, progress=heard.append)
            assert done.status == store.COMPLETE and done.statistics_status == store.COMPLETE
            o = calc.open_results(path, m)
            assert o.status == calc.VALID
            r = o.results
            sd = r.statistics()
            got = r.statistic(0, "corners/sigma_1/mean")
            yp = r.statistic(0, "yield/points")
        assert sd.attrs["method"] == md.LATIN_HYPERCUBE and sd.attrs["samples"] == 3
        assert sd.attrs["seed"] == 5 and sd.attrs["status"] == store.COMPLETE
        assert [v["mean"] for v in sd.attrs["variables"]] == [30000.0, 15000.0]
        assert sd.rows["status"] == [pr.COMPLETE] * 3 and sd.rows["values"].shape == (3, 2)
        assert np.array_equal(sd.rows["values"], st.plan(m).values)
        p = pr.run(m, RUST)
        assert np.array_equal(got, p.stages[0].corners["sigma_1"].mean, equal_nan=True)
        assert np.nanmax(yp) == 0.0
        events = [h.event for h in heard]
        assert events.count(calc.SAMPLE) == 3 and calc.STATISTICS_STARTED in events
        start = next(h for h in heard if h.event == calc.STATISTICS_STARTED)
        assert start.samples == 3 and start.seconds > 0.0

    def test_a_stop_leaves_the_base(self):
        m = _tunnel(method=md.LATIN_HYPERCUBE, samples=4, seed=5, variables=(S1,))
        m = replace(m, solver=replace(m.solver, cpu_percent=1))       # in this process
        heard = []
        stop = lambda: any(h.event == calc.SAMPLE for h in heard)
        with tempfile.TemporaryDirectory() as d:
            path, done = _calculated(m, d, progress=heard.append, should_stop=stop)
            assert done.status == store.COMPLETE
            assert done.statistics_status == store.CANCELLED and "stopped" in done.statistics_reason
            o = calc.open_results(path, m)
            sd = o.results.statistics()
        assert sd.attrs["status"] == store.CANCELLED and len(sd.rows["status"]) == 1

    def test_an_incomplete_calculation_says_its_file(self):
        """v0.0.118: ``Calculated.path`` was None in an incomplete calculation
        (calculate's ``path`` overwritten by the regularized path of the stage
        that failed), found by the sensitivity of the strength reduction."""
        m = replace(_strip(), statistics=md.Statistics())
        m = replace(m, materials=(replace(m.materials[0], cohesion=10.0),),
                    ssr=md.SsrSettings())                  # q well above the collapse load
        with tempfile.TemporaryDirectory() as d:
            path, done = _calculated(m, d)
            assert done.status == store.INCOMPLETE
            assert done.path == calc.results_path(path) and done.path.exists()

    def test_without_it_none(self):
        with tempfile.TemporaryDirectory() as d:
            _, done = _calculated(replace(_tunnel(), statistics=md.Statistics()), d)
            assert done.statistics_status == "" and store.read(done.path).statistics() is None
