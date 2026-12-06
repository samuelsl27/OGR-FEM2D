# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.27 (spec 009, T12; RF-10, RF-13, D4, D14, D18) — the strength reduction
in ``results.calculate`` and in the results operations.

The model: the strip load of tests/_models.py (q = 100 kPa on b = 1 m, a
coarse mesh of 29 T6), its soil Tresca with c = 21.6 kPa (q is 0.9 of
Prandtl's (2 + pi) c), the search with a tolerance of 0.05. The numbers are
not checked against anything here (the cases of part D do): what is checked
is that the calculation writes what the engine gives.

Invariants protected:

* **a model with SSR writes its ``/ssr``**: the table of trials is, bit for
  bit, the engine's ``strength_reduction.run`` from the stage before
  (``translate.ssr_input``); the stages are written as without it;
* **the table, bit for bit with progress and without it**; the progress
  hears the start, every trial (its factor, whether it converged, the
  interval so far) and the end;
* **the SSR's stage not converging unreduced does not stop the SSR** (F <
  1, case 016 b): the file is ``incomplete`` and has its ``/ssr``;
  **an earlier stage that does not converge does**, and it is said;
* **a cancel during the SSR** leaves the stages written and valid, and
  ``/ssr`` cancelled; the calculation says so;
* **the processes of the model's share** (D18): with two, the same table,
  and the file says two;
* **the questions of a trial are those of its fields**: the summary of a
  trial gives the largest displacement of its row; asking a trial that did
  not converge, a trial and a stage at once, or a trial of results without
  SSR is refused by name; ``results_open`` gives the table;
* a model whose SSR cannot reduce anything is refused before anything is
  written.

