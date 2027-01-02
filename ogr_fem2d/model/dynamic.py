# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The dynamic analysis of the model (spec 028, part C): the rules of
``Model.dynamics``, its translation to the dynamic stages of the engine
(``stage_dynamic``), the reading of a record (``read_record``), and what is
said with the result (``dynamic_values`` in translate.py; ``wave_check``, the
size of the elements against the waves, D24).

What each thing of the model becomes:

* a stage with ``dynamic`` lasts from the time of the dynamic stage before
  (0 for the first) to its own; its steps, the whole number that makes each
  no longer than the step of the settings (D7);
* a dynamic load, on its span or at its vertex, acts in the dynamic stages
  where it is active: a force (kN/m, at a vertex) or a traction (kPa, along a
  span: x, y and, normal to it, positive into the ground, D6 of spec 004);
  a motion imposed (displacement, velocity or acceleration: m, m/s, m/s²),
  which takes the place of the restraint of its component there; or a wave
  (its velocity or its acceleration) that comes in through an absorbing
  boundary, given by its outcrop or by the wave that goes up (D14);
* a dynamic boundary, the same: absorbing (with the ground behind it, or a
  medium of its own), free field, tied (the nodes of two vertical laterals,
  paired by their elevation), or a spring, a damper and a mass at a vertex.
  The first three take the place of the restraints of their span in the
  dynamic stages; the restraints of the stage before leave their reactions
  (D11);
* the ground has the mass of its unit weight, whether or not its weight acts
  (D6).

Units: those of the model's file, m, kN, kPa, s.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math

import numpy as np

from ..engine import dynamic as dn
from ..engine import model as em
from ..engine.model import Problem
from ..engine.reference import dynamics as dy
from . import conventions
from . import model as md

#: the unit of a record -> what turns it into m and s (D17): the one place where it is done
RECORD_UNITS = {
    "acceleration": {"m/s2": 1.0, "cm/s2": 0.01, "g": 9.80665},
    "velocity": {"m/s": 1.0, "cm/s": 0.01},
    "displacement": {"m": 1.0, "cm": 0.01, "mm": 0.001},
}


def has_dynamics(m: md.Model) -> bool:
    return any(s.dynamic for s in m.stages)


def rayleigh(d: md.Dynamics) -> tuple[float, float]:
    """(alpha, beta) of the settings (D8)."""
    if d.damping == md.DAMPING_FREQUENCIES:
        return dy.rayleigh(d.f1, d.f2, d.ratio)
    return float(d.alpha), float(d.beta_k)


# ------------------------------------------------------------------- the rules
def load_name(m: md.Model, k: int) -> str:
    x = m.dynamics.loads[k]
    return f"dynamic load {k}" + (f" ({x.name})" if x.name else "")


def boundary_name(m: md.Model, k: int) -> str:
    x = m.dynamics.boundaries[k]
    return f"dynamic boundary {k}" + (f" ({x.name})" if x.name else "")


def problems(m: md.Model) -> list[tuple[str, str]]:
    """(where, why) of every problem of the dynamics. What is defined is
    checked always; what only a dynamic stage needs, when there is one."""
    out: list[tuple[str, str]] = []
    d = m.dynamics

    def add(where: str, why: str) -> None:
        out.append((where, why))
    finite = md._finite
    n = len(m.stages)
    for why in dy.Scheme(d.beta, d.gamma).problems() if finite(d.beta, d.gamma) else (
            "beta and gamma are two finite numbers",):
        add("dynamic settings", why)
    if d.time_step is not None and not (finite(d.time_step) and d.time_step > 0.0):
        add("dynamic settings", f"the step of time {d.time_step!r} is not > 0 s")
    if d.damping not in md.DAMPINGS:
        add("dynamic settings", f"damping {d.damping!r} is not one of {md.DAMPINGS}")
    if not (finite(d.alpha, d.beta_k) and d.alpha >= 0.0 and d.beta_k >= 0.0):
        add("dynamic settings", "alpha and beta of Rayleigh are not negative")
    if not (finite(d.f1, d.f2, d.ratio) and 0.0 < d.f1 < d.f2 and 0.0 <= d.ratio < 1.0):
        add("dynamic settings", "the two frequencies need 0 < f1 < f2 (Hz) and a damping ratio "
                                "from 0 to below 1")
    if not (finite(d.gravity) and d.gravity > 0.0):
        add("dynamic settings", "the gravity that turns weight into mass is > 0 m/s2")
    if not finite(d.vx0, d.vy0):
        add("dynamic settings", "the initial velocity is two finite numbers (m/s)")
    ids: set[str] = set()
    for k, f in enumerate(d.functions):
        where = f"time function {f.id!r}" + (f" ({f.name})" if f.name else "")
        if not isinstance(f.id, str) or not f.id:
            add(f"time function {k}", "needs an id (a non-empty string)")
        elif f.id in ids:
            add(where, "the id is repeated")
        ids.add(f.id)
        for why in f.engine().problems():
            add(where, why)
    for k, x in enumerate(d.loads):
        _load_problems(m, x, load_name(m, k), ids, n, add)
    for k, b in enumerate(d.boundaries):
        _boundary_problems(m, b, boundary_name(m, k), n, add)
    for k, p in enumerate(d.points):
        if not md._point(p.point):
            add(f"history point {k}", f"{p.point!r} is not two finite numbers")
    _stage_problems(m, add)
    return out


