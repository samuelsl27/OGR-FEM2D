# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The common contract of a constitutive law (spec 008, D1 and RF-8; the
documentation, docs/motor/leyes.md).

A law is an immutable object with its parameters. Every law of the engine
(elastic.Elastic, mohr_coulomb.MohrCoulomb and those that follow) gives:

* ``n_state``: how many state variables it keeps at every integration point,
  a fixed number per law (0 for the elastic law and the perfect
  Mohr-Coulomb; the brittle drop to residual will keep one). They are
  floats, one row per point, so that they cross to Rust as one array;
* ``integrate(stress, state, strain_increment)``: the incremental
  constitutive function of one point (de Souza Neto et al. 2008, Eq. 4.60):
  from the stress and the state at the START of the step and the strain
  increment of the whole step, the stress and the state at its end, the
  mode of failure and the consistent tangent of that update (Eq. 4.81). The
  solver calls it in every iteration from the converged start of the step
  (Box 4.2), so the state it returns is only kept when the step converges
  (spec 008, D2);
* ``brittle``: whether its first state variable is the MARK of a point that
  has failed, which the law reads and the SOLVER writes (spec 008, D5 bis):
  ``integrate`` never changes it. An unmarked point is the law's peak
  strength, perfectly plastic; when a step converges with unmarked points
  yielding (they have reached their peak), the solver marks them and solves
  the step again from its start (solver.py, "The brittle drop");
* ``marks_mechanisms`` (optional, False): a law with ONE MARK PER MECHANISM
  in its state (the jointed rock of spec 025, D10: its matrix and each
  family of planes), which it reads and never writes, like ``brittle``; its
  ``reached(start, end)`` gives the state ``start`` with the marks of the
  mechanisms that reached their peak unmarked in a converged step whose end
  state is ``end``, or None, and the solver marks them and solves the step
  again;
* ``replace(**changes)``: a copy with other parameters, the same law (for
  the strength reduction of spec 009, whose rule per law is that spec's).

Conventions (rule 10; spec 001, D1): tension positive; a stress is
(sigma_xx, sigma_yy, sigma_zz, tau_xy) and the strain increment
(d_eps_xx, d_eps_yy, d_gamma_xy) in plane strain, four components
(r, z, theta, rz) in axisymmetry, with a 3 x 3 or a 4 x 4 tangent.
Parameters in consistent units and angles in radians: the user's units and
degrees stay in the model (rule 11).

The mode (spec 008, D11) is a set of bits, so that later laws can add their
own (spec 025, the families of joints): SHEAR, a return to a shear surface
(or, in a critical state law, to its yield surface); TENSION, to a tension
surface; RESIDUAL, the point is on its residual strength; DRY, a return on
the dry side of a critical state law, where it softens (spec 023, D12);
SOFTENING, a return where the strength of a hardening law falls with its
hardening parameter (spec 024, D9); JOINT, a return in which a family of
planes of a jointed rock slips or opens (spec 025, D12); CAP, a return to the
cap of a law with volumetric hardening, and FAILURE, a return of a hardening
law to its ultimate (Mohr-Coulomb) surface (the Hardening Soil of spec 026,
D12). 0 is elastic.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import dataclasses
from typing import NamedTuple, Protocol

Stress = tuple[float, float, float, float]

#: The bits of the mode of failure of a point (D11).
SHEAR, TENSION, RESIDUAL, DRY, SOFTENING, JOINT, CAP, FAILURE = 1, 2, 4, 8, 16, 32, 64, 128


class LawUpdate(NamedTuple):
    """What a law gives back for one point and one step."""
    stress: Stress
    state: tuple[float, ...]
    mode: int
    #: d sigma / d eps, consistent with this update: 3 x 3 in plane strain,
    #: 4 x 4 in axisymmetry
    tangent: list[list[float]]
    #: the region of the return, for the tests and the diagnostics
    #: ("elastic", "plane", "right edge", ...)
    region: str = "elastic"


class Law(Protocol):
    """The contract (see the module's notes)."""
    young: float
    poisson: float
    n_state: int
    brittle: bool

    def integrate(self, stress: Stress, state: tuple[float, ...],
                  strain_increment: tuple[float, ...]) -> LawUpdate:
        ...

    def replace(self, **changes) -> "Law":
        ...


class LawParameters:
    """What every law of the engine shares: no state unless it says so, and
    the copy with other parameters (the laws are frozen dataclasses)."""
    n_state = 0
    brittle = False
    marks_mechanisms = False

    def replace(self, **changes):
        """The same law with the parameters ``changes`` changed; unknown
        ones are refused by the dataclass."""
        return dataclasses.replace(self, **changes)


def state_width(laws) -> int:
    """The state variables per point of a model: the most any of its laws
    keeps (each law reads its own first ``n_state``)."""
    return max((law.n_state for law in laws), default=0)
