# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The circular hole in an infinite anisotropic medium under a far-field
stress (VER-STR-08; spec 022, D19), CHECKED AS AN IDENTITY.

The formulas are those the case card transcribes (Lekhnitskii, by Amadei
1983): the card is not a source, and Amadei (1983) and Lekhnitskii are not
at hand. So this module does not trust them: ``check()`` verifies that the
field they give is a solution of plane anisotropic elasticity with the
compliance of the material, and by the uniqueness theorem (Jaeger, Cook and
Zimmerman 2007, §5.9, pp. 135-137) it is then THE solution:

1. equilibrium, d sigma_x/dx + d tau_xy/dy = 0 and d tau_xy/dx + d sigma_y/dy
   = 0, by central differences at points of the medium;
2. the strains of the displacements, by central differences, equal those of
   Hooke's law of the material on the stress the hole adds (compatibility
   follows: the strains come from a displacement);
3. the wall of the hole free of traction, sigma . n = 0 at r = a;
4. the stress tends to the far field and the displacement to nought far away.

Conventions of the card's formulas, found by the checks (2 and 3 hold only
so): **compression positive** for the stresses (sigma_x0 = sigma_y0 = 10
MPa of compression) with **shortening positive** strains, eps_x = -du_x/dx,
and the displacements along +x and +y. The displacement is the one the hole
causes (the far field starts from nought).

The compliance (D3, D6): Jaeger, Cook and Zimmerman (2007), Eqs.
(5.185)-(5.188) in the axes of the material, nu_ij = -eps_j/eps_i under
sigma_i, nu_ij/E_i = nu_ji/E_j; in plane strain the reduced one,
b_ij = s_ij - s_i3 s_3j / s_33, which is what eps_33 = 0 leaves. It is built
here from the engineering moduli on its own, not with the engine's code, so
that the engine is compared with something it did not write.

With the axes of the material at an angle alpha (D5), the problem is the one
with alpha = 0 turned: the hole is round and a hydrostatic far field is the
same in every frame, so the field at a point is the field of alpha = 0 at
the point turned back, with its tensors turned (``solution`` does it).

Run it to print the checks: ``python lekhnitskii.py``.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

import numpy as np


def compliance(e1, e2, e3, nu12, nu13, nu23, g12):
    """The 4 x 4 compliance on (sigma_11, sigma_22, sigma_33, tau_12) ->
    (eps_11, eps_22, eps_33, gamma_12), Eqs. (5.185)-(5.188): s_ij =
    -nu_ij / E_i off the diagonal."""
    s = np.zeros((4, 4))
    s[0, 0], s[1, 1], s[2, 2], s[3, 3] = 1.0 / e1, 1.0 / e2, 1.0 / e3, 1.0 / g12
    s[0, 1] = s[1, 0] = -nu12 / e1
    s[0, 2] = s[2, 0] = -nu13 / e1
    s[1, 2] = s[2, 1] = -nu23 / e2
    return s


def reduced(s):
    """b_ij = s_ij - s_i3 s_3j / s_33 on (11, 22, 12): eps_33 = 0."""
    keep = [0, 1, 3]
    return np.array([[s[i, j] - s[i, 2] * s[2, j] / s[2, 2] for j in keep] for i in keep])


def _roots(b):
    """mu_1, mu_2 of the card (b_16 = b_26 = 0): the roots with a positive
    imaginary part of b11 mu^4 + (2 b12 + b66) mu^2 + b22 = 0."""
    a11, a12, a22, a66 = b[0, 0], b[0, 1], b[1, 1], b[2, 2]
    k = 2.0 * a12 + a66
    disc = complex(k * k - 4.0 * a11 * a22)
    m1 = 1j * np.sqrt((k - np.sqrt(disc)) / (2.0 * a11))
    m2 = 1j * np.sqrt((k + np.sqrt(disc)) / (2.0 * a11))
    return complex(m1), complex(m2)


