# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.109 (spec 025, part D) — case 067, the biaxial tests of a jointed rock
against the plane of weakness of Jaeger, Cook and Zimmerman (2007), §4.9:

* **at the point of the bench**, every variant of the case (the Fig. 4.18 of
  the source with its two confinements, the data of T07a §9.6 with one family
  and two perpendicular, a plane of Barton-Bandis, a Hoek-Brown matrix): the
  plateau of sigma_1 within the tolerance written before measuring (1e-6),
  and the last step yields by the mechanism of the reference (the rock or
  the family);
* **in the specimen** (T6; Q8 for two): the residual of a plane, which the
  solver marks (the plateau after the drop is the residual's, and no step
  above the peak), and a few of the others; the study of the case runs them
  all (spec/completed/025-roca-diaclasada/comprobaciones/estudio_067.py).
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import _case_067 as case


def _variants(prefix=None):
    return [v for v in case.CASE["variantes"] if prefix is None or v["nombre"].startswith(prefix)]


class TestAtThePoint:

    @registro.caso("067-biaxiales-roca-diaclasada-plano-de-debilidad")
    def test_every_variant(self):
        worst = 0.0
        registro.mide(worst)
        for v in _variants():
            if "punto" not in v["niveles"]:
                continue
            got = case.error(v, case.run(v, "punto"))
            registro.mide(got)
            assert got <= case.TOLERANCE, (v["nombre"], got)
            assert case.governs(v), v["nombre"]
            worst = max(worst, got)
            registro.mide(worst)
        assert worst <= case.TOLERANCE


class TestInTheSpecimen:

    @registro.caso("067-biaxiales-roca-diaclasada-plano-de-debilidad")
    def test_the_residual(self):
        for v in _variants("E"):
            got = case.error(v, case.run(v, "probeta"))
            registro.mide(got)
            assert got <= case.TOLERANCE, (v["nombre"], got)

    @registro.caso("067-biaxiales-roca-diaclasada-plano-de-debilidad")
    def test_a_few_with_t6_and_q8(self):
        names = ("A, sigma3/Sw = 1, beta = 60", "B, dos familias, beta = 30 y 120",
                 "C, Barton-Bandis, beta = 60", "D, Hoek-Brown, beta = 20")
        for v in _variants():
            if v["nombre"] not in names:
                continue
            for element in (("T6", "Q8") if v["nombre"].startswith(("A", "C")) else ("T6",)):
                got = case.error(v, case.run(v, "probeta", element))
                registro.mide(got)
                assert got <= case.TOLERANCE, (v["nombre"], element, got)
