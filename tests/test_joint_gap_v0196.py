# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.196 (spec 053) — the joint that opens and closes: open it holds
nothing, and it remembers its gap.

Invariants protected:

* **the law along any path** (RF-1 to RF-4): with psi = 0 the normal
  traction is a function of where the faces are (the contact with a gap of
  Cerfontaine et al. 2015, Eqs. 2, 5 and 6: kn d_n with the faces together,
  nought apart) and the shear is a stick and slip that starts from nought
  when they touch. Written again here, without the return, it gives the
  tractions, the gap and the plastic slip of the law on random paths, for
  Mohr-Coulomb with and without a tension cut-off and a residual and for
  Barton-Bandis;
* **with dilatancy**, the faces touch again where they had come apart;
* **the tension cut-off** holds what is under it before and after opening,
  and drops to nought when it is reached (D4, D5);
* **the tangent** of a point with a gap is the derivative of its return;
* **what does not change** (RF-8): the elastic joint, the one before its
  stage and the one with kn = 0 keep the numbers of the return of the source;
* **the gap goes through the stages** (RF-5): to the next one and to the
  trials of the strength reduction; a joint taken out comes back with none;
* **with mass** a block thrown up flies and lands when a free flight does, and
  **with water** the law goes in effective stresses, open or shut;
* **what decides is said with the result** (RF-7), in the two languages;
* **the results file** (RF-6) gives back the states of the engine, gap
  included, and one of seven columns is read with no gap;
* **everything that uses the law opens** (D9): the interface of a liner, the
  shaft of a pile, the faces of a geosynthetic and an XFEM joint, the last
  one with the numbers of the conforming one; Rust is the reference.

Mutations (v0.0.196, by hand): in the tasks.md of spec 053, T3 and T6.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
import random
import tempfile
from dataclasses import replace
from pathlib import Path

import h5py

import _interface
import _jointed
import _models
import _xfem
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import dynamic as dn
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import joint as jt
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.gui.i18n.es_report import ES
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import model as md
from ogr_fem2d.model import ogr_file, translate
from ogr_fem2d.results import calculate as calc
from test_interfaces_model_v0060 import _geo, _pile

D = math.radians
KN, KS = 1.0e6, 4.0e5
ROCK = em.Material(Elastic(5.0e7, 0.0))
ZERO = (0.0,) * jt.STATE


def _mc(c=10.0, phi=30.0, psi=0.0, st=0.0, kn=KN, ks=KS, **kw):
    return jt.JointLaw(kn, ks, jt.MOHR_COULOMB, c, D(phi), D(psi), st, **kw)


LAWS = {
    "plain": _mc(),
    "tension": _mc(st=6.0),
    "residual": _mc(st=6.0, residual_cohesion=4.0, residual_phi=D(20.0), residual_tension=2.0),
    "barton_bandis": jt.JointLaw(KN, KS, jt.BARTON_BANDIS, jrc=10.0, jcs=1.0e5, phi_r=D(30.0)),
    "barton_bandis_residual": jt.JointLaw(KN, KS, jt.BARTON_BANDIS, jrc=10.0, jcs=1.0e5,
                                          phi_r=D(30.0), residual=True),
}


def _follow(law, path):
    """The law along ``path``, the jumps (d_n, d_s) in totals, marked and
    solved again where it reaches its peak, as the solver does."""
    state, at, out = ZERO, (0.0, 0.0), []
    for dn, ds in path:
        step = (dn - at[0], ds - at[1])
        r, new, reached = jt.update_point(law, state, *step, False)
        if reached:
            r, new, _ = jt.update_point(law, state[:2] + (1.0,) + state[3:], *step, False)
        state, at = new, (dn, ds)
        out.append((r, new))
    return out


