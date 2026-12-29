# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.19 (spec 008, T13 and T14; RF-3, RF-5, RF-7, D5, D8; rule 8) — the
generalized Hoek-Brown law at a Gauss point.

The source, read on the page: Clausen (2007), chapter 6: the criterion,
Eq. (6.7); the apex, Eq. (6.8); the edges, Eqs. (6.11)-(6.12); the
potential, Eq. (6.13); Koiter's rule on the edges with the neighbour
potentials, Eqs. (6.48)-(6.52); the apex region, Eqs. (6.33)-(6.41); the
choice of the return, §6.4.2; dk_g/dsigma_1, Eq. (6.43).

Invariants protected:

* **every return satisfies its conditions**, written apart from the law:
  on the surface, f = 0 (Eq. 6.7) and trial - stress = dlambda D b(stress)
  with dlambda >= 0, b = (k_g, 0, -1); on l_1, sigma_1 = sigma_2, f = 0 and
  trial - stress = D (dl b + dl_n b_n) with b_n = (0, k_g, -1) and both
  multipliers >= 0 (Eq. 6.52); on l_2, sigma_2 = sigma_3 with b_n = (k_g,
  -1, 0); at the apex, the stress (sigma_a, sigma_a, sigma_a), sigma_a = s
  sigma_ci / m_b (Eq. 6.8); with a = 0.55 and with a = 0.5, associated and
  not, and with s = 0 (the apex at the origin);
* **the choice of Clausen** (§6.4.2): when the surface return leaves
  sigma_2 >= sigma_1 the return is l_1, when sigma_2 <= sigma_3, l_2;
* **a = 0.5 is the Hoek-Brown of 1980** in Clausen's form: sigma_1 -
  sigma_3 = sqrt(s sigma_ci^2 - m sigma_ci sigma_1) on the surface;
* **m_g = 0 cannot reach the apex**: refused, as Mohr-Coulomb with psi = 0;
* **the tangent** is the numerical derivative on the surface and the edges;
* **the brittle law** (D5 and D5 bis: the law reads the mark, the solver
  writes it, tests/test_brittle_drop_v0021.py): an unmarked point yields on
  the PEAK surface and its mark comes back 0; marked, from the stress that
  step started with, it lands on the residual one, with RESIDUAL in its
  mode;
* **Rust gives what the reference gives**, point by point and in a coarse
  ring, with the mark;
* **the domain** (RF-7): a out of [0.5, 1), m_g > m_b, residual above
  peak, m_g > m_b_r, refused by name. (Axisymmetry was refused too until
  v0.0.22: tests/test_case_012_v0022.py.)

