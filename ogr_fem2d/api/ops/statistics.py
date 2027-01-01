# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The probabilistic analysis (spec 027, D19, D20): its settings, its random
variables and what its results say. The names are OGR Slip2D's
(``random_variable_set``, ``random_variable_delete``,
``random_variable_list``); the calculation is ``analysis_run`` (the samples
after the stages, D18).

* ``statistics_configure``: whether it is done, the method
  (``point_estimate``, ``monte_carlo``, ``latin_hypercube`` or
  ``sensitivity``), the samples, the seed and the points of the
  sensitivity; it answers with how many calculations it will do (the base
  not counted) and whether that is above the warning's threshold (D14);
* ``random_variable_set`` / ``_delete``: a variable of a material, of a
  joint property or of the field stress (``target`` and ``target_id``: a
  material's id, a joint property's, or "" for the constant field and the
  number of a stratum, from 1, for the gravitational one), its parameter
  and its scatter; its mean is the model's value (D4);
* ``random_variable_list``: the variables with their means, and every
  parameter the model offers (D3) with its value;
* ``statistics_get``: the summary of the results (``results.statistics``),
  with the threshold of the probability of failure (1 by default, a
  setting of the reading: it changes no calculation).

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Optional

import numpy as np
from ogr_core.api import InvalidArgument, NotConfigured, unknown
from ogr_core.api.coerce import coerce_value, points

from ...model import edit as ed
from ...model import model as md
from ...model import ogr_file
from ...model import statistics as stx
from ...results import statistics as rs
from ..messages import say
from ..registry import OPERATIONS
from ..workspace import edit

_SETTINGS = {"active": bool, "method": str, "samples": int, "seed": int, "points": int,
             "keep_samples": bool}
_VARIABLE = {"distribution": str, "std_dev": float, "rel_min": float, "rel_max": float,
             "correlation": float}


def _settings(m: md.Model) -> dict:
    s = ogr_file.statistics_dict(m.statistics)
    n = stx.calculations(m)
    return {"settings": s, "calculations": n, "warning": n > stx.WARN_CALCULATIONS,
            "warn_above": stx.WARN_CALCULATIONS,
            "defaults": {"method": md.LATIN_HYPERCUBE, "samples": md.DEFAULT_SAMPLES,
                         "seed": md.DEFAULT_SEED, "points": md.DEFAULT_POINTS}}


def _sizes(handle, m: md.Model) -> dict:
    """What keeping the samples would take on disk (D33): the size of the
    results with the means, when there are some, times the calculations."""
    from ...results import calculate as calc
    h5 = None if handle.path is None else calc.results_path(handle.path)
    base = h5.stat().st_size if h5 is not None and h5.exists() else None
    n = stx.calculations(m)
    return {"results_bytes": base,
            "kept_bytes": None if base is None or not m.statistics.keep_samples else base * n}


def _variables(m: md.Model) -> list[dict]:
    return [dict({k: getattr(v, k) for k in ogr_file.VARIABLE_KEYS},
                 mean=stx.value_of(m, v.key), name=stx.variable_name(v))
            for v in m.statistics.variables]


@OPERATIONS.operation("statistics_configure", toolset="statistics", mutates=True)
def statistics_configure(ws, project_id: Optional[str] = None, active: Optional[bool] = None,
                         method: Optional[str] = None, samples: Optional[int] = None,
                         seed: Optional[int] = None, points: Optional[int] = None,
                         keep_samples: Optional[bool] = None) -> dict:
    """Change the probabilistic analysis: active (true or false: done after
    the stages when computing), method ("point_estimate": Rosenblueth's
    two-point estimates, 2^n calculations; "monte_carlo"; "latin_hypercube",
    the default; "sensitivity": every variable alone from its minimum to its
    maximum), samples (of Monte Carlo and the Latin hypercube, 100 by
    default), seed (1 by default), points (of the sensitivity, 11 by
    default) and keep_samples (keep every sample's results, in
    <model>.samples, false by default). Without arguments it changes nothing
    and returns the settings, with how many calculations they make (the
    base not counted), whether that is above the threshold of the warning,
    and what keeping the samples would take (the size of the results with
    the means times the calculations, when there are results)."""
    given = {k: coerce_value(v, _SETTINGS[k], k) for k, v in (
        ("active", active), ("method", method), ("samples", samples), ("seed", seed),
        ("points", points), ("keep_samples", keep_samples)) if v is not None}
    if "method" in given and given["method"] not in md.STATISTIC_METHODS:
        raise unknown("method", given["method"], list(md.STATISTIC_METHODS))
    handle, m = edit(ws, project_id, say("fem.step.statistics_configure"),
                     lambda m: ed.set_statistics(m, **given))
    return dict(_settings(m), **_sizes(handle, m), project_id=handle.id)


