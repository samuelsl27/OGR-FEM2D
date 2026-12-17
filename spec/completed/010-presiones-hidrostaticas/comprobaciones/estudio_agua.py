# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The measures of spec 010, part D (T14 to T16), on the slopes with water:
cases 022 (both variants) and 023, with the settings of their esperado.json
and the Rust engine, in the processes given.

    python estudio_agua.py 022 [--variants a b] [--families A B] [--h 0.4572]
                               [--iterations 200] [--cuts 8] [--deeper 4.572]
                               [--workers 16] --out name
    python estudio_agua.py 023 ...

* without ``--h``, the sizes of each family of the case (its esperado.json,
  «modelo.malla.familias»);
* ``--iterations`` and ``--cuts``: the sensitivity of F to the settings of
  the solution (the case's are those of the program: 50 and 4);
* ``--deeper``: metres added under the foundation (022, «estudios.dominio»:
  30 ft instead of 15, so 4.572 m).

For each run: the elements, the factor, the interval, why the search
stopped, the errors of the two ends against the expected factor, whether
the whole interval is within the case's tolerance, the trials and the
seconds; appended as it goes to ``estudios_2026-12-06/<out>.txt``, and the
runs at the end to ``<out>.json``.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

#: the meshes of the studies (the esperado.json, «modelo.malla.familias»): family -> h
SIZES = {"022": {"A": (1.8288, 0.9144, 0.4572), "B": (1.28016, 0.64008)},
         "023": {"A": (4.0, 2.0, 1.0), "B": (2.8, 1.4)}}


def one(name, variant, family, h, iterations, cuts, deeper, workers) -> dict:
    import _cases_model as cm
    from ogr_fem2d.engine import strength_reduction as sr
    from ogr_fem2d.engine.compiled import RUST
    from ogr_fem2d.model import translate
    case = cm.case(name)
    expected, tol = case["valor_esperado"]["valor"], case["tolerancia_relativa"]
    clock = time.perf_counter()
    m = cm.model_wet_slope(name, variant, h, deeper)
    s = m.solver
    m = replace(m, solver=replace(s, max_iterations=iterations or s.max_iterations,
                                  max_cuts=s.max_cuts if cuts is None else cuts))
    m = translate.mesh(m)
    engine = translate.to_engine(m)
    ins = translate.ssr_input(m)
    meshed = time.perf_counter() - clock
    red = sr.run(engine, ins.stage, ins.settings, ins.reduce, ins.elastic, RUST,
                 workers=workers)
    res = red.result
    lo, hi = res.interval
    err = [None if x is None else x / expected - 1.0 for x in (lo, hi)]
    return {"case": name, "variant": variant, "family": family, "h": h, "deeper": deeper,
            "iterations": m.solver.max_iterations, "cuts": m.solver.max_cuts,
            "elements": len(engine.elements), "expected": expected, "tolerance": tol,
            "factor": res.factor, "interval": [lo, hi], "reason": res.reason, "errors": err,
            "within": all(e is not None and abs(e) <= tol for e in err),
            "trials": [[t.factor, t.converged, t.payload.row.iterations,
                        t.payload.row.failure.split(":")[0]] for t in res.trials],
            "computed": res.computed, "batches": res.batches, "workers": red.workers,
            "seconds": time.perf_counter() - clock, "mesh_seconds": meshed}


def said(r: dict) -> str:
    e = ", ".join("-" if x is None else f"{100 * x:+.3f} %" for x in r["errors"])
    extra = []
    if r["deeper"]:
        extra.append(f"cimiento {r['deeper']} m más hondo")
    extra.append(f"{r['iterations']} it., {r['cuts']} particiones")
    lines = [f"{r['case'][:3]} {r['variant'] or ''} familia {r['family'] or '-'} h = {r['h']} "
             f"({r['elements']} T6; {'; '.join(extra)}): F = {r['factor']}, "
             f"[{r['interval'][0]}, {r['interval'][1]}] {r['reason']}; errores {e} -> "
             f"{'CUMPLE' if r['within'] else 'NO CUMPLE'} ({100 * r['tolerance']:.1f} %); "
             f"{len(r['trials'])} pruebas ({r['computed']} calculadas en {r['batches']} tandas, "
             f"{r['workers']} procesos), {r['seconds']:.0f} s"]
    for f, ok, its, why in r["trials"]:
        lines.append(f"    F = {f:.6g}: {'converge' if ok else 'no converge'} ({its} it)"
                     f"{'' if ok else ' ' + why}")
    return "\n".join(lines)


def main(argv=None) -> int:
    import _cases_model as cm
    ap = argparse.ArgumentParser()
    ap.add_argument("prefix", choices=sorted(SIZES))
    ap.add_argument("--variants", nargs="*", default=None)
    ap.add_argument("--families", nargs="*", default=["A", "B"])
    ap.add_argument("--h", nargs="*", type=float, default=None)
    ap.add_argument("--iterations", type=int, default=None)
    ap.add_argument("--cuts", type=int, default=None)
    ap.add_argument("--deeper", type=float, default=0.0)
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    name = next(n for n in cm.WET_SLOPES if n.startswith(args.prefix))
    case = cm.case(name)
    variants = args.variants or [v["id"] for v in case.get("variantes") or []] or [None]
    runs = ([(None, h) for h in args.h] if args.h else
            [(f, h) for f in args.families for h in SIZES[args.prefix][f]])
    here = Path(__file__).resolve().parent / "estudios_2026-12-06"
    here.mkdir(exist_ok=True)
    out = here / args.out
    results = []
    for family, h in runs:
        for v in variants:
            r = one(name, v, family, h, args.iterations, args.cuts, args.deeper, args.workers)
            results.append(r)
            text = said(r)
            print(text, flush=True)
            with open(out.with_suffix(".txt"), "a", encoding="utf-8", newline="\n") as f:
                f.write(text + "\n")
    out.with_suffix(".json").write_text(json.dumps(results, indent=1), encoding="utf-8",
                                        newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
