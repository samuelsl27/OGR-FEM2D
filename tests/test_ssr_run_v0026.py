# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.26 (spec 009, T5; D4, D11, D12, D18, RF-1 to RF-5) — the trial and the
strength reduction in the engine: ``strength_reduction.trial_model``,
``trial`` and ``run``.

The model: the flexible footing of case 008 on its coarse mesh (532 T6),
Tresca, with the default settings of the engine; the pressure at 0.5 then
0.9 (2 + pi) c, or 0.9 (2 + pi) c twice.

Invariants protected:

* **F = 1 is the stage as computed**: the trial with F = 1 of a stage with
  a load of its own is, bit for bit, what ``analysis.run`` gives for it
  (displacements, stresses, states, increments), the first stage too;
* **the order of the trials changes none**: two trials computed in one
  order and in the other give the same rows and fields;
* **a trial that does not converge** leaves its row (``reached`` in (0, 1),
  ``smallest``, why, its increments, the last one failed) and no fields;
* **with 1 and with 4 processes (D18), the same result bit for bit**: the
  factor, the interval, the reason and every row; with 4 the trials ran in
  other processes, more than one, at most 4; with 1, in this one. And with
  the progress heard or not, the same; the state of the stage before given
  or computed, the same;
* **the stop**: between two trials and inside one (here), and in the pool;
  each leaves ``run`` with ``solver.Cancelled``;
* **the model of a trial** (D11, D12): a material not marked keeps its law;
  an element marked elastic takes an elastic copy of its material, with its
  weight, appended; F = 1 with none elastic keeps every law; Hoek-Brown is
  refused (D9); with nothing to reduce there is no SSR; the marks move the
  trial (rule 7): with the soil under the footing elastic a trial that did
  not converge does.

