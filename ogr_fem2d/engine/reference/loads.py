# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
Consistent nodal forces of the loads (spec 002, RF-6 and T7).

Sources, Zienkiewicz, O. C. and Taylor, R. L. (2000). *The Finite Element
Method*, 5th ed., vol. 1:

* body forces, Eq. (2.13b), p. 24: int N^T b dV; in axisymmetry over the
  whole ring, 2 pi int N^T b r dr dz (Eq. 5.19, p. 119; spec 002, D2). The
  self weight is b = (0, -gamma), gravity along -y (docs/motor/entrada.md);
* tractions on a side, Eq. (2.15), p. 25: int N^T t dA over the loaded
  boundary, here a side of an element, per unit thickness in plane strain
  and over the ring in axisymmetry (2 pi r ds);
* a point force: not printed in the source. It is the virtual work of
  §2.2.4, Eq. (2.10), p. 24, applied to a force P at x_p: its work is
  u(x_p)^T P = a^T N(x_p)^T P, so the nodal forces are N_a(x_p) P (our
  derivation; spec 002, plan, "Formulación"). In axisymmetry P is the force
  of the whole ring of radius x_p (D2);
* the integral along a side: Gauss-Legendre with ten points, Table 9.1,
  p. 220, exact for polynomials of degree 19. On a straight side the
  integrand is a polynomial of degree 4 at most (N of degree 2, the linear
  traction, r in axisymmetry), and on a curved side of a six-node triangle
  loaded normally of degree 6 (the normal times ds is (dy, -dx), a
  polynomial): exact in both. A traction given in global components on a
  curved side needs |dx/ds|, which is not a polynomial: there the rule is
  an approximation. Measured against an adaptive integral of the arc
  (spec 002, T7): with five points the error reached 1.7e-6 on a side
  spanning 90 degrees of a circle, with ten 2.2e-11, and on a side of 22.5
  degrees or less it is rounding. Ten points, then: they cost nothing
  beside the rest of the analysis.

Sides (docs/motor/entrada.md): side k goes from corner k to corner
(k + 1) % 3 and, in the six-node triangle, through its mid-side node k + 3.
Along it, s goes from 0 at the first corner to 1 at the second; the shape
functions of the triangle restricted to the side (Z&T p. 182 with L_k =
1 - s, L_(k+1) = s and the third area coordinate zero) are 1 - s and s
for three nodes, and (1 - s)(1 - 2 s), 4 s (1 - s), s (2 s - 1) for six
(first corner, mid-side node, second corner). The traction varies linearly
in s from its value at the first corner to that at the second: linearly
along the side when the side is straight.

The water over a side (spec 041, D2): the hydrostatic pressure gamma_w
max(0, level(x) - y) of a free surface given by points, whose level is
linear between them. Where the surface crosses the side the integrand is not
a polynomial: the side is split there (the root of a polynomial of degree 2
in s at most), and each stretch is exact with the same rule.

Normal and tangential components: the corners of an element go
anticlockwise, so its interior is on the left of each side and the outward
normal is on the right. With (dx, dy) the derivative of the side's position
in s, the normal force per ds is t_n (dy, -dx) and the tangential one
t_t (dx, dy), both already multiplied by |dx/ds|. t_n > 0 pulls (tension
positive); a pressure is t_n < 0.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math

from . import triangle
from .quadrature import Rule

#: Table 9.1, n = 10: (abscissa on [-1, 1], weight), as printed (15
#: decimals), the five positive abscissae and their mirror images.
_HALF = ((0.973906528517172, 0.066671344308688),
         (0.865063366688985, 0.149451349150581),
         (0.679409568299024, 0.219086362515982),
         (0.433395394129247, 0.269266719309996),
         (0.148874338981631, 0.295524224714753))
GAUSS_LEGENDRE_10 = tuple((-a, w) for a, w in _HALF) + tuple((a, w) for a, w in reversed(_HALF))


