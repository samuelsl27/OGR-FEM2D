# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The shear strength reduction (SSR) of the engine (spec 009; the
documentation, docs/motor/reduccion.md): the search of the critical factor
and the sweep (D1, D2, D18), over an oracle that says, for a batch of
factors, which trials converge.

The search (D1): a first trial at the estimate (1.0 by default); while the
trials converge, up by the step (0.5) up to the first that does not; while
they do not, down to the half up to the first that does; then a bisection
between the largest factor that converges and the smallest that does not,
until they are at most the tolerance (0.01) apart. **The critical factor is
the largest that converges**, and the result gives the interval too. The
factors are the sums and halves themselves, not rounded. Limits: F between
f_min and f_max (0.01 and 100), at most max_trials trials (40). It stops
for one of four reasons (RF-4): ``found``; ``upper_bound``, every trial
converged up to f_max (a lower bound of the factor); ``none_converged``,
none did down to f_min (no factor); ``trials_exhausted``, the interval
reached. The bisection rests on the monotony of the problem in F: a factor
that has a solution has one at every smaller factor (Sysala et al. 2021,
IJNAMG 45, Lemma 3.1, p. 6 of the arXiv copy, proved for the associated
law); its algorithm is that of Farnsworth (2015, p. 14).

The sweep (D2): every factor from the estimate to the final one by the
step; the critical, the largest that converged before the first that did
not.

**Several processes (D18).** The oracle receives a batch of factors (each
an independent trial from the same state, D4) and answers each. With a
width W > 1 the search asks, in one batch, the next trials of its own tree
of decisions (both answers of the next trial, and theirs, level by level up
to W), and then walks the path of the answers. Only the trials on the path
of the search in series count: the trials, the factor, the interval and the
reason are the same with any width; those off the path are discarded, and
counted. The sweep asks all its factors, W at a time.

**The trial (D4, RF-5).** ``trial`` solves the stage of the SSR again from
the state at the end of the stage before it (``analysis.stage_from``), with
the model of the trial (``trial_model``): every material marked to be
reduced, reduced by F (``reference/reduction.py``), and the elements the
areas leave out (D12) on an elastic copy of their material, appended to the
table. The starting stresses go back to the reduced surfaces first
(``project_start``, Ugai 1989). The trial is a function of the model, the
state and F alone: the order in which the trials are computed changes none
of them. One that does not converge (the criterion of spec 007, D3) leaves
its row (``reached``, ``smallest``, its increments), not its fields.

