# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The hollow cylinder of case 080, outside the program (spec 030, T0b).

1. The closed form of Timoshenko and Goodier, Theory of Elasticity, 2nd ed.,
   §135 (pp. 408-409 and 412-413): the long cylinder with w = 0 (plane strain),
   u of (c), sigma_r of (d), sigma_theta of (e), sigma_z of (f), with C1 and C2
   of p. 412 (sigma_r = 0 at r = a and r = b), for the steady temperature (n),
   T = T_i ln(b/r) / ln(b/a). Checked three ways: sigma_r and sigma_theta
   against Eq. (247) (which do not depend on the end condition, C3); sigma_z
   of (f) against (247) minus C3 of (h); and the equilibrium
   d sigma_r / dr + (sigma_r - sigma_theta) / r = 0, and sigma_r = 0 at both
   faces, by finite differences.
2. The element of one dimension with the rules of the engine: quadratic in r,
   the temperature by 3-point Gauss (the heat's 3 x 3 rule), the displacement
   by 2-point Gauss (the stress's 2 x 2 rule of the Q8), weight 2 pi r, the
   thermal strain interpolated at each point from the nodes' temperatures,
   sigma = D (eps - alpha T (1, 1, 1)) on (r, theta, z) with eps_z = 0. A row of
   Q8 with w = 0 on its top and bottom is this element (spec 030, plan): its
   error is the program's.

Run: python cilindro_hueco.py  (NumPy only); writes cilindro_hueco.txt.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

# the case (validacion/casos/080): Fig. 226 of the book has a/b = 0.3
A, B = 0.3, 1.0          # m
TI = 100.0               # C at r = a; 0 at r = b
E, NU, ALPHA = 1.0e6, 0.3, 1.0e-5      # kPa, -, 1/C
L = math.log(B / A)


def temperature(r):
    return TI * np.log(B / r) / L


def integral(r):
    """int_a^r T r dr, with int r ln(b/r) dr = r^2/2 ln(b/r) + r^2/4."""
    f = lambda x: 0.5 * x * x * np.log(B / x) + 0.25 * x * x
    return TI / L * (f(r) - f(A))


I_B = float(integral(B))
# p. 412: E C2/(1 + nu) and E C1/((1 + nu)(1 - 2 nu))
C2 = (1.0 + NU) / E * ALPHA * E / (1.0 - NU) * A * A / (B * B - A * A) * I_B
C1 = (1.0 + NU) * (1.0 - 2.0 * NU) / E * ALPHA * E / (1.0 - NU) / (B * B - A * A) * I_B


def exact(r):
    """(u, sigma_r, sigma_theta, sigma_z) of (c)-(f), tension positive (the book's)."""
    r = np.asarray(r, dtype=float)
    i = integral(r)
    u = (1.0 + NU) / (1.0 - NU) * ALPHA * i / r + C1 * r + C2 / r
    g = E / (1.0 + NU)
    s_r = -ALPHA * E / (1.0 - NU) * i / r ** 2 + g * (C1 / (1.0 - 2.0 * NU) - C2 / r ** 2)
    s_t = (ALPHA * E / (1.0 - NU) * i / r ** 2 - ALPHA * E * temperature(r) / (1.0 - NU)
           + g * (C1 / (1.0 - 2.0 * NU) + C2 / r ** 2))
    s_z = (-ALPHA * E * temperature(r) / (1.0 - NU)
           + 2.0 * NU * E * C1 / ((1.0 + NU) * (1.0 - 2.0 * NU)))
    return u, s_r, s_t, s_z


def book_247(r):
    """Eq. (247): sigma_r, sigma_theta, sigma_z of the cylinder with free ends."""
    r = np.asarray(r, dtype=float)
    k = ALPHA * E * TI / (2.0 * (1.0 - NU) * L)
    lb = np.log(B / r)
    q = A * A / (B * B - A * A)
    s_r = k * (-lb - q * (1.0 - B * B / r ** 2) * L)
    s_t = k * (1.0 - lb - q * (1.0 + B * B / r ** 2) * L)
    s_z = k * (1.0 - 2.0 * lb - 2.0 * q * L)
    return s_r, s_t, s_z


def c3() -> float:
    """C3 of (h): the uniform sigma_z that makes the axial force nought."""
    i_full = float(integral(B))   # int_a^b T r dr (the book's from 0 to b, with the hole from a)
    force = (-2.0 * math.pi * ALPHA * E / (1.0 - NU) * i_full
             + 2.0 * NU * E * C1 / ((1.0 + NU) * (1.0 - 2.0 * NU)) * math.pi * (B * B - A * A))
    return -force / (math.pi * (B * B - A * A))


# ------------------------------------------------------------ the 1-D element
G2 = ((-1.0 / math.sqrt(3.0), 1.0), (1.0 / math.sqrt(3.0), 1.0))
_S = math.sqrt(0.6)
G3 = ((-_S, 5.0 / 9.0), (0.0, 8.0 / 9.0), (_S, 5.0 / 9.0))


def shape(xi):
    return np.array([0.5 * xi * (xi - 1.0), 1.0 - xi * xi, 0.5 * xi * (xi + 1.0)]), \
        np.array([xi - 0.5, -2.0 * xi, xi + 0.5])


def solve(n: int):
    """The nodes (2n + 1), their temperature and displacement, and per point
    (r, sigma_r, sigma_theta, sigma_z)."""
    x = np.linspace(A, B, 2 * n + 1)
    conn = [(2 * e, 2 * e + 1, 2 * e + 2) for e in range(n)]
    # the heat: k = 1 (it cancels in the steady state)
    kk = np.zeros((2 * n + 1, 2 * n + 1))
    for c in conn:
        xe = x[list(c)]
        for xi, w in G3:
            nn, dn = shape(xi)
            j = dn @ xe
            r = nn @ xe
            b = dn / j
            kk[np.ix_(c, c)] += np.outer(b, b) * w * j * 2.0 * math.pi * r
    t = np.zeros(2 * n + 1)
    t[0], t[-1] = TI, 0.0
    free = np.arange(1, 2 * n)
    t[free] = np.linalg.solve(kk[np.ix_(free, free)], -kk[np.ix_(free, [0, 2 * n])] @ t[[0, 2 * n]])
    # the displacement: (r, theta, z), eps_z = 0
    lam, mu = E * NU / ((1 + NU) * (1 - 2 * NU)), E / (2 * (1 + NU))
    d = np.array([[lam + 2 * mu, lam, lam], [lam, lam + 2 * mu, lam], [lam, lam, lam + 2 * mu]])
    km = np.zeros((2 * n + 1, 2 * n + 1))
    f = np.zeros(2 * n + 1)
    pts = []
    for c in conn:
        xe = x[list(c)]
        for xi, w in G2:
            nn, dn = shape(xi)
            j = dn @ xe
            r = nn @ xe
            bm = np.vstack([dn / j, nn / r, np.zeros(3)])
            vol = w * j * 2.0 * math.pi * r
            km[np.ix_(c, c)] += bm.T @ d @ bm * vol
            eps0 = ALPHA * (nn @ t[list(c)]) * np.ones(3)
            f[list(c)] += bm.T @ d @ eps0 * vol
    u = np.linalg.solve(km, f)
    for c in conn:
        xe = x[list(c)]
        for xi, _w in G2:
            nn, dn = shape(xi)
            j = dn @ xe
            r = nn @ xe
            bm = np.vstack([dn / j, nn / r, np.zeros(3)])
            eps0 = ALPHA * (nn @ t[list(c)]) * np.ones(3)
            s = d @ (bm @ u[list(c)] - eps0)
            pts.append((r, s[0], s[1], s[2]))
    return x, t, u, np.array(pts)


def errors(n: int):
    x, t, u, pts = solve(n)
    ue, *_ = exact(x)
    _u, sr, st, sz = exact(pts[:, 0])
    scale_u = float(np.max(np.abs(ue)))
    scale_s = float(np.max(np.abs(exact(np.linspace(A, B, 2001))[2])))   # max |sigma_theta|
    return (float(np.max(np.abs(t - temperature(x)))),
            float(np.max(np.abs(u - ue))) / scale_u,
            float(np.max(np.abs(pts[:, 1] - sr))) / scale_s,
            float(np.max(np.abs(pts[:, 2] - st))) / scale_s,
            float(np.max(np.abs(pts[:, 3] - sz))) / scale_s, scale_u, scale_s)


def main() -> None:
    out = []
    say = out.append
    say("Case 080, the hollow cylinder (Timoshenko and Goodier, §135), outside the program")
    say(f"a = {A}, b = {B} m; T_i = {TI} C, 0 outside; E = {E:g} kPa, nu = {NU}, alpha = {ALPHA:g} /C")
    say(f"C1 = {C1:.12e}, C2 = {C2:.12e}")
    r = np.linspace(A, B, 701)
    u, s_r, s_t, s_z = exact(r)
    b_r, b_t, b_z = book_247(r)
    say("1. Checks of the closed form")
    say(f"   |sigma_r - (247)|max     = {np.max(np.abs(s_r - b_r)):.3e} kPa")
    say(f"   |sigma_theta - (247)|max = {np.max(np.abs(s_t - b_t)):.3e} kPa")
    say(f"   |sigma_z + C3 - (247)|max = {np.max(np.abs(s_z + c3() - b_z)):.3e} kPa (C3 = {c3():.6f})")
    h = 1e-6
    rr = np.linspace(A + 1e-3, B - 1e-3, 301)
    ds = (exact(rr + h)[1] - exact(rr - h)[1]) / (2 * h)
    _u, sr2, st2, _z = exact(rr)
    say(f"   equilibrium residual max = {np.max(np.abs(ds + (sr2 - st2) / rr)):.3e} kPa/m")
    say(f"   sigma_r(a), sigma_r(b)   = {exact(A)[1]:.3e}, {exact(B)[1]:.3e} kPa")
    # eps_theta = u / r must satisfy Hooke: eps_theta - alpha T = (s_t - nu (s_r + s_z)) / E
    hooke = u / r - ALPHA * temperature(r) - (s_t - NU * (s_r + s_z)) / E
    du = (exact(r + h)[0] - exact(r - h)[0]) / (2 * h)
    hooke_r = du - ALPHA * temperature(r) - (s_r - NU * (s_t + s_z)) / E
    hooke_z = -ALPHA * temperature(r) - (s_z - NU * (s_r + s_t)) / E
    say(f"   Hooke (239) residuals    = {np.max(np.abs(hooke)):.3e}, {np.max(np.abs(hooke_r)):.3e},"
        f" {np.max(np.abs(hooke_z)):.3e}")
    say(f"   values: u(a) = {exact(A)[0]:.9e} m, u(b) = {exact(B)[0]:.9e} m")
    say(f"           sigma_theta(a) = {exact(A)[2]:.6f}, sigma_theta(b) = {exact(B)[2]:.6f} kPa")
    say(f"           sigma_z(a) = {exact(A)[3]:.6f}, sigma_z(b) = {exact(B)[3]:.6f} kPa")
    say("2. The element of one dimension (quadratic; heat 3-point, stress 2-point Gauss)")
    say("   n   |T - exact|max C   u/max|u|     s_r/max|s_t|  s_t/max|s_t|  s_z/max|s_t|")
    for n in (4, 8, 16, 32):
        et, eu, er, eth, ez, su, ss = errors(n)
        say(f"   {n:<3} {et:.3e}        {eu:.3e}    {er:.3e}     {eth:.3e}     {ez:.3e}")
    say(f"   scales: max|u| = {su:.6e} m, max|sigma_theta| = {ss:.6f} kPa")
    text = "\n".join(out) + "\n"
    Path(__file__).with_suffix(".txt").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
