# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The closed forms of spec 034, typed again from their sources for the tests
(not imported from the program):

* the steady conduction and advection of a column (Bredehoeft and
  Papadopulos 1965, as Kurylyk, McKenzie, MacQuarrie and Voss 2014 deduce it,
  Eqs. 21-28): T = T_in + (T_out - T_in) (e^{N s/L} - 1) / (e^N - 1), s along
  the flow from where the water enters, N = rho_w c_w q L / k;
* the thaw with advection of Lunardini (1998), Kurylyk et al. (2014), Eq. 33:
  X + (alpha / v_t) [exp(-v_t X / alpha) - 1] = v_t S_T t;
* the advection matrix of a three-node triangle, by its definition int N_i q
  . grad N_j dA with the integral of N_i over a triangle, A / 3.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

import numpy as np
from scipy.optimize import brentq


def column_steady(s, length, t_in, t_out, number):
    s = np.asarray(s, dtype=float)
    if number == 0.0:
        return t_in + (t_out - t_in) * s / length
    return t_in + (t_out - t_in) * np.expm1(number * s / length) / math.expm1(number)


def lunardini_front(t, k, cap, rho_w, c_w, q, theta, latent, t_s, t_f=0.0):
    alpha, vt = k / cap, q * rho_w * c_w / cap
    st = cap * (t_s - t_f) / (rho_w * theta * latent)
    beta = vt / alpha
    return brentq(lambda x: x + math.expm1(-beta * x) / beta - vt * st * t, 1e-12, 10.0,
                  xtol=1e-14)


def triangle_advection(xy, q, rcw):
    """(3, 3): int N_i rcw q . grad N_j dA of a linear triangle with q
    constant: grad N_j constant and int N_i = A / 3."""
    (x1, y1), (x2, y2), (x3, y3) = xy
    area2 = (x2 - x1) * (y3 - y1) - (x3 - x1) * (y2 - y1)
    b = np.array([y2 - y3, y3 - y1, y1 - y2]) / area2
    c = np.array([x3 - x2, x1 - x3, x2 - x1]) / area2
    row = rcw * (q[0] * b + q[1] * c) * (abs(area2) / 2.0) / 3.0
    return np.tile(row, (3, 1))
