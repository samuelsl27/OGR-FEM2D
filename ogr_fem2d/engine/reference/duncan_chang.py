# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The hyperbolic law of Duncan and Chang (1970), with the bulk modulus of
Duncan et al. (1980) as the other choice of Poisson's ratio (spec 022, part
F, D22-D30; docs/motor/leyes.md).

Sources, read on the page:

* Duncan, J. M. and Chang, C.-Y. (1970). Nonlinear analysis of stress and
  strain in soils. *J. Soil Mech. Found. Div.*, ASCE, 96(SM5), 1629-1653:
  the initial modulus Ei = K pa (sigma_3 / pa)^n, Eq. (5); the strength
  (sigma_1 - sigma_3)_f = (2 c cos phi + 2 sigma_3 sin phi) / (1 - sin phi),
  Eq. (6); the tangent modulus Et = (1 - Rf S)^2 Ei with the stress level
  S = (sigma_1 - sigma_3) / (sigma_1 - sigma_3)_f, Eqs. (10)-(12); the
  unloading-reloading modulus Eur = Kur pa (sigma_3 / pa)^n, Eq. (13), "for
  any stage in a test for which the stress difference was smaller than the
  maximum value to which the specimen had previously been subjected"
  (pp. 1644-1645); in each increment the generalised Hooke's law, Eq. (15),
  with "the tangent modulus evaluated for the average stress conditions
  during the increment" (pp. 1642-1643); a constant Poisson's ratio
  (p. 1642); beyond the strength "a very small positive modulus value"
  (p. 1643), 10 psf in its footing, "arbitrarily" (p. 1648).
* Duncan, J. M., Byrne, P., Wong, K. S. and Mabry, P. (1980). Strength,
  stress-strain and bulk modulus parameters for finite element analyses of
  stresses and movements in soil masses. Report UCB/GT/80-01, University of
  California, Berkeley: the bulk modulus B = Kb pa (sigma_3 / pa)^m,
  Eq. (10), p. 16, independent of the stress level (p. 13); its limits,
  B = Et/3 where (10) gives less and B = 17 Et where it gives more, with
  nu_t = 1/2 - Et / (6 B) (p. 18); the plane-strain stiffness of E and B,
  Eq. (1), p. 4, the isotropic one with the bulk modulus B and the shear
  modulus G = 3 B E / (9 B - E); and the friction angle of a cohesionless
  soil that falls with the confining pressure, phi = phi_0 - Delta_phi
  log10(sigma_3 / pa), Eq. (12), p. 32, "within the range of pressures
  encompassed by the test results" (spec 042, D30).

**sigma_1 and sigma_3** are the major and the minor of the THREE principal
stresses, COMPRESSION POSITIVE (the source's; in plane strain the
out-of-plane stress takes part, p. 1636): from the engine's stress, tension
positive (rule 10), sigma_1 = -min and sigma_3 = -max. q = sigma_1 - sigma_3.

**The branch** (D23): the one state variable is q_max, the largest q the
point has had. In a step, q_ref = max(q_max, q at the start of the step)
(the initial stress counts as "previously subjected"). With Eur, if q at the
end of the step stays below q_ref, the step unloads or reloads; if not and
the step started on q_ref, it is primary loading; if it started below, the
step is split where reloading with Eur reaches q_ref, Eur before and primary
loading after. At the end, q_max = max(q_ref, q at the end).

**The jumps of the moduli are split exactly**: Eur to Et where reloading
reaches q_ref (above), and Et = (1 - Rf)^2 Ei to E_f where primary loading
reaches S = 1 (found with the hyperbola continued past S = 1); each split by
Illinois' false position on the fraction of the strain increment. Any other
piece whose average is not found (a jump with sigma_3 crossing 0 when n = 0)
is halved, at most MAX_HALVINGS times; the last piece goes with the modulus
at its start.

**The moduli** (D26, D27, decisions of the owner of 2026-12-13): with
sigma_3 <= 0, E = E_f (mode TENSION); in primary loading with S >= 1 (or a
strength <= 0), E = E_f (mode SHEAR); no modulus is ever below E_f. In the
bulk form, B of (10) is 0 with sigma_3 <= 0 and the limits take it to E/3.

**The step** (D25): the source's average, solved exactly: with the
increment of stress x = D(sigma_m) d_eps and sigma_m = sigma_0 + x / 2 (four
components, the out-of-plane one too), a local Newton on g(x) = x -
f(sigma_0 + x / 2) with J = d f / d sigma_m by the chain rule (through E and
nu or B, through sigma_1 and sigma_3, through the eigenvalues of the
in-plane tensor); a fixed point when Newton does not converge; if neither,
then the halvings above. The consistent tangent by the implicit function
theorem: (I - J/2)^-1 D(sigma_m), chained through the pieces of a split step
(the dependence of the split itself on the increment left out). This is
``integrate``, the law at a point: the bench's point (laboratory.py) and case
062, the source's stress paths "divided into small increments" (p. 1643).

