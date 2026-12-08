# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The operations of the flow of a model (spec 017, D5, D8, D9, D11, D13): the
hydraulic property of a material, the conditions of the flow, its settings
and the discharge sections. Each one is an undo step. A material takes its
pore pressure from the flow with ``hydraulic_set`` (method "fem").

Units: Ks in m/s, heads in m, a flow at a vertex in m3/s per metre (of the
whole ring in axisymmetry), an infiltration in m/s (positive into the
ground), suctions in kPa (or m of water for Gardner and van Genuchten, as the
core writes them).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from typing import Optional

from ogr_core.api import InvalidArgument, unknown
from ogr_core.api.coerce import coerce_value, points

from ...model import ogr_file, stages
from ...model import edit as ed
from ...model import model as md
from ..messages import say
from ..registry import OPERATIONS
from ..workspace import edit
from .model import _stage_id, _where

#: the numbers of a hydraulic property ``hydraulic_property_set`` takes
_NUMBERS = ("ks", "k2_k1", "angle", "kr_min", "bc_lambda", "bc_psi_b", "fx_a", "fx_b", "fx_c",
            "gardner_a", "gardner_n", "vg_alpha", "vg_n", "vg_m")


@OPERATIONS.operation("hydraulic_property_set", toolset="water", mutates=True)
def hydraulic_property_set(ws, material: str, project_id: Optional[str] = None,
                           ks: Optional[float] = None, k2_k1: Optional[float] = None,
                           angle: Optional[float] = None, model: Optional[str] = None,
                           kr_min: Optional[float] = None, bc_lambda: Optional[float] = None,
                           bc_psi_b: Optional[float] = None, fx_a: Optional[float] = None,
                           fx_b: Optional[float] = None, fx_c: Optional[float] = None,
                           gardner_a: Optional[float] = None, gardner_n: Optional[float] = None,
                           vg_alpha: Optional[float] = None, vg_n: Optional[float] = None,
                           vg_m: Optional[float] = None, user_curve: Optional[list] = None,
                           clear: bool = False) -> dict:
    """The hydraulic property of a material for the flow: Ks (m/s, no
    default), K2/K1 (1) and the angle of K1 from x (degrees, anticlockwise,
    0), the permeability function k(psi) ``model`` ("constant", the default:
    above the free surface the soil conducts with Ks; "brooks_corey" with
    bc_lambda and bc_psi_b in kPa; "fredlund_xing" with fx_a in kPa, fx_b and
    fx_c; "gardner" with gardner_a and gardner_n, suction in m; "van_genuchten"
    with vg_alpha in 1/m, vg_n and vg_m, none for 1 - 1/n; "user" with
    user_curve [[suction kPa, k m/s], ...], its first point is Ks) and its
    floor kr_min (1e-6). Another function clears the parameters it does not
    read. ``clear``: the material has no hydraulic property any more."""
    mat = coerce_value(material, str, "material")
    args = dict(ks=ks, k2_k1=k2_k1, angle=angle, kr_min=kr_min, bc_lambda=bc_lambda,
                bc_psi_b=bc_psi_b, fx_a=fx_a, fx_b=fx_b, fx_c=fx_c, gardner_a=gardner_a,
                gardner_n=gardner_n, vg_alpha=vg_alpha, vg_n=vg_n, vg_m=vg_m)
    changes = {k: coerce_value(v, float, k) for k, v in args.items() if v is not None}
    if model is not None:
        name = coerce_value(model, str, "model")
        if name not in md.K_PSI_MODELS:
            raise unknown("permeability function", name, list(md.K_PSI_MODELS))
        changes["model"] = name
    if user_curve is not None:
        pts = points(user_curve, "user_curve")
        changes["user_curve"] = tuple((float(a), float(b)) for a, b in pts)
    wipe = coerce_value(clear, bool, "clear")
    if wipe and changes:
        raise InvalidArgument(say("fem.flow.clear_alone"))
    handle, m = edit(ws, project_id, say("fem.step.hydraulic_property"),
                     lambda m: ed.set_material_hydraulic(m, mat, wipe, **changes))
    return {"project_id": handle.id, "material": mat,
            "hydraulic": ogr_file.hydraulic_dict(m.material(mat).hydraulic)}


@OPERATIONS.operation("flow_condition_set", toolset="water", mutates=True)
def flow_condition_set(ws, kind: str, project_id: Optional[str] = None,
                       boundary: Optional[str] = None, start: Optional[list] = None,
                       end: Optional[list] = None, vertex: Optional[list] = None,
                       value: Optional[float] = None, seepage_face: bool = False,
                       name: str = "", condition: Optional[int] = None) -> dict:
    """A condition of the flow on a stretch of a boundary or at a vertex,
    acting in every stage with the same value: "total_head" (m),
    "pressure_head" (m), "zero_pressure", "nodal_flow" (at a vertex, m3/s per
    metre, positive into the ground), "infiltration" (on a stretch, m/s,
    positive into the ground) or "unknown" (a seepage face: P = 0 or Q = 0).
    ``seepage_face`` on a flux: the head of its nodes may not rise above
    their elevation (unmarked by default). A boundary without a condition is
    impermeable. With ``condition`` (its index), that one is changed
    instead, keeping the stages it acts in."""
    if kind not in md.FLOW_KINDS:
        raise unknown("flow condition kind", kind, list(md.FLOW_KINDS))
    span, v = _where(boundary, start, end, vertex)
    val = None if value is None else coerce_value(value, float, "value")
    if kind in md.FLOW_VALUED and val is None:
        raise InvalidArgument(say("fem.flow.value", kind=kind))
    if kind not in md.FLOW_VALUED and val is not None:
        raise InvalidArgument(say("fem.flow.no_value", kind=kind))
    face = coerce_value(seepage_face, bool, "seepage_face")
    out: dict = {}

    def change(m):
        if condition is None:
            out["condition"] = len(m.flow_conditions)
            return ed.add_flow_condition(m, kind, span, v, val, face, name)
        k = coerce_value(condition, int, "condition")
        out["condition"] = k
        old = m.flow_conditions[k] if 0 <= k < len(m.flow_conditions) else None
        n = len(m.stages)
        active = old.active if old is not None else (True,) * n
        return ed.set_flow_condition(m, k, kind=kind, span=span, vertex=v, active=active,
                                     values=(val,) * n if val is not None else (),
                                     seepage_face=face, name=name)

    handle, _m = edit(ws, project_id, say("fem.step.flow_condition_set"), change)
    return {"project_id": handle.id, "condition": out["condition"]}


