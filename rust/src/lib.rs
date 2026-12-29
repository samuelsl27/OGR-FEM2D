// SPDX-License-Identifier: AGPL-3.0-or-later
// Copyright (C) 2026 Samuel Sáez López
//! The Rust variant of the engine, module ogr_fem2d._engine (spec 001, T12;
//! ADR-0001). The Python side is ogr_fem2d/engine/compiled.py, which puts it
//! behind the common interface (ogr_fem2d/engine/interface.py).
//!
//! The linear solver since spec 011 (B1): `SparseLu`, the sparse LU of faer
//! on the free degrees of freedom (rust/src/sparse.rs), and `set_threads`.
//!
//! Three functions, all on NumPy arrays of float64 (int64 for node numbers):
//!
//! * `integrate(materials, start, strains, states)`: the constitutive
//!   integration of every point;
//! * `internal_forces(nodes, dndx, dndy, weight, stresses, n_dofs, n_over_r)`;
//! * `update(nodes, dndx, dndy, weight, materials, start, du, n_over_r,
//!   states)`: THE call per global iteration: strains, stresses, internal
//!   forces, tangents and the stiffness weight B^T D B of every point.
//!
//! The material table has MATERIAL_WIDTH columns (interface.py): the kind
//! of law, E, nu and the law's parameters, and in the last one the viscous
//! term of spec 011 (D16). The state variables of every
//! point (spec 008, D2), (n, m) with m from 0 up, come in at the step start
//! and go out at its end; every law reads and writes its own first ones and
//! leaves the rest as they came. With the stress, every point gives its
//! mode of failure (bits: 1 shear, 2 tension, 4 residual; spec 008, D11).
//!
//! The elements are triangles of k nodes, k = 3 or 6, read from the width
//! of `nodes` (spec 002, T4). `n_over_r`, the N_a / r of every point, is
//! given in axisymmetry and left out (None) in plane strain (spec 002, T5);
//! in `integrate` axisymmetry is the four columns of `strains`. Plane strain
//! has three strains and 3 x 3 tangents, axisymmetry four and 4 x 4.
//!
//! Mohr-Coulomb and Hoek-Brown run in plane strain and in axisymmetry
//! (spec 008, D12); Drucker-Prager in plane strain only: with four strains
//! its point fails. What is validated is the engine's business: it refuses
//! the model before it gets here (ogr_fem2d/engine/model.py).
//!
//! The inputs are read as C-contiguous slices and the outputs written into
//! vectors allocated once: nothing is allocated per point (the review before
//! the measure, spec 001, T13). A non-contiguous input raises ValueError.
//!
//! A point whose stress cannot be updated (the viscous apex, a strain that
//! is not finite) does not raise here: the functions return its index as
//! `failed` (-1 when all went well) with whether a number was not finite, and
//! the Python side raises the engine's StateUpdateError with the element and
//! point, as the other variants do.
//!
//! Nothing the module is given ends the process (spec 038, D9): every
//! function runs inside `guarded`, which turns a panic into a RuntimeError.
//! `__version__` is that of Cargo.toml: the version of the program in which
//! rust/ last changed (D11).
//!
//! One thread (spec 001, "Fuera de alcance").

mod drucker_prager;
mod elastic;
mod hoek_brown;
mod mohr_coulomb;
mod sparse;
mod triangle;

use numpy::ndarray::{Array1, Array2, Array3};
use numpy::{IntoPyArray, PyArray1, PyArray2, PyArray3, PyReadonlyArray1, PyReadonlyArray2, PyReadonlyArray3};
use pyo3::exceptions::{PyRuntimeError, PyValueError};
use pyo3::prelude::*;

use mohr_coulomb::{MohrCoulomb, Region};