Mutations (v0.0.26, by hand on strength_reduction.py): the trial without
``project_start``; the elastic copy with the plastic law; an unmarked
material reduced too; the answers of the pool in the order they ended; the
state before ignored by ``run`` (computed from the first stage); the stop
not asked between the trials. Each one makes a test fail.
"""
from __future__ import annotations

import os
from multiprocessing import spawn

import _footing as ft
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.engine.reference.hoek_brown import HoekBrown
from ogr_fem2d.engine.reference.reduction import NotReducible

MESH = ft.mesh_for(30.0, 30.0, 0.5, 1.5 ** 0.5)
DEFAULTS = dict(tolerance=1e-7, max_iterations=50, steps=20, max_cuts=4)
COARSE = sr.Settings(tolerance=0.05)


def _model(fractions, material=ft.TRESCA, **settings):
    return ft.flexible(MESH, [f * ft.P_LIM for f in fractions], dict(DEFAULTS, **settings),
                       material)


def _same(a, b):
    assert a.displacement == b.displacement
    assert a.stresses == b.stresses and a.states == b.states and a.modes == b.modes
    assert a.reactions == b.reactions and a.increments == b.increments


def _rows(reduction):
    return [t.payload.row for t in reduction.result.trials]


def _summary(reduction):
    r = reduction.result
    return r.factor, r.interval, r.reason, _rows(reduction)


class _Executable:
    """A real pool may point multiprocessing at another interpreter
    (ogr_core.processes, windowless workers): put it back (rule 5)."""

    def __enter__(self):
        self.saved = spawn.get_executable()

    def __exit__(self, *exc):
        spawn.set_executable(self.saved)
        return False


class TestTheTrial:
    def test_f_1_is_the_stage_as_computed(self):
        model = _model([0.5, 0.9])
        first, second = analysis.run(model, RUST)
        _same(sr.trial(model, 0, None, 1.0, variant=RUST).outcome, first)
        run = sr.trial(model, 1, first, 1.0, variant=RUST)
        _same(run.outcome, second)
        assert run.row.converged and run.row.solved and run.row.reached == 1.0
        assert run.row.increments == tuple(second.increments)

    def test_the_order_changes_none(self):
        model = _model([0.9, 0.9])
        before = analysis.stage_from(model, 0, None, RUST)
        ab = [sr.trial(model, 1, before, f, variant=RUST) for f in (1.05, 1.2)]
        ba = [sr.trial(model, 1, before, f, variant=RUST) for f in (1.2, 1.05)][::-1]
        for x, y in zip(ab, ba):
            assert x.row == y.row
        _same(ab[0].outcome, ba[0].outcome)

    def test_one_that_does_not_converge(self):
        model = _model([0.9, 0.9])
        before = analysis.stage_from(model, 0, None, RUST)
        run = sr.trial(model, 1, before, 1.5, variant=RUST)
        row = run.row
        assert not row.converged and not row.solved and run.outcome is None
        assert 0.0 < row.reached < 1.0 and row.smallest is not None and row.failure
        assert row.displacement is None
        assert row.increments[-1].status == solver.FAILED
        assert row.iterations == sum(inc.iterations for inc in row.increments)


class TestTheModelOfATrial:
    def test_the_marks(self):
        soft = em.Material(Elastic(ft.E / 2, ft.NU), 3.0)
        base = _model([0.9])
        model = em.EngineModel(base.analysis, base.nodes, base.elements,
                               (em.Material(ft.TRESCA, 18.0), em.Material(ft.TRESCA, 19.0),
                                soft),
                               tuple(e % 3 for e in range(len(base.elements))), base.stages)
        elastic = tuple(e % 2 == 0 for e in range(len(model.elements)))
        out = sr.trial_model(model, 2.0, (True, False, True), elastic)
        assert out.materials[0].law.cohesion == ft.C / 2.0
        assert out.materials[1].law is ft.TRESCA                       # not marked
        assert out.materials[2] == soft                                 # elastic: itself
        for e, k in enumerate(out.element_material):
            if elastic[e]:
                law = out.materials[k].law
                assert isinstance(law, Elastic) and k >= 3
                assert (law.young, law.poisson) == (
                    (ft.E, ft.NU) if model.element_material[e] < 2 else (ft.E / 2, ft.NU))
                assert out.materials[k].unit_weight == model.materials[
                    model.element_material[e]].unit_weight
            else:
                assert k == model.element_material[e]
        assert len(out.materials) == 6
        same = sr.trial_model(model, 1.0)
        assert all(a.law is b.law for a, b in zip(same.materials, model.materials))
        assert same.element_material == model.element_material

    def test_refused(self):
        model = _model([0.9])
        rock = em.Material(HoekBrown(ft.E, ft.NU, 50.0, 1.0, 0.004, 0.5, 1.0))
        hb = em.EngineModel(model.analysis, model.nodes, model.elements, (rock,),
                            model.element_material, model.stages)
        for bad, error in ((lambda: sr.run(hb), NotReducible),
                           (lambda: sr.run(model, reduce=(False,)), sr.NothingToReduce),
                           (lambda: sr.run(model, elastic=(True,) * len(model.elements)),
                            sr.NothingToReduce),
                           (lambda: sr.trial_model(model, 2.0, (True, True)), ValueError),
                           (lambda: sr.trial_model(model, 2.0, None, (True,)), ValueError),
                           (lambda: sr.run(model, 1), ValueError),
                           (lambda: sr.run(model, workers=0), ValueError)):
            try:
                bad()
            except error:
                pass
            else:
                raise AssertionError(f"accepted, expected {error.__name__}")
        assert sr.trial_model(hb, 1.0, (False,)).materials[0] is rock   # not marked: as is

    def test_the_marks_move_the_trial(self):
        model = _model([0.9, 0.9])
        before = analysis.stage_from(model, 0, None, RUST)
        assert not sr.trial(model, 1, before, 1.25, variant=RUST).row.converged
        under = tuple(all(model.nodes[n][1] > -6.0 and abs(model.nodes[n][0]) < 9.0
                          for n in element) for element in model.elements)
        assert sum(under) > 10
        run = sr.trial(model, 1, before, 1.25, elastic=under, variant=RUST)
        assert run.row.converged


class TestTheRun:
    def test_one_and_four_processes(self):
        model = _model([0.9, 0.9])
        heard = []
        one = sr.run(model, 1, COARSE, variant=RUST, progress=heard.append)
        assert one.workers == 1 and one.result.reason == sr.FOUND
        assert 1.0 < one.result.factor < 1.25
        assert {t.payload.process for t in one.result.trials} == {os.getpid()}
        assert [t.row for t in heard] == _rows(one)                    # one at a time, in order
        with _Executable():
            four = sr.run(model, 1, COARSE, variant=RUST, workers=4)
        assert four.workers == 4
        assert _summary(four) == _summary(one)
        processes = {t.payload.process for t in four.result.trials}
        assert os.getpid() not in processes and 1 < len(processes) <= 4, processes
        assert four.result.batches < one.result.batches and four.result.discarded > 0
        for a, b in zip(one.result.trials, four.result.trials):
            if a.converged:
                _same(a.payload.outcome, b.payload.outcome)
        # the state before, given: the same
        given = sr.run(model, 1, COARSE, variant=RUST,
                       before=analysis.stage_from(model, 0, None, RUST))
        assert _summary(given) == _summary(one)
        # and another state, another run: the trials start from it
        other = sr.run(model, 1, COARSE, variant=RUST,
                       before=analysis.stage_from(_model([0.5, 0.9]), 0, None, RUST))
        assert _rows(other) != _rows(one)

    def test_the_sweep(self):
        model = _model([0.9, 0.9])
        settings = sr.Settings(mode=sr.SWEEP, initial=1.0, step=0.1, final=1.2)
        one = sr.run(model, 1, settings, variant=RUST)
        assert [t.factor for t in one.result.trials] == [1.0, 1.1, 1.2]
        assert [t.converged for t in one.result.trials] == [True, True, False]
        with _Executable():
            three = sr.run(model, 1, settings, variant=RUST, workers=3)
        assert _summary(three) == _summary(one) and three.result.batches == 1


class TestTheStop:
    def test_between_two_trials(self):
        model = _model([0.9, 0.9])
        heard = []
        try:
            sr.run(model, 1, COARSE, variant=RUST, progress=heard.append,
                   should_stop=lambda: len(heard) >= 1)
        except solver.Cancelled as err:
            assert "before the trial" in str(err), err
        else:
            raise AssertionError("not stopped")
        assert len(heard) == 1

    def test_inside_one(self):
        model = _model([0.9, 0.9])
        before = analysis.stage_from(model, 0, None, RUST)
        asked = []

        def stop():
            asked.append(1)
            return len(asked) > 5
        heard = []
        try:
            sr.run(model, 1, COARSE, variant=RUST, before=before, progress=heard.append,
                   should_stop=stop)
        except solver.Cancelled as err:
            assert "increment" in str(err), err
        else:
            raise AssertionError("not stopped")
        assert heard == []

    def test_in_the_pool(self):
        model = _model([0.9, 0.9])
        before = analysis.stage_from(model, 0, None, RUST)
        heard = []
        with _Executable():
            try:
                sr.run(model, 1, COARSE, variant=RUST, before=before, workers=2,
                       progress=heard.append, should_stop=lambda: True)
            except solver.Cancelled:
                pass
            else:
                raise AssertionError("not stopped")
        assert heard == []


class _FakeFuture:
    def __init__(self, fn, args, broken, memory):
        self.fn, self.args, self.broken, self.memory = fn, args, broken, memory

    def result(self):
        from concurrent.futures.process import BrokenProcessPool
        from dataclasses import replace
        if self.broken:
            raise BrokenProcessPool("a process of the pool died")
        return replace(self.fn(self.args), memory=self.memory)

    def done(self):
        return True

    def cancel(self):
        return True


class _FakePool:
    """A pool that runs each task here; ``breaks`` of them die, and each
    one says ``memory`` as its process's peak."""

    def __init__(self, workers, breaks, memory):
        self.workers, self.breaks, self.memory = workers, breaks, memory

    def submit(self, fn, args):
        return _FakeFuture(fn, args, self.breaks, self.memory)


