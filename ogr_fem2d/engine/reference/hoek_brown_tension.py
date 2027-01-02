# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The generalized Hoek-Brown law with a tension cut-off (spec 042, D31).

Source, read on the page: Hoek, E. and Martin, C. D. (2014). Fracture
initiation and propagation in intact rock - a review. *J. Rock Mech. Geotech.
Eng.* 6(4), 287-300:

* the criterion gives the rock a tension strength larger than the measured one:
  "tensile failure initiates when the minor principal stress sigma_3 equals the
  uniaxial tensile strength sigma_t" (p. 291), which cuts the Hoek-Brown
  envelope off;
* the cut-off of an intact rock, a fit of Fig. 10 (p. 292, r^2 = 0.96):
  sigma_ci / |sigma_t| = 8.62 + 0.7 m_i (``intact_tension``). With m_i above
  25 it is of no practical use (p. 292). The law does not apply it by itself:
  the cut-off is given, since it is of an intact rock and the criterion here is
  that of a rock mass too.

**The law**: to the surface of hoek_brown.py, f = sigma_1 - sigma_3 - sigma_ci
(s - m_b sigma_1 / sigma_ci)^a = 0 (tension positive, sigma_1 >= sigma_2 >=
sigma_3), are added the planes sigma_i = sigma_t, with associated flow, as
those of the Mohr-Coulomb law (Clausen 2007, Eq. 5.25). 0 <= sigma_t <= s
sigma_ci / m_b, the apex: with the apex, the law is that of hoek_brown.py.

