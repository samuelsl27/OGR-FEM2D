# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The topology of an element, whatever its kind (spec 021, part B), in one
place: what the mesher, the model, the results and the window ask of an
element without computing anything with its shape functions.

The kinds (engine/model.py, ``ELEMENT_KINDS``) and their node order
(Zienkiewicz and Taylor 2000, Fig. 8.15(b) for the triangles, Fig. 8.10 for
the quadrilaterals): the c corners anticlockwise (c = 3 or 4), then, in the
quadratic elements (six and eight nodes), the mid-side node of side k at
c + k. Side k goes from corner k to corner (k + 1) % c.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from collections.abc import Sequence

#: corners by number of nodes
CORNERS = {3: 3, 6: 3, 4: 4, 8: 4}
QUADRATIC = (6, 8)
QUADRILATERALS = (4, 8)


def corners(n: int) -> int:
    """How many corners an element of n nodes has (3 or 4)."""
    return CORNERS[n]


def sides(element: Sequence[int]) -> list[tuple[int, int, int | None]]:
    """(first corner, second corner, mid-side node or None) of every side,
    side k from corner k to corner k + 1."""
    n = len(element)
    c = CORNERS[n]
    quadratic = n in QUADRATIC
    return [(element[k], element[(k + 1) % c], element[c + k] if quadratic else None)
            for k in range(c)]


def ring(element: Sequence[int]) -> list[int]:
    """The nodes around the element in order: each corner and, in a
    quadratic element, the mid-side node after it (a polygon to draw)."""
    out: list[int] = []
    for a, _b, mid in sides(element):
        out.append(a)
        if mid is not None:
            out.append(mid)
    return out


def centroid(nodes: Sequence[tuple[float, float]], element: Sequence[int]
             ) -> tuple[float, float]:
    """The mean of the corners (the centroid of a triangle; the point a
    zone of the model is decided by, spec 020 and spec 010)."""
    c = CORNERS[len(element)]
    xs = [nodes[k] for k in element[:c]]
    return (sum(p[0] for p in xs) / c, sum(p[1] for p in xs) / c)
