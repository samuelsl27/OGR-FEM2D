# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Rock columns with horizontal joints under a uniform pressure on top (case
033, VER-STR-26; spec 015, D16): the rock and the joints in series.

Jaeger, Cook and Zimmerman (2007), §12.3, Eq. (12.15): dL = -(L/E_r) d sigma
- (1/kappa_n) d sigma, the shortening of a length L of rock with a joint of
normal stiffness kappa_n. With the sides free and plane strain (eps_z = 0,
sigma_x = 0) the rock's own term is sigma L (1 - nu^2) / E (JCZ's E_r is the
uniaxial modulus): the shortening at height y is

  u(y) = P y (1 - nu^2) / E + sum over the joints below y of P / kn_i.

The card writes P y / E; with nu = 0.01 the two differ by 1e-4. The base is
held vertically, one point of it horizontally. Units MPa and m.

Run: python columna_en_serie.py  (prints the values of case 033)

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

E, NU = 5000.0, 0.01

CASES = {
    "una_junta": {"P": 1.0, "L": 1.0, "w": 0.1, "juntas": ((0.4, 100_000.0),)},
    "dos_juntas": {"P": 10.0, "L": 0.1, "w": 0.05, "juntas": ((0.042, 30_000.0), (0.072, 9_000.0))},
}


def shortening(P, y, joints, e=E, nu=NU, above=True) -> float:
    """u(y), the shortening of the column from the base to height y; at the
    height of a joint, ``above`` says which face (the upper one takes it)."""
    out = P * y * (1.0 - nu * nu) / e
    for h, kn in joints:
        if h < y or (above and h == y):
            out += P / kn
    return out


if __name__ == "__main__":
    for name, c in CASES.items():
        print(name)
        for h, _kn in c["juntas"]:
            print(f"  joint at {h} m: below {shortening(c['P'], h, c['juntas'], above=False):.9e}"
                  f"  above {shortening(c['P'], h, c['juntas']):.9e} m")
        print(f"  top: {shortening(c['P'], c['L'], c['juntas']):.9e} m")
