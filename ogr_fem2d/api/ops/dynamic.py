# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The dynamic analysis (spec 028, T12): its stages, its settings, its
functions of time, its loads, its boundaries and its history points; the
natural frequencies; and the histories of the results, with their response
spectrum. The calculation is ``analysis_run``, as any other.

The order of the work: ``dynamic_settings`` with the step of time,
``stage_dynamic`` with the time of the end of each dynamic stage,
``time_function_set`` (or ``time_function_import``, a record), then
``dynamic_load_set``, ``dynamic_boundary_set`` and ``history_point_add``.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Optional

from ogr_core.api import InvalidArgument, NotConfigured, unknown
from ogr_core.api.coerce import coerce_value, point

from ...engine.model import InputError
from ...model import dynamic as mdy
from ...model import edit as ed
from ...model import model as md
from ...model import ogr_file, stages
from ..messages import say
from ..registry import OPERATIONS
from ..workspace import edit
from .model import _opt, _stage_id, _where

_SETTINGS = {"time_step": float, "beta": float, "gamma": float, "damping": str, "alpha": float,
             "beta_k": float, "f1": float, "f2": float, "ratio": float, "lumped": bool,
             "gravity": float, "vx0": float, "vy0": float}


def _summary(m: md.Model) -> dict:
    d = ogr_file.dynamics_dict(m)
    alpha, beta = mdy.rayleigh(m.dynamics)
    step = m.dynamics.time_step
    rows = []
    try:
        times = mdy.stage_times(m)
    except TypeError:                                   # a dynamic stage without its time yet
        times = (None,) * len(m.stages)
    for s, t in zip(m.stages, times):
        if t is not None and t[1] > 0.0:
            n = mdy.steps_of(t[1], step) if step else None
            rows.append({"stage": s.id, "start": t[0], "end": t[0] + t[1], "steps": n,
                         "step": t[1] / n if n else None})
    return {"settings": {k: d[k] for k in _SETTINGS}, "rayleigh": {"alpha": alpha, "beta": beta},
            "stages": rows, "waves": mdy.wave_check(m),
            "problems": [f"{w}: {y}" for w, y in mdy.problems(m)]}


@OPERATIONS.operation("dynamic_settings", toolset="dynamic", mutates=True)
def dynamic_settings(ws, project_id: Optional[str] = None, time_step: Optional[float] = None,
                     beta: Optional[float] = None, gamma: Optional[float] = None,
                     damping: Optional[str] = None, alpha: Optional[float] = None,
                     beta_k: Optional[float] = None, f1: Optional[float] = None,
                     f2: Optional[float] = None, ratio: Optional[float] = None,
                     lumped: Optional[bool] = None, gravity: Optional[float] = None,
                     vx0: Optional[float] = None, vy0: Optional[float] = None) -> dict:
    """Change the dynamic analysis: time_step (s; no default, the dynamic
    stages need it), Newmark's gamma and beta (1/2 and 1/4; stable with 2
    beta >= gamma >= 1/2; gamma over 1/2 damps the high frequencies), the
    damping of Rayleigh C = alpha M + beta K (damping "coefficients": alpha,
    1/s, and beta_k, s; "frequencies": the ratio at f1 and f2, Hz), lumped
    (the mass at the nodes; false, the consistent one), gravity (m/s2, what
    turns the unit weight into mass, 9.81) and vx0 and vy0 (m/s, the
    velocity everything starts with). Without arguments it changes nothing
    and returns the settings, the coefficients, the dynamic stages with
    their steps and the elements and the steps in the shortest wave of the
    harmonic functions."""
    args = dict(time_step=time_step, beta=beta, gamma=gamma, damping=damping, alpha=alpha,
                beta_k=beta_k, f1=f1, f2=f2, ratio=ratio, lumped=lumped, gravity=gravity,
                vx0=vx0, vy0=vy0)
    given = {k: coerce_value(v, _SETTINGS[k], k) for k, v in args.items() if v is not None}
    if "damping" in given and given["damping"] not in md.DAMPINGS:
        raise unknown("damping", given["damping"], list(md.DAMPINGS))
    handle, m = edit(ws, project_id, say("fem.step.dynamic_settings"),
                     lambda m: ed.set_dynamics(m, **given))
    return dict(_summary(m), project_id=handle.id)


