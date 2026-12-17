# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The closed forms of spec 033 (the phase change and the laws of the thermal
properties), with their sources, written apart from the program; the
derivations are in ``spec/completed/033-termico-cambio-de-fase/plan.md`` and
they are checked there in ``comprobaciones/cambio_de_fase.py`` (finite
differences, and psi and gamma of Lunardini against Table F1 of Tubini et
al. 2021 to all their digits).

* ``neumann``: one front, a sharp change at T_m, freezing or thawing: Tubini,
  Gruber and Rigon (2021), ap. E, Eqs. (E5)-(E8), with their two errata
  corrected (erfc in B; lambda_w in E7).
* ``lunardini``: three zones, the unfrozen water linear between the liquidus
  and the solidus: Tubini et al. (2021), ap. F, after McKenzie, Voss and
  Siegel (2007), solved from its conditions and written with erfc.
* ``johansen`` and ``cote_konrad``: the conductivity laws, typed again from
  Dai et al. (2019), Eqs. (1)-(7), (12)-(13), Côté and Konrad (2004), Eqs.
  (2)-(4), (8)-(9) and Boulanger-Martel et al. (2018), Eq. (4).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

import numpy as np
from scipy.optimize import brentq
from scipy.special import erf, erfc, erfcx


def neumann(k1, c1, k2, c2, lv, ts, tm, t0):
    """(lam, T(z, t), X(t)): medium 1 next to the surface held at ts from t =
    0, medium 2 beyond it, initially at t0; lv the latent heat per volume."""
    a1, a2 = k1 / c1, k2 / c2
    s = 1.0 if tm > ts else -1.0

    def stefan(lam):
        g1 = k1 * (tm - ts) * math.exp(-lam * lam) / (math.erf(lam) * math.sqrt(math.pi * a1))
        r = lam * math.sqrt(a1 / a2)
        g2 = -k2 * (tm - t0) * math.exp(-r * r) / (math.erfc(r) * math.sqrt(math.pi * a2))
        return s * (g1 - g2) - lv * lam * math.sqrt(a1)

    lam = brentq(stefan, 1e-9, 4.0, xtol=1e-15)

    def temperature(z, t):
        z = np.asarray(z, dtype=float)
        x = 2.0 * lam * math.sqrt(a1 * t)
        one = ts + (tm - ts) * erf(z / (2.0 * np.sqrt(a1 * t))) / math.erf(lam)
        two = t0 + (tm - t0) * erfc(z / (2.0 * np.sqrt(a2 * t))) / math.erfc(
            lam * math.sqrt(a1 / a2))
        return np.where(z <= x, one, two)

    return lam, temperature, (lambda t: 2.0 * lam * math.sqrt(a1 * t))


def lunardini(l1, c1, l2, c2, l3, c3, gd, lf, dxi, ts, tm, tf, t0):
    """(psi, gamma, T(x, t), X1(t), X(t)) of the three zones."""
    a1, a3 = l1 / c1, l3 / c3
    a4 = l2 / (c2 + gd * lf * dxi / (tf - tm))

    def q1(psi):
        return l1 * (tm - ts) * math.exp(-psi ** 2) / (math.erf(psi) * math.sqrt(a1))

    def q2(psi, gam, at_x1):
        r1 = psi * math.sqrt(a1 / a4)
        with np.errstate(over="ignore"):
            if at_x1:
                den = erfcx(r1) - erfcx(gam) * np.exp(r1 * r1 - gam * gam)
            else:
                den = erfcx(r1) * np.exp(gam * gam - r1 * r1) - erfcx(gam)
        return -l2 * (tm - tf) / (den * math.sqrt(a4))

    def q3(gam):
        return -l3 * (tf - t0) / (erfcx(gam * math.sqrt(a4 / a3)) * math.sqrt(a3))

    def gamma_of(psi):
        r1 = psi * math.sqrt(a1 / a4)
        return brentq(lambda g: q2(psi, g, False) - q3(g), r1 * (1 + 1e-12) + 1e-12, r1 + 20.0,
                      xtol=1e-15)

    psi = brentq(lambda p: q1(p) - q2(p, gamma_of(p), True), 1e-6, 3.0, xtol=1e-15)
    gam = gamma_of(psi)

    def temperature(x, t):
        x = np.asarray(x, dtype=float)
        x1, xx = 2 * psi * math.sqrt(a1 * t), 2 * gam * math.sqrt(a4 * t)
        r1, r3 = psi * math.sqrt(a1 / a4), gam * math.sqrt(a4 / a3)
        one = ts + (tm - ts) * erf(x / (2 * np.sqrt(a1 * t))) / math.erf(psi)
        two = tf + (tm - tf) * (erfc(x / (2 * np.sqrt(a4 * t))) - math.erfc(gam)) / (
            math.erfc(r1) - math.erfc(gam))
        three = t0 + (tf - t0) * erfc(x / (2 * np.sqrt(a3 * t))) / math.erfc(r3)
        return np.where(x <= x1, one, np.where(x <= xx, two, three))

    return (psi, gam, temperature, (lambda t: 2 * psi * math.sqrt(a1 * t)),
            (lambda t: 2 * gam * math.sqrt(a4 * t)))


