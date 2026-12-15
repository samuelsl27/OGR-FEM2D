# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.124 (spec 028, part A, T1 to T4) — the dynamics of the engine: the
functions of time, the mass, Rayleigh, Newmark's step, the dynamic stage
and the natural frequencies. Against:

* **closed forms**: the oscillator (tests/_dynamics_028.py), the frequencies
  of a fixed-free column, (2 i - 1) c / (4 L), and of a simply supported
  beam, n^2 pi^2 sqrt(EI / m) / L^2, and the beam's response to a load that
  acts at once (VER-DYN-03), the sum of its modes;
* **the sources' matrices**: the mass of the three-node triangle (Zienkiewicz
  and Taylor 2000, Eq. 17.18) and the lumped ones (Fig. 17.1);
* **identities**: the whole mass; the energy of a free vibration, constant
  with gamma = 1/2 and beta = 1/4; the second order in time; a force, an
  acceleration and a displacement imposed that give the same relative motion
  (VER-DYN-09); a support let go that leaves its reaction, and nothing
  moves; two stages that are one; a slow load, the static answer, elastic
  and with Mohr-Coulomb; the Rust variant and the reference;
* **rule 7**: every parameter moves the number.

Mutations (v0.0.124, by a script, each makes a test fail): (1) the sign of
the acceleration in the prediction of Newmark, as T10 prints it (its Eq.
1.4); (2) gamma in the place of 1 - gamma in an imposed acceleration; (3)
the lumped mass without its scale; (4) the reaction of the support let go
left out; (5) the motion of a dof imposed not kept out of the corrections;
(6) beta of Rayleigh without the beams; (7) the tangent of a step kept when
its length changes.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

import _dynamics_028 as ref
from _dynamic_models import (STEP, Scheme, dn, em, mesh, model, moved, record, sine, stage,
                             table)
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import beam as bm
from ogr_fem2d.engine.reference import dynamics as dy
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb


def last(m, variant=RUST):
    return analysis.run(m, variant)[-1]


def close(a, b, tol):
    return abs(a - b) <= tol * max(abs(b), 1e-300)


class TestTheFunctions:
    def test_a_table(self):
        f = table((0, 1), (2, 5), (3, 0.5))
        assert f.value(0.0) == 1.0 and f.value(1.0) == 3.0 and f.value(2.0) == 5.0
        assert f.value(9.0) == 0.5 and f.value(9.0, dy.DISPLACEMENT) == 0.5      # they stay (D9)
        assert f.value(9.0, dy.VELOCITY) == 0.0 == f.value(9.0, dy.ACCELERATION)
        assert f.value(3.0, dy.VELOCITY) == 0.5                          # its end is still it
        # the integral, the trapezia: 6 to t = 2, 2.75 more to 3, and no more
        assert close(f.integral(2.0), 6.0, 1e-15) and close(f.integral(3.0), 8.75, 1e-15)
        assert f.integral(50.0) == f.integral(3.0)
        assert close(f.integral(1.0), 2.0, 1e-15)

    def test_a_harmonic_one(self):
        f = sine(2.0, 3.0, delay=0.1, cycles=0.5)
        assert f.value(0.05) == 0.0 and close(f.value(0.225), 3.0, 1e-12)      # a quarter
        assert f.end == 0.35 and f.value(0.36) == 0.0
        xs = np.linspace(0.0, 0.5, 500001)
        ys = np.array([f.value(x, dy.VELOCITY) for x in xs])
        numeric = float(np.sum(0.5 * (ys[1:] + ys[:-1])) * (xs[1] - xs[0]))
        assert close(f.integral(0.5), numeric, 1e-9)
        assert close(f.integral(0.5), 2 * 3.0 / (4 * math.pi), 1e-12)     # 2 A / w of a half sine
        g = sine(1.0, 2.0, phase=90.0, cycles=0.25)
        assert close(g.value(0.0), 2.0, 1e-15)
        assert close(sine(1.0, 2.0, cycles=0.25).value(7.0, dy.DISPLACEMENT), 2.0, 1e-12)

    def test_what_they_refuse(self):
        assert table((0.1, 1), (2, 5)).problems() and table((0, 1), (0, 5)).problems()
        assert dy.TimeFunction(points=()).problems() and dy.TimeFunction("other").problems()
        assert sine(0.0).problems() and sine(1.0, delay=-1.0).problems()
        assert not STEP.problems() and not sine(1.0).problems()


