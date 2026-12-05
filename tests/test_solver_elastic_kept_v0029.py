# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.29 (spec 011, A3; D3) — the elastic stiffness of a stage and its
factorisation kept, inside a scope of ``solver.elastic_kept``, for the next
solve with the same geometry, the same E and nu and the same free degrees
of freedom (``solver._elastic_of``): the trials of the strength reduction
solve one stage again and again with reduced laws, whose E and nu are the
stage's.

The model: the flexible footing of case 008 on its coarse mesh (532 T6),
Tresca, at 0.9 (2 + pi) c, with the default settings of the engine.

Invariants protected:

* **the same bits**: a stage solved with the stiffness kept is, bit for
  bit, the stage solved with it made anew (displacements, stresses,
  increments), the first solve and the next;
* **another stage does not take it**: other E (or nu), other free degrees
  of freedom (another restraint) or another geometry is solved with its own,
  bit for bit as with nothing kept;
* **only the last two are kept** (memory: a factorisation of a fine mesh is
  tens of megabytes), and nothing is kept when the number kept is 0;
* **nothing is kept outside a scope** (no state of the module from one
  solve to another, rule 5), and the search in one process opens one for
  its trials.

Mutations (v0.0.29, by hand on solver.py): the key without E and nu; the
key without the free degrees of freedom; no limit to what is kept. Each one
makes a test fail.
"""
from __future__ import annotations

import contextlib
from dataclasses import replace

import _footing as ft
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import solver

MESH = ft.mesh_for(30.0, 30.0, 0.5, 1.5 ** 0.5)
DEFAULTS = dict(tolerance=1e-7, max_iterations=50, steps=10, max_cuts=4)


@contextlib.contextmanager
def _kept(keep):
    """A scope keeping ``keep`` stiffnesses, from none, which it yields."""
    old = solver.ELASTIC_KEEP
    solver.ELASTIC_KEEP = keep
    try:
        with solver.elastic_kept() as kept:
            yield kept
    finally:
        solver.ELASTIC_KEEP = old


def _model(material=ft.TRESCA, fraction=0.9):
    return ft.flexible(MESH, [fraction * ft.P_LIM], DEFAULTS, material)


def _solved(model):
    return analysis.stage_from(model, 0, None, RUST)


def _same(a, b):
    assert a.displacement == b.displacement and a.stresses == b.stresses
    assert a.increments == b.increments and a.states == b.states


class TestTheSameBits:
    def test_kept_or_made(self):
        model = _model()
        with _kept(0) as kept:
            fresh = _solved(model)
            assert kept == {}
        with _kept(2) as kept:
            first = _solved(model)
            assert len(kept) == 1
            again = _solved(model)
        _same(fresh, first)
        _same(fresh, again)
        assert any(fresh.plastic)


class TestAnotherStage:
    def test_other_elastic_properties(self):
        stiffer = _model(ft.TRESCA.replace(young=2.0 * ft.E))
        other_nu = _model(ft.TRESCA.replace(poisson=0.3))
        with _kept(0):
            fresh = [_solved(stiffer), _solved(other_nu)]
        with _kept(2):
            _solved(_model())
            kept = [_solved(stiffer), _solved(other_nu)]
        for a, b in zip(fresh, kept):
            _same(a, b)

    def test_other_free_dofs_and_geometry(self):
        base = _model()
        stage = base.stages[0]
        held = replace(stage, restraints=stage.restraints + (em.Restraint(
            next(n for n, (x, y) in enumerate(MESH.nodes) if (x, y) == (ft.B, 0.0)),
            True, False),))
        other_free = replace(base, stages=(held,))
        other_mesh = ft.flexible(ft.mesh_for(30.0, 30.0, 0.75, 1.5 ** 0.5), [0.9 * ft.P_LIM],
                                 DEFAULTS)
        with _kept(0):
            fresh = [_solved(other_free), _solved(other_mesh)]
        with _kept(2):
            _solved(base)
            kept = [_solved(other_free)]
            _solved(base)
            kept.append(_solved(other_mesh))
        for a, b in zip(fresh, kept):
            _same(a, b)


class TestHowManyKept:
    def test_the_last_two(self):
        with _kept(2) as kept:
            _solved(_model(fraction=0.5))
            _solved(_model(ft.TRESCA.replace(young=2.0 * ft.E)))
            _solved(_model(ft.TRESCA.replace(young=3.0 * ft.E)))
            assert len(kept) == 2
            youngs = {k[-2][0][0] for k in kept}          # the (E, nu) of every element
            assert youngs == {2.0 * ft.E, 3.0 * ft.E}

    def test_nothing_outside_a_scope(self):
        assert solver._KEPT.get() is None
        _solved(_model())                         # no scope: made, not kept
        assert solver._KEPT.get() is None
        from ogr_fem2d.engine import strength_reduction as sr
        seen = []
        real = solver._elastic_of

        def spy(model, free, factorise):
            seen.append(solver._KEPT.get() is not None)
            return real(model, free, factorise)
        solver._elastic_of = spy
        try:
            sr.run(_model(), 0, sr.Settings(tolerance=0.2), variant=RUST)
        finally:
            solver._elastic_of = real
        assert seen and all(seen)
