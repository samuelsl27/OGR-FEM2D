# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The insulation of a joint and the n-factor of a temperature, outside the
program (spec 035, T1).

1. **A joint that insulates** (spec 035, D3-D6): a contact of zero thickness
   across which the heat flows as q = h_j (T- - T+), h_j the conductance of
   the joint (W/m2/C): the law of Newton's convection (Zienkiewicz and Taylor
   2000, Eq. 7.7b, q_n = q_bar + alpha phi) with the other face as the
   medium. In a column of two layers (L1, k1 below, L2, k2 above) with T0 at
   its base and T1 at its top, the heat crosses three resistances in series
   (Fourier's law in each layer and the contact law between them):

       q = (T1 - T0) / (L1 / k1 + 1 / h_j + L2 / k2),   the jump at the joint q / h_j.

   With h_j = 0 nothing crosses (perfect insulation: each layer at the
   temperature of its own end); with h_j -> infinity it is the column without
   a joint. Galerkin's linear elements reproduce a piecewise-linear field
   exactly at their nodes, with the joint as the element h_j [[1, -1], [-1,
   1]] between the two copies of its node: checked here by solving that
   prototype. Its rows still add up to nought by columns, so the balance of
   spec 029 (D19) keeps its identity: checked too.
2. **The n-factor** (TM 5-852-6, 1988, Section 2-4, PDF 13-16: the ratio of
   the surface freezing (or thawing) index to the air index, the indices the
   degree-days below (or above) 32 F, 0 C): imposing at the surface
   n_f T_a when T_a < 0 and n_t T_a when T_a > 0 keeps the sign of T_a, so the
   surface index is exactly n times the air index, season by season. Checked
   with a sine of a year by quadrature.

Run: python juntas_y_factor_n.py  (NumPy); writes juntas_y_factor_n.txt.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

OUT = Path(__file__).with_suffix(".txt")
lines: list[str] = []


def say(text: str = "") -> None:
    lines.append(text)
    print(text)


# ----------------------------------------------------------------------------- 1
def series(t0, t1, l1, k1, l2, k2, h):
    """(the heat from the top to the base, W/m2, and the temperatures of the
    lower and the upper face of the joint)."""
    resistance = l1 / k1 + l2 / k2 + (np.inf if h == 0.0 else 1.0 / h)
    q = (t1 - t0) / resistance                  # from the top down
    below = t0 + q * l1 / k1                    # the lower face
    above = t1 - q * l2 / k2                    # the upper face
    return q, below, above


def prototype(t0, t1, l1, k1, l2, k2, h, n1=7, n2=5):
    """Linear elements of one dimension with the joint as a two-node element
    between the copies of its node: the nodes 0..n1 of the lower layer, then
    n1 + 1 .. n1 + 1 + n2 of the upper (node n1 + 1 is the copy of n1)."""
    n = n1 + 1 + n2 + 1
    big_k = np.zeros((n, n))
    y = np.concatenate([np.linspace(0.0, l1, n1 + 1), np.linspace(l1, l1 + l2, n2 + 1)])
    for a in range(n1):
        e = l1 / n1
        big_k[np.ix_([a, a + 1], [a, a + 1])] += k1 / e * np.array([[1, -1], [-1, 1]])
    for a in range(n1 + 1, n - 1):
        e = l2 / n2
        big_k[np.ix_([a, a + 1], [a, a + 1])] += k2 / e * np.array([[1, -1], [-1, 1]])
    joint = h * np.array([[1.0, -1.0], [-1.0, 1.0]])
    big_k[np.ix_([n1, n1 + 1], [n1, n1 + 1])] += joint
    fixed = {0: t0, n - 1: t1}
    free = [i for i in range(n) if i not in fixed]
    t = np.zeros(n)
    for i, v in fixed.items():
        t[i] = v
    sub = big_k[np.ix_(free, free)]
    rhs = -big_k[np.ix_(free, list(fixed))] @ np.array(list(fixed.values()))
    t[free] = np.linalg.solve(sub, rhs)
    residual = big_k @ t
    return y, t, residual, big_k


say("Spec 035, the insulation of a joint and the n-factor outside the program")
say()
say("1. A joint that insulates: two layers in series with the contact law q = h_j (T- - T+)")
t0, t1, l1, k1, l2, k2 = 0.0, 10.0, 2.0, 2.0, 1.0, 0.5
say(f"   base T0 = {t0} C, top T1 = {t1} C; L1 = {l1} m, k1 = {k1}; L2 = {l2} m, k2 = {k2} W/m/C")
for h in (0.0, 0.25, 1.0, 4.0, 1.0e6):
    q, below, above = series(t0, t1, l1, k1, l2, k2, h)
    y, t, res, big_k = prototype(t0, t1, l1, k1, l2, k2, h)
    # the prototype's faces: node n1 (below) and n1 + 1 (above)
    n1 = 7
    err = max(abs(t[n1] - below), abs(t[n1 + 1] - above))
    # every node against the closed form (linear in each layer)
    exact = np.where(np.arange(len(t)) <= n1, t0 + q * y / k1,
                     t1 - q * (l1 + l2 - y) / k2)
    worst = float(np.max(np.abs(t - exact)))
    columns = float(np.max(np.abs(big_k.sum(axis=0))))
    say(f"   h_j = {h:>9.4g}: q = {q:.10f} W/m2 (top to base); faces {below:.10f} | {above:.10f} C; "
        f"jump {above - below:.10f} C")
    say(f"               the prototype: faces within {err:.1e} C, every node within {worst:.1e} C; "
        f"the reactions {res[0]:+.10f} and {res[-1]:+.10f} (sum {res[0] + res[-1]:+.1e}); the "
        f"columns of K add up to {columns:.1e}")
q0, _b, _a = series(t0, t1, l1, k1, l2, k2, 1.0e12)
say(f"   without the joint (h_j -> infinity): q = {q0:.10f} = (T1 - T0) / (L1/k1 + L2/k2) = "
    f"{(t1 - t0) / (l1 / k1 + l2 / k2):.10f}")

# ----------------------------------------------------------------------------- 2
say()
say("2. The n-factor (TM 5-852-6, Section 2-4): the surface index is n times the air index")
days = np.linspace(0.0, 365.0, 365 * 96 + 1)                 # a quarter of an hour
air = -2.0 + 18.0 * np.sin(2.0 * np.pi * (days - 120.0) / 365.0)
for nf, nt in ((0.7, 1.4), (0.9, 1.0), (1.0, 2.0)):
    surface = np.where(air < 0.0, nf * air, nt * air)
    freezing_air = -np.trapezoid(np.minimum(air, 0.0), days)
    thawing_air = np.trapezoid(np.maximum(air, 0.0), days)
    freezing_s = -np.trapezoid(np.minimum(surface, 0.0), days)
    thawing_s = np.trapezoid(np.maximum(surface, 0.0), days)
    say(f"   n_f = {nf}, n_t = {nt}: air indices {freezing_air:.4f} (freezing) and "
        f"{thawing_air:.4f} C-days (thawing); surface {freezing_s:.4f} and {thawing_s:.4f}; "
        f"ratios {freezing_s / freezing_air:.10f} and {thawing_s / thawing_air:.10f}")
say("   (exact at every instant: min(n T_a, 0) = n min(T_a, 0) with n > 0, so at any quadrature)")

OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
