# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.120 (spec 027, ampliación, T12-T14; D27-D29, D33, D34) — the point
estimates with correlation, the weighted accumulators, the statistics of the
supports and the samples kept.

Invariants protected:

* **Rosenblueth's weights** (1975, Fig. 1 and Fig. 2, p. 3813): with two
  variables (1 +- rho)/4, the sign of rho at the corners of equal signs; with
  three and one rho, (1/8)(1 + s1 s2 rho12); they add up to 1; a linear output
  gets its mean and its variance with the covariance exactly;
* **the weighted accumulators** are Eq. 1 (10^-12) and, with every weight 1,
  the same bits as those without weights (v0.0.119's, copied here);
* **a point of weight 0** (rho = 1) is not calculated, and the count says so;
* **the point estimates with correlation in a run**: the deviation of a
  field is that of Eq. 1 with the weights over the samples calculated one by
  one;
* **the supports**: a tunnel lined and bolted gives, per stage, the mean
  and the deviation of N, V and M of every beam and of N of every bar, the
  largest N and the share at the limit of every bolt, the probabilities; the
  mean of the beams is that of the samples;
* **the samples kept**: one compressed file per sample, each the
  calculation of its model bit for bit; made again by the next calculation
  (gone without the option); out of the fingerprint; the file 24 and the 23.

Mutations (v0.0.120, by a script): the sign of rho in the weights swapped;
the weighted mean with w / W left out; the rows of weight 0 calculated.
Each one makes a test fail.
"""
from __future__ import annotations

import json
import math
import random
import tempfile
from dataclasses import replace
from pathlib import Path

import _format
import _models
import numpy as np

from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import fingerprint, ogr_file, stages, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.model import statistics as st
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import probabilistic as pr
from ogr_fem2d.results import store

RV = md.RandomVariable
S1 = RV("field", "", "sigma_1", std_dev=5000.0, rel_min=10000.0, rel_max=10000.0)
S3 = RV("field", "", "sigma_3", std_dev=2000.0, rel_min=4000.0, rel_max=4000.0)
_CACHE: dict = {}


def _tunnel(**stats) -> md.Model:
    if "t" not in _CACHE:
        _CACHE["t"] = translate.mesh(replace(
            _models.tunnel(), field=md.ConstantField(30000.0, 15000.0, 10000.0, 0.0)))
    return replace(_CACHE["t"], statistics=md.Statistics(True, **stats),
                   solver=replace(_CACHE["t"].solver, cpu_percent=1))


def _supported(**stats) -> md.Model:
    """The tunnel opened in stage 2, a concrete ring and eight bolts
    installed in it, all elastic."""
    if "s" not in _CACHE:
        m = _models.tunnel(stages=3)
        m = replace(m, assignments=(m.assignments[0],
                                    replace(m.assignments[1], excavated=(False, True, True))),
                    mesh_settings=replace(m.mesh_settings, nodes_per_element=6),
                    field=md.ConstantField(30000.0, 15000.0, 10000.0, 0.0))
        m = ed.add_liner_property(m, None, name="Hormigón", formulation=md.EULER_BERNOULLI,
                                  components=(md.LinerComponent(3.0e7, 0.2, 0.3),))
        m = ed.add_liner(m, "l1", md.Span("hole"), name="Anillo")
        m = stages.set_liner_stages(m, 0, "2")
        m = ed.add_bolt_property(m, None, name="Acero", kind=md.FULLY_BONDED, capacity=None,
                                 residual=None)
        m = ed.add_bolt_pattern(m, "b1", md.Span("hole"), 2.0 * math.pi / 8, 1.0, install="2")
        _CACHE["s"] = translate.mesh(m)
    return replace(_CACHE["s"], statistics=md.Statistics(True, **stats),
                   solver=replace(_CACHE["s"].solver, cpu_percent=1))


class _OldMoments:
    """The accumulator of v0.0.119, without weights, as it was."""

    def __init__(self):
        self.n, self.mean, self.m2 = 0, None, None

    def add(self, x):
        x = np.asarray(x, dtype=float)
        self.n += 1
        if self.mean is None:
            self.mean, self.m2 = x.copy(), np.zeros(x.shape)
            return
        delta = x - self.mean
        self.mean = self.mean + delta / self.n
        self.m2 = self.m2 + delta * (x - self.mean)


class TestTheWeights:
    def test_rosenblueths_figures(self):
        rho = -0.3
        w = np.array(st.point_weights(2, [(0, 1, rho)])) / 4.0
        # the order of point_estimates: (-,-), (+,-), (-,+), (+,+)
        assert w.tolist() == [(1 + rho) / 4, (1 - rho) / 4, (1 - rho) / 4, (1 + rho) / 4]
        w3 = np.array(st.point_weights(3, [(0, 1, 0.4)])) / 8.0
        signs = [[1 if (i >> k) & 1 else -1 for k in range(3)] for i in range(8)]
        assert np.allclose(w3, [(1 + s[0] * s[1] * 0.4) / 8 for s in signs], rtol=0, atol=1e-16)
        assert math.isclose(sum(st.point_weights(5, [(0, 3, 0.7), (1, 4, -0.2)])), 32.0)
        assert st.point_weights(2, []) == (1.0, 1.0, 1.0, 1.0)

    def test_a_linear_output_with_the_covariance(self):
        rnd = random.Random(120)
        for rho in (-0.9, -0.5, 0.3, 0.8):
            mu, sg = [rnd.uniform(-3, 3) for _ in range(3)], [rnd.uniform(0.2, 2) for _ in range(3)]
            b = [rnd.uniform(-2, 2) for _ in range(3)]
            pts = st.point_estimates(mu, sg)
            w = st.point_weights(3, [(0, 2, rho)])
            mean, std = st.point_moments(pts @ np.asarray(b), w)
            var = sum((x * s) ** 2 for x, s in zip(b, sg)) + 2 * b[0] * b[2] * rho * sg[0] * sg[2]
            assert math.isclose(mean, sum(x * m for x, m in zip(b, mu)), rel_tol=1e-12,
                                abs_tol=1e-12)
            assert math.isclose(std, math.sqrt(var), rel_tol=1e-12)

    def test_the_plan_and_its_count(self):
        m = _tunnel(method=md.POINT_ESTIMATE,
                    variables=(S1, replace(S3, correlated_with="sigma_1", correlation=1.0)))
        assert st.problems(m) == []
        p = st.plan(m)
        assert p.weights == (2.0, 0.0, 0.0, 2.0) and p.computed == (0, 3)
        assert st.calculations(m) == 2
        assert st.plan(_tunnel(method=md.POINT_ESTIMATE, variables=(S1, S3))).weights is None


class TestTheAccumulators:
    def test_eq_1_with_weights(self):
        rnd = np.random.default_rng(3)
        x = rnd.normal(size=(6, 5))
        w = rnd.uniform(0.1, 2.0, size=6)
        mo = pr.Moments()
        for row, wi in zip(x, w):
            mo.add(row, float(wi))
        mean, std = st.point_moments(x, w)
        assert np.max(np.abs(mo.mean - mean)) < 1e-12
        assert np.max(np.abs(np.sqrt(mo.variance(st.POPULATION)) - std)) < 1e-12

    def test_without_weights_the_same_bits(self):
        x = np.random.default_rng(4).normal(size=(9, 7)) * 1e4
        new, old = pr.Moments(), _OldMoments()
        for row in x:
            new.add(row)
            old.add(row)
        assert np.array_equal(new.mean, old.mean) and np.array_equal(new.m2, old.m2)


class TestTheRun:
    def test_point_estimates_with_correlation(self):
        m = _tunnel(method=md.POINT_ESTIMATE,
                    variables=(S1, replace(S3, correlated_with="sigma_1", correlation=-0.5)))
        r = pr.run(m, RUST)
        p = r.plan
        values = np.array([pr.sample(i, st.with_values(m, p.variables, p.values[i]),
                                     RUST).stages[0].points["sigma_yy"] for i in range(4)])
        _, want = st.point_moments(values, p.weights)
        got = r.stages[0].points["sigma_yy"].std(st.POPULATION)
        live = np.isfinite(want)
        assert np.max(np.abs(got[live] - want[live])) <= 1e-9 * np.max(want[live])
        _, _, stages = pr.written(m, r)
        assert stages[0][1] is True
        _, rows, _ = pr.written(m, r)
        assert rows["weight"].tolist() == list(p.weights)

    def test_a_point_of_weight_0_not_calculated(self):
        m = _tunnel(method=md.POINT_ESTIMATE,
                    variables=(S1, replace(S3, correlated_with="sigma_1", correlation=1.0)))
        r = pr.run(m, RUST)
        assert [s.index for s in r.samples] == [0, 3]
        assert pr.written(m, r)[2][0][1] is True


class TestTheSupports:
    def test_the_beams_and_the_bolts(self):
        m = _supported(method=md.LATIN_HYPERCUBE, samples=3, seed=2, variables=(S1,))
        r = pr.run(m, RUST)
        _, _, stages = pr.written(m, r)
        n, given, arrays = stages[1]
        assert given and n == 3
        for key in ("liners/keys", "liners/mean", "liners/std", "liners/yield",
                    "bolts/bars/keys", "bolts/bars/mean", "bolts/bars/std",
                    "bolts/bars/at_limit", "bolts/bolts/keys", "bolts/bolts/max_mean",
                    "bolts/bolts/max_std", "bolts/bolts/limit_mean", "bolts/bolts/limit_std"):
            assert key in arrays, key
        assert arrays["liners/mean"].shape[1] == 6 and len(arrays["bolts/bolts/keys"]) == 8
        forces = np.array([s.stages[1].supports["liners"][1] for s in r.samples])
        assert np.allclose(arrays["liners/mean"], forces.mean(axis=0), rtol=1e-12, atol=1e-9)
        assert np.allclose(arrays["liners/std"], forces.std(axis=0, ddof=1), rtol=1e-9,
                           atol=1e-9)
        assert np.max(arrays["liners/yield"]) == 0.0 and np.max(
            arrays["bolts/bars/at_limit"]) == 0.0
        assert "liners/keys" not in (stages[0][2] or {})          # not installed in stage 1


class TestTheIdentityOfTheSupports:
    def test_the_mean_of_the_point_estimates_is_the_base(self):
        """v0.0.123 (spec 027, D36): lined and bolted, all elastic, the forces
        are linear in the field stresses: the mean of the point estimates
        (with a correlation too) is the calculation with the means."""
        from ogr_fem2d.results import liners as rl
        for v3 in (S3, replace(S3, correlated_with="sigma_1", correlation=-0.5)):
            m = _supported(method=md.POINT_ESTIMATE, variables=(S1, v3))
            r = pr.run(m, RUST)
            _, _, stages = pr.written(m, r)
            arrays = stages[1][2]
            with tempfile.TemporaryDirectory() as d:
                path = Path(d) / "base.ogrfem2d"
                done = calc.calculate(replace(m, statistics=md.Statistics()), path, RUST)
                base = store.read(done.path)
                rows = rl.rows(base, 1)
                want = np.array([(x.n_start, x.v_start, x.m_start, x.n_end, x.v_end, x.m_end)
                                 for x in rows])
                bars = pr.support_values(base, 1)["bars"][1]
            got = arrays["liners/mean"]
            assert np.max(np.abs(got - want)) <= 1e-9 * np.max(np.abs(want))
            assert np.max(np.abs(arrays["bolts/bars/mean"] - bars)) <= 1e-9 * np.max(
                np.abs(bars))


class TestTheSamplesKept:
    def test_kept_each_its_calculation(self):
        m = _tunnel(method=md.LATIN_HYPERCUBE, samples=2, seed=1, variables=(S1,),
                    keep_samples=True)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "modelo.ogrfem2d"
            ogr_file.write(m, path)
            done = calc.calculate(m, path, RUST)
            folder = calc.samples_folder(done.path)
            assert sorted(x.name for x in folder.iterdir()) == ["0001.h5", "0002.h5"]
            assert store.read(done.path).statistics().attrs["kept"] == folder.name
            p = st.plan(m)
            one = st.with_values(replace(m, solver=replace(m.solver, cpu_percent=1)),
                                 p.variables, p.values[1])
            again = calc.calculate(one, Path(d) / "check.ogrfem2d", RUST)
            a, b = store.read(folder / "0002.h5"), store.read(again.path)
            assert np.array_equal(a.field(0, "stress"), b.field(0, "stress"), equal_nan=True)
            assert a.header.model_fingerprint == b.header.model_fingerprint
            off = replace(m, statistics=replace(m.statistics, keep_samples=False))
            ogr_file.write(off, path)
            calc.calculate(off, path, RUST)
            assert not folder.exists()

    def test_out_of_the_fingerprint_and_in_the_file(self):
        m = _tunnel(variables=(S1,))
        kept = replace(m, statistics=replace(m.statistics, keep_samples=True))
        assert fingerprint.model_fingerprint(kept) == fingerprint.model_fingerprint(m)
        text = ogr_file.dumps(kept)
        d = json.loads(text)
        assert d["format_version"] == 25 and d["statistics"]["keep_samples"] is True
        assert ogr_file.loads(text) == kept
        _format.without_25(d)                           # spec 028
        d["format_version"] = 23
        d["statistics"].pop("keep_samples")
        assert ogr_file.loads(json.dumps(d)).statistics.keep_samples is False
