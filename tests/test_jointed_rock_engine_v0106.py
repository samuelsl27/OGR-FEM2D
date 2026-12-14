# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.106 (spec 025, part A) — the jointed rock in the engine
(engine/reference/jointed_rock.py) and the free shear of the bench, at a
point (rule 8), against its source:

* **the plane of weakness** (D18): the plateau of the biaxial test at the
  point, with the free shear, is the least of Jaeger, Cook and Zimmerman
  (2007), Eq. (4.42), for each family and of the matrix, Eq. (4.45) or Hoek
  et al. (2002), in closed form (tests/_jointed_rock_025.py): Coulomb and
  Barton-Bandis planes, one family and two perpendicular, a Mohr-Coulomb and a
  Hoek-Brown matrix;
* **the planes very strong** (RF-4): the law is its matrix to rounding;
* **the end state** satisfies the equations of the step (D5): the stress is
  the matrix's return from the trial less the planes' plastic strain, every
  mechanism inside, the active ones on their surface, lambda >= 0;
* **the tangent** of the update is its derivative, with one, two and three
  families, Coulomb and Barton-Bandis, elastic, Mohr-Coulomb and Hoek-Brown
  matrices;
* **the sign** (rule 10): a compression slips the plane with gamma^p of the
  sign of tau, it opens by tan(psi) of the slip; the mode bit JOINT;
* **the marks** (D10): ``reached`` per mechanism; the residual of a plane in
  the specimen, which the solver marks, drops to the closed form;
* **the bench with the free shear** (D17): an isotropic law gives the same
  as with the shear held; the specimen (T6, Q8) is the point; what cannot be
  is refused;
* **in the engine**: the Rust variant hands the stage to the reference (kind
  9), the families travel with the law (D13), the rules (D14-D16), the
  strength reduction (D9);
