# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The generalized Hoek-Brown law in plane strain and in axisymmetry,
perfectly plastic, with an optional brittle drop to residual values (spec
008, RF-3, D8; D5 and D5 bis for the drop).

Source: Clausen, J. (2007), *Efficient Non-Linear Finite Element
Implementation of Elasto-Plasticity for Geotechnical Problems*, PhD thesis,
Aalborg Universitet, chapter 6, pp. 61-84 (and appendix E, Clausen and
Damkilde), read on the page:

* the criterion, tension positive, sigma_1 >= sigma_2 >= sigma_3, Eq. (6.7):
      f = sigma_1 - sigma_3 - sigma_ci (s - m_b sigma_1 / sigma_ci)^a = 0;
  its apex, the biaxial tensile strength, Eq. (6.8), sigma_a = s sigma_ci /
  m_b; the edges l_1 (sigma_1 = sigma_2, triaxial compression) and l_2
  (sigma_2 = sigma_3), Eqs. (6.11)-(6.12);
* the plastic potential, Eq. (6.13), g = sigma_1 - sigma_3 - sigma_ci (s_g -
  m_g sigma_1 / sigma_ci)^a_g, here with s_g = s and a_g = a, and m_g the
  dilatancy parameter, 0 <= m_g <= m_b (m_g = m_b associated; spec 008, D8);
* the returns of §6.3: to the surface, the updated stress on f = 0 with the
  plastic corrector along D b of its own point (b = dg/dsigma, Eq. 6.16b);
  to l_1 and l_2, the plastic strain a combination of the two potentials
  that meet there, Koiter's rule, Eqs. (6.29) and (6.51)-(6.52), with the
  neighbour potentials of Eqs. (6.48)-(6.49); to the apex. Clausen reduces
  each to one Newton equation in sigma_1 (Eqs. 6.21-6.22, 6.29-6.31), with
  the step back toward the apex of Eq. (6.24) (rho = 0.9) when an iterate
  passes it; here each return is the same implicit system, solved by Newton
  in all its unknowns with the same step back, and the region is the first
  whose multipliers are non-negative and whose stress stays ordered (as
  Box 8.4 of de Souza Neto et al. 2008 for Mohr-Coulomb); the apex when no
  other is, and only if its plastic corrector lies in the cone of the apex's
  plastic directions (§6.4.1, Eqs. 6.33-6.38);
* the consistent tangent, §6.5: Clausen's modification matrices (Eqs.
  6.44-6.53) are the derivative of the implicit returns; here that
  derivative is taken from the same system (the implicit function theorem
  on its Jacobian), the rotation term of Eq. (4.44) is the one of the
  Mohr-Coulomb law (its shear term), and the apex gives zero.

The drop to residual is the rule of the Mohr-Coulomb law (spec 008, D5 and
D5 bis): one state variable, the mark, which the law reads and the solver
writes; an unmarked point is the peak law and a marked one the residual one
(m_b_r, s_r, a_r, the same m_g), from the stress the step started with. The
residual values need m_g <= m_b_r and not above the peak (spec 008, RF-7).

Parameters: sigma_ci, m_b, s, a, m_g in consistent units; GSI, m_i and D
stay in the model, converted by ogr_core.materials.calculate_hoek_brown
(Hoek, Carranza-Torres and Corkum 2002, Eqs. 3-5; spec 008, D8).
Axisymmetry (D12, as amended with case 012): the same return with the hoop
direction in the place of zz, as the Mohr-Coulomb law does (de Souza Neto et
al. 2008, subroutine SUMC, p. 311): the stress is (sigma_r, sigma_z,
sigma_theta, tau_rz), the hoop strain is a variable of the problem and the
tangent is 4 x 4 on (eps_r, eps_z, eps_theta, gamma_rz), with the hoop row
and column that plane strain drops.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .elastic import axisymmetric_stress_increment, stress_increment
from .laws import RESIDUAL, SHEAR, TENSION, LawParameters, LawUpdate
from ..interface import viscosity_of
from .mohr_coulomb import TOLERANCE, ReturnMappingError, principal_in_plane

