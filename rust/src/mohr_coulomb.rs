// SPDX-License-Identifier: AGPL-3.0-or-later
// Copyright (C) 2026 Samuel Sáez López
//! Perfectly plastic Mohr-Coulomb in plane strain and in axisymmetry (spec
//! 008, D12: the hoop direction in the place of zz, as SUMC, lines 57-65,
//! with a 4 x 4 tangent): the twin of
//! ogr_fem2d/engine/reference/mohr_coulomb.py, function by function and with
//! the same names, so that the two can be read side by side (spec 001, T16).
//!
//! Source: de Souza Neto, E. A., Perić, D. and Owen, D. R. J. (2008).
//! *Computational Methods for Plasticity*, Wiley, §8.2, pp. 295-324:
//!
//! * yield function of the main plane, sigma_1 >= sigma_2 >= sigma_3, tension
//!   positive (p. 297): Phi = s1 - s3 + (s1 + s3) sin(phi) - 2 c cos(phi);
//! * non-associative flow vectors with the dilatancy psi (Eqs. 8.54-8.59):
//!   N1 main plane, N6 right edge, N2 left edge;
//! * principal stress update, Eq. (8.68);
//! * the selection of Box 8.4: main plane, then the edge chosen by
//!   (1 - sin psi) s1 - 2 s2 + (1 + sin psi) s3 >= 0 -> right (SUMC, line
//!   97), then the apex, Eq. (8.81), with psi = 0 too since spec 038 (D2;
//!   Clausen 2007, §5.1.3), and refused only with phi = 0;
//! * perfect plasticity: every return in closed form (Remark 8.1);
//! * the consistent tangent, §8.2.4 and Appendix A.3 (CTMC, DGISO2): the
//!   derivatives P of the updated principal stresses with respect to the
//!   trial ones, constant in each region, and the rotation term of the
//!   in-plane pair.
//!
//! The tension cut-off (spec 008, D3): the Modified Mohr-Coulomb of Clausen
//! (2007), §5.5, Eqs. (5.25)-(5.27), Table 5.4: the Rankine regions solved
//! from their consistency equations and chosen by their multipliers, as the
//! reference's return_principal (see its notes).
//!
//! The viscous term (spec 011, D16; the reference's notes): with
//! `viscosity` eta_bar = eta / dt > 0, every active surface satisfies
//! Phi_k = eta_bar dgamma_k (Hageman et al. 2021, Eq. 17b; de Souza Neto,
//! Eq. 11.97 with epsilon = 1; Duretz et al. 2019, Eq. 15): eta_bar on the
//! diagonal of each return's equations and of the tangent's. The edges and
//! the Rankine surfaces, one term per mechanism, have NO source; the apex
//! with the viscous term is refused. With it the return checks Kuhn-Tucker
//! (the inactive surfaces one by one, the edge's multipliers, the other
//! edge), and the tangent of the corner uses the set the return chose. With
//! eta_bar = 0, the same code as before.
//!
//! Each return is built from Eq. (8.68) and the flow vectors, not copied
//! from the boxes (the text of Box 8.6 has dgamma_b where Eq. (8.78) has
//! dgamma_a for sigma_1 at the left edge).

/// Relative tolerance of the yield check and of the sextant check: about a
/// thousand ulps of the stress scale (the reference's TOLERANCE).
pub const TOLERANCE: f64 = 1e-12;

/// The alpha of Clausen (2007), Eq. (8.8), for the stiffness of the apex
/// (the reference's APEX_ALPHA; spec 038, D3).
pub const APEX_ALPHA: f64 = 1_500.0;

/// Material: E, nu, cohesion c, friction phi and dilatancy psi (radians).
#[derive(Clone, Copy, Debug)]
pub struct MohrCoulomb {
    pub young: f64,
    pub poisson: f64,
    pub cohesion: f64,
    pub phi: f64,
    pub psi: f64,
    /// The tension cut-off sigma_t (Clausen 2007, Eq. 5.25), if any.
    pub tension: Option<f64>,
    /// The viscous term eta_bar = eta / dt of spec 011 (D16); 0 is the law
    /// of the source.
    pub viscosity: f64,
}

/// The region a return lands in; the last six are the Rankine ones of
/// Clausen (2007), Table 5.4 (VII, VIII, IX, IV, V, VI).
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Region {
    Elastic,
    Plane,
    RightEdge,
    LeftEdge,
    Apex,
    TensionPlane,
    TensionEdge,
    TensionApex,
    TensionAndPlane,
    TensionCorner,
    TensionAndEdge,
}

