// SPDX-License-Identifier: AGPL-3.0-or-later
// Copyright (C) 2026 Samuel Sáez López
//
// The linear solver of the Rust variant (spec 011, part of the solver, B1;
// D2, D6, D8): the global stiffness assembled into the free degrees of
// freedom with a map made once, and factorised by the sparse LU of `faer`
// (MIT), its symbolic analysis made once per pattern and its numeric
// factorisation at every iteration.
//
// * The pattern is that of the engine (`interface.stiffness_pattern`, or the
//   element-by-element one of the elastic stiffness): entry k of the values
//   goes to (rows[k], cols[k]). The map sends it to its place in the CSC of
//   the free degrees of freedom (row indices sorted in each column), or
//   nowhere when its row or its column is constrained. The values of an
//   iteration are summed there IN THEIR ORDER (k = 0, 1, ...): the same
//   inputs give the same bits.
// * LU always (D6): the tangent with psi < phi is not symmetric.
// * A free degree of freedom whose row has no stiffness at all (a node whose
//   points are all at the apex, D^ep = 0) is counted before factorising and
//   reported (spec 007, T5a); a zero pivot is an error with its words, and so
//   is a solution that is not finite (a zero pivot faer did not stop at).
// * Memory refused to an analysis or to a factorisation is a MemoryError and
//   not a zero pivot: it says nothing of the matrix, and as a singular
//   tangent it made a trial of the strength reduction count as one that does
//   not converge (038-11, v0.0.188). The arrays of this file as long as the
//   pattern are asked for the same way (`room`): `vec!` ends the process when
//   it is refused.
// * The threads are faer's global setting (`set_threads`): one by default.
//
// Author: Samuel Sáez López

use faer::linalg::solvers::Solve;
use faer::sparse::linalg::solvers::{Lu, SymbolicLu};
use faer::sparse::linalg::LuError;
use faer::sparse::{FaerError, SparseColMatRef, SymbolicSparseColMatRef};
use faer::{Mat, Par};
use numpy::{IntoPyArray, PyArray1, PyReadonlyArray1};
use pyo3::exceptions::{PyMemoryError, PyRuntimeError, PyValueError};
use pyo3::prelude::*;

use crate::guarded;

/// The error of a system of `n` unknowns that faer had no memory for.
fn no_memory(n: usize) -> PyErr {
    PyMemoryError::new_err(format!("not enough memory to factorise a system of {n} unknowns"))
}

/// An empty vector with room for `len` values, or `no_memory(n)`.
fn room<T>(len: usize, n: usize) -> PyResult<Vec<T>> {
    let mut v = Vec::new();
    v.try_reserve_exact(len).map_err(|_| no_memory(n))?;
    Ok(v)
}

/// `len` values `x`, or `no_memory(n)`.
fn filled<T: Clone>(x: T, len: usize, n: usize) -> PyResult<Vec<T>> {
    let mut v = room(len, n)?;
    v.resize(len, x);
    Ok(v)
}

/// The solver of one pattern and one set of free degrees of freedom.
#[pyclass(module = "ogr_fem2d._engine")]
pub struct SparseLu {
    n: usize,
    col_ptr: Vec<usize>,
    row_idx: Vec<usize>,
    /// entry of the pattern -> its place in the CSC values, or usize::MAX
    map: Vec<usize>,
    symbolic: SymbolicLu<usize>,
    values: Vec<f64>,
    lu: Option<Lu<usize, f64>>,
}

