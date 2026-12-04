# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The circular hole in an elastic-brittle-plastic Mohr-Coulomb or Hoek-Brown
medium under a hydrostatic field (spec 008, T9 and T15; cases 011 and 012).

Source: Park, K.-H. and Kim, Y.-J. (2006). «Analytical solution for a
circular opening in an elastic-brittle-plastic rock». *Int. J. Rock Mech.
Min. Sci.* 43, 616-622, read on the page (Bibliografia/06_Cavidades_y_tuneles):

* the criteria, compression positive, sigma_theta = sigma_1 and sigma_r =
  sigma_3: Mohr-Coulomb peak and residual, Eqs. (5)-(6), sigma_theta =
  alpha sigma_r + Y, alpha = (1 + sin phi)/(1 - sin phi), Y = 2 c cos phi /
  (1 - sin phi); Hoek-Brown, Eqs. (3)-(4), sigma_theta = sigma_r +
  sqrt(m sigma_c sigma_r + s sigma_c^2);
* equilibrium, Eq. (7); the stresses in the plastic (residual) zone,
  Mohr-Coulomb Eqs. (13)-(14) and (17), Hoek-Brown Eqs. (8)-(10); the
  plastic radius in the infinite medium, Eqs. (15)-(16) and (11)-(12);
* the flow rule eps_r^p + beta eps_theta^p = 0, beta = (1 + sin psi) /
  (1 - sin psi), Eq. (22), with the strains of the inward displacement u,
  Eqs. (20)-(21); the elastic strains of "Case 3", Eqs. (34)-(35), Hooke's
  law from the initial hydrostatic state, «the same as those of Reed [6]»
  for Mohr-Coulomb (the source of ficha VER-STR-30) and of Yu [7] for
  Hoek-Brown; the closed form of u for Mohr-Coulomb, Eqs. (38)-(39).

The generalized Hoek-Brown criterion, sigma_theta = sigma_r + sigma_c
(m sigma_r / sigma_c + s)^a with a >= 0.5 (``a_exp`` at peak, ``a_r``
residual): Carranza-Torres, C. (2004), «Elasto-plastic solution of tunnel
problems using the generalized form of the Hoek-Brown failure criterion»,
read on the page (Bibliografia/06_Cavidades_y_tuneles, PDF 5): the critical
pressure, his Eq. (20), mu P^a + 2 P - 2 S_o = 0 in his transformed
stresses, which in the original ones is 2 p + sigma_c (m p / sigma_c + s)^a
= 2 p_o (the peak criterion met by the elastic stresses at the boundary);
the plastic radius, Eq. (23), and the radial stress of the plastic zone,
Eq. (24), S_r = [P_cr^(1-a) + (1-a) mu ln(r / R_pl)]^(1/(1-a)), which in the
original variables is X^(1-a) = X_i^(1-a) + (1-a) m ln(r / a_hole) with
X = m sigma_r / sigma_c + s and X_i its value at the wall; the hoop stress,
Eq. (25), the criterion. With a = 1/2 they are Park and Kim's Eqs. (8)-(12)
(a check below and in the tests). Residual equal to peak is the perfectly
plastic material (his note under Eq. 19).

