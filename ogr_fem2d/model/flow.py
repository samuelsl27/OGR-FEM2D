# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The steady flow of a model, stage by stage, on the mesh of the stage (spec
017, T3; D1, D3 to D9, D18; the formulation in docs/motor/flujo.md).

**The solver is the core's** (``ogr_core.fem.seepage.UnsaturatedSeepageSolver``,
Galerkin with linear triangles, the seepage face by nodal switching, k(psi)
by Picard): nothing of it is copied here. What is this program's is how the
problem is BUILT from its model, and how its answer goes back:

* **the mesh of the flow** (D1) is the active elements of the stage's mesh:
  a three-node triangle as it is, a six-node one split into four by its
  mid-side nodes, (a, m_ab, m_ca), (m_ab, b, m_bc), (m_ca, m_bc, c) and
  (m_ab, m_bc, m_ca) (node 3 of this program's six-node triangle lies
  between 0 and 1, node 4 between 1 and 2, node 5 between 2 and 0), all
  anticlockwise when the element is. The head is solved at every node of the
  mesh. **The copies of a node a joint splits are one node of the flow** (the
  joint does not cut the water: spec 017, D17); the own nodes of a liner and
  the infinite elements have no triangle, and are not in it. The nodes are
  numbered in the order of the mesh, those of no active triangle left out.
  ``target_size``, which sets the pressure band of the seepage face in the
  core (0.002 of it), is the mean side of the triangles;
