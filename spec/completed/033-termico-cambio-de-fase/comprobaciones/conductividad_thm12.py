# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The conductivity of case 087 (VER-THM-12, Johansen's part), outside the
program (spec 033, ampliación, D28).

Johansen's model, typed from Côté and Konrad (2005), Can. Geotech. J. 42,
443-458, who cite Johansen (1975): K_e = 0.7 log S_r + 1 for (unfrozen) medium
and fine sands, Eq. (4), and log S_r + 1 for fine-grained soils, Eq. (5), p.
445 (0 at S_r = 0, where log is -inf); k_sat = k_s^(1-n) k_w^n, Eq. (14); k_s
from the quartz, 7.7^q 2.0^(1-q) for q > 0.2 and 7.7^q 3.0^(1-q) below, Eq.
(27), p. 448; and k_dry of a natural soil, (0.135 rho_d + 64.7) / (2700 -
0.947 rho_d), rho_d in kg/m3 (Dai et al. 2019, Eq. 4, with rho_d in g/cm3; the
reference's T12, Eq. 3.2). k_w = 0.6 W/m/C. The four soils of the sheet (Table
12.1); unfrozen, at 20 C.

Run: python conductividad_thm12.py; writes conductividad_thm12.txt.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from pathlib import Path

SOILS = {"arena_1": dict(n=0.407, texture="coarse", q=0.74, rho_d=1600.0),
         "arena_2": dict(n=0.407, texture="coarse", q=0.51, rho_d=1600.0),
         "franco_limoso": dict(n=0.5074, texture="fine", q=0.47, rho_d=1330.0),
         "franco_arcillo_limoso": dict(n=0.518519, texture="fine", q=0.36, rho_d=1300.0)}
KW = 0.6
SATURATIONS = [round(0.1 * i, 1) for i in range(11)]


def conductivity(n, texture, q, rho_d, s):
    ks = 7.7 ** q * (2.0 if q > 0.2 else 3.0) ** (1 - q)
    k_sat = ks ** (1 - n) * KW ** n
    k_dry = (0.135 * rho_d + 64.7) / (2700.0 - 0.947 * rho_d)
    if s <= 0.0:
        ke = 0.0
    elif texture == "coarse":
        ke = max(0.0, 0.7 * math.log10(s) + 1.0) if s > 0.05 else 0.0
    else:
        ke = max(0.0, math.log10(s) + 1.0) if s > 0.1 else 0.0
    return k_dry + ke * (k_sat - k_dry)


def table() -> dict:
    return {name: [conductivity(d["n"], d["texture"], d["q"], d["rho_d"], s) for s in SATURATIONS]
            for name, d in SOILS.items()}


def main() -> None:
    lines = ["Case 087, Johansen's conductivity (W/m/C) against S_r, outside the program",
             "S_r: " + " ".join(f"{s:.1f}" for s in SATURATIONS)]
    for name, values in table().items():
        lines.append(f"{name}: " + " ".join(f"{v:.12g}" for v in values))
    Path(__file__).with_suffix(".txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
