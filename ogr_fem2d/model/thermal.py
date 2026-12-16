# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The thermal analysis of the model (spec 029, part B): the rules of
``Model.thermal``, its conditions and its sections, and the translation of
every stage to the engine's thermal solver (``engine/reference/thermal.py``,
docs/motor/termico.md).

What each thing of the model becomes, stage by stage (``stages``):

* **the domain** (D4) is the active elements of the stage's mesh, with all
  their nodes; **the copies of a node that a joint splits are one node** of
  the heat (the joint does not insulate: that is spec 030): every copy is
  replaced by its original in the elements, and takes its temperature
  back. The own nodes of a liner have no temperature (NaN);
* **the material of every active element in the stage** (spec 012, D3)
  gives its thermal property: k1 (or its table), k2/k1, the angle, rho c
  and the source. An active material without a conductivity refuses the
  stage, naming it (no default: D10); in a transient, so does one without
  its heat capacity;
* **the conditions** (D13, D14), as those of the flow (spec 017, D5): a
  temperature on a span gives the corner and mid-side nodes of its segments;
  at a vertex, its node (and its copies). A vertex rules over a span at its
  node; two different temperatures at one node on one level are an error
  that names both, unless a vertex settles that node (two spans that meet
  at a corner). A flux along a span and a convection go on the sides of
  the mesh along it (corner, mid-side, corner), a nodal flux at the node of
  its vertex (the whole ring in axisymmetry, as a point load: spec 002, D2).
  A condition with a function of time (D8) is its value of the stage times
  the function at t. A condition whose nodes the domain of the stage does
  not have is said and left out; **a boundary with no condition is
  adiabatic**, and that is said;
* **the time** (D16): a steady stage is solved at the time of the stage
  (``Stage.time``, 0 when not given: the functions are read there); in a
  transient, stage k goes from t(k - 1) (0 for the first) to t(k), with the
  steps and the growth of the settings, from the temperatures at the end of
  the stage before; the first from its initial field (D6): uniform (the
  model's temperature, or that of each material that gives its own; a node
  between two such materials takes their mean), or the steady state of the
  conditions of the first stage at t = 0. In a transient the active
  elements do not change from one stage to the next (D16);
* **the history points** of the model (spec 028, D22; D20) keep their
  temperature at every step of a transient (once in a steady stage): NaN
  where the domain of the stage is not;
* **the heat the water carries** (spec 034): with ``advection`` on, every
  stage of the heat takes the Darcy velocity of the flow of the same stage
  (spec 017; with a transient flow, the one at the end of the stage, which
  is what the core gives: D5) at every integration point of its elements,
  that of the triangle of the flow that holds the point (the four of a
  six-node triangle). A stage without its flow, or an element of the heat
  that the flow does not have, refuses the stage (D7: the setting would do
  nothing).

Units: SI (D12), as the engine takes them: m, s, C, W, J.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

from ..engine.model import Problem
from ..engine.reference import freezing as fz
from ..engine.reference import loads
from ..engine.reference import thermal as th
from ..engine.reference.dynamics import SHAPES
from . import model as md

#: the adiabatic boundary, said with every result (rule 12)
ADIABATIC = "every part of the boundary without a thermal condition is adiabatic (no heat crosses it)"


def enabled(m: md.Model) -> bool:
    return bool(m.thermal.enabled)


def condition_name(m: md.Model, k: int) -> str:
    c = m.thermal_conditions[k]
    return f"thermal condition {k}" + (f" ({c.name})" if c.name else "")


# ------------------------------------------------------------------- the rules
def property_problems(p) -> list[str]:
    """What is wrong with a thermal property (D9, D10)."""
    if not isinstance(p, md.ThermalProperty):
        return [f"{p!r} is not a thermal property"]
    finite = md._finite
    out = []
    if p.conductivity is not None and not (finite(p.conductivity) and p.conductivity > 0.0):
        out.append(f"the conductivity {p.conductivity!r} is not > 0 (W/m/C)")
    if not (finite(p.ratio) and p.ratio > 0.0):
        out.append(f"the ratio k2/k1 {p.ratio!r} is not > 0")
    if not finite(p.angle):
        out.append(f"the angle of k1 {p.angle!r} is not a finite number")
    if not isinstance(p.table, tuple) or any(
            not (isinstance(r, tuple) and len(r) == 2 and finite(*r) and r[1] > 0.0)
            for r in p.table):
        out.append("the table is rows (T, k1) of finite numbers with k1 > 0")
    elif any(b[0] <= a[0] for a, b in zip(p.table, p.table[1:])):
        out.append("the temperatures of the table increase")
    if p.capacity is not None and not (finite(p.capacity) and p.capacity > 0.0):
        out.append(f"the heat capacity {p.capacity!r} is not > 0 (J/m3/C)")
    if not finite(p.source):
        out.append(f"the source {p.source!r} is not a finite number (W/m3)")
    if p.initial is not None and not finite(p.initial):
        out.append(f"the initial temperature {p.initial!r} is not a finite number")
    if not finite(p.expansion):
        out.append(f"the thermal expansion {p.expansion!r} is not a finite number (1/C; "
                   "spec 030)")
    if p.freezing is not None:
        out += freezing_problems(p.freezing)
        if isinstance(p.freezing, md.FreezingWater):
            if p.freezing.law and (p.conductivity is not None or p.table):
                out.append("the law of the water gives the conductivity: the conductivity "
                           "and the table of the property would do nothing (rule 7)")
            if p.freezing.capacity == "components" and p.capacity is not None:
                out.append("the capacity by components gives the heat capacity: that of the "
                           "property would do nothing (rule 7)")
    return out


