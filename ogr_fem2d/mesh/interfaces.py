# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The lines of the structural interfaces and the piles on the mesh (spec
016, D4, D7; docs/motor/interfaz.md).

A line is split as a joint (mesh/joints.split, its sectors and its ends; a
ring has none) unless it has no joint; then, by its ``sides``:

* "plus" (a joint on its plus face): the liner rides on the MINUS face: its
  nodes are those of that face, and each joint element joins it with the
  plus face (``liner`` = "minus", both triangles kept);
* "minus": the other way round;
* "both": every node of the line (corners and middle ones) takes one copy
  more, with no triangle: the nodes of the liner. Each joint element of the
  split becomes two: the minus face with the liner (its triangle, None;
  ``side`` "minus") and the liner with the plus face (``side`` "plus"). At
  a closed end the two faces of the ground are one node and the liner keeps
  its own (the tip of a pile);
* "none": nothing is split; the liner is on the line's nodes.

The liner of every line: its nodes in the order of the line, corners and
middle ones (``Interfaces.liners``, by the index of the line in the
mesher input). Nothing is cited: pure topology, checked by identities in the
tests (the copies at the place of their node; each joint element with the
faces it says; the triangles untouched).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from dataclasses import dataclass, replace

from .joints import JointElement

Point = tuple[float, float]


@dataclass(frozen=True)
class Interfaces:
    """The nodes (the mesh's, then the liners' own), the joint elements of
    the whole mesh (the joints', the interfaces' turned as their sides say),
    and the liner of every line of an interface or a pile."""
    nodes: tuple[Point, ...]
    joints: tuple[JointElement, ...]
    liners: dict[int, tuple[int, ...]]


def _chain(faces: list[tuple[int, ...]]) -> tuple[int, ...]:
    """The nodes of a face along the line: the corners and, with three
    nodes, the middle one between them."""
    out: list[int] = []
    for f in faces:
        piece = [f[0], f[2], f[1]] if len(f) == 3 else [f[0], f[1]]
        out += piece if not out else piece[1:]
    return tuple(out)


def _side_middles(elements) -> dict[tuple[int, int], int]:
    out = {}
    for el in elements:
        if len(el) != 6:
            return {}
        for k in range(3):
            a, b = el[k], el[(k + 1) % 3]
            out[(min(a, b), max(a, b))] = el[3 + k]
    return out


def assemble(nodes, elements, joints: tuple[JointElement, ...], sides: dict[int, str],
             chains: dict[int, tuple[int, ...]]) -> Interfaces:
    """``nodes`` and ``elements`` of the split mesh and its ``joints``;
    ``sides``, the faces with a joint of every line of an interface (by its
    index in the mesher input); ``chains``, the corner nodes of the lines
    with no joint ("none"), which were not split."""
    out_nodes = list(nodes)
    out_joints: list[JointElement] = []
    liners: dict[int, tuple[int, ...]] = {}
    pieces: dict[int, list[JointElement]] = {}
    for je in joints:
        if je.joint in sides:
            pieces.setdefault(je.joint, []).append(je)
        else:
            out_joints.append(je)
    for line, s in sides.items():
        if s == "none":
            continue
        own = sorted(pieces.get(line, ()), key=lambda je: je.piece)
        if s == "plus":
            liners[line] = _chain([je.minus for je in own])
            out_joints += [replace(je, liner="minus") for je in own]
        elif s == "minus":
            liners[line] = _chain([je.plus for je in own])
            out_joints += [replace(je, liner="plus") for je in own]
        else:
            copy: dict[int, int] = {}
            for je in own:
                for n in je.minus:
                    if n not in copy:
                        copy[n] = len(out_nodes)
                        out_nodes.append(nodes[n])
            for je in own:
                liner = tuple(copy[n] for n in je.minus)
                out_joints.append(JointElement(je.joint, je.piece, (je.elements[0], None),
                                               je.minus, liner, "plus", "minus"))
                out_joints.append(JointElement(je.joint, je.piece, (None, je.elements[1]),
                                               liner, je.plus, "minus", "plus"))
            liners[line] = _chain([tuple(copy[n] for n in je.minus) for je in own])
    middles = None
    for line, s in sides.items():
        if s != "none":
            continue
        corners = chains[line]
        if middles is None:
            middles = _side_middles(elements)
        out: list[int] = [corners[0]]
        for a, b in zip(corners, corners[1:]):
            if middles:
                out.append(middles[(min(a, b), max(a, b))])
            out.append(b)
        liners[line] = tuple(out)
    return Interfaces(tuple(out_nodes), tuple(out_joints), liners)