def _key(target, target_id, parameter):
    t = coerce_value(target, str, "target")
    if t not in md.VARIABLE_TARGETS:
        raise unknown("target", t, list(md.VARIABLE_TARGETS))
    return t, coerce_value(target_id, str, "target_id"), coerce_value(parameter, str, "parameter")


@OPERATIONS.operation("random_variable_set", toolset="statistics", mutates=True)
def random_variable_set(ws, target: str, parameter: str, target_id: str = "",
                        project_id: Optional[str] = None, distribution: Optional[str] = None,
                        std_dev: Optional[float] = None, rel_min: Optional[float] = None,
                        rel_max: Optional[float] = None, correlated_with: Optional[str] = None,
                        correlation: Optional[float] = None, uncorrelated: bool = False) -> dict:
    """Add a random variable, or change the one of that object and
    parameter: target "material", "joint" (a joint property) or "field";
    target_id the material's or the joint property's id, or for the field
    "" (the constant one) or the number of a stratum from 1 (the
    gravitational one); parameter one of those random_variable_list offers.
    Its mean is the model's value. distribution (normal, uniform,
    triangular, beta, exponential, lognormal, gamma), std_dev, rel_min and
    rel_max (how far below and above the mean it may go: Monte Carlo and the
    Latin hypercube need them, and the sensitivity sweeps them),
    correlated_with (another parameter of the same object) and correlation
    (-1 to 1; Monte Carlo and the Latin hypercube); uncorrelated true takes
    the correlation away."""
    key = _key(target, target_id, parameter)
    given = {k: coerce_value(v, _VARIABLE[k], k) for k, v in (
        ("distribution", distribution), ("std_dev", std_dev), ("rel_min", rel_min),
        ("rel_max", rel_max), ("correlation", correlation)) if v is not None}
    if correlated_with is not None:
        given["correlated_with"] = coerce_value(correlated_with, str, "correlated_with")
    if coerce_value(uncorrelated, bool, "uncorrelated"):
        if "correlated_with" in given:
            raise InvalidArgument(say("fem.statistics.correlated_twice"))
        given.update(correlated_with=None, correlation=0.0)
    handle, m = edit(ws, project_id, say("fem.step.random_variable_set"),
                     lambda m: ed.set_random_variable(m, *key, **given))
    v = next(x for x in _variables(m) if (x["target"], x["target_id"], x["parameter"]) == key)
    return dict(_settings(m), project_id=handle.id, variable=v)


@OPERATIONS.operation("random_variable_delete", toolset="statistics", mutates=True)
def random_variable_delete(ws, target: str, parameter: str, target_id: str = "",
                           project_id: Optional[str] = None) -> dict:
    """Take a random variable away (a correlation with it goes too)."""
    key = _key(target, target_id, parameter)
    handle, m = edit(ws, project_id, say("fem.step.random_variable_delete"),
                     lambda m: ed.delete_random_variable(m, *key))
    return dict(_settings(m), project_id=handle.id, variables=_variables(m))


@OPERATIONS.operation("random_variable_list", toolset="statistics")
def random_variable_list(ws, project_id: Optional[str] = None) -> dict:
    """The random variables of the model, with their means (the model's
    values), and every parameter the model offers for one, with its value
    (of a material some region has, of a joint property something uses, of
    the field stress)."""
    handle = ws.get(project_id)
    with ws.reading(handle.id, "statistics") as held:
        m = held.model
        offered = [{"target": o.target, "target_id": o.target_id, "parameter": o.parameter,
                    "value": o.value,
                    "name": stx.variable_name(md.RandomVariable(*o.key)).replace(
                        "random variable ", "")} for o in stx.offered(m)]
        return dict(_settings(m), project_id=handle.id, variables=_variables(m),
                    offered=offered, problems=[{"where": w, "why": y}
                                               for w, y in stx.problems(m)])


