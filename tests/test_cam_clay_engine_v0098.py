# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.98 (spec 023, part A) — modified Cam-Clay in the engine
(engine/reference/cam_clay.py), at a point (rule 8), against its source,
Potts and Zdravkovic (1999):

* **the lines of v - ln p'** (Eq. 7.35): an isotropic compression of a
  normally consolidated soil follows the virgin line, slope lambda, and
  hardens (the sign, D8); an unloading follows the swelling line, slope
  kappa, elastic;
* **the undrained test** (App. VII.2.2, Eqs. VII.29-VII.30): at constant
  volume the effective stress path is the source's with any step (D14);
* **the drained test** (App. VII.2.1): the closed form of
  tests/_cam_clay_023.py (its partial fractions against the quadrature of
  the rate), the law converging to it with order one (D9); the critical
  state: q / p' -> M with no change of volume; the peak and the dry side
  (mode DRY, D12);
* **the tangent** of the update is its derivative, elastic, wet and dry, G
  and nu, in plane strain and in axisymmetry;
* **the initial state** (D5, D7): v0 on the swelling line, OCR or p_c, the
  surface enlarged and marked, p' <= 0 and v <= 1 refused;
* **the units** (D3): the same test in kPa and in MPa gives the same strains;
* **in the engine**: the Rust variant hands the stage to the reference (kind
  7); the specimen of the bench is the point with T6 and Q8 (the validated
  ones, D16) in both analyses; the rules (D13, D14, D16);
* **rule 7**: every parameter and every option moves the number.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.integrate import quad

import _cam_clay_023 as cc
import _variants
from ogr_fem2d.engine import interface
from ogr_fem2d.engine import laboratory as lab
from ogr_fem2d.engine import model as m
from ogr_fem2d.engine.reference import cam_clay as ccm
from ogr_fem2d.engine.reference import reduction, solver
from ogr_fem2d.engine.reference.cam_clay import ModifiedCamClay
from ogr_fem2d.engine.reference.laws import DRY, SHEAR
from ogr_fem2d.engine.reference.mohr_coulomb import ReturnMappingError

#: the soil of Potts and Zdravkovic's Table 9.3 (and of case 065)
M, LAM, KAPPA, N = 1.2, 0.066, 0.0077, 1.788
G_LAW = ModifiedCamClay(M, LAM, KAPPA, N, 1.0, 20000.0, False, 1.0, 0.0)
NU_LAW = ModifiedCamClay(M, LAM, KAPPA, N, 1.0, 0.3, True, 1.0, 0.0)
SOIL_G = cc.Soil(M, LAM, KAPPA, N, g=20000.0)
SOIL_NU = cc.Soil(M, LAM, KAPPA, N, nu=0.3)


def _p(s):
    return -(s[0] + s[1] + s[2]) / 3.0


def _q(s):
    return abs(s[0] - s[1])


def _drained(law, p0, rows, n, control="load", ref=None):
    """The point's drained triaxial through the deviators ``rows`` (n steps
    each), from the isotropic p0: [(q, eps_a, eps_v)] at every row."""
    legs = []
    for i in range(1, len(rows)):
        axial = ((lab.STRESS, -(p0 + rows[i])) if control == "load"
                 else (lab.STRAIN, -ref[i][1]))
        legs.append(lab.Leg((lab.STRESS, -p0), axial, n))
    out = lab.point_test(law, lab.Test("axisymmetric", -p0, tuple(legs)))
    ends = [out[0]] + [o for o in out[1:] if o.step == n]
    return [(_q(o.stress), -o.strain[1], -(2.0 * o.strain[0] + o.strain[1])) for o in ends], out


def _errors(got, ref):
    big = max(abs(r[2]) for r in ref)
    return (max(abs(g[0] - r[0]) / max(abs(r[0]), 1.0) for g, r in zip(got[1:], ref[1:])),
            max(abs(g[1] - r[1]) / abs(r[1]) for g, r in zip(got[1:], ref[1:])),
            max(abs(g[2] - r[2]) / big for g, r in zip(got[1:], ref[1:])))


