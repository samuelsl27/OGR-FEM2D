# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.125 (spec 028, part B, T6 to T8) — the boundaries of the dynamic
stages. Against:

* **the plane wave** (Jaeger, Cook and Zimmerman 2007, §11.2): a P pulse and
  an S pulse that leave through an absorbing side, and come back from one
  with another medium behind it by (Z1 - Z2) / (Z1 + Z2) (Eq. 11.19); on a
  side that is not parallel to the axes, the same;
* **a layer on a half-space with a harmonic wave coming up**: the amplitude
  of its surface over that of the outcrop, 1 / sqrt(cos^2 kH + (Z / Zb)^2
  sin^2 kH), deduced in this file from Eqs. (11.9), (11.13) and (11.14);
* **identities**: the wave given by its outcrop and by its half that goes up
  (D14); given by its velocity and by its acceleration; the layer with free
  fields, and with its laterals tied, is the column alone (to the rounding
  with four-node quadrilaterals, whose lateral field is exact); with its
  laterals fixed it is not (teeth); the free field with two grounds, with
  damping, with its base moved and with its base held;
* **rule 7**: every parameter moves the number.

Mutations (v0.0.125, by a script, each makes a test fail): (1) c_L and c_T
swapped in the dampers; (2) the outcrop and the wave that goes up swapped;
(3) lambda + 2 G in the place of lambda in the traction of the free field;
(4) its velocities left out; (5) the sign of the outward normal; (6) the
damping of the free field without the part of beta K; (7) a tied node whose
equation is not added to the other's.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from _dynamic_models import (STEP, absorbing, dn, em, incoming, mesh, model, moved, record, sine,
                             stage, table)
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import dynamics as dy


def last(m, variant=RUST):
    return analysis.run(m, variant)[-1].dynamic


def close(a, b, tol):
    return abs(a - b) <= tol * max(abs(b), 1e-300)


E, NU, GAMMA = 20000.0, 0.25, 20.0
RHO = GAMMA / 9.81
CL, CT = dy.velocities(E, NU, RHO)


