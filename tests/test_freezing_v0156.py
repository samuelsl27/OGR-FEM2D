# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.156 (spec 033, part A, T2 and T3) — the water that freezes, in the
engine: the laws at a point (``engine/reference/freezing.py``) and the
transient in enthalpy by NCZ (``engine/reference/thermal.py``). Against:

* **the sources, at a point** (rule 8): each curve and its derivative by
  finite differences; dh/dT = C_a; the capacity by components against the
  TM 5-852-6 (C_u = gamma_d (c + w), C_f = gamma_d (c + 0.5 w)); Johansen's and
  Côté and Konrad's conductivities against their forms typed again in
  ``tests/_freezing_033.py`` (Dai et al. 2019; Côté and Konrad 2004;
  Boulanger-Martel et al. 2018), unfrozen and frozen, and their limits;
* **closed forms** (``tests/_freezing_033.py``): Neumann (the thawing of
  case 084, and Tubini's freezing of pure water with steps of an hour and of
  a day: the front within one element) and Lunardini;
* **identities**: without water, the same bits as spec 029; with water but
  the capacity constant and no latent heat, the 029 lumped with theta = 1;
  the balance with the latent heat; the steady state, the same with and
  without the latent heat; the column of Q4 equal to the prototype of one
  dimension (comprobaciones/cambio_de_fase.txt);
* **rule 7**: every option moves the number.

Mutations (v0.0.156, by hand, each makes a test fail): (1) the sign of Q in
the outer iteration as Tubini et al. print it (A + Q); (2) the start of the
outer iteration at T_n and not min(T_n, T*); (3) the latent heat without
theta; (4) the ice capacity c_w for c_i; (5) Johansen's frozen K_e as the
unfrozen one; (6) Côté and Konrad's k_dry with 10^(+eta n); (7) the frozen
k_sat without the unfrozen water; (8) the lumped weights of a T6 taken as
the row sums (zero at its corners).
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

import _freezing_033 as ref
from ogr_fem2d.engine import mesh_structured as ms
from ogr_fem2d.engine.reference import freezing as fz
from ogr_fem2d.engine.reference import thermal as th

C = fz.Constants()
RHO_W, L, CW, CI = C.water_density, C.latent_heat, C.water_heat, C.ice_heat


def column(n_el, length, k=1.5, nodes_per_element=4, width=0.1, water=None, capacity=0.0,
           top=None, bottom=None, **kw):
    """A column of ``n_el`` elements over y in [0, length]; temperatures at the
    top and the bottom; the sides adiabatic."""
    m = ms.rectangle([0.0, width], list(np.linspace(0.0, length, n_el + 1)), nodes_per_element)
    e = len(m.elements)
    fixed = []
    if top is not None:
        fixed += [th.Fixed(i, top) for i in m.boundary["top"]]
    if bottom is not None:
        fixed += [th.Fixed(i, bottom) for i in m.boundary["bottom"]]
    d = dict(nodes=np.array(m.nodes, dtype=float), elements=tuple(m.elements),
             k1=np.full(e, float(k)), ratio=np.ones(e), angle=np.zeros(e),
             capacity=np.full(e, float(capacity)), source=np.zeros(e), fixed=tuple(fixed))
    if water is not None:
        d.update(water_of=np.zeros(e, dtype=int), waters=(water,))
    d.update(kw)
    return m, th.ThermalSystem(**d)


def pure_water(content=0.999, latent=True, solidus=-0.001, components=True, law=None):
    return fz.Water(porosity=max(content, 0.99999), content=content, dry_density=0.0,
                    curve=fz.Curve(fz.LINEAR, 0.0, solidus), latent=latent,
                    solid_heat=0.0 if components else None, law=law)


def front_depth(depth, temperature, tm=0.0):
    """The first crossing of tm going down from the top."""
    order = np.argsort(depth)
    z, t = depth[order], temperature[order]
    side = (t - tm) * np.sign(t[0] - tm)
    j = int(np.argmax(side < 0.0))
    return z[j - 1] + (z[j] - z[j - 1]) * (t[j - 1] - tm) / (t[j - 1] - t[j])


