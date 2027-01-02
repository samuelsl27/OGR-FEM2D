# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The operations of the water of a model (spec 010, D3; T5 and T8): its water
tables and piezometric lines, the water of each material, the water settings
and the grid of pressures. Each one is an undo step.

The names follow OGR Slip2D where they do the same (``hydraulic_set``,
``water_grid_set``, ``water_grid_delete``); its water surfaces are
boundaries there, and here they are apart from the boundaries, out of the
mesh (``water_surface_set``, ``water_surface_delete``). The meaning of
every value is the core's (``ogr_core.hydraulic.water_rules``), the same as
in OGR Slip2D (P07). Values in m, kPa and kN/m3.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Optional

import numpy as np

from ogr_core.api import InvalidArgument, unknown
from ogr_core.api.coerce import coerce_value, points

from ...model import ogr_file, stages
from ...model import edit as ed
from ...model import model as md
from ..messages import say
from ..registry import OPERATIONS
from ..workspace import edit

#: the water of a material that ``hydraulic_set`` takes, and its types
_HYDRAULIC = {"method": str, "surface": str, "hu": float, "auto_hu": bool, "ru": float,
              "constant_u": float, "use_grid": bool, "chi": str, "chi_se": float}


def _stage_id(m: md.Model, stage) -> str:
    sid = coerce_value(stage, str, "stage")
    if all(s.id != sid for s in m.stages):
        raise unknown("stage", sid, [s.id for s in m.stages])
    return sid


@OPERATIONS.operation("water_surface_set", toolset="water", mutates=True)
def water_surface_set(ws, project_id: Optional[str] = None, surface: Optional[str] = None,
                      kind: Optional[str] = None, vertices: Optional[list] = None,
                      name: Optional[str] = None, materials: Optional[list] = None) -> dict:
    """Add a water surface (without ``surface``) or change one: kind
    "water_table" (a free water surface: it ponds where it stands over the
    ground, and below it a material that asks for it weighs saturated) or
    "piezometric" (a pressure head measured in the ground: it neither ponds
    nor makes anything saturated), its vertices ([[x, y], ...], an open
    polyline with x growing or falling from one to the next: one level over
    each x) and its name. A water surface is out of the mesh; a material
    takes it with hydraulic_set, or here: ``materials``, the ids of the
    materials that take it, in every stage, with the method of its kind
    (the same step to undo)."""
    k = None if kind is None else coerce_value(kind, str, "kind")
    if k is not None and k not in md.WATER_SURFACE_KINDS:
        raise unknown("kind", k, list(md.WATER_SURFACE_KINDS))
    vs = None if vertices is None else points(vertices, "vertices")
    s = None if surface is None else coerce_value(surface, str, "surface")
    n = None if name is None else coerce_value(name, str, "name")
    if materials is not None and not isinstance(materials, list):
        raise InvalidArgument(say("fem.water.materials"))
    mats = [coerce_value(x, str, "materials") for x in materials or ()]
    out: dict = {}

    def change(m):
        new = ed.set_water_surface(m, s, k, vs, n)
        sid = s if s is not None else new.water_surfaces[-1].id
        for x in mats:
            new = ed.set_hydraulic(new, x, sid, pore_pressure=new.water_surface(sid).kind)
        out["surface"] = sid
        return new

    handle, _m = edit(ws, project_id, say("fem.step.water_surface_set"), change)
    return {"project_id": handle.id, "surface": out["surface"]}


@OPERATIONS.operation("water_surface_delete", toolset="water", mutates=True)
def water_surface_delete(ws, surface: str, project_id: Optional[str] = None) -> dict:
    """Delete a water surface; refused while a material uses it."""
    s = coerce_value(surface, str, "surface")
    handle, _m = edit(ws, project_id, say("fem.step.water_surface_delete"),
                      lambda m: ed.delete_water_surface(m, s))
    return {"project_id": handle.id, "surface": s}


@OPERATIONS.operation("drainage_set", toolset="water", mutates=True)
def drainage_set(ws, material: str, project_id: Optional[str] = None,
                 drainage: Optional[str] = None, porosity: Optional[float] = None,
                 fluid_bulk: Optional[float] = None, clear: Optional[list] = None) -> dict:
    """The coupling of a material to its pore water (spec 019): drainage
    "drained" (the default) or "undrained" (in a stage that is an instant its
    excess builds up with its volumetric strain, its strength and stiffness
    the effective ones); porosity n and fluid_bulk, the bulk modulus of the
    water Kw (kPa): 1/M = n/Kw; with no Kw the water is incompressible (the
    default; the grains always are). Its permeability in a consolidation is
    that of its hydraulic property (hydraulic_property_set). ``clear``:
    ["porosity", "fluid_bulk"] takes them back to none."""
    mat = coerce_value(material, str, "material")
    given = {k: coerce_value(v, kind, k) for k, v, kind in (
        ("drainage", drainage, str), ("porosity", porosity, float),
        ("fluid_bulk", fluid_bulk, float)) if v is not None}
    if "drainage" in given and given["drainage"] not in md.DRAINAGES:
        raise unknown("drainage", given["drainage"], list(md.DRAINAGES))
    for item in clear or []:
        if item not in ("porosity", "fluid_bulk"):
            raise unknown("value to clear", item, ["porosity", "fluid_bulk"])
        given[item] = None
    handle, m = edit(ws, project_id, say("fem.step.drainage_set"),
                     lambda m: ed.set_material(m, mat, **given))
    x = m.material(mat)
    return {"project_id": handle.id, "material": mat, "drainage": x.drainage,
            "porosity": x.porosity, "fluid_bulk": x.fluid_bulk}


