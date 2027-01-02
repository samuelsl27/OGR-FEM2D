# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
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
* the beams (spec 013; docs/motor/vigas.md): the system of a stage has 2
  dofs per node and, after them, one per rotation of its installed beams.
  A beam installed in a stage and not in the one before ENTERS it with no
  forces, and a rotation that enters the system starts at nought (as the
  elements of spec 012, D2); a beam taken out stops adding to the internal
  forces, and what it gave becomes load (D9). Their self weight and their
  loads are loads of the stage (D8, D10). Each stage gives the rotations,
  the state of the points of every beam and its forces (``BeamForces``:
  N, V and M at its ends by the equilibrium of the element, and at its
  points; D13). Without beams every number is the one of before, bit for
  bit;
* the bolts (spec 014; docs/motor/bulones.md): after the rotations, one dof
  per point of its own of every installed bolt (its displacement along the
  bolt). A tied point and an interface take the first ACTIVE element of
  their candidates (``model.bolt_hosts``). A bolt installed in a stage and
  not in the one before ENTERS it with its bars at nought, or at its
  pretension (D5), and its dofs from nought; with a constant-force
  pretension its tensioned bars are that force, with no stiffness, in that
  stage. One taken out stops adding, and what it gave becomes load (D8).
  Its loads are loads of the stage (D9). A bolt joins the nodes of the
  elements it is tied to in the pieces. Each stage gives the state of the
  bars of every bolt, its forces (``BoltForces``, per metre out of the
  plane) and the displacements of the bolts' own dofs. Without bolts every
  number is the one of before, bit for bit;
* the joints (spec 015; docs/motor/juntas.md): a joint element joins the
  nodes of its two faces, copies of one another. In a stage, the copies a
  joint element NOT installed separates are one node: one root, the
  smallest, carries their dofs, and its displacement is theirs at the end
  (an alias map per stage). An installed one is in the stage when the
  elements of its two faces are active; one that enters does so in
  equilibrium (D5): the traction of every pair is the mean of sigma . n of
  its two elements there (the constant field of a three-node triangle;
  the linear one through the three points of a six-node triangle), its
  jump nought; one that leaves stops adding, and what it gave becomes
  load. A pair that reaches its peak unmarked, with a residual, is marked
  and the step solved again (D7). Joint elements join their faces in the
  pieces. Each stage gives the state of every pair (``joint_states``) and
  its values (``joint_values``). Without joints every number is the one of
  before, bit for bit;
* the structural interfaces and the piles (spec 016, D4, D7, D9;
  docs/motor/interfaz.md): a joint element may have the face of a LINER
  (its element None): it is in a stage when it is installed and its one
  element is active, and enters with the traction of that element; its
  ``scale`` multiplies its forces and its stiffness. The axial LINKS
  (D6), installed per stage, join their two nodes in the pieces; one that
  enters does so at nought, its state carried from stage to stage. Without
  them every number is the one of before, bit for bit;
* the infinite elements of the outer boundary (spec 016, D1-D3;
  docs/motor/infinitos.md): in every stage, elastic with the E and nu of
  their triangle in it. They hold what the fixed boundary held: at the
  start of the first stage, the out-of-balance of the initial state at
  their nodes, R0 = f_ext - f_int with every element and no loads of the
  stage, is their starting force, and their stiffness acts on the
  displacements from there (``initial_infinite_states``). A piece with an
  infinite element is held by it. When the load of a stage, against the
  initial state, has a resultant in x or y and no node is held in that
  direction, the stage says so (``unbounded``: Zienkiewicz and Taylor
  2000, p. 233, the displacement of such a load in plane strain depends on
  the size of the model);
* the dynamic stages (spec 028; docs/motor/dinamico.md; dynamic.py): a
  stage with ``Stage.dynamic`` starts from the stresses of the one before,
  with what it changes acting at once; a support it lets go leaves its
  reaction as a constant force (D11), and in a first stage that of the
  initial state on the boundaries that absorb. No restraint is needed
  against the rigid motions: the mass holds the piece. It carries the
  velocities to the next dynamic stage, and gives ``StageOutcome.dynamic``.
  ``natural_frequencies`` solves the free vibration of a stage. Without
  them every number is the one of before, bit for bit;
* progress and cancelling (spec 007, D10): ``progress(stage, iteration)``
  hears every iteration of every stage (the stage's index and the solver's
  ``Iteration``), and ``should_stop()`` is asked before every correction; a
  stop leaves the generator with solver.Cancelled, the stages before it
  given. Neither changes a number.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field, replace

import numpy as np

from . import dynamic as dn
from . import interface
from .model import (AXISYMMETRIC, EngineModel, beams_active, bolt_hosts, bolts_active,
                    segments_on, xfem_active,
                    coupled_elements, held_of, joints_active, joints_on, links_active,
                    law_at, material_of, validate, varies)
from .reference import beam as bm
from .reference import coupling as cp
from .reference import bolt as bt
from .reference import infinite as inf
from .reference import joint as jt
from .reference import link as lk
from .reference import loads, solver
from .reference import mohr_coulomb as mc
from .reference.laws import state_width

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
                 whole: bool = True, beams: tuple[int, ...] = ()):
        self.stage, self.motions, self.elements = stage, motions, tuple(elements)
        self.whole, self.beams = whole, tuple(beams)
        what = ("the model" if whole else
                f"a piece of the model ({len(self.elements)} elements: "
                + ", ".join(str(e) for e in self.elements[:8])
                + (", ..." if len(self.elements) > 8 else "")
            + (f"; beams {', '.join(str(b) for b in self.beams[:8])}" if self.beams else "")
            + ")")
        super().__init__(f"stage {stage}: the restraints leave {what} free to move: "
                         + "; ".join(motions))


@dataclass(frozen=True)
class BeamForces:
    """The forces of a beam at the end of a stage (spec 013, D13), in the
    convention of D2 (docs/motor/vigas.md): N, V and M at its first node
    and at its last, by the equilibrium of the element (its internal forces
    less its own loads); at each of its integration points, its length s
    from the first node, N, M, Q (the shear force of a Timoshenko beam; 0
    in an Euler-Bernoulli one), whether it yielded, and (N_i, M_i) of every
    component of its section."""
    ends: tuple[float, float, float, float, float, float]
    points: tuple[tuple[float, float, float, float, bool], ...]
    parts: tuple[tuple[tuple[float, float], ...], ...]


@dataclass(frozen=True)
class BoltForces:
    """The forces of a bolt at the end of a stage (spec 014, D13), per
    metre out of the plane (D6), tension positive: per bar, (s at its start,
    s at its end, N, whether it is on its limit in the last step, whether
    it is marked, whether it was a constant force); per Gauss point of its
    interfaces, (s, tau, delta, whether it slips); per point, (s, its
    displacement along the bolt). s is the length from the head."""
    bars: tuple[tuple[float, float, float, bool, bool, bool], ...]
    interface: tuple[tuple[float, float, float, bool], ...]
    points: tuple[tuple[float, float], ...]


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
    #: the beams (spec 013): the rotation of every rotation index (totals;
    #: that of a rotation out of the system is the one it had), which beams
    #: are installed, the state of the points of each (None: not
    #: installed), their forces (None: not installed), and the moment of the
    #: support of every rotation held (R = f_int - f_ext)
    rotations: tuple[float, ...] = ()
    beams_active: tuple[bool, ...] = ()
    beam_states: tuple = ()
    beam_forces: tuple[BeamForces | None, ...] = ()
    rotation_reactions: dict = field(default_factory=dict)
    #: the bolts (spec 014): which are installed, the state of the bars of
    #: each (None: not installed), their forces (None: not installed), and
    #: the displacement of every own dof of the bolts (totals; that of a
    #: bolt out of the system is the one it had)
    bolts_active: tuple[bool, ...] = ()
    bolt_states: tuple = ()
    bolt_forces: tuple[BoltForces | None, ...] = ()
    bolt_displacements: tuple[float, ...] = ()
    #: the joints (spec 015, D8): which joint elements are installed, the
    #: state of the pairs of each in the stage (None: not in it), and their
    #: values (None: not in it): per pair, (sigma_n, tau, d_n, d_s, plastic
    #: slip, mode, marked), tension positive, the jumps totals since it
    #: entered
    joints_active: tuple[bool, ...] = ()
    joint_states: tuple = ()
    joint_values: tuple = ()
    #: the infinite elements (spec 016, D3): the forces of each on its dofs
    #: at the end (its state); the links (D6): which are installed, the
    #: state of each (None: not installed) and its values (None: not
    #: installed): (N, eps, eps_p, mode, marked), tension positive; and the
    #: directions, "x" and/or "y", in which the load of the stage has a
    #: resultant that no restraint takes, with an infinite boundary (D3)
    infinite_states: tuple = ()
    links_active: tuple[bool, ...] = ()
    link_states: tuple = ()
    link_values: tuple = ()
    unbounded: tuple[str, ...] = ()
    #: the pore water (spec 019; docs/motor/consolidacion.md), None in a model
    #: with no porous or undrained material: the excess at the end, per node
    #: (the corners of the elements that have it; a mid-side node, the mean of
    #: its two corners) and per integration point (None for the points of
    #: inactive elements); which elements were coupled; how long the stage
    #: lasted and its theta. With an excess, ``pore_pressures`` is the TOTAL
    #: pressure, that of the stage and the excess
    excess_nodes: tuple[float, ...] | None = None
    excess_points: tuple[float | None, ...] | None = None
    coupled: tuple[bool, ...] = ()
    duration: float = 0.0
    theta: float = 1.0
    #: the integral of the excess over the coupled elements when the stage
    #: starts (with the excess it adds) and when it ends (spec 041, D7):
    #: pressure x volume, per unit thickness, or of the ring
    excess_volume: tuple[float, float] | None = None
    #: the dynamics of the stage (spec 028, D20), None in a static one
    dynamic: dn.DynamicOutcome | None = None
    #: the points that ended the stage at the Mohr-Coulomb apex with psi = 0
    #: (spec 038, RF-4; mohr_coulomb.apex_without_dilatancy)
    apex_without_dilatancy: int = 0
    #: the increments solved again because points of a brittle law had reached
    #: their peak (spec 008, D5 bis; ``solver.Result.repeats``; spec 040, D34)
    repeats: int = 0


def axis_nodes(m: EngineModel) -> tuple[int, ...]:
    """Nodes on the axis, x = r = 0 exactly (D1 bis); none in plane strain."""
    if m.analysis != AXISYMMETRIC:
        return ()
    return tuple(n for n, (x, _) in enumerate(m.nodes) if x == 0.0)


