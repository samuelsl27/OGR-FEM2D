# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The probabilistic analysis of a model, computed and combined (spec 027,
D5-D8, D10-D13, D18; the plan, «Formulación»). The engine does not know of
it (rule 11): every sample is a model (``model/statistics.with_values``)
calculated as any other.

**A sample** (``sample``): the model of the sample is calculated by
``calculate`` itself into a file of its own in a temporary folder (with its
values recovered at the nodes, not compressed), read back as any results
file and gone when its values are taken: so a sample is, bit for bit, the
deterministic calculation of its model (its stages, its strength
reduction). What is taken, per stage it reached (D7):

* every quantity of ``quantities_of`` at the integration points (the
  engine's value with the point's state, ``View.point_values``) and, but
  the displacements, at the nodes of every element (the value recovered
  and drawn, ``drawing.field``'s: the mean drawn is the mean of the
  drawings); the displacements at the nodes;
* the user's tensors at the points (the total and, with water, the
  effective stress, and the strain), whose mean and covariance give the
  deviation of any linear combination of their components (sigma_theta);
* the mode of every point; the largest displacement and the fraction of
  the active points that yielded;

and its strength reduction: the factor, or why there is none. A sample
whose model the program does not take (a ModelError or the engine's
InputError: nu of 0.5, c < 0...) is ``invalid``; one with a stage that did
not converge, ``incomplete`` from that stage on (D6).

**The run** (``run``): the plan of the model (``statistics.plan``); the
samples in this process, or in a pool of processes (the strength
reduction's of spec 009: ``ogr_core.processes``, one thread of BLAS each, cut
to the memory and halved if a process dies), as many as the model's share of
the processors and never more than the samples, in batches of that many;
every sample in a scope of ``solver.elastic_kept`` (the elastic stiffness of
a sample is reused by the next with the same E and nu: the same bits). The
strength reduction of a sample is computed in its process, its trials in
series (D12). **The samples are added in their order** (D13), whatever
order they end in: the numbers are the same, bit for bit, with any number
of processes. ``should_stop`` is asked between the batches and, in the
pool, the running samples stop at their next correction.

**The accumulators** (Welford 1962): per value, n, the mean and the sum of
squares M (of a tensor, the matrix of the products): sigma^2 = M/n with the
point estimates (T08, Eq. 2: the weights are equal, and that is the
variance of the population), M/(n - 1) with Monte Carlo and the Latin
hypercube (D8). With the point estimates a stage that lacks a point has no
statistics (D6): its weights no longer hold.

**The probability of failure** (D10): ``pf_normal`` (the normal of the
mean and the deviation of the factors), ``pf_fraction`` (the fraction of
the samples with F < u, those with no trial that converged counted as
failures), each said with its name; ``crossings`` of the sensitivity
(D11).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
import shutil
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np

from ..engine.model import InputError
from ..engine.reference import solver
from ..model import model as md
from ..model import statistics as st
from . import quantities as qt
from . import store
from .queries import View

#: the states of a sample (D6)
COMPLETE, INCOMPLETE, INVALID = "complete", "incomplete", "invalid"
#: why a strength reduction gave no factor because no trial converged (the
#: engine's reason, strength_reduction.NONE_CONVERGED): a failure (D6)
NONE_CONVERGED = "none_converged"

#: the elastic stiffnesses a process of the pool keeps between its samples
_KEPT: dict = {}


def quantities_of(view: View) -> list[str]:
    """The quantities whose statistics a stage has (D7): those of the
    stresses, the strains and the displacements of the catalogue, the
    effective ones and the pore pressure with water, the excess with a
    coupling, and the strength factor; not the angle, not the axes of a
    material, not the ubiquitous joints, not the state of the laws."""
    kinds = {qt.STRESS, qt.STRAIN, qt.DISPLACEMENT}
    if view.pressures() is not None:
        kinds |= {qt.EFFECTIVE, qt.PORE}
    if view.excess() is not None:
        kinds.add(qt.EXCESS)
    out = []
    for q in qt.CATALOGUE:
        if q.id in qt.MATERIAL_AXES or q.id == qt.UBIQUITOUS or q.unit == qt.ANGLE:
            continue
        if q.kind in kinds or q.id == "strength_factor":
            out.append(q.id)
    return out


def tensor_kinds(view: View) -> list[str]:
    """The tensors whose mean and covariance a stage has (D7)."""
    return [qt.STRESS] + ([qt.EFFECTIVE] if view.pressures() is not None else []) + [qt.STRAIN]


@dataclass
class StageValues:
    """What a sample gives of one stage (the module's notes)."""
    points: dict
    corners: dict
    nodes: dict
    tensors: dict
    #: 1 where the point (the element: some point of it) yielded, 0 where
    #: not; None in a file without modes
    yield_points: np.ndarray | None
    yield_elements: np.ndarray | None
    largest: float
    yielded: float


