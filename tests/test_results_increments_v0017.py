# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.17 (spec 007, T13; RF-3, RF-4, RF-9, RF-10; D2, D10, D11, D12) — what
the results keep of how each stage was solved, the progress by iteration and
cancelling inside a stage.

The model of the program is elastic until spec 008. A stage that yields, is
cut or does not converge is reached here through ``_Plastic``: the engine
input of the model with its material made Tresca (the engine has had it
since spec 001), put in place of ``translate.to_engine`` while a test runs.
The strip of ``_models.strip`` (b = 1 m) on its coarse mesh, at 30 kPa and
then at 100 kPa, with c = 10 kPa: Prandtl's load is (2 + pi) c = 51.4 kPa
(de Souza Neto et al. 2008, Eq. 7.178), so the first stage yields and
converges and the second cannot be carried.

Invariants protected:

* **the increments of the file are the engine's** (D11): a stage read back
  equals the engine's outcome, its increments included (they are in the
  comparison again), with their status and the reason of a cut as text;
* **a stage that does not converge leaves how far it got** (D2, RF-3): the
  file says ``incomplete``, keeps the stages before it and, in ``failed``,
  the load factor reached, the smallest increment tried, every increment
  (the last one ``failed``, the cuts allowed all used) and the history, as
  the engine's error gave them; the pressure reached is not below
  Prandtl's (a displacement solution does not underestimate the collapse
  load) nor near the load asked for; the job's summary, the operation and
  the report say it;
* **a file of before is still read**: without the increments, a stage
  reads as before, says it has none, and the report says the version that
  wrote it did not keep them; increments half written are refused;
* **an increment that converged at the rounding floor is said** (D12,
  RF-4): with a tolerance no arithmetic reaches, an elastic stage converges
  by the floor, and the file, the operation and the report say so;
* **every iteration is heard, and hearing changes nothing** (D10, RF-10):
  the iterations ``progress`` hears are the history of each stage, one by
  one, with the load factors of their increment, the iterations allowed
  and the cuts; the results are the same with and without it;
* **a stop inside a stage does not write that stage** (D10): asked before
  every correction; the stages before are written and the file says
  ``cancelled`` and in which stage; a stop between two stages still says
  so;
* **the job writes an iteration now and then, and loses none**: with the
  interval at zero every iteration is written; with a long one, only the
  first, and the end of the stage still carries them all (``recent``,
  ``seen``); the stop file is looked for at the same pace.

