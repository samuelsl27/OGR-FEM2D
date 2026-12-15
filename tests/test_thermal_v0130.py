# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.130 (spec 029, part A, T1 and T2) — heat conduction in the engine
(``engine/reference/thermal.py``). Against:

* **closed forms** (tests/_thermal_029.py, derived in the plan): the half
  space whose surface is raised at once (Jaeger, Cook and Zimmerman 2007,
  Eq. 7.144), the flux at the end of a bar, the convective surface, the
  plate of VER-THM-01 and its centre, the hollow cylinder in axisymmetry,
  the slab with a source;
* **identities**: the linear profile, exact in the four elements, also with
  a tensor turned; the whole capacity; the steady state with convection,
  linear and exact; a long transient that ends at the steady state; the
  balance of every stage, to the rounding; a constant table, the constant;
  the order in time of theta = 1 (one) and theta = 1/2 (two); the bound of
  the consistent capacity (below it the temperature leaves the range of
  the data, above it or lumped it does not); **the same problem solved as
  water by the core's solver** (``ogr_core.fem.seepage``), to the rounding;
* **rule 7**: every option moves the number.

Mutations (v0.0.130, by hand, each makes a test fail): (1) the sign of the
flux entering; (2) the angle of the tensor turned the other way; (3) the
2 pi r of a side in axisymmetry left out; (4) (1 - theta) for theta in the
right-hand side; (5) the reactions left out of the balance; (6) the table
read at the nodes of the element and not at its points; (7) the bound
with e for e^2.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

import _thermal_029 as ref
from ogr_fem2d.engine import mesh_structured as ms
from ogr_fem2d.engine.reference import dynamics as dy
from ogr_fem2d.engine.reference import thermal as th


def system(m, k=1.0, rc=1.0, **kw):
    e = len(m.elements)
    d = dict(nodes=np.array(m.nodes, dtype=float), elements=tuple(m.elements),
             k1=np.full(e, float(k)), ratio=np.ones(e), angle=np.zeros(e),
             capacity=np.full(e, float(rc)), source=np.zeros(e))
    d.update(kw)
    return th.ThermalSystem(**d)


def fixed(m, side, value, skip=()):
    return [th.Fixed(n, value) for n in m.boundary[side] if n not in skip]


def side_list(m, side):
    """The sides of the elements on a side of the rectangle, as node tuples."""
    from ogr_fem2d.engine.reference import loads
    out = []
    for e, s in m.boundary_sides[side]:
        el = m.elements[e]
        out.append(tuple(el[i] for i in loads.side_nodes(len(el), s)))
    return out


def raises(fn, *words):
    try:
        fn()
    except th.ThermalError as exc:
        text = str(exc)
        assert all(w in text for w in words), text
        return
    raise AssertionError("it did not refuse")


