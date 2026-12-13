# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The mesh and step study of the footings of cases 063 and 064 (spec 022, T18
and T19), by the protocol their esperado.json wrote before measuring: the
family of tests/_footings_022.py (r refines it), one step per increment of
the source (the case) and four (its variant); the settlement of the centre
of the footing after every increment, in m (064: from the end of the stage
of gravity), the largest number of iterations of a step and the time. With
the step of the calculation of D33 (v0.0.96).

    python estudio_063_064.py <063|064> <r> <steps>

The results, in estudio_063_064.txt.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[4] / "tests"))
sys.path.insert(0, str(HERE.parents[4]))

import _footings_022 as footings                       # noqa: E402
from ogr_fem2d.engine import analysis                  # noqa: E402

CASES = {"063": "063-zapata-circular-arcilla-duncan-chang",
         "064": "064-zapata-modelo-arena-duncan-chang"}


def study(which: str, r: int, steps: int) -> None:
    name = CASES[which]
    c = footings.case(name)
    build = footings.model_063 if which == "063" else footings.model_064
    model, body = build(c, r, steps)
    centre = body.node(0.0, 0.0)
    iterations = [0]

    def heard(_k, it):
        iterations[0] = max(iterations[0], it.iteration)
    t = time.time()
    out, start = [], None
    try:
        for k, o in enumerate(analysis.stages(model, progress=heard)):
            v = -o.displacement[2 * centre + 1]
            if which == "064":
                if k == 0:
                    start = v
                    continue
                v -= start
            out.append(v)
    except Exception as err:                       # noqa: BLE001 - said in the output
        print("FAIL", type(err).__name__, str(err)[:200])
    print(which, "r", r, "steps", steps, "elements", len(body.elements),
          "max_it", iterations[0], "t", round(time.time() - t))
    print(" ".join(f"{x:.6f}" for x in out))


if __name__ == "__main__":
    study(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
