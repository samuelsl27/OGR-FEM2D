# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.160 (spec 033, ampliación, D28) — case 087 through the program: Johansen's
conductivity of the four soils of VER-THM-12, with k_s from their quartz
(Côté and Konrad 2005, Eq. 27), against the form typed apart
(comprobaciones/conductividad_thm12.txt), to the rounding. The model files of
the case are those of tests/test_cases_084_086_v0159.py (TestTheFiles).
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import _case_084_086 as cs


class TestCase087:
    @registro.caso("087-conductividad-johansen")
    def test_the_conductivity(self):
        e = cs.case("087")
        tol = e["tolerancia_relativa"]
        for soil in ("arena_1", "arena_2", "franco_limoso", "franco_arcillo_limoso"):
            got = cs.measure_087(soil)
            registro.mide(soil=soil, k=got)
            for a, b in zip(got, e["esperado"][soil]):
                assert abs(a - b) <= tol * abs(b), (soil, a, b)