class TestTheMass:
    def test_the_whole_mass_in_every_element(self):
        for kind in (3, 4, 6, 8):
            g = mesh(3.0, 2.0, 3, 2, kind)
            nodes = [(x + 1.0, y) for x, y in g.nodes]
            rho = np.full(len(g.elements), 2.5)
            for axi, volume in ((False, 6.0), (True, math.pi * (16.0 - 1.0) * 2.0)):
                for lumped in (False, True):
                    m = dy.mass_matrix(nodes, g.elements, rho, 2 * len(nodes), axi, lumped)
                    for c in (0, 1):
                        r = np.zeros(2 * len(nodes))
                        r[c::2] = 1.0
                        assert close(r @ (m @ r), 2.5 * volume, 1e-13), (kind, axi, lumped)
                    assert m.diagonal().min() > 0.0
                    if lumped:
                        assert m.nnz == 2 * len(nodes)

    def test_the_second_moment_of_a_linear_field(self):
        # int rho x^2 dA of a rectangle: the consistent mass integrates N^2 exactly
        for kind in (3, 4, 6, 8):
            g = mesh(3.0, 2.0, 3, 2, kind)
            m = dy.mass_matrix(g.nodes, g.elements, np.ones(len(g.elements)), 2 * len(g.nodes))
            u = np.zeros(2 * len(g.nodes))
            u[0::2] = [x for x, _y in g.nodes]
            assert close(u @ (m @ u), 2.0 * 27.0 / 3.0, 1e-13), kind

    def test_the_matrix_of_the_source(self):
        # Eq. (17.18): m/12 [[2, 1, 1], [1, 2, 1], [1, 1, 2]]
        nodes, t = [(0.0, 0.0), (2.0, 0.5), (0.3, 1.0)], [(0, 1, 2)]
        area = 0.5 * (2.0 * 1.0 - 0.3 * 0.5)
        got = dy.element_masses(nodes, t, [3.0])[0]
        assert np.allclose(got, 3.0 * area / 12.0 * (np.ones((3, 3)) + np.eye(3)), rtol=1e-14)

    def test_the_lumped_ones_of_the_figure(self):
        # Fig. 17.1, procedure II: T3 1/3; T6 3/57 and 16/57; Q4 1/4
        def shares(kind):
            g = mesh(1.0, 1.0, 1, 1, kind)
            return np.diag(dy.element_masses(g.nodes, g.elements[:1], [1.0], lumped=True)[0]
                           ) / (1.0 if kind in (4, 8) else 0.5)
        assert np.allclose(shares(3), 1 / 3, rtol=1e-13)
        assert np.allclose(shares(6), [3 / 57] * 3 + [16 / 57] * 3, rtol=1e-13)
        assert np.allclose(shares(4), 1 / 4, rtol=1e-13)
        # Q8: the exact diagonal; the figure prints that of 2 x 2 points, 1/36 and 8/36
        assert np.allclose(shares(8), [3 / 76] * 4 + [16 / 76] * 4, rtol=1e-13)

    def test_its_weight(self):
        g = mesh(2.0, 1.0, 2, 1, 4)
        base = model(g, [stage(g, dict(bottom="xy"), dn.Dynamic(0.01), 1)], unit_weight=19.62)
        assert close(last(base).dynamic.notes["mass"], 4.0, 1e-13)           # 2 t/m3 x 2 m2
        heavy = replace(base, stages=(replace(base.stages[0], unit_weights=(9.81,) * 4
                                              + (19.62,) * 4),))
        assert close(last(heavy).dynamic.notes["mass"], 3.0, 1e-13)
        own = replace(base, materials=(replace(base.materials[0], inertia=39.24),))
        assert close(last(own).dynamic.notes["mass"], 8.0, 1e-13)
        g98 = replace(base, stages=(replace(base.stages[0], dynamic=dn.Dynamic(0.01, gravity=1.0)),))
        assert close(last(g98).dynamic.notes["mass"], 39.24, 1e-13)