def free_motions(coordinates: list[tuple[float, float]], analysis: str,
                 constrained: set[int], rotations: int = 0) -> list[str]:
    """The rigid-body motions the ``constrained`` dofs (of the nodes at
    ``coordinates``, 2 per node, and then ``rotations`` rotations of beams,
    spec 013) do not stop, by name.

    Each motion is a vector over the dofs; the constrained dofs stop the
    combinations that are non-zero on at least one of them. The free ones
    are the null space of the motions restricted to the constrained dofs.
    A rigid rotation turns every rotation of a beam by the same angle."""
    nodes = np.array(coordinates, dtype=float)
    n = len(nodes)
    extra = np.zeros(rotations)
    if analysis == AXISYMMETRIC:
        modes = [np.concatenate([np.tile([0.0, 1.0], n), extra])]
    else:
        centre = nodes.mean(axis=0)
        rotation = np.zeros(2 * n + rotations)
        rotation[0:2 * n:2] = -(nodes[:, 1] - centre[1])
        rotation[1:2 * n:2] = nodes[:, 0] - centre[0]
        rotation[2 * n:] = 1.0
        modes = [np.concatenate([np.tile([1.0, 0.0], n), extra]),
                 np.concatenate([np.tile([0.0, 1.0], n), extra]), rotation]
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
    weight of each point and the force of the pore pressure, f_int(p m);
    with the pseudo-static coefficients of the stage (spec 020, D5, D6), the
    weight of each point is gamma (kh, kv - 1)."""
    stage = m.stages[i]
    axi = m.analysis == AXISYMMETRIC
    shape = solver.SHAPES.get(m.nodes_per_element)
    rule = m.rule if m.elements else None
    materials = material_of(m, i)
    f = np.zeros(2 * len(m.nodes) + m.n_rotations + m.n_bolt_dofs)

    def add(nodes, forces):
        for n, (fx, fy) in zip(nodes, forces):
            f[2 * n] += fx
            f[2 * n + 1] += fy

    # concentrated forces at the nodes join the nodal equilibrium as they are
    # (Zienkiewicz and Taylor 2000, Eq. 2.14, p. 25); in axisymmetry, the
    # force of the whole ring (D2)
    for load in stage.nodal_loads:
        add((load.node,), ((load.fx, load.fy),))
    per = len(rule.points) if rule is not None else 0
    for e, element in enumerate(m.elements):
        if not stage.active[e]:
            continue
        if stage.unit_weights is not None:
            rng = m.points_of(e)
            weights = stage.unit_weights[rng.start:rng.stop]
            if any(weights):
                if m.cut(e) is not None:
                    # a cut element (spec 036, D5): the weight of each point
                    for nodes, forces in _cut_body_forces(
                            m, e, [loads.weight_force(w, stage.seismic) for w in weights]):
                        add(nodes, forces)
                    continue
                xy = [m.nodes[n] for n in element]
                add(element, loads.body_forces_at(shape, xy, list(weights), rule, axi,
                                                  stage.seismic))
            continue
        weight = m.materials[materials[e]].unit_weight
        if weight and m.cut(e) is not None:
            # a cut element (spec 031, D2): point by point, on the copies of its parts
            for nodes, forces in _cut_body_forces(m, e, loads.weight_force(weight, stage.seismic)):
                add(nodes, forces)
        elif weight:
            xy = [m.nodes[n] for n in element]
            add(element, loads.body_forces(shape, xy, loads.weight_force(weight, stage.seismic),
                                           rule, axi))
    if stage.pore_pressures is not None:
        f[:2 * len(m.nodes)] += pore_force(m, i)
        if m.joints or m.xfem_segments:
            # the water inside the joints (spec 036, D2)
            f[:2 * len(m.nodes)] += joint_water_force(m, i)
    for p in stage.point_loads:
        element = m.elements[p.element]
        if axi and p.x == 0.0 and p.fx != 0.0:
            raise LoadError(i, p.element, "a radial force on the axis (D1 bis)")
        try:
            forces = loads.point_forces(shape, [m.nodes[n] for n in element],
                                        p.x, p.y, p.fx, p.fy)
        except ValueError as err:
            raise LoadError(i, p.element, str(err)) from None
        if m.cut(p.element) is not None:
            # on the copies of the part it falls in (spec 031)
            element = _part_at(m, p.element, loads.local_coordinates(
                shape, [m.nodes[n] for n in m.elements[p.element]], p.x, p.y))
        add(element, forces)
    for q in stage.edge_loads:
        element = m.elements[q.element]
        nodes = [element[k] for k in loads.side_nodes(len(element), q.side)]
        if m.cut(q.element) is not None:
            # a side of a cut element (spec 031): stretch by stretch, on the
            # copies of the part beside each
            for part_nodes, forces in _cut_edge_forces(m, q, axi):
                add(part_nodes, forces)
            continue
        add(nodes, loads.edge_forces([m.nodes[n] for n in nodes], q.start, q.end,
                                     q.normal, axi, q.water))
    if m.beams:
        f[:2 * len(m.nodes) + m.n_rotations] += beam_load(m, i)
    base = 2 * len(m.nodes) + m.n_rotations
    for q in stage.bolt_loads:
        f[base + m.bolts[q.bolt].dofs[q.point]] += q.force
    return f


def beam_dofs(m: EngineModel, b) -> list[int]:
    """The model's dofs of a beam, in its order: (u, v, theta) per node, the
    rotation r at 2 N + r."""
    base = 2 * len(m.nodes)
    return [d for n, r in zip(b.nodes, b.rotations) for d in (2 * n, 2 * n + 1, base + r)]


def beam_own_load(m: EngineModel, i: int, j: int) -> list[float]:
    """The load of beam ``j`` in stage ``i`` (spec 013, D8, D10), in its
    dofs: its self weight, sum gamma_i A_i along -y, and its loads, as
    consistent nodal forces (beam.load_forces)."""
    b = m.beams[j]
    section = m.sections[b.section]
    xy = [m.nodes[n] for n in b.nodes]
    out = [0.0] * (3 * len(b.nodes))
    w = section.weight
    loads_here = ([((0.0, -w), (0.0, -w))] if w else []) + [
        (q.start, q.end) for q in m.stages[i].beam_loads if q.beam == j]
    for start, end in loads_here:
        for k, v in enumerate(bm.load_forces(xy, section.formulation, start, end)):
            out[k] += v
    return out


def beam_load(m: EngineModel, i: int) -> np.ndarray:
    """The TOTAL load of the installed beams of stage ``i``, one value per
    dof of the model (2 per node, then one per rotation)."""
    f = np.zeros(2 * len(m.nodes) + m.n_rotations)
    on = beams_active(m.stages[i], len(m.beams))
    for j, b in enumerate(m.beams):
        if on[j]:
            for d, v in zip(beam_dofs(m, b), beam_own_load(m, i, j)):
                f[d] += v
    return f


def model_points(m: EngineModel) -> list:
    """Every integration point of ``m`` (solver.IntegrationPoint), in the
    order of its stresses: the points of the cut elements where they are,
    with the nodes of their parts (spec 031, D12; spec 036, D10)."""
    cut = None
    if m.cut_elements:
        cut = tuple(None if m.cut(e) is None else tuple((q.nodes, q.local, q.weight)
                                                          for q in m.cut(e).points)
                    for e in range(len(m.elements)))
    engine = solver.Model(list(m.nodes), list(m.elements),
                          [m.materials[k].law for k in m.element_material], frozenset(),
                          m.analysis, cut=cut, full_integration=m.full_integration)
    return solver.integration_points(engine)


def pore_force(m: EngineModel, i: int) -> np.ndarray:
    """f_int(p m) of stage ``i``, one value per dof: the force of its pore
    pressure on its active elements, int B^T m p dV (Zienkiewicz and Taylor
    2000, Eq. 4.46), with the reference's internal forces (the hoop
    component in axisymmetry included); the points of the cut elements,
    those of their parts (spec 036, D5)."""
    stage = m.stages[i]
    f = np.zeros(2 * len(m.nodes))
    if stage.pore_pressures is None:
        return f
    points, pressures = [], []
    for g, point in enumerate(model_points(m)):
        if stage.active[point.element]:
            points.append(point)
            p = stage.pore_pressures[g]
            pressures.append((p, p, p, 0.0))
    f += solver.internal_forces(points, pressures, len(f))
    return f


class _SameDof(dict):
    """The model's dofs as the system's (``_system_joint`` on the model)."""

    def __missing__(self, key):
        return key


def _pressure_field(m: EngineModel, e: int, values, L, nodes=None) -> float | None:
    """The pore pressure of element ``e`` at its local point L (spec 036,
    D2), from the values of its points: its one value (three nodes), or the
    plane through its three points at the middle of its sides (six nodes,
    p(L) = sum_q p_q (1 - 2 L_(q+2)), as the stress of spec 015, D5); a cut
    element, the points of the part that uses ``nodes`` (or holds the node
    ``nodes`` when it is one), their mean (three nodes) or their plane by
    least squares (six), as its stress (spec 031, D8). None without values."""
    rng = m.points_of(e)
    c = m.cut(e)
    if c is None:
        pts = [values[g] for g in rng]
        if not pts or any(p is None for p in pts):
            return None
        if len(pts) == 3 and m.nodes_per_element == 6:
            return float(sum((1.0 - 2.0 * L[(q + 2) % 3]) * p for q, p in enumerate(pts)))
        return float(sum(pts) / len(pts))
    if isinstance(nodes, int):
        own = [(q.local, values[g]) for q, g in zip(c.points, rng) if nodes in q.nodes]
    else:
        own = [(q.local, values[g]) for q, g in zip(c.points, rng) if tuple(q.nodes) == tuple(nodes)]
    if not own:
        own = [(q.local, values[g]) for q, g in zip(c.points, rng)]
    own = [(loc, v) for loc, v in own if v is not None]
    if not own:
        return None
    if m.nodes_per_element == 3 or len(own) < 3:
        return float(sum(v for _l, v in own) / len(own))
    a = np.array([[1.0, loc[1], loc[2]] for loc, _v in own])
    coef = np.linalg.lstsq(a, np.array([v for _l, v in own]), rcond=None)[0]
    return float(coef[0] + coef[1] * L[1] + coef[2] * L[2])


def _node_local(m: EngineModel, e: int, node: int) -> tuple[float, float, float] | None:
    """(L1, L2, L3) of node ``node`` of element ``e`` (a copy at the place of
    its node), None if it is not one of the element's."""
    nodes = list(m.elements[e])
    c = m.cut(e)
    if node not in nodes and c is not None:
        for q in c.points:
            if node in q.nodes:
                nodes = list(q.nodes)
                break
    if node not in nodes:
        return None
    k = nodes.index(node)
    if k < 3:
        return tuple(1.0 if a == k else 0.0 for a in range(3))
    return tuple(0.5 if a in (k - 3, (k - 2) % 3) else 0.0 for a in range(3))


def joint_pressures(m: EngineModel, i: int) -> list[tuple[float, ...] | None]:
    """The pore pressure at every point of every joint element and XFEM
    stretch in stage ``i`` (spec 036, D2), in the order of the joint states
    (the joint elements, then the stretches); None for one not in the stage.
    At a point, the mean of its faces that have an element, each the
    pressure field of that element there (``_pressure_field``): the
    pressure of the ground where it is continuous (de Borst 2017, Sec. 3.1),
    the mean of the two sides where it is not (p. 13)."""
    stage = m.stages[i]
    values = stage.pore_pressures
    out: list = []
    on = joints_on(m, stage) if m.joints else ()
    for j, joint in enumerate(m.joints):
        if values is None or not on[j]:
            out.append(None)
            continue
        ps = []
        for k in range(len(joint.minus)):
            got = []
            for face, e in zip((joint.minus, joint.plus), joint.elements):
                if e is None or not stage.active[e]:
                    continue
                L = _node_local(m, e, face[k])
                if L is None:
                    continue
                p = _pressure_field(m, e, values, L, face[k])
                if p is not None:
                    got.append(p)
            ps.append(sum(got) / len(got) if got else 0.0)
        out.append(tuple(ps))
    on = segments_on(m, stage) if m.xfem_segments else ()
    for s, sg in enumerate(m.xfem_segments):
        if values is None or not on[s]:
            out.append(None)
            continue
        ps = []
        for k in range(len(sg.minus_local)):
            got = [p for p in (
                _pressure_field(m, sg.minus_element, values, sg.minus_local[k], sg.minus),
                _pressure_field(m, sg.plus_element, values, sg.plus_local[k], sg.plus))
                if p is not None]
            ps.append(sum(got) / len(got) if got else 0.0)
        out.append(tuple(ps))
    return out


def joint_water_force(m: EngineModel, i: int) -> np.ndarray:
    """The force of the water inside the joints of stage ``i`` (spec 036,
    D2), one value per translation dof: the term -p n of the traction of a
    joint, int B_d^T (t_d - p n) dGamma (de Borst 2017, Eq. 48), moved to
    the load as the force of the pore pressure of the elements is (spec
    010, D1): sum_k w_k p_k r_n,k, w_k the joint's Newton-Cotes weight and
    r_n,k the row of the normal jump at point k. It pushes the faces apart;
    with a uniform p it cancels what the elements' own force leaves on them.
    A joint's traction is then effective (its law), as the stress of the
    ground."""
    f = np.zeros(2 * len(m.nodes))
    same = _SameDof()
    n_joints = len(m.joints)
    for j, ps in enumerate(joint_pressures(m, i)):
        if ps is None or not any(ps):
            continue
        system = (_system_joint(m, j, i, same) if j < n_joints
                  else _system_segment(m, j - n_joints, i, same))
        element = jt._Element(system)
        for (rn, _rs, w, coincide), p in zip(element.rows, ps):
            if coincide or not p:
                continue
            for d, r in zip(element.dofs, rn):
                f[d] += w * r * p
    return f


def _face_corners(m: EngineModel, e: int, node: int) -> tuple:
    """((corner, its weight), ...) of the linear pressure of element ``e`` at
    its node ``node``, the corners those of the part that has it when a joint
    cuts the element; () when it is not one of its nodes."""
    L = _node_local(m, e, node)
    if L is None:
        return ()
    nodes = next((ns for ns in _coupled_parts(m, e) if node in ns), m.elements[e])
    return tuple((n, w) for n, w in zip(nodes[:3], L) if w)