def _strength(law, marked, sigma):
    if law.criterion == jt.BARTON_BANDIS:
        p = -sigma
        if p <= 0.0:
            return 0.0
        jrc = 0.0 if marked else law.jrc
        a = math.degrees(law.phi_r) + (jrc * math.log10(law.jcs / p) if p < law.jcs else 0.0)
        return p * math.tan(D(min(a, 70.0)))
    c, phi = ((law.residual_cohesion, law.residual_phi) if marked else (law.cohesion, law.phi))
    return c - sigma * math.tan(phi)


def _by_hand(law, path):
    """(sigma, tau, gap, plastic slip) along ``path`` with psi = 0, from the
    position of the faces: no return and no state but whether they are apart."""
    apart = marked = False
    tau = slip = at = 0.0
    out = []
    for dn, ds in path:
        cut = 0.0
        if law.criterion == jt.MOHR_COULOMB:
            cut = law.residual_tension if marked else law.tension
        apart = dn > 0.0 if apart else law.kn * dn > cut
        trial = tau + law.ks * (ds - at)
        if apart:
            marked = marked or law.has_residual
            sigma, tau = 0.0, 0.0
        else:
            sigma, tau = law.kn * dn, trial
            if abs(trial) > _strength(law, marked, sigma):
                marked = marked or law.has_residual
                if law.kn * dn > (law.residual_tension if law.criterion == jt.MOHR_COULOMB
                                  and marked else cut):
                    # the residual cut-off is under what it was holding
                    apart, sigma, tau = True, 0.0, 0.0
                else:
                    tau = math.copysign(_strength(law, marked, sigma), trial)
        slip += (trial - tau) / law.ks
        at = ds
        out.append((sigma, tau, dn if apart else 0.0, slip))
    return out


def _random_path(rnd, n=60):
    """Jumps that open, close and slide, some of them within the tension
    cut-off of the laws (6 kPa / kn = 6e-6)."""
    ds, out = 0.0, []
    for _ in range(n):
        kind = rnd.random()
        dn = (rnd.uniform(-3e-4, 0.0) if kind < 0.5 else rnd.uniform(0.0, 2e-4) if kind < 0.8
              else rnd.uniform(0.0, 1e-5))
        ds += rnd.choice((0.0, rnd.uniform(-3e-4, 3e-4)))
        out.append((dn, ds))
    return out


