# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.50 (spec 014, part B: T6 to T10; D2, D6-D9, D13, D14) — the bolts in
the model, the file, the translation, the pattern, the operations, the
results and the report. The model is the tunnel of tests/_models.py: a hole
of radius 1 (four arcs) in a square of rock, opened in the second stage.

Invariants protected:

* **the rules** (D14): a property with bad numbers (no area, a residual
  above the capacity, an interface kind without its stiffness, a
  pretension on a kind that takes none), a bolt of a property that does
  not exist, of no length, installed in two runs, a pull-out force on a
  bolt with a plate, a tieback whose bonded length is not inside it, each
  refused with its site; bolts in axisymmetry refused (D12);
* **the edits**: the stages of a bolt changed without deleting it, kept
  when stages are inserted and deleted; a property in use cannot go; a row
  ungrouped; the factors of a pull-out force;
* **the pattern** (D7): round the whole hole, 72 bolts and not 73 (P04),
  every one radial (the arcs) and into the rock, not into the hole; along
  an open span the last at its end; radial from a point, at an angle,
  flipped; at a corner of a polygon, the bisector;
* **the file**: version 9 keeps everything; a file of version 8 is read
  without bolts and written back as 9; **the fingerprint** of a model
  without bolts is the one it had, and moves with a bolt, its property or
  its stages, not with its name or its pattern;
* **the translation** (D2, D6, D8, D9): each kind becomes the engine's bolt
  of model/bolts.py on the stored mesh, the numbers per metre (EA, the
  capacity, k and T0 over the spacing); a bolt out of the mesh is refused
  by its name; an engine problem names the bolt; the pull-out force is the
  engine's load on the head, per metre; what decides the result says the
  spacing, the compression, the pretension and the plate (rule 12); **rule
  7**: the spacing moves the number, and doubling the spacing and the
  bolt's numbers changes nothing per bolt;
* **the operations**, each one undo step, and their answers;
* **the results**: the forces of the bolts kept in the ``.h5`` are those
  of the engine, and ``bolt_forces`` gives them PER BOLT (times the
  spacing, ``conventions.user_bolt``, the one place), tension positive; the
  report has its section of bolts.