@dataclass
class Sample:
    """A sample computed: its index, its state and why, its stages, and its
    strength reduction."""
    index: int
    status: str
    reason: str = ""
    stages: list = field(default_factory=list)
    factor: float | None = None
    factor_reason: str = ""
    seconds: float = 0.0
    memory: int | None = None


def stage_values(view: View) -> StageValues:
    """The values of a stage of a sample (D7)."""
    mesh = view.mesh
    n_el, n_per = mesh.elements.shape
    owners = np.repeat(np.arange(n_el), n_per)
    points, corners, nodes = {}, {}, {}
    for q in quantities_of(view):
        kind = qt.get(q).kind
        if kind == qt.DISPLACEMENT:
            nodes[q] = np.asarray(qt.of(q, view.displacement()), dtype=float)
            continue
        points[q] = np.asarray(view.point_values(q), dtype=float)
        at = view.recovered(kind).values                                   # (E, n, 4)
        corners[q] = np.asarray(view.value(q, at.reshape(-1, at.shape[-1]), owners),
                                dtype=float).reshape(n_el, n_per)
    tensors = {k: np.asarray(view.tensor(k), dtype=float) for k in tensor_kinds(view)}
    modes = view.results.modes(view.stage)
    u = view.displacement()
    largest = float(np.nanmax(np.hypot(u[:, 0], u[:, 1]))) if len(u) else 0.0
    live = view.active[mesh.point_element]
    hit = per = None
    yielded = math.nan
    if modes is not None:
        hit = (np.asarray(modes) != 0).astype(float)
        per = np.zeros(n_el)
        np.maximum.at(per, mesh.point_element, hit)
        yielded = float(hit[live].sum()) / max(int(live.sum()), 1)
    return StageValues(points, corners, nodes, tensors, hit, per, largest, yielded)


def sample(index: int, m: md.Model, variant, should_stop=None, folder=None) -> Sample:
    """The sample ``index`` of model ``m`` (the model of the sample, already
    with its values), calculated and read (the module's notes)."""
    from . import calculate as calc
    start = time.monotonic()
    where = Path(tempfile.mkdtemp(prefix="ogr_fem2d_sample_", dir=folder))
    try:
        try:
            done = calc.calculate(m, where / "sample.ogrfem2d", variant, should_stop=should_stop,
                                  level=None)
        except (md.ModelError, InputError) as err:
            return Sample(index, INVALID, str(err).strip().replace("\n", " "),
                          seconds=time.monotonic() - start)
        # not done.path: an incomplete calculation gives None there (v0.0.113,
        # calculate's ``path`` is overwritten by the regularized path of the
        # stage that failed; reported in the changelog of v0.0.114)
        r = store.read(calc.results_path(where / "sample.ogrfem2d"))
        stages = [stage_values(View(r, k)) for k in range(r.n_stages)]
        status = COMPLETE if done.status == store.COMPLETE else INCOMPLETE
        if done.status == store.CANCELLED:
            raise solver.Cancelled(done.reason)
        reason = "" if status == COMPLETE else done.reason
        return Sample(index, status, reason, stages, done.ssr_factor, done.ssr_reason,
                      time.monotonic() - start)
    finally:
        shutil.rmtree(where, ignore_errors=True)


def _work(task) -> Sample:
    """A sample in a process of the pool (module level: pickled by name);
    it stops when the pool's event is set."""
    from ogr_core.processes import peak_memory, stop_requested
    from ..engine.strength_reduction import _variant_named
    index, m, variant = task
    with solver.elastic_kept(_KEPT):
        out = sample(index, m, _variant_named(variant), stop_requested)
    out.memory = peak_memory()
    return out


# ------------------------------------------------------------ accumulating
class Moments:
    """n, the mean and M of a set of arrays added one at a time (Welford
    1962); ``outer``: M of the products of the last axis (a covariance)."""

    def __init__(self, outer: bool = False):
        self.n, self.mean, self.m2, self.outer = 0, None, None, outer

    def add(self, x) -> None:
        x = np.asarray(x, dtype=float)
        self.n += 1
        if self.mean is None:
            self.mean = x.copy()
            self.m2 = (np.zeros(x.shape + x.shape[-1:]) if self.outer else np.zeros(x.shape))
            return
        delta = x - self.mean
        self.mean = self.mean + delta / self.n
        after = x - self.mean
        self.m2 = self.m2 + (delta[..., :, None] * after[..., None, :] if self.outer
                             else delta * after)

    def variance(self, deviation: str):
        if self.mean is None:
            return None
        if deviation == st.POPULATION:
            return self.m2 / self.n
        return self.m2 / (self.n - 1) if self.n > 1 else np.full_like(self.m2, np.nan)

    def std(self, deviation: str):
        v = self.variance(deviation)
        return None if v is None else np.sqrt(np.maximum(v, 0.0))