impl Region {
    /// Whether the return is to a Mohr-Coulomb (shear) surface and whether
    /// to a Rankine (tension) one.
    pub fn shear_and_tension(self) -> (bool, bool) {
        match self {
            Region::Elastic => (false, false),
            Region::Plane | Region::RightEdge | Region::LeftEdge | Region::Apex => (true, false),
            Region::TensionPlane | Region::TensionEdge | Region::TensionApex => (false, true),
            _ => (true, true),
        }
    }
}

/// The planes of the sextant s1 >= s2 >= s3 (the reference's `_surfaces`).
#[derive(Clone, Copy, Debug, PartialEq)]
enum Surface {
    M,
    MR,
    ML,
    R1,
    R2,
    R3,
}

/// The Rankine returns in the order they are tried, each with its sets of
/// active surfaces (the reference's TENSION_RETURNS).
const TENSION_RETURNS: [(Region, &[&[Surface]]); 6] = [
    (Region::TensionPlane, &[&[Surface::R1]]),
    (Region::TensionEdge, &[&[Surface::R1, Surface::R2]]),
    (Region::TensionApex, &[&[Surface::R1, Surface::R2, Surface::R3]]),
    (Region::TensionAndPlane, &[&[Surface::M, Surface::R1]]),
    (Region::TensionCorner, &[&[Surface::M, Surface::R1, Surface::R2],
                              &[Surface::ML, Surface::R1, Surface::R2],
                              &[Surface::M, Surface::ML, Surface::R1],
                              &[Surface::M, Surface::ML, Surface::R2]]),
    (Region::TensionAndEdge, &[&[Surface::M, Surface::MR, Surface::R1]]),
];

/// The stress has no return: the apex with phi = 0 or with the viscous term.
#[derive(Debug)]
pub struct ReturnMappingError;

/// Result of one stress update at one integration point.
pub struct Update {
    pub stress: [f64; 4],
    pub region: Region,
    /// d sigma / d eps on (xx, yy, xy), consistent with this update.
    pub tangent: [[f64; 3]; 3],
}

/// The update in axisymmetry: the tangent on (r, z, theta, rz).
pub struct UpdateAxisymmetric {
    pub stress: [f64; 4],
    pub region: Region,
    pub tangent: [[f64; 4]; 4],
}

impl MohrCoulomb {
    pub fn shear_modulus(&self) -> f64 {
        self.young / (2.0 * (1.0 + self.poisson))
    }

    pub fn bulk_modulus(&self) -> f64 {
        self.young / (3.0 * (1.0 - 2.0 * self.poisson))
    }
}

/// In-plane principal stresses (larger, smaller) and the angle theta of the
/// larger one from the x axis.
pub fn principal_in_plane(s_xx: f64, s_yy: f64, t_xy: f64) -> (f64, f64, f64) {
    let centre = 0.5 * (s_xx + s_yy);
    let radius = (0.5 * (s_xx - s_yy)).hypot(t_xy);
    let theta = 0.5 * (2.0 * t_xy).atan2(s_xx - s_yy);
    (centre + radius, centre - radius, theta)
}

/// Phi of the main plane for sigma_1 >= sigma_3 (p. 297).
pub fn yield_function(m: &MohrCoulomb, s1: f64, s3: f64) -> f64 {
    s1 - s3 + (s1 + s3) * m.phi.sin() - 2.0 * m.cohesion * m.phi.cos()
}

/// 2G [N_dev]_j + K tr N for a flow vector given by its principal values:
/// the term of Eq. (8.68) that multiplies dgamma.
fn stress_change(m: &MohrCoulomb, flow: [f64; 3]) -> [f64; 3] {
    let (g, k) = (m.shear_modulus(), m.bulk_modulus());
    let trace = flow[0] + flow[1] + flow[2];
    let mut out = [0.0; 3];
    for j in 0..3 {
        out[j] = 2.0 * g * (flow[j] - trace / 3.0) + k * trace;
    }
    out
}

/// The flow vectors N1, N6 and N2 by their principal values.
fn flows(m: &MohrCoulomb) -> ([f64; 3], [f64; 3], [f64; 3]) {
    let sp = m.psi.sin();
    (
        [1.0 + sp, 0.0, -(1.0 - sp)],  // N1, main plane
        [1.0 + sp, -(1.0 - sp), 0.0],  // N6, right edge
        [0.0, 1.0 + sp, -(1.0 - sp)],  // N2, left edge
    )
}

/// s1 >= s2 >= s3 within the tolerance, measured against `scale`, the
/// scale of the trial stresses (or of `s` if larger): the reference's
/// `_in_order` (spec 007, T5).
fn in_order(s: [f64; 3], scale: f64) -> bool {
    let largest = s[0].abs().max(s[1].abs()).max(s[2].abs());
    let delta = TOLERANCE * largest.max(scale);
    s[0] + delta >= s[1] && s[1] + delta >= s[2]
}

fn dot(u: [f64; 3], v: [f64; 3]) -> f64 {
    u[0] * v[0] + u[1] * v[1] + u[2] * v[2]
}

