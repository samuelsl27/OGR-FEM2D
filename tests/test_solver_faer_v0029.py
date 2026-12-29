# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.29 (spec 011, B1 and B2; D2, D6 to D8) — the linear solver of the Rust
variant: the free part assembled with a map and factorised by faer's sparse
LU (``_engine.SparseLu``, rust/src/sparse.rs); the reference keeps SuperLU
and is the oracle.

Invariants protected:

* **it solves what SuperLU solves**: the elastic stiffness of a mesh
  (symmetric) and a tangent with psi < phi (not symmetric), on the free
  degrees of freedom, to the tolerance of identity; the map sums the
  repeated entries of the pattern, and the constrained ones are left out;
* **the same inputs, the same bits**: two factorisations of the same values
  solve to the same bits;
* **a singular matrix is said, not solved**: a free degree of freedom with
  no stiffness is counted before factorising; a zero pivot (or a solution
  that is not finite) is an error, which cuts the increment as SuperLU's
  "exactly singular" does;
* **the identity of D7**: the strength reduction of the footing of case 008
  and of the coarse slope of the identities gives, with faer, the same
  trials, answers, factor and interval as with SuperLU, and the trials that
  converge the same iterations (one that does not may take another path of
  cuts);
* **the threads change no bit** (D8): with 1, 2 and 8 threads the same
  rows; one thread by default.

Mutations (v0.0.29, by hand on rust/src/sparse.rs, rebuilt): the row check
left out; the solution not checked for being finite. Each one makes a test
fail.
"""
from __future__ import annotations

import contextlib

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu

import _footing as ft
import _slope as sl
from ogr_fem2d import _engine
from ogr_fem2d.engine import interface
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb

MESH = ft.mesh_for(30.0, 30.0, 0.5, 1.5 ** 0.5)
DEFAULTS = dict(tolerance=1e-7, max_iterations=50, steps=20, max_cuts=4)


@contextlib.contextmanager
def _superlu():
    """The Rust variant with SuperLU (its own solver switched off)."""
    RUST.linear_solver = None
    try:
        yield
    finally:
        del RUST.linear_solver


def _system(law=ft.TRESCA):
    """The engine's model of the footing, its free dofs and its geometry."""
    m = ft.flexible(MESH, [ft.P_LIM], DEFAULTS, law)
    held = {2 * r.node + c for r in m.stages[0].restraints for c, on in ((0, r.x), (1, r.y))
            if on}
    model = solver.Model(list(m.nodes), list(m.elements),
                         [m.materials[k].law for k in m.element_material], frozenset(held),
                         m.analysis)
    n = 2 * len(m.nodes)
    free = np.array([d for d in range(n) if d not in held], dtype=np.int64)
    return model, free, n


def _superlu_solve(k: coo_matrix, free, rhs):
    return splu(k.tocsr()[free][:, free].tocsc()).solve(rhs)


class TestItSolves:
    def test_the_elastic_stiffness(self):
        model, free, n = _system()
        k = solver.stiffness(model)
        ls = RUST.linear_solver(k.row, k.col, n, free)
        assert ls.factorize(k.data) == 0
        rhs = np.random.default_rng(1).standard_normal(len(free))
        want = _superlu_solve(k, free, rhs)
        got = ls.solve(rhs)
        assert np.allclose(got, want, rtol=1e-9, atol=1e-12 * np.abs(want).max())
        assert ls.factorize(k.data) == 0 and np.array_equal(ls.solve(rhs), got)  # same bits
        assert ls.nnz == k.tocsr()[free][:, free].nnz               # what it says it holds

    def test_a_tangent_that_is_not_symmetric(self):
        law = MohrCoulomb(ft.E, ft.NU, ft.C, np.radians(30.0), 0.0)
        model, free, n = _system(law)
        pts = solver.integration_points(model)
        g = solver.geometry(model, pts)
        prepared = RUST.prepare(g)
        # a simple shear of 1 % (c / G is about 0.1 %): the points yield, psi = 0 < phi
        du = np.zeros(n)
        du[0::2] = 0.01 * np.array([y for _x, y in model.nodes])
        got = prepared.update(np.zeros((len(pts), 4)), du)
        assert got.plastic.any()
        rows, cols = interface.stiffness_pattern(g)
        values = got.stiffness.ravel()
        k = coo_matrix((values, (rows, cols)), shape=(n, n))
        dense = k.tocsr()[free][:, free]
        assert abs(dense - dense.T).max() > 1e-6 * abs(dense).max()       # not symmetric
        ls = RUST.linear_solver(rows, cols, n, free)
        assert ls.factorize(values) == 0
        rhs = np.random.default_rng(2).standard_normal(len(free))
        want = _superlu_solve(k, free, rhs)
        assert np.allclose(ls.solve(rhs), want, rtol=1e-8, atol=1e-11 * np.abs(want).max())


class TestSingular:
    def test_a_dof_with_no_stiffness(self):
        model, free, n = _system()
        k = solver.stiffness(model)
        data = k.data.copy()
        node = next(d // 2 for d in free if d % 2 == 0 and d + 1 in set(free))
        data[(k.row // 2 == node) | (k.col // 2 == node)] = 0.0
        ls = RUST.linear_solver(k.row, k.col, n, free)
        assert ls.factorize(data) == 2                    # its two dofs, both free
        try:
            ls.solve(np.ones(len(free)))
        except RuntimeError as err:
            assert "not factorised" in str(err)
        else:
            raise AssertionError("solved without a factorisation")

    def test_a_zero_pivot(self):
        rows = np.array([0, 0, 1, 1], dtype=np.int64)
        cols = np.array([0, 1, 0, 1], dtype=np.int64)
        ls = RUST.linear_solver(rows, cols, 2, np.array([0, 1], dtype=np.int64))
        try:
            ls.factorize(np.array([1.0, 2.0, 2.0, 4.0]))   # rank 1
            ls.solve(np.array([1.0, 1.0]))
        except RuntimeError as err:
            assert "singular" in str(err), err
        else:
            raise AssertionError("a singular matrix solved")


class TestTheIdentityOfD7:
    def test_the_same_trials(self):
        foot = ft.flexible(MESH, [0.9 * ft.P_LIM], DEFAULTS)
        for model in (foot, sl.model(sl.mesh())):
            faer = sr.run(model, 0, sr.Settings(tolerance=0.01), variant=RUST).result
            with _superlu():
                lu = sr.run(model, 0, sr.Settings(tolerance=0.01), variant=RUST).result
            assert [(t.factor, t.converged) for t in faer.trials] == [
                (t.factor, t.converged) for t in lu.trials]
            assert (faer.factor, faer.interval) == (lu.factor, lu.interval)
            for a, b in zip(faer.trials, lu.trials):
                if a.converged:
                    assert a.payload.row.iterations == b.payload.row.iterations
                    ua, ub = (np.array(t.payload.outcome.displacement) for t in (a, b))
                    assert np.allclose(ua, ub, rtol=1e-7, atol=1e-9 * np.abs(ub).max())


class TestTheThreads:
    def test_no_bit_changes(self):
        model = ft.flexible(MESH, [0.9 * ft.P_LIM], DEFAULTS)
        rows = {}
        try:
            for n in (1, 2, 8):
                _engine.set_threads(n)
                rows[n] = [t.payload.row for t in sr.run(
                    model, 0, sr.Settings(tolerance=0.05), variant=RUST).result.trials]
        finally:
            _engine.set_threads(1)
        assert rows[1] == rows[2] == rows[8]
