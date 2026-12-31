# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.53 (spec 015, part A: T1, T3, T4; D2, D4, D6, D13) — the joint in the
engine: its law at a point against its sources, and its element.

Invariants protected:

* **each law is that of its source at a point** (RF-7): Mohr-Coulomb
  (Lourenço 1996, §4.2 with no softening): the Coulomb return ends on the
  surface and has moved along D (tan psi, sgn tau) (Eq. 4.15); the tension
  return keeps tau (4.6); the corner is sigma_t, c - sigma_t tan phi
  (4.33); every return is admissible, with its multipliers from 0. Since
  v0.0.196 (spec 053, D1) the last two are where the joint opens: the point
  is left with no traction, no stiffness and its gap, sigma_tr / kn.
  Barton-Bandis ends on the envelope of Barton and Choubey (1977), Eq. (2)
  with phi_r, written again here, capped at 70 degrees and phi_r above JCS;
* **the consistent tangent is the derivative of the return**: against
  central differences in every mode, Mohr-Coulomb and Barton-Bandis, and
  the Mohr-Coulomb one is Lourenço's (4.18);
* **the element** (D2): a uniform jump gives the uniform traction exactly
  (the patch) with T3 and T6, its forces the traction times the length,
  shared by the Newton-Cotes weights; a rigid motion of the two faces gives
  no force; the elastic stiffness is symmetric; a closed tip adds nothing;
* **two blocks pressed together close the joint by p / kn** exactly, and
  with ks = 0 the faces slide with no shear (smooth);
* **a joint that is not installed is the mesh without the split**: the same
  numbers, bit for bit, as the unsplit mesh;
* **a very stiff joint is the continuum** (the identity of spec 015, D16);
* **the strength reduction reduces a joint law only when it is marked**
  (D11), by the rules of the materials;
* **Rust is the reference** with joints (D13).

