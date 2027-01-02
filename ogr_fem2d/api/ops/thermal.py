# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The thermal analysis (spec 029, T7): its settings, the thermal property of a
material, the thermal conditions, the sections of heat transfer; the heat
of the results (a stage's notes, balance, sections and histories) and
``thermal_run``, the heat of every stage alone. The calculation is
``analysis_run``, as any other: with the thermal analysis enabled it solves
the heat of every stage too.

The order of the work: ``thermal_settings`` (enabled, steady or transient,
the initial temperature), ``thermal_property_set`` for every material,
``thermal_condition_set``; in a transient, the time of every stage
(``stage_time``, s from the start).

Units: SI, fixed (D12): C, W/m/C, J/m3/C, W/m2/C, W/m2 (a flux along a
stretch, positive into the ground), W per metre (at a vertex; the whole ring
in axisymmetry), W/m3.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Optional

import numpy as np
from ogr_core.api import InvalidArgument, unknown
from ogr_core.api.coerce import coerce_value, points

from ...model import edit as ed
from ...model import model as md
from ...model import ogr_file
from ...model import thermal as mt
from ..messages import say
from ..registry import OPERATIONS
from ..workspace import edit
from .model import _opt, _where

_SETTINGS = {"enabled": bool, "transient": bool, "initial": str, "initial_temperature": float,
             "theta": float, "lumped": bool, "steps": int, "growth": float, "tolerance": float,
             "max_iterations": int, "water_density": float, "latent_heat": float,
             "water_heat": float, "ice_heat": float, "water_conductivity": float,
             "ice_conductivity": float, "advection": bool, "static": bool}
#: the water that freezes (spec 033): its fields and their types
_FREEZING = {"porosity": float, "content": float, "dry_density": float, "curve": str,
             "liquidus": float, "solidus": float, "width": float, "residual": float,
             "latent": bool, "capacity": str, "solid_heat": float, "law": str,
             "solid_conductivity": float, "texture": str, "dry": str, "kappa_unfrozen": float,
             "kappa_frozen": float, "chi": float, "eta": float, "quartz": float,
             "surface": float, "content_source": str}
_PROPERTY = {"conductivity": float, "ratio": float, "angle": float, "capacity": float,
             "source": float, "initial": float, "expansion": float}
UNITS = {"temperature": "C", "flux": "W/m2", "heat": "W per metre (J per metre in a transient)"}


def _summary(m: md.Model) -> dict:
    d = ogr_file.thermal_dict(m)
    return {"settings": {k: d[k] for k in _SETTINGS},
            "conditions": len(m.thermal_conditions), "sections": len(m.heat_sections),
            "materials": {x.id: ogr_file.thermal_property_dict(x.thermal) for x in m.materials},
            "problems": [f"{w}: {y}" for w, y in mt.problems(m)]}


@OPERATIONS.operation("thermal_settings", toolset="thermal", mutates=True)
def thermal_settings(ws, project_id: Optional[str] = None, enabled: Optional[bool] = None,
                     transient: Optional[bool] = None, initial: Optional[str] = None,
                     initial_temperature: Optional[float] = None, theta: Optional[float] = None,
                     lumped: Optional[bool] = None, steps: Optional[int] = None,
                     growth: Optional[float] = None, tolerance: Optional[float] = None,
                     max_iterations: Optional[int] = None,
                     water_density: Optional[float] = None, latent_heat: Optional[float] = None,
                     water_heat: Optional[float] = None, ice_heat: Optional[float] = None,
                     water_conductivity: Optional[float] = None,
                     ice_conductivity: Optional[float] = None,
                     advection: Optional[bool] = None, static: Optional[bool] = None) -> dict:
    """Change the thermal analysis: enabled (the heat of every stage is
    solved with the calculation), transient (each stage evolves over its
    time from the one before; false, each stage is its own steady state),
    initial ("uniform": initial_temperature, C, no default, or that of each
    material that gives its own; "steady": the steady state of the first
    stage), theta (1, implicit; 1/2 to 1), lumped (the capacity at the
    nodes; false, the consistent one), steps of every stage (10) and the
    growth of each over the one before (1, equal), and the tolerance (C,
    1e-4) and the passes (50) of the iteration of a conductivity given by a
    table. The constants of the water and of the ice of the water that freezes
    (spec 033, D13): water_density (kg/m3, 1000), latent_heat (J/kg, 333700),
    water_heat and ice_heat (J/kg/C, 4187 and 2108), water_conductivity and
    ice_conductivity (W/m/C, 0.6 and 2.24). advection (spec 034, D7; false):
    the heat the water carries, with the Darcy velocity of the flow of every
    stage, rho_w c_w from water_density and water_heat; every stage of the
    heat needs its flow. static (spec 035, D10; false): no heat is solved;
    every stage takes the temperature given by its materials (their grid,
    their own, the model's), for the results and the thermal strain; not
    transient, without advection nor active conditions. Without arguments it
    changes nothing and returns the settings."""
    args = dict(enabled=enabled, transient=transient, initial=initial,
                initial_temperature=initial_temperature, theta=theta, lumped=lumped,
                steps=steps, growth=growth, tolerance=tolerance, max_iterations=max_iterations,
                water_density=water_density, latent_heat=latent_heat, water_heat=water_heat,
                ice_heat=ice_heat, water_conductivity=water_conductivity,
                ice_conductivity=ice_conductivity, advection=advection, static=static)
    given = {k: coerce_value(v, _SETTINGS[k], k) for k, v in args.items() if v is not None}
    if "initial" in given and given["initial"] not in md.THERMAL_INITIALS:
        raise unknown("initial", given["initial"], list(md.THERMAL_INITIALS))
    handle, m = edit(ws, project_id, say("fem.step.thermal_settings"),
                     lambda m: ed.set_thermal(m, **given))
    return dict(_summary(m), project_id=handle.id)


@OPERATIONS.operation("thermal_property_set", toolset="thermal", mutates=True)
def thermal_property_set(ws, material: str, project_id: Optional[str] = None,
                         conductivity: Optional[float] = None, ratio: Optional[float] = None,
                         angle: Optional[float] = None, table: Optional[list] = None,
                         capacity: Optional[float] = None, source: Optional[float] = None,
                         initial: Optional[float] = None, expansion: Optional[float] = None,
                         freezing: Optional[dict] = None, grid: Optional[str] = None,
                         clear: bool = False) -> dict:
    """The thermal property of a material: conductivity k1 (W/m/C, no
    default), ratio k2/k1 (1) and the angle of k1 from x (degrees,
    anticlockwise, 0), or a table [[T, k1], ...] of the conductivity with
    the temperature (straight between its points, constant beyond them; an
    empty list removes it); capacity, the volumetric heat capacity rho c
    (J/m3/C; a transient needs it), source (W/m3, 0) and initial, its own
    initial temperature (C); expansion, the linear thermal expansion alpha
    (1/C, 0: none; spec 030): with it the temperature of every stage after the
    first strains the material in the stress analysis. ``freezing`` (spec 033),
    the water of the material that freezes, an object with any of: porosity and
    content (the volumetric water content, water and ice; both needed),
    dry_density (kg/m3), curve ("linear" with solidus, "exponential" with width,
    or "table" with table [[T, f], ...]), liquidus (C, 0), residual (0), latent
    (true), capacity ("constant": the property's; "components" with solid_heat,
    J/kg/C), law ("": the property's conductivity; "johansen" with
    solid_conductivity, texture "coarse"/"fine" and dry "natural"/"crushed";
    "cote_konrad" with solid_conductivity, kappa_unfrozen, kappa_frozen, chi and
    eta; quartz, the quartz content 0 to 1, in place of solid_conductivity);
    curve "anderson_tice" with surface, the specific surface (m2/g), liquidus 0
    and no residual; curve "retention" (spec 041, D10; Dall'Amico et al. 2011),
    the unfrozen water of the retention of the hydraulic property of the
    material, liquidus 0 and no residual; content_source ("given"; "flow": the
    water content of each element is that of the flow of the stage, by the same
    retention, and content is not given); the values given change those it has; an empty object
    removes it. ``grid`` (spec 035, D7): the id of a temperature grid that
    gives the material its temperature (the start of a transient, or the
    static one) in place of ``initial``; an empty string removes it.
    ``clear`` removes the property."""
    values = {k: coerce_value(v, _PROPERTY[k], k) for k, v in
              dict(conductivity=conductivity, ratio=ratio, angle=angle, capacity=capacity,
                   source=source, initial=initial, expansion=expansion).items()
              if v is not None}
    if table is not None:
        values["table"] = tuple(points(table, "table")) if table else ()
    if grid is not None:
        values["grid"] = coerce_value(grid, str, "grid") or None
    mid = coerce_value(material, str, "material")
    if freezing is not None:
        if not isinstance(freezing, dict):
            raise InvalidArgument(say("fem.thermal.freezing"))
        unknown_keys = [k for k in freezing if k not in _FREEZING and k != "table"]
        if unknown_keys:
            raise unknown("freezing", unknown_keys[0], list(_FREEZING) + ["table"])
        given = {k: (None if v is None else coerce_value(v, _FREEZING[k], k))
                 for k, v in freezing.items() if k != "table"}
        if "table" in freezing:
            given["table"] = tuple(points(freezing["table"], "table")) if freezing["table"] else ()
        values["freezing"] = given
    handle, m = edit(ws, project_id, say("fem.step.thermal_property_set"),
                     lambda m: ed.set_material_thermal(m, mid, clear=bool(clear), **values))
    return {"project_id": handle.id, "material": mid,
            "thermal": ogr_file.thermal_property_dict(m.material(mid).thermal)}


def _stage_values(m: md.Model, value, values, old):
    """One value per stage: ``values`` {stage id: value} over ``value`` (or
    the old ones) for the stages it does not name."""
    base = (md.every_stage(m, float(value)) if value is not None
            else old if old is not None else md.every_stage(m, 0.0))
    if values is None:
        return base
    if not isinstance(values, dict):
        raise InvalidArgument(say("fem.thermal.values"))
    ids = [s.id for s in m.stages]
    out = list(base)
    for sid, v in values.items():
        if sid not in ids:
            raise unknown("stage", sid, ids)
        out[ids.index(sid)] = coerce_value(v, float, f"values[{sid}]")
    return tuple(out)


def _active(m: md.Model, active_stages, old):
    if active_stages is None:
        return old if old is not None else md.every_stage(m)
    ids = [s.id for s in m.stages]
    chosen = [coerce_value(x, str, "active_stages") for x in active_stages]
    for x in chosen:
        if x not in ids:
            raise unknown("stage", x, ids)
    return tuple(i in chosen for i in ids)


@OPERATIONS.operation("thermal_condition_set", toolset="thermal", mutates=True)
def thermal_condition_set(ws, kind: str, project_id: Optional[str] = None,
                          value: Optional[float] = None, values: Optional[dict] = None,
                          boundary: Optional[str] = None, start: Optional[list] = None,
                          end: Optional[list] = None, vertex: Optional[list] = None,
                          h: Optional[float] = None, function: Optional[str] = None,
                          active_stages: Optional[list] = None, name: str = "",
                          condition: Optional[int] = None, n_freezing: Optional[float] = None,
                          n_thawing: Optional[float] = None, h_function: Optional[str] = None,
                          maximum: Optional[float] = None, difference: Optional[float] = None,
                          climate: Optional[str] = None, end_value: Optional[float] = None,
                          end_values: Optional[dict] = None) -> dict:
    """A thermal condition on a stretch of a boundary or at a vertex:
    "temperature" (C), "flux" (along a stretch, W/m2, positive into the
    ground), "nodal_flux" (at a vertex, W per metre, positive into the
    ground; the whole ring in axisymmetry) or "convection" (along a
    stretch: value, the temperature of the medium, C, and h, W/m2/C). Its
    value in every stage (``value``; ``values``: {stage id: value} for some),
    times the function of time ``function`` (one of the model's, D8) when
    given. ``active_stages``: the ids of the stages where it acts (every
    one). A vertex rules over a stretch at its node. A boundary without
    condition is adiabatic. With ``condition`` (its index), that one is
    changed instead.

    Spec 035: a temperature may take the n-factors of TM 5-852-6
    (``n_freezing``, ``n_thawing``; 1, none): its value is the air's, T_a,
    and the ground takes n_thawing T_a above 0 C and n_freezing T_a below. A
    convection may take ``h_function``, a function of time that multiplies
    h. "thermosyphon" (along a stretch): a convection to the air (value, C)
    through h (times h_function) that works only while the air is at
    ``maximum`` C or colder and the ground is warmer than the air by
    ``difference`` C or more (both needed; a transient only).
    "surface_balance" (along a stretch): the surface energy balance of the
    climate ``climate`` (climate_set); its values are 0.

    Spec 041 (D9): a temperature on a stretch may have another value at its
    end (``end_value`` in every stage; ``end_values``: {stage id: value} for
    some, the others as they are, or as the start): between the value, at its
    start, and that one it is linear along the stretch. An empty
    ``end_values`` takes it away: one value all along."""
    if kind not in md.THERMAL_KINDS:
        raise unknown("thermal condition kind", kind, list(md.THERMAL_KINDS))
    span, v = _where(boundary, start, end, vertex)
    fid = _opt(function, str, "function")
    out: dict = {}

    special = {}
    for key, value_ in (("n_freezing", n_freezing), ("n_thawing", n_thawing),
                        ("maximum", maximum), ("difference", difference)):
        if value_ is not None:
            special[key] = coerce_value(value_, float, key)
    for key, value_ in (("h_function", h_function), ("climate", climate)):
        if value_ is not None:
            special[key] = coerce_value(value_, str, key) or None

    def change(m):
        if condition is None:
            out["condition"] = len(m.thermal_conditions)
            m = ed.add_thermal_condition(m, kind, 0.0, span=span, vertex=v,
                                         h=_opt(h, float, "h") or 0.0, function=fid, name=name,
                                         **special)
            k, old = out["condition"], None
        else:
            k = out["condition"] = coerce_value(condition, int, "condition")
            old = m.thermal_conditions[k] if 0 <= k < len(m.thermal_conditions) else None
        prior = old.values if old is not None else None
        changes = dict(kind=kind, span=span, vertex=v, function=fid, name=name,
                       values=_stage_values(m, value, values, prior),
                       active=_active(m, active_stages, old.active if old else None))
        if h is not None or old is None:
            changes["h"] = _opt(h, float, "h") or 0.0
        changes.update(special)
        if end_values == {} and end_value is None:
            changes["end_values"] = ()
        elif end_value is not None or end_values is not None:
            kept = (old.end_values if old is not None else ()) or changes["values"]
            changes["end_values"] = _stage_values(m, _opt(end_value, float, "end_value"),
                                                  end_values, kept)
        return ed.set_thermal_condition(m, k, **changes)
    handle, m = edit(ws, project_id, say("fem.step.thermal_condition_set"), change)
    c = ogr_file.thermal_dict(m)["conditions"][out["condition"]]
    return {"project_id": handle.id, "condition": out["condition"], "values": c}


@OPERATIONS.operation("thermal_condition_delete", toolset="thermal", mutates=True)
def thermal_condition_delete(ws, condition: int, project_id: Optional[str] = None) -> dict:
    """Delete a thermal condition, by its index."""
    k = coerce_value(condition, int, "condition")
    handle, _m = edit(ws, project_id, say("fem.step.thermal_condition_delete"),
                      lambda m: ed.delete_thermal_condition(m, k))
    return {"project_id": handle.id, "deleted": k}


#: the numbers and the texts of a climate (spec 035, D19), as the operation takes them
_CLIMATE = {k: (str if k.endswith("function") or k in ("name", "stability", "solar_method")
                else float) for k in ogr_file.CLIMATE_KEYS if k != "id"}


@OPERATIONS.operation("temperature_grid_set", toolset="thermal", mutates=True)
def temperature_grid_set(ws, grid: str, project_id: Optional[str] = None,
                         points_xyt: Optional[list] = None, method: Optional[str] = None,
                         name: Optional[str] = None) -> dict:
    """A grid of temperatures (spec 035, D7), new or changed: its points
    [[x, y, T], ...] (m, C) and its method, one of the core's
    ScatteredField: "inverse_distance", "tin", "thin_plate_spline" or
    "linear_by_elevation" (no default). A material takes it with
    ``thermal_property_set(grid=...)``."""
    gid = coerce_value(grid, str, "grid")
    pts = None
    if points_xyt is not None:
        if not isinstance(points_xyt, list) or not all(
                isinstance(q, (list, tuple)) and len(q) == 3 for q in points_xyt):
            raise InvalidArgument(say("fem.thermal.grid_points"))
        pts = [tuple(coerce_value(v, float, "points_xyt") for v in q) for q in points_xyt]
    if method is not None and method not in md.TEMPERATURE_GRID_METHODS:
        raise unknown("method", method, list(md.TEMPERATURE_GRID_METHODS))
    handle, m = edit(ws, project_id, say("fem.step.temperature_grid_set"),
                     lambda m: ed.set_temperature_grid(m, gid, pts, method, name))
    g = next(x for x in m.temperature_grids if x.id == gid)
    return {"project_id": handle.id, "grid": gid, "method": g.method, "points": len(g.points)}


@OPERATIONS.operation("temperature_grid_delete", toolset="thermal", mutates=True)
def temperature_grid_delete(ws, grid: str, project_id: Optional[str] = None) -> dict:
    """Delete a grid of temperatures (one no material uses)."""
    gid = coerce_value(grid, str, "grid")
    handle, _m = edit(ws, project_id, say("fem.step.temperature_grid_delete"),
                      lambda m: ed.delete_temperature_grid(m, gid))
    return {"project_id": handle.id, "deleted": gid}


@OPERATIONS.operation("climate_set", toolset="thermal", mutates=True)
def climate_set(ws, climate: str, project_id: Optional[str] = None,
                values: Optional[dict] = None) -> dict:
    """A climate of the surface energy balance (spec 035, D15-D19), new or
    changed: ``values``, an object with any of air (C), wind (m/s), albedo,
    each with its ``*_function`` (the id of a function of time); emissivity_soil,
    emissivity_air, air_capacity (Ca, J/m3/C) and reference_height (m), with no
    default; displacement, roughness_heat, roughness_momentum (m; 0, 0.001,
    0.001: bare soil); stability ("richardson" or "neutral"); solar_method
    ("measured": solar, W/m2, and solar_function; "calculated": latitude,
    degrees, day, the day of the year at t = 0, and sunshine, n/N, with
    sunshine_function, a_s 0.25 and b_s 0.50: the FAO-56); evaporation (m/s of
    water, 0) and evaporation_function; null clears a value. A new climate
    needs every value without a default at once."""
    cid = coerce_value(climate, str, "climate")
    given = {}
    for key, value in (values or {}).items():
        if key not in _CLIMATE:
            raise unknown("climate value", key, list(_CLIMATE))
        given[key] = None if value is None else coerce_value(value, _CLIMATE[key], key)
    handle, m = edit(ws, project_id, say("fem.step.climate_set"),
                     lambda m: ed.set_climate(m, cid, **given))
    c = next(x for x in m.climates if x.id == cid)
    return {"project_id": handle.id, "climate": {k: getattr(c, k) for k in ogr_file.CLIMATE_KEYS}}


@OPERATIONS.operation("climate_delete", toolset="thermal", mutates=True)
def climate_delete(ws, climate: str, project_id: Optional[str] = None) -> dict:
    """Delete a climate (one no surface balance uses)."""
    cid = coerce_value(climate, str, "climate")
    handle, _m = edit(ws, project_id, say("fem.step.climate_delete"),
                      lambda m: ed.delete_climate(m, cid))
    return {"project_id": handle.id, "deleted": cid}


@OPERATIONS.operation("heat_section_set", toolset="thermal", mutates=True)
def heat_section_set(ws, vertices: list, project_id: Optional[str] = None,
                     name: str = "") -> dict:
    """A section of heat transfer: a polyline [[x, y], ...] across which the
    heat of the results is integrated (positive to its left)."""
    pts = points(vertices, "vertices")
    out: dict = {}

    def change(m):
        out["section"] = len(m.heat_sections)
        return ed.add_heat_section(m, pts, name)
    handle, _m = edit(ws, project_id, say("fem.step.heat_section_set"), change)
    return {"project_id": handle.id, "section": out["section"]}


@OPERATIONS.operation("heat_section_delete", toolset="thermal", mutates=True)
def heat_section_delete(ws, section: int, project_id: Optional[str] = None) -> dict:
    """Delete a section of heat transfer, by its index."""
    k = coerce_value(section, int, "section")
    handle, _m = edit(ws, project_id, say("fem.step.heat_section_delete"),
                      lambda m: ed.delete_heat_section(m, k))
    return {"project_id": handle.id, "deleted": k}


# ------------------------------------------------------------- the results
def heat_summary(tv, m) -> dict:
    """What the heat of a stage says: its range of temperature, how it was
    solved, the balance, the heat across every section of the model, the
    history of the points."""
    t = tv.temperature[~np.isnan(tv.temperature)]
    times, values = tv.history()
    names = [p[2] for p in tv.data["notes"].get("points", [])]
    return {"temperature": [float(t.min()), float(t.max())] if len(t) else None,
            "balance": tv.balance(),
            "sections": [{"name": s.name, "heat": tv.section(s.vertices)}
                         for s in (m.heat_sections if m is not None else ())],
            "history": {"times": [float(x) for x in times],
                        "points": [{"name": n, "temperature": [None if np.isnan(v) else float(v)
                                                               for v in values[:, i]]}
                                   for i, n in enumerate(names)] if values.size else []},
            "notes": tv.data["notes"]}


def _view(ws, project_id, stage, allow_invalid):
    from ...results import thermal as rt
    from .results import _results_of, _view as _stage_view
    handle, opened, r, views = _results_of(ws, project_id, allow_invalid)
    view = _stage_view(r, views, stage)
    try:
        return opened, view.info["id"], rt.ThermalView(r, view.stage)
    except ValueError:
        raise InvalidArgument(say("fem.thermal.no_heat", stage=view.info["id"])) from None


@OPERATIONS.operation("thermal_results", toolset="results")
def thermal_results(ws, project_id: Optional[str] = None, stage: Optional[str] = None,
                    allow_invalid: bool = False) -> dict:
    """The heat of a stage of the results (spec 029): the range of the
    temperature (C), the balance (what entered by the imposed temperatures,
    the convection, the fluxes and the sources, and what was stored; W per
    metre in a steady state, J per metre in a transient), the heat across
    every section of the model (positive to the left of the way it is
    drawn), the temperature of every history point at every instant, and
    the notes (steady or transient, theta, the capacity, the steps, the
    initial field, the iteration of a table, the warnings, the conditions
    left out, the adiabatic boundary)."""
    opened, sid, tv = _view(ws, project_id, stage, allow_invalid)
    with ws.reading(ws.get(project_id).id, "results") as held:
        m = held.model
    return {"state": opened.status, "stage": sid, "units": UNITS, **heat_summary(tv, m)}


@OPERATIONS.operation("thermal_section", toolset="results")
def thermal_section(ws, vertices: list, project_id: Optional[str] = None,
                    stage: Optional[str] = None, allow_invalid: bool = False) -> dict:
    """The heat across a polyline ([[x, y], ...]) in a stage, W per metre
    (the whole ring in axisymmetry), positive to the left of the way it is
    drawn."""
    pts = points(vertices, "vertices")
    opened, sid, tv = _view(ws, project_id, stage, allow_invalid)
    return {"state": opened.status, "stage": sid, "unit": "W per metre", "heat": tv.section(pts)}


@OPERATIONS.operation("thermal_run", toolset="thermal")
def thermal_run(ws, project_id: Optional[str] = None) -> dict:
    """Solve the heat of every stage alone, without the analysis of the
    stresses and without writing its results, and say what it gave: per
    stage what thermal_results says. The fields are drawn from the results
    of the calculation (analysis_run), which solves the heat too."""
    from ...results import thermal as rt
    handle = ws.get(project_id)
    with ws.reading(handle.id, "thermal") as held:
        m = held.model
    if not mt.enabled(m):
        raise InvalidArgument(say("fem.thermal.disabled"))
    if m.mesh is None:
        raise InvalidArgument(say("fem.thermal.refused", what="the model has no mesh"))
    out = []
    try:
        mt.check(m)
        for st in mt.stages(m):
            if st is None:
                continue
            data = rt.as_stored(st)
            tv = rt.ThermalView(None, st.stage, data, m.mesh.nodes, m.mesh.elements)
            out.append({"stage": m.stages[st.stage].id, **heat_summary(tv, m)})
    except md.ModelError as err:
        raise InvalidArgument(say("fem.thermal.refused", what=str(err))) from None
    return {"project_id": handle.id, "units": UNITS, "stages": out}