# ------------------------------------------------------------- the water that freezes
#: what goes with every result of a model whose water freezes (spec 033, rule 12)
FREEZING_METHOD = ("the water that freezes is solved in enthalpy, h = C_T (T - T_ref) + rho_w L "
                   "theta f, T_ref = 0 C, by implicit Euler with the lumped capacity and NCZ "
                   "(Tubini, Gruber and Rigon 2021): the energy is conserved whatever the step "
                   "(spec 033, D3-D5)")


def freezing_problems(w) -> list[str]:
    """What is wrong with the water of a material (spec 033, D14)."""
    if not isinstance(w, md.FreezingWater):
        return [f"{w!r} is not the water that freezes"]
    out = []
    finite = md._finite
    for name, choices in (("curve", md.FREEZING_CURVES), ("capacity", md.FREEZING_CAPACITIES),
                          ("law", md.FREEZING_LAWS), ("texture", md.FREEZING_TEXTURES),
                          ("dry", md.FREEZING_DRY)):
        if getattr(w, name) not in choices:
            out.append(f"the {name} {getattr(w, name)!r} of the water is not one of {choices}")
    if out:
        return out
    if w.porosity is None or w.content is None:
        return ["the water that freezes needs its porosity and its water content (no default: "
                "spec 033, D10)"]
    if w.capacity == "components" and w.solid_heat is None:
        out.append("the capacity by components needs the heat of the solids c_s (J/kg/C; "
                   "spec 033, D7)")
    if w.capacity == "components" and w.dry_density is None:
        out.append("the capacity by components needs the dry density (kg/m3; spec 033, D7)")
    if w.law == "johansen" and w.dry == "natural" and w.dry_density is None:
        out.append("Johansen's natural dry soil needs the dry density (kg/m3; spec 033, D9)")
    if w.capacity == "constant" and w.solid_heat is not None:
        out.append("the heat of the solids goes with the capacity by components only (rule 7)")
    if w.law != "johansen" and (w.texture, w.dry) != ("coarse", "natural"):
        out.append("the texture and the dry soil are Johansen's (rule 7)")
    if w.law != "cote_konrad" and any(v is not None for v in (w.kappa_unfrozen, w.kappa_frozen,
                                                              w.chi, w.eta)):
        out.append("kappa, chi and eta are Côté and Konrad's (rule 7)")
    if not w.law and (w.solid_conductivity is not None or w.quartz is not None):
        out.append("the conductivity of the particles and the quartz go with a law of "
                   "conductivity (rule 7)")
    if w.curve != "anderson_tice" and w.surface is not None:
        out.append("the specific surface is Anderson and Tice's curve's (rule 7)")
    if w.curve != "linear" and w.solidus is not None:
        out.append("the solidus is the linear curve's (rule 7)")
    if w.curve != "exponential" and w.width is not None:
        out.append("the width is the exponential curve's (rule 7)")
    if w.curve != "table" and w.table:
        out.append("the table of the unfrozen fraction is the table curve's (rule 7)")
    if not finite(w.liquidus) or not finite(w.residual):
        out.append("the liquidus and the residual fraction are finite numbers")
    if out:
        return out
    return engine_water(w).problems()


def engine_water(w: md.FreezingWater) -> fz.Water:
    """The engine's ``Water`` of a material's water (rule 11)."""
    curve = fz.Curve(w.curve, float(w.liquidus),
                     None if w.solidus is None else float(w.solidus),
                     None if w.width is None else float(w.width), float(w.residual),
                     tuple((float(a), float(b)) for a, b in w.table),
                     None if w.surface is None else float(w.surface))
    law = None
    if w.law:
        law = fz.Law(w.law, w.solid_conductivity, w.texture, w.dry, w.kappa_unfrozen,
                     w.kappa_frozen, w.chi, w.eta, w.quartz)
    return fz.Water(float(w.porosity), float(w.content),
                    0.0 if w.dry_density is None else float(w.dry_density), curve,
                    bool(w.latent),
                    float(w.solid_heat) if w.capacity == "components" else None, law)


def constants(s: md.ThermalSettings) -> fz.Constants:
    return fz.Constants(float(s.water_density), float(s.latent_heat), float(s.water_heat),
                        float(s.ice_heat), float(s.water_conductivity),
                        float(s.ice_conductivity))


def freezes(m: md.Model) -> bool:
    """Whether some material of a model with the thermal analysis has water
    that freezes (spec 033)."""
    return enabled(m) and any(getattr(x, "thermal", None) is not None
                              and x.thermal.freezing is not None for x in m.materials)


def freezing_notes(m: md.Model) -> dict:
    """What goes with the result of a model whose water freezes (rule 12)."""
    s = m.thermal
    out = {"method": FREEZING_METHOD, "reference_temperature": fz.T_REF,
           "constants": {k: float(getattr(s, k)) for k in (
               "water_density", "latent_heat", "water_heat", "ice_heat", "water_conductivity",
               "ice_conductivity")},
           "materials": {}}
    for x in m.materials:
        w = getattr(x.thermal, "freezing", None) if x.thermal is not None else None
        if w is None:
            continue
        out["materials"][x.id] = {
            "porosity": w.porosity, "content": w.content, "dry_density": w.dry_density,
            "curve": w.curve, "liquidus": w.liquidus, "solidus": w.solidus, "width": w.width,
            "residual": w.residual, "table": [list(r) for r in w.table], "latent": w.latent,
            "capacity": w.capacity, "solid_heat": w.solid_heat, "law": w.law or "property",
            **({"solid_conductivity": w.solid_conductivity, "quartz": w.quartz} if w.law
               else {}),
            **({"surface": w.surface} if w.curve == "anderson_tice" else {}),
            **({"texture": w.texture, "dry": w.dry} if w.law == "johansen" else {}),
            **({"kappa_unfrozen": w.kappa_unfrozen, "kappa_frozen": w.kappa_frozen,
                "chi": w.chi, "eta": w.eta} if w.law == "cote_konrad" else {})}
    return out