class TestThePoint:
    def test_any_path_is_that_of_the_faces(self):
        rnd = random.Random(53)
        for name, law in LAWS.items():
            seen = set()
            for _ in range(60):
                path = _random_path(rnd)
                got, want = _follow(law, path), _by_hand(law, path)
                before = False
                for (r, new), (sigma, tau, gap, slip) in zip(got, want):
                    assert abs(r.sigma - sigma) < 1e-9 and abs(r.tau - tau) < 1e-9, name
                    assert abs(new[7] - gap) < 1e-15 and abs(new[5] - slip) < 1e-13, name
                    assert (r.mode == jt.OPEN) == (gap > 0.0)
                    if gap > 0.0:
                        assert (r.sigma, r.tau, r.tangent) == (0.0, 0.0, ((0.0, 0.0), (0.0, 0.0)))
                    seen.add((before, gap > 0.0, r.mode))
                    before = gap > 0.0
            # it opens, goes on open, and closes sticking and slipping
            assert {(False, True, jt.OPEN), (True, True, jt.OPEN), (True, False, jt.ELASTIC_MODE),
                    (True, False, jt.SLIPPING)} <= seen, name

    def test_under_the_cut_off_it_holds_before_and_after_opening(self):
        law = LAWS["tension"]
        path = [(5e-6, 0.0), (7e-6, 0.0), (5e-6, 0.0), (-1e-4, 0.0), (5e-6, 0.0)]
        got = _follow(law, path)
        # 5 kPa held; 7 are over the 6: open; still apart at 5e-6, which held before;
        # the faces touch, and it holds the 5 again (D5)
        assert [round(r.sigma, 9) for r, _s in got] == [5.0, 0.0, 0.0, -100.0, 5.0]
        assert [round(s[7] * 1e6, 9) for _r, s in got] == [0.0, 7.0, 5.0, 0.0, 0.0]

    def test_with_dilatancy_it_touches_where_it_came_apart(self):
        law = _mc(psi=12.0)
        # slip under a constant closure: the dilatancy presses, and the
        # position of no traction moves up; then the shear let go
        state = ZERO
        for dn, ds in ((-1e-4, 0.0), (0.0, 9e-4)):
            r, state, _ = jt.update_point(law, state, dn, ds, False)
        assert r.mode == jt.SLIPPING and r.sigma < -110.0
        r, state, _ = jt.update_point(law, state, 0.0, -state[1] / law.ks, False)
        assert r.mode == jt.ELASTIC_MODE and abs(r.tau) < 1e-12
        rest = state[3] - r.sigma / law.kn              # d_n with no traction
        r, up, _ = jt.update_point(law, state, rest - state[3] + 3e-5, 0.0, False)
        assert r.mode == jt.OPEN and abs(up[7] - 3e-5) < 1e-15
        r, touch, _ = jt.update_point(law, up, -3e-5 - 2e-5, 0.0, False)
        assert abs(r.sigma + law.kn * 2e-5) < 1e-9 and touch[7] == 0.0
        assert abs(touch[3] - (rest - 2e-5)) < 1e-15

    def test_the_tangent_is_the_derivative_of_the_return(self):
        h, rnd = 1e-10, random.Random(5)
        for name, law in {**LAWS, "dilatant": _mc(psi=10.0, st=4.0)}.items():
            modes = set()
            for _ in range(1500):
                state = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, float(jt.OPEN), rnd.uniform(0.0, 1e-4))
                dn, ds = rnd.uniform(-3e-4, 1e-4), rnd.uniform(-3e-4, 3e-4)
                r, _n, _ = jt.update_point(law, state, dn, ds, False)
                for col, (a, b) in enumerate(((h, 0.0), (0.0, h))):
                    p, _n, _ = jt.update_point(law, state, dn + a, ds + b, False)
                    q, _n, _ = jt.update_point(law, state, dn - a, ds - b, False)
                    if p.mode != r.mode or q.mode != r.mode:
                        continue                        # at the edge of a mode
                    assert abs((p.sigma - q.sigma) / (2 * h) - r.tangent[0][col]) < 1e-4 * KN, name
                    assert abs((p.tau - q.tau) / (2 * h) - r.tangent[1][col]) < 1e-4 * KN, name
                modes.add(r.mode)
            assert modes == {jt.ELASTIC_MODE, jt.SLIPPING, jt.OPEN}, name

    def test_what_has_no_contact_to_lose_is_as_it_was(self):
        rnd = random.Random(8)
        for _ in range(300):
            state = (rnd.uniform(-50.0, 50.0), rnd.uniform(-20.0, 20.0)) + ZERO[2:]
            dn, ds = rnd.uniform(-1e-4, 1e-4), rnd.uniform(-1e-4, 1e-4)
            # elastic, and one before its stage of "slips from"
            for law, elastic in ((jt.JointLaw(KN, KS), False), (LAWS["tension"], True)):
                r, new, reached = jt.update_point(law, state, dn, ds, elastic)
                assert (r.sigma, r.tau) == (state[0] + KN * dn, state[1] + KS * ds)
                assert new[7] == 0.0 and not reached
            # kn = 0: the return of the source, its tension cut-off included
            law = _mc(st=6.0, kn=0.0)
            r, new, _ = jt.update_point(law, state, dn, ds, False)
            assert r == jt.mohr_coulomb(0.0, KS, 10.0, D(30.0), 0.0, 6.0, state[0],
                                        state[1] + KS * ds)
            assert new[7] == 0.0

    def test_a_state_of_seven_is_that_of_touching_faces(self):
        for law in LAWS.values():
            seven = (-20.0, 3.0, 0.0, -2e-5, 1e-5, 0.0, 0.0)
            assert jt.update_point(law, seven, 1e-4, 2e-5, False) == \
                jt.update_point(law, seven + (0.0,), 1e-4, 2e-5, False)


