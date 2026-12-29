# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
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
* the apex p = c cot(phi), Eq. (8.81), with Eq. (8.82), with any dilatancy
  (spec 038, D2). The source says that with psi = 0 the return to it "does
  not make sense" (p. 300; SUMC stops, p. 313, line 223), because its alpha
  = cos(phi) / sin(psi), Eq. (8.84), grows without bound; but alpha enters
  only through the hardening, and with c constant Eq. (8.83) is solved by
  any psi. It is the return of Clausen (2007, cited below), §5.1.3, whose
  regions do not ask for psi > 0. The point then changes its volume as much
  as it needs although psi = 0: the analysis counts those points
  (``apex_without_dilatancy``) and the result says how many there are. With
  phi = 0 there is no apex (the prism of Tresca): ReturnMappingError.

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

The tension cut-off (spec 008, D3): the "Modified Mohr-Coulomb" of Clausen,
J. (2007), *Efficient Non-Linear Finite Element Implementation of
Elasto-Plasticity for Geotechnical Problems*, PhD thesis, Aalborg
Universitet, §5.5, pp. 53-58: the Rankine plane f_R = sigma_1 - sigma_t = 0
(Eq. 5.25), sigma_1 the greatest principal stress and tension positive,
with an associated flow, beside the Mohr-Coulomb planes with their
non-associated one; its lines l_R1 (sigma_1 = sigma_2 = sigma_t) and l_R3
(the Rankine plane on the main Mohr-Coulomb plane), and its points, the
apex (sigma_t, sigma_t, sigma_t) and sigma_R1, sigma_R2 (Eqs. 5.26-5.27):
nine regions (Fig. 5.9, Table 5.4). Clausen gives the regions by the
boundary planes that the plastic directions of their neighbours span
(§4.2, Eq. 4.14); here each candidate return is solved from its linear
consistency equations, and the region is the one whose multipliers are all
non-negative and whose stress is admissible and ordered: the same
condition, written as Kuhn-Tucker. With no cut-off (``tension`` None) the
return is the one above, unchanged; with it, that return is kept when it
leaves sigma_1 <= sigma_t, and the Rankine ones are tried otherwise. The
tangent of every return, P = I - D_A (G D_A)^-1 G on its active surfaces
(the edges' formula above), and zero on a point; on the Rankine plane and on
l_R1 it is Clausen's Eqs. (5.28) and (5.29). The cut-off needs
0 <= sigma_t < c cot(phi) (above it the Mohr-Coulomb apex already limits the
tension; spec 008, D3).

The brittle drop to residual (spec 008, D5 and D5 bis; "MC-RES"): with
residual values (c_r, phi_r and, with a cut-off, sigma_t_r) the law keeps
one state variable, the mark of the point that has failed. The closed-form
solutions of the brittle hole that validate it (Park and Kim 2006, after
Brown et al. 1983) have a peak elastic zone and a plastic zone wholly at
residual strength. The law READS the mark and never writes it (laws.py,
``brittle``): a marked point is the residual law, from the stress the step
started with (so the step in which it is marked is the one in which it
drops to the residual surface); an unmarked point is the PEAK law,
perfectly plastic. The solver marks the unmarked points that end a
converged step yielding, by shear or by tension, and solves that step again
(solver.py, "The brittle drop"), until none yields: the step that is kept
has every unmarked point inside the peak surface and every marked one on
the residual law. One dilatancy psi for peak and residual (D6),
psi <= phi_r.

Axisymmetry (spec 008, D12): the same return with the hoop direction in the
place of zz, as subroutine SUMC does (p. 311, lines 57-65: the hoop trial
strain STRAT(4) enters the trial pressure, the in-plane pair is decomposed
and the hoop stress is the third principal one, PSTRS(3)); the hoop strain
is a variable of the problem, so the tangent is 4 x 4, on (eps_r, eps_z,
eps_theta, gamma_rz), with the hoop row and column that plane strain drops.

The consistent tangent (§8.2.4, pp. 316-319, and subroutine CTMC, pp.
319-323), for the Newton iterations of the stage (spec 001, D7). It is the
derivative of the update with respect to the strain, built as the source
builds it: the derivatives of the updated principal stresses with respect to
the trial ones (Eqs. 8.93-8.94 for the main plane, the linearised
consistency of the edges, and zero at the apex without hardening, Remark
8.3, where the iteration takes ``apex_stiffness`` instead: with many points
there the global matrix would be singular), then assembled as the
derivative of an isotropic tensor function of the in-plane pair (Appendix A,
§A.3; subroutine DGISO2). With perfect
plasticity every return above is an AFFINE map of the trial principal
stresses, sigma = P sigma_trial + const, so the derivatives are the constant
matrix P of each region, written from the same linear equations the return
solves. The tests check the tangent against the numerical derivative of
update() and against the main-plane expressions of CTMC (lines 194-214).

The viscous term (spec 011, D16), a means of the calculation and not a
property of the material: with ``viscosity`` eta_bar = eta / dt > 0 (stress
units) every active surface k satisfies, in place of Phi_k = 0,

    Phi_k(sigma) = eta_bar dgamma_k,

the linear Perzyna form of Hageman, Sabet and de Borst (2021), Eq. (17b),
p. 6 (0 = f - (eta sigma_0 / dt) dlambda), which is also de Souza Neto et
al. (2008), Eq. (11.97), p. 466, with epsilon = 1, and Duretz, de Borst and
Le Pourhiet (2019), Eq. (15), p. 5, with H = 0: in each linear return
eta_bar is added to the diagonal of its equations, and in the tangent it
enters where a hardening modulus would (Duretz, Eq. 18). The stress then
lies outside the surface (de Souza Neto, Remark 11.3, p. 456). Those
sources have ONE surface (Drucker-Prager, von Mises); here the main plane
is that case, and **the edges and the Rankine surfaces take one term per
mechanism, with no source** for Mohr-Coulomb (the only analogue read is the
single crystal, de Souza Neto Eqs. 16.91-16.92, p. 724). The return to the
Mohr-Coulomb apex with eta_bar > 0 has no source either and is refused.
With eta_bar = 0 every return is the one
above, the same code and the same bits; where the inviscid return picks a
region without looking at its multipliers (the edge of SUMC, the
admissibility of the cut-off) the viscous one also checks them (Kuhn-Tucker:
non-negative multipliers, the inactive surfaces not violated).

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .elastic import axisymmetric_stress_increment, stress_increment
from .laws import RESIDUAL, SHEAR, TENSION, LawParameters, LawUpdate
from ..interface import viscosity_of

#: Relative tolerance of the yield check and of the sextant check. The returns
#: are closed-form, exact up to rounding, so the tolerance only has to absorb
#: rounding: 1e-12 of the stress scale is about a thousand ulps of double
#: precision, and far below any physical stress.
TOLERANCE = 1e-12

#: The alpha of Clausen (2007), Eq. (8.8): a point at the apex enters the
#: iteration matrix with D_Koiter / alpha (spec 038, D3). It changes how the
#: iterations go, never the stress nor the residual. It is no setting: "the
#: optimum value seems to depend on the mesh density and the number of load
#: steps" (p. 102). Clausen's best values are 15 000 (plane strain, p. 98),
#: 1500 (axisymmetry, Table 8.1) and 1000 (his last example, §8.4); 1500 is
#: the one that converged in more of the models of spec 038 (its study in
#: spec/completed/038-robustez-del-motor/comprobaciones/).
APEX_ALPHA = 1500.0


class ReturnMappingError(ValueError):
    """The stress cannot be returned to the surface."""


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
    #: the tension cut-off sigma_t (Clausen 2007, Eq. 5.25), or None
    tension: float | None = None
    #: the residual values (spec 008, D5), or None: c_r and phi_r together,
    #: and sigma_t_r when there is a cut-off
    residual_cohesion: float | None = None
    residual_phi: float | None = None
    residual_tension: float | None = None
    #: the viscous term eta_bar = eta / dt of spec 011 (D16), stress units:
    #: 0 is the law of the source, bit for bit
    viscosity: float = 0.0

    #: its kind and its parameters in the material table (interface.py):
    #: E, nu, c, phi, psi, whether there is a cut-off, sigma_t, whether there
    #: are residual values, c_r, phi_r, sigma_t_r
    KIND = 1

    @property
    def n_state(self) -> int:
        """One variable, the mark of failure, with residual values."""
        return 0 if self.residual_cohesion is None else 1

    @property
    def brittle(self) -> bool:
        """With residual values: the solver writes the mark (laws.py)."""
        return self.residual_cohesion is not None

    def table_row(self) -> tuple[float, ...]:
        res = self.residual_cohesion is not None
        return (self.young, self.poisson, self.cohesion, self.phi, self.psi,
                0.0 if self.tension is None else 1.0,
                0.0 if self.tension is None else self.tension,
                1.0 if res else 0.0,
                self.residual_cohesion if res else 0.0,
                self.residual_phi if res else 0.0,
                self.residual_tension if res and self.residual_tension is not None else 0.0)

    def __post_init__(self):
        if self.viscosity < 0.0:
            raise ValueError("the viscous term cannot be negative (spec 011, D16)")
        if self.viscosity and self.residual_cohesion is not None:
            raise ValueError("the viscous term is not for a law with the brittle drop to "
                             "residual values (spec 011, D15)")

    @classmethod
    def from_row(cls, row) -> "MohrCoulomb":
        res = bool(row[8])
        return cls(*(float(x) for x in row[1:6]),
                   tension=float(row[7]) if row[6] else None,
                   residual_cohesion=float(row[9]) if res else None,
                   residual_phi=float(row[10]) if res else None,
                   residual_tension=float(row[11]) if res and row[6] else None,
                   viscosity=viscosity_of(row))

    def peak(self) -> "MohrCoulomb":
        """The law with the peak values and no residual ones."""
        return MohrCoulomb(self.young, self.poisson, self.cohesion, self.phi, self.psi,
                           self.tension)

    def residual(self) -> "MohrCoulomb":
        """The law with the residual values (D5): c_r, phi_r, the same psi,
        sigma_t_r."""
        return MohrCoulomb(self.young, self.poisson, self.residual_cohesion,
                           self.residual_phi, self.psi, self.residual_tension)

    def integrate(self, stress, state, strain_increment) -> LawUpdate:
        """update() with its consistent tangent and the mode of its region
        (MODES). Plane strain or axisymmetry (spec 008, D12). With residual
        values, the state is the mark (1.0 failed), read and given back as
        it came (the module's notes): the peak law unmarked, the residual
        one marked, with RESIDUAL in its mode."""
        if self.residual_cohesion is None:
            result = update(self, stress, strain_increment, tangent=True)
            return LawUpdate(result.stress, tuple(state), MODES[result.region],
                             result.tangent, result.region)
        if not (bool(state) and bool(state[0])):
            peak = update(self.peak(), stress, strain_increment, tangent=True)
            return LawUpdate(peak.stress, (0.0,), MODES[peak.region], peak.tangent, peak.region)
        result = update(self.residual(), stress, strain_increment, tangent=True)
        return LawUpdate(result.stress, (1.0,), MODES[result.region] | RESIDUAL,
                         result.tangent, result.region)

    @property
    def shear_modulus(self) -> float:
        return self.young / (2.0 * (1.0 + self.poisson))

    @property
    def bulk_modulus(self) -> float:
        return self.young / (3.0 * (1.0 - 2.0 * self.poisson))


def apex_without_dilatancy(laws, stresses, states, modes) -> int:
    """How many of the points given ended their last step at the Mohr-Coulomb
    apex with psi = 0 and phi > 0 (spec 038, RF-4): points that change their
    volume although their dilatancy is zero. ``laws`` is the law of each
    point; a marked point is its residual law."""
    n = 0
    for law, stress, state, mode in zip(laws, stresses, states, modes):
        if not mode or stress is None or not isinstance(law, MohrCoulomb):
            continue
        if law.brittle:
            law = law.residual() if state[0] else law.peak()
        if law.psi != 0.0 or law.phi <= 0.0:
            continue
        p = law.cohesion / math.tan(law.phi)
        # the return writes c cot(phi) in the three directions; with c = 0 it
        # is nought, and the rounding of the rotation is far below 1e-12 E
        gap = max(abs(stress[0] - p), abs(stress[1] - p), abs(stress[2] - p), abs(stress[3]))
        n += gap <= max(1e-9 * p, 1e-12 * law.young)
    return n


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


#: The mode of failure of each region (laws.py, spec 008, D11).
MODES = {"elastic": 0, "plane": SHEAR, "right edge": SHEAR, "left edge": SHEAR,
         "apex": SHEAR, "tension plane": TENSION, "tension edge": TENSION,
         "tension apex": TENSION, "tension and plane": SHEAR | TENSION,
         "tension corner": SHEAR | TENSION, "tension and edge": SHEAR | TENSION}

#: The Rankine returns (Clausen 2007, Table 5.4), in the order they are
#: tried, each with its active surfaces: VII the plane, VIII the line l_R1,
#: IX the apex, IV the line l_R3, V the point sigma_R1 and VI the point
#: sigma_R2. At sigma_R1 four surfaces meet (the main plane and the left
#: one coincide there, sigma_1 = sigma_2): the cone of their four plastic
#: directions is the union of the cones of three of them (Caratheodory), so
#: the point is tried with each set of three.
TENSION_RETURNS = (
    ("tension plane", (("R1",),)),
    ("tension edge", (("R1", "R2"),)),
    ("tension apex", (("R1", "R2", "R3"),)),
    ("tension and plane", (("M", "R1"),)),
    ("tension corner", (("M", "R1", "R2"), ("ML", "R1", "R2"),
                        ("M", "ML", "R1"), ("M", "ML", "R2"))),
    ("tension and edge", (("M", "MR", "R1"),)),
)


def _surfaces(m: MohrCoulomb) -> dict[str, tuple[tuple[float, float, float], float,
                                                 tuple[float, float, float]]]:
    """Every plane of the sextant s1 >= s2 >= s3, as (gradient g, value r,
    flow n): f = g . s - r <= 0. The Mohr-Coulomb ones (p. 297 and the
    edges' planes) with the flow of Eqs. 8.54-8.59; the Rankine ones on each
    principal stress (Clausen 2007, Eq. 5.25) with the associated flow."""
    sf = math.sin(m.phi)
    r = 2.0 * m.cohesion * math.cos(m.phi)
    flows = _flows(m)
    out = {"M": ((1.0 + sf, 0.0, -(1.0 - sf)), r, flows["N1"]),
           "MR": ((1.0 + sf, -(1.0 - sf), 0.0), r, flows["N6"]),
           "ML": ((0.0, 1.0 + sf, -(1.0 - sf)), r, flows["N2"])}
    if m.tension is not None:
        for k, name in enumerate(("R1", "R2", "R3")):
            e = tuple(1.0 if i == k else 0.0 for i in range(3))
            out[name] = (e, m.tension, e)
    return out


def _solve(a: list[list[float]], b: list[float]) -> list[float] | None:
    """a x = b by Gaussian elimination with partial pivoting (n <= 3);
    None when a is singular."""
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


def _active_return(m: MohrCoulomb, trial, active: tuple[str, ...]):
    """The return to the surfaces ``active`` together: sigma = trial -
    sum lambda_k d_k (Eq. 8.68), d_k the stress change of flow k, with every
    active f = 0. Returns (sigma, lambdas, d), or None when singular."""
    surfaces = _surfaces(m)
    g = [surfaces[k][0] for k in active]
    d = [_stress_change(m, surfaces[k][2]) for k in active]
    a = [[sum(x * y for x, y in zip(gj, dk)) for dk in d] for gj in g]
    for k in range(len(active)):                # Phi_k = eta_bar dgamma_k (D16)
        a[k][k] += m.viscosity
    rhs = [sum(x * y for x, y in zip(surfaces[k][0], trial)) - surfaces[k][1] for k in active]
    lam = _solve(a, rhs)
    if lam is None:
        return None
    sigma = tuple(t - sum(lk * dk[i] for lk, dk in zip(lam, d)) for i, t in enumerate(trial))
    return sigma, lam, d


def return_principal(m: MohrCoulomb, trial: tuple[float, float, float]):
    """Return mapping of principal trial stresses ordered s1 >= s2 >= s3:
    the updated principal stresses (same order and directions), the region
    and the multipliers. Without a tension cut-off, Box 8.4 (iii) and (iv);
    with one, the regions of Clausen (2007), Table 5.4 (see the notes)."""
    if m.tension is None:
        return _return_mohr_coulomb(m, trial)
    scale = max(abs(m.cohesion), abs(m.tension), *(abs(x) for x in trial), 1.0)
    try:
        returned, region, dgamma = _return_mohr_coulomb(m, trial)
    except ReturnMappingError:
        region = None
    if region not in (None, "apex") and returned[0] <= m.tension + TOLERANCE * scale:
        return returned, region, dgamma
    for region, sets in TENSION_RETURNS:
        for active in sets:
            found = _active_return(m, trial, active)
            if found is None:
                continue
            sigma, lam, d = found
            if (all(lk * max(abs(x) for x in dk) >= -TOLERANCE * scale for lk, dk in zip(lam, d))
                    and (_viscous_admissible(m, sigma, scale, active) if m.viscosity
                         else _admissible(m, sigma, scale))):
                return sigma, region, tuple(lam)
    raise ReturnMappingError("no return of the Mohr-Coulomb with a tension cut-off "
                             "satisfies its conditions (Clausen 2007, Table 5.4)")


def _active_set(m: MohrCoulomb, region: str, trial) -> tuple[str, ...]:
    """The set of surfaces the return of ``region`` used from ``trial``: the
    first of its sets that return_principal accepts (the corner has four)."""
    sets = dict(TENSION_RETURNS)[region]
    if len(sets) == 1 or not m.viscosity:
        return sets[0]
    scale = max(abs(m.cohesion), abs(m.tension), *(abs(x) for x in trial), 1.0)
    for active in sets:
        found = _active_return(m, trial, active)
        if found is None:
            continue
        sigma, lam, d = found
        if (all(lk * max(abs(x) for x in dk) >= -TOLERANCE * scale for lk, dk in zip(lam, d))
                and _viscous_admissible(m, sigma, scale, active)):
            return active
    raise ValueError(f"no set of the region {region!r} returns {trial}")


def _admissible(m: MohrCoulomb, s, scale: float) -> bool:
    """Inside every surface and ordered: the main Mohr-Coulomb plane and the
    Rankine plane of sigma_1 bound the others when s1 >= s2 >= s3."""
    return (yield_function(m, s[0], s[2]) <= TOLERANCE * scale
            and s[0] - m.tension <= TOLERANCE * scale and _in_order(s, scale))


def _viscous_admissible(m: MohrCoulomb, s, scale: float, active) -> bool:
    """With the viscous term (D16): ordered, and every surface that is not
    ``active`` not violated. The active ones are outside by eta_bar dgamma,
    so the main plane no longer bounds the others: each is checked."""
    if not _in_order(s, scale):
        return False
    return all(sum(x * y for x, y in zip(g, s)) - r <= TOLERANCE * scale
               for name, (g, r, _n) in _surfaces(m).items() if name not in active)


def _return_mohr_coulomb(m: MohrCoulomb, trial: tuple[float, float, float]
                         ) -> tuple[tuple[float, float, float], str, tuple[float, float]]:
    """The return without a tension cut-off. Box 8.4, steps (iii) and
    (iv)."""
    s1, s2, s3 = trial
    scale = max(abs(m.cohesion), *(abs(x) for x in trial), 1.0)
    phi_trial = yield_function(m, s1, s3)
    if phi_trial <= TOLERANCE * scale:
        return trial, "elastic", (0.0, 0.0)

    sf = math.sin(m.phi)
    d1 = _stress_change(m, _flows(m)["N1"])

    eta = m.viscosity
    # (iv.a) main plane: Phi(trial) - a dgamma = eta_bar dgamma, a = d Phi / d(dgamma)
    a = (d1[0] - d1[2]) + (d1[0] + d1[2]) * sf      # = Eq. (8.72)
    dg = phi_trial / (a + eta)
    plane = tuple(t - dg * d for t, d in zip(trial, d1))
    if (_viscous_admissible(m, plane, scale, ("M",)) if eta else _in_order(plane, scale)):
        return plane, "plane", (dg, 0.0)

    # (iv.c) edge: SUMC, p. 311, line 97; with the viscous term, the other
    # edge too when that one's multipliers or order fail (D16)
    sp = math.sin(m.psi)
    right = (1.0 - sp) * s1 - 2.0 * s2 + (1.0 + sp) * s3 >= 0.0
    edge, dga, dgb, db = _edge_return(m, trial, right, phi_trial, d1)
    if not eta and _in_order(edge, scale):
        return edge, ("right edge" if right else "left edge"), (dga, dgb)
    if eta:
        for side in (right, not right):
            if side != right:
                edge, dga, dgb, db = _edge_return(m, trial, side, phi_trial, d1)
            if (_loading(dga, d1, dgb, db, scale)
                    and _viscous_admissible(m, edge, scale, ("M", "MR" if side else "ML"))):
                return edge, ("right edge" if side else "left edge"), (dga, dgb)
        raise ReturnMappingError(
            "return to the apex with the viscous term: it has no source (spec 011, D16)")

    # (iv.e) apex, with any dilatancy (spec 038, D2)
    if math.sin(m.phi) == 0.0:
        raise ReturnMappingError(
            "return to the apex with phi = 0: the prism of Tresca has none")
    p_trial = (s1 + s2 + s3) / 3.0
    p = m.cohesion / math.tan(m.phi)                  # Eq. (8.81)
    dev_volumetric = (p_trial - p) / m.bulk_modulus   # Eq. (8.82)
    return (p, p, p), "apex", (dev_volumetric, 0.0)


def _edge_return(m: MohrCoulomb, trial, right: bool, phi_trial: float, d1):
    """The return to the right (sigma_1 = sigma_2) or the left (sigma_2 =
    sigma_3) edge: (stress, dgamma_a, dgamma_b), with eta_bar on the diagonal
    of its two equations (D16)."""
    s1, s2, s3 = trial
    sf = math.sin(m.phi)
    two_c_cos = 2.0 * m.cohesion * math.cos(m.phi)
    flows = _flows(m)
    eta = m.viscosity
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
    # Two linear equations: Phi_k(trial) - row_k . (dgamma_a, dgamma_b) = eta_bar dgamma_k
    row_a = (row_a[0] + eta, row_a[1])
    row_b = (row_b[0], row_b[1] + eta)
    det = row_a[0] * row_b[1] - row_a[1] * row_b[0]
    dga = (phi_trial * row_b[1] - row_a[1] * phi_b) / det
    dgb = (row_a[0] * phi_b - row_b[0] * phi_trial) / det
    edge = tuple(t - dga * x - dgb * y for t, x, y in zip(trial, d1, db))
    return edge, dga, dgb, db


def _loading(dga: float, da, dgb: float, db, scale: float) -> bool:
    """Both multipliers of an edge non-negative, measured as stress
    changes against ``scale`` (as the cut-off measures its own)."""
    return (dga * max(abs(x) for x in da) >= -TOLERANCE * scale
            and dgb * max(abs(x) for x in db) >= -TOLERANCE * scale)


def principal_derivatives(m: MohrCoulomb, region: str, trial=None) -> list[list[float]]:
    """P[i][j] = d sigma_i / d sigma_trial_j for the return of ``region``,
    in the order s1 >= s2 >= s3 of return_principal.

    Main plane: sigma = trial - (Phi(trial)/a) d1, with Phi linear in the
    trial stresses (gradient g), so P = I - d1 g^T / a (Eqs. 8.93-8.94 with
    H = 0). Edges: sigma = trial - d1 dgamma_a - db dgamma_b with
    R (dgamma_a, dgamma_b) = (Phi_a, Phi_b), so P = I - [d1 db] R^-1 [ga; gb].
    Apex: sigma is fixed at c cot(phi), P = 0 (Remark 8.3).
    With the viscous term (D16), eta_bar on the diagonal of a and of R; a
    point of three Rankine surfaces then has P = I - D_A (G D_A + eta_bar
    I)^-1 G, no longer zero, and which set of three the corner used matters:
    with ``trial`` it is the one return_principal chose.

    The Rankine regions (Clausen 2007, §5.5.2): the same formula on their
    active surfaces, P = I - D_A (G D_A)^-1 G; zero on a point."""
    identity = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]
    if region == "elastic":
        return identity
    tension = dict(TENSION_RETURNS)
    if region in tension:
        active = tension[region][0] if trial is None else _active_set(m, region, trial)
        if len(active) == 3 and not m.viscosity:
            return [[0.0] * 3 for _ in range(3)]
        surfaces = _surfaces(m)
        g = [surfaces[k][0] for k in active]
        d = [_stress_change(m, surfaces[k][2]) for k in active]
        a = [[sum(x * y for x, y in zip(gj, dk)) for dk in d] for gj in g]
        for k in range(len(active)):
            a[k][k] += m.viscosity
        cols = []
        for j in range(3):          # d lambda / d trial_j = A^-1 (column j of G)
            cols.append(_solve(a, [gj[j] for gj in g]))
        return [[identity[i][j] - sum(d[k][i] * cols[j][k] for k in range(len(active)))
                 for j in range(3)] for i in range(3)]
    if region == "apex":
        return [[0.0] * 3 for _ in range(3)]
    sf = math.sin(m.phi)
    flows = _flows(m)
    d1 = _stress_change(m, flows["N1"])
    ga = (1.0 + sf, 0.0, -(1.0 - sf))           # gradient of the main plane

    def dot(u, v):
        return sum(x * y for x, y in zip(u, v))

    eta = m.viscosity
    if region == "plane":
        a = dot(ga, d1) + eta                    # = Eq. (8.72), and eta_bar (D16)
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
    r = ((dot(ga, d1) + eta, dot(ga, db)), (dot(gb, d1), dot(gb, db) + eta))
    det = r[0][0] * r[1][1] - r[0][1] * r[1][0]
    inv = ((r[1][1] / det, -r[0][1] / det), (-r[1][0] / det, r[0][0] / det))
    # d dgamma_a / d trial_j and d dgamma_b / d trial_j
    dga = [inv[0][0] * ga[j] + inv[0][1] * gb[j] for j in range(3)]
    dgb = [inv[1][0] * ga[j] + inv[1][1] * gb[j] for j in range(3)]
    return [[identity[i][j] - d1[i] * dga[j] - db[i] * dgb[j]
             for j in range(3)] for i in range(3)]


