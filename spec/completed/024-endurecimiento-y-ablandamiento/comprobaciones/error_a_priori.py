# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The error of the implicit return of D7 in the tests of case 066, estimated
before measuring the program (spec 024, T0b; the tolerance of the case). In
each test the return of D7 reduces to one equation in kappa per step: with
sigma3 fixed (or the volume fixed), the yield condition at the end of the
step gives q (and p) from kappa, and the plastic strain of the step is
d kappa times the flow per unit of kappa AT THE END of the step (the scheme,
tests/_strain_hardening_024.be_drained and be_undrained). This script
compares it with the closed form, for n equal substeps per row: the largest
error of q and of eps_v (p' at constant volume), relative to their largest
absolute value in the test.

    python error_a_priori.py      (the results, in error_a_priori.txt)

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from _comun import CASE, errors, reference, scheme

if __name__ == "__main__":
    for v in CASE["variantes"]:
        ref = reference(v)
        parts = []
        for n in CASE["escalones"]["familia"]:
            eq, et = errors(scheme(v, n), ref)
            parts.append(f"n={n}: {100 * eq:6.2f} % {100 * et:6.2f} %")
        print(f"{v['nombre']:22s} " + "  ".join(parts))
