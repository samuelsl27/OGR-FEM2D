# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The jointed rock (spec 025): an isotropic matrix crossed by one to three
families of planes of weakness smeared over the volume, each plane with the
strength of a joint of spec 015. Plane strain, in the reference only (spec
025, D13: the Rust variant hands a stage with it to the reference).

**The model** (spec 025, D11), tension positive as the engine (rule 10). At
every point the MATRIX is a law of the engine (elastic, Mohr-Coulomb with its
tension cut-off and its residual, generalized Hoek-Brown with its residual)
and every FAMILY a set of parallel planes along z, the trace of its planes at
the inclination ``angle`` from +x, anticlockwise (D6): s = (cos a, sin a)
along the trace, n = (-sin a, cos a) its normal. On the plane, the normal
and the shear tractions are linear in the stress, the tractions of Jaeger,
Cook and Zimmerman (2007), Eqs. (2.54)-(2.55) and (3.21)-(3.22), in vector
form:

    sigma_n = n . sigma n,        tau = s . sigma n.

The strength of a family is the law of a joint property of spec 015
(joint.py; D7), with the same conventions and the same checks:

* Coulomb (Lourenço 1996, Eqs. 4.10, 4.13 with h = 0): f_s = |tau| +
  sigma_n tan phi - c, the potential g_s = |tau| + sigma_n tan psi; the
  tension cut-off f_t = sigma_n - sigma_t (Eq. 4.3) with an associated flow;
  the residual c, phi and sigma_t once marked;
* Barton-Bandis (Barton and Choubey 1977, Eq. 2): f_s = |tau| -
  tau_B(-sigma_n) / F, the same g_s with psi, joint.barton_strength; no
  tension: f_t = sigma_n; JRC = 0 once marked;

and the plastic strain of a mechanism is its multiplier times the gradient
of its potential (Koiter's rule, de Souza Neto, Perić and Owen 2008, Eqs.
6.73-6.78, pp. 156-157; the slip systems of §16.4, Eq. 16.9, p. 696):

    d eps^p = sum_k d lambda_k m_k,   m_s = sgn(tau) sym(s (x) n) + tan(psi) n (x) n,
                                     m_t = n (x) n,

in the engine's components (eps_xx, eps_yy, gamma_xy), the engineering shear
of the planes: the planes have no z component, so plane strain keeps eps_z
= 0 with no plastic part from them. **Strength only** (D4): the planes add
no compliance of their own; kn and ks of the property do not act.

**The step** (D5): backward Euler for every mechanism at once (de Souza Neto
et al. 2008, Eqs. 6.75-6.78 and Box 4.2): from the stress and the state at
the start, with the strain increment d eps of the step,

    sigma = sigma_n + D (d eps - sum_p lambda_p m_p - d eps^p_matrix),

the matrix's flow at the END stress, every active plane mechanism on its
surface, every other one inside, lambda >= 0. Because the matrix is
isotropic and its elasticity is D, the matrix part of these equations is
exactly the matrix's own return from the trial sigma_n + D (d eps - sum_p
lambda_p m_p): for given plane multipliers the stress is

    sigma(lambda) = matrix.integrate(sigma_n, state, d eps - sum_p lambda_p m_p),

with its consistent tangent C_m = d sigma / d(d eps) (our reduction of the
equations, exact; the tests check every condition of the end state). The
multipliers of the plane mechanisms are the roots of f_a(sigma(lambda)) = 0
over a TENTATIVE ACTIVE SET A, searched as de Souza Neto et al. (2008) do
for the slip systems of a crystal, Box 16.3 (p. 710): a tentative set,
Newton on its multipliers with the Jacobian J_ab = -grad f_a . C_m . m_b
(Eq. 16.70 with H = 0), then the check of the solution ("Delta gamma_alpha
< 0 for any alpha in A OR |Phi_alpha| > eps_tol for any alpha" makes it
invalid) and the next set. The sets, every combination of none, the shear
(each sign of tau: the mirrored systems of §16.6), the tension or both for
each family, tried with the fewest mechanisms first, and among those first
the ones violated at sigma(0) and with the sign of tau there: the first
valid one is the step (with a non-associated flow the choice need not be
unique; this order is the decision, D5). Before that ordered search, a
quick one: from the mechanisms violated at sigma(0), the set updated after
each solution (the most negative multiplier out, an active shear of the
wrong sign turned, the most violated mechanism in). With one mechanism the
root is bracketed (f_a(sigma(0)) > 0) and found by Brent's method; with
more, Newton with halving, from the multipliers of the sets already solved
in the step (the corner of a plane from its shear alone); where the matrix's
tangent is singular or its step does not lower the residual (the matrix at
its apex or on an edge holds some direction), the step with the elastic
Jacobian, and if Newton still does not end, the least squares of the same
equations with lambda >= 0 (a root or nothing). None valid:
ReturnMappingError, and the engine cuts the step (spec 007).

