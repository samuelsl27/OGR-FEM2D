# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The joints of a model on its mesh and in the engine (spec 015, D3, D7, D9).

* ``mesh_joints(m, geo)``: the joints of the mesher input (``JointInput``),
  one per joint of the model, with the point indices of its boundary;
* ``engine_joints(ctx)``: the laws of the properties (kPa, kPa/m, the
  angles in radians: ``model.joint_law``), a joint element of the engine
  for every one of the stored mesh, with the law of its joint's property
  and the stage its strength acts from, and, per stage, whether each is
  installed;
* ``joint_name``: a joint by its index and its boundary's name.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from dataclasses import dataclass

from ..engine import model as em
from ..mesh import geometry as g
from . import model as md


def joint_name(m: md.Model, k: int) -> str:
    j = m.joints[k]
    b = m.boundary(j.boundary)
    return f"joint {k}" + (f" ({b.name})" if b is not None and b.name else "")


def mesh_joints(m: md.Model, geo) -> tuple[g.JointInput, ...]:
    """The joints of the mesher input, in the order of the model's."""
    return tuple(g.JointInput(points, j.open_start, j.open_end)
                 for j, points in zip(m.joints, geo.joints))


@dataclass(frozen=True)
class EngineJoints:
    """What the engine gets of the joints: the laws, the joint elements,
    the joint of the model of each (``of``), and per stage whether each is
    installed (None when the model has none)."""
    laws: tuple = ()
    joints: tuple[em.Joint, ...] = ()
    of: tuple[int, ...] = ()
    joints_active: tuple = ()


def engine_joints(ctx) -> EngineJoints:
    m = ctx.model
    n = len(m.stages)
    if not m.joints:
        return EngineJoints(joints_active=(None,) * n)
    index = {p.id: k for k, p in enumerate(m.joint_properties)}
    laws = tuple(md.joint_law(p) for p in m.joint_properties)
    out, of = [], []
    for je in ctx.mesh.joints:
        j = m.joints[je.joint]
        slip = j.slips.index(True) if True in j.slips else n
        out.append(em.Joint(tuple(je.minus), tuple(je.plus), tuple(je.elements),
                            index[j.property], slip))
        of.append(je.joint)
    active = tuple(tuple(m.joints[k].installed[s] for k in of) for s in range(n))
    return EngineJoints(laws, tuple(out), tuple(of), active)
