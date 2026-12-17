# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The analytical columns of the reference program's manual (tables 13.2-13.6,
the card VER-STR-13; kept in case 065's esperado.json as a comparison)
against the closed form of Potts and Zdravkovic (1999), App. VII.2, one
step per row with v of D5 (spec 023, D4): with lambda = 0.066 and kappa =
0.0077 (their Table 9.3) and with the manual's printed 0.077 and 0.0066.
The rows of q: ours (tests/_cam_clay_023.drained_rows), their largest
difference with the printed ones; the strains: the largest relative
difference in eps_a and in eps_v (eps_v relative to its largest value).

    python tabla_del_manual.py      (the results, in tabla_del_manual.txt)

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from _comun import CASE, cc, soil


def main() -> None:
    for lam, kappa in ((0.066, 0.0077), (0.077, 0.0066)):
        print(f"lambda = {lam}, kappa = {kappa}")
        for v in CASE["variantes"]:
            s = soil(v, lam, kappa)
            an = v["manual_AN"]
            rows = cc.drained_rows(soil(v), v["p0"], v["pc0"])     # the source's rows
            ref = cc.drained(s, v["p0"], v["pc0"], rows, 1)
            dq = max(abs(a - b) for a, b in zip(rows, an["q"]))
            big = max(abs(x) for x in an["eps_v"])
            ea = max(abs(r[1] - a) / abs(a) for r, a in zip(ref[1:], an["eps_a"][1:]))
            ev = max(abs(r[2] - a) / big for r, a in zip(ref[1:], an["eps_v"][1:]))
            print(f"  {v['nombre']:26s} v0 = {ref[0][4]:.4f}  rows {len(rows)}, q within "
                  f"{dq:.3f} kPa  eps_a {100 * ea:6.2f} %  eps_v {100 * ev:6.2f} %")


if __name__ == "__main__":
    main()
