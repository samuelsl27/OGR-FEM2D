# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The circular tunnel reinforced by radial bolts whose effect is spread round
the tunnel and along its axis ("smeared"), in an elastic medium under a
hydrostatic field stress, with the bolts acting as the tunnel is opened: the
solution of VER-STR-21 (spec 014, D15, the owner's choice of 2026-12-07: a
comparison).

The paper the case cites (Carranza-Torres 2002; published as Carranza-Torres
2009, Rock Mech. Rock Eng. 42, 175-228) could not be had. So the solution is
DERIVED here from equilibrium and Hooke's law, two ways that must agree:

1. ``derived``: the equations of the smeared model written here and solved
   (end-anchored: Lame in each zone and a linear system; fully bonded: the
   ordinary differential equation of the reinforced zone integrated with
   scipy at rtol 1e-12);
2. ``printed``: the closed form as the manual of the program of reference
   prints it (the case's card, pp. 139-141), with its errata corrected.

The model (plane strain, tension positive here, u outward). a the radius,
rb = a + Lb the end of the bolts, nb bolts per section, D their spacing
along the axis, Ab their area: alpha = nb Ab / (2 pi a D), beta = alpha Eb /
(2 G), mu = nu / (1 - 2 nu); at r the bolts per unit area of the cylinder
are nb / (2 pi r D). The composite of rock and bolts carries the radial force
of both; equilibrium of a ring dr: d(r S_r)/dr - sigma_t = 0, S_r = sigma_r
+ (bolt force) nb / (2 pi r D).

* Fully bonded: the bolt strain is the rock's radial strain, the bolt force
  Eb Ab u'; the reinforced zone a < r < rb obeys
  (1 + mu + beta a / r) u'' + (1 + mu) (u' / r - u / r^2) = 0.
* End anchored: the rock between a and rb is unreinforced (Lame), and the
  bolt is a spring Eb Ab / Lb between u(a) and u(rb), pushing on the wall
  (its plate) and pulling on r = rb (its anchor).

Conditions: S_r(a) = 0 (the free wall, the bolt's force included); u and S_r
continuous at rb; the far field undisturbed.

The errata of the manual found (spec 014, revision of 2026-12-07; reported
to the owner before correcting, rule 6):

* it writes rho_b = rb / a; its own formulas need rho_b = a / rb (the card
  had already seen it);
* end anchored, the numerator of sigma_r^b: the term 2 mu (1 - rho_b)
  (1 + rho_b + beta) must be 2 mu (1 - rho_b) (1 + rho_b + beta rho_b);
* end anchored, C1 lacks the minus sign that C2 has.

With them corrected, the two ways agree to rounding (``python
carranza_torres.py``), and u is continuous at rb (it was not, P04). The fully
bonded formulas are as printed (with rho_b = a / rb).

Run: python carranza_torres.py  (prints the values of case 029)

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

import numpy as np
from scipy.integrate import solve_ivp

#: VER-STR-21 (MN, m, MPa), per metre of tunnel; compression positive in p0
CASE = dict(a=1.0, p0=10.0, E=250.0, nu=0.3, db=0.025, Eb=116667.0, Lb=1.0, nb=72, D=1.0)


def parameters(a, p0, E, nu, db, Eb, Lb, nb, D):
    G = E / (2.0 * (1.0 + nu))
    Ab = math.pi * db * db / 4.0
    alpha = nb * Ab / (2.0 * math.pi * a * D)
    return dict(a=a, p0=p0, G=G, nu=nu, Ab=Ab, Eb=Eb, Lb=Lb, nb=nb, D=D, rb=a + Lb,
                alpha=alpha, beta=alpha * Eb / (2.0 * G), mu=nu / (1.0 - 2.0 * nu),
                lam=2.0 * G * nu / (1.0 - 2.0 * nu))


class Solution:
    """u(r) (outward), sigma_r(r), sigma_t(r) (compression positive, totals)
    and the bolt force T(r) (tension positive), for r >= a."""

    def __init__(self, P, u, up, bolt):
        self.P, self._u, self._up, self._bolt = P, u, up, bolt

    def u(self, r):
        return self._u(r)

    def stresses(self, r):
        P = self.P
        u, up = self._u(r), self._up(r)
        dsr = (P["lam"] + 2 * P["G"]) * up + P["lam"] * u / r
        dst = (P["lam"] + 2 * P["G"]) * u / r + P["lam"] * up
        return P["p0"] - dsr, P["p0"] - dst

    def bolt_force(self, r):
        return self._bolt(r)


def derived(kind: str, **case) -> Solution:
    """The smeared model solved here (``end_anchored`` or ``fully_bonded``)."""
    P = parameters(**case)
    a, b, G, lam, p0 = P["a"], P["rb"], P["G"], P["lam"], P["p0"]
    per_area = lambda r: P["nb"] / (2.0 * math.pi * r * P["D"])
    if kind == "end_anchored":
        k = P["Eb"] * P["Ab"] / P["Lb"]
        t = np.array([k * (b - a), k * (1.0 / b - 1.0 / a), 0.0])   # T = t . (A, B, C)
        m = np.zeros((3, 3))
        rhs = np.zeros(3)
        # u = A r + B / r inside, C / r outside; increments of sigma_r, tension positive
        m[0] = np.array([2 * (lam + G), -2 * G / a ** 2, 0.0]) + per_area(a) * t
        rhs[0] = p0
        m[1] = [b, 1.0 / b, -1.0 / b]
        m[2] = (np.array([0.0, 0.0, -2 * G / b ** 2]) - np.array([2 * (lam + G), -2 * G / b ** 2, 0.0])
                - per_area(b) * t)
        A, B, C = np.linalg.solve(m, rhs)
        T = float(t @ np.array([A, B, C]))
        u = lambda r: A * r + B / r if r < b else C / r
        up = lambda r: A - B / r ** 2 if r < b else -C / r ** 2
        return Solution(P, u, up, lambda r: T if a <= r <= b else 0.0)
    if kind != "fully_bonded":
        raise ValueError(kind)
    beta, mu = P["beta"], P["mu"]

    def ode(r, y):
        return [y[1], -(1 + mu) * (y[1] / r - y[0] / r ** 2) / (1 + mu + beta * a / r)]
    base = [solve_ivp(ode, (a, b), y0, rtol=1e-12, atol=1e-15, dense_output=True)
            for y0 in ([1.0, 0.0], [0.0, 1.0])]
    inner = lambda r, c: c[0] * base[0].sol(r) + c[1] * base[1].sol(r)
    dsr = lambda u, up, r: (lam + 2 * G) * up + lam * u / r
    m = np.zeros((3, 3))
    for j, c in enumerate(([1.0, 0.0], [0.0, 1.0])):
        ua, upa = inner(a, c)
        ub, upb = inner(b, c)
        m[0, j] = dsr(ua, upa, a) + 2 * G * beta * upa
        m[1, j] = ub
        m[2, j] = dsr(ub, upb, b) + 2 * G * beta * (a / b) * upb
    m[1, 2] = -1.0 / b
    m[2, 2] = 2 * G / b ** 2
    c0, c1, C = np.linalg.solve(m, [p0, 0.0, 0.0])
    u = lambda r: float(inner(r, (c0, c1))[0]) if r < b else C / r
    up = lambda r: float(inner(r, (c0, c1))[1]) if r < b else -C / r ** 2
    return Solution(P, u, up, lambda r: P["Eb"] * P["Ab"] * up(r) if a <= r < b else 0.0)


def printed(kind: str, **case) -> Solution:
    """The closed form of the manual, its errata corrected (the notes), with
    rho = a / r, compression positive and u_r the convergence."""
    P = parameters(**case)
    a, b, G, p0, beta, mu = P["a"], P["rb"], P["G"], P["p0"], P["beta"], P["mu"]
    q = a / b                                               # rho_b, corrected
    if kind == "end_anchored":
        s = ((2 * (1 - q ** 2) + 2 * mu * (1 - q) * (1 + q + beta * q)       # corrected term
              + beta * q * (1 - q) * (3 + q))
             / (2 + beta * q * (3 - q) + 2 * mu * (1 + beta * q - beta * q ** 2)))
        Q = 2 * beta * q * (1 + mu) * (1 - q) + (1 + 2 * mu) * (1 - q ** 2)
        C1 = -((1 - q) * (1 + q + beta * q) - (1 + beta * q) * s) / Q        # corrected sign
        C2 = -(beta * (1 - q) - (1 + 2 * mu + beta) * s) / Q
        w = lambda rho: C1 / rho + C2 * rho
        dw = lambda rho: -C1 / rho ** 2 + C2
    else:
        L = math.log((1 + mu + beta * q) / (1 + mu))
        N = (-2 * beta * (1 - q) * (1 + 2 * mu) ** 2 + 2 * (1 + mu) * (1 + beta + 2 * mu)
             * (1 + 2 * mu + beta * q) * math.log((1 + mu + beta) / (1 + mu + beta * q)))
        N1 = beta * (1 + 2 * mu + beta)
        N2 = beta * (1 + 2 * mu + beta * q)
        N3 = (2 * beta ** 2 * (1 + 2 * mu) / (1 + mu)
              - 2 * beta * (1 + 2 * mu + beta) * math.log((1 + mu + beta) / (1 + mu)))
        N4 = 2 * beta ** 2 * q * (1 + 2 * mu) / (1 + mu) - 2 * beta * (1 + 2 * mu + beta * q) * L
        s = ((beta * N + (1 + mu) * (N4 - N3) - 2 * beta * q * (N2 - N1) + 2 * (1 + mu) * (N2 - N1) * L)
             / (beta * N - N3 * (1 + mu) + 2 * beta * q * N1 - 2 * (1 + mu) * N1 * L))
        C1 = -(N1 * (1 - s) - N2) / N
        C2 = -(N3 * (1 - s) - N4) / N
        k = (1 + mu) / beta
        lg = lambda rho: math.log((1 + mu + beta * rho) / (1 + mu))
        w = lambda rho: -C2 * k / rho + 2 * C1 * (1 - k / rho * lg(rho))
        dw = lambda rho: (C2 * k / rho ** 2
                          - 2 * C1 * ((1 + mu) / (rho * (1 + mu + beta * rho)) - k / rho ** 2 * lg(rho)))
    scale = p0 * a / (2 * G)
    outer = lambda rho: (1 - s) * rho / q ** 2
    # u outward = - convergence; d/dr = -(rho^2 / a) d/drho
    u = lambda r: -scale * (w(a / r) if r < b else outer(a / r))
    up = lambda r: scale * (a / r) ** 2 / a * (dw(a / r) if r < b else (1 - s) / q ** 2)
    sol = Solution(P, u, up, None)
    if kind == "end_anchored":
        T = P["Eb"] * P["Ab"] * (u(b) - u(a)) / P["Lb"]
        sol._bolt = lambda r: T if a <= r <= b else 0.0
    else:
        sol._bolt = lambda r: P["Eb"] * P["Ab"] * up(r) if a <= r < b else 0.0
    sol.s = s
    return sol


def table(kind: str, radii=(1.0, 1.25, 1.5, 1.75, 1.999999, 2.000001, 2.5, 3.0, 4.0)):
    one, two = derived(kind, **CASE), printed(kind, **CASE)
    rows = []
    for r in radii:
        rows.append((r, one.u(r), two.u(r), *one.stresses(r), *two.stresses(r),
                     one.bolt_force(r), two.bolt_force(r)))
    return rows


if __name__ == "__main__":
    for kind in ("end_anchored", "fully_bonded"):
        print(f"{kind}  (u in m, outward; sigma in MPa, compression +; T in MN per bolt)")
        print("     r     u derived     u printed    sr der.   sr pr.   st der.   st pr.   T der.   T pr.")
        worst = 0.0
        for r, u1, u2, sr1, st1, sr2, st2, t1, t2 in table(kind):
            print(f"{r:8.4f} {u1:12.7f} {u2:12.7f} {sr1:9.5f} {sr2:8.5f} {st1:9.5f} {st2:8.5f} "
                  f"{t1:8.5f} {t2:8.5f}")
            worst = max(worst, abs(u1 - u2) / abs(u1), abs(sr1 - sr2) / 10, abs(st1 - st2) / 10)
        print(f"  largest difference of the two ways: {worst:.2e}\n")
