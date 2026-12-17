# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The A/B cost of the stage loop of spec 007 against that of v0.0.15 (spec
007, T10; the non-functional requirement of spec.md: "cualquier cambio del
bucle se mide A/B en el mismo proceso, como en la spec 001"). Not a test.

    .venv/Scripts/python spec/completed/007-convergencia-y-colapso/comprobaciones/coste_ab.py [<repetitions>]

A is ``engine/reference/solver.py`` as v0.0.15 left it (commit c719eae, the
last change before spec 007), read from git and loaded as a module of the
same package; B is the one of now. Both drive the same Rust variant, in the
same process, alternately, on the same problems with the same settings
(equal steps, no line search, no progress: what v0.0.15 could do). For each
problem: the smallest time of each over the repetitions, their ratio, and
whether the displacements are the same bit for bit.

The problems: case 002 with psi = 0 on 8 x 32 and with psi = 30 on 16 x 64,
its settings (5 steps, 1e-10, 25 iterations); the 21 m ring on 12 x 4 with
psi = 30 and 3 cuts allowed; and the hole of case 002 on 16 x 64 in
elasticity, one step (where the loop is a smaller share of the time).
"""
from __future__ import annotations

import math
import subprocess
import sys
import time
import types
from pathlib import Path

import numpy as np

_ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(_ROOT), str(_ROOT / "tests")]

import _hole  # noqa: E402
from ogr_fem2d.engine.compiled import RUST  # noqa: E402
from ogr_fem2d.engine.reference import mohr_coulomb as mc  # noqa: E402
from ogr_fem2d.engine.reference import solver as now  # noqa: E402
from ogr_fem2d.engine.reference.elastic import Elastic  # noqa: E402

BEFORE = "c719eae"                       # Spec 002, T6: the solver of v0.0.15
closed = _hole.closed


def old_solver() -> types.ModuleType:
    source = subprocess.run(["git", "show", f"{BEFORE}:ogr_fem2d/engine/reference/solver.py"],
                            cwd=_ROOT, capture_output=True, text=True, encoding="utf-8",
                            check=True).stdout
    module = types.ModuleType("ogr_fem2d.engine.reference._solver_v0015")
    module.__package__ = "ogr_fem2d.engine.reference"
    module.__file__ = f"<git {BEFORE}>"
    sys.modules[module.__name__] = module
    exec(compile(source, module.__file__, "exec"), module.__dict__)
    return module


def problems():
    mc0 = mc.MohrCoulomb(closed.E, closed.NU, closed.COH, closed.PHI, 0.0)
    mc30 = mc.MohrCoulomb(closed.E, closed.NU, closed.COH, closed.PHI, math.radians(30.0))
    return [("002, psi = 0, 8 x 32, 5 steps", (100.0, 32, 8, 1.69 ** 0.25), mc0, 5, 0),
            ("002, psi = 30, 16 x 64, 5 steps", (100.0, 64, 16, 1.69 ** 0.125), mc30, 5, 0),
            ("ring 21 m, psi = 30, 12 x 4, 5 steps, 3 cuts", (21.0, 4, 12, 1.0), mc30, 5, 3),
            ("002 hole in elasticity, 16 x 64, 1 step", (100.0, 64, 16, 1.69 ** 0.125),
             Elastic(closed.E, closed.NU), 1, 0)]


def main(repetitions: int):
    old = old_solver()
    print(f"A: solver.py of {BEFORE} (v0.0.15); B: the one of now; Rust variant; "
          f"the smallest of {repetitions} runs each, alternating", flush=True)
    for label, mesh_args, material, steps, cuts in problems():
        mesh, model = _hole.model(*mesh_args, material)
        start = [_hole.FIELD] * (3 * len(mesh.elements))
        load = [0.0] * (2 * len(mesh.nodes))
        times = {"A": [], "B": []}
        ends = {}
        for _ in range(repetitions):
            for name, module in (("A", old), ("B", now)):
                model_of = module.Model(model.nodes, model.elements, model.materials,
                                        model.restrained, model.analysis)
                t = time.perf_counter()
                result = module.solve_stage(model_of, start, load, steps, 1e-10, 25, cuts, RUST)
                times[name].append(time.perf_counter() - t)
                ends[name] = np.array(result.displacement)
        a, b = min(times["A"]), min(times["B"])
        same = np.array_equal(ends["A"], ends["B"])
        print(f"  {label}: A {a:.3f} s, B {b:.3f} s, B / A = {b / a:.3f}; "
              f"{'the same bit for bit' if same else 'DIFFERENT: %.1e' % np.abs(ends['A'] - ends['B']).max()}",
              flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 5)
