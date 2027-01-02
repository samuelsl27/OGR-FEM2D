# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The operations on the results of a model (spec 006, T14; RF-6; spec 005):
their state, the queries, the summary by stage, the table, the report and
the field ready to be drawn.

* ``results_open`` says the state of the ``.h5`` beside the model's file
  (spec 005, RF-3): valid, stale, incomplete, cancelled, missing or damaged,
  and who wrote it;
* the others read it **only when it is valid**, unless ``allow_invalid``:
  then every answer carries the state it was read in, so a value of stale
  results is never taken for a valid one;
* values are in the units the results keep (m, kN, kPa) and in the user's
  convention (compression positive), and every answer says its unit, its
  convention and the settings that decided it (rule 12). The table is the
  exception: it is written in the units the model shows (spec 005, D15).

A stage is given by its id, the last one by default. The values a query
recovers at the nodes are worked out once per stage and kept with the
results while the model does not change.

Since spec 009 (T12) a trial of the strength reduction is asked like a
stage, by ``trial`` (its index in the table of trials, ``results_open``):
a query, the summary, the table, the field and the yielded points of a
trial are those of its fields, as of a stage (its displacement from the
start of its stage, D14).

Author: Samuel Sáez López
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import numpy as np
from ogr_core.api import InvalidArgument, NotConfigured, unknown
from ogr_core.api.coerce import coerce_value, point, points

from ...report import info
from ...results import calculate as calc
from ...results import bolts, drawing, joints, liners, links, queries, supports, table
from ...results import flow as rflow
from ...results import quantities as qt
from ...results import ubiquitous as rubi
from ..messages import say
from ..registry import OPERATIONS

#: why a stage of a history is not «solved» (spec 040, I-47): it is no failure
NOT_SOLVED = ("nothing changes in this stage: there was nothing to solve, and its state is that of "
              "the stage before, or the initial one")
QUERY_KINDS = ("line", "boundary", "nodes", "points", "at", "history")


def _entry(ws, handle) -> dict:
    """The results of the handle's model as opened, and their views."""
    # the results as opened, and their views (with the values they recover),
    # are kept while neither the model nor its results file change: the
    # state is of those two (v0.0.15: opening again for every question
    # took 0.1 s with the mesh of case 005, the cursor asks many)
    h5 = calc.results_path(handle.path)
    st = h5.stat() if h5.exists() else None
    stamp = None if st is None else (st.st_mtime_ns, st.st_size)
    key = (str(handle.path), handle.document_hash(), stamp)
    cache = handle.exec_ns.setdefault("_results", {})
    if key not in cache:
        with ws.reading(handle.id, "results") as held:
            opened = calc.open_results(handle.path, held.model)
        cache.clear()
        cache[key] = {"opened": opened, "views": {}}
    return cache[key]


def _results_of(ws, project_id, allow_invalid: bool):
    """(handle, the opened results, the results) for a question."""
    handle = ws.get(project_id)
    if handle.path is None:
        raise InvalidArgument(say("fem.run.no_file", model=handle.id),
                              hint=say("fem.run.no_file.hint"))
    entry = _entry(ws, handle)
    opened = entry["opened"]
    if opened.status != calc.VALID and not coerce_value(allow_invalid, bool, "allow_invalid"):
        raise NotConfigured(say("fem.results.not_valid", status=opened.status,
                                message=opened.message or "-"),
                            hint=say("fem.results.not_valid.hint"))
    try:
        r = opened.read_anyway()
    except calc.NotValidError:
        raise NotConfigured(say("fem.results.not_valid", status=opened.status,
                                message=opened.message or "-"),
                            hint=say("fem.results.not_valid.hint")) from None
    return handle, opened, r, entry["views"]


def _view(r, views, stage, trial=None, model=None, sample=None):
    """The view of a stage (or of a trial; or of a stage of a sample of the
    probabilistic analysis kept, spec 027, D33), with the post-process of
    ubiquitous joints of ``model`` (spec 025, D21: it is the model's, and
    changing it does not stale the results)."""
    if sample is not None:
        if trial is not None:
            raise InvalidArgument(say("fem.results.sample_or_trial"))
        view = _sample_view(r, views, stage, sample)
        view.ubiquitous = rubi.definition(model)
        return view
    view = _stage_view(r, views, stage, trial)
    view.ubiquitous = rubi.definition(model)
    return view


def _stage_view(r, views, stage, trial=None):
    if trial is not None:
        return _trial_view(r, views, stage, trial)
    ids = [r.stage_info(k)["id"] for k in range(r.n_stages)]
    if stage is None:
        k = r.n_stages - 1
    elif stage in ids:
        k = ids.index(stage)
    else:
        raise unknown("stage of the results", stage, ids)
    if k not in views:
        views[k] = queries.View(r, k)
    return views[k]


def _sample_view(r, views, stage, sample):
    """The view of a stage of sample ``sample`` (its number, from 1) of the
    probabilistic analysis, kept in ``<root>.samples`` (spec 027, D33)."""
    from ...results import probabilistic as pr
    from ...results import store
    j = coerce_value(sample, int, "sample")
    sd = r.statistics()
    if sd is None or not sd.attrs.get("kept"):
        raise InvalidArgument(say("fem.results.no_samples_kept"))
    path = r.path.with_name(sd.attrs["kept"]) / (pr.sample_name(j - 1) + ".h5")
    if not path.exists():
        raise unknown("sample kept", j, sorted(int(x.stem) for x in path.parent.glob("*.h5")))
    key = ("sample", j)
    if key not in views:
        views[key] = store.read(path)
    s = views[key]
    ids = [s.stage_info(k)["id"] for k in range(s.n_stages)]
    k = s.n_stages - 1 if stage is None else (ids.index(stage) if stage in ids else None)
    if k is None:
        raise unknown("stage of the sample", stage, ids)
    if ("sample", j, k) not in views:
        views[("sample", j, k)] = queries.View(s, k)
    return views[("sample", j, k)]


