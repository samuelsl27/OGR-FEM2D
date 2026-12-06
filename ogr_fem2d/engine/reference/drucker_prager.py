# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Perfectly plastic Drucker-Prager in plane strain: implicit elastic
predictor / return mapping (spec 008, RF-2, D7).

Source: de Souza Neto, E. A., Perić, D. and Owen, D. R. J. (2008).
*Computational Methods for Plasticity*, Wiley (dSN), read on the page:

* the yield function, tension positive, Eq. (6.121), p. 167:
      Phi = sqrt(J2(s)) + eta p - xi c;
* the three matches to Mohr-Coulomb (p. 167-168), all with the apex of the
  cone on that of Mohr-Coulomb:
      outer cone, the compression cone, Eq. (6.122):
          eta = 6 sin(phi) / (sqrt(3) (3 - sin(phi))), xi = 6 cos(phi) / (...);
      inner cone, the extension cone, Eq. (6.123): the same with 3 + sin(phi);
      plane strain match, Eq. (6.124), «identical collapse loads under plane
      strain» (Chen and Mizuno 1990, §4.7; Drucker and Prager 1952, Eq. 10):
          eta = 3 tan(phi) / sqrt(9 + 12 tan^2(phi)), xi = 3 / sqrt(9 + 12 tan^2(phi));
  the default of the program is the plane strain match (spec 008, D7): the
  one that gives Prandtl's load in dSN §8.4.3 (15.0 against 14.8; the outer
  cone gives 35.7 and the inner 17.3);
* the non-associated potential, Eqs. (6.162)-(6.165) and (8.103): Psi =
  sqrt(J2(s)) + eta_bar p, eta_bar the eta of the match with psi for phi;
  the flow vector, Eq. (8.105), N = s / (2 sqrt(J2)) + eta_bar I / 3;
* the return to the smooth part, Eqs. (8.112)-(8.117), with c constant
  (Remark 8.4: closed form): dgamma = Phi(trial) / (G + K eta eta_bar),
  s = (1 - G dgamma / sqrt(J2(s_trial))) s_trial, p = p_trial - K eta_bar
  dgamma; valid when sqrt(J2(s_trial)) - G dgamma >= 0, Eq. (8.123);
* otherwise the return to the apex, Eqs. (8.118)-(8.121): sigma = p I with,
  for c constant, p = c xi / eta, the apex of the yield surface (Phi = 0
  with J2 = 0). The printed Eqs. (8.118) and (8.120) have the bars of alpha
  and beta swapped (p. 327: they put the apex at c xi / eta_bar); subroutine
  SUDP (p. 336, lines 114-115) has alpha = xi / eta_bar, beta = xi / eta,
  which is what the yield function says. With psi = 0 (eta_bar = 0) the apex
  return "does not make sense" (p. 327): ReturnMappingError, as Mohr-Coulomb;
* the consistent tangent of the smooth return, Eq. (8.132) with A of Eq.
  (8.133), H = 0:
      D = 2G (1 - q) I_d + 2G (q - G A) D x D - sqrt(2) G A K (eta D x I
          + eta_bar I x D) + K (1 - K eta eta_bar A) I x I,
      q = dgamma / (sqrt(2) |e_trial_d|) = G dgamma / sqrt(J2(s_trial)),
      A = 1 / (G + K eta eta_bar), D = s_trial / |s_trial|;
  and of the apex, Eq. (8.140) with H = 0: zero (Remark 8.5).

The viscous term (spec 011, D16), a means of the calculation: with
``viscosity`` eta_v = eta / dt > 0 (stress units) the return to the cone
satisfies Phi(sigma) = eta_v dgamma in place of Phi = 0: Duretz, de Borst
and Le Pourhiet (2019), Eq. (15), p. 5, read on the page, dlambda =
F(sigma_trial) / (G + K sin(phi) sin(psi) + eta^vp / dt + H), their
Drucker-Prager being this one with eta = sin(phi), xi = cos(phi) and
eta_bar = sin(psi); in the notation above and with H = 0,

    dgamma = Phi(trial) / (G + K eta eta_bar + eta_v).

