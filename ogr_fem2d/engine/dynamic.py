# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The dynamic stage of the engine's input (spec 028, D6-D20; docs/motor/
dinamico.md): what a stage says when it lasts in time with its inertia
(``Dynamic``), the rules it obeys (``dynamic_problems``), the system it gives
the solver (``build``) and what is kept of every step (``Recorder``,
``DynamicOutcome``). The formulation is in reference/dynamics.py.

What the engine adds without being asked, and says with the result (rule
12): the reaction of every support that the stage lets go, as a constant
force (D11); the dampers of the sides of a free field (D15); the elastic
moduli of the ground beside a boundary that absorbs, from the laws of its
elements (the tangent of the start of the stage, where the law depends on the
stress).

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from .reference import dynamics as dy
from .reference import loads, triangle
from .reference.dynamics import (ACCELERATION, DISPLACEMENT, FORCE, MOTIONS, VELOCITY, Scheme,
                                 TimeFunction)
from .reference.quadrature import AXISYMMETRIC, rule_for

STANDARD_G = 9.81
#: the channels of a history, in the order they are kept (D20): the displacement, the
#: velocity and the acceleration, the stresses (tension positive) and the strains
CHANNELS = ("ux", "uy", "vx", "vy", "ax", "ay", "sxx", "syy", "szz", "sxy",
            "exx", "eyy", "ezz", "gxy", "n", "v", "m")
#: the channels from this one on are those of a liner (spec 042, D21)
LINER_FIRST = 14


# ------------------------------------------------------------------- the input
@dataclass(frozen=True)
class NodeForce:
    """A force on a node that follows a function of time (total of the ring in
    axisymmetry, as every nodal load)."""
    node: int
    fx: float
    fy: float
    function: TimeFunction


@dataclass(frozen=True)
class SideForce:
    """A traction on a side of an element, as model.EdgeLoad, that follows a
    function of time."""
    element: int
    side: int
    start: tuple[float, float]
    end: tuple[float, float]
    function: TimeFunction
    normal: bool = False


@dataclass(frozen=True)
class NodeMotion:
    """A motion imposed on a component (0 x, 1 y) of a node: a displacement
    since the dynamic stages began, a velocity or an acceleration."""
    node: int
    component: int
    drives: str
    function: TimeFunction
    factor: float = 1.0


@dataclass(frozen=True)
class AbsorbingSide:
    """A side of an element that lets the waves out (D12), into ground like
    the element's or into a ``medium`` (c_L, c_T, unit weight)."""
    element: int
    side: int
    medium: tuple[float, float, float] | None = None


@dataclass(frozen=True)
class WaveInput:
    """A wave that comes in through an absorbing side (D14): the velocity (or
    the acceleration, as ``drives`` says) of its outcrop, or with
    ``outcrop`` False of the wave that goes up, half of it."""
    element: int
    side: int
    motion: tuple[float, float]
    drives: str
    function: TimeFunction
    outcrop: bool = True


@dataclass(frozen=True)
class NodeElement:
    """A spring and a damper to the ground, per component, and a mass, on a
    node (D13)."""
    node: int
    spring: tuple[float, float] = (0.0, 0.0)
    damper: tuple[float, float] = (0.0, 0.0)
    mass: float = 0.0


@dataclass(frozen=True)
class FreeField:
    """A vertical lateral with the free field beyond it (D15): its sides
    (element, side)."""
    sides: tuple[tuple[int, int], ...]


@dataclass(frozen=True)
class Record:
    """A point whose history is kept (D20, D22), in its element; and, for a
    point on a liner, the beams it is on (spec 042, D21): (beam, its place
    from the first node, 0, to the last, 1), two at a node between two."""
    element: int
    x: float
    y: float
    beams: tuple[tuple[int, float], ...] = ()


