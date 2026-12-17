# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Case 067 (spec 025, D18): the biaxial tests of a jointed rock at the bench,
with the free shear, against the plane of weakness in closed form; not a
test file (the runner only collects test_*.py). The test of the suite and
the study of the case (spec/completed/025-roca-diaclasada/comprobaciones/
estudio_067.py) share it.

``esperado.json`` gives every variant: its matrix, its families, sigma_3
(compression positive) and the levels it is run at; ``sigma1`` the
reference (tests/_jointed_rock_025.strength, written before measuring), and
in the variants with a residual ``sigma1_residual``. A variant is one leg of
30 steps of the axial strain up to three times the elastic strain of the
failure of the reference (six with a residual), sigma_3 held, tau = 0 with
gamma free; its plateau, sigma_1 of the last step.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from ogr_fem2d.engine import laboratory as lab
from ogr_fem2d.engine.reference import joint as jt
from ogr_fem2d.engine.reference import jointed_rock as jr
from ogr_fem2d.engine.reference.hoek_brown import HoekBrown
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb

ROOT = Path(__file__).resolve().parents[1]
CASE = json.loads((ROOT / "validacion" / "casos" / "067-biaxiales-roca-diaclasada-plano-de-debilidad"
                   / "esperado.json").read_text("utf-8"))
TOLERANCE = CASE["tolerancia_relativa"]
STEPS = 30
R = math.radians


def matrix(v):
    m = v["matriz"]
    if m["ley"] == "mohr_coulomb":
        return MohrCoulomb(m["E"], m["nu"], m["c"], R(m["phi"]), R(m["psi"]))
    return HoekBrown(m["E"], m["nu"], m["sigma_ci"], m["mb"], m["s"], m["a"], m["mg"])


def family(f) -> jr.Family:
    if f["criterio"] == "mohr_coulomb":
        res = f.get("residual")
        rest = (() if res is None
                else (res["c"], R(res["phi"]), res["sigma_t"]))
        law = jt.JointLaw(1e8, 1e7, jt.MOHR_COULOMB, f["c"], R(f["phi"]), R(f["psi"]),
                          f["sigma_t"], *rest)
    else:
        law = jt.JointLaw(1e8, 1e7, jt.BARTON_BANDIS, psi=R(f["psi"]), jrc=f["jrc"],
                          jcs=f["jcs"], phi_r=R(f["phi_r"]), max_angle=R(f["phi_max"]))
    return jr.Family(R(f["inclinacion"]), law)


def law_of(v) -> jr.JointedRock:
    return jr.JointedRock.of(matrix(v), [family(f) for f in v["familias"]])


def test_of(v) -> lab.Test:
    """The leg of the variant (the engine's convention, tension positive)."""
    m = v["matriz"]
    times = 6.0 if "sigma1_residual" in v else 3.0
    eps = times * (v["sigma1"] - v["sigma3"]) * (1.0 - m["nu"] ** 2) / m["E"]
    s3 = v["sigma3"]
    return lab.Test("plane_strain", -s3, (lab.Leg((lab.STRESS, -s3), (lab.STRAIN, -eps), STEPS),),
                    shear=lab.FREE)


def run(v, level: str, element: str = "T6") -> list:
    """sigma_1 of every step (compression positive), at the point or in the
    specimen."""
    law, t = law_of(v), test_of(v)
    out = lab.point_test(law, t) if level == "punto" else lab.element_test(law, t, element)
    return [-s.stress[1] for s in out[1:]]


def error(v, s1) -> float:
    """The relative error of the variant: of its plateau to sigma1 or, with a
    residual, of its plateau to sigma1_residual and of its greatest step
    above the peak (0 when below)."""
    if "sigma1_residual" in v:
        over = max(0.0, (max(s1) - v["sigma1"]) / v["sigma1"])
        return max(abs(s1[-1] - v["sigma1_residual"]) / v["sigma1_residual"], over)
    return abs(s1[-1] - v["sigma1"]) / v["sigma1"]


def governs(v) -> bool:
    """Whether the last step of the point yields by the mechanism of the
    reference: the matrix and no family where the rock governs, the family
    named where one does."""
    law, t = law_of(v), test_of(v)
    out = lab.point_test(law, t)
    a, b = out[-2], out[-1]
    step = (b.strain[0] - a.strain[0], b.strain[1] - a.strain[1], b.strain[3] - a.strain[3])
    u = law.integrate(a.stress, a.state, step)
    families = [k + 1 for k in range(law.count)
                if u.state[jr.FIRST + jr.FAMILY_STATE * k + 3]]
    if v["rige"] == "rock":
        return u.state[1] != 0 and not families
    return int(v["rige"].split()[-1]) in families
