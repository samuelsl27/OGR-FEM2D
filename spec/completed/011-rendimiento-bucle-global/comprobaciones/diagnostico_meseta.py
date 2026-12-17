# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The diagnosis of the collapse plateau with associated flow (spec 011, G5;
D26): without code, whether the strip footings on fine meshes reach their
last stage with the PROGRAM's settings. Their mesh studies (spec 008,
changelog v0.0.18 T8 and v0.0.25) used the studies' settings (tolerance
1e-10, 25 iterations, 8 cuts), not the program's (1e-7, 50 iterations, 4
cuts); with 50 iterations the footing of case 008 on h0 = 0.125 m reached
its end (v0.0.16). Not a test: what it prints goes to the changelog.

    .venv/Scripts/python spec/completed/011-rendimiento-bucle-global/comprobaciones/diagnostico_meseta.py <case> <h> <cuts>

<case>: 009 (the rigid strip of the structured nested family of its study,
W = D = 30 m, h0 = h = 0.5 / 2^(k-1) and g = 1.5^(1/2^k)), or 013 and 014 (through their model, the general mesh of size h,
tests/_cases_model.py). Every stage with the engine's defaults
(engine.model.Stage: tolerance, steps, iterations, line search, the
regularized path, which these associated materials never take) and <cuts>
cuts. It prints the pressure under the footing after each settlement over
the expected P_lim, and at the end the error of P_lim and the plateau, or
how far the stage that failed got.
"""
from __future__ import annotations

import json
import math
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

import _cases_model as cm  # noqa: E402
import _footing as ft  # noqa: E402
from ogr_fem2d.engine import analysis  # noqa: E402
from ogr_fem2d.engine import model as em  # noqa: E402
from ogr_fem2d.engine.compiled import RUST  # noqa: E402
from ogr_fem2d.engine.reference import mohr_coulomb as mc  # noqa: E402
from ogr_fem2d.engine.reference import solver  # noqa: E402
from ogr_fem2d.model import translate  # noqa: E402

DEFAULT = em.Stage(active=())


def _program(stage: em.Stage, cuts: int) -> em.Stage:
    return replace(stage, tolerance=DEFAULT.tolerance, steps=DEFAULT.steps,
                   max_iterations=DEFAULT.max_iterations, max_cuts=cuts,
                   line_search=DEFAULT.line_search, factors=None, automatic=None,
                   regularized=DEFAULT.regularized)


def footing_009(h0: float, cuts: int):
    case = json.loads((ROOT / "validacion/casos/009-prandtl-zapata-c-phi/esperado.json")
                      .read_text("utf-8"))
    mat = case["modelo"]["material"]
    phi = math.radians(20.0)
    law = mc.MohrCoulomb(mat["E"], mat["nu"], mat["c"], phi, phi)
    k = round(1 + math.log2(0.5 / h0))
    mesh = ft.mesh_for(30.0, 30.0, h0, 1.5 ** (1.0 / 2 ** k))
    p_lim = case["valor_esperado"]["valor"]
    factors = case["variantes"][0]["asientos"]["f"]
    delta_e = ft.elastic_settlement(mesh, RUST, p_lim, mat["E"], mat["nu"], em.PLANE_STRAIN)
    model = ft.rigid(mesh, [f * delta_e for f in factors], None, law, em.PLANE_STRAIN)
    model = replace(model, stages=tuple(_program(s, cuts) for s in model.stages))
    return (f"009, h0 = {h0:g} m, g = 1.5^(1/{2 ** k}): {len(mesh.elements)} T6", model, factors,
            p_lim, lambda outcome: ft.pressure(mesh, outcome, em.PLANE_STRAIN))


def footing_model(code: str, h: float, cuts: int):
    name = next(n for n in cm.FOOTINGS if n.startswith(code))
    case = cm.case(name)
    m = translate.mesh(cm.model_footing(name, h))
    engine = translate.to_engine(m)
    engine = replace(engine, stages=tuple(_program(s, cuts) for s in engine.stages))
    nodes = cm.footing_nodes(m)
    return (f"{name}, h = {h:g} m: {len(m.mesh.elements)} T6", engine,
            case["modelo"]["zapata"]["f"], case["valor_esperado"]["valor"],
            lambda outcome: cm.footing_pressure(m, outcome, nodes))


def main(argv):
    code, h, cuts = argv[0], float(argv[1]), int(argv[2])
    label, model, factors, p_lim, pressure = (footing_009(h, cuts) if code == "009"
                                              else footing_model(code, h, cuts))
    print(f"{label}; the program's settings (1e-7, 50 iterations, line search) and {cuts} cuts",
          flush=True)
    pressures, t0 = [], time.perf_counter()
    try:
        for f, outcome in zip(factors, analysis.stages(model, RUST)):
            pressures.append(pressure(outcome))
            print(f"  {f:6.2f} delta  P/P_lim = {pressures[-1] / p_lim:.6f}  "
                  f"({time.perf_counter() - t0:.0f} s, {outcome.cuts} cuts)", flush=True)
    except solver.STAGE_FAILURES as err:
        print(f"  DOES NOT CONVERGE at {factors[len(pressures)]:g} delta: reaches {err.reached:.4f} "
              f"of the stage ({type(err).__name__}; {time.perf_counter() - t0:.0f} s)", flush=True)
    if len(pressures) == len(factors):
        error = pressures[-1] / p_lim - 1.0
        plateau = abs(pressures[-1] - pressures[-2]) / pressures[-1]
        print(f"  reaches the last stage: P_lim error {100 * error:+.3f} %, plateau "
              f"{100 * plateau:.4f} % ({time.perf_counter() - t0:.0f} s)", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
