# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.21 (spec 008, T15; D8, D12) — the generalized Hoek-Brown law in
axisymmetry, and the circular hole in a generalized Hoek-Brown medium
against the closed form of Carranza-Torres (2004), with the axial symmetry
imposed (the strip of tests/_brittle_hole.py).

The law in axisymmetry is the plane-strain return with the hoop direction
in the place of zz, as the Mohr-Coulomb one (de Souza Neto et al. 2008,
SUMC, p. 311). A model of the user refused Hoek-Brown in axisymmetry
(engine/model.py, D12) until case 012 opened it, in v0.0.22 (tests/test_case_
012_v0022.py).

Invariants protected:

* **plane strain inside axisymmetry**: with no hoop strain the update is
  the plane-strain one, stress by stress, and the 3 x 3 tangent is the
  4 x 4 one without the hoop row and column;
* **the 4 x 4 tangent** is the derivative of the update, in every region
  (elastic, surface, the two edges, the apex);
* **Rust is the reference** in axisymmetry, with residual values and marks;
* **the closed form is the one transcribed** (comprobaciones/hueco_fragil.
  py; Carranza-Torres 2004, Eqs. 20 and 23-25, read on the page): with
  a = 1/2 it is Park and Kim's (2006); with a = 0.55 its radial stress
  satisfies the equilibrium and the criterion (an integration apart), the
  radius of Eq. (23) is where it reaches the critical pressure of Eq. (20),
  and the finite ring tends to the infinite medium;