def oscillator(dt, xi=0.0, alpha=0.0, scheme=Scheme(), damper=0.0, end=0.25, lumped=False,
               variant=RUST):
    """Case 072's element: (times, v, the exact)."""
    g = mesh(0.5, 0.5, 1, 1, 4)
    below = g.boundary["bottom"]
    d = dn.Dynamic(end, scheme=scheme, alpha=alpha, lumped=lumped,
                   forces=tuple(dn.NodeForce(n, 0.0, 10.0, sine(10.0)) for n in below),
                   node_elements=tuple(dn.NodeElement(n, (0.0, 100.0), (0.0, damper))
                                       for n in below),
                   records=(record(g, 0.25, 0.25),))
    m = model(g, [stage(g, dict(left="x", right="x"), d, round(end / dt))], 1e8, weightless=True)
    o = last(m, variant).dynamic
    return o.times, o.records[0, :, 1], np.array([ref.oscillator(t, xi) for t in o.times])


class TestTheStep:
    def test_the_oscillator_and_the_second_order(self):
        errors = []
        for dt in (4e-3, 2e-3, 1e-3, 5e-4):
            _t, u, exact = oscillator(dt)
            errors.append(abs(u - exact).max() / abs(exact).max())
        ratios = [a / b for a, b in zip(errors, errors[1:])]
        assert all(3.7 < r < 4.3 for r in ratios[1:]), (errors, ratios)
        assert errors[-1] < 2e-4

    def test_the_dampers_and_the_mass_of_rayleigh(self):
        o = ref.OSC
        c = 2 * o["xi"] * math.sqrt(o["M"] * o["K"])
        for kw in (dict(damper=c / 2), dict(alpha=c / o["M"])):
            _t, u, exact = oscillator(2.5e-4, o["xi"], **kw)
            assert abs(u - exact).max() < 5e-4 * abs(exact).max(), kw
            _t, free, _e = oscillator(2.5e-4)
            assert abs(u - free).max() > 0.05 * abs(exact).max()         # and they do something

    def test_both_variants(self):
        a = oscillator(1e-3, variant=RUST)[1]
        b = oscillator(1e-3, variant=solver.REFERENCE)[1]
        assert abs(a - b).max() <= 1e-9 * abs(a).max()

    def test_the_energy_of_a_free_vibration(self):
        # u^T K u / 2 + v^T M v / 2 from the end of every one of ten stages
        def energies(scheme):
            g = mesh(1.0, 5.0, 1, 5)
            stages = [stage(g, dict(left="x", right="x", bottom="xy"),
                            dn.Dynamic(0.03, 0.03 * k, scheme, initial_velocity=(0.0, 1.0)), 10)
                      for k in range(6)]
            m = model(g, stages, 50000.0, 0.2, 20.0, weightless=True)
            rho = np.full(len(g.elements), 20.0 / 9.81)
            mass = dy.mass_matrix(g.nodes, g.elements, rho, 2 * len(g.nodes))
            k = solver.stiffness(solver.Model(list(g.nodes), list(g.elements),
                                              [m.materials[0].law] * len(g.elements),
                                              frozenset())).tocsr()
            out = []
            for o in analysis.run(m, RUST):
                u, v = np.asarray(o.displacement), np.asarray(o.dynamic.velocity)
                out.append(0.5 * u @ (k @ u) + 0.5 * v @ (mass @ v))
            v0 = np.zeros(2 * len(g.nodes))
            v0[1::2] = 1.0
            for n in g.boundary["bottom"]:
                v0[2 * n + 1] = 0.0
            return 0.5 * v0 @ (mass @ v0), out
        first, after = energies(Scheme())
        assert max(abs(e / first - 1.0) for e in after) < 1e-9
        first, after = energies(Scheme(0.3025, 0.6))
        assert all(b < a for a, b in zip([first] + after, after)) and after[-1] < 0.95 * first

    def test_the_three_ways_of_moving_a_support(self):
        # VER-DYN-09: a mass on a spring, pushed by F(t) with its support held, or with its
        # support moved by a = F / m, v and u its integrals: the same motion relative to it
        pulse = sine(20.0, delay=0.05, cycles=0.5)
        dt, end = 1e-4, 0.2
        g = mesh(0.5, 1.0, 1, 2, 4)
        law = em.Elastic(20000.0, 0.0)
        mats = (em.Material(law, 0.0, inertia=0.01), em.Material(em.Elastic(1e-5, 0.0), 0.0,
                                                                  inertia=27.0))
        # the stiff and light element above, the heavy and soft one below; y down the page
        ids = tuple(0 if max(g.nodes[n][1] for n in e) == 1.0 else 1 for e in g.elements)
        top, middle = g.boundary["top"], [n for n, (_x, y) in enumerate(g.nodes) if y == 0.5]
        ts = np.arange(round(end / dt) + 1) * dt
        acc = np.array([pulse.value(t) for t in ts])

        def run(drives, function):
            held = dict(left="x", right="x", bottom="y") if drives != "force" else dict(
                left="x", right="x", bottom="y", top="y")
            # the lumped mass: none of it between the support and the mass
            d = dn.Dynamic(end, lumped=True, records=(record(g, 0.25, 0.5), record(g, 0.25, 1.0)),
                           forces=() if drives != "force" else tuple(
                               dn.NodeForce(n, 0.0, -1.0, function) for n in middle),
                           motions=() if drives == "force" else moved(g, "top", 1, drives,
                                                                      function))
            st = replace(stage(g, held, d, round(end / dt)), restraints=tuple(
                r for r in stage(g, held, d, 1).restraints))
            m = em.EngineModel(em.PLANE_STRAIN, tuple(g.nodes), tuple(g.elements), mats, ids,
                               (st,))
            o = last(m).dynamic
            return o.records[0, :, 1] - o.records[1, :, 1]
        # each node of the middle: a quarter of each element's mass
        m_node = 0.25 * 0.25 * (27.0 + 0.01) / 9.81
        force = run("force", replace(pulse, amplitude=1.0))
        a = run("acceleration", replace(pulse, amplitude=1.0 / m_node))
        # (with the 1 kPa of the manual the soft element, which stands on ground that does not
        # move, pulls the mass by 1 % of the force)
        assert abs(a - force).max() < 2e-3 * abs(force).max()
        v = np.concatenate([[0.0], np.cumsum(0.5 * (acc[1:] + acc[:-1]) * dt)]) / m_node
        u = np.concatenate([[0.0], np.cumsum(0.5 * (v[1:] + v[:-1]) * dt)])
        by_v = run("velocity", table(*zip(ts, v)))
        by_u = run("displacement", table(*zip(ts, u)))
        assert abs(by_v - a).max() < 2e-3 * abs(a).max()
        assert abs(by_u - a).max() < 2e-3 * abs(a).max()
        assert abs(force).max() > 0.5 / 10000.0                 # over half the static one

    def test_a_displacement_that_jumps_does_not_ring(self):
        # D10: with the recurrence of Newmark the velocity of the base would go from 2U/dt to
        # -2U/dt for ever; here it is U/dt once and nought after
        g = mesh(1.0, 5.0, 1, 5)
        d = dn.Dynamic(0.02, motions=moved(g, "bottom", 0, "displacement", table((0, 0.01))),
                       records=(record(g, 0.0, 0.0),))
        m = model(g, [stage(g, dict(left="y", right="y"), d, 20)], weightless=True)
        v = last(m).dynamic.records[0, :, 2]
        assert close(v[1], 0.01 / 1e-3, 1e-9) and abs(v[2:]).max() < 1e-9 * v[1]

    def test_a_step_that_does_not_converge_is_halved(self):
        m = footing(steps=4, iterations=4, cuts=60)
        o = last(m)
        assert o.cuts > 0 and o.dynamic.smallest_step < o.dynamic.largest_step
        assert len(o.dynamic.times) == 1 + sum(1 for x in o.increments
                                               if x.status != solver.CUT)
        # and with none left, how far it got
        try:
            last(footing(steps=4, iterations=4, cuts=0))
        except solver.NotConvergedError as err:
            assert 0.0 <= err.reached < 1.0
        else:
            raise AssertionError("it converged with no cut")


