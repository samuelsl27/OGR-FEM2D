# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
One trial of case 019 with psi = 0 and H/40 (spec 038, D16; 011-09): whether
it converges with the apex of D2 and D3, and if not why and where.

    .venv/Scripts/python <this folder>/prueba_019_h40.py <factor> [h]

Not a test: a trial takes from minutes to more than an hour.

Author: Samuel Sáez López
"""
import copy
import sys
import time
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "ogr_fem2d").is_dir())
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

import _cases_model as cm  # noqa: E402
from ogr_fem2d.engine import strength_reduction as sr  # noqa: E402
from ogr_fem2d.engine.compiled import RUST  # noqa: E402
from ogr_fem2d.model import translate  # noqa: E402

factor, h = float(sys.argv[1]), float(sys.argv[2]) if len(sys.argv) > 2 else 0.25
name = next(n for n in cm.SLOPES if n.startswith("019"))
real = cm.case
cm.case = lambda n: (lambda c: (c["modelo"]["material"].update(psi=0.0), c)[1])(
    copy.deepcopy(real(n)))
clock = time.perf_counter()
m = translate.mesh(cm.model_slope(name, h))
engine, ins = translate.to_engine(m), translate.ssr_input(m)
r = sr.trial(engine, ins.stage, None, factor, ins.reduce, ins.elastic, RUST).row
print(f"019 psi=0 h={h} ({len(m.mesh.elements)} T6) F={factor}: converged={r.converged} "
      f"regularized={r.regularized} reached={r.reached:.4f} iterations={r.iterations} "
      f"cause={r.cause!r} place={r.place} element={r.element} "
      f"{time.perf_counter() - clock:.0f} s", flush=True)
print("   failure:", r.failure, flush=True)
print("   last increments:", [tuple(i)[:4] for i in r.increments][-5:], flush=True)