@OPERATIONS.operation("stage_dynamic", toolset="dynamic", mutates=True)
def stage_dynamic(ws, stage: str, dynamic: bool = True, time: Optional[float] = None,
                  project_id: Optional[str] = None) -> dict:
    """Make a stage dynamic, or static: a dynamic one lasts from the time of
    the dynamic stage before (0 for the first) to ``time`` (s), and the
    functions of time follow that clock. What it changes against the stage
    before acts at once; a support it lets go leaves its reaction. A static
    stage cannot follow a dynamic one."""
    on = coerce_value(dynamic, bool, "dynamic")
    at = _opt(time, float, "time")
    handle, m = edit(ws, project_id, say("fem.step.stage_dynamic"),
                     lambda m: stages.set_stage_dynamic(m, _stage_id(m, stage), on, at))
    return dict(_summary(m), project_id=handle.id)


# ------------------------------------------------------------ the functions of time
@OPERATIONS.operation("time_function_set", toolset="dynamic", mutates=True)
def time_function_set(ws, function: Optional[str] = None, project_id: Optional[str] = None,
                      name: Optional[str] = None, kind: Optional[str] = None,
                      points: Optional[list] = None, amplitude: Optional[float] = None,
                      frequency: Optional[float] = None, phase: Optional[float] = None,
                      delay: Optional[float] = None, cycles: Optional[float] = None) -> dict:
    """Add a function of time (without ``function``, or with a new id), or
    change the one with that id. Kind "table": points [[t, value], ...],
    straight between them, the first at t = 0; after the last, a force and a
    displacement keep their value, a velocity and an acceleration are
    nought. Kind "harmonic": amplitude sin(2 pi frequency (t - delay) +
    phase), frequency in Hz, phase in degrees, nought before the delay (s),
    for ``cycles`` cycles (0, without end; 0.5, a pulse). The load that
    follows it multiplies it by its components."""
    from ogr_core.api.coerce import points as pairs      # the argument has their name
    values: dict = {}
    for k, v, hint in (("name", name, str), ("kind", kind, str), ("amplitude", amplitude, float),
                       ("frequency", frequency, float), ("phase", phase, float),
                       ("delay", delay, float), ("cycles", cycles, float)):
        if v is not None:
            values[k] = coerce_value(v, hint, k)
    if "kind" in values and values["kind"] not in md.TIME_FUNCTIONS:
        raise unknown("time function kind", values["kind"], list(md.TIME_FUNCTIONS))
    if points is not None:
        values["points"] = tuple(pairs(points, "points"))
    out: dict = {}

    def change(m):
        out["function"] = ed.next_function_id(m) if function is None else coerce_value(
            function, str, "function")
        return ed.set_time_function(m, out["function"], **values)
    handle, m = edit(ws, project_id, say("fem.step.time_function_set"), change)
    return {"project_id": handle.id, "function": out["function"],
            "values": next(f for f in ogr_file.dynamics_dict(m)["functions"]
                           if f["id"] == out["function"])}


@OPERATIONS.operation("time_function_import", toolset="dynamic", mutates=True)
def time_function_import(ws, path: str, quantity: str = "acceleration", unit: str = "g",
                         dt: Optional[float] = None, function: Optional[str] = None,
                         name: Optional[str] = None, project_id: Optional[str] = None) -> dict:
    """Read a record into a function of time of kind "table": a text file
    with pairs of time (s) and value, or with one value per line every ``dt``
    seconds; what is not a number is skipped. ``quantity`` and ``unit``:
    "acceleration" in "g", "m/s2" or "cm/s2"; "velocity" in "m/s" or "cm/s";
    "displacement" in "m", "cm" or "mm"; it is kept in m and s. The answer
    says what is irregular in it: an interval that changes, a start that is
    not nought, a velocity left at its end."""
    file = ws.resolve_path(path)
    q = coerce_value(quantity, str, "quantity")
    if q not in mdy.RECORD_UNITS:
        raise unknown("quantity", q, list(mdy.RECORD_UNITS))
    u = coerce_value(unit, str, "unit")
    if u not in mdy.RECORD_UNITS[q]:
        raise unknown("unit", u, list(mdy.RECORD_UNITS[q]))
    step = _opt(dt, float, "dt")
    try:
        pts, notes = mdy.read_record(file.read_text(encoding="utf-8", errors="replace"), q, u,
                                     step)
    except ValueError as err:
        raise InvalidArgument(say("fem.dynamic.record", name=file.name, what=str(err))) from None
    out: dict = {}

    def change(m):
        out["function"] = ed.next_function_id(m) if function is None else coerce_value(
            function, str, "function")
        return ed.set_time_function(m, out["function"], kind=md.FUNCTION_TABLE, points=pts,
                                    name=file.stem if name is None else coerce_value(
                                        name, str, "name"))
    handle, _m = edit(ws, project_id, say("fem.step.time_function_import"), change)
    return {"project_id": handle.id, "function": out["function"], "samples": len(pts),
            "duration": pts[-1][0], "largest": max(abs(v) for _t, v in pts), "notes": notes}


