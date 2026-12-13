# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The error of the implicit return of D9 in the drained triaxial test under
load control, estimated before measuring the program (spec 023, T0b; the
tolerance of case 065). With q and p' given at the end of a step (load
control), the return of D9 gives the volumetric strains exactly (the
hardening and the elastic law are integrated exactly with v frozen) and
the plastic deviatoric strain with the flow direction at the END of the
step: d eps_q^p = d eps_v^p 2 eta_1 / (M^2 - eta_1^2). This script writes
that scheme with the closed form of the rest (tests/_cam_clay_023.py) and
compares it with the reference (1000 steps per row of the closed form), for
n equal substeps per row: the largest relative error of eps_a in the rows.

    python error_a_priori.py      (the results, in error_a_priori.txt)

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

from _comun import CASE, cc, soil


def implicit(s, p0: float, pc0: float, qs, n: int):
    """eps_a at every q of ``qs`` by the scheme of D9 under load control."""
    v = cc.v_initial(s, p0, pc0)
    p, q, pc = p0, 0.0, pc0
    ev = eq = 0.0
    yielded = False
    out = [0.0]
    mm = s.m * s.m
    for a, b in zip(qs, qs[1:]):
        for j in range(1, n + 1):
            qn = a + (b - a) * j / n
            pn = p0 + qn / cc.K_PATH
            dev = s.kappa / v * math.log(pn / p)
            deq = cc._eq_elastic(s, v, p, pn, q, qn, cc.K_PATH)
            on = qn * qn / mm + pn * (pn - pc) >= -cc.ON_SURFACE * pc * pc
            if yielded or on:
                eta = qn / pn
                pcn = pn * (mm + eta * eta) / mm
                if pcn > pc or yielded:
                    devp = (s.lam - s.kappa) / v * math.log(pcn / pc)
                    dev += devp
                    deq += devp * 2.0 * eta / (mm - eta * eta)
                    pc, yielded = pcn, True
            ev += dev
            eq += deq
            v *= math.exp(-dev)
            p, q = pn, qn
        out.append(ev / 3.0 + eq)
    return out


def main() -> None:
    for v in CASE["variantes"]:
        if "carga" not in v["controles"]:
            continue
        s = soil(v)
        rows = cc.drained_rows(s, v["p0"], v["pc0"])
        ref = [r[1] for r in cc.drained(s, v["p0"], v["pc0"], rows, 1000)]
        line = []
        for n in CASE["escalones"]["familia"]:
            got = implicit(s, v["p0"], v["pc0"], rows, n)
            line.append(max(abs(g - r) / abs(r) for g, r in zip(got[1:], ref[1:])))
        print(f"{v['nombre']:26s} " + "  ".join(f"n={n}: {100 * e:6.2f} %" for n, e in
                                                 zip(CASE["escalones"]["familia"], line)))


if __name__ == "__main__":
    main()