def _joint_excess(m: EngineModel, i: int, on, coupled, excess_points) -> tuple[list, list]:
    """The excess inside the joints of stage ``i`` (spec 042, D26), at every
    pair the mean of its sides that have one (de Borst 2017, p. 13): (those
    of the coupled sides, (dof of u, corner node, value of Q); those of the
    sides that keep the excess of a stage before, (dof of u, force)), on the
    model's dofs. ``on``, the joints and XFEM stretches in the stage. Only
    the joints with a strength: an elastic one between coupled elements keeps
    its law on the total traction (spec 036, D4; case 094)."""
    unknown, kept = [], []
    same = _SameDof()
    n_joints = len(m.joints)

    def holds(e) -> bool:
        return e is not None and m.stages[i].active[e] and (
            coupled[e] or any(excess_points[g] for g in m.points_of(e)))
    for j, here in enumerate(on):
        if not here:
            continue
        if j < n_joints:
            x = m.joints[j]
            system = _system_joint(m, j, i, same)
            faces = [(e, face, None) for face, e in zip((x.minus, x.plus), x.elements)]
        else:
            x = m.xfem_segments[j - n_joints]
            system = _system_segment(m, j - n_joints, i, same)
            faces = [(x.minus_element, x.minus, x.minus_local),
                     (x.plus_element, x.plus, x.plus_local)]
        faces = [f for f in faces if holds(f[0])]
        if not faces or m.joint_laws[x.law].criterion == jt.ELASTIC:
            continue
        element = jt._Element(system)
        for k, (rn, _rs, w, coincide) in enumerate(element.rows):
            if coincide:
                continue
            for e, nodes, at in faces:
                share = w / len(faces)
                if not coupled[e]:
                    p = _pressure_field(m, e, excess_points, at[k] if at is not None
                                        else _node_local(m, e, nodes[k]),
                                        nodes if at is not None else nodes[k])
                    kept += [(d, share * r * p) for d, r in zip(element.dofs, rn) if r and p]
                    continue
                corners = (_face_corners(m, e, nodes[k]) if at is None
                           else tuple((n, v) for n, v in zip(nodes[:3], at[k]) if v))
                unknown += [(d, n, share * r * v) for n, v in corners
                            for d, r in zip(element.dofs, rn) if r]
    return unknown, kept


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
    if m.cut(e) is not None:
        return _cut_excavation_force(m, data, e, stresses)
    element = m.elements[e]
    xy = [m.nodes[n] for n in element]
    axi = m.analysis == AXISYMMETRIC
    shape = solver.SHAPES[m.nodes_per_element]
    rule = m.rule
    per = len(rule.points) if rule is not None else 0
    law = m.materials[material_of(m, data)[e]].law
    engine = solver.Model(xy, [tuple(range(len(element)))], [law], frozenset(), m.analysis,
                          full_integration=m.full_integration)
    points = solver.integration_points(engine)
    f = solver.internal_forces(points, list(stresses), 2 * len(element))
    rng = m.points_of(e)
    if stage.unit_weights is not None:
        weights = stage.unit_weights[rng.start:rng.stop]
        body = (loads.body_forces_at(shape, xy, list(weights), rule, axi, stage.seismic)
                if any(weights) else ())
    else:
        weight = m.materials[material_of(m, data)[e]].unit_weight
        body = (loads.body_forces(shape, xy, loads.weight_force(weight, stage.seismic), rule, axi)
                if weight else ())
    for a, (fx, fy) in enumerate(body):
        f[2 * a] -= fx
        f[2 * a + 1] -= fy
    if stage.pore_pressures is not None:
        pressures = [(p, p, p, 0.0) for p in stage.pore_pressures[rng.start:rng.stop]]
        f -= solver.internal_forces(points, pressures, 2 * len(element))
    return np.asarray(f, dtype=np.float64)


def _cut_points(m: EngineModel, e: int) -> list:
    """The integration points of cut element ``e`` with the model's numbering
    (spec 031): solver.IntegrationPoint with the nodes of their parts."""
    element = m.elements[e]
    c = m.cut(e)
    engine = solver.Model([m.nodes[n] for n in range(len(m.nodes))], [_geometry_nodes(m, e)],
                          [m.materials[m.element_material[e]].law], frozenset(), m.analysis,
                          cut=(tuple((q.nodes, q.local, q.weight) for q in c.points),))
    del element
    return solver.integration_points(engine)


def _cut_body_forces(m: EngineModel, e: int, b) -> list:
    """(nodes, forces) of a body force b on cut element ``e``, point by point:
    int N^T b dV over each part, on the nodes of the part; b one pair, or
    one per point (spec 036, D5)."""
    shape = solver.SHAPES[m.nodes_per_element]
    out = []
    points = m.cut(e).points
    each = b if (len(b) == len(points) and not isinstance(b[0], (int, float))) else [b] * len(points)
    for q, p, bq in zip(points, _cut_points(m, e), each):
        n = shape.shape_functions(*q.local)
        out.append((p.nodes, [(p.weight * na * bq[0], p.weight * na * bq[1]) for na in n]))
    return out


def _cut_excavation_force(m: EngineModel, data: int, e: int, stresses) -> np.ndarray:
    """E of cut element ``e`` (spec 012, D1; spec 031, D9): the internal
    force of its parts less their self weight and the force of their pore
    pressure (spec 036, D5), on ``m.element_nodes(e)``."""
    nodes = m.element_nodes(e)
    where = {n: k for k, n in enumerate(nodes)}
    f = np.zeros(2 * len(nodes))
    points = _cut_points(m, e)
    stage = m.stages[data]
    rng = m.points_of(e)
    water = (stage.pore_pressures[rng.start:rng.stop] if stage.pore_pressures is not None
             else (0.0,) * len(points))
    for p, s, u in zip(points, stresses, water):
        if s is None:
            continue
        # the effective stress less the pore pressure: sigma = sigma' - p m
        sx, sy, sxy = s[0] - u, s[1] - u, s[3]
        for n, dx, dy in zip(p.nodes, p.dndx, p.dndy):
            k = where[n]
            f[2 * k] += p.weight * (dx * sx + dy * sxy)
            f[2 * k + 1] += p.weight * (dy * sy + dx * sxy)
    if stage.unit_weights is not None:
        b = [loads.weight_force(w, stage.seismic) for w in stage.unit_weights[rng.start:rng.stop]]
    else:
        weight = m.materials[material_of(m, data)[e]].unit_weight
        b = loads.weight_force(weight, stage.seismic) if weight else None
    if b is not None:
        for part_nodes, forces in _cut_body_forces(m, e, b):
            for n, (fx, fy) in zip(part_nodes, forces):
                f[2 * where[n]] -= fx
                f[2 * where[n] + 1] -= fy
    return f


def _in_triangle(tri, xi: float, eta: float, slack: float = 1e-9) -> bool:
    (x0, y0), (x1, y1), (x2, y2) = tri
    det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
    a = ((x1 - xi) * (y2 - eta) - (x2 - xi) * (y1 - eta)) / det
    b = ((x2 - xi) * (y0 - eta) - (x0 - xi) * (y2 - eta)) / det
    return a >= -slack and b >= -slack and 1.0 - a - b >= -slack


def _part_at(m: EngineModel, e: int, local) -> tuple[int, ...]:
    """The nodes of the part of cut element ``e`` that holds the local point
    (L1, L2, L3) (spec 031)."""
    xi, eta = local[1], local[2]
    for nodes, triangles in m.cut(e).parts:
        if any(_in_triangle(tri, xi, eta) for tri in triangles):
            return tuple(nodes)
    raise ValueError(f"element {e}: the point is in none of its parts")


def cut_side(m: EngineModel, e: int, side: int, more=()) -> list:
    """(nodes, s0, s1) of the stretches of the side ``side`` of the cut
    element ``e``, from 0 at its first corner to 1 at its last: split where
    its parts change, and at ``more``; the nodes, those of the side in the
    part beside the stretch."""
    at = loads.side_nodes(len(m.elements[e]), side)

    def on_side(s):
        return ((s, 0.0), (1.0 - s, s), (0.0, 1.0 - s))[side]

    def param(xi, eta):
        return (xi, eta, 1.0 - eta)[side]

    def gap(xi, eta):
        return abs((eta, 1.0 - xi - eta, xi)[side])
    breaks = {0.0, 1.0, *more}
    for _nodes, triangles in m.cut(e).parts:
        for tri in triangles:
            for xi, eta in tri:
                if gap(xi, eta) <= 1e-9:
                    breaks.add(min(1.0, max(0.0, param(xi, eta))))
    breaks = sorted(breaks)
    inward = ((0.0, 1e-7), (-1e-7, -1e-7), (1e-7, 0.0))[side]
    out = []
    for s0, s1 in zip(breaks, breaks[1:]):
        if s1 - s0 <= 1e-12:
            continue
        mid = on_side(0.5 * (s0 + s1))
        local = (1.0 - mid[0] - mid[1] - inward[0] - inward[1], mid[0] + inward[0],
                 mid[1] + inward[1])
        part = _part_at(m, e, local)
        out.append(([part[a] for a in at], s0, s1))
    return out


def _cut_edge_forces(m: EngineModel, q, axi: bool) -> list:
    """(nodes, forces) of the traction ``q`` on a side of a cut element (spec
    031): the side split where its parts change, each stretch integrated as
    loads.edge_forces does and put on the nodes of the part beside it."""
    element = m.elements[q.element]
    xy = [m.nodes[element[a]] for a in loads.side_nodes(len(element), q.side)]
    more = () if q.water is None else loads.water_breaks(xy, q.water[1])        # spec 041, D2
    return [(nodes, loads.stretch_forces(xy, s0, s1, q.start, q.end, q.normal, axi, q.water))
            for nodes, s0, s1 in cut_side(m, q.element, q.side, more)]


def _held_somewhere(m: EngineModel, e: int, i: int) -> bool:
    """Whether a stage from ``i`` on holds part of the force of element
    ``e`` while it stays out (only then is its E computed)."""
    for s in m.stages[i:]:
        if s.active[e]:
            return False
        if held_of(s, e) > 0.0:
            return True
    return False


def bolt_links(m: EngineModel, stage) -> list[list[int]]:
    """The nodes every installed bolt of ``stage`` joins: those of the
    elements its points and its interfaces are tied to (spec 014)."""
    out = []
    on = bolts_active(stage, len(m.bolts))
    for j in range(len(m.bolts)):
        if not on[j]:
            continue
        hosts = bolt_hosts(m, stage, j)
        elements = {e for e in hosts[0] + hosts[1] if e is not None}
        nodes = sorted({n for e in elements for n in m.elements[e]})
        if nodes:
            out.append(nodes)
    return out


def pieces(m: EngineModel, active, beams_on=None) -> list[list[int]]:
    """The active elements split into pieces connected by their nodes
    (spec 012, D7), each in increasing order, the pieces by their first
    element. Installed beams join their nodes too (spec 013): ``piece_beams``
    gives the beams of each piece."""
    return [els for els, _beams in _pieces(m, active, beams_on)]


def _pieces(m: EngineModel, active, beams_on=None, links=()) -> list[tuple[list[int], list[int]]]:
    """(elements, beams) of every piece, by their first element, the pieces
    of beams alone after, by their first beam; ``links``, node lists joined
    too (the bolts, spec 014)."""
    parent: dict[int, int] = {}

    def root(n):
        while parent[n] != n:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n

    def join(nodes):
        for n in nodes:
            parent.setdefault(n, n)
        first = root(nodes[0])
        for n in nodes[1:]:
            r = root(n)
            if r != first:
                parent[r] = first
    beams_on = () if beams_on is None else beams_on
    for e, on in enumerate(active):
        if on:
            join(m.element_nodes(e))
    for j, on in enumerate(beams_on):
        if on:
            join(m.beams[j].nodes)
    for nodes in links:
        join(nodes)
    out: dict[int, tuple[list[int], list[int]]] = {}
    for e, on in enumerate(active):
        if on:
            out.setdefault(root(m.element_nodes(e)[0]), ([], []))[0].append(e)
    for j, on in enumerate(beams_on):
        if on:
            out.setdefault(root(m.beams[j].nodes[0]), ([], []))[1].append(j)
    return sorted(out.values(), key=lambda p: (not p[0], p[0][0] if p[0] else p[1][0]))


