# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The references of case 068 (spec 026, D17): what the equations of the
Hardening Soil law give in closed form on the paths of the case, written
from the sources and not from the program (rule 1). Compression positive,
kPa, as the sources.

Sources: Schanz, T. (1998), Mitteilung 45 IGS Stuttgart, §4.2 and §4.5;
Benz, T. (2007), Mitteilung 55 IGS Stuttgart, §7.2 and Box 7.1:

* the stiffness, E = E^ref ((sigma_3 + c cot phi) / (p_ref + c cot phi))^m
  (Benz 7.19), with sigma_3 + c cot phi not below s_min (spec 026, D9);
* q_f = 2 sin(phi) / (1 - sin(phi)) (sigma_3 + c cot phi), q_a = q_f / R_f
  (Schanz 4.37; Benz 7.11);
* the cone through a stress, gamma_p = 2 q_a / E_i q / (q_a - q) - 2 q /
  E_ur (Benz 7.15), and with no dilatancy and sigma_3 fixed, the hyperbola
  eps_1 = q_a / E_i q / (q_a - q) (Benz 7.14: the elastic q / E_ur and the
  plastic gamma_p / 2);
* Rowe, sin psi_m = max(0, (sin phi_m - sin phi_cs) / (1 - sin phi_m sin
  phi_cs)), sin phi_m = q / (q + 2 sigma_3 + 2 c cot phi) (Benz 7.17-7.18,
  Box 7.1); the plastic strains of the triaxial corner per unit gamma_p,
  eps_1^p = (1 - sin psi_m) / 2 and eps_v^p = -sin psi_m (Schanz 4.29,
  4.39-4.40: two planes, d gamma_p = d lambda_12 + d lambda_13);
* the isotropic compression on the cap: q~ = 0, p_p = p, d p_p = H f d
  eps_v^p (Benz 7.23) and the elastic d eps_v = dp / K_s f, K_s = E_ur^ref
  / (3 (1 - 2 nu)), H = K_s / (K_s/K_c - 1) (Benz 7.24-7.25).

**The scheme of the source on these paths** (spec 026, D5, D17): with
sigma_3 fixed every step is exact (E_ur, E_i and q_a do not change) except
the dilatancy, taken at the END of the step (Benz §7.4, omega = 1); with p
the elasticity of the START of the step (Schanz §4.2.7) and the hardening
at its end. The discrete sums below are that scheme with the stress steps
of the test, in closed form; the integrals, its limit.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Soil:
    """The parameters of the law, compression positive, kPa, degrees."""
    e_ur_ref: float
    nu: float
    m: float
    p_ref: float
    c: float
    phi: float
    psi: float
    rf: float
    e_i_ref: float
    alpha: float = 1.0
    ks_kc: float = 2.0
    s_min: float = 1.0

    @property
    def cc(self) -> float:
        return self.c / math.tan(math.radians(self.phi))

    def factor(self, s3: float) -> float:
        return (max(s3 + self.cc, self.s_min) / (self.p_ref + self.cc)) ** self.m

    def e_ur(self, s3: float) -> float:
        return self.e_ur_ref * self.factor(s3)

    def e_i(self, s3: float) -> float:
        return self.e_i_ref * self.factor(s3)

    def q_f(self, s3: float) -> float:
        sf = math.sin(math.radians(self.phi))
        return 2.0 * sf / (1.0 - sf) * (s3 + self.cc)

    def q_a(self, s3: float) -> float:
        return self.q_f(s3) / self.rf

    def gamma(self, s3: float, q: float) -> float:
        """The cone through (sigma_3, q), Benz (7.15)."""
        qa = self.q_a(s3)
        return 2.0 * qa / self.e_i(s3) * q / (qa - q) - 2.0 * q / self.e_ur(s3)

    def sin_psi_m(self, s3: float, q: float) -> float:
        sf, sp = math.sin(math.radians(self.phi)), math.sin(math.radians(self.psi))
        cs = (sf - sp) / (1.0 - sf * sp)
        sfm = q / (q + 2.0 * s3 + 2.0 * self.cc)
        return max(0.0, (sfm - cs) / (1.0 - sfm * cs))

    @property
    def k_s(self) -> float:
        return self.e_ur_ref / (3.0 * (1.0 - 2.0 * self.nu))

    @property
    def h(self) -> float:
        return self.k_s / (self.ks_kc - 1.0)


