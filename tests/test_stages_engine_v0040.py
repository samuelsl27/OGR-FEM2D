# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.40 (spec 012, part A: T1 to T5; D1, D2, D3, D6, D7, D12) — the
construction in the engine: what enters a stage, the material of each stage,
the excavation force held, and the pieces of a stage.

The formulation is in docs/motor/fases.md. Every identity here is linear
(elastic), so it holds to rounding: the six-node triangle represents
exactly the linear stress and the quadratic displacement of a column under
its own weight, and the integrals of a constant field are exact with the
rule of three points.

Invariants protected:

* **the input** (T1): ``Stage.element_material`` and ``Stage.held`` with
  their rules, each naming its stage and element: the held fraction only on
  an element out, from 0 to 1, not rising while it stays out, nought before
  it comes back; an explicit table equal to the model's, or held = 0
  everywhere, gives the same numbers, ==, as None;
* **a filled column** (identity 5, D2): a fill of thickness t and unit
  weight g placed on a ground in equilibrium enters unstressed (the initial
  stress it carried is not kept); the ground settles under q = g t as a
  column, -q y / M (M the oedometric modulus), and the fill, from its
  placement, -q Hg / M_g - g (t s - s^2 / 2) / M_f, s the height over the
  ground; its stress is -g (t - s) and nu / (1 - nu) of it across;
* **a trench filled again** (identity 6): the nodes that come back start at
  nought (displacement after their placement), not with the displacement
  they kept while out; the elements that come back, unstressed;
* **a change of material** (identity 3, D3): with the same weight and
  another E, the stage has no load and nothing moves; with another weight,
  it moves what the extra weight on the new stiffness moves; to a weaker
  plastic law, the stresses are returned to its surface (without that the
  stage would have no load and leave them outside); the state variables of
  the points that change go back to nought, the others keep theirs;
* **the excavation force held** (identities 1 and 2, D1): with the whole
  force held the stage has no load; with a fraction lambda released, the
  displacement is lambda times that of releasing it all; lambda and then
  the rest is releasing it all at once, in the first stage and in a later
  one; excavating in one stage or in two gives the same final state;
* **releasing a restraint** (identity 4, D6) is the reaction, reversed, on
  the model without it;
* **a piece without restraints** (identity 7, D7) is refused with its
  elements, before solving; a model of one piece is refused as before;
* **the strength reduction** (identity 8) on a stage with forces held from
  an earlier one and with a change of material: the trial with F = 1 is the
  stage as computed, bit for bit, and 1 and 2 processes give the same;
* **Rust is the reference** (identity 9) in all of them.