**The step of a finite element analysis** (D33): the source's own, ``increment``,
the one the solver calls (solver.integrate_laws). "The soil is assumed to
behave linearly under each increment of load" (p. 1642), with the modulus "of
each element under each load increment ... evaluated ... using estimated
average values of stress for the increment; these values of stress were
estimated by linear extrapolation of the previously calculated load-induced
stresses" (p. 1646): sigma_m = sigma_0 + d_sigma_prev / 2, with d_sigma_prev
the change of stress of the point's previous step (0 in its first one: the
stress at the start), the branch decided at sigma_m (primary loading if its q
reaches q_ref, else unloading-reloading) and then sigma_1 = sigma_0 +
D(sigma_m) d_eps, linear in d_eps, with D(sigma_m) its exact tangent. So a
step of the solver is in equilibrium after its first correction, and the
discontinuities of the law (the branch at neutral loading, E_f at S = 1),
which a Newton on the exact update above does not get past (CHANGELOG_v0.0.95),
fall between steps. The state keeps q_max and d_sigma (n_state 5, the four
components); the extrapolation is in steps, as the source's equal increments:
a step cut in two by the solver, or the first of a stage, extrapolates the
whole previous one.

Units: consistent (K, Kur, Kb, n, m, Rf are pure numbers; c, pa and E_f in
the stress unit); phi in radians (rule 11).

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .laws import SHEAR, TENSION, LawParameters, LawUpdate
from .mohr_coulomb import ReturnMappingError

#: the local Newton: relative tolerance and the most iterations; then the
#: fixed point, with its own most iterations
TOLERANCE = 1e-12
MAX_NEWTON = 50
MAX_FIXED = 400
#: the limits of B (Duncan et al. 1980, p. 18): nu_t from 0 to 0.49
BULK_LOW, BULK_HIGH = 1.0 / 3.0, 17.0


@dataclass(frozen=True)
class DuncanChang(LawParameters):
    """Material: K, Kur, n, Rf, c, phi (radians), pa, E_f and Poisson's
    ratio: ``poisson`` constant (``bulk`` False), or the bulk modulus number
    ``kb`` and exponent ``m`` (``bulk`` True). A law of the common contract
    with one state variable, q_max."""
    k: float
    kur: float
    n: float
    rf: float
    cohesion: float
    phi: float
    pa: float
    failure_modulus: float
    poisson: float = 0.3
    kb: float = 0.0
    m: float = 0.0
    bulk: bool = False
    #: the reduction of phi (radians) for a 10-fold increase in sigma_3, Eq.
    #: (12) of Duncan et al. (1980): ``phi`` is then the one at sigma_3 = pa
    phi_drop: float = 0.0

    #: kind and row (interface.py): K, Kur, n, Rf, c, phi, pa, E_f, nu, Kb, m, bulk,
    #: the drop of phi
    KIND = 6
    n_state = 5
    brittle = False
    #: its tangent with no increment changes with the stress: the solver
    #: factorises the tangent of every correction (D30)
    stress_dependent = True

    def table_row(self) -> tuple[float, ...]:
        return (self.k, self.kur, self.n, self.rf, self.cohesion, self.phi, self.pa,
                self.failure_modulus, self.poisson, self.kb, self.m, 1.0 if self.bulk else 0.0,
                self.phi_drop)

    @classmethod
    def from_row(cls, row) -> "DuncanChang":
        v = [float(x) for x in row[1:14]]
        return cls(v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[8], v[9], v[10],
                   v[11] != 0.0, v[12])

    # E and nu of the contract: nominal, nothing reads them for this law (the
    # places that would are refused by its rule, D29): the unloading modulus
    # and Poisson's ratio at sigma_3 = pa
    @property
    def young(self) -> float:
        return self.kur * self.pa

    @property
    def nominal_poisson(self) -> float:
        if not self.bulk:
            return self.poisson
        e = self.young
        b = min(max(self.kb * self.pa, BULK_LOW * e), BULK_HIGH * e)
        return 0.5 - e / (6.0 * b)

    def elastic_key(self) -> tuple[float, ...]:
        """What its stiffness with no increment depends on: its parameters
        (the stress too, so solver._elastic_of never keeps it, D30)."""
        return (float(self.KIND),) + self.table_row()

    def integrate(self, stress, state, strain_increment) -> LawUpdate:
        return update(self, stress, state, strain_increment)

    def increment(self, stress, state, strain_increment) -> LawUpdate:
        """The step of a finite element analysis (D33; the module's notes)."""
        return source_step(self, stress, state, strain_increment)


