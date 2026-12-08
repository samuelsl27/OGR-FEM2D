# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The infinite elements of the outer boundary (spec 016, D1-D3): from a side
of the boundary to infinity along the lines from the POLE, elastic. The
formulation, with its sources and the convention, is in
docs/motor/infinitos.md; this module is the reference, plain Python written
to be read, and every variant of the engine uses it (D17).

Source: Zienkiewicz, O. C. and Taylor, R. L. (2000). *The Finite Element
Method*, 5th ed., vol. 1, §9.13, pp. 229-235, read on the page:

* the decay sought, C1/r + C2/r^2 + ... from the pole C (Eq. 9.50);
* the map of a line C-P-Q (Eqs. 9.51a, 9.51b, 9.56): x = -xi/(1 - xi) x_C
  + (1 + xi/(1 - xi)) x_Q, with xi = -1 at P, the point midway between C and
  Q, xi = 0 at Q and xi = 1 at infinity; r from C (9.53) and xi = 1 - (x_Q -
  x_C)/r (9.55): a field LINEAR in xi is the 1/r term;
* the element in two dimensions, the product of that map with the
  'standard' functions of eta along the side, linear (Fig. 9.18, Eq. 9.57)
  or quadratic (Fig. 9.19). Eq. (9.57) as printed misses the "+" of its
  first bracket and the coefficient of x_Q1 is (1 + xi/(1 - xi)): (9.56)
  rules;
* "only the transformation jacobian matrix differs from standard forms"
  (p. 232); the pole "can be fixed arbitrarily for each radial line"
  (p. 232); in plane elasticity a load that is not self-equilibrated gives
  displacements that are infinite everywhere (p. 233: spec 016, D3).

The element (D1). The side's nodes P_a (two, or three with the middle one at
eta = 0; corners first, the domain on the LEFT of the first to the second)
and the pole C. With x_Q = 2 x_P - x_C, (9.56) is

    x(xi, eta) = C + 2 (P(eta) - C) / (1 - xi),  P(eta) = sum N_a(eta) P_a,