/// Kinds of a row of the material table (interface.MATERIAL_COLUMNS).
const ELASTIC: f64 = 0.0;
const DRUCKER_PRAGER: f64 = 2.0;
const HOEK_BROWN: f64 = 3.0;
/// Columns of the material table (interface.MATERIAL_WIDTH).
const WIDTH: usize = 16;
/// Its last column: the viscous term of spec 011 (interface.VISCOSITY, D16),
/// read by Mohr-Coulomb and Drucker-Prager; 0 for every other law.
const VISCOSITY: usize = WIDTH - 1;
/// The bits of the mode of failure (laws.py).
const SHEAR: u8 = 1;
const TENSION: u8 = 2;
const RESIDUAL: u8 = 4;

/// The Mohr-Coulomb of a row: E, nu, c, phi, psi, whether there is a
/// tension cut-off and sigma_t (mohr_coulomb.py, table_row).
fn mohr_coulomb_of(row: &[f64]) -> MohrCoulomb {
    MohrCoulomb { young: row[1], poisson: row[2], cohesion: row[3], phi: row[4], psi: row[5],
                  tension: if row[6] != 0.0 { Some(row[7]) } else { None },
                  viscosity: row[VISCOSITY] }
}

/// The mode of failure of a region (mohr_coulomb.py, MODES).
fn mode_of(region: Region) -> u8 {
    let (shear, tension) = region.shear_and_tension();
    (if shear { SHEAR } else { 0 }) | (if tension { TENSION } else { 0 })
}

/// A 3 x 3 tangent in the top-left corner of a 4 x 4 one.
fn padded(d: [[f64; 3]; 3]) -> [[f64; 4]; 4] {
    let mut out = [[0.0; 4]; 4];
    for i in 0..3 {
        out[i][..3].copy_from_slice(&d[i]);
    }
    out
}

/// What one point gives: its stress, its mode of failure and its tangent
/// (4 x 4; in plane strain, the 3 x 3 one in its top-left corner), or Err
/// when the return has no solution.
type Point = Result<([f64; 4], u8, [[f64; 4]; 4]), ()>;

/// Why a point fails: its law refuses it, or a number is not finite (spec
/// 038, D9).
#[derive(Clone, Copy, PartialEq)]
enum Refused {
    ByItsLaw,
    NotFinite,
}

/// Whether a point of a brittle law is marked. The mark is the first value
/// of the state of the step start, which comes in ``state`` and leaves in
/// the same slice; the law only READS it (spec 008, D5 bis; mohr_coulomb.py,
/// integrate): unmarked, the peak law; marked, the residual one. The solver
/// writes the mark (solver.py). A law without residual values, or a call
/// without states, has no mark.
fn marked(row: &[f64], state: &mut [f64]) -> bool {
    if row[8] == 0.0 || state.is_empty() {
        return false;
    }
    let marked = state[0] != 0.0;
    state[0] = if marked { 1.0 } else { 0.0 };
    marked
}

/// The Mohr-Coulomb law of a point by its mark, and RESIDUAL for its mode
/// when it is the residual one (c_r, phi_r, sigma_t_r).
fn mohr_coulomb_at(row: &[f64], state: &mut [f64]) -> (MohrCoulomb, u8) {
    let peak = mohr_coulomb_of(row);
    if !marked(row, state) {
        return (peak, 0);
    }
    (MohrCoulomb { cohesion: row[9], phi: row[10],
                   tension: if row[6] != 0.0 { Some(row[11]) } else { None }, ..peak }, RESIDUAL)
}

/// The Hoek-Brown law of a point by its mark, as mohr_coulomb_at (m_b_r,
/// s_r, a_r).
fn hoek_brown_at(row: &[f64], state: &mut [f64]) -> (hoek_brown::HoekBrown, u8) {
    let peak = hoek_brown::HoekBrown { young: row[1], poisson: row[2], sigma_ci: row[3], mb: row[4],
                                       s: row[5], a: row[6], mg: row[7] };
    if !marked(row, state) {
        return (peak, 0);
    }
    (hoek_brown::HoekBrown { mb: row[9], s: row[10], a: row[11], ..peak }, RESIDUAL)
}

/// The mode of failure of a Hoek-Brown region (hoek_brown.py, MODES).
fn hoek_brown_mode(region: hoek_brown::HbRegion) -> u8 {
    match region {
        hoek_brown::HbRegion::Elastic => 0,
        hoek_brown::HbRegion::Apex => TENSION,
        _ => SHEAR,
    }
}

