# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The closed forms of the dynamic cases (spec 028; validacion/casos/070 to 074),
without the program. Not a test file: the runner only collects test_*.py.

Sources: Jaeger, J. C., Cook, N. G. W. and Zimmerman, R. W. (2007).
*Fundamentals of Rock Mechanics*, 4th ed.: the wave equation of the bar and its
general solution f(x - ct) + g(x + ct), §11.2, Eqs. (11.3)-(11.9), pp. 322-324;
the reflection at a fixed end (R = -1) and at a free one (R = 1), Eq. (11.19),
p. 326; the velocities of the two waves, Eqs. (11.55) and (11.58), pp. 333-334;
the spherical cavity with a sudden pressure, Eqs. (11.142)-(11.144), pp.
350-351. With them:

* ``column_top``: a column at rest, its base fixed, whose weight acts at once.
  u_tt = c^2 u_xx - g. Until the wave of the base arrives (t < L/c) the top
  falls free, -g t^2/2; the solution has the period 4 L/c and is symmetric
  about 2 L/c, where it is at its lowest, -g (L/c)^2 (twice the static one);
* ``bar``: every point with the velocity v0 at t = 0, the end x = 0 fixed, the
  other free. By the images of the initial velocity (odd about the fixed end,
  even about the free one), Eq. (11.11): u = (1/2c) int V;
* ``shear``: a base that moves U at once; the front travels at c_T, returns
  inverted from a fixed top, and does not return from an absorbing one;
* ``oscillator``: m u'' + c u' + k u = P sin(w t) from rest (checked against a
  numerical integration in spec/completed/028-dinamico/comprobaciones).
