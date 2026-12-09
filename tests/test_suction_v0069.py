# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.69 (spec 018, part A: T3, T5; D8, D9, rule 7, rule 8) — the suction in
the effective stress (model/suction.py, model/water.py).

Invariants protected (each against its closed form, written here):

* **each chi at a point against its formula** (rule 8), with the retention
  of van Genuchten (1980) written out by hand: theta = theta_r + (theta_s -
  theta_r) [1 + (alpha psi)^n]^-m, m = 1 - 1/n, Sr = theta/theta_s, Se =
  (theta - theta_r)/(theta_s - theta_r); Bishop (1959) Sr, Bolzon et al.
  (1996) Se, Gudehus (1995) Sr (2 - Sr), Khalili et al. (2004)
  (s/se)^-0.55 over se and 1 under it; theta_r > 0, so Sr and Se differ;
  with the alpha and n of the van Genuchten function k(psi) and with those
  of their own;
* **the pressure the engine takes** is chi p where p < 0 and p where p >= 0
  (Bishop's sigma' = sigma - chi u in the engine's convention, D8);
* **the column of Bishop**: a column with the water table at mid-height (a
  line of the mesh) and no flow (p = -gamma_w y), elastic, the weight from
  nothing: the engine's
  sigma'_v follows gamma (1 - y) - chi p with each chi (to the error of the
  six-node triangle with a field chi p that is not polynomial, measured at
  the mesh of the test);
* **chi = 1 under the water table**: a column saturated everywhere gives the
  engine the same pressures, bit for bit, with every chi and without;
* **chi is of the method fem only**: on another method it is a problem of
  the model (rule 7), and so is se without Khalili's chi;
* **rule 7**: the method of chi, se and each parameter of the retention
  (theta_s, theta_r, alpha, n) move the pressures of a column with suction.

