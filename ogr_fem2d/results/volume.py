# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The volume loss of an excavation (spec 040, D33): the area of the settlement
trough at the ground surface, and the area the excavation loses, per metre
out of the plane.

With u the displacement of the stage (or since a reference stage), the
surface G_s run in x from left to right, and G_e the boundary of the
excavation, nu the normal there pointing out of the ground (into the hole):

    V_s = - int_Gs u_y dx           (the net settlement; and its trough, the
                                     part where u_y < 0)
    dA  =   oint_Ge u . nu ds       (positive when the hole closes)
    V_L = V_s / A_0                 (A_0, the area the excavation encloses
                                     undeformed)

**Identity**, from the divergence theorem, int_Omega div u dA = oint u . nu ds
over the boundary of the ground. With no movement normal to its base and
sides, only G_s and G_e are left, and on a horizontal surface u . nu ds =
u_y dx:

    dA - V_s = int_Omega div u dA

so V_s = dA in a ground that does not change its volume, and the difference
is otherwise the volume the ground gains. On a surface that is not
horizontal V_s, a settlement against x, leaves the term int u_x dy out.

The displacement along a side of an element is that of its shape functions
(linear, or quadratic with a node at its middle), and so is the side: the
integrals along it, of a polynomial of degree three at most, are exact with
the two points of Gauss.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .queries import signed_area

_G = 1.0 / math.sqrt(3.0)


@dataclass(frozen=True)
class VolumeLoss:
    stage_id: str
    boundary: str
    settlement: float        # V_s, m2 (m3 per metre)
    trough: float            # the part of it where the surface goes down
    lost: float              # dA, m2
    area: float              # A_0, m2
    largest: float           # the largest settlement of a node of the surface, m
    surface: tuple           # ((x, settlement), ...) of the nodes of the surface

    @property
    def ratio(self) -> float:
        """V_L = V_s / A_0."""
        return self.settlement / self.area


def _sides(elements: np.ndarray):
    """(element, its nodes of the side: start, end[, middle]), the corners in
    the order of the element."""
    n = elements.shape[1]
    corners = 3 if n in (3, 6) else 4
    for e, el in enumerate(elements):
        for k in range(corners):
            side = (int(el[k]), int(el[(k + 1) % corners]))
            yield e, side if n == corners else side + (int(el[corners + k]),)


def free_sides(mesh, active) -> list[tuple[int, ...]]:
    """The sides of the active elements with no active element on the other
    face, each with the ground on its left (the elements run anticlockwise).
    By place, not by node: the two faces of a joint are not free."""
    def key(side):
        return frozenset((round(float(mesh.nodes[n][0]), 9), round(float(mesh.nodes[n][1]), 9))
                         for n in side[:2])
    seen: dict = {}
    on = np.flatnonzero(active)
    for _e, side in _sides(mesh.elements[on]):
        seen.setdefault(key(side), []).append(side)
    return [s[0] for s in seen.values() if len(s) == 1]


def _shape(side, t: float):
    """(N, dN/dt) of a side at t in [-1, 1], its start, end[, middle]."""
    if len(side) == 2:
        return np.array([0.5 * (1 - t), 0.5 * (1 + t)]), np.array([-0.5, 0.5])
    return (np.array([0.5 * t * (t - 1), 0.5 * t * (t + 1), 1 - t * t]),
            np.array([t - 0.5, t + 0.5, -2 * t]))


def outward_flux(nodes, u, sides) -> float:
    """int u . nu ds over ``sides``, nu out of the ground: with the ground on
    the left of a side, nu ds = (dy, -dx)."""
    total = 0.0
    for side in sides:
        x, d = nodes[list(side)], u[list(side)]
        for t in (-_G, _G):
            n, dn = _shape(side, t)
            dx, dy = dn @ x
            ux, uy = n @ d
            total += ux * dy - uy * dx
    return float(total)


