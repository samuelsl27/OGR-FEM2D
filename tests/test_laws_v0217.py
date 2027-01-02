# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.217 (spec 042, part E; D28-D31; rule 8) — what three laws gained, at a
Gauss point, and the constant-volume specimen.

The sources, read on the page: Hoek and Martin (2014), pp. 291-292 and Fig.
10 (the tension cut-off of a rock); Duncan et al. (1980), Eq. (12), p. 32, and
Figs. 13-14, pp. 31 and 33 (the friction angle that falls with sigma_3);
Potts and Zdravkovic (1999), Eqs. (VII.14)-(VII.20) and Table 9.3, p. 263
(Cam-Clay with G = g p0').

Invariants protected:

* **Hoek-Brown with a cut-off**: with associated flow the return is the point
  of the admissible set closest to the trial in the energy of D^-1, found by a
  minimiser that knows nothing of the regions; every region is visited; with
  the cut-off at the apex the law is the one without it, bit for bit; the
  tangent is the numerical derivative; the uniaxial tension breaks at
  sigma_t; the residual law has the least of sigma_t and its apex;
* **the rule of Fig. 10**: 8.62 + 0.7 m_i;
* **Duncan-Chang**: phi of Eq. (12) at the three pressures of Fig. 13, and
  the strength 2 sigma_3 sin phi / (1 - sin phi) with it; no drop, the law of
  before bit for bit; the gradient of the modulus is the numerical derivative;
  c > 0 with a drop, refused;
* **Cam-Clay with G = g p_c**: the specimen of Table 9.3 within 1 % of the
  published values (case 103); the tangent is the numerical derivative;
* **the constant volume with both directions controlled by strain**: the
  specimen (an element of the mesh, every degree of freedom prescribed) gives
  the point (entry 024-07).

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
import random
from dataclasses import replace

import numpy as np
from scipy.optimize import minimize

from validacion import registro  # spec 032, D9: what each case measures

import _cases_042 as c042
from ogr_fem2d.engine import interface
from ogr_fem2d.engine import laboratory as lab
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.reference import cam_clay as cc
from ogr_fem2d.engine.reference import duncan_chang as dc
from ogr_fem2d.engine.reference import hoek_brown as hb
from ogr_fem2d.engine.reference import hoek_brown_tension as hbt
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.laws import RESIDUAL, SHEAR, TENSION

E, NU = 5000.0, 0.25

#: sigma_ci 50, m_b 2, s 0.004: apex at 0.1
PLAIN = hb.HoekBrown(E, NU, 50.0, 2.0, 0.004, 0.55, 2.0)


def _cut(tension, **kw):
    base = replace(PLAIN, **kw)
    return hbt.HoekBrownTension(base.young, base.poisson, base.sigma_ci, base.mb, base.s, base.a,
                                base.mg, base.residual_mb, base.residual_s, base.residual_a,
                                tension)


def _closest(law, trial):
    """The point of the admissible set closest to ``trial`` in the energy of
    D^-1, by SLSQP from several starts: every f(sigma_i, sigma_j) <= 0 and
    every sigma_i <= sigma_t."""
    def energy(x):
        d = np.asarray(trial) - x
        return ((1.0 + law.poisson) * (d @ d) - law.poisson * d.sum() ** 2)

    def inside(x):
        out = []
        for i in range(3):
            out.append(law.tension - x[i])
            for j in range(3):
                if i != j:
                    base = max(law.s - law.mb * x[i] / law.sigma_ci, 0.0)
                    out.append(law.sigma_ci * base ** law.a - (x[i] - x[j]))
        return np.array(out)

    best = None
    for start in (np.full(3, min(law.tension, min(trial))), np.minimum(trial, law.tension),
                  np.full(3, law.tension - 1.0)):
        r = minimize(energy, start, constraints={"type": "ineq", "fun": inside}, method="SLSQP",
                     options={"ftol": 1e-16, "maxiter": 500})
        if min(inside(r.x)) > -1e-7 and (best is None or r.fun < best.fun):
            best = r
    return best.x, energy


def _trials(n, seed=3):
    rng = random.Random(seed)
    for _ in range(n):
        m = rng.uniform(-4.0, 3.0)
        yield sorted((m + rng.uniform(-6.0, 6.0) for _ in range(3)), reverse=True)


def _tangent_error(law, stress, state, d):
    out = law.integrate(stress, state, d)
    h = 1e-9
    num = np.zeros((3, 3))
    for j in range(3):
        up, lo = list(d), list(d)
        up[j] += h
        lo[j] -= h
        a, b = (law.integrate(stress, state, x).stress for x in (up, lo))
        num[:, j] = [(a[i] - b[i]) / (2 * h) for i in (0, 1, 3)]
    return np.abs(np.array(out.tangent) - num).max() / E, out

PA = 101.325

PSI = 6.894757

#: the shell of Oroville, Fig. 14: phi_0 55.6 deg, 10.5 deg a log cycle
OROVILLE = dc.DuncanChang(3780.0, 3780.0, 0.19, 0.76, 0.0, math.radians(55.6), PA, 100.0, 0.3,
                          phi_drop=math.radians(10.5))

#: Table 9.3 of Potts and Zdravkovic (1999), p. 263 (case 103)
CASE = c042.case("103")
_D = CASE["material"]
CLAY = cc.ModifiedCamClay(_D["M_J"] * math.sqrt(3.0), _D["lambda"], _D["kappa"], _D["N"],
                          _D["p_ref"], _D["G_entre_pc"], False, _D["OCR"], 0.0, of_size=True)


class TestHoekBrownTension:
    def test_the_return_of_the_cut_off_is_the_closest_admissible_point(self):
        law = _cut(0.03)
        seen = set()
        for trial in _trials(400):
            s, region, _p = law.principal_update(tuple(trial))
            seen.add(region)
            if region in ("elastic", "surface", "l1", "l2"):
                assert s[0] <= law.tension + 1e-9, (trial, region)
                continue
            x, energy = _closest(law, trial)
            assert s[0] == law.tension
            assert hb.yield_function(law, s[0], s[2]) <= 1e-7, (trial, region, s)
            # nothing admissible is closer, and the minimiser finds the same point
            assert energy(np.array(s)) <= energy(x) * (1.0 + 1e-6) + 1e-9, (trial, region, s, x)
            assert np.allclose(s, x, atol=2e-3), (trial, region, s, x)
        assert seen >= {"t1", "t12", "t123", "t1_surface", "t12_l1", "surface", "elastic"}, seen

    def test_the_edge_l2_with_the_cut_off(self):
        # sigma_2 = sigma_3 pressed against the criterion and sigma_1 in tension
        law = _cut(0.03)
        trial = (5.95, -0.1, -0.1)
        s, region, _p = law.principal_update(trial)
        assert region == "t1_l2", region
        x, energy = _closest(law, trial)
        assert np.allclose(s, x, atol=2e-3) and s[1] == s[2]

    def test_the_cut_off_at_the_apex_changes_nothing(self):
        for base in (PLAIN, replace(PLAIN, mg=1.0), replace(PLAIN, a=0.5)):
            law = _cut(base.apex, mg=base.mg, a=base.a)
            for trial in _trials(200, seed=5):
                d = [(t - 0.0) for t in trial]
                a = hb._principal_update(base, tuple(d))
                b = law.principal_update(tuple(d))
                assert a == b, (trial, a, b)

    def test_the_tangent_of_the_cut_off(self):
        law = _cut(0.03, mg=1.0)
        rng = random.Random(11)
        regions = set()
        for _ in range(200):
            start = (rng.uniform(-2, 0), rng.uniform(-2, 0), rng.uniform(-2, 0),
                     rng.uniform(-0.3, 0.3))
            d = tuple(rng.uniform(-1e-3, 1.5e-3) for _ in range(3))
            err, out = _tangent_error(law, start, (), d)
            regions.add(out.region)
            assert err < 2e-4, (start, d, out.region, err)
        assert regions >= {"t1", "t1_surface", "elastic"}, regions

    def test_the_uniaxial_tension_breaks_at_the_cut_off(self):
        law = _cut(0.03)
        t = lab.Test(em.AXISYMMETRIC, 0.0, (lab.Leg((lab.STRESS, 0.0), (lab.STRAIN, 1e-4), 20),))
        path = lab.point_test(law, t)
        assert abs(path[-1].stress[1] - 0.03) < 1e-9
        plain = lab.point_test(PLAIN, t)[-1].stress[1]
        # without it, the criterion's own uniaxial tension: sigma_1 with sigma_3 = 0
        assert plain > 0.08 and abs(hb.yield_function(PLAIN, plain, 0.0)) < 1e-6

    def test_the_residual_law_has_the_least_of_the_cut_off_and_its_apex(self):
        law = _cut(0.03, residual_mb=2.0, residual_s=0.0004, residual_a=0.55)
        d = (1e-3, 0.0, 0.0)
        first = law.integrate((0.0, 0.0, 0.0, 0.0), (0.0,), d)
        assert first.mode & TENSION and abs(max(first.stress[:3]) - 0.03) < 1e-12
        after = law.integrate((0.0, 0.0, 0.0, 0.0), (1.0,), d)
        assert after.mode & RESIDUAL and max(after.stress[:3]) <= 0.01 + 1e-12
        assert law.residual().tension == law.residual().apex == 0.01
        # a cut-off below the residual apex is the one that stays
        assert _cut(0.005, residual_mb=2.0, residual_s=0.0004,
                    residual_a=0.55).residual().tension == 0.005

    def test_the_modes_of_the_cut_off(self):
        law = _cut(0.03)
        assert law.principal_update((1.0, -1.0, -1.0))[1] == "t1"
        assert hb.MODES["t1"] == TENSION and hb.MODES["t1_surface"] == TENSION | SHEAR

    def test_the_rule_of_hoek_and_martin(self):
        # Fig. 10, p. 292: a rock of m_i = 15, sigma_ci / |sigma_t| = 19.12
        assert math.isclose(100.0 / hbt.intact_tension(100.0, 15.0), 19.12, rel_tol=1e-12)

    def test_the_cut_off_out_of_its_range_is_refused(self):
        assert hbt.hoek_brown_tension_problems(_cut(0.2))
        assert hbt.hoek_brown_tension_problems(_cut(-0.01))
        assert not hbt.hoek_brown_tension_problems(_cut(0.0))
        assert not hbt.hoek_brown_tension_problems(_cut(0.1))

    def test_the_rows_go_and_come_back(self):
        laws = (_cut(0.03, residual_mb=2.0, residual_s=0.0004, residual_a=0.55), _cut(0.0),
                OROVILLE, CLAY)
        for law in laws:
            row = [float(law.KIND)] + list(law.table_row())
            row += [0.0] * (interface.MATERIAL_WIDTH - len(row))
            assert len(row) == interface.MATERIAL_WIDTH
            assert solver.LAWS[int(row[0])].from_row(row) == law
            assert int(row[0]) in interface.PYTHON_ONLY


class TestDuncanChangAngle:
    def test_the_friction_angle_of_oroville(self):
        # Fig. 13: 125, 250 and 425 psi; the line of Fig. 14 passes within 0.5 deg
        for psi, measured in ((125.0, 45.5), (250.0, 43.0), (425.0, 40.0)):
            phi, slope = dc.friction(OROVILLE, psi * PSI)
            assert abs(math.degrees(phi) - measured) < 0.5, (psi, math.degrees(phi))
            sin = math.sin(phi)
            # Eq. (6) with c = 0, and its slope by differences
            s3 = psi * PSI
            assert math.isclose(dc.strength(OROVILLE, s3), 2 * s3 * sin / (1 - sin), rel_tol=1e-14)
            h = 1e-3
            num = (dc.strength(OROVILLE, s3 + h) - dc.strength(OROVILLE, s3 - h)) / (2 * h)
            assert math.isclose(dc.strength_slope(OROVILLE, s3)[1], num, rel_tol=1e-6)
            assert slope < 0.0
        assert math.isclose(dc.friction(OROVILLE, PA)[0], math.radians(55.6), rel_tol=1e-14)
        assert math.isclose(dc.friction(OROVILLE, 10 * PA)[0], math.radians(45.1), rel_tol=1e-12)

    def test_the_bounds_of_the_friction_angle(self):
        least, most = dc.friction_range(OROVILLE.phi_drop)
        assert dc.friction(OROVILLE, 1e-9)[0] == most
        assert dc.friction(OROVILLE, 1e12)[0] == least
        assert dc.friction(OROVILLE, 0.0)[0] == OROVILLE.phi

    def test_the_strength_never_falls_as_the_confinement_grows(self):
        # v0.0.218: with the equation as it is, 665 kPa at pa / 2000 and 62 at pa / 250
        for law in (OROVILLE, replace(OROVILLE, phi=math.radians(42.0), phi_drop=math.radians(20.0))):
            least, most = dc.friction_range(law.phi_drop)
            for phi in (least, most):       # the tangent of the envelope is level at both ends
                assert math.isclose(math.tan(phi) * (1.0 - math.sin(phi)),
                                    law.phi_drop / math.log(10.0), rel_tol=1e-9)
            qs = [dc.strength(law, PA * 10.0 ** (k / 10.0)) for k in range(-80, 81)]
            assert all(b >= a for a, b in zip(qs, qs[1:]))
            assert qs[0] < 1e-3                          # a soil with no cohesion
        # within the pressures of the tests nothing moves it
        assert math.isclose(math.degrees(dc.friction(OROVILLE, 125.0 * PSI)[0]),
                            55.6 - 10.5 * math.log10(125.0 * PSI / PA), rel_tol=1e-12)

    def test_the_triaxial_test_reaches_the_strength_of_its_confinement(self):
        for s3 in (200.0, 2000.0):
            t = lab.Test(em.AXISYMMETRIC, -s3,
                         (lab.Leg((lab.STRESS, -s3), (lab.STRAIN, -0.6), 600),))
            # a modulus past failure small enough not to add to the strength
            path = lab.point_test(replace(OROVILLE, failure_modulus=1.0), t)
            q = path[-1].stress[0] - path[-1].stress[1]
            without = dc.strength(replace(OROVILLE, phi_drop=0.0), s3)
            qf = dc.strength(OROVILLE, s3)
            assert abs(q / qf - 1.0) < 0.03, (s3, q, qf)
            assert abs(without / qf - 1.0) > 0.08

    def test_the_modulus_with_the_drop_has_its_gradient(self):
        law = OROVILLE
        for s1, s3 in ((600.0, 200.0), (3000.0, 1000.0)):
            m0 = dc.modulus(law, s1, s3, 0.0)
            assert m0 is not None
        stress, state = (-400.0, -900.0, -500.0, 60.0), (0.0,) * law.n_state
        d = (1e-4, -4e-4, 2e-4)
        out = law.integrate(stress, state, d)
        h, num = 1e-7, np.zeros((3, 3))
        for j in range(3):
            up, lo = list(d), list(d)
            up[j] += h
            lo[j] -= h
            a, b = (law.integrate(stress, state, x).stress for x in (up, lo))
            num[:, j] = [(a[i] - b[i]) / (2 * h) for i in (0, 1, 3)]
        assert np.abs(np.array(out.tangent) - num).max() / np.abs(num).max() < 1e-5

    def test_a_drop_with_cohesion_is_refused(self):
        assert not dc.duncan_chang_problems(OROVILLE)
        assert dc.duncan_chang_problems(replace(OROVILLE, cohesion=5.0))
        assert dc.duncan_chang_problems(replace(OROVILLE, phi_drop=-0.1))
        # a drop with which phi_0 itself is out of the range, or with no range at all
        for drop, phi in ((25.0, 70.0), (40.0, 38.0)):
            assert dc.duncan_chang_problems(replace(OROVILLE, phi=math.radians(phi),
                                                    phi_drop=math.radians(drop)))


class TestCamClayShear:
    @registro.caso("103-triaxial-cam-clay-g-proporcional")
    def test_case_103(self):
        x = CASE["modelo"]
        t = lab.Test(em.AXISYMMETRIC, -x["p0"], (lab.Leg(
            (lab.STRESS, -x["p0"]), (lab.STRAIN, -x["eps_a"]), x["escalones"]),))
        path = lab.point_test(CLAY, t)
        last = path[-1]
        q = last.stress[0] - last.stress[1]
        ev = -(2.0 * last.strain[0] + last.strain[1])
        for got, c in zip((q, ev), CASE["comparaciones"]):
            assert abs(got / c["valor"] - 1.0) < CASE["tolerancia_relativa"], (c["magnitud"], got)

    def test_the_soil_unloads_with_the_shear_modulus_of_its_surface(self):
        # v0.0.218: case 103 comes out within its tolerance with a constant G too
        # (q and eps_v at 20 % are those of the surface and the flow rule); what G
        # is shows in an unloading, that is elastic: 3 G = d q / d eps_s, with p_c
        # the surface through the point that unloads, p (1 + (q / (M p))^2)
        x = CASE["modelo"]
        load = lab.Leg((lab.STRESS, -x["p0"]), (lab.STRAIN, -x["eps_a"]), x["escalones"])
        back = lab.Leg((lab.STRESS, -x["p0"]), (lab.STRAIN, -x["eps_a"] + 5e-4), 5)
        ratios = {}
        for name, law in (("size", CLAY), ("constant", replace(CLAY, of_size=False, shear=2e4))):
            path = lab.point_test(law, lab.Test(em.AXISYMMETRIC, -x["p0"], (load, back)))
            a, b = path[x["escalones"]], path[-1]
            q = [s.stress[0] - s.stress[1] for s in (a, b)]
            shear = [2.0 / 3.0 * (s.strain[0] - s.strain[1]) for s in (a, b)]
            p = -(2.0 * a.stress[0] + a.stress[1]) / 3.0
            size = p * (1.0 + (q[0] / (p * law.m)) ** 2)
            assert size > 3.0 * x["p0"]                         # it has hardened
            ratios[name] = (q[1] - q[0]) / (3.0 * (shear[1] - shear[0])) / size
        assert math.isclose(ratios["size"], CLAY.shear, rel_tol=1e-9)
        assert ratios["constant"] < 0.35 * CLAY.shear

    def test_the_specimen_of_case_103(self):
        t = lab.Test(em.AXISYMMETRIC, -200.0,
                     (lab.Leg((lab.STRESS, -200.0), (lab.STRAIN, -0.20), 20),))
        path = lab.point_test(CLAY, t)
        for element in ("T6", "Q8"):
            assert lab.compare(path, lab.element_test(CLAY, t, element)) < 1e-8

    def test_the_tangent_of_cam_clay_with_the_shear_of_the_size(self):
        for start, pc in (((-120.0, -200.0, -130.0, 20.0), 0.0), ((-200.0, -200.0, -200.0, 0.0), 0.0)):
            law = replace(CLAY, ocr=1.2)
            d = (1e-3, -6e-3, 2e-3)
            state = (pc,) * law.n_state
            out = law.integrate(start, state, d)
            h, num = 1e-7, np.zeros((3, 3))
            for j in range(3):
                up, lo = list(d), list(d)
                up[j] += h
                lo[j] -= h
                a, b = (law.integrate(start, state, x).stress for x in (up, lo))
                num[:, j] = [(a[i] - b[i]) / (2 * h) for i in (0, 1, 3)]
            assert np.abs(np.array(out.tangent) - num).max() / np.abs(num).max() < 1e-5

    def test_the_elastic_range_has_g_of_the_surface(self):
        law = replace(CLAY, ocr=4.0)
        state = (0.0,) * law.n_state
        a = law.integrate((-100.0, -100.0, -100.0, 0.0), state, (0.0, 0.0, 1e-6)).stress[3]
        assert math.isclose(a / 1e-6, 100.0 * 400.0, rel_tol=1e-6), a / 1e-6

    def test_the_ratio_has_to_be_positive(self):
        assert not cc.cam_clay_problems(CLAY)
        assert cc.cam_clay_problems(replace(CLAY, shear=0.0))


class TestConstantVolume:
    def test_the_specimen_with_both_directions_controlled_by_strain(self):
        """Entry 024-07: every degree of freedom of the element prescribed (the
        undrained test by strains). Since v0.0.138 the solver takes a stage with
        no free degree of freedom."""
        for analysis, lateral in ((em.AXISYMMETRIC, 0.01), (em.PLANE_STRAIN, 0.02)):
            t = lab.Test(analysis, -200.0,
                         (lab.Leg((lab.STRAIN, lateral), (lab.STRAIN, -0.02), 20),))
            for law in (CLAY, mc.MohrCoulomb(1e5, 0.25, 10.0, math.radians(30.0), 0.0)):
                point = lab.point_test(law, t)
                for element in ("T6", "Q8"):
                    found = lab.element_test(law, t, element)
                    assert lab.compare(point, found) < 1e-9, (analysis, element, law)
                volume = (2 * lateral if analysis == em.AXISYMMETRIC else lateral) - 0.02
                assert abs(volume) < 1e-15
