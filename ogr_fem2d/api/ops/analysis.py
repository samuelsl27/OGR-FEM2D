# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
Calculating a model, as a job in a child process (spec 006, T13; RF-9 to
RF-12): ``analysis_run`` starts it, ``job_get`` says where it is (with its
progress by stage, step and iteration while it runs), ``job_cancel`` stops
it, ``job_list`` lists them. The names are OGR Slip2D's.

``analysis_configure`` (spec 007, T12; D9) changes how every stage is
solved: the settings of the solution kept in the model, the same for all its
stages. OGR Slip2D's operation of that name sets its analysis the same way,
in one typed call. Since spec 009 (D18) it also takes the share of the
processors the trials of the strength reduction may use.

``ssr_configure``, ``ssr_area_set`` and ``ssr_area_delete`` (spec 009, T10;
D15) edit the strength reduction: its settings, and its areas of search or
exclusion.

Before a job starts, what would make it fail at once is refused here,
saying why (RF-12): a model whose file is not its state (never saved, or
changed since: the results are written beside the file, with the file's
fingerprint), a model that is not valid, without a mesh or with the mesh of
another geometry, or with a material without E or nu.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Optional

from ogr_core.api import Conflict, InvalidArgument, unknown
from ogr_core.api.coerce import coerce_value, points

from ...model import edit as ed
from ...engine.strength_reduction import MODES
from ...model import ogr_file, translate
from ...model.model import SSR_AREA_KINDS
from ...results import calculate as calc
from ..messages import say
from ..registry import OPERATIONS
from ...model import model as md
from ..workspace import edit, model_errors, start_problems, start_warnings

VARIANTS = ("reference", "rust")
#: the engine a calculation runs on unless asked otherwise (the owner's decision of 2026-11-28,
#: ADR-0001): the compiled one; the reference in Python stays at hand to check it, and the
#: results say which one wrote them
DEFAULT_VARIANT = "rust"


@OPERATIONS.operation("analysis_configure", toolset="analysis", mutates=True)
def analysis_configure(ws, project_id: Optional[str] = None, tolerance: Optional[float] = None,
                       max_iterations: Optional[int] = None, max_cuts: Optional[int] = None,
                       steps: Optional[int] = None, factors: Optional[list] = None,
                       automatic: Optional[dict] = None,
                       line_search: Optional[bool] = None,
                       cpu_percent: Optional[int] = None,
                       regularized: Optional[bool] = None,
                       regularized_kappa: Optional[float] = None,
                       regularized_relaxations: Optional[int] = None,
                       theta: Optional[float] = None) -> dict:
    """Change how every stage is solved (the same for all the stages):
    tolerance (the norm of the unbalanced force over that of the stage's
    load), max_iterations (of one increment), max_cuts (how many times an
    increment that fails is halved, in the whole stage), line_search (true
    or false), and the way a stage is stepped, one of three: steps (that
    many equal increments), factors (the load factors, increasing and
    ending at 1) or automatic ({desired_iterations, first, largest,
    smallest}: each increment sized by the iterations the one before
    took). Giving one of the three takes that way. cpu_percent: the share
    of the logical processors, 1 to 100, the trials of the strength
    reduction may use (it changes no number). regularized (true or false):
    a stage with a material of psi < phi that does not converge is solved
    again with a viscous term in the return of that material, relaxed with
    the load held and closed with the laws without it (spec 011);
    regularized_kappa (the term over its threshold of ellipticity, > 0) and
    regularized_relaxations (the increments with the load held allowed, >=
    1). theta (1/2 to 1; 1, backward Euler, by default): the scheme in time
    of a consolidation (spec 019, D4). Without arguments it
    changes nothing and returns the settings. In a model whose materials
    are all elastic every stage is solved in one step whatever the steps
    say: there they do not move the result. ``deciding`` is what the
    results will carry."""
    given = {k: coerce_value(v, kind, k) for k, v, kind in (
        ("tolerance", tolerance, float), ("max_iterations", max_iterations, int),
        ("max_cuts", max_cuts, int), ("steps", steps, int), ("factors", factors, list[float]),
        ("line_search", line_search, bool), ("cpu_percent", cpu_percent, int),
        ("regularized", regularized, bool), ("regularized_kappa", regularized_kappa, float),
        ("regularized_relaxations", regularized_relaxations, int), ("theta", theta, float))
        if v is not None}
    if automatic is not None:
        if not isinstance(automatic, dict) or set(automatic) != set(ogr_file.AUTOMATIC):
            raise InvalidArgument(say("fem.solver.automatic"))
        given["automatic"] = tuple(coerce_value(automatic[k], float, f"automatic.{k}")
                                   for k in ogr_file.AUTOMATIC)
    handle, m = edit(ws, project_id, say("fem.step.analysis_configure"),
                     lambda m: ed.set_solver(m, **given))
    # every material of the model is elastic until spec 008 (translate.deciding_values)
    return {"project_id": handle.id,
            "settings": {**ogr_file.solver_dict(m.solver), "mode": m.solver.mode},
            "deciding": [{"what": str(what), "value": value, "why": str(why)}
                         for what, value, why in translate.solver_values(m.solver, elastic=True)]}


