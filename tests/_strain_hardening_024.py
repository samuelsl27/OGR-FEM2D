# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The triaxial and biaxial tests of the hardening-softening Mohr-Coulomb of
Vermeer and de Borst (1984) in closed form, parametrised by the hardening
parameter (spec 024, D15), for the tests and for case 066 (not a test file:
the runner only collects test_*.py). Compression positive here, the
stresses in the units of E.

Source, read on the page: Vermeer, P. A. and de Borst, R. (1984).
"Non-associated plasticity for soils, concrete and rock". HERON 29(3),
§6-7, pp. 32-43:

* the yield function f = tau* - sigma* sin(phi*) - c* (Eq. 7.1), tau* half
  the difference and sigma* half the sum of the major and minor principal
  stresses (in compression here);
* the effective plastic strain, the hardening parameter (Eqs. 6.3-6.4):
  d kappa = sqrt(2/3 (d eps1^2 + d eps2^2 + d eps3^2)), principal plastic
  strains;
* the friction hardening (Eq. 6.8): sin phi* = 2 sqrt(kappa eps_f) / (kappa +
  eps_f) sin phi below eps_f, sin phi above; the cohesion softening (Eq.
  7.2): c* = c exp(-(kappa / eps_c)^2);
* the potential g = tau* - sigma* sin(psi*) (Eq. 7.3) and its flow (Eq. 7.4):
  on a flat side d eps1 = -lambda (1 - sin psi*) / 2, d eps2 = 0, d eps3 =
  lambda (1 + sin psi*) / 2 (tension positive there); in the triaxial test,
  sigma2 = sigma3, the two sides with equal multipliers (Koiter; Eq. 7.7 and
  §4.4);
* Rowe's mobilised dilatancy (Eqs. 7.9-7.10): sin psi* = (sin phi* - sin
  phi_cv) / (1 - sin phi* sin phi_cv), sin phi_cv = (sin phi - sin psi) /
  (1 - sin phi sin psi) from the limit values; "psi* = 0 can be useful for
  phi* < phi_cv" (p. 43), the option ``no_contraction``.

