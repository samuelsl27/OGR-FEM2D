# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.18 (spec 008, T6; RF-1, RF-7, D5, D6) — the brittle drop of the
Mohr-Coulomb law to its residual strength ("MC-RES"), at a Gauss point and
in a model.

What is protected here is the rule of D5 as D5 bis left it (v0.0.21: the
law reads the mark and the solver writes it; tests/test_brittle_drop_
v0021.py has the solver's part), and the validation is the brittle hole of
case 011 (Park and Kim 2006, after Brown et al. 1983).

Invariants protected:

* **the law reads the mark and never writes it**: an unmarked point is the
  PEAK law, perfectly plastic (it yields on the peak surface, with no
  RESIDUAL in its mode, and its mark comes back 0), bit for bit the law
  without residual values; marked, it is always the residual law (it yields
  at the residual surface although the peak one is far), its mode carries
  RESIDUAL and its mark comes back 1;
* **the drop is the step in which a point is marked**: from a stress inside
  the peak surface, the step that takes the unmarked point to the peak
  surface takes the marked one to the RESIDUAL surface (c_r, phi_r);
* **by tension too** (D5): the same with the tension cut-off, all three
  values; the shear strength of a marked point is the residual one;
* **residual equal to peak is perfectly plastic**: the same stresses, bit
  for bit, step by step, as the law without residual values;
* **the tangent** of a residual return is that of the residual law;
* **the mark in a model**: the coarse ring excavated with a brittle
  Mohr-Coulomb ends with the mark exactly where the points carry RESIDUAL,
  a plastic zone that is marked, and an elastic stage changes no mark;
  the reference and Rust give the same stresses and marks;
* **the domain** (RF-7): c_r and phi_r together, residual not above peak,
  psi <= phi_r, a residual tension exactly with a cut-off and in its
  range; refused by name, nothing corrected.

Mutations (T6, and v0.0.21): the marked point back to the peak law; the
law writing the mark when the unmarked point yields (D5 as it was); the
unmarked point on the residual surface; RESIDUAL not in the mode; psi >
phi_r accepted; Rust dropping inside the law.
"""
from __future__ import annotations

import math
import random

import numpy as np

import _hole
from ogr_fem2d.engine import interface
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.laws import RESIDUAL, SHEAR, TENSION
from test_numpy_variant_v001 import _geometry

E, NU = 1000.0, 0.25
BRITTLE = mc.MohrCoulomb(E, NU, 1.0, math.radians(30.0), math.radians(10.0),
                         residual_cohesion=0.2, residual_phi=math.radians(25.0))
BRITTLE_T = mc.MohrCoulomb(E, NU, 1.0, math.radians(30.0), math.radians(10.0), tension=0.5,
                           residual_cohesion=0.2, residual_phi=math.radians(25.0),
                           residual_tension=0.0)


def _on(law, stress):
    """Phi of the main plane at the principal stresses of ``stress``."""
    hi, lo, _ = mc.principal_in_plane(stress[0], stress[1], stress[3])
    s = sorted((hi, lo, stress[2]), reverse=True)
    return mc.yield_function(law, s[0], s[2])


def _path(law, steps, eps):
    stress, state, out = (0.0,) * 4, (0.0,), []
    for _ in range(steps):
        u = law.integrate(stress, state, eps)
        stress, state = u.stress, u.state
        out.append(u)
    return out


class TestTheDrop:
    def test_unmarked_is_the_peak_law_and_the_mark_is_not_written(self):
        eps = (2e-4, -2e-4, 1e-4)
        path, perfect = _path(BRITTLE, 12, eps), _path(BRITTLE.peak(), 12, eps)
        first = next(k for k, u in enumerate(path) if u.mode)
        assert 0 < first < 11
        assert all(u.region == "elastic" for u in path[:first])
        for u in path:
            assert u.state == (0.0,)                       # never written
        for u in path[first:]:
            assert u.mode == SHEAR                         # no RESIDUAL: it is on its peak
            assert abs(_on(BRITTLE.peak(), u.stress)) < 1e-12 * max(1.0, *map(abs, u.stress))
        assert [u.stress for u in path] == [u.stress for u in perfect]
        assert [u.tangent for u in path] == [u.tangent for u in perfect]

    def test_the_step_in_which_it_is_marked_is_the_drop(self):
        eps = (2e-4, -2e-4, 1e-4)
        path = _path(BRITTLE, 12, eps)
        first = next(k for k, u in enumerate(path) if u.mode)
        # the stress the step started with: inside the peak surface, outside
        # the residual one
        before = path[first - 1].stress
        assert _on(BRITTLE.peak(), before) < 0.0 < _on(BRITTLE.residual(), before)
        stress, state = before, (1.0,)
        for _ in range(4):
            u = BRITTLE.integrate(stress, state, eps)
            assert u.state == (1.0,) and u.mode == SHEAR | RESIDUAL
            assert abs(_on(BRITTLE.residual(), u.stress)) < 1e-12 * max(1.0, *map(abs, u.stress))
            stress, state = u.stress, u.state
        ref = mc.update(BRITTLE.residual(), before, eps, tangent=True)
        dropped = BRITTLE.integrate(before, (1.0,), eps)
        assert dropped.stress == ref.stress and dropped.tangent == ref.tangent

    def test_a_marked_point_is_the_residual_law(self):
        stress = (-0.5, -2.0, -1.0, 0.3)
        assert _on(BRITTLE.peak(), stress) < 0.0 < _on(BRITTLE.residual(), stress)
        eps = (0.0, 0.0, 0.0)
        unmarked = BRITTLE.integrate(stress, (0.0,), eps)
        marked = BRITTLE.integrate(stress, (1.0,), eps)
        assert unmarked.region == "elastic" and unmarked.state == (0.0,)
        assert marked.region != "elastic" and marked.state == (1.0,)
        assert marked.mode & RESIDUAL and marked.mode & SHEAR
        ref = mc.update(BRITTLE.residual(), stress, eps, tangent=True)
        assert marked.stress == ref.stress and marked.tangent == ref.tangent

    def test_by_tension_too(self):
        eps = (2e-4, 0.0, 0.0)
        path = _path(BRITTLE_T, 10, eps)
        first = next(k for k, u in enumerate(path) if u.mode)

        def top(stress):
            return max(mc.principal_in_plane(stress[0], stress[1], stress[3])[0], stress[2])

        # unmarked, on the peak cut-off, and not marked by the law
        assert path[first].mode == TENSION and path[first].state == (0.0,)
        assert abs(top(path[first].stress) - BRITTLE_T.tension) < 1e-12
        # marked in that step, on the residual one (sigma_t_r = 0)
        dropped = BRITTLE_T.integrate(path[first - 1].stress, (1.0,), eps)
        assert dropped.mode & TENSION and dropped.mode & RESIDUAL
        assert abs(top(dropped.stress) - BRITTLE_T.residual_tension) < 1e-12
        # after a tension failure the shear strength is the residual one
        shear = BRITTLE_T.integrate((-1.0, -1.0, -1.0, 0.0), (1.0,), (-2e-3, 2e-3, 0.0))
        assert abs(_on(BRITTLE_T.residual(), shear.stress)) < 1e-12 * 3.0

    def test_residual_equal_to_peak_is_perfect(self):
        perfect = mc.MohrCoulomb(E, NU, 1.0, math.radians(30.0), math.radians(10.0))
        same = mc.MohrCoulomb(E, NU, 1.0, math.radians(30.0), math.radians(10.0),
                              residual_cohesion=1.0, residual_phi=math.radians(30.0))
        rng = random.Random(3)
        for _ in range(20):
            eps = tuple(rng.uniform(-3e-4, 3e-4) for _ in range(3))
            a, b = _path(perfect, 15, eps), _path(same, 15, eps)
            assert [u.stress for u in a] == [u.stress for u in b]
            assert [u.tangent for u in a] == [u.tangent for u in b]


class TestInAModel:
    COARSE = (21.0, 4, 2, 1.5)

    def _ring(self, law, variant, initial=None):
        mesh, m = _hole.model(*self.COARSE, law)
        n = 3 * len(mesh.elements)
        return solver.solve_stage(m, [_hole.FIELD] * n, [0.0] * (2 * len(mesh.nodes)), 10,
                                  1e-10, 25, 4, variant, initial_states=initial)

    def test_the_mark_where_residual(self):
        closed = _hole.closed
        law = mc.MohrCoulomb(closed.E, closed.NU, closed.COH, closed.PHI, closed.PHI,
                             residual_cohesion=0.5 * closed.COH, residual_phi=closed.PHI)
        ref = self._ring(law, solver.REFERENCE)
        marked = [s == (1.0,) for s in ref.states]
        assert any(marked) and not all(marked)
        assert marked == [bool(m & RESIDUAL) for m in ref.modes]
        assert all(m for m, p in zip(marked, ref.plastic) if p)          # plastic -> marked
        rust = self._ring(law, RUST)
        assert rust.states == ref.states and rust.modes == ref.modes
        assert np.allclose(rust.stresses, ref.stresses, rtol=1e-10, atol=1e-10 * closed.P0)


class TestTheDomain:
    def test_refused_by_name(self):
        phi = math.radians(30.0)
        base = dict(young=E, poisson=NU, cohesion=1.0, phi=phi, psi=math.radians(10.0))
        good = [dict(residual_cohesion=0.2, residual_phi=math.radians(20.0)),
                dict(residual_cohesion=1.0, residual_phi=phi),
                dict(tension=0.5, residual_cohesion=0.2, residual_phi=math.radians(20.0),
                     residual_tension=0.1)]
        for extra in good:
            assert em.residual_problems(mc.MohrCoulomb(**base, **extra)) == [], extra
        bad = {
            "only c_r": dict(residual_cohesion=0.2),
            "only phi_r": dict(residual_phi=0.3),
            "c_r above c": dict(residual_cohesion=1.5, residual_phi=0.3),
            "phi_r above phi": dict(residual_cohesion=0.5, residual_phi=0.6),
            "psi above phi_r": dict(residual_cohesion=0.5, residual_phi=0.1),
            "c_r negative": dict(residual_cohesion=-0.1, residual_phi=0.3),
            "residual tension, no cut-off": dict(residual_cohesion=0.5, residual_phi=0.3,
                                                 residual_tension=0.0),
            "cut-off, no residual tension": dict(tension=0.5, residual_cohesion=0.5,
                                                 residual_phi=0.3),
            "residual tension above": dict(tension=0.5, residual_cohesion=0.5, residual_phi=0.3,
                                           residual_tension=0.6),
        }
        for name, extra in bad.items():
            assert em.residual_problems(mc.MohrCoulomb(**base, **extra)), name


class TestRust:
    def test_point_by_point_with_the_mark(self):
        rng = np.random.default_rng(8)
        for law in (BRITTLE, BRITTLE_T):
            n = 3000
            start = np.column_stack([rng.uniform(-2.0, 0.5, (n, 3)), rng.uniform(-1.0, 1.0, n)])
            strains = rng.uniform(-3e-3, 3e-3, (n, 3))
            states = rng.integers(0, 2, (n, 1)).astype(float)
            ref = [law.integrate(tuple(s), tuple(a), tuple(e))
                   for s, a, e in zip(start, states, strains)]
            got = RUST.prepare(_geometry(np.tile(interface.material_row(law), (n, 1)))).integrate(
                start, strains, states)
            assert np.allclose(got.stresses, [r.stress for r in ref], rtol=1e-12, atol=1e-12)
            assert np.array_equal(got.states, [r.state for r in ref])
            assert list(got.modes) == [r.mode for r in ref]
            assert np.allclose(got.tangents, [r.tangent for r in ref], rtol=1e-10, atol=1e-9 * E)
