# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The water that freezes in a material (spec 033): its unfrozen fraction, its
heat capacity, its enthalpy with the latent heat, and the conductivity of the
soil frozen and unfrozen. Pure functions of the temperature, the reference of
every law at a point (rule 8); ``thermal.py`` uses them in the elements
(docs/motor/termico.md).

Sources (read on the page, spec 033, D2; the derivations are in its
``plan.md``; all in ``Bibliografia/13_Termico_y_cambio_de_fase``):

* Tubini, N., Gruber, S. and Rigon, R. (2021). A method for solving heat
  transfer with phase change in ice or soil that allows for large time steps
  while guaranteeing energy conservation. *The Cryosphere* 15, 2541-2568: the
  enthalpy of a soil, h = C_T (T - T_ref) + rho_w L theta_w(T), T_ref = 0 C,
  Eqs. (6)-(8), p. 2543; the apparent capacity, its derivative, Eq. (3).
* McKenzie, J. M., Voss, C. I. and Siegel, D. I. (2007). Groundwater flow with
  energy transport and water-ice phase change. *Advances in Water Resources*
  30(4), 966-983: the linear freezing function, Eqs. (6)-(8), and the
  exponential one, Eqs. (9)-(10); the apparent capacity, Eq. (5).
* U.S. Army and Air Force (1988). TM 5-852-6, *Calculation methods for
  determination of depths of freeze and thaw in soils*: the volumetric heat
  capacity by components, C = gamma_d (c + 1.0 w) unfrozen and gamma_d (c +
  0.5 w) frozen, Eqs. (2-1)-(2-2), Sect. 2-1 c (PDF 6).
* Johansen's conductivity, through Dai, Y. et al. (2019). Evaluation of soil
  thermal conductivity schemes for use in land surface modeling. *JAMES* 11
  (arXiv:1908.04579), Eqs. (1)-(7); and Côté, J. and Konrad, J.-M. (2004). On
  the assessment of the thermal conductivity of granular materials. *57th
  Canadian Geotechnical Conference*, Eqs. (2)-(4).
* Côté, J. and Konrad, J.-M. (2005). A generalized thermal conductivity model
  for soils and construction materials. *Canadian Geotechnical Journal*
  42(2), 443-458 (spec 033, ampliación, D25-D27): K_e, Eq. (13), p. 446; the
  frozen saturated soil with the porosity n_f and the saturation S_rf of the
  9 % expansion of the water that freezes, Eqs. (17)-(22), p. 447; Anderson
  and Tice's unfrozen water, Eqs. (23)-(24), p. 447; Johansen's k_s from the
  quartz, Eq. (27), p. 448; k_dry = chi 10^(-eta n), Eq. (28), p. 451. Before
  the original was had, through Dai et al.
  (2019), Eqs. (12)-(13); Côté and Konrad (2004), Eqs. (8)-(9); and
  Boulanger-Martel, V., Poirier, A., Côté, J. and Bussière, B. (2018).
  Thermal conductivity of Meadowbank's mine waste rocks and tailings.
  *GeoEdmonton 2018*, Eqs. (1)-(4): the frozen saturated conductivity with the
  unfrozen water, k_s^(1-n) k_i^(n-theta_u) k_w^theta_u.

* Dall'Amico, M., Endrizzi, S., Gruber, S. and Rigon, R. (2011). A robust and
  energy-conserving model of freezing variably-saturated soil. *The
  Cryosphere* 5, 469-484 (spec 041, D10): the temperature T* below which the
  water of a soil of suction head psi_w0 freezes, Eq. (17); its suction head at
  a lower temperature, Eqs. (19) and (21); and the unfrozen water, the
  retention of van Genuchten at it, Eq. (23) (p. 472-473).

**The water** of a material (D10): its porosity n, its volumetric water
content theta (water and ice, counted as water: 0 <= theta <= n) and its dry
density rho_d (kg/m3). **The curve** gives f(T), the fraction of that water
that is not frozen (D6): theta_u = theta f, and the ice theta_i = theta (1 - f)
(as the water it comes from: the mass is kept, the volume of the ice is not
used). **Frozen** is f < 1.