@OPERATIONS.operation("statistics_get", toolset="statistics")
def statistics_get(ws, project_id: Optional[str] = None, threshold: float = 1.0,
                   allow_invalid: bool = False) -> dict:
    """What the probabilistic analysis of the results gives: its method and
    what it was computed with, the variables with their means, the samples
    by state (those that failed, with why), and, with a strength reduction,
    the factor of every sample, their mean and standard deviation, the
    probability of a factor below ``threshold`` (1 by default) by the normal
    of that mean and deviation and, with Monte Carlo and the Latin
    hypercube, as the fraction of the samples (each with its method), the
    reliability index and the histogram; with the sensitivity, the curves
    of every variable and where the factor crosses the threshold."""
    from .results import _results_of
    u = coerce_value(threshold, float, "threshold")
    handle, opened, r, _views = _results_of(ws, project_id, allow_invalid)
    try:
        out = rs.summary(r, u)
    except rs.NoStatistics as err:
        raise NotConfigured(say("fem.statistics.none", what=str(err)),
                            hint=say("fem.statistics.none.hint")) from None
    return dict(out, project_id=handle.id, state=opened.status)


@OPERATIONS.operation("statistics_query", toolset="statistics")
def statistics_query(ws, quantity: str, statistic: str = "mean", kind: str = "at",
                     project_id: Optional[str] = None, stage: Optional[str] = None,
                     x: Optional[float] = None, y: Optional[float] = None,
                     allow_invalid: bool = False, k: float = 0.0,
                     points_xy: Optional[list] = None, n: Optional[int] = None,
                     boundary: Optional[str] = None, distance: float = 0.0,
                     side: Optional[str] = None) -> dict:
    """A statistic of the probabilistic analysis ("mean", "std", "cv",
    "yield" or "condition", mu + k sigma) of a quantity in a stage: at (x,
    y) (kind "at", interpolated from the nodes of its element as it is drawn,
    one row per material at a contact) or at every integration point (kind
    "points", the engine's values; not of a displacement). Kinds "line"
    (points_xy, n points along it or its vertices) and "boundary" (its
    vertices or n per segment, at distance to a side): the curve of error,
    the mean and the standard deviation at every point (spec 027, D31; the
    statistic is not read)."""
    from ...results import quantities as qt
    from .results import _quantity, _results_of, _view
    quantity = _quantity(quantity)
    statistic = coerce_value(statistic, str, "statistic")
    if statistic not in rs.STATISTICS[1:]:
        raise unknown("statistic", statistic, list(rs.STATISTICS[1:]))
    kind = coerce_value(kind, str, "kind")
    if kind not in ("at", "points", "line", "boundary"):
        raise unknown("query kind", kind, ["at", "points", "line", "boundary"])
    kk = coerce_value(k, float, "k")
    handle, opened, r, views = _results_of(ws, project_id, allow_invalid)
    view = _view(r, views, stage, None, handle.project.model)
    q = qt.get(quantity)
    unit = "dimensionless" if statistic in (rs.CV, rs.YIELD) else q.unit
    out = {"state": opened.status, "quantity": quantity, "statistic": statistic,
           "stage": view.info["id"], "what": kind, "unit": unit, "convention": q.convention}
    try:
        if kind in ("line", "boundary"):
            from ...results import queries as rq
            if kind == "line":
                if points_xy is None:
                    raise InvalidArgument(say("fem.statistics.line_needs_points"))
                xy, dist = rq.spread(points(points_xy, "points_xy"),
                                     None if n is None else coerce_value(n, int, "n"))
            else:
                b_ = handle.project.model.boundary(coerce_value(boundary, str, "boundary"))
                if b_ is None:
                    raise unknown("boundary", boundary,
                                  [x.id for x in handle.project.model.boundaries])
                xy, dist = rq.boundary_points(b_, None if n is None else coerce_value(n, int, "n"),
                                              coerce_value(distance, float, "distance"), side)
            out["statistic"], out["unit"] = "mean and std", q.unit
            out["rows"] = rs.along(r, view.stage, quantity, xy, dist)
            return out
        if kind == "points":
            values = rs.points(r, view.stage, quantity, statistic, kk)
            mesh = r.mesh()
            out["rows"] = [{"point": i, "x": float(px), "y": float(py),
                            "value": None if not np.isfinite(v) else float(v)}
                           for i, ((px, py), v) in enumerate(zip(mesh.points, values))]
            return out
        if x is None or y is None:
            raise InvalidArgument(say("fem.statistics.at_needs_xy"))
        xx, yy = coerce_value(x, float, "x"), coerce_value(y, float, "y")
        got = rs.at(r, view.stage, quantity, statistic, xx, yy, kk)
    except ValueError as err:
        raise InvalidArgument(say("fem.field.refused", what=str(err))) from None
    if isinstance(got, str):
        out["rows"] = [{"x": xx, "y": yy, "value": None, "reason": got}]
    else:
        out["rows"] = [{"x": xx, "y": yy, "value": v, "element": e, "material": mt, "reason": ""}
                       for v, e, mt in got]
    return out



