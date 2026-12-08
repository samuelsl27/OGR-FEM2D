# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The networks of parallel joints (spec 015, D10): a deterministic family of
straight joints inside a closed boundary.

The lines run at ``angle`` from the horizontal, d = (cos a, sin a), one
through ``origin`` and the others ``spacing`` apart along n = (-sin a,
cos a), as many as cross the boundary. Each line is cut by the boundary
(the polygon of its vertices; an arc by its chord): every stretch between
two crossings whose middle is inside is in the network. With a finite
``length`` the stretches of line k are pieces of that length every length +
bridge, from the projection of the origin shifted by k x shift x (length +
bridge); a piece cut by the boundary keeps what is inside, and one shorter
than 1e-9 of the size of the boundary is dropped.

Elementary analytic geometry (a line with a segment, a point in a polygon);
no source to cite; the tests check it with identities (the joints are on
their lines, apart by the spacing, inside the boundary, with the lengths
and bridges asked).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

from . import model as md

Point = tuple[float, float]


def _inside(p: Point, poly) -> bool:
    """Even-odd rule (the boundary of a closed polygon)."""
    x, y = p
    inside = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y):
            xc = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if xc > x:
                inside = not inside
    return inside


def segments(m: md.Model, x: md.JointNetwork) -> list[tuple[Point, Point]]:
    """The joints of network ``x`` as (start, end), in the order of their
    lines (n increasing) and along each line (d increasing)."""
    region = m.boundary(x.region)
    poly = [(float(v[0]), float(v[1])) for v in region.vertices]
    a = math.radians(x.angle)
    d = (math.cos(a), math.sin(a))
    n = (-d[1], d[0])
    ox, oy = x.origin
    size = max(math.dist(p, q) for p in poly for q in poly)
    tol = 1e-9 * size
    c = [(px - ox) * n[0] + (py - oy) * n[1] for px, py in poly]
    out = []
    for k in range(math.ceil(min(c) / x.spacing), math.floor(max(c) / x.spacing) + 1):
        base = (ox + k * x.spacing * n[0], oy + k * x.spacing * n[1])
        ts = []
        for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
            # base + t d = p1 + u (p2 - p1)
            ex, ey = x2 - x1, y2 - y1
            den = d[0] * ey - d[1] * ex
            if abs(den) <= 1e-14 * math.hypot(ex, ey):
                continue                                  # parallel
            rx, ry = x1 - base[0], y1 - base[1]
            t = (rx * ey - ry * ex) / den
            u = (rx * d[1] - ry * d[0]) / den
            if -1e-12 <= u <= 1.0 + 1e-12:
                ts.append(t)
        ts = sorted(ts)
        uniq = [t for i, t in enumerate(ts) if i == 0 or t - ts[i - 1] > tol]
        intervals = []
        for t0, t1 in zip(uniq, uniq[1:]):
            mid = 0.5 * (t0 + t1)
            if _inside((base[0] + mid * d[0], base[1] + mid * d[1]), poly):
                intervals.append((t0, t1))
        pieces = []
        if x.length is None:
            pieces = intervals
        else:
            period = x.length + x.bridge
            phase = (k * x.shift * period) % period
            for t0, t1 in intervals:
                j = math.floor((t0 - phase) / period) - 1
                while phase + j * period < t1:
                    s0 = phase + j * period
                    a0, a1 = max(s0, t0), min(s0 + x.length, t1)
                    if a1 - a0 > tol:
                        pieces.append((a0, a1))
                    j += 1
        for t0, t1 in pieces:
            out.append(((base[0] + t0 * d[0], base[1] + t0 * d[1]),
                        (base[0] + t1 * d[0], base[1] + t1 * d[1])))
    return out
