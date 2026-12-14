# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The Hardening Soil law (spec 026): shear hardening on a cone of hyperbolic
yield loci, volumetric hardening on an elliptic cap, the Mohr-Coulomb
failure and a tension cut-off, with stress-dependent stiffness and Rowe's
mobilised dilatancy. Plane strain and axisymmetry, in the reference only
(spec 026, D13: the Rust variant hands a stage with it to the reference).

Sources, read on the page:

* Schanz, T. (1998). *Zur Modellierung des mechanischen Verhaltens von
  Reibungsmaterialien*. Mitteilung 45, Institut für Geotechnik, Universität
  Stuttgart (habilitation): §4.2, Eqs. (4.19)-(4.53), pp. 77-87 (the
  hyperbola 4.20, the yield loci f12 and f13, 4.34-4.36, the failure 4.37,
  the potentials g12 and g13, 4.39, Koiter's rule 4.29, the flow 4.40,
  Rowe 4.41, the time integration 4.42-4.53 and the Mohr-Coulomb check of
  p. 87); §4.5, Eqs. (4.68)-(4.78), pp. 101-105 (the cap 4.71-4.74, its
  hardening 4.75-4.77, the cases I-VI and the parameters of Table 4.1);
* Benz, T. (2007). *Small-strain stiffness of soils and its numerical
  consequences*. Mitteilung 55, Institut für Geotechnik, Universität
  Stuttgart (PhD thesis): §7.2, Eqs. (7.10)-(7.26) and Box 7.1, pp. 77-82
  (the model with its cap written out, Ei and the stress-dependent
  stiffness 7.19, the hardening of the cap 7.22-7.25), §7.3.2, Eq. (7.35),
  p. 85 (psi_m >= 0), §7.4.4, Eq. (7.87), p. 103 (the tension cut-off), and
  App. C, p. 177 (the order of the returns).

Erratum of Benz (2007): Eq. (7.20) and Box 7.1 print f_c = q~^2/alpha^2 -
p^2 - p_p^2, which is negative for every isotropic stress; Schanz (1998),
Eq. (4.71), has + p^2 (spec 026, D4). Here + p^2.

**The signs** (rule 10): the sources are compression positive with sigma_1
>= sigma_2 >= sigma_3 (sigma_3 the MINOR compression). In the engine's
tension positive principal stresses s_a >= s_b >= s_c (s_c the major
compression): sigma_1 = -s_c, sigma_2 = -s_b, sigma_3 = -s_a, and

* q_ij = s_i - s_j (i the less compressed), q = s_a - s_c;
* sigma_3* = sigma_3 + c cot(phi) = c cot(phi) - s_a;
* q_f = 2 sin(phi) / (1 - sin(phi)) sigma_3*, q_a = q_f / R_f (Schanz 4.37,
  Benz 7.11);
* E_i = E_i^ref (sigma_3* / (p_ref + c cot phi))^m and the same for E_ur
  (Benz 7.19), with sigma_3* not below ``s_min`` (spec 026, D9; no source
  gives the limit);
* the cone, f_ij = 2 q_a / E_i q_ij / (q_a - q_ij) - 2 q_ij / E_ur - gamma_p
  (Benz 7.15; Schanz 4.34-4.35 with E_50 in its place);
* its potential g_ij = q_ij / 2 + (s_i + s_j) / 2 sin(psi_m) (Schanz 4.39),
  sin(phi_m) = q / (2 c cot(phi) - s_a - s_c) (Benz 7.18), Rowe sin(psi_m) =
  (sin phi_m - sin phi_cs) / (1 - sin phi_m sin phi_cs) not below 0 (Benz
  Box 7.1), sin(phi_cs) = (sin phi - sin psi) / (1 - sin phi sin psi);
  psi_m is taken as a property of the stress, not differentiated (the flow
  of Schanz §4.2.6);
* the hardening d gamma_p = d lambda per plane (Benz 7.22: h = 1);
* the failure, f = q_ij / 2 + (s_i + s_j) / 2 sin(phi) - c cos(phi), the
  Mohr-Coulomb of mohr_coulomb.py halved, with the potential of psi; its
  multiplier also adds to gamma_p (spec 026, D6: the cone keeps up with the
  failure, our decision);
