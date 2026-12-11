# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
VER-CON-02: the layer of Mandel, compressed between rigid smooth plates
and drained at its two ends (case 049, spec 019, D17). Mandel (1953) is not
at hand: the solution is derived here from the equations of Biot as spec
019 writes them (D2; Zienkiewicz and Taylor 2000, §19.3, with alpha = 1 and
incompressible water and grains, D7), and checked against an independent
finite-difference solution of the same reduced equations.

**The reduction.** Plane strain, x across the layer (-a <= x <= a, drained
and free at x = +-a), z through it; tension positive, p compression
positive, sigma = sigma' - p m. The plates are rigid and smooth: the
vertical strain eps_z(t) is the same everywhere and there is no shear;
then u_x depends on x only, and so do eps_x and p. With lambda and G of the
skeleton and M' = lambda + 2G:

* horizontal equilibrium: d sigma_x / dx = 0 and sigma_x = 0 at x = a, so
  M' eps_x + lambda eps_z = p;                                         (1)
* continuity (incompressible): d(eps_x + eps_z)/dt = kappa d2p/dx2,
  kappa = k / gamma_w; with (1), eps_x + eps_z = p/M' + (2G/M') eps_z, so
  dp/dt = c d2p/dx2 - 2G d eps_z/dt, c = kappa M';                      (2)
