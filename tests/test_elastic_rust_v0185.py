# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.185 (spec 038, part C; D10, D13) — the elastic stiffness in Rust.

Invariants protected:

* **the identity** (RF-7): K assembled by the Rust variant is that of the
  reference, element by element in Python, to 1e-12 of its largest entry and
  with the same entries in the same order, for T3, T6, Q4 and Q8 with sides
  that are not parallel, in plane strain and in axisymmetry, with two
  materials, one law per point (spec 020, D12), the anisotropic elasticity
  (spec 022), an element cut by an XFEM joint (spec 031) and beams, bolts
  and the rest after the elements as they were;
* **it is the one a stage uses**: a stage solved with Rust asks the variant
  for it, and does not go element by element through Python.

Mutations: a weight left out; D transposed (the anisotropic one, turned, is
symmetric: with a D that is not, by hand); the blocks of a cut element
joined.
"""
from __future__ import annotations

import math

import numpy as np

from ogr_fem2d.engine import model as m
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import anisotropic as an
from ogr_fem2d.engine.reference import solver, triangle
from ogr_fem2d.engine.reference.elastic import Elastic
from test_quadrilaterals_v0083 import patch

SOFT, HARD = Elastic(1.0e4, 0.3), Elastic(7.0e5, 0.18)


def _mesh(n: int, analysis: str):
    """A patch of elements of n nodes with sides that are not parallel, off
    the axis."""
    if n in (4, 8):
        return patch(n, (0.5, 0.0))
    nodes, cells = patch(4, (0.5, 0.0))
    elements, mid = [], {}
    for a, b, c, d in cells:
        for tri in ((a, b, c), (a, c, d)):
            element = list(tri)
            if n == 6:
                for i in range(3):
                    p, q = tri[i], tri[(i + 1) % 3]
                    key = (min(p, q), max(p, q))
                    if key not in mid:
                        mid[key] = len(nodes)
                        nodes.append(tuple(0.5 * (nodes[p][k] + nodes[q][k]) for k in (0, 1)))
                    element.append(mid[key])
            elements.append(tuple(element))
    return nodes, elements


def _both(model):
    g = solver.geometry(model, solver.integration_points(model))
    return solver.stiffness(model), solver.stiffness(model, RUST, g)


def _same(model, what):
    ref, rust = _both(model)
    assert np.array_equal(ref.row, rust.row) and np.array_equal(ref.col, rust.col), what
    worst = np.abs(ref.data - rust.data).max() / np.abs(ref.data).max()
    assert worst < 1e-12, (what, worst)
    return ref


class TestTheIdentity:
    def test_every_element_in_both_analyses(self):
        for n in (3, 4, 6, 8):
            for analysis in (m.PLANE_STRAIN, m.AXISYMMETRIC):
                nodes, elements = _mesh(n, analysis)
                laws = [SOFT if e % 2 else HARD for e in range(len(elements))]
                model = solver.Model(nodes, elements, laws, frozenset(), analysis)
                k = _same(model, (n, analysis)).tocsr()
                assert abs(k - k.T).max() < 1e-9 * abs(k).max()

    def test_one_law_per_point_and_the_anisotropic_one(self):
        turned = an.Anisotropic(4.0e4, 1.0e4, 4.0e4, 0.25, 0.2, 0.25, 6.0e3, math.radians(25.0))
        for n in (6, 8):
            nodes, elements = _mesh(n, m.PLANE_STRAIN)
            base = [SOFT] * len(elements)
            per = solver.points_per_element(solver.Model(nodes, elements, base, frozenset()))
            at = tuple((SOFT, HARD, turned)[i % 3] for i in range(per * len(elements)))
            model = solver.Model(nodes, elements, base, frozenset(), m.PLANE_STRAIN,
                                 point_laws=at)
            _same(model, n)

    def test_a_cut_element(self):
        nodes, elements = _mesh(6, m.PLANE_STRAIN)
        n0 = len(nodes)
        copies = tuple(range(n0, n0 + 6))
        nodes = nodes + [nodes[k] for k in elements[2]]
        points = [((0.6, 0.2, 0.2), 0.3), ((0.2, 0.6, 0.2), 0.3), ((0.2, 0.2, 0.6), 0.4)]
        cut = [None] * len(elements)
        cut[2] = tuple((elements[2] if i < 2 else copies, local, w)
                       for i, (local, w) in enumerate(points))
        model = solver.Model(nodes, elements, [SOFT] * len(elements), frozenset(),
                             m.PLANE_STRAIN, cut=tuple(cut))
        k = _same(model, "cut").toarray()
        # the two parts do not touch: no stiffness between the copies and the element
        own = [2 * n for n in elements[2]]
        assert np.all(k[np.ix_(own, [2 * n for n in copies])] == 0.0)
        assert np.abs(k[np.ix_([2 * n for n in copies], [2 * n for n in copies])]).max() > 0.0

    def test_a_matrix_that_is_not_symmetric_is_not_turned(self):
        nodes, elements = _mesh(6, m.PLANE_STRAIN)
        model = solver.Model(nodes, elements, [SOFT] * len(elements), frozenset())
        g = solver.geometry(model, solver.integration_points(model))
        d = np.array([[3.0, 1.0, 0.5], [2.0, 4.0, 0.1], [0.0, 0.7, 1.5]])
        shape, rule = solver.element_kind(model)
        got = RUST.elastic_stiffness(g, np.zeros(len(g.element), int), d[None],
                                     np.asarray(g.element), len(elements))
        for e, element in enumerate(elements):
            want = triangle.stiffness(shape, [nodes[k] for k in element], d.tolist(), rule)
            assert np.abs(got[e] - np.ravel(want)).max() < 1e-13 * np.abs(want).max()

    def test_a_matrix_of_another_size_is_refused(self):
        nodes, elements = _mesh(6, m.PLANE_STRAIN)
        model = solver.Model(nodes, elements, [SOFT] * len(elements), frozenset())
        g = solver.geometry(model, solver.integration_points(model))
        for shape in ((1, 3, 4), (1, 4, 3), (1, 4, 4)):
            try:
                RUST.elastic_stiffness(g, np.zeros(len(g.element), int), np.ones(shape),
                                       np.asarray(g.element), len(elements))
            except ValueError as err:
                assert "3 x 3 in plane strain" in str(err), err
            else:
                raise AssertionError(f"it took D of {shape}")


class TestTheStage:
    def test_it_asks_the_variant_and_not_python(self):
        nodes, elements = _mesh(6, m.PLANE_STRAIN)
        fixed = frozenset(d for k, (_x, y) in enumerate(nodes) if y == 0.0
                          for d in (2 * k, 2 * k + 1))
        model = solver.Model(nodes, elements, [SOFT] * len(elements), fixed)
        top = max(range(len(nodes)), key=lambda k: nodes[k][1])
        force = np.zeros(model.n_dofs)
        force[2 * top + 1] = -5.0
        n = len(solver.integration_points(model))
        zero = [(0.0, 0.0, 0.0, 0.0)] * n
        asked = []

        class Spy:
            name = "rust"
            prepare = staticmethod(RUST.prepare)
            linear_solver = staticmethod(RUST.linear_solver)

            def elastic_stiffness(self, *a):
                asked.append(len(a))
                return RUST.elastic_stiffness(*a)

        def python(*_a, **_k):
            raise AssertionError("element by element in Python")

        real = triangle.stiffness
        ref = solver.solve_stage(model, zero, force, 1, 1e-9, 20, variant=solver.REFERENCE)
        try:
            triangle.stiffness = python
            got = solver.solve_stage(model, zero, force, 1, 1e-9, 20, variant=Spy())
        finally:
            triangle.stiffness = real
        assert asked == [5], asked
        a, b = np.asarray(ref.displacement), np.asarray(got.displacement)
        assert np.abs(a).max() > 0.0 and np.abs(a - b).max() < 1e-11 * np.abs(a).max()