class TestTheWaveThatLeaves:
    def _pulse(self, component, side_medium, kind=6):
        """A half-sine pulse of velocity made at the left of a 40 m bar: the
        velocity in its middle, before and after the pulse comes back."""
        c = CL if component == 0 else CT
        length, width = 40.0, 10.0                       # of the bar and of the pulse
        g = mesh(length, 1.0, 80, 1, kind)
        f = sine(c / (2 * width), cycles=0.5)
        held = dict(top="y", bottom="y") if component == 0 else dict(top="x", bottom="x")
        d = dn.Dynamic(2 * length / c, motions=moved(g, "left", component, "velocity", f),
                       absorbing=absorbing(g, "right", side_medium) if side_medium != "free"
                       else (), records=(record(g, length / 2, 0.5),))
        m = model(g, [stage(g, held, d, 800)], E, NU, GAMMA, weightless=True)
        o = last(m)
        v = o.records[0, :, 2 + component]
        x = o.times * c / length                         # 0.5 to 0.75 it passes; 1.5 to 1.75, back
        return v[x < 1.2], v[x > 1.3]

    def test_it_does_not_come_back(self):
        for component in (0, 1):
            out, back = self._pulse(component, None)
            assert close(out.max(), 1.0, 5e-3), component
            assert abs(back).max() < 5e-3, (component, abs(back).max())

    def test_the_coefficient_of_reflection(self):
        # of the velocity, as of the displacement: (Z1 - Z2) / (Z1 + Z2); R = 1 from a free end
        z1l, z1t = RHO * CL, RHO * CT
        for component, medium, z1, zi in ((0, (2 * CL, CT, 30.0), z1l, 0),
                                          (1, (CL, 0.4 * CT, 18.0), z1t, 1)):
            z2 = medium[zi] * medium[2] / 9.81
            _out, back = self._pulse(component, medium)
            got = back[np.argmax(abs(back))]
            assert abs(got - (z1 - z2) / (z1 + z2)) < 8e-3, (component, got)
        _out, back = self._pulse(1, "free")
        assert close(back.max(), 1.0, 1e-2)

    def test_on_a_side_at_an_angle(self):
        # the matrix of a side turned is the matrix of the side, turned
        a = math.radians(37.0)
        r = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        flat = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)]
        turned = [tuple(r @ p) for p in flat]
        big = np.kron(np.eye(3), r)
        z0, z1 = dy.side_matrix(flat, 5.0, 3.0), dy.side_matrix(turned, 5.0, 3.0)
        assert np.allclose(z1, big @ z0 @ big.T, atol=1e-12)
        # normal 5, tangential 3, over a length 2
        assert close(z0[1::2, 1::2].sum(), 10.0, 1e-12) and close(z0[0::2, 0::2].sum(), 6.0, 1e-12)
        ring = dy.side_matrix([(1.0, 0.0), (3.0, 0.0)], 1.0, 1.0, True)
        assert close(ring[0::2, 0::2].sum(), math.pi * 8.0, 1e-12)

    def test_the_velocities_of_a_law_of_the_stress(self):
        # its tangent at the stress of the start, and not a number of its own
        from ogr_fem2d.engine.dynamic import wave_moduli
        from ogr_fem2d.engine.reference.elastic import plane_strain_matrix

        class Law:
            n_state, stress_dependent = 0, True

            @staticmethod
            def integrate(stress, state, strain):
                young = 100.0 * -stress[1]
                return type("R", (), {"tangent": plane_strain_matrix(young, 0.3)})
        mat = em.Material(Law(), 20.0)
        lam, shear = wave_moduli(mat, range(2), [(0, -10.0, 0, 0), (0, -30.0, 0, 0)],
                                 [(), ()], False)
        assert close(shear, 2000.0 / 2.6, 1e-12)
        assert close(lam, 2 * shear * 0.3 / 0.4, 1e-12)


H, YOUNG, POISSON = 10.0, 50000.0, 0.3
GROUND = math.sqrt(YOUNG / 2.6 / RHO)                              # its c_T
ROCK = (800.0, 400.0, 24.0)                                        # c_L, c_T, unit weight


def amplification(f: float) -> float:
    """|surface / outcrop| of the layer: in it u = 2 A cos(k y) e^{iwt} from
    the surface down (no stress there); at the base the displacement and
    the traction are those of the wave that goes up and the one that goes
    down in the rock (Eqs. 11.13-11.14): A cos kH = (up + down) / 2..., so
    2 up / (2 A) = cos kH + i (Z / Zb) sin kH, and the outcrop is 2 up."""
    k = 2 * math.pi * f / GROUND
    z, zb = RHO * GROUND, ROCK[1] * ROCK[2] / 9.81
    return 1.0 / abs(complex(math.cos(k * H), z / zb * math.sin(k * H)))


def layer(how, kind=4, f=None, function=None, drives="velocity", outcrop=True, amplitude=1.0,
          cycles=12.0, steps=1200, nx=3, component=0, **more):
    """The layer over the rock with the wave coming in: ``how`` its laterals
    are (tied, free, fixed)."""
    f = f or GROUND / (4 * H)
    g = mesh(6.0, H, nx, 8, kind)
    motion = (amplitude, 0.0) if component == 0 else (0.0, amplitude)
    free = tuple(dn.FreeField(tuple(g.boundary_sides[s])) for s in ("left", "right"))
    d = dn.Dynamic(cycles / f, absorbing=absorbing(g, "bottom", ROCK),
                   inputs=incoming(g, "bottom", motion, function or sine(f), drives, outcrop),
                   free_fields=free if how == "free" else (),
                   records=(record(g, 3.0, H), record(g, 0.2, H), record(g, 1.1, 4.3)), **more)
    ties = tuple(zip(g.boundary["left"], g.boundary["right"])) if how == "tied" else ()
    held = dict(left="xy", right="xy") if how == "fixed" else {}
    return model(g, [stage(g, held, d, steps, tied=ties)], YOUNG, POISSON, GAMMA,
                 weightless=True)


