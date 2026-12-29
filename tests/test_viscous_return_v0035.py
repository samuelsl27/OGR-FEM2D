# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.35 (spec 011, E1 and E2; D16; rule 8) — the return with the viscous
term at a Gauss point.

The source of the equation, read on the page: Hageman, Sabet and de Borst
(2021), Eq. (17b), p. 6, 0 = f - (eta sigma_0 / dt) dlambda, the linear
Perzyna form, "the case without viscosity is retrieved by setting eta = 0";
the same as de Souza Neto et al. (2008), Eq. (11.97), p. 466, with
epsilon = 1, and as Duretz, de Borst and Le Pourhiet (2019), Eq. (15), p. 5,
with H = 0. In the engine: Phi_k(sigma) = eta_bar dgamma_k on every active
surface, eta_bar = eta / dt in stress units.

Invariants protected (Mohr-Coulomb, E1):

* **every viscous return satisfies its conditions**, written here apart
  from the law (the planes of p. 297 and of the edges, the Rankine planes of
  Clausen 2007, Eq. 5.25, the flows of Eqs. 8.54-8.59): trial - sigma =
  sum dgamma_k D n_k with every dgamma_k >= 0, every active surface at
  Phi_k = eta_bar dgamma_k, the inactive ones not violated, the stress
  ordered; over random trials that reach the plane, both edges and the
  regions of the cut-off, with psi = 0 and 10 degrees and three values of
  eta_bar. The edges and the Rankine surfaces with one term per mechanism
  have NO source (D16): here they are only held to their own equations;
* **the stress is outside the surface** by eta_bar dgamma (de Souza Neto,
  Remark 11.3, p. 456), and the correction is smaller than the inviscid one;
* **the tangent is the derivative** of the viscous update, in plane strain
  and in axisymmetry, in every region reached;
* **the apex with the viscous term is refused** (no source, D16), with
  psi > 0 or psi = 0; without it, psi = 0 returns too (spec 038, D2);
* **eta_bar = 0 is the law of the source**: the field defaults to 0, and a
  law with viscosity 0 given explicitly is the same law.

Invariants protected (Drucker-Prager, E2): the return to the cone is Eq.
(15) of Duretz et al. (2019) with H = 0 (dgamma = Phi_trial / (G + K eta
eta_bar + eta_v)), the stress outside by eta_v dgamma, with the pressure of
Eq. (8.105); its tangent is the derivative; the viscous apex refused; 0 is
the same law.

Invariants protected (the table and the refusals, E3; D15): the viscous
term crosses in the LAST column of the material table, the same for every
law, and back; the reference prepared from such a table integrates the
viscous law; Rust takes it since part F (v0.0.36; the NumPy variant, which
is not maintained, refuses it always); a negative term, Hoek-Brown with one and a
Mohr-Coulomb with the brittle drop and one are refused by name.

Invariants protected at a Gauss point (E4; rule 8):

* **the relaxation with the strain held** (de Souza Neto, Eq. 11.33 and
  Remark 11.2): on the plane the overstress falls by Phi_{k+1} = Phi_k
  eta_bar / (a + eta_bar), the backward Euler of the exponential of Eq.
  (11.33), to which n steps of a fixed pseudo-time converge with first
  order; where the points keep the region of the inviscid return the
  relaxation ends at it, and where they change region it ends at another
  admissible state (a finding of E4, said in the changelog);
* **eta_bar = 4 h**: the viscous tangent of the plane is the family with a
  hardening modulus of Vermeer and de Borst (1984), and det Q is negative
  just below eta_bar_c = 4 h_c = E (sin phi - sin psi)^2 / (4 (1 - nu^2))
  (their Eq. 8.7) and positive just above, for psi = 0, 10 and 20 degrees;
  0.15625 G with the case's material, what spec 007 measured (0.156 G).