def _blocks(law, tops, ux=None, joints_active=None, slip_from=0):
    """Two blocks of 1 x 1 m with u imposed everywhere (0 below, ``ux`` in
    the upper one; None, held) and v on the top: the joint and the blocks in
    series."""
    b = _jointed.blocks(6)
    low = set(b.base)
    held = tuple(em.Restraint(n, True, n in low)
                 for n in b.lower_nodes + (() if ux else b.upper_nodes))
    top = {n for n in b.upper_nodes if b.nodes[n][1] > 2.0 - 1e-9}
    stages = []
    for k, uz in enumerate(tops):
        imposed = tuple(em.ImposedDisplacement(n, 0, ux[k]) for n in b.upper_nodes if ux) \
            + tuple(em.ImposedDisplacement(n, 1, uz) for n in sorted(top))
        on = joints_active is None or joints_active[k]
        stages.append(em.Stage((True,) * len(b.elements), held, imposed, steps=2,
                               joints_active=(on,) * len(b.joints)))
    return b, _jointed.model(b, [ROCK], stages, [law], slip_from)


#: the joint (1/kn) and the two blocks of 1 m (1/E each, nu = 0) in series
K = 1.0 / (1.0 / KN + 2.0 / 5.0e7)


def _all(outcome, k):
    return [v[k] for pairs in outcome.joint_values if pairs for v in pairs]


def _gaps(outcome):
    return [s[7] for pairs in outcome.joint_states if pairs for s in pairs]


class TestTheStages:
    def test_the_gap_goes_to_the_next_stage(self):
        tops = (-2e-4, 1e-4, 4e-5, -5e-5)
        for variant in (solver.REFERENCE, RUST):
            _b, m = _blocks(LAWS["plain"], tops)
            for uz, out in zip(tops, analysis.run(m, variant)):
                assert max(abs(s - K * min(uz, 0.0)) for s in _all(out, 0)) < 1e-6 * K * 2e-4
                assert max(abs(g - max(uz, 0.0)) for g in _gaps(out)) < 1e-12

    def test_and_to_the_trials_of_the_strength_reduction(self):
        _b, m = _blocks(LAWS["plain"], (1e-4, 4e-5, -5e-5))
        outs = analysis.run(m, RUST)
        for stage in (1, 2):
            t = sr.trial(m, stage, outs[stage - 1], 1.5, variant=RUST)
            assert t.row.converged
            want = K * min((4e-5, -5e-5)[stage - 1], 0.0)
            assert max(abs(s - want) for s in _all(t.outcome, 0)) < 1e-6 * K * 1e-4
            assert _gaps(t.outcome) == _gaps(outs[stage])

    def test_a_joint_taken_out_comes_back_with_no_gap(self):
        _b, m = _blocks(LAWS["plain"], (1e-4, 1e-4, 9e-5), joints_active=(True, False, True))
        a, out, back = analysis.run(m, RUST)
        assert min(_gaps(a)) > 9.9e-5 and out.joint_states == (None,) * len(m.joints)
        # it comes in with the field there, and takes its load at once
        assert max(_gaps(back)) == 0.0 and max(_all(back, 0)) < 0.0