def _place(m: md.Model, x, where: str, n: int, add) -> None:
    """On one span or at one vertex that the model has, with its stages."""
    if (x.span is None) == (x.vertex is None):
        add(where, "goes on a span or at a vertex, one of the two")
    elif x.span is not None:
        b = m.boundary(x.span.boundary)
        if b is None or md.span_indices(b, x.span) is None:
            add(where, "its span is not a stretch of a boundary of the model")
    elif x.vertex not in md._vertices(m):
        add(where, f"{x.vertex!r} is not a vertex of the model")
    if not md._per_stage(x.active, n, lambda v: isinstance(v, bool)):
        add(where, f"needs one active flag per stage ({n})")


def _load_problems(m, x, where: str, ids: set, n: int, add) -> None:
    if x.kind not in md.DYNAMIC_LOADS:
        add(where, f"kind {x.kind!r} is not one of {md.DYNAMIC_LOADS}")
        return
    _place(m, x, where, n, add)
    if x.function not in ids:
        add(where, f"its time function {x.function!r} does not exist")
    values = [v for v in (x.x, x.y) if v is not None]
    if not md._finite(*values, x.normal):
        add(where, "its components are finite numbers")
        return
    if x.kind == md.DYN_FORCE and x.vertex is None:
        add(where, "a force goes at a vertex")
    if x.kind == md.DYN_TRACTION and x.span is None:
        add(where, "a traction goes on a span")
    if x.kind in md.DYNAMIC_WAVES and x.span is None:
        add(where, "a wave comes in through a span")
    if x.kind != md.DYN_TRACTION and x.normal:
        add(where, "only a traction has a component normal to its span; the others go by x and y")
    if not values and not x.normal or (x.kind not in md.DYNAMIC_MOTIONS
                                       and not any(values) and not x.normal):
        add(where, "does nothing: it has no component (rule 7)")
    if m.analysis == md.AXISYMMETRIC and x.vertex is not None and x.vertex[0] == 0.0 and x.x:
        add(where, "a radial force or motion on the axis: u_r = 0 there by symmetry")


def _boundary_problems(m, b, where: str, n: int, add) -> None:
    if b.kind not in md.DYNAMIC_BOUNDARIES:
        add(where, f"kind {b.kind!r} is not one of {md.DYNAMIC_BOUNDARIES}")
        return
    _place(m, b, where, n, add)
    if (b.kind == md.DYN_NODE) != (b.vertex is not None):
        add(where, "springs, dampers and masses go at a vertex; the other dynamic boundaries, on "
                   "a span")
    numbers = (b.kx, b.ky, b.cx, b.cy, b.mass)
    if not md._finite(*numbers) or min(numbers) < 0.0:
        add(where, "the springs, the dampers and the mass are not negative")
    elif b.kind == md.DYN_NODE and not any(numbers):
        add(where, "does nothing: no spring, no damper and no mass (rule 7)")
    elif b.kind != md.DYN_NODE and any(numbers):
        add(where, "has springs, dampers or a mass, which only go at a vertex (rule 7)")
    medium = (b.medium_cl, b.medium_ct, b.medium_weight)
    given = [v is not None for v in medium]
    if any(given) and b.kind != md.DYN_ABSORBING:
        add(where, "only an absorbing boundary has a medium behind it (rule 7)")
    elif any(given) and not (all(given) and md._finite(*medium) and min(medium) > 0.0
                             and b.medium_cl > b.medium_ct):
        add(where, "the medium behind it needs its three numbers, all > 0: the velocities of the "
                   "P and S waves (m/s, the first the larger) and its unit weight (kN/m3)")
    if m.analysis == md.AXISYMMETRIC and b.kind in (md.DYN_FREE_FIELD, md.DYN_TIED):
        add(where, "in axisymmetry there is no lateral with the same ground beyond it")


