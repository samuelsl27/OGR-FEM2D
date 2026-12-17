# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.72 (spec 018, T12, T13; D17) — the cases of the unsaturated and
transient flow, with the meshes and steps their studies fixed (rule 9;
spec/completed/018-flujo-no-saturado-y-transitorio/comprobaciones/
estudios_042_046.txt), each against its solution in comprobaciones/:

* **042, VER-GW-14** (Gardner): the pressure head along the axis within 1 %
  of its value at the top, infiltration and exfiltration;
* **043, VER-GW-17** (Terzaghi): ue/u0 along the axis within 1 % at the
  fourteen times, drained at both faces and at the top only;
* **044, VER-GW-18** (two layers, the eigenfunctions derived here): the
  same, A, A over B and B over A;
* **045, VER-GW-23** (Ferris): h for x <= 50 ft within 1 % of dH at the
  eight times, from h0 = 0 and 5 ft;
* **046, VER-CON-09** (Bishop): sigma'_v along the column within 1 % of its
  greatest, with each chi and without;

and the mesh written in each esperado.json is the one measured.
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import json
from pathlib import Path

import _cases_018 as c

CASES = Path(__file__).resolve().parents[1] / "validacion" / "casos"


def _case(name):
    return json.loads((CASES / name / "esperado.json").read_text(encoding="utf-8"))


class TestCase042:
    @registro.caso("042-columna-no-saturada-gardner")
    def test_within_its_tolerance(self):
        case = _case("042-columna-no-saturada-gardner")
        mesh, tol = case["modelo"]["malla"], case["tolerancia_relativa"]
        for q in case["modelo"]["flujo"]["infiltracion_arriba"]:
            got = c.measure_042(c.column_042(q, mesh["h"], 3), q)
            registro.mide(got)
            assert got["converged"] and got["error"] < tol, (q, got)


class TestCase043:
    @registro.caso("043-disipacion-terzaghi")
    def test_within_its_tolerance(self):
        case = _case("043-disipacion-terzaghi")
        mesh, tol = case["modelo"]["malla"], case["tolerancia_relativa"]
        assert tuple(case["modelo"]["tiempos_s"]) == c.TIMES_043
        for k in (1, 2):
            got = c.measure_043(c.column_043(k, mesh["h"], mesh["pasos_por_fase"]), k)
            registro.mide(got)
            assert got["worst"] < tol, (k, got)


class TestCase044:
    @registro.caso("044-disipacion-dos-capas")
    def test_within_its_tolerance(self):
        case = _case("044-disipacion-dos-capas")
        mesh, tol = case["modelo"]["malla"], case["tolerancia_relativa"]
        assert tuple(case["modelo"]["tiempos"]) == c.TIMES_044
        for k in (1, 2, 3):
            got = c.measure_044(c.column_044(k, mesh["h"], mesh["pasos_por_fase"],
                                             window=(mesh["ventana_profundidad"],
                                                     mesh["ventana_h"])), k)
            registro.mide(got)
            assert got["worst"] < tol, (k, got)


class TestCase045:
    @registro.caso("045-acuifero-confinado-transitorio")
    def test_within_its_tolerance(self):
        case = _case("045-acuifero-confinado-transitorio")
        mesh, tol = case["modelo"]["malla"], case["tolerancia_relativa"]
        for k in (1, 2):
            got = c.measure_045(c.aquifer_045(k, mesh["h_ft"] * c.FT, mesh["pasos_por_fase"],
                                              window=(mesh["ventana_ft"] * c.FT,
                                                      mesh["ventana_h_ft"] * c.FT)), k)
            registro.mide(got)
            assert got["worst"] < tol, (k, got)


class TestCase046:
    @registro.caso("046-tension-efectiva-bishop")
    def test_within_its_tolerance(self):
        case = _case("046-tension-efectiva-bishop")
        mesh, tol = case["modelo"]["malla"], case["tolerancia_relativa"]
        for chi in case["modelo"]["metodos"]:
            got = c.measure_046(c.column_046(chi, mesh["h"], 6), chi)
            registro.mide(got)
            assert got["error"] < tol, (chi, got)