"""
from __future__ import annotations

import math

import numpy as np

GRAVITY = 9.81

COLUMN = dict(L=10.0, E=50000.0, gamma=20.0, g=GRAVITY, rho=20.0 / GRAVITY)
COLUMN["c"] = math.sqrt(COLUMN["E"] / COLUMN["rho"])
BAR = dict(L=10.5, h=0.5, E=10000.0, gamma=9.81, rho=1.0, v0=1.0, x=0.5, c=100.0)
SHEAR = dict(L=20.0, E=20000.0, nu=0.25, gamma=20.0, rho=20.0 / GRAVITY, U=0.01)
SHEAR["G"] = SHEAR["E"] / (2 * (1 + SHEAR["nu"]))
SHEAR["c"] = math.sqrt(SHEAR["G"] / SHEAR["rho"])
OSC = dict(M=0.25, K=200.0, P=20.0, w=2 * math.pi * 10.0, xi=0.1)
BLAST = dict(E=2.4975e7, nu=0.25, gamma=16.75, rho=16.75 / GRAVITY, p0=1.0, r0=10.0,
             points=(20.51, 34.24, 48.67), end=0.04)
BLAST["G"] = BLAST["E"] / (2 * (1 + BLAST["nu"]))
BLAST["lam"] = 2 * BLAST["G"] * BLAST["nu"] / (1 - 2 * BLAST["nu"])
BLAST["cL"] = math.sqrt((BLAST["lam"] + 2 * BLAST["G"]) / BLAST["rho"])
BLAST["cT"] = math.sqrt(BLAST["G"] / BLAST["rho"])


def column_top(t: float, d=COLUMN) -> float:
    """The displacement of the top of the column (up positive)."""
    a = d["L"] / d["c"]
    s = math.fmod(t, 4 * a)
    s = min(s, 4 * a - s)                      # symmetric about 2 L/c
    if s <= a:
        return -0.5 * d["g"] * s * s
    return -d["g"] * a * a + 0.5 * d["g"] * (2 * a - s) ** 2


def column_bottom_time(d=COLUMN) -> float:
    return 2 * d["L"] / d["c"]


def _images(s: float, length: float, v0: float) -> float:
    """int_0^s V of the initial velocity v0 continued odd about 0 and even
    about L: period 4 L, +v0 on (0, 2 L), -v0 on (2 L, 4 L)."""
    r = math.fmod(abs(s), 4 * length)
    return v0 * (r if r <= 2 * length else 4 * length - r)


def bar(x: float, t: float, d=BAR) -> float:
    """u(x, t), x from the fixed end (Eq. 11.11 with the images)."""
    c, length = d["c"], d["L"]
    return (_images(x + c * t, length, d["v0"]) - _images(x - c * t, length, d["v0"])) / (2 * c)


def shear(x: float, t: float, kind: str, d=SHEAR) -> float:
    """The displacement at x from the base: the step and its reflections."""
    c, length = d["c"], d["L"]
    if kind == "absorbing":
        return d["U"] if t > x / c else 0.0
    s = math.fmod(t, 2 * length / c)
    return d["U"] if x / c < s < (2 * length - x) / c else 0.0


def oscillator(t: float, xi: float, d=OSC) -> float:
    """From rest: the steady part plus the free one that starts at rest."""
    wn = math.sqrt(d["K"] / d["M"])
    b = d["w"] / wn
    den = (1 - b * b) ** 2 + (2 * xi * b) ** 2
    ust = d["P"] / d["K"]
    s, c = ust * (1 - b * b) / den, -ust * 2 * xi * b / den      # s sin wt + c cos wt
    wd = wn * math.sqrt(1 - xi * xi)
    a0 = -c
    b0 = (xi * wn * a0 - s * d["w"]) / wd
    return (s * math.sin(d["w"] * t) + c * math.cos(d["w"] * t)
            + math.exp(-xi * wn * t) * (a0 * math.cos(wd * t) + b0 * math.sin(wd * t)))


def blast(r: float, t: float, d=BLAST) -> float:
    """The outward displacement of Eq. (11.144) (its sign changed: the book
    takes displacements inwards positive)."""
    s = t - (r - d["r0"]) / d["cL"]
    if s <= 0.0:
        return 0.0
    zeta = 2 * d["cT"] ** 2 / (d["r0"] * d["cL"])
    w = 2 * d["cT"] * math.sqrt(d["cL"] ** 2 - d["cT"] ** 2) / (d["r0"] * d["cL"])
    return (d["r0"] ** 3 * d["p0"] / (4 * d["G"] * r * r)
            * (1 + ((2 * r / d["r0"] - 1) * zeta / w * math.sin(w * s) - math.cos(w * s))
               * math.exp(-zeta * s)))


# ------------------------------------------------ what is read from a history
def period_of_minima(t, u, d=COLUMN) -> float:
    """The period of the column: the time between its first and its last
    minimum over the cycles between them, each from the parabola through the
    lowest sample and its two neighbours."""
    cycle = 4 * d["L"] / d["c"]
    times = []
    for k in range(int((t[-1] + cycle / 4) / cycle)):
        inside = np.flatnonzero((t > k * cycle) & (t < (k + 1) * cycle))
        i = int(inside[np.argmin(u[inside])])
        if 0 < i < len(t) - 1:
            a, b, c = u[i - 1], u[i], u[i + 1]
            times.append(t[i] + 0.5 * (t[1] - t[0]) * (a - c) / (a - 2 * b + c))
    return float((times[-1] - times[0]) / (len(times) - 1))


def plateau(t, u, d=BAR) -> float:
    """The mean of the first plateau at x: from 2 x/c to (2 L - 2 x)/c."""
    inside = (t >= 2 * d["x"] / d["c"]) & (t <= 2 * (d["L"] - d["x"]) / d["c"])
    return float(u[inside].mean())


def crossings(t, u, level=0.0):
    out = []
    for i in range(1, len(t)):
        a, b = u[i - 1] - level, u[i] - level
        if a * b < 0.0:
            out.append(t[i - 1] + (t[i] - t[i - 1]) * a / (a - b))
    return out


def bar_period(t, u, d=BAR) -> float:
    """Twice the mean time between the changes of sign at half a period."""
    half = 2 * d["L"] / d["c"]
    times = crossings(t, u)
    kept = [min(times, key=lambda x: abs(x - k * half))
            for k in range(1, int(t[-1] / half) + 1) if times]
    return float(2 * (kept[-1] - kept[0]) / (len(kept) - 1))


def shear_levels(t, u, kind, d=SHEAR) -> dict:
    """Of the point at mid height: when it first passes U/2, and the mean
    between two fronts, leaving out a quarter of the way from each."""
    a = d["L"] / 2 / d["c"]                     # the arrival
    up = crossings(t, u, d["U"] / 2)
    out = {"arrival": up[0] / a if up else math.nan}

    def mean(t0, t1):
        inside = (t >= t0 + 0.25 * (t1 - t0)) & (t <= t1 - 0.25 * (t1 - t0))
        return float(u[inside].mean() / d["U"])
    out["first"] = mean(a, 3 * a)
    out["second"] = mean(3 * a, 5 * a)
    if t[-1] >= 6.5 * a:
        out["third"] = mean(5 * a, 7 * a) if t[-1] >= 7 * a else mean(5 * a, t[-1])
    return out
