# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.26 (spec 009, T4; D4) — the starting stresses of a trial, returned to
the reduced surface: ``solver.solve_stage(..., project_start=True)``, through
``analysis.stage_from``.

A trial of the strength reduction starts from the stresses the stage before
left, which the reduced laws may not admit. Ugai (1989, Fig. 1) returns
them to the reduced surface before the trial; here, with the laws
themselves and no strain (one update with du = 0), and the out-of-balance
that leaves is part of the stage's load, taken off in its increments.

The model: the flexible footing of case 008 on its coarse mesh (532 T6),
Tresca, 0.9 (2 + pi) c twice (the second stage changes nothing), the
default settings of the engine.

Invariants protected:

* **with the laws of the stage it changes nothing**: the stresses of a
  converged state are on or inside their surfaces, and the stage comes out
  bit for bit as without it (the trial with F = 1 is the stage as computed),
  with residual values and their marks too;
* **with c reduced it is what lets the trial start**: without it the first
  increment cannot be carried at any size (reached 0); with it the stage
  converges, in all its increments (the out-of-balance is taken off step by
  step, not at once), its stresses within the reduced surface, and the
  footing moves;
* the reference gives the same behaviour.

Mutations (v0.0.26, by hand on solver.py): the projection not done; its
stresses not used for the load (f_start from the stresses as given). Each
one makes a test fail.
"""
from __future__ import annotations

from dataclasses import replace

import _footing as ft
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb, principal_in_plane

MESH = ft.mesh_for(30.0, 30.0, 0.5, 1.5 ** 0.5)
DEFAULTS = dict(tolerance=1e-7, max_iterations=50, steps=20, max_cuts=4)


def _model(fractions, material=ft.TRESCA, **settings):
    return ft.flexible(MESH, [f * ft.P_LIM for f in fractions], dict(DEFAULTS, **settings),
                       material)


def _weak(model, factor):
    return replace(model, materials=(em.Material(ft.TRESCA.replace(cohesion=ft.C / factor)),))


def _max_shear(stress):
    hi, lo, _ = principal_in_plane(stress[0], stress[1], stress[3])
    s = sorted((hi, lo, stress[2]))
    return 0.5 * (s[2] - s[0])


class TestWithTheStageLaws:
    def test_it_changes_nothing(self):
        model = _model([0.5, 0.9])
        first = analysis.stage_from(model, 0, None, RUST)
        plain = analysis.stage_from(model, 1, first, RUST)
        projected = analysis.stage_from(model, 1, first, RUST, project_start=True)
        assert projected.displacement == plain.displacement
        assert projected.stresses == plain.stresses and projected.increments == plain.increments

    def test_with_residual_values_and_their_marks(self):
        brittle = MohrCoulomb(ft.E, ft.NU, ft.C, 0.0, 0.0, residual_cohesion=0.8 * ft.C,
                              residual_phi=0.0)
        model = _model([0.6, 0.7], brittle)
        first = analysis.stage_from(model, 0, None, RUST)
        assert any(a[0] == 1.0 for a in first.states)
        plain = analysis.stage_from(model, 1, first, RUST)
        projected = analysis.stage_from(model, 1, first, RUST, project_start=True)
        assert projected.stresses == plain.stresses and projected.states == plain.states


class TestWithCReduced:
    def test_it_lets_the_trial_start(self):
        model = _model([0.9, 0.9])
        first = analysis.stage_from(model, 0, None, RUST)
        weak = _weak(model, 1.05)
        try:
            analysis.stage_from(weak, 1, first, RUST)
        except solver.INCREMENT_FAILURES as err:
            assert err.reached == 0.0, err.reached
        else:
            raise AssertionError("the trial started without its stresses returned")
        trial = analysis.stage_from(weak, 1, first, RUST, project_start=True)
        assert trial.solved and len(trial.increments) == DEFAULTS["steps"]
        assert all(inc.status == solver.CONVERGED for inc in trial.increments)
        c = ft.C / 1.05
        assert max(_max_shear(s) for s in trial.stresses) <= c * (1.0 + 1e-6)
        assert max(_max_shear(s) for s in first.stresses) > c * 1.01   # it had to move
        assert trial.displacement != first.displacement

    def test_the_reference_too(self):
        model = _model([0.9, 0.9], steps=4)
        first = analysis.stage_from(model, 0, None, solver.REFERENCE)
        trial = analysis.stage_from(_weak(model, 1.05), 1, first, solver.REFERENCE,
                                    project_start=True)
        assert trial.solved and len(trial.increments) == 4
        assert max(_max_shear(s) for s in trial.stresses) <= ft.C / 1.05 * (1.0 + 1e-6)
