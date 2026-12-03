# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Perfectly plastic Mohr-Coulomb in plane strain: implicit (backward Euler)
elastic predictor / return mapping in principal stresses.

Source: de Souza Neto, E. A., Perić, D. and Owen, D. R. J. (2008).
*Computational Methods for Plasticity*, Wiley, §8.2, pp. 295-324:

* yield function of the main plane, with sigma_1 >= sigma_2 >= sigma_3 and
  tension positive (p. 297):
      Phi = sigma_1 - sigma_3 + (sigma_1 + sigma_3) sin(phi) - 2 c cos(phi);
* non-associative flow vectors, phi replaced by the dilatancy psi
  (Eqs. 8.54, 8.55, 8.58, 8.59):
      N1 = (1 + sin psi) e1 x e1 - (1 - sin psi) e3 x e3       main plane
      N6 = (1 + sin psi) e1 x e1 - (1 - sin psi) e2 x e2       right edge
      N2 = (1 + sin psi) e2 x e2 - (1 - sin psi) e3 x e3       left edge
* principal stress update, Eq. (8.68):
      sigma_j = sigma_j_trial - sum_i dgamma_i (2G [N_i,dev]_j + K tr N_i);
* the selection strategy of Box 8.4: main plane first, then the edge chosen by
      (1 - sin psi) s1 - 2 s2 + (1 + sin psi) s3 >= 0  ->  right edge
  (as subroutine SUMC applies it, p. 311, line 97), then the apex;
* the apex p = c cot(phi), Eq. (8.81), with Eq. (8.82); it "does not make
  sense" with psi = 0 (p. 300; SUMC stops with an error, p. 313, line 223):
  here it raises ReturnMappingError.

Perfect plasticity (c constant, H = 0): by Remark 8.1 (p. 300) all four
return equations are linear, and they are solved here in closed form: the
Newton iterations of Boxes 8.5-8.7 converge in one step for them.

Each return is built from Eq. (8.68) and the flow vectors, not copied from
the boxes: the text of Box 8.6 for sigma_1 at the left edge has dgamma_b
where Eq. (8.78) and SUMC (p. 313, line 196) have dgamma_a. The tests check
every return against the plane equations it must satisfy, which is what
catches a slip of that kind.

Plane strain: the trial stress is three-dimensional with eps_zz = 0, so
sigma_zz is a principal stress and the plastic strain may have a zz
component (the elastic one then cancels it).

The consistent tangent (§8.2.4, pp. 316-319, and subroutine CTMC, pp.
319-323), for the Newton iterations of the stage (spec 001, D7). It is the
derivative of the update with respect to the strain, built as the source
builds it: the derivatives of the updated principal stresses with respect to
the trial ones (Eqs. 8.93-8.94 for the main plane, the linearised
consistency of the edges, and zero at the apex without hardening, Remark
8.3), then assembled as the derivative of an isotropic tensor function of
the in-plane pair (Appendix A, §A.3; subroutine DGISO2). With perfect
plasticity every return above is an AFFINE map of the trial principal
stresses, sigma = P sigma_trial + const, so the derivatives are the constant
matrix P of each region, written from the same linear equations the return
solves. The tests check the tangent against the numerical derivative of
update() and against the main-plane expressions of CTMC (lines 194-214).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .elastic import stress_increment
from .laws import SHEAR, LawParameters, LawUpdate

#: Relative tolerance of the yield check and of the sextant check. The returns
#: are closed-form, exact up to rounding, so the tolerance only has to absorb
#: rounding: 1e-12 of the stress scale is about a thousand ulps of double
#: precision, and far below any physical stress.
TOLERANCE = 1e-12


class ReturnMappingError(ValueError):
    """The stress cannot be returned to the surface (apex with psi = 0)."""


@dataclass(frozen=True)
class MohrCoulomb(LawParameters):
    """Material: E, nu, cohesion c, friction phi and dilatancy psi (radians),
    with 0 <= psi <= phi as in the source. A law of the common contract
    (laws.py) with no state: perfectly plastic."""
    young: float
    poisson: float
    cohesion: float
    phi: float
    psi: float

    def integrate(self, stress, state, strain_increment) -> LawUpdate:
        """update() with its consistent tangent; every return is to a shear
        surface (mode SHEAR). Plane strain only (spec 002, D6)."""
        if len(strain_increment) != 3:
            raise ValueError("Mohr-Coulomb is not validated in axisymmetry "
                             "(spec 002, D6)")
        result = update(self, stress, strain_increment, tangent=True)
        return LawUpdate(result.stress, tuple(state),
                         0 if result.region == "elastic" else SHEAR,
                         result.tangent, result.region)

    @property
    def shear_modulus(self) -> float:
        return self.young / (2.0 * (1.0 + self.poisson))

    @property
    def bulk_modulus(self) -> float:
        return self.young / (3.0 * (1.0 - 2.0 * self.poisson))