#: the settings of ssr_configure and their types
_SSR_ARGS = {"active": bool, "stage": str, "mode": str, "initial": float, "step": float,
             "tolerance": float, "final": float, "f_min": float, "f_max": float,
             "max_trials": int}


@OPERATIONS.operation("ssr_configure", toolset="analysis", mutates=True)
def ssr_configure(ws, project_id: Optional[str] = None, active: Optional[bool] = None,
                  stage: Optional[str] = None, mode: Optional[str] = None,
                  initial: Optional[float] = None, step: Optional[float] = None,
                  tolerance: Optional[float] = None, final: Optional[float] = None,
                  f_min: Optional[float] = None, f_max: Optional[float] = None,
                  max_trials: Optional[int] = None, last_stage: bool = False) -> dict:
    """Change the strength reduction (SSR) of the model: active (true or
    false), the stage it is done on (its id; last_stage true sets it back
    to the last), and how the critical factor is searched: mode "search"
    (from initial up by step while the trials converge, then halving
    between the largest that converges and the smallest that does not,
    down to tolerance) or "sweep" (from initial to final by step), f_min
    and f_max (the limits of the factor) and max_trials. Without arguments
    it changes nothing and returns the settings. ``deciding`` is what the
    results will carry."""
    given = {k: coerce_value(v, _SSR_ARGS[k], k) for k, v in (
        ("active", active), ("stage", stage), ("mode", mode), ("initial", initial),
        ("step", step), ("tolerance", tolerance), ("final", final), ("f_min", f_min),
        ("f_max", f_max), ("max_trials", max_trials)) if v is not None}
    if coerce_value(last_stage, bool, "last_stage"):
        if "stage" in given:
            raise InvalidArgument(say("fem.ssr.stage_twice"))
        given["stage"] = None
    if "mode" in given and given["mode"] not in MODES:
        raise unknown("mode", given["mode"], list(MODES))
    handle, m = edit(ws, project_id, say("fem.step.ssr_configure"),
                     lambda m: ed.set_ssr(m, **given))
    return {"project_id": handle.id, "settings": ogr_file.ssr_dict(m.ssr),
            "deciding": [{"what": str(what), "value": value, "why": str(why)}
                         for what, value, why in translate.ssr_values(m)]}


@OPERATIONS.operation("ssr_area_set", toolset="analysis", mutates=True)
def ssr_area_set(ws, project_id: Optional[str] = None, area: Optional[str] = None,
                 kind: Optional[str] = None, vertices: Optional[list] = None) -> dict:
    """Add an area of the strength reduction (without ``area``) or change
    one: kind "search" (the elements wholly outside every area are elastic
    in the trials) or "exclusion" (those wholly inside one are), and its
    vertices ([[x, y], ...], a closed polygon that does not cross itself).
    The areas of a model are all of one kind. They do not enter the
    mesh."""
    k = None if kind is None else coerce_value(kind, str, "kind")
    if k is not None and k not in SSR_AREA_KINDS:
        raise unknown("kind", k, list(SSR_AREA_KINDS))
    vs = None if vertices is None else points(vertices, "vertices")
    a = None if area is None else coerce_value(area, str, "area")
    out: dict = {}

    def change(m):
        new = ed.set_ssr_area(m, a, k, vs)
        out["area"] = a if a is not None else new.ssr_areas[-1].id
        return new

    handle, _m = edit(ws, project_id, say("fem.step.ssr_area_set"), change)
    return {"project_id": handle.id, "area": out["area"]}