@OPERATIONS.operation("time_function_delete", toolset="dynamic", mutates=True)
def time_function_delete(ws, function: str, project_id: Optional[str] = None) -> dict:
    """Delete a function of time; refused while a dynamic load follows it."""
    f = coerce_value(function, str, "function")
    handle, _m = edit(ws, project_id, say("fem.step.time_function_delete"),
                      lambda m: ed.delete_time_function(m, f))
    return {"project_id": handle.id, "deleted": f}


# ------------------------------------------------------- the loads and the boundaries
def _active(m: md.Model, active_stages, old):
    """One flag per stage of the stages named (None: as they were, or
    every one)."""
    if active_stages is None:
        return old if old is not None else md.every_stage(m)
    ids = [s.id for s in m.stages]
    chosen = [coerce_value(x, str, "active_stages") for x in active_stages]
    for x in chosen:
        if x not in ids:
            raise unknown("stage", x, ids)
    return tuple(i in chosen for i in ids)


@OPERATIONS.operation("dynamic_load_set", toolset="dynamic", mutates=True)
def dynamic_load_set(ws, kind: str, function: str, project_id: Optional[str] = None,
                     boundary: Optional[str] = None, start: Optional[list] = None,
                     end: Optional[list] = None, vertex: Optional[list] = None,
                     x: Optional[float] = None, y: Optional[float] = None, normal: float = 0.0,
                     outcrop: bool = True, active_stages: Optional[list] = None, name: str = "",
                     load: Optional[int] = None) -> dict:
    """A load of the dynamic stages that follows a function of time, on a
    stretch of a boundary or at a vertex: "force" (at a vertex, kN per
    metre, by x and y), "traction" (on a stretch, kPa, by x, y and normal,
    positive into the ground), "displacement" (m), "velocity" (m/s) or
    "acceleration" (m/s2) imposed (by x and y; a component not given is not
    imposed; it takes the place of its restraint), "wave_velocity" or
    "wave_acceleration", a wave that comes in through an absorbing boundary:
    ``outcrop`` true, its function is the motion of an outcrop of that
    medium; false, the wave that goes up, half of it. ``active_stages``: the
    ids of the stages where it acts (every one; a static one ignores it).
    With ``load`` (its index), that one is changed instead."""
    if kind not in md.DYNAMIC_LOADS:
        raise unknown("dynamic load kind", kind, list(md.DYNAMIC_LOADS))
    span, v = _where(boundary, start, end, vertex)
    values = dict(span=span, vertex=v, x=_opt(x, float, "x"), y=_opt(y, float, "y"),
                  normal=coerce_value(normal, float, "normal"),
                  outcrop=coerce_value(outcrop, bool, "outcrop"), name=name)
    f = coerce_value(function, str, "function")
    out: dict = {}

    def change(m):
        if load is None:
            out["load"] = len(m.dynamics.loads)
            return ed.add_dynamic_load(m, kind, f, active=_active(m, active_stages, None),
                                       **values)
        k = out["load"] = coerce_value(load, int, "load")
        old = m.dynamics.loads[k].active if 0 <= k < len(m.dynamics.loads) else None
        return ed.set_dynamic_load(m, k, kind=kind, function=f,
                                   active=_active(m, active_stages, old), **values)
    handle, m = edit(ws, project_id, say("fem.step.dynamic_load_set"), change)
    return dict(_summary(m), project_id=handle.id, load=out["load"])


@OPERATIONS.operation("dynamic_load_delete", toolset="dynamic", mutates=True)
def dynamic_load_delete(ws, load: int, project_id: Optional[str] = None) -> dict:
    """Delete a dynamic load, by its index."""
    k = coerce_value(load, int, "load")
    handle, _m = edit(ws, project_id, say("fem.step.dynamic_load_delete"),
                      lambda m: ed.delete_dynamic_load(m, k))
    return {"project_id": handle.id, "deleted": k}


