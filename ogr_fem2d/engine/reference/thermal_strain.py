# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The thermal strain of the points of the stress analysis (spec 030, D3-D5,
D9): an initial strain, eps0 = eps m with m = (1, 1, 1, 0), on the stress
components (xx, yy, zz, xy), or (r, z, theta, rz) in axisymmetry. The engine
knows a strain per point, not a temperature (rule 11): the model turns its
temperatures into these strains (model/thermal.py).

Sources:

* Zienkiewicz, O. C. and Taylor, R. L. (2000). *The Finite Element Method*,
  vol. 1, 5th ed.: the law with an initial strain, sigma = D (eps - eps0)
  + sigma0, Eq. (2.5), p. 22; the thermal one of an isotropic material,
  eps0 = alpha theta (1, 1, 1, 0, 0, 0), Eq. (4.26), p. 94, and in plane
  strain the stress perpendicular to the plane it causes, Eqs. (4.27)-(4.28);
  in axisymmetry, alpha theta (1, 1, 1, 0) on (r, z, theta, rz), Eq. (5.8),
  p. 115.
* Jaeger, J. C., Cook, N. G. W. and Zimmerman, R. W. (2007). *Fundamentals
  of Rock Mechanics*, 4th ed., §7.8, Eqs. (7.125)-(7.132), pp. 198-199:
  linear thermoelasticity, with "thermal stresses" 3 beta K theta
  (compression positive there; tension positive here, rule 10).
* de Souza Neto, E. A., Perić, D. and Owen, D. R. J. (2008), Box 4.2 and
  §7.2.3: the elastic predictor sigma_n + D d_eps and the return from it,
  which depend on the trial stress and the state at the start of the step
  alone.

How it enters (D3): in the increment of the stage's load factor from
lambda_n to lambda_n+1, the stress at the start of every point is given to
the variant as sigma_n - d_lambda S, with S = D eps0 of the whole stage
(``stress_shift``): the trial is then sigma_n + D (d_eps - d_lambda eps0),
with the component out of the plane, which the three components of the
strain in plane strain cannot carry. Exact for every law whose update
depends only on its trial stress and its state at the start; the laws
ADMITTED are those, each with its test of the same predictor
(tests/test_thermal_strain_v0134.py); the others are REFUSED (D4).

The beams (D9): every component of a section, a strip of one metre in plane
strain (E / (1 - nu^2), spec 013, D5), stretches (1 + nu) eps along its
axis (Eq. 4.28 with the strip in the place of the plane): ``beam_factor``.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

import numpy as np

from .. import interface

#: m: the thermal strain has no shear (ZT Eq. 4.26)
M = np.array([1.0, 1.0, 1.0, 0.0])

#: the laws whose update depends on the trial stress and the state alone (D4)
ADMITTED = (interface.ELASTIC, interface.MOHR_COULOMB, interface.DRUCKER_PRAGER,
            interface.HOEK_BROWN, interface.POWER_CURVE, interface.ANISOTROPIC,
            interface.STRAIN_HARDENING, interface.JOINTED_ROCK)
#: the laws refused, and why (D4)
REFUSED = {
    interface.DUNCAN_CHANG: "Duncan-Chang",
    interface.CAM_CLAY: "modified Cam-Clay",
    interface.HARDENING_SOIL: "Hardening Soil",
}
WHY_REFUSED = ("its stiffness depends on the stress, so a thermal strain is not a shift of its "
               "elastic predictor, and there is no source for it here (spec 030, D4)")


def refusal(law) -> str | None:
    """Why ``law`` cannot take a thermal strain, or None."""
    kind = int(law.KIND)
    if kind in REFUSED:
        return f"{REFUSED[kind]}: {WHY_REFUSED}"
    if kind not in ADMITTED:
        return f"the law of kind {kind} has no test of the same predictor (spec 030, D4)"
    return None


def isotropic_matrix(young: float, poisson: float) -> np.ndarray:
    """D, 4 x 4 on (xx, yy, zz, xy): lambda + 2G on the normal diagonal,
    lambda off it, G on the shear (ZT Eq. 5.12 in the order of the stress)."""
    lam = young * poisson / ((1.0 + poisson) * (1.0 - 2.0 * poisson))
    g = young / (2.0 * (1.0 + poisson))
    d = np.full((4, 4), 0.0)
    d[:3, :3] = lam
    d[0, 0] = d[1, 1] = d[2, 2] = lam + 2.0 * g
    d[3, 3] = g
    return d


def elastic_matrix(law) -> np.ndarray:
    """D, 4 x 4 in the order of the stress, of an admitted law: the inverse
    of its compliance on the global axes for the anisotropic elasticity
    (spec 022), E and nu otherwise (a jointed rock, those of its matrix)."""
    why = refusal(law)
    if why is not None:
        raise ValueError(why)
    if int(law.KIND) == interface.ANISOTROPIC:
        return np.linalg.inv(np.array(law.compliance(), dtype=np.float64))
    return isotropic_matrix(float(law.young), float(law.poisson))


def stress_shift(laws, strains) -> np.ndarray:
    """S = D eps m of every point, (n, 4): the stress the thermal strain
    ``strains[i]`` of point i would cause if nothing let it expand (the
    clamped block of JCZ Eq. 7.128, with the sign of tension positive: S is
    positive for a heating). A point with no strain gives nought without
    asking its law; a refused law with a strain raises ValueError."""
    strains = np.asarray(strains, dtype=np.float64)
    if len(strains) != len(laws):
        raise ValueError("one thermal strain per integration point")
    if not np.all(np.isfinite(strains)):
        raise ValueError("a thermal strain is not finite")
    out = np.zeros((len(laws), 4))
    cache: dict[int, np.ndarray] = {}
    for i, (law, eps) in enumerate(zip(laws, strains)):
        if eps == 0.0:
            continue
        d = cache.get(id(law))
        if d is None:
            d = cache[id(law)] = elastic_matrix(law)
        out[i] = d @ (eps * M)
    return out


def beam_factor(poisson: float) -> float:
    """1 + nu: the stretch of a strip in plane strain per unit of free
    thermal strain (ZT Eq. 4.28; D9)."""
    if not math.isfinite(poisson):
        raise ValueError("the Poisson's ratio of a beam is not finite")
    return 1.0 + poisson