class TestTheWaveThatComesIn:
    def test_the_layer_on_the_rock(self):
        f0 = GROUND / (4 * H)
        for f in (0.4 * f0, f0, 1.7 * f0):
            o = last(layer("tied", 8, f, cycles=16.0, steps=1600))
            steady = o.times > 14.0 / f
            got = abs(o.records[0, steady, 2]).max()
            assert close(got, amplification(f), 2e-2), (f / f0, got, amplification(f))
        assert close(amplification(f0), ROCK[1] * 24.0 / (GROUND * GAMMA), 1e-12)

    def test_the_outcrop_and_the_wave_that_goes_up(self):
        a = last(layer("tied")).records
        b = last(layer("tied", amplitude=0.5, outcrop=False)).records
        assert abs(a - b).max() < 1e-12 * abs(a).max()

    def test_its_velocity_and_its_acceleration(self):
        f = 4.0
        w = 2 * math.pi * f
        v = last(layer("tied", f=f)).records
        a = last(layer("tied", f=f, drives="acceleration",
                       function=sine(f, w, phase=90.0))).records
        assert abs(a - v).max() < 1e-9 * abs(v).max()


class TestTheFreeField:
    def test_the_layer_with_it_is_the_layer_tied(self):
        # with four-node elements the field of the lateral is the column's: to the rounding
        for component in (0, 1):
            for kw in ({}, dict(lumped=True), dict(alpha=0.6, beta=1.5e-3)):
                tied = last(layer("tied", component=component, **kw)).records
                free = last(layer("free", component=component, **kw)).records
                for k in (0, 1, 2, 3, 6, 7, 9):
                    size = abs(tied[..., k % 2 if k < 6 else k]).max()
                    size = max(size, abs(tied[..., :6 if k < 6 else 10]).max())
                    assert abs(free[..., k] - tied[..., k]).max() < 1e-7 * size, (component, kw, k)

    def test_with_its_laterals_fixed_it_is_not(self):
        tied, fixed = last(layer("tied")).records, last(layer("fixed")).records
        assert abs(fixed[0, :, 2]).max() < 0.2 * abs(tied[0, :, 2]).max()

    def test_with_the_other_elements(self):
        for kind, tol in ((8, 1e-7), (6, 2e-3), (3, 3e-2)):
            tied, free = last(layer("tied", kind)).records, last(layer("free", kind)).records
            got = abs(free[0, :, 2] - tied[0, :, 2]).max() / abs(tied[0, :, 2]).max()
            assert got < tol, (kind, got)

    def test_two_grounds_and_the_other_bases(self):
        def run(how, base):
            m = layer(how, f=5.0, cycles=4.0, steps=400)
            g = mesh(6.0, H, 3, 8, 4)
            d = m.stages[0].dynamic
            held = {}
            if base == "moved":
                held = dict(bottom="y")
                d = replace(d, absorbing=(), inputs=(),
                            motions=moved(g, "bottom", 0, "acceleration", sine(5.0)))
            elif base == "held":
                held = dict(bottom="xy")
                d = replace(d, absorbing=(), inputs=(), initial_velocity=(0.0, 0.0),
                            forces=tuple(dn.NodeForce(n, 1.0 / (2 if k in (0, 3) else 1), 0.0,
                                                      sine(5.0))
                                         for k, n in enumerate(g.boundary["top"])))
            soft = tuple(1 if min(g.nodes[n][1] for n in e) >= H / 2 else 0 for e in g.elements)
            mats = m.materials + (em.Material(em.Elastic(12000.0, 0.2), 0.0, inertia=17.0),)
            st = stage(g, held, d, 400, tied=m.stages[0].tied)
            return last(replace(m, stages=(st,), materials=mats, element_material=soft)).records
        for base in ("rock", "moved"):
            tied, free = run("tied", base), run("free", base)
            assert abs(free - tied)[..., :6].max() < 1e-7 * abs(tied[..., :6]).max(), base
            assert abs(free - tied)[..., 6:10].max() < 1e-6 * abs(tied[..., 6:10]).max(), base
        # a force on the ground is not in the free field: the waves leave by its sides
        tied, free = run("tied", "held"), run("free", "held")
        assert abs(free[0, :, 0]).max() < 0.9 * abs(tied[0, :, 0]).max()

    def test_the_reactions_of_the_static_stage(self):
        # the weight first, held by its sides and its base; then the free fields and the rock in
        # their place, and no wave: nothing moves (D11)
        g = mesh(6.0, H, 3, 8, 4)
        m = layer("free", steps=50, cycles=2.0)
        d = replace(m.stages[0].dynamic, inputs=())
        first = stage(g, dict(left="x", right="x", bottom="xy"), None, 1)
        heavy = (replace(m.materials[0], unit_weight=GAMMA, inertia=None),)
        o = analysis.run(replace(m, materials=heavy, stages=(first, stage(g, {}, d, 50))), RUST)
        size = max(abs(x) for x in o[0].displacement)
        assert max(abs(v) for v in o[1].dynamic.velocity) < 1e-6 * size
        assert max(abs(a - b) for a, b in zip(o[0].displacement, o[1].displacement)) < 1e-9 * size
        assert o[1].dynamic.notes["columns"] == 2

    def test_its_initial_state_in_a_first_stage(self):
        # the gravitational field of the start, held by nothing that is said: what the boundaries
        # held in it (D11)
        g = mesh(6.0, H, 3, 8, 4)
        m = layer("free", steps=50, cycles=2.0)
        points = []
        for e in g.elements:
            ys = [g.nodes[n][1] for n in e]
            mid, half = 0.5 * (min(ys) + max(ys)), 0.5 * (max(ys) - min(ys)) / math.sqrt(3.0)
            for y in (mid - half, mid - half, mid + half, mid + half):
                s = -GAMMA * (H - y)
                points.append((0.5 * s, s, 0.5 * s, 0.0))
        heavy = (replace(m.materials[0], unit_weight=GAMMA, inertia=None),)
        st = replace(m.stages[0], dynamic=replace(m.stages[0].dynamic, inputs=()))
        o = last(replace(m, materials=heavy, stages=(st,), initial_stresses=tuple(points)))
        assert max(abs(v) for v in o.velocity) < 1e-9
        assert o.notes["released"] > 0

    def test_its_rules(self):
        g = mesh(6.0, H, 3, 8, 4)
        m = layer("free", steps=2)
        d = m.stages[0].dynamic

        def said(**kw):
            st = replace(m.stages[0], dynamic=replace(d, **{k: v for k, v in kw.items()
                                                            if k != "analysis"}))
            bad = replace(m, stages=(st,), **{k: v for k, v in kw.items() if k == "analysis"})
            return " ".join(p.message for p in em.problems(bad) if p.rule == "dynamic")
        assert said() == ""
        left = tuple(g.boundary_sides["left"])
        assert "neither held" in said(absorbing=(), inputs=())
        assert "not vertical" in said(free_fields=(dn.FreeField(tuple(g.boundary_sides["top"])),))
        assert "one after another" in said(free_fields=(dn.FreeField(left[:2] + left[4:]),))
        assert "no side" in said(free_fields=(dn.FreeField(()),))
        assert "absorbing one too" in said(absorbing=d.absorbing + absorbing(g, "left"))
        assert "plane strain" in said(analysis=em.AXISYMMETRIC)
        assert "axis" in said(analysis=em.AXISYMMETRIC, free_fields=(),
                              absorbing=d.absorbing + absorbing(g, "left"))
        assert "does not absorb" in said(absorbing=d.absorbing[1:])
        assert "its medium" in said(absorbing=absorbing(g, "bottom", (0.0, 1.0, 1.0)))
        assert "its velocity or its" in said(inputs=tuple(replace(x, drives="force")
                                                          for x in d.inputs))
        light = replace(m, materials=(replace(m.materials[0], inertia=0.0),))
        assert any("no weight" in p.message for p in em.problems(light))

    def test_a_plastic_ground_beside_it_is_said(self):
        from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb
        m = layer("free", 6, steps=4, cycles=0.1)
        law = MohrCoulomb(YOUNG, POISSON, 50.0, math.radians(30.0), 0.0)
        o = last(replace(m, materials=(replace(m.materials[0], law=law),)))
        assert o.notes["elastic_columns"]
        assert not last(m).notes["elastic_columns"]


