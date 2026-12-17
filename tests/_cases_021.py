# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The cases of spec 021 (not a test file: the runner only collects
test_*.py).

**Case 057** (validacion/casos/057-kirsch-malla-mapeada-q8): Kirsch's hole
through the program. The model: the square |x|, |y| <= 100 m with a hole of
radius 1 m, no symmetry, E = 10 000 MPa, nu = 0.2 (kPa in the model), the
hydrostatic 30 MPa of compression as a constant field, the outer square
fixed (the default restraint), one stage with the hole excavated. In blocks
of four sides for the mapped mesh (D8): the hole, a core square |x|, |y| <=
0.5 and four blocks to the circle; the rock, three rings of four blocks, to
the square of 2 m, to that of 10 m and to the outer one; the diagonals y =
+-x, open material boundaries through the corners of the squares and the
vertices of the circle at 45 degrees, part the blocks. ``n`` divisions on
every side across the diagonals (each quarter of the circle and of every
square, each side of the core) and ``m`` on every piece of a diagonal.

The comparisons (its esperado.json): sigma_theta at the Gauss points of the
elements with a side on the hole, each against Kirsch at its radius,
p0 (1 + a^2 / r^2) (compression positive); u_r at every node of the hole,
p0 a / (2 G) inward. Signs: the engine is tension-positive with u
outward; converted here.

**Case 058**: the quarter annulus of case 002 with Q4 and Q8 (the study is
spec/completed/021-cuadrilateros-y-malla-mapeada/comprobaciones/estudio_058.py).
"""
from __future__ import annotations

import math

from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.reference import solver, triangle
from ogr_fem2d.engine.reference.quadrature import GAUSS_2X2
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import model as md
from ogr_fem2d.model import translate

A, L = 1.0, 100.0
E, NU, P0 = 1.0e7, 0.2, 30000.0                          # kPa
G = E / (2.0 * (1.0 + NU))
UR = P0 * A / (2.0 * G)                                  # 0.0036 m
C45 = math.cos(math.pi / 4.0)
SQUARES = (0.5, 2.0, 10.0, L)                            # the core, two inner, the outer


def _square(h):
    return ((-h, -h), (h, -h), (h, h), (-h, h))


def kirsch_blocks(n: int, m: int, npe: int = 8) -> md.Model:
    """The model of case 057 with n and m divisions (see the module)."""
    c = A * C45
    circle = ((c, c), (-c, c), (-c, -c), (c, -c))
    boundaries = [
        md.Boundary("ext", md.EXTERNAL, _square(L), True,
                    tuple(md.SegmentAttr(k, None, n) for k in range(4)), name="Exterior"),
        md.Boundary("hole", md.EXCAVATION, circle, True,
                    tuple(md.SegmentAttr(k, (0.0, 0.0), n) for k in range(4)), name="Hueco"),
    ]
    for h in SQUARES[:3]:
        boundaries.append(md.Boundary(f"sq{h:g}", md.MATERIAL, _square(h), True,
                                      tuple(md.SegmentAttr(k, None, n) for k in range(4)),
                                      name=f"Cuadrado {h:g}"))
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        pts = ((0.5 * sx, 0.5 * sy), (c * sx, c * sy), (2.0 * sx, 2.0 * sy),
               (10.0 * sx, 10.0 * sy), (L * sx, L * sy))
        boundaries.append(md.Boundary(f"d{k}", md.MATERIAL, pts, False,
                                      tuple(md.SegmentAttr(j, None, m) for j in range(4)),
                                      name=f"Diagonal {k}"))
    seeds = [((0.0, 0.0), True)]
    for r_in, r_out, hole in ((0.5, A, True), (A, 2.0, False), (2.0, 10.0, False),
                              (10.0, L, False)):
        r = 0.5 * (r_in + r_out)
        for x, y in ((r, 0.0), (0.0, r), (-r, 0.0), (0.0, -r)):
            seeds.append(((x, y), hole))
    return md.Model(
        boundaries=tuple(boundaries),
        materials=(md.Material("rock", "Roca", E, NU),),
        stages=(md.Stage("1", "Excavación"),),
        assignments=tuple(md.Assignment(p, "rock", (hole,)) for p, hole in seeds),
        field=md.ConstantField(P0, P0, P0, 0.0),
        mesh_settings=g.MeshSettings(kind=g.MAPPED, nodes_per_element=npe, size=None))


def solve_057(n: int, m: int, npe: int = 8):
    """The meshed model, the engine model and the outcome of its stage."""
    model = translate.mesh(kirsch_blocks(n, m, npe))
    engine = translate.to_engine(model)
    out = analysis.run(engine)[-1]
    return model, engine, out


def errors_057(model, engine, out) -> tuple[float, float]:
    """The worst relative errors of sigma_theta (Gauss points of the
    elements with a side on the hole) and of u_r (nodes of the hole)."""
    nodes = engine.nodes
    on_hole = {k for k, (x, y) in enumerate(nodes) if abs(math.hypot(x, y) - A) < 1e-9}
    shape = solver.SHAPES[engine.nodes_per_element]
    per = len(GAUSS_2X2)
    worst_s = 0.0
    for e, element in enumerate(engine.elements):
        if out.stresses[e * per] is None:
            continue
        if sum(1 for k in element if k in on_hole) < 2:
            continue
        xy = triangle.point_coordinates(shape, [nodes[k] for k in element], GAUSS_2X2)
        for g_, (x, y) in enumerate(xy):
            s = out.stresses[e * per + g_]
            r = math.hypot(x, y)
            cs, sn = x / r, y / r
            s_t = -(s[0] * sn * sn + s[1] * cs * cs - 2.0 * s[3] * sn * cs)
            want = P0 * (1.0 + A * A / (r * r))
            worst_s = max(worst_s, abs(s_t / want - 1.0), key=abs)
    worst_u = 0.0
    for k in on_hole:
        x, y = nodes[k]
        ur = -(out.displacement[2 * k] * x + out.displacement[2 * k + 1] * y) / A
        worst_u = max(worst_u, abs(ur / UR - 1.0))
    return worst_s, worst_u
