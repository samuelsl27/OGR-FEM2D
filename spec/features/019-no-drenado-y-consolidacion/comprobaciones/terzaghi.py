# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
VER-CON-01: the one-dimensional consolidation of a layer drained at the top
and impermeable at the base (case 048, spec 019, D17), and the oedometric
column of the identities of part A.

**The equations** (spec 019, D2; Zienkiewicz and Taylor 2000, §19.3, Eqs.
19.73 and 19.77, with alpha = 1): in a column with only vertical strain
eps (tension positive, z the depth) and the excess p (compression
positive), the total vertical stress is sigma = Eoed eps - p, Eoed =
E (1 - nu) / ((1 + nu)(1 - 2 nu)); the equilibrium with a load q on the
top (compression) gives Eoed eps - p = -q in the whole column; the
continuity with Darcy is (n/Kw) dp/dt + d eps/dt = (k/gamma_w) d2p/dz2.

* **The instant** (dt = 0, no flow): (n/Kw) p + eps = 0 and Eoed eps - p =
  -q give p0 = q / (1 + n Eoed / Kw): q with incompressible water (the
  oedometric B; the identity of part A, an identity of these equations, not
  Skempton's formula).
* **After**: eps = (p - q)/Eoed, so (n/Kw + 1/Eoed) dp/dt = (k/gamma_w)
  d2p/dz2: dp/dt = cv d2p/dz2 with cv = k / (gamma_w (1/Eoed + n/Kw)); with
  incompressible water cv = k Eoed / gamma_w (the ficha's 0.2744 m2/s).
  Drained at z = 0 (p = 0), impermeable at z = H (dp/dz = 0), p(z, 0) =
  p0: the series of Terzaghi (1923; the ficha's), p/p0 = sum_m (2/M)
  sin(M z/H) exp(-M^2 Tv), M = pi (2m + 1)/2, Tv = cv t / H^2; the degree
  of consolidation U = 1 - sum_m (2/M^2) exp(-M^2 Tv), the settlement of the
  top over its final value with incompressible water (the instant settles
  nothing then).

**The check** (independent of the series): a finite-difference solution,
Crank-Nicolson in time with a fine grid and fine steps (the first steps
very small, the jump of the start), of the same equation; U from the
integral of p (the settlement is int (q - p)/Eoed dz).

Run: ``python terzaghi.py`` prints the check and the values of the case.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

import numpy as np

#: the case (VER-CON-01): H, E, nu, k, gamma_w (D17; gamma_w is the
#: ficha's control value), the load of this program
H, E, NU, K, GAMMA_W, Q = 10.0, 200.0, 0.3, 0.01, 9.81, 1.0
#: the times of the ficha's isochrones (Tv)
TIMES = (1e-4, 1e-3, 1e-2, 1e-1, 1.0)


def oedometric(e: float, nu: float) -> float:
    """Eoed = E (1 - nu) / ((1 + nu)(1 - 2 nu))."""
    return e * (1.0 - nu) / ((1.0 + nu) * (1.0 - 2.0 * nu))


def cv(k: float = K, e: float = E, nu: float = NU, gamma_w: float = GAMMA_W,
       n: float = 0.0, kw: float | None = None) -> float:
    """The coefficient of consolidation, k / (gamma_w (1/Eoed + n/Kw))."""
    storage = 1.0 / oedometric(e, nu) + (n / kw if kw else 0.0)
    return k / (gamma_w * storage)


def instant(q: float, e: float, nu: float, n: float = 0.0, kw: float | None = None) -> float:
    """p0 = q / (1 + n Eoed / Kw); q with incompressible water."""
    return q / (1.0 + (n * oedometric(e, nu) / kw if kw else 0.0))


def _terms(tv: float, tol: float = 1e-16) -> int:
    """Enough terms of the series at Tv: exp(-M^2 Tv) below tol, and at
    least 2000 at the smallest times (the series converges slowly there)."""
    if tv <= 0.0:
        return 20000
    m = math.sqrt(-math.log(tol) / tv) / math.pi + 2
    return int(min(20000, max(50, m)))


def excess(z: float, tv: float, h: float = H) -> float:
    """p/p0 at depth z (from the drained top) and Tv."""
    s = 0.0
    for m in range(_terms(tv)):
        mm = math.pi * (2 * m + 1) / 2.0
        s += 2.0 / mm * math.sin(mm * z / h) * math.exp(-mm * mm * tv)
    return s


def degree(tv: float) -> float:
    """U at Tv."""
    s = 0.0
    for m in range(_terms(tv)):
        mm = math.pi * (2 * m + 1) / 2.0
        s += 2.0 / (mm * mm) * math.exp(-mm * mm * tv)
    return 1.0 - s


def finite_differences(times, n: int = 2000, h: float = H):
    """p/p0 on z = 0..h (n intervals) and U at ``times`` (Tv), by
    Crank-Nicolson with a geometric series of steps from 1e-10 in Tv, the
    drained top held at 0 and the base a mirror (dp/dz = 0)."""
    from scipy.sparse import diags, identity
    from scipy.sparse.linalg import splu
    dz = h / n
    z = np.linspace(0.0, h, n + 1)
    p = np.ones(n + 1)
    p[0] = 0.0
    # the operator d2/dz2 on the unknowns 1..n (n the base, with its mirror)
    main = -2.0 * np.ones(n)
    upper = np.ones(n - 1)
    lower = np.ones(n - 1)
    lower[-1] = 2.0                                 # the mirror at the base
    lap = diags([lower, main, upper], [-1, 0, 1], format="csc") / (dz / h) ** 2
    eye = identity(n, format="csc")
    out, t, dt = {}, 0.0, 1e-10
    cache = {}
    for target in sorted(times):
        while t < target - 1e-15:
            step = min(dt, target - t)
            key = round(step, 18)
            if key not in cache:
                a = splu((eye - 0.5 * step * lap).tocsc())
                cache = {key: (a, (eye + 0.5 * step * lap).tocsc())}
            a, b = cache[key]
            p[1:] = a.solve(b @ p[1:])
            t += step
            dt = min(dt * 1.02, 1e-3)
        u = 1.0 - np.trapezoid(p, z) / h
        out[target] = (z.copy(), p.copy(), u)
    return out


def check() -> list[str]:
    lines = []
    fd = finite_differences(TIMES)
    for tv in TIMES:
        z, p, u = fd[tv]
        series = np.array([excess(zz, tv) for zz in z])
        inner = slice(1, None)
        lines.append(f"Tv = {tv:g}: max |series - FD| = {np.abs(series - p)[inner].max():.2e}; "
                     f"U series {degree(tv):.6f}, FD {u:.6f}")
    return lines


if __name__ == "__main__":
    print(f"Eoed = {oedometric(E, NU):.4f} kPa, cv = {cv():.6f} m2/s (ficha 0.2744), "
          f"t = Tv x {H * H / cv():.3f} s")
    print(f"instant with Kw = 2.2e6, n = 0.5: p0/q = {instant(1.0, E, NU, 0.5, 2.2e6):.8f}")
    for line in check():
        print(line)
    for tv in TIMES:
        print(f"Tv = {tv:g}: U = {degree(tv):.6f}; p/q at z/H = 0.1, 0.5, 1: "
              + ", ".join(f"{excess(f * H, tv):.6f}" for f in (0.1, 0.5, 1.0)))