Mutations (E1), 6 of 6 caught: eta_bar added twice on the plane; eta_bar on
only one mechanism of the edges; the tangent of the plane without eta_bar;
the other edge not tried; the active surfaces of the cut-off checked as if
inviscid; the tangent of the corner with its first set of surfaces.
Mutations (E2), 4 of 4 caught: dgamma without the viscous term, or with it
twice; the tangent without it; the viscous apex taken as the inviscid one.
"""
from __future__ import annotations

import math
import random

import numpy as np

from ogr_fem2d.engine import interface
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import drucker_prager as dp
from ogr_fem2d.engine.reference import hoek_brown as hb
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference import solver
from test_numpy_variant_v001 import _geometry

E, NU, C, PHI = 10000.0, 0.2, 3.45, math.radians(30.0)
G = E / (2.0 * (1.0 + NU))
K = E / (3.0 * (1.0 - 2.0 * NU))
ETAS = (0.05 * G, 0.2 * G, 2.0 * G)
PSIS = (0.0, math.radians(10.0))
TENSION = 1.0


def _law(psi, eta, tension=None):
    return mc.MohrCoulomb(E, NU, C, PHI, psi, tension=tension, viscosity=eta)


# ------------------------------------------------- the surfaces, from the source
def _surfaces(psi, tension):
    """name -> (gradient g, value r, flow n) on the sorted principal
    stresses: f = g . s - r (p. 297; Eqs. 8.54-8.59; Clausen, Eq. 5.25)."""
    sf, sp = math.sin(PHI), math.sin(psi)
    r = 2.0 * C * math.cos(PHI)
    out = {"M": ((1 + sf, 0.0, -(1 - sf)), r, (1 + sp, 0.0, -(1 - sp))),
           "MR": ((1 + sf, -(1 - sf), 0.0), r, (1 + sp, -(1 - sp), 0.0)),
           "ML": ((0.0, 1 + sf, -(1 - sf)), r, (0.0, 1 + sp, -(1 - sp)))}
    if tension is not None:
        for k, name in enumerate(("R1", "R2", "R3")):
            e = tuple(1.0 if i == k else 0.0 for i in range(3))
            out[name] = (e, tension, e)
    return out


def _de(n):
    """The isotropic elasticity on principal values: 2G n_dev + K tr n."""
    tr = sum(n)
    return np.array([2 * G * (x - tr / 3) + K * tr for x in n])


SETS = {"plane": [("M",)], "right edge": [("M", "MR")], "left edge": [("M", "ML")]}
SETS.update({name: list(sets) for name, sets in mc.TENSION_RETURNS})


def _conditions(psi, eta, tension, trial, sigma, region) -> str | None:
    """None when some active set of ``region`` satisfies the viscous
    conditions; else what failed."""
    trial, sigma = np.array(trial), np.array(sigma)
    scale = max(C, abs(tension or 0.0), *np.abs(trial), 1.0)
    tol = 1e-9 * scale
    surfaces = _surfaces(psi, tension)
    if not (sigma[0] + tol >= sigma[1] and sigma[1] + tol >= sigma[2]):
        return "not ordered"
    why = []
    for active in SETS[region]:
        cols = np.array([_de(surfaces[k][2]) for k in active]).T
        lam, *_ = np.linalg.lstsq(cols, trial - sigma, rcond=None)
        if np.abs(cols @ lam - (trial - sigma)).max() > tol:
            why.append(f"{active}: not a combination of the flows")
            continue
        if any(lk * np.abs(cols[:, i]).max() < -tol for i, lk in enumerate(lam)):
            why.append(f"{active}: a negative multiplier {lam}")
            continue
        f = {k: float(np.dot(surfaces[k][0], sigma) - surfaces[k][1]) for k in surfaces}
        if any(abs(f[k] - eta * lk) > tol for k, lk in zip(active, lam)):
            why.append(f"{active}: Phi != eta_bar dgamma ({[f[k] for k in active]}, {eta * lam})")
            continue
        if any(f[k] > tol for k in surfaces if k not in active):
            why.append(f"{active}: an inactive surface violated")
            continue
        return None
    return "; ".join(why)


def _cloud(rng, n, tension):
    """Random principal trial stresses, sorted, spread around the surface."""
    for _ in range(n):
        if tension is None:
            s = sorted((rng.uniform(-60.0, 10.0) for _ in range(3)), reverse=True)
        else:
            s = sorted((rng.uniform(-30.0, 8.0) for _ in range(3)), reverse=True)
        yield tuple(s)


class TestTheConditions:
    def test_without_a_cut_off(self):
        rng = random.Random(11)
        seen = set()
        for psi in PSIS:
            for eta in ETAS:
                m = _law(psi, eta)
                for trial in _cloud(rng, 1500, None):
                    try:
                        sigma, region, _dg = mc.return_principal(m, trial)
                    except mc.ReturnMappingError:
                        continue
                    if region == "elastic":
                        continue
                    failed = _conditions(psi, eta, None, trial, sigma, region)
                    assert failed is None, (psi, eta, trial, region, failed)
                    seen.add(region)
        assert seen == {"plane", "right edge", "left edge"}, seen

    def test_with_a_cut_off(self):
        rng = random.Random(12)
        seen = set()
        for psi in PSIS:
            for eta in ETAS:
                m = _law(psi, eta, TENSION)
                for trial in _cloud(rng, 3000, TENSION):
                    try:
                        sigma, region, _dg = mc.return_principal(m, trial)
                    except mc.ReturnMappingError:
                        continue
                    if region == "elastic":
                        continue
                    failed = _conditions(psi, eta, TENSION, trial, sigma, region)
                    assert failed is None, (psi, eta, trial, region, failed)
                    seen.add(region)
        assert {"plane", "right edge", "left edge", "tension plane", "tension edge",
                "tension apex", "tension and plane"} <= seen, seen

    def test_the_other_edge_when_that_of_sumc_fails(self):
        # SUMC (line 97) picks the left edge for this trial; with eta_bar =
        # 2G its multipliers or the right plane fail there, and the return
        # is the right edge, which satisfies the conditions
        trial = (7.6752826567201, -15.306479521406665, -39.88235078121977)
        sp = 0.0
        assert (1 - sp) * trial[0] - 2 * trial[1] + (1 + sp) * trial[2] < 0.0   # SUMC: left
        sigma, region, _dg = mc.return_principal(_law(0.0, 2.0 * G), trial)
        assert region == "right edge"
        assert _conditions(0.0, 2.0 * G, None, trial, sigma, region) is None

    def test_outside_the_surface_and_short_of_the_inviscid_return(self):
        # Remark 11.3: the updated stress lies outside; on the plane
        # Phi = eta_bar dgamma with dgamma = Phi_trial / (a + eta_bar)
        for psi in PSIS:
            trial = (-5.0, -20.0, -45.0)
            inviscid, region0, (dg0, _) = mc.return_principal(_law(psi, 0.0), trial)
            assert region0 == "plane"
            for eta in ETAS:
                sigma, region, (dg, _) = mc.return_principal(_law(psi, eta), trial)
                assert region == "plane"
                f = mc.yield_function(_law(psi, eta), sigma[0], sigma[2])
                assert f > 0.0
                assert abs(f - eta * dg) < 1e-12 * 45.0
                assert 0.0 < dg < dg0


def _numerical(m, start, inc, h=1e-8):
    base = mc.update(m, start, inc)
    columns = []
    for j in range(len(inc)):
        plus, minus = list(inc), list(inc)
        plus[j] += h
        minus[j] -= h
        try:
            up, um = mc.update(m, start, tuple(plus)), mc.update(m, start, tuple(minus))
        except mc.ReturnMappingError:
            return None
        if up.region != base.region or um.region != base.region:
            return None
        columns.append([(up.stress[c] - um.stress[c]) / (2 * h) for c in range(len(start))
                        if len(inc) == 4 or c != 2])
    n = len(columns)
    return [[columns[j][i] for j in range(n)] for i in range(n)]


class TestTheTangent:
    def _cloud(self, axisymmetric, tension):
        rng = random.Random(21 + axisymmetric + 2 * (tension is not None))
        seen = set()
        for _ in range(2500):
            psi, eta = rng.choice(PSIS), rng.choice(ETAS)
            m = _law(psi, eta, tension)
            lo = -30.0 if tension else -45.0
            start = tuple(rng.uniform(lo, 3.0) for _ in range(3)) + (rng.uniform(-8.0, 8.0),)
            inc = tuple(rng.uniform(-3e-3, 3e-3) for _ in range(4 if axisymmetric else 3))
            try:
                u = mc.update(m, start, inc, tangent=True)
            except mc.ReturnMappingError:
                continue
            numerical = _numerical(m, start, inc)
            if numerical is None:
                continue
            gap = max(abs(a - b) for ra, rb in zip(u.tangent, numerical) for a, b in zip(ra, rb))
            assert gap < 1e-7 * E, (u.region, psi, eta, start, inc, gap)
            seen.add(u.region)
        return seen

    def test_plane_strain(self):
        assert self._cloud(False, None) == {"elastic", "plane", "right edge", "left edge"}

    def test_axisymmetry(self):
        assert self._cloud(True, None) == {"elastic", "plane", "right edge", "left edge"}

    def test_with_a_cut_off(self):
        seen = self._cloud(False, TENSION)
        assert {"plane", "tension plane", "tension edge"} <= seen, seen


class TestTheApex:
    def test_refused_with_the_viscous_term(self):
        # far beyond the apex in tension: no edge return is admissible
        for psi in (math.radians(10.0), math.radians(30.0)):
            assert mc.return_principal(_law(psi, 0.0), (30.0, 29.0, 28.0))[1] == "apex"
            try:
                mc.return_principal(_law(psi, 0.2 * G), (30.0, 29.0, 28.0))
            except mc.ReturnMappingError as err:
                assert "no source" in str(err)
            else:
                raise AssertionError("the viscous apex was not refused")

    def test_with_psi_zero_only_the_viscous_one(self):
        # without the viscous term it returns with psi = 0 too (spec 038, D2);
        # with it, no source gives the return, whatever psi
        assert mc.return_principal(_law(0.0, 0.0), (30.0, 29.0, 28.0))[1] == "apex"
        try:
            mc.return_principal(_law(0.0, 0.2 * G), (30.0, 29.0, 28.0))
        except mc.ReturnMappingError:
            return
        raise AssertionError("the viscous apex with psi = 0 was not refused")


class TestNoViscosityIsTheSource:
    def test_the_default_is_zero(self):
        assert mc.MohrCoulomb(E, NU, C, PHI, 0.0).viscosity == 0.0

    def test_zero_given_is_the_same_law(self):
        rng = random.Random(31)
        for psi in PSIS:
            for tension in (None, TENSION):
                a = mc.MohrCoulomb(E, NU, C, PHI, psi, tension=tension)
                b = mc.MohrCoulomb(E, NU, C, PHI, psi, tension=tension, viscosity=0.0)
                for _ in range(300):
                    start = tuple(rng.uniform(-40.0, 5.0) for _ in range(3)) + (rng.uniform(-8, 8),)
                    inc = tuple(rng.uniform(-3e-3, 3e-3) for _ in range(3))
                    try:
                        ua = mc.update(a, start, inc, tangent=True)
                    except mc.ReturnMappingError:
                        continue
                    ub = mc.update(b, start, inc, tangent=True)
                    assert ua == ub


# ------------------------------------------------------------- Drucker-Prager (E2)
def _dp(psi, eta, fit="plane_strain"):
    return dp.DruckerPrager(E, NU, C, PHI, psi, fit, viscosity=eta)


def _dp_numerical(m, start, inc, h=1e-8):
    base = dp.update(m, start, inc)
    columns = []
    for j in range(3):
        plus, minus = list(inc), list(inc)
        plus[j] += h
        minus[j] -= h
        up, um = dp.update(m, start, tuple(plus)), dp.update(m, start, tuple(minus))
        if up[1] != base[1] or um[1] != base[1]:
            return None
        columns.append([(up[0][c] - um[0][c]) / (2 * h) for c in (0, 1, 3)])
    return [[columns[j][i] for j in range(3)] for i in range(3)]


class TestDruckerPrager:
    """E2: the return to the cone of Duretz et al. (2019), Eq. (15), with
    H = 0, in the notation of de Souza Neto (Eqs. 8.112-8.117)."""

    def test_eq_15_and_the_overstress(self):
        rng = random.Random(41)
        seen = 0
        for fit in dp.FITS:
            for psi in PSIS:
                for eta in ETAS:
                    m = _dp(psi, eta, fit)
                    g, k = m.shear_modulus, m.bulk_modulus
                    for _ in range(300):
                        start = tuple(rng.uniform(-40.0, 0.0) for _ in range(3)) + (rng.uniform(-8, 8),)
                        inc = tuple(rng.uniform(-3e-3, 3e-3) for _ in range(3))
                        trial = tuple(s + d for s, d in zip(start, dp.stress_increment(E, NU, inc)))
                        try:
                            stress, region, _tangent = dp.update(m, start, inc)
                        except mc.ReturnMappingError:
                            continue
                        if region != "cone":
                            continue
                        phi_trial = dp.yield_function(m, trial)
                        dgamma = phi_trial / (g + k * m.eta * m.eta_bar + eta)      # Eq. (15)
                        assert dgamma > 0.0
                        # Phi(sigma) = eta_v dgamma: outside the cone by the overstress
                        f = dp.yield_function(m, stress)
                        assert abs(f - eta * dgamma) < 1e-9 * max(40.0, phi_trial), (f, eta * dgamma)
                        # and the stress is trial - dgamma D N (Eq. 8.105)
                        p, dev, root = dp._invariants(trial)
                        expected_p = p - k * m.eta_bar * dgamma
                        assert abs(sum(stress[:3]) / 3.0 - expected_p) < 1e-9 * 40.0
                        seen += 1
        assert seen > 1000

    def test_the_tangent_is_the_derivative(self):
        rng = random.Random(42)
        seen = set()
        for _ in range(2000):
            m = _dp(rng.choice(PSIS), rng.choice(ETAS), rng.choice(dp.FITS))
            start = tuple(rng.uniform(-40.0, 0.0) for _ in range(3)) + (rng.uniform(-8, 8),)
            inc = tuple(rng.uniform(-3e-3, 3e-3) for _ in range(3))
            try:
                stress, region, tangent = dp.update(m, start, inc)
                numerical = _dp_numerical(m, start, inc)
            except mc.ReturnMappingError:
                continue
            if numerical is None:
                continue
            gap = max(abs(a - b) for ra, rb in zip(tangent, numerical) for a, b in zip(ra, rb))
            assert gap < 1e-7 * E, (region, gap)
            seen.add(region)
        assert seen == {"elastic", "cone"}, seen

    def test_the_apex_with_the_viscous_term_is_refused(self):
        start, inc = (20.0, 20.0, 20.0, 0.0), (0.0, 0.0, 0.0)
        assert dp.update(_dp(math.radians(10.0), 0.0), start, inc)[1] == "apex"
        try:
            dp.update(_dp(math.radians(10.0), 0.2 * G), start, inc)
        except mc.ReturnMappingError as err:
            assert "no source" in str(err)
        else:
            raise AssertionError("the viscous apex was not refused")

    def test_zero_given_is_the_same_law(self):
        rng = random.Random(43)
        for psi in PSIS:
            a = dp.DruckerPrager(E, NU, C, PHI, psi)
            b = dp.DruckerPrager(E, NU, C, PHI, psi, viscosity=0.0)
            for _ in range(300):
                start = tuple(rng.uniform(-40.0, 5.0) for _ in range(3)) + (rng.uniform(-8, 8),)
                inc = tuple(rng.uniform(-3e-3, 3e-3) for _ in range(3))
                try:
                    ua = dp.update(a, start, inc)
                except mc.ReturnMappingError:
                    continue
                assert ua == dp.update(b, start, inc)



# ------------------------------------------------------- the table and the refusals (E3)
class TestTheColumn:
    def test_the_last_column_of_every_law(self):
        assert interface.MATERIAL_COLUMNS[interface.VISCOSITY] == "viscosity"
        assert interface.VISCOSITY == interface.MATERIAL_WIDTH - 1 == len(interface.MATERIAL_COLUMNS) - 1
        for law in (_law(0.0, 0.2 * G, TENSION), _dp(0.0, 0.2 * G)):
            row = interface.material_row(law)
            assert len(row) == interface.MATERIAL_WIDTH and row[-1] == 0.2 * G
            assert type(law).from_row(row) == law
        h = hb.HoekBrown(E, NU, 50.0, 2.0, 0.004, 0.5, 0.0)
        assert interface.material_row(h)[-1] == 0.0
        assert interface.material_row(_law(0.0, 0.0))[-1] == 0.0

    def test_the_reference_integrates_the_viscous_row(self):
        rng = random.Random(51)
        law = _law(0.0, 0.2 * G)
        n = 200
        starts = np.array([[rng.uniform(-40, -15) for _ in range(3)] + [rng.uniform(-8, 8)] for _ in range(n)])
        strains = np.array([[rng.uniform(-3e-3, 3e-3) for _ in range(3)] for _ in range(n)])
        g = _geometry(np.tile(interface.material_row(law), (n, 1)))
        got = solver.REFERENCE.prepare(g).integrate(starts, strains)
        plastic = 0
        for i in range(n):
            u = mc.update(law, tuple(starts[i]), tuple(strains[i]))
            assert tuple(got.stresses[i]) == u.stress
            plastic += u.region != "elastic"
        assert plastic > 50

    def test_rust_takes_it_since_part_f(self):
        # until v0.0.35 Rust refused a viscous row; since part F (v0.0.36) it
        # integrates it, held to the reference in test_viscous_rust_v0036
        RUST.prepare(_geometry(np.tile(interface.material_row(_law(0.0, 0.2 * G)), (3, 1))))


class TestTheRefusals:
    def _refused(self, make, words):
        try:
            make()
        except ValueError as err:
            assert words in str(err), str(err)
        else:
            raise AssertionError(f"not refused: {words}")

    def test_a_negative_term(self):
        self._refused(lambda: _law(0.0, -1.0), "negative")
        self._refused(lambda: _dp(0.0, -1.0), "negative")

    def test_the_brittle_drop(self):
        self._refused(lambda: mc.MohrCoulomb(E, NU, C, PHI, 0.0, residual_cohesion=1.0,
                                             residual_phi=math.radians(25.0), viscosity=10.0),
                      "brittle")
        mc.MohrCoulomb(E, NU, C, PHI, 0.0, residual_cohesion=1.0, residual_phi=math.radians(25.0))

    def test_hoek_brown(self):
        row = list(interface.material_row(hb.HoekBrown(E, NU, 50.0, 2.0, 0.004, 0.5, 0.0)))
        hb.HoekBrown.from_row(row)
        row[-1] = 10.0
        self._refused(lambda: hb.HoekBrown.from_row(row), "Hoek-Brown")


# ------------------------------------------------------------- at a Gauss point (E4)
#: a start and an increment whose viscous returns stay on the plane for
#: every eta_bar of these tests (checked by the tests themselves)
_ON_THE_PLANE = ((-10.0, -20.0, -15.0, 0.0), (1e-3, -1e-3, 0.0))


def _overstress(law, s4):
    hi, lo = mc.principal_in_plane(s4[0], s4[1], s4[3])[:2]
    s = sorted((hi, lo, s4[2]), reverse=True)
    return mc.yield_function(law, s[0], s[2])


def _relax(law, start, inc, steps):
    """The update of ``inc`` from ``start``, then ``steps`` relaxations with
    the strain held (no strain increment: the trial is the last stress)."""
    u = mc.update(law, start, inc)
    path = [u]
    for _ in range(steps):
        u = mc.update(law, u.stress, (0.0,) * len(inc))
        path.append(u)
    return path


class TestTheRelaxation:
    """With the strain held, the stress relaxes to the inviscid return: the
    relaxation of de Souza Neto et al. (2008), Eq. (11.33), p. 445 ("relaxing
    asymptotically to sigma_y as t -> infinity"), and Remark 11.2, p. 447 (the
    multidimensional theory reproduces it under any state of stress)."""

    def test_on_the_plane_the_overstress_falls_by_its_equation(self):
        # Phi_{k+1} = Phi_k eta_bar / (a + eta_bar): the backward Euler of
        # dPhi/dt = -(a / eta) Phi, with eta_bar = eta / dt
        for psi in PSIS:
            for eta in ETAS:
                law = _law(psi, eta)
                d1 = mc._stress_change(law, mc._flows(law)["N1"])
                a = (d1[0] - d1[2]) + (d1[0] + d1[2]) * math.sin(PHI)
                path = _relax(law, *_ON_THE_PLANE, 3)
                f = []
                for u in path:
                    assert u.region == "plane", (psi, eta, u.region)
                    f.append(_overstress(law, u.stress))
                for before, after in zip(f, f[1:]):
                    assert abs(after - before * eta / (a + eta)) < 1e-11 * 30.0, (psi, eta)

    def test_the_continuous_relaxation_in_the_limit(self):
        # n steps of dt = T / n: Phi_n / Phi_0 -> exp(-a T / eta) with an
        # error of first order in dt (Eq. 11.33, with a for E and eta for mu sigma_y)
        law0 = _law(0.0, 0.0)
        d1 = mc._stress_change(law0, mc._flows(law0)["N1"])
        a = (d1[0] - d1[2]) + (d1[0] + d1[2]) * math.sin(PHI)
        eta_t = a                                 # eta / T: the exponent is 1
        errors = []
        for n in (10, 20, 40, 80):
            ratio = (1.0 / (1.0 + a / (eta_t * n))) ** n          # eta_bar = eta n / T
            errors.append(abs(ratio - math.exp(-a / eta_t)))
            law = _law(0.0, eta_t * n)
            path = _relax(law, *_ON_THE_PLANE, n)
            assert {u.region for u in path} == {"plane"}, n
            # the first step leaves Phi_0 = eta_bar dgamma; n more give the ratio
            got = _overstress(law, path[-1].stress) / _overstress(law, path[0].stress)
            assert abs(got - ratio) < 1e-9, (n, got, ratio)
        for coarse, fine in zip(errors, errors[1:]):
            assert 0.4 < fine / coarse < 0.6, errors          # first order

    def test_it_ends_at_the_inviscid_return_if_it_keeps_its_region(self):
        # The identity holds when the points of the relaxation stay in the
        # region of the inviscid return (2200 of 2200 measured, to 2e-12).
        # When they change region the end is another admissible state, not
        # the inviscid return of the trial (a finding of E4, v0.0.35): only
        # its admissibility is held here.
        rng = random.Random(61)
        seen, moved = set(), 0
        for tension in (None, TENSION):
            for psi in PSIS:
                for eta in ETAS:
                    law, inviscid = _law(psi, eta, tension), _law(psi, 0.0, tension)
                    for _ in range(150):
                        lo = -30.0 if tension else -45.0
                        start = tuple(rng.uniform(lo, 3.0) for _ in range(3)) + (rng.uniform(-8, 8),)
                        inc = tuple(rng.uniform(-3e-3, 3e-3) for _ in range(3))
                        try:
                            target = mc.update(inviscid, start, inc)
                            path = _relax(law, start, inc, 400)
                        except mc.ReturnMappingError:
                            continue
                        if target.region == "elastic":
                            continue
                        scale = max(1.0, *(abs(x) for x in target.stress))
                        end = path[-1].stress
                        regions = {u.region for u in path} - {"elastic"}
                        if regions == {target.region}:
                            gap = max(abs(x - y) for x, y in zip(end, target.stress))
                            assert gap < 1e-9 * scale, (tension, psi, eta, target.region, gap)
                            seen.add(target.region)
                        else:
                            moved += 1
                        # admissible at the end, with or without the identity
                        assert mc.update(inviscid, end, (0.0, 0.0, 0.0)).region == "elastic"
        # the right edge keeps its region too seldom in this cloud to be required
        assert {"plane", "left edge", "tension plane"} <= seen, seen
        assert moved > 0


def _acoustic_min(d: np.ndarray) -> float:
    """The smallest det Q(n) = N^T D N over the half plane of directions."""
    out = []
    for t in np.linspace(0.0, math.pi, 3601):
        nx, ny = math.cos(t), math.sin(t)
        n = np.array([[nx, 0.0], [0.0, ny], [ny, nx]])
        out.append(float(np.linalg.det(n.T @ d @ n)))
    return min(out)


class TestEllipticity:
    """The viscous tangent of the plane is the family with a hardening
    modulus of Vermeer and de Borst (1984) with 4 h = eta_bar, so it is
    elliptic from eta_bar_c = 4 h_c = E (sin phi - sin psi)^2 / (4 (1 - nu^2))
    (their Eq. 8.7; the 4, of the definitions: tests/test_nonassociated_v0016.py)."""

    def _point(self, psi, eta):
        law = _law(psi, eta)
        s1 = -2.0
        s3 = (s1 * (1.0 + math.sin(PHI)) - 2.0 * C * math.cos(PHI)) / (1.0 - math.sin(PHI))
        u = mc.update(law, (s3, s1, 0.5 * (s1 + s3), 0.0), (-1e-9, 1e-9, 2e-10), tangent=True)
        assert u.region == "plane"
        return np.array(u.tangent)

    def test_eta_bar_is_four_h(self):
        from ogr_fem2d.engine.reference.elastic import plane_strain_matrix
        elastic = np.array(plane_strain_matrix(E, NU))
        for psi in PSIS:
            law0 = _law(psi, 0.0)
            d1 = mc._stress_change(law0, mc._flows(law0)["N1"])
            a = (d1[0] - d1[2]) + (d1[0] + d1[2]) * math.sin(PHI)
            inviscid = self._point(psi, 0.0)
            for eta in ETAS:
                family = elastic - (elastic - inviscid) * a / (a + eta)
                assert np.abs(self._point(psi, eta) - family).max() < 1e-6 * E

    def test_elliptic_from_the_threshold(self):
        scale = G * (E * NU / ((1 + NU) * (1 - 2 * NU)) + 2 * G)
        for psi in (0.0, math.radians(10.0), math.radians(20.0)):
            eta_c = E * (math.sin(PHI) - math.sin(psi)) ** 2 / (4.0 * (1.0 - NU ** 2))
            assert _acoustic_min(self._point(psi, 0.0)) / scale < -1e-4
            assert _acoustic_min(self._point(psi, 0.98 * eta_c)) / scale < 0.0, psi
            assert _acoustic_min(self._point(psi, 1.02 * eta_c)) / scale > 0.0, psi
        # the case's material, psi = 0: 4 h_c = 0.15625 G, what the prototype
        # of spec 007 measured (0.156 G)
        assert abs(E * math.sin(PHI) ** 2 / (4.0 * (1.0 - NU ** 2)) / G - 0.15625) < 1e-12