#[pymethods]
impl SparseLu {
    /// `rows`, `cols`: the pattern; `n_dofs`: the size of the whole system;
    /// `free`: the free degrees of freedom, in their order in the system
    /// solved.
    #[new]
    fn new(
        rows: PyReadonlyArray1<'_, i64>,
        cols: PyReadonlyArray1<'_, i64>,
        n_dofs: usize,
        free: PyReadonlyArray1<'_, i64>,
    ) -> PyResult<Self> {
        guarded(|| {
            let rows = rows.as_slice()?;
            let cols = cols.as_slice()?;
            let free = free.as_slice()?;
            if rows.len() != cols.len() {
                return Err(PyValueError::new_err("rows and cols of different lengths"));
            }
            let n = free.len();
            let mut local = filled(usize::MAX, n_dofs, n)?;
            for (k, &d) in free.iter().enumerate() {
                if d < 0 || d as usize >= n_dofs {
                    return Err(PyValueError::new_err("a free dof outside the system"));
                }
                local[d as usize] = k;
            }
            // the distinct (column, row) of the free part, sorted
            let mut keyed: Vec<(usize, usize, usize)> = room(rows.len(), n)?;
            for k in 0..rows.len() {
                let (r, c) = (rows[k], cols[k]);
                if r < 0 || c < 0 || r as usize >= n_dofs || c as usize >= n_dofs {
                    return Err(PyValueError::new_err("an entry outside the system"));
                }
                let (lr, lc) = (local[r as usize], local[c as usize]);
                if lr != usize::MAX && lc != usize::MAX {
                    keyed.push((lc, lr, k));
                }
            }
            keyed.sort_unstable();
            let distinct = keyed.chunk_by(|a, b| (a.0, a.1) == (b.0, b.1)).count();
            let mut col_ptr = filled(0usize, n + 1, n)?;
            let mut row_idx = room(distinct, n)?;
            let mut map = filled(usize::MAX, rows.len(), n)?;
            let mut last: Option<(usize, usize)> = None;
            for &(c, r, k) in &keyed {
                if last != Some((c, r)) {
                    row_idx.push(r);
                    col_ptr[c + 1] += 1;
                    last = Some((c, r));
                }
                map[k] = row_idx.len() - 1;
            }
            for c in 0..n {
                col_ptr[c + 1] += col_ptr[c];
            }
            let symbolic = {
                let s = SymbolicSparseColMatRef::new_checked(n, n, &col_ptr, None, &row_idx);
                SymbolicLu::try_new(s)
                    .map_err(|e| match e {
                        FaerError::OutOfMemory => no_memory(n),
                        _ => PyRuntimeError::new_err(format!("symbolic LU: {e:?}")),
                    })?
            };
            let values = filled(0.0, row_idx.len(), n)?;
            Ok(Self { n, col_ptr, row_idx, map, symbolic, values, lu: None })
        })
    }

    /// Assemble the values of the pattern (in their order) and factorise;
    /// the number of free degrees of freedom whose row has no stiffness (the
    /// matrix is not factorised then), or 0. RuntimeError on a zero pivot,
    /// MemoryError when there is no memory for it.
    fn factorize(&mut self, values: PyReadonlyArray1<'_, f64>) -> PyResult<usize> {
        guarded(|| {
            let values = values.as_slice()?;
            if values.len() != self.map.len() {
                return Err(PyValueError::new_err("one value per entry of the pattern"));
            }
            self.values.iter_mut().for_each(|v| *v = 0.0);
            for (k, &v) in values.iter().enumerate() {
                let at = self.map[k];
                if at != usize::MAX {
                    self.values[at] += v;
                }
            }
            let mut row_max = filled(0.0f64, self.n, self.n)?;
            for c in 0..self.n {
                for at in self.col_ptr[c]..self.col_ptr[c + 1] {
                    let r = self.row_idx[at];
                    row_max[r] = row_max[r].max(self.values[at].abs());
                }
            }
            let empty = row_max.iter().filter(|&&m| m == 0.0).count();
            self.lu = None;
            if empty > 0 {
                return Ok(empty);
            }
            let s = SymbolicSparseColMatRef::new_checked(self.n, self.n, &self.col_ptr, None,
                                                        &self.row_idx);
            let a = SparseColMatRef::new(s, &self.values);
            let lu = Lu::try_new_with_symbolic(self.symbolic.clone(), a)
                .map_err(|e| match e {
                    LuError::Generic(FaerError::OutOfMemory) => no_memory(self.n),
                    _ => PyRuntimeError::new_err(format!("the LU is singular: {e:?}")),
                })?;
            self.lu = Some(lu);
            Ok(0)
        })
    }

    /// x with A x = rhs (the free degrees of freedom).
    fn solve<'py>(&self, py: Python<'py>, rhs: PyReadonlyArray1<'_, f64>)
        -> PyResult<Bound<'py, PyArray1<f64>>> {
        guarded(|| {
            let rhs = rhs.as_slice()?;
            if rhs.len() != self.n {
                return Err(PyValueError::new_err("one value per free dof"));
            }
            let lu = self.lu.as_ref().ok_or_else(|| PyRuntimeError::new_err("not factorised"))?;
            let mut x = Mat::<f64>::from_fn(self.n, 1, |i, _| rhs[i]);
            lu.solve_in_place(x.as_mut());
            let out: Vec<f64> = (0..self.n).map(|i| x[(i, 0)]).collect();
            if out.iter().any(|v| !v.is_finite()) {
                // a zero pivot that faer did not stop at: the matrix is singular, as SuperLU
                // says it ("Factor is exactly singular"), and the increment is cut (spec 007, T2)
                return Err(PyRuntimeError::new_err(
                    "the LU is singular: the solution is not finite"));
            }
            Ok(out.into_pyarray(py))
        })
    }

    /// The number of distinct entries of the free part.
    #[getter]
    fn nnz(&self) -> usize {
        self.row_idx.len()
    }
}

/// faer's threads for every factorisation and solve of this process: 1 is
/// sequential (the default).
#[pyfunction]
pub fn set_threads(n: usize) {
    faer::set_global_parallelism(if n <= 1 { Par::Seq } else { Par::rayon(n) });
}