def _reactions(result_reactions: dict[int, float], used: list[int],
               n_translations: int | None = None) -> dict[int, tuple[float, float]]:
    """node -> (R_x, R_y), from the reactions of the stage's system, whose
    node k is the model's node used[k] (the rotations, past
    ``n_translations``, are not here: ``_rotation_reactions``)."""
    out: dict[int, list[float]] = {}
    for dof, value in result_reactions.items():
        if n_translations is not None and dof >= n_translations:
            continue
        out.setdefault(used[dof // 2], [0.0, 0.0])[dof % 2] = float(value)
    return {n: (r[0], r[1]) for n, r in sorted(out.items())}


def _thermal_increments(m: EngineModel, i: int, points, per_element: int, was_active,
                        on_beams, was_beam):
    """The thermal strain of stage ``i`` (spec 030, D8): its totals less those
    of the stage before at the points active in both (an element that enters
    takes its total, which the model gives as nought: it is born with no
    thermal strain, D7); for the integration points ``points`` of the stage
    and the beams ``on_beams``. (None, None) when no stage has any."""
    stage = m.stages[i]
    before = m.stages[i - 1] if i > 0 else None
    heat = beam_heat = None
    now, then = stage.thermal_strains, before.thermal_strains if before is not None else None
    if now is not None or then is not None:
        heat = [(now[g] if now is not None else 0.0)
                - (then[g] if then is not None and was_active[m.point_element(g)] else 0.0)
                for g in points]
    now = stage.beam_thermal_strains
    then = before.beam_thermal_strains if before is not None else None
    if (now is not None or then is not None) and on_beams:
        beam_heat = []
        for j in on_beams:
            k = len(now[j]) if now is not None else len(then[j])
            a = now[j] if now is not None else (0.0,) * k
            b = then[j] if then is not None and was_beam[j] else (0.0,) * k
            beam_heat.append(tuple(x - y for x, y in zip(a, b)))
    return heat, beam_heat


def same_data(a, b) -> bool:
    """Whether two stages ask for the same state: the same active elements,
    restraints, imposed displacements and loads (spec 008, D14). The
    settings of the solution do not count: they say how to reach the state,
    not which one."""
    return (a.active == b.active and a.restraints == b.restraints and a.imposed == b.imposed
            and a.nodal_loads == b.nodal_loads and a.point_loads == b.point_loads
            and a.edge_loads == b.edge_loads and a.pore_pressures == b.pore_pressures
            and a.unit_weights == b.unit_weights and a.element_material == b.element_material
            and a.held == b.held and a.beams_active == b.beams_active
            and a.rotation_restraints == b.rotation_restraints and a.beam_loads == b.beam_loads
            and a.bolts_active == b.bolts_active and a.bolt_loads == b.bolt_loads
            and a.joints_active == b.joints_active and a.links_active == b.links_active
            and a.drained == b.drained and a.duration == 0.0 and b.duration == 0.0
            and a.seismic == b.seismic and a.thermal_strains == b.thermal_strains
            and a.beam_thermal_strains == b.beam_thermal_strains)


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


def _placed(err, stage_model: solver.Model, active) -> None:
    """Where a stage that failed stopped (spec 038, D25), on its error:
    ``place`` = (x, y), the centroid of the element whose point could not be
    updated, and ``at_element`` its number in the whole model; or the node
    with the largest unbalanced force of the last iteration, without an
    element. The other failures say no place."""
    err.place = err.at_element = None
    if isinstance(err, solver.StateUpdateError):
        xy = [stage_model.nodes[n] for n in stage_model.elements[err.element]]
        err.place = (sum(p[0] for p in xy) / len(xy), sum(p[1] for p in xy) / len(xy))
        err.at_element = int(active[err.element])
    elif isinstance(err, solver.NotConvergedError) and err.dof is not None \
            and err.dof < 2 * len(stage_model.nodes):
        x, y = stage_model.nodes[err.dof // 2]
        err.place = (float(x), float(y))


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
            project_start: bool = False, probe: Callable | None = None
            ) -> Iterator[StageOutcome]:
    """``stages`` from stage ``first`` on, starting from ``before`` (None:
    the initial state); with ``force``, a stage with the data of the one
    before is solved all the same. ``probe``, if given, is called with the
    system of the first one and what it starts with, and nothing is
    solved (``natural_frequencies``)."""
    validate(m)
    per_element = m.n_points // len(m.elements) if m.elements else 0
    axis = set(axis_nodes(m))
    width = state_width(m.materials[k].law for i in range(len(m.stages))
                        for k in set(material_of(m, i)))
    zero_state = (0.0,) * width
    zero_stress = (0.0, 0.0, 0.0, 0.0)
    n_beams, n_rot = len(m.beams), m.n_rotations
    base = 2 * len(m.nodes)
    n_bolts, n_bdofs = len(m.bolts), m.n_bolt_dofs
    bolt_base = base + n_rot
    n_joints = len(m.joints)
    # the stretches of the XFEM joints (spec 031) go with the joint elements,
    # after them
    n_all = n_joints + len(m.xfem_segments)
    n_links = len(m.links)
    # the infinite boundary (spec 016, D3): what the fixed boundary held in
    # the initial state, their starting force and the base of the warning
    balance = initial_balance(m, per_element) if m.infinites else None
    # the pore water (spec 019): only a model with a porous or undrained
    # material carries an excess; any other is solved as before, bit for bit
    porous = any(mat.undrained or mat.permeability is not None for mat in m.materials)
    if before is None or before.excess_nodes is None:
        excess_nodes = np.zeros(len(m.nodes))
        excess_points: list[float | None] = [0.0] * m.n_points
    else:
        excess_nodes = np.array(before.excess_nodes, dtype=np.float64)
        excess_points = [0.0 if x is None else float(x) for x in before.excess_points]
    rule = m.rule if m.elements else None
    all_points: list = []
    # the dynamics (spec 028): what the stage before leaves, and the reactions of its
    # supports (model dof -> force)
    n_model = base + n_rot + n_bdofs
    carried = None if before is None or before.dynamic is None else before.dynamic.carried
    supports = {} if before is None else _support_forces(before, base)
    if before is None:
        stresses: list[Stress | None] = (list(m.initial_stresses)
                                         if m.initial_stresses is not None
                                         else [zero_stress] * m.n_points)
        states: list[tuple[float, ...] | None] = [zero_state] * m.n_points
        displacement = np.zeros(2 * len(m.nodes))
        # the initial state has every element, with the materials of stage 0,
        # and no beam: a beam of the first stage enters it (spec 013, D9)
        was_active = (True,) * len(m.elements)
        forces: dict = {}
        rotations = np.zeros(n_rot)
        beam_states: list = [None] * n_beams
        was_beam = (False,) * n_beams
        bolt_states: list = [None] * n_bolts
        was_bolt = (False,) * n_bolts
        bolt_displacement = np.zeros(n_bdofs)
        joint_states: list = [None] * n_all
        link_states: list = [None] * n_links
        was_link = (False,) * n_links
        infinite_states = (initial_infinite_states(m, balance) if m.infinites else None)
    else:
        if len(before.stresses) != m.n_points or len(before.displacement) != 2 * len(m.nodes):
            raise ValueError("the state to start from is not of this model")
        stresses = list(before.stresses)
        states = ([zero_state] * m.n_points if not before.states
                  else [None if a is None else (tuple(a) + zero_state)[:width]
                        for a in before.states])
        displacement = np.array(before.displacement, dtype=np.float64)
        was_active = (tuple(before.active) if before.active
                      else tuple(before.stresses[m.points_of(e).start] is not None
                                 for e in range(len(m.elements))))
        forces = dict(before.excavation_forces)
        rotations = (np.array(before.rotations, dtype=np.float64) if before.rotations
                     else np.zeros(n_rot))
        beam_states = list(before.beam_states) if before.beam_states else [None] * n_beams
        was_beam = tuple(before.beams_active) if before.beams_active else (False,) * n_beams
        bolt_states = list(before.bolt_states) if before.bolt_states else [None] * n_bolts
        was_bolt = tuple(before.bolts_active) if before.bolts_active else (False,) * n_bolts
        bolt_displacement = (np.array(before.bolt_displacements, dtype=np.float64)
                             if before.bolt_displacements else np.zeros(n_bdofs))
        joint_states = list(before.joint_states) if before.joint_states else [None] * n_all
        link_states = list(before.link_states) if before.link_states else [None] * n_links
        was_link = tuple(before.links_active) if before.links_active else (False,) * n_links
        infinite_states = (None if not m.infinites else list(before.infinite_states)
                           if before.infinite_states else initial_infinite_states(m, balance))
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
                    m, i, e, [stresses[g] for g in m.points_of(e)]))
            elif stage.active[e]:
                forces.pop(e, None)
        # what enters (D2): unstressed elements, nodes from nought
        entered = tuple(e for e in range(len(m.elements)) if stage.active[e] and not was_active[e])
        beam_on = beams_active(stage, n_beams)
        alive_before = {n for e in range(len(m.elements)) if was_active[e]
                        for n in m.element_nodes(e)}
        alive_before |= {n for j in range(n_beams) if was_beam[j] for n in m.beams[j].nodes}
        alive_before |= {n for k in range(n_links) if was_link[k]
                         for n in (m.links[k].a, m.links[k].b)}
        turning_before = {r for j in range(n_beams) if was_beam[j] for r in m.beams[j].rotations}
        projected = None
        for e in entered:
            for g in m.points_of(e):
                stresses[g], states[g] = zero_stress, zero_state
                if porous:
                    excess_points[g] = 0.0          # and with no excess (spec 019)
        # a beam that enters starts with no forces (spec 013, D9): one out of
        # the stage before has no state (None), as every outcome leaves it
        # a change of material (D3): stresses kept, state variables nought, the
        # points returned to the new surface before the first increment
        changed = [e for e in range(len(m.elements)) if stage.active[e] and was_active[e]
                   and old_material[e] != new_material[e]]
        if changed:
            projected = set()
            for e in changed:
                for g in m.points_of(e):
                    states[g] = zero_state
                    projected.add(g)
        # the stage's system: its active elements and beams and their nodes,
        # renumbered, then the rotations of its beams
        active = [e for e in range(len(m.elements)) if stage.active[e]]
        on_beams = [j for j in range(n_beams) if beam_on[j]]
        # the joints (spec 015): the copies a joint not installed separates
        # are one node, its root (D7)
        root = _aliases(m, stage) if (n_joints or m.xfem_separated) else {}
        joint_on = ((joints_on(m, stage) if n_joints else ())
                    + (segments_on(m, stage) if m.xfem_segments else ()))
        # the links (spec 016, D6)
        link_on = links_active(stage, n_links) if n_links else ()
        on_links = [k for k in range(n_links) if link_on[k]]
        used = sorted({root.get(n, n) for e in active for n in m.element_nodes(e)}
                      | {root.get(n, n) for j in on_beams for n in m.beams[j].nodes}
                      | {root.get(n, n) for k in on_links for n in (m.links[k].a, m.links[k].b)})
        local = {n: k for k, n in enumerate(used)}
        for n, r in root.items():
            if r in local:
                local[n] = local[r]
        turning = sorted({r for j in on_beams for r in m.beams[j].rotations})
        local_rotation = {r: k for k, r in enumerate(turning)}
        entered_nodes = tuple(n for n in used if n not in alive_before)
        entered_nodes += tuple(n for n, r in sorted(root.items()) if r in entered_nodes)
        for n in entered_nodes:
            displacement[2 * n] = displacement[2 * n + 1] = 0.0
            if porous:
                excess_nodes[n] = 0.0
        for r in turning:
            if r not in turning_before:
                rotations[r] = 0.0
        n_translations = 2 * len(used)
        # the bolts (spec 014): their own dofs after the rotations, the
        # elements they are tied to, what enters
        bolt_on = bolts_active(stage, n_bolts)
        on_bolts = [j for j in range(n_bolts) if bolt_on[j]]
        hosts = {j: bolt_hosts(m, stage, j) for j in on_bolts}
        moving_before = {d for j in range(n_bolts) if was_bolt[j]
                         for d in m.bolts[j].dofs if d is not None}
        sliding = sorted({d for j in on_bolts for d in m.bolts[j].dofs if d is not None})
        for d in sliding:
            if d not in moving_before:
                bolt_displacement[d] = 0.0
        dofs = np.array([2 * n + c for n in used for c in (0, 1)]
                        + [base + r for r in turning] + [bolt_base + d for d in sliding],
                        dtype=np.int64)
        local_dof = {2 * n + c: 2 * k + c for n, k in local.items() for c in (0, 1)}
        local_dof.update({base + r: n_translations + k for r, k in local_rotation.items()})
        local_dof.update({bolt_base + d: n_translations + len(turning) + k
                          for k, d in enumerate(sliding)})
        entering_bolts = {j for j in on_bolts if not was_bolt[j]}
        frozen = {j: _bolt_frozen(m, j, j in entering_bolts) for j in on_bolts}
        points = [g for e in active for g in m.points_of(e)]
        # the pore water (spec 019, D6, D8): the coupled elements; one pressure
        # dof per corner of theirs (the root of a copy), after the bolts'; the
        # drained ones held at nought, or brought to it along the stage
        coupled = (coupled_elements(m, i) if porous else (False,) * len(m.elements))
        on_coupled = [e for e in active if coupled[e]]
        p_nodes = sorted({root.get(n, n) for e in on_coupled for nodes in _coupled_parts(m, e)
                          for n in nodes[:3]})
        p_base = n_translations + len(turning) + len(sliding)
        if on_coupled and stage.initial_excess:
            # the excess the stage starts from (spec 041, D6), before the drained
            # nodes are brought to nought
            near = {n for e in on_coupled for nodes in _coupled_parts(m, e) for n in nodes}
            for n in near | {root.get(n, n) for n in near}:
                excess_nodes[n] += stage.initial_excess
            for e in on_coupled:
                for g in m.points_of(e):
                    excess_points[g] = (excess_points[g] or 0.0) + stage.initial_excess
        local_p = {n: p_base + k for k, n in enumerate(p_nodes)}
        stored, excess_start = (), 0.0
        if on_coupled:
            if not all_points:
                all_points.extend(model_points(m))
            excess_start = _excess_volume(m, on_coupled, all_points, excess_points)
            corner = {n: local_p[root.get(n, n)] for e in on_coupled
                      for nodes in _coupled_parts(m, e) for n in nodes[:3]}
            stored = _stored_by_stage(m, i, [e for e in on_coupled if was_active[e]],
                                      all_points, corner)
        drained = {root.get(n, n) for n in stage.drained} & set(local_p)
        p_held = {local_p[n] for n in drained if excess_nodes[n] == 0.0}
        p_imposed = {local_p[n]: -float(excess_nodes[n]) for n in drained
                     if excess_nodes[n] != 0.0}
        system_coupling = None
        joint_excess, kept_excess = (_joint_excess(m, i, joint_on, coupled, excess_points)
                                     if porous and n_all else ([], []))
        if on_coupled:
            where = {e: k for k, e in enumerate(active)}
            mats = material_of(m, i)
            system_coupling = cp.SystemCoupling(
                tuple(where[e] for e in on_coupled),
                tuple(tuple(local_p[root.get(n, n)] for n in _coupled_parts(m, e)[0][:3])
                      for e in on_coupled),
                tuple(_mobility(m.materials[mats[e]], m.water_unit_weight) for e in on_coupled),
                tuple(float(m.materials[mats[e]].storage) for e in on_coupled),
                float(stage.theta),
                _coupled_cut(m, on_coupled, local, local_p, root) if m.cut_elements else None,
                stored,
                tuple((local_dof[2 * root.get(d // 2, d // 2) + d % 2], local_p[root.get(n, n)], v)
                      for d, n, v in joint_excess))
        coupling_start = [float(excess_nodes[n]) for n in p_nodes]

        imposed_total = {2 * d.node + d.component: d.value for d in stage.imposed}
        held = {2 * r.node + c for r in stage.restraints
                for c, on in ((0, r.x), (1, r.y)) if on and r.node in local}
        held |= {2 * n for n in axis if n in local}
        held |= {base + r for r in stage.rotation_restraints if r in local_rotation}
        held -= set(imposed_total)
        constrained = {local_dof[d] for d in held | set(imposed_total)}
        links = bolt_links(m, stage) if n_bolts else []
        if n_all or root:
            links = list(links) + _joint_links(m, joint_on, root)
        if on_links:
            links = list(links) + [[m.links[k].a, m.links[k].b] for k in on_links]
        # a piece with an infinite element is held by it (spec 016, D1)
        held_far = {root.get(n, n) for f in m.infinites for n in f.nodes}
        # and the components a spring to the ground holds (spec 042, D14)
        sprung = {local_dof[2 * root.get(m.links[k].a, m.links[k].a) + c] for k in on_links
                  if m.links[k].ground for c in (0, 1)
                  if abs(m.links[k].direction[c]) > 1.0 - 1e-9}
        whole = _pieces(m, stage.active, beam_on, links)
        for piece, piece_beams in whole:
            nodes = sorted({root.get(n, n) for e in piece for n in m.element_nodes(e)}
                           | {root.get(n, n) for j in piece_beams for n in m.beams[j].nodes})
            spins = sorted({r for j in piece_beams for r in m.beams[j].rotations})
            index = {local_dof[2 * n + c]: 2 * k + c for k, n in enumerate(nodes) for c in (0, 1)}
            index.update({local_dof[base + r]: 2 * len(nodes) + k for k, r in enumerate(spins)})
            own = set(index) & (constrained | sprung)
            free = free_motions([m.nodes[n] for n in nodes], m.analysis,
                                {index[d] for d in own}, len(spins))
            if free and not (held_far & set(nodes)) and stage.dynamic is None and probe is None:
                raise InsufficientRestraintError(i, free, tuple(piece), len(whole) == 1,
                                                 tuple(piece_beams))

        load = stage_load(m, i)
        for e, kept in forces.items():
            fraction = held_of(stage, e)
            if fraction and not stage.active[e]:
                for a, n in enumerate(m.element_nodes(e)):
                    load[2 * n] -= fraction * kept[2 * a]
                    load[2 * n + 1] -= fraction * kept[2 * a + 1]
        if porous:
            # the excess of an active element not coupled in the stage stays as
            # it was, part of its pore pressure: its force is load (spec 019, D6)
            frozen = [g for e in active if not coupled[e]
                      for g in m.points_of(e)
                      if excess_points[g]]
            if frozen:
                if not all_points:
                    all_points.extend(model_points(m))
                load[:base] += solver.internal_forces(
                    [all_points[g] for g in frozen],
                    [(excess_points[g], excess_points[g], excess_points[g], 0.0)
                     for g in frozen], base)
            for d, v in kept_excess:                # and inside the joints (spec 042, D26)
                load[d] += v
        for n, r in root.items():
            # what acts on a copy acts on its root (spec 015, D7)
            load[2 * r] += load[2 * n]
            load[2 * r + 1] += load[2 * n + 1]
            load[2 * n] = load[2 * n + 1] = 0.0
        released: dict[int, float] = {}
        if stage.dynamic is not None:
            # what the stage lets go leaves its reaction (spec 028, D11)
            given = dict(carried.released) if carried is not None else {}
            if i == 0:
                given = _initial_supports(m, stage, per_element)
            for d, r in supports.items():
                given.setdefault(d, r)
            kept = held | set(imposed_total) | {2 * x.node + x.component
                                                for x in stage.dynamic.motions}
            released = {d: r for d, r in given.items()
                        if d in local_dof and d not in kept and r != 0.0}
            for d, r in released.items():
                load[root.get(d // 2, d // 2) * 2 + d % 2 if d < base else d] += r
        unbounded = (_unbounded(load[:base], balance, held | set(imposed_total))
                     if balance is not None else ())
        load = load[dofs]
        if p_nodes:
            # the rows of the pressure dofs aim at nought (spec 019, D18)
            load = np.concatenate([load, np.zeros(len(p_nodes))])
        system_beams = tuple(
            bm.SystemBeam(tuple(local_dof[d] for d in beam_dofs(m, m.beams[j])),
                          tuple(m.nodes[n] for n in m.beams[j].nodes),
                          m.sections[m.beams[j].section]) for j in on_beams)
        system_bolts = tuple(bar for j in on_bolts for bar in _system_bars(
            m, j, hosts[j], local_dof, bolt_base, frozen[j]))
        on_joints = [j for j in range(n_all) if joint_on[j]]
        system_joints = tuple(_system_joint(m, j, i, local_dof) if j < n_joints
                              else _system_segment(m, j - n_joints, i, local_dof)
                              for j in on_joints)
        system_infinites = tuple(
            inf.SystemInfinite(tuple((local_dof[2 * n], local_dof[2 * n + 1]) for n in f.nodes),
                               tuple(m.nodes[n] for n in f.nodes), tuple(m.infinite_pole),
                               laws[f.element].young, laws[f.element].poisson)
            for f in m.infinites)
        system_links = tuple(
            lk.SystemLink((local_dof[2 * m.links[k].a], local_dof[2 * m.links[k].a + 1]),
                          (local_dof[2 * m.links[k].b], local_dof[2 * m.links[k].b + 1]),
                          tuple(m.links[k].direction), m.links[k].length,
                          m.link_laws[m.links[k].law], m.links[k].ground) for k in on_links)
        # the law of every point where some parameter varies (spec 020, D12)
        point_laws = (tuple(law_at(m.materials[new_material[e]], g) for e in active
                            for g in m.points_of(e))
                      if varies(m) else None)
        engine_model = solver.Model([m.nodes[n] for n in used],
                                    [tuple(local[n] for n in _geometry_nodes(m, e))
                                     for e in active],
                                    [laws[e] for e in active],
                                    frozenset(local_dof[d] for d in held) | frozenset(p_held),
                                    m.analysis, system_beams,
                                    len(turning) + len(sliding) + len(p_nodes), system_bolts,
                                    system_joints, system_infinites, system_links,
                                    system_coupling, point_laws,
                                    _cut_of(m, active, local) if m.cut_elements else None,
                                    m.full_integration)
        start = [stresses[g] for g in points]
        beam_start = ([beam_states[j] if beam_states[j] is not None
                       else [(0.0,) * bm.state_size(m.sections[m.beams[j].section])]
                       * len(bm.points([m.nodes[n] for n in m.beams[j].nodes],
                                       m.sections[m.beams[j].section].formulation))
                       for j in on_beams] if on_beams else None)
        bolt_start = ([s for j in on_bolts for s in (
            bolt_initial_states(m, j) if (j in entering_bolts or bolt_states[j] is None)
            else bolt_states[j])] if on_bolts else None)
        joint_start = ([joint_states[j] if joint_states[j] is not None
                        else joint_initial_states(m, j, stresses, per_element, stage.active)
                        if j < n_joints
                        else segment_initial_states(m, j - n_joints, stresses, stage.active)
                        for j in on_joints] if on_joints else None)
        link_start = ([link_states[k] if (was_link[k] and link_states[k] is not None)
                       else (0.0,) * lk.STATE for k in on_links] if on_links else None)
        infinite_start = list(infinite_states) if m.infinites else None
        increments = {local_dof[d]: value - displacement[d] for d, value in imposed_total.items()}
        removed = tuple(n for n in range(len(m.nodes)) if n not in local)
        pressures = (None if stage.pore_pressures is None else
                     tuple(float(stage.pore_pressures[g]) if stage.active[m.point_element(g)]
                           else None for g in range(m.n_points)))
        heard = None if progress is None else (lambda it, i=i: progress(i, it))
        construction = dict(entered_nodes=entered_nodes, entered_elements=entered,
                            held=None if stage.held is None else tuple(stage.held),
                            excavation_forces=dict(forces), unbounded=unbounded)
        # what was active in the stage before, for the thermal strain (spec 030, D8)
        active_before, beams_before = was_active, was_beam
        was_active = tuple(stage.active)
        was_beam = beam_on
        was_bolt = bolt_on
        was_link = link_on

        def beam_outcome(final_states, results) -> dict:
            """The beams of the outcome: their states, their forces, the
            rotations and the moments of the rotations held."""
            out_states: list = [None] * n_beams
            out_forces: list = [None] * n_beams
            for j, st, res in zip(on_beams, final_states, results):
                out_states[j] = [tuple(s) for s in st]
                out_forces[j] = _beam_forces(m, i, j, res)
            return dict(rotations=tuple(float(r) for r in rotations), beams_active=beam_on,
                        beam_states=tuple(out_states), beam_forces=tuple(out_forces))

        def bolt_outcome(final_states, results) -> dict:
            """The bolts of the outcome: the states of their bars, their
            forces and the displacements of their dofs."""
            out_states: list = [None] * n_bolts
            out_forces: list = [None] * n_bolts
            k = 0
            for j in on_bolts:
                n_bars = len(m.bolts[j].points) - 1
                out_states[j] = [tuple(float(x) for x in s) for s in final_states[k:k + n_bars]]
                out_forces[j] = _bolt_forces(m, j, hosts[j], results[k:k + n_bars], frozen[j],
                                             displacement, bolt_displacement)
                k += n_bars
            return dict(bolts_active=bolt_on, bolt_states=tuple(out_states),
                        bolt_forces=tuple(out_forces),
                        bolt_displacements=tuple(float(x) for x in bolt_displacement))

        def joint_outcome(final_states, results=None) -> dict:
            """The joints of the outcome: the states of their pairs and their
            values (D8), with the mode of the last step converged."""
            out_states: list = [None] * n_all
            out_values: list = [None] * n_all
            results = results or [None] * len(on_joints)
            for j, st, rs in zip(on_joints, final_states, results):
                out_states[j] = [tuple(float(x) for x in s) for s in st]
                modes = [int(s[6]) for s in st] if rs is None else [int(r.mode) for r in rs]
                out_values[j] = tuple((s[0], s[1], s[3], s[4], s[5], md, s[2] != 0.0)
                                      for s, md in zip(out_states[j], modes))
            return dict(joints_active=(joints_active(stage, n_joints)
                                       + tuple(xfem_active(stage, m.n_xfem_joints)[sg.joint]
                                               for sg in m.xfem_segments)),
                        joint_states=tuple(out_states), joint_values=tuple(out_values))

        def link_outcome(final_states, results=None) -> dict:
            """The links of the outcome (spec 016, D6): their states and
            values, with the mode of the last step converged."""
            out_states: list = [None] * n_links
            out_values: list = [None] * n_links
            results = results or [None] * len(on_links)
            for k, st, r in zip(on_links, final_states, results):
                out_states[k] = tuple(float(x) for x in st)
                mode = int(st[4]) if r is None else int(r.mode)
                out_values[k] = (st[0], st[1], st[2], mode, st[3] != 0.0)
            return dict(links_active=link_on, link_states=tuple(out_states),
                        link_values=tuple(out_values))

        def water_outcome() -> dict:
            """The pore water of the outcome (spec 019): the excess per node
            and per point, the coupled elements, the duration and theta, and
            the TOTAL pore pressure where there is an excess."""
            if not porous:
                return dict(pore_pressures=pressures)
            nodal = excess_nodes
            at_points = tuple(excess_points[g] if stage.active[m.point_element(g)] else None
                              for g in range(m.n_points))
            total = pressures
            if any(x for x in at_points if x is not None):
                total = tuple(None if x is None else
                              x + (0.0 if pressures is None or pressures[g] is None
                                   else pressures[g])
                              for g, x in enumerate(at_points))
            return dict(pore_pressures=total, excess_nodes=tuple(float(x) for x in nodal),
                        excess_points=at_points, coupled=tuple(coupled),
                        duration=float(stage.duration), theta=float(stage.theta),
                        excess_volume=(None if not on_coupled else (
                            excess_start, _excess_volume(m, on_coupled, all_points,
                                                         excess_points))))

        def unsolved() -> StageOutcome:
            """The stage changes nothing: the state stays; its reactions
            are recomputed."""
            nonlocal stresses, states, beam_states, bolt_states, joint_states, link_states
            f_int = np.array(solver.internal_forces(
                solver.integration_points(engine_model) if engine_model.elements else [],
                start, len(dofs)))
            extra: dict = {}
            if on_beams:
                beams = bm.Beams(system_beams, len(dofs))
                closing = beams.update(beam_start, [0.0] * len(dofs))
                f_int = f_int + np.array(closing.forces)
                extra = beam_outcome(closing.states, closing.results)
                beam_states = list(extra["beam_states"])
            elif n_beams:
                extra = beam_outcome([], [])
                beam_states = [None] * n_beams
            if on_bolts:
                bolts = bt.Bolts(system_bolts, len(dofs))
                closing = bolts.update(bolt_start, [0.0] * len(dofs))
                f_int = f_int + np.array(closing.forces)
                extra.update(bolt_outcome(closing.states, closing.results))
                bolt_states = list(extra["bolt_states"])
            elif n_bolts:
                extra.update(bolt_outcome([], []))
                bolt_states = [None] * n_bolts
            if on_joints:
                joints = jt.Joints(system_joints, len(dofs))
                closing = joints.update(joint_start, [0.0] * len(dofs))
                f_int = f_int + np.array(closing.forces)
                extra.update(joint_outcome(closing.states))
                joint_states = list(extra["joint_states"])
            elif n_all:
                extra.update(joint_outcome([]))
                joint_states = [None] * n_all
            if system_infinites:
                group = inf.Infinites(system_infinites, len(dofs))
                f_int = f_int + np.array(group.internal_forces(infinite_start))
                extra.update(infinite_states=tuple(tuple(x) for x in infinite_start))
            if on_links:
                group = lk.Links(system_links, len(dofs))
                closing = group.update(link_start, [0.0] * len(dofs))
                f_int = f_int + np.array(closing.forces)
                extra.update(link_outcome(closing.states))
                link_states = list(extra["link_states"])
            elif n_links:
                extra.update(link_outcome([]))
                link_states = [None] * n_links
            _copy_to_aliases(displacement, root)
            reactions = {d: f_int[d] - load[d] for d in sorted(constrained)}
            stresses = [stresses[g] if stage.active[m.point_element(g)] else None
                        for g in range(m.n_points)]
            states = [states[g] if stage.active[m.point_element(g)] else None
                      for g in range(m.n_points)]
            return StageOutcome(
                [float(u) for u in displacement], list(stresses),
                _reactions(reactions, used, n_translations), [False] * m.n_points,
                tuple(sorted(axis & set(used))), False,
                steps=stage.steps, tolerance=stage.tolerance,
                active=tuple(stage.active), removed_nodes=removed,
                states=tuple(states), modes=(0,) * m.n_points,
                rotation_reactions=_rotation_reactions(reactions, turning, n_translations),
                **construction, **extra, **water_outcome())

        if probe is not None:
            probe(engine_model, start, [tuple(states[g]) for g in points], beam_start, bolt_start,
                  joint_start, link_start, active, local_dof, dofs, constrained)
            return
        # a stage in which the strength of a joint starts acting is solved (D7)
        if not force and i > 0 and stage.dynamic is None and same_data(stage, m.stages[i - 1]) and not any(
                joint.slip_from == i for joint in (*m.joints, *m.xfem_segments)):
            yield unsolved()
            continue
        if projected:
            project = [g in projected for g in points]
            project = True if project_start else project
        else:
            project = project_start
        # the states of the stage's laws (the solver's width); a point keeps
        # the rest of its own for a later stage (an elastic stage between two
        # of Duncan-Chang, spec 022: the elastic laws keep none)
        stage_width = state_width(engine_model.materials)
        moving = recorder = None
        if stage.dynamic is not None:
            if carried is None:
                v0 = np.zeros(n_model)
                v0[0:base:2], v0[1:base:2] = stage.dynamic.initial_velocity
                carried = dn.Carried(np.zeros(n_model), v0, np.zeros(n_model))
            moving, notes = dn.build(
                m, i, stage, active, local_dof, len(dofs), system_beams, stresses, states,
                per_element, constrained, increments, carried, dofs)
            # a tie may hold one more dof: the solver's restraints are those of ``constrained``
            engine_model = replace(engine_model, restrained=frozenset(
                constrained - {x.dof for x in moving.motions}))
            notes["released"] = len(released)
            recorder = dn.Recorder(m, stage, active, local_dof, np.concatenate(
                [displacement, rotations, bolt_displacement])[dofs], per_element,
                (lambda asked, results, i=i, on=tuple(on_beams), start=beam_start, was=beams_before:
                 _ends_of_beams(m, i, on, start, was, asked, results)) if on_beams else None)
            increments = {}
        heat, beam_heat = _thermal_increments(m, i, points, per_element, active_before,
                                              on_beams, beams_before)
        try:
            # a coupled stage has no line search and no regularized path
            # (spec 019, D12)
            result = solver.solve_stage(engine_model, start, list(load), stage.steps,
                                        stage.tolerance, stage.max_iterations,
                                        stage.max_cuts, variant, increments,
                                        heard, should_stop,
                                        None if stage.factors is None else list(stage.factors),
                                        stage.automatic,
                                        None if on_coupled else stage.line_search,
                                        [tuple(states[g])[:stage_width] for g in points],
                                        project_start=project,
                                        regularized=(None if on_coupled or moving is not None
                                                     else stage.regularized),
                                        initial_beam_states=beam_start,
                                        initial_bolt_states=bolt_start,
                                        initial_joint_states=joint_start,
                                        initial_infinite_states=infinite_start,
                                        initial_link_states=link_start,
                                        duration=float(stage.duration) if on_coupled else 0.0,
                                        initial_coupling_states=(coupling_start if on_coupled
                                                                 else None),
                                        imposed_at_start=p_imposed, dynamics=moving,
                                        observe=recorder, thermal_strain=heat,
                                        beam_thermal_strain=beam_heat)
        except solver.NoLoadError:
            yield unsolved()
            continue
        except solver.STAGE_FAILURES as err:
            _placed(err, engine_model, active)
            raise
        solved = np.array(result.displacement)
        displacement[dofs[:n_translations]] += solved[:n_translations]
        for r, k in local_rotation.items():
            rotations[r] += solved[n_translations + k]
        for k, d in enumerate(sliding):
            bolt_displacement[d] += solved[n_translations + len(turning) + k]
        _copy_to_aliases(displacement, root)
        dynamic = None
        if moving is not None:
            dynamic, carried = _dynamic_outcome(m, stage, result.dynamics, recorder, dofs, root,
                                                n_model, base, carried, released, notes)
        new: list[Stress | None] = [None] * m.n_points
        new_states: list[tuple[float, ...] | None] = [None] * m.n_points
        plastic = [False] * m.n_points
        modes = [0] * m.n_points
        for g, s, a, yielded, mode in zip(points, result.stresses, result.states,
                                          result.plastic, result.modes):
            kept = () if states[g] is None else tuple(states[g])[len(a):]
            new[g], new_states[g], plastic[g], modes[g] = s, tuple(a) + kept, yielded, mode
        stresses, states = new, new_states
        if on_coupled:
            # the excess at the end (spec 019): its dofs, the copies of their
            # roots, and the points of the coupled elements
            for n, v in zip(p_nodes, result.coupling_states):
                excess_nodes[n] = v
            for n in drained:
                excess_nodes[n] = 0.0               # held there: nought, not its rounding
            for n, r in root.items():
                if r in local_p:
                    excess_nodes[n] = excess_nodes[r]
            for e in on_coupled:
                for element in _coupled_parts(m, e):
                    for k in range(3, len(element)):
                        excess_nodes[element[k]] = 0.5 * (excess_nodes[element[k - 3]]
                                                          + excess_nodes[element[(k - 2) % 3]])
            for e in on_coupled:
                c = m.cut(e)
                if c is not None:
                    # the points of a cut element, from the corners of their part
                    for g, q in zip(m.points_of(e), c.points):
                        excess_points[g] = sum(lv * excess_nodes[n]
                                               for lv, n in zip(q.local, q.nodes[:3]))
                    continue
                corners = [excess_nodes[n] for n in m.elements[e][:3]]
                g0 = m.points_of(e).start
                for k, ((l1, l2, l3), _w) in enumerate(rule.points):
                    excess_points[g0 + k] = (l1 * corners[0] + l2 * corners[1]
                                             + l3 * corners[2])
        extra = beam_outcome(result.beam_states, result.beam_results) if n_beams else {}
        if n_beams:
            beam_states = list(extra["beam_states"])
        if n_bolts:
            extra.update(bolt_outcome(result.bolt_states, result.bolt_results))
            bolt_states = list(extra["bolt_states"])
        if n_all:
            extra.update(joint_outcome(result.joint_states, result.joint_results))
            joint_states = list(extra["joint_states"])
        if m.infinites:
            infinite_states = [tuple(float(x) for x in st) for st in result.infinite_states]
            extra.update(infinite_states=tuple(infinite_states))
        if n_links:
            extra.update(link_outcome(result.link_states, result.link_results))
            link_states = list(extra["link_states"])
        outcome = StageOutcome(
            [float(u) for u in displacement], list(stresses),
            _reactions(result.reactions, used, n_translations), plastic,
            tuple(sorted(axis & set(used))),
            True, result.history, result.steps, result.tolerance, result.cuts,
            tuple(stage.active), removed, tuple(result.increments),
            tuple(states), tuple(modes), regularized=result.regularized,
            rotation_reactions=_rotation_reactions(result.reactions, turning, n_translations),
            dynamic=dynamic,
            apex_without_dilatancy=mc.apex_without_dilatancy(
                [law_at(m.materials[new_material[m.point_element(g)]], g) for g in points],
                result.stresses, result.states, result.modes),
            repeats=result.repeats,
            **construction, **extra, **water_outcome())
        supports = _support_forces(outcome, base)
        yield outcome


def _support_forces(outcome: StageOutcome, base: int) -> dict[int, float]:
    """The reactions of the end of a stage by dof of the model (spec 028,
    D11): those of the nodes and of the rotations held."""
    out = {2 * n + c: float(r[c]) for n, r in outcome.reactions.items() for c in (0, 1)}
    out.update({base + r: float(x) for r, x in outcome.rotation_reactions.items()})
    return out


def _initial_supports(m: EngineModel, stage, per_element: int) -> dict[int, float]:
    """What held the nodes of the boundaries that absorb, or that have a free
    field, in the initial state (spec 028, D11), for a first stage that is
    dynamic: the out-of-balance of that state (``initial_balance``) there."""
    sides = [(a.element, a.side) for a in stage.dynamic.absorbing]
    sides += [x for f in stage.dynamic.free_fields for x in f.sides]
    if not sides or m.initial_stresses is None:
        return {}
    balance = initial_balance(m, per_element)
    nodes = {n for e, side in sides for n in dn._side_nodes(m, e, side)}
    return {2 * n + c: -float(balance[2 * n + c]) for n in nodes for c in (0, 1)}


def _dynamic_outcome(m: EngineModel, stage, result, recorder, dofs, root, n_model: int,
                     base: int, carried, released, notes):
    """(the dynamic part of the outcome, what the next dynamic stage starts
    from) of a stage solved: on the dofs of the model, a copy as its root."""
    def whole(x, start=None) -> np.ndarray:
        out = np.zeros(n_model) if start is None else np.array(start, dtype=np.float64)
        out[dofs] = x
        for n, r in root.items():
            out[2 * n:2 * n + 2] = out[2 * r:2 * r + 2]
        return out
    velocity = whole(result.velocity)
    acceleration = whole(result.acceleration)
    after = dn.Carried(whole(result.displacement, carried.displacement), velocity, acceleration,
                       tuple(result.column_states), dict(released))
    largest = [tuple(float(x) for x in whole(v)[:base]) for v in recorder.largest]
    d = stage.dynamic
    return dn.DynamicOutcome(
        d.start + d.duration, tuple(float(x) for x in velocity[:base]),
        tuple(float(x) for x in acceleration[:base]), *largest,
        np.asarray(recorder.times), recorder.records(), result.error, result.smallest_step,
        result.largest_step, notes, after), after


def natural_frequencies(m: EngineModel, i: int, n: int, gravity: float = dn.STANDARD_G,
                        lumped: bool = False, variant: interface.Variant = solver.REFERENCE):
    """The ``n`` lowest natural frequencies of stage ``i`` (spec 028, D21;
    dynamics.Modes, its shapes on the translations of the model's nodes): the
    elastic stiffness at the stress of the initial state, the supports of
    the stage, what moves in it held, its springs and its masses, and no
    damping (an absorbing boundary is then a free one)."""
    from .reference import dynamics as dy
    if not 0 <= i < len(m.stages):
        raise ValueError(f"the model has no stage {i}")
    if n < 1:
        raise ValueError("at least one frequency")
    stage = m.stages[i]
    own = stage.dynamic if stage.dynamic is not None else dn.Dynamic(1.0)
    stage = replace(stage, duration=0.0, drained=(),
                    dynamic=replace(own, gravity=gravity, lumped=lumped))
    # the stage alone: the ones before it change the stresses, not this stiffness
    alone = replace(m, stages=m.stages[:i] + (stage,))
    found: list = []

    def probe(model, start, states, beam_start, bolt_start, joint_start, link_start, active,
              local_dof, dofs, constrained) -> None:
        n_model = 2 * len(m.nodes) + m.n_rotations + m.n_bolt_dofs
        rest = dn.Carried(*(np.zeros(n_model) for _ in range(3)))
        all_stresses = (list(m.initial_stresses) if m.initial_stresses is not None
                        else [(0.0, 0.0, 0.0, 0.0)] * m.n_points)
        per = m.n_points // len(m.elements) if m.elements else 0
        width = state_width(model.materials)
        system, _notes = dn.build(alone, i, stage, active, local_dof, len(dofs), model.beams,
                                  all_stresses, [(0.0,) * max(width, 1)] * m.n_points, per,
                                  constrained, {}, rest, dofs)
        k = solver.start_stiffness(model, start, [s[:width] for s in states], variant, beam_start,
                                   bolt_start, joint_start, link_start)
        if system.springs is not None:
            k = k + system.springs
        tie = system.tie(len(dofs))
        out = (set(constrained) | {x.dof for x in system.motions}
               | {a for a, _b in system.ties})
        free = np.array([d for d in range(len(dofs)) if d not in out], dtype=np.int64)
        modes = dy.natural_modes(dy.folded(k, tie), dy.folded(system.mass, tie), free, n,
                                 2 * len(model.nodes))
        shapes = np.zeros((len(modes.frequencies), 2 * len(m.nodes)))
        shape = modes.shapes[:, tie]
        for d, at in local_dof.items():
            if d < 2 * len(m.nodes):
                shapes[:, d] = shape[:, at]
        found.append(dy.Modes(modes.frequencies, shapes, modes.mass_x, modes.mass_y))
    for _ in _stages(alone, variant, None, None, first=i, probe=probe):
        pass
    return found[0]


def _coupled_parts(m: EngineModel, e: int) -> list[tuple[int, ...]]:
    """The nodes of element ``e`` for its excess: its own, or, cut, those of
    each of its parts (spec 036, D4)."""
    c = m.cut(e)
    if c is None:
        return [tuple(m.elements[e])]
    return [tuple(nodes) for nodes, _triangles in c.parts]


def _coupled_cut(m: EngineModel, on_coupled, local, local_p, root) -> tuple:
    """``SystemCoupling.parts`` (spec 036, D4): per coupled element, None or
    its parts with their nodes in the system, the dofs of the excess at
    their corners and their points."""
    out = []
    for e in on_coupled:
        c = m.cut(e)
        if c is None:
            out.append(None)
            continue
        out.append(tuple(
            (tuple(local[n] for n in nodes), tuple(local_p[root.get(n, n)] for n in nodes[:3]),
             tuple((tuple(q.local), q.weight) for q in c.points if tuple(q.nodes) == tuple(nodes)))
            for nodes, _triangles in c.parts))
    return tuple(out)


def _excess_volume(m: EngineModel, on_coupled, points, excess) -> float:
    """int p dV of the excess over the coupled elements (spec 041, D7), by the
    rule of the element (exact for a linear p with straight sides)."""
    return float(sum(points[g].weight * (excess[g] or 0.0)
                     for e in on_coupled for g in m.points_of(e)))


def _stored_by_stage(m: EngineModel, i: int, elements, points, local_p) -> tuple:
    """``SystemCoupling.stored`` (spec 041, D8): per pressure dof, int N_p S
    (p_s,i - p_s,i-1) dV over the coupled ``elements`` that were in the stage
    before, p_s the pressures of the stages at their points. Nothing in the
    first stage (its pressure is that of the initial state), with S = 0 or
    with the same pressures."""
    if i == 0 or not elements:
        return ()
    now, old = m.stages[i].pore_pressures, m.stages[i - 1].pore_pressures
    if now == old:
        return ()
    mats = material_of(m, i)
    rule = m.rule
    out: dict[int, float] = {}
    for e in elements:
        storage = float(m.materials[mats[e]].storage)
        if storage == 0.0:
            continue
        cut = m.cut(e)
        for k, g in enumerate(m.points_of(e)):
            change = (0.0 if now is None or now[g] is None else float(now[g])) - (
                0.0 if old is None or old[g] is None else float(old[g]))
            if change == 0.0:
                continue
            local, nodes = ((rule.points[k][0], m.elements[e]) if cut is None
                            else (cut.points[k].local, cut.points[k].nodes))
            for lv, n in zip(local, nodes[:3]):
                d = local_p[n]
                out[d] = out.get(d, 0.0) + points[g].weight * storage * change * lv
    return tuple(sorted(out.items()))


def _mobility(material, water_unit_weight: float) -> tuple[float, float, float]:
    """k / gamma_w of a material (spec 019, D10): (0, 0, 0) for one with no
    permeability (an undrained one with none: no flow)."""
    k = material.permeability
    if k is None:
        return (0.0, 0.0, 0.0)
    return tuple(float(x) / water_unit_weight for x in k)


def _aliases(m: EngineModel, stage) -> dict[int, int]:
    """node -> its root, for every node that a joint element not installed
    in ``stage`` ties to another (spec 015, D7): the copies are one node,
    the smallest of them. Only the nodes with a root other than themselves."""
    parent: dict[int, int] = {}

    def find(n):
        while parent.get(n, n) != n:
            parent[n] = parent.get(parent[n], parent[n])
            n = parent[n]
        return n
    inst = joints_active(stage, len(m.joints))
    for j, joint in enumerate(m.joints):
        if inst[j]:
            continue
        for a, b in zip(joint.minus, joint.plus):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[max(ra, rb)] = min(ra, rb)
    # the copies an XFEM joint not installed separates (spec 031, D9)
    inst = xfem_active(stage, m.n_xfem_joints)
    for a, b, j in m.xfem_separated:
        if inst[j]:
            continue
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)
    return {n: find(n) for n in parent if find(n) != n}


def _copy_to_aliases(displacement, root: dict[int, int]) -> None:
    """The copies tied in the stage move as their root."""
    for n, r in root.items():
        displacement[2 * n] = displacement[2 * r]
        displacement[2 * n + 1] = displacement[2 * r + 1]


def _joint_links(m: EngineModel, on, root: dict[int, int]) -> list[list[int]]:
    """The nodes joined in the pieces by the joints (spec 015): those of the
    two faces of every joint element in the stage, and every copy with its
    root."""
    out = [sorted(set(j.minus) | set(j.plus)) for j, o in zip(m.joints, on) if o]
    # the stretches of the XFEM joints (spec 031), after the joint elements
    out += [sorted(set(sg.minus) | set(sg.plus))
            for sg, o in zip(m.xfem_segments, on[len(m.joints):]) if o]
    out += [[r, n] for n, r in root.items()]
    return out


def _system_joint(m: EngineModel, j: int, i: int, local_dof) -> jt.SystemJoint:
    """Joint element ``j`` in the system of stage ``i``: the dofs of its two
    faces, its corners, its law, whether its strength acts (D7) and its
    scale (spec 016, D7)."""
    joint = m.joints[j]
    return jt.SystemJoint(
        tuple((local_dof[2 * n], local_dof[2 * n + 1]) for n in joint.minus),
        tuple((local_dof[2 * n], local_dof[2 * n + 1]) for n in joint.plus),
        tuple(m.nodes[joint.minus[0]]), tuple(m.nodes[joint.minus[1]]),
        m.joint_laws[joint.law], i < joint.slip_from, joint.scale, joint_middle(m, joint))


def _geometry_nodes(m: EngineModel, e: int) -> tuple[int, ...]:
    """Nodes that give the geometry of element ``e``: its own, or, cut, those
    of its first point (the copies are where their nodes are)."""
    c = m.cut(e)
    return m.elements[e] if c is None else c.points[0].nodes


def _cut_of(m: EngineModel, active, local) -> tuple:
    """The cut elements among ``active`` for the solver (spec 031, D2): per
    element, None or its points as (local nodes, (L1, L2, L3), weight)."""
    out = []
    for e in active:
        c = m.cut(e)
        out.append(None if c is None else tuple(
            (tuple(local[n] for n in q.nodes), tuple(q.local), q.weight) for q in c.points))
    return tuple(out)


def _system_segment(m: EngineModel, s: int, i: int, local_dof) -> jt.SystemSegment:
    """XFEM stretch ``s`` in the system of stage ``i`` (spec 031, D6, D7):
    the dofs of its two parts, the shape functions of each at its points,
    its ends, its law and whether its strength acts."""
    sg = m.xfem_segments[s]
    shape = solver.SHAPES[m.nodes_per_element]
    return jt.SystemSegment(
        tuple((local_dof[2 * n], local_dof[2 * n + 1]) for n in sg.minus),
        tuple((local_dof[2 * n], local_dof[2 * n + 1]) for n in sg.plus),
        tuple(tuple(shape.shape_functions(*L)) for L in sg.minus_local),
        tuple(tuple(shape.shape_functions(*L)) for L in sg.plus_local),
        tuple(sg.start), tuple(sg.end), m.joint_laws[sg.law], i < sg.slip_from)


def _field_at(m: EngineModel, e: int, nodes, stresses, L) -> list[float] | None:
    """The stress of element ``e`` at the local point L, from the part of it
    that uses ``nodes`` (spec 031, D8; spec 015, D5): an element not cut, its
    field (constant, or linear through its three points); a cut one, the
    mean of the points of that part (three nodes) or the plane through them
    by least squares (six nodes). None when it has no stress."""
    c = m.cut(e)
    rng = m.points_of(e)
    if c is None:
        pts = [stresses[g] for g in rng]
        if not pts or pts[0] is None:
            return None
        if len(pts) == 1:
            return list(pts[0])
        coef = [1.0 - 2.0 * L[(q + 2) % 3] for q in range(3)]
        return [sum(k * p[comp] for k, p in zip(coef, pts)) for comp in range(4)]
    own = [(q.local, stresses[g]) for q, g in zip(c.points, rng) if tuple(q.nodes) == tuple(nodes)]
    own = [(loc, s) for loc, s in own if s is not None]
    if not own:
        return None
    if m.nodes_per_element == 3 or len(own) < 3:
        return [sum(s[comp] for _l, s in own) / len(own) for comp in range(4)]
    a = np.array([[1.0, loc[1], loc[2]] for loc, _s in own])
    out = []
    for comp in range(4):
        b = np.array([s[comp] for _l, s in own])
        coef = np.linalg.lstsq(a, b, rcond=None)[0]
        out.append(float(coef[0] + coef[1] * L[1] + coef[2] * L[2]))
    return out


def segment_initial_states(m: EngineModel, s: int, stresses, active=None
                           ) -> list[tuple[float, ...]]:
    """The state an XFEM stretch enters a stage with (spec 031, D8; spec
    015, D5): at every point, the mean of sigma . n of the parts on its two
    sides there, (sigma_n, tau) in its axes; jumps nought, no mark."""
    sg = m.xfem_segments[s]
    (x0, y0), (x1, y1) = sg.start, sg.end
    length = math.hypot(x1 - x0, y1 - y0)
    sv = ((x1 - x0) / length, (y1 - y0) / length)
    nv = (-sv[1], sv[0])
    out = []
    for k in range(len(sg.minus_local)):
        fields = [f for f in (_field_at(m, sg.minus_element, sg.minus, stresses, sg.minus_local[k]),
                              _field_at(m, sg.plus_element, sg.plus, stresses, sg.plus_local[k]))
                  if f is not None]
        mean = [sum(f[c] for f in fields) / len(fields) if fields else 0.0 for c in range(4)]
        tx = mean[0] * nv[0] + mean[3] * nv[1]
        ty = mean[3] * nv[0] + mean[1] * nv[1]
        out.append((tx * nv[0] + ty * nv[1], tx * sv[0] + ty * sv[1]) + (0.0,) * (jt.STATE - 2))
    return out


def joint_middle(m: EngineModel, joint) -> tuple[float, float] | None:
    """The middle node of a CURVED joint side (spec 016), None for a
    straight one: its middle node at the middle of its corners, to 1e-9 of
    its length (the rule of spec 015)."""
    if len(joint.minus) != 3:
        return None
    (x0, y0), (x1, y1) = m.nodes[joint.minus[0]], m.nodes[joint.minus[1]]
    mid = m.nodes[joint.minus[2]]
    if math.dist(mid, ((x0 + x1) / 2, (y0 + y1) / 2)) <= 1e-9 * math.hypot(x1 - x0, y1 - y0):
        return None
    return tuple(mid)


def initial_balance(m: EngineModel, per_element: int) -> np.ndarray:
    """R0 = f_ext - f_int of the initial state (spec 016, D3), one value per
    translation dof: every element, with its initial stresses and the
    materials of the first stage, its self weight (and its water) and no
    load of the stage. On the nodes of the outer boundary it is what a
    fixed boundary would give back as reaction; inside, nought to rounding
    (the initial state is in equilibrium)."""
    from dataclasses import replace
    first = replace(m.stages[0], active=(True,) * len(m.elements), nodal_loads=(),
                    point_loads=(), edge_loads=(), beam_loads=(), bolt_loads=())
    alone = replace(m, stages=(first,))
    base = 2 * len(m.nodes)
    f_ext = stage_load(alone, 0)[:base]
    if not m.elements:
        return f_ext
    points = model_points(m)
    stresses = (list(m.initial_stresses) if m.initial_stresses is not None
                else [(0.0, 0.0, 0.0, 0.0)] * len(points))
    f_int = np.array(solver.internal_forces(points, stresses, base))
    return f_ext - f_int


def initial_infinite_states(m: EngineModel, balance: np.ndarray) -> list[tuple[float, ...]]:
    """The force each infinite element starts with (spec 016, D3): R0 on
    its dofs, every dof given to the first element that has it."""
    given: set[int] = set()
    out = []
    for f in m.infinites:
        forces = []
        for n in f.nodes:
            for c in (0, 1):
                d = 2 * n + c
                forces.append(float(balance[d]) if d not in given else 0.0)
                given.add(d)
        out.append(tuple(forces))
    return out


#: the share of the size of a load below which its resultant is rounding
UNBOUNDED_SHARE = 1e-6


def _unbounded(load: np.ndarray, balance: np.ndarray, held: set[int]) -> tuple[str, ...]:
    """The directions in which the load of a stage, against the initial
    state, has a resultant that no restraint takes (spec 016, D3): its sum
    in x (or y) less that of R0, above UNBOUNDED_SHARE of their sizes, with
    no dof of that direction held."""
    out = []
    for c, name in ((0, "x"), (1, "y")):
        if any(d % 2 == c for d in held if d < len(load)):
            continue
        net = float(np.sum(load[c::2]) - np.sum(balance[c::2]))
        size = float(np.sum(np.abs(load[c::2])) + np.sum(np.abs(balance[c::2])))
        if abs(net) > UNBOUNDED_SHARE * max(size, 1e-300):
            out.append(name)
    return tuple(out)


def joint_initial_states(m: EngineModel, j: int, stresses, per_element: int, active=None
                         ) -> list[tuple[float, ...]]:
    """The state a joint element enters a stage with (spec 015, D5): at
    every pair, the mean of sigma . n of its two elements there, (sigma_n,
    tau) in its axes; jumps nought, no mark. The field of an element: its
    one stress (three nodes), or the linear one through its three points at
    the middle of its sides (six nodes, plane strain: the point k at the
    middle of side k), sigma(L) = sum_k sigma_k (1 - 2 L_(k+2)); an element
    with no stress (None) gives nought."""
    joint = m.joints[j]
    (x0, y0), (x1, y1) = m.nodes[joint.minus[0]], m.nodes[joint.minus[1]]
    length = math.hypot(x1 - x0, y1 - y0)
    s = ((x1 - x0) / length, (y1 - y0) / length)
    nv = (-s[1], s[0])
    middle = joint_middle(m, joint)
    curved = (jt.curved_axes((x0, y0), (x1, y1), middle) if middle is not None else None)
    out = []
    # the face of a liner (spec 016, D9; model.Joint): with no element, the
    # traction of the other alone; with its element active, the mean; with
    # it not active (the liner facing an excavation), none
    elements = list(joint.elements)
    if joint.liner:
        k_liner = 0 if joint.liner == "minus" else 1
        e_liner = elements[k_liner]
        if e_liner is not None and active is not None and not active[e_liner]:
            return [(0.0,) * jt.STATE for _k in joint.minus]
    share = 0.5 if all(e is not None for e in elements) else 1.0
    for k in range(len(joint.minus)):
        mean = [0.0, 0.0, 0.0]                      # xx, yy, xy
        for face, e in zip((joint.minus, joint.plus), elements):
            if e is None:
                continue
            pts = [stresses[g] for g in m.points_of(e)]
            if not pts or pts[0] is None:
                continue
            where = m.elements[e].index(face[k])
            if m.cut(e) is not None:
                # an element an XFEM joint cuts (spec 031): the mean of its points
                field = [sum(p[c] for p in pts) / len(pts) for c in range(4)]
            elif per_element == 1:
                field = pts[0]
            else:
                area = [0.0, 0.0, 0.0]
                if where < 3:
                    area[where] = 1.0
                else:
                    area[where - 3] = area[(where - 2) % 3] = 0.5
                coef = [1.0 - 2.0 * area[(q + 2) % 3] for q in range(3)]
                field = [sum(c * p[comp] for c, p in zip(coef, pts)) for comp in range(4)]
            mean[0] += share * field[0]
            mean[1] += share * field[1]
            mean[2] += share * field[3]
        sk, nk = (s, nv) if curved is None else curved[k][:2]
        tx = mean[0] * nk[0] + mean[2] * nk[1]
        ty = mean[2] * nk[0] + mean[1] * nk[1]
        out.append((tx * nk[0] + ty * nk[1], tx * sk[0] + ty * sk[1]) + (0.0,) * (jt.STATE - 2))
    return out


def _tied_row(m: EngineModel, e: int, xy, direction, local_dof) -> tuple:
    """The row of the displacement along ``direction`` of the point ``xy``
    tied in element ``e`` (spec 014, D2): e . N_a(L_p) u_a, the shape
    functions of the whole element at the point's area coordinates (the
    numbers a point force there is shared with, Zienkiewicz and Taylor
    2000, Eq. 2.10)."""
    shape = solver.SHAPES[m.nodes_per_element]
    nodes = m.elements[e]
    lc = loads.local_coordinates(shape, [m.nodes[n] for n in nodes], xy[0], xy[1])
    row = []
    for n, value in zip(nodes, shape.shape_functions(*lc)):
        row.append((local_dof[2 * n], value * direction[0]))
        row.append((local_dof[2 * n + 1], value * direction[1]))
    return tuple(row)


def _bolt_frozen(m: EngineModel, j: int, entering: bool) -> list[bool]:
    """Which bars of bolt ``j`` are a constant force in the stage (D5): its
    tensioned bars in the stage it is installed in, with that mode and a
    pretension."""
    b = m.bolts[j]
    s = m.bolt_sections[b.section]
    on = entering and s.constant_force and s.pretension > 0.0
    return [on and t for t in b.tensioned]


def bolt_initial_states(m: EngineModel, j: int) -> list[tuple[float, ...]]:
    """The state its bars enter with (D5): N = T0 on the tensioned ones."""
    b = m.bolts[j]
    t0 = m.bolt_sections[b.section].pretension
    return [((t0 if t else 0.0),) + (0.0,) * (bt.STATE - 1) for t in b.tensioned]


def _system_bars(m: EngineModel, j: int, hosts, local_dof, bolt_base: int,
                 frozen: list[bool]) -> list[bt.SystemBar]:
    """The bars of bolt ``j`` in the system of a stage, with the rows of its
    points and of the rock at the Gauss points of its interfaces."""
    b = m.bolts[j]
    e = b.direction
    section = m.bolt_sections[b.section]
    rows = []
    for k, d in enumerate(b.dofs):
        if d is not None:
            rows.append(((local_dof[bolt_base + d], 1.0),))
        else:
            rows.append(_tied_row(m, hosts[0][k], b.points[k], e, local_dof))
    out = []
    for k in range(len(b.points) - 1):
        p0, p1 = b.points[k], b.points[k + 1]
        bond = ()
        if hosts[1][k] is not None:
            bond = tuple(_tied_row(m, hosts[1][k],
                                   (p0[0] + 0.5 * (xi + 1.0) * (p1[0] - p0[0]),
                                    p0[1] + 0.5 * (xi + 1.0) * (p1[1] - p0[1])), e, local_dof)
                         for xi, _w in bt.GAUSS_3)
        out.append(bt.SystemBar(rows[k], rows[k + 1], float(np.hypot(p1[0] - p0[0], p1[1] - p0[1])),
                                section, bond, frozen[k]))
    return out


def _bolt_forces(m: EngineModel, j: int, hosts, results, frozen, displacement,
                 bolt_displacement) -> BoltForces:
    """The forces of bolt ``j`` at the end of a stage (D13)."""
    b = m.bolts[j]
    e = b.direction
    head = b.points[0]
    s = [float((p[0] - head[0]) * e[0] + (p[1] - head[1]) * e[1]) for p in b.points]
    identity = {d: d for d in range(len(displacement))}
    points = []
    for k, d in enumerate(b.dofs):
        if d is not None:
            u = float(bolt_displacement[d])
        else:
            row = _tied_row(m, hosts[0][k], b.points[k], e, identity)
            u = float(sum(c * displacement[dof] for dof, c in row))
        points.append((s[k], u))
    bars, interface = [], []
    for k, r in enumerate(results):
        bars.append((s[k], s[k + 1], float(r.n), bool(r.yielded), bool(r.marked), bool(frozen[k])))
        for (xi, _w), tau, delta, slipping in zip(bt.GAUSS_3, r.tau, r.delta, r.slipping):
            interface.append((s[k] + 0.5 * (xi + 1.0) * (s[k + 1] - s[k]), float(tau),
                              float(delta), bool(slipping)))
    return BoltForces(tuple(bars), tuple(interface), tuple(points))


def _rotation_reactions(reactions, turning, n_translations) -> dict:
    """rotation -> its moment of support, of the reactions of the stage's
    system (spec 013)."""
    return {turning[d - n_translations]: float(v) for d, v in reactions.items()
            if n_translations <= d < n_translations + len(turning)}


def _ends_of_beams(m: EngineModel, i: int, on, start, was, asked, results) -> dict:
    """{beam: its (N, V, M, N, V, M)} of the beams ``asked`` that are in
    stage ``i`` (spec 042, D21), from the results of a step; with None, at
    the start of the stage: from the states they bring, with the loads they
    had then."""
    out = {}
    for k, j in enumerate(on):
        if j not in asked:
            continue
        if results is not None:
            out[j] = _beam_forces(m, i, j, results[k]).ends
        elif was is not None and len(was) and was[j]:
            section = m.sections[m.beams[j].section]
            out[j] = _beam_forces(m, i - 1, j, [bm.update(section, s, 0.0, 0.0, 0.0)
                                                for s in start[k]]).ends
        else:
            out[j] = (0.0,) * 6
    return out


def _beam_forces(m: EngineModel, i: int, j: int, results) -> BeamForces:
    """The forces of beam ``j`` at the end of stage ``i`` from the results
    of its points (spec 013, D13): at its ends, by the equilibrium of the
    element, S = f_int - its own load (beam.end_forces)."""
    b = m.beams[j]
    section = m.sections[b.section]
    xy = [m.nodes[n] for n in b.nodes]
    pts = bm.points(xy, section.formulation)
    f = bm.internal_forces(pts, [(r.n, r.m, r.q) for r in results])
    own = beam_own_load(m, i, j)
    ends = bm.end_forces(xy, [a - c for a, c in zip(f, own)])
    return BeamForces(tuple(float(v) for v in ends),
                      tuple((p.s, r.n, r.m, r.q, r.yielded) for p, r in zip(pts, results)),
                      tuple(r.parts for r in results))
