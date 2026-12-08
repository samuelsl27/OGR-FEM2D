# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.38 (spec 011, H1; D22; rules 2, 3, 7, 12) — the regularized path in the
model, the file, the operations and the window.

The setting is the model's, the same for every stage (spec 007, D9):
``regularized`` (on by default), ``regularized_kappa`` (1.25) and
``regularized_relaxations`` (1000), the defaults of the study of spec 011
(G3), which the engine's stage has (engine.model.Stage.regularized).

Invariants protected:

* **the defaults are the engine's**, and a model translated gives its
  stages the path with its values, or none when it is off;
* **the file** (format version 6): the three keys written and read back the
  same; a file of version 5 is read with the defaults (on) and written back
  as 6; a key of the 6 in a file of the 5, or a value of another type, is
  refused by name;
* **the model's rules**: kappa > 0 and relaxations >= 1, refused by name;
* **the fingerprint** moves with each of the three (it changes the result),
  and comes back with them;
* **analysis_configure** takes the three, as one step, and says what the
  results will carry: the path, with its source, and its two values, each
  with its source when it is the default and «set by the user» when not;
* **the window**: Analysis > Calculation Settings shows them, gives back
  only what was changed, and its texts have their Spanish (rule 2);
* **each setting reaches the engine's stage** from the model (translate),
  where it moves the number (rule 7: tests/test_regularized_path_v0037.py,
  TestTheDefaults, the switch, kappa and the relaxations on the fine ring).

And the result (H2; D22): the results file keeps how each stage went by the
path and why it did not converge either, and reads them back; the report,
the operation results_get and the interpretation say them; the warnings of
psi < phi say the path (and Hoek-Brown that it has none: the test that the
warning of spec 008 lacked for it, anomaly 8 of the review).

