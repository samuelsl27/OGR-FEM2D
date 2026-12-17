# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The measures of spec 010, T16, without a criterion (D16: «medido igual y
sin criterio»), with the Rust engine in the processes given:

    python medidas_sin_criterio.py gl5 [--l-over-h 0 0.2 ...] [--workers 16] --out name
    python medidas_sin_criterio.py slp14 [--h 1.5] [--workers 16] --out name

* ``gl5``: Griffiths and Lane (1999), ex. 5 (pp. 397-399, fig. 14): the
  slope of case 019 (2:1, H = 10 m, c = 10 kPa, phi = 20 degrees, gamma =
  20 kN/m3, with its mesh, h = 0.5 m) with a horizontal water table L below
  the crest, all the width of the model, and the water ponded against the
  face under it; F against L/H. G&L do not give gamma/gamma_w; here it is
  20 / 9.81 = 2.04, said. L/H = 1 puts the table on the base: no pressure
  anywhere, so it must be case 019 bit for bit (D16, identity 4).
* ``slp14``: the slope of VER-SLP-14 (Spencer 1969, through Baker 1980): 2:1,
  30 m high, crest at (10, 40) and toe at (70, 10) on 10 m of foundation,
  c' = 10.8 kPa, phi' = 40 degrees, gamma = 18 kN/m3, Ru = 0.5 (u = ru times
  the vertical stress of the column over the point, the core's rule); E and
  nu the nominal ones of G&L (1e5 kPa, 0.3), associated (spec 009, D7); a
  uniform mesh of h (H/20 = 1.5 m by default).

The solution and the search are those of the slope cases (case 019's
«fase» and «ssr»). Each run appends a line to
``estudios_2026-12-06/<out>.txt``, and the runs go to ``<out>.json``.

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

CASE_019 = "019-talud-c-phi-griffiths-lane-ssr"
SLP14 = {"contorno": [[0.0, 0.0], [80.0, 0.0], [80.0, 10.0], [70.0, 10.0], [10.0, 40.0],
                      [0.0, 40.0]],
         "material": {"E": 100000.0, "nu": 0.3, "c": 10.8, "phi": 40.0, "psi": 40.0,
                      "gamma": 18.0, "ssr": True},
         "ru": 0.5}


def gl5_model(l_over_h: float):
    import _cases_model as cm
    from ogr_fem2d.model import model as md
    m = cm.model_slope(CASE_019)
    pts = m.boundaries[0].vertices
    xs, ys = [x for x, _y in pts], [y for _x, y in pts]
    crest, base = max(ys), min(ys)
    level = crest - l_over_h * (crest - base)
    return replace(
        m, summary=replace(m.summary, title=f"G&L ej. 5 sobre el caso 019, L/H = {l_over_h:g}"),
        water_surfaces=(md.WaterSurface("w1", md.WATER_TABLE,
                                        ((min(xs), level), (max(xs), level))),),
        materials=(replace(m.materials[0], pore_pressure=md.WATER_TABLE,
                           water_surfaces=("w1",)),))


def slp14_model(h: float):
    import _cases_model as cm
    from ogr_fem2d.model import model as md
    c = cm.case(CASE_019)["modelo"]
    m = cm.slope(SLP14["contorno"], SLP14["material"], h, c["fase"], c["ssr"],
                 "VER-SLP-14: talud con Ru = 0.5 (Spencer 1969; Baker 1980)")
    return replace(m, materials=(replace(m.materials[0], pore_pressure=md.PORE_RU,
                                         ru=SLP14["ru"]),))


def one(m, workers) -> dict:
    from ogr_fem2d.engine import strength_reduction as sr
    from ogr_fem2d.engine.compiled import RUST
    from ogr_fem2d.model import translate
    clock = time.perf_counter()
    m = translate.mesh(m)
    engine = translate.to_engine(m)
    ins = translate.ssr_input(m)
    red = sr.run(engine, ins.stage, ins.settings, ins.reduce, ins.elastic, RUST,
                 workers=workers)
    res = red.result
    st = engine.stages[0]
    p = st.pore_pressures
    return {"title": m.summary.title, "h": m.mesh_settings.size,
            "elements": len(engine.elements), "factor": res.factor,
            "interval": list(res.interval), "reason": res.reason,
            "pore_pressure_max": None if p is None else max(x for x in p if x == x),
            "ponded_sides": len([e for e in st.edge_loads if e.normal]),
            "trials": [[t.factor, t.converged, t.payload.row.iterations,
                        t.payload.row.failure.split(":")[0]] for t in res.trials],
            "workers": red.workers, "seconds": time.perf_counter() - clock}


def said(r: dict) -> str:
    return (f"{r['title']}: h = {r['h']} ({r['elements']} T6), F = {r['factor']}, "
            f"[{r['interval'][0]}, {r['interval'][1]}] {r['reason']}; u máx "
            f"{r['pore_pressure_max']}, {r['ponded_sides']} lados con embalse; "
            f"{len(r['trials'])} pruebas, {r['workers']} procesos, {r['seconds']:.0f} s")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("gl5", "slp14"))
    ap.add_argument("--l-over-h", nargs="*", type=float,
                    default=[0.0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0])
    ap.add_argument("--h", nargs="*", type=float, default=[1.5])
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    models = ([gl5_model(x) for x in args.l_over_h] if args.what == "gl5" else
              [slp14_model(h) for h in args.h])
    here = Path(__file__).resolve().parent / "estudios_2026-12-06"
    here.mkdir(exist_ok=True)
    out = here / args.out
    results = []
    for m in models:
        r = one(m, args.workers)
        results.append(r)
        print(said(r), flush=True)
        with open(out.with_suffix(".txt"), "a", encoding="utf-8", newline="\n") as f:
            f.write(said(r) + "\n")
    out.with_suffix(".json").write_text(json.dumps(results, indent=1), encoding="utf-8",
                                        newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
