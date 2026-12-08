# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The nodes of a mesh split along its joints (spec 015, D3).

A joint is a chain of sides of the mesh (its corners in order, each two
consecutive ones a side shared by two triangles). ``split`` gives every node
of a joint as many copies as SECTORS it has: the triangles around the node,
joined across the sides that are not of a joint at that node, each group
with its copy (the first, by its smallest triangle, keeps the node; the
others take new nodes after all of them, node by node in increasing order).
So:

* a joint that ends inside a material has its tip closed (one sector);
* a joint that reaches a free boundary or another joint opens there;
* two joints that cross in an X give four copies, one that ends on another
  (a T) three;
* the middle node of a side of a joint (six-node triangles) is always two:
  the triangle on the minus face keeps it;
* a RING (its first node its last; spec 016, the wall of a tunnel) has no
  ends: it cuts at every node.

A CLOSED end (the default, D3) joins the two faces at that end: the side of
the joint at its end does not separate the triangles at that node. An OPEN
end separates them; where that changes nothing (the end inside a material,
one sector either way) it is an error, since the setting would do nothing
(rule 7).

The faces: the joint runs from its first corner to its last; at every side
(u, v) the triangle on the LEFT of u -> v is on the plus face, that on the
right on the minus face (spec 015, D2: n = s turned 90 degrees to the left).

The same input gives the same output, bit for bit (spec 003, D11). Pure
topology and the sign of an orientation: no source to cite; the tests check
it by identities (the copies are at the place of their node; every side of a
joint has its two faces on different nodes but at a closed end; the
triangles keep their area and orientation).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

Point = tuple[float, float]


@dataclass(frozen=True)
class JointChain:
    """A joint on a mesh: its corner nodes in order, and whether its first
    and its last end are open (False: closed). A ring repeats its first
    node at its end, and has no ends (spec 016)."""
    nodes: tuple[int, ...]
    open_start: bool = False
    open_end: bool = False

    @property
    def ring(self) -> bool:
        return len(self.nodes) > 3 and self.nodes[0] == self.nodes[-1]


@dataclass(frozen=True)
class JointElement:
    """A joint element of the split mesh: its joint and the index of its
    side along it; its two triangles (minus, plus); the nodes of its two
    faces, in the order of the joint (the two corners, then the middle one
    with six-node triangles).

    Spec 016 (mesh/interfaces.py): on a structural interface, ``liner`` is
    the face that is its liner's ("minus", "plus" or none), whose triangle
    is None when the liner has nodes of its own, and ``side`` the side of
    the interface the joint is on ("minus", "plus"; none for a joint)."""
    joint: int
    piece: int
    elements: tuple[int | None, int | None]
    minus: tuple[int, ...]
    plus: tuple[int, ...]
    liner: str = ""
    side: str = ""


@dataclass(frozen=True)
class Split:
    """The mesh with its joint nodes split: the nodes (the old ones, then the
    copies), the triangles renumbered, the joint elements, and every node
    that was split with its new copies."""
    nodes: tuple[Point, ...]
    elements: tuple[tuple[int, ...], ...]
    joints: tuple[JointElement, ...]
    copies: dict[int, tuple[int, ...]]


class JointMeshError(ValueError):
    """A joint that does not lie on the mesh as it must, or an end that the
    split would not use; every problem at once."""

    def __init__(self, problems: list[str]):
        self.problems = problems
        super().__init__("the joints do not fit the mesh:\n" + "\n".join(f"  {p}" for p in problems))


def _key(a: int, b: int) -> tuple[int, int]:
    return (a, b) if a < b else (b, a)