def problems(m: md.Model) -> list[tuple[str, str]]:
    """(where, why) of every problem of the thermal analysis. What is
    defined is checked always; what only the calculation needs (the
    conductivity of a material, the initial temperature, the times), when it
    is done (``stages``)."""
    out: list[tuple[str, str]] = []
    add = lambda where, why: out.append((where, why))
    finite = md._finite
    s = m.thermal
    n = len(m.stages)
    if not isinstance(s, md.ThermalSettings):
        add("thermal settings", f"{s!r} is not the thermal settings")
        return out
    for name in ("enabled", "transient", "lumped", "advection"):
        if not isinstance(getattr(s, name), bool):
            add("thermal settings", f"{name} is true or false")
    if s.initial not in md.THERMAL_INITIALS:
        add("thermal settings", f"the initial field {s.initial!r} is not one of "
                                f"{md.THERMAL_INITIALS}")
    if s.initial_temperature is not None and not finite(s.initial_temperature):
        add("thermal settings", f"the initial temperature {s.initial_temperature!r} is not a "
                                "finite number")
    if not (finite(s.theta) and 0.5 <= s.theta <= 1.0):
        add("thermal settings", f"theta {s.theta!r} is not in [1/2, 1] (D11)")
    if not (md._int(s.steps) and s.steps >= 1):
        add("thermal settings", f"the steps {s.steps!r} are not an integer >= 1")
    if not (finite(s.growth) and s.growth >= 1.0):
        add("thermal settings", f"the growth of the steps {s.growth!r} is not >= 1")
    if not (finite(s.tolerance) and s.tolerance > 0.0):
        add("thermal settings", f"the tolerance {s.tolerance!r} is not > 0 (C)")
    if not (md._int(s.max_iterations) and s.max_iterations >= 1):
        add("thermal settings", f"the passes {s.max_iterations!r} are not an integer >= 1")
    for name in ("water_density", "latent_heat", "water_heat", "ice_heat",
                 "water_conductivity", "ice_conductivity"):
        v = getattr(s, name)
        if not (finite(v) and v > 0.0):
            add("thermal settings", f"the constant {name} {v!r} is not > 0 (spec 033, D13)")
    for mat in m.materials:
        if getattr(mat, "thermal", None) is not None:
            where = f"material {mat.id!r}" + (f" ({mat.name})" if mat.name else "")
            for why in property_problems(mat.thermal):
                add(where, why)
    functions = {f.id for f in m.dynamics.functions}
    vertices = md._vertices(m)
    for k, c in enumerate(m.thermal_conditions):
        where = condition_name(m, k)
        if c.kind not in md.THERMAL_KINDS:
            add(where, f"kind {c.kind!r} is not one of {md.THERMAL_KINDS}")
            continue
        if (c.span is None) == (c.vertex is None):
            add(where, "goes on a span or at a vertex, one of the two")
        elif c.span is not None:
            b = m.boundary(c.span.boundary) if isinstance(c.span, md.Span) else None
            if b is None or md.span_indices(b, c.span) is None:
                add(where, "its span is not a stretch of a boundary of the model")
        elif c.vertex not in vertices:
            add(where, f"{c.vertex!r} is not a vertex of the model")
        if c.kind in (md.THERMAL_FLUX, md.THERMAL_CONVECTION) and c.span is None:
            add(where, f"a {c.kind} goes on a span (D14)")
        if c.kind == md.THERMAL_NODAL_FLUX and c.vertex is None:
            add(where, "a nodal flux goes at a vertex")
        if not md._per_stage(c.active, n, lambda v: isinstance(v, bool)):
            add(where, f"needs one active flag per stage ({n})")
        if not md._per_stage(c.values, n, lambda v: finite(v)):
            add(where, f"needs one value (a finite number) per stage ({n})")
        if c.kind == md.THERMAL_CONVECTION:
            if not (finite(c.h) and c.h >= 0.0):
                add(where, f"the coefficient h {c.h!r} is not >= 0 (W/m2/C)")
        elif c.h != 0.0:
            add(where, "only a convection has a coefficient h (rule 7)")
        if c.function is not None and c.function not in functions:
            add(where, f"the function of time {c.function!r} does not exist")
    for k, x in enumerate(m.heat_sections):
        where = f"heat section {k}" + (f" ({x.name})" if x.name else "")
        if not (isinstance(x.vertices, tuple) and len(x.vertices) >= 2
                and all(md._point(p) for p in x.vertices)):
            add(where, "needs two points or more, each two finite numbers")
    return out


# ------------------------------------------------------------------- a stage
@dataclass
class StageThermal:
    """The heat of a stage: the engine's result, the temperature of every
    node of the mesh (the copies of a joint with their original's; NaN out
    of the domain), the gradient and the flux of every element of the mesh
    at its centre (NaN where inactive), the history of the points, and what
    is said with it (``notes``)."""
    stage: int
    result: th.ThermalResult | None
    temperature: np.ndarray
    gradient: np.ndarray
    flux: np.ndarray
    times: np.ndarray
    history: np.ndarray
    notes: dict = field(default_factory=dict)
    #: (kxx, kyy, kxy) of every element of the mesh at its centre (NaN where inactive)
    tensors: np.ndarray | None = None
    #: (3, elements): the unfrozen fraction, the unfrozen water and the ice of every
    #: element at its centre (spec 033, D15; NaN without water or inactive); None
    #: when no material has water
    water: np.ndarray | None = None

    @property
    def converged(self) -> bool:
        return self.result is not None and self.result.converged


def _engine_function(m: md.Model, function_id):
    if function_id is None:
        return None
    return next(f for f in m.dynamics.functions if f.id == function_id).engine()


def _times(m: md.Model) -> list[float]:
    return [0.0 if s.time is None else float(s.time) for s in m.stages]


