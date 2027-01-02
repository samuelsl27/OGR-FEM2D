# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The operations of the flow of a model (spec 017, D5, D8, D9, D11, D13): the
hydraulic property of a material, the conditions of the flow, its settings
and the discharge sections. Each one is an undo step. A material takes its
pore pressure from the flow with ``hydraulic_set`` (method "fem").

Units: Ks in m/s, heads in m, a flow at a vertex in m3/s per metre (of the
whole ring in axisymmetry), an infiltration in m/s (positive into the
ground), suctions in kPa (or m of water for Gardner and van Genuchten, as the
core writes them).

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Optional

import numpy as np
from ogr_core.api import InvalidArgument, unknown
from ogr_core.api.coerce import coerce_value, point, points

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
                           wc_sat: Optional[float] = None, wc_res: Optional[float] = None,
                           wc_alpha: Optional[float] = None, wc_n: Optional[float] = None,
                           mv: Optional[float] = None, clear: bool = False,
                           mv_source: Optional[str] = None) -> dict:
    """The hydraulic property of a material for the flow: Ks (m/s, no
    default), K2/K1 (1) and the angle of K1 from x (degrees, anticlockwise,
    0), the permeability function k(psi) ``model`` ("constant", the default:
    above the free surface the soil conducts with Ks; "brooks_corey" with
    bc_lambda and bc_psi_b in kPa; "fredlund_xing" with fx_a in kPa, fx_b and
    fx_c; "gardner" with gardner_a and gardner_n, suction in m; "van_genuchten"
    with vg_alpha in 1/m, vg_n and vg_m, none for 1 - 1/n; "user" with
    user_curve [[suction kPa, k m/s], ...], its first point is Ks) and its
    floor kr_min (1e-6). Another function clears the parameters it does not
    read. The retention of van Genuchten (1980; spec 018), for a transient
    flow or a chi: wc_sat (theta_s), wc_res (theta_r), and wc_alpha (1/m)
    and wc_n of its own when the function is not "van_genuchten" (with it,
    vg_alpha, vg_n and vg_m are the retention's); mv (1/kPa), the
    coefficient of volume compressibility of a transient (Ss = gamma_w mv),
    or ``mv_source`` "elasticity", which takes it from the material: 1/E_oed
    + n/K_w (spec 041, D5; refused when its stiffness changes with the stress
    or the depth; "given" by default). None of them has a default; without the
    retention a material of a transient must stay saturated. ``clear``: the material has no hydraulic
    property any more."""
    mat = coerce_value(material, str, "material")
    args = dict(ks=ks, k2_k1=k2_k1, angle=angle, kr_min=kr_min, bc_lambda=bc_lambda,
                bc_psi_b=bc_psi_b, fx_a=fx_a, fx_b=fx_b, fx_c=fx_c, gardner_a=gardner_a,
                gardner_n=gardner_n, vg_alpha=vg_alpha, vg_n=vg_n, vg_m=vg_m, wc_sat=wc_sat,
                wc_res=wc_res, wc_alpha=wc_alpha, wc_n=wc_n, mv=mv)
    changes = {k: coerce_value(v, float, k) for k, v in args.items() if v is not None}
    if model is not None:
        name = coerce_value(model, str, "model")
        if name not in md.K_PSI_MODELS:
            raise unknown("permeability function", name, list(md.K_PSI_MODELS))
        changes["model"] = name
    if mv_source is not None:
        name = coerce_value(mv_source, str, "mv_source")
        if name not in md.MV_SOURCES:
            raise unknown("source of mv", name, list(md.MV_SOURCES))
        changes["mv_source"] = name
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
                  max_switches: Optional[int] = None, core_switches: bool = False,
                  transient: Optional[bool] = None, initial: Optional[str] = None,
                  initial_pressure_head: Optional[float] = None,
                  time_steps: Optional[int] = None,
                  step_iterations: Optional[int] = None,
                  initial_surface: Optional[str] = None) -> dict:
    """The settings of the flow: the tolerance on the change of the heads
    (m, 1e-4), the passes of the Picard loop (200), its relaxation (0.05 to
    1, 0.5) and how many times a node of a seepage face may switch
    (``core_switches``: the core's, max(25, ceil(10/w)), the default). The
    transient flow (spec 018): ``transient`` (false: each stage is a
    steady flow; true: each stage evolves over its time, stage_time's, from
    the head at the end of the stage before), ``initial``, the field it
    starts from ("steady", the steady flow of the conditions of the first
    stage, the default; "pressure_head", a uniform
    ``initial_pressure_head`` in m; or "water_table", the head of the water
    table ``initial_surface``, which must cover the flow), ``time_steps`` of a stage (0: the
    core's automatic number) and ``step_iterations``, the Picard passes of
    a time step (30). Every material of a transient needs its mv, and its
    retention unless it stays saturated (hydraulic_property_set). Without arguments it changes nothing
    and returns them."""
    ints = ("max_iterations", "max_switches", "time_steps", "step_iterations")
    given = {k: coerce_value(v, int if k in ints else float, k)
             for k, v in (("tolerance", tolerance), ("max_iterations", max_iterations),
                          ("relaxation", relaxation), ("max_switches", max_switches),
                          ("initial_pressure_head", initial_pressure_head),
                          ("time_steps", time_steps), ("step_iterations", step_iterations))
             if v is not None}
    if transient is not None:
        given["transient"] = coerce_value(transient, bool, "transient")
    if initial is not None:
        name = coerce_value(initial, str, "initial")
        if name not in md.FLOW_INITIALS:
            raise unknown("initial field", name, list(md.FLOW_INITIALS))
        given["initial"] = name
        if name != "pressure_head" and "initial_pressure_head" not in given:
            given["initial_pressure_head"] = None
        if name != "water_table":
            given["initial_surface"] = None
    if initial_surface is not None:
        given["initial_surface"] = coerce_value(initial_surface, str, "initial_surface")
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


