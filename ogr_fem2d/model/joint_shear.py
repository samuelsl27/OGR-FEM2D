# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The direct shear test of a joint of the project (spec 042, D18): a joint
property, the normal stress it is first loaded to and the legs, turned into
the engine's (``engine/joint_shear.py``), run at a point, between two blocks
or both, and given back step by step.

The user's convention: sigma_n COMPRESSION POSITIVE; tau positive when the
upper block slides to +x; d_n positive when the joint OPENS, counted from the
joint with no stress; d_s the slide. In a leg the normal direction is
controlled by its stress (the constant normal load of the shear box) or by
d_n (constant volume), and every target is a total. The test is not kept in
the project (as that of a material, spec 022, D12).

Author: Samuel Sáez López
"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass

from ogr_core.units import Quantity as Q
from ogr_core.units.unit_system import get_system

import ogr_fem2d
from ..engine import joint_shear as js
from ..engine.laboratory import LabError
from . import model as md
from .laboratory import BOTH, ELEMENT, LEVELS, POINT

STRESS, OPENING = js.STRESS, js.OPENING
STATES = ("elastic", "slipping", "open")
#: the columns of a step, in order, and the quantity of those with units
COLUMNS = ("leg", "step", "sigma_n", "tau", "d_n", "d_s", "plastic_slip", "state", "residual")
QUANTITIES = {"sigma_n": Q.PRESSURE, "tau": Q.PRESSURE, "d_n": Q.LENGTH, "d_s": Q.LENGTH,
              "plastic_slip": Q.LENGTH}


@dataclass(frozen=True)
class ShearLeg:
    """``normal`` STRESS (kPa) or OPENING (m), its total and that of the
    slide (m), and its steps."""
    normal: str
    normal_value: float
    shear: float
    steps: int = 20


@dataclass(frozen=True)
class ShearTest:
    property: str
    sigma0: float
    legs: tuple[ShearLeg, ...]
    level: str = BOTH
    element: str = "T6"


@dataclass(frozen=True)
class ShearResult:
    test: ShearTest
    point: tuple[dict, ...] | None
    element: tuple[dict, ...] | None
    identity: float | None

    @property
    def good(self) -> bool:
        return self.identity is None or self.identity <= js.IDENTITY


def engine_test(t: ShearTest) -> js.Test:
    return js.Test(-t.sigma0, tuple(
        js.Leg((g.normal, -g.normal_value if g.normal == STRESS else g.normal_value), g.shear,
               g.steps) for g in t.legs))


def problems(m: md.Model, t: ShearTest) -> list[str]:
    out = []
    if m.joint_property(t.property) is None:
        out.append(f"the project has no joint property {t.property!r}")
    if t.level not in LEVELS:
        out.append(f"the level {t.level!r} is not one of {LEVELS}")
    if t.element not in js.ELEMENTS:
        out.append(f"the element {t.element!r} is not one of {tuple(js.ELEMENTS)}")
    return out + js.test_problems(engine_test(t))


def run(m: md.Model, t: ShearTest, variant=None) -> ShearResult:
    found = problems(m, t)
    if found:
        raise LabError("; ".join(found))
    law, et = md.joint_law(m.joint_property(t.property)), engine_test(t)
    point = js.point_test(law, et) if t.level in (POINT, BOTH) else None
    element = None
    if t.level in (ELEMENT, BOTH):
        element = js.element_test(law, et, t.element, **({} if variant is None
                                                         else {"variant": variant}))
    identity = None if point is None or element is None else js.compare(point, element)
    return ShearResult(t, None if point is None else tuple(rows(point)),
                       None if element is None else tuple(rows(element)), identity)


def rows(steps) -> list[dict]:
    return [{"leg": s.leg + 1, "step": s.step, "sigma_n": -s.sigma + 0.0, "tau": s.tau,
             "d_n": s.d_n, "d_s": s.d_s, "plastic_slip": s.plastic_slip,
             "state": STATES[s.mode], "residual": s.marked} for s in steps]


def to_csv(result: ShearResult, units: str = md.DEFAULT_UNITS) -> str:
    """The steps as a CSV table in the units of the model, with comment
    lines that say what it is."""
    system, t = get_system(units), result.test
    pressure, length = system.label_for(Q.PRESSURE), system.label_for(Q.LENGTH)
    buf = io.StringIO()
    buf.write(f"# OGR FEM2D {ogr_fem2d.__version__}: direct shear of a joint (spec 042)\n")
    buf.write(f"# joint property: {t.property}; first loaded to "
              f"{system.to_user(t.sigma0, Q.PRESSURE)!r} {pressure}\n")
    buf.write(f"# sigma_n and tau in {pressure}, sigma_n compression positive; d_n (positive "
              f"opening), d_s and plastic_slip in {length}\n")
    if result.identity is not None:
        buf.write(f"# point and specimen: largest relative difference {result.identity!r} "
                  f"({'good' if result.good else 'NOT GOOD'}, limit {js.IDENTITY!r})\n")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(("level",) + COLUMNS)
    for level, steps in ((POINT, result.point), (ELEMENT, result.element)):
        for r in steps or ():
            w.writerow((level,) + tuple(
                repr(float(system.to_user(r[c], QUANTITIES[c]))) if c in QUANTITIES else r[c]
                for c in COLUMNS))
    return buf.getvalue()
