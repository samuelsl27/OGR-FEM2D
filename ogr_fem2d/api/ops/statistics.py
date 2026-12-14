# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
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

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from typing import Optional

import numpy as np
from ogr_core.api import InvalidArgument, NotConfigured, unknown
from ogr_core.api.coerce import coerce_value

from ...model import edit as ed
from ...model import model as md
from ...model import ogr_file
from ...model import statistics as stx
from ...results import statistics as rs
from ..messages import say
from ..registry import OPERATIONS
from ..workspace import edit

_SETTINGS = {"active": bool, "method": str, "samples": int, "seed": int, "points": int}
_VARIABLE = {"distribution": str, "std_dev": float, "rel_min": float, "rel_max": float,
             "correlation": float}


def _settings(m: md.Model) -> dict:
    s = ogr_file.statistics_dict(m.statistics)
    n = stx.calculations(m)
    return {"settings": s, "calculations": n, "warning": n > stx.WARN_CALCULATIONS,
            "warn_above": stx.WARN_CALCULATIONS,
            "defaults": {"method": md.LATIN_HYPERCUBE, "samples": md.DEFAULT_SAMPLES,
                         "seed": md.DEFAULT_SEED, "points": md.DEFAULT_POINTS}}


def _variables(m: md.Model) -> list[dict]:
    return [dict({k: getattr(v, k) for k in ogr_file.VARIABLE_KEYS},
                 mean=stx.value_of(m, v.key), name=stx.variable_name(v))
            for v in m.statistics.variables]


@OPERATIONS.operation("statistics_configure", toolset="statistics", mutates=True)
def statistics_configure(ws, project_id: Optional[str] = None, active: Optional[bool] = None,
                         method: Optional[str] = None, samples: Optional[int] = None,
                         seed: Optional[int] = None, points: Optional[int] = None) -> dict:
    """Change the probabilistic analysis: active (true or false: done after
    the stages when computing), method ("point_estimate": Rosenblueth's
    two-point estimates, 2^n calculations; "monte_carlo"; "latin_hypercube",
    the default; "sensitivity": every variable alone from its minimum to its
    maximum), samples (of Monte Carlo and the Latin hypercube, 100 by
    default), seed (1 by default) and points (of the sensitivity, 11 by
    default). Without arguments it changes nothing and returns the
    settings, with how many calculations they make (the base not counted)
    and whether that is above the threshold of the warning."""
    given = {k: coerce_value(v, _SETTINGS[k], k) for k, v in (
        ("active", active), ("method", method), ("samples", samples), ("seed", seed),
        ("points", points)) if v is not None}
    if "method" in given and given["method"] not in md.STATISTIC_METHODS:
        raise unknown("method", given["method"], list(md.STATISTIC_METHODS))
    handle, m = edit(ws, project_id, say("fem.step.statistics_configure"),
                     lambda m: ed.set_statistics(m, **given))
    return dict(_settings(m), project_id=handle.id)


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
def statistics_query(ws, quantity: str, statistic: str, kind: str = "at",
                     project_id: Optional[str] = None, stage: Optional[str] = None,
                     x: Optional[float] = None, y: Optional[float] = None,
                     allow_invalid: bool = False) -> dict:
    """A statistic of the probabilistic analysis ("mean", "std", "cv" or
    "yield") of a quantity in a stage: at (x, y) (kind "at", interpolated
    from the nodes of its element as it is drawn, one row per material at a
    contact) or at every integration point (kind "points", the engine's
    values; not of a displacement)."""
    from ...results import quantities as qt
    from .results import _quantity, _results_of, _view
    quantity = _quantity(quantity)
    statistic = coerce_value(statistic, str, "statistic")
    if statistic not in rs.STATISTICS[1:]:
        raise unknown("statistic", statistic, list(rs.STATISTICS[1:]))
    kind = coerce_value(kind, str, "kind")
    if kind not in ("at", "points"):
        raise unknown("query kind", kind, ["at", "points"])
    handle, opened, r, views = _results_of(ws, project_id, allow_invalid)
    view = _view(r, views, stage, None, handle.project.model)
    q = qt.get(quantity)
    unit = "dimensionless" if statistic in (rs.CV, rs.YIELD) else q.unit
    out = {"state": opened.status, "quantity": quantity, "statistic": statistic,
           "stage": view.info["id"], "what": kind, "unit": unit, "convention": q.convention}
    try:
        if kind == "points":
            values = rs.points(r, view.stage, quantity, statistic)
            mesh = r.mesh()
            out["rows"] = [{"point": i, "x": float(px), "y": float(py),
                            "value": None if not np.isfinite(v) else float(v)}
                           for i, ((px, py), v) in enumerate(zip(mesh.points, values))]
            return out
        if x is None or y is None:
            raise InvalidArgument(say("fem.statistics.at_needs_xy"))
        xx, yy = coerce_value(x, float, "x"), coerce_value(y, float, "y")
        got = rs.at(r, view.stage, quantity, statistic, xx, yy)
    except ValueError as err:
        raise InvalidArgument(say("fem.field.refused", what=str(err))) from None
    if isinstance(got, str):
        out["rows"] = [{"x": xx, "y": yy, "value": None, "reason": got}]
    else:
        out["rows"] = [{"x": xx, "y": yy, "value": v, "element": e, "material": mt, "reason": ""}
                       for v, e, mt in got]
    return out