#: the corners of each element, by its number of nodes (spec 021, D2)
CORNERS = {3: 3, 6: 3, 4: 4, 8: 4}


def side_nodes(nodes_per_element: int, side: int) -> tuple[int, ...]:
    """Local indices of the nodes of a side, from its first corner to its
    second (through the mid-side node with six or eight nodes): side k goes
    from corner k to corner (k + 1) % c, c = 3 or 4 corners, and its
    mid-side node is c + k."""
    c = CORNERS[nodes_per_element]
    first, second = side, (side + 1) % c
    if nodes_per_element in (3, 4):
        return first, second
    return first, side + c, second


def side_functions(n: int, s: float) -> tuple[list[float], list[float]]:
    """Shape functions along a side of n = 2 or 3 nodes and their s
    derivatives, nodes in the order of side_nodes()."""
    if n == 2:
        return [1.0 - s, s], [-1.0, 1.0]
    return ([(1.0 - s) * (1.0 - 2.0 * s), 4.0 * s * (1.0 - s), s * (2.0 * s - 1.0)],
            [4.0 * s - 3.0, 4.0 - 8.0 * s, 4.0 * s - 1.0])


#: two breaks of a side closer than this (in s) are one: rounding
SAME_BREAK = 1e-12


def _polynomial(values) -> tuple[float, float, float]:
    """(c0, c1, c2) of c0 + c1 s + c2 s^2, the side's interpolation of the
    values at its two or three nodes (side_functions)."""
    if len(values) == 2:
        return values[0], values[1] - values[0], 0.0
    a, m, b = values
    return a, 4.0 * m - 3.0 * a - b, 2.0 * a - 4.0 * m + 2.0 * b


def _roots(c0: float, c1: float, c2: float) -> list[float]:
    """The real roots of c0 + c1 s + c2 s^2 (none when it is constant)."""
    scale = max(abs(c0), abs(c1), abs(c2))
    if scale == 0.0:
        return []
    if abs(c2) <= 1e-14 * scale:
        return [] if abs(c1) <= 1e-14 * scale else [-c0 / c1]
    disc = c1 * c1 - 4.0 * c2 * c0
    if disc < 0.0:
        return []
    q = -0.5 * (c1 + math.copysign(math.sqrt(disc), c1))      # no cancellation
    return [q / c2] + ([c0 / q] if q else [])


def water_level(surface, x: float) -> float:
    """The level of the free surface ``surface`` ((x, level), ..., x rising)
    at ``x``: linear between its points, that of its end beyond them."""
    if x <= surface[0][0]:
        return surface[0][1]
    for (xa, ya), (xb, yb) in zip(surface, surface[1:]):
        if x <= xb:
            return ya + (yb - ya) * (x - xa) / (xb - xa)
    return surface[-1][1]


def water_breaks(xy, surface) -> list[float]:
    """Where along the side (s in (0, 1)) the hydrostatic pressure of a free
    surface is not one polynomial (spec 041, D2): where the surface crosses
    the side (the water ends) and where it bends over it. Between two of
    them, and the ends, the pressure is nought or gamma_w (level - y), with
    x(s) and y(s) of degree 2 at most: Gauss with ten points is exact."""
    px, py = _polynomial([p[0] for p in xy]), _polynomial([p[1] for p in xy])
    found = [r for xv, _level in surface for r in _roots(px[0] - xv, px[1], px[2])]
    pieces = [(surface[0][1], 0.0), (surface[-1][1], 0.0)]
    for (xa, ya), (xb, yb) in zip(surface, surface[1:]):
        slope = (yb - ya) / (xb - xa)
        pieces.append((ya - slope * xa, slope))
    for a, b in pieces:
        found += _roots(a + b * px[0] - py[0], b * px[1] - py[1], b * px[2] - py[2])
    return sorted(s for s in found if SAME_BREAK < s < 1.0 - SAME_BREAK)