# ------------------------------------------------------------------ the laws at a point
class TestTheCurves:
    CURVES = (fz.Curve(fz.LINEAR, 0.0, -1.5, residual=0.2),
              fz.Curve(fz.EXPONENTIAL, -0.1, width=0.8, residual=0.05),
              fz.Curve(fz.TABLE, table=((-3.0, 0.1), (-1.0, 0.3), (-0.2, 0.9), (0.0, 1.0))))

    def test_the_derivative_is_the_slope(self):
        t = np.linspace(-4.0, 1.0, 1001) + 1e-4            # away from the corners
        h = 1e-6
        for c in self.CURVES:
            fd = (c.fraction(t + h) - c.fraction(t - h)) / (2 * h)
            corner = np.zeros_like(t, dtype=bool)
            for knot in ([c.solidus, c.liquidus] if c.kind == fz.LINEAR else
                         [c.liquidus] if c.kind == fz.EXPONENTIAL else
                         [p[0] for p in c.table]):
                corner |= np.abs(t - knot) < 2 * h
            assert np.max(np.abs(fd - c.slope(t))[~corner]) < 1e-6, c.kind

    def test_the_fraction_stays_between_the_residual_and_one(self):
        t = np.linspace(-20.0, 5.0, 501)
        for c in self.CURVES:
            f = c.fraction(t)
            low = c.residual if c.kind != fz.TABLE else c.table[0][1]
            assert np.all(f >= low - 1e-15) and np.all(f <= 1.0)
            assert np.all(np.diff(f) >= -1e-15)                # not decreasing
            assert c.fraction(5.0) == 1.0

    def test_the_exponential_is_that_of_mckenzie(self):
        c = fz.Curve(fz.EXPONENTIAL, 0.0, width=0.5, residual=0.1)
        # Eq. (9): S_w = (1 - S_wres) exp[-((T - T_L)/w)^2] + S_wres
        assert math.isclose(float(c.fraction(-0.5)), 0.9 * math.exp(-1.0) + 0.1)
        # the maximum of its slope at T_f - w / sqrt 2: a candidate of T*
        assert np.any(np.isclose(c.candidates(), -0.5 / math.sqrt(2.0)))

    def test_bad_curves_are_said(self):
        assert fz.Curve(fz.LINEAR, 0.0, 0.0).problems()
        assert fz.Curve(fz.EXPONENTIAL, 0.0, width=0.0).problems()
        assert fz.Curve(fz.TABLE, table=((0.0, 1.0), (-1.0, 0.5))).problems()
        assert fz.Curve(fz.TABLE, table=((-1.0, 0.8), (0.0, 0.5))).problems()
        assert fz.Curve(fz.LINEAR, 0.0, -1.0, residual=1.0).problems()
        assert not fz.Curve(fz.LINEAR, 0.0, -1.0).problems()


