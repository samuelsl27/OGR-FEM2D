# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The analysis: an EngineModel (model.py) solved stage after stage (spec 002,
RF-5 and RF-9; tasks T6 onwards).

For each stage it checks the input (model.validate), turns the TOTALS of the
stage into what the stage solver needs, and keeps the state from one stage to
the next:

* restraints: the degree of freedom does not move during the stage;
* imposed displacements (D2 of spec 001): the user gives the total at the
  end of the stage; the stage imposes the difference with the displacement
  it starts from;
* loads (D2): totals; the stage goes from the force its starting stresses
  balance to the total given (reference/solver.py). Nodal, point and edge
  loads and the self weight of the active elements are turned into
  consistent nodal forces by reference/loads.py (T7); a point load outside
  its element is reported with its stage and element;
* the axis (spec 002, D1 bis): in axisymmetry every node at x = r = 0 has
  u_r = 0 by symmetry, and the engine holds it whether or not the user did;
  the result lists those nodes (rule 12: a default that changes the result
  goes with it);
* restraints that are not enough: before solving, the rigid-body motions of
  the analysis (in plane strain the two translations and the rotation; in
  axisymmetry only the axial translation, Zienkiewicz and Taylor 2000,
  §5.2.2) are checked against the restrained and imposed degrees of
  freedom; a motion they do not stop is reported by name, and no result is
  given. A mechanism of the mesh itself would only show as a singular
  matrix, which the linear solver reports;
* a stage that changes nothing is not solved: its state is the previous
  one, and the result says so (``solved``). Two ways (spec 008, D14): its
  data (active elements, restraints, imposed displacements, loads) are
  those of the stage before, decided before solving, exactly; or its
  out-of-balance is rounding (solver.NoLoadError). The first is needed
  after a plastic stage: it ends converged within its tolerance, and the
  out-of-balance it leaves, of the order of the tolerance, is far above the
  rounding floor, so a repeated stage was solved again on it, with every
  increment "converged at the rounding floor" (spec 007, T13);
* excavation (RF-8, T9): each stage is solved on its ACTIVE elements only.
  The stresses of the elements that stay are those at the end of the
  previous stage, and their internal forces no longer balance the external
  ones where the removed elements were: that out-of-balance is the load of
  the excavation, the initial-stress term of Zienkiewicz and Taylor (2000),
  Eq. (2.13b), with nothing to compute apart. Nodes left without an active
  element leave the system: they keep the displacement they had, and the
  result lists them (``removed_nodes``); the stresses of inactive elements
  are None;