def footing(steps=40, iterations=50, cuts=4, duration=1.0, gravity=9.81, load=60.0):
    """A strip on half a block of Mohr-Coulomb, its pressure growing in time."""
    g = mesh(4.0, 2.0, 8, 4)
    law = MohrCoulomb(10000.0, 0.3, 10.0, math.radians(20.0), math.radians(20.0))
    sides = [(e, k) for e, k in g.boundary_sides["top"]
             if max(g.nodes[g.elements[e][a]][0] for a in (k, (k + 1) % 3)) <= 1.0 + 1e-9]
    ramp = table((0, 0), (duration, 1))
    d = dn.Dynamic(duration, gravity=gravity, side_forces=tuple(
        dn.SideForce(e, k, (0.0, -load), (0.0, -load), ramp) for e, k in sides))
    return model(g, [replace(stage(g, dict(left="x", right="x", bottom="xy"), d, steps),
                             max_iterations=iterations, max_cuts=cuts)],
                 law=law, unit_weight=20.0, weightless=True)


class TestTheStage:
    def test_a_slow_load_is_the_static_one(self):
        # 400 s of load, 1e-3 of the period of the block: with Mohr-Coulomb, the same plastic
        # zone and the static displacements
        slow = last(footing(duration=400.0, steps=40))
        m = footing()
        sides = m.stages[0].dynamic.side_forces
        static = replace(m, stages=(replace(m.stages[0], dynamic=None, steps=40, edge_loads=tuple(
            em.EdgeLoad(s.element, s.side, s.start, s.end) for s in sides)),))
        still = last(static)
        assert sum(still.plastic) > 5
        a, b = np.asarray(slow.displacement), np.asarray(still.displacement)
        assert abs(a - b).max() < 1e-5 * abs(b).max()
        assert list(slow.plastic) == list(still.plastic)
        # fast, it is not
        fast = last(footing(duration=0.02, steps=40))
        assert abs(np.asarray(fast.displacement) - b).max() > 0.05 * abs(b).max()

    def test_a_support_let_go_leaves_its_reaction(self):
        # the weight with the sides held, and then a dynamic stage with the sides and the base
        # free: their reactions hold it, and nothing moves
        g = mesh(4.0, 2.0, 4, 2)
        first = em.Stage((True,) * len(g.elements), stage(g, dict(left="x", right="x",
                                                                 bottom="xy"), None, 1).restraints)
        second = stage(g, {}, dn.Dynamic(0.1), 20)
        m = model(g, [first, second], poisson=0.3, unit_weight=20.0)
        o0, o1 = analysis.run(m, RUST)
        assert o1.dynamic.notes["released"] > 0
        size = max(abs(x) for x in o0.displacement)
        assert max(abs(a - b) for a, b in zip(o0.displacement, o1.displacement)) < 1e-9 * size
        assert max(abs(v) for v in o1.dynamic.velocity) < 1e-7 * size
        # without them it would fall: g t^2 / 2 = 49 mm
        fall = replace(m, stages=(replace(second, dynamic=dn.Dynamic(0.1)),))
        assert close(min(last(fall).displacement), -0.5 * 9.81 * 0.01, 1e-3)

    def test_two_stages_are_one(self):
        g = mesh(1.0, 5.0, 1, 5)
        held = dict(left="x", right="x", bottom="y")
        push = dict(motions=moved(g, "bottom", 0, "velocity", sine(3.0, 0.1)),
                    records=(record(g, 0.5, 5.0),), beta=1e-3, alpha=0.5)
        held = dict(bottom="y")
        whole = model(g, [stage(g, held, dn.Dynamic(0.4, **push), 200)], weightless=True)
        halves = model(g, [stage(g, held, dn.Dynamic(0.2, **push), 100),
                           stage(g, held, dn.Dynamic(0.2, 0.2, **push), 100)], weightless=True)
        a, b = last(whole), analysis.run(halves, RUST)
        x = np.concatenate([b[0].dynamic.records[0], b[1].dynamic.records[0][1:]])
        y = a.dynamic.records[0]
        assert close(b[1].dynamic.times[-1], 0.4, 1e-12)
        for k in (0, 2, 6, 9):
            assert abs(x[:, k] - y[:, k]).max() < 1e-7 * max(abs(y[:, k]).max(), 1e-12), k

    def test_an_excavation_is_sudden(self):
        # half the block out at once: the rest overshoots its static state
        g = mesh(4.0, 2.0, 4, 2)
        keep = tuple(min(g.nodes[n][1] for n in e[:3]) < 1.0 for e in g.elements)
        sides = stage(g, dict(left="x", right="x", bottom="xy"), None, 1).restraints
        first = em.Stage((True,) * len(g.elements), sides)
        out = em.Stage(keep, sides, steps=100, dynamic=dn.Dynamic(0.2, records=(
            dn.Record(next(k for k, e in enumerate(g.elements) if keep[k] and any(
                g.nodes[n] == (2.0, 1.0) for n in e)), 2.0, 1.0),)))
        m = model(g, [first, out], 50000.0, 0.0, 20.0)
        still = analysis.run(replace(m, stages=(first, replace(out, dynamic=None, steps=1))), RUST)
        moving = analysis.run(m, RUST)
        node = g.nodes.index((2.0, 1.0))
        before, after = still[0].displacement[2 * node + 1], still[1].displacement[2 * node + 1]
        u = moving[1].dynamic.records[0, :, 1]
        assert close(u[0], before, 1e-12)
        assert 1.8 < (u.max() - before) / (after - before) < 2.2             # twice, a step load
        assert moving[1].dynamic.largest_velocity[2 * node + 1] >= abs(
            moving[1].dynamic.records[0, :, 3]).max() * (1 - 1e-12)

    def test_the_ratio_of_rayleigh_in_a_mode(self):
        # the first mode of a column, plucked by its own shape in velocity: the peaks decay by
        # exp(-zeta w t)
        g = mesh(1.0, 10.0, 1, 10)
        held = dict(left="x", right="x", bottom="xy")
        f1 = math.sqrt(50000.0 * 9.81 / 20.0) / 40.0
        for alpha, beta in ((0.05 * 4 * math.pi * f1, 0.0), (0.0, 0.05 / (math.pi * f1)),
                            dy.rayleigh(f1, 5 * f1, 0.05)):
            assert close(dy.damping_ratio(alpha, beta, f1), 0.05, 1e-12)
            # a force that grows slowly and stops at once leaves the first mode alone, nearly
            d = dn.Dynamic(12 / f1, alpha=alpha, beta=beta, records=(record(g, 0.5, 10.0),),
                           forces=tuple(dn.NodeForce(n, 0.0, 10.0, sine(f1, cycles=3))
                                        for n in g.boundary["top"]))
            m = model(g, [stage(g, held, d, 3600)], 50000.0, 0.0, 20.0, weightless=True)
            o = last(m).dynamic
            u, t = o.records[0, :, 1], o.times
            peaks = [u[(t > (k - 0.5) / f1) & (t < (k + 0.5) / f1)].max() for k in (6, 11)]
            measured = math.log(peaks[0] / peaks[1]) / (5 * 2 * math.pi)
            assert abs(measured - 0.05) < 0.0007, (alpha, beta, measured)

    def test_the_two_frequencies(self):
        alpha, beta = dy.rayleigh(2.0, 8.0, 0.2)                # T10's example, Fig. 2.9
        assert close(dy.damping_ratio(alpha, beta, 2.0), 0.2, 1e-13)
        assert close(dy.damping_ratio(alpha, beta, 8.0), 0.2, 1e-13)
        assert dy.damping_ratio(alpha, beta, 4.0) < 0.2 < dy.damping_ratio(alpha, beta, 1.0)

    def test_both_variants_with_a_law(self):
        a, b = last(footing(12, duration=0.05)), last(footing(12, duration=0.05),
                                                               solver.REFERENCE)
        assert sum(a.plastic) > 0
        x, y = np.asarray(a.displacement), np.asarray(b.displacement)
        assert abs(x - y).max() < 1e-7 * abs(y).max()