**The return** (principal stresses; D the isotropic elasticity): the one
without the cut-off when its sigma_1 is not above sigma_t. If it is, sigma_1 =
sigma_t and, as the potential of the criterion depends on sigma_1 alone (k_g of
Eq. 6.18 at sigma_t), every return is linear: sigma = sigma_trial - D N lambda,
N the flow vectors of the planes that hold it and, where the criterion does
too, its own, with sigma_3 that of the criterion at sigma_t, S = sigma_t -
sigma_ci (s - m_b sigma_t / sigma_ci)^a. The regions, each one with its stress
and the multipliers that have to be >= 0 (Koiter's rule):

    t1          (sigma_t, sigma_2, sigma_3)         one plane
    t12         (sigma_t, sigma_t, sigma_3)         two
    t1_surface  (sigma_t, sigma_2, S)               one and the criterion
    t12_l1      (sigma_t, sigma_t, S)               two and its edge l_1
    t1_l2       (sigma_t, S, S)                     one and its edge l_2
    t123        (sigma_t, sigma_t, sigma_t)         the three

The one whose stress is admissible and whose multipliers are >= 0 is the
return: with associated flow, the point of the admissible set closest to the
trial in the energy of D^-1, which is what the test checks it against.

**With residual values** the marked point has the residual criterion and the
least of sigma_t and the apex of that criterion.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from . import hoek_brown as hb
from .hoek_brown import HoekBrown
from .mohr_coulomb import TOLERANCE, ReturnMappingError


def intact_tension(sigma_ci: float, mi: float) -> float:
    """|sigma_t| of an intact rock, Hoek and Martin (2014), Fig. 10."""
    return sigma_ci / (8.62 + 0.7 * mi)


@dataclass(frozen=True)
class HoekBrownTension(HoekBrown):
    """Hoek-Brown with ``tension``, the cut-off sigma_t (the module's notes)."""
    tension: float = 0.0

    #: kind and row (interface.py): those of Hoek-Brown and sigma_t
    KIND = 11

    def table_row(self) -> tuple[float, ...]:
        return super().table_row() + (self.tension,)

    @classmethod
    def from_row(cls, row) -> "HoekBrownTension":
        b = HoekBrown.from_row(row)
        return cls(b.young, b.poisson, b.sigma_ci, b.mb, b.s, b.a, b.mg, b.residual_mb,
                   b.residual_s, b.residual_a, float(row[12]))

    def peak(self) -> "HoekBrownTension":
        return HoekBrownTension(self.young, self.poisson, self.sigma_ci, self.mb, self.s, self.a,
                                self.mg, tension=self.tension)

    def residual(self) -> "HoekBrownTension":
        law = super().residual()
        return HoekBrownTension(law.young, law.poisson, law.sigma_ci, law.mb, law.s, law.a,
                                law.mg, tension=min(self.tension, law.apex))

    def principal_update(self, trial):
        return _principal_update(self, trial)


def _identity():
    return [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]


def _principal_update(m: HoekBrownTension, trial):
    """(sigma, region, d sigma / d trial), trial ordered s1 >= s2 >= s3."""
    scale = max(1.0, *(abs(t) for t in trial), m.sigma_ci)
    eps = TOLERANCE * scale
    t = m.tension
    try:
        plain = hb._principal_update(m, trial)
    except ReturnMappingError:
        # no return without the cut-off (the apex with m_g = 0): the planes may
        # still hold it
        plain = None
    if plain is not None and plain[0][0] <= t + eps:
        return plain
    dp = hb._dp(m)
    lam, g2 = dp[0][1], dp[0][0] - dp[0][1]

    def below(s3) -> bool:
        """Whether (sigma_t, s3) is inside the criterion."""
        return hb.yield_function(m, t, s3) <= eps

    # one plane: sigma_1 alone goes back, D e_1 = (lam + 2G, lam, lam)
    l1 = (trial[0] - t) / (lam + g2)
    s2, s3 = trial[1] - lam * l1, trial[2] - lam * l1
    if s2 <= t + eps and below(s3):
        r = lam / (lam + g2)
        return (t, s2, s3), "t1", [[0.0, 0.0, 0.0], [-r, 1.0, 0.0], [-r, 0.0, 1.0]]
    # two planes: (sigma_1, sigma_2) = sigma_t; l1 + l2 from their sum
    both = (trial[0] + trial[1] - 2.0 * t) / (2.0 * lam + g2)
    l2 = (trial[1] - t - lam * both) / g2
    s3 = trial[2] - lam * both
    if l2 >= -eps / g2 and s3 <= t + eps and below(s3):
        r = lam / (2.0 * lam + g2)
        return (t, t, s3), "t12", [[0.0] * 3, [0.0] * 3, [-r, -r, 1.0]]
    # the elastic strain given back at a corner, D^-1 (trial - sigma)
    young, nu = m.young, m.poisson

    def given(sigma):
        d = [a - b for a, b in zip(trial, sigma)]
        tr = sum(d)
        return [((1.0 + nu) * x - nu * tr) / young for x in d]
    least = -1e-12 * scale / young
    base = m.s - m.mb * t / m.sigma_ci
    corner = t - m.sigma_ci * max(base, 0.0) ** m.a
    if base > 0.0 or m.mg == 0.0:
        kg = hb._k(m, t, m.mg)[0]
        # one plane and the criterion: sigma_1 and sigma_3 held, sigma_2 free
        r = lam / (lam + g2)                       # nu / (1 - nu) of a free sigma_2
        nu1 = lam / (2.0 * lam + g2)
        s2 = trial[1] - nu1 * ((trial[0] - t) + (trial[2] - corner))
        if corner - eps <= s2 <= t + eps:
            e = given((t, s2, corner))
            if -e[2] >= least and e[0] + kg * e[2] >= least * max(1.0, kg):
                return (t, s2, corner), "t1_surface", [[0.0] * 3, [-nu1, 1.0, -nu1], [0.0] * 3]
        e = given((t, t, corner))
        if (min(e[0], e[1], -e[2]) >= least
                and e[0] + e[1] + kg * e[2] >= least * max(1.0, kg)):
            return (t, t, corner), "t12_l1", [[0.0] * 3 for _ in range(3)]
        e = given((t, corner, corner))
        if (min(-e[1], -e[2]) >= least
                and e[0] + kg * (e[1] + e[2]) >= least * max(1.0, kg)):
            return (t, corner, corner), "t1_l2", [[0.0] * 3 for _ in range(3)]
    if min(given((t, t, t))) >= least:
        return (t, t, t), "t123", [[0.0] * 3 for _ in range(3)]
    raise ReturnMappingError("no return of the Hoek-Brown law with the tension cut-off satisfies "
                             "its conditions")


def hoek_brown_tension_problems(m: HoekBrownTension) -> list[str]:
    """Why the cut-off is not valid: 0 <= sigma_t <= s sigma_ci / m_b."""
    if not (isinstance(m.tension, (int, float)) and math.isfinite(m.tension)):
        return ["the tension cut-off must be a finite number"]
    if not 0.0 <= m.tension <= m.apex * (1.0 + 1e-12):
        return [f"the tension cut-off needs 0 <= sigma_t <= s sigma_ci / m_b = {m.apex:.6g}: "
                "above it the criterion already limits the tension"]
    return []
