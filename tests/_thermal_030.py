# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The closed form of spec 030 (the thermal strain), with its source; the
constants are deduced in ``spec/completed/030-termico-acoplado/plan.md`` and
checked apart from the program in its ``comprobaciones/cilindro_hueco.py``
(against Eq. (247), the equilibrium and the law (239), to 1e-13).

* ``hollow_cylinder``: the long cylinder in plane strain (w = 0) between
  r = a and r = b, free on both faces, with the steady temperature
  T = Ti ln(b/r) / ln(b/a) (Timoshenko and Goodier, Theory of Elasticity,
  2nd ed., §135: u of (c), sigma_r of (d), sigma_theta of (e), sigma_z of
  (f), with C1 and C2 of p. 412 from sigma_r = 0 at both faces). Tension
  positive, as the book's.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

import numpy as np


def hollow_cylinder(r, a: float, b: float, ti: float, young: float, nu: float, alpha: float):
    """(T, u, sigma_r, sigma_theta, sigma_z) at the radii ``r``."""
    r = np.asarray(r, dtype=float)
    big = math.log(b / a)

    def f(x):
        return 0.5 * x * x * np.log(b / x) + 0.25 * x * x

    def integral(x):                      # int_a^x T r dr
        return ti / big * (f(x) - f(a))
    i_b = float(integral(b))
    c2 = (1.0 + nu) * alpha / (1.0 - nu) * a * a / (b * b - a * a) * i_b
    c1 = (1.0 + nu) * (1.0 - 2.0 * nu) * alpha / (1.0 - nu) / (b * b - a * a) * i_b
    t = ti * np.log(b / r) / big
    i = integral(r)
    u = (1.0 + nu) / (1.0 - nu) * alpha * i / r + c1 * r + c2 / r
    g = young / (1.0 + nu)
    s_r = -alpha * young / (1.0 - nu) * i / r ** 2 + g * (c1 / (1.0 - 2.0 * nu) - c2 / r ** 2)
    s_t = (alpha * young / (1.0 - nu) * i / r ** 2 - alpha * young * t / (1.0 - nu)
           + g * (c1 / (1.0 - 2.0 * nu) + c2 / r ** 2))
    s_z = -alpha * young * t / (1.0 - nu) + 2.0 * nu * young * c1 / ((1.0 + nu) * (1.0 - 2.0 * nu))
    return t, u, s_r, s_t, s_z