/// (gradient g, value r, flow n) of a plane: f = g . s - r <= 0.
fn surface(m: &MohrCoulomb, s: Surface) -> ([f64; 3], f64, [f64; 3]) {
    let sf = m.phi.sin();
    let r = 2.0 * m.cohesion * m.phi.cos();
    let (n1, n6, n2) = flows(m);
    let t = m.tension.unwrap_or(0.0);
    match s {
        Surface::M => ([1.0 + sf, 0.0, -(1.0 - sf)], r, n1),
        Surface::MR => ([1.0 + sf, -(1.0 - sf), 0.0], r, n6),
        Surface::ML => ([0.0, 1.0 + sf, -(1.0 - sf)], r, n2),
        Surface::R1 => ([1.0, 0.0, 0.0], t, [1.0, 0.0, 0.0]),
        Surface::R2 => ([0.0, 1.0, 0.0], t, [0.0, 1.0, 0.0]),
        Surface::R3 => ([0.0, 0.0, 1.0], t, [0.0, 0.0, 1.0]),
    }
}

/// a x = b, n <= 3, Gaussian elimination with partial pivoting (the
/// reference's `_solve`); None when singular.
fn solve(a: &[[f64; 3]; 3], b: &[f64; 3], n: usize) -> Option<[f64; 3]> {
    let mut rows = [[0.0; 4]; 3];
    for i in 0..n {
        rows[i][..n].copy_from_slice(&a[i][..n]);
        rows[i][n] = b[i];
    }
    for col in 0..n {
        let mut pivot = col;
        for i in col..n {
            if rows[i][col].abs() > rows[pivot][col].abs() {
                pivot = i;
            }
        }
        if rows[pivot][col] == 0.0 {
            return None;
        }
        rows.swap(col, pivot);
        for i in col + 1..n {
            let f = rows[i][col] / rows[col][col];
            for j in 0..=n {
                rows[i][j] -= f * rows[col][j];
            }
        }
    }
    let mut x = [0.0; 3];
    for i in (0..n).rev() {
        let mut s = rows[i][n];
        for j in i + 1..n {
            s -= rows[i][j] * x[j];
        }
        x[i] = s / rows[i][i];
    }
    Some(x)
}

/// The return to the surfaces `active` together (the reference's
/// `_active_return`): (sigma, multipliers, stress changes), or None.
fn active_return(m: &MohrCoulomb, trial: [f64; 3], active: &[Surface])
                 -> Option<([f64; 3], [f64; 3], [[f64; 3]; 3])> {
    let n = active.len();
    let mut g = [[0.0; 3]; 3];
    let mut d = [[0.0; 3]; 3];
    let mut a = [[0.0; 3]; 3];
    let mut rhs = [0.0; 3];
    for (k, &s) in active.iter().enumerate() {
        let (gk, rk, nk) = surface(m, s);
        g[k] = gk;
        d[k] = stress_change(m, nk);
        rhs[k] = dot(gk, trial) - rk;
    }
    for j in 0..n {
        for k in 0..n {
            a[j][k] = dot(g[j], d[k]);
        }
        a[j][j] += m.viscosity; // Phi_k = eta_bar dgamma_k (D16)
    }
    let lam = solve(&a, &rhs, n)?;
    let mut sigma = trial;
    for i in 0..3 {
        let mut change = 0.0;
        for k in 0..n {
            change += lam[k] * d[k][i];
        }
        sigma[i] = trial[i] - change;
    }
    Some((sigma, lam, d))
}

/// Inside the main Mohr-Coulomb plane and the Rankine plane of sigma_1,
/// and ordered (the reference's `_admissible`).
fn admissible(m: &MohrCoulomb, s: [f64; 3], scale: f64) -> bool {
    yield_function(m, s[0], s[2]) <= TOLERANCE * scale
        && s[0] - m.tension.unwrap_or(f64::INFINITY) <= TOLERANCE * scale
        && in_order(s, scale)
}

/// With the viscous term (D16): ordered, and every surface that is not
/// `active` not violated (the reference's `_viscous_admissible`).
fn viscous_admissible(m: &MohrCoulomb, s: [f64; 3], scale: f64, active: &[Surface]) -> bool {
    if !in_order(s, scale) {
        return false;
    }
    let all: &[Surface] = if m.tension.is_some() {
        &[Surface::M, Surface::MR, Surface::ML, Surface::R1, Surface::R2, Surface::R3]
    } else {
        &[Surface::M, Surface::MR, Surface::ML]
    };
    all.iter().filter(|x| !active.contains(x)).all(|&x| {
        let (g, r, _) = surface(m, x);
        dot(g, s) - r <= TOLERANCE * scale
    })
}