#: Newton: the most iterations of a return, and Clausen's step back toward
#: the apex (Eq. 6.24)
MAX_NEWTON, RHO = 60, 0.9


@dataclass(frozen=True)
class HoekBrown(LawParameters):
    """Material: E, nu, sigma_ci, m_b, s, a, the dilatancy parameter m_g,
    and optionally the residual m_b_r, s_r, a_r. A law of the common
    contract (laws.py)."""
    young: float
    poisson: float
    sigma_ci: float
    mb: float
    s: float
    a: float
    mg: float
    residual_mb: float | None = None
    residual_s: float | None = None
    residual_a: float | None = None

    #: kind and row (interface.py): E, nu, sigma_ci, m_b, s, a, m_g, whether
    #: there are residual values, m_b_r, s_r, a_r
    KIND = 3

    @property
    def n_state(self) -> int:
        return 0 if self.residual_mb is None else 1

    @property
    def brittle(self) -> bool:
        """With residual values: the solver writes the mark (laws.py)."""
        return self.residual_mb is not None

    def table_row(self) -> tuple[float, ...]:
        res = self.residual_mb is not None
        return (self.young, self.poisson, self.sigma_ci, self.mb, self.s, self.a, self.mg,
                1.0 if res else 0.0,
                self.residual_mb if res else 0.0, self.residual_s if res else 0.0,
                self.residual_a if res else 0.0)

    @classmethod
    def from_row(cls, row) -> "HoekBrown":
        if viscosity_of(row):
            raise ValueError("Hoek-Brown has no viscous term: it is out of spec 011 (D15)")
        res = bool(row[8])
        return cls(*(float(x) for x in row[1:8]),
                   residual_mb=float(row[9]) if res else None,
                   residual_s=float(row[10]) if res else None,
                   residual_a=float(row[11]) if res else None)

    @property
    def shear_modulus(self) -> float:
        return self.young / (2.0 * (1.0 + self.poisson))

    @property
    def bulk_modulus(self) -> float:
        return self.young / (3.0 * (1.0 - 2.0 * self.poisson))

    @property
    def apex(self) -> float:
        """sigma_a = s sigma_ci / m_b, Eq. (6.8)."""
        return self.s * self.sigma_ci / self.mb

    def peak(self) -> "HoekBrown":
        return HoekBrown(self.young, self.poisson, self.sigma_ci, self.mb, self.s, self.a, self.mg)

    def residual(self) -> "HoekBrown":
        return HoekBrown(self.young, self.poisson, self.sigma_ci, self.residual_mb,
                         self.residual_s, self.residual_a, self.mg)

    def principal_update(self, trial):
        """(sigma, region, d sigma / d trial) for principal trial stresses
        ordered s1 >= s2 >= s3 (the law with a tension cut-off has its own)."""
        return _principal_update(self, trial)

    def integrate(self, stress, state, strain_increment) -> LawUpdate:
        """The update with its consistent tangent and mode; with residual
        values, the peak law unmarked and the residual one marked (the
        module's notes); the mark goes back as it came."""
        if self.residual_mb is None:
            s, region, d = update(self, stress, strain_increment)
            return LawUpdate(s, tuple(state), MODES[region], d, region)
        if not (bool(state) and bool(state[0])):
            s, region, d = update(self.peak(), stress, strain_increment)
            return LawUpdate(s, (0.0,), MODES[region], d, region)
        s, region, d = update(self.residual(), stress, strain_increment)
        return LawUpdate(s, (1.0,), MODES[region] | RESIDUAL, d, region)


