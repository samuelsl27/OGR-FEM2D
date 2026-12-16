# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The transient of case 090 outside the program (spec 035, T1b), written before
the program is measured.

The column of two layers (L1 = 2 m, k1 = 2; L2 = 1 m, k2 = 0.5 W/m/C; rho c =
2e6 J/m3/C both), the joint at y = 2 m with h_j = 1 W/m2/C, from 0 C everywhere
to 30 days with 0 C at the base and 10 C at the top (imposed from the first
step). One dimension, linear elements, the contact element h_j [[1, -1], [-1,
1]] between the two copies of the joint's node (``juntas_y_factor_n.py``).

* **The reference**: 400 + 200 elements and 6000 steps of Crank-Nicolson with
  the consistent capacity, checked against 800 + 400 elements and 12 000 steps
  (it does not move at the digits used).
* **The case's discretization in one dimension**: 20 + 10 elements, 300 equal
  steps, implicit Euler and the lumped capacity (the settings of the case):
  its distance to the reference is the error of the method there. The case
  runs it in two dimensions (three-node triangles, 1 x 30), whose error is of
  the same order but not the same (spec 034 found three times the prototype's
  with the mapped triangles): **the tolerance of the case is five times the
  largest error of the prototype**, written here before the program runs.

Run: python caso_090_transitorio.py  (NumPy, SciPy); writes caso_090_transitorio.txt.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy.sparse import diags, lil_matrix
from scipy.sparse.linalg import splu

OUT = Path(__file__).with_suffix(".txt")
DAY = 86400.0
L1, L2, K1, K2, RC, H = 2.0, 1.0, 2.0, 0.5, 2.0e6, 1.0
POINTS = (0.5, 1.0, 1.5, 2.0, 2.0, 2.5)          # the second 2.0 is the upper face


def column(n1, n2):
    """(y, K, C consistent, C lumped, index of the upper face's node)."""
    y = np.concatenate([np.linspace(0.0, L1, n1 + 1), np.linspace(L1, L1 + L2, n2 + 1)])
    n = len(y)
    big_k, big_c = lil_matrix((n, n)), lil_matrix((n, n))
    for first, count, length, k in ((0, n1, L1, K1), (n1 + 1, n2, L2, K2)):
        e = length / count
        for a in range(first, first + count):
            idx = [a, a + 1]
            for i in range(2):
                for j in range(2):
                    big_k[idx[i], idx[j]] += k / e * (1 if i == j else -1)
                    big_c[idx[i], idx[j]] += RC * e / 6.0 * (2 if i == j else 1)
    for i, j, v in ((n1, n1, H), (n1 + 1, n1 + 1, H), (n1, n1 + 1, -H), (n1 + 1, n1, -H)):
        big_k[i, j] += v
    big_c = big_c.tocsr()
    lumped = diags(np.asarray(big_c.sum(axis=1)).ravel())
    return y, big_k.tocsr(), big_c, lumped.tocsr(), n1 + 1


def run(n1, n2, steps, theta, lumped_capacity):
    y, big_k, cons, lump, upper = column(n1, n2)
    big_c = lump if lumped_capacity else cons
    n = len(y)
    fixed = np.array([0, n - 1])
    free = np.setdiff1d(np.arange(n), fixed)
    t = np.zeros(n)
    dt = 30 * DAY / steps
    lhs = (big_c / dt + theta * big_k).tocsc()
    rhs_m = (big_c / dt - (1.0 - theta) * big_k).tocsr()
    lu = splu(lhs[free][:, free].tocsc())
    for _s in range(steps):
        new = t.copy()
        new[fixed] = (0.0, 10.0)
        b = rhs_m @ t - lhs[:, fixed] @ new[fixed]
        new[free] = lu.solve(b[free])
        t = new
    out = []
    for p_i, p in enumerate(POINTS):
        if p == 2.0:
            out.append(t[n1] if p_i == 3 else t[upper])
        elif p < 2.0:
            out.append(np.interp(p, y[:n1 + 1], t[:n1 + 1]))
        else:
            out.append(np.interp(p, y[upper:], t[upper:]))
    return np.array(out)


lines = ["Spec 035, the transient of case 090 outside the program", ""]
ref = run(400, 200, 6000, 0.5, False)
finer = run(800, 400, 12000, 0.5, False)
lines.append("The reference (400 + 200 elements, 6000 steps of Crank-Nicolson, consistent):")
lines.append("   y (m):  " + "  ".join(f"{p:>12}" for p in ("0.5", "1.0", "1.5", "2.0 below",
                                                              "2.0 above", "2.5")))
lines.append("   T (C):  " + "  ".join(f"{v:12.8f}" for v in ref))
lines.append(f"   against 800 + 400 and 12 000 steps: largest difference {np.max(np.abs(ref - finer)):.2e} C")
case = run(20, 10, 300, 1.0, True)
err = np.abs(case - ref)
lines.append("")
lines.append("The case's discretization in one dimension (20 + 10, 300 steps, implicit, lumped):")
lines.append("   T (C):  " + "  ".join(f"{v:12.8f}" for v in case))
lines.append("   error:  " + "  ".join(f"{v:12.2e}" for v in err))
lines.append(f"   the largest {err.max():.3e} C: the tolerance of case 090's transient, five times "
             f"it, {5 * err.max():.3e} C")
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print("\n".join(lines))