The term enters the tangent where a hardening modulus would (Duretz, Eq.
18: the denominator H + eta^vp / dt + ...): Eq. (8.132) with A = 1 / (G + K
eta eta_bar + eta_v). With eta_v = 0, the same code and the same bits. The
apex with the viscous term has no source and is refused.

Plane strain: the trial stress is three-dimensional with eps_zz = 0; the
tangent is built on (eps_xx, eps_yy, eps_zz, gamma_xy) and the zz column is
dropped. Axisymmetry is refused until a case validates it (spec 008, D12).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .elastic import stress_increment
from ..interface import viscosity_of
from .laws import SHEAR, LawParameters, LawUpdate
from .mohr_coulomb import ReturnMappingError, TOLERANCE

#: The matches to Mohr-Coulomb (dSN, Eqs. 6.122-6.124 and 6.163-6.165).
FITS = ("plane_strain", "outer", "inner")


def match(fit: str, angle: float) -> tuple[float, float]:
    """(eta, xi) of a match for the angle (phi; with psi, eta is eta_bar)."""
    if fit == "plane_strain":
        root = math.sqrt(9.0 + 12.0 * math.tan(angle) ** 2)
        return 3.0 * math.tan(angle) / root, 3.0 / root
    sign = -1.0 if fit == "outer" else 1.0
    if fit not in ("outer", "inner"):
        raise ValueError(f"unknown Drucker-Prager match {fit!r}: one of {FITS}")
    denominator = math.sqrt(3.0) * (3.0 + sign * math.sin(angle))
    return 6.0 * math.sin(angle) / denominator, 6.0 * math.cos(angle) / denominator


@dataclass(frozen=True)
class DruckerPrager(LawParameters):
    """Material: E, nu, the Mohr-Coulomb c, phi and psi (radians) it is
    matched to, and the match (FITS). A law of the common contract
    (laws.py) with no state: perfectly plastic."""
    young: float
    poisson: float
    cohesion: float
    phi: float
    psi: float
    fit: str = "plane_strain"
    #: the viscous term eta / dt of spec 011 (D16), stress units: 0 is the
    #: law of the source, bit for bit
    viscosity: float = 0.0

    #: its kind and its parameters in the material table (interface.py):
    #: E, nu, c, phi, psi and the match by its index in FITS
    KIND = 2

    def table_row(self) -> tuple[float, ...]:
        return (self.young, self.poisson, self.cohesion, self.phi, self.psi,
                float(FITS.index(self.fit)))

    def __post_init__(self):
        if self.viscosity < 0.0:
            raise ValueError("the viscous term cannot be negative (spec 011, D16)")

    @classmethod
    def from_row(cls, row) -> "DruckerPrager":
        return cls(*(float(x) for x in row[1:6]), fit=FITS[int(row[6])],
                   viscosity=viscosity_of(row))

    @property
    def eta(self) -> float:
        return match(self.fit, self.phi)[0]

    @property
    def xi(self) -> float:
        return match(self.fit, self.phi)[1]

    @property
    def eta_bar(self) -> float:
        return match(self.fit, self.psi)[0]

    @property
    def shear_modulus(self) -> float:
        return self.young / (2.0 * (1.0 + self.poisson))

    @property
    def bulk_modulus(self) -> float:
        return self.young / (3.0 * (1.0 - 2.0 * self.poisson))

    def integrate(self, stress, state, strain_increment) -> LawUpdate:
        """update() with its tangent; every return is to a shear surface
        (mode SHEAR). Plane strain only (spec 008, D12)."""
        if len(strain_increment) != 3:
            raise ValueError("Drucker-Prager is not validated in axisymmetry (spec 008, D12)")
        stress, region, tangent = update(self, stress, strain_increment)
        return LawUpdate(stress, tuple(state), 0 if region == "elastic" else SHEAR,
                         tangent, region)


def _invariants(s4):
    """(p, deviator (xx, yy, zz, xy), sqrt(J2)) of (sxx, syy, szz, txy)."""
    p = (s4[0] + s4[1] + s4[2]) / 3.0
    dev = (s4[0] - p, s4[1] - p, s4[2] - p, s4[3])
    j2 = 0.5 * (dev[0] ** 2 + dev[1] ** 2 + dev[2] ** 2) + dev[3] ** 2
    return p, dev, math.sqrt(j2)