# ------------------------------------------------------------- the results
def _flow_view(ws, project_id, stage, allow_invalid):
    """(opened, the stage's id, its FlowView) of the results of a model."""
    from ...results import flow as rflow
    from .results import _results_of, _view
    handle, opened, r, views = _results_of(ws, project_id, allow_invalid)
    view = _view(r, views, stage)
    try:
        return opened, view.info["id"], rflow.FlowView(r, view.stage)
    except ValueError:
        raise InvalidArgument(say("fem.flow.no_flow", stage=view.info["id"])) from None


def _summary(fv, m) -> dict:
    """What a stage's flow says: how it was solved, its notes, the balance,
    the seepage face and the flux of every discharge section of the model."""
    d, b = fv.data, fv.balance()
    head = d["head"][~np.isnan(d["head"])]
    return {"converged": bool(d["converged"]), "iterations": int(d["iterations"]),
            "solved_in": int(d["solved_in"]),
            "head": [float(head.min()), float(head.max())] if len(head) else None,
            "balance": {"in_by_heads": b.head_in, "out_by_heads": b.head_out,
                        "in_applied": b.applied_in, "out_applied": b.applied_out,
                        "inflow": b.inflow, "outflow": b.outflow, "imbalance": b.imbalance},
            "seepage_face": [list(p) for p in fv.seepage_nodes()],
            "sections": [{"name": s.name, "flux": fv.section(s.vertices)}
                         for s in (m.discharge_sections if m is not None else ())],
            "notes": d["notes"]}


