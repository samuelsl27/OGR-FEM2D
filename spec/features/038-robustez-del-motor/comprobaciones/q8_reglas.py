# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
Spec 038 (D15): qué cambia la regla completa (3 x 3) del Q8 frente a la
reducida (2 x 2) en dos casos con solución analítica:

* el hueco elástico de Kirsch (caso 057, con su malla): el error de u_r;
* la zapata de Prandtl sobre Tresca (caso 059), incompresible en rotura, en
  la malla gruesa de los estudios: la presión de colapso contra (2 + pi) c.

Uso, desde la raíz del repositorio:

    python spec/.../comprobaciones/q8_reglas.py kirsch|zapata [h0]

Author: Samuel Sáez López
"""
from __future__ import annotations

import json
import math
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "pyproject.toml").exists())
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(ROOT / "validacion")]


def kirsch():
    import _cases_021 as c
    from ogr_fem2d.engine import analysis
    from ogr_fem2d.engine.compiled import RUST
    from ogr_fem2d.model import translate
    case = json.loads((ROOT / "validacion/casos/057-kirsch-malla-mapeada-q8/esperado.json")
                      .read_text(encoding="utf-8"))
    mesh = case["modelo"]["malla"]
    blocks = c.kirsch_blocks(mesh["n"], mesh["m"], 8)
    for full in (False, True):
        settings = replace(blocks.mesh_settings, integration="full" if full else "reduced")
        e = translate.to_engine(translate.mesh(replace(blocks, mesh_settings=settings)))
        out = analysis.run(e, RUST)[-1]
        worst = max(abs(-(out.displacement[2 * k] * x + out.displacement[2 * k + 1] * y)
                        / c.A / c.UR - 1.0)
                    for k, (x, y) in enumerate(e.nodes) if abs(math.hypot(x, y) - c.A) < 1e-9)
        print(f"Kirsch, {len(e.elements)} Q8, {'3x3' if full else '2x2'}: u_r, {100 * worst:.4f} %")


def zapata(h0: float):
    import _footing as f
    import banco
    case = banco.bench_cases()["059-prandtl-zapata-tresca-q8"]
    law = banco.footing_law(case, case["variantes"][0]) if case.get("variantes") else f.TRESCA
    make = f._model
    for full in (False, True):
        f._model = lambda *a, _full=full, **k: replace(make(*a, **k), full_integration=_full)
        t = time.perf_counter()
        pressures, why = banco.footing_curve(case, law, mesh=(30.0, 30.0, h0, 1.5 ** 0.5))[:2]
        exact = (2.0 + math.pi) * f.C if hasattr(f, "C") else f.P_LIM
        print(f"Prandtl, h0 = {h0} m, {'3x3' if full else '2x2'}: "
              f"{[round(p / exact, 4) for p in pressures]} {why or ''} "
              f"({time.perf_counter() - t:.0f} s)", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "kirsch":
        kirsch()
    else:
        zapata(float(sys.argv[2]) if len(sys.argv) > 2 else 0.5)
