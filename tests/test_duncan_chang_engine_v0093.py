# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.93 (spec 022, part F1) — the law of Duncan and Chang (1970) in the
engine (engine/reference/duncan_chang.py), at a point (rule 8), against its
sources:

* **the hyperbola** (Duncan and Chang 1970, Eq. 4): a drained triaxial at
  constant sigma_3 integrated with the tangent modulus of Eq. (12) gives
  eps_a = q / (Ei (1 - Rf q / qf)) when the steps shrink, with the error of
  the scheme of the average stresses (D25) of the second order;
* **unloading and reloading** (Eq. 13 and pp. 1644-1645): below the largest
  q the slope is Eur, the same down and up; a reload past the largest q goes
  on along the hyperbola as if it had never unloaded; the initial stress
  counts as "previously subjected" (D23);
* **Poisson's ratio**: constant, eps_r / eps_a = -nu in a step at constant
  sigma_3; the bulk modulus of Duncan et al. (1980, Eq. 10): an isotropic
  compression gives eps_v = int dp / B; its limits E/3 and 17 E (p. 18) give
  nu_t = 0 and 0.49;
* **failure and no confinement** (D26, D27): the slope E_f past the
  strength (mode SHEAR) and with sigma_3 <= 0 (mode TENSION);
* **the tangent** of the update is its derivative (finite differences), in
  plane strain and in axisymmetry, constant nu and bulk modulus, loading and
  unloading;
* **in the engine**: the Rust variant hands the stage to the reference
  (kind 6 in PYTHON_ONLY); the specimen of the bench (analysis.run) gives the
  point's curve (the first correction of every step with the tangent of the
  variant, D30), both by the step of the calculation (D33; since v0.0.96 the
  point tests above integrate by the exact update, ``exact``); the rules of
  the input (D29);