GIB = 1024 ** 3


class TestABrokenPool:
    """v0.0.29 (spec 009, part D; the owner's decision of 2026-12-05): a
    process of the pool that dies (out of memory with a fine mesh) does not
    end the run: the batch is computed again in half the processes, down to
    one, with the same trials; one that dies alone ends it."""

    def _run(self, breaking, workers=8, free=10 ** 15, memory=GIB):
        import concurrent.futures as cf
        made = []

        def borrow(n):
            made.append(n)
            return _FakePool(n, n in breaking, memory)

        def fake_wait(pending, timeout=None, return_when=None):
            return set(pending), set()
        model = _model([0.9, 0.9])
        before = analysis.stage_from(model, 0, None, RUST)
        held = sr._Pool(borrow, lambda: None, workers, free)
        oracle = sr._in_pool(held, model, 1, before, None, None, RUST, None, None)
        real = cf.wait
        cf.wait = fake_wait
        try:
            result = sr.run_mode(oracle, COARSE, workers)
        finally:
            cf.wait = real
            sr._WORKER_KEPT.clear()         # the fake ran the workers' trials here (rule 5)
        return result, held, made

    def test_halved_with_the_same_trials(self):
        result, held, made = self._run({8, 4})
        assert made == [8, 4, 2] and held.workers == 2 and held.broken == 2
        one = sr.run(_model([0.9, 0.9]), 1, COARSE, variant=RUST)
        assert [t.payload.row for t in result.trials] == [t.payload.row for t in one.result.trials]

    def test_one_that_dies_alone_ends_it(self):
        from concurrent.futures.process import BrokenProcessPool
        try:
            self._run({2, 1}, workers=2)
        except BrokenProcessPool:
            pass
        else:
            raise AssertionError("a pool of one that died went on")


