# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
Spec 038, T1: what the stiffness of the Mohr-Coulomb apex does to the
iterations (medidas_t1.txt has what came out, 2026-12-29).

    estudio_vertice.py ALPHA 054 VARIANT C TIMES_H F [F ...]
        trials of the strength reduction of case 054, its fill with cohesion C
        (kPa) on a mesh TIMES_H times that of the case
    estudio_vertice.py ALPHA str06 H [DIP ...]
        case 031 (STR-06) by displacement: the mean pressure on top over
        Jaeger's strength, at 0.5, 1, 1.5 and 2 times the estimated failure
    estudio_vertice.py ALPHA anillo PSI STEPS
        the ring of case 002, on its 16 x 64 mesh
    estudio_vertice.py ALPHA modelo FILE.ogrfem2d
        the stages of a model

ALPHA is a number, ``inf`` (no stiffness, as before the v0.0.184) or ``motor``
(the engine as it is, in Rust). With a number it runs the NumPy variant, whose
alpha is read when it is used; the one of Rust is compiled.

Run it from the root of the repository with the .venv of the project.

Author: Samuel Sáez López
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

from ogr_fem2d.engine import analysis, strength_reduction as sr  # noqa: E402
from ogr_fem2d.engine.compiled import RUST  # noqa: E402
from ogr_fem2d.engine.reference import mohr_coulomb as mc  # noqa: E402
from ogr_fem2d.engine.reference import solver  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import ogr_file, translate  # noqa: E402


def variant_of(alpha: str):
    if alpha == "motor":
        return RUST
    from poc.vectorized import NUMPY
    mc.APEX_ALPHA = 1e300 if alpha == "inf" else float(alpha)
    return NUMPY


def meshed(m):
    return translate.mesh(m) if m.mesh is None else m


def case_054(variant, name, cohesion, times_h, *factors):
    import _cases_020 as c20
    h = c20.case(c20.SU)["modelo"]["malla"]["h"]
    m = c20.su_054(name, float(times_h) * h)
    m = meshed(replace(m, materials=tuple(replace(x, cohesion=float(cohesion)) if x.id == "fill"
                                          else x for x in m.materials)))
    engine, ins = translate.to_engine(m), translate.ssr_input(m)
    for f in map(float, factors):
        t = time.time()
        row = sr.trial(engine, ins.stage, None, f, ins.reduce, ins.elastic, variant).row
        yield (f"F {f}: {'converges' if row.converged else 'fails'} at {row.reached}, "
               f"{row.iterations} iterations, u {row.displacement}, {time.time() - t:.0f} s "
               f"{row.failure or ''}")


def str06(variant, h, *dips):
    import test_cases_030_033_v0057 as t
    case = json.loads(json.dumps(t._case("031-columna-con-junta-plano-de-debilidad")))
    case["modelo"]["malla"]["h"] = float(h)
    d, geo = case["modelo"]["str06"], case["modelo"]["geometria"]
    for v in case["variantes"]:
        if not v["nombre"].startswith("str06") or (dips and str(v["buzamiento"]) not in dips):
            continue
        m, s1, _unit = t._column_031(case, v)
        fail = s1 * geo["alto"] / (1000 * d["roca"]["E"]) + s1 / (1000 * d["junta"]["kn"])
        m = translate.mesh(replace(m, loads=(), mesh=None, conditions=m.conditions + (
            md.Condition(md.DISPLACEMENT, m.loads[0].span, uy=-fail, factors=(0.5, 1.0, 1.5, 2.0)),)))
        top = [n for n, (_x, y) in enumerate(m.mesh.nodes) if abs(y - geo["alto"]) < 1e-9]
        got, why = [], ""
        try:
            for out in analysis.stages(translate.to_engine(m), variant):
                got.append(round(-sum(out.reactions.get(n, (0, 0))[1] for n in top)
                                 / geo["ancho"] / s1, 5))
        except solver.INCREMENT_FAILURES as err:
            why = f"{type(err).__name__}: {err}"
        yield f"dip {v['buzamiento']}: {got} {why}"


def ring(variant, psi, steps):
    import _hole
    c = _hole.closed
    law = mc.MohrCoulomb(c.E, c.NU, c.COH, c.PHI, math.radians(float(psi)))
    try:
        _mesh, r = _hole.excavate(100.0, 64, 16, 1.69 ** (1 / 8), law, int(steps), 1e-10, 25,
                                  max_cuts=4, variant=variant)
        yield f"converges, {len(r.history)} iterations, {r.cuts} cuts"
    except solver.INCREMENT_FAILURES as err:
        yield f"{type(err).__name__} at {err.reached}: {err}"


def model(variant, path):
    m = meshed(ogr_file.read(path))
    k = 0
    try:
        for k, out in enumerate(analysis.stages(translate.to_engine(m), variant), start=1):
            yield (f"stage {k}: {len(out.history)} iterations, {out.cuts} cuts, u "
                   f"{max(map(abs, out.displacement)):.6g}, apex without dilatancy "
                   f"{out.apex_without_dilatancy}")
    except solver.STAGE_FAILURES as err:
        yield f"stage {k + 1} fails at {getattr(err, 'reached', None)}: {err}"


if __name__ == "__main__":
    alpha, what, *rest = sys.argv[1:]
    run = {"054": case_054, "str06": str06, "anillo": ring, "modelo": model}[what]
    for line in run(variant_of(alpha), *rest):
        print(f"alpha {alpha} {what} {' '.join(Path(x).name for x in rest[:3])} | {line}", flush=True)
