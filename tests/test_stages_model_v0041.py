# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.41 (spec 012, part B: T7 to T11; D1, D2, D3, D7, D8, D10) — the
construction by stages in the model: the material of each stage and the
fraction of the excavation force released, their rules and edits, the file
(version 7), the fingerprint, the translation to the engine, the
operations, the summary of each stage and what decides the result.

Invariants protected:

* **the rules** (T7): a material per stage that exists, the first being the
  region's; a fraction released from 0 to 1, below 1 only where the region
  is excavated (rule 7), not going down while it stays excavated, and 1
  just before it comes back; each names the assignment and the stage. A
  region that comes back is no longer refused;
* **the edits**: ``assign_material`` from a stage on or in it only, written
  the short way when it is the same in every stage; ``set_released`` from a
  stage on (while the region stays excavated) or in it only, refused where
  it breaks a rule; inserting and deleting a stage carries both tables;
* **the file** (T8, D10): version 7 writes and reads both tables, null when
  they say nothing; a file of version 6 reads with none; the fingerprint
  of a model without them is the one it had, and with them it changes;
* **the translation** (T9): ``to_engine`` gives the engine the material of
  each stage (None where it is the first stage's) and the fraction held
  (1 - released, where the region is excavated; None when nothing is
  held); a piece without restraints is said by its regions;
* **rule 7**: the fraction released and the material of a stage move the
  number: with 40 % released, the displacements are 0.4 of releasing all;
  a lighter material in a later stage moves the model;
* **the summary of each stage** (T10, D8) and its operation, with
  ``region_release`` (one step of undo) and ``material_assign`` by stage;
* **what decides the result** (rule 12): the regions that enter, the
  material by stage and the fractions released, when the model has them.

Mutations (v0.0.41): listed in spec/completed/012-fases-de-construccion/
tasks.md, T7 to T11.
"""
from __future__ import annotations

import json
from dataclasses import replace

import _format
import _models
from ogr_fem2d import api
from ogr_fem2d.api.workspace import Held
from ogr_fem2d.engine import analysis
from ogr_fem2d.model import fingerprint, ogr_file, stages, translate
from ogr_fem2d.report import info
from ogr_fem2d.model import model as md
from ogr_fem2d.results import calculate


def _tunnel(n=3):
    """The tunnel of spec 004 with ``n`` stages: the hole in rock in the
    first, excavated from the second."""
    m = _models.with_stages(_models.tunnel(), n)
    hole = replace(m.assignments[1], excavated=(False,) + (True,) * (n - 1))
    return replace(m, assignments=(m.assignments[0], hole),
                   materials=m.materials + (md.Material("soft", "Blanda", 1.0e6, 0.3),))


def _rules(m):
    return [(p.rule, p.where) for p in md.problems(m)]


class TestTheRules:
    def test_released(self):
        m = _tunnel()
        hole = m.assignments[1]
        ok = replace(m, assignments=(m.assignments[0], replace(hole, released=(1.0, 0.4, 1.0))))
        assert _rules(ok) == []
        for released, where in (((1.0, 1.5, 1.0), "assignment at (0.0, 0.0)"),
                                ((0.5, 1.0, 1.0), "stage '1'"),            # not excavated
                                ((1.0, 0.6, 0.4), "stage '3'"),            # goes down
                                ((1.0, 0.4), "assignment at (0.0, 0.0)")):  # not one a stage
            bad = replace(m, assignments=(m.assignments[0], replace(hole, released=released)))
            found = _rules(bad)
            assert found and all(r == "released" for r, _ in found), (released, found)
            assert any(where in w for _, w in found), (released, found)
        back = replace(hole, excavated=(False, True, False), released=(1.0, 0.5, 1.0))
        found = _rules(replace(m, assignments=(m.assignments[0], back)))
        assert [r for r, _ in found] == ["released"] and "comes back" in md.problems(
            replace(m, assignments=(m.assignments[0], back)))[0].message

    def test_materials_and_coming_back(self):
        m = _tunnel()
        rock = m.assignments[0]
        for table, what in ((("rock", "nothing", "rock"), "does not exist"),
                            (("soft", "rock", "rock"), "is not the region's"),
                            (("rock", "soft"), "one material per stage")):
            found = md.problems(replace(m, assignments=(replace(rock, materials=table),
                                                        m.assignments[1])))
            assert found and found[0].rule == "assignment" and what in found[0].message, found
        back = replace(m.assignments[1], excavated=(False, True, False))
        assert _rules(replace(m, assignments=(rock, back))) == []        # spec 012, D2


class TestTheEdits:
    def test_released_from_a_stage_on_or_in_it_only(self):
        m = _tunnel(4)
        on = stages.set_released(m, (0.0, 0.0), "2", 0.3)
        assert on.assignments[1].released == (1.0, 0.3, 0.3, 0.3)
        assert stages.set_released(on, (0.0, 0.0), "3", 1.0).assignments[1].released == \
            (1.0, 0.3, 1.0, 1.0)
        only = stages.set_released(m, (0.0, 0.0), "2", 0.3, this_stage_only=True)
        assert only.assignments[1].released == (1.0, 0.3, 1.0, 1.0)
        assert stages.set_released(only, (0.0, 0.0), "2", 1.0).assignments[1].released == ()
        for args in (("1", 0.5), ("2", 1.2)):
            try:
                stages.set_released(m, (0.0, 0.0), *args)
            except md.ModelError as err:
                assert err.problems[0].rule == "released", args
            else:
                raise AssertionError(f"accepted: {args}")
        # filled again in stage 4: released in stage 2 only is fine; held up to
        # stage 3, the one before it comes back, is not
        back = stages.set_excavated(m, (0.0, 0.0), "4", False)
        assert stages.set_released(back, (0.0, 0.0), "2", 0.3, this_stage_only=True) \
            .assignments[1].released == (1.0, 0.3, 1.0, 1.0)
        for only in (False, True):
            try:
                stages.set_released(back, (0.0, 0.0), "3", 0.5, this_stage_only=only)
            except md.ModelError as err:
                assert err.problems[0].rule == "released" and "comes back" in str(err)
            else:
                raise AssertionError("a region came back with part of its force held")

    def test_the_tables_follow_the_stages(self):
        m = stages.assign_material(_tunnel(), (5.0, 0.0), "soft", "3")
        m = stages.set_released(m, (0.0, 0.0), "2", 0.5)
        assert m.assignments[0].materials == ("rock", "rock", "soft")
        added = stages.insert_stage(m, 1, "x")
        assert added.assignments[0].materials == ("rock", "rock", "rock", "soft")
        assert added.assignments[1].released == (1.0, 1.0, 0.5, 0.5)
        gone = stages.delete_stage(m, "3")
        assert gone.assignments[0].materials == () and gone.assignments[0].material == "rock"
        assert gone.assignments[1].released == (1.0, 0.5)


class TestTheFile:
    def test_version_7_and_6(self):
        m = stages.assign_material(_tunnel(), (5.0, 0.0), "soft", "3")
        m = stages.set_released(m, (0.0, 0.0), "2", 0.5)
        d = json.loads(ogr_file.dumps(m))
        assert d["format_version"] == 34
        rock, hole = d["assignments"]
        assert rock["materials"] == {"1": "rock", "2": "rock", "3": "soft"}
        assert rock["released"] is None and hole["materials"] is None
        assert hole["released"] == {"1": 1.0, "2": 0.5, "3": 0.5}
        assert ogr_file.loads(ogr_file.dumps(m)) == m
        old = ogr_file.from_dict(_format.as_version_6(json.loads(ogr_file.dumps(_tunnel()))))
        assert old == _tunnel() and all(not a.materials and not a.released
                                        for a in old.assignments)
        try:
            ogr_file.from_dict(dict(_format.as_version_6(json.loads(ogr_file.dumps(m))),
                                    format_version=7))
        except ogr_file.FileFormatError as err:
            assert "lacks" in str(err)
        else:
            raise AssertionError("a version 7 without its keys was read")

    def test_the_fingerprint(self):
        plain = _tunnel()
        saved = ogr_file.to_dict
        try:
            ogr_file.to_dict = lambda x: _format.as_version_6(saved(x))
            before = fingerprint.model_fingerprint(plain)
        finally:
            ogr_file.to_dict = saved
        assert fingerprint.model_fingerprint(plain) == before     # without the tables: as it was
        seen = {before}
        for changed in (stages.assign_material(plain, (5.0, 0.0), "soft", "3"),
                        stages.set_released(plain, (0.0, 0.0), "2", 0.5),
                        stages.set_released(plain, (0.0, 0.0), "2", 0.6)):
            seen.add(fingerprint.model_fingerprint(changed))
        assert len(seen) == 4


class TestTheTranslation:
    def test_materials_and_held_by_stage(self):
        m = _models.meshed(_tunnel())
        plain = translate.to_engine(m)
        assert all(s.element_material is None and s.held is None for s in plain.stages)
        m2 = stages.assign_material(m, (5.0, 0.0), "soft", "3")
        m2 = stages.set_released(m2, (0.0, 0.0), "2", 0.4, this_stage_only=True)
        e = translate.to_engine(m2)
        assert e.stages[0].element_material is None and e.stages[1].element_material is None
        hole = [k for k, a in enumerate(plain.stages[1].active) if not a]
        rock = [k for k, a in enumerate(plain.stages[1].active) if a]
        assert {e.stages[2].element_material[k] for k in rock} == {1}
        assert {e.stages[2].element_material[k] for k in hole} == {0}
        assert e.stages[0].held is None and e.stages[2].held is None
        assert {e.stages[1].held[k] for k in hole} == {1.0 - 0.4}
        assert {e.stages[1].held[k] for k in rock} == {0.0}

    def test_rule_7_the_fraction_released_moves_the_number(self):
        m = _models.meshed(_tunnel(2))
        full = analysis.run(translate.to_engine(m))[1]
        part = analysis.run(translate.to_engine(
            stages.set_released(m, (0.0, 0.0), "2", 0.4)))[1]
        scale = max(abs(x) for x in full.displacement)
        assert scale > 0.0
        assert max(abs(a - 0.4 * b) for a, b in zip(part.displacement, full.displacement)) \
            < 1e-9 * scale

    def test_rule_7_the_material_of_a_stage_moves_the_number(self):
        m = _models.meshed(_models.with_stages(_models.layers(), 2))
        m = replace(m, materials=m.materials + (md.Material("light", "Ligera", 3.0e4, 0.3, 9.0,
                                                            md.FIELD_AND_BODY),))
        same = analysis.run(translate.to_engine(m))
        light = analysis.run(translate.to_engine(
            stages.assign_material(m, (10.0, -2.0), "light", "2")))
        assert light[0].displacement == same[0].displacement
        assert max(abs(a - b) for a, b in zip(light[1].displacement, same[1].displacement)) > 1e-6

    def test_a_loose_piece_is_said_by_its_regions(self):
        import tempfile
        from pathlib import Path
        # the rock excavated in stage 2: the hole region alone, free
        m = _models.meshed(_tunnel(2))
        m = stages.set_excavated(m, (5.0, 0.0), "2", True)
        m = stages.set_excavated(m, (0.0, 0.0), "2", False)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "loose.ogrfem2d"
            ogr_file.write(m, path)
            calculate.calculate(m, path)
            opened = calculate.open_results(path, m)
        assert opened.status == calculate.INCOMPLETE
        assert "InsufficientRestraintError" in opened.message
        assert "the region of the assignment at (0.0, 0.0)" in opened.message, opened.message


class TestTheOperations:
    def test_release_summary_and_material_by_stage(self):
        ws = api.workspace()
        pid = ws.add(Held(_tunnel())).id

        def c(name, /, **kw):
            return api.call(ws, name, project_id=pid, **kw)
        c("region_release", x=0.0, y=0.0, stage="2", released=0.3)
        assert ws.get(pid).project.model.assignments[1].released == (1.0, 0.3, 0.3)
        c("material_assign", material="soft", x=5.0, y=0.0, stage="3")
        rows = c("stage_summary")["stages"]
        assert [r["stage"] for r in rows] == ["1", "2", "3"]
        assert rows[1]["excavated"] == [[0.0, 0.0]] and rows[1]["released"] == [[[0.0, 0.0], 0.3]]
        assert rows[2]["materials"] == [[[5.0, 0.0], "rock", "soft"]]
        assert rows[2]["released"] == [[[0.0, 0.0], 0.3]]
        c("project_history", action="undo")
        c("project_history", action="undo")
        assert ws.get(pid).project.model == _tunnel()

    def test_the_summary_of_conditions_loads_and_fills(self):
        m = _models.with_stages(_models.layers(), 3)
        m = stages.set_condition_active(m, 1, "2", False)
        m = replace(m, loads=(md.PointLoad((20.0, 0.0), 5.0, factors=(0.0, 1.0, 2.0)),))
        m = stages.set_excavated(m, (10.0, -2.0), "2", True, this_stage_only=True)
        rows = stages.summary(m)
        assert rows[0]["conditions_on"] == [0, 1, 2] and rows[0]["factors"] == []
        assert rows[1]["conditions_off"] == [1] and rows[1]["excavated"] == [[10.0, -2.0]]
        assert rows[1]["factors"] == [["load", 0, 0.0, 1.0]]
        assert rows[2]["entered"] == [[10.0, -2.0]] and rows[2]["factors"] == [
            ["load", 0, 1.0, 2.0]]


class TestWhatDecides:
    def test_the_construction_is_said(self):
        plain = translate.construction_values(_tunnel())
        assert plain == []
        m = stages.assign_material(_tunnel(4), (5.0, 0.0), "soft", "3")
        m = stages.set_excavated(m, (0.0, 0.0), "4", False)
        m = stages.set_released(m, (0.0, 0.0), "2", 0.5, this_stage_only=True)
        rows = translate.construction_values(m)
        what = [str(w) for w, _v, _y in rows]
        assert what == ["regions that enter a stage", "region at (5.0, 0.0): material by stage",
                        "region at (0.0, 0.0): excavation force released by stage"], what
        assert rows[1][1] == "1: rock, 2: rock, 3: soft, 4: soft"
        assert rows[2][1] == "2: 0.5, 3: 1"
        assert all(r in translate.deciding_values(m) for r in rows)
        # and the report says them, with the tables of each region
        text = info.to_text(info.report(m))
        lines = [" ".join(x.split()) for x in text.splitlines()]
        for line in ("Region at (5, 0): material by stage 1: rock, 2: rock, 3: soft, 4: soft",
                     "Region at (0, 0): excavation force released 1: 1, 2: 0.5, 3: 1, 4: 1"):
            assert line in lines, line


class TestTheResults:
    def test_what_entered_and_what_is_held_are_kept(self):
        import tempfile
        from pathlib import Path
        m = _models.meshed(_tunnel(4))
        m = stages.set_excavated(m, (0.0, 0.0), "4", False)          # the hole filled again
        m = stages.set_released(m, (0.0, 0.0), "2", 0.5, this_stage_only=True)
        engine = analysis.run(translate.to_engine(m))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fases.ogrfem2d"
            ogr_file.write(m, path)
            assert calculate.calculate(m, path).status == "complete"
            r = calculate.open_results(path, m).read_anyway()
            for k, outcome in enumerate(engine):
                nodes, elements, held = r.construction(k)
                assert (nodes, elements, held) == (outcome.entered_nodes,
                                                   outcome.entered_elements, outcome.held), k
                read = r.outcome(k)
                assert read == replace(outcome, excavation_forces={}), k
        assert engine[1].held is not None and engine[2].held is None
        assert engine[3].entered_elements and engine[3].entered_nodes
        assert not engine[1].entered_elements
