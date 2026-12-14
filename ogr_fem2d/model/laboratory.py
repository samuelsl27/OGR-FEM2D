# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The laboratory test of the user (spec 022, D12-D16): a material of the
project, the analysis, the initial isotropic stress and the legs, in kPa
with the user's convention (COMPRESSION POSITIVE, SHORTENING POSITIVE),
turned into the engine's test (``engine/laboratory.py``) in the single
place of the signs (``conventions.engine_lab``), run at a point, in the
specimen or both, and given back as the quantities of each step.

The test is not kept in the project (D12): it is defined, run and
exported. Its legs are TOTALS (rule 10), each direction controlled by its
stress or by its strain; the named tests fill them (``preset``):

* ``triaxial_compression``: the lateral stress kept at sigma0, the axial
  strain to its target (shortening positive);
* ``triaxial_extension``: the same with the axial strain negative (a
  lengthening);
* ``constant_volume``: both strains, eps_lateral = -eps_axial / 2 in
  axisymmetry (eps_r = eps_theta) and -eps_axial in plane strain, so that
  eps_v = 0;
* ``oedometer``: no lateral strain, the axial stress to its target;
* ``uniaxial``: the lateral stress to nought, the axial strain to its
  target;
* ``pq`` (axisymmetry): both stresses from (p, q), sigma_axial = p + 2q/3
  and sigma_lateral = p - q/3, the triaxial's p = (sigma_a + 2 sigma_r)/3 and
  q = sigma_a - sigma_r.

The quantities of each step (D16), the user's convention:

* the stresses and strains of the two directions and of the third (sigma_z
  and eps_z = 0 in plane strain; sigma_theta = sigma_r and eps_theta = eps_r
  in axisymmetry);
* p = (s1 + s2 + s3) / 3 (Jaeger, Cook and Zimmerman 2007, Eq. 2.153);
* q = sqrt(3 J2) (de Souza Neto, Perić and Owen 2008, Eq. 6.111);
* the deviator sigma_axial - sigma_lateral, with its sign (JCZ, ch. 6, p. 151:
  sigma_1 - sigma_3 of the triaxial test);
* eps_v = e1 + e2 + e3 (JCZ, Eq. 2.231);
* eps_q = sqrt(2/3 e:e), e the deviator of the strain (the form of the von
  Mises equivalent strain of de Souza Neto et al. 2008, Eq. 6.167, of the
  total strain): 2/3 |eps_a - eps_r| in the triaxial;
* sigma_1 / sigma_3, the greatest over the least of the three normal
  stresses, none where the least is not a compression.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import csv
import io
import math
from dataclasses import dataclass

from ogr_core.units import Quantity as Q
from ogr_core.units.unit_system import get_system

import ogr_fem2d
from ..engine import laboratory as lab
from . import conventions
from . import model as md

STRESS, STRAIN = lab.STRESS, lab.STRAIN
POINT, ELEMENT, BOTH = "point", "element", "both"
LEVELS = (POINT, ELEMENT, BOTH)
PRESETS = ("triaxial_compression", "triaxial_extension", "constant_volume", "oedometer",
           "uniaxial", "pq")
#: the columns of a step, in order, and the kind of each (a stress or not)
COLUMNS = ("leg", "step", "sigma_lateral", "sigma_axial", "sigma_out", "eps_lateral",
           "eps_axial", "eps_out", "p", "q", "deviator", "eps_v", "eps_q", "sigma1_over_sigma3",
           "gamma")
STRESS_COLUMNS = ("sigma_lateral", "sigma_axial", "sigma_out", "p", "q", "deviator")


@dataclass(frozen=True)
class LabLeg:
    """A leg, the user's convention: each direction's control and TOTAL
    target (kPa or a strain), and its steps."""
    lateral: str
    lateral_value: float
    axial: str
    axial_value: float
    steps: int = 10


@dataclass(frozen=True)
class LabTest:
    material: str
    analysis: str = md.AXISYMMETRIC
    sigma0: float = 100.0
    legs: tuple[LabLeg, ...] = ()
    level: str = BOTH
    element: str = "T6"
    #: the shear of the test (spec 025, D17): held (gamma = 0) or free (tau =
    #: 0, plane strain, the lateral direction by stress)
    shear: str = lab.HELD


@dataclass(frozen=True)
class LabResult:
    """The steps of each level run (user's convention, the rows of
    ``rows``), the identity of the two levels (None with one) and whether
    the bench is good (D15)."""
    test: LabTest
    point: tuple[dict, ...] | None
    element: tuple[dict, ...] | None
    identity: float | None

    @property
    def good(self) -> bool:
        return self.identity is None or self.identity <= lab.IDENTITY


