# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The strength of a jointed rock in a biaxial test of plane strain, in closed
form (spec 025, D18; case 067), written from the sources and not from the
program: not a test file (the runner only collects test_*.py).

COMPRESSION POSITIVE here, as the sources: sigma_3 the lateral (confining)
stress, sigma_1 the axial one, sigma_z (out of the plane) the intermediate
one, the planes of a family along z (their normal in the plane of the test)
and beta the angle between the NORMAL of the planes and the axial direction
(sigma_1). With the program's inclination alpha of the trace of the planes
from +x, anticlockwise (spec 025, D6), and the axial direction along y, the
normal (-sin alpha, cos alpha) is at |alpha| from y: beta = |alpha| (alpha
taken into (-90, 90]).

Sources:

* the single plane of weakness, Jaeger, Cook and Zimmerman (2007), §3.5,
  Eqs. (3.20)-(3.28), and §4.9, Eq. (4.42) (Jaeger 1960):
      sigma_1 = sigma_3 + 2 (S_w + mu_w sigma_3) / ((1 - mu_w cot beta) sin 2 beta),
  where 1 - mu_w cot beta > 0 (beta > phi_w) and beta < 90 degrees; there is
  no slip otherwise. Checked with Hoek and Brown (1980), Eq. (57), in
  spec/completed/015-juntas/comprobaciones/plano_debilidad.py;
* the normal and shear tractions on the plane, JCZ Eqs. (3.21)-(3.23):
      sigma_n = (sigma_1 + sigma_3)/2 + (sigma_1 - sigma_3)/2 cos 2 beta,
      |tau| = (sigma_1 - sigma_3)/2 sin 2 beta;
* the intact rock, Coulomb, JCZ Eqs. (4.45)-(4.46): sigma_1 = 2 S_o tan
  beta_o + sigma_3 tan^2 beta_o, beta_o = 45 + phi_o / 2, that is 2 c cos
  phi / (1 - sin phi) + sigma_3 (1 + sin phi) / (1 - sin phi); "the value of
  sigma_1 required to cause failure somewhere within the rock will then be
  equal to the smaller of two values given by (4.42) and (4.45)";
* the generalized Hoek-Brown rock, Hoek, Carranza-Torres and Corkum (2002),
  Eq. (1): sigma_1 = sigma_3 + sigma_ci (m_b sigma_3 / sigma_ci + s)^a;
* the plane of Barton-Bandis, Barton and Choubey (1977), Eq. (2), p. 4:
  tau = sigma_n tan(JRC log10(JCS / sigma_n) + phi_r), capped at phi_max
  (70 degrees, p. 4), phi_r above sigma_n = JCS (spec 015, D6); the axial
  stress at which |tau| reaches it, the first root of the slip condition
  along the loading (sigma_1 from sigma_3 up), by bisection;
* two families or more: the least of all (the theory applied to each
  family, the check of T07a §9.6 of the interface analysis).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

#: no slip, no failure: the strength of a mechanism that never acts
NEVER = math.inf


@dataclass(frozen=True)
class Coulomb:
    """A plane of Coulomb: cohesion (S_w), friction in degrees."""
    c: float
    phi: float


@dataclass(frozen=True)
class Barton:
    """A plane of Barton-Bandis: JRC, JCS, phi_r and phi_max in degrees."""
    jrc: float
    jcs: float
    phi_r: float
    phi_max: float = 70.0


@dataclass(frozen=True)
class MohrCoulombRock:
    c: float
    phi: float


@dataclass(frozen=True)
class HoekBrownRock:
    sigma_ci: float
    mb: float
    s: float
    a: float


def beta_of(alpha_deg: float) -> float:
    """beta (radians) of the inclination alpha of the trace (degrees)."""
    a = math.fmod(alpha_deg, 180.0)
    if a <= -90.0:
        a += 180.0
    elif a > 90.0:
        a -= 180.0
    return math.radians(abs(a))


def tractions(s1: float, s3: float, beta: float) -> tuple[float, float]:
    """(sigma_n, |tau|) on the plane, JCZ (3.21)-(3.22), compression positive."""
    return (0.5 * (s1 + s3) + 0.5 * (s1 - s3) * math.cos(2.0 * beta),
            abs(0.5 * (s1 - s3) * math.sin(2.0 * beta)))


def coulomb_plane(s3: float, plane: Coulomb, beta: float) -> float:
    """sigma_1 that slips a plane of Coulomb, JCZ (4.42); NEVER if it does
    not slip."""
    mu = math.tan(math.radians(plane.phi))
    if not (0.0 < beta < 0.5 * math.pi):
        return NEVER
    f = 1.0 - mu / math.tan(beta)
    if f <= 0.0:
        return NEVER
    return s3 + 2.0 * (plane.c + mu * s3) / (f * math.sin(2.0 * beta))


def barton_strength(sn: float, plane: Barton) -> float:
    """tau of Barton and Choubey (1977), Eq. (2), with phi_max and phi_r
    above JCS; nought with no compression."""
    if sn <= 0.0:
        return 0.0
    if sn >= plane.jcs:
        return sn * math.tan(math.radians(plane.phi_r))
    angle = min(plane.phi_r + plane.jrc * math.log10(plane.jcs / sn), plane.phi_max)
    return sn * math.tan(math.radians(angle))


def barton_plane(s3: float, plane: Barton, beta: float, top: float = 1e9) -> float:
    """sigma_1 that slips a plane of Barton-Bandis: the first root of |tau|
    = tau_B(sigma_n) along sigma_1 from sigma_3 up (a fine scan, then
    bisection); NEVER below ``top``."""
    def g(s1):
        sn, t = tractions(s1, s3, beta)
        return t - barton_strength(sn, plane)

    if not (0.0 < beta < 0.5 * math.pi):
        return NEVER
    lo = s3
    if g(lo) > 0.0:
        return lo
    step = max(abs(s3), 1.0) * 1e-3
    hi = lo + step
    while g(hi) <= 0.0:
        lo, hi = hi, hi + step
        step *= 1.05
        if hi > top:
            return NEVER
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if g(mid) > 0.0:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def rock(s3: float, matrix) -> float:
    """sigma_1 of the intact rock: Coulomb (JCZ 4.45) or Hoek-Brown (2002,
    Eq. 1); NEVER for an elastic one (None)."""
    if matrix is None:
        return NEVER
    if isinstance(matrix, MohrCoulombRock):
        sp = math.sin(math.radians(matrix.phi))
        return 2.0 * matrix.c * math.cos(math.radians(matrix.phi)) / (1.0 - sp) \
            + s3 * (1.0 + sp) / (1.0 - sp)
    return s3 + matrix.sigma_ci * (matrix.mb * s3 / matrix.sigma_ci + matrix.s) ** matrix.a


def plane(s3: float, family, alpha_deg: float) -> float:
    beta = beta_of(alpha_deg)
    if isinstance(family, Coulomb):
        return coulomb_plane(s3, family, beta)
    return barton_plane(s3, family, beta)


def strength(s3: float, matrix, families) -> tuple[float, str]:
    """(sigma_1 at failure, which: "rock" or "family k") for ``families``
    of (alpha in degrees, Coulomb or Barton): the least (JCZ §4.9)."""
    best, which = rock(s3, matrix), "rock"
    for k, (alpha, fam) in enumerate(families):
        v = plane(s3, fam, alpha)
        if v < best:
            best, which = v, f"family {k + 1}"
    return best, which