class TestTheLinesOfVLnP:

    def test_virgin_compression_and_swelling(self):
        law = G_LAW
        t = lab.Test("axisymmetric", -200.0,
                     (lab.Leg((lab.STRESS, -600.0), (lab.STRESS, -600.0), 2000),
                      lab.Leg((lab.STRESS, -300.0), (lab.STRESS, -300.0), 2000)))
        out = lab.point_test(law, t)
        loaded, unloaded = out[2000], out[-1]
        pc, v, epv, mark = loaded.state
        # on the virgin line (Eq. 7.35), hardened to the stress (D8)
        assert abs(pc - 600.0) < 1e-9 * 600.0 and epv > 0.0 and mark == 0.0
        # (second order in the step: 4e-6 with 500 steps, 1e-6 with 2000)
        assert abs(v - (N - LAM * math.log(600.0))) < 2e-6
        # the swelling line: slope kappa, elastic, p_c kept
        assert abs((unloaded.state[1] - v) / math.log(600.0 / 300.0) - KAPPA) < 1e-5
        assert unloaded.state[0] == pc and unloaded.state[2] == epv
        # the volumetric strain is that of the change of v (d eps_v = -dv / v)
        ev = -(loaded.strain[0] * 2 + loaded.strain[1])
        assert abs(ev - math.log((N - LAM * math.log(200.0)) / v)) < 1e-6

    def test_the_sign_of_the_mode(self):
        s0 = (-200.0, -200.0, -200.0, 0.0)
        up = ccm.update(G_LAW, s0, (), (-1e-3, -1e-3, -1e-3, 0.0))
        down = ccm.update(G_LAW, s0, (), (1e-3, 1e-3, 1e-3, 0.0))
        assert up.mode == SHEAR and up.state[0] > 200.0 and up.region == "wet"
        assert down.mode == 0 and down.state[0] == 200.0 and _p(down.stress) < 200.0


class TestTheUndrainedTest:

    def test_the_effective_stress_path_with_any_step(self):
        for law, p0, pc0 in ((NU_LAW, 200.0, 200.0), (G_LAW.replace(ocr=2.0), 100.0, 200.0),
                             (NU_LAW.replace(ocr=5.0), 100.0, 500.0)):
            soil = cc.Soil(M, LAM, KAPPA, N)
            for steps in (1, 10):
                t = lab.Test("axisymmetric", -p0, tuple(
                    lab.Leg((lab.STRAIN, e / 2.0), (lab.STRAIN, -e), steps)
                    for e in (0.002, 0.01, 0.05, 0.2)))
                worst = 0.0
                for o in lab.point_test(law, t)[1:]:
                    p, q = _p(o.stress), _q(o.stress)
                    if o.state[2] != 0.0:          # on the surface: the path of VII.30
                        worst = max(worst, abs(q - cc.undrained_q(soil, p0, pc0, p)) / q)
                    else:                          # inside: vertical (dp' = 0)
                        worst = max(worst, abs(p - p0) / p0)
                assert worst < 1e-9, (law, steps, worst)

    def test_it_goes_to_the_critical_state(self):
        t = lab.Test("axisymmetric", -200.0, (lab.Leg((lab.STRAIN, 0.25), (lab.STRAIN, -0.5), 400),))
        last = lab.point_test(NU_LAW, t)[-1]
        assert abs(_q(last.stress) / _p(last.stress) - M) < 1e-4


