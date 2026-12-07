# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.39 (spec 011, I1; D21, RF-12; rules 1, 7, 12) — the regularized path in
the strength reduction: each trial says whether it went by it, and the
result counts them.

Since the v0.0.37 the path is on by default and the trials of the strength
reduction take the settings of their stage: a trial that does not converge
by the normal path with psi < phi is tried again by the regularized one
(D21). The projection of each trial (spec 009, D4) is that of the normal
path, without viscosity.

Invariants protected:

* **a trial that converges by the normal path is the same, bit for bit**,
  with the path or without it (the path is only reached after a failure),
  and says it did not go by it;
* **a trial that did not converge by the normal path and does by the
  regularized one** says so (converged, by the path); one that does not
  converge by either says it, with why the path stopped in its failure;
  one whose materials do not take it (associated flow) never says it;
* **the search** with the path: the trials that converge by the normal path
  are the same, so the factor is never below the one without it (D21,
  RF-12), and never above the associated factor of the same mesh
  (Radenkovic's upper bound theorem; Yu, H.-S. (2006). *Plasticity and
  Geotechnics*, Springer, §4.5.5 (a), pp. 59-60; tests/
  test_regularized_cases_v0037.py for the reasoning on a mesh);
* **the results file** keeps it per trial (``by_regularized_path``) and
  reads it back, and a file of before the v0.0.39 (without it) is read as
  "not by the path"; a trial with fields keeps beside it how its stage went
  by the path, as a stage does;
* **the report** says how many trials went by the path and, in each, that
  it converged by it or failed by it too; the operation results_get gives
  it per trial and in all, and the selector of the trials of the
  interpretation marks the trial that converged by it; each line has its
  Spanish (rule 2).