class TestWithMassAndWater:
    def test_a_block_thrown_up_comes_down(self):
        # 100 kPa of weight on the joint, thrown up at 0.5 m/s: a mass on the
        # spring kn until it comes apart, and then a free flight
        p, g, v0, time, steps = 100.0, 9.81, 0.5, 0.13, 650
        rest, w = p / KN, math.sqrt(KN * g / p)
        v = math.sqrt(v0 ** 2 - (w * rest) ** 2)            # as it comes apart
        apart = math.asin(w * rest / v0) / w
        b = _jointed.blocks(6, ny_below=1, height=3.0)
        held = tuple(em.Restraint(n, True, True) for n in b.lower_nodes)
        j = b.joints[0]
        record = dn.Record(j.elements[1], *b.nodes[j.plus[0]])
        still = em.Stage((True,) * len(b.elements), held, edge_loads=_jointed.pressure(b, p))
        m = _jointed.model(b, [em.Material(Elastic(5.0e8, 0.0), inertia=p / 2.0)], [
            still, replace(still, steps=steps, max_iterations=40, max_cuts=30, dynamic=dn.Dynamic(
                time, initial_velocity=(0.0, v0), records=(record,)))], [_mc(c=50.0, ks=KN)])
        out = analysis.run(m, RUST)[-1].dynamic
        # measured from the faces just touching (at rest they are p / kn in)
        height = [row[1] for row in out.records[0]]
        top = max(range(len(height)), key=height.__getitem__)
        lands = next(k for k in range(top, len(height)) if height[k] <= 0.0)
        assert abs(height[top] / (v * v / (2.0 * g)) - 1.0) < 1e-3
        assert abs(out.times[lands] - (apart + 2.0 * v / g)) < 1.5 * time / steps
        # and it bounces on the spring, as deep as the first time
        assert abs(-min(height[top:]) / (rest + v0 / w) - 1.0) < 5e-3

    def test_with_water_the_law_is_in_effective_stresses(self):
        # the block of case 096 with 30 kPa of water everywhere: N' = 280 kN/m
        b = _jointed.blocks(6, nx=20, ny_above=6, width=4.0, height=3.0)
        held = tuple(em.Restraint(n, True, True) for n in b.lower_nodes)
        water, effective = 30.0, (100.0 - 30.0) * 4.0
        pushes = (0.0, 200.0, 0.0)
        stages = [em.Stage((True,) * len(b.elements), held, edge_loads=tuple(
            em.EdgeLoad(e, k, (-100.0, -h / 4.0), (-100.0, -h / 4.0), True) for e, k in b.top_sides),
            steps=10, max_iterations=60, max_cuts=20) for h in pushes]
        m = _jointed.model(b, [em.Material(Elastic(5.0e8, 0.2))], stages, [_mc(c=200.0, ks=KN)])
        m = replace(m, stages=tuple(replace(s, pore_pressures=(water,) * m.n_points)
                                    for s in m.stages))
        first, pushed, back = analysis.run(m, RUST)
        assert max(abs(s + 70.0) for s in _all(first, 0) + _all(back, 0)) < 1.0
        length = 3.0 * (2.0 - 2.0 * 200.0 / effective)
        # the pairs are 0.1 m apart: the length is not known better than that
        assert abs(-min(_all(pushed, 0)) - 2.0 * effective / length) \
            < 2.0 * effective * (1.0 / (length - 0.1) - 1.0 / length)
        assert max(_gaps(pushed)) > 0.0 and max(_gaps(back)) == 0.0