def _trial_view(r, views, stage, trial):
    """The view of trial ``trial`` of the strength reduction."""
    if stage is not None:
        raise InvalidArgument(say("fem.results.stage_or_trial"))
    j = coerce_value(trial, int, "trial")
    ssr = r.ssr()
    if ssr is None:
        raise InvalidArgument(say("fem.results.no_ssr"))
    if not 0 <= j < len(ssr.trials):
        raise unknown("trial of the strength reduction", j, list(range(len(ssr.trials))))
    if not ssr.trials[j].fields:
        raise InvalidArgument(say("fem.results.trial_failed", trial=j,
                                  factor=f"{ssr.trials[j].factor:.6g}"))
    key = ("trial", j)
    if key not in views:
        views[key] = queries.View(r.trial(j), 0)
    return views[key]


def _ssr_dict(r) -> dict | None:
    """The strength reduction of the results (spec 009, D14), or None."""
    s = r.ssr()
    if s is None:
        return None
    return {"stage": s.stage_id, "status": s.status, "factor": s.factor,
            "interval": list(s.interval), "reason": s.reason, "settings": s.settings,
            "computed": s.computed, "batches": s.batches, "workers": s.workers,
            "reduced_elements": s.reduced_elements, "elastic_elements": s.elastic_elements,
            "trials": [{"trial": t.index, "factor": t.factor, "converged": t.converged,
                        "solved": t.solved, "reached": t.reached, "smallest": t.smallest,
                        "max_displacement": t.displacement, "iterations": t.iterations,
                        "increments": t.increments, "seconds": t.seconds,
                        "failure": t.failure, "fields": t.fields,
                        "regularized": t.regularized, "cause": t.cause,
                        "place": None if t.place is None else list(t.place),
                        "element": t.element} for t in s.trials],
            "regularized_trials": sum(t.regularized for t in s.trials),
            # what the factor may owe to something else than the failure (spec 038,
            # D25, D28, D31; rule 12)
            "max_iterations": s.max_iterations, "by_the_cap": s.by_the_cap,
            "local": None if s.local is None else {"element": s.local.element,
                                                   "place": list(s.local.place)},
            "material_changes": s.material_changes,
            # the surface of the ground held in the stage (spec 042, D3)
            "fixed_surface": [{"start": list(p), "end": list(q), "held": held}
                              for p, q, held in s.fixed_surface]}


def _quantity(quantity: str, flow: bool = False, line: bool = False) -> str:
    """A quantity of the catalogue; with ``flow``, of the flow too (spec
    017, results/flow.py); with ``line``, the stresses on a line (spec 040,
    D32)."""
    from ...results import thermal as rthermal
    ids = [q.id for q in qt.CATALOGUE] + ([q.id for q in rflow.CATALOGUE + rthermal.CATALOGUE]
                                          if flow else []) + (list(qt.LINE_BY_ID) if line else [])
    if quantity not in ids:
        raise unknown("quantity", quantity, ids)
    return quantity


def _row(r: queries.Row) -> dict:
    return {"point": r.point, "x": r.x, "y": r.y, "distance": r.distance, "value": r.value,
            "element": r.element, "material": r.material, "source": r.source, "reason": r.reason}


def _query_dict(q: queries.Query, opened) -> dict:
    return {"state": opened.status, "quantity": q.quantity, "stage": q.stage_id, "what": q.what,
            "unit": q.unit, "convention": q.convention, "method": q.method,
            "settings": [[k, v] for k, v in q.settings], "rows": [_row(r) for r in q.rows]}


