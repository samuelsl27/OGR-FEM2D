# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The lengths the window shows and reads, in the model's unit system (spec
006, T23; spec 004, D5).

The model keeps its values in m, kN, kPa and kN/m³ whatever system it shows;
the system changes only what is shown and how what is typed is read. This
is the one place of the window where a value crosses between the two: the
cursor's coordinates, a typed point, the table of coordinates, the grid's
spacing and the fields of every dialog go through it, so that choosing feet shows feet and a point
typed in feet lands where it says.

Author: Samuel Sáez López
"""
from __future__ import annotations

from ogr_core.units import Quantity as Q
from ogr_core.units.unit_system import UnitSystem, get_system

from ogr_ui.i18n import tr

from ..model import model as md


def system(m: md.Model | None):
    return get_system(md.DEFAULT_UNITS if m is None else m.units)


def length_factor(m: md.Model | None) -> float:
    """The units shown in one metre (3.28… in feet)."""
    return system(m).to_user(1.0, Q.LENGTH)


def length_label(m: md.Model | None) -> str:
    return system(m).label_for(Q.LENGTH)


def label(m: md.Model | None, q: Q) -> str:
    return system(m).label_for(q)


def to_user_value(m: md.Model | None, value: float, q: Q) -> float:
    """A value kept in SI (m, kN, kPa, kN/m³), in the units shown."""
    return system(m).to_user(value, q)


def from_user_value(m: md.Model | None, value: float, q: Q) -> float:
    """A value in the units shown, in SI."""
    return system(m).from_user(value, q)


def to_user(m: md.Model | None, p) -> tuple[float, float]:
    """A point in metres, in the units shown."""
    s = system(m)
    return s.to_user(p[0], Q.LENGTH), s.to_user(p[1], Q.LENGTH)


def from_user(m: md.Model | None, p) -> tuple[float, float]:
    """A point in the units shown, in metres."""
    s = system(m)
    return s.from_user(p[0], Q.LENGTH), s.from_user(p[1], Q.LENGTH)


# ------------------------------------------------------------ time and permeability (spec 037, D19)
def time_unit(m: md.Model | None) -> str:
    return "s" if m is None else m.time_unit


def time_label(m: md.Model | None) -> str:
    return time_unit(m)


def time_to_user(m: md.Model | None, seconds: float | None) -> float | None:
    """A time kept in seconds, in the unit of time shown."""
    return None if seconds is None else seconds / md.TIME_UNITS[time_unit(m)]


def time_from_user(m: md.Model | None, value: float | None) -> float | None:
    """A time in the unit shown, in seconds."""
    return None if value is None else value * md.TIME_UNITS[time_unit(m)]


def permeability_unit(m: md.Model | None) -> str:
    return "m/s" if m is None else m.permeability_unit


def permeability_label(m: md.Model | None) -> str:
    return permeability_unit(m)


def shown(value: float | None) -> str:
    """A value converted to a unit shown, as a cell or a box writes it: 12
    significant figures, so that 1e-6 m/s is 0.0001 cm/s and not
    9.999999999999999e-05 (the product of two floats)."""
    return "" if value is None else format(value, ".12g")


def permeability_factor(m: md.Model | None) -> float:
    """The units of permeability shown in one m/s."""
    return 1.0 / md.PERMEABILITY_UNITS[permeability_unit(m)]


# ------------------------------------------------------------ magnitudes of several parts (spec 040, D4)
#: the magnitudes the core has no quantity for, or has under another name, as the
#: product of the units of their parts: the factor (units shown in one kept) and the
#: label, from the system of the model
def measure(m: md.Model | None, key: str) -> tuple[float, str]:
    """(units shown in one unit kept, their label) of the magnitude ``key``:

    ``length``, ``pressure``, ``force``, ``unit_weight``; ``per_length`` (the
    alpha of van Genuchten), ``per_pressure`` (mv); ``pressure_rate``, a
    pressure per length (a variation with depth, the stiffness of a joint);
    ``force_rate``, a force per length (N, a spring), and ``moment_rate``, a
    moment per length; ``flow``, of the whole
    ring in axisymmetry and per length out of the plane otherwise (``fl.ring``);
    ``speed``, ``acceleration``; ``area_rate`` and ``inertia_rate``, an area and
    an inertia per length out of the plane; ``permeability``, in the unit of the project for it (spec 037, D19),
    which the infiltration takes too. The time is in seconds."""
    s = system(m)
    length, pressure = s.to_user(1.0, Q.LENGTH), s.to_user(1.0, Q.PRESSURE)
    ll, lp = s.label_for(Q.LENGTH), s.label_for(Q.PRESSURE)
    if key == "flow":
        whole, lw = s.to_user(1.0, Q.FLOW_RATE), s.label_for(Q.FLOW_RATE)
        if m is not None and m.analysis == md.AXISYMMETRIC:
            return whole, lw + " " + tr("(whole ring)")
        return whole / length, f"{lw} " + tr("per %s") % ll
    return {
        "length": (length, ll), "pressure": (pressure, lp),
        "force": (s.to_user(1.0, Q.FORCE), s.label_for(Q.FORCE)),
        "unit_weight": (s.to_user(1.0, Q.UNIT_WEIGHT), s.label_for(Q.UNIT_WEIGHT)),
        "per_length": (1.0 / length, f"1/{ll}"),
        "per_pressure": (1.0 / pressure, f"1/{lp}" if "/" not in lp else f"1/({lp})"),
        "pressure_rate": (pressure / length, s.label_for(Q.JOINT_STIFFNESS)),
        "force_rate": (s.to_user(1.0, Q.STIFFNESS), s.label_for(Q.STIFFNESS)),
        "speed": (length, f"{ll}/s"), "acceleration": (length, f"{ll}/s²"),
        "moment_rate": (s.to_user(1.0, Q.HOOP_MOMENT), s.label_for(Q.HOOP_MOMENT)),
        "area_rate": (length, f"{ll}²/{ll}"), "inertia_rate": (length ** 3, f"{ll}⁴/{ll}"),
        "area": (length ** 2, s.label_for(Q.AREA)),
        **_dynamic(s, ll),
        "permeability": (permeability_factor(m), permeability_label(m)),
        "": (1.0, ""),
    }[key]


def _dynamic(s: UnitSystem, ll: str) -> dict:
    """The springs, the dampers and the masses of a vertex, per length out of
    the plane: a mass is a force per acceleration (t, kN s²/m, in metric kPa)."""
    force, lf = s.to_user(1.0, Q.FORCE), s.label_for(Q.FORCE)
    length = s.to_user(1.0, Q.LENGTH)
    per, rate = tr("per %s") % ll, force / length ** 2
    mass = "t" if lf == "kN" else f"{lf} s²/{ll}"
    return {"spring": (rate, f"{lf}/{ll} {per}"), "damper": (rate, f"{lf} s/{ll} {per}"),
            "mass": (rate, f"{mass} {per}")}


def titled(m: md.Model | None, text: str, key: str) -> str:
    """``text`` translated, with the unit of the magnitude ``key``."""
    unit = measure(m, key)[1]
    return f"{tr(text)} ({unit})" if unit else tr(text)


class Kept:
    """A value kept in SI that a cell or a text box shows (spec 040, D4): a text
    the user did not touch gives the value back as it was, not through the
    rounding of what is shown."""

    def __init__(self, value: float | None, factor: float = 1.0):
        self.si, self.factor = value, factor
        self.text = shown(None if value is None else value * factor)

    def read(self, text: str, empty: bool = True) -> float | None:
        """The value of ``text``, in SI; None when it is empty (ValueError when
        it may not be, or is not a number)."""
        text = text.strip()
        if text == self.text:
            if self.si is None and not empty:
                raise ValueError("empty")
            return self.si
        if not text:
            if empty:
                return None
            raise ValueError("empty")
        return float(text) / self.factor


# ------------------------------------------------------------ numbers shown (D12)
def number(value: float, spec: str = ".4g") -> str:
    """``value`` written with ``spec``: the decimal mark is always a point, in
    every language (D12 as the owner modified it on 2026-11-28: a comma
    lends itself to confusion and to errors), whatever the machine's
    locale."""
    return format(value, spec)
