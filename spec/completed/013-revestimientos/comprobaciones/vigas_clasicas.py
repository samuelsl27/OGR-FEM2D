# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The five beams of VER-STR-16 by their statics (spec 013, D15; case 026).

The card cites no source for its table, and the law of M it prints for beam
4 does not vanish at the hinge: the expected values are computed here, from
the equilibrium of each beam (and, for the propped cantilever, the
compatibility of the force method, with the shear flexibility of
Timoshenko's theory when asked).

The convention of spec 013, D2: the beam runs from its first node to its
last (s); n is e turned +90 degrees; for the part of the beam BEFORE a
section (s' < s) with the forces F_i at the points p_i acting on it (the
reactions and the loads), the section forces are

    N(s) = -e(s) . sum F_i,    V(s) = n(s) . sum F_i,
    M(s) = -sum ((p_i - p(s)) x F_i)_z,

tension positive, M positive when it pulls the right face (-n), V = dM/ds.
For a straight beam along +x that is the usual sagging-positive moment.

Data (the card): w = 10 kN/m vertical (down), L = 10 m, E = 200 000 kPa,
nu = 1e-5; the section the card does not give, t = 0.1 m per metre (plan,
"Caso 026"); the arc, a semicircle of r = 5 m with the load per unit length
of arc.

Run: python vigas_clasicas.py  (prints the values of case 026)

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

W, L, E, NU, T = 10.0, 10.0, 200000.0, 1e-5, 0.1
R_ARC = 5.0
HINGE = 8.0


def section(e=E, nu=NU, t=T):
    """EI and kappa G A per metre in plane strain (spec 013, D5)."""
    ep = e / (1 - nu * nu)
    g = e / (2 * (1 + nu))
    return ep * t ** 3 / 12.0, 5.0 / 6.0 * g * t


def straight(x, forces, w=W):
    """(N, V, M) at x of a beam along +x from 0, with the point forces
    ``forces`` [(x_i, fx, fy)] (reactions) and the uniform load w down on
    [0, x]; a force at x counts as before it (give the reactions of the
    left end only: the values are those of the beam, inside it)."""
    before = [f for f in forces if f[0] <= x]
    fx = sum(f[1] for f in before)
    fy = sum(f[2] for f in before) - w * x
    # M = -sum ((p_i - p) x F_i)_z, and on the x axis (p_i - p) x F_i = (x_i - x) fy_i
    m = -sum((xi - x) * fyi for xi, _fx, fyi in before)
    # the load on [0, x]: its resultant -w x at x / 2
    m -= (x / 2 - x) * (-w * x)
    return -fx, fy, m


def beam1(x):
    """Simply supported: pin at 0, roller at L (its reaction acts at L
    only: the values at x = L are those of the beam, just before it)."""
    r = W * L / 2
    return straight(x, [(0.0, 0.0, r)])


def beam2(x):
    """Cantilever, fixed at 0. The fixed end: force wL up and the moment
    that balances the load, -wL^2/2 (clockwise)."""
    n, v, m = straight(x, [(0.0, 0.0, W * L)])
    # the reaction couple acting on the part before every section
    return n, v, m - W * L * L / 2


def propped_reaction(timoshenko: bool) -> float:
    """The roller reaction R_B of the propped cantilever (fixed at 0, roller
    at L), by the force method on the cantilever: the deflection at L of
    the load and of a unit force there, int M m / EI + int V v / (kappa G A),
    integrated in closed form."""
    ei, kga = section()
    # load: M0 = -w (L - x)^2 / 2, V0 = w (L - x); unit up at L: m = (L - x), v = -1... in
    # the convention above, a force P up at L gives on the part before x: M = P (L - x)? no:
    # the part before x holds the fixed end; use the part AFTER x for both (same values).
    # Deflection (up) at L: delta = int M0 m1 / EI dx + int V0 v1 / kGA dx with the moment and
    # shear of the unit load up at L: m1 = (L - x), v1 = -1 (V = dM/ds).
    d_load = -W * L ** 4 / 8.0 / ei              # int_0^L -w (L-x)^2/2 (L-x) dx / EI
    d_unit = L ** 3 / 3.0 / ei
    if timoshenko:
        d_load += -W * L * L / 2.0 / kga        # int_0^L w (L-x) (-1) dx / kGA
        d_unit += L / kga
    return -d_load / d_unit


def beam3(x, timoshenko=False):
    """Propped cantilever: fixed at 0, roller at L."""
    rb = propped_reaction(timoshenko)
    ra = W * L - rb
    ma = W * L * L / 2 - rb * L                  # the fixed-end moment magnitude
    n, v, m = straight(x, [(0.0, 0.0, ra)])
    return n, v, m - ma


def beam4(x):
    """Fixed at 0, roller at L, hinge at HINGE: R_B from the part after the
    hinge (M = 0 there): R_B (L - h) = w (L - h)^2 / 2."""
    rb = W * (L - HINGE) / 2
    ra = W * L - rb
    ma = W * L * L / 2 - rb * L
    n, v, m = straight(x, [(0.0, 0.0, ra)])
    return n, v, m - ma


def arc(phi: float, quad: int = 4000):
    """The semicircle from its left springing (-r, 0), phi = 0, over the
    crown (phi = pi/2) to (r, 0); pins at both springings and a hinge at the
    crown; the load w down per unit length of arc. (N, V, M) at phi."""
    r = R_ARC

    def p(f):
        return (-r * math.cos(f), r * math.sin(f))

    def tangent(f):
        return (math.sin(f), math.cos(f))

    va = W * math.pi * r / 2
    # H (on the left support, along +x) from M = 0 at the crown, with the
    # moment linear in H: M_crown(H) = M_crown(0) + H * (a - c)_y
    def moment_at(f, h):
        c = p(f)
        a = p(0.0)
        total = -((a[0] - c[0]) * va - (a[1] - c[1]) * h)
        # the load on [0, f]: Gauss-Legendre in phi
        if f > 0:
            xs, ws = _gauss(quad)
            for t, wt in zip(xs, ws):
                g = 0.5 * f * (t + 1)
                q = p(g)
                dfy = -W * r * 0.5 * f * wt
                total -= (q[0] - c[0]) * dfy
        return total
    h = -moment_at(math.pi / 2, 0.0) / (p(0.0)[1] - p(math.pi / 2)[1])
    fx = h
    fy = va - W * r * phi
    e = tangent(phi)
    n_vec = (-e[1], e[0])
    return (-(e[0] * fx + e[1] * fy), n_vec[0] * fx + n_vec[1] * fy, moment_at(phi, h)), h


_CACHE = {}


def _gauss(n):
    if n not in _CACHE:
        import numpy as np
        _CACHE[n] = np.polynomial.legendre.leggauss(n)
    return _CACHE[n]


if __name__ == "__main__":
    ei, kga = section()
    print(f"EI = {ei:.10g} kN m2/m  kGA = {kga:.10g} kN/m")
    print(f"R_B propped: EB {propped_reaction(False):.12g}  Timoshenko {propped_reaction(True):.12g}")
    for name, f in (("1", beam1), ("2", beam2), ("3", beam3), ("4", beam4)):
        print(f"beam {name}: " + "  ".join(f"x={x:g}: V={f(x)[1]:.6g} M={f(x)[2]:.6g}"
                                           for x in (0.0, 2.0, 5.0, 8.0, 10.0)))
    print("beam 3 Timoshenko: " + "  ".join(f"x={x:g}: V={beam3(x, True)[1]:.8g} "
                                            f"M={beam3(x, True)[2]:.8g}" for x in (0.0, 10.0)))
    for deg in range(0, 181, 15):
        (n, v, m), h = arc(math.radians(deg))
        print(f"arc phi={deg:3d}  N={n:+.8f} V={v:+.8f} M={m:+.8f}  (H = {h:.8f})")
