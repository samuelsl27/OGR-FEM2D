# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
One stage of a static analysis: load steps, full Newton-Raphson equilibrium
iterations with the consistent tangent, and the convergence history (spec
001, RF-5 and RF-6; D7).

Sources:

* the stage load. Zienkiewicz, O. C. and Taylor, R. L. (2000). *The Finite
  Element Method*, 5th ed., vol. 1, Eqs. (2.12)-(2.13b), pp. 24-25: the nodal
  forces are q = K a + f with f containing + int B^T sigma0 dV, "the initial
  stress term", and when "an excavation is made in rock where known tectonic
  stresses exist a removal of material will cause a force imbalance which
  results from the above term". Here the mesh has no hole and every element
  starts at sigma0; the nodes of the hole carry no external force, so the
  imbalance -int B^T sigma0 is the load of the excavation.
* the incremental scheme. de Souza Neto, E. A., Perić, D. and Owen, D. R. J.
  (2008). *Computational Methods for Plasticity*, Wiley, §4.2, pp. 95-100:
  the incremental constitutive function, path-independent within one step,
  sigma_n+1 = sigma(alpha_n, eps_n+1) (Eq. 4.60), so every iteration
  integrates the stress again from the converged state of the step start
  with the whole step's strain increment (Box 4.2, steps vi-vii; Eqs.
  4.75-4.76); the residual r = f_int - f_ext (Eqs. 4.64, 4.72); the correction
  K_T du = -r (Eq. 4.71) with the tangent stiffness K_T assembled from the
  consistent tangent of every point (Eqs. 4.73, 4.80-4.81; Box 4.2, ii-iv);
  load steps as in Box 4.1 (p. 97); and the convergence check of Eq. (4.77),
  ||r|| / ||f_ext|| <= tol (p. 98). The tangent of the Mohr-Coulomb points is
  that of §8.2.4 (mohr_coulomb.py).

Why the full Newton and not the initial stiffness (spec 001, D7): with the
initial stiffness the Mohr-Coulomb cases needed thousands of iterations per
step, with a convergence factor that tended to 1 as the mesh was refined,
and a residual that then no longer bounds the error of the displacement
(changelog v0.0.1, task T7).

The first correction of each step starts from the converged state with no
strain increment: its consistent tangent is the elastic one (every point is
inside or on the surface, and the update with a zero increment is elastic),
so the elastic stiffness is factorised once and reused there. Every later
correction assembles and factorises K_T anew; with non-associated flow it is
not symmetric, and SuperLU solves it as it is.

Since spec 011 (A3, D3), inside a scope of ``elastic_kept`` (the trials of a
strength reduction open one), the elastic stiffness and its factorisation
are kept for the next solve with the same geometry, the same E and nu and
the same free degrees of freedom (``_elastic_of``): the trials solve one
stage again and again with reduced laws, whose E and nu are those of the
stage, and assembled it each time in Python (a fifth of a trial). The same
arithmetic, so the same bits; only the last two are kept, and nothing
outside a scope.

Automatic increment cutting (§5.4.3, pp. 123-124, and Fig. 5.2): when an
increment does not converge in the iterations allowed, a point cannot be
updated (an iterate far from equilibrium can send a point to a state a law
refuses, as the apex of Drucker-Prager with psi = 0), or the tangent is
singular (a zero pivot, also in Fig. 5.2; spec 007, T2: a point at an apex
has no stiffness, Remark 8.3, but that of Mohr-Coulomb since spec 038, D3,
which has the one of Clausen 2007), the increment is split into two equal halves and restarted
from the last converged state. It stops, and the error is raised, after
``max_cuts`` cuts in the stage. (Counting successive cuts only, as the text
of §5.4.3 does, never ends when the failure is tied to a load level and not
to the size of the increment: each converged half resets the count and the
last piece is halved again and again.) A cut changes the path, not the
equilibrium sought; the result says how many there were (rule 12), and
every increment tried, with how it ended (``Increment``).

The collapse load (spec 007, D2): de Souza Neto et al. (2008), §7.5.3, p.
251, define it as "the load above which equilibrium iterations can no
longer converge for a sufficiently small load increment". A stage whose
increment still fails once the cuts are used up has, here, no equilibrium
at the load it was asked for: the error carries ``reached``, the load factor
converged so far (from 0 to 1), which bounds the collapse load from below,
and ``smallest``, the smallest increment tried, the "sufficiently small" of
the definition.

The steps of a stage (spec 007, D3, modified on 2026-11-28): three ways,
one at a time.

* ``steps`` equal increments (Box 4.1);
* ``factors``, the load factors at the end of each increment, given (de
  Souza Neto et al. 2008, §5.4.1, p. 120: the load factors of the steps
  are input data): increasing, in (0, 1], the last one 1;
