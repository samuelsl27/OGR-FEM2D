# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The stages of a model and the edits that depend on them (spec 004, RF-3,
RF-4, D10).

Every stage has a stable id and a name; everything that depends on the stage
is kept in the model once per stage, in the order of the stages, so the file
holds the whole table (D10). Whether a change goes on to the later stages or
stays in "this stage only" is the edit's, not the file's (P20, D03 §2 of the
interface analysis): an edit in stage k writes stages k to N, or k alone.

* ``insert_stage``: the new stage copies the one before it, or the first one
  when it goes in front of it (D10: OWN PROPOSAL, the reference program does
  not document what an inserted stage inherits, M04a:278);
* ``delete_stage``, ``rename_stage``;
* ``set_excavated``, ``assign_material``, ``set_released``: by a point
  inside the region;
* ``set_condition_active``, ``set_condition_factor``, ``set_load_factor``;
* ``set_water_surface``: the water surface of a material in a stage (spec
  010, D3), None for no water in it;
* ``summary``: what changes in each stage (spec 012, D8).

Since spec 012 (D2, D3, D1) a region may come back after being excavated (it
enters unstressed), may change material from a stage on or in one stage
only (the material of the first stage is that of the initial state too), and
releases its excavation force by the fractions of each stage. Until then
the first two were refused (RF-4 of spec 004).

Every edit returns a new model; none changes the one it was given. An edit
is refused when it adds a problem to the model (``refuse_new_problems``),
not when the model had one before it: a model being drawn is edited too
(spec 006, T5; until then they asked the whole model to be valid).

