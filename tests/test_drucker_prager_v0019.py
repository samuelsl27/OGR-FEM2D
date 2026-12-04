# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.19 (spec 008, T11 and T12; RF-2, RF-5, RF-7, D7; rule 8) — the
Drucker-Prager law at a Gauss point.

The source, read on the page: de Souza Neto, Perić and Owen (2008), Eqs.
(6.121)-(6.124) (the surface and its three matches to Mohr-Coulomb),
(6.162)-(6.165) (the potential), (8.112)-(8.123) (the return to the cone
and to the apex), (8.132)-(8.133) and (8.140) (the tangent), and SUDP
(the apex at c xi / eta; the printed Eqs. 8.118 and 8.120 swap the bars).

Invariants protected:

* **the matches**, written here from Eqs. (6.122)-(6.124): the law's eta
  and xi are those; the three cones share the apex of Mohr-Coulomb, c cot
  phi (dSN, p. 168); the outer cone touches Mohr-Coulomb on its compression
  meridian (sigma_1 = sigma_2 > sigma_3, tension positive) and the inner one
  on its extension meridian (sigma_1 > sigma_2 = sigma_3);
* **every return satisfies its conditions**, written apart: on the cone,
  Phi = 0, the deviator scaled from the trial one, the pressure p_trial -
  K eta_bar dgamma with dgamma = Phi_trial / (G + K eta eta_bar); at the
  apex, J2 = 0 and p = c xi / eta, the apex of the surface; with psi = 0
  the apex is refused;
* **the tangent** is the numerical derivative of the update on the cone,
  elastic inside and zero at the apex;
* **Rust gives what the reference gives**, point by point and in a coarse
  ring;
* **the domain** (RF-7): psi > phi, c < 0, an unknown match, axisymmetry
  and T3, refused by name.