* vertical equilibrium of the plate with the force 2 F = 2 q a:
  int_0^a sigma_z dx = -q a, sigma_z = lambda eps_x + M' eps_z - p =
  -(2G/M') p + ((M'^2 - lambda^2)/M') eps_z, so
  eps_z = (-q a + (2G/M') int_0^a p dx) M' / (a (M'^2 - lambda^2)).    (3)

At t = 0+ (no flow) eps_x + eps_z = 0 everywhere, p uniform p0, eps_z0 =
-p0/(2G), and (3) gives p0 = q/2 (M'^2 - lambda^2 = 4 G (lambda + G)): the
q B (1 + nu_u)/3 of the ficha with B = 1 and nu_u = 1/2.

**The series** (separation of variables in (2)-(3) with p(a) = 0 and
dp/dx(0) = 0): p/q = sum_i sin(a_i) / (a_i - sin(a_i) cos(a_i))
(cos(a_i x/a) - cos(a_i)) exp(-a_i^2 c t / a^2), with tan(a_i) = K a_i,
K = (lambda + 2G) / (2 G) ... written with nu: K = 2 (1 - nu)/(1 - 2 nu)
(the (1 - nu)/(nu_u - nu) of the classical form with nu_u = 1/2). It is
checked here, not taken: against the finite differences of (2)-(3), and at
t = 0+ the sum is 1/2. (Written first with a factor 2 in each term, as it
came from memory; the check gave p0 = q, not the q/2 of (3), and the
finite differences settled it: the factor is 1.)

**The check**: (2) on x = 0..a with n intervals, p(a) = 0 and the mirror at
x = 0, implicit in time (Crank-Nicolson) together with (3) (a rank-one
coupling, the integral by the trapezoids, solved by Sherman-Morrison), from
p0 = q/2.

Run: ``python mandel.py``.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

import numpy as np
from scipy.optimize import brentq

#: the case (VER-CON-02): a, E, nu, k, gamma_w; q of this program
A, E, NU, K, GAMMA_W, Q = 1.25, 200.0, 0.3, 1e-4, 9.81, 1.0
#: the ficha's times, Tv = c t / (3 a^2) (its definition)
TV = (1e-4, 1e-3, 1e-2, 1e-1, 1.0)


def lame(e: float = E, nu: float = NU) -> tuple[float, float]:
    g = e / (2.0 * (1.0 + nu))
    lam = e * nu / ((1.0 + nu) * (1.0 - 2.0 * nu))
    return lam, g


def consolidation(k: float = K, e: float = E, nu: float = NU, gamma_w: float = GAMMA_W) -> float:
    """c = k (lambda + 2G) / gamma_w."""
    lam, g = lame(e, nu)
    return k * (lam + 2.0 * g) / gamma_w


def time_of(tv: float) -> float:
    """t (s) of the ficha's Tv = c t / (3 a^2)."""
    return tv * 3.0 * A * A / consolidation()


def roots(n: int, nu: float = NU) -> list[float]:
    """The first n roots of tan(a) = K a, K = 2 (1 - nu)/(1 - 2 nu) > 1: one
    in each ((i - 1) pi, (i - 1) pi + pi/2)."""
    kk = 2.0 * (1.0 - nu) / (1.0 - 2.0 * nu)
    out = []
    for i in range(n):
        lo, hi = i * math.pi + 1e-12, i * math.pi + 0.5 * math.pi - 1e-12
        out.append(brentq(lambda x: math.sin(x) - kk * x * math.cos(x), lo, hi, xtol=1e-15))
    return out


_ROOTS = roots(4000)


def pressure(x: float, t: float, a: float = A, c: float | None = None) -> float:
    """p/q at x (0 <= x <= a) and t (s); at t = 0, the limit t -> 0+."""
    c = consolidation() if c is None else c
    ai = np.asarray(_ROOTS)
    decay = np.exp(-ai * ai * c * t / (a * a))
    if t > 0.0:
        keep = decay >= 1e-17
        ai, decay = ai[keep], decay[keep]
    coef = np.sin(ai) / (ai - np.sin(ai) * np.cos(ai)) * decay
    xs = np.atleast_1d(np.asarray(x, dtype=float))
    out = (np.cos(np.outer(xs, ai) / a) - np.cos(ai)) @ coef
    return float(out[0]) if np.ndim(x) == 0 else out


def finite_differences(times, n: int = 800, a: float = A):
    """p/q on x = 0..a at ``times`` (s), and eps_z, by Crank-Nicolson of
    (2) with (3) (the module's notes)."""
    lam, g = lame()
    mp = lam + 2.0 * g
    c = consolidation()
    dx = a / n
    x = np.linspace(0.0, a, n + 1)
    # trapezoid weights of int_0^a p dx on the unknowns 0..n-1 (p_n = 0)
    w = np.full(n, dx)
    w[0] = 0.5 * dx
    from scipy.sparse import diags, identity
    from scipy.sparse.linalg import splu
    gain = mp / (a * (mp * mp - lam * lam))        # eps_z = gain (-q a + (2G/M') w.p)
    upper = np.ones(n - 1)
    upper[0] = 2.0                                  # the mirror at x = 0
    lap = diags([np.ones(n - 1), -2.0 * np.ones(n), upper], [-1, 0, 1],
                format="csc") * (c / (dx * dx))
    # (p1 - p0)/dt = (lap p1 + lap p0)/2 - 2G (e1 - e0)/dt, e = gain (-q a + s w.p):
    # the coupling is the rank-one ones w^T, solved by Sherman-Morrison
    s = 2.0 * g / mp
    beta = 2.0 * g * gain * s                       # 2G de/dp = beta w^T
    ones = np.ones(n)
    eye = identity(n, format="csc")
    p = np.full(n, 0.5 * Q)
    out, t, dt = {}, 0.0, 1e-6
    cache: dict = {}
    for target in sorted(times):
        while t < target - 1e-12:
            step = min(dt, target - t)
            key = round(step, 15)
            if key not in cache:
                lu = splu((eye / step - 0.5 * lap).tocsc())
                y = lu.solve(ones * beta / step)
                cache = {key: (lu, y, 1.0 + float(w @ y))}
            lu, y, den = cache[key]
            rhs = p / step + 0.5 * (lap @ p) + ones * (beta / step) * float(w @ p)
            z = lu.solve(rhs)
            p = z - y * float(w @ z) / den
            t += step
            dt = min(dt * 1.05, 0.5)
        ez = gain * (-Q * a + s * float(w @ p))
        out[target] = (x.copy(), np.append(p, 0.0) / Q, ez)
    return out


def check() -> list[str]:
    lines = [f"t = 0+: series at x/a = 0, 0.5, 0.9: "
             + ", ".join(f"{pressure(f * A, 0.0):.8f}" for f in (0.0, 0.5, 0.9))]
    times = [time_of(tv) for tv in TV]
    fd = finite_differences(times)
    for tv, t in zip(TV, times):
        x, p, _ez = fd[t]
        series = pressure(x, t)
        lines.append(f"Tv = {tv:g} (t = {t:.4g} s): max |series - FD| = "
                     f"{np.abs(series - p).max():.2e}; p/q at the centre {series[0]:.6f}")
    return lines


if __name__ == "__main__":
    lam, g = lame()
    print(f"lambda = {lam:.4f}, G = {g:.4f}, c = {consolidation():.6g} m2/s (ficha 0.002744), "
          f"3 a^2 / c = {3 * A * A / consolidation():.2f} s")
    print(f"first roots: {', '.join(f'{r:.8f}' for r in _ROOTS[:4])}")
    for line in check():
        print(line)