Units: SI (spec 029, D12): m, s, C, W, J, kg.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

#: the curves of the unfrozen fraction (D6)
LINEAR, EXPONENTIAL, TABLE = "linear", "exponential", "table"
#: Anderson and Tice's, of the specific surface (spec 033, D27)
ANDERSON_TICE = "anderson_tice"
#: that of the retention of the soil (spec 041, D10)
RETENTION = "retention"
CURVES = (LINEAR, EXPONENTIAL, TABLE, ANDERSON_TICE, RETENTION)
#: the temperature at which free water freezes, in kelvin: 0 C
KELVIN = 273.15
#: the density of water of Côté and Konrad's Eq. (25) (D27)
_RHO_W_AT = 1000.0
#: the laws of the conductivity (D9)
JOHANSEN, COTE_KONRAD = "johansen", "cote_konrad"
LAWS = (JOHANSEN, COTE_KONRAD)
#: Johansen's texture and his dry soil (D9)
COARSE, FINE = "coarse", "fine"
TEXTURES = (COARSE, FINE)
NATURAL, CRUSHED = "natural", "crushed"
DRY_SOILS = (NATURAL, CRUSHED)
#: the reference temperature of the enthalpy (D5; Tubini et al. 2021, p. 2543)
T_REF = 0.0
#: points of the grid where the maximum of the apparent capacity is sought (D4)
GRID = 64


def _finite(*v) -> bool:
    return all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
               for x in v)


# ------------------------------------------------------------------ the constants
@dataclass(frozen=True)
class Constants:
    """The constants of the water and of the ice (D13), with the source of each
    default: rho_w (kg/m3) and the latent heat L (J/kg), c_w and c_i (J/kg/C):
    Tubini et al. (2021), Table E1 (whose unit, J m-3 C-1, is a misprint); k_w
    and k_i (W/m/C): Côté and Konrad (2004), Eq. (4)."""
    water_density: float = 1000.0
    latent_heat: float = 333700.0
    water_heat: float = 4187.0
    ice_heat: float = 2108.0
    water_conductivity: float = 0.6
    ice_conductivity: float = 2.24

    def problems(self) -> list[str]:
        out = []
        for name in ("water_density", "latent_heat", "water_heat", "ice_heat",
                     "water_conductivity", "ice_conductivity"):
            v = getattr(self, name)
            if not (_finite(v) and v > 0.0):
                out.append(f"the constant {name} {v!r} is not > 0")
        return out