def _stage_problems(m: md.Model, add) -> None:
    before, began = 0.0, False
    for k, s in enumerate(m.stages):
        where = f"stage {k} ({s.name or s.id})"
        if not isinstance(s.dynamic, bool):
            add(where, "dynamic is true or false")
            continue
        if not s.dynamic:
            if began:
                add(where, "a static stage after a dynamic one: what moves has no equilibrium to "
                           "start from (spec 028, D18)")
            continue
        began = True
        if s.time is None or not (md._finite(s.time) and s.time > before):
            add(where, f"a dynamic stage needs the time of its end after that of the dynamic stage "
                       f"before ({before:g} s); it has {s.time!r}")
        else:
            before = float(s.time)
        if s.consolidation:
            add(where, "is a consolidation and a dynamic stage: one or the other (spec 028, D19)")
    if not began:
        return
    d = m.dynamics
    if d.time_step is None:
        add("dynamic settings", "a dynamic stage needs the step of time: there is no default, it "
                                "changes the result (spec 028, D7)")
    if m.flow.transient or any(s.consolidation for s in m.stages) or any(
            x.drainage == md.UNDRAINED for x in m.materials if x.id in md.used_materials(m)):
        add("model", "a dynamic stage does not go with a consolidation, an undrained material or a "
                     "transient flow (spec 028, D19)")
    if m.default_restraint == md.INFINITE or any(c.kind == md.INFINITE for c in m.conditions):
        add("model", "a dynamic stage does not go with an infinite boundary, which is static: an "
                     "absorbing one lets the waves out (spec 028, D19)")
    if m.ssr.active:
        from . import translate
        at = translate.ssr_stage(m)
        if any(s.dynamic for s in m.stages[:at + 1]):
            add("ssr", "the strength reduction is static: its stage goes before the dynamic ones "
                       "(spec 028, D19)")
    for x in m.materials:
        if x.id in md.used_materials(m) and not (x.unit_weight and x.unit_weight > 0.0):
            add(f"material {x.id!r}", "needs a unit weight: its mass in a dynamic stage (spec 028, "
                                      "D6)")


# --------------------------------------------------------------- the translation
def stage_times(m: md.Model) -> tuple[tuple[float, float] | None, ...]:
    """(start, duration) of every dynamic stage, None of the others."""
    out, before = [], 0.0
    for s in m.stages:
        if not s.dynamic:
            out.append(None)
            continue
        out.append((before, float(s.time) - before))
        before = float(s.time)
    return tuple(out)


def steps_of(duration: float, step: float) -> int:
    """The steps of a stage: the fewest, all alike, none longer than
    ``step`` (D7)."""
    return max(1, math.ceil(duration / step - 1e-9))


def replaced_segments(ctx, k: int) -> set[int]:
    """The segments whose restraints the dynamic boundaries of stage ``k``
    take the place of (none in a static stage)."""
    m = ctx.model
    if not m.stages[k].dynamic:
        return set()
    return {s for b in m.dynamics.boundaries
            if b.active[k] and b.span is not None for s in ctx.segments_of_span(b.span)}


def moved_components(ctx, k: int) -> set[tuple[int, int]]:
    """(node, component) that a dynamic load moves in stage ``k``."""
    m = ctx.model
    out: set[tuple[int, int]] = set()
    if not m.stages[k].dynamic:
        return out
    for x in m.dynamics.loads:
        if x.kind in md.DYNAMIC_MOTIONS and x.active[k]:
            for c, v in ((0, x.x), (1, x.y)):
                if v is not None:
                    out.update((n, c) for n in _nodes(ctx, x))
    return out


