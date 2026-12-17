# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The study of the steps of case 066 (spec 024, T8; D15): the point of the
bench with n = 1, 2, 4, ..., 64 steps per row against the closed form of
the source's equations, in the eight tests; the case keeps the first n with
which all eight meet the tolerance in every row (rule 9). With
``--specimen n``, the identity of the point and the specimen of Q8 with n
steps per row in the eight tests.

    python estudio_066.py                 (estudio_066.txt)
    python estudio_066.py --specimen 32   (estudio_066_probeta.txt)

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import sys

import _comun                                              # noqa: F401  (the paths)
import _case_066 as case                                   # noqa: E402
from ogr_fem2d.engine import laboratory as lab             # noqa: E402

if __name__ == "__main__":
    tol = case.CASE["tolerancia_relativa"]
    if len(sys.argv) > 2 and sys.argv[1] == "--specimen":
        n = int(sys.argv[2])
        for v in case.CASE["variantes"]:
            if v["ensayo"] == "volumen_constante":
                # the two directions under strain: every node of the specimen is
                # imposed and the engine has no free degree of freedom (the bench,
                # spec 022; a finding of spec 024, not changed here)
                print(f"{v['nombre']:22s} n={n}: la probeta no se puede calcular (las dos "
                      "direcciones en deformacion: ningun grado de libertad libre)")
                continue
            point = case.run(v, n)[2]
            element = case.run(v, n, "Q8")[2]
            print(f"{v['nombre']:22s} n={n}: punto y probeta de Q8 a {lab.compare(point, element):.2e}")
        sys.exit(0)
    first = None
    for n in case.CASE["escalones"]["familia"]:
        worst = 0.0
        parts = []
        for v in case.CASE["variantes"]:
            got, ref, _ = case.run(v, n)
            eq, et = case.errors(got, ref)
            worst = max(worst, eq, et)
            parts.append(f"{100 * max(eq, et):5.2f}")
        ok = worst <= tol
        print(f"n={n:3d}  peor {100 * worst:6.2f} %  {'cumple' if ok else 'no cumple'}   "
              + " ".join(parts), flush=True)
        if ok and first is None:
            first = n
    print(f"el caso: n = {first}")
