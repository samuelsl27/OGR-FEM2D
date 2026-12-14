# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The rules of the shear strength reduction (spec 009, D5, D6, D8, D9, D10;
the documentation, docs/motor/reduccion.md).

``reduced(law, F)`` is the law with its strength divided by the factor F,
the same law (``replace``), so that a reduced law is one more row of the
material table and the engine does not know it is reduced (rule 11):

* **Mohr-Coulomb**: c / F and arctan(tan phi / F) (Griffiths and Lane 1999,
  Geotechnique 49(3), Eqs. 4 and 5, p. 390; Sysala et al. 2021, IJNAMG 45,
  Eq. 2.1, p. 5 of the arXiv copy); the dilatancy as the friction,
  arctan(tan psi / F) (Sysala et al. 2021, Eq. 2.1: D6), so that psi_F <=
  phi_F always and an associated law stays associated; the tension cut-off
  sigma_t / max(F, 1) (D5: no source read; it is a strength of the
  material). With residual values, the residual ones by the same F (D10: no
  source; the result says so). The apex does not move, (c / F) cot(phi_F) =
  c cot(phi), so a cut-off divided by F < 1 would end above it, where spec
  008 refuses it (D3); below 1 the cut-off stays as it is (the owner's
  decision of 2026-12-05, found in T1). Every copy is a valid law
  (engine/model.py).
* **Drucker-Prager**: c, phi and psi as Mohr-Coulomb; its match (eta, xi,
  eta_bar of de Souza Neto et al. 2008, Eqs. 6.122-6.124) is a property of
  phi, psi and the fit, so it is matched again to the reduced angles, not
  divided (D8: the plane-strain match is not linear in phi).
* **elastic**: itself; nothing to reduce.
* **Hoek-Brown**: refused (D9), until Benz et al. (2008) is read.
* **the power curve** (spec 020, D11): tau / F exactly, a / F with b, d and
  the dilatancy ratio as they are (the apex, sigma_n = -d, does not move, as
  that of Mohr-Coulomb).
* **the jointed rock** (spec 025, D9): its matrix by the rule of the
  matrix's law above (Hoek-Brown, refused) and every family by the rule of
  its joint (joint.reduced: the materials' rules, Barton-Bandis tau_B / F;
  a family whose property is not marked, kept).

With F = 1 the law is returned itself, bit for bit: arctan(tan x) is not x
in the last bit, and the trial with F = 1 has to be the stage as computed.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

from .drucker_prager import DruckerPrager
from .anisotropic import ELASTIC_LAWS
from .cam_clay import ModifiedCamClay
from .strain_hardening import StrainHardening
from .hardening_soil import HardeningSoil
from .hoek_brown import HoekBrown
from .mohr_coulomb import MohrCoulomb
from .power_curve import PowerCurve


class NotReducible(ValueError):
    """A law the strength reduction does not know how to reduce (D9)."""


def angle(value: float, factor: float) -> float:
    """arctan(tan(value) / factor): a friction or dilatancy angle reduced."""
    return math.atan(math.tan(value) / factor)


def reduced(law, factor: float):
    """``law`` with its strength reduced by ``factor`` (the module's notes).
    ``factor`` is a finite number > 0; 1 gives the law itself."""
    if not (isinstance(factor, (int, float)) and math.isfinite(factor) and factor > 0.0):
        raise ValueError(f"the reduction factor needs a finite number > 0, not {factor!r}")
    if isinstance(law, HoekBrown):
        raise NotReducible(
            "Hoek-Brown is not reduced: the criterion has no exact reduction without "
            "Benz et al. (2008), and the fit of Hammah et al. (2005) depends on a range "
            "of stresses it does not say how to choose (spec 009, D9)")
    if isinstance(law, ModifiedCamClay):
        raise NotReducible(
            "modified Cam-Clay is not reduced: it has no c or phi, and reducing M has no source "
            "here (spec 023, D13)")
    if isinstance(law, StrainHardening):
        raise NotReducible(
            "the hardening-softening law is not reduced: no source says what to reduce (its "
            "limit friction, its table, its cohesion) (spec 024, D13)")
    if isinstance(law, HardeningSoil):
        raise NotReducible(
            "Hardening Soil is not reduced: no source says what to reduce (its failure, its "
            "cone, its cap) (spec 026, D15)")
    from . import jointed_rock as _jointed        # it imports joint, which imports this
    if isinstance(law, _jointed.JointedRock):
        return law if factor == 1.0 else _jointed.reduced(law, factor, reduced)
    if isinstance(law, ELASTIC_LAWS):
        return law
    if isinstance(law, PowerCurve):
        return law if factor == 1.0 else law.replace(a=law.a / factor)
    if not isinstance(law, (MohrCoulomb, DruckerPrager)):
        raise NotReducible(f"no reduction rule for {type(law).__name__}")
    if factor == 1.0:
        return law
    tension_factor = max(factor, 1.0)       # the apex does not move: see the notes
    changes = {"cohesion": law.cohesion / factor, "phi": angle(law.phi, factor),
               "psi": angle(law.psi, factor)}
    if isinstance(law, MohrCoulomb):
        if law.tension is not None:
            changes["tension"] = law.tension / tension_factor
        if law.residual_cohesion is not None:
            changes["residual_cohesion"] = law.residual_cohesion / factor
            changes["residual_phi"] = angle(law.residual_phi, factor)
        if law.residual_tension is not None:
            changes["residual_tension"] = law.residual_tension / tension_factor
    return law.replace(**changes)
