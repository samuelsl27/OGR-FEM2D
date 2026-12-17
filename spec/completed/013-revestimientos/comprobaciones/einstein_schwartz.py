# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The lined circular tunnel in an elastic medium, with the support installed
as the tunnel is opened ("excavation unloading"), for the case of VER-STR-07
(spec 013, D15).

Source: Schwartz, C. W. and Einstein, H. H. (1980). Improved Design of
Tunnel Supports: Volume 1 - Simplified Analysis for Ground-Structure
Interaction in Tunneling. Report UMTA-MA-06-0100-80-4, MIT for the U.S.
Department of Transportation. §2.2, Eqs. (2.1)-(2.2), p. 12 (the
compressibility and flexibility ratios, with the plane-strain support,
1 - nu_s^2); §2.4, Eqs. (2.4a)-(2.4h), pp. 24-25 (no slip). The paper the
case's card cites, Einstein and Schwartz (1979), is the same solution by the
same authors (its abstract: "revised formulation of the compressibility
ratio ... correct excavation unloading conditions").

P is the vertical field stress, K P the horizontal one, compression positive;
theta from the horizontal axis (Fig. 2.6); T the thrust, compression
positive. The sign of M: the source does not say which face a positive M
puts in tension (spec 013, D2 says how the case reads it).

Run: python einstein_schwartz.py  (prints the values of case 025)

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math


def ratios(E, nu, Es, nus, A, I, R):
    """C* and F*, Eqs. (2.1) and (2.2)."""
    c = E * R * (1 - nus ** 2) / (Es * A * (1 - nu ** 2))
    f = E * R ** 3 * (1 - nus ** 2) / (Es * I * (1 - nu ** 2))
    return c, f


def no_slip(c, f, nu):
    """a0*, b^, b2*, a2*, Eqs. (2.4e)-(2.4h)."""
    a0 = c * f * (1 - nu) / (c + f + c * f * (1 - nu))
    bh = ((6 + f) * c * (1 - nu) + 2 * f * nu) / (3 * f + 3 * c + 2 * c * f * (1 - nu))
    b2 = c * (1 - nu) / (2 * (c * (1 - nu) + 4 * nu - 6 * bh - 3 * bh * c * (1 - nu)))
    a2 = bh * b2
    return a0, bh, b2, a2


def thrust_moment(theta, P, K, R, a0, a2, b2):
    """T and M, Eqs. (2.4a) and (2.4b)."""
    t = P * R * (0.5 * (1 + K) * (1 - a0) + 0.5 * (1 - K) * (1 + 2 * a2) * math.cos(2 * theta))
    m = P * R ** 2 * 0.25 * (1 - K) * (1 - 2 * a2 + 2 * b2) * math.cos(2 * theta)
    return t, m


# The data of VER-STR-07 (MPa, m; per metre of tunnel)
CASE = dict(E=6000.0, nu=0.2, Es=20000.0, nus=0.2, t=0.5, R=2.5, P=15.0, K=2.0)

if __name__ == "__main__":
    d = CASE
    A, I = d["t"], d["t"] ** 3 / 12.0
    c, f = ratios(d["E"], d["nu"], d["Es"], d["nus"], A, I, d["R"])
    a0, bh, b2, a2 = no_slip(c, f, d["nu"])
    print(f"C* = {c:.10g}  F* = {f:.10g}")
    print(f"a0* = {a0:.10g}  b^ = {bh:.10g}  b2* = {b2:.10g}  a2* = {a2:.10g}")
    for deg in (0, 15, 30, 45, 60, 75, 90):
        t, m = thrust_moment(math.radians(deg), d["P"], d["K"], d["R"], a0, a2, b2)
        print(f"theta = {deg:2d}  T = {t:.8f} MN  M = {m:+.8f} MN m")