def apex_stiffness(m: MohrCoulomb, trial, returned):
    """The stiffness of a point returned to the apex, (normal part, shear
    part) of D_Koiter / alpha in principal axes (spec 038, D3), or None when
    the trial is already at the apex and there is no plastic strain.

    Clausen (2007), §8.1: D_Koiter = D - (D de_p)(D de_p)^T / (de_p^T D de_p)
    (Eq. 8.5), de_p = D^-1 dsigma_p (Eq. 8.6), and D_Koiter / alpha (Eq. 8.8).
    With a = D de_p = sigma_trial - sigma, which has no shear part in the
    principal axes, the shear terms of D_Koiter are the elastic ones, G. The
    plastic strain of the step has a deviatoric part too, s_trial / 2G: Eq.
    (8.82) of de Souza Neto et al. gives its volumetric one."""
    a = tuple(t - s for t, s in zip(trial, returned))
    if max(abs(x) for x in a) <= TOLERANCE * max(1.0, *(abs(x) for x in trial)):
        return None
    g, k, nu = m.shear_modulus, m.bulk_modulus, m.poisson
    lam = k - 2.0 * g / 3.0
    strain = tuple((a[i] - nu * (a[(i + 1) % 3] + a[(i + 2) % 3])) / m.young for i in range(3))
    work = sum(x * y for x, y in zip(strain, a))
    normal = [[(lam + (2.0 * g if i == j else 0.0) - a[i] * a[j] / work) / APEX_ALPHA
               for j in range(3)] for i in range(3)]
    return normal, g / APEX_ALPHA


