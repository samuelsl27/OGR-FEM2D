# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.31 (spec 010, T3; D16) — the identities of the water in the engine,
with the pore pressure given by the test at every integration point (the
preprocessor that computes it from a water table is part B).

The pressure of a water table at level L is p = gamma_w (L - y) below it.
Every identity here keeps the table out of the elements or above them all,
so that p is linear in every element and the integrals are exact: B is
linear in a straight six-node triangle, and the rule of three points
integrates B^T m p with p linear. They hold to rounding; the tolerances,
written before measuring (CHANGELOG_v0.0.31.md, T3): 1e-9 relative on
stresses, displacements and reactions; the same table of trials in the
strength reduction.

Invariants protected:

* **1, the hydrostatic column** (D16-1): a column held at the sides in x and
  fixed at the base, its weight gamma loaded from zero with the table at the
  top: p is exact at every point, sigma'_v = (gamma - gamma_w) z,
  sigma'_h = sigma'_z = nu / (1 - nu) sigma'_v (Davis and Selvadurai 2002,
  Eq. 2.29 and p. 38: K0 of an elastic soil), and the reactions are those
  of the totals: the base carries the whole weight, gamma H, and each side
  the thrust of the total horizontal stress, (K (gamma - gamma_w) +
  gamma_w) H^2 / 2;
* **2, submerged = dry with gamma'** (D16-2): the slope of the identities of
  spec 009 (_slope.py) with gamma_sat, the pore pressure of a table above
  its crest and the ponded water on its surface (gamma_w (L - y) normal,
  pushing, spec 010, D4) has the effective stresses and the displacements of
  the dry slope of gamma' = gamma_sat - gamma_w, elastic; and the strength
  reduction, associated, the same table of trials: the pressure on the
  surface and the buoyancy are one thing (the divergence theorem), and what
  the sides and the base take goes into their reactions;
* **3, the depth of water over the crest changes nothing** (D16-3;
  Griffiths and Lane 1999, p. 399; Duncan, Wright and Brandon 2014,
  table 6.4): two levels above the crest, the same effective stresses and
  the same table of trials;
* **8, the pressures stay fixed in the strength reduction** (D13): its
  trials see the stage's pressure, and the table is the same with one
  process and with two;
* **9, Rust = the reference**, with water: the same table of trials.

