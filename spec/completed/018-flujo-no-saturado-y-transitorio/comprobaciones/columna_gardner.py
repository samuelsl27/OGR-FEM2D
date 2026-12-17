# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
VER-GW-14: the steady unsaturated column of Gardner (case 042, spec 018,
D7, D17).

**The solution.** A column over the water table (z' up from it), the
conductivity k = Ks exp(-alpha psi) (psi the suction head, m), a steady
flux q downwards (infiltration q > 0, exfiltration q < 0). Darcy along the
vertical with the total head h = z' - psi:

    -q = -k dh/dz' = -Ks e^(-alpha psi) (1 - dpsi/dz')

so dpsi/dz' = 1 - (q/Ks) e^(alpha psi), psi(0) = 0. With w = e^(-alpha psi),
dw/dz' = -alpha w dpsi/dz' = -alpha (w - q/Ks), whence
w = q/Ks + (1 - q/Ks) e^(-alpha z'):

    psi(z') = -(1/alpha) ln[ q/Ks + (1 - q/Ks) e^(-alpha z') ]

the expression of the ficha with z' = L - z (Gardner 1958). The pressure
head is -psi.

**The check** (independent): the ODE dpsi/dz' integrated with an
adaptive Runge-Kutta (scipy) from the water table, against the closed form.

**The table** (D7): ln k is linear in the suction, which is what the core's
table of the user is between its points (log-linear,
``kr_user_defined``): two points (0, Ks) and (s1, Ks exp(-alpha s1 /
gamma_w)), s1 in kPa, give the exponential exactly up to s1.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

KS = 1.0e-7          # m/s
ALPHA = 1.0          # 1/m
Q = 1.0e-8           # m/s, |q|
L = 1.0              # m
GAMMA_W = 9.81
#: the last suction of the table (kPa): far above the 1.19 m (11.7 kPa) the
#: column reaches
S1 = 50.0


def psi(z_up: float, q: float) -> float:
    """The suction head (m) at the height z_up over the water table."""
    return -math.log(q / KS + (1.0 - q / KS) * math.exp(-ALPHA * z_up)) / ALPHA


def pressure_head(y: float, q: float) -> float:
    """The pressure head (m) at the height y of a column with the water
    table at y = 0."""
    return -psi(y, q)


def table() -> tuple[tuple[float, float], ...]:
    """The table of the user that is the exponential (kPa, m/s)."""
    return ((0.0, KS), (S1, KS * math.exp(-ALPHA * S1 / GAMMA_W)))


def _check() -> None:
    from scipy.integrate import solve_ivp
    for q in (Q, -Q):
        sol = solve_ivp(lambda z, p: [1.0 - (q / KS) * math.exp(ALPHA * p[0])], (0.0, L), [0.0],
                        rtol=1e-12, atol=1e-14, dense_output=True)
        worst = max(abs(sol.sol(z)[0] - psi(z, q)) for z in [i / 100 for i in range(101)])
        print(f"q = {q:+.1e} m/s: pressure head at the top {pressure_head(L, q):+.6f} m; "
              f"the ODE against the closed form, at most {worst:.2e} m")
    print("table:", table())


if __name__ == "__main__":
    _check()
