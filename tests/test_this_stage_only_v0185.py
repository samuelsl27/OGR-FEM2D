# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
"This stage only" kept as what it is (v0.0.185; spec 038, D29, REP-09).

Until now a material given to "this stage only" in a model of ONE stage was
written as the region's, and the stages added after took it: in the
reproduction of EJ-UNS-01 a layer of c = 3000 kPa stayed in the 14 stages and
the strength reduction gave F = 7.67 without a word. The expected is what the
words say: a stage added after one with something of its own has what the
region would have without it.

Controls (mutations run on a copy, each must fail a test):
* ``_copied`` takes the value of the source always;
* ``_under`` keeps what is written before in place of the first that was;
* a write "from here on" does not take away what was said of a stage alone;
* the fingerprint of the calculation takes in the new tables;
* the file does not write them.

Author: Samuel Sáez López
"""
from __future__ import annotations

import json
from dataclasses import replace

from ogr_fem2d.model import edit, fingerprint, ogr_file, stages
from ogr_fem2d.model import model as md

SQUARE = ((0.0, 0.0), (4.0, 0.0), (4.0, 4.0), (0.0, 4.0))
P = (1.0, 1.0)


def _model():
    m = md.Model(boundaries=(md.Boundary("e", md.EXTERNAL, SQUARE, True),),
                 materials=(md.Material("soil", "Soil", 1e4, 0.3), md.Material("hard", "Hard", 1e6, 0.2)))
    return stages.assign_material(m, P, "soil")


def _in(m):
    a = m.assignments[0]
    return [a.material_in(k) for k in range(len(m.stages))]


class TestTheMaterial:
    def test_one_stage_then_more(self):
        m = _model()
        first = m.stages[0].id
        m = stages.assign_material(m, P, "hard", first, this_stage_only=True)
        assert _in(m) == ["hard"]
        for k in range(1, 4):
            m = stages.insert_stage(m, k, f"n{k}")
        assert _in(m) == ["hard", "soil", "soil", "soil"]

    def test_from_a_stage_on_is_copied_as_before(self):
        m = _model()
        m = stages.assign_material(m, P, "hard", m.stages[0].id)
        m = stages.insert_stage(m, 1, "n1")
        assert _in(m) == ["hard", "hard"]

    def test_a_later_stage_and_two_writes_over_it(self):
        m = stages.insert_stage(_model(), 1, "n1")
        m = replace(m, materials=m.materials + (md.Material("third", "Third", 1e5, 0.25),))
        m = stages.assign_material(m, P, "hard", "n1", this_stage_only=True)
        m = stages.assign_material(m, P, "third", "n1", this_stage_only=True)
        out = stages.insert_stage(m, 2, "n2")
        assert _in(out) == ["soil", "third", "soil"]
        # and the write that gives it back leaves nothing said
        back = stages.assign_material(m, P, "soil", "n1", this_stage_only=True)
        assert back.assignments[0].materials_under == ()

    def test_from_a_stage_on_takes_away_what_was_of_one(self):
        m = _model()
        first = m.stages[0].id
        m = stages.assign_material(m, P, "hard", first, this_stage_only=True)
        m = stages.assign_material(m, P, "hard", first)
        assert _in(stages.insert_stage(m, 1, "n1")) == ["hard", "hard"]
        m = stages.assign_material(_model(), P, "hard", first, this_stage_only=True)
        m = stages.assign_material(m, P, "hard")
        assert _in(stages.insert_stage(m, 1, "n1")) == ["hard", "hard"]

    def test_a_stage_deleted_takes_what_was_said_of_it(self):
        m = stages.insert_stage(_model(), 1, "n1")
        m = stages.assign_material(m, P, "hard", "n1", this_stage_only=True)
        m = stages.delete_stage(m, "n1")
        assert m.assignments[0].materials_under == () and _in(m) == ["soil"]

    def test_a_material_deleted_is_not_kept_under(self):
        m = stages.assign_material(_model(), P, "hard", md.Model().stages[0].id,
                                   this_stage_only=True)
        m = edit.delete_material(m, "soil")
        assert not md.problems(m)
        assert _in(stages.insert_stage(m, 1, "n1")) == ["hard", "hard"]


class TestTheExcavation:
    def test_an_excavation_of_one_stage(self):
        m = stages.insert_stage(_model(), 1, "n1")
        m = stages.set_excavated(m, P, "n1", True, this_stage_only=True)
        m = stages.insert_stage(m, 2, "n2")
        assert m.assignments[0].excavated == (False, True, False)

    def test_from_a_stage_on(self):
        m = stages.insert_stage(_model(), 1, "n1")
        m = stages.set_excavated(m, P, "n1", True)
        m = stages.insert_stage(m, 2, "n2")
        assert m.assignments[0].excavated == (False, True, True)

    def test_with_part_of_its_force_held(self):
        m = stages.insert_stage(_model(), 1, "n1")
        m = stages.set_excavated(m, P, "n1", True, this_stage_only=True)
        a = replace(m.assignments[0], released=(1.0, 0.5))
        m = replace(m, assignments=(a,))
        assert not md.problems(m)
        # it cannot come back with force held: the stage after keeps it out
        m = stages.insert_stage(m, 2, "n2")
        assert m.assignments[0].released == (1.0, 0.5, 0.5)
        assert m.assignments[0].excavated == (False, True, True)


class TestTheFile:
    def test_it_is_written_read_and_not_of_the_calculation(self):
        plain = stages.insert_stage(_model(), 1, "n1")
        m = stages.assign_material(plain, P, "hard", "n1", this_stage_only=True)
        m = stages.set_excavated(m, P, "n1", True, this_stage_only=True)
        back = ogr_file.from_dict(json.loads(json.dumps(ogr_file.to_dict(m))))
        assert back.assignments == m.assignments
        assert m.assignments[0].materials_under == (None, "soil")
        assert m.assignments[0].excavated_under == (None, False)
        quiet = replace(m, assignments=(replace(m.assignments[0], materials_under=(),
                                                excavated_under=()),))
        assert fingerprint.model_fingerprint(quiet) == fingerprint.model_fingerprint(m)
        assert fingerprint.document_fingerprint(quiet) != fingerprint.document_fingerprint(m)

    def test_a_table_that_does_not_fit_is_a_problem(self):
        m = _model()
        for bad in (dict(materials_under=("soil", None)), dict(materials_under=("none",)),
                    dict(excavated_under=(1.5,))):
            out = replace(m, assignments=(replace(m.assignments[0], **bad),))
            assert [p.rule for p in md.problems(out)] == ["assignment"]
