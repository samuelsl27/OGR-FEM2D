# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
VER-CON-09: the effective stress of Bishop over and under the water table
(case 046, spec 018, D8, D9, D17).

**The column**: 2 m high (y from -1 to 1), the water table at y = 0, no
flow (the total head 0 everywhere: p = -gamma_w y, a suction above the
table), the unit weight gamma (20 kN/m3: the ficha does not give it and
reads about 20 in the slopes of its figures), the weight from nothing, the
sides on rollers. The vertical total stress, compression positive, is
sigma_v = gamma (1 - y) (the column over the point), and the effective one
(Bishop 1959, the air at atmospheric pressure):

    sigma'_v = sigma_v - chi p

with chi = 1 where p >= 0 and, where p < 0, chi of the method at the
suction s = -p (kPa), with the retention of van Genuchten (1980):

    theta = theta_r + (theta_s - theta_r) [1 + (alpha psi)^n]^(-m),
    m = 1 - 1/n, psi = s / gamma_w (m)
    Sr = theta / theta_s,  Se = (theta - theta_r) / (theta_s - theta_r)

    Bishop (1959)               chi = Sr
    Bolzon et al. (1996)        chi = Se
    Gudehus (1995)              chi = Sr (2 - Sr)
    Khalili et al. (2004)       chi = (s / se)^(-0.55) if s > se, 1 otherwise

and "none" (this program's default, spec 017, D6): the suction is cut,
chi = 0 where p < 0. **Not** the "None" of the reference, which counts the
whole suction (chi = 1: its figure 9.15 gives about 10 kPa at the top).

The parameters of the ficha: alpha = 2.24 1/m, n = 2.286, theta_s = 0.36
(the porosity of its table 9.1), theta_r = 0, se = 5 kPa (Khalili).

**The check**: the control values of the ficha (Bishop at the top: Sr(1 m)
about 0.33, sigma'_v about 3.2 kPa; under the table about 30 kPa at the
base, 20-22 at the table), and each chi at one suction written out by hand.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

ALPHA, N = 2.24, 2.286
THETA_S, THETA_R = 0.36, 0.0
SE = 5.0
GAMMA, GAMMA_W = 20.0, 9.81
METHODS = ("none", "bishop", "bolzon", "gudehus", "khalili")


def theta(psi: float) -> float:
    if psi <= 0.0:
        return THETA_S
    m = 1.0 - 1.0 / N
    return THETA_R + (THETA_S - THETA_R) * (1.0 + (ALPHA * psi) ** N) ** (-m)


def chi(method: str, s: float) -> float:
    """chi at the suction s (kPa); s <= 0: 1."""
    if s <= 0.0:
        return 1.0
    th = theta(s / GAMMA_W)
    sr, se = th / THETA_S, (th - THETA_R) / (THETA_S - THETA_R)
    return {"none": 0.0, "bishop": sr, "bolzon": se, "gudehus": sr * (2.0 - sr),
            "khalili": (s / SE) ** -0.55 if s > SE else 1.0}[method]


def sigma_v(y: float) -> float:
    return GAMMA * (1.0 - y)


def effective(method: str, y: float) -> float:
    """sigma'_v (kPa, compression positive) at the height y."""
    p = -GAMMA_W * y
    return sigma_v(y) - chi(method, -p) * p


def _check() -> None:
    print(f"Sr at 1 m of suction: {theta(1.0) / THETA_S:.4f}")
    for method in METHODS:
        print(f"{method:8s} top {effective(method, 1.0):7.3f}  table {effective(method, 0.0):7.3f}"
              f"  base {effective(method, -1.0):7.3f} kPa")
    # each chi at s = 9.81 kPa (psi = 1 m) by hand
    m = 1.0 - 1.0 / N
    sr = (1.0 + 2.24 ** N) ** (-m)
    print("by hand at 1 m:", sr, sr, sr * (2 - sr), (9.81 / 5.0) ** -0.55)
    print("module        :", *(chi(k, 9.81) for k in ("bishop", "bolzon", "gudehus", "khalili")))


if __name__ == "__main__":
    _check()
