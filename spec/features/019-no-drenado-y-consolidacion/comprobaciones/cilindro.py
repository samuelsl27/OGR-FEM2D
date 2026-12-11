# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
VER-CON-04, the thick cylinder (case 050), and the undrained strength of
VER-CON-05 (case 051): spec 019, D17.

**Undrained Mohr-Coulomb with psi = 0 is a Tresca** (derived here). In
plane strain (and in the cylinder of CON-04, axisymmetric with eps_z = 0,
which is plane strain in r-theta) with incompressible water the total
volumetric strain is nought, eps_x + eps_y = 0. Elastic: the in-plane mean
of the effective stress s' = (sigma'_x + sigma'_y)/2 does not change,
because sigma'_x + sigma'_y = 2 (lambda + G)(eps_x + eps_y) = 0 increments
it. Plastic with psi = 0, while sigma'_z is the intermediate stress: the
plastic strain is in the plane and isochoric, so the elastic strain keeps
eps_x + eps_y = 0 and eps_z = 0, and s' still does not change. The Mohr-
Coulomb surface t' = c' cos phi' + s' sin phi' (compression positive) is
then reached at t' = cu = c' cos phi' + s'_0 sin phi': with no initial
stress, cu = c' cos phi'. With nu' = 0 (CON-04) sigma'_z = 0 = s' is the
intermediate; with any nu' in plane strain sigma'_z = 2 nu' s' = s'
(CON-05). The check: the reference law integrated along such a path.

**Hill's cylinder** (Hill 1950, through de Souza Neto, Perić and Owen
2008, §7.5.1, Eqs. 7.155-7.162, pp. 244-247): the pressure P that has
pushed the plastic front to the radius c,
    P = 2 k [ln(c/a) + (1 - c^2/b^2)/2],    first yield P0 = k (1 - a^2/b^2),
    collapse (c = b) P = 2 k ln(b/a),
k the yield stress in shear (here cu). **Erratum of the book**: it writes
P/Y = ln(c/a) + (1 - c^2/b^2)/2 with "Y = sigma_y/sqrt(3)" (p. 245), which
gives P0 = Y/2 (1 - a^2/b^2) and a collapse Y ln(b/a); its own Eq. (7.159),
Plim = 2 sigma_y/sqrt(3) ln(b/a), and the elastic first yield of Lamé need
Y = 2 sigma_y/sqrt(3) = 2 k. Yu (2006, p. 478) gives for b/a = 2 the first
yield at 0.75 c and the whole cylinder plastic at 1.38 c: k (1 - 1/4) and
2 k ln 2, the same. The relations are derived again here (equilibrium,
Tresca and Lamé) and checked by integrating the equilibrium.
The displacement: with incompressible water the whole cylinder keeps its
volume, u = A/r; in the elastic zone sigma_theta - sigma_r = 4 G A / r^2,
which is 2 k at r = c: A = k c^2 / (2G), and u_a = A / a. Before yielding,
u_a = P a b^2 / (2 G (b^2 - a^2)).

