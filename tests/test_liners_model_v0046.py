# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.46 (spec 013, part B: T6 to T10; D3, D7, D9, D13, D14) — the liners
in the model, the file, the translation, the operations, the results and
the report. The model is the tunnel of tests/_models.py: a hole of radius 1
in a square of rock, opened in the second stage, with a liner round the
whole hole installed in it.

Invariants protected:

* **the rules** (D14): a liner of a property that does not exist, on a span
  that is not, installed in two runs or in none, with a hinge that is not a
  vertex inside its span, and a property with bad numbers or a plastic
  component without a thickness, each refused with its site; liners in
  axisymmetry refused (D12);
* **the edits**: the stages of a liner changed without deleting it, the
  removal after the installation (D9); a property in use cannot go; a
  boundary with a liner goes only with its dependents; the stages inserted
  and deleted keep the liner's table; a moved vertex takes the hinge;
* **the file**: version 8 keeps everything; a file of version 7 is read
  without liners and written back as 8; **the fingerprint** of a model
  without liners is the one it had, and moves with a liner, its property,
  its stages or its hinges, not with their names;
* **the translation** (D3, D7, D9): the beams follow the nodes of the span
  in its order, two per side of a T6 with Euler-Bernoulli and one of three
  nodes with Timoshenko; a ring closes on its first node; every node has
  one rotation, shared, but a hinge gives each beam its own; the held ends
  hold the rotation of their node while the liner is installed; the beams
  are installed in the stages of their liner; a property without E is
  refused by its name, and an engine problem of a beam names its liner;
  what decides the result says the beam, the modulus and the layers (rule
  12); **rule 7**: the formulation moves the number;
* **the operations**, each one undo step, and their answers;
* **the results**: the forces of the liners kept in the ``.h5`` are those
  of the engine, and ``liner_forces`` gives them along each liner with N
  compression positive (the one place, ``conventions.user_axial``); the
  report has its section of liners.