#: The mode of each region: the apex is the biaxial tensile strength; the others, of
#: the law with a tension cut-off (hoek_brown_tension.py): the planes that hold the
#: stress and whether the criterion does too.
MODES = {"elastic": 0, "surface": SHEAR, "l1": SHEAR, "l2": SHEAR, "apex": TENSION,
         "t1": TENSION, "t12": TENSION, "t123": TENSION, "t1_surface": TENSION | SHEAR,
         "t1_l2": TENSION | SHEAR, "t12_l1": TENSION | SHEAR}


# ------------------------------------------------------------ the functions
def _base(m: HoekBrown, s1: float, s: float, mb: float) -> float:
    return s - mb * s1 / m.sigma_ci


def yield_function(m: HoekBrown, s1: float, s3: float) -> float:
    """Eq. (6.7); beyond the apex (s - m_b s1 / sigma_ci < 0) the criterion
    has no value: +inf, outside."""
    base = _base(m, s1, m.s, m.mb)
    if base < 0.0:
        return math.inf
    return s1 - s3 - m.sigma_ci * base ** m.a


def _k(m: HoekBrown, s1: float, mb: float) -> tuple[float, float]:
    """(k, dk/ds1) of a function sigma_1 - sigma_3 - sigma_ci (s - mb
    sigma_1 / sigma_ci)^a: k = d/dsigma_1 = 1 + a mb base^(a - 1) (Clausen's
    k, Eq. 6.17; k_g, Eq. 6.18, with m_g)."""
    base = _base(m, s1, m.s, mb)
    if mb == 0.0:
        return 1.0, 0.0
    k = 1.0 + m.a * mb * base ** (m.a - 1.0)
    dk = -m.a * (m.a - 1.0) * mb * mb / m.sigma_ci * base ** (m.a - 2.0)
    return k, dk


def _dp(m: HoekBrown):
    """The isotropic elasticity in principal axes (3 x 3)."""
    g, k = m.shear_modulus, m.bulk_modulus
    lam = k - 2.0 * g / 3.0
    return [[lam + (2.0 * g if i == j else 0.0) for j in range(3)] for i in range(3)]


def _solve(a, b):
    """Gaussian elimination with partial pivoting; None if singular."""
    n = len(b)
    rows = [list(r) + [v] for r, v in zip(a, b)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda i: abs(rows[i][col]))
        if rows[pivot][col] == 0.0:
            return None
        rows[col], rows[pivot] = rows[pivot], rows[col]
        for i in range(col + 1, n):
            f = rows[i][col] / rows[col][col]
            rows[i] = [x - f * y for x, y in zip(rows[i], rows[col])]
    x = [0.0] * n
    for i in reversed(range(n)):
        x[i] = (rows[i][n] - sum(rows[i][j] * x[j] for j in range(i + 1, n))) / rows[i][i]
    return x


# The returns: each is the implicit system R(y) = 0 in its unknowns y; the
# stress is a linear map of y.
def _system(m: HoekBrown, kind: str, y, trial):
    """(sigma, residual R, Jacobian dR/dy, dsigma/dy) of a return."""
    dp = _dp(m)
    if kind == "surface":
        s1, s2, s3, lam = y
        sig, dsig = [s1, s2, s3], [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]]
        kg, dkg = _k(m, s1, m.mg)
        flows = [(lam, [kg, 0.0, -1.0], [dkg, 0.0, 0.0], 3)]
    else:
        s1, s3, lam, lam_n = y
        if kind == "l1":                                     # sigma_1 = sigma_2
            sig, dsig = [s1, s1, s3], [[1, 0, 0, 0], [1, 0, 0, 0], [0, 1, 0, 0]]
            kg, dkg = _k(m, s1, m.mg)
            flows = [(lam, [kg, 0.0, -1.0], [dkg, 0.0, 0.0], 2),
                     (lam_n, [0.0, kg, -1.0], [0.0, dkg, 0.0], 3)]      # Eq. (6.48)
        else:                                                # l2: sigma_2 = sigma_3
            sig, dsig = [s1, s3, s3], [[1, 0, 0, 0], [0, 1, 0, 0], [0, 1, 0, 0]]
            kg, dkg = _k(m, s1, m.mg)
            flows = [(lam, [kg, 0.0, -1.0], [dkg, 0.0, 0.0], 2),
                     (lam_n, [kg, -1.0, 0.0], [dkg, 0.0, 0.0], 3)]      # Eq. (6.49)
    n = len(y)
    r = [sig[i] - trial[i] for i in range(3)]
    jac = [[float(dsig[i][j]) for j in range(n)] for i in range(3)]
    for lam_k, b, db, col in flows:
        d = [sum(dp[i][q] * b[q] for q in range(3)) for i in range(3)]
        ddb = [sum(dp[i][q] * db[q] for q in range(3)) for i in range(3)]
        for i in range(3):
            r[i] += lam_k * d[i]
            jac[i][col] += d[i]
            # b depends on sigma_1 only, through k_g: d(D b)/dy = D db dsigma_1/dy
            for j in range(n):
                jac[i][j] += lam_k * ddb[i] * dsig[0][j]
    # f = 0 on sigma_1, sigma_3
    k, _dk = _k(m, sig[0], m.mb)
    r.append(sig[0] - sig[2] - m.sigma_ci * _base(m, sig[0], m.s, m.mb) ** m.a)
    jac.append([k * dsig[0][j] - dsig[2][j] for j in range(n)])
    return sig, r, jac, dsig