class TestTheEnthalpy:
    WATERS = (fz.Water(0.4, 0.35, 1600.0, fz.Curve(fz.LINEAR, 0.0, -2.0, residual=0.1),
                       solid_heat=800.0),
              fz.Water(0.4, 0.35, 1600.0, fz.Curve(fz.EXPONENTIAL, -0.2, width=0.7)),
              fz.Water(0.4, 0.3, 1500.0, fz.Curve(fz.EXPONENTIAL, 0.0, width=1.0),
                       latent=False, solid_heat=700.0))

    def test_the_apparent_capacity_is_its_derivative(self):
        t = np.linspace(-6.0, 3.0, 901) + 3e-4
        h = 1e-6
        for w in self.WATERS:
            fd = (w.enthalpy(t + h, 2.0e6, C) - w.enthalpy(t - h, 2.0e6, C)) / (2 * h)
            near = np.abs(t - w.curve.liquidus) < 1e-5
            if w.curve.kind == fz.LINEAR:
                near |= np.abs(t - w.curve.solidus) < 1e-5
            assert np.max(np.abs(fd - w.apparent(t, 2.0e6, C))[~near]
                          / np.abs(w.apparent(t, 2.0e6, C))[~near]) < 1e-5

    def test_the_capacity_by_components_is_that_of_the_tm(self):
        """TM 5-852-6, Eqs. (2-1)-(2-2), with c the heat of the solids over that of
        water and w = rho_w theta / rho_d: C_u = rho_d c_w (c + w), C_f = rho_d c_w (c
        + 0.5 w) (its c_i/c_w)."""
        c = replace(C, ice_heat=0.5 * CW)
        rho_d, theta, rel = 1800.0, 0.27, 0.17
        w = fz.Water(0.33, theta, rho_d, fz.Curve(fz.LINEAR, 0.0, -1.0), solid_heat=rel * CW)
        gw = RHO_W * theta / rho_d
        assert math.isclose(float(w.capacity(1.0, 0.0, c)), rho_d * CW * (rel + gw))
        assert math.isclose(float(w.capacity(-2.0, 0.0, c)), rho_d * CW * (rel + 0.5 * gw))

    def test_the_latent_heat_is_rho_w_l_theta(self):
        """The jump of h across the change: (TM: L = 144 gamma_d w, the same with
        mass units) plus the sensible part."""
        w = fz.Water(0.4, 0.3, 1600.0, fz.Curve(fz.LINEAR, 0.0, -1e-6), solid_heat=0.0)
        jump = float(w.enthalpy(1e-9, 0.0, C) - w.enthalpy(-2e-6, 0.0, C))
        assert math.isclose(jump, RHO_W * L * 0.3, rel_tol=1e-6)
        assert float(w.latent_part(1.0, C)) == RHO_W * L * 0.3
        assert float(replace(w, latent=False).latent_part(1.0, C)) == 0.0

    def test_without_water_the_enthalpy_is_that_of_spec_029(self):
        w = fz.Water(0.4, 0.0, 1600.0, fz.Curve(fz.LINEAR, 0.0, -1.0))
        t = np.linspace(-5, 5, 11)
        assert np.allclose(w.enthalpy(t, 2.5e6, C), 2.5e6 * (t - fz.T_REF), rtol=0, atol=1e-6)


class TestTheConductivities:
    def test_johansen_against_its_form(self):
        for coarse in (True, False):
            for natural in (True, False):
                law = fz.Law(fz.JOHANSEN, 3.0, fz.COARSE if coarse else fz.FINE,
                             fz.NATURAL if natural else fz.CRUSHED)
                for theta in (0.02, 0.1, 0.25, 0.4):
                    w = fz.Water(0.4, theta, 1600.0, fz.Curve(fz.LINEAR, 0.0, -2.0,
                                                              residual=0.25), law=law)
                    for t in (5.0, -1.0, -3.0):
                        f = float(w.fraction(t))
                        exp = ref.johansen(3.0, 0.4, theta, 1600.0, theta * f, f < 1.0,
                                           coarse, natural)
                        assert math.isclose(float(w.conductivity(t, C)), exp, rel_tol=1e-12)

    def test_cote_konrad_with_the_sand_of_thm_11(self):
        """Fairbanks sand of the sheet (Table 11.1): k_s 5.3, kappa 4.6 / 1.7, chi
        0.75, eta 1.2, n 0.29. Frozen, the whole form of Côté and Konrad (2005), with
        the 9 % of the water that freezes (spec 033, ampliación, D25)."""
        law = fz.Law(fz.COTE_KONRAD, 5.3, kappa_unfrozen=4.6, kappa_frozen=1.7, chi=0.75,
                     eta=1.2)
        for s in (0.0, 0.1, 0.5, 0.9, 1.0):
            w = fz.Water(0.29, 0.29 * s, 1900.0, fz.Curve(fz.LINEAR, 0.0, -3.0), law=law)
            for t in (20.0, -5.0):
                f = float(w.fraction(t))
                exp = ref.cote_konrad_2005(5.3, 0.29, 0.29 * s, 0.29 * s * f, f < 1.0, 4.6,
                                           1.7, 0.75, 1.2)
                assert math.isclose(float(w.conductivity(t, C)), exp, rel_tol=1e-12)

    def test_the_limits(self):
        law = fz.Law(fz.COTE_KONRAD, 2.8, kappa_unfrozen=1.9, kappa_frozen=0.85, chi=0.75,
                     eta=1.2)
        dry = fz.Water(0.42, 0.0, 1500.0, fz.Curve(fz.LINEAR, 0.0, -3.0), law=law)
        assert math.isclose(float(dry.conductivity(20.0, C)), 0.75 * 10 ** (-1.2 * 0.42))
        wet = replace(dry, content=0.42)
        assert math.isclose(float(wet.conductivity(20.0, C)), 2.8 ** 0.58 * 0.6 ** 0.42)
        # all frozen, no unfrozen water: the solids and the ice, with the porosity of the
        # soil whose water grew 9 % (Côté and Konrad 2005, Eq. 17; D25)
        ice = replace(wet, curve=fz.Curve(fz.LINEAR, 0.0, -3.0, residual=0.0))
        n_f = 1.09 * 0.42 / (1 + 0.09 * 0.42)
        assert math.isclose(float(ice.conductivity(-5.0, C)), 2.8 ** (1 - n_f) * 2.24 ** n_f)

    def test_bad_laws_are_said(self):
        assert fz.Law(fz.JOHANSEN, None).problems()
        assert fz.Law(fz.COTE_KONRAD, 2.0, kappa_unfrozen=1.0).problems()
        w = fz.Water(0.4, 0.5, 1600.0, fz.Curve(fz.LINEAR, 0.0, -1.0))
        assert any("above the porosity" in p for p in w.problems())
        natural = fz.Water(0.4, 0.2, 0.0, fz.Curve(fz.LINEAR, 0.0, -1.0),
                           law=fz.Law(fz.JOHANSEN, 3.0))
        assert any("dry density" in p for p in natural.problems())


