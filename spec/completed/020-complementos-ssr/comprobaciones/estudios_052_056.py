# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Spec 020, part D: the studies of the meshes of cases 052 to 056, each run
as the program runs it (``translate`` and the Rust engine; the strength
reduction through ``translate.ssr_input``, as validacion/banco.py), and what
each gave, appended to ``estudios_052_056.txt``.

Run from the repository: ``.venv/Scripts/python
spec/completed/020-complementos-ssr/comprobaciones/estudios_052_056.py 053 a
2.5`` (case, variant, h), or ``052 - 0.05,0.4`` (h near the load, far).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT))

import _cases_020 as c20  # noqa: E402
from ogr_fem2d.engine import analysis  # noqa: E402
from ogr_fem2d.engine import strength_reduction as sr  # noqa: E402
from ogr_fem2d.engine.compiled import RUST  # noqa: E402
from ogr_fem2d.model import translate  # noqa: E402

OUT = Path(__file__).with_name("estudios_052_056.txt")


def say(text: str) -> None:
    print(text, flush=True)
    with OUT.open("a", encoding="utf-8") as f:
        f.write(text + "\n")


def gibson(h_top: float, h_far: float) -> None:
    case = c20.case(c20.GIBSON)
    comp = case["comparaciones"][0]
    t = time.time()
    m = c20.gibson_052(h_top, h_far)
    e = translate.to_engine(m)
    o = analysis.run(e, RUST)[0]
    s = c20.settlement_052(m, o, comp["x"])
    errors = [1e3 * v / r - 1.0 for v, r in zip(s, comp["valores"])]
    say(f"052 h_top={h_top} h_far={h_far}: {len(e.elements)} T6, "
        + " ".join(f"{1e3 * v:.3f}" for v in s) + " mm; errores "
        + " ".join(f"{100 * x:+.3f}%" for x in errors) + f" ({time.time() - t:.0f} s)")


def ssr(name: str, variant: str, h: float) -> None:
    build = {c20.SEISMIC: c20.seismic_053, c20.SU: c20.su_054, c20.POWER: c20.power_055}
    t = time.time()
    if name == c20.CRACK:
        m = c20.crack_056(h, None if variant == "sin" else
                          ("dry" if variant == "seca" else "filled"))
    else:
        m = build[name](variant.split("-")[0], h)
    if variant.endswith("-sinbl"):
        # without the line search (case 054: its trials failed by it below the collapse)
        from dataclasses import replace
        m = replace(m, solver=replace(m.solver, line_search=False))
    m = translate.mesh(m)
    engine, ins = translate.to_engine(m), translate.ssr_input(m)
    red = sr.run(engine, ins.stage, ins.settings, ins.reduce, ins.elastic, RUST,
                 workers=ins.workers)
    res = red.result
    say(f"{name[:3]} {variant} h={h}: {len(engine.elements)} T6, F = {res.factor}, "
        f"intervalo {res.interval}, {res.reason}, {len(res.trials)} pruebas "
        f"({time.time() - t:.0f} s)")


if __name__ == "__main__":
    case, variant, size = sys.argv[1], sys.argv[2], sys.argv[3]
    if case == "052":
        top, far = (float(x) for x in size.split(","))
        gibson(top, far)
    else:
        name = next(n for n in c20.SSR_CASES if n.startswith(case))
        ssr(name, variant, float(size))