class TestTheMatrices:
    def test_the_linear_profile_in_every_element(self):
        for npe in (3, 4, 6, 8):
            m = ms.rectangle(list(np.linspace(0, 2, 5)), list(np.linspace(0, 1, 4)), npe)
            s = system(m, k=3.0, ratio=np.full(len(m.elements), 0.2),
                       fixed=tuple(fixed(m, "left", 1.0) + fixed(m, "right", 5.0)))
            r = th.steady(s)
            x = np.array(m.nodes)[:, 0]
            assert np.max(np.abs(r.temperature - (1.0 + 2.0 * x))) < 1e-12
            # the heat that enters by the left leaves by the right: k grad T times the height
            assert abs(r.balance["fixed"]) < 1e-10
            left = sum(r.reactions[n] for n in m.boundary["left"])
            assert abs(left - (-3.0 * 2.0 * 1.0)) < 1e-10           # it leaves: k (T1 - T5) / L

    def test_a_tensor_turned(self):
        """A linear field is exact with any constant tensor when its value
        is given all around; its flux is -k grad T with k turned (Eq. 7.8)."""
        for npe in (3, 6, 4, 8):
            m = ms.rectangle(list(np.linspace(0, 1, 4)), list(np.linspace(0, 1, 4)), npe)
            xy = np.array(m.nodes)
            exact = 2.0 + 3.0 * xy[:, 0] - 1.5 * xy[:, 1]
            edge = sorted({n for side in ("left", "right", "bottom", "top")
                           for n in m.boundary[side]})
            e = len(m.elements)
            s = system(m, k=4.0, ratio=np.full(e, 0.25), angle=np.full(e, 30.0),
                       fixed=tuple(th.Fixed(n, float(exact[n])) for n in edge))
            r = th.steady(s)
            assert np.max(np.abs(r.temperature - exact)) < 1e-12
            grad, flux = th.element_fields(s, r.temperature)
            b = math.radians(30.0)
            k1, k2 = 4.0, 1.0
            k = np.array([[k1 * math.cos(b) ** 2 + k2 * math.sin(b) ** 2,
                           (k1 - k2) * math.sin(b) * math.cos(b)],
                          [(k1 - k2) * math.sin(b) * math.cos(b),
                           k1 * math.sin(b) ** 2 + k2 * math.cos(b) ** 2]])
            assert np.allclose(grad, [3.0, -1.5], atol=1e-12)
            assert np.allclose(flux, -k @ np.array([3.0, -1.5]), atol=1e-12)

    def test_the_whole_capacity(self):
        for npe in (3, 4, 6, 8):
            m = ms.rectangle([1.0, 1.5, 3.0], [0.0, 2.0, 2.5], npe)
            for axi, whole in ((False, 2.0 * 2.5), (True, math.pi * (9.0 - 1.0) * 2.5)):
                s = system(m, rc=7.0, axisymmetric=axi)
                for lumped in (False, True):
                    c = th.Assembly(s).capacity(lumped)
                    assert abs(c.sum() - 7.0 * whole) < 1e-10 * whole

    def test_the_plate_of_eight_triangles(self):
        """VER-THM-01, model 1: 200 C at the centre whatever the diagonals."""
        for diagonal in ms.DIAGONALS:
            m = ms.rectangle([0, 0.5, 1], [0, 0.5, 1], 3, diagonal)
            top = m.boundary["top"]
            s = system(m, k=10.0, fixed=tuple(fixed(m, "top", 500.0)
                                               + fixed(m, "left", 100.0, top)
                                               + fixed(m, "right", 100.0, top)
                                               + fixed(m, "bottom", 100.0)))
            centre = [i for i, p in enumerate(m.nodes) if p == (0.5, 0.5)][0]
            assert abs(th.steady(s).temperature[centre] - 200.0) < 1e-9
        assert ref.plate_centre(500.0, 100.0) == 200.0
        assert abs(float(ref.plate_series(0.5, 0.5, 500.0, 100.0)) - 200.0) < 1e-9

    def test_the_slab_with_a_source(self):
        """-k T'' = Q, quadratic: exact with six and eight nodes."""
        for npe in (6, 8):
            m = ms.rectangle(list(np.linspace(0, 2, 5)), [0.0, 0.5], npe)
            s = system(m, k=2.0, source=np.full(len(m.elements), 3.0),
                       fixed=tuple(fixed(m, "left", 0.0) + fixed(m, "right", 0.0)))
            r = th.steady(s)
            x = np.array(m.nodes)[:, 0]
            assert np.max(np.abs(r.temperature - ref.slab_with_source(x, 2.0, 3.0, 2.0))) < 1e-12
            # what the source puts in leaves by the two ends
            assert abs(r.balance["source"] - 3.0 * 2.0 * 0.5) < 1e-12
            assert abs(r.balance["source"] + r.balance["fixed"]) < 1e-12
        m = ms.rectangle(list(np.linspace(0, 2, 5)), [0.0, 0.5], 4)
        s = system(m, k=2.0, source=np.full(len(m.elements), 3.0),
                   fixed=tuple(fixed(m, "left", 0.0) + fixed(m, "right", 0.0)))
        x = np.array(m.nodes)[:, 0]
        err = np.max(np.abs(th.steady(s).temperature - ref.slab_with_source(x, 2.0, 3.0, 2.0)))
        assert err < 1e-12                       # linear elements are exact at the nodes in 1D

    def test_the_hollow_cylinder_in_axisymmetry(self):
        errors = []
        for n in (4, 8, 16):
            m = ms.rectangle(list(np.linspace(1.0, 2.0, n + 1)), [0.0, 0.25], 6)
            s = system(m, k=1.5, axisymmetric=True,
                       fixed=tuple(fixed(m, "left", 50.0) + fixed(m, "right", 10.0)))
            r = th.steady(s)
            x = np.array(m.nodes)[:, 0]
            errors.append(np.max(np.abs(r.temperature - ref.hollow_cylinder(x, 1, 50, 2, 10))))
            # the heat through every ring is the same: 2 pi k (T1 - T2) / ln(r2/r1) per height
            flow = sum(r.reactions[i] for i in m.boundary["left"])
            assert abs(flow - 2 * math.pi * 1.5 * 40.0 / math.log(2.0) * 0.25) < 1e-3 * flow
        # the error at the nodes of six-node triangles falls at least as h^2 (measured: 7.2e-3,
        # 1.6e-3, 2.7e-4); ln r is not in their space
        assert errors[0] < 1e-2 and errors[1] < errors[0] / 4 and errors[2] < errors[1] / 4

    def test_the_flux_of_a_ring_and_of_a_side(self):
        """A flux along a side in axisymmetry is per area: 2 pi r on the
        side; at a node, the whole ring."""
        m = ms.rectangle([1.0, 2.0], [0.0, 1.0], 4)
        s = system(m, axisymmetric=True, fixed=tuple(fixed(m, "left", 0.0)),
                   side_fluxes=tuple(th.SideFlux(nd, 2.0) for nd in side_list(m, "right")))
        r = th.steady(s)
        assert abs(r.balance["flux"] - 2.0 * 2 * math.pi * 2.0 * 1.0) < 1e-12
        s = system(m, axisymmetric=True, fixed=tuple(fixed(m, "left", 0.0)),
                   fluxes=(th.NodalFlux(m.boundary["right"][0], 5.0),))
        assert abs(th.steady(s).balance["flux"] - 5.0) < 1e-15


