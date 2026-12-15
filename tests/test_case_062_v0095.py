# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.95 (spec 022, part F3) — case 062 (VER-STR-29): the drained triaxial
tests with unloading and reloading of Duncan and Chang (1970), Figs. 15 and
16, against the strains of their calculated curves read from the figures
(validacion/casos/062-triaxiales-duncan-chang).

* **the values**: at the point, 400 steps per leg (the scheme converged: with
  800 no vertex moves more than 1e-6), every vertex within the tolerance
  written before measuring (0.02 % in the dense sand, 0.15 % in the loose);
* **the two levels** (D15): the specimen of a Q8 in axisymmetry (the card's)
  gives the point's curve to 1e-8 on the dense path (10 steps per leg: the
  specimen is one stage per step), both by the step of the calculation (D33,
  since v0.0.96); the values, by the exact update (``exact``), the source's
  stress paths.
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import json
import math
from pathlib import Path

from ogr_fem2d.engine import laboratory as lab
from ogr_fem2d.engine.reference.duncan_chang import DuncanChang

CASE = json.loads((Path(__file__).resolve().parent.parent / "validacion" / "casos"
                   / "062-triaxiales-duncan-chang" / "esperado.json").read_text("utf-8"))
KG = CASE["unidades"]["kg_cm2"]


def _law(v) -> DuncanChang:
    m, common = v["material"], CASE["material_comun"]
    return DuncanChang(m["K"], m["Kur"], m["n"], m["Rf"], common["c"], math.radians(m["phi"]),
                       common["pa"], 0.4788, common["nu"])


def _test(v, steps: int) -> lab.Test:
    s0 = v["inicial_kg_cm2"] * KG
    return lab.Test("axisymmetric", -s0, tuple(
        lab.Leg((lab.STRESS, -t["sigma3"] * KG), (lab.STRESS, -(t["sigma3"] + t["q"]) * KG), steps)
        for t in v["tramos_kg_cm2"]))


def vertices(v, steps: int) -> dict[str, float]:
    """The axial strain (shortening positive) at the end of every leg."""
    out = lab.point_test(_law(v), _test(v, steps), exact=True)
    return {t["a"]: -out[(k + 1) * steps].strain[1] for k, t in enumerate(v["tramos_kg_cm2"])}


class TestCase062:

    @registro.caso("062-triaxiales-duncan-chang")
    def test_the_vertices_of_the_source_s_curves(self):
        steps = CASE["escalones"]["por_tramo"]
        for v in CASE["variantes"]:
            got = vertices(v, steps)
            registro.mide(got)
            finer = vertices(v, 2 * steps)
            assert max(abs(got[k] - finer[k]) for k in got) <= 1e-6, (v["nombre"], got, finer)
            for c in v["comparaciones"]:
                error = got[c["vertice"]] - c["eps_a"]
                assert abs(error) <= v["tolerancia_absoluta"], (v["nombre"], c, got)

    @registro.caso("062-triaxiales-duncan-chang")
    def test_the_point_and_the_specimen(self):
        dense = CASE["variantes"][0]
        t = _test(dense, 10)
        assert lab.compare(lab.point_test(_law(dense), t),
                           lab.element_test(_law(dense), t, "Q8")) < 1e-8
