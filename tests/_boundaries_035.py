# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The closed forms of spec 035, typed again from their sources for the tests
(not imported from the program; the derivations in the spec's ``plan.md``,
checked in its ``comprobaciones/``):

* ``series``: a column of two layers with a joint of conductance h between
  them (Fourier in each layer and q = h (T- - T+) across the joint, the
  contact law of Zienkiewicz and Taylor 2000, Eq. 7.7b): q = dT / (L1/k1 +
  1/h + L2/k2), linear in each layer;
* ``fao_ra``, ``fao_n``: the extraterrestrial radiation and the daylight
  hours of the FAO-56 (Allen et al. 1998, Eqs. 21-25 and 34);
* ``ground_flux``: the surface energy balance of Saito and Šimůnek (2009),
  Eqs. 1, 8, 15, 30, 39-41, 49, with Lw of Saito et al. (2006);
* ``steady_surface``: the root of G(Ts) = k (Ts - Tb) / L, a column in a
  steady state under the balance.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

import numpy as np
from scipy.optimize import brentq


def series(y, t0, t1, l1, k1, l2, k2, h):
    """The temperature at heights y (the joint at l1; y == l1 is the lower
    face), and the heat from the top to the base."""
    q = (t1 - t0) / (l1 / k1 + l2 / k2 + (math.inf if h == 0.0 else 1.0 / h))
    y = np.asarray(y, dtype=float)
    return np.where(y <= l1, t0 + q * y / k1, t1 - q * (l1 + l2 - y) / k2), q


def fao_ra(lat_deg, day):
    phi = lat_deg * math.pi / 180.0
    dr = 1 + 0.033 * math.cos(2 * math.pi / 365 * day)
    dec = 0.409 * math.sin(2 * math.pi / 365 * day - 1.39)
    ws = math.acos(-math.tan(phi) * math.tan(dec))
    return 24 * 60 / math.pi * 0.0820 * dr * (ws * math.sin(phi) * math.sin(dec)
                                             + math.cos(phi) * math.cos(dec) * math.sin(ws))


def fao_n(lat_deg, day):
    phi = lat_deg * math.pi / 180.0
    dec = 0.409 * math.sin(2 * math.pi / 365 * day - 1.39)
    return 24 / math.pi * math.acos(-math.tan(phi) * math.tan(dec))


def ground_flux(ts, air, wind, solar, albedo, es, ea, ca, zr, d=0.0, zh=0.001, zm=0.001,
                stability="richardson", evaporation=0.0, rho_w=1000.0):
    """G (W/m2) into the ground."""
    tk, ak = ts + 273.15, air + 273.15
    g = (1 - albedo) * solar + es * ea * 5.67e-8 * ak ** 4 - es * 5.67e-8 * tk ** 4
    if wind > 0:
        ra = (math.log((zr - d + zh) / zh) * math.log((zr - d + zm) / zm)
              / (wind * 0.41 ** 2))
        if stability == "richardson":
            ri = 9.81 * (zr - d) * (air - ts) / (ak * wind ** 2)
            ra *= 1 / (1 - 10 * ri) if ri < 0 else 1 + 10 * ri
        g -= ca * (ts - air) / ra
    g -= rho_w * (2.501e6 - 2369.2 * ts) * evaporation
    return g


def steady_surface(k, length, base, **climate):
    return brentq(lambda x: ground_flux(x, **climate) - k * (x - base) / length, -80.0, 80.0,
                  xtol=1e-14)
