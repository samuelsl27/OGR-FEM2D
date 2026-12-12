# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The mesh studies of cases 059 and 060 (spec 021, T15): the rigid smooth
footings of cases 008 (Prandtl, Tresca, plane strain) and 010 (Cox et al.,
Mohr-Coulomb phi = psi = 20 degrees, axisymmetry) with Q8 on the meshes of
tests/_footing.py, W = D = 30 m, the family h0 = 1.0, 0.5, 0.25 m with g =
1.5, 1.5^(1/2), 1.5^(1/4), the settings of the studies of case 008 (Rust,
as the bench). For each mesh, P/P_lim at the last settlement and the
plateau.

The rule ``plasticity_not_validated`` does not yet open Mohr-Coulomb with
Q8: this study opens it in its own process (``VALIDATED``) to measure what
would open it.

Run from the repository:  .venv/Scripts/python <this file> 059|060 [h0 ...]
"""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

import _footing as ft  # noqa: E402
from ogr_fem2d.engine import analysis  # noqa: E402
from ogr_fem2d.engine import model as em  # noqa: E402
from ogr_fem2d.engine.compiled import RUST  # noqa: E402
from ogr_fem2d.engine.reference import solver  # noqa: E402
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb  # noqa: E402

pairs, words = em.VALIDATED["MohrCoulomb"]
em.VALIDATED["MohrCoulomb"] = (pairs | {(8, em.PLANE_STRAIN), (8, em.AXISYMMETRIC)}, words)

CASES = {
    "059": dict(kind=em.PLANE_STRAIN, law=ft.TRESCA, E=250.0, nu=0.2, p_lim=(2.0 + math.pi) * 0.1,
                f=[0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0, 16.0, 24.0, 32.0]),
    "060": dict(kind=em.AXISYMMETRIC, law=MohrCoulomb(1.0e4, 0.48, 0.49, math.radians(20.0),
                                                      math.radians(20.0)),
                E=1.0e4, nu=0.48, p_lim=20.1 * 0.49,
                f=[0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0, 16.0, 24.0, 32.0,
                   48.0, 64.0]),
}
FAMILY = {1.0: 1.5, 0.5: 1.5 ** 0.5, 0.25: 1.5 ** 0.25, 0.125: 1.5 ** 0.125}


def curve(case: str, h0: float, npe: int = 8, say=print):
    c = CASES[case]
    grid = ft.mesh_for(30.0, 30.0, h0, FAMILY[h0], npe)
    delta_e = ft.elastic_settlement(grid, RUST, c["p_lim"], c["E"], c["nu"], c["kind"])
    model = ft.rigid(grid, [f * delta_e for f in c["f"]], ft.STUDY, c["law"], c["kind"])
    out, t0 = [], time.perf_counter()
    try:
        for f, outcome in zip(c["f"], analysis.stages(model, RUST)):
            out.append(ft.pressure(grid, outcome, c["kind"]) / c["p_lim"])
            say(f"    {f:6.2f} delta_e  P/P_lim = {out[-1]:.6f}  ({time.perf_counter() - t0:.0f} s)")
    except solver.INCREMENT_FAILURES as err:
        say(f"    stopped at {c['f'][len(out)]:g} delta_e: {type(err).__name__}")
    return len(grid.elements), out


if __name__ == "__main__":
    case = sys.argv[1]
    for h0 in [float(v) for v in sys.argv[2:]] or [1.0, 0.5, 0.25]:
        t = time.time()
        n, got = curve(case, h0, say=lambda *_: None)
        if len(got) >= 2:
            print(f"{case} h0 = {h0}: {n} Q8, P_lim/ref = {got[-1]:.5f} "
                  f"({100 * (got[-1] - 1):+.3f} %), plateau {100 * abs(got[-1] - got[-2]) / got[-1]:.3f} % "
                  f"[{len(got)} stages] ({time.time() - t:.0f} s)", flush=True)
        else:
            print(f"{case} h0 = {h0}: {n} Q8, stopped after {len(got)} stages", flush=True)
