# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
Calculate a model and write its results; open them, with their state (spec
005, RF-1 to RF-3; D7, D13; ADR-0003).

* ``calculate(model, model_path)``: translates the model to the engine
  (spec 004; a model that cannot be translated raises its ``ModelError``
  and writes nothing), solves it stage by stage (``analysis.stages``) and
  writes ``<root>.h5`` beside ``<root>.ogrfem2d`` as the stages come
  (``store.Writer``). Its status:

  - ``complete``: every stage solved;
  - ``incomplete``: a stage could not be solved (it did not converge, a
    point could not be updated, the restraints left the model free, a load
    fell outside its element). The stages before it are written, and the
    file says which stage stopped it and the engine's error (D7);
  - ``cancelled``: ``should_stop()`` said so. It is asked between two
    stages and, since spec 007 (D10), before every correction of a stage:
    the stage being solved is not written, the stages before it are.

  A stage that did not converge leaves in the file how far it got (spec
  007, D2 and D11): the load factor reached, the smallest increment tried,
  its increments and its history (``store.Results.failed``).

  ``progress(p)``, if given, hears each step of the way (spec 006, D9): a
  stage started, done or failed, and the end, as a ``Progress``; and,
  since spec 007 (D10), every iteration of a stage being solved, with its
  increment, its load factors, its residual and the cuts so far. It is
  told, it decides nothing: the numbers are the same with it and without
  it, bit for bit. A stage's steps and iterations are those its outcome
  reports; in elasticity, one step of one iteration (of none, in a stage
  that changes nothing).

  An error of the input (the engine's ``InputError``) or of a program's own
  fault is not a stage that failed: it raises, and the previous ``.h5``
  stays.
* ``open_results(model_path)``: the state of the results of the model at
  ``model_path`` (RF-3): ``valid``; ``stale`` (the fingerprint of the
  results is not that of the model: it changed after the calculation);
  ``incomplete`` and ``cancelled`` (as written); ``missing`` (no ``.h5``:
  calculate); ``damaged`` (the file does not read, with why). Written by
  another version of the program or of the core is not stale, but it is
  said (``other_version``, D7). Only valid results are given as they are;
  the others, asked for explicitly (``read_anyway``), each value keeping
  the state it came with.

**The probabilistic analysis** (spec 027, D18). With the model's analysis
active, after the stages and the strength reduction of the base (the
calculation with the means, D5), the samples of ``results.probabilistic``
are calculated and their statistics written in ``/statistics``; refused
before anything is written when a point of the point estimates is a model
the program does not take (D6, D15). It is done also when a stage of the
base did not converge (every sample is a calculation of its own, with its
own stages: a slope whose factor is below 1 at the means is the one whose
probability of failure is asked), and not when the calculation was stopped
(``Calculated.statistics_reason`` says so); a stop during it leaves the base
written and valid, and ``/statistics`` ``cancelled``. The progress hears
its start (how many calculations, the time the base took) and every sample
added. The samples run in the processes the model's share gives (D13), the
same numbers with any.

A ``.h5`` with no model is read with ``store.read``: nothing checks its
fingerprint then, and the reader knows it.

**The strength reduction** (spec 009, T12; RF-10, RF-13). With the SSR of
the model active, ``calculate`` solves every stage as always, writes them,
and then does the SSR (``strength_reduction.run``) from the state at the
end of the stage before the SSR's, kept in memory as it passed, with what
``translate.ssr_input`` gives (refused before anything is written, as a
model that cannot be translated). It is done **also when the SSR's stage
(or a later one) did not converge unreduced**: its factor is then below 1
(D4, case 016 b). It is not done when an earlier stage did not converge or
the calculation was stopped: there is no state to start from, and
``Calculated.ssr_reason`` says so. The trials run in the processes the
model's share gives (D18). The progress hears each trial as it ends (its
factor, whether it converged, the interval so far); a stop reaches the
trials (between and within them, in every process) and leaves the stages
written, valid, and ``/ssr`` ``cancelled``; the calculation says it
(``ssr_status``). The table of trials and the factor are the same, bit for
bit, with progress and without it.

