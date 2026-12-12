# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The mesh study of case 057 (spec 021, T13): Kirsch's hole through the
program, the mapped mesh of Q8 in blocks (tests/_cases_021.py), the family
n = 10, 20, 40 with m = n / 2 (esperado.json, its amendment). For each mesh,
the worst errors of sigma_theta (Gauss points of the elements on the hole)
and of u_r (nodes of the hole).

Run from the repository:  .venv/Scripts/python <this file> [n ...]
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

import _cases_021 as c  # noqa: E402

if __name__ == "__main__":
    for n in [int(v) for v in sys.argv[1:]] or [10, 20, 40]:
        t = time.time()
        model, engine, out = c.solve_057(n, n // 2)
        s, u = c.errors_057(model, engine, out)
        print(f"n = {n:3d}, m = {n // 2:3d}: {len(engine.elements)} Q8, sigma_theta {100 * s:+.3f} %, "
              f"u_r {100 * u:.3f} %  ({time.time() - t:.1f} s)", flush=True)