/// The multipliers of a Rankine set non-negative, as stress changes.
fn loading_set(lam: &[f64; 3], d: &[[f64; 3]; 3], n: usize, scale: f64) -> bool {
    (0..n).all(|k| {
        let size = d[k][0].abs().max(d[k][1].abs()).max(d[k][2].abs());
        lam[k] * size >= -TOLERANCE * scale
    })
}

/// The set of surfaces the return of `region` used from `trial` (the
/// reference's `_active_set`): the corner has four.
fn active_set(m: &MohrCoulomb, region: Region, trial: [f64; 3]) -> &'static [Surface] {
    let sets = TENSION_RETURNS.iter().find(|(r, _)| *r == region).unwrap().1;
    if sets.len() == 1 || m.viscosity == 0.0 {
        return sets[0];
    }
    let largest = trial[0].abs().max(trial[1].abs()).max(trial[2].abs());
    let scale = m.cohesion.abs().max(m.tension.unwrap_or(0.0).abs()).max(largest).max(1.0);
    for active in sets.iter() {
        if let Some((sigma, lam, d)) = active_return(m, trial, active) {
            if loading_set(&lam, &d, active.len(), scale) && viscous_admissible(m, sigma, scale, active) {
                return active;
            }
        }
    }
    sets[0]
}

/// Return mapping of principal trial stresses ordered s1 >= s2 >= s3: the
/// updated principal stresses and the region. Without a tension cut-off,
/// Box 8.4, steps (iii) and (iv); with one, Clausen (2007), Table 5.4.
pub fn return_principal(
    m: &MohrCoulomb,
    trial: [f64; 3],
) -> Result<([f64; 3], Region), ReturnMappingError> {
    let t = match m.tension {
        None => return return_mohr_coulomb(m, trial),
        Some(t) => t,
    };
    let largest = trial[0].abs().max(trial[1].abs()).max(trial[2].abs());
    let scale = m.cohesion.abs().max(t.abs()).max(largest).max(1.0);
    if let Ok((returned, region)) = return_mohr_coulomb(m, trial) {
        if region != Region::Apex && returned[0] <= t + TOLERANCE * scale {
            return Ok((returned, region));
        }
    }
    for (region, sets) in TENSION_RETURNS.iter() {
        for active in sets.iter() {
            if let Some((sigma, lam, d)) = active_return(m, trial, active) {
                let mut ok = true;
                for k in 0..active.len() {
                    let size = d[k][0].abs().max(d[k][1].abs()).max(d[k][2].abs());
                    if lam[k] * size < -TOLERANCE * scale {
                        ok = false;
                    }
                }
                let inside = if m.viscosity != 0.0 {
                    viscous_admissible(m, sigma, scale, active)
                } else {
                    admissible(m, sigma, scale)
                };
                if ok && inside {
                    return Ok((sigma, *region));
                }
            }
        }
    }
    Err(ReturnMappingError)
}

/// The return without a tension cut-off: Box 8.4, steps (iii) and (iv).
fn return_mohr_coulomb(
    m: &MohrCoulomb,
    trial: [f64; 3],
) -> Result<([f64; 3], Region), ReturnMappingError> {
    let [s1, s2, s3] = trial;
    let largest = trial[0].abs().max(trial[1].abs()).max(trial[2].abs());
    let scale = m.cohesion.abs().max(largest).max(1.0);
    let phi_trial = yield_function(m, s1, s3);
    if phi_trial <= TOLERANCE * scale {
        return Ok((trial, Region::Elastic));
    }

    let sf = m.phi.sin();
    let d1 = stress_change(m, flows(m).0);
    let eta = m.viscosity;

    // (iv.a) main plane: Phi(trial) - a dgamma = eta_bar dgamma, a = Eq. (8.72)
    let a = (d1[0] - d1[2]) + (d1[0] + d1[2]) * sf;
    let dg = phi_trial / (a + eta);
    let plane = [trial[0] - dg * d1[0], trial[1] - dg * d1[1], trial[2] - dg * d1[2]];
    let plane_ok = if eta != 0.0 {
        viscous_admissible(m, plane, scale, &[Surface::M])
    } else {
        in_order(plane, scale)
    };
    if plane_ok {
        return Ok((plane, Region::Plane));
    }

    // (iv.c) edge: SUMC, p. 311, line 97; with the viscous term, the other
    // edge too when that one's multipliers or order fail (D16)
    let sp = m.psi.sin();
    let right = (1.0 - sp) * s1 - 2.0 * s2 + (1.0 + sp) * s3 >= 0.0;
    if eta == 0.0 {
        let (edge, _, _, _) = edge_return(m, trial, right, phi_trial, d1);
        if in_order(edge, scale) {
            return Ok((edge, if right { Region::RightEdge } else { Region::LeftEdge }));
        }
    } else {
        for side in [right, !right] {
            let (edge, dga, dgb, db) = edge_return(m, trial, side, phi_trial, d1);
            let other = if side { Surface::MR } else { Surface::ML };
            if loading(dga, d1, dgb, db, scale)
                && viscous_admissible(m, edge, scale, &[Surface::M, other]) {
                return Ok((edge, if side { Region::RightEdge } else { Region::LeftEdge }));
            }
        }
        return Err(ReturnMappingError); // the viscous apex: no source (D16)
    }

    // (iv.e) apex, with any dilatancy (spec 038, D2); with phi = 0 there is none
    if m.phi.sin() == 0.0 {
        return Err(ReturnMappingError);
    }
    let p = m.cohesion / m.phi.tan(); // Eq. (8.81)
    Ok(([p, p, p], Region::Apex))
}

