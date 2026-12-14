# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The factor against slip on planes of a given orientation (spec 025, D8,
D21): the post-process of ubiquitous joints, and the share of the planes of
a jointed rock in its strength factor.

**The factor of a plane**: with the tractions on the plane, sigma_n = n .
sigma n and tau = s . sigma n (Jaeger, Cook and Zimmerman 2007, Eqs.
(3.21)-(3.22); the engine's convention, tension positive), the shear
strength of the plane's joint property at its sigma_n (spec 015: Coulomb, c
- sigma_n tan phi; Barton-Bandis, Barton and Choubey 1977, Eq. 2) over
|tau|. **Beyond its tension cut-off** (sigma_n > sigma_t; Barton-Bandis has
none, sigma_t = 0) the plane is open: no number, «tension», as the strength
factor of spec 008 says it (the program of reference gives 0, which looks
like a factor: RF-7). With tau = 0 the plane carries no shear: infinite (as
a quantity drawn, no value). The
post-process has no history: the PEAK strength; inside a jointed rock, the
strength the plane has (its mark: the residual once marked).

**The post-process** (``Definition``): up to three families and whether
the factor is the least of the joints and of the rock (the strength factor
of spec 008 of the point's law, results/strength.py: a definition of this
program, said as such) or of the joints only. It reads the stresses of the
results and changes none: it is not in the fingerprint of the model.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from ..engine.reference import jointed_rock as jr

#: why a plane has no factor: it is open (beyond its tension cut-off)
TENSION = "tension"


@dataclass(frozen=True)
class Definition:
    """The post-process in the engine's terms: its families (jointed_rock.
    Family, the inclination in radians and the joint law) and whether the
    rock takes part."""
    families: tuple = ()
    rock: bool = False

    @property
    def defined(self) -> bool:
        return bool(self.families)


def definition(m) -> Definition:
    """The post-process of the model ``m`` (model.Ubiquitous) in the
    engine's terms; empty without a model or without families, and the
    families whose property is missing or elastic left out (the model's rule
    says so)."""
    if m is None:
        return Definition()
    from ..model import model as md
    u = m.ubiquitous
    out = []
    for f in u.families:
        p = m.joint_property(f.property)
        if p is None or p.criterion == md.JOINT_ELASTIC:
            continue
        out.append(jr.Family(math.radians(f.inclination), md.joint_law(p)))
    return Definition(tuple(out), bool(u.rock))


def plane_factor(family: jr.Family, stress, marked: bool = False) -> tuple[float, str | None]:
    """(F, None), or (NaN, TENSION), of one family at the engine's
    ``stress`` (sigma_xx, sigma_yy, sigma_zz, tau_xy), tension positive."""
    sn, tau = jr._plane(family, stress)
    strength, _slope, cut, _tpsi = jr._strength(family, marked, sn)
    scale = max(1.0, *(abs(x) for x in stress))
    if sn - cut > 1e-12 * scale:
        return math.nan, TENSION
    if tau == 0.0:
        return math.inf, None
    return max(strength, 0.0) / abs(tau), None


def families_factor(families, stress, marks=None) -> tuple[float, str | None]:
    """The least of ``families`` at ``stress`` (each with its mark); NaN with
    TENSION if any is open."""
    best = math.inf
    for k, f in enumerate(families):
        v, why = plane_factor(f, stress, bool(marks[k]) if marks is not None else False)
        if why is not None:
            return math.nan, why
        best = min(best, v)
    return best, None


def factor(d: Definition, stress, law=None, state=()) -> tuple[float, str | None]:
    """The post-process at one point: the least of the families and, with
    ``d.rock``, of the strength factor of ``law`` (the point's law and
    state; none: the joints only). An elastic law has no strength: the
    joints."""
    v, why = families_factor(d.families, stress)
    if why is not None or not d.rock or law is None:
        return v, why
    from . import strength
    rock, reason = strength.factor(law, tuple(float(x) for x in stress), state)
    if reason == strength.TENSION:
        return math.nan, reason
    return (min(v, rock), None) if not math.isnan(rock) else (v, None)


def factors(d: Definition, stresses, laws=None) -> np.ndarray:
    """``factor`` at every point: ``stresses`` (n, 4) of the engine, ``laws``
    one (law, state) per point (with ``d.rock``)."""
    out = np.empty(len(stresses))
    for k, s in enumerate(stresses):
        law, state = laws[k] if laws is not None else (None, ())
        out[k] = factor(d, s, law, state)[0]
    # no shear on any plane: no ratio to show (drawn as no value, as NaN)
    out[np.isinf(out)] = np.nan
    return out
