# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The infinite elements of the outer boundary in the engine (spec 016, T1,
T3, T4; D1-D3; docs/motor/infinitos.md).

* The element: its stiffness against an adaptive quadrature of SciPy, made
  apart from the Gauss rule (Zienkiewicz and Taylor 2000, §9.13: "only the
  transformation jacobian matrix differs"), with a side of two and of three
  nodes and the pole off the side's axis; symmetric and positive definite
  (the field decays: no motion is free); a side whose pole is not on its
  inner side is refused.
* Lamé (Kirsch hydrostatic, Jaeger, Cook and Zimmerman 2007, Eq. 8.90):
  the hole with the outer boundary at 2a, infinite, converges to
  u_r(a) = p a / (2 G) as the mesh is refined (the field is 1/r, which the
  element carries); with that boundary fixed it is some 47 % off.
* D3: a block under its own weight with the sides and the bottom infinite
  does not move in a stage that changes nothing (the boundary holds what it
  held); with the starting force taken away it moves. An excavation of
  ground under weight has a vertical resultant: the stage says ``y``
  unless the bottom is held; the hole in a constant field does not.
* The rules, and Rust = the reference.

Teeth (mutations, each caught): the Gauss rule of eta with two points (not
exact with a quadratic side; one point in xi is exact, degree 1, and is no
mutant); the
sign of d/deta in ``derivatives``; the starting force left at nought; the
resultant without that of R0; a piece with an infinite element taken as
free.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
from scipy import integrate

import _far
from _variants import available
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.reference import infinite as inf
from ogr_fem2d.engine.reference import solver

SIDES = ((((3.0, -1.0), (3.0, 2.0)), (0.2, 0.3)),
         (((3.0, -1.0), (3.5, 2.0), (3.25, 0.5)), (-0.4, 0.1)))


def _adaptive(nodes, pole, E, nu):
    D = np.array(inf.plane_strain(E, nu))
    m = 2 * len(nodes)

    def entry(i, k):
        def f(eta, xi):
            d, det = inf.derivatives(nodes, pole, xi, eta)
            B = np.zeros((3, m))
            for a, (dx, dy) in enumerate(d):
                B[0, 2 * a], B[1, 2 * a + 1], B[2, 2 * a], B[2, 2 * a + 1] = dx, dy, dy, dx
            return (B.T @ D @ B)[i, k] * det
        return integrate.dblquad(f, -1, 1, -1, 1, epsabs=1e-12, epsrel=1e-11)[0]
    return np.array([[entry(i, k) for k in range(m)] for i in range(m)])


class TestTheElement:
    def test_its_stiffness_is_the_integral(self):
        for nodes, pole in SIDES:
            K = np.array(inf.stiffness(nodes, pole, 1000.0, 0.3))
            ref = _adaptive(nodes, pole, 1000.0, 0.3)
            assert np.abs(K - ref).max() <= 1e-10 * np.abs(ref).max(), nodes

    def test_symmetric_and_no_motion_is_free(self):
        for nodes, pole in SIDES:
            K = np.array(inf.stiffness(nodes, pole, 1000.0, 0.3))
            assert np.allclose(K, K.T, rtol=0, atol=1e-12 * np.abs(K).max())
            assert np.linalg.eigvalsh(K).min() > 1e-3 * np.abs(K).max()

    def test_a_pole_outside_is_refused(self):
        nodes = ((3.0, -1.0), (3.0, 2.0))
        assert inf.side_problems(nodes, (5.0, 0.0))
        assert not inf.side_problems(nodes, (0.0, 0.0))
        try:
            inf.stiffness(nodes, (5.0, 0.0), 1000.0, 0.3)
        except ValueError:
            pass
        else:
            raise AssertionError("a side that does not see the pole was taken")


class TestLame:
    def _error(self, n, infinite=True, six=True):
        mesh, eng = _far.hole(2.0, n, n, infinite, six=six)
        out = analysis.run(eng)[-1]
        g = 10000.0 / 2.4
        return max((u / (30.0 / (2 * g)) - 1.0 for u in _far.hole_ur(mesh, eng, out)), key=abs)

    def test_converges_with_the_boundary_near(self):
        e = [abs(self._error(n)) for n in (4, 8, 16)]
        assert e[0] > e[1] > e[2] and e[2] < 2e-4, e
        e3 = [abs(self._error(n, six=False)) for n in (8, 16)]
        assert e3[1] < e3[0] and e3[1] < 1e-2, e3

    def test_the_fixed_boundary_is_far_off(self):
        assert self._error(8, infinite=False) < -0.4


class TestTheBoundaryHoldsWhatItHeld:
    def test_nothing_moves_without_a_load(self):
        _b, eng = _far.ground()
        out = analysis.run(eng)[0]
        assert not out.solved and max(abs(u) for u in out.displacement) == 0.0
        assert out.unbounded == ()

    def test_without_its_starting_force_it_moves(self):
        _b, eng = _far.ground()
        zero = lambda m, balance: [(0.0,) * (2 * len(f.nodes)) for f in m.infinites]
        keep = analysis.initial_infinite_states
        analysis.initial_infinite_states = zero
        try:
            out = analysis.run(eng)[0]
        finally:
            analysis.initial_infinite_states = keep
        assert out.solved and max(abs(u) for u in out.displacement) > 1e-3

    def test_a_constant_field_with_the_hole_full_does_not_move(self):
        # the forces of the triangles on the boundary and of the infinite
        # elements cancel: the stage has no load (the solver's level is the
        # size of the forces in play, not of their sum, found in part C)
        _mesh, eng = _far.hole(2.0, 4, 4, field=(30.0, 15.0), stages=("in", "out"))
        out = analysis.run(eng)
        assert not out[0].solved and max(abs(u) for u in out[0].displacement) == 0.0
        assert out[1].solved

    def test_the_balance_is_on_the_boundary(self):
        b, eng = _far.ground()
        r0 = analysis.initial_balance(eng, 3)
        on = {n for f in eng.infinites for n in f.nodes}
        scale = np.abs(r0).max()
        inside = [abs(r0[2 * q + c]) for q in range(len(eng.nodes)) if q not in on for c in (0, 1)]
        assert max(inside) < 1e-12 * scale and scale > 0.0


class TestUnbounded:
    def test_an_excavation_under_weight_says_y(self):
        b, eng = _far.ground(stages=(None, (10, 11)))
        out = analysis.run(eng)
        assert out[-1].solved and out[-1].unbounded == ("y",)
        assert out[0].unbounded == ()

    def test_with_the_bottom_held_it_does_not(self):
        b, eng = _far.ground(bottom="fixed", stages=(None, (10, 11)))
        assert analysis.run(eng)[-1].unbounded == ()

    def test_a_hole_in_a_constant_field_does_not(self):
        _mesh, eng = _far.hole(2.0, 4, 4, field=(30.0, 15.0))
        out = analysis.run(eng)[-1]
        assert out.solved and out.unbounded == ()


class TestRules:
    def test_axisymmetry_and_the_pole(self):
        _mesh, eng = _far.hole(2.0, 2, 2)
        rules = lambda m: {p.rule for p in em.problems(m)}
        assert "infinite_axisymmetric" in rules(replace(eng, analysis=em.AXISYMMETRIC))
        assert "infinite" in rules(replace(eng, infinite_pole=None))
        assert "infinite" in rules(replace(eng, infinite_pole=(5.0, 5.0)))
        assert not rules(eng)

    def test_its_triangle_must_stay(self):
        _mesh, eng = _far.hole(2.0, 2, 2)
        f = eng.infinites[0]
        active = list(eng.stages[0].active)
        active[f.element] = False
        bad = replace(eng, stages=(replace(eng.stages[0], active=tuple(active)),))
        assert "infinite_inactive" in {p.rule for p in em.problems(bad)}


class TestRust:
    def test_rust_is_the_reference(self):
        rust = available().get("rust")
        assert rust is not None
        _mesh, eng = _far.hole(2.0, 8, 8, field=(30.0, 15.0))
        a, b = (analysis.run(eng, v)[-1] for v in (solver.REFERENCE, rust))
        scale = max(abs(u) for u in a.displacement)
        assert max(abs(x - y) for x, y in zip(a.displacement, b.displacement)) <= 1e-10 * scale