What is ours (as soluciones_cerradas.salencon_finite of spec 001): the same
problem on a FINITE ring a <= r <= b with u(b) = 0, the model as it is
meshed. The plastic stresses do not depend on b; the elastic ring c <= r <= b
is Lamé's (Jaeger, Cook and Zimmerman 2007, Eqs. 8.78-8.81, as in spec 001)
with sigma_r continuous at c and the PEAK criterion met there from the
elastic side, which fixes c; the displacement of the plastic zone is the
ordinary differential equation of Park and Kim's Eq. (23) integrated from c,
which for b -> infinity reproduces their closed form, Eq. (39) (a check
below). Compression positive and u inward here; the engine is tension
positive with u outward (the conversion is in the case's test).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from scipy.integrate import solve_ivp
from scipy.optimize import brentq


@dataclass(frozen=True)
class Hole:
    """The data: E, nu, the far field p0 and the internal pressure pi
    (compression positive), the hole radius a, and the law: Mohr-Coulomb
    (c, phi, c_r, phi_r) or Hoek-Brown (sigma_c, m, s, m_r, s_r), and the
    dilatancy psi of the plastic zone."""
    E: float
    nu: float
    p0: float
    a: float
    psi: float
    pi: float = 0.0
    c: float | None = None
    phi: float | None = None
    c_r: float | None = None
    phi_r: float | None = None
    sigma_c: float | None = None
    m: float | None = None
    s: float | None = None
    m_r: float | None = None
    s_r: float | None = None
    #: the exponents of the generalized Hoek-Brown criterion, peak and
    #: residual (Carranza-Torres 2004); 1/2 is the criterion of 1980
    a_exp: float = 0.5
    a_r: float = 0.5

    @property
    def G(self) -> float:
        return self.E / (2.0 * (1.0 + self.nu))

    @property
    def mohr_coulomb(self) -> bool:
        return self.c is not None


def _alpha_y(c: float, phi: float) -> tuple[float, float]:
    """Eqs. (5)-(6): alpha and Y."""
    return ((1.0 + math.sin(phi)) / (1.0 - math.sin(phi)),
            2.0 * c * math.cos(phi) / (1.0 - math.sin(phi)))


def peak_theta(h: Hole, s_r: float) -> float:
    """sigma_theta on the peak surface for sigma_r: Eq. (5) or (3)."""
    if h.mohr_coulomb:
        alpha, y = _alpha_y(h.c, h.phi)
        return alpha * s_r + y
    if h.a_exp == 0.5:
        return s_r + math.sqrt(h.m * h.sigma_c * s_r + h.s * h.sigma_c ** 2)
    return s_r + h.sigma_c * (h.m * s_r / h.sigma_c + h.s) ** h.a_exp


def _generalized(h: Hole) -> bool:
    """A Hoek-Brown hole with an exponent other than 1/2 somewhere."""
    return not h.mohr_coulomb and (h.a_exp != 0.5 or h.a_r != 0.5)


def plastic_stress(h: Hole, r: float) -> tuple[float, float]:
    """(sigma_r, sigma_theta) in the plastic zone: Eqs. (13)-(14) with (17),
    or (8)-(9) with (10)."""
    if h.mohr_coulomb:
        alpha_r, y_r = _alpha_y(h.c_r, h.phi_r)
        a_mc = -y_r / (alpha_r - 1.0)
        b_mc = h.pi + y_r / (alpha_r - 1.0)
        x = (r / h.a) ** (alpha_r - 1.0)
        return a_mc + b_mc * x, a_mc + b_mc * alpha_r * x
    if h.a_r != 0.5:
        # Carranza-Torres (2004), Eqs. (24)-(25), in the original variables
        x_wall = h.m_r * h.pi / h.sigma_c + h.s_r
        x = (x_wall ** (1.0 - h.a_r) + (1.0 - h.a_r) * h.m_r * math.log(r / h.a)) ** (
            1.0 / (1.0 - h.a_r))
        s_r = (x - h.s_r) * h.sigma_c / h.m_r
        return s_r, s_r + h.sigma_c * x ** h.a_r
    a_hb = math.sqrt(h.m_r * h.sigma_c * h.pi + h.s_r * h.sigma_c ** 2)
    b_hb = h.m_r * h.sigma_c / 4.0
    ln = math.log(r / h.a)
    return (h.pi + a_hb * ln + b_hb * ln ** 2,
            h.pi + a_hb + (a_hb + 2.0 * b_hb) * ln + b_hb * ln ** 2)


def p1y(h: Hole) -> float:
    """The radial stress at the elastic-plastic boundary of the infinite
    medium: Eq. (16) or (12)."""
    if h.mohr_coulomb:
        alpha, y = _alpha_y(h.c, h.phi)
        return (2.0 * h.p0 - y) / (alpha + 1.0)
    if h.a_exp != 0.5:
        # Carranza-Torres (2004), Eq. (20), in the original variables: the
        # elastic stresses of the infinite medium, sigma_theta = 2 p_o -
        # sigma_r, on the peak criterion
        return brentq(lambda p: peak_theta(h, p) - (2.0 * h.p0 - p), 0.0, h.p0)
    return h.p0 - h.sigma_c * (0.5 * math.sqrt((h.m / 4.0) ** 2 + h.m * h.p0 / h.sigma_c + h.s)
                               - h.m / 8.0)


def radius_infinite(h: Hole) -> float:
    """c of the infinite medium: Eq. (15) or (11)."""
    if h.mohr_coulomb:
        alpha_r, y_r = _alpha_y(h.c_r, h.phi_r)
        a_mc, b_mc = -y_r / (alpha_r - 1.0), h.pi + y_r / (alpha_r - 1.0)
        return h.a * ((p1y(h) - a_mc) / b_mc) ** (1.0 / (alpha_r - 1.0))
    if h.a_r != 0.5:
        # Carranza-Torres (2004), Eq. (23), in the original variables
        x_wall = h.m_r * h.pi / h.sigma_c + h.s_r
        x_cr = h.m_r * p1y(h) / h.sigma_c + h.s_r
        return h.a * math.exp((x_cr ** (1.0 - h.a_r) - x_wall ** (1.0 - h.a_r))
                              / ((1.0 - h.a_r) * h.m_r))
    a_hb = math.sqrt(h.m_r * h.sigma_c * h.pi + h.s_r * h.sigma_c ** 2)
    b_hb = h.m_r * h.sigma_c / 4.0
    return h.a * math.exp((-a_hb + math.sqrt(a_hb ** 2 - 4.0 * b_hb * (h.pi - p1y(h))))
                          / (2.0 * b_hb))


def _elastic_strains(h: Hole, s_r: float, s_t: float) -> tuple[float, float]:
    """Case 3, Eqs. (34)-(35): (eps_r^e, eps_theta^e) from the initial
    hydrostatic state, compression positive."""
    return (((1.0 - h.nu) * (s_r - h.p0) - h.nu * (s_t - h.p0)) / (2.0 * h.G),
            ((1.0 - h.nu) * (s_t - h.p0) - h.nu * (s_r - h.p0)) / (2.0 * h.G))


def _beta(h: Hole) -> float:
    return (1.0 + math.sin(h.psi)) / (1.0 - math.sin(h.psi))


def _u_plastic(h: Hole, c: float, u_c: float, r: float) -> float:
    """u (inward) at r <= c: Eq. (23), du/dr + beta u / r = f(r), f = eps_r^e +
    beta eps_theta^e (Eq. 24) with Case 3, integrated from u(c) = u_c."""
    beta = _beta(h)

    def rhs(x, u):
        e_r, e_t = _elastic_strains(h, *plastic_stress(h, x))
        return [e_r + beta * e_t - beta * u[0] / x]

    if r >= c:
        return u_c
    sol = solve_ivp(rhs, (c, r), [u_c], rtol=1e-12, atol=1e-16)
    return float(sol.y[0][-1])


def infinite(h: Hole) -> dict:
    """c, sigma_r at c, u at c (Eq. 25) and at the wall, in the infinite
    medium."""
    c = radius_infinite(h)
    u_c = c * (h.p0 - p1y(h)) / (2.0 * h.G)                    # Eq. (25)
    return {"c": c, "s_rc": p1y(h), "u_c": u_c, "u_a": _u_plastic(h, c, u_c, h.a)}


def u_closed_form_mc(h: Hole, r: float) -> float:
    """Park and Kim's Eq. (39) for Mohr-Coulomb, Case 3 (Eq. 38, Table 1):
    the check of the integration above in the infinite medium."""
    beta, nu, G = _beta(h), h.nu, h.G
    alpha_r, y_r = _alpha_y(h.c_r, h.phi_r)
    a_mc, b_mc = -y_r / (alpha_r - 1.0), h.pi + y_r / (alpha_r - 1.0)
    d1 = (1.0 + beta) * (1.0 - 2.0 * nu) * (a_mc - h.p0)
    d2 = ((1.0 - nu - beta * nu) + alpha_r * (beta - nu * beta - nu)) * b_mc
    c = radius_infinite(h)
    u_c = c * (h.p0 - p1y(h)) / (2.0 * G)

    def f1(x):
        return x ** (beta + 1.0) / (beta + 1.0)

    def f2(x):
        return x ** (beta + alpha_r) / (h.a ** (alpha_r - 1.0) * (beta + alpha_r))

    return r * (1.0 / (2.0 * G * r ** (beta + 1.0))) * (
        d1 * f1(r) + d2 * f2(r) + 2.0 * G * u_c * c ** beta - d1 * f1(c) - d2 * f2(c))


def finite(h: Hole, b: float) -> dict:
    """The same with the outer boundary FIXED at b, u(b) = 0: c, the
    stresses at any r (``stress``) and u at any r (``u``), u at the wall.

    Elastic ring c <= r <= b (compression positive, the increment from p0):
    sigma_r = p0 + 2 C + D / r^2, sigma_theta = p0 + 2 C - D / r^2, 2 G u_in =
    (kappa - 1) C r - D / r with kappa - 1 = 2 (1 - 2 nu) in plane strain and
    D = (kappa - 1) C b^2 from u(b) = 0 (JCZ 2007, Eqs. 8.78-8.81, as spec 001);
    at c, sigma_r continuous with the plastic zone and the peak criterion met."""
    km1 = 2.0 * (1.0 - 2.0 * h.nu)

    def ring(c):
        cc = (plastic_stress(h, c)[0] - h.p0) / (2.0 + km1 * b ** 2 / c ** 2)
        return cc, km1 * cc * b ** 2

    def gap(c):
        cc, dd = ring(c)
        s_r, s_t = h.p0 + 2.0 * cc + dd / c ** 2, h.p0 + 2.0 * cc - dd / c ** 2
        return s_t - peak_theta(h, s_r)

    c = brentq(gap, h.a * 1.000001, b * 0.999)
    cc, dd = ring(c)
    u_c = (km1 * cc * c - dd / c) / (2.0 * h.G)                 # inward

    def stress(r):
        if r < c:
            return plastic_stress(h, r)
        return h.p0 + 2.0 * cc + dd / r ** 2, h.p0 + 2.0 * cc - dd / r ** 2

    def u(r):
        if r < c:
            return _u_plastic(h, c, u_c, r)
        return (km1 * cc * r - dd / r) / (2.0 * h.G)

    return {"c": c, "stress": stress, "u": u, "u_a": u(h.a), "u_c": u_c,
            "s_rc": stress(c)[0]}


if __name__ == "__main__":
    # the checks of the transcription (spec 008, T9)
    hole = Hole(E=40000.0, nu=0.2, p0=100.0, a=2.0, psi=math.radians(30.0),
                c=30.0, phi=math.radians(30.0), c_r=5.0, phi_r=math.radians(30.0))
    inf = infinite(hole)
    print("infinito: c =", inf["c"], " u(a) =", inf["u_a"], " ec. (39):",
          u_closed_form_mc(hole, hole.a))
    for b in (40.0, 100.0, 400.0, 4000.0):
        fin = finite(hole, b)
        print(f"b = {b:g}: c = {fin['c']:.6f}, u(a) = {fin['u_a']:.6e}")
