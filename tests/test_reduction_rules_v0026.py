# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.26 (spec 009, T1; D5, D6, D8, D9, D10) — the rules of the shear
strength reduction, ``engine/reference/reduction.py``.

The sources, read on the page: Griffiths and Lane (1999), Geotechnique
49(3), Eqs. (4) and (5), p. 390 (c / F and arctan(tan phi / F)); Sysala et
al. (2021), IJNAMG 45, Eq. (2.1), p. 5 of the arXiv copy (the dilatancy as
the friction); de Souza Neto, Perić and Owen (2008), Eq. (6.124), the
plane-strain match of Drucker-Prager, written here by hand.

Invariants protected:

* **each rule is its expression**, written here and not taken from the
  module: Mohr-Coulomb c, phi, psi, the tension cut-off (sigma_t / max(F, 1):
  divided by F < 1 it would end above the apex, which does not move; the
  owner's decision of 2026-12-05, found in this task) and the residual
  values; Drucker-Prager c, phi and psi, with eta, xi and eta_bar those of
  Eq. (6.124) for the reduced angles (matched again, not divided);
* **F = 1 is the law itself**, bit for bit (arctan(tan x) is not x in the
  last bit);
* **every copy is a valid law of the engine** (engine/model.py) over a sweep
  of F from 0.01 to 100, with a cut-off, residual values and psi = phi:
  psi_F <= phi_F, psi_F <= phi_r,F, sigma_t,F < c_F cot phi_F hold by
  themselves;
* **an associated law stays associated**, and psi = 0 stays 0; the apex of
  Mohr-Coulomb, c cot phi, does not move;
* **the elastic law is itself; Hoek-Brown is refused** with its reason
  (D9); a factor that is not a finite number > 0, refused.

Mutations (v0.0.26, by hand on reduction.py): c not divided; phi divided
instead of tan phi; psi not reduced; sigma_t not reduced; sigma_t divided
by F also below 1; the residual c, the residual phi, the residual tension
not reduced; F = 1 through the formulas; the elastic law not itself. Each
one makes a test fail.
"""
from __future__ import annotations

import math

from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.reference import drucker_prager as dp
from ogr_fem2d.engine.reference import reduction as rd
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.engine.reference.hoek_brown import HoekBrown
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb

E, NU = 1.0e5, 0.3
C, PHI, PSI = 10.0, math.radians(30.0), math.radians(10.0)
SIGMA_T = 5.0
C_R, PHI_R, T_R = 4.0, math.radians(25.0), 2.0
FACTORS = (0.01, 0.1, 0.5, 0.8, 1.0, 1.2195, 1.5, 2.0, 7.3, 100.0)
SWEEP = [10.0 ** (k / 20.0) for k in range(-40, 41)]          # 0.01 to 100


def _close(a, b):
    assert math.isclose(a, b, rel_tol=1e-14, abs_tol=1e-15), (a, b)


def _reduced_angle(x, f):
    # arctan(tan x / F): Griffiths and Lane (1999), Eq. (5); Sysala et al.
    # (2021), Eq. (2.1), for phi and for psi
    return math.atan(math.tan(x) / f)


def _problems(law):
    six = ((0, 0), (1, 0), (0, 1), (0.5, 0), (0.5, 0.5), (0, 0.5))
    model = em.EngineModel(em.PLANE_STRAIN, six, ((0, 1, 2, 3, 4, 5),), (em.Material(law),),
                           (0,), (em.Stage(active=(True,)),))
    return [p for p in em.problems(model) if p.rule == "material"]


def _brittle():
    return MohrCoulomb(E, NU, C, PHI, PSI, SIGMA_T, C_R, PHI_R, T_R)


class TestMohrCoulomb:
    def test_each_rule_is_its_expression(self):
        law = _brittle()
        for f in FACTORS:
            r = rd.reduced(law, f)
            assert isinstance(r, MohrCoulomb) and (r.young, r.poisson) == (E, NU)
            if f == 1.0:
                continue
            _close(r.cohesion, C / f)
            _close(r.phi, _reduced_angle(PHI, f))
            _close(r.psi, _reduced_angle(PSI, f))
            # the cut-off not above the apex, which does not move (D5, 2026-12-05)
            _close(r.tension, SIGMA_T / max(f, 1.0))
            _close(r.residual_cohesion, C_R / f)
            _close(r.residual_phi, _reduced_angle(PHI_R, f))
            _close(r.residual_tension, T_R / max(f, 1.0))

    def test_without_cut_off_or_residual_values_none_appears(self):
        r = rd.reduced(MohrCoulomb(E, NU, C, PHI, PSI), 1.5)
        assert (r.tension, r.residual_cohesion, r.residual_phi, r.residual_tension) == (None,) * 4
        _close(r.cohesion, C / 1.5)

    def test_one_is_the_law_itself(self):
        for law in (_brittle(), MohrCoulomb(E, NU, C, PHI, PHI)):
            assert rd.reduced(law, 1.0) is law
            assert rd.reduced(law, 1) is law

    def test_associated_stays_associated_and_zero_stays_zero_and_the_apex_stays(self):
        for f in FACTORS:
            r = rd.reduced(MohrCoulomb(E, NU, C, PHI, PHI), f)
            assert r.psi == r.phi
            assert rd.reduced(MohrCoulomb(E, NU, C, PHI, 0.0), f).psi == 0.0
            # (c / F) cot(phi_F) = c cot(phi): the cut-off keeps its range
            _close(r.cohesion / math.tan(r.phi), C / math.tan(PHI))
        tresca = rd.reduced(MohrCoulomb(E, NU, C, 0.0, 0.0), 1.25)
        assert (tresca.phi, tresca.psi) == (0.0, 0.0) and tresca.cohesion == C / 1.25

    def test_every_copy_is_a_valid_law(self):
        laws = (_brittle(), MohrCoulomb(E, NU, C, PHI, PHI, SIGMA_T),
                MohrCoulomb(E, NU, C, PHI, PHI_R, SIGMA_T, C_R, PHI_R, T_R),
                MohrCoulomb(E, NU, C, 0.0, 0.0))
        for law in laws:
            assert _problems(law) == [], law
            for f in SWEEP:
                assert _problems(rd.reduced(law, f)) == [], (law, f)


class TestDruckerPrager:
    def test_c_phi_psi_reduced_and_the_match_redone(self):
        for fit in dp.FITS:
            law = dp.DruckerPrager(E, NU, C, PHI, PSI, fit)
            for f in FACTORS:
                r = rd.reduced(law, f)
                assert isinstance(r, dp.DruckerPrager) and r.fit == fit
                if f == 1.0:
                    assert r is law
                    continue
                _close(r.cohesion, C / f)
                _close(r.phi, _reduced_angle(PHI, f))
                _close(r.psi, _reduced_angle(PSI, f))

    def test_the_plane_strain_match_of_the_reduced_angles(self):
        # dSN Eq. (6.124), by hand: eta = 3 tan(phi) / sqrt(9 + 12 tan^2 phi),
        # xi = 3 / sqrt(9 + 12 tan^2 phi); eta_bar the same with psi
        law = dp.DruckerPrager(E, NU, C, PHI, PSI, "plane_strain")
        for f in (0.5, 1.5, 3.0):
            r = rd.reduced(law, f)
            t, tp = math.tan(PHI) / f, math.tan(PSI) / f
            _close(r.eta, 3.0 * t / math.sqrt(9.0 + 12.0 * t * t))
            _close(r.xi, 3.0 / math.sqrt(9.0 + 12.0 * t * t))
            _close(r.eta_bar, 3.0 * tp / math.sqrt(9.0 + 12.0 * tp * tp))
            # not the original match divided: the match is not linear in phi
            assert not math.isclose(r.eta, law.eta / f, rel_tol=1e-3)

    def test_every_copy_is_a_valid_law(self):
        for fit in dp.FITS:
            law = dp.DruckerPrager(E, NU, C, PHI, PHI, fit)
            for f in SWEEP:
                assert _problems(rd.reduced(law, f)) == [], (fit, f)


class TestTheOthers:
    def test_the_elastic_law_is_itself(self):
        law = Elastic(E, NU)
        assert rd.reduced(law, 2.0) is law

    def test_hoek_brown_is_refused_with_its_reason(self):
        law = HoekBrown(E, NU, 30.0, 1.0, 0.004, 0.5, 0.5)
        try:
            rd.reduced(law, 1.5)
        except rd.NotReducible as err:
            assert "Benz" in str(err) and "D9" in str(err)
        else:
            raise AssertionError("Hoek-Brown was reduced")

    def test_a_factor_that_is_not_a_finite_positive_number(self):
        for bad in (0.0, -1.0, math.inf, math.nan, "2"):
            try:
                rd.reduced(MohrCoulomb(E, NU, C, PHI, PSI), bad)
            except ValueError as err:
                assert "finite number > 0" in str(err)
            else:
                raise AssertionError(f"accepted {bad!r}")