With sigma3 fixed (a drained test) the yield condition gives the deviator
from kappa alone, q = 2 (p3 sin phi* + c*) / (1 - sin phi*); the plastic
strains are the integrals in kappa of the flow per unit of kappa; the
elastic ones follow from the stresses. Every state of a monotonic test is
then a function of kappa (the source: Eq. 7.6a "can be integrated when the
stress path is given"), and the response at a given axial strain is the
root in kappa. The undrained (constant volume) test has the mean stress from
the plastic volume change, p = p0 + K int(-d eps_v^p).

The tables (spec 024, D3): phi (degrees) and c (Mohr-Coulomb's, c* = c cos
phi*) linear in kappa between rows, the last row beyond.

``be_*``: the backward Euler step of the law in the same reduced form (the
flow and the hardening at the END of the step, D7): what the point of the
bench must give to rounding, and the a priori error of the case.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from scipy.integrate import quad
from scipy.optimize import brentq


@dataclass(frozen=True)
class Soil:
    young: float
    poisson: float
    #: the source's law: the limit friction phi and dilatancy psi (degrees),
    #: the intact cohesion c (Eq. 7.1, c* at kappa = 0), eps_f and eps_c (None:
    #: no softening)
    phi: float = 0.0
    psi: float = 0.0
    cohesion: float = 0.0
    eps_f: float = 0.0
    eps_c: float | None = None
    #: or a table of (kappa, phi in degrees, c), and the limit dilatancy psi
    table: tuple[tuple[float, float, float], ...] | None = None
    no_contraction: bool = False

    @property
    def bulk(self) -> float:
        return self.young / (3.0 * (1.0 - 2.0 * self.poisson))

    @property
    def shear(self) -> float:
        return self.young / (2.0 * (1.0 + self.poisson))

    # ------------------------------------------------ the hardening laws
    def _row(self, k: float) -> tuple[float, float]:
        t = self.table
        if k >= t[-1][0]:
            return t[-1][1], t[-1][2]
        for (k0, f0, c0), (k1, f1, c1) in zip(t, t[1:]):
            if k <= k1:
                w = (k - k0) / (k1 - k0)
                return f0 + w * (f1 - f0), c0 + w * (c1 - c0)
        raise AssertionError

    def sin_phi(self, k: float) -> float:
        if self.table is not None:
            return math.sin(math.radians(self._row(k)[0]))
        s = math.sin(math.radians(self.phi))
        if k >= self.eps_f:
            return s
        return 2.0 * math.sqrt(k * self.eps_f) / (k + self.eps_f) * s

    def c_star(self, k: float) -> float:
        if self.table is not None:
            f, c = self._row(k)
            return c * math.cos(math.radians(f))
        if self.eps_c is None:
            return self.cohesion
        return self.cohesion * math.exp(-(k / self.eps_c) ** 2)

    def limit_phi(self) -> float:
        return self.table[-1][1] if self.table is not None else self.phi

    def sin_cv(self) -> float:
        sf, sp = math.sin(math.radians(self.limit_phi())), math.sin(math.radians(self.psi))
        return (sf - sp) / (1.0 - sf * sp)

    def sin_psi(self, k: float) -> float:
        s, cv = self.sin_phi(k), self.sin_cv()
        out = (s - cv) / (1.0 - s * cv)
        return max(out, 0.0) if self.no_contraction else out

    def kinks(self) -> list[float]:
        return [r[0] for r in self.table] if self.table is not None else [self.eps_f]

    # ------------------------------------------------ the flow per unit kappa
    def axial_triaxial(self, k: float) -> float:
        """d eps_a^p / d kappa on the triaxial edge (shortening positive)."""
        s = self.sin_psi(k)
        return (1.0 - s) / math.sqrt(2.0 / 3.0 * ((1.0 - s) ** 2 + 0.5 * (1.0 + s) ** 2))

    def volume_triaxial(self, k: float) -> float:
        """d eps_v^p / d kappa on the triaxial edge (compaction positive)."""
        s = self.sin_psi(k)
        return -2.0 * s / math.sqrt(2.0 / 3.0 * ((1.0 - s) ** 2 + 0.5 * (1.0 + s) ** 2))

    def axial_plane(self, k: float) -> float:
        """d eps_a^p / d kappa on a flat side (Eq. 7.4), shortening positive."""
        s = self.sin_psi(k)
        return (1.0 - s) / math.sqrt(4.0 / 3.0 * (1.0 + s * s))

    def volume_plane(self, k: float) -> float:
        s = self.sin_psi(k)
        return -2.0 * s / math.sqrt(4.0 / 3.0 * (1.0 + s * s))

    def integral(self, rate, k: float) -> float:
        """int_0^kappa rate, piece by piece between the kinks."""
        edges = [0.0] + sorted(x for x in self.kinks() if 0.0 < x < k) + [k]
        return sum(quad(rate, a, b, epsabs=1e-15, epsrel=1e-12, limit=200)[0]
                   for a, b in zip(edges, edges[1:]) if b > a)


# ------------------------------------------------ the deviator from kappa
def q_drained(soil: Soil, p3: float, k: float) -> float:
    """sigma3 = p3 fixed: tau* = q / 2, sigma* = p3 + q / 2 in Eq. (7.1)."""
    s = soil.sin_phi(k)
    return 2.0 * (p3 * s + soil.c_star(k)) / (1.0 - s)


def q_mean(soil: Soil, p: float, k: float) -> float:
    """At mean stress p in a triaxial compression: sigma_a = p + 2q/3,
    sigma_r = p - q/3, tau* = q / 2, sigma* = p + q / 6."""
    s = soil.sin_phi(k)
    return (p * s + soil.c_star(k)) / (0.5 - s / 6.0)


# ------------------------------------------------ the tests in closed form
def _root(f, target: float, hi: float = 1e-6) -> float:
    lo = 0.0
    while f(hi) < target:
        lo, hi = hi, 2.0 * hi
        if hi > 10.0:
            raise ValueError("no kappa reaches the target")
    return brentq(lambda k: f(k) - target, lo, hi, xtol=1e-16, rtol=1e-14, maxiter=500)


def drained(soil: Soil, p0: float, eps: list[float], plane: bool = False):
    """The drained test from the isotropic p0 with sigma3 = p0, at the
    axial strains ``eps``: rows (q, eps_a, eps_v, kappa). Triaxial (the
    edge), or with ``plane`` the biaxial in plane strain (the flat side,
    sigma_z intermediate, eps_z = 0)."""
    e, nu = soil.young, soil.poisson
    stiff = e / (1.0 - nu * nu) if plane else e        # d q / d eps_a^e
    vol = ((1.0 - 2.0 * nu) * (1.0 + nu) / e) if plane else (1.0 - 2.0 * nu) / e
    ra, rv = ((soil.axial_plane, soil.volume_plane) if plane
              else (soil.axial_triaxial, soil.volume_triaxial))
    q0 = q_drained(soil, p0, 0.0)

    def axial(k):
        return q_drained(soil, p0, k) / stiff + soil.integral(ra, k)
    rows = []
    for x in eps:
        if x * stiff <= q0:
            q = x * stiff
            rows.append((q, x, vol * q, 0.0))
            continue
        k = _root(axial, x)
        q = q_drained(soil, p0, k)
        rows.append((q, x, vol * q + soil.integral(rv, k), k))
    return rows


def undrained(soil: Soil, p0: float, eps: list[float]):
    """The triaxial at constant volume from the isotropic p0 (eps_r =
    -eps_a / 2): rows (q, eps_a, p, kappa)."""
    kb, g = soil.bulk, soil.shear
    q0 = q_mean(soil, p0, 0.0)

    def state(k):
        p = p0 - kb * soil.integral(soil.volume_triaxial, k)
        q = q_mean(soil, p, k)
        return p, q, (p - p0) / (3.0 * kb) + q / (3.0 * g) + soil.integral(soil.axial_triaxial, k)
    rows = []
    for x in eps:
        if 3.0 * g * x <= q0:
            rows.append((3.0 * g * x, x, p0, 0.0))
            continue
        k = _root(lambda kk: state(kk)[2], x)
        p, q, _ = state(k)
        rows.append((q, x, p, k))
    return rows


# ------------------------------------------------ the backward Euler of the law
def _be_root(r, k0: float) -> float:
    """The smallest kappa > k0 with r(kappa) = 0 (r(k0) > 0)."""
    step = max(k0, 1e-9)
    hi = k0 + step
    lo = k0
    while r(hi) > 0.0:
        lo, hi = hi, hi + 2.0 * (hi - k0)
        if hi > 10.0:
            raise ValueError("no root")
    return brentq(r, lo, hi, xtol=1e-17, rtol=1e-15, maxiter=500)


def be_drained(soil: Soil, p0: float, eps: list[float], n: int, plane: bool = False):
    """The drained test in steps of the law's scheme: n equal steps between
    the targets ``eps``; rows (q, eps_a, eps_v, kappa) at the targets."""
    e, nu = soil.young, soil.poisson
    stiff = e / (1.0 - nu * nu) if plane else e
    vol = ((1.0 - 2.0 * nu) * (1.0 + nu) / e) if plane else (1.0 - 2.0 * nu) / e
    ra, rv = ((soil.axial_plane, soil.volume_plane) if plane
              else (soil.axial_triaxial, soil.volume_triaxial))
    k, q, ea, evp = 0.0, 0.0, 0.0, 0.0
    rows = []
    for x in eps:
        d = (x - ea) / n
        for _ in range(n):
            trial = q + stiff * d
            if trial <= q_drained(soil, p0, k):
                q = trial
            else:
                kn, qn = k, q
                k = _be_root(lambda kk: qn + stiff * (d - (kk - kn) * ra(kk))
                             - q_drained(soil, p0, kk), kn)
                evp += (k - kn) * rv(k)
                q = q_drained(soil, p0, k)
            ea += d
        rows.append((q, ea, vol * q + evp, k))
    return rows


def be_undrained(soil: Soil, p0: float, eps: list[float], n: int):
    """The constant volume test in steps of the law's scheme: rows (q,
    eps_a, p, kappa)."""
    kb, g = soil.bulk, soil.shear
    k, q, p, ea, evp = 0.0, 0.0, p0, 0.0, 0.0
    rows = []
    for x in eps:
        d = (x - ea) / n
        for _ in range(n):
            trial = q + 3.0 * g * d
            if trial <= q_mean(soil, p, k):
                q = trial
            else:
                kn, qn, pn, evn = k, q, p, evp

                def r(kk):
                    pp = p0 - kb * (evn + (kk - kn) * soil.volume_triaxial(kk))
                    qq = q_mean(soil, pp, kk)
                    return d - (pp - pn) / (3.0 * kb) - (qq - qn) / (3.0 * g) \
                        - (kk - kn) * soil.axial_triaxial(kk)
                k = _be_root(r, kn)
                evp = evn + (k - kn) * soil.volume_triaxial(k)
                p = p0 - kb * evp
                q = q_mean(soil, p, k)
            ea += d
        rows.append((q, ea, p, k))
    return rows
