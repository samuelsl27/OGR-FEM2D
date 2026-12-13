# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Case 066 (spec 024, D15) run by the bench, for its test and its study (not a
test file: the runner only collects test_*.py). The values, those of
validacion/casos/066-triaxiales-endurecimiento-ablandamiento/esperado.json.

``run(v, n, element=None)``: the test of variant ``v`` in 30 legs of the
bench in displacement control, ``n`` steps each, at the point (or in the
specimen of ``element``); the reference of tests/_strain_hardening_024.py
at the same axial strains; returns (rows got, rows of the reference, the
bench's steps), each row (q, eps_a, eps_v or p'), compression positive.
``errors(got, ref)``: the largest error of q and of the third column in the
rows, relative to the largest absolute value of each in the test.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path

import _strain_hardening_024 as sh
from ogr_fem2d.engine import laboratory as lab
from ogr_fem2d.engine.reference.strain_hardening import StrainHardening

CASE = json.loads((Path(__file__).resolve().parent.parent / "validacion" / "casos"
                   / "066-triaxiales-endurecimiento-ablandamiento" / "esperado.json")
                  .read_text("utf-8"))
ROWS = 30


def soil(v) -> sh.Soil:
    m = v["material"]
    if m["ley"] == "tabla":
        return sh.Soil(m["E"], m["nu"], psi=m["psi"], table=tuple(tuple(r) for r in m["tabla"]))
    return sh.Soil(m["E"], m["nu"], m["phi"], m["psi"], m["c"], m["eps_f"], m["eps_c"])


def law(v) -> StrainHardening:
    m = v["material"]
    r = math.radians
    if m["ley"] == "tabla":
        return StrainHardening.tabulated(m["E"], m["nu"], r(m["psi"]),
                                         [(k, r(f), c) for k, f, c in m["tabla"]])
    return StrainHardening(m["E"], m["nu"], r(m["phi"]), r(m["psi"]), m["c"], m["eps_f"],
                           m["eps_c"] or 0.0)


def targets(v) -> list[float]:
    return [v["eps_max"] * i / ROWS for i in range(1, ROWS + 1)]


@lru_cache(maxsize=None)
def reference(name: str):
    v = next(x for x in CASE["variantes"] if x["nombre"] == name)
    s, eps = soil(v), targets(v)
    if v["ensayo"] == "volumen_constante":
        rows = sh.undrained(s, v["p0"], eps)
    else:
        rows = sh.drained(s, v["p0"], eps, plane=v["ensayo"] == "biaxial")
    return [(r[0], r[1], r[2]) for r in rows]


def test_of(v, n: int) -> lab.Test:
    p0, eps = v["p0"], targets(v)
    if v["ensayo"] == "volumen_constante":
        legs = tuple(lab.Leg((lab.STRAIN, e / 2.0), (lab.STRAIN, -e), n) for e in eps)
        return lab.Test("axisymmetric", -p0, legs)
    legs = tuple(lab.Leg((lab.STRESS, -p0), (lab.STRAIN, -e), n) for e in eps)
    return lab.Test("plane_strain" if v["ensayo"] == "biaxial" else "axisymmetric", -p0, legs)


def run(v, n: int, element: str | None = None):
    t = test_of(v, n)
    steps = (lab.point_test(law(v), t) if element is None
             else lab.element_test(law(v), t, element))
    ends = [s for s in steps[1:] if s.step == n]
    if v["ensayo"] == "volumen_constante":
        third = [-(s.stress[0] + s.stress[1] + s.stress[2]) / 3.0 for s in ends]
    else:
        third = [-(s.strain[0] + s.strain[1] + s.strain[2]) for s in ends]
    got = [(abs(s.stress[0] - s.stress[1]), -s.strain[1], t3) for s, t3 in zip(ends, third)]
    return got, reference(v["nombre"]), steps


def errors(got, ref) -> tuple[float, float]:
    big_q = max(abs(r[0]) for r in ref)
    big_t = max(abs(r[2]) for r in ref)
    return (max(abs(g[0] - r[0]) for g, r in zip(got, ref)) / big_q,
            max(abs(g[2] - r[2]) for g, r in zip(got, ref)) / big_t)
