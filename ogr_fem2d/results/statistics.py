# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The probabilistic analysis of a results file, read (spec 027, D7, D8, D10,
D11, D19): what ``/statistics`` holds, ready to be drawn, asked and said.

* ``field(results, stage, quantity, statistic, level)``: the triangles of
  ``drawing.field`` (the same subdivision of every active element) with the
  values of a statistic: the ``mean``, the standard deviation (``std``), the
  coefficient of variation (``cv``, std / |mean|, without a value where the
  mean is 0) or the probability of yielding of each element (``yield``, the
  same over the element). The statistic is interpolated over each element
  from its nodes with the element's shape functions: the mean drawn is the
  mean of the drawings (D7). ``value_range`` the range of its legend;
* ``at(results, stage, quantity, statistic, x, y)``: its value at a point,
  interpolated in the same way, one per material at a contact;
  ``points(results, stage, quantity, statistic)``: at every integration
  point, the values the engine gave (D7);
* ``hoop``: the mean and the deviation of sigma_theta about a centre at the
  integration points, from the mean tensor and its covariance (D7: a
  linear combination of the components);
* ``summary(results, threshold)``: what the analysis gives in words and
  numbers: its method and what it is computed with (the deviation, the
  seed, the points), its variables with their means, its samples counted
  by state and those that failed with why; with a strength reduction, the
  factors' mean and deviation, **the two probabilities of failure, each
  with its name** (D10), the reliability index and the histogram; with the
  sensitivity, every variable's curves and where the factor crosses the
  threshold (D11).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

import numpy as np
from ogr_core.statistics import SampleStatistics

from ..engine.reference import solver
from ..model import model as md
from ..model import statistics as stx
from . import drawing, locate, probabilistic as pr, quantities as qt
from .queries import View

BASE, MEAN, STD, CV, YIELD = "base", "mean", "std", "cv", "yield"
STATISTICS = (BASE, MEAN, STD, CV, YIELD)
#: the names of the probabilities of failure, said with them (D10)
PF_NORMAL = "normal distribution of the mean and the standard deviation of the factors"
PF_FRACTION = "fraction of the samples below the threshold"


class NoStatistics(ValueError):
    """A statistic asked that the results do not have."""


def _data(results):
    sd = results.statistics()
    if sd is None:
        raise NoStatistics("the results have no probabilistic analysis")
    return sd


def _given(results, stage: int):
    sd = _data(results)
    got = sd.stages.get(stage)
    if got is None or not got[1]:
        why = ("no sample reached it" if got is None else
               "the sensitivity has no statistics" if sd.attrs["deviation"] == stx.NO_DEVIATION
               else "a point of the point estimates is missing" if
               sd.attrs["deviation"] == stx.POPULATION else "it counts fewer than two samples")
        raise NoStatistics(f"stage {stage + 1} has no statistics: {why}")
    return sd, got


def _cv(mean, std):
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(mean != 0.0, std / np.abs(mean), np.nan)


def corner_values(results, stage: int, quantity: str, statistic: str) -> np.ndarray:
    """The statistic of ``quantity`` at the nodes of every element (E, n);
    of a displacement from its nodes; of ``yield``, the element's."""
    if statistic not in STATISTICS[1:]:
        raise ValueError(f"the statistic {statistic!r} is not one of {STATISTICS[1:]}")
    _given(results, stage)
    elements = results.mesh().elements
    if statistic == YIELD:
        try:
            per = results.statistic(stage, "yield/elements")
        except KeyError:
            raise NoStatistics("the results have no modes of the points") from None
        return np.repeat(per[:, None], elements.shape[1], axis=1)
    kind = qt.get(quantity).kind
    place = "nodes" if kind == qt.DISPLACEMENT else "corners"
    try:
        mean = results.statistic(stage, f"{place}/{quantity}/mean")
        std = results.statistic(stage, f"{place}/{quantity}/std")
    except KeyError:
        raise NoStatistics(f"{quantity!r} has no statistics in stage {stage + 1}") from None
    if place == "nodes":
        mean, std = mean[elements], std[elements]
    return {MEAN: mean, STD: std, CV: _cv(mean, std)}[statistic]