class TestTheNodes:
    def test_rule_7_of_each(self):
        g = mesh(1.0, 2.0, 1, 2, 4)
        top = g.boundary["top"][0]

        def answer(**kw):
            d = dn.Dynamic(0.1, node_elements=(dn.NodeElement(top, **kw),) if kw else (),
                           forces=(dn.NodeForce(top, 1.0, 1.0, STEP),))
            m = model(g, [stage(g, dict(bottom="xy"), d, 50)], weightless=True)
            return np.asarray(analysis.run(m, RUST)[-1].displacement)
        base = answer()
        for kw in (dict(spring=(1e4, 0.0)), dict(spring=(0.0, 1e4)), dict(damper=(10.0, 0.0)),
                   dict(damper=(0.0, 10.0)), dict(mass=1.0)):
            assert abs(answer(**kw) - base).max() > 1e-3 * abs(base).max(), kw

    def test_a_spring_holds_from_the_start_of_the_dynamics(self):
        # its force is nought at the displacement the dynamics begin with: at rest, at rest
        g = mesh(1.0, 1.0, 1, 1, 4)
        corners = g.boundary["top"]
        push = tuple(em.NodalLoad(n, 0.0, -50.0) for n in corners)
        first = stage(g, dict(bottom="xy"), None, 1, nodal_loads=push)
        d = dn.Dynamic(0.1, node_elements=tuple(dn.NodeElement(n, (1e4, 1e4)) for n in corners))
        m = model(g, [first, stage(g, dict(bottom="xy"), d, 10, nodal_loads=push)],
                  weightless=True)
        a, b = analysis.run(m, RUST)
        assert max(abs(x - y) for x, y in zip(a.displacement, b.displacement)) < 1e-12
        # and the reactions of the end are those of the push
        assert close(sum(r[1] for r in b.reactions.values()), 100.0, 1e-9)

    def test_the_tied_ones_that_started_apart(self):
        # tied, they move alike from where they were (D16)
        g = mesh(1.0, 1.0, 1, 1, 4)
        load = (em.NodalLoad(g.boundary["right"][1], 30.0, -10.0),)
        first = stage(g, dict(bottom="xy"), None, 1, nodal_loads=load)
        a, b = g.boundary["left"][1], g.boundary["right"][1]
        d = dn.Dynamic(0.05, forces=(dn.NodeForce(b, 10.0, 0.0, STEP),))
        m = model(g, [first, stage(g, dict(bottom="xy"), d, 20, nodal_loads=load,
                                   tied=((a, b),))], weightless=True)
        s, e = (np.asarray(o.displacement).reshape(-1, 2) for o in analysis.run(m, RUST))
        assert abs(s[a] - s[b]).max() > 1e-4
        assert abs((e[a] - s[a]) - (e[b] - s[b])).max() < 1e-15
        assert abs(e[a] - s[a]).max() > 1e-5

    def test_the_table_of_a_record(self):
        # a table sampled from a sine is the sine, to its spacing
        ts = np.linspace(0.0, 3.0, 1501)
        f = 4.0
        a = last(layer("tied", f=f)).records
        b = last(layer("tied", f=f, function=table(*zip(ts, np.sin(2 * np.pi * f * ts))))).records
        assert abs(a - b)[..., :6].max() < 1e-3 * abs(a[..., :6]).max()
