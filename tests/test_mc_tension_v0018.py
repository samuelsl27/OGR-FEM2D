# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.18 (spec 008, T5; RF-1, D3; rule 8) — the tension cut-off of the
Mohr-Coulomb law at a Gauss point: the "Modified Mohr-Coulomb" of Clausen,
J. (2007), PhD thesis, Aalborg Universitet, §5.5, pp. 53-58.

The source, read on the page: the Rankine plane f_R = sigma_1 - sigma_t
(Eq. 5.25, tension positive, sigma_1 the greatest), associated; the Rankine
lines and points (Eqs. 5.26-5.27): the apex (t, t, t), sigma_R1 =
(t, t, k t - sigma_c), sigma_R2 = (t, k t - sigma_c, k t - sigma_c), with
k = (1 + sin phi)/(1 - sin phi) and sigma_c = 2 c sqrt(k) (Eq. 5.23); nine
regions (Table 5.4); the tangent on the Rankine plane, Eq. (5.28), and on
the line l_R1, Eq. (5.29).

Invariants protected:

* **every return satisfies its conditions**, written here apart from the
  law: the active surfaces at zero, the others not violated, the stress
  ordered, and trial - stress = sum lambda_k D n_k with every lambda >= 0
  (n_k the flow of each active surface, D the isotropic elasticity in
  principal axes), over random trials that reach the ten regions, with
  psi = 10 degrees, psi = 0 and Tresca;
* **the region is unique**: no other set of active surfaces gives a
  different admissible stress with non-negative multipliers;
* **the points of Clausen** (Eq. 5.27) are where the corner and the edge
  returns land, and the apex (t, t, t);
* **the tangent**: on the Rankine plane its normal part in principal axes
  is Eq. (5.28), E / (1 - nu^2) [[0, 0, 0], [0, 1, nu], [0, nu, 1]]; on
  l_R1 it is Eq. (5.29), E on sigma_3 only; on a point it is zero; and the
  tangent in (x, y) is the numerical derivative of the update in every
  region;
* **a uniform tension** reaches sigma_1 = t and stays there;
* **no cut-off where it does not act**: a state whose Mohr-Coulomb return
  leaves sigma_1 <= t gives the law without cut-off, bit for bit;
* **the mode**: TENSION on the Rankine returns, SHEAR | TENSION where both
  meet, SHEAR on the Mohr-Coulomb ones;
* **the range** (D3): 0 <= t < c cot(phi) is accepted, outside refused by
  name (any t >= 0 with phi = 0);
* **Rust gives what the reference gives**, point by point.