def _side_nodes(ctx, span, canon, domain) -> tuple[list[tuple[int, ...]], int]:
    """The sides of the mesh along a span (corner, mid-side, corner), by
    canonical nodes, those of the domain; and how many are out of it."""
    out, outside = [], 0
    for s in ctx.segments_of_span(span):
        for sides in ctx.mesh_boundary[s].sides:
            e, side = sides[0]
            el = ctx.mesh.elements[e]
            nodes = tuple(int(canon[el[i]]) for i in loads.side_nodes(len(el), side))
            if set(nodes) <= domain:
                out.append(nodes)
            else:
                outside += 1
    return out, outside


def _span_nodes(ctx, span) -> list[int]:
    from . import conditions
    return list(dict.fromkeys(n for s in ctx.segments_of_span(span)
                              for n in conditions.segment_nodes(ctx, s)))


def stage_conditions(ctx, k: int, canon, domain) -> tuple[tuple, tuple, tuple, tuple, list]:
    """(fixed, fluxes, side fluxes, convections, ignored) of stage ``k``
    (the module's notes), on canonical nodes. ModelError when two
    temperatures disagree at a node."""
    m = ctx.model
    stage = m.stages[k]
    fixed: dict[int, tuple[float, int]] = {}
    clashes: dict[str, dict[int, Problem]] = {"span": {}, "vertex": {}}
    fluxes, side_fluxes, convections, ignored = [], [], [], []
    for level in ("span", "vertex"):
        here: dict[int, tuple[float, int, object]] = {}
        problems = clashes[level]
        for i, c in enumerate(m.thermal_conditions):
            if not c.active[k] or (level == "span") != (c.span is not None):
                continue
            value, function = float(c.values[k]), _engine_function(m, c.function)
            if c.kind in (md.THERMAL_TEMPERATURE, md.THERMAL_NODAL_FLUX):
                nodes = (_span_nodes(ctx, c.span) if c.span is not None
                         else ctx.nodes_of(c.vertex))
                nodes = sorted({int(canon[n]) for n in nodes} & domain)
                if not nodes:
                    ignored.append(i)
                    continue
                if c.kind == md.THERMAL_NODAL_FLUX:
                    fluxes += [th.NodalFlux(n, value, function) for n in nodes]
                    continue
                for n in nodes:
                    old = here.get(n)
                    if old is not None and (old[0], old[2]) != (value, c.function):
                        problems[n] = (Problem(
                            "thermal", f"stage {stage.id!r}, {condition_name(m, old[1])} and "
                                       f"{condition_name(m, i)}",
                            f"ask the temperatures {old[0]} and {value} at the node at "
                            f"{tuple(ctx.mesh.nodes[n])}"))
                    here[n] = (value, i, c.function)
            else:
                sides, _out = _side_nodes(ctx, c.span, canon, domain)
                if not sides:
                    ignored.append(i)
                    continue
                if c.kind == md.THERMAL_FLUX:
                    side_fluxes += [th.SideFlux(s, value, function) for s in sides]
                else:
                    convections += [th.Convection(s, float(c.h), value, function) for s in sides]
        for n, (value, i, fid) in here.items():
            fixed[n] = (value, i, fid)
        if level == "vertex":
            # two spans that ask different temperatures where they meet: the vertex
            # there settles it (it rules over a span at its node)
            for n in here:
                clashes["span"].pop(n, None)
    found = list(clashes["span"].values()) + list(clashes["vertex"].values())
    if found:
        raise md.ModelError(found)
    out_fixed = tuple(th.Fixed(n, v, _engine_function(m, fid))
                      for n, (v, _i, fid) in sorted(fixed.items()))
    return out_fixed, tuple(fluxes), tuple(side_fluxes), tuple(convections), ignored


def _refuse(m: md.Model, k: int, materials: set[int], transient: bool) -> None:
    problems = []
    for i in sorted(materials):
        mat = m.materials[i]
        where = f"stage {m.stages[k].id!r}, material {mat.id!r}" + (
            f" ({mat.name})" if mat.name else "")
        p = getattr(mat, "thermal", None)
        w = p.freezing if p is not None else None
        if p is None or (p.conductivity is None and not p.table and not (w is not None
                                                                          and w.law)):
            problems.append(Problem("thermal", where, "is in the domain of the heat and gives "
                                                      "no conductivity (spec 029, D10: no "
                                                      "default)"))
        elif transient and p.capacity is None and not (w is not None
                                                       and w.capacity == "components"):
            problems.append(Problem("thermal", where, "is in a transient and gives no heat "
                                                      "capacity (spec 029, D11)"))
        elif transient and w is not None and (m.thermal.theta != 1.0 or not m.thermal.lumped):
            problems.append(Problem(
                "thermal", where,
                "has water that freezes: a transient with it is solved in enthalpy by implicit "
                "Euler with the capacity lumped and needs theta = 1 and the lumped capacity "
                "(spec 033, D3, D14)"))
    if problems:
        raise md.ModelError(problems)