/// Both multipliers of an edge non-negative, as stress changes (the
/// reference's `_loading`).
fn loading(dga: f64, da: [f64; 3], dgb: f64, db: [f64; 3], scale: f64) -> bool {
    dga * da[0].abs().max(da[1].abs()).max(da[2].abs()) >= -TOLERANCE * scale
        && dgb * db[0].abs().max(db[1].abs()).max(db[2].abs()) >= -TOLERANCE * scale
}

/// The return to the right (sigma_1 = sigma_2) or the left (sigma_2 =
/// sigma_3) edge: (stress, dgamma_a, dgamma_b, the stress change of the
/// second flow), with eta_bar on the diagonal of its two equations (the
/// reference's `_edge_return`).
fn edge_return(m: &MohrCoulomb, trial: [f64; 3], right: bool, phi_trial: f64, d1: [f64; 3])
               -> ([f64; 3], f64, f64, [f64; 3]) {
    let [s1, s2, s3] = trial;
    let sf = m.phi.sin();
    let two_c_cos = 2.0 * m.cohesion * m.phi.cos();
    let (_, n6, n2) = flows(m);
    let eta = m.viscosity;
    let (db, phi_b, row_a, row_b);
    if right {
        db = stress_change(m, n6);
        // Phi_b of the plane on the right: sigma_1 - sigma_2 form
        phi_b = s1 - s2 + (s1 + s2) * sf - two_c_cos;
        row_a = ((d1[0] - d1[2]) + (d1[0] + d1[2]) * sf, (db[0] - db[2]) + (db[0] + db[2]) * sf);
        row_b = ((d1[0] - d1[1]) + (d1[0] + d1[1]) * sf, (db[0] - db[1]) + (db[0] + db[1]) * sf);
    } else {
        db = stress_change(m, n2);
        // Phi_b of the plane on the left: sigma_2 - sigma_3 form
        phi_b = s2 - s3 + (s2 + s3) * sf - two_c_cos;
        row_a = ((d1[0] - d1[2]) + (d1[0] + d1[2]) * sf, (db[0] - db[2]) + (db[0] + db[2]) * sf);
        row_b = ((d1[1] - d1[2]) + (d1[1] + d1[2]) * sf, (db[1] - db[2]) + (db[1] + db[2]) * sf);
    }
    // Two linear equations: Phi_k(trial) - row_k . (dgamma_a, dgamma_b) = eta_bar dgamma_k
    let row_a = (row_a.0 + eta, row_a.1);
    let row_b = (row_b.0, row_b.1 + eta);
    let det = row_a.0 * row_b.1 - row_a.1 * row_b.0;
    let dga = (phi_trial * row_b.1 - row_a.1 * phi_b) / det;
    let dgb = (row_a.0 * phi_b - row_b.0 * phi_trial) / det;
    let mut edge = [0.0; 3];
    for j in 0..3 {
        edge[j] = trial[j] - dga * d1[j] - dgb * db[j];
    }
    (edge, dga, dgb, db)
}