Mutations (T5): the Rankine flow not associated; the multipliers not
checked; the corner tried with only one set of three surfaces; the
tangent of the Rankine regions taken as the elastic one; the cut-off kept
only for sigma_2; Rust's tension column ignored.
"""
from __future__ import annotations

import itertools
import math
import random

import numpy as np

from ogr_fem2d.engine import interface
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference.laws import SHEAR, TENSION
from test_numpy_variant_v001 import _geometry

E, NU = 1000.0, 0.25
LAWS = {
    "psi 10": mc.MohrCoulomb(E, NU, 1.0, math.radians(30.0), math.radians(10.0), tension=0.3),
    "psi 0": mc.MohrCoulomb(E, NU, 1.0, math.radians(30.0), 0.0, tension=0.0),
    "Tresca": mc.MohrCoulomb(E, 0.3, 1.0, 0.0, 0.0, tension=0.5),
}
ALL_REGIONS = {"elastic", "plane", "right edge", "left edge", "tension plane", "tension edge",
               "tension apex", "tension and plane", "tension corner", "tension and edge"}


# ---------------------------------------------------- the source, written apart
def _k_and_sigma_c(law):
    sf = math.sin(law.phi)
    k = (1.0 + sf) / (1.0 - sf)
    return k, 2.0 * law.cohesion * math.cos(law.phi) / (1.0 - sf)     # = 2 c sqrt(k)


def _planes(law):
    """(g, r, flow) of every plane of the sextant, from Clausen's Eq. (5.23)
    written as k s1 - s3 = sigma_c (and its two neighbours) and Eq. (5.25)."""
    k, sc = _k_and_sigma_c(law)
    sp = math.sin(law.psi)
    m = (1.0 + sp) / (1.0 - sp)                     # the flow: m n1 - n3
    t = law.tension
    return {"M": ((k, 0.0, -1.0), sc, (m, 0.0, -1.0)),
            "MR": ((k, -1.0, 0.0), sc, (m, -1.0, 0.0)),
            "ML": ((0.0, k, -1.0), sc, (0.0, m, -1.0)),
            "R1": ((1.0, 0.0, 0.0), t, (1.0, 0.0, 0.0)),
            "R2": ((0.0, 1.0, 0.0), t, (0.0, 1.0, 0.0)),
            "R3": ((0.0, 0.0, 1.0), t, (0.0, 0.0, 1.0))}


def _d_principal(law):
    lam = law.young * law.poisson / ((1 + law.poisson) * (1 - 2 * law.poisson))
    g = law.young / (2 * (1 + law.poisson))
    return lam * np.ones((3, 3)) + 2 * g * np.eye(3)


def _conditions(law, trial, stress):
    """Whether ``stress`` is a return of ``trial`` with some set of active
    surfaces: on them (f = 0), inside the rest, ordered, and the difference
    a non-negative combination of their plastic directions. Returns the
    active sets that explain it."""
    planes, d = _planes(law), _d_principal(law)
    s, tr = np.array(stress), np.array(trial)
    scale = max(1.0, np.abs(tr).max(), law.cohesion)
    f = {n: np.dot(g, s) - r for n, (g, r, _) in planes.items()}
    if max(f.values()) > 1e-9 * scale or not (s[0] >= s[1] - 1e-9 * scale >= s[2] - 2e-9 * scale):
        return []
    on = [n for n, v in f.items() if abs(v) <= 1e-9 * scale]
    found = []
    for size in (1, 2, 3):
        for active in itertools.combinations(on, size):
            dirs = np.array([d @ np.array(planes[n][2]) for n in active]).T
            lam, *_ = np.linalg.lstsq(dirs, tr - s, rcond=None)
            if np.allclose(dirs @ lam, tr - s, atol=1e-9 * scale) and (lam >= -1e-12).all():
                found.append(active)
    return found


def _trials(seed, n, low=-4.0, high=3.0):
    rng = random.Random(seed)
    for _ in range(n):
        yield tuple(sorted((rng.uniform(low, high) for _ in range(3)), reverse=True))


class TestEveryReturn:
    def test_it_satisfies_its_conditions(self):
        for name, law in LAWS.items():
            seen = set()
            for trial in _trials(1, 3000):
                stress, region, _ = mc.return_principal(law, trial)
                seen.add(region)
                if region == "elastic":
                    assert stress == trial
                    continue
                assert _conditions(law, trial, stress), (name, region, trial)
            expected = ALL_REGIONS - ({"right edge", "left edge"} if name == "Tresca" else set())
            assert expected <= seen, (name, expected - seen)

    def test_the_region_is_unique(self):
        names = ["M", "MR", "ML", "R1", "R2", "R3"]
        for law in LAWS.values():
            for trial in _trials(2, 600):
                stress, region, _ = mc.return_principal(law, trial)
                if region == "elastic":
                    continue
                scale = max(abs(law.cohesion), law.tension, *(abs(x) for x in trial), 1.0)
                others = set()
                for size in (1, 2, 3):
                    for active in itertools.combinations(names, size):
                        found = mc._active_return(law, trial, active)
                        if found is None:
                            continue
                        s, lam, d = found
                        if (all(lk * max(abs(x) for x in dk) >= -1e-12 * scale
                                for lk, dk in zip(lam, d)) and mc._admissible(law, s, scale)):
                            others.add(tuple(round(x / scale, 9) for x in s))
                assert others == {tuple(round(x / scale, 9) for x in stress)}, (trial, region)

    def test_the_points_of_clausen(self):
        for law in LAWS.values():
            k, sc = _k_and_sigma_c(law)
            t = law.tension
            points = {"tension corner": (t, t, k * t - sc),
                      "tension and edge": (t, k * t - sc, k * t - sc),
                      "tension apex": (t, t, t)}
            met = set()
            for trial in _trials(3, 6000, -5.0, 6.0):
                stress, region, _ = mc.return_principal(law, trial)
                if region in points:
                    assert np.allclose(stress, points[region], rtol=1e-12, atol=1e-12)
                    met.add(region)
            assert met == set(points)


class TestTheTangent:
    def test_the_rankine_plane_and_line_are_clausen_s(self):
        law = LAWS["psi 10"]
        de = _d_principal(law)
        plane = np.array(mc.principal_derivatives(law, "tension plane")) @ de
        e, nu = law.young, law.poisson
        assert np.allclose(plane, e / (1 - nu ** 2) * np.array([[0, 0, 0], [0, 1, nu], [0, nu, 1]]),
                           rtol=1e-12, atol=1e-9)
        line = np.array(mc.principal_derivatives(law, "tension edge")) @ de
        assert np.allclose(line, np.diag([0.0, 0.0, e]), rtol=1e-12, atol=1e-9)
        for point in ("tension apex", "tension corner", "tension and edge"):
            assert np.array(mc.principal_derivatives(law, point)).tolist() == [[0.0] * 3] * 3

    def test_it_is_the_derivative(self):
        rng = random.Random(4)
        for law in LAWS.values():
            seen = set()
            for _ in range(3000):
                s0 = (rng.uniform(-2, 1), rng.uniform(-2, 1), rng.uniform(-2, 1), rng.uniform(-1, 1))
                eps = tuple(rng.uniform(-4e-3, 4e-3) for _ in range(3))
                u = mc.update(law, s0, eps, tangent=True)
                if u.region in seen:
                    continue
                h, numeric = 1e-9, np.zeros((3, 3))
                ok = True
                for j in range(3):
                    up, dn = list(eps), list(eps)
                    up[j] += h
                    dn[j] -= h
                    a, b = mc.update(law, s0, tuple(up)), mc.update(law, s0, tuple(dn))
                    if a.region != u.region or b.region != u.region:
                        ok = False
                        break
                    numeric[:, j] = (np.array(a.stress)[[0, 1, 3]] - np.array(b.stress)[[0, 1, 3]]) / (2 * h)
                if not ok:
                    continue
                assert np.allclose(u.tangent, numeric, rtol=1e-5, atol=1e-5 * law.young), u.region
                seen.add(u.region)
            assert {"tension plane", "tension and plane", "tension edge"} <= seen


class TestPaths:
    def test_a_uniform_tension_stays_at_t(self):
        law = LAWS["psi 10"]
        stress = (0.0, 0.0, 0.0, 0.0)
        peaks = []
        for _ in range(20):
            u = mc.update(law, stress, (1e-4, 0.0, 0.0))
            stress = u.stress
            peaks.append(max(mc.principal_in_plane(stress[0], stress[1], stress[3])[0], stress[2]))
        assert peaks[0] < law.tension and max(peaks) <= law.tension * (1 + 1e-12)
        assert all(abs(p - law.tension) < 1e-12 for p in peaks[-5:])

    def test_no_cut_off_where_it_does_not_act(self):
        rng = random.Random(5)
        with_t = LAWS["psi 10"]
        without = mc.MohrCoulomb(with_t.young, with_t.poisson, with_t.cohesion, with_t.phi, with_t.psi)
        compared = 0
        for trial in _trials(6, 2000, -8.0, 0.2):
            ref = mc.return_principal(without, trial)
            if ref[0][0] > with_t.tension:
                continue
            assert mc.return_principal(with_t, trial) == ref
            compared += 1
        assert compared > 1000

    def test_the_mode(self):
        modes = {r: mc.MODES[r] for r in ALL_REGIONS}
        assert modes["elastic"] == 0
        assert {modes[r] for r in ("plane", "right edge", "left edge")} == {SHEAR}
        assert {modes[r] for r in ("tension plane", "tension edge", "tension apex")} == {TENSION}
        assert {modes[r] for r in ("tension and plane", "tension corner", "tension and edge")} \
            == {SHEAR | TENSION}


class TestTheRange:
    def test_accepted_and_refused(self):
        def problems(law):
            model = em.EngineModel(em.PLANE_STRAIN, ((0, 0), (1, 0), (0, 1), (0.5, 0), (0.5, 0.5), (0, 0.5)),
                                   ((0, 1, 2, 3, 4, 5),), (em.Material(law),), (0,),
                                   (em.Stage(active=(True,)),))
            return {p.rule for p in em.problems(model)}
        phi, c = math.radians(30.0), 1.0
        apex = c / math.tan(phi)
        for t in (0.0, 0.5, apex * 0.999):
            assert "material" not in problems(mc.MohrCoulomb(E, NU, c, phi, 0.0, tension=t)), t
        for t in (-0.1, apex, 2 * apex, math.inf, math.nan):
            assert "material" in problems(mc.MohrCoulomb(E, NU, c, phi, 0.0, tension=t)), t
        assert "material" not in problems(mc.MohrCoulomb(E, NU, c, 0.0, 0.0, tension=50.0))


class TestRust:
    def test_point_by_point(self):
        rng = np.random.default_rng(7)
        for law in LAWS.values():
            n = 3000
            start = np.column_stack([rng.uniform(-2.0, 1.0, (n, 3)), rng.uniform(-1.0, 1.0, n)])
            strains = rng.uniform(-4e-3, 4e-3, (n, 3))
            ref = [law.integrate(tuple(s), (), tuple(e)) for s, e in zip(start, strains)]
            got = RUST.prepare(_geometry(np.tile(interface.material_row(law), (n, 1)))).integrate(
                start, strains)
            assert np.allclose(got.stresses, [r.stress for r in ref], rtol=1e-12, atol=1e-12)
            assert np.allclose(got.tangents, [r.tangent for r in ref], rtol=1e-10, atol=1e-9 * E)
            assert list(got.modes) == [r.mode for r in ref]
            assert {r.region for r in ref} >= {"tension plane", "tension and plane"}