def _saturated(ks, n, theta_u, frozen, kw, ki):
    if frozen:
        return ks ** (1 - n) * ki ** (n - theta_u) * kw ** theta_u      # BM18 (4)
    return ks ** (1 - n) * kw ** n                                      # Dai (7), CK04 (4)


def johansen(ks, n, theta, rho_d, theta_u, frozen, coarse=True, natural=True, kw=0.6,
             ki=2.24):
    """Dai et al. (2019), Eqs. (1)-(6): k = k_dry + K_e (k_sat - k_dry)."""
    s = theta / n
    if frozen:
        ke = s
    elif coarse:
        ke = 0.7 * math.log10(s) + 1.0 if s > 0.05 else 0.0
    else:
        ke = math.log10(s) + 1.0 if s > 0.1 else 0.0
    rho = rho_d / 1000.0                                                # g/cm3 in Dai (4)
    k_dry = (0.135 * rho + 0.0647) / (2.7 - 0.947 * rho) if natural else 0.039 * n ** -2.2
    return k_dry + ke * (_saturated(ks, n, theta_u, frozen, kw, ki) - k_dry)


def cote_konrad(ks, n, theta, theta_u, frozen, kappa_u, kappa_f, chi, eta, kw=0.6, ki=2.24):
    """Dai et al. (2019), Eqs. (12)-(13), with k_sat of Eq. (7) and BM18 (4)."""
    s = theta / n
    kappa = kappa_f if frozen else kappa_u
    ke = kappa * s / (1 + (kappa - 1) * s)
    k_dry = chi * 10 ** (-eta * n)
    return k_dry + ke * (_saturated(ks, n, theta_u, frozen, kw, ki) - k_dry)


# ------------------------------------------------ spec 033, ampliación (D25-D27)
def cote_konrad_2005(ks, n, theta, theta_u, frozen, kappa_u, kappa_f, chi, eta, kw=0.6,
                     ki=2.24):
    """Côté and Konrad (2005), typed from the page: k_dry, Eq. (28), with the n of
    Eq. (15); unfrozen, k_sat of Eq. (14) and K_e of Eq. (13) with S_r = theta / n;
    frozen with ice, the porosity n_f of Eq. (19), the saturation S_rf of Eq.
    (22), k_sat(f) of Eq. (18) and K_e with S_rf and kappa_f."""
    k_dry = chi * 10 ** (-eta * n)
    if frozen and theta > theta_u:
        sru_nu = theta                                            # S_ru n_u
        n_f = (n + 0.09 * (sru_nu - theta_u)) / (1 + 0.09 * (sru_nu - theta_u))
        s = (1.09 * sru_nu - 0.09 * theta_u) / (n + 0.09 * (sru_nu - theta_u))
        k_sat = ks ** (1 - n_f) * ki ** (n_f - theta_u) * kw ** theta_u
        kappa = kappa_f
    else:
        s, k_sat, kappa = theta / n, ks ** (1 - n) * kw ** n, kappa_u
    ke = kappa * s / (1 + (kappa - 1) * s)
    return k_dry + ke * (k_sat - k_dry)


def quartz_particles(q):
    """Johansen's k_s of the quartz, Côté and Konrad (2005), Eq. (27)."""
    return 7.7 ** q * 2.0 ** (1 - q) if q > 0.2 else 7.7 ** q * 3.0 ** (1 - q)


def anderson_tice(temperature, surface, dry_density):
    """theta_u of Côté and Konrad (2005), Eqs. (23)-(24), rho_w = 1000: w_u (%) =
    exp(0.2618 + 0.5519 ln S_s - 1.449 ln(-T) S_s^-0.264)."""
    w = math.exp(0.2618 + 0.5519 * math.log(surface)
                 - 1.449 * math.log(-temperature) * surface ** -0.264)
    return w * dry_density / (100.0 * 1000.0)
