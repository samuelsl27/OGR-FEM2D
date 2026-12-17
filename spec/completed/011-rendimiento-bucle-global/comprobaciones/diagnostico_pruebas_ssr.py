# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
One trial of the measures of spec 011, I2 (D21), with the whole text of its
failure: why the normal path stopped and why the regularized one did not
converge either. Not a test: what it prints goes to the changelog v0.0.39.

    .venv/Scripts/python spec/completed/011-rendimiento-bucle-global/comprobaciones/diagnostico_pruebas_ssr.py <case> <h> <psi> <factor>

<case>: a prefix of a slope case (019) or ``tschuchnigg``, the model of
spec/completed/009-reduccion-de-resistencia/comprobaciones/estudio_variantes.py
on its mesh of size <h>, with dilatancy <psi> (degrees), the trial with
<factor>, the engine's defaults (the path on) and Rust. ``relaxed`` counts
the relaxations of a trial that converged by the path; a failed one keeps
the increments of its normal path, so it says 0 there.

Author: Samuel Sáez López (UPCT)
"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
HERE = ROOT / "spec/completed/009-reduccion-de-resistencia/comprobaciones"
sys.path[:0] = [str(HERE), str(ROOT), str(ROOT / "tests")]

import estudio_variantes as ev  # noqa: E402
from ogr_fem2d.engine import analysis, strength_reduction as sr  # noqa: E402
from ogr_fem2d.engine.compiled import RUST  # noqa: E402
from ogr_fem2d.model import translate  # noqa: E402

name, h, psi, factor = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
if name != "tschuchnigg":
    import _cases_model as cm
    name = next(n for n in cm.SLOPES if n.startswith(name))
clock = time.perf_counter()
m = translate.mesh(ev.model_of(name, h, psi, False))
engine, ins = translate.to_engine(m), translate.ssr_input(m)
before = None
if ins.stage > 0:
    for k, out in enumerate(analysis.stages(engine, RUST)):
        if k == ins.stage - 1:
            before = out
            break
r = sr.trial(engine, ins.stage, before, factor, ins.reduce, ins.elastic, RUST).row
print(f"{name} h={h} psi={psi} F={factor}: converged={r.converged} regularized={r.regularized} "
      f"reached={r.reached:.3f} iterations={r.iterations} "
      f"relaxed={sum(1 for i in r.increments if i.status == 'relaxed')} "
      f"{time.perf_counter() - clock:.0f} s")
print("   failure:", r.failure)