class StageMoments:
    """The statistics of one stage, added sample by sample in order."""

    def __init__(self):
        self.points: dict = {}
        self.corners: dict = {}
        self.nodes: dict = {}
        self.tensors: dict = {}
        self.yield_points = self.yield_elements = None
        self.n = 0

    def add(self, v: StageValues) -> None:
        self.n += 1
        for name, src in (("points", v.points), ("corners", v.corners), ("nodes", v.nodes)):
            target = getattr(self, name)
            for q, x in src.items():
                target.setdefault(q, Moments()).add(x)
        for k, x in v.tensors.items():
            self.tensors.setdefault(k, Moments(outer=True)).add(x)
        if v.yield_points is not None:
            self.yield_points = (v.yield_points.copy() if self.yield_points is None
                                 else self.yield_points + v.yield_points)
            self.yield_elements = (v.yield_elements.copy() if self.yield_elements is None
                                   else self.yield_elements + v.yield_elements)


# --------------------------------------------------------------- the run
@dataclass
class Run:
    """What ``run`` gives: the status (complete or cancelled) and why, the
    samples' rows, the stages' statistics, the processes."""
    status: str
    reason: str
    plan: st.Plan
    samples: list
    stages: list
    workers: int
    asked: int


def _here(tasks, variant, on_sample, should_stop):
    with solver.elastic_kept():
        for index, m in tasks:
            if should_stop is not None and should_stop():
                raise solver.Cancelled(f"stopped before sample {index + 1}")
            on_sample(sample(index, m, variant, should_stop))


def _in_pool(tasks, variant, workers, on_sample, should_stop) -> tuple[int, int]:
    from concurrent.futures.process import BrokenProcessPool
    from ogr_core.processes import BatchStopped, current_pool_scope, pool_scope, wait_or_stop
    from ..engine.strength_reduction import _Pool, one_blas_thread
    with one_blas_thread(), pool_scope():
        scope = current_pool_scope()
        held = _Pool(scope.borrow, scope.discard, workers)
        k = 0
        try:
            while k < len(tasks):
                batch = tasks[k:k + held.workers]
                try:
                    futures = {held.pool.submit(_work, (i, m, variant.name)): j
                               for j, (i, m) in enumerate(batch)}
                    got = [None] * len(batch)
                    pending = set(futures)
                    while pending:
                        done, pending = wait_or_stop(pending, should_stop=should_stop,
                                                     drop=held.drop)
                        for f in done:
                            got[futures[f]] = f.result()
                except BrokenProcessPool:
                    if held.workers == 1:
                        held.drop()
                        raise
                    held.halve()
                    continue
                for s in got:                       # in their order (D13)
                    on_sample(s)
                held.fit(max((s.memory for s in got if s.memory is not None), default=None))
                k += len(batch)
        except BatchStopped:
            raise solver.Cancelled("the probabilistic analysis was stopped") from None
        except BaseException:
            held.drop()
            raise
        return held.workers, held.asked


def run(m: md.Model, variant=solver.REFERENCE, workers: int = 1,
        progress: Callable | None = None, should_stop: Callable | None = None,
        plan: st.Plan | None = None) -> Run:
    """The probabilistic analysis of ``m`` (the module's notes), in
    ``workers`` processes at most. ``progress(sample, n_done, n)`` hears
    every sample added; ``plan``, given, instead of the model's (a test
    gives one that the rules would not let through)."""
    p = st.plan(m) if plan is None else plan
    base = replace(m, solver=replace(m.solver, cpu_percent=1))   # the trials in series (D12)
    tasks = [(i, st.with_values(base, p.variables, row)) for i, row in enumerate(p.values)]
    rows: list[Sample] = []
    stages: list[StageMoments] = [StageMoments() for _ in m.stages]

    def on_sample(s: Sample) -> None:
        rows.append(s)
        for k, v in enumerate(s.stages):
            stages[k].add(v)
        if progress is not None:
            progress(s, len(rows), p.n)

    status, reason = store.COMPLETE, ""
    used = asked = max(1, min(int(workers), p.n))
    try:
        if used == 1:
            _here(tasks, variant, on_sample, should_stop)
        else:
            used, asked = _in_pool(tasks, variant, used, on_sample, should_stop)
    except solver.Cancelled as err:
        status, reason = store.CANCELLED, f"stopped after {len(rows)} of {p.n} samples: {err}"
    return Run(status, reason, p, rows, stages, used, asked)


