# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The mesh study of case 061 (spec 022, T11), by the protocol its
esperado.json wrote before measuring: the family of case 057, n = 10, 20, 40
divisions per quarter of the circle and of every square and m = n/2 across
the rings, with the strata at alpha = 0 and 30 degrees; the case's mesh is
the first that meets 1 % in sigma_theta and 0.5 % in u with both angles.

    python estudio_061.py [n ...]

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[4] / "tests"))
sys.path.insert(0, str(HERE.parents[4]))

import _cases_022 as c22  # noqa: E402


def main(ns):
    for n in ns:
        for alpha in (0.0, 30.0):
            t0 = time.time()
            model, engine, out = c22.solve_061(n, n // 2, alpha)
            s, u = c22.errors_061(engine, out, alpha)
            print(f"n = {n:3d}, m = {n // 2:3d}, alpha = {alpha:4.0f}: {len(engine.elements):6d} Q8, "
                  f"sigma_theta {100 * s:.3f} %, u {100 * u:.3f} %  ({time.time() - t0:.0f} s)",
                  flush=True)


if __name__ == "__main__":
    main([int(a) for a in sys.argv[1:]] or [10, 20, 40])