@dataclass(frozen=True)
class Update:
    """Result of one stress update at one integration point."""
    stress: tuple[float, float, float, float]   # sigma_xx, yy, zz, tau_xy
    region: str            # "elastic", "plane", "right edge", "left edge", "apex"
    #: (dgamma_a, dgamma_b) on the plane and the edges; at the apex,
    #: (volumetric plastic strain increment, 0), Eq. (8.82).
    dgamma: tuple[float, float]
    #: d sigma / d eps on (eps_xx, eps_yy, gamma_xy) -> (sigma_xx, sigma_yy,
    #: tau_xy), consistent with this update; only when asked for.
    tangent: list[list[float]] | None = None


def principal_in_plane(s_xx: float, s_yy: float, t_xy: float
                       ) -> tuple[float, float, float]:
    """In-plane principal stresses (larger, smaller) and the angle theta of
    the larger one from the x axis: the eigen-decomposition of the 2x2
    tensor, written out."""
    centre = 0.5 * (s_xx + s_yy)
    radius = math.hypot(0.5 * (s_xx - s_yy), t_xy)
    theta = 0.5 * math.atan2(2.0 * t_xy, s_xx - s_yy)
    return centre + radius, centre - radius, theta


def yield_function(m: MohrCoulomb, s1: float, s3: float) -> float:
    """Phi of the main plane for sigma_1 >= sigma_3 (p. 297)."""
    return s1 - s3 + (s1 + s3) * math.sin(m.phi) - 2.0 * m.cohesion * math.cos(m.phi)


def _stress_change(m: MohrCoulomb, flow: tuple[float, float, float]
                   ) -> tuple[float, float, float]:
    """2G [N_dev]_j + K tr N for a flow vector given by its principal values:
    the term of Eq. (8.68) that multiplies dgamma."""
    g, k = m.shear_modulus, m.bulk_modulus
    trace = sum(flow)
    return tuple(2.0 * g * (n - trace / 3.0) + k * trace for n in flow)


def _flows(m: MohrCoulomb) -> dict[str, tuple[float, float, float]]:
    sp = math.sin(m.psi)
    return {"N1": (1.0 + sp, 0.0, -(1.0 - sp)),
            "N6": (1.0 + sp, -(1.0 - sp), 0.0),
            "N2": (0.0, 1.0 + sp, -(1.0 - sp))}


def _in_order(s: tuple[float, float, float], scale: float) -> bool:
    """s1 >= s2 >= s3 within the tolerance, measured against ``scale``, the
    scale of the trial stresses (or of ``s`` if larger). Spec 007, T5: the
    tolerance was measured against ``s`` alone, and a return from a trial
    stress 1e4 times larger than ``s`` (an iterate far from equilibrium)
    leaves a rounding of the order of 1e-16 of the trial in ``s``, above
    1e-12 of ``s``: a valid edge return was refused and went on to the
    apex."""
    delta = TOLERANCE * max(scale, *(abs(x) for x in s))
    return s[0] + delta >= s[1] and s[1] + delta >= s[2]