Author: Samuel Sáez López
"""
from __future__ import annotations

from dataclasses import replace

from ..engine.model import Problem
from . import model as md
from . import regions

def _insert(values: tuple, index: int, source: int) -> tuple:
    return values[:index] + (values[source],) + values[index:]


def _drop(values: tuple, index: int) -> tuple:
    return values[:index] + values[index + 1:]


def _write(values: tuple, k: int, value, only: bool) -> tuple:
    """Stages k..N take ``value`` (or k alone)."""
    end = k + 1 if only else len(values)
    return values[:k] + (value,) * (end - k) + values[end:]


def _under(under: tuple, before: tuple, after: tuple, k: int, only: bool) -> tuple:
    """What a table's stages would have without what was said of one alone
    (spec 038, D29), once stages k..N (or k ``only``) are written: ``before``
    and ``after``, the table around the write. A write from k on speaks of
    all those stages, and takes away what was said of each alone."""
    under = under or (None,) * len(before)
    if not only:
        out = under[:k] + (None,) * (len(under) - k)
    else:
        was = before[k] if under[k] is None else under[k]
        out = under[:k] + (None if was == after[k] else was,) + under[k + 1:]
    return out if any(v is not None for v in out) else ()


def _copied(values: tuple, under: tuple, index: int, source: int) -> tuple:
    """``values`` with a stage at ``index`` that takes what ``source`` has,
    without what was said of ``source`` alone (spec 038, D29)."""
    new = values[source] if not under or under[source] is None else under[source]
    return values[:index] + (new,) + values[index:]


def _each_stage_table(m: md.Model, change, copied=None) -> md.Model:
    """``m`` with ``change`` applied to every per-stage tuple; ``copied(
    values, under)``, when given, to the tables of the assignments that say
    what was of one stage alone, and None to a stage it puts in."""
    def table(values, under):
        return change(values) if copied is None else copied(values, under)

    def said(under):
        if not under:
            return ()
        out = change(under) if copied is None else copied(under, None)
        return out if any(v is not None for v in out) else ()

    assignments = []
    for a in m.assignments:
        materials = a.materials
        if copied is not None and a.materials_under and not materials:
            materials = (a.material,) * len(a.excavated)
        materials = table(materials, a.materials_under) if materials else ()
        assignments.append(_normal(replace(
            a, material=materials[0] if materials else a.material, materials=materials,
            # a region with part of its force held cannot come back (spec
            # 012, D1): the stage put in after it keeps it excavated
            excavated=table(a.excavated, tuple(
                None if a.released_in(k) < 1.0 else u for k, u in enumerate(a.excavated_under))),
            released=change(a.released) if a.released else (),
            materials_under=said(a.materials_under), excavated_under=said(a.excavated_under))))
    assignments = tuple(assignments)
    conditions = tuple(replace(c, active=change(c.active)) if c.kind != md.DISPLACEMENT
                       else replace(c, factors=change(c.factors)) for c in m.conditions)
    loads = tuple(replace(ld, factors=change(ld.factors)) for ld in m.loads)
    materials = tuple(replace(x, water_surfaces=change(x.water_surfaces)) if x.water_surfaces
                      else x for x in m.materials)
    liners = tuple(replace(ln, installed=change(ln.installed)) for ln in m.liners)
    bolts = tuple(replace(b, installed=change(b.installed),
                          pull_factors=change(b.pull_factors) if b.pull_factors else ())
                  for b in m.bolts)
    joints = tuple(replace(j, installed=change(j.installed), slips=change(j.slips))
                   for j in m.joints)
    networks = tuple(replace(x, installed=change(x.installed), slips=change(x.slips))
                     for x in m.joint_networks)
    interfaces = tuple(replace(x, installed=change(x.installed)) for x in m.interfaces)
    piles = tuple(replace(x, installed=change(x.installed), head_loads=change(x.head_loads))
                  for x in m.piles)                                  # spec 040, D17
    flow = tuple(replace(c, active=change(c.active), values=change(c.values) if c.values else ())
                 for c in m.flow_conditions)
    d = m.dynamics
    dynamics = replace(d, loads=tuple(replace(x, active=change(x.active)) for x in d.loads),
                       boundaries=tuple(replace(x, active=change(x.active))
                                        for x in d.boundaries))
    heat = tuple(replace(c, active=change(c.active), values=change(c.values),
                         end_values=change(c.end_values) if c.end_values else ())
                 for c in m.thermal_conditions)                      # spec 029
    return replace(m, dynamics=dynamics, assignments=assignments, conditions=conditions,
                   loads=loads,
                   materials=materials, liners=liners, bolts=bolts, joints=joints,
                   joint_networks=networks, interfaces=interfaces, piles=piles,
                   flow_conditions=flow, thermal_conditions=heat)


def insert_stage(m: md.Model, index: int, stage_id: str, name: str = "") -> md.Model:
    """A new stage at position ``index`` (0 is in front of the first),
    copying the stage before it, or the first one when it goes in front;
    but not what that one had alone of its materials and its excavation
    (spec 038, D29: it takes what the region would have without it)."""
    return md.refuse_new_problems(m, _inserted(m, index, stage_id, name))


def _inserted(m: md.Model, index: int, stage_id: str, name: str) -> md.Model:
    if not 0 <= index <= len(m.stages):
        raise IndexError(index)
    source = index - 1 if index > 0 else 0
    out = _each_stage_table(
        m, lambda v: _insert(v, index, source),
        lambda v, under: (v[:index] + (None,) + v[index:] if under is None
                          else _copied(v, under, index, source)))
    stages = m.stages[:index] + (md.Stage(stage_id, name),) + m.stages[index:]
    return replace(out, stages=stages)


def delete_stage(m: md.Model, stage_id: str) -> md.Model:
    return md.refuse_new_problems(m, _deleted(m, stage_id))


def _deleted(m: md.Model, stage_id: str) -> md.Model:
    if len(m.stages) == 1:
        raise md.ModelError([Problem("stage", f"stage {stage_id!r}",
                                     "the only stage cannot be deleted")])
    k = m.stage_index(stage_id)
    out = _each_stage_table(m, lambda v: _drop(v, k))
    return replace(out, stages=_drop(m.stages, k))


#: what a row of ``edit_table`` may say of its stage
TABLE_VALUES = ("name", "time", "consolidation", "dynamic", "initial_excess")


def edit_table(m: md.Model, edits: list[tuple[str, int]], rows: list[dict],
               time_step: float | None, next_id) -> md.Model:
    """The table of the stages, edited as one change (spec 040, D18): the
    ``edits`` in their order, ("insert", index) as ``insert_stage`` and
    ("delete", index), and then, when there are ``rows`` (one per stage of
    the result), what each says of ``TABLE_VALUES``; ``time_step`` (s; None:
    as it is) is that of the dynamic stages. The model is looked at once, at
    the end: times that only make sense together are given together.
    ``next_id(m)`` gives the id of a new stage."""
    out = m
    for what, index in edits:
        if what == "insert":
            out = _inserted(out, index, next_id(out), "")
        else:
            if not 0 <= index < len(out.stages):
                raise IndexError(index)
            out = _deleted(out, out.stages[index].id)
    if rows:
        if len(rows) != len(out.stages):
            raise ValueError(len(out.stages))
        out = replace(out, stages=tuple(replace(s, **row) for s, row in zip(out.stages, rows)))
    if time_step is not None:
        out = replace(out, dynamics=replace(out.dynamics, time_step=float(time_step)))
    return md.refuse_new_problems(m, out)


def rename_stage(m: md.Model, stage_id: str, name: str) -> md.Model:
    k = m.stage_index(stage_id)
    stages = m.stages[:k] + (replace(m.stages[k], name=name),) + m.stages[k + 1:]
    return replace(m, stages=stages)


def set_stage_time(m: md.Model, stage_id: str, time: float | None) -> md.Model:
    """The time of a stage (s from the start of a transient flow, the end of
    the stage; None: none; spec 018, D2)."""
    k = m.stage_index(stage_id)
    value = None if time is None else float(time)
    stages = m.stages[:k] + (replace(m.stages[k], time=value),) + m.stages[k + 1:]
    return md.refuse_new_problems(m, replace(m, stages=stages))


def set_stage_consolidation(m: md.Model, stage_id: str, consolidation: bool,
                            initial_excess: float | None = None) -> md.Model:
    """Whether a stage is a consolidation (spec 019, D5): it lasts from the
    time of the stage before to its own; and the excess (kPa) added to the
    coupled ground at its start (spec 041, D6; None: as it is). A stage that
    is not one has none."""
    k = m.stage_index(stage_id)
    flag = bool(consolidation)
    excess = m.stages[k].initial_excess if initial_excess is None else float(initial_excess)
    if not flag and initial_excess is None:
        excess = 0.0
    stages = m.stages[:k] + (replace(m.stages[k], consolidation=flag, initial_excess=excess),) \
        + m.stages[k + 1:]
    return md.refuse_new_problems(m, replace(m, stages=stages))


def set_stage_dynamic(m: md.Model, stage_id: str, dynamic: bool, time: float | None = None
                      ) -> md.Model:
    """Whether a stage is dynamic (spec 028, D18) and the time of its end (s
    from the start of the dynamic stages); static, it has none."""
    k = m.stage_index(stage_id)
    value = None if time is None or not dynamic else float(time)
    stages = m.stages[:k] + (replace(m.stages[k], dynamic=bool(dynamic), time=value),) \
        + m.stages[k + 1:]
    return md.refuse_new_problems(m, replace(m, stages=stages))


def set_stage_seismic(m: md.Model, stage_id: str, kh: float, kv: float) -> md.Model:
    """The pseudo-static coefficients of a stage (spec 020, D5): kh to the
    right, kv up, totals."""
    k = m.stage_index(stage_id)
    stages = m.stages[:k] + (replace(m.stages[k], kh=float(kh), kv=float(kv)),) \
        + m.stages[k + 1:]
    return md.refuse_new_problems(m, replace(m, stages=stages))


def _assignment_at(m: md.Model, point) -> int | None:
    """The assignment of the region that holds ``point``, or None if the
    region has none yet; found from the geometry alone
    (``regions.region_of``: until spec 006, T5, it needed the whole model
    valid, and a model with a region still without its material took a
    second assignment in the region being assigned)."""
    return regions.region_of(m, point)


def set_excavated(m: md.Model, point, stage_id: str, excavated: bool,
                  this_stage_only: bool = False) -> md.Model:
    """The region that holds ``point`` excavated (or not) from stage
    ``stage_id`` on, or in that stage only. A region excavated before and
    filled again enters unstressed (spec 012, D2)."""
    k = m.stage_index(stage_id)
    a = _assignment_at(m, point)
    if a is None:
        raise md.ModelError([Problem("assignment_outside", f"point {point}",
                                     "lies in no region with an assignment")])
    old = m.assignments[a]
    written = _write(old.excavated, k, excavated, this_stage_only)
    new = replace(old, excavated=written,
                  excavated_under=_under(old.excavated_under, old.excavated, written, k,
                                         this_stage_only))
    assignments = m.assignments[:a] + (new,) + m.assignments[a + 1:]
    return md.refuse_new_problems(m, replace(m, assignments=assignments))


def _normal(a: md.Assignment) -> md.Assignment:
    """The tables of a region written the short way: none when they say
    nothing (the same material in every stage; everything released)."""
    if a.materials and all(x == a.materials[0] for x in a.materials):
        a = replace(a, material=a.materials[0], materials=())
    if a.released and all(x == 1.0 for x in a.released):
        a = replace(a, released=())
    return a


def assign_material(m: md.Model, point, material_id: str, stage_id: str | None = None,
                    this_stage_only: bool = False) -> md.Model:
    """The region that holds ``point`` takes ``material_id``: in every
    stage when no stage is given; otherwise from stage ``stage_id`` on, or
    in that stage only (spec 012, D3). The material of the first stage is
    the region's, that of the initial state. A region with no assignment
    yet gets one at ``point``, with that material in every stage."""
    if m.material(material_id) is None:
        raise md.ModelError([Problem("assignment", f"point {point}",
                                     f"material {material_id!r} does not exist")])
    a = _assignment_at(m, point)
    if a is None:
        new = md.Assignment((float(point[0]), float(point[1])), material_id,
                            md.every_stage(m, False))
        return replace(m, assignments=m.assignments + (new,))
    old = m.assignments[a]
    if stage_id is None:
        new = replace(old, material=material_id, materials=(), materials_under=())
    else:
        k = m.stage_index(stage_id)
        before = old.materials or (old.material,) * len(m.stages)
        table = _write(before, k, material_id, this_stage_only)
        new = _normal(replace(old, material=table[0], materials=table,
                              materials_under=_under(old.materials_under, before, table, k,
                                                     this_stage_only)))
    assignments = m.assignments[:a] + (new,) + m.assignments[a + 1:]
    return md.refuse_new_problems(m, replace(m, assignments=assignments))


def set_released(m: md.Model, point, stage_id: str, fraction: float,
                 this_stage_only: bool = False) -> md.Model:
    """The fraction of the excavation force of the region that holds
    ``point`` released by the end of stage ``stage_id`` (a total from 0 to
    1), from that stage on or in it only (spec 012, D1). Refused where the
    region is not excavated, where the fraction goes down while it stays
    excavated, and where it comes back with part of its force held."""
    k = m.stage_index(stage_id)
    a = _assignment_at(m, point)
    if a is None:
        raise md.ModelError([Problem("assignment_outside", f"point {point}",
                                     "lies in no region with an assignment")])
    old = m.assignments[a]
    if not old.excavated[k] and fraction != 1.0:
        raise md.ModelError([Problem("released", f"assignment at {old.point}, stage {stage_id!r}",
                                     "the region is not excavated in this stage: a fraction "
                                     "released there does nothing (rule 7)")])
    table = _write(old.released or (1.0,) * len(m.stages), k, float(fraction), this_stage_only)
    if not this_stage_only:
        # from this stage on: only while the region stays excavated, released
        # all where it is not (a fraction there does nothing)
        table = tuple(1.0 if (j >= k and not old.excavated[j]) else v
                      for j, v in enumerate(table))
        for j in range(k, len(table)):
            if not old.excavated[j]:
                table = table[:j] + (1.0,) * (len(table) - j)
                break
    new = _normal(replace(old, released=table))
    assignments = m.assignments[:a] + (new,) + m.assignments[a + 1:]
    return md.refuse_new_problems(m, replace(m, assignments=assignments))


def set_liner_stages(m: md.Model, index: int, install: str, remove: str | None = None
                     ) -> md.Model:
    """Liner ``index`` installed from stage ``install`` and, with ``remove``,
    taken out from that stage on (spec 013, D9: editable without deleting
    it; the removal after the installation)."""
    k = _edit_index(m.liners, index, "liner")
    first = m.stage_index(install)
    last = len(m.stages) if remove is None else m.stage_index(remove)
    if last <= first:
        raise md.ModelError([Problem("liner", f"liner {k}",
                                     "is taken out after it is installed (spec 013, D9)")])
    flags = tuple(first <= i < last for i in range(len(m.stages)))
    liners = m.liners[:k] + (replace(m.liners[k], installed=flags),) + m.liners[k + 1:]
    return md.refuse_new_problems(m, replace(m, liners=liners))


def liner_stages(m: md.Model, index: int) -> tuple[str, str | None]:
    """(the id of the stage a liner is installed in, that of the stage it
    is taken out in, or None)."""
    flags = m.liners[index].installed
    first = flags.index(True)
    rest = [i for i in range(first, len(flags)) if not flags[i]]
    return m.stages[first].id, (m.stages[rest[0]].id if rest else None)


def set_bolt_stages(m: md.Model, index: int, install: str, remove: str | None = None
                    ) -> md.Model:
    """Bolt ``index`` installed from stage ``install`` and, with ``remove``,
    taken out from that stage on (spec 014, D8: editable without deleting
    it; the removal after the installation)."""
    k = _edit_index(m.bolts, index, "bolt")
    first = m.stage_index(install)
    last = len(m.stages) if remove is None else m.stage_index(remove)
    if last <= first:
        raise md.ModelError([Problem("bolt", f"bolt {k}",
                                     "is taken out after it is installed (spec 014, D8)")])
    flags = tuple(first <= i < last for i in range(len(m.stages)))
    bolts = m.bolts[:k] + (replace(m.bolts[k], installed=flags),) + m.bolts[k + 1:]
    return md.refuse_new_problems(m, replace(m, bolts=bolts))


def bolt_stages(m: md.Model, index: int) -> tuple[str, str | None]:
    """(the id of the stage a bolt is installed in, that of the stage it is
    taken out in, or None)."""
    flags = m.bolts[index].installed
    first = flags.index(True)
    rest = [i for i in range(first, len(flags)) if not flags[i]]
    return m.stages[first].id, (m.stages[rest[0]].id if rest else None)


def set_bolt_pull_factor(m: md.Model, index: int, stage_id: str, factor: float,
                         only: bool = False) -> md.Model:
    """The factor of the pull-out force of bolt ``index`` in stage
    ``stage_id`` and the stages after it (or in it alone)."""
    k = _edit_index(m.bolts, index, "bolt")
    b = m.bolts[k]
    factors = b.pull_factors or md.every_stage(m, 1.0)
    new = replace(b, pull_factors=_write(factors, m.stage_index(stage_id), float(factor), only))
    return md.refuse_new_problems(m, replace(m, bolts=m.bolts[:k] + (new,) + m.bolts[k + 1:]))


def _edit_index(items, index, what):
    from .edit import _index
    return _index(items, index, what)


def set_condition_active(m: md.Model, index: int, stage_id: str, active: bool,
                         this_stage_only: bool = False) -> md.Model:
    k = m.stage_index(stage_id)
    c = m.conditions[index]
    new = replace(c, active=_write(c.active, k, active, this_stage_only))
    return md.refuse_new_problems(m, replace(m, conditions=m.conditions[:index] + (new,)
                                                + m.conditions[index + 1:]))


def set_condition_factor(m: md.Model, index: int, stage_id: str, factor: float | None,
                         this_stage_only: bool = False) -> md.Model:
    k = m.stage_index(stage_id)
    c = m.conditions[index]
    new = replace(c, factors=_write(c.factors, k, factor, this_stage_only))
    return md.refuse_new_problems(m, replace(m, conditions=m.conditions[:index] + (new,)
                                                + m.conditions[index + 1:]))


def set_flow_condition_stage(m: md.Model, index: int, stage_id: str, active: bool | None = None,
                             value: float | None = None,
                             this_stage_only: bool = False) -> md.Model:
    """A condition of the flow (spec 017, D5) acting or not, and its value,
    from a stage on (or in that stage only)."""
    k = m.stage_index(stage_id)
    c = m.flow_conditions[index]
    if active is not None:
        c = replace(c, active=_write(c.active, k, active, this_stage_only))
    if value is not None:
        c = replace(c, values=_write(c.values, k, float(value), this_stage_only))
    return md.refuse_new_problems(m, replace(m, flow_conditions=m.flow_conditions[:index] + (c,)
                                                + m.flow_conditions[index + 1:]))


def set_load_factor(m: md.Model, index: int, stage_id: str, factor: float,
                    this_stage_only: bool = False) -> md.Model:
    k = m.stage_index(stage_id)
    ld = m.loads[index]
    new = replace(ld, factors=_write(ld.factors, k, factor, this_stage_only))
    return md.refuse_new_problems(m, replace(m, loads=m.loads[:index] + (new,) + m.loads[index + 1:]))


def set_water_surface(m: md.Model, material_id: str, stage_id: str, surface_id: str | None,
                      this_stage_only: bool = False) -> md.Model:
    """The water surface of a material from stage ``stage_id`` on, or in
    that stage only (spec 010, D3, as "Stage Piezo Lines" of P07); None: no
    water in it. The material's method must be one of a surface."""
    k = m.stage_index(stage_id)
    mat = m.material(material_id)
    if mat is None:
        raise md.ModelError([Problem("water", f"material {material_id!r}", "does not exist")])
    if not mat.water_surfaces:
        raise md.ModelError([Problem("water", f"material {material_id!r}",
                                     f"its method {mat.pore_pressure!r} has no water surface")])
    new = replace(mat, water_surfaces=_write(mat.water_surfaces, k, surface_id, this_stage_only))
    return md.refuse_new_problems(m, replace(m, materials=tuple(
        new if x.id == material_id else x for x in m.materials)))


