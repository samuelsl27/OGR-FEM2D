# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The mesh studies of cases 016 to 021 (spec 009, part D, T20 to T22; D16):
the strength reduction of each case, variant, family and size h, with the
settings of its esperado.json and the Rust engine, in the processes given.

For each one: the elements, the factor, the interval, why the search
stopped, the errors of the two ends of the interval against the expected
factor, whether the whole interval is within the case's tolerance, the
trials (and the reason of those that did not converge) and the seconds.
Written as it goes to ``<out>.txt`` (one block per run) and at the end to
``<out>.json``.

    python estudio_malla.py <case-prefix> [--workers 16] [--h 0.5 0.25] [--families A B]
                                          [--out name]

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import argparse
import os
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

#: the meshes of the studies (the esperado.json, "estudios.malla"): family -> h
FOOTING_H = {"A": (0.5, 0.25, 0.125), "B": (0.5, 0.25)}
SLOPE_H = {"018": {"A": (2.0, 1.0, 0.5), "B": (1.4, 0.7)},
           "019": {"A": (2.0, 1.0, 0.5), "B": (1.4, 0.7)},
           "020": {"A": (2.0, 1.0, 0.5), "B": (1.4, 0.7)},
           "021": {"A": (4.0, 2.0, 1.0), "B": (2.8, 1.4)}}


def runs(prefix: str, families, hs):
    """(case, variant, family, h, expected F, tolerance) of the study."""
    import _cases_model as cm
    name = next(n for n in cm.SSR_FOOTINGS + cm.SLOPES if n.startswith(prefix))
    case = cm.case(name)
    tol = case["tolerancia_relativa"]
    out = []
    if name in cm.SSR_FOOTINGS:
        for fam in families:
            for h in (hs or FOOTING_H[fam]):
                for v in case["variantes"]:
                    out.append((name, v["id"], fam, h, v["F"], tol))
    else:
        table = SLOPE_H[prefix[:3]]
        for fam in families:
            for h in (hs or table[fam]):
                out.append((name, None, fam, h, case["valor_esperado"]["valor"], tol))
    return out


def model_of(name, variant, family, h):
    import _cases_model as cm
    if name in cm.SSR_FOOTINGS:
        return cm.model_ssr_footing(name, variant, h, family)
    return cm.model_slope(name, h)


def one(name, variant, family, h, expected, tol, workers) -> dict:
    from ogr_fem2d.engine import strength_reduction as sr
    from ogr_fem2d.engine.compiled import RUST
    from ogr_fem2d.model import translate
    clock = time.perf_counter()
    m = translate.mesh(model_of(name, variant, family, h))
    engine = translate.to_engine(m)
    ins = translate.ssr_input(m)
    meshed = time.perf_counter() - clock
    red = sr.run(engine, ins.stage, ins.settings, ins.reduce, ins.elastic, RUST,
                 workers=workers)
    res = red.result
    lo, hi = res.interval
    err = [None if x is None else x / expected - 1.0 for x in (lo, hi)]
    whole = all(e is not None and abs(e) <= tol for e in err)
    return {"case": name, "variant": variant, "family": family, "h": h,
            "elements": len(engine.elements), "expected": expected, "tolerance": tol,
            "factor": res.factor, "interval": [lo, hi], "reason": res.reason,
            "errors": err, "within": whole, "trials": [
                [t.factor, t.converged, t.payload.row.iterations,
                 t.payload.row.failure.split(":")[0]] for t in res.trials],
            "computed": res.computed, "batches": res.batches, "workers": red.workers,
            "asked": red.asked, "cut": red.cut, "broken": red.broken,
            "memory_gib": None if red.memory is None else red.memory / 1024 ** 3,
            "blas_threads": (os.environ.get("OPENBLAS_NUM_THREADS", "")
                             or getattr(sr, "BLAS_THREADS", {}).get("OPENBLAS_NUM_THREADS", "")),
            "seconds": time.perf_counter() - clock, "mesh_seconds": meshed}


def said(r: dict) -> str:
    e = ", ".join("-" if x is None else f"{100 * x:+.3f} %" for x in r["errors"])
    lines = [f"{r['case']} {r['variant'] or ''} familia {r['family']} h = {r['h']} "
             f"({r['elements']} T6): F = {r['factor']}, [{r['interval'][0]}, {r['interval'][1]}] "
             f"{r['reason']}; errores {e} -> "
             f"{'CUMPLE' if r['within'] else 'NO CUMPLE'} ({100 * r['tolerance']:.1f} %); "
             f"{len(r['trials'])} pruebas ({r['computed']} calculadas en {r['batches']} tandas, "
             f"{r['workers']} procesos), {r['seconds']:.0f} s"
             + (f"; pedidos {r['asked']}, recortes {r['cut']}, roturas {r['broken']}, "
                f"pico {r['memory_gib']:.2f} GiB por proceso, hilos BLAS "
                f"{r['blas_threads'] or 'por defecto'}" if r.get("memory_gib") else "")]
    for f, ok, its, why in r["trials"]:
        lines.append(f"    F = {f:.6g}: {'converge' if ok else 'no converge'} ({its} it){'' if ok else ' ' + why}")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("prefix")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--families", nargs="*", default=["A", "B"])
    ap.add_argument("--h", nargs="*", type=float, default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    here = Path(__file__).resolve().parent / "estudios_2026-12-05"
    here.mkdir(exist_ok=True)
    out = here / (args.out or f"{args.prefix}_estudio")
    results = []
    for spec in runs(args.prefix, args.families, args.h):
        r = one(*spec, workers=args.workers)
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