@OPERATIONS.operation("hydraulic_set", toolset="water", mutates=True)
def hydraulic_set(ws, material: str, project_id: Optional[str] = None,
                  method: Optional[str] = None, surface: Optional[str] = None,
                  hu: Optional[float] = None, auto_hu: Optional[bool] = None,
                  ru: Optional[float] = None, constant_u: Optional[float] = None,
                  use_grid: Optional[bool] = None, clear: Optional[list] = None,
                  surfaces: Optional[list] = None, chi: Optional[str] = None,
                  chi_se: Optional[float] = None) -> dict:
    """Change the water of a material: method "none", "water_table",
    "piezometric" (u = gamma_w Hu h, h the vertical distance up to its water
    surface, 0 above it), "ru" (u = ru times the vertical stress of the soil
    column over the point and the ponded water), "constant" (u =
    constant_u, kPa) or "fem" (u from the finite-element flow of the stage,
    its suction cut unless a chi: its hydraulic property is hydraulic_property_set's, its
    conditions flow_condition_set's); ``surface``: its water surface in every stage (the
    surface of one stage is hydraulic_stage's); hu (0 to 1; none = the
    model's default) or auto_hu (cos^2 of the slope of the surface, for
    seepage parallel to it); use_grid (false: the grid of pressures does not
    govern it). Another method puts back to their defaults the values it
    does not read. ``clear``: ["hu"] sets Hu back to the default.
    ``surfaces``: the water surface of each stage, in the order of the
    stages (an id, or none for no water in it), instead of ``surface``. With
    "fem", ``chi`` is the effective stress over the free surface (spec 018):
    "none" (the suction is cut, the default), "bishop" (chi = Sr), "bolzon"
    (Se), "gudehus" (Sr (2 - Sr)) or "khalili" ((s/se)^-0.55, with
    ``chi_se`` in kPa); a chi needs the retention of the material
    (hydraulic_property_set). ``clear``: ["chi_se"] takes se back to none.
    The saturated unit weight is material_set's."""
    args = dict(method=method, surface=surface, hu=hu, auto_hu=auto_hu, ru=ru,
                constant_u=constant_u, use_grid=use_grid, chi=chi, chi_se=chi_se)
    given = {k: coerce_value(v, _HYDRAULIC[k], k) for k, v in args.items() if v is not None}
    mat = coerce_value(material, str, "material")
    if "method" in given and given["method"] not in md.PORE_METHODS:
        raise unknown("method", given["method"], list(md.PORE_METHODS))
    if "chi" in given and given["chi"] not in md.CHI_METHODS:
        raise unknown("chi", given["chi"], list(md.CHI_METHODS))
    if given.get("chi") not in (None, "khalili") and "chi_se" not in given:
        given["chi_se"] = None                         # se does nothing without Khalili
    for item in clear or []:
        if item not in ("hu", "chi_se"):
            raise unknown("value to clear", item, ["hu", "chi_se"])
        if item == "hu" and "hu" in given:
            raise InvalidArgument(say("fem.water.hu_twice"))
        given[item] = None
    changes = {("pore_pressure" if k == "method" else k): v for k, v in given.items()
               if k != "surface"}
    if surfaces is not None:
        if "surface" in given or not isinstance(surfaces, list):
            raise InvalidArgument(say("fem.water.surfaces"))
        changes["water_surfaces"] = tuple(None if s is None else coerce_value(s, str, "surfaces")
                                          for s in surfaces)
    handle, _m = edit(ws, project_id, say("fem.step.hydraulic_set"),
                      lambda m: ed.set_hydraulic(m, mat, given.get("surface"), **changes))
    return {"project_id": handle.id, "material": mat}


@OPERATIONS.operation("hydraulic_stage", toolset="water", mutates=True)
def hydraulic_stage(ws, material: str, stage: str, project_id: Optional[str] = None,
                    surface: Optional[str] = None, this_stage_only: bool = False) -> dict:
    """The water surface of a material from a stage on (or in that stage
    only): its id, or none for no water in it. The material's method must
    be water_table or piezometric."""
    mat = coerce_value(material, str, "material")
    s = None if surface is None else coerce_value(surface, str, "surface")
    only = coerce_value(this_stage_only, bool, "this_stage_only")
    handle, _m = edit(ws, project_id, say("fem.step.hydraulic_stage"),
                      lambda m: stages.set_water_surface(m, mat, _stage_id(m, stage), s, only))
    return {"project_id": handle.id, "material": mat}


