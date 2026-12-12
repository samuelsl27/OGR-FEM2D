# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.84 (spec 021, part B) — the mapped mesh (mesh/mapped.py), the radial
mesh with quadrilaterals and the checks of a quadrilateral, against the
blending functions of Zienkiewicz and Taylor (2000), §9.12, Eqs.
(9.45)-(9.49), and their identities:

* **the bilinear map**: on a region of four straight sides with the same
  divisions on opposite sides, Eq. (9.49) is the bilinear map of the
  corners (Eqs. 9.45-9.48 with straight sides); every node of the outline
  is given back exactly;
* **the arcs**: the nodes of an arc on its circle, the mid-side nodes of
  the eight-node elements on it too; the area of the elements is that of
  the six-node triangles on the same nodes (the same parabolic sides);
* **conforming**: two regions share the nodes of their side, the mesh has
  no hanging node and every element det J > 0;
* **the divisions**: a row of blocks takes the largest of its chain; a
  forced one wins; two forced ones that differ are refused; a T-junction
  (a side of two segments opposite one of one) is resolved; sides that
  cannot agree are refused with the region and its sides;
* **what a mapped mesh refuses**: a region of five corners or with a hole;
  quadrilaterals in a graded or uniform mesh; windows, B, boundary nodes;
  no size; joints with quadrilaterals, and inside a region;
* **triangles**: every cell cut by its shorter diagonal; a joint along the
  side of two blocks is split as in the other meshes;
* **the same input, the same mesh**; step 1 (``discretize``) gives the
  divisions the mesh has;
* **the radial mesh** with four and eight nodes: one element per cell, its
  arcs on the circles, its area that of the six-node one;
* **the checks**: a concave four-node element and an eight-node one with a
  mid-side node out of the middle half are rejected (det J <= 0); the
  minimum det J of the four-node element is at a corner.
