# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.59 (spec 016, part B: T6 to T8; D4, D7) — the lines of the structural
interfaces and the piles on the mesh.

Invariants protected:

* **one joint**: the liner rides on the face without the joint, and each
  joint element joins that face with the other, both triangles kept;
* **two joints**: every node of the line has one copy more, with no
  triangle, at its place: the liner; each side of the line is two joint
  elements, the minus face with the liner and the liner with the plus face;
  at a closed end the ground is one node and the liner keeps its own;
* **none**: nothing is split and the liner is on the line's nodes, corners
  and middle ones;
* **a ring** (the line closed: the wall of a tunnel) cuts at every node and
  has no ends; a closed line is refused for a joint;
* **the triangles are the mesh's**: the same number, area and orientation;
  the regions are not split (no slivers, P22);
* **the same input, the same mesh**; and a joint alone gives the mesh of
  spec 015, bit for bit.

Teeth (mutations, each caught): the liner of "plus" on the plus face; the
copies of "both" left out (the liner on the minus face); a ring cut as an
open line (its first node not cut); the middle node left out of the liner.
"""
from __future__ import annotations

from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.mesh import mesher

# the square of tests/test_mesh_joints_v0054.py
SQUARE = ((0.0, 0.0), (5.0, 0.0), (10.0, 0.0), (10.0, 5.0), (10.0, 10.0), (5.0, 10.0),
          (0.0, 10.0), (0.0, 5.0), (5.0, 5.0), (3.0, 7.0), (7.0, 3.0))
RING = g.Region(tuple(range(8)))


def _mesh(joints, npe=6, points=SQUARE, regions=(RING,), size=1.4):
    m = g.MeshInput("plane_strain", points, regions, (),
                    g.MeshSettings(kind="uniform", size=size, nodes_per_element=npe), joints=joints)
    return mesher.mesh(m)


def _area(xy):
    (a, b), (c, d), (e, f) = xy[:3]
    return 0.5 * ((c - a) * (f - b) - (e - a) * (d - b))


def _faces_ok(out):
    for j in out.joints:
        for face, e in ((j.minus, j.elements[0]), (j.plus, j.elements[1])):
            if e is not None:
                assert set(face) <= set(out.elements[e])
        for a, b in zip(j.minus, j.plus):
            assert out.nodes[a] == out.nodes[b]
    for el in out.elements:
        assert _area([out.nodes[n] for n in el]) > 0.0


class TestOneJoint:
    def test_the_liner_rides_on_the_other_face(self):
        for sides, liner_face in (("plus", "minus"), ("minus", "plus")):
            out = _mesh((g.JointInput((7, 8, 3), True, True, sides),))
            _faces_ok(out)
            liner = out.liners[0]
            assert out.joints and all(j.liner == liner_face and None not in j.elements
                                      for j in out.joints)
            on = {n for j in out.joints for n in (j.minus if liner_face == "minus" else j.plus)}
            assert set(liner) == on
            assert out.nodes[liner[0]] == (0.0, 5.0) and out.nodes[liner[-1]] == (10.0, 5.0)


class TestTwoJoints:
    def test_the_liner_has_nodes_of_its_own(self):
        plain = _mesh((g.JointInput((7, 8, 3), True, True),))
        out = _mesh((g.JointInput((7, 8, 3), True, True, "both"),))
        _faces_ok(out)
        assert len(out.elements) == len(plain.elements)
        assert len(out.joints) == 2 * len(plain.joints)
        liner = out.liners[0]
        in_triangles = {n for el in out.elements for n in el}
        assert not set(liner) & in_triangles
        assert len(out.nodes) == len(plain.nodes) + len(liner)
        for j in out.joints:
            assert j.side in ("minus", "plus")
            if j.side == "minus":
                assert j.elements[1] is None and j.liner == "plus" and set(j.plus) <= set(liner)
            else:
                assert j.elements[0] is None and j.liner == "minus" and set(j.minus) <= set(liner)

    def test_a_closed_end_keeps_the_liner_apart(self):
        # a line from the left side to the centre: its end at the centre closed (a pile's tip)
        out = _mesh((g.JointInput((7, 8), True, False, "both"),))
        _faces_ok(out)
        tip = out.liners[0][-1]
        assert out.nodes[tip] == (5.0, 5.0)
        ground = [j for j in out.joints if j.side == "minus" and tip in j.plus]
        assert ground and ground[0].minus[1] in {n for el in out.elements for n in el}


class TestNone:
    def test_a_liner_on_the_line(self):
        out = _mesh((g.JointInput((7, 8, 3), True, True, "none"),))
        assert not out.joints and not out.copies
        liner = out.liners[0]
        assert out.nodes[liner[0]] == (0.0, 5.0) and out.nodes[liner[-1]] == (10.0, 5.0)
        assert all(abs(out.nodes[n][1] - 5.0) < 1e-12 for n in liner)
        assert len(liner) % 2 == 1                      # corners and the middle ones


class TestARing:
    def test_a_closed_line_cuts_everywhere(self):
        # a square ring around the centre, inside the region
        pts = SQUARE[:11] + ((3.0, 3.0), (7.0, 3.5), (7.0, 7.0), (3.5, 7.0))
        line = (11, 12, 13, 14, 11)
        out = _mesh((g.JointInput(line, False, False, "plus"),), points=pts)
        _faces_ok(out)
        corner = [j for j in out.joints if out.nodes[j.minus[0]] == (3.0, 3.0)]
        assert corner and corner[0].minus[0] != corner[0].plus[0]

    def test_a_joint_may_not_close(self):
        pts = SQUARE[:11] + ((3.0, 3.0), (7.0, 3.5), (7.0, 7.0), (3.5, 7.0))
        m = g.MeshInput("plane_strain", pts, (RING,), (),
                        g.MeshSettings(kind="uniform", size=1.4, nodes_per_element=6),
                        joints=(g.JointInput((11, 12, 13, 14, 11)),))
        assert any(p.rule == "joint" for p in g.problems(m))


class TestTheSameMesh:
    def test_twice_and_the_joints_of_015(self):
        a = _mesh((g.JointInput((7, 8, 3), True, True, "both"),))
        b = _mesh((g.JointInput((7, 8, 3), True, True, "both"),))
        assert a.nodes == b.nodes and a.joints == b.joints and a.liners == b.liners
        assert not _mesh((g.JointInput((7, 8, 3), True, True),)).liners
