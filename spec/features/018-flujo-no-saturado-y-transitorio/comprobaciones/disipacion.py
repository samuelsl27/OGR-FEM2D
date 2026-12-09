# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
VER-GW-17 and VER-GW-18: the dissipation of an excess pore pressure in a
column (cases 043 and 044, spec 018, D17).

**The equation.** In a saturated column with storage Ss = gamma_w mv (D4)
the total head obeys Ss dh/dt = d/dz (k dh/dz); the excess e = h - h_f over
the final steady head obeys the same with e = 0 on a drained face and
de/dz = 0 on an impermeable one. In a layer of uniform k and mv,
de/dt = cv d2e/dz2, cv = k / (mv gamma_w) (Terzaghi 1923; the equation and
the series of the ficha, through Lambe and Whitman 1979).

**One layer** (GW-17), drained at z = 0 (and, case 1, at z = 2H; by
symmetry the same as impermeable at z = H): e = sum_m c_m sin(M z/H)
exp(-M^2 cv t/H^2), M = pi (2m + 1)/2, c_m = (2/H) int_0^H e0 sin(M z/H) dz;
with e0 = u0 uniform, c_m = 2 u0 / M, the series of the ficha.

**Two layers** (GW-18; Pyrah 1996 is not at hand, so the solution is
derived here). Layer 1 on top (0 <= z <= h1, k1, mv1), layer 2 under it
(h1 <= z <= L, k2, mv2), drained at z = 0, impermeable at z = L, the same
cv in both (the case). Separation e = phi(z) exp(-lambda^2 cv t):
phi'' + lambda^2 phi = 0 in each layer, so

    phi = sin(lambda z)                      in layer 1 (e = 0 at the top)
    phi = A cos(lambda (L - z))              in layer 2 (e' = 0 at the base)

and at z = h1 the continuity of e and of the flux k de/dz:

    sin(lambda h1) = A cos(lambda h2),  k1 cos(lambda h1) = k2 A sin(lambda h2)

(h2 = L - h1), whence the eigenvalues: tan(lambda h1) tan(lambda h2) = k1/k2.
It is a Sturm-Liouville problem (k phi')' + lambda^2 (k/cv) phi = 0 with
weight w = k/cv = gamma_w mv: the eigenfunctions are orthogonal with that
weight, and c_n = int w e0 phi_n / int w phi_n^2.

**The check** (independent): a finite-volume solution, Crank-Nicolson in
time, of Ss de/dt = (k e')' with the harmonic mean of k on the faces, on a
fine grid; and, for one layer, the series of the ficha.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq


# ----------------------------------------------------------------- one layer
def terzaghi(z: float, t: float, cv: float, H: float, e0=None, terms: int = 400) -> float:
    """The excess at depth z (0 <= z <= H, drained at 0, impermeable at H) at
    time t, for an initial excess e0(z) (None: 1, uniform), relative to it."""
    out = 0.0
    for m in range(terms):
        M = math.pi * (2 * m + 1) / 2.0
        if e0 is None:
            c = 2.0 / M
        else:
            c = 2.0 / H * quad(lambda s: e0(s) * math.sin(M * s / H), 0.0, H, limit=200)[0]
        out += c * math.sin(M * z / H) * math.exp(-M * M * cv * t / (H * H))
    return out


# ---------------------------------------------------------------- two layers
class TwoLayers:
    """The column of two layers (the module's notes): ``top`` and
    ``bottom`` are (k, mv, thickness); gamma_w; the same cv in both."""

    def __init__(self, top, bottom, gamma_w: float = 1.0, n_modes: int = 200):
        (self.k1, self.mv1, self.h1), (self.k2, self.mv2, self.h2) = top, bottom
        self.gw = gamma_w
        self.L = self.h1 + self.h2
        self.cv = self.k1 / (self.mv1 * gamma_w)
        if abs(self.k2 / (self.mv2 * gamma_w) - self.cv) > 1e-12 * self.cv:
            raise ValueError("the same cv in both layers")
        self.lams = self._eigenvalues(n_modes)
        self.A = [self.k1 * math.cos(l * self.h1) / (self.k2 * math.sin(l * self.h2))
                  if abs(math.sin(l * self.h2)) > 1e-12
                  else math.sin(l * self.h1) / math.cos(l * self.h2) for l in self.lams]

    def _f(self, lam):
        # sin(l h1) k2 sin(l h2) - k1 cos(l h1) cos(l h2): zero at the eigenvalues,
        # without the poles of the tangents
        return (self.k2 * math.sin(lam * self.h1) * math.sin(lam * self.h2)
                - self.k1 * math.cos(lam * self.h1) * math.cos(lam * self.h2))

    def _eigenvalues(self, n):
        out, lam, step = [], 1e-9, math.pi / self.L / 400.0
        f0 = self._f(lam)
        while len(out) < n:
            lam1 = lam + step
            f1 = self._f(lam1)
            if f0 == 0.0 or f0 * f1 < 0.0:
                out.append(brentq(self._f, lam, lam1, xtol=1e-14))
            lam, f0 = lam1, f1
        return out

    def phi(self, j: int, z: float) -> float:
        lam = self.lams[j]
        if z <= self.h1:
            return math.sin(lam * z)
        return self.A[j] * math.cos(lam * (self.L - z))

    def weight(self, z: float) -> float:
        return self.gw * (self.mv1 if z <= self.h1 else self.mv2)

    def coefficients(self, e0=None):
        """c_j for the initial excess e0(z) (None: 1)."""
        e0 = (lambda z: 1.0) if e0 is None else e0
        out = []
        for j in range(len(self.lams)):
            num = den = 0.0
            for a, b in ((0.0, self.h1), (self.h1, self.L)):
                num += quad(lambda z: self.weight(z) * e0(z) * self.phi(j, z), a, b,
                            limit=400)[0]
                den += quad(lambda z: self.weight(z) * self.phi(j, z) ** 2, a, b, limit=400)[0]
            out.append(num / den)
        return out

    def excess(self, z: float, t: float, coefficients) -> float:
        return sum(c * self.phi(j, z) * math.exp(-self.lams[j] ** 2 * self.cv * t)
                   for j, c in enumerate(coefficients))


# ---------------------------------------------------------------- the check
def finite_volumes(layers, gamma_w: float, t_end: float, n: int = 2000, steps: int = 4000,
                   e0=None, drained_bottom: bool = False):
    """Crank-Nicolson finite volumes of Ss de/dt = (k e')' on [0, L] (the
    module's notes): cells of size L/n, e = 0 at z = 0 (and at L if
    ``drained_bottom``); ``layers`` (k, mv, thickness) from the top. The
    excess at the cell centres at t_end."""
    import scipy.sparse as sp
    import scipy.sparse.linalg as spl
    L = sum(th for _k, _mv, th in layers)
    dz = L / n
    zc = (np.arange(n) + 0.5) * dz
    bounds = np.cumsum([th for _k, _mv, th in layers])
    which = np.searchsorted(bounds, zc)
    k = np.array([layers[i][0] for i in which])
    ss = np.array([gamma_w * layers[i][1] for i in which])
    kf = 2.0 * k[:-1] * k[1:] / (k[:-1] + k[1:])           # harmonic, on the inner faces
    main = np.zeros(n)
    main[:-1] += kf / dz ** 2
    main[1:] += kf / dz ** 2
    main[0] += 2.0 * k[0] / dz ** 2                         # e = 0 half a cell above
    if drained_bottom:
        main[-1] += 2.0 * k[-1] / dz ** 2
    K = sp.diags([main, -kf / dz ** 2, -kf / dz ** 2], [0, 1, -1], format="csc")
    M = sp.diags(ss, 0, format="csc")
    dt = t_end / steps
    lhs = spl.factorized((M + 0.5 * dt * K).tocsc())
    rhs_m = (M - 0.5 * dt * K).tocsc()
    e = np.ones(n) if e0 is None else np.array([e0(z) for z in zc])
    for _ in range(steps):
        e = lhs(rhs_m @ e)
    return zc, e


def _check() -> None:
    # GW-17, case 2 (drained top, impermeable base, H = 1)
    cv = 1.0e-5 / (0.01 * 9.81)
    for t in (100.0, 1000.0, 2000.0):
        zc, e = finite_volumes([(1.0e-5, 0.01, 1.0)], 9.81, t, n=1000, steps=4000)
        worst = max(abs(e[i] - terzaghi(zc[i], t, cv, 1.0)) for i in range(0, 1000, 50))
        print(f"GW-17 case 2, t = {t:6.0f} s: series against finite volumes, at most {worst:.2e}")
    # GW-18, the three columns
    A, B = (1.0, 1.0, 0.5), (10.0, 10.0, 0.5)
    for name, top, bottom in (("1 (A)", (1.0, 1.0, 0.5), (1.0, 1.0, 0.5)),
                              ("2 (A over B)", A, B), ("3 (B over A)", B, A)):
        col = TwoLayers(top, bottom, 1.0, n_modes=120)
        c = col.coefficients()
        for t in (0.005, 0.1, 1.0):
            zc, e = finite_volumes([top, bottom], 1.0, t, n=1000, steps=4000)
            worst = max(abs(e[i] - col.excess(zc[i], t, c)) for i in range(0, 1000, 25))
            print(f"GW-18 case {name:12s} t = {t:6.3f}: eigenfunctions against finite volumes, "
                  f"at most {worst:.2e}; at the base {col.excess(1.0, t, c):.4f}")


if __name__ == "__main__":
    _check()
