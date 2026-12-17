# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The strength of a rock column crossed by one joint (case 031, VER-STR-06 and
VER-STR-27; spec 015, D16): the single plane of weakness of Jaeger (1960).

Jaeger, Cook and Zimmerman (2007), §3.5, Eq. (3.28), compression positive,
beta the angle between the NORMAL of the plane and sigma_1, mu = tan phi_j,
S0 = c_j:

  sigma_1 - sigma_2 = 2 (S0 + mu sigma_2) / ((1 - mu cot beta) sin 2 beta),

valid where 1 - mu cot beta > 0 (beta > phi_j); otherwise the plane does not
slip and the rock governs. With the column vertical (sigma_1 vertical) a
joint DIPPING beta from the horizontal has its normal at beta from the
vertical: beta is the dip. The card of VER-STR-06 gives the angle of the
joint from the VERTICAL, 90 - dip. Hoek and Brown (1980), Eq. (57), the same
equation with the angle between sigma_1 and the plane, checks it below.

The intact rock (VER-STR-06), Mohr-Coulomb in compression with sigma_3 = 0
(plane strain, sigma_z the intermediate one): sigma_c = 2 c cos phi /
(1 - sin phi). The strength of the column is the least of the two.

Run: python plano_debilidad.py  (prints the values of case 031)

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math


def joint_strength(s3: float, c: float, phi_deg: float, dip_deg: float) -> float | None:
    """sigma_1 that slips the joint (JCZ 3.28), None if it never slips."""
    mu = math.tan(math.radians(phi_deg))
    b = math.radians(dip_deg)
    f = 1.0 - mu / math.tan(b)
    if f <= 0.0:
        return None
    return s3 + 2.0 * (c + mu * s3) / (f * math.sin(2.0 * b))


def hoek_brown_57(s3, c, phi_deg, angle_from_s1_deg):
    """Hoek and Brown (1980), Eq. (57): beta between sigma_1 and the plane."""
    t = math.tan(math.radians(phi_deg))
    b = math.radians(angle_from_s1_deg)
    return s3 + 2.0 * (c + s3 * t) / ((1.0 - t * math.tan(b)) * math.sin(2.0 * b))


def rock_strength(c: float, phi_deg: float) -> float:
    p = math.radians(phi_deg)
    return 2.0 * c * math.cos(p) / (1.0 - math.sin(p))


if __name__ == "__main__":
    # VER-STR-06: kPa; rock c = 2, phi = 40; joint c = 1, phi = 30; sigma_3 = 0
    rock = rock_strength(2.0, 40.0)
    print(f"STR-06 rock: {rock:.6f} kPa")
    for from_vertical in (30, 35, 40, 45, 50, 55, 60, 90):
        dip = 90 - from_vertical
        j = joint_strength(0.0, 1.0, 30.0, dip) if dip > 0 else None
        if j is not None:
            assert abs(j - hoek_brown_57(0.0, 1.0, 30.0, from_vertical)) < 1e-9 * j
        col = rock if j is None else min(j, rock)
        print(f"  {from_vertical:3d} deg from vertical (dip {dip:2d}): joint "
              f"{'-' if j is None else f'{j:.6f}'}  column {col:.6f} kPa")
    # VER-STR-27: MPa; joint phi = 30
    for s3, c in ((35.0, 11.135), (70.0, 0.2749)):
        print(f"STR-27 sigma_3 = {s3}, c = {c}:")
        for dip in (35, 40, 45, 50, 55, 60, 63):
            j = joint_strength(s3, c, 30.0, dip)
            print(f"  dip {dip}: sigma_1 = {'-' if j is None else f'{j:.4f}'} MPa")
