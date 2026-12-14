# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.110 (spec 026, part A) — the Hardening Soil law (engine/reference/
hardening_soil.py) at a point (rule 8), against the closed forms of its
sources (Schanz 1998; Benz 2007; tests/_hardening_soil_026.py):

* **the hyperbola** (Benz 7.14): the drained triaxial with no dilatancy and
  the cap away gives eps_1 = q_a / E_i q / (q_a - q) at every step, and q =
  q_f after the failure; the biaxial in plane strain, with its elasticity;
  the unloading and reloading with E_ur (D17, A and B);
* **Rowe** (C): the scheme of the source in closed form;
* **the cap** (D): the isotropic compression, exact with m = 0 and the
  scheme of the source with m > 0;
* **the sign** (D11): a normally consolidated triaxial hardens on the cone
  and on the cap, contracts, then dilates and fails; the modes (D12);
* **the tangent** is the derivative of the update, in plane strain and in
  axisymmetry, on every mechanism and at the corners;
* **the initial state** (D8): on the cone, the cap by OCR, and the two
  refusals (RF-5);
* **in the engine**: the specimen of the bench is the point (T6, Q8, both
  analyses); the Rust variant hands the stage to the reference (kind 10);
  the rules (D15); no strength reduction (RF-10);
* **the calibration** (D7): the internal parameters give back their data;
  with the dense sand of Benz's Table D.1, his internal parameters to 0.5 %;