def _newton(m: HoekBrown, kind: str, trial, y0):
    """Newton on the system, with Clausen's step back (Eq. 6.24) when an
    iterate passes the apex. The solution y, or None."""
    y = list(y0)
    apex = m.apex
    scale = max(1.0, *(abs(t) for t in trial), m.sigma_ci)
    try:
        for _ in range(MAX_NEWTON):
            sig, r, jac, _ = _system(m, kind, y, trial)
            dy = _solve(jac, [-x for x in r])
            if dy is None:
                return None
            new = [a + b for a, b in zip(y, dy)]
            if new[0] >= apex:                               # Eq. (6.24)
                new[0] = RHO * apex + (1.0 - RHO) * y[0]
            y = new
            if max(abs(x) for x in dy[:-1 if kind == "surface" else 2]) <= 1e-14 * scale:
                sig, r, _, _ = _system(m, kind, y, trial)
                if max(abs(x) for x in r) <= 1e-10 * scale:
                    return y
    except (ZeroDivisionError, ValueError, OverflowError):
        # an iterate on the apex itself, where the criterion's slope has
        # no value (a < 1): this return is not the one
        return None
    return None


def _ordered(s, scale) -> bool:
    d = TOLERANCE * 1e3 * scale
    return s[0] + d >= s[1] and s[1] + d >= s[2]


def _cross(u, v):
    return [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]


def apex_return(m: HoekBrown, trial) -> bool:
    """Whether the predictor goes to the apex, Clausen's Eqs. (6.33)-(6.41):
    on the positive side of the two boundary planes p_IV-II and p_IV-III
    through the apex, whose normals are s_a x s_1 and s_2 x s_a, with s = D b
    of the apex's strain directions b_a = (k_g, 0, -1) (or (1, 0, 0) when
    k_g(sigma_a) is infinite, associated), b_1 = (1, 1, -2 / k_g) and
    b_2 = (-2, 1 / k_g, 1 / k_g)."""
    a = m.apex
    base = _base(m, a, m.s, m.mg)
    dp = _dp(m)
    if base <= 0.0:
        b_a, inv = [1.0, 0.0, 0.0], 0.0
    else:
        kg = _k(m, a, m.mg)[0]
        b_a, inv = [kg, 0.0, -1.0], 1.0 / kg
    b_1 = [1.0, 1.0, -2.0 * inv]
    b_2 = [-2.0, inv, inv]

    def s(b):
        return [sum(dp[i][q] * b[q] for q in range(3)) for i in range(3)]

    # the normals point into the apex region (Clausen §4.2: into the regions
    # that demand a point return), the one that holds the hydrostatic axis
    # beyond the apex
    n_2 = _cross(s(b_a), s(b_1))
    n_3 = _cross(s(b_2), s(b_a))
    n_2 = n_2 if sum(n_2) >= 0.0 else [-x for x in n_2]
    n_3 = n_3 if sum(n_3) >= 0.0 else [-x for x in n_3]
    rel = [x - a for x in trial]
    return (sum(x * y for x, y in zip(n_2, rel)) >= 0.0
            and sum(x * y for x, y in zip(n_3, rel)) >= 0.0)