def yield_function(m: DruckerPrager, s4) -> float:
    """Eq. (6.121)."""
    p, _dev, root = _invariants(s4)
    return root + m.eta * p - m.xi * m.cohesion


def update(m: DruckerPrager, stress, strain_increment):
    """The return of the module's notes: (stress, region, tangent 3 x 3 on
    (eps_xx, eps_yy, gamma_xy))."""
    g, k = m.shear_modulus, m.bulk_modulus
    d = stress_increment(m.young, m.poisson, strain_increment)
    trial = tuple(s + ds for s, ds in zip(stress, d))
    p, dev, root = _invariants(trial)
    eta, xi, eta_bar = m.eta, m.xi, m.eta_bar
    phi_trial = root + eta * p - xi * m.cohesion
    scale = max(1.0, abs(m.cohesion), *(abs(x) for x in trial))
    if phi_trial <= TOLERANCE * scale:
        return trial, "elastic", _elastic_tangent(g, k)
    viscous = m.viscosity
    # Eq. (8.117), H = 0; with the viscous term, Duretz et al. (2019), Eq. (15)
    dgamma = phi_trial / (g + k * eta * eta_bar + viscous)
    if root - g * dgamma >= 0.0:                          # Eq. (8.123)
        factor = 1.0 - g * dgamma / root
        p_new = p - k * eta_bar * dgamma
        new = tuple(factor * x + (p_new if i < 3 else 0.0) for i, x in enumerate(dev))
        return new, "cone", _cone_tangent(g, k, eta, eta_bar, dev, root, dgamma, viscous)
    if viscous:
        raise ReturnMappingError("return to the Drucker-Prager apex with the viscous term: "
                                 "it has no source (spec 011, D16)")
    if eta_bar == 0.0 or eta == 0.0:
        raise ReturnMappingError("return to the Drucker-Prager apex with psi = 0: "
                                 "no state satisfies it (de Souza Neto et al. 2008, p. 327)")
    p_apex = m.cohesion * xi / eta                        # SUDP, lines 114-115
    return (p_apex, p_apex, p_apex, 0.0), "apex", [[0.0] * 3 for _ in range(3)]


def _elastic_tangent(g, k):
    lam = k - 2.0 * g / 3.0
    return [[lam + 2.0 * g, lam, 0.0], [lam, lam + 2.0 * g, 0.0], [0.0, 0.0, g]]


def _cone_tangent(g, k, eta, eta_bar, dev, root, dgamma, viscous=0.0):
    """Eq. (8.132) with H = 0, on (eps_xx, eps_yy, eps_zz, gamma_xy) ->
    (sigma_xx, sigma_yy, sigma_zz, tau_xy), the zz column dropped; the
    viscous term in A where the hardening would be (Duretz, Eq. 18)."""
    q = g * dgamma / root
    a = 1.0 / (g + k * eta * eta_bar + viscous)           # Eq. (8.133), H = 0
    norm = math.sqrt(2.0) * root                          # |s_trial|
    n = [x / norm for x in dev]                           # D, the unit deviator
    normal = (1.0, 1.0, 1.0, 0.0)                         # I
    out = [[0.0] * 4 for _ in range(4)]
    for i in range(4):
        for j in range(4):
            # the deviatoric projection I_d on engineering shear: 1/2 on the shear
            if i < 3 and j < 3:
                i_d = (1.0 if i == j else 0.0) - 1.0 / 3.0
            else:
                i_d = 0.5 if i == j == 3 else 0.0
            # D : d eps = sum D_ii d eps_ii + D_xy d gamma_xy (2 D_xy d eps_xy)
            n_j = n[j]
            out[i][j] = (2.0 * g * (1.0 - q) * i_d
                         + 2.0 * g * (q - g * a) * n[i] * n_j
                         - math.sqrt(2.0) * g * a * k * (eta * n[i] * normal[j]
                                                         + eta_bar * normal[i] * n_j)
                         + k * (1.0 - k * eta * eta_bar * a) * normal[i] * normal[j])
    keep = (0, 1, 3)
    return [[out[i][j] for j in keep] for i in keep]
