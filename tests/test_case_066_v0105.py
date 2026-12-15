# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.105 (spec 024, part D) — case 066: the triaxial, biaxial and constant
volume tests of the hardening-softening law against the closed form of the
equations of Vermeer and de Borst (1984)
(validacion/casos/066-triaxiales-endurecimiento-ablandamiento).

* **the values**: the eight tests (the five triaxials of the source's Fig.
  7.3, the one with a table, the biaxial and the one at constant volume),
  with the steps per row its study fixed (32, comprobaciones/
  estudio_066.txt), every row within the tolerance written before measuring
  (1 % of the largest value of q and of eps_v, or p', in the test); with
  half of them the worst one no longer meets it (the steps are fixed as a
  mesh, rule 9);
* **the two levels** (022, D15): the specimen of Q8 gives the point's rows to
  1e-8 in the triaxial with the softening and in the biaxial, with one step
  per row (the study did the eight with 32);
* **the comparison** with the peaks of the source's Fig. 7.3: the closed form
  gives them within the 3 % of the reading of the figure.
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import numpy as np

import _case_066 as case
import _strain_hardening_024 as sh
from ogr_fem2d.engine import laboratory as lab


class TestCase066:

    @registro.caso("066-triaxiales-endurecimiento-ablandamiento")
    def test_the_eight_tests(self):
        n = case.CASE["modelo"]["malla"]["subescalones_por_fila"]
        tol = case.CASE["tolerancia_relativa"]
        assert n == 32
        worst_half = 0.0
        for v in case.CASE["variantes"]:
            got, ref, _ = case.run(v, n)
            assert max(case.errors(got, ref)) <= tol, (v["nombre"], case.errors(got, ref))
            got, ref, _ = case.run(v, n // 2)
            worst_half = max(worst_half, *case.errors(got, ref))
        assert worst_half > tol, worst_half

    @registro.caso("066-triaxiales-endurecimiento-ablandamiento")
    def test_the_point_and_the_specimen(self):
        for name in ("A, sigma3 = 10", "C, biaxial"):
            v = next(x for x in case.CASE["variantes"] if x["nombre"] == name)
            _g, _r, point = case.run(v, 1)
            _g, _r, element = case.run(v, 1, "Q8")
            assert lab.compare(point, element) < 1e-8, name

    def test_the_peaks_of_the_source_s_figure(self):
        fig = case.CASE["comparaciones"]["figura_7_3"]
        tol = fig["tolerancia"]
        soil = case.soil(case.CASE["variantes"][0])
        k = np.linspace(1e-7, 0.06, 120001)
        for s3, read in zip(fig["sigma3"], fig["pico_figura"]):
            peak = max(sh.q_drained(soil, s3, x) for x in k)
            assert abs(peak - read) <= tol * read, (s3, peak, read)