* construction (spec 012; docs/motor/fases.md): an element active in a
  stage and not in the one before (a fill, or a region excavated and
  filled again) ENTERS it unstressed, with its state variables nought, and
  a node that enters the system starts the stage with displacement nought:
  its displacement is that after its placement (D2; ``entered_nodes``,
  ``entered_elements``). An element taken out leaves its EXCAVATION FORCE,
  E = f_int(sigma') - f_body - f_pore of the element, with the stresses it
  had at the start of the stage and the load it carried in the one before
  (in the first stage, the initial state and the load it would carry in
  it): what it gave to the equilibrium of the nodes that stay. Each stage
  says, as a total, the fraction of it still HELD (``Stage.held``); the
  load of the stage is f_ext - sum held E on the nodes in the system, so a
  fraction 1 - held of it is released (D1; the wall pressure brought down
  from the initial one, Alcoverro 2009, §1). E is computed once, with the
  reference's internal forces, and only for an element some stage holds;
  it travels with the state (``excavation_forces``). The material of each
  element may change from stage to stage (``Stage.element_material``, D3):
  an element that stays active and changes material keeps its stresses,
  its state variables go back to nought, and the solver returns its points
  to the surface of the new law before the first increment (the projection
  of spec 009, D4, at those points only); what that leaves out of balance
  is load of the stage;
* pieces (spec 012, D7): the active elements of a stage are split into
  pieces connected by their nodes, and each piece must be held against the
  rigid-body motions by its own restrained and imposed dofs: a piece that
  is not makes InsufficientRestraintError with its elements;
* the water (spec 010, D1 and D5; docs/motor/agua.md): a stage may carry
  a pore pressure p per integration point (compression positive) and a
  unit weight per point. The laws work in EFFECTIVE stresses, which are the
  stresses the engine keeps and gives; the total is sigma = sigma' - p m,
  m = (1, 1, 1, 0) (Zienkiewicz and Taylor 2000, Eq. 4.44). Equilibrium in
  totals, f_int(sigma) = f_ext, is f_int(sigma') = f_ext + f_int(p m): the
  force of the pore pressure, int B^T m p dV (Eq. 4.46), is part of the
  TOTAL load of the stage, computed once per stage with the reference's
  internal forces (the same numbers for every variant). A change of p
  between stages is a load of the stage. The initial stresses the engine
  receives are EFFECTIVE, as every stress it keeps (decision of the owner
  of 2026-12-06, T3): it adds nothing to them. With the weight loaded from
  zero the skeleton starts unstressed and carries the buoyant weight
  (Zienkiewicz and Taylor 2000, Eqs. 4.45-4.46); a total field of the user
  is turned into effective stresses by the preprocessor, in one place
  (spec 010, part B). The reactions are those of the totals. Without water every number is the one
  of before, bit for bit;
* progress and cancelling (spec 007, D10): ``progress(stage, iteration)``
  hears every iteration of every stage (the stage's index and the solver's
  ``Iteration``), and ``should_stop()`` is asked before every correction; a
  stop leaves the generator with solver.Cancelled, the stages before it
  given. Neither changes a number.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass, field

import numpy as np

from . import interface
from .model import AXISYMMETRIC, EngineModel, held_of, material_of, validate
from .reference import loads, solver
from .reference.laws import state_width
from .reference.quadrature import rule_for

Stress = tuple[float, float, float, float]


class LoadError(ValueError):
    """A load that cannot be applied where it was given."""

    def __init__(self, stage: int, element: int, reason: str):
        self.stage, self.element, self.reason = stage, element, reason
        super().__init__(f"stage {stage}, load on element {element}: {reason}")


class InsufficientRestraintError(ValueError):
    """The restraints of a stage leave a rigid-body motion free: of one of
    its pieces, the elements ``elements`` (spec 012, D7), which is the whole
    model when ``whole``."""

    def __init__(self, stage: int, motions: list[str], elements: tuple[int, ...] = (),
                 whole: bool = True):
        self.stage, self.motions, self.elements = stage, motions, tuple(elements)
        self.whole = whole
        what = ("the model" if whole else
                f"a piece of the model ({len(self.elements)} elements: "
                + ", ".join(str(e) for e in self.elements[:8])
                + (", ..." if len(self.elements) > 8 else "") + ")")
        super().__init__(f"stage {stage}: the restraints leave {what} free to move: "
                         + "; ".join(motions))


@dataclass
class StageOutcome:
    """The state at the end of a stage, in totals (not increments). The
    stresses are effective (spec 010, D1): with no water, the total ones."""
    displacement: list[float]                  # 2 per node
    #: per integration point; None for the points of inactive elements
    stresses: list[Stress | None]
    #: node -> (R_x, R_y) on every node with a restrained or imposed dof,
    #: R = f_int - f_ext (0 in a free component)
    reactions: dict[int, tuple[float, float]]
    plastic: list[bool]
    #: nodes of the axis held in u_r by the engine (D1 bis), axisymmetry
    axis_held: tuple[int, ...] = ()
    #: False when the stage changed nothing and was not solved
    solved: bool = True
    history: list[tuple[int, int, float]] = field(default_factory=list)
    steps: int = 0
    tolerance: float = 0.0
    cuts: int = 0
    #: the elements of the stage, and the nodes left without any (T9)
    active: tuple[bool, ...] = ()
    removed_nodes: tuple[int, ...] = ()
    #: every increment tried, the cut ones included (spec 007, D2); the
    #: results file keeps them (spec 007, D11)
    increments: tuple[solver.Increment, ...] = ()
    #: per integration point, its state variables (spec 008, D2; None for
    #: the points of inactive elements) and its mode of failure in the last
    #: step (D11; 0 elastic and in a stage that was not solved); the results
    #: file keeps them since v0.0.20 (spec 008, T19)
    states: tuple[tuple[float, ...] | None, ...] = ()
    modes: tuple[int, ...] = ()
    #: per integration point, the pore pressure of the stage (spec 010, D1;
    #: compression positive), None for the points of inactive elements; None
    #: when the stage has no water
    pore_pressures: tuple[float | None, ...] | None = None
    #: how the stage went by the regularized path of spec 011 (D18, D22), or
    #: None when it did not
    regularized: solver.RegularizedRun | None = None
    #: the construction (spec 012): the nodes and the elements that entered
    #: in this stage (D2), the fraction of the excavation force held by each
    #: element (D1; None: none held), and the excavation forces kept for the
    #: stages after (element -> one value per dof of its nodes, in its order)
    entered_nodes: tuple[int, ...] = ()
    entered_elements: tuple[int, ...] = ()
    held: tuple[float, ...] | None = None
    excavation_forces: dict = field(default_factory=dict)


def axis_nodes(m: EngineModel) -> tuple[int, ...]:
    """Nodes on the axis, x = r = 0 exactly (D1 bis); none in plane strain."""
    if m.analysis != AXISYMMETRIC:
        return ()
    return tuple(n for n, (x, _) in enumerate(m.nodes) if x == 0.0)


def free_motions(coordinates: list[tuple[float, float]], analysis: str,
                 constrained: set[int]) -> list[str]:
    """The rigid-body motions the ``constrained`` dofs (of the nodes at
    ``coordinates``) do not stop, by name.

    Each motion is a vector over the dofs; the constrained dofs stop the
    combinations that are non-zero on at least one of them. The free ones
    are the null space of the motions restricted to the constrained dofs."""
    nodes = np.array(coordinates, dtype=float)
    n = len(nodes)
    if analysis == AXISYMMETRIC:
        modes = [np.tile([0.0, 1.0], n)]
    else:
        centre = nodes.mean(axis=0)
        rotation = np.zeros(2 * n)
        rotation[0::2] = -(nodes[:, 1] - centre[1])
        rotation[1::2] = nodes[:, 0] - centre[0]
        modes = [np.tile([1.0, 0.0], n), np.tile([0.0, 1.0], n), rotation]
    basis = np.array(modes).T                       # (2n, k)
    rows = sorted(constrained)
    held = basis[rows] if rows else np.zeros((0, basis.shape[1]))
    scale = np.abs(basis).max()
    if held.shape[0]:
        _, sv, vt = np.linalg.svd(held)
        rank = int(np.sum(sv > 1e-10 * scale))
        null = vt[rank:]
    else:
        null = np.eye(basis.shape[1])
    out = []
    for v in null:
        if analysis == AXISYMMETRIC:
            out.append("translation along the axis (y = z)")
            continue
        a, b, c = v
        if abs(c) < 1e-10 * max(abs(a), abs(b), abs(c)):
            out.append(f"translation along ({a / np.hypot(a, b):+.3f}, {b / np.hypot(a, b):+.3f})")
        else:
            # u = a - c (y - yc), v = b + c (x - xc): at rest at this point
            xc, yc = nodes.mean(axis=0)
            out.append(f"rotation about ({xc - b / c:.6g}, {yc + a / c:.6g})")
    return out


def stage_load(m: EngineModel, i: int) -> np.ndarray:
    """The TOTAL external force of stage ``i``, one value per dof: its nodal,
    point and edge loads and the self weight of its active elements, as
    consistent nodal forces (reference/loads.py); with water (spec 010), the
    weight of each point and the force of the pore pressure, f_int(p m)."""
    stage = m.stages[i]
    axi = m.analysis == AXISYMMETRIC
    shape = solver.SHAPES[m.nodes_per_element]
    rule = rule_for(m.nodes_per_element, m.analysis)
    materials = material_of(m, i)
    f = np.zeros(2 * len(m.nodes))

    def add(nodes, forces):
        for n, (fx, fy) in zip(nodes, forces):
            f[2 * n] += fx
            f[2 * n + 1] += fy

    # concentrated forces at the nodes join the nodal equilibrium as they are
    # (Zienkiewicz and Taylor 2000, Eq. 2.14, p. 25); in axisymmetry, the
    # force of the whole ring (D2)
    for load in stage.nodal_loads:
        add((load.node,), ((load.fx, load.fy),))
    per = len(rule.points)
    for e, element in enumerate(m.elements):
        if not stage.active[e]:
            continue
        if stage.unit_weights is not None:
            weights = stage.unit_weights[e * per:(e + 1) * per]
            if any(weights):
                xy = [m.nodes[n] for n in element]
                add(element, loads.body_forces_at(shape, xy, list(weights), rule, axi))
            continue
        weight = m.materials[materials[e]].unit_weight
        if weight:
            xy = [m.nodes[n] for n in element]
            add(element, loads.body_forces(shape, xy, (0.0, -weight), rule, axi))
    if stage.pore_pressures is not None:
        f += pore_force(m, i)
    for p in stage.point_loads:
        element = m.elements[p.element]
        if axi and p.x == 0.0 and p.fx != 0.0:
            raise LoadError(i, p.element, "a radial force on the axis (D1 bis)")
        try:
            forces = loads.point_forces(shape, [m.nodes[n] for n in element],
                                        p.x, p.y, p.fx, p.fy)
        except ValueError as err:
            raise LoadError(i, p.element, str(err)) from None
        add(element, forces)
    for q in stage.edge_loads:
        element = m.elements[q.element]
        nodes = [element[k] for k in loads.side_nodes(len(element), q.side)]
        add(nodes, loads.edge_forces([m.nodes[n] for n in nodes], q.start, q.end,
                                     q.normal, axi))
    return f


def pore_force(m: EngineModel, i: int) -> np.ndarray:
    """f_int(p m) of stage ``i``, one value per dof: the force of its pore
    pressure on its active elements, int B^T m p dV (Zienkiewicz and Taylor
    2000, Eq. 4.46), with the reference's internal forces (the hoop
    component in axisymmetry included)."""
    stage = m.stages[i]
    f = np.zeros(2 * len(m.nodes))
    if stage.pore_pressures is None:
        return f
    engine = solver.Model(list(m.nodes), list(m.elements),
                          [m.materials[k].law for k in m.element_material], frozenset(),
                          m.analysis)
    per = m.n_points // len(m.elements)
    points, pressures = [], []
    for g, point in enumerate(solver.integration_points(engine)):
        if stage.active[g // per]:
            points.append(point)
            p = stage.pore_pressures[g]
            pressures.append((p, p, p, 0.0))
    f += solver.internal_forces(points, pressures, len(f))
    return f


def excavation_force(m: EngineModel, i: int, e: int, stresses) -> np.ndarray:
    """E of element ``e`` taken out in stage ``i`` (spec 012, D1): its
    internal force with ``stresses`` (those of its points at the start of
    the stage) less the load it carried, its self weight and the force of
    its pore pressure, with the data of the stage before (of stage 0 when
    i = 0, as if active in it); one value per dof of its nodes, in its
    order. The reference's internal forces and the load's own routines: the
    same numbers for every variant."""
    data = max(i - 1, 0)
    stage = m.stages[data]
    element = m.elements[e]
    xy = [m.nodes[n] for n in element]
    axi = m.analysis == AXISYMMETRIC
    shape = solver.SHAPES[m.nodes_per_element]
    rule = rule_for(m.nodes_per_element, m.analysis)
    per = len(rule.points)
    law = m.materials[material_of(m, data)[e]].law
    engine = solver.Model(xy, [tuple(range(len(element)))], [law], frozenset(), m.analysis)
    points = solver.integration_points(engine)
    f = solver.internal_forces(points, list(stresses), 2 * len(element))
    if stage.unit_weights is not None:
        weights = stage.unit_weights[e * per:(e + 1) * per]
        body = loads.body_forces_at(shape, xy, list(weights), rule, axi) if any(weights) else ()
    else:
        weight = m.materials[material_of(m, data)[e]].unit_weight
        body = loads.body_forces(shape, xy, (0.0, -weight), rule, axi) if weight else ()
    for a, (fx, fy) in enumerate(body):
        f[2 * a] -= fx
        f[2 * a + 1] -= fy
    if stage.pore_pressures is not None:
        pressures = [(p, p, p, 0.0) for p in stage.pore_pressures[e * per:(e + 1) * per]]
        f -= solver.internal_forces(points, pressures, 2 * len(element))
    return np.asarray(f, dtype=np.float64)


def _held_somewhere(m: EngineModel, e: int, i: int) -> bool:
    """Whether a stage from ``i`` on holds part of the force of element
    ``e`` while it stays out (only then is its E computed)."""
    for s in m.stages[i:]:
        if s.active[e]:
            return False
        if held_of(s, e) > 0.0:
            return True
    return False


def pieces(m: EngineModel, active) -> list[list[int]]:
    """The active elements split into pieces connected by their nodes
    (spec 012, D7), each in increasing order, the pieces by their first
    element."""
    parent: dict[int, int] = {}

    def root(n):
        while parent[n] != n:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n
    for e, on in enumerate(active):
        if not on:
            continue
        nodes = m.elements[e]
        for n in nodes:
            parent.setdefault(n, n)
        first = root(nodes[0])
        for n in nodes[1:]:
            r = root(n)
            if r != first:
                parent[r] = first
    out: dict[int, list[int]] = {}
    for e, on in enumerate(active):
        if on:
            out.setdefault(root(m.elements[e][0]), []).append(e)
    return sorted(out.values(), key=lambda piece: piece[0])


def _reactions(result_reactions: dict[int, float], used: list[int]
               ) -> dict[int, tuple[float, float]]:
    """node -> (R_x, R_y), from the reactions of the stage's system, whose
    node k is the model's node used[k]."""
    out: dict[int, list[float]] = {}
    for dof, value in result_reactions.items():
        out.setdefault(used[dof // 2], [0.0, 0.0])[dof % 2] = float(value)
    return {n: (r[0], r[1]) for n, r in sorted(out.items())}


def same_data(a, b) -> bool:
    """Whether two stages ask for the same state: the same active elements,
    restraints, imposed displacements and loads (spec 008, D14). The
    settings of the solution do not count: they say how to reach the state,
    not which one."""
    return (a.active == b.active and a.restraints == b.restraints and a.imposed == b.imposed
            and a.nodal_loads == b.nodal_loads and a.point_loads == b.point_loads
            and a.edge_loads == b.edge_loads and a.pore_pressures == b.pore_pressures
            and a.unit_weights == b.unit_weights and a.element_material == b.element_material
            and a.held == b.held)


def run(m: EngineModel, variant: interface.Variant = solver.REFERENCE,
        progress: Callable[[int, solver.Iteration], None] | None = None,
        should_stop: Callable[[], bool] | None = None) -> list[StageOutcome]:
    """Every stage of ``m``, in order. The input is validated first
    (model.InputError with every problem); then each stage is solved, on its
    active elements, from the end of the previous one."""
    return list(stages(m, variant, progress, should_stop))


def stages(m: EngineModel, variant: interface.Variant = solver.REFERENCE,
           progress: Callable[[int, solver.Iteration], None] | None = None,
           should_stop: Callable[[], bool] | None = None) -> Iterator[StageOutcome]:
    """The stages of ``run``, one at a time, as each is solved (spec 005,
    D7): the caller keeps the stages already solved when a later one fails
    (its error comes out of the generator after them) or when it stops
    asking. The same code as ``run``, which is this list: the numbers are
    the same, bit for bit."""
    return _stages(m, variant, progress, should_stop)


def stage_from(m: EngineModel, i: int, before: StageOutcome | None,
               variant: interface.Variant = solver.REFERENCE,
               progress: Callable[[int, solver.Iteration], None] | None = None,
               should_stop: Callable[[], bool] | None = None, *,
               project_start: bool = False) -> StageOutcome:
    """Stage ``i`` of ``m`` solved again from ``before``, the state at the
    end of the stage before it (its displacements, stresses and state
    variables, the brittle marks among them); None is the initial state, and
    only for the first stage. It is solved even when its data are those of
    the stage before: a trial of the strength reduction is that stage with
    other laws (spec 009, D4). ``project_start`` sends the starting stresses
    through the laws first (solver.solve_stage). The same code as
    ``stages``: with the laws of ``m`` and the state ``stages`` left, stage
    ``i`` comes out as ``stages`` gives it when that one solves it."""
    if not 0 <= i < len(m.stages):
        raise ValueError(f"the model has no stage {i}")
    if (before is None) != (i == 0):
        raise ValueError("the state to start from is that of the stage before: "
                         "None only for the first stage")
    return next(_stages(m, variant, progress, should_stop, first=i, before=before,
                        force=True, project_start=project_start))


def _stages(m: EngineModel, variant, progress, should_stop, first: int = 0,
            before: StageOutcome | None = None, force: bool = False,
            project_start: bool = False) -> Iterator[StageOutcome]:
    """``stages`` from stage ``first`` on, starting from ``before`` (None:
    the initial state); with ``force``, a stage with the data of the one
    before is solved all the same."""
    validate(m)
    per_element = m.n_points // len(m.elements)
    axis = set(axis_nodes(m))
    width = state_width(m.materials[k].law for i in range(len(m.stages))
                        for k in set(material_of(m, i)))
    zero_state = (0.0,) * width
    zero_stress = (0.0, 0.0, 0.0, 0.0)
    if before is None:
        stresses: list[Stress | None] = (list(m.initial_stresses)
                                         if m.initial_stresses is not None
                                         else [zero_stress] * m.n_points)
        states: list[tuple[float, ...] | None] = [zero_state] * m.n_points
        displacement = np.zeros(2 * len(m.nodes))
        # the initial state has every element, with the materials of stage 0
        was_active = (True,) * len(m.elements)
        forces: dict = {}
    else:
        if len(before.stresses) != m.n_points or len(before.displacement) != 2 * len(m.nodes):
            raise ValueError("the state to start from is not of this model")
        stresses = list(before.stresses)
        states = ([zero_state] * m.n_points if not before.states
                  else [None if a is None else (tuple(a) + zero_state)[:width]
                        for a in before.states])
        displacement = np.array(before.displacement, dtype=np.float64)
        was_active = (tuple(before.active) if before.active
                      else tuple(s is not None for s in before.stresses[::per_element]))
        forces = dict(before.excavation_forces)
    for i, stage in enumerate(m.stages):
        if i < first:
            continue
        laws = [m.materials[k].law for k in material_of(m, i)]
        old_material = material_of(m, max(i - 1, 0))
        new_material = material_of(m, i)
        # what leaves (D1): the excavation force of an element some stage holds
        for e in range(len(m.elements)):
            if was_active[e] and not stage.active[e] and _held_somewhere(m, e, i):
                forces[e] = tuple(float(v) for v in excavation_force(
                    m, i, e, stresses[e * per_element:(e + 1) * per_element]))
            elif stage.active[e]:
                forces.pop(e, None)
        # what enters (D2): unstressed elements, nodes from nought
        entered = tuple(e for e in range(len(m.elements)) if stage.active[e] and not was_active[e])
        alive_before = {n for e in range(len(m.elements)) if was_active[e] for n in m.elements[e]}
        projected = None
        for e in entered:
            for g in range(e * per_element, (e + 1) * per_element):
                stresses[g], states[g] = zero_stress, zero_state
        # a change of material (D3): stresses kept, state variables nought, the
        # points returned to the new surface before the first increment
        changed = [e for e in range(len(m.elements)) if stage.active[e] and was_active[e]
                   and old_material[e] != new_material[e]]
        if changed:
            projected = set()
            for e in changed:
                for g in range(e * per_element, (e + 1) * per_element):
                    states[g] = zero_state
                    projected.add(g)
        # the stage's system: its active elements and their nodes, renumbered
        active = [e for e in range(len(m.elements)) if stage.active[e]]
        used = sorted({n for e in active for n in m.elements[e]})
        local = {n: k for k, n in enumerate(used)}
        entered_nodes = tuple(n for n in used if n not in alive_before)
        for n in entered_nodes:
            displacement[2 * n] = displacement[2 * n + 1] = 0.0
        dofs = np.array([2 * n + c for n in used for c in (0, 1)], dtype=np.int64)
        local_dof = {2 * n + c: 2 * k + c for n, k in local.items() for c in (0, 1)}
        points = [g for e in active for g in range(e * per_element, (e + 1) * per_element)]

        imposed_total = {2 * d.node + d.component: d.value for d in stage.imposed}
        held = {2 * r.node + c for r in stage.restraints
                for c, on in ((0, r.x), (1, r.y)) if on and r.node in local}
        held |= {2 * n for n in axis if n in local}
        held -= set(imposed_total)
        constrained = {local_dof[d] for d in held | set(imposed_total)}
        whole = pieces(m, stage.active)
        for piece in whole:
            nodes = sorted({n for e in piece for n in m.elements[e]})
            own = {local_dof[2 * n + c] for n in nodes for c in (0, 1)} & constrained
            index = {local_dof[2 * n + c]: 2 * k + c for k, n in enumerate(nodes) for c in (0, 1)}
            free = free_motions([m.nodes[n] for n in nodes], m.analysis,
                                {index[d] for d in own})
            if free:
                raise InsufficientRestraintError(i, free, tuple(piece), len(whole) == 1)

        load = stage_load(m, i)
        for e, kept in forces.items():
            fraction = held_of(stage, e)
            if fraction and not stage.active[e]:
                for a, n in enumerate(m.elements[e]):
                    load[2 * n] -= fraction * kept[2 * a]
                    load[2 * n + 1] -= fraction * kept[2 * a + 1]
        load = load[dofs]
        engine_model = solver.Model([m.nodes[n] for n in used],
                                    [tuple(local[n] for n in m.elements[e]) for e in active],
                                    [laws[e] for e in active],
                                    frozenset(local_dof[d] for d in held), m.analysis)
        start = [stresses[g] for g in points]
        increments = {local_dof[d]: value - displacement[d] for d, value in imposed_total.items()}
        removed = tuple(n for n in range(len(m.nodes)) if n not in local)
        pressures = (None if stage.pore_pressures is None else
                     tuple(float(stage.pore_pressures[g]) if stage.active[g // per_element]
                           else None for g in range(m.n_points)))
        heard = None if progress is None else (lambda it, i=i: progress(i, it))
        construction = dict(entered_nodes=entered_nodes, entered_elements=entered,
                            held=None if stage.held is None else tuple(stage.held),
                            excavation_forces=dict(forces))
        was_active = tuple(stage.active)

        def unsolved() -> StageOutcome:
            """The stage changes nothing: the state stays; its reactions
            are recomputed."""
            nonlocal stresses, states
            f_int = solver.internal_forces(solver.integration_points(engine_model), start,
                                           len(dofs))
            reactions = {d: f_int[d] - load[d] for d in sorted(constrained)}
            stresses = [stresses[g] if stage.active[g // per_element] else None
                        for g in range(m.n_points)]
            states = [states[g] if stage.active[g // per_element] else None
                      for g in range(m.n_points)]
            return StageOutcome(
                [float(u) for u in displacement], list(stresses), _reactions(reactions, used),
                [False] * m.n_points, tuple(sorted(axis & set(used))), False,
                steps=stage.steps, tolerance=stage.tolerance,
                active=tuple(stage.active), removed_nodes=removed,
                states=tuple(states), modes=(0,) * m.n_points, pore_pressures=pressures,
                **construction)

        if not force and i > 0 and same_data(stage, m.stages[i - 1]):
            yield unsolved()
            continue
        if projected:
            project = [g in projected for g in points]
            project = True if project_start else project
        else:
            project = project_start
        try:
            result = solver.solve_stage(engine_model, start, list(load), stage.steps,
                                        stage.tolerance, stage.max_iterations,
                                        stage.max_cuts, variant, increments,
                                        heard, should_stop,
                                        None if stage.factors is None else list(stage.factors),
                                        stage.automatic, stage.line_search,
                                        [states[g] for g in points],
                                        project_start=project,
                                        regularized=stage.regularized)
        except solver.NoLoadError:
            yield unsolved()
            continue
        displacement[dofs] += np.array(result.displacement)
        new: list[Stress | None] = [None] * m.n_points
        new_states: list[tuple[float, ...] | None] = [None] * m.n_points
        plastic = [False] * m.n_points
        modes = [0] * m.n_points
        for g, s, a, yielded, mode in zip(points, result.stresses, result.states,
                                          result.plastic, result.modes):
            new[g], new_states[g], plastic[g], modes[g] = s, a, yielded, mode
        stresses, states = new, new_states
        outcome = StageOutcome(
            [float(u) for u in displacement], list(stresses),
            _reactions(result.reactions, used), plastic, tuple(sorted(axis & set(used))),
            True, result.history, result.steps, result.tolerance, result.cuts,
            tuple(stage.active), removed, tuple(result.increments),
            tuple(states), tuple(modes), pressures, result.regularized, **construction)
        yield outcome