Mutations (spec 007, tasks.md, T13).
"""
from __future__ import annotations

import math
import tempfile
from dataclasses import replace
from pathlib import Path

import h5py

import _models
import _results
from ogr_core.api.jobs import JobCancelled

from ogr_fem2d import api
from ogr_fem2d.api import worker
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb
from ogr_fem2d.model import edit, ogr_file, stages, translate
from ogr_fem2d.report import info
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import store

COHESION = 10.0                               # kPa
P_LIM = (2.0 + math.pi) * COHESION            # Prandtl, in dSN (2008), Eq. (7.178)
Q1, Q2 = 30.0, 100.0                          # the strip's pressure in each stage, kPa


class _Plastic:
    """While it lasts, ``translate.to_engine`` gives the engine input of the
    model with its materials made Tresca, and the settings a model with a
    plastic law is given (``translate.stage_settings``)."""

    def __enter__(self):
        self.real = translate.to_engine
        translate.to_engine = self.to_engine
        return self

    def __exit__(self, *exc):
        translate.to_engine = self.real

    def to_engine(self, m):
        e = self.real(m)
        mats = tuple(em.Material(MohrCoulomb(x.law.young, x.law.poisson, COHESION, 0.0, 0.0),
                                 x.unit_weight) for x in e.materials)
        settings = translate.stage_settings(m.solver, [x.law for x in mats])
        return replace(e, materials=mats, stages=tuple(replace(s, **settings) for s in e.stages))


def _strip():
    m = _models.with_stages(_models.strip(q=Q2), 2)
    m = stages.set_load_factor(m, 0, "1", Q1 / Q2)
    return _models.meshed(stages.set_load_factor(m, 0, "2", 1.0))


def _calculated(m, d, **kw):
    path = Path(d) / "modelo.ogrfem2d"
    ogr_file.write(m, path)
    return path, calc.calculate(m, path, RUST, **kw)


class TestTheIncrementsOfTheFile:
    def test_are_the_engines(self):
        m = _strip()
        with _Plastic() as p, tempfile.TemporaryDirectory() as d:
            path, done = _calculated(m, d)
            r = calc.open_results(path, m).read_anyway()
            solving = analysis.stages(p.to_engine(m), RUST)
            first = next(solving)
            assert r.n_stages == 1 and r.outcome(0) == first
            assert r.increments(0) == first.increments and len(first.increments) == 20
            assert any(first.plastic) and max(i.iterations for i in first.increments) > 1
            assert all(i.status == solver.CONVERGED for i in first.increments)
            # and they count in the comparison (T3 had left them out of it)
            assert replace(first, increments=first.increments[:-1]) != first

    def test_status_and_reason_come_back_as_written(self):
        m = _results.excavated_tunnel()
        tried = (solver.Increment(0.0, 0.5, solver.CUT, "step 1 did not converge: résidu 1e-3", 3, 2),
                 solver.Increment(0.0, 0.25, solver.FLOOR, "", 2, 0),
                 solver.Increment(0.25, 1.0, solver.CONVERGED, "", 4, 1))
        with tempfile.TemporaryDirectory() as d:
            results = _results.calculated(m, d)
            out = replace(results.outcome(0), increments=tried, cuts=1)
            with store.Writer(Path(d) / "x.h5", written_by="t", core="t", engine_variant="rust",
                              model_fingerprint="abc", analysis=m.analysis, mesh=results.mesh(),
                              deciding=[]) as w:
                w.add_stage("1", "Stage 1", out, results.field(0, "strain"))
                w.finish()
            back = store.read(Path(d) / "x.h5")
            assert back.increments(0) == tried and back.outcome(0) == out
            s = back.solution(0)
            assert (s["increments"], s["at_floor"], s["most_iterations"], s["searches"],
                    s["cuts"]) == (2, 1, 4, 3, 1)


class TestAStageThatDoesNotConverge:
    def test_leaves_how_far_it_got(self):
        m = _strip()
        with _Plastic() as p, tempfile.TemporaryDirectory() as d:
            heard = []
            path, done = _calculated(m, d, progress=heard.append)
            assert (done.status, done.stages, done.stopped_at) == (calc.INCOMPLETE, 1, 1)
            assert "stage '2'" in done.reason
            # what the engine's error says
            solving = analysis.stages(p.to_engine(m), RUST)
            next(solving)
            try:
                next(solving)
            except solver.INCREMENT_FAILURES as err:
                failure = err
            else:
                raise AssertionError("the second stage converged")
            assert (done.reached, done.smallest) == (failure.reached, failure.smallest)
            pressure = Q1 + done.reached * (Q2 - Q1)
            assert 1.0 <= pressure / P_LIM < 1.5, pressure / P_LIM
            opened = calc.open_results(path, m)
            assert opened.status == calc.INCOMPLETE
            r = opened.read_anyway()
            failed = r.failed()
            assert (failed.reached, failed.smallest) == (failure.reached, failure.smallest)
            assert failed.increments == failure.increments
            assert failed.history == failure.stage_history
            last = failed.increments[-1]
            assert last.status == solver.FAILED and last.start == failed.reached and last.reason
            cuts = [i for i in failed.increments if i.status == solver.CUT]
            assert len(cuts) == m.solver.max_cuts and all(i.reason for i in cuts)
            assert failed.smallest == min(i.end - i.start for i in failed.increments)
            # the progress says it too, and the report
            end = [x for x in heard if x.event == calc.FAILED]
            assert len(end) == 1 and (end[0].reached, end[0].smallest) == (done.reached,
                                                                           done.smallest)
            text = info.to_text(info.report(m, opened))
            assert "Stage 2 (Stage 2): not converged" in text
            assert f"load factor reached: {done.reached:.6g}" in text
            assert f"cut: {m.solver.max_cuts}" in text

    def test_the_job_and_the_operation_say_it(self):
        m = _strip()
        with _Plastic(), tempfile.TemporaryDirectory() as d:
            path = Path(d) / "modelo.ogrfem2d"
            ogr_file.write(m, path)
            payload, summary = worker.run_calculation(_Ctx(m, path))
            assert summary["status"] == store.INCOMPLETE and 0.0 < summary["reached"] < 1.0
            # the job's result: the summary and the iterations heard to its end
            assert {k: payload[k] for k in summary} == summary and "recent" not in summary
            r = store.read(calc.results_path(path))
            assert payload["seen"] == len(r.outcome(0).history) + len(r.failed().history)
            assert len(payload["recent"]) == min(payload["seen"], worker.RECENT)
            assert payload["recent"][-1][0] == 1                 # of the stage that stopped it
            assert summary["smallest"] > 0.0
            ws = api.workspace(workdir=d)
            try:
                pid = api.call(ws, "project_open", path="modelo.ogrfem2d")["project_id"]
                got = api.call(ws, "results_open", project_id=pid)
            finally:
                ws.shutdown()
            assert got["state"] == "incomplete" and len(got["stages"]) == 1
            assert got["failed"]["stage"] == 1 and got["failed"]["reached"] == summary["reached"]
            assert got["failed"]["cuts"] == m.solver.max_cuts
            assert got["failed"]["increments"] == sum(
                i.status == "converged" for i in store.read(calc.results_path(path))
                .failed().increments) > 0
            assert got["stages"][0]["increments"] == 20 and got["stages"][0]["cuts"] == 0

    def test_a_calculation_that_ends_has_none(self):
        with tempfile.TemporaryDirectory() as d:
            r = _results.calculated(_results.excavated_tunnel(2), d)
            assert r.failed() is None


class TestAFileOfBefore:
    def _old(self, d):
        """A results file as the v0.0.15 wrote it: no increments."""
        m = _results.excavated_tunnel(2)
        _results.calculated(m, d)
        path = Path(d) / "modelo.h5"
        with h5py.File(path, "a") as f:
            for key in f["stages"]:
                for name in store.INCREMENTS:
                    del f["stages"][key][name]
        return m, path

    def test_is_read_and_says_it_has_none(self):
        with tempfile.TemporaryDirectory() as d:
            m, path = self._old(d)
            opened = calc.open_results(path.with_suffix(".ogrfem2d"), m)
            assert opened.status == calc.VALID
            r = opened.results
            assert r.increments(1) is None and r.outcome(1).increments == ()
            assert r.solution(1)["increments"] is None and r.solution(1)["steps"] == 1
            assert r.failed() is None
            text = info.to_text(info.report(m, opened))
            assert "did not keep the increments" in text and "increments: 1;" not in text

    def test_increments_half_written_are_refused(self):
        with tempfile.TemporaryDirectory() as d:
            m = _results.excavated_tunnel(2)
            _results.calculated(m, d)
            path = Path(d) / "modelo.h5"
            with h5py.File(path, "a") as f:
                del f["stages"]["0001"]["increment_status"]
            self._refused(path, "stage 0001", "increments")
            with h5py.File(path, "a") as f:
                del f["stages"]["0001"]["increments"]
                f["stages"]["0001"].create_dataset("increments", data=[[0.0, 1.0, 1.0]])
                f["stages"]["0001"].create_dataset("increment_status", data=[[b"converged", b""]])
            self._refused(path, "stage 0001", "shape")

    @staticmethod
    def _refused(path, *words):
        try:
            store.read(path)
        except store.ResultsError as err:
            assert all(w in str(err) for w in words), str(err)
        else:
            raise AssertionError("read")


class TestTheRoundingFloor:
    def test_is_said(self):
        base = _results.excavated_tunnel()
        m = edit.set_solver(base, tolerance=1e-300)
        with tempfile.TemporaryDirectory() as d:
            path, done = _calculated(m, d)
            assert done.status == store.COMPLETE
            opened = calc.open_results(path, m)
            r = opened.results
            only, = r.increments(0)
            assert only.status == solver.FLOOR and only.iterations == 1
            assert r.solution(0)["at_floor"] == 1
            text = info.to_text(info.report(m, opened))
            assert "converged at the rounding floor and not within the tolerance: 1" in text
        with tempfile.TemporaryDirectory() as d:
            path, _done = _calculated(base, d)
            opened = calc.open_results(path, base)
            only, = opened.results.increments(0)
            assert only.status == solver.CONVERGED
            text = info.to_text(info.report(base, opened))
            assert "rounding floor" not in text
            assert "Stage 1 (Stage 1): solution" in text and \
                "increments: 1; cut: 0; most iterations in one increment: 1; tolerance: 1e-07" in text


class TestEveryIterationIsHeard:
    def test_they_are_the_history_and_change_nothing(self):
        m = _strip()
        with _Plastic(), tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            heard = []
            path, done = _calculated(m, a, progress=heard.append)
            quiet_path, quiet = _calculated(m, b)
            assert (done.status, done.stages, done.reached) == (quiet.status, quiet.stages,
                                                                quiet.reached)
            r = store.read(calc.results_path(path))
            q = store.read(calc.results_path(quiet_path))
            assert r.outcome(0) == q.outcome(0) and r.failed() == q.failed()
            # the events of the first stage, in order: started, its iterations, done
            first = [x for x in heard if x.stage == 0]
            assert first[0].event == calc.STARTED and first[-1].event == calc.DONE
            its = first[1:-1]
            assert all(x.event == calc.ITERATION for x in its)
            assert [(x.increment, x.iteration, x.residual) for x in its] == r.outcome(0).history
            tried = r.increments(0)
            for x in its:
                assert (x.load_from, x.load_to) == (tried[x.increment - 1].start,
                                                    tried[x.increment - 1].end)
                assert (x.increments, x.max_iterations, x.cuts) == (20, m.solver.max_iterations, 0)
            # the stage that fails: its history too, and the cuts as they come
            second = [x for x in heard if x.stage == 1 and x.event == calc.ITERATION]
            assert [(x.increment, x.iteration, x.residual) for x in second] == list(r.failed().history)
            assert [x.cuts for x in second] == sorted(x.cuts for x in second)
            assert second[-1].cuts == m.solver.max_cuts
            assert second[-1].increments == 20 + 2 * m.solver.max_cuts

    def test_an_elastic_stage_two_iterations(self):
        # the first stage changes nothing (spec 002): it is not solved, and has none
        m = _results.excavated_tunnel(2)
        with tempfile.TemporaryDirectory() as d:
            heard = []
            _calculated(m, d, progress=heard.append)
            assert [x.event for x in heard] == [
                calc.STARTED, calc.DONE,
                calc.STARTED, calc.ITERATION, calc.ITERATION, calc.DONE, calc.FINISHED]
            start, end = heard[3], heard[4]
            assert (start.increment, start.increments, start.iteration) == (1, 1, 0)
            assert (end.iteration, end.load_from, end.load_to) == (1, 0.0, 1.0)
            assert end.residual < 1e-9 < start.residual


class _Stop:
    """Says yes from the nth time it is asked."""

    def __init__(self, at: int):
        self.at, self.asked = at, 0

    def __call__(self) -> bool:
        self.asked += 1
        return self.asked >= self.at


class TestAStopInsideAStage:
    def test_does_not_write_that_stage(self):
        m = _strip()
        # an elastic stage asks once, before its only correction; then once between stages
        for at, written, where in ((1, 0, "stopped in stage '1'"), (2, 1, "stopped before stage '2'"),
                                   (3, 1, "stopped in stage '2'")):
            with tempfile.TemporaryDirectory() as d:
                stop = _Stop(at)
                path, done = _calculated(m, d, should_stop=stop)
                assert (done.status, done.stages, done.stopped_at) == (calc.CANCELLED, written,
                                                                      written), at
                assert done.reason.startswith(where), done.reason
                assert stop.asked == at
                opened = calc.open_results(path, m)
                assert opened.status == calc.CANCELLED
                r = opened.read_anyway()
                assert r.n_stages == written and r.failed() is None
        with tempfile.TemporaryDirectory() as d:
            stop = _Stop(99)
            _path, done = _calculated(m, d, should_stop=stop)
            assert done.status == store.COMPLETE and stop.asked == 3      # 2 stages, 1 gap

    def test_in_the_middle_of_a_long_stage(self):
        m = _strip()
        with _Plastic(), tempfile.TemporaryDirectory() as d:
            stop = _Stop(10)
            path, done = _calculated(m, d, should_stop=stop)
            assert (done.status, done.stages) == (calc.CANCELLED, 0)
            assert "stopped in stage '1': stopped in increment" in done.reason
            assert calc.open_results(path, m).read_anyway().n_stages == 0


class _Ctx:
    """The job's context, here: what the target writes and asks."""

    def __init__(self, m, path, stop=False):
        self.data, self.params = {"model": m, "model_path": str(path)}, {"variant": "rust"}
        self.written, self.asked, self._stop = [], 0, stop

    def progress(self, done, total, **extra):
        self.written.append(dict(extra, done=done, total=total))

    def should_stop(self):
        self.asked += 1
        return self._stop


