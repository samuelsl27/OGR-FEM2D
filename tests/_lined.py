# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The lined circular tunnel of spec 013 (case 025, VER-STR-07) built for the
engine, and the beams alone of case 026 (not a test file: the runner only
collects test_*.py).

The tunnel: the quarter annulus a <= r <= b of mesh_radial with T6, a fan
of T6 in the hole from the centre to the nodes of the wall (out from the
first stage: its force is the excavation, spec 012), rollers on the two
axes, the outer boundary fixed, a constant field; the liner on r = a, from
theta = 0 to 90 degrees (anticlockwise: its right face, -n, is the outer
one), its rotation held at both ends (the symmetry). Euler-Bernoulli: two
beams per side of the wall; Timoshenko: one of three nodes per side.

Units of the case: MPa and m (forces in MN per metre).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.mesh_radial import quarter_annulus
from ogr_fem2d.engine.reference import beam as bm
from ogr_fem2d.engine.reference.elastic import Elastic


def liner_section(e=20000.0, nu=0.2, t=0.5, formulation=bm.EULER_BERNOULLI, **component):
    return bm.Section((bm.Component(e, nu, thickness=t, **component),), formulation)


def tunnel(a=2.5, b=250.0, n_radial=8, n_theta=8, growth=1.3, ground=(6000.0, 0.2),
           field=(30.0, 15.0, 15.0), section=None, stages=(dict(liner=True),),
           steps=1, tolerance=1e-8, max_iterations=5):
    """(mesh, EngineModel). ``field`` is (sigma_xx, sigma_yy, sigma_zz)
    compression positive; ``stages`` one dict per stage: ``liner`` whether
    it is installed, ``held`` the fraction of the hole's force held (0:
    none), ``removed`` the hole back in (False: out)."""
    section = section or liner_section()
    mesh = quarter_annulus(a, b, n_radial, n_theta, growth)
    nodes = list(mesh.nodes)
    centre = len(nodes)
    nodes.append((0.0, 0.0))
    radial = []
    for k in range(0, len(mesh.hole), 2):
        x, y = nodes[mesh.hole[k]]
        radial.append(len(nodes))
        nodes.append((0.5 * x, 0.5 * y))
    fan = [(centre, mesh.hole[2 * j], mesh.hole[2 * j + 2], radial[j], mesh.hole[2 * j + 1],
            radial[j + 1]) for j in range(n_theta)]
    elements = list(mesh.elements) + fan
    n_ring, n = len(mesh.elements), len(mesh.elements) + len(fan)
    restraints = {}
    for k in mesh.x_axis:
        restraints.setdefault(k, [False, False])[1] = True
    for k in mesh.y_axis:
        restraints.setdefault(k, [False, False])[0] = True
    for k in mesh.outer:
        restraints[k] = [True, True]
    # the fan's centre and its radial mid-points: held, they hold nothing once it is out
    rs = tuple(em.Restraint(k, *f) for k, f in sorted(restraints.items()))
    hole = list(mesh.hole)
    if section.formulation == bm.EULER_BERNOULLI:
        beams = tuple(em.Beam((hole[k], hole[k + 1]), (k, k + 1), 0)
                      for k in range(len(hole) - 1))
    else:
        beams = tuple(em.Beam((hole[2 * j], hole[2 * j + 1], hole[2 * j + 2]),
                              (2 * j, 2 * j + 1, 2 * j + 2), 0) for j in range(n_theta))
    last = len(hole) - 1
    out = []
    for s in stages:
        held = s.get("held", 0.0)
        out.append(em.Stage(
            active=(True,) * n_ring + (bool(s.get("removed", False)),) * len(fan),
            restraints=rs, beams_active=(bool(s.get("liner", False)),) * len(beams),
            rotation_restraints=(0, last), held=None if not held else
            (0.0,) * n_ring + (held,) * len(fan), steps=steps, tolerance=tolerance,
            max_iterations=max_iterations, max_cuts=0, line_search=None, regularized=None))
    sx, sy, sz = field
    eng = em.EngineModel(em.PLANE_STRAIN, tuple(nodes), tuple(elements),
                         (em.Material(Elastic(*ground)),), (0,) * n, tuple(out),
                         ((-sx, -sy, -sz, 0.0),) * (3 * n), (section,), beams)
    return mesh, eng


def node_angle(eng, node) -> float:
    x, y = eng.nodes[node]
    return math.degrees(math.atan2(y, x))


