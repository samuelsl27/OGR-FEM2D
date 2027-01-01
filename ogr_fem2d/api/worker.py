# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
What a calculation does in its child process (spec 006, T13; RF-9 to RF-11;
D9), on the core's jobs (``ogr_core.api.jobs``).

``run_calculation(ctx)`` is the job's target, defined here at the top of a
module so that it travels to the child by name. It receives the model
(``ctx.data["model"]``) and the path of its file, and calls
``results.calculate`` with:

* ``progress``: each step of the way as the job's progress (``done`` of
  ``total`` stages, and the event, the stage, its steps and its iteration
  as extra fields), which ``job_get`` shows while it runs. Since spec 007
  (D10) every iteration of a stage is heard: the progress then says the
  increment, its load factors, the iteration and its residual, and
  carries the last iterations heard (``recent``, with ``seen``, how many
  were heard in all), so that who reads it now and then can keep the whole
  record. An iteration is written at most every ``ITERATION_EVERY_S``, not
  to write the file at every one; a stage's start and end, always;
* ``should_stop``: the job's ``stop`` file, which a cancel with a grace
  writes. It is asked between stages and before every correction of a
  stage (spec 007, D10; the file is looked for at most every
  ``ITERATION_EVERY_S``): the calculation ends ``cancelled`` with the
  stages solved before written (spec 005, D7), and the job too. A
  calculation that does not stop within the grace is killed with its
  process tree, and then the ``.h5`` before stays, as the results file is
  written to a temporary and moved at the end (spec 005, D13); ``on_end``
  removes that temporary.

Since spec 009 (T12) the strength reduction too: each trial as it ends
(``ssr_trial``: its factor, whether it converged, the trials so far and the
interval), and a cancel stops it and ends the job cancelled, with the
stages written.

Since spec 027 (D18) the probabilistic analysis too: its start (how many
calculations, the seconds the base took) and every sample added (its
number, its state, how many are done and how many failed), carried in
``samples``; a cancel stops it and ends the job cancelled, with the base
written.

The job ends ``done`` also when a stage could not be solved (``incomplete``):
its summary says which stage, the engine's error (RF-11) and, of a stage
that did not converge, the load factor it reached and the smallest increment
it tried (spec 007, D2). Its result is the summary and the iterations heard
to its end (``seen``, ``recent``): those after the last progress anybody
read.