@dataclass(frozen=True)
class Dynamic:
    """What makes a stage dynamic. Its steps of time are the stage's
    ``steps``, all alike, halved where one does not converge (D7)."""
    duration: float
    #: the time of the functions at its start (that of the dynamic stages)
    start: float = 0.0
    scheme: Scheme = Scheme()
    #: C = alpha M + beta K (D8)
    alpha: float = 0.0
    beta: float = 0.0
    lumped: bool = False
    gravity: float = STANDARD_G
    forces: tuple[NodeForce, ...] = ()
    side_forces: tuple[SideForce, ...] = ()
    motions: tuple[NodeMotion, ...] = ()
    absorbing: tuple[AbsorbingSide, ...] = ()
    inputs: tuple[WaveInput, ...] = ()
    node_elements: tuple[NodeElement, ...] = ()
    free_fields: tuple[FreeField, ...] = ()
    #: of every node free to move, at the start of the first dynamic stage
    initial_velocity: tuple[float, float] = (0.0, 0.0)
    records: tuple[Record, ...] = ()


# ------------------------------------------------------------------- its rules
def _finite(*values) -> bool:
    return all(isinstance(v, (int, float)) and math.isfinite(v) for v in values)


def dynamic_problems(m, i: int, s, add) -> None:
    """The rules of stage ``i`` when it is dynamic, and of what may follow a
    dynamic stage (D18, D19)."""
    if s.dynamic is None:
        if i > 0 and m.stages[i - 1].dynamic is not None:
            add("dynamic", "stage", "a static stage after a dynamic one: what moves has no "
                                    "equilibrium to start from (spec 028, D18)")
        if s.tied:
            add("dynamic", "ties", "only a dynamic stage ties the nodes of two laterals "
                                   "(spec 028, D16)")
        return
    d = s.dynamic
    for why in d.scheme.problems():
        add("dynamic", "scheme", why)
    if not (_finite(d.duration) and d.duration > 0.0 and _finite(d.start) and d.start >= 0.0):
        add("dynamic", "time", "a dynamic stage lasts more than nought, from a time not negative")
    if not (_finite(d.alpha, d.beta) and d.alpha >= 0.0 and d.beta >= 0.0):
        add("dynamic", "damping", "the coefficients of Rayleigh are not negative")
    if not (_finite(d.gravity) and d.gravity > 0.0):
        add("dynamic", "gravity", "the gravity that turns weight into mass is positive")
    if not (len(d.initial_velocity) == 2 and _finite(*d.initial_velocity)):
        add("dynamic", "velocity", "the initial velocity is two finite numbers")
    if any(mat.inertia is not None and not (_finite(mat.inertia) and mat.inertia >= 0.0)
           for mat in m.materials):
        add("dynamic", "mass", "the unit weight of the inertia is not negative")
    if any(mat.undrained or mat.permeability is not None for mat in m.materials) or s.duration:
        add("dynamic", "water", "a dynamic stage in a model with consolidation or with an "
                                "undrained material: the pressure of the water under a wave is "
                                "not in this program (spec 028, D19)")
    if m.infinites:
        add("dynamic", "boundary", "a dynamic stage in a model with an infinite boundary, which "
                                   "is static: an absorbing one lets the waves out (spec 028, "
                                   "D19)")
    if len(s.active) != len(m.elements):
        return
    alive = {n for e, on in enumerate(s.active) if on for n in m.elements[e]}
    alive |= {n for b in m.beams for n in b.nodes}

    def node_ok(n, what) -> bool:
        if isinstance(n, int) and 0 <= n < len(m.nodes) and n in alive:
            return True
        add("dynamic", f"{what} on node {n!r}", "the node is not in the stage")
        return False

    def side_ok(e, side, what) -> bool:
        if not (isinstance(e, int) and 0 <= e < len(m.elements) and s.active[e]):
            add("dynamic", f"{what} on element {e!r}", "the element is not in the stage")
            return False
        if side not in range(4 if len(m.elements[e]) in (4, 8) else 3):
            add("dynamic", f"{what} on element {e}", f"it has no side {side!r}")
            return False
        return True

    def function_ok(f, what) -> None:
        for why in f.problems():
            add("dynamic", what, f"its function of time: {why}")
    for f in d.forces:
        if node_ok(f.node, "force"):
            function_ok(f.function, f"force on node {f.node}")
            if not _finite(f.fx, f.fy):
                add("dynamic", f"force on node {f.node}", "not finite")
    for f in d.side_forces:
        if side_ok(f.element, f.side, "traction"):
            function_ok(f.function, f"traction on element {f.element}")
    held = {2 * r.node + c for r in s.restraints for c, on in ((0, r.x), (1, r.y)) if on}
    held |= {2 * x.node + x.component for x in s.imposed}
    moved: set[int] = set()
    for x in d.motions:
        if not node_ok(x.node, "motion"):
            continue
        where = f"motion on node {x.node}"
        function_ok(x.function, where)
        if x.component not in (0, 1) or x.drives not in MOTIONS or not _finite(x.factor):
            add("dynamic", where, f"a component 0 or 1, what it drives one of {MOTIONS}, and a "
                                  "finite factor")
            continue
        dof = 2 * x.node + x.component
        if dof in held:
            add("dynamic", where, f"component {x.component} is restrained too")
        if dof in moved:
            add("dynamic", where, f"component {x.component} is moved twice")
        moved.add(dof)
        if m.analysis == AXISYMMETRIC and m.nodes[x.node][0] == 0.0 and x.component == 0:
            add("dynamic", where, "a radial motion on the axis: u_r = 0 there by symmetry")
    absorbing = {(a.element, a.side): a for a in d.absorbing}
    if len(absorbing) != len(d.absorbing):
        add("dynamic", "absorbing sides", "one is given twice")
    materials = m.element_material if s.element_material is None else s.element_material

    def ground_ok(e, where) -> None:
        mat = m.materials[materials[e]]
        if type(mat.law).__name__ == "Anisotropic":
            add("dynamic", where, "a boundary that absorbs needs an isotropic ground beside it "
                                  "(spec 028, D12)")
        weight = mat.unit_weight if mat.inertia is None else mat.inertia
        if (s.unit_weights is None or mat.inertia is not None) and not weight > 0.0:
            add("dynamic", where, "the ground beside a boundary that absorbs has no weight: no "
                                  "mass, no waves")
    for a in d.absorbing:
        if not side_ok(a.element, a.side, "absorbing side"):
            continue
        where = f"absorbing side of element {a.element}"
        if a.medium is None:
            ground_ok(a.element, where)
        elif not (len(a.medium) == 3 and _finite(*a.medium) and min(a.medium) > 0.0):
            add("dynamic", where, "its medium is c_L, c_T and a unit weight, all positive")
        if m.analysis == AXISYMMETRIC and all(m.nodes[n][0] == 0.0
                                              for n in _side_nodes(m, a.element, a.side)):
            add("dynamic", where, "it lies on the axis")
    for x in d.inputs:
        if (x.element, x.side) not in absorbing:
            add("dynamic", f"wave through element {x.element}",
                "it comes in through a side that does not absorb (spec 028, D14)")
        function_ok(x.function, f"wave through element {x.element}")
        if x.drives not in (VELOCITY, ACCELERATION) or not _finite(*x.motion):
            add("dynamic", f"wave through element {x.element}",
                "it is given by its velocity or its acceleration, two finite numbers")
    for x in d.node_elements:
        if node_ok(x.node, "spring, damper or mass") and not (
                _finite(*x.spring, *x.damper, x.mass)
                and min(*x.spring, *x.damper, x.mass) >= 0.0):
            add("dynamic", f"spring, damper or mass on node {x.node}", "not negative numbers")
    for k, f in enumerate(d.free_fields):
        _free_field_problems(m, s, d, k, f, side_ok, ground_ok, absorbing, held, moved, add)
    for r in d.records:
        if side_ok(r.element, 0, "history"):
            try:
                loads.local_coordinates(dy.SHAPES[len(m.elements[r.element])],
                                        [m.nodes[n] for n in m.elements[r.element]], r.x, r.y)
            except ValueError as err:
                add("dynamic", f"history in element {r.element}", str(err))
        for j, at in r.beams:
            if not (0 <= j < len(m.beams) and _finite(at) and 0.0 <= at <= 1.0):
                add("dynamic", f"history in element {r.element}",
                    f"beam {j} at {at}: a beam of the model and a place from 0 to 1")
    slaves = set()
    for a, b in s.tied:
        if not (node_ok(a, "tie") and node_ok(b, "tie")):
            continue
        if a == b or b in slaves or a in slaves:
            add("dynamic", f"tie of nodes {a} and {b}", "a node is tied twice, or to itself")
        slaves.add(b)


