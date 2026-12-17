# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Case 068 (spec 026, D17): the tests of Hardening Soil at the bench against
the closed forms of its sources (tests/_hardening_soil_026.py); not a test
file (the runner only collects test_*.py). The test of the suite and the
study of the case (spec/completed/026-hardening-soil-y-suelos-blandos/
comprobaciones/estudio_068.py) share it.

``esperado.json`` gives every variant: its law (compression positive, kPa,
degrees, with its internal parameters), the OCR, the analysis and the levels
it is run at. Each variant is run at a level ("punto", "probeta T6",
"probeta Q8") and gives the worst error against its reference, relative to
the largest strain of the variant (and, at the failure, relative to q_f);
"E" gives instead the difference of the level and the point (the bench's
identity).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import _hardening_soil_026 as ref
from ogr_fem2d.engine import laboratory as lab
from ogr_fem2d.engine import model as m
from ogr_fem2d.engine.reference.hardening_soil import HardeningSoil

ROOT = Path(__file__).resolve().parents[1]
CASE = json.loads((ROOT / "validacion" / "casos" / "068-ensayos-hardening-soil"
                   / "esperado.json").read_text("utf-8"))
TOLERANCE = CASE["tolerancia_relativa"]
SPECIMEN = CASE["tolerancia_probeta"]
R = math.radians


def soil(v) -> ref.Soil:
    return ref.Soil(**v["ley"])


def law_of(v) -> HardeningSoil:
    s = soil(v)
    return HardeningSoil(s.e_ur_ref, s.nu, s.m, s.p_ref, s.c, R(s.phi), R(s.psi), s.rf, 0.0,
                         s.e_i_ref, s.alpha, s.ks_kc, v["ocr"], s.s_min)


def _test(v) -> lab.Test:
    """The test of a variant, from its name (the ``ensayo`` of the case)."""
    key = v["nombre"].split(",")[0]
    s3 = v.get("sigma3", 100.0)
    s = soil(v)
    if key == "A1":
        return lab.Test(m.AXISYMMETRIC, -s3, (lab.Leg((lab.STRESS, -s3), (lab.STRAIN, -0.15), 150),))
    if key == "A2":
        return lab.Test(m.AXISYMMETRIC, -s3, (lab.Leg((lab.STRESS, -s3), (lab.STRAIN, -0.15), 150),))
    if key == "A3":
        qf = s.q_f(s3)
        return lab.Test(m.AXISYMMETRIC, -s3, (
            lab.Leg((lab.STRESS, -s3), (lab.STRESS, -s3 - 0.8 * qf), 40),
            lab.Leg((lab.STRESS, -s3), (lab.STRESS, -s3 - 0.4 * qf), 10),
            lab.Leg((lab.STRESS, -s3), (lab.STRESS, -s3 - 0.9 * qf), 20)))
    if key == "B":
        return lab.Test(m.PLANE_STRAIN, -s3, (lab.Leg((lab.STRESS, -s3), (lab.STRAIN, -0.2), 100),))
    if key == "C":
        qf = s.q_f(s3)
        return lab.Test(m.AXISYMMETRIC, -s3,
                        (lab.Leg((lab.STRESS, -s3), (lab.STRESS, -s3 - 0.95 * qf), 50),))
    if key == "D1":
        return lab.Test(m.AXISYMMETRIC, -100.0, (lab.Leg((lab.STRESS, -400.0),
                                                         (lab.STRESS, -400.0), 10),))
    if key == "D2":
        return lab.Test(m.AXISYMMETRIC, -100.0, (lab.Leg((lab.STRESS, -400.0),
                                                         (lab.STRESS, -400.0), 30),))
    if key == "E":
        return lab.Test(m.AXISYMMETRIC, -s3, (lab.Leg((lab.STRESS, -s3), (lab.STRAIN, -0.12), 60),))
    raise KeyError(key)


def run(v, level: str):
    law, t = law_of(v), _test(v)
    if level == "punto":
        return lab.point_test(law, t)
    return lab.element_test(law, t, level.split()[-1])


def error(v, steps) -> float:
    """The worst error of a variant against its reference (the module's
    notes)."""
    key = v["nombre"].split(",")[0]
    s, s3 = soil(v), v.get("sigma3", 100.0)
    out = steps[1:]
    q = [st.stress[0] - st.stress[1] for st in out]
    e1 = [-st.strain[1] for st in out]
    ev = [-(2.0 * st.strain[0] + st.strain[1]) if v["analisis"] == "axisimetria"
          else -(st.strain[0] + st.strain[1]) for st in out]
    worst = 0.0
    if key in ("A1", "A2", "B"):
        qf = s.q_f(s3)
        f = ref.hyperbola if key != "B" else ref.biaxial
        scale = max(e1)
        for qq, ee in zip(q, e1):
            if qq < qf * (1.0 - 1e-9):
                worst = max(worst, abs(ee - f(s, s3, qq)) / scale)
        worst = max(worst, abs(q[-1] - qf) / qf)
    elif key == "A3":
        qf = s.q_f(s3)
        top, back, end = out[39], out[49], out[-1]
        scale = -end.strain[1]
        worst = max(abs(-top.strain[1] - ref.hyperbola(s, s3, 0.8 * qf)),
                    abs((back.strain[1] - top.strain[1]) - 0.4 * qf / s.e_ur(s3)),
                    abs(-end.strain[1] - ref.hyperbola(s, s3, 0.9 * qf))) / scale
    elif key == "C":
        qf = s.q_f(s3)
        want = ref.rowe_steps(s, s3, [0.95 * qf * i / 50 for i in range(1, 51)])
        scale = max(e1)
        for ee, vv, (w1, wv) in zip(e1, ev, want):
            worst = max(worst, abs(ee - w1) / scale, abs(vv - wv) / scale)
    elif key in ("D1", "D2"):
        n = 10 if key == "D1" else 30
        want = ref.isotropic_steps(s, [100.0 + 300.0 * i / n for i in range(n + 1)])
        for vv, w in zip(ev, want):
            worst = max(worst, abs(vv - w) / want[-1])
    else:
        raise KeyError(key)
    return worst