class TestTheSteadyState:
    def test_convection_through_a_slab(self):
        """T0 at x = 0 and convection to Tm at x = L: linear, the flux
        (T0 - Tm) / (L/k + 1/h): exact."""
        for npe in (3, 4, 6, 8):
            m = ms.rectangle(list(np.linspace(0, 1, 3)), [0.0, 1.0], npe)
            s = system(m, k=2.0, fixed=tuple(fixed(m, "left", 80.0)),
                       convections=tuple(th.Convection(nd, 4.0, 20.0)
                                         for nd in side_list(m, "right")))
            r = th.steady(s)
            q = (80.0 - 20.0) / (1.0 / 2.0 + 1.0 / 4.0)
            x = np.array(m.nodes)[:, 0]
            assert np.max(np.abs(r.temperature - (80.0 - q / 2.0 * x))) < 1e-12
            assert abs(r.balance["convection"] + q) < 1e-10
            assert abs(r.balance["fixed"] - q) < 1e-10

    def test_the_two_ends_of_the_coefficient(self):
        m = ms.rectangle(list(np.linspace(0, 1, 5)), [0.0, 0.5], 4)
        sides = side_list(m, "right")
        base = dict(k=1.0, fixed=tuple(fixed(m, "left", 10.0)))
        none = th.steady(system(m, **base, convections=tuple(th.Convection(nd, 0.0, -5.0)
                                                             for nd in sides)))
        assert np.allclose(none.temperature, 10.0, atol=1e-12)          # adiabatic
        big = th.steady(system(m, **base, convections=tuple(th.Convection(nd, 1e9, -5.0)
                                                            for nd in sides)))
        right = m.boundary["right"]
        assert np.max(np.abs(big.temperature[right] + 5.0)) < 1e-7      # the medium's

    def test_what_it_refuses(self):
        m = ms.rectangle([0, 1], [0, 1], 3)
        raises(lambda: th.steady(system(m, side_fluxes=tuple(
            th.SideFlux(nd, 1.0) for nd in side_list(m, "left")))), "not unique")
        raises(lambda: th.steady(system(m, fixed=(th.Fixed(0, 1.0), th.Fixed(0, 2.0)))),
               "two temperatures")
        raises(lambda: th.steady(system(m, k=0.0, fixed=(th.Fixed(0, 1.0),))), "positive")
        raises(lambda: th.transient(system(m, rc=0.0, fixed=(th.Fixed(0, 1.0),)),
                                    np.zeros(4), 0, 1), "positive heat capacity")
        raises(lambda: th.transient(system(m), np.zeros(4), 0, 1, theta=0.4), "[1/2, 1]")
        raises(lambda: th.transient(system(m), np.zeros(4), 0, 0.0), "lasts some time")

    def test_the_same_problem_as_water_in_the_core(self):
        """The steady state with a turned tensor, two heads and an
        infiltration, solved by the core's seepage solver (an outside
        solver: total heads for temperatures), to the rounding."""
        from ogr_core.fem import BCType, Element, Mesh, Node, SeepageBoundaryConditions
        from ogr_core.fem.seepage import SeepageSolver
        from ogr_core.hydraulic import HydraulicProperties
        m = ms.rectangle(list(np.linspace(0, 3, 7)), list(np.linspace(0, 2, 5)), 3, "alternate")
        e = len(m.elements)
        s = system(m, k=2.5, ratio=np.full(e, 0.4), angle=np.full(e, 20.0),
                   fixed=tuple(fixed(m, "left", 7.0) + fixed(m, "right", 1.0)),
                   side_fluxes=tuple(th.SideFlux(nd, 0.3) for nd in side_list(m, "top")))
        ours = th.steady(s).temperature
        mesh = Mesh(nodes=[Node(i, x, y) for i, (x, y) in enumerate(m.nodes)],
                    elements=[Element(i, tuple(el), "m") for i, el in enumerate(m.elements)],
                    target_size=0.5)
        solver = SeepageSolver(mesh, {"m": HydraulicProperties(ks=2.5, k2_k1=0.4,
                                                               k1_angle_deg=20.0)})
        bcs = SeepageBoundaryConditions()
        for c in s.fixed:
            bcs.add_node(c.node, BCType.TOTAL_HEAD, c.value)
        for a, b in side_list(m, "top"):
            bcs.add_segment(a, b, 0.3)
        theirs = np.array(solver.solve(bcs).total_head)
        assert np.max(np.abs(ours - theirs)) < 1e-11