# ------------------------------------------------------------------ the engine
class TestTheIdentities:
    def test_without_water_the_same_bits(self):
        m, plain = column(20, 1.0, capacity=2.0e6, top=10.0, bottom=0.0)
        init = np.zeros(len(m.nodes))
        a = th.transient(plain, init, 0.0, 3600.0 * 10, 5, 1.0, 0.5, True)
        b = th.transient(replace(plain, water_of=np.full(len(m.elements), -1)), init, 0.0,
                         3600.0 * 10, 5, 1.0, 0.5, True)
        assert np.array_equal(a.temperature, b.temperature, equal_nan=True)
        assert not a.enthalpy and not b.enthalpy

    def test_constant_capacity_and_no_latent_heat_is_spec_029(self):
        """H - H0 = M_c (T - T0): the 029 lumped with theta = 1 (plan)."""
        for npe in (4, 8, 3, 6):
            water = fz.Water(0.3, 0.2, 1700.0, fz.Curve(fz.LINEAR, 0.0, -1.0), latent=False)
            m, wet = column(12, 1.0, nodes_per_element=npe, capacity=2.0e6, top=5.0,
                            bottom=-5.0, water=water)
            _m, dry = column(12, 1.0, nodes_per_element=npe, capacity=2.0e6, top=5.0,
                             bottom=-5.0)
            init = np.full(len(m.nodes), -5.0)
            a = th.transient(wet, init, 0.0, 86400.0, 6, 1.0, 1.0, True, tolerance=1e-9)
            b = th.transient(dry, init, 0.0, 86400.0, 6, 1.0, 1.0, True)
            assert a.enthalpy and a.converged
            assert np.max(np.abs(a.temperature - b.temperature)) < 1e-8, npe

    def test_the_balance_with_the_latent_heat(self):
        m, s = column(100, 2.0, top=-6.0, bottom=4.0, capacity=690030.0,
                      water=fz.Water(0.4, 0.336, 1680.0,
                                     fz.Curve(fz.LINEAR, 0.0, -1.0, residual=0.391)))
        r = th.transient(s, np.full(len(m.nodes), 4.0), 0.0, 86400.0, 12, 1.0, 1.0, True,
                         tolerance=1e-7)
        b = r.balance
        entered = b["fixed"] + b["convection"] + b["flux"] + b["source"]
        assert r.converged and b["latent"] < 0.0                  # it froze: latent heat out
        assert abs(b["stored"] - entered) < 1e-6 * abs(b["stored"])
        assert abs(b["latent"]) > 0.3 * abs(b["stored"])

    def test_the_steady_state_does_not_see_the_latent_heat(self):
        law = fz.Law(fz.COTE_KONRAD, 3.0, kappa_unfrozen=3.55, kappa_frozen=0.95, chi=0.75,
                     eta=1.2)
        water = fz.Water(0.4, 0.3, 1600.0, fz.Curve(fz.EXPONENTIAL, 0.0, width=1.0), law=law)
        m, s = column(20, 1.0, top=-4.0, bottom=3.0, water=water, capacity=2e6)
        a = th.steady(s, tolerance=1e-10)
        b = th.steady(replace(s, waters=(replace(water, latent=False),)), tolerance=1e-10)
        assert a.converged and np.array_equal(a.temperature, b.temperature, equal_nan=True)
        # the law makes the profile bend: not the straight line of a constant k
        y = np.array(m.nodes)[:, 1]
        assert np.max(np.abs(a.temperature - (3.0 - 7.0 * y))) > 0.05

    def test_a_transient_with_water_needs_theta_one_and_lumped(self):
        m, s = column(4, 1.0, top=1.0, water=pure_water())
        init = np.full(len(m.nodes), -1.0)
        for theta, lumped in ((0.5, True), (1.0, False)):
            try:
                th.transient(s, init, 0.0, 10.0, 1, 1.0, theta, lumped)
            except th.ThermalError as exc:
                assert "theta = 1" in str(exc)
            else:
                raise AssertionError("not refused")

    def test_a_conductivity_that_jumps_keeps_the_energy(self):
        """Johansen in a soil not saturated (S_r = 2/3): K_e jumps from 0.88 to
        0.67 where the water freezes, and Picard on k may cycle. The step stands
        with k of its last pass, it is said, and the energy is conserved (Tubini
        et al. 2021, ap. C; D4)."""
        water = fz.Water(0.45, 0.3, 1600.0, fz.Curve(fz.LINEAR, 0.0, -1.0, residual=0.1),
                         solid_heat=750.0, law=fz.Law(fz.JOHANSEN, 3.0))
        m, s = column(60, 1.5, top=-8.0, bottom=3.0, capacity=2.0e6, water=water)
        r = th.transient(s, np.full(len(m.nodes), 3.0), 0.0, 5 * 86400.0, 10, 1.0, 1.0, True,
                         tolerance=1e-7)
        assert r.converged and len(r.times) == 11
        assert any("Picard did not settle" in w for w in r.warnings)
        b = r.balance
        entered = b["fixed"] + b["convection"] + b["flux"] + b["source"]
        assert abs(b["stored"] - entered) < 1e-6 * abs(b["stored"])

    def test_the_fields_of_the_water(self):
        water = fz.Water(0.4, 0.3, 1600.0, fz.Curve(fz.LINEAR, 0.0, -2.0, residual=0.2))
        m, s = column(2, 1.0, water=water)
        f, tu, ti = th.water_fields(s, np.full(len(m.nodes), -1.0))
        assert np.allclose(f, 0.6) and np.allclose(tu, 0.18) and np.allclose(ti, 0.12)