**The consistent tangent**: with G the gradients of the active f_a at the
end stress (Barton-Bandis's with the slope of its envelope there) and M their
flows, from f_a(sigma) = 0 and sigma = sigma(d eps - M lambda):

    d sigma / d(d eps) = C_m - C_m M (G C_m M)^-1 G C_m,

the multi-surface form of de Souza Neto et al. (2008), Eq. (4.81), with
the matrix's own consistent tangent C_m (our derivation; the tests compare it
with the numerical derivative).

**The residual** (D10): the brittle drop of spec 008 (D5 bis) and of the
joints of spec 015 (D7), one MARK per mechanism: the matrix (when its law
has a residual) and every family (when its property has one). The law reads
the marks and never writes them; ``reached`` tells the solver, from the
state at the end of a converged step, which mechanisms reached their peak
unmarked, and the solver marks them and solves the step again (solver.py,
"The brittle drop").

**The state** (n_state 2 + 4 F): the matrix's mark (0 when its law has
none) and the mode of the matrix in the step; per family k, at 2 + 4 k, its
mark, its plastic shear strain (gamma^p along s, signed: sum of sgn(tau)
lambda_s), its plastic normal strain (the opening, sum of tan(psi) lambda_s
+ lambda_t) and its mode in the step (0 elastic, 1 slipping, 2 open: the
modes of joint.py). **The mode** of the point: the matrix's bits, JOINT
(laws.py) when a family yields, RESIDUAL when a marked one does.

**The row of the material table** (interface.py; D13): E, nu, the kind of
the matrix, the number of families and the matrix's own parameters (its
``table_row`` after E and nu). The families do not fit in the row: they
travel with the law (interface.Geometry.laws, as the table of spec 024,
D24); a law rebuilt from its row has none and refuses to integrate.