def _nodes(ctx, x) -> list[int]:
    from . import conditions
    if x.vertex is not None:
        return ctx.nodes_of(x.vertex)
    return list(dict.fromkeys(n for s in ctx.segments_of_span(x.span)
                              for n in conditions.segment_nodes(ctx, s)))


def _sides(ctx, span, active, where: str, found: list) -> list[tuple[int, int]]:
    """(element, side) of the outside of the active ground along a span."""
    out = []
    for s in ctx.segments_of_span(span):
        for sides in ctx.mesh_boundary[s].sides:
            on = [(e, side) for e, side in sides if active[e]]
            if len(on) != 1:
                found.append(Problem("dynamic", where,
                                     f"a side of its span has {len(on)} active elements: it goes on "
                                     "the outside of the active ground"))
                return out
            out.append(on[0])
    return out


def _outward(ctx, e: int, side: int) -> tuple[float, float]:
    """The outward normal of a side, of its chord."""
    from ..engine.reference import loads
    element = ctx.mesh.elements[e]
    ends = loads.side_nodes(len(element), side)
    (x0, y0), (x1, y1) = (ctx.mesh.nodes[element[ends[0]]], ctx.mesh.nodes[element[ends[-1]]])
    size = math.hypot(x1 - x0, y1 - y0)
    return (y1 - y0) / size, -(x1 - x0) / size


def tied_pairs(ctx, k: int) -> tuple[tuple[int, int], ...]:
    """The nodes of the two tied laterals of stage ``k``, paired by their
    elevation (D16). ModelError when they are not two vertical lines with
    their nodes at the same ones."""
    m = ctx.model
    nodes: set[int] = set()
    for b in m.dynamics.boundaries:
        if b.kind == md.DYN_TIED and b.active[k]:
            nodes.update(_nodes(ctx, b))
    if not nodes:
        return ()
    xy = ctx.mesh.nodes
    size = max(max(abs(x), abs(y)) for x, y in xy) or 1.0
    tol = 1e-9 * size
    xs = sorted({round(xy[n][0] / tol) * tol for n in nodes})
    where = f"stage {m.stages[k].id!r}, tied boundary"

    def fail(why: str):
        raise md.ModelError([Problem("dynamic", where, why + " (spec 028, D16)")])
    if len(xs) != 2 or any(n in ctx.mesh.copies for n in nodes):
        fail(f"its nodes are on {len(xs)} vertical lines: it ties two laterals, vertical, that no "
             "joint reaches" if len(xs) != 2 else "a joint reaches it: its nodes are two")
    left, right = (sorted((n for n in nodes if abs(xy[n][0] - x) <= tol), key=lambda n: xy[n][1])
                   for x in xs)
    for a, b in zip(left, right):
        if abs(xy[a][1] - xy[b][1]) > tol:
            fail(f"the nodes of its two laterals are not at the same elevations: {xy[a][1]:g} on "
                 f"one and {xy[b][1]:g} on the other; give the two the same divisions and mesh "
                 "again")
    if len(left) != len(right):
        fail(f"one lateral has {len(left)} nodes and the other {len(right)}: give the two the same "
             "divisions and mesh again")
    return tuple(zip(left, right))


def _element_at(ctx, active, x: float, y: float) -> int | None:
    from ..engine.reference import loads
    nodes = np.asarray(ctx.mesh.nodes)
    conn = np.asarray(ctx.mesh.elements, dtype=np.int64)
    box = nodes[conn]
    tol = 1e-9 * max(1.0, float(np.abs(nodes).max()))
    near = ((box[..., 0].min(axis=1) <= x + tol) & (box[..., 0].max(axis=1) >= x - tol)
            & (box[..., 1].min(axis=1) <= y + tol) & (box[..., 1].max(axis=1) >= y - tol)
            & np.asarray(active, dtype=bool))
    shape = dy.SHAPES[conn.shape[1]]
    for e in np.flatnonzero(near):
        try:
            loads.local_coordinates(shape, [ctx.mesh.nodes[n] for n in ctx.mesh.elements[e]], x, y)
        except ValueError:
            continue
        return int(e)
    return None