@OPERATIONS.operation("results_open", toolset="results")
def results_open(ws, project_id: Optional[str] = None) -> dict:
    """The state of the results beside the model's file (valid, stale,
    incomplete, cancelled, missing, damaged), who wrote them, their stages
    and what decided them (the values written with them, rule 12). Of each
    stage, how it was solved: its increments (None in results of before
    the v0.0.17, which did not keep them), how many converged at the
    rounding floor and not within the tolerance, the most iterations one
    took and the cuts. ``failed``: of a calculation stopped by a stage that
    did not converge, the load factor that stage reached, the smallest
    increment it tried, and how many increments converged and were cut
    before it stopped. ``ssr``: the strength reduction (None without it):
    its stage, status, factor, interval, why the search stopped, and its
    table of trials, each with its index (``trial`` in the other results
    operations), factor, whether it converged, how far it got and whether
    it has fields. ``dynamic`` of a stage (None for a static one, spec 028):
    the time of its end, the error of its steps, the smallest and the
    largest step, its notes, how many steps and its history points."""
    handle = ws.get(project_id)
    if handle.path is None:
        raise InvalidArgument(say("fem.run.no_file", model=handle.id),
                              hint=say("fem.run.no_file.hint"))
    opened = _entry(ws, handle)["opened"]
    out = {"project_id": handle.id, "state": opened.status, "message": opened.message,
           "other_version": opened.other_version, "path": str(opened.path), "stages": []}
    try:
        r = opened.read_anyway()
    except calc.NotValidError:
        return out
    out["stages"] = [{k: r.solution(i)[k] for k in (
        "id", "name", "solved", "steps", "tolerance", "cuts", "increments", "at_floor",
        "most_iterations", "regularized", "apex_without_dilatancy",
        "brittle_repeats")} for i in range(r.n_stages)]
    for i, s in enumerate(out["stages"]):
        # the construction (spec 012, D2, D1): how many nodes entered (their
        # displacement is after their placement) and how many elements hold
        nodes, elements, held = r.construction(i)
        s["entered_nodes"], s["entered_elements"] = len(nodes), len(elements)
        s["holding"] = 0 if held is None else sum(1 for h in held if h > 0.0)
        # how a dynamic stage was solved (spec 028, D20; rule 12)
        s["dynamic"] = r.dynamic_info(i)
    failed = r.failed()
    if failed is not None:
        out["failed"] = {"stage": r.header.stopped_at, "reached": failed.reached,
                         "smallest": failed.smallest,
                         "increments": sum(i.status in ("converged", "floor")
                                           for i in failed.increments),
                         "cuts": sum(i.status == "cut" for i in failed.increments),
                         "regularized": failed.regularized}
    out["engine"] = r.header.engine_variant
    out["ssr"] = _ssr_dict(r)
    # the probabilistic analysis (spec 027, D19): its method, its samples and
    # the stages that have statistics (None without it)
    sd = r.statistics()
    out["statistics"] = None if sd is None else {
        "method": sd.attrs["method"], "status": sd.attrs["status"],
        "planned": int(sd.attrs["samples"]), "computed": len(sd.rows["status"]),
        "stages": [out["stages"][k]["id"] for k, g in sorted(sd.stages.items())
                   if g[1] and k < len(out["stages"])],
        # the samples kept, by their number from 1 (spec 027, D33)
        "kept": (sorted(int(x.stem) for x in r.path.with_name(sd.attrs["kept"]).glob("*.h5"))
                 if sd.attrs.get("kept") else [])}
    # what decided these results, as they were written with them (rule 12;
    # spec 006, T33: the interpretation shows it beside the field)
    out["deciding"] = [[what, value, why] for what, value, why in r.deciding]
    return out


def _query(handle, view, r, quantity, kind, points_xy, n, boundary, distance, side, x, y,
           views=None):
    """The query asked; what the query refuses (a line with two points the
    same, a distance without its side...) as an ``InvalidArgument`` that
    says it (RF-7; v0.0.15, T32: it escaped as a ValueError)."""
    try:
        return _ask(handle, view, r, quantity, kind, points_xy, n, boundary, distance, side,
                    x, y, views)
    except ValueError as err:
        raise InvalidArgument(say("fem.query.refused", what=str(err))) from None


def _ask(handle, view, r, quantity, kind, points_xy, n, boundary, distance, side, x, y,
         views=None):
    if kind == "line":
        return queries.line(view, quantity, points(points_xy, "points_xy"),
                            None if n is None else coerce_value(n, int, "n"))
    if kind == "boundary":
        with_model = handle.project.model
        if with_model.boundary(boundary) is None:
            raise unknown("boundary", boundary, [b.id for b in with_model.boundaries])
        return queries.on_boundary(view, quantity, with_model, boundary,
                                   None if n is None else coerce_value(n, int, "n"),
                                   coerce_value(distance, float, "distance"), side)
    if kind == "nodes":
        return queries.all_nodes(view, quantity)
    if kind == "points":
        return queries.all_points(view, quantity)
    if kind == "at":
        if x is None or y is None:
            raise InvalidArgument(say("fem.results.at_needs_xy"))
        return queries.at(view, quantity, coerce_value(x, float, "x"), coerce_value(y, float, "y"))
    return queries.history(r, quantity, coerce_value(x, float, "x"), coerce_value(y, float, "y"),
                           views)