/// Stress update of one point with the material of its row. Three strains
/// are plane strain, four axisymmetry (spec 008, D12). A stress or a strain
/// that is not finite, given or found, is a point that cannot be updated
/// (spec 038, D9).
fn integrate_point(row: &[f64], start: [f64; 4], strain: &[f64], state: &mut [f64])
                   -> Result<([f64; 4], u8, [[f64; 4]; 4]), Refused> {
    let finite = |x: &[f64]| x.iter().all(|v| v.is_finite());
    if !finite(&start) || !finite(strain) {
        return Err(Refused::NotFinite);
    }
    let point = if strain.len() == 4 {
        integrate_axisymmetric(row, start, [strain[0], strain[1], strain[2], strain[3]], state)
    } else {
        integrate_plane_strain(row, start, [strain[0], strain[1], strain[2]], state)
    };
    match point {
        Ok(p) if finite(&p.0) => Ok(p),
        Ok(_) => Err(Refused::NotFinite),
        // a trial that overflows is refused by the law: it is told apart here
        Err(()) => {
            let d = if strain.len() == 4 {
                elastic::axisymmetric_stress_increment(row[1], row[2], [strain[0], strain[1], strain[2], strain[3]])
            } else {
                elastic::stress_increment(row[1], row[2], [strain[0], strain[1], strain[2]])
            };
            let trial = [start[0] + d[0], start[1] + d[1], start[2] + d[2], start[3] + d[3]];
            // its principal stresses are as large as twice its components
            Err(if finite(&trial.map(|x| 2.0 * x)) { Refused::ByItsLaw } else { Refused::NotFinite })
        }
    }
}

/// Runs the body of a function of the module: a panic (an index out of its
/// array, a bug) becomes a RuntimeError of Python with its message, and not
/// pyo3's PanicException, a BaseException that no ``except Exception``
/// takes and that ended the process (spec 038, D9).
pub(crate) fn guarded<T>(body: impl FnOnce() -> PyResult<T>) -> PyResult<T> {
    std::panic::catch_unwind(std::panic::AssertUnwindSafe(body)).unwrap_or_else(|what| {
        let said = what.downcast_ref::<&str>().map(|s| s.to_string())
            .or_else(|| what.downcast_ref::<String>().cloned())
            .unwrap_or_else(|| "no message".to_string());
        Err(PyRuntimeError::new_err(format!("the compiled engine failed: {said}")))
    })
}

/// integrate_point() in plane strain. The elastic and the Mohr-Coulomb
/// points are here and nothing else: the other laws and axisymmetry go
/// apart, in functions that are not inlined, so that this path costs what
/// it did before them (spec 008, the A/B cost: changelog v0.0.22).
fn integrate_plane_strain(row: &[f64], start: [f64; 4], strain: [f64; 3], state: &mut [f64]) -> Point {
    let (young, poisson) = (row[1], row[2]);
    if row[0] == ELASTIC {
        let d = elastic::stress_increment(young, poisson, strain);
        let stress = [start[0] + d[0], start[1] + d[1], start[2] + d[2], start[3] + d[3]];
        return Ok((stress, 0, padded(elastic::plane_strain_matrix(young, poisson))));
    }
    if row[0] == DRUCKER_PRAGER || row[0] == HOEK_BROWN {
        return integrate_other_plane_strain(row, start, strain, state);
    }
    let (m, residual) = mohr_coulomb_at(row, state);
    let u = mohr_coulomb::update(&m, start, strain).map_err(|_| ())?;
    Ok((u.stress, mode_of(u.region) | residual, padded(u.tangent)))
}

