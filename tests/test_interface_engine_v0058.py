# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The structural interface, the curved joint and the scale in the engine
(spec 016, T3, T4; D4, D7, D9; docs/motor/interfaz.md).

* The lined tunnel of case 025 with the liner on copies of the wall's
  nodes and a joint between them and the ground (tests/_interface.py): with
  very stiff joints it is the bonded liner of spec 013; with ks = 0 no joint
  carries a shear, and N is the full slip of Schwartz and Einstein (1980,
  Eq. 2.3a) within 1 % on case 025's mesh (the case proper is 035, part E).
* The entry (model.Joint): the liner facing the excavated hole enters
  unloaded (with the ground's traction the liner would carry the whole field
  at once); a liner between two joints in a stressed block enters with them
  balancing on it, and nothing moves.
* The curved joint: a ring joint inside a hydrostatic field enters in
  equilibrium (its tractions the field's at every pair) and nothing moves.
* The scale multiplies the forces and the stiffness and not the tractions.

Teeth (mutations, each caught): the liner facing the excavation entering
with the ground's traction; the share of one element at 0.5; the tangent
of a curved side from the chord; the Simpson weight without |x'|; the scale
left out of the weights.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import importlib.util
import math
from dataclasses import replace
from pathlib import Path

import _interface
import _lined
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.mesh_radial import quarter_annulus
from ogr_fem2d.engine.reference import joint as jt
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.engine.reference.joint import JointLaw

_ES = (Path(__file__).resolve().parents[1] / "spec" / "completed"
       / "016-interfaz-estructural-y-contornos-infinitos" / "comprobaciones"
       / "einstein_schwartz_deslizamiento.py")
_spec = importlib.util.spec_from_file_location("es_016", _ES)
es = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(es)


def _n(eng, out):
    return _lined.liner_values(eng, out)


class TestTheInterfaceOfATunnel:
    def test_stiff_joints_are_the_bonded_liner(self):
        _m, bonded = _interface.bonded(8)
        _m, stiff = _interface.interface(1e9, 1e9, 8)
        a = _n(bonded, analysis.run(bonded)[-1])
        b = _n(stiff, analysis.run(stiff)[-1])
        assert len(a) == len(b)
        for (ta, na, _ma), (tb, nb, _mb) in zip(a, b):
            assert abs(ta - tb) < 1e-9 and abs(nb / na - 1) < 1e-4, (ta, na, nb)

    def test_smooth_joints_slip_fully(self):
        _m, eng = _interface.interface(1e9, 0.0, 16)
        out = analysis.run(eng)[-1]
        assert all(p[1] == 0.0 for v in out.joint_values for p in v)
        c, f = es.ratios()
        a0, a2 = es.full_slip(c, f, 0.2)
        for theta, n, _m in _n(eng, out):
            t = es.thrust_moment_slip(math.radians(theta), 15.0, 2.0, 2.5, a0, a2)[0]
            assert abs(-n / t - 1) < 0.01, (theta, n, t)

    def test_the_liner_facing_the_hole_enters_unloaded(self):
        _m, eng = _interface.interface(1e9, 1e9, 4)
        outs = analysis.run(eng)
        assert not outs[0].joints_active[0] and outs[1].joints_active[0]
        start = analysis.joint_initial_states(eng, 0, outs[0].stresses, 3, eng.stages[1].active)
        assert all(s[:2] == (0.0, 0.0) for s in start)
        # with its triangle active (the liner on the ground), the mean of the two
        both = analysis.joint_initial_states(eng, 0, outs[0].stresses, 3, eng.stages[0].active)
        assert all(s[0] < -1.0 for s in both)


def _ring_joint(liner_between: bool):
    """A quarter annulus 1 <= r <= 3 in a hydrostatic field (30 MPa) with a
    ring joint at r = 2 (curved: six-node sides on the arc); with
    ``liner_between``, a liner on copies of its nodes between two joints."""
    mesh = quarter_annulus(1.0, 3.0, 4, 4, 1.0, 6)
    nodes, elements = list(mesh.nodes), list(mesh.elements)
    cols = 2 * 4 + 1
    ring = [4 * cols + k for k in range(cols)]         # the half-grid row of r = 2
    outer_copy = {}
    for q in ring:
        outer_copy[q] = len(nodes)
        nodes.append(nodes[q])
    # the triangles outside r = 2 take the copies
    out_side = []
    for e, el in enumerate(elements):
        r = max(math.hypot(*nodes[q]) for q in el)
        if r > 2.0 + 1e-9:
            elements[e] = tuple(outer_copy.get(q, q) for q in el)
            out_side.append(e)
    liner_copy = {}
    if liner_between:
        for q in ring:
            liner_copy[q] = len(nodes)
            nodes.append(nodes[q])
    joints, beams = [], []
    for j in range(4):
        p, q, mid = ring[2 * j], ring[2 * j + 2], ring[2 * j + 1]
        inner = next(e for e, el in enumerate(elements) if {p, q, mid} <= set(el))
        outer = next(e for e, el in enumerate(elements)
                     if {outer_copy[p], outer_copy[q], outer_copy[mid]} <= set(el))
        face_in, face_out = (p, q, mid), tuple(outer_copy[x] for x in (p, q, mid))
        # anticlockwise along r = 2: the plus face (left) is the inner one
        if liner_between:
            face_l = tuple(liner_copy[x] for x in (p, q, mid))
            joints.append(em.Joint(face_out, face_l, (outer, None), 0, liner="plus"))
            joints.append(em.Joint(face_l, face_in, (None, inner), 0, liner="minus"))
            beams += [em.Beam((liner_copy[p], liner_copy[mid]), (2 * j, 2 * j + 1), 0),
                      em.Beam((liner_copy[mid], liner_copy[q]), (2 * j + 1, 2 * j + 2), 0)]
        else:
            joints.append(em.Joint(face_out, face_in, (outer, inner), 0))
    held = {}
    for q, (x, y) in enumerate(nodes):
        if abs(y) < 1e-12:
            held.setdefault(q, [False, False])[1] = True
        if abs(x) < 1e-12:
            held.setdefault(q, [False, False])[0] = True
        if math.hypot(x, y) > 3.0 - 1e-9 or math.hypot(x, y) < 1.0 + 1e-9:
            held[q] = [True, True]                     # both surfaces of the annulus
    st = em.Stage(active=(True,) * len(elements),
                  restraints=tuple(em.Restraint(q, *f) for q, f in sorted(held.items())),
                  steps=1, tolerance=1e-10, max_iterations=5, max_cuts=0, line_search=None,
                  regularized=None)
    sections = (_lined.liner_section(),) if beams else ()
    return em.EngineModel(em.PLANE_STRAIN, tuple(nodes), tuple(elements),
                          (em.Material(Elastic(10000.0, 0.2)),), (0,) * len(elements), (st,),
                          ((-30.0, -30.0, -12.0, 0.0),) * (3 * len(elements)), sections,
                          tuple(beams), joint_laws=(JointLaw(1e5, 1e5),), joints=tuple(joints))


class TestEntryInEquilibrium:
    def test_a_curved_joint_enters_with_the_field(self):
        eng = _ring_joint(False)
        assert all(analysis.joint_middle(eng, j) is not None for j in eng.joints)
        out = analysis.run(eng)[0]
        assert not out.solved and max(abs(u) for u in out.displacement) == 0.0
        for j in range(len(eng.joints)):
            for s in analysis.joint_initial_states(eng, j, list(eng.initial_stresses), 3):
                assert abs(s[0] + 30.0) < 1e-9 and abs(s[1]) < 1e-9, s

    def test_a_liner_between_two_joints_is_balanced(self):
        eng = _ring_joint(True)
        assert not em.problems(eng)
        out = analysis.run(eng)[0]
        assert not out.solved and max(abs(u) for u in out.displacement) == 0.0


class TestTheScale:
    def test_it_scales_the_shear_and_not_the_normal(self):
        # spec 016, D7 (decision of the owner of 2026-12-08, case 036): the
        # shaft of a pile scales its shear; its normal part is whole
        law = JointLaw(1e4, 2e3)
        base = jt.SystemJoint(((0, 1), (2, 3)), ((4, 5), (6, 7)), (0.0, 0.0), (2.0, 1.0), law)
        scaled = replace(base, scale=2.5)
        s, n = base.axes
        for direction, factor in ((n, 1.0), (s, 2.5)):
            du = [0.0] * 4 + [1e-3 * direction[0], 1e-3 * direction[1]] * 2
            a = jt.Joints((base,), 8).update(jt.Joints((base,), 8).zero_states(), du)
            b = jt.Joints((scaled,), 8).update(jt.Joints((scaled,), 8).zero_states(), du)
            assert all(abs(y - factor * x) <= 1e-12 * max(1.0, abs(x))
                       for x, y in zip(a.forces, b.forces)), direction
            assert [r.sigma for r in a.results[0]] == [r.sigma for r in b.results[0]]
            assert [r.tau for r in a.results[0]] == [r.tau for r in b.results[0]]