Mutations (v0.0.40, by hand on engine/analysis.py, model.py, solver.py and
strength_reduction.py): listed in spec/completed/012-fases-de-construccion/
tasks.md, T1 to T5.
"""
from __future__ import annotations

import math
from dataclasses import replace
from multiprocessing import spawn

import _blocks
import _slope as sl
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as m
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb

VARIANTS = (solver.REFERENCE, RUST)
TIGHT = dict(tolerance=1e-12, steps=1)


def oedometric(e, nu):
    return e * (1.0 - nu) / ((1.0 + nu) * (1.0 - 2.0 * nu))


def close(a, b, scale, rel=1e-9):
    assert abs(a - b) <= rel * scale, (a, b, scale)


# ------------------------------------------------------------------ models
def column(nx=1, ny=4, w=1.0, h=4.0):
    """A column of six-node triangles: the base fixed, the sides held in x
    (every side node, whatever stage it enters in)."""
    b = _blocks.block(True, nx, ny, w, h)
    held = {}
    for n, (x, y) in enumerate(b.nodes):
        if y == 0.0:
            held[n] = (True, True)
        elif x in (0.0, w):
            held[n] = (True, False)
    return b, tuple(m.Restraint(n, *f) for n, f in sorted(held.items()))


def row_of(b, e):
    """The row of cells of element e (two triangles a cell)."""
    return e // (2 * (b.columns // 2))


def boxed(nx=3, ny=3, w=3.0, h=3.0):
    """A block held in x and y on its whole outline, with a constant field:
    nothing moves until something is taken out."""
    b = _blocks.block(True, nx, ny, w, h)
    out = tuple(m.Restraint(n, True, True) for n, (x, y) in enumerate(b.nodes)
                if x in (0.0, w) or y in (0.0, h))
    return b, out


FIELD = (-1.0, -2.0, -1.5, 0.3)


def boxed_model(stages, b):
    return m.EngineModel(m.PLANE_STRAIN, tuple(b.nodes), tuple(b.elements),
                         (m.Material(Elastic(1000.0, 0.25)),), (0,) * len(b.elements),
                         tuple(stages), (FIELD,) * (3 * len(b.elements)))


def centre_cells(b, cells):
    """The elements of the cells (i, j) given (3 x 3 block: (1, 1) is the
    centre)."""
    nx = (b.columns - 1) // 2
    return {2 * (j * nx + i) + k for i, j in cells for k in (0, 1)}


def displaced(outcome, nodes):
    return [(outcome.displacement[2 * n], outcome.displacement[2 * n + 1]) for n in nodes]


# ------------------------------------------------------------------ T1
class TestTheInput:
    def _base(self, stages):
        b, rs = boxed()
        return boxed_model([m.Stage(active=a, restraints=rs, held=h, **TIGHT)
                            for a, h in stages], b)

    def _rules(self, model):
        return [(p.rule, p.where) for p in m.problems(model)]

    def test_the_rules_of_held(self):
        n = 18
        out = tuple(e not in (8, 9) for e in range(n))         # the centre cell out
        one = lambda e, v: tuple(v if k == e else 0.0 for k in range(n))
        allin = (True,) * n
        assert self._rules(self._base([(out, one(8, 0.5))])) == []
        for model, where in (
                (self._base([(out, one(8, 1.5))]), "stage 0, elements"),
                (self._base([(out, one(8, math.nan))]), "stage 0, elements"),
                (self._base([(out, one(3, 0.5))]), "stage 0, element 3"),          # active
                (self._base([(out, one(8, 0.2)), (out, one(8, 0.4))]),
                 "stage 1, element 8"),                                            # rises
                (self._base([(out, one(8, 0.2)), (allin, None)]),
                 "stage 1, element 8"),                                            # comes back
                (self._base([(out, (0.0,) * 5)]), "stage 0, elements")):
            found = self._rules(model)
            assert found and all(r == "held" for r, _ in found), found
            assert any(where in w for _, w in found), (where, found)
        # going down while out, and back once released, are fine
        assert self._rules(self._base([(out, one(8, 0.4)), (out, one(8, 0.2)),
                                       (out, None), (allin, None)])) == []

    def test_explicit_tables_are_none(self):
        b, rs = boxed()
        out = tuple(e not in (8, 9) for e in range(18))
        plain = boxed_model([m.Stage(active=out, restraints=rs, **TIGHT)], b)
        for stage in (dict(element_material=(0,) * 18), dict(held=(0.0,) * 18)):
            other = replace(plain, stages=(replace(plain.stages[0], **stage),))
            for v in VARIANTS:
                a, c = analysis.run(plain, v)[0], analysis.run(other, v)[0]
                assert a.displacement == c.displacement and a.stresses == c.stresses
                assert a.reactions == c.reactions


# ------------------------------------------------------------------ T2
class TestWhatEnters:
    def test_a_filled_column(self):
        b, rs = column()
        n = len(b.elements)
        ground = [row_of(b, e) < 2 for e in range(n)]
        eg, nug, gg = 1.0e4, 0.25, 18.0
        ef, nuf, gf = 5.0e3, 0.3, 20.0
        hg, t = 2.0, 2.0
        stresses = []
        for e in range(n):
            stresses += [(0.0,) * 4 if ground[e] else (-5.0, -7.0, -5.0, 1.0)] * 3
        model = m.EngineModel(
            m.PLANE_STRAIN, tuple(b.nodes), tuple(b.elements),
            (m.Material(Elastic(eg, nug), gg), m.Material(Elastic(ef, nuf), gf)),
            tuple(0 if g else 1 for g in ground),
            (m.Stage(active=tuple(ground), restraints=rs, **TIGHT),
             m.Stage(active=(True,) * n, restraints=rs, **TIGHT)),
            tuple(stresses))
        mg, mf, q = oedometric(eg, nug), oedometric(ef, nuf), gf * t
        results = []
        for v in VARIANTS:
            first, second = analysis.run(model, v)
            assert second.entered_elements == tuple(e for e in range(n) if not ground[e])
            assert set(second.entered_nodes) == {k for k, (x, y) in enumerate(b.nodes)
                                                 if y > hg}
            scale = q * hg / mg + gf * t * t / (2 * mf)
            for k, (x, y) in enumerate(b.nodes):
                u0, v0 = displaced(first, [k])[0]
                u1, v1 = displaced(second, [k])[0]
                close(u1, 0.0, scale)
                if y <= hg:
                    close(v1 - v0, -q * y / mg, scale)
                else:
                    s = y - hg
                    close(v1, -q * hg / mg - gf * (t * s - s * s / 2) / mf, scale)
            points = solver.integration_points(solver.Model(
                b.nodes, b.elements, [Elastic(1.0, 0.0)] * n, frozenset()))
            for g, (p, stress) in enumerate(zip(points, second.stresses)):
                y = p.xy[1]
                if not ground[g // 3]:
                    want, k0 = -gf * (hg + t - y), nuf / (1 - nuf)
                else:
                    want, k0 = -(gg * (hg - y) + q), nug / (1 - nug)
                for got, exp in zip(stress, (k0 * want, want, k0 * want, 0.0)):
                    close(got, exp, q + gg * hg)
            results.append(second)
        _same_numbers(*results)

    def test_a_trench_filled_again(self):
        b, rs = column()
        n = len(b.elements)
        top = [row_of(b, e) == 3 for e in range(n)]
        e, nu, g = 1.0e4, 0.25, 18.0
        dug = tuple(not x for x in top)
        model = m.EngineModel(
            m.PLANE_STRAIN, tuple(b.nodes), tuple(b.elements), (m.Material(Elastic(e, nu), g),),
            (0,) * n,
            (m.Stage(active=(True,) * n, restraints=rs, **TIGHT),
             m.Stage(active=dug, restraints=rs, **TIGHT),
             m.Stage(active=(True,) * n, restraints=rs, **TIGHT)))
        mo, q, hg, t = oedometric(e, nu), g * 1.0, 3.0, 1.0
        results = []
        for v in VARIANTS:
            weighed, out, back = analysis.run(model, v)
            back_nodes = {k for k, (x, y) in enumerate(b.nodes) if y > hg}
            assert set(back.entered_nodes) == back_nodes and set(out.removed_nodes) == back_nodes
            assert back.entered_elements == tuple(k for k in range(n) if top[k])
            scale = g * 16 / mo
            for k, (x, y) in enumerate(b.nodes):
                if y > hg:
                    s = y - hg
                    assert abs(weighed.displacement[2 * k + 1]) > 0.1 * scale
                    close(back.displacement[2 * k + 1],
                          -q * hg / mo - g * (t * s - s * s / 2) / mo, scale)
                else:
                    close(back.displacement[2 * k + 1] - out.displacement[2 * k + 1],
                          -q * y / mo, scale)
            results.append(back)
        _same_numbers(*results)


# ------------------------------------------------------------------ T3
def _weighed_block(materials, second=None, gamma=10.0):
    b, rs = column(nx=2, ny=2, w=2.0, h=2.0)
    n = len(b.elements)
    stages = [m.Stage(active=(True,) * n, restraints=rs, **TIGHT)]
    if second is not None:
        stages.append(m.Stage(active=(True,) * n, restraints=rs, element_material=second,
                              **TIGHT))
    return b, m.EngineModel(m.PLANE_STRAIN, tuple(b.nodes), tuple(b.elements),
                            tuple(materials), (0,) * n, tuple(stages))


class TestAChangeOfMaterial:
    def test_elastic(self):
        g = 10.0
        mats = (m.Material(Elastic(1.0e4, 0.25), g), m.Material(Elastic(3.0e3, 0.3), g),
                m.Material(Elastic(3.0e3, 0.3), 2 * g))
        b, _ = _weighed_block(mats)
        n = len(b.elements)
        upper = tuple(1 if row_of(b, e) == 1 else 0 for e in range(n))
        heavier = tuple(2 if row_of(b, e) == 1 else 0 for e in range(n))
        results = []
        for v in VARIANTS:
            _, same = _weighed_block(mats, upper)
            a0, a1 = analysis.run(same, v)
            assert not a1.solved
            assert a1.displacement == a0.displacement and a1.stresses == a0.stresses
            _, heavy = _weighed_block(mats, heavier)
            h0, h1 = analysis.run(heavy, v)
            assert h1.solved
            # the increment: the extra weight on the stiffness of the stage
            _, alone = _weighed_block((m.Material(Elastic(1.0e4, 0.25), 0.0),
                                       m.Material(Elastic(3.0e3, 0.3), g)))
            alone = replace(alone, element_material=upper)
            c = analysis.run(alone, v)[0]
            scale = max(abs(x) for x in c.displacement)
            assert scale > 0.0
            for a, b0, cc in zip(h1.displacement, h0.displacement, c.displacement):
                close(a - b0, cc, scale)
            results.append(h1)
        _same_numbers(*results)

    def test_to_a_weaker_law_the_stresses_are_returned(self):
        g = 20.0
        weak = MohrCoulomb(1.0e4, 0.25, 0.5, math.radians(5.0), 0.0)
        mats = (m.Material(Elastic(1.0e4, 0.25), g), m.Material(weak, g))
        b, _ = _weighed_block(mats)
        n = len(b.elements)
        upper = tuple(1 if row_of(b, e) == 1 else 0 for e in range(n))
        _, model = _weighed_block(mats, upper)
        model = replace(model, stages=(model.stages[0], replace(
            model.stages[1], tolerance=1e-9, steps=4, max_iterations=50, max_cuts=4)))
        for v in VARIANTS:
            first, second = analysis.run(model, v)
            outside = [_mc_excess(weak, s) for e in range(n) if upper[e]
                       for s in first.stresses[3 * e:3 * e + 3]]
            assert max(outside) > 1.0                 # the stresses of stage 0 lie outside
            assert second.solved
            inside = [_mc_excess(weak, s) for e in range(n) if upper[e]
                      for s in second.stresses[3 * e:3 * e + 3]]
            assert max(inside) < 1e-6, max(inside)

    def test_the_state_variables_go_back_to_nought(self):
        brittle = MohrCoulomb(1.0e4, 0.25, 500.0, math.radians(30.0), 0.0, None, 400.0,
                              math.radians(25.0))
        other = MohrCoulomb(1.0e4, 0.25, 600.0, math.radians(30.0), 0.0, None, 400.0,
                            math.radians(25.0))
        mats = (m.Material(brittle, 10.0), m.Material(other, 10.0))
        b, _ = _weighed_block(mats)
        n = len(b.elements)
        upper = tuple(1 if row_of(b, e) == 1 else 0 for e in range(n))
        _, model = _weighed_block(mats, upper)
        for v in VARIANTS:
            first = analysis.stage_from(model, 0, None, v)
            marked = replace(first, states=tuple((1.0,) for _ in first.states))
            second = analysis.stage_from(model, 1, marked, v)
            for e in range(n):
                want = (0.0,) if upper[e] else (1.0,)
                assert all(tuple(s) == want for s in second.states[3 * e:3 * e + 3]), (e, v)


def _mc_excess(law, stress):
    """sigma_max - sigma_min + (sigma_max + sigma_min) sin phi - 2 c cos
    phi over the three principal stresses (tension positive): > 0 outside
    the Mohr-Coulomb surface."""
    sxx, syy, szz, txy = stress
    c, r = 0.5 * (sxx + syy), math.hypot(0.5 * (sxx - syy), txy)
    principal = sorted((c + r, c - r, szz))
    hi, lo = principal[-1], principal[0]
    return (hi - lo) + (hi + lo) * math.sin(law.phi) - 2 * law.cohesion * math.cos(law.phi)


# ------------------------------------------------------------------ T4
class TestTheForceHeld:
    def _centre(self, held_by_stage, first_all=False):
        b, rs = boxed()
        n = len(b.elements)
        hole = centre_cells(b, [(1, 1)])
        out = tuple(e not in hole for e in range(n))
        stages = [m.Stage(active=(True,) * n, restraints=rs, **TIGHT)] if first_all else []
        for h in held_by_stage:
            stages.append(m.Stage(active=out, restraints=rs, **TIGHT,
                                  held=None if h is None else
                                  tuple(h if e in hole else 0.0 for e in range(n))))
        return b, boxed_model(stages, b)

    def test_all_held_is_no_load_and_a_fraction_is_that_fraction(self):
        results = []
        for v in VARIANTS:
            for first_all in (False, True):
                k = 1 if first_all else 0
                _, full = self._centre([None], first_all)
                whole = analysis.run(full, v)[k]
                scale = max(abs(x) for x in whole.displacement)
                assert scale > 0.0
                _, held = self._centre([1.0], first_all)
                assert not analysis.run(held, v)[k].solved
                for fraction in (0.25, 0.6):
                    _, part = self._centre([1.0 - fraction], first_all)
                    got = analysis.run(part, v)[k]
                    for a, c in zip(got.displacement, whole.displacement):
                        close(a, fraction * c, scale)
                _, two = self._centre([0.4, 0.0], first_all)
                a, c = analysis.run(two, v)[k:k + 2]
                for x, y, z in zip(a.displacement, c.displacement, whole.displacement):
                    close(x, 0.6 * z, scale)
                    close(y, z, scale)
                for s, w in zip(c.stresses, whole.stresses):
                    if w is not None:
                        for p, q in zip(s, w):
                            close(p, q, 2.0)
                assert set(c.excavation_forces) == centre_cells(_blocks.block(True, 3, 3, 3.0, 3.0),
                                                                [(1, 1)])
                results.append(c)
        _same_numbers(results[0], results[2])

    def test_with_the_weight_all_held_is_no_load(self):
        """E carries the weight the element bore: in a later stage, that of
        the stage before; in the first, that of the first stage, the initial
        state being the column's own gravitational stress."""
        b, rs = column()
        n = len(b.elements)
        top = [row_of(b, e) == 3 for e in range(n)]
        g, h = 18.0, 4.0
        dug = tuple(not x for x in top)
        hold = tuple(1.0 if x else 0.0 for x in top)
        rock = m.Material(Elastic(1.0e4, 0.25), g)
        later = m.EngineModel(m.PLANE_STRAIN, tuple(b.nodes), tuple(b.elements), (rock,),
                              (0,) * n, (m.Stage(active=(True,) * n, restraints=rs, **TIGHT),
                                         m.Stage(active=dug, restraints=rs, held=hold, **TIGHT)))
        points = solver.integration_points(solver.Model(
            b.nodes, b.elements, [Elastic(1.0, 0.0)] * n, frozenset()))
        gravity = tuple((-g * (h - p.xy[1]) / 3.0, -g * (h - p.xy[1]), -g * (h - p.xy[1]) / 3.0,
                         0.0) for p in points)
        first = m.EngineModel(m.PLANE_STRAIN, tuple(b.nodes), tuple(b.elements), (rock,),
                              (0,) * n, (m.Stage(active=dug, restraints=rs, held=hold,
                                                 **TIGHT),), gravity)
        # the element out takes another material in the stage it leaves: E is
        # still that of the weight it bore in the stage before
        heavier = replace(later, materials=(rock, m.Material(Elastic(1.0e4, 0.25), 2 * g)),
                          stages=(later.stages[0], replace(
                              later.stages[1], element_material=tuple(int(x) for x in top))))
        for v in VARIANTS:
            weighed, held = analysis.run(later, v)
            assert weighed.solved and not held.solved
            assert not analysis.run(heavier, v)[1].solved
            assert not analysis.run(first, v)[0].solved
            released = analysis.run(replace(first, stages=(replace(first.stages[0],
                                                                    held=None),)), v)[0]
            assert released.solved

    def test_one_stage_or_two(self):
        b, rs = boxed()
        n = len(b.elements)
        first, both = centre_cells(b, [(1, 1)]), centre_cells(b, [(1, 1), (2, 1)])
        once = boxed_model([m.Stage(active=tuple(e not in both for e in range(n)),
                                    restraints=rs, **TIGHT)], b)
        twice = boxed_model([m.Stage(active=tuple(e not in first for e in range(n)),
                                     restraints=rs, **TIGHT),
                             m.Stage(active=tuple(e not in both for e in range(n)),
                                     restraints=rs, **TIGHT)], b)
        stays = sorted({k for e in range(n) if e not in both for k in b.elements[e]})
        for v in VARIANTS:
            a = analysis.run(once, v)[0]
            c = analysis.run(twice, v)[1]
            scale = max(abs(x) for x in a.displacement)
            for (x1, y1), (x2, y2) in zip(displaced(a, stays), displaced(c, stays)):
                close(x1, x2, scale)
                close(y1, y2, scale)