* **rule 7**: every parameter moves the number.
"""
from __future__ import annotations

import math
import random

import numpy as np

import _hardening_soil_026 as ref
import _variants
from ogr_fem2d.engine import hardening_soil_calibration as hc
from ogr_fem2d.engine import interface
from ogr_fem2d.engine import laboratory as lab
from ogr_fem2d.engine import model as m
from ogr_fem2d.engine.reference import hardening_soil as hs
from ogr_fem2d.engine.reference import reduction, solver
from ogr_fem2d.engine.reference.hardening_soil import HardeningSoil
from ogr_fem2d.engine.reference.laws import CAP, FAILURE, SHEAR, TENSION
from ogr_fem2d.engine.reference.mohr_coulomb import ReturnMappingError

R = math.radians
#: the dense sand of Benz (2007), Table D.1, with its internal parameters
DENSE = ref.Soil(90000.0, 0.25, 0.55, 100.0, 0.0, 42.0, 0.0, 0.9, 65488.0, 1.47, 1.84)
LOOSE = ref.Soil(60000.0, 0.25, 0.75, 100.0, 0.0, 34.0, 0.0, 0.9, 23800.0, 1.56, 2.01)
COHESIVE = ref.Soil(30000.0, 0.2, 0.5, 100.0, 10.0, 30.0, 0.0, 0.9, 20000.0, 1.0, 1.7)


def law_of(s: ref.Soil, ocr: float = 1.0, tension: float = 0.0, **changes) -> HardeningSoil:
    law = HardeningSoil(s.e_ur_ref, s.nu, s.m, s.p_ref, s.c, R(s.phi), R(s.psi), s.rf, tension,
                        s.e_i_ref, s.alpha, s.ks_kc, ocr, s.s_min)
    return law.replace(**changes) if changes else law


def soil(s: ref.Soil, **changes) -> ref.Soil:
    from dataclasses import replace
    return replace(s, **changes)


def triaxial(law, s3, eps, n, analysis=m.AXISYMMETRIC):
    t = lab.Test(analysis, -s3, (lab.Leg((lab.STRESS, -s3), (lab.STRAIN, -eps), n),))
    return lab.point_test(law, t)


def q_of(step) -> float:
    return step.stress[0] - step.stress[1]



def _fresh(test):
    """The calibration keeps what it found in memory (per material and data):
    a test that calibrates takes it away after it (rule 5)."""
    import functools

    @functools.wraps(test)
    def run(*args, **kwargs):
        try:
            return test(*args, **kwargs)
        finally:
            hc._calibrate.cache_clear()
    return run

class TestTheHyperbola:

    def test_the_triaxial_and_its_failure(self):
        for s, s3 in ((DENSE, 300.0), (COHESIVE, 100.0)):
            out = triaxial(law_of(s, ocr=50.0), s3, 0.15, 150)
            qf = s.q_f(s3)
            seen = 0
            for st in out[1:]:
                q = q_of(st)
                if q < qf * (1.0 - 1e-9):
                    seen += 1
                    want = ref.hyperbola(s, s3, q)
                    assert abs(-st.strain[1] - want) <= 1e-9 * 0.15, (q, -st.strain[1], want)
            assert seen > 20
            assert abs(q_of(out[-1]) - qf) <= 1e-9 * qf

    def test_the_biaxial_in_plane_strain(self):
        out = triaxial(law_of(DENSE, ocr=50.0), 300.0, 0.2, 100, m.PLANE_STRAIN)
        qf = DENSE.q_f(300.0)
        for st in out[1:]:
            q = q_of(st)
            if q < qf * (1.0 - 1e-9):
                assert abs(-st.strain[1] - ref.biaxial(DENSE, 300.0, q)) <= 1e-9 * 0.2
                # sigma_z = sigma_3 + nu q, the intermediate stress
                assert abs(-st.stress[2] - (300.0 + DENSE.nu * q)) <= 1e-9 * qf
        assert abs(q_of(out[-1]) - qf) <= 1e-9 * qf

    def test_unloading_and_reloading(self):
        qf = DENSE.q_f(300.0)
        legs = (lab.Leg((lab.STRESS, -300.0), (lab.STRESS, -300.0 - 0.8 * qf), 40),
                lab.Leg((lab.STRESS, -300.0), (lab.STRESS, -300.0 - 0.4 * qf), 10),
                lab.Leg((lab.STRESS, -300.0), (lab.STRESS, -300.0 - 0.9 * qf), 20))
        out = lab.point_test(law_of(DENSE, ocr=50.0), lab.Test(m.AXISYMMETRIC, -300.0, legs))
        top, back, end = out[40], out[50], out[-1]
        assert abs(top.strain[1] + ref.hyperbola(DENSE, 300.0, 0.8 * qf)) <= 1e-9 * 0.05
        assert abs((back.strain[1] - top.strain[1]) - 0.4 * qf / DENSE.e_ur(300.0)) <= 1e-12
        assert abs(end.strain[1] + ref.hyperbola(DENSE, 300.0, 0.9 * qf)) <= 1e-9 * 0.05
        assert back.state[1] == top.state[1]          # the unloading is elastic


class TestRowe:

    def test_the_scheme_of_the_source(self):
        s = soil(DENSE, psi=16.0)
        qf = s.q_f(300.0)
        qs = [0.95 * qf * i / 50 for i in range(1, 51)]
        legs = (lab.Leg((lab.STRESS, -300.0), (lab.STRESS, -300.0 - 0.95 * qf), 50),)
        out = lab.point_test(law_of(s, ocr=50.0), lab.Test(m.AXISYMMETRIC, -300.0, legs))
        want = ref.rowe_steps(s, 300.0, qs)
        for st, (e1, ev) in zip(out[1:], want):
            assert abs(-st.strain[1] - e1) <= 1e-9 * 0.06
            got_ev = -(2.0 * st.strain[0] + st.strain[1])
            assert abs(got_ev - ev) <= 1e-9 * 0.06
        assert want[-1][1] < 0.0                       # it dilates


class TestTheCap:

    def test_the_isotropic_compression(self):
        for s, n in ((soil(DENSE, m=0.0), 10), (LOOSE, 30)):
            ps = [100.0 + 300.0 * i / n for i in range(n + 1)]
            legs = (lab.Leg((lab.STRESS, -400.0), (lab.STRESS, -400.0), n),)
            out = lab.point_test(law_of(s), lab.Test(m.AXISYMMETRIC, -100.0, legs))
            want = ref.isotropic_steps(s, ps)
            for st, ev in zip(out[1:], want):
                got = -(2.0 * st.strain[0] + st.strain[1])
                assert abs(got - ev) <= 1e-9 * want[-1], (s.m, got, ev)
                assert st.state[2] > 0.0 and abs(st.state[2] + st.stress[1]) <= 1e-9 * 400.0
        exact = ref.isotropic_integral(soil(DENSE, m=0.0), 100.0, 400.0)
        assert abs(ref.isotropic_steps(soil(DENSE, m=0.0), [100.0, 400.0])[-1] - exact) < 1e-15


class TestTheSign:

    def test_a_normally_consolidated_triaxial(self):
        out = triaxial(law_of(soil(DENSE, psi=16.0)), 300.0, 0.12, 60)
        modes = []
        law = law_of(soil(DENSE, psi=16.0))
        for a, b in zip(out, out[1:]):
            d = tuple(y - x for x, y in zip(a.strain[:3], b.strain[:3]))
            modes.append(law.integrate(a.stress, a.state, (d[0], d[1], d[0], 0.0)).mode)
        assert modes[0] & CAP and modes[0] & SHEAR              # both at first
        assert modes[-1] & FAILURE
        gam = [st.state[1] for st in out[1:]]
        pp = [st.state[2] for st in out[1:]]
        assert all(b >= a for a, b in zip(gam, gam[1:])) and gam[0] > 0.0
        assert pp[-1] > pp[0] >= 300.0
        ev = [-(2.0 * st.strain[0] + st.strain[1]) for st in out[1:]]
        assert ev[1] > 0.0 and ev[-1] < ev[1]                   # contracts, then dilates
        assert abs(q_of(out[-1]) - DENSE.q_f(300.0)) <= 1e-9 * DENSE.q_f(300.0)


class TestTheTangent:

    def test_against_finite_differences(self):
        rnd = random.Random(26)
        kinds = set()
        for analysis_ in (m.PLANE_STRAIN, m.AXISYMMETRIC):
            for law in (law_of(soil(DENSE, psi=16.0)), law_of(COHESIVE, tension=5.0),
                        law_of(LOOSE, ocr=1.5)):
                for _ in range(25):
                    s0 = -rnd.uniform(30.0, 500.0)
                    shear = s0 * rnd.uniform(-0.1, 0.1) if analysis_ == m.PLANE_STRAIN else 0.0
                    stress = (s0 * rnd.uniform(0.45, 1.0), s0, s0 * rnd.uniform(0.45, 1.0),
                              shear)
                    if analysis_ == m.AXISYMMETRIC and rnd.random() < 0.5:
                        stress = (stress[0], s0, stress[0], 0.0)     # the triaxial corner
                    try:
                        state = law.integrate(stress, (0.0, 0.0, 0.0),
                                              (0.0,) * (4 if analysis_ == m.AXISYMMETRIC else 3)
                                              ).state
                    except ReturnMappingError:
                        continue
                    n = 4 if analysis_ == m.AXISYMMETRIC else 3
                    de = [rnd.uniform(-1.0, 1.0) * 2e-3 for _ in range(n)]
                    if analysis_ == m.AXISYMMETRIC:
                        de[3] = 0.0
                    try:
                        u = law.integrate(stress, state, tuple(de))
                    except ReturnMappingError:
                        continue
                    for mech in u.region.split("+"):
                        kinds.add(mech[0] if mech != "elastic" else "e")
                    h = 1e-7
                    idx = (0, 1, 2, 3) if n == 4 else (0, 1, 3)
                    cols = range(n) if n == 3 else (0, 1, 2)
                    for j in cols:
                        dp, dm = list(de), list(de)
                        dp[j] += h
                        dm[j] -= h
                        up = law.integrate(stress, state, tuple(dp)).stress
                        um = law.integrate(stress, state, tuple(dm)).stress
                        for i in range(n):
                            num = (up[idx[i]] - um[idx[i]]) / (2.0 * h)
                            assert abs(num - u.tangent[i][j]) <= 1e-6 * law.e_ur_ref, \
                                (u.region, i, j, num, u.tangent[i][j])
        assert {"H", "F", "C", "T", "e"} <= kinds, kinds


class TestTheInitialState:

    def test_on_the_cone_and_the_cap_by_ocr(self):
        law = law_of(soil(DENSE, psi=16.0), ocr=2.0)
        stress = (-120.0, -300.0, -120.0, 0.0)
        u = law.integrate(stress, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 0.0))
        assert u.mode == 0 and u.stress == stress
        assert abs(u.state[1] - DENSE.gamma(120.0, 180.0)) < 1e-15
        k = hs.constants(law)
        assert abs(u.state[2] - 2.0 * hs.p_eq(law, k, (-120.0, -120.0, -300.0))) < 1e-12
        # the same state integrates on: a small further load yields on the cone
        v = law.integrate(stress, u.state, (0.0, -1e-4, 0.0, 0.0))
        assert v.mode & SHEAR and not v.mode & CAP

    def test_the_refusals(self):
        law = law_of(COHESIVE)
        qf = COHESIVE.q_f(100.0)
        for stress, words in (((-100.0, -100.0 - 1.01 * qf, -100.0, 0.0), "failure"),
                              ((5.0, -1.0, 5.0, 0.0), "tension")):
            try:
                law.integrate(stress, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 0.0))
            except ReturnMappingError as err:
                assert words in str(err) and "not adjusted" in str(err)
            else:
                raise AssertionError(stress)
        # no stress at all: a point that starts at the origin
        u = law.integrate((0.0, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
        assert u.state == (1.0, 0.0, 0.0)


class TestInTheEngine:

    def test_the_specimen_is_the_point(self):
        legs = (lab.Leg((lab.STRESS, -200.0), (lab.STRAIN, -0.01), 4),
                lab.Leg((lab.STRESS, -200.0), (lab.STRAIN, -0.005), 3),
                lab.Leg((lab.STRESS, -200.0), (lab.STRAIN, -0.03), 4))
        law = law_of(soil(DENSE, psi=16.0))
        for analysis_ in (m.AXISYMMETRIC, m.PLANE_STRAIN):
            t = lab.Test(analysis_, -200.0, legs)
            point = lab.point_test(law, t)
            for element in ("T6", "Q8"):
                got = lab.compare(point, lab.element_test(law, t, element))
                assert got < 1e-8, (analysis_, element, got)

    def test_rust_hands_the_stage_to_the_reference(self):
        variants = _variants.available()
        assert "rust" in variants
        law = law_of(DENSE, ocr=1.5, tension=2.0)
        table = np.array([interface.material_row(law)])
        geometry = interface.Geometry(2, np.zeros((1, 3), np.int64), np.zeros((1, 3)),
                                      np.zeros((1, 3)), np.ones(1), np.zeros(1, np.int64),
                                      np.zeros(1, np.int64), np.zeros((1, 2)), table)
        prepared = variants["rust"].prepare(geometry)
        assert type(prepared) is type(solver.REFERENCE.prepare(geometry))
        assert prepared.materials == [law]
        assert int(table[0, 0]) == interface.HARDENING_SOIL == 10
        assert solver._material_of(table[0]) == law
        t = lab.Test(m.PLANE_STRAIN, -100.0, (lab.Leg((lab.STRESS, -100.0), (lab.STRAIN, -0.01),
                                                      4),))
        assert lab.compare(lab.element_test(law, t, "T6"),
                           lab.element_test(law, t, "T6", variant=variants["rust"])) < 1e-12


class TestTheRules:

    def test_the_parameters(self):
        good = law_of(DENSE)
        assert hs.hardening_soil_problems(good) == []
        for change, words in ((dict(e_ur_ref=0.0), "E_ur^ref > 0"), (dict(nu=0.5), "nu_ur < 0.5"),
                              (dict(power=1.5), "0 <= m <= 1"), (dict(p_ref=0.0), "p_ref > 0"),
                              (dict(cohesion=-1.0), "c >= 0"), (dict(phi=0.0), "0 < phi"),
                              (dict(psi=R(43.0)), "psi <= phi"), (dict(rf=1.0), "R_f < 1"),
                              (dict(tension=-1.0), "sigma_t >= 0"), (dict(e_i_ref=0.0), "E_i^ref"),
                              (dict(alpha=0.0), "alpha > 0"), (dict(ks_kc=1.0), "K_s/K_c > 1"),
                              (dict(ocr=0.9), "OCR >= 1"), (dict(s_min=0.0), "s_min > 0"),
                              (dict(phi=float("nan")), "finite")):
            assert any(words in w for w in hs.hardening_soil_problems(good.replace(**change))), \
                change

    def test_no_strength_reduction(self):
        try:
            reduction.reduced(law_of(DENSE), 1.5)
        except reduction.NotReducible as err:
            assert "Hardening Soil" in str(err)
        else:
            raise AssertionError("reduced")

    def test_elements_coupled_and_varying(self):
        law = law_of(DENSE)
        nodes = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
        stage = m.Stage(active=(True, True), restraints=(m.Restraint(0, True, True),
                                                       m.Restraint(1, False, True),
                                                       m.Restraint(3, True, False)))
        mid = ((0.5, 0.0), (1.0, 0.5), (0.5, 0.5), (0.0, 0.5), (0.5, 1.0))
        t6 = m.EngineModel(m.PLANE_STRAIN, nodes + mid, ((0, 1, 2, 4, 5, 6), (0, 2, 3, 6, 8, 7)),
                           (m.Material(law),), (0, 0), (stage,))
        assert m.problems(t6) == []
        t3 = m.EngineModel(m.PLANE_STRAIN, nodes, ((0, 1, 2), (0, 2, 3)), (m.Material(law),),
                           (0, 0), (stage,))
        assert "plasticity_not_validated" in {p.rule for p in m.problems(t3)}
        wet = m.Material(law, permeability=(1e-6, 1e-6, 0.0), undrained=True)
        assert "hardening_soil" in {p.rule for p in m.problems(
            m.EngineModel(**{**t3.__dict__, "materials": (wet,)}))}
        varying = m.Material(law, point_values=(("young", (1.0,) * 2),))
        assert "hardening_soil" in {p.rule for p in m.problems(
            m.EngineModel(**{**t3.__dict__, "materials": (varying,)}))}
        bad = m.Material(law.replace(alpha=-1.0))
        assert "material" in {p.rule for p in m.problems(
            m.EngineModel(**{**t6.__dict__, "materials": (bad,)}))}


class TestTheCalibration:

    @_fresh
    def test_it_gives_back_its_data_and_benz_internal_parameters(self):
        base = law_of(soil(DENSE, psi=16.0))
        targets = hc.Targets(30000.0, 30000.0, 0.40)
        got = hc.calibrate(base, targets)
        e50, eoed, k0 = hc.measured(got, 0.40)
        assert abs(e50 / 30000.0 - 1.0) < 1e-6 and abs(eoed / 30000.0 - 1.0) < 1e-6
        assert abs(k0 - 0.40) < 1e-6
        # Benz (2007), Table D.1, the dense sand: 65488, 1.47, 1.84
        assert abs(got.e_i_ref / 65488.0 - 1.0) < 5e-3
        assert abs(got.alpha - 1.47) < 0.01 and abs(got.ks_kc - 1.84) < 0.01
        # the other data move the internal parameters (rule 7)
        other = hc.calibrate(base, hc.Targets(30000.0, 25000.0, 0.45))
        assert abs(other.alpha - got.alpha) > 1e-2 and abs(other.ks_kc - got.ks_kc) > 1e-2


class TestRuleSeven:

    def test_every_parameter_moves_the_number(self):
        def run(law):
            legs = (lab.Leg((lab.STRESS, -50.0), (lab.STRAIN, -0.02), 10),
                    lab.Leg((lab.STRESS, -50.0), (lab.STRAIN, -0.01), 4))
            out = lab.point_test(law, lab.Test(m.AXISYMMETRIC, -50.0, legs))
            return np.array([o.strain[:2] + o.stress[:2] for o in out])
        base_law = law_of(soil(COHESIVE, psi=5.0), ocr=1.2, tension=2.0, s_min=40.0)
        base = run(base_law)
        moved = [base_law.replace(power=0.7), base_law.replace(rf=0.8),
                 base_law.replace(psi=R(10.0)), base_law.replace(ocr=1.5),
                 base_law.replace(s_min=60.0), base_law.replace(e_i_ref=25000.0),
                 base_law.replace(alpha=1.3), base_law.replace(ks_kc=2.2),
                 base_law.replace(e_ur_ref=40000.0), base_law.replace(nu=0.3),
                 base_law.replace(p_ref=80.0), base_law.replace(cohesion=15.0),
                 base_law.replace(phi=R(32.0))]
        for law in moved:
            got = run(law)
            assert np.max(np.abs(got - base) / (np.abs(base) + 1e-9)) > 1e-3, law
        # the tension cut-off: a stretch of every direction ends on the
        # cut-off, sigma_t (not above c cot phi = 17.3 kPa)
        for ts in (2.0, 6.0, 30.0):
            u = law_of(COHESIVE, tension=ts).integrate((-5.0, -5.0, -5.0, 0.0), (0.0, 0.0, 0.0),
                                                      (0.01, 0.01, 0.01, 0.0))
            want = min(ts, COHESIVE.cc)
            assert u.mode & TENSION and max(abs(x - want) for x in u.stress[:3]) < 1e-9, u