@OPERATIONS.operation("statistics_supports", toolset="statistics")
def statistics_supports(ws, project_id: Optional[str] = None, stage: Optional[str] = None,
                        allow_invalid: bool = False) -> dict:
    """The statistics of the supports in a stage (spec 027, D29): of every
    beam of a liner, the mean and the standard deviation of N, V and M at
    its two ends (N compression positive) and the probability that it
    yields; of every bar of a bolt, those of N (tension positive, per bolt)
    and the probability that it is at its limit; of every bolt, those of
    its N of the largest magnitude and of the share of its length at the
    limit (%); of every point of a joint (spec 040, D36), those of sigma_n
    (compression positive), tau, d_n and d_s, and the share of the samples
    in which it slips and in which it is open."""
    from .results import _results_of, _view
    handle, opened, r, views = _results_of(ws, project_id, allow_invalid)
    view = _view(r, views, stage, None, handle.project.model)
    try:
        got = rs.supports(r, view.stage)
    except rs.NoStatistics as err:
        raise NotConfigured(say("fem.statistics.none", what=str(err)),
                            hint=say("fem.statistics.none.hint")) from None
    return dict(got, state=opened.status, stage=view.info["id"])


@OPERATIONS.operation("statistics_table", toolset="statistics", mutates=False)
def statistics_table(ws, path: str, what: str = "samples", project_id: Optional[str] = None,
                     quantity: Optional[str] = None, stage: Optional[str] = None,
                     points_xy: Optional[list] = None, n: Optional[int] = None,
                     boundary: Optional[str] = None, distance: float = 0.0,
                     side: Optional[str] = None, overwrite: bool = False,
                     allow_invalid: bool = False) -> dict:
    """Write a CSV table of the probabilistic analysis (spec 027, D32), in
    UTF-8 with a point as the decimal mark, its header saying what it is
    (the method, the seed, the variables with their means, the model's
    fingerprint): what "samples" (a row per sample: the values of the
    variables, its state, its factor and why, and per stage the largest
    displacement and the fraction yielded) or "line" / "boundary" (the curve
    of error of ``quantity``: the mean, the standard deviation and the
    coefficient of variation at every point, as statistics_query), or
    "liners", "bolts" or "joints" (the statistics of the supports of a stage,
    as statistics_supports; spec 040, D36). Another
    existing file is not replaced unless ``overwrite``."""
    from ...results import table
    what = coerce_value(what, str, "what")
    if what not in ("samples", "line", "boundary", "liners", "bolts", "joints"):
        raise unknown("table", what, ["samples", "line", "boundary", "liners", "bolts",
                                      "joints"])
    target = ws.resolve_path(path, for_write=True,
                             overwrite=coerce_value(overwrite, bool, "overwrite"), suffix=".csv")
    from .results import _results_of
    handle, opened, r, _views = _results_of(ws, project_id, allow_invalid)
    m = handle.project.model
    if what == "samples":
        try:
            text = table.samples_csv(r, m.units)
        except rs.NoStatistics as err:
            raise NotConfigured(say("fem.statistics.none", what=str(err)),
                                hint=say("fem.statistics.none.hint")) from None
    elif what in ("liners", "bolts", "joints"):
        got = statistics_supports(ws, project_id, stage, allow_invalid)
        text = table.supports_csv(got, r, what)
    else:
        got = statistics_query(ws, quantity, kind=what, project_id=project_id, stage=stage,
                               points_xy=points_xy, n=n, boundary=boundary, distance=distance,
                               side=side, allow_invalid=allow_invalid)
        text = table.curve_csv(got, r, m.units, m.analysis)
    target.write_text(text, encoding="utf-8", newline="")
    return {"path": str(target), "what": what, "state": opened.status}