/// P[i][j] = d sigma_i / d sigma_trial_j for the return of `region`, in the
/// sorted order (Eqs. 8.93-8.94 with H = 0; the edges; Remark 8.3).
pub fn principal_derivatives(m: &MohrCoulomb, region: Region, trial: Option<[f64; 3]>)
                             -> [[f64; 3]; 3] {
    let identity = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]];
    let zero = [[0.0; 3]; 3];
    let sf = m.phi.sin();
    let (n1, n6, n2) = flows(m);
    let d1 = stress_change(m, n1);
    let ga = [1.0 + sf, 0.0, -(1.0 - sf)]; // gradient of the main plane
    if let Some((_, sets)) = TENSION_RETURNS.iter().find(|(r, _)| *r == region) {
        // P = I - D_A (G D_A)^-1 G on the active surfaces; zero on a point
        let active = match trial {
            Some(t) => active_set(m, region, t),
            None => sets[0],
        };
        let n = active.len();
        if n == 3 && m.viscosity == 0.0 {
            return zero;
        }
        let mut g = [[0.0; 3]; 3];
        let mut d = [[0.0; 3]; 3];
        let mut a = [[0.0; 3]; 3];
        for (k, &s) in active.iter().enumerate() {
            let (gk, _, nk) = surface(m, s);
            g[k] = gk;
            d[k] = stress_change(m, nk);
        }
        for j in 0..n {
            for k in 0..n {
                a[j][k] = dot(g[j], d[k]);
            }
            a[j][j] += m.viscosity;
        }
        let mut p = identity;
        for j in 0..3 {
            let column = [g[0][j], g[1][j], g[2][j]];
            let dl = solve(&a, &column, n).unwrap_or([0.0; 3]);
            for i in 0..3 {
                for k in 0..n {
                    p[i][j] -= d[k][i] * dl[k];
                }
            }
        }
        return p;
    }
    match region {
        Region::Elastic => identity,
        Region::Apex => zero,
        Region::Plane => {
            let a = dot(ga, d1) + m.viscosity; // = Eq. (8.72), and eta_bar (D16)
            let mut p = identity;
            for i in 0..3 {
                for j in 0..3 {
                    p[i][j] -= d1[i] * ga[j] / a;
                }
            }
            p
        }
        // the Rankine regions returned above
        Region::TensionPlane | Region::TensionEdge | Region::TensionApex
        | Region::TensionAndPlane | Region::TensionCorner | Region::TensionAndEdge => zero,
        Region::RightEdge | Region::LeftEdge => {
            let (db, gb) = if region == Region::RightEdge {
                (stress_change(m, n6), [1.0 + sf, -(1.0 - sf), 0.0]) // sigma_1 - sigma_2
            } else {
                (stress_change(m, n2), [0.0, 1.0 + sf, -(1.0 - sf)]) // sigma_2 - sigma_3
            };
            let r = [[dot(ga, d1) + m.viscosity, dot(ga, db)],
                     [dot(gb, d1), dot(gb, db) + m.viscosity]];
            let det = r[0][0] * r[1][1] - r[0][1] * r[1][0];
            let inv = [[r[1][1] / det, -r[0][1] / det], [-r[1][0] / det, r[0][0] / det]];
            let mut p = identity;
            for i in 0..3 {
                for j in 0..3 {
                    // d dgamma_a / d trial_j and d dgamma_b / d trial_j
                    let dga = inv[0][0] * ga[j] + inv[0][1] * gb[j];
                    let dgb = inv[1][0] * ga[j] + inv[1][1] * gb[j];
                    p[i][j] -= d1[i] * dga + db[i] * dgb;
                }
            }
            p
        }
    }
}

/// The stiffness of a point returned to the apex, (normal part, shear part)
/// of D_Koiter / alpha in principal axes (spec 038, D3; the reference's
/// `apex_stiffness`): Clausen (2007), Eqs. (8.5), (8.6) and (8.8). None when
/// the trial is already at the apex: there is no plastic strain.
fn apex_stiffness(m: &MohrCoulomb, trial: [f64; 3], returned: [f64; 3]) -> Option<([[f64; 3]; 3], f64)> {
    let a = [trial[0] - returned[0], trial[1] - returned[1], trial[2] - returned[2]];
    let largest = |s: [f64; 3]| s[0].abs().max(s[1].abs()).max(s[2].abs());
    if largest(a) <= TOLERANCE * largest(trial).max(1.0) {
        return None;
    }
    let (g, k, nu) = (m.shear_modulus(), m.bulk_modulus(), m.poisson);
    let lam = k - 2.0 * g / 3.0;
    let strain = [
        (a[0] - nu * (a[1] + a[2])) / m.young,
        (a[1] - nu * (a[0] + a[2])) / m.young,
        (a[2] - nu * (a[0] + a[1])) / m.young,
    ];
    let work = dot(strain, a);
    let mut c = [[0.0; 3]; 3];
    for i in 0..3 {
        for j in 0..3 {
            let de = lam + if i == j { 2.0 * g } else { 0.0 };
            c[i][j] = (de - a[i] * a[j] / work) / APEX_ALPHA;
        }
    }
    Some((c, g / APEX_ALPHA))
}