def field(results, stage: int, quantity: str, statistic: str,
          level: int = drawing.DEFAULT_LEVEL) -> drawing.Field:
    """The triangles of the statistic (the module's notes)."""
    view = View(results, stage)
    mesh = view.mesh
    elements = np.flatnonzero(view.active)
    conn = mesh.elements[elements]
    shape = solver.SHAPES[conn.shape[1]]
    bary, tris = (drawing.square_subdivision(level) if conn.shape[1] in (4, 8)
                  else drawing.subdivision(level))
    n = np.array([shape.shape_functions(*b) for b in bary])            # (S, nn)
    xy = np.einsum("sn,enk->esk", n, mesh.nodes[conn])
    at = corner_values(results, stage, quantity, statistic)[elements]  # (E, nn)
    values = np.einsum("sn,en->es", n, at).reshape(-1)
    s = len(bary)
    triangles = (tris[None, :, :] + s * np.arange(len(elements))[:, None, None]).reshape(-1, 3)
    per = len(tris)
    return drawing.Field(quantity, stage, level, False, xy.reshape(-1, 2), triangles,
                         np.asarray(values, dtype=float), np.repeat(elements, per),
                         np.repeat(mesh.element_material[elements], per))


def value_range(results, stage: int, quantity: str, statistic: str,
                mode: str = drawing.AUTO_STAGE, level: int = drawing.DEFAULT_LEVEL,
                low=None, high=None, drawn: drawing.Field | None = None) -> tuple[float, float]:
    """The range of the legend of a statistic (``drawing.value_range``'s
    modes): of this stage, of every stage that has statistics, or given."""
    if mode == drawing.CUSTOM:
        if low is None or high is None or not low < high:
            raise ValueError(f"a custom range needs low < high (got {low!r}, {high!r})")
        return float(low), float(high)
    if mode not in drawing.RANGE_MODES:
        raise ValueError(f"mode {mode!r} is not one of {drawing.RANGE_MODES}")
    stages = [stage] if mode == drawing.AUTO_STAGE else sorted(
        k for k, g in _data(results).stages.items() if g[1])
    found = []
    for k in stages:
        f = drawn if (drawn is not None and k == stage) else field(results, k, quantity,
                                                                   statistic, level)
        ok = f.values[np.isfinite(f.values)]
        if len(ok):
            found.append((float(ok.min()), float(ok.max())))
    if not found:
        raise ValueError(f"{quantity!r} has no value of its {statistic} to draw")
    return min(a for a, _ in found), max(b for _, b in found)


def at(results, stage: int, quantity: str, statistic: str, x: float, y: float):
    """[(value, element, material)] of the statistic at (x, y), one per
    material; or the locator's reason when the point is in no active
    element."""
    view = View(results, stage)
    values = corner_values(results, stage, quantity, statistic)
    status, hits = view.locator.find(x, y, view.active)
    if status != locate.IN:
        return status
    out, seen = [], set()
    for e, lc in hits:
        mat = int(view.mesh.element_material[e])
        if mat in seen:
            continue
        seen.add(mat)
        n = np.asarray(view.shape.shape_functions(*lc))
        out.append((float(n @ values[e]), int(e), mat))
        if qt.get(quantity).kind == qt.DISPLACEMENT:
            break
    return out


def points(results, stage: int, quantity: str, statistic: str) -> np.ndarray:
    """The statistic of ``quantity`` at every integration point (P,), the
    engine's value (not a displacement: those are at the nodes)."""
    _given(results, stage)
    if statistic == YIELD:
        return results.statistic(stage, "yield/points")
    if qt.get(quantity).kind == qt.DISPLACEMENT:
        raise ValueError(f"{quantity!r} is a displacement: it is at the nodes")
    try:
        mean = results.statistic(stage, f"points/{quantity}/mean")
        std = results.statistic(stage, f"points/{quantity}/std")
    except KeyError:
        raise NoStatistics(f"{quantity!r} has no statistics in stage {stage + 1}") from None
    return {MEAN: mean, STD: std, CV: _cv(mean, std)}[statistic]


def hoop(results, stage: int, centre=(0.0, 0.0), kind: str = qt.STRESS):
    """(mean, standard deviation) of sigma_theta about ``centre`` at every
    integration point (the user's convention), from the mean tensor and its
    covariance: n = (sin^2, cos^2, 0, -2 sin cos) on (xx, yy, zz, xy)."""
    _given(results, stage)
    mean = results.statistic(stage, f"tensors/{kind}/mean")
    cov = results.statistic(stage, f"tensors/{kind}/cov")
    p = results.mesh().points - np.asarray(centre, dtype=float)
    t = np.arctan2(p[:, 1], p[:, 0])
    s, c = np.sin(t), np.cos(t)
    nv = np.stack([s * s, c * c, np.zeros_like(s), -2.0 * s * c], axis=1)
    mu = np.einsum("pi,pi->p", nv, mean)
    var = np.einsum("pi,pij,pj->p", nv, cov, nv)
    return mu, np.sqrt(np.maximum(var, 0.0))


