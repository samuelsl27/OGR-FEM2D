# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The reference of case 069 (validacion/casos/069-kirsch-tension-de-campo-incierta/caso.md;
spec 027, D22) in closed form, without the program (not a test file: the
runner only collects test_*.py).

On the wall of a circular hole, r = a, Kirsch's hoop stress (Jaeger, Cook
and Zimmerman 2007, Eq. 8.116, compression positive) is

    sigma_theta = (sigma_1 + sigma_3) - 2 (sigma_1 - sigma_3) cos 2 theta
                = (1 - 2c) sigma_1 + (1 + 2c) sigma_3,      c = cos 2 theta,

with sigma_1 along x. It is linear in the two field stresses, so with
independent sigma_1 and sigma_3 its mean and its standard deviation are

    mu    = (1 - 2c) mean_1 + (1 + 2c) mean_3
    sigma = sqrt((1 - 2c)^2 s_1^2 + (1 + 2c)^2 s_3^2),

and those of a set of samples are those of the values of Kirsch at the
samples (B): ``sample_moments``.
"""
from __future__ import annotations

import math

#: the data of the case (kPa, compression positive), T08's example
MEAN_1, MEAN_3, SIGMA_Z = 30000.0, 15000.0, 10000.0
S_1, S_3 = 5000.0, 2000.0


def coefficients(theta: float) -> tuple[float, float]:
    """(d sigma_theta / d sigma_1, d sigma_theta / d sigma_3) at the angle
    ``theta`` (radians from x) on the wall."""
    c = math.cos(2.0 * theta)
    return 1.0 - 2.0 * c, 1.0 + 2.0 * c


def hoop(theta: float, sigma_1: float, sigma_3: float) -> float:
    a, b = coefficients(theta)
    return a * sigma_1 + b * sigma_3


def moments(theta: float, mean_1: float = MEAN_1, mean_3: float = MEAN_3,
            s_1: float = S_1, s_3: float = S_3) -> tuple[float, float]:
    """(mean, standard deviation) of sigma_theta at ``theta`` for independent
    field stresses of those means and deviations."""
    a, b = coefficients(theta)
    return a * mean_1 + b * mean_3, math.sqrt((a * s_1) ** 2 + (b * s_3) ** 2)


#: the correlation of variant D (spec 027, D36)
RHO = -0.5


def moments_correlated(theta: float, rho: float = RHO, mean_1: float = MEAN_1,
                       mean_3: float = MEAN_3, s_1: float = S_1,
                       s_3: float = S_3) -> tuple[float, float]:
    """(mean, standard deviation) of sigma_theta at ``theta`` for field
    stresses with correlation ``rho``: the variance of a linear combination,
    a^2 s1^2 + b^2 s3^2 + 2 a b rho s1 s3."""
    a, b = coefficients(theta)
    var = (a * s_1) ** 2 + (b * s_3) ** 2 + 2.0 * a * b * rho * s_1 * s_3
    return a * mean_1 + b * mean_3, math.sqrt(var)


def sample_moments(theta: float, samples) -> tuple[float, float]:
    """(mean, standard deviation with n - 1) of Kirsch's sigma_theta at
    ``theta`` over the (sigma_1, sigma_3) of ``samples``."""
    values = [hoop(theta, s1, s3) for s1, s3 in samples]
    n = len(values)
    mean = sum(values) / n
    return mean, math.sqrt(sum((v - mean) ** 2 for v in values) / (n - 1))