def _side_nodes(m, e: int, side: int) -> list[int]:
    return [m.elements[e][k] for k in loads.side_nodes(len(m.elements[e]), side)]


def _free_field_problems(m, s, d, k, f, side_ok, ground_ok, absorbing, held, moved, add) -> None:
    where = f"free field {k}"
    if m.analysis == AXISYMMETRIC:
        add("dynamic", where, "a free field is of plane strain: in axisymmetry there is no "
                              "lateral with the same ground beyond it")
        return
    if not f.sides or not all(side_ok(e, side, where) for e, side in f.sides):
        if not f.sides:
            add("dynamic", where, "it has no side")
        return
    chains = []
    for e, side in f.sides:
        ground_ok(e, where)
        if (e, side) in absorbing:
            add("dynamic", where, f"a side of element {e} is an absorbing one too: the free "
                                  "field absorbs already")
        nodes = _side_nodes(m, e, side)
        chains.append(sorted(nodes, key=lambda n: m.nodes[n][1]))
    xs = [m.nodes[n][0] for c in chains for n in c]
    size = max(abs(x) for x in xs) + max(abs(m.nodes[n][1]) for c in chains for n in c)
    if max(xs) - min(xs) > 1e-9 * max(size, 1.0):
        add("dynamic", where, "its lateral is not vertical")
        return
    chains.sort(key=lambda c: m.nodes[c[0]][1])
    if any(a[-1] != b[0] for a, b in zip(chains, chains[1:])):
        add("dynamic", where, "its sides are not one after another")
        return
    bottom = chains[0][0]
    own = set(f.sides)
    for c in (0, 1):
        if 2 * bottom + c in held or 2 * bottom + c in moved:
            continue
        if not any(bottom in _side_nodes(m, *key) for key in absorbing if key not in own):
            add("dynamic", where, f"its base (node {bottom}) is neither held, nor moved, nor on an "
                                  "absorbing side in " + "xy"[c] + " (spec 028, D15)")


