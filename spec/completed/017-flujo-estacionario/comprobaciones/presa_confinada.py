# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The exact solution of case 038 (VER-GW-03, confined flow under the base of a
dam, spec 017, T0b): the total head h(x, y) and the discharge, by conformal
mapping, and a finite-difference check of them.

THE PROBLEM. Laplace's equation for h in the rectangle 0 <= x <= L,
-D <= y <= 0 (homogeneous and isotropic soil; Darcy and continuity), with
h = H on the ground upstream (0 <= x <= xB, y = 0), h = 0 on the ground
downstream (xC <= x <= L, y = 0), and no flow across the base of the dam
(xB < x < xC, y = 0), the two sides and the bottom. L = 40, D = 10, xB = 8,
xC = 20 m and H = 5 m (the case's card).

THE SOLUTION. Laplace's equation and the two kinds of condition (h given;
dh/dn = 0) are kept by a conformal map, so h is the real part of an analytic
function W = h + i psi/k (psi the stream function) on any domain the
rectangle is mapped onto. Two maps:

1. The rectangle onto the upper half plane: zeta = sn(t, k), with
   t = (x - L/2) K / (L/2) + i (-y) K / (L/2) and the modulus k such that
   K'(k)/K(k) = D/(L/2). sn maps the rectangle -K <= Re t <= K,
   0 <= Im t <= K' conformally onto the upper half plane (DLMF §22.18(ii),
   https://dlmf.nist.gov/22.18; Abramowitz and Stegun 1964, 16.x): the ground
   (y = 0) goes onto -1 <= zeta <= 1, its ends A (x = 0) to -1 and D (x = L)
   to +1, the sides onto 1 <= |zeta| <= 1/k, the bottom onto |zeta| >= 1/k.
   sn of a complex argument by the addition formula (DLMF 22.8.1 with
   Jacobi's imaginary transformation, 22.6.1; A&S 16.21.1-16.21.4).
2. In the half plane, h = H on [-1, b] (b the image of B), dh/dn = 0 on
   [b, c] (c the image of C, 0 by symmetry of the choice of t), h = 0 on
   [c, 1], dh/dn = 0 outside [-1, 1]: four changes of condition on the real
   axis. The Moebius map T with T(b) = -1, T(c) = 1, T(1) = 1/kappa (which
   then sends -1 to -1/kappa, the cross-ratio fixing kappa) puts them on the
   corners of sn(., kappa), and w = F(T(zeta), kappa) = the incomplete
   elliptic integral of the first kind, the inverse of sn (DLMF 19.2.4 and
   22.15.11), maps the half plane onto the rectangle -K(kappa) <= Re w <=
   K(kappa), 0 <= Im w <= K'(kappa): the two stretches of given head onto
   its two vertical sides, the two of no flow onto the horizontal ones. So

       h = H/2 (1 - Re w / K(kappa)),
       Q / k = H K'(kappa) / (2 K(kappa))   (per metre out of the plane),

   the discharge being the jump of the stream function across the
   rectangle, k H/(2K) times its height K'.

The elliptic integral of a complex argument is integrated along the segment
from 0 to w, each factor of sqrt((1 - s^2)(1 - kappa^2 s^2)) with its
principal branch (continuous in the open upper half plane).

THE CHECK (run as a script): a five-point finite-difference solution on a
grid of 1/16 m (no-flow sides by reflection) agrees with the closed form to
0.1 % of H; its error is that of the grid at the two points where the
condition changes (B and C), where the gradient is singular.

Run: python presa_confinada.py

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import warnings

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.special import ellipj, ellipk

L, D, XB, XC, H = 40.0, 10.0, 8.0, 20.0, 5.0


class ConfinedDam:
    """The closed form of the head under the dam (the module's notes)."""

    def __init__(self, length=L, depth=D, xb=XB, xc=XC, head=H):
        self.length, self.depth, self.xb, self.xc, self.head = length, depth, xb, xc, head
        half = length / 2.0
        self.m = brentq(lambda m: ellipk(1.0 - m) / ellipk(m) - depth / half, 1e-14, 1 - 1e-14)
        self.K = ellipk(self.m)
        self.scale = self.K / half
        b = self.zeta(xb, 0.0).real
        c = self.zeta(xc, 0.0).real
        target = _cross_ratio(b, c, 1.0, -1.0)
        self.kappa = brentq(lambda q: _cross_ratio(-1.0, 1.0, 1.0 / q, -1.0 / q) - target,
                            1e-12, 1.0 - 1e-12)
        rows = [[z, 1.0, -w * z] for z, w in ((b, -1.0), (c, 1.0), (1.0, 1.0 / self.kappa))]
        self.a, self.b, self.c = np.linalg.solve(np.array(rows), np.array([-1.0, 1.0,
                                                                           1.0 / self.kappa]))
        assert abs(self.moebius(-1.0) + 1.0 / self.kappa) < 1e-9
        self.Kk = ellipk(self.kappa ** 2)
        self.Kpk = ellipk(1.0 - self.kappa ** 2)

    def zeta(self, x: float, y: float) -> complex:
        """sn(t, k) of the point (the map onto the half plane)."""
        u, v = (x - self.length / 2.0) * self.scale, -y * self.scale
        s, c, d, _ = ellipj(u, self.m)
        s1, c1, d1, _ = ellipj(v, 1.0 - self.m)
        den = c1 ** 2 + self.m * s ** 2 * s1 ** 2
        return complex(s * d1, c * d * s1 * c1) / den

    def moebius(self, z):
        return (self.a * z + self.b) / (self.c * z + 1.0)

    def _F(self, w: complex) -> complex:
        k = self.kappa

        def f(s):
            t = s * w
            return w / (np.sqrt(1 - t) * np.sqrt(1 + t) * np.sqrt(1 - k * t) * np.sqrt(1 + k * t))

        # a point a hair inside the boundary leaves the integrand nearly
        # singular at the end of the path: quad says so, and the check of
        # the module (finite differences) is what vouches for those points
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            re = quad(lambda s: f(s).real, 0.0, 1.0, limit=500, epsabs=1e-13, epsrel=1e-12)[0]
            im = quad(lambda s: f(s).imag, 0.0, 1.0, limit=500, epsabs=1e-13, epsrel=1e-12)[0]
        return complex(re, im)

    def h(self, x: float, y: float) -> float:
        """The total head at (x, y), inside or on the rectangle. A point on
        its boundary is taken a hair inside (the map is continuous there)."""
        hair = 1e-9 * self.length
        x = min(max(x, hair), self.length - hair)
        y = min(max(y, -self.depth + hair), -hair)
        w = self._F(self.moebius(self.zeta(x, y)))
        return self.head / 2.0 * (1.0 - w.real / self.Kk)

    def discharge_over_k(self) -> float:
        """Q/k per metre out of the plane, m2 per (m/s)/(m/s): Q = k * this."""
        return self.head * self.Kpk / (2.0 * self.Kk)


def _cross_ratio(a, b, c, d):
    return ((a - c) * (b - d)) / ((a - d) * (b - c))


def line_1_1(dam: ConfinedDam | None = None, step: float = 2.0) -> list[tuple[float, float]]:
    """(x, h) on the horizontal 1-1, 4 m below the base of the dam."""
    dam = dam or ConfinedDam()
    return [(float(x), dam.h(float(x), -4.0)) for x in np.arange(0.0, L + 1e-9, step)]


def line_2_2(dam: ConfinedDam | None = None, step: float = 1.0) -> list[tuple[float, float]]:
    """(depth, h) on the vertical 2-2 through the downstream toe, x = 20 m."""
    dam = dam or ConfinedDam()
    return [(float(d), dam.h(XC, -float(d))) for d in np.arange(0.0, D + 1e-9, step)]


def finite_differences(n: int = 16):
    """The head on a grid of 1/n m by five-point differences."""
    import scipy.sparse as sp
    import scipy.sparse.linalg as spl
    nx, ny, dx = int(L * n) + 1, int(D * n) + 1, 1.0 / n

    def idx(i, j):
        return j * nx + i

    rows, cols, vals = [], [], []
    rhs = np.zeros(nx * ny)
    for j in range(ny):
        for i in range(nx):
            r, x = idx(i, j), i * dx
            if j == 0 and (x <= XB + 1e-12 or x >= XC - 1e-12):
                rows.append(r)
                cols.append(r)
                vals.append(1.0)
                rhs[r] = H if x <= XB + 1e-12 else 0.0
                continue
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ii, jj = i + di, j + dj
                ii = 1 if ii < 0 else (nx - 2 if ii >= nx else ii)
                jj = 1 if jj < 0 else (ny - 2 if jj >= ny else jj)
                rows.append(r)
                cols.append(idx(ii, jj))
                vals.append(1.0)
            rows.append(r)
            cols.append(r)
            vals.append(-4.0)
    a = sp.csr_matrix((vals, (rows, cols)), shape=(nx * ny, nx * ny))
    h = spl.spsolve(a.tocsc(), rhs)
    return lambda x, y: float(h[idx(int(round(x * n)), int(round(-y * n)))])


if __name__ == "__main__":
    dam = ConfinedDam()
    print(f"k^2 = {dam.m:.12g}, kappa = {dam.kappa:.12g}")
    print(f"Q/k = {dam.discharge_over_k():.9f} m")
    print("line 1-1 (y = -4):")
    for x, h in line_1_1(dam):
        print(f"  x = {x:5.1f}  h = {h:.6f}")
    print("line 2-2 (x = 20):")
    for d, h in line_2_2(dam):
        print(f"  depth = {d:4.1f}  h = {h:.6f}")
    fd = finite_differences()
    worst = 0.0
    for x, y in [(x, -4.0) for x in range(0, 41, 2)] + [(20.0, -d) for d in range(0, 11)]:
        worst = max(worst, abs(fd(x, y) - dam.h(x, y)))
    print(f"finite differences (1/16 m): largest difference {worst:.5f} m "
          f"({100 * worst / H:.3f} % of H)")