@OPERATIONS.operation("results_query", toolset="results")
def results_query(ws, quantity: str, kind: str, project_id: Optional[str] = None,
                  stage: Optional[str] = None, points_xy: Optional[list] = None,
                  n: Optional[int] = None, boundary: Optional[str] = None,
                  distance: float = 0.0, side: Optional[str] = None,
                  x: Optional[float] = None, y: Optional[float] = None,
                  allow_invalid: bool = False, trial: Optional[int] = None,
                  sample: Optional[int] = None, reference: Optional[str] = None) -> dict:
    """A quantity along a line or polyline (points_xy; n points along it, or
    its vertices), on a boundary (at distance to a side), at every node, at
    every integration point, at (x, y) in the stage (at), or at (x, y)
    through the stages (history). ``trial``: of a trial of the strength
    reduction instead of a stage (its index in results_open's ssr). A
    quantity of the flow (spec 017) is asked at (x, y) only (``at``): its
    value in the triangle of the flow that holds the point, or through the
    stages (``history``; the heat too, spec 040, D35). line_sigma_n and
    line_tau (D32), the normal and the shear stress on the line, are asked
    along a line only. ``reference``
    (spec 037, D14): the id of a stage whose values are taken from those of
    this one. In a history, ``solved`` false is no failure: nothing changed
    in that stage, as ``why`` says (not with the flow, the heat, a history or a trial)."""
    quantity = _quantity(quantity, flow=True, line=kind == "line")
    if reference is not None and (quantity in rflow.BY_ID or kind == "history"
                                  or trial is not None or sample is not None):
        raise InvalidArgument(say("fem.field.refused", what="a difference with a stage is of a "
                                  "stage of the results and of a quantity of the catalogue"))
    if kind not in QUERY_KINDS:
        raise unknown("query kind", kind, list(QUERY_KINDS))
    handle, opened, r, views = _results_of(ws, project_id, allow_invalid)
    if quantity in rflow.BY_ID and kind != "history":
        if kind != "at" or x is None or y is None:
            raise InvalidArgument(say("fem.flow.at_only"))
        view = _view(r, views, stage, trial, handle.project.model, sample)
        q = rflow.get(quantity)
        xx, yy = coerce_value(x, float, "x"), coerce_value(y, float, "y")
        try:
            value = rflow.FlowView(r, view.stage).at(quantity, xx, yy)
            reason = "" if value is not None else "outside"
        except ValueError:
            value, reason = None, "no_flow"
        return {"state": opened.status, "quantity": quantity, "stage": view.info["id"],
                "what": "at", "unit": q.unit, "convention": q.convention, "method": "flow",
                "settings": [], "rows": [{"point": 0, "x": xx, "y": yy, "distance": None,
                                          "value": value, "element": None, "material": None,
                                          "source": "flow", "reason": reason}]}
    from ...results import thermal as rthermal
    if quantity in rthermal.BY_ID and kind != "history":
        # the heat (spec 029): at (x, y), or along a polyline (n points, or its vertices)
        if reference is not None:
            raise InvalidArgument(say("fem.field.refused", what="a difference with a stage is "
                                      "of a quantity of the catalogue, not of the heat"))
        view = _view(r, views, stage, trial, handle.project.model, sample)
        q = rthermal.get(quantity)
        if kind == "at" and x is not None and y is not None:
            pts = [(coerce_value(x, float, "x"), coerce_value(y, float, "y"))]
        elif kind == "line" and points_xy is not None:
            try:
                pts, _d = queries.spread([point(p, "points_xy") for p in points_xy],
                                         None if n is None else coerce_value(n, int, "n"))
            except ValueError as err:
                raise InvalidArgument(say("fem.field.refused", what=str(err))) from None
        else:
            raise InvalidArgument(say("fem.thermal.at_only"))
        try:
            tv = rthermal.ThermalView(r, view.stage)
        except ValueError:
            raise InvalidArgument(say("fem.thermal.no_heat", stage=view.info["id"])) from None
        rows, run = [], 0.0
        for i, (px, py) in enumerate(pts):
            if i:
                run += float(np.hypot(px - pts[i - 1][0], py - pts[i - 1][1]))
            value = tv.at(quantity, px, py)
            rows.append({"point": i, "x": px, "y": py, "distance": run if kind == "line" else None,
                         "value": value, "element": None, "material": None, "source": "thermal",
                         "reason": "" if value is not None else "outside"})
        return {"state": opened.status, "quantity": quantity, "stage": view.info["id"],
                "what": kind, "unit": rthermal.UNITS[q.unit], "convention": q.convention,
                "method": "thermal", "settings": [], "rows": rows}
    if kind == "history":
        h = _query(handle, None, r, quantity, kind, points_xy, n, boundary, distance, side, x, y,
                   views)
        q = qt.get(quantity)
        return {"state": opened.status, "quantity": quantity, "what": "history",
                "unit": rthermal.UNITS[q.unit] if quantity in rthermal.BY_ID else q.unit,
                "convention": q.convention, "x": h.x, "y": h.y,
                "stages": [{"stage": s.stage_id, "name": s.name, "solved": s.solved,
                            "why": "" if s.solved else NOT_SOLVED,
                            "time": s.time,
                            "rows": [_row(row) for row in s.rows]} for s in h.stages]}
    view = _view(r, views, stage, trial, handle.project.model, sample)
    if reference is not None:                                         # spec 037, D14
        view = queries.Difference(view, _stage_view(r, views,
                                                    coerce_value(reference, str, "reference")))
    try:
        q = _query(handle, view, r, quantity, kind, points_xy, n, boundary, distance, side, x, y)
    except ValueError as err:
        if reference is None:
            raise
        raise InvalidArgument(say("fem.field.refused", what=str(err))) from None
    out = _query_dict(q, opened)
    out["reference"] = reference
    return out


@OPERATIONS.operation("volume_loss", toolset="results")
def volume_loss(ws, boundary: str, project_id: Optional[str] = None,
                stage: Optional[str] = None, reference: Optional[str] = None,
                allow_invalid: bool = False) -> dict:
    """The volume loss of an excavation (spec 040, D33), in plane strain: of
    the closed ``boundary`` in a stage (or since the stage ``reference``),
    ``settlement``, V_s (m2), the net settlement of the ground surface along
    x; ``trough``, its part where the surface goes down; ``lost``, the area
    the excavation loses (the displacement along the normal out of the
    ground, integrated along it); ``area``, A_0, that it encloses
    undeformed; and ``ratio``, V_L = V_s / A_0. In a ground that does not
    change its volume, with base and sides that do not move along their
    normal, V_s and the area lost are the same. ``surface``: [x, settlement]
    of every node of the surface."""
    from ...results import volume
    handle, opened, r, views = _results_of(ws, project_id, allow_invalid)
    m = handle.project.model
    if m.boundary(boundary) is None:
        raise unknown("boundary", boundary, [b.id for b in m.boundaries])
    view = _view(r, views, stage, None, m)
    if reference is not None:
        view = queries.Difference(view, _stage_view(r, views,
                                                    coerce_value(reference, str, "reference")))
    try:
        v = volume.volume_loss(view, m, boundary)
    except ValueError as err:
        raise InvalidArgument(say("fem.query.refused", what=str(err))) from None
    return {"state": opened.status, "stage": v.stage_id, "boundary": boundary,
            "reference": reference, "settlement": v.settlement, "trough": v.trough,
            "lost": v.lost, "area": v.area, "ratio": v.ratio, "largest": v.largest,
            "surface": [list(p) for p in v.surface]}


