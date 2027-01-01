# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
A query as a table (spec 005, RF-14; D15).

CSV in UTF-8, a point as the decimal mark, every number written so that it
reads back the same (Python's repr). First, comment lines (``#``) that
declare what the table is: the program, the quantity and its name, the unit,
the convention, the stage, the method, the kind of query and the model's
fingerprint. Then the fixed columns, identifiers and not translated text,
so that a script that reads them does not break with the language
(the first five are those of the reference's query tables):

    query_id, point, x, y, distance, value, element, material, source

``value`` is empty where there is none, and ``source`` then says why
(``excavated``, ``outside``, ``removed``). Lengths and values are in the
units of the system the model shows (``ogr_core.units``, its ``to_user``):
the results keep m, kN and kPa (D15). A history (``queries.History``) is a
table with a row per stage: ``point`` is the stage's index.

Author: Samuel Sáez López
"""
from __future__ import annotations

import csv
import io

from ogr_core.units import Quantity as Q
from ogr_core.units.unit_system import get_system

import ogr_fem2d
from . import quantities as qt
from .queries import History, Query, Row

COLUMNS = ("query_id", "point", "x", "y", "distance", "value", "element", "material", "source")
_UNITS = {qt.PRESSURE: Q.PRESSURE, qt.LENGTH: Q.LENGTH}


def _number(v) -> str:
    return "" if v is None else repr(float(v))


def to_csv(query: Query | History, units: str = "metric_kpa", analysis: str = "plane_strain",
           fingerprint: str = "", query_id: int = 1) -> str:
    from . import thermal
    system = get_system(units)
    if system.id != units:
        raise ValueError(f"unknown unit system {units!r}")
    q = qt.get(query.quantity)
    unit = _UNITS.get(q.unit)
    label = (system.label_for(unit) if unit else "degrees" if q.unit == qt.ANGLE
             else {qt.SPEED: "m/s", qt.RATE: "m/s2", "flux": "m/s",
                   **thermal.UNITS}.get(q.unit, "-"))
    length = system.label_for(Q.LENGTH)

    def value(v):
        return None if v is None else (system.to_user(v, unit) if unit else v)

    def coord(v):
        return None if v is None else system.to_user(v, Q.LENGTH)

    if isinstance(query, History):
        rows = [Row(s.stage, query.x, query.y, None, r.value, r.element, r.material,
                    r.source, r.reason) for s in query.stages for r in s.rows]
        head = [f"history at ({query.x!r}, {query.y!r}): a row per stage, its index in 'point'",
                "stages: " + ", ".join(f"{s.stage}={s.stage_id}" + ("" if s.solved else " (not solved)")
                                       for s in query.stages)]
        method = "as each stage's query"
    else:
        rows = list(query.rows)
        head = [f"query: {query.what}", f"stage: {query.stage} (id {query.stage_id})"]
        if query.settings:
            head.append("settings: " + "; ".join(f"{k} = {v}" for k, v in query.settings))
        method = query.method
    out = io.StringIO()
    lines = [f"OGR FEM2D {ogr_fem2d.__version__}",
             f"quantity: {q.id} ({q.name(analysis)})",
             f"unit: {label}; coordinates and distance: {length}",
             f"convention: {q.convention}", *head, f"method: {method}",
             f"model_fingerprint: {fingerprint}"]
    for line in lines:
        out.write(f"# {line}\n")
    w = csv.writer(out, lineterminator="\n")
    w.writerow(COLUMNS)
    for r in rows:
        w.writerow([query_id, r.point, _number(coord(r.x)), _number(coord(r.y)),
                    _number(coord(r.distance)), _number(value(r.value)),
                    "" if r.element is None else r.element,
                    "" if r.material is None else r.material,
                    r.source if r.value is not None else r.reason])
    return out.getvalue()


def write(path, query: Query | History, **kwargs) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(to_csv(query, **kwargs))


# ------------------------------------- the probabilistic analysis (spec 027)
#: the columns of the table of the samples and of a curve of error (D32)
SAMPLE_COLUMNS = ("sample", "weight", "status", "factor", "factor_reason")
CURVE_COLUMNS = ("point", "x", "y", "distance", "mean", "std", "cv", "material", "reason")


def _statistics_head(r) -> list[str]:
    sd = r.statistics()
    if sd is None:
        from .statistics import NoStatistics
        raise NoStatistics("the results have no probabilistic analysis")
    a = sd.attrs
    out = [f"OGR FEM2D {ogr_fem2d.__version__}", f"probabilistic analysis: {a['method']}",
           f"samples: {len(sd.rows['status'])} of {a['samples']}; standard deviation: "
           f"{a['deviation']}",
           f"seed: {a['seed'] if a['seed'] >= 0 else '-'}"]
    for v in a["variables"]:
        out.append(f"variable: {v['target']} {v['target_id'] or '-'} {v['parameter']}, mean "
                   f"{v['mean']!r}, {v['distribution']}, std {v['std_dev']!r}, from "
                   f"-{v['rel_min']!r} to +{v['rel_max']!r}"
                   + (f", correlated with {v['correlated_with']} ({v['correlation']!r})"
                      if v.get("correlated_with") else ""))
    out.append(f"model_fingerprint: {r.header.model_fingerprint}")
    return out


def samples_csv(r, units: str = "metric_kpa") -> str:
    """The table of the samples (spec 027, D32): a row per sample computed,
    the values of its variables (as the model keeps them), its weight, its
    state, its factor and why, and per stage the largest displacement (in
    the units shown) and the fraction of the points that yielded."""
    system = get_system(units)
    sd = r.statistics()
    head = _statistics_head(r)
    rows = sd.rows
    names = [f"{v['target']}:{v['target_id']}:{v['parameter']}" for v in sd.attrs["variables"]]
    n_st = rows["largest"].shape[1] if len(rows["largest"]) else r.n_stages
    out = io.StringIO()
    for line in head + [f"largest displacement in {system.label_for(Q.LENGTH)}"]:
        out.write(f"# {line}\n")
    w = csv.writer(out, lineterminator="\n")
    w.writerow(list(SAMPLE_COLUMNS[:1]) + names + list(SAMPLE_COLUMNS[1:])
               + [f"largest_{k + 1}" for k in range(n_st)]
               + [f"yielded_{k + 1}" for k in range(n_st)])
    for i, status in enumerate(rows["status"]):
        f = float(rows["factor"][i])
        w.writerow([i + 1] + [_number(x) for x in rows["values"][i]]
                   + [_number(rows["weight"][i]), status,
                      "" if f != f else _number(f), rows["factor_reason"][i]]
                   + ["" if x != x else _number(system.to_user(float(x), Q.LENGTH))
                      for x in rows["largest"][i]]
                   + ["" if x != x else _number(x) for x in rows["yielded"][i]])
    return out.getvalue()


def curve_csv(got: dict, r, units: str = "metric_kpa", analysis: str = "plane_strain") -> str:
    """A curve of error (``statistics_query`` of kind line or boundary) as a
    table: the mean, the standard deviation and the coefficient of
    variation at every point, in the units shown."""
    system = get_system(units)
    q = qt.get(got["quantity"])
    unit = _UNITS.get(q.unit)
    label = system.label_for(unit) if unit else ("degrees" if q.unit == qt.ANGLE else "-")

    def value(v):
        return None if v is None else (system.to_user(v, unit) if unit else v)

    def coord(v):
        return None if v is None else system.to_user(v, Q.LENGTH)

    out = io.StringIO()
    for line in _statistics_head(r) + [f"quantity: {q.id} ({q.name(analysis)})",
                                       f"unit: {label}; coordinates and distance: "
                                       f"{system.label_for(Q.LENGTH)}",
                                       f"convention: {q.convention}",
                                       f"curve of error: {got['what']}, stage {got['stage']}"]:
        out.write(f"# {line}\n")
    w = csv.writer(out, lineterminator="\n")
    w.writerow(CURVE_COLUMNS)
    for row in got["rows"]:
        mu, sd = row["mean"], row["std"]
        cv = None if mu is None or sd is None or mu == 0 else abs(sd / mu)
        w.writerow([row["point"], _number(coord(row["x"])), _number(coord(row["y"])),
                    _number(coord(row["distance"])), _number(value(mu)), _number(value(sd)),
                    _number(cv), "" if row["material"] is None else row["material"],
                    row["reason"]])
    return out.getvalue()


def supports_csv(got: dict, r, kind: str) -> str:
    """The statistics of the supports of a stage (``statistics.supports``;
    spec 040, D36): a row per beam, bolt or point of a joint, as they are
    kept (kN, kPa, m)."""
    rows = got[kind]
    out = io.StringIO()
    for line in _statistics_head(r) + [f"stage: {got['stage']}",
                                       "units: forces kN (a liner's, per metre), moments kN m, "
                                       "stresses kPa, distances m"]:
        out.write(f"# {line}\n")
    w = csv.writer(out, lineterminator="\n")
    if rows:
        w.writerow(list(rows[0]))
        for row in rows:
            w.writerow([repr(v) if isinstance(v, float) else v for v in row.values()])
    return out.getvalue()
