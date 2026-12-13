# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The drained and undrained triaxial tests of modified Cam-Clay in closed form
(spec 023, D15, D16), for the tests and for case 065 (not a test file: the
runner only collects test_*.py). Compression positive, the stresses in kPa.

Source, read on the page: Potts, D. M. and Zdravković, L. (1999). *Finite
element analysis in geotechnical engineering: Theory*, App. VII.2,
pp. 186-195, written there in J = q / sqrt(3) and M_J = M / sqrt(3), "the
specific volume constant over the limits of the integrals" (p. 189):

* the drained path from (p'_i, q_i), dq = 3 dp' (Eq. VII.14); the elastic
  volumetric strain (kappa / v) ln(p'_c / p'_i), Eq. (VII.16); the plastic
  one ((lambda - kappa) / v) ln(p_c,c / p_c,y) on the surface, from Eqs.
  (VII.12) and (VII.24); the plastic deviatoric strain of the flow
  d eps_q^p = d eps_v^p 2 eta / (M^2 - eta^2), eta = q / p', from Eq.
  (VII.25), integrated along the path in closed form (VII.28), here in eta
  (the partial fractions are ours: the test checks them against the
  quadrature of the rate); the elastic deviatoric strain with G constant,
  (q_c - q_i) / (3 G), Eq. (VII.22), or with nu constant, G = alpha v p' /
  kappa, (kappa k / (3 alpha v)) ln(p'_c / p'_i), from Eq. (VII.21);
* the undrained path: p_u' of the virgin line at the void ratio of the test,
  Eq. (VII.29) with xi = 1 - kappa / lambda; the effective stress path
  q = M p' sqrt((p_u' / p')^(1 / xi) - 1), Eq. (VII.30) in q.

eps_a = eps_v / 3 + eps_q (the triaxial strain invariants, P&Z §VII.2 and
the reference manual's p. 83).

**In steps** (D15): the same closed form from the start of every step to its
end, with v the specific volume at the start of the step (frozen in it) and
updated at its end with v exp(-d eps_v), as the law does (D5). With more
steps it converges to the solution of the rate equations with v varying.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

#: the slope of the drained triaxial path, dq / dp'
K_PATH = 3.0
#: a state within this fraction of p_c^2 of its surface is on it
ON_SURFACE = 1e-9


@dataclass(frozen=True)
class Soil:
    m: float
    lam: float
    kappa: float
    n: float
    g: float | None = None          # G constant
    nu: float | None = None         # or nu constant
    p_ref: float = 1.0

    @property
    def alpha(self) -> float:
        return 3.0 * (1.0 - 2.0 * self.nu) / (2.0 * (1.0 + self.nu))


def v_initial(soil: Soil, p0: float, pc0: float) -> float:
    return soil.n - soil.lam * math.log(pc0 / soil.p_ref) + soil.kappa * math.log(pc0 / p0)


def q_yield(soil: Soil, p0: float, pc0: float, k: float = K_PATH) -> tuple[float, float]:
    """The two roots q (low, high) of the initial surface on the drained
    path from p'_0, q = 0: the high one is where a compression meets it."""
    a = 1.0 / soil.m ** 2 + 1.0 / k ** 2
    b = (2.0 * p0 - pc0) / k
    c = p0 * (p0 - pc0)
    root = math.sqrt(b * b - 4.0 * a * c)
    return (-b - root) / (2.0 * a), (-b + root) / (2.0 * a)


def q_critical(soil: Soil, p0: float, k: float = K_PATH) -> float:
    """q where the drained path from p'_0, q = 0 meets the critical state
    line q = M p' (Eq. VII.15 in q)."""
    return soil.m * p0 / (1.0 - soil.m / k)


def _eq_plastic(soil: Soil, e0: float, e1: float, k: float) -> float:
    """The integral of 2 eta / (M^2 - eta^2) (1 / (k - eta) + 2 eta / (M^2 +
    eta^2)) d eta from e0 to e1 (the partial fractions of VII.28 in eta)."""
    m = soil.m

    def prim(e):
        return (k / (m * (m - k)) * math.log(abs(m - e))
                + k / (m * (m + k)) * math.log(m + e)
                + 2.0 * k / (k * k - m * m) * math.log(k - e)
                - 2.0 / m * math.atan(e / m))
    return prim(e1) - prim(e0)


def drained(soil: Soil, p0: float, pc0: float, qs, substeps: int = 1, k: float = K_PATH):
    """The drained path through the deviators ``qs`` (q_0 = 0 first, then
    increasing on the wet side or, past the peak on the dry side,
    decreasing): [(q, eps_a, eps_v, eps_q, v)] at every q, with ``substeps``
    equal steps of q between two (the closed form in each, v frozen)."""
    v = v_initial(soil, p0, pc0)
    p, q, pc = p0, 0.0, pc0
    ev = eq = 0.0
    yielded = False
    out = [(0.0, 0.0, 0.0, 0.0, v)]
    mm = soil.m ** 2

    def f(pp, qq, cc):
        return qq * qq / mm + pp * (pp - cc)
    for a, b in zip(qs, qs[1:]):
        for j in range(1, substeps + 1):
            qn = a + (b - a) * j / substeps
            pn = p0 + qn / k
            dev = deq = 0.0
            if not yielded and f(pn, qn, pc) > 0.0:
                # the elastic part up to the initial surface
                lo, hi = q_yield(soil, p0, pc0, k)
                qy = hi if qn > q else lo
                py = p0 + qy / k
                dev += soil.kappa / v * math.log(py / p)
                deq += _eq_elastic(soil, v, p, py, q, qy, k)
                p, q, yielded = py, qy, True
            if yielded:
                e0, e1 = q / p, qn / pn
                pcn = pn * (mm + e1 * e1) / mm
                dev += soil.kappa / v * math.log(pn / p) + (soil.lam - soil.kappa) / v * math.log(pcn / pc)
                deq += (soil.lam - soil.kappa) / v * _eq_plastic(soil, e0, e1, k)
                pc = pcn
            else:
                dev += soil.kappa / v * math.log(pn / p)
                # a step that ends on the surface: the path goes on along it
                # (past the peak on the dry side, softening)
                yielded = f(pn, qn, pc) >= -ON_SURFACE * pc * pc
            deq += _eq_elastic(soil, v, p, pn, q, qn, k)
            ev += dev
            eq += deq
            v *= math.exp(-dev)
            p, q = pn, qn
        out.append((q, ev / 3.0 + eq, ev, eq, v))
    return out


def _eq_elastic(soil: Soil, v: float, p: float, pn: float, q: float, qn: float, k: float) -> float:
    if soil.g is not None:
        return (qn - q) / (3.0 * soil.g)
    return soil.kappa * k / (3.0 * soil.alpha * v) * math.log(pn / p)


def drained_rows(soil: Soil, p0: float, pc0: float, n: int = 31, elastic: int = 4):
    """The deviators of the source's rows (the reference manual's tables
    13.2-13.6, reconstructed): with p'_0 = p_c0 (normally consolidated),
    q_cs i / n for i = 0..n-1; overconsolidated, ``elastic`` equal steps up
    to the initial surface and then n - 1 steps of (q_cs - q_y) / n towards
    the critical state (up on the wet side, down past the peak on the dry
    side)."""
    qcs = q_critical(soil, p0)
    if pc0 <= p0 * (1.0 + 1e-12):
        return [qcs * i / n for i in range(n)]
    qy = q_yield(soil, p0, pc0)[1]
    return ([qy * i / elastic for i in range(elastic + 1)]
            + [qy + (qcs - qy) * i / n for i in range(1, n)])


def undrained_q(soil: Soil, p0: float, pc0: float, p: float) -> float:
    """q on the undrained effective stress path at p' (Eqs. VII.29-VII.30),
    from the isotropic p'_0, p_c0; elastic (p' = p'_0) up to the surface."""
    xi = 1.0 - soil.kappa / soil.lam
    pu = pc0 * (p0 / pc0) ** (soil.kappa / soil.lam)     # VII.29 with p' = p'_0
    return soil.m * p * math.sqrt((pu / p) ** (1.0 / xi) - 1.0)