Mutations (v0.0.27, by hand on calculate.py): the SSR from the end of the
SSR's own stage; the SSR not done when its stage fails; the trials written
without their start. Each one makes a test fail.
"""
from __future__ import annotations

import math
import tempfile
from dataclasses import replace
from multiprocessing import spawn
from pathlib import Path

import _models
from ogr_core.api import InvalidArgument, NotFound

from ogr_fem2d import api
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.model import model as md
from ogr_fem2d.model import ogr_file, translate
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import store

C = 21.6                                   # q = 100 kPa is 0.9 (2 + pi) c


def _strip(c=C, stages=1, **ssr) -> md.Model:
    m = _models.strip()
    m = replace(m, mesh_settings=replace(m.mesh_settings, boundary_nodes=20))
    if stages > 1:
        m = _models.with_stages(m, stages)
    m = replace(m, materials=(replace(m.materials[0], law=md.MOHR_COULOMB, cohesion=c, phi=0.0),),
                ssr=md.SsrSettings(active=True, **dict(dict(tolerance=0.05), **ssr)),
                solver=replace(m.solver, cpu_percent=1))
    return _models.meshed(m)


def _calculated(m, directory, **kw):
    path = Path(directory) / "modelo.ogrfem2d"
    ogr_file.write(m, path)
    return path, calc.calculate(m, path, RUST, **kw)


def _table(path):
    s = store.read(calc.results_path(path)).ssr()
    return [replace(t, seconds=0.0) for t in s.trials], s


class TestTheSsrWritten:
    def test_the_engines_table(self):
        m = _strip()
        with tempfile.TemporaryDirectory() as d:
            path, done = _calculated(m, d)
            assert done.status == store.COMPLETE and done.ssr_status == store.COMPLETE
            trials, s = _table(path)
            engine = translate.to_engine(m)
            ins = translate.ssr_input(m)
            red = sr.run(engine, ins.stage, ins.settings, ins.reduce, ins.elastic, RUST)
            assert s.factor == red.result.factor == done.ssr_factor
            assert s.interval == red.result.interval and s.reason == red.result.reason
            assert [(t.factor, t.converged, t.iterations, t.displacement, t.reached)
                    for t in trials] == [(t.factor, t.converged, t.payload.row.iterations,
                                          t.payload.row.displacement, t.payload.row.reached)
                                         for t in red.result.trials]
            r = store.read(calc.results_path(path))
            j = next(t.index for t in trials if t.fields)
            got = r.trial(j).outcome(0)
            want = red.result.trials[j].payload.outcome
            assert got.stresses == want.stresses and got.displacement == want.displacement
            assert r.n_stages == 1 and s.workers == 1

    def test_the_same_with_progress(self):
        m = _strip()
        with tempfile.TemporaryDirectory() as d:
            path, _ = _calculated(m, d)
            quiet, _s = _table(path)
        heard = []
        with tempfile.TemporaryDirectory() as d:
            path, _ = _calculated(m, d, progress=heard.append)
            loud, _s = _table(path)
        assert loud == quiet
        events = [p.event for p in heard if p.event.startswith("ssr")]
        assert events == [calc.SSR_STARTED] + [calc.SSR_TRIAL] * len(quiet) + [calc.SSR_DONE]
        trials = [p for p in heard if p.event == calc.SSR_TRIAL]
        assert [(p.factor, p.converged) for p in trials] == [(t.factor, t.converged)
                                                             for t in quiet]
        last = trials[-1]
        assert (last.lower, last.upper) == _s.interval and last.trials == len(quiet)


class TestWhereTheStagesStop:
    def test_the_ssrs_own_stage_below_one(self):
        m = _strip(c=C / 1.5)                    # q above the limit load: F < 1
        with tempfile.TemporaryDirectory() as d:
            path, done = _calculated(m, d)
            assert done.status == store.INCOMPLETE and done.stages == 0
            assert done.ssr_status == store.COMPLETE and done.ssr_factor < 1.0
            trials, s = _table(path)
            assert s.reason == sr.FOUND and not trials[0].converged

    def test_an_earlier_stage(self):
        m = _strip(c=C / 1.5, stages=2)
        with tempfile.TemporaryDirectory() as d:
            path, done = _calculated(m, d)
            assert done.status == store.INCOMPLETE and done.stopped_at == 0
            assert done.ssr_status == "" and "before the stage of the strength reduction" \
                in done.ssr_reason
            assert store.read(calc.results_path(path)).ssr() is None

    def test_from_the_stage_before(self):
        from ogr_fem2d.model import stages
        m = stages.set_load_factor(_strip(stages=2), 0, "1", 0.5)      # half, then all
        with tempfile.TemporaryDirectory() as d:
            path, done = _calculated(m, d)
            trials, s = _table(path)
            r = store.read(calc.results_path(path))
            j = next(t.index for t in trials if t.fields)
            got = r.trial(j).outcome(0).displacement
        engine = translate.to_engine(m)
        first = analysis.stage_from(engine, 0, None, RUST)
        ins = translate.ssr_input(m)
        red = sr.run(engine, 1, ins.settings, ins.reduce, ins.elastic, RUST, before=first)
        assert s.stage == 1 and [(t.factor, t.converged, t.iterations) for t in trials] == [
            (t.factor, t.converged, t.payload.row.iterations) for t in red.result.trials]
        # its displacement from the start of its stage (D14)
        assert got == [a - b for a, b in zip(red.result.trials[j].payload.outcome.displacement,
                                              first.displacement)]
        assert max(map(abs, first.displacement)) > 0.0


class TestTheStop:
    def test_during_the_ssr(self):
        m = _strip()
        heard = []
        with tempfile.TemporaryDirectory() as d:
            path, done = _calculated(m, d, progress=heard.append,
                                     should_stop=lambda: any(p.event == calc.SSR_TRIAL
                                                             for p in heard))
            assert done.status == store.COMPLETE and done.ssr_status == store.CANCELLED
            assert "stopped in the strength reduction" in done.ssr_reason
            opened = calc.open_results(path, m)
            assert opened.status == calc.VALID and opened.results.n_stages == 1
            s = opened.results.ssr()
            assert s.status == store.CANCELLED and s.trials == ()


class TestTheProcesses:
    def test_two_the_same(self):
        m = _strip()
        two = replace(m, solver=replace(m.solver, cpu_percent=100))
        import ogr_core.processes as cp
        saved, free = spawn.get_executable(), cp.available_memory
        try:
            with tempfile.TemporaryDirectory() as d:
                path, _ = _calculated(m, d)
                one, _s = _table(path)
            cp.available_memory = lambda platform=None: 10 ** 15    # not cut for memory
            with tempfile.TemporaryDirectory() as d:
                path, _ = _calculated(two, d)
                many, s = _table(path)
        finally:
            cp.available_memory = free
            spawn.set_executable(saved)
        assert many == one and s.workers == cp.workers_for_share(100) > 1


def _ws(m, directory):
    path = Path(directory) / "modelo.ogrfem2d"
    ogr_file.write(m, path)
    calc.calculate(m, path, RUST)
    ws = api.workspace(workdir=str(directory))
    return ws, api.call(ws, "project_open", path="modelo.ogrfem2d")["project_id"]


class TestTheQuestions:
    def test_a_trial_like_a_stage(self):
        m = _strip()
        with tempfile.TemporaryDirectory() as d:
            ws, pid = _ws(m, d)
            table = api.call(ws, "results_open", project_id=pid)["ssr"]
            assert table["status"] == "complete" and table["factor"] is not None
            for t in table["trials"]:
                if not t["fields"]:
                    err = _refused(lambda: api.call(ws, "results_summary", project_id=pid,
                                                    trial=t["trial"]), InvalidArgument)
                    assert "did not converge" in str(err)
                    continue
                s = api.call(ws, "results_summary", project_id=pid, trial=t["trial"])
                assert math.isclose(s["max_displacement"], t["max_displacement"],
                                    rel_tol=1e-12), (s["max_displacement"], t)
            _refused(lambda: api.call(ws, "results_summary", project_id=pid, trial=99),
                     NotFound, "trial")
            _refused(lambda: api.call(ws, "results_summary", project_id=pid, trial=0,
                                      stage="1"), InvalidArgument, "not both")
            field = api.call(ws, "results_field", project_id=pid, quantity="gamma_max", trial=0)
            assert field["trial"] == 0

    def test_without_ssr(self):
        m = replace(_strip(), ssr=md.SsrSettings())
        with tempfile.TemporaryDirectory() as d:
            ws, pid = _ws(m, d)
            assert api.call(ws, "results_open", project_id=pid)["ssr"] is None
            _refused(lambda: api.call(ws, "results_summary", project_id=pid, trial=0),
                     InvalidArgument, "no strength reduction")


class TestRefusedBeforeWriting:
    def test_nothing_to_reduce(self):
        m = _strip()
        everything = tuple((x - 50.0, y - 50.0) for x, y in
                           ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)))
        m = replace(m, ssr_areas=(md.SsrArea("a", md.SSR_SEARCH, everything),))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "modelo.ogrfem2d"
            ogr_file.write(m, path)
            try:
                calc.calculate(m, path, RUST)
            except md.ModelError as err:
                assert [p.rule for p in err.problems] == ["ssr_material"]
            else:
                raise AssertionError("calculated with nothing to reduce")
            assert not calc.results_path(path).exists()


def _refused(fn, kind, *words):
    try:
        fn()
    except kind as err:
        for w in words:
            assert w in str(err), (w, str(err))
        return err
    raise AssertionError(f"accepted; expected {kind.__name__}")