Mutations (I1), 8 of 8 caught: the row without it from the error; the row
without it from the outcome; the file without it; the report without its
count; the trial's line without it; the operation without it; the selector of the
interpretation without its mark; the flag written over the run its fields
keep (the attribute of a stage, «regularized»: the full suite found it, in
tests/test_ssr_calculate_v0027.py).
"""
from __future__ import annotations

import dataclasses
import tempfile
from pathlib import Path
from types import SimpleNamespace

import _cases_model as cm
import _results
import test_regularized_cases_v0037 as cases
from ogr_fem2d.api.ops import results as ops_results
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.gui.i18n.es_report import ES
from ogr_fem2d.model import translate
from ogr_fem2d.model.report_messages import REPORT_MESSAGES
from ogr_fem2d.report import info
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import store
from ogr_fem2d.results import strains as st

DEFAULT = em.Stage(active=()).regularized
SHORT = solver.Regularized(1.25, 100)


def _017(path, psi_zero=True):
    """The model of case 017 (variant a, its mesh), psi = 0 or as the case
    has it (associated), with the path ``path``."""
    engine, ins = cases._model("017", "modelo_a.ogrfem2d", path)
    if not psi_zero:
        m = cases.ogr_file.read(next(cases.CASES.glob("017*")) / "modelo_a.ogrfem2d")
        engine = translate.to_engine(m)
        engine = dataclasses.replace(engine, stages=tuple(
            dataclasses.replace(s, regularized=path) for s in engine.stages))
    return engine, ins


def _trial(engine, ins, factor):
    return sr.trial(engine, ins.stage, None, factor, ins.reduce, ins.elastic, RUST)


def _same(a: sr.Row, b: sr.Row) -> bool:
    return a._replace(increments=()) == b._replace(increments=()) and (
        a.increments == b.increments)


class TestEachTrial:
    def test_converged_by_the_normal_path_the_same(self):
        with_it, without = _017(DEFAULT), _017(None)
        a, b = _trial(*with_it, 1.0), _trial(*without, 1.0)
        assert a.row.converged and not a.row.regularized and not b.row.regularized
        assert _same(a.row, b.row)
        assert a.outcome.stresses == b.outcome.stresses
        assert a.outcome.displacement == b.outcome.displacement
        assert a.outcome.regularized is None

    def test_not_converged_by_either(self):
        r = _trial(*_017(SHORT), 1.24).row
        assert not r.converged and r.regularized
        assert "; the regularized path: " in r.failure and "not relaxed in 100" in r.failure
        r = _trial(*_017(None), 1.24).row                    # without the path
        assert not r.converged and not r.regularized
        assert "regularized" not in r.failure

    def test_associated_never_by_it(self):
        r = _trial(*_017(SHORT, psi_zero=False), 1.24).row
        assert not r.converged and not r.regularized and "regularized" not in r.failure

    def test_converged_by_it(self):
        # the model of case 023 with psi = 0 at F = 1 (G4: the normal path
        # stops at 0.77 and the regularized one converges)
        engine, ins = cases._model("023", "modelo.ogrfem2d", DEFAULT)
        r = _trial(engine, ins, 1.0)
        assert r.row.converged and r.row.regularized and r.row.failure == ""
        assert r.outcome.regularized is not None
        assert r.outcome.regularized.normal_reached < 1.0
        # in the file, with its fields: the row says it, and its fields keep
        # how its stage went by the path (as a stage, spec 011, D22)
        m = cases.ogr_file.read(next(cases.CASES.glob("023*")) / "modelo.ogrfem2d")
        g = st.geometry(engine.nodes, engine.elements, engine.analysis)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "ssr.h5"
            with store.Writer(path, written_by="test", core="test", engine_variant="reference",
                              model_fingerprint="test", analysis=m.analysis,
                              mesh=calc.mesh_data(m, engine, g), deciding=[]) as w:
                w.add_ssr(ins.stage, "1", SETTINGS, 1, 1, 0)
                strain = st.strains(g, r.outcome.displacement, r.outcome.active)
                w.add_ssr_trial("1", r.row, r.seconds, r.outcome, strain,
                                start=[0.0] * len(r.outcome.displacement))
                w.finish_ssr(store.COMPLETE, 1.0, (1.0, None), sr.UPPER_BOUND, 1, 1)
                w.finish(store.COMPLETE)
            back = store.read(path)
            assert back.ssr().trials[0].regularized
            assert back.trial(0).outcome(0).regularized == r.outcome.regularized


def _019(path, psi_zero=True):
    """The model of case 019 on the mesh of 2 m (291 T6), psi = 0 with the
    path ``path``, or as the case has it (associated)."""
    m = translate.mesh(cm.model_slope(cm.SLOPES[1], 2.0))
    engine, ins = translate.to_engine(m), translate.ssr_input(m)
    return (cases._psi_zero(engine, path) if psi_zero else engine), ins


def _search(engine, ins):
    return sr.run(engine, ins.stage, ins.settings, ins.reduce, ins.elastic, RUST).result


class TestTheSearch:
    def test_between_without_it_and_associated(self):
        with_it, without = _search(*_019(SHORT)), _search(*_019(None))
        associated = _search(*_019(None, psi_zero=False))
        assert associated.reason == with_it.reason == without.reason == sr.FOUND
        # the trials that converge by the normal path are the same, bit for bit
        rows = {t.factor: t.payload.row for t in without.trials}
        for t in with_it.trials:
            r = t.payload.row
            if t.factor in rows and not r.regularized:
                assert _same(r, rows[t.factor])
            if r.regularized:
                assert not rows.get(t.factor, r).converged      # only after a failure
        assert with_it.factor >= without.factor                 # D21
        bound = min(t.factor for t in associated.trials if not t.payload.row.converged)
        assert with_it.factor < bound                           # Radenkovic
        # here the path changes nothing: its trials fail by it too
        assert any(t.payload.row.regularized for t in with_it.trials)
        assert with_it.factor == without.factor


# ---------------------------------------------------------------- the file

FAILED = sr.Row(1.5, False, False, 0.4, 0.0125, None, 31,
                (solver.Increment(0.0, 0.5, solver.CONVERGED, "", 3, 0),
                 solver.Increment(0.5, 1.0, solver.FAILED, "did not converge", 28, 2)),
                "NotConvergedError: step 2 did not converge; the regularized path: not "
                "relaxed in 100 relaxations", True)
BY_IT = sr.Row(1.2, True, True, 1.0, None, 0.01, 40,
               (solver.Increment(0.0, 1.0, solver.CONVERGED, "", 40, 0),), "", True)
NORMAL = sr.Row(1.0, True, True, 1.0, None, 0.005, 20,
                (solver.Increment(0.0, 1.0, solver.CONVERGED, "", 20, 0),))
SETTINGS = {"mode": "search", "tolerance": 0.01}


def _write(directory, rows=(NORMAL, BY_IT, FAILED)):
    """A results file of the tunnel with only its table of trials: ``rows``."""
    m = _results.excavated_tunnel(1)
    path = Path(directory) / "ssr.h5"
    engine = translate.to_engine(m)
    g = st.geometry(engine.nodes, engine.elements, engine.analysis)
    mesh = calc.mesh_data(m, engine, g)
    with store.Writer(path, written_by="test", core="test", engine_variant="reference",
                      model_fingerprint="test", analysis=m.analysis, mesh=mesh,
                      deciding=[]) as w:
        w.add_ssr(0, "1", SETTINGS, 4, 7, 0)
        for row in rows:
            w.add_ssr_trial("1", row, 0.5)
        w.finish_ssr(store.COMPLETE, 1.2, (1.2, 1.5), sr.FOUND, 3, 1)
        w.finish(store.COMPLETE)
    return m, path


class TestTheFile:
    def test_written_and_read(self):
        with tempfile.TemporaryDirectory() as d:
            _m, path = _write(d)
            s = store.read(path).ssr()
            assert [t.regularized for t in s.trials] == [False, True, True]
            assert [t.converged for t in s.trials] == [True, True, False]

    def test_a_file_of_before(self):
        import h5py
        with tempfile.TemporaryDirectory() as d:
            _m, path = _write(d)
            with h5py.File(path, "r+") as f:
                for k in f["ssr/trials"]:
                    del f[f"ssr/trials/{k}"].attrs["by_regularized_path"]
            s = store.read(path).ssr()
            assert [t.regularized for t in s.trials] == [False, False, False]


def _said(m, path) -> dict:
    opened = SimpleNamespace(read_anyway=lambda: store.read(path))
    section = info._ssr(m, info._Units(m), opened)
    return {str(label): str(value) for label, value in section.rows}


class TestTheReport:
    def test_the_count_and_each_trial(self):
        with tempfile.TemporaryDirectory() as d:
            m, path = _write(d)
            rows = _said(m, path)
            assert rows["Trials by the regularized path"].startswith("2 of 3 (spec 011")
            assert not rows["Trial 0: F = 1"].endswith("regularized path")
            assert rows["Trial 1: F = 1.2"].startswith("converged")
            assert rows["Trial 1: F = 1.2"].endswith("; by the regularized path")
            assert rows["Trial 2: F = 1.5"].startswith("not converged")
            assert rows["Trial 2: F = 1.5"].endswith("; nor by the regularized path")

    def test_none_by_it_no_row(self):
        with tempfile.TemporaryDirectory() as d:
            m, path = _write(d, rows=(NORMAL,))
            rows = _said(m, path)
            assert "Trials by the regularized path" not in rows
            assert not rows["Trial 0: F = 1"].endswith("regularized path")

    def test_in_spanish(self):
        ours = [x for code, x in REPORT_MESSAGES.items()
                if code.startswith(("fem.report.ssr.regularized", "fem.report.ssr.trial.by_",
                                    "fem.report.ssr.trial.nor_"))]
        assert len(ours) == 4 and [x.english for x in ours if x.english not in ES] == []


class TestTheOperation:
    def test_per_trial_and_in_all(self):
        with tempfile.TemporaryDirectory() as d:
            _m, path = _write(d)
            said = ops_results._ssr_dict(store.read(path))
            assert [t["regularized"] for t in said["trials"]] == [False, True, True]
            assert said["regularized_trials"] == 2


class TestTheInterpretation:
    def test_the_selector_marks_it(self):
        import test_gui_ssr_interpret_v0028 as gui
        with gui._Open(gui._with_area()) as o:
            win = o.win
            ssr = dict(win.ssr)
            trials = [dict(t) for t in ssr["trials"]]
            kept = [t for t in trials if t["fields"]]
            assert len(kept) >= 2 and not any(t["regularized"] for t in trials)
            kept[0]["regularized"] = True
            win.ssr = dict(ssr, trials=trials)
            win._fill_trials()
            box = win.trial_box
            texts = {box.itemData(k): box.itemText(k) for k in range(box.count())}
            assert texts[kept[0]["trial"]].endswith("(by the regularized path)")
            assert "regularized" not in texts[kept[1]["trial"]]