class TestTheMemory:
    """v0.0.29 (spec 009, part D; the owner's decision of 2026-12-05): the
    processes are cut, after a batch, to those that fit in the memory free
    before the pool was opened at the largest peak a trial said (with the
    core's reserve of 20 %: 4 GiB free at 1 GiB each are 3), with the same
    trials; the memory free and the peak each move the number (rule 7)."""

    _run = TestABrokenPool._run

    def test_cut_to_what_fits(self):
        result, held, made = self._run(set(), free=4 * GIB)
        assert made == [8, 3] and held.workers == 3 and (held.cut, held.broken) == (1, 0)
        assert held.memory == GIB
        one = sr.run(_model([0.9, 0.9]), 1, COARSE, variant=RUST)
        assert [t.payload.row for t in result.trials] == [t.payload.row for t in one.result.trials]

    def test_the_free_memory_and_the_peak_move_it(self):
        assert self._run(set(), free=8 * GIB)[2] == [8, 6]
        assert self._run(set(), free=4 * GIB, memory=GIB // 2)[2] == [8, 6]
        assert self._run(set(), free=100 * GIB)[2] == [8]          # they all fit: not cut

    def test_not_known_is_not_cut(self):
        held = sr._Pool(lambda n: None, lambda: None, 8, None)
        held.free = None                         # available_memory could not read it
        held.fit(100 * GIB)
        assert (held.workers, held.cut) == (8, 0)

    def test_the_largest_peak_is_kept(self):
        # the peak of a process is the largest of its life, but another process may say less
        made = []
        held = sr._Pool(lambda n: made.append(n), lambda: None, 8, 4 * GIB)
        held.fit(GIB)
        held.fit(GIB // 4)
        assert held.memory == GIB and made == [8, 3] and held.cut == 1

    def test_cut_then_broken(self):
        result, held, made = self._run({3}, free=4 * GIB)
        assert made == [8, 3, 1] and (held.cut, held.broken) == (1, 1)

    def test_a_real_pool_says_its_peak(self):
        import ogr_core.processes as proc
        model = _model([0.9, 0.9])
        free = sr.run(model, 1, COARSE, variant=RUST, workers=2)
        assert free.workers == free.asked == 2 and free.cut == 0
        peaks = [t.payload.memory for t in free.result.trials]
        assert all(p is not None and p > 0 for p in peaks), peaks
        assert free.memory == max(peaks)
        real = proc.available_memory
        proc.available_memory = lambda platform=None: 1     # nothing fits: one process
        try:
            tight = sr.run(model, 1, COARSE, variant=RUST, workers=2)
        finally:
            proc.available_memory = real
        assert (tight.workers, tight.asked, tight.cut) == (1, 2, 1)
        assert _rows(tight) == _rows(free)
        here = sr.run(model, 1, COARSE, variant=RUST)
        assert here.memory is None and all(t.payload.memory is None for t in here.result.trials)


class TestOneBlasThread:
    """v0.0.30 (spec 009, part D; the owner's decision of 2026-12-06): the
    processes of the pool start with one thread of BLAS, set in this
    process's environment while the pool lives and given back after; with
    the threads by default, on Windows, each process reserved a buffer per
    thread (its peak, committed memory, says it); the trials the same."""

    def test_the_workers_start_with_it(self):
        import ogr_core.processes as proc
        keys = list(sr.BLAS_THREADS)
        old = {k: os.environ.get(k) for k in keys}
        os.environ[keys[0]] = "7"
        os.environ.pop(keys[1], None)
        try:
            with sr.one_blas_thread():
                assert all(os.environ[k] == "1" for k in keys)
                with proc.pool_scope():
                    pool = proc.current_pool_scope().borrow(1)
                    seen = [pool.submit(os.getenv, k).result() for k in keys]
            assert seen == ["1"] * len(keys)
            assert os.environ[keys[0]] == "7" and keys[1] not in os.environ
        finally:
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    def test_it_lowers_the_peak(self):
        import sys
        model = _model([0.9, 0.9])
        one = sr.run(model, 1, COARSE, variant=RUST, workers=2)
        threads = sr.BLAS_THREADS
        sr.BLAS_THREADS = {}                          # the threads by default
        try:
            many = sr.run(model, 1, COARSE, variant=RUST, workers=2)
        finally:
            sr.BLAS_THREADS = threads
        assert _rows(one) == _rows(many)
        if sys.platform == "win32" and (os.cpu_count() or 1) >= 8:
            # a buffer per thread and per BLAS (NumPy's and SciPy's), committed: hundreds of MB
            assert one.memory < many.memory - 100 * 1024 ** 2, (one.memory, many.memory)
