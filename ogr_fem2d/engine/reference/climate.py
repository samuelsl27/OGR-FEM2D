# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The surface energy balance (spec 035, D15-D22): the heat that the climate
puts into the ground at its surface, in a point (pure functions, rule 8).

Sources (read on the page; the derivations are in the spec's ``plan.md``):

* Saito, H. and Šimůnek, J. (2009). Effects of meteorological models on the
  solution of the surface energy balance and soil temperature variations in
  bare soils. J. Hydrology 373, 545-561: the balance Rn - H - LE - G = 0
  (Eq. 1; Rn and G downwards, H and LE upwards), Rn = (1 - a) S + es ea
  sigma Ta^4 - es sigma Ts^4 (Eqs. 8, 15), sigma = 5.67e-8 (Eq. 14), H = Ca
  (Ts - Ta) / ra (Eq. 49), the aerodynamic resistance (Eq. 30) and its
  correction by the Richardson number of Koivusalo et al. (2001), ra = raa
  psi, psi = 1 / (1 - 10 Ri) with Ri < 0 and 1 + 10 Ri with Ri > 0 (Eqs.
  39-41).
* Saito, H., Šimůnek, J. and Mohanty, B. P. (2006), Vadose Zone J. 5, p. 786:
  the latent heat of vaporization Lw = 2.501e6 - 2369.2 T (J/kg, T in C).
* Allen, R. G., Pereira, L. S., Raes, D. and Smith, M. (1998). FAO Irrigation
  and Drainage Paper 56, ch. 3: the extraterrestrial radiation Ra (Eqs. 21-25,
  Gsc = 0.0820 MJ/m2/min), the daylight hours N (Eq. 34) and Angstrom's Rs =
  (as + bs n / N) Ra (Eq. 35; as = 0.25, bs = 0.50 uncalibrated).

So, the heat that enters the ground (W/m2; positive into it, as every flux
of spec 029, D13):

    G = (1 - a) S + es ea sigma Ta,K^4 - es sigma Ts,K^4 - Ca (Ts - Ta) / ra - rho_w Lw(Ts) E

with E the evaporation given (m/s of water). **The kelvin is here and
nowhere else** (D16): sigma T^4 and Ri take T + 273.15.

**The linearization** (D20) about Tbar, exact at Tbar: G = q0 - h Ts with
h = es sigma Tbar_K^3 + Ca / ra(Tbar) and q0 the rest, ra and Lw of Tbar;
the solver iterates it (Picard) to the fixed point, where it is G itself.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .dynamics import TimeFunction

#: the conversion to kelvin (D16): the one place
KELVIN = 273.15
#: Stefan and Boltzmann's constant, W/m2/K4 (Saito and Šimůnek 2009, Eq. 14)
SIGMA = 5.67e-8
#: von Kármán's constant (Saito and Šimůnek 2009, Eq. 30) and gravity
VON_KARMAN = 0.41
GRAVITY = 9.81
#: the solar constant, MJ/m2/min (FAO-56, Eq. 21)
SOLAR_CONSTANT = 0.0820
#: the FAO-56 warns its Ra is of little use in winter beyond this latitude
HIGH_LATITUDE = 55.0
STABILITIES = ("richardson", "neutral")
SECONDS_PER_DAY = 86400.0


@dataclass(frozen=True)
class Climate:
    """The climate over a surface (D15-D19): every datum a value times its
    function of time (None: constant). The air (C), the wind (m/s, at the
    reference height), the albedo, the emissivities of the soil and of the
    air, the heat capacity of the air Ca (J/m3/C), the reference height,
    the displacement and the roughness lengths for heat and momentum (m;
    bare soil d = 0, zH = zm = 0.001 m: Saito and Šimůnek 2009 with Oke
    1978), the stability (STABILITIES), the solar radiation measured (W/m2)
    or ``calculated`` from the latitude (degrees, north positive), the day of
    the year at t = 0 and the fraction of sunshine n/N with Angstrom's as and
    bs; the evaporation E (m/s of water) and rho_w (kg/m3)."""
    air: float
    wind: float
    albedo: float
    emissivity_soil: float
    emissivity_air: float
    air_capacity: float
    reference_height: float
    air_function: TimeFunction | None = None
    wind_function: TimeFunction | None = None
    albedo_function: TimeFunction | None = None
    displacement: float = 0.0
    roughness_heat: float = 0.001
    roughness_momentum: float = 0.001
    stability: str = "richardson"
    solar: float = 0.0
    solar_function: TimeFunction | None = None
    calculated: bool = False
    latitude: float = 0.0
    day: float = 1.0
    sunshine: float = 0.0
    sunshine_function: TimeFunction | None = None
    a_s: float = 0.25
    b_s: float = 0.50
    evaporation: float = 0.0
    evaporation_function: TimeFunction | None = None
    water_density: float = 1000.0

    def problems(self) -> list[str]:
        out = []
        numbers = ("air", "wind", "albedo", "emissivity_soil", "emissivity_air", "air_capacity",
                   "reference_height", "displacement", "roughness_heat", "roughness_momentum",
                   "solar", "latitude", "day", "sunshine", "a_s", "b_s", "evaporation",
                   "water_density")
        bad = [n for n in numbers if not math.isfinite(float(getattr(self, n)))]
        if bad:
            return [f"the climate: {', '.join(bad)} not finite numbers"]
        for name in ("emissivity_soil", "emissivity_air"):
            if not 0.0 <= getattr(self, name) <= 1.0:
                out.append(f"the climate: the {name.replace('_', ' ')} is in [0, 1]")
        if self.air_capacity <= 0.0 or self.water_density <= 0.0:
            out.append("the climate: the heat capacity of the air and rho_w are positive")
        if self.roughness_heat <= 0.0 or self.roughness_momentum <= 0.0:
            out.append("the climate: the roughness lengths are positive")
        if self.displacement < 0.0 or self.reference_height <= self.displacement:
            out.append("the climate: the reference height is above the displacement, which is "
                       "not negative")
        if self.wind < 0.0 or self.evaporation < 0.0:
            out.append("the climate: the wind and the evaporation are not negative")
        if self.stability not in STABILITIES:
            out.append(f"the climate: the stability {self.stability!r} is not one of "
                       f"{STABILITIES}")
        if self.calculated and not (abs(self.latitude) <= 90.0 and 1.0 <= self.day <= 366.0):
            out.append("the climate: the latitude is in [-90, 90] and the day in [1, 366]")
        return out


def _at(value: float, function: TimeFunction | None, t: float) -> float:
    return value if function is None else value * function.value(t)


# ------------------------------------------------------------------ the FAO-56
def extraterrestrial(latitude: float, day: float) -> tuple[float, float]:
    """(Ra in MJ/m2/day, the sunset hour angle ws in rad) at a latitude
    (degrees) on day J (FAO-56, Eqs. 21-25). ws is bounded to [0, pi]: a
    polar night gives Ra = 0."""
    phi = math.radians(latitude)
    dr = 1.0 + 0.033 * math.cos(2.0 * math.pi * day / 365.0)
    delta = 0.409 * math.sin(2.0 * math.pi * day / 365.0 - 1.39)
    ws = math.acos(max(-1.0, min(1.0, -math.tan(phi) * math.tan(delta))))
    ra = 24.0 * 60.0 / math.pi * SOLAR_CONSTANT * dr * (
        ws * math.sin(phi) * math.sin(delta) + math.cos(phi) * math.cos(delta) * math.sin(ws))
    return max(ra, 0.0), ws


def daylight_hours(latitude: float, day: float) -> float:
    """N = 24 ws / pi (FAO-56, Eq. 34)."""
    return 24.0 * extraterrestrial(latitude, day)[1] / math.pi


def angstrom(latitude: float, day: float, fraction: float, a_s: float = 0.25,
             b_s: float = 0.50) -> float:
    """Rs = (as + bs n / N) Ra, MJ/m2/day (FAO-56, Eq. 35)."""
    return (a_s + b_s * fraction) * extraterrestrial(latitude, day)[0]


def solar(c: Climate, t: float) -> float:
    """S at t, W/m2: measured, or Angstrom's daily mean on day J0 + t / 86400
    (D17)."""
    if not c.calculated:
        return _at(c.solar, c.solar_function, t)
    day = c.day + t / SECONDS_PER_DAY
    day = (day - 1.0) % 365.0 + 1.0
    rs = angstrom(c.latitude, day, _at(c.sunshine, c.sunshine_function, t), c.a_s, c.b_s)
    return rs * 1.0e6 / SECONDS_PER_DAY


# ------------------------------------------------------------------ the balance
def neutral_resistance(c: Climate, wind: float) -> float:
    """raa (s/m; Saito and Šimůnek 2009, Eq. 30 with no correction); inf
    without wind."""
    if wind <= 0.0:
        return math.inf
    zr, d = c.reference_height, c.displacement
    return (math.log((zr - d + c.roughness_heat) / c.roughness_heat)
            * math.log((zr - d + c.roughness_momentum) / c.roughness_momentum)
            / (wind * VON_KARMAN ** 2))


def correction(c: Climate, air: float, surface: float, wind: float) -> float:
    """psi of Koivusalo et al. (2001) by the Richardson number (Saito and
    Šimůnek 2009, Eqs. 39-41); 1 when neutral or without wind."""
    if c.stability == "neutral" or wind <= 0.0:
        return 1.0
    ri = GRAVITY * (c.reference_height - c.displacement) * (air - surface) / (
        (air + KELVIN) * wind * wind)
    return 1.0 / (1.0 - 10.0 * ri) if ri < 0.0 else 1.0 + 10.0 * ri


def latent_heat(temperature: float) -> float:
    """Lw, J/kg (Saito, Šimůnek and Mohanty 2006, p. 786)."""
    return 2.501e6 - 2369.2 * temperature


def parts(c: Climate, t: float, surface: float) -> dict[str, float]:
    """Every term of G (W/m2, positive into the ground) at t with the surface
    at ``surface`` (C)."""
    air, wind = _at(c.air, c.air_function, t), _at(c.wind, c.wind_function, t)
    albedo = _at(c.albedo, c.albedo_function, t)
    ra = neutral_resistance(c, wind) * correction(c, air, surface, wind)
    evaporation = _at(c.evaporation, c.evaporation_function, t)
    return {"shortwave": (1.0 - albedo) * solar(c, t),
            "longwave": c.emissivity_soil * SIGMA * (c.emissivity_air * (air + KELVIN) ** 4
                                                     - (surface + KELVIN) ** 4),
            "sensible": 0.0 if math.isinf(ra) else -c.air_capacity * (surface - air) / ra,
            "latent": -c.water_density * latent_heat(surface) * evaporation}


def flux(c: Climate, t: float, surface: float) -> float:
    """G (W/m2) into the ground at t with the surface at ``surface``."""
    return sum(parts(c, t, surface).values())


def linear(c: Climate, t: float, mean: float) -> tuple[float, float]:
    """(h, q0) with G = q0 - h Ts, linear about ``mean`` and exact there (D20):
    h = es sigma Tbar_K^3 + Ca / ra(Tbar)."""
    air, wind = _at(c.air, c.air_function, t), _at(c.wind, c.wind_function, t)
    ra = neutral_resistance(c, wind) * correction(c, air, mean, wind)
    radiation = c.emissivity_soil * SIGMA * (mean + KELVIN) ** 3
    sensible = 0.0 if math.isinf(ra) else c.air_capacity / ra
    h = radiation + sensible
    p = parts(c, t, mean)
    q0 = p["shortwave"] + p["latent"] + c.emissivity_soil * SIGMA * c.emissivity_air * (
        air + KELVIN) ** 4 - radiation * KELVIN + sensible * air
    return h, q0