@OPERATIONS.operation("flow_condition_delete", toolset="water", mutates=True)
def flow_condition_delete(ws, condition: int, project_id: Optional[str] = None) -> dict:
    """Delete a condition of the flow, by its index."""
    k = coerce_value(condition, int, "condition")
    handle, _m = edit(ws, project_id, say("fem.step.flow_condition_delete"),
                      lambda m: ed.delete_flow_condition(m, k))
    return {"project_id": handle.id, "deleted": k}


@OPERATIONS.operation("flow_condition_stage", toolset="water", mutates=True)
def flow_condition_stage(ws, condition: int, stage: str, project_id: Optional[str] = None,
                         active: Optional[bool] = None, value: Optional[float] = None,
                         this_stage_only: bool = False) -> dict:
    """A condition of the flow acting or not, and its value, from ``stage``
    on (or in it only)."""
    k = coerce_value(condition, int, "condition")
    only = coerce_value(this_stage_only, bool, "this_stage_only")
    on = None if active is None else coerce_value(active, bool, "active")
    val = None if value is None else coerce_value(value, float, "value")

    def change(m):
        return stages.set_flow_condition_stage(m, k, _stage_id(m, stage), on, val, only)

    handle, _m = edit(ws, project_id, say("fem.step.flow_condition_stage"), change)
    return {"project_id": handle.id, "condition": k, "stage": stage}


@OPERATIONS.operation("flow_settings", toolset="water", mutates=True)
def flow_settings(ws, project_id: Optional[str] = None, tolerance: Optional[float] = None,
                  max_iterations: Optional[int] = None, relaxation: Optional[float] = None,
                  max_switches: Optional[int] = None, core_switches: bool = False) -> dict:
    """The settings of the flow: the tolerance on the change of the heads
    (m, 1e-4), the passes of the Picard loop (200), its relaxation (0.05 to
    1, 0.5) and how many times a node of a seepage face may switch
    (``core_switches``: the core's, max(25, ceil(10/w)), the default).
    Without arguments it changes nothing and returns them."""
    given = {k: coerce_value(v, int if k in ("max_iterations", "max_switches") else float, k)
             for k, v in (("tolerance", tolerance), ("max_iterations", max_iterations),
                          ("relaxation", relaxation), ("max_switches", max_switches))
             if v is not None}
    if coerce_value(core_switches, bool, "core_switches"):
        if "max_switches" in given:
            raise InvalidArgument(say("fem.flow.switches_twice"))
        given["max_switches"] = None
    handle, m = edit(ws, project_id, say("fem.step.flow_settings"),
                     lambda m: ed.set_flow(m, **given))
    return {"project_id": handle.id,
            "settings": {k: getattr(m.flow, k) for k in ogr_file.FLOW_KEYS}}


@OPERATIONS.operation("discharge_section_set", toolset="water", mutates=True)
def discharge_section_set(ws, project_id: Optional[str] = None,
                          vertices: Optional[list] = None, name: Optional[str] = None,
                          section: Optional[int] = None) -> dict:
    """Add a discharge section ([[x, y], ...], a polyline out of the mesh
    across which the flow is integrated, positive to the left of the way it
    is drawn) or change one (``section``, its index)."""
    vs = None if vertices is None else points(vertices, "vertices")
    n = None if name is None else coerce_value(name, str, "name")
    out: dict = {}

    def change(m):
        if section is None:
            if vs is None:
                raise InvalidArgument(say("fem.flow.section_vertices"))
            out["section"] = len(m.discharge_sections)
            return ed.add_discharge_section(m, vs, n or "")
        k = coerce_value(section, int, "section")
        out["section"] = k
        return ed.set_discharge_section(m, k, vs, n)

    handle, _m = edit(ws, project_id, say("fem.step.discharge_section_set"), change)
    return {"project_id": handle.id, "section": out["section"]}


@OPERATIONS.operation("discharge_section_delete", toolset="water", mutates=True)
def discharge_section_delete(ws, section: int, project_id: Optional[str] = None) -> dict:
    """Delete a discharge section, by its index."""
    k = coerce_value(section, int, "section")
    handle, _m = edit(ws, project_id, say("fem.step.discharge_section_delete"),
                      lambda m: ed.delete_discharge_section(m, k))
    return {"project_id": handle.id, "deleted": k}