def _beams_at(ctx, lined, k: int, x: float, y: float) -> tuple[tuple[int, float], ...]:
    """The beams of stage ``k`` the point is on, and where (spec 042, D21):
    of the first liner there, one, or two at the node between them."""
    if lined is None or not lined.beams:
        return ()
    xy = ctx.mesh.nodes
    tol = 1e-6 * max(1.0, max(max(abs(a), abs(b)) for a, b in xy))
    out, owner = [], None
    for j, b in enumerate(lined.beams):
        if not lined.beams_active[k][j] or owner not in (None, lined.beam_liner[j]):
            continue
        (x0, y0), (x1, y1) = xy[b.nodes[0]], xy[b.nodes[-1]]
        dx, dy_ = x1 - x0, y1 - y0
        size = math.hypot(dx, dy_)
        s = ((x - x0) * dx + (y - y0) * dy_) / size
        if abs((x - x0) * dy_ - (y - y0) * dx) / size <= tol and -tol <= s <= size + tol:
            out.append((j, min(max(s / size, 0.0), 1.0)))
            owner = lined.beam_liner[j]
    return tuple(out)


def stage_dynamic(ctx, k: int, active, lined=None) -> tuple[dn.Dynamic, tuple, int] | None:
    """(the dynamics of stage ``k``, the nodes tied, its steps), or None when
    it is static; ModelError with every problem. ``lined``, the liners of the
    engine (``liners.EngineLiners``): a history point on one keeps its N, V
    and M too."""
    m = ctx.model
    times = stage_times(m)[k]
    if times is None:
        return None
    d = m.dynamics
    start, duration = times
    functions = {f.id: f.engine() for f in d.functions}
    found: list[Problem] = []
    forces, side_forces, motions, inputs = [], [], {}, []
    absorbing, node_elements, free = [], [], []
    covered: dict[tuple[int, int], str] = {}
    for i, b in enumerate(d.boundaries):
        if not b.active[k]:
            continue
        where = f"stage {m.stages[k].id!r}, {boundary_name(m, i)}"
        if b.kind == md.DYN_NODE:
            # at a node a joint splits, on its first copy: the load has one place
            node_elements.append(dn.NodeElement(ctx.node_of(b.vertex), (b.kx, b.ky),
                                                (b.cx, b.cy), b.mass))
            continue
        if b.kind == md.DYN_TIED:
            continue
        sides = _sides(ctx, b.span, active, where, found)
        for key in sides:
            if key in covered:
                found.append(Problem("dynamic", where, f"shares a side with {covered[key]}"))
            covered[key] = boundary_name(m, i)
        if b.kind == md.DYN_FREE_FIELD:
            nodes = {n for e, side in sides for n in em._loads.side_nodes(
                len(ctx.mesh.elements[e]), side) for n in (ctx.mesh.elements[e][n],)}
            split = set(ctx.mesh.copies) | {c for v in ctx.mesh.copies.values() for c in v}
            if nodes & split:
                found.append(Problem("dynamic", where, "a joint reaches it: the free field has no "
                                                       "joint to go on with (spec 028, D15)"))
            free.append(dn.FreeField(tuple(sides)))
        else:
            medium = (None if b.medium_cl is None
                      else (b.medium_cl, b.medium_ct, b.medium_weight))
            absorbing += [dn.AbsorbingSide(e, side, medium) for e, side in sides]
    absorbs = {(a.element, a.side) for a in absorbing}
    for i, x in enumerate(d.loads):
        if not x.active[k]:
            continue
        where = f"stage {m.stages[k].id!r}, {load_name(m, i)}"
        f = functions[x.function]
        if x.kind == md.DYN_FORCE:
            n = ctx.node_of(x.vertex)
            forces.append(dn.NodeForce(n, float(x.x or 0.0), float(x.y or 0.0), f))
        elif x.kind == md.DYN_TRACTION:
            for e, side in _sides(ctx, x.span, active, where, found):
                t = (float(x.x or 0.0), float(x.y or 0.0))
                if any(t):
                    side_forces.append(dn.SideForce(e, side, t, t, f))
                if x.normal:
                    p = (conventions.engine_normal(float(x.normal)), 0.0)
                    side_forces.append(dn.SideForce(e, side, p, p, f, normal=True))
        elif x.kind in md.DYNAMIC_WAVES:
            drives = dy.VELOCITY if x.kind == md.DYN_WAVE_VELOCITY else dy.ACCELERATION
            for e, side in _sides(ctx, x.span, active, where, found):
                if (e, side) not in absorbs:
                    found.append(Problem("dynamic", where, "comes in through a side that is not an "
                                                           "absorbing boundary (spec 028, D14)"))
                    break
                inputs.append(dn.WaveInput(e, side, (float(x.x or 0.0), float(x.y or 0.0)), drives,
                                           f, x.outcrop))
        else:
            for c, v in ((0, x.x), (1, x.y)):
                if v is None:
                    continue
                for n in _nodes(ctx, x):
                    motion = dn.NodeMotion(n, c, x.kind, f, float(v))
                    other = motions.get((n, c))
                    if other is not None and other[0] != motion:
                        found.append(Problem("dynamic", where, f"moves u{'xy'[c]} of the node at "
                                                               f"{ctx.mesh.nodes[n]} as "
                                                               f"{other[1]} does, another way"))
                    motions[(n, c)] = (motion, load_name(m, i))
    records = []
    for i, p in enumerate(d.points):
        e = _element_at(ctx, active, *p.point)
        if e is None:
            found.append(Problem("dynamic", f"stage {m.stages[k].id!r}, history point {i}"
                                 + (f" ({p.name})" if p.name else ""),
                                 f"{p.point} is not in the active ground"))
            continue
        at = float(p.point[0]), float(p.point[1])
        records.append(dn.Record(e, *at, _beams_at(ctx, lined, k, *at)))
    if found:
        raise md.ModelError(found)
    alpha, beta = rayleigh(d)
    out = dn.Dynamic(
        duration, start, dy.Scheme(d.beta, d.gamma), alpha, beta, d.lumped, d.gravity,
        tuple(forces), tuple(side_forces), tuple(x for x, _w in motions.values()),
        tuple(absorbing), tuple(inputs), tuple(node_elements), tuple(_chains(ctx, free)),
        (d.vx0, d.vy0), tuple(records))
    return out, tied_pairs(ctx, k), steps_of(duration, d.time_step)


