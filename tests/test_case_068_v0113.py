# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.113 (spec 026, part D) — case 068, the tests of Hardening Soil at a
point (rule 8): every variant of ``esperado.json`` against the closed forms
of its sources (tests/_case_068.py, tests/_hardening_soil_026.py) with the
tolerance written before measuring the program: 1e-9 at the point, 1e-8 in
the specimen (T6 and Q8 where the case says); variant E, the identity of
the point and the specimen with the cone, the cap and the failure at once.
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import _case_068 as case
from ogr_fem2d.engine import laboratory as lab


class TestCase068:

    @registro.caso("068-ensayos-hardening-soil")
    def test_every_variant_at_every_level(self):
        for v in case.CASE["variantes"]:
            key = v["nombre"].split(",")[0]
            point = case.run(v, "punto")
            for level in v["niveles"]:
                steps = point if level == "punto" else case.run(v, level)
                if key == "E":
                    if level != "punto":
                        got = lab.compare(point, steps)
                        registro.mide(got)
                        assert got < case.SPECIMEN, (v["nombre"], level, got)
                    continue
                got = case.error(v, steps)
                registro.mide(got)
                tol = case.TOLERANCE if level == "punto" else case.SPECIMEN
                assert got <= tol, (v["nombre"], level, got)

    def test_the_tolerance_is_the_case_s(self):
        assert case.TOLERANCE == 1e-9 and case.SPECIMEN == 1e-8