**Drained** (CON-04, nu' = 0, psi = 0): elastic, Lamé in plane strain,
u_a = (1 + nu)/E [(1 - 2 nu) B a / b^2 + B / a], B = P a^2 b^2/(b^2 - a^2).
The collapse: the whole cylinder on the surface alpha sigma_theta - sigma_r
= Y (tension positive, alpha = N_phi = (1 + sin phi)/(1 - sin phi), Y = 2 c
sqrt(N_phi)), sigma_r(b) = 0, and the equilibrium d sigma_r/dr =
(sigma_theta - sigma_r)/r give
    P = Y/(alpha - 1) [(b/a)^((alpha - 1)/alpha) - 1]
(the ficha's formula with p0 = 0, derived again here and checked by
integrating). sigma_z = 0 is the intermediate stress (nu' = 0): sigma_r <=
0 <= sigma_theta in the whole cylinder at collapse.

Run: ``python cilindro.py``.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

#: CON-04: a, b (m), E', nu', c', phi' (degrees)
A, B, E, NU, C, PHI = 2.0, 4.0, 200.0, 0.0, 1.0, 30.0
#: CON-05: E', nu', c', phi'
E5, NU5, C5, PHI5 = 200.0, 0.3, 1.0, 20.0


def cu(c: float = C, phi: float = PHI) -> float:
    """The undrained strength of a Mohr-Coulomb with psi = 0 from no
    initial stress: c' cos phi'."""
    return c * math.cos(math.radians(phi))


def shear_modulus(e: float = E, nu: float = NU) -> float:
    return e / (2.0 * (1.0 + nu))


def hill_pressure(front: float, k: float, a: float = A, b: float = B) -> float:
    """P with the plastic front at ``front`` (a <= front <= b)."""
    return 2.0 * k * (math.log(front / a) + 0.5 * (1.0 - front * front / (b * b)))


def hill_displacement(front: float, k: float, g: float, a: float = A) -> float:
    """u_a, incompressible, with the plastic front at ``front``."""
    return k * front * front / (2.0 * g * a)


def undrained_curve(p: float, k: float, g: float, a: float = A, b: float = B) -> float:
    """u_a at the pressure p (below the collapse 2 k ln(b/a))."""
    p0 = k * (1.0 - a * a / (b * b))
    if p <= p0:
        return p * a * b * b / (2.0 * g * (b * b - a * a))
    from scipy.optimize import brentq
    front = brentq(lambda c: hill_pressure(c, k, a, b) - p, a, b, xtol=1e-14)
    return hill_displacement(front, k, g, a)


def drained_elastic(p: float, e: float = E, nu: float = NU, a: float = A, b: float = B) -> float:
    """u_a of Lamé in plane strain."""
    bb = p * a * a * b * b / (b * b - a * a)
    return (1.0 + nu) / e * ((1.0 - 2.0 * nu) * bb * a / (b * b) + bb / a)


def drained_collapse(c: float = C, phi: float = PHI, a: float = A, b: float = B) -> float:
    s = math.sin(math.radians(phi))
    alpha = (1.0 + s) / (1.0 - s)
    y = 2.0 * c * math.sqrt(alpha)
    return y / (alpha - 1.0) * ((b / a) ** ((alpha - 1.0) / alpha) - 1.0)


def _integrate(rhs, a: float = A, b: float = B) -> float:
    """-sigma_r(a) from sigma_r(b) = 0 integrating d sigma_r/dr inwards."""
    sol = solve_ivp(rhs, (b, a), [0.0], rtol=1e-12, atol=1e-14)
    return -float(sol.y[0, -1])


def check() -> list[str]:
    out = []
    k = cu()
    g = shear_modulus()
    # Hill: plastic zone a..c with sigma_theta = sigma_r + 2k; elastic zone
    # c..b from Lame with sigma_theta - sigma_r = 2 k at c
    for front in (2.0, 2.5, 3.0, 3.5, 4.0):
        bb = k * front * front

        def rhs(r, y, front=front, bb=bb):
            diff = 2.0 * k if r <= front else 2.0 * bb / (r * r)
            return [diff / r]
        p_num = _integrate(rhs)
        out.append(f"Hill, front {front}: P = {hill_pressure(front, k):.10f}, integrated "
                   f"{p_num:.10f}; u_a = {hill_displacement(front, k, g):.8f} m, "
                   f"2G u_a/(c' a) = {2 * g * hill_displacement(front, k, g) / (C * A):.6f}")
    out.append(f"Yu (2006, p. 478), b/a = 2: first yield {k * 0.75 / k:.4f} k (0.75), whole "
               f"cylinder {2 * math.log(2):.4f} k (1.38)")
    # the drained collapse by integrating the surface
    s = math.sin(math.radians(PHI))
    alpha = (1.0 + s) / (1.0 - s)
    y = 2.0 * C * math.sqrt(alpha)
    p_num = _integrate(lambda r, sr: [((y + sr[0]) / alpha - sr[0]) / r])
    out.append(f"drained collapse: formula {drained_collapse():.10f}, integrated {p_num:.10f}")
    out += _law_checks()
    return out


def _law_checks() -> list[str]:
    """The reference Mohr-Coulomb integrated along undrained paths: the
    largest t' reached is c' cos phi' (the module's notes)."""
    root = Path(__file__).resolve().parents[4]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb
    out = []
    for (e, nu, c, phi), axi in (((E, NU, C, PHI), True), ((E5, NU5, C5, PHI5), False)):
        law = MohrCoulomb(e, nu, c, math.radians(phi), 0.0)
        stress = (0.0, 0.0, 0.0, 0.0)
        top = 0.0
        for _ in range(400):
            de = 2e-5
            # eps_x = -eps_y: isochoric in the plane, eps_z (or eps_theta) = 0
            strain = (de, -de, 0.0, 0.0) if axi else (de, -de, 0.0)
            stress = law.integrate(stress, (), strain).stress
            sx, sy = stress[0], stress[1]
            top = max(top, math.hypot(0.5 * (sx - sy), stress[3]))
        out.append(f"{'axisymmetric' if axi else 'plane strain'}, phi' = {phi}: largest t' = "
                   f"{top:.10f}, c' cos phi' = {cu(c, phi):.10f}; s' = "
                   f"{0.5 * (stress[0] + stress[1]):.2e}, sigma'_z = {stress[2]:.2e}")
    return out


if __name__ == "__main__":
    k = cu()
    g = shear_modulus()
    print(f"CON-04: cu = {k:.6f}, G' = {g}, first yield {k * (1 - A * A / B / B):.6f}, "
          f"undrained collapse {2 * k * math.log(B / A):.6f} (ficha 1.20), drained collapse "
          f"{drained_collapse():.6f} (ficha 1.02); drained elastic 2G u_a/(c' a) per unit P: "
          f"{2 * g * drained_elastic(1.0) / (C * A):.6f}")
    print(f"CON-05: cu = {cu(C5, PHI5):.6f}, (2 + pi) cu = {(2 + math.pi) * cu(C5, PHI5):.6f} "
          "(ficha 4.83)")
    for line in check():
        print(line)