@OPERATIONS.operation("water_settings", toolset="water", mutates=True)
def water_settings(ws, project_id: Optional[str] = None, gamma_w: Optional[float] = None,
                   default_hu: Optional[float] = None, auto_hu: Optional[bool] = None) -> dict:
    """Change the water settings of the model: gamma_w (the unit weight of
    the water, kN/m3; 9.81 by default), default_hu (the Hu of a material
    that gives none, 0 to 1) and auto_hu (the automatic Hu for every
    material). Without arguments it changes nothing and returns them, with
    the grid."""
    given = {k: coerce_value(v, bool if k == "auto_hu" else float, k) for k, v in (
        ("gamma_w", gamma_w), ("default_hu", default_hu), ("auto_hu", auto_hu)) if v is not None}
    handle, m = edit(ws, project_id, say("fem.step.water_settings"),
                     lambda m: ed.set_water(m, **given))
    return {"project_id": handle.id, "settings": ogr_file.water_dict(m.water)}


@OPERATIONS.operation("water_grid_set", toolset="water", mutates=True)
def water_grid_set(ws, project_id: Optional[str] = None, points_xyv: Optional[list] = None,
                   kind: Optional[str] = None, interpolation: Optional[str] = None) -> dict:
    """Set the grid of pressures of the model, or change it: its points
    ([[x, y, value], ...]), what the values are (kind "total_head",
    "pressure_head" or "pore_pressure", kPa) and the interpolation ("tps",
    the thin plate spline, which reproduces a plane exactly; or "idw",
    inverse distance). The grid governs every material that does not switch
    it off (hydraulic_set use_grid) but those of Ru and of a constant u; a
    water table cuts it to 0 above itself. Suction is cut to 0."""
    k = None if kind is None else coerce_value(kind, str, "kind")
    if k is not None and k not in md.GRID_KINDS:
        raise unknown("kind", k, list(md.GRID_KINDS))
    i = None if interpolation is None else coerce_value(interpolation, str, "interpolation")
    if i is not None and i not in md.GRID_INTERPOLATIONS:
        raise unknown("interpolation", i, list(md.GRID_INTERPOLATIONS))
    pts = None
    if points_xyv is not None:
        if not isinstance(points_xyv, list):
            raise InvalidArgument(say("fem.water.grid_points"))
        pts = []
        for p in points_xyv:
            if not (isinstance(p, (list, tuple)) and len(p) == 3):
                raise InvalidArgument(say("fem.water.grid_points"))
            pts.append(tuple(coerce_value(v, float, "points_xyv") for v in p))
    handle, m = edit(ws, project_id, say("fem.step.water_grid_set"),
                     lambda m: ed.set_water_grid(m, pts, k, i))
    return {"project_id": handle.id, "settings": ogr_file.water_dict(m.water)}


@OPERATIONS.operation("water_grid_delete", toolset="water", mutates=True)
def water_grid_delete(ws, project_id: Optional[str] = None) -> dict:
    """Delete the grid of pressures of the model."""
    handle, _m = edit(ws, project_id, say("fem.step.water_grid_delete"),
                      lambda m: ed.set_water_grid(m, delete=True))
    return {"project_id": handle.id}


@OPERATIONS.operation("consolidation_results", toolset="results")
def consolidation_results(ws, project_id: Optional[str] = None,
                          allow_invalid: bool = False) -> dict:
    """The coupling to the pore water, stage by stage (spec 019; spec 041,
    D7), of the stages that have it: how long it lasted (s; 0, an instant),
    theta, how many elements were coupled, the largest excess at a node at its
    end (kPa, its absolute value) and its degree of consolidation ``degree``,
    U = 1 - (the integral of the excess over the coupled ground at its end) /
    (that at the start of the stage ``since``, the first of the
    consolidations in a row it belongs to). It is that of the dissipation,
    not of the settlement; None for an instant, and where ``since`` starts
    without excess. With excesses of both signs, or with loads that go in
    along the way, it may leave 0 to 1."""
    from .results import _results_of
    _handle, opened, r, _views = _results_of(ws, project_id, allow_invalid)
    out = []
    for k in range(r.n_stages):
        c = r.consolidation(k)
        if c is None:
            continue
        nodes, _points = r.excess(k)
        out.append({"stage": r.stage_info(k)["id"], "duration": c["duration"],
                    "theta": c["theta"], "coupled": c["coupled"],
                    "excess": float(np.nanmax(np.abs(nodes))) if len(nodes) else 0.0,
                    "degree": c["degree"],
                    "since": None if c["since"] is None else r.stage_info(c["since"])["id"]})
    return {"state": opened.status, "units": {"duration": "s", "excess": "kPa"}, "stages": out}