class TestTheDrainedTest:

    def test_the_partial_fractions(self):
        def rate(e, k=3.0):
            return 2.0 * e / (M * M - e * e) * (1.0 / (k - e) + 2.0 * e / (M * M + e * e))
        for e0, e1 in ((0.0, 0.5), (0.3, 1.1), (1.1, 1.19), (1.48, 1.25)):
            assert abs(cc._eq_plastic(SOIL_G, e0, e1, 3.0)
                       - quad(rate, e0, e1, epsabs=1e-13)[0]) < 1e-10

    def test_the_reference_converges(self):
        rows = cc.drained_rows(SOIL_G, 200.0, 200.0)
        a = cc.drained(SOIL_G, 200.0, 200.0, rows, 500)
        b = cc.drained(SOIL_G, 200.0, 200.0, rows, 1000)
        assert max(abs(x[1] - y[1]) / y[1] for x, y in zip(a[1:], b[1:])) < 1e-5

    def test_the_law_converges_to_it_with_order_one(self):
        for law, soil, p0, pc0 in ((G_LAW, SOIL_G, 200.0, 200.0),
                                   (NU_LAW.replace(ocr=2.0), SOIL_NU, 100.0, 200.0)):
            rows = cc.drained_rows(soil, p0, pc0)
            ref = cc.drained(soil, p0, pc0, rows, 1000)
            e4 = _errors(_drained(law, p0, rows, 4)[0], ref)
            e8 = _errors(_drained(law, p0, rows, 8)[0], ref)
            assert e4[0] < 1e-9 and 1.8 < e4[1] / e8[1] < 2.2, (e4, e8)
            d4 = _errors(_drained(law, p0, rows, 4, "displacement", ref)[0], ref)
            d8 = _errors(_drained(law, p0, rows, 8, "displacement", ref)[0], ref)
            assert d4[1] < 1e-12 and 1.7 < d4[0] / d8[0] < 2.3, (d4, d8)

    def test_the_peak_and_the_dry_side(self):
        law = NU_LAW.replace(ocr=5.0)
        rows = cc.drained_rows(SOIL_NU, 100.0, 500.0)
        ref = cc.drained(SOIL_NU, 100.0, 500.0, rows, 1000)
        got, out = _drained(law, 100.0, rows, 8, "displacement", ref)
        errors = _errors(got, ref)
        assert errors[0] < 0.005 and errors[2] < 0.01, errors
        peak = max(range(len(got)), key=lambda i: got[i][0])
        assert peak == 4 and got[-1][0] < 0.75 * got[peak][0] and got[-1][2] < 0.0
        last, past = out[-1], out[6 * 8]
        assert last.state[0] < 500.0 and last.state[2] < 0.0         # softened, dilated
        assert ccm.update(law, past.stress, past.state, (0.0, -1e-4, 0.0, 0.0)).mode == SHEAR | DRY

    def test_the_critical_state(self):
        t = lab.Test("axisymmetric", -200.0, (lab.Leg((lab.STRESS, -200.0), (lab.STRAIN, -1.0), 2000),))
        out = lab.point_test(G_LAW, t)
        a, b = out[-2], out[-1]
        assert abs(_q(b.stress) / _p(b.stress) - M) < 1e-3
        dv = -(2 * (b.strain[0] - a.strain[0]) + b.strain[1] - a.strain[1])
        assert abs(dv) < 1e-3 * abs(b.strain[1] - a.strain[1])


class TestTheTangent:

    def test_against_finite_differences(self):
        h = 1e-8
        cases = []
        for law in (G_LAW.replace(ocr=1.5), NU_LAW.replace(ocr=1.5)):
            for s in ((-150.0, -220.0, -160.0, 30.0), (-100.0, -100.0, -100.0, 0.0)):
                for e in ((-1e-3, -2e-3, 4e-4), (2e-3, 1e-3, -1e-3), (-5e-3, -5e-3, -5e-3, 1e-3),
                          (1e-3, -3e-3, 0.0, 5e-4), (1e-3, -6e-3, 1e-3, 0.0)):
                    cases.append((law, s, e))
        dry = NU_LAW.replace(ocr=5.0)
        s, st = (-100.0, -393.0, -100.0, 0.0), (480.0, 1.39, -1e-3, 0.0)
        cases += [(dry, s, (0.0, -1e-4, 0.0, 0.0)), (dry, s, (0.0, -1e-3, 0.0, 0.0)),
                  (dry, s, (1e-4, -1e-3, 2e-4))]
        regions = set()
        for law, s, e in cases:
            state = st if law is dry else ()
            r = ccm.update(law, s, state, e)
            regions.add(r.region)
            rows = (0, 1, 2, 3) if len(e) == 4 else (0, 1, 3)
            for j in range(len(e)):
                up = list(e)
                down = list(e)
                up[j] += h
                down[j] -= h
                a = ccm.update(law, s, state, up).stress
                b = ccm.update(law, s, state, down).stress
                for ii, i in enumerate(rows):
                    fd = (a[i] - b[i]) / (2 * h)
                    assert abs(fd - r.tangent[ii][j]) < 1e-5 * max(1.0, abs(fd)) * 1e3, \
                        (law, s, e, i, j, fd, r.tangent[ii][j])
        assert regions == {"elastic", "wet", "dry"}


