# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.44 — the report of a model with water surfaces (found in spec 012,
v0.0.41; corrected with the owner's OK of 2026-12-07).

What decides the result gives the water surface of each material by stage
as a dict (``translate.water_values``, since v0.0.32), and the report wrote
a value only as a number or a text: ``report.info.report`` of such a model
failed with TypeError (the model of case 023).

Invariants protected:

* **the report of case 023 is made**, as text and as HTML, and says the
  surface of its material by stage, "stage: surface";
* **a stage without water** is written "-", like any value that is not
  there.

Mutation (v0.0.44, by hand on report/info.py): ``_n`` without its branch
for a dict; the tests fail with the TypeError of before.
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from ogr_fem2d.model import ogr_file, stages
from ogr_fem2d.report import info

CASE = (Path(__file__).resolve().parents[1] / "validacion" / "casos" / "023-arai-tagyo-ej3-ssr"
        / "modelo.ogrfem2d")


def _lines(m):
    return [" ".join(x.split()) for x in info.to_text(info.report(m)).splitlines()]


class TestTheReportWithWater:
    def test_case_023(self):
        m = ogr_file.read(CASE)
        lines = _lines(m)
        assert any(x.startswith("material 'soil': water surface by stage 1: w1 ") for x in lines), \
            [x for x in lines if "water" in x]
        assert "water surface by stage" in info.to_html(info.report(m))

    def test_a_stage_without_water(self):
        m = ogr_file.read(CASE)
        m = stages.insert_stage(m, 1, "2")
        m = stages.set_water_surface(m, "soil", "2", None)
        lines = _lines(m)
        assert any(x.startswith("material 'soil': water surface by stage 1: w1, 2: - ")
                   for x in lines), [x for x in lines if "water" in x]

    def test_a_number_and_a_list_as_before(self):
        assert info._n(1.0 / 3.0) == "0.333333" and info._n([1, 2.5]) == "1, 2.5"
        assert info._n({"1": 0.5, "2": None, "3": "w"}) == "1: 0.5, 2: -, 3: w"
