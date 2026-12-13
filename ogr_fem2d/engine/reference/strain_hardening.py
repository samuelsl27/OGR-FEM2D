# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The hardening-softening Mohr-Coulomb of Vermeer and de Borst (spec 024):
friction hardening and cohesion softening with the effective plastic strain,
a non-associated flow with Rowe's mobilised dilatancy. Plane strain and
axisymmetry, in the reference only (spec 024, D1: the Rust variant hands a
stage with it to the reference).

Source, read on the page: Vermeer, P. A. and de Borst, R. (1984).
"Non-associated plasticity for soils, concrete and rock". HERON 29(3),
§6-7, pp. 32-43 (the same model in de Borst, R. (1986), *Non-linear
analysis of frictional materials*, PhD thesis, TU Delft, §4.2):

* tension positive, sigma_1 the major compressive stress in the source; in
  the order of mohr_coulomb.py (sigma_1 >= sigma_2 >= sigma_3, sigma_3 the
  major compression), tau* = (sigma_1 - sigma_3) / 2 and sigma* = -(sigma_1 +
  sigma_3) / 2;
* the yield function f = tau* - sigma* sin(phi*) - c* (Eq. 7.1), with the
  MOBILISED friction phi* and cohesion c* ("the term c cos phi* is simply
  replaced by c*"): it is mohr_coulomb's Phi = 2 f with c cos(phi) = c*;
* the hardening parameter, the effective plastic strain (Eqs. 6.3-6.4):
  d kappa = sqrt(2/3 (d eps_1^p^2 + d eps_2^p^2 + d eps_3^p^2)), with the
  plastic strain of the step. The source writes after Eq. (7.4) the rate
  lambda sqrt(1/3 (1 + sin phi* sin psi*)), which the flow (7.4) in the
  definition (6.3) does not give (it gives 1 + sin^2 psi*); p. 33 warns of
  "a parameter which is either exactly or approximately equal to the
  effective strain". Here the definition (spec 024, D2);
* the source's law (spec 024, D3): sin phi* = 2 sqrt(kappa eps_f) / (kappa +
  eps_f) sin phi below eps_f and sin phi above (Eq. 6.8; eps_f = 0, phi*
  = phi); c* = c exp(-(kappa / eps_c)^2) (Eq. 7.2), c "the cohesion of the
  intact material" (de Borst 1986, Eq. 4.26); with no eps_c, c* = c;
* or a table (kappa, phi, c) with c Mohr-Coulomb's (c* = c cos phi),
  linear in kappa between rows and its last row beyond (our definition: the
  source says "some function of the effective strain"; D3);
* the potential g = tau* - sigma* sin(psi*) (Eq. 7.3), the flow of
  mohr_coulomb with psi* for psi, two sides at an edge (the corners of the
  source, Eq. 7.7);
* Rowe's mobilised dilatancy (Eqs. 7.9-7.10): sin psi* = (sin phi* - sin
  phi_cv) / (1 - sin phi* sin phi_cv), sin phi_cv = (sin phi - sin psi) /
  (1 - sin phi sin psi) with the LIMIT values (the source's phi, or the
  last row of the table, and the limit dilatancy psi); with
  ``no_contraction`` psi* >= 0 ("psi* = 0 can be useful for phi* < phi_cv",
  p. 43; D4).

**The step** (spec 024, D7): backward Euler in principal stresses. For a
given kappa the return is mohr_coulomb's perfectly plastic one in closed
form (de Souza Neto et al. 2008, Box 8.4) with c*(kappa), phi*(kappa) and
psi*(kappa); kappa is the root of

    R(kappa) = kappa - kappa_n - sqrt(2/3) |C (sigma_trial - sigma(kappa))|,

C the elastic compliance in principal axes (so the norm is that of the
plastic strain of the step): the flow and the hardening at the END of the
step. R(kappa_n) < 0 when the trial yields; the bracket is widened from
kappa_n + sqrt(2/3)|C (sigma_trial - sigma(kappa_n))| (enough when it
hardens) and the root found by Brent's method. A softening faster than the
elasticity has no root: ReturnMappingError, and the engine cuts the step
(spec 007). The apex needs c*, sin phi* and sin psi* positive (mohr_coulomb
refuses it with psi = 0; with psi* < 0 the flow cannot give the dilation the
apex takes).