def _branch(z, mu, a):
    """sqrt((z/a)^2 - 1 - mu^2) on the branch that gives |epsilon| >= 1
    outside the hole (the map of the exterior). The product of the two
    roots epsilon is (1 + i mu)/(1 - i mu), of modulus (1 - beta)/(1 + beta)
    < 1 for mu = i beta: on the wall one has modulus 1 and the other less, so
    the larger one is taken (a test on |epsilon| >= 1 would fail there by
    rounding)."""
    w = np.sqrt((z / a) ** 2 - 1.0 - mu * mu + 0j)
    plus = np.abs(z / a + w)
    minus = np.abs(z / a - w)
    w = np.where(minus > plus, -w, w)
    return w, (z / a + w) / (1.0 - 1j * mu)


def solution_aligned(b, a, sx0, sy0, txy0, x, y):
    """The card's field with the axes of the material along x, y: stresses
    (sigma_x, sigma_y, tau_xy) and displacements (u_x, u_y), compression
    positive, at the points (x, y)."""
    mu1, mu2 = _roots(b)
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    z1, z2 = x + mu1 * y, x + mu2 * y
    w1, e1 = _branch(z1, mu1, a)
    w2, e2 = _branch(z2, mu2, a)
    delta = mu2 - mu1
    abar = -(a / 2.0) * (sy0 - 1j * txy0)
    bbar = (a / 2.0) * (txy0 - 1j * sx0)
    phi1 = (mu2 * abar - bbar) / (delta * e1)
    phi2 = -(mu1 * abar - bbar) / (delta * e2)
    d1 = -(mu2 * abar - bbar) / (a * delta * e1 * w1)
    d2 = (mu1 * abar - bbar) / (a * delta * e2 * w2)
    a11, a12, a22 = b[0, 0], b[0, 1], b[1, 1]
    p1, p2 = a11 * mu1 ** 2 + a12, a11 * mu2 ** 2 + a12
    q1, q2 = a12 * mu1 + a22 / mu1, a12 * mu2 + a22 / mu2
    sx = sx0 + 2.0 * np.real(mu1 ** 2 * d1 + mu2 ** 2 * d2)
    sy = sy0 + 2.0 * np.real(d1 + d2)
    txy = txy0 - 2.0 * np.real(mu1 * d1 + mu2 * d2)
    ux = -2.0 * np.real(p1 * phi1 + p2 * phi2)
    uy = -2.0 * np.real(q1 * phi1 + q2 * phi2)
    return (sx, sy, txy), (ux, uy)


def _turn_tensor(sx, sy, txy, angle):
    """The components of a symmetric tensor in axes turned by ``angle``
    (Jaeger, Cook and Zimmerman 2007, Eq. 2.30): from the frame where they
    are given to the frame whose x axis is at ``angle`` from it."""
    c, s = math.cos(angle), math.sin(angle)
    return (c * c * sx + s * s * sy + 2.0 * c * s * txy,
            s * s * sx + c * c * sy - 2.0 * c * s * txy,
            -c * s * sx + c * s * sy + (c * c - s * s) * txy)


def solution(constants, alpha, a, p0, x, y):
    """The field of the hole in the global axes, the material at ``alpha``
    (radians, x to axis 1, anticlockwise) and the hydrostatic far field p0
    (compression positive): ((sigma_x, sigma_y, tau_xy), (u_x, u_y))."""
    b = reduced(compliance(*constants))
    c, s = math.cos(alpha), math.sin(alpha)
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    xm, ym = c * x + s * y, -s * x + c * y             # the point in the material's axes
    (sx, sy, txy), (ux, uy) = solution_aligned(b, a, p0, p0, 0.0, xm, ym)
    gx, gy, gxy = _turn_tensor(sx, sy, txy, -alpha)    # back to the global axes
    return (gx, gy, gxy), (c * ux - s * uy, s * ux + c * uy)