* ``automatic``, the increment size of Crisfield, M. A. (1991).
  *Non-linear Finite Element Analysis of Solids and Structures*, vol. 1,
  Wiley, §9.5, Eq. (9.40), p. 287: after an increment of size dl_o that
  took I_o iterations, the next one is dl_n = dl_o (I_d / I_o)^n, with I_d
  the desired number of iterations ("I_d ~ 3") and n = 1/2 ("Ramm suggested
  that n should be set to 1/2 and this approach has since been adopted by
  the author"); "the user should provide a maximum and, possibly, a minimum
  increment size", and the first one. The minimum bounds what the rule
  proposes, never a cut ("too high a minimum increment size can interfere
  with the increment-cutting procedure"). The last increment ends at 1.

In the three, a failed increment is cut as above, and the stage goes on
from the cut ones to the target it had; only when no target is left does
the automatic size propose the next one.

The line search (spec 007, T9; D5): Crisfield, M. A. (1991), vol. 1, §9.2,
pp. 254-265, a "slack" line search on the full Newton direction. With the
correction dp = K_T^-1 r of an iteration, the out-of-balance force g = f_int
- f_ext = -r and the slope s(eta) = dp . g(eta) along p_0 + eta dp (Eqs. 9.6,
9.8-9.9): if s_0 = s(0) >= 0 the direction is uphill and the search is
abandoned (eta = 1, Fig. 9.5); otherwise eta = 1 is accepted when the ratio
r(eta) = s(eta) / s_0 satisfies |r| < beta_ls (Eq. 9.11; "a suitable value
for beta_ls is of the order of 0.8"), and if not, subroutine SEARCH (pp.
259-261, Fig. 9.3) gives the next eta: linear interpolation between the
smallest eta with a negative ratio and the nearest smaller one with a
positive ratio, at least 0.2 of the way between them, bounded below by
eta_min; with no negative ratio yet, extrapolation between the last two,
bounded by amp times the largest eta so far and by eta_max. The search
fails (Fig. 9.5, ILFAIL = 2: "line-search trouble") when the searches
allowed are used up or the bound is reached twice running; with automatic
increments the book then cuts the increment (LSLOOP, p. 294), and so does
this solver (LineSearchError is one of INCREMENT_FAILURES). The values of
the book's examples (§9.9, pp. 316 and 322): beta_ls = 0.8, amp = 5,
eta_max = 25, eta_min = 0.01, 4 to 6 searches (LSLOOP allows 8). A point
that cannot be updated at a trial eta fails the increment, as at eta = 1:
the book does not say what to do then, and nothing is invented here. Every
extra evaluation of the residual is counted in the increment.

State variables (spec 008, D2): a law may keep variables at every point
(laws.py), the brittle drop to residual its mark. Every iteration
integrates them, like the stresses, from the converged start of the step
(Box 4.2), and only a step that converges keeps what they became: an
iteration, an increment that is cut or a stage that fails leaves no mark.
The variants receive them only when a law of the model has any; a model
with none is solved exactly as before. With the stresses, every point gives
its mode of failure (laws.SHEAR, TENSION, RESIDUAL; spec 008, D11).

The brittle drop (spec 008, D5 bis). The mark of a brittle law (laws.py,
``brittle``) does not change inside the iterations of an increment: they
solve a perfectly plastic problem, the marked points on their residual
strength and the unmarked ones on their peak one. When the increment has
converged, the unmarked points that end it yielding have reached their
peak: they are marked, all of them together, and the SAME increment is
solved again from its converged start, with the marks added; and so on
until no unmarked point yields. Only then is the increment kept: every
unmarked point is inside its peak surface and every marked one has been
integrated with the residual law from the stress the increment started
with, which is the drop. Why not inside the iterations (as D5 was first
written): with an instantaneous drop the increment has many equilibrium
states that the law admits (any set of broken points whose unbroken
neighbours stay inside the peak surface), a point dropped in an iteration
stays dropped (its own strain grows), and the state reached depended on the
path of the iterations: in the brittle hole with axial symmetry imposed the
front ended anywhere from 0.5 % to 5 % beyond the closed form, by the mesh
and the number of steps (changelog v0.0.18, T9). With the marks frozen each
solve has no softening, the marks only grow, and where breaking a point
never unloads another (the rings of the hole, which carry the load side by
side) the marks go up towards the fewest the law admits. To one cell of the
mesh, as measured with cases 011 and 012 (changelog v0.0.22): the points of
a cell cannot stay on the two sides of the stress jump, so the cell of the
front breaks whole or does not break, and when a repeat leaves a cell half
broken its last points and the first of the next one can reach the peak
together, which on very fine meshes moves the front by one cell with the
number of steps.
It does not make a brittle problem well posed: where the points share a
load in series (around a ring of a two-dimensional mesh) the first that
break still shield the rest, and the result depends on the mesh (ibid.).
``repeats`` in the result counts the solves repeated in the stage. A variant
that gives back unmarked a point that was marked would have the increment
repeated for ever: it is refused by its name (TypeError). A law with one
mark per MECHANISM (laws.py, ``marks_mechanisms``: the matrix and every
family of planes of a jointed rock, spec 025, D10) is marked the same way,
by what its ``reached`` says from the state at the start of the increment
and the one it ended with.

The regularized path (spec 011, D14, D17, D18), when ``regularized`` is
given: a stage that does not converge once its cuts are used up, with some
material of a law that takes the viscous term (Mohr-Coulomb without the
brittle drop, Drucker-Prager) and psi < phi, and no brittle law in the
model, is solved again from its start (``force`` goes there at once):

1. LOAD with the viscous term eta_bar = kappa 4 h_c, h_c = E (sin phi -
   sin psi)^2 / (16 (1 - nu^2)) of Vermeer and de Borst (1984), Eq. (8.7),
   in each such material (eta_bar = 4 h on the main plane, so kappa >= 1
   makes each increment elliptic there; reference/mohr_coulomb.py), the
   other materials as they are; the steps, tolerance, iterations, cuts and
   line search of the stage;
2. RELAX: increments with the load held, each to the tolerance, by plain
   Newton: the line search of Crisfield measures the slope against that of
   the start of the increment, s_0, which with the load held is the rounding
   of a converged state (the prototype of spec 007 relaxed without it);
3. CLOSE: every point projected with the inviscid laws (an update with no
   strain, P). The stage has converged when the residual of the projected
   state with the inviscid laws is within the tolerance: a state in
   equilibrium and admissible for the model without viscosity. (A bound on
   the overstress as well was measured to change nothing, spec 011, G3: the
   relative overstress, the largest |sigma - P(sigma)| over the largest
   |sigma|, is only said with the result.) Where points changed region
   while relaxing it is not the state the inviscid return of one step would
   give (spec 011, E4: their plastic strain follows the surfaces they went
   through; the gap grows with eta_bar). The result is the projected state.

The relaxation with the load held is the visco-plastic algorithm of the
strength reduction of Griffiths and Lane (1999), p. 389 ("Perzyna, 1966;
Zienkiewicz & Cormeau, 1974"), whose failure is that it does not converge
in the iterations allowed (p. 391); its source is not read here, and the
closing check stands in for it (D16, D18). Their iteration ceiling, 1000
(p. 391), is the default of ``max_relaxations`` (G3), since "the algorithm
has to work harder to achieve convergence as the 'true' FOS is approached".
``max_relaxations`` used up, or
the viscous loading failing, the stage does not converge: the error of the
NORMAL path is raised, as it was, with ``regularized`` saying why the other
failed (the forced path raises its own, RegularizedPathError). With
``regularized`` None, or a stage that converges, nothing of this happens and
every number is the same, bit for bit (RF-12).

A dynamic stage (spec 028; dynamics.py): with ``dynamics``, each increment
is a step of time, its share of the stage's duration. The load of the stage,
``external_load``, acts whole from the start (what it changes against the
stage before is suddenly there: the weight of a column, an excavation), and
the forces that change in time, at their value at the end of the step; the
inertia, the damping and the springs join the internal forces and the
tangent after everything else, so the iterations, the cuts (a step in two),
the brittle drop and the structures work as in any stage. The residual is
divided by the largest force of the stage so far (``Dynamics.scale``). The
tangent is factorised only when its values change: in an elastic stage, once
for every length of step. There is no regularized path in it, and no stage
"with no load". Without ``dynamics`` nothing of this runs, bit for bit.

Progress and cancelling (spec 007, D10): ``progress`` hears every iteration
and ``should_stop`` is asked before every correction. Neither changes a
number.

Loads in totals (spec 001, D2): the stage receives the TOTAL external force at
its end. The engine takes the internal force of the starting stresses as the
force the stage starts from and goes, in n equal steps, from it to the total
given: step i aims at f_start + (i/n) (f_end - f_start). For the excavation,
f_end = 0 and f_end - f_start is the initial-stress term above.

What differs from Eq. (4.77): it divides by ||f_ext_n+1||, which at the end of
an excavation is zero (the hole is left free). The residual is divided by the
norm of the load of the stage, ||f_end - f_start||, the force the stage has to
take away, which is the scale every step's out-of-balance is measured against.

The rounding floor (spec 002, T6): the residual cannot go below the rounding
of the forces in play, about 1e-16 of the largest of them, whatever the
stage's load. When that load is small beside them (a small surcharge on
ground with large gravitational stresses), the floor divided by the load
can exceed any tolerance, and the stage would never converge. An iteration
whose residual is below NO_LOAD (1e-12) times the largest force in play is
therefore converged too: that residual is rounding, as a load that small
would be. Where the tolerance is reachable the floor is far below it and
changes nothing (the cases of spec 001 give the same numbers, bit for bit).

That floor looks at the loads. When very stiff structures move with a very
soft ground (a beam of E = 2e5 on E = 1e-5: spec 038, D27), the forces that
cancel at a node, K_ij u_j, are 1e10 times the load, and their rounding stays
above any tolerance although the solution is that of the linear system. An
iteration in which nothing yields, whose residual is below ROUNDING times the
norm of |K| |u| (K the elastic stiffness, u the increment), is therefore
converged too, and is told apart as the other (FLOOR). It is looked at only
when the tolerance is not met: elsewhere no number changes.

The tolerance and the step count are the caller's: they change the result,
and the result carries them (rule 12 of AGENTS.md).

Restraints: the listed degrees of freedom do not move in the stage (the
rollers and the fixed outer boundary of the spec 001 cases). Imposed
displacements (spec 002, T6): the increment of the stage on some degrees of
freedom, applied in proportion to the load factor like the loads (the TOTAL
given by the user becomes this increment in analysis.py, D2). Their
out-of-balance, measured with the elastic stiffness, is part of what the
stage has to take away, and goes into the norm the residual is divided by.

Reactions (spec 002, RF-5): on every restrained or imposed degree of
freedom, R = f_int - f_ext at the end of the stage, the force the support
adds to the external one so that the node is in equilibrium; with them, the
external forces and the reactions add up to the internal forces, whose
resultant is zero in plane strain.

The linear solve is SciPy's SuperLU (spec 001, "Fuera de alcance").
Everything per integration point is plain Python, written to be read: this
module is the oracle of the other variants (ADR-0001). Through the interface
of ogr_fem2d.engine.interface (spec 001, T10), solve_stage() drives any
variant; ReferenceVariant is this module's, and update_laws() is its one
call per global iteration.

Author: Samuel Sáez López
"""
from __future__ import annotations

import contextlib
import contextvars
import math
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import NamedTuple

import numpy as np
from scipy.sparse import coo_matrix

from .. import interface
from . import beam as bm
from . import coupling as cp
from . import dynamics as dy
from . import bolt as bt
from . import joint as jt
from . import infinite as inf
from . import link as lk
from . import element_q4 as q4
from . import element_q8 as q8
from . import element_t3 as t3
from . import element_t6 as t6
from . import drucker_prager as dp
from . import hoek_brown as hb
from . import hoek_brown_tension as hbt
from . import mohr_coulomb as mc
from . import power_curve as pcv
from . import anisotropic as an
from . import duncan_chang as dc
from . import cam_clay as ccl
from . import strain_hardening as shl
from . import hardening_soil as hsl
from . import jointed_rock as jrk
from . import lu
from . import thermal_strain as tsx
from . import triangle
from .laws import SHEAR, state_width
from .elastic import Elastic, axisymmetric_matrix, plane_strain_matrix
from .quadrature import AXISYMMETRIC, PLANE_STRAIN, rule_for

Stress = tuple[float, float, float, float]      # sigma_xx, yy, zz, tau_xy


class StateUpdateError(mc.ReturnMappingError):
    """The stress update failed at one integration point (spec 001, RF-4)."""
    #: set when it leaves solve_stage (INCREMENT_FAILURES)
    reached: float | None = None
    smallest: float | None = None
    increments: tuple = ()
    stage_history: tuple = ()

    def __init__(self, element: int, point: int, step: int | None,
                 iteration: int | None, reason: str):
        self.element, self.point = element, point
        self.step, self.iteration = step, iteration
        self.reason = reason
        super().__init__(f"element {element}, integration point {point}, "
                         f"step {step}, iteration {iteration}: {reason}")


class NoLoadError(ValueError):
    """The stage changes nothing: no load and no imposed displacement beyond
    what the starting state already balances."""


#: A stage whose out-of-balance is below this fraction of the largest force
#: in play (the starting internal forces, the total load, the force of the
#: imposed displacements) changes nothing: it is rounding. Two stages with
#: the same total load leave a difference of the order of 1e-16 of the
#: forces, not zero, and dividing the residual by it would chase noise
#: (spec 002, T6).
NO_LOAD = 1e-12

#: The rounding of a product K u, relative to the size of the terms it adds,
#: |K| |u|: a few units in the last place of a double (spec 038, D27). In an
#: elastic iteration the residual measured 0.5 to 1.1e-16 of them, in a
#: model of any stiffness.
ROUNDING = 1e-15


class NotConvergedError(RuntimeError):
    """An increment did not reach the tolerance in the iterations allowed
    (spec 001, RF-6). No result is given; the history is."""
    #: set when it leaves solve_stage (INCREMENT_FAILURES)
    reached: float | None = None
    smallest: float | None = None
    increments: tuple = ()
    stage_history: tuple = ()

    def __init__(self, step: int, history: list[tuple[int, int, float]],
                 dof: int | None = None):
        # the dof with the largest unbalanced force of the last iteration
        # (spec 038, D25): where the increment did not reach the balance
        self.step, self.history, self.dof = step, history, dof
        last = history[-1][2] if history else float("nan")
        super().__init__(f"step {step} did not converge: relative residual "
                         f"{last:.3e} after {history[-1][1] if history else 0} "
                         "iterations")


class SingularTangentError(RuntimeError):
    """The tangent stiffness of an iteration could not be factorised: it is
    singular (spec 007, T2: the points at the apex of Drucker-Prager or of a
    tension cut-off have no stiffness, de Souza Neto et al. 2008, Remark
    8.3; those of Mohr-Coulomb have one since spec 038, D3). A zero pivot is one
    of the failures that cut the increment (their Fig. 5.2)."""
    #: set when it leaves solve_stage (INCREMENT_FAILURES)
    reached: float | None = None
    smallest: float | None = None
    increments: tuple = ()
    stage_history: tuple = ()

    def __init__(self, step: int, iteration: int, reason: str):
        self.step, self.iteration, self.reason = step, iteration, reason
        super().__init__(f"step {step}, iteration {iteration}: the tangent "
                         f"stiffness is singular ({reason})")


class LineSearchError(RuntimeError):
    """The line search of an iteration failed (Crisfield 1991, Fig. 9.5,
    ILFAIL = 2): the searches allowed were used up, or the smallest or the
    largest step length was reached twice running."""
    #: set when it leaves solve_stage (INCREMENT_FAILURES)
    reached: float | None = None
    smallest: float | None = None
    increments: tuple = ()
    stage_history: tuple = ()

    def __init__(self, step: int, iteration: int, reason: str):
        self.step, self.iteration, self.reason = step, iteration, reason
        super().__init__(f"step {step}, iteration {iteration}: line search: {reason}")


class Cancelled(Exception):
    """``should_stop`` said so between two iterations (spec 007, D10): the
    stage is not finished and no result is given."""


#: The failures of an increment that cut it (§5.4.3 and Fig. 5.2): no
#: convergence in the iterations allowed, a point that cannot be updated, a
#: singular tangent. Once the cuts allowed are used up, the last one leaves
#: solve_stage with ``reached`` (the load factor of the stage converged so
#: far, from 0 to 1) and ``smallest`` (the smallest increment tried) set on it
#: (spec 007, D2), and with what the stage did until then: ``increments``
#: (every increment tried, the last one FAILED) and ``stage_history`` (the
#: residual of every iteration), which the results keep (spec 007, D11).
INCREMENT_FAILURES = (NotConvergedError, StateUpdateError, SingularTangentError,
                      LineSearchError)

#: Status of an increment (spec 007, D2 and D12): converged within the
#: tolerance, converged at the rounding floor (NO_LOAD) and not within the
#: tolerance, or cut. And FAILED, the increment that ended a stage that did
#: not converge: it failed with no cut left (only on the error's increments).
CONVERGED, FLOOR, CUT, FAILED = "converged", "floor", "cut", "failed"
#: an increment of the relaxation of the regularized path, the load held
#: (spec 011, D18)
RELAXED = "relaxed"


class Increment(NamedTuple):
    """One increment tried in a stage: its load factors, how it ended (one
    of CONVERGED, FLOOR, CUT; FAILED on a stage that did not converge), why
    it was cut or failed, and the iterations it took (the corrections
    solved)."""
    start: float
    end: float
    status: str
    reason: str = ""
    iterations: int = 0
    #: extra evaluations of the residual made by the line search (T9)
    searches: int = 0


@dataclass(frozen=True)
class LineSearch:
    """Crisfield's (1991) line search, §9.2: the tolerance beta_ls on the
    ratio of slopes (Eq. 9.11), the largest amplification of a step length,
    the largest and the smallest step length, and the searches allowed in
    one iteration. The defaults are the values of the book's examples (§9.9,
    pp. 316 and 322)."""
    tolerance: float = 0.8
    amplification: float = 5.0
    largest: float = 25.0
    smallest: float = 0.01
    searches: int = 6

    def problems(self) -> list[str]:
        out = []
        if not (0.0 < self.tolerance < 1.0):
            out.append("the line search tolerance must be in (0, 1)")
        if not (0.0 < self.smallest < 1.0 < self.largest and self.amplification > 1.0):
            out.append("needs 0 < smallest < 1 < largest and amplification > 1")
        if not (isinstance(self.searches, int) and 1 <= self.searches <= 8):
            out.append("searches must be an integer from 1 to 8 (LSLOOP allows 8)")
        return out


@dataclass(frozen=True)
class Regularized:
    """The regularized path of a stage (spec 011, D14, D17, D18; the
    module's notes): kappa, the viscous term over the threshold of
    ellipticity 4 h_c; the relaxation increments allowed; and ``force``, the
    path from the start without trying the normal one (for the tests and the
    studies). The defaults are those of the study of spec 011, G3
    (CHANGELOG_v0.0.37.md): kappa = 1.25, the least of the candidates and of
    the fewest iterations and the least gap from the inviscid return (E4);
    1000 relaxations, the iteration ceiling of Griffiths and Lane (1999, p.
    391)."""
    kappa: float = 1.25
    max_relaxations: int = 1000
    force: bool = False

    def problems(self) -> list[str]:
        out = []
        if not (self.kappa > 0.0 and math.isfinite(self.kappa)):
            out.append("the regularized path needs kappa > 0")
        if not (isinstance(self.max_relaxations, int) and self.max_relaxations >= 1):
            out.append("the relaxations allowed must be an integer >= 1")
        return out

    def viscosity(self, law) -> float:
        """eta_bar of a law: kappa 4 h_c = kappa E (sin phi - sin psi)^2 / (4
        (1 - nu^2)) (Vermeer and de Borst 1984, Eq. 8.7) for Mohr-Coulomb
        without the brittle drop and Drucker-Prager (its matched c, phi,
        psi: an approximation, D17) with psi < phi; 0 for any other."""
        if not isinstance(law, (mc.MohrCoulomb, dp.DruckerPrager)) or law.brittle:
            return 0.0
        if not law.psi < law.phi:
            return 0.0
        return (self.kappa * law.young * (math.sin(law.phi) - math.sin(law.psi)) ** 2
                / (4.0 * (1.0 - law.poisson ** 2)))


class RegularizedRun(NamedTuple):
    """How a stage went by the regularized path (rule 12; spec 011, D22)."""
    kappa: float
    #: the eta_bar of the stage, each value once (the laws of the model are
    #: per element), in increasing order
    viscosities: tuple[float, ...]
    #: the corrections of the viscous loading, and the relaxation increments
    load_iterations: int
    relaxations: int
    #: the relative overstress before the projection, and the residual of the
    #: projected state with the inviscid laws (relative to the stage's load)
    overstress: float
    closing_residual: float
    #: where the normal path stopped and why (None when forced)
    normal_reached: float | None
    normal_reason: str
    #: the increments of the normal path, the last one FAILED
    normal_increments: tuple = ()


class RegularizedPathError(RuntimeError):
    """The FORCED regularized path did not converge (spec 011, D18): its
    viscous loading failed, or the relaxations allowed were used up."""
    reached: float | None = None
    smallest: float | None = None
    increments: tuple = ()
    stage_history: tuple = ()


#: what a stage that did not converge can raise: the failures of its
#: increments, and RegularizedPathError only from a forced regularized path
STAGE_FAILURES = INCREMENT_FAILURES + (RegularizedPathError,)


def search(etas: list[float], ratios: list[float], ls: LineSearch,
           bound: int) -> tuple[float, int]:
    """Subroutine SEARCH (Crisfield 1991, pp. 259-261): the next step length
    from those tried (``etas``, starting with 0 and 1) and their ratios
    (``ratios``, starting with 1), and the counter ICO of the bounds (0;
    1 once the smallest or the largest is used; 2 when used twice running).
    Returns (eta, bound)."""
    negative = [i for i, r in enumerate(ratios) if r < 0.0]
    largest_so_far = max(etas)
    if negative:
        # the negative ratio nearest the origin, and the positive one
        # closest to it with a smaller step length
        ineg = min(negative, key=lambda i: etas[i])
        ipos = 0
        for i, (eta, ratio) in enumerate(zip(etas, ratios)):
            if ratio < 0.0 or eta > etas[ineg] or eta < etas[ipos]:
                continue
            ipos = i
        eta = ((ratios[ineg] * etas[ipos] - ratios[ipos] * etas[ineg])
               / (ratios[ineg] - ratios[ipos]))
        # "ensuring a reasonable change"
        eta = max(eta, etas[ipos] + 0.2 * (etas[ineg] - etas[ipos]))
        if eta < ls.smallest:
            eta = ls.smallest
            bound = 2 if bound == 1 else 1 if bound == 0 else bound
        return eta, bound
    # no negative ratio: extrapolate between the last two, within bounds
    cap = min(ls.amplification * largest_so_far, ls.largest)
    slope = ratios[-1] - ratios[-2]
    # equal ratios give no line to extrapolate (the Fortran divides by
    # zero there); take the bound
    eta = ((ratios[-1] * etas[-2] - ratios[-2] * etas[-1]) / slope
           if slope != 0.0 else math.inf)
    if not math.isfinite(eta) or eta <= 0.0 or eta > cap:
        eta = cap
    if eta == ls.largest and bound == 1:
        return eta, 2
    if eta == ls.largest:
        bound = 1
    return eta, bound


@dataclass(frozen=True)
class Automatic:
    """The automatic increment size of Crisfield (1991), Eq. (9.40), with
    n = 1/2: the desired iterations I_d, and the first, the largest and the
    smallest increment, as fractions of the stage's load."""
    desired_iterations: float
    first: float
    largest: float
    smallest: float = 0.0

    def problems(self) -> list[str]:
        out = []
        if not (math.isfinite(self.desired_iterations) and self.desired_iterations >= 1.0):
            out.append("desired_iterations must be >= 1")
        if not (0.0 <= self.smallest <= self.largest <= 1.0 and 0.0 < self.first <= self.largest
                and math.isfinite(self.smallest)):
            out.append("needs 0 <= smallest <= largest <= 1 and 0 < first <= largest")
        return out

    def next_size(self, size: float, iterations: int) -> float:
        """Eq. (9.40), n = 1/2, within [smallest, largest]."""
        proposed = size * math.sqrt(self.desired_iterations / iterations)
        return min(self.largest, max(self.smallest, proposed))


def factor_problems(factors) -> list[str]:
    """Why a list of load factors is not one (§5.4.1): empty, not
    increasing, out of (0, 1], or not ending at 1."""
    f = list(factors)
    if not f:
        return ["the list of load factors is empty"]
    out = []
    if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in f):
        return ["every load factor must be a finite number"]
    if any(b <= a for a, b in zip(f, f[1:])):
        out.append("the load factors must increase")
    if f[0] <= 0.0 or f[-1] > 1.0:
        out.append("the load factors must be in (0, 1]")
    if f[-1] != 1.0:
        out.append("the last load factor must be 1")
    return out


@dataclass(frozen=True)
class Iteration:
    """What ``progress`` hears after every iteration of a stage (spec 007,
    D10): the increment (its number in the stage, counting the cuts, and its
    load factors), the iteration (0 is the increment's start), the relative
    residual, and the cuts made so far in the stage."""
    increment: int
    start: float
    end: float
    iteration: int
    residual: float
    cuts: int


#: The shape of each element, by its number of nodes (spec 002, T4).
SHAPES = {3: t3, 4: q4, 6: t6, 8: q8}


@dataclass(frozen=True)
class Model:
    """What the engine receives (rule 11 of AGENTS.md): nodes, triangles of
    three or of six nodes or quadrilaterals of four or of eight (one kind
    per model; spec 021), one material per element,
    the restrained degrees of freedom (2 n for x, 2 n + 1 for y of node n),
    all held at zero, and the analysis: plane strain, or axisymmetry with x
    the radius and y the axis (spec 002, T5)."""
    nodes: list[tuple[float, float]]
    elements: list[tuple[int, ...]]
    materials: list[Elastic | mc.MohrCoulomb]
    restrained: frozenset[int]
    analysis: str = PLANE_STRAIN
    #: the beams of the system (spec 013) and the dofs past the 2 per node
    #: (their rotations, then the bolts' own, spec 014): a model may have
    #: beams and no triangles
    beams: tuple = ()
    n_extra: int = 0
    #: the bars of the bolts of the system (spec 014; bolt.SystemBar)
    bolts: tuple = ()
    #: the joint elements of the system (spec 015; joint.SystemJoint)
    joints: tuple = ()
    #: the infinite elements (spec 016; infinite.SystemInfinite) and the
    #: axial links (spec 016; link.SystemLink)
    infinites: tuple = ()
    links: tuple = ()
    #: the coupling of the pore water (spec 019; coupling.SystemCoupling):
    #: its pressure dofs are among the n_extra, after the bolts'
    coupling: cp.SystemCoupling | None = None
    #: the law of every integration point (spec 020, D12), element by element
    #: in the order of the element's rule, when some parameter varies from
    #: point to point; None: the law of each point is its element's
    point_laws: tuple | None = None
    #: the elements XFEM joints cut (spec 031, D2, D12): one entry per
    #: element, None for one that is not cut and, for one that is, its points
    #: as (nodes, (L1, L2, L3), weight in its rule); None: none is cut
    cut: tuple | None = None
    #: the eight-node quadrilaterals with the 3 x 3 rule (spec 038, D15)
    full_integration: bool = False

    @property
    def axisymmetric(self) -> bool:
        return self.analysis == AXISYMMETRIC

    @property
    def n_dofs(self) -> int:
        return 2 * len(self.nodes) + self.n_extra


def law_of(model: Model, element: int, index: int):
    """The law of point ``index`` of ``element`` (spec 020, D12)."""
    if model.point_laws is None:
        return model.materials[element]
    if model.cut is not None:
        return model.point_laws[first_points(model)[element] + index]
    return model.point_laws[element * points_per_element(model) + index]


def first_points(model: Model) -> list[int]:
    """The index of the first point of every element (spec 031, D12)."""
    got = model.__dict__.get("_first_points")
    if got is not None:
        return got
    per = points_per_element(model)
    out, at = [], 0
    for e in range(len(model.elements)):
        out.append(at)
        c = model.cut[e] if model.cut is not None else None
        at += per if c is None else len(c)
    object.__setattr__(model, "_first_points", out)
    return out


def points_per_element(model: Model) -> int:
    """The length of the elements' rule."""
    return (len(rule_for(len(model.elements[0]), model.analysis, model.full_integration).points)
            if model.elements else 0)


@dataclass(frozen=True)
class IntegrationPoint:
    """What the iterations need of a point, computed once: the geometry does
    not change (small strain).

    The B matrix of triangle.b_matrix is made of the derivatives of the
    shape functions (Zienkiewicz and Taylor 2000, Eqs. 2.2-2.4): row eps_x has
    dN_a/dx under u_a, row eps_y has dN_a/dy under v_a, row gamma_xy has
    both. The point keeps those two lists, and strain() and the internal
    forces write B u and B^T sigma with them.

    In axisymmetry (spec 002, T5) B has a fourth row, eps_theta = u / r
    (Zienkiewicz and Taylor 2000, Eqs. 5.5-5.6), with N_a / r under u_a:
    the point keeps those values too (``n_over_r``; empty in plane strain),
    and its weight is that of the ring, w det J / 2 times 2 pi r (Eq. 5.13).
    """
    element: int
    index: int                         # its place in the element's rule
    nodes: tuple[int, ...]             # the nodes of its element
    dndx: tuple[float, ...]            # dN_a/dx, a = 1..n
    dndy: tuple[float, ...]            # dN_a/dy
    weight: float                      # w det J / 2 (x 2 pi r), int f dV = sum weight f
    xy: tuple[float, float]
    n_over_r: tuple[float, ...] = ()   # N_a / r, axisymmetry only

    def strain(self, u: list[float]) -> tuple[float, ...]:
        """B u, u with 2 values per node: (eps_x, eps_y, gamma_xy) in plane
        strain; (eps_r, eps_z, eps_theta, gamma_rz) in axisymmetry."""
        ex = ey = gxy = 0.0
        for n, dx, dy in zip(self.nodes, self.dndx, self.dndy):
            ux, uy = u[2 * n], u[2 * n + 1]
            ex += dx * ux
            ey += dy * uy
            gxy += dy * ux + dx * uy
        if not self.n_over_r:
            return ex, ey, gxy
        et = sum(nr * u[2 * n] for n, nr in zip(self.nodes, self.n_over_r))
        return ex, ey, et, gxy


@dataclass
class StageResult:
    """The converged end of the stage."""
    displacement: list[float]                      # 2 per node, totals
    stresses: list[Stress]                         # per integration point
    #: plastic in the last step of the stage: the plastic zone of the end
    #: state (a point that yielded earlier and then unloaded is not in it)
    plastic: list[bool]
    points: list[IntegrationPoint]
    #: (increment, iteration, relative residual), every iteration tried,
    #: those of the increments that were cut included
    history: list[tuple[int, int, float]] = field(default_factory=list)
    #: every increment tried, the cut ones included (spec 007, D2)
    increments: list[Increment] = field(default_factory=list)
    #: The settings that change the result, and the cuts made (rule 12).
    steps: int = 0
    tolerance: float = 0.0
    cuts: int = 0
    #: R = f_int - f_ext on each restrained or imposed dof (spec 002, RF-5)
    reactions: dict[int, float] = field(default_factory=dict)
    #: the state variables of every point at the end (spec 008, D2), as
    #: many per point as the model's laws keep (laws.state_width), and the
    #: mode of failure of every point in the last step (D11)
    states: list[tuple[float, ...]] = field(default_factory=list)
    modes: list[int] = field(default_factory=list)
    #: the increments solved again because unmarked points of a brittle law
    #: had reached their peak (the module's notes, "The brittle drop")
    repeats: int = 0
    #: how the stage went by the regularized path, None when it did not
    #: (spec 011, D18, D22)
    regularized: RegularizedRun | None = None
    #: the beams (spec 013): the state of every point of every beam at the
    #: end, and its section result (N, M, Q, whether it yielded, the parts)
    beam_states: list = field(default_factory=list)
    beam_results: list = field(default_factory=list)
    #: the bolts (spec 014): the state of every bar at the end, and its
    #: result (bolt.BarResult; ``yielded``, that of the last step converged)
    bolt_states: list = field(default_factory=list)
    bolt_results: list = field(default_factory=list)
    #: the joints (spec 015): the state of every pair of every joint element
    #: at the end, and its result (joint.PointResult; ``mode``, that of the
    #: last step converged)
    joint_states: list = field(default_factory=list)
    joint_results: list = field(default_factory=list)
    #: the infinite elements (spec 016): their forces at the end; the links:
    #: the state of each at the end, and its result (link.LinkResult)
    infinite_states: list = field(default_factory=list)
    link_states: list = field(default_factory=list)
    link_results: list = field(default_factory=list)
    #: the coupling (spec 019): the excess of every pressure dof at the end,
    #: in the order of ``Coupling.dofs`` (the sorted pressure dofs)
    coupling_states: list = field(default_factory=list)
    #: how a dynamic stage ended (spec 028; dynamics.DynamicResult), or None
    dynamics: dy.DynamicResult | None = None


def element_kind(model: Model):
    """(shape, rule) of the elements of ``model``: one kind per model, the
    rule of spec 002, D1."""
    kinds = {len(e) for e in model.elements}
    if len(kinds) != 1 or not kinds <= set(SHAPES):
        raise ValueError(f"elements with {sorted(kinds)} nodes: all must have "
                         "three, all six, all four or all eight")
    n = kinds.pop()
    return SHAPES[n], rule_for(n, model.analysis, model.full_integration)


def integration_points(model: Model) -> list[IntegrationPoint]:
    """Every point of every element, in element order, then in the order of
    the element's rule."""
    shape, rule = element_kind(model)
    axi = model.axisymmetric
    points = []
    for e, element in enumerate(model.elements):
        xy = [model.nodes[n] for n in element]
        cut = model.cut[e] if model.cut is not None else None
        if cut is not None:
            # the points of its parts (spec 031, D2): those of the element's
            # shape functions, with the nodes of their part
            for g, (nodes, local, w) in enumerate(cut):
                try:
                    b, det = triangle.b_matrix(shape, xy, *local, axisymmetric=axi)
                except ValueError as err:
                    raise ValueError(f"element {e}: {err}") from None
                n = len(element)
                nn = shape.shape_functions(*local)
                points.append(IntegrationPoint(
                    e, g, tuple(nodes),
                    tuple(b[0][2 * a] for a in range(n)),
                    tuple(b[1][2 * a + 1] for a in range(n)),
                    triangle.weight(shape, xy, *local, w=w, det=det, axisymmetric=axi),
                    (sum(nn[a] * xy[a][0] for a in range(n)), sum(nn[a] * xy[a][1] for a in range(n))),
                    tuple(b[2][2 * a] for a in range(n)) if axi else ()))
            continue
        where = triangle.point_coordinates(shape, xy, rule)
        for g, (local, w) in enumerate(rule.points):
            try:
                b, det = triangle.b_matrix(shape, xy, *local, axisymmetric=axi)
            except ValueError as err:
                raise ValueError(f"element {e}: {err}") from None
            n = len(element)
            points.append(IntegrationPoint(
                e, g, tuple(element),
                tuple(b[0][2 * a] for a in range(n)),       # dN_a/dx
                tuple(b[1][2 * a + 1] for a in range(n)),   # dN_a/dy
                triangle.weight(shape, xy, *local, w=w, det=det, axisymmetric=axi), where[g],
                tuple(b[2][2 * a] for a in range(n)) if axi else ()))   # N_a/r
    return points


def elastic_matrix(model: Model, material) -> list[list[float]]:
    """D of a material in the model's analysis: 3 x 3 (Eq. 4.16) or 4 x 4
    (Eq. 5.12); a law with an elastic matrix of its own gives it (the
    anisotropic one, spec 022)."""
    own = getattr(material, "elastic_matrix", None)
    if own is not None:
        return own(model.axisymmetric)
    if model.axisymmetric:
        return axisymmetric_matrix(material.young, material.poisson)
    return plane_strain_matrix(material.young, material.poisson)


def _elastic_blocks(model: Model, variant, g: interface.Geometry) -> tuple:
    """(rows, cols, values) of the elements' elastic stiffness by
    ``variant.elastic_stiffness`` (spec 038, D13): the entries that
    ``stiffness`` adds and in its order, one block per element, or per point
    in a cut element, whose points have the nodes of their part (spec 031)."""
    e = np.asarray(g.element)
    starts = np.ones(len(e), dtype=bool)
    starts[1:] = e[1:] != e[:-1]
    if model.cut is not None:
        starts |= np.array([c is not None for c in model.cut], dtype=bool)[e]
    seen: dict = {}
    ds: list = []
    which = np.empty(len(e), dtype=np.int64)
    for i, (element, index) in enumerate(zip(g.element, g.index)):
        law = law_of(model, int(element), int(index))
        key = an.elastic_key(law)
        if key not in seen:
            seen[key] = len(ds)
            ds.append(elastic_matrix(model, law))
        which[i] = seen[key]
    nodes = np.asarray(g.nodes)[starts]
    values = np.asarray(variant.elastic_stiffness(g, which, np.array(ds, dtype=np.float64),
                                                  np.cumsum(starts) - 1, len(nodes)))
    dofs = np.empty((len(nodes), 2 * nodes.shape[1]), dtype=np.int64)
    dofs[:, 0::2], dofs[:, 1::2] = 2 * nodes, 2 * nodes + 1
    m = dofs.shape[1]
    return (np.repeat(dofs, m, axis=1).ravel().tolist(), np.tile(dofs, (1, m)).ravel().tolist(),
            values.ravel().tolist())


def stiffness(model: Model, variant=None, g: interface.Geometry | None = None) -> coo_matrix:
    """K = assembly of int B^T D B dA, with the ELASTIC D of each element,
    element by element with triangle.stiffness: the tangent of the first
    correction of every step. With a ``variant`` that has its own
    ``elastic_stiffness`` and the geometry ``g`` of the points, the elements'
    part is the variant's (spec 038, D13)."""
    rows, cols, values = [], [], []
    if model.elements and g is not None and hasattr(variant, "elastic_stiffness"):
        rows, cols, values = _elastic_blocks(model, variant, g)
    elif model.elements:
        shape, rule = element_kind(model)
        per = len(rule.points)
        cut_points: dict[int, list] = {}
        if model.cut is not None and any(c is not None for c in model.cut):
            # a cut element (spec 031): point by point, with the nodes of its part
            for p in integration_points(model):
                if model.cut[p.element] is not None:
                    cut_points.setdefault(p.element, []).append(p)
        for e, (element, material) in enumerate(zip(model.elements, model.materials)):
            xy = [model.nodes[n] for n in element]
            if e in cut_points:
                for p in cut_points[e]:
                    k = point_stiffness(p, elastic_matrix(model, law_of(model, e, p.index)))
                    dofs = [2 * n + c for n in p.nodes for c in (0, 1)]
                    m = len(dofs)
                    for r in range(m):
                        for c in range(m):
                            rows.append(dofs[r])
                            cols.append(dofs[c])
                            values.append(k[r * m + c])
                continue
            if model.point_laws is None:
                k = triangle.stiffness(shape, xy, elastic_matrix(model, material), rule,
                                       model.axisymmetric)
            else:
                # the D of each point (spec 020, D12)
                at = first_points(model)[e] if model.cut is not None else e * per
                k = triangle.stiffness_at(
                    shape, xy, [elastic_matrix(model, law) for law in
                                model.point_laws[at:at + per]], rule, model.axisymmetric)
            dofs = [2 * n + c for n in element for c in (0, 1)]
            for r in range(len(dofs)):
                for c in range(len(dofs)):
                    rows.append(dofs[r])
                    cols.append(dofs[c])
                    values.append(k[r][c])
    if model.beams:
        # the beams' elastic stiffness (spec 013), after the triangles'
        beams = bm.Beams(model.beams, model.n_dofs)
        b_rows, b_cols = beams.pattern()
        rows, cols, values = rows + b_rows, cols + b_cols, values + beams.elastic_values()
    if model.bolts:
        # the bolts' (spec 014), after the beams'
        bolts = bt.Bolts(model.bolts, model.n_dofs)
        b_rows, b_cols = bolts.pattern()
        rows, cols, values = rows + b_rows, cols + b_cols, values + bolts.elastic_values()
    if model.joints:
        # the joints' (spec 015), after the bolts'
        joints = jt.Joints(model.joints, model.n_dofs)
        j_rows, j_cols = joints.pattern()
        rows, cols, values = rows + j_rows, cols + j_cols, values + joints.elastic_values()
    for group in ((inf.Infinites(model.infinites, model.n_dofs) if model.infinites else None),
                  (lk.Links(model.links, model.n_dofs) if model.links else None)):
        # the infinite elements' and the links' (spec 016), after the joints'
        if group is not None:
            g_rows, g_cols = group.pattern()
            rows, cols, values = rows + g_rows, cols + g_cols, values + group.elastic_values()
    if model.coupling is not None:
        # the coupling's (spec 019), with dt = 0: the instant
        group = cp.Coupling(model.coupling, model.nodes, model.elements, model.n_dofs,
                            model.axisymmetric)
        g_rows, g_cols = group.pattern()
        rows, cols, values = rows + g_rows, cols + g_cols, values + group.elastic_values()
    n = model.n_dofs
    return coo_matrix((values, (rows, cols)), shape=(n, n))


#: where the elastic stiffnesses are kept while a scope of ``elastic_kept`` is open, and how
#: many (spec 011, A3): key -> (K, its factorisation); outside a scope, nothing is kept
_KEPT: contextvars.ContextVar = contextvars.ContextVar("ogr_fem2d_elastic_kept", default=None)
ELASTIC_KEEP = 2


@contextlib.contextmanager
def elastic_kept(kept: dict | None = None):
    """While the block runs, keep the elastic stiffness of every solve (and
    its factorisation) for the next with the same geometry, the same E and
    nu and the same free dofs, in ``kept`` (a new dict when None), which it
    yields: the trials of a strength reduction (spec 011, A3). The same
    arithmetic, the same bits; the last ``ELASTIC_KEEP`` kept."""
    kept = {} if kept is None else kept
    token = _KEPT.set(kept)
    try:
        yield kept
    finally:
        _KEPT.reset(token)


def _elastic_of(model: Model, free, factorise, variant=None, g=None):
    """(K, its factorisation on the ``free`` dofs) of ``model``'s elastic
    stiffness: kept, inside a scope of ``elastic_kept``, from a solve with
    the same geometry, the same E and nu of every element and the same free
    dofs; or made now."""
    kept = _KEPT.get()
    key = (getattr(factorise, "variant", ""), model.analysis, tuple(model.nodes),
           tuple(model.elements), model.full_integration, model.cut, model.beams, model.n_extra, model.bolts,
           tuple((j.minus, j.plus, j.start, j.end, j.law.kn, j.law.ks, j.scale,
                  getattr(j, "shapes", ())) for j in model.joints),
           model.infinites, tuple((k.a, k.b, k.direction, k.length, k.law.stiffness, k.ground)
                                  for k in model.links),
           model.coupling,
           None if model.point_laws is None else tuple(an.elastic_key(law)
                                                       for law in model.point_laws),
           tuple(an.elastic_key(law) for law in model.materials),
           free.tobytes())
    got = None if kept is None else kept.get(key)
    if got is None:
        k = stiffness(model, variant, g)
        got = (k, factorise(k))
        if kept is not None and ELASTIC_KEEP > 0:
            while len(kept) >= ELASTIC_KEEP:
                kept.pop(next(iter(kept)))
            kept[key] = got
    return got


def point_stiffness(p: IntegrationPoint, d: list[list[float]]) -> list[float]:
    """weight B^T D B of one point (Eq. 4.80), 2n x 2n row-major in the
    dofs (u1, v1, ..., un, vn) of its n nodes: the layout of
    interface.PointsUpdate. Block of nodes (a, b): B_a^T D B_b,
    B_a = [[dN_a/dx, 0], [0, dN_a/dy], [dN_a/dy, dN_a/dx]]."""
    if p.n_over_r:
        return _axisymmetric_point_stiffness(p, d)
    m = 2 * len(p.nodes)
    k = [0.0] * (m * m)
    for a, (ax, ay) in enumerate(zip(p.dndx, p.dndy)):
        # B_a^T rows: u_a -> (ax, 0, ay), v_a -> (0, ay, ax)
        for ra, (c0, c1, c2) in ((2 * a, (ax, 0.0, ay)),
                                 (2 * a + 1, (0.0, ay, ax))):
            for b, (bx, by) in enumerate(zip(p.dndx, p.dndy)):
                # D B_b, the columns for u_b and v_b
                dbu = (d[0][0] * bx + d[0][2] * by, d[1][0] * bx + d[1][2] * by,
                       d[2][0] * bx + d[2][2] * by)
                dbv = (d[0][1] * by + d[0][2] * bx, d[1][1] * by + d[1][2] * bx,
                       d[2][1] * by + d[2][2] * bx)
                k[m * ra + 2 * b] = p.weight * (c0 * dbu[0] + c1 * dbu[1] + c2 * dbu[2])
                k[m * ra + 2 * b + 1] = p.weight * (c0 * dbv[0] + c1 * dbv[1] + c2 * dbv[2])
    return k


def _axisymmetric_point_stiffness(p: IntegrationPoint, d: list[list[float]]
                                  ) -> list[float]:
    """weight B^T D B of one point in axisymmetry, D 4 x 4 on (eps_r, eps_z,
    eps_theta, gamma_rz): the column of B for u_a is (dN_a/dr, 0, N_a/r,
    dN_a/dz) and for v_a (0, dN_a/dz, 0, dN_a/dr) (Eq. 5.6)."""
    columns = []
    for dx, dy, nr in zip(p.dndx, p.dndy, p.n_over_r):
        columns += [(dx, 0.0, nr, dy), (0.0, dy, 0.0, dx)]
    m = len(columns)
    k = [0.0] * (m * m)
    for i, bi in enumerate(columns):
        for j, bj in enumerate(columns):
            dbj = [sum(d[r][c] * bj[c] for c in range(4)) for r in range(4)]
            k[m * i + j] = p.weight * sum(bi[r] * dbj[r] for r in range(4))
    return k


def tangent_stiffness(points: list[IntegrationPoint],
                      tangents: list[list[list[float]]],
                      n_dofs: int) -> coo_matrix:
    """K_T = assembly of int B^T D B dA with the consistent tangent D of
    each point (Eq. 4.80), point by point."""
    rows, cols, values = [], [], []
    for p, d in zip(points, tangents):
        dofs = [2 * n + c for n in p.nodes for c in (0, 1)]
        k = point_stiffness(p, d)
        m = len(dofs)
        for i in range(m):
            for j in range(m):
                rows.append(dofs[i])
                cols.append(dofs[j])
                values.append(k[m * i + j])
    return coo_matrix((values, (rows, cols)), shape=(n_dofs, n_dofs))


def update_stress(material: Elastic | mc.MohrCoulomb, stress: Stress,
                  strain_increment: tuple[float, ...]
                  ) -> tuple[Stress, bool, list[list[float]]]:
    """The incremental constitutive function (Eq. 4.60) of one point with
    no state: the stress at the end of the increment, whether it is
    plastic, and the consistent tangent of that update (Eq. 4.81); the law's
    own ``integrate`` (laws.py). Four strain components are axisymmetry."""
    result = material.integrate(stress, (), strain_increment)
    return result.stress, result.mode != 0, result.tangent


def internal_forces(points: list[IntegrationPoint], stresses: list[Stress],
                    n_dofs: int) -> list[float]:
    """f_int = assembly of int B^T sigma dA (Eq. 4.65; triangle.internal_forces
    with the B of each point kept). sigma_zz does no work in plane strain;
    in axisymmetry it is the hoop stress and adds N_a / r sigma_theta to the
    radial force of node a (Eq. 5.6)."""
    f = [0.0] * n_dofs
    for p, (s_xx, s_yy, s_zz, t_xy) in zip(points, stresses):
        for n, dx, dy in zip(p.nodes, p.dndx, p.dndy):
            # the two rows of B^T for node n: (dx, 0, dy) and (0, dy, dx)
            f[2 * n] += p.weight * (dx * s_xx + dy * t_xy)
            f[2 * n + 1] += p.weight * (dy * s_yy + dx * t_xy)
        for n, nr in zip(p.nodes, p.n_over_r):
            f[2 * n] += p.weight * nr * s_zz
    return f


def integrate_laws(points: list[IntegrationPoint], materials: list,
                   start: list[Stress], states: list[tuple[float, ...]],
                   strains: list[tuple[float, ...]]
                   ) -> tuple[list[Stress], list[tuple[float, ...]], list[int], list]:
    """The constitutive integration of every point (Eq. 4.60) by its law's
    contract (laws.py): ``materials`` one per point, ``states`` the state
    of each at the start (each law reads its first ``n_state`` values; the
    row keeps its width). A law with its own step of a finite element
    analysis, ``increment``, is integrated by it (spec 022, D33: Duncan-Chang,
    linear within the step). Returns (stresses, states, modes, tangents)."""
    stresses, out_states, modes, tangents = [], [], [], []
    for p, material, s0, a0, strain in zip(points, materials, start, states, strains):
        own = material.n_state
        step = getattr(material, "increment", None) or material.integrate
        if not all(map(math.isfinite, (*s0, *strain))):
            raise StateUpdateError(p.element, p.index, None, None, interface.NOT_FINITE)
        try:
            result = step(s0, tuple(a0[:own]), strain)
        except mc.ReturnMappingError as err:
            raise StateUpdateError(p.element, p.index, None, None,
                                   str(err)) from None
        if not all(map(math.isfinite, result.stress)):
            raise StateUpdateError(p.element, p.index, None, None, interface.NOT_FINITE)
        stresses.append(result.stress)
        out_states.append(tuple(result.state) + tuple(a0[own:]))
        modes.append(result.mode)
        tangents.append(result.tangent)
    return stresses, out_states, modes, tangents


def integrate_points(points: list[IntegrationPoint], materials: list,
                     start: list[Stress],
                     strains: list[tuple[float, float, float]]
                     ) -> tuple[list[Stress], list[bool], list]:
    """integrate_laws() for laws with no state. Returns (stresses, plastic,
    tangents)."""
    stresses, _states, modes, tangents = integrate_laws(
        points, materials, start, [()] * len(points), strains)
    return stresses, [m != 0 for m in modes], tangents


def update_laws(points: list[IntegrationPoint], materials: list,
                start: list[Stress], states: list[tuple[float, ...]], du: list[float]
                ) -> tuple[list[Stress], list[tuple[float, ...]], list[int], list[float], list]:
    """THE call per global iteration (ADR-0001): given the displacement
    increment of the step, the stress and the state of every point from the
    converged state of the step start (Box 4.2, vi-vii), the internal forces
    (viii-ix) and the consistent tangent of every point (ii). ``materials``
    one per point. Returns (stresses, states, modes, f_int, tangents)."""
    stresses, out_states, modes, tangents = integrate_laws(
        points, materials, start, states, [p.strain(du) for p in points])
    return (stresses, out_states, modes, internal_forces(points, stresses, len(du)),
            tangents)


def update_points(points: list[IntegrationPoint], materials: list,
                  start: list[Stress], du: list[float]
                  ) -> tuple[list[Stress], list[float], list[bool], list]:
    """update_laws() for laws with no state. Returns (stresses, f_int,
    plastic, tangents)."""
    stresses, _states, modes, f_int, tangents = update_laws(
        points, materials, start, [()] * len(points), du)
    return stresses, f_int, [m != 0 for m in modes], tangents


# ------------------------------------------------ the reference as a variant
def geometry(model: Model, points: list[IntegrationPoint]) -> interface.Geometry:
    """The arrays the variants receive (interface.Geometry)."""
    return interface.Geometry(
        n_dofs=model.n_dofs,
        nodes=np.array([p.nodes for p in points], dtype=np.int64),
        dndx=np.array([p.dndx for p in points], dtype=np.float64),
        dndy=np.array([p.dndy for p in points], dtype=np.float64),
        weight=np.array([p.weight for p in points], dtype=np.float64),
        element=np.array([p.element for p in points], dtype=np.int64),
        index=np.array([p.index for p in points], dtype=np.int64),
        xy=np.array([p.xy for p in points], dtype=np.float64),
        materials=np.array([interface.material_row(law_of(model, p.element, p.index))
                            for p in points], dtype=np.float64),
        n_over_r=(np.array([p.n_over_r for p in points], dtype=np.float64)
                  if model.axisymmetric else None),
        laws=_laws_with_tables(model, points))


def _travels(law) -> bool:
    """Whether a law holds what its row of the material table cannot: the
    table of the hardening-softening law (spec 024, D24) or the families of
    a jointed rock (spec 025, D13)."""
    return getattr(law, "table", None) is not None or bool(getattr(law, "families", ()))


def _laws_with_tables(model: Model, points) -> tuple | None:
    """The law of every point when some law holds what its row cannot
    (``_travels``), else None."""
    laws = [law_of(model, p.element, p.index) for p in points]
    if any(_travels(law) for law in laws):
        return tuple(laws)
    return None


#: The law of each kind of the material table (interface.py).
LAWS = {law.KIND: law for law in (Elastic, mc.MohrCoulomb, dp.DruckerPrager, hb.HoekBrown,
                                   pcv.PowerCurve, an.Anisotropic, dc.DuncanChang,
                                   ccl.ModifiedCamClay, shl.StrainHardening, jrk.JointedRock,
                                   hsl.HardeningSoil, hbt.HoekBrownTension)}


def _material_of(row):
    return LAWS[int(row[0])].from_row(row)


class _ReferencePrepared:
    """The reference set up for a stage: the arrays turned back into the
    plain Python objects above, and every call computed by them."""

    def __init__(self, g: interface.Geometry):
        self.n_dofs = g.n_dofs
        hoop = g.n_over_r if g.n_over_r is not None else [()] * len(g.nodes)
        self.points = [IntegrationPoint(int(e), int(i), tuple(int(n) for n in nodes),
                                        tuple(float(x) for x in dx),
                                        tuple(float(y) for y in dy), float(w),
                                        (float(xy[0]), float(xy[1])),
                                        tuple(float(v) for v in nr))
                       for e, i, nodes, dx, dy, w, xy, nr
                       in zip(g.element, g.index, g.nodes, g.dndx, g.dndy,
                              g.weight, g.xy, hoop)]
        # a law with what its row cannot hold comes with the geometry (spec 024,
        # D24; spec 025, D13); every other law from its row, which may have been
        # changed (the viscous term of the regularized path, spec 011)
        laws = getattr(g, "laws", None) or (None,) * len(g.materials)
        self.materials = [law if _travels(law) else _material_of(row)
                          for law, row in zip(laws, g.materials)]

    @staticmethod
    def _stresses(array) -> list[Stress]:
        return [tuple(float(x) for x in row) for row in array]

    def internal_forces(self, stresses):
        return np.array(internal_forces(self.points, self._stresses(stresses),
                                        self.n_dofs))

    def _states(self, states) -> list[tuple[float, ...]]:
        if states is None:
            return [()] * len(self.points)
        return [tuple(float(x) for x in row) for row in states]

    def integrate(self, start, strains, states=None):
        stresses, out_states, modes, tangents = integrate_laws(
            self.points, self.materials, self._stresses(start), self._states(states),
            [tuple(float(x) for x in row) for row in strains])
        return interface.Integration(
            np.array(stresses), np.array([m != 0 for m in modes]), np.array(tangents),
            None if states is None else np.array(out_states, dtype=np.float64).reshape(
                np.shape(states)), np.array(modes, dtype=np.uint8))

    def update(self, start, du, states=None):
        stresses, out_states, modes, f_int, tangents = update_laws(
            self.points, self.materials, self._stresses(start), self._states(states),
            [float(x) for x in du])
        k = [point_stiffness(p, d) for p, d in zip(self.points, tangents)]
        return interface.PointsUpdate(
            np.array(stresses), np.array(f_int), np.array([m != 0 for m in modes]),
            np.array(tangents), np.array(k),
            None if states is None else np.array(out_states, dtype=np.float64).reshape(
                np.shape(states)), np.array(modes, dtype=np.uint8))


class ReferenceVariant:
    """The Python reference behind the common interface (spec 001, T10)."""
    name = "reference"

    def prepare(self, g: interface.Geometry) -> _ReferencePrepared:
        return _ReferencePrepared(g)


REFERENCE = ReferenceVariant()


class _NoTriangles:
    """The variant's part of a system with beams and no triangles (spec
    013, case 026): no point, no force."""

    def __init__(self, n_dofs: int, width: int):
        self.n_dofs, self.width = n_dofs, width

    def internal_forces(self, stresses):
        return np.zeros(self.n_dofs)

    def integrate(self, start, strains, states=None):
        return interface.Integration(np.zeros((0, 4)), np.zeros(0, dtype=bool),
                                     np.zeros((0, 3, 3)), None if states is None
                                     else np.zeros((0, self.width)), np.zeros(0, np.uint8))

    def update(self, start, du, states=None):
        return interface.PointsUpdate(np.zeros((0, 4)), np.zeros(len(du)),
                                      np.zeros(0, dtype=bool), np.zeros((0, 3, 3)),
                                      np.zeros((0, 0)), None if states is None
                                      else np.zeros((0, self.width)), np.zeros(0, np.uint8))


class _WithBeams:
    """A variant's update with the beams' added (spec 013): their forces
    in the internal forces and their stiffness after the points'."""

    def __init__(self, points, beams: bm.BeamsUpdate):
        self.stresses, self.plastic = points.stresses, points.plastic
        self.tangents, self.states, self.modes = points.tangents, points.states, points.modes
        self.internal_forces = points.internal_forces + np.asarray(beams.forces)
        self.stiffness = np.concatenate([np.asarray(points.stiffness, dtype=np.float64).ravel(),
                                         np.asarray(beams.values, dtype=np.float64)])
        self.beams = beams


class _StructuresUpdate:
    """What the beams, the bolts, the joints, the infinite elements and the
    links give back for an increment (their forces added, their tangent
    values in the order of the pattern)."""

    def __init__(self, beams, bolts, n_dofs, joints=None, infinites=None, links=None,
                 coupling=None):
        self.beams, self.bolts, self.joints = beams, bolts, joints
        self.infinites, self.links, self.coupling = infinites, links, coupling
        forces = np.zeros(n_dofs)
        values = []
        for part in (beams, bolts, joints, infinites, links, coupling):
            if part is not None:
                forces += np.asarray(part.forces)
                values.extend(part.values)
        self.forces, self.values = forces, values
        self.states = tuple(None if part is None else part.states
                            for part in (beams, bolts, joints, infinites, links, coupling))

    @property
    def beam_results(self):
        """The results of the points of every beam (None with no beams):
        what the histories of a liner are taken from (spec 042, D21)."""
        return None if self.beams is None else self.beams.results

    @property
    def plastic(self) -> bool:
        return any(part is not None and part.plastic
                   for part in (self.beams, self.bolts, self.joints, self.links))

    @property
    def reached(self) -> list:
        """What to mark (the brittle drop): ("bar", k) for the bars of the
        bolts (spec 014, D4), ("pair", (e, k)) for the pairs of the joints
        (spec 015, D7) and ("link", k) for the links (spec 016, D6)."""
        out = [] if self.bolts is None else [("bar", k) for k in self.bolts.reached]
        if self.joints is not None:
            out += [("pair", ek) for ek in self.joints.reached]
        if self.links is not None:
            out += [("link", k) for k in self.links.reached]
        return out


class _Structures:
    """The beams (spec 013), the bolts (spec 014), the joints (spec 015),
    the infinite elements and the links (spec 016) of a system, one group:
    their states are (beams', bolts', joints', infinites', links'), their
    pattern and their values in that order. Without the later ones it does
    what the earlier ones alone did."""

    def __init__(self, model: Model, n_dofs: int):
        self.n_dofs = n_dofs
        self.beams = bm.Beams(model.beams, n_dofs) if model.beams else None
        self.bolts = bt.Bolts(model.bolts, n_dofs) if model.bolts else None
        self.joints = jt.Joints(model.joints, n_dofs) if model.joints else None
        self.infinites = inf.Infinites(model.infinites, n_dofs) if model.infinites else None
        self.links = lk.Links(model.links, n_dofs) if model.links else None
        self.coupling = (cp.Coupling(model.coupling, model.nodes, model.elements, n_dofs,
                                     model.axisymmetric)
                         if model.coupling is not None else None)

    def start(self, beam_states, bolt_states, joint_states=None, infinite_states=None,
              link_states=None, coupling_states=None):
        return ((None if self.beams is None else
                 [list(s) for s in beam_states] if beam_states is not None
                 else self.beams.zero_states()),
                (None if self.bolts is None else
                 [tuple(s) for s in bolt_states] if bolt_states is not None
                 else self.bolts.zero_states()),
                (None if self.joints is None else
                 [[tuple(p) for p in s] for s in joint_states] if joint_states is not None
                 else self.joints.zero_states()),
                (None if self.infinites is None else
                 [tuple(s) for s in infinite_states] if infinite_states is not None
                 else self.infinites.zero_states()),
                (None if self.links is None else
                 [tuple(s) for s in link_states] if link_states is not None
                 else self.links.zero_states()),
                (None if self.coupling is None else
                 np.asarray(coupling_states, dtype=np.float64) if coupling_states is not None
                 else self.coupling.zero_states()))

    def pattern(self):
        rows, cols = [], []
        for part in (self.beams, self.bolts, self.joints, self.infinites, self.links,
                     self.coupling):
            if part is not None:
                r, c = part.pattern()
                rows += r
                cols += c
        return rows, cols

    def update(self, states, du, thermal=None) -> _StructuresUpdate:
        """``thermal``: the free thermal strain of the step at the points of the
        beams (spec 030, D9), or None."""
        return _StructuresUpdate(
            None if self.beams is None else self.beams.update(states[0], du, thermal),
            None if self.bolts is None else self.bolts.update(states[1], du), self.n_dofs,
            None if self.joints is None else self.joints.update(states[2], du),
            None if self.infinites is None else self.infinites.update(states[3], du),
            None if self.links is None else self.links.update(states[4], du),
            None if self.coupling is None else self.coupling.update(states[5], du))

    def internal_forces(self, states):
        return self.update(states, np.zeros(self.n_dofs)).forces

    def flags(self, last: _StructuresUpdate):
        """Whether each point of each beam yielded; whether each bar is on
        its limit and which points of its interface slip; the mode of every
        pair of every joint element."""
        return (None if last.beams is None else [[r.yielded for r in rs] for rs in last.beams.results],
                None if last.bolts is None else [(r.yielded, r.slipping) for r in last.bolts.results],
                None if last.joints is None else [[r.mode for r in rs] for rs in last.joints.results],
                None if last.links is None else [r.mode for r in last.links.results])

    def marked(self, states, reached):
        bars = [k for kind, k in reached if kind == "bar"]
        pairs = [ek for kind, ek in reached if kind == "pair"]
        links = [k for kind, k in reached if kind == "link"]
        return (states[0], bt.Bolts.marked(states[1], bars) if bars else states[1],
                jt.Joints.marked(states[2], pairs) if pairs else states[2], states[3],
                lk.Links.marked(states[4], links) if links else states[4], states[5])

    def final(self, closing: _StructuresUpdate, flags):
        """(beam states, beam results, bolt states, bolt results, joint
        states, joint results, infinite states, link states, link results,
        coupling states) of the end of the stage, with the flags of the last
        step converged."""
        flags = flags or (None, None, None, None)
        out = [[], [], [], [], [], [], [], [], [], []]
        if closing.beams is not None:
            fb = flags[0] or [[False] * len(rs) for rs in closing.beams.results]
            out[0] = closing.beams.states
            out[1] = [[replace(r, yielded=y) for r, y in zip(rs, ys)]
                      for rs, ys in zip(closing.beams.results, fb)]
        if closing.bolts is not None:
            ft = flags[1] or [(False, (False,) * len(r.slipping)) for r in closing.bolts.results]
            out[2] = closing.bolts.states
            out[3] = [replace(r, yielded=y, slipping=s)
                      for r, (y, s) in zip(closing.bolts.results, ft)]
        if closing.joints is not None:
            fj = flags[2] or [[0] * len(rs) for rs in closing.joints.results]
            out[4] = closing.joints.states
            out[5] = [[replace(r, mode=md) for r, md in zip(rs, ms)]
                      for rs, ms in zip(closing.joints.results, fj)]
        if closing.infinites is not None:
            out[6] = closing.infinites.states
        if closing.links is not None:
            fl = flags[3] or [r.mode for r in closing.links.results]
            out[7] = closing.links.states
            out[8] = [replace(r, mode=md) for r, md in zip(closing.links.results, fl)]
        if closing.coupling is not None:
            out[9] = [float(x) for x in closing.coupling.states]
        return out


class _Deferred:
    """A factorisation made the first time it solves (the elastic one of a
    coupled stage, spec 019: an increment with a step of time does not use
    it)."""

    def __init__(self, make):
        self._make, self._done = make, None

    def solve(self, rhs):
        if self._done is None:
            self._done = self._make()
        return self._done.solve(rhs)


def _yielding(result) -> bool:
    """Whether a point of a triangle or of a beam is plastic: the tangent of
    the next correction is then not the elastic one."""
    beams = getattr(result, "beams", None)
    return bool(result.plastic.any()) or (beams is not None and beams.plastic)


def _norm(v, free) -> float:
    return float(np.sqrt(np.sum(v[free] ** 2)))


def _factorised_own(solver, values, number: int, iteration: int):
    """The variant's own solver with ``values`` factorised. Its MemoryError
    goes through: no memory is not a singular tangent (038-11)."""
    try:
        empty = solver.factorize(values)
    except RuntimeError as err:
        raise SingularTangentError(number, iteration, str(err)) from None
    if empty:
        raise SingularTangentError(number, iteration,
                                   f"{empty} degrees of freedom with no stiffness")
    return solver


def start_stiffness(model: Model, stresses, states, variant: interface.Variant = REFERENCE,
                    beam_states=None, bolt_states=None, joint_states=None, link_states=None):
    """The stiffness of a system with no increment, from its stresses and the
    states of its points and structures (spec 028, D21): the elastic one,
    or the tangent of the start where a law depends on the stress."""
    n_dofs = model.n_dofs
    rows, cols, values = [np.zeros(0, np.int64)], [np.zeros(0, np.int64)], [np.zeros(0)]
    if model.elements:
        points = integration_points(model)
        g = geometry(model, points)
        width = state_width(model.materials)
        start, zero = np.array(stresses, dtype=np.float64), np.zeros(n_dofs)
        prepared = variant.prepare(g)
        got = (prepared.update(start, zero, np.array(states, dtype=np.float64).reshape(
            len(points), width)) if width else prepared.update(start, zero))
        r, c = interface.stiffness_pattern(g)
        rows.append(r)
        cols.append(c)
        values.append(np.asarray(got.stiffness, dtype=np.float64).ravel())
    if model.beams or model.bolts or model.joints or model.links:
        group = _Structures(model, n_dofs)
        r, c = group.pattern()
        at = group.start(beam_states, bolt_states, joint_states, None, link_states)
        rows.append(np.asarray(r, dtype=np.int64))
        cols.append(np.asarray(c, dtype=np.int64))
        values.append(np.asarray(group.update(at, np.zeros(n_dofs)).values, dtype=np.float64))
    return coo_matrix((np.concatenate(values), (np.concatenate(rows), np.concatenate(cols))),
                      shape=(n_dofs, n_dofs)).tocsr()


def _dynamics_of(system: dy.SystemDynamics, model: Model, prepared, stresses, states, width: int,
                 rows, cols, structures, structure_states, external_load, n_dofs: int, free
                 ) -> dy.Dynamics:
    """The dynamics of a stage (spec 028) from the state it starts with: the
    out-of-balance of the start gives its acceleration, and the tangent with
    no increment of the points, with the elastic one of the beams, the K of
    the damping of Rayleigh (D8)."""
    start = np.array(stresses, dtype=np.float64)
    balance = (np.asarray(prepared.internal_forces(start), dtype=np.float64)
               - np.asarray(external_load, dtype=np.float64))
    if structures is not None:
        balance = balance + np.asarray(structures.internal_forces(structure_states))
    k = None
    if system.beta:
        zero = np.zeros(n_dofs)
        values = np.asarray((prepared.update(start, zero, states) if width
                             else prepared.update(start, zero)).stiffness, dtype=np.float64).ravel()
        r, c = rows[:len(values)], cols[:len(values)]
        if model.beams:
            beams = bm.Beams(model.beams, n_dofs)
            b_rows, b_cols = beams.pattern()
            r = np.concatenate([r, np.asarray(b_rows, dtype=np.int64)])
            c = np.concatenate([c, np.asarray(b_cols, dtype=np.int64)])
            values = np.concatenate([values, np.asarray(beams.elastic_values(), dtype=np.float64)])
        k = coo_matrix((values, (r, c)), shape=(n_dofs, n_dofs)).tocsr()
    return dy.Dynamics(system, n_dofs, k, balance, free)


def solve_stage(model: Model, initial_stresses: list[Stress],
                external_load: list[float], steps: int, tolerance: float,
                max_iterations: int, max_cuts: int = 0,
                variant: interface.Variant = REFERENCE,
                imposed: dict[int, float] | None = None,
                progress: Callable[[Iteration], None] | None = None,
                should_stop: Callable[[], bool] | None = None,
                factors: list[float] | None = None,
                automatic: Automatic | None = None,
                line_search: LineSearch | None = None,
                initial_states=None, project_start=False,
                regularized: Regularized | None = None,
                initial_beam_states=None, initial_bolt_states=None,
                initial_joint_states=None, initial_infinite_states=None,
                initial_link_states=None, duration: float = 0.0,
                initial_coupling_states=None,
                imposed_at_start: dict[int, float] | None = None,
                dynamics: dy.SystemDynamics | None = None,
                observe: Callable | None = None,
                thermal_strain=None, beam_thermal_strain=None) -> StageResult:
    """Solve one stage from ``initial_stresses`` (one per integration point,
    in integration_points() order; the displacements start at zero) to the
    TOTAL ``external_load`` (one value per dof; on the restrained and imposed
    ones it is carried straight into the reaction), in ``steps`` equal
    increments, with the displacement INCREMENTS ``imposed`` (dof -> value)
    applied in the same proportion, with at most ``max_cuts`` cuts of an
    increment in two in the whole stage, the work per integration point done
    by ``variant`` (interface.py).

    ``factors`` or ``automatic``, if one is given, replaces the ``steps``
    equal increments (D3; see the module's notes); the result's ``steps`` is
    then the number of increments that converged.

    ``initial_states``, the state variables of every point at the start
    (one row of laws.state_width values each; None is zero everywhere),
    are carried as the module's notes say; the result gives them at the
    end, with the mode of every point.

    ``project_start`` (spec 009, D4): the starting stresses are first sent
    through the laws with no strain (one update with du = 0), which returns
    those outside a law's surface to it (Ugai 1989, Fig. 1: a trial of the
    strength reduction starts from stresses the reduced laws may not
    admit); the out-of-balance that leaves is part of the stage's load, and
    is taken off in its increments like the rest. The state variables are
    not changed (the brittle marks are the solver's, spec 008, D5 bis).
    Without it nothing is done: the stresses inside every surface come back
    as they were, so for them it changes nothing either. Since spec 012 (D3)
    it may be one mark per integration point: only the points marked (those
    whose material changed) take the projected stress; the others keep
    theirs, bit for bit.

    ``regularized``, if given, the regularized path of the module's notes
    (spec 011): taken when the stage does not converge, or at once with
    ``force``; the result's ``regularized`` says how it went.

    The beams of ``model`` (spec 013, D11), if any, are the reference's for
    every variant (beam.Beams): their internal forces and their stiffness
    are added to those of the points, and their points are integrated, as
    those of the triangles, from the converged state of the step start
    (``initial_beam_states``, one row per point of every beam; None is
    nought). Without beams nothing of it runs. The bars of its bolts (spec
    014, D11) the same way (``initial_bolt_states``, one row per bar), and
    a bar that passes its capacity unmarked, when its residual is lower, is
    marked and the step solved again (D4; as the brittle drop of the
    points). The joint elements (spec 015, D13) the same way
    (``initial_joint_states``, one list of pair states per element), and a
    pair that reaches its peak unmarked, when it has a residual, is marked and
    the step solved again (D7).

    The coupling of the pore water of ``model`` (spec 019), if any, is one
    more of those groups (coupling.Coupling), its state the excess of its
    pressure dofs (``initial_coupling_states``, one per dof in the order of
    ``Coupling.dofs``; None is nought). The stage lasts ``duration`` (0: the
    instant, the undrained response): each increment is a step of time
    (its share of the load factor times ``duration``), set before its
    first iteration; with a step longer than nought the tangent is
    factorised in every iteration (the elastic one kept is that of the
    instant). The linear solve of a coupled stage is SuperLU's, which
    pivots (the system is a saddle point, D1). The residual of a stage that
    only dissipates (no load) is divided by the force of the excess at its
    start, ||Q p_0|| (D12). ``imposed_at_start`` (dof -> value), increments
    imposed whole in the first increment of the stage and held after it: the
    excess of a node that starts draining goes to nought at once (D8).

    ``dynamics`` makes it a dynamic stage (spec 028; the module's notes),
    without coupling, ``imposed`` nor ``regularized``; ``observe``, if given,
    hears every step converged, the start first: (time of the functions, the
    displacement since the start of the stage, the dynamics.Dynamics, the
    stresses).

    ``thermal_strain`` (spec 030, D3), if given, the free thermal strain of
    the stage at every point, eps m with m = (1, 1, 1, 0) (thermal_strain.py),
    taken off in its increments as the load: in the increment from lambda_n
    to lambda_n+1 the stress at its start is given to the variant as
    sigma_n - (lambda_n+1 - lambda_n) S, S = D eps m, so that the trial of
    every law is sigma_n + D (d_eps - d_lambda eps m), the component out of
    the plane included (Zienkiewicz and Taylor 2000, Eq. 2.5; de Souza Neto
    et al. 2008, Box 4.2). Its force, int B^T S dV, is part of the stage's
    load in the size of the residual, and the iteration 0 of every increment
    already sees it (that of the beams, with an update at iteration 0).
    ``beam_thermal_strain``, the same for the points of the beams (one list
    per beam, D9). A law that cannot take it, a hardening-softening law whose
    state has not started, a dynamic stage and a coupled one refuse it (D4,
    D11). Without them, or with them all nought, nothing of it runs.

    ``progress``, if given, hears every iteration (an ``Iteration``); it
    decides nothing, and the numbers are the same with it and without it.
    ``should_stop``, if given, is asked before every correction: when it says
    so the stage stops with ``Cancelled`` (spec 007, D10).

    Raises NoLoadError when the stage changes nothing; once the cuts allowed
    are used up, NotConvergedError when an increment does not reach
    ``tolerance`` in ``max_iterations`` solves, StateUpdateError when a point
    cannot be updated and SingularTangentError when the tangent cannot be
    factorised, each with ``reached`` and ``smallest`` (INCREMENT_FAILURES);
    and Cancelled. In none of these cases is a result given.
    """
    if (steps < 1 or max_iterations < 1 or tolerance <= 0.0
            or max_cuts < 0):
        raise ValueError("need steps >= 1, max_iterations >= 1, "
                         "tolerance > 0 and max_cuts >= 0")
    if factors is not None and automatic is not None:
        raise ValueError("give the load factors or the automatic size, not both")
    wrong = (factor_problems(factors) if factors is not None
             else automatic.problems() if automatic is not None else [])
    if line_search is not None:
        wrong += line_search.problems()
    if regularized is not None:
        wrong += regularized.problems()
    if wrong:
        raise ValueError("; ".join(wrong))
    points = integration_points(model) if model.elements else []
    if len(initial_stresses) != len(points):
        raise ValueError("one initial stress per integration point")
    n_dofs = model.n_dofs
    imposed = dict(imposed or {})
    at_start = dict(imposed_at_start or {})
    if (set(imposed) | set(at_start)) & model.restrained or set(imposed) & set(at_start):
        raise ValueError("a dof is both restrained and imposed")
    constrained = set(model.restrained) | set(imposed) | set(at_start)
    if dynamics is not None:
        if imposed or at_start or regularized is not None or duration or model.coupling:
            raise ValueError("a dynamic stage has no coupling, no regularized path, and its "
                             "imposed motion in its dynamics (spec 028, D10, D19)")
        moved = {motion.dof for motion in dynamics.motions}
        if len(moved) != len(dynamics.motions) or moved & constrained:
            raise ValueError("a dof is moved twice, or moved and restrained")
        constrained |= moved
        # a tied dof moves with another: not an unknown, its equation added to that one's
        tie = dynamics.tie(n_dofs)
        tied = {k for k, _master in dynamics.ties}
        if any((k in constrained) != (int(tie[k]) in constrained) or int(tie[k]) in tied
               for k in tied):
            raise ValueError("a tied dof and the one it moves with are both held or both free, "
                             "and nothing is tied to a tied one (spec 028, D16)")
        tied -= constrained
    else:
        tie, tied = None, set()
    free = np.array([i for i in range(n_dofs) if i not in constrained and i not in tied],
                    dtype=np.int64)
    du_imposed = np.zeros(n_dofs)
    for dof, value in imposed.items():
        du_imposed[dof] = value
    du_start = np.zeros(n_dofs)
    for dof, value in at_start.items():
        du_start[dof] = value
    width = state_width(model.materials)
    g = geometry(model, points) if points else None
    prepared = variant.prepare(g) if points else _NoTriangles(n_dofs, width)
    # the laws the iterations integrate with: the stage's, or the viscous
    # ones of the regularized path (spec 011, D18)
    laws_now = [prepared]
    # the beams (spec 013): their state at the start of the step that is
    # being solved, and their update of the last iteration
    beams = (_Structures(model, n_dofs) if (model.beams or model.bolts or model.joints
                                            or model.infinites or model.links
                                            or model.coupling is not None)
             else None)
    beam_start = None if beams is None else beams.start(initial_beam_states,
                                                        initial_bolt_states,
                                                        initial_joint_states,
                                                        initial_infinite_states,
                                                        initial_link_states,
                                                        initial_coupling_states)
    # the coupling of the pore water (spec 019): its step of time is set
    # before every increment
    coupled = None if beams is None else beams.coupling
    if duration < 0.0 or (duration > 0.0 and coupled is None):
        raise ValueError("a duration needs the coupling, and is not negative (spec 019, D5)")
    beam_first = beam_start
    beam_now = [beam_start]
    beam_last = [None]
    # whether each point of each beam yielded in the last step converged
    # (the plastic zone of the end state, as the points' ``plastic``)
    beam_yield = [None]
    states0 = (np.zeros((len(points), width)) if initial_states is None
               else np.array(initial_states, dtype=np.float64).reshape(len(points), width))
    # the thermal strain of the stage (spec 030, D3): the shift of the stress at
    # the start of every increment, S = D eps m per point, and that of the beams
    shift = beam_heat = None
    if thermal_strain is not None and np.any(np.asarray(thermal_strain, dtype=np.float64)):
        shift = tsx.stress_shift([law_of(model, p.element, p.index) for p in points],
                                 thermal_strain)
    if beam_thermal_strain is not None and any(any(row) for row in beam_thermal_strain):
        if beams is None or beams.beams is None or len(beam_thermal_strain) != len(model.beams):
            raise ValueError("one list of thermal strains per beam (spec 030, D9)")
        beam_heat = [tuple(float(x) for x in row) for row in beam_thermal_strain]
    if (shift is not None or beam_heat is not None) and (dynamics is not None
                                                          or coupled is not None):
        raise ValueError("a thermal strain in a dynamic or a coupled stage is out of spec 030 "
                         "(D11)")
    if shift is not None:
        # the hardening-softening law starts its parameter from the stress at the
        # start when its state is not marked (spec 024, D8): a shifted start would
        # start it from another stress (spec 030, D4)
        unmarked = [i for i, p in enumerate(points)
                    if int(law_of(model, p.element, p.index).KIND) == interface.STRAIN_HARDENING
                    and shift[i].any() and states0[i, 1] == 0.0]
        if unmarked:
            p = points[unmarked[0]]
            raise ValueError(f"element {p.element}: a hardening-softening law whose state has "
                             "not started yet cannot take a thermal strain in the same stage "
                             "(spec 030, D4)")
    # the share of the beams' thermal strain of the increment being solved
    beam_share = [None]
    # the points whose law has a mark that this solver writes (D5 bis)
    brittle = np.array([model.materials[p.element].brittle for p in points], dtype=bool)
    # and those whose law has one mark per mechanism (spec 025, D10): the law
    # says which to write (laws.py, ``reached``)
    marking = [(i, model.materials[p.element]) for i, p in enumerate(points)
               if getattr(model.materials[p.element], "marks_mechanisms", False)]
    # a law whose tangent with no increment changes with the stress (spec
    # 022, D30: Duncan-Chang): the first correction of every step, and every
    # later one, factorise the variant's tangent, as in a coupled stage
    stress_dependent = any(getattr(law, "stress_dependent", False)
                           for law in (tuple(model.materials) + tuple(model.point_laws or ())
                                       + tuple(j.law for j in model.joints)))   # spec 042, D16
    # the dynamics (spec 028), made below once the forces of the start are known
    moving_mass: list = [None]

    def update(start, states, du, number, iteration):
        """The variant's call of an iteration, with the state only when a
        law keeps one; its result, with the states and the modes always."""
        try:
            result = (laws_now[0].update(start, du, states) if width
                      else laws_now[0].update(start, du))
        except StateUpdateError as err:
            raise StateUpdateError(err.element, err.point, number, iteration,
                                   err.reason) from None
        if beams is not None:
            beam_last[0] = beams.update(beam_now[0], du, beam_share[0])
            result = _WithBeams(result, beam_last[0])
        if moving_mass[0] is not None:
            result = moving_mass[0].add(result, du)
        if width and result.states is None:
            raise TypeError(f"the {variant.name} variant does not carry the state "
                            "variables a law of the model keeps (spec 008, D2)")
        new_states = result.states if width else states
        modes = (result.modes if result.modes is not None
                 else np.where(result.plastic, SHEAR, 0).astype(np.uint8))
        return result, new_states, modes
    rows, cols = (interface.stiffness_pattern(g) if g is not None
                  else (np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.int64)))
    if beams is not None:
        b_rows, b_cols = beams.pattern()
        rows = np.concatenate([rows, np.asarray(b_rows, dtype=np.int64)])
        cols = np.concatenate([cols, np.asarray(b_cols, dtype=np.int64)])
    if dynamics is not None:
        moving_mass[0] = _dynamics_of(dynamics, model, prepared, initial_stresses, states0, width,
                                      rows, cols, beams, beam_first, external_load, n_dofs, free)
        rows = np.concatenate([rows, moving_mass[0].rows])
        cols = np.concatenate([cols, moving_mass[0].cols])
        if tied:
            rows, cols = tie[rows], tie[cols]
    # the variant's own linear solver, if it has one (spec 011, B2): the Rust one assembles
    # the free part with a map and factorises with faer's sparse LU; else SuperLU, here
    own = None if coupled is not None else getattr(variant, "linear_solver", None)
    tangent_solver = None if own is None else own(rows, cols, n_dofs, free)

    def factorise(matrix: coo_matrix):
        if own is None:
            return lu.factorised(matrix.tocsr()[free][:, free].tocsc())
        ls = own(matrix.row, matrix.col, n_dofs, free)
        if ls.factorize(matrix.data):
            raise RuntimeError("the elastic stiffness has degrees of freedom with no stiffness")
        return ls
    # the key of the elastic stiffness kept: a factorisation is of its solver
    factorise.variant = f"{variant.name}:{'superlu' if own is None else 'own'}"

    # a coupled stage (spec 019) keeps the last factorisation of its tangent:
    # the same values (an elastic stage, the same step of time) are not
    # factorised again; the same matrix, the same solve
    last_factorised: list = [None, None]

    def factorise_values(values, number: int, iteration: int):
        """The tangent of an iteration from the stiffness of every point
        (the pattern ``rows``, ``cols``)."""
        if dynamics is not None:
            # a dynamic stage (spec 028) too, with either solver
            values = np.asarray(values, dtype=np.float64)
            if last_factorised[0] is not None and np.array_equal(values, last_factorised[0]):
                return last_factorised[1]
            last_factorised[0] = None
            if tangent_solver is None:
                got = factorise_tangent(coo_matrix((values, (rows, cols)),
                                                   shape=(n_dofs, n_dofs)), number, iteration)
            else:
                got = _factorised_own(tangent_solver, values, number, iteration)
            last_factorised[0], last_factorised[1] = values.copy(), got
            return got
        if tangent_solver is None:
            if coupled is not None:
                values = np.asarray(values, dtype=np.float64)
                if last_factorised[0] is not None and np.array_equal(values, last_factorised[0]):
                    return last_factorised[1]
                got = factorise_tangent(coo_matrix((values, (rows, cols)),
                                                   shape=(n_dofs, n_dofs)), number, iteration)
                last_factorised[0], last_factorised[1] = values.copy(), got
                return got
            return factorise_tangent(coo_matrix((values, (rows, cols)),
                                                shape=(n_dofs, n_dofs)), number, iteration)
        return _factorised_own(tangent_solver, values, number, iteration)

    def factorise_tangent(matrix: coo_matrix, number: int, iteration: int):
        """The tangent of an iteration; singular, the increment fails (T2).

        Degrees of freedom with no stiffness at all (a node whose points are
        all at the apex, where D^ep = 0, Remark 8.3) are found here and never
        reach SuperLU: with such a matrix it stops in an internal abort
        ("failed to factorize matrix at line ... in dpanel_bmod.c") that on
        the CI's macOS is a segmentation fault (spec 007, T5a). Any other
        failure of the factorisation is a zero pivot too, in the words of the
        platform ("Factor is exactly singular" here), kept in the reason; but
        for memory refused, a MemoryError that no cut mends and that leaves
        the stage as it is (``lu.factorised``, 038-11).

        A stage with no free dof (every node held: a clamped block that only
        heats, spec 030) has nothing to count nor to solve: SuperLU takes the
        matrix of size nought as it is, and solves it as Rust does."""
        free_matrix = matrix.tocsr()[free][:, free]
        empty = 0
        if free_matrix.shape[0]:
            stiffness_of_row = abs(free_matrix).max(axis=1).toarray().ravel()
            empty = int((stiffness_of_row == 0.0).sum())
        if empty:
            raise SingularTangentError(number, iteration,
                                       f"{empty} degrees of freedom with no stiffness")
        try:
            return lu.factorised(free_matrix.tocsc())
        except RuntimeError as err:
            raise SingularTangentError(number, iteration, str(err)) from None

    if coupled is None and not stress_dependent and dynamics is None:
        k_elastic, elastic = _elastic_of(model, free, factorise, variant, g)
    else:
        k_elastic = elastic = None          # a coupled stage: below, from the variant's

    start0 = np.array(initial_stresses, dtype=np.float64)
    started_with = start0
    if project_start is None or isinstance(project_start, (bool, np.bool_)):
        if project_start:
            start0 = np.array(update(start0, states0, np.zeros(n_dofs), 0, 0)[0].stresses,
                              dtype=np.float64)
    else:
        # by points (spec 012, D3): only those marked, the rest as they were
        mask = np.asarray(project_start, dtype=bool)
        if mask.shape != (len(points),):
            raise ValueError("one projection mark per integration point")
        if mask.any():
            projected = np.array(update(start0, states0, np.zeros(n_dofs), 0, 0)[0].stresses,
                                 dtype=np.float64)
            start0 = np.where(mask[:, None], projected, start0)
    if dynamics is not None and start0 is not started_with:
        # points returned to their surface (a material that changes): its out-of-balance too
        moving_mass[0].restart(np.asarray(prepared.internal_forces(start0))
                               - np.asarray(prepared.internal_forces(started_with)))
    if (coupled is not None or stress_dependent) and dynamics is None:
        # the elastic stiffness of a coupled stage (spec 019): the variant's
        # tangent with no increment (elastic: every point inside or on its
        # surface) and the coupling's of the instant, factorised only if an
        # increment of no time asks for it; with a stress-dependent law (spec
        # 022, D30), the tangent with no increment at the start of the stage
        if coupled is not None:
            coupled.dt = 0.0
        zero_values = update(start0, states0, np.zeros(n_dofs), 0, 0)[0].stiffness.ravel()
        k_elastic = coo_matrix((zero_values, (rows, cols)), shape=(n_dofs, n_dofs))
        elastic = _Deferred(lambda: factorise_values(zero_values, 0, 0))
    f_start = prepared.internal_forces(start0)
    # the size of the forces in play, before they cancel: with an infinite
    # boundary (spec 016, D3) the forces of the triangles on it and those of
    # the infinite elements cancel, and f_start is rounding
    in_force = float(np.linalg.norm(f_start))
    if beams is not None:
        f_structures = np.asarray(beams.internal_forces(beam_first))
        if beams.infinites is not None:
            in_force = max(in_force, float(np.linalg.norm(f_structures)))
        f_start = f_start + f_structures
    f_end = np.asarray(external_load, dtype=np.float64)
    load = f_end - f_start
    # what the stage has to take away: its load and, with imposed
    # displacements, the out-of-balance they cause in the elastic stiffness
    if at_start:
        imposed_force = k_elastic.tocsr() @ (du_imposed + du_start)
    else:
        imposed_force = k_elastic.tocsr() @ du_imposed if imposed else np.zeros(n_dofs)
    driving = load - imposed_force if (imposed or at_start) else load
    # the force of the thermal strain (spec 030, D3): shifting the start by
    # -S takes int B^T S dV off the internal forces, which is a load
    thermal_force = np.zeros(n_dofs)
    if shift is not None:
        thermal_force += np.asarray(prepared.internal_forces(shift), dtype=np.float64)
    if beam_heat is not None:
        thermal_force += (np.asarray(beams.internal_forces(beam_first))
                          - np.asarray(beams.update(beam_first, np.zeros(n_dofs),
                                                    beam_heat).forces))
    if shift is not None or beam_heat is not None:
        driving = driving + thermal_force
    scale = _norm(driving, free)
    level = max(float(np.linalg.norm(f_start)), float(np.linalg.norm(f_end)),
                float(np.linalg.norm(imposed_force)), float(np.linalg.norm(thermal_force)))
    if coupled is not None and duration > 0.0:
        # what a stage that only dissipates takes away: the force of the
        # excess at its start (spec 019, D12)
        excess_force = coupled.pressure_force(beam_first[5])
        scale = max(scale, _norm(excess_force, free))
        level = max(level, float(np.linalg.norm(excess_force)))
    if beams is not None and beams.infinites is not None:
        level = max(level, in_force)
    if (shift is not None or beam_heat is not None) and scale <= NO_LOAD * level:
        # a thermal strain whose force falls on held dofs only (a clamped
        # block, spec 030): the stresses change with nothing free to move; its
        # whole force is the size of the residual
        scale = max(scale, float(np.linalg.norm(thermal_force)))
    if scale <= NO_LOAD * level and dynamics is None:
        # Imposed displacements that move nothing free can still strain the
        # model (every node of a block moved alike over a joint, spec 015,
        # T3; found then, decided by the owner on 2026-12-08): the force
        # they need, on every dof, is then the scale. A rigid motion needs
        # none, and the stage still changes nothing.
        pushed = float(np.linalg.norm(imposed_force)) if (imposed or at_start) else 0.0
        # against the forces its terms reach one by one: a rigid motion
        # leaves only their rounding
        in_play = (float(np.linalg.norm(abs(k_elastic.tocsr()) @ np.abs(du_imposed + du_start)))
                   if pushed else 0.0)
        if pushed <= NO_LOAD * max(level, in_play):
            raise NoLoadError("the stage has no load: nothing to solve")
        scale = pushed

    history: list[tuple[int, int, float]] = []
    cuts = 0
    searched = [0]                  # line-search evaluations, all the stage's

    def increment(number: int, start: np.ndarray, start_states: np.ndarray,
                  before: float, factor: float, searching: bool = True):
        """One increment from the converged ``start`` and ``start_states``,
        at load factor ``before``, to the load factor ``factor`` (Box 4.2).
        Returns (du, stresses, plastic, states, modes, iterations, whether it
        converged by the rounding floor only, extra residuals of the line
        search)."""
        searches_before = searched[0]
        target = f_start + factor * load
        size, floor_level = scale, level
        # the thermal strain of the increment (spec 030, D3): the start of its
        # points shifted by its share (their forces at iteration 0 are those of
        # the shifted start), the beams' share for their updates (their forces at
        # iteration 0 need one: ``heating``)
        heating = beam_heat is not None and factor > before
        if shift is not None:
            start = start - (factor - before) * shift
        beam_share[0] = (None if beam_heat is None else
                         [tuple((factor - before) * x for x in row) for row in beam_heat])
        try:
            return _increment(number, start, start_states, before, factor, searching,
                              searches_before, target, size, floor_level, heating)
        finally:
            beam_share[0] = None

    def _increment(number, start, start_states, before, factor, searching,
                   searches_before, target, size, floor_level, heating):
        """The body of ``increment``, from its (shifted) start."""
        if dynamics is not None:
            # the step of time (spec 028): the loads at its end, what moves
            changing, du_moved = moving_mass[0].begin(before, factor)
            target = f_end + changing
        # the step of time of the increment (spec 019, D4): the instant
        # keeps the elastic factorisation, a step longer than nought does not
        moving = False
        if coupled is not None:
            coupled.dt = (factor - before) * duration
            coupled.share = factor - before                     # spec 041, D8
            moving = coupled.dt > 0.0
        du = np.zeros(n_dofs)
        # Iteration 0 is the increment's start: its residual is the load added.
        f_int = laws_now[0].internal_forces(start)
        if beams is not None:
            f_int = f_int + beams.internal_forces(beam_now[0])
        stresses, plastic = start, np.zeros(len(points), dtype=bool)
        states, modes = start_states, np.zeros(len(points), dtype=np.uint8)
        solver = elastic            # the tangent with no strain increment
        # the tangent of every correction is factorised: a step of time, or a
        # stress-dependent law (D30)
        refresh = moving or stress_dependent
        first_share = bool(at_start) and before == 0.0
        if imposed or first_share or heating:
            # the imposed share of the increment goes in first; the residual
            # of iteration 0 is then what it and the load leave unbalanced
            du += (factor - before) * du_imposed
            if first_share:
                du += du_start
            result, states, modes = update(start, start_states, du, number, 0)
            stresses, f_int, plastic = (result.stresses,
                                        result.internal_forces, result.plastic)
            if _yielding(result) or refresh:
                solver = factorise_values(result.stiffness.ravel(), number, 0)
        elif refresh and dynamics is None:
            first = update(start, start_states, du, number, 0)[0]
            solver = factorise_values(first.stiffness.ravel(), number, 0)
        if dynamics is not None:
            # the prediction of the step, with what moves where it is
            refresh, f_before = True, f_int
            du = du_moved
            result, states, modes = update(start, start_states, du, number, 0)
            stresses, f_int, plastic = (result.stresses, result.internal_forces, result.plastic)
            solver = factorise_values(result.stiffness, number, 0)
            unbalanced = target - f_int
            size, own_level = moving_mass[0].scale(
                target - f_start, f_before - f_start,
                dy.folded_vector(unbalanced, tie) if tied else unbalanced)
            floor_level = max(level, own_level)
        for iteration in range(0, max_iterations + 1):
            # r = f_ext - f_int with the sign of the right-hand side of (4.71)
            r = target - f_int
            if tied:
                r = dy.folded_vector(r, tie)
            relative = (_norm(r, free) / size if size > 0.0
                        else math.inf if _norm(r, free) > 0.0 else 0.0)
            history.append((number, iteration, relative))
            if progress is not None:
                progress(Iteration(number, before, factor, iteration, relative, cuts))
            if iteration > 0 and (relative <= tolerance
                                  or _norm(r, free) <= NO_LOAD * floor_level):
                return (du, stresses, plastic, states, modes, iteration,
                        relative > tolerance, searched[0] - searches_before)
            if (iteration > 0 and solver is elastic and coupled is None and dynamics is None
                    and _norm(r, free) <= ROUNDING * float(np.linalg.norm(
                        abs(k_elastic.tocsr()) @ np.abs(du)))):
                # a linear iteration whose residual is the rounding of K u
                return (du, stresses, plastic, states, modes, iteration, True,
                        searched[0] - searches_before)
            if iteration == max_iterations:
                raise NotConvergedError(number, history,
                                        int(free[int(np.argmax(np.abs(r[free])))]))
            if should_stop is not None and should_stop():
                raise Cancelled(f"stopped in increment {number} ({before:.6g} to "
                                f"{factor:.6g} of the stage's load), iteration {iteration}")
            step = np.zeros(n_dofs)
            try:
                step[free] = solver.solve(r[free])
            except RuntimeError as err:          # faer: a solution that is not finite
                raise SingularTangentError(number, iteration, str(err)) from None
            if tied:
                step = step[tie]
            base = du.copy()

            def trial(eta: float):
                return update(start, start_states, base + eta * step, number,
                              iteration + 1)
            (result, trial_states, trial_modes), eta = trial(1.0), 1.0
            # no search on a residual already within the tolerance: after an
            # imposed share that leaves it at the rounding floor (a joint
            # slipping under a uniform imposed slip, case 032), the ratios
            # of the search are rounding and never fall below its own
            # tolerance; the full step corrects the rounding
            if line_search is not None and searching and relative > tolerance:
                # s(eta) = dp . g(eta), g = -(target - f_int), on the free dofs
                s0 = -float(step[free] @ r[free])
                if s0 < 0.0:                 # downhill: search (Fig. 9.5)
                    etas, ratios, bound = [0.0, 1.0], [1.0], 0
                    for _ in range(line_search.searches):
                        g = target - result.internal_forces
                        if tied:
                            g = dy.folded_vector(g, tie)
                        ratio = -float(step[free] @ g[free]) / s0
                        ratios.append(ratio)
                        if abs(ratio) < line_search.tolerance:
                            break
                        eta, bound = search(etas, ratios, line_search, bound)
                        if bound == 2:
                            raise LineSearchError(number, iteration + 1,
                                                  "the bound of the step length reached twice")
                        etas.append(eta)
                        result, trial_states, trial_modes = trial(eta)
                        searched[0] += 1
                    else:
                        raise LineSearchError(number, iteration + 1,
                                              f"{line_search.searches} searches used up")
            du = base + eta * step
            stresses, f_int, plastic = (result.stresses,
                                        result.internal_forces, result.plastic)
            states, modes = trial_states, trial_modes
            if _yielding(result) or refresh:
                solver = factorise_values(result.stiffness.ravel(), number, iteration + 1)
            else:
                solver = elastic
        raise AssertionError("unreachable")

    increments: list[Increment] = []

    def schedule() -> list[float]:
        """The load factors still to reach, in order (Box 4.1)."""
        if factors is not None:
            return [float(x) for x in factors]
        if automatic is not None:
            return [min(automatic.first, 1.0)]
        return [i / steps for i in range(1, steps + 1)]

    def march():
        """The increments of the stage from start0 to the load factor 1,
        with the laws of ``laws_now``; a cut inserts the midpoint of the
        failed increment in front (§5.4.3)."""
        nonlocal cuts
        beam_now[0] = beam_first
        beam_yield[0] = None
        displacement = np.zeros(n_dofs)
        converged, converged_states = start0, states0
        plastic = np.zeros(len(points), dtype=bool)
        modes = np.zeros(len(points), dtype=np.uint8)
        pending = schedule()
        factor, number, repeats = 0.0, 0, 0
        if dynamics is not None and observe is not None:
            observe(moving_mass[0].t, displacement, moving_mass[0], converged, None)
        while pending:
            number += 1
            searched_before = searched[0]
            structures_before = beam_now[0]
            try:
                start_states, its, extra, again = converged_states, 0, 0, 0
                while True:
                    du, stresses, step_plastic, step_states, step_modes, pass_its, floor, pass_extra = (
                        increment(number, converged, start_states, factor, pending[0]))
                    its, extra = its + pass_its, extra + pass_extra
                    # the brittle drop: the unmarked points that end the
                    # increment yielding have reached their peak; marked, and
                    # the increment solved again from its start
                    reached = (brittle & (step_states[:, 0] == 0.0) & (np.asarray(step_modes) != 0)
                               if brittle.any() else brittle)
                    # the mechanisms of the points that mark one per mechanism
                    # (spec 025, D10): what the law says reached its peak
                    mechanisms = []
                    for i, law in marking:
                        new = law.reached(tuple(float(x) for x in start_states[i]),
                                          tuple(float(x) for x in step_states[i]))
                        if new is not None:
                            mechanisms.append((i, new))
                    # and the bars of the bolts that passed their capacity (spec 014, D4)
                    # and the pairs of the joints that reached their peak (spec 015, D7)
                    bars = beam_last[0].reached if beams is not None else []
                    if not reached.any() and not bars and not mechanisms:
                        break
                    again += 1
                    if bars:
                        beam_now[0] = beams.marked(beam_now[0], bars)
                    if not reached.any() and not mechanisms:
                        continue
                    start_states = np.array(start_states, dtype=np.float64)
                    if start_states[reached, 0].any():
                        # a point that was marked came back unmarked: the variant
                        # does not read the mark, and the increment would be
                        # repeated for ever
                        raise TypeError(f"the {variant.name} variant gave back unmarked a point "
                                        "that was marked (spec 008, D5 bis)")
                    start_states[reached, 0] = 1.0
                    for i, new in mechanisms:
                        start_states[i, :len(new)] = new
            except INCREMENT_FAILURES as err:
                beam_now[0] = structures_before
                tried = sum(1 for n, it, _r in history if n == number and it > 0)
                if cuts == max_cuts:
                    err.reached = factor
                    err.smallest = min([pending[0] - factor]
                                       + [inc.end - inc.start for inc in increments])
                    err.increments = tuple(increments) + (Increment(
                        factor, pending[0], FAILED, str(err), tried,
                        searched[0] - searched_before),)
                    err.stage_history = tuple(history)
                    raise
                increments.append(Increment(factor, pending[0], CUT, str(err), tried,
                                            searched[0] - searched_before))
                pending.insert(0, 0.5 * (factor + pending[0]))
                cuts += 1
                continue
            increments.append(Increment(factor, pending[0], FLOOR if floor else CONVERGED,
                                        "", its, extra))
            size = pending[0] - factor
            factor = pending.pop(0)
            if automatic is not None and not pending and factor < 1.0:
                # Eq. (9.40) from the increment just converged
                pending.append(min(1.0, factor + automatic.next_size(size, its)))
            converged, plastic = stresses, step_plastic
            converged_states, modes = step_states, step_modes
            if beams is not None:
                beam_now[0] = beam_last[0].states
                beam_yield[0] = beams.flags(beam_last[0])
            displacement = displacement + du
            repeats += again
            if dynamics is not None:
                moving_mass[0].accept(du)
                if observe is not None:
                    observe(moving_mass[0].t, displacement, moving_mass[0], converged,
                            None if beams is None else beam_last[0].beam_results)
        return displacement, converged, plastic, converged_states, modes, repeats, number

    def finished(displacement, converged, plastic, converged_states, modes, repeats,
                 run=None) -> StageResult:
        f_int = prepared.internal_forces(converged)
        beam_out = ([], [], [], [], [], [], [], [], [], [])
        if coupled is not None:
            coupled.dt = coupled.share = 0.0
        if beams is not None:
            closing = beams.update(beam_now[0], np.zeros(n_dofs))
            f_int = f_int + closing.forces
            beam_out = beams.final(closing, beam_yield[0])
        ended = None
        outside = f_end
        if dynamics is not None:
            # the reactions of the end carry the inertia and the damping
            inertial, changing = moving_mass[0].closing()
            f_int, outside, ended = f_int + inertial, f_end + changing, moving_mass[0].result()
        reactions = {dof: float(f_int[dof] - outside[dof]) for dof in sorted(constrained)}
        return StageResult([float(u) for u in displacement],
                           [tuple(float(x) for x in s) for s in converged],
                           [bool(x) for x in plastic], points, history,
                           increments,
                           steps if factors is None and automatic is None
                           else sum(1 for inc in increments
                                    if inc.status not in (CUT, RELAXED)),
                           tolerance, cuts, reactions,
                           [tuple(float(x) for x in row) for row in converged_states],
                           [int(m) for m in modes], repeats, run, *beam_out, dynamics=ended)

    # The regularized path (spec 011; the module's notes): which laws take
    # the viscous term, and their eta_bar (D17), one per element
    viscosities = (tuple(regularized.viscosity(law) for law in model.materials)
                   if regularized is not None else ())
    if regularized is not None and model.point_laws is not None:
        # with values per point (spec 020, D14), eligible if any point is
        viscosities = viscosities + tuple(regularized.viscosity(law)
                                          for law in model.point_laws)
    eligible = (regularized is not None and any(viscosities) and not brittle.any()
                and not marking)
    if regularized is not None and regularized.force and not eligible:
        raise ValueError("the regularized path was forced on a stage whose materials do "
                         "not take it (spec 011, D15)")
    normal = None
    if regularized is None or not regularized.force:
        try:
            return finished(*march()[:6])
        except INCREMENT_FAILURES as err:
            if not eligible:
                raise
            normal = err

    def give_up(why: str, failure=None):
        """The path failed: the normal path's error as it was, with why;
        forced, its own."""
        if normal is not None:
            normal.regularized = why
            return normal
        out = RegularizedPathError(why)
        out.reached = getattr(failure, "reached", 0.0) or 0.0
        out.smallest = getattr(failure, "smallest", 0.0) or 0.0
        out.increments, out.stage_history = tuple(increments), tuple(history)
        return out

    normal_increments = () if normal is None else tuple(normal.increments)
    history.clear()
    increments.clear()
    cuts = 0
    # (not ``rows``: that is the pattern of the tangent, which the
    # reference's factorisation reads below; spec 015, T19)
    viscous = np.array(g.materials, dtype=np.float64, copy=True)
    viscous[:, interface.VISCOSITY] = (
        [viscosities[p.element] for p in points] if model.point_laws is None
        else [regularized.viscosity(law_of(model, p.element, p.index)) for p in points])
    laws_now[0] = variant.prepare(replace(g, materials=viscous))
    # 1. load with the viscous term
    try:
        displacement, converged, plastic, converged_states, modes, repeats, number = march()
    except INCREMENT_FAILURES as err:
        laws_now[0] = prepared
        raise give_up(f"its viscous loading did not converge: {err}", err) from None
    loaded = sum(inc.iterations for inc in increments)
    zero = np.zeros((len(points), 3 if g.n_over_r is None else 4))
    target = f_start + load
    relaxations, trend = 0, []
    while True:
        # 3. close: project with the inviscid laws and look at what is left
        projected = np.asarray(prepared.integrate(converged, zero).stresses)
        size = max(1.0, float(np.abs(converged).max()))
        overstress = float(np.abs(converged - projected).max()) / size
        trend.append(overstress)
        r = target - prepared.internal_forces(projected)
        if beams is not None:
            r = r - beams.internal_forces(beam_now[0])
        closing = _norm(r, free) / scale
        if closing <= tolerance or _norm(r, free) <= NO_LOAD * level:
            break
        if relaxations == regularized.max_relaxations:
            laws_now[0] = prepared
            last = ", ".join(f"{x:.2e}" for x in trend[-3:])
            raise give_up(f"not relaxed in {relaxations} increments with the load held: "
                          f"relative overstress {last} (spec 011, D18)") from None
        # 2. relax: an increment with the load held
        number += 1
        searched_before = searched[0]
        try:
            du, converged, plastic, converged_states, modes, its, _floor, extra = (
                increment(number, converged, converged_states, 1.0, 1.0, searching=False))
        except INCREMENT_FAILURES as err:
            laws_now[0] = prepared
            raise give_up(f"a relaxation increment did not converge: {err}", err) from None
        increments.append(Increment(1.0, 1.0, RELAXED, "", its, searched[0] - searched_before))
        if beams is not None:
            beam_now[0] = beam_last[0].states
            beam_yield[0] = beams.flags(beam_last[0])
        displacement = displacement + du
        relaxations += 1
    laws_now[0] = prepared
    run = RegularizedRun(regularized.kappa, tuple(sorted({v for v in viscosities if v})),
                         loaded, relaxations, overstress,
                         closing, None if normal is None else normal.reached,
                         "" if normal is None else str(normal), normal_increments)
    return finished(displacement, projected, plastic, converged_states, modes, repeats, run)