def summary(m: md.Model) -> list[dict]:
    """What changes in each stage (spec 012, D8; RF-10), one dict per stage
    in order, against the stage before (the first, against the initial
    state, where every region is in with its first material, no condition
    acts and every load is nought): the regions excavated and those that
    enter (by the point of their assignment), those that change material
    (point, from, to), the fractions released of the regions excavated
    (point, fraction, where it is below 1 or it changes), the conditions
    that start and stop acting (their indices), and the factors of loads
    and imposed displacements that change (kind, index, from, to)."""
    out = []
    for k, stage in enumerate(m.stages):
        row = {"stage": stage.id, "name": stage.name, "excavated": [], "entered": [],
               "materials": [], "released": [], "conditions_on": [], "conditions_off": [],
               "factors": []}
        for a in m.assignments:
            point = list(a.point)
            dug_before = a.excavated[k - 1] if k > 0 else False
            if a.excavated[k] and not dug_before:
                row["excavated"].append(point)
            elif dug_before and not a.excavated[k]:
                row["entered"].append(point)
            if k > 0 and a.material_in(k) != a.material_in(k - 1):
                row["materials"].append([point, a.material_in(k - 1), a.material_in(k)])
            if a.excavated[k]:
                before = a.released_in(k - 1) if k > 0 and dug_before else None
                now = a.released_in(k)
                if now < 1.0 or (before is not None and before != now):
                    row["released"].append([point, now])
        for i, c in enumerate(m.conditions):
            if c.kind == md.DISPLACEMENT:
                was = c.factors[k - 1] if k > 0 else None
                if c.factors[k] != was:
                    row["factors"].append(["displacement", i, was, c.factors[k]])
                continue
            was = c.active[k - 1] if k > 0 else False
            if c.active[k] and not was:
                row["conditions_on"].append(i)
            elif was and not c.active[k]:
                row["conditions_off"].append(i)
        for i, ld in enumerate(m.loads):
            was = ld.factors[k - 1] if k > 0 else 0.0
            if ld.factors[k] != was:
                row["factors"].append(["load", i, was, ld.factors[k]])
        out.append(row)
    return out
