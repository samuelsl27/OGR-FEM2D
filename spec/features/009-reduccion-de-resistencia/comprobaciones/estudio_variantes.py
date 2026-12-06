# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The measures of spec 009, T21 and T22, on the slopes with the mesh of each
case (the owner's decision of 2026-12-06: the finest of family A): what the
cases' esperado.json ask in «estudios» without a criterion, and D7.

    python estudio_variantes.py <case-prefix> --h 0.5 [--iterations 200] [--cuts 8]
                                [--psi 0] [--wide] [--workers 16] [--out name]
    python estudio_variantes.py tschuchnigg --h 0.5 --psi 0

* ``--iterations`` and ``--cuts``: the sensitivity of F to the settings of
  the solution (the case's are those of the program: 50 and 4);
* ``--psi``: the dilatancy angle, in degrees (019 and the slope of
  Tschuchnigg et al. 2015 with psi = 0, D7);
* ``--wide``: case 018 with a crest and a toe of 4 H instead of 2 H (its
  «estudios.dominio»: Taylor's chart is for platforms without end);
* ``tschuchnigg``: the homogeneous slope of Tschuchnigg et al. (2015b), as
  Sysala et al. (2021), §8.2, Fig. 1 and Table 1, give it: 45 degrees, a
  height of 10 m on a foundation of 10 m, 15 m of toe and 15 m of crest,
  phi = 45 degrees, c = 6 kPa, gamma = 20 kN/m3, E = 40 MPa, nu = 0.3; not a
  validation case (spec 009, «Lo que no es validación y se mide igual»);
  the vertical dimensions are read from the labels of the figure (10, 10,
  10): the foundation and the slope, 20 m on the side of the crest.

Each run appends a line to estudios_2026-12-05/<out>.txt with the factor, the
interval, the reason and the trials, and writes the runs to <out>.json.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

#: 018 with a crest and a toe of 4 H (H = 10 m): 40 m of crest, the slope of 20 m, 40 m of toe
WIDE_018 = [[0.0, 0.0], [100.0, 0.0], [100.0, 10.0], [60.0, 10.0], [40.0, 20.0], [0.0, 20.0]]
TSCHUCHNIGG = {"contorno": [[0.0, 0.0], [40.0, 0.0], [40.0, 20.0], [25.0, 20.0], [15.0, 10.0],
                            [0.0, 10.0]],
               "E": 40000.0, "nu": 0.3, "c": 6.0, "phi": 45.0, "gamma": 20.0}


def model_of(name: str, h: float, psi, wide: bool):
    import _cases_model as cm
    real = cm.case

    def case(n):
        c = copy.deepcopy(real(n if n != "tschuchnigg" else cm.SLOPES[1]))
        if n == "tschuchnigg":
            c["modelo"]["geometria"]["contorno"] = TSCHUCHNIGG["contorno"]
            mat = c["modelo"]["material"]
            for k in ("E", "nu", "c", "phi", "gamma"):
                mat[k] = TSCHUCHNIGG[k]
            mat["psi"] = TSCHUCHNIGG["phi"]                         # associated unless --psi
        if wide:
            c["modelo"]["geometria"]["contorno"] = WIDE_018
        if psi is not None:
            c["modelo"]["material"]["psi"] = psi
        return c

    cm.case = case
    try:
        if name == "tschuchnigg":
            cm._SSR_TITLES.setdefault(name, "Talud de Tschuchnigg et al. (2015)")
        return cm.model_slope(name, h)
    finally:
        cm.case = real


def one(name, h, iterations, cuts, psi, wide, workers) -> dict:
    from ogr_fem2d.engine import strength_reduction as sr
    from ogr_fem2d.engine.compiled import RUST
    from ogr_fem2d.model import translate
    clock = time.perf_counter()
    m = model_of(name, h, psi, wide)
    s = m.solver
    m = replace(m, solver=replace(s, max_iterations=iterations or s.max_iterations,
                                  max_cuts=s.max_cuts if cuts is None else cuts))
    m = translate.mesh(m)
    engine, ins = translate.to_engine(m), translate.ssr_input(m)
    red = sr.run(engine, ins.stage, ins.settings, ins.reduce, ins.elastic, RUST,
                 workers=workers or ins.workers)
    res = red.result
    return {"case": name, "h": h, "elements": len(engine.elements),
            "iterations": m.solver.max_iterations, "cuts": m.solver.max_cuts,
            "psi": m.materials[0].psi, "phi": m.materials[0].phi, "wide": wide,
            "factor": res.factor, "interval": list(res.interval), "reason": res.reason,
            "trials": [[t.factor, t.converged, t.payload.row.iterations,
                        t.payload.row.reached, t.payload.row.failure.split(":")[0]]
                       for t in res.trials],
            "computed": res.computed, "batches": res.batches, "workers": red.workers,
            "memory_gib": None if red.memory is None else red.memory / 1024 ** 3,
            "seconds": time.perf_counter() - clock}


def said(r: dict) -> str:
    lo, hi = r["interval"]
    lines = [f"{r['case']} h = {r['h']} ({r['elements']} T6), {r['iterations']} it., "
             f"{r['cuts']} particiones, psi = {r['psi']:g} (phi = {r['phi']:g})"
             f"{', dominio de 4H' if r['wide'] else ''}: F = {r['factor']}, [{lo}, {hi}] "
             f"{r['reason']}; {len(r['trials'])} pruebas ({r['computed']} calculadas en "
             f"{r['batches']} tandas, {r['workers']} procesos), {r['seconds']:.0f} s"]
    for f, ok, its, reached, why in r["trials"]:
        lines.append(f"    F = {f:.6g}: {'converge' if ok else 'no converge'} ({its} it)"
                     + ("" if ok else f" {why}, llega a {reached:.3f}"))
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("prefix")
    ap.add_argument("--h", type=float, nargs="+", required=True)
    ap.add_argument("--iterations", type=int, default=None)
    ap.add_argument("--cuts", type=int, default=None)
    ap.add_argument("--psi", type=float, default=None)
    ap.add_argument("--wide", action="store_true")
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    if args.prefix == "tschuchnigg":
        name = "tschuchnigg"
    else:
        import _cases_model as cm
        name = next(n for n in cm.SLOPES if n.startswith(args.prefix))
    here = Path(__file__).resolve().parent / "estudios_2026-12-05"
    out = here / args.out
    results = []
    for h in args.h:
        r = one(name, h, args.iterations, args.cuts, args.psi, args.wide, args.workers)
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