Author: Samuel Sáez López
"""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, replace

import numpy as np
from scipy.optimize import brentq

from . import joint as jt
from .elastic import Elastic, plane_strain_matrix
from .hoek_brown import HoekBrown
from .hoek_brown_tension import HoekBrownTension
from .laws import JOINT, RESIDUAL, LawParameters, LawUpdate
from .mohr_coulomb import TOLERANCE, MohrCoulomb, ReturnMappingError

#: the most families of a law (D3)
MAX_FAMILIES = 3
#: the laws a matrix may have (D11)
MATRICES = (Elastic, MohrCoulomb, HoekBrown, HoekBrownTension)
#: the size of the state of a family, and where the families start
FAMILY_STATE, FIRST = 4, 2
#: Newton on the multipliers of a set of two or more mechanisms
NEWTON_ITERATIONS, HALVINGS = 60, 30
#: the modes of a family (those of joint.py)
ELASTIC_MODE, SLIPPING, OPEN = jt.ELASTIC_MODE, jt.SLIPPING, jt.OPEN


@dataclass(frozen=True)
class Family:
    """A family of planes: the inclination of their trace from +x,
    anticlockwise (radians), and the law of their joint property (spec 015;
    its criterion Mohr-Coulomb or Barton-Bandis; kn and ks do not act)."""
    angle: float
    law: jt.JointLaw

    @property
    def axes(self) -> tuple[tuple[float, float], tuple[float, float]]:
        c, s = math.cos(self.angle), math.sin(self.angle)
        return (c, s), (-s, c)

    @property
    def gradients(self) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
        """(d sigma_n, d tau) / d(sigma_xx, sigma_yy, tau_xy): also the
        strains (eps_xx, eps_yy, gamma_xy) of n (x) n and sym(s (x) n)."""
        (sx, sy), (nx, ny) = self.axes
        return (nx * nx, ny * ny, 2.0 * nx * ny), (sx * nx, sy * ny, sx * ny + sy * nx)


@dataclass(frozen=True)
class JointedRock(LawParameters):
    """Material: the ``matrix`` (a law of MATRICES) and its ``families``;
    ``count``, how many it has (a law rebuilt from its row keeps it, with
    no families)."""
    matrix: Elastic | MohrCoulomb | HoekBrown
    families: tuple[Family, ...] = ()
    count: int = 0

    KIND = 9
    brittle = False
    #: the solver marks its mechanisms through ``reached`` (D10)
    marks_mechanisms = True

    @classmethod
    def of(cls, matrix, families) -> "JointedRock":
        families = tuple(families)
        return cls(matrix, families, len(families))

    @property
    def young(self) -> float:
        return self.matrix.young

    @property
    def poisson(self) -> float:
        return self.matrix.poisson

    @property
    def shear_modulus(self) -> float:
        return self.young / (2.0 * (1.0 + self.poisson))

    @property
    def bulk_modulus(self) -> float:
        return self.young / (3.0 * (1.0 - 2.0 * self.poisson))

    @property
    def n_state(self) -> int:
        return FIRST + FAMILY_STATE * self.count

    def table_row(self) -> tuple[float, ...]:
        own = tuple(self.matrix.table_row())
        return own[:2] + (float(self.matrix.KIND), float(self.count)) + own[2:]

    @classmethod
    def from_row(cls, row) -> "JointedRock":
        kind = int(row[3])
        inner = (float(kind),) + tuple(float(x) for x in row[1:3]) + tuple(
            float(x) for x in row[5:15]) + (0.0,)
        matrix = {Elastic.KIND: Elastic, MohrCoulomb.KIND: MohrCoulomb,
                  HoekBrown.KIND: HoekBrown,
                  HoekBrownTension.KIND: HoekBrownTension}[kind].from_row(inner)
        return cls(matrix, (), int(row[4]))

    def replace(self, **changes):
        """The same law with ``changes``; E and nu go to the matrix (the
        strength reduction keeps them)."""
        inner = {k: changes.pop(k) for k in ("young", "poisson") if k in changes}
        out = replace(self, **changes)
        return replace(out, matrix=out.matrix.replace(**inner)) if inner else out

    def integrate(self, stress, state, strain_increment) -> LawUpdate:
        return update(self, stress, state, strain_increment)

    def reached(self, start, end) -> tuple[float, ...] | None:
        """The state ``start`` with the mechanisms that reached their peak
        unmarked in a converged step (whose end state is ``end``) marked, or
        None if none did (D10)."""
        new = list(start)
        changed = False
        if self.matrix.brittle and not start[0] and end[1]:
            new[0] = 1.0
            changed = True
        for k, f in enumerate(self.families):
            at = FIRST + FAMILY_STATE * k
            if f.law.has_residual and not start[at] and end[at + 3]:
                new[at] = 1.0
                changed = True
        return tuple(new) if changed else None


# ------------------------------------------------------------ the planes
@dataclass(frozen=True)
class Mechanism:
    """A mechanism of a family: the shear with the sign of tau, or the
    tension."""
    family: int
    kind: str              # "s" or "t"
    sign: float = 1.0


def _strength(f: Family, marked: bool, sn: float) -> tuple[float, float, float, float]:
    """(the shear strength at sigma_n, its slope d/d sigma_n of -strength
    (so that grad f_s = sgn dt + slope dn), the tension cut-off, tan psi)
    of a family, marked or not."""
    law = f.law
    tpsi = math.tan(law.psi)
    if law.criterion == jt.MOHR_COULOMB:
        if marked:
            c, phi, st = law.residual_cohesion, law.residual_phi, law.residual_tension
        else:
            c, phi, st = law.cohesion, law.phi, law.tension
        t = math.tan(phi)
        return c - sn * t, t, st, tpsi
    tb, slope = jt.barton_strength(-sn, law, marked)
    return tb, slope, 0.0, tpsi


def _plane(f: Family, s) -> tuple[float, float]:
    """(sigma_n, tau) of the stress (sigma_xx, sigma_yy, sigma_zz, tau_xy)."""
    dn, dt = f.gradients
    v = (s[0], s[1], s[3])
    return (sum(a * b for a, b in zip(dn, v)), sum(a * b for a, b in zip(dt, v)))


def _value(law: JointedRock, marks, mech: Mechanism, s, signed: bool) -> float:
    """f of a mechanism at the stress ``s``: the shear with |tau|, or with
    its sign (``signed``, the smooth form Newton solves)."""
    f = law.families[mech.family]
    sn, tau = _plane(f, s)
    strength, _slope, st, _tpsi = _strength(f, marks[mech.family], sn)
    if mech.kind == "t":
        return sn - st
    return (mech.sign * tau if signed else abs(tau)) - strength


def _gradient(law: JointedRock, marks, mech: Mechanism, s):
    """grad f of a mechanism at ``s``, on (sigma_xx, sigma_yy, tau_xy)."""
    f = law.families[mech.family]
    dn, dt = f.gradients
    if mech.kind == "t":
        return np.array(dn)
    sn, _tau = _plane(f, s)
    _strength_, slope, _st, _tpsi = _strength(f, marks[mech.family], sn)
    return mech.sign * np.array(dt) + slope * np.array(dn)


def _flow(law: JointedRock, mech: Mechanism):
    """m of a mechanism, on (eps_xx, eps_yy, gamma_xy)."""
    f = law.families[mech.family]
    dn, dt = f.gradients
    if mech.kind == "t":
        return np.array(dn)
    return mech.sign * np.array(dt) + math.tan(f.law.psi) * np.array(dn)


def _all_mechanisms(law: JointedRock):
    for k, f in enumerate(law.families):
        yield Mechanism(k, "s", 1.0)
        yield Mechanism(k, "s", -1.0)
        yield Mechanism(k, "t")


# ------------------------------------------------------------- the step
def update(law: JointedRock, stress, state, strain_increment) -> LawUpdate:
    """The step (see the module's notes)."""
    if len(law.families) != law.count:
        raise ValueError("the law was rebuilt from its row of the material table, which does "
                         "not hold its families (spec 025, D13): it cannot integrate")
    if len(strain_increment) != 3:
        raise ReturnMappingError("the jointed rock is a law of plane strain (spec 025, D14)")
    st = tuple(state) + (0.0,) * (law.n_state - len(state))
    marks = [bool(st[FIRST + FAMILY_STATE * k]) for k in range(law.count)]
    inner = st[:law.matrix.n_state]
    de = np.array(strain_increment, dtype=float)

    def at(lam, mechs):
        d = de.copy()
        for x, m in zip(lam, mechs):
            d -= x * _flow(law, m)
        return law.matrix.integrate(stress, inner, tuple(float(v) for v in d))

    first = at((), ())
    scale = max(1.0, *(abs(x) for x in first.stress), *(abs(x) for x in stress))
    for f in law.families:
        if f.law.criterion == jt.MOHR_COULOMB:
            scale = max(scale, abs(f.law.cohesion), abs(f.law.tension))
    tol = TOLERANCE * scale
    violated = {m: _value(law, marks, m, first.stress, False) for m in _all_mechanisms(law)}
    if all(v <= tol for m, v in violated.items() if m.kind == "t" or m.sign > 0):
        return _result(law, st, first, (), (), np.array(first.tangent), marks)
    tried = set()
    known: dict = {}
    for mechs in itertools.chain(_updated_sets(law, marks, first.stress, at, tol, tried, known),
                                 _ordered(law, first.stress, marks, tol)):
        if isinstance(mechs, _Found):
            lam, got, mechs = mechs.lam, mechs.got, mechs.mechs
        else:
            if mechs in tried:
                continue
            tried.add(mechs)
            found = _solve(law, marks, mechs, at, tol, known)
            if found is None:
                continue
            lam, got = found
        if _valid(law, marks, mechs, lam, got.stress, tol):
            tangent = _tangent(law, marks, mechs, got)
            return _result(law, st, got, mechs, lam, tangent, marks)
    raise ReturnMappingError("no set of mechanisms of the jointed rock satisfies its "
                             "conditions (spec 025, D5)")


@dataclass(frozen=True)
class _Found:
    """A set already solved by the update of the active set, valid."""
    mechs: tuple
    lam: np.ndarray
    got: LawUpdate


def _sign_at(law, m: Mechanism, s) -> float:
    return 1.0 if _plane(law.families[m.family], s)[1] >= 0.0 else -1.0


def _updated_sets(law, marks, s0, at, tol, tried, known):
    """The quick search before the ordered one (D5): from the mechanisms
    violated at sigma(0), the active set updated after each solution (the
    most negative multiplier out, an active shear of the wrong sign turned,
    the most violated mechanism in) until a solution is valid; it yields the
    valid one as a _Found, and stops on a set seen before or one it cannot
    solve (the ordered search of _candidates goes on from there)."""
    mechs = []
    for k, _f in enumerate(law.families):
        shear = Mechanism(k, "s", _sign_at(law, Mechanism(k, "s"), s0))
        for m in (shear, Mechanism(k, "t")):
            if _value(law, marks, m, s0, False) > tol:
                mechs.append(m)
    for _ in range(4 * MAX_FAMILIES * 3):
        key = tuple(sorted(mechs, key=lambda m: (m.family, m.kind, m.sign)))
        if not key or key in tried:
            return
        tried.add(key)
        found = _solve(law, marks, key, at, tol, known)
        if found is None:
            return
        lam, got = found
        s = got.stress
        if any(x < 0.0 for x in lam):
            mechs = [m for m, x in zip(key, lam) if x != min(lam)]
            continue
        wrong = [m for m in key if m.kind == "s" and m.sign * _plane(law.families[m.family],
                                                                     s)[1] < -tol]
        if wrong:
            mechs = [replace(m, sign=-m.sign) if m in wrong else m for m in key]
            continue
        outside = [(v, m) for m in _all_mechanisms(law)
                   if (v := _value(law, marks, m, s, False)) > tol
                   and not any(a.family == m.family and a.kind == m.kind for a in key)]
        if outside:
            _v, worst = max(outside, key=lambda vm: vm[0])
            if worst.kind == "s":
                worst = replace(worst, sign=_sign_at(law, worst, s))
            mechs = list(key) + [worst]
            continue
        yield _Found(key, lam, got)
        return


def _ordered(law: JointedRock, s, marks, tol):
    """_candidates, made only when the quick search did not end."""
    yield from _candidates(law, s, marks, tol)


def _candidates(law: JointedRock, s, marks, tol):
    """The tentative active sets in the order of D5."""
    options = []
    for k, f in enumerate(law.families):
        sn, tau = _plane(f, s)
        first = 1.0 if tau >= 0.0 else -1.0
        shear = [Mechanism(k, "s", first), Mechanism(k, "s", -first)]
        ten = Mechanism(k, "t")
        options.append([()] + [(m,) for m in shear] + [(ten,)] + [(m, ten) for m in shear])
    out = []
    for combo in itertools.product(*options):
        mechs = tuple(m for part in combo for m in part)
        if not mechs:
            continue
        idle = sum(1 for m in mechs if _value(law, marks, m, s, False) <= tol)
        mirrored = sum(1 for m in mechs if m.kind == "s"
                       and m.sign != (1.0 if _plane(law.families[m.family], s)[1] >= 0.0
                                      else -1.0))
        out.append(((len(mechs), idle, mirrored),
                    tuple(sorted(mechs, key=lambda m: (m.family, m.kind, m.sign)))))
    out.sort(key=lambda kv: kv[0])
    return [mechs for _key, mechs in out]


def _key(m: Mechanism) -> tuple:
    return (m.family, m.kind, m.sign if m.kind == "s" else 0.0)


def _solve(law, marks, mechs, at, tol, known=None):
    """(lambda, the matrix's update) with every mechanism of ``mechs`` on
    its surface, or None. ``known``: the multipliers of the sets solved
    before in the step, by mechanism, Newton's first guess (the corner of a
    plane found from its shear alone), and where this set's go."""
    known = {} if known is None else known
    found = _solve_from(law, marks, mechs, at, tol, [known.get(_key(m), 0.0) for m in mechs])
    if found is None and any(known.get(_key(m), 0.0) for m in mechs) and len(mechs) > 1:
        found = _solve_from(law, marks, mechs, at, tol, [0.0] * len(mechs))
    if found is not None:
        for m, x in zip(mechs, found[0]):
            if x > 0.0:
                known[_key(m)] = float(x)
    return found


def _solve_from(law, marks, mechs, at, tol, guess):
    """_solve from the first guess ``guess`` of the multipliers."""
    def residual(lam):
        got = at(lam, mechs)
        return np.array([_value(law, marks, m, got.stress, True) for m in mechs]), got

    try:
        r0, got = residual(np.zeros(len(mechs)))
    except ReturnMappingError:
        return None
    if len(mechs) == 1:
        if r0[0] <= tol:
            return None
        g = _gradient(law, marks, mechs[0], got.stress)
        slope = float(g @ np.array(got.tangent) @ _flow(law, mechs[0]))
        hi = 2.0 * r0[0] / slope if slope > 0.0 else 1e-6
        try:
            for _ in range(80):
                if residual(np.array([hi]))[0][0] < 0.0:
                    break
                hi *= 2.0
            else:
                return None
            lam = brentq(lambda x: residual(np.array([x]))[0][0], 0.0, hi,
                         xtol=1e-16 * max(hi, 1e-300), rtol=4.0 * np.finfo(float).eps,
                         maxiter=200)
            r, got = residual(np.array([lam]))
        except (ReturnMappingError, ValueError):
            return None
        return np.array([lam]), got
    lam = np.array(guess, dtype=float)
    try:
        r, got = residual(lam) if lam.any() else (r0, got)
    except ReturnMappingError:
        return None

    elastic = np.array(plane_strain_matrix(law.young, law.poisson))

    def jacobian(got, c=None):
        c = np.array(got.tangent) if c is None else c
        return np.array([[-float(_gradient(law, marks, a, got.stress) @ c @ _flow(law, b))
                          for b in mechs] for a in mechs])

    def step_of(jac, r):
        try:
            return np.linalg.solve(jac, -r)
        except np.linalg.LinAlgError:
            return None

    try:
        for _ in range(NEWTON_ITERATIONS):
            if np.max(np.abs(r)) <= tol:
                return lam, got
            size = np.max(np.abs(r))
            moved = False
            # the consistent Jacobian; where it is singular or its step does
            # not lower the residual (the matrix at its apex or on an edge
            # holds some direction), the elastic one, which moves the trial
            # out of the region of the matrix that holds it
            for c in (None, elastic):
                step = step_of(jacobian(got, c), r)
                if step is None:
                    continue
                for _half in range(HALVINGS + 1):
                    trial = lam + step
                    rt, gt = residual(trial)
                    if np.max(np.abs(rt)) < size:
                        moved = True
                        break
                    step = 0.5 * step
                if moved:
                    break
            if not moved:
                break
            lam, r, got = trial, rt, gt
    except ReturnMappingError:
        pass
    # Newton did not end (a singular Jacobian where the matrix holds some
    # direction, at its apex or an edge; a kink of its regions): the least
    # squares of the same equations with lambda >= 0 (trust region,
    # reflective), from the same guess, valid only if it finds a root
    return _least_squares(residual, jacobian, np.maximum(np.array(guess, dtype=float), 0.0), tol)


def _least_squares(residual, jacobian, x0, tol):
    """(lambda, the update) with |F(lambda)| <= tol by least squares on
    lambda >= 0, or None."""
    from scipy.optimize import least_squares
    memo = {}

    def fun(x):
        key = tuple(x)
        if key not in memo:
            memo[key] = residual(np.array(x))
        return memo[key][0]

    def jac(x):
        fun(x)
        return jacobian(memo[tuple(x)][1])

    try:
        out = least_squares(fun, x0, jac=jac, bounds=(0.0, np.inf), method="trf",
                            xtol=1e-15, ftol=1e-15, gtol=1e-15, max_nfev=400)
        r, got = residual(out.x)
    except (ReturnMappingError, ValueError):
        return None
    return (np.array(out.x), got) if np.max(np.abs(r)) <= tol else None


def _valid(law, marks, mechs, lam, s, tol) -> bool:
    """Box 16.3 (viii): every multiplier >= 0, every mechanism inside (|tau|
    for the shear), and the sign of tau of each active shear its own."""
    if any(x < 0.0 for x in lam):
        return False
    if any(_value(law, marks, m, s, False) > tol for m in _all_mechanisms(law)):
        return False
    for m in mechs:
        if m.kind == "s" and m.sign * _plane(law.families[m.family], s)[1] < -tol:
            return False
    return True


def _tangent(law, marks, mechs, got) -> np.ndarray:
    """C_m - C_m M (G C_m M)^-1 G C_m (the module's notes)."""
    c = np.array(got.tangent)
    g = np.array([_gradient(law, marks, m, got.stress) for m in mechs])
    mm = np.array([_flow(law, m) for m in mechs]).T
    a = g @ c @ mm
    try:
        return c - c @ mm @ np.linalg.solve(a, g @ c)
    except np.linalg.LinAlgError:
        return c - c @ mm @ np.linalg.pinv(a) @ g @ c


def _result(law: JointedRock, st, got, mechs, lam, tangent, marks) -> LawUpdate:
    """The update with the state of D12 and the mode of the point."""
    new = list(st)
    new[1] = float(got.mode)
    for k in range(law.count):
        new[FIRST + FAMILY_STATE * k + 3] = float(ELASTIC_MODE)
    mode = got.mode
    for m, x in zip(mechs, lam):
        at = FIRST + FAMILY_STATE * m.family
        f = law.families[m.family]
        if m.kind == "s":
            new[at + 1] += m.sign * x
            new[at + 2] += math.tan(f.law.psi) * x
            if new[at + 3] != OPEN:
                new[at + 3] = float(SLIPPING)
        else:
            new[at + 2] += x
            new[at + 3] = float(OPEN)
        mode |= JOINT
        if marks[m.family]:
            mode |= RESIDUAL
    region = got.region if not mechs else (
        got.region + "+" + ",".join(f"{m.family + 1}{m.kind}" for m in mechs))
    return LawUpdate(tuple(got.stress), tuple(new), mode, [list(r) for r in tangent], region)


# ------------------------------------------------------------ the rules
def jointed_rock_problems(law: JointedRock) -> list[str]:
    """Why the law is not a material (spec 025, D3, D7, D11): the rules of
    its matrix are the engine's for that law (engine/model.py)."""
    out = []
    if not isinstance(law.matrix, MATRICES):
        out.append("the matrix of a jointed rock is elastic, Mohr-Coulomb or Hoek-Brown")
    if getattr(law.matrix, "viscosity", 0.0):
        out.append("the matrix of a jointed rock has no viscous term (spec 011, D15)")
    if not 1 <= law.count <= MAX_FAMILIES or len(law.families) != law.count:
        out.append(f"a jointed rock has 1 to {MAX_FAMILIES} families of planes")
    for k, f in enumerate(law.families):
        where = f"family {k + 1}: "
        if not (isinstance(f.angle, (int, float)) and math.isfinite(f.angle)):
            out.append(where + "its inclination is a finite number")
        if f.law.criterion not in (jt.MOHR_COULOMB, jt.BARTON_BANDIS):
            out.append(where + "its planes need a strength: a Mohr-Coulomb or a Barton-Bandis "
                               "joint property, not an elastic one")
            continue
        out += [where + why for why in jt.law_problems(f.law)]
    return out


def reduced(law: JointedRock, factor: float, reduce_matrix) -> JointedRock:
    """``law`` with its strength reduced by ``factor`` (D9): the matrix by
    ``reduce_matrix`` (reference/reduction.py's rule of its law) and every
    family by the rule of its joint (joint.reduced, which keeps a family
    whose property is not marked to be reduced)."""
    return replace(law, matrix=reduce_matrix(law.matrix, factor),
                   families=tuple(replace(f, law=jt.reduced(f.law, factor))
                                  for f in law.families))


# ------------------------------------------------- the file of results
def families_data(law) -> list | None:
    """The families of a jointed rock as plain data (spec 025, D13: the
    file of results keeps them beside the row), or None for another law."""
    if not isinstance(law, JointedRock):
        return None
    return [{"angle": f.angle, "law": {k: getattr(f.law, k) for k in jt.JointLaw.__dataclass_fields__}}
            for f in law.families]


def with_families(law, data) -> JointedRock:
    """The law rebuilt from its row (no families) with ``families_data``."""
    return replace(law, families=tuple(Family(float(d["angle"]), jt.JointLaw(**d["law"]))
                                       for d in data))