@OPERATIONS.operation("dynamic_boundary_set", toolset="dynamic", mutates=True)
def dynamic_boundary_set(ws, kind: str, project_id: Optional[str] = None,
                         boundary: Optional[str] = None, start: Optional[list] = None,
                         end: Optional[list] = None, vertex: Optional[list] = None,
                         medium_cl: Optional[float] = None, medium_ct: Optional[float] = None,
                         medium_weight: Optional[float] = None, kx: float = 0.0, ky: float = 0.0,
                         cx: float = 0.0, cy: float = 0.0, mass: float = 0.0,
                         active_stages: Optional[list] = None, name: str = "",
                         dynamic_boundary: Optional[int] = None) -> dict:
    """A boundary of the dynamic stages. On a stretch of a boundary, where
    it takes the place of the restraints: "absorbing" (lets the waves out,
    exactly at a normal incidence, into ground like the one beside it, or
    into a medium of its own: medium_cl and medium_ct, the velocities of its
    P and S waves in m/s, and medium_weight, kN/m3), "free_field" (a
    vertical lateral with the same ground going on beyond it, elastic) or
    "tied" (two vertical laterals whose nodes, at the same elevations, move
    as one). At a vertex, "node": springs kx and ky (kN/m per metre),
    dampers cx and cy (kN s/m per metre) and a mass (t per metre). With
    ``dynamic_boundary`` (its index), that one is changed instead."""
    if kind not in md.DYNAMIC_BOUNDARIES:
        raise unknown("dynamic boundary kind", kind, list(md.DYNAMIC_BOUNDARIES))
    span, v = _where(boundary, start, end, vertex)
    values = dict(span=span, vertex=v, name=name)
    for k, x in (("medium_cl", medium_cl), ("medium_ct", medium_ct),
                 ("medium_weight", medium_weight), ("kx", kx), ("ky", ky), ("cx", cx),
                 ("cy", cy), ("mass", mass)):
        values[k] = _opt(x, float, k)
    out: dict = {}

    def change(m):
        if dynamic_boundary is None:
            out["k"] = len(m.dynamics.boundaries)
            return ed.add_dynamic_boundary(m, kind, active=_active(m, active_stages, None),
                                           **values)
        k = out["k"] = coerce_value(dynamic_boundary, int, "dynamic_boundary")
        b = m.dynamics.boundaries
        old = b[k].active if 0 <= k < len(b) else None
        return ed.set_dynamic_boundary(m, k, kind=kind, active=_active(m, active_stages, old),
                                       **values)
    handle, m = edit(ws, project_id, say("fem.step.dynamic_boundary_set"), change)
    return dict(_summary(m), project_id=handle.id, dynamic_boundary=out["k"])


@OPERATIONS.operation("dynamic_boundary_delete", toolset="dynamic", mutates=True)
def dynamic_boundary_delete(ws, dynamic_boundary: int, project_id: Optional[str] = None) -> dict:
    """Delete a boundary of the dynamic stages, by its index."""
    k = coerce_value(dynamic_boundary, int, "dynamic_boundary")
    handle, _m = edit(ws, project_id, say("fem.step.dynamic_boundary_delete"),
                      lambda m: ed.delete_dynamic_boundary(m, k))
    return {"project_id": handle.id, "deleted": k}


# --------------------------------------------------------------- the history points
@OPERATIONS.operation("history_point_add", toolset="dynamic", mutates=True)
def history_point_add(ws, at: Optional[list] = None, start: Optional[list] = None,
                      end: Optional[list] = None, n: Optional[int] = None, name: str = "",
                      project_id: Optional[str] = None) -> dict:
    """Points whose history the dynamic stages keep at every step
    (displacement, velocity, acceleration, stresses and strains; on a liner,
    its N, V and M too, spec 042, D21): one at
    ``at`` [x, y], or ``n`` of them, 2 to 10, from ``start`` to ``end``. They
    are given before computing."""
    line = (start, end, n)
    if (at is None) == all(v is None for v in line) or (at is None and any(
            v is None for v in line)):
        raise InvalidArgument(say("fem.dynamic.history_where"))
    label = coerce_value(name, str, "name")

    def change(m):
        if at is not None:
            return ed.add_history_points(m, [point(at, "at")], label)
        return ed.add_history_line(m, point(start, "start"), point(end, "end"),
                                   coerce_value(n, int, "n"), label)
    handle, m = edit(ws, project_id, say("fem.step.history_point_add"), change)
    return {"project_id": handle.id, "points": ogr_file.dynamics_dict(m)["points"]}


