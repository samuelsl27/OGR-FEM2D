# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The domain and mesh studies of case 008 (spec 007, T6), by the protocol of
validacion/casos/008-prandtl-zapata-tresca/esperado.json, written before
the first measure: variant (a), the rigid smooth strip with the settlement
imposed at f * delta_e, f = 0.25 ... 32, the settings of the studies
("fases_de_los_estudios", with the line search of its amendment).

    .venv/Scripts/python spec/completed/007-convergencia-y-colapso/comprobaciones/estudio_zapata.py <W> <D> <h0> <g-exponent k: g = 1.5^(1/2^k)>

Prints, per stage, the settlement f, the mean pressure over (2 + pi) c, the
settlement at the axis, the increments, cuts and line searches; then
P_lim = P(32 delta_e), its error against (2 + pi) c and the plateau,
|P(32) - P(24)| / P(32).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(_ROOT), str(_ROOT / "tests")]

import _footing as ft  # noqa: E402
from ogr_fem2d.engine.compiled import RUST  # noqa: E402

import json  # noqa: E402

CASE = _ROOT / "validacion" / "casos" / "008-prandtl-zapata-tresca" / "esperado.json"
F = json.loads(CASE.read_text(encoding="utf-8"))["variantes"][0]["asientos"]["f"]


def main(w: float, d: float, h0: float, k: int) -> None:
    g = 1.5 ** (1.0 / 2 ** k)
    t0 = time.perf_counter()
    mesh = ft.mesh_for(w, d, h0, g)
    de = ft.elastic_settlement(mesh, RUST)
    print(f"W = D = {w:g}/{d:g} m, h0 = {h0:g} m, g = 1.5^(1/{2 ** k}): "
          f"{len(mesh.elements)} T6, {len(mesh.nodes)} nodes; delta_e = {de:.6f} m", flush=True)
    out, err = [], None
    model = ft.rigid(mesh, [f * de for f in F])
    from ogr_fem2d.engine import analysis
    from ogr_fem2d.engine.reference import solver
    try:
        for i, o in enumerate(analysis.stages(model, RUST)):
            out.append(o)
            incs = o.increments
            print(f"  f = {F[i]:5g}: P/((2+pi)c) = {ft.pressure(mesh, o) / ft.P_LIM:.5f}, "
                  f"settlement {ft.settlement(mesh, o):.5f} m; {len(incs)} increments, "
                  f"{o.cuts} cuts, {sum(x.iterations for x in incs)} iterations, "
                  f"{sum(x.searches for x in incs)} searches ({time.perf_counter() - t0:.0f} s)",
                  flush=True)
    except solver.INCREMENT_FAILURES as e:
        err = e
        print(f"  FAILED at stage {len(out)} (f = {F[len(out)]:g}): {type(e).__name__}: {e} "
              f"(reached {e.reached})", flush=True)
    if len(out) == len(F):
        p32, p24 = (ft.pressure(mesh, out[-1]), ft.pressure(mesh, out[-2]))
        print(f"P_lim/((2+pi)c) = {p32 / ft.P_LIM:.5f}: error {100 * (p32 / ft.P_LIM - 1):+.3f} %; "
              f"plateau |P32 - P24|/P32 = {100 * abs(p32 - p24) / p32:.3f} %", flush=True)
    print(f"total {time.perf_counter() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    w, d, h0, k = (float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]))
    main(w, d, h0, k)