def return_principal(m: HoekBrown, trial):
    """(sigma, region, multipliers) for principal trial stresses ordered
    s1 >= s2 >= s3, in Clausen's order (§6.4): the apex if Eq. (6.33)
    says so; otherwise the surface return, kept if it stays ordered, and
    else l_1 (sigma_2 >= sigma_1 after it) or l_2 (sigma_2 <= sigma_3)."""
    scale = max(1.0, *(abs(t) for t in trial), m.sigma_ci)
    if yield_function(m, trial[0], trial[2]) <= TOLERANCE * scale:
        return tuple(trial), "elastic", ()
    a = m.apex
    if apex_return(m, trial):
        if m.mg == 0.0:
            # no dilatancy: no volumetric plastic strain can take a predictor
            # to the apex (as Mohr-Coulomb with psi = 0, de Souza Neto et al.
            # 2008, p. 300)
            raise ReturnMappingError("return to the Hoek-Brown apex with m_g = 0")
        return (a, a, a), "apex", ()
    start = min(trial[0], a - 1e-6 * scale)
    y = _newton(m, "surface", trial, [start, trial[1], trial[2], 0.0])
    if y is not None and _ordered(y[:3], scale):
        return tuple(y[:3]), "surface", (y[3],)
    if y is not None:
        order = ("l1", "l2") if y[1] >= y[0] else ("l2", "l1")
        start = min(y[0], a - 1e-6 * scale)                  # §6.4.2: the first estimate
    else:
        order = ("l1", "l2")
    for kind in order:
        s3 = trial[2] if kind == "l1" else 0.5 * (trial[1] + trial[2])
        z = _newton(m, kind, trial, [start, s3, 0.0, 0.0])
        if z is not None and z[2] >= -1e-15 and z[3] >= -1e-15:
            sig = _system(m, kind, z, trial)[0]
            if _ordered(sig, scale):
                return tuple(sig), kind, (z[2], z[3])
    if trial[0] >= a and m.mg > 0.0:
        # beyond the apex, where the criterion has no value, with no other
        # return: the apex (in the associated case k_g(sigma_a) is infinite
        # and the boundary plane p_IV-III of Eq. 6.41 degenerates)
        return (a, a, a), "apex", ()
    raise ReturnMappingError("no Hoek-Brown return satisfies its conditions (Clausen 2007, §6.4)")


def _inverse3(a):
    cols = [_solve(a, [1.0 if i == j else 0.0 for i in range(3)]) for j in range(3)]
    return [[cols[j][i] for j in range(3)] for i in range(3)]


def principal_derivatives(m: HoekBrown, region: str, trial, y=None):
    """P = d sigma / d trial of the return: the implicit function theorem
    on its system, dy/dtrial = J^-1 [I; 0]; identity elastic, zero at the
    apex."""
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


def _principal_update(m: HoekBrown, trial):
    """(sigma, region, d sigma / d trial) of the return in principal stresses."""
    returned, region, mult = return_principal(m, trial)
    if region in ("surface",):
        y = list(returned) + [mult[0]]
    elif region in ("l1", "l2"):
        y = [returned[0], returned[2], mult[0], mult[1]]
    else:
        y = None
    return returned, region, principal_derivatives(m, region, trial, y)


