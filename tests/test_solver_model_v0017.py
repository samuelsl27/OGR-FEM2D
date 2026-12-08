# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.17 (spec 007, T11 and T12; D9) — the settings of the solution in the
model, in its file and in their operation.

Invariants protected:

* **the defaults of the model are the engine's**, those of the study of T7
  (``engine.model.Stage``): a model that says nothing is solved as before;
* **the file keeps them, and a file of before is read with the defaults**:
  version 2 always writes ``solver`` with its values (rule 12), and saving
  and opening is an identity in the three ways of stepping a stage; a file
  of version 1 (the validation cases 005 to 007 are files of the v0.0.15)
  has no such key, is read with the defaults and is written back as version
  2; a version 1 with the key, a version 2 without it, or a value of
  another type is refused by name;
* **the fingerprint of the model changes with each setting** (they move the
  number: the results calculated with others are stale), and comes back
  with it;
* **each setting reaches the engine's ``Stage``**: with a plastic law, the
  seven of them; in a model whose materials are all elastic, the stages are
  solved in one step whatever the model says (spec 007, T7, decision of the
  owner) and the rest reach it;
* **the settings of the model move the number** (rule 7): the rigid strip
  of case 008 on the coarse mesh of its study, solved with what the
  translation gives the engine for two models that differ in one setting;
* **what goes with the result is what the engine was given** (rule 12):
  ``deciding_values`` says one step in an elastic model, the values of the
  model, and whether each is the program's default or the user's; the
  values of the line search, which the model cannot set and which change
  the result (T15); with a plastic law, the way of stepping and its
  values; and the results file carries it;
* **the edit is checked with the engine's rules, and the way of stepping
  given is the one taken**: a setting that does not exist or is not valid
  is refused naming it; giving ``steps``, ``factors`` or ``automatic``
  clears the other two, and two at once are refused; undoing gives the
  model before back, the same object;
* **the operation is the edit** (T12): ``analysis_configure`` puts each
  argument in the model as one undo step, changes nothing and leaves no
  step without arguments, and refuses by name an argument it does not
  take, a value of another type and what the model refuses; from the
  command line it answers the same.

Mutations (spec 007, tasks.md, T11 and T12).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from dataclasses import fields, replace
from pathlib import Path

import _cases_model
import _footing as ft
import _format
import _models
import _results
from ogr_core.api import InvalidArgument, NotFound

from ogr_fem2d import api
from ogr_fem2d.api.workspace import Held
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb
from ogr_fem2d.model import edit, fingerprint, history, ogr_file, translate
from ogr_fem2d.model import model as md

ROOT = Path(__file__).resolve().parents[1]
ELASTIC = Elastic(ft.E, ft.NU)
PLASTIC = MohrCoulomb(ft.E, ft.NU, ft.C, 0.0, 0.0)
AUTOMATIC = (3.0, 0.05, 0.25, 0.01)
#: one change of each setting, all valid
CHANGES = {"tolerance": 1e-5, "max_iterations": 30, "max_cuts": 7, "steps": 12,
           "factors": (0.25, 0.5, 1.0), "automatic": AUTOMATIC, "line_search": False}
#: the validation cases with a model file, written by the v0.0.15
CASES = ("005-kirsch-malla-general", "006-carga-en-faja-malla-general",
         "007-cavidad-esferica-malla-general")


def _refused(fn, kind, *words):
    try:
        fn()
    except kind as err:
        text = str(err)
        for w in words:
            assert w in text, (w, text)
        return err
    raise AssertionError(f"accepted; expected {kind.__name__}")


def _stage(settings: dict) -> em.Stage:
    return em.Stage(active=(), **settings)


class TestTheDefaults:
    def test_are_the_engines(self):
        sv, stage = md.SolverSettings(), em.Stage(active=())
        assert (sv.tolerance, sv.max_iterations, sv.max_cuts, sv.steps, sv.factors, sv.automatic) \
            == (stage.tolerance, stage.max_iterations, stage.max_cuts, stage.steps, None, None)
        assert sv.line_search is True and stage.line_search == solver.LineSearch()
        assert sv.mode == "equal" and md.Model().solver == sv
        assert _stage(translate.stage_settings(sv, [PLASTIC])) == stage
        assert md.problems(replace(_models.tunnel(), solver=sv)) == []


