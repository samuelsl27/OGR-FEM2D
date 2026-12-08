# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Models with an infinite outer boundary for the tests of spec 016 (not a test
file: the runner only collects test_*.py).

* ``hole``: the quarter annulus of mesh_radial with a fan of six-node
  triangles in the hole (out in the stage), rollers on the two axes (the
  fan's nodes on them too), the outer arc fixed or infinite with the pole at
  the centre; a constant field.
* ``ground``: a block of six-node triangles under its own weight (K0), the
  top free, the sides and the bottom infinite (or the bottom fixed) with
  the pole at the middle of the top.

Units: MPa, m, MN/m3.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.mesh_radial import quarter_annulus
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.elastic import Elastic

import _blocks


def owner(elements, side) -> int:
    return next(e for e, el in enumerate(elements) if set(side) <= set(el))


def hole(b=2.0, n_radial=8, n_theta=8, infinite=True, field=(30.0, 30.0), a=1.0,
         E=10000.0, nu=0.2, six=True, growth=1.0, pole=(0.0, 0.0), stages=("out",)):
    """(mesh, EngineModel); ``field`` (sigma_xx, sigma_yy) compression
    positive; ``stages`` "in" (the hole full) or "out" (excavated)."""
    mesh = quarter_annulus(a, b, n_radial, n_theta, growth, 6 if six else 3)
    nodes, elements = list(mesh.nodes), list(mesh.elements)
    centre = len(nodes)
    nodes.append((0.0, 0.0))
    radial = []
    for k in range(0, len(mesh.hole), 2 if six else 1):
        x, y = nodes[mesh.hole[k]]
        radial.append(len(nodes))
        nodes.append((0.5 * x, 0.5 * y))
    if six:
        fan = [(centre, mesh.hole[2 * j], mesh.hole[2 * j + 2], radial[j], mesh.hole[2 * j + 1],
                radial[j + 1]) for j in range(n_theta)]
    else:
        # three-node: the fan of each side of the hole, with the radial nodes
        h = mesh.hole
        fan = []
        for j in range(len(h) - 1):
            fan += [(radial[j], h[j], h[j + 1]), (radial[j], h[j + 1], radial[j + 1])]
        fan += [(centre, radial[j], radial[j + 1]) for j in range(len(h) - 1)]
    n_ring = len(elements)
    elements += fan
    held: dict[int, list[bool]] = {}
    for q, (x, y) in enumerate(nodes):
        if abs(y) < 1e-12:
            held.setdefault(q, [False, False])[1] = True
        if abs(x) < 1e-12:
            held.setdefault(q, [False, False])[0] = True
    infinites = ()
    if infinite:
        out = mesh.outer
        sides = ([(out[2 * j], out[2 * j + 2], out[2 * j + 1]) for j in range(n_theta)] if six
                 else [(out[j], out[j + 1]) for j in range(len(out) - 1)])
        infinites = tuple(em.Infinite(s, owner(elements, s)) for s in sides)
    else:
        for q in mesh.outer:
            held[q] = [True, True]
    restraints = tuple(em.Restraint(q, *f) for q, f in sorted(held.items()))
    sx, sy = field
    n_points = em.POINTS_PER_ELEMENT[(6 if six else 3, em.PLANE_STRAIN)] * len(elements)
    st = tuple(em.Stage(active=(True,) * n_ring + (s == "in",) * len(fan), restraints=restraints,
                        steps=1, tolerance=1e-10, max_iterations=5, max_cuts=0, line_search=None,
                        regularized=None) for s in stages)
    eng = em.EngineModel(em.PLANE_STRAIN, tuple(nodes), tuple(elements),
                         (em.Material(Elastic(E, nu)),), (0,) * len(elements), st,
                         ((-sx, -sy, -nu * (sx + sy), 0.0),) * n_points,
                         infinites=infinites, infinite_pole=pole if infinite else None)
    return mesh, eng


def hole_ur(mesh, eng, outcome, a=1.0):
    """u_r toward the centre at the corner nodes of the wall."""
    out = []
    for q in mesh.hole:
        x, y = eng.nodes[q]
        out.append(-(outcome.displacement[2 * q] * x + outcome.displacement[2 * q + 1] * y) / a)
    return out


def ground(nx=4, ny=2, w=8.0, h=4.0, gamma=0.02, k0=0.5, E=100.0, nu=0.3, bottom="infinite",
           stages=(None,)):
    """(block, EngineModel): ``stages`` the elements out in each (None:
    none)."""
    b = _blocks.block(True, nx, ny, w, h)
    elements = list(b.elements)
    cols, rows = b.columns, b.rows
    at = b.at
    sides = []
    bottom_sides = [(at(i, 0), at(i + 2, 0), at(i + 1, 0)) for i in range(0, cols - 1, 2)]
    right = [(at(cols - 1, j), at(cols - 1, j + 2), at(cols - 1, j + 1)) for j in range(0, rows - 1, 2)]
    left = [(at(0, j + 2), at(0, j), at(0, j + 1)) for j in range(0, rows - 1, 2)]
    sides = right + left + (bottom_sides if bottom == "infinite" else [])
    infinites = tuple(em.Infinite(s, owner(elements, s)) for s in sides)
    restraints = (tuple(em.Restraint(q, True, True) for q in b.bottom())
                  if bottom == "fixed" else ())
    model = solver.Model(list(b.nodes), elements, [Elastic(E, nu)] * len(elements), frozenset())
    points = solver.integration_points(model)
    stresses = []
    for p in points:
        sv = -gamma * (h - p.xy[1])
        stresses.append((k0 * sv, sv, k0 * sv, 0.0))
    st = []
    for out in stages:
        out = set(out or ())
        st.append(em.Stage(active=tuple(e not in out for e in range(len(elements))),
                           restraints=restraints, steps=1, tolerance=1e-10, max_iterations=5,
                           max_cuts=0, line_search=None, regularized=None))
    eng = em.EngineModel(em.PLANE_STRAIN, tuple(b.nodes), tuple(elements),
                         (em.Material(Elastic(E, nu), unit_weight=gamma),), (0,) * len(elements),
                         tuple(st), tuple(stresses), infinites=infinites,
                         infinite_pole=(0.5 * w, h))
    return b, eng