* **the hole** (a = 2 m, b = 40 m, sigma_o = 15 MPa, E = 5700 MPa, nu = 0.3,
  sigma_ci = 30 MPa, m_b = 1.7, s = 0.0039, a = 0.55: the peak material of
  Carranza-Torres' Appendix A, with no internal pressure). The tolerance is
  that of the hole cases (002, 011, 012): 2 % of the field stress, away
  from the elastic-plastic radius by more than one element.
  - perfectly plastic, associated (m_g = m_b): on the family of 8, 16, 32
    and 64 elements the error goes down with every refinement and is
    inside the tolerance from 32; the plastic radius is within one element;
  - brittle, to m_b = 0.85, s = 0.0019, a = 0.60 (his residual exponent;
    the marks by the solver, D5 bis): the same, with the marks around the
    plastic radius.
  (When written, 2026-12-04: 17.6, 5.0, 1.3 and 0.3 % perfectly plastic;
  22.1, 5.5, 1.4 and 0.4 % brittle.)

Mutations (v0.0.21): the hoop row and column of C dropped in the reference
and in Rust (the tangent of plane strain padded); the hoop strain ignored in
the trial stress.
"""
from __future__ import annotations

import dataclasses
import math

import numpy as np
from scipy.integrate import solve_ivp

import _brittle_hole as bh
from ogr_fem2d.engine import interface
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import hoek_brown as hb
from ogr_fem2d.engine.reference import solver
from test_numpy_variant_v001 import _geometry

closed = bh.closed

E, NU = 1000.0, 0.25
LAW = hb.HoekBrown(E, NU, 50.0, 2.0, 0.004, 0.55, 0.5)
BRITTLE = dataclasses.replace(LAW, residual_mb=1.0, residual_s=0.0005, residual_a=0.6)


def _samples(rng, n, width):
    stress = np.column_stack([rng.uniform(-6.0, 0.2, (n, 3)), rng.uniform(-1.0, 1.0, n)])
    return stress, rng.uniform(-4e-3, 4e-3, (n, width))


class TestAxisymmetryAtAPoint:
    def test_plane_strain_inside_axisymmetry(self):
        stress, strain = _samples(np.random.default_rng(5), 400, 3)
        regions = set()
        for s, e in zip(stress, strain):
            plane = LAW.integrate(tuple(s), (), tuple(e))
            axi = LAW.integrate(tuple(s), (), (e[0], e[1], 0.0, e[2]))
            regions.add(plane.region)
            assert axi.region == plane.region
            assert np.allclose(axi.stress, plane.stress, rtol=0.0, atol=1e-12)
            block = np.array(axi.tangent)[np.ix_([0, 1, 3], [0, 1, 3])]
            assert np.allclose(block, plane.tangent, rtol=0.0, atol=1e-10 * E)
        assert regions == {"elastic", "surface", "l1", "l2", "apex"}

    def test_the_tangent_is_the_derivative_of_the_update(self):
        stress, strain = _samples(np.random.default_rng(6), 600, 4)
        seen, h = set(), 1e-7
        for s, e in zip(stress, strain):
            u = LAW.integrate(tuple(s), (), tuple(e))
            numeric = np.zeros((4, 4))
            for j in range(4):
                d = np.zeros(4)
                d[j] = h
                up = LAW.integrate(tuple(s), (), tuple(e + d))
                down = LAW.integrate(tuple(s), (), tuple(e - d))
                if up.region != u.region or down.region != u.region:
                    break
                numeric[:, j] = (np.array(up.stress) - np.array(down.stress)) / (2 * h)
            else:
                assert np.allclose(u.tangent, numeric, rtol=1e-5, atol=1e-5 * E), u.region
                seen.add(u.region)
        assert seen == {"elastic", "surface", "l1", "l2", "apex"}

    def test_the_hoop_strain_moves_the_stress(self):
        # rule 7: the fourth strain is not decoration
        s, e = (-2.0, -3.0, -2.5, 0.2), (1e-3, -2e-3, 0.0, 5e-4)
        a = LAW.integrate(s, (), e)
        b = LAW.integrate(s, (), (e[0], e[1], 1.5e-3, e[3]))
        assert max(abs(x - y) for x, y in zip(a.stress, b.stress)) > 0.1

    def test_rust_is_the_reference_with_the_marks(self):
        rng = np.random.default_rng(7)
        n = 3000
        stress, strain = _samples(rng, n, 4)
        states = rng.integers(0, 2, (n, 1)).astype(float)
        ref = [BRITTLE.integrate(tuple(s), tuple(a), tuple(e))
               for s, a, e in zip(stress, states, strain)]
        got = RUST.prepare(_geometry(np.tile(interface.material_row(BRITTLE), (n, 1)))).integrate(
            stress, strain, states)
        assert np.allclose(got.stresses, [r.stress for r in ref], rtol=1e-12, atol=1e-12)
        assert np.array_equal(got.states, [r.state for r in ref])
        assert list(got.modes) == [r.mode for r in ref]
        assert np.allclose(got.tangents, [r.tangent for r in ref], rtol=1e-10, atol=1e-9 * E)


# The hole: the peak material of Carranza-Torres (2004), Appendix A
Q, A, B = 15.0, 2.0, 40.0
YOUNG, POISSON = 5700.0, 0.3
SCI, MB, S, A_EXP = 30.0, 1.7, 0.0039, 0.55
RESIDUAL = (0.85, 0.0019, 0.60)                 # m_b, s, a
TOLERANCE = 0.02                                # of q: that of the hole cases
SETTINGS = dict(steps=20, tolerance=1e-10, max_iterations=25, max_cuts=8,
                line_search=solver.LineSearch(0.8, 5.0, 25.0, 0.01, 6))


def _hole(residual=None):
    m_r, s_r, a_r = residual or (MB, S, A_EXP)
    return closed.Hole(E=YOUNG, nu=POISSON, p0=Q, a=A, psi=0.0, sigma_c=SCI, m=MB, s=S,
                       m_r=m_r, s_r=s_r, a_exp=A_EXP, a_r=a_r)


def _law(m_g, residual=None):
    if residual is None:
        return hb.HoekBrown(YOUNG, POISSON, SCI, MB, S, A_EXP, m_g)
    return hb.HoekBrown(YOUNG, POISSON, SCI, MB, S, A_EXP, m_g, residual_mb=residual[0],
                        residual_s=residual[1], residual_a=residual[2])


def _solve(n_radial, growth, law, residual, variant=RUST):
    """(worst error of sigma_r and sigma_theta over q beyond one element of
    c, the radii of the plastic or marked points, those of the others, c,
    the radial length of the element at c, the result)."""
    reference = closed.finite(_hole(residual), B)
    radii, _mesh, model = bh.model(law, A, B, n_radial, growth)
    result = bh.excavate(model, Q, SETTINGS, variant)
    c, worst, inside, outside = reference["c"], 0.0, [], []
    yielded = ([bool(s[0]) for s in result.states] if residual is not None else result.plastic)
    for p, s, y in zip(result.points, result.stresses, yielded):
        r, s_r, s_t, _s_z = bh.polar(p, s)
        (inside if y else outside).append(r)
        if abs(r - c) > bh.cell(radii, r):
            e_r, e_t = reference["stress"](r)
            worst = max(worst, abs(s_r - e_r) / Q, abs(s_t - e_t) / Q)
    return worst, max(inside), min(outside), c, bh.cell(radii, c), result


class TestTheClosedForm:
    def test_with_a_half_it_is_park_and_kim_s(self):
        base = closed.Hole(E=10000.0, nu=0.25, p0=30.0, a=1.0, psi=0.0, sigma_c=100.0, m=2.515,
                           s=0.003865, m_r=0.5, s_r=1e-5)
        near = dataclasses.replace(base, a_exp=0.5 + 1e-9, a_r=0.5 + 1e-9)
        assert math.isclose(closed.p1y(near), closed.p1y(base), rel_tol=1e-7)
        assert math.isclose(closed.radius_infinite(near), closed.radius_infinite(base), rel_tol=1e-7)
        for r in (1.2, 1.7, 2.1):
            assert np.allclose(closed.plastic_stress(near, r), closed.plastic_stress(base, r),
                               rtol=1e-7)

    def test_equilibrium_the_criterion_and_the_radius(self):
        for residual in (None, RESIDUAL):
            hole = _hole(residual)

            def slope(r, y):
                # d sigma_r / dr = (sigma_theta - sigma_r) / r on the residual criterion
                return [hole.sigma_c * (hole.m_r * y[0] / hole.sigma_c + hole.s_r) ** hole.a_r / r]

            sol = solve_ivp(slope, (hole.a, 9.0), [0.0], rtol=1e-12, atol=1e-14, dense_output=True)
            for r in (2.5, 4.0, 6.0, 9.0):
                assert math.isclose(closed.plastic_stress(hole, r)[0], sol.sol(r)[0], rel_tol=1e-9)
            # Eq. (20): the elastic stresses of the infinite medium on the peak criterion
            p_cr = closed.p1y(hole)
            assert math.isclose(closed.peak_theta(hole, p_cr), 2.0 * hole.p0 - p_cr, rel_tol=1e-12)
            # Eq. (23): the radius where the plastic radial stress reaches it
            c_inf = closed.radius_infinite(hole)
            assert math.isclose(closed.plastic_stress(hole, c_inf)[0], p_cr, rel_tol=1e-10)
            gaps = [abs(closed.finite(hole, b)["c"] / c_inf - 1.0) for b in (40.0, 400.0, 4000.0)]
            assert gaps[0] > gaps[1] > gaps[2] and gaps[2] < 1e-5, gaps


class TestTheHole:
    def _family(self, law, residual):
        errors = []
        for k, n_radial in enumerate((8, 16, 32, 64)):
            worst, inside, outside, c, h, result = _solve(n_radial, 1.69 ** (1.0 / 2 ** k), law,
                                                          residual)
            assert inside - h <= c <= outside + h, (n_radial, inside, outside, c, h)
            assert result.cuts == 0
            errors.append(worst)
        assert errors[0] > errors[1] > errors[2] > errors[3], errors
        assert errors[2] <= TOLERANCE and errors[3] <= TOLERANCE, errors
        return errors

    def test_perfectly_plastic(self):
        errors = self._family(_law(MB), None)
        assert errors[0] > TOLERANCE          # the coarse mesh is outside: the study measures

    def test_brittle_with_another_exponent(self):
        self._family(_law(RESIDUAL[0], RESIDUAL), RESIDUAL)

    def test_rust_is_the_reference_on_the_strip(self):
        for residual in (None, RESIDUAL):
            law = _law(MB if residual is None else residual[0], residual)
            ref = _solve(8, 1.69, law, residual, solver.REFERENCE)[5]
            rust = _solve(8, 1.69, law, residual, RUST)[5]
            assert rust.states == ref.states and rust.modes == ref.modes
            assert rust.repeats == ref.repeats
            assert np.allclose(rust.stresses, ref.stresses, rtol=1e-9, atol=1e-9 * Q)