Mutations (T11): the outer and inner matches swapped; eta_bar taken as eta
(associated always); the apex at c xi / eta_bar (the printed text); the
volumetric term of the tangent without eta_bar; Rust's match index ignored.
"""
from __future__ import annotations

import math
import random

import numpy as np

import _hole
from ogr_fem2d.engine import interface
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import drucker_prager as dp
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference import solver
from test_numpy_variant_v001 import _geometry

E, NU, C = 1000.0, 0.25, 1.0
PHI, PSI = math.radians(30.0), math.radians(10.0)


def _written(fit, angle):
    """Eqs. (6.122)-(6.124), written apart from the law."""
    s, t = math.sin(angle), math.tan(angle)
    if fit == "outer":
        return 6 * s / (math.sqrt(3) * (3 - s)), 6 * math.cos(angle) / (math.sqrt(3) * (3 - s))
    if fit == "inner":
        return 6 * s / (math.sqrt(3) * (3 + s)), 6 * math.cos(angle) / (math.sqrt(3) * (3 + s))
    return 3 * t / math.sqrt(9 + 12 * t * t), 3 / math.sqrt(9 + 12 * t * t)


class TestTheMatches:
    def test_eta_and_xi_are_the_book_s(self):
        for fit in dp.FITS:
            law = dp.DruckerPrager(E, NU, C, PHI, PSI, fit)
            assert (law.eta, law.xi) == _written(fit, PHI)
            assert law.eta_bar == _written(fit, PSI)[0]

    def test_the_same_apex_as_mohr_coulomb(self):
        for fit in dp.FITS:
            law = dp.DruckerPrager(E, NU, C, PHI, PSI, fit)
            assert math.isclose(law.cohesion * law.xi / law.eta, C / math.tan(PHI), rel_tol=1e-12)

    def test_the_meridians(self):
        law_mc = mc.MohrCoulomb(E, NU, C, PHI, PSI)
        for p in (-5.0, -1.0, 0.5):
            # compression meridian, sigma_1 = sigma_2 = s, sigma_3 on Mohr-Coulomb
            sf = math.sin(PHI)
            # s - s3 + (s + s3) sf = 2 c cos phi, with (2 s + s3) / 3 = p
            s = (2 * C * math.cos(PHI) + p * 3 * (1 - sf)) / ((1 + sf) + 2 * (1 - sf))
            s3 = 3 * p - 2 * s
            assert abs(mc.yield_function(law_mc, s, s3)) < 1e-12
            outer = dp.DruckerPrager(E, NU, C, PHI, PSI, "outer")
            assert abs(dp.yield_function(outer, (s, s, s3, 0.0))) < 1e-12
            # extension meridian, sigma_1 = s1, sigma_2 = sigma_3 = s
            s = (3 * p * (1 + sf) - 2 * C * math.cos(PHI)) / (2 * (1 + sf) + (1 - sf))
            s1 = 3 * p - 2 * s
            assert abs(mc.yield_function(law_mc, s1, s)) < 1e-12
            inner = dp.DruckerPrager(E, NU, C, PHI, PSI, "inner")
            assert abs(dp.yield_function(inner, (s1, s, s, 0.0))) < 1e-12


def _cases(seed, n):
    rng = random.Random(seed)
    for _ in range(n):
        yield ((rng.uniform(-3, 1), rng.uniform(-3, 1), rng.uniform(-3, 1), rng.uniform(-1, 1)),
               tuple(rng.uniform(-4e-3, 4e-3) for _ in range(3)))


class TestEveryReturn:
    def test_it_satisfies_its_conditions(self):
        g, k = E / (2 * (1 + NU)), E / (3 * (1 - 2 * NU))
        for fit in dp.FITS:
            law = dp.DruckerPrager(E, NU, C, PHI, PSI, fit)
            seen = set()
            for s0, eps in _cases(1, 2000):
                stress, region, _ = dp.update(law, s0, eps)
                seen.add(region)
                from ogr_fem2d.engine.reference.elastic import stress_increment
                inc = stress_increment(E, NU, eps)
                trial = [a + b for a, b in zip(s0, inc)]
                pt = sum(trial[:3]) / 3
                dev_t = [trial[0] - pt, trial[1] - pt, trial[2] - pt, trial[3]]
                root_t = math.sqrt(0.5 * sum(x * x for x in dev_t[:3]) + dev_t[3] ** 2)
                phi_t = root_t + law.eta * pt - law.xi * C
                if region == "elastic":
                    assert phi_t <= 1e-9
                    continue
                p = sum(stress[:3]) / 3
                dev = [stress[0] - p, stress[1] - p, stress[2] - p, stress[3]]
                if region == "cone":
                    dgamma = phi_t / (g + k * law.eta * law.eta_bar)
                    assert abs(dp.yield_function(law, stress)) < 1e-10
                    assert math.isclose(p, pt - k * law.eta_bar * dgamma, rel_tol=1e-12, abs_tol=1e-12)
                    factor = 1 - g * dgamma / root_t
                    assert np.allclose(dev, [factor * x for x in dev_t], rtol=1e-12, atol=1e-12)
                else:
                    assert max(abs(x) for x in dev) < 1e-12
                    assert math.isclose(p, C * law.xi / law.eta, rel_tol=1e-12)
            assert seen == {"elastic", "cone", "apex"}, (fit, seen)

    def test_the_apex_with_psi_zero_is_refused(self):
        law = dp.DruckerPrager(E, NU, C, PHI, 0.0)
        try:
            dp.update(law, (3.0, 3.0, 3.0, 0.0), (1e-2, 1e-2, 0.0))
        except mc.ReturnMappingError:
            pass
        else:
            raise AssertionError("an apex return with psi = 0 was accepted")


class TestTheTangent:
    def test_it_is_the_derivative(self):
        for fit in dp.FITS:
            law = dp.DruckerPrager(E, NU, C, PHI, PSI, fit)
            seen = set()
            for s0, eps in _cases(2, 3000):
                stress, region, tangent = dp.update(law, s0, eps)
                if region in seen:
                    continue
                h, numeric, ok = 1e-9, np.zeros((3, 3)), True
                for j in range(3):
                    up, dn = list(eps), list(eps)
                    up[j] += h
                    dn[j] -= h
                    a, b = dp.update(law, s0, tuple(up)), dp.update(law, s0, tuple(dn))
                    if a[1] != region or b[1] != region:
                        ok = False
                        break
                    numeric[:, j] = (np.array(a[0])[[0, 1, 3]] - np.array(b[0])[[0, 1, 3]]) / (2 * h)
                if not ok:
                    continue
                assert np.allclose(tangent, numeric, rtol=1e-5, atol=1e-5 * E), (fit, region)
                seen.add(region)
            assert seen == {"elastic", "cone", "apex"}

def _ring(law, variant):
    """The coarse ring of tests/test_mc_residual_v0018.py, solved."""
    mesh, m = _hole.model(21.0, 4, 2, 1.5, law)
    n = 3 * len(mesh.elements)
    return solver.solve_stage(m, [_hole.FIELD] * n, [0.0] * (2 * len(mesh.nodes)), 10, 1e-10, 25,
                              4, variant)


class TestRust:
    def test_point_by_point(self):
        rng = np.random.default_rng(9)
        for fit in dp.FITS:
            law = dp.DruckerPrager(E, NU, C, PHI, PSI, fit)
            n = 2000
            start = np.column_stack([rng.uniform(-3, 1, (n, 3)), rng.uniform(-1, 1, n)])
            strains = rng.uniform(-4e-3, 4e-3, (n, 3))
            ref = [law.integrate(tuple(s), (), tuple(e)) for s, e in zip(start, strains)]
            got = RUST.prepare(_geometry(np.tile(interface.material_row(law), (n, 1)))).integrate(
                start, strains)
            assert np.allclose(got.stresses, [r.stress for r in ref], rtol=1e-12, atol=1e-12)
            assert np.allclose(got.tangents, [r.tangent for r in ref], rtol=1e-10, atol=1e-9 * E)
            assert list(got.modes) == [r.mode for r in ref]

    def test_in_a_coarse_ring(self):
        """The excavated ring of spec 001 (the coarse mesh of the residual
        tests), plane strain T6: Rust solves what the reference solves, with
        the plane strain match and with the outer one."""
        closed = _hole.closed
        for fit in ("plane_strain", "outer"):
            law = dp.DruckerPrager(closed.E, closed.NU, 3.0, math.radians(10.0), math.radians(5.0),
                                   fit)
            ref, rust = (_ring(law, v) for v in (solver.REFERENCE, RUST))
            assert 0 < sum(ref.plastic) < len(ref.plastic), fit
            assert rust.modes == ref.modes
            assert np.allclose(rust.stresses, ref.stresses, rtol=1e-10, atol=1e-10 * closed.P0)


class TestTheDomain:
    def _problems(self, law, nodes=6, analysis=em.PLANE_STRAIN):
        six = ((0, 0), (1, 0), (0, 1), (0.5, 0), (0.5, 0.5), (0, 0.5))
        model = em.EngineModel(analysis, six[:nodes] if nodes == 6 else six[:3],
                               ((0, 1, 2, 3, 4, 5)[:nodes],), (em.Material(law),), (0,),
                               (em.Stage(active=(True,)),))
        return {p.rule for p in em.problems(model)}

    def test_refused_by_name(self):
        assert "material" not in self._problems(dp.DruckerPrager(E, NU, C, PHI, PSI))
        for bad in (dp.DruckerPrager(E, NU, C, PHI, PHI + 0.1), dp.DruckerPrager(E, NU, -1.0, PHI, PSI),
                    dp.DruckerPrager(E, NU, C, PHI, PSI, "cone")):
            assert "material" in self._problems(bad), bad
        assert "plasticity_not_validated" in self._problems(dp.DruckerPrager(E, NU, C, PHI, PSI), 3)
        assert "plasticity_not_validated" in self._problems(dp.DruckerPrager(E, NU, C, PHI, PSI),
                                                            6, em.AXISYMMETRIC)