class TestTheFile:
    def test_saving_and_opening_in_the_three_ways(self):
        base = translate.mesh(_models.tunnel())
        for name, value in CHANGES.items():
            m = edit.set_solver(base, **{name: value})
            text = ogr_file.dumps(m)
            d = json.loads(text)
            assert d["format_version"] == 11 and set(d["solver"]) == {f.name for f in
                                                                     fields(md.SolverSettings)}
            back = ogr_file.loads(text)
            assert back == m and back.solver == m.solver != base.solver, name
            assert ogr_file.dumps(back) == text, name
        d = json.loads(ogr_file.dumps(edit.set_solver(base, automatic=AUTOMATIC)))
        assert d["solver"]["automatic"] == dict(zip(ogr_file.AUTOMATIC, AUTOMATIC))
        assert d["solver"]["factors"] is None

    def test_a_file_of_version_1_is_read_with_the_defaults(self):
        m = translate.mesh(_models.tunnel())
        d = _format.as_version_3(json.loads(ogr_file.dumps(m)))
        del d["solver"]
        for x in d["materials"]:            # version 3 (spec 008, D15) added them
            del x["law"], x["parameters"]
        d["format_version"] = 1
        old = ogr_file.loads(json.dumps(d))
        assert old == m and old.solver == md.SolverSettings()
        assert json.loads(ogr_file.dumps(old))["format_version"] == 11
        # it does not matter what the model written had: a version 1 has none
        other = _format.as_version_3(json.loads(ogr_file.dumps(edit.set_solver(m, tolerance=1e-3))))
        del other["solver"]
        for x in other["materials"]:
            del x["law"], x["parameters"]
        other["format_version"] = 1
        assert ogr_file.loads(json.dumps(other)).solver == md.SolverSettings()

    def test_the_files_of_the_cases(self):
        for case in CASES:
            path = _cases_model.path(case)
            on_disk = json.loads(path.read_text(encoding="utf-8"))
            assert on_disk["format_version"] == 1 and "solver" not in on_disk, case
            m = ogr_file.read(path)
            assert m.solver == md.SolverSettings(), case
            assert json.loads(ogr_file.dumps(m))["solver"]["tolerance"] == 1e-7

    def test_refused_by_name(self):
        d = json.loads(ogr_file.dumps(translate.mesh(_models.tunnel())))

        def broken(**change):
            out = json.loads(json.dumps(d))
            for key, value in change.items():
                if key == "solver_key":
                    out["solver"].update(value)
                elif value is None:
                    out.pop(key)
                else:
                    out[key] = value
            return json.dumps(out)

        for text, where in ((broken(format_version=1), "file"),          # a key of the 2 in a 1
                            (broken(solver=None), "file"),               # a 2 without it
                            (broken(solver_key={"tolerance": "small"}), "solver, tolerance"),
                            (broken(solver_key={"steps": 2.5}), "solver, steps"),
                            (broken(solver_key={"line_search": 1}), "solver, line_search"),
                            (broken(solver_key={"factors": [0.5, "1"]}), "solver, factors, 1"),
                            (broken(solver_key={"automatic": {"first": 0.1}}),
                             "solver, automatic")):
            err = _refused(lambda: ogr_file.loads(text), ogr_file.FileFormatError)
            assert any(p.where.startswith(where) for p in err.problems), (where, err.problems)
        # read as written, and then judged by the model's rules
        err = _refused(lambda: ogr_file.loads(broken(solver_key={"steps": 0})), md.ModelError)
        assert [(p.rule, p.where) for p in err.problems] == [("solver", "solver")]


class TestTheFingerprint:
    def test_each_setting_changes_it(self):
        base = translate.mesh(_models.tunnel())
        seen = {fingerprint.model_fingerprint(base)}
        for name, value in CHANGES.items():
            m = edit.set_solver(base, **{name: value})
            seen.add(fingerprint.model_fingerprint(m))
            assert fingerprint.document_fingerprint(m) != fingerprint.document_fingerprint(base)
            back = replace(m, solver=base.solver)
            assert fingerprint.model_fingerprint(back) == fingerprint.model_fingerprint(base)
        assert len(seen) == len(CHANGES) + 1