/// integrate_plane_strain() for Drucker-Prager and Hoek-Brown.
#[inline(never)]
fn integrate_other_plane_strain(row: &[f64], start: [f64; 4], strain: [f64; 3], state: &mut [f64]) -> Point {
    if row[0] == DRUCKER_PRAGER {
        let m = drucker_prager::DruckerPrager { young: row[1], poisson: row[2], cohesion: row[3],
                                                phi: row[4], psi: row[5], fit: row[6] as u8,
                                                viscosity: row[VISCOSITY] };
        let (s, region, d) = drucker_prager::update(&m, start, strain).map_err(|_| ())?;
        return Ok((s, if region == drucker_prager::DpRegion::Elastic { 0 } else { SHEAR }, padded(d)));
    }
    let (m, residual) = hoek_brown_at(row, state);
    let (s, region, d) = hoek_brown::update(&m, start, strain).map_err(|_| ())?;
    Ok((s, hoek_brown_mode(region) | residual, padded(d)))
}

/// integrate_point() in axisymmetry: the elastic law, Mohr-Coulomb and
/// Hoek-Brown (spec 008, D12 as amended with case 012). Drucker-Prager is
/// plane strain only: the engine refuses it in axisymmetry before it gets
/// here, and its point fails.
#[inline(never)]
fn integrate_axisymmetric(row: &[f64], start: [f64; 4], strain: [f64; 4], state: &mut [f64]) -> Point {
    let (young, poisson) = (row[1], row[2]);
    if row[0] == ELASTIC {
        let d = elastic::axisymmetric_stress_increment(young, poisson, strain);
        let stress = [start[0] + d[0], start[1] + d[1], start[2] + d[2], start[3] + d[3]];
        return Ok((stress, 0, elastic::axisymmetric_matrix(young, poisson)));
    }
    if row[0] == DRUCKER_PRAGER {
        return Err(());
    }
    if row[0] == HOEK_BROWN {
        let (m, residual) = hoek_brown_at(row, state);
        let (s, region, d) = hoek_brown::update_axisymmetric(&m, start, strain).map_err(|_| ())?;
        return Ok((s, hoek_brown_mode(region) | residual, d));
    }
    let (m, residual) = mohr_coulomb_at(row, state);
    let u = mohr_coulomb::update_axisymmetric(&m, start, strain).map_err(|_| ())?;
    Ok((u.stress, mode_of(u.region) | residual, u.tangent))
}

/// The data of a C-contiguous array as a slice (the Python side,
/// compiled.py, makes them contiguous).
fn data<'a, T: numpy::Element, D: numpy::ndarray::Dimension>(
    a: &'a numpy::ndarray::ArrayView<'a, T, D>,
    name: &str,
) -> PyResult<&'a [T]> {
    a.as_slice()
        .ok_or_else(|| PyValueError::new_err(format!("{name} is not C-contiguous")))
}

fn stress_at(start: &[f64], p: usize) -> [f64; 4] {
    [start[4 * p], start[4 * p + 1], start[4 * p + 2], start[4 * p + 3]]
}

/// Writes the stress, the c x c tangent, the flag and the mode of point p
/// into the outputs.
#[allow(clippy::too_many_arguments)]
fn store(p: usize, s: [f64; 4], d: &[[f64; 4]; 4], c: usize, mode: u8,
         stresses: &mut [f64], tangents: &mut [f64], plastic: &mut [bool], modes: &mut [u8]) {
    stresses[4 * p..4 * p + 4].copy_from_slice(&s);
    for i in 0..c {
        tangents[c * c * p + c * i..c * c * p + c * i + c].copy_from_slice(&d[i][..c]);
    }
    plastic[p] = mode != 0;
    modes[p] = mode;
}

/// The state variables of the step start, (n, m), copied into the output
/// that every law then changes in place; (n, 0) when none is given.
fn check_width(materials: &numpy::ndarray::ArrayView2<'_, f64>) -> PyResult<()> {
    if materials.ncols() != WIDTH {
        return Err(PyValueError::new_err(format!(
            "the material table has {} columns, not {WIDTH}", materials.ncols())));
    }
    Ok(())
}

fn states_in(states: &Option<PyReadonlyArray2<'_, f64>>, n: usize) -> PyResult<(Vec<f64>, usize)> {
    match states {
        Some(a) => {
            let a = a.as_array();
            if a.nrows() != n {
                return Err(PyValueError::new_err(format!("{} rows of states for {n} points", a.nrows())));
            }
            Ok((data(&a, "states")?.to_vec(), a.ncols()))
        }
        None => Ok((Vec::new(), 0)),
    }
}