class TestTheTransient:
    def test_the_half_space_of_jcz(self):
        """Eq. (7.144): with 100 steps of theta = 1, to 0.15 % of the rise;
        the step bound is not reached (no warning)."""
        m = ms.rectangle(list(np.linspace(0, 10, 201)), [0.0, 0.2], 4)
        s = system(m, fixed=tuple(fixed(m, "left", 1.0)))
        x = np.array(m.nodes)[:, 0]
        r = th.transient(s, np.zeros(len(x)), 0.0, 1.0, 100)
        assert np.max(np.abs(r.temperature - ref.half_space_step(x, 1.0, 1.0))) < 1.5e-3
        assert not r.warnings and abs(r.times[-1] - 1.0) < 1e-12 and len(r.steps) == 100
        assert r.times[0] == 0.0 and len(r.times) == 101

    def test_the_flux_at_the_end_of_a_bar(self):
        """VER-THM-03 in small: a flux that enters raises the temperature."""
        m = ms.rectangle(list(np.linspace(0, 20, 401)), [0.0, 1.0], 4)
        s = system(m, side_fluxes=tuple(th.SideFlux(nd, 1.0) for nd in side_list(m, "left")))
        x = np.array(m.nodes)[:, 0]
        r = th.transient(s, np.zeros(len(x)), 0.0, 1.0, 100)
        near = x <= 2.5
        err = np.max(np.abs(r.temperature[near] - ref.half_space_flux(x[near], 1.0)))
        assert err < 0.002 * 1.1284
        # all the heat that entered is stored
        assert abs(r.balance["flux"] - 1.0) < 1e-12
        assert abs(r.balance["stored"] - 1.0) < 1e-12

    def test_the_convective_surface(self):
        z0 = np.concatenate([np.linspace(0, 0.02, 21), np.linspace(0.02, 0.1, 17)[1:],
                             np.linspace(0.1, 0.5, 21)[1:], np.linspace(0.5, 2.0, 16)[1:],
                             np.linspace(2.0, 10.0, 17)[1:]])
        m = ms.rectangle(list(z0), [0.0, 0.1], 4)
        k, rc, h = 0.52, 3.772e6, 40.0
        s = system(m, k=k, rc=rc, fixed=tuple(fixed(m, "right", 20.0)),
                   convections=tuple(th.Convection(nd, h, -15.0) for nd in side_list(m, "left")))
        probe = th.probe_of(s, m.boundary_sides["left"][0][0], 0.0, 0.0)
        r = th.transient(s, np.full(len(m.nodes), 20.0), 0.0, 86400.0, 200, 1.03,
                         probes=(probe,))
        t = np.array(r.times)
        exact = ref.convective_surface(t, 20.0, -15.0, h, k, k / rc)
        late = t >= 600.0
        assert np.max(np.abs(r.history[late, 0] - exact[late])) < 0.1
        assert r.history[0, 0] == 20.0

    def test_a_long_transient_ends_at_the_steady_state(self):
        m = ms.rectangle(list(np.linspace(0, 1, 9)), [0.0, 0.25], 6)
        s = system(m, k=1.0, rc=1.0, source=np.full(len(m.elements), 2.0),
                   fixed=tuple(fixed(m, "left", 3.0)),
                   convections=tuple(th.Convection(nd, 5.0, 1.0) for nd in side_list(m, "right")))
        r = th.transient(s, np.zeros(len(m.nodes)), 0.0, 40.0, 80)
        assert np.max(np.abs(r.temperature - th.steady(s).temperature)) < 1e-9

    def test_the_balance_with_everything(self):
        m = ms.rectangle(list(np.linspace(0, 2, 6)), list(np.linspace(0, 1, 4)), 8)
        e = len(m.elements)
        f = dy.TimeFunction(dy.TABLE, ((0.0, 1.0), (5.0, 3.0)))
        for theta, lumped, axi in ((1.0, False, False), (0.5, True, False), (0.7, False, True)):
            s = system(m, k=1.3, rc=2.0, axisymmetric=axi, source=np.linspace(0, 1, e),
                       ratio=np.full(e, 0.5), angle=np.full(e, 15.0),
                       tables=(((0.0, 1.0), (50.0, 2.0)),), table_of=np.zeros(e, dtype=int),
                       fixed=tuple(fixed(m, "left", 10.0)),
                       fluxes=(th.NodalFlux(m.boundary["top"][2], 0.7, f),),
                       side_fluxes=tuple(th.SideFlux(nd, -0.4) for nd in side_list(m, "bottom")),
                       convections=tuple(th.Convection(nd, 3.0, 25.0, f)
                                         for nd in side_list(m, "right")))
            r = th.transient(s, np.full(len(m.nodes), 5.0), 0.0, 5.0, 7, 1.2, theta, lumped,
                             tolerance=1e-12)
            b = r.balance
            entering = b["fixed"] + b["convection"] + b["flux"] + b["source"]
            assert abs(b["stored"] - entering) < 1e-9 * max(1.0, abs(b["stored"])), b
            assert r.converged and abs(b["stored"]) > 1.0

    def test_the_order_in_time(self):
        """Richardson on a smooth problem: theta = 1 halves its error when the
        step halves, theta = 1/2 quarters it (Zienkiewicz and Taylor 2000,
        p. 500)."""
        m = ms.rectangle(list(np.linspace(0, 1, 21)), [0.0, 0.1], 8)
        x = np.array(m.nodes)[:, 0]
        s = system(m, fixed=tuple(fixed(m, "left", 0.0) + fixed(m, "right", 0.0)))
        start = np.sin(math.pi * x)
        for theta, order in ((1.0, 1.0), (0.5, 2.0)):
            a = [th.transient(s, start, 0.0, 0.1, n, theta=theta).temperature
                 for n in (10, 20, 40)]
            ratio = np.max(np.abs(a[0] - a[1])) / np.max(np.abs(a[1] - a[2]))
            assert abs(math.log2(ratio) - order) < 0.1, (theta, ratio)

    def test_the_bound_of_the_consistent_capacity(self):
        """Below rho c e^2 / (6 k theta) a sudden rise makes the next node go
        below the temperature it had; lumped, or above the bound, never."""
        m = ms.rectangle(list(np.linspace(0, 1, 11)), [0.0, 0.1], 4)
        s = system(m, fixed=tuple(fixed(m, "left", 1.0)))
        n = len(m.nodes)
        b = th.bound(s, 1.0)
        assert abs(b - 0.1 ** 2 / 6.0) < 1e-15
        below = th.transient(s, np.zeros(n), 0.0, 0.2 * b, 1)
        assert np.nanmin(below.temperature) < -1e-6 and "bound" in below.warnings[0]
        above = th.transient(s, np.zeros(n), 0.0, 1.5 * b, 1)
        lumped = th.transient(s, np.zeros(n), 0.0, 0.2 * b, 1, lumped=True)
        for r in (above, lumped):
            assert np.nanmin(r.temperature) >= -1e-15 and not r.warnings

    def test_a_function_of_time(self):
        m = ms.rectangle([0.0, 1.0], [0.0, 1.0], 4)
        f = dy.TimeFunction(dy.HARMONIC, amplitude=1.0, frequency=0.25)
        s = system(m, fixed=tuple(th.Fixed(n, 4.0, f) for n in range(4)))
        assert np.allclose(th.steady(s, t=1.0).temperature, 4.0)       # sin(pi/2) = 1
        assert np.allclose(th.steady(s, t=2.0).temperature, 0.0, atol=1e-12)

    def test_the_steps_that_grow(self):
        d = th.step_sizes(10.0, 5, 1.5)
        assert abs(d.sum() - 10.0) < 1e-12 and np.allclose(d[1:] / d[:-1], 1.5)
        assert np.allclose(th.step_sizes(10.0, 4), 2.5)


