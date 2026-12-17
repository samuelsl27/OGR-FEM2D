# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The closed forms of cases 039 (VER-GW-15, a well in a confined aquifer) and
040 (the rectangular dam of Charnyi), spec 017, T0b, each deduced from Darcy
and continuity in a few lines, as the module says.

THIEM (case 039). Steady radial flow to a well that crosses a confined,
homogeneous and isotropic aquifer of thickness b: the flow is horizontal and
radial, and continuity says the discharge Q through every cylinder of radius
r is the same. Darcy: Q = 2 pi r b k dh/dr. Integrating from r to the outer
radius re, where h = H:

    h(r) = H - Q / (2 pi k b) ln(re / r).

It is Thiem's (1906), the one the card cites from Davis and DeWiest (1966);
here it is the identity of Laplace's equation in axisymmetry with no
vertical flow. The card's data: rw = 0.15, re = 40, b = 5 m, H = 16 m,
Q = 0.125 m3/s, k = 0.002 m/s.

CHARNYI (case 040). Flow through a rectangular dam of length L on an
impervious base, water at H1 upstream and H2 downstream, with a free surface
(no flow across it, h = y on it) and a seepage face over H2 downstream
(h = y on it). Q, the discharge per metre, crosses every vertical section:
Q = - k int dh/dx dy. Integrate over x from 0 to L and swap the order (each
horizontal strip at height y runs from the upstream face to the downstream
face, below H2, or to the free surface or the seepage face, between H2 and
H1, where h = y; the free surface falls from H1 and never rises above it):

    Q L = k [ int_0^H2 (H1 - H2) dy + int_H2^H1 (H1 - y) dy ]
        = k (H1^2 - H2^2) / 2.

So Q = k (H1^2 - H2^2) / (2 L), exactly, whatever the free surface looks
like (Charnyi 1951, the result the core's tests cite; the derivation above
is the whole of it). The solver of the core lets the zone above the free
surface conduct with k kr(psi); the discharge tends to this one as kr falls
faster with suction. The dam of the core's test (OGR-Core,
tests/test_unsaturated_v127.py): L = 20, H1 = 10, H2 = 2 m, k = 1e-5 m/s,
12 m high.

Run: python pozo_y_dique.py

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

# case 039 (the card)
RW, RE, B, H, Q, K_WELL = 0.15, 40.0, 5.0, 16.0, 0.125, 0.002
# case 040 (the core's dam)
L_DAM, H_DAM, H1, H2, K_DAM = 20.0, 12.0, 10.0, 2.0, 1.0e-5


def thiem(r: float, h_outer: float = H, r_outer: float = RE, q: float = Q,
          k: float = K_WELL, b: float = B) -> float:
    return h_outer - q / (2.0 * math.pi * k * b) * math.log(r_outer / r)


def charnyi(k: float = K_DAM, h1: float = H1, h2: float = H2, length: float = L_DAM) -> float:
    return k * (h1 ** 2 - h2 ** 2) / (2.0 * length)


if __name__ == "__main__":
    print(f"Q/(2 pi k b) = {Q / (2 * math.pi * K_WELL * B):.6f} m")
    for r in (0.15, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 40.0):
        print(f"  r = {r:5.2f}  h = {thiem(r):.6f}")
    print(f"Charnyi: q = {charnyi():.6e} m3/s per m")