# ------------------------------------------------ the triaxial, psi = 0
def hyperbola(soil: Soil, s3: float, q: float) -> float:
    """eps_1 of the drained triaxial at sigma_3 fixed, no dilatancy, the cap
    away (Benz 7.14)."""
    qa = soil.q_a(s3)
    return qa / soil.e_i(s3) * q / (qa - q)


def biaxial(soil: Soil, s3: float, q: float) -> float:
    """eps_1 of the plane strain biaxial at sigma_3 fixed, no dilatancy:
    the plastic gamma_p / 2 and the elastic (1 - nu^2) q / E_ur (sigma_z =
    sigma_3 + nu q, the intermediate stress)."""
    return 0.5 * soil.gamma(s3, q) + (1.0 - soil.nu ** 2) * q / soil.e_ur(s3)


# ------------------------------------------------ the triaxial with Rowe
def rowe_steps(soil: Soil, s3: float, qs) -> list[tuple[float, float]]:
    """(eps_1, eps_v) after each q of ``qs`` (from q = 0), the scheme of the
    source: sigma_3 fixed, gamma_p on the cone, the dilatancy at the end of
    each step."""
    eur = soil.e_ur(s3)
    out, e1p, evp, g0 = [], 0.0, 0.0, 0.0
    for q in qs:
        g = soil.gamma(s3, q)
        sp = soil.sin_psi_m(s3, q)
        e1p += 0.5 * (1.0 - sp) * (g - g0)
        evp += -sp * (g - g0)
        g0 = g
        out.append((q / eur + e1p, (1.0 - 2.0 * soil.nu) * q / eur + evp))
    return out


def rowe_integral(soil: Soil, s3: float, q: float) -> tuple[float, float]:
    """The limit of ``rowe_steps``: the integrals of the rates (Simpson on
    a fine grid in q)."""
    n = 20000
    h = q / n

    def rates(x):
        dg = (soil.gamma(s3, x + 1e-6 * q) - soil.gamma(s3, x - 1e-6 * q)) / (2e-6 * q) \
            if x > 1e-6 * q else (soil.gamma(s3, 2e-6 * q)) / (2e-6 * q)
        sp = soil.sin_psi_m(s3, x)
        return 0.5 * (1.0 - sp) * dg, -sp * dg
    a = [rates(i * h) for i in range(n + 1)]
    w = [1 if i in (0, n) else (4 if i % 2 else 2) for i in range(n + 1)]
    e1p = h / 3.0 * sum(wi * r[0] for wi, r in zip(w, a))
    evp = h / 3.0 * sum(wi * r[1] for wi, r in zip(w, a))
    eur = soil.e_ur(s3)
    return q / eur + e1p, (1.0 - 2.0 * soil.nu) * q / eur + evp


# ------------------------------------------------ the isotropic compression
def isotropic_steps(soil: Soil, ps) -> list[float]:
    """eps_v after each p of ``ps`` (the first is the start, normally
    consolidated): the elasticity of the start of each step, the hardening
    of the cap at its end."""
    out, ev = [], 0.0
    for p0, p1 in zip(ps, ps[1:]):
        dp = p1 - p0
        ev += dp / (soil.k_s * soil.factor(p0)) + dp / (soil.h * soil.factor(p1))
        out.append(ev)
    return out


def isotropic_integral(soil: Soil, p0: float, p1: float) -> float:
    """The limit: the integral of dp / (K_c f(p)), 1/K_c = 1/K_s + 1/H."""
    kc = 1.0 / (1.0 / soil.k_s + 1.0 / soil.h)
    if soil.m == 0.0 or soil.cc or soil.s_min > p0:
        n = 20000
        h = (p1 - p0) / n
        w = [1 if i in (0, n) else (4 if i % 2 else 2) for i in range(n + 1)]
        return h / 3.0 * sum(wi / (kc * soil.factor(p0 + i * h)) for i, wi in enumerate(w))
    m = soil.m
    return soil.p_ref ** m / kc * (p1 ** (1.0 - m) - p0 ** (1.0 - m)) / (1.0 - m)
