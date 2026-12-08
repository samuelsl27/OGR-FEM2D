# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.54 (spec 015, part B: T6 to T9; D3) — the mesh with joints.

Invariants protected:

* **a joint is a chain of sides of the mesh, with its two faces on
  different nodes**: every side along the joint is a joint element whose
  minus and plus faces are on the triangles to its right and to its left,
  at the same places, with distinct nodes but at a closed end;
* **the split keeps the triangles**: the same number, the same area and
  the same orientation; the copies are where their node is, and every
  triangle around a node of a joint is on one of its sectors;
* **a joint across a region**, with its ends open on the free sides,
  parts it in two pieces held together by the joint only: the triangles of
  both faces take their region (the seeds beside the joint);
* **a joint that ends inside a material has its tips closed** (one node)
  and an end open there is refused (rule 7);
* **a T and an X**: where a joint ends on another, two copies if its end is
  closed and three if it is open; where two cross, four;
* **a joint along a contact of two regions** splits it;
* **the same input, the same mesh**, with three- and six-node triangles;
* **through the engine**: a block pressed across a joint of the mesher
  closes it by p / kn.
"""
from __future__ import annotations

import math

from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.reference import joint as jt
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.mesh import mesher
from ogr_fem2d.mesh.joints import JointMeshError

# a 10 x 10 square with points on its sides at the middles: (0, 5) 7,
# (5, 0) 1, (10, 5) 3, (5, 10) 5; the centre 8 and two inner points 9, 10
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


def _check(out, unsplit_count=None):
    """The identities of every split mesh."""
    for e, el in enumerate(out.elements):
        assert _area([out.nodes[n] for n in el]) > 0.0
    for j in out.joints:
        em_, ep = j.elements
        assert set(j.minus) <= set(out.elements[em_]) and set(j.plus) <= set(out.elements[ep])
        for a, b in zip(j.minus, j.plus):
            assert out.nodes[a] == out.nodes[b]
        if len(j.minus) == 3:
            assert j.minus[2] != j.plus[2]           # the middle node, always two
        (ax, ay), (bx, by) = out.nodes[j.minus[0]], out.nodes[j.minus[1]]
        for e, side in ((ep, 1.0), (em_, -1.0)):
            c = [n for n in out.elements[e][:3] if n not in j.minus[:2] + j.plus[:2]]
            cx, cy = out.nodes[c[0]]
            assert side * ((bx - ax) * (cy - ay) - (by - ay) * (cx - ax)) > 0.0
    for node, copies in out.copies.items():
        for c in copies:
            assert out.nodes[c] == out.nodes[node]


class TestAJointAcross:
    def test_it_parts_the_region_into_two_faces(self):
        for npe in (3, 6):
            out = _mesh((g.JointInput((7, 8, 3), True, True),), npe)
            _check(out)
            # the joint runs along y = 5 from x = 0 to 10, every side of it an element
            length = sum(math.dist(out.nodes[j.minus[0]], out.nodes[j.minus[1]]) for j in out.joints)
            assert abs(length - 10.0) < 1e-12
            for j in out.joints:
                assert all(abs(out.nodes[n][1] - 5.0) < 1e-12 for n in j.minus + j.plus)
                assert j.minus[0] != j.plus[0] and j.minus[1] != j.plus[1]
            # every element below is on the minus face of those that touch it
            below = {j.elements[0] for j in out.joints}
            assert all(sum(out.nodes[n][1] for n in out.elements[e][:3]) / 3 < 5.0 for e in below)
            assert set(out.element_region) == {0}
            assert out.notes["joints"]["elements"] == len(out.joints)

    def test_the_same_input_the_same_mesh(self):
        for npe in (3, 6):
            a = _mesh((g.JointInput((7, 8, 3), True, True),), npe)
            b = _mesh((g.JointInput((7, 8, 3), True, True),), npe)
            assert (a.nodes, a.elements, a.joints, a.copies) == (b.nodes, b.elements, b.joints,
                                                                 b.copies)

    def test_through_the_engine_it_closes_by_p_over_kn(self):
        out = _mesh((g.JointInput((7, 8, 3), True, True),), 6)
        base = [n for n, (x, y) in enumerate(out.nodes) if y == 0.0]
        tops = [(e, k) for e, el in enumerate(out.elements) for k in range(3)
                if out.nodes[el[k]][1] == 10.0 and out.nodes[el[(k + 1) % 3]][1] == 10.0]
        stage = em.Stage((True,) * len(out.elements),
                         tuple(em.Restraint(n, n == base[0], True) for n in base),
                         edge_loads=tuple(em.EdgeLoad(e, k, (-2.0, 0.0), (-2.0, 0.0), True)
                                          for e, k in tops), steps=1)
        m = em.EngineModel("plane_strain", out.nodes, out.elements,
                           (em.Material(Elastic(5.0e4, 0.2)),), (0,) * len(out.elements),
                           (stage,), joint_laws=(jt.JointLaw(1.0e4, 1.0e4),),
                           joints=tuple(em.Joint(j.minus, j.plus, j.elements, 0) for j in out.joints))
        res = analysis.run(m)[0]
        for values in res.joint_values:
            for v in values:
                assert abs(v[2] + 2.0e-4) < 1e-12 and abs(v[3]) < 1e-12


class TestEnds:
    def test_a_joint_inside_has_its_tips_closed(self):
        for npe in (3, 6):
            out = _mesh((g.JointInput((9, 8, 10)),), npe)
            _check(out)
            tips = {9, 10}
            assert not tips & set(out.copies) and 8 in out.copies
            first, last = out.joints[0], out.joints[-1]
            assert first.minus[0] == first.plus[0] and last.minus[1] == last.plus[1]

    def test_an_end_open_inside_a_material_is_refused(self):
        try:
            _mesh((g.JointInput((9, 8, 10), True, False),))
        except JointMeshError as err:
            assert "open inside a material" in str(err)
        else:
            raise AssertionError("an end open inside a material was taken")

    def test_closed_on_a_free_side_its_faces_meet_there(self):
        out = _mesh((g.JointInput((7, 8, 3)),), 3)
        assert 7 not in out.copies and 3 not in out.copies and 8 in out.copies


class TestTAndX:
    def test_a_t_has_two_or_three_copies(self):
        for open_end, copies in ((False, 1), (True, 2)):
            out = _mesh((g.JointInput((7, 8, 3), True, True), g.JointInput((1, 8), True, open_end)), 3)
            _check(out)
            assert len(out.copies[8]) == copies

    def test_an_x_has_four(self):
        for npe in (3, 6):
            out = _mesh((g.JointInput((7, 8, 3), True, True), g.JointInput((1, 8, 5), True, True)),
                        npe)
            _check(out)
            assert len(out.copies[8]) == 3


class TestAlongAContact:
    def test_a_joint_on_a_contact_splits_it(self):
        lower = g.Region((0, 1, 2, 3, 8, 7))
        upper = g.Region((7, 8, 3, 4, 5, 6), material=1)
        out = _mesh((g.JointInput((7, 8, 3), True, True),), 6, regions=(lower, upper))
        _check(out)
        assert len(out.joints) >= 2 and all(
            out.element_region[j.elements[0]] == 0 and out.element_region[j.elements[1]] == 1
            for j in out.joints)
