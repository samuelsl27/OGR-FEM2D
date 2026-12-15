# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The XFEM joints on their way to the engine (spec 031, D2, D5, D11): the
geometry of mesh/xfem.py turned into what the engine receives, the points of
the cut elements with their rule and the stretches with their law.

The points of a part (D5): every triangle of the part, (P1, P2, P3) in the
element's (xi, eta), takes the element's own rule mapped onto it: the point
of area coordinates (l1, l2, l3) of the rule is at l1 P1 + l2 P2 + l3 P3, and
its weight is the rule's times A_s / (1/2), A_s the triangle's area in (xi,
eta): one point (the centre) with three-node triangles, the three of the
quadratic rule with six (Wells 2001, Sec. 5.4.3; Zienkiewicz and Taylor
2000, Table 9.2). The weights of an element add up to 1, as its rule's.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from dataclasses import dataclass

from ..engine import model as em
from ..engine.reference.quadrature import LINEAR, QUADRATIC
from ..mesh import xfem as xf


def _local(xi: float, eta: float) -> tuple[float, float, float]:
    return (1.0 - xi - eta, xi, eta)


def cut_points(part: xf.CutPart, nodes_per_element: int) -> list[em.CutPoint]:
    """The points of a part, its element's rule on each of its triangles."""
    rule = LINEAR if nodes_per_element == 3 else QUADRATIC
    out = []
    for (x1, y1), (x2, y2), (x3, y3) in part.triangles:
        area = 0.5 * abs((x2 - x1) * (y3 - y1) - (x3 - x1) * (y2 - y1))
        for (l1, l2, l3), w in rule.points:
            xi = l1 * x1 + l2 * x2 + l3 * x3
            eta = l1 * y1 + l2 * y2 + l3 * y3
            out.append(em.CutPoint(tuple(part.nodes), _local(xi, eta), w * area / 0.5))
    return out


@dataclass(frozen=True)
class EngineXfem:
    """What the engine receives of the XFEM joints: the nodes and elements
    with the copies, the cut elements, the stretches, the copies each joint
    separates, and how many joints."""
    nodes: tuple
    elements: tuple
    cut_elements: tuple
    segments: tuple
    separated: tuple
    n_joints: int


def to_engine(en: xf.Enrichment, nodes_per_element: int, laws, slips) -> EngineXfem:
    """``en`` for the engine; ``laws`` and ``slips``, per XFEM joint, the index
    of its law in the engine's joint laws and its stage of "slips from"."""
    cut = []
    for c in en.cut:
        points = [q for part in c.parts for q in cut_points(part, nodes_per_element)]
        # the weights add up to 1 to rounding: make it exact
        total = sum(q.weight for q in points)
        points = [em.CutPoint(q.nodes, q.local, q.weight / total) for q in points]
        cut.append(em.CutElement(c.element, tuple(points),
                                 tuple((p.nodes, p.triangles) for p in c.parts)))
    segments = tuple(
        em.XfemSegment(s.joint, s.minus_element, tuple(s.minus), s.plus_element, tuple(s.plus),
                       tuple(s.start), tuple(s.end),
                       tuple(_local(*p) for p in s.minus_local),
                       tuple(_local(*p) for p in s.plus_local),
                       laws[s.joint], slips[s.joint])
        for s in en.segments)
    return EngineXfem(tuple(en.nodes), tuple(en.elements), tuple(cut), segments,
                      tuple(en.separated), len(en.drawn))