# -------------------------------------------------------- the system of a stage
@dataclass
class Carried:
    """What a dynamic stage leaves the next one, on every dof of the model
    (two per node, the rotations, the bolts'): the displacement since the
    dynamic stages began, the velocity, the acceleration, the states of the
    columns, and the reactions that go on acting on what was let go (dof -> force)."""
    displacement: np.ndarray
    velocity: np.ndarray
    acceleration: np.ndarray
    columns: tuple | None = None
    released: dict = field(default_factory=dict)


def densities(m, stage, materials, active, gravity: float, per: int) -> np.ndarray:
    """The density of every active element (D6): the unit weight of its
    inertia over the gravity, or its unit weight in the stage; where the
    weight goes by points (the saturated one below a water table), its mean
    by the weights of the element's rule."""
    if not len(active):
        return np.zeros(0)
    own = [m.materials[materials[e]] for e in active]
    out = np.array([x.unit_weight if x.inertia is None else x.inertia for x in own], dtype=float)
    if stage.unit_weights is not None:
        w = np.array([w for _p, w in m.rule.points])
        weights = np.asarray(stage.unit_weights, dtype=float)
        values = []
        for e in active:
            rng = m.points_of(e)
            c = m.cut(e)
            # a cut element (spec 036, D6): the weights of its points
            wg = w if c is None else np.array([q.weight for q in c.points])
            values.append(float(weights[rng.start:rng.stop] @ wg / wg.sum()))
        out = np.where([x.inertia is None for x in own], np.array(values), out)
    return out / gravity


def wave_moduli(material, points, stresses, states, axisymmetric: bool) -> tuple[float, float]:
    """(lambda, G) of the ground of an element, the mean of its points: of
    its E and nu, or of its tangent with no increment where the law depends
    on the stress."""
    from .model import law_at
    out = []
    for g in points:
        law = law_at(material, g)
        if getattr(law, "stress_dependent", False) or not hasattr(law, "young"):
            zero = (0.0,) * (4 if axisymmetric else 3)
            state = tuple(states[g] or ())[:law.n_state]
            tangent = law.integrate(tuple(stresses[g]), state, zero).tangent
            shear = float(tangent[-1][-1])
            out.append((0.5 * float(tangent[0][0] + tangent[1][1]) - 2.0 * shear, shear))
        else:
            shear = law.young / (2.0 * (1.0 + law.poisson))
            out.append((2.0 * shear * law.poisson / (1.0 - 2.0 * law.poisson), shear))
    return tuple(float(x) for x in np.mean(out, axis=0))


