# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The drained triaxial test of Potts and Zdravkovic (1999), §9.7.2 (Table
9.3: v1 = 1.788, lambda = 0.066, kappa = 0.0077, M_J = 0.693, G = 100 p0',
normally consolidated at 200 kPa), whose analytical solution at eps_a = 20 %
the source gives in its Table IX.1: q = 390.1 kPa and eps_v = 5.18 %. A
comparison of our reference (spec 023, D15): the closed form of App. VII.2
with G = g p0' (Eq. VII.18, by quadrature) in 4000 steps of q, with v frozen
in each and updated with v exp(-d eps_v) (D5), or constant (the source's
"specific volume constant over the limits of the integrals", p. 189).

    python potts_972.py      (the results, in potts_972.txt)

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

from scipy.integrate import quad

from _comun import cc

M = 0.693 * math.sqrt(3.0)
LAM, KAPPA, N, G_OVER, P0 = 0.066, 0.0077, 1.788, 100.0, 200.0


def run(update: bool, target: float = 0.20, steps: int = 4000):
    s = cc.Soil(M, LAM, KAPPA, N, g=1.0)                 # g only to pick the branch
    v = cc.v_initial(s, P0, P0)
    qcs = cc.q_critical(s, P0)
    p, q, pc = P0, 0.0, P0
    ev = ea = 0.0
    mm = M * M

    def pc_of(x):
        pp = P0 + x / 3.0
        e = x / pp
        return pp * (mm + e * e) / mm
    last = (0.0, 0.0, 0.0)
    for i in range(1, steps + 1):
        qn = qcs * (1.0 - (1.0 - i / steps) ** 3) * 0.9999
        pn = P0 + qn / 3.0
        pcn = pc_of(qn)
        dev = KAPPA / v * math.log(pn / p) + (LAM - KAPPA) / v * math.log(pcn / pc)
        deq = ((LAM - KAPPA) / v * cc._eq_plastic(s, q / p, qn / pn, 3.0)
               + quad(lambda x: 1.0 / (3.0 * G_OVER * pc_of(x)), q, qn, epsabs=1e-16)[0])
        if ea + dev / 3.0 + deq >= target:
            f = (target - ea) / (dev / 3.0 + deq)
            return q + f * (qn - q), ev + f * dev
        ea += dev / 3.0 + deq
        ev += dev
        if update:
            v *= math.exp(-dev)
        p, q, pc = pn, qn, pcn
    return last


def main() -> None:
    for update in (True, False):
        q, ev = run(update)
        print(f"v {'updated (D5)' if update else 'constant    '}: q = {q:.2f} kPa "
              f"({100 * (q / 390.1 - 1):+.2f} %), eps_v = {100 * ev:.3f} % "
              f"({100 * (ev / 0.0518 - 1):+.2f} %)")


if __name__ == "__main__":
    main()
