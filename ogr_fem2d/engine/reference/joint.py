# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The joints (spec 015, D2, D4, D6, D7; spec 053): an element of zero thickness between
two rows of coincident nodes, and the law of its points. The formulation,
with its sources and the convention, is in docs/motor/juntas.md; this module
is the reference, plain Python written to be read, and every variant of the
engine uses it (D13).

Sources:

* Vignollet, J., May, S. and de Borst, R. (2015). "On the numerical
  integration of isogeometric interface elements". Int. J. Numer. Meth.
  Engng 102(11), 1733-1749, §2: the jump [[u]] = u+ - u- interpolated from
  the nodes (Eqs. 14-15), the traction in the axes of the joint t = D [[u]]
  (Eqs. 6-8), the internal forces int M^T R^T t dGamma (Eq. 16) and the
  stiffness int M^T R^T D R M dGamma (Eq. 17); with Newton-Cotes integration
  every pair of nodes is uncoupled from the others (Eq. 19).
* Schellekens, J. C. J. and de Borst, R. (1993). "On the numerical
  integration of interface elements". Int. J. Numer. Meth. Engng 36, 43-66:
  with Gauss integration and a high stiffness the tractions oscillate; with
  Newton-Cotes (Lobatto) integration they do not.
* Lourenço, P. B. (1996). Computational strategies for masonry structures.
  Doctoral thesis, Delft University of Technology, §4.2, pp. 48-59, with
  the strengths fixed (no softening, h = 0): the tension cut-off f1 = sigma
  - sigma_t with an associated flow (Eqs. 4.3, 4.6) and its tangent (4.9);
  Coulomb friction f2 = |tau| + sigma tan(phi) - c (4.10) with the
  non-associated potential g2 = |tau| + sigma tan(psi) - c (4.13), its
  return (4.15)-(4.16) and its consistent tangent (4.18); the corner of the
  two (4.33)-(4.34). Tension positive, as the engine.
* Barton, N. and Choubey, V. (1977). "The shear strength of rock joints in
  theory and practice". Rock Mechanics 10, 1-54, Eq. (2), p. 4: tau =
  sigma_n tan(JRC log10(JCS / sigma_n) + phi_b), phi_r for phi_b in a
  weathered joint, and "arctan tau/sigma_n = 70 degrees is the suggested
  maximum allowable shear strength"; above sigma_n = JCS, phi_r (Hoek 2023,
  Practical Rock Engineering, ch. 4, p. 12).
* Cerfontaine, B., Dieudonné, A. C., Radu, J. P., Collin, F. and Charlier,
  R. (2015). "3D zero-thickness coupled interface finite element:
  Formulation and application". Computers and Geotechnics 69, 124-140, §3.1:
  the contact with a gap function (Eq. 2: no pressure while there is a gap)
  and its penalty (Eqs. 5-6); with no contact, no shear either.

The element (D2). A minus face with the nodes (a, b) or (a, b, m) and a plus
face with (a', b') or (a', b', m'), coincident, in the same order. s = (x_b
- x_a) / L, n = (-s_y, s_x): the plus face is on the left of a -> b. At pair
k the jump [[u]] = u+ - u- has d_n = n . [[u]] (positive when it opens) and
d_s = s . [[u]]. With Newton-Cotes integration at the nodes (Eq. 19 of
Vignollet et al.) pair k is one point of the law, with weight w_k = L/2 (1,
1) or L/2 (1/3, 4/3, 1/3) (Simpson), and its traction t = (sigma_n, tau)
gives the forces f+ = w (sigma_n n + tau s) and f- = -f+; its stiffness is
w B^T D B with B = [n^T; s^T] [-I, I] on the four dofs of the pair. A pair
whose two nodes are one (a closed tip) has no jump and adds nothing.

A CURVED side (spec 016: the wall of a tunnel, an arc whose middle node is
on it): the side is the quadratic x(eta) = sum N_a(eta) x_a of its three
nodes (corners at eta = -1 and 1, the middle one at 0), and at pair k the
axes are those of its tangent x'(eta_k) (s along it, n turned to the left)
and its weight the Simpson one times |x'(eta_k)|: the rotation R of
Vignollet et al. (Eqs. 16-17) taken at each point of the rule, as their
curved (isogeometric) interfaces. A side whose middle node is at the middle
of its corners is the straight one above, with its numbers.

The laws (D4, D6), from the state at the start of the step with the
increment of the jump of the whole step (de Souza Neto et al. 2008, Box
4.2, as the points of the triangles): the trial t = t0 + diag(kn, ks) dd.

* elastic: t = t_trial, D = diag(kn, ks);
* Mohr-Coulomb (Lourenço, h = 0): the Coulomb return alone (4.15), if it
  ends at sigma <= sigma_t, with the tangent (4.18); else the tension return
  alone (4.6), if it ends inside Coulomb, with the tangent diag(0, ks)
  (4.9); else the corner (4.33): sigma = sigma_t, |tau| = c - sigma_t
  tan(phi), with no stiffness. Limits: c >= 0, 0 <= psi <= phi < 90
  degrees, 0 <= sigma_t <= c / tan(phi);