class TestTheInitialState:

    def test_v0_ocr_pc_and_the_enlarged_surface(self):
        s0 = (-100.0, -100.0, -100.0, 0.0)
        pc, v, epv, mark = ccm.initial_state(G_LAW.replace(ocr=2.0), s0)
        assert pc == 200.0 and mark == 0.0 and epv == 0.0
        assert abs(v - (N - LAM * math.log(200.0) + KAPPA * math.log(2.0))) < 1e-15
        assert ccm.initial_state(G_LAW.replace(ocr=0.0, preconsolidation=350.0), s0)[0] == 350.0
        # K0 = 0.5 with OCR = 1: outside, enlarged to the surface through it
        k0 = (-50.0, -100.0, -50.0, 0.0)
        pc, _v, _e, mark = ccm.initial_state(G_LAW, k0)
        p, q2 = 200.0 / 3.0, 50.0 ** 2
        assert mark == 1.0 and abs(pc - (p + q2 / (M * M * p))) < 1e-12 * pc
        # with a larger OCR it is inside and not marked
        assert ccm.initial_state(G_LAW.replace(ocr=1.5), k0)[3] == 0.0

    def test_what_is_refused(self):
        try:
            ccm.update(G_LAW, (10.0, -5.0, 0.0, 0.0), (), (0.0, 0.0, 0.0))
        except ReturnMappingError as err:
            assert "not compressive" in str(err)
        else:
            raise AssertionError("p' <= 0 integrated")
        try:
            ccm.initial_state(G_LAW.replace(ocr=0.0, preconsolidation=1e6), (-1.0, -1.0, -1.0, 0.0))
        except ReturnMappingError as err:
            assert "specific volume" in str(err)
        else:
            raise AssertionError("v <= 1 accepted")


class TestTheUnits:

    def test_kpa_and_mpa(self):
        def legs(unit):
            return (lab.Leg((lab.STRESS, -200.0 / unit), (lab.STRESS, -450.0 / unit), 30),
                    lab.Leg((lab.STRESS, -200.0 / unit), (lab.STRAIN, -0.05), 30))
        for law in (G_LAW, NU_LAW.replace(ocr=0.0, preconsolidation=260.0)):
            kpa = lab.point_test(law, lab.Test("axisymmetric", -200.0, legs(1.0)))
            mpa_law = law.replace(p_ref=law.p_ref / 1000.0, preconsolidation=law.preconsolidation
                                  / 1000.0, shear=law.shear / (1.0 if law.constant_nu else 1000.0))
            mpa = lab.point_test(mpa_law, lab.Test("axisymmetric", -0.2, legs(1000.0)))
            for a, b in zip(kpa, mpa):
                assert max(abs(x - y) for x, y in zip(a.strain, b.strain)) < 1e-12
                assert max(abs(x - 1000.0 * y) for x, y in zip(a.stress, b.stress)) < 1e-9


class TestInTheEngine:

    def test_the_specimen_is_the_point(self):
        legs = (lab.Leg((lab.STRESS, -100.0), (lab.STRESS, -220.0), 3),
                lab.Leg((lab.STRESS, -100.0), (lab.STRAIN, -0.02), 3),
                lab.Leg((lab.STRESS, -60.0), (lab.STRAIN, -0.015), 3))
        for law in (G_LAW.replace(ocr=2.0), NU_LAW.replace(ocr=5.0)):
            for analysis_ in ("axisymmetric", "plane_strain"):
                t = lab.Test(analysis_, -100.0, legs)
                point = lab.point_test(law, t)
                for element in ("T6", "Q8"):          # the validated ones (D16)
                    got = lab.compare(point, lab.element_test(law, t, element))
                    assert got < 1e-8, (law, analysis_, element, got)

    def test_rust_hands_the_stage_to_the_reference(self):
        variants = _variants.available()
        assert "rust" in variants
        table = np.array([interface.material_row(NU_LAW)])
        geometry = interface.Geometry(2, np.zeros((1, 3), np.int64), np.zeros((1, 3)),
                                      np.zeros((1, 3)), np.ones(1), np.zeros(1, np.int64),
                                      np.zeros(1, np.int64), np.zeros((1, 2)), table)
        prepared = variants["rust"].prepare(geometry)
        assert type(prepared) is type(solver.REFERENCE.prepare(geometry))
        assert int(table[0, 0]) == interface.CAM_CLAY == 7
        assert solver._material_of(table[0]) == NU_LAW
        assert solver._material_of(np.array(interface.material_row(G_LAW))) == G_LAW

    def test_the_specimen_by_rust_is_the_same(self):
        t = lab.Test("plane_strain", -100.0, (lab.Leg((lab.STRESS, -100.0), (lab.STRAIN, -0.01), 4),))
        law = G_LAW.replace(ocr=2.0)
        rust = _variants.available()["rust"]
        # the same integration; the linear solver is Rust's
        assert lab.compare(lab.element_test(law, t, "T6"),
                           lab.element_test(law, t, "T6", variant=rust)) < 1e-12


