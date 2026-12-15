# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.101 (spec 023, part D) — case 065 (VER-STR-13): the drained triaxial
tests of modified Cam-Clay against the closed form of Potts and Zdravkovic
(1999), App. VII.2 (validacion/casos/065-triaxiales-cam-clay-modificado).

* **the values**: the nine runs (examples 1 and 2 with G and with nu
  constant, under load and under displacement control; example 3 with nu
  constant under displacement control), with the substeps per row its study
  fixed (16, comprobaciones/estudio_065.txt), every row within the tolerance
  written before measuring (1 % in q, eps_a and eps_v); with half of them
  the worst one no longer meets it (the steps are fixed as a mesh, rule 9);
* **the two levels** (022, D15): the specimen of Q8 (the card's element)
  gives the point's rows to 1e-8 in a run under load control and in the one
  with the peak and the softening, with one step per row (the specimen is one
  stage per step; the study did the nine with 16);
* **the comparison** with the manual's analytical columns (D4): the reference
  with one substep per row and v as the law updates it reproduces them to
  0.5 % in eps_a and 0.7 % of the largest eps_v.
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import _cam_clay_023 as cc
import _case_065 as case
from ogr_fem2d.engine import laboratory as lab


class TestCase065:

    @registro.caso("065-triaxiales-cam-clay-modificado")
    def test_the_nine_runs(self):
        n = case.CASE["modelo"]["malla"]["subescalones_por_fila"]
        tol = case.CASE["tolerancia_relativa"]
        assert n == 16
        worst_half = 0.0
        for v, control in case.runs():
            got, ref, _ = case.run(v, control, n)
            assert max(case.errors(got, ref)) <= tol, (v["nombre"], control, case.errors(got, ref))
            got, ref, _ = case.run(v, control, n // 2)
            worst_half = max(worst_half, *case.errors(got, ref))
        assert worst_half > tol, worst_half

    @registro.caso("065-triaxiales-cam-clay-modificado")
    def test_the_point_and_the_specimen(self):
        for name, control in (("ejemplo 2, G constante", "carga"),
                              ("ejemplo 3, nu constante", "desplazamiento")):
            v = next(x for x in case.CASE["variantes"] if x["nombre"] == name)
            _g, _r, point = case.run(v, control, 1)
            _g, _r, element = case.run(v, control, 1, "Q8")
            assert lab.compare(point, element) < 1e-8, (name, control)

    def test_the_manual_s_analytical_columns(self):
        for v in case.CASE["variantes"]:
            an = v["manual_AN"]
            s = case.soil(v)
            rows = cc.drained_rows(s, v["p0"], v["pc0"])
            assert max(abs(a - b) for a, b in zip(rows, an["q"])) < 0.006
            ref = cc.drained(s, v["p0"], v["pc0"], rows, 1)
            big = max(abs(x) for x in an["eps_v"])
            assert max(abs(r[1] - a) / a for r, a in zip(ref[1:], an["eps_a"][1:])) < 0.005
            assert max(abs(r[2] - a) / big for r, a in zip(ref[1:], an["eps_v"][1:])) < 0.007