* the cap, f_c = q~^2 / alpha^2 + p^2 - p_p^2 (Schanz 4.71), p = -(s_a + s_b
  + s_c) / 3, q~ = sigma_1 + (1/delta - 1) sigma_2 - sigma_3 / delta = s_a /
  delta - (1/delta - 1) s_b - s_c (Benz 7.21, Schanz 4.72-4.73), 1/delta =
  (3 + sin phi) / (3 - sin phi); associated (Schanz 4.74); here as sqrt(q~^2
  / alpha^2 + p^2) - p_p, the same surface and the same flow direction;
* its hardening d p_p = H (sigma_3* / (p_ref + c cot phi))^m d eps_v^p
  (Benz 7.23), with eps_v^p the plastic volumetric compression of the cap,
  H = K_s K_c / (K_s - K_c) = K_s / (K_s/K_c - 1), K_s = E_ur^ref / (3 (1 -
  2 nu)) (Benz 7.24-7.25);
* the tension cut-off s_k <= sigma_t (Benz 7.87), sigma_t not above c
  cot(phi).

**The corners** (Schanz p. 80, Eqs. 4.29-4.30: "Spannungszustände unter
triaxialer Belastung liegen jedoch genau auf diesen Eckpunkten"): every
surface is a function of the ordered principal stresses, so the cone, the
failure and the cap each have a plane for each pair (or order) of the
sextant, and at a tie two planes are active with Koiter's rule. Here, in
the order s_a >= s_b >= s_c of the trial stress: the main plane (a, c) and
the corner planes (b, c) for s_a = s_b (the triaxial compression) and (a, b)
for s_b = s_c (the extension); the cap's q~ with the roles of a and b, or b
and c, swapped.

**The step** (spec 026, D5): backward Euler in principal stresses (Benz
§7.4.2, omega = 1, the flows and the hardening at the END of the step), with
the elastic stiffness of the START of the step (Schanz §4.2.7, p. 85:
"wird D aus den Spannungen zum Beginn des Inkrements berechnet (Euler
explizit)"). For a set of active mechanisms, the unknowns are the three
principal stresses and the multipliers, and the equations s = s_trial - D
sum(lambda_k m_k) and f_k = 0; Newton with the Jacobian by the complex step
(the residual is written so that it takes complex numbers: its derivatives
are exact to rounding). The set is sought as de Souza Neto et al. (2008,
Box 16.3) do for several systems, as spec 025 does: first the mechanisms
violated by the trial, then the quick updates (out the most negative
multiplier, in the most violated mechanism, in the corner planes when the
order breaks), then every set, the smallest first, the first valid one
(every multiplier >= 0, every mechanism inside, the order kept). None:
ReturnMappingError, and the engine cuts the step (spec 007).

**The consistent tangent**: d s / d s_trial is the first 3 x 3 block of the
inverse Jacobian (the trial enters only s - s_trial); then assembled as
mohr_coulomb does (de Souza Neto et al. 2008, App. A).

**The state** (n_state 3): the mark (0 not started), gamma_p and p_p. The
first step a point integrates sets its initial state from the stress at
its start (spec 026, D8): gamma_p the value of the cone through it (the
stress is on the cone: the initial shear is taken as primary loading),
p_p = OCR times the cap through it, and the stress must be inside the
failure and the tension cut-off: if not, ReturnMappingError (RF-5).

**The mode**: SHEAR on the cone, SHEAR and FAILURE on the failure surface,
CAP on the cap, TENSION on the cut-off (laws.py).

**The row of the material table** (interface.py): E_ur^ref, nu_ur, m, p_ref,
c, phi, psi, R_f, sigma_t, E_i^ref, alpha, K_s/K_c, OCR and s_min: the
internal parameters (E_i^ref, alpha, K_s/K_c) already calibrated (spec 026,
D7; ``engine/hardening_soil_calibration.py``).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass

import numpy as np

from . import mohr_coulomb as mc
from .elastic import axisymmetric_stress_increment, stress_increment
from .laws import CAP, FAILURE, SHEAR, TENSION, LawParameters, LawUpdate
from .mohr_coulomb import ReturnMappingError

#: the relative tolerance of the step (of the scale of the stresses)
TOLERANCE = 1e-12
#: the local Newton: the most iterations and halvings of a correction
MAX_NEWTON, BACKTRACKS = 60, 40
#: the complex step of the Jacobian
STEP = 1e-30
#: how many sets the quick updates try before trying every set
QUICK_UPDATES = 12

# the mechanisms, on the labels 0, 1, 2 of the ordered trial (a, b, c)
H_MAIN, H_COMP, H_EXT = ("H", 0, 2), ("H", 1, 2), ("H", 0, 1)
F_MAIN, F_COMP, F_EXT = ("F", 0, 2), ("F", 1, 2), ("F", 0, 1)
C_MAIN, C_COMP, C_EXT = ("C", 0, 1, 2), ("C", 1, 0, 2), ("C", 0, 2, 1)
T_A, T_B, T_C = ("T", 0), ("T", 1), ("T", 2)
SHEAR_SETS = ((), (H_MAIN,), (H_MAIN, H_COMP), (H_MAIN, H_EXT),
              (F_MAIN,), (F_MAIN, F_COMP), (F_MAIN, F_EXT))
CAP_SETS = ((), (C_MAIN,), (C_MAIN, C_COMP), (C_MAIN, C_EXT))
TENSION_SETS = ((), (T_A,), (T_A, T_B), (T_A, T_B, T_C))
ALL_MECHANISMS = (H_MAIN, H_COMP, H_EXT, F_MAIN, F_COMP, F_EXT, C_MAIN, C_COMP, C_EXT,
                  T_A, T_B, T_C)


def dependent(active) -> bool:
    """Whether a set imposes the same tie twice: two families with their
    corner planes at the same tie (or the cut-off at two equal principal
    stresses) are not independent there (the Jacobian is singular), and the
    cone of their flows is that of fewer of them (Carathéodory), as at the
    corners of mohr_coulomb's cut-off (spec 008)."""
    ab = ((H_COMP in active or F_COMP in active) + (C_COMP in active)
          + (T_A in active and T_B in active))
    bc = ((H_EXT in active or F_EXT in active) + (C_EXT in active)
          + (T_B in active and T_C in active))
    return ab >= 2 or bc >= 2


def _every() -> list[tuple]:
    """Every set tried, the smallest first: the products of the sets of
    each family and, of those that impose a tie twice (``dependent``), every
    subset of one less that does not."""
    out = []
    for s_, c, t in itertools.product(SHEAR_SETS, CAP_SETS, TENSION_SETS):
        full = s_ + c + t
        if not full:
            continue
        if dependent(full):
            out += [sub for sub in itertools.combinations(full, len(full) - 1)
                    if not dependent(sub)]
        else:
            out.append(full)
    seen, unique = set(), []
    for x in sorted(out, key=len):
        key = tuple(m for m in ALL_MECHANISMS if m in x)
        if key not in seen:
            seen.add(key)
            unique.append(key)
    return unique


EVERY = _every()
EVERY_SET = frozenset(EVERY)
#: the corner partner of each main plane: (order broken between 0 and 1,
#: between 1 and 2)
PARTNERS = {"H": (H_COMP, H_EXT), "F": (F_COMP, F_EXT), "C": (C_COMP, C_EXT)}


@dataclass(frozen=True)
class HardeningSoil(LawParameters):
    """Material: E_ur^ref and nu_ur, the power m, p_ref, c, phi and psi
    (radians), R_f, the tension cut-off sigma_t, the internal parameters
    E_i^ref, alpha and K_s/K_c, the OCR and the lower limit s_min of
    sigma_3 + c cot(phi) in the stiffness (the module's notes)."""
    e_ur_ref: float
    nu: float
    power: float
    p_ref: float
    cohesion: float
    phi: float
    psi: float
    rf: float
    tension: float
    e_i_ref: float
    alpha: float
    ks_kc: float
    ocr: float = 1.0
    s_min: float = 1.0

    KIND = 10
    n_state = 3
    brittle = False
    #: its tangent with no increment changes with the stress (E_ur): the
    #: solver factorises the tangent of every correction (spec 022, D30)
    stress_dependent = True

    def table_row(self) -> tuple[float, ...]:
        return (self.e_ur_ref, self.nu, self.power, self.p_ref, self.cohesion, self.phi,
                self.psi, self.rf, self.tension, self.e_i_ref, self.alpha, self.ks_kc,
                self.ocr, self.s_min)

    @classmethod
    def from_row(cls, row) -> "HardeningSoil":
        return cls(*(float(x) for x in row[1:15]))

    # E and nu of the contract: the reference ones (E_ur^ref, nu_ur), for the
    # places that need one elastic law (the infinite elements, spec 016)
    @property
    def young(self) -> float:
        return self.e_ur_ref

    @property
    def poisson(self) -> float:
        return self.nu

    def integrate(self, stress, state, strain_increment) -> LawUpdate:
        return update(self, stress, state, strain_increment)


# ------------------------------------------------ the constants of a law
class _Constants:
    """What every step of a law needs, computed once."""

    def __init__(self, m: HardeningSoil):
        self.sin_phi, self.cos_phi = math.sin(m.phi), math.cos(m.phi)
        self.cc = m.cohesion * self.cos_phi / self.sin_phi       # c cot(phi)
        sp = math.sin(m.psi)
        self.sin_psi = sp
        self.sin_cs = (self.sin_phi - sp) / (1.0 - self.sin_phi * sp)
        self.kf = 2.0 * self.sin_phi / (1.0 - self.sin_phi)
        self.inv_delta = (3.0 + self.sin_phi) / (3.0 - self.sin_phi)
        self.ref = m.p_ref + self.cc
        self.ks = m.e_ur_ref / (3.0 * (1.0 - 2.0 * m.nu))
        self.h = self.ks / (m.ks_kc - 1.0)
        self.sigma_t = min(m.tension, self.cc)
        self.c_cos = m.cohesion * self.cos_phi


def constants(m: HardeningSoil) -> _Constants:
    return _Constants(m)


def factor(m: HardeningSoil, k: _Constants, s_a):
    """(sigma_3* / (p_ref + c cot phi))^m with sigma_3* not below s_min."""
    star = k.cc - s_a
    if star.real < m.s_min:
        star = m.s_min + 0.0 * star
    return (star / k.ref) ** m.power


def e_ur(m: HardeningSoil, k: _Constants, s_a):
    return m.e_ur_ref * factor(m, k, s_a)


def q_a(m: HardeningSoil, k: _Constants, s_a):
    """The asymptote q_a = q_f / R_f (no lower limit: the strength)."""
    return k.kf * (k.cc - s_a) / m.rf


def cone(m: HardeningSoil, k: _Constants, s_a, q):
    """The cone's function of the stress, 2 q_a / E_i q / (q_a - q) - 2 q /
    E_ur, at q < q_a: the gamma_p of the yield locus through the stress."""
    fac = factor(m, k, s_a)
    qa = q_a(m, k, s_a)
    return 2.0 * qa / (m.e_i_ref * fac) * q / (qa - q) - 2.0 * q / (m.e_ur_ref * fac)


def cone_regular(m: HardeningSoil, k: _Constants, s_a, q, gamma):
    """f_ij times (q_a - q) / q_a: the same zero for 0 <= q < q_a, smooth
    for every q, and > 0 at q >= q_a (the module's notes); a strain."""
    fac = factor(m, k, s_a)
    qa = q_a(m, k, s_a)
    return 2.0 * q / (m.e_i_ref * fac) - (2.0 * q / (m.e_ur_ref * fac) + gamma) * (1.0 - q / qa)


def q_tilde(k: _Constants, s, order):
    x, y, z = order
    return s[x] * k.inv_delta - (k.inv_delta - 1.0) * s[y] - s[z]


def p_eq(m: HardeningSoil, k: _Constants, s, order=(0, 1, 2)):
    """sqrt(q~^2 / alpha^2 + p^2): the p_p of the cap through the stress."""
    qt = q_tilde(k, s, order)
    p = -(s[0] + s[1] + s[2]) / 3.0
    return (qt * qt / (m.alpha * m.alpha) + p * p) ** 0.5


def sin_psi_m(m: HardeningSoil, k: _Constants, s):
    """Rowe's mobilised dilatancy from the stress, not below 0; at a mean
    stress beyond the apex, the limit psi."""
    den = 2.0 * k.cc - s[0] - s[2]
    if den.real <= 0.0:
        return k.sin_psi + 0.0 * den
    sfm = (s[0] - s[2]) / den
    v = (sfm - k.sin_cs) / (1.0 - sfm * k.sin_cs)
    if v.real < 0.0:
        return 0.0 * v
    return v


def sin_phi_m(k: _Constants, s) -> float:
    """sin(phi_m) = q / (2 c cot phi - s_a - s_c) (Benz 7.18), for the
    results; 0 with no stress."""
    den = 2.0 * k.cc - s[0] - s[2]
    return 0.0 if den <= 0.0 else (s[0] - s[2]) / den


# ------------------------------------------------ the mechanisms
def _value(m, k, mech, s, gamma, pp, eur_n):
    """The function of a mechanism, in stress units (the cone times E_ur
    of the start of the step)."""
    kind = mech[0]
    if kind == "H":
        q = s[mech[1]] - s[mech[2]]
        return cone_regular(m, k, s[0], q, gamma) * eur_n
    if kind == "F":
        i, j = mech[1], mech[2]
        return 0.5 * (s[i] - s[j]) + 0.5 * (s[i] + s[j]) * k.sin_phi - k.c_cos
    if kind == "C":
        return p_eq(m, k, s, mech[1:]) - pp
    return s[mech[1]] - k.sigma_t


def _flow(m, k, mech, s):
    """The flow direction of a mechanism (principal values)."""
    kind = mech[0]
    out = [0.0 * s[0]] * 3
    if kind in ("H", "F"):
        sp = sin_psi_m(m, k, s) if kind == "H" else k.sin_psi + 0.0 * s[0]
        out[mech[1]] = 0.5 * (1.0 + sp)
        out[mech[2]] = -0.5 * (1.0 - sp)
        return out
    if kind == "C":
        x, y, z = mech[1:]
        qt = q_tilde(k, s, mech[1:])
        p = -(s[0] + s[1] + s[2]) / 3.0
        peq = (qt * qt / (m.alpha * m.alpha) + p * p) ** 0.5
        a = qt / (m.alpha * m.alpha) / peq
        b = p / peq / 3.0
        out = [-b, -b, -b]
        out[x] = out[x] + a * k.inv_delta
        out[y] = out[y] - a * (k.inv_delta - 1.0)
        out[z] = out[z] - a
        return out
    out[mech[1]] = 1.0 + 0.0 * s[0]
    return out


def _defined(m, k, mech, s) -> bool:
    """Whether a mechanism exists at a stress: the cone where q_a > 0
    (sigma_3* > 0), the cap where p > 0 (the ellipse closes the cone on the
    side of compression, Schanz Fig. 4.15, Benz Fig. 7.4); beyond them the
    failure and the cut-off hold."""
    if mech[0] == "H":
        return q_a(m, k, s[0]) > 0.0
    if mech[0] == "C":
        return s[0] + s[1] + s[2] < 0.0
    return True


class _Invalid(Exception):
    """A set of mechanisms that cannot be the step."""


class _Step:
    """One step of one point: the trial, the start and the elasticity."""

    def __init__(self, m: HardeningSoil, k: _Constants, trial, gamma_n, pp_n, eur_n,
                 start=None):
        self.m, self.k, self.trial = m, k, trial
        #: the ordered principal stresses of the start of the step, a second
        #: first guess of the Newton (the trial can be where the cone is not
        #: defined, beyond the apex)
        self.start = tuple(start) if start is not None else tuple(trial)
        #: the stresses of the last set solved, a third first guess
        self.last = None
        self.gamma_n, self.pp_n, self.eur_n = gamma_n, pp_n, eur_n
        nu = m.nu
        lam = eur_n * nu / ((1.0 + nu) * (1.0 - 2.0 * nu))
        two_g = eur_n / (1.0 + nu)
        self.d = [[lam + (two_g if i == j else 0.0) for j in range(3)] for i in range(3)]
        self.scale = max(1.0, *(abs(x) for x in trial), abs(pp_n), abs(k.cc), m.p_ref)

    def hardening(self, active, s, lam):
        """gamma_p and p_p at the end, for the multipliers ``lam``."""
        m, k = self.m, self.k
        gamma = self.gamma_n + 0.0 * s[0]
        cap = 0.0 * s[0]
        p = -(s[0] + s[1] + s[2]) / 3.0
        for mech, la in zip(active, lam):
            if mech[0] in ("H", "F"):
                gamma = gamma + la
            elif mech[0] == "C":
                cap = cap + la * p / p_eq(m, k, s, mech[1:])
        pp = self.pp_n + k.h * factor(m, k, s[0]) * cap
        return gamma, pp

    def residual(self, active, x):
        m, k = self.m, self.k
        s, lam = x[:3], x[3:]
        for mech in active:
            if mech[0] == "H" and q_a(m, k, s[0]).real <= 0.0:
                raise _Invalid
            if mech[0] == "C" and -(s[0] + s[1] + s[2]).real <= 0.0:
                raise _Invalid
        gamma, pp = self.hardening(active, s, lam)
        plastic = [0.0 * s[0]] * 3
        for mech, la in zip(active, lam):
            f = _flow(m, k, mech, s)
            plastic = [plastic[i] + la * f[i] for i in range(3)]
        out = [s[i] - self.trial[i] + sum(self.d[i][j] * plastic[j] for j in range(3))
               for i in range(3)]
        out += [_value(m, k, mech, s, gamma, pp, self.eur_n) for mech in active]
        return out

    def jacobian(self, active, x):
        n = len(x)
        jac = np.empty((n, n))
        for c in range(n):
            z = [complex(v) for v in x]
            z[c] += 1j * STEP
            r = self.residual(active, z)
            jac[:, c] = [v.imag / STEP for v in r]
        return jac

    def solve(self, active):
        """(x, why): the stresses and multipliers of a set and why they are
        not the step (None if they are), by Newton from the trial, from the
        start of the step and from the last set solved: the first valid one
        (at a vertex the multipliers are not unique and each guess may find
        other ones), or the first found; _Invalid if none converges."""
        guesses = [self.trial, self.start] + ([self.last] if self.last is not None else [])
        first = None
        for guess in guesses:
            try:
                x = self._newton(active, list(guess) + [0.0] * len(active))
            except _Invalid:
                continue
            why = self.check(active, x)
            if why is None:
                self.last = tuple(x[:3])
                return x, None
            if first is None:
                first = (x, why)
        if first is None:
            raise _Invalid
        self.last = tuple(first[0][:3])
        return first

    def _newton(self, active, x):
        n = len(x)
        tol = TOLERANCE * self.scale

        def norm(r):
            return max(abs(v) for v in r)
        try:
            r = [float(v.real) if isinstance(v, complex) else float(v)
                 for v in self.residual(active, x)]
        except (_Invalid, ZeroDivisionError, OverflowError, ValueError):
            raise _Invalid
        for _ in range(MAX_NEWTON):
            if norm(r) <= tol:
                return x
            try:
                jac = self.jacobian(active, x)
                dx = np.linalg.solve(jac, [-v for v in r])
            except (np.linalg.LinAlgError, _Invalid, ZeroDivisionError, OverflowError,
                    ValueError):
                raise _Invalid
            if not np.all(np.isfinite(dx)):
                raise _Invalid
            step, base = 1.0, norm(r)
            for _ in range(BACKTRACKS):
                y = [x[i] + step * float(dx[i]) for i in range(n)]
                try:
                    ry = [float(v.real) if isinstance(v, complex) else float(v)
                          for v in self.residual(active, y)]
                    if norm(ry) < base or norm(ry) <= tol:
                        break
                except (_Invalid, ZeroDivisionError, OverflowError, ValueError):
                    pass
                step *= 0.5
            else:
                raise _Invalid
            x, r = y, ry
        if norm(r) <= tol:
            return x
        raise _Invalid

    def check(self, active, x):
        """Why a solution is not the step: (kind, detail) or None."""
        m, k = self.m, self.k
        s, lam = x[:3], x[3:]
        tol = TOLERANCE * self.scale
        neg = [(la * self.eur_n, i) for i, la in enumerate(lam) if la * self.eur_n < -tol * 1e3]
        if neg:
            return ("negative", active[min(neg)[1]])
        delta = 1e3 * tol
        if s[0] + delta < s[1]:
            return ("order", 0)
        if s[1] + delta < s[2]:
            return ("order", 1)
        gamma, pp = self.hardening(active, s, lam)
        worst, which = 1e3 * tol, None
        for mech in ALL_MECHANISMS:
            if mech in active:
                continue
            if not _defined(m, k, mech, s):
                continue
            v = _value(m, k, mech, s, gamma, pp, self.eur_n)
            if v > worst:
                worst, which = v, mech
        if which is not None:
            return ("violated", which)
        return None

    def violated(self):
        """The mechanisms violated by the trial at the start's hardening."""
        out = []
        tol = 1e3 * TOLERANCE * self.scale
        for mech in ALL_MECHANISMS:
            if not _defined(self.m, self.k, mech, self.trial):
                continue
            if _value(self.m, self.k, mech, self.trial, self.gamma_n, self.pp_n,
                      self.eur_n) > tol:
                out.append(mech)
        return out


def _first_set(violated) -> tuple:
    """The mechanisms of the first try: the cone if the cone or the failure
    is violated (the failure comes in if the cone's return crosses it), the
    cap if violated; the cut-off only alone."""
    out = []
    if H_MAIN in violated or F_MAIN in violated:
        out.append(H_MAIN)
    if C_MAIN in violated:
        out.append(C_MAIN)
    if not out:
        out += [t for t in (T_A, T_B, T_C) if t in violated]
    return tuple(out)


def _canonical(active) -> tuple:
    return tuple(x for x in ALL_MECHANISMS if x in active)


def principal_return(m: HardeningSoil, k: _Constants, trial, gamma_n, pp_n, eur_n,
                     start=None):
    """(stresses, multipliers, active set) of the step, the trial ordered
    s_a >= s_b >= s_c (``start``, the ordered principal stresses of the start
    of the step); ReturnMappingError when no set is valid."""
    st = _Step(m, k, trial, gamma_n, pp_n, eur_n, start)
    violated = st.violated()
    if not violated:
        return list(trial), [], (), st
    tried = set()
    queue = [_canonical(_first_set(violated))]
    budget = QUICK_UPDATES
    while queue and budget > 0:
        active = queue.pop(0)
        if not active or active in tried or active not in EVERY_SET:
            continue
        tried.add(active)
        budget -= 1
        try:
            x, why = st.solve(active)
        except _Invalid:
            continue
        if why is None:
            return x[:3], x[3:], active, st
        kind, what = why
        if kind == "negative":
            queue.append(_canonical(tuple(a for a in active if a != what)))
            # at a corner the tie may be another family's (``dependent``)
            mains = [x for x in active if x in (H_MAIN, F_MAIN, C_MAIN)]
            ties = {i for i in (0, 1) for x in mains if PARTNERS[x[0]][i] in active}
            closure = set(active) | {PARTNERS[x[0]][i] for x in mains for i in ties}
            closure = _canonical(tuple(closure))
            if len(closure) > len(active):
                queue += [sub for sub in itertools.combinations(closure, len(active))
                          if sub in EVERY_SET and sub != active]
        elif kind == "order":
            # the corner partner of one family at a time (``dependent``)
            for a in active:
                if a in (H_MAIN, F_MAIN, C_MAIN):
                    queue.append(_canonical(active + (PARTNERS[a[0]][what],)))
            if what == 0 and T_A in active:
                queue.append(_canonical(active + (T_B,)))
        else:
            add = (what,)
            rest = active
            if what[0] in ("H", "F"):          # one shear family at a time
                rest = tuple(a for a in active if a[0] not in ("H", "F"))
                add = (F_MAIN,) if what[0] == "F" else (H_MAIN,)
            elif what[0] == "C":
                add = (C_MAIN,)
            queue.append(_canonical(rest + add))
    for active in EVERY:
        if active in tried:
            continue
        try:
            x, why = st.solve(active)
        except _Invalid:
            continue
        if why is None:
            return x[:3], x[3:], active, st
    raise ReturnMappingError(
        "no set of mechanisms of the Hardening Soil law returns the stress (spec 026, D5); a "
        "smaller step may do")


# ------------------------------------------------ the initial state (D8)
def initial_state(m: HardeningSoil, k: _Constants, principal) -> tuple[float, float]:
    """(gamma_p, p_p) of a point that starts with the stress of principal
    values ``principal`` (any order); ReturnMappingError if the stress is
    outside the failure or the tension cut-off (RF-5)."""
    s = sorted(principal, reverse=True)
    scale = max(1.0, *(abs(x) for x in s), abs(k.cc), m.p_ref)
    q = s[0] - s[2]
    fail = 0.5 * q + 0.5 * (s[0] + s[2]) * k.sin_phi - k.c_cos
    if fail > 1e3 * TOLERANCE * scale:
        raise ReturnMappingError(
            "the initial stress is outside the Mohr-Coulomb failure of the Hardening Soil law "
            "(spec 026, RF-5): it is not adjusted")
    if s[0] - k.sigma_t > 1e3 * TOLERANCE * scale:
        raise ReturnMappingError(
            "the initial stress is beyond the tension cut-off of the Hardening Soil law (spec "
            "026, RF-5): it is not adjusted")
    qa = q_a(m, k, s[0])
    gamma = 0.0
    if qa > 0.0 and q > 0.0:
        gamma = max(0.0, cone(m, k, s[0], min(q, qa * (1.0 - 1e-15))))
    pp = m.ocr * p_eq(m, k, s)
    return gamma, pp


# ------------------------------------------------ the step
def update(m: HardeningSoil, stress, state, strain_increment) -> LawUpdate:
    """The stress at the end of the step, the state, the mode and the
    consistent tangent (the module's notes)."""
    k = _Constants(m)
    axisymmetric = len(strain_increment) == 4
    st = tuple(state) + (0.0,) * (3 - len(state))
    mark, gamma_n, pp_n = float(st[0]), float(st[1]), float(st[2])
    hi0, lo0, _ = mc.principal_in_plane(stress[0], stress[1], stress[3])
    if mark == 0.0:
        gamma_n, pp_n = initial_state(m, k, (hi0, lo0, stress[2]))
        mark = 1.0
    eur_n = float(e_ur(m, k, max(hi0, lo0, stress[2])))
    d = (axisymmetric_stress_increment(eur_n, m.nu, strain_increment)
         if axisymmetric else stress_increment(eur_n, m.nu, strain_increment))
    t = tuple(stress[i] + d[i] for i in range(4))
    p_hi, p_lo, theta = mc.principal_in_plane(t[0], t[1], t[3])
    values = [("hi", p_hi), ("lo", p_lo), ("zz", t[2])]
    values.sort(key=lambda kv: kv[1], reverse=True)
    trial = tuple(v for _, v in values)
    names = [name for name, _ in values]
    begin = sorted((hi0, lo0, stress[2]), reverse=True)
    s, lam, active, step = principal_return(m, k, trial, gamma_n, pp_n, eur_n, begin)
    elastic_law = mc.MohrCoulomb(eur_n, m.nu, 0.0, 0.0, 0.0)
    if not active:
        p = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]
        tangent = mc._tangent(elastic_law, names, trial, trial, "elastic", theta,
                              axisymmetric, p=p)
        return LawUpdate(t, (mark, gamma_n, pp_n), 0, tangent, "elastic")
    jac = step.jacobian(active, list(s) + list(lam))
    rhs = np.zeros((len(jac), 3))
    rhs[0, 0] = rhs[1, 1] = rhs[2, 2] = 1.0
    try:
        sol = np.linalg.solve(jac, rhs)
    except np.linalg.LinAlgError:
        # the multipliers of a corner are not unique, the stress is: the
        # stress rows of any solution are the same
        sol = np.linalg.lstsq(jac, rhs, rcond=None)[0]
    p = [[float(sol[i][j]) for j in range(3)] for i in range(3)]
    s = [float(v) for v in s]
    tangent = mc._tangent(elastic_law, names, trial, tuple(s), "plane", theta, axisymmetric,
                          p=p)
    gamma, pp = step.hardening(active, s, [float(v) for v in lam])
    mode = 0
    for mech in active:
        mode |= {"H": SHEAR, "F": SHEAR | FAILURE, "C": CAP, "T": TENSION}[mech[0]]
    new = {name: v for name, v in zip(names, s)}
    c, sn = math.cos(theta), math.sin(theta)
    hi, lo = new["hi"], new["lo"]
    out = (hi * c * c + lo * sn * sn, hi * sn * sn + lo * c * c, new["zz"], (hi - lo) * sn * c)
    region = "+".join("".join(str(v) for v in mech) for mech in active)
    return LawUpdate(out, (mark, float(gamma), float(pp)), mode, tangent, region)