# ------------------------------------------------------------ the stresses
def principal(s) -> tuple[float, float, list[float], list[float]]:
    """(sigma_1, sigma_3, d sigma_1 / d s, d sigma_3 / d s) of the engine's
    stress s (tension positive; components 0, 1 in the plane, 2 out of it,
    3 the shear), compression positive. The derivatives of the in-plane
    eigenvalues c +- R: (1/2 +- d/(2R), 1/2 -+ d/(2R), 0, +-s3/R), with d =
    (s0 - s1)/2; at R = 0, (1/2, 1/2, 0, 0); where two are equal, the mean of
    their gradients."""
    c = 0.5 * (s[0] + s[1])
    d = 0.5 * (s[0] - s[1])
    r = math.hypot(d, s[3])
    if r > 0.0:
        up = [0.5 + 0.5 * d / r, 0.5 - 0.5 * d / r, 0.0, s[3] / r]
        down = [0.5 - 0.5 * d / r, 0.5 + 0.5 * d / r, 0.0, -s[3] / r]
    else:
        up = down = [0.5, 0.5, 0.0, 0.0]
    values = ((c + r, up), (c - r, down), (s[2], [0.0, 0.0, 1.0, 0.0]))
    low = min(v[0] for v in values)
    high = max(v[0] for v in values)
    # equal principal stresses (sigma_theta = sigma_r in the triaxial): the
    # mean of their gradients, the derivative along the paths that keep them
    # equal and the mean of the two one-sided ones otherwise
    tie = 1e-12 * max(abs(s[0]) + abs(s[1]) + abs(s[2]) + abs(s[3]), 1e-300)

    def mean(target):
        grads = [g for v, g in values if abs(v - target) <= tie]
        if not grads:                      # a stress that is not finite
            raise ReturnMappingError("Duncan-Chang: a stress that is not a finite number")
        return [-sum(g[i] for g in grads) / len(grads) for i in range(4)]
    return -low, -high, mean(low), mean(high)


def deviator(s) -> float:
    """q = sigma_1 - sigma_3 of the engine's stress s."""
    s1, s3, _, _ = principal(s)
    return s1 - s3


def friction_range(drop: float) -> tuple[float, float] | None:
    """(the least, the greatest) phi of Eq. (12) with a strength that does not
    fall as sigma_3 grows; None when no phi has it (v0.0.218, on spec 042, D30).

    The equation is for the pressures of the tests (Duncan et al. 1980, p. 32)
    and has no limit out of them. With c = 0, (sigma_1 - sigma_3)_f = 2 sigma_3
    sin phi / (1 - sin phi), and its derivative is nought where

        tan phi (1 - sin phi) = drop / ln 10:

    there the tangent of the Mohr envelope is level. Below the sigma_3 of the
    greatest phi a cohesionless soil would gain strength as it loses its
    confinement (with Oroville's values, 62 kPa at pa / 250 and 665 kPa at pa /
    2000); past the one of the least, it would lose it as it is confined. Out
    of them phi stays at its limit, and the strength goes to nought with
    sigma_3."""
    # with s = sin phi, s^2 (1 - s) / (1 + s) = d^2: s^3 - s^2 + d^2 s + d^2 = 0,
    # its two positive roots by the trigonometric formula with s = 1/3 + t
    d2 = (drop / math.log(10.0)) ** 2
    a, b = d2 - 1.0 / 3.0, 4.0 * d2 / 3.0 - 2.0 / 27.0      # t^3 + a t + b = 0
    if 4.0 * a ** 3 + 27.0 * b ** 2 >= 0.0:
        return None
    r = 2.0 * math.sqrt(-a / 3.0)
    angle = math.acos(max(-1.0, min(1.0, 3.0 * b / (a * r)))) / 3.0
    least, most = (1.0 / 3.0 + r * math.cos(angle - turn) for turn in (2.0 * math.pi / 3.0, 0.0))
    return math.asin(max(least, 0.0)), math.asin(min(most, 1.0))


def friction(m: DuncanChang, s3: float) -> tuple[float, float]:
    """(phi, d phi / d sigma_3) at sigma_3 (compression positive), Eq. (12) of
    Duncan et al. (1980); constant without a drop, with no confinement and out
    of its ``friction_range``."""
    if m.phi_drop == 0.0 or s3 <= 0.0:
        return m.phi, 0.0
    phi = m.phi - m.phi_drop * math.log10(s3 / m.pa)
    least, most = friction_range(m.phi_drop)
    if not least < phi < most:
        return min(max(phi, least), most), 0.0
    return phi, -m.phi_drop / (s3 * math.log(10.0))