* **rule 7**: every parameter moves the number.
"""
from __future__ import annotations

import math

import numpy as np

import _variants
from ogr_fem2d.engine import analysis, interface
from ogr_fem2d.engine import laboratory as lab
from ogr_fem2d.engine import model as m
from ogr_fem2d.engine.reference import duncan_chang as dcm
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.duncan_chang import DuncanChang
from ogr_fem2d.engine.reference.laws import SHEAR, TENSION

#: the dense sand of the source's Table 1 (kPa; pa = 1 atm), nu = 0.3 (p. 1644)
DENSE = DuncanChang(2000.0, 2120.0, 0.54, 0.91, 0.0, math.radians(36.5), 101.325, 0.5, 0.3)
#: a clay with cohesion, for the tangent and rule 7
CLAY = DuncanChang(300.0, 600.0, 0.4, 0.85, 20.0, math.radians(20.0), 101.325, 1.0, 0.35)
#: the bulk form (Duncan et al. 1980)
BULK = CLAY.replace(bulk=True, kb=200.0, m=0.3)
S3 = 294.2          # 3 kg/cm2 (kPa)


def _triaxial(law, sigma3, legs, steps):
    """The axial strain (shortening positive) at the end of each leg of a
    drained triaxial from the isotropic sigma3; legs: (sigma3, q) totals."""
    t = lab.Test("axisymmetric", -sigma3,
                 tuple(lab.Leg((lab.STRESS, -s), (lab.STRESS, -(s + q)), steps) for s, q in legs))
    out = lab.point_test(law, t, exact=True)
    return [(-out[(k + 1) * steps].strain[1], -out[(k + 1) * steps].strain[0])
            for k in range(len(legs))], out


def _hyperbola(law, s3, q):
    ei = law.k * law.pa * (s3 / law.pa) ** law.n
    return q / (ei * (1.0 - law.rf * q / dcm.strength(law, s3)))


class TestTheHyperbola:

    def test_the_limit_and_the_order_of_the_scheme(self):
        q = 6.65 * 98.0665
        errors = []
        for steps in (10, 20, 40):
            (got,), _ = _triaxial(DENSE, S3, [(S3, q)], steps)
            errors.append(got[0] / _hyperbola(DENSE, S3, q) - 1.0)
        assert errors[0] < 0.0 and abs(errors[2]) < 4e-4, errors
        # the second order of the average of the step (D25)
        for a, b in zip(errors, errors[1:]):
            assert 3.6 < a / b < 4.4, errors
        (fine,), _ = _triaxial(DENSE, S3, [(S3, q)], 400)
        assert abs(fine[0] / _hyperbola(DENSE, S3, q) - 1.0) < 1e-5

    def test_with_cohesion(self):
        q = 0.8 * dcm.strength(CLAY, 150.0)
        (got,), _ = _triaxial(CLAY, 150.0, [(150.0, q)], 400)
        assert abs(got[0] / _hyperbola(CLAY, 150.0, q) - 1.0) < 1e-5


class TestUnloadingAndReloading:

    def test_the_slope_is_eur_down_and_up(self):
        q1, q2 = 3.9 * 98.0665, 0.5 * 98.0665
        (b, c, d), _ = _triaxial(DENSE, S3, [(S3, q1), (S3, q2), (S3, q1)], 7)
        eur = DENSE.kur * DENSE.pa * (S3 / DENSE.pa) ** DENSE.n
        assert abs((b[0] - c[0]) - (q1 - q2) / eur) < 1e-12 * eur
        assert abs(d[0] - b[0]) < 1e-15
        # nu constant: eps_r / eps_a = -nu in a step at constant sigma_3
        assert abs((b[1] - c[1]) / (b[0] - c[0]) + DENSE.poisson) < 1e-12

    def test_a_reload_past_the_largest_goes_on_along_the_hyperbola(self):
        q1, q2, q3 = 300.0, 50.0, 600.0
        (_, _, d), _ = _triaxial(DENSE, S3, [(S3, q1), (S3, q2), (S3, q3)], 200)
        (mono,), _ = _triaxial(DENSE, S3, [(S3, q3)], 200)
        assert abs(d[0] / mono[0] - 1.0) < 1e-5
        assert abs(d[0] / _hyperbola(DENSE, S3, q3) - 1.0) < 1e-5

    def test_the_crossing_is_split_whatever_the_steps(self):
        # without the split, the step that crosses the largest q on reloading
        # would go all with Et: an error of the first order
        q1, q2, q3 = 300.0, 50.0, 400.0
        ends = [_triaxial(DENSE, S3, [(S3, q1), (S3, q2), (S3, q3)], n)[0][2][0]
                for n in (25, 50, 100)]
        e1, e2 = ends[0] - ends[2], ends[1] - ends[2]
        assert abs(e1) < 3e-7 and abs(e1 / e2) > 3.0, ends

    def test_the_initial_stress_counts_as_previously_subjected(self):
        # an anisotropic start (q0 > 0): lowering q unloads with Eur at once
        law = DENSE
        s0 = (-S3, -S3 - 200.0, -S3, 0.0)
        eps = (0.0, 1e-9, 0.0, 0.0)            # vertical extension: q falls
        got = law.integrate(s0, (0.0,), eps)
        eur = law.kur * law.pa * (S3 / law.pa) ** law.n
        lam = eur * law.poisson / ((1 + law.poisson) * (1 - 2 * law.poisson))
        mu = eur / (2 * (1 + law.poisson))
        assert abs((got.stress[1] - s0[1]) / 1e-9 - (lam + 2 * mu)) < 1e-6 * eur
        assert got.state[0] == 200.0 and got.region == "unloading"
        # and loading it, primary (Et < Eur)
        up = law.integrate(s0, (0.0,), (0.0, -1e-5, 0.0, 0.0))
        assert up.region == "loading" and up.state[0] > 200.0


class TestPoissonsRatio:

    def test_the_bulk_modulus_in_an_isotropic_compression(self):
        law = BULK.replace(kb=150.0, m=0.4)
        p0, p1 = 100.0, 400.0
        t = lab.Test("axisymmetric", -p0, (lab.Leg((lab.STRESS, -p1), (lab.STRESS, -p1), 200),))
        out = lab.point_test(law, t, exact=True)
        ev = -(2 * out[-1].strain[0] + out[-1].strain[1])
        # eps_v = int dp / (Kb pa (p/pa)^m)
        expected = law.pa ** (law.m - 1.0) / law.kb * (p1 ** (1 - law.m) - p0 ** (1 - law.m)) / (1 - law.m)
        assert abs(ev / expected - 1.0) < 1e-5
        # q = 0 all along: B is within its limits there (no clamp)
        e = law.k * law.pa * (p1 / law.pa) ** law.n
        assert e / 3.0 < law.kb * law.pa * (p1 / law.pa) ** law.m < 17.0 * e

    def test_the_limits_of_b(self):
        # nu_t = 1/2 - E/(6B): 0 at B = E/3, 1/2 - 1/102 (the "0.49") at 17 E
        for kb, nu in ((1e-6, 0.0), (1e9, 0.5 - 1.0 / 102.0)):
            law = BULK.replace(kb=kb)
            got = _triaxial(law, 150.0, [(150.0, 50.0), (150.0, 60.0)], 1)[0]
            ratio = -(got[1][1] - got[0][1]) / (got[1][0] - got[0][0])
            assert abs(ratio - nu) < 1e-9, (kb, ratio)


class TestFailureAndNoConfinement:

    def test_past_the_strength_the_slope_is_e_f(self):
        law = DENSE
        qf = dcm.strength(law, S3)
        t = lab.Test("axisymmetric", -S3, (
            lab.Leg((lab.STRESS, -S3), (lab.STRESS, -(S3 + 0.999 * qf)), 200),
            lab.Leg((lab.STRESS, -S3), (lab.STRESS, -(S3 + qf + 1.0)), 20)))
        out = lab.point_test(law, t, exact=True)
        a, b = out[-2], out[-1]
        slope = (a.stress[1] - b.stress[1]) / (a.strain[1] - b.strain[1])
        assert abs(slope / law.failure_modulus - 1.0) < 1e-9
        last = law.integrate(b.stress, b.state, (0.0, -1e-6, 0.0, 0.0))
        assert last.mode == SHEAR and last.region == "failure"

    def test_no_confinement_is_e_f(self):
        for law in (CLAY, BULK):
            got = law.integrate((10.0, -50.0, 10.0, 0.0), (0.0,), (0.0, -1e-6, 0.0, 0.0))
            assert got.mode == TENSION
            e = law.failure_modulus
            nu = law.poisson if not law.bulk else 0.0   # B = E/3 (D27)
            lam = e * nu / ((1 + nu) * (1 - 2 * nu))
            assert got.region == "no confinement"
            assert abs((got.stress[1] + 50.0) / -1e-6 / (lam + e / (1 + nu)) - 1.0) < 1e-6

    def test_no_modulus_below_e_f(self):
        law = CLAY.replace(failure_modulus=1e5)
        e, _, _, _ = dcm.modulus(law, 200.0, 150.0, False)
        assert e == 1e5


class TestTheTangent:

    def test_against_finite_differences(self):
        rng = np.random.default_rng(22)
        for law in (CLAY, BULK, DENSE):
            for n_eps in (3, 4):
                for _ in range(6):
                    s0 = [-200.0 + 60 * rng.standard_normal(), -300.0 + 60 * rng.standard_normal(),
                          -250.0 + 40 * rng.standard_normal(), 30 * rng.standard_normal()]
                    eps = list(2e-4 * rng.standard_normal(n_eps))
                    if n_eps == 3:
                        s0[2] = law.poisson * (s0[0] + s0[1]) if not law.bulk else s0[2]
                    for q_max in (0.0, 400.0):
                        base = law.integrate(tuple(s0), (q_max,), tuple(eps))
                        rows = (0, 1, 2, 3) if n_eps == 4 else (0, 1, 3)
                        h = 1e-9
                        for j in range(n_eps):
                            ep = list(eps); ep[j] += h
                            em = list(eps); em[j] -= h
                            sp = law.integrate(tuple(s0), (q_max,), tuple(ep)).stress
                            sm = law.integrate(tuple(s0), (q_max,), tuple(em)).stress
                            for r, i in enumerate(rows):
                                fd = (sp[i] - sm[i]) / (2 * h)
                                assert abs(base.tangent[r][j] - fd) <= 1e-5 * (abs(fd) + 1e3), \
                                    (law, n_eps, q_max, r, j, base.tangent[r][j], fd, base.region)

    def test_through_the_splits(self):
        # a step that crosses S = 1, and one that reloads past q_max: the
        # derivative of the share where the jump is reached is in the tangent
        law = CLAY
        qf = dcm.strength(law, 150.0)
        cases = (((-150.0, -150.0 - 0.995 * qf, -150.0, 0.0), (0.995 * qf,), "failure",
                  (1.75e-3, -5e-3, 1.75e-3, 0.0)),
                 ((-150.0, -150.0 - 100.0, -150.0, 0.0), (101.0,), "reloading past the maximum",
                  (2e-5, -2e-4, 2e-5, 0.0)))
        for s0, state, region, eps in cases:
            base = law.integrate(s0, state, eps)
            assert base.region == region, base.region
            h = 1e-10
            for j in range(4):
                ep = list(eps); ep[j] += h
                em = list(eps); em[j] -= h
                sp = law.integrate(s0, state, tuple(ep)).stress
                sm = law.integrate(s0, state, tuple(em)).stress
                for i in range(4):
                    fd = (sp[i] - sm[i]) / (2 * h)
                    assert abs(base.tangent[i][j] - fd) <= 1e-4 * (abs(fd) + 10.0), \
                        (region, i, j, base.tangent[i][j], fd)

    def test_the_signs(self):
        # compression negative in the engine: a shortening raises q
        got = DENSE.integrate((-S3, -S3, -S3, 0.0), (0.0,), (0.0, -1e-4, 0.0, 0.0))
        assert got.stress[1] < -S3 and dcm.deviator(got.stress) > 0.0
        assert dcm.principal(got.stress)[0] == -got.stress[1]


class TestInTheEngine:

    def test_the_specimen_is_the_point(self):
        legs = ((S3, 300.0), (S3, 50.0), (200.0, 220.0))
        t = lab.Test("axisymmetric", -S3, tuple(lab.Leg((lab.STRESS, -s), (lab.STRESS, -(s + q)), 6)
                                                for s, q in legs))
        for law in (DENSE, BULK):
            point = lab.point_test(law, t)
            for element in ("T6", "Q8"):
                assert lab.compare(point, lab.element_test(law, t, element)) < 1e-8, element
        tp = lab.Test("plane_strain", -S3, (lab.Leg((lab.STRESS, -S3), (lab.STRAIN, -2e-3), 8),))
        assert lab.compare(lab.point_test(CLAY, tp), lab.element_test(CLAY, tp, "Q4")) < 1e-8

    def test_rust_hands_the_stage_to_the_reference(self):
        variants = _variants.available()
        assert "rust" in variants
        table = np.array([interface.material_row(DENSE)])
        geometry = interface.Geometry(2, np.zeros((1, 3), np.int64), np.zeros((1, 3)),
                                      np.zeros((1, 3)), np.ones(1), np.zeros(1, np.int64),
                                      np.zeros(1, np.int64), np.zeros((1, 2)), table)
        prepared = variants["rust"].prepare(geometry)
        assert type(prepared) is type(solver.REFERENCE.prepare(geometry))
        assert int(table[0, 0]) == interface.DUNCAN_CHANG == 6
        assert solver._material_of(table[0]) == DENSE
        assert solver._material_of(np.array(interface.material_row(BULK))) == BULK


class TestAcrossStages:

    def test_an_elastic_stage_between_two_of_duncan_chang(self):
        # the state width of the stages differs (0 for the elastic law, 1 for
        # Duncan-Chang): the stages run (it was a reshape error), and a change
        # of material sets the states to nought (spec 012, D3): q_max starts
        # again from the stress the point has (D23)
        from ogr_fem2d.engine.reference.elastic import Elastic
        nodes = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
        held = (m.Restraint(0, True, True), m.Restraint(1, False, True), m.Restraint(3, True, False))

        def stage(v, k):
            return m.Stage(active=(True, True), restraints=held, steps=4,
                           imposed=(m.ImposedDisplacement(2, 1, v), m.ImposedDisplacement(3, 1, v)),
                           element_material=(k, k))
        model = m.EngineModel(m.PLANE_STRAIN, nodes, ((0, 1, 2), (0, 2, 3)),
                              (m.Material(Elastic(5e4, 0.3)), m.Material(DENSE)), (0, 0),
                              (stage(-1e-4, 0), stage(-4e-4, 1), stage(-5e-4, 0), stage(-6e-4, 1)),
                              initial_stresses=((-S3, -S3, -S3, 0.0),) * 2)
        out = list(analysis.stages(model))
        q = [max(st[0] for st in o.states) for o in out]
        assert q[0] == 0.0 and q[1] > 0.0 and q[2] == 0.0 and q[3] > q[1], q


class TestTheRules:

    def test_the_parameters(self):
        assert dcm.duncan_chang_problems(DENSE) == [] and dcm.duncan_chang_problems(BULK) == []
        for change, words in ((dict(k=0.0), "K, Kur"), (dict(failure_modulus=0.0), "E_f"),
                              (dict(n=-0.1), "n >= 0"), (dict(rf=1.0), "Rf"),
                              (dict(cohesion=0.0, phi=0.0), "c > 0 or phi > 0"),
                              (dict(poisson=0.5), "nu < 0.5"), (dict(pa=float("nan")), "finite")):
            assert any(words in w for w in dcm.duncan_chang_problems(DENSE.replace(**change))), change
        assert any("Kb" in w for w in dcm.duncan_chang_problems(BULK.replace(kb=0.0)))

    def test_infinite_coupled_and_varying(self):
        nodes = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
        stage = m.Stage(active=(True, True), restraints=(m.Restraint(0, True, True),
                                                       m.Restraint(1, False, True),
                                                       m.Restraint(3, True, False)))
        base = m.EngineModel(m.PLANE_STRAIN, nodes, ((0, 1, 2), (0, 2, 3)), (m.Material(DENSE),),
                             (0, 0), (stage,))
        assert m.problems(base) == []
        far = m.EngineModel(**{**base.__dict__, "infinites": (m.Infinite((0, 1), 0),),
                               "infinite_pole": (0.5, 0.5)})
        assert "duncan_chang" in {p.rule for p in m.problems(far)}
        wet = m.Material(DENSE, permeability=(1e-6, 1e-6, 0.0), undrained=True)
        assert "duncan_chang" in {p.rule for p in m.problems(
            m.EngineModel(**{**base.__dict__, "materials": (wet,)}))}
        varying = m.Material(DENSE, point_values=(("k", (1.0,) * 6),))
        assert "duncan_chang" in {p.rule for p in m.problems(
            m.EngineModel(**{**base.__dict__, "materials": (varying,)}))}


class TestRuleSeven:

    def test_every_parameter_moves_the_number(self):
        # a path that loads, unloads, reloads past the largest q and lowers
        # sigma_3: every parameter acts somewhere in it
        legs = [(150.0, 150.0), (150.0, 30.0), (150.0, 190.0), (100.0, 140.0)]
        for law, names in ((CLAY, ("k", "kur", "n", "rf", "cohesion", "phi", "pa", "poisson")),
                           (BULK, ("kb", "m"))):
            base = np.array(_triaxial(law, 150.0, legs, 20)[0])
            for name in names:
                # m acts through (sigma_3/pa)^m with sigma_3/pa near 1: a larger change
                value = 1.0 if name == "m" else getattr(law, name) * 1.1
                moved = law.replace(**{name: value})
                got = np.array(_triaxial(moved, 150.0, legs, 20)[0])
                assert np.max(np.abs(got - base)) > 1e-3 * np.max(np.abs(base)), (law, name)
        # E_f past the strength, and the choice of the form of nu
        qf = dcm.strength(CLAY, 150.0)
        past = [(150.0, 0.99 * qf), (150.0, qf + 5.0)]
        a = _triaxial(CLAY, 150.0, past, 20)[0][-1][0]
        b = _triaxial(CLAY.replace(failure_modulus=2.0), 150.0, past, 20)[0][-1][0]
        assert abs(a - b) > 1e-3 * abs(a)
        c = _triaxial(CLAY.replace(bulk=True, kb=200.0, m=0.3), 150.0, legs, 20)[0]
        assert np.max(np.abs(np.array(c) - np.array(_triaxial(CLAY, 150.0, legs, 20)[0]))) > 1e-5