"""
from __future__ import annotations

import math
import tempfile
from dataclasses import replace
from pathlib import Path

import _models
from ogr_fem2d import api
from ogr_fem2d.api.workspace import Held
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.model import bolts as mb
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import fingerprint, ogr_file, stages, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.report import info
from ogr_fem2d.results import bolts as rb
from ogr_fem2d.results import calculate as calc


def _bolted(kind=md.FULLY_BONDED, n=8, **values):
    """The tunnel opened in stage 2 with a row of ``n`` bolts round the hole
    installed in it."""
    m = _models.tunnel(stages=3)
    m = replace(m, assignments=(m.assignments[0],
                                replace(m.assignments[1], excavated=(False, True, True))),
                mesh_settings=replace(m.mesh_settings, nodes_per_element=6))
    defaults = dict(name="Acero", kind=kind, capacity=None, residual=None)
    if kind in md.BONDED_KINDS:
        defaults.update(bond_stiffness=1.0e5)
    defaults.update(values)
    m = ed.add_bolt_property(m, None, **defaults)
    return ed.add_bolt_pattern(m, "b1", md.Span("hole"), 2.0 * math.pi / n, 1.0, install="2")


def _rules(m):
    return [(p.rule, p.where) for p in md.problems(m)]


class TestTheRules:
    def test_a_good_model(self):
        assert _rules(_bolted()) == []

    def test_each_is_caught(self):
        m = _bolted()
        b = m.bolts[0]
        bad = {
            "property": replace(b, property="nothing"),
            "length": replace(b, tail=b.head),
            "two runs": replace(b, installed=(True, False, True)),
            "pull with a plate": replace(b, pull=10.0, pull_factors=(1.0, 1.0, 1.0)),
        }
        for what, bolt in bad.items():
            found = _rules(replace(m, bolts=(bolt,)))
            assert found and all(r == "bolt" for r, _w in found), (what, found)
            assert all("bolt 0" in w for _r, w in found), (what, found)
        p = m.bolt_properties[0]
        for changes in (dict(diameter=None), dict(capacity=10.0, residual=20.0),
                        dict(kind=md.INTERFACE), dict(pretension=5.0),
                        dict(kind=md.END_ANCHORED, capacity=10.0, residual=0.0, pretension=20.0)):
            found = _rules(replace(m, bolt_properties=(replace(p, **changes),)))
            assert [r for r, _w in found] == ["bolt_property"], (changes, found)
        tie = replace(p, kind=md.TIEBACK, bond_stiffness=1.0e5, bonded_length=1.5)
        found = _rules(replace(m, bolt_properties=(tie,), bolts=(b,)))
        assert found == [("bolt", "bolt 0")], found
        assert ("bolt", "model") in _rules(replace(m, analysis=md.AXISYMMETRIC))


class TestTheEdits:
    def test_the_stages(self):
        m = _bolted()
        assert m.bolts[0].installed == (False, True, True)
        out = stages.set_bolt_stages(m, 0, "1", "3")
        assert out.bolts[0].installed == (True, True, False)
        assert stages.bolt_stages(out, 0) == ("1", "3")
        more = stages.insert_stage(m, 3, "4")
        assert more.bolts[0].installed == (False, True, True, True)
        assert stages.delete_stage(more, "2").bolts[0].installed == (False, True, True)

    def test_in_use_ungroup_and_the_pull(self):
        m = _bolted(md.INTERFACE, plate=False)
        try:
            ed.delete_bolt_property(m, "b1")
        except md.ModelError as err:
            assert "bolt 0" in str(err)
        else:
            raise AssertionError("refused nothing")
        assert {b.pattern for b in m.bolts} == {"p1"}
        assert {b.pattern for b in ed.ungroup_bolts(m, "p1").bolts} == {""}
        pulled = ed.set_bolt(m, 0, pull=50.0)
        assert pulled.bolts[0].pull_factors == (1.0, 1.0, 1.0)
        later = stages.set_bolt_pull_factor(pulled, 0, "3", 2.0)
        assert later.bolts[0].pull_factors == (1.0, 1.0, 2.0)
        gone = m
        for _k in range(len(m.bolts)):
            gone = ed.delete_bolt(gone, 0)
        assert ed.delete_bolt_property(gone, "b1").bolt_properties == ()


class TestThePattern:
    def test_round_the_hole_no_bolt_twice(self):
        m = _bolted(n=72)
        assert len(m.bolts) == 72
        for b in m.bolts:
            r_head, r_tail = math.hypot(*b.head), math.hypot(*b.tail)
            assert abs(r_head - 1.0) < 1e-12 and abs(r_tail - 2.0) < 1e-12, b
            # radial: the tail along the head's radius
            assert abs(b.head[0] * b.tail[1] - b.head[1] * b.tail[0]) < 1e-12
        heads = {(round(b.head[0], 9), round(b.head[1], 9)) for b in m.bolts}
        assert len(heads) == 72

    def test_open_span_radial_angle_flip_and_a_corner(self):
        m = _bolted()
        span = md.Span("ext", (-10.0, -10.0), (10.0, 10.0))        # the bottom and the right
        rows = mb.pattern(m, span, 5.0, 2.0)
        assert len(rows) == 9 and rows[-1][0] == (10.0, 10.0)
        assert rows[0][1] == (-10.0, -8.0)                           # into the rock: up
        corner = [t for h, t in rows if h == (10.0, -10.0)][0]
        assert abs(corner[0] - (10.0 - 2.0 / math.sqrt(2))) < 1e-12   # the bisector
        assert abs(corner[1] - (-10.0 + 2.0 / math.sqrt(2))) < 1e-12
        flipped = mb.pattern(m, span, 5.0, 2.0, flip=True)
        assert flipped[0][1] == (-10.0, -12.0)
        radial = mb.pattern(m, md.Span("hole"), math.pi / 2, 1.0, mb.RADIAL, point=(0.0, 0.0))
        assert [t for _h, t in radial][0] == (2.0, 0.0)
        angled = mb.pattern(m, span, 10.0, 1.0, mb.ANGLE, angle=45.0)
        assert abs(angled[0][1][0] - (-10.0 + math.sqrt(0.5))) < 1e-12
        try:
            mb.pattern(m, md.Span("hole"), 1.0, 1.0, mb.RADIAL, point=(1.0, 0.0))
        except ValueError:
            pass
        else:
            raise AssertionError("a bolt radial from its own head")


class TestTheFile:
    def test_version_9_keeps_it_and_8_is_read(self):
        m = ed.set_bolt(_bolted(md.INTERFACE, plate=False, bond_strength=100.0), 0, pull=50.0)
        d = ogr_file.to_dict(m)
        assert d["format_version"] == 9
        back = ogr_file.from_dict(d)
        assert back.bolts == m.bolts and back.bolt_properties == m.bolt_properties
        old = ogr_file.to_dict(_models.tunnel())
        for key in ("bolt_properties", "bolts"):
            old.pop(key)
        old["format_version"] = 8
        read = ogr_file.from_dict(old)
        assert read.bolts == () and read.bolt_properties == ()
        assert ogr_file.to_dict(read)["format_version"] == 9

    def test_the_fingerprint(self):
        bare = _models.tunnel()
        # the fingerprint v0.0.49 gave this model, before the bolts were in the file
        assert fingerprint.model_fingerprint(bare) == \
            "4e49d192f7808218fcfe6ffbe8aa3f1a7d6408541325e0ab1f5914d80bcc0d02"
        m = _bolted()
        base = fingerprint.model_fingerprint(m)
        renamed = replace(ed.ungroup_bolts(m, "p1"),
                          bolt_properties=(replace(m.bolt_properties[0], name="x"),))
        renamed = ed.set_bolt(renamed, 0, name="otro")
        assert fingerprint.model_fingerprint(renamed) == base
        for changed in (stages.set_bolt_stages(m, 0, "3"),
                        replace(m, bolt_properties=(replace(m.bolt_properties[0], spacing=2.0),)),
                        ed.set_bolt(m, 0, tail=(3.0, 0.0))):
            assert fingerprint.model_fingerprint(changed) != base


def _engine(m):
    return translate.to_engine(translate.mesh(m))


class TestTheTranslation:
    def test_each_kind_on_the_mesh(self):
        for kind, extra in ((md.END_ANCHORED, {}), (md.FULLY_BONDED, {}),
                            (md.INTERFACE, dict(plate=False)), (md.TIEBACK, dict(pretension=50.0,
                                                                                capacity=200.0,
                                                                                residual=0.0))):
            m = translate.mesh(_bolted(kind, **extra))
            e = translate.to_engine(m)
            p = m.bolt_properties[0]
            for b, eb in zip(m.bolts, e.bolts):
                assert eb.points[0] == b.head and eb.points[-1] == b.tail
                want, _n = mb.engine_bolt(m.mesh.nodes, m.mesh.elements, b.head, b.tail, kind,
                                          0, next((d for d in eb.dofs if d is not None), 0),
                                          plate=p.plate,
                                          bonded=md.bonded_fraction(p, 1.0))
                assert eb == want, kind
                if kind == md.TIEBACK:          # 20 % bonded: the free bar ends 0.8 m in
                    assert abs(math.dist(eb.points[0], eb.points[1]) - 0.8) < 1e-12
            assert [s.bolts_active[0] for s in e.stages] == [False, True, True]
        s = translate.to_engine(translate.mesh(_bolted(spacing=2.0, capacity=100.0,
                                                       residual=10.0))).bolt_sections[0]
        area = math.pi * 0.019 ** 2 / 4
        assert abs(s.stiffness - 2.0e8 * area / 2.0) < 1e-6 and s.capacity == 50.0 \
            and s.residual == 5.0

    def test_the_pull_is_the_engine_load_per_metre(self):
        m = _bolted(md.INTERFACE, plate=False, spacing=2.0)
        m = stages.set_bolt_pull_factor(ed.set_bolt(m, 0, pull=40.0), 0, "3", 0.5)
        e = translate.to_engine(translate.mesh(m))
        assert [s.bolt_loads for s in e.stages] == [(), (em.BoltLoad(0, 0, -20.0),),
                                                    (em.BoltLoad(0, 0, -10.0),)]

    def test_what_is_refused_and_named(self):
        m = _bolted()
        far = ed.set_bolt(m, 0, tail=(30.0, 0.0))
        try:
            _engine(far)
        except md.ModelError as err:
            assert "bolt 0" in str(err) and "out of the mesh" in str(err)
        else:
            raise AssertionError("a bolt out of the model was translated")
        ctx = translate.context(translate.mesh(ed.set_bolt(m, 1, name="Uno")))
        named = translate._name_engine_problem(em.Problem("bolt", "stage 1, bolt 1", "x"), ctx)
        assert "bolt 1 (Uno)" in named.where

    def test_what_decides_and_rule_7(self):
        m = _bolted(md.INTERFACE, capacity=100.0, residual=0.0, plate=True)
        rows = [str(w) for w, _v, _y in translate.deciding_values(m)]
        for text in ("spacing out of the plane", "in compression", "plate on the head"):
            assert any(text in r for r in rows), text
        a = analysis.run(_engine(m))[-1]
        wide = replace(m, bolt_properties=(replace(m.bolt_properties[0], spacing=2.0),))
        b = analysis.run(_engine(wide))[-1]
        assert max(abs(x - y) for x, y in zip(a.displacement, b.displacement)) > 1e-9
        # two bolts' worth every two metres is one every metre
        double = replace(wide, bolt_properties=(replace(
            wide.bolt_properties[0], diameter=None, area=2.0 * math.pi * 0.019 ** 2 / 4,
            capacity=200.0, bond_stiffness=2.0e5),))
        c = analysis.run(_engine(double))[-1]
        assert max(abs(x - y) for x, y in zip(a.displacement, c.displacement)) < 1e-12


class TestTheOperations:
    def test_each_one_step(self):
        ws = api.workspace()
        m = _models.tunnel(stages=2)
        pid = ws.add(Held(m)).id

        def c(op, **kw):
            return api.call(ws, op, project_id=pid, **kw)
        got = c("bolt_property_set", name="Swellex", kind="interface",
                values={"area": 2.0e-4, "bond_stiffness": 1.0e4, "bond_strength": 100.0,
                        "plate": False})
        assert got["property"] == "b1"
        assert c("bolt_add", property="b1", head=[1.0, 0.0], tail=[3.0, 0.0],
                 install="2")["bolt"] == 0
        row = c("bolt_pattern_add", property="b1", boundary="hole", spacing=math.pi / 2,
                length=1.0)
        assert row["bolts"] == [1, 2, 3, 4] and row["pattern"] == "p1"
        held = ws.get(pid).project.model
        assert held.bolts[0].installed == (False, True)
        assert held.bolt_properties[0].bond_strength == 100.0
        c("bolt_edit", bolt=0, remove="2", install="1", pull=20.0, pull_stage="2",
          pull_factor=0.0)
        b = ws.get(pid).project.model.bolts[0]
        assert b.installed == (True, False) and b.pull == 20.0 and b.pull_factors == (1.0, 0.0)
        c("bolt_ungroup", pattern="p1")
        assert {x.pattern for x in ws.get(pid).project.model.bolts} == {""}
        for _k in range(5):
            c("bolt_delete", bolt=0)
        c("bolt_property_delete", property="b1")
        assert ws.get(pid).project.model == m


class TestTheResults:
    def test_kept_and_read_per_bolt(self):
        m = translate.mesh(_bolted(md.INTERFACE, plate=False, spacing=1.5, bond_strength=500.0))
        m = ed.set_bolt(m, 0, pull=30.0)
        e = translate.to_engine(m)
        out = analysis.run(e)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "bolted.ogrfem2d"
            ogr_file.write(m, path)
            calc.calculate(m, path)
            opened = calc.open_results(path, m)
            r = opened.read_anyway()
            assert rb.tables(r, 0) == []
            kept = r.outcome(2)
            assert kept.bolt_forces == out[2].bolt_forces
            assert kept.bolt_displacements == out[2].bolt_displacements
            found = rb.tables(r, 2)
            assert len(found) == len(m.bolts)
            first = found[0]
            assert first.spacing == 1.5
            assert [x.n for x in first.bars] == [f[2] * 1.5 for f in out[2].bolt_forces[0].bars]
            assert first.bars[0].n > 0.0                                  # tension, the pull
            text = info.to_text(info.report(m, opened))
            assert "Bolts" in text and "Bolt 0" in text and "max N" in text
            ws = api.workspace(workdir=d)
            try:
                pid = api.call(ws, "project_open", path="bolted.ogrfem2d")["project_id"]
                got = api.call(ws, "bolt_forces", project_id=pid, bolt=0)
                assert len(got["bolts"]) == 1
                assert got["bolts"][0]["bars"][0]["N"] == first.bars[0].n
                assert api.call(ws, "bolt_forces", project_id=pid, stage="1")["bolts"] == []
            finally:
                ws.shutdown()
