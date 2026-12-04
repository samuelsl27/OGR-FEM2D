# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.18 (spec 008, T7 and T8; D12, D13) — cases 009 (the strip footing on a
frictional Mohr-Coulomb, Prandtl's N_c c) and 010 (the circular footing in
axisymmetry, Cox et al.'s 20.1 c).

Invariants protected:

* **what the cases say** (esperado.json, written before any measure): the
  expected value of 009 is Davis and Selvadurai's (2002) Eq. (5.33) with
  phi = 20 degrees, 14.8347 c (their 14.84 of Eq. 5.35); that of 010 is
  20.1 c;
* **the two variants agree** on the coarsest mesh of each case's study
  (h0 = 0.5 m, W = D = 30 m), a settlement of 2 delta_e in four steps, past
  first yield: the reference and Rust to 1e-10, the plastic points the same;
* (T8) **each case within its tolerance** on its mesh and domain, with the
  plateau (the studies, in the changelog of v0.0.18, T8).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

import _footing as ft
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference import solver

CASES = Path(__file__).resolve().parents[1] / "validacion" / "casos"
CASE_009 = json.loads((CASES / "009-prandtl-zapata-c-phi" / "esperado.json").read_text("utf-8"))
CASE_010 = json.loads((CASES / "010-zapata-circular-cox" / "esperado.json").read_text("utf-8"))
MATERIAL = CASE_009["modelo"]["material"]
E, NU, C = MATERIAL["E"], MATERIAL["nu"], MATERIAL["c"]
PHI = math.radians(20.0)
LAW = mc.MohrCoulomb(E, NU, C, PHI, PHI)                  # associated (D13)
COARSE = (30.0, 30.0, 0.5, 1.5 ** 0.5)


def n_c(phi: float) -> float:
    """Davis and Selvadurai (2002), Eq. (5.33): N_c = (N_q - 1) cot phi,
    N_q = N exp(pi tan phi), N = (1 + sin phi)/(1 - sin phi)."""
    n = (1.0 + math.sin(phi)) / (1.0 - math.sin(phi))
    return (n * math.exp(math.pi * math.tan(phi)) - 1.0) / math.tan(phi)


def p_lim(kind) -> float:
    return CASE_010["valor_esperado"]["valor"] if kind == em.AXISYMMETRIC else n_c(PHI) * C


class TestWhatTheCasesSay:
    def test_the_expected_values(self):
        # their Eq. (5.35) prints 14.84, ours is 14.8347: 0.04 %, below the
        # 2 % of the case, and the formula is the one they print (Eq. 5.33)
        assert abs(n_c(PHI) / 14.84 - 1.0) < 5e-4
        assert math.isclose(CASE_009["valor_esperado"]["valor"], n_c(PHI) * C, rel_tol=1e-12)
        assert math.isclose(CASE_010["valor_esperado"]["valor"], 20.1 * C, rel_tol=1e-12)


class TestTheTwoVariants:
    def _both(self, kind):
        mesh = ft.mesh_for(*COARSE)
        delta_e = ft.elastic_settlement(mesh, RUST, p_lim(kind), E, NU, kind)
        model = ft.rigid(mesh, [2.0 * delta_e], dict(ft.STUDY, steps=4), LAW, kind)
        ref = analysis.run(model, solver.REFERENCE)
        rust = analysis.run(model, RUST)
        for a, b in zip(ref, rust):
            assert np.allclose(b.displacement, a.displacement, rtol=1e-10, atol=1e-12 * delta_e)
            assert np.allclose(b.stresses, a.stresses, rtol=1e-10, atol=1e-10 * C)
            assert b.plastic == a.plastic
        assert any(ref[-1].plastic)
        return mesh, ref

    def test_case_009_coarse(self):
        mesh, ref = self._both(em.PLANE_STRAIN)
        assert 0.2 < ft.pressure(mesh, ref[-1]) / p_lim(em.PLANE_STRAIN) < 2.5

    def test_case_010_coarse(self):
        mesh, ref = self._both(em.AXISYMMETRIC)
        assert 0.2 < ft.pressure(mesh, ref[-1], em.AXISYMMETRIC) / p_lim(em.AXISYMMETRIC) < 2.5
