# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.102 (spec 024, part A) — the hardening-softening Mohr-Coulomb of
Vermeer and de Borst (1984) in the engine (engine/reference/
strain_hardening.py), at a point (rule 8), against its source:

* **the scheme of the test** (D16): the point of the bench is the backward
  Euler of the law written in the reduced form of each test
  (tests/_strain_hardening_024.be_drained, be_undrained), to 1e-9: the
  triaxial (the edge), the biaxial (a side) and the test at constant volume,
  with the source's law and with a table;
* **the source's equations** (D15): the law converges to their closed form
  in kappa with order one;
* **the limit with no hardening** (RF-3): a table of one row is
  mohr_coulomb's law, and the source's law with eps_f = 0 and no eps_c the
  one with c / cos(phi);
* **the sign** (D10): a triaxial compression hardens, contracts while phi* <
  phi_cv and dilates after; with no contraction it never contracts
  plastically (D4); the mode SOFTENING after the peak (D9);
* **the tangent** of the update is its derivative: a side, the two edges, the
  apex, elastic, hardening and softening, the source's law and a table, in
  plane strain and in axisymmetry;
* **the initial state** (D8): inside, outside (enlarged and marked), above
  the greatest strength (refused); the unloading after the peak, elastic;
* **in the engine**: the Rust variant hands the stage to the reference (kind
  8), the table travels with the law (D24), the specimen of the bench is the
  point with T3, T6, Q4 and Q8 in both analyses; the rules (D12-D14);
