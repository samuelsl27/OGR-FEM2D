# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.126 (spec 028, part C, T9 and T10) — the dynamic analysis in the model:
its rules, its translation, its file and its fingerprint.

Invariants protected:

* **the translation**: a column falling by its weight, drawn, meshed and
  calculated, is the engine's (and the closed form, tests/_dynamics_028.py);
  the dynamic boundaries take the place of the restraints of their span in
  the dynamic stages only, and an imposed motion that of its component; the
  steps are the fewest none longer than the step of the settings; the
  ground has the mass of its unit weight whether or not its weight acts;
  two spans of one lateral are one free field; the tied nodes are paired by
  their elevation, and refused when they are not;
* **every rule** of D19 and of what is defined, each with its words;
* **the edits** keep the spans and the vertices of the dynamics when a
  vertex moves, and say what depends on a boundary; a stage inserted or
  deleted keeps one flag per stage;
* **the file** (version 25): back to the same model and the same bytes; a
  file of version 24 has none; a wrong type is refused;
* **the fingerprint**: a model with no dynamic stage has the one it had, with
  whatever is defined; with one, every setting, function, load, boundary and
  history point moves it, and no name does;
* **a record** (D17): the two layouts, the units converted once, and what is
  said of it;
* **the elements in a wave** (D24).