# ------------------------------------------------ the parameters
def hardening_soil_problems(m: HardeningSoil) -> list[str]:
    """Why the parameters are not a material (spec 026, D3, D9)."""
    values = m.table_row()
    if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in values):
        return ["the parameters of the Hardening Soil law must be finite numbers"]
    out = []
    if not m.e_ur_ref > 0.0:
        out.append("the Hardening Soil law needs E_ur^ref > 0")
    if not -1.0 < m.nu < 0.5:
        out.append("the Hardening Soil law needs -1 < nu_ur < 0.5")
    if not 0.0 <= m.power <= 1.0:
        out.append("the Hardening Soil law needs 0 <= m <= 1")
    if not m.p_ref > 0.0:
        out.append("the Hardening Soil law needs p_ref > 0")
    if not m.cohesion >= 0.0:
        out.append("the Hardening Soil law needs c >= 0")
    if not 0.0 < m.phi < 0.5 * math.pi:
        out.append("the Hardening Soil law needs 0 < phi < 90 degrees")
    if not 0.0 <= m.psi <= m.phi:
        out.append("the Hardening Soil law needs 0 <= psi <= phi")
    if not 0.0 < m.rf < 1.0:
        out.append("the Hardening Soil law needs 0 < R_f < 1")
    if not m.tension >= 0.0:
        out.append("the Hardening Soil law needs sigma_t >= 0")
    if not m.e_i_ref > 0.0:
        out.append("the Hardening Soil law needs E_i^ref > 0")
    if not m.alpha > 0.0:
        out.append("the Hardening Soil law needs alpha > 0")
    if not m.ks_kc > 1.0:
        out.append("the Hardening Soil law needs K_s/K_c > 1")
    if not m.ocr >= 1.0:
        out.append("the Hardening Soil law needs OCR >= 1")
    if not m.s_min > 0.0:
        out.append("the Hardening Soil law needs s_min > 0")
    return out