def check(constants, a=1.0, p0=10.0, h=1e-5):
    """The four checks of the module, at points of the medium and of the
    wall; returns the largest relative error of each."""
    b = reduced(compliance(*constants))
    rng = np.random.default_rng(22)
    r = a * (1.05 + 4.0 * rng.random(200))
    t = 2.0 * math.pi * rng.random(200)
    x, y = r * np.cos(t), r * np.sin(t)

    def field(px, py):
        return solution_aligned(b, a, p0, p0, 0.0, px, py)

    (sx, sy, txy), (ux, uy) = field(x, y)
    (sxa, _sya, txya), (uxa, uya) = field(x + h, y)
    (sxb, _syb, txyb), (uxb, uyb) = field(x - h, y)
    (_sxc, syc, txyc), (uxc, uyc) = field(x, y + h)
    (_sxd, syd, txyd), (uxd, uyd) = field(x, y - h)
    scale = abs(p0) / a
    eq1 = (sxa - sxb + txyc - txyd) / (2 * h)
    eq2 = (txya - txyb + syc - syd) / (2 * h)
    equilibrium = float(np.max(np.abs(np.concatenate([eq1, eq2]))) / scale)
    # strains of the displacements, shortening positive
    ex = -(uxa - uxb) / (2 * h)
    ey = -(uyc - uyd) / (2 * h)
    gxy = -((uxc - uxd) + (uya - uyb)) / (2 * h)
    ds = np.vstack([sx - p0, sy - p0, txy])              # the stress the hole adds
    hooke = b @ ds
    strain_scale = abs(p0) * float(np.max(np.abs(b)))
    strains = float(np.max(np.abs(np.vstack([ex, ey, gxy]) - hooke)) / strain_scale)
    # the wall
    tw = np.linspace(0.0, 2.0 * math.pi, 181)
    xw, yw = a * np.cos(tw), a * np.sin(tw)
    (swx, swy, swxy), _ = field(xw * (1 + 1e-12), yw * (1 + 1e-12))
    nx, ny = np.cos(tw), np.sin(tw)
    tx, ty = swx * nx + swxy * ny, swxy * nx + swy * ny
    wall = float(np.max(np.hypot(tx, ty)) / abs(p0))
    # far away
    (sfx, sfy, sfxy), (ufx, ufy) = field(np.array([1e4 * a]), np.array([0.7e4 * a]))
    far = float(max(abs(sfx[0] - p0), abs(sfy[0] - p0), abs(sfxy[0])) / abs(p0))
    (_s, (unx, uny)) = field(np.array([a]), np.array([0.0]))
    far_u = float(max(abs(ufx[0]), abs(ufy[0])) / max(abs(unx[0]), abs(uny[0]), 1e-300))
    return {"equilibrium": equilibrium, "hooke_strains": strains, "free_wall": wall,
            "far_stress": far, "far_displacement": far_u}


#: The card's constants (VER-STR-08, table 8.1) in the notation of D3: the
#: strata horizontal, axis 1 along them (E1 = 40 000 MPa = E3), axis 2 their
#: normal (E2 = 20 000), nu12 = 0.2 (load along 1, contraction along 2), nu13 =
#: 0.25 in the plane of isotropy, G12 = 4000; nu23 = nu12 E2 / E1 (D4).
CARD = (40000.0, 20000.0, 40000.0, 0.2, 0.25, 0.2 * 20000.0 / 40000.0, 4000.0)


if __name__ == "__main__":
    print("checks, the card's material:", check(CARD))
    print("checks, another one:", check((30000.0, 10000.0, 25000.0, 0.15, 0.3, 0.1, 6000.0)))
    # near-isotropic: Kirsch for a hydrostatic field, sigma_theta = 2 p0 and
    # u_r = p0 a / (2 G) at the wall (Jaeger, Cook and Zimmerman 2007, §8.4)
    e, nu = 10000.0, 0.2
    iso = (e, e * 1.0001, e, nu, nu, nu * 1.0001, e / (2 * (1 + nu)))
    (sx, sy, txy), (ux, uy) = solution(iso, 0.0, 1.0, 30.0, np.array([1.0, 0.0]),
                                       np.array([0.0, 1.0]))
    print("near-isotropic at (1, 0): sigma_y =", sy[0], "(Kirsch 60); u_x =", ux[0],
          "(Kirsch -", 30.0 / (2 * e / (2 * (1 + nu))), ")")
    (sx, sy, txy), (ux, uy) = solution(CARD, 0.0, 1.0, 10.0, np.array([1.0, 0.0]),
                                       np.array([0.0, 1.0]))
    print("card, wall at 0 deg: sigma_theta =", sy[0], "u_x =", ux[0],
          "; at 90 deg: sigma_theta =", sx[1], "u_y =", uy[1])