def settlement(nodes, u, sides) -> tuple[float, float]:
    """(V_s, the trough) over ``sides`` of the surface: - int u_y dx, and the
    same where u_y < 0 (its sign, at each point of Gauss)."""
    net = down = 0.0
    for side in sides:
        x, d = nodes[list(side)], u[list(side)]
        for t in (-_G, _G):
            n, dn = _shape(side, t)
            part = -float((n @ d)[1]) * abs(float((dn @ x)[0]))
            net += part
            down += max(part, 0.0)
    return net, down


def _on(polyline, closed: bool, arcs, p, tol: float) -> bool:
    """Whether ``p`` is on the polyline (or on the arc of its segment)."""
    n = len(polyline)
    for k in range(n if closed else n - 1):
        a, b = polyline[k], polyline[(k + 1) % n]
        o = arcs[k]
        if o is not None:
            r = math.dist(a, o)
            if abs(math.dist(p, o) - r) <= tol + r * 1e-3 \
                    and math.dist(p, a) <= math.dist(a, b) + tol \
                    and math.dist(p, b) <= math.dist(a, b) + tol:
                return True
            continue
        dx, dy = b[0] - a[0], b[1] - a[1]
        ll = dx * dx + dy * dy
        s = 0.0 if ll == 0.0 else min(1.0, max(0.0, ((p[0] - a[0]) * dx
                                                     + (p[1] - a[1]) * dy) / ll))
        if math.hypot(p[0] - a[0] - s * dx, p[1] - a[1] - s * dy) <= tol:
            return True
    return False


def surface_chain(external) -> list[tuple[float, float]]:
    """The ground surface of the external boundary: its vertices from the
    highest at its least x to the highest at its greatest x, along the side
    that goes above."""
    v = [tuple(map(float, p)) for p in external.vertices]
    if signed_area(external) > 0.0:
        v.reverse()                              # clockwise: the top goes from left to right
    x0, x1 = min(p[0] for p in v), max(p[0] for p in v)
    a = max((k for k, p in enumerate(v) if p[0] == x0), key=lambda k: v[k][1])
    out = [v[a]]
    for j in range(1, len(v)):
        p = v[(a + j) % len(v)]
        out.append(p)
        if p[0] == x1:
            break
    return out


def volume_loss(view, m, boundary: str) -> VolumeLoss:
    """The volume loss of the excavation ``boundary`` of the model ``m`` in
    the stage of ``view`` (a ``queries.View``, or a ``Difference`` with a
    reference stage). ValueError when it says nothing: not a closed
    boundary, still full, or with no surface above."""
    b = m.boundary(boundary)
    if b is None or not b.closed or b.kind == "external":
        raise ValueError(f"{boundary!r} is not a closed excavation boundary")
    external = next((x for x in m.boundaries if x.kind == "external"), None)
    if external is None:
        raise ValueError("the model has no external boundary")
    if m.analysis == "axisymmetric":
        raise ValueError("a volume loss is of plane strain")
    nodes = np.asarray(view.mesh.nodes, dtype=float)
    span = float(np.ptp(nodes, axis=0).max())
    tol = 1e-6 * span
    u = np.nan_to_num(view.displacement())
    free = free_sides(view.mesh, view.active)
    chain = surface_chain(external)
    straight = [None] * len(chain)
    arcs = [getattr(b.attr(k), "arc", None) for k in range(b.n_segments)]

    def of(line, closed, arc):
        return [s for s in free if all(_on(line, closed, arc, nodes[n], tol) for n in s)]
    hole = of(list(b.vertices), True, arcs)
    if not hole:
        raise ValueError(f"{boundary!r} is not excavated in this stage: no side of its "
                         "ground is free")
    top = of(chain, False, straight)
    if not top:
        raise ValueError("the ground surface has no free side in this stage")
    net, down = settlement(nodes, u, top)
    at = sorted({n for s in top for n in s}, key=lambda n: nodes[n][0])
    return VolumeLoss(view.info["id"], boundary, net, down, outward_flux(nodes, u, hole),
                      abs(signed_area(b)), max(0.0, max(-float(u[n][1]) for n in at)),
                      tuple((float(nodes[n][0]), -float(u[n][1])) for n in at))