class TestTheTable:
    def mesh(self):
        return ms.rectangle(list(np.linspace(0, 1, 6)), [0.0, 0.2], 6)

    def test_a_constant_table_is_the_constant(self):
        m = self.mesh()
        e = len(m.elements)
        base = dict(fixed=tuple(fixed(m, "left", 0.0) + fixed(m, "right", 100.0)),
                    source=np.full(e, 50.0))
        plain = th.steady(system(m, k=2.0, **base)).temperature
        tabled = th.steady(system(m, k=99.0, tables=(((0.0, 2.0), (100.0, 2.0)),),
                                  table_of=np.zeros(e, dtype=int), **base))
        assert np.max(np.abs(tabled.temperature - plain)) < 1e-12 and tabled.converged

    def test_a_table_that_changes_moves_it_and_converges(self):
        """k = 1 + T/100 in a slab with its ends at 0 and 100: the steady
        state is int k dT linear in x (Kirchhoff), T = 100 (sqrt(1 + 3x) - 1)."""
        m = ms.rectangle(list(np.linspace(0, 1, 41)), [0.0, 0.1], 6)
        e = len(m.elements)
        table = tuple((t, 1.0 + t / 100.0) for t in np.linspace(-10, 110, 241))
        s = system(m, tables=(table,), table_of=np.zeros(e, dtype=int),
                   fixed=tuple(fixed(m, "left", 0.0) + fixed(m, "right", 100.0)))
        r = th.steady(s, tolerance=1e-10)
        x = np.array(m.nodes)[:, 0]
        exact = 100.0 * (np.sqrt(1.0 + 3.0 * x) - 1.0)
        assert r.converged and np.max(np.abs(r.temperature - exact)) < 5e-4    # measured 1.5e-4
        assert len(r.changes) == r.iterations[0] > 2
        # linear elements in one dimension are exact at their nodes (k linear in T, the rule
        # exact): Q4 one element wide
        q4 = ms.rectangle(list(np.linspace(0, 1, 41)), [0.0, 0.1], 4)
        r4 = th.steady(system(q4, tables=(table,), table_of=np.zeros(len(q4.elements), dtype=int),
                              fixed=tuple(fixed(q4, "left", 0.0) + fixed(q4, "right", 100.0))),
                       tolerance=1e-12)
        x4 = np.array(q4.nodes)[:, 0]
        assert np.max(np.abs(r4.temperature - 100.0 * (np.sqrt(1.0 + 3.0 * x4) - 1.0))) < 1e-9
        stuck = th.steady(s, tolerance=1e-10, max_iterations=2)
        assert not stuck.converged and len(stuck.changes) == 2

    def test_a_transient_that_does_not_converge_says_so(self):
        m = self.mesh()
        e = len(m.elements)
        s = system(m, tables=(((0.0, 1.0), (100.0, 50.0)),), table_of=np.zeros(e, dtype=int),
                   fixed=tuple(fixed(m, "left", 100.0)))
        r = th.transient(s, np.zeros(len(m.nodes)), 0.0, 1.0, 4, tolerance=1e-14,
                         max_iterations=2)
        assert not r.converged and len(r.steps) == 1 and "did not converge" in r.warnings[-1]