def _chains(ctx, free) -> list[dn.FreeField]:
    """The sides of the free fields, one column per vertical line: two spans
    of one lateral are one column, and a span of two laterals, two."""
    by_x: dict[float, list] = {}
    size = max(max(abs(x), abs(y)) for x, y in ctx.mesh.nodes) or 1.0
    for f in free:
        for e, side in f.sides:
            n = ctx.mesh.elements[e][em._loads.side_nodes(len(ctx.mesh.elements[e]), side)[0]]
            by_x.setdefault(round(ctx.mesh.nodes[n][0] / (1e-9 * size)), []).append((e, side))
    return [dn.FreeField(tuple(v)) for _x, v in sorted(by_x.items())]


# ------------------------------------------------------------- the size of the mesh
def wave_check(m: md.Model) -> dict | None:
    """The elements against the waves (D24): of the highest frequency of the
    harmonic functions in use, how long the shortest shear wave is in each
    material and how many elements go in it, the fewest of any element; and
    how many steps go in its period. None without a harmonic function, a
    mesh or a step. No limit is given: the rule of the source (Kuhlemeyer
    and Lysmer 1973) has not been read."""
    d = m.dynamics
    used = {x.function for x in d.loads if any(x.active)}
    fs = [f.frequency for f in d.functions if f.kind == dy.HARMONIC and f.id in used]
    if not fs or m.mesh is None or not d.time_step:
        return None
    f = max(fs)
    nodes = np.asarray(m.mesh.nodes)
    conn = np.asarray(m.mesh.elements, dtype=np.int64)
    corners = 3 if conn.shape[1] in (3, 6) else 4
    xy = nodes[conn[:, :corners]]
    size = np.sqrt(((xy - np.roll(xy, -1, axis=1)) ** 2).sum(axis=2)).max(axis=1)
    regions = np.asarray(m.mesh.element_region, dtype=np.int64)
    rows = []
    from . import regions as rg
    owners = [m.assignments[r.assignment].material for r in rg.build(m).regions]
    for x in m.materials:
        mine = [r for r, owner in enumerate(owners) if owner == x.id]
        at = np.isin(regions, mine)
        if not at.any() or not (x.E and x.nu is not None and x.unit_weight):
            continue
        _cl, ct = dy.velocities(x.E, x.nu, x.unit_weight / d.gravity)
        rows.append({"material": x.id, "velocity": ct, "length": ct / f,
                     "elements": float(ct / f / size[at].max())})
    return {"frequency": f, "steps": 1.0 / (f * d.time_step), "materials": rows,
            "fewest": min((r["elements"] for r in rows), default=None)}