and the displacement u = sum M_a u_a with M_a = N_a(eta) (1 - xi) / 2: u_a
at the node, nought at infinity, 1/r along every line from C. The stiffness
of any isoparametric element with that jacobian, K = int B^T D B det J dxi
deta, D of plane strain with the E and the nu of the triangle the side is
of. With a straight side, (P - C) x P' is constant and the integrand a
polynomial, of degree 1 in xi and 2 (two nodes) or 4 (three) in eta: Gauss
with 2 x 3 points is exact (the test compares an adaptive quadrature).
det J = 4 [(P - C) x P'] / (1 - xi)^3 is positive when the pole is on the
left of the side, the domain's side (it "sees the pole from inside"); a
side with det J <= 0 anywhere is an error.

The group (D3). Linear: its state is the vector of its internal forces at
the start of the step, f = f0 + K du; f0 is what the outer boundary held in
the initial state (the analysis gives it, docs/motor/infinitos.md).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

#: Gauss-Legendre on [-1, 1]
_G2 = ((-1.0 / math.sqrt(3.0), 1.0), (1.0 / math.sqrt(3.0), 1.0))
_R35 = math.sqrt(0.6)
_G3 = ((-_R35, 5.0 / 9.0), (0.0, 8.0 / 9.0), (_R35, 5.0 / 9.0))
#: the default rule: 2 points in xi, 3 in eta (exact with a straight side)
RULE = (_G2, _G3)

Point = tuple[float, float]


def side_functions(n: int, eta: float) -> tuple[tuple[float, ...], tuple[float, ...]]:
    """The functions of the side and their derivatives in eta: linear with
    two nodes; quadratic with three (corners at eta = -1 and 1, the middle
    one at 0), in the order corners then middle."""
    if n == 2:
        return (0.5 * (1.0 - eta), 0.5 * (1.0 + eta)), (-0.5, 0.5)
    if n == 3:
        return ((0.5 * eta * (eta - 1.0), 0.5 * eta * (eta + 1.0), 1.0 - eta * eta),
                (eta - 0.5, eta + 0.5, -2.0 * eta))
    raise ValueError("a side has two or three nodes")


def plane_strain(E: float, nu: float) -> tuple[tuple[float, ...], ...]:
    c = E / ((1.0 + nu) * (1.0 - 2.0 * nu))
    return ((c * (1.0 - nu), c * nu, 0.0), (c * nu, c * (1.0 - nu), 0.0),
            (0.0, 0.0, c * (1.0 - 2.0 * nu) / 2.0))


def jacobian(nodes: tuple[Point, ...], pole: Point, xi: float, eta: float):
    """(x, J, det J) at (xi, eta): J = [[dx/dxi, dy/dxi], [dx/deta, dy/deta]]."""
    N, dN = side_functions(len(nodes), eta)
    px = sum(a * p[0] for a, p in zip(N, nodes))
    py = sum(a * p[1] for a, p in zip(N, nodes))
    dpx = sum(a * p[0] for a, p in zip(dN, nodes))
    dpy = sum(a * p[1] for a, p in zip(dN, nodes))
    t = 1.0 - xi
    rx, ry = px - pole[0], py - pole[1]
    j = ((2.0 * rx / t ** 2, 2.0 * ry / t ** 2), (2.0 * dpx / t, 2.0 * dpy / t))
    det = j[0][0] * j[1][1] - j[0][1] * j[1][0]
    x = (pole[0] + 2.0 * rx / t, pole[1] + 2.0 * ry / t)
    return x, j, det


def derivatives(nodes: tuple[Point, ...], pole: Point, xi: float, eta: float):
    """(dM_a/dx, dM_a/dy) of every node a, and det J, at (xi, eta)."""
    N, dN = side_functions(len(nodes), eta)
    _x, j, det = jacobian(nodes, pole, xi, eta)
    out = []
    for a, da in zip(N, dN):
        dxi, deta = -0.5 * a, 0.5 * (1.0 - xi) * da
        # [d/dx, d/dy] = J^-1 [d/dxi, d/deta]
        out.append(((j[1][1] * dxi - j[0][1] * deta) / det,
                    (-j[1][0] * dxi + j[0][0] * deta) / det))
    return out, det


def side_problems(nodes: tuple[Point, ...], pole: Point) -> list[str]:
    """Why a side cannot carry an infinite element from ``pole``: det J must
    be positive all along it (the pole on the domain's side, the left)."""
    for eta in (-1.0, -0.5, 0.0, 0.5, 1.0):
        _x, _j, det = jacobian(nodes, pole, -1.0, eta)
        if not det > 0.0:
            return ["the pole is not on the inner side of it: the lines from the pole do not "
                    "leave the domain through it (spec 016, D2)"]
    return []


def stiffness(nodes: tuple[Point, ...], pole: Point, E: float, nu: float,
              rule=RULE) -> list[list[float]]:
    """K, 2n x 2n, on (u_x, u_y) of every node in the order of ``nodes``."""
    problems = side_problems(nodes, pole)
    if problems:
        raise ValueError(problems[0])
    D = plane_strain(E, nu)
    m = 2 * len(nodes)
    K = [[0.0] * m for _ in range(m)]
    for xi, wx in rule[0]:
        for eta, we in rule[1]:
            d, det = derivatives(nodes, pole, xi, eta)
            # B: rows eps_x, eps_y, gamma_xy
            B = [[0.0] * m for _ in range(3)]
            for a, (dx, dy) in enumerate(d):
                B[0][2 * a] = dx
                B[1][2 * a + 1] = dy
                B[2][2 * a] = dy
                B[2][2 * a + 1] = dx
            DB = [[sum(D[r][k] * B[k][c] for k in range(3)) for c in range(m)] for r in range(3)]
            w = wx * we * det
            for i in range(m):
                for k in range(m):
                    K[i][k] += w * sum(B[r][i] * DB[r][k] for r in range(3))
    return K


@dataclass(frozen=True)
class SystemInfinite:
    """An infinite element in the system of a stage: the dofs (x, y) of the
    nodes of its side and their coordinates (corners, then the middle one;
    the domain on the left of the first corner to the second), the pole,
    and the E and nu of its triangle."""
    dofs: tuple[tuple[int, int], ...]
    nodes: tuple[Point, ...]
    pole: Point
    E: float
    nu: float


@dataclass(frozen=True)
class InfinitesUpdate:
    """Their internal forces in the system, the values of their stiffness
    in the order of ``Infinites.pattern`` and their states (the forces of
    each on its dofs). Elastic: never plastic, nothing to mark."""
    forces: list[float]
    values: list[float]
    states: list[tuple[float, ...]]
    plastic: bool = False
    reached: tuple = ()


class Infinites:
    """The infinite elements of a stage's system (spec 016, D17): the
    reference's routines for every variant, the shape of joint.Joints."""

    def __init__(self, elements: tuple[SystemInfinite, ...], n_dofs: int):
        self.elements = elements
        self.n_dofs = n_dofs
        self.dofs = [[d for pair in e.dofs for d in pair] for e in elements]
        self.K = [stiffness(e.nodes, e.pole, e.E, e.nu) for e in elements]

    def zero_states(self) -> list[tuple[float, ...]]:
        return [(0.0,) * len(d) for d in self.dofs]

    def pattern(self) -> tuple[list[int], list[int]]:
        rows, cols = [], []
        for dofs in self.dofs:
            for i in dofs:
                for j in dofs:
                    rows.append(i)
                    cols.append(j)
        return rows, cols

    def update(self, states, du) -> InfinitesUpdate:
        f = [0.0] * self.n_dofs
        values: list[float] = []
        out = []
        for dofs, K, s0 in zip(self.dofs, self.K, states):
            de = [du[d] for d in dofs]
            fe = tuple(s0[i] + sum(K[i][k] * de[k] for k in range(len(dofs)))
                       for i in range(len(dofs)))
            for d, v in zip(dofs, fe):
                f[d] += v
            values.extend(K[i][k] for i in range(len(dofs)) for k in range(len(dofs)))
            out.append(fe)
        return InfinitesUpdate(f, values, out)

    def internal_forces(self, states) -> list[float]:
        return self.update(states, [0.0] * self.n_dofs).forces

    def elastic_values(self) -> list[float]:
        return [K[i][k] for dofs, K in zip(self.dofs, self.K)
                for i in range(len(dofs)) for k in range(len(dofs))]