type Integrated<'py> = (
    Bound<'py, PyArray2<f64>>,
    Bound<'py, PyArray1<bool>>,
    Bound<'py, PyArray3<f64>>,
    (i64, bool),
    Bound<'py, PyArray2<f64>>,
    Bound<'py, PyArray1<u8>>,
);

/// The constitutive integration of every point.
#[pyfunction]
#[pyo3(signature = (materials, start, strains, states=None))]
fn integrate<'py>(
    py: Python<'py>,
    materials: PyReadonlyArray2<'py, f64>,
    start: PyReadonlyArray2<'py, f64>,
    strains: PyReadonlyArray2<'py, f64>,
    states: Option<PyReadonlyArray2<'py, f64>>,
) -> PyResult<Integrated<'py>> {
    guarded(|| {
        let (materials, start, strains) = (materials.as_array(), start.as_array(), strains.as_array());
        check_width(&materials)?;
        let (n, c) = (start.nrows(), strains.ncols());
        let (m, s0, eps) = (data(&materials, "materials")?, data(&start, "start")?, data(&strains, "strains")?);
        let (mut a, w) = states_in(&states, n)?;
        let mut stresses = vec![0.0; 4 * n];
        let mut tangents = vec![0.0; c * c * n];
        let mut plastic = vec![false; n];
        let mut modes = vec![0u8; n];
        let mut failed = (-1i64, false);
        for p in 0..n {
            match integrate_point(&m[WIDTH * p..WIDTH * p + WIDTH], stress_at(s0, p), &eps[c * p..c * p + c],
                                  &mut a[w * p..w * p + w]) {
                Ok((s, mode, d)) => store(p, s, &d, c, mode, &mut stresses, &mut tangents, &mut plastic, &mut modes),
                Err(why) => {
                    failed = (p as i64, why == Refused::NotFinite);
                    break;
                }
            }
        }
        Ok((
            Array2::from_shape_vec((n, 4), stresses).unwrap().into_pyarray(py),
            Array1::from(plastic).into_pyarray(py),
            Array3::from_shape_vec((n, c, c), tangents).unwrap().into_pyarray(py),
            failed,
            Array2::from_shape_vec((n, w), a).unwrap().into_pyarray(py),
            Array1::from(modes).into_pyarray(py),
        ))
    })
}

/// int B^T sigma dA, assembled.
#[pyfunction]
#[pyo3(signature = (nodes, dndx, dndy, weight, stresses, n_dofs, n_over_r=None))]
#[allow(clippy::too_many_arguments)]
fn internal_forces<'py>(
    py: Python<'py>,
    nodes: PyReadonlyArray2<'py, i64>,
    dndx: PyReadonlyArray2<'py, f64>,
    dndy: PyReadonlyArray2<'py, f64>,
    weight: PyReadonlyArray1<'py, f64>,
    stresses: PyReadonlyArray2<'py, f64>,
    n_dofs: usize,
    n_over_r: Option<PyReadonlyArray2<'py, f64>>,
) -> PyResult<Bound<'py, PyArray1<f64>>> {
    guarded(|| {
        let (nodes, dndx, dndy, weight, stresses) =
            (nodes.as_array(), dndx.as_array(), dndy.as_array(), weight.as_array(), stresses.as_array());
        let hoop = n_over_r.as_ref().map(|a| a.as_array());
        let k = nodes.ncols();
        let (nd, dx, dy, w, s) = (data(&nodes, "nodes")?, data(&dndx, "dndx")?, data(&dndy, "dndy")?,
                                  data(&weight, "weight")?, data(&stresses, "stresses")?);
        let nr = match &hoop {
            Some(a) => Some(data(a, "n_over_r")?),
            None => None,
        };
        let mut f = vec![0.0; n_dofs];
        for p in 0..w.len() {
            let r = k * p..k * p + k;
            triangle::add_internal_forces(&nd[r.clone()], &dx[r.clone()], &dy[r.clone()], nr.map(|h| &h[r]),
                                          w[p], stress_at(s, p), &mut f);
        }
        Ok(Array1::from(f).into_pyarray(py))
    })
}