# ------------------------------------------------------------------ the retention
@dataclass(frozen=True)
class Retention:
    """The retention of van Genuchten (1980) of a soil, and what turns a
    temperature into a suction (spec 041, D10; Dall'Amico et al. 2011):
    theta = theta_r + (theta_s - theta_r) [1 + (alpha h)^n]^-m, h >= 0 the
    suction head (m), ``alpha`` in 1/m; the gravity g (m/s2) and the latent
    heat L (J/kg). The water of a soil at the suction h0 freezes below

        T* = T_m - g T_m h0 / L                    (Eq. 17)

    and at T < T* its suction is h = h0 + L (T* - T) / (g T*), the
    temperatures in kelvin (Eqs. 19, 21): the soil dries as it freezes, and
    its unfrozen water is its retention there (Eq. 23)."""
    theta_s: float
    theta_r: float
    alpha: float
    n: float
    m: float
    gravity: float = 9.81
    latent_heat: float = 333700.0

    def problems(self) -> list[str]:
        out = []
        if not (_finite(self.theta_s, self.theta_r) and 0.0 <= self.theta_r < self.theta_s <= 1.0):
            out.append(f"the retention: theta_r {self.theta_r!r} and theta_s {self.theta_s!r} are "
                       "not 0 <= theta_r < theta_s <= 1")
        if not (_finite(self.alpha) and self.alpha > 0.0):
            out.append(f"the retention: alpha {self.alpha!r} is not > 0 (1/m)")
        if not (_finite(self.n) and self.n > 1.0):
            out.append(f"the retention: n {self.n!r} is not > 1")
        if not (_finite(self.m) and 0.0 < self.m < 1.0):
            out.append(f"the retention: m {self.m!r} is not in (0, 1)")
        for name in ("gravity", "latent_heat"):
            if not (_finite(getattr(self, name)) and getattr(self, name) > 0.0):
                out.append(f"the retention: the {name} {getattr(self, name)!r} is not > 0")
        return out

    def content(self, h):
        """theta(h), h >= 0 (at h < 0, theta_s)."""
        x = self.alpha * np.maximum(np.asarray(h, dtype=float), 0.0)
        return self.theta_r + (self.theta_s - self.theta_r) * (1.0 + x ** self.n) ** -self.m

    def slope(self, h):
        """dtheta/dh <= 0."""
        x = self.alpha * np.maximum(np.asarray(h, dtype=float), 0.0)
        return (-(self.theta_s - self.theta_r) * self.m * self.n * self.alpha
                * x ** (self.n - 1.0) * (1.0 + x ** self.n) ** (-self.m - 1.0))

    def suction(self, content):
        """h of a water content in (theta_r, theta_s]: the inverse of
        ``content``."""
        se = (np.asarray(content, dtype=float) - self.theta_r) / (self.theta_s - self.theta_r)
        with np.errstate(divide="ignore", invalid="ignore"):
            out = np.maximum(se ** (-1.0 / self.m) - 1.0, 0.0) ** (1.0 / self.n) / self.alpha
        return np.where(se >= 1.0, 0.0, out)

    def start(self, h0):
        """T* (C) of the suction ``h0`` (Eq. 17)."""
        return -self.gravity * KELVIN * np.asarray(h0, dtype=float) / self.latent_heat

    def rate(self, h0):
        """-dh/dT (m/C) below T*: L / (g T*), T* in kelvin (Eq. 19)."""
        return self.latent_heat / (self.gravity * (KELVIN + self.start(h0)))

    def steepest(self) -> float:
        """The suction at which dtheta/dh is the greatest: (alpha h)^n = (n - 1)
        / (m n + 1)."""
        return ((self.n - 1.0) / (self.m * self.n + 1.0)) ** (1.0 / self.n) / self.alpha


