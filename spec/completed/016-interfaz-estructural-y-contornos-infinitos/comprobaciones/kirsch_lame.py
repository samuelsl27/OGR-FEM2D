# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The values of case 034 (VER-STR-01 with the outer boundary near and
infinite, spec 016, T0b) and the estimate its tolerance rests on.

Source: Kirsch (1898), in Jaeger, J. C., Cook, N. G. W. and Zimmerman, R. W.
(2007). Fundamentals of Rock Mechanics, 4th ed., §8.4-8.5, Eqs. (8.90)-(8.92)
and (8.113)-(8.125): the functions of spec 003
(spec/completed/003-malla/comprobaciones/soluciones_cerradas.py), used here
as they are. Compression positive; displacements positive towards the
centre (the source's).

THE ESTIMATE. The infinite element of Zienkiewicz and Taylor (2000), §9.13,
with u linear in xi, carries only the 1/r term of Eq. (9.50) beyond the
boundary r = b. The displacement the excavation causes has, besides the
1/r terms, an (a/r)^3 term in its cos 2 theta and sin 2 theta parts (the
deviatoric field; none in the hydrostatic one, which is a^2 p / (2 G r)
exactly). Its share of each component AT r = b is the part the element
cannot follow there:

  u_r:      (a/b)^2 / (kappa + 1),   u_theta: (a/b)^2 / (kappa - 1),

with kappa = 3 - 4 nu (plane strain). The hole at r = a feels it
attenuated; this share at the boundary is the bound the tolerance takes.

Run: python kirsch_lame.py

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import importlib.util
import math
from pathlib import Path

_SRC = Path(__file__).resolve().parents[2] / "003-malla" / "comprobaciones" / "soluciones_cerradas.py"
_spec = importlib.util.spec_from_file_location("soluciones_cerradas_003", _SRC)
sc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sc)

A = sc.A
P0 = sc.P0
B = 3.0 * A                          # the outer boundary, half-side of the square
FIELDS = {"hidrostatico": (30.0, 30.0), "k_0_5": (30.0, 15.0)}


def values():
    out = {}
    for name, (s1, s2) in FIELDS.items():
        rows = []
        for deg in (0, 30, 45, 60, 90):
            t = math.radians(deg)
            _sr, st, _tau = sc.kirsch_stress(A, t, s1, s2)
            ur, ut = sc.kirsch_induced_displacement(A, t, s1, s2)
            rows.append({"theta": deg, "sigma_theta": st, "u_r": ur, "u_theta": ut})
        out[name] = rows
    return out


def shares(b: float = B):
    q2 = (A / b) ** 2
    return {"u_r": q2 / (sc.KAPPA + 1.0), "u_theta": q2 / (sc.KAPPA - 1.0)}


if __name__ == "__main__":
    for name, rows in values().items():
        print(name)
        for r in rows:
            print(f"  theta {r['theta']:2d}: sigma_theta {r['sigma_theta']:.10g} MPa, "
                  f"u_r {r['u_r']:.10g} m, u_theta {r['u_theta']:.10g} m")
    for b in (3.0, 5.0):
        s = shares(b)
        print(f"b = {b} a: share of (a/r)^3 at r = b: u_r {100 * s['u_r']:.3f} %, "
              f"u_theta {100 * s['u_theta']:.3f} %")
