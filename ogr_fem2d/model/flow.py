# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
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

**The transient flow** (spec 018, D2, D4, D5, D13, D19) is the core's
(``TransientSeepageSolver``: Richards' equation in mixed form, backward
Euler, the modified Picard of Celia, Bouloutas and Zarba 1990, lumped
storage). Stage k evolves from t(k-1) to t(k) (t(-1) = 0; the times of the
stages, ``Stage.time``, grow strictly) with its conditions and the
materials of the stage, from the head at the end of the stage before: one
core stage of span t(k) - t(k-1), with ``initial_head`` that head. The first
stage starts from the steady flow of its own conditions (the core's, when
``initial`` is ``steady``: with time 0 the stage IS that steady flow) or
from a uniform pressure head P0 (h = y + P0 at every node), or from a water
table of the model (spec 041, D18: h = its height over every node, p
hydrostatic under it and suction over it; it must cover the flow). The
active elements of the flow are the same in every stage (a domain that
changes in time is for a later spec). Every material of the flow needs its
mv (D4): **Ss = gamma_w mv here, the one place** (``storage_mv`` and
``core_properties``). It is given, or that of its elasticity (spec 041, D5):

    mv = 1/E_oed + n/K_w,   E_oed = E (1 - nu) / ((1 + nu)(1 - 2 nu))

