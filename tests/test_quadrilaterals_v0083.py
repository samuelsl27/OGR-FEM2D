# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.83 (spec 021, part A) — the four- and eight-node quadrilaterals in the
engine, against their source (Zienkiewicz and Taylor 2000, vol. 1) and its
identities:

* **the rule** (Table 9.1, n = 2; Eq. 9.40): the printed abscissa and
  weight; every monomial xi^p eta^q with p, q <= 3 integrated exactly over
  the square, and xi^4 not (so the rule is the one of n = 2);
* **the shapes** (Eqs. 8.22 and 8.23, Fig. 8.10): unity at their node and
  zero at the others; the partition of unity; the derivatives against
  central differences; the polynomials each element holds reproduced
  exactly (1, xi, eta, xi eta for Q4; those and xi^2, eta^2, xi^2 eta,
  xi eta^2 for Q8, the serendipity terms of §8.6);
* **the element**: its area and the volume of its ring (Pappus) exact on a
  distorted straight-sided element; det J of the bilinear map, linear;
* **the patch test** (§10.3-10.4, tests B and C): a patch of distorted
  elements reproduces a linear displacement field and its constant stress,
  in plane strain and in axisymmetry (u_r = a r, u_z = b z, whose stress
  is in equilibrium with no body force), with Q4 and Q8, in the reference
  and in Rust with the same numbers (the NumPy variant is the proof of
  concept's, six-node triangles only and not maintained since spec 002);
* **the singular mode** of the eight-node element with 2 x 2 (Fig. 9.14 and
  Fig. 10.5): one element held by three dofs has a singular stiffness, two
  do not; the four-node element with 2 x 2 does not;
* **the loads**: a uniform traction on a straight side shared 1/2, 1/2 (Q4)
  and 1/6, 2/3, 1/6 (Q8); a uniform body force on a rectangle, 1/4 each
  (Q4), and -1/12 at the corners and 1/3 at the mid-sides (Q8), each the
  integral of its shape function (against a 10-point Gauss product); a
  point found in an element and its local coordinates mapped back;
* **the rules of the input**: one kind per model; a concave or clockwise
  quadrilateral refused; side 3 of a quadrilateral loadable, of a triangle
  not; joints, infinite elements and bolts with quadrilaterals refused
  (D12); a plastic law with them refused until a case validates it (D6).
"""
from __future__ import annotations

import math

import numpy as np

import _variants
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as m
from ogr_fem2d.engine.mesh_structured import rectangle
from ogr_fem2d.engine.reference import element_q4 as q4
from ogr_fem2d.engine.reference import element_q8 as q8
from ogr_fem2d.engine.reference import loads
from ogr_fem2d.engine.reference import quadrature as q
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference import triangle
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb

E, NU = 1000.0, 0.3

# The patch of Zienkiewicz and Taylor's Fig. 10.6 kind: the square [0, 2]^2 in
# four elements around an interior node moved off the centre
PATCH_CORNERS = [(0.0, 0.0), (1.1, 0.0), (2.0, 0.0), (0.0, 0.9), (0.8, 1.2), (2.0, 1.0),
                 (0.0, 2.0), (1.0, 2.0), (2.0, 2.0)]
PATCH_CELLS = [(0, 1, 4, 3), (1, 2, 5, 4), (3, 4, 7, 6), (4, 5, 8, 7)]


def patch(n: int, shift=(0.0, 0.0)):
    """The nodes and elements of the patch with n = 4 or 8 nodes per element
    (mid-side nodes in the middle of the straight sides), moved by
    ``shift``."""
    nodes = [(x + shift[0], y + shift[1]) for x, y in PATCH_CORNERS]
    elements = []
    mid: dict = {}
    for cell in PATCH_CELLS:
        element = list(cell)
        if n == 8:
            for k in range(4):
                a, b = cell[k], cell[(k + 1) % 4]
                key = (min(a, b), max(a, b))
                if key not in mid:
                    mid[key] = len(nodes)
                    nodes.append(tuple(0.5 * (nodes[a][i] + nodes[b][i]) for i in (0, 1)))
                element.append(mid[key])
        elements.append(tuple(element))
    return nodes, elements


def boundary_nodes(nodes) -> list[int]:
    lo_x = min(p[0] for p in nodes)
    hi_x = max(p[0] for p in nodes)
    lo_y = min(p[1] for p in nodes)
    hi_y = max(p[1] for p in nodes)
    return [k for k, (x, y) in enumerate(nodes)
            if abs(x - lo_x) < 1e-12 or abs(x - hi_x) < 1e-12 or abs(y - lo_y) < 1e-12
            or abs(y - hi_y) < 1e-12]


def gauss10_square(f) -> float:
    return sum(wi * wj * f(xi, eta) for xi, wi in loads.GAUSS_LEGENDRE_10
               for eta, wj in loads.GAUSS_LEGENDRE_10)


# ------------------------------------------------------------------ the rule
class TestTheRule:

    def test_the_printed_values(self):
        a, w = q.PRINTED_GAUSS_2
        assert abs(q.GAUSS_ABSCISSA - a) < 5e-16 and w == 1.0
        assert len(q.GAUSS_2X2) == 4 and sum(w for _l, w in q.GAUSS_2X2.points) == 4.0
        # the order of the corners: (-, -), (+, -), (+, +), (-, +)
        signs = [tuple(math.copysign(1.0, c) for c in loc) for loc, _w in q.GAUSS_2X2.points]
        assert signs == list(q4.NODES_L)

    def test_exact_to_degree_three_in_each_direction(self):
        def exact(p):
            return 0.0 if p % 2 else 2.0 / (p + 1)
        for p in range(4):
            for r in range(4):
                got = sum(w * xi ** p * eta ** r for (xi, eta), w in q.GAUSS_2X2.points)
                assert abs(got - exact(p) * exact(r)) < 1e-15, (p, r)
        got = sum(w * xi ** 4 for (xi, _eta), w in q.GAUSS_2X2.points)
        assert abs(got - 2.0 * exact(4)) > 0.1                 # 8/9 against 4/5 x 2

    def test_rule_for_the_quadrilaterals(self):
        for n in (4, 8):
            for a in (q.PLANE_STRAIN, q.AXISYMMETRIC):
                assert q.rule_for(n, a) is q.GAUSS_2X2
        assert m.POINTS_PER_ELEMENT[(8, q.AXISYMMETRIC)] == 4


# ----------------------------------------------------------------- the shapes
SERENDIPITY = [lambda x, y: 1.0, lambda x, y: x, lambda x, y: y, lambda x, y: x * y,
               lambda x, y: x * x, lambda x, y: y * y, lambda x, y: x * x * y,
               lambda x, y: x * y * y]
SAMPLES = [(-0.7, 0.2), (0.3, -0.9), (0.55, 0.61), (0.0, 0.0), (-1.0, 0.4)]


class TestTheShapes:

    def test_delta_and_partition(self):
        for shape in (q4, q8):
            for a, node in enumerate(shape.NODES_L):
                n = shape.shape_functions(*node)
                assert all(abs(v - (1.0 if b == a else 0.0)) < 1e-15 for b, v in enumerate(n))
            for s in SAMPLES:
                assert abs(sum(shape.shape_functions(*s)) - 1.0) < 1e-15
                assert all(abs(sum(d[i] for d in shape.shape_derivatives_local(*s))) < 1e-14
                           for i in (0, 1))

    def test_derivatives_against_differences(self):
        h = 1e-6
        for shape in (q4, q8):
            for xi, eta in SAMPLES:
                d = shape.shape_derivatives_local(xi, eta)
                fx = [(a - b) / (2 * h) for a, b in zip(shape.shape_functions(xi + h, eta),
                                                       shape.shape_functions(xi - h, eta))]
                fy = [(a - b) / (2 * h) for a, b in zip(shape.shape_functions(xi, eta + h),
                                                       shape.shape_functions(xi, eta - h))]
                assert max(abs(d[a][0] - fx[a]) for a in range(len(d))) < 1e-8
                assert max(abs(d[a][1] - fy[a]) for a in range(len(d))) < 1e-8

    def test_the_polynomials_they_hold(self):
        for shape, terms in ((q4, SERENDIPITY[:4]), (q8, SERENDIPITY)):
            for f in terms:
                for s in SAMPLES:
                    got = sum(n * f(*node) for n, node in
                              zip(shape.shape_functions(*s), shape.NODES_L))
                    assert abs(got - f(*s)) < 1e-14
        # and Q4 does not hold xi^2 (it would not be the bilinear element)
        s = (0.5, 0.0)
        got = sum(n * node[0] ** 2 for n, node in zip(q4.shape_functions(*s), q4.NODES_L))
        assert abs(got - 0.25) > 0.5

    def test_the_sides(self):
        assert [loads.side_nodes(8, k) for k in range(4)] == [(0, 4, 1), (1, 5, 2), (2, 6, 3),
                                                              (3, 7, 0)]
        assert [loads.side_nodes(4, k) for k in range(4)] == [(0, 1), (1, 2), (2, 3), (3, 0)]
        assert [loads.side_nodes(6, k) for k in range(3)] == [(0, 3, 1), (1, 4, 2), (2, 5, 0)]


# ---------------------------------------------------------------- the element
QUAD = [(0.2, 0.1), (2.3, -0.2), (2.0, 1.9), (0.4, 1.4)]


def with_mids(corners):
    return list(corners) + [tuple(0.5 * (corners[k][i] + corners[(k + 1) % 4][i]) for i in (0, 1))
                            for k in range(4)]


def shoelace(poly):
    return 0.5 * sum(poly[k][0] * poly[(k + 1) % len(poly)][1]
                     - poly[(k + 1) % len(poly)][0] * poly[k][1] for k in range(len(poly)))


class TestTheElement:

    def test_area_and_ring_volume(self):
        area = shoelace(QUAD)
        cx = sum((QUAD[k][0] + QUAD[(k + 1) % 4][0])
                 * (QUAD[k][0] * QUAD[(k + 1) % 4][1] - QUAD[(k + 1) % 4][0] * QUAD[k][1])
                 for k in range(4)) / (6.0 * area)
        shifted = [(x + 1.0, y) for x, y in QUAD]
        for shape, xy in ((q4, QUAD), (q8, with_mids(QUAD))):
            assert abs(triangle.area(shape, xy, q.GAUSS_2X2) - area) < 1e-14
            moved = [(x + 1.0, y) for x, y in xy]
            vol = triangle.volume(shape, moved, q.GAUSS_2X2)
            assert abs(vol - 2.0 * math.pi * (cx + 1.0) * area) < 1e-12, shifted

    def test_det_j_of_the_bilinear_map_is_linear(self):
        def det(xi, eta):
            return triangle.jacobian(q4, QUAD, xi, eta)[1]
        for xi in (-1.0, -0.3, 0.4, 1.0):
            for eta in (-1.0, 0.2, 1.0):
                bilinear = (det(-1, -1) * (1 - xi) * (1 - eta) + det(1, -1) * (1 + xi) * (1 - eta)
                            + det(1, 1) * (1 + xi) * (1 + eta) + det(-1, 1) * (1 - xi) * (1 + eta)) / 4
                assert abs(det(xi, eta) - bilinear) < 1e-13
        # and without the xi eta term: det(1,1) - det(1,-1) - det(-1,1) + det(-1,-1) = 0
        assert abs(det(1, 1) - det(1, -1) - det(-1, 1) + det(-1, -1)) < 1e-13
        # at a corner it is half the signed area of the triangle there
        tri = 0.5 * ((QUAD[1][0] - QUAD[0][0]) * (QUAD[3][1] - QUAD[0][1])
                     - (QUAD[3][0] - QUAD[0][0]) * (QUAD[1][1] - QUAD[0][1]))
        assert abs(det(-1, -1) - 0.5 * tri) < 1e-14


# ------------------------------------------------------------ the patch test
def linear_field(x, y):
    return 0.001 + 0.002 * x - 0.0015 * y, -0.0005 + 0.001 * x + 0.003 * y


def axisymmetric_field(r, z):
    return 0.002 * r, -0.001 * z


def _elastic_stress(eps):
    """(sigma_xx, sigma_yy, tau_xy) of a plane strain eps = (exx, eyy, gxy)."""
    lam = E * NU / ((1 + NU) * (1 - 2 * NU))
    g = E / (2 * (1 + NU))
    exx, eyy, gxy = eps
    return lam * (exx + eyy) + 2 * g * exx, lam * (exx + eyy) + 2 * g * eyy, g * gxy


def _imposed(nodes, field):
    out = []
    for k in boundary_nodes(nodes):
        u, v = field(*nodes[k])
        out += [m.ImposedDisplacement(k, 0, u), m.ImposedDisplacement(k, 1, v)]
    return tuple(out)


def _run(model, variant=solver.REFERENCE):
    return analysis.run(model, variant)[-1]


class TestThePatch:

    def test_b_plane_strain(self):
        for n in (4, 8):
            nodes, elements = patch(n)
            stage = m.Stage(active=(True,) * 4, imposed=_imposed(nodes, linear_field), steps=1,
                            tolerance=1e-12)
            model = m.EngineModel(m.PLANE_STRAIN, tuple(nodes), tuple(elements),
                                  (m.Material(Elastic(E, NU), 0.0),), (0,) * 4, (stage,))
            out = _run(model)
            for k, xy in enumerate(nodes):
                u, v = linear_field(*xy)
                assert abs(out.displacement[2 * k] - u) < 1e-14 and \
                    abs(out.displacement[2 * k + 1] - v) < 1e-14, (n, k)
            want = _elastic_stress((0.002, 0.003, -0.0015 + 0.001))
            for s in out.stresses:
                assert max(abs(s[0] - want[0]), abs(s[1] - want[1]), abs(s[3] - want[2])) < 1e-11

    def test_b_axisymmetric(self):
        lam = E * NU / ((1 + NU) * (1 - 2 * NU))
        g = E / (2 * (1 + NU))
        er, ez, et = 0.002, -0.001, 0.002
        trace = er + ez + et
        want = (lam * trace + 2 * g * er, lam * trace + 2 * g * ez, lam * trace + 2 * g * et, 0.0)
        for n in (4, 8):
            nodes, elements = patch(n, shift=(1.0, 0.0))       # off the axis, r in [1, 3]
            stage = m.Stage(active=(True,) * 4, imposed=_imposed(nodes, axisymmetric_field),
                            steps=1, tolerance=1e-12)
            model = m.EngineModel(m.AXISYMMETRIC, tuple(nodes), tuple(elements),
                                  (m.Material(Elastic(E, NU), 0.0),), (0,) * 4, (stage,))
            out = _run(model)
            for k, xy in enumerate(nodes):
                u, v = axisymmetric_field(*xy)
                assert abs(out.displacement[2 * k] - u) < 1e-14 and \
                    abs(out.displacement[2 * k + 1] - v) < 1e-14, (n, k)
            for s in out.stresses:
                assert max(abs(a - b) for a, b in zip(s, want)) < 1e-10

    def _test_c(self, n, variant):
        """Test C: the tractions of a constant stress on the boundary, the
        rigid motion held by three dofs; the solution is the linear field
        of that stress (up to the held rigid motion)."""
        sx, sy, txy = 2.0, -1.0, 0.5
        nodes, elements = patch(n)
        mesh_sides = []
        for e, el in enumerate(elements):
            for k in range(4):
                a, b = el[k], el[(k + 1) % 4]
                pa, pb = nodes[a], nodes[b]
                for name, test, normal in (("left", lambda p: abs(p[0]) < 1e-12, (-1, 0)),
                                           ("right", lambda p: abs(p[0] - 2) < 1e-12, (1, 0)),
                                           ("bottom", lambda p: abs(p[1]) < 1e-12, (0, -1)),
                                           ("top", lambda p: abs(p[1] - 2) < 1e-12, (0, 1))):
                    if test(pa) and test(pb):
                        t = (sx * normal[0] + txy * normal[1], txy * normal[0] + sy * normal[1])
                        mesh_sides.append(m.EdgeLoad(e, k, t, t))
        assert len(mesh_sides) == 8
        corner = 0
        right = 2
        stage = m.Stage(active=(True,) * 4, edge_loads=tuple(mesh_sides), steps=1, tolerance=1e-12,
                        restraints=(m.Restraint(corner, True, True), m.Restraint(right, False, True)))
        model = m.EngineModel(m.PLANE_STRAIN, tuple(nodes), tuple(elements),
                              (m.Material(Elastic(E, NU), 0.0),), (0,) * 4, (stage,))
        out = _run(model, variant)
        for s in out.stresses:
            assert max(abs(s[0] - sx), abs(s[1] - sy), abs(s[3] - txy)) < 1e-10, (n, s)
        return out

    def test_c_plane_strain_in_reference_and_rust(self):
        variants = _variants.available()
        assert set(variants) == set(_variants.EXPECTED)
        for n in (4, 8):
            ref = self._test_c(n, variants["reference"])
            for name in ("reference", "rust"):
                variant = variants[name]
                got = self._test_c(n, variant)
                assert max(abs(a - b) for a, b in zip(got.displacement, ref.displacement)) \
                    < 1e-13 * max(map(abs, ref.displacement)), (n, name)

    def test_the_element_moves_the_number(self):
        """Rule 7: the same bent beam with T6, Q4 and Q8 gives three
        different numbers (no element is the others in disguise)."""
        tips = {}
        for n in (6, 4, 8):
            mesh = rectangle([0.0, 2.0, 4.0, 6.0, 8.0], [0.0, 0.5, 1.0], n, "alternate")
            held = [m.Restraint(k, True, True) for k in mesh.boundary["left"]]
            pull = tuple(m.EdgeLoad(e, side, (0.0, -1.0), (0.0, -1.0))
                         for e, side in mesh.boundary_sides["right"])
            stage = m.Stage(active=(True,) * len(mesh.elements), restraints=tuple(held),
                            edge_loads=pull, steps=1, tolerance=1e-9)
            model = m.EngineModel(m.PLANE_STRAIN, tuple(mesh.nodes), tuple(mesh.elements),
                                  (m.Material(Elastic(E, NU), 0.0),), (0,) * len(mesh.elements),
                                  (stage,))
            out = _run(model)
            tips[n] = min(out.displacement[1::2])
        assert len({round(v, 12) for v in tips.values()}) == 3, tips


# ------------------------------------------------------- the singular mode
def _free_rank(nodes, elements, held_dofs):
    model = solver.Model([tuple(p) for p in nodes], [tuple(e) for e in elements],
                         [Elastic(E, NU)] * len(elements), frozenset(held_dofs), m.PLANE_STRAIN)
    k = solver.stiffness(model).toarray()
    free = [d for d in range(k.shape[0]) if d not in held_dofs]
    kf = k[np.ix_(free, free)]
    return np.linalg.matrix_rank(kf, tol=1e-9 * np.abs(kf).max()), len(free)


class TestTheSingularMode:

    def test_one_q8_alone_is_singular_and_two_are_not(self):
        one = with_mids([(0, 0), (2, 0), (2, 2), (0, 2)])
        rank, n = _free_rank(one, [tuple(range(8))], {0, 1, 3})
        assert n == 13 and rank == 12                   # Fig. 9.14 (a): 13 > 12
        nodes = [(0, 0), (2, 0), (4, 0), (0, 2), (2, 2), (4, 2),
                 (1, 0), (3, 0), (2, 1), (4, 1), (1, 2), (3, 2), (0, 1)]
        elements = [(0, 1, 4, 3, 6, 8, 10, 12), (1, 2, 5, 4, 7, 9, 11, 8)]
        rank, n = _free_rank(nodes, elements, {0, 1, 3})
        assert n == 23 and rank == 23                   # Fig. 9.14 (b): 23 < 24

    def test_one_q4_is_not(self):
        rank, n = _free_rank([(0, 0), (2, 0), (2, 2), (0, 2)], [(0, 1, 2, 3)], {0, 1, 3})
        assert n == 5 and rank == 5


# ------------------------------------------------------------------ the loads
class TestTheLoads:

    def test_a_uniform_traction_on_a_side(self):
        a, b = (0.0, 0.0), (3.0, 4.0)
        mid = (1.5, 2.0)
        f2 = loads.edge_forces([a, b], (1.0, 2.0), (1.0, 2.0))
        f3 = loads.edge_forces([a, mid, b], (1.0, 2.0), (1.0, 2.0))
        for f, shares in ((f2, (0.5, 0.5)), (f3, (1 / 6, 2 / 3, 1 / 6))):
            for (fx, fy), share in zip(f, shares):
                assert abs(fx - 5.0 * share) < 1e-13 and abs(fy - 10.0 * share) < 1e-13

    def test_a_body_force_on_a_rectangle(self):
        rect = [(0.0, 0.0), (3.0, 0.0), (3.0, 2.0), (0.0, 2.0)]
        total = 6.0 * 10.0
        for shape, xy in ((q4, rect), (q8, with_mids(rect))):
            got = loads.body_forces(shape, xy, (0.0, -10.0), q.GAUSS_2X2)
            for a, (fx, fy) in enumerate(got):
                exact = gauss10_square(lambda xi, eta, a=a: shape.shape_functions(xi, eta)[a]) * 1.5
                assert abs(fy + 10.0 * exact) < 1e-12 and fx == 0.0
            shares = [-fy / total for _fx, fy in got]
            if shape is q4:
                assert all(abs(s - 0.25) < 1e-14 for s in shares)
            else:
                assert all(abs(s + 1 / 12) < 1e-14 for s in shares[:4])
                assert all(abs(s - 1 / 3) < 1e-14 for s in shares[4:])

    def test_a_point_in_a_distorted_element(self):
        corners = [(0.0, 0.0), (2.0, 0.3), (2.4, 2.0), (-0.2, 1.7)]
        xy8 = with_mids(corners)
        xy8[5] = (2.35, 1.1)                            # a curved side
        for shape, xy in ((q4, corners), (q8, xy8)):
            for loc in ((0.3, -0.6), (-0.9, 0.95), (0.0, 0.0)):
                n = shape.shape_functions(*loc)
                x = sum(n[a] * xy[a][0] for a in range(len(n)))
                y = sum(n[a] * xy[a][1] for a in range(len(n)))
                back = loads.local_coordinates(shape, xy, x, y)
                assert max(abs(u - v) for u, v in zip(back, loc)) < 1e-12
            try:
                loads.local_coordinates(shape, xy, 5.0, 5.0)
            except ValueError as err:
                assert "local coordinates" in str(err)
            else:
                raise AssertionError("a point outside was found inside")


# ---------------------------------------------------------- the input's rules
def _model(nodes, elements, law=None, **kw):
    stage = m.Stage(active=(True,) * len(elements),
                    restraints=(m.Restraint(0, True, True),), **kw.pop("stage", {}))
    return m.EngineModel(m.PLANE_STRAIN, tuple(nodes), tuple(elements),
                         (m.Material(law or Elastic(E, NU), 0.0),), (0,) * len(elements),
                         (stage,), **kw)


def _rules(model):
    return {p.rule for p in m.problems(model)}


class TestTheRules:

    def test_one_kind_per_model(self):
        nodes = [(0, 0), (1, 0), (1, 1), (0, 1), (2, 0)]
        assert not m.problems(_model(nodes[:4], [(0, 1, 2, 3)]))
        mixed = _model(nodes, [(0, 1, 2, 3), (1, 4, 2)])
        assert "element_kind" in _rules(mixed)

    def test_concave_and_clockwise(self):
        concave = [(0, 0), (2, 0), (0.5, 0.5), (0, 2)]
        assert "degenerate_element" in _rules(_model(concave, [(0, 1, 2, 3)]))
        square = [(0, 0), (1, 0), (1, 1), (0, 1)]
        assert "degenerate_element" in _rules(_model(square, [(0, 3, 2, 1)]))
        assert "degenerate_element" not in _rules(_model(square, [(0, 1, 2, 3)]))

    def test_side_three(self):
        square = [(0, 0), (1, 0), (1, 1), (0, 1)]
        ok = _model(square, [(0, 1, 2, 3)],
                    stage={"edge_loads": (m.EdgeLoad(0, 3, (1.0, 0.0), (1.0, 0.0)),)})
        assert "side" not in _rules(ok)
        bad = _model(square, [(0, 1, 2, 3)],
                     stage={"edge_loads": (m.EdgeLoad(0, 4, (1.0, 0.0), (1.0, 0.0)),)})
        assert "side" in _rules(bad)
        tri = _model(square[:3], [(0, 1, 2)],
                     stage={"edge_loads": (m.EdgeLoad(0, 3, (1.0, 0.0), (1.0, 0.0)),)})
        assert "side" in _rules(tri)

    def test_what_is_refused_with_quadrilaterals(self):
        square = [(0, 0), (1, 0), (1, 1), (0, 1)]
        from ogr_fem2d.engine.reference import joint as jt
        law = jt.JointLaw(100.0, 10.0)
        joint = m.Joint((0, 1), (0, 1), (0, 0), 0)
        got = m.problems(_model(square, [(0, 1, 2, 3)], joint_laws=(law,), joints=(joint,)))
        assert any(p.rule == "joint" and "quadrilaterals" in p.message for p in got)
        inf = m.problems(_model(square, [(0, 1, 2, 3)], infinites=(m.Infinite((0, 1), 0),),
                                infinite_pole=(0.5, 0.5)))
        assert any(p.rule == "infinite" and "quadrilaterals" in p.message for p in inf)

    def test_plasticity_where_a_case_validates_it(self):
        """Mohr-Coulomb with Q4 and Q8 in plane strain since part E (cases
        058 and 059) and with Q8 in axisymmetry (060); in axisymmetry with
        Q4, and the other laws with either, not (D6)."""
        from ogr_fem2d.engine.reference.drucker_prager import DruckerPrager
        square = [(0, 0), (1, 0), (1, 1), (0, 1)]
        eight = with_mids([(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
        mc_law = MohrCoulomb(E, NU, 1.0, 0.5, 0.0)
        assert "plasticity_not_validated" not in _rules(_model(square, [(0, 1, 2, 3)], mc_law))
        assert "plasticity_not_validated" not in _rules(_model(eight, [tuple(range(8))], mc_law))
        axi = _model([(1, 0), (2, 0), (2, 1), (1, 1)], [(0, 1, 2, 3)], mc_law)
        axi = m.EngineModel(m.AXISYMMETRIC, axi.nodes, axi.elements, axi.materials,
                            axi.element_material, axi.stages)
        assert "plasticity_not_validated" in _rules(axi)
        axi8 = m.EngineModel(m.AXISYMMETRIC, tuple((x + 1.0, y) for x, y in eight),
                             (tuple(range(8)),), axi.materials, (0,), axi.stages)
        assert "plasticity_not_validated" not in _rules(axi8)
        dp = DruckerPrager(E, NU, 1.0, 0.5, 0.0)
        assert "plasticity_not_validated" in _rules(_model(eight, [tuple(range(8))], dp))


# ------------------------------------------------- the meshes of the engine
def _sides(elements, corners=4):
    out: dict = {}
    for e, el in enumerate(elements):
        for k in range(corners):
            a, b = el[k], el[(k + 1) % corners]
            mid = el[corners + k] if len(el) == 2 * corners else None
            out.setdefault((min(a, b), max(a, b)), []).append((e, mid))
    return out


class TestTheMeshesOfTheEngine:

    def test_the_rectangle(self):
        from ogr_fem2d.engine.mesh_structured import graded
        xs = graded(0.0, 1.0, 3, 1.0) + graded(1.0, 5.0, 4, 1.4)[1:]
        ys = graded(-3.0, 0.0, 4, 0.7)
        for n, shape in ((4, q4), (8, q8)):
            mesh = rectangle(xs, ys, n)
            assert len(mesh.elements) == 7 * 4 and all(len(e) == n for e in mesh.elements)
            assert sorted({k for e in mesh.elements for k in e}) == list(range(len(mesh.nodes)))
            area = sum(triangle.area(shape, [mesh.nodes[k] for k in e], q.GAUSS_2X2)
                       for e in mesh.elements)
            assert abs(area - 5.0 * 3.0) < 1e-12
            for e in mesh.elements:
                xy = [mesh.nodes[k] for k in e]
                assert all(triangle.jacobian(shape, xy, *loc)[1] > 0 for loc, _w in q.GAUSS_2X2.points)
            for key, users in _sides(mesh.elements).items():
                assert len(users) in (1, 2) and len({mid for _e, mid in users}) == 1
            top = sum(math.dist(*(mesh.nodes[mesh.elements[e][k]] for k in (s, (s + 1) % 4)))
                      for e, s in mesh.boundary_sides["top"])
            assert abs(top - 5.0) < 1e-12 and len(mesh.boundary_sides["top"]) == 7
            assert mesh.boundary["top"] == sorted(mesh.boundary["top"],
                                                  key=lambda k: mesh.nodes[k][0])

    def test_the_quarter_annulus(self):
        from ogr_fem2d.engine.mesh_radial import quarter_annulus
        for n, shape in ((4, q4), (8, q8)):
            mesh = quarter_annulus(1.0, 5.0, 4, 6, 1.2, n)
            six = quarter_annulus(1.0, 5.0, 4, 6, 1.2, 6)
            assert len(mesh.elements) == 24
            area = sum(triangle.area(shape, [mesh.nodes[k] for k in e], q.GAUSS_2X2)
                       for e in mesh.elements)
            if n == 8:
                # the same parabolic arcs as the six-node triangles (whose
                # area is Archimedes', tests/test_mesh_radial_v001.py)
                from ogr_fem2d.engine.reference import element_t6 as t6
                want = sum(t6.area([six.nodes[k] for k in e]) for e in six.elements)
            else:
                want = sum(shoelace([mesh.nodes[k] for k in e]) for e in mesh.elements)
            assert abs(area - want) < 1e-12
            for lists in (mesh.hole, mesh.outer):
                r = [math.hypot(*mesh.nodes[k]) for k in lists]
                assert max(abs(v - r[0]) for v in r) < 1e-14
            assert len(mesh.hole) == (13 if n == 8 else 7)
            for e in mesh.elements:
                xy = [mesh.nodes[k] for k in e]
                assert all(triangle.jacobian(shape, xy, *loc)[1] > 0 for loc in shape.NODES_L)

    def test_kirsch_with_eight_nodes_converges(self):
        """A check, not case 057: the hole of case 001 with Q8 on the same
        family of quarter annuli comes closer to Kirsch as it is refined."""
        import _hole
        errors = []
        for n_r, n_t, g in ((4, 2, 1.69 ** 0.5), (8, 4, 1.69 ** 0.25), (16, 8, 1.69 ** 0.125)):
            mesh, result = _hole.excavate(100.0, n_r, n_t, g, Elastic(10000.0, 0.2), 1, 1e-10,
                                          5, nodes_per_element=8)
            u = max(abs(_hole.radial_inward(mesh, result, k) / 0.0036 - 1.0) for k in mesh.hole)
            errors.append(u)
        assert errors[0] > errors[1] > errors[2] and errors[2] < 0.01, errors
