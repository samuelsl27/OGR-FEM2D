# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The ultimate head load of the pile of VER-STR-31 (case 036, spec 016, T0b).

The shaft: Coulomb friction on the pile's surface, tau_max = sigma_n tan
phi_s (c_s = 0), with the normal stress of the ground at rest,
sigma_n = K gamma z (K = 1 in the card, the ground at K0 = 1); over the
perimeter pi D and the length L:

  Q_s = pi D tan phi_s K gamma L^2 / 2.

That is the card's L a_s s_s with s_s = K sigma_avg tan phi_s and
sigma_avg = gamma L / 2 (its source, Cernica 1995, is not at hand; the
formula is the integral of Coulomb's law, which needs none). The tip: the
card's resistance Q_b = 0.222 MN, a number given (D7: the tip is a link
with that cap; the card's own N_q is not used).

In the model (D7), per metre out of the plane: the joint of the shaft scaled
by perimeter / (2 S), the tip by 1 / S; the head load per pile, / S.

Run: python fuste_coulomb.py

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

L, D, S = 7.0, 1.0, 15.0           # m
GAMMA, K = 0.02, 1.0               # MN/m3, -
PHI_S = 10.0                       # degrees
Q_B = 0.222                        # MN, per pile


def shaft() -> float:
    """Q_s per pile, MN."""
    return math.pi * D * math.tan(math.radians(PHI_S)) * K * GAMMA * L ** 2 / 2.0


if __name__ == "__main__":
    qs = shaft()
    print(f"Q_s = {qs:.10g} MN per pile = {qs / S:.10g} MN/m")
    print(f"Q_s + Q_b = {qs + Q_B:.10g} MN per pile = {(qs + Q_B) / S:.10g} MN/m")
