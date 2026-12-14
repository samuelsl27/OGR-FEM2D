# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.114 (spec 027, T1, T4; D1-D4, D8, D9, D11, D13-D15, D25) — the random
variables of the probabilistic analysis and the samples they give
(``model/statistics.py``), without the engine.

Invariants protected:

* **what is offered** (D3): of a material some region has, the numbers its
  law reads and it has; not those of a material nobody has, nor those
  without a value, nor any of Hardening Soil with its internals
  calibrated; of a joint property, only when something uses it; the
  constant field's four numbers, or the three of every stratum;
* **every rule of D15**, each with its sentence, and none when the analysis
  is off;
* **the point estimates** (Rosenblueth 1975, Eqs. 1, 6-11 and Fig. 1): the 2^n
  rows in their order, the examples of the source (p. 3814),
  the moments of a linear output EXACT (the identity of the plan) and the
  mean of x^2 exact, its variance 4 mu^2 sigma^2 (2 sigma^4 short of the
  normal's: the method is T08's, not a better one);
* **Monte Carlo and the Latin hypercube** are the core's, with the seed
  (the same seed, the same samples; another, others), the correlation by
  ranks of the core (the marginals kept, Spearman's coefficient near rho);
  the samples converge to their distribution within the tolerance fixed
  beforehand (D25: 4 sigma / sqrt(N) on the mean, 4 sigma / sqrt(2(N - 1))
  on the deviation);
* **the sensitivity**: every variable alone over its range, ``points``
  points, the others at the mean;
* **the model of a sample** is a new model (the user's untouched), with the
  analysis off;
* **a point of the point estimates the model does not take** is named;
* **rule 7**: the method, the samples, the seed, the deviation, the
  limits, the correlation and the points move the samples.

Mutations (v0.0.114, by hand on statistics.py): the sign of bit k swapped
(+ when not set); the correlation not applied; the stratum by its index
from 0; the sensitivity's step over ``points`` instead of ``points - 1``.
Each one makes a test fail.
"""
from __future__ import annotations

import math
import random
from dataclasses import replace

import _models
import numpy as np
from ogr_core.statistics import Distribution, DistributionType, SamplingMethod, sample_variables

from ogr_fem2d.model import model as md
from ogr_fem2d.model import statistics as st

RV = md.RandomVariable


def _tunnel(**stats) -> md.Model:
    m = replace(_models.tunnel(), field=md.ConstantField(30000.0, 15000.0, 10000.0, 0.0))
    return replace(m, statistics=md.Statistics(True, **stats)) if stats else m


def _s1(**kw):
    return RV(md.VARIABLE_FIELD, "", "sigma_1", **dict(dict(std_dev=5000.0, rel_min=10000.0,
                                                            rel_max=10000.0), **kw))


def _s3(**kw):
    return RV(md.VARIABLE_FIELD, "", "sigma_3", **dict(dict(std_dev=2000.0, rel_min=4000.0,
                                                            rel_max=4000.0), **kw))


def _said(m, *words):
    got = [f"{where}: {why}" for where, why in st.problems(m)]
    assert any(all(w in g for w in words) for g in got), (words, got)
    assert all(p.rule == "statistics" for p in md.problems(m) if "random variable" in p.where
               or p.where == "statistics")


class TestTheOffer:
    def test_of_an_elastic_tunnel(self):
        got = [o.key + (o.value,) for o in st.offered(_tunnel())]
        assert got == [("material", "rock", "E", 1.0e7), ("material", "rock", "nu", 0.2),
                       ("field", "", "sigma_1", 30000.0), ("field", "", "sigma_3", 15000.0),
                       ("field", "", "sigma_z", 10000.0), ("field", "", "angle", 0.0)]

    def test_of_a_mohr_coulomb_material_only_what_it_has(self):
        m = _tunnel()
        m = replace(m, materials=(replace(m.materials[0], law=md.MOHR_COULOMB, cohesion=50.0,
                                          phi=30.0),
                                  md.Material("other", "Nadie", 1.0, 0.3)))
        keys = [o.key for o in st.offered(m) if o.target == md.VARIABLE_MATERIAL]
        assert keys == [("material", "rock", p) for p in ("E", "nu", "cohesion", "phi", "psi")]

    def test_of_a_gravitational_field_by_stratum(self):
        m = _models.layers()
        got = [o.key for o in st.offered(m) if o.target == md.VARIABLE_FIELD]
        assert got == [("field", str(i), p) for i in (1, 2) for p in ("unit_weight", "k", "kz")]
        mats = [o.key for o in st.offered(m) if o.target == md.VARIABLE_MATERIAL]
        assert ("material", "top", "unit_weight") in mats           # its loading has the weight
        quiet = _models.layers(loading=md.FIELD_STRESS)
        assert ("material", "top", "unit_weight") not in [o.key for o in st.offered(quiet)]
        assert st.value_of(m, ("field", "2", "k")) == 0.5

    def test_of_hardening_soil_calibrated_none(self):
        m = _tunnel()
        hs = replace(m.materials[0], law=md.HARDENING_SOIL, cohesion=0.0, phi=35.0, hs_e50=3e4,
                     hs_eoed=3e4, hs_eur=9e4, hs_m=0.5)
        m = replace(m, materials=(hs,))
        assert not [o for o in st.offered(m) if o.target == md.VARIABLE_MATERIAL]
        given = replace(hs, hs_internal=md.HS_GIVEN, hs_ei=5e4, hs_alpha=1.0, hs_kskc=2.0)
        assert ("material", "rock", "hs_ei") in [o.key for o in st.offered(
            replace(m, materials=(given,)))]
        bad = replace(m, statistics=md.Statistics(True, variables=(
            RV("material", "rock", "phi", std_dev=1.0, rel_min=2.0, rel_max=2.0),)))
        _said(bad, "Hardening Soil", "calibrate")

    def test_of_a_joint_property_only_when_used(self):
        m = replace(_tunnel(), joint_properties=(md.JointProperty(
            "jp", criterion=md.JOINT_MOHR_COULOMB, residual=True),))
        assert not [o for o in st.offered(m) if o.target == md.VARIABLE_JOINT]
        assert st.used_joint_properties(m) == set()
        rock = replace(m.materials[0], law=md.MOHR_COULOMB, cohesion=10.0, phi=30.0,
                       families=(md.JointFamily(30.0, "jp"),))
        used = replace(m, materials=(rock,))
        got = [o.parameter for o in st.offered(used) if o.target == md.VARIABLE_JOINT]
        assert got == ["kn", "ks", "cohesion", "phi", "psi", "tension", "residual_cohesion",
                       "residual_phi", "residual_tension"]


class TestTheRules:
    def test_none_when_off(self):
        m = replace(_tunnel(), statistics=md.Statistics(False, variables=(_s1(std_dev=-1.0),)))
        assert st.problems(m) == []

    def test_a_valid_analysis_has_none(self):
        for method in md.STATISTIC_METHODS:
            assert st.problems(_tunnel(method=method, variables=(_s1(), _s3()))) == [], method

    def test_each_rule_said(self):
        _said(_tunnel(variables=()), "needs a random variable")
        _said(_tunnel(method="bootstrap", variables=(_s1(),)), "method")
        _said(_tunnel(samples=1, variables=(_s1(),)), "samples")
        _said(_tunnel(seed=-1, variables=(_s1(),)), "seed")
        _said(_tunnel(method=md.SENSITIVITY, points=1, variables=(_s1(),)), "points")
        _said(_tunnel(variables=(RV("material", "rock", "cohesion", std_dev=1.0),)),
              "no parameter 'cohesion'")
        _said(_tunnel(variables=(_s1(), _s1())), "two random variables")
        _said(_tunnel(method=md.POINT_ESTIMATE, variables=(_s1(std_dev=0.0),)),
              "standard deviation above 0")
        _said(_tunnel(variables=(_s1(rel_min=0.0, rel_max=0.0),)), "would not be random")
        _said(_tunnel(variables=(_s1(distribution="lognormal"), RV(
            "field", "", "angle", "lognormal", 1.0, 2.0, 2.0))), "positive values only")
        _said(_tunnel(variables=(_s1(distribution="pareto"),)), "distribution")
        _said(_tunnel(method=md.SENSITIVITY, variables=(_s1(rel_min=0.0, rel_max=0.0),)),
              "relative limits")
        _said(_tunnel(method=md.SENSITIVITY,
                      variables=(_s1(), _s3(correlated_with="sigma_1", correlation=-0.5))),
              "one variable at a time")             # v0.0.120 (D27): the estimates take it
        _said(_tunnel(variables=(_s1(), _s3(correlated_with="sigma_1", correlation=1.5))),
              "from -1 to 1")
        _said(_tunnel(variables=(_s1(correlated_with="sigma_1", correlation=0.5),)), "itself")
        _said(_tunnel(variables=(_s1(), _s3(correlated_with="sigma_z", correlation=0.5))),
              "not a random variable of the same object")
        _said(_tunnel(variables=(_s1(), _s3(correlated_with="sigma_1", correlation=0.5),
                                 RV("field", "", "sigma_z", std_dev=1.0, rel_min=1.0,
                                    rel_max=1.0, correlated_with="sigma_1",
                                    correlation=0.5))), "one correlation at most")

    def test_eleven_point_estimates_refused(self):
        m = _models.layers()
        vs = tuple(RV("field", str(i), p, std_dev=0.01, rel_min=0.02, rel_max=0.02)
                   for i in (1, 2) for p in ("unit_weight", "k", "kz"))
        vs += tuple(RV("material", mid, p, std_dev=0.01, rel_min=0.02, rel_max=0.02)
                    for mid in ("top", "bottom") for p in ("nu", "unit_weight"))
        assert len(vs) == 10
        ok = replace(m, statistics=md.Statistics(True, md.POINT_ESTIMATE, variables=vs))
        assert st.problems(ok) == [] and st.calculations(ok) == 1024
        vs += (RV("material", "top", "E", std_dev=1.0, rel_min=2.0, rel_max=2.0),)
        _said(replace(ok, statistics=replace(ok.statistics, variables=vs)),
              "10 variables at most", "11 given")

    def test_in_the_model_rules(self):
        assert "statistics" in md.RULES
        got = md.problems(_tunnel(variables=(_s1(std_dev=-1.0),)))
        assert [p.rule for p in got] == ["statistics"] and "standard deviation" in got[0].message


class TestThePointEstimates:
    def test_the_rows_in_their_order(self):
        got = st.point_estimates([10.0, 20.0], [1.0, 2.0])
        assert got.tolist() == [[9.0, 18.0], [11.0, 18.0], [9.0, 22.0], [11.0, 22.0]]
        assert len(st.point_estimates([0.0] * 5, [1.0] * 5)) == 32

    def test_a_linear_output_exact(self):
        rnd = random.Random(27)
        for n in (1, 2, 3, 5):
            mu = [rnd.uniform(-5, 5) for _ in range(n)]
            sg = [rnd.uniform(0.1, 3) for _ in range(n)]
            b = [rnd.uniform(-2, 2) for _ in range(n)]
            a = rnd.uniform(-1, 1)
            pts = st.point_estimates(mu, sg)
            mean, std = st.point_moments(a + pts @ np.asarray(b))
            assert math.isclose(mean, a + sum(x * y for x, y in zip(b, mu)), rel_tol=1e-13,
                                abs_tol=1e-12)
            assert math.isclose(std, math.sqrt(sum((x * s) ** 2 for x, s in zip(b, sg))),
                                rel_tol=1e-12)

    def test_the_square_mean_exact_variance_not(self):
        mu, sg = 3.0, 0.7
        mean, std = st.point_moments(st.point_estimates([mu], [sg])[:, 0] ** 2)
        assert math.isclose(mean, mu * mu + sg * sg, rel_tol=1e-14)
        assert math.isclose(std ** 2, 4 * mu * mu * sg * sg, rel_tol=1e-12)
        normal = 4 * mu * mu * sg * sg + 2 * sg ** 4
        assert std ** 2 < normal - sg ** 4

    def test_the_examples_of_the_source(self):
        """Rosenblueth (1975), p. 3814 (v0.0.119, the article read): Y = X^3,
        X of mean 1 and V = 0.2, by his Eqs. 9 and 11: 1.120 and 0.543; two
        independent variables of mean 1 and sigma 0.5 (0.1), Fig. 1: 1.5625
        and 1.300 (1.0201 and 0.282), printed for Y = X1 X2 where the numbers
        are those of Y = X1^2 X2^2, and with V = 1.639 for Fig. 1 where its
        four points give 1.300, as its Eqs. 16-17 (errata, Bibliografia)."""
        mean, std = st.point_moments(st.point_estimates([1.0], [0.2])[:, 0] ** 3)
        assert round(float(mean), 3) == 1.120 and round(float(std / mean), 3) == 0.543
        for sigma, want in ((0.5, (1.5625, 1.300)), (0.1, (1.0201, 0.282))):
            pts = st.point_estimates([1.0, 1.0], [sigma, sigma])
            mean, std = st.point_moments((pts[:, 0] * pts[:, 1]) ** 2)
            # to one unit of the last digit printed: the article cuts 0.2828 to 0.282
            assert abs(float(mean) - want[0]) <= 1e-4
            assert abs(float(std / mean) - want[1]) <= 1e-3

    def test_the_plan(self):
        p = st.plan(_tunnel(method=md.POINT_ESTIMATE, variables=(_s1(), _s3())))
        assert p.values.tolist() == [[25000, 13000], [35000, 13000], [25000, 17000],
                                     [35000, 17000]]
        assert p.deviation == st.POPULATION and p.means == (30000.0, 15000.0) and p.n == 4


class TestTheSamples:
    def test_the_cores_with_the_seed(self):
        for method, core in ((md.LATIN_HYPERCUBE, SamplingMethod.LATIN_HYPERCUBE),
                             (md.MONTE_CARLO, SamplingMethod.MONTE_CARLO)):
            m = _tunnel(method=method, samples=20, seed=7, variables=(_s1(), _s3()))
            p = st.plan(m)
            want = sample_variables(
                {0: Distribution(DistributionType.NORMAL, 30000.0, 5000.0, 10000.0, 10000.0),
                 1: Distribution(DistributionType.NORMAL, 15000.0, 2000.0, 4000.0, 4000.0)},
                20, core, 7)
            assert p.values[:, 0].tolist() == want[0] and p.values[:, 1].tolist() == want[1]
            assert p.deviation == st.SAMPLE and p.seed == 7
            assert np.array_equal(st.plan(m).values, p.values)
            other = st.plan(replace(m, statistics=replace(m.statistics, seed=8)))
            assert not np.array_equal(other.values, p.values)

    def test_the_correlation_by_ranks(self):
        m = _tunnel(samples=400, variables=(_s1(), _s3(correlated_with="sigma_1",
                                                       correlation=-0.7)))
        p = st.plan(m)
        free = st.plan(replace(m, statistics=replace(m.statistics, variables=(_s1(), _s3()))))
        assert sorted(p.values[:, 1]) == sorted(free.values[:, 1])          # the marginal kept
        assert np.array_equal(p.values[:, 0], free.values[:, 0])
        rank = lambda x: np.argsort(np.argsort(x))
        rho = np.corrcoef(rank(p.values[:, 0]), rank(p.values[:, 1]))[0, 1]
        assert -0.8 < rho < -0.6, rho
        assert abs(np.corrcoef(rank(free.values[:, 0]), rank(free.values[:, 1]))[0, 1]) < 0.15

    def test_they_converge_to_their_distribution(self):
        n = 2000
        for method in (md.MONTE_CARLO, md.LATIN_HYPERCUBE):
            wide = _s1(rel_min=50000.0, rel_max=50000.0)        # ten deviations: no truncation
            v = st.plan(_tunnel(method=method, samples=n, variables=(wide,))).values[:, 0]
            assert abs(v.mean() - 30000.0) <= 4 * 5000.0 / math.sqrt(n), method
            assert abs(v.std(ddof=1) - 5000.0) <= 4 * 5000.0 / math.sqrt(2 * (n - 1)), method

    def test_the_sensitivity(self):
        m = _tunnel(method=md.SENSITIVITY, points=3, variables=(_s1(), _s3(rel_max=6000.0)))
        p = st.plan(m)
        assert p.values.tolist() == [[20000, 15000], [30000, 15000], [40000, 15000],
                                     [30000, 11000], [30000, 16000], [30000, 21000]]
        assert p.swept == (0, 0, 0, 1, 1, 1) and p.deviation == st.NO_DEVIATION
        assert st.calculations(m) == 6


class TestTheModelOfASample:
    def test_a_new_model_with_the_analysis_off(self):
        m = _tunnel(variables=(_s1(), _s3()))
        got = st.with_values(m, m.statistics.variables, [31000.0, 14000.0])
        assert got.field == md.ConstantField(31000.0, 14000.0, 10000.0, 0.0)
        assert m.field == md.ConstantField(30000.0, 15000.0, 10000.0, 0.0)
        assert got.statistics.active is False and m.statistics.active is True
        assert got.materials is m.materials

    def test_a_stratum_by_its_number(self):
        m = _models.layers()
        got = st.with_values(m, (RV("field", "2", "k"), RV("material", "top", "E")),
                             [0.9, 5.0e4])
        assert [s.k for s in got.field.strata] == [0.6, 0.9]
        assert got.material("top").E == 5.0e4 and got.material("bottom").E == 2.0e6

    def test_a_point_the_model_does_not_take_is_named(self):
        m = _tunnel(method=md.POINT_ESTIMATE, variables=(
            RV("material", "rock", "nu", std_dev=0.35, rel_min=0.1, rel_max=0.1),))
        assert st.problems(m) == []
        bad = st.check_points(m)
        assert len(bad) == 1 and "point 2" in bad[0][0] and "nu = 0.55" in bad[0][0]
        assert "nu" in bad[0][1]
        assert st.check_points(replace(m, statistics=replace(m.statistics,
                                                             method=md.MONTE_CARLO))) == []


class TestRuleSeven:
    def test_every_setting_moves_the_samples(self):
        base = _tunnel(samples=10, variables=(_s1(), _s3()))
        ref = st.plan(base).values
        s = base.statistics
        changes = [dict(method=md.MONTE_CARLO), dict(samples=11), dict(seed=2),
                   dict(variables=(_s1(std_dev=4000.0), _s3())),
                   dict(variables=(_s1(rel_max=5000.0), _s3())),
                   dict(variables=(_s1(distribution="uniform"), _s3())),
                   dict(variables=(_s1(), _s3(correlated_with="sigma_1", correlation=0.9)))]
        for ch in changes:
            got = st.plan(replace(base, statistics=replace(s, **ch))).values
            assert got.shape != ref.shape or not np.array_equal(got, ref), ch
        sens = replace(base, statistics=replace(s, method=md.SENSITIVITY, points=3))
        assert st.plan(sens).n == 6 and st.plan(replace(
            sens, statistics=replace(sens.statistics, points=4))).n == 8
        pe = replace(base, statistics=replace(s, method=md.POINT_ESTIMATE))
        assert not np.array_equal(st.plan(pe).values, st.plan(replace(
            pe, statistics=replace(pe.statistics, variables=(_s1(std_dev=1.0), _s3())))).values)