def preset(name: str, analysis: str, sigma0: float, target: float,
           steps: int = 10) -> LabLeg:
    """The leg of a named test (see the module), from the state sigma0, to
    ``target``: the axial strain, or the axial stress (oedometer), or q
    (pq, at p = sigma0)."""
    axi = analysis == md.AXISYMMETRIC
    if name == "triaxial_compression":
        return LabLeg(STRESS, sigma0, STRAIN, abs(target), steps)
    if name == "triaxial_extension":
        return LabLeg(STRESS, sigma0, STRAIN, -abs(target), steps)
    if name == "constant_volume":
        return LabLeg(STRAIN, -target / 2.0 if axi else -target, STRAIN, target, steps)
    if name == "oedometer":
        return LabLeg(STRAIN, 0.0, STRESS, target, steps)
    if name == "uniaxial":
        return LabLeg(STRESS, 0.0, STRAIN, target, steps)
    if name == "pq":
        if not axi:
            raise lab.LabError("the p-q path is the triaxial's: axisymmetry")
        return LabLeg(STRESS, sigma0 - target / 3.0, STRESS, sigma0 + 2.0 * target / 3.0, steps)
    raise lab.LabError(f"no test {name!r}; the named ones are {PRESETS}")


def problems(m: md.Model, t: LabTest) -> list[str]:
    """What keeps the test from running, said before it runs."""
    out = []
    if not any(x.id == t.material for x in m.materials):
        out.append(f"the project has no material {t.material!r}")
    if t.level not in LEVELS:
        out.append(f"the level {t.level!r} is not one of {LEVELS}")
    if t.element not in lab.ELEMENTS:
        out.append(f"the element {t.element!r} is not one of {tuple(lab.ELEMENTS)}")
    return out + lab.test_problems(engine_test(t))


def engine_test(t: LabTest) -> lab.Test:
    """The engine's test: the signs turned in conventions' single place."""
    e = conventions.engine_lab
    return lab.Test(t.analysis, e(t.sigma0), tuple(
        lab.Leg((g.lateral, e(g.lateral_value)), (g.axial, e(g.axial_value)), g.steps)
        for g in t.legs), t.shear)


def run(m: md.Model, t: LabTest, variant=None) -> LabResult:
    """The test on the project's material at the level asked."""
    found = problems(m, t)
    if found:
        raise lab.LabError("; ".join(found))
    from . import translate
    mat = next(x for x in m.materials if x.id == t.material)
    law = translate.engine_law(mat, m)
    et = engine_test(t)
    point = element = None
    if t.level in (POINT, BOTH):
        point = lab.point_test(law, et)
    if t.level in (ELEMENT, BOTH):
        kw = {} if variant is None else {"variant": variant}
        element = lab.element_test(law, et, t.element, **kw)
    identity = lab.compare(point, element) if point is not None and element is not None else None
    return LabResult(t, None if point is None else tuple(rows(point, t.analysis)),
                     None if element is None else tuple(rows(element, t.analysis)), identity)


def rows(steps, analysis: str) -> list[dict]:
    """The quantities of every step (see the module), the user's convention."""
    out = []
    for st in steps:
        s = conventions.user_stress(st.stress).tolist()
        e = conventions.user_strain(st.strain).tolist()
        p = (s[0] + s[1] + s[2]) / 3.0
        j2 = ((s[0] - s[1]) ** 2 + (s[1] - s[2]) ** 2 + (s[2] - s[0]) ** 2) / 6.0 + s[3] ** 2
        ev = e[0] + e[1] + e[2]
        dev = [x - ev / 3.0 for x in e[:3]]
        eq = math.sqrt(2.0 / 3.0 * (sum(x * x for x in dev) + 0.5 * e[3] ** 2))
        big, small = max(s[:3]), min(s[:3])
        out.append({"leg": st.leg + 1, "step": st.step,
                    "sigma_lateral": s[0], "sigma_axial": s[1], "sigma_out": s[2],
                    "eps_lateral": e[0], "eps_axial": e[1], "eps_out": e[2],
                    "p": p, "q": math.sqrt(3.0 * j2), "deviator": s[1] - s[0],
                    "eps_v": ev, "eps_q": eq,
                    "sigma1_over_sigma3": big / small if small > 0.0 else None,
                    "gamma": e[3]})
    return out


def to_csv(result: LabResult, units: str = md.DEFAULT_UNITS) -> str:
    """The steps as a CSV table (UTF-8, a point as the decimal mark), the
    stresses in the units of the model's system, with comment lines that
    say what it is; a column ``level`` (point or element) first."""
    system = get_system(units)
    pressure = system.label_for(Q.PRESSURE)
    buf = io.StringIO()
    t = result.test
    buf.write(f"# OGR FEM2D {ogr_fem2d.__version__}: laboratory test (spec 022)\n")
    buf.write(f"# material: {t.material}; analysis: {t.analysis}; sigma0: "
              f"{system.to_user(t.sigma0, Q.PRESSURE)!r} {pressure}\n")
    buf.write(f"# stresses in {pressure}, compression positive; strains shortening positive\n")
    if result.identity is not None:
        buf.write(f"# point and element: largest relative difference {result.identity!r} "
                  f"({'good' if result.good else 'NOT GOOD'}, limit {lab.IDENTITY!r})\n")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(("level",) + COLUMNS)
    for level, steps in ((POINT, result.point), (ELEMENT, result.element)):
        for r in steps or ():
            w.writerow((level,) + tuple(_cell(name, r[name], system) for name in COLUMNS))
    return buf.getvalue()


def _cell(name, value, system) -> str:
    if value is None:
        return ""
    if name in ("leg", "step"):
        return str(value)
    if name in STRESS_COLUMNS:
        return repr(float(system.to_user(value, Q.PRESSURE)))
    return repr(float(value))