# ------------------------------------------------------------------ the curves
@dataclass(frozen=True)
class Curve:
    """The unfrozen fraction f(T) in [r, 1] (D6). ``liquidus`` T_f, above which
    all the water is liquid (0 C: pure water at one atmosphere); ``residual`` r,
    the fraction that does not freeze. The linear one falls straight to r at
    ``solidus`` T_s (McKenzie et al. 2007, Eqs. 6-8); the exponential one as
    (1 - r) exp[-((T - T_f)/w)^2] + r, ``width`` w (their Eqs. 9-10); the table,
    rows (T, f), straight between them and constant beyond."""
    kind: str = LINEAR
    liquidus: float = 0.0
    solidus: float | None = None
    width: float | None = None
    residual: float = 0.0
    table: tuple[tuple[float, float], ...] = ()
    #: the specific surface of the solids (m2/g), of Anderson and Tice's curve (D27)
    surface: float | None = None
    #: the retention of the soil, of the curve of that name (spec 041, D10)
    retention: Retention | None = None

    def problems(self) -> list[str]:
        out = []
        if self.kind not in CURVES:
            return [f"the curve {self.kind!r} is not one of {CURVES}"]
        if not _finite(self.liquidus):
            out.append(f"the liquidus {self.liquidus!r} is not a finite number (C)")
        if not (_finite(self.residual) and 0.0 <= self.residual < 1.0):
            out.append(f"the residual fraction {self.residual!r} is not in [0, 1)")
        if self.kind == LINEAR:
            if not _finite(self.solidus) or not (_finite(self.liquidus)
                                                 and self.solidus < self.liquidus):
                out.append(f"the solidus {self.solidus!r} is not a number below the "
                           f"liquidus {self.liquidus!r} (C)")
        elif self.kind == EXPONENTIAL:
            if not (_finite(self.width) and self.width > 0.0):
                out.append(f"the width {self.width!r} of the exponential curve is not > 0 (C)")
        elif self.kind == ANDERSON_TICE:
            if not (_finite(self.surface) and self.surface > 0.0):
                out.append(f"the specific surface {self.surface!r} of Anderson and Tice's curve "
                           "is not > 0 (m2/g)")
            if self.liquidus != 0.0 or self.residual != 0.0:
                out.append("Anderson and Tice's curve has its liquidus at 0 C and no residual "
                           "fraction (Côté and Konrad 2005, Eq. 23; spec 033, D27)")
        elif self.kind == RETENTION:
            if not isinstance(self.retention, Retention):
                out.append("the curve of the retention needs the retention of the soil")
            else:
                out += self.retention.problems()
            if self.liquidus != 0.0 or self.residual != 0.0:
                out.append("the curve of the retention has its liquidus and its residual water "
                           "from it (spec 041, D10)")
        else:
            rows = self.table
            if len(rows) < 2 or any(not (isinstance(r, tuple) and len(r) == 2 and _finite(*r))
                                    for r in rows):
                out.append("the table of the unfrozen fraction has two rows (T, f) or more, "
                           "of finite numbers")
            elif any(b[0] <= a[0] for a, b in zip(rows, rows[1:])):
                out.append("the temperatures of the table of the unfrozen fraction increase")
            elif any(not 0.0 <= r[1] <= 1.0 for r in rows) or any(
                    b[1] < a[1] for a, b in zip(rows, rows[1:])):
                out.append("the unfrozen fractions of the table are in [0, 1] and do not "
                           "decrease as the temperature rises")
        return out

    def fraction(self, t):
        """f(T), the unfrozen fraction of the water (Anderson and Tice's needs
        the water: ``Water.fraction``)."""
        t = np.asarray(t, dtype=float)
        if self.kind in (ANDERSON_TICE, RETENTION):
            raise ValueError(f"the curve {self.kind!r} needs the water (Water.fraction)")
        r, tf = self.residual, self.liquidus
        if self.kind == LINEAR:
            return np.clip(r + (1.0 - r) * (t - self.solidus) / (tf - self.solidus), r, 1.0)
        if self.kind == EXPONENTIAL:
            u = (t - tf) / self.width
            return np.where(t >= tf, 1.0, (1.0 - r) * np.exp(-u * u) + r)
        ts, fs = zip(*self.table)
        return np.interp(t, ts, fs)

    def slope(self, t):
        """df/dT (0 where f is flat; at a corner, the slope on its right)."""
        t = np.asarray(t, dtype=float)
        if self.kind in (ANDERSON_TICE, RETENTION):
            raise ValueError(f"the curve {self.kind!r} needs the water (Water.slope)")
        r, tf = self.residual, self.liquidus
        if self.kind == LINEAR:
            inside = (t >= self.solidus) & (t < tf)
            return np.where(inside, (1.0 - r) / (tf - self.solidus), 0.0)
        if self.kind == EXPONENTIAL:
            u = (t - tf) / self.width
            return np.where(t >= tf, 0.0,
                            2.0 * (1.0 - r) * (tf - t) / self.width ** 2 * np.exp(-u * u))
        ts = np.array([p[0] for p in self.table])
        fs = np.array([p[1] for p in self.table])
        k = np.searchsorted(ts, t, side="right") - 1
        inside = (k >= 0) & (k < len(ts) - 1)
        k = np.clip(k, 0, len(ts) - 2)
        return np.where(inside, (fs[k + 1] - fs[k]) / (ts[k + 1] - ts[k]), 0.0)

    def span(self) -> tuple[float, float]:
        """The temperatures between which the water freezes (where f' may be
        > 0)."""
        if self.kind == LINEAR:
            return float(self.solidus), float(self.liquidus)
        if self.kind == EXPONENTIAL:
            return float(self.liquidus - 4.0 * self.width), float(self.liquidus)
        return float(self.table[0][0]), float(self.table[-1][0])

    def candidates(self) -> np.ndarray:
        """Temperatures where the apparent capacity may have its maximum (D4):
        a grid of the span, the maximum of f' of the exponential, and the
        inner side of every corner (the left limit of a jump of C_a)."""
        lo, hi = self.span()
        delta = 1e-9 * max(1.0, hi - lo)
        pts = list(np.linspace(lo, hi, GRID + 2)[1:-1])
        pts += [lo + delta, hi - delta]
        if self.kind == EXPONENTIAL:
            pts.append(self.liquidus - self.width / math.sqrt(2.0))
        if self.kind == TABLE:
            for (ta, _fa), (tb, _fb) in zip(self.table, self.table[1:]):
                d = 1e-9 * max(1.0, tb - ta)
                pts += [ta + d, 0.5 * (ta + tb), tb - d]
        return np.unique(np.asarray(pts, dtype=float))