# ---------------------------------------------------------------- summary
def _variable_text(v: dict) -> str:
    rv = md.RandomVariable(v["target"], v["target_id"], v["parameter"])
    return stx.variable_name(rv).replace("random variable ", "")


def summary(results, threshold: float = 1.0, bins: int = 20) -> dict:
    """What the analysis of the file gives (the module's notes), as JSON
    values (None where there is no number)."""
    sd = _data(results)
    a, rows = sd.attrs, sd.rows
    num = lambda v: None if v is None or not math.isfinite(float(v)) else float(v)
    n = len(rows["status"])
    counts = {s: rows["status"].count(s) for s in (pr.COMPLETE, pr.INCOMPLETE, pr.INVALID)}
    failed = [{"sample": i + 1, "status": rows["status"][i], "reason": rows["reason"][i],
               "values": [float(x) for x in rows["values"][i]]}
              for i in range(n) if rows["status"][i] != pr.COMPLETE]
    out = {"method": a["method"], "deviation": a["deviation"], "planned": int(a["samples"]),
           "computed": n, "seed": None if a["seed"] < 0 else int(a["seed"]),
           "points": None if a["points"] < 0 else int(a["points"]),
           "status": a["status"], "reason": a["reason"], "workers": int(a["workers"]),
           "variables": [dict(v, name=_variable_text(v)) for v in a["variables"]],
           "counts": counts, "failed": failed, "threshold": float(threshold),
           "stages": {str(k + 1): {"n": g[0], "statistics": g[1]}
                      for k, g in sorted(sd.stages.items())}}
    factors = [num(f) for f in rows["factor"]]
    reasons = list(rows["factor_reason"])
    has_ssr = any(f is not None for f in factors) or any(reasons)
    if has_ssr:
        got = [f for f in factors if f is not None]
        mean = std = None
        if got and a["method"] != md.SENSITIVITY:
            values = np.asarray(got)
            mean = float(values.mean())
            if a["deviation"] == stx.POPULATION:
                # Rosenblueth's weights (Eq. 1; D27): defined only with every point
                w = np.asarray([x for x, f in zip(rows["weight"], factors) if f is not None])
                whole = abs(float(w.sum()) - 2.0 ** len(a["variables"])) < 1e-9
                if whole:
                    mean, sd = stx.point_moments(values, w)
                    mean, std = float(mean), float(sd)
                else:
                    mean = None
            elif len(got) > 1:
                std = float(values.std(ddof=1))
        ssr = {"factors": factors, "reasons": reasons, "with_factor": len(got),
               "none_converged": reasons.count(pr.NONE_CONVERGED), "mean": mean, "std": std}
        if a["method"] != md.SENSITIVITY:
            ssr["pf_normal"] = {"value": pr.pf_normal(mean, std, threshold), "method": PF_NORMAL}
            ssr["pf_fraction"] = ({"value": pr.pf_fraction(factors, reasons, threshold),
                                   "method": PF_FRACTION}
                                  if a["method"] in (md.MONTE_CARLO, md.LATIN_HYPERCUBE) else None)
            ssr["reliability_index"] = (None if mean is None or not std else
                                        (mean - threshold) / std)
            ssr["histogram"] = [[float(c), int(k)] for c, k in
                                SampleStatistics(got).histogram(bins)]
        out["ssr"] = ssr
    out["samples"] = [{"sample": i + 1, "status": rows["status"][i],
                       "values": [float(x) for x in rows["values"][i]],
                       "factor": factors[i], "factor_reason": reasons[i],
                       "largest": [num(x) for x in rows["largest"][i]],
                       "yielded": [num(x) for x in rows["yielded"][i]],
                       "seconds": float(rows["seconds"][i])} for i in range(n)]
    if a["method"] == md.SENSITIVITY:
        per = int(a["points"])
        curves = []
        for k, v in enumerate(a["variables"]):
            idx = [i for i in range(n) if i // per == k]
            xs = [float(rows["values"][i][k]) for i in idx]
            fs = [factors[i] for i in idx]
            curves.append({"variable": _variable_text(v), "x": xs, "factor": fs,
                           "largest": [[num(x) for x in rows["largest"][i]] for i in idx],
                           "crossings": pr.crossings(xs, fs, threshold) if has_ssr else []})
        out["sensitivity"] = curves
    return out