"""
from __future__ import annotations

import math

from ogr_fem2d.engine.reference import element_q4 as q4
from ogr_fem2d.engine.reference import element_q8 as q8
from ogr_fem2d.engine.reference import element_t6 as t6
from ogr_fem2d.engine.reference import quadrature as q
from ogr_fem2d.engine.reference import triangle
from ogr_fem2d.mesh import checks, discretize, mesher
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.mesh import radial

PS = "plane_strain"


def mapped(points, regions, segments=(), npe=4, size=0.25, **kw):
    return g.MeshInput(PS, tuple(points), tuple(regions), tuple(segments),
                       g.MeshSettings(kind=g.MAPPED, nodes_per_element=npe, size=size, **kw),
                       kw.pop("joints", ()))


def div(mesh, a, b, key="divisions"):
    """The divisions of the segment between points a and b, whichever way
    the mesh names it."""
    got = dict(mesh.notes[key])
    return got.get(f"segment {a}-{b}", got.get(f"segment {b}-{a}"))


def rules(m):
    try:
        mesher.mesh(m)
    except (g.MeshInputError, checks.MeshError) as err:
        return {p.rule for p in err.problems}
    return set()


QUAD = ((0.0, 0.0), (3.0, 0.4), (2.6, 2.0), (0.3, 1.7))


class TestTheMap:

    def test_a_straight_region_is_the_bilinear_map(self):
        m = mapped(QUAD, [g.Region((0, 1, 2, 3))],
                   [g.SegmentSpec(0, 1, divisions=5), g.SegmentSpec(2, 3, divisions=5),
                    g.SegmentSpec(1, 2, divisions=3), g.SegmentSpec(3, 0, divisions=3)])
        mesh = mesher.mesh(m)
        assert len(mesh.elements) == 15 and len(mesh.nodes) == 24
        c = [QUAD[k] for k in range(4)]
        want = []
        for j in range(4):
            for i in range(6):
                u, v = i / 5, j / 3
                want.append(tuple((1 - u) * (1 - v) * c[0][d] + u * (1 - v) * c[1][d]
                                  + u * v * c[2][d] + (1 - u) * v * c[3][d] for d in (0, 1)))
        got = sorted(mesh.nodes)
        for p, w in zip(got, sorted(want)):
            assert math.dist(p, w) < 1e-14
        # the outline's own nodes: the input points first, untouched
        assert mesh.nodes[:4] == QUAD

    def test_arcs_and_their_area(self):
        pts = ((1.0, 0.0), (2.0, 0.0), (0.0, 2.0), (0.0, 1.0))
        segs = [g.SegmentSpec(1, 2, arc=g.Arc((0.0, 0.0))), g.SegmentSpec(3, 0, arc=g.Arc((0.0, 0.0)))]
        eight = mesher.mesh(mapped(pts, [g.Region((0, 1, 2, 3))], segs, npe=8, size=0.2))
        six = mesher.mesh(mapped(pts, [g.Region((0, 1, 2, 3))], segs, npe=6, size=0.2))
        for mesh in (eight, six):
            for name, r in (("segment 1-2", 2.0), ("segment 3-0", 1.0)):
                b = mesh.boundary(name)
                for k in b.nodes + b.mids:
                    assert abs(math.hypot(*mesh.nodes[k]) - r) < 1e-14
        a8 = sum(triangle.area(q8, [eight.nodes[k] for k in e], q.GAUSS_2X2) for e in eight.elements)
        a6 = sum(t6.area([six.nodes[k] for k in e]) for e in six.elements)
        assert abs(a8 - a6) < 1e-13
        assert abs(a8 - 0.75 * math.pi) < 1e-5            # the parabolas' sagitta
        assert eight.notes["divisions"] == six.notes["divisions"]

    def test_two_regions_share_their_side(self):
        pts = ((0, 0), (1, 0), (2, 0), (2, 1), (1, 1), (0, 1))
        for npe in (4, 8, 3, 6):
            mesh = mesher.mesh(mapped(pts, [g.Region((0, 1, 4, 5), (), 0), g.Region((1, 2, 3, 4), (), 1)],
                                      npe=npe))
            topo = checks.topology(mesh.nodes, mesh.elements)
            assert not topo.hanging and not topo.over_shared and topo.components == 1
            assert topo.holes == 0
            shared = mesh.boundary("segment 1-4")
            assert len(shared.sides[0]) == 2                     # a side of both regions
            assert set(mesh.element_material) == {0, 1}


class TestTheDivisions:

    def test_a_row_takes_the_largest(self):
        pts = ((0, 0), (1, 0), (2, 0), (3, 0), (3, 1), (2, 1), (1, 1), (0, 1))
        regions = [g.Region((0, 1, 6, 7)), g.Region((1, 2, 5, 6)), g.Region((2, 3, 4, 5))]
        segs = [g.SegmentSpec(2, 5, divisions=7)]
        mesh = mesher.mesh(mapped(pts, regions, segs, size=0.5))
        assert div(mesh, 0, 7) == div(mesh, 1, 6) == div(mesh, 2, 5) == div(mesh, 3, 4) == 7
        assert div(mesh, 0, 7, "divisions_asked") == 2 and div(mesh, 2, 5, "divisions_asked") == 7

    def test_opposite_sides_of_different_lengths(self):
        # a trapezoid: its left side asks for 4 divisions, its right one 8
        pts = ((0, 0), (1, 0), (1, 2), (0, 1))
        mesh = mesher.mesh(mapped(pts, [g.Region((0, 1, 2, 3))], size=0.25))
        assert div(mesh, 3, 0, "divisions_asked") == 4 and div(mesh, 1, 2, "divisions_asked") == 8
        assert div(mesh, 3, 0) == div(mesh, 1, 2) == 8

    def test_two_forced_that_differ(self):
        pts = ((0, 0), (1, 0), (1, 1), (0, 1))
        segs = [g.SegmentSpec(0, 1, divisions=3), g.SegmentSpec(2, 3, divisions=4)]
        assert "mapped_divisions" in rules(mapped(pts, [g.Region((0, 1, 2, 3))], segs))

    def test_a_t_junction(self):
        pts = ((0, 0), (1, 0), (1, 1), (1, 2), (0, 2), (2, 0), (2, 1), (2, 2))
        regions = [g.Region((0, 1, 2, 3, 4)), g.Region((1, 5, 6, 2)), g.Region((2, 6, 7, 3))]
        mesh = mesher.mesh(mapped(pts, regions, size=0.3))
        assert div(mesh, 4, 0) == div(mesh, 1, 2) + div(mesh, 2, 3) == 8
        corners = {r["region"]: r["corners"] for r in mesh.notes["regions"]}
        assert corners[0] == (0, 1, 3, 4)                         # point 2 is no corner

    def test_sides_that_cannot_agree(self):
        pts = ((0, 0), (1, 0), (1, 1), (1, 2), (0, 2), (2, 0), (2, 1), (2, 2))
        regions = [g.Region((0, 1, 2, 3, 4)), g.Region((1, 5, 6, 2)), g.Region((2, 6, 7, 3))]
        segs = [g.SegmentSpec(4, 0, divisions=5), g.SegmentSpec(1, 2, divisions=2),
                g.SegmentSpec(2, 3, divisions=2)]
        try:
            mesher.mesh(mapped(pts, regions, segs, size=0.3))
        except g.MeshInputError as err:
            assert any(p.rule == "mapped_divisions" and p.where == "region 0" for p in err.problems)
        else:
            raise AssertionError("opposite sides of 5 and 4 divisions were meshed")

    def test_step_one_gives_the_divisions_of_the_mesh(self):
        pts = ((0, 0), (1, 0), (2, 0), (2, 1), (1, 1), (0, 1))
        m = mapped(pts, [g.Region((0, 1, 4, 5)), g.Region((1, 2, 3, 4))],
                   [g.SegmentSpec(1, 2, divisions=6)], size=0.4)
        disc = discretize.discretize(m)
        mesh = mesher.mesh(m)
        assert tuple((f"segment {d.segment.a}-{d.segment.b}", d.divisions)
                     for d in disc.segments) == mesh.notes["divisions"]
        assert div(mesh, 3, 4) == 6 and div(mesh, 4, 5) == 3


class TestWhatIsRefused:

    def test_corners_and_holes(self):
        five = ((0, 0), (2, 0), (2, 1), (1, 1.5), (0, 1))
        assert "mapped_region" in rules(mapped(five, [g.Region((0, 1, 2, 3, 4))]))
        pts = ((0, 0), (4, 0), (4, 4), (0, 4), (1, 1), (1, 2), (2, 2), (2, 1))
        holed = [g.Region((0, 1, 2, 3), ((4, 5, 6, 7),), 0), g.Region((4, 7, 6, 5), (), 0)]
        assert "mapped_region" in rules(mapped(pts, holed))

    def test_settings(self):
        pts = ((0, 0), (1, 0), (1, 1), (0, 1))
        region = [g.Region((0, 1, 2, 3))]
        for kind in (g.GRADED, g.UNIFORM):
            for npe in (4, 8):
                st = g.MeshSettings(kind=kind, nodes_per_element=npe, size=0.5,
                                    boundary_nodes=8 if kind == g.GRADED else None)
                if kind == g.GRADED:
                    st = g.MeshSettings(kind=kind, nodes_per_element=npe, boundary_nodes=8)
                assert "element_kind" in rules(g.MeshInput(PS, pts, tuple(region), (), st))
        assert "window" in rules(mapped(pts, region, windows=(g.Window(((0, 0), (1, 0), (1, 1)), 0.1),)))
        assert "quality_bound" in rules(mapped(pts, region, quality_bound=2.0))
        assert "graded_nodes" in rules(mapped(pts, region, boundary_nodes=5))
        assert "uniform_size" in rules(mapped(pts, region, size=None))
        forced = [g.SegmentSpec(a, (a + 1) % 4, divisions=2) for a in range(4)]
        assert not rules(mapped(pts, region, forced, size=None))

    def test_joints(self):
        pts = ((0, 0), (1, 0), (2, 0), (2, 1), (1, 1), (0, 1), (0.5, 0.2), (0.5, 0.8))
        regions = [g.Region((0, 1, 4, 5)), g.Region((1, 2, 3, 4))]
        along = (g.JointInput((1, 4)),)
        assert "joint" in rules(g.MeshInput(PS, pts[:6], tuple(regions), (),
                                            g.MeshSettings(kind=g.MAPPED, nodes_per_element=8, size=0.25),
                                            along))
        inside = (g.JointInput((6, 7)),)
        assert "joint" in rules(g.MeshInput(PS, pts, tuple(regions), (),
                                            g.MeshSettings(kind=g.MAPPED, nodes_per_element=6, size=0.25),
                                            inside))
        mesh = mesher.mesh(g.MeshInput(PS, pts[:6], tuple(regions), (),
                                       g.MeshSettings(kind=g.MAPPED, nodes_per_element=6, size=0.25),
                                       along))
        assert mesh.notes["joints"]["elements"] == 4 and len(mesh.joints) == 4


class TestTriangles:

    def test_the_shorter_diagonal(self):
        # a sheared cell: the diagonal 1-3 is the shorter one
        pts = ((0, 0), (2, 0), (3, 1), (1, 1))
        segs = [g.SegmentSpec(a, (a + 1) % 4, divisions=1) for a in range(4)]
        mesh = mesher.mesh(mapped(pts, [g.Region((0, 1, 2, 3))], segs, npe=3, size=None))
        assert sorted(tuple(sorted(e)) for e in mesh.elements) == [(0, 1, 3), (1, 2, 3)]

    def test_the_same_input_the_same_mesh(self):
        pts = ((1.0, 0.0), (2.0, 0.0), (0.0, 2.0), (0.0, 1.0))
        segs = [g.SegmentSpec(1, 2, arc=g.Arc((0.0, 0.0)))]
        a = mesher.mesh(mapped(pts, [g.Region((0, 1, 2, 3))], segs, npe=6, size=0.3))
        b = mesher.mesh(mapped(pts, [g.Region((0, 1, 2, 3))], segs, npe=6, size=0.3))
        assert a.nodes == b.nodes and a.elements == b.elements


class TestTheRadialMesh:

    def test_four_and_eight_nodes(self):
        six = radial.radial_mesh(radial.RadialSettings(1.0, 5.0, 12, 4, 1.3, 6))
        for npe, shape in ((4, q4), (8, q8)):
            mesh = radial.radial_mesh(radial.RadialSettings(1.0, 5.0, 12, 4, 1.3, npe))
            assert len(mesh.elements) == 48 and all(len(e) == npe for e in mesh.elements)
            for name, r in (("hole", 1.0), ("outer", 5.0)):
                b = mesh.boundary(name)
                assert all(abs(math.hypot(*mesh.nodes[k]) - r) < 1e-14 for k in b.nodes + b.mids)
            if npe == 8:
                area = sum(triangle.area(q8, [mesh.nodes[k] for k in e], q.GAUSS_2X2)
                           for e in mesh.elements)
                want = sum(t6.area([six.nodes[k] for k in e]) for e in six.elements)
                assert abs(area - want) < 1e-12
        try:
            radial.radial_mesh(radial.RadialSettings(1.0, 5.0, 12, 4, 1.3, 5))
        except g.MeshInputError as err:
            assert err.problems[0].rule == "element_kind"
        else:
            raise AssertionError("a radial mesh of five-node elements")


class TestTheChecks:

    def test_a_concave_quadrilateral(self):
        concave = [(0.0, 0.0), (2.0, 0.0), (0.6, 0.6), (0.0, 2.0)]
        found = checks.element_problems(concave, [(0, 1, 2, 3)], PS)
        assert found and found[0].rule == "jacobian" and "parent square" in found[0].message
        value, where = checks.minimum_det(concave)
        assert where == (1.0, 1.0) and value == min(
            triangle.jacobian(q4, concave, *c)[1] for c in q4.NODES_L)

    def test_the_sampled_minimum_of_an_eight_node_element(self):
        # a trapezoid: det J is least at its short side, at the corners
        corners = [(0.0, 0.0), (2.0, 0.0), (1.5, 1.0), (0.5, 1.0)]
        xy = corners + [tuple(0.5 * (corners[k][i] + corners[(k + 1) % 4][i]) for i in (0, 1))
                        for k in range(4)]
        value, _where = checks.minimum_det(xy)
        at_centre = triangle.jacobian(q8, xy, 0.0, 0.0)[1]
        at_nodes = min(triangle.jacobian(q8, xy, *c)[1] for c in q8.NODES_L)
        assert value <= at_nodes < at_centre

    def test_a_mid_side_node_out_of_the_middle_half(self):
        square = [(0.0, 0.0), (2.0, 0.0), (2.0, 2.0), (0.0, 2.0)]
        good = square + [(1.0, 0.0), (2.0, 1.0), (1.0, 2.0), (0.0, 1.0)]
        assert not checks.element_problems(good, [tuple(range(8))], PS)
        bad = list(good)
        bad[4] = (1.6, 0.0)                     # at 0.8 of its side: outside the middle half
        found = checks.element_problems(bad, [tuple(range(8))], PS)
        assert found and "sampled" in found[0].message
