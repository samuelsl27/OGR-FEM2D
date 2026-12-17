# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The conductivity of case 086 (VER-THM-11), outside the program (spec 033, T1b).

Côté and Konrad's generalized model, typed from the original (Côté and
Konrad 2005, Can. Geotech. J. 42, 443-458; spec 033, ampliación, D25):

    k = k_dry + K_e (k_sat - k_dry)                       Eq. (29)
    K_e = kappa S_r / (1 + (kappa - 1) S_r)               Eq. (13)
    k_dry = chi 10^(-eta n)                               Eq. (28)
    k_sat = k_s^(1-n) k_w^n                               unfrozen, Eq. (14)
    with ice: n_f = (n + 0.09 (theta - theta_u)) / (1 + 0.09 (theta - theta_u))   Eq. (19)
              S_rf = (1.09 theta - 0.09 theta_u) / (n + 0.09 (theta - theta_u))     Eq. (22)
              k_sat = k_s^(1-n_f) k_i^(n_f-theta_u) k_w^theta_u                     Eq. (18)
              K_e with S_rf and kappa frozen

(v0.0.159 wrote it through Dai et al. 2019 and Boulanger-Martel et al. 2018,
without the 9 %: the frozen values changed when the original was had.)

with the data of the sheet (Table 11.1): Fairbanks sand, n = 0.29, k_s = 5.3,
kappa 4.6 / 1.7; Healy clay, n = 0.42, k_s = 2.8, kappa 1.9 / 0.85; chi 0.75,
eta 1.2 for both; k_w = 0.6 and k_i = 2.24 W/m/C (Côté and Konrad 2004, Eq.
4: spec 033, D13). The frozen clay keeps the unfrozen water of Table 11.3
(0.15 at -3 C of 0.42: f = 0.15 / 0.42 at -5 C, constant below -3 C); the sheet
gives none for the sand: frozen with no unfrozen water.

Run: python conductividad_thm11.py; writes conductividad_thm11.txt.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from pathlib import Path

SOILS = {"arena_fairbanks": dict(n=0.29, ks=5.3, ku=4.6, kf=1.7, fraction=0.0),
         "arcilla_healy": dict(n=0.42, ks=2.8, ku=1.9, kf=0.85, fraction=0.15 / 0.42)}
CHI, ETA, KW, KI = 0.75, 1.2, 0.6, 2.24
SATURATIONS = [round(0.1 * i, 1) for i in range(11)]


def conductivity(n, ks, kappa, s, theta_u, frozen):
    k_dry = CHI * 10 ** (-ETA * n)
    theta = n * s
    if frozen and theta > theta_u:
        ice = theta - theta_u
        n_f = (n + 0.09 * ice) / (1 + 0.09 * ice)
        s = (1.09 * theta - 0.09 * theta_u) / (n + 0.09 * ice)
        k_sat = ks ** (1 - n_f) * KI ** (n_f - theta_u) * KW ** theta_u
    else:
        k_sat = ks ** (1 - n) * KW ** n
    ke = kappa * s / (1 + (kappa - 1) * s)
    return k_dry + ke * (k_sat - k_dry)


def table() -> dict:
    out = {}
    for name, d in SOILS.items():
        rows = {"sin_helar": [], "helado": []}
        for s in SATURATIONS:
            theta = d["n"] * s
            rows["sin_helar"].append(conductivity(d["n"], d["ks"], d["ku"], s, theta, False))
            rows["helado"].append(conductivity(d["n"], d["ks"], d["kf"], s,
                                               theta * d["fraction"], True))
        out[name] = rows
    return out


def main() -> None:
    lines = ["Case 086, Côté and Konrad's conductivity (W/m/C) against S_r, outside the program",
             "S_r: " + " ".join(f"{s:.1f}" for s in SATURATIONS)]
    for name, rows in table().items():
        for state, values in rows.items():
            lines.append(f"{name} {state}: " + " ".join(f"{v:.12g}" for v in values))
    Path(__file__).with_suffix(".txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
