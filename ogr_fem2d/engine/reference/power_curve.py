# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The power curve as a law: a Mohr envelope with a flow rule, perfectly
plastic, in plane strain (spec 020, D8-D11; docs/motor/leyes.md).

The criterion is Mohr's (1900), as Jaeger, Cook and Zimmerman (2007) give it
(§4.6, Eq. 4.25, pp. 94-96): failure when the Mohr circle of sigma_1 and
sigma_3 touches the envelope |tau| = T(sigma_n), whatever sigma_2. Here

    T(sigma_n) = a (sigma_n + d)^b,  sigma_n >= -d,  a > 0, 1/2 < b <= 1, d >= 0

with sigma_n compression positive (the envelope's own convention), the
power curve of the core (ogr_core.materials.builtin_models.PowerCurve) with
c = 0 and no waviness (D11).

With tension positive and sigma_1 >= sigma_2 >= sigma_3, the circle has the
centre s = -(sigma_1 + sigma_3) / 2 and the radius R = (sigma_1 - sigma_3) / 2
in the (compressive) Mohr plane. With x = sigma_n + d at the point of
tangency (spec/completed/020-complementos-ssr/comprobaciones/curva_potencial.py):

* s = x - d + T T', increasing in x when b >= 1/2: one point of tangency;
* the distance of the centre to the envelope is D(s) = T sqrt(1 + T'^2);
* **F = R - D(s)** for s > -d, and **F = sigma_1 - d** for s <= -d (the
  circle past the apex); continuous with a continuous gradient at s = -d;
* dF/dsigma_1 = (1 + sin phi)/2, dF/dsigma_3 = -(1 - sin phi)/2 with
  tan phi = T' (dD/ds = sin phi): the Mohr-Coulomb of the tangent, as Hoek
  (2023) reads a curved envelope.

The flow (D9): the direction of a Mohr-Coulomb with psi = r phi, r the
dilatancy ratio in [0, 1] (0: none; 1: associated).

The returns are those of the generalized Hoek-Brown law of spec 008
(hoek_brown.py, after Clausen 2007, §6.3-6.4), with F and the flow above: to
the surface, to the edges l1 (sigma_1 = sigma_2) and l2 (sigma_2 = sigma_3)
with Koiter's rule, by Newton in all their unknowns; to the apex (d, d, d)
when the corrector lies in the cone of the three flow directions there (the
apex with r = 0 has no return, as Mohr-Coulomb with psi = 0, de Souza Neto
et al. 2008, p. 300). The consistent tangent, by the implicit function
theorem on the same system; its assembly, hoek_brown._tangent.

With b = 1 it is Mohr-Coulomb with phi = arctan a, c = a d, psi = r phi and
no tension cut-off (the identity of rule 8). The strength reduction (D11):
a / F, the rest unchanged (reduction.py).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .elastic import axisymmetric_stress_increment, stress_increment
from .hoek_brown import _solve, _tangent
from .laws import SHEAR, TENSION, LawParameters, LawUpdate
from .mohr_coulomb import TOLERANCE, ReturnMappingError, principal_in_plane

#: Newton: the most iterations of a return
MAX_NEWTON = 80


@dataclass(frozen=True)
class PowerCurve(LawParameters):
    """Material: E, nu, the envelope a, b, d (consistent units: tau and
    sigma_n in the stress unit, a in stress^(1 - b)) and the dilatancy ratio
    r. A law of the common contract (laws.py) with no state."""
    young: float
    poisson: float
    a: float
    b: float
    d: float
    dilation: float = 0.0

    #: kind and row (interface.py): E, nu, a, b, d, r
    KIND = 4
    n_state = 0
    brittle = False

    def table_row(self) -> tuple[float, ...]:
        return (self.young, self.poisson, self.a, self.b, self.d, self.dilation)

    @classmethod
    def from_row(cls, row) -> "PowerCurve":
        return cls(*(float(x) for x in row[1:7]))

    @property
    def shear_modulus(self) -> float:
        return self.young / (2.0 * (1.0 + self.poisson))

    @property
    def bulk_modulus(self) -> float:
        return self.young / (3.0 * (1.0 - 2.0 * self.poisson))

    @property
    def apex(self) -> float:
        """The triaxial tensile strength, tension positive: sigma_n = -d."""
        return self.d

    def integrate(self, stress, state, strain_increment) -> LawUpdate:
        s, region, d = update(self, stress, strain_increment)
        return LawUpdate(s, tuple(state), MODES[region], d, region)


#: The mode of each region: the apex is the triaxial tensile strength.
MODES = {"elastic": 0, "surface": SHEAR, "l1": SHEAR, "l2": SHEAR, "apex": TENSION}


def power_curve_problems(m: PowerCurve) -> list[str]:
    """Why the parameters are not a law (D8, D9, D19)."""
    out = []
    if not (math.isfinite(m.a) and m.a > 0.0):
        out.append("the power curve needs a > 0")
    if not (math.isfinite(m.b) and 0.5 < m.b <= 1.0):
        out.append("the power curve needs 1/2 < b <= 1: with b <= 1/2 a circle touches it "
                   "at more than one point, and with b > 1 it is not convex (spec 020, D19)")
    if not (math.isfinite(m.d) and m.d >= 0.0):
        out.append("the power curve needs d >= 0")
    if not (math.isfinite(m.dilation) and 0.0 <= m.dilation <= 1.0):
        out.append("the dilatancy ratio r of the power curve is from 0 to 1")
    return out


# ------------------------------------------------------------ the envelope
def tangency(m: PowerCurve, s: float) -> float:
    """x = sigma_n + d of the point the circle of centre s (> -d) touches:
    the root of x + a^2 b x^(2b - 1) = s + d, increasing in x (b >= 1/2),
    bracketed in (0, s + d]: Newton kept in the bracket, bisection when it
    leaves it."""
    a, b, d = m.a, m.b, m.d
    rhs = s + d
    if b == 1.0:
        return rhs / (1.0 + a * a)
    k = a * a * b
    lo, hi = 0.0, rhs
    x = rhs / (1.0 + a * a)
    for _ in range(200):
        g = x + k * x ** (2.0 * b - 1.0) - rhs
        if g > 0.0:
            hi = x
        else:
            lo = x
        dg = 1.0 + k * (2.0 * b - 1.0) * x ** (2.0 * b - 2.0)
        new = x - g / dg
        if not (lo < new < hi):
            new = 0.5 * (lo + hi)
        if abs(new - x) <= 1e-16 * max(rhs, 1e-300) or hi - lo <= 1e-16 * rhs:
            return new
        x = new
    return x


def envelope_at(m: PowerCurve, s: float) -> tuple[float, float, float]:
    """(D, sin phi, dphi/ds) at a centre s > -d (the module's notes)."""
    a, b = m.a, m.b
    x = tangency(m, s)
    if x <= 0.0:
        return 0.0, 1.0 if b < 1.0 else a / math.hypot(1.0, a), 0.0
    t_ = a * x ** b
    dt = a * b * x ** (b - 1.0)
    ddt = a * b * (b - 1.0) * x ** (b - 2.0)
    root = math.sqrt(1.0 + dt * dt)
    ds_dx = 1.0 + dt * dt + t_ * ddt
    return t_ * root, dt / root, ddt / ((1.0 + dt * dt) * ds_dx)


def yield_function(m: PowerCurve, s1: float, s3: float) -> float:
    """F = R - D(s) (the module's notes); past the apex, sigma_1 - d (b < 1)
    or the straight line continued (b = 1, Mohr-Coulomb)."""
    return _local(m, s1, s3)[0]


def _local(m: PowerCurve, s1: float, s3: float):
    """(F, dF/ds1, dF/ds3, sin phi, dphi/ds) of the pair (s1, s3)."""
    s = -0.5 * (s1 + s3)
    if m.b == 1.0:
        # a straight envelope: Mohr-Coulomb, the distance to the line (signed
        # past the apex), its continuation everywhere
        sin_phi = m.a / math.hypot(1.0, m.a)
        return (0.5 * (s1 - s3) - (s + m.d) * sin_phi, 0.5 * (1.0 + sin_phi),
                -0.5 * (1.0 - sin_phi), sin_phi, 0.0)
    if s <= -m.d:
        return s1 - m.d, 1.0, 0.0, 1.0, 0.0
    dist, sin_phi, dphi = envelope_at(m, s)
    return (0.5 * (s1 - s3) - dist, 0.5 * (1.0 + sin_phi), -0.5 * (1.0 - sin_phi),
            sin_phi, dphi)


def _flow(m: PowerCurve, sin_phi: float, dphi: float):
    """(p, q, dp/ds, dq/ds): the flow b = (p, 0, -q) of a pair, p = (1 + sin
    psi)/2, q = (1 - sin psi)/2, psi = r phi, and their derivatives along the
    centre s."""
    phi = math.asin(max(-1.0, min(1.0, sin_phi)))
    psi = m.dilation * phi
    sp = math.sin(psi)
    dsp = math.cos(psi) * m.dilation * dphi
    return 0.5 * (1.0 + sp), 0.5 * (1.0 - sp), 0.5 * dsp, -0.5 * dsp


def _dp(m: PowerCurve):
    g, k = m.shear_modulus, m.bulk_modulus
    lam = k - 2.0 * g / 3.0
    return [[lam + (2.0 * g if i == j else 0.0) for j in range(3)] for i in range(3)]


#: the stress of each kind of return from its unknowns y, and dsigma/dy
_SIG = {
    "surface": (lambda y: [y[0], y[1], y[2]],
                [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]]),
    "l1": (lambda y: [y[0], y[0], y[1]], [[1, 0, 0, 0], [1, 0, 0, 0], [0, 1, 0, 0]]),
    "l2": (lambda y: [y[0], y[1], y[1]], [[1, 0, 0, 0], [0, 1, 0, 0], [0, 1, 0, 0]]),
}
#: the pairs (major, minor) whose flow each multiplier carries, and its column
_PAIRS = {"surface": ((0, 2, 3),), "l1": ((0, 2, 2), (1, 2, 3)), "l2": ((0, 2, 2), (0, 1, 3))}


def _system(m: PowerCurve, kind: str, y, trial):
    """(sigma, residual R, Jacobian dR/dy, dsigma/dy) of a return: sigma -
    trial + sum lambda_k D b_k = 0 and F(sigma_1, sigma_3) = 0."""
    dp = _dp(m)
    sig_of, dsig = _SIG[kind]
    sig = sig_of(y)
    n = len(y)
    r = [sig[i] - trial[i] for i in range(3)]
    jac = [[float(dsig[i][j]) for j in range(n)] for i in range(3)]
    for i_, j_, col in _PAIRS[kind]:
        lam = y[col]
        _f, _g1, _g3, sin_phi, dphi = _local(m, sig[i_], sig[j_])
        p, q, dpp, dqq = _flow(m, sin_phi, dphi)
        b = [0.0, 0.0, 0.0]
        b[i_], b[j_] = p, -q
        db = [0.0, 0.0, 0.0]                         # d b / d s
        db[i_], db[j_] = dpp, -dqq
        d_b = [sum(dp[i][k] * b[k] for k in range(3)) for i in range(3)]
        d_db = [sum(dp[i][k] * db[k] for k in range(3)) for i in range(3)]
        # ds / dy_j = -(dsigma_i/dy_j + dsigma_j/dy_j) / 2 of the pair
        ds = [-0.5 * (dsig[i_][c] + dsig[j_][c]) for c in range(n)]
        for i in range(3):
            r[i] += lam * d_b[i]
            jac[i][col] += d_b[i]
            for c in range(n):
                jac[i][c] += lam * d_db[i] * ds[c]
    f, g1, g3, _s, _d = _local(m, sig[0], sig[2])
    r.append(f)
    jac.append([g1 * dsig[0][c] + g3 * dsig[2][c] for c in range(n)])
    return sig, r, jac, dsig


def _newton(m: PowerCurve, kind: str, trial, y0):
    """Newton on the system with a backtracking on the norm of the residual
    (the envelope's curvature grows without bound at the apex); the solution
    y, or None. A residual that no step lowers any more is at its rounding:
    accepted below 1e-10 of the stresses (as hoek_brown._newton's)."""
    y = list(y0)
    scale = max(1.0, *(abs(t) for t in trial))
    try:
        sig, r, jac, _ = _system(m, kind, y, trial)
        norm = max(abs(v) for v in r)
        for _ in range(MAX_NEWTON):
            dy = _solve(jac, [-v for v in r])
            if dy is None:
                return None
            step = 1.0
            for _ in range(30):
                new = [a + step * b for a, b in zip(y, dy)]
                sig2, r2, jac2, _ = _system(m, kind, new, trial)
                norm2 = max(abs(v) for v in r2)
                if norm2 < norm or norm2 <= 1e-12 * scale:
                    break
                step *= 0.5
            else:
                # no step lowers the residual: it is at its rounding (the stresses
                # carry lambda E of the elasticity, so the floor is ~1e-16 E lambda)
                return y if norm <= 1e-10 * scale else None
            y, r, jac, norm = new, r2, jac2, norm2
            if max(abs(v) for v in dy[:-1 if kind == "surface" else 2]) * step <= 1e-14 * scale \
                    and norm <= 1e-10 * scale:
                return y
            if norm <= 1e-12 * scale:
                return y
    except (ZeroDivisionError, ValueError, OverflowError):
        return None
    return y if norm <= 1e-10 * scale else None


def _ordered(s, scale) -> bool:
    d = TOLERANCE * 1e3 * scale
    return s[0] + d >= s[1] and s[1] + d >= s[2]


def apex_return(m: PowerCurve, trial) -> bool:
    """Whether the predictor goes to the apex: Clausen's test (Eqs. 6.33-
    6.41, as hoek_brown.apex_return), on the positive side of the two planes
    through the apex spanned by D b13 and D b23 (the side of the edge l1) and
    by D b13 and D b12 (that of l2), oriented toward the hydrostatic axis past
    the apex; b of the flow at the apex (phi there: 90 degrees if b < 1,
    arctan a if b = 1)."""
    phi = 0.5 * math.pi if m.b < 1.0 else math.atan(m.a)
    sp = math.sin(m.dilation * phi)
    p, q = 0.5 * (1.0 + sp), 0.5 * (1.0 - sp)
    dp = _dp(m)

    def s(b):
        return [sum(dp[i][k] * b[k] for k in range(3)) for i in range(3)]

    def cross(u, v):
        return [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]

    b13, b23, b12 = [p, 0.0, -q], [0.0, p, -q], [p, -q, 0.0]
    n_2 = cross(s(b13), s(b23))
    n_3 = cross(s(b12), s(b13))
    n_2 = n_2 if sum(n_2) >= 0.0 else [-x for x in n_2]
    n_3 = n_3 if sum(n_3) >= 0.0 else [-x for x in n_3]
    rel = [t - m.d for t in trial]
    return (sum(x * y for x, y in zip(n_2, rel)) >= 0.0
            and sum(x * y for x, y in zip(n_3, rel)) >= 0.0)


def _edge_starts(m: PowerCurve, kind: str, trial, y):
    """Where the Newton of an edge starts (Clausen 2007, §6.4.2: from the
    surface return when there is one): from it, from the trial, and from
    the trial with its major stress brought back so that the centre of the
    circle is in compression (s >= 0; past the apex of a curved envelope the
    two flows of an edge coincide and the system is singular)."""
    out = []
    if y is not None:
        out.append([0.5 * (y[0] + y[1]), y[2], 0.0, 0.0] if kind == "l1"
                   else [y[0], 0.5 * (y[1] + y[2]), 0.0, 0.0])
    major, minor = ((0.5 * (trial[0] + trial[1]), trial[2]) if kind == "l1"
                    else (trial[0], 0.5 * (trial[1] + trial[2])))
    out.append([major, minor, 0.0, 0.0])
    if major + minor > 0.0:
        out.append([-minor, minor, 0.0, 0.0] if minor < 0.0 else [0.0, -abs(major), 0.0, 0.0])
    return out


def return_principal(m: PowerCurve, trial):
    """(sigma, region, multipliers) for ordered principal trial stresses,
    in the order of hoek_brown.return_principal."""
    scale = max(1.0, *(abs(t) for t in trial))
    if yield_function(m, trial[0], trial[2]) <= TOLERANCE * scale:
        return tuple(trial), "elastic", ()
    a = m.apex
    if apex_return(m, trial):
        if m.dilation == 0.0:
            raise ReturnMappingError("return to the apex of the power curve with r = 0: the "
                                     "flow rule gives no volumetric plastic strain (spec 020, "
                                     "D9; as Mohr-Coulomb with psi = 0, de Souza Neto et al. "
                                     "2008, p. 300)")
        return (a, a, a), "apex", ()
    y = _newton(m, "surface", trial, [trial[0], trial[1], trial[2], 0.0])
    if y is not None and y[3] >= 0.0 and _ordered(y[:3], scale):
        return tuple(y[:3]), "surface", (y[3],)
    if y is not None:
        order = ("l1", "l2") if y[1] >= y[0] else ("l2", "l1")
    else:
        order = ("l1", "l2")
    for kind in order:
        for start in _edge_starts(m, kind, trial, y):
            z = _newton(m, kind, trial, start)
            if z is not None and z[2] >= -1e-15 and z[3] >= -1e-15:
                sig = _system(m, kind, z, trial)[0]
                if _ordered(sig, scale):
                    return tuple(sig), kind, (z[2], z[3])
    if m.dilation == 0.0:
        raise ReturnMappingError("return to the apex of the power curve with r = 0: the flow "
                                 "rule gives no volumetric plastic strain (spec 020, D9)")
    raise ReturnMappingError("no return of the power curve satisfies its conditions "
                             "(spec 020, D8)")


def principal_derivatives(m: PowerCurve, region: str, trial, y=None):
    """P = d sigma / d trial: the implicit function theorem on the system;
    identity elastic, zero at the apex."""
    identity = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]
    if region == "elastic":
        return identity
    if region == "apex":
        return [[0.0] * 3 for _ in range(3)]
    _sig, _r, jac, dsig = _system(m, region, y, trial)
    cols = []
    for j in range(3):
        rhs = [1.0 if i == j else 0.0 for i in range(3)] + [0.0]
        cols.append(_solve(jac, rhs))
    n = len(jac)
    return [[sum(dsig[i][q] * cols[j][q] for q in range(n)) for j in range(3)] for i in range(3)]


