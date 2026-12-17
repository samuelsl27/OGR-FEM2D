# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
VER-GW-23: the transient flow in a fully confined aquifer (case 045, spec
018, D17).

**The solution** (the ficha's, Ferris through Tao and Xi 2006): a saturated
aquifer, the head h0 everywhere at t = 0 and h0 + dH on x = 0 after it;
Ss dh/dt = k d2h/dx2 on the half line, D = k/Ss = k/(gamma_w mv) (D4):

    h(x, t) = h0 + dH erfc( x / sqrt(4 D t) )

the solution of the diffusion equation with a step on the boundary of a
semi-infinite domain. The aquifer of the case is 100 ft long: at 600 h,
erfc(100 ft / sqrt(4 D t)) is below 1e-3, so the right end (held at h0, or
impermeable) does not show at x <= 50 ft, where the ficha compares.

**The units of the ficha** (ft, h): k = 4 ft/h; mv = 0.1 without its unit;
with gamma_w = 62.4 lb/ft3 and mv in ft2/lb, D = 4 / (62.4 * 0.1) = 0.641
ft2/h, and h(50 ft, 600 h) = 0.35 ft in case 1, which is the 0.4 the ficha
reads in its figure. With gamma_w = 1 (D = 40 ft2/h) it would be 4.1 ft:
that reading is the one.

**The check** (independent): Crank-Nicolson finite differences on the
finite aquifer (h0 held at x = 100 ft), against the closed form.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

import numpy as np

FT = 0.3048                      # m
HOUR = 3600.0                    # s
LB_FT2 = 0.047880258980335835    # kPa
PCF = 0.15708746384624617        # kN/m3
K = 4.0 * FT / HOUR              # m/s
GAMMA_W = 62.4 * PCF             # kN/m3
MV = 0.1 / LB_FT2                # 1/kPa
D = K / (GAMMA_W * MV)           # m2/s
LENGTH, THICKNESS = 100.0 * FT, 5.0 * FT
DH = 5.0 * FT
TIMES_H = (1.0, 12.0, 24.0, 48.0, 72.0, 120.0, 240.0, 600.0)
#: (h0, the head on x = 0 after t = 0) of each case, m
CASES = {1: (0.0, 5.0 * FT), 2: (5.0 * FT, 10.0 * FT)}


def head(x: float, t: float, case: int) -> float:
    """h (m) at x (m) and t (s)."""
    h0, h1 = CASES[case]
    if t <= 0.0:
        return h0
    return h0 + (h1 - h0) * math.erfc(x / math.sqrt(4.0 * D * t))


def _check() -> None:
    import scipy.sparse as sp
    import scipy.sparse.linalg as spl
    n = 2000
    dx = LENGTH / n
    x = np.arange(1, n) * dx                             # inner nodes
    main = np.full(n - 1, 2.0 / dx ** 2)
    off = np.full(n - 2, -1.0 / dx ** 2)
    A = sp.diags([main, off, off], [0, 1, -1], format="csc") * D
    print(f"D = {D / FT ** 2 * HOUR:.4f} ft2/h; h(50 ft, 600 h), case 1: "
          f"{head(50 * FT, 600 * HOUR, 1) / FT:.3f} ft")
    for case in (1, 2):
        h0, h1 = CASES[case]
        u = np.full(n - 1, h0)
        t, worst = 0.0, 0.0
        for th in TIMES_H:
            span = th * HOUR - t
            steps = 400
            dt = span / steps
            I = sp.identity(n - 1, format="csc")
            solve = spl.factorized((I + 0.5 * dt * A).tocsc())
            rhs_m = (I - 0.5 * dt * A).tocsc()
            b = np.zeros(n - 1)
            b[0] = D * h1 / dx ** 2
            b[-1] = D * h0 / dx ** 2
            for _ in range(steps):
                u = solve(rhs_m @ u + dt * b)
            t = th * HOUR
            keep = x <= 50 * FT
            err = max(abs(u[i] - head(x[i], t, case)) for i in np.flatnonzero(keep)[::10])
            worst = max(worst, err / DH)
        print(f"case {case}: finite differences against erfc, at most {worst:.2e} of dH")


if __name__ == "__main__":
    _check()