Identity 4 (p = 0 is the dry model, bit for bit) is in
test_water_engine_v0031.py (TestNothingChanges).
"""
from __future__ import annotations

import math
from dataclasses import replace
from multiprocessing import spawn

import numpy as np

import _blocks
import _slope as sl
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.initial_stress import integration_point_coordinates
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.elastic import Elastic

GAMMA_W = 10.0                       # gamma_sat = 20 (_slope.GAMMA): gamma' = 10
SETTINGS = sr.Settings(tolerance=0.01)
ELASTIC = Elastic(sl.E, sl.NU)
GRID = sl.mesh()
TOP = sl.DEPTH + sl.H                # the crest, over the base


def _pressure(m: em.EngineModel, level: float) -> tuple[float, ...]:
    return tuple(GAMMA_W * max(0.0, level - y) for _, y in integration_point_coordinates(m))


def _surface_sides(m: em.EngineModel):
    """(element, side) of the sides on the ground surface of the slope."""
    on = lambda p: abs(p[1] - sl.surface(p[0])) <= 1e-9 * TOP
    out = []
    for e, element in enumerate(m.elements):
        for k in range(3):
            a, b = m.nodes[element[k]], m.nodes[element[(k + 1) % 3]]
            if on(a) and on(b) and a[0] != b[0]:
                out.append((e, k, a, b))
    return out


def _ponded(m: em.EngineModel, level: float) -> tuple[em.EdgeLoad, ...]:
    """gamma_w (level - y) on the surface, normal and pushing."""
    return tuple(em.EdgeLoad(e, k, (-GAMMA_W * (level - a[1]), 0.0),
                             (-GAMMA_W * (level - b[1]), 0.0), normal=True)
                 for e, k, a, b in _surface_sides(m))


def _slope(law, gamma, level=None, steps=None) -> em.EngineModel:
    settings = dict(sl.SETTINGS) if steps is None else dict(sl.SETTINGS, steps=steps)
    m = sl.model(GRID, (em.Material(law, gamma),), settings=settings)
    if level is None:
        return m
    stage = replace(m.stages[0], pore_pressures=_pressure(m, level), edge_loads=_ponded(m, level))
    return replace(m, stages=(stage,))


def _wet(law, level=TOP + 2.0, **kw):
    return _slope(law, sl.GAMMA, level, **kw)


def _dry(law, **kw):
    return _slope(law, sl.GAMMA - GAMMA_W, **kw)


def _close(a, b, scale, rel=1e-9):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    assert np.max(np.abs(a - b)) <= rel * scale, np.max(np.abs(a - b)) / scale


def _table(result):
    return [(t.factor, t.converged) for t in result.trials]


class TestTheHydrostaticColumn:
    H, W, GAMMA, NU = 10.0, 1.0, 20.0, 0.3

    def _column(self):
        b = _blocks.block(True, 1, 5, self.W, self.H)
        held = {n: ((True, True) if y == 0.0 else (True, False))
                for n, (x, y) in enumerate(b.nodes) if y == 0.0 or x in (0.0, self.W)}
        stage = em.Stage(active=(True,) * len(b.elements), steps=1,
                         restraints=tuple(em.Restraint(n, *f) for n, f in sorted(held.items())))
        m = em.EngineModel(em.PLANE_STRAIN, tuple(b.nodes), tuple(b.elements),
                           (em.Material(Elastic(1.0e5, self.NU), self.GAMMA),),
                           (0,) * len(b.elements), (stage,))
        p = tuple(GAMMA_W * (self.H - y) for _, y in integration_point_coordinates(m))
        return b, replace(m, stages=(replace(stage, pore_pressures=p),)), p

    def test_the_effective_stresses(self):
        b, m, p = self._column()
        out = analysis.run(m)[0]
        k = self.NU / (1.0 - self.NU)
        scale = self.GAMMA * self.H
        for (x, y), s, q in zip(integration_point_coordinates(m), out.stresses, p):
            v = -(self.GAMMA - GAMMA_W) * (self.H - y)          # tension positive
            _close(s, (k * v, v, k * v, 0.0), scale)
            assert q == GAMMA_W * (self.H - y)
        assert out.pore_pressures == p

    def test_the_reactions_are_of_the_totals(self):
        b, m, _ = self._column()
        out = analysis.run(m)[0]
        k = self.NU / (1.0 - self.NU)
        base = sum(r[1] for n, r in out.reactions.items() if b.nodes[n][1] == 0.0)
        _close([base], [self.GAMMA * self.H * self.W], self.GAMMA * self.H * self.W)
        thrust = (k * (self.GAMMA - GAMMA_W) + GAMMA_W) * self.H ** 2 / 2.0
        for side in (0.0, self.W):
            # the side nodes above the base (the corner of the base also
            # carries part of the base's)
            r = sum(r[0] for n, r in out.reactions.items()
                    if b.nodes[n][0] == side and b.nodes[n][1] > 0.0)
            corner = next(r[0] for n, r in out.reactions.items() if b.nodes[n] == (side, 0.0))
            _close([abs(r + corner)], [thrust], thrust)


class TestSubmergedIsDryWithTheBuoyantWeight:
    def test_elastic(self):
        wet, dry = analysis.run(_wet(ELASTIC))[0], analysis.run(_dry(ELASTIC))[0]
        scale_u = max(abs(u) for u in dry.displacement)
        _close(wet.displacement, dry.displacement, scale_u)
        _close(wet.stresses, dry.stresses, (sl.GAMMA - GAMMA_W) * TOP)
        assert any(p > 0.0 for p in wet.pore_pressures)

    def test_the_strength_reduction(self):
        wet = sr.run(_wet(sl.ASSOCIATED, steps=5), 0, SETTINGS, variant=RUST).result
        dry = sr.run(_dry(sl.ASSOCIATED, steps=5), 0, SETTINGS, variant=RUST).result
        assert wet.reason == dry.reason == sr.FOUND
        assert _table(wet) == _table(dry)
        assert wet.interval == dry.interval


class TestTheDepthOverTheCrest:
    def test_elastic(self):
        a = analysis.run(_wet(ELASTIC, TOP + 2.0))[0]
        b = analysis.run(_wet(ELASTIC, TOP + 12.0))[0]
        _close(a.stresses, b.stresses, (sl.GAMMA - GAMMA_W) * TOP)
        _close(a.displacement, b.displacement, max(abs(u) for u in a.displacement))
        assert max(b.pore_pressures) - max(a.pore_pressures) == GAMMA_W * 10.0

    def test_the_strength_reduction(self):
        a = sr.run(_wet(sl.ASSOCIATED, TOP + 2.0, steps=5), 0, SETTINGS, variant=RUST).result
        b = sr.run(_wet(sl.ASSOCIATED, TOP + 12.0, steps=5), 0, SETTINGS, variant=RUST).result
        assert a.reason == sr.FOUND and _table(a) == _table(b)


class _Executable:
    """A real pool may point multiprocessing at another interpreter: put it
    back (rule 5)."""

    def __enter__(self):
        self.saved = spawn.get_executable()

    def __exit__(self, *exc):
        spawn.set_executable(self.saved)
        return False


class TestTheStrengthReductionWithWater:
    def test_the_trials_see_the_stages_pressure(self):
        m = _wet(sl.ASSOCIATED, steps=5)
        run = sr.run(m, 0, SETTINGS, variant=RUST)
        p = m.stages[0].pore_pressures
        assert all(t.payload.outcome.pore_pressures == p
                   for t in run.result.trials if t.converged)

    def test_one_and_two_processes(self):
        m = _wet(sl.ASSOCIATED, steps=5)
        one = sr.run(m, 0, SETTINGS, variant=RUST).result
        with _Executable():
            two = sr.run(m, 0, SETTINGS, variant=RUST, workers=2).result
        assert _table(one) == _table(two) and one.interval == two.interval

    def test_rust_and_the_reference(self):
        m = _wet(sl.ASSOCIATED, steps=5)
        rust = sr.run(m, 0, SETTINGS, variant=RUST).result
        ref = sr.run(m, 0, SETTINGS, variant=solver.REFERENCE).result
        assert _table(rust) == _table(ref) and rust.interval == ref.interval
        assert any(not t.converged for t in rust.trials)