class TestNeumann:
    def test_the_thawing_of_case_084_is_the_prototype(self):
        """400 Q4, 10 steps a stage: |T - Neumann| max in the top 3 m = 0.0699 C
        in the prototype (comprobaciones/cambio_de_fase.txt): the same here."""
        m, s = column(400, 10.0, top=2.0, bottom=-2.0, water=pure_water())
        lam, temp, front = ref.neumann(1.5, RHO_W * 0.999 * CW, 1.5, RHO_W * 0.999 * CI,
                                       RHO_W * L * 0.999, 2.0, 0.0, -2.0)
        depth = 10.0 - np.array(m.nodes)[:, 1]
        t = np.full(len(m.nodes), -2.0)
        worst, start = 0.0, 0.0
        for days in (10, 50, 100):
            r = th.transient(s, t, start, days * 86400.0, 10, 1.0, 1.0, True, tolerance=1e-6)
            assert r.converged
            t, start = r.temperature, days * 86400.0
            top = depth <= 3.0
            worst = max(worst, float(np.max(np.abs(t[top] - temp(depth[top], start)))))
            assert abs(front_depth(depth, t) - front(start)) < 0.0125      # half an element
        assert abs(worst - 0.0699) < 0.0005

    def test_tubinis_freezing_with_steps_of_an_hour_and_of_a_day(self):
        """Pure water from +5 C, the surface at -5 C (Tubini et al. 2021, Table
        E1; our capacities by mass), 0.005 m elements: the front within one
        element after 4 days, with the step of an hour and with that of a day
        (the energy is conserved whatever the step: D3)."""
        el = 0.005
        m, s = column(160, 0.8, width=el, top=-5.0, bottom=5.0,
                      water=pure_water(content=1.0, solidus=-1e-4))
        # the conductivity of water and of ice: a table of k(T) (spec 029)
        e = len(m.elements)
        s = replace(s, k1=np.full(e, 0.6), table_of=np.zeros(e, dtype=int),
                    tables=(((-1e-4, 2.09), (0.0, 0.6)),))
        lam, temp, front = ref.neumann(2.09, RHO_W * CI, 0.6, RHO_W * CW, RHO_W * L, -5.0,
                                       0.0, 5.0)
        depth = 0.8 - np.array(m.nodes)[:, 1]
        for steps in (96, 4):
            r = th.transient(s, np.full(len(m.nodes), 5.0), 0.0, 4 * 86400.0, steps, 1.0, 1.0,
                             True, tolerance=1e-6)
            assert r.converged, steps
            assert abs(front_depth(depth, r.temperature) - front(4 * 86400.0)) < el, steps


