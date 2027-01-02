# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The modified Cam-Clay law (Roscoe and Burland 1968) as Potts and Zdravković
write it, with its implicit integration (spec 023; docs/motor/leyes.md).

Source, read on the page: Potts, D. M. and Zdravković, L. (1999). *Finite
element analysis in geotechnical engineering: Theory*. Thomas Telford.

* the virgin consolidation line and the swelling lines, v + lambda ln p' =
  v1 and v + kappa ln p' = vs, Eq. (7.35), p. 161, with v1 "the specific
  volume at unit pressure on the virgin consolidation line" (Table 9.3,
  p. 263); the yield surface (J / (p' M_J))^2 - (p0'/p' - 1) = 0, Eq.
  (7.37), p. 161, and (IX.53), p. 291; the hardening dp0'/p0' = v
  d eps_v^p / (lambda - kappa), Eq. (7.38) and (VII.12); the elastic
  volumetric strain d eps_v^e = kappa dp' / (v p'), Eq. (7.39), with the
  bulk modulus K = v p' / kappa, Eq. (7.40) and (VII.13); associated flow
  (p. 163); the shear modulus constant, or of a constant Poisson's ratio
  G = 3 (1 - 2 nu) v p' / (2 (1 + nu) kappa), Eq. (7.51) and (VII.20), or
  proportional to the size of the yield surface, G = g p0' (Eq. VII.18; spec
  042, D29), the one of the source's example (Table 9.3, p. 263);
  the circle in the deviatoric plane, M_J constant, the generalisation of
  Roscoe and Burland (1968), §7.9.2, p. 167;
* the return algorithm (Borja and Lee 1990, App. IX.2.4, pp. 290-295): the
  plastic strains of the step from the flow direction at its END, with the
  elastic moduli of the start of the step; the "variable elasticity" one
  (Borja 1991, App. IX.3, pp. 296-300), with the elastic volumetric strain
  integrated exactly, eps_v^e = (kappa / v) ln(p'f / p'i) (Eq. VII.16, the
  same as (IX.83), printed there with kappa / lambda: an erratum, the
  integral of (VII.13) has v), and the hardening p0'f = p0'i exp(eps_v^p v /
  (lambda - kappa)), Eq. (IX.78); the specific volume constant within the
  step (App. VII.2, p. 189).

**Written in q** (the von Mises stress, q = sqrt(3) J, Eq. 9.29, p. 263;
M = sqrt(3) M_J): f = q^2 / M^2 + p' (p' - p_c) <= 0, with p_c the
preconsolidation pressure (P&Z's p0').

**The signs** (rule 10; spec 023, D8): the invariants of the law are
COMPRESSION POSITIVE, the soil-mechanics ones the source writes: p' = -tr
sigma / 3 and eps_v = -tr eps, from the engine's tension-positive stress
and strain. The deviator s = sigma + p' m stays tension positive (it does
not change sign with the convention of p').