def strength_slope(m: DuncanChang, s3: float) -> tuple[float, float]:
    """((sigma_1 - sigma_3)_f, its derivative with respect to sigma_3)."""
    phi, d_phi = friction(m, s3)
    sin, cos = math.sin(phi), math.cos(phi)
    qf = (2.0 * m.cohesion * cos + 2.0 * s3 * sin) / (1.0 - sin)
    slope = 2.0 * sin / (1.0 - sin)
    if d_phi:
        # c = 0 with a drop (duncan_chang_problems)
        slope += 2.0 * s3 * cos / (1.0 - sin) ** 2 * d_phi
    return qf, slope


def strength(m: DuncanChang, s3: float) -> float:
    """(sigma_1 - sigma_3)_f at sigma_3 (compression positive), Eq. (6)."""
    return strength_slope(m, s3)[0]


#: the branches of the modulus: unloading-reloading, primary loading, and
#: primary loading without the switch to E_f at S = 1 (only to find where a
#: step reaches the strength)
UNLOAD, PRIMARY, EXTENDED = "unload", "primary", "extended"
#: how many times a step whose average stress is not found is halved; then
#: the piece is advanced with the modulus at its start
MAX_HALVINGS = 30


def modulus(m: DuncanChang, s1: float, s3: float, branch: str
            ) -> tuple[float, float, float, int]:
    """(E, dE/d sigma_1, dE/d sigma_3, mode) at sigma_1, sigma_3
    (compression positive): Eur in unloading-reloading, Et in primary
    loading (Eqs. 5, 6, 12, 13), E_f past the strength or with sigma_3 <= 0
    (D26, D27), never below E_f."""
    if s3 <= 0.0:
        return m.failure_modulus, 0.0, 0.0, TENSION
    base = m.pa * (s3 / m.pa) ** m.n
    d_base = m.n * base / s3
    if branch == UNLOAD:
        e, d1, d3, mode = m.kur * base, 0.0, m.kur * d_base, 0
    else:
        qf, d_qf = strength_slope(m, s3)
        q = s1 - s3
        if qf <= 0.0 or (q >= qf and branch == PRIMARY):
            return m.failure_modulus, 0.0, 0.0, SHEAR
        level = q / qf
        f = 1.0 - m.rf * level
        ei = m.k * base
        d_level_1 = 1.0 / qf
        d_level_3 = (-qf - q * d_qf) / (qf * qf)
        e = f * f * ei
        d1 = -2.0 * m.rf * f * d_level_1 * ei
        d3 = -2.0 * m.rf * f * d_level_3 * ei + f * f * m.k * d_base
        mode = 0
    if e < m.failure_modulus:
        return m.failure_modulus, 0.0, 0.0, mode
    return e, d1, d3, mode


def level(m: DuncanChang, s) -> float:
    """The stress level S of the engine's stress s (inf without strength)."""
    s1, s3, _, _ = principal(s)
    qf = strength(m, s3)
    return (s1 - s3) / qf if qf > 0.0 else math.inf


def bulk_modulus(m: DuncanChang, s3: float, e: float) -> tuple[float, float, float]:
    """(B, dB/dE, dB/d sigma_3): Eq. (10) of Duncan et al. (1980), 0 with
    sigma_3 <= 0, within E/3 and 17 E (p. 18)."""
    if s3 > 0.0:
        bf = m.kb * m.pa * (s3 / m.pa) ** m.m
        d_bf = m.m * bf / s3
    else:
        bf, d_bf = 0.0, 0.0
    if bf < BULK_LOW * e:
        return BULK_LOW * e, BULK_LOW, 0.0
    if bf > BULK_HIGH * e:
        return BULK_HIGH * e, BULK_HIGH, 0.0
    return bf, 0.0, d_bf


def lame(m: DuncanChang, s, branch: str):
    """(lambda, mu, d lambda / d s, d mu / d s, mode) at the stress s."""
    s1, s3, ds1, ds3 = principal(s)
    e, de1, de3, mode = modulus(m, s1, s3, branch)
    de = [de1 * a + de3 * b for a, b in zip(ds1, ds3)]
    if not m.bulk:
        nu = m.poisson
        lam_e = nu / ((1.0 + nu) * (1.0 - 2.0 * nu))
        mu_e = 1.0 / (2.0 * (1.0 + nu))
        return (lam_e * e, mu_e * e, [lam_e * x for x in de], [mu_e * x for x in de], mode)
    b, db_de, db_d3 = bulk_modulus(m, s3, e)
    db = [db_de * x + db_d3 * y for x, y in zip(de, ds3)]
    den = 9.0 * b - e
    g = 3.0 * b * e / den
    dg_de = 27.0 * b * b / (den * den)
    dg_db = -3.0 * e * e / (den * den)
    dg = [dg_de * x + dg_db * y for x, y in zip(de, db)]
    lam = b - 2.0 * g / 3.0
    dlam = [y - 2.0 * z / 3.0 for y, z in zip(db, dg)]
    return lam, g, dlam, dg, mode