class TestTheEngineInput:
    def test_with_a_plastic_law_every_setting_reaches_the_stage(self):
        default = em.Stage(active=())
        for name, value in CHANGES.items():
            sv = replace(md.SolverSettings(), **{name: value})
            stage = _stage(translate.stage_settings(sv, [ELASTIC, PLASTIC]))
            want = {"automatic": solver.Automatic(*AUTOMATIC), "line_search": None}.get(name, value)
            assert getattr(stage, name) == want != getattr(default, name), name
            assert em.problems(ft.rigid(ft.mesh_for(30.0, 30.0, 2.0, 2.0), [0.01],
                                        translate.stage_settings(sv, [PLASTIC]))) == [], name

    def test_an_elastic_model_one_step_and_the_rest(self):
        base = translate.mesh(_models.with_stages(_models.tunnel(), 2))
        for name, value in CHANGES.items():
            m = edit.set_solver(base, **{name: value})
            stages = translate.to_engine(m).stages
            assert len(stages) == 2
            for stage in stages:
                assert (stage.steps, stage.factors, stage.automatic) == (1, None, None), name
                if name in ("tolerance", "max_iterations", "max_cuts"):
                    assert getattr(stage, name) == value, name
                if name == "line_search":
                    assert stage.line_search is None

    def test_the_settings_of_the_model_move_the_number(self):
        mesh = ft.mesh_for(30.0, 30.0, 0.5, 1.5 ** 0.5)
        de = ft.elastic_settlement(mesh, RUST)
        pressures = []
        for sv in (md.SolverSettings(), md.SolverSettings(steps=5),
                   md.SolverSettings(tolerance=1e-2)):
            out, err = ft.stages(ft.rigid(mesh, [2.0 * de],
                                          translate.stage_settings(sv, [PLASTIC])), RUST)
            assert err is None, err
            pressures.append(ft.pressure(mesh, out[0]) / ft.P_LIM)
        default, five, loose = pressures
        assert 0.85 < default < 0.95                      # yielding, below collapse
        assert abs(five - default) > 1e-5 and loose - default > 0.01


class TestWhatGoesWithTheResult:
    def test_an_elastic_model_says_what_its_stages_were_given(self):
        base = translate.mesh(_models.tunnel())
        m = edit.set_solver(base, tolerance=1e-5, steps=12, line_search=False)
        said = {str(what): (value, str(why)) for what, value, why in translate.deciding_values(m)}
        stage = translate.to_engine(m).stages[0]
        assert said["solver: steps"][0] == stage.steps == 1
        assert "the model is elastic" in said["solver: steps"][1]
        assert said["solver: tolerance"] == (stage.tolerance, "set by the user")
        assert said["solver: max_iterations"][0] == stage.max_iterations
        assert "default" in said["solver: max_iterations"][1]
        assert said["solver: max_cuts"][0] == stage.max_cuts
        assert said["solver: line search"] == (False, "set by the user")
        assert "solver: steps mode" not in said
        default = {str(what): str(why) for what, _v, why in translate.deciding_values(base)}
        assert "default" in default["solver: tolerance"]
        # the values of the line search are not the model's to set: they go with the result
        search = translate.em.Stage(active=()).line_search
        assert default["solver: line search"] == (
            "Crisfield (1991), 9.2, with the values of his examples: tolerance "
            f"{search.tolerance}, amplification {search.amplification}, step length from "
            f"{search.smallest} to {search.largest}, {search.searches} searches")
        assert "tolerance 0.8, amplification 5.0, step length from 0.01 to 25.0, 6 searches" \
            in default["solver: line search"]                      # the book's, pp. 316 and 322

    def test_with_a_plastic_law_the_way_of_stepping(self):
        def said(sv):
            return {str(what): (value, str(why))
                    for what, value, why in translate.solver_values(sv, elastic=False)}
        default = said(md.SolverSettings())
        assert default["solver: steps mode"][0] == "equal" and default["solver: steps"][0] == 20
        assert "default" in default["solver: steps"][1]
        by_steps = said(md.SolverSettings(steps=12))
        assert by_steps["solver: steps"] == (12, "set by the user")
        assert "default" in by_steps["solver: steps mode"][1]
        by_factors = said(md.SolverSettings(factors=(0.5, 1.0)))
        assert by_factors["solver: steps mode"] == ("factors", "set by the user")
        assert by_factors["solver: steps"] == ([0.5, 1.0], "set by the user")
        by_size = said(md.SolverSettings(automatic=AUTOMATIC))
        assert by_size["solver: steps mode"][0] == "automatic"
        assert by_size["solver: steps"][0] == list(AUTOMATIC)

    def test_the_results_carry_it(self):
        m = edit.set_solver(_results.excavated_tunnel(), tolerance=1e-5, max_cuts=7)
        with tempfile.TemporaryDirectory() as d:
            results = _results.calculated(m, d)
            kept = {what: (value, why) for what, value, why in results.deciding}
            assert kept["solver: tolerance"] == (1e-5, "set by the user")
            assert kept["solver: max_cuts"] == (7, "set by the user")
            assert results.stage_info(0)["tolerance"] == 1e-5
            assert results.header.model_fingerprint == fingerprint.model_fingerprint(m)