# ------------------------------------------------------------------ T5
class TestRestraints:
    def test_releasing_one_is_its_reaction_reversed(self):
        b, _ = column(nx=2, ny=2, w=2.0, h=2.0)
        n = len(b.elements)
        base = [k for k, (x, y) in enumerate(b.nodes) if y == 0.0]
        left = [k for k, (x, y) in enumerate(b.nodes) if x == 0.0 and y > 0.0]
        right = [k for k, (x, y) in enumerate(b.nodes) if x == 2.0 and y > 0.0]
        held = (tuple(m.Restraint(k, True, True) for k in base)
                + tuple(m.Restraint(k, True, False) for k in left))
        rock = m.Material(Elastic(1.0e4, 0.25), 18.0)
        model = m.EngineModel(m.PLANE_STRAIN, tuple(b.nodes), tuple(b.elements), (rock,),
                              (0,) * n, (
            m.Stage(active=(True,) * n, restraints=held + tuple(m.Restraint(k, True, False)
                                                                for k in right), **TIGHT),
            m.Stage(active=(True,) * n, restraints=held, **TIGHT)))
        for v in VARIANTS:
            first, second = analysis.run(model, v)
            pushed = m.EngineModel(m.PLANE_STRAIN, tuple(b.nodes), tuple(b.elements),
                                   (m.Material(Elastic(1.0e4, 0.25), 0.0),), (0,) * n, (
                m.Stage(active=(True,) * n, restraints=held, nodal_loads=tuple(
                    m.NodalLoad(k, -first.reactions[k][0], 0.0) for k in right), **TIGHT),))
            c = analysis.run(pushed, v)[0]
            scale = max(abs(x) for x in c.displacement)
            assert scale > 0.0
            for a, b0, cc in zip(second.displacement, first.displacement, c.displacement):
                close(a - b0, cc, scale)

    def test_a_piece_without_restraints_is_named(self):
        a = _blocks.block(True, 1, 1, 1.0, 1.0)
        b = _blocks.block(True, 1, 1, 1.0, 1.0, x0=3.0)
        nodes = tuple(a.nodes) + tuple(b.nodes)
        shift = len(a.nodes)
        elements = tuple(a.elements) + tuple(tuple(k + shift for k in e) for e in b.elements)
        held = tuple(m.Restraint(k, True, True) for k, (x, y) in enumerate(a.nodes) if y == 0.0)
        model = m.EngineModel(m.PLANE_STRAIN, nodes, elements,
                              (m.Material(Elastic(1.0e4, 0.25), 10.0),), (0,) * 4,
                              (m.Stage(active=(True,) * 4, restraints=held, **TIGHT),))
        try:
            analysis.run(model)
        except analysis.InsufficientRestraintError as err:
            assert err.elements == (2, 3) and not err.whole and len(err.motions) == 3, err
            assert "a piece of the model (2 elements: 2, 3)" in str(err)
        else:
            raise AssertionError("a loose piece was solved")
        # the same piece held is fine; the first one alone, out, leaves one piece
        both = held + tuple(m.Restraint(k + shift, True, True)
                            for k, (x, y) in enumerate(b.nodes) if y == 0.0)
        assert analysis.run(replace(model, stages=(replace(model.stages[0],
                                                           restraints=both),)))[0].solved
        try:
            analysis.run(replace(model, stages=(replace(model.stages[0],
                                                        active=(False, False, True, True)),)))
        except analysis.InsufficientRestraintError as err:
            assert err.elements == (2, 3) and err.whole and "leave the model free" in str(err)
        else:
            raise AssertionError("a loose model was solved")