def _increment(lam: float, mu: float, eps) -> list[float]:
    """D eps on the four components of the stress, Eq. (15) of the source
    (the isotropic law): in plane strain eps = (exx, eyy, gxy) and the
    out-of-plane strain is 0; in axisymmetry (er, ez, et, grz)."""
    if len(eps) == 4:
        tr = eps[0] + eps[1] + eps[2]
        return [lam * tr + 2.0 * mu * eps[0], lam * tr + 2.0 * mu * eps[1],
                lam * tr + 2.0 * mu * eps[2], mu * eps[3]]
    tr = eps[0] + eps[1]
    return [lam * tr + 2.0 * mu * eps[0], lam * tr + 2.0 * mu * eps[1], lam * tr, mu * eps[2]]


def _by_lame(eps) -> tuple[list[float], list[float]]:
    """(d increment / d lambda, d increment / d mu)."""
    if len(eps) == 4:
        tr = eps[0] + eps[1] + eps[2]
        return [tr, tr, tr, 0.0], [2.0 * eps[0], 2.0 * eps[1], 2.0 * eps[2], eps[3]]
    tr = eps[0] + eps[1]
    return [tr, tr, tr, 0.0], [2.0 * eps[0], 2.0 * eps[1], 0.0, eps[2]]


def _matrix(lam: float, mu: float, n_eps: int) -> list[list[float]]:
    """D on the four stress components (rows) and the strains (columns)."""
    a = lam + 2.0 * mu
    if n_eps == 4:
        return [[a, lam, lam, 0.0], [lam, a, lam, 0.0], [lam, lam, a, 0.0], [0.0, 0.0, 0.0, mu]]
    return [[a, lam, 0.0], [lam, a, 0.0], [lam, lam, 0.0], [0.0, 0.0, mu]]


def _solve4(a, b):
    """x of the 4 x 4 system a x = b (b a vector, or a matrix 4 x k as a list
    of rows), by Gauss with partial pivoting."""
    n = 4
    cols = len(b[0]) if isinstance(b[0], list) else 0
    m = [list(a[i]) + (list(b[i]) if cols else [b[i]]) for i in range(n)]
    for k in range(n):
        p = max(range(k, n), key=lambda i: abs(m[i][k]))
        if m[p][k] == 0.0:
            raise ReturnMappingError("Duncan-Chang: singular local system")
        m[k], m[p] = m[p], m[k]
        for i in range(k + 1, n):
            f = m[i][k] / m[k][k]
            for j in range(k, len(m[k])):
                m[i][j] -= f * m[k][j]
    width = max(cols, 1)
    x = [[0.0] * width for _ in range(n)]
    for i in reversed(range(n)):
        for c in range(width):
            v = m[i][n + c] - sum(m[i][j] * x[j][c] for j in range(i + 1, n))
            x[i][c] = v / m[i][i]
    return x if cols else [row[0] for row in x]


def _mm(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))]
            for i in range(len(a))]


class _Piece:
    """A piece of a step: its end, mode, d end / d start (4 x 4) and d end /
    d eps of the piece (4 x n)."""
    __slots__ = ("end", "mode", "a", "t")

    def __init__(self, end, mode, a, t):
        self.end, self.mode, self.a, self.t = end, mode, a, t


def _derivatives(jac, lam, mu, n_eps):
    """(d end / d start, d end / d eps) of the average of the step: with
    x = f(s0 + x/2), (I - J/2) dx = J ds0 + D d eps."""
    a = [[(1.0 if i == j else 0.0) - 0.5 * jac[i][j] for j in range(4)] for i in range(4)]
    cols = _solve4(a, [list(row) + list(d) for row, d in zip(jac, _matrix(lam, mu, n_eps))])
    da = [[(1.0 if i == j else 0.0) + cols[i][j] for j in range(4)] for i in range(4)]
    return da, [row[4:] for row in cols]


def _step(m: DuncanChang, s0, eps, branch: str):
    """One piece on one branch, the average of the source solved by the
    local Newton (then the fixed point): a _Piece, or None if neither
    converges (or an iterate leaves the finite numbers)."""
    try:
        return _solve_step(m, s0, eps, branch)
    except (ReturnMappingError, ArithmeticError, ValueError):
        return None


