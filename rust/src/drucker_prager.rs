// SPDX-License-Identifier: AGPL-3.0-or-later
// Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
//! Perfectly plastic Drucker-Prager in plane strain: the twin of
//! ogr_fem2d/engine/reference/drucker_prager.py, function by function, so
//! that the two can be read side by side (spec 008, RF-2, D7).
//!
//! Source: de Souza Neto, Perić and Owen (2008): the yield function, Eq.
//! (6.121); the matches to Mohr-Coulomb, Eqs. (6.122)-(6.124), and the
//! potential, Eqs. (6.162)-(6.165); the return to the smooth part, Eqs.
//! (8.112)-(8.117) with c constant, valid by Eq. (8.123); the apex, p = c xi
//! / eta (SUDP, lines 114-115; the printed Eqs. 8.118 and 8.120 have the
//! bars swapped), refused with psi = 0 (p. 327); the tangent, Eq. (8.132)
//! with A of Eq. (8.133), zero at the apex (Remark 8.5).

use crate::mohr_coulomb::{ReturnMappingError, TOLERANCE};

/// The material: E, nu, c, phi and psi (radians), and the match: 0 plane
/// strain, 1 outer cone, 2 inner cone (the reference's FITS).
#[derive(Clone, Copy, Debug)]
pub struct DruckerPrager {
    pub young: f64,
    pub poisson: f64,
    pub cohesion: f64,
    pub phi: f64,
    pub psi: f64,
    pub fit: u8,
    /// The viscous term eta / dt of spec 011 (D16): Duretz et al. (2019),
    /// Eq. (15) with H = 0, and in A of the tangent; 0 is the source's law.
    pub viscosity: f64,
}

/// The region a return lands in.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum DpRegion {
    Elastic,
    Cone,
    Apex,
}

/// (eta, xi) of a match for an angle (with psi, eta is eta_bar).
pub fn matched(fit: u8, angle: f64) -> (f64, f64) {
    if fit == 0 {
        let root = (9.0 + 12.0 * angle.tan().powi(2)).sqrt();
        return (3.0 * angle.tan() / root, 3.0 / root);
    }
    let sign = if fit == 1 { -1.0 } else { 1.0 };
    let denominator = 3.0f64.sqrt() * (3.0 + sign * angle.sin());
    (6.0 * angle.sin() / denominator, 6.0 * angle.cos() / denominator)
}

fn invariants(s: [f64; 4]) -> (f64, [f64; 4], f64) {
    let p = (s[0] + s[1] + s[2]) / 3.0;
    let dev = [s[0] - p, s[1] - p, s[2] - p, s[3]];
    let j2 = 0.5 * (dev[0] * dev[0] + dev[1] * dev[1] + dev[2] * dev[2]) + dev[3] * dev[3];
    (p, dev, j2.sqrt())
}

/// The return and its tangent on (eps_xx, eps_yy, gamma_xy).
pub fn update(m: &DruckerPrager, stress: [f64; 4], strain: [f64; 3])
              -> Result<([f64; 4], DpRegion, [[f64; 3]; 3]), ReturnMappingError> {
    let g = m.young / (2.0 * (1.0 + m.poisson));
    let k = m.young / (3.0 * (1.0 - 2.0 * m.poisson));
    let d = crate::elastic::stress_increment(m.young, m.poisson, strain);
    let trial = [stress[0] + d[0], stress[1] + d[1], stress[2] + d[2], stress[3] + d[3]];
    let (p, dev, root) = invariants(trial);
    let (eta, xi) = matched(m.fit, m.phi);
    let eta_bar = matched(m.fit, m.psi).0;
    let phi_trial = root + eta * p - xi * m.cohesion;
    let largest = trial.iter().fold(0.0f64, |acc, x| acc.max(x.abs()));
    let scale = largest.max(m.cohesion.abs()).max(1.0);
    if phi_trial <= TOLERANCE * scale {
        let lam = k - 2.0 * g / 3.0;
        return Ok((trial, DpRegion::Elastic,
                   [[lam + 2.0 * g, lam, 0.0], [lam, lam + 2.0 * g, 0.0], [0.0, 0.0, g]]));
    }
    let dgamma = phi_trial / (g + k * eta * eta_bar + m.viscosity);
    if root - g * dgamma >= 0.0 {
        let factor = 1.0 - g * dgamma / root;
        let p_new = p - k * eta_bar * dgamma;
        let new = [factor * dev[0] + p_new, factor * dev[1] + p_new, factor * dev[2] + p_new,
                   factor * dev[3]];
        return Ok((new, DpRegion::Cone,
                   cone_tangent(g, k, eta, eta_bar, dev, root, dgamma, m.viscosity)));
    }
    if m.viscosity != 0.0 || eta_bar == 0.0 || eta == 0.0 {
        // the apex with psi = 0, or with the viscous term (no source, D16)
        return Err(ReturnMappingError);
    }
    let p_apex = m.cohesion * xi / eta;
    Ok(([p_apex, p_apex, p_apex, 0.0], DpRegion::Apex, [[0.0; 3]; 3]))
}

/// Eq. (8.132) with H = 0 on (xx, yy, zz, xy), the zz column dropped (the
/// reference's _cone_tangent).
#[allow(clippy::too_many_arguments)]
fn cone_tangent(g: f64, k: f64, eta: f64, eta_bar: f64, dev: [f64; 4], root: f64, dgamma: f64,
                viscous: f64) -> [[f64; 3]; 3] {
    let q = g * dgamma / root;
    let a = 1.0 / (g + k * eta * eta_bar + viscous);
    let norm = 2.0f64.sqrt() * root;
    let n = [dev[0] / norm, dev[1] / norm, dev[2] / norm, dev[3] / norm];
    let normal = [1.0, 1.0, 1.0, 0.0];
    let mut out = [[0.0; 4]; 4];
    for i in 0..4 {
        for j in 0..4 {
            let i_d = if i < 3 && j < 3 {
                (if i == j { 1.0 } else { 0.0 }) - 1.0 / 3.0
            } else if i == 3 && j == 3 {
                0.5
            } else {
                0.0
            };
            out[i][j] = 2.0 * g * (1.0 - q) * i_d
                + 2.0 * g * (q - g * a) * n[i] * n[j]
                - 2.0f64.sqrt() * g * a * k * (eta * n[i] * normal[j] + eta_bar * normal[i] * n[j])
                + k * (1.0 - k * eta * eta_bar * a) * normal[i] * normal[j];
        }
    }
    let keep = [0usize, 1, 3];
    let mut d = [[0.0; 3]; 3];
    for (a_, &i) in keep.iter().enumerate() {
        for (b_, &j) in keep.iter().enumerate() {
            d[a_][b_] = out[i][j];
        }
    }
    d
}