class TestTheFile:
    def _calculated(self, folder):
        m = _uplift(2)
        path = Path(folder) / "lift.ogrfem2d"
        ogr_file.write(m, path)
        calc.calculate(m, path, RUST)
        return m, path

    def test_what_is_read_is_what_the_engine_gave(self):
        with tempfile.TemporaryDirectory() as d:
            m, path = self._calculated(d)
            r = calc.open_results(path, m).read_anyway()
            outs = analysis.run(translate.to_engine(m), RUST)
            for k, out in enumerate(outs):
                assert r.outcome(k).joint_states == out.joint_states, k
            assert max(_gaps(r.outcome(1))) > 0.0

    def test_a_file_of_seven_columns_is_read_with_no_gap(self):
        with tempfile.TemporaryDirectory() as d:
            m, path = self._calculated(d)
            before = calc.open_results(path, m).read_anyway().outcome(1).joint_states
            cut = 0
            with h5py.File(calc.results_path(path), "r+") as f:
                found = []
                f.visititems(lambda name, x: found.append(name) if isinstance(x, h5py.Group)
                             and name.endswith("joints") and "states" in x else None)
                for name in found:
                    states = f[name]["states"][()]
                    assert states.shape[2] == 8
                    del f[name]["states"]
                    f[name].create_dataset("states", data=states[:, :, :7])
                    cut += 1
            assert cut == 2
            after = calc.open_results(path, m).read_anyway().outcome(1).joint_states
            for a, b in zip(before, after):
                assert (a is None) == (b is None)
                for x, y in zip(a or (), b or ()):
                    assert y == x[:7] + (0.0,)


def _uplift(stages=1):
    """The geosynthetic of 016 at 2 m of depth, and the ground over it pulled
    up along 4 m of the surface. Its upper face comes apart; the lower one
    has a tension cut-off, for a sheet loose on both has no stiffness across
    (it stops the calculation, as it did before this law)."""
    m = _geo(stages)
    m = ed.add_joint_property(m, None, criterion="mohr_coulomb", cohesion=20.0, phi=30.0, tension=20.0)
    m = replace(m, interfaces=(replace(m.interfaces[0], joint_minus=m.joint_properties[-1].id),))
    top = next(k for k, q in enumerate(m.boundaries[0].vertices) if tuple(q) == (20.0, 0.0))
    m = ed.insert_vertex(ed.insert_vertex(m, "ext", top, (12.0, 0.0)), "ext", top + 1, (8.0, 0.0))
    m = replace(m, joint_properties=(replace(m.joint_properties[0], cohesion=5.0),
                                     m.joint_properties[1]))
    factors = (0.0,) * (stages - 1) + (1.0,)
    m = replace(m, loads=(md.DistributedLoad(md.Span("ext", (12.0, 0.0), (8.0, 0.0)), -70.0, -70.0,
                                             factors=factors),))
    return translate.mesh(m)


#: MN/m on the crown of the liner (half of it, in the quarter of the tunnel)
PULL = 10.0


def _check_open(eng, out, name):
    """Some pairs are open, with nothing on them, and what the closed ones
    hold is within the strength of their joint."""
    pairs = [(eng.joint_laws[j.law], v, s) for j, vs, ss
             in zip(eng.joints, out.joint_values, out.joint_states) if vs for v, s in zip(vs, ss)]
    is_open = [s for _law, _v, s in pairs if s[7] > 0.0]
    assert is_open and len(is_open) < len(pairs), (name, len(is_open), len(pairs))
    for law, v, s in pairs:
        assert (v[5] == jt.OPEN) == (s[7] > 0.0), name
        if s[7] > 0.0:
            assert v[0] == 0.0 and v[1] == 0.0, name
        else:
            assert abs(v[1]) <= _strength(law, False, v[0]) * (1 + 1e-9) + 1e-9, name


class TestWhatDecides:
    def test_the_open_joint_is_said_once_with_the_result(self):
        joint = ed.add_joint_property(_models.layers(), None, criterion="mohr_coulomb",
                                      cohesion=5.0, phi=30.0)
        joint = ed.add_joint(joint, "j1", [(0.0, -7.0), (20.0, -7.0)], open_start=True,
                             open_end=True)
        for m, times in ((joint, 1), (_geo(), 1), (_pile(), 1), (_models.layers(), 0)):
            said = [(str(v), str(y)) for w, v, y in translate.deciding_values(m)
                    if str(w) == "joints: open in tension"]
            assert len(said) == times
            for value, why in said:
                assert "no shear" in value and "remembers its gap" in value
                assert "Cerfontaine et al. (2015)" in why
                assert "sin corte" in ES[value] and "recuerda su hueco" in ES[value]
                assert "Cerfontaine y otros (2015)" in ES[why]