type Updated<'py> = (
    Bound<'py, PyArray2<f64>>,
    Bound<'py, PyArray1<f64>>,
    Bound<'py, PyArray1<bool>>,
    Bound<'py, PyArray3<f64>>,
    Bound<'py, PyArray2<f64>>,
    (i64, bool),
    Bound<'py, PyArray2<f64>>,
    Bound<'py, PyArray1<u8>>,
);

/// THE call per global iteration (ADR-0001).
#[pyfunction]
#[pyo3(signature = (nodes, dndx, dndy, weight, materials, start, du, n_over_r=None, states=None))]
#[allow(clippy::too_many_arguments)]
fn update<'py>(
    py: Python<'py>,
    nodes: PyReadonlyArray2<'py, i64>,
    dndx: PyReadonlyArray2<'py, f64>,
    dndy: PyReadonlyArray2<'py, f64>,
    weight: PyReadonlyArray1<'py, f64>,
    materials: PyReadonlyArray2<'py, f64>,
    start: PyReadonlyArray2<'py, f64>,
    du: PyReadonlyArray1<'py, f64>,
    n_over_r: Option<PyReadonlyArray2<'py, f64>>,
    states: Option<PyReadonlyArray2<'py, f64>>,
) -> PyResult<Updated<'py>> {
    guarded(|| {
        let (nodes, dndx, dndy, weight) = (nodes.as_array(), dndx.as_array(), dndy.as_array(), weight.as_array());
        let (materials, start, du) = (materials.as_array(), start.as_array(), du.as_array());
        check_width(&materials)?;
        let hoop = n_over_r.as_ref().map(|a| a.as_array());
        let (nd, dx, dy, w) = (data(&nodes, "nodes")?, data(&dndx, "dndx")?, data(&dndy, "dndy")?, data(&weight, "weight")?);
        let (m, s0, du) = (data(&materials, "materials")?, data(&start, "start")?, data(&du, "du")?);
        let nr = match &hoop {
            Some(a) => Some(data(a, "n_over_r")?),
            None => None,
        };
        let (n, k) = (w.len(), nodes.ncols());
        let c = if nr.is_some() { 4 } else { 3 };
        let size = 4 * k * k;
        let mut stresses = vec![0.0; 4 * n];
        let mut tangents = vec![0.0; c * c * n];
        let mut plastic = vec![false; n];
        let mut modes = vec![0u8; n];
        let (mut a, wa) = states_in(&states, n)?;
        let mut stiffness = vec![0.0; size * n];
        let mut f = vec![0.0; du.len()];
        let mut failed = (-1i64, false);
        for p in 0..n {
            let r = k * p..k * p + k;
            let (pn, px, py_) = (&nd[r.clone()], &dx[r.clone()], &dy[r.clone()]);
            let ph = nr.map(|h| &h[r]);
            let eps = triangle::strain(pn, px, py_, ph, du);
            let (s, mode, d) = match integrate_point(&m[WIDTH * p..WIDTH * p + WIDTH], stress_at(s0, p), &eps[..c],
                                                     &mut a[wa * p..wa * p + wa]) {
                Ok(result) => result,
                Err(why) => {
                    failed = (p as i64, why == Refused::NotFinite);
                    break;
                }
            };
            store(p, s, &d, c, mode, &mut stresses, &mut tangents, &mut plastic, &mut modes);
            triangle::add_internal_forces(pn, px, py_, ph, w[p], s, &mut f);
            let kp = &mut stiffness[size * p..size * p + size];
            match ph {
                Some(h) => triangle::axisymmetric_point_stiffness(px, py_, h, w[p], &d, kp),
                None => triangle::point_stiffness(px, py_, w[p], &d, kp),
            }
        }
        Ok((
            Array2::from_shape_vec((n, 4), stresses).unwrap().into_pyarray(py),
            Array1::from(f).into_pyarray(py),
            Array1::from(plastic).into_pyarray(py),
            Array3::from_shape_vec((n, c, c), tangents).unwrap().into_pyarray(py),
            Array2::from_shape_vec((n, size), stiffness).unwrap().into_pyarray(py),
            failed,
            Array2::from_shape_vec((n, wa), a).unwrap().into_pyarray(py),
            Array1::from(modes).into_pyarray(py),
        ))
    })
}

