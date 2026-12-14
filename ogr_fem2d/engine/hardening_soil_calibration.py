# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The calibration of the internal parameters of the Hardening Soil law (spec
026, D7, RF-4): E_i^ref, alpha and K_s/K_c from the data of the standard
tests, E_50^ref, E_oed^ref and K_0^nc.

The source says what, not how: Benz, T. (2007), Mitteilung 55 IGS
Stuttgart, p. 81: "the internal parameters are solved for in an iterative
scheme so that the HS model simulates the user input E_50^ref in triaxial
element tests and both, E_oed^ref, and K_0^nc in oedometer element tests,
to within a tolerated error", with E_oed^ref "the tangent stiffness at
sigma_1 = p_ref in K0 (oedometer) loading" and K_0^nc "the stress ratio of
horizontal effective stress to vertical effective stress in a normally
consolidated state"; Schanz, T. (1998), Mitteilung 45, §4.5.3, p. 103:
"vorab durch eine analytische Simulation eines Oedometerversuchs bestimmt".
The tests and the numerical scheme are ours (D7):

* **E_50**: the drained triaxial at the point of the bench (axisymmetry),
  from the isotropic stress p_ref normally consolidated (OCR 1), the lateral
  stress -p_ref held and the axial one raised to q_f / 2 (q_f at sigma_3 =
  p_ref); E_50 = (q_f / 2) / eps_1, with 50 and 100 equal steps and the
  extrapolation of Richardson (the backward Euler is of order one in the
  step: the dilatancy at the end of each step);
* **E_oed and K_0**: the consistent tangent of one step of 1e-6 p_ref / E_ur^ref from the
  normally consolidated K_0^nc state with sigma_1 = p_ref (sigma = (-K0
  p_ref, -p_ref, -K0 p_ref, 0), its state the initial one of D8: on the cone
  and on the cap), the lateral strain held: E_oed = d sigma_z / d eps_z and
  the incremental K_0 = d sigma_r / d sigma_z (on the K_0^nc line the
  loading keeps the ratio);
* **the solve**: Newton on x = (ln E_i^ref, ln alpha, ln(K_s/K_c - 1)) for
  F = (ln E_50 / E_50^ref, ln E_oed / E_oed^ref, K_0 - K_0^nc), with the
  Jacobian by differences and halved corrections, from E_i = 2 E_50 / (2 -
  R_f) (the cone alone: Benz Eq. 7.15 with E_50 the secant at q_f / 2),
  alpha = 1 and K_s/K_c = 2; to 1e-8.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np

from . import laboratory as lab
from . import model as m
from .reference.hardening_soil import HardeningSoil, update

#: the tolerance of the solve (of F) and its most iterations
TOLERANCE, ITERATIONS = 1e-8, 40
#: the steps of the triaxial (and their double, for Richardson)
STEPS = 50
#: the strain of the oedometric step, relative to p_ref / E_ur^ref
OEDOMETER_STEP = 1e-6


class CalibrationError(ValueError):
    """The internal parameters cannot be found for these data."""


@dataclass(frozen=True)
class Targets:
    """The data the calibration reproduces."""
    e50_ref: float
    eoed_ref: float
    k0_nc: float


def q_f(law: HardeningSoil, s3: float) -> float:
    sf = math.sin(law.phi)
    return 2.0 * sf / (1.0 - sf) * (s3 + law.cohesion * math.cos(law.phi) / sf)


def e50(law: HardeningSoil, steps: int = STEPS) -> float:
    """E_50 of the drained triaxial at sigma_3 = p_ref (the module's notes),
    extrapolated from ``steps`` and 2 ``steps``."""
    def secant(n: int) -> float:
        p = law.p_ref
        q50 = 0.5 * q_f(law, p)
        t = lab.Test(m.AXISYMMETRIC, -p, (lab.Leg((lab.STRESS, -p), (lab.STRESS, -(p + q50)),
                                                  n),))
        out = lab.point_test(replace(law, ocr=1.0), t)
        return q50 / -out[-1].strain[1]
    a, b = secant(steps), secant(2 * steps)
    return 2.0 * b - a


def oedometer(law: HardeningSoil, k0: float) -> tuple[float, float]:
    """(E_oed, K_0) at sigma_1 = p_ref on the K_0 line (the module's notes)."""
    p = law.p_ref
    d = OEDOMETER_STEP * p / law.e_ur_ref
    u = update(replace(law, ocr=1.0), (-k0 * p, -p, -k0 * p, 0.0), (0.0, 0.0, 0.0),
               (0.0, -d, 0.0, 0.0))
    t = u.tangent
    return t[1][1], t[0][1] / t[1][1]


def measured(law: HardeningSoil, k0: float) -> tuple[float, float, float]:
    """(E_50, E_oed, K_0) of a law with its internal parameters."""
    eo, k = oedometer(law, k0)
    return e50(law), eo, k


def calibrate(law: HardeningSoil, targets: Targets) -> HardeningSoil:
    """``law`` with E_i^ref, alpha and K_s/K_c that give ``targets``;
    CalibrationError if the solve fails."""
    return _calibrate(law.replace(e_i_ref=1.0, alpha=1.0, ks_kc=2.0), targets)


@lru_cache(maxsize=256)
def _calibrate(base: HardeningSoil, targets: Targets) -> HardeningSoil:
    def law_of(x):
        return base.replace(e_i_ref=math.exp(x[0]), alpha=math.exp(x[1]),
                            ks_kc=1.0 + math.exp(x[2]))

    def residual(x):
        law = law_of(x)
        got = measured(law, targets.k0_nc)
        return np.array([math.log(got[0] / targets.e50_ref), math.log(got[1] / targets.eoed_ref),
                         got[2] - targets.k0_nc])

    x = np.array([math.log(2.0 * targets.e50_ref / (2.0 - base.rf)), 0.0, 0.0])
    try:
        f = residual(x)
    except (ValueError, ArithmeticError, lab.LabError) as err:
        raise CalibrationError(f"the first guess cannot be tested ({err})") from None
    for _ in range(ITERATIONS):
        if np.max(np.abs(f)) <= TOLERANCE:
            return law_of(x)
        jac = np.empty((3, 3))
        h = 1e-6
        for j in range(3):
            y = x.copy()
            y[j] += h
            try:
                jac[:, j] = (residual(y) - f) / h
            except (ValueError, ArithmeticError, lab.LabError) as err:
                raise CalibrationError(f"the tests fail near the solution ({err})") from None
        try:
            dx = np.linalg.solve(jac, -f)
        except np.linalg.LinAlgError:
            raise CalibrationError("the data do not determine the internal parameters") from None
        step = 1.0
        for _half in range(30):
            y = x + step * dx
            try:
                g = residual(y)
                if np.max(np.abs(g)) < np.max(np.abs(f)):
                    break
            except (ValueError, ArithmeticError, lab.LabError):
                pass
            step *= 0.5
        else:
            raise CalibrationError("the solve does not converge (the data may be "
                                   "incompatible: E_oed, K_0^nc and E_50 with this E_ur)")
        x, f = y, g
    if np.max(np.abs(f)) <= TOLERANCE:
        return law_of(x)
    raise CalibrationError("the solve does not converge in its iterations")