* Barton-Bandis: f2 = |tau| - tau_B(sigma') / F, sigma' = -sigma, tau_B =
  sigma' tan(min(phi_r + JRC log10(JCS / sigma'), phi_max)) for 0 < sigma'
  <= JCS, sigma' tan(phi_r) above JCS, nought in tension; F is the strength
  reduction of the SSR (D11; 1 otherwise). The potential g2 of Lourenço with
  psi. The direction of the return, D (tan psi, sgn tau), is fixed, so the
  multiplier comes from a scalar Newton iteration (monotone: d tau_B /
  d sigma' > 0 with phi_max <= 70 degrees and JRC <= 20) and the consistent
  tangent is the continuum one at the end point, D - (D m)(n^T D) /
  (n^T D m), n = (d tau_B / d sigma' / F, sgn tau); for Mohr-Coulomb the
  same expression is (4.18). No tension: in tension, the corner at the
  origin, with no stiffness;
* the residual (D7): a MARK of the point; marked, the residual strengths
  (c_r, phi_r, sigma_t_r; in Barton-Bandis JRC = 0, tau = sigma' tan(phi_r)).
  An unmarked point that ends a step on its surface REACHES it: when it has
  a residual, the solver marks it and solves the step again (the brittle
  drop of spec 008, D5 bis; that of the bolts, spec 014, D4); when it has
  none it is perfectly plastic.

The open joint (spec 053). A point whose return ends on the tension cut-off
or on the corner OPENS: it holds nothing (sigma = tau = 0, no stiffness) and
keeps its GAP g = sigma_tr / kn >= 0, the distance between its faces once the
spring kn has given back what it held. While g > 0 the trial crosses the gap
first, sigma_tr = sigma_0 + kn (g + dd_n): positive, the faces do not touch
and it goes on open (whatever sigma_t, for nothing is joined any more); from
0 down they touch, g = 0, and the return is the one above with its whole
strength, c, phi and sigma_t, or the residual ones of a marked point (D5: the
owner's decision of 2026-12-30; no source read settles whether the cohesion
comes back). Lourenço takes the opening as plastic, a permanent
displacement, and with h = 0 the corner keeps c - sigma_t tan(phi) of shear:
until v0.0.192 an open joint held it, and took compression as soon as it
moved back. In the step that closes the joint, all its slip counts as made in
contact (the backward Euler of the rest). An elastic joint, one before its
stage of "slips from" and one with kn = 0 have no contact to lose (D8).

The closure of Bandis (spec 042, D16). With a largest closure delta_m
(``max_closure``) the normal stiffness grows as the joint closes: Jaeger,
Cook and Zimmerman (2007), Eqs. (12.18)-(12.20), p. 370, after Bandis,
Lumsden and Barton (1983): with delta the closure and sigma' the compression

    sigma' = kn delta / (1 - delta / delta_m),
    delta = sigma' delta_m / (sigma' + kn delta_m),
    d sigma' / d delta = kn / (1 - delta / delta_m)^2,

kn being the stiffness of the joint with no stress. Past ``CLOSED`` of
delta_m the curve goes on straight with its tangent there: the stress is not
defined from delta_m on, and an iteration may step over it. In tension it is
straight with kn. The elastic part of the jump is e = -delta, got back from
the stress of the state, so a joint that enters with a stress is closed by it
already. Slipping with dilatancy the joint closes as it slips: sigma =
N(e_tr - dl tan psi), and the multiplier comes from the scalar equation
|tau_tr| - ks dl - S(-sigma) = 0, S the strength of either criterion, by the
Newton of Barton-Bandis; its tangent is that one with the stiffness at the
end. Without ``max_closure`` the law is the linear one, with its numbers.

The state of a point: (sigma_n, tau, mark, d_n, d_s, d_s plastic, mode, g),
with mode 0 elastic, 1 slipping, 2 open.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

from .reduction import angle

#: the size of the state of a point
STATE = 8
#: the modes of a point
ELASTIC_MODE, SLIPPING, OPEN = 0, 1, 2
#: the criteria (spec 015, D1, D6)
ELASTIC, MOHR_COULOMB, BARTON_BANDIS = "elastic", "mohr_coulomb", "barton_bandis"
CRITERIA = (ELASTIC, MOHR_COULOMB, BARTON_BANDIS)
#: Barton and Choubey (1977), p. 4: the suggested maximum of arctan(tau / sigma_n)
MAX_ANGLE = math.radians(70.0)
#: the Newton-Cotes weights on [-1, 1] at the nodes, in the order of the
#: nodes of a face (corners, then the middle one): trapezoid and Simpson
WEIGHTS = {2: (1.0, 1.0), 3: (1.0 / 3.0, 1.0 / 3.0, 4.0 / 3.0)}
_LN10 = math.log(10.0)
#: the fraction of the largest closure the hyperbola of Bandis is followed to
CLOSED = 0.999


@dataclass(frozen=True)
class JointLaw:
    """The law of a joint (spec 015, D6, D7), in the engine's units: the
    stiffnesses kn and ks (stress per unit of jump); the criterion; for
    Mohr-Coulomb c, phi and psi (radians) and the tension cut-off sigma_t,
    and the residual c, phi and sigma_t (all three or none: perfectly
    plastic); for Barton-Bandis JRC, JCS, phi_r and phi_max (radians), psi,
    whether it has a residual (JRC = 0), and the factor F its strength is
    divided by in a trial of the strength reduction (D11); whether the
    strength reduction reduces it (``ssr``, D11)."""
    kn: float
    ks: float
    criterion: str = ELASTIC
    cohesion: float = 0.0
    phi: float = 0.0
    psi: float = 0.0
    tension: float = 0.0
    residual_cohesion: float | None = None
    residual_phi: float | None = None
    residual_tension: float | None = None
    jrc: float = 0.0
    jcs: float = 0.0
    phi_r: float = 0.0
    max_angle: float = MAX_ANGLE
    residual: bool = False
    reduction: float = 1.0
    #: whether a trial of the strength reduction reduces it (D11)
    ssr: bool = True
    #: the largest closure of Bandis (spec 042, D16); None: kn constant
    max_closure: float | None = None

    @property
    def stress_dependent(self) -> bool:
        """Its elastic stiffness changes with the stress."""
        return self.max_closure is not None

    @property
    def has_residual(self) -> bool:
        if self.criterion == MOHR_COULOMB:
            return self.residual_cohesion is not None
        return self.criterion == BARTON_BANDIS and self.residual


def _finite(*values) -> bool:
    return all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
               for v in values)


def law_problems(law: JointLaw) -> list[str]:
    """Why a joint law is not valid (empty when it is)."""
    out = []
    if not (_finite(law.kn, law.ks) and law.kn >= 0.0 and law.ks >= 0.0):
        out.append("the stiffnesses kn and ks are numbers from 0")
    if law.max_closure is not None and not (_finite(law.max_closure) and law.max_closure > 0.0):
        out.append("the largest closure is a number above 0")
    if law.criterion not in CRITERIA:
        out.append(f"the criterion {law.criterion!r} is not one of {CRITERIA}")
        return out
    if law.criterion == MOHR_COULOMB:
        out += _mohr_coulomb_problems(law.cohesion, law.phi, law.psi, law.tension, "")
        residual = (law.residual_cohesion, law.residual_phi, law.residual_tension)
        if any(v is not None for v in residual):
            if any(v is None for v in residual):
                out.append("the residual needs c, phi and sigma_t")
            else:
                out += _mohr_coulomb_problems(law.residual_cohesion, law.residual_phi, law.psi,
                                              law.residual_tension, "residual ")
                if _finite(*residual, law.cohesion, law.phi, law.tension) and (
                        law.residual_cohesion > law.cohesion or law.residual_phi > law.phi
                        or law.residual_tension > law.tension):
                    out.append("the residual values are not above the peak ones")
    elif law.criterion == BARTON_BANDIS:
        if not (_finite(law.jrc) and 0.0 <= law.jrc <= 20.0):
            out.append("JRC is from 0 to 20")
        if not (_finite(law.jcs) and law.jcs > 0.0):
            out.append("JCS is a number above 0")
        if not (_finite(law.phi_r, law.max_angle)
                and 0.0 <= law.phi_r < law.max_angle <= MAX_ANGLE):
            out.append("phi_r and phi_max are 0 <= phi_r < phi_max <= 70 degrees")
        if not (_finite(law.psi) and 0.0 <= law.psi <= law.phi_r):
            out.append("psi is from 0 to phi_r")
        if not isinstance(law.residual, bool):
            out.append("whether it has a residual is true or false")
    if not (_finite(law.reduction) and law.reduction > 0.0):
        out.append("the reduction factor is a number above 0")
    if not isinstance(law.ssr, bool):
        out.append("whether the strength reduction reduces it is true or false")
    return out


def _mohr_coulomb_problems(c, phi, psi, tension, which: str) -> list[str]:
    out = []
    if not (_finite(c) and c >= 0.0):
        out.append(f"the {which}cohesion is a number from 0")
    if not (_finite(phi, psi) and 0.0 <= psi <= phi < 0.5 * math.pi):
        out.append(f"the {which}angles are 0 <= psi <= phi < 90 degrees")
        return out
    if not _finite(tension) or tension < 0.0:
        out.append(f"the {which}tension cut-off is a number from 0")
    elif _finite(c) and phi > 0.0 and tension > c / math.tan(phi) * (1.0 + 1e-12):
        out.append(f"the {which}tension cut-off is not above c / tan(phi), the apex")
    return out


# ---------------------------------------------------------------- the laws
@dataclass(frozen=True)
class LawResult:
    """The traction of a point after its return, its tangent
    ((d sigma/d d_n, d sigma/d d_s), (d tau/d d_n, d tau/d d_s)), its mode
    and the size of the plastic slip of the step (the multiplier of g2)."""
    sigma: float
    tau: float
    tangent: tuple[tuple[float, float], tuple[float, float]]
    mode: int
    slip: float = 0.0


def _sign(x: float) -> float:
    return 1.0 if x >= 0.0 else -1.0


def _elastic(kn, ks, sigma, tau) -> LawResult:
    return LawResult(sigma, tau, ((kn, 0.0), (0.0, ks)), ELASTIC_MODE)


_ZERO = ((0.0, 0.0), (0.0, 0.0))


def mohr_coulomb(kn, ks, c, phi, psi, sigma_t, sigma_tr, tau_tr) -> LawResult:
    """The return of Lourenço (1996), §4.2, with no softening."""
    tphi, tpsi = math.tan(phi), math.tan(psi)
    f1 = sigma_tr - sigma_t
    f2 = abs(tau_tr) + sigma_tr * tphi - c
    if f1 <= 0.0 and f2 <= 0.0:
        return _elastic(kn, ks, sigma_tr, tau_tr)
    sgn = _sign(tau_tr)
    if f2 > 0.0:
        # Coulomb alone (4.15): the multiplier of (4.16) with h2 = 0
        den = ks + kn * tphi * tpsi
        if den > 0.0:
            dl = f2 / den
            sigma = sigma_tr - dl * kn * tpsi
            if sigma <= sigma_t and dl * ks <= abs(tau_tr):
                tau = tau_tr - dl * ks * sgn
                # the consistent tangent (4.18) with h2 = 0
                t = ((kn * ks / den, -kn * ks * tpsi * sgn / den),
                     (-kn * ks * tphi * sgn / den, kn * tphi * tpsi * ks / den))
                return LawResult(sigma, tau, t, SLIPPING, dl)
    if f1 > 0.0:
        # the tension cut-off alone (4.6), its tangent (4.9) with h1 = 0
        if abs(tau_tr) + sigma_t * tphi - c <= 0.0:
            return LawResult(sigma_t, tau_tr, ((0.0, 0.0), (0.0, ks)), OPEN)
    # the corner (4.33): both active, the traction fixed
    limit = max(c - sigma_t * tphi, 0.0)
    slip = (abs(tau_tr) - limit) / ks if ks > 0.0 else 0.0
    return LawResult(sigma_t, sgn * limit, _ZERO, OPEN, max(slip, 0.0))


def barton_strength(sigma_n: float, law: JointLaw, marked: bool) -> tuple[float, float]:
    """(tau_B, d tau_B / d sigma'), sigma' = sigma_n compression positive,
    divided by the reduction factor (D11); nought in tension."""
    if sigma_n <= 0.0:
        return 0.0, 0.0
    jrc = 0.0 if marked else law.jrc
    if sigma_n >= law.jcs or jrc == 0.0:
        t = math.tan(law.phi_r)
        return sigma_n * t / law.reduction, t / law.reduction
    a = law.phi_r + math.radians(jrc * math.log10(law.jcs / sigma_n))
    if a >= law.max_angle:
        t = math.tan(law.max_angle)
        return sigma_n * t / law.reduction, t / law.reduction
    t = math.tan(a)
    slope = t - math.radians(jrc) / _LN10 * (1.0 + t * t)
    return sigma_n * t / law.reduction, slope / law.reduction


def closing_stress(law: JointLaw, e: float) -> tuple[float, float]:
    """(sigma, d sigma / d e) of the elastic part ``e`` of the normal jump,
    tension positive (spec 042, D16)."""
    if law.max_closure is None or e >= 0.0:
        return law.kn * e, law.kn
    x = -e / law.max_closure
    if x < CLOSED:
        return law.kn * e / (1.0 - x), law.kn / (1.0 - x) ** 2
    k = law.kn / (1.0 - CLOSED) ** 2
    at = CLOSED * law.max_closure
    return -law.kn * at / (1.0 - CLOSED) + k * (e + at), k


def closing_jump(law: JointLaw, sigma: float) -> float:
    """The elastic part of the normal jump that holds ``sigma``: the inverse
    of ``closing_stress``."""
    if law.kn == 0.0:
        return 0.0
    if law.max_closure is None or sigma >= 0.0:
        return sigma / law.kn
    at = CLOSED * law.max_closure
    last = law.kn * at / (1.0 - CLOSED)
    if -sigma <= last:
        return sigma * law.max_closure / (law.kn * law.max_closure - sigma)
    return -at + (sigma + last) * (1.0 - CLOSED) ** 2 / law.kn


def _closing_slip(law: JointLaw, e_tr: float, tau_tr: float, strength) -> LawResult | None:
    """The return by slip of a joint that closes as Bandis's: dl from |tau_tr|
    - ks dl - S(-sigma(e_tr - dl tan psi)) = 0; ``strength`` gives (S, dS /
    d sigma'). None when there is none with |tau| >= 0."""
    ks, tpsi, sgn = law.ks, math.tan(law.psi), _sign(tau_tr)
    if ks <= 0.0:
        return None
    lo, hi, dl = 0.0, abs(tau_tr) / ks, 0.0
    if strength(-closing_stress(law, e_tr - hi * tpsi)[0])[0] < 0.0:
        return None
    for _ in range(200):
        sigma, k = closing_stress(law, e_tr - dl * tpsi)
        s, slope = strength(-sigma)
        g = abs(tau_tr) - dl * ks - s
        if abs(g) <= 1e-13 * max(abs(tau_tr), 1e-300):
            break
        if g > 0.0:
            lo = dl
        else:
            hi = dl
        dg = -ks - slope * k * tpsi
        step = dl - g / dg if dg < 0.0 else 0.5 * (lo + hi)
        dl = step if lo < step < hi else 0.5 * (lo + hi)
    sigma, k = closing_stress(law, e_tr - dl * tpsi)
    _s, slope = strength(-sigma)
    den = slope * k * tpsi + ks
    t = ((k - k * tpsi * slope * k / den, -k * tpsi * sgn * ks / den),
         (-ks * sgn * slope * k / den, ks - ks * ks / den))
    return LawResult(sigma, tau_tr - dl * ks * sgn, t, SLIPPING, dl)


def _closing(law: JointLaw, marked: bool, e_tr: float, tau_tr: float) -> LawResult:
    """The return of a joint with the closure of Bandis (spec 042, D16)."""
    sigma_tr, k = closing_stress(law, e_tr)
    if law.criterion == MOHR_COULOMB:
        c, phi, sigma_t = ((law.residual_cohesion, law.residual_phi, law.residual_tension)
                           if marked else (law.cohesion, law.phi, law.tension))
        tphi = math.tan(phi)
        strength = lambda sn: (c + sn * tphi, tphi)                         # noqa: E731
    else:
        sigma_t = 0.0
        strength = lambda sn: barton_strength(sn, law, marked)              # noqa: E731
    if sigma_tr <= sigma_t and abs(tau_tr) <= strength(-sigma_tr)[0]:
        return _elastic(k, law.ks, sigma_tr, tau_tr)
    if abs(tau_tr) > strength(-sigma_tr)[0]:
        r = _closing_slip(law, e_tr, tau_tr, strength)
        if r is not None and r.sigma <= sigma_t and (law.criterion == MOHR_COULOMB
                                                     or sigma_tr < 0.0):
            return r
    # the tension cut-off or the corner: the point opens (``update_point``)
    return LawResult(sigma_t, 0.0, _ZERO, OPEN)


def barton_bandis(law: JointLaw, marked: bool, sigma_tr, tau_tr) -> LawResult:
    """The return of Barton-Bandis with the potential of Lourenço."""
    kn, ks, tpsi = law.kn, law.ks, math.tan(law.psi)
    strength, _ = barton_strength(-sigma_tr, law, marked)
    if sigma_tr <= 0.0 and abs(tau_tr) <= strength:
        return _elastic(kn, ks, sigma_tr, tau_tr)
    sgn = _sign(tau_tr)
    if sigma_tr < 0.0 and ks > 0.0:
        # g(dl) = |tau_tr| - dl ks - tau_B(-sigma_tr + dl kn tan psi): from
        # g(0) > 0 down to g(|tau_tr| / ks) <= 0; Newton, kept in the bracket
        lo, hi = 0.0, abs(tau_tr) / ks
        dl = 0.0
        for _ in range(200):
            sn = -(sigma_tr - dl * kn * tpsi)
            tb, slope = barton_strength(sn, law, marked)
            g = abs(tau_tr) - dl * ks - tb
            if abs(g) <= 1e-13 * max(abs(tau_tr), 1e-300):
                break
            if g > 0.0:
                lo = dl
            else:
                hi = dl
            dg = -ks - slope * kn * tpsi
            step = dl - g / dg if dg < 0.0 else 0.5 * (lo + hi)
            dl = step if lo < step < hi else 0.5 * (lo + hi)
        sigma = sigma_tr - dl * kn * tpsi
        tau = tau_tr - dl * ks * sgn
        _tb, slope = barton_strength(-sigma, law, marked)
        # D - (D m)(n^T D) / (n^T D m), m = (tan psi, sgn), n = (slope, sgn)
        dm = (kn * tpsi, ks * sgn)
        nd = (slope * kn, sgn * ks)
        den = nd[0] * tpsi + nd[1] * sgn
        t = ((kn - dm[0] * nd[0] / den, -dm[0] * nd[1] / den),
             (-dm[1] * nd[0] / den, ks - dm[1] * nd[1] / den))
        return LawResult(sigma, tau, t, SLIPPING, dl)
    # in tension (or no shear stiffness): the corner at the origin
    slip = abs(tau_tr) / ks if ks > 0.0 else 0.0
    return LawResult(0.0, 0.0, _ZERO, OPEN, slip)


def _open(ks: float, tau_tr: float) -> LawResult:
    """A point whose faces do not touch: nothing on it, and all its shear
    movement is slip (spec 053, D1)."""
    return LawResult(0.0, 0.0, _ZERO, OPEN, abs(tau_tr) / ks if ks > 0.0 else 0.0)


def update_point(law: JointLaw, state, dn: float, ds: float, elastic: bool) -> tuple:
    """(LawResult, new state, reached) of a point from ``state`` with the
    increment (dn, ds) of its jump; ``elastic``: the strength does not act
    (before its stage of "slips from", D7). A state with no gap (seven
    values, those of a file before v0.0.196) is that of touching faces."""
    sigma0, tau0, mark = state[0], state[1], state[2] != 0.0
    elastic = elastic or law.criterion == ELASTIC
    gap = 0.0 if elastic or len(state) < STATE else state[7]
    # an open point crosses its gap before it takes any compression
    sigma_tr, tau_tr = sigma0 + law.kn * (gap + dn), tau0 + law.ks * ds
    kn = law.kn
    if law.max_closure is not None:                      # the closure of Bandis (spec 042)
        e_tr = closing_jump(law, sigma0) + gap + dn
        sigma_tr, kn = closing_stress(law, e_tr)
    if elastic:
        r = _elastic(kn, law.ks, sigma_tr, tau_tr)
    elif gap > 0.0 and sigma_tr > 0.0:
        r = _open(law.ks, tau_tr)
    elif law.max_closure is not None and law.kn > 0.0:
        r = _closing(law, mark, e_tr, tau_tr)
    elif law.criterion == MOHR_COULOMB:
        if mark:
            r = mohr_coulomb(law.kn, law.ks, law.residual_cohesion, law.residual_phi, law.psi,
                             law.residual_tension, sigma_tr, tau_tr)
        else:
            r = mohr_coulomb(law.kn, law.ks, law.cohesion, law.phi, law.psi, law.tension,
                             sigma_tr, tau_tr)
    else:
        r = barton_bandis(law, mark, sigma_tr, tau_tr)
    gap = 0.0
    if r.mode == OPEN and law.kn > 0.0:
        r, gap = _open(law.ks, tau_tr), max(sigma_tr, 0.0) / law.kn
    reached = r.mode != ELASTIC_MODE and not mark and law.has_residual
    # the plastic slip, along s with the sign of the trial shear (dg/dtau = sgn tau)
    plastic = state[5] + _sign(tau_tr) * r.slip
    new = (r.sigma, r.tau, 1.0 if mark else 0.0, state[3] + dn, state[4] + ds, plastic,
           float(r.mode), gap)
    return r, new, reached


# ------------------------------------------------------------- an element
@dataclass(frozen=True)
class SystemJoint:
    """A joint element in the system of a stage: the dofs (x, y) of the
    nodes of its minus face and of its plus face, in the same order (corners,
    then the middle one), the coordinates of its two corners, its law,
    whether its strength acts in the stage (D7), and the factor the SHEAR
    part of its forces and of its stiffness is multiplied by (spec 016, D7:
    the shaft of a pile, perimeter / (2 S); the normal part stays whole, a
    wall in plane strain, so sigma_n follows the ground's: decision of the
    owner of 2026-12-08, case 036; its tractions and jumps are not changed)."""
    minus: tuple[tuple[int, int], ...]
    plus: tuple[tuple[int, int], ...]
    start: tuple[float, float]
    end: tuple[float, float]
    law: JointLaw
    elastic: bool = False
    scale: float = 1.0
    #: the middle node of a CURVED side (three nodes, the middle one off the
    #: middle of its corners): None for a straight one
    middle: tuple[float, float] | None = None

    @property
    def length(self) -> float:
        return math.hypot(self.end[0] - self.start[0], self.end[1] - self.start[1])

    @property
    def axes(self) -> tuple[tuple[float, float], tuple[float, float]]:
        """(s, n): s from the first corner to the second, n turned 90
        degrees to the left."""
        L = self.length
        s = ((self.end[0] - self.start[0]) / L, (self.end[1] - self.start[1]) / L)
        return s, (-s[1], s[0])

    @property
    def weights(self) -> tuple[float, ...]:
        """The Newton-Cotes weights of its pairs, times L / 2; on a curved
        side, times |x'(eta_k)|."""
        if self.middle is not None:
            return tuple(w * j for w, (_s, _n, j) in
                         zip(WEIGHTS[3], curved_axes(self.start, self.end, self.middle)))
        return tuple(0.5 * self.length * w for w in WEIGHTS[len(self.minus)])

    def pair_axes(self) -> list[tuple[tuple[float, float], tuple[float, float]]]:
        """(s, n) of every pair: the side's, or the tangent's on a curved
        side."""
        if self.middle is not None:
            return [(s, n) for s, n, _j in curved_axes(self.start, self.end, self.middle)]
        return [self.axes] * len(self.minus)


@dataclass(frozen=True)
class SystemSegment:
    """A stretch of an XFEM joint in the system of a stage (spec 031, D6,
    D7): the dofs (x, y) of the k nodes of the part on its right (minus) and
    of the part on its left (plus); the shape functions of each part's
    element at its points (one tuple of k values per point: its two ends,
    then its middle with six-node triangles), so that the jump at a point is
    sum_a N_a+ u_a+ - sum_a N_a- u_a- (Wells 2001, Eq. 5.20; Belytschko et
    al. 2001, Eq. 58); its ends, its law and whether its strength acts. The
    Newton-Cotes weights of the joint elements (D6): L/2 (1, 1), or L/2
    (1/3, 1/3, 4/3) with the middle."""
    minus: tuple[tuple[int, int], ...]
    plus: tuple[tuple[int, int], ...]
    minus_shapes: tuple[tuple[float, ...], ...]
    plus_shapes: tuple[tuple[float, ...], ...]
    start: tuple[float, float]
    end: tuple[float, float]
    law: JointLaw
    elastic: bool = False
    scale: float = 1.0
    middle: None = None

    @property
    def shapes(self) -> tuple:
        return self.minus_shapes, self.plus_shapes

    @property
    def length(self) -> float:
        return math.hypot(self.end[0] - self.start[0], self.end[1] - self.start[1])

    @property
    def axes(self) -> tuple[tuple[float, float], tuple[float, float]]:
        L = self.length
        s = ((self.end[0] - self.start[0]) / L, (self.end[1] - self.start[1]) / L)
        return s, (-s[1], s[0])

    @property
    def weights(self) -> tuple[float, ...]:
        return tuple(0.5 * self.length * w for w in WEIGHTS[len(self.minus_shapes)])

    def pair_axes(self) -> list[tuple[tuple[float, float], tuple[float, float]]]:
        return [self.axes] * len(self.minus_shapes)


#: eta of the nodes of a side of three, in the order corners then middle
_ETAS = (-1.0, 1.0, 0.0)


def curved_axes(start, end, middle) -> list[tuple[tuple[float, float], tuple[float, float], float]]:
    """(s, n, |x'|) at the nodes of the quadratic side through ``start``
    (eta = -1), ``end`` (1) and ``middle`` (0), in the order of the nodes."""
    out = []
    for eta in _ETAS:
        d0, d1, dm = eta - 0.5, eta + 0.5, -2.0 * eta
        tx = d0 * start[0] + d1 * end[0] + dm * middle[0]
        ty = d0 * start[1] + d1 * end[1] + dm * middle[1]
        j = math.hypot(tx, ty)
        sx, sy = tx / j, ty / j
        out.append(((sx, sy), (-sy, sx), j))
    return out


@dataclass(frozen=True)
class PointResult:
    """The response of a pair of nodes to the increment of a step: its
    traction, its jump (totals), its plastic slip, its mode, its state, and
    whether it reached its peak unmarked (the brittle drop)."""
    sigma: float
    tau: float
    d_n: float
    d_s: float
    plastic_slip: float
    mode: int
    marked: bool
    state: tuple[float, ...]
    reached: bool

    @property
    def plastic(self) -> bool:
        return self.mode != ELASTIC_MODE


class _Element:
    """What the iterations need of a joint element, computed once: its dofs
    and, per pair, the rows of d_n and d_s on them and its weight."""

    def __init__(self, j: SystemJoint):
        self.joint = j
        self.dofs = sorted({d for pair in (*j.minus, *j.plus) for d in pair})
        where = {d: k for k, d in enumerate(self.dofs)}
        self.rows = []
        if isinstance(j, SystemSegment):
            # the jump interpolated from the two parts (spec 031, D7)
            for nm, np_, w, (s, n) in zip(j.minus_shapes, j.plus_shapes, j.weights,
                                          j.pair_axes()):
                rn = [0.0] * len(self.dofs)
                rs = [0.0] * len(self.dofs)
                for pairs, shapes, sign in ((j.minus, nm, -1.0), (j.plus, np_, 1.0)):
                    for (dx, dy), na in zip(pairs, shapes):
                        rn[where[dx]] += sign * na * n[0]
                        rs[where[dx]] += sign * na * s[0]
                        rn[where[dy]] += sign * na * n[1]
                        rs[where[dy]] += sign * na * s[1]
                same = not any(abs(v) > 1e-14 for v in (*rn, *rs))
                self.rows.append((rn, rs, w, same))
            return
        for (mx, my), (px, py), w, (s, n) in zip(j.minus, j.plus, j.weights, j.pair_axes()):
            rn = [0.0] * len(self.dofs)
            rs = [0.0] * len(self.dofs)
            same = (mx, my) == (px, py)
            if not same:
                for d, sign in ((mx, -1.0), (px, 1.0)):
                    rn[where[d]] += sign * n[0]
                    rs[where[d]] += sign * s[0]
                for d, sign in ((my, -1.0), (py, 1.0)):
                    rn[where[d]] += sign * n[1]
                    rs[where[d]] += sign * s[1]
            self.rows.append((rn, rs, w, same))

    def update(self, states, du):
        """(results, internal forces on its dofs, tangent row-major)."""
        j = self.joint
        de = [du[d] for d in self.dofs]
        m = len(self.dofs)
        force = [0.0] * m
        k = [0.0] * (m * m)
        results = []
        sc = j.scale                         # the shear only (spec 016, D7)
        for (rn, rs, w, same), st in zip(self.rows, states):
            dn = sum(a * b for a, b in zip(rn, de))
            ds = sum(a * b for a, b in zip(rs, de))
            r, new, reached = update_point(j.law, st, dn, ds, j.elastic)
            results.append(PointResult(r.sigma, r.tau, new[3], new[4], new[5], r.mode,
                                       new[2] != 0.0, new, reached))
            if same:
                continue
            for i in range(m):
                force[i] += w * (rn[i] * r.sigma + sc * rs[i] * r.tau)
            (a, b), (c, d) = r.tangent
            for i in range(m):
                gi_n, gi_s = rn[i], rs[i]
                if not (gi_n or gi_s):
                    continue
                for jj in range(m):
                    # w (rn_i, sc rs_i) D (rn_j, rs_j)^T
                    k[i * m + jj] += w * (gi_n * (a * rn[jj] + b * rs[jj])
                                          + sc * gi_s * (c * rn[jj] + d * rs[jj]))
        return results, force, k


def elastic_law(law: JointLaw) -> JointLaw:
    """The law with no strength: its elastic stiffness."""
    return JointLaw(law.kn, law.ks, max_closure=law.max_closure)


def reduced(law: JointLaw, factor: float) -> JointLaw:
    """``law`` with its strength reduced by ``factor`` in a trial of the
    strength reduction (D11), when it is marked to be (``ssr``): Mohr-Coulomb
    by the rules of the materials (reference/reduction.py: c / F,
    arctan(tan phi / F), psi as phi, sigma_t / max(F, 1), the residual the
    same); Barton-Bandis with its strength divided by F at every sigma_n and
    psi as phi; an elastic one, itself. F = 1 gives the law itself."""
    if factor == 1.0 or not law.ssr or law.criterion == ELASTIC:
        return law
    if law.criterion == BARTON_BANDIS:
        return replace(law, reduction=law.reduction * factor, psi=angle(law.psi, factor))
    tf = max(factor, 1.0)
    changes = {"cohesion": law.cohesion / factor, "phi": angle(law.phi, factor),
               "psi": angle(law.psi, factor), "tension": law.tension / tf}
    if law.residual_cohesion is not None:
        changes.update(residual_cohesion=law.residual_cohesion / factor,
                       residual_phi=angle(law.residual_phi, factor),
                       residual_tension=law.residual_tension / tf)
    return replace(law, **changes)


# ------------------------------------------------- the joints of a system
@dataclass
class JointsUpdate:
    """What the joint elements give back for a displacement increment of a
    step: their internal forces in the system, the values of their tangent
    in the order of ``Joints.pattern``, the state of every element (a list
    of the states of its pairs) and the results of their pairs."""
    forces: list[float]
    values: list[float]
    states: list[list[tuple[float, ...]]]
    results: list[list[PointResult]]

    @property
    def plastic(self) -> bool:
        return any(r.plastic for rs in self.results for r in rs)

    @property
    def reached(self) -> list[tuple[int, int]]:
        """(element, pair) of the pairs that reached their peak unmarked."""
        return [(e, k) for e, rs in enumerate(self.results) for k, r in enumerate(rs)
                if r.reached]


class Joints:
    """The joint elements of a stage's system (spec 015, D13): the
    reference's routines for every variant, the shape of bolt.Bolts."""

    def __init__(self, joints: tuple[SystemJoint, ...], n_dofs: int):
        self.elements = [_Element(j) for j in joints]
        self.n_dofs = n_dofs

    def zero_states(self) -> list[list[tuple[float, ...]]]:
        return [[(0.0,) * STATE for _r in e.rows] for e in self.elements]

    def pattern(self) -> tuple[list[int], list[int]]:
        rows, cols = [], []
        for e in self.elements:
            for i in e.dofs:
                for j in e.dofs:
                    rows.append(i)
                    cols.append(j)
        return rows, cols

    def update(self, states, du) -> JointsUpdate:
        f = [0.0] * self.n_dofs
        values: list[float] = []
        out_states, results = [], []
        for e, s0 in zip(self.elements, states):
            rs, fe, ke = e.update(s0, du)
            for d, v in zip(e.dofs, fe):
                f[d] += v
            values.extend(ke)
            out_states.append([r.state for r in rs])
            results.append(rs)
        return JointsUpdate(f, values, out_states, results)

    def internal_forces(self, states) -> list[float]:
        return self.update(states, [0.0] * self.n_dofs).forces

    def elastic_values(self) -> list[float]:
        """The values of their elastic stiffness, in the order of
        ``pattern``."""
        values: list[float] = []
        for e in self.elements:
            j = e.joint
            el = _Element(replace(j, law=elastic_law(j.law), elastic=True))
            values.extend(el.update([(0.0,) * STATE] * len(el.rows), [0.0] * self.n_dofs)[2])
        return values

    @staticmethod
    def marked(states, pairs: list[tuple[int, int]]):
        """``states`` with the pairs ``pairs`` marked (the brittle drop)."""
        out = [[tuple(s) for s in st] for st in states]
        for e, k in pairs:
            s = list(out[e][k])
            s[2] = 1.0
            out[e][k] = tuple(s)
        return out
