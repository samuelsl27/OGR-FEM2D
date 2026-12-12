# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The one place where the model's signs become the engine's (spec 004, RF-8,
D6; rule 10 of AGENTS.md).

The model, and its file, keep the user's convention:

* the field stress, COMPRESSION POSITIVE (the geotechnical custom);
* a NORMAL load, positive when it pushes into the ground (D08 of the
  interface analysis: "empuja hacia el interior");
* the other orientations of a load, positive along the core's direction
  (``ogr_core.loads.DistributedLoad.direction_vector``): a force, as the
  engine's;
* displacements along +x and +y, as the engine's.

The engine is TENSION POSITIVE, and its normal traction on a side is
positive outward of the element, a pull (docs/motor/entrada.md). So two
things change sign, here and nowhere else: the field stress (through
``engine.initial_stress``, which takes compression positive and gives the
engine's, spec 002) and the normal load.

The results come back the same way (spec 005, D1): the engine's numbers, as
the results file keeps them, become the user's here and nowhere else:

* stresses, COMPRESSION POSITIVE: every component changes sign, the shear
  too, so that a principal direction stays where it was;
* strains, SHORTENING POSITIVE (Jaeger, Cook and Zimmerman 2007, Eqs.
  2.169-2.170 and 2.231): every component, the engineering shear strain
  too, changes sign;
* displacements, along +x and +y as the engine's: unchanged (JCZ's own
  x* = x - u, Eq. 2.168, is NOT followed: the model's displacements are
  along the axes, spec 004, D6).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import numpy as np

from ..engine import initial_stress as ini
from ..engine.model import EngineModel
from . import model as md

Stress = tuple[float, float, float, float]


def field_stresses(base: EngineModel, f: md.ConstantField | md.GravityField
                   ) -> tuple[Stress, ...]:
    """The field at every integration point of ``base``, the engine's sign
    (tension positive), from the model's (compression positive)."""
    if isinstance(f, md.ConstantField):
        return ini.constant_field(base, f.sigma_1, f.sigma_3, f.sigma_z, f.angle)
    return ini.gravitational_field(base, f.surface, list(f.strata))


def engine_normal(value: float) -> float:
    """The engine's normal traction (outward of the element, a pull) of a
    model's normal load (into the ground, a push)."""
    return -value


def engine_lab(value: float) -> float:
    """The engine's stress or strain of a laboratory test's (spec 022,
    D13): the user's compression and shortening positive, the engine's
    tension and lengthening positive."""
    return -float(value)


# ------------------------------------------------------------ the results
def user_stress(engine):
    """The user's stresses (compression positive) of the engine's (tension
    positive): any array whose last axis is (xx, yy, zz, xy)."""
    return -np.asarray(engine, dtype=float)


def user_total_stress(engine, pressures):
    """The user's TOTAL stresses (compression positive) of the engine's
    EFFECTIVE ones and the pore pressure of every point (spec 010, D1 and
    D12): sigma = sigma' - p m in the engine's sign, m = (1, 1, 1, 0), so
    sigma_user = sigma'_user + p m. The one place of this conversion.
    ``pressures`` None: no water, the effective are the total."""
    out = user_stress(engine)
    if pressures is None:
        return out
    p = np.asarray(pressures, dtype=float)
    out = out.copy()
    out[..., :3] += p[..., None]
    return out


def user_pore(pressures, n: int):
    """The pore pressure of every point as a tensor (p, p, p, 0) (P, 4),
    compression positive, for what reads the stresses (spec 010, D12);
    zero without water."""
    out = np.zeros((n, 4))
    if pressures is not None:
        out[:, :3] = np.asarray(pressures, dtype=float)[:, None]
    return out


def engine_stress(user):
    """The engine's stresses (tension positive) of the user's: the inverse
    of user_stress, for what the results compute with the engine's laws
    (the strength factor, spec 008, D10)."""
    return -np.asarray(user, dtype=float)


def user_strain(engine):
    """The user's strains (shortening positive) of the engine's B u
    (lengthening positive), engineering shear included."""
    return -np.asarray(engine, dtype=float)


def user_displacement(engine):
    """The user's displacements: the engine's, along +x and +y."""
    return np.asarray(engine, dtype=float)


def user_axial(engine):
    """The user's axial force of a liner, COMPRESSION POSITIVE (the
    geotechnical custom, as the stresses; spec 013, D2), of the engine's
    (tension positive). Its moment and its shear force are the engine's:
    M positive pulls the face on the right of the liner's direction, and
    V = dM/ds (docs/motor/vigas.md). The one place of this conversion."""
    return -np.asarray(engine, dtype=float)


def user_bolt(engine_per_metre, spacing: float):
    """The user's force of a bolt (its axial force, or the force per unit
    length of its interface) from the engine's per metre out of the plane:
    PER BOLT, times its spacing (spec 014, D6), and TENSION POSITIVE, as the
    engine (D3: the magnitude of a bolt, the one the program of reference
    gives; a pull-out gives tau < 0 at the head). The one place of this
    conversion."""
    return np.asarray(engine_per_metre, dtype=float) * float(spacing)


def user_joint_normal(engine_sigma_n):
    """The user's normal stress of a joint (spec 015, D8): COMPRESSION
    POSITIVE, the geotechnical custom, from the engine's tension positive.
    The shear stress, the jumps (d_n positive when it opens) and the slip
    stay as the engine gives them. The one place of this conversion."""
    return -np.asarray(engine_sigma_n, dtype=float)