Mutations (H1), 5 of 5 caught: the engine without the model's path; the
file without the keys of the 6; kappa not checked; the deciding values
without the path; the dialog not giving kappa. Mutations (H2), 6 of 6
caught: the file without the run; the failed stage without why; the report,
the interpretation and the operation without it; Hoek-Brown said as
Mohr-Coulomb.
"""
from __future__ import annotations

import json
import os
from dataclasses import replace

import _format
import _models
from ogr_core.api import InvalidArgument

from ogr_fem2d import api
from ogr_fem2d.api.workspace import Held
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb
from ogr_fem2d.model import edit, fingerprint, ogr_file, translate
from ogr_fem2d.model import model as md

PLASTIC = MohrCoulomb(10000.0, 0.2, 3.45, 0.5, 0.0)
CHANGES = {"regularized": False, "regularized_kappa": 2.0, "regularized_relaxations": 300}


def _refused(fn, kind, *words):
    try:
        fn()
    except kind as err:
        for w in words:
            assert w in str(err), (w, str(err))
        return err
    raise AssertionError(f"accepted; expected {kind.__name__}")


class TestTheDefaults:
    def test_are_the_engines(self):
        sv, stage = md.SolverSettings(), em.Stage(active=())
        assert sv.regularized is True and stage.regularized is not None
        assert (sv.regularized_kappa, sv.regularized_relaxations) == (
            stage.regularized.kappa, stage.regularized.max_relaxations) == (1.25, 1000)
        assert translate.stage_settings(sv, [PLASTIC])["regularized"] == solver.Regularized()

    def test_off_and_other_values_reach_the_engine(self):
        off = replace(md.SolverSettings(), regularized=False)
        assert translate.stage_settings(off, [PLASTIC])["regularized"] is None
        other = replace(md.SolverSettings(), regularized_kappa=2.0, regularized_relaxations=300)
        assert translate.stage_settings(other, [PLASTIC])["regularized"] == \
            solver.Regularized(2.0, 300)


class TestTheFile:
    def test_written_and_read_back(self):
        base = translate.mesh(_models.tunnel())
        for name, value in CHANGES.items():
            m = edit.set_solver(base, **{name: value})
            text = ogr_file.dumps(m)
            d = json.loads(text)
            assert d["format_version"] == 10 and d["solver"][name] == value, name
            back = ogr_file.loads(text)
            assert back == m and ogr_file.dumps(back) == text, name

    def test_a_file_of_version_5_has_the_defaults(self):
        m = edit.set_solver(translate.mesh(_models.tunnel()), **CHANGES)
        five = _format.as_version_5(json.loads(ogr_file.dumps(m)))
        old = ogr_file.loads(json.dumps(five))
        assert old.solver == replace(m.solver, regularized=True, regularized_kappa=1.25,
                                     regularized_relaxations=1000)
        assert json.loads(ogr_file.dumps(old))["format_version"] == 10

    def test_a_key_of_the_6_in_a_file_of_the_5(self):
        d = _format.as_version_7(json.loads(ogr_file.dumps(translate.mesh(_models.tunnel()))))
        d["format_version"] = 5
        _refused(lambda: ogr_file.loads(json.dumps(d)), ogr_file.FileFormatError, "regularized")

    def test_another_type_refused(self):
        d = json.loads(ogr_file.dumps(translate.mesh(_models.tunnel())))
        d["solver"]["regularized_relaxations"] = 2.5
        _refused(lambda: ogr_file.loads(json.dumps(d)), ogr_file.FileFormatError,
                 "regularized_relaxations")


class TestTheModelsRules:
    def test_refused_by_name(self):
        base = translate.mesh(_models.tunnel())
        for name, value in (("regularized_kappa", 0.0), ("regularized_kappa", -1.0),
                            ("regularized_relaxations", 0), ("regularized", 1)):
            m = replace(base, solver=replace(base.solver, **{name: value}))
            assert any(p.where == f"solver, {name}" for p in md.problems(m)), (name, value)


class TestTheFingerprint:
    def test_each_moves_it(self):
        base = translate.mesh(_models.tunnel())
        seen = {fingerprint.model_fingerprint(base)}
        for name, value in CHANGES.items():
            m = edit.set_solver(base, **{name: value})
            seen.add(fingerprint.model_fingerprint(m))
            back = replace(m, solver=base.solver)
            assert fingerprint.model_fingerprint(back) == fingerprint.model_fingerprint(base)
        assert len(seen) == len(CHANGES) + 1


class TestTheOperation:
    def _held(self):
        ws = api.workspace()
        return ws, ws.add(Held(translate.mesh(_models.tunnel()))).id

    def test_each_argument_and_what_goes_with_the_result(self):
        ws, pid = self._held()
        out = api.call(ws, "analysis_configure", project_id=pid)
        rows = {d["what"]: d for d in out["deciding"]}
        assert rows["solver: regularized path (psi < phi)"]["value"] is True
        assert "spec 011" in rows["solver: regularized path (psi < phi)"]["why"]
        assert "Griffiths and Lane (1999)" in rows[
            "solver: regularized path, relaxations allowed"]["why"]
        out = api.call(ws, "analysis_configure", project_id=pid, regularized_kappa=2.0)
        rows = {d["what"]: d for d in out["deciding"]}
        assert rows["solver: regularized path, kappa"] == {
            "what": "solver: regularized path, kappa", "value": 2.0, "why": "set by the user"}
        assert out["settings"]["regularized_kappa"] == 2.0
        out = api.call(ws, "analysis_configure", project_id=pid, regularized=False)
        assert "solver: regularized path, kappa" not in {d["what"] for d in out["deciding"]}

    def test_refused_by_name(self):
        ws, pid = self._held()
        _refused(lambda: api.call(ws, "analysis_configure", project_id=pid,
                                  regularized_relaxations=0), InvalidArgument,
                 "regularized_relaxations")


class TestTheWindow:
    """Analysis > Calculation Settings (rule 3): the three, with their
    Spanish (rule 2)."""

    def test_shows_them_and_gives_what_changed(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from test_gui_solver_v0017 import _Open, _tunnel
        m = _models.replace(_tunnel(), solver=md.SolverSettings(regularized_kappa=1.5,
                                                                regularized_relaxations=200))
        with _Open(m) as o:
            dlg = o.w.solver_settings_dialog()
            assert dlg.regularized.isChecked()
            assert (dlg.regularized_kappa.value(), dlg.regularized_relaxations.value()) == (1.5, 200)
            assert dlg.changes() == {}
            assert "Regularized path on, kappa 1.25, 1000 relaxations." in dlg.defaults_note.text()
            for change, want in ((lambda d: d.regularized_kappa.setValue(2.0),
                                  {"regularized_kappa": 2.0}),
                                 (lambda d: d.regularized_relaxations.setValue(500),
                                  {"regularized_relaxations": 500}),
                                 (lambda d: d.regularized.setChecked(False),
                                  {"regularized": False})):
                dlg = o.w.solver_settings_dialog()
                change(dlg)
                assert dlg.changes() == want
                dlg._accept()
                assert dlg.result() == 1, dlg.error.text()
                name, value = next(iter(want.items()))
                assert getattr(o.solver, name) == value
            dlg = o.w.solver_settings_dialog()
            assert not dlg.regularized_kappa.isEnabled()              # off: its values grey

    def test_in_spanish(self):
        from ogr_ui import i18n as ui_i18n
        from test_gui_solver_v0017 import _Open, _tunnel
        try:
            ui_i18n.set_language("es")
            with _Open(_tunnel()) as o:
                dlg = o.w.solver_settings_dialog()
                assert dlg.regularized.text() == "Camino regularizado cuando una fase no converge"
                note = dlg.defaults_note.text()
                assert "Camino regularizado" in note and "kappa 1.25, 1000 relajaciones" in note
                assert dlg.regularized_relaxations.parent().title() == "Flujo no asociado (psi < phi)"
        finally:
            ui_i18n.set_language("en")


# ------------------------------------------------------------------ the result (H2)
RUN = solver.RegularizedRun(1.25, (813.8,), 46, 39, 4.05e-8, 9.34e-8, 0.9625,
                            "element 3, integration point 0: return to the apex",
                            (solver.Increment(0.0, 0.05, solver.CONVERGED, "", 3, 0),
                             solver.Increment(0.95, 1.0, solver.FAILED, "the apex", 19, 2)))


def _written(o, m, outcome_change=None, failed=None):
    """Results written as the calculation writes them, with the first
    stage's outcome changed (``outcome_change``) and, with ``failed``, a
    stage that did not converge after it."""
    import _results
    from ogr_fem2d.results import calculate as calc
    from ogr_fem2d.results import store
    done = _results.calculated(m, o.dir.name)
    path = calc.results_path(o.path)
    header = done.header
    first = done.outcome(0)
    if outcome_change is not None:
        first = replace(first, **outcome_change)
    with store.Writer(path, written_by=header.written_by, core=header.core,
                      engine_variant=header.engine_variant,
                      model_fingerprint=header.model_fingerprint, analysis=m.analysis,
                      mesh=done.mesh(), deciding=list(done.deciding)) as w:
        w.add_stage("1", "Stage 1", first, done.field(0, "strain"))
        if failed is None:
            w.finish(store.COMPLETE, None, "")
        else:
            tried = (solver.Increment(0.0, 0.5, solver.CONVERGED, "", 4, 0),
                     solver.Increment(0.5, 1.0, solver.FAILED, "step 2 did not converge", 50, 0))
            w.add_failed(0.5, 0.25, tried, [(1, 0, 0.5), (1, 1, 1e-9)], failed)
            w.finish(store.INCOMPLETE, 1, "stage '2': NotConvergedError: step 2")
    return calc.open_results(o.path, m)


class TestTheResult:
    def test_the_file_keeps_it(self):
        import _results
        from test_gui_solver_v0017 import _Open
        m = _results.excavated_tunnel(2)
        with _Open(m) as o:
            opened = _written(o, m, {"regularized": RUN}, failed="not relaxed in 1000 increments")
            r = opened.read_anyway()                 # incomplete: a stage did not converge
            assert r.regularized(0) == RUN and r.outcome(0).regularized == RUN
            s = r.solution(0)["regularized"]
            assert s["normal_reached"] == 0.9625 and s["relaxations"] == 39
            assert "normal_increments" not in s
            assert r.failed().regularized == "not relaxed in 1000 increments"

    def test_a_stage_without_it_and_a_file_of_before(self):
        import _results
        from test_gui_solver_v0017 import _Open
        m = _results.excavated_tunnel(1)
        with _Open(m) as o:
            r = _written(o, m).results
            assert r.regularized(0) is None and r.solution(0)["regularized"] is None

    def test_the_report_the_operation_and_the_interpretation_say_it(self):
        import _results
        from test_gui_solver_v0017 import _Open
        from ogr_fem2d.report import info
        m = _results.excavated_tunnel(2)
        with _Open(m) as o:
            # the first stage of this model changes nothing; written as solved, as one
            # by the path would be
            opened = _written(o, m, {"regularized": RUN, "solved": True},
                              failed="not relaxed in 1000 increments")
            text = str(info.regularized(opened.read_anyway().solution(0)["regularized"]))
            assert "the normal path stopped at 0.9625" in text and "kappa 1.25" in text
            assert "39 relaxations" in text
            results = next(s for s in info.report(m, opened) if s.key == "results")
            said = {str(a): str(b) for a, b in results.rows}
            assert "the normal path stopped at 0.9625" in said["Stage 1 (Stage 1): regularized path"]
            assert said["Stage 2 (Stage 2): the regularized path"] == \
                "not relaxed in 1000 increments"
            o.w.interpret()
            shown = dict(dict(o.w.interpret_window.decided_parts())["The results"])
            assert "the normal path stopped at 0.9625" in shown["Regularized path"]
            assert shown["The regularized path"] == "not relaxed in 1000 increments"

    def test_the_warnings_say_it(self):
        from ogr_fem2d.model.report_messages import say
        assert "regularized path" in str(say("fem.deciding.dilatancy.why"))
        assert "Hoek-Brown has no regularized path" in str(say("fem.deciding.dilatancy.why_hb"))
        assert "tried again by the regularized path" in str(say("fem.deciding.ssr_dilatancy.why"))


class TestTheWarningOfHoekBrown:
    """The warning of spec 008 (RF-13) with Hoek-Brown, m_g < m_b, had no
    test (anomaly 8 of the review of spec 011); since H2 it also says that
    Hoek-Brown has no regularized path (D15). With m_g = m_b, associated."""

    def test_below_and_at_the_associated_flow(self):
        from test_model_laws_v0020 import LAWS, _with
        hb = dict(LAWS["hb"])
        rows = {what: why for what, _v, why in
                translate.law_values(_with(**dict(hb, mg=0.0)).materials[0])}
        assert "Hoek-Brown has no regularized path" in rows["material 'rock': dilatancy"]
        associated = {what: why for what, _v, why in
                      translate.law_values(_with(**dict(hb, mg=hb["mb"])).materials[0])}
        assert associated["material 'rock': dilatancy"] == "associated flow"