@OPERATIONS.operation("results_summary", toolset="results")
def results_summary(ws, project_id: Optional[str] = None, stage: Optional[str] = None,
                    quantities: Optional[list] = None, allow_invalid: bool = False,
                    trial: Optional[int] = None, sample: Optional[int] = None) -> dict:
    """The extremes of each quantity at the points and at the nodes, where
    they are; the greatest displacement; the reactions, in total and (with
    valid results) by boundary. ``trial``: of a trial of the strength
    reduction instead of a stage."""
    handle, opened, r, views = _results_of(ws, project_id, allow_invalid)
    view = _view(r, views, stage, trial, handle.project.model, sample)
    ids = None if quantities is None else [_quantity(q) for q in quantities]
    s = queries.summary(view, handle.project.model if opened.status == calc.VALID else None, ids)
    return {"state": opened.status, "stage": s.stage_id,
            "extremes": [{"quantity": e.quantity, "at": e.at, "max": e.maximum,
                          "max_where": list(e.max_where), "min": e.minimum,
                          "min_where": list(e.min_where)} for e in s.extremes],
            "max_displacement": s.max_displacement, "max_displacement_node": s.max_displacement_node,
            "reactions": list(s.reactions),
            "reactions_by_boundary": [[b, rx, ry] for b, rx, ry in s.reactions_by_boundary]}


@OPERATIONS.operation("results_table", toolset="results")
def results_table(ws, path: str, quantity: str, kind: str, project_id: Optional[str] = None,
                  stage: Optional[str] = None, points_xy: Optional[list] = None,
                  n: Optional[int] = None, boundary: Optional[str] = None,
                  distance: float = 0.0, side: Optional[str] = None,
                  x: Optional[float] = None, y: Optional[float] = None,
                  overwrite: bool = False, allow_invalid: bool = False,
                  trial: Optional[int] = None, sample: Optional[int] = None) -> dict:
    """Write a query as a CSV table (spec 005, D15), in the units the model
    shows; another existing file is not replaced unless ``overwrite``.
    ``trial``: of a trial of the strength reduction instead of a stage."""
    quantity = _quantity(quantity, flow=kind == "history", line=kind == "line")
    if kind not in QUERY_KINDS:
        raise unknown("query kind", kind, list(QUERY_KINDS))
    target = ws.resolve_path(path, for_write=True, overwrite=coerce_value(overwrite, bool,
                                                                         "overwrite"),
                             suffix=".csv")
    handle, opened, r, views = _results_of(ws, project_id, allow_invalid)
    view = None if kind == "history" else _view(r, views, stage, trial, handle.project.model, sample)
    q = _query(handle, view, r, quantity, kind, points_xy, n, boundary, distance, side, x, y)
    m = handle.project.model
    table.write(target, q, units=m.units, analysis=m.analysis,
                fingerprint=r.header.model_fingerprint)
    return {"state": opened.status, "path": str(target)}


@OPERATIONS.operation("results_report", toolset="results")
def results_report(ws, project_id: Optional[str] = None, format: str = "text",
                   path: Optional[str] = None, overwrite: bool = False) -> dict:
    """The report of the model and of its results (text or html), and, with
    ``path``, written to that file; or its sections, each with its key,
    title and rows (``sections``: the window says them in the reader's
    language, each line carries its code)."""
    if format not in ("text", "html", "sections"):
        raise unknown("report format", format, ["text", "html", "sections"])
    handle = ws.get(project_id)
    with ws.reading(handle.id, "report") as held:
        opened = calc.open_results(handle.path, held.model) if handle.path else None
        sections = info.report(held.model, opened)
    out = {"project_id": handle.id, "format": format, "state": opened.status if opened else None}
    if format == "sections":
        if path is not None:
            raise InvalidArgument(say("fem.report.sections_no_path"))
        out["sections"] = [{"key": s.key, "title": s.title, "rows": [list(r) for r in s.rows]}
                           for s in sections]
        return out
    text = info.to_text(sections) if format == "text" else info.to_html(sections)
    if path is not None:
        target = ws.resolve_path(path, for_write=True,
                                 overwrite=coerce_value(overwrite, bool, "overwrite"),
                                 suffix=".txt" if format == "text" else ".html")
        Path(target).write_text(text, encoding="utf-8")
        out["path"] = str(target)
    else:
        out["report"] = text
    return out