# ------------------------------------------------------------- the SSR
class _Executable:
    def __enter__(self):
        self.saved = spawn.get_executable()

    def __exit__(self, *exc):
        spawn.set_executable(self.saved)
        return False


class TestTheStrengthReduction:
    def test_with_forces_held_and_a_change_of_material(self):
        grid = sl.mesh()
        strong = MohrCoulomb(sl.E, sl.NU, 40.0, sl.PHI, sl.PHI)
        base = sl.model(grid, (m.Material(strong, sl.GAMMA), m.Material(sl.ASSOCIATED, sl.GAMMA)))
        n = len(grid.elements)
        crest = {e for e in range(n)
                 if sl.centroid(grid, e)[0] < sl.CREST
                 and sl.centroid(grid, e)[1] > sl.surface(sl.centroid(grid, e)[0]) - 2.5}
        assert crest
        out = tuple(e not in crest for e in range(n))
        lower = tuple(1 if sl.centroid(grid, e)[1] < sl.DEPTH else 0 for e in range(n))
        s0 = base.stages[0]
        model = replace(base, stages=(
            s0,
            replace(s0, active=out, held=tuple(0.5 if e in crest else 0.0 for e in range(n))),
            replace(s0, active=out, element_material=lower)))
        first, second, third = analysis.run(model, RUST)
        assert set(second.excavation_forces) == crest and third.solved
        trial = sr.trial(model, 2, second, 1.0, variant=RUST)
        assert trial.outcome.displacement == third.displacement
        assert trial.outcome.stresses == third.stresses
        coarse = sr.Settings(tolerance=0.05)
        one = sr.run(model, 2, coarse, variant=RUST, before=second)
        with _Executable():
            two = sr.run(model, 2, coarse, variant=RUST, before=second, workers=2)
        rows = lambda r: [t.payload.row for t in r.result.trials]
        assert (one.result.factor, one.result.interval, rows(one)) == \
            (two.result.factor, two.result.interval, rows(two))
        # the trial reduces the material of the stage
        probe = sr.trial_model(model, 2.0)
        assert probe.stages[2].element_material == lower
        assert probe.materials[1].law is not model.materials[1].law
        # an element marked elastic takes the elastic copy of its material in
        # the stage too
        e0 = lower.index(1)
        marks = tuple(e == e0 for e in range(n))
        probe = sr.trial_model(model, 2.0, elastic=marks)
        k = probe.stages[2].element_material[e0]
        assert k >= len(model.materials) and isinstance(probe.materials[k].law, Elastic)


def _same_numbers(a, b, rel=1e-9):
    """Rust and the reference: the same state to rounding (identity 9)."""
    scale = max(abs(x) for x in a.displacement) or 1.0
    for x, y in zip(a.displacement, b.displacement):
        close(x, y, scale, rel)
    for s, t in zip(a.stresses, b.stresses):
        assert (s is None) == (t is None)
        if s is not None:
            big = max(1.0, max(abs(v) for v in s))
            for p, q in zip(s, t):
                close(p, q, big, rel)