**The step** (spec 023, D9). With v frozen at v_n, the unknowns are the
plastic volumetric strain x and the plastic multiplier g:

    p'  = p'_n exp(v (d eps_v - x) / kappa)
    p_c = p_c,n exp(v x / (lambda - kappa))
    s   = (s_n + 2 Gb de) / (1 + 6 Gb g / M^2)
    x   = g (2 p' - p_c)                          (the flow, d f / d p')
    f(p', q, p_c) = 0

de the deviatoric strain (tensorial shear); the plastic deviatoric strain
is g d f / d s = 3 g s / M^2. Gb is G, or with a constant Poisson's ratio
the secant one, Gb = alpha Kb, alpha = 3 (1 - 2 nu) / (2 (1 + nu)), Kb =
(p' - p'_n) / (d eps_v - x): what the hypoelastic law gives when the
elastic strain of the step is proportional (and Kb = v p'_n / kappa with no
elastic volumetric strain), or g p_c at the end of the step. A Newton on (x, g) with the analytic Jacobian,
from the elastic trial (x = g = 0); the consistent tangent by the implicit
function theorem.

**The state** (n_state 4): p_c, v, the plastic volumetric strain eps_v^p
(compression positive) and the mark of a surface enlarged at the start
(D7). A point starts with p_c = 0: the first step it integrates sets its
initial state from the stress at the start of that step, p_c = OCR p'_0
(OCR = p_c / p'_0, P&Z Table IX.4, p. 301) or the preconsolidation pressure
given, enlarged to the surface through the stress if the stress lies
outside it (and marked), and v0 = N - lambda ln(p_c / p_ref) + kappa ln(p_c
/ p'_0), the point on the swelling line through p_c (Fig. VII.1, p. 188).
At the end of every step v = v_n exp(-d eps_v), the definition of the
volumetric strain, d eps_v = -dv / v.

**The mode**: SHEAR when the point yields, and DRY besides when it yields
on the dry side, p' < p_c / 2 (P&Z p. 165, Fig. 7.18: softening).

Units: consistent (p_ref and G in the stress unit; M, lambda, kappa, N,
nu, OCR pure numbers). N is the specific volume on the virgin
consolidation line at p' = p_ref (D3).

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .laws import DRY, SHEAR, LawParameters, LawUpdate
from .mohr_coulomb import ReturnMappingError

#: the local Newton: the tolerances of the two residuals (x a strain, the
#: yield function relative to p_c,n^2) and the most iterations
TOL_FLOW, TOL_YIELD = 1e-14, 1e-12
MAX_NEWTON = 60
#: the relative margin within which an initial state is taken as on its
#: surface, not outside it
ON_SURFACE = 1e-9


@dataclass(frozen=True)
class ModifiedCamClay(LawParameters):
    """Material: M, lambda, kappa, N at p' = p_ref, and the shear modulus G
    (``constant_nu`` False) or Poisson's ratio nu (``constant_nu`` True) in
    ``shear``, or there g = G / p_c with ``of_size`` True; the initial surface by OCR (``ocr`` > 0) or by the
    preconsolidation pressure (``preconsolidation`` > 0)."""
    m: float
    lam: float
    kappa: float
    n: float
    p_ref: float
    shear: float
    constant_nu: bool = False
    ocr: float = 0.0
    preconsolidation: float = 0.0
    of_size: bool = False

    #: kind and row (interface.py): M, lambda, kappa, N, p_ref, G, nu or
    #: G / p_c, which of the three (0, 1, 2), OCR, p_c
    KIND = 7
    n_state = 4
    brittle = False
    #: its tangent with no increment changes with the stress (K = v p' /
    #: kappa): the solver factorises the tangent of every correction (spec
    #: 022, D30)
    stress_dependent = True

    def table_row(self) -> tuple[float, ...]:
        return (self.m, self.lam, self.kappa, self.n, self.p_ref, self.shear,
                2.0 if self.of_size else 1.0 if self.constant_nu else 0.0, self.ocr,
                self.preconsolidation)

    @classmethod
    def from_row(cls, row) -> "ModifiedCamClay":
        v = [float(x) for x in row[1:10]]
        return cls(v[0], v[1], v[2], v[3], v[4], v[5], v[6] == 1.0, v[7], v[8],
                   v[6] == 2.0)

    # E and nu of the contract: there are none (K changes with p'); nothing
    # reads them for this law (the places that would are refused by its
    # rule, spec 023, D14)
    @property
    def young(self) -> float:
        return math.nan

    @property
    def poisson(self) -> float:
        return self.shear if self.constant_nu else math.nan

    def elastic_key(self) -> tuple[float, ...]:
        """What its stiffness with no increment depends on: its parameters
        (and the stress, so solver._elastic_of never keeps it)."""
        return (float(self.KIND),) + self.table_row()

    @property
    def alpha(self) -> float:
        """G / K with a constant Poisson's ratio, Eq. (7.51)."""
        return 3.0 * (1.0 - 2.0 * self.shear) / (2.0 * (1.0 + self.shear))

    def integrate(self, stress, state, strain_increment) -> LawUpdate:
        return update(self, stress, state, strain_increment)


# ------------------------------------------------------------ invariants
def invariants(s) -> tuple[float, list[float], float]:
    """(p', the deviator, q^2) of the engine's stress s: p' compression
    positive, the deviator (xx, yy, zz, xy) tension positive."""
    p = -(s[0] + s[1] + s[2]) / 3.0
    dev = [s[0] + p, s[1] + p, s[2] + p, s[3]]
    return p, dev, _q2(dev)


def _q2(dev) -> float:
    """q^2 = 3/2 s:s, the shear component counted twice."""
    return 1.5 * (dev[0] * dev[0] + dev[1] * dev[1] + dev[2] * dev[2] + 2.0 * dev[3] * dev[3])


def yield_function(m: ModifiedCamClay, p: float, q2: float, pc: float) -> float:
    """f = q^2 / M^2 + p' (p' - p_c)."""
    return q2 / (m.m * m.m) + p * (p - pc)


def through(m: ModifiedCamClay, p: float, q2: float) -> float:
    """p_c of the surface through (p', q)."""
    return p + q2 / (m.m * m.m * p)


def specific_volume(m: ModifiedCamClay, p: float, pc: float) -> float:
    """v on the swelling line through p_c of the virgin line, at p' (Eq.
    7.35): v = N - lambda ln(p_c / p_ref) + kappa ln(p_c / p')."""
    return m.n - m.lam * math.log(pc / m.p_ref) + m.kappa * math.log(pc / p)


def initial_state(m: ModifiedCamClay, stress) -> tuple[float, float, float, float]:
    """(p_c, v, eps_v^p, mark) of a point whose first step starts at
    ``stress`` (the module's notes; D7)."""
    p, _dev, q2 = invariants(stress)
    if not p > 0.0:
        raise ReturnMappingError(
            f"Cam-Clay: the mean effective stress at the start is not compressive (p' = {p:.6g}): "
            "the law needs a compressive initial effective stress")
    pc = m.ocr * p if m.ocr > 0.0 else m.preconsolidation
    on = through(m, p, q2)
    mark = 0.0
    if pc < on * (1.0 - ON_SURFACE):
        pc, mark = on, 1.0
    pc = max(pc, on)
    v = specific_volume(m, p, pc)
    if not v > 1.0:
        raise ReturnMappingError(
            f"Cam-Clay: the initial specific volume v = {v:.6g} is not above 1 (N, lambda, "
            f"kappa and the initial stress p' = {p:.6g}, p_c = {pc:.6g})")
    return pc, v, 0.0, mark


# ------------------------------------------------------------ the step
def _phi(y: float) -> tuple[float, float]:
    """(expm1(y) / y, its derivative), with their series near 0."""
    if abs(y) < 1e-5:
        return 1.0 + y / 2.0 + y * y / 6.0, 0.5 + y / 3.0 + y * y / 8.0
    e = math.exp(y)
    return (e - 1.0) / y, (e * (y - 1.0) + 1.0) / (y * y)


class _Point:
    """The state of the step at (x, g) and its partial derivatives with
    respect to x, g and the inputs d eps_v and de (the module's notes)."""

    def __init__(self, m: ModifiedCamClay, pn: float, sn, pcn: float, v: float,
                 dv: float, de, x: float, g: float):
        mm = m.m * m.m
        c = v / m.kappa
        h = v / (m.lam - m.kappa)
        self.p = pn * math.exp(c * (dv - x))
        self.pc = pcn * math.exp(h * x)
        dp_dv, dp_dx = c * self.p, -c * self.p
        dpc_dx = h * self.pc
        if m.constant_nu:
            ph, dph = _phi(c * (dv - x))
            gb = m.alpha * pn * c * ph
            dgb = m.alpha * pn * c * c * dph            # d Gb / d (d eps_v)
            dgb_dx = -dgb
        elif m.of_size:
            gb, dgb, dgb_dx = m.shear * self.pc, 0.0, m.shear * dpc_dx
        else:
            gb, dgb, dgb_dx = m.shear, 0.0, 0.0
        tr = [a + 2.0 * gb * b for a, b in zip(sn, de)]
        w = (1.0, 1.0, 1.0, 2.0)
        big_q = _q2(tr)
        dq_dgb = 6.0 * sum(wi * ti * di for wi, ti, di in zip(w, tr, de))
        d = 1.0 + 6.0 * gb * g / mm
        dd_dgb, dd_dg = 6.0 * g / mm, 6.0 * gb / mm
        self.q2 = big_q / (d * d)
        dq2_dgb = dq_dgb / (d * d) - 2.0 * big_q / d ** 3 * dd_dgb
        dq2_dg = -2.0 * big_q / d ** 3 * dd_dg
        self.s = [t / d for t in tr]
        self.gb, self.d = gb, d
        # the residuals: R1 = x - g (2 p' - p_c), R2 = f / p_c,n^2
        scale = pcn * pcn
        slope = 2.0 * self.p - self.pc
        self.r1 = x - g * slope
        self.r2 = (self.q2 / mm + self.p * (self.p - self.pc)) / scale
        # their derivatives with respect to x and g
        dq2_dx = dq2_dgb * dgb_dx
        self.j = [[1.0 - g * (2.0 * dp_dx - dpc_dx), -slope],
                  [(dq2_dx / mm + slope * dp_dx - self.p * dpc_dx) / scale, dq2_dg / mm / scale]]
        # ... and with respect to the inputs z = (d eps_v, de_0..de_3)
        dq2_ddv = dq2_dgb * dgb
        self.r_z = [[-g * 2.0 * dp_dv, 0.0, 0.0, 0.0, 0.0],
                    [(dq2_ddv / mm + slope * dp_dv) / scale]
                    + [6.0 * gb * wi * ti / (d * d) / mm / scale for wi, ti in zip(w, tr)]]
        # the stress sigma_i = s_i - p' (i < 3), sigma_3 = s_3, and its
        # derivatives with respect to z, x and g
        ds_dgb = [2.0 * b / d - t / (d * d) * dd_dgb for b, t in zip(de, tr)]
        ds_dg = [-t / (d * d) * dd_dg for t in tr]
        self.sig_z = []
        self.sig_x = []
        self.sig_g = []
        for i in range(4):
            row = [ds_dgb[i] * dgb - (dp_dv if i < 3 else 0.0)]
            row += [2.0 * gb / d if k == i else 0.0 for k in range(4)]
            self.sig_z.append(row)
            self.sig_x.append(ds_dgb[i] * dgb_dx - (dp_dx if i < 3 else 0.0))
            self.sig_g.append(ds_dg[i])

    def stress(self) -> tuple[float, float, float, float]:
        return (self.s[0] - self.p, self.s[1] - self.p, self.s[2] - self.p, self.s[3])


def _solve2(a, b) -> tuple[float, float]:
    det = a[0][0] * a[1][1] - a[0][1] * a[1][0]
    if det == 0.0 or not math.isfinite(det):
        raise ReturnMappingError("Cam-Clay: the return has a singular Jacobian")
    return ((b[0] * a[1][1] - a[0][1] * b[1]) / det,
            (a[0][0] * b[1] - b[0] * a[1][0]) / det)


def _return(m, pn, sn, pcn, v, dv, de) -> tuple[_Point, float, float]:
    """The plastic step: Newton on (x, g) from the elastic trial, a
    correction halved while it does not lower the residual."""
    x = g = 0.0
    pt = _Point(m, pn, sn, pcn, v, dv, de, x, g)

    def size(q):
        return abs(q.r1) / TOL_FLOW + abs(q.r2) / TOL_YIELD
    for _ in range(MAX_NEWTON):
        if abs(pt.r1) <= TOL_FLOW and abs(pt.r2) <= TOL_YIELD:
            return pt, x, g
        dx, dg = _solve2(pt.j, (-pt.r1, -pt.r2))
        now = size(pt)
        for _half in range(40):
            xt, gt = x + dx, max(g + dg, 0.0)
            try:
                trial = _Point(m, pn, sn, pcn, v, dv, de, xt, gt)
            except OverflowError:
                trial = None
            if trial is not None and math.isfinite(trial.r2) and size(trial) < now:
                break
            dx, dg = 0.5 * dx, 0.5 * dg
        else:
            break
        x, g, pt = xt, gt, trial
    if abs(pt.r1) <= TOL_FLOW and abs(pt.r2) <= TOL_YIELD:
        return pt, x, g
    raise ReturnMappingError("Cam-Clay: the return does not converge (a step too large?)")


#: the inputs z = (d eps_v, de_0..de_3) with respect to the strain
#: increment (eps_xx, eps_yy, eps_zz, gamma_xy) of the engine
_DZ = [[-1.0, -1.0, -1.0, 0.0],
       [2.0 / 3.0, -1.0 / 3.0, -1.0 / 3.0, 0.0],
       [-1.0 / 3.0, 2.0 / 3.0, -1.0 / 3.0, 0.0],
       [-1.0 / 3.0, -1.0 / 3.0, 2.0 / 3.0, 0.0],
       [0.0, 0.0, 0.0, 0.5]]


def update(m: ModifiedCamClay, stress, state, strain_increment) -> LawUpdate:
    """The stress at the end of the step, the state, the mode and the
    consistent tangent (the module's notes)."""
    if not state or not state[0] > 0.0:
        state = initial_state(m, stress)
    pcn, v, epv, mark = (float(a) for a in state[:4])
    eps = list(strain_increment)
    n = len(eps)
    e4 = eps if n == 4 else [eps[0], eps[1], 0.0, eps[2]]
    pn, sn, _q = invariants(stress)
    if not pn > 0.0:
        raise ReturnMappingError(
            f"Cam-Clay: the mean effective stress is not compressive (p' = {pn:.6g})")
    dv = -(e4[0] + e4[1] + e4[2])
    de = [e4[0] + dv / 3.0, e4[1] + dv / 3.0, e4[2] + dv / 3.0, 0.5 * e4[3]]
    trial = _Point(m, pn, sn, pcn, v, dv, de, 0.0, 0.0)
    plastic = trial.r2 > TOL_YIELD
    if plastic:
        pt, x, _g = _return(m, pn, sn, pcn, v, dv, de)
        # dy/dz = -J^-1 dR/dz
        dy = [[0.0] * 5, [0.0] * 5]
        for k in range(5):
            a, b = _solve2(pt.j, (-pt.r_z[0][k], -pt.r_z[1][k]))
            dy[0][k], dy[1][k] = a, b
        total = [[pt.sig_z[i][k] + pt.sig_x[i] * dy[0][k] + pt.sig_g[i] * dy[1][k]
                  for k in range(5)] for i in range(4)]
        mode = SHEAR | (DRY if 2.0 * pt.p < pt.pc else 0)
        region = "dry" if mode & DRY else "wet"
    else:
        pt, x = trial, 0.0
        total = pt.sig_z
        mode, region = 0, "elastic"
    full = [[sum(total[i][k] * _DZ[k][j] for k in range(5)) for j in range(4)]
            for i in range(4)]
    rows = (0, 1, 2, 3) if n == 4 else (0, 1, 3)
    tangent = [[full[i][j] for j in rows] for i in rows]
    v1 = v * math.exp(-dv)
    if not v1 > 1.0:
        raise ReturnMappingError(f"Cam-Clay: the specific volume falls to v = {v1:.6g}, not above 1")
    return LawUpdate(pt.stress(), (pt.pc, v1, epv + x, mark), mode, tangent, region)


def cam_clay_problems(m: ModifiedCamClay) -> list[str]:
    """Why the parameters are not a material (spec 023, D2, D3, D7)."""
    values = (m.m, m.lam, m.kappa, m.n, m.p_ref, m.shear, m.ocr, m.preconsolidation)
    if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in values):
        return ["the Cam-Clay parameters must be finite numbers"]
    out = []
    if not m.m > 0.0:
        out.append("Cam-Clay needs M > 0")
    if not (0.0 < m.kappa < m.lam):
        out.append("Cam-Clay needs 0 < kappa < lambda")
    if not m.n > 1.0:
        out.append("Cam-Clay needs N > 1 (a specific volume)")
    if not m.p_ref > 0.0:
        out.append("Cam-Clay needs p_ref > 0")
    if m.constant_nu:
        if not -1.0 < m.shear < 0.5:
            out.append("Cam-Clay needs -1 < nu < 0.5")
    elif m.of_size:
        if not m.shear > 0.0:
            out.append("Cam-Clay needs G / p_c > 0")
    elif not m.shear > 0.0:
        out.append("Cam-Clay needs G > 0")
    if (m.ocr > 0.0) == (m.preconsolidation > 0.0):
        out.append("Cam-Clay needs either OCR >= 1 or the preconsolidation pressure > 0, "
                   "one of the two")
    elif m.ocr > 0.0 and m.ocr < 1.0:
        out.append("Cam-Clay needs OCR >= 1")
    return out
