# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.162 (spec 034, part A, T2 and T3) — the heat the water carries, in the
engine (``engine/reference/thermal.py``). Against:

* **the definition, at an element** (rule 8): the advection matrix of a
  three-node triangle against int N_i rho_w c_w q . grad N_j dA typed again
  (``tests/_advection_034.py``); for a six-node triangle and in axisymmetry,
  a linear field T = a x + b y, which every element holds exactly:
  K_adv T = rho_w c_w (q . grad T) int N_i dV;
* **closed forms** (``tests/_advection_034.py``): the steady column of
  Bredehoeft and Papadopulos (Kurylyk et al. 2014, Eqs. 21-28) with the flow
  up and down; the transient to 150 days of case 088 against it, at the
  tolerance of the prototype; the thaw with advection of case 089 (NCZ with
  the matrix not symmetric) against Lunardini (Kurylyk et al. 2014, Eq. 33)
  and against the prototype of one dimension (comprobaciones/adveccion.txt);
* **identities**: a uniform field does not change whatever q (K_adv 1 = 0);
  q = 0 gives the bits of no advection; q across the gradient gives the
  conduction (the straight line); the balance with the advection, an
  identity of the rows (to the rounding without ice, to the tolerance with
  it);
* **the cell Peclet number** (D9): its value on a grid, and the warning only
  past 1;
* **rule 7**: the velocity moves the number.