**The consistent tangent**: in principal axes d sigma / d sigma_trial = P +
(d S / d kappa) (x) d kappa / d sigma_trial, with P the region's
(mohr_coulomb.principal_derivatives), d kappa / d sigma_trial = -(dR /
d sigma_trial) / (dR / d kappa); d S / d kappa from the linear equations of
the region, A lambda = b, A_jk = g_j . d_k, b_j = g_j . sigma_trial - 2 c*,
differentiated with the derivatives of sin phi*, sin psi* and c* (our
derivation; the tests compare it with the numerical derivative); at the
apex sigma = (c* / sin phi*)(1, 1, 1). Then assembled as mohr_coulomb does
(App. A).

**The state** (n_state 4): (kappa, the mark, phi*, c*). The mark 0 is "not
started": in the first step a point integrates with the law, kappa_0 is
the smallest kappa >= 0 with the stress at the start of the step on or
inside the surface (D8; with no cohesion and phi*(0) = 0 the first surface is
the hydrostatic axis), the mark 1, or 2 when kappa_0 > 0; with no such kappa
(a stress above the law's greatest strength) ReturnMappingError. **The
mode**: SHEAR when it yields, and SOFTENING (laws.py) when it ends the step
with d f / d kappa > 0 at its stress: its strength falls with kappa (D9).

**The row of the material table** (interface.py; D24): E, nu, the limit phi,
psi, the law's c (the intact one; with a table, its last row's), eps_f,
eps_c (0: none), the form (0 the source's law, 1 a table), the option of the
dilatancy and the rows of the table. The table does not fit in the row: it
travels with the law (interface.Geometry.laws); a law rebuilt from its row
has no table and refuses to integrate.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from scipy.optimize import brentq

from . import mohr_coulomb as mc
from .elastic import axisymmetric_stress_increment, stress_increment
from .laws import SHEAR, SOFTENING, LawParameters, LawUpdate
from .mohr_coulomb import ReturnMappingError

#: the relative tolerance of the yield check (mohr_coulomb's)
TOLERANCE = mc.TOLERANCE
#: the most rows of a table (D3)
MAX_ROWS = 50
#: kappa never grows beyond this in one step (a strain of 100 %)
KAPPA_LIMIT = 1.0
#: the active surfaces of each region of mohr_coulomb's return
ACTIVE = {"plane": ("M",), "right edge": ("M", "MR"), "left edge": ("M", "ML")}


@dataclass(frozen=True)
class StrainHardening(LawParameters):
    """Material: E, nu; the limit friction ``phi`` and dilatancy ``psi``
    (radians) and the law's ``cohesion`` (the source's intact c; with a
    table, its last row's); the source's ``eps_f`` and ``eps_c`` (0: no
    softening), or a ``table`` of (kappa, phi in radians, c); Rowe's
    dilatancy with or without contraction. ``rows`` is the length of the
    table (a law rebuilt from its row keeps it with no table)."""
    young: float
    poisson: float
    phi: float
    psi: float
    cohesion: float
    eps_f: float = 0.0
    eps_c: float = 0.0
    table: tuple[tuple[float, float, float], ...] | None = None
    no_contraction: bool = False
    rows: int = 0

    #: kind and row (interface.py): E, nu, phi, psi, c, eps_f, eps_c, the
    #: form, the option of the dilatancy, the rows of the table
    KIND = 8
    n_state = 4
    brittle = False

    @classmethod
    def tabulated(cls, young: float, poisson: float, psi: float, table,
                  no_contraction: bool = False) -> "StrainHardening":
        """The law of a table (kappa, phi in radians, c): its limit phi and
        c, those of its last row."""
        rows = tuple((float(k), float(f), float(c)) for k, f, c in table)
        last = rows[-1] if rows else (0.0, 0.0, 0.0)
        return cls(young, poisson, last[1], psi, last[2], table=rows,
                   no_contraction=no_contraction, rows=len(rows))

    @property
    def is_table(self) -> bool:
        return self.table is not None or self.rows > 0

    def table_row(self) -> tuple[float, ...]:
        return (self.young, self.poisson, self.phi, self.psi, self.cohesion, self.eps_f, self.eps_c,
                1.0 if self.is_table else 0.0, 1.0 if self.no_contraction else 0.0,
                float(self.rows))

    @classmethod
    def from_row(cls, row) -> "StrainHardening":
        v = [float(x) for x in row[1:11]]
        return cls(v[0], v[1], v[2], v[3], v[4], v[5], v[6], None, v[8] != 0.0,
                   int(v[9]) if v[7] != 0.0 else 0)

    @property
    def shear_modulus(self) -> float:
        return self.young / (2.0 * (1.0 + self.poisson))

    @property
    def bulk_modulus(self) -> float:
        return self.young / (3.0 * (1.0 - 2.0 * self.poisson))

    def integrate(self, stress, state, strain_increment) -> LawUpdate:
        return update(self, stress, state, strain_increment)


# ------------------------------------------------ the functions of kappa
def hardening(m: StrainHardening, k: float) -> tuple[float, float, float, float]:
    """(sin phi*, its derivative, c*, its derivative) at kappa ``k``."""
    if m.table is not None:
        t = m.table
        if len(t) == 1 or k >= t[-1][0]:
            f, c, df, dc = t[-1][1], t[-1][2], 0.0, 0.0
        else:
            i = max(j for j in range(len(t) - 1) if t[j][0] <= k)
            (k0, f0, c0), (k1, f1, c1) = t[i], t[i + 1]
            df, dc = (f1 - f0) / (k1 - k0), (c1 - c0) / (k1 - k0)
            f, c = f0 + df * (k - k0), c0 + dc * (k - k0)
        sf, cf = math.sin(f), math.cos(f)
        return sf, cf * df, c * cf, dc * cf - c * sf * df
    if m.is_table:
        raise ValueError("the law was rebuilt from its row of the material table, which "
                         "does not hold its table (spec 024, D24): it cannot integrate")
    sp = math.sin(m.phi)
    if m.eps_f > 0.0 and k < m.eps_f:
        if k <= 0.0:
            s, ds = 0.0, math.inf
        else:
            root = math.sqrt(k * m.eps_f)
            s = 2.0 * root / (k + m.eps_f) * sp
            ds = sp * math.sqrt(m.eps_f) * (m.eps_f - k) / (math.sqrt(k) * (k + m.eps_f) ** 2)
    else:
        s, ds = sp, 0.0
    if m.eps_c > 0.0:
        c = m.cohesion * math.exp(-(k / m.eps_c) ** 2)
        dc = -2.0 * k / (m.eps_c * m.eps_c) * c
    else:
        c, dc = m.cohesion, 0.0
    return s, ds, c, dc


def sin_cv(m: StrainHardening) -> float:
    """sin phi_cv from the limit values, Eq. (7.10)."""
    sf, sp = math.sin(m.phi), math.sin(m.psi)
    return (sf - sp) / (1.0 - sf * sp)


def dilatancy(m: StrainHardening, s: float, ds: float) -> tuple[float, float]:
    """(sin psi*, its derivative in kappa) from sin phi* and its derivative,
    Eq. (7.9); with ``no_contraction``, not below 0 (D4)."""
    cv = sin_cv(m)
    den = 1.0 - s * cv
    sp = (s - cv) / den
    if m.no_contraction and sp < 0.0:
        return 0.0, 0.0
    dsp = 0.0 if ds == 0.0 else ds * (1.0 - cv * cv) / (den * den)
    return sp, dsp


def mobilised(m: StrainHardening, k: float) -> tuple[float, float, float]:
    """(phi*, c*, psi*) at kappa ``k``, phi* and psi* in radians."""
    s, ds, c, _dc = hardening(m, k)
    sp, _ = dilatancy(m, s, 0.0 if math.isinf(ds) else ds)
    return math.asin(s), c, math.asin(sp)


def _mohr_coulomb(m: StrainHardening, s: float, c: float, sp: float) -> mc.MohrCoulomb:
    """The perfectly plastic law with the mobilised values: c cos phi = c*."""
    return mc.MohrCoulomb(m.young, m.poisson, c / math.sqrt(1.0 - s * s), math.asin(s),
                          math.asin(sp))


def _phi_value(s1: float, s3: float, s: float, c: float) -> float:
    """mohr_coulomb's Phi = 2 f of Eq. (7.1)."""
    return s1 - s3 + (s1 + s3) * s - 2.0 * c


# ------------------------------------------------ the initial state (D8)
def initial_kappa(m: StrainHardening, principal: tuple[float, float, float]) -> float:
    """The smallest kappa >= 0 with the stress (principal values, any
    order) on or inside the surface; ReturnMappingError when none."""
    s1, s3 = max(principal), min(principal)
    scale = max(1.0, *(abs(x) for x in principal), abs(m.cohesion))

    def value(k):
        s, _ds, c, _dc = hardening(m, k)
        return _phi_value(s1, s3, s, c)
    if value(0.0) <= TOLERANCE * scale:
        return 0.0
    if m.table is not None:
        knots = [r[0] for r in m.table]
        grid = []
        for a, b in zip(knots, knots[1:]):
            grid += [a + (b - a) * i / 64 for i in range(64)]
        grid.append(knots[-1])
    else:
        top = max(m.eps_f, 3.0 * m.eps_c, 1e-12)
        grid = [0.0] + [top * 10.0 ** (-12.0 + 12.0 * i / 2000) for i in range(2001)]
    lo = 0.0
    for k in grid[1:]:
        if value(k) <= 0.0:
            hi = k
            for _ in range(200):
                mid = 0.5 * (lo + hi)
                if mid in (lo, hi):
                    break
                if value(mid) <= 0.0:
                    hi = mid
                else:
                    lo = mid
            return hi
        lo = k
    raise ReturnMappingError(
        "the initial stress is above the greatest strength of the hardening-softening law: "
        "no hardening parameter puts it inside the surface (spec 024, D8)")


# ------------------------------------------------ the step
class _At:
    """The perfectly plastic return at one kappa, and what the root and the
    tangent need of it."""

    def __init__(self, m: StrainHardening, trial, k: float, strict: bool = True):
        s, ds, c, dc = hardening(m, k)
        sp, dsp = dilatancy(m, s, 0.0 if math.isinf(ds) else ds)
        self.k, self.s, self.ds, self.c, self.dc, self.sp, self.dsp = k, s, ds, c, dc, sp, dsp
        self.law = _mohr_coulomb(m, s, c, sp)
        reachable = sp > 0.0 and s > 0.0
        try:
            self.returned, self.region, self.dgamma = mc.return_principal(self.law, trial)
        except ReturnMappingError:
            if strict:
                raise
            # mohr_coulomb refuses the apex with psi = 0: while kappa is sought,
            # the apex point still measures the plastic strain (below)
            apex = c / s if s > 0.0 else 0.0
            self.returned, self.region, self.dgamma = (apex, apex, apex), "apex", (0.0, 0.0)
            reachable = False
        # while kappa is sought, an apex the flow cannot reach only says that
        # kappa is too small: its (large) plastic strain still measures it
        if strict and self.region == "apex" and not reachable:
            raise ReturnMappingError(
                "return to the apex of the hardening-softening law with no dilatancy or no "
                "friction mobilised: the flow cannot give the dilation of the apex (spec "
                "024, D7)")
        e, nu = m.young, m.poisson
        d = [t - r for t, r in zip(trial, self.returned)]
        self.plastic = [(d[i] - nu * (d[(i + 1) % 3] + d[(i + 2) % 3])) / e for i in range(3)]
        self.norm = math.sqrt(2.0 / 3.0 * sum(x * x for x in self.plastic))


def _return(m: StrainHardening, trial, kn: float) -> _At:
    first = _At(m, trial, kn, strict=False)
    if first.region == "elastic" or first.norm == 0.0:
        return first

    def r(k):
        return k - kn - _At(m, trial, k, strict=False).norm
    lo, width = kn, max(first.norm, 1e-300)
    hi = kn + width
    while r(hi) < 0.0:
        lo, width = hi, 2.0 * width
        hi = kn + width
        if width > KAPPA_LIMIT:
            raise ReturnMappingError(
                "the hardening-softening law softens faster than its elasticity: no "
                "plastic strain balances the step (spec 024, D7); a smaller step may do")
    k = brentq(r, lo, hi, xtol=1e-300, rtol=4.0 * 2.0 ** -52, maxiter=300)
    return _At(m, trial, k)


def _dot(u, v) -> float:
    return sum(a * b for a, b in zip(u, v))


def _surface(name: str, x: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """The gradient (or the flow, with sin psi* for x) of a plane of the
    sextant, and its derivative in x."""
    if name == "M":
        return (1.0 + x, 0.0, -(1.0 - x)), (1.0, 0.0, 1.0)
    if name == "MR":
        return (1.0 + x, -(1.0 - x), 0.0), (1.0, 1.0, 0.0)
    return (0.0, 1.0 + x, -(1.0 - x)), (0.0, 1.0, 1.0)


def _d_sigma_d_kappa(at: _At, trial) -> list[float]:
    """d sigma / d kappa at fixed trial stresses, in the region of ``at``."""
    if at.region == "apex":
        return [(at.dc * at.s - at.c * at.ds) / (at.s * at.s)] * 3
    names = ACTIVE[at.region]
    lam = [at.dgamma[0]] if len(names) == 1 else list(at.dgamma)
    g = [_surface(n, at.s) for n in names]
    f = [_surface(n, at.sp) for n in names]
    d = [mc._stress_change(at.law, fl[0]) for fl in f]
    dd = [mc._stress_change(at.law, fl[1]) for fl in f]
    a = [[_dot(gj[0], dk) for dk in d] for gj in g]
    da = [[at.ds * _dot(gj[1], dk) + at.dsp * _dot(gj[0], ddk) for dk, ddk in zip(d, dd)]
          for gj in g]
    db = [at.ds * _dot(gj[1], trial) - 2.0 * at.dc for gj in g]
    rhs = [db[j] - sum(da[j][k] * lam[k] for k in range(len(names))) for j in range(len(names))]
    dlam = mc._solve(a, rhs)
    return [-sum(dlam[k] * d[k][i] + lam[k] * at.dsp * dd[k][i] for k in range(len(names)))
            for i in range(3)]


def _principal_tangent(m: StrainHardening, at: _At, trial) -> list[list[float]]:
    """d sigma_i / d sigma_trial_j with kappa implicit (the module's notes)."""
    p = mc.principal_derivatives(at.law, at.region)
    if at.region == "elastic" or at.norm == 0.0:
        return p
    dsk = _d_sigma_d_kappa(at, trial)
    e, nu = m.young, m.poisson
    comp = [[(1.0 if i == j else -nu) / e for j in range(3)] for i in range(3)]
    u = [2.0 / 3.0 * x / at.norm for x in at.plastic]          # d norm / d e
    uc = [sum(u[i] * comp[i][j] for i in range(3)) for j in range(3)]
    i_p = [[(1.0 if i == j else 0.0) - p[i][j] for j in range(3)] for i in range(3)]
    dr_dt = [-sum(uc[i] * i_p[i][j] for i in range(3)) for j in range(3)]
    dr_dk = 1.0 + _dot(uc, dsk)
    dk_dt = [-x / dr_dk for x in dr_dt]
    return [[p[i][j] + dsk[i] * dk_dt[j] for j in range(3)] for i in range(3)]


def update(m: StrainHardening, stress, state, strain_increment) -> LawUpdate:
    """The stress at the end of the step, the state, the mode and the
    consistent tangent (the module's notes): plane strain (three strain
    components) or axisymmetry (four)."""
    axisymmetric = len(strain_increment) == 4
    st = tuple(state) + (0.0,) * (4 - len(state))
    kn, mark = float(st[0]), float(st[1])
    if mark == 0.0:
        hi0, lo0, _t0 = mc.principal_in_plane(stress[0], stress[1], stress[3])
        kn = initial_kappa(m, (hi0, lo0, stress[2]))
        mark = 2.0 if kn > 0.0 else 1.0
    d = (axisymmetric_stress_increment(m.young, m.poisson, strain_increment)
         if axisymmetric else stress_increment(m.young, m.poisson, strain_increment))
    t = tuple(stress[i] + d[i] for i in range(4))
    p_hi, p_lo, theta = mc.principal_in_plane(t[0], t[1], t[3])
    values = [("hi", p_hi), ("lo", p_lo), ("zz", t[2])]
    values.sort(key=lambda kv: kv[1], reverse=True)
    trial = tuple(v for _, v in values)
    names = [name for name, _ in values]
    at = _return(m, trial, kn)
    pt = _principal_tangent(m, at, trial)
    tangent = mc._tangent(at.law, names, trial, at.returned, at.region, theta, axisymmetric,
                          p=pt)
    if at.region == "elastic" or at.norm == 0.0:
        k1, mode, region, out = kn, 0, "elastic", t
    else:
        k1, region = at.k, at.region
        s1, s3 = at.returned[0], at.returned[2]
        softening = (s1 + s3) * at.ds - 2.0 * at.dc > 0.0
        mode = SHEAR | (SOFTENING if softening else 0)
        new = {name: s for (name, _), s in zip(values, at.returned)}
        c, s = math.cos(theta), math.sin(theta)
        hi, lo = new["hi"], new["lo"]
        out = (hi * c * c + lo * s * s, hi * s * s + lo * c * c, new["zz"], (hi - lo) * s * c)
    s_end, _ds, c_end, _dc = hardening(m, k1)
    return LawUpdate(out, (k1, mark, math.asin(s_end), c_end), mode, tangent, region)


# ------------------------------------------------ the parameters
def strain_hardening_problems(m: StrainHardening) -> list[str]:
    """Why the parameters are not a material (spec 024, D3, D4)."""
    values = (m.young, m.poisson, m.phi, m.psi, m.cohesion, m.eps_f, m.eps_c)
    if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in values):
        return ["the parameters of the hardening-softening law must be finite numbers"]
    out = []
    if not m.young > 0.0:
        out.append("the hardening-softening law needs E > 0")
    if not -1.0 < m.poisson < 0.5:
        out.append("the hardening-softening law needs -1 < nu < 0.5")
    if m.table is not None:
        out += table_problems(m.table)
    else:
        if not 0.0 <= m.phi < 0.5 * math.pi:
            out.append("the hardening-softening law needs 0 <= phi < 90 degrees")
        if not m.cohesion >= 0.0:
            out.append("the hardening-softening law needs c >= 0")
        if not m.eps_f >= 0.0:
            out.append("the hardening-softening law needs eps_f >= 0")
        if not m.eps_c >= 0.0:
            out.append("the hardening-softening law needs eps_c >= 0 (0: no softening)")
        if m.phi == 0.0 and m.cohesion == 0.0:
            out.append("the hardening-softening law needs some strength: phi > 0 or c > 0")
    if not 0.0 <= m.psi <= m.phi:
        out.append("the hardening-softening law needs 0 <= psi <= the limit phi "
                   "(Eq. 7.10: phi_cv >= 0)")
    return out


def table_problems(table) -> list[str]:
    """Why a table (kappa, phi in radians, c) is not a law (D3; RF-7)."""
    rows = list(table)
    if not 1 <= len(rows) <= MAX_ROWS:
        return [f"a table of the hardening-softening law has 1 to {MAX_ROWS} rows"]
    if not all(len(r) == 3 and all(isinstance(x, (int, float)) and math.isfinite(x) for x in r)
               for r in rows):
        return ["a table of the hardening-softening law has rows of three finite numbers "
                "(kappa, phi, c)"]
    out = []
    if rows[0][0] != 0.0:
        out.append("a table of the hardening-softening law starts at kappa = 0")
    if any(b[0] <= a[0] for a, b in zip(rows, rows[1:])):
        out.append("the kappa of a table of the hardening-softening law must grow strictly "
                   "from row to row (no vertical drops, spec 024, D22)")
    if not all(0.0 <= r[1] < 0.5 * math.pi for r in rows):
        out.append("a table of the hardening-softening law needs 0 <= phi < 90 degrees")
    if not all(r[2] >= 0.0 for r in rows):
        out.append("a table of the hardening-softening law needs c >= 0")
    if rows[-1][1] == 0.0 and rows[-1][2] == 0.0:
        out.append("the last row of a table of the hardening-softening law needs some "
                   "strength: phi > 0 or c > 0")
    return out