def _orient(a: Point, b: Point, c: Point) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def split(nodes: Sequence[Point], elements: Sequence[tuple[int, ...]],
          joints: Sequence[JointChain]) -> Split:
    """``nodes`` and ``elements`` (three or six nodes, corners
    anticlockwise) with the nodes of ``joints`` split (the module's
    notes)."""
    six = bool(elements) and len(elements[0]) == 6
    sides: dict[tuple[int, int], list[tuple[int, int]]] = {}
    around: dict[int, list[int]] = {}
    for e, el in enumerate(elements):
        for k in range(3):
            sides.setdefault(_key(el[k], el[(k + 1) % 3]), []).append((e, k))
            around.setdefault(el[k], []).append(e)
    problems: list[str] = []
    # the sides of every joint, in its order: (joint, piece, u, v)
    pieces: list[tuple[int, int, int, int]] = []
    cut_at: dict[int, set[tuple[int, int]]] = {}         # node -> sides that cut there
    for j, ch in enumerate(joints):
        if len(ch.nodes) < 2:
            problems.append(f"joint {j}: fewer than two nodes")
            continue
        for p, (u, v) in enumerate(zip(ch.nodes, ch.nodes[1:])):
            got = sides.get(_key(u, v))
            if not got:
                problems.append(f"joint {j}: {u}-{v} is not a side of the mesh")
                continue
            if len(got) != 2:
                problems.append(f"joint {j}: {u}-{v} is on the outer boundary of the mesh (a "
                                "joint needs material on its two faces)")
                continue
            pieces.append((j, p, u, v))
            last = len(ch.nodes) - 2
            for node, end, is_open in ((u, p == 0, ch.open_start), (v, p == last, ch.open_end)):
                if end and not is_open and not ch.ring:
                    continue                    # a closed end does not cut at its end
                cut_at.setdefault(node, set()).add(_key(u, v))
    if problems:
        raise JointMeshError(problems)

    # the sectors of every node of a joint
    sector_of: dict[tuple[int, int], int] = {}            # (node, element) -> sector index
    n_sectors: dict[int, int] = {}
    joint_nodes = sorted({n for _j, _p, u, v in pieces for n in (u, v)})
    for n in joint_nodes:
        cut = cut_at.get(n, set())
        ring = around[n]
        parent = {e: e for e in ring}

        def find(e):
            while parent[e] != e:
                parent[e] = parent[parent[e]]
                e = parent[e]
            return e
        for e in ring:
            el = elements[e]
            for k in range(3):
                a, b = el[k], el[(k + 1) % 3]
                if n not in (a, b) or _key(a, b) in cut:
                    continue
                for f, _kk in sides[_key(a, b)]:
                    if f != e:
                        ra, rb = find(e), find(f)
                        if ra != rb:
                            parent[max(ra, rb)] = min(ra, rb)
        groups = sorted({find(e) for e in ring})
        for e in ring:
            sector_of[(n, e)] = groups.index(find(e))
        n_sectors[n] = len(groups)
    for j, ch in enumerate(joints):
        if ch.ring:
            continue
        for node, is_open, which in ((ch.nodes[0], ch.open_start, "first"),
                                     (ch.nodes[-1], ch.open_end, "last")):
            if is_open and n_sectors.get(node, 1) == 1:
                problems.append(f"joint {j}: its {which} end is open inside a material, where "
                                "nothing opens it (spec 015, D3): close it")
    if problems:
        raise JointMeshError(problems)

    out_nodes = list(nodes)
    copy_of: dict[tuple[int, int], int] = {}              # (node, sector) -> node
    copies: dict[int, list[int]] = {}
    for n in joint_nodes:
        copy_of[(n, 0)] = n
        for s in range(1, n_sectors[n]):
            copy_of[(n, s)] = len(out_nodes)
            out_nodes.append(nodes[n])
            copies.setdefault(n, []).append(copy_of[(n, s)])
    # the faces of every side of a joint
    faces = {}
    for j, p, u, v in pieces:
        (e1, k1), (e2, k2) = sides[_key(u, v)]
        third1 = elements[e1][(k1 + 2) % 3]
        left1 = _orient(nodes[u], nodes[v], nodes[third1]) > 0.0
        (ep, kp), (em, km) = ((e1, k1), (e2, k2)) if left1 else ((e2, k2), (e1, k1))
        faces[(j, p)] = (em, km, ep, kp)
    mids: dict[tuple[int, int], int] = {}                 # (element, side) -> its new middle node
    if six:
        for j, p, u, v in pieces:
            em, km, ep, kp = faces[(j, p)]
            mid = elements[ep][3 + kp]
            mids[(ep, kp)] = len(out_nodes)
            out_nodes.append(nodes[mid])
            copies.setdefault(mid, []).append(mids[(ep, kp)])
    out_elements = []
    for e, el in enumerate(elements):
        new = [copy_of.get((n, sector_of[(n, e)]), n) if (n, e) in sector_of else n
               for n in el[:3]]
        if six:
            new += [mids.get((e, k), el[3 + k]) for k in range(3)]
        out_elements.append(tuple(new))
    out_joints = []
    for j, p, u, v in pieces:
        em, km, ep, kp = faces[(j, p)]

        def face(e):
            el = out_elements[e]
            old = elements[e]
            nu, nv = el[old.index(u)], el[old.index(v)]
            if not six:
                return (nu, nv)
            k = [q for q in range(3) if _key(old[q], old[(q + 1) % 3]) == _key(u, v)][0]
            return (nu, nv, el[3 + k])
        out_joints.append(JointElement(j, p, (em, ep), face(em), face(ep)))
    return Split(tuple(out_nodes), tuple(out_elements), tuple(out_joints),
                 {n: tuple(c) for n, c in sorted(copies.items())})
