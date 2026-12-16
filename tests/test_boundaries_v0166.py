# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.166 (spec 035, part A, T2 to T4) — the special thermal boundaries in the
engine (``engine/reference/thermal.py`` and ``climate.py``). Against:

* **the joint that insulates** (D4): the contact matrix of a side against
  h [[M, -M], [-M, M]] typed again; the column of two layers against the
  resistances in series (exact at the nodes); h = 0, the layers apart; a
  huge h, the column without a joint; the balance with a contact;
* **the n-factor** (D9; TM 5-852-6, Section 2-4): n = 1 gives the bits; the
  node takes n_t T_a above 0 C and n_f T_a below;
* **h that changes** (D12): a function 1 gives the number without it; a step
  of h against the same transient in two stages; the balance's identity with
  theta = 1/2;
* **the thermosyphon** (D13): always working, the convection; off while the
  air is warmer than its maximum or the ground not warmer than the air by its
  difference; its heat; the steady state refuses it;
* **the surface energy balance** (D15-D22): the FAO-56 Examples 8-10; G at a
  point against Saito and Šimůnek typed again (``_boundaries_035``); its
  linearization exact at its point; with only the convection, a convection;
  the steady column against the root of its equation; the transient and the
  enthalpy with the balance's identity; rule 7.

Mutations (v0.0.166, by hand, each makes a test fail): (1) the contact
without its off-diagonal blocks; (2) the n-factors swapped (n_f above 0 C);
(3) h at the start of the step in the end's matrix (big_h0 for big_h1); (4)
the thermosyphon's rule with the ground colder than the air; (5) psi of the
stable side as 1 / (1 + 10 Ri), as the reference writes it; (6) sigma T^4 in
celsius; (7) the radiation's h without the 273.15 in q0.
"""
from __future__ import annotations

import math

import numpy as np

import _boundaries_035 as ref
from ogr_fem2d.engine import mesh_structured as ms
from ogr_fem2d.engine.reference import climate as cl
from ogr_fem2d.engine.reference import freezing as fz
from ogr_fem2d.engine.reference import loads
from ogr_fem2d.engine.reference import thermal as th
from ogr_fem2d.engine.reference.dynamics import TimeFunction


def _sides(m, side, offset=0):
    out = []
    for e, s in m.boundary_sides[side]:
        el = m.elements[e]
        out.append(tuple(el[i] + offset for i in loads.side_nodes(len(el), s)))
    return out


def two_layers(npe=3, n1=8, n2=4, l1=2.0, l2=1.0, k1=2.0, k2=0.5, h=1.0, width=1.0,
               insulate=True, capacity=2.0e6, **kw):
    """Two rectangles stacked, the upper with its own nodes at y = l1, and the
    contact between them (or the nodes of the upper bottom replaced by the
    lower top's: no joint). Returns (nodes, system, the height of every node,
    the index of the lower face's nodes)."""
    lo = ms.rectangle([0.0, width], list(np.linspace(0.0, l1, n1 + 1)), npe)
    up = ms.rectangle([0.0, width], list(np.linspace(l1, l1 + l2, n2 + 1)), npe)
    off = len(lo.nodes)
    nodes = np.array(list(lo.nodes) + list(up.nodes), dtype=float)
    where = {tuple(np.round(p, 12)): i for i, p in enumerate(lo.nodes)}
    twin = {i + off: where[tuple(np.round(p, 12))] for i, p in enumerate(up.nodes)
            if abs(p[1] - l1) < 1e-12}
    up_el = [tuple(a + off for a in el) for el in up.elements]
    contacts = []
    if insulate:
        for side in _sides(up, "bottom", off):
            contacts.append(th.Contact(tuple(twin[a] for a in side), side, h))
    else:
        up_el = [tuple(twin.get(a, a) for a in el) for el in up_el]
    elements = tuple(lo.elements) + tuple(up_el)
    e1, e2 = len(lo.elements), len(up.elements)
    fixed = ([th.Fixed(i, 0.0) for i in lo.boundary["bottom"]]
             + [th.Fixed(i + off, 10.0) for i in up.boundary["top"]])
    d = dict(nodes=nodes, elements=elements,
             k1=np.array([k1] * e1 + [k2] * e2, dtype=float), ratio=np.ones(e1 + e2),
             angle=np.zeros(e1 + e2), capacity=np.full(e1 + e2, capacity),
             source=np.zeros(e1 + e2), fixed=tuple(fixed), contacts=tuple(contacts))
    d.update(kw)
    lower_face = sorted(twin.values())
    return nodes, th.ThermalSystem(**d), nodes[:, 1], lower_face


# ------------------------------------------------------------------ the joint
class TestTheJoint:
    def test_the_contact_of_a_side_is_its_integral(self):
        xy = np.array([[0.0, 0.0], [0.6, 0.8], [0.0, 0.0], [0.6, 0.8], [1.0, 1.0]])
        system = th.ThermalSystem(nodes=xy, elements=((0, 1, 4), (2, 3, 4)), k1=np.ones(2),
                                  ratio=np.ones(2), angle=np.zeros(2), capacity=np.ones(2),
                                  source=np.zeros(2), contacts=(th.Contact((0, 1), (2, 3), 3.0),))
        got = th.Assembly(system).contact_matrix.toarray()[:4, :4]
        m = 1.0 / 6.0 * np.array([[2.0, 1.0], [1.0, 2.0]])           # the side is 1 m long
        want = 3.0 * np.block([[m, -m], [-m, m]])
        assert np.allclose(got, want, rtol=1e-12, atol=1e-15), got
        assert np.allclose(got.sum(axis=0), 0.0, atol=1e-14)

    def test_two_layers_in_series(self):
        for npe in (3, 6):
            for h in (0.25, 1.0, 4.0):
                nodes, system, y, lower = two_layers(npe=npe, h=h)
                r = th.steady(system)
                want, q = ref.series(y, 0.0, 10.0, 2.0, 2.0, 1.0, 0.5, h)
                # the lower face's nodes are the lower layer's (y = 2 there too)
                upper = np.array([i for i in range(len(y)) if abs(y[i] - 2.0) < 1e-12
                                  and i not in lower])
                want[upper] = 10.0 - q * 1.0 / 0.5
                assert np.max(np.abs(r.temperature - want)) < 1e-9, (npe, h)
                # the heat into the top is q per metre of width
                top = sum(v for i, v in r.reactions.items() if y[i] > 2.5)
                assert abs(top - q) < 1e-9 and abs(sum(r.balance.values())) < 1e-9

    def test_no_conductance_keeps_the_layers_apart(self):
        _n, system, y, lower = two_layers(h=0.0)
        r = th.steady(system)
        low = np.array([y_ <= 2.0 for y_ in y])
        low[[i for i in range(len(y)) if abs(y[i] - 2.0) < 1e-12 and i not in lower]] = False
        assert np.max(np.abs(r.temperature[low])) < 1e-12
        assert np.max(np.abs(r.temperature[~low] - 10.0)) < 1e-12

    def test_a_huge_conductance_is_no_joint(self):
        _n, apart, y, lower = two_layers(h=1.0e9)
        _n2, whole, y2, _l = two_layers(insulate=False)
        a, w = th.steady(apart), th.steady(whole)
        for i in lower:
            assert abs(a.temperature[i] - w.temperature[i]) < 1e-6

    def test_the_balance_with_a_contact(self):
        _n, system, _y, _l = two_layers(h=1.0)
        initial = np.zeros(len(system.nodes))
        r = th.transient(system, initial, 0.0, 30 * 86400.0, steps=10, theta=0.5)
        entered = sum(v for k, v in r.balance.items() if k != "stored")
        assert abs(r.balance["stored"] - entered) < 1e-6 * abs(r.balance["stored"])

    def test_the_conductance_moves_the_number(self):
        a = th.steady(two_layers(h=1.0)[1]).temperature
        b = th.steady(two_layers(h=2.0)[1]).temperature
        assert np.max(np.abs(a - b)) > 0.1


# ------------------------------------------------------------------ the n-factor
def _bar(fixed_top, n=6, **kw):
    m = ms.rectangle([0.0, 0.1], list(np.linspace(0.0, 1.0, n + 1)), 3)
    e = len(m.elements)
    fixed = [th.Fixed(i, 0.0) for i in m.boundary["bottom"]] + [
        fixed_top(i) for i in m.boundary["top"]]
    d = dict(nodes=np.array(m.nodes, dtype=float), elements=tuple(m.elements), k1=np.ones(e),
             ratio=np.ones(e), angle=np.zeros(e), capacity=np.full(e, 1.0e5),
             source=np.zeros(e), fixed=tuple(fixed))
    d.update(kw)
    return m, th.ThermalSystem(**d)


class TestTheNFactor:
    def test_one_gives_the_same_bits(self):
        sine = TimeFunction("harmonic", amplitude=1.0, frequency=1.0 / 1000.0)
        _m, a = _bar(lambda i: th.Fixed(i, 10.0, sine))
        _m, b = _bar(lambda i: th.Fixed(i, 10.0, sine, 1.0, 1.0))
        ra = th.transient(a, np.zeros(len(a.nodes)), 0.0, 1000.0, steps=20)
        rb = th.transient(b, np.zeros(len(b.nodes)), 0.0, 1000.0, steps=20)
        assert np.array_equal(ra.temperature, rb.temperature)

    def test_the_surface_is_n_times_the_air(self):
        sine = TimeFunction("harmonic", amplitude=1.0, frequency=1.0 / 1000.0)
        m, s = _bar(lambda i: th.Fixed(i, 10.0, sine, 0.6, 1.7))
        top = m.boundary["top"][0]
        r = th.transient(s, np.zeros(len(s.nodes)), 0.0, 1000.0, steps=20,
                         probes=(((top,), np.ones(1)),))
        air = 10.0 * np.sin(2.0 * np.pi * np.asarray(r.times) / 1000.0)
        want = np.where(air > 0.0, 1.7 * air, 0.6 * air)
        assert np.allclose(r.history[1:, 0], want[1:], atol=1e-12)
        assert np.any(air[1:] > 0) and np.any(air[1:] < 0)

    def test_the_factors_are_positive(self):
        _m, s = _bar(lambda i: th.Fixed(i, 1.0, None, 0.0, 1.0))
        assert any("n-factors" in p for p in s.problems())


# ------------------------------------------------------------------ h that changes
def _cooled(convection, n=8, **kw):
    m = ms.rectangle([0.0, 0.1], list(np.linspace(0.0, 1.0, n + 1)), 3)
    e = len(m.elements)
    conv = tuple(convection(s) for s in _sides(m, "top"))
    d = dict(nodes=np.array(m.nodes, dtype=float), elements=tuple(m.elements), k1=np.ones(e),
             ratio=np.ones(e), angle=np.zeros(e), capacity=np.full(e, 1.0e4),
             source=np.zeros(e), fixed=tuple(th.Fixed(i, 5.0) for i in m.boundary["bottom"]),
             convections=conv)
    d.update(kw)
    return m, th.ThermalSystem(**d)


class TestAnHThatChanges:
    def test_a_function_of_one_is_no_function(self):
        one = TimeFunction("table", ((0.0, 1.0), (10.0, 1.0)))
        _m, a = _cooled(lambda s: th.Convection(s, 4.0, -10.0))
        _m, b = _cooled(lambda s: th.Convection(s, 4.0, -10.0, None, one))
        for theta in (1.0, 0.5):
            ra = th.transient(a, np.full(len(a.nodes), 5.0), 0.0, 10.0, steps=10, theta=theta)
            rb = th.transient(b, np.full(len(b.nodes), 5.0), 0.0, 10.0, steps=10, theta=theta)
            assert np.allclose(ra.temperature, rb.temperature, rtol=0, atol=1e-11)
        assert np.allclose(th.steady(a).temperature, th.steady(b).temperature, atol=1e-12)

    def test_a_step_of_h_is_two_stages(self):
        step = TimeFunction("table", ((0.0, 0.0), (5.0, 0.0), (6.0, 1.0), (10.0, 1.0)))
        _m, varying = _cooled(lambda s: th.Convection(s, 4.0, -10.0, None, step))
        _m, off = _cooled(lambda s: th.Convection(s, 0.0, -10.0))
        _m, on = _cooled(lambda s: th.Convection(s, 4.0, -10.0))
        t0 = np.full(len(varying.nodes), 5.0)
        r = th.transient(varying, t0, 0.0, 10.0, steps=10, theta=1.0)
        first = th.transient(off, t0, 0.0, 5.0, steps=5, theta=1.0)
        second = th.transient(on, first.temperature, 5.0, 10.0, steps=5, theta=1.0)
        assert np.allclose(r.temperature, second.temperature, rtol=0, atol=1e-12)

    def test_the_balance_with_h_that_changes(self):
        ramp = TimeFunction("table", ((0.0, 0.0), (10.0, 2.0)))
        _m, s = _cooled(lambda s_: th.Convection(s_, 4.0, -10.0, None, ramp))
        r = th.transient(s, np.full(len(s.nodes), 5.0), 0.0, 10.0, steps=7, theta=0.5)
        entered = sum(v for k, v in r.balance.items() if k != "stored")
        assert abs(r.balance["stored"] - entered) < 1e-9 * abs(r.balance["stored"])
        assert r.balance["convection"] < 0.0


# ------------------------------------------------------------------ the thermosyphon
class TestTheThermosyphon:
    def test_always_working_is_a_convection(self):
        _m, plain = _cooled(lambda s: th.Convection(s, 4.0, -10.0))
        _m, device = _cooled(lambda s: th.Convection(s, 4.0, -10.0, device=0),
                             thermosyphons=(th.Thermosyphon(0.0, 0.0),))
        t0 = np.full(len(plain.nodes), 5.0)
        a = th.transient(plain, t0, 0.0, 10.0, steps=10)
        b = th.transient(device, t0, 0.0, 10.0, steps=10)
        assert np.allclose(a.temperature, b.temperature, rtol=0, atol=1e-11)
        assert b.devices[0]["working_steps"] == b.devices[0]["steps"] == 10
        assert abs(b.devices[0]["heat"] - a.balance["convection"]) < 1e-9 * abs(
            a.balance["convection"])

    def test_it_stops_when_the_air_is_warm(self):
        # the air at -10 C for 5 s, then at +2 C: above the maximum of -0.5 C. The rule
        # is read at the start of every step (D13): the step from 5 to 6 s starts with
        # the air at -10 C and works, so 6 of the 10
        air = TimeFunction("table", ((0.0, 1.0), (5.0, 1.0), (5.5, -0.2), (10.0, -0.2)))
        _m, s = _cooled(lambda s_: th.Convection(s_, 4.0, -10.0, air, device=0),
                        thermosyphons=(th.Thermosyphon(-0.5, 1.0),))
        r = th.transient(s, np.full(len(s.nodes), 5.0), 0.0, 10.0, steps=10)
        d = r.devices[0]
        assert d["steps"] == 10 and d["working_steps"] == 6, d
        assert d["heat"] < 0.0                                 # it takes heat out
        entered = sum(v for k, v in r.balance.items() if k != "stored")
        assert abs(r.balance["stored"] - entered) < 1e-9 * abs(r.balance["stored"])

    def test_it_stops_when_the_ground_is_not_warmer_by_its_difference(self):
        _m, s = _cooled(lambda s_: th.Convection(s_, 4.0, -10.0, device=0),
                        thermosyphons=(th.Thermosyphon(0.0, 20.0),))
        r = th.transient(s, np.full(len(s.nodes), 5.0), 0.0, 10.0, steps=10)
        assert r.devices[0]["working_steps"] == 0
        assert np.allclose(r.temperature, 5.0)                 # adiabatic but for the base

    def test_the_steady_state_refuses_it(self):
        _m, s = _cooled(lambda s_: th.Convection(s_, 4.0, -10.0, device=0),
                        thermosyphons=(th.Thermosyphon(0.0, 0.0),))
        try:
            th.steady(s)
        except th.ThermalError as exc:
            assert "thermosyphon" in str(exc)
            return
        raise AssertionError("it did not refuse")


# ------------------------------------------------------------------ the surface balance
CLIMATE = dict(air=10.0, wind=2.0, albedo=0.2, es=0.95, ea=0.75, ca=1200.0, zr=2.0,
               evaporation=1.0e-8)


def climate(**kw):
    c = dict(CLIMATE, **kw)
    solar = c.pop("solar", None)
    out = dict(air=c["air"], wind=c["wind"], albedo=c["albedo"], emissivity_soil=c["es"],
               emissivity_air=c["ea"], air_capacity=c["ca"], reference_height=c["zr"],
               evaporation=c["evaporation"], stability=c.get("stability", "richardson"))
    if solar is None:
        out.update(calculated=True, latitude=65.0, day=180.0, sunshine=0.6)
    else:
        out.update(solar=solar)
    return cl.Climate(**out)


def surface_column(c, n=10, k=1.5, length=10.0, npe=3):
    m = ms.rectangle([0.0, 1.0], list(np.linspace(0.0, length, n + 1)), npe)
    e = len(m.elements)
    return m, th.ThermalSystem(
        nodes=np.array(m.nodes, dtype=float), elements=tuple(m.elements), k1=np.full(e, k),
        ratio=np.ones(e), angle=np.zeros(e), capacity=np.full(e, 2.0e6), source=np.zeros(e),
        fixed=tuple(th.Fixed(i, 2.0) for i in m.boundary["bottom"]),
        surfaces=tuple(th.SurfaceSide(s, 0) for s in _sides(m, "top")), climates=(c,))


class TestTheFAO56:
    def test_its_examples(self):
        ra, ws = cl.extraterrestrial(-20.0, 246)
        assert round(ra, 1) == 32.2 and round(ws, 3) == 1.527                 # Example 8
        assert round(cl.daylight_hours(-20.0, 246), 1) == 11.7                 # Example 9
        lat = -(22.0 + 54.0 / 60.0)
        assert round(cl.extraterrestrial(lat, 135)[0], 1) == 25.1               # Example 10
        assert round(cl.daylight_hours(lat, 135), 1) == 10.9
        rs = cl.angstrom(lat, 135, (220.0 / 31.0) / cl.daylight_hours(lat, 135))
        assert round(rs, 1) == 14.5

    def test_against_the_equations_typed_again(self):
        for lat, day in ((-20.0, 246), (45.0, 30), (65.0, 180), (10.0, 300)):
            assert abs(cl.extraterrestrial(lat, day)[0] - ref.fao_ra(lat, day)) < 1e-12
            assert abs(cl.daylight_hours(lat, day) - ref.fao_n(lat, day)) < 1e-12

    def test_the_polar_night(self):
        assert cl.extraterrestrial(70.0, 355) == (0.0, 0.0)


class TestTheBalanceAtAPoint:
    def test_against_saito_and_simunek_typed_again(self):
        for stab in ("richardson", "neutral"):
            c = climate(solar=200.0, stability=stab)
            for ts in (-20.0, 5.0, 10.0, 15.0, 35.0):
                got = cl.flux(c, 0.0, ts)
                want = ref.ground_flux(ts, solar=200.0, stability=stab, **CLIMATE)
                assert abs(got - want) < 1e-10 * max(1.0, abs(want)), (stab, ts, got, want)

    def test_the_linearization_is_exact_at_its_point(self):
        c = climate()
        for mean in (-15.0, 3.0, 22.0):
            h, q0 = cl.linear(c, 3600.0, mean)
            assert abs(q0 - h * mean - cl.flux(c, 3600.0, mean)) < 1e-9
            assert h > 0.0

    def test_no_wind_no_sensible_heat(self):
        c = climate(wind=0.0, solar=100.0)
        assert cl.parts(c, 0.0, 30.0)["sensible"] == 0.0


class TestTheBalanceInTheSolvers:
    def test_only_the_convection_is_a_convection(self):
        c = climate(solar=0.0, albedo=1.0, es=0.0, evaporation=0.0, stability="neutral")
        m, s = surface_column(c)
        r = th.steady(s, tolerance=1e-12, max_iterations=100)
        h = 1200.0 / cl.neutral_resistance(c, 2.0)
        conv = th.ThermalSystem(**{**s.__dict__, "surfaces": (), "climates": (),
                                   "convections": tuple(th.Convection(x, h, 10.0)
                                                        for x in _sides(m, "top"))})
        assert np.allclose(r.temperature, th.steady(conv).temperature, rtol=0, atol=1e-10)

    def test_the_steady_column_is_the_root(self):
        for stab in ("richardson", "neutral"):
            m, s = surface_column(climate(stability=stab))
            r = th.steady(s, tolerance=1e-10, max_iterations=300)
            assert r.converged
            ts = ref.steady_surface(1.5, 10.0, 2.0, solar=cl.solar(climate(), 0.0),
                                    stability=stab, **CLIMATE)
            top = r.temperature[m.boundary["top"]]
            assert np.max(np.abs(top - ts)) < 1e-7, (stab, top, ts)
            assert abs(r.balance["surface"] + r.balance["fixed"]) < 1e-8
        # the case 091 of the comprobaciones
        assert abs(ts - 17.9233977351) < 1e-9

    def test_the_transient_keeps_its_balance(self):
        m, s = surface_column(climate())
        for theta, lumped in ((1.0, False), (0.5, True)):
            r = th.transient(s, np.full(len(s.nodes), 2.0), 0.0, 5 * 86400.0, steps=10,
                             theta=theta, lumped=lumped, tolerance=1e-9)
            assert r.converged
            entered = sum(v for k, v in r.balance.items() if k != "stored")
            assert abs(r.balance["stored"] - entered) < 1e-6 * abs(r.balance["stored"])
            assert r.balance["surface"] > 0.0                  # a warm summer day

    def test_with_the_water_that_freezes(self):
        water = fz.Water(porosity=0.4, content=0.3,
                         curve=fz.Curve(kind="linear", liquidus=0.0, solidus=-1.0))
        m, s = surface_column(climate(air=-15.0, solar=20.0))
        e = len(s.elements)
        s = th.ThermalSystem(**{**s.__dict__, "water_of": np.zeros(e, dtype=int),
                                "waters": (water,)})
        r = th.transient(s, np.full(len(s.nodes), 2.0), 0.0, 20 * 86400.0, steps=20,
                         theta=1.0, lumped=True, tolerance=1e-7)
        assert r.converged and r.enthalpy
        entered = sum(v for k, v in r.balance.items() if k not in ("stored", "latent"))
        assert abs(r.balance["stored"] - entered) < 1e-4 * abs(r.balance["stored"])
        assert r.balance["surface"] < 0.0
        assert np.min(r.temperature[m.boundary["top"]]) < 0.0

    def test_every_datum_moves_the_number(self):
        base = th.steady(surface_column(climate())[1], tolerance=1e-10, max_iterations=300)
        for change in (dict(albedo=0.5), dict(es=0.8), dict(ea=0.6), dict(ca=900.0),
                       dict(zr=10.0), dict(wind=4.0), dict(evaporation=0.0),
                       dict(stability="neutral"), dict(air=12.0)):
            other = th.steady(surface_column(climate(**change))[1], tolerance=1e-10,
                              max_iterations=300)
            assert np.max(np.abs(other.temperature - base.temperature)) > 1e-3, change