def update(m: HoekBrown, stress, strain_increment):
    """Elastic predictor, spectral decomposition, return, assembly and the
    consistent tangent on (eps_xx, eps_yy, gamma_xy), as mohr_coulomb.update
    (whose rotation term it shares); with four strains, axisymmetry: the
    third stress is the hoop one and the tangent is 4 x 4 on (eps_r, eps_z,
    eps_theta, gamma_rz)."""
    axisymmetric = len(strain_increment) == 4
    d = (axisymmetric_stress_increment(m.young, m.poisson, strain_increment) if axisymmetric
         else stress_increment(m.young, m.poisson, strain_increment))
    t = tuple(s + ds for s, ds in zip(stress, d))
    p_hi, p_lo, theta = principal_in_plane(t[0], t[1], t[3])
    values = sorted([("hi", p_hi), ("lo", p_lo), ("zz", t[2])], key=lambda kv: kv[1], reverse=True)
    trial = tuple(v for _, v in values)
    returned, region, p = m.principal_update(trial)
    names = [n for n, _ in values]
    tangent = _tangent(m, names, trial, returned, p, theta, axisymmetric)
    if region == "elastic":
        return t, region, tangent
    new = {name: s for (name, _), s in zip(values, returned)}
    c, s = math.cos(theta), math.sin(theta)
    hi, lo = new["hi"], new["lo"]
    return ((hi * c * c + lo * s * s, hi * s * s + lo * c * c, new["zz"], (hi - lo) * s * c),
            region, tangent)


def _tangent(m: HoekBrown, names, trial, returned, p, theta, axisymmetric=False):
    """d sigma / d eps on (xx, yy, xy) from P: the assembly of
    mohr_coulomb._tangent (de Souza Neto et al. 2008, Appendix A, Box A.3;
    Clausen 2007, Eq. 4.44 for the shear term). In axisymmetry the hoop
    direction keeps its row and column of C = P De and does not rotate:
    4 x 4 on (r, z, theta, rz), as mohr_coulomb._tangent."""
    g, k = m.shear_modulus, m.bulk_modulus
    lam = k - 2.0 * g / 3.0
    where = {name: i for i, name in enumerate(names)}
    h, l_ = where["hi"], where["lo"]

    def c(i, j):
        return sum(p[i][q] * (lam + (2.0 * g if q == j else 0.0)) for q in range(3))

    gap = trial[h] - trial[l_]
    if abs(gap) > TOLERANCE * max(1.0, abs(trial[h]), abs(trial[l_])):
        shear = g * (returned[h] - returned[l_]) / gap
    else:
        shear = g * (p[h][h] - p[h][l_])
    cs, sn = math.cos(theta), math.sin(theta)
    if axisymmetric:
        z = where["zz"]
        a = [[cs * cs, sn * sn, 0.0, -2.0 * sn * cs], [sn * sn, cs * cs, 0.0, 2.0 * sn * cs],
             [0.0, 0.0, 1.0, 0.0], [sn * cs, -sn * cs, 0.0, cs * cs - sn * sn]]
        cp = [[c(h, h), c(h, l_), c(h, z), 0.0], [c(l_, h), c(l_, l_), c(l_, z), 0.0],
              [c(z, h), c(z, l_), c(z, z), 0.0], [0.0, 0.0, 0.0, shear]]
        ac = [[sum(a[i][q] * cp[q][j] for q in range(4)) for j in range(4)] for i in range(4)]
        return [[sum(ac[i][q] * a[j][q] for q in range(4)) for j in range(4)] for i in range(4)]
    a = [[cs * cs, sn * sn, -2.0 * sn * cs], [sn * sn, cs * cs, 2.0 * sn * cs],
         [sn * cs, -sn * cs, cs * cs - sn * sn]]
    cp = [[c(h, h), c(h, l_), 0.0], [c(l_, h), c(l_, l_), 0.0], [0.0, 0.0, shear]]
    ac = [[sum(a[i][q] * cp[q][j] for q in range(3)) for j in range(3)] for i in range(3)]
    return [[sum(ac[i][q] * a[j][q] for q in range(3)) for j in range(3)] for i in range(3)]
