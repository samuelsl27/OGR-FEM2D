# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Spec 020, T0b: the settlement of a strip load on a layer whose Young's
modulus grows linearly with depth (case 052, VER-STR-25), computed apart from
the finite elements of this program.

1. **Gibson (1967), deduced here** (the paper is not in the library). Plane
   strain, incompressible, G = m z (z the depth): with a Fourier transform in
   x, u = i U(z) e^{ikx}, w = W(z) e^{ikx}, P = Pi(z) e^{ikx} (P the pressure,
   tension positive sigma = -P I + 2 G eps), the mode W = A e^{-kz}, U = W'/k
   = -A e^{-kz}, Pi = 2 m A e^{-kz} satisfies the incompressibility and both
   equations of equilibrium for every k (written out in ``gibson_mode``), and
   the free surface (sigma_xz = 0 because G(0) = 0; sigma_zz = -P = -p) gives
   **W(0) = p_hat / (2 m) for every wavenumber**: the surface settles p(x)/(2m)
   under any load and nothing outside it. Its sigma_zz = -p_hat (1 + kz)
   e^{-kz} is that of a homogeneous half-space. Checked here by substituting
   the mode in the equations with finite differences.

2. **The layer of the case**, by a Fourier cosine series in x (x = 0 an axis
   of symmetry and x = L a roller: u = 0 at both, so u ~ sin(k x), w ~ cos(k x),
   k = n pi / L, exact separation) and, for each mode, the 1-D problem in z
   solved by quadratic finite elements in z on a geometric mesh (the energy
   of the mode, integrated in x: q = (lam + 2G)(k^2 U^2 + W'^2) + 2 lam k U W'
   + G (U' - k W)^2), with U = W = 0 at the fixed base and the load
   p_n W(0). This is an independent method: one dimension, refined until the
   digits stop moving, no triangles, no plasticity, no assembly of this
   program.

**Finding** (regla 6): with nu < 1/2 and E(0) -> 0 the volumetric compliance
of the soft top gives the surface settlement a term that grows like
ln(1 / E0): with the card's E0 = 0.0001 kPa the layer settles 54.96 mm under
the load, not 50 (Gibson's 50 mm is the limit nu = 1/2), and a finite-element
mesh sees only down to its first integration point (so the reference
program's 46.8 mm is a mesh value, not 6.4 % of an error against 50). Case
052 therefore takes E0 = 29.9 kPa (= 299 x 0.1 m: the modulus of 0.1 m of
depth), where the series converges and a mesh can resolve the top.

Run: ``.venv/Scripts/python gibson.py`` (about a minute).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

L, H, P, NU, ALPHA = 7.0, 4.0, 10.0, 0.495, 299.0     # card: m, m, kPa, -, kPa/m
HALF_WIDTH = 1.0                                      # the load from x = 0 to 1 m
GP, GW = np.polynomial.legendre.leggauss(4)


# ------------------------------------------------------------ 1. Gibson
def gibson_mode(m: float, k: float, a: float, z):
    """U, W, Pi of the decaying mode and the residuals of the incompressibility
    and of the two equations of equilibrium (Fourier in x, G = m z), by
    central differences in z."""
    h = 1e-5
    W = lambda z: a * np.exp(-k * z)
    U = lambda z: -a * np.exp(-k * z)
    Pi = lambda z: 2.0 * m * a * np.exp(-k * z)
    d = lambda f, z: (f(z + h) - f(z - h)) / (2 * h)
    G = lambda z: m * z
    # x: -k Pi - 2 G k^2 U + (G (U' + k W))' = 0 ; z: -Pi' - k G (U' + k W) + (2 G W')' = 0
    s = lambda z: G(z) * (d(U, z) + k * W(z))
    t = lambda z: 2.0 * G(z) * d(W, z)
    incompressible = -k * U(z) + d(W, z)
    eq_x = -k * Pi(z) - 2.0 * G(z) * k * k * U(z) + d(s, z)
    eq_z = -d(Pi, z) - k * G(z) * (d(U, z) + k * W(z)) + d(t, z)
    return incompressible, eq_x, eq_z


# ------------------------------------------------------------ 2. the layer
def _zgrid(n: int, zmin: float, depth: float) -> np.ndarray:
    return np.concatenate([[0.0], np.geomspace(zmin, depth, n)])


def mode_settlement(k, pn, z, E0, alpha=ALPHA, nu=NU):
    """W(0) of one mode: the quadratic elements in z (module's notes)."""
    ne = len(z) - 1
    nn = 2 * ne + 1
    a, b = z[:-1], z[1:]
    h = b - a
    t = (GP + 1.0) / 2.0
    N = np.stack([2 * (t - 0.5) * (t - 1), -4 * t * (t - 1), 2 * t * (t - 0.5)])      # (3, g)
    dN = np.stack([4 * t - 3, -8 * t + 4, 4 * t - 1])                                 # (3, g)
    zz = a[:, None] + t[None, :] * h[:, None]                                       # (e, g)
    w = GW[None, :] * h[:, None] / 2.0
    E = E0 + alpha * zz
    G = E / (2 * (1 + nu))
    lam = 2 * G * nu / (1 - 2 * nu)
    M = lam + 2 * G
    # B vectors over the 6 local dofs (U0, W0, U1, W1, U2, W2)
    BU = np.zeros((6, len(GP)))
    BW = np.zeros((6, len(GP)))
    BU[0::2] = N
    BW[1::2] = N
    dNe = dN[None, :, :] / h[:, None, None]                                         # (e, 3, g)
    BdU = np.zeros((ne, 6, len(GP)))
    BdW = np.zeros((ne, 6, len(GP)))
    BdU[:, 0::2] = dNe
    BdW[:, 1::2] = dNe
    S = BdU - k * BW[None]
    Ke = (np.einsum("eg,ig,jg->eij", M * k * k * w, BU, BU)
          + np.einsum("eg,eig,ejg->eij", M * w, BdW, BdW)
          + np.einsum("eg,ig,ejg->eij", lam * k * w, BU, BdW)
          + np.einsum("eg,eig,jg->eij", lam * k * w, BdW, BU)
          + np.einsum("eg,eig,ejg->eij", G * w, S, S))
    idx = np.array([[2 * (2 * e + j) + c for j in range(3) for c in range(2)] for e in range(ne)])
    rows = np.repeat(idx, 6, axis=1).ravel()
    cols = np.tile(idx, (1, 6)).ravel()
    n = 2 * nn
    K = sp.csr_matrix((Ke.ravel(), (rows, cols)), shape=(n, n))
    f = np.zeros(n)
    f[1] = pn
    fixed = {2 * (nn - 1), 2 * (nn - 1) + 1}
    if k == 0.0:
        fixed |= {2 * j for j in range(nn)}          # the mean mode has no u
    free = np.array(sorted(set(range(n)) - fixed))
    x = np.zeros(n)
    x[free] = spl.spsolve(K[free][:, free].tocsc(), f[free])
    return x[1]


def layer_settlement(E0, xs, modes=400, elements=300, zmin=1e-7, width=L, depth=H,
                     load=HALF_WIDTH, nu=NU, alpha=ALPHA):
    """w(x, 0) at ``xs`` (positive down, m) for the strip p on 0 <= x <= load."""
    z = _zgrid(elements, zmin, depth)
    W = np.empty(modes)
    for n in range(modes):
        k = n * np.pi / width
        pn = P * load / width if n == 0 else 2 * P * np.sin(k * load) / (width * k)
        W[n] = mode_settlement(k, pn, z, E0, alpha, nu)
    ks = np.arange(modes) * np.pi / width
    return [float((W * np.cos(ks * x)).sum()) for x in xs]


XS = (0.0, 0.2, 0.4, 0.6, 0.8)


def main():
    print("1. Gibson's mode in the equations (residuals, m = 100, k = 0.7, A = 1):")
    for zz in (0.3, 1.0, 2.5):
        print("   z =", zz, ["%.2e" % abs(r) for r in gibson_mode(100.0, 0.7, 1.0, zz)])
    print("   per mode, W(0) 2m / p_n -> 1 (nu = 0.49999, E0 = 0, deep layer):")
    zdeep = _zgrid(300, 1e-9, 60.0)
    for k in (0.5, 1.0, 3.0):
        w0 = mode_settlement(k, 1.0, zdeep, 0.0, alpha=299.0, nu=0.49999)
        m = 299.0 / (2 * 1.49999)
        print(f"   k = {k}: {w0 * 2 * m:.6f}")
    print("2. The layer of the case, w(x, 0) in mm at x =", XS)
    for E0 in (29.9,):
        for modes, elements in ((200, 200), (400, 300), (800, 400)):
            w = layer_settlement(E0, XS, modes, elements)
            print(f"   E0 = {E0}, {modes} modes, {elements} elements:",
                  " ".join(f"{1e3 * v:.4f}" for v in w))
    print("   the finding: E0 = 1e-4 (the card) and E0 = 1, 400 modes, 300 elements:")
    for E0 in (1e-4, 1.0):
        w = layer_settlement(E0, XS, 400, 300, zmin=1e-9)
        print(f"   E0 = {E0}:", " ".join(f"{1e3 * v:.4f}" for v in w))


if __name__ == "__main__":
    main()