def _solve_step(m: DuncanChang, s0, eps, branch: str):
    dl, dm = _by_lame(eps)

    def residual(x):
        sm = [a + 0.5 * b for a, b in zip(s0, x)]
        lam, mu, dlam, dmu, mode = lame(m, sm, branch)
        f = _increment(lam, mu, eps)
        jac = [[dl[i] * dlam[j] + dm[i] * dmu[j] for j in range(4)] for i in range(4)]
        return [a - b for a, b in zip(x, f)], f, lam, mu, jac, mode

    def done(x, lam, mu, jac, mode):
        da, dt = _derivatives(jac, lam, mu, len(eps))
        return _Piece([a + b for a, b in zip(s0, x)], mode, da, dt)

    scale = max(sum(abs(v) for v in s0), 1e-300)
    lam0, mu0, _, _, _ = lame(m, s0, branch)
    x = _increment(lam0, mu0, eps)
    for _ in range(MAX_NEWTON):
        g, f, lam, mu, jac, mode = residual(x)
        if sum(abs(v) for v in g) <= TOLERANCE * (scale + sum(abs(v) for v in f)):
            return done(x, lam, mu, jac, mode)
        a = [[(1.0 if i == j else 0.0) - 0.5 * jac[i][j] for j in range(4)] for i in range(4)]
        try:
            dx = _solve4(a, g)
        except ReturnMappingError:
            break
        x = [xi - di for xi, di in zip(x, dx)]
        if not all(math.isfinite(v) for v in x):
            break
    x = _increment(lam0, mu0, eps)
    for _ in range(MAX_FIXED):
        g, f, lam, mu, jac, mode = residual(x)
        if sum(abs(v) for v in g) <= TOLERANCE * (scale + sum(abs(v) for v in f)):
            return done(x, lam, mu, jac, mode)
        x = f
    return None


def _explicit(m: DuncanChang, s0, eps, branch: str) -> _Piece:
    """A piece advanced with the modulus at its start (the last resort of
    a piece at a jump of the moduli, MAX_HALVINGS deep)."""
    lam, mu, dlam, dmu, mode = lame(m, s0, branch)
    dl, dm = _by_lame(eps)
    x = _increment(lam, mu, eps)
    da = [[(1.0 if i == j else 0.0) + dl[i] * dlam[j] + dm[i] * dmu[j] for j in range(4)]
          for i in range(4)]
    return _Piece([a + b for a, b in zip(s0, x)], mode, da, _matrix(lam, mu, len(eps)))


def _root(h, lo: float, hi: float, h_lo: float, h_hi: float) -> float:
    """The root of h in (lo, hi), h_lo < 0 < h_hi: Illinois' false position."""
    side, a = 0, hi
    for _ in range(100):
        a = hi - h_hi * (hi - lo) / (h_hi - h_lo)
        ha = h(a)
        if abs(ha) <= 1e-13 or hi - lo <= 1e-15:
            return a
        if ha > 0.0:
            hi, h_hi = a, ha
            if side == -1:
                h_lo *= 0.5
            side = -1
        else:
            lo, h_lo = a, ha
            if side == 1:
                h_hi *= 0.5
            side = 1
    return a


class _NoAverage(Exception):
    """A piece whose average stress is not found."""


def _deviator_gradient(s) -> list[float]:
    """d q / d s."""
    _s1, _s3, d1, d3 = principal(s)
    return [a - b for a, b in zip(d1, d3)]


def _level_gradient(m: DuncanChang, s) -> list[float]:
    """d S / d s, with S = q / qf(sigma_3)."""
    s1, s3, d1, d3 = principal(s)
    qf, d_qf = strength_slope(m, s3)
    q = s1 - s3
    return [(a - b) / qf - q / (qf * qf) * d_qf * b for a, b in zip(d1, d3)]