@OPERATIONS.operation("ssr_area_delete", toolset="analysis", mutates=True)
def ssr_area_delete(ws, area: str, project_id: Optional[str] = None) -> dict:
    """Delete an area of the strength reduction."""
    a = coerce_value(area, str, "area")
    handle, _m = edit(ws, project_id, say("fem.step.ssr_area_delete"),
                      lambda m: ed.delete_ssr_area(m, a))
    return {"project_id": handle.id, "area": a}


@OPERATIONS.operation("analysis_run", toolset="analysis")
def analysis_run(ws, project_id: Optional[str] = None, variant: str = DEFAULT_VARIANT,
                 wait: float = 0.0) -> dict:
    """Calculate the model in a child process that can be cancelled; it
    writes <model>.h5 beside the model's file. ``variant``: the engine,
    "rust" (the compiled one) or "reference" (the one in Python, to check
    it); the results say which. Returns the job_id (and, with ``wait``
    seconds, the job's state when it ends or the wait does), and
    ``warnings``, those of project_validate: they do not stop it."""
    if variant not in VARIANTS:
        raise unknown("engine variant", variant, list(VARIANTS))
    wait = coerce_value(wait, float, "wait")
    handle = ws.get(project_id)
    with ws.reading(handle.id, "analysis") as held:
        if handle.path is None:
            raise InvalidArgument(say("fem.run.no_file", model=handle.id),
                                  hint=say("fem.run.no_file.hint"))
        if handle.unsaved():
            raise Conflict(say("fem.run.unsaved", model=handle.id),
                           hint=say("fem.run.unsaved.hint"))
        m = held.model
        with model_errors():
            found = start_problems(held)            # what would fail at once
            if found:
                raise md.ModelError(found)
        warned = start_warnings(held)
        results = str(calc.results_path(handle.path))
        job = ws.jobs.start("analysis", {"model": m, "model_path": str(handle.path)}, handle.id,
                            handle.document_hash(), {"variant": variant, "results": results})
    out = {"job_id": job.id, "project_id": handle.id, "results": results,
           "warnings": warned}
    if wait > 0:
        job.wait(wait)
        out.update(_status(job))
    else:
        out["state"] = job.status()["state"]
    return out


def _status(job) -> dict:
    st = job.status()
    if st.get("state") in ("done",) and job.summary() is not None:
        st["summary"] = job.summary()
    return st


@OPERATIONS.operation("job_get", toolset="analysis")
def job_get(ws, job_id: str, wait: float = 0.0) -> dict:
    """Where a job is: running (with its progress), done (with its summary:
    the results' status, the stages written and why it stopped), failed,
    cancelled or crashed (with the end of its log)."""
    job = ws.jobs.get(job_id)
    wait = coerce_value(wait, float, "wait")
    if wait > 0:
        job.wait(wait)
    return _status(job)


@OPERATIONS.operation("job_cancel", toolset="analysis")
def job_cancel(ws, job_id: str, grace_s: Optional[float] = None) -> dict:
    """Stop a job: between two stages within the grace (the stages solved
    are written, ``cancelled``), or by killing its process tree (the
    results file before stays)."""
    job = ws.jobs.get(job_id)
    st = job.cancel(None if grace_s is None else coerce_value(grace_s, float, "grace_s"))
    st["killed"] = job.killed
    return st


@OPERATIONS.operation("job_list", toolset="analysis")
def job_list(ws) -> dict:
    """Every job of this workspace, newest last."""
    return {"jobs": [{"job_id": j.id, "project_id": j.project_id, "state": j.status()["state"]}
                     for j in ws.jobs.jobs.values()]}
