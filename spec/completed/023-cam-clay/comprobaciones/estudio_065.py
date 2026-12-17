# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The study of the steps of case 065 (spec 023, T8), by the protocol its
esperado.json wrote before measuring: n equal substeps per row of the
source, n in the family 1, 2, 4, 8, 16, 32; at the point of the bench, the
largest relative error of q, eps_a and eps_v in the rows of each of the nine
runs against the reference (1000 substeps per row); the case takes the first
n with which the nine meet the tolerance. With ``--specimen n``: the identity
of the point and the specimen of Q8 (the card's element) in the nine runs
with n substeps (minutes).

    python estudio_065.py [--specimen n]      (the results, in estudio_065.txt)

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[4] / "tests"))
sys.path.insert(0, str(HERE.parents[4]))

import _case_065 as case                                 # noqa: E402
from ogr_fem2d.engine import laboratory as lab           # noqa: E402


def steps() -> None:
    tol = case.CASE["tolerancia_relativa"]
    first = None
    for n in case.CASE["escalones"]["familia"]:
        worst = 0.0
        print(f"n = {n}")
        for v, control in case.runs():
            got, ref, _ = case.run(v, control, n)
            e = case.errors(got, ref)
            worst = max(worst, *e)
            print(f"  {v['nombre']:26s} {control:15s} q {100 * e[0]:6.3f} %  eps_a "
                  f"{100 * e[1]:6.3f} %  eps_v {100 * e[2]:6.3f} %")
        ok = worst <= tol
        print(f"  the largest: {100 * worst:.3f} %  {'meets' if ok else 'does not meet'} {100 * tol:g} %")
        if ok and first is None:
            first = n
    print(f"the first n that meets: {first}")


def specimen(n: int) -> None:
    for v, control in case.runs():
        t0 = time.time()
        _g, _r, point = case.run(v, control, n)
        _g, _r, element = case.run(v, control, n, "Q8")
        print(f"  {v['nombre']:26s} {control:15s} identity {lab.compare(point, element):.2e}"
              f"  ({time.time() - t0:.0f} s)", flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--specimen":
        specimen(int(sys.argv[2]))
    else:
        steps()
