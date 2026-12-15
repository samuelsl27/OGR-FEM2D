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
    """The joints of the mesher input, in the order of the model's, then
    the lines of its interfaces and of its piles (spec 016, D4, D7): their
    index there is the LINE of each (``line_of``)."""
    # the XFEM joints are not the mesher's (spec 031, D17)
    out = [g.JointInput(points, j.open_start, j.open_end) for j, points in zip(m.joints, geo.joints)
           if not j.xfem]
    lines = list(geo.lines)
    for x in m.interfaces:
        sides = ("both" if x.joint_plus and x.joint_minus else "plus" if x.joint_plus
                 else "minus" if x.joint_minus else "none")
        out.append(g.JointInput(lines.pop(0), x.open_start, x.open_end, sides))
    for x in m.piles:
        out.append(g.JointInput(lines.pop(0), x.open_head, False, "both"))
    return tuple(out)


def line_of(m: md.Model, kind: str, k: int) -> int:
    """The index in the mesher input of the line of interface or pile k."""
    return len(conforming(m)) + (k if kind == "interface" else len(m.interfaces) + k)


def conforming(m: md.Model) -> list[int]:
    """The joints the mesh follows (not XFEM, spec 031): their index in the
    model, in the order of the mesher input."""
    return [k for k, j in enumerate(m.joints) if not j.xfem]


@dataclass(frozen=True)
class EngineJoints:
    """What the engine gets of the joints: the laws, the joint elements,
    the OWNER of each (``of``: an index into ``joint_owners``, the joint of
    the model itself when it has no interfaces or piles), and per stage
    whether each is installed (None when the model has none)."""
    laws: tuple = ()
    joints: tuple[em.Joint, ...] = ()
    of: tuple[int, ...] = ()
    joints_active: tuple = ()


def joint_owners(m: md.Model) -> list[tuple[str, int, str]]:
    """The owners of joint elements (spec 016, D8): (kind, index, side) of
    every joint of the model ("joint", k, ""), then of every side with a
    joint of every interface, then of the two of every pile."""
    out = [("joint", k, "") for k in range(len(m.joints))]
    for k, x in enumerate(m.interfaces):
        out += [("interface", k, side) for side, prop in (("minus", x.joint_minus),
                                                          ("plus", x.joint_plus)) if prop]
    for k in range(len(m.piles)):
        out += [("pile", k, "minus"), ("pile", k, "plus")]
    return out


def owner_name(m: md.Model, k: int) -> str:
    """An owner of joint elements by its index, named."""
    kind, i, side = joint_owners(m)[k]
    if kind == "joint":
        return joint_name(m, i)
    x = (m.interfaces if kind == "interface" else m.piles)[i]
    return f"{kind} {i}" + (f" ({x.name})" if x.name else "") + f", {side} side"


def engine_joints(ctx) -> EngineJoints:
    m = ctx.model
    n = len(m.stages)
    if not m.joints and not m.interfaces and not m.piles:
        return EngineJoints(joints_active=(None,) * n)
    index = {p.id: k for k, p in enumerate(m.joint_properties)}
    laws = tuple(md.joint_law(p) for p in m.joint_properties)
    owners = {o: k for k, o in enumerate(joint_owners(m))}
    conf = conforming(m)
    lines = len(conf)
    out, of, installed = [], [], []
    for je in ctx.mesh.joints:
        if je.joint < lines:
            j = m.joints[conf[je.joint]]
            slip = j.slips.index(True) if True in j.slips else n
            out.append(em.Joint(tuple(je.minus), tuple(je.plus), tuple(je.elements),
                                index[j.property], slip))
            of.append(conf[je.joint])
            installed.append(j.installed)
            continue
        # spec 016: the joint of a side of an interface or of a pile
        k = je.joint - lines
        side = je.side or ("plus" if je.liner == "minus" else "minus")
        if k < len(m.interfaces):
            x, kind, scale = m.interfaces[k], "interface", 1.0
            prop = x.joint_plus if side == "plus" else x.joint_minus
        else:
            k -= len(m.interfaces)
            x, kind = m.piles[k], "pile"
            prop, scale = x.shaft, x.shaft_perimeter / (2.0 * x.spacing)
        out.append(em.Joint(tuple(je.minus), tuple(je.plus), tuple(je.elements), index[prop],
                            0, scale, je.liner))
        of.append(owners[(kind, k, side)])
        installed.append(x.installed)
    active = tuple(tuple(inst[s] for inst in installed) for s in range(n))
    return EngineJoints(laws, tuple(out), tuple(of), active)
