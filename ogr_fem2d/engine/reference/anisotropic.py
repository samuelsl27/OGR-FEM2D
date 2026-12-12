# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Linear anisotropic elasticity: orthotropic in the axes of the material, the
transversely isotropic as a case of it (spec 022, D2-D7; docs/motor/leyes.md).

Source: Jaeger, J. C., Cook, N. G. W. and Zimmerman, R. W. (2007).
*Fundamentals of Rock Mechanics*, 4th ed., §5.10, pp. 137-144.

**The compliance** in the axes of the material (Eqs. 5.185-5.188, "Amadei,
1983, p. 11"), on (sigma_11, sigma_22, sigma_33, tau_12) to (eps_11, eps_22,
eps_33, gamma_12), gamma the engineering shear strain:

    s_ii = 1 / E_i,   s_ij = -nu_ij / E_i,   s_66 = 1 / G_12

with **nu_ij = -eps_j / eps_i in a uniaxial test along i** and the
reciprocity nu_ij / E_i = nu_ji / E_j (the text after Eq. 5.191), which
makes it symmetric (D3). The transversely isotropic one (D4): plane of
isotropy 1-3, axis of symmetry 2, so E_3 = E_1 and nu_32 = nu_12, whence
nu_23 = nu_12 E_2 / E_1 (``transverse``).

**The axes** (D5): 1 and 2 in the plane of the analysis, 3 out of it (z in
plane strain, theta in axisymmetry); ``angle`` from x to axis 1,
anticlockwise, in radians. The stress vectors (x, y, z, xy) of the global
axes turn to those of the material with sigma_m = T sigma_g, the rotation of
a second-order tensor tau' = L tau L^T (Eq. 2.30) about the axis 3 written
on the vectors; the work sigma . eps does not depend on the axes, so the
engineering strains go with T^T, eps_g = T^T eps_m, and **S_g = T^T S_m T**
(our derivation; the tests check the symmetry, the energy and the turn by
pi). A turn about the axis 3 keeps the shears out of the plane uncoupled,
so every angle is valid in both analyses.

**Plane strain** (D6): eps_z = 0 gives sigma_z = -(S_zx sigma_x + S_zy
sigma_y + S_zxy tau_xy) / S_zz and the reduced compliance b_ij = S_ij - S_iz
S_zj / S_zz on (x, y, xy), whose inverse is the 3 x 3 D. Through it E_3,
nu_13 and nu_23 act. **Axisymmetry**: D = S_g^-1, 4 x 4 on (r, z, theta, rz),
the same order as (x, y, z, xy). With isotropic constants both are those of
elastic.py (Zienkiewicz and Taylor 2000, Eqs. 4.15-4.16 and 5.12), the
identity of the tests.

**Admissible** (D7): the strain energy positive definite, Eqs. (5.189)-
(5.191) of the source (Amadei et al. 1987): E_i, G_12 > 0, 1 - nu_ij nu_ji >
0 and the determinant 1 - nu_12 nu_21 - nu_23 nu_32 - nu_13 nu_31 - 2 nu_21
nu_32 nu_13 > 0. The (5.191) of the book repeats nu_yz nu_zy where nu_zx nu_xz
belongs (an erratum seen on the page, spec 022); the determinant is written
here from the matrix. G_13 and G_23 do not act in two dimensions (the shears
out of the plane are nought) and are not asked (rule 7).

A law of the common contract (laws.py) with no state; it never yields. Only
in the reference: the Rust variant hands a stage with a row of kind 5 to it
(spec 022, D9; compiled.py).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .elastic import Elastic
from .laws import LawParameters, LawUpdate


