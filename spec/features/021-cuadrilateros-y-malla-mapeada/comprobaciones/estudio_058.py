# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The mesh study of case 058 (spec 021, T14): Salençon's hole with Q4 and Q8,
psi = 0 and 30 degrees, on the family of case 002 (n_theta x n_radial =
2 x 8, 4 x 16, 8 x 32, 16 x 64, 32 x 128 with growth 1.69^(1/2^k)), the
settings of case 002 (5 steps, tolerance 1e-10, 25 iterations, no cuts).

For each variant and mesh: the worst error of u_r at the nodes of the hole
against the exact solution of the model (case 002) and whether the farthest
plastic integration point is within one element of R0.

Run from the repository:  .venv/Scripts/python <this file> [Q8|Q4] [0|30]
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

import _hole  # noqa: E402
from ogr_fem2d.engine.reference import mohr_coulomb as mc  # noqa: E402
from ogr_fem2d.engine.reference import solver  # noqa: E402

CASE = json.loads((ROOT / "validacion/casos/058-salencon-cuadrilateros/esperado.json")
                  .read_text(encoding="utf-8"))
R0 = 1.7349981445794187
WANT = {0: 0.008317517483033516, 30: 0.019447485117356812}
FAMILY = [(2, 8, 1.69), (4, 16, 1.69 ** 0.5), (8, 32, 1.69 ** 0.25), (16, 64, 1.69 ** 0.125),
          (32, 128, 1.69 ** 0.0625)]


def run(element: str, psi: int, n_t: int, n_r: int, growth: float, steps=5, variant=None):
    law = mc.MohrCoulomb(10000.0, 0.2, 3.45, math.radians(30.0), math.radians(psi))
    npe = {"Q8": 8, "Q4": 4, "T6": 6}[element]
    mesh, result = _hole.excavate(100.0, n_r, n_t, growth, law, steps, 1e-10, 25, 0,
                                  variant or solver.REFERENCE, nodes_per_element=npe)
    worst = max((_hole.radial_inward(mesh, result, k) / WANT[psi] - 1.0 for k in mesh.hole),
                key=abs)
    farthest = max(math.hypot(*p.xy) for p, plastic in zip(result.points, result.plastic)
                   if plastic)
    size = next(r2 - r1 for r1, r2 in zip(mesh.radii, mesh.radii[1:]) if r1 <= R0 <= r2)
    return worst, farthest, size


if __name__ == "__main__":
    elements = sys.argv[1:2] or ["Q8", "Q4"]
    psis = [int(sys.argv[2])] if len(sys.argv) > 2 else [0, 30]
    for element in elements:
        for psi in psis:
            for n_t, n_r, growth in FAMILY:
                t = time.time()
                try:
                    worst, farthest, size = run(element, psi, n_t, n_r, growth)
                    ok = abs(farthest - R0) <= size
                    print(f"{element} psi={psi:2d} {n_t:3d}x{n_r:<4d} u_r {100 * worst:+8.3f} % "
                          f"R0 {farthest:.4f} (+-{size:.4f}) {'ok' if ok else 'NO'} "
                          f"{time.time() - t:6.1f} s", flush=True)
                except Exception as err:                   # noqa: BLE001 - a study
                    print(f"{element} psi={psi:2d} {n_t:3d}x{n_r:<4d} failed: "
                          f"{type(err).__name__}: {str(err)[:120]}", flush=True)