class TestEveryUseOfTheLaw:
    def test_the_interface_of_a_liner(self):
        # the lined tunnel, and then the crown of the liner pulled inwards
        law = jt.JointLaw(1e4, 1e4, jt.MOHR_COULOMB, 0.5, D(30.0))
        _m, eng = _interface.interface(0.0, 0.0, 8, law=law)
        crown = max((n for j in eng.joints for n in j.plus), key=lambda n: eng.nodes[n][1])
        eng = replace(eng, stages=eng.stages + (replace(
            eng.stages[-1], nodal_loads=(em.NodalLoad(crown, 0.0, -PULL),)),))
        a, b = (analysis.run(eng, v)[-1] for v in (solver.REFERENCE, RUST))
        _check_open(eng, a, "liner")
        for k in (0, 1):
            assert max(abs(x - y) for x, y in zip(_all(a, k), _all(b, k))) < 1e-6

    def test_the_shaft_of_a_pile(self):
        m = _pile()
        m = replace(m, joint_properties=(replace(m.joint_properties[0], cohesion=5.0),))
        m = translate.mesh(ed.set_pile(m, 0, head_loads=((250.0, -50.0),)))
        eng = translate.to_engine(m)
        _check_open(eng, analysis.run(eng, RUST)[-1], "pile")

    def test_the_faces_of_a_geosynthetic(self):
        eng = translate.to_engine(_uplift())
        _check_open(eng, analysis.run(eng, RUST)[-1], "geosynthetic")

    def test_an_xfem_joint_is_the_conforming_one(self):
        # a square cut at mid height of a row of elements, and the two blocks:
        # the same uniform cycle, on cut elements and on a split mesh
        tops = (-2e-4, 1e-4, 4e-5, -5e-5)
        ux = (0.0, 1e-4, 3e-4, 4e-4)
        for law in (LAWS["plain"], LAWS["residual"]):
            _b, m = _blocks(law, tops, ux)
            want = [(_all(o, 0)[0], _all(o, 1)[0], _gaps(o)[0]) for o in analysis.run(m, RUST)]
            s = _xfem.square([[(-0.1, 1.0), (1.1, 1.0)]], 6, 3, 5, height=2.0)
            top = {n for n, q in enumerate(s.ex.nodes) if abs(q[1] - 2.0) < 1e-12}
            base = {n for n, q in enumerate(s.ex.nodes) if abs(q[1]) < 1e-12}
            upper = _upper_nodes(s)
            stages = tuple(em.Stage(
                (True,) * len(s.ex.elements),
                tuple(em.Restraint(n, True, n in base) for n in range(len(s.ex.nodes))
                      if n not in upper),
                tuple(em.ImposedDisplacement(n, 0, u) for n in sorted(upper))
                + tuple(em.ImposedDisplacement(n, 1, v) for n in sorted(top)), steps=2)
                for u, v in zip(ux, tops))
            x = replace(_xfem.patch(s, law=law, stages=stages), materials=(ROCK,))
            for (sigma, tau, gap), out in zip(want, analysis.run(x, RUST)):
                for got, value, tol in ((_all(out, 0), sigma, 1e-5), (_all(out, 1), tau, 1e-5),
                                        (_gaps(out), gap, 1e-11)):
                    assert max(abs(g - value) for g in got) < tol, (value, got[0])
            assert want[1][2] > 0.0 and want[2][2] > 0.0 and want[3][0] < 0.0


def _upper_nodes(s) -> set:
    """The nodes and copies of the part above y = 1 of a square cut there."""
    out = set()
    for e, el in enumerate(s.ex.elements):
        if min(s.ex.nodes[n][1] for n in el) > 1.0:
            out |= set(el)
    for seg in s.ex.segments:
        out |= set(seg.plus)
    return out