def build(m, i: int, stage, active, local_dof: dict, n_dofs: int, beams, stresses, states,
          per: int, constrained: set[int], imposed: dict[int, float], carried: Carried, dofs
          ) -> tuple[dy.SystemDynamics, dict]:
    """(the dynamics of stage ``i`` on the dofs of its system, notes): the
    ``active`` elements, ``local_dof`` from the model's dofs to the
    system's, ``dofs`` back, ``imposed`` the increment of the static
    displacements imposed (local dof -> value: they happen in the first
    step)."""
    from .model import material_of
    d = stage.dynamic
    axi = m.analysis == AXISYMMETRIC
    materials = material_of(m, i)
    rho = densities(m, stage, materials, active, d.gravity, per)
    where = {e: k for k, e in enumerate(active)}
    local_node = {n: local_dof[2 * n] // 2 for e in active for n in m.element_nodes(e)}
    whole = [e for e in active if m.cut(e) is None]
    elements = [tuple(local_node[n] for n in m.elements[e]) for e in whole]
    xy_local = np.zeros((max(local_node.values(), default=-1) + 1, 2))
    for n, k in local_node.items():
        xy_local[k] = m.nodes[n]
    mass = dy.mass_matrix(xy_local, elements, rho[[where[e] for e in whole]], n_dofs, axi,
                          d.lumped)
    if len(whole) < len(active):
        # the elements an XFEM joint cuts (spec 036, D6): the mass of each part,
        # on its copies
        blocks = []
        for e in active:
            c = m.cut(e)
            if c is None:
                continue
            xy = [m.nodes[n] for n in m.elements[e]]
            for nodes, triangles in c.parts:
                blocks.append(([local_node[n] for n in nodes],
                               dy.part_mass(xy, triangles, float(rho[where[e]]), d.lumped)))
        mass = dy.add_masses(mass, blocks, n_dofs)
    extra = np.zeros(n_dofs)
    if beams:
        extra += dy.beam_mass_diagonal(beams, d.gravity, n_dofs)
    springs, dampers = np.zeros(n_dofs), np.zeros(n_dofs)
    for x in d.node_elements:
        for c in (0, 1):
            k = local_dof[2 * x.node + c]
            springs[k] += x.spring[c]
            dampers[k] += x.damper[c]
            extra[k] += x.mass
    from scipy.sparse import diags
    if extra.any():
        mass = (mass + diags(extra)).tocsr()
    moduli: dict[int, tuple[float, float]] = {}

    def ground(e: int) -> tuple[float, float, float]:
        if e not in moduli:
            moduli[e] = wave_moduli(m.materials[materials[e]], m.points_of(e),
                                    stresses, states, axi)
        return (*moduli[e], float(rho[where[e]]))

    def impedance(e: int, medium=None) -> tuple[float, float]:
        if medium is not None:
            return medium[0] * medium[2] / d.gravity, medium[1] * medium[2] / d.gravity
        lam, g, r = ground(e)
        return math.sqrt(r * (lam + 2.0 * g)), math.sqrt(r * g)
    blocks, side_blocks = [], {}

    def absorb(e: int, side: int, medium=None) -> None:
        nodes = _side_nodes(m, e, side)
        xy = [m.nodes[n] for n in nodes]
        if m.cut(e) is None:
            z = dy.side_matrix(xy, *impedance(e, medium), axi)
        else:
            # a side a joint crosses (spec 042, D25): part by part, on its copies
            from .analysis import cut_side
            stretches = cut_side(m, e, side)
            nodes = list(dict.fromkeys(n for ns, _s0, _s1 in stretches for n in ns))
            z = np.zeros((2 * len(nodes), 2 * len(nodes)))
            for ns, s0, s1 in stretches:
                k = [2 * nodes.index(n) + c for n in ns for c in (0, 1)]
                z[np.ix_(k, k)] += dy.side_matrix(xy, *impedance(e, medium), axi, s0, s1)
        at = [local_dof[2 * n + c] for n in nodes for c in (0, 1)]
        blocks.append((at, z))
        side_blocks[(e, side)] = (nodes, at, z)
    for a in d.absorbing:
        absorb(a.element, a.side, a.medium)
    for f in d.free_fields:
        for e, side in f.sides:
            absorb(e, side)
    c_matrix = dy.assemble(blocks, n_dofs)
    if dampers.any():
        c_matrix = (c_matrix + diags(dampers)).tocsr()
    # the forces that change in time, one vector per function and kind
    vectors: dict = {}

    def push(function, drives, at, values) -> None:
        v = vectors.setdefault((function, drives), np.zeros(n_dofs))
        for k, x in zip(at, values):
            v[k] += x
    for f in d.forces:
        push(f.function, FORCE, [local_dof[2 * f.node], local_dof[2 * f.node + 1]], (f.fx, f.fy))
    for f in d.side_forces:
        nodes = _side_nodes(m, f.element, f.side)
        xy = [m.nodes[n] for n in nodes]
        if m.cut(f.element) is None:
            parts = [(nodes, loads.edge_forces(xy, f.start, f.end, f.normal, axi))]
        else:
            from .analysis import cut_side
            parts = [(ns, loads.stretch_forces(xy, s0, s1, f.start, f.end, f.normal, axi))
                     for ns, s0, s1 in cut_side(m, f.element, f.side)]
        for ns, forces in parts:
            push(f.function, FORCE, [local_dof[2 * n + c] for n in ns for c in (0, 1)],
                 [x for pair in forces for x in pair])
    for w in d.inputs:
        nodes, at, z = side_blocks[(w.element, w.side)]
        times = 1.0 if w.outcrop else 2.0
        push(w.function, w.drives, at, z @ np.tile(np.asarray(w.motion, dtype=float) * times,
                                                   len(nodes)))
    # what moves: one motion per dof, a copy with its root
    motions: dict[int, dy.Motion] = {}
    for x in d.motions:
        k = local_dof[2 * x.node + x.component]
        motions[k] = dy.Motion(k, x.drives, x.function, x.factor)
    w0 = np.asarray(carried.displacement)[dofs]
    for k, value in imposed.items():
        motions[k] = dy.Motion(k, DISPLACEMENT, TimeFunction(points=((0.0, float(w0[k] + value)),)))
    ties = []
    for a, b in stage.tied:
        for c in (0, 1):
            ka, kb = local_dof[2 * a + c], local_dof[2 * b + c]
            if ka == kb:
                continue
            ties.append((kb, ka))
            if ka in constrained or kb in constrained:
                constrained.update((ka, kb))
            for k, o in ((ka, kb), (kb, ka)):
                if k in motions and o not in motions:
                    motions[o] = dy.Motion(o, motions[k].drives, motions[k].function,
                                           motions[k].factor)
    columns = tuple(_column(m, d, f, ground, local_dof, constrained, motions, side_blocks)
                    for f in d.free_fields)
    v0 = np.asarray(carried.velocity)[dofs].copy()
    v0[list(constrained)] = 0.0
    system = dy.SystemDynamics(
        d.duration, mass, d.scheme, d.start, d.alpha, d.beta, c_matrix,
        diags(springs).tocsr() if springs.any() else None,
        tuple((f, v, drives) for (f, drives), v in vectors.items()), tuple(motions.values()),
        columns, d.lumped, w0, v0, np.asarray(carried.acceleration)[dofs], carried.columns,
        tuple(ties))
    plastic = any(type(m.materials[materials[e]].law).__name__ != "Elastic"
                  for f in d.free_fields for e, _s in f.sides)
    return system, {"columns": len(columns), "elastic_columns": bool(columns) and plastic,
                    "mass": float(mass.sum() / 2.0)}


def _column(m, d, f: FreeField, ground, local_dof, constrained, motions, side_blocks
            ) -> dy.SystemColumn:
    chains = []
    for e, side in f.sides:
        nodes = sorted(_side_nodes(m, e, side), key=lambda n: m.nodes[n][1])
        chains.append((m.nodes[nodes[0]][1], e, nodes))
    chains.sort()
    first = chains[0][1]
    own = m.nodes[chains[0][2][0]][0]
    centre = np.mean([m.nodes[n][0] for n in m.elements[first]])
    bottom = chains[0][2][0]
    mine = set(f.sides)
    base = []
    for c in (0, 1):
        k = local_dof[2 * bottom + c]
        if k in motions:
            base.append(dy.ColumnBase(dy.MOVED, motions[k]))
            continue
        if k in constrained:
            base.append(dy.ColumnBase(dy.HELD))
            continue
        # on the medium of the absorbing side under the model: the impedance of that side, per
        # unit of its length
        key = next(q for q, (nodes, _at, _z) in side_blocks.items()
                   if q not in mine and bottom in nodes)
        a = next(x for x in d.absorbing if (x.element, x.side) == key)
        if a.medium is not None:
            zl, zt = (a.medium[0] * a.medium[2] / d.gravity, a.medium[1] * a.medium[2] / d.gravity)
        else:
            lam, g, r = ground(a.element)
            zl, zt = math.sqrt(r * (lam + 2.0 * g)), math.sqrt(r * g)
        z = zt if c == 0 else zl
        base.append(dy.ColumnBase(dy.ABSORBING, None, z, tuple(
            (z * w.motion[c] * (1.0 if w.outcrop else 2.0), w.function, w.drives)
            for w in d.inputs if (w.element, w.side) == key)))
    return dy.SystemColumn(
        tuple((tuple((local_dof[2 * n], local_dof[2 * n + 1]) for n in nodes),
               tuple(m.nodes[n][1] for n in nodes)) for _y, _e, nodes in chains),
        tuple(ground(e) for _y, e, _n in chains), 1.0 if own > centre else -1.0, tuple(base))


# --------------------------------------------------------- what is kept of a step
@dataclass
class DynamicOutcome:
    """The dynamic part of the end of a stage (D20), on the nodes of the
    model: the time of the functions, the velocity and the acceleration (2
    per node), the largest |u|, |v| and |a| of each component in the stage;
    the times of its steps and, per record and time, the ``CHANNELS``; how
    it was solved; what the next dynamic stage starts from."""
    time: float
    velocity: tuple[float, ...]
    acceleration: tuple[float, ...]
    largest_displacement: tuple[float, ...]
    largest_velocity: tuple[float, ...]
    largest_acceleration: tuple[float, ...]
    times: np.ndarray
    records: np.ndarray                      # (record, time, channel)
    error: float
    smallest_step: float
    largest_step: float
    notes: dict
    carried: Carried


class Recorder:
    """Hears every step converged (solver.solve_stage, ``observe``): the
    histories of the records and the largest values of every dof."""

    def __init__(self, m, stage, active, local_dof, start_displacement, per: int,
                 beam_ends=None):
        self.axi = m.analysis == AXISYMMETRIC
        self.start = np.asarray(start_displacement, dtype=float)
        n = len(self.start)
        self.largest = [np.zeros(n) for _ in range(3)]
        self.times: list[float] = []
        self.rows: list[np.ndarray] = []
        self.points = []
        # (beams, results) -> {beam: its (N, V, M, N, V, M)}, of those asked
        # and in the stage (spec 042, D21)
        self.beam_ends = beam_ends
        self.on_beams = [r.beams for r in stage.dynamic.records]
        # where the points of each active element start among those of the
        # system (a cut element has those of its parts: spec 036, D6)
        where, at = {}, 0
        for e in active:
            where[e] = at
            at += len(m.points_of(e))
        for r in stage.dynamic.records:
            element = m.elements[r.element]
            shape = dy.SHAPES[len(element)]
            xy = [m.nodes[k] for k in element]
            local = loads.local_coordinates(shape, xy, r.x, r.y)
            c = m.cut(r.element)
            if c is not None:
                element, at_part = _record_part(c, local)
            big_n = np.asarray(shape.shape_functions(*local))
            on_axis = self.axi and r.x == 0.0
            if on_axis:
                # the hoop strain on the axis is the radial one there (its limit)
                b3 = np.asarray(triangle.b_matrix(shape, xy, *local)[0])
                b = np.vstack([b3[0], b3[1], b3[0], b3[2]])
            else:
                b = np.asarray(triangle.b_matrix(shape, xy, *local, axisymmetric=self.axi)[0])
                if not self.axi:
                    b = np.vstack([b[0], b[1], np.zeros(b.shape[1]), b[2]])
            dofs = np.array([[local_dof[2 * k], local_dof[2 * k + 1]] for k in element])
            first = where[r.element]
            if c is not None:
                # the stress of the part it is in: the mean of its points
                self.points.append((big_n, b, dofs, first + np.asarray(at_part),
                                    np.full(len(at_part), 1.0 / len(at_part))))
                continue
            self.points.append((big_n, b, dofs, np.arange(first, first + per),
                                stress_weights(len(element), m.analysis, local,
                                               m.full_integration)))

    def __call__(self, t: float, displacement, dynamics, stresses, beams=None) -> None:
        u = self.start + displacement
        for k, x in enumerate((u, dynamics.v, dynamics.a)):
            np.maximum(self.largest[k], np.abs(x), out=self.largest[k])
        self.times.append(t)
        if not self.points:
            return
        # without a liner, no channels of one
        asked = {j for on in self.on_beams for j, _at in on}
        rows = np.empty((len(self.points), len(CHANNELS) if asked else LINER_FIRST))
        for k, (big_n, b, dofs, at, weights) in enumerate(self.points):
            rows[k, 0:2] = big_n @ u[dofs]
            rows[k, 2:4] = big_n @ dynamics.v[dofs]
            rows[k, 4:6] = big_n @ dynamics.a[dofs]
            rows[k, 6:10] = weights @ stresses[at]
            rows[k, 10:14] = b @ u[dofs].ravel()
        rows[:, LINER_FIRST:] = np.nan
        if asked and self.beam_ends is not None:
            ends = self.beam_ends(asked, beams)
            for k, on in enumerate(self.on_beams):
                # between the ends of its beam, and the mean of two at a node
                got = [(1.0 - at) * np.asarray(ends[j][:3]) + at * np.asarray(ends[j][3:])
                       for j, at in on if j in ends]
                if got:
                    rows[k, LINER_FIRST:] = sum(got) / len(got)
        self.rows.append(rows)

    def records(self) -> np.ndarray:
        if not self.rows:
            return np.zeros((len(self.points), len(self.times), len(CHANNELS)))
        return np.stack(self.rows, axis=1)


def _record_part(c, local) -> tuple[tuple[int, ...], list[int]]:
    """(the nodes of the part of cut element ``c`` that holds the local point,
    the indices of its points in the element's)."""
    xi, eta = local[1], local[2]
    for nodes, triangles in c.parts:
        for (x0, y0), (x1, y1), (x2, y2) in triangles:
            det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            a = ((x1 - xi) * (y2 - eta) - (x2 - xi) * (y1 - eta)) / det
            b = ((x2 - xi) * (y0 - eta) - (x0 - xi) * (y2 - eta)) / det
            if min(a, b, 1.0 - a - b) >= -1e-9:
                return tuple(nodes), [k for k, q in enumerate(c.points)
                                      if tuple(q.nodes) == tuple(nodes)]
    raise ValueError("a record in none of the parts of its element")


def stress_weights(n_nodes: int, analysis: str, local, full: bool = False) -> np.ndarray:
    """How the stresses of the integration points of an element make the one
    at ``local`` (D20): the least-squares fit of 1, xi and eta (and xi eta on
    a quadrilateral) to them, exact for a linear field; the value itself in
    a three-node triangle."""
    rule = rule_for(n_nodes, analysis, full)

    def basis(p):
        if n_nodes == 3:
            return [1.0]
        if n_nodes == 6:
            return [1.0, p[1], p[2]]
        return [1.0, p[0], p[1], p[0] * p[1]]
    a = np.array([basis(p) for p, _w in rule.points])
    return np.asarray(basis(local)) @ np.linalg.pinv(a)