class _Path:
    """The step as it goes, piece after piece: the stress, its derivative
    with respect to the step's strain increment (4 x n), the strain still to
    go and its derivative (n x n), the mode. A share of the strain that is a
    root (where a jump of the moduli is reached) carries its own derivative
    (implicit function theorem on the condition), so that the tangent of a
    split step is the derivative of the update."""

    def __init__(self, s, sigma, eps, rest):
        self.s, self.sigma, self.eps, self.rest, self.mode = s, sigma, eps, rest, 0

    def copy(self):
        p = _Path(list(self.s), [list(r) for r in self.sigma], list(self.eps),
                  [list(r) for r in self.rest])
        p.mode = self.mode
        return p

    def take(self, m: DuncanChang, branch: str, share: float, gradient=None):
        """Advance by share of the strain still to go on branch; with
        gradient (of the condition that fixed the share, at the end of the
        piece), the share's derivative is taken into account."""
        n = len(self.eps)
        e = self.eps
        piece = _step(m, self.s, [share * x for x in e], branch)
        if piece is None:
            raise _NoAverage
        a, t = piece.a, piece.t
        a_sigma = _mm(a, self.sigma)
        t_rest = _mm(t, self.rest)
        if gradient is None:
            d_share = [0.0] * n
        else:
            te = [sum(t[i][j] * e[j] for j in range(n)) for i in range(4)]
            den = sum(w * v for w, v in zip(gradient, te))
            num = [sum(gradient[i] * (a_sigma[i][j] + share * t_rest[i][j]) for i in range(4))
                   for j in range(n)]
            d_share = [-x / den for x in num] if den != 0.0 else [0.0] * n
        d_eps = [[share * self.rest[i][j] + e[i] * d_share[j] for j in range(n)]
                 for i in range(n)]
        self.sigma = [[a_sigma[i][j] + sum(t[i][k] * d_eps[k][j] for k in range(n))
                       for j in range(n)] for i in range(4)]
        self.rest = [[(1.0 - share) * self.rest[i][j] - e[i] * d_share[j] for j in range(n)]
                     for i in range(n)]
        self.eps = [(1.0 - share) * x for x in e]
        self.s = piece.end
        self.mode = piece.mode
        return self


def _failed() -> ReturnMappingError:
    return ReturnMappingError("Duncan-Chang: the step does not converge "
                              "(the average stress of the step is not found)")


def _share(m: DuncanChang, s, eps, branch: str, condition, at_start: float, at_end: float):
    """The share of eps at which condition(end of the piece) = 0, between
    at_start < 0 and at_end > 0 (Illinois' false position)."""
    def h(b):
        piece = _step(m, s, [b * e for e in eps], branch)
        if piece is None:
            raise _NoAverage
        return condition(piece.end)
    return _root(h, 0.0, 1.0, at_start, at_end)


def _advance(m: DuncanChang, path: _Path, q_ref: float, depth: int):
    """The step on path from q_ref: (path at the end, region, q_max).
    Unloading if, with Eur, q stays below q_ref; else primary loading, after
    reloading with Eur up to q_ref if it started below (D23). A step whose
    average is not found is halved."""
    s0 = path.s
    q0 = deviator(s0)
    region = "loading"
    try:
        unload = _step(m, s0, path.eps, UNLOAD)
        if unload is None:
            raise _NoAverage
        if deviator(unload.end) < q_ref:
            work = path.copy().take(m, UNLOAD, 1.0)
            region = "unloading"
        else:
            work = path.copy()
            if q0 < q_ref * (1.0 - TOLERANCE):
                a = _share(m, s0, work.eps, UNLOAD, lambda x: deviator(x) - q_ref,
                           q0 - q_ref, deviator(unload.end) - q_ref)
                piece = _step(m, s0, [a * e for e in work.eps], UNLOAD)
                work.take(m, UNLOAD, a, _deviator_gradient(piece.end))
                region = "reloading past the maximum"
            start = level(m, work.s)
            got = _step(m, work.s, work.eps, PRIMARY)
            whole = None
            if not (start >= 1.0 or principal(work.s)[1] <= 0.0 or (
                    got is not None and level(m, got.end) < 1.0)):
                whole = _step(m, work.s, work.eps, EXTENDED)
            if whole is not None and level(m, whole.end) >= 1.0:
                # where along the rest S reaches 1, with the hyperbola past it
                b = _share(m, work.s, work.eps, EXTENDED, lambda x: level(m, x) - 1.0,
                           start - 1.0, level(m, whole.end) - 1.0)
                piece = _step(m, work.s, [b * e for e in work.eps], EXTENDED)
                work.take(m, EXTENDED, b, _level_gradient(m, piece.end))
            work.take(m, PRIMARY, 1.0)
    except _NoAverage:
        if depth >= MAX_HALVINGS:
            branch = UNLOAD if (unload is not None and deviator(unload.end) < q_ref) else PRIMARY
            work = path.copy()
            n = len(work.eps)
            ex = _explicit(m, work.s, work.eps, branch)
            work.sigma = [[sum(ex.a[i][k] * work.sigma[k][j] for k in range(4))
                           + sum(ex.t[i][k] * work.rest[k][j] for k in range(n))
                           for j in range(n)] for i in range(4)]
            work.s, work.mode = ex.end, ex.mode
            work.eps = [0.0] * n
            work.rest = [[0.0] * n for _ in range(n)]
            return work, "explicit", max(q_ref, deviator(work.s))
        first = path.copy()
        first.eps = [0.5 * e for e in path.eps]
        first.rest = [[0.5 * v for v in row] for row in path.rest]
        half, _r1, q1 = _advance(m, first, q_ref, depth + 1)
        half.eps = [0.5 * e for e in path.eps]
        half.rest = [[0.5 * v for v in row] for row in path.rest]
        return _advance(m, half, q1, depth + 1)
    if work.mode == SHEAR:
        region = "failure"
    elif work.mode == TENSION:
        region = "no confinement"
    return work, region, max(q_ref, deviator(work.s))