def _tangent(m: MohrCoulomb, names: list[str], trial: tuple[float, float, float],
             returned: tuple[float, float, float], region: str,
             theta: float, axisymmetric: bool = False, p=None) -> list[list[float]]:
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
    transformation from the principal axes and A^T the strain one.

    In axisymmetry the hoop direction is the third principal one and its
    strain is a variable: C keeps its row and column, (P De)[i][j] for i, j
    in (hi, lo, hoop), and A gains the hoop as an identity (it does not
    rotate). Then D is 4 x 4 on (eps_r, eps_z, eps_theta, gamma_rz).

    ``p``: the principal derivatives of a law that builds its own on this
    return (the hardening-softening law, spec 024, D7); by default those of
    the region."""
    g, k = m.shear_modulus, m.bulk_modulus
    lam = k - 2.0 * g / 3.0
    apex = apex_stiffness(m, trial, returned) if p is None and region == "apex" else None
    if p is None:
        p = principal_derivatives(m, region, trial if m.viscosity else None)
    where = {name: i for i, name in enumerate(names)}   # name -> sorted index
    h, l_ = where["hi"], where["lo"]

    def de(i, j):                       # elastic matrix in principal axes
        return lam + (2.0 * g if i == j else 0.0)

    def c(i, j):                        # (P De)[i][j], j in-plane
        if apex is not None:
            return apex[0][i][j]
        return sum(p[i][q] * de(q, j) for q in range(3))

    c_hh, c_hl, c_lh, c_ll = c(h, h), c(h, l_), c(l_, h), c(l_, l_)
    gap = trial[h] - trial[l_]
    if apex is not None:
        shear = apex[1]
    elif abs(gap) > TOLERANCE * max(1.0, abs(trial[h]), abs(trial[l_])):
        shear = g * (returned[h] - returned[l_]) / gap
    else:
        shear = g * (p[h][h] - p[h][l_])
    cs, sn = math.cos(theta), math.sin(theta)
    if axisymmetric:
        z = where["zz"]
        a = [[cs * cs, sn * sn, 0.0, -2.0 * sn * cs],
             [sn * sn, cs * cs, 0.0, 2.0 * sn * cs],
             [0.0, 0.0, 1.0, 0.0],
             [sn * cs, -sn * cs, 0.0, cs * cs - sn * sn]]
        cp = [[c_hh, c_hl, c(h, z), 0.0], [c_lh, c_ll, c(l_, z), 0.0],
              [c(z, h), c(z, l_), c(z, z), 0.0], [0.0, 0.0, 0.0, shear]]
        ac = [[sum(a[i][q] * cp[q][j] for q in range(4)) for j in range(4)]
              for i in range(4)]
        return [[sum(ac[i][q] * a[j][q] for q in range(4)) for j in range(4)]
                for i in range(4)]
    a = [[cs * cs, sn * sn, -2.0 * sn * cs],
         [sn * sn, cs * cs, 2.0 * sn * cs],
         [sn * cs, -sn * cs, cs * cs - sn * sn]]
    cp = [[c_hh, c_hl, 0.0], [c_lh, c_ll, 0.0], [0.0, 0.0, shear]]
    ac = [[sum(a[i][q] * cp[q][j] for q in range(3)) for j in range(3)]
          for i in range(3)]
    return [[sum(ac[i][q] * a[j][q] for q in range(3)) for j in range(3)]
            for i in range(3)]


def update(m: MohrCoulomb, stress: tuple[float, float, float, float],
           strain_increment: tuple[float, ...],
           tangent: bool = False) -> Update:
    """Box 8.4: elastic predictor, spectral decomposition, return, assembly.

    ``stress`` is (sigma_xx, sigma_yy, sigma_zz, tau_xy) at the start of the
    increment and ``strain_increment`` (d_eps_xx, d_eps_yy, d_gamma_xy) with
    d_eps_zz = 0 (plane strain); or, in axisymmetry, (sigma_r, sigma_z,
    sigma_theta, tau_rz) and (d_eps_r, d_eps_z, d_eps_theta, d_gamma_rz)
    (SUMC, lines 57-65). With ``tangent``, the consistent tangent of this
    update too (§8.2.4): 3 x 3, or 4 x 4 in axisymmetry."""
    axisymmetric = len(strain_increment) == 4
    d = (axisymmetric_stress_increment(m.young, m.poisson, strain_increment)
         if axisymmetric else stress_increment(m.young, m.poisson, strain_increment))
    t_xx, t_yy, t_zz, t_xy = (stress[0] + d[0], stress[1] + d[1],
                              stress[2] + d[2], stress[3] + d[3])
    # (ii) spectral decomposition: two in-plane principal stresses and zz
    p_hi, p_lo, theta = principal_in_plane(t_xx, t_yy, t_xy)
    values = [("hi", p_hi), ("lo", p_lo), ("zz", t_zz)]
    values.sort(key=lambda kv: kv[1], reverse=True)
    trial = tuple(v for _, v in values)
    returned, region, dgamma = return_principal(m, trial)
    names = [name for name, _ in values]
    d_tangent = (_tangent(m, names, trial, returned, region, theta, axisymmetric)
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