class TestTheEdit:
    def test_refused_naming_it(self):
        m = _models.tunnel()
        err = _refused(lambda: edit.set_solver(m, tolerancia=1e-5), md.ModelError,
                       "'tolerancia'", "tolerance")
        assert err.problems[0].rule == "argument"
        for change, where in ((dict(steps=0), "solver"), (dict(tolerance=0.0), "solver"),
                              (dict(tolerance=float("nan")), "solver"),
                              (dict(max_iterations=0), "solver"), (dict(max_cuts=-1), "solver"),
                              (dict(steps=2.5), "solver"),
                              (dict(factors=(0.5, 0.4, 1.0)), "solver, factors"),
                              (dict(factors=(0.5, 0.9)), "solver, factors"),
                              (dict(factors=()), "solver, factors"),
                              (dict(factors=3), "solver, factors"),
                              (dict(automatic=(3.0, 0.5, 0.25, 0.0)), "solver, automatic"),
                              (dict(automatic=(0.5, 0.1, 0.25, 0.0)), "solver, automatic"),
                              (dict(automatic=(3.0, 0.1)), "solver, automatic"),
                              (dict(line_search="yes"), "solver, line_search")):
            err = _refused(lambda: edit.set_solver(m, **change), md.ModelError)
            assert [(p.rule, p.where) for p in err.problems] == [("solver", where)], change

    def test_the_way_of_stepping_given_is_the_one_taken(self):
        m = _models.tunnel()
        by_factors = edit.set_solver(m, factors=[0.5, 1.0])
        assert by_factors.solver.mode == "factors" and by_factors.solver.factors == (0.5, 1.0)
        by_size = edit.set_solver(by_factors, automatic=list(AUTOMATIC))
        assert (by_size.solver.mode, by_size.solver.factors) == ("automatic", None)
        assert by_size.solver.automatic == AUTOMATIC
        again = edit.set_solver(by_size, factors=(0.2, 1.0))
        assert (again.solver.mode, again.solver.automatic) == ("factors", None)
        equal = edit.set_solver(again, steps=8)
        assert (equal.solver.mode, equal.solver.steps, equal.solver.factors) == ("equal", 8, None)
        # the rest does not touch the way of stepping
        assert edit.set_solver(by_size, tolerance=1e-5).solver.automatic == AUTOMATIC
        err = _refused(lambda: edit.set_solver(m, steps=5, factors=(0.5, 1.0)), md.ModelError,
                       "steps and factors", "give one")
        assert err.problems[0].rule == "argument"
        _refused(lambda: edit.set_solver(m, factors=(0.5, 1.0), automatic=AUTOMATIC),
                 md.ModelError, "factors and automatic")

    def test_undoing_gives_the_model_before(self):
        doc = history.Document(_models.tunnel())
        before = doc.model
        assert doc.edit(lambda m: edit.set_solver(m, tolerance=1e-5, steps=10))
        assert (doc.model.solver.tolerance, doc.model.solver.steps) == (1e-5, 10)
        assert not doc.edit(lambda m: edit.set_solver(m, tolerance=1e-5))     # nothing changed
        assert doc.undo() and doc.model is before
        assert doc.redo() and doc.model.solver.tolerance == 1e-5


def _with(m: md.Model):
    ws = api.workspace()
    return ws, ws.add(Held(m)).id