# ------------------------------------------------------------ reading out
def pf_normal(mean: float | None, std: float | None, threshold: float = 1.0) -> float | None:
    """Phi((u - mean) / std): the probability that a normal of that mean and
    deviation is below u (D10); with no scatter, 1 or 0."""
    if mean is None or std is None or not (math.isfinite(mean) and math.isfinite(std)):
        return None
    if std <= 0.0:
        return 1.0 if mean < threshold else 0.0
    return 0.5 * math.erfc(-(threshold - mean) / (std * math.sqrt(2.0)))


def pf_fraction(factors, reasons, threshold: float = 1.0) -> float | None:
    """#{F < u} / #(samples with a factor or with none that converged),
    those counted as failures (D6, D10); None with none of either."""
    counted = failed = 0
    for f, why in zip(factors, reasons):
        if f is not None and math.isfinite(f):
            counted += 1
            failed += f < threshold
        elif why == NONE_CONVERGED:
            counted += 1
            failed += 1
    return failed / counted if counted else None


def crossings(xs, ys, threshold: float = 1.0) -> list[float]:
    """Where the curve (xs, ys) crosses u, linearly between the two points
    around each crossing (D11); a point at u is itself one. Points without a
    value are skipped."""
    pts = [(float(x), float(y)) for x, y in zip(xs, ys)
           if y is not None and math.isfinite(float(y))]
    out = []
    for j, (x, y) in enumerate(pts):
        if y == threshold:
            out.append(x)
        if j + 1 < len(pts):
            x1, y1 = pts[j + 1]
            if (y - threshold) * (y1 - threshold) < 0.0:
                out.append(x + (threshold - y) * (x1 - x) / (y1 - y))
    return out


# ----------------------------------------------------------------- writing
def _nan(v) -> float:
    return math.nan if v is None else float(v)


def written(m: md.Model, r: Run) -> tuple[dict, dict, list]:
    """What ``store.Writer.add_statistics`` writes of the run ``r`` of ``m``
    (D16): the attributes, the rows of the samples computed, and per stage
    (n, given, arrays), None where no sample reached it."""
    p = r.plan
    means = dict(zip(range(len(p.variables)), p.means))
    variables = [dict(target=v.target, target_id=v.target_id, parameter=v.parameter,
                      distribution=v.distribution, std_dev=v.std_dev, rel_min=v.rel_min,
                      rel_max=v.rel_max, correlated_with=v.correlated_with,
                      correlation=v.correlation, mean=means[k])
                 for k, v in enumerate(p.variables)]
    attrs = dict(method=p.method, samples=p.n, seed=-1 if p.seed is None else int(p.seed),
                 points=-1 if p.points is None else int(p.points), deviation=p.deviation,
                 variables=variables, status=r.status, reason=r.reason, workers=r.workers,
                 asked=r.asked)
    n_st = len(r.stages)
    done = r.samples
    largest = np.full((len(done), n_st), np.nan)
    yielded = np.full((len(done), n_st), np.nan)
    for i, s in enumerate(done):
        for k, v in enumerate(s.stages):
            largest[i, k], yielded[i, k] = v.largest, v.yielded
    rows = dict(values=np.asarray([p.values[s.index] for s in done], dtype=float).reshape(
                    len(done), len(p.variables)),
                status=[s.status for s in done], reason=[s.reason for s in done],
                stages_reached=np.asarray([len(s.stages) for s in done], dtype=np.int64),
                largest=largest, yielded=yielded,
                factor=np.asarray([_nan(s.factor) for s in done], dtype=float),
                factor_reason=[s.factor_reason or "" for s in done],
                seconds=np.asarray([s.seconds for s in done], dtype=float))
    stages = []
    for sm in r.stages:
        if sm.n == 0:
            stages.append(None)
            continue
        if p.deviation == st.NO_DEVIATION:
            given = False
        elif p.deviation == st.POPULATION:
            given = sm.n == p.n                              # every point (D6)
        else:
            given = sm.n >= 2
        arrays = {}
        if given:
            for place in ("points", "corners", "nodes"):
                for q, mo in getattr(sm, place).items():
                    arrays[f"{place}/{q}/mean"] = mo.mean
                    arrays[f"{place}/{q}/std"] = mo.std(p.deviation)
            for kind, mo in sm.tensors.items():
                arrays[f"tensors/{kind}/mean"] = mo.mean
                arrays[f"tensors/{kind}/cov"] = mo.variance(p.deviation)
            if sm.yield_points is not None:
                arrays["yield/points"] = sm.yield_points / sm.n
                arrays["yield/elements"] = sm.yield_elements / sm.n
        stages.append((sm.n, given, arrays))
    return attrs, rows, stages