@OPERATIONS.operation("results_field", toolset="results")
def results_field(ws, quantity: str, project_id: Optional[str] = None,
                  stage: Optional[str] = None, level: int = drawing.DEFAULT_LEVEL,
                  absolute: bool = False, range_mode: str = drawing.AUTO_STAGE,
                  low: Optional[float] = None, high: Optional[float] = None,
                  allow_invalid: bool = False, as_arrays: bool = False,
                  trial: Optional[int] = None, statistic: str = "base",
                  sample: Optional[int] = None, k: float = 0.0, deformed: bool = False,
                  scale: Optional[float] = None, reference: Optional[str] = None) -> dict:
    """A quantity ready to be drawn: the triangles of every active element
    subdivided (level), their values and the range of the legend
    (auto_stage, auto_all or custom). With ``as_arrays`` the arrays as they
    are (for the interface, in the same process); otherwise as lists.
    ``trial``: of a trial of the strength reduction instead of a stage.
    A quantity of the flow (total_head, pressure_head, flow_pressure,
    discharge_x, discharge_y, discharge, gradient, permeability_x,
    permeability_y) is drawn on the triangles of the flow of the stage.
    ``statistic`` (spec 027): "base" (the calculation with the means, the
    default), or of the probabilistic analysis "mean", "std" (the standard
    deviation), "cv" (std / |mean|) or "yield" (the probability of yielding
    of each element; the quantity is then not read), "condition" (mu + k
    sigma, ``k`` from -3 to 3); with a statistic, ``range_mode``
    "three_sigma" fixes the legend to mu - 3 sigma ... mu + 3 sigma.
    ``sample``: of a sample of the probabilistic analysis kept (its number,
    from 1) instead of the results (spec 027, D33).
    ``deformed`` (spec 037, D12): on the deformed shape, every node at
    x + scale u (``scale`` None: the automatic one, the largest displacement
    drawn as 5 % of the mesh); the factor used is in ``scale``.
    ``reference`` (spec 037, D14): the id of a stage whose values are taken
    from those of this one (the field of the difference); its legend's range
    is of this stage or custom."""
    from ...results import statistics as rs
    quantity = _quantity(quantity, flow=True)
    statistic = coerce_value(statistic, str, "statistic")
    if statistic not in rs.STATISTICS:
        raise unknown("statistic", statistic, list(rs.STATISTICS))
    handle, opened, r, views = _results_of(ws, project_id, allow_invalid)
    view = _view(r, views, stage, trial, handle.project.model, sample)
    lvl = coerce_value(level, int, "level")
    ab = coerce_value(absolute, bool, "absolute")
    lo = None if low is None else coerce_value(low, float, "low")
    hi = None if high is None else coerce_value(high, float, "high")
    try:
        if statistic != rs.BASE:
            if trial is not None or sample is not None or quantity in rflow.BY_ID or ab:
                raise ValueError("a statistic is of a stage, of a quantity of the catalogue, "
                                 "not absolute")
            kk = coerce_value(k, float, "k")
            stat_results = view.results            # a sample kept has none: refused by name
            f = rs.field(stat_results, view.stage, quantity, statistic, lvl, kk)
            rng = rs.value_range(stat_results, view.stage, quantity, statistic, range_mode, lvl,
                                 lo, hi, f, kk)
        else:
            ref = None
            if reference is not None:
                if trial is not None or sample is not None:
                    raise ValueError("a difference with a stage is of a stage of the results, "
                                     "not of a trial nor of a sample")
                if range_mode == drawing.AUTO_ALL:
                    raise ValueError("the range of a difference with a stage is that of the "
                                     "stage drawn or a custom one")
                ref = _stage_view(r, views, coerce_value(reference, str, "reference"))
                view = queries.Difference(view, ref)
            f_used, largest = 0.0, None
            if coerce_value(deformed, bool, "deformed"):
                auto, largest = drawing.deformation_scale(view)
                f_used = auto if scale is None else coerce_value(scale, float, "scale")
            f = drawing.field(view, quantity, lvl, ab, f_used,
                              _cuts(handle, opened) if f_used else None)
            rng = drawing.value_range(view, quantity, range_mode, lvl, ab, lo, hi,
                                      views=views, drawn=f)
    except ValueError as err:
        raise InvalidArgument(say("fem.field.refused", what=str(err))) from None
    q = qt.get(quantity)
    out = {"state": opened.status, "quantity": quantity, "stage": view.info["id"],
           "trial": None if trial is None else coerce_value(trial, int, "trial"),
           "unit": q.unit, "convention": q.convention, "level": lvl, "absolute": ab,
           "range": list(rng), "range_mode": range_mode, "statistic": statistic,
           "k": float(k) if statistic == rs.CONDITION else None, "sample": sample}
    if statistic in (rs.CV, rs.YIELD):
        out["unit"] = "dimensionless"
    if statistic == rs.BASE:
        out["scale"] = f_used if deformed else None
        out["largest_displacement"] = largest
        out["reference"] = None if ref is None else ref.info["id"]
    arrays = {"xy": f.xy, "triangles": f.triangles, "values": f.values,
              "element": f.element, "material": f.material}
    if coerce_value(as_arrays, bool, "as_arrays"):
        out.update(arrays)
    else:
        out.update({k: np.asarray(v).tolist() for k, v in arrays.items()})
    return out


def _cuts(handle, opened) -> tuple:
    """The elements the XFEM joints of the model cut, with their parts (spec
    040, D38); none without them, or with the results of another model (its
    joints may be elsewhere)."""
    m = handle.project.model
    if opened.status == calc.STALE or not (any(j.xfem for j in m.joints)
                                           or any(n.xfem for n in m.joint_networks)):
        return ()
    from ...model import translate
    laid = translate.context(m).xfem
    return () if laid is None else laid.engine.cut_elements


@OPERATIONS.operation("results_deformed", toolset="results")
def results_deformed(ws, project_id: Optional[str] = None, stage: Optional[str] = None,
                     scale: Optional[float] = None, reference: Optional[str] = None,
                     allow_invalid: bool = False, trial: Optional[int] = None,
                     as_arrays: bool = False) -> dict:
    """The deformed mesh of a stage (spec 037, D12): every node at
    x + scale u (``scale`` None: the automatic one, the largest displacement
    drawn as 5 % of the mesh) and the elements active; with ``reference``
    (D14), u is the displacement since that stage. Each copy of a node at a
    joint moves with its own displacement. An element an XFEM joint cuts is
    not in ``elements``: ``parts`` has the sides of each of its parts, on its
    side of the joint, [[x0, y0], [x1, y1]] (spec 040, D38)."""
    handle, opened, r, views = _results_of(ws, project_id, allow_invalid)
    view = _view(r, views, stage, trial, handle.project.model)
    ref = None
    if reference is not None:
        if trial is not None:
            raise InvalidArgument(say("fem.field.refused", what="a difference with a stage is "
                                      "of a stage of the results, not of a trial"))
        ref = _stage_view(r, views, coerce_value(reference, str, "reference"))
        view = queries.Difference(view, ref)
    auto, largest = drawing.deformation_scale(view)
    f = auto if scale is None else coerce_value(scale, float, "scale")
    nodes = drawing.deformed_nodes(view, f)
    cuts = _cuts(handle, opened)
    parts = drawing.deformed_parts(view, f, cuts)
    whole = np.array(view.active, dtype=bool)
    whole[[c.element for c in cuts]] = False
    elements = np.flatnonzero(whole)
    out = {"state": opened.status, "stage": view.info["id"], "scale": f, "automatic": auto,
           "parts": [[[list(a), list(b)] for a, b in p] for p in parts],
           "largest_displacement": largest, "reference": None if ref is None else ref.info["id"]}
    if coerce_value(as_arrays, bool, "as_arrays"):
        out.update(nodes=nodes, elements=elements)
    else:
        out.update(nodes=nodes.tolist(), elements=elements.tolist())
    return out