@OPERATIONS.operation("history_point_delete", toolset="dynamic", mutates=True)
def history_point_delete(ws, index: int, project_id: Optional[str] = None) -> dict:
    """Delete a history point, by its index."""
    k = coerce_value(index, int, "index")
    handle, _m = edit(ws, project_id, say("fem.step.history_point_delete"),
                      lambda m: ed.delete_history_point(m, k))
    return {"project_id": handle.id, "deleted": k}


@OPERATIONS.operation("dynamic_get", toolset="dynamic")
def dynamic_get(ws, project_id: Optional[str] = None) -> dict:
    """The dynamic analysis of the model: its settings, its functions of time,
    its loads, its boundaries, its history points, the dynamic stages with
    their steps, and what is wrong with it."""
    handle = ws.get(project_id)
    with ws.reading(handle.id, "dynamics") as held:
        m = held.model
        d = ogr_file.dynamics_dict(m)
        return dict(_summary(m), project_id=handle.id,
                    **{k: d[k] for k in ("functions", "loads", "boundaries", "points")})


@OPERATIONS.operation("natural_frequencies", toolset="dynamic")
def natural_frequencies(ws, stage: Optional[str] = None, n: int = 6,
                        project_id: Optional[str] = None) -> dict:
    """The ``n`` lowest natural frequencies (Hz) of the model in a stage (the
    last one), with their periods and the share of the mass that each mode
    moves in x and in y, and the damping ratio of Rayleigh at each: with the
    elastic stiffness, the supports of the stage (what moves in it, held) and
    the mass of the settings; an absorbing boundary counts as a free one.
    They help to choose the two frequencies of the damping."""
    from ...engine.reference.dynamics import damping_ratio
    handle = ws.get(project_id)
    m = handle.project.model
    sid = m.stages[-1].id if stage is None else _stage_id(m, stage)
    count = coerce_value(n, int, "n")
    if count < 1:
        raise InvalidArgument(say("fem.dynamic.modes"))
    try:
        got = mdy.natural_frequencies(m, sid, count)
    except InputError as err:
        raise NotConfigured(str(err)) from None
    alpha, beta = mdy.rayleigh(m.dynamics)
    return {"project_id": handle.id, "stage": sid, "modes": [
        {"frequency": float(f), "period": float(1.0 / f) if f > 0.0 else None,
         "mass_x": float(x), "mass_y": float(y),
         "damping": float(damping_ratio(alpha, beta, f)) if f > 0.0 else None}
        for f, x, y in zip(got.frequencies, got.mass_x, got.mass_y)]}


# ------------------------------------------------------------------- the histories
def _results(ws, project_id, allow_invalid):
    from .results import _results_of
    handle, opened, r, _views = _results_of(ws, project_id, allow_invalid)
    from ...results import dynamic as rd
    if not rd.dynamic_stages(r):
        raise NotConfigured(say("fem.dynamic.no_results"), hint=say("fem.dynamic.no_results.hint"))
    return handle, opened, r