def _system(ctx, k: int, active, canon, transient: bool):
    m = ctx.model
    index = {mat.id: i for i, mat in enumerate(m.materials)}
    mats = ctx.element_materials(k, index)
    on = [e for e, a in enumerate(active) if a]
    _refuse(m, k, {mats[e] for e in on}, transient)
    elements = tuple(tuple(int(canon[n]) for n in ctx.mesh.elements[e]) for e in on)
    domain = {n for el in elements for n in el}
    tables, table_index = [], {}
    waters, water_index = [], {}
    k1, ratio, angle, cap, source, table_of, water_of = [], [], [], [], [], [], []
    for e in on:
        p = m.materials[mats[e]].thermal
        if p.freezing is not None:
            if mats[e] not in water_index:
                water_index[mats[e]] = len(waters)
                waters.append(engine_water(p.freezing))
            water_of.append(water_index[mats[e]])
        else:
            water_of.append(-1)
        if p.conductivity is None and not p.table:          # a law gives it (spec 033)
            table_of.append(-1)
            k1.append(1.0)
        elif p.table:
            table_index.setdefault(mats[e], len(tables))
            if len(tables) == table_index[mats[e]]:
                tables.append(tuple(p.table))
            table_of.append(table_index[mats[e]])
            k1.append(float(p.table[0][1]))
        else:
            table_of.append(-1)
            k1.append(float(p.conductivity))
        ratio.append(float(p.ratio))
        angle.append(float(p.angle))
        cap.append(float(p.capacity) if p.capacity is not None else 0.0)
        source.append(float(p.source))
    fixed, fluxes, sides, conv, ignored = stage_conditions(ctx, k, canon, domain)
    system = th.ThermalSystem(
        nodes=np.asarray(ctx.mesh.nodes, dtype=float), elements=elements,
        k1=np.asarray(k1), ratio=np.asarray(ratio), angle=np.asarray(angle),
        capacity=np.asarray(cap), source=np.asarray(source),
        table_of=np.asarray(table_of, dtype=int), tables=tuple(tables),
        water_of=np.asarray(water_of, dtype=int) if waters else None, waters=tuple(waters),
        constants=constants(m.thermal),
        axisymmetric=m.analysis == md.AXISYMMETRIC, fixed=fixed, fluxes=fluxes,
        side_fluxes=sides, convections=conv)
    return system, on, mats, ignored


def _initial(m: md.Model, system, on, mats) -> np.ndarray:
    """The uniform initial field (D6): the model's temperature, or that of
    the material of each element that gives its own (the mean of them at a
    node between two)."""
    base = m.thermal.initial_temperature
    n = len(system.nodes)
    total, count = np.zeros(n), np.zeros(n)
    missing = []
    for el, e in zip(system.elements, on):
        mat = m.materials[mats[e]]
        own = mat.thermal.initial
        value = own if own is not None else base
        if value is None:
            missing.append(mat.id)
            continue
        for a in el:
            total[a] += value
            count[a] += 1
    if missing:
        raise md.ModelError([Problem(
            "thermal", "thermal settings",
            "a transient that starts from a uniform temperature needs it: give the initial "
            "temperature of the model, or one of each of the materials "
            f"{', '.join(repr(x) for x in sorted(set(missing)))} (spec 029, D6: no default)")])
    with np.errstate(invalid="ignore"):
        return np.where(count > 0, total / np.maximum(count, 1), np.nan)


def _probes(ctx, active, canon, system):
    """(nodes, weights) of every history point in the domain of the stage, or
    None where it is not."""
    from .dynamic import _element_at
    out = []
    for p in ctx.model.dynamics.points:
        e = _element_at(ctx, active, *p.point)
        if e is None:
            out.append(None)
            continue
        el = ctx.mesh.elements[e]
        shape = SHAPES[len(el)]
        local = loads.local_coordinates(shape, [ctx.mesh.nodes[a] for a in el], *p.point)
        out.append((tuple(int(canon[a]) for a in el), np.asarray(shape.shape_functions(*local))))
    return out


def _full(canon, values) -> np.ndarray:
    """The temperature of every node of the mesh: a copy, its original's."""
    return np.asarray(values, dtype=float)[np.asarray(canon)]


def _element_fields(system, on, n_elements, temperature):
    grad = np.full((n_elements, 2), np.nan)
    flux = np.full((n_elements, 2), np.nan)
    tensors = np.full((n_elements, 3), np.nan)
    if on:
        g, q, k = th.element_fields(system, temperature, tensors=True)
        grad[on], flux[on], tensors[on] = g, q, k
    return grad, flux, tensors


def _history(result, probes) -> np.ndarray:
    """(times, points) with NaN for the points out of the domain."""
    rows = len(result.times)
    out = np.full((rows, len(probes)), np.nan)
    if result.history is not None:
        live = [i for i, p in enumerate(probes) if p is not None]
        out[:, live] = result.history.reshape(rows, len(live))
    return out


def check(m: md.Model, ctx=None) -> None:
    """Refuse (ModelError) before anything is solved what ``stages`` would
    refuse on the way: the times of a transient, a material without its
    conductivity (or its capacity), two temperatures at a node, the
    initial temperature, the elements that change in a transient, and a
    steady stage whose temperature nothing fixes (D18)."""
    if not enabled(m):
        return
    from . import flow as fl
    from . import translate
    ctx = translate.context(m) if ctx is None else ctx
    s = m.thermal
    _check_times(m)
    canon = fl.canonical_nodes(ctx.mesh)
    first = None
    for k in range(len(m.stages)):
        active = ctx.active_elements(k)
        if s.transient and first is not None and active != first:
            _changed_domain(m, ctx, k, first, active)
        first = active
        system, on, mats, _ignored = _system(ctx, k, active, canon, s.transient)
        bad = system.problems()
        steady = not s.transient or (k == 0 and s.initial == md.THERMAL_STEADY)
        if steady and not system.fixed and not any(c.h > 0.0 for c in system.convections):
            bad.append("no temperature is imposed and no convection exchanges heat: the steady "
                       "state is not unique (spec 029, D18)")
        if bad:
            raise md.ModelError([Problem("thermal", f"stage {m.stages[k].id!r}", why)
                                 for why in bad])
        if k == 0 and s.transient and s.initial == md.THERMAL_UNIFORM:
            _initial(m, system, on, mats)
        if s.advection:
            _refuse_without_flow(m, k, active, mats)


