# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The strength factor of a point (spec 008, D10; the quantity of spec 005,
D4, moved here).

**A definition of this program, said as such**: no scientific source read
defines it (the reference program's T05 gives S_max / sqrt(J2) with no
source, and only for a = 1/2). Here it is

    F = sqrt(J2)_max(p, theta) / sqrt(J2),

the ratio between the sqrt(J2) that the yield surface of the point's law
admits at the same mean stress p and the same Lode angle theta, and that of
the point: 1 on the surface, above 1 inside, below 1 nowhere once the
iterations have converged. It is built from each law's own surface, with no
formula of its own:

* Mohr-Coulomb in invariants, de Souza Neto, Perić and Owen (2008), Eq.
  (6.119), with the Lode angle of Eq. (6.97), tension positive:
      Phi = (cos theta - sin theta sin phi / sqrt 3) sqrt(J2) + p sin phi - c cos phi,
  so sqrt(J2)_max = (c cos phi - p sin phi) / (cos theta - sin theta sin phi / sqrt 3);
* Drucker-Prager, Eq. (6.121): sqrt(J2)_max = xi c - eta p;
* Duncan-Chang (spec 022, part F): its strength is Mohr-Coulomb's with its
  c and phi (Duncan and Chang 1970, Eq. 6), the same formula;
* modified Cam-Clay (spec 023, D17): the critical state line, F = M p' / q
  with p' the effective mean stress, compression positive, and q = sqrt(3
  J2) (Potts and Zdravkovic 1999, §7.9.1: the final state of a soil taken
  to failure);
* the hardening-softening law (spec 024, D17): Mohr-Coulomb's formula with
  its ULTIMATE surface, "the yield surface which is reached when all
  cohesion has vanished and when the frictional resistance has been
  mobilised fully" (de Borst 1986, p. 48): the limit phi and c* = 0 with
  the softening of the cohesion (c without it; with a table, its last row);