def stretches(breaks) -> list[tuple[float, float]]:
    """The stretches (s0, s1) of a side between its ends and ``breaks``."""
    at = [0.0] + sorted(breaks) + [1.0]
    return [(a, b) for a, b in zip(at, at[1:]) if b - a > SAME_BREAK]


def water_pressure(water, x: float, y: float) -> float:
    """gamma_w max(0, level(x) - y) of ``water`` = (gamma_w, surface)."""
    return water[0] * max(0.0, water_level(water[1], x) - y)


def stretch_forces(xy, s0: float, s1: float, start, end, normal: bool = False,
                   axisymmetric: bool = False, water=None) -> list[tuple[float, float]]:
    """``edge_forces`` on the stretch (s0, s1) of the side only, the traction
    still that of the whole side from ``start`` to ``end``."""
    n = len(xy)
    f = [[0.0, 0.0] for _ in range(n)]
    for xi, w in GAUSS_LEGENDRE_10:
        # [-1, 1] -> [s0, s1]
        s, ws = s0 + 0.5 * (1.0 + xi) * (s1 - s0), 0.5 * w * (s1 - s0)
        shape, dshape = side_functions(n, s)
        x = sum(shape[a] * xy[a][0] for a in range(n))
        dx = sum(dshape[a] * xy[a][0] for a in range(n))
        dy = sum(dshape[a] * xy[a][1] for a in range(n))
        t1 = (1.0 - s) * start[0] + s * end[0]
        t2 = (1.0 - s) * start[1] + s * end[1]
        if normal:
            fx, fy = t1 * dy + t2 * dx, -t1 * dx + t2 * dy
        else:
            length = math.hypot(dx, dy)
            fx, fy = t1 * length, t2 * length
        if water is not None:
            # a pressure pushes: t_n = -p along the outward normal
            p = water_pressure(water, x, sum(shape[a] * xy[a][1] for a in range(n)))
            fx, fy = fx - p * dy, fy + p * dx
        factor = ws * (2.0 * math.pi * x if axisymmetric else 1.0)
        for a in range(n):
            f[a][0] += factor * shape[a] * fx
            f[a][1] += factor * shape[a] * fy
    return [(a, b) for a, b in f]


def edge_forces(xy: list[tuple[float, float]], start: tuple[float, float],
                end: tuple[float, float], normal: bool = False,
                axisymmetric: bool = False, water=None) -> list[tuple[float, float]]:
    """Nodal forces (fx, fy) of a traction on one side, int N^T t ds
    (Eq. 2.15), for the side's nodes ``xy`` in the order of side_nodes().
    ``start`` and ``end`` are the traction at the two corners, in (x, y) or,
    with ``normal``, as (normal, tangential). ``water`` (spec 041, D2), if
    given, is (gamma_w, the free surface as (x, level) points with x
    rising): the hydrostatic pressure gamma_w max(0, level - y) on the
    side, added to them and integrated stretch by stretch, exactly."""
    parts = [stretch_forces(xy, s0, s1, start, end, normal, axisymmetric, water)
             for s0, s1 in stretches(() if water is None else water_breaks(xy, water[1]))]
    if len(parts) == 1:
        return parts[0]
    return [(sum(p[a][0] for p in parts), sum(p[a][1] for p in parts)) for a in range(len(xy))]


def body_forces(shape, xy: list[tuple[float, float]], b: tuple[float, float],
                rule: Rule, axisymmetric: bool = False) -> list[tuple[float, float]]:
    """Nodal forces of a constant body force b per unit volume,
    int N^T b dV (Eq. 2.13b; Eq. 5.19 over the ring), by the element's own
    rule: the same as its stiffness and its initial-stress term."""
    f = [[0.0, 0.0] for _ in shape.NODES_L]
    for local, w in rule.points:
        det = triangle.jacobian(shape, xy, *local)[1]
        factor = triangle.weight(shape, xy, *local, w=w, det=det, axisymmetric=axisymmetric)
        for a, n in enumerate(shape.shape_functions(*local)):
            f[a][0] += factor * n * b[0]
            f[a][1] += factor * n * b[1]
    return [(a, c) for a, c in f]


