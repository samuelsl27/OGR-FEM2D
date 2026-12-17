# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The lined circular tunnel of VER-STR-07 with FULL SLIP between the ground
and the support (case 035, spec 016, T0b), next to the no-slip solution of
case 025.

Source: Schwartz, C. W. and Einstein, H. H. (1980). Improved Design of
Tunnel Supports: Volume 1 - Simplified Analysis for Ground-Structure
Interaction in Tunneling. Report UMTA-MA-06-0100-80-4. §2.4, Eqs.
(2.3a)-(2.3f), pp. 23-24 (PDF 39-40), read on the page (full slip); C* and
F*, Eqs. (2.1) and (2.2), and the no-slip (2.4), through the module of spec
013 (spec/completed/013-revestimientos/comprobaciones/einstein_schwartz.py).

P the vertical field stress, K P the horizontal one, compression positive;
theta from the horizontal axis; T the thrust, compression positive; M with
the sign of the source (spec 013, D2 reads which face it puts in tension).

Run: python einstein_schwartz_deslizamiento.py

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import importlib.util
import math
from pathlib import Path

_SRC = Path(__file__).resolve().parents[2] / "013-revestimientos" / "comprobaciones" / "einstein_schwartz.py"
_spec = importlib.util.spec_from_file_location("einstein_schwartz_013", _SRC)
es = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(es)

CASE = es.CASE


def full_slip(c, f, nu):
    """a0* and a2*, Eqs. (2.3e) and (2.3f)."""
    a0 = c * f * (1 - nu) / (c + f + c * f * (1 - nu))
    a2 = (f + 6) * (1 - nu) / (2 * f * (1 - nu) + 6 * (5 - 6 * nu))
    return a0, a2


def thrust_moment_slip(theta, P, K, R, a0, a2):
    """T and M, Eqs. (2.3a) and (2.3b)."""
    t = P * R * (0.5 * (1 + K) * (1 - a0) + 0.5 * (1 - K) * (1 - 2 * a2) * math.cos(2 * theta))
    m = P * R ** 2 * 0.5 * (1 - K) * (1 - 2 * a2) * math.cos(2 * theta)
    return t, m


def ratios():
    d = CASE
    A, I = d["t"], d["t"] ** 3 / 12.0
    return es.ratios(d["E"], d["nu"], d["Es"], d["nus"], A, I, d["R"])


def values(degrees=(0, 15, 30, 45, 60, 75, 90)):
    d = CASE
    c, f = ratios()
    s0, s2 = full_slip(c, f, d["nu"])
    n0, bh, b2, n2 = es.no_slip(c, f, d["nu"])
    out = {"sin_deslizamiento": [], "deslizamiento_total": []}
    for deg in degrees:
        th = math.radians(deg)
        t, m = es.thrust_moment(th, d["P"], d["K"], d["R"], n0, n2, b2)
        out["sin_deslizamiento"].append({"theta": deg, "T": t, "M": m})
        t, m = thrust_moment_slip(th, d["P"], d["K"], d["R"], s0, s2)
        out["deslizamiento_total"].append({"theta": deg, "T": t, "M": m})
    return out


if __name__ == "__main__":
    c, f = ratios()
    print(f"C* = {c:.10g}  F* = {f:.10g}")
    print("full slip: a0* = {:.10g}  a2* = {:.10g}".format(*full_slip(c, f, CASE["nu"])))
    for name, rows in values().items():
        print(name)
        for r in rows:
            print(f"  theta {r['theta']:2d}: T {r['T']:.8f} MN/m, M {r['M']:+.8f} MN m/m")