* the jointed rock (spec 025, D19): the least of the factor of its matrix
  (by the rule of the matrix's law, with its mark) and of the factor of
  every family against slip on its planes (results/ubiquitous.py, with the
  family's mark), «tension» when a family is open;
* generalized Hoek-Brown (Clausen 2007, Eq. 6.7): along the ray of the
  point's deviator from its mean stress, the scale that meets the
  criterion, by bisection (the criterion has no closed form in invariants
  for a != 1/2).

With the law of the point's state: the residual one where the point is
marked (spec 008, D5). No number (NaN) where it has no meaning, and why
(``REASONS``): an elastic material; a hydrostatic state (J2 = 0, no
ratio); a state beyond the tension cut-off or the apex (the reference
program shows «Tension» there as a state, not a number; I02 of the
interface analysis).

The stresses come in the engine's convention, tension positive; the
results give the user's (``model/conventions.py`` converts, in one place).

Author: Samuel Sáez López
"""
from __future__ import annotations

import math

import numpy as np

from ..engine.reference import drucker_prager as dp
from ..engine.reference import hoek_brown as hb
from ..engine.reference import mohr_coulomb as mc
from ..engine.reference.anisotropic import ELASTIC_LAWS
from ..engine.reference.duncan_chang import DuncanChang, friction
from ..engine.reference.cam_clay import ModifiedCamClay
from ..engine.reference.strain_hardening import StrainHardening
from ..engine.reference.hardening_soil import HardeningSoil
from ..engine.reference.jointed_rock import FAMILY_STATE, FIRST, JointedRock

#: Why a point has no factor.
ELASTIC, HYDROSTATIC, TENSION = "elastic", "hydrostatic", "tension"
REASONS = (ELASTIC, HYDROSTATIC, TENSION)


def _invariants(s):
    """(p, sqrt(J2), Lode theta, principal sigma_1 >= sigma_2 >= sigma_3) of
    (sxx, syy, szz, txy), tension positive."""
    p = (s[0] + s[1] + s[2]) / 3.0
    dev = np.array([[s[0] - p, s[3], 0.0], [s[3], s[1] - p, 0.0], [0.0, 0.0, s[2] - p]])
    j2 = 0.5 * float(np.sum(dev * dev))
    j3 = float(np.linalg.det(dev))
    root = math.sqrt(max(j2, 0.0))
    if root == 0.0:
        theta = 0.0
    else:
        arg = -3.0 * math.sqrt(3.0) * j3 / (2.0 * root ** 3)              # Eq. (6.97)
        theta = math.asin(max(-1.0, min(1.0, arg))) / 3.0
    hi, lo, _ = mc.principal_in_plane(s[0], s[1], s[3])
    principal = sorted((hi, lo, s[2]), reverse=True)
    return p, root, theta, principal


def factor(law, stress, state=()) -> tuple[float, str | None]:
    """(F, None), or (NaN, reason) for the engine's ``law`` at ``stress``
    (tension positive) with the point's ``state``."""
    if isinstance(law, ELASTIC_LAWS):
        return math.nan, ELASTIC
    if isinstance(law, JointedRock):
        return _jointed(law, stress, state)
    if getattr(law, "brittle", False) and state and state[0]:
        law = law.residual()
    p, root, theta, s = _invariants(stress)
    if root <= 1e-12 * max(1.0, abs(p)):
        return math.nan, HYDROSTATIC
    if isinstance(law, ModifiedCamClay):
        # the critical state line as the strength (spec 023, D17): M p' / q
        return ((law.m * -p / (math.sqrt(3.0) * root), None) if p < 0.0
                else (math.nan, TENSION))
    if isinstance(law, StrainHardening):
        # the ultimate surface (spec 024, D17): c* = c cos phi of the last row
        sf, cf = math.sin(law.phi), math.cos(law.phi)
        last = (0.0 if law.eps_c > 0.0 else law.cohesion) if not law.is_table \
            else law.cohesion * cf
        top = last - p * sf
        bottom = math.cos(theta) - math.sin(theta) * sf / math.sqrt(3.0)
        return (top / bottom / root, None) if top > 0.0 else (math.nan, TENSION)
    if isinstance(law, HardeningSoil):
        # its failure, Mohr-Coulomb with c and phi, and the cut-off not above
        # c cot phi (spec 026, D19)
        law = mc.MohrCoulomb(law.e_ur_ref, law.nu, law.cohesion, law.phi, law.psi,
                             min(law.tension, law.cohesion * math.cos(law.phi)
                                 / math.sin(law.phi)))
    if isinstance(law, (mc.MohrCoulomb, DuncanChang)):
        if getattr(law, "tension", None) is not None and s[0] > law.tension:
            return math.nan, TENSION
        # of Duncan-Chang, the phi of its confining pressure (spec 042, D30)
        phi = friction(law, -s[0])[0] if isinstance(law, DuncanChang) else law.phi
        sf, cf = math.sin(phi), math.cos(phi)
        top = law.cohesion * cf - p * sf
        bottom = math.cos(theta) - math.sin(theta) * sf / math.sqrt(3.0)
        return (top / bottom / root, None) if top > 0.0 else (math.nan, TENSION)
    if isinstance(law, dp.DruckerPrager):
        top = law.xi * law.cohesion - law.eta * p
        return (top / root, None) if top > 0.0 else (math.nan, TENSION)
    if isinstance(law, hb.HoekBrown):
        if s[0] >= law.apex or s[0] > getattr(law, "tension", math.inf):
            return math.nan, TENSION
        dev = [x - p for x in s]

        def f(scale):
            return hb.yield_function(law, p + scale * dev[0], p + scale * dev[2])

        if f(0.0) >= 0.0:
            return math.nan, TENSION
        low, high = 0.0, 1.0
        while f(high) < 0.0:
            low, high = high, 2.0 * high
            if high > 1e12:
                return math.inf, None
        for _ in range(80):
            mid = 0.5 * (low + high)
            if f(mid) < 0.0:
                low = mid
            else:
                high = mid
        return 0.5 * (low + high), None
    raise TypeError(f"no strength factor for {type(law).__name__}")


def _jointed(law: JointedRock, stress, state) -> tuple[float, str | None]:
    """The least of the matrix's and the families' (the module's notes)."""
    from . import ubiquitous
    st = tuple(state) + (0.0,) * (law.n_state - len(state))
    matrix, why = factor(law.matrix, stress, (st[0],) if law.matrix.brittle else ())
    if why == TENSION:
        return math.nan, TENSION
    marks = [st[FIRST + FAMILY_STATE * k] for k in range(len(law.families))]
    planes, open_ = ubiquitous.families_factor(law.families, stress, marks)
    if open_ is not None:
        return math.nan, TENSION
    if math.isnan(matrix):
        return (planes, None) if math.isfinite(planes) else (math.nan, why)
    return min(matrix, planes), None


def factors(laws, stresses, states=None) -> tuple[np.ndarray, list]:
    """F of every point: ``laws`` one per point, ``stresses`` (n, 4) tension
    positive. Returns (values, reasons)."""
    out, why = np.empty(len(stresses)), []
    for k, (law, s) in enumerate(zip(laws, stresses)):
        out[k], reason = factor(law, tuple(float(x) for x in s),
                                () if states is None else tuple(states[k]))
        why.append(reason)
    return out, why