class TestEveryOptionMovesTheNumber:
    """Rule 7: each option of the solver, changed alone, moves the answer."""

    def test_rule_7(self):
        m = ms.rectangle(list(np.linspace(0, 1, 6)), list(np.linspace(0, 0.5, 3)), 6)
        e = len(m.elements)
        f = dy.TimeFunction(dy.TABLE, ((0.0, 1.0), (1.0, 2.0)))
        base = system(m, k=1.0, rc=1.0, fixed=tuple(fixed(m, "left", 10.0)),
                      convections=tuple(th.Convection(nd, 2.0, 0.0)
                                        for nd in side_list(m, "right")))
        n = len(m.nodes)
        start = np.zeros(n)

        def run(s=base, **kw):
            args = dict(steps=4, growth=1.0, theta=1.0, lumped=False)
            args.update(kw)
            return th.transient(s, start, 0.0, 0.5, **args).temperature

        plain = run()

        def moves(other):
            assert np.nanmax(np.abs(other - plain)) > 1e-6

        moves(run(theta=0.6))
        moves(run(lumped=True))
        moves(run(steps=8))
        moves(run(growth=1.5))
        moves(run(replace(base, ratio=np.full(e, 0.3))))
        moves(run(replace(base, ratio=np.full(e, 0.3), angle=np.full(e, 40.0))))
        moves(run(replace(base, capacity=np.full(e, 3.0))))
        moves(run(replace(base, source=np.full(e, 1.0))))
        moves(run(replace(base, convections=tuple(replace(c, h=5.0)
                                                  for c in base.convections))))
        moves(run(replace(base, convections=tuple(replace(c, medium=7.0)
                                                  for c in base.convections))))
        moves(run(replace(base, fixed=tuple(replace(c, function=f) for c in base.fixed))))
        moves(run(replace(base, tables=(((0.0, 1.0), (10.0, 3.0)),),
                          table_of=np.zeros(e, dtype=int))))
        tabled = replace(base, tables=(((0.0, 1.0), (10.0, 3.0)),), table_of=np.zeros(e, dtype=int))
        loose = th.transient(tabled, start, 0.0, 0.5, 4, tolerance=1e-1).temperature
        tight = th.transient(tabled, start, 0.0, 0.5, 4, tolerance=1e-12).temperature
        assert np.nanmax(np.abs(loose - tight)) > 1e-9
        few = th.transient(tabled, start, 0.0, 0.5, 4, tolerance=1e-12, max_iterations=1)
        assert np.nanmax(np.abs(few.temperature - tight)) > 1e-9 or not few.converged