def return_principal(m: MohrCoulomb, trial: tuple[float, float, float]
                     ) -> tuple[tuple[float, float, float], str, tuple[float, float]]:
    """Return mapping of principal trial stresses ordered s1 >= s2 >= s3.

    Returns the updated principal stresses (same order and directions), the
    region and the multipliers. Box 8.4, steps (iii) and (iv)."""
    s1, s2, s3 = trial
    scale = max(abs(m.cohesion), *(abs(x) for x in trial), 1.0)
    phi_trial = yield_function(m, s1, s3)
    if phi_trial <= TOLERANCE * scale:
        return trial, "elastic", (0.0, 0.0)

    sf = math.sin(m.phi)
    two_c_cos = 2.0 * m.cohesion * math.cos(m.phi)
    flows = _flows(m)
    d1 = _stress_change(m, flows["N1"])

    # (iv.a) main plane: Phi(trial) - a dgamma = 0, a = d Phi / d(dgamma)
    a = (d1[0] - d1[2]) + (d1[0] + d1[2]) * sf      # = Eq. (8.72)
    dg = phi_trial / a
    plane = tuple(t - dg * d for t, d in zip(trial, d1))
    if _in_order(plane, scale):
        return plane, "plane", (dg, 0.0)

    # (iv.c) edge: SUMC, p. 311, line 97
    sp = math.sin(m.psi)
    right = (1.0 - sp) * s1 - 2.0 * s2 + (1.0 + sp) * s3 >= 0.0
    if right:
        db = _stress_change(m, flows["N6"])
        # Phi_b of the plane on the right: sigma_1 - sigma_2 form
        phi_b = s1 - s2 + (s1 + s2) * sf - two_c_cos
        row_a = ((d1[0] - d1[2]) + (d1[0] + d1[2]) * sf,
                 (db[0] - db[2]) + (db[0] + db[2]) * sf)
        row_b = ((d1[0] - d1[1]) + (d1[0] + d1[1]) * sf,
                 (db[0] - db[1]) + (db[0] + db[1]) * sf)
    else:
        db = _stress_change(m, flows["N2"])
        # Phi_b of the plane on the left: sigma_2 - sigma_3 form
        phi_b = s2 - s3 + (s2 + s3) * sf - two_c_cos
        row_a = ((d1[0] - d1[2]) + (d1[0] + d1[2]) * sf,
                 (db[0] - db[2]) + (db[0] + db[2]) * sf)
        row_b = ((d1[1] - d1[2]) + (d1[1] + d1[2]) * sf,
                 (db[1] - db[2]) + (db[1] + db[2]) * sf)
    # Two linear equations: Phi_k(trial) - row_k . (dgamma_a, dgamma_b) = 0
    det = row_a[0] * row_b[1] - row_a[1] * row_b[0]
    dga = (phi_trial * row_b[1] - row_a[1] * phi_b) / det
    dgb = (row_a[0] * phi_b - row_b[0] * phi_trial) / det
    edge = tuple(t - dga * x - dgb * y for t, x, y in zip(trial, d1, db))
    if _in_order(edge, scale):
        return edge, ("right edge" if right else "left edge"), (dga, dgb)

    # (iv.e) apex
    if math.sin(m.psi) == 0.0 or math.sin(m.phi) == 0.0:
        raise ReturnMappingError(
            "return to the apex with psi = 0 (or phi = 0): the flow rule "
            "produces no volumetric plastic strain, so no state satisfies it "
            "(de Souza Neto et al. 2008, p. 300)")
    p_trial = (s1 + s2 + s3) / 3.0
    p = m.cohesion / math.tan(m.phi)                  # Eq. (8.81)
    dev_volumetric = (p_trial - p) / m.bulk_modulus   # Eq. (8.82)
    return (p, p, p), "apex", (dev_volumetric, 0.0)


def principal_derivatives(m: MohrCoulomb, region: str) -> list[list[float]]:
    """P[i][j] = d sigma_i / d sigma_trial_j for the return of ``region``,
    in the order s1 >= s2 >= s3 of return_principal.

    Main plane: sigma = trial - (Phi(trial)/a) d1, with Phi linear in the
    trial stresses (gradient g), so P = I - d1 g^T / a (Eqs. 8.93-8.94 with
    H = 0). Edges: sigma = trial - d1 dgamma_a - db dgamma_b with
    R (dgamma_a, dgamma_b) = (Phi_a, Phi_b), so P = I - [d1 db] R^-1 [ga; gb].
    Apex: sigma is fixed at c cot(phi), P = 0 (Remark 8.3)."""
    identity = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]
    if region == "elastic":
        return identity
    if region == "apex":
        return [[0.0] * 3 for _ in range(3)]
    sf = math.sin(m.phi)
    flows = _flows(m)
    d1 = _stress_change(m, flows["N1"])
    ga = (1.0 + sf, 0.0, -(1.0 - sf))           # gradient of the main plane

    def dot(u, v):
        return sum(x * y for x, y in zip(u, v))

    if region == "plane":
        a = dot(ga, d1)                          # = Eq. (8.72)
        return [[identity[i][j] - d1[i] * ga[j] / a for j in range(3)]
                for i in range(3)]
    if region == "right edge":
        db = _stress_change(m, flows["N6"])
        gb = (1.0 + sf, -(1.0 - sf), 0.0)        # sigma_1 - sigma_2 plane
    elif region == "left edge":
        db = _stress_change(m, flows["N2"])
        gb = (0.0, 1.0 + sf, -(1.0 - sf))        # sigma_2 - sigma_3 plane
    else:
        raise ValueError(f"unknown region {region!r}")
    r = ((dot(ga, d1), dot(ga, db)), (dot(gb, d1), dot(gb, db)))
    det = r[0][0] * r[1][1] - r[0][1] * r[1][0]
    inv = ((r[1][1] / det, -r[0][1] / det), (-r[1][0] / det, r[0][0] / det))
    # d dgamma_a / d trial_j and d dgamma_b / d trial_j
    dga = [inv[0][0] * ga[j] + inv[0][1] * gb[j] for j in range(3)]
    dgb = [inv[1][0] * ga[j] + inv[1][1] * gb[j] for j in range(3)]
    return [[identity[i][j] - d1[i] * dga[j] - db[i] * dgb[j]
             for j in range(3)] for i in range(3)]