# -------------------------------------------------------------------- the records
def read_record(text: str, quantity: str, unit: str, dt: float | None = None
                ) -> tuple[tuple[tuple[float, float], ...], list[str]]:
    """The points (t, value) in m and s of a record in plain text, and what
    there is to say of it (D17): pairs of time and value, or one value per
    line every ``dt`` seconds (the two layouts of the core's reader, which
    reads the second one and the ones with a constant interval); what is not
    a number is skipped. ValueError when it is not a record."""
    from .report_messages import say
    if quantity not in RECORD_UNITS:
        raise ValueError(f"quantity {quantity!r} is not one of {tuple(RECORD_UNITS)}")
    if unit not in RECORD_UNITS[quantity]:
        raise ValueError(f"unit {unit!r} is not one of {tuple(RECORD_UNITS[quantity])}")
    factor = RECORD_UNITS[quantity][unit]
    rows = []
    for raw in text.splitlines():
        line = raw.strip().replace(",", " ").replace(";", " ").replace("\t", " ")
        if not line or line[0] in "#%":
            continue
        try:
            rows.append([float(p) for p in line.split()])
        except ValueError:
            continue
    rows = [r for r in rows if r and all(math.isfinite(v) for v in r)]
    if not rows:
        raise ValueError("the text has no numbers")
    notes = []
    if len(rows[0]) >= 2:
        pairs = [(r[0], r[1]) for r in rows if len(r) >= 2]
        if len(pairs) < 2:
            raise ValueError("a record needs at least two values")
        if any(b[0] <= a[0] for a, b in zip(pairs, pairs[1:])):
            raise ValueError("the times of the record do not increase")
        gaps = [b[0] - a[0] for a, b in zip(pairs, pairs[1:])]
        if max(gaps) - min(gaps) > 1e-6 * max(gaps):
            notes.append(say("fem.record.uneven", least=f"{min(gaps):g}", most=f"{max(gaps):g}"))
        if pairs[0][0] != 0.0:
            notes.append(say("fem.record.shifted", start=f"{pairs[0][0]:g}"))
            t0 = pairs[0][0]
            pairs = [(t - t0, v) for t, v in pairs]
    else:
        if dt is None or not (math.isfinite(dt) and dt > 0.0):
            raise ValueError("one value per line: the interval between them (s) is needed")
        pairs = [(k * dt, r[0]) for k, r in enumerate(rows)]
        if len(pairs) < 2:
            raise ValueError("a record needs at least two values")
    points = tuple((float(t), float(v) * factor) for t, v in pairs)
    if points[0][1] != 0.0:
        notes.append(say("fem.record.start", value=f"{points[0][1]:.4g}"))
    if quantity == "acceleration":
        f = dy.TimeFunction(points=points)
        peak = max(abs(f.integral(t)) for t, _v in points)
        end = f.integral(points[-1][0])
        if peak > 0.0 and abs(end) > 1e-3 * peak:
            notes.append(say("fem.record.drift", value=f"{end:.4g}", peak=f"{peak:.4g}"))
    return points, notes


# ------------------------------------------------------------- the natural frequencies
def natural_frequencies(m: md.Model, stage_id: str, n: int):
    """The ``n`` first natural frequencies of a stage (D21;
    engine.reference.dynamics.Modes), with the gravity and the kind of mass
    of the settings."""
    from ..engine import analysis
    from ..engine.compiled import RUST
    from . import translate
    k = m.stage_index(stage_id)
    engine = translate.to_engine(m)
    return analysis.natural_frequencies(engine, k, n, m.dynamics.gravity, m.dynamics.lumped, RUST)
