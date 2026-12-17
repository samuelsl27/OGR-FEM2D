# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The closed forms of spec 029 (heat conduction), with their sources; the
derivations are in ``spec/completed/029-termico-conduccion/plan.md`` and they
are checked apart from the program in its ``comprobaciones/``.

* ``half_space_step``: the surface of a half-space raised by dT at t = 0,
  dT erfc[z / (4 alpha t)^(1/2)] (Jaeger, Cook and Zimmerman 2007, Eq. 7.144,
  p. 203, after Carslaw and Jaeger 1959, p. 60).
* ``half_space_flux``: a flux q into the surface from t = 0, the same
  equation for the flux -k dT/dz: T = (q / k)(4 alpha t)^(1/2) ierfc(...),
  ierfc(u) = exp(-u^2) / sqrt(pi) - u erfc(u) (deduced; with k = alpha = q = 1
  it is Eq. 3.1 of the case's sheet, VER-THM-03).
* ``convective_surface``: the surface of a half-space at Ti cooled from t = 0
  by a medium at Tm through h: Ti + (Tm - Ti)[1 - exp(H^2 alpha t) erfc(H
  sqrt(alpha t))], H = h / k (deduced from Eq. 7.144 with w = T - (k/h) T').
* ``plate_series``: the square plate with its top at Tt and the other sides
  at Ts, by separation of variables, the odd terms 4 / (n pi) of the sine
  series of a constant; ``plate_centre``: its centre, (Tt + 3 Ts) / 4, exact
  by superposition.
* ``hollow_cylinder``: T = A ln r + B between two radii.
* ``slab_with_source``: -k T'' = Q with T = 0 at both ends, Q x (L - x) / 2k.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

import numpy as np
from scipy.special import erfc, erfcx


def half_space_step(z, t: float, alpha: float, dt: float = 1.0):
    """Eq. (7.144) of JCZ: the rise of temperature at depth z."""
    return dt * erfc(np.asarray(z, dtype=float) / math.sqrt(4.0 * alpha * t))


def ierfc(u):
    u = np.asarray(u, dtype=float)
    return np.exp(-u * u) / math.sqrt(math.pi) - u * erfc(u)


def half_space_flux(z, t: float, k: float = 1.0, alpha: float = 1.0, q: float = 1.0):
    """The rise of temperature under a flux q entering the surface."""
    a = math.sqrt(4.0 * alpha * t)
    return q / k * a * ierfc(np.asarray(z, dtype=float) / a)


def convective_surface(t, ti: float, tm: float, h: float, k: float, alpha: float):
    """The temperature of the surface (erfcx(u) = exp(u^2) erfc(u), to keep
    it finite when H sqrt(alpha t) is large)."""
    u = h / k * np.sqrt(alpha * np.asarray(t, dtype=float))
    return ti + (tm - ti) * (1.0 - erfcx(u))


def convective_profile(z, t: float, ti: float, tm: float, h: float, k: float, alpha: float):
    """The whole profile: erfc(Z) - exp(Hz + H^2 alpha t) erfc(Z + H
    sqrt(alpha t)), Z = z / (2 sqrt(alpha t)); the second term written with
    erfcx and exp(-Z^2)."""
    z = np.asarray(z, dtype=float)
    s = math.sqrt(alpha * t)
    big_z, u = z / (2.0 * s), h / k * s
    second = np.exp(-big_z * big_z) * erfcx(big_z + u)
    return ti + (tm - ti) * (erfc(big_z) - second)


def plate_series(x, y, top: float, side: float, width: float = 1.0, height: float = 1.0,
                 terms: int = 401):
    """The square plate (top at ``top``, the rest at ``side``)."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    out = np.zeros(np.broadcast(x, y).shape)
    for n in range(1, terms + 1, 2):
        a = n * math.pi / width
        # sinh(a y) / sinh(a H), written to stay finite
        ratio = np.exp(a * (y - height)) * (1.0 - np.exp(-2.0 * a * y)) / (
            1.0 - math.exp(-2.0 * a * height))
        out = out + 4.0 / (n * math.pi) * np.sin(a * x) * ratio
    return side + (top - side) * out


def plate_centre(top: float, side: float) -> float:
    return (top + 3.0 * side) / 4.0


def hollow_cylinder(r, r1: float, t1: float, r2: float, t2: float):
    r = np.asarray(r, dtype=float)
    return t1 + (t2 - t1) * np.log(r / r1) / math.log(r2 / r1)


def slab_with_source(x, length: float, q: float, k: float):
    x = np.asarray(x, dtype=float)
    return q * x * (length - x) / (2.0 * k)