@OPERATIONS.operation("results_yielded", toolset="results")
def results_yielded(ws, project_id: Optional[str] = None, stage: Optional[str] = None,
                    allow_invalid: bool = False, trial: Optional[int] = None,
                    sample: Optional[int] = None) -> dict:
    """The integration points that yielded in the last step of a stage
    (spec 008, D11), with their mode: bits 1 shear, 2 tension, 4 residual;
    and the points at their residual strength, yielding now or not. Counts
    by mode. Results of before v0.0.20 have no mode: refused by name.
    ``trial``: of a trial of the strength reduction instead of a stage."""
    handle, opened, r, views = _results_of(ws, project_id, allow_invalid)
    view = _view(r, views, stage, trial, handle.project.model, sample)
    modes = view.results.modes(view.stage)
    if modes is None:
        raise InvalidArgument(say("fem.yielded.none"))
    m = view.mesh
    on = np.flatnonzero(modes != 0)
    counts = {"shear": int(np.count_nonzero(modes & 1)), "tension": int(np.count_nonzero(modes & 2)),
              "residual": int(np.count_nonzero(modes & 4))}
    return {"state": opened.status, "stage": view.info["id"],
            "points": m.points[on].tolist(), "modes": modes[on].astype(int).tolist(),
            "counts": counts, "total": int(len(modes))}


@OPERATIONS.operation("liner_forces", toolset="results")
def liner_forces(ws, project_id: Optional[str] = None, stage: Optional[str] = None,
                 liner: Optional[int] = None, allow_invalid: bool = False) -> dict:
    """The forces of the liners in a stage (spec 013, D13), one row per beam
    along each liner from its start: its ends and their distance along it
    (m), N (kN/m, COMPRESSION POSITIVE), V (kN/m) and M (kN m/m) at each end,
    M positive pulling the face on the right of the liner's direction and V
    = dM/ds, and at a node between two beams N and V on the bisector of the
    two (D17); whether a point of the beam yielded; and the N and M of every
    component of its section at its points. ``liner``: one liner only (its
    index). Per liner, the largest |N|, |V| and |M| and the beams that
    yielded."""
    handle, opened, r, views = _results_of(ws, project_id, allow_invalid)
    view = _view(r, views, stage, None, handle.project.model)
    table = liners.rows(r, view.stage)
    if liner is not None:
        k = coerce_value(liner, int, "liner")
        table = [row for row in table if row.liner == k]
    return {"state": opened.status, "stage": view.info["id"],
            "units": {"N": "kN/m", "V": "kN/m", "M": "kN m/m", "s": "m"},
            "convention": "N compression positive; M positive pulls the face on the right of "
                          "the liner's direction; V = dM/ds (spec 013, D2); at a node between "
                          "two beams, N and V on the bisector of the two (D17)",
            "rows": [liners.as_dict(row) for row in table],
            "extremes": {str(k): v for k, v in liners.extremes(table).items()}}


@OPERATIONS.operation("bolt_forces", toolset="results")
def bolt_forces(ws, project_id: Optional[str] = None, stage: Optional[str] = None,
                bolt: Optional[int] = None, allow_invalid: bool = False) -> dict:
    """The forces of the bolts in a stage (spec 014, D13), PER BOLT (the
    engine works per metre out of the plane and they are multiplied by the
    spacing, D6), TENSION POSITIVE: per bar along each bolt from its head,
    its distance (m) and N (kN), whether it is at its limit, marked (broken)
    or a constant force (its pretension); per point of its interface, s,
    tau (kN/m, positive when the bolt pulls the ground towards its tail: a
    pull-out gives tau < 0 at the head), the slip (m) and whether it slips;
    per point, the displacement along the bolt (m). ``bolt``: one only (its
    index). Per bolt, the largest N and how many bars and points are at
    their limit."""
    handle, opened, r, views = _results_of(ws, project_id, allow_invalid)
    view = _view(r, views, stage, None, handle.project.model)
    found = bolts.tables(r, view.stage)
    if bolt is not None:
        k = coerce_value(bolt, int, "bolt")
        found = [t for t in found if t.bolt == k]
    return {"state": opened.status, "stage": view.info["id"],
            "units": {"N": "kN", "tau": "kN/m", "s": "m", "delta": "m", "u": "m"},
            "convention": "per bolt, tension positive; tau along the bolt from its head to its "
                          "tail (spec 014, D3, D6)",
            "bolts": [bolts.as_dict(t) for t in found],
            "extremes": {str(k): v for k, v in bolts.extremes(found).items()}}


