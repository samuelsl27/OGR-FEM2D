# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.66 (spec 017, T13, T14; D15) — the cases of the flow, with the meshes
their studies fixed (rule 9; spec/completed/017-flujo-estacionario/
comprobaciones/estudio_038.txt and estudio_040.txt).

Invariants protected:

* **038, VER-GW-03** (the closed form by conformal mapping): the head on
  the lines 1-1 and 2-2 within 0.5 % of H and the flux across x = 14 m
  within 1 % of Q, with the case's mesh; and the mesh written in its
  esperado.json is the one measured;
* **040, Charnyi**: the discharge that enters by the upstream face within 5
  % of k (H1^2 - H2^2)/(2L) with the case's mesh, and it falls towards it
  as k(psi) gets sharper (the family of the case);
* **039 waits for the core** (D2): the flow in axisymmetry is refused, with
  its reason, until the core's solver has it.
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import json
from pathlib import Path

import _cases_017 as c
import _flow
from ogr_fem2d.model import model as md

CASES = Path(__file__).resolve().parents[1] / "validacion" / "casos"


def _case(name):
    return json.loads((CASES / name / "esperado.json").read_text(encoding="utf-8"))


class TestCase038:
    @registro.caso("038-presa-flujo-confinado")
    def test_within_its_tolerances(self):
        case = _case("038-presa-flujo-confinado")
        mesh = case["modelo"]["malla"]
        got = c.measure_038(c.dam_038(npe=6, size=mesh["h"], window=mesh["ventana_h"]))
        registro.mide(got)
        tol = case["tolerancias"]
        assert got["line_1_1"] <= tol["altura"]["valor"], got
        assert got["line_2_2"] <= tol["altura"]["valor"], got
        assert abs(got["flux"]) <= tol["caudal"]["valor"], got
        assert got["nodes"] == 6434
        measured = case["medido"]
        registro.mide(measured)
        assert abs(got["line_2_2"] - measured["linea_2_2"]) < 5e-5, got


class TestCase040:
    @registro.caso("040-dique-charnyi")
    def test_within_its_tolerance_and_in_its_sense(self):
        case = _case("040-dique-charnyi")
        n = case["modelo"]["malla"]["nudos_contorno"]
        got = c.measure_040(c.dam_040(npe=6, nodes=n))
        registro.mide(got)
        assert got["converged"] and abs(got["error"]) <= case["tolerancia_relativa"], got
        errors = [c.measure_040(c.dam_040(npe=6, nodes=n, a=f["a"], n=f["n"]))["error"]
                  for f in case["modelo"]["flujo"]["familia"]]
        registro.mide(errors)
        assert all(b < a for a, b in zip(errors, errors[1:])), errors
        assert abs(errors[-1] - got["error"]) < 1e-12


class TestCase039:
    @registro.caso("039-pozo-acuifero-confinado")
    def test_within_its_tolerances_or_refused_without_the_core(self):
        """With a core that solves in axisymmetry (v0.2.24 on), the case with
        its mesh; with one that does not, refused with its reason (D2)."""
        from ogr_fem2d.model import flow
        case = _case("039-pozo-acuifero-confinado")
        mesh = case["modelo"]["malla"]
        if not flow.CORE_AXISYMMETRIC:
            try:
                c.well_039(size=mesh["h"], window=mesh["ventana_h"])
                _flow.solve(c.well_039(size=mesh["h"], window=mesh["ventana_h"]))
            except md.ModelError as err:
                assert "axisymmetry" in str(err) and "D2" in str(err)
            else:
                raise AssertionError("the flow in axisymmetry, before the core has it")
            return
        m = c.well_039(size=mesh["h"], window=mesh["ventana_h"], near=mesh["ventana_hasta"])
        got = c.measure_039(m)
        registro.mide(got)
        tol = case["tolerancia_relativa"]
        assert abs(got["wall"]) <= tol and got["r"] <= tol and abs(got["flux"]) <= 0.01, got
        # the whole ring: what the wall takes out is Q, to rounding (2 pi rw b q, exact)
        b = c.view_of(m).balance()
        assert abs(b.applied_out + 0.125) < 1e-12 and abs(b.imbalance) < 1e-10, b


class TestCase041:
    @registro.caso("041-talud-flujo-ssr")
    def test_its_flow_with_the_mesh_of_the_case(self):
        """The SSR of the case is measured outside the suite (comprobaciones/
        ssr_041.txt, 15 min): here, that its model on the case's mesh has the
        flow it was measured with (converged, a seepage face on the slope)."""
        case = _case("041-talud-flujo-ssr")
        from ogr_fem2d.model import translate
        m = translate.mesh(c.slope_041(case["modelo"]["malla"]["h"]))
        v = c.view_of(m)
        assert v.data["converged"] and len(m.mesh.nodes) == 2209
        assert len(v.data["seepage_nodes"]) > 0
        assert abs(v.balance().imbalance) < 1e-10 * v.balance().inflow
