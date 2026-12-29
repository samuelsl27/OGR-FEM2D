// SPDX-License-Identifier: AGPL-3.0-or-later
// Copyright (C) 2026 Samuel Sáez López
//! The generalized Hoek-Brown law in plane strain: the twin of
//! ogr_fem2d/engine/reference/hoek_brown.py, function by function, so that
//! the two can be read side by side (spec 008, RF-3, D8).
//!
//! Source: Clausen (2007), chapter 6: the criterion, Eq. (6.7); the apex,
//! Eq. (6.8); the potential, Eq. (6.13) with s_g = s, a_g = a; the returns
//! to the surface and to l_1, l_2 (Eqs. 6.19-6.31, 6.48-6.52) as one
//! implicit system each, solved by Newton with the step back of Eq. (6.24);
//! the apex by Eqs. (6.33)-(6.41); the region by §6.4.2; the tangent by the
//! derivative of the same system and the rotation term of Eq. (4.44). See
//! the reference's notes.

use crate::mohr_coulomb::{principal_in_plane, ReturnMappingError, TOLERANCE};

const MAX_NEWTON: usize = 60;
const RHO: f64 = 0.9;

/// The material (the reference's HoekBrown without the residual values,
/// which lib.rs turns into a second material).
#[derive(Clone, Copy, Debug)]
pub struct HoekBrown {
    pub young: f64,
    pub poisson: f64,
    pub sigma_ci: f64,
    pub mb: f64,
    pub s: f64,
    pub a: f64,
    pub mg: f64,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum HbRegion {
    Elastic,
    Surface,
    L1,
    L2,
    Apex,
}

impl HoekBrown {
    fn g(&self) -> f64 {
        self.young / (2.0 * (1.0 + self.poisson))
    }
    fn k(&self) -> f64 {
        self.young / (3.0 * (1.0 - 2.0 * self.poisson))
    }
    pub fn apex(&self) -> f64 {
        self.s * self.sigma_ci / self.mb
    }
}

fn base(m: &HoekBrown, s1: f64, mb: f64) -> f64 {
    m.s - mb * s1 / m.sigma_ci
}

/// Eq. (6.7); +inf beyond the apex.
pub fn yield_function(m: &HoekBrown, s1: f64, s3: f64) -> f64 {
    let b = base(m, s1, m.mb);
    if b < 0.0 {
        return f64::INFINITY;
    }
    s1 - s3 - m.sigma_ci * b.powf(m.a)
}

/// (k, dk/ds1) with mb (k) or mg (k_g): Eqs. (6.17), (6.18), (6.43).
fn kk(m: &HoekBrown, s1: f64, mb: f64) -> (f64, f64) {
    if mb == 0.0 {
        return (1.0, 0.0);
    }
    let b = base(m, s1, mb);
    (1.0 + m.a * mb * b.powf(m.a - 1.0),
     -m.a * (m.a - 1.0) * mb * mb / m.sigma_ci * b.powf(m.a - 2.0))
}

fn dp(m: &HoekBrown) -> [[f64; 3]; 3] {
    let (g, k) = (m.g(), m.k());
    let lam = k - 2.0 * g / 3.0;
    let mut d = [[lam; 3]; 3];
    for i in 0..3 {
        d[i][i] += 2.0 * g;
    }
    d
}

fn solve4(a: &[[f64; 4]; 4], b: &[f64; 4]) -> Option<[f64; 4]> {
    let mut rows = [[0.0; 5]; 4];
    for i in 0..4 {
        rows[i][..4].copy_from_slice(&a[i]);
        rows[i][4] = b[i];
    }
    for col in 0..4 {
        let mut pivot = col;
        for i in col..4 {
            if rows[i][col].abs() > rows[pivot][col].abs() {
                pivot = i;
            }
        }
        if rows[pivot][col] == 0.0 {
            return None;
        }
        rows.swap(col, pivot);
        for i in col + 1..4 {
            let f = rows[i][col] / rows[col][col];
            for j in 0..5 {
                rows[i][j] -= f * rows[col][j];
            }
        }
    }
    let mut x = [0.0; 4];
    for i in (0..4).rev() {
        let mut s = rows[i][4];
        for j in i + 1..4 {
            s -= rows[i][j] * x[j];
        }
        x[i] = s / rows[i][i];
    }
    Some(x)
}

/// (sigma, R, dR/dy, dsigma/dy) of a return (the reference's _system).
#[allow(clippy::type_complexity)]
fn system(m: &HoekBrown, kind: HbRegion, y: [f64; 4], trial: [f64; 3])
          -> ([f64; 3], [f64; 4], [[f64; 4]; 4], [[f64; 4]; 3]) {
    let d = dp(m);
    let (sig, dsig): ([f64; 3], [[f64; 4]; 3]);
    let mut flows: [(f64, [f64; 3], [f64; 3], usize); 2] = [(0.0, [0.0; 3], [0.0; 3], 0); 2];
    let n_flows;
    match kind {
        HbRegion::Surface => {
            sig = [y[0], y[1], y[2]];
            dsig = [[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0]];
            let (kg, dkg) = kk(m, y[0], m.mg);
            flows[0] = (y[3], [kg, 0.0, -1.0], [dkg, 0.0, 0.0], 3);
            n_flows = 1;
        }
        HbRegion::L1 => {
            sig = [y[0], y[0], y[1]];
            dsig = [[1.0, 0.0, 0.0, 0.0], [1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]];
            let (kg, dkg) = kk(m, y[0], m.mg);
            flows[0] = (y[2], [kg, 0.0, -1.0], [dkg, 0.0, 0.0], 2);
            flows[1] = (y[3], [0.0, kg, -1.0], [0.0, dkg, 0.0], 3);
            n_flows = 2;
        }
        _ => {
            sig = [y[0], y[1], y[1]];
            dsig = [[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]];
            let (kg, dkg) = kk(m, y[0], m.mg);
            flows[0] = (y[2], [kg, 0.0, -1.0], [dkg, 0.0, 0.0], 2);
            flows[1] = (y[3], [kg, -1.0, 0.0], [dkg, 0.0, 0.0], 3);
            n_flows = 2;
        }
    }
    let mut r = [sig[0] - trial[0], sig[1] - trial[1], sig[2] - trial[2], 0.0];
    let mut jac = [[0.0; 4]; 4];
    for i in 0..3 {
        jac[i] = dsig[i];
    }
    for &(lam, b, db, col) in flows.iter().take(n_flows) {
        for i in 0..3 {
            let di: f64 = (0..3).map(|q| d[i][q] * b[q]).sum();
            let ddbi: f64 = (0..3).map(|q| d[i][q] * db[q]).sum();
            r[i] += lam * di;
            jac[i][col] += di;
            for j in 0..4 {
                jac[i][j] += lam * ddbi * dsig[0][j];
            }
        }
    }
    let (k, _) = kk(m, sig[0], m.mb);
    r[3] = sig[0] - sig[2] - m.sigma_ci * base(m, sig[0], m.mb).powf(m.a);
    for j in 0..4 {
        jac[3][j] = k * dsig[0][j] - dsig[2][j];
    }
    (sig, r, jac, dsig)
}

fn finite(r: &[f64; 4]) -> bool {
    r.iter().all(|x| x.is_finite())
}

fn newton(m: &HoekBrown, kind: HbRegion, trial: [f64; 3], y0: [f64; 4]) -> Option<[f64; 4]> {
    let mut y = y0;
    let apex = m.apex();
    let scale = trial.iter().fold(m.sigma_ci.max(1.0), |acc, x| acc.max(x.abs()));
    let checked = if kind == HbRegion::Surface { 3 } else { 2 };
    for _ in 0..MAX_NEWTON {
        let (_, r, jac, _) = system(m, kind, y, trial);
        if !finite(&r) || jac.iter().any(|row| !finite(row)) {
            return None;
        }
        let dy = solve4(&jac, &[-r[0], -r[1], -r[2], -r[3]])?;
        let mut new = [y[0] + dy[0], y[1] + dy[1], y[2] + dy[2], y[3] + dy[3]];
        if new[0] >= apex {
            new[0] = RHO * apex + (1.0 - RHO) * y[0]; // Eq. (6.24)
        }
        y = new;
        if dy.iter().take(checked).all(|x| x.abs() <= 1e-14 * scale) {
            let (_, r, _, _) = system(m, kind, y, trial);
            if finite(&r) && r.iter().all(|x| x.abs() <= 1e-10 * scale) {
                return Some(y);
            }
        }
    }
    None
}

fn ordered(s: [f64; 3], scale: f64) -> bool {
    let d = TOLERANCE * 1e3 * scale;
    s[0] + d >= s[1] && s[1] + d >= s[2]
}

fn cross(u: [f64; 3], v: [f64; 3]) -> [f64; 3] {
    [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
}

/// Eqs. (6.33)-(6.41), the reference's apex_return.
fn apex_return(m: &HoekBrown, trial: [f64; 3]) -> bool {
    let a = m.apex();
    let b = base(m, a, m.mg);
    let d = dp(m);
    let (b_a, inv) = if b <= 0.0 {
        ([1.0, 0.0, 0.0], 0.0)
    } else {
        let kg = kk(m, a, m.mg).0;
        ([kg, 0.0, -1.0], 1.0 / kg)
    };
    let b_1 = [1.0, 1.0, -2.0 * inv];
    let b_2 = [-2.0, inv, inv];
    let s = |v: [f64; 3]| -> [f64; 3] {
        let mut o = [0.0; 3];
        for i in 0..3 {
            o[i] = (0..3).map(|q| d[i][q] * v[q]).sum();
        }
        o
    };
    let mut n2 = cross(s(b_a), s(b_1));
    let mut n3 = cross(s(b_2), s(b_a));
    if n2[0] + n2[1] + n2[2] < 0.0 {
        n2 = [-n2[0], -n2[1], -n2[2]];
    }
    if n3[0] + n3[1] + n3[2] < 0.0 {
        n3 = [-n3[0], -n3[1], -n3[2]];
    }
    let rel = [trial[0] - a, trial[1] - a, trial[2] - a];
    n2[0] * rel[0] + n2[1] * rel[1] + n2[2] * rel[2] >= 0.0
        && n3[0] * rel[0] + n3[1] * rel[1] + n3[2] * rel[2] >= 0.0
}

/// (sigma, region, the system's unknowns) for ordered principal trial
/// stresses (the reference's return_principal).
pub fn return_principal(m: &HoekBrown, trial: [f64; 3])
                        -> Result<([f64; 3], HbRegion, [f64; 4]), ReturnMappingError> {
    let scale = trial.iter().fold(m.sigma_ci.max(1.0), |acc, x| acc.max(x.abs()));
    if yield_function(m, trial[0], trial[2]) <= TOLERANCE * scale {
        return Ok((trial, HbRegion::Elastic, [0.0; 4]));
    }
    let a = m.apex();
    if apex_return(m, trial) {
        if m.mg == 0.0 {
            return Err(ReturnMappingError);
        }
        return Ok(([a, a, a], HbRegion::Apex, [0.0; 4]));
    }
    let mut start = trial[0].min(a - 1e-6 * scale);
    let y = newton(m, HbRegion::Surface, trial, [start, trial[1], trial[2], 0.0]);
    let order = match y {
        Some(y) if ordered([y[0], y[1], y[2]], scale) => {
            return Ok(([y[0], y[1], y[2]], HbRegion::Surface, y));
        }
        Some(y) => {
            start = y[0].min(a - 1e-6 * scale);
            if y[1] >= y[0] { [HbRegion::L1, HbRegion::L2] } else { [HbRegion::L2, HbRegion::L1] }
        }
        None => [HbRegion::L1, HbRegion::L2],
    };
    for kind in order {
        let s3 = if kind == HbRegion::L1 { trial[2] } else { 0.5 * (trial[1] + trial[2]) };
        if let Some(z) = newton(m, kind, trial, [start, s3, 0.0, 0.0]) {
            if z[2] >= -1e-15 && z[3] >= -1e-15 {
                let sig = system(m, kind, z, trial).0;
                if ordered(sig, scale) {
                    return Ok((sig, kind, z));
                }
            }
        }
    }
    if trial[0] >= a && m.mg > 0.0 {
        return Ok(([a, a, a], HbRegion::Apex, [0.0; 4]));
    }
    Err(ReturnMappingError)
}

fn principal_derivatives(m: &HoekBrown, region: HbRegion, trial: [f64; 3], y: [f64; 4]) -> [[f64; 3]; 3] {
    match region {
        HbRegion::Elastic => [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
        HbRegion::Apex => [[0.0; 3]; 3],
        _ => {
            let (_, _, jac, dsig) = system(m, region, y, trial);
            let mut p = [[0.0; 3]; 3];
            for j in 0..3 {
                let mut rhs = [0.0; 4];
                rhs[j] = 1.0;
                let col = solve4(&jac, &rhs).unwrap_or([0.0; 4]);
                for i in 0..3 {
                    p[i][j] = (0..4).map(|q| dsig[i][q] * col[q]).sum();
                }
            }
            p
        }
    }
}

/// Predictor, return, assembly and tangent on (xx, yy, xy) (the
/// reference's update).
/// What the return of a trial stress gives, for the two assemblies: the
/// stress, the region, C = P De on the axes (hi, lo, third) with the third
/// the out-of-plane direction (zz in plane strain, the hoop in axisymmetry),
/// the shear term and the angle of the in-plane principal axes.
struct Returned {
    stress: [f64; 4],
    region: HbRegion,
    c: [[f64; 3]; 3],
    shear: f64,
    theta: f64,
}

fn returned_from(m: &HoekBrown, t: [f64; 4]) -> Result<Returned, ReturnMappingError> {
    let (p_hi, p_lo, theta) = principal_in_plane(t[0], t[1], t[3]);
    let named = [p_hi, p_lo, t[2]];
    // a trial that is not finite has no return (spec 038, D9)
    if !named.iter().all(|x| x.is_finite()) {
        return Err(ReturnMappingError);
    }
    let mut order = [0usize, 1, 2];
    order.sort_by(|&a, &b| named[b].total_cmp(&named[a]));
    let trial = [named[order[0]], named[order[1]], named[order[2]]];
    let (returned, region, y) = return_principal(m, trial)?;
    let p = principal_derivatives(m, region, trial, y);
    let h = order.iter().position(|&n| n == 0).unwrap();
    let l = order.iter().position(|&n| n == 1).unwrap();
    let z = order.iter().position(|&n| n == 2).unwrap();
    let (g, k) = (m.g(), m.k());
    let lam = k - 2.0 * g / 3.0;
    let c = |i: usize, j: usize| -> f64 {
        (0..3).map(|q| p[i][q] * (lam + if q == j { 2.0 * g } else { 0.0 })).sum()
    };
    let gap = trial[h] - trial[l];
    let shear = if gap.abs() > TOLERANCE * trial[h].abs().max(trial[l].abs()).max(1.0) {
        g * (returned[h] - returned[l]) / gap
    } else {
        g * (p[h][h] - p[h][l])
    };
    let axes = [h, l, z];
    let mut cm = [[0.0; 3]; 3];
    for i in 0..3 {
        for j in 0..3 {
            cm[i][j] = c(axes[i], axes[j]);
        }
    }
    if region == HbRegion::Elastic {
        return Ok(Returned { stress: t, region, c: cm, shear, theta });
    }
    let (cs, sn) = (theta.cos(), theta.sin());
    let mut new = [0.0; 3];
    for (kk_, &n) in order.iter().enumerate() {
        new[n] = returned[kk_];
    }
    let (hi, lo) = (new[0], new[1]);
    Ok(Returned { stress: [hi * cs * cs + lo * sn * sn, hi * sn * sn + lo * cs * cs, new[2],
                           (hi - lo) * sn * cs],
                  region, c: cm, shear, theta })
}

/// Plane strain: (stress, region, d sigma / d eps on (xx, yy, xy)); the
/// out-of-plane strain is zero and only its column is dropped.
pub fn update(m: &HoekBrown, stress: [f64; 4], strain: [f64; 3])
              -> Result<([f64; 4], HbRegion, [[f64; 3]; 3]), ReturnMappingError> {
    let d = crate::elastic::stress_increment(m.young, m.poisson, strain);
    let t = [stress[0] + d[0], stress[1] + d[1], stress[2] + d[2], stress[3] + d[3]];
    let r = returned_from(m, t)?;
    let (cs, sn) = (r.theta.cos(), r.theta.sin());
    let a = [[cs * cs, sn * sn, -2.0 * sn * cs], [sn * sn, cs * cs, 2.0 * sn * cs],
             [sn * cs, -sn * cs, cs * cs - sn * sn]];
    let cp = [[r.c[0][0], r.c[0][1], 0.0], [r.c[1][0], r.c[1][1], 0.0], [0.0, 0.0, r.shear]];
    let mut ac = [[0.0; 3]; 3];
    let mut tangent = [[0.0; 3]; 3];
    for i in 0..3 {
        for j in 0..3 {
            ac[i][j] = (0..3).map(|q| a[i][q] * cp[q][j]).sum();
        }
    }
    for i in 0..3 {
        for j in 0..3 {
            tangent[i][j] = (0..3).map(|q| ac[i][q] * a[j][q]).sum();
        }
    }
    Ok((r.stress, r.region, tangent))
}

/// Axisymmetry (spec 008, D12 as amended with case 012): the stress is
/// (sigma_r, sigma_z, sigma_theta, tau_rz) and the strain (eps_r, eps_z,
/// eps_theta, gamma_rz); the hoop direction is the third principal one, as
/// zz in plane strain, and its strain is a variable: C keeps its row and
/// column and the tangent is 4 x 4 (the assembly of the Mohr-Coulomb law).
pub fn update_axisymmetric(m: &HoekBrown, stress: [f64; 4], strain: [f64; 4])
                           -> Result<([f64; 4], HbRegion, [[f64; 4]; 4]), ReturnMappingError> {
    let d = crate::elastic::axisymmetric_stress_increment(m.young, m.poisson, strain);
    let t = [stress[0] + d[0], stress[1] + d[1], stress[2] + d[2], stress[3] + d[3]];
    let r = returned_from(m, t)?;
    let (cs, sn) = (r.theta.cos(), r.theta.sin());
    let a = [[cs * cs, sn * sn, 0.0, -2.0 * sn * cs], [sn * sn, cs * cs, 0.0, 2.0 * sn * cs],
             [0.0, 0.0, 1.0, 0.0], [sn * cs, -sn * cs, 0.0, cs * cs - sn * sn]];
    let cp = [[r.c[0][0], r.c[0][1], r.c[0][2], 0.0], [r.c[1][0], r.c[1][1], r.c[1][2], 0.0],
              [r.c[2][0], r.c[2][1], r.c[2][2], 0.0], [0.0, 0.0, 0.0, r.shear]];
    let mut ac = [[0.0; 4]; 4];
    let mut tangent = [[0.0; 4]; 4];
    for i in 0..4 {
        for j in 0..4 {
            ac[i][j] = (0..4).map(|q| a[i][q] * cp[q][j]).sum();
        }
    }
    for i in 0..4 {
        for j in 0..4 {
            tangent[i][j] = (0..4).map(|q| ac[i][q] * a[j][q]).sum();
        }
    }
    Ok((r.stress, r.region, tangent))
}