# ------------------------------------------------------------------ the conductivities
@dataclass(frozen=True)
class Law:
    """The conductivity of the soil frozen and unfrozen (D9): k = k_dry + K_e
    (k_sat - k_dry), k_sat the geometric mean, k_s the conductivity of its
    particles (W/m/C). Johansen's (``texture`` and ``dry``) or Côté and
    Konrad's (``kappa_unfrozen``, ``kappa_frozen``, ``chi`` W/m/C, ``eta``)."""
    kind: str = JOHANSEN
    solid: float | None = None
    texture: str = COARSE
    dry: str = NATURAL
    kappa_unfrozen: float | None = None
    kappa_frozen: float | None = None
    chi: float | None = None
    eta: float | None = None
    #: the quartz content (0 to 1) that gives k_s by Johansen's Eq. (D26), in
    #: place of ``solid``
    quartz: float | None = None

    @property
    def particles(self) -> float:
        """k_s: given, or from the quartz (Côté and Konrad 2005, Eq. 27:
        Johansen's, 7.7^q 2.0^(1-q) for q > 0.2 and 7.7^q 3.0^(1-q) below)."""
        if self.quartz is None:
            return float(self.solid)
        q = float(self.quartz)
        return 7.7 ** q * (2.0 if q > 0.2 else 3.0) ** (1.0 - q)

    def problems(self, water: "Water | None" = None) -> list[str]:
        if self.kind not in LAWS:
            return [f"the law of the conductivity {self.kind!r} is not one of {LAWS}"]
        out = []
        if (self.solid is None) == (self.quartz is None):
            out.append("the conductivity of the particles is given, or its quartz content, one "
                       "of the two (spec 033, D26)")
        elif self.quartz is not None:
            if not (_finite(self.quartz) and 0.0 <= self.quartz <= 1.0):
                out.append(f"the quartz content {self.quartz!r} is not in [0, 1]")
        elif not (_finite(self.solid) and self.solid > 0.0):
            out.append(f"the conductivity of the particles {self.solid!r} is not > 0 (W/m/C)")
        if self.kind == JOHANSEN:
            if self.texture not in TEXTURES:
                out.append(f"Johansen's texture {self.texture!r} is not one of {TEXTURES}")
            if self.dry not in DRY_SOILS:
                out.append(f"Johansen's dry soil {self.dry!r} is not one of {DRY_SOILS}")
            if (water is not None and self.dry == NATURAL
                    and not (_finite(water.dry_density) and 0.0 < water.dry_density < 2700.0
                             / 0.947)):
                out.append(f"Johansen's natural dry soil needs a dry density in (0, 2851) "
                           f"kg/m3, not {water.dry_density!r}")
        else:
            for name in ("kappa_unfrozen", "kappa_frozen", "chi"):
                v = getattr(self, name)
                if not (_finite(v) and v > 0.0):
                    out.append(f"Côté and Konrad's {name} {v!r} is not > 0")
            if not _finite(self.eta):
                out.append(f"Côté and Konrad's eta {self.eta!r} is not a finite number")
        return out

    def kersten(self, saturation, frozen):
        """K_e of the degree of saturation (water and ice)."""
        s = np.asarray(saturation, dtype=float)
        frozen = np.asarray(frozen, dtype=bool)
        if self.kind == JOHANSEN:
            with np.errstate(divide="ignore"):
                log = np.log10(np.maximum(s, 1e-300))
            if self.texture == COARSE:
                unfrozen = np.where(s > 0.05, 0.7 * log + 1.0, 0.0)
            else:
                unfrozen = np.where(s > 0.1, log + 1.0, 0.0)
            return np.where(frozen, s, unfrozen)
        kappa = np.where(frozen, self.kappa_frozen, self.kappa_unfrozen)
        return kappa * s / (1.0 + (kappa - 1.0) * s)

    def dry_conductivity(self, porosity: float, dry_density: float) -> float:
        if self.kind == JOHANSEN:
            if self.dry == NATURAL:
                return (0.135 * dry_density + 64.7) / (2700.0 - 0.947 * dry_density)
            return 0.039 * porosity ** -2.2
        return self.chi * 10.0 ** (-self.eta * porosity)

    def saturated(self, porosity, unfrozen_water, frozen, c: Constants):
        """k_sat: k_s^(1-n) k_w^n unfrozen; k_s^(1-n) k_i^(n-theta_u) k_w^theta_u
        frozen."""
        n = porosity
        tu = np.asarray(unfrozen_water, dtype=float)
        frozen = np.asarray(frozen, dtype=bool)
        base = self.particles ** (1.0 - n)
        return np.where(frozen,
                        base * c.ice_conductivity ** (n - tu) * c.water_conductivity ** tu,
                        base * c.water_conductivity ** n)