Author: Samuel Sáez López
"""
from __future__ import annotations

import functools
import time
from pathlib import Path

import ogr_fem2d
from ogr_core.api.jobs import JobCancelled

from ..results import calculate as calc
from ..results import store

#: The time a cancelled calculation has to stop by itself, at its next
#: iteration, before its process tree is killed (D9). It moves no number.
CANCEL_GRACE_S = 5.0

#: How often, at most, an iteration is written to the job's progress and
#: the stop file is looked for (spec 007, plan, D10). It moves no number.
ITERATION_EVERY_S = 0.1

#: How many of the last iterations heard the progress carries.
RECENT = 200


def variant(name: str):
    if name == "reference":
        from ..engine.reference.solver import REFERENCE
        return REFERENCE
    from ..engine.compiled import RUST
    return RUST


def plain_problems(run):
    """A refusal of ``run`` with its ``problems`` as plain data: the core's
    job writes them as JSON, and an object there took the process down
    without a word (spec 038, D22). The error is the same otherwise."""
    @functools.wraps(run)
    def told(ctx):
        try:
            return run(ctx)
        except Exception as err:                      # noqa: BLE001 - raised again
            found = getattr(err, "problems", None)
            if found:
                err.problems = [
                    {"rule": p.rule, "where": p.where, "message": p.message}
                    if hasattr(p, "rule") else str(p) for p in found]
            raise
    return told


@plain_problems
def run_calculation(ctx):
    data = ctx.data
    m, path = data["model"], Path(data["model_path"])

    recent: list = []                 # [stage, increment, iteration, residual], the last RECENT
    trials: list = []                 # [factor, converged] of every trial of the SSR heard
    stops: list = []                  # where and why each one stopped (spec 040, D10), or None
    samples: list = []                # [sample, status] of every sample heard (spec 027)
    state = {"seen": 0, "written": float("-inf"), "asked": float("-inf"), "stop": False,
             "solved": True}

    def progress(p: calc.Progress) -> None:
        done = p.stage + 1 if p.event == calc.DONE else p.stage
        if p.event == calc.ITERATION:
            state["seen"] += 1
            recent.append([p.stage, p.increment, p.iteration, p.residual])
            del recent[:-RECENT]
            now = time.monotonic()
            if now - state["written"] < ITERATION_EVERY_S:
                return
            state["written"] = now
            ctx.progress(done, p.stages, event=p.event, stage=p.stage_id,
                         stage_name=p.stage_name, increment=p.increment,
                         increments=p.increments, load_from=p.load_from, load_to=p.load_to,
                         iteration=p.iteration, max_iterations=p.max_iterations,
                         residual=p.residual, cuts=p.cuts, seen=state["seen"],
                         recent=list(recent))
            return
        if p.event in (calc.SSR_STARTED, calc.SSR_TRIAL, calc.SSR_DONE):
            if p.event == calc.SSR_TRIAL:
                trials.append([p.factor, p.converged])
                stops.append(None if p.converged else {
                    "cause": p.cause, "place": None if p.place is None else
                    [float(v) for v in p.place], "material": p.material, "reached": p.reached})
            elif p.event == calc.SSR_STARTED:
                state["solved"] = p.solved
            ctx.progress(p.stages, p.stages, event=p.event, stage=p.stage_id, ssr=list(trials),
                         ssr_stops=list(stops), ssr_stage_solved=state["solved"],
                         stage_name=p.stage_name, factor=p.factor, converged=p.converged,
                         trials=p.trials, lower=p.lower, upper=p.upper, status=p.status,
                         reason=p.reason, seen=state["seen"], recent=list(recent))
            return
        if p.event in (calc.STATISTICS_STARTED, calc.SAMPLE, calc.STATISTICS_DONE):
            if p.event == calc.SAMPLE:
                samples.append([p.sample, p.sample_status])
            ctx.progress(p.samples_done, p.samples, event=p.event, samples_done=p.samples_done,
                         samples_total=p.samples, failed=p.failed, sample=p.sample,
                         sample_status=p.sample_status, seconds=p.seconds, status=p.status,
                         reason=p.reason, samples=list(samples), seen=state["seen"],
                         recent=list(recent))
            return
        ctx.progress(done, p.stages, event=p.event, stage=p.stage_id, stage_name=p.stage_name,
                     solved=p.solved, step=p.steps, iteration=p.iteration, status=p.status,
                     seen=state["seen"], recent=list(recent))

    def should_stop() -> bool:
        now = time.monotonic()
        if not state["stop"] and now - state["asked"] >= ITERATION_EVERY_S:
            state["asked"] = now
            state["stop"] = bool(ctx.should_stop())
        return state["stop"]

    from .ops.analysis import DEFAULT_VARIANT
    done = calc.calculate(m, path, variant(ctx.params.get("variant", DEFAULT_VARIANT)),
                          should_stop=should_stop, progress=progress)
    if done.status == store.CANCELLED:
        raise JobCancelled(done.reason)
    if done.ssr_status == store.CANCELLED:
        raise JobCancelled(done.ssr_reason)
    if done.statistics_status == store.CANCELLED:
        raise JobCancelled(done.statistics_reason)
    summary = {"results": str(done.path), "status": done.status, "stages": done.stages,
               "stopped_at": done.stopped_at, "reason": done.reason,
               "reached": done.reached, "smallest": done.smallest,
               "ssr_status": done.ssr_status, "ssr_factor": done.ssr_factor,
               "ssr_reason": done.ssr_reason, "ssr_warnings": list(done.ssr_warnings),
               "statistics_status": done.statistics_status,
               "statistics_reason": done.statistics_reason}
    return dict(summary, seen=state["seen"], recent=list(recent), ssr=list(trials),
                ssr_stops=list(stops), ssr_stage_solved=state["solved"],
                samples=list(samples)), summary


@plain_problems
def run_mesh(ctx):
    """Meshing in the child (decided on 2026-11-25: with the meshes of the
    cases it took 2 to 4 s, and the window stood still): the model's mesh,
    as ``mesh_generate`` makes it, which ``mesh_collect`` puts in the model.
    The mesher has no point to stop at, so a cancel kills it at once; the
    model is untouched until the mesh is collected."""
    from ..model import translate
    ctx.progress(0, 1, event="meshing")
    mesh = translate.mesh(ctx.data["model"]).mesh
    summary = {"nodes": len(mesh.nodes), "elements": len(mesh.elements)}
    return mesh, summary


def provenance() -> dict:
    """Who ran the calculation, added to the core's provenance of a job."""
    return {"program": f"OGR FEM2D {ogr_fem2d.__version__}"}


def tmp_of(job) -> Path | None:
    p = job.params.get("results")
    return None if not p else Path(p + ".tmp")


def on_end(job) -> None:
    """A killed calculation leaves the ``.h5`` before; its temporary goes."""
    t = tmp_of(job)
    if t is not None and t.exists():
        try:
            t.unlink()
        except OSError:
            pass