# ------------------------------------------------ the water carries heat (spec 034)
#: what goes with the result of a model whose water carries heat (rule 12)
ADVECTION_METHOD = ("the heat the water carries: C dT/dt + rho_w c_w q . grad T = div(k grad T) + "
                    "Q, q the Darcy velocity of the flow of the stage (McKenzie, Voss and Siegel "
                    "2007, Eq. 14 without dispersion), Galerkin without stabilization (spec 034, "
                    "D3, D9)")
#: where the velocity comes from (D5)
VELOCITY_STEADY = "the steady flow of the stage (spec 017)"
VELOCITY_TRANSIENT = ("the transient flow at the end of the stage (spec 018), the same through all "
                      "the stage of the heat (spec 034, D5)")


def _refuse_without_flow(m: md.Model, k: int, active, mats) -> None:
    """ModelError when the advection is on and stage ``k`` has no flow (D7)."""
    from . import flow as fl
    if not fl.stage_needs_flow(m, active, mats):
        raise md.ModelError([Problem(
            "thermal", f"stage {m.stages[k].id!r}",
            "the advection carries the heat with the flow of the stage, and the stage has none "
            "(no active material takes its pore pressure from the flow): turn the advection off "
            "or give the flow (spec 034, D7)")])


def _velocities(m: md.Model, k: int, system, on, flow) -> tuple[np.ndarray, ...]:
    """The Darcy velocity (m/s) at the integration points of every element of
    the heat of stage ``k`` (D5): that of the triangle of the flow, of those of
    its element, with the greatest least barycentric coordinate."""
    from . import flow as fl
    if flow is None:
        raise md.ModelError([Problem(
            "thermal", f"stage {m.stages[k].id!r}",
            "the advection needs the flow of the stage, and it was not solved (spec 034, D7)")])
    core, velocity = flow.mesh.core, flow.result.velocity
    points = th.integration_points(system.nodes, system.elements)
    out = []
    for e, xy in zip(on, points):
        t0 = int(flow.mesh.first[e]) if e < len(flow.mesh.first) else -1
        if t0 < 0:
            raise md.ModelError([Problem(
                "thermal", f"stage {m.stages[k].id!r}",
                f"element {e} of the heat is not in the flow of the stage: the advection "
                "cannot carry its heat (spec 034, D7)")])
        rows = []
        for x, y in xy:
            best, tri = -np.inf, t0
            for t in range(t0, t0 + flow.mesh.per):
                lam = min(fl._barycentric(core, core.elements[t].nodes, x, y))
                if lam > best:
                    best, tri = lam, t
            rows.append(velocity[tri])
        out.append(np.asarray(rows, dtype=float))
    return tuple(out)


def advection_notes(m: md.Model, result: th.ThermalResult) -> dict:
    """What goes with the result of a stage whose water carries heat (D11)."""
    s = m.thermal
    out = {"method": ADVECTION_METHOD, "water_density": float(s.water_density),
           "water_heat": float(s.water_heat),
           "rho_w_c_w": float(s.water_density) * float(s.water_heat),
           "velocity": VELOCITY_TRANSIENT if m.flow.transient else VELOCITY_STEADY}
    if result.peclet is not None:
        p, (x, y), over = result.peclet
        out["peclet"] = {"largest": float(p), "at": [float(x), float(y)], "over_one": int(over)}
    return out


def _check_times(m: md.Model) -> None:
    if not m.thermal.transient:
        return
    before = 0.0
    for k, st in enumerate(m.stages):
        if st.time is None or not math.isfinite(st.time) or st.time < before or (
                st.time == before and not (k == 0 and m.thermal.initial == md.THERMAL_STEADY)):
            raise md.ModelError([Problem(
                "thermal", f"stage {st.id!r}",
                "a stage of a transient lasts some time: its time (s, from the start) is "
                "later than that of the stage before (0 for the first; only the first, "
                "starting from the steady state, may be at 0)")])
        before = st.time


def _changed_domain(m, ctx, k, first, active) -> None:
    changed = [e for e, (a, b) in enumerate(zip(first, active)) if a != b]
    raise md.ModelError([Problem(
        "thermal", f"stage {m.stages[k].id!r}",
        f"the elements of the domain change in a transient ({len(changed)} of them, the first "
        f"in the region of the assignment at {ctx.regions_of(changed[:1])[0]}): spec 029, "
        "D16")])


