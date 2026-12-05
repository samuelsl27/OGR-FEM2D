# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.27 (spec 009, T11; D14, RF-10) — the strength reduction in the results
file: ``/ssr`` and its trials, written by ``store.Writer`` and read by
``store.Results``.

The file: the tunnel of tests/_models.py, excavated in its second stage and
kept so in a third, calculated by the engine; a trial of the third stage
(F = 1, from the end of the second, where the tunnel has moved, with the
engine's ``strength_reduction.trial``) and a row of a trial that did not
converge.

Invariants protected:

* **the table and the fields of each converged trial are written and read
  back**: the settings, the factor and the interval, the reason, the
  counts; each row; the fields of the trial as those of a stage
  (``Results.trial``), **its displacement from the start of its stage**
  (D14), its stresses, states and increments the engine's, bit for bit;
* **the recovery of a trial is that of a stage**: what a ``View`` of the
  trial recovers is what the calculation wrote, and what it would recover
  from the trial's fields; and its laws are the trial's (reduced, and the
  elastic copies, by element);
* a trial that did not converge has its row and its increments, and no
  fields (asking them says so);
* **a file of before has no ``/ssr``** and is read as before (``ssr`` None);
  a ``/ssr`` that is not as written (an attribute or a field missing, a
  status that does not exist) is refused naming it.

Mutations (v0.0.27, by hand on store.py): the displacement of a trial
written without subtracting its start; the recovered values of a trial
written in the last stage; the shape of the trials not checked. Each one
makes a test fail.
"""
from __future__ import annotations

import tempfile
from pathlib import Path

import h5py
import numpy as np

import _results
from ogr_fem2d.engine import analysis, interface
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.model import fingerprint, ogr_file, translate
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import queries, recovery, store
from ogr_fem2d.results import strains as st

FAILED = sr.Row(1.5, False, False, 0.4, 0.0125, None, 31,
                (solver.Increment(0.0, 0.5, solver.CONVERGED, "", 3, 0),
                 solver.Increment(0.5, 1.0, solver.FAILED, "did not converge", 28, 2)),
                "NotConvergedError: step 2 did not converge")
SETTINGS = {"mode": "search", "tolerance": 0.01}


def _write(directory, with_ssr=True):
    m = _results.excavated_tunnel(3)
    engine = translate.to_engine(m)
    g = st.geometry(engine.nodes, engine.elements, engine.analysis)
    mesh = calc.mesh_data(m, engine, g)
    outcomes = analysis.run(engine)
    path = Path(directory) / "modelo.h5"
    reduced = sr.trial_model(engine, 2.0, elastic=tuple(e % 2 == 0
                                                         for e in range(len(engine.elements))))
    with store.Writer(path, written_by="test", core="test", engine_variant="reference",
                      model_fingerprint=fingerprint.model_fingerprint(m), analysis=m.analysis,
                      mesh=mesh, deciding=[]) as w:
        for stage, outcome in zip(m.stages, outcomes):
            strain = st.strains(g, outcome.displacement, outcome.active)
            w.add_stage(stage.id, stage.name, outcome, strain)
        trial = sr.trial(engine, 2, outcomes[1], 1.0)
        if with_ssr:
            w.add_ssr(2, "3", SETTINGS, 4, 7, 3)
            strain = st.strains(g, trial.outcome.displacement, trial.outcome.active)
            w.add_ssr_trial("3", trial.row, trial.seconds, trial.outcome, strain,
                            start=outcomes[1].displacement,
                            materials=[interface.material_row(x.law) for x in reduced.materials],
                            element_material=reduced.element_material)
            calc._recovered(w, m.analysis, mesh, trial.outcome, strain)
            w.add_ssr_trial("3", FAILED, 0.25)
            w.finish_ssr(store.COMPLETE, 1.0, (1.0, 1.5), sr.FOUND, 3, 2)
        w.finish(store.COMPLETE)
    return path, outcomes, trial, reduced


class TestTheTable:
    def test_written_and_read(self):
        with tempfile.TemporaryDirectory() as d:
            path, _o, trial, _r = _write(d)
            s = store.read(path).ssr()
            assert (s.stage, s.stage_id, s.settings, s.status) == (2, "3", SETTINGS, "complete")
            assert (s.factor, s.interval, s.reason) == (1.0, (1.0, 1.5), sr.FOUND)
            assert (s.computed, s.batches, s.workers) == (3, 2, 4)
            assert (s.reduced_elements, s.elastic_elements) == (7, 3)
            first, second = s.trials
            r = trial.row
            assert (first.factor, first.converged, first.solved, first.reached, first.smallest,
                    first.displacement, first.iterations, first.increments, first.fields) == (
                1.0, True, r.solved, 1.0, None, r.displacement, r.iterations,
                len(r.increments), True)
            assert first.seconds == trial.seconds and first.failure == ""
            assert (second.factor, second.converged, second.reached, second.smallest,
                    second.displacement, second.iterations, second.increments, second.fields,
                    second.failure) == (1.5, False, 0.4, 0.0125, None, 31, 2, False,
                                        FAILED.failure)

    def test_a_file_of_before(self):
        with tempfile.TemporaryDirectory() as d:
            path, *_ = _write(d, with_ssr=False)
            r = store.read(path)
            assert r.ssr() is None and r.n_stages == 3


class TestTheFieldsOfATrial:
    def test_as_a_stage_from_its_start(self):
        with tempfile.TemporaryDirectory() as d:
            path, outcomes, trial, _r = _write(d)
            r = store.read(path)
            got = r.trial(0).outcome(0)
            want = [a - b for a, b in zip(trial.outcome.displacement, outcomes[1].displacement)]
            assert got.displacement == want
            assert max(map(abs, outcomes[1].displacement)) > 1e3 * max(map(abs, want))
            assert got.stresses == trial.outcome.stresses
            assert got.increments == trial.outcome.increments
            assert r.trial_increments(1) == FAILED.increments
            try:
                r.trial(1)
            except ValueError as err:
                assert "did not converge" in str(err)
            else:
                raise AssertionError("a trial without fields")

    def test_its_recovery_and_its_laws(self):
        with tempfile.TemporaryDirectory() as d:
            path, _o, trial, reduced = _write(d)
            r = store.read(path)
            view = queries.View(r.trial(0), 0)
            kept = r.trial(0).recovered(0, "stress", recovery.METHOD)
            assert kept is not None
            again = queries.recover(view.mesh, view.active, view.tensor("stress"))
            assert np.array_equal(view.recovered("stress").values, again.values, equal_nan=True)
            assert np.array_equal(kept[0], again.values, equal_nan=True)
            # and the last stage keeps its own (none: written without them here)
            assert r.recovered(2, "stress", recovery.METHOD) is None
            laws = r.trial(0).laws()
            assert [type(x) for x in laws] == [type(x.law) for x in reduced.materials]
            assert list(r.trial(0).law_index()) == list(reduced.element_material)
            assert list(r.law_index()) == list(view.mesh.element_material)


class TestRefused:
    def test_by_name(self):
        for change, words in (
                (lambda f: f["ssr"].attrs.__delitem__("reason"), "ssr: no attribute 'reason'"),
                (lambda f: f["ssr"].attrs.__setitem__("status", "half"), "ssr: status"),
                (lambda f: f["ssr/trials/0000"].__delitem__("stress"),
                 "ssr, trial 0000: no 'stress'"),
                (lambda f: f["ssr/trials/0001"].attrs.__delitem__("factor"),
                 "ssr, trial 0001: no attribute 'factor'"),
                (lambda f: f["ssr"].attrs.__setitem__("n_trials", 3), "ssr: no trial 0002")):
            with tempfile.TemporaryDirectory() as d:
                path, *_ = _write(d)
                with h5py.File(path, "r+") as f:
                    change(f)
                try:
                    store.read(path)
                except store.ResultsError as err:
                    assert words in str(err), (words, str(err))
                else:
                    raise AssertionError(f"read: {words}")
