# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The reading of the source (spec 025, T0b): Jaeger, Cook and Zimmerman (2007),
§4.9, Eqs. (4.42)-(4.46) and their Fig. 4.18 (p. 105, PDF 118 of the copy
rebuilt), with the closed form of tests/_jointed_rock_025.py.

The figure: mu_w = 0.5, mu_o = 0.7, S_o = 2 S_w; sigma_1 / S_o against beta for
sigma_3 / S_o = 0 and 1. Read by eye on the page rendered at 1200 px
(2026-12-14): the plateaus (the intact rock) at 7.7 and 11.4, the minima of
the planes at 3.3 and 5.9 near 57-60 degrees, the planes governing from about
36 to 81 degrees.

With the equations as printed, sigma_1 / S_o would be 3.84 and 7.53 on the
plateaus and 1.62 and 4.25 at the minima: half, or another curve. With the
axes read as sigma / S_w (sigma_3 / S_w = 0 and 1, so sigma_3 = S_o / 2 for the
upper curve) the equations give the figure: 7.68 and 11.37, 3.24 and 5.85,
from 35 to 82 degrees. The labels of the figure say S_o where the numbers are
of S_w (an erratum of the figure, rule 6); the equations are the ones used.

Run: python figura_418.py

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tests"))

import _jointed_rock_025 as j                          # noqa: E402

#: read by eye on the page (see above): (sigma_3 / S, plateau, minimum)
READ = ((0.0, 7.7, 3.3), (1.0, 11.4, 5.9))


def curve(s3: float, so: float, sw: float):
    rock = j.MohrCoulombRock(so, math.degrees(math.atan(0.7)))
    plane = j.Coulomb(sw, math.degrees(math.atan(0.5)))
    values = [(b, j.strength(s3, rock, [(b, plane)])[0]) for b in range(0, 91)]
    governed = [b for b, v in values if v < j.rock(s3, rock)]
    return j.rock(s3, rock), min(v for _b, v in values), governed[0], governed[-1]


if __name__ == "__main__":
    so, sw = 1.0, 0.5
    for s3_ratio, plateau, minimum in READ:
        printed = curve(s3_ratio * so, so, sw)
        read_as_sw = curve(s3_ratio * sw, so, sw)
        print(f"sigma_3 / S = {s3_ratio}: the figure {plateau} and {minimum}")
        print(f"  as printed (/S_o):  plateau {printed[0] / so:.3f}, minimum {printed[1] / so:.3f}"
              f", planes from {printed[2]} to {printed[3]} degrees")
        print(f"  read as /S_w:       plateau {read_as_sw[0] / sw:.3f}, minimum "
              f"{read_as_sw[1] / sw:.3f}, planes from {read_as_sw[2]} to {read_as_sw[3]} degrees")