def stages(m: md.Model, ctx=None, flows=None):
    """The heat of every stage in order (a generator: stage k is solved when
    it is asked for), or nothing without a thermal analysis. A stage that
    cannot be solved raises ModelError; one whose Picard does not converge
    is given with ``converged`` false, and in a transient the stages after
    it are None (they start from it). ``flows``: the flow of every stage
    (stage index -> ``StageFlow``), which the advection needs (spec 034)."""
    if not enabled(m):
        return
    from . import flow as fl
    from . import translate
    ctx = translate.context(m) if ctx is None else ctx
    s = m.thermal
    canon = fl.canonical_nodes(ctx.mesh)
    n_el = len(ctx.mesh.elements)
    times = _times(m)
    transient = bool(s.transient)
    _check_times(m)
    temperature, first_active, stopped = None, None, None
    for k in range(len(m.stages)):
        if stopped is not None:
            yield None
            continue
        active = ctx.active_elements(k)
        if transient and first_active is not None and active != first_active:
            _changed_domain(m, ctx, k, first_active, active)
        first_active = active
        system, on, mats, ignored = _system(ctx, k, active, canon, transient)
        if s.advection:
            _refuse_without_flow(m, k, active, mats)
            system = replace(system, velocity=_velocities(m, k, system, on,
                                                          (flows or {}).get(k)))
        probes = _probes(ctx, active, canon, system)
        live = tuple(p for p in probes if p is not None)
        notes = {"mode": "transient" if transient else "steady",
                 "adiabatic": ADIABATIC,
                 "ignored": [condition_name(m, i) for i in ignored]}
        try:
            if not transient:
                result = th.steady(system, t=times[k], tolerance=float(s.tolerance),
                                   max_iterations=int(s.max_iterations), probes=live)
            else:
                start = 0.0 if k == 0 else times[k - 1]
                if temperature is None:
                    if s.initial == md.THERMAL_STEADY:
                        temperature = th.steady(system, t=0.0, tolerance=float(s.tolerance),
                                                max_iterations=int(s.max_iterations)
                                                ).temperature
                        notes["initial"] = "the steady state of the first stage at t = 0"
                    else:
                        temperature = _initial(m, system, on, mats)
                        notes["initial"] = "uniform"
                        notes["initial_temperature"] = s.initial_temperature
                else:
                    notes["initial"] = "the end of the stage before"
                if times[k] == start:                       # the first at 0: the steady state
                    result = th.steady(system, t=start, tolerance=float(s.tolerance),
                                       max_iterations=int(s.max_iterations), probes=live)
                    notes["mode"] = "steady (a transient at t = 0)"
                else:
                    result = th.transient(system, temperature, start, times[k], int(s.steps),
                                          float(s.growth), float(s.theta), bool(s.lumped),
                                          float(s.tolerance), int(s.max_iterations), live)
        except th.ThermalError as exc:
            raise md.ModelError([Problem("thermal", f"stage {m.stages[k].id!r}", why)
                                 for why in exc.args[0]]) from None
        temp = _full(canon, result.temperature)
        grad, flux, tensors = _element_fields(system, on, n_el, result.temperature)
        notes.update(_said(s, result))
        notes["axisymmetric"] = m.analysis == md.AXISYMMETRIC
        if s.advection:
            notes["advection"] = advection_notes(m, result)
        water = None
        if system.waters:
            water = np.full((3, n_el), np.nan)
            water[:, on] = th.water_fields(system, result.temperature)
            notes["freezing"] = freezing_notes(m)
        notes["points"] = [[float(p.point[0]), float(p.point[1]), p.name]
                           for p in m.dynamics.points]
        yield StageThermal(k, result, temp, grad, flux, np.asarray(result.times, dtype=float),
                           _history(result, probes), notes, tensors, water)
        if transient:
            temperature = result.temperature
            if not result.converged:
                stopped = k


def _said(s: md.ThermalSettings, r: th.ThermalResult) -> dict:
    """What goes with the result of a stage (rule 12)."""
    out = {"converged": bool(r.converged), "iterations": max(r.iterations, default=0),
           "tolerance": float(s.tolerance), "max_iterations": int(s.max_iterations),
           "balance": {k: float(v) for k, v in r.balance.items()},
           "warnings": list(r.warnings)}
    if not r.converged:
        out["changes"] = [float(c) for c in r.changes[-10:]]
    if r.enthalpy:
        out["enthalpy"] = True                   # spec 033: in enthalpy, by NCZ
    if not r.steady:
        out.update(theta=float(r.theta), capacity="lumped" if r.lumped else "consistent",
                   steps=len(r.steps), growth=float(s.growth), start=float(r.times[0]),
                   end=float(r.times[-1]),
                   smallest_step=float(min(r.steps)) if r.steps else 0.0,
                   largest_step=float(max(r.steps)) if r.steps else 0.0)
    else:
        out.update(time=float(r.times[0]))
    return out


# ------------------------------------------------ the thermal strain (spec 030)
#: what goes with every result of a model whose temperatures strain it (rule 12)
EXPANSION_REFERENCE = ("the thermal strain is measured from the temperature at the end of the "
                       "first stage; an element or a beam that enters is born without it "
                       "(spec 030, D7)")
EXPANSION_PLANE = ("in plane strain the thermal strain has its component out of the plane: "
                   "a free column stretches (1 + nu) alpha dT (spec 030, D5)")
EXPANSION_NONE = ("joints, bolts, geosynthetics, infinite elements and links do not expand "
                  "(spec 030, D9)")


def expands(m: md.Model) -> bool:
    """Whether the temperatures strain the model (spec 030, D10): the thermal
    analysis on, and some material or liner property with an expansion."""
    if not enabled(m):
        return False
    return (any(getattr(x, "thermal", None) is not None and x.thermal.expansion
                for x in m.materials)
            or any(x.expansion for x in m.liner_properties))


def _point_functions(engine):
    """N of the nodes of an element at every point of the engine's rule
    (g, n), in the order of the rule (solver.integration_points)."""
    from ..engine.reference.quadrature import rule_for
    n = engine.nodes_per_element
    shape = SHAPES[n]
    return np.array([shape.shape_functions(*p) for p, _w in rule_for(n, engine.analysis).points])


def _node_temperatures(engine, temperature) -> np.ndarray:
    """The temperature of every node of the engine: the mesh's, and an own
    node of a liner (NaN in the heat) that of the node of the mesh in its
    place (spec 030, D9)."""
    t = np.full(len(engine.nodes), np.nan)
    t[:len(temperature)] = np.asarray(temperature, dtype=float)[:len(engine.nodes)]
    known = {tuple(engine.nodes[n]): n for n in range(len(temperature))
             if math.isfinite(t[n])}
    for n in range(len(t)):
        if not math.isfinite(t[n]):
            m_ = known.get(tuple(engine.nodes[n]))
            if m_ is not None:
                t[n] = t[m_]
    return t