class _Every:
    """``worker.ITERATION_EVERY_S`` at another value while it lasts."""

    def __init__(self, seconds: float):
        self.seconds = seconds

    def __enter__(self):
        self.before, worker.ITERATION_EVERY_S = worker.ITERATION_EVERY_S, self.seconds

    def __exit__(self, *exc):
        worker.ITERATION_EVERY_S = self.before


class TestTheJob:
    def _run(self, seconds, stop=False):
        m = _strip()
        with _Plastic(), _Every(seconds), tempfile.TemporaryDirectory() as d:
            path = Path(d) / "modelo.ogrfem2d"
            ogr_file.write(m, path)
            ctx = _Ctx(m, path, stop)
            try:
                worker.run_calculation(ctx)
            except JobCancelled as err:
                ctx.cancelled = str(err)
            history = store.read(calc.results_path(path)).outcome(0).history \
                if not stop else None
        return ctx, history

    def test_writes_every_iteration_or_one_and_loses_none(self):
        every, history = self._run(0.0)
        its = [w for w in every.written if w["event"] == calc.ITERATION and w["stage"] == "1"]
        assert [(w["increment"], w["iteration"], w["residual"]) for w in its] == history
        assert its[-1]["seen"] == len(history) and its[0]["max_iterations"] == 50
        assert (its[0]["load_from"], its[0]["load_to"], its[0]["increments"]) == (0.0, 0.05, 20)
        few, same = self._run(1.0e9)
        assert same == history
        assert sum(w["event"] == calc.ITERATION for w in few.written) == 1
        done = [w for w in few.written if w["event"] == calc.DONE][0]
        assert done["seen"] == len(history) <= worker.RECENT
        assert [tuple(x[1:]) for x in done["recent"]] == history
        assert {x[0] for x in done["recent"]} == {0}
        # the stop file, at the same pace: every time, or once
        assert every.asked > 20 and few.asked == 1

    def test_the_last_ones_only(self):
        before = worker.RECENT
        worker.RECENT = 7
        try:
            ctx, history = self._run(0.0)
        finally:
            worker.RECENT = before
        done = [w for w in ctx.written if w["event"] == calc.DONE][0]
        assert done["seen"] == len(history) and len(done["recent"]) == 7
        assert [tuple(x[1:]) for x in done["recent"]] == history[-7:]

    def test_a_stop_inside_the_first_stage(self):
        ctx, _ = self._run(0.0, stop=True)
        assert ctx.cancelled.startswith("stopped in stage '1'")
        assert [w["event"] for w in ctx.written] == [calc.STARTED, calc.ITERATION, calc.FINISHED]
        assert ctx.written[-1]["status"] == store.CANCELLED