Mutations (T13): the potential taken as the criterion (m_g ignored); the
neighbour potential of l_1 that of l_2; the step back of Eq. (6.24) removed;
the normals of the apex planes not oriented; the residual surface taken for
the drop; Rust's residual row ignored.
"""
from __future__ import annotations

import math
import random

import numpy as np

import _hole
from ogr_fem2d.engine import interface
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import hoek_brown as hb
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.laws import RESIDUAL, SHEAR
from test_numpy_variant_v001 import _geometry

E, NU = 5000.0, 0.25
LAWS = {
    "a 0.55, m_g 1": hb.HoekBrown(E, NU, 50.0, 2.0, 0.004, 0.55, 1.0),
    "a 0.5, associated": hb.HoekBrown(E, NU, 50.0, 2.0, 0.004, 0.5, 2.0),
    "a 0.5, s 0": hb.HoekBrown(E, NU, 50.0, 2.0, 0.0, 0.5, 1.0),
}


def _f(law, s1, s3):
    """Eq. (6.7), written apart."""
    return s1 - s3 - law.sigma_ci * (law.s - law.mb * s1 / law.sigma_ci) ** law.a


def _kg(law, s1):
    """k_g = dg/dsigma_1 of Eq. (6.13) with s_g = s, a_g = a."""
    if law.mg == 0.0:
        return 1.0
    return 1.0 + law.a * law.mg * (law.s - law.mg * s1 / law.sigma_ci) ** (law.a - 1.0)


def _d():
    lam = E * NU / ((1 + NU) * (1 - 2 * NU))
    return lam * np.ones((3, 3)) + E / (1 + NU) * np.eye(3)


def _trials(seed, n, low=-30.0, high=2.0):
    rng = random.Random(seed)
    for _ in range(n):
        yield tuple(sorted((rng.uniform(low, high) for _ in range(3)), reverse=True))


class TestEveryReturn:
    def test_it_satisfies_its_conditions(self):
        d = _d()
        for name, law in LAWS.items():
            seen = set()
            for trial in _trials(1, 4000):
                try:
                    stress, region, _ = hb.return_principal(law, trial)
                except mc.ReturnMappingError:
                    continue
                seen.add(region)
                s, tr = np.array(stress), np.array(trial)
                corrector = np.linalg.solve(d, tr - s)            # the plastic strain
                if region == "elastic":
                    continue
                if region == "apex":
                    assert np.allclose(s, law.s * law.sigma_ci / law.mb, rtol=1e-12, atol=1e-12)
                    continue
                assert abs(_f(law, s[0], s[2])) < 1e-9 * law.sigma_ci, (name, region)
                kg = _kg(law, s[0])
                if region == "surface":
                    b = np.array([kg, 0.0, -1.0])
                    lam = corrector @ b / (b @ b)
                    assert lam >= 0.0 and np.allclose(corrector, lam * b, rtol=1e-8, atol=1e-12)
                    assert s[0] >= s[1] - 1e-9 and s[1] >= s[2] - 1e-9
                else:
                    b = np.array([kg, 0.0, -1.0])
                    bn = np.array([0.0, kg, -1.0]) if region == "l1" else np.array([kg, -1.0, 0.0])
                    pair = (0, 1) if region == "l1" else (1, 2)
                    assert abs(s[pair[0]] - s[pair[1]]) < 1e-9 * law.sigma_ci
                    lam, *_ = np.linalg.lstsq(np.column_stack([b, bn]), corrector, rcond=None)
                    assert np.allclose(np.column_stack([b, bn]) @ lam, corrector, rtol=1e-8, atol=1e-12)
                    assert (lam >= -1e-12).all(), (name, region, lam)
            assert {"elastic", "surface", "l1", "l2"} <= seen, (name, seen)

    def test_the_apex(self):
        """Non-associated with s > 0, a predictor beyond the apex goes to it.
        Where k_g(sigma_a) is infinite (associated, or s = 0 with a < 1) the
        apex region degenerates (Eq. 6.36): the same predictor lands on l_1
        next to the apex, which satisfies its conditions (the test above)."""
        for name, law in LAWS.items():
            a = law.apex
            assert a == law.s * law.sigma_ci / law.mb
            stress, region, _ = hb.return_principal(law, (a + 0.3, a + 0.2, a + 0.1))
            if name == "a 0.55, m_g 1":
                assert region == "apex" and stress == (a, a, a)
            else:
                assert region in ("apex", "l1") and abs(stress[0] - a) < 1e-3 * law.sigma_ci

    def test_the_choice_of_clausen(self):
        law = LAWS["a 0.55, m_g 1"]
        for trial in _trials(2, 3000):
            try:
                _stress, region, _ = hb.return_principal(law, trial)
            except mc.ReturnMappingError:
                continue
            if region not in ("l1", "l2") or hb.apex_return(law, trial):
                continue
            y = hb._newton(law, "surface", trial, [min(trial[0], law.apex - 1e-6 * 50), trial[1],
                                                   trial[2], 0.0])
            if y is None:
                continue
            assert (y[1] >= y[0]) == (region == "l1"), (trial, region, y)

    def test_a_half_is_the_1980_form(self):
        law = LAWS["a 0.5, associated"]
        for trial in _trials(3, 500):
            stress, region, _ = hb.return_principal(law, trial)
            if region in ("surface", "l1", "l2"):
                s1, s3 = stress[0], stress[2]
                assert math.isclose(s1 - s3, math.sqrt(law.s * law.sigma_ci ** 2
                                                       - law.mb * law.sigma_ci * s1),
                                    rel_tol=1e-9, abs_tol=1e-9)

    def test_no_dilatancy_cannot_reach_the_apex(self):
        law = hb.HoekBrown(E, NU, 50.0, 2.0, 0.004, 0.55, 0.0)
        try:
            hb.return_principal(law, (1.0, 0.9, 0.8))
        except mc.ReturnMappingError:
            pass
        else:
            raise AssertionError("an apex return with m_g = 0 was accepted")


class TestTheTangent:
    def test_it_is_the_derivative(self):
        rng = random.Random(4)
        for name, law in LAWS.items():
            seen = set()
            for _ in range(6000):
                s0 = tuple(rng.uniform(-20, 0.3) for _ in range(3)) + (rng.uniform(-5, 5),)
                eps = tuple(rng.uniform(-3e-3, 3e-3) for _ in range(3))
                try:
                    stress, region, tangent = hb.update(law, s0, eps)
                except mc.ReturnMappingError:
                    continue
                if region in seen or region == "apex":
                    continue
                h, numeric, ok = 1e-8, np.zeros((3, 3)), True
                for j in range(3):
                    up, dn = list(eps), list(eps)
                    up[j] += h
                    dn[j] -= h
                    try:
                        a, b = hb.update(law, s0, tuple(up)), hb.update(law, s0, tuple(dn))
                    except mc.ReturnMappingError:
                        ok = False
                        break
                    if a[1] != region or b[1] != region:
                        ok = False
                        break
                    numeric[:, j] = (np.array(a[0])[[0, 1, 3]] - np.array(b[0])[[0, 1, 3]]) / (2 * h)
                if not ok:
                    continue
                assert np.allclose(tangent, numeric, rtol=1e-5, atol=1e-5 * E), (name, region)
                seen.add(region)
            assert {"elastic", "surface", "l1", "l2"} <= seen, (name, seen)


class TestTheDrop:
    def test_peak_then_residual(self):
        law = hb.HoekBrown(E, NU, 50.0, 2.0, 0.004, 0.55, 0.5, residual_mb=1.0, residual_s=0.0005,
                           residual_a=0.6)
        eps = (2e-4, -4e-4, 0.0)

        def on(m, stress):
            hi, lo, _ = mc.principal_in_plane(stress[0], stress[1], stress[3])
            s = sorted((hi, lo, stress[2]), reverse=True)
            return _f(m, s[0], s[2])

        stress, path = (-2.0, -2.0, -2.0, 0.0), []
        for _ in range(15):
            u = law.integrate(stress, (0.0,), eps)
            path.append((stress, u))
            stress = u.stress
        first = next(k for k, (_s, u) in enumerate(path) if u.mode)
        assert 0 < first < 14 and all(u.mode == 0 for _s, u in path[:first])
        for _s, u in path[first:]:
            # unmarked: on the PEAK surface, no RESIDUAL, and not marked by the law
            assert u.state == (0.0,) and u.mode == SHEAR
            assert abs(on(law.peak(), u.stress)) < 1e-9 * law.sigma_ci
        # marked in the step that reached the peak: the drop to the residual surface
        stress, state = path[first][0], (1.0,)
        for _ in range(4):
            u = law.integrate(stress, state, eps)
            assert u.state == (1.0,) and u.mode & RESIDUAL and u.mode & SHEAR
            assert abs(on(law.residual(), u.stress)) < 1e-9 * law.sigma_ci
            stress, state = u.stress, u.state

def _ring(law, variant):
    """The coarse ring of tests/test_mc_residual_v0018.py, solved."""
    mesh, m = _hole.model(21.0, 4, 2, 1.5, law)
    n = 3 * len(mesh.elements)
    return solver.solve_stage(m, [_hole.FIELD] * n, [0.0] * (2 * len(mesh.nodes)), 10, 1e-10, 25,
                              4, variant)


class TestRust:
    def test_point_by_point(self):
        rng = np.random.default_rng(10)
        laws = list(LAWS.values()) + [hb.HoekBrown(E, NU, 50.0, 2.0, 0.004, 0.55, 0.5, residual_mb=1.0,
                                                   residual_s=0.0005, residual_a=0.6)]
        for law in laws:
            n = 2000
            start = np.column_stack([rng.uniform(-20, 0.5, (n, 3)), rng.uniform(-5, 5, n)])
            strains = rng.uniform(-3e-3, 3e-3, (n, 3))
            # and as many next to the apex, where its conditions decide (spec 038, D12)
            near = law.s * law.sigma_ci / law.mb
            start = np.vstack([start, np.column_stack([rng.uniform(-3 * near, 3 * near, (n, 3)),
                                                       rng.uniform(-near, near, n)])])
            strains = np.vstack([strains, rng.uniform(-1, 1, (n, 3)) * near / E])
            states = rng.integers(0, 2, (2 * n, 1)).astype(float)
            ok, ref = [], []
            for s, e, a in zip(start, strains, states):
                try:
                    ref.append(law.integrate(tuple(s), tuple(a[:law.n_state]), tuple(e)))
                    ok.append(True)
                except mc.ReturnMappingError:
                    ok.append(False)
            ok = np.array(ok)
            got = RUST.prepare(_geometry(np.tile(interface.material_row(law), (ok.sum(), 1)))).integrate(
                start[ok], strains[ok], states[ok] if law.n_state else None)
            assert np.allclose(got.stresses, [r.stress for r in ref], rtol=1e-12, atol=1e-11)
            assert np.allclose(got.tangents, [r.tangent for r in ref], rtol=1e-9, atol=1e-9 * E)
            assert list(got.modes) == [r.mode for r in ref]
            if law.n_state:
                assert np.array_equal(got.states, [r.state for r in ref])

    def test_in_a_coarse_ring(self):
        """The excavated ring of spec 001 (the coarse mesh of the residual
        tests), plane strain T6: Rust solves what the reference solves, with
        and without the drop to residual, the marks included."""
        closed = _hole.closed
        for law in (hb.HoekBrown(closed.E, closed.NU, 20.0, 0.5, 0.001, 0.55, 0.2),
                    hb.HoekBrown(closed.E, closed.NU, 20.0, 0.6, 0.001, 0.55, 0.3, residual_mb=0.45,
                                 residual_s=0.0005, residual_a=0.55)):
            ref, rust = (_ring(law, v) for v in (solver.REFERENCE, RUST))
            assert 0 < sum(ref.plastic) < len(ref.plastic)
            if law.n_state:
                assert any(s[0] for s in ref.states) and rust.states == ref.states
            assert rust.modes == ref.modes
            assert np.allclose(rust.stresses, ref.stresses, rtol=1e-10, atol=1e-10 * closed.P0)


class TestTheDomain:
    def test_refused_by_name(self):
        good = hb.HoekBrown(E, NU, 50.0, 2.0, 0.004, 0.55, 1.0, residual_mb=1.0, residual_s=0.001,
                            residual_a=0.6)
        assert em.hoek_brown_problems(good) == []
        bad = {
            "a below 0.5": hb.HoekBrown(E, NU, 50.0, 2.0, 0.004, 0.4, 1.0),
            "a = 1": hb.HoekBrown(E, NU, 50.0, 2.0, 0.004, 1.0, 1.0),
            "m_g above m_b": hb.HoekBrown(E, NU, 50.0, 2.0, 0.004, 0.55, 3.0),
            "residual above": hb.HoekBrown(E, NU, 50.0, 2.0, 0.004, 0.55, 1.0, residual_mb=3.0,
                                           residual_s=0.001, residual_a=0.6),
            "m_g above m_b_r": hb.HoekBrown(E, NU, 50.0, 2.0, 0.004, 0.55, 1.5, residual_mb=1.0,
                                            residual_s=0.001, residual_a=0.6),
            "incomplete": hb.HoekBrown(E, NU, 50.0, 2.0, 0.004, 0.55, 1.0, residual_mb=1.0),
            "sigma_ci zero": hb.HoekBrown(E, NU, 0.0, 2.0, 0.004, 0.55, 1.0),
        }
        for name, law in bad.items():
            assert em.hoek_brown_problems(law), name