def liner_values(eng, outcome):
    """[(theta, N, M)] at every node of the liner, from the ends of its
    beams (the two beams at a node average its value; they differ by the
    discretisation only)."""
    at: dict[int, list] = {}
    for b, f in zip(eng.beams, outcome.beam_forces):
        if f is None:
            continue
        n1, v1, m1, n2, v2, m2 = f.ends
        at.setdefault(b.nodes[0], []).append((n1, m1))
        at.setdefault(b.nodes[-1], []).append((n2, m2))
    out = []
    for node, vals in at.items():
        out.append((node_angle(eng, node), sum(v[0] for v in vals) / len(vals),
                    sum(v[1] for v in vals) / len(vals)))
    return sorted(out)


# --------------------------------------------------- the beams of case 026
def straight_beam(n_elements, formulation, supports, hinge=None, length=10.0, w=10.0,
                  section=None, steps=1):
    """A beam along +x from 0 to ``length`` with ``n_elements`` elements (of
    three nodes for Timoshenko), the load w down per unit length, and its
    supports: {x: (restrain x, restrain y, restrain the rotation)}; a hinge
    at x splits the rotation there."""
    section = section or bm.Section((bm.Component(200000.0, 1e-5, thickness=0.1),), formulation)
    per = 2 if formulation == bm.EULER_BERNOULLI else 3
    n_nodes = n_elements * (per - 1) + 1
    nodes = tuple((length * k / (n_nodes - 1), 0.0) for k in range(n_nodes))
    beams = []
    rot_of = {}
    next_rot = [0]

    def rotation(node, side):
        x = nodes[node][0]
        key = (node, side if hinge is not None and abs(x - hinge) < 1e-12 else 0)
        if key not in rot_of:
            rot_of[key] = next_rot[0]
            next_rot[0] += 1
        return rot_of[key]
    for e in range(n_elements):
        ids = tuple(range(e * (per - 1), e * (per - 1) + per))
        beams.append(em.Beam(ids, tuple(rotation(k, 0 if k == ids[-1] else 1) for k in ids), 0))
    restraints, held_rot = [], []
    for x, (rx, ry, rr) in supports.items():
        k = round(x / length * (n_nodes - 1))
        restraints.append(em.Restraint(k, rx, ry))
        if rr:
            held_rot.append(rotation(k, 0))
    loads = tuple(em.BeamLoad(j, (0.0, -w), (0.0, -w)) for j in range(len(beams)))
    stage = em.Stage(active=(), restraints=tuple(restraints), rotation_restraints=tuple(held_rot),
                     beam_loads=loads, steps=steps, tolerance=1e-8, max_iterations=5,
                     line_search=None, regularized=None)
    return em.EngineModel(em.PLANE_STRAIN, nodes, (), (), (), (stage,), None, (section,),
                          tuple(beams))


def arc_beam(n_elements, formulation, radius=5.0, w=10.0, section=None):
    """The semicircle of case 026 from (-r, 0) over the crown to (r, 0):
    pins at the springings, a hinge at the crown (n_elements even), the
    load w down per unit length of the beam."""
    section = section or bm.Section((bm.Component(200000.0, 1e-5, thickness=0.1),), formulation)
    per = 2 if formulation == bm.EULER_BERNOULLI else 3
    n_nodes = n_elements * (per - 1) + 1
    nodes = tuple((-radius * math.cos(math.pi * k / (n_nodes - 1)),
                   radius * math.sin(math.pi * k / (n_nodes - 1))) for k in range(n_nodes))
    crown = (n_nodes - 1) // 2
    beams = []
    for e in range(n_elements):
        ids = tuple(range(e * (per - 1), e * (per - 1) + per))
        # the rotations: one per node, the crown split (index n_nodes for its right side)
        rots = tuple(n_nodes if (k == crown and k == ids[0]) else k for k in ids)
        beams.append(em.Beam(ids, rots, 0))
    loads = tuple(em.BeamLoad(j, (0.0, -w), (0.0, -w)) for j in range(len(beams)))
    stage = em.Stage(active=(), restraints=(em.Restraint(0, True, True),
                                            em.Restraint(n_nodes - 1, True, True)),
                     beam_loads=loads, steps=1, tolerance=1e-8, max_iterations=5,
                     line_search=None, regularized=None)
    return em.EngineModel(em.PLANE_STRAIN, nodes, (), (), (), (stage,), None, (section,),
                          tuple(beams))
