# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.26 (spec 009, T3; D4) — one stage solved again from a given state,
``analysis.stage_from``: what a trial of the strength reduction is (the
stage of the SSR, with other laws, from the state the stage before left).

The model: the flexible footing of case 008 on its coarse mesh (532 T6),
Tresca, a pressure of 0.5 then 0.9 (2 + pi) c, with the default settings of
the engine.

Invariants protected:

* **the same code as ``stages``**: stage i from the state ``stages`` left
  at the end of stage i - 1 is, bit for bit, what ``stages`` gives for
  stage i (displacements, stresses, states, reactions, increments), with
  the engine of Rust and with the reference; and the first stage from None;
* **the brittle marks are carried**: with residual values, the marks the
  stage before wrote are where the trial starts, and stage i comes out as
  ``stages`` gives it, its states too;
* **a stage with the data of the one before is solved** (``stages`` does not
  solve it, spec 008, D14): its state stays where it was, within the
  tolerance of the stage;
* **with other laws the stage is another**: the same stage from the same
  state with c halved does not converge where c does;
* the state given must be of the model, and None only for the first stage.

Mutations (v0.0.26, by hand on analysis.py): the data compared also with
``force``; the stresses, the states or the displacement of ``before`` not
used; the stage solved the first one whatever ``first`` says.
"""
from __future__ import annotations

from dataclasses import replace

import _footing as ft
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb

MESH = ft.mesh_for(30.0, 30.0, 0.5, 1.5 ** 0.5)            # the coarse mesh of case 008
DEFAULTS = dict(tolerance=1e-7, max_iterations=50, steps=20, max_cuts=4)
BRITTLE = MohrCoulomb(ft.E, ft.NU, ft.C, 0.0, 0.0, residual_cohesion=0.8 * ft.C,
                      residual_phi=0.0)


def _model(fractions, material=ft.TRESCA, **settings):
    return ft.flexible(MESH, [f * ft.P_LIM for f in fractions], dict(DEFAULTS, **settings),
                       material)


def _same(a, b):
    assert a.displacement == b.displacement
    assert a.stresses == b.stresses and a.states == b.states and a.modes == b.modes
    assert a.reactions == b.reactions and a.increments == b.increments
    assert a.solved == b.solved and a.plastic == b.plastic


class TestTheSameCodeAsStages:
    def test_each_stage_from_the_one_before(self):
        model = _model([0.5, 0.9])
        first, second = analysis.run(model, RUST)
        assert any(second.plastic)
        _same(analysis.stage_from(model, 0, None, RUST), first)
        _same(analysis.stage_from(model, 1, first, RUST), second)

    def test_with_the_reference_too(self):
        model = _model([0.5, 0.9], steps=4)
        first, second = analysis.run(model, solver.REFERENCE)
        _same(analysis.stage_from(model, 1, first, solver.REFERENCE), second)

    def test_the_brittle_marks_are_carried(self):
        model = _model([0.6, 0.7], BRITTLE)
        first, second = analysis.run(model, RUST)
        assert any(a and a[0] == 1.0 for a in first.states), "nothing broke in the first stage"
        _same(analysis.stage_from(model, 1, first, RUST), second)
        # and without them the second stage is another
        clean = replace(first, states=tuple((0.0,) for _ in first.states))
        assert analysis.stage_from(model, 1, clean, RUST).states != second.states


class TestARepeatedStageIsSolved:
    def test_after_a_plastic_stage(self):
        model = _model([0.9, 0.9])
        first, second = analysis.run(model, RUST)
        assert not second.solved                          # stages does not solve it
        again = analysis.stage_from(model, 1, first, RUST)
        assert again.solved and again.increments
        worst = max(abs(a - b) for a, b in zip(again.displacement, first.displacement))
        assert worst < 1e-6 * max(abs(u) for u in first.displacement), worst

    def test_with_other_laws_it_is_another_stage(self):
        model = _model([0.5, 0.9])
        first, _second = analysis.run(model, RUST)
        weak = replace(model, materials=(em.Material(ft.TRESCA.replace(cohesion=0.5 * ft.C)),))
        try:
            analysis.stage_from(weak, 1, first, RUST)
        except solver.INCREMENT_FAILURES as err:
            assert err.reached < 1.0
        else:
            raise AssertionError("0.9 (2 + pi) c was carried with c / 2")


class TestRefused:
    def test_the_state_and_the_stage(self):
        model = _model([0.5, 0.9])
        first = analysis.stage_from(model, 0, None, RUST)
        for i, before, text in ((1, None, "None only"), (0, first, "None only"),
                                (2, first, "no stage 2")):
            try:
                analysis.stage_from(model, i, before, RUST)
            except ValueError as err:
                assert text in str(err), err
            else:
                raise AssertionError(f"stage {i} accepted")
        short = replace(first, stresses=first.stresses[:-1])
        try:
            analysis.stage_from(model, 1, short, RUST)
        except ValueError as err:
            assert "not of this model" in str(err)
        else:
            raise AssertionError("a state of another model was accepted")