/// Assemble d sigma / d eps on (xx, yy, xy) from the principal derivatives:
/// Appendix A, Box A.3 and Eqs. (A.28)-(A.33), for the in-plane pair (hi, lo)
/// at sorted positions `h` and `l`.
fn tangent(
    m: &MohrCoulomb,
    h: usize,
    l: usize,
    trial: [f64; 3],
    returned: [f64; 3],
    region: Region,
    theta: f64,
) -> [[f64; 3]; 3] {
    let (g, k) = (m.shear_modulus(), m.bulk_modulus());
    let lam = k - 2.0 * g / 3.0;
    let p = principal_derivatives(m, region, if m.viscosity != 0.0 { Some(trial) } else { None });
    let de = |i: usize, j: usize| lam + if i == j { 2.0 * g } else { 0.0 };
    // (P De)[i][j], j in-plane
    let c = |i: usize, j: usize| (0..3).map(|q| p[i][q] * de(q, j)).sum::<f64>();
    let (mut c_hh, mut c_hl, mut c_lh, mut c_ll) = (c(h, h), c(h, l), c(l, h), c(l, l));
    let gap = trial[h] - trial[l];
    let mut shear = if gap.abs() > TOLERANCE * trial[h].abs().max(trial[l].abs()).max(1.0) {
        g * (returned[h] - returned[l]) / gap // (A.28)
    } else {
        g * (p[h][h] - p[h][l]) // (A.30)
    };
    if region == Region::Apex {
        if let Some((normal, s)) = apex_stiffness(m, trial, returned) {
            (c_hh, c_hl, c_lh, c_ll) = (normal[h][h], normal[h][l], normal[l][h], normal[l][l]);
            shear = s;
        }
    }
    let (cs, sn) = (theta.cos(), theta.sin());
    let a = [
        [cs * cs, sn * sn, -2.0 * sn * cs],
        [sn * sn, cs * cs, 2.0 * sn * cs],
        [sn * cs, -sn * cs, cs * cs - sn * sn],
    ];
    let cp = [[c_hh, c_hl, 0.0], [c_lh, c_ll, 0.0], [0.0, 0.0, shear]];
    // D = A C A^T
    let mut ac = [[0.0; 3]; 3];
    for i in 0..3 {
        for j in 0..3 {
            ac[i][j] = (0..3).map(|q| a[i][q] * cp[q][j]).sum();
        }
    }
    let mut d = [[0.0; 3]; 3];
    for i in 0..3 {
        for j in 0..3 {
            d[i][j] = (0..3).map(|q| ac[i][q] * a[j][q]).sum();
        }
    }
    d
}

/// The tangent in axisymmetry (the reference's _tangent with
/// axisymmetric): C keeps the hoop row and column, (P De)[i][j] for i, j in
/// (hi, lo, hoop) at sorted positions `h`, `l`, `z`, and the rotation leaves
/// the hoop direction as it is.
#[allow(clippy::too_many_arguments)]
fn tangent_axisymmetric(
    m: &MohrCoulomb,
    h: usize,
    l: usize,
    z: usize,
    trial: [f64; 3],
    returned: [f64; 3],
    region: Region,
    theta: f64,
) -> [[f64; 4]; 4] {
    let (g, k) = (m.shear_modulus(), m.bulk_modulus());
    let lam = k - 2.0 * g / 3.0;
    let p = principal_derivatives(m, region, if m.viscosity != 0.0 { Some(trial) } else { None });
    let de = |i: usize, j: usize| lam + if i == j { 2.0 * g } else { 0.0 };
    let apex = if region == Region::Apex { apex_stiffness(m, trial, returned) } else { None };
    let c = |i: usize, j: usize| match &apex {
        Some((normal, _)) => normal[i][j],
        None => (0..3).map(|q| p[i][q] * de(q, j)).sum::<f64>(),
    };
    let gap = trial[h] - trial[l];
    let shear = if let Some((_, s)) = &apex {
        *s
    } else if gap.abs() > TOLERANCE * trial[h].abs().max(trial[l].abs()).max(1.0) {
        g * (returned[h] - returned[l]) / gap // (A.28)
    } else {
        g * (p[h][h] - p[h][l]) // (A.30)
    };
    let (cs, sn) = (theta.cos(), theta.sin());
    let a = [
        [cs * cs, sn * sn, 0.0, -2.0 * sn * cs],
        [sn * sn, cs * cs, 0.0, 2.0 * sn * cs],
        [0.0, 0.0, 1.0, 0.0],
        [sn * cs, -sn * cs, 0.0, cs * cs - sn * sn],
    ];
    let cp = [
        [c(h, h), c(h, l), c(h, z), 0.0],
        [c(l, h), c(l, l), c(l, z), 0.0],
        [c(z, h), c(z, l), c(z, z), 0.0],
        [0.0, 0.0, 0.0, shear],
    ];
    let mut ac = [[0.0; 4]; 4];
    for i in 0..4 {
        for j in 0..4 {
            ac[i][j] = (0..4).map(|q| a[i][q] * cp[q][j]).sum();
        }
    }
    let mut d = [[0.0; 4]; 4];
    for i in 0..4 {
        for j in 0..4 {
            d[i][j] = (0..4).map(|q| ac[i][q] * a[j][q]).sum();
        }
    }
    d
}