def update(m: DuncanChang, stress, state, strain_increment) -> LawUpdate:
    """The stress at the end of the step, q_max, the mode and the consistent
    tangent (see the module's notes)."""
    s0 = list(stress)
    eps = list(strain_increment)
    n = len(eps)
    q_ref = max(state[0] if state else 0.0, deviator(s0))
    path = _Path(s0, [[0.0] * n for _ in range(4)], eps,
                 [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)])
    path, region, q_max = _advance(m, path, q_ref, 0)
    rows = (0, 1, 2, 3) if n == 4 else (0, 1, 3)
    change = tuple(b - a for a, b in zip(s0, path.s))
    return LawUpdate(tuple(path.s), (q_max,) + change, path.mode,
                     [list(path.sigma[i]) for i in rows],
                     region)


def source_step(m: DuncanChang, stress, state, strain_increment) -> LawUpdate:
    """The step of a finite element analysis (D33): linear in the strain
    increment, with the modulus of the average stress of the step estimated
    by extrapolating the previous step of the point (Duncan and Chang 1970,
    pp. 1642 and 1646). The state: (q_max, the change of stress of the
    step)."""
    s0 = list(stress)
    eps = list(strain_increment)
    n = len(eps)
    q_max = state[0] if state else 0.0
    last = list(state[1:5]) if len(state) >= 5 else [0.0] * 4
    q_ref = max(q_max, deviator(s0))
    sm = [a + 0.5 * b for a, b in zip(s0, last)]
    branch = PRIMARY if deviator(sm) >= q_ref * (1.0 - TOLERANCE) else UNLOAD
    lam, mu, _dl, _dm, mode = lame(m, sm, branch)
    change = _increment(lam, mu, eps)
    s1 = tuple(a + b for a, b in zip(s0, change))
    full = _matrix(lam, mu, n)
    rows = (0, 1, 2, 3) if n == 4 else (0, 1, 3)
    region = ("failure" if mode == SHEAR else "no confinement" if mode == TENSION
              else "loading" if branch == PRIMARY else "unloading")
    return LawUpdate(s1, (max(q_ref, deviator(s1)),) + tuple(change), mode,
                     [list(full[i]) for i in rows], region)


def duncan_chang_problems(m: DuncanChang) -> list[str]:
    """Why the parameters are not a material (D29)."""
    values = (m.k, m.kur, m.n, m.rf, m.cohesion, m.phi, m.pa, m.failure_modulus,
              m.poisson, m.kb, m.m, m.phi_drop)
    if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in values):
        return ["the Duncan-Chang parameters must be finite numbers"]
    out = []
    if not (m.k > 0.0 and m.kur > 0.0 and m.pa > 0.0 and m.failure_modulus > 0.0):
        out.append("Duncan-Chang needs K, Kur, pa and E_f > 0")
    if m.n < 0.0:
        out.append("Duncan-Chang needs n >= 0")
    if not 0.0 < m.rf < 1.0:
        out.append("Duncan-Chang needs 0 < Rf < 1")
    if not (m.cohesion >= 0.0 and 0.0 <= m.phi < 0.5 * math.pi
            and (m.cohesion > 0.0 or m.phi > 0.0)):
        out.append("Duncan-Chang needs c >= 0, 0 <= phi < 90 degrees and c > 0 or phi > 0")
    if m.phi_drop < 0.0:
        out.append("Duncan-Chang needs Delta_phi >= 0")
    if m.phi_drop > 0.0 and m.cohesion > 0.0:
        out.append("phi falls with sigma_3 only in a cohesionless soil, c = 0 (Duncan et al. "
                   "1980, p. 30)")
    elif m.phi_drop > 0.0:
        within = friction_range(m.phi_drop)
        if within is None or not within[0] < m.phi < within[1]:
            out.append("with phi_0 and Delta_phi the strength falls as sigma_3 grows at "
                       "sigma_3 = pa already: Delta_phi is too large for phi_0")
    if m.bulk:
        if not m.kb > 0.0:
            out.append("Duncan-Chang needs Kb > 0")
    elif not 0.0 <= m.poisson < 0.5:
        out.append("Duncan-Chang needs 0 <= nu < 0.5")
    return out