(Zienkiewicz and Taylor 2000, Eqs. 19.69 and 19.77, the grains
incompressible, for a soil that only strains upwards: Terzaghi's), the
constant elasticity of the law; a law whose stiffness changes with the
stress, or an E that changes with depth, is refused. And it needs its
retention (D3) where it may lose its saturation: a material without one
stays saturated (spec 041, D17), its stored water the elastic one alone; a
stage that leaves suction at a node of it is refused. The time steps of a stage are the core's automatic
number (``time_steps`` 0) or the model's; the Picard passes of a step,
``step_iterations``; the tolerance and the relaxation, the steady ones.

**Axisymmetry** (D2): the core solves it since v0.2.24 (``SeepageSolver(
axisymmetric=True)``, r = x, every integral per radian); with a core
without it, it is refused with its reason. This program speaks of the
whole ring (the convention of its point loads, spec 002, D2), and the one
place that converts is here and in ``results/flow.as_stored``: a flow at a
vertex given for the ring goes to the core over 2 pi (``RING``); the
reactions and the fluxes come back times 2 pi. An infiltration is a
velocity (m/s), per area: it goes as it is.

Author: Samuel Sáez López
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from ogr_core.fem import BCType, Element, Mesh, Node, SeepageBoundaryConditions, SeepageResult
import inspect
import math

from ogr_core.fem.seepage import (SeepageSolver, TransientSeepageSolver, TransientStage,
                                  UnsaturatedSeepageSolver)
from ogr_core.hydraulic import HydraulicProperties, PermeabilityModel

from ..engine.model import Problem
from . import conditions as cnd
from . import model as md
from .cracks import y_on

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


#: the laws with one elastic stiffness, whatever the stress: those an mv can
#: come from (spec 041, D5)
STORAGE_LAWS = (md.ELASTIC_LAW, md.MOHR_COULOMB, md.DRUCKER_PRAGER, md.HOEK_BROWN,
                md.POWER_CURVE)


def no_elastic_mv(mat: md.Material) -> str | None:
    """Why the mv of a material cannot come from its elasticity (spec 041,
    D5), or None when it can."""
    if mat.law not in STORAGE_LAWS:
        return (f"its law {mat.law!r} has no stiffness of its own that the stress does not "
                "change: give its mv")
    if any(v.parameter == "E" for v in mat.variations):
        return "its E changes with depth, and the flow takes one mv per material: give it"
    if mat.E is None or mat.nu is None:
        return "it has no E and nu"
    return None


def storage_mv(mat: md.Material) -> float | None:
    """The mv (1/kPa) of a material for the storage of a transient: the one
    given, or that of its elasticity, 1/E_oed + n/K_w (the module's notes;
    spec 041, D5). None: not given, or it cannot be had."""
    h = mat.hydraulic
    if h is None or h.mv_source != md.MV_ELASTICITY:
        return None if h is None else h.mv
    if no_elastic_mv(mat) is not None:
        return None
    E, nu = float(mat.E), float(mat.nu)
    water = float(mat.porosity) / float(mat.fluid_bulk) if mat.fluid_bulk is not None else 0.0
    return (1.0 + nu) * (1.0 - 2.0 * nu) / (E * (1.0 - nu)) + water


def core_properties(h: md.Hydraulic, gamma_w: float | None = None, mv: float | None = None
                    ) -> HydraulicProperties:
    """The core's hydraulic properties of a model's (spec 017, D4, D8):
    with the retention where given (spec 018, D3: theta_s, theta_r, and the
    alpha and n of its own when the function k(psi) is not van Genuchten's,
    which the core reads as ``wc_alpha`` and ``vg_n``) and, with
    ``gamma_w``, the specific storage gamma_w mv (D4), ``mv`` that of
    ``storage_mv`` or, without it, the one given. Without a retention, and
    with ``gamma_w``, the water of its pores is constant (spec 041, D17:
    theta_r = theta_s), and only the elastic storage is left."""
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
    if h.wc_sat is not None:
        values["wc_sat"] = float(h.wc_sat)
    if h.wc_res is not None:
        values["wc_res"] = float(h.wc_res)
    if h.model != "van_genuchten":
        if h.wc_alpha is not None:
            values["wc_alpha"] = float(h.wc_alpha)
        if h.wc_n is not None:
            values["vg_n"] = float(h.wc_n)
    if gamma_w is not None:
        mv = h.mv if mv is None else mv
        if mv is not None:
            values["specific_storage"] = float(gamma_w) * float(mv)
        if not h.has_retention():
            content = 0.0 if h.wc_sat is None else float(h.wc_sat)
            values["wc_sat"] = values["wc_res"] = content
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


def canonical_nodes(mesh: md.StoredMesh, origin=None) -> np.ndarray:
    """Every node of the mesh, or the node it is a copy of (spec 015: a
    joint splits a node into copies; the flow sees one). ``origin``, the
    node of the stored mesh of every node of a mesh with the copies of the
    XFEM joints (spec 036, D5: they are one node of the flow too); None
    without them."""
    n_stored = len(mesh.nodes) if origin is None else 1 + max(origin, default=-1)
    canon = np.arange(max(len(mesh.nodes), n_stored))
    for original, copies in mesh.copies.items():
        for c in copies:
            canon[c] = original
    if origin is None:
        return canon
    return np.array([canon[o] for o in origin], dtype=int)


def xfem_origin(ctx):
    """The node of the stored mesh of every node of ``ctx.mesh`` when it has
    the copies of XFEM joints (spec 036, D5), else None."""
    laid = getattr(ctx, "xfem", None)
    return None if laid is None else tuple(laid.enrichment.origin)


def flow_mesh(mesh: md.StoredMesh, active, element_material, origin=None) -> FlowMesh:
    """The mesh of the flow of the active elements, each triangle with the
    id of its material (``element_material[e]``, a string); ``origin`` as in
    ``canonical_nodes`` (the XFEM joints, spec 036, D5)."""
    canon = canonical_nodes(mesh, origin)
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

    def point_pressures(self, xy, per_point, gamma_w: float) -> list[float | None]:
        """gamma_w (h - y) at every integration point (``xy``, element by
        element, ``per_point`` each, or ``per_point`` the element of every
        point: spec 036, D11), linear in the triangle of the flow that holds
        it; None at the points of an element the flow does not have."""
        core, head = self.mesh.core, self.result.total_head
        out: list[float | None] = []
        for g, (x, y) in enumerate(xy):
            e = g // per_point if isinstance(per_point, int) else per_point[g]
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


def _properties(m: md.Model) -> dict:
    """The core's hydraulic properties of every material that has one,
    with its storage (spec 018, D4)."""
    gamma_w = float(m.water.gamma_w)
    return {mat.id: core_properties(mat.hydraulic, gamma_w, storage_mv(mat))
            for mat in m.materials
            if mat.hydraulic is not None}


def _solver(m: md.Model, fm: FlowMesh, transient: bool = False):
    f = m.flow
    axi = {"axisymmetric": True} if m.analysis == md.AXISYMMETRIC else {}
    kind = UnsaturatedSeepageSolver
    if transient:
        kind = TransientSeepageSolver
        axi.update(time_steps=int(f.time_steps), max_picard=int(f.step_iterations))
    return kind(fm.core, _properties(m), gamma_w=float(m.water.gamma_w),
                relaxation=float(f.relaxation), max_iterations=int(f.max_iterations),
                tolerance=float(f.tolerance), max_node_switches=f.max_switches, **axi)


def solve(m: md.Model, fm: FlowMesh, sc: StageConditions) -> SeepageResult:
    """The core's solve of the flow with the model's settings (D9)."""
    return _solver(m, fm).solve_unsaturated(sc.core())


def _refuse_materials(m: md.Model, stage, active, mats, transient: bool) -> None:
    """ModelError when an active material of the flow of a stage lacks what
    the flow needs: its hydraulic property (spec 017, D8), and in a
    transient its mv (spec 018, D4), or the elasticity it comes from (spec
    041, D5); with a chi, its retention in any flow (D8). The retention of
    the others is asked where a stage leaves suction (``_refuse_suction``),
    but one given in part is refused here: it would do nothing, unsaid."""
    problems = []
    for mid in sorted({m.materials[i].id for on, i in zip(active, mats) if on}):
        mat = m.material(mid)
        h = mat.hydraulic
        if h is None:
            where = f"material {mid!r}" + (f" ({mat.name})" if mat.name else "")
            problems.append(Problem("hydraulic", where,
                                    f"is in the flow of stage {stage.id!r} and gives no "
                                    "hydraulic property (spec 017, D8)"))
            continue
        if mat.chi != "none" and not h.has_retention():
            problems.append(Problem("hydraulic", f"material {mid!r}",
                                    f"needs its retention for its chi {mat.chi!r} (no default, "
                                    f"spec 018, D3): {', '.join(h.missing_retention())} not "
                                    "given"))
        elif transient and h.part_of_retention():
            problems.append(Problem("hydraulic", f"material {mid!r}",
                                    "gives its retention in part, and a transient flow would "
                                    f"not use it: {', '.join(h.missing_retention())} not given "
                                    "(all of it, or none; spec 041, D17)"))
        if transient and h.mv_source == md.MV_ELASTICITY:
            why = no_elastic_mv(mat)
            if why is not None:
                problems.append(Problem("hydraulic", f"material {mid!r}",
                                        f"takes its mv from its elasticity, and {why} (spec "
                                        "041, D5)"))
        elif transient and h.mv is None:
            problems.append(Problem("hydraulic", f"material {mid!r}",
                                    "needs its mv for a transient flow (no default, spec 018, "
                                    "D4)"))
    if problems:
        raise md.ModelError(problems)


def _refuse_suction(m: md.Model, stage, fm: FlowMesh, head, when: str) -> None:
    """ModelError when a material without its retention has suction at a
    node (spec 041, D17): its pores would empty, and how is what is not
    given. Within the tolerance of the heads it is none."""
    hair = float(m.flow.tolerance)
    worst: dict[str, tuple[float, int]] = {}
    for e in fm.core.elements:
        if m.material(e.material_id).hydraulic.has_retention():
            continue
        for n in e.nodes:
            p = head[n] - fm.core.nodes[n].y
            if p < -hair and p < worst.get(e.material_id, (0.0, 0))[0]:
                worst[e.material_id] = (p, n)
    if worst:
        raise md.ModelError([Problem(
            "hydraulic", f"material {mid!r}",
            f"has suction {when} of stage {stage.id!r} (a pressure head of {p:.6g} m at "
            f"({fm.core.nodes[n].x:.6g}, {fm.core.nodes[n].y:.6g})) and no retention: a transient "
            "flow that empties its pores needs "
            f"{', '.join(m.material(mid).hydraulic.missing_retention())} (spec 041, D17)")
            for mid, (p, n) in sorted(worst.items())])


def _initial_head(m: md.Model, stage, fm: FlowMesh) -> list[float]:
    """The head the transient starts from, not the steady one (spec 018, D5;
    spec 041, D18). ModelError where the water table does not cover the
    flow."""
    f = m.flow
    if f.initial != "water_table":
        p0 = float(f.initial_pressure_head)
        return [n.y + p0 for n in fm.core.nodes]
    line = m.water_surface(f.initial_surface).vertices
    head = [y_on(line, n.x) for n in fm.core.nodes]
    out = [n.x for n, h in zip(fm.core.nodes, head) if h is None]
    if out:
        raise md.ModelError([Problem(
            "flow", f"stage {stage.id!r}",
            f"the water table {f.initial_surface!r} the transient starts from does not cover "
            f"x = {out[0]:.6g}: draw it over the whole flow (spec 041, D18)")])
    return [float(h) for h in head]


def _transient_flows(ctx, materials_of_stage) -> dict[int, StageFlow]:
    """The transient flow of every stage (the module's notes; spec 018,
    D2, D5, D13, D19). ModelError when it cannot be solved: a stage without
    its time, times that do not grow, a stage of no time that is not the
    first from the steady field, a domain that changes, a material without
    what the flow needs, no head at all."""
    m = ctx.model
    f = m.flow
    times = [s.time for s in m.stages]
    first = m.stages[0]
    if any(t is None for t in times):
        raise md.ModelError([Problem("flow", f"stage {s.id!r}",
                                     "has no time, and the flow is transient (spec 018, D2)")
                             for s in m.stages if s.time is None])
    if any(b <= a for a, b in zip(times, times[1:])):
        raise md.ModelError([Problem("flow", "stages", "the times of the stages of a transient "
                                     f"flow must grow strictly: {times} (spec 018, D2)")])
    if times[0] == 0.0 and f.initial != "steady":
        raise md.ModelError([Problem("flow", f"stage {first.id!r}",
                                     "has no time to evolve from the head imposed: "
                                     "a stage of time 0 is the steady flow of its conditions "
                                     "(spec 018, D2, D5)")])
    actives = [tuple(ctx.active_elements(k)) for k in range(len(m.stages))]
    changed = [m.stages[k].id for k in range(1, len(m.stages)) if actives[k] != actives[0]]
    if changed:
        raise md.ModelError([Problem("flow", f"stage {sid!r}",
                                     "changes the elements of the flow, and a transient flow "
                                     "keeps them in every stage (spec 018, D2)")
                             for sid in changed])
    if m.analysis == md.AXISYMMETRIC and not CORE_AXISYMMETRIC:
        raise md.ModelError([Problem("flow", f"stage {first.id!r}",
                                     "the flow in axisymmetry waits for the core's solver "
                                     "(spec 017, D2)")])
    out: dict[int, StageFlow] = {}
    head = None
    for k, stage in enumerate(m.stages):
        mats = materials_of_stage(k)
        _refuse_materials(m, stage, actives[k], mats, True)
        ids = tuple(m.materials[i].id for i in mats)
        fm = flow_mesh(ctx.mesh, actives[k], ids, xfem_origin(ctx))
        sc = stage_conditions(ctx, fm, k)
        solver = _solver(m, fm, transient=True)
        span = times[k] - (times[k - 1] if k else 0.0)
        bcs = sc.core()
        if head is None and f.initial == "steady":
            results = solver.solve_transient([TransientStage(time=span, bcs=bcs)])
        else:
            if head is None:
                head = _initial_head(m, stage, fm)
            results = solver.solve_transient([TransientStage(time=span, bcs=bcs)],
                                             initial_head=list(head))
        result = results[0]
        error = result.notes.get("error")
        if error is not None and not result.total_head:
            raise md.ModelError([Problem("flow", f"stage {stage.id!r}",
                                         f"the flow cannot be solved: {error}")])
        start = head if head is not None else (
            solver.initial_result.total_head if solver.initial_result is not None else None)
        if k == 0 and start is not None:
            _refuse_suction(m, stage, fm, start, "at the start")
        _refuse_suction(m, stage, fm, result.total_head, "at the end")
        if span == 0.0 and solver.initial_result is not None:
            # the stage IS the steady flow (the core's): its result, with its
            # velocities and reactions, and the stage's notes
            steady = solver.initial_result
            steady.notes.update({k2: v for k2, v in result.notes.items()
                                 if k2 not in steady.notes})
            result = steady
        stored = solver.stored_water(result.total_head)
        before = stored if start is None else solver.stored_water(start)
        notes = {"ignored": sc.ignored, "seepage_face": tuple(sorted(sc.face)),
                 "unknown": len(sc.unknown), "time": float(times[k]), "span": float(span),
                 "time_steps": int(result.notes.get("time_steps", 0)),
                 "dt": float(result.notes.get("dt", 0.0)), "stored_water": float(stored),
                 "storage_change": float(stored - before)}
        if k == 0:
            notes["initial"] = f.initial
            if "initial_state_converged" in result.notes:
                notes["initial_converged"] = bool(result.notes["initial_state_converged"])
        out[k] = StageFlow(k, fm, sc, result, k, notes)
        head = list(result.total_head)
    return out


def stage_flows(ctx, materials_of_stage) -> dict[int, StageFlow]:
    """The flow of every stage that needs one (D7): ``materials_of_stage(k)``
    is the engine's material of every element in stage ``k`` (indices of
    the model's materials). ModelError when a stage cannot be solved: an
    active element without a hydraulic property (D8), two heads at a node,
    no head at all (RF-3), axisymmetry (D2)."""
    m = ctx.model
    if m.flow.transient:
        return _transient_flows(ctx, materials_of_stage)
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
        _refuse_materials(m, stage, active, mats, False)
        ids = tuple(m.materials[i].id for i in mats)
        fm = flow_mesh(ctx.mesh, active, ids, xfem_origin(ctx))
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