* **rule 7**: every option moves the number.
"""
from __future__ import annotations

import math

import numpy as np

import _strain_hardening_024 as sh
import _variants
from ogr_fem2d.engine import interface
from ogr_fem2d.engine import laboratory as lab
from ogr_fem2d.engine import model as m
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference import reduction, solver
from ogr_fem2d.engine.reference import strain_hardening as shm
from ogr_fem2d.engine.reference.laws import SHEAR, SOFTENING
from ogr_fem2d.engine.reference.mohr_coulomb import ReturnMappingError
from ogr_fem2d.engine.reference.strain_hardening import StrainHardening

R = math.radians
#: the material of the source's Fig. 7.3 (psi and nu ours, case 066)
CEMENTED = sh.Soil(30000.0, 0.2, 30.0, 10.0, 10.0, 0.02, 0.01)
#: the dense sand of the table of case 066
TABLE = ((0.0, 0.0, 0.0), (0.002, 25.0, 0.0), (0.005, 35.0, 0.0), (0.01, 42.0, 0.0),
         (0.02, 44.0, 0.0), (0.04, 38.0, 0.0), (0.08, 35.0, 0.0))
DENSE = sh.Soil(200000.0, 0.25, psi=0.0, table=TABLE)
SAND = sh.Soil(50000.0, 0.3, 40.0, 10.0, 0.0, 0.01)
LOOSE = sh.Soil(50000.0, 0.3, 32.0, 2.0, 0.0, 0.005)


def law_of(s: sh.Soil) -> StrainHardening:
    if s.table is not None:
        return StrainHardening.tabulated(s.young, s.poisson, R(s.psi),
                                         [(k, R(f), c) for k, f, c in s.table], s.no_contraction)
    return StrainHardening(s.young, s.poisson, R(s.phi), R(s.psi), s.cohesion, s.eps_f,
                           s.eps_c or 0.0, no_contraction=s.no_contraction)


def _test(kind: str, p0: float, eps, n: int) -> lab.Test:
    if kind == "volume":
        legs = tuple(lab.Leg((lab.STRAIN, e / 2.0), (lab.STRAIN, -e), n) for e in eps)
        return lab.Test("axisymmetric", -p0, legs)
    legs = tuple(lab.Leg((lab.STRESS, -p0), (lab.STRAIN, -e), n) for e in eps)
    return lab.Test("plane_strain" if kind == "biaxial" else "axisymmetric", -p0, legs)


def _point(s: sh.Soil, kind: str, p0: float, eps, n: int):
    """Rows (q, eps_a, eps_v or p') at the ends of the legs, compression
    positive, and the bench's steps."""
    steps = lab.point_test(law_of(s), _test(kind, p0, eps, n))
    ends = [x for x in steps[1:] if x.step == n]
    third = ((lambda x: -(x.stress[0] + x.stress[1] + x.stress[2]) / 3.0) if kind == "volume"
             else (lambda x: -(x.strain[0] + x.strain[1] + x.strain[2])))
    return [(abs(x.stress[0] - x.stress[1]), -x.strain[1], third(x)) for x in ends], steps


def _gap(got, ref) -> float:
    big_q = max(abs(r[0]) for r in ref)
    big_t = max(abs(r[2]) for r in ref)
    return max(max(abs(g[0] - r[0]) for g, r in zip(got, ref)) / big_q,
               max(abs(g[2] - r[2]) for g, r in zip(got, ref)) / big_t)


RUNS = (("triaxial", CEMENTED, 10.0, 0.03), ("triaxial", CEMENTED, 0.0, 0.03),
        ("triaxial", DENSE, 300.0, 0.12), ("biaxial", SAND, 100.0, 0.05),
        ("volume", LOOSE, 200.0, 0.05))


def _eps(emax: float, rows: int = 30):
    return [emax * i / rows for i in range(1, rows + 1)]


class TestTheSchemeOfTheTest:

    def test_the_point_is_the_reduced_backward_euler(self):
        for kind, s, p0, emax in RUNS:
            eps = _eps(emax)
            got, _ = _point(s, kind, p0, eps, 2)
            be = (sh.be_undrained(s, p0, eps, 2) if kind == "volume"
                  else sh.be_drained(s, p0, eps, 2, plane=kind == "biaxial"))
            assert _gap(got, be) < 1e-9, (kind, p0, _gap(got, be))


class TestTheSourcesEquations:

    def test_order_one_to_the_closed_form(self):
        for kind, s, p0, emax in (RUNS[0], RUNS[2], RUNS[4]):
            eps = _eps(emax, 10)
            ref = (sh.undrained(s, p0, eps) if kind == "volume"
                   else sh.drained(s, p0, eps, plane=kind == "biaxial"))
            e4 = _gap(_point(s, kind, p0, eps, 4)[0], ref)
            e8 = _gap(_point(s, kind, p0, eps, 8)[0], ref)
            assert 1.7 < e4 / e8 < 2.3, (kind, e4, e8)
            assert e8 < 0.1

    def test_the_closed_form_itself(self):
        # q from the yield condition at sigma3 fixed, Eq. (7.1): the peaks of
        # Fig. 7.3 of the source (the reading checked in comprobaciones/figura_73)
        k = np.linspace(1e-6, 0.06, 60001)
        q = [sh.q_drained(CEMENTED, 10.0, x) for x in k]
        assert abs(max(q) - 39.32) < 0.01
        # and at constant volume the same yield in p: q = (p s + c*) / (1/2 - s/6)
        assert abs(sh.q_mean(LOOSE, 200.0, 1.0) * (0.5 - math.sin(R(32.0)) / 6.0)
                   - 200.0 * math.sin(R(32.0))) < 1e-9


class TestTheLimitWithNoHardening:

    def _paths(self):
        rng = np.random.default_rng(24)
        out = []
        for analysis_ in ("plane", "axi"):
            for _ in range(40):
                n = 3 if analysis_ == "plane" else 4
                stress = (-100.0 + 30.0 * rng.standard_normal(4)).tolist()
                stress[3] *= 0.3
                inc = (2e-3 * rng.standard_normal(n)).tolist()
                out.append((tuple(stress), tuple(inc)))
        return out

    def test_a_table_of_one_row_is_mohr_coulomb(self):
        law = StrainHardening.tabulated(20000.0, 0.3, R(10.0), [(0.0, R(30.0), 15.0)])
        ref = mc.MohrCoulomb(20000.0, 0.3, 15.0, R(30.0), R(10.0))
        for stress, inc in self._paths():
            a = law.integrate(stress, (0.0, 1.0, 0.0, 0.0), inc)
            b = ref.integrate(stress, (), inc)
            scale = max(1.0, *(abs(x) for x in b.stress))
            assert max(abs(x - y) for x, y in zip(a.stress, b.stress)) < 1e-11 * scale
            assert a.region == b.region
            if b.region == "elastic":
                assert np.allclose(a.tangent, b.tangent, rtol=1e-12, atol=1e-9)

    def test_the_sources_law_with_no_hardening(self):
        law = StrainHardening(20000.0, 0.3, R(30.0), R(10.0), 15.0)        # eps_f = 0, no eps_c
        ref = mc.MohrCoulomb(20000.0, 0.3, 15.0 / math.cos(R(30.0)), R(30.0), R(10.0))
        for stress, inc in self._paths():
            a = law.integrate(stress, (0.0, 1.0, 0.0, 0.0), inc)
            b = ref.integrate(stress, (), inc)
            scale = max(1.0, *(abs(x) for x in b.stress))
            assert max(abs(x - y) for x, y in zip(a.stress, b.stress)) < 1e-11 * scale


class TestTheSign:

    def test_contraction_then_dilation_and_the_mode(self):
        rows, steps = _point(LOOSE, "triaxial", 200.0, _eps(0.05), 4)
        kappas = [x.state[0] for x in steps[1:]]
        assert all(b >= a for a, b in zip(kappas, kappas[1:])) and kappas[-1] > 0.01
        ev = [r[2] for r in rows]
        top = max(range(len(ev)), key=lambda i: ev[i])
        assert 0 < top < len(ev) - 1 and ev[-1] < ev[top]       # contracts, then dilates
        # phi* at the turn is about phi_cv (the elastic part shifts it a little)
        cv = math.degrees(math.asin(shm.sin_cv(law_of(LOOSE))))
        phi_turn = math.degrees(steps[1:][(top + 1) * 4 - 1].state[2])
        assert abs(phi_turn - cv) < 3.0, (phi_turn, cv)
        assert all(x.state[1] == 1.0 for x in steps[1:])

    def test_no_contraction(self):
        stiff = sh.Soil(5e7, 0.3, 32.0, 2.0, 0.0, 0.005)
        plain = _point(stiff, "triaxial", 200.0, _eps(0.05, 10), 8)[0]
        never = _point(sh.Soil(5e7, 0.3, 32.0, 2.0, 0.0, 0.005, no_contraction=True),
                       "triaxial", 200.0, _eps(0.05, 10), 8)[0]
        assert min(r[2] for r in plain) < -1e-3 and max(r[2] for r in plain) > 1e-4
        assert max(r[2] for r in never) < 1e-6             # elastic part only, ~0 with E huge

    def test_softening_after_the_peak(self):
        rows, steps = _point(CEMENTED, "triaxial", 10.0, _eps(0.03), 4)
        q = [r[0] for r in rows]
        top = q.index(max(q))
        law = law_of(CEMENTED)
        seen = []
        # the same path integrated again, step by step, to read the modes
        prev = steps[0]
        for x in steps[1:]:
            d = tuple(b - a for a, b in zip(prev.strain, x.strain))
            out = law.integrate(prev.stress, prev.state, (d[0], d[1], d[2], d[3]))
            seen.append(out.mode)
            prev = x
        per_row = seen[3::4]
        assert all(md & SHEAR for md in per_row[1:])
        assert not any(md & SOFTENING for md in per_row[:top - 1])
        assert all(md & SOFTENING for md in per_row[top + 1:top + 8])


class TestTheTangent:

    @staticmethod
    def _fd(law, stress, state, inc, h=1e-8):
        n = len(inc)
        base = law.integrate(stress, state, inc)
        num = np.zeros((n, n))
        rows = (0, 1, 2, 3) if n == 4 else (0, 1, 3)
        for j in range(n):
            up = list(inc)
            dn = list(inc)
            up[j] += h
            dn[j] -= h
            a = law.integrate(stress, state, tuple(up)).stress
            b = law.integrate(stress, state, tuple(dn)).stress
            num[:, j] = [(a[i] - b[i]) / (2 * h) for i in rows]
        return np.array(base.tangent), num, base

    def test_against_finite_differences(self):
        seen = set()
        cases = []
        for s in (CEMENTED, DENSE, SAND, LOOSE):
            law = law_of(s)
            for kn in (0.0005, 0.004, 0.015, 0.05):
                st = (kn, 1.0, 0.0, 0.0)
                scale = 10.0 if s is CEMENTED else 100.0
                f = 50000.0 / s.young if s is not CEMENTED else 1.0     # strains of ~1e-3 G
                for stress, inc in (
                        ((-scale, -scale, -scale, 0.0), (0.0, -3e-3, 0.0)),              # edge
                        ((-scale, -1.4 * scale, -1.2 * scale, 0.2 * scale), (1e-3, -3e-3, 2e-3)),
                        ((-scale, -scale, -scale, 0.0), (1e-3, -3e-3, 1e-3, 0.0)),        # axi edge
                        ((-scale, -1.5 * scale, -1.1 * scale, 0.1 * scale), (2e-3, -2e-3, 1e-3, 1e-3)),
                        ((-scale, -scale, -scale, 0.0), (1e-5, -1e-5, 0.0))):            # elastic?
                    cases.append((law, stress, st, tuple(f * x for x in inc)))
        # the apex: a cohesive material pulled in tension
        coh = law_of(CEMENTED)
        cases.append((coh, (-1.0, -1.0, -1.0, 0.0), (0.004, 1.0, 0.0, 0.0), (3e-3, 3e-3, 0.0)))
        for law, stress, st, inc in cases:
            ana, num, base = self._fd(law, stress, st, inc)
            seen.add(base.region)
            scale = max(1.0, np.max(np.abs(num)))
            assert np.max(np.abs(ana - num)) < 2e-5 * scale, (base.region, ana, num)
        assert {"elastic", "plane", "apex"} <= seen and ({"right edge", "left edge"} & seen), seen


class TestTheInitialState:

    def test_inside_outside_and_above(self):
        dense = law_of(DENSE)
        iso = dense.integrate((-300.0, -300.0, -300.0, 0.0), (0.0, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
        assert iso.state[:2] == (0.0, 1.0) and iso.mode == 0
        k0 = (-150.0, -300.0, -150.0, 0.0)                     # K0 = 0.5: outside at kappa = 0
        out = dense.integrate(k0, (0.0, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
        assert out.state[1] == 2.0 and out.state[0] > 0.0 and out.mode == 0
        assert max(abs(a - b) for a, b in zip(out.stress, k0)) < 1e-12
        s, _ds, c, _dc = shm.hardening(dense, out.state[0])
        assert abs(shm._phi_value(-150.0, -300.0, s, c)) < 1e-9 * 300.0
        try:
            dense.integrate((-10.0, -300.0, -10.0, 0.0), (0.0, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
        except ReturnMappingError as err:
            assert "greatest strength" in str(err)
        else:
            raise AssertionError("a stress above the strength started")

    def test_the_unloading_after_the_peak_is_elastic(self):
        law = law_of(CEMENTED)
        legs = (lab.Leg((lab.STRESS, -10.0), (lab.STRAIN, -0.01), 20),
                lab.Leg((lab.STRESS, -10.0), (lab.STRAIN, -0.009), 5))
        steps = lab.point_test(law, lab.Test("axisymmetric", -10.0, legs))
        top, back = steps[20], steps[-1]
        assert back.state[0] == top.state[0]
        dq = abs(top.stress[1] - top.stress[0]) - abs(back.stress[1] - back.stress[0])
        assert abs(dq - 30000.0 * 0.001) < 1e-6 * 30000.0 * 0.001


class TestInTheEngine:

    def test_the_specimen_is_the_point(self):
        legs = (lab.Leg((lab.STRESS, -100.0), (lab.STRAIN, -0.004), 3),
                lab.Leg((lab.STRESS, -100.0), (lab.STRAIN, -0.02), 3),
                lab.Leg((lab.STRESS, -60.0), (lab.STRAIN, -0.025), 3))
        for law in (law_of(SAND), law_of(DENSE)):
            for analysis_ in ("axisymmetric", "plane_strain"):
                t = lab.Test(analysis_, -100.0, legs)
                point = lab.point_test(law, t)
                for element in ("T6", "Q8"):         # the validated ones (D12)
                    got = lab.compare(point, lab.element_test(law, t, element))
                    assert got < 1e-8, (law.is_table, analysis_, element, got)

    def test_rust_hands_the_stage_to_the_reference_and_the_table_travels(self):
        variants = _variants.available()
        assert "rust" in variants
        for law in (law_of(SAND), law_of(DENSE)):
            table = np.array([interface.material_row(law)])
            geometry = interface.Geometry(2, np.zeros((1, 3), np.int64), np.zeros((1, 3)),
                                          np.zeros((1, 3)), np.ones(1), np.zeros(1, np.int64),
                                          np.zeros(1, np.int64), np.zeros((1, 2)), table,
                                          laws=(law,) if law.is_table else None)
            prepared = variants["rust"].prepare(geometry)
            assert type(prepared) is type(solver.REFERENCE.prepare(geometry))
            assert prepared.materials == [law]
            assert int(table[0, 0]) == interface.STRAIN_HARDENING == 8
        assert solver._material_of(np.array(interface.material_row(law_of(SAND)))) == law_of(SAND)
        rebuilt = solver._material_of(np.array(interface.material_row(law_of(DENSE))))
        assert rebuilt.table is None and rebuilt.rows == 7 and rebuilt.is_table
        assert rebuilt.phi == R(35.0) and rebuilt.cohesion == 0.0
        try:
            rebuilt.integrate((-1.0, -1.0, -1.0, 0.0), (0.0, 0.0, 0.0, 0.0), (0.0, -1e-3, 0.0))
        except ValueError as err:
            assert "does not hold its table" in str(err)
        else:
            raise AssertionError("a law with no table integrated")

    def test_the_specimen_by_rust_is_the_same(self):
        t = lab.Test("plane_strain", -100.0, (lab.Leg((lab.STRESS, -100.0), (lab.STRAIN, -0.01), 4),))
        rust = _variants.available()["rust"]
        for law in (law_of(SAND), law_of(DENSE)):
            assert lab.compare(lab.element_test(law, t, "T6"),
                               lab.element_test(law, t, "T6", variant=rust)) < 1e-12


class TestTheRules:

    def test_the_parameters_and_the_tables(self):
        good = law_of(CEMENTED)
        assert shm.strain_hardening_problems(good) == []
        assert shm.strain_hardening_problems(law_of(DENSE)) == []
        for change, words in ((dict(young=0.0), "E > 0"), (dict(poisson=0.5), "nu < 0.5"),
                              (dict(phi=R(90.0)), "phi < 90"), (dict(cohesion=-1.0), "c >= 0"),
                              (dict(eps_f=-0.1), "eps_f"), (dict(eps_c=-0.1), "eps_c"),
                              (dict(psi=R(31.0)), "psi <= the limit phi"),
                              (dict(phi=0.0, psi=0.0, cohesion=0.0), "some strength"),
                              (dict(phi=float("nan")), "finite")):
            assert any(words in w for w in shm.strain_hardening_problems(good.replace(**change))), \
                change
        for table, words in (((), "1 to 50 rows"), (((0.0, 0.1, 0.0),) * 51, "1 to 50 rows"),
                             (((0.01, 0.5, 0.0),), "starts at kappa = 0"),
                             (((0.0, 0.5, 0.0), (0.0, 0.6, 0.0)), "grow strictly"),
                             (((0.0, 0.5, 0.0), (0.01, 1.6, 0.0)), "phi < 90"),
                             (((0.0, 0.5, -1.0),), "c >= 0"),
                             (((0.0, 0.5, 0.0), (0.01, 0.0, 0.0)), "some strength"),
                             (((0.0, 0.5),), "three finite numbers")):
            assert any(words in w for w in shm.table_problems(table)), table

    def test_no_strength_reduction(self):
        try:
            reduction.reduced(law_of(SAND), 1.5)
        except reduction.NotReducible as err:
            assert "hardening-softening" in str(err)
        else:
            raise AssertionError("reduced")

    def test_elements_coupled_and_varying(self):
        law = law_of(SAND)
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
        assert "strain_hardening" in {p.rule for p in m.problems(
            m.EngineModel(**{**t3.__dict__, "materials": (wet,)}))}
        varying = m.Material(law, point_values=(("young", (1.0,) * 2),))
        assert "strain_hardening" in {p.rule for p in m.problems(
            m.EngineModel(**{**t3.__dict__, "materials": (varying,)}))}
        bad = m.Material(law.replace(young=-1.0))
        assert "material" in {p.rule for p in m.problems(
            m.EngineModel(**{**t6.__dict__, "materials": (bad,)}))}


class TestRuleSeven:

    def test_every_option_moves_the_number(self):
        def run(law):
            legs = (lab.Leg((lab.STRESS, -100.0), (lab.STRAIN, -0.01), 10),
                    lab.Leg((lab.STRESS, -100.0), (lab.STRAIN, -0.03), 10))
            out = lab.point_test(law, lab.Test("axisymmetric", -100.0, legs))
            return np.array([o.strain[:2] + o.stress[:2] for o in out])
        base_law = StrainHardening(50000.0, 0.3, R(35.0), R(5.0), 20.0, 0.01, 0.01)
        base = run(base_law)
        moved = [base_law.replace(eps_c=0.0),                       # no softening
                 base_law.replace(eps_c=0.02), base_law.replace(eps_f=0.02),
                 base_law.replace(eps_f=0.0), base_law.replace(psi=R(10.0)),
                 base_law.replace(no_contraction=True),
                 StrainHardening.tabulated(50000.0, 0.3, R(5.0),        # a table, not the law
                                           [(0.0, 0.0, 20.0), (0.01, R(35.0), 20.0)])]
        for law in moved:
            got = run(law)
            assert np.max(np.abs(got - base) / (np.abs(base) + 1e-9)) > 1e-3, law