def with_strains(m: md.Model, engine, heat, ctx=None):
    """The engine's model with the thermal strain of every stage (spec 030,
    D5-D9), from the heat of every stage (``stages``, one StageThermal each):
    per integration point, in TOTALS since its element entered (D8),
    eps(1) = 0 and eps(k) = eps(k - 1) + alpha (T(k) - T(k - 1)) with T
    interpolated at the point by the shape functions of its element (D6) and
    the alpha of its material in stage k; nought where the element is not
    active, and in the stage it enters (D7). The beams the same at their
    points, with the alpha of their liner property. Refuses (ModelError),
    naming it, a stage whose heat is missing or did not converge, a law that
    cannot take the strain (D4), and a dynamic or coupled stage with one
    (D11)."""
    from dataclasses import replace
    from ..engine import model as em
    from ..engine.reference import beam as bm
    from ..engine.reference import thermal_strain as tsx
    from . import liners as _liners
    from . import translate
    ctx = translate.context(m) if ctx is None else ctx
    n_st = len(m.stages)
    heat = list(heat)
    for k in range(n_st):
        st = heat[k] if k < len(heat) else None
        if st is None or not st.converged:
            raise md.ModelError([Problem(
                "thermal", f"stage {m.stages[k].id!r}",
                "its heat was not solved or did not converge: the thermal strain of the stress "
                "analysis cannot be computed (spec 030)")])
    index = {mat.id: i for i, mat in enumerate(m.materials)}

    def alpha_of(i: int) -> float:
        p = m.materials[i].thermal
        return float(p.expansion) if p is not None else 0.0
    big_n = _point_functions(engine) if engine.elements else np.zeros((0, 0))
    elements = np.asarray(engine.elements, dtype=np.int64) if engine.elements else None
    ppe = big_n.shape[0]
    temps = [_node_temperatures(engine, heat[k].temperature) for k in range(n_st)]
    # the beams: their liner property, their functions, their nodes' temperatures
    lined = _liners.engine_liners(ctx)
    props = {k: prop for k, prop, *_rest in _liners.runs(ctx)}
    beam_alpha = [float(props[o].expansion) if o in props else 0.0 for o in lined.beam_liner]
    beam_h = [np.array(bm.point_functions(len(b.nodes), engine.sections[b.section].formulation))
              for b in engine.beams]
    eps = np.zeros((len(engine.elements), ppe))
    beam_eps = [np.zeros(len(h)) for h in beam_h]
    stages = []
    for k in range(n_st):
        stage = engine.stages[k]
        active = np.asarray(stage.active, dtype=bool)
        beams_on = (np.ones(len(engine.beams), dtype=bool) if stage.beams_active is None
                    else np.asarray(stage.beams_active, dtype=bool))
        if k == 0 or elements is None:
            eps[:] = 0.0
        else:
            before = np.asarray(engine.stages[k - 1].active, dtype=bool)
            mats = np.asarray(ctx.element_materials(k, index))
            alpha = np.array([alpha_of(int(i)) for i in mats])
            both = active & before
            dt = (temps[k][elements] - temps[k - 1][elements]) @ big_n.T      # (e, g)
            grow = alpha[:, None] * dt
            missing = both & (alpha != 0.0) & ~np.all(np.isfinite(grow), axis=1)
            if missing.any():
                e = int(np.flatnonzero(missing)[0])
                raise md.ModelError([Problem(
                    "thermal", f"stage {m.stages[k].id!r}",
                    f"an element of the region of the assignment at {ctx.regions_of([e])[0]} "
                    "has no temperature at its points (spec 030)")])
            eps = np.where(both[:, None], eps + np.nan_to_num(grow), 0.0)
        for j, b in enumerate(engine.beams):
            if k == 0:
                beam_eps[j][:] = 0.0
                continue
            was = (True if engine.stages[k - 1].beams_active is None
                   else bool(engine.stages[k - 1].beams_active[j]))
            if not (beams_on[j] and was):
                beam_eps[j][:] = 0.0
                continue
            if beam_alpha[j]:
                dt = beam_h[j] @ (temps[k][list(b.nodes)] - temps[k - 1][list(b.nodes)])
                if not np.all(np.isfinite(dt)):
                    raise md.ModelError([Problem(
                        "thermal", f"stage {m.stages[k].id!r}",
                        f"{_liners.owner_name(m, lined.beam_liner[j])} has no temperature at "
                        "its nodes (spec 030, D9)")])
                beam_eps[j] = beam_eps[j] + beam_alpha[j] * dt
        stages.append(replace(stage, thermal_strains=tuple(float(x) for x in eps.ravel()),
                              beam_thermal_strains=(tuple(tuple(float(x) for x in row)
                                                          for row in beam_eps)
                                                    if engine.beams else None)))
    out = replace(engine, stages=tuple(stages))
    # what refuses it (D4, D11), at the points that strain in a stage
    for k in range(1, n_st):
        now, then = np.asarray(out.stages[k].thermal_strains), np.asarray(
            out.stages[k - 1].thermal_strains)
        before = np.asarray(engine.stages[k - 1].active, dtype=bool)
        straining = np.zeros(len(engine.elements), dtype=bool)
        if ppe:
            d = (now - np.where(np.repeat(before, ppe), then, 0.0)).reshape(-1, ppe)
            straining = np.any(d != 0.0, axis=1)
        beam_moves = any(any(a != b for a, b in zip(x, y)) for x, y in zip(
            out.stages[k].beam_thermal_strains or (), out.stages[k - 1].beam_thermal_strains or ()))
        if not (straining.any() or beam_moves):
            continue
        where = f"stage {m.stages[k].id!r}"
        if engine.stages[k].dynamic is not None or any(em.coupled_elements(engine, k)):
            raise md.ModelError([Problem(
                "thermal", where, "a dynamic stage, or one coupled with the pore water, cannot "
                                  "take a thermal strain (spec 030, D11)")])
        mats = engine.stages[k].element_material or engine.element_material
        for e in np.flatnonzero(straining):
            why = tsx.refusal(engine.materials[mats[e]].law)
            if why is not None:
                model_mat = m.materials[ctx.element_materials(k, index)[e]]
                raise md.ModelError([Problem(
                    "thermal", f"material {model_mat.id!r}",
                    f"in {where} its temperature changes and it has an expansion, but {why}")])
    return out
