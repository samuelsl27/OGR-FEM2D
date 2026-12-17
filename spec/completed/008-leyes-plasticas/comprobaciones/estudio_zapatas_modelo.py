# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
El estudio de malla de los casos 013, 014 y 015: las zapatas de los casos
008, 009 y 010 con la malla general y por el modelo (spec 008, T21).

    python estudio_zapatas_modelo.py <caso: 013 | 014 | 015> <h> [--fases N]

Construye el modelo del caso con la malla de tamaño h (tests/_cases_model.py,
model_footing: las ventanas, la cota máxima y las piezas de la zapata van con
h), lo malla con el mallador general, lo traduce a la entrada del motor y lo
resuelve fase a fase con la variante de Rust. Imprime la presión media bajo
la zapata después de cada asiento, sobre el valor esperado del caso, y al
final las dos comparaciones de su esperado.json (el error de P_lim y la
meseta). Con --fases, solo las N primeras. No es un test: el banco
(validacion/banco.py) mide el caso con la malla que este estudio fije.
"""
import argparse
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import _cases_model as cm                                 # noqa: E402
from ogr_fem2d.engine import analysis                     # noqa: E402
from ogr_fem2d.engine.compiled import RUST                # noqa: E402
from ogr_fem2d.engine.reference import solver             # noqa: E402
from ogr_fem2d.model import translate                     # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("caso", choices=[name[:3] for name in cm.FOOTINGS])
    ap.add_argument("h", type=float)
    ap.add_argument("--fases", type=int, default=None)
    a = ap.parse_args()
    name = next(n for n in cm.FOOTINGS if n.startswith(a.caso))
    case = cm.case(name)
    p_lim, factors = case["valor_esperado"]["valor"], case["modelo"]["zapata"]["f"]
    t0 = time.perf_counter()
    m = translate.mesh(cm.model_footing(name, a.h))
    engine = translate.to_engine(m)
    if a.fases is not None:
        engine = replace(engine, stages=engine.stages[:a.fases])
    nodes = cm.footing_nodes(m)
    print(f"{name}, h = {a.h:g} m: {len(m.mesh.elements)} elementos, {len(m.mesh.nodes)} nudos, "
          f"{len(nodes)} nudos bajo la zapata ({time.perf_counter() - t0:.1f} s)", flush=True)
    pressures, t0 = [], time.perf_counter()
    try:
        for f, outcome in zip(factors, analysis.stages(engine, RUST)):
            pressures.append(cm.footing_pressure(m, outcome, nodes))
            print(f"    {f:6.2f} delta  P/P_lim = {pressures[-1] / p_lim:.6f}  "
                  f"({time.perf_counter() - t0:.0f} s, {outcome.cuts} particiones)", flush=True)
    except solver.INCREMENT_FAILURES as err:
        print(f"  no converge en {factors[len(pressures)]:g} delta: llega a {err.reached:.4f} de la fase "
              f"({type(err).__name__})", flush=True)
    if len(pressures) == len(factors):
        tol = {c["magnitud"]: c["tolerancia_relativa"] for c in case["comparaciones"]}
        error = pressures[-1] / p_lim - 1.0
        plateau = abs(pressures[-1] - pressures[-2]) / pressures[-1]
        print(f"  P_lim: error {100 * error:+.3f} % (tolerancia {100 * tol['P_lim']:g} %): "
              f"{'cumple' if abs(error) <= tol['P_lim'] else 'NO cumple'}; meseta {100 * plateau:.3f} % "
              f"(hasta {100 * tol['meseta']:g} %): {'cumple' if plateau <= tol['meseta'] else 'NO cumple'}",
              flush=True)
