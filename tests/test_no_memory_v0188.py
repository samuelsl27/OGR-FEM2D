# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.188 (anomaly 038-11) — memory refused to a factorisation is not a
singular tangent, and never a trial that does not converge.

What it did: the same trial (case 008's footing, F = 1) that reached the
whole load with memory gave, in a process with none left, a trial that did
not converge at 0.17 of it, "the tangent stiffness is singular (the LU is
singular: Generic(OutOfMemory))"; the strength reduction would have taken
it for an answer and given a lower factor.

Invariants protected:

* **the compiled solver, with the process's memory really limited**
  (Windows: a job object on a process of its own): MemoryError with its
  words, both when it is made (its arrays ended the process) and when it
  factorises, and with the memory back the same solver factorises and
  solves;
* **SuperLU's two ways of saying it** (MemoryError with no words, and the
  RuntimeError of a working array) are a MemoryError with words, a zero
  pivot is still a RuntimeError, and no module of the engine calls SuperLU
  another way;
* **a trial** whose factorisation is refused memory raises MemoryError, with
  the two solvers, in the elastic stiffness and in the tangent, and a
  singular tangent is still a row that did not converge;
* **the pools** of the strength reduction and of the probabilistic analysis
  compute the batch again in half the processes, with the same numbers, and
  alone the error ends the run.

Mutations (v0.0.188, by hand): the ones of CHANGELOG_v0.0.188.md. Each one
makes a test fail.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

import _footing as ft
import test_ssr_run_v0026 as pools
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.engine.compiled import RUST, RustVariant
from ogr_fem2d.engine.reference import lu, solver
from ogr_fem2d.engine.reference.solver import _factorised_own
from scipy.sparse import csc_matrix

WORDS = "not enough memory to factorise a system of"

#: run in a process of its own: a Laplacian of a grid of 250 x 250 (its factors are tens of
#: MiB), factorised with 1 MiB more than the process has ever held, and then without a limit
LIMITED = r'''
import ctypes
from ctypes import wintypes as w
import numpy as np
from ogr_fem2d.engine.compiled import RUST

class Basic(ctypes.Structure):
    _fields_ = [("a", ctypes.c_int64), ("b", ctypes.c_int64), ("flags", w.DWORD),
                ("c", ctypes.c_size_t), ("d", ctypes.c_size_t), ("e", w.DWORD),
                ("f", ctypes.c_size_t), ("g", w.DWORD), ("h", w.DWORD)]
class Extended(ctypes.Structure):
    _fields_ = [("basic", Basic), ("io", ctypes.c_uint64 * 6), ("process", ctypes.c_size_t),
                ("job", ctypes.c_size_t), ("p", ctypes.c_size_t), ("q", ctypes.c_size_t)]
class Counters(ctypes.Structure):
    _fields_ = [("cb", w.DWORD), ("faults", w.DWORD), ("sizes", ctypes.c_size_t * 7),
                ("peak", ctypes.c_size_t)]
k = ctypes.WinDLL("kernel32", use_last_error=True)
k.CreateJobObjectW.restype = k.GetCurrentProcess.restype = w.HANDLE
k.CreateJobObjectW.argtypes = [ctypes.c_void_p, w.LPCWSTR]
k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
k.K32GetProcessMemoryInfo.argtypes = [w.HANDLE, ctypes.c_void_p, w.DWORD]
job, me = k.CreateJobObjectW(None, None), k.GetCurrentProcess()
assert k.AssignProcessToJobObject(job, me), ctypes.get_last_error()

def limit(extra):
    c, e = Counters(), Extended()
    c.cb = ctypes.sizeof(c)
    assert k.K32GetProcessMemoryInfo(me, ctypes.byref(c), c.cb)
    if extra is not None:
        e.basic.flags, e.process = 0x100, c.sizes[6] + extra      # JOB_OBJECT_LIMIT_PROCESS_MEMORY
    assert k.SetInformationJobObject(job, 9, ctypes.byref(e), ctypes.sizeof(e))

n = 250
at = np.arange(n * n).reshape(n, n)
right, up = (at[:, :-1].ravel(), at[:, 1:].ravel()), (at[:-1].ravel(), at[1:].ravel())
rows = np.concatenate([at.ravel(), right[0], right[1], up[0], up[1]])
cols = np.concatenate([at.ravel(), right[1], right[0], up[1], up[0]])
values = np.concatenate([np.full(n * n, 5.0), np.full(len(rows) - n * n, -1.0)])
def refused(f):
    limit(1 << 20)
    try:
        f()
        said = "nothing"
    except BaseException as err:
        said = f"{type(err).__name__}: {err}"
    limit(None)
    print(said, flush=True)

refused(lambda: RUST.linear_solver(rows, cols, n * n, at.ravel()))
s = RUST.linear_solver(rows, cols, n * n, at.ravel())
refused(lambda: s.factorize(values))
s.factorize(values)
x = s.solve(np.ones(n * n))
b = np.bincount(rows, values * x[cols])
print("solved", bool(np.abs(b - 1.0).max() < 1e-10))
'''