def _tangent(m: MohrCoulomb, names: list[str], trial: tuple[float, float, float],
             returned: tuple[float, float, float], region: str,
             theta: float) -> list[list[float]]:
    """Assemble d sigma / d eps on (xx, yy, xy) from the principal
    derivatives: Appendix A, §A.3, Box A.3 and Eqs. (A.28)-(A.33), pp.
    736-738 (subroutine DGISO2), for the in-plane pair; the out-of-plane
    direction is fixed and, with eps_zz = 0, only its column is dropped.

    In the principal axes of the in-plane pair, (hi, lo): the normal part is
    the sum of (A.28), C = P De restricted to the in-plane rows and columns
    (De in principal axes: lambda + 2G on the diagonal, lambda off it). The
    shear part is the first term of (A.28), (y1 - y2)/(x1 - x2) on IS, with
    x the principal trial strains, x1 - x2 = (t_hi - t_lo)/(2G): per unit of
    ENGINEERING shear it is G (s_hi - s_lo)/(t_hi - t_lo). For equal trial
    values, Eq. (A.30): (dy1/dx1 - dy1/dx2) on IS, that is G (P_hh - P_hl).
    Then the rotation to (x, y): D = A C A^T, with A the stress
    transformation from the principal axes and A^T the strain one."""
    g, k = m.shear_modulus, m.bulk_modulus
    lam = k - 2.0 * g / 3.0
    p = principal_derivatives(m, region)
    where = {name: i for i, name in enumerate(names)}   # name -> sorted index
    h, l_ = where["hi"], where["lo"]

    def de(i, j):                       # elastic matrix in principal axes
        return lam + (2.0 * g if i == j else 0.0)

    def c(i, j):                        # (P De)[i][j], j in-plane
        return sum(p[i][q] * de(q, j) for q in range(3))

    c_hh, c_hl, c_lh, c_ll = c(h, h), c(h, l_), c(l_, h), c(l_, l_)
    gap = trial[h] - trial[l_]
    if abs(gap) > TOLERANCE * max(1.0, abs(trial[h]), abs(trial[l_])):
        shear = g * (returned[h] - returned[l_]) / gap
    else:
        shear = g * (p[h][h] - p[h][l_])
    cs, sn = math.cos(theta), math.sin(theta)
    a = [[cs * cs, sn * sn, -2.0 * sn * cs],
         [sn * sn, cs * cs, 2.0 * sn * cs],
         [sn * cs, -sn * cs, cs * cs - sn * sn]]
    cp = [[c_hh, c_hl, 0.0], [c_lh, c_ll, 0.0], [0.0, 0.0, shear]]
    ac = [[sum(a[i][q] * cp[q][j] for q in range(3)) for j in range(3)]
          for i in range(3)]
    return [[sum(ac[i][q] * a[j][q] for q in range(3)) for j in range(3)]
            for i in range(3)]


def update(m: MohrCoulomb, stress: tuple[float, float, float, float],
           strain_increment: tuple[float, float, float],
           tangent: bool = False) -> Update:
    """Box 8.4: elastic predictor, spectral decomposition, return, assembly.

    ``stress`` is (sigma_xx, sigma_yy, sigma_zz, tau_xy) at the start of the
    increment and ``strain_increment`` (d_eps_xx, d_eps_yy, d_gamma_xy) with
    d_eps_zz = 0 (plane strain). With ``tangent``, the consistent tangent of
    this update too (§8.2.4)."""
    d = stress_increment(m.young, m.poisson, strain_increment)
    t_xx, t_yy, t_zz, t_xy = (stress[0] + d[0], stress[1] + d[1],
                              stress[2] + d[2], stress[3] + d[3])
    # (ii) spectral decomposition: two in-plane principal stresses and zz
    p_hi, p_lo, theta = principal_in_plane(t_xx, t_yy, t_xy)
    values = [("hi", p_hi), ("lo", p_lo), ("zz", t_zz)]
    values.sort(key=lambda kv: kv[1], reverse=True)
    trial = tuple(v for _, v in values)
    returned, region, dgamma = return_principal(m, trial)
    names = [name for name, _ in values]
    d_tangent = (_tangent(m, names, trial, returned, region, theta)
                 if tangent else None)
    if region == "elastic":
        return Update((t_xx, t_yy, t_zz, t_xy), region, dgamma, d_tangent)
    # (v) assembly: sigma = sum sigma_i e_i x e_i, same directions
    new = {name: s for (name, _), s in zip(values, returned)}
    c, s = math.cos(theta), math.sin(theta)
    hi, lo = new["hi"], new["lo"]
    s_xx = hi * c * c + lo * s * s
    s_yy = hi * s * s + lo * c * c
    t_xy_new = (hi - lo) * s * c
    return Update((s_xx, s_yy, new["zz"], t_xy_new), region, dgamma, d_tangent)