"""
from __future__ import annotations

import tempfile
from dataclasses import replace
from pathlib import Path

import _lined as lined_tunnel
import _models
from ogr_fem2d import api
from ogr_fem2d.api.workspace import Held
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import fingerprint, liners, ogr_file, stages, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.report import info
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import liners as rl

CONCRETE = (md.LinerComponent(3.0e7, 0.2, 0.3),)


def _lined(formulation=md.EULER_BERNOULLI, nodes_per_element=6, install="2", **liner):
    m = _models.tunnel(stages=3)
    m = replace(m, assignments=(m.assignments[0],
                                replace(m.assignments[1], excavated=(False, True, True))),
                mesh_settings=replace(m.mesh_settings, nodes_per_element=nodes_per_element))
    m = ed.add_liner_property(m, None, name="Hormigón", formulation=formulation,
                              components=CONCRETE)
    m = ed.add_liner(m, "l1", md.Span("hole"), name="Anillo", **liner)
    return stages.set_liner_stages(m, 0, install)


def _rules(m):
    return [(p.rule, p.where) for p in md.problems(m)]


class TestTheRules:
    def test_a_good_model(self):
        assert _rules(_lined()) == []

    def test_each_is_caught(self):
        m = _lined()
        ln = m.liners[0]
        bad = {
            "property": replace(ln, property="nothing"),
            "span": replace(ln, span=md.Span("nothing")),
            "two runs": replace(ln, installed=(True, False, True)),
            "none": replace(ln, installed=(False, False, False)),
            "hinge": replace(ln, span=md.Span("hole", (1.0, 0.0), (-1.0, 0.0)),
                             hinges=((1.0, 0.0),)),
        }
        for what, liner in bad.items():
            found = _rules(replace(m, liners=(liner,)))
            assert found and all(r == "liner" for r, _w in found), (what, found)
            assert all("liner 0" in w for _r, w in found), (what, found)
        thin = md.LinerComponent(3.0e7, 0.2, area=0.3, inertia=0.002, tension=3000.0,
                                 compression=30000.0)
        for comps in ((md.LinerComponent(3.0e7, 0.2, -0.3),), (thin,)):
            p = replace(m.liner_properties[0], components=comps)
            found = _rules(replace(m, liner_properties=(p,)))
            assert [r for r, _w in found] == ["liner_property"], found
        axi = _rules(replace(m, analysis=md.AXISYMMETRIC))
        assert ("liner", "model") in axi

    def test_a_hinge_inside(self):
        m = _lined()
        ok = replace(m.liners[0], span=md.Span("hole", (1.0, 0.0), (-1.0, 0.0)),
                     hinges=((0.0, 1.0),))
        assert _rules(replace(m, liners=(ok,))) == []


class TestTheEdits:
    def test_the_stages(self):
        m = _lined()
        assert m.liners[0].installed == (False, True, True)
        out = stages.set_liner_stages(m, 0, "1", "3")
        assert out.liners[0].installed == (True, True, False)
        assert stages.liner_stages(out, 0) == ("1", "3")
        try:
            stages.set_liner_stages(m, 0, "3", "2")
        except md.ModelError as err:
            assert err.problems[0].rule == "liner"
        else:
            raise AssertionError("taken out before it is installed")
        more = stages.insert_stage(m, 3, "4")
        assert more.liners[0].installed == (False, True, True, True)
        assert stages.delete_stage(more, "2").liners[0].installed == (False, True, True)

    def test_what_is_in_use(self):
        m = _lined()
        for fn in (lambda: ed.delete_liner_property(m, "l1"),
                   lambda: ed.delete_boundary(m, "hole")):
            try:
                fn()
            except md.ModelError as err:
                assert "liner 0" in str(err)
            else:
                raise AssertionError("refused nothing")
        assert ed.delete_boundary(m, "hole", with_dependents=True).liners == ()
        gone = ed.delete_liner(m, 0)
        assert gone.liners == () and ed.delete_liner_property(gone, "l1").liner_properties == ()

    def test_a_moved_vertex_takes_the_hinge(self):
        m = _lined()
        m = replace(m, liners=(replace(m.liners[0], span=md.Span("ext", (-10.0, -10.0),
                                                                 (10.0, 10.0)),
                                       hinges=((10.0, -10.0),)),))
        assert _rules(m) == []
        moved = ed.move_vertex(m, (10.0, -10.0), (10.5, -10.0))
        assert moved.liners[0].hinges == ((10.5, -10.0),)
        assert moved.liners[0].span.start == (-10.0, -10.0)


class TestTheFile:
    def test_version_8_keeps_it_and_7_is_read(self):
        m = _lined(hinges=(), fixed_start=True)
        d = ogr_file.to_dict(m)
        assert d["format_version"] == ogr_file.FORMAT_VERSION       # 9 since spec 014
        back = ogr_file.from_dict(d)
        assert back.liners == m.liners and back.liner_properties == m.liner_properties
        old = ogr_file.to_dict(_models.tunnel())
        for key in ("liner_properties", "liners", "bolt_properties", "bolts"):
            old.pop(key)
        old["format_version"] = 7
        read = ogr_file.from_dict(old)
        assert read.liners == () and read.liner_properties == ()
        assert ogr_file.to_dict(read)["format_version"] == ogr_file.FORMAT_VERSION

    def test_the_fingerprint(self):
        bare = _models.tunnel()
        before = fingerprint.model_fingerprint(bare)
        with_table = replace(bare, liner_properties=())
        assert fingerprint.model_fingerprint(with_table) == before
        m = _lined()
        base = fingerprint.model_fingerprint(m)
        renamed = replace(m, liners=(replace(m.liners[0], name="otro"),),
                          liner_properties=(replace(m.liner_properties[0], name="x",
                                                    color="#000000"),))
        assert fingerprint.model_fingerprint(renamed) == base
        for changed in (stages.set_liner_stages(m, 0, "3"),
                        replace(m, liner_properties=(replace(m.liner_properties[0],
                                                             formulation=md.TIMOSHENKO),)),
                        replace(m, liners=(replace(m.liners[0], fixed_end=True),))):
            assert fingerprint.model_fingerprint(changed) != base


def _engine(m):
    return translate.to_engine(translate.mesh(m))


class TestTheTranslation:
    def test_the_beams_follow_the_span(self):
        for formulation, per_side in ((md.EULER_BERNOULLI, 2), (md.TIMOSHENKO, 1)):
            m = translate.mesh(_lined(formulation))
            e = translate.to_engine(m)
            ctx = translate.context(m)
            nodes = liners.span_nodes(ctx, md.Span("hole"))
            assert nodes[0] == nodes[-1]                       # a ring
            sides = (len(nodes) - 1) // 2
            assert len(e.beams) == per_side * sides
            chain = [n for b in e.beams for n in b.nodes[:-1]] + [e.beams[-1].nodes[-1]]
            assert chain == nodes
            # one rotation per node, shared: the ring closes on the first
            assert e.n_rotations == len(nodes) - 1
            assert e.beams[0].rotations[0] == e.beams[-1].rotations[-1]
            assert [s.beams_active[0] for s in e.stages] == [False, True, True]

    def test_the_hinge_and_the_held_ends(self):
        m = _lined()
        half = replace(m.liners[0], span=md.Span("hole", (1.0, 0.0), (-1.0, 0.0)),
                       hinges=((0.0, 1.0),), fixed_start=True)
        m = translate.mesh(replace(m, liners=(half,)))
        e = translate.to_engine(m)
        top = translate.context(m).node_of((0.0, 1.0))
        at = [b.rotations[b.nodes.index(top)] for b in e.beams if top in b.nodes]
        assert len(at) == 2 and at[0] != at[1]
        first = e.beams[0].rotations[0]
        assert [s.rotation_restraints for s in e.stages] == [(), (first,), (first,)]

    def test_what_is_refused_and_named(self):
        m = _lined()
        p = replace(m.liner_properties[0], components=(md.LinerComponent(None, 0.2, 0.3),))
        try:
            _engine(replace(m, liner_properties=(p,)))
        except md.ModelError as err:
            assert "liner property 'l1'" in str(err) and "E or nu" in str(err)
        else:
            raise AssertionError("a property without E was translated")
        problem = em.Problem("beam", "beam 3", "x")
        ctx = translate.context(translate.mesh(m))
        named = translate._name_engine_problem(problem, ctx, (0,) * 10)
        assert "liner 0 (Anillo)" in named.where

    def test_what_decides_and_rule_7(self):
        m = _lined()
        rows = [str(w) for w, _v, _y in translate.deciding_values(m)]
        assert any("liner property 'l1': the beam" in r for r in rows)
        assert any("modulus of its components" in r for r in rows)
        assert not any("layers" in r for r in rows)               # no plastic component
        plastic = replace(m, liner_properties=(replace(m.liner_properties[0], components=(
            md.LinerComponent(3.0e7, 0.2, 0.3, tension=3000.0, compression=30000.0),)),))
        assert any("layers" in str(w) for w, _v, _y in translate.deciding_values(plastic))
        a = analysis.run(_engine(m))[-1]
        b = analysis.run(_engine(replace(m, liner_properties=(
            replace(m.liner_properties[0], formulation=md.TIMOSHENKO),))))[-1]
        assert max(abs(x - y) for x, y in zip(a.displacement, b.displacement)) > 1e-9


class TestTheOperations:
    def test_each_one_step(self):
        ws = api.workspace()
        m = _models.tunnel(stages=2)
        pid = ws.add(Held(m)).id

        def c(op, **kw):
            return api.call(ws, op, project_id=pid, **kw)
        got = c("liner_property_set", name="Gunita", formulation="timoshenko", layers=20,
                components=[{"E": 3.0e7, "nu": 0.2, "thickness": 0.2, "tension": 3000.0,
                             "compression": 30000.0, "unit_weight": 24.0}])
        assert got["property"] == "l1"
        assert c("liner_add", property="l1", boundary="hole", name="Anillo",
                 install="2")["liner"] == 0
        held = ws.get(pid).project.model
        assert held.liners[0].installed == (False, True)
        assert held.liner_properties[0].components[0].unit_weight == 24.0
        c("liner_edit", liner=0, remove="2", install="1", fixed_end=True)
        assert ws.get(pid).project.model.liners[0].installed == (True, False)
        assert ws.get(pid).project.model.liners[0].fixed_end
        c("liner_edit", liner=0, remove=None)
        assert ws.get(pid).project.model.liners[0].installed == (True, True)
        c("liner_delete", liner=0)
        c("liner_property_delete", property="l1")
        assert ws.get(pid).project.model == m


class TestTheResults:
    def test_kept_and_read_along_the_liners(self):
        m = translate.mesh(_lined())
        e = translate.to_engine(m)
        out = analysis.run(e)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "lined.ogrfem2d"
            ogr_file.write(m, path)
            calc.calculate(m, path)
            opened = calc.open_results(path, m)
            r = opened.read_anyway()
            assert rl.rows(r, 0) == []
            kept = r.outcome(2)
            assert kept.beam_forces == out[2].beam_forces
            assert kept.rotations == out[2].rotations
            rows = rl.rows(r, 2)
            assert len(rows) == len(e.beams)
            # D17: the rows read N and V at the vertices in the axes of the bisector
            raw = [f.ends for f in out[2].beam_forces]
            xy = [[e.nodes[n] for n in b.nodes] for b in e.beams]
            turned = rl.at_vertices(xy, raw, closed=True)
            assert [(x.n_start, x.v_start, x.m_start, x.n_end, x.v_end, x.m_end)
                    for x in rows] == [(-a[0], a[1], a[2], -a[3], a[4], a[5]) for a in turned]
            # where no force acts at the node, both beams read the same section there; in the
            # axes of each chord they do not (the arc of case 026, Euler-Bernoulli)
            arc = lined_tunnel.arc_beam(12, md.EULER_BERNOULLI)
            ends = [f.ends for f in analysis.run(arc)[0].beam_forces]
            pts = [[arc.nodes[n] for n in b.nodes] for b in arc.beams]
            same = rl.at_vertices(pts, ends)
            for a, b in zip(same, same[1:]):
                assert abs(a[3] - b[0]) < 1e-9 * 80 and abs(a[4] - b[1]) < 1e-9 * 80
            assert max(abs(a[4] - b[1]) for a, b in zip(ends, ends[1:])) > 1.0
            straight = rl.at_vertices([[(0.0, 0.0), (1.0, 0.0)], [(1.0, 0.0), (2.0, 0.0)]],
                                      [(1.0, 2.0, 3.0, 4.0, 5.0, 6.0), (7.0, 8.0, 9.0, 1.0, 2.0, 3.0)])
            assert straight == [(1.0, 2.0, 3.0, 4.0, 5.0, 6.0), (7.0, 8.0, 9.0, 1.0, 2.0, 3.0)]
            assert rows[0].n_start > 0                                        # compression
            assert abs(rows[-1].s_end - 6.2832) < 0.01                      # round the ring
            text = info.to_text(info.report(m, opened))
            assert "Liners" in text and "Liner 0 (Anillo)" in text and "max |N|" in text
            ws = api.workspace(workdir=d)
            try:
                pid = api.call(ws, "project_open", path="lined.ogrfem2d")["project_id"]
                got = api.call(ws, "liner_forces", project_id=pid, liner=0)
                assert len(got["rows"]) == len(e.beams)
                assert got["rows"][0]["N_start"] == rows[0].n_start
                assert got["extremes"]["0"]["beams"] == len(e.beams)
                assert api.call(ws, "liner_forces", project_id=pid, stage="1")["rows"] == []
            finally:
                ws.shutdown()
