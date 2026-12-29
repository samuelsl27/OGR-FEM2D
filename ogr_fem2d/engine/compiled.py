# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The Rust variant of the engine behind the common interface (spec 001, T12):
a thin layer over the compiled module ogr_fem2d._engine (rust/src/lib.rs).

The module is built with maturin (``maturin develop --release`` in the
project's environment, or the wheel). Importing this file without it raises
ImportError, so tests/_variants.py notices that the variant is missing.

All the work per integration point is in Rust; here only the arrays are put
in the layout the module expects (contiguous float64 and int64) and a point
the module could not update is turned into the engine's StateUpdateError,
with its element and point, as the other variants report it. Nothing given to
the module ends the process (spec 038, D9): a panic in Rust is a
RuntimeError here.

Triangles of three and of six nodes, in plane strain and in axisymmetry
(spec 002, T13): the module reads k from the width of ``nodes``, and gets
the N_a / r of every point when the geometry has them. Mohr-Coulomb in
axisymmetry is refused in Rust with the reference's ValueError (D6).

Author: Samuel Sáez López
"""
from __future__ import annotations

import numpy as np

from ogr_fem2d import _engine
from ogr_fem2d.engine import interface
from ogr_fem2d.engine.reference.solver import StateUpdateError

#: why each law of the module refuses a point (its kind in the table)
_REFUSED = {
    interface.DRUCKER_PRAGER: "return to the Drucker-Prager apex with psi = 0: the flow rule "
                              "produces no volumetric plastic strain (de Souza Neto et al. "
                              "2008, p. 327)",
    interface.HOEK_BROWN: "no Hoek-Brown return satisfies its conditions, or a return to its "
                          "apex with m_g = 0 (Clausen 2007, §6.4)",
}
_REFUSED_OTHER = "no return of the law satisfies its conditions"
#: the same refusal with the viscous term in the row (spec 011, D16)
_REFUSED_VISCOUS = ("return to the apex with the viscous term, or to more surfaces "
                    "than without it: it has no source (spec 011, D16)")


def _check_viscous(materials: np.ndarray) -> None:
    """The viscous term only where the reference takes it (spec 011, D15):
    Mohr-Coulomb without the brittle drop and Drucker-Prager; the same
    refusals and words as the laws of the reference."""
    viscous = materials[:, interface.VISCOSITY] != 0.0
    if np.any(materials[:, interface.VISCOSITY] < 0.0):
        raise ValueError("the viscous term cannot be negative (spec 011, D16)")
    kinds = materials[viscous, 0]
    if np.any(kinds == interface.HOEK_BROWN):
        raise ValueError("Hoek-Brown has no viscous term: it is out of spec 011 (D15)")
    if np.any((kinds == interface.MOHR_COULOMB) & (materials[viscous, 8] != 0.0)):
        raise ValueError("the viscous term is not for a law with the brittle drop to "
                         "residual values (spec 011, D15)")


def _f64(a) -> np.ndarray:
    return np.ascontiguousarray(a, dtype=np.float64)


class _Prepared:
    def __init__(self, g: interface.Geometry):
        self.g = g
        self.nodes = np.ascontiguousarray(g.nodes, dtype=np.int64)
        self.dndx, self.dndy = _f64(g.dndx), _f64(g.dndy)
        self.weight, self.materials = _f64(g.weight), _f64(g.materials)
        if interface.viscous_rows(self.materials):
            _check_viscous(self.materials)
        self.n_over_r = None if g.n_over_r is None else _f64(g.n_over_r)

    def _check(self, failed: tuple[int, bool]) -> None:
        """``failed``: the first point the module could not update (-1:
        none), and whether it was for a number that is not finite."""
        k, not_finite = failed
        if k < 0:
            return
        if not_finite:
            why = interface.NOT_FINITE
        elif self.materials[k, interface.VISCOSITY] != 0.0:
            why = _REFUSED_VISCOUS
        else:
            why = _REFUSED.get(int(self.materials[k, 0]), _REFUSED_OTHER)
        raise StateUpdateError(int(self.g.element[k]), int(self.g.index[k]), None, None, why)

    def internal_forces(self, stresses):
        return _engine.internal_forces(self.nodes, self.dndx, self.dndy,
                                       self.weight, _f64(stresses),
                                       self.g.n_dofs, self.n_over_r)

    def integrate(self, start, strains, states=None):
        stresses, plastic, tangents, failed, out_states, modes = _engine.integrate(
            self.materials, _f64(start), _f64(strains),
            None if states is None else _f64(states))
        self._check(failed)
        return interface.Integration(stresses, plastic, tangents,
                                     None if states is None else out_states, modes)

    def update(self, start, du, states=None):
        (stresses, f_int, plastic, tangents, stiffness, failed, out_states,
         modes) = _engine.update(self.nodes, self.dndx, self.dndy, self.weight,
                                 self.materials, _f64(start), _f64(du), self.n_over_r,
                                 None if states is None else _f64(states))
        self._check(failed)
        return interface.PointsUpdate(stresses, f_int, plastic, tangents,
                                      stiffness, None if states is None else out_states,
                                      modes)


class RustVariant:
    """The Rust variant behind the common interface (spec 001, T12); since
    spec 011 (B2) with its own linear solver: the free part assembled with a
    map and factorised by faer's sparse LU (rust/src/sparse.rs)."""
    name = "rust"

    def prepare(self, g: interface.Geometry):
        """The arrays for the module; a table with rows of the power curve
        or of the anisotropic elasticity, which have no Rust implementation,
        is integrated by the reference (spec 020, D10; spec 022, D9), the
        whole stage, and the result says so."""
        if np.any(np.isin(np.asarray(g.materials)[:, 0], interface.PYTHON_ONLY)):
            from ogr_fem2d.engine.reference.solver import REFERENCE
            return REFERENCE.prepare(g)
        return _Prepared(g)

    def elastic_stiffness(self, g: interface.Geometry, which, ds, block, n_blocks: int):
        """sum_p w B^T D B of each block of points (spec 038, D13), one row
        per block: ``which`` the matrix of ``ds`` of each point, whatever
        the law it comes from, and ``block`` the block it adds to."""
        return _engine.elastic_stiffness(
            _f64(g.dndx), _f64(g.dndy), _f64(g.weight),
            np.ascontiguousarray(which, dtype=np.int64), _f64(ds),
            np.ascontiguousarray(block, dtype=np.int64), int(n_blocks),
            None if g.n_over_r is None else _f64(g.n_over_r))

    def linear_solver(self, rows, cols, n_dofs: int, free):
        """The solver of the pattern (``rows``, ``cols``) on the ``free``
        dofs: ``factorize(values)`` (the number of free dofs with no
        stiffness, or 0; RuntimeError on a zero pivot, MemoryError
        when there is no memory for the factors) and ``solve(rhs)``."""
        return _engine.SparseLu(np.ascontiguousarray(rows, dtype=np.int64),
                                np.ascontiguousarray(cols, dtype=np.int64), int(n_dofs),
                                np.ascontiguousarray(free, dtype=np.int64))


RUST = RustVariant()