class TestRuleSeven:
    def run(self, water, days=5):
        m, s = column(60, 1.5, top=-8.0, bottom=3.0, capacity=2.0e6, water=water)
        r = th.transient(s, np.full(len(m.nodes), 3.0), 0.0, days * 86400.0, 10, 1.0, 1.0, True,
                         tolerance=1e-7)
        assert r.converged
        return r.temperature

    def test_every_option_moves_the_number(self):
        law = fz.Law(fz.JOHANSEN, 3.0)
        base = fz.Water(0.4, 0.3, 1600.0, fz.Curve(fz.LINEAR, 0.0, -1.0, residual=0.1),
                        solid_heat=750.0, law=law)
        t0 = self.run(base)
        variants = {
            "latent heat off": replace(base, latent=False),
            "water content": replace(base, content=0.2),
            "porosity (law)": replace(base, porosity=0.45),
            "dry density (law)": replace(base, dry_density=1500.0),
            "liquidus": replace(base, curve=replace(base.curve, liquidus=-0.5)),
            "solidus": replace(base, curve=replace(base.curve, solidus=-3.0)),
            "residual": replace(base, curve=replace(base.curve, residual=0.4)),
            "exponential": replace(base, curve=fz.Curve(fz.EXPONENTIAL, 0.0, width=1.0)),
            "table": replace(base, curve=fz.Curve(fz.TABLE, table=((-2.0, 0.1), (0.0, 1.0)))),
            "heat of the solids": replace(base, solid_heat=1200.0),
            "constant capacity": replace(base, solid_heat=None),
            "no law": replace(base, law=None),
            "particles": replace(base, law=replace(law, solid=5.0)),
            "texture": replace(base, law=replace(law, texture=fz.FINE)),
            "crushed": replace(base, law=replace(law, dry=fz.CRUSHED)),
            "cote and konrad": replace(base, law=fz.Law(fz.COTE_KONRAD, 3.0, kappa_unfrozen=4.6,
                                                        kappa_frozen=1.7, chi=0.75, eta=1.2)),
        }
        for name, w in variants.items():
            assert np.max(np.abs(self.run(w) - t0)) > 1e-3, name

    def test_every_constant_moves_the_number(self):
        water = fz.Water(0.4, 0.3, 1600.0, fz.Curve(fz.LINEAR, 0.0, -1.0), solid_heat=750.0,
                         law=fz.Law(fz.JOHANSEN, 3.0))
        m, s = column(60, 1.5, top=-8.0, bottom=3.0, capacity=2.0e6, water=water)
        init = np.full(len(m.nodes), 3.0)
        t0 = th.transient(s, init, 0.0, 5 * 86400.0, 10, 1.0, 1.0, True, 1e-7).temperature
        for name in ("water_density", "latent_heat", "water_heat", "ice_heat",
                     "water_conductivity", "ice_conductivity"):
            c = replace(C, **{name: 1.3 * getattr(C, name)})
            t1 = th.transient(replace(s, constants=c), init, 0.0, 5 * 86400.0, 10, 1.0, 1.0,
                              True, 1e-7).temperature
            assert np.max(np.abs(t1 - t0)) > 1e-3, name