def beam_model(n, dynamic, steps, formulation=bm.EULER_BERNOULLI):
    """VER-DYN-03: 1 m of span, 0.1 m thick, E = 300 MPa, simply supported."""
    xs = [k / n for k in range(n + 1)]
    section = em.Section((em.Component(300000.0, 0.0, thickness=0.1, unit_weight=0.0),),
                         formulation)
    st = em.Stage((), (em.Restraint(0, True, True), em.Restraint(n, False, True)), steps=steps,
                  beam_loads=tuple(em.BeamLoad(k, (0.0, -10.0), (0.0, -10.0)) for k in range(n)),
                  dynamic=dynamic)
    beams = tuple(em.Beam((k, k + 1), (k, k + 1), 0) for k in range(n))
    return em.EngineModel(em.PLANE_STRAIN, tuple((x, 0.0) for x in xs), (), (), (), (st,),
                          sections=(section,), beams=beams)


def beam_frequency(k: int) -> float:
    """rad/s: EI = 25 kN m2, m = 0.1 t/m, r^2 = h^2 / 12, L = 1 m."""
    q = (k * math.pi) ** 2
    return q * math.sqrt(25.0 / (0.1 * (1.0 + q * 0.01 / 12.0)))


class TestTheFrequencies:
    def test_of_a_column(self):
        # fixed at its foot, free at its head: f_i = (2 i - 1) c / (4 L), and the share of the
        # mass of mode i, 8 / (pi^2 (2 i - 1)^2)
        g = mesh(1.0, 10.0, 1, 20)
        m = model(g, [stage(g, dict(left="x", right="x", bottom="xy"), None, 1)], 50000.0, 0.0,
                  20.0)
        c = math.sqrt(50000.0 * 9.81 / 20.0)
        got = analysis.natural_frequencies(m, 0, 4, variant=RUST)
        for i, (f, share) in enumerate(zip(got.frequencies, got.mass_y), 1):
            assert close(f, (2 * i - 1) * c / 40.0, 1e-4), (i, f)
            assert close(share, 8 / (math.pi * (2 * i - 1)) ** 2, 0.02), (i, share)
        # the shape of the first: sin(pi y / 2 L)
        head, half = g.nodes.index((0.5, 10.0)), g.nodes.index((0.5, 5.0))
        ratio = got.shapes[0][2 * half + 1] / got.shapes[0][2 * head + 1]
        assert close(ratio, math.sin(math.pi / 4), 1e-3)
        lumped = analysis.natural_frequencies(m, 0, 4, lumped=True, variant=RUST)
        assert abs(lumped.frequencies - got.frequencies).max() > 0.0
        assert close(lumped.frequencies[0], c / 40.0, 1e-2)

    def test_every_mode_has_the_whole_mass(self):
        g = mesh(1.0, 2.0, 1, 2, 4)
        m = model(g, [stage(g, dict(bottom="xy"), None, 1)], poisson=0.3)
        got = analysis.natural_frequencies(m, 0, 100)
        assert len(got.frequencies) == 8
        assert close(got.mass_x.sum(), 1.0, 1e-10) and close(got.mass_y.sum(), 1.0, 1e-10)

    def test_a_body_free_to_move(self):
        g = mesh(1.0, 1.0, 6, 6)
        m = model(g, [stage(g, {}, dn.Dynamic(1.0), 1)], poisson=0.3)
        got = analysis.natural_frequencies(m, 0, 5, variant=RUST).frequencies
        assert got[:3].max() < 1e-3 * got[3] and got[3] > 1.0

    def test_of_a_beam(self):
        # with k = n pi / L and the inertia of the turning, rho I: w^2 = EI k^4 / (m (1 + r^2
        # k^2)), r^2 = I / A (the equation of the beam with that term; without it, k^2 sqrt(EI /
        # m))
        n = 40
        m = beam_model(n, dn.Dynamic(1.0), 1)
        m = replace(m, sections=(replace(m.sections[0], components=(
            replace(m.sections[0].components[0], unit_weight=9.81),)),))
        got = list(analysis.natural_frequencies(m, 0, 4).frequencies * 2 * math.pi)
        # the third is that of the bar, free to move at one end: pi c / (2 L)
        assert close(got.pop(2), math.pi / 2 * math.sqrt(300000.0), 1e-3)
        for k, w in enumerate(got, 1):
            assert close(w, beam_frequency(k), 2e-3 * k * k), (k, w)
        assert beam_frequency(3) < 0.97 * 9 * math.pi ** 2 * math.sqrt(250.0)

    def test_the_beam_with_a_sudden_load(self):
        # VER-DYN-03: w(x, t) = sum over odd n of 4 q / (n pi EI k^4) (1 - cos w_n t) sin(k x);
        # its own weight is taken off the load
        n = 20
        t, w = self._middle(n, dn.Dynamic(0.15), 1500)
        exact = np.zeros(len(t))
        for k in range(1, 40, 2):
            exact -= (4 * 10.0 / (k * math.pi * 25.0 * (k * math.pi) ** 4)
                      * (1 - np.cos(beam_frequency(k) * t)) * math.sin(k * math.pi / 2))
        assert abs(w - exact).max() < 0.01 * abs(exact).max()

    @staticmethod
    def _middle(n, dynamic, steps):
        """(times, the deflection at the middle) of the beam with the load."""
        m = beam_model(n, dynamic, steps)
        m = replace(m, sections=(replace(m.sections[0], components=(
            replace(m.sections[0].components[0], unit_weight=9.81),)),))
        st = m.stages[0]
        m = replace(m, stages=(replace(st, beam_loads=tuple(
            replace(b, start=(0.0, -10.0 + 0.981), end=(0.0, -10.0 + 0.981))
            for b in st.beam_loads)),))
        heard, keep = [], dn.Recorder.__call__

        def inner(self, t, displacement, dynamics, stresses):
            heard.append((t, displacement[2 * (n // 2) + 1]))
            return keep(self, t, displacement, dynamics, stresses)
        dn.Recorder.__call__ = inner
        try:
            last(m, solver.REFERENCE)
        finally:
            dn.Recorder.__call__ = keep
        return np.array(heard).T

    def test_the_beam_is_in_the_damping_of_rayleigh(self):
        # beta = 2 zeta / w1: the oscillation about the static deflection decays by exp(-zeta w1
        # t), and the sag that stays is 5 q L^4 / (384 EI)
        w1, zeta = beam_frequency(1), 0.05
        period = 2 * math.pi / w1
        t, w = self._middle(10, dn.Dynamic(6 * period, beta=2 * zeta / w1), 1200)
        sag = 5 * 10.0 / (384 * 25.0)
        low = [-w[(t > k * period) & (t < (k + 1) * period)].min() - sag for k in (0, 4)]
        assert close(math.log(low[0] / low[1]) / (4 * 2 * math.pi), zeta, 0.02)


class TestItsRules:
    def _problems(self, **changes):
        g = mesh(1.0, 1.0, 1, 1)
        d = changes.pop("dynamic", dn.Dynamic(1.0))
        m = model(g, [stage(g, dict(bottom="xy"), d, 2, **changes)])
        return [p.message for p in em.problems(m) if p.rule == "dynamic"]

    def test_each(self):
        g = mesh(1.0, 1.0, 1, 1)
        D = dn.Dynamic
        n = g.boundary["top"][0]
        foot = g.boundary["bottom"][0]
        assert self._problems() == []
        for d, word in ((D(0.0), "lasts"), (D(1.0, scheme=Scheme(0.2, 0.5)), "18.52"),
                        (D(1.0, scheme=Scheme(0.25, 0.4)), "unconditionally"),
                        (D(1.0, alpha=-1.0), "Rayleigh"), (D(1.0, gravity=0.0), "gravity"),
                        (D(1.0, initial_velocity=(math.nan, 0.0)), "velocity"),
                        (D(1.0, forces=(dn.NodeForce(99, 1.0, 0.0, STEP),)), "not in the stage"),
                        (D(1.0, forces=(dn.NodeForce(n, 1.0, 0.0, table((1, 1))),)), "t = 0"),
                        (D(1.0, motions=(dn.NodeMotion(foot, 0, "velocity", STEP),)),
                         "restrained too"),
                        (D(1.0, motions=(dn.NodeMotion(n, 0, "velocity", STEP),) * 2),
                         "moved twice"),
                        (D(1.0, motions=(dn.NodeMotion(n, 0, "force", STEP),)), "drives"),
                        (D(1.0, node_elements=(dn.NodeElement(n, (-1.0, 0.0)),)), "not negative"),
                        (D(1.0, records=(dn.Record(0, 5.0, 5.0),)), "not in the element")):
            found = self._problems(dynamic=d)
            assert len(found) >= 1 and any(word in x for x in found), (word, found)
        assert any("tied twice" in x for x in self._problems(tied=((n, n),)))

    def test_what_does_not_go_with_it(self):
        g = mesh(1.0, 1.0, 1, 1)
        held = dict(bottom="xy")
        m = model(g, [stage(g, held, dn.Dynamic(1.0), 2), stage(g, held, None, 1)])
        assert any("static stage after" in p.message for p in em.problems(m))
        wet = replace(m, stages=m.stages[:1], materials=(replace(m.materials[0], undrained=True),))
        assert any("water" in p.message for p in em.problems(wet))
        tied = replace(m, stages=(replace(m.stages[1], tied=((0, 1),)),))
        assert any("ties" in p.message for p in em.problems(tied))


class TestEveryParameterMovesTheNumber:
    def test_rule_7(self):
        def answer(**kw):
            g = mesh(1.0, 5.0, 1, 5)
            st = {k: kw.pop(k) for k in ("steps",) if k in kw}
            d = dn.Dynamic(**{**dict(duration=0.2, motions=moved(g, "bottom", 0, "acceleration",
                                                                 sine(5.0))), **kw})
            m = model(g, [stage(g, dict(left="y", right="y"), d, st.get("steps", 40))],
                      weightless=True)
            return np.asarray(last(m).displacement)
        base = answer()
        size = abs(base).max()
        for kw in (dict(steps=41), dict(scheme=Scheme(0.3025, 0.6)), dict(alpha=1.0),
                   dict(beta=1e-3), dict(lumped=True), dict(gravity=9.80665), dict(start=0.01),
                   dict(initial_velocity=(0.01, 0.0)), dict(duration=0.21)):
            assert abs(answer(**kw) - base).max() > 1e-6 * size, kw
        assert abs(answer() - base).max() == 0.0