* **the conditions on the nodes** (D5): a span gives the corner and mid-side
  nodes of its segments, and the sides of the flow along them (a piece u-v
  of a segment's chain, or u-m and m-v with six nodes); a vertex its node.
  A vertex rules over a span at its node; a head (total, pressure, zero
  pressure, all given to the core as total heads) rules over the unknown
  condition and over a flux at its node; two different heads at a node are
  an error that names both conditions. An infiltration goes on the sides of
  the flow (``SegmentBC``: q L/2 to each node, the core's), a flow at a node
  (``NODAL_FLOW``). The box of the seepage face (D3) puts the node in the
  core's switching (``NodeBC.seepage_face``): with an infiltration, as a
  flow of 0 at each of its nodes carrying the box. A side or a node with no
  active triangle is not in the flow of the stage, and the condition that
  falls there is said (D18);
* **the hydraulic property** of the material of every active element (the
  material of the stage, spec 012, D3) is given to the core
  (``HydraulicProperties``); an active element whose material gives none
  refuses the stage, naming the material (D8: no silent default);
* **the solver** is always the unsaturated one with the settings of the
  model (D9): with k(psi) constant and no seepage face it is the linear
  solve in one pass;
* **the pressure at a point** (D1, D6) is gamma_w (h - y), linear in the
  triangle of the flow that holds the point: the sub-triangle of its
  element with the greatest least barycentric coordinate.

A stage whose data are those of the stage before (the active elements, the
materials, the conditions on the nodes) is not solved again: it takes that
result (D7).

**Axisymmetry** (D2): the core solves it since v0.2.24 (``SeepageSolver(
axisymmetric=True)``, r = x, every integral per radian); with a core
without it, it is refused with its reason. This program speaks of the
whole ring (the convention of its point loads, spec 002, D2), and the one
place that converts is here and in ``results/flow.as_stored``: a flow at a
vertex given for the ring goes to the core over 2 pi (``RING``); the
reactions and the fluxes come back times 2 pi. An infiltration is a
velocity (m/s), per area: it goes as it is.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from ogr_core.fem import BCType, Element, Mesh, Node, SeepageBoundaryConditions, SeepageResult
import inspect
import math

from ogr_core.fem.seepage import SeepageSolver, UnsaturatedSeepageSolver
from ogr_core.hydraulic import HydraulicProperties, PermeabilityModel

from ..engine.model import Problem
from . import conditions as cnd
from . import model as md

#: a model's function k(psi) -> the core's
K_PSI = {"constant": PermeabilityModel.CONSTANT, "brooks_corey": PermeabilityModel.BROOKS_COREY,
         "fredlund_xing": PermeabilityModel.FREDLUND_XING, "gardner": PermeabilityModel.GARDNER,
         "van_genuchten": PermeabilityModel.VAN_GENUCHTEN,
         "user": PermeabilityModel.USER_DEFINED}
#: the sub-triangles of a six-node triangle, by the local numbers of its nodes
SPLIT = ((0, 3, 5), (3, 1, 4), (5, 4, 2), (3, 4, 5))
#: the whole ring over one radian: what a flow of the ring is to the core's
RING = 2.0 * math.pi
#: whether the core's solver solves in axisymmetry (v0.2.24 on, D2)
CORE_AXISYMMETRIC = "axisymmetric" in inspect.signature(SeepageSolver.__init__).parameters


def ring(m: md.Model) -> float:
    """What a flow of this program is in the core's: 2 pi in axisymmetry
    (the whole ring over one radian), 1 in plane strain."""
    return RING if m.analysis == md.AXISYMMETRIC else 1.0


def uses_flow(m: md.Model) -> bool:
    """Whether some material takes its pore pressure from the flow."""
    return any(x.pore_pressure == md.PORE_FEM for x in m.materials)


def core_properties(h: md.Hydraulic) -> HydraulicProperties:
    """The core's hydraulic properties of a model's (spec 017, D4, D8)."""
    values = dict(k2_k1=float(h.k2_k1), k1_angle_deg=float(h.angle), model=K_PSI[h.model],
                  kr_min=float(h.kr_min))
    if h.ks is not None:
        values["ks"] = float(h.ks)
    for names in md.K_PSI_PARAMETERS.values():
        for name in names:
            value = getattr(h, name)
            if value is not None:
                values[name] = float(value)
    if h.vg_m is not None:
        values["vg_custom_m"] = True
    if h.user_curve:
        values["user_curve"] = [list(p) for p in h.user_curve]
        values["ks"] = float(h.user_curve[0][1])
    return HydraulicProperties(**values)


# ------------------------------------------------------------ the mesh
@dataclass(frozen=True)
class FlowMesh:
    """The mesh of the flow of a stage (the module's notes): the core's mesh,
    the flow node of every node of the model's mesh (-1: none), the node of
    the model's mesh of every flow node, and the element of every triangle of
    the flow."""
    core: Mesh
    flow_node: np.ndarray
    mesh_node: np.ndarray
    parent: np.ndarray
    #: the first triangle of the flow of every element (-1: inactive), and
    #: how many it has (1 or 4)
    first: np.ndarray
    per: int


def canonical_nodes(mesh: md.StoredMesh) -> np.ndarray:
    """Every node of the mesh, or the node it is a copy of (spec 015: a
    joint splits a node into copies; the flow sees one)."""
    canon = np.arange(len(mesh.nodes))
    for original, copies in mesh.copies.items():
        for c in copies:
            canon[c] = original
    return canon


def flow_mesh(mesh: md.StoredMesh, active, element_material) -> FlowMesh:
    """The mesh of the flow of the active elements, each triangle with the
    id of its material (``element_material[e]``, a string)."""
    canon = canonical_nodes(mesh)
    six = bool(mesh.elements) and len(mesh.elements[0]) == 6
    per = 4 if six else 1
    tris, parent = [], []
    first = np.full(len(mesh.elements), -1, dtype=int)
    for e, on in enumerate(active):
        if not on:
            continue
        el = mesh.elements[e]
        first[e] = len(tris)
        if six:
            for a, b, c in SPLIT:
                tris.append((canon[el[a]], canon[el[b]], canon[el[c]]))
                parent.append(e)
        else:
            tris.append((canon[el[0]], canon[el[1]], canon[el[2]]))
            parent.append(e)
    used = sorted({n for t in tris for n in t})
    flow_node = np.full(len(mesh.nodes), -1, dtype=int)
    flow_node[used] = np.arange(len(used))
    flow_node = flow_node[canon]
    nodes = [Node(i, float(mesh.nodes[n][0]), float(mesh.nodes[n][1]))
             for i, n in enumerate(used)]
    elements = [Element(t, (int(flow_node[a]), int(flow_node[b]), int(flow_node[c])),
                        element_material[parent[t]])
                for t, (a, b, c) in enumerate(tris)]
    xy = np.array([(n.x, n.y) for n in nodes]) if nodes else np.zeros((0, 2))
    sides = [np.hypot(*(xy[el.nodes[i]] - xy[el.nodes[(i + 1) % 3]]))
             for el in elements for i in range(3)]
    core = Mesh(nodes=nodes, elements=elements,
                target_size=float(np.mean(sides)) if sides else 0.0)
    return FlowMesh(core, flow_node, np.asarray(used, dtype=int), np.asarray(parent, dtype=int),
                    first, per)


# ------------------------------------------------------------ the conditions
@dataclass(frozen=True)
class StageConditions:
    """The conditions of the flow of a stage on the flow nodes: the total
    head of the nodes that have one, the unknown nodes, the flow at a node,
    the infiltrations of the sides (a, b, q), the nodes with the box of the
    seepage face, and the conditions that fall where the flow of the stage is
    not (their indices)."""
    heads: dict
    unknown: frozenset
    flows: dict
    sides: tuple
    face: frozenset
    ignored: tuple

    def core(self) -> SeepageBoundaryConditions:
        bcs = SeepageBoundaryConditions()
        for n in sorted(self.heads):
            bcs.add_node(n, BCType.TOTAL_HEAD, self.heads[n])
        for n in sorted(self.unknown):
            bcs.add_node(n, BCType.UNKNOWN, 0.0)
        for n in sorted(set(self.flows) | set(self.face)):
            bcs.add_node(n, BCType.NODAL_FLOW, self.flows.get(n, 0.0), seepage_face=n in self.face)
        for a, b, q in self.sides:
            bcs.add_segment(a, b, q)
        return bcs


def _name(m: md.Model, k: int) -> str:
    c = m.flow_conditions[k]
    return f"flow condition {k}" + (f" ({c.name})" if c.name else "")


def _span_sides(ctx, span: md.Span) -> list[tuple[int, int]]:
    """The sides of the mesh along a span, as pairs of nodes of the mesh."""
    out = []
    for s in ctx.segments_of_span(span):
        bd = ctx.mesh_boundary[s]
        for i, (u, v) in enumerate(zip(bd.nodes, bd.nodes[1:])):
            if bd.mids:
                out += [(u, bd.mids[i]), (bd.mids[i], v)]
            else:
                out.append((u, v))
    return out


def stage_conditions(ctx, fm: FlowMesh, k: int) -> StageConditions:
    """The conditions of the flow of stage ``k`` on the nodes of ``fm`` (the
    module's notes). ModelError when two heads disagree at a node."""
    m = ctx.model
    stage = m.stages[k]
    node = fm.flow_node
    ys = [n.y for n in fm.core.nodes]
    heads: dict[int, tuple[float, int]] = {}
    unknown, flows, sides, face, ignored = set(), {}, [], set(), []
    problems = []
    for level in ("span", "vertex"):
        here: dict[int, tuple[float, int]] = {}
        for i, c in enumerate(m.flow_conditions):
            if not c.active[k] or (level == "span") != (c.span is not None):
                continue
            nodes = ([n for s in ctx.segments_of_span(c.span) for n in cnd.segment_nodes(ctx, s)]
                     if c.span is not None else ctx.nodes_of(c.vertex))
            flow = sorted({int(node[n]) for n in nodes if node[n] >= 0})
            if not flow:
                ignored.append(i)
                continue
            value = c.values[k] if c.values else 0.0
            if c.kind in md.FLOW_HEADS:
                for n in flow:
                    h = (value if c.kind == md.TOTAL_HEAD
                         else ys[n] + value if c.kind == md.PRESSURE_HEAD else ys[n])
                    old = here.get(n)
                    if old is not None and old[0] != h:
                        problems.append(Problem(
                            "flow_condition", f"stage {stage.id!r}, {_name(m, old[1])} and "
                                              f"{_name(m, i)}",
                            f"ask a total head of {old[0]} and {h} at the node at "
                            f"({fm.core.nodes[n].x:.6g}, {fm.core.nodes[n].y:.6g})"))
                    here[n] = (h, i)
            elif c.kind == md.UNKNOWN:
                unknown.update(flow)
            elif c.kind == md.NODAL_FLOW:
                for n in flow:
                    flows[n] = flows.get(n, 0.0) + value / ring(m)
                if c.seepage_face:
                    face.update(flow)
            else:                                           # an infiltration
                pairs = [(int(node[a]), int(node[b])) for a, b in _span_sides(ctx, c.span)
                         if node[a] >= 0 and node[b] >= 0]
                sides += [(a, b, value) for a, b in pairs]
                if c.seepage_face:
                    face.update(flow)
        heads.update(here)
    if problems:
        raise md.ModelError(problems)
    fixed = set(heads)
    return StageConditions({n: h for n, (h, _i) in heads.items()}, frozenset(unknown - fixed),
                           {n: q for n, q in flows.items() if n not in fixed}, tuple(sides),
                           frozenset(face - fixed), tuple(ignored))


# ------------------------------------------------------------ the stage
@dataclass(frozen=True)
class StageFlow:
    """The flow of a stage: its mesh, its conditions, the core's result, and
    the stage whose result it takes (itself, or the one before with the same
    data, D7)."""
    stage: int
    mesh: FlowMesh
    conditions: StageConditions
    result: SeepageResult
    solved_in: int
    notes: dict = field(default_factory=dict)

    @property
    def converged(self) -> bool:
        return bool(self.result.converged)

    def head_at_nodes(self, n_nodes: int) -> np.ndarray:
        """The total head at every node of the model's mesh (NaN where the
        flow of the stage is not)."""
        out = np.full(n_nodes, np.nan)
        on = self.mesh.flow_node >= 0
        out[on] = np.asarray(self.result.total_head)[self.mesh.flow_node[on]]
        return out

    def point_pressures(self, xy, per_point: int, gamma_w: float) -> list[float | None]:
        """gamma_w (h - y) at every integration point (``xy``, element by
        element, ``per_point`` each), linear in the triangle of the flow that
        holds it; None at the points of an element the flow does not have."""
        core, head = self.mesh.core, self.result.total_head
        out: list[float | None] = []
        for g, (x, y) in enumerate(xy):
            e = g // per_point
            t0 = self.mesh.first[e]
            if t0 < 0:
                out.append(None)
                continue
            best, weights, tri = -np.inf, None, None
            for t in range(t0, t0 + self.mesh.per):
                el = core.elements[t]
                lam = _barycentric(core, el.nodes, x, y)
                if min(lam) > best:
                    best, weights, tri = min(lam), lam, el.nodes
            h = sum(w * head[n] for w, n in zip(weights, tri))
            out.append(gamma_w * (h - y))
        return out


def _barycentric(core: Mesh, tri, x: float, y: float) -> tuple[float, float, float]:
    (x1, y1), (x2, y2), (x3, y3) = [(core.nodes[n].x, core.nodes[n].y) for n in tri]
    det = (y2 - y3) * (x1 - x3) + (x3 - x2) * (y1 - y3)
    l1 = ((y2 - y3) * (x - x3) + (x3 - x2) * (y - y3)) / det
    l2 = ((y3 - y1) * (x - x3) + (x1 - x3) * (y - y3)) / det
    return l1, l2, 1.0 - l1 - l2


def stage_needs_flow(m: md.Model, active, element_material) -> bool:
    """Whether some active element of the stage takes its pressure from the
    flow (D7)."""
    return any(on and m.materials[i].pore_pressure == md.PORE_FEM
               for on, i in zip(active, element_material))


def solve(m: md.Model, fm: FlowMesh, sc: StageConditions) -> SeepageResult:
    """The core's solve of the flow with the model's settings (D9)."""
    props = {}
    for mat in m.materials:
        if mat.hydraulic is not None:
            props[mat.id] = core_properties(mat.hydraulic)
    f = m.flow
    axi = {"axisymmetric": True} if m.analysis == md.AXISYMMETRIC else {}
    solver = UnsaturatedSeepageSolver(fm.core, props, gamma_w=float(m.water.gamma_w),
                                      relaxation=float(f.relaxation),
                                      max_iterations=int(f.max_iterations),
                                      tolerance=float(f.tolerance),
                                      max_node_switches=f.max_switches, **axi)
    return solver.solve_unsaturated(sc.core())


def stage_flows(ctx, materials_of_stage) -> dict[int, StageFlow]:
    """The flow of every stage that needs one (D7): ``materials_of_stage(k)``
    is the engine's material of every element in stage ``k`` (indices of
    the model's materials). ModelError when a stage cannot be solved: an
    active element without a hydraulic property (D8), two heads at a node,
    no head at all (RF-3), axisymmetry (D2)."""
    m = ctx.model
    out: dict[int, StageFlow] = {}
    last = None
    for k, stage in enumerate(m.stages):
        active = ctx.active_elements(k)
        mats = materials_of_stage(k)
        if not stage_needs_flow(m, active, mats):
            last = None
            continue
        if m.analysis == md.AXISYMMETRIC and not CORE_AXISYMMETRIC:
            raise md.ModelError([Problem(
                "flow", f"stage {stage.id!r}",
                "the flow in axisymmetry waits for the core's solver (spec 017, D2): a "
                "material takes its pore pressure from the flow in an axisymmetric model")])
        missing = sorted({m.materials[i].id for on, i in zip(active, mats)
                          if on and m.materials[i].hydraulic is None})
        if missing:
            raise md.ModelError([Problem(
                "hydraulic", f"material {mid!r}",
                f"is in the flow of stage {stage.id!r} and gives no hydraulic property "
                "(spec 017, D8)") for mid in missing])
        ids = tuple(m.materials[i].id for i in mats)
        fm = flow_mesh(ctx.mesh, active, ids)
        sc = stage_conditions(ctx, fm, k)
        key = (tuple(active), ids, sc)
        if last is not None and last[0] == key:
            prev = out[last[1]]
            out[k] = StageFlow(k, prev.mesh, prev.conditions, prev.result, prev.solved_in,
                               dict(prev.notes))
            last = (key, k)
            continue
        result = solve(m, fm, sc)
        error = result.notes.get("error")
        if error is not None and not result.total_head:
            raise md.ModelError([Problem("flow", f"stage {stage.id!r}",
                                         f"the flow cannot be solved: {error}")])
        notes = {"ignored": sc.ignored, "seepage_face": tuple(sorted(sc.face)),
                 "unknown": len(sc.unknown)}
        out[k] = StageFlow(k, fm, sc, result, k, notes)
        last = (key, k)
    return out