Mutations (v0.0.53, by hand): listed in spec/completed/015-juntas/tasks.md,
T1, T3 and T4.
"""
from __future__ import annotations

import math
import random
from dataclasses import replace

import _jointed
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import joint as jt
from ogr_fem2d.engine.reference.elastic import Elastic

ROCK = em.Material(Elastic(5.0e4, 0.2))
D = math.radians


def _mc(c=0.02, phi=30.0, psi=10.0, st=0.01, kn=1.0e4, ks=5.0e3, **kw):
    return jt.JointLaw(kn, ks, jt.MOHR_COULOMB, c, D(phi), D(psi), st, **kw)


def _bb(jrc=10.0, jcs=100.0, phi_r=30.0, psi=5.0, kn=1.0e4, ks=5.0e3, **kw):
    return jt.JointLaw(kn, ks, jt.BARTON_BANDIS, jrc=jrc, jcs=jcs, phi_r=D(phi_r), psi=D(psi),
                       **kw)


def _barton(sn, jrc, jcs, phi_r, cap=70.0):
    """Barton and Choubey (1977), Eq. (2) with phi_r, written again: the
    oracle of the Barton-Bandis law."""
    if sn >= jcs:
        return sn * math.tan(D(phi_r))
    return sn * math.tan(D(min(phi_r + jrc * math.log10(jcs / sn), cap)))


def _trials(n=4000, seed=7):
    rnd = random.Random(seed)
    for _ in range(n):
        yield ((rnd.uniform(-2.0, 0.02), rnd.uniform(-1.0, 1.0), 0, 0, 0, 0, 0),
               rnd.uniform(-4e-4, 4e-4), rnd.uniform(-4e-4, 4e-4))


class TestTheLawAtAPoint:
    def test_mohr_coulomb_is_that_of_lourenco(self):
        law = _mc()
        tphi, tpsi = math.tan(law.phi), math.tan(law.psi)
        seen = set()
        for st, dn, ds in _trials():
            r, new, _ = jt.update_point(law, st, dn, ds, False)
            s_tr, t_tr = st[0] + law.kn * dn, st[1] + law.ks * ds
            f1 = r.sigma - law.tension
            f2 = abs(r.tau) + r.sigma * tphi - law.cohesion
            assert f1 <= 1e-12 and f2 <= 1e-12
            seen.add(r.mode)
            if r.mode == jt.SLIPPING:
                assert abs(f2) < 1e-12
                dl = (s_tr - r.sigma) / (law.kn * tpsi)
                assert dl >= 0.0 and abs((t_tr - r.tau) - dl * law.ks * math.copysign(1, t_tr)) \
                    < 1e-12
                assert abs(dl - r.slip) < 1e-12
            elif r.mode == jt.OPEN:
                # it opens where the source returns to its cut-off or its corner,
                # and open it holds nothing (spec 053, D1)
                assert (r.sigma, r.tau, r.tangent) == (0.0, 0.0, ((0.0, 0.0), (0.0, 0.0)))
                assert s_tr > law.tension and new[7] == s_tr / law.kn
                q = jt.mohr_coulomb(law.kn, law.ks, law.cohesion, law.phi, law.psi, law.tension,
                                    s_tr, t_tr)
                assert q.mode == jt.OPEN and abs(q.sigma - law.tension) < 1e-15
                if q.tau != t_tr:              # the corner (4.33)
                    assert abs(abs(q.tau) - (law.cohesion - law.tension * tphi)) < 1e-14
            else:
                assert (r.sigma, r.tau) == (s_tr, t_tr)
            assert new[3] == st[3] + dn and new[4] == st[4] + ds
        assert seen == {jt.ELASTIC_MODE, jt.SLIPPING, jt.OPEN}

    def test_barton_bandis_is_that_of_barton_and_choubey(self):
        for law in (_bb(), _bb(jrc=20.0, jcs=5.0, psi=0.0), _bb(jcs=0.5)):
            seen = set()
            for st, dn, ds in _trials(seed=11):
                r, _new, _ = jt.update_point(law, st, dn, ds, False)
                sn = -r.sigma
                envelope = _barton(sn, law.jrc, law.jcs, math.degrees(law.phi_r)) if sn > 0 else 0.0
                assert abs(r.tau) <= envelope * (1 + 1e-12) + 1e-15 and r.sigma <= 0.0
                if r.mode == jt.SLIPPING:
                    assert abs(abs(r.tau) - envelope) < 1e-11 * max(1.0, envelope)
                seen.add(r.mode)
            assert jt.SLIPPING in seen and jt.ELASTIC_MODE in seen

    def test_the_tangent_is_the_derivative_of_the_return(self):
        h = 1e-9
        for law in (_mc(), _mc(psi=0.0, st=0.0), _bb(), _bb(psi=0.0)):
            worst = 0.0
            for st, dn, ds in _trials(1500, seed=3):
                r, _n, _ = jt.update_point(law, st, dn, ds, False)
                for col, (a, b) in enumerate(((h, 0.0), (0.0, h))):
                    rp, _n, _ = jt.update_point(law, st, dn + a, ds + b, False)
                    rm, _n, _ = jt.update_point(law, st, dn - a, ds - b, False)
                    if rp.mode != r.mode or rm.mode != r.mode:
                        continue                   # at the edge of a mode
                    worst = max(worst, abs((rp.sigma - rm.sigma) / (2 * h) - r.tangent[0][col]),
                                abs((rp.tau - rm.tau) / (2 * h) - r.tangent[1][col]))
            assert worst < 1e-5 * law.kn, (law.criterion, worst)

    def test_the_coulomb_tangent_is_lourencos_4_18(self):
        law = _mc(psi=12.0)
        kn, ks, tphi, tpsi = law.kn, law.ks, math.tan(law.phi), math.tan(law.psi)
        r, _n, _ = jt.update_point(law, (-1.0, 0.5, 0, 0, 0, 0, 0), 0.0, 3e-4, False)
        assert r.mode == jt.SLIPPING
        den = kn * tphi * tpsi + ks
        want = ((kn * ks / den, -kn * ks * tpsi / den), (-kn * ks * tphi / den, kn * tphi * tpsi * ks / den))
        assert all(abs(r.tangent[i][j] - want[i][j]) < 1e-9 for i in range(2) for j in range(2))

    def test_the_residual_marks_and_its_strength(self):
        law = _mc(c=0.02, phi=30.0, psi=0.0, st=0.0, residual_cohesion=0.0,
                  residual_phi=D(20.0), residual_tension=0.0)
        st = (-1.0, 0.0, 0, 0, 0, 0, 0)
        r, new, reached = jt.update_point(law, st, 0.0, 1e-3, False)
        assert reached and new[2] == 0.0 and r.mode == jt.SLIPPING
        marked = new[:2] + (1.0,) + new[3:]
        r2, new2, reached2 = jt.update_point(law, st[:2] + (1.0,) + st[3:], 0.0, 1e-3, False)
        assert not reached2 and abs(r2.tau - math.tan(D(20.0))) < 1e-12 and new2[2] == 1.0
        assert marked[2] == 1.0
        # no residual: perfectly plastic, never reached
        assert not jt.update_point(_mc(), st, 0.0, 1e-3, False)[2]
        # Barton-Bandis: marked, JRC = 0, tau = sigma' tan(phi_r)
        bb = _bb(residual=True, psi=0.0)
        r, _new, reached = jt.update_point(bb, st, 0.0, 1e-3, False)
        assert reached and abs(r.tau - _barton(1.0, bb.jrc, bb.jcs, 30.0)) < 1e-12
        r2, _new, _r = jt.update_point(bb, st[:2] + (1.0,) + st[3:], 0.0, 1e-3, False)
        assert abs(r2.tau - math.tan(D(30.0))) < 1e-12

    def test_elastic_before_its_stage(self):
        law = _mc()
        r, _n, _ = jt.update_point(law, (-1.0, 0.0, 0, 0, 0, 0, 0), 0.0, 1e-2, True)
        assert r.mode == jt.ELASTIC_MODE and r.tau == law.ks * 1e-2


class TestTheElement:
    def _element(self, npe, law=jt.JointLaw(1.0e4, 5.0e3), closed_tip=False):
        start, end = (0.3, 0.2), (1.1, 0.8)
        n = 2 if npe == 3 else 3
        minus = tuple((2 * k, 2 * k + 1) for k in range(n))
        plus = tuple((2 * (n + k), 2 * (n + k) + 1) for k in range(n))
        if closed_tip:
            plus = (minus[0],) + plus[1:]
        return jt.SystemJoint(minus, plus, start, end, law), 4 * n

    def test_a_uniform_jump_is_the_uniform_traction(self):
        for npe in (3, 6):
            j, n_dofs = self._element(npe)
            s, nv = j.axes
            jump = (2e-5, -3e-5)                   # (d_n, d_s)
            du = [0.0] * n_dofs
            for (px, py) in j.plus:
                du[px] = jump[0] * nv[0] + jump[1] * s[0]
                du[py] = jump[0] * nv[1] + jump[1] * s[1]
            joints = jt.Joints((j,), n_dofs)
            up = joints.update(joints.zero_states(), du)
            for r in up.results[0]:
                assert abs(r.sigma - 1.0e4 * jump[0]) < 1e-15 and abs(r.tau - 5.0e3 * jump[1]) < 1e-15
            t = (1.0e4 * jump[0] * nv[0] + 5.0e3 * jump[1] * s[0],
                 1.0e4 * jump[0] * nv[1] + 5.0e3 * jump[1] * s[1])
            for c in (0, 1):
                total = sum(up.forces[px if c == 0 else py] for px, py in j.plus)
                assert abs(total - t[c] * j.length) < 1e-15
                assert abs(sum(up.forces) - 0.0) < 1e-15

    def test_a_rigid_motion_gives_no_force_and_the_stiffness_is_symmetric(self):
        for npe in (3, 6):
            j, n_dofs = self._element(npe)
            joints = jt.Joints((j,), n_dofs)
            du = [0.0] * n_dofs
            # a rigid rotation about the origin and a translation, both faces
            xy = [j.start, j.end] + ([((j.start[0] + j.end[0]) / 2, (j.start[1] + j.end[1]) / 2)]
                                     if npe == 6 else [])
            for face in (j.minus, j.plus):
                for (dx, dy), (x, y) in zip(face, xy):
                    du[dx], du[dy] = 1e-3 - 2e-4 * y, -5e-4 + 2e-4 * x
            up = joints.update(joints.zero_states(), du)
            assert max(abs(f) for f in up.forces) < 1e-14
            rows, cols = joints.pattern()
            k = {}
            for r, c, v in zip(rows, cols, joints.elastic_values()):
                k[(r, c)] = k.get((r, c), 0.0) + v
            assert all(abs(v - k[(c, r)]) < 1e-9 for (r, c), v in k.items())

    def test_a_closed_tip_adds_nothing(self):
        j, n_dofs = self._element(3, closed_tip=True)
        joints = jt.Joints((j,), n_dofs)
        du = [1e-4 * (k + 1) for k in range(n_dofs)]
        up = joints.update(joints.zero_states(), du)
        r0 = up.results[0][0]
        assert (r0.sigma, r0.tau, r0.d_n, r0.d_s) == (0.0, 0.0, 0.0, 0.0)


def _pressed(npe, law, p=3.0, **stage):
    b = _jointed.blocks(npe)
    restraints = tuple(em.Restraint(n, n == b.base[0], True) for n in b.base)
    s = em.Stage((True,) * len(b.elements), restraints, edge_loads=_jointed.pressure(b, p),
                 steps=1, **stage)
    return b, _jointed.model(b, [ROCK], [s], [law])


class TestTwoBlocks:
    def test_pressed_together_the_joint_closes_by_p_over_kn(self):
        for npe in (3, 6):
            for variant in (None, RUST):
                b, m = _pressed(npe, jt.JointLaw(1.0e4, 1.0e4))
                out = analysis.run(m) if variant is None else analysis.run(m, variant)
                for values in out[0].joint_values:
                    for v in values:
                        assert abs(v[0] + 3.0) < 1e-12 and abs(v[1]) < 1e-12
                        assert abs(v[2] + 3.0e-4) < 1e-15 and abs(v[3]) < 1e-15

    def test_with_no_shear_stiffness_the_faces_are_smooth(self):
        b = _jointed.blocks(6)
        restraints = tuple(em.Restraint(n, True, n in b.base) for n in b.lower_nodes)
        imposed = tuple(em.ImposedDisplacement(n, 0, 1e-3) for n in b.upper_nodes)
        s = em.Stage((True,) * len(b.elements), restraints, imposed,
                     edge_loads=_jointed.pressure(b, 2.0), steps=1)
        out = analysis.run(_jointed.model(b, [ROCK], [s], [jt.JointLaw(1.0e4, 0.0)]))[0]
        assert all(abs(v[1]) < 1e-12 for values in out.joint_values for v in values)
        assert abs(sum(out.reactions[n][0] for n in b.upper_nodes)) < 1e-10
        assert all(abs(v[3] - 1e-3) < 1e-15 for values in out.joint_values for v in values)

    def test_not_installed_is_the_mesh_without_the_split(self):
        for npe in (3, 6):
            b, m = _pressed(npe, jt.JointLaw(1.0e4, 1.0e4))
            # a force on a copy at the end of the joint, and on its node in the plain mesh
            node, copy = next((n, cs[0]) for n, cs in b.copies.items())
            m = replace(m, stages=(replace(m.stages[0], joints_active=(False,) * len(m.joints),
                                           nodal_loads=(em.NodalLoad(copy, 0.5, -0.2),)),))
            out = analysis.run(m)[0]
            raw = b.raw
            plain = em.EngineModel("plane_strain", tuple(raw.nodes), tuple(raw.elements), (ROCK,),
                                   (0,) * len(raw.elements),
                                   (replace(m.stages[0], joints_active=None,
                                            nodal_loads=(em.NodalLoad(node, 0.5, -0.2),)),))
            ref = analysis.run(plain)[0]
            n = len(raw.nodes)
            assert out.displacement[:2 * n] == ref.displacement
            assert out.stresses == ref.stresses
            for node, copies in b.copies.items():
                for c in copies:
                    assert out.displacement[2 * c:2 * c + 2] == ref.displacement[2 * node:2 * node + 2]
            assert out.joint_values == (None,) * len(m.joints)

    def test_a_very_stiff_joint_is_the_continuum(self):
        b, m = _pressed(6, jt.JointLaw(1.0e12, 1.0e12), p=3.0)
        # a shear on the top too, so that the jump has both components
        tops = tuple(em.EdgeLoad(e, k, (-3.0, 1.0), (-3.0, 1.0), True) for e, k in b.top_sides)
        m = replace(m, stages=(replace(m.stages[0], edge_loads=tops,
                                       restraints=tuple(em.Restraint(n, True, True) for n in b.base)),))
        stiff = analysis.run(m)[0]
        off = replace(m, stages=(replace(m.stages[0], joints_active=(False,) * len(m.joints)),))
        plain = analysis.run(off)[0]
        scale = max(abs(x) for x in plain.displacement)
        assert max(abs(a - c) for a, c in zip(stiff.displacement, plain.displacement)) < 1e-6 * scale


class TestTheStrengthReduction:
    def test_a_law_is_reduced_only_when_marked(self):
        from ogr_fem2d.engine import strength_reduction as sr
        from ogr_fem2d.engine.reference.reduction import angle
        law = _mc(residual_cohesion=0.01, residual_phi=D(20.0), residual_tension=0.0)
        b, m = _pressed(6, law)
        m = replace(m, joint_laws=(law, replace(law, ssr=False), _bb(), jt.JointLaw(1.0, 1.0)))
        t = sr.trial_model(m, 2.0)
        a, keep, bb, el = t.joint_laws
        assert abs(a.cohesion - 0.01) < 1e-15 and abs(a.phi - angle(law.phi, 2.0)) < 1e-15
        assert abs(a.psi - angle(law.psi, 2.0)) < 1e-15 and a.tension == law.tension / 2.0
        assert a.residual_cohesion == 0.005 and abs(a.residual_phi - angle(D(20.0), 2.0)) < 1e-15
        assert keep is m.joint_laws[1] and el is m.joint_laws[3]
        assert bb.reduction == 2.0 and abs(bb.psi - angle(D(5.0), 2.0)) < 1e-15
        assert sr.trial_model(m, 1.0).joint_laws == m.joint_laws
        # a model whose only strength is in its joints has something to reduce
        assert sr.reducible(m) == len(m.joints)


class TestRule7:
    """Every setting of a joint law moves the number (rule 7): along one
    path for each, the law with the setting changed gives another traction
    or jump than the law without."""

    def _path(self, law, elastic=False):
        out = []
        # the last point, already marked and pulled under the residual cut-off:
        # over it the joint opens and holds nothing, whatever it is (spec 053)
        mark = 1.0 if law.has_residual else 0.0
        for st, dn, ds in ((((-1.0, 0.0, 0, 0, 0, 0, 0)), 0.0, 4e-4),
                           (((-0.02, 0.0, 0, 0, 0, 0, 0)), 3e-5, 0.0),
                           (((-0.02, 0.0, 0, 0, 0, 0, 0)), 3e-5, 1e-4),
                           (((-80.0, 0.0, 0, 0, 0, 0, 0)), 0.0, 9e-2),
                           (((-0.3, 0.0, 0, 0, 0, 0, 0)), 0.0, 4e-4),
                           (((-1.0, 0.0, 0, 0, 0, 0, 0)), 0.0, 1.2e-4),
                           (((0.0, 0.0, 0, 0, 0, 0, 0)), 8e-7, 0.0),
                           (((-0.02, 0.0, 0, 0, 0, 0, 0)), 0.0, 1e-4),
                           (((0.0, 0.0, mark, 0, 0, 0, 0)), 1e-7, 0.0)):
            r, new, reached = jt.update_point(law, st, dn, ds, elastic)
            if reached:
                r, new, _ = jt.update_point(law, st[:2] + (1.0,) + st[3:], dn, ds, elastic)
            out.append((r.sigma, r.tau, new[5]))
        return out

    def test_every_setting_moves_the_number(self):
        mc = _mc(residual_cohesion=0.01, residual_phi=D(20.0), residual_tension=0.0)
        changes = {
            "kn": replace(mc, kn=2.0e4), "ks": replace(mc, ks=1.0e4),
            "cohesion": replace(mc, cohesion=0.03), "phi": replace(mc, phi=D(32.0)),
            "psi": replace(mc, psi=D(5.0)), "tension": replace(mc, tension=0.005),
            "residual_cohesion": replace(mc, residual_cohesion=0.005),
            "residual_phi": replace(mc, residual_phi=D(22.0)),
            "residual_tension": replace(mc, residual_tension=0.002),
        }
        for name, other in changes.items():
            assert self._path(other) != self._path(mc), name
        assert self._path(_mc()) != self._path(mc), "the residual itself"
        bb = _bb()
        for name, other in {"jrc": replace(bb, jrc=12.0), "jcs": replace(bb, jcs=50.0),
                            "phi_r": replace(bb, phi_r=D(28.0)),
                            "max_angle": replace(bb, max_angle=D(60.0)),
                            "psi": replace(bb, psi=D(2.0)),
                            "residual": replace(bb, residual=True)}.items():
            assert self._path(other) != self._path(bb), name
        # the stage it slips from: elastic before it
        assert self._path(mc, elastic=True) != self._path(mc)
        # the mark of the strength reduction (D11)
        from ogr_fem2d.engine.strength_reduction import trial_model
        b, m = _pressed(3, mc)
        assert trial_model(m, 1.5).joint_laws != trial_model(
            replace(m, joint_laws=(replace(mc, ssr=False),)), 1.5).joint_laws
