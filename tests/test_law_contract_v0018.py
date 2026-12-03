# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.18 (spec 008, T1) — the common contract of a constitutive law (D1) and
the state variables in the loop of a stage (D2).

Invariants protected:

* **the contract gives what the laws gave**: Elastic.integrate and
  MohrCoulomb.integrate are, bit for bit, the elastic increment and
  mohr_coulomb.update with its consistent tangent, for random states and
  strains in plane strain (and the elastic one in axisymmetry); the mode is
  0 in the elastic region and SHEAR on every Mohr-Coulomb return; the state
  goes through untouched (they keep none);
* **the copy with other parameters** (``replace``, for spec 009) is the same
  law with the parameter changed and the rest kept; with no change it is
  equal to the law; an unknown parameter is refused;
* **the state is kept only when a step converges** (D2): with a law that
  keeps one variable and a variant that adds 1 to it in every call, the
  state at the end of the coarse ring excavated with Mohr-Coulomb and cuts
  is the start plus the number of increments that converged, although the
  variant was called many more times (every iteration, every cut increment)
  and always with the state of the step start;
* **from stage to stage** (analysis): the state at the end of a stage is
  the start of the next one;
* **a model whose laws keep no state is called as before**: a variant with
  the two-argument ``update`` of spec 007 still solves it; a variant that
  does not give the state back for a law that keeps one is refused by name;
* **the mode** reaches the result: SHEAR on the points that end plastic, 0
  on the others, the same in the reference and in Rust (which gives no
  mode: it is made from ``plastic``).

Mutations (T1): the state kept at every iteration instead of at the end of
the step; the state of the cut increment kept; the extra columns of a law
with fewer variables dropped; the initial state ignored; the state of one
stage not passed to the next; the mode of a Mohr-Coulomb return 0;
``replace`` returning the law unchanged.
"""
from __future__ import annotations

import math
import random
from dataclasses import replace

import numpy as np

import _footing as ft
import _hole
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.elastic import (Elastic, axisymmetric_matrix,
                                                axisymmetric_stress_increment,
                                                plane_strain_matrix, stress_increment)
from ogr_fem2d.engine.reference.laws import SHEAR, state_width

closed = _hole.closed
MC0 = mc.MohrCoulomb(closed.E, closed.NU, closed.COH, closed.PHI, 0.0)
COARSE = (21.0, 4, 2, 1.5)              # the coarse ring of test_stage_loop_v0016


class CountingMC(mc.MohrCoulomb):
    """Mohr-Coulomb that says it keeps one state variable; the counting is
    the variant's (below), so that any variant can be wrapped."""
    n_state = 1


class Counting:
    """A variant that wraps another and adds 1 to every point's state in
    every call, recording the states it was called with."""
    name = "counting"

    def __init__(self, inner):
        self.inner, self.calls, self.seen = inner, 0, []

    def prepare(self, g):
        outer, prepared = self, self.inner.prepare(g)

        class Prepared:
            def internal_forces(self, stresses):
                return prepared.internal_forces(stresses)

            def update(self, start, du, states=None):
                outer.calls += 1
                outer.seen.append(np.array(states))
                r = prepared.update(start, du)
                return replace(r, states=np.asarray(states) + 1.0)
        return Prepared()


def _random_stress(rng, scale):
    return tuple(rng.uniform(-scale, scale) for _ in range(4))


class TestTheContract:
    def test_the_elastic_law_gives_what_it_gave(self):
        rng = random.Random(1)
        law = Elastic(200.0, 0.3)
        for _ in range(50):
            s0 = _random_stress(rng, 10.0)
            eps = tuple(rng.uniform(-1e-3, 1e-3) for _ in range(3))
            got = law.integrate(s0, (), eps)
            d = stress_increment(law.young, law.poisson, eps)
            assert got.stress == (s0[0] + d[0], s0[1] + d[1], s0[2] + d[2], s0[3] + d[3])
            assert got.tangent == plane_strain_matrix(law.young, law.poisson)
            assert got.mode == 0 and got.state == ()
            eps4 = eps + (rng.uniform(-1e-3, 1e-3),)
            got = law.integrate(s0, (), eps4)
            d = axisymmetric_stress_increment(law.young, law.poisson, eps4)
            assert got.stress == tuple(s + ds for s, ds in zip(s0, d))
            assert got.tangent == axisymmetric_matrix(law.young, law.poisson)

    def test_mohr_coulomb_gives_what_it_gave(self):
        rng = random.Random(2)
        law = mc.MohrCoulomb(1000.0, 0.25, 1.0, math.radians(30.0), math.radians(10.0))
        regions = set()
        for _ in range(400):
            s0 = _random_stress(rng, 2.0)
            eps = tuple(rng.uniform(-5e-3, 5e-3) for _ in range(3))
            try:
                ref = mc.update(law, s0, eps, tangent=True)
            except mc.ReturnMappingError:
                continue
            got = law.integrate(s0, (), eps)
            assert got.stress == ref.stress and got.tangent == ref.tangent
            assert got.region == ref.region and got.state == ()
            assert got.mode == (0 if ref.region == "elastic" else SHEAR)
            regions.add(ref.region)
        assert {"elastic", "plane", "right edge", "left edge", "apex"} <= regions

    def test_the_copy_with_other_parameters(self):
        law = mc.MohrCoulomb(1000.0, 0.25, 1.0, 0.5, 0.2)
        assert law.replace() == law
        half = law.replace(cohesion=0.5, phi=0.25)
        assert half == mc.MohrCoulomb(1000.0, 0.25, 0.5, 0.25, 0.2)
        assert type(half) is mc.MohrCoulomb
        assert Elastic(1.0, 0.2).replace(poisson=0.3) == Elastic(1.0, 0.3)
        try:
            law.replace(friction=0.1)
        except TypeError:
            pass
        else:
            raise AssertionError("an unknown parameter was accepted")

    def test_a_law_with_fewer_variables_keeps_the_others(self):
        """In a model whose widest law keeps one variable, a law that keeps
        none leaves the point's column as it came."""
        points = solver.integration_points(_hole.model(*COARSE, MC0)[1])[:2]
        stresses, states, modes, _ = solver.integrate_laws(
            points, [Elastic(1.0, 0.2), Elastic(1.0, 0.2)], [(0.0,) * 4] * 2,
            [(7.0,), (3.0,)], [(1e-3, 0.0, 0.0)] * 2)
        assert states == [(7.0,), (3.0,)] and modes == [0, 0]

    def test_no_state_in_the_laws_of_today(self):
        assert Elastic(1.0, 0.2).n_state == 0 and MC0.n_state == 0
        assert state_width([Elastic(1.0, 0.2), MC0]) == 0
        assert state_width([MC0, CountingMC(*(getattr(MC0, f) for f in
                                              ("young", "poisson", "cohesion", "phi", "psi")))]) == 1
        assert state_width([]) == 0