Mutations (v0.0.162, by hand, each makes a test fail): (1) the advection
matrix transposed (rows by grad N, columns by N); (2) its sign changed (the
convention of Zienkiewicz and Taylor taken as it is printed); (3) without
rho_w (c_w alone); (4) the balance's advection with + 1^T K_adv T; (5) the
Peclet number without the 2; (6) the velocity left out of the enthalpy
transient (constant_k without it).
"""
from __future__ import annotations

import math

import numpy as np

import _advection_034 as ref
from ogr_fem2d.engine import mesh_structured as ms
from ogr_fem2d.engine.reference import freezing as fz
from ogr_fem2d.engine.reference import thermal as th
from ogr_fem2d.engine.reference.dynamics import element_masses

C = fz.Constants()
RCW = C.water_density * C.water_heat


def column(n_el, length, q=(0.0, 0.0), k=0.01, width=0.02, columns=1, npe=3, top=None,
           bottom=None, capacity=2.5e6, constants=C, water=None, **kw):
    m = ms.rectangle(list(np.linspace(0.0, width, columns + 1)),
                     list(np.linspace(0.0, length, n_el + 1)), npe)
    e = len(m.elements)
    fixed = []
    if top is not None:
        fixed += [th.Fixed(i, top) for i in m.boundary["top"]]
    if bottom is not None:
        fixed += [th.Fixed(i, bottom) for i in m.boundary["bottom"]]
    pts = th.integration_points(m.nodes, m.elements)
    velocity = None if q is None else tuple(np.tile(np.asarray(q, float), (len(p), 1))
                                            for p in pts)
    d = dict(nodes=np.array(m.nodes, dtype=float), elements=tuple(m.elements),
             k1=np.full(e, float(k)), ratio=np.ones(e), angle=np.zeros(e),
             capacity=np.full(e, float(capacity)), source=np.zeros(e), fixed=tuple(fixed),
             velocity=velocity, constants=constants)
    if water is not None:
        d.update(water_of=np.zeros(e, dtype=int), waters=(water,))
    d.update(kw)
    return m, th.ThermalSystem(**d)


def _linear_field(npe, axisymmetric):
    m = ms.rectangle([0.5, 0.8, 1.3], [0.0, 0.4, 1.0], npe)
    xy = np.array(m.nodes, dtype=float)
    q = np.array([2.0e-7, 5.0e-7])
    pts = th.integration_points(xy, m.elements)
    e = len(m.elements)
    system = th.ThermalSystem(nodes=xy, elements=tuple(m.elements), k1=np.ones(e),
                              ratio=np.ones(e), angle=np.zeros(e), capacity=np.ones(e),
                              source=np.zeros(e), axisymmetric=axisymmetric,
                              velocity=tuple(np.tile(q, (len(p), 1)) for p in pts))
    asm = th.Assembly(system)
    a, b = 3.0, -2.0
    t = a * xy[:, 0] + b * xy[:, 1]
    got = asm.advection_matrix @ t
    # int N_i dV: the row sums of the consistent mass of density 1
    vol = np.zeros(len(xy))
    for el in m.elements:
        mm = element_masses(xy, np.array([el]), np.ones(1), axisymmetric, False)[0]
        np.add.at(vol, list(el), mm.sum(axis=1))
    want = RCW * (q[0] * a + q[1] * b) * vol
    assert np.allclose(got, want, rtol=1e-10, atol=1e-12 * np.abs(want).max())
    assert np.allclose(asm.advection_matrix @ np.ones(len(xy)), 0.0,
                       atol=1e-12 * np.abs(want).max())       # a uniform field
    return got


# ------------------------------------------------------------------ the matrix
class TestTheMatrix:
    def test_the_matrix_of_a_triangle_is_its_integral(self):
        xy = np.array([[0.0, 0.0], [0.7, 0.1], [0.2, 0.5]])
        q = np.array([3.0e-7, -1.2e-7])
        pts = th.integration_points(xy, [(0, 1, 2)])
        system = th.ThermalSystem(nodes=xy, elements=((0, 1, 2),), k1=np.ones(1), ratio=np.ones(1),
                                  angle=np.zeros(1), capacity=np.ones(1), source=np.zeros(1),
                                  velocity=(np.tile(q, (len(pts[0]), 1)),))
        got = th.Assembly(system).advection_matrix.toarray()
        want = ref.triangle_advection(xy, q, RCW)
        assert np.allclose(got, want, rtol=1e-12, atol=1e-18), (got, want)
        assert not np.allclose(got, got.T)                       # not symmetric (Z&T, p. 52)


    def test_a_linear_field_in_every_element(self):
        for npe in (3, 6):
            for axi in (False, True):
                _linear_field(npe, axi)


# ------------------------------------------------------------------ steady
class TestTheSteadyState:
    def test_the_steady_column_of_bredehoeft_and_papadopulos(self):
        q = 1.0e-6 * 0.01 / 0.3
        cw = 4186.0
        consts = fz.Constants(water_heat=cw)
        number = 1000.0 * cw * q * 0.3 / 0.01
        for sign, top, bottom in ((1.0, 1.0, 0.0), (-1.0, 1.0, 0.0)):
            m, system = column(30, 0.3, q=(0.0, sign * q), top=top, bottom=bottom, columns=2,
                               constants=consts)
            r = th.steady(system)
            y = np.array(m.nodes)[:, 1]
            if sign > 0:            # up: the water enters at the base
                want = ref.column_steady(y, 0.3, bottom, top, number)
            else:
                want = ref.column_steady(0.3 - y, 0.3, top, bottom, number)
            err = float(np.max(np.abs(r.temperature - want)))
            # the prototype: 5.4e-4 C with 30 linear elements (comprobaciones/adveccion.txt)
            assert err < 1.0e-3, (sign, err)
            mid = float(np.interp(0.15, y[m.boundary["left"]], r.temperature[m.boundary["left"]]))
            assert abs(mid - (0.109779 if sign > 0 else 0.890221)) < 2e-3
            # the balance: the identity of the rows
            b = r.balance
            total = b["fixed"] + b["convection"] + b["flux"] + b["source"] + b["advection"]
            assert abs(total) < 1e-12 * abs(b["advection"]), b
            # with the flow up the water brings 0 C and takes 1 C away: it carries heat out
            assert b["advection"] < 0.0 if sign > 0 else b["advection"] > 0.0


    def test_no_velocity_and_zero_velocity_give_the_same_bits(self):
        _m, a = column(10, 0.3, q=None, top=1.0, bottom=0.0)
        _m, b = column(10, 0.3, q=(0.0, 0.0), top=1.0, bottom=0.0)
        ra, rb = th.steady(a), th.steady(b)
        assert np.array_equal(ra.temperature, rb.temperature)
        t0 = np.zeros(len(a.nodes))
        ta = th.transient(a, t0, 0.0, 1.0e6, steps=5, lumped=True)
        tb = th.transient(b, t0, 0.0, 1.0e6, steps=5, lumped=True)
        assert np.array_equal(ta.temperature, tb.temperature)
        assert "advection" not in ra.balance and rb.balance["advection"] == 0.0
        assert ra.peclet is None and rb.peclet[0] == 0.0


    def test_a_flow_across_the_gradient_is_the_conduction(self):
        m, system = column(30, 0.3, q=(3.3e-8, 0.0), top=1.0, bottom=0.0, columns=2)
        r = th.steady(system)
        y = np.array(m.nodes)[:, 1]
        assert np.allclose(r.temperature, y / 0.3, atol=1e-12)


    def test_the_velocity_moves_the_number(self):
        _m, a = column(30, 0.3, q=(0.0, 0.0), top=1.0, bottom=0.0)
        _m, b = column(30, 0.3, q=(0.0, 3.3e-8), top=1.0, bottom=0.0)
        assert np.max(np.abs(th.steady(a).temperature - th.steady(b).temperature)) > 0.1


# ------------------------------------------------------------------ transient
class TestTheTransient:
    def test_the_transient_of_case_088_reaches_the_steady_state(self):
        q = 1.0e-6 * 0.01 / 0.3
        consts = fz.Constants(water_heat=4186.0)
        number = 1000.0 * 4186.0 * q * 0.3 / 0.01
        m, system = column(30, 0.3, q=(0.0, -q), top=1.0, bottom=0.0, columns=2, constants=consts)
        r = th.transient(system, np.zeros(len(system.nodes)), 0.0, 150 * 86400.0, steps=150,
                         lumped=True)
        y = np.array(m.nodes)[:, 1]
        want = ref.column_steady(0.3 - y, 0.3, 1.0, 0.0, number)
        # the prototype: 0.0001-0.0006 C (comprobaciones/adveccion.txt)
        assert float(np.max(np.abs(r.temperature - want))) < 2e-3
        b = r.balance
        total = b["fixed"] + b["convection"] + b["flux"] + b["source"] + b["advection"]
        assert abs(b["stored"] - total) < 1e-9 * abs(b["stored"]), b


    def test_the_consistent_capacity_takes_the_advection_too(self):
        q = 1.0e-6 * 0.01 / 0.3
        m, system = column(30, 0.3, q=(0.0, q), top=1.0, bottom=0.0)
        r = th.transient(system, np.zeros(len(system.nodes)), 0.0, 150 * 86400.0, steps=150,
                         theta=0.5, lumped=False)
        b = r.balance
        total = b["fixed"] + b["convection"] + b["flux"] + b["source"] + b["advection"]
        assert abs(b["stored"] - total) < 1e-9 * abs(b["stored"]), b
        assert r.temperature[m.boundary["left"]][15] < 0.2        # near the 0.11 C of the flow up


# ------------------------------------------------------------------ with ice
class TestWithIce:
    def test_the_thaw_with_advection_of_case_089(self):
        """NCZ with the matrix not symmetric: the front of the latent heat at 20
        days within 1 % of Lunardini and at the prototype's 0.25206 m; the front
        of T = 0 at the prototype's (the nodes are 5 mm apart)."""
        k, cap, q, theta, lf, cw = 1.839, 3.201e6, 3.17e-6, 0.5, 334000.0, 4182.0
        consts = fz.Constants(latent_heat=lf, water_heat=cw)
        water = fz.Water(porosity=0.5, content=theta, dry_density=0.0,
                         curve=fz.Curve(fz.LINEAR, 0.0, -0.0005), latent=True)
        m, system = column(400, 2.0, q=(0.0, -q), k=k, width=0.01, capacity=cap, constants=consts,
                           water=water, top=1.0, bottom=-0.001)
        y = np.array(m.nodes)[:, 1]
        t = np.full(len(y), -0.001)
        r = th.transient(system, t, 0.0, 20 * 86400.0, steps=80, lumped=True, tolerance=1e-6)
        assert r.converged and r.enthalpy
        latent = r.balance["latent"] / (1000.0 * lf * theta * 0.01)      # per metre: width 0.01
        x = ref.lunardini_front(20 * 86400.0, k, cap, 1000.0, cw, q, theta, lf, 1.0)
        assert abs(x - 0.253599) < 1e-6
        assert abs(latent - x) / x < 0.01, (latent, x)
        assert abs(latent - 0.25206) < 2e-4, latent                    # the prototype
        left = m.boundary["left"]
        order = np.argsort(-y[left])
        depth, temp = 2.0 - y[left][order], r.temperature[left][order]
        j = int(np.argmax(temp < 0.0))
        front = depth[j - 1] + (depth[j] - depth[j - 1]) * temp[j - 1] / (temp[j - 1] - temp[j])
        # the prototype with 400 elements: 0.24999 m, 3.6 mm from Lunardini (the front of
        # T = 0 keeps to the nodes, 5 mm apart)
        assert abs(front - x) < 4e-3 and abs(front - 0.24999) < 2e-4, (front, x)
        b = r.balance
        total = b["fixed"] + b["convection"] + b["flux"] + b["source"] + b["advection"]
        assert abs(b["stored"] - total) < 1e-4 * abs(b["stored"]), b