/// The trial stress returned: (order, trial, returned, region, theta), with
/// the in-plane pair named 0 = hi, 1 = lo and the out-of-plane direction 2
/// (zz in plane strain, the hoop one in axisymmetry), sorted descending
/// (stable, as Python's).
fn returned_from(m: &MohrCoulomb, t: [f64; 4])
                 -> Result<([usize; 3], [f64; 3], [f64; 3], Region, f64), ReturnMappingError> {
    let (p_hi, p_lo, theta) = principal_in_plane(t[0], t[1], t[3]);
    let named = [p_hi, p_lo, t[2]];
    let mut order = [0usize, 1, 2];
    order.sort_by(|&a, &b| named[b].partial_cmp(&named[a]).unwrap());
    let trial = [named[order[0]], named[order[1]], named[order[2]]];
    let (returned, region) = return_principal(m, trial)?;
    Ok((order, trial, returned, region, theta))
}

/// (v) assembly: sigma = sum sigma_i e_i x e_i, same directions.
fn assembled(order: [usize; 3], returned: [f64; 3], theta: f64) -> [f64; 4] {
    let mut new = [0.0; 3];
    for (k, &n) in order.iter().enumerate() {
        new[n] = returned[k];
    }
    let (c, s) = (theta.cos(), theta.sin());
    let (hi, lo) = (new[0], new[1]);
    [hi * c * c + lo * s * s, hi * s * s + lo * c * c, new[2], (hi - lo) * s * c]
}

/// update() in axisymmetry: `stress` (sigma_r, sigma_z, sigma_theta,
/// tau_rz) and `strain_increment` (d_eps_r, d_eps_z, d_eps_theta,
/// d_gamma_rz).
pub fn update_axisymmetric(
    m: &MohrCoulomb,
    stress: [f64; 4],
    strain_increment: [f64; 4],
) -> Result<UpdateAxisymmetric, ReturnMappingError> {
    let d = crate::elastic::axisymmetric_stress_increment(m.young, m.poisson, strain_increment);
    let t = [stress[0] + d[0], stress[1] + d[1], stress[2] + d[2], stress[3] + d[3]];
    let (order, trial, returned, region, theta) = returned_from(m, t)?;
    let position = |name: usize| order.iter().position(|&n| n == name).unwrap();
    let tangent = tangent_axisymmetric(m, position(0), position(1), position(2), trial, returned,
                                       region, theta);
    if region == Region::Elastic {
        return Ok(UpdateAxisymmetric { stress: t, region, tangent });
    }
    Ok(UpdateAxisymmetric { stress: assembled(order, returned, theta), region, tangent })
}

/// Box 8.4: elastic predictor, spectral decomposition, return, assembly,
/// and the consistent tangent of this update. `stress` is (sigma_xx,
/// sigma_yy, sigma_zz, tau_xy) at the start of the increment and
/// `strain_increment` (d_eps_xx, d_eps_yy, d_gamma_xy), with d_eps_zz = 0.
pub fn update(
    m: &MohrCoulomb,
    stress: [f64; 4],
    strain_increment: [f64; 3],
) -> Result<Update, ReturnMappingError> {
    let d = crate::elastic::stress_increment(m.young, m.poisson, strain_increment);
    let (t_xx, t_yy, t_zz, t_xy) = (stress[0] + d[0], stress[1] + d[1], stress[2] + d[2], stress[3] + d[3]);
    // (ii) spectral decomposition: two in-plane principal stresses and zz,
    // named 0 = hi, 1 = lo, 2 = zz, sorted descending (stable, as Python's)
    let (p_hi, p_lo, theta) = principal_in_plane(t_xx, t_yy, t_xy);
    let named = [p_hi, p_lo, t_zz];
    let mut order = [0usize, 1, 2];
    order.sort_by(|&a, &b| named[b].partial_cmp(&named[a]).unwrap());
    let trial = [named[order[0]], named[order[1]], named[order[2]]];
    let (returned, region) = return_principal(m, trial)?;
    let h = order.iter().position(|&n| n == 0).unwrap();
    let l = order.iter().position(|&n| n == 1).unwrap();
    let tangent = tangent(m, h, l, trial, returned, region, theta);
    if region == Region::Elastic {
        return Ok(Update { stress: [t_xx, t_yy, t_zz, t_xy], region, tangent });
    }
    // (v) assembly: sigma = sum sigma_i e_i x e_i, same directions
    let mut new = [0.0; 3];
    for (k, &n) in order.iter().enumerate() {
        new[n] = returned[k];
    }
    let (c, s) = (theta.cos(), theta.sin());
    let (hi, lo) = (new[0], new[1]);
    Ok(Update {
        stress: [hi * c * c + lo * s * s, hi * s * s + lo * c * c, new[2], (hi - lo) * s * c],
        region,
        tangent,
    })
}
