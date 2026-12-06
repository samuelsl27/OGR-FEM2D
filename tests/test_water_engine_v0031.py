# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.31 (spec 010, T1 and T2; D1, D5) — the water in the engine: a pore
pressure p and a unit weight per integration point in a stage.

The formulation (docs/motor/agua.md): the laws work in effective stresses,
sigma = sigma' - p m with m = (1, 1, 1, 0), tension positive, p positive in
compression (Zienkiewicz and Taylor 2000, Eq. 4.44); equilibrium in totals
is f_int(sigma') = f_ext + f_int(p m), the force of the pore pressure being
int B^T m p dV (Eq. 4.46); the initial stresses the engine receives are
effective, and it adds nothing to them (the owner's decision of 2026-12-06,
T3: a total field is the preprocessor's to convert).

Invariants protected:

* **without water nothing changes, bit for bit**: a stage with p = 0 at
  every point and the material's weight at every point gives the same
  displacements, stresses and reactions, ==, as the stage without water, in
  plane strain and in axisymmetry, with the reference and with Rust, on a
  plastic slope;
* **the force of the pore pressure is the pressure on the boundary**: with
  p uniform, f_int(p m) = the boundary integral of N p n (the divergence
  theorem, exact here: B is linear in a straight six-node triangle and the
  rule of three points integrates it with p; the sides, by Gauss-Legendre),
  to rounding, in plane strain and in axisymmetry (where the hoop term of
  B carries it), and it is nought on the active elements' interior nodes;
* **the engine adds nothing to the initial stresses**: with none and a
  pore pressure p, the skeleton starts unstressed and the force of p loads
  it (the stage is solved); with sigma_0 + p m given by the caller (a total
  field sigma_0 converted), nothing moves when sigma_0 is nought, and with
  a field and the weight the displacements are those of the dry model with
  sigma_0, and the effective stresses its total ones plus p;
* **a change of p is a load**: a second stage that only changes p is solved
  (``same_data`` sees the water) and moves the model; with the same p it is
  not solved;
* **the weight of each point**: the self weight with a unit weight per point
  is that of each point (``body_forces_at``), and equal to the material's,
  bit for bit, when all are the material's;
* **the outcome says the pressure**: ``StageOutcome.pore_pressures`` is the
  stage's, None on the points of inactive elements, and None without water.
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np

import _blocks
import _slope as sl
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import loads, solver
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.engine.reference.quadrature import rule_for

ROCK = Elastic(1.0e5, 0.3)


def _block(analysis_kind=em.PLANE_STRAIN, nx=2, ny=3, w=2.0, h=3.0, x0=0.0, weight=0.0,
           **stage):
    """A block of six-node triangles: base fixed, sides held in x, top free."""
    b = _blocks.block(True, nx, ny, w, h, x0)
    held = {}
    for n, (x, y) in enumerate(b.nodes):
        if y == 0.0:
            held[n] = (True, True)
        elif x in (x0, x0 + w):
            held[n] = (True, False)
    restraints = tuple(em.Restraint(n, *f) for n, f in sorted(held.items()))
    s = em.Stage(active=(True,) * len(b.elements), restraints=restraints, steps=2, **stage)
    return b, em.EngineModel(analysis_kind, tuple(b.nodes), tuple(b.elements),
                             (em.Material(ROCK, weight),), (0,) * len(b.elements), (s,))


def _with_water(m: em.EngineModel, p=None, weights=None, stage=0) -> em.EngineModel:
    stages = list(m.stages)
    stages[stage] = replace(stages[stage], pore_pressures=p, unit_weights=weights)
    return replace(m, stages=tuple(stages))


def _points(m: em.EngineModel):
    engine = solver.Model(list(m.nodes), list(m.elements),
                          [m.materials[k].law for k in m.element_material], frozenset(),
                          m.analysis)
    return solver.integration_points(engine)


def _same(a: analysis.StageOutcome, b: analysis.StageOutcome):
    assert a.displacement == b.displacement
    assert a.stresses == b.stresses
    assert a.reactions == b.reactions
    assert a.plastic == b.plastic


class TestNothingChanges:
    def test_p_nought_and_the_materials_weight_on_a_plastic_slope(self):
        grid = sl.mesh()
        dry = sl.model(grid, settings=dict(sl.SETTINGS, steps=4))
        n = dry.n_points
        wet = _with_water(dry, (0.0,) * n, (sl.GAMMA,) * n)
        for variant in (solver.REFERENCE, RUST):
            a, b = analysis.run(dry, variant)[0], analysis.run(wet, variant)[0]
            _same(a, b)
            assert any(a.plastic)                         # the laws worked
            assert a.pore_pressures is None and b.pore_pressures == (0.0,) * n

    def test_in_axisymmetry(self):
        _, dry = _block(em.AXISYMMETRIC, weight=20.0, x0=1.0)
        n = dry.n_points
        _same(analysis.run(dry)[0], analysis.run(_with_water(dry, (0.0,) * n, (20.0,) * n))[0])


def _boundary_sides(m: em.EngineModel):
    """(element, side) of every side that belongs to one element only."""
    count = {}
    for e, element in enumerate(m.elements):
        for k in range(3):
            key = frozenset((element[k], element[(k + 1) % 3]))
            count.setdefault(key, []).append((e, k))
    return [found[0] for found in count.values() if len(found) == 1]


class TestThePoreForce:
    def _check(self, kind, x0):
        p = 37.5
        _, m = _block(kind, x0=x0)
        m = _with_water(m, (p,) * m.n_points)
        f = analysis.pore_force(m, 0)
        expected = np.zeros_like(f)
        axi = kind == em.AXISYMMETRIC
        for e, k in _boundary_sides(m):
            nodes = [m.elements[e][j] for j in loads.side_nodes(6, k)]
            for n, (fx, fy) in zip(nodes, loads.edge_forces([m.nodes[j] for j in nodes],
                                                             (p, 0.0), (p, 0.0), True, axi)):
                expected[2 * n] += fx
                expected[2 * n + 1] += fy
        scale = np.max(np.abs(expected))
        assert scale > 0.0
        assert np.max(np.abs(f - expected)) <= 1e-12 * scale, np.max(np.abs(f - expected)) / scale

    def test_plane_strain(self):
        self._check(em.PLANE_STRAIN, 0.0)

    def test_axisymmetry(self):
        # off the axis and on it (the side on r = 0 carries nothing)
        self._check(em.AXISYMMETRIC, 1.0)
        self._check(em.AXISYMMETRIC, 0.0)

    def test_only_the_active_elements(self):
        _, m = _block()
        p = (10.0,) * m.n_points
        half = tuple(e < len(m.elements) // 2 for e in range(len(m.elements)))
        whole = analysis.pore_force(_with_water(m, p), 0)
        part = analysis.pore_force(_with_water(replace(m, stages=(replace(
            m.stages[0], active=half),)), p), 0)
        assert np.max(np.abs(whole - part)) > 0.0
        used = {n for e, on in enumerate(half) if on for n in m.elements[e]}
        assert all(part[2 * n] == part[2 * n + 1] == 0.0
                   for n in range(len(m.nodes)) if n not in used)

    def test_the_stage_load_carries_it(self):
        _, m = _block(weight=20.0)
        p = tuple(float(k % 5) for k in range(m.n_points))
        wet = _with_water(m, p)
        assert np.array_equal(analysis.stage_load(wet, 0),
                              analysis.stage_load(m, 0) + analysis.pore_force(wet, 0))


class TestTheInitialStresses:
    def test_nothing_is_added(self):
        # no initial stress: the skeleton starts unstressed and p loads it
        b, m = _block()
        p = tuple(1.0 + 0.1 * k for k in range(m.n_points))
        out = analysis.run(_with_water(m, p))[0]
        assert out.solved and max(abs(u) for u in out.displacement) > 0.0
        assert out.pore_pressures == p

    def test_a_total_field_of_nought_converted(self):
        # sigma_0 = 0 converted by the caller: sigma'_0 = p m; nothing moves
        b, m = _block()
        p = tuple(1.0 + 0.1 * k for k in range(m.n_points))
        m = replace(m, initial_stresses=tuple((q, q, q, 0.0) for q in p))
        out = analysis.run(_with_water(m, p))[0]
        assert not out.solved
        assert all(u == 0.0 for u in out.displacement)
        assert out.stresses == [(q, q, q, 0.0) for q in p]

    def test_a_total_field_converted(self):
        # a total field and the weight, dry and with water (the field given
        # as sigma_0 + p m): the same displacements, and the effective
        # stresses are the total ones plus p
        b, m = _block(weight=20.0)
        s0 = tuple((-100.0 - k, -60.0, -80.0, 3.0) for k in range(m.n_points))
        p = tuple(30.0 + 0.5 * k for k in range(m.n_points))
        dry = analysis.run(replace(m, initial_stresses=s0))[0]
        converted = tuple((s[0] + q, s[1] + q, s[2] + q, s[3]) for s, q in zip(s0, p))
        wet = analysis.run(_with_water(replace(m, initial_stresses=converted), p))[0]
        scale = max(abs(u) for u in dry.displacement)
        assert scale > 0.0
        assert max(abs(a - b) for a, b in zip(dry.displacement, wet.displacement)) <= 1e-9 * scale
        for s, e, q in zip(dry.stresses, wet.stresses, p):
            assert max(abs(e[k] - (s[k] + (q if k < 3 else 0.0))) for k in range(4)) <= 1e-9 * 100


class TestAChangeOfPressure:
    def _two(self, p1, p2):
        _, m = _block(weight=20.0)
        s = m.stages[0]
        return replace(m, stages=(replace(s, pore_pressures=p1), replace(s, pore_pressures=p2)))

    def test_is_a_load(self):
        n = _block()[1].n_points
        a, b = analysis.run(self._two((10.0,) * n, (25.0,) * n))
        assert b.solved and b.displacement != a.displacement
        assert b.pore_pressures == (25.0,) * n

    def test_the_same_is_not(self):
        n = _block()[1].n_points
        a, b = analysis.run(self._two((10.0,) * n, (10.0,) * n))
        assert not b.solved and b.displacement == a.displacement

    def test_same_data_sees_the_water(self):
        s = em.Stage(active=(True,))
        assert analysis.same_data(s, s)
        assert not analysis.same_data(s, replace(s, pore_pressures=(1.0,)))
        assert not analysis.same_data(s, replace(s, unit_weights=(1.0,)))


class TestTheWeightOfEachPoint:
    def test_equal_to_the_materials(self):
        b, m = _block(weight=20.0)
        shape = solver.SHAPES[6]
        rule = rule_for(6, m.analysis)
        for element in m.elements:
            xy = [m.nodes[n] for n in element]
            assert (loads.body_forces_at(shape, xy, [20.0] * len(rule.points), rule)
                    == loads.body_forces(shape, xy, (0.0, -20.0), rule))

    def test_of_each_point(self):
        b, m = _block()
        rule = rule_for(6, m.analysis)
        per = len(rule.points)
        weights = tuple(float(1 + k % per) for k in range(m.n_points))
        f = analysis.stage_load(_with_water(m, weights=weights), 0)
        # the vertical force is minus the integral of the weight: the sum of
        # the weight of each point times its area weight
        expected = -sum(pt.weight * w for pt, w in zip(_points(m), weights))
        assert abs(f[1::2].sum() - expected) <= 1e-12 * abs(expected)
        assert np.all(f[0::2] == 0.0)

    def test_inactive_elements_weigh_nothing(self):
        b, m = _block()
        half = tuple(e % 2 == 0 for e in range(len(m.elements)))
        m = replace(m, stages=(replace(m.stages[0], active=half,
                                       unit_weights=(5.0,) * m.n_points),))
        f = analysis.stage_load(m, 0)
        rule = rule_for(6, m.analysis)
        on = [pt for g, pt in enumerate(_points(m)) if half[g // len(rule.points)]]
        expected = -5.0 * sum(pt.weight for pt in on)
        assert abs(f[1::2].sum() - expected) <= 1e-12 * abs(expected)


class TestTheOutcome:
    def test_inactive_points_have_none(self):
        _, m = _block(weight=20.0)
        per = m.n_points // len(m.elements)
        half = tuple(e < len(m.elements) // 2 for e in range(len(m.elements)))   # the bottom
        s = m.stages[0]
        m = replace(m, stages=(s, replace(s, active=half)))
        p = (3.0,) * m.n_points
        m = _with_water(_with_water(m, p, stage=0), p, stage=1)
        out = analysis.run(m)[1]
        assert out.pore_pressures == tuple(3.0 if half[g // per] else None
                                           for g in range(m.n_points))