Teeth (mutations, each caught): Sr for Se in Bolzon; the exponent of
Khalili with its sign changed; chi p for p >= 0 (chi on the saturated
side); the suction head in kPa instead of metres; the retention without the
alpha of its own (the core's default).
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

import _flow
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.initial_stress import integration_point_coordinates
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import flow, suction, translate
from ogr_fem2d.model import model as md

GW = 9.81
GAMMA = 20.0
RET = dict(wc_sat=0.4, wc_res=0.1, wc_alpha=2.0, wc_n=1.8)


def _theta(s_kpa, ts=0.4, tr=0.1, alpha=2.0, n=1.8):
    psi = s_kpa / GW
    return tr + (ts - tr) * (1.0 + (alpha * psi) ** n) ** -(1.0 - 1.0 / n)


def _chi(method, s, se=5.0):
    th = _theta(s)
    sr, s_e = th / 0.4, (th - 0.1) / 0.3
    return {"none": 0.0, "bishop": sr, "bolzon": s_e, "gudehus": sr * (2 - sr),
            "khalili": (s / se) ** -0.55 if s > se else 1.0}[method]


def _column(chi="none", se=None, npe=6, nodes=48, hydraulic=None):
    """A column 1 x 2 m (y from -1 to 1), the head 0 on its base and nothing
    else (p = -gamma_w y), rollers on its sides, the base fixed, elastic,
    the weight from nothing."""
    W = 1.0
    ext = md.Boundary("ext", md.EXTERNAL, ((0.0, -1.0), (W, -1.0), (W, 0.0), (W, 1.0), (0.0, 1.0),
                                           (0.0, 0.0)), True)
    table = md.Boundary("table", md.MATERIAL, ((0.0, 0.0), (W, 0.0)), False)
    hyd = hydraulic or md.Hydraulic(ks=1e-5, **RET)
    mat = md.Material("soil", "Suelo", 1.0e4, 0.2, GAMMA, md.BODY_FORCE,
                      pore_pressure=md.PORE_FEM, hydraulic=hyd, chi=chi, chi_se=se)
    return md.Model(
        boundaries=(ext, table), materials=(mat,),
        assignments=(md.Assignment((0.5, 0.5), "soil", (False,)),
                     md.Assignment((0.5, -0.5), "soil", (False,))),
        default_restraint=md.XY,
        conditions=(md.Condition(md.X, md.Span("ext", (W, -1.0), (W, 1.0)), active=(True,)),
                    md.Condition(md.X, md.Span("ext", (0.0, 1.0), (0.0, -1.0)), active=(True,)),
                    md.Condition(md.FREE, md.Span("ext", (W, 1.0), (0.0, 1.0)), active=(True,))),
        flow_conditions=(_flow.cond(md.TOTAL_HEAD, md.Span("ext", (0.0, -1.0), (W, -1.0)),
                                    value=0.0),),
        mesh_settings=g.MeshSettings(boundary_nodes=nodes, nodes_per_element=npe))


def _pressures(m):
    eng, _f = translate.to_engine_with_flow(_flow.meshed(m))
    return eng, np.array(eng.stages[0].pore_pressures)


class TestAtAPoint:
    def test_each_chi_against_its_formula(self):
        h = md.Hydraulic(ks=1e-5, **RET)
        props = flow.core_properties(h)
        for s in (0.5, 3.0, 9.81, 40.0):
            sr, se = suction.saturations(h, props, s / GW)
            assert abs(sr - _theta(s) / 0.4) < 1e-14 and abs(se - (_theta(s) - 0.1) / 0.3) < 1e-14
            for method in md.CHI_METHODS:
                got = suction.chi(method, s, sr, se, 5.0)
                assert abs(got - _chi(method, s)) < 1e-14, (method, s)
                assert 0.0 <= got <= 1.0
        assert abs(_chi("bishop", 9.81) - _chi("bolzon", 9.81)) > 0.05      # theta_r > 0
        for method in md.CHI_METHODS:
            assert suction.chi(method, 0.0, 1.0, 1.0, 5.0) == 1.0

    def test_with_the_alpha_and_n_of_van_genuchten(self):
        h = md.Hydraulic(ks=1e-5, model="van_genuchten", vg_alpha=2.0, vg_n=1.8, wc_sat=0.4,
                         wc_res=0.1)
        props = flow.core_properties(h)
        sr, _se = suction.saturations(h, props, 3.0 / GW)
        assert abs(sr - _theta(3.0) / 0.4) < 1e-14
        assert h.has_retention() and md.hydraulic_problems(h) == []
        bad = replace(h, wc_alpha=2.0)
        assert any("wc_alpha does nothing" in x for x in md.hydraulic_problems(bad))

    def test_the_pressure_the_engine_takes(self):
        props = flow.core_properties(md.Hydraulic(ks=1e-5, **RET))
        for method in md.CHI_METHODS:
            mat = md.Material("x", pore_pressure=md.PORE_FEM, hydraulic=md.Hydraulic(ks=1e-5,
                                                                                    **RET),
                              chi=method, chi_se=5.0 if method == "khalili" else None)
            assert suction.engine_pressure(mat, props, 12.5, GW) == 12.5
            assert suction.engine_pressure(mat, props, 0.0, GW) == 0.0
            got = suction.engine_pressure(mat, props, -9.81, GW)
            assert abs(got - _chi(method, 9.81) * -9.81) < 1e-12, method


class TestTheColumn:
    def test_bishop_in_the_column(self):
        worst = {}
        for method in md.CHI_METHODS:
            m = _column(method, 5.0 if method == "khalili" else None)
            eng, p = _pressures(m)
            out = analysis.run(eng)[0]
            xy = integration_point_coordinates(eng)
            for (x, y), pp in zip(xy, p):
                want = -GW * y if y <= 0 else _chi(method, GW * y) * -GW * y
                assert abs(pp - want) < 1e-9, (method, y)
            err = max(abs(-s[1] - (GAMMA * (1.0 - y) - pp)) for (x, y), s, pp
                      in zip(xy, out.stresses, p))
            worst[method] = err
        # 1 % of the greatest sigma'_v (30.19 kPa) at this coarse mesh; exact
        # for "none" (sigma'_v linear on each side of the water table, which a
        # line of the mesh follows)
        assert max(worst.values()) < 0.3, worst
        assert worst["none"] < 1e-8, worst

    def test_saturated_chi_changes_nothing(self):
        def wet(method):
            m = _column(method, 5.0 if method == "khalili" else None)
            return replace(m, flow_conditions=(_flow.cond(md.TOTAL_HEAD, md.Span(
                "ext", (0.0, -1.0), (1.0, -1.0)), value=3.0),))
        base = _pressures(wet("none"))[1]
        assert base.min() > 0.0
        for method in md.CHI_METHODS[1:]:
            assert np.array_equal(_pressures(wet(method))[1], base), method


class TestTheRules:
    def test_chi_of_the_flow_only(self):
        m = _column("bishop")
        assert md.problems(m) == []
        other = replace(m, materials=(replace(m.materials[0], pore_pressure=md.PORE_CONSTANT),))
        assert any(p.rule == "water" and "chi does nothing" in p.message
                   for p in md.problems(other))
        assert any("se = None" in p.message for p in md.problems(_column("khalili")))
        assert any("se does nothing" in p.message for p in md.problems(_column("bishop", 5.0)))
        assert any("is not one of" in p.message for p in md.problems(_column("aitchison")))

    def test_no_retention_is_refused(self):
        m = _column("bishop", hydraulic=md.Hydraulic(ks=1e-5))
        try:
            translate.to_engine_with_flow(_flow.meshed(m))
        except md.ModelError as err:
            assert "needs its retention" in str(err) and "wc_sat" in str(err)
        else:
            raise AssertionError("a chi without the retention was computed")


class TestRule7:
    def test_what_moves_the_pressures(self):
        base = _pressures(_column("bishop"))[1]
        for changed in (_column("gudehus"), _column("bolzon"),
                        _column("khalili", 5.0)):
            assert not np.array_equal(_pressures(changed)[1], base)
        k1 = _pressures(_column("khalili", 5.0))[1]
        assert not np.array_equal(_pressures(_column("khalili", 6.0))[1], k1)
        for key, value in (("wc_sat", 0.45), ("wc_res", 0.05), ("wc_alpha", 2.5), ("wc_n", 2.0)):
            hyd = md.Hydraulic(ks=1e-5, **dict(RET, **{key: value}))
            got = _pressures(_column("bishop", hydraulic=hyd))[1]
            assert not np.array_equal(got, base), key
        assert math.isfinite(float(base.min()))