@OPERATIONS.operation("joint_values", toolset="results")
def joint_values(ws, project_id: Optional[str] = None, stage: Optional[str] = None,
                 joint: Optional[int] = None, allow_invalid: bool = False) -> dict:
    """The joints in a stage (spec 015, D8): per joint, its pairs of nodes
    along it from its first vertex, each with its distance s (m), its place,
    sigma_n (kPa, COMPRESSION POSITIVE), tau (kPa, positive when its plus
    face, on its left, slides towards its end), the jumps d_n (m, positive
    when it opens) and d_s, the plastic slip, its state (elastic, slipping,
    open) and whether it is on its residual. ``joint``: one only (its
    index). What is not in the stage is not there. Per joint, the largest
    sigma_n and |tau| and how many pairs slip or are open."""
    handle, opened, r, views = _results_of(ws, project_id, allow_invalid)
    view = _view(r, views, stage, None, handle.project.model)
    found = joints.tables(r, view.stage)
    if joint is not None:
        k = coerce_value(joint, int, "joint")
        found = [t for t in found if t.joint == k]
    return {"state": opened.status, "stage": view.info["id"],
            "units": {"sigma_n": "kPa", "tau": "kPa", "s": "m", "d_n": "m", "d_s": "m"},
            "convention": "sigma_n compression positive; tau positive when the plus face (on "
                          "the left of the joint) slides towards its end; d_n positive opening",
            "joints": [joints.as_dict(t) for t in found],
            "extremes": {str(k): v for k, v in joints.extremes(found).items()}}


@OPERATIONS.operation("link_forces", toolset="results")
def link_forces(ws, project_id: Optional[str] = None, stage: Optional[str] = None,
                owner: Optional[int] = None, allow_invalid: bool = False) -> dict:
    """The axial links in a stage (spec 016, D6, D8): the geosynthetics (a
    liner or the liner of an interface), the tips of the piles and the static
    springs (N = k times the displacement along +x or +y since it was
    installed, in their strain; the ground gets -N: spec 042, D14), by their
    OWNER (the liners, the interfaces, the piles, then each kx and ky of the
    springs in the order of the conditions), each link
    along it: its ends, their distance along it (m), N (kN/m, TENSION
    POSITIVE, per metre out of the plane; a pile's tip in compression is
    negative, times the spacing per pile), the strain, its state (elastic,
    slack, at_limit) and whether it is on its residual. ``owner``: one only.
    Per owner, the largest and the smallest N, and how many are slack or at
    their limit."""
    handle, opened, r, views = _results_of(ws, project_id, allow_invalid)
    view = _view(r, views, stage, None, handle.project.model)
    table_ = links.rows(r, view.stage)
    if owner is not None:
        k = coerce_value(owner, int, "owner")
        table_ = [row for row in table_ if row.owner == k]
    return {"state": opened.status, "stage": view.info["id"],
            "units": {"N": "kN/m", "s": "m"}, "convention": "N tension positive, per metre",
            "rows": [links.as_dict(row) for row in table_],
            "extremes": {str(k): v for k, v in links.extremes(table_).items()}}


@OPERATIONS.operation("support_table", toolset="results")
def support_table(ws, kind: str, project_id: Optional[str] = None, stage: Optional[str] = None,
                  owner: Optional[int] = None, path: Optional[str] = None,
                  overwrite: bool = False, allow_invalid: bool = False) -> dict:
    """The table of the supports of a kind in a stage (spec 016, D12):
    ``kind`` liners, bolts, joints or links; the numbers the window draws,
    and the rows of the elements with no value in the stage with the cells
    empty and the reason (not installed, excavated). ``owner``: one only.
    With ``path``, written as CSV (another existing file is not replaced
    unless ``overwrite``)."""
    if kind not in supports.KINDS:
        raise unknown("kind of support", kind, list(supports.KINDS))
    handle, opened, r, views = _results_of(ws, project_id, allow_invalid)
    view = _view(r, views, stage, None, handle.project.model)
    rows = supports.table(r, kind, view.stage,
                          None if owner is None else coerce_value(owner, int, "owner"))
    out = {"state": opened.status, "stage": view.info["id"], "kind": kind,
           "columns": list(supports.COLUMNS[kind]), "units": supports.UNITS[kind],
           "convention": supports.CONVENTIONS[kind], "rows": rows}
    if path is not None:
        target = ws.resolve_path(path, for_write=True,
                                 overwrite=coerce_value(overwrite, bool, "overwrite"),
                                 suffix=".csv")
        from ... import __version__
        target.write_text(supports.to_csv(rows, kind, view.info["id"], __version__,
                                          r.header.model_fingerprint), encoding="utf-8")
        out["path"] = str(target)
    return out


@OPERATIONS.operation("support_evolution", toolset="results")
def support_evolution(ws, kind: str, owner: int, s: float, quantity: str,
                      project_id: Optional[str] = None, allow_invalid: bool = False) -> dict:
    """A quantity of a support followed stage by stage (spec 016, D12): at
    the point of support ``owner`` of ``kind`` (liners, bolts, joints,
    links) nearest to the distance ``s`` (m) along it; ``quantity``, a
    column of its table (support_table). A stage where it has no value
    gives none with its reason."""
    if kind not in supports.KINDS:
        raise unknown("kind of support", kind, list(supports.KINDS))
    handle, opened, r, _views = _results_of(ws, project_id, allow_invalid)
    try:
        rows = supports.evolution(r, kind, coerce_value(owner, int, "owner"),
                                  coerce_value(s, float, "s"), str(quantity))
    except ValueError as err:
        raise InvalidArgument(str(err)) from None
    return {"state": opened.status, "kind": kind, "owner": int(owner), "quantity": quantity,
            "stages": rows}