Mutations (v0.0.126, by a script, each makes a test fail): (1) the
restraints of the span kept under an absorbing boundary; (2) the mass of a
ground whose weight does not act, nought; (3) the steps rounded down; (4)
cm/s2 as m/s2; (5) the dynamics always in the fingerprint; (6) the second
lateral paired in the reverse order.
"""
from __future__ import annotations

import json
import math
from dataclasses import replace

import numpy as np

import _dynamics_028 as ref
import _format
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.model import dynamic as mdy
from ogr_fem2d.model import edit, fingerprint, ogr_file, stages, translate
from ogr_fem2d.model import model as md

W, H = 2.0, 10.0
BASE = md.Span("e", (0.0, 0.0), (W, 0.0))
RIGHT = md.Span("e", (W, 0.0), (W, H))
TOP = md.Span("e", (W, H), (0.0, H))
LEFT = md.Span("e", (0.0, H), (0.0, 0.0))


def column(weight=True, n=10, stages_=("1",), **dynamics) -> md.Model:
    """A column 2 x 10 m, its last stage dynamic, its laterals held in x."""
    ext = md.Boundary("e", md.EXTERNAL, ((0.0, 0.0), (W, 0.0), (W, H), (0.0, H)), True,
                      tuple(md.SegmentAttr(k, divisions=d)
                            for k, d in ((0, 2), (1, n), (2, 2), (3, n))))
    mat = md.Material("m1", "Suelo", E=50000.0, nu=0.0, unit_weight=20.0,
                      initial_loading=md.BODY_FORCE if weight else md.NO_LOADING)
    m = md.Model(boundaries=(ext,), materials=(mat,),
                 stages=tuple(md.Stage(s, s) for s in stages_),
                 assignments=(md.Assignment((1.0, 5.0), "m1", (False,) * len(stages_)),))
    m = edit.add_condition(m, md.X, span=RIGHT)
    m = edit.add_condition(m, md.X, span=LEFT)
    m = edit.add_condition(m, md.FREE, span=TOP)
    m = edit.set_dynamics(m, **{"time_step": 1e-3, **dynamics})
    return stages.set_stage_dynamic(m, stages_[-1], True, 0.1)


def engine(m):
    return translate.to_engine(translate.mesh(m))


def refused(fn, *words):
    try:
        fn()
    except (md.ModelError, ogr_file.FileFormatError, ValueError) as err:
        for w in words:
            assert w in str(err), (w, str(err))
        return str(err)
    raise AssertionError(f"accepted; expected {words}")


def rules(m) -> str:
    return " | ".join(f"{p.where}: {p.message}" for p in md.problems(m) if p.rule == "dynamic")


class TestTheTranslation:
    def test_the_column_that_falls(self):
        m = edit.add_history_points(column(), [(1.0, H)], "cabeza")
        m = stages.set_stage_dynamic(m, "1", True, 0.3)
        o = analysis.run(engine(m), RUST)[-1].dynamic
        exact = np.array([ref.column_top(t) for t in o.times])
        assert len(o.times) == 301 and abs(o.records[0, :, 1] - exact).max() < 5e-3 * 0.04

    def test_the_steps(self):
        assert [mdy.steps_of(1.0, s) for s in (0.1, 0.3, 2.0, 0.1 + 1e-12)] == [10, 4, 1, 10]
        e = engine(replace(column(), dynamics=replace(column().dynamics, time_step=0.03)))
        assert e.stages[0].steps == 4 and e.stages[0].dynamic.duration == 0.1
        assert e.stages[0].regularized is None and e.stages[0].factors is None

    def test_the_clock_of_several_stages(self):
        m = column(stages_=("a", "b", "c"))
        m = stages.set_stage_dynamic(m, "c", True, 0.5)
        m = stages.set_stage_dynamic(m, "b", True, 0.2)
        assert mdy.stage_times(m) == (None, (0.0, 0.2), (0.2, 0.3))
        e = engine(m)
        assert e.stages[0].dynamic is None and e.stages[2].dynamic.start == 0.2

    def test_the_mass_without_the_weight(self):
        for weight in (True, False):
            mat = engine(column(weight)).materials[0]
            assert (mat.unit_weight, mat.inertia) == ((20.0, None) if weight else (0.0, 20.0))
        still = replace(column(False), stages=(md.Stage("1"),))
        assert engine(still).materials[0].inertia is None

    def test_the_boundaries_in_place_of_the_restraints(self):
        m = column(stages_=("a", "b"))
        for span, kind in ((BASE, md.DYN_ABSORBING), (LEFT, md.DYN_FREE_FIELD),
                           (RIGHT, md.DYN_FREE_FIELD)):
            m = edit.add_dynamic_boundary(m, kind, span=span)
        e = engine(m)
        assert len(e.stages[0].restraints) > 20 and e.stages[1].restraints == ()
        d = e.stages[1].dynamic
        assert len(d.absorbing) == 2 and [len(f.sides) for f in d.free_fields] == [10, 10]
        # not in a stage where it is not active
        off = edit.set_dynamic_boundary(m, 0, active=(True, False))
        held = {r.node for r in engine(off).stages[1].restraints}
        assert len(held) == 5                                    # the base: 2 T6 sides

    def test_one_lateral_in_two_spans_is_one_free_field(self):
        m = column()
        m = edit.insert_vertex(m, "e", 1, (W, 4.0)) if False else replace(m, boundaries=(
            replace(m.boundaries[0], vertices=((0.0, 0.0), (W, 0.0), (W, 4.0), (W, H), (0.0, H)),
                    segments=tuple(md.SegmentAttr(k, divisions=d) for k, d in (
                        (0, 2), (1, 4), (2, 6), (3, 2), (4, 10)))),))
        for span in (md.Span("e", (W, 0.0), (W, 4.0)), md.Span("e", (W, 4.0), (W, H)), LEFT):
            m = edit.add_dynamic_boundary(m, md.DYN_FREE_FIELD, span=span)
        d = engine(m).stages[0].dynamic
        assert sorted(len(f.sides) for f in d.free_fields) == [10, 10]

    def test_the_motions_and_the_loads(self):
        m = edit.set_time_function(column(), "f", kind="harmonic", amplitude=2.0, frequency=5.0)
        m = edit.add_dynamic_load(m, md.DYN_ACCELERATION, "f", span=BASE, x=0.5)
        m = edit.add_dynamic_load(m, md.DYN_TRACTION, "f", span=TOP, normal=10.0, x=1.0)
        m = edit.add_dynamic_load(m, md.DYN_FORCE, "f", vertex=(W, H), y=-3.0)
        m = edit.add_dynamic_boundary(m, md.DYN_NODE, vertex=(0.0, H), kx=5.0, cy=2.0, mass=0.1)
        s = engine(m).stages[0]
        d = s.dynamic
        assert len(d.motions) == 5 and {x.component for x in d.motions} == {0}
        assert all(x.factor == 0.5 and x.function.amplitude == 2.0 for x in d.motions)
        base = [r for r in s.restraints if r.node in {x.node for x in d.motions}]
        assert len(base) == 5 and all(r.y and not r.x for r in base)      # only the one it moves
        # a pressure pushes into the ground: a compression, the engine's normal traction < 0
        assert {f.start for f in d.side_forces if f.normal} == {(-10.0, 0.0)}
        assert {f.start for f in d.side_forces if not f.normal} == {(1.0, 0.0)}
        assert (d.forces[0].fx, d.forces[0].fy) == (0.0, -3.0)
        x = d.node_elements[0]
        assert (x.spring, x.damper, x.mass) == ((5.0, 0.0), (0.0, 2.0), 0.1)

    def test_the_waves_and_their_medium(self):
        m = edit.set_time_function(column(), "f", points=((0, 0), (0.05, 1), (0.1, 0)))
        m = edit.add_dynamic_boundary(m, md.DYN_ABSORBING, span=BASE, medium_cl=2000.0,
                                      medium_ct=1000.0, medium_weight=25.0)
        m = edit.add_dynamic_load(m, md.DYN_WAVE_VELOCITY, "f", span=BASE, x=1.0, outcrop=False)
        d = engine(m).stages[0].dynamic
        assert {a.medium for a in d.absorbing} == {(2000.0, 1000.0, 25.0)}
        assert {(w.drives, w.outcrop, w.motion) for w in d.inputs} == {
            ("velocity", False, (1.0, 0.0))}
        assert "not an absorbing boundary" in refused(
            lambda: engine(edit.set_dynamic_load(m, 0, span=TOP)))

    def test_the_tied_laterals(self):
        m = column()
        for span in (LEFT, RIGHT):
            m = edit.add_dynamic_boundary(m, md.DYN_TIED, span=span)
        m = translate.mesh(m)
        e = translate.to_engine(m)
        xy = m.mesh.nodes
        assert len(e.stages[0].tied) == 21
        assert all(xy[a][1] == xy[b][1] and (xy[a][0], xy[b][0]) == (0.0, W)
                   for a, b in e.stages[0].tied)
        assert all(r.node not in {n for p in e.stages[0].tied for n in p} or xy[r.node][1] == 0.0
                   for r in e.stages[0].restraints)
        uneven = replace(m, boundaries=(replace(m.boundaries[0], segments=tuple(
            replace(s, divisions=8) if s.index == 3 else s for s in m.boundaries[0].segments)),))
        refused(lambda: engine(uneven), "same", "divisions")
        refused(lambda: engine(edit.delete_dynamic_boundary(m, 1)), "two laterals")

    def test_the_rayleigh_of_two_frequencies(self):
        m = column(damping=md.DAMPING_FREQUENCIES, f1=2.0, f2=8.0, ratio=0.05)
        d = engine(m).stages[0].dynamic
        w1, w2 = 4 * math.pi, 16 * math.pi
        assert abs(d.alpha - 0.1 * w1 * w2 / (w1 + w2)) < 1e-12
        assert abs(d.beta - 0.1 / (w1 + w2)) < 1e-15

    def test_the_natural_frequencies(self):
        got = mdy.natural_frequencies(translate.mesh(column()), "1", 2)
        c = math.sqrt(50000.0 * 9.81 / 20.0)
        assert abs(got.frequencies[0] / (c / 40.0) - 1.0) < 1e-4

    def test_a_history_point_outside(self):
        refused(lambda: engine(edit.add_history_points(column(), [(5.0, 5.0)])), "not in the "
                                                                                "active ground")


class TestTheRules:
    def test_of_the_stages(self):
        m = column(stages_=("a", "b"))
        assert rules(m) == ""
        assert "a static stage after" in rules(replace(m, stages=(
            replace(m.stages[1], id="a"), replace(m.stages[0], id="b"))))
        for t in (None, 0.0, -1.0):
            assert "needs the time of its end" in rules(replace(m, stages=(
                m.stages[0], replace(m.stages[1], time=t))))
        assert "step of time" in rules(replace(m, dynamics=md.Dynamics()))
        assert "one or the other" in rules(replace(m, stages=(
            m.stages[0], replace(m.stages[1], consolidation=True))))

    def test_what_does_not_go_with_it(self):
        m = column(stages_=("a", "b"))
        for other, word in (
                (replace(m, flow=replace(m.flow, transient=True)), "transient"),
                (replace(m, materials=(replace(m.materials[0], drainage=md.UNDRAINED),)),
                 "undrained"),
                (replace(m, default_restraint=md.INFINITE), "infinite"),
                (replace(m, ssr=replace(m.ssr, active=True)), "strength reduction is static"),
                (replace(m, materials=(replace(m.materials[0], unit_weight=0.0,
                                               initial_loading=md.NO_LOADING),)),
                 "needs a unit weight")):
            assert word in rules(other), word
        # a model with them and no dynamic stage is as it was
        still = replace(m, stages=tuple(replace(s, dynamic=False, time=None) for s in m.stages),
                        materials=(replace(m.materials[0], drainage=md.UNDRAINED),))
        assert rules(still) == ""

    def test_of_the_settings(self):
        for kw, word in ((dict(beta=0.2), "18.52"), (dict(gamma=0.4), "18.52"),
                         (dict(time_step=0.0), "> 0 s"), (dict(damping="other"), "damping"),
                         (dict(alpha=-1.0), "not negative"), (dict(f1=5.0, f2=2.0), "f1 < f2"),
                         (dict(ratio=1.0), "ratio"), (dict(gravity=0.0), "gravity"),
                         (dict(vx0=math.inf), "velocity")):
            refused(lambda: edit.set_dynamics(column(), **kw), word)
        refused(lambda: edit.set_dynamics(column(), loads=()), "loads")

    def test_of_the_functions_and_the_loads(self):
        m = edit.set_time_function(column(), "f")
        refused(lambda: edit.set_time_function(m, "g", points=((1, 0), (2, 0))), "t = 0")
        refused(lambda: edit.set_time_function(m, "g", kind="harmonic", frequency=0.0),
                "frequency")
        K = md
        for args, kw, word in (
                ((K.DYN_FORCE, "f"), dict(span=TOP, x=1.0), "at a vertex"),
                ((K.DYN_FORCE, "g"), dict(vertex=(W, H), x=1.0), "does not exist"),
                ((K.DYN_FORCE, "f"), dict(vertex=(W, H)), "does nothing"),
                ((K.DYN_FORCE, "f"), dict(vertex=(W, 5.0), x=1.0), "not a vertex"),
                ((K.DYN_TRACTION, "f"), dict(vertex=(W, H), x=1.0), "on a span"),
                ((K.DYN_VELOCITY, "f"), dict(span=BASE, x=1.0, normal=1.0), "only a traction"),
                ((K.DYN_VELOCITY, "f"), dict(span=BASE), "does nothing"),
                ((K.DYN_WAVE_VELOCITY, "f"), dict(vertex=(W, H), x=1.0), "through a span"),
                (("other", "f"), dict(span=BASE, x=1.0), "is not one of"),
                ((K.DYN_VELOCITY, "f"), dict(x=1.0), "one of the two")):
            refused(lambda: edit.add_dynamic_load(m, *args, **kw), word)
        # a motion of nought is a support held by it: it does something
        edit.add_dynamic_load(m, K.DYN_VELOCITY, "f", span=BASE, x=0.0)
        used = edit.add_dynamic_load(m, K.DYN_VELOCITY, "f", span=BASE, x=1.0)
        refused(lambda: edit.delete_time_function(used, "f"), "follow it")
        assert edit.delete_time_function(edit.delete_dynamic_load(used, 0), "f").dynamics \
            .functions == ()

    def test_of_the_boundaries(self):
        m = column()
        for kind, kw, word in (
                (md.DYN_ABSORBING, dict(vertex=(W, H)), "at a vertex"),
                (md.DYN_NODE, dict(span=TOP, kx=1.0), "at a vertex"),
                (md.DYN_NODE, dict(vertex=(W, H)), "does nothing"),
                (md.DYN_NODE, dict(vertex=(W, H), kx=-1.0), "not negative"),
                (md.DYN_ABSORBING, dict(span=TOP, kx=1.0), "only go at a vertex"),
                (md.DYN_FREE_FIELD, dict(span=LEFT, medium_cl=1.0), "only an absorbing"),
                (md.DYN_ABSORBING, dict(span=BASE, medium_cl=100.0), "three numbers"),
                (md.DYN_ABSORBING, dict(span=BASE, medium_cl=100.0, medium_ct=200.0,
                                        medium_weight=20.0), "the first the larger"),
                ("other", dict(span=BASE), "is not one of")):
            refused(lambda: edit.add_dynamic_boundary(m, kind, **kw), word)
        twice = edit.add_dynamic_boundary(edit.add_dynamic_boundary(
            m, md.DYN_ABSORBING, span=BASE), md.DYN_ABSORBING, span=BASE)
        refused(lambda: engine(twice), "shares a side")


class TestTheEdits:
    def _full(self):
        m = edit.set_time_function(column(stages_=("a", "b")), "f")
        m = edit.add_dynamic_load(m, md.DYN_FORCE, "f", vertex=(W, H), x=1.0)
        m = edit.add_dynamic_boundary(m, md.DYN_ABSORBING, span=BASE)
        return edit.add_history_line(m, (0.0, 0.0), (0.0, H), 3, "eje")

    def test_a_vertex_that_moves(self):
        m = edit.move_vertex(self._full(), (W, H), (W, 12.0))
        assert m.dynamics.loads[0].vertex == (W, 12.0)
        m = edit.move_vertex(m, (W, 0.0), (3.0, 0.0))
        assert m.dynamics.boundaries[0].span.end == (3.0, 0.0)

    def test_what_depends_on_a_boundary(self):
        m = self._full()
        said = refused(lambda: edit.delete_boundary(m, "e"), "dynamic load 0")
        assert "dynamic boundary 0" in said
        out = edit.delete_boundary(m, "e", with_dependents=True)
        assert out.dynamics.loads == () and out.dynamics.boundaries == ()
        assert len(out.dynamics.points) == 3 and len(out.dynamics.functions) == 1

    def test_a_stage_more_and_one_less(self):
        m = stages.insert_stage(self._full(), 1, "n")
        assert all(len(x.active) == 3 for x in m.dynamics.loads + m.dynamics.boundaries)
        m = stages.delete_stage(m, "n")
        assert all(len(x.active) == 2 for x in m.dynamics.loads + m.dynamics.boundaries)
        assert stages.set_stage_dynamic(m, "b", False).stages[1].time is None

    def test_the_points(self):
        m = self._full()
        assert [(p.point, p.name) for p in m.dynamics.points] == [
            ((0.0, 0.0), "eje 1"), ((0.0, 5.0), "eje 2"), ((0.0, 10.0), "eje 3")]
        assert len(edit.delete_history_point(m, 1).dynamics.points) == 2
        refused(lambda: edit.add_history_line(m, (0, 0), (1, 1), 11), "2 to 10")


def everything() -> md.Model:
    m = column(stages_=("a", "b"), damping=md.DAMPING_FREQUENCIES, lumped=True, vx0=0.5,
               gamma=0.6, beta=0.3025)
    m = edit.set_time_function(m, "f", name="registro", points=((0, 0), (0.1, 1.5), (0.2, 0)))
    m = edit.set_time_function(m, "g", kind="harmonic", frequency=3.5, phase=90.0, cycles=0.5,
                               delay=0.01, amplitude=2.0)
    m = edit.add_dynamic_boundary(m, md.DYN_ABSORBING, span=BASE, medium_cl=2000.0,
                                  medium_ct=1000.0, medium_weight=25.0, name="roca")
    m = edit.add_dynamic_boundary(m, md.DYN_NODE, vertex=(0.0, H), kx=5.0, cy=2.0, mass=0.1)
    m = edit.add_dynamic_load(m, md.DYN_WAVE_ACCELERATION, "f", span=BASE, x=1.0, outcrop=False,
                              name="sismo")
    m = edit.add_dynamic_load(m, md.DYN_FORCE, "g", vertex=(W, H), y=-3.0, active=(True, False))
    return edit.add_history_points(m, [(1.0, H)], "cabeza")


class TestTheFile:
    def test_back_to_the_same(self):
        m = everything()
        text = ogr_file.dumps(m)
        d = json.loads(text)
        assert d["format_version"] == ogr_file.FORMAT_VERSION == 30
        assert d["stages"][1]["dynamic"] is True and d["dynamics"]["loads"][0]["outcrop"] is False
        back = ogr_file.loads(text)
        assert back == m and ogr_file.dumps(back) == text

    def test_a_version_24_has_none(self):
        m = replace(column(), dynamics=md.Dynamics(), stages=(md.Stage("1", "1"),))
        d = _format.without_25(json.loads(ogr_file.dumps(m)))
        d["format_version"] = 24
        assert ogr_file.loads(json.dumps(d)) == m
        d = json.loads(ogr_file.dumps(everything()))
        d["format_version"] = 24
        refused(lambda: ogr_file.loads(json.dumps(d)), "dynamics")

    def test_a_wrong_type(self):
        for path, value in ((("time_step",), "much"), (("lumped",), 1), (("functions", 0, "points"),
                                                                        [[0]]),
                            (("loads", 0, "x"), "1"), (("boundaries", 0, "active"), [True]),
                            (("points", 0, "name"), 3)):
            d = json.loads(ogr_file.dumps(everything()))
            at = d["dynamics"]
            for k in path[:-1]:
                at = at[k]
            at[path[-1]] = value
            refused(lambda: ogr_file.loads(json.dumps(d)), str(path[0]))


class TestTheFingerprint:
    def test_out_without_a_dynamic_stage(self):
        f = fingerprint.model_fingerprint
        still = replace(everything(), stages=(md.Stage("a", "a"), md.Stage("b", "b")))
        assert f(still) == f(replace(still, dynamics=md.Dynamics()))
        assert f(everything()) != f(still)

    def test_everything_moves_it_but_the_names(self):
        f = fingerprint.model_fingerprint
        m = everything()
        base = f(m)
        d = m.dynamics
        changes = [dict(time_step=2e-3), dict(gamma=0.5, beta=0.25), dict(ratio=0.02),
                   dict(lumped=False), dict(gravity=9.80665), dict(vy0=1.0),
                   dict(functions=(replace(d.functions[0], points=((0, 0), (0.1, 1.6), (0.2, 0))),
                                   d.functions[1])),
                   dict(loads=(replace(d.loads[0], outcrop=True), d.loads[1])),
                   dict(loads=(d.loads[0], replace(d.loads[1], active=(True, True)))),
                   dict(boundaries=(replace(d.boundaries[0], medium_ct=900.0), d.boundaries[1])),
                   dict(points=())]
        for kw in changes:
            assert f(replace(m, dynamics=replace(d, **kw))) != base, kw
        assert f(stages.set_stage_dynamic(m, "b", True, 0.2)) != base
        # the ids by their place, and no name
        renamed = replace(d, functions=(replace(d.functions[0], id="z", name="otro"),
                                        d.functions[1]),
                          loads=(replace(d.loads[0], function="z", name=""), d.loads[1]),
                          boundaries=(replace(d.boundaries[0], name=""), d.boundaries[1]),
                          points=(replace(d.points[0], name="x"),))
        assert f(replace(m, dynamics=renamed)) == base


class TestTheRecords:
    def test_the_two_layouts_and_the_units(self):
        text = "Station X\n# a comment\n0.00 10\n0.01 -20\n0.02, 5\n"
        pts, notes = mdy.read_record(text, "acceleration", "cm/s2")
        assert [t for t, _v in pts] == [0.0, 0.01, 0.02]
        assert np.allclose([v for _t, v in pts], [0.1, -0.2, 0.05], rtol=1e-15)
        assert any("starts at 0.1" in n for n in notes)
        one, _n = mdy.read_record("10\n-20\n5\n", "acceleration", "cm/s2", 0.01)
        assert one == pts
        g, _n = mdy.read_record("0\n1\n", "acceleration", "g", 0.01)
        assert g[1][1] == 9.80665
        assert mdy.read_record("0 0\n1 5\n", "displacement", "mm")[0][1] == (1.0, 0.005)

    def test_what_is_said_of_it(self):
        _p, notes = mdy.read_record("1.0 0\n1.1 2\n1.3 0\n1.4 0\n", "acceleration", "m/s2")
        said = " ".join(notes)
        assert "from 0.1 to 0.2 s" in said and "starts at 1 s" in said
        assert "a velocity of 0.3 m/s" in said
        _p, clean = mdy.read_record("0 0\n0.1 2\n0.2 0\n0.3 -2\n0.4 0\n", "acceleration", "m/s2")
        assert clean == []

    def test_what_is_no_record(self):
        for text, dt, word in (("nothing", None, "no numbers"), ("1\n2\n", None, "interval"),
                               ("0 1\n0 2\n", None, "do not increase"), ("0 1\n", None, "two"),
                               ("1\n", 0.1, "two")):
            refused(lambda: mdy.read_record(text, "velocity", "m/s", dt), word)
        refused(lambda: mdy.read_record("0 1", "velocity", "g"), "unit")


class TestTheWaves:
    def test_the_elements_in_one(self):
        m = edit.set_time_function(column(time_step=0.005), "f", kind="harmonic", frequency=20.0)
        assert mdy.wave_check(m) is None                                # nothing follows it
        m = translate.mesh(edit.add_dynamic_load(m, md.DYN_VELOCITY, "f", span=BASE, x=1.0))
        got = mdy.wave_check(m)
        ct = math.sqrt(25000.0 * 9.81 / 20.0)
        assert got["frequency"] == 20.0 and abs(got["steps"] - 10.0) < 1e-9
        sides = [math.dist(m.mesh.nodes[e[a]], m.mesh.nodes[e[(a + 1) % 3]])
                 for e in m.mesh.elements for a in range(3)]
        assert abs(got["fewest"] - ct / 20.0 / max(sides)) < 1e-9
