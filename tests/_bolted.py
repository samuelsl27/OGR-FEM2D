# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Blocks with bolts for the engine (spec 014), not a test file: the runner
only collects test_*.py.

* ``pull_out``: the block of VER-STR-12 and VER-STR-20, x from -0.2 to 0.2
  and y from 0 to 0.6, with a bolt with an interface from (0, 0.6) to
  (0, 0.1), no plate, pulled at its head; the top held, or the whole rock
  (``rigid``: the bar on a rigid medium of the closed solution). The grid
  lines are shifted off x = 0 (``shift``) so the bolt crosses the elements
  (with 0 the bolt runs along their sides);
* ``homogeneous``: a block whose boundary nodes take the displacement of a
  homogeneous strain, with a bolt of any kind across it.

The closed solutions are those of spec/completed/014-bulones/comprobaciones/
barra_interfaz.py. Units: MN and m.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import sys
from pathlib import Path

from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.mesh_structured import graded, rectangle
from ogr_fem2d.engine.reference.bolt import BoltSection
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.model import bolts as mb

_CHECKS = Path(__file__).resolve().parents[1] / "spec" / "completed" / "014-bulones" / "comprobaciones"
if str(_CHECKS) not in sys.path:
    sys.path.insert(0, str(_CHECKS))
import barra_interfaz  # noqa: E402

STR12 = barra_interfaz.STR12
STR20 = barra_interfaz.STR20


def section12(**changes) -> BoltSection:
    d = STR12
    values = dict(stiffness=d["EA"], capacity=1.3, residual=0.0, bond_stiffness=d["k"],
                  bond_strength=d["q_max"])
    values.update(changes)
    return BoltSection(**values)


def grid(nx: int, ny: int, shift: float = 0.013, width=0.4, height=0.6, growth: float = 1.0):
    """The grid lines of the block: x uniform, shifted off 0; y from the top
    down, each row ``growth`` times the one above (1: uniform)."""
    xs = [-0.5 * width + width * i / nx for i in range(nx + 1)]
    xs = [xs[0]] + [x + shift for x in xs[1:-1]] + [xs[-1]]
    ys = sorted(graded(height, 0.0, ny, growth))
    ys[0], ys[-1] = 0.0, height
    return xs, ys


def pull_out(pulls, section=None, nx=8, ny=24, nodes_per_element=6, rigid=True,
             rock=(7500.0, 0.25), shift=0.013, steps=10, plate=False, growth=1.0):
    """(mesh, EngineModel): one stage per pull (MN, totals, out of the rock)."""
    mesh = rectangle(*grid(nx, ny, shift, growth=growth), nodes_per_element, "alternate")
    section = section or section12()
    bolt, _n = mb.engine_bolt(mesh.nodes, mesh.elements, (0.0, 0.6), (0.0, 0.1), mb.INTERFACE,
                              0, 0, plate=plate)
    held = range(len(mesh.nodes)) if rigid else mesh.boundary["top"]
    restraints = tuple(em.Restraint(n, True, True) for n in held)
    n = len(mesh.elements)
    stages = tuple(em.Stage((True,) * n, restraints, steps=steps,
                            bolt_loads=(em.BoltLoad(0, 0 if not plate else 1, -f),) if f else ())
                   for f in pulls)
    return mesh, em.EngineModel("plane_strain", tuple(mesh.nodes), tuple(mesh.elements),
                                (em.Material(Elastic(*rock)),), (0,) * n, stages,
                                bolt_sections=(section,), bolts=(bolt,))


def homogeneous_imposed(mesh, exx=1e-3, eyy=-4e-4, gxy=6e-4):
    """The boundary nodes moved as u = (exx x + gxy y / 2, eyy y + gxy x / 2)."""
    out = []
    for n in sorted({n for side in mesh.boundary.values() for n in side}):
        x, y = mesh.nodes[n]
        out += [em.ImposedDisplacement(n, 0, exx * x + 0.5 * gxy * y),
                em.ImposedDisplacement(n, 1, eyy * y + 0.5 * gxy * x)]
    return tuple(out)


def homogeneous(kind, section, nodes_per_element=6, head=(0.0, 0.13), tail=(1.0, 0.91),
                strain=(1e-3, -4e-4, 6e-4), rock=(100.0, 0.3), stages=None):
    """(mesh, EngineModel): the unit block on an uneven grid, its boundary
    moved as a homogeneous strain, a bolt of ``kind`` from ``head`` to
    ``tail``."""
    mesh = rectangle([0.0, 0.3, 0.55, 1.0], [0.0, 0.4, 0.7, 1.0], nodes_per_element, "alternate")
    bolt, _n = mb.engine_bolt(mesh.nodes, mesh.elements, head, tail, kind, 0, 0)
    n = len(mesh.elements)
    stages = stages or (em.Stage((True,) * n, imposed=homogeneous_imposed(mesh, *strain)),)
    return mesh, em.EngineModel("plane_strain", tuple(mesh.nodes), tuple(mesh.elements),
                                (em.Material(Elastic(*rock)),), (0,) * n, stages,
                                bolt_sections=(section,), bolts=(bolt,))


def tunnel(kind, n_radial=24, n_theta=36, growth=1.12, b=50.0, nodes_per_element=6):
    """(mesh, EngineModel) of VER-STR-21 (case 029): the quarter annulus
    1 <= r <= b, rollers on the axes and the outer boundary fixed, the field
    10 MPa hydrostatic (compression) in the ring and nothing in the hole (its
    force is the stage's load, Zienkiewicz and Taylor 2000, Eq. 2.13b), E =
    250 MPa, nu = 0.3; 18 radial bolts of ``kind`` from r = 1 to 2 at 2.5 + 5 k
    degrees (72 round the tunnel), 25 mm, Eb = 116667 MPa, 1 m apart along
    the tunnel, elastic."""
    import math
    from ogr_fem2d.engine.mesh_radial import quarter_annulus
    mesh = quarter_annulus(1.0, b, n_radial, n_theta, growth, nodes_per_element)
    restraints = {}
    for k in mesh.x_axis:
        restraints.setdefault(k, [False, False])[1] = True
    for k in mesh.y_axis:
        restraints.setdefault(k, [False, False])[0] = True
    for k in mesh.outer:
        restraints[k] = [True, True]
    rs = tuple(em.Restraint(k, *f) for k, f in sorted(restraints.items()))
    ab = math.pi * 0.025 ** 2 / 4.0
    section = BoltSection(116667.0 * ab)
    locator = mb.Locator(mesh.nodes, mesh.elements)
    bolts, first = [], 0
    for k in range(18):
        t = math.radians(2.5 + 5.0 * k)
        c, s = math.cos(t), math.sin(t)
        bolt, used = mb.engine_bolt(mesh.nodes, mesh.elements, (c, s), (2.0 * c, 2.0 * s), kind,
                                    0, first, locator=locator)
        bolts.append(bolt)
        first += used
    n = len(mesh.elements)
    per = 3 if nodes_per_element == 6 else 1
    stage = em.Stage((True,) * n, rs, steps=1, tolerance=1e-9, max_iterations=5)
    return mesh, em.EngineModel(em.PLANE_STRAIN, tuple(mesh.nodes), tuple(mesh.elements),
                                (em.Material(Elastic(250.0, 0.3)),), (0,) * n, (stage,),
                                ((-10.0, -10.0, -10.0, 0.0),) * (per * n),
                                bolt_sections=(section,), bolts=tuple(bolts))