# ------------------------------------------------------------------ the water
@dataclass(frozen=True)
class Water:
    """The water of a material (D10) and what goes with it: its curve (D6),
    the latent heat on or off (D8), the heat of its solids c_s (J/kg/C) for the
    capacity by components (D7; None: the constant rho c of the material), and
    the law of its conductivity (D9; None: the constant or the table of spec
    029). ``content`` may be an array (``at``; spec 041, D10): the content of
    each of the temperatures given to its functions, with which it
    broadcasts; its ``problems`` are those of one number."""
    porosity: float
    content: float
    dry_density: float = 0.0
    curve: Curve = Curve()
    latent: bool = True
    solid_heat: float | None = None
    law: Law | None = None

    def problems(self) -> list[str]:
        out = []
        if not (_finite(self.porosity) and 0.0 < self.porosity <= 1.0):
            out.append(f"the porosity {self.porosity!r} is not in (0, 1]")
        if not (_finite(self.content) and self.content >= 0.0):
            out.append(f"the water content {self.content!r} is not >= 0")
        elif _finite(self.porosity) and self.content > self.porosity:
            out.append(f"the water content {self.content!r} is above the porosity "
                       f"{self.porosity!r}")
        if not (_finite(self.dry_density) and self.dry_density >= 0.0):
            out.append(f"the dry density {self.dry_density!r} is not >= 0 (kg/m3)")
        if not isinstance(self.latent, bool):
            out.append("the latent heat is on or off")
        if self.solid_heat is not None and not (_finite(self.solid_heat)
                                                and self.solid_heat >= 0.0):
            out.append(f"the heat of the solids {self.solid_heat!r} is not >= 0 (J/kg/C)")
        out += self.curve.problems()
        if self.curve.kind == ANDERSON_TICE and not (_finite(self.dry_density)
                                                     and self.dry_density > 0.0):
            out.append("Anderson and Tice's curve needs the dry density (kg/m3; spec 033, D27)")
        if self.curve.kind == RETENTION and not out and not (
                self.curve.retention.theta_r < self.content <= self.curve.retention.theta_s):
            out.append(f"the water content {self.content!r} is not in (theta_r, theta_s] = "
                       f"({self.curve.retention.theta_r!r}, {self.curve.retention.theta_s!r}] of "
                       "the retention: no suction holds it (spec 041, D10)")
        if self.law is not None:
            out += self.law.problems(self)
        return out

    def at(self, content) -> "Water":
        """This water with another content: a number, or one per temperature
        (spec 041, D10)."""
        return replace(self, content=content)

    def _anderson_tice(self, t):
        """theta_u of Anderson and Tice below 0 C (Côté and Konrad 2005, Eqs.
        23-24): w_u = exp(0.2618 + 0.5519 ln S_s - 1.449 ln(-T) S_s^-0.264) %, and
        theta_u = w_u rho_d / (100 rho_w); and its derivative."""
        t = np.asarray(t, dtype=float)
        ss = float(self.curve.surface)
        b = 1.449 * ss ** -0.264
        neg = np.where(t < 0.0, -t, 1.0)
        w = np.exp(0.2618 + 0.5519 * math.log(ss) - b * np.log(neg))
        theta_u = w * self.dry_density / (100.0 * _RHO_W_AT)
        return theta_u, theta_u * (-b) / np.where(t < 0.0, t, -1.0)

    def _suction(self, t):
        """(h0, h, rate): the suction of the water unfrozen, at ``t`` below T*
        (h0 above it), and -dh/dT (spec 041, D10)."""
        ret = self.curve.retention
        h0 = ret.suction(self.content)
        rate = ret.rate(h0)
        return h0, h0 + rate * np.maximum(ret.start(h0) - t, 0.0), rate

    def fraction(self, t):
        """f(T), the unfrozen fraction of the water."""
        if self.curve.kind not in (ANDERSON_TICE, RETENTION):
            return self.curve.fraction(t)
        t = np.asarray(t, dtype=float)
        if self.curve.kind == RETENTION:
            h0, h, _rate = self._suction(t)
            return np.where(h > h0, self.curve.retention.content(h) / self.content, 1.0)
        theta = np.asarray(self.content, dtype=float)
        theta_u, _d = self._anderson_tice(t)
        safe = np.where(theta > 0.0, theta, 1.0)
        return np.where((t < 0.0) & (theta > 0.0), np.minimum(1.0, theta_u / safe), 1.0)

    def slope(self, t):
        """df/dT."""
        if self.curve.kind not in (ANDERSON_TICE, RETENTION):
            return self.curve.slope(t)
        t = np.asarray(t, dtype=float)
        if self.curve.kind == RETENTION:
            h0, h, rate = self._suction(t)
            return np.where(h > h0, -self.curve.retention.slope(h) * rate / self.content, 0.0)
        theta = np.asarray(self.content, dtype=float)
        theta_u, d = self._anderson_tice(t)
        safe = np.where(theta > 0.0, theta, 1.0)
        return np.where((t < 0.0) & (theta > 0.0) & (theta_u < theta), d / safe, 0.0)

    def kink(self):
        """Anderson and Tice's, and the retention's: the temperature where
        theta_u = theta (the water starts to freeze below it)."""
        if self.curve.kind == RETENTION:
            return self.curve.retention.start(self.curve.retention.suction(self.content))
        ss = float(self.curve.surface)
        b = 1.449 * ss ** -0.264
        if np.ndim(self.content) == 0:
            target = math.log(100.0 * _RHO_W_AT * self.content / self.dry_density)
            return -math.exp((0.2618 + 0.5519 * math.log(ss) - target) / b)
        target = np.log(100.0 * _RHO_W_AT * np.maximum(self.content, 1e-300) / self.dry_density)
        return -np.exp((0.2618 + 0.5519 * math.log(ss) - target) / b)

    def candidates(self) -> np.ndarray:
        """Where the apparent capacity may have its maximum (D4). With an array
        of contents, a row per content (spec 041)."""
        if self.curve.kind not in (ANDERSON_TICE, RETENTION):
            return self.curve.candidates()
        if self.curve.kind == RETENTION:
            # from T* down, by the suction the soil gains: a grid about the steepest
            # point of the retention, that point, and the inner side of T*
            ret = self.curve.retention
            h0 = np.asarray(ret.suction(self.content), dtype=float)[..., None]
            steep = ret.steepest()
            gain = np.concatenate([[0.0], steep * np.geomspace(1e-3, 1e3, GRID)])
            own = np.maximum(steep - h0, 0.0)
            gain = np.concatenate([np.broadcast_to(gain, h0.shape[:-1] + gain.shape), own], axis=-1)
            start = ret.start(h0)
            out = start - gain / ret.rate(h0) - 1e-12 * np.maximum(1.0, np.abs(start))
            return np.unique(out) if out.ndim == 1 else np.sort(out, axis=-1)
        if np.ndim(self.content) == 0:
            if self.content <= 0.0:
                return np.array([0.0])
            k = self.kink()
            grid = k * np.geomspace(1.0, 100.0, GRID)
            return np.unique(np.concatenate([[k * (1.0 + 1e-9)], grid[1:]]))
        k = np.asarray(self.kink())[..., None]
        grid = np.geomspace(1.0, 100.0, GRID)
        grid[0] = 1.0 + 1e-9
        return np.sort(k * grid, axis=-1)

    @property
    def components(self) -> bool:
        return self.solid_heat is not None

    def capacity(self, t, rho_c: float, c: Constants):
        """C_T(T): the constant rho c, or rho_d c_s + rho_w theta [c_w f + c_i (1 -
        f)] (D7)."""
        t = np.asarray(t, dtype=float)
        if not self.components:
            return np.full(t.shape, float(rho_c))
        f = self.fraction(t)
        return (self.dry_density * self.solid_heat + c.water_density * self.content
                * (c.water_heat * f + c.ice_heat * (1.0 - f)))

    def enthalpy(self, t, rho_c: float, c: Constants):
        """h(T) = C_T (T - T_ref) + rho_w L theta f (D5; the last term with the
        latent heat on)."""
        t = np.asarray(t, dtype=float)
        out = self.capacity(t, rho_c, c) * (t - T_REF)
        if self.latent:
            out = out + c.water_density * c.latent_heat * self.content * self.fraction(t)
        return out

    def latent_part(self, t, c: Constants):
        """rho_w L theta f, the latent heat held in the liquid water (0 off)."""
        t = np.asarray(t, dtype=float)
        if not self.latent:
            return np.zeros(t.shape)
        return c.water_density * c.latent_heat * self.content * self.fraction(t)

    def apparent(self, t, rho_c: float, c: Constants):
        """C_a = dh/dT = C_T + C_T' (T - T_ref) + rho_w L theta f'."""
        t = np.asarray(t, dtype=float)
        df = self.slope(t)
        out = self.capacity(t, rho_c, c)
        if self.components:
            out = out + c.water_density * self.content * (c.water_heat - c.ice_heat) * df * (
                t - T_REF)
        if self.latent:
            out = out + c.water_density * c.latent_heat * self.content * df
        return out

    def lowest(self, c: Constants) -> float:
        """The temperature below which C_a may be negative (the capacity by
        components: T - T_ref > -L/(c_w - c_i), the plan); -inf otherwise."""
        if self.components and self.latent and c.water_heat > c.ice_heat:
            return T_REF - c.latent_heat / (c.water_heat - c.ice_heat)
        return -math.inf

    def conductivity(self, t, c: Constants):
        """k1 of the law at the temperatures ``t`` (D9)."""
        t = np.asarray(t, dtype=float)
        f = self.fraction(t)
        frozen = f < 1.0
        n, theta = self.porosity, self.content
        theta_u = theta * f
        law = self.law
        k_dry = law.dry_conductivity(n, self.dry_density)
        s = np.broadcast_to(np.asarray(theta / n, dtype=float), np.shape(f))
        if law.kind == COTE_KONRAD:
            # D25: Côté and Konrad (2005), Eqs. (19) and (22): with ice, the porosity and
            # the saturation of the soil whose water grew 9 % in volume as it froze
            ice = theta - theta_u
            n_f = np.where(frozen, (n + 0.09 * ice) / (1.0 + 0.09 * ice), n)
            s = np.where(frozen, (1.09 * theta - 0.09 * theta_u) / (n + 0.09 * ice), s)
            k_sat = np.where(frozen, law.particles ** (1.0 - n_f) * c.ice_conductivity
                             ** (n_f - theta_u) * c.water_conductivity ** theta_u,
                             law.particles ** (1.0 - n) * c.water_conductivity ** n)
        else:
            k_sat = law.saturated(n, theta_u, frozen, c)
        return k_dry + law.kersten(s, frozen) * (k_sat - k_dry)