def weight_force(weight: float, seismic: tuple[float, float] = (0.0, 0.0)
                 ) -> tuple[float, float]:
    """The body force of a unit weight with the pseudo-static coefficients
    (kh, kv) of the stage (spec 020, D5): gamma (kh, kv - 1), x to the right
    and y up; (0, -gamma) without them, bit for bit."""
    kh, kv = seismic
    return (kh * weight, (kv - 1.0) * weight)


def body_forces_at(shape, xy: list[tuple[float, float]], weights: list[float],
                   rule: Rule, axisymmetric: bool = False,
                   seismic: tuple[float, float] = (0.0, 0.0)) -> list[tuple[float, float]]:
    """Nodal forces of the self weight with a unit weight per point of the
    rule (spec 010, D5), along -y: the sum of ``body_forces``, point by
    point, with the weight of each point. With every weight the same, the
    same numbers as ``body_forces`` with b = (0, -weight), bit for bit. With
    ``seismic`` (spec 020, D5), each point's force is ``weight_force``."""
    f = [[0.0, 0.0] for _ in shape.NODES_L]
    for (local, w), weight in zip(rule.points, weights, strict=True):
        det = triangle.jacobian(shape, xy, *local)[1]
        factor = triangle.weight(shape, xy, *local, w=w, det=det, axisymmetric=axisymmetric)
        bx, by = weight_force(weight, seismic)
        for a, n in enumerate(shape.shape_functions(*local)):
            f[a][0] += factor * n * bx
            f[a][1] += factor * n * by
    return [(a, c) for a, c in f]


#: How far outside its element a point load may be found, in area
#: coordinates: rounding, not a tolerance on the user's position.
INSIDE = 1e-9


def local_coordinates(shape, xy: list[tuple[float, float]], x: float, y: float
                      ) -> tuple[float, ...]:
    """The local coordinates of the point (x, y) in the element, (L1, L2,
    L3) in a triangle and (xi, eta) in a quadrilateral (spec 021, D10): the
    isoparametric map inverted by Newton's method from the centroid of the
    triangle or the centre of the square (exact in one step for a
    straight-sided triangle, whose map is linear). ValueError if the point
    is not in the element."""
    xi, eta = shape.CENTRE
    for _ in range(50):
        l = shape.local_of(xi, eta)
        n = shape.shape_functions(*l)
        rx = x - sum(n[a] * xy[a][0] for a in range(len(n)))
        ry = y - sum(n[a] * xy[a][1] for a in range(len(n)))
        (j11, j12), (j21, j22) = triangle.jacobian(shape, xy, *l)[0]
        det = j11 * j22 - j12 * j21
        # [rx, ry] = [[dx/dxi, dx/deta], [dy/dxi, dy/deta]] [dxi, deta]
        dxi = (j22 * rx - j21 * ry) / det
        deta = (-j12 * rx + j11 * ry) / det
        xi, eta = xi + dxi, eta + deta
        if abs(dxi) + abs(deta) < 1e-15:
            break
    l = shape.local_of(xi, eta)
    if shape.outside(l) > INSIDE:
        name = "area coordinates" if len(l) == 3 else "local coordinates"
        raise ValueError(f"the point ({x:.6g}, {y:.6g}) is not in the element "
                         f"({name} {', '.join(f'{v:.3g}' for v in l)})")
    return l


def point_forces(shape, xy: list[tuple[float, float]], x: float, y: float,
                 fx: float, fy: float) -> list[tuple[float, float]]:
    """Nodal forces N_a(x, y) (fx, fy) of a force at (x, y) of the element
    (the virtual work of Eq. 2.10)."""
    return [(n * fx, n * fy) for n in shape.shape_functions(*local_coordinates(shape, xy, x, y))]