def _counting_mc():
    return CountingMC(MC0.young, MC0.poisson, MC0.cohesion, MC0.phi, MC0.psi)


def _ring(material, variant, initial_states=None):
    mesh, m = _hole.model(*COARSE, material)
    n_points = 3 * len(mesh.elements)
    return solver.solve_stage(m, [_hole.FIELD] * n_points, [0.0] * (2 * len(mesh.nodes)),
                              1, 1e-10, 4, 6, variant, initial_states=initial_states)


class TestTheStateInTheLoop:
    def test_kept_only_when_the_step_converges(self):
        counting = Counting(solver.REFERENCE)
        result = _ring(_counting_mc(), counting)
        converged = sum(1 for inc in result.increments if inc.status != solver.CUT)
        assert result.cuts >= 1                           # some increments were cut
        assert counting.calls > converged + result.cuts   # many iterations each
        assert {s for s in result.states} == {(float(converged),)}
        # every call started from the state of its step start: 0, 1, ...
        starts = sorted({float(s[0][0]) for s in counting.seen})
        assert starts == [float(k) for k in range(converged)]

    def test_the_initial_state_is_the_start(self):
        n_points = 3 * len(_hole.model(*COARSE, MC0)[0].elements)
        counting = Counting(solver.REFERENCE)
        result = _ring(_counting_mc(), counting, [(5.0,)] * n_points)
        converged = sum(1 for inc in result.increments if inc.status != solver.CUT)
        assert {s for s in result.states} == {(5.0 + converged,)}

    def test_the_numbers_are_those_of_the_law_with_no_state(self):
        plain = _ring(MC0, solver.REFERENCE)
        counted = _ring(_counting_mc(), Counting(solver.REFERENCE))
        assert counted.displacement == plain.displacement
        assert counted.stresses == plain.stresses and counted.history == plain.history

    def test_from_stage_to_stage(self):
        mesh = ft.mesh_for(30.0, 30.0, 0.5, 1.5 ** 0.5)
        law = CountingMC(ft.E, ft.NU, ft.C, 0.0, 0.0)
        model = ft.rigid(mesh, [0.001, 0.002], dict(ft.STUDY, steps=3), law)
        first, second = analysis.run(model, Counting(RUST))
        assert {s for s in first.states} == {(3.0,)}
        assert {s for s in second.states} == {(6.0,)}


class TestTheVariants:
    def test_a_model_with_no_state_is_called_as_before(self):
        class TwoArguments:
            name = "two arguments"

            def prepare(self, g):
                prepared = solver.REFERENCE.prepare(g)

                class Prepared:
                    def internal_forces(self, stresses):
                        return prepared.internal_forces(stresses)

                    def update(self, start, du):
                        return prepared.update(start, du)
                return Prepared()
        assert _ring(MC0, TwoArguments()).displacement == _ring(MC0, solver.REFERENCE).displacement

    def test_a_variant_without_the_state_is_refused(self):
        class Forgetful:
            name = "forgetful"

            def prepare(self, g):
                prepared = solver.REFERENCE.prepare(g)

                class Prepared:
                    def internal_forces(self, stresses):
                        return prepared.internal_forces(stresses)

                    def update(self, start, du, states=None):
                        return prepared.update(start, du)       # no states back
                return Prepared()
        try:
            _ring(_counting_mc(), Forgetful())
        except TypeError as err:
            assert "forgetful" in str(err) and "state" in str(err)
        else:
            raise AssertionError("a variant that forgets the state was accepted")

    def test_the_mode_reaches_the_result(self):
        ref = _ring(MC0, solver.REFERENCE)
        rust = _ring(MC0, RUST)
        assert ref.modes == [SHEAR if p else 0 for p in ref.plastic]
        assert any(ref.plastic) and not all(ref.plastic)
        assert rust.modes == ref.modes and rust.states == ref.states == [()] * len(ref.plastic)
