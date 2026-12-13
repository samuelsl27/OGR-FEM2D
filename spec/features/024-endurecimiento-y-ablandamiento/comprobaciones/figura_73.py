# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The reading of the source checked with its own figure (spec 024, T0b): the
peaks of |sigma1 - sigma3| of Fig. 7.3 of Vermeer and de Borst (1984), p. 39
(E = 30 GPa, c = 10 MPa, phi = 30, eps_f = 2 %, eps_c = 1 %), against the
largest q of Eq. (7.1) with (6.8) and (7.2) over kappa, q = 2 (sigma3 sin
phi* + c*) / (1 - sin phi*): with sigma3 fixed it depends on neither psi nor
nu. And the same with c cos phi* in place of c* (the alternative Eq. 6.11),
which the figure rules out.

The figure, digitised on the page rendered at 1400 px
(Referencias/Ejemplos/Casos_por_problema/_herramientas/render_pagina.py):
the ticks of the vertical axis at rows 1152 (0), 1028 (20), 906 (40), 783
(60) and 660 (80 MPa), 6.15 px per MPa; the top of each curve, the row of
its highest dark pixel (624, 724, 824, 910 and 982).

    python figura_73.py      (the results, in figura_73.txt)

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

import numpy as np

from _comun import CASE

ZERO, PX_PER_MPA = 1152.0, (1152.0 - 660.0) / 80.0
TOPS = {0.0: 982.0, 10.0: 910.0, 20.0: 824.0, 30.0: 724.0, 40.0: 624.0}


def peak(s3: float, cos_form: bool = False) -> tuple[float, float]:
    k = np.linspace(0.0, 0.08, 800001)
    ef, ec = 0.02, 0.01
    s = np.where(k < ef, 2.0 * np.sqrt(k * ef) / (k + ef), 1.0) * math.sin(math.radians(30.0))
    c = 10.0 * np.exp(-(k / ec) ** 2)
    if cos_form:
        c = c * np.sqrt(1.0 - s * s)
    q = 2.0 * (s3 * s + c) / (1.0 - s)
    i = int(np.argmax(q))
    return float(q[i]), float(k[i])


if __name__ == "__main__":
    tol = CASE["comparaciones"]["figura_7_3"]["tolerancia"]
    for s3, top in TOPS.items():
        fig = (ZERO - top) / PX_PER_MPA
        q, k = peak(s3)
        q6, _ = peak(s3, cos_form=True)
        print(f"sigma3 = {s3:4.0f} MPa: figura {fig:6.2f}  (7.1) {q:6.2f} a kappa = {k:.5f} "
              f"({100 * (q - fig) / fig:+5.2f} %)  con c cos phi* {q6:6.2f} "
              f"({100 * (q6 - fig) / fig:+6.2f} %)  {'cumple' if abs(q - fig) <= tol * fig else 'NO'}")