**The run** (``run``): the stages before that of the SSR once, unless their
state is given (the program's ``calculate`` gives it, spec 009, T12), then
the search or the sweep with the trials as the oracle: in this process with
one worker; with W > 1, in a pool of W processes of ``ogr_core.processes``
(borrowed from the ``pool_scope`` open on the thread, or one of its own),
each trial in its own task with the model and the state sent with it (the
scope caches nothing). The processes are as many as fit in the memory
(``_Pool``): every trial says the peak memory of the process that computed
it, and after each batch the pool is cut, if it must be, to the processes
that fit in the memory that was free before it was opened
(``ogr_core.processes.workers_for_memory``); a process of the pool that dies
anyway (out of memory, with a fine mesh), or whose trial is refused memory
(MemoryError), does not end the run: the batch is computed again in half
the processes, down to one. In one process, or in this one, it ends it with
its error: a trial with no memory has not failed to converge, and it is
never an answer of the search (038-11). The trials are the same
with any number of processes (D18): only the time changes, and the result
says the processes it ended with, the ones asked, and how many times the
pool was cut for memory or broke. The processes of the pool start with one
thread of BLAS (``BLAS_THREADS``, in the environment while the pool lives):
with the threads by default each process reserved a buffer per thread of
the machine (2.4 GiB of peak per process in case 017 on 32 threads, 0.9
with one; the trials the same), spec 009, part D. ``progress`` hears every trial computed, as it ends;
``should_stop`` is asked between the trials and, in this process, before
every correction of a trial; in the pool, the stop sets the pool's event,
which the running trials read before every correction
(``processes.stop_requested``). A stop leaves ``run`` with
``solver.Cancelled``. Neither changes a number.

Author: Samuel Sáez López
"""
from __future__ import annotations

import contextlib
import math
import os
import time
from concurrent.futures.process import BrokenProcessPool
from dataclasses import dataclass, replace
from typing import Any, Callable, NamedTuple, Optional, Sequence

from . import analysis
from .model import EngineModel, Material, law_at
from .reference import solver
from .reference import joint as _joint
from .reference.anisotropic import ELASTIC_LAWS
from .reference.elastic import Elastic
from .reference.reduction import reduced

SEARCH, SWEEP = "search", "sweep"
MODES = (SEARCH, SWEEP)
#: why a search or a sweep stopped (RF-4)
FOUND, UPPER_BOUND, NONE_CONVERGED, TRIALS_EXHAUSTED = (
    "found", "upper_bound", "none_converged", "trials_exhausted")


@dataclass(frozen=True)
class Settings:
    """How the critical factor is searched (D1, D2): the mode, the estimate
    the first trial is at, the step up (and of the sweep), the tolerance of
    the bisection (absolute), the final factor of the sweep, the limits of F
    and of the number of trials. The defaults are D1's, written in the file
    and shown with the result (rule 12)."""
    mode: str = SEARCH
    initial: float = 1.0
    step: float = 0.5
    tolerance: float = 0.01
    final: float = 2.0
    f_min: float = 0.01
    f_max: float = 100.0
    max_trials: int = 40

    def problems(self) -> list[str]:
        """Why these settings cannot be used (empty when they can)."""
        out = []
        numbers = (self.initial, self.step, self.tolerance, self.final, self.f_min, self.f_max)
        if self.mode not in MODES:
            out.append(f"the mode {self.mode!r} is not one of {MODES}")
        if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in numbers):
            return out + ["the factors, the step and the tolerance need finite numbers"]
        if not 0.0 < self.f_min < self.f_max:
            out.append("the limits need 0 < f_min < f_max")
        elif not self.f_min <= self.initial <= self.f_max:
            out.append("the estimate needs f_min <= initial <= f_max")
        if not self.step > 0.0:
            out.append("the step needs to be > 0")
        if not self.tolerance > 0.0:
            out.append("the tolerance needs to be > 0")
        if self.mode == SWEEP and not self.initial < self.final <= self.f_max:
            out.append("the sweep needs initial < final <= f_max")
        if not (isinstance(self.max_trials, int) and self.max_trials >= 1):
            out.append("the number of trials needs a whole number >= 1")
        return out


class Answer(NamedTuple):
    """What the oracle says of one factor: whether its trial converged, and
    whatever the caller keeps of it (the trial's row and fields)."""
    converged: bool
    payload: Any = None


class Trial(NamedTuple):
    """A trial of the result: its factor, whether it converged, its payload."""
    factor: float
    converged: bool
    payload: Any = None


@dataclass(frozen=True)
class Result:
    """The critical factor (None when no trial converged), the interval
    reached (the largest factor that converged and the smallest that did
    not; None where there is none), the reason it stopped, the trials in the
    order of the search in series, and how many trials were computed in all
    (with the discarded ones, D18) in how many batches."""
    factor: Optional[float]
    interval: tuple[Optional[float], Optional[float]]
    reason: str
    trials: tuple[Trial, ...]
    computed: int
    batches: int

    @property
    def discarded(self) -> int:
        return self.computed - len(self.trials)


#: The oracle: the answers of a batch of factors, in their order.
Oracle = Callable[[Sequence[float]], Sequence[Any]]


class _State(NamedTuple):
    lo: Optional[float]     # the largest factor that converged
    hi: Optional[float]     # the smallest that did not
    count: int              # the trials on the path so far


def _natural_next(s: _State, st: Settings) -> Optional[float]:
    """The next factor of the search in series from ``s``, or None when it
    has finished (D1)."""
    if s.lo is None and s.hi is None:
        return st.initial
    if s.hi is None:                                   # all converged: up
        return None if s.lo >= st.f_max else min(s.lo + st.step, st.f_max)
    if s.lo is None:                                   # none converged: down
        return None if s.hi <= st.f_min else max(0.5 * s.hi, st.f_min)
    if s.hi - s.lo <= st.tolerance:
        return None
    return 0.5 * (s.lo + s.hi)


def _next(s: _State, st: Settings) -> Optional[float]:
    return None if s.count >= st.max_trials else _natural_next(s, st)


def _advance(s: _State, factor: float, converged: bool) -> _State:
    return _State(factor if converged else s.lo, s.hi if converged else factor, s.count + 1)


def _answer(raw) -> Answer:
    return raw if isinstance(raw, Answer) else Answer(bool(raw))


def _ask(oracle: Oracle, factors: list[float]) -> list[Answer]:
    answers = [_answer(a) for a in oracle(list(factors))]
    if len(answers) != len(factors):
        raise ValueError(f"the oracle answered {len(answers)} of {len(factors)} factors")
    return answers


def _batch(s: _State, st: Settings, known: dict, width: int) -> list[float]:
    """The next trials of the tree of decisions from ``s``, level by level,
    that are not known yet: at most ``width`` (D18)."""
    out, level = [], [s]
    while level and len(out) < width:
        following = []
        for state in level:
            f = _next(state, st)
            if f is None:
                continue
            if f in known:
                following.append(_advance(state, f, known[f].converged))
                continue
            if f not in out:
                out.append(f)
                if len(out) == width:
                    break
            following += [_advance(state, f, True), _advance(state, f, False)]
        level = following
    return out


def search(oracle: Oracle, settings: Settings = Settings(), width: int = 1) -> Result:
    """The search of D1 (the module's notes), asking the oracle in batches
    of at most ``width`` factors (D18); the result does not depend on
    ``width``."""
    _check(settings, width)
    known: dict[float, Answer] = {}
    state, path, batches = _State(None, None, 0), [], 0
    while True:
        f = _next(state, settings)
        if f is None:
            break
        if f not in known:
            batch = _batch(state, settings, known, width)
            known.update(zip(batch, _ask(oracle, batch)))
            batches += 1
        answer = known[f]
        path.append(Trial(f, answer.converged, answer.payload))
        state = _advance(state, f, answer.converged)
    if _natural_next(state, settings) is not None:
        reason = TRIALS_EXHAUSTED
    elif state.hi is None:
        reason = UPPER_BOUND
    elif state.lo is None:
        reason = NONE_CONVERGED
    else:
        reason = FOUND
    return Result(state.lo, (state.lo, state.hi), reason, tuple(path), len(known), batches)


def sweep_factors(settings: Settings) -> list[float]:
    """The factors of the sweep: initial + k step up to the final one, each
    computed from the estimate (not added up); at most max_trials."""
    st = settings
    n = int(math.floor((st.final - st.initial) / st.step * (1.0 + 1e-12))) + 1
    out = [st.initial + k * st.step for k in range(n)]
    return out[:st.max_trials]


def sweep(oracle: Oracle, settings: Settings, width: int = 1) -> Result:
    """The sweep of D2: every factor, ``width`` at a time; the critical, the
    largest that converged before the first that did not."""
    _check(settings, width)
    factors = sweep_factors(settings)
    answers, batches = [], 0
    for i in range(0, len(factors), width):
        answers += _ask(oracle, factors[i:i + width])
        batches += 1
    trials = tuple(Trial(f, a.converged, a.payload) for f, a in zip(factors, answers))
    first_failed = next((t.factor for t in trials if not t.converged), None)
    before = [t.factor for t in trials if t.converged
              and (first_failed is None or t.factor < first_failed)]
    lo = before[-1] if before else None
    full = len(sweep_factors(Settings(**{**settings.__dict__, "max_trials": 10 ** 9})))
    if first_failed is None:
        reason = TRIALS_EXHAUSTED if full > len(factors) else UPPER_BOUND
    else:
        reason = NONE_CONVERGED if lo is None else FOUND
    return Result(lo, (lo, first_failed), reason, trials, len(trials), batches)


def run_mode(oracle: Oracle, settings: Settings, width: int = 1) -> Result:
    """The search or the sweep, as the settings say."""
    return (search if settings.mode == SEARCH else sweep)(oracle, settings, width)


def _check(settings: Settings, width: int) -> None:
    found = settings.problems()
    if found:
        raise ValueError("; ".join(found))
    if not (isinstance(width, int) and width >= 1):
        raise ValueError(f"the width needs a whole number >= 1, not {width!r}")


# ---------------------------------------------------------------- the trial

class NothingToReduce(ValueError):
    """No element of the trials has a strength to reduce: every one is
    elastic, not marked or left out by the areas. The model is stable for
    any factor, and there is no SSR to do (spec 009, edge cases)."""


def trial_model(m: EngineModel, factor: float, reduce: Optional[Sequence[bool]] = None,
                elastic: Optional[Sequence[bool]] = None) -> EngineModel:
    """The model of the trial with ``factor`` (D4, D11, D12): the material
    ``k`` reduced by ``factor`` where ``reduce[k]`` (None: all of them), the
    element ``e`` on an elastic copy of its material where ``elastic[e]``
    (None: none), appended to the table after the materials of ``m``, with
    the same unit weight. Only the materials in use by an element that is
    not elastic are reduced; one that cannot be raises
    ``reduction.NotReducible``. With factor 1 and no element elastic it is
    ``m`` with the same laws, bit for bit."""
    n_materials, n_elements = len(m.materials), len(m.elements)
    reduce = (True,) * n_materials if reduce is None else tuple(bool(x) for x in reduce)
    elastic = (False,) * n_elements if elastic is None else tuple(bool(x) for x in elastic)
    if len(reduce) != n_materials:
        raise ValueError(f"one mark per material: {len(reduce)} for {n_materials}")
    if len(elastic) != n_elements:
        raise ValueError(f"one mark per element: {len(elastic)} for {n_elements}")
    # the materials of the model and those of each stage (spec 012, D3)
    tables = [m.element_material] + [s.element_material for s in m.stages
                                     if s.element_material is not None]
    plastic_use = {k for table in tables for k, out in zip(table, elastic) if not out}
    materials = [Material(reduced(mat.law, factor), mat.unit_weight,
                          point_values=_reduced_values(mat, factor))
                 if reduce[k] and k in plastic_use else mat
                 for k, mat in enumerate(m.materials)]
    copies: dict[int, int] = {}

    def copied(table):
        out_table = list(table)
        for e, out in enumerate(elastic):
            if not out:
                continue
            k = table[e]
            if k not in copies:
                law, weight = m.materials[k].law, m.materials[k].unit_weight
                copies[k] = len(materials)
                # an elastic copy keeps the E of each point (spec 020, D12)
                young = tuple((n, v) for n, v in m.materials[k].point_values if n == "young")
                materials.append(Material(law if isinstance(law, ELASTIC_LAWS)
                                          else Elastic(law.young, law.poisson), weight,
                                          point_values=young))
            out_table[e] = copies[k]
        return tuple(out_table)
    element_material = copied(m.element_material)
    stages = tuple(s if s.element_material is None
                   else replace(s, element_material=copied(s.element_material))
                   for s in m.stages)
    out = replace(m, materials=tuple(materials), element_material=element_material)
    if m.joint_laws:
        # the joints (spec 015, D11): each law reduced if it is marked to be
        out = replace(out, joint_laws=tuple(_joint.reduced(law, factor) for law in m.joint_laws))
    return out if stages == m.stages else replace(out, stages=stages)


def _reduced_values(mat: Material, factor: float):
    """The values per point of a material reduced (spec 020, D12): the law of
    each point reduced by its own rule, and its varying parameters read back,
    so that every rule of reduction.py holds point by point."""
    if not mat.point_values or factor == 1.0:
        return mat.point_values
    names = [name for name, _ in mat.point_values]
    n = len(mat.point_values[0][1])
    out = {name: [None] * n for name in names}
    for g in range(n):
        if all(values[g] is None for _, values in mat.point_values):
            continue
        law = reduced(law_at(mat, g), factor)
        for name, values in mat.point_values:
            # where the point takes the material's, the reduced material's
            out[name][g] = None if values[g] is None else getattr(law, name)
    return tuple((name, tuple(out[name])) for name in names)


def material_changes(m: EngineModel, stage: int) -> int:
    """How many elements active in ``stage`` and in the stage before have
    another law in ``stage`` (spec 038, D28): the trials start from the end
    of the stage before, so their factor measures that change too."""
    if stage == 0:
        return 0
    now, before = m.stages[stage], m.stages[stage - 1]
    a, b = (m.element_material if s.element_material is None else s.element_material
            for s in (now, before))
    return sum(1 for e in range(len(m.elements))
               if now.active[e] and before.active[e] and a[e] != b[e]
               and m.materials[a[e]].law != m.materials[b[e]].law)


def reducible(m: EngineModel, reduce: Optional[Sequence[bool]] = None,
              elastic: Optional[Sequence[bool]] = None) -> int:
    """How many elements of the trials have a strength to reduce, those of
    the joints included (the joint elements and the stretches of the XFEM
    joints); raises ``NothingToReduce`` when none has, and
    ``reduction.NotReducible`` when a marked material in use cannot be
    reduced (D9)."""
    probe = trial_model(m, 2.0, reduce, elastic)
    tables = [(m.element_material, probe.element_material)] + [
        (s.element_material, t.element_material) for s, t in zip(m.stages, probe.stages)
        if s.element_material is not None]
    count = len({e for _, table in tables for e, k in enumerate(table)
                 if k < len(m.materials) and probe.materials[k].law is not m.materials[k].law})
    # and the joint elements and the XFEM stretches whose law is reduced (spec
    # 015, D11; spec 031, D15)
    count += sum(1 for part in (m.joints, m.xfem_segments) for x in part
                 if probe.joint_laws[x.law] is not m.joint_laws[x.law])
    if not count:
        raise NothingToReduce("no element and no joint has a strength to reduce: every one is "
                              "elastic, not marked or an element out of the areas, and the "
                              "model is stable for any factor")
    return count


#: why a trial does not converge, as data (spec 038, D31): the iterations
#: allowed were used up, a point could not be updated, the tangent was
#: singular, the line search failed, the forced regularized path failed
ITERATIONS, POINT, TANGENT, LINE_SEARCH, REGULARIZED = CAUSES = (
    "iterations", "point", "tangent", "line_search", "regularized")
_CAUSE_OF = {solver.NotConvergedError: ITERATIONS, solver.StateUpdateError: POINT,
             solver.SingularTangentError: TANGENT, solver.LineSearchError: LINE_SEARCH,
             solver.RegularizedPathError: REGULARIZED}


class Row(NamedTuple):
    """A trial of the table (RF-10): the factor; whether it converged; when
    it converged, whether the stage was solved (False: it changed nothing,
    ``solver.NoLoadError``) and the largest displacement of a node during
    the trial; when it did not, the fraction of the stage's load it reached,
    the smallest increment tried and why it failed; and in both, the
    iterations and the increments tried, and whether the regularized path of
    spec 011 was taken (D21: converged by it, or tried and failed). One that
    did not converge says also its ``cause`` (CAUSES) and where it stopped
    (spec 038, D25 and D31): ``place`` (x, y) and, when it was a point that
    could not be updated, its ``element``. A trial whose first increment
    failed reached 0 (D21 of the same spec). The same with any process,
    order or progress."""
    factor: float
    converged: bool
    solved: bool
    reached: float
    smallest: Optional[float]
    displacement: Optional[float]
    iterations: int
    increments: tuple
    failure: str = ""
    regularized: bool = False
    cause: str = ""
    place: Optional[tuple] = None
    element: Optional[int] = None


@dataclass(frozen=True)
class TrialRun:
    """A trial computed: its row, its fields when it converged (the stage's
    outcome; None when it did not), and what changes from run to run: the
    seconds it took, the process that computed it and, in a worker of the
    pool, that process's peak memory in bytes so far
    (``ogr_core.processes.peak_memory``; None here)."""
    row: Row
    outcome: Optional[analysis.StageOutcome]
    seconds: float
    process: int
    memory: Optional[int] = None


def trial(m: EngineModel, stage: int, before: Optional[analysis.StageOutcome], factor: float,
          reduce: Optional[Sequence[bool]] = None, elastic: Optional[Sequence[bool]] = None,
          variant=solver.REFERENCE, should_stop: Optional[Callable[[], bool]] = None
          ) -> TrialRun:
    """The trial with ``factor``: stage ``stage`` of the model of the trial
    solved from ``before`` (the module's notes)."""
    clock = time.perf_counter()
    model = trial_model(m, factor, reduce, elastic)
    try:
        out = analysis.stage_from(model, stage, before, variant, None, should_stop,
                                  project_start=True)
    except solver.STAGE_FAILURES as err:
        increments = tuple(err.increments)
        # a failure that says nothing of the load it reached accepted no
        # increment: nought of the load (spec 038, D21)
        row = Row(factor, False, False, float(err.reached or 0.0),
                  None if err.smallest is None else float(err.smallest), None,
                  sum(inc.iterations for inc in increments), increments,
                  f"{type(err).__name__}: {err}" + (
                      f"; the regularized path: {err.regularized}"
                      if getattr(err, "regularized", None) else ""),
                  isinstance(err, solver.RegularizedPathError)
                  or bool(getattr(err, "regularized", None)),
                  next(c for k, c in _CAUSE_OF.items() if isinstance(err, k)),
                  getattr(err, "place", None), getattr(err, "at_element", None))
        return TrialRun(row, None, time.perf_counter() - clock, os.getpid())
    start = (before.displacement if before is not None else [0.0] * len(out.displacement))
    moved = [a - b for a, b in zip(out.displacement, start)]
    largest = max((math.hypot(moved[2 * n], moved[2 * n + 1])
                   for n in range(len(moved) // 2)), default=0.0)
    row = Row(factor, True, out.solved, 1.0, None, largest,
              sum(inc.iterations for inc in out.increments), tuple(out.increments),
              regularized=out.regularized is not None)
    return TrialRun(row, out, time.perf_counter() - clock, os.getpid())


# ---------------------------------------------------------------- the run

@dataclass(frozen=True)
class Reduction:
    """A strength reduction: the stage it was done on, its settings, the
    processes its trials ran in (at the end), how many elements had their
    strength reduced, and the search's result, whose trials carry a
    ``TrialRun`` each; and the processes asked, how many times the pool
    was cut to the memory, how many times it was halved because a process
    died or was refused memory, and the
    largest peak memory of a process, in bytes (``_Pool``; 0 and None in
    this process)."""
    stage: int
    settings: Settings
    workers: int
    reduced_elements: int
    result: Result
    asked: int = 0
    cut: int = 0
    broken: int = 0
    memory: Optional[int] = None


def _variant_named(name: str):
    if name == solver.REFERENCE.name:
        return solver.REFERENCE
    from .compiled import RUST
    if name == RUST.name:
        return RUST
    raise ValueError(f"no variant of the engine called {name!r}")


#: in a worker of the pool, the elastic stiffnesses kept from one trial to the next (spec
#: 011, A3); never filled in the process that runs the search
_WORKER_KEPT: dict = {}

#: the environment the processes of the pool start with: one thread of BLAS each (spec 009,
#: part D; the owner's decision of 2026-12-06). It must be there before a process imports
#: NumPy, so it is set in this process while the pool lives, and its processes inherit it
BLAS_THREADS = {"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}


@contextlib.contextmanager
def one_blas_thread():
    """``BLAS_THREADS`` in this process's environment while it lasts (for
    the processes started inside), and the environment as it was after."""
    old = {k: os.environ.get(k) for k in BLAS_THREADS}
    os.environ.update(BLAS_THREADS)
    try:
        yield
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def _work(task) -> TrialRun:
    """A trial in a worker of the pool (module level: the pool pickles it
    by name); it stops when the pool's event is set."""
    from ogr_core.processes import peak_memory, stop_requested
    m, stage, before, factor, reduce, elastic, variant = task
    with solver.elastic_kept(_WORKER_KEPT):
        run_ = trial(m, stage, before, factor, reduce, elastic, _variant_named(variant),
                     stop_requested)
    return replace(run_, memory=peak_memory())


def _here(m, stage, before, reduce, elastic, variant, progress, should_stop) -> Oracle:
    def oracle(factors):
        answers = []
        for f in factors:
            if should_stop is not None and should_stop():
                raise solver.Cancelled(f"stopped before the trial with F = {f:.6g}")
            run_ = trial(m, stage, before, f, reduce, elastic, variant, should_stop)
            if progress is not None:
                progress(run_)
            answers.append(Answer(run_.row.converged, run_))
        return answers
    return oracle


#: what a pool of too many processes for the memory gives: one that died, or a trial that
#: was refused memory (038-11). The batch is then computed again in half of them
NO_ROOM = (BrokenProcessPool, MemoryError)


class _Pool:
    """The pool of a run's trials and how many processes it has (spec 009,
    part D; the owner's decision of 2026-12-05: limit and recover).

    * ``fit(peak)``: after a batch, the processes are cut to those that fit
      in ``free``, the memory free before the pool was opened (its own
      processes no longer count as free once they live), at ``peak`` bytes
      each, the largest peak a trial has said; never more processes than
      there are (``ogr_core.processes.workers_for_memory``, which does not
      cut when the memory free is not known);
    * ``halve()``: when a process dies anyway (``BrokenProcessPool``) or is
      refused memory (``MemoryError``; ``NO_ROOM`` are both), the batch is
      computed again in a pool of half the processes, down to one.

    The trials are the same with any number of processes (D18), so nothing
    but the time changes. ``borrow(n)`` gives a pool of n processes,
    ``drop()`` drops the one there is; ``free`` is asked of
    ``ogr_core.processes.available_memory`` when not given."""

    def __init__(self, borrow, drop, workers: int, free: Optional[int] = None):
        from ogr_core.processes import available_memory
        self.borrow, self.drop, self.workers = borrow, drop, workers
        self.asked, self.cut, self.broken, self.memory = workers, 0, 0, None
        self.free = available_memory() if free is None else free
        self.pool = borrow(workers)

    def _resize(self, workers: int) -> None:
        self.drop()
        self.workers = workers
        self.pool = self.borrow(workers)

    def fit(self, peak: Optional[int]) -> None:
        from ogr_core.processes import workers_for_memory
        if peak is None:
            return
        self.memory = max(peak, self.memory or 0)
        if self.free is None:                       # not known: not cut
            return
        fits = workers_for_memory(self.workers, self.memory, available=self.free)
        if fits < self.workers:
            self.cut += 1
            self._resize(fits)

    def halve(self) -> None:
        self.broken += 1
        self._resize(max(1, self.workers // 2))


def _in_pool(held: "_Pool", m, stage, before, reduce, elastic, variant, progress,
             should_stop) -> Oracle:
    from ogr_core.processes import wait_or_stop

    def batch(factors):
        futures = {held.pool.submit(_work, (m, stage, before, f, reduce, elastic,
                                            variant.name)): k
                   for k, f in enumerate(factors)}
        answers: list[Any] = [None] * len(factors)
        pending = set(futures)
        peaks = []
        try:
            while pending:
                done, pending = wait_or_stop(pending, should_stop=should_stop, drop=held.drop)
                for future in done:
                    run_ = future.result()
                    if run_.memory is not None:
                        peaks.append(run_.memory)
                    if progress is not None:
                        progress(run_)
                    answers[futures[future]] = Answer(run_.row.converged, run_)
        except BaseException:
            for future in pending:
                future.cancel()
            raise
        held.fit(max(peaks, default=None))
        return answers

    def oracle(factors):
        while True:
            try:
                return batch(factors)
            except NO_ROOM:
                if held.workers == 1:
                    held.drop()
                    raise
                held.halve()
            except BaseException:
                held.drop()
                raise
    return oracle


def run(m: EngineModel, stage: Optional[int] = None, settings: Settings = Settings(),
        reduce: Optional[Sequence[bool]] = None, elastic: Optional[Sequence[bool]] = None,
        variant=solver.REFERENCE, before: Optional[analysis.StageOutcome] = None,
        workers: int = 1, progress: Optional[Callable[[TrialRun], None]] = None,
        should_stop: Optional[Callable[[], bool]] = None) -> Reduction:
    """The strength reduction of stage ``stage`` of ``m`` (None: the last),
    with the materials ``reduce`` marks reduced and the elements ``elastic``
    marks elastic (``trial_model``), from ``before``, the state at the end
    of the stage before (None: computed here, or the initial state for the
    first stage), in ``workers`` processes (the module's notes)."""
    stage = len(m.stages) - 1 if stage is None else stage
    if not 0 <= stage < len(m.stages):
        raise ValueError(f"the model has no stage {stage}")
    if not (isinstance(workers, int) and workers >= 1):
        raise ValueError(f"the processes need a whole number >= 1, not {workers!r}")
    _check(settings, workers)
    count = reducible(m, reduce, elastic)
    if before is None and stage > 0:
        for k, outcome in enumerate(analysis.stages(m, variant, None, should_stop)):
            if k == stage - 1:
                before = outcome
                break
    if workers == 1:
        oracle = _here(m, stage, before, reduce, elastic, variant, progress, should_stop)
        with solver.elastic_kept():                  # the trials share it (spec 011, A3)
            result = run_mode(oracle, settings, 1)
    else:
        from ogr_core.processes import BatchStopped, current_pool_scope, pool_scope
        with one_blas_thread(), pool_scope():
            scope = current_pool_scope()
            held = _Pool(scope.borrow, scope.discard, workers)
            oracle = _in_pool(held, m, stage, before, reduce, elastic, variant, progress,
                              should_stop)
            try:
                result = run_mode(oracle, settings, workers)
            except BatchStopped:
                raise solver.Cancelled("the strength reduction was stopped") from None
        return Reduction(stage, settings, held.workers, count, result, workers, held.cut,
                         held.broken, held.memory)
    return Reduction(stage, settings, workers, count, result)
