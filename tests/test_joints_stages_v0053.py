# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.53 (spec 015, part A: T3, T4; D5, D7, D11) — the joints through the
stages of the engine.

Invariants protected:

* **a joint enters in equilibrium** (D5): in a constant field, with three-
  and six-node triangles, a joint installed in the first stage, with no
  excavation and no load, moves nothing, and its traction is the field
  projected on it (sigma_n = n . sigma . n, tau = s . sigma . n); in a
  gravitational (linear) field too, with both (with six nodes the traction
  of the field there, which Simpson's rule shares exactly). A joint
  installed in a later stage moves nothing either;
* **excavating one face takes the joint out**, and its force becomes load:
  the same numbers as the mesh without the joint excavated alike;
* **the uniform direct shear** (the test of case 032 on a small mesh): the
  closure p / kn, the peak c + p tan(phi) (Lourenço 1996, Eq. 4.10), the
  opening d_s^p tan(psi) while it slips at constant p (4.15), the residual
  after the brittle drop with the step solved again (D7), and "slips from":
  elastic before its stage, returned to its surface in it;
* **a joint joins its faces in the pieces**: a block held only through a
  joint is not loose;
* **the strength reduction of a block on an inclined joint** under its own
  weight, with c = 0, is tan(phi) / tan(beta) (the sliding block; D11);
* **Rust is the reference** through the stages (D13).

Mutations (v0.0.53, by hand): listed in spec/completed/015-juntas/tasks.md,
T3 and T4.
"""
from __future__ import annotations

import math
from dataclasses import replace

import _jointed
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import joint as jt
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.elastic import Elastic

D = math.radians
FIELD = (-2.0, -5.0, -2.5, 0.7)                 # xx, yy, zz, xy; tension positive
ROCK = em.Material(Elastic(5.0e4, 0.2))


def _projected(slope: float, stress=FIELD):
    s = (math.cos(slope), math.sin(slope))
    n = (-s[1], s[0])
    tx = stress[0] * n[0] + stress[3] * n[1]
    ty = stress[3] * n[0] + stress[1] * n[1]
    return tx * n[0] + ty * n[1], tx * s[0] + ty * s[1]


def _edges(b):
    """Every node on the outline of the blocks, the copies too."""
    raw = b.raw
    xs = [x for x, _y in raw.nodes]
    ys = [y for _x, y in raw.nodes]
    out = [n for n, (x, y) in enumerate(raw.nodes)
           if x in (min(xs), max(xs)) or y in (min(ys), max(ys))]
    return out + [c for n in list(out) for c in b.copies.get(n, ())]


class TestEntering:
    def test_in_a_constant_field_it_moves_nothing(self):
        for npe in (3, 6):
            slope = D(25.0)
            b = _jointed.blocks(npe, slope=slope)
            per = 1 if npe == 3 else 3
            stage = em.Stage((True,) * len(b.elements),
                             tuple(em.Restraint(n, True, True) for n in _edges(b)))
            m = _jointed.model(b, [ROCK], [stage], [jt.JointLaw(1.0e4, 1.0e4)],
                               initial_stresses=(FIELD,) * (per * len(b.elements)))
            out = analysis.run(m)[0]
            assert not out.solved and max(abs(u) for u in out.displacement) == 0.0
            sn, tau = _projected(slope)
            for values in out.joint_values:
                for v in values:
                    assert abs(v[0] - sn) < 1e-12 and abs(v[1] - tau) < 1e-12

    def test_in_a_gravitational_field_it_moves_nothing(self):
        # sigma_yy = -gamma (y0 - y), sigma_xx = sigma_zz = K sigma_yy: in
        # equilibrium with the weight inside; the edges held, as the field is
        # not free on them. The joint is inclined, so its traction is linear
        # along it: with six nodes the field of each triangle is linear and
        # Simpson's rule shares it exactly; with three it is the constant of
        # each triangle, shared by the trapezoid as the triangle does
        gamma, y0, k = 0.027, 3.0, 0.5
        for npe in (3, 6):
            b = _jointed.blocks(npe, nx=3, ny_below=3, ny_above=3, slope=D(20.0))
            pts = solver.integration_points(solver.Model(list(b.nodes), list(b.elements),
                                                         [Elastic(1.0, 0.0)] * len(b.elements),
                                                         frozenset()))
            initial = tuple((k * -gamma * (y0 - y), -gamma * (y0 - y), k * -gamma * (y0 - y), 0.0)
                            for _x, y in (p.xy for p in pts))
            stage = em.Stage((True,) * len(b.elements),
                             tuple(em.Restraint(n, True, True) for n in _edges(b)))
            m = _jointed.model(b, [em.Material(Elastic(5.0e4, 0.2), gamma)], [stage],
                               [jt.JointLaw(1.0e4, 1.0e4)], initial_stresses=initial)
            out = analysis.run(m)[0]
            assert not out.solved
            if npe == 3:
                continue
            s, n = (math.cos(D(20.0)), math.sin(D(20.0))), (-math.sin(D(20.0)), math.cos(D(20.0)))
            for jo, values in zip(m.joints, out.joint_values):
                for node, v in zip(jo.minus, values):
                    y = b.nodes[node][1]
                    sx, sy = -k * gamma * (y0 - y), -gamma * (y0 - y)
                    assert abs(v[0] - (sx * n[0] ** 2 + sy * n[1] ** 2)) < 1e-12
                    assert abs(v[1] - (sx * n[0] * s[0] + sy * n[1] * s[1])) < 1e-12

    def test_installed_later_it_moves_nothing(self):
        b = _jointed.blocks(6)
        restraints = tuple(em.Restraint(n, n == b.base[0], True) for n in b.base)
        first = em.Stage((True,) * len(b.elements), restraints,
                         edge_loads=_jointed.pressure(b, 3.0), steps=1,
                         joints_active=(False,) * len(b.joints))
        second = replace(first, joints_active=None)
        out = analysis.run(_jointed.model(b, [ROCK], [first, second], [jt.JointLaw(1.0e4, 1.0e4)]))
        assert not out[1].solved and out[1].displacement == out[0].displacement
        assert all(abs(v[0] + 3.0) < 1e-12 and abs(v[1]) < 1e-12 and v[2] == 0.0
                   for values in out[1].joint_values for v in values)


class TestExcavation:
    def test_a_face_excavated_takes_the_joint_out(self):
        b = _jointed.blocks(6)
        restraints = tuple(em.Restraint(n, True, True) for n in b.base)
        active = tuple(e not in b.upper for e in range(len(b.elements)))
        stage = em.Stage(active, restraints)
        initial = (FIELD,) * (3 * len(b.elements))
        m = _jointed.model(b, [ROCK], [stage], [jt.JointLaw(1.0e4, 1.0e4)],
                           initial_stresses=initial)
        out = analysis.run(m)[0]
        raw = b.raw
        plain = em.EngineModel("plane_strain", tuple(raw.nodes), tuple(raw.elements), (ROCK,),
                               (0,) * len(raw.elements), (stage,), initial_stresses=initial)
        ref = analysis.run(plain)[0]
        assert out.joint_values == (None,) * len(m.joints)
        n = len(raw.nodes)
        scale = max(abs(u) for u in ref.displacement)
        for node in b.lower_nodes:
            src = node if node < n else next(k for k, cs in b.copies.items() if node in cs)
            assert abs(out.displacement[2 * node] - ref.displacement[2 * src]) < 1e-12 * scale
            assert abs(out.displacement[2 * node + 1] - ref.displacement[2 * src + 1]) < 1e-12 * scale


def _shear(law, stages=((3.0, 0.0), (3.0, 1e-3)), npe=6, variant=solver.REFERENCE, slip_from=0):
    b = _jointed.blocks(npe)
    restraints = tuple(em.Restraint(n, True, n in b.base) for n in b.lower_nodes)
    out_stages = []
    for p, d in stages:
        imposed = tuple(em.ImposedDisplacement(n, 0, d) for n in b.upper_nodes)
        out_stages.append(em.Stage((True,) * len(b.elements), restraints, imposed,
                                   edge_loads=_jointed.pressure(b, p), steps=4))
    m = _jointed.model(b, [ROCK], out_stages, [law], slip_from=slip_from)
    return b, analysis.run(m, variant)


def _uniform(outcome):
    """The one value of every pair (they are all the same), checked."""
    vals = [v for values in outcome.joint_values for v in values]
    for v in vals[1:]:
        assert all(abs(a - c) < 1e-9 for a, c in zip(v[:5], vals[0][:5])), (v, vals[0])
    return vals[0]


class TestDirectShear:
    def test_the_peak_and_the_dilatancy(self):
        for psi in (0.0, 20.0):
            law = jt.JointLaw(1.0e4, 1.0e4, jt.MOHR_COULOMB, 0.01, D(30.0), D(psi), 0.0)
            _b, out = _shear(law)
            v = _uniform(out[0])
            assert abs(v[0] + 3.0) < 1e-9 and abs(v[2] + 3e-4) < 1e-12 and v[5] == jt.ELASTIC_MODE
            v = _uniform(out[1])
            peak = 0.01 + 3.0 * math.tan(D(30.0))
            plastic = 1e-3 - peak / 1.0e4
            assert abs(v[1] - peak) < 1e-9 and abs(v[0] + 3.0) < 1e-8
            assert abs(v[4] - plastic) < 1e-12 and v[5] == jt.SLIPPING
            assert abs(v[2] - (-3e-4 + plastic * math.tan(D(psi)))) < 1e-11

    def test_the_residual_drops_and_the_step_is_solved_again(self):
        law = jt.JointLaw(1.0e4, 1.0e4, jt.MOHR_COULOMB, 0.01, D(30.0), 0.0, 0.0,
                          residual_cohesion=0.0, residual_phi=D(20.0), residual_tension=0.0)
        _b, out = _shear(law)
        v = _uniform(out[1])
        assert abs(v[1] - 3.0 * math.tan(D(20.0))) < 1e-9 and v[6]
        assert out[1].joint_values[0][0][6] is True
        # the drop is a repeat of a step, said with the result
        assert any(inc.status for inc in out[1].increments)

    def test_slips_from_its_stage(self):
        law = jt.JointLaw(1.0e4, 1.0e4, jt.MOHR_COULOMB, 0.01, D(30.0), 0.0, 0.0)
        _b, out = _shear(law, stages=((3.0, 1e-3), (3.0, 1e-3)), slip_from=1)
        assert abs(_uniform(out[0])[1] - 10.0) < 1e-9          # elastic: ks x 1 mm
        # in its stage the traction goes back to the surface (as a material
        # that changes, spec 012, D3): here every x is imposed, so nothing
        # free moves and the stage is not solved, but its state is returned
        v = _uniform(out[1])
        assert abs(v[1] - (0.01 + 3.0 * math.tan(D(30.0)))) < 1e-8 and v[5] == jt.SLIPPING
        # the slip beyond the peak, plastic
        assert abs(v[4] - (1e-3 - v[1] / 1.0e4)) < 1e-12

    def test_the_stage_it_slips_from_is_solved(self):
        # the upper block between two rollers, a shear on its top: elastic,
        # the joint takes part of it; when it slips (phi = 1 degree), the
        # rollers take the rest, and the stage moves
        b = _jointed.blocks(6)
        upper_sides = [n for n in b.upper_nodes if b.nodes[n][0] in (0.0, 1.0)]
        restraints = (tuple(em.Restraint(n, True, True) for n in b.base)
                      + tuple(em.Restraint(n, True, False) for n in upper_sides))
        loads = tuple(em.EdgeLoad(e, k, (-1.0, 0.5), (-1.0, 0.5), True) for e, k in b.top_sides)
        stage = em.Stage((True,) * len(b.elements), restraints, edge_loads=loads, steps=2)
        law = jt.JointLaw(1.0e4, 1.0e4, jt.MOHR_COULOMB, 0.0, D(1.0), 0.0, 0.0)
        out = analysis.run(_jointed.model(b, [ROCK], [stage, stage], [law], slip_from=1))
        assert out[1].solved and out[1].displacement != out[0].displacement
        strength = [abs(v[1]) <= -v[0] * math.tan(D(1.0)) + 1e-12
                    for values in out[1].joint_values for v in values]
        assert all(strength) and not all(abs(v[1]) <= -v[0] * math.tan(D(1.0))
                                         for values in out[0].joint_values for v in values)

    def test_rust_is_the_reference(self):
        law = jt.JointLaw(1.0e4, 1.0e4, jt.MOHR_COULOMB, 0.01, D(30.0), D(10.0), 0.0,
                          residual_cohesion=0.0, residual_phi=D(25.0), residual_tension=0.0)
        _b, ref = _shear(law)
        _b, rust = _shear(law, variant=RUST)
        for a, c in zip(ref, rust):
            assert max(abs(x - y) for x, y in zip(a.displacement, c.displacement)) < 1e-12
            for va, vc in zip(a.joint_values, c.joint_values):
                assert all(abs(x - y) < 1e-9 for pa, pc in zip(va, vc) for x, y in zip(pa[:5], pc[:5]))


class TestPiecesAndReduction:
    def test_a_block_held_through_a_joint_is_not_loose(self):
        b = _jointed.blocks(3)
        restraints = tuple(em.Restraint(n, n == b.base[0], True) for n in b.base)
        stage = em.Stage((True,) * len(b.elements), restraints,
                         edge_loads=_jointed.pressure(b, 1.0), steps=1)
        out = analysis.run(_jointed.model(b, [ROCK], [stage], [jt.JointLaw(1.0e4, 1.0e4)]))
        assert out[0].solved

    def test_a_block_on_an_inclined_joint_slides_at_tan_phi_over_tan_beta(self):
        beta, phi = D(20.0), D(35.0)
        b = _jointed.blocks(6, nx=4, slope=beta)
        stage = em.Stage((True,) * len(b.elements),
                         tuple(em.Restraint(n, True, True) for n in b.base), steps=4)
        law = jt.JointLaw(1.0e5, 1.0e5, jt.MOHR_COULOMB, 0.0, phi, 0.0, 0.0)
        m = _jointed.model(b, [em.Material(Elastic(5.0e4, 0.2), 0.027)], [stage], [law])
        got = sr.run(m, 0, sr.Settings(initial=1.0, tolerance=0.005)).result.factor
        want = math.tan(phi) / math.tan(beta)
        assert abs(got - want) < 0.02 * want, (got, want)
        # not marked: nothing to reduce
        unmarked = replace(m, joint_laws=(replace(law, ssr=False),))
        try:
            sr.run(unmarked, 0)
        except sr.NothingToReduce:
            pass
        else:
            raise AssertionError("a joint not marked was reduced")


class TestImposedOnly:
    """Found in T3 and decided by the owner (2026-12-08): a stage whose
    imposed displacements strain the model, all on imposed dofs, is solved;
    a rigid motion still changes nothing."""

    def _square(self, imposed):
        nodes = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
        stage = em.Stage((True, True), imposed=tuple(
            em.ImposedDisplacement(n, c, v) for n, c, v in imposed), steps=1)
        return em.EngineModel("plane_strain", nodes, ((0, 1, 2), (0, 2, 3)), (ROCK,), (0, 0),
                              (stage,))

    def test_a_strain_on_every_node_is_solved(self):
        imposed = [(n, c, 0.0) for n in range(4) for c in (0, 1)]
        imposed = [(n, c, 1e-3 * x if c == 0 else v) for (n, c, v), x
                   in zip(imposed, [0, 0, 1, 1, 1, 1, 0, 0])]
        out = analysis.run(self._square(imposed))[0]
        assert out.solved and all(abs(s[0]) > 0.0 for s in out.stresses)

    def test_a_rigid_motion_changes_nothing(self):
        imposed = [(n, c, 1e-3 if c == 0 else 0.0) for n in range(4) for c in (0, 1)]
        out = analysis.run(self._square(imposed))[0]
        assert not out.solved and all(s == (0.0, 0.0, 0.0, 0.0) for s in out.stresses)
