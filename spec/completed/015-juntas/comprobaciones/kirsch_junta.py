# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The tractions on a radial joint from the wall of a circular hole in an
elastic medium under a biaxial field (case 030, VER-STR-28; spec 015, D16):
Kirsch's solution, as it is if the joint does not disturb the medium.

Kirsch (1898), in Jaeger, Cook and Zimmerman (2007), Fundamentals of Rock
Mechanics, 4th ed., §8.5: the field of a uniaxial load at infinity, Eqs.
(8.103)-(8.106), superposed for the two far stresses. Written here with
TENSION POSITIVE, as the engine (rule 10), with S_x, S_y the far stresses
and theta from the x axis (the stresses of the excavation and of the field
together, the hole free):

  s_rr = (Sx + Sy)/2 (1 - a2/r2) + (Sx - Sy)/2 (1 - 4 a2/r2 + 3 a4/r4) cos 2t
  s_tt = (Sx + Sy)/2 (1 + a2/r2) - (Sx - Sy)/2 (1 + 3 a4/r4) cos 2t
  s_rt = -(Sx - Sy)/2 (1 + 2 a2/r2 - 3 a4/r4) sin 2t

A radial joint at theta = beta has s along e_r (from the wall outwards) and
n = e_theta (s turned 90 degrees to the left, spec 015, D2): its normal
traction is s_tt and its shear s_rt. The card's equations (compression
positive, p = sigma_v, k = sigma_h / sigma_v) are the same numbers with the
sign of the normal stress changed: checked below.

Run: python kirsch_junta.py  (prints the values of case 030)

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

A = 4.0                       # m
SX, SY = -4.0, -8.0           # MPa, tension positive: sigma_h = 4, sigma_v = 8 in compression
BETA = math.radians(32.0)


def joint(r: float, a: float = A, sx: float = SX, sy: float = SY, beta: float = BETA):
    """(sigma_n, tau) on the radial joint at r, tension positive."""
    q = a * a / (r * r)
    mean, half = 0.5 * (sx + sy), 0.5 * (sx - sy)
    s_tt = mean * (1.0 + q) - half * (1.0 + 3.0 * q * q) * math.cos(2.0 * beta)
    s_rt = -half * (1.0 + 2.0 * q - 3.0 * q * q) * math.sin(2.0 * beta)
    return s_tt, s_rt


def card(r: float, p: float = 8.0, k: float = 0.5, a: float = A, beta: float = BETA):
    """The card's equations, compression positive."""
    q = a * a / (r * r)
    sn = 0.5 * p * ((1 + k) * (1 + q) + (1 - k) * (1 + 3 * q * q) * math.cos(2 * beta))
    tau = 0.5 * p * ((1 - k) * (1 + 2 * q - 3 * q * q) * math.sin(2 * beta))
    return sn, tau


if __name__ == "__main__":
    print("r/a   sigma_n (MPa, tension +)   tau (MPa)   |tau|/|sigma_n|")
    for ra in (1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 7.0, 10.0):
        sn, t = joint(ra * A)
        cs, ct = card(ra * A)
        assert abs(sn + cs) < 1e-12 and abs(abs(t) - abs(ct)) < 1e-12
        print(f"{ra:5.2f}  {sn:12.6f}  {t:12.6f}  {abs(t) / abs(sn):.5f}")
    best = max((abs(joint(A * (1 + i / 1000))[1] / joint(A * (1 + i / 1000))[0]), 1 + i / 1000)
               for i in range(0, 9001))
    print(f"max |tau / sigma_n| = {best[0]:.5f} at r/a = {best[1]:.3f} "
          f"({math.degrees(math.atan(best[0])):.2f} degrees)")
