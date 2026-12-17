# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Spec 020, T0b: the geometry of the power curve as a Mohr envelope (D8), and
the parameters of the examples of Baker (2003) in it (case 055).

Mohr (1900), as Jaeger, Cook and Zimmerman (2007) put it (§4.6, Eq. 4.25,
pp. 94-96): failure when the Mohr circle of sigma_1 and sigma_3 touches the
envelope |tau| = f(sigma). Here f = T(sigma_n) = a (sigma_n + d)^b,
compression positive, sigma_n >= -d.

* The circle tangent at sigma_n: with t = T'(sigma_n), its centre is s =
  sigma_n + T t and its radius R = T sqrt(1 + t^2) (the normal of the curve at
  the point goes through the centre; elementary geometry), so sigma_1 = s + R
  and sigma_3 = s - R.
* s(sigma_n) increases when b >= 1/2: with x = sigma_n + d, ds/dx = 1 +
  a^2 b (2b - 1) x^(2b - 2) > 0, so each centre has one point of tangency.
* D(s), the distance from the centre to the curve, is R at that point, and
  dD/ds = sin(phi_i), tan(phi_i) = t: the gradient of R - D(s) is that of the
  Mohr-Coulomb of the tangent.

Each claim is checked here against a computation that does not use it: the
distance by a direct minimisation over the curve, the derivative by
differences, the tangency by the sign of the gap along the curve.

Baker's law tau = Pa A (sigma / Pa + T)^n is a (sigma_n + d)^b with a = A
Pa^(1 - n), b = n, d = T Pa (the ficha's conversion, checked here).

Run: ``.venv/Scripts/python curva_potencial.py``.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

from scipy.optimize import brentq, minimize_scalar

PA = 101.325                                   # kPa, Baker's atmospheric pressure


def baker(A, n, T):
    """(a, b, d) of tau = Pa A (sigma / Pa + T)^n."""
    return A * PA ** (1.0 - n), n, T * PA


def envelope(a, b, d):
    T = lambda s: a * (s + d) ** b
    dT = lambda s: a * b * (s + d) ** (b - 1.0)
    return T, dT


def tangent_circle(a, b, d, sn):
    T, dT = envelope(a, b, d)
    t = dT(sn)
    return sn + T(sn) * t, T(sn) * math.sqrt(1.0 + t * t)


def distance(a, b, d, s):
    """min over the curve of the distance to (s, 0), by direct search."""
    T, _ = envelope(a, b, d)
    f = lambda sn: math.hypot(sn - s, T(sn))
    r = minimize_scalar(f, bounds=(-d, max(s, 0.0) + 10.0 * (abs(s) + d + 1.0)),
                        method="bounded", options={"xatol": 1e-13})
    return r.fun


def tangency(a, b, d, s):
    """sigma_n of the circle of centre s, by the root of s(sigma_n) = s."""
    T, dT = envelope(a, b, d)
    g = lambda sn: sn + T(sn) * dT(sn) - s
    return brentq(g, -d + 1e-14, abs(s) + d + 1e3, xtol=1e-15, rtol=1e-15)


def main():
    examples = {"ex. 1 (SLP-31/94)": (0.58, 0.86, 0.0), "ex. 3 (SLP-34/100)": (0.535, 0.6, 0.0015)}
    for name, (A, n, T) in examples.items():
        a, b, d = baker(A, n, T)
        print(f"{name}: a = {a:.6f}, b = {b}, d = {d:.6f} kPa")
    print("the ficha: ex. 1 a = 1.107; ex. 3 a = 3.39344, d = 0.1520")
    for a, b, d in ((1.10650, 0.86, 0.0), (3.39344, 0.6, 0.152), (2.0, 0.7, 0.5)):
        worst_r = worst_dd = 0.0
        for s in (0.05, 0.5, 3.0, 20.0, 150.0):
            sn = tangency(a, b, d, s)
            s2, R = tangent_circle(a, b, d, sn)
            worst_r = max(worst_r, abs(R - distance(a, b, d, s)) / R)
            h = 1e-5 * (1.0 + s)
            dD = (distance(a, b, d, s + h) - distance(a, b, d, s - h)) / (2 * h)
            t = envelope(a, b, d)[1](sn)
            worst_dd = max(worst_dd, abs(dD - t / math.sqrt(1 + t * t)))
        # s increasing in sigma_n (b >= 1/2)
        T, dT = envelope(a, b, d)
        xs = [-d + 10 ** k for k in range(-6, 3)]
        increasing = all(tangent_circle(a, b, d, u)[0] < tangent_circle(a, b, d, v)[0]
                         for u, v in zip(xs, xs[1:]))
        print(f"a = {a}, b = {b}, d = {d}: |R - D| / R <= {worst_r:.1e}; "
              f"|dD/ds - sin phi| <= {worst_dd:.1e}; s increasing: {increasing}")
    # b < 1/2: s is not monotone near the apex
    a, b, d = 1.0, 0.3, 0.0
    xs = [10 ** k for k in range(-8, 1)]
    ss = [tangent_circle(a, b, d, x)[0] for x in xs]
    print("b = 0.3, s at x = 1e-8 ... 1:", " ".join(f"{v:.3g}" for v in ss),
          "(it falls first: b <= 1/2 refused, D19)")


if __name__ == "__main__":
    main()
