# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.18 (spec 008, T3; D2, D11) — the state variables and the mode of
failure across the boundary of the Rust variant, and the material table of
fixed width.

Invariants protected:

* **the table** has interface.MATERIAL_WIDTH columns: a law's row is its
  KIND and its parameters padded with zeros, and the reference reads it
  back as the same law; Rust refuses a table of another width by name;
* **the state goes through Rust** as it goes through the reference: in
  ``integrate`` and in ``update`` a state of any width comes back as it
  came for the laws of this version, which keep none, and with no state the
  call is the one of before (no state back);
* **the mode** of Rust is the reference's, point by point, over a cloud of
  states that reaches every region of the Mohr-Coulomb return (SHEAR on
  every return, 0 elastic);
* **a law that keeps a state solves with Rust**: the coarse ring with a
  Mohr-Coulomb that says it keeps one variable gives, with Rust, the
  reference's stresses (to 1e-10) and the initial state untouched.

Mutations (T3): Rust's state not copied to the output; the mode of a return
0 in Rust; the width check removed (a table of 6 columns read past its
end); the padding of the row dropped.
"""
from __future__ import annotations

import math

import numpy as np

import _hole
from ogr_fem2d.engine import interface
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.engine.reference.laws import SHEAR
from test_numpy_variant_v001 import _cloud, _geometry, _reference

closed = _hole.closed
MC0 = mc.MohrCoulomb(closed.E, closed.NU, closed.COH, closed.PHI, 0.0)
COARSE = (21.0, 4, 2, 1.5)


class TestTheTable:
    def test_a_row_and_back(self):
        for law in (Elastic(200.0, 0.3), mc.MohrCoulomb(1e3, 0.25, 2.0, 0.5, 0.1)):
            row = interface.material_row(law)
            assert len(row) == interface.MATERIAL_WIDTH == len(interface.MATERIAL_COLUMNS)
            assert row[0] == law.KIND and row[1:3] == (law.young, law.poisson)
            assert all(x == 0.0 for x in row[1 + len(law.table_row()):])
            assert solver._material_of(np.array(row)) == law

    def test_rust_refuses_another_width(self):
        materials, start, strains = _cloud(10)
        try:
            RUST.prepare(_geometry(materials[:, :6])).integrate(start, strains)
        except ValueError as err:
            assert "6 columns" in str(err)
        else:
            raise AssertionError("a table of 6 columns was read")


class TestTheStateThroughRust:
    def test_integrate_with_and_without(self):
        materials, start, strains = _cloud(500)
        ref = _reference(materials, start, strains)
        ok = np.array([r is not None for r in ref])
        prepared = RUST.prepare(_geometry(materials[ok]))
        states = np.random.default_rng(5).uniform(-1.0, 1.0, (int(ok.sum()), 3))
        with_state = prepared.integrate(start[ok], strains[ok], states)
        without = prepared.integrate(start[ok], strains[ok])
        assert np.array_equal(with_state.states, states) and without.states is None
        assert np.array_equal(with_state.stresses, without.stresses)
        assert np.array_equal(with_state.modes, without.modes)

    def test_the_mode_is_the_reference_s(self):
        materials, start, strains = _cloud()
        ref = _reference(materials, start, strains)
        ok = np.array([r is not None for r in ref])
        got = RUST.prepare(_geometry(materials[ok])).integrate(start[ok], strains[ok])
        regions = [r[3] for r in ref if r is not None]
        assert {"plane", "right edge", "left edge", "apex"} <= set(regions)
        assert list(got.modes) == [0 if r == "elastic" else SHEAR for r in regions]

    def test_update_with_a_state(self):
        law = mc.MohrCoulomb(MC0.young, MC0.poisson, MC0.cohesion, MC0.phi, math.radians(15.0))
        mesh, m = _hole.model(*COARSE, law)
        points = solver.integration_points(m)
        g = solver.geometry(m, points)
        start = np.array([_hole.FIELD] * len(points))
        du = np.random.default_rng(6).uniform(-2e-2, 2e-2, 2 * len(mesh.nodes))
        states = np.random.default_rng(7).uniform(0.0, 1.0, (len(points), 2))
        rust = RUST.prepare(g).update(start, du, states)
        ref = solver.REFERENCE.prepare(g).update(start, du, states)
        assert np.array_equal(rust.states, states) and np.array_equal(ref.states, states)
        assert np.array_equal(rust.modes, ref.modes) and rust.modes.any()
        assert np.allclose(rust.stresses, ref.stresses, rtol=1e-10, atol=1e-10 * closed.P0)
        assert RUST.prepare(g).update(start, du).states is None


class CountingFree(mc.MohrCoulomb):
    """Mohr-Coulomb that says it keeps one state variable (and changes it
    never): the state has to go through and come back."""
    n_state = 1


class TestALawWithAState:
    def test_the_ring_with_rust(self):
        law = CountingFree(MC0.young, MC0.poisson, MC0.cohesion, MC0.phi, math.radians(15.0))
        mesh, m = _hole.model(*COARSE, law)
        n = 3 * len(mesh.elements)
        initial = [(float(k),) for k in range(n)]
        runs = {v.name: solver.solve_stage(m, [_hole.FIELD] * n, [0.0] * (2 * len(mesh.nodes)),
                                           5, 1e-10, 25, 4, v, initial_states=initial)
                for v in (solver.REFERENCE, RUST)}
        ref, rust = runs["reference"], runs["rust"]
        assert ref.states == rust.states == initial
        assert np.allclose(rust.stresses, ref.stresses, rtol=1e-10, atol=1e-10 * closed.P0)
        assert rust.modes == ref.modes and any(ref.modes)