@OPERATIONS.operation("flow_results", toolset="results")
def flow_results(ws, project_id: Optional[str] = None, stage: Optional[str] = None,
                 allow_invalid: bool = False) -> dict:
    """The flow of a stage of the results (spec 017): whether it converged,
    its passes, the stage it was solved in (a stage with the data of the one
    before takes its result), the range of the total head (m), the balance
    (m3/s per metre: what enters by the nodes of given head and by the
    fluxes applied, what leaves, and the imbalance), the nodes of the seepage
    face held at P = 0, the flux across every discharge section of the model
    (positive to the left of the way it is drawn) and its notes (the
    conditions ignored, the suction cut, the total heads above the ground
    where no water table ponds, the warnings of the solver; in a transient,
    spec 018: the time of the stage, its time steps and dt, the water stored
    at its end and its change in the stage, the suction taken by a chi)."""
    opened, sid, fv = _flow_view(ws, project_id, stage, allow_invalid)
    with ws.reading(ws.get(project_id).id, "results") as held:
        m = held.model
    return {"state": opened.status, "stage": sid,
            "units": {"head": "m", "flux": "m3/s per metre"}, **_summary(fv, m)}


@OPERATIONS.operation("flow_section", toolset="results")
def flow_section(ws, vertices: list, project_id: Optional[str] = None,
                 stage: Optional[str] = None, allow_invalid: bool = False) -> dict:
    """The flux across a polyline ([[x, y], ...]) in a stage, m3/s per
    metre, positive to the left of the way it is drawn: exact with the
    velocity constant in every triangle of the flow."""
    pts = points(vertices, "vertices")
    opened, sid, fv = _flow_view(ws, project_id, stage, allow_invalid)
    return {"state": opened.status, "stage": sid, "unit": "m3/s per metre",
            "flux": fv.section(pts)}


@OPERATIONS.operation("flow_lines", toolset="results")
def flow_lines(ws, project_id: Optional[str] = None, stage: Optional[str] = None,
               points_xy: Optional[list] = None, count: Optional[int] = None,
               allow_invalid: bool = False) -> dict:
    """The flow lines of a stage: through each point of ``points_xy``, or
    ``count`` of them started across the mean flow (one of the two). Each,
    a list of points, straight in every triangle."""
    if (points_xy is None) == (count is None):
        raise InvalidArgument(say("fem.flow.lines"))
    opened, sid, fv = _flow_view(ws, project_id, stage, allow_invalid)
    if points_xy is not None:
        if not isinstance(points_xy, list) or not points_xy:
            raise InvalidArgument(say("fem.flow.lines"))
        found = fv.lines([point(p, "points_xy") for p in points_xy])
    else:
        found = fv.many_lines(coerce_value(count, int, "count"))
    return {"state": opened.status, "stage": sid,
            "lines": [[[float(x), float(y)] for x, y in line] for line in found],
            "free_surface": [[list(a), list(b)] for a, b in fv.free_surface()]}


@OPERATIONS.operation("flow_run", toolset="water")
def flow_run(ws, project_id: Optional[str] = None) -> dict:
    """Solve the flow of every stage of the model alone, without the
    analysis of the stresses and without writing its results, and say what
    it gave (spec 017, D13): per stage what flow_results says. The fields
    of the flow are drawn from the results of the calculation
    (analysis_run), which always solves it first."""
    from ...model import flow as fl
    from ...model import translate
    from ...results import flow as rflow
    handle = ws.get(project_id)
    with ws.reading(handle.id, "flow") as held:
        m = held.model
    try:
        ctx = translate.context(m)
        index = {x.id: k for k, x in enumerate(m.materials)}
        flows = fl.stage_flows(ctx, lambda k: ctx.element_materials(k, index))
    except md.ModelError as err:
        raise InvalidArgument(say("fem.flow.refused", what=str(err))) from None
    n_nodes = len(m.mesh.nodes)
    out = []
    for k, sf in sorted(flows.items()):
        data = rflow.as_stored(sf, n_nodes, m)
        fv = rflow.FlowView(None, k, data, m.mesh.nodes, [0] * len(m.mesh.elements))
        out.append({"stage": m.stages[k].id, **_summary(fv, m)})
    return {"project_id": handle.id, "units": {"head": "m", "flux": "m3/s per metre"},
            "stages": out}