@dataclass(frozen=True)
class Anisotropic(LawParameters):
    """Material: the seven constants of an orthotropic material that act
    in two dimensions, in consistent units, and the angle of its axis 1 from
    x (radians, anticlockwise)."""
    e1: float
    e2: float
    e3: float
    nu12: float
    nu13: float
    nu23: float
    g12: float
    angle: float = 0.0

    #: its kind and its parameters in the material table (interface.py)
    KIND = 5

    @classmethod
    def transverse(cls, e1: float, e2: float, nu12: float, nu13: float, g12: float,
                   angle: float = 0.0) -> "Anisotropic":
        """The transversely isotropic material (D4): plane of isotropy 1-3,
        E_3 = E_1 and nu_23 = nu_12 E_2 / E_1."""
        return cls(e1, e2, e1, nu12, nu13, nu12 * e2 / e1, g12, angle)

    def table_row(self) -> tuple[float, ...]:
        return (self.e1, self.e2, self.e3, self.nu12, self.nu13, self.nu23, self.g12,
                self.angle)

    @classmethod
    def from_row(cls, row) -> "Anisotropic":
        return cls(*(float(x) for x in row[1:9]))

    # ------------------------------------------------------------ matrices
    def material_compliance(self) -> list[list[float]]:
        """S_m, 4 x 4 on (11, 22, 33, 12): Eqs. (5.185)-(5.188)."""
        e1, e2, e3 = self.e1, self.e2, self.e3
        return [[1.0 / e1, -self.nu12 / e1, -self.nu13 / e1, 0.0],
                [-self.nu12 / e1, 1.0 / e2, -self.nu23 / e2, 0.0],
                [-self.nu13 / e1, -self.nu23 / e2, 1.0 / e3, 0.0],
                [0.0, 0.0, 0.0, 1.0 / self.g12]]

    def compliance(self) -> list[list[float]]:
        """S_g = T^T S_m T, 4 x 4 on (x, y, z, xy) of the global axes."""
        t = rotation(self.angle)
        s = self.material_compliance()
        st = _matmul(s, t)
        return _matmul(_transpose(t), st)

    def elastic_matrix(self, axisymmetric: bool) -> list[list[float]]:
        """D in the analysis: 4 x 4 on (r, z, theta, rz) in axisymmetry,
        3 x 3 on (x, y, xy) in plane strain (the inverse of the reduced
        compliance)."""
        s = self.compliance()
        if axisymmetric:
            return inverse(s)
        return inverse(reduced(s))

    def integrate(self, stress, state, strain_increment) -> LawUpdate:
        """The stress after the strain increment, and D (the law is linear:
        the tangent is D everywhere)."""
        if len(strain_increment) == 4:
            d = self.elastic_matrix(True)
            ds = [sum(d[i][j] * strain_increment[j] for j in range(4)) for i in range(4)]
            return LawUpdate(tuple(s + x for s, x in zip(stress, ds)), tuple(state), 0, d)
        s = self.compliance()
        d = inverse(reduced(s))
        e = strain_increment
        dxx = d[0][0] * e[0] + d[0][1] * e[1] + d[0][2] * e[2]
        dyy = d[1][0] * e[0] + d[1][1] * e[1] + d[1][2] * e[2]
        dxy = d[2][0] * e[0] + d[2][1] * e[1] + d[2][2] * e[2]
        dzz = -(s[2][0] * dxx + s[2][1] * dyy + s[2][3] * dxy) / s[2][2]
        return LawUpdate((stress[0] + dxx, stress[1] + dyy, stress[2] + dzz, stress[3] + dxy),
                         tuple(state), 0, d)

    def elastic_key(self) -> tuple[float, ...]:
        """What its elastic stiffness depends on (solver._elastic_of)."""
        return (float(self.KIND),) + self.table_row()

    # ------------------------------------------------- the Poisson's ratios
    @property
    def nu21(self) -> float:
        return self.nu12 * self.e2 / self.e1

    @property
    def nu31(self) -> float:
        return self.nu13 * self.e3 / self.e1

    @property
    def nu32(self) -> float:
        return self.nu23 * self.e3 / self.e2


#: The elastic laws of the engine: no yield, one step per stage when all
#: the laws of a model are of them; never reduced (spec 009), no strength
#: factor (spec 005).
ELASTIC_LAWS = (Elastic, Anisotropic)


def elastic_key(law) -> tuple[float, ...]:
    """What the elastic stiffness of a law depends on (the key of the
    stiffness kept by solver._elastic_of): (E, nu) for every isotropic law,
    as before spec 022; its constants and angle for the anisotropic one."""
    own = getattr(law, "elastic_key", None)
    return own() if own is not None else (law.young, law.poisson)


