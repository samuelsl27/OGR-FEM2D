# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Case 065 (VER-STR-13; spec 023, D15) run by the bench, for its test and its
study (not a test file: the runner only collects test_*.py). The values,
those of validacion/casos/065-triaxiales-cam-clay-modificado/esperado.json.

``run(v, control, n, element=None)``: the drained triaxial of variant ``v``
(one of the case's) under ``control`` ("carga" or "desplazamiento"), one
leg of the bench per row of the source with ``n`` steps, at the point (or in
the specimen of ``element``); the reference of tests/_cam_clay_023.py with
the case's substeps per row; returns (rows got, rows of the reference, the
bench's steps), each row (q, eps_a, eps_v), compression positive.
``errors(got, ref)``: the largest relative error of q, eps_a and eps_v in
the rows (eps_v relative to its largest absolute value in the test).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import _cam_clay_023 as cc
from ogr_fem2d.engine import laboratory as lab
from ogr_fem2d.engine.reference.cam_clay import ModifiedCamClay

CASE = json.loads((Path(__file__).resolve().parent.parent / "validacion" / "casos"
                   / "065-triaxiales-cam-clay-modificado" / "esperado.json").read_text("utf-8"))


def soil(v) -> cc.Soil:
    m = CASE["material_comun"]
    return cc.Soil(m["M"], m["lambda"], m["kappa"], m["N"], v.get("G"), v.get("nu"), m["p_ref"])


def law(v) -> ModifiedCamClay:
    m = CASE["material_comun"]
    nu = v.get("nu") is not None
    return ModifiedCamClay(m["M"], m["lambda"], m["kappa"], m["N"], m["p_ref"],
                           v["nu"] if nu else v["G"], nu, v["pc0"] / v["p0"], 0.0)


@lru_cache(maxsize=None)
def _reference(name: str):
    v = next(x for x in CASE["variantes"] if x["nombre"] == name)
    s = soil(v)
    rows = cc.drained_rows(s, v["p0"], v["pc0"])
    ref = cc.drained(s, v["p0"], v["pc0"], rows, CASE["referencia"]["subescalones_por_fila"])
    return rows, [(r[0], r[1], r[2]) for r in ref]


def run(v, control: str, n: int, element: str | None = None):
    rows, ref = _reference(v["nombre"])
    p0 = v["p0"]
    legs = tuple(lab.Leg((lab.STRESS, -p0),
                         (lab.STRESS, -(p0 + rows[i])) if control == "carga"
                         else (lab.STRAIN, -ref[i][1]), n) for i in range(1, len(rows)))
    t = lab.Test("axisymmetric", -p0, legs)
    steps = (lab.point_test(law(v), t) if element is None
             else lab.element_test(law(v), t, element))
    ends = [steps[0]] + [s for s in steps[1:] if s.step == n]
    got = [(abs(s.stress[0] - s.stress[1]), -s.strain[1], -(2.0 * s.strain[0] + s.strain[1]))
           for s in ends]
    return got, ref, steps


def errors(got, ref) -> tuple[float, float, float]:
    big = max(abs(r[2]) for r in ref)
    return (max(abs(g[0] - r[0]) / max(abs(r[0]), 1.0) for g, r in zip(got[1:], ref[1:])),
            max(abs(g[1] - r[1]) / abs(r[1]) for g, r in zip(got[1:], ref[1:])),
            max(abs(g[2] - r[2]) / big for g, r in zip(got[1:], ref[1:])))


def runs():
    """(variant, control) of the nine runs of the case."""
    return [(v, c) for v in CASE["variantes"] for c in v["controles"]]
