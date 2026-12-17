# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.92 (spec 022, part E) — case 061 (VER-STR-08), with the mesh its study
fixed (rule 9), against the solution and the tolerances written before
measuring (T0b):

* **the hole in a transversely isotropic medium** through the program
  (tests/_cases_022.py): the mapped mesh of 057 with 14 400 Q8, the card's
  material in the notation of spec 022, D3, with the strata at 0 and at 30
  degrees; sigma_theta at the Gauss points of the elements on the hole
  within 1 % and u_x, u_y at its nodes within 0.5 % of the solution the
  card transcribes, checked as an identity
  (spec/completed/022-elasticidad-anisotropa-y-no-lineal/comprobaciones/
  lekhnitskii.py);
* **the identity of the solution** itself: equilibrium, the strains of
  Hooke's law from its displacements, the free wall and the far field,
  for the card's material and another; near isotropy it is Kirsch's.
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import json
import math
from pathlib import Path

import _cases_022 as c

CASES = Path(__file__).resolve().parents[1] / "validacion" / "casos"
NAME = "061-hueco-transversalmente-isotropo-q8"


def _case():
    return json.loads((CASES / NAME / "esperado.json").read_text(encoding="utf-8"))


class TestTheSolution:

    def test_it_is_a_solution(self):
        for constants in (c.lek.CARD, (30000.0, 10000.0, 25000.0, 0.15, 0.3, 0.12, 6000.0)):
            got = c.lek.check(constants)
            assert got["equilibrium"] < 1e-7 and got["hooke_strains"] < 1e-8, got
            assert got["free_wall"] < 1e-10 and got["far_stress"] < 1e-7, got
            assert got["far_displacement"] < 1e-3, got

    def test_near_isotropy_it_is_kirsch(self):
        e, nu = 10000.0, 0.2
        iso = (e, e * 1.0001, e, nu, nu, nu * 1.0001, e / (2 * (1 + nu)))
        (_sx, sy, _t), (ux, _uy) = c.lek.solution(iso, 0.0, 1.0, 30.0, [1.0], [0.0])
        assert abs(sy[0] / 60.0 - 1.0) < 1e-4
        assert abs(ux[0] / -(30.0 / (2 * e / (2 * (1 + nu)))) - 1.0) < 1e-4

    def test_the_card_values(self):
        """The values the case writes (caso.md), at the wall with alpha = 0."""
        (sx, sy, _t), (ux, uy) = c.lek.solution(c.lek.CARD, 0.0, 1.0, 10.0, [1.0, 0.0],
                                                [0.0, 1.0])
        assert abs(sy[0] - 28.04) < 0.005 and abs(sx[1] - 31.63) < 0.005
        assert abs(ux[0] + 5.695e-4) < 5e-7 and abs(uy[1] + 9.467e-4) < 5e-7


class TestCase061:

    @registro.caso("061-hueco-transversalmente-isotropo-q8")
    def test_the_hole_at_both_angles(self):
        case = _case()
        mesh = case["modelo"]["malla"]
        tol_s, tol_u = (x["tolerancia_relativa"] for x in case["comparaciones"])
        for v in case["modelo"]["variantes"]:
            alpha = v["alpha"]
            _model, engine, out = c.solve_061(mesh["n"], mesh["m"], alpha)
            assert all(len(e) == 8 for e in engine.elements) and len(engine.elements) == 14400
            s, u = c.errors_061(engine, out, alpha)
            assert s <= tol_s and u <= tol_u, (alpha, s, u)
            assert math.isclose(tol_s, 0.01) and math.isclose(tol_u, 0.005)