def anisotropic_problems(law: Anisotropic) -> list[str]:
    """Why the constants are not an admissible material (D7): Eqs.
    (5.189)-(5.191), the first one that fails of each kind."""
    values = (law.e1, law.e2, law.e3, law.nu12, law.nu13, law.nu23, law.g12, law.angle)
    if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in values):
        return ["the anisotropic constants and the angle must be finite numbers"]
    out = []
    for name, v in (("E1", law.e1), ("E2", law.e2), ("E3", law.e3), ("G12", law.g12)):
        if v <= 0.0:
            out.append(f"the anisotropic material needs {name} > 0 (Jaeger, Cook and "
                       "Zimmerman 2007, Eq. 5.189)")
    if out:
        return out
    for pair, a, b in (("12", law.nu12, law.nu21), ("13", law.nu13, law.nu31),
                       ("23", law.nu23, law.nu32)):
        if a * b >= 1.0:
            out.append(f"nu{pair} nu{pair[::-1]} = {a * b:.6g} is not < 1: the strain energy "
                       "would not be positive (Jaeger, Cook and Zimmerman 2007, Eq. 5.190)")
    det = (1.0 - law.nu12 * law.nu21 - law.nu23 * law.nu32 - law.nu13 * law.nu31
           - 2.0 * law.nu21 * law.nu32 * law.nu13)
    if not out and det <= 0.0:
        out.append(f"1 - nu12 nu21 - nu23 nu32 - nu13 nu31 - 2 nu21 nu32 nu13 = {det:.6g} is "
                   "not > 0: the strain energy would not be positive (Jaeger, Cook and "
                   "Zimmerman 2007, Eq. 5.191)")
    return out


# ------------------------------------------------------------- the turn
def rotation(angle: float) -> list[list[float]]:
    """T of sigma_m = T sigma_g on (x, y, z, xy): the axes of the material
    at ``angle`` from the global ones, anticlockwise (Eq. 2.30 about z)."""
    c, s = math.cos(angle), math.sin(angle)
    return [[c * c, s * s, 0.0, 2.0 * c * s],
            [s * s, c * c, 0.0, -2.0 * c * s],
            [0.0, 0.0, 1.0, 0.0],
            [-c * s, c * s, 0.0, c * c - s * s]]


def _cos_sin(angle):
    if hasattr(angle, "ndim"):
        import numpy as np
        return np.cos(angle), np.sin(angle)
    return math.cos(angle), math.sin(angle)


def to_material(stress, angle):
    """The components (xx, yy, zz, xy) of a stress in the axes of the
    material at ``angle``: (11, 22, 33, 12). Works on floats and on NumPy
    arrays whose last axis is the tensor, with one angle or one per tensor
    (the results, D10)."""
    c, s = _cos_sin(angle)
    sx, sy, sz, txy = (stress[..., k] for k in range(4)) if hasattr(stress, "ndim") \
        else stress
    return _stack((c * c * sx + s * s * sy + 2.0 * c * s * txy,
                   s * s * sx + c * c * sy - 2.0 * c * s * txy,
                   sz,
                   -c * s * sx + c * s * sy + (c * c - s * s) * txy), stress)


def strain_to_material(strain, angle):
    """The components (xx, yy, zz, gamma_xy) of a strain with the
    engineering shear in the axes of the material: eps_m = T^-T eps_g, the
    tensor turn with gamma = 2 eps."""
    c, s = _cos_sin(angle)
    ex, ey, ez, gxy = (strain[..., k] for k in range(4)) if hasattr(strain, "ndim") \
        else strain
    return _stack((c * c * ex + s * s * ey + c * s * gxy,
                   s * s * ex + c * c * ey - c * s * gxy,
                   ez,
                   -2.0 * c * s * ex + 2.0 * c * s * ey + (c * c - s * s) * gxy), strain)


def _stack(parts, like):
    if hasattr(like, "ndim"):
        import numpy as np
        return np.stack(parts, axis=-1)
    return tuple(parts)


# ---------------------------------------------------------- linear algebra
def reduced(s: list[list[float]]) -> list[list[float]]:
    """b_ij = S_ij - S_iz S_zj / S_zz on (x, y, xy) of a 4 x 4 compliance
    on (x, y, z, xy): eps_z = 0 (D6)."""
    keep = (0, 1, 3)
    return [[s[i][j] - s[i][2] * s[2][j] / s[2][2] for j in keep] for i in keep]


def inverse(a: list[list[float]]) -> list[list[float]]:
    """The inverse of a small square matrix, by Gauss-Jordan elimination
    with partial pivoting (the laws of the reference do not use NumPy)."""
    n = len(a)
    m = [list(map(float, row)) + [1.0 if i == j else 0.0 for j in range(n)]
         for i, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        if m[piv][col] == 0.0:
            raise ValueError("the anisotropic compliance is singular")
        m[col], m[piv] = m[piv], m[col]
        p = m[col][col]
        m[col] = [v / p for v in m[col]]
        for r in range(n):
            if r != col and m[r][col] != 0.0:
                f = m[r][col]
                m[r] = [v - f * w for v, w in zip(m[r], m[col])]
    return [row[n:] for row in m]


def _matmul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))]
            for i in range(len(a))]


def _transpose(a):
    return [list(r) for r in zip(*a)]