class TestTheCompiledSolver:
    def test_with_the_memory_limited(self):
        if sys.platform != "win32":
            pytest.skip("the limit of memory of the test is a job object of Windows")
        root = Path(__file__).resolve().parent.parent
        env = dict(os.environ, OPENBLAS_NUM_THREADS="1",
                   PYTHONPATH=os.pathsep.join([str(root), os.environ.get("PYTHONPATH", "")]))
        done = subprocess.run([sys.executable, "-c", LIMITED], cwd=root, env=env, timeout=300,
                              capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        no_memory = f"MemoryError: {WORDS} 62500 unknowns"
        assert done.stdout.split("\n")[:3] == [no_memory, no_memory, "solved True"], done.stdout


class _Splu:
    """SciPy's splu refused by ``error`` while it lasts, from its call
    number ``since``."""

    def __init__(self, error, since=1):
        self.error, self.since, self.calls = error, since, 0

    def __call__(self, matrix):
        self.calls += 1
        if self.calls >= self.since:
            raise self.error
        return self.real(matrix)

    def __enter__(self):
        self.real, lu.splu = lu.splu, self
        return self

    def __exit__(self, *_):
        lu.splu = self.real


def _raised(f):
    try:
        f()
    except Exception as err:            # noqa: BLE001 - what it is, is the test
        return type(err), str(err)
    return None


class TestSuperLU:
    MATRIX = csc_matrix(np.diag([2.0, 4.0, 8.0]))

    def test_refused_memory(self):
        for error in (MemoryError(),
                      RuntimeError("SUPERLU_MALLOC fails for buf in intMalloc() at line 162"),
                      RuntimeError("Not enough memory to perform factorization."),
                      RuntimeError("dLUWorkInit: malloc fails for local iworkptr[]")):
            with _Splu(error):
                assert _raised(lambda: lu.factorised(self.MATRIX)) == (
                    MemoryError, f"{WORDS} 3 unknowns"), error

    def test_a_zero_pivot_is_what_it_was(self):
        singular = csc_matrix(np.array([[1.0, 1.0], [1.0, 1.0]]))
        assert _raised(lambda: lu.factorised(singular)) == (
            RuntimeError, "Factor is exactly singular")

    def test_every_factorisation_goes_through_it(self):
        # the solver's two, the thermal's two and the dynamic start: one that called SciPy's
        # by itself would say a singular system, or nothing, where there was no memory
        engine = Path(lu.__file__).resolve().parent.parent
        own = [f.name for f in sorted(engine.rglob("*.py"))
               if re.search(r"\bsplu\b|\bspsolve\b|\bfactorized\b", f.read_text("utf-8"))]
        assert own == ["lu.py"]

    def test_it_factorises(self):
        assert lu.factorised(self.MATRIX).solve(np.ones(3)).tolist() == [0.5, 0.25, 0.125]


class _SuperLU(RustVariant):
    """The compiled laws with SuperLU's factorisation: the path of the
    reference in a fraction of its time."""
    linear_solver = None


class _Refused(RustVariant):
    """The compiled variant whose factorisation number ``since`` of its life
    is refused by ``error``."""

    def __init__(self, error, since):
        self.error, self.since, self.calls = error, since, 0

    def linear_solver(self, *a):
        real, outer = RUST.linear_solver(*a), self

        class Solver:
            def factorize(self, values):
                outer.calls += 1
                if outer.calls >= outer.since:
                    raise outer.error
                return real.factorize(values)

            def solve(self, rhs):
                return real.solve(rhs)
        return Solver()


class TestATrial:
    """The trial of F = 1 of a stage with yielding points: factorisation 1
    is the elastic one, the rest are tangents."""

    def _model(self):
        return pools._model([0.5, 0.9])

    def test_the_compiled_solver(self):
        model = self._model()
        before = analysis.stage_from(model, 0, None, RUST)
        for since in (1, 2):
            v = _Refused(MemoryError(f"{WORDS} 1 unknowns"), since)
            assert _raised(lambda: sr.trial(model, 1, before, 1.0, variant=v)) == (
                MemoryError, f"{WORDS} 1 unknowns"), since
            assert v.calls == since                # and nothing was cut nor tried again

    def test_superlu(self):
        model, v = self._model(), _SuperLU()
        before = analysis.stage_from(model, 0, None, v)
        for since in (1, 2):
            with _Splu(MemoryError(), since) as splu:
                kind, said = _raised(lambda: sr.trial(model, 1, before, 1.0, variant=v))
            assert kind is MemoryError and said.startswith(WORDS), (since, kind, said)
            assert splu.calls == since

    def test_a_singular_tangent_is_still_a_row(self):
        model = self._model()
        before = analysis.stage_from(model, 0, None, RUST)
        v = _Refused(RuntimeError("the LU is singular: the solution is not finite"), 2)
        row = sr.trial(model, 1, before, 1.0, variant=v).row
        assert (row.converged, row.cause) == (False, sr.TANGENT)
        assert v.calls > 2                         # its increments were cut

    def test_the_two_ways_apart(self):
        class Solver:
            def __init__(self, error):
                self.error = error

            def factorize(self, values):
                raise self.error
        assert _raised(lambda: _factorised_own(Solver(MemoryError("m")), None, 1, 1)) == (
            MemoryError, "m")
        assert _raised(lambda: _factorised_own(Solver(RuntimeError("r")), None, 1, 1))[0] \
            is solver.SingularTangentError


class _NoRoom:
    """The fakes of the test of a broken pool, whose processes are refused
    memory instead of dying."""

    def __enter__(self):
        self.real = pools._FakeFuture.result

        def result(future):
            if future.broken:
                raise MemoryError(f"{WORDS} 1 unknowns")
            return self.real(future)
        pools._FakeFuture.result = result
        return self

    def __exit__(self, *_):
        pools._FakeFuture.result = self.real


class TestThePools:
    _run = pools.TestABrokenPool._run

    def test_the_strength_reduction_in_half(self):
        with _NoRoom():
            result, held, made = self._run({8, 4})
        assert made == [8, 4, 2] and (held.workers, held.broken) == (2, 2)
        one = sr.run(pools._model([0.9, 0.9]), 1, pools.COARSE, variant=RUST)
        assert result.factor == one.result.factor
        assert [t.payload.row for t in result.trials] == [t.payload.row for t in one.result.trials]

    def test_alone_it_ends(self):
        with _NoRoom():
            assert _raised(lambda: self._run({2, 1}, workers=2)) == (
                MemoryError, f"{WORDS} 1 unknowns")

    def test_the_probabilistic_analysis_in_half(self):
        import concurrent.futures as cf
        from contextlib import nullcontext
        from types import SimpleNamespace

        import ogr_core.processes as proc
        from ogr_fem2d.results import probabilistic as pb
        made, added = [], []

        class Future:
            def __init__(self, args, refused):
                self.args, self.refused = args, refused

            def result(self):
                if self.refused:
                    raise MemoryError(f"{WORDS} 1 unknowns")
                return SimpleNamespace(index=self.args[0], memory=None)

            def done(self):
                return True

            def cancel(self):
                return True

        def borrow(n):
            made.append(n)
            return SimpleNamespace(submit=lambda fn, args: Future(args, n in refusing))
        scope = SimpleNamespace(borrow=borrow, discard=lambda: None)
        real = cf.wait, proc.current_pool_scope, proc.pool_scope
        cf.wait = lambda pending, timeout=None, return_when=None: (set(pending), set())
        proc.current_pool_scope, proc.pool_scope = (lambda: scope), (lambda: nullcontext())
        tasks = [(i, None) for i in range(5)]

        def run(workers):
            return pb._in_pool(tasks, RUST, workers, lambda s: added.append(s.index), None)
        try:
            refusing = {4}
            assert run(4) == (2, 4) and made == [4, 2]
            assert added == [0, 1, 2, 3, 4]                       # every one, once
            refusing = {2, 1}
            assert _raised(lambda: run(2)) == (MemoryError, f"{WORDS} 1 unknowns")
            assert made == [4, 2, 2, 1]
        finally:
            cf.wait, proc.current_pool_scope, proc.pool_scope = real