class TestTheRules:

    def test_the_parameters(self):
        assert ccm.cam_clay_problems(G_LAW) == [] and ccm.cam_clay_problems(NU_LAW) == []
        for change, words in ((dict(m=0.0), "M > 0"), (dict(kappa=0.07), "kappa < lambda"),
                              (dict(n=1.0), "N > 1"), (dict(p_ref=0.0), "p_ref"),
                              (dict(shear=0.0), "G > 0"), (dict(ocr=0.5), "OCR >= 1"),
                              (dict(ocr=0.0), "one of the two"),
                              (dict(preconsolidation=100.0), "one of the two"),
                              (dict(lam=float("nan")), "finite")):
            assert any(words in w for w in ccm.cam_clay_problems(G_LAW.replace(**change))), change
        assert any("nu < 0.5" in w for w in ccm.cam_clay_problems(NU_LAW.replace(shear=0.5)))

    def test_no_strength_reduction(self):
        try:
            reduction.reduced(G_LAW, 1.5)
        except reduction.NotReducible as err:
            assert "Cam-Clay" in str(err)
        else:
            raise AssertionError("reduced")

    def test_elements_infinite_coupled_and_varying(self):
        nodes = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
        stage = m.Stage(active=(True, True), restraints=(m.Restraint(0, True, True),
                                                       m.Restraint(1, False, True),
                                                       m.Restraint(3, True, False)))
        mid = ((0.5, 0.0), (1.0, 0.5), (0.5, 0.5), (0.0, 0.5), (0.5, 1.0))
        t6 = m.EngineModel(m.PLANE_STRAIN, nodes + mid, ((0, 1, 2, 4, 5, 6), (0, 2, 3, 6, 8, 7)),
                           (m.Material(G_LAW),), (0, 0), (stage,))
        assert m.problems(t6) == []
        t3 = m.EngineModel(m.PLANE_STRAIN, nodes, ((0, 1, 2), (0, 2, 3)), (m.Material(G_LAW),),
                           (0, 0), (stage,))
        assert "plasticity_not_validated" in {p.rule for p in m.problems(t3)}
        far = m.EngineModel(**{**t3.__dict__, "infinites": (m.Infinite((0, 1), 0),),
                               "infinite_pole": (0.5, 0.5)})
        assert "cam_clay" in {p.rule for p in m.problems(far)}
        wet = m.Material(G_LAW, permeability=(1e-6, 1e-6, 0.0), undrained=True)
        assert "cam_clay" in {p.rule for p in m.problems(
            m.EngineModel(**{**t3.__dict__, "materials": (wet,)}))}
        varying = m.Material(G_LAW, point_values=(("m", (1.0,) * 2),))
        assert "cam_clay" in {p.rule for p in m.problems(
            m.EngineModel(**{**t3.__dict__, "materials": (varying,)}))}


class TestRuleSeven:

    def test_every_parameter_and_option_moves_the_number(self):
        legs = (lab.Leg((lab.STRESS, -100.0), (lab.STRESS, -150.0), 10),
                lab.Leg((lab.STRESS, -100.0), (lab.STRAIN, -0.03), 20))

        def run(law):
            out = lab.point_test(law, lab.Test("axisymmetric", -100.0, legs))
            return np.array([o.strain[:2] + o.stress[:2] for o in out])
        base_law = G_LAW.replace(ocr=1.6)
        base = run(base_law)
        moved = [base_law.replace(**{name: getattr(base_law, name) * 1.1})
                 for name in ("m", "lam", "kappa", "n", "p_ref", "shear", "ocr")]
        moved += [base_law.replace(ocr=0.0, preconsolidation=175.0),       # p_c, not OCR
                  base_law.replace(constant_nu=True, shear=0.25)]          # nu, not G
        for law in moved:
            got = run(law)
            assert np.max(np.abs(got - base) / (np.abs(base) + 1e-9)) > 1e-3, law
