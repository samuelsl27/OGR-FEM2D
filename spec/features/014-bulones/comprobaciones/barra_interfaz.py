# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
A bar bonded to a rigid medium by a linear interface with a strength, pulled
at its head and free at its tail: the closed solution of the equation of the
bar, for the cases of VER-STR-12 and VER-STR-20 (spec 014, D15) and for the
identities of the bolt with an interface.

The equation (the card of VER-STR-12 and the theory manual of the program of
reference attribute it to Farmer 1975 and Hyett, Moosavi and Bawden 1996,
which could not be had; it is the equilibrium of a piece ds of the bar and
Hooke's law): EA u'' + q = 0, q = k (u_r - u) the force per unit length the
interface puts on the bar, k its stiffness (force per unit length of bar and
per unit of slip). Here u_r = 0 (the medium rigid). The interface is
perfectly plastic at |q| = q_max (the slip at a constant load of the
friction bolts, chapter 2 of the thesis of the theory manual's §3).

With w the displacement of the bar toward its head (the pull, F > 0, at
s = 0), N(0) = F, N(L) = 0, omega = sqrt(k / EA):

* elastic everywhere (k w(0) <= q_max): w(s) = F cosh(omega (L - s)) /
  (EA omega sinh(omega L)), N(s) = F sinh(omega (L - s)) / sinh(omega L);
  the head moves F / (EA omega tanh(omega L));
* a slipping length ls from the head: there q = q_max and N = F - q_max s;
  beyond, the elastic solution of length L - ls with k w(ls) = q_max, so
  F - q_max ls = (q_max / omega) tanh(omega (L - ls)) fixes ls (bisection),
  and the head moves q_max / k + (F ls - q_max ls^2 / 2) / EA;
* F = q_max L slips the whole bar (the capacity of the interface).

Run: python barra_interfaz.py  (prints the values of cases 027 and 028)

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math


def slipping_length(F, EA, k, q_max, L) -> float:
    """ls, from 0 (elastic) to L (all slipping)."""
    omega = math.sqrt(k / EA)
    if q_max is None or F <= q_max * math.tanh(omega * L) / omega:
        return 0.0
    if F >= q_max * L:
        return L
    lo, hi = 0.0, L
    g = lambda ls: F - q_max * ls - (q_max / omega) * math.tanh(omega * (L - ls))
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if g(mid) > 0.0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def solution(F, EA, k, q_max, L):
    """(ls, head displacement, N(s), q(s), w(s)), with q the force per unit
    length on the bar resisting the pull (positive) and w toward the head."""
    omega = math.sqrt(k / EA)
    ls = slipping_length(F, EA, k, q_max, L)
    le = L - ls
    n_ls = F - (q_max or 0.0) * ls
    # the elastic part: w = A cosh(omega (L - s)), A omega EA sinh(omega le) = N(ls)
    A = n_ls / (EA * omega * math.sinh(omega * le)) if le > 0.0 else 0.0

    def w(s):
        if s >= ls:
            return A * math.cosh(omega * (L - s))
        return (q_max / k) + (n_ls * (ls - s) + 0.5 * q_max * (ls - s) ** 2) / EA

    def N(s):
        if s >= ls:
            return EA * A * omega * math.sinh(omega * (L - s))
        return F - q_max * s

    def q(s):
        return q_max if s < ls else k * w(s)
    return ls, w(0.0), N, q, w


#: VER-STR-12 (MN, m): EA = 98600 MPa x 181 mm2; k = 11.2 MN/m/m; q_max =
#: 0.175 MN/m; L = 0.5 m; pulls of 53, 84 and 87 kN
STR12 = dict(EA=98600.0 * 181e-6, k=11.2, q_max=0.175, L=0.5, pulls=(0.053, 0.084, 0.087))
#: VER-STR-20 (MN, m): EA = 98600 MPa x 232.5 mm2; k = 13882 MN/m/m, elastic;
#: L = 0.5 m (read on the card's figure); a pull of 0.1 MN; bolt radius 8.6 mm
STR20 = dict(EA=98600.0 * 232.5e-6, k=13882.0, q_max=None, L=0.5, pulls=(0.1,), radius=0.0086)

if __name__ == "__main__":
    d = STR12
    print("VER-STR-12: omega L = %.5f, elastic up to F = %.6f MN, capacity %.6f MN"
          % (math.sqrt(d["k"] / d["EA"]) * d["L"],
             d["q_max"] * math.tanh(math.sqrt(d["k"] / d["EA"]) * d["L"]) / math.sqrt(d["k"] / d["EA"]),
             d["q_max"] * d["L"]))
    for F in d["pulls"]:
        ls, head, N, q, w = solution(F, d["EA"], d["k"], d["q_max"], d["L"])
        print(f"  F = {F * 1e3:5.1f} kN: slipping {ls:.6f} m, head {head * 1e3:.5f} mm")
        print("    s:  " + " ".join(f"{s:8.3f}" for s in (0, 0.1, 0.2, 0.3, 0.4, 0.5)))
        print("    N:  " + " ".join(f"{N(s) * 1e3:8.4f}" for s in (0, 0.1, 0.2, 0.3, 0.4, 0.5)))
        print("    q:  " + " ".join(f"{q(s) * 1e3:8.4f}" for s in (0, 0.1, 0.2, 0.3, 0.4, 0.5)))
    d = STR20
    omega = math.sqrt(d["k"] / d["EA"])
    F = d["pulls"][0]
    ls, head, N, q, w = solution(F, d["EA"], d["k"], None, d["L"])
    print(f"VER-STR-20: omega = {omega:.5f} 1/m (Farmer's 0.2 / a = {0.2 / d['radius']:.5f}), "
          f"head {head * 1e3:.6f} mm")
    for s in (0.0, 0.02, 0.04, 0.08, 0.12, 0.2):
        tau_bolt = q(s) / (2 * math.pi * d["radius"])
        farmer = 0.1 * F / (math.pi * d["radius"] ** 2) * math.exp(-0.2 * s / d["radius"])
        print(f"  s = {s:5.3f}: q = {q(s):.6f} MN/m, tau on the bolt {tau_bolt:8.4f} MPa, "
              f"Farmer {farmer:8.4f} MPa")
