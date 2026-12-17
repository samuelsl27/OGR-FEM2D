# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Spec 029, T0b: case 075 (VER-THM-01) apart from the program. The square
plate of 1 m, its top at 500 C and the other sides at 100 C, solved with
linear triangles on a grid of right triangles (h = 1/2, 1/20, 1/40), which
is the star of five points (the side opposite a right angle couples
nothing): its error at the points the case compares bounds that of the
six-node triangles of the case's fine mesh (h = 1/20).

    .venv/Scripts/python spec/completed/029-termico-conduccion/comprobaciones/placa.py

writes placa.txt next to it.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "tests"))
import _thermal_029 as ref  # noqa: E402

POINTS = ((0.5, 0.5), (0.25, 0.25), (0.5, 0.25), (0.75, 0.25), (0.25, 0.5), (0.75, 0.5),
          (0.5, 0.75))
OUT: list[str] = []


def say(*a) -> None:
    line = " ".join(str(x) for x in a)
    print(line)
    OUT.append(line)


def star(n: int) -> np.ndarray:
    """The grid (n + 1)^2 with its boundary values, solved by the star."""
    h = 1.0 / n
    temp = np.full((n + 1, n + 1), 100.0)            # [j, i]: y = j h, x = i h
    temp[n, :] = 500.0
    idx = -np.ones((n + 1, n + 1), dtype=int)
    inner = [(j, i) for j in range(1, n) for i in range(1, n)]
    for c, (j, i) in enumerate(inner):
        idx[j, i] = c
    a, b = lil_matrix((len(inner), len(inner))), np.zeros(len(inner))
    for c, (j, i) in enumerate(inner):
        a[c, c] = 4.0
        for jj, ii in ((j - 1, i), (j + 1, i), (j, i - 1), (j, i + 1)):
            if idx[jj, ii] >= 0:
                a[c, idx[jj, ii]] = -1.0
            else:
                b[c] += temp[jj, ii]
    sol = spsolve(a.tocsr(), b)
    for c, (j, i) in enumerate(inner):
        temp[j, i] = sol[c]
    del h
    return temp


if __name__ == "__main__":
    say("== 075 (THM-01) apart from the program")
    exact = {p: float(ref.plate_series(*p, 500.0, 100.0)) for p in POINTS}
    say("  the series (401 terms) at the points: "
        + ", ".join(f"{p}: {v:.4f}" for p, v in exact.items()))
    coarse = star(2)
    say(f"  8 linear triangles (h = 1/2): T(0.5, 0.5) = {coarse[1, 1]!r} (exact by "
        f"superposition: {ref.plate_centre(500.0, 100.0)})")
    for n in (20, 40, 80):
        temp = star(n)
        errs = []
        for x, y in POINTS:
            errs.append(abs(temp[round(y * n), round(x * n)] - exact[(x, y)]))
        say(f"  h = 1/{n}: errors at the points (C) "
            + ", ".join(f"{e:.4f}" for e in errs) + f"; largest {max(errs):.4f}")
    (HERE / "placa.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8")