# ------------------------------------------------------------------ Peclet
class TestThePeclet:
    def test_the_cell_peclet_number_and_its_warning(self):
        k, h = 0.01, 0.01
        for p, warned in ((0.5, False), (3.0, True)):
            q = 2 * k * p / (RCW * h)
            _m, system = column(30, 0.3, q=(0.0, q), k=k, top=1.0, bottom=0.0)
            values, _c = th.peclet(system)
            assert np.allclose(values, p, rtol=1e-12)
            r = th.steady(system)
            assert math.isclose(r.peclet[0], p, rel_tol=1e-12)
            said = any("Peclet" in w for w in r.warnings)
            assert said == warned and (r.peclet[2] == 30 * 2 if warned else r.peclet[2] == 0)
        # the least conductivity: k2/k1 below 1 counts
        _m, system = column(30, 0.3, q=(0.0, 2 * k * 0.5 / (RCW * h)), k=k, top=1.0, bottom=0.0,
                            ratio=np.full(60, 0.5))
        assert np.allclose(th.peclet(system)[0], 1.0)


    def test_a_velocity_of_the_wrong_shape_is_refused(self):
        _m, system = column(3, 0.3, q=(0.0, 1e-8), top=1.0, bottom=0.0)
        bad = th.ThermalSystem(**{**system.__dict__, "velocity": system.velocity[:-1]})
        try:
            th.Assembly(bad)
        except th.ThermalError as exc:
            assert "velocity" in str(exc)
        else:
            raise AssertionError("refused")