/// The elastic stiffness of the elements, sum_p w_p B_p^T D_p B_p (spec 038,
/// D13): `which` is the row of `ds` with the D of each point (3 x 3 on
/// (eps_x, eps_y, gamma_xy), or 4 x 4 on (eps_r, eps_z, eps_theta, gamma_rz)
/// with `n_over_r`), and `block` the block each point adds to, below
/// `n_blocks`. One row per block, 2k x 2k row-major.
#[pyfunction]
#[pyo3(signature = (dndx, dndy, weight, which, ds, block, n_blocks, n_over_r=None))]
fn elastic_stiffness<'py>(
    py: Python<'py>,
    dndx: PyReadonlyArray2<'py, f64>,
    dndy: PyReadonlyArray2<'py, f64>,
    weight: PyReadonlyArray1<'py, f64>,
    which: PyReadonlyArray1<'py, i64>,
    ds: PyReadonlyArray3<'py, f64>,
    block: PyReadonlyArray1<'py, i64>,
    n_blocks: usize,
    n_over_r: Option<PyReadonlyArray2<'py, f64>>,
) -> PyResult<Bound<'py, PyArray2<f64>>> {
    guarded(|| {
        let (bx, by) = (dndx.as_slice()?, dndy.as_slice()?);
        let (w, which, block) = (weight.as_slice()?, which.as_slice()?, block.as_slice()?);
        let hoop = match &n_over_r {
            Some(a) => Some(a.as_slice()?),
            None => None,
        };
        let ds = ds.as_array();
        let size = if hoop.is_some() { 4 } else { 3 };
        if ds.shape()[1] != size || ds.shape()[2] != size {
            return Err(PyValueError::new_err("D is 3 x 3 in plane strain and 4 x 4 in axisymmetry"));
        }
        let nn = dndx.as_array().shape()[1];
        let mm = 4 * nn * nn;
        let mut out = vec![0.0f64; n_blocks * mm];
        let mut k = vec![0.0f64; mm];
        for p in 0..w.len() {
            let mut d = [[0.0f64; 4]; 4];
            for r in 0..size {
                for c in 0..size {
                    d[r][c] = ds[[which[p] as usize, r, c]];
                }
            }
            let at = p * nn..(p + 1) * nn;
            match hoop {
                Some(nr) => triangle::axisymmetric_point_stiffness(
                    &bx[at.clone()], &by[at.clone()], &nr[at], w[p], &d, &mut k),
                None => triangle::point_stiffness(&bx[at.clone()], &by[at], w[p], &d, &mut k),
            }
            let b = block[p] as usize;
            for (o, v) in out[b * mm..(b + 1) * mm].iter_mut().zip(&k) {
                *o += v;
            }
        }
        Ok(Array2::from_shape_vec((n_blocks, mm), out).unwrap().into_pyarray(py))
    })
}

#[pymodule]
fn _engine(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add("__version__", env!("CARGO_PKG_VERSION"))?;
    m.add_function(wrap_pyfunction!(integrate, m)?)?;
    m.add_function(wrap_pyfunction!(internal_forces, m)?)?;
    m.add_function(wrap_pyfunction!(update, m)?)?;
    m.add_function(wrap_pyfunction!(elastic_stiffness, m)?)?;
    // the linear solver (spec 011, B1): faer's sparse LU, sequential by default
    faer::set_global_parallelism(faer::Par::Seq);
    m.add_class::<sparse::SparseLu>()?;
    m.add_function(wrap_pyfunction!(sparse::set_threads, m)?)?;
    Ok(())
}