@OPERATIONS.operation("history_get", toolset="dynamic")
def history_get(ws, index: int, channel: str, project_id: Optional[str] = None,
                stages_of: Optional[list] = None, every: int = 1,
                allow_invalid: bool = False) -> dict:
    """The history of a point along the dynamic stages (one after another, or
    ``stages_of``): the channel "ux", "uy" (m), "vx", "vy" (m/s), "ax", "ay"
    (m/s2), "sxx", "syy", "szz", "sxy" (kPa, effective, compression positive)
    or "exx", "eyy", "ezz", "gxy" (shortening positive); of a point on a
    liner, its "n" (compression positive), "v" (kN/m) and "m" (kN m/m) too;
    its times, its values (one of ``every``; None while the liner is not
    installed) and the largest with its time."""
    from ...results import dynamic as rd
    handle, opened, r = _results(ws, project_id, allow_invalid)
    c = coerce_value(channel, str, "channel")
    if c not in rd.CHANNELS:
        raise unknown("channel", c, list(rd.CHANNELS))
    k = coerce_value(index, int, "index")
    if c in rd.LINER_CHANNELS and 0 <= k < len(rd.points(r)) and not rd.on_liner(r, k):
        raise InvalidArgument(say("fem.dynamic.not_on_liner"),
                              hint=say("fem.dynamic.not_on_liner.hint"))
    chosen = None
    if stages_of is not None:
        ids = [r.stage_info(k)["id"] for k in range(r.n_stages)]
        for x in stages_of:
            if x not in ids:
                raise unknown("stage", x, ids)
        chosen = [ids.index(x) for x in stages_of]
    try:
        h = rd.history(r, k, c, chosen)
    except ValueError as err:
        raise InvalidArgument(say("fem.field.refused", what=str(err))) from None
    step = max(1, coerce_value(every, int, "every"))
    value, at = h.largest
    return {"project_id": handle.id, "state": opened.status, "index": h.point, "x": h.x, "y": h.y,
            "name": h.name, "channel": c, "unit": h.unit, "largest": value, "largest_at": at,
            "steps": len(h.times) - 1, "times": h.times[::step].tolist(),
            "values": [None if v != v else v for v in h.values[::step].tolist()]}


@OPERATIONS.operation("response_spectrum", toolset="dynamic")
def response_spectrum(ws, index: int, channel: str = "ax", ratio: float = 0.05,
                      longest: float = 4.0, n: int = 200, project_id: Optional[str] = None,
                      path: Optional[str] = None, overwrite: bool = False,
                      allow_invalid: bool = False) -> dict:
    """The response spectrum of the acceleration ("ax" or "ay") of a history
    point: for ``n`` periods up to ``longest`` (s), the largest relative
    displacement (m), the largest total acceleration and the
    pseudo-acceleration (m/s2) of an oscillator with the damping ratio
    ``ratio``; with ``path``, written as a CSV table too."""
    from ...results import dynamic as rd
    handle, opened, r = _results(ws, project_id, allow_invalid)
    c = coerce_value(channel, str, "channel")
    if c not in ("ax", "ay"):
        raise unknown("channel", c, ["ax", "ay"])
    z = coerce_value(ratio, float, "ratio")
    try:
        h = rd.history(r, coerce_value(index, int, "index"), c)
        got = rd.response_spectrum(h.times, h.values, rd.spectrum_periods(
            coerce_value(longest, float, "longest"), coerce_value(n, int, "n")), z)
    except ValueError as err:
        raise InvalidArgument(say("fem.field.refused", what=str(err))) from None
    out = {"project_id": handle.id, "state": opened.status, "index": h.point, "channel": c,
           "ratio": z, **{k: v.tolist() for k, v in got.items()}}
    if path is not None:
        target = ws.resolve_path(path, for_write=True, suffix=".csv",
                                 overwrite=coerce_value(overwrite, bool, "overwrite"))
        target.write_text(rd.spectrum_csv(h, got, z, r.header.model_fingerprint),
                          encoding="utf-8", newline="")
        out["path"] = str(target)
    return out


@OPERATIONS.operation("history_table", toolset="dynamic", mutates=False)
def history_table(ws, path: str, project_id: Optional[str] = None, channels: Optional[list] = None,
                  indices: Optional[list] = None, overwrite: bool = False,
                  allow_invalid: bool = False) -> dict:
    """Write the histories of the dynamic stages as a CSV table, a row per
    step: every point and channel, or those given. Another existing file is
    not replaced unless ``overwrite``."""
    from ...results import dynamic as rd
    target = ws.resolve_path(path, for_write=True, suffix=".csv",
                             overwrite=coerce_value(overwrite, bool, "overwrite"))
    handle, opened, r = _results(ws, project_id, allow_invalid)
    cs = None if channels is None else [coerce_value(c, str, "channels") for c in channels]
    for c in cs or ():
        if c not in rd.CHANNELS:
            raise unknown("channel", c, list(rd.CHANNELS))
    which = None if indices is None else [coerce_value(i, int, "indices") for i in indices]
    try:
        text = rd.to_csv(r, cs, which)
    except ValueError as err:
        raise InvalidArgument(say("fem.field.refused", what=str(err))) from None
    target.write_text(text, encoding="utf-8", newline="")
    return {"project_id": handle.id, "path": str(target), "state": opened.status}