class TestTheOperation:
    def test_each_argument_reaches_the_model_as_one_step(self):
        ws, pid = _with(_models.tunnel())
        before = ws.get(pid).project.model
        got = api.call(ws, "analysis_configure", project_id=pid, tolerance=1e-5,
                       max_iterations=30, max_cuts=7, line_search=False, factors=[0.25, 0.5, 1])
        sv = ws.get(pid).project.model.solver
        assert (sv.tolerance, sv.max_iterations, sv.max_cuts, sv.line_search, sv.factors) == \
            (1e-5, 30, 7, False, (0.25, 0.5, 1.0))
        assert got["settings"] == {**ogr_file.solver_dict(sv), "mode": "factors"}
        said = {row["what"]: (row["value"], row["why"]) for row in got["deciding"]}
        assert said["solver: tolerance"] == (1e-5, "set by the user")
        assert said["solver: steps"][0] == 1                         # an elastic model
        h = api.call(ws, "project_history", project_id=pid)
        assert h["undo"] == ["Calculation settings"]
        api.call(ws, "project_history", project_id=pid, action="undo")
        assert ws.get(pid).project.model is before
        got = api.call(ws, "analysis_configure", project_id=pid,
                       automatic=dict(zip(ogr_file.AUTOMATIC, AUTOMATIC)))
        assert ws.get(pid).project.model.solver.automatic == AUTOMATIC
        assert got["settings"]["mode"] == "automatic"
        got = api.call(ws, "analysis_configure", project_id=pid, steps=8)
        assert (got["settings"]["mode"], got["settings"]["steps"],
                got["settings"]["automatic"]) == ("equal", 8, None)

    def test_without_arguments_it_changes_nothing(self):
        ws, pid = _with(_models.tunnel())
        before = ws.get(pid).project.model
        got = api.call(ws, "analysis_configure", project_id=pid)
        assert got["settings"] == {**ogr_file.solver_dict(md.SolverSettings()), "mode": "equal"}
        assert ws.get(pid).project.model == before
        assert api.call(ws, "project_history", project_id=pid)["undo"] == []

    def test_refused_by_name(self):
        ws, pid = _with(_models.tunnel())
        before = ws.get(pid).project.model

        def call(**kw):
            return lambda: api.call(ws, "analysis_configure", project_id=pid, **kw)

        _refused(call(tolerancia=1e-5), NotFound, "'tolerancia'", "tolerance")
        _refused(call(tolerance="small"), InvalidArgument, "tolerance")
        _refused(call(steps=2.5), InvalidArgument, "steps")
        _refused(call(line_search=1), InvalidArgument, "line_search")
        _refused(call(factors="0.5, 1"), InvalidArgument, "factors")
        _refused(call(factors=[0.5, "x"]), InvalidArgument, "factors")
        err = _refused(call(automatic={"first": 0.1}), InvalidArgument, "desired_iterations")
        assert err.to_dict()["message_code"] == "fem.solver.automatic"
        _refused(call(automatic=dict(zip(ogr_file.AUTOMATIC, (3, "x", 0.25, 0)))),
                 InvalidArgument, "automatic.first")
        # what the model refuses, with its rule
        for kw, where in ((dict(steps=0), "solver"), (dict(tolerance=-1.0), "solver"),
                          (dict(factors=[0.5, 0.9]), "solver, factors"),
                          (dict(automatic=dict(zip(ogr_file.AUTOMATIC, (3, 0.5, 0.25, 0)))),
                           "solver, automatic")):
            err = _refused(call(**kw), InvalidArgument)
            assert err.details["problems"][0]["rule"] == "solver", kw
            assert err.details["problems"][0]["where"] == where, kw
        err = _refused(call(steps=5, factors=[0.5, 1.0]), InvalidArgument, "give one")
        assert err.details["problems"][0]["rule"] == "argument"
        assert ws.get(pid).project.model is before
        assert api.call(ws, "project_history", project_id=pid)["undo"] == []


def _cli(*args, cwd):
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run([sys.executable, "-m", "ogr_fem2d.cli", "--workdir", str(cwd), *args],
                          capture_output=True, text=True, encoding="utf-8", cwd=cwd, env=env,
                          timeout=300)


class TestTheCommandLine:
    def test_the_same_answer_and_the_same_refusal(self):
        m = _models.meshed(_models.tunnel())
        with tempfile.TemporaryDirectory() as d:
            ogr_file.write(m, Path(d) / "modelo.ogrfem2d")
            out = _cli("call", "analysis_configure", "--open", "modelo.ogrfem2d",
                       "--arg", "tolerance=1e-5", "--json", json.dumps({"factors": [0.5, 1.0]}),
                       cwd=d)
            assert out.returncode == 0, out.stderr
            theirs = json.loads(out.stdout)
            ws, pid = _with(m)
            ours = api.call(ws, "analysis_configure", project_id=pid, tolerance=1e-5,
                            factors=[0.5, 1.0])
            assert theirs["settings"] == ours["settings"] and theirs["deciding"] == ours["deciding"]
            out = _cli("call", "analysis_configure", "--open", "modelo.ogrfem2d",
                       "--arg", "steps=0", cwd=d)
            assert out.returncode == 2 and out.stdout == ""
            assert "solver" in json.loads(out.stderr)["error"]["message"]
