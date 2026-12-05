# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.27 (spec 009, T8; RF-7, D9, D12, D18) — the validation of the strength
reduction in the model: the rules ``ssr``, ``ssr_area`` and
``ssr_material``, with their sentence in ``gui/problems.py`` and its
Spanish.

Invariants protected:

* **each problem with its rule and where**: settings the engine refuses, a
  stage that does not exist (deleting the stage of the SSR is refused), an
  area that is not a simple polygon or without an id of its own, areas of
  the two kinds at once (D12), a share of processors out of 1 to 100;
* **what the SSR reduces, only when it is done** (``ssr_material``,
  ``model.ssr_material_problems``): a Hoek-Brown material marked (D9), and
  no plastic material marked (an elastic model, or every plastic one
  unmarked); a material no region uses does not count. Like a material
  without E, it is not a problem of the document: the model is meshed,
  saved and opened with it, and ``project_validate`` says it is not
  ready;
* a model without SSR has none of these problems;
* the reader is told the problem in Spanish, where included.

Mutations (v0.0.27, by hand on model.py): the Hoek-Brown check without the
mark; the check of what is reduced when the SSR is not done; the two kinds
not compared; the stage not checked. Each one makes a test fail.
"""
from __future__ import annotations

from dataclasses import replace

import _models
from ogr_fem2d.gui import problems as gp
from ogr_fem2d.gui.i18n import es_dialogs
from ogr_fem2d.model import model as md
from ogr_fem2d.model import ogr_file, stages, translate

SQUARE = ((-2.0, -2.0), (2.0, -2.0), (2.0, 2.0), (-2.0, 2.0))
MC = dict(law=md.MOHR_COULOMB, cohesion=20.0, phi=30.0)
HB = dict(law=md.HOEK_BROWN, sigma_ci=50000.0, mb=2.0, s=0.004, a=0.55)


def _model(active=True, **material) -> md.Model:
    m = translate.mesh(_models.with_stages(_models.tunnel(), 2))
    m = replace(m, materials=(replace(m.materials[0], **(material or MC)),))
    return replace(m, ssr=md.SsrSettings(active=active))


def _found(m: md.Model) -> set[tuple[str, str]]:
    # where, without the name of a material: "material 'rock' (Roca)" is "material 'rock'"
    return {(p.rule, p.where.split(" (")[0])
            for p in md.problems(m) + md.ssr_material_problems(m)
            if p.rule.startswith("ssr") or p.where.startswith("solver, cpu")}


class TestTheSettings:
    def test_a_valid_model_has_none(self):
        assert md.problems(_model()) == [] and md.problems(_model(False)) == []

    def test_refused_by_the_engines_rules(self):
        for change in (dict(tolerance=0.0), dict(f_min=2.0, f_max=1.0), dict(mode="x"),
                       dict(step=-0.5), dict(max_trials=0), dict(initial=200.0)):
            m = replace(_model(), ssr=md.SsrSettings(active=True, **change))
            assert ("ssr", "ssr") in _found(m), change
        assert ("ssr", "ssr, max_trials") in _found(
            replace(_model(), ssr=md.SsrSettings(max_trials=4.0)))
        assert ("ssr", "ssr, active") in _found(replace(_model(), ssr=md.SsrSettings(active=1)))

    def test_the_stage(self):
        m = _model()
        assert md.problems(replace(m, ssr=md.SsrSettings(True, m.stages[0].id))) == []
        assert ("ssr", "ssr, stage") in _found(replace(m, ssr=md.SsrSettings(True, "9")))
        on_second = replace(m, ssr=md.SsrSettings(True, m.stages[1].id))
        try:
            stages.delete_stage(on_second, m.stages[1].id)
        except md.ModelError as err:
            assert any(p.where == "ssr, stage" for p in err.problems)
        else:
            raise AssertionError("the stage of the SSR was deleted")
        assert len(stages.delete_stage(on_second, m.stages[0].id).stages) == 1

    def test_the_processors(self):
        m = _model()
        for bad in (0, 101, 50.0, True):
            assert ("solver", "solver, cpu_percent") in _found(
                replace(m, solver=replace(m.solver, cpu_percent=bad))), bad
        for good in (1, 100):
            assert md.problems(replace(m, solver=replace(m.solver, cpu_percent=good))) == []


class TestTheAreas:
    def test_simple_polygons_with_their_id(self):
        m = _model()
        good = md.SsrArea("a", md.SSR_SEARCH, SQUARE)
        assert md.problems(replace(m, ssr_areas=(good,))) == []
        for bad in (replace(good, vertices=SQUARE[:2]),
                    replace(good, vertices=(SQUARE[0], SQUARE[2], SQUARE[1], SQUARE[3])),
                    replace(good, kind="inside")):
            assert ("ssr_area", "ssr area 'a'") in _found(replace(m, ssr_areas=(bad,))), bad
        assert ("ssr_area", "ssr area 'a'") in _found(replace(m, ssr_areas=(good, good)))
        assert ("ssr_area", "ssr area ''") in _found(replace(m, ssr_areas=(replace(good, id=""),)))

    def test_one_kind(self):
        m = _model()
        a = md.SsrArea("a", md.SSR_SEARCH, SQUARE)
        b = md.SsrArea("b", md.SSR_SEARCH, tuple((x + 5.0, y) for x, y in SQUARE))
        assert md.problems(replace(m, ssr_areas=(a, b))) == []
        mixed = replace(m, ssr_areas=(a, replace(b, kind=md.SSR_EXCLUSION)))
        assert _found(mixed) == {("ssr_area", "ssr areas")}


class TestWhatIsReduced:
    def test_hoek_brown_marked(self):
        m = _model(**HB)
        assert ("ssr_material", "material 'rock'") in _found(m)
        assert _found(_model(False, **HB)) == set()
        unmarked = replace(m, materials=(replace(m.materials[0], ssr=False),))
        assert ("ssr_material", "material 'rock'") not in _found(unmarked)

    def test_nothing_to_reduce(self):
        elastic = _model(law=md.ELASTIC_LAW)
        assert _found(elastic) == {("ssr_material", "ssr")}
        unmarked = _model()
        unmarked = replace(unmarked, materials=(replace(unmarked.materials[0], ssr=False),))
        assert _found(unmarked) == {("ssr_material", "ssr")}
        # a plastic material no region uses does not count
        extra = replace(elastic, materials=elastic.materials + (md.Material("x", E=1.0, nu=0.2,
                                                                            **MC),))
        assert _found(extra) == {("ssr_material", "ssr")}
        assert _found(_model(False, law=md.ELASTIC_LAW)) == set()

    def test_meshed_saved_and_opened_not_ready(self):
        m = _model(**HB)
        assert md.problems(m) == [] and translate.mesh(m).mesh is not None
        assert ogr_file.loads(ogr_file.dumps(m)) == m
        from ogr_fem2d import api
        from ogr_fem2d.api.workspace import Held
        ws = api.workspace()
        out = api.call(ws, "project_validate", project_id=ws.add(Held(m)).id)
        assert not out["ready"] and [p["rule"] for p in out["problems"]] == ["ssr_material"]


class TestTheReader:
    def test_in_spanish(self):
        for rule in ("ssr", "ssr_area", "ssr_material"):
            assert gp.RULE_TEXT[rule] in es_dialogs.ES, rule
        for where, said in (("ssr, stage", "the strength reduction, stage"),
                            ("ssr area 'a'", "the strength reduction area 'a'"),
                            ("ssr", "the strength reduction"),
                            ("ssr areas", "the strength reduction areas")):
            assert gp.where_text(where) == said, where
            assert gp.RULE_TEXT.get("ssr") and said.split(",")[0].replace(" 'a'", " %s") in (
                es_dialogs.ES) or said.endswith("stage") or said.endswith("'a'"), said