* **rule 7**: every option moves the number.
"""
from __future__ import annotations

import math
import random

import numpy as np

import _jointed_rock_025 as ref
import _variants
from ogr_fem2d.engine import interface
from ogr_fem2d.engine import laboratory as lab
from ogr_fem2d.engine import model as m
from ogr_fem2d.engine.reference import joint as jt
from ogr_fem2d.engine.reference import jointed_rock as jr
from ogr_fem2d.engine.reference import reduction, solver
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.engine.reference.hoek_brown import HoekBrown
from ogr_fem2d.engine.reference.laws import JOINT, RESIDUAL, SHEAR
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb, ReturnMappingError

R = math.radians
#: T07a §9.6 of the interface analysis: the matrix and the planes
MATRIX = MohrCoulomb(1.0e5, 0.25, 100.0, R(35.0), 0.0)
PLANE = jt.JointLaw(1e8, 1e7, jt.MOHR_COULOMB, 40.0, R(30.0), 0.0, 0.0)
BARTON = jt.JointLaw(1e8, 1e7, jt.BARTON_BANDIS, psi=R(5.0), jrc=10.0, jcs=20000.0,
                     phi_r=R(25.0))
ROCK = MohrCoulomb(1.0e7, 0.25, 5000.0, R(40.0), 0.0)
HOEK = HoekBrown(1.0e7, 0.25, 20000.0, 2.0, 0.004, 0.51, 0.0)


def jointed(matrix, *families) -> jr.JointedRock:
    return jr.JointedRock.of(matrix, [jr.Family(R(a), law) for a, law in families])


def biaxial(s3: float, eps: float, steps: int = 30) -> lab.Test:
    """sigma_3 lateral (compression positive), the free shear, eps axial."""
    return lab.Test("plane_strain", -s3, (lab.Leg((lab.STRESS, -s3), (lab.STRAIN, -eps), steps),),
                    shear=lab.FREE)


def plateau(law, s3: float, want: float, element=None) -> float:
    """sigma_1 at the end of the biaxial test, compression positive."""
    eps = 3.0 * want / law.young
    t = biaxial(s3, eps)
    out = lab.point_test(law, t) if element is None else lab.element_test(law, t, element)
    return -out[-1].stress[1]


class TestThePlaneOfWeakness:

    def test_coulomb_planes_and_two_families(self):
        rock = ref.MohrCoulombRock(100.0, 35.0)
        for beta in (0, 20, 35, 45, 60, 75, 90, -60, 120):
            want, _ = ref.strength(0.0, rock, [(beta, ref.Coulomb(40.0, 30.0))])
            got = plateau(jointed(MATRIX, (beta, PLANE)), 0.0, want)
            assert abs(got - want) <= 1e-9 * want, (beta, got, want)
        for beta in (10, 30, 50):
            fams = [(beta, ref.Coulomb(40.0, 30.0)), (beta + 90, ref.Coulomb(40.0, 30.0))]
            want, _ = ref.strength(0.0, rock, fams)
            got = plateau(jointed(MATRIX, (beta, PLANE), (beta + 90, PLANE)), 0.0, want)
            assert abs(got - want) <= 1e-9 * want, (beta, got, want)

    def test_barton_bandis_and_hoek_brown(self):
        for beta in (40, 60, 80):
            want, which = ref.strength(1000.0, ref.MohrCoulombRock(5000.0, 40.0),
                                       [(beta, ref.Barton(10.0, 20000.0, 25.0))])
            assert which == "family 1"
            got = plateau(jointed(ROCK, (beta, BARTON)), 1000.0, want)
            assert abs(got - want) <= 1e-9 * want, (beta, got, want)
        plane = jt.JointLaw(1e8, 1e7, jt.MOHR_COULOMB, 100.0, R(30.0), 0.0, 0.0)
        for beta in (20, 60):
            want, _ = ref.strength(500.0, ref.HoekBrownRock(20000.0, 2.0, 0.004, 0.51),
                                   [(beta, ref.Coulomb(100.0, 30.0))])
            got = plateau(jointed(HOEK, (beta, plane)), 500.0, want)
            assert abs(got - want) <= 1e-9 * want, (beta, got, want)


def random_steps(n: int, seed: int, size: float = 3e-4):
    rnd = random.Random(seed)
    for _ in range(n):
        s = [rnd.uniform(-300.0, 20.0), rnd.uniform(-300.0, 20.0), 0.0, rnd.uniform(-60.0, 60.0)]
        s[2] = 0.3 * (s[0] + s[1])
        yield tuple(s), tuple(rnd.uniform(-size, size) for _ in range(3))


LAWS = (
    jointed(Elastic(1.0e5, 0.3), (40.0, jt.JointLaw(1e8, 1e7, jt.MOHR_COULOMB, 40.0, R(30.0),
                                                    R(8.0), 10.0))),
    jointed(MohrCoulomb(1.0e5, 0.25, 100.0, R(35.0), R(10.0), tension=20.0),
            (40.0, jt.JointLaw(1e8, 1e7, jt.MOHR_COULOMB, 40.0, R(30.0), R(8.0), 10.0)),
            (-29.0, BARTON)),
    jointed(MohrCoulomb(1.0e5, 0.25, 100.0, R(35.0), R(10.0), tension=20.0),
            (63.0, jt.JointLaw(1e8, 1e7, jt.MOHR_COULOMB, 40.0, R(30.0), R(8.0), 10.0)),
            (153.0, jt.JointLaw(1e8, 1e7, jt.MOHR_COULOMB, 40.0, R(30.0), R(8.0), 10.0)),
            (11.0, BARTON)),
    jointed(HoekBrown(1.0e5, 0.25, 2000.0, 2.0, 0.01, 0.55, 0.5),
            (50.0, jt.JointLaw(1e8, 1e7, jt.MOHR_COULOMB, 20.0, R(28.0), R(5.0), 5.0))),
)


class TestTheStrongPlanes:

    def test_the_law_is_its_matrix(self):
        strong = jt.JointLaw(1e8, 1e7, jt.MOHR_COULOMB, 1e9, R(30.0), 0.0, 1e8)
        for matrix in (MohrCoulomb(1.0e5, 0.25, 100.0, R(35.0), R(10.0), tension=20.0), HOEK):
            law = jointed(matrix, (37.0, strong), (-20.0, strong))
            for s, de in random_steps(150, 3):
                try:
                    want = matrix.integrate(s, (), de)
                except ReturnMappingError:                 # the matrix's own refusal
                    try:
                        law.integrate(s, (0.0,) * law.n_state, de)
                    except ReturnMappingError:
                        continue
                    raise AssertionError("the law integrated what its matrix refuses")
                got = law.integrate(s, (0.0,) * law.n_state, de)
                assert got.stress == want.stress and got.mode == want.mode
                assert np.array_equal(np.array(got.tangent), np.array(want.tangent))


def _lambdas(law, st0, st1):
    """The multipliers of the step from the state: per family, (shear, sign,
    tension)."""
    out = []
    for k, f in enumerate(law.families):
        at = jr.FIRST + jr.FAMILY_STATE * k
        dg, dn = st1[at + 1] - st0[at + 1], st1[at + 2] - st0[at + 2]
        lam_s = abs(dg)
        out.append((lam_s, 1.0 if dg >= 0.0 else -1.0, dn - math.tan(f.law.psi) * lam_s))
    return out


class TestTheEndState:

    def test_every_condition_of_the_step(self):
        seen = set()
        for law in LAWS:
            for s, de in random_steps(120, 11):
                st0 = (0.0,) * law.n_state
                try:
                    got = law.integrate(s, st0, de)
                except ReturnMappingError:
                    continue
                seen.add(got.region)
                scale = max(1.0, *(abs(x) for x in got.stress), *(abs(x) for x in s), 100.0)
                tol = 1e-9 * scale
                lam = _lambdas(law, st0, got.state)
                rest = np.array(de, dtype=float)
                for f, (ls, sign, lt) in zip(law.families, lam):
                    dn, dt = f.gradients
                    sn, tau = jr._plane(f, got.stress)
                    strength, _slope, cut, tpsi = jr._strength(f, False, sn)
                    # inside, and on the surface where the multiplier is not 0
                    assert abs(tau) - strength <= tol and sn - cut <= tol
                    assert lt >= -1e-12 and ls >= 0.0
                    if ls > 1e-14:
                        assert abs(abs(tau) - strength) <= tol and sign * tau >= -tol
                    if lt > 1e-14:
                        assert abs(sn - cut) <= tol
                    rest -= ls * (sign * np.array(dt) + tpsi * np.array(dn)) + lt * np.array(dn)
                # the stress is the matrix's return from the trial less the planes' strain
                inner = law.matrix.integrate(s, (), tuple(rest))
                assert max(abs(a - b) for a, b in zip(inner.stress, got.stress)) <= tol
        assert {"elastic", "elastic+1s", "elastic+1t"} <= seen, seen
        assert any("," in r for r in seen) and any(r.startswith(("plane", "surface")) and "+" in r
                                                   for r in seen), seen


class TestTheTangent:

    def test_against_finite_differences(self):
        worst = 0.0
        checked = 0
        for law in LAWS:
            for s, de in random_steps(80, 5):
                st0 = (0.0,) * law.n_state
                try:
                    got = law.integrate(s, st0, de)
                except ReturnMappingError:
                    continue
                if got.region == "elastic":
                    continue
                h = 1e-8
                num = np.zeros((3, 3))
                ok = True
                for j in range(3):
                    dp, dm = list(de), list(de)
                    dp[j] += h
                    dm[j] -= h
                    a, b = law.integrate(s, st0, tuple(dp)), law.integrate(s, st0, tuple(dm))
                    if a.region != got.region or b.region != got.region:
                        ok = False
                        break
                    for i, c in enumerate((0, 1, 3)):
                        num[i][j] = (a.stress[c] - b.stress[c]) / (2.0 * h)
                if not ok:
                    continue
                t = np.array(got.tangent)
                # relative to the elastic stiffness: a corner where every
                # direction is held has a tangent of rounding only
                worst = max(worst, float(np.max(np.abs(num - t)) / max(np.max(np.abs(t)),
                                                                        law.young)))
                checked += 1
        assert checked > 40 and worst < 1e-6, (checked, worst)


class TestTheSign:

    def test_a_compression_slips_and_opens(self):
        psi = jt.JointLaw(1e8, 1e7, jt.MOHR_COULOMB, 40.0, R(30.0), R(10.0), 0.0)
        for beta in (60.0, -60.0):
            law = jointed(MATRIX, (beta, psi))
            out = lab.point_test(law, biaxial(0.0, 0.006))
            last = out[-1]
            f = law.families[0]
            sn, tau = jr._plane(f, last.stress)
            g, n = last.state[3], last.state[4]
            assert sn < 0.0 and abs(tau) > 0.0 and g * tau > 0.0     # the slip goes with tau
            assert abs(n - math.tan(R(10.0)) * abs(g)) <= 1e-12 * abs(g) and n > 0.0
            assert last.state[5] == jr.SLIPPING
            step = tuple(a - b for a, b in zip(last.strain, out[-2].strain))
            assert law.integrate(out[-2].stress, out[-2].state,
                                 (step[0], step[1], step[3])).mode & JOINT


class TestTheMarks:

    def test_reached_per_mechanism(self):
        res = jt.JointLaw(1e8, 1e7, jt.MOHR_COULOMB, 40.0, R(30.0), 0.0, 0.0, 10.0, R(20.0), 0.0)
        brittle = MohrCoulomb(1e5, 0.25, 100.0, R(35.0), 0.0, residual_cohesion=10.0,
                              residual_phi=R(30.0))
        law = jointed(brittle, (60.0, res), (0.0, PLANE))
        start = (0.0,) * law.n_state
        assert law.reached(start, start) is None
        end = list(start)
        end[1] = SHEAR                                   # the matrix yielded
        end[jr.FIRST + 3] = jr.SLIPPING                  # family 1 (with a residual)
        end[jr.FIRST + jr.FAMILY_STATE + 3] = jr.SLIPPING  # family 2 (none)
        got = law.reached(start, tuple(end))
        assert got[0] == 1.0 and got[jr.FIRST] == 1.0 and got[jr.FIRST + jr.FAMILY_STATE] == 0.0
        assert law.reached(got, tuple(end)) is None      # marked once
        assert jointed(MATRIX, (60.0, PLANE)).reached(start[:6], tuple(end[:6])) is None

    def test_the_residual_drops_in_the_specimen(self):
        res = jt.JointLaw(1e8, 1e7, jt.MOHR_COULOMB, 40.0, R(30.0), 0.0, 0.0, 10.0, R(20.0), 0.0)
        law = jointed(MATRIX, (60.0, res))
        peak, _ = ref.strength(0.0, ref.MohrCoulombRock(100.0, 35.0), [(60, ref.Coulomb(40.0, 30.0))])
        low, _ = ref.strength(0.0, ref.MohrCoulombRock(100.0, 35.0), [(60, ref.Coulomb(10.0, 20.0))])
        out = lab.element_test(law, biaxial(0.0, 6.0 * peak / law.young), "T6")
        s1 = [-o.stress[1] for o in out]
        assert max(s1) <= peak * (1.0 + 1e-9) and abs(s1[-1] - low) <= 1e-9 * low
        assert out[-1].state[jr.FIRST] == 1.0
        # the point does not mark: its plateau is the peak
        assert abs(plateau(law, 0.0, peak) - peak) <= 1e-9 * peak


class TestTheBench:

    def test_the_free_shear(self):
        legs = (lab.Leg((lab.STRESS, -100.0), (lab.STRAIN, -0.004), 4),)
        held = lab.Test("plane_strain", -100.0, legs)
        free = lab.Test("plane_strain", -100.0, legs, shear=lab.FREE)
        iso = MohrCoulomb(1e5, 0.25, 100.0, R(35.0), R(5.0))
        assert lab.compare(lab.point_test(iso, held), lab.point_test(iso, free)) < 1e-14
        assert lab.compare(lab.element_test(iso, held), lab.element_test(iso, free)) < 1e-12
        law = jointed(MATRIX, (55.0, PLANE))
        t = biaxial(20.0, 0.004, 6)
        point = lab.point_test(law, t)
        assert abs(point[-1].strain[3]) > 1e-4             # it shears
        for element in ("T6", "Q8"):
            assert lab.compare(point, lab.element_test(law, t, element)) < 1e-8, element
        try:
            lab.point_test(law, held)
        except lab.LabError as err:
            assert "not homogeneous" in str(err)
        else:
            raise AssertionError("the held shear ran a coupled law")
        for bad, words in ((lab.Test("axisymmetric", -1.0, legs, shear=lab.FREE), "plane strain"),
                           (lab.Test("plane_strain", -1.0, (lab.Leg((lab.STRAIN, 0.0),
                                                                    (lab.STRAIN, -0.01), 2),),
                                     shear=lab.FREE), "lateral direction controlled by stress"),
                           (lab.Test("plane_strain", -1.0, legs, shear="loose"), "is not one of")):
            assert any(words in w for w in lab.test_problems(bad)), words


class TestInTheEngine:

    def test_rust_hands_the_stage_to_the_reference_and_the_families_travel(self):
        variants = _variants.available()
        assert "rust" in variants
        for law in LAWS:
            table = np.array([interface.material_row(law)])
            assert int(table[0, 0]) == interface.JOINTED_ROCK == 9
            geometry = interface.Geometry(2, np.zeros((1, 3), np.int64), np.zeros((1, 3)),
                                          np.zeros((1, 3)), np.ones(1), np.zeros(1, np.int64),
                                          np.zeros(1, np.int64), np.zeros((1, 2)), table,
                                          laws=(law,))
            prepared = variants["rust"].prepare(geometry)
            assert type(prepared) is type(solver.REFERENCE.prepare(geometry))
            assert prepared.materials == [law]
            rebuilt = solver._material_of(table[0])
            assert rebuilt.matrix == law.matrix and rebuilt.count == law.count
            assert rebuilt.families == () and rebuilt.n_state == law.n_state
            try:
                rebuilt.integrate((-1.0, -1.0, -1.0, 0.0), (0.0,) * law.n_state, (0.0, -1e-3, 0.0))
            except ValueError as err:
                assert "does not hold its families" in str(err)
            else:
                raise AssertionError("a law with no families integrated")

    def test_the_specimen_by_rust_is_the_same(self):
        rust = _variants.available()["rust"]
        law = jointed(MATRIX, (55.0, PLANE))
        t = biaxial(20.0, 0.004, 4)
        assert lab.compare(lab.element_test(law, t, "T6"),
                           lab.element_test(law, t, "T6", variant=rust)) < 1e-12


class TestTheRules:

    def test_the_law(self):
        good = jointed(MATRIX, (30.0, PLANE))
        assert jr.jointed_rock_problems(good) == []
        assert any("1 to 3 families" in w for w in jr.jointed_rock_problems(
            jointed(MATRIX, *[(10.0 * k, PLANE) for k in range(4)])))
        assert any("1 to 3 families" in w for w in jr.jointed_rock_problems(jointed(MATRIX)))
        assert any("not an elastic one" in w for w in jr.jointed_rock_problems(
            jointed(MATRIX, (30.0, jt.JointLaw(1e8, 1e7)))))
        assert any("finite" in w for w in jr.jointed_rock_problems(
            jr.JointedRock.of(MATRIX, [jr.Family(float("nan"), PLANE)])))
        assert any("family 1: the angles" in w for w in jr.jointed_rock_problems(
            jointed(MATRIX, (30.0, jt.JointLaw(1e8, 1e7, jt.MOHR_COULOMB, 1.0, R(20.0), R(25.0),
                                               0.0)))))
        assert any("elastic, Mohr-Coulomb or Hoek-Brown" in w for w in jr.jointed_rock_problems(
            jr.JointedRock.of(PLANE, [jr.Family(0.0, PLANE)])))
        try:
            good.integrate((-1.0, -1.0, -1.0, 0.0, 0.0), (0.0,) * 6, (0.0, -1e-3, 0.0, 0.0))
        except ReturnMappingError as err:
            assert "plane strain" in str(err)
        else:
            raise AssertionError("integrated in axisymmetry")

    def test_the_engine_model(self):
        law = jointed(MATRIX, (30.0, PLANE))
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
        axi = m.EngineModel(**{**t6.__dict__, "analysis": m.AXISYMMETRIC})
        assert "jointed_rock" in {p.rule for p in m.problems(axi)}
        wet = m.Material(law, permeability=(1e-6, 1e-6, 0.0), undrained=True)
        assert "jointed_rock" in {p.rule for p in m.problems(
            m.EngineModel(**{**t6.__dict__, "materials": (wet,)}))}
        varying = m.Material(law, point_values=(("young", (1.0,) * 6),))
        assert "jointed_rock" in {p.rule for p in m.problems(
            m.EngineModel(**{**t6.__dict__, "materials": (varying,)}))}
        bad = m.Material(jointed(MATRIX.replace(cohesion=-1.0), (30.0, PLANE)))
        assert "material" in {p.rule for p in m.problems(
            m.EngineModel(**{**t6.__dict__, "materials": (bad,)}))}
        hb = m.Material(jointed(HOEK, (30.0, PLANE)))
        q8 = m.EngineModel(m.PLANE_STRAIN, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0),
                                            (0.5, 0.0), (1.0, 0.5), (0.5, 1.0), (0.0, 0.5)),
                           ((0, 1, 2, 3, 4, 5, 6, 7),), (hb,), (0,),
                           (m.Stage(active=(True,), restraints=stage.restraints),))
        assert any(p.rule == "plasticity_not_validated" and "HoekBrown" in p.message
                   for p in m.problems(q8))

    def test_the_strength_reduction(self):
        kept = jt.JointLaw(1e8, 1e7, jt.MOHR_COULOMB, 40.0, R(30.0), R(5.0), 4.0, ssr=False)
        law = jointed(MATRIX.replace(psi=R(5.0)), (30.0, PLANE), (60.0, kept), (0.0, BARTON))
        got = reduction.reduced(law, 2.0)
        assert got.matrix == reduction.reduced(law.matrix, 2.0)
        assert got.families[0].law == jt.reduced(PLANE, 2.0) != PLANE
        assert got.families[0].law.cohesion == 20.0
        assert got.families[1].law == kept
        assert got.families[2].law.reduction == 2.0
        assert reduction.reduced(law, 1.0) is law
        try:
            reduction.reduced(jointed(HOEK, (30.0, PLANE)), 1.5)
        except reduction.NotReducible as err:
            assert "Hoek-Brown" in str(err)
        else:
            raise AssertionError("reduced")


class TestRuleSeven:

    def test_every_option_moves_the_number(self):
        def run(law):
            out = lab.point_test(law, biaxial(50.0, 0.004, 12))
            return np.array([o.strain[:2] + (o.strain[3],) + o.stress[:2] for o in out])

        base_plane = jt.JointLaw(1e8, 1e7, jt.MOHR_COULOMB, 40.0, R(30.0), R(5.0), 5.0)
        base = run(jointed(MATRIX, (55.0, base_plane)))
        moved = [jointed(MATRIX, (55.0, base_plane), (62.0, base_plane)),    # another family
                 jointed(MATRIX, (55.0, base_plane.__class__(**{**base_plane.__dict__,
                                                                "psi": R(10.0)}))),
                 jointed(MATRIX, (55.0, jt.JointLaw(1e8, 1e7, jt.BARTON_BANDIS, psi=R(5.0),
                                                    jrc=8.0, jcs=5000.0, phi_r=R(25.0)))),
                 jointed(MATRIX, (65.0, base_plane)),
                 jointed(MATRIX, (55.0, jt.JointLaw(1e8, 1e7, jt.MOHR_COULOMB, 30.0, R(30.0),
                                                    R(5.0), 5.0)))]
        for law in moved:
            got = run(law)
            assert np.max(np.abs(got - base) / (np.abs(base) + 1e-9)) > 1e-3, law
        # the tension cut-off of a plane: a lateral extension opens it
        def opening(cut):
            plane = jt.JointLaw(1e8, 1e7, jt.MOHR_COULOMB, 40.0, R(30.0), 0.0, cut)
            law = jointed(Elastic(1e5, 0.25), (0.0, plane))
            t = lab.Test("plane_strain", 0.0, (lab.Leg((lab.STRESS, 0.0), (lab.STRAIN, 0.002), 4),),
                         shear=lab.FREE)
            return lab.point_test(law, t)[-1].stress[1]
        assert abs(opening(5.0) - 5.0) < 1e-9 and abs(opening(20.0) - 20.0) < 1e-9
        # the residual: the specimen with and without it
        res = jt.JointLaw(1e8, 1e7, jt.MOHR_COULOMB, 40.0, R(30.0), 0.0, 0.0, 10.0, R(20.0), 0.0)
        t = biaxial(0.0, 0.006, 10)
        assert abs(lab.element_test(jointed(MATRIX, (60.0, res)), t, "T6")[-1].stress[1]
                   - lab.element_test(jointed(MATRIX, (60.0, PLANE)), t, "T6")[-1].stress[1]) > 10.0
        # the SSR mark of the property: reduced or kept
        on = jointed(MATRIX, (60.0, PLANE))
        off = jointed(MATRIX, (60.0, jt.JointLaw(**{**PLANE.__dict__, "ssr": False})))
        assert reduction.reduced(on, 1.5).families[0].law != PLANE
        assert reduction.reduced(off, 1.5).families[0].law == off.families[0].law
        assert RESIDUAL and JOINT == 32