def update(m: PowerCurve, stress, strain_increment):
    """Elastic predictor, spectral decomposition, return, assembly and the
    consistent tangent, as hoek_brown.update (plane strain; in axisymmetry
    the same with the hoop stress, not validated: the engine's rules refuse
    it, spec 020, D18)."""
    axisymmetric = len(strain_increment) == 4
    d = (axisymmetric_stress_increment(m.young, m.poisson, strain_increment) if axisymmetric
         else stress_increment(m.young, m.poisson, strain_increment))
    t = tuple(s + ds for s, ds in zip(stress, d))
    p_hi, p_lo, theta = principal_in_plane(t[0], t[1], t[3])
    values = sorted([("hi", p_hi), ("lo", p_lo), ("zz", t[2])], key=lambda kv: kv[1], reverse=True)
    trial = tuple(v for _, v in values)
    returned, region, mult = return_principal(m, trial)
    if region == "surface":
        y = list(returned) + [mult[0]]
    elif region == "l1":
        y = [returned[0], returned[2], mult[0], mult[1]]
    elif region == "l2":
        y = [returned[0], returned[1], mult[0], mult[1]]
    else:
        y = None
    p = principal_derivatives(m, region, trial, y)
    names = [n for n, _ in values]
    tangent = _tangent(m, names, trial, returned, p, theta, axisymmetric)
    if region == "elastic":
        return t, region, tangent
    new = {name: s for (name, _), s in zip(values, returned)}
    c, s = math.cos(theta), math.sin(theta)
    hi, lo = new["hi"], new["lo"]
    return ((hi * c * c + lo * s * s, hi * s * s + lo * c * c, new["zz"], (hi - lo) * s * c),
            region, tangent)