Author: Samuel Sáez López
"""
from __future__ import annotations

import dataclasses
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import ogr_core

import ogr_fem2d
from ..engine import analysis
from ..engine import interface
from ..engine import strength_reduction as sr
from ..engine.model import Problem
from ..engine.reference import solver
from ..model import fingerprint, ogr_file, terrain, translate
from ..model import model as md
from . import flow as rflow
from . import queries, recovery, store
from . import quantities as qt
from . import strains as st

VALID, STALE, MISSING, DAMAGED = "valid", "stale", "missing", "damaged"
INCOMPLETE, CANCELLED = store.INCOMPLETE, store.CANCELLED

#: the engine's errors that stop a stage, and leave the stages before it
STAGE_FAILURES = solver.STAGE_FAILURES + (analysis.InsufficientRestraintError,
                                               analysis.LoadError)


def written_by() -> str:
    return f"OGR FEM2D {ogr_fem2d.__version__}"


def core_version() -> str:
    return f"ogr-core {ogr_core.__version__}"


def results_path(model_path) -> Path:
    """``<root>.h5`` of ``<root>.ogrfem2d`` (D13)."""
    return Path(model_path).with_suffix(".h5")


#: the events of ``Progress``
STARTED, DONE, FAILED, FINISHED = "stage_started", "stage_done", "stage_failed", "finished"
ITERATION = "iteration"
#: the events of the strength reduction (spec 009, T12)
SSR_STARTED, SSR_TRIAL, SSR_DONE = "ssr_started", "ssr_trial", "ssr_done"
#: the events of the probabilistic analysis (spec 027, D18)
STATISTICS_STARTED, SAMPLE, STATISTICS_DONE = "statistics_started", "sample", "statistics_done"


@dataclass(frozen=True)
class Progress:
    """A step of the way of ``calculate``: the event; the stage (its index,
    from 0, of ``stages``, with its id and name), or at the end how many
    stages were written; of a stage done, whether it was solved (a stage
    that changes nothing is not, spec 002) and its steps and last
    iteration; and the status and its reason at the end (and the reason of
    a stage that failed, with the load factor it reached and the smallest
    increment it tried when it did not converge, spec 007, D2).

    Of an iteration (spec 007, D10): the increment (its number in the
    stage, counting the cuts), how many increments the stage will try at
    least (``increments``: those planned and two more for every cut so far;
    0 with the automatic size, which plans none), its load factors, the
    iteration (0 is the increment's start) of how many allowed, the
    relative residual and the cuts made so far in the stage."""
    event: str
    stage: int
    stages: int
    stage_id: str = ""
    stage_name: str = ""
    solved: bool = False
    steps: int = 0
    iteration: int = 0
    status: str = ""
    reason: str = ""
    increment: int = 0
    increments: int = 0
    load_from: float = 0.0
    load_to: float = 0.0
    max_iterations: int = 0
    residual: float = 0.0
    cuts: int = 0
    reached: float | None = None
    smallest: float | None = None
    #: of a trial of the strength reduction (spec 009): its factor, whether
    #: it converged, how many trials so far, and the interval they bracket
    #: (the largest that converged and the smallest that did not, None
    #: where there is none)
    factor: float | None = None
    converged: bool = False
    trials: int = 0
    lower: float | None = None
    upper: float | None = None
    #: of one that did not converge (spec 040, D10): why, as ``Row.cause``, the
    #: fraction of the load it reached, where it stopped (x, y) and the material there
    cause: str = ""
    place: tuple | None = None
    material: str = ""
    #: of the probabilistic analysis (spec 027): the sample (its number,
    #: from 1), how many are done of how many, how many failed so far, its
    #: state, and the seconds the base took (at the start)
    sample: int = 0
    samples_done: int = 0
    samples: int = 0
    failed: int = 0
    sample_status: str = ""
    seconds: float | None = None


@dataclass(frozen=True)
class Calculated:
    path: Path
    status: str
    stages: int                  # how many were written
    stopped_at: int | None
    reason: str
    #: of a stage that did not converge: the load factor it reached and the
    #: smallest increment it tried (spec 007, D2)
    reached: float | None = None
    smallest: float | None = None
    #: the strength reduction (spec 009): its status in the file (complete,
    #: cancelled; empty when it was not done), its factor, why the search
    #: stopped, or why it was not done
    ssr_status: str = ""
    ssr_factor: float | None = None
    ssr_reason: str = ""
    #: the probabilistic analysis (spec 027): its status in the file
    #: (complete, cancelled; empty when it was not done) and why not
    statistics_status: str = ""
    statistics_reason: str = ""
    #: what the factor may owe to something else than the failure (spec
    #: 038, D25, D28, D31): ``store.Ssr.warnings``
    ssr_warnings: tuple = ()


def mesh_data(m: md.Model, engine, g: st.PointGeometry) -> store.MeshData:
    return store.MeshData(np.asarray(engine.nodes, dtype=float),
                          np.asarray(engine.elements, dtype=np.int64),
                          np.asarray(m.mesh.element_region, dtype=np.int64),
                          np.asarray(engine.element_material, dtype=np.int64), g.xy, g.element)


def _beams_of(m: md.Model, engine):
    """(nodes of every beam padded with -1, the liner of each) for the
    results file (spec 013, D13), or None without liners."""
    if not engine.beams:
        return None
    from ..model import liners
    owners = liners.engine_liners(translate.context(m)).beam_liner
    nodes = [tuple(b.nodes) + (-1,) * (3 - len(b.nodes)) for b in engine.beams]
    return nodes, list(owners)


def _bolts_of(m: md.Model):
    """(head, tail, spacing) of every bolt for the results file (spec 014,
    D13), or None without bolts."""
    if not m.bolts:
        return None
    return [(*b.head, *b.tail, m.bolt_property(b.property).spacing) for b in m.bolts]


def _joints_of(m: md.Model):
    """(owner, piece, x0, y0, x1, y1, pairs) of every joint element of the
    stored mesh for the results file (spec 015, D8), or None without
    joints; the owner, the joint of the model, or a side of an interface or
    of a pile (spec 016, model/joints.joint_owners)."""
    if m.mesh is None:
        return None
    from ..model import joints as _joints
    ctx = translate.context(m)
    rows = []
    if m.mesh.joints:
        owners = _joints.engine_joints(ctx).of
        nodes = m.mesh.nodes
        rows = [(o, j.piece, *nodes[j.minus[0]], *nodes[j.minus[1]], len(j.minus))
                for o, j in zip(owners, m.mesh.joints)]
    if ctx.xfem is not None:
        # the stretches of the XFEM joints (spec 031, D13), after them, in
        # order along each joint
        rows += xfem_rows(ctx.xfem, m)
    return rows or None


def xfem_rows(laid, m) -> list[tuple]:
    """(owner, piece, x0, y0, x1, y1, points) of every XFEM stretch, in the
    engine's order; ``piece``, its place along its joint."""
    import math as _math
    segments = laid.engine.segments
    place = {}
    for j in range(laid.engine.n_joints):
        line = m.boundary(m.joints[laid.joints[j]].boundary).vertices
        mine = [s for s, sg in enumerate(segments) if sg.joint == j]

        def along(p, line=line):
            best, at, s0 = _math.inf, 0.0, 0.0
            for u, v in zip(line, line[1:]):
                L = _math.dist(u, v)
                t = 0.0 if L == 0.0 else max(0.0, min(1.0, ((p[0] - u[0]) * (v[0] - u[0])
                                                            + (p[1] - u[1]) * (v[1] - u[1])) / L ** 2))
                d = _math.dist(p, (u[0] + t * (v[0] - u[0]), u[1] + t * (v[1] - u[1])))
                if d < best:
                    best, at = d, s0 + t * L
                s0 += L
            return at
        for k, s in enumerate(sorted(mine, key=lambda s: along(segments[s].start))):
            place[s] = k
    return [(laid.joints[sg.joint], place[s], *sg.start, *sg.end, len(sg.minus_local))
            for s, sg in enumerate(segments)]


def _links_of(m: md.Model, engine):
    """(owner, ax, ay, bx, by) of every link for the results file (spec 016,
    D6), or None without links."""
    if not engine.links:
        return None
    from ..model import interfaces as _interfaces
    owners = _interfaces.engine_links(translate.context(m)).of
    return [(o, *engine.nodes[k.a], *engine.nodes[k.b]) for o, k in zip(owners, engine.links)]


def prepare(m: md.Model) -> tuple:
    """Everything the start of a calculation asks of ``m`` before it writes
    anything, refused by name (ModelError): the engine's model and the flow
    of its stages, what the strength reduction gives the engine (None
    without one), the points of the statistics and the heat. The ONE place
    where a calculation is refused: ``calculate`` starts with it, and the
    validation and the API ask the same (spec 038, D24)."""
    from ..model import flow as fl
    from ..model import thermal as _thermal
    if fl.uses_flow(m):
        # the flow of every stage too (spec 017, D10), written with it
        engine, flows = translate.to_engine_with_flow(m)
    else:
        engine, flows = translate.to_engine(m), {}
    ssr = _ssr_input(m, engine)
    statistics_input(m)
    # the heat of every stage (spec 029), refused before anything is written
    _thermal.check(m)
    return engine, flows, ssr


def start_problems(m: md.Model) -> list[Problem]:
    """Why a calculation of ``m`` would not start; empty when it would. It
    does what the start does, the flow included."""
    try:
        prepare(m)
    except md.ModelError as err:
        return list(err.problems)
    return []


def start_warnings(m: md.Model) -> list[Problem]:
    """What a calculation of ``m`` should say and does not stop it (spec 039,
    D14): the rules of ``md.WARNINGS``. Empty for a model that cannot be
    calculated for its mesh or its rules: ``start_problems`` says that."""
    from ..model import variations
    return [Problem("young_steep", f"material {p.material!r}, point ({p.corner[0]:.6g}, "
                                   f"{p.corner[1]:.6g})",
                    f"its E goes from {p.low:.4g} to {p.high:.4g} within one element (the least "
                    "there): the mesh may not resolve it, the "
                    "settlement may depend on the mesh and the stresses may oscillate (spec 039, "
                    "D14: a warning, the calculation goes on)")
            for p in variations.modulus_profiles(m) if p.steep]


def joint_water(engine, k: int, outcome):
    """The pore pressure at every point of the joints of stage ``k`` (spec
    040, D37): ``analysis.joint_pressures`` with the pressure the stage ended
    with, that of its water and the excess; None without joints or water."""
    if outcome.pore_pressures is None or not (engine.joints or engine.xfem_segments):
        return None
    from types import SimpleNamespace
    stage = dataclasses.replace(engine.stages[k], pore_pressures=outcome.pore_pressures)
    seen = _Seen(engine, [stage if i == k else s for i, s in enumerate(engine.stages)])
    return analysis.joint_pressures(seen, k)


class _Seen:
    """The engine's model with other stages, to read: nothing of it is made
    or checked again."""

    def __init__(self, engine, stages):
        self._engine, self.stages = engine, stages

    def __getattr__(self, name):
        return getattr(self._engine, name)


def calculate(m: md.Model, model_path, variant: interface.Variant = solver.REFERENCE,
              should_stop: Callable[[], bool] | None = None,
              level: int = store.GZIP_LEVEL,
              progress: Callable[[Progress], None] | None = None,
              recovered: bool = True) -> Calculated:
    """The model calculated into its results file, stage by stage; with
    ``recovered`` (the default), each stage with its values recovered at the
    nodes, so that drawing it does not wait for them (spec 006, T36)."""
    engine, flows, ssr = prepare(m)
    # the heat of every stage (spec 029), checked by ``prepare``, and solved
    # stage by stage with the stages (its translation is the model's); when
    # its temperatures strain the model (spec 030), all of it first, and the engine
    # takes the thermal strain of every stage (the heat does not depend on the
    # stresses: Jaeger, Cook and Zimmerman 2007, §7.8)
    from ..model import thermal as _thermal
    # with the advection (spec 034), each stage with the velocity of its flow
    heat = _thermal.stages(m, flows=flows) if _thermal.enabled(m) else None
    strains = None
    if _thermal.expands(m):
        solved = list(heat)
        engine = _thermal.with_strains(m, engine, solved)
        strains = [s.thermal_strains for s in engine.stages]
        heat = iter(solved)
    began = time.monotonic()
    g = st.geometry(engine.nodes, engine.elements, engine.analysis, engine.cut_elements)
    path = results_path(model_path)
    n = len(m.stages)
    status, stopped, reason, k = store.COMPLETE, None, "", 0
    reached = smallest = None
    before_ssr = None                       # the end of the stage before the SSR's

    def tell(event: str, stage: int, **more) -> None:
        if progress is not None:
            named = event != FINISHED
            progress(Progress(event, stage, n, m.stages[stage].id if named else "",
                              m.stages[stage].name if named else "", **more))

    def heard(stage: int, it: solver.Iteration) -> None:
        s = engine.stages[stage]
        planned = len(s.factors) if s.factors is not None else (
            0 if s.automatic is not None else s.steps)
        tell(ITERATION, stage, increment=it.increment,
             increments=planned + 2 * it.cuts if planned else 0, load_from=it.start,
             load_to=it.end, iteration=it.iteration, max_iterations=s.max_iterations,
             residual=it.residual, cuts=it.cuts)

    mesh = mesh_data(m, engine, g)
    with store.Writer(path, written_by=written_by(), core=core_version(),
                      engine_variant=variant.name, model_fingerprint=fingerprint.model_fingerprint(m),
                      analysis=m.analysis, mesh=mesh,
                      deciding=translate.deciding_values(m), level=level,
                      materials=[x.law for x in engine.materials],
                      beams=_beams_of(m, engine), bolts=_bolts_of(m),
                      joints=_joints_of(m), links=_links_of(m, engine),
                      history_points=[(*p.point, p.name) for p in m.dynamics.points]) as w:
        solving = analysis.stages(engine, variant, heard if progress is not None else None,
                                  should_stop)
        try:
            while k < n:
                tell(STARTED, k)
                outcome = next(solving)
                stage = m.stages[k]
                strain = st.strains(g, outcome.displacement, outcome.active)
                w.add_stage(stage.id, stage.name, outcome, strain,
                            joint_water(engine, k, outcome))
                if k in flows:
                    # the flow of the stage (spec 017, D10)
                    w.add_flow(rflow.as_stored(flows[k], len(engine.nodes), m))
                if heat is not None:
                    # the heat of the stage (spec 029, D21); None after a transient stopped
                    st_heat = next(heat)
                    if st_heat is not None:
                        from . import thermal as rthermal
                        w.add_thermal(rthermal.as_stored(
                            st_heat, len(engine.nodes),
                            None if strains is None else strains[k]))
                if ssr is not None and k == ssr.stage - 1:
                    before_ssr = outcome
                if recovered:
                    _recovered(w, m.analysis, mesh, outcome, strain)
                last = max((it for step, it, _r in outcome.history if step == outcome.steps),
                           default=0)
                tell(DONE, k, solved=outcome.solved, steps=outcome.steps, iteration=last)
                k += 1
                if k < n and should_stop is not None and should_stop():
                    status, stopped = store.CANCELLED, k
                    reason = f"stopped before stage {m.stages[k].id!r}"
                    break
        except solver.Cancelled as err:
            status, stopped = store.CANCELLED, k
            reason = f"stopped in stage {m.stages[k].id!r}: {err}"
        except STAGE_FAILURES as err:
            status, stopped = store.INCOMPLETE, k
            reason = f"stage {m.stages[k].id!r}: {type(err).__name__}: {err}"
            if 0 < len(getattr(err, "elements", ())) < len(m.mesh.elements):
                # a loose piece, by its regions (spec 012, D7); the whole
                # model is not a piece of it (spec 042, D6)
                points = translate.context(m).regions_of(err.elements)
                reason += "; the piece is the region" + ("s" if len(points) > 1 else "") +                     " of the assignment" + ("s" if len(points) > 1 else "") + " at " +                     ", ".join(str(tuple(p)) for p in points)
            if getattr(err, "beams", ()):
                # a loose liner, by its name (spec 013, D9)
                from ..model import liners as _liners
                owners = _liners.engine_liners(translate.context(m)).beam_liner
                names = sorted({owners[j] for j in err.beams})
                reason += "; its liners: " + ", ".join(_liners.liner_name(m, k) for k in names)
            # not ``path``: that is the results file's (spec 027, found by its
            # sensitivity: an incomplete calculation gave None for it)
            regularized = getattr(err, "regularized", None)
            if regularized:
                reason += f"; the regularized path: {regularized}"
            reached, smallest = getattr(err, "reached", None), getattr(err, "smallest", None)
            if reached is not None:
                w.add_failed(reached, smallest, err.increments, err.stage_history, regularized)
            tell(FAILED, k, reason=reason, reached=reached, smallest=smallest)
        done = ("", None, "")
        if ssr is not None:
            if status == store.CANCELLED:
                done = ("", None, "not done: the calculation was stopped before it")
            elif k < ssr.stage:
                done = ("", None, f"not done: stage {m.stages[k].id!r}, before the stage of the "
                                  "strength reduction, did not converge, and its trials start "
                                  "from the end of the stage before theirs")
            else:
                done = _strength_reduction(w, m, engine, ssr, before_ssr, variant, g, mesh,
                                           recovered, tell, should_stop, k > ssr.stage)
        stats = ("", "")
        if m.statistics.active:
            if status == store.CANCELLED or done[0] == store.CANCELLED:
                stats = ("", "not done: the calculation was stopped before it")
            else:
                stats = _statistics(w, m, variant, time.monotonic() - began, tell, should_stop,
                                    path)
        w.finish(status, stopped, reason)
    tell(FINISHED, k, status=status, reason=reason)
    warned = store.read(path).ssr().warnings if done[0] == store.COMPLETE else ()
    return Calculated(path, status, k, stopped, reason, reached, smallest, *done, *stats, warned)


def statistics_input(m: md.Model) -> None:
    """Refuse, before anything is written, a point of the point estimates
    that the program does not take (spec 027, D6, D15)."""
    if not m.statistics.active:
        return
    from ..model import statistics as stx
    bad = stx.check_points(m)
    if bad:
        raise md.ModelError([Problem("statistics", where, why) for where, why in bad])


def samples_folder(results) -> Path:
    """``<root>.samples`` beside ``<root>.h5``: the samples kept (spec 027, D33)."""
    return Path(results).with_suffix(".samples")


def _statistics(w, m, variant, base_seconds, tell, should_stop, results) -> tuple[str, str]:
    """The probabilistic analysis written in ``/statistics``: (status, why).
    The folder of the samples kept is made again every time (D33): emptied,
    and filled only when the model asks to keep them."""
    import shutil
    from ogr_core.processes import workers_for_share
    from ..model import statistics as stx
    from . import probabilistic as pr
    n = stx.calculations(m)
    tell(STATISTICS_STARTED, len(m.stages) - 1, samples=n, seconds=base_seconds)
    failed = [0]

    def heard(s, done, total) -> None:
        failed[0] += s.status != pr.COMPLETE
        tell(SAMPLE, len(m.stages) - 1, sample=s.index + 1, samples_done=done, samples=total,
             failed=failed[0], sample_status=s.status, reason=s.reason)

    folder = samples_folder(results)
    shutil.rmtree(folder, ignore_errors=True)
    keep = None
    if m.statistics.keep_samples:
        folder.mkdir(parents=True, exist_ok=True)
        keep = folder
    r = pr.run(m, variant, workers_for_share(m.solver.cpu_percent), heard, should_stop,
               keep=keep)
    w.add_statistics(*pr.written(m, r, folder.name if keep is not None else ""))
    tell(STATISTICS_DONE, len(m.stages) - 1, status=r.status, reason=r.reason,
         samples_done=len(r.samples), samples=n, failed=failed[0])
    return r.status, r.reason


def _ssr_input(m: md.Model, engine):
    """What the strength reduction of ``m`` gives the engine, or None when
    it has none; refused (ModelError) before anything is written."""
    if not m.ssr.active:
        return None
    ssr = translate.ssr_input(m)
    try:
        sr.reducible(engine, ssr.reduce, ssr.elastic)
    except sr.NothingToReduce as err:
        raise md.ModelError([Problem("ssr_material", "ssr", str(err))]) from None
    return ssr


def _strength_reduction(w, m, engine, ssr, before, variant, g, mesh, recovered, tell,
                        should_stop, solved: bool = True) -> tuple:
    """The SSR of the model written in ``/ssr``: (status, factor, why).
    ``solved``: whether its stage converged with its whole strength, said
    with its start (when it did not, the trials say whether a factor below 1
    does: spec 040, D10)."""
    stage = m.stages[ssr.stage]
    heard: list[tuple[float, bool]] = []
    of_stage = engine.stages[ssr.stage].element_material
    table = engine.element_material if of_stage is None else of_stage
    tell(SSR_STARTED, ssr.stage, solved=solved)

    def on_trial(run) -> None:
        heard.append((run.row.factor, run.row.converged))
        ok = [f for f, c in heard if c]
        bad = [f for f, c in heard if not c]
        e = run.row.element
        tell(SSR_TRIAL, ssr.stage, factor=run.row.factor, converged=run.row.converged,
             trials=len(heard), lower=max(ok) if ok else None, upper=min(bad) if bad else None,
             cause=run.row.cause, place=run.row.place, reached=run.row.reached,
             material=m.materials[table[e]].name or m.materials[table[e]].id
             if e is not None and table[e] < len(m.materials) else "")

    elastic = sum(ssr.elastic)
    said = (engine.stages[ssr.stage].max_iterations, sr.material_changes(engine, ssr.stage),
            terrain.fixed_surface(translate.context(m), engine.stages[ssr.stage].restraints))
    try:
        red = sr.run(engine, ssr.stage, ssr.settings, ssr.reduce, ssr.elastic, variant, before,
                     ssr.workers, on_trial, should_stop)
    except solver.Cancelled as err:
        w.add_ssr(ssr.stage, stage.id, ogr_file.ssr_dict(m.ssr), ssr.workers, 0, elastic,
                  *said)
        why = f"stopped in the strength reduction: {err}"
        w.finish_ssr(store.CANCELLED, reason=why)
        tell(SSR_DONE, ssr.stage, status=store.CANCELLED, reason=why, trials=len(heard))
        return store.CANCELLED, None, why
    res = red.result
    w.add_ssr(ssr.stage, stage.id, ogr_file.ssr_dict(m.ssr), red.workers,
              red.reduced_elements, elastic, *said)
    start = (before.displacement if before is not None
             else [0.0] * (2 * len(engine.nodes)))
    for t in res.trials:
        run = t.payload
        if run.outcome is None:
            w.add_ssr_trial(stage.id, run.row, run.seconds)
            continue
        trial = sr.trial_model(engine, t.factor, ssr.reduce, ssr.elastic)
        strain = st.strains(g, [a - b for a, b in zip(run.outcome.displacement, start)],
                            run.outcome.active)
        w.add_ssr_trial(stage.id, run.row, run.seconds, run.outcome, strain, start,
                        [x.law for x in trial.materials],
                        trial.element_material)
        if recovered:
            _recovered(w, m.analysis, mesh, run.outcome, strain)
    w.finish_ssr(store.COMPLETE, res.factor, res.interval, res.reason, res.computed, res.batches)
    tell(SSR_DONE, ssr.stage, status=store.COMPLETE, reason=res.reason, factor=res.factor,
         trials=len(res.trials), lower=res.interval[0], upper=res.interval[1])
    return store.COMPLETE, res.factor, res.reason


def _recovered(w: store.Writer, analysis_kind: str, mesh: store.MeshData, outcome, strain) -> None:
    """The recovered stress and strain of the stage just written, as a
    reader would recover them from the file (the same arrays, bit for bit)."""
    active = np.asarray(outcome.active, dtype=bool)
    fields = {qt.STRESS: store.stress_array(outcome), qt.STRAIN: np.asarray(strain, dtype=float)}
    for kind in store.RECOVERED:
        rec = queries.recover(mesh, active, queries.tensor_of(kind, fields[kind], analysis_kind))
        w.add_recovered(kind, rec.values, rec.source, rec.notes, recovery.METHOD,
                        mesh.element_material, mesh.elements)


class NotValidError(ValueError):
    """Results asked for as they are when they are not valid."""


@dataclass(frozen=True)
class Opened:
    status: str
    path: Path
    message: str = ""
    other_version: str = ""          # who wrote them, when not this program's version
    _results: store.Results | None = None

    @property
    def results(self) -> store.Results:
        """The results, only when they are valid (RF-3)."""
        if self.status != VALID:
            raise NotValidError(f"{self.path.name}: the results are {self.status}"
                                + (f" ({self.message})" if self.message else ""))
        return self._results

    def read_anyway(self) -> store.Results:
        """The results of any state that can be read (stale, incomplete,
        cancelled), asked for explicitly; never for missing or damaged."""
        if self._results is None:
            raise NotValidError(f"{self.path.name}: {self.status}"
                                + (f" ({self.message})" if self.message else ""))
        return self._results


def open_results(model_path, m: md.Model | None = None) -> Opened:
    """The results of the model at ``model_path`` (read from it unless
    ``m`` is given) and their state."""
    path = results_path(model_path)
    if not path.exists():
        return Opened(MISSING, path, "no results: calculate the model")
    try:
        r = store.read(path)
    except store.ResultsError as err:
        return Opened(DAMAGED, path, err.what)
    if m is None:
        m = ogr_file.read(model_path)
    h = r.header
    other = "" if (h.written_by, h.core) == (written_by(), core_version()) else \
        f"{h.written_by}, {h.core}"
    if h.model_fingerprint != fingerprint.model_fingerprint(m):
        return Opened(STALE, path, "the model changed after the calculation", other, r)
    if h.status != store.COMPLETE:
        return Opened(h.status, path, h.reason, other, r)
    return Opened(VALID, path, "", other, r)
