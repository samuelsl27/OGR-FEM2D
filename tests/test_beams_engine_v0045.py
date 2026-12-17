# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.45 (spec 013, part A: T1 to T4; D1, D2, D5-D8, D10, D11) — the beam
of the liners in the engine, alone: its elements, its section, and the
statics of beams without ground. The formulation is in docs/motor/vigas.md.

Invariants protected:

* **the elements** (D1): a rigid motion (translation and rotation, with the
  rotations) strains nothing, in the Euler-Bernoulli beam and in the
  Timoshenko ones of two and three nodes, straight and curved; the
  stiffness of the Euler-Bernoulli beam is that of Crisfield (1991), Eq.
  (7.87), (EI / l) [[4, 2], [2, 4]] on the local slopes, with EA / l
  along it; the cantilever of quadratic Timoshenko beams gives the tip
  deflection of its theory, P L^3 / (3 EI) + P L / (kappa G A), to
  rounding, and with a stiff shear that of Euler-Bernoulli;
* **the section** (D5, D6): elastic, N = E'A eps, M = E'I chi with E' =
  E / (1 - nu^2); with n layers the elastic EI is (1 - 1/n^2) E' t^3 / 12
  and EA exact; all the layers on their limits give the plastic N and M of
  the stress block exactly (sigma t and sigma t^2 / 4), with tension and
  compression of their own; a composite section shares N and M by EA and
  EI (the rigid connection: the same strains);
* **the statics** (D2, D7, D10): a cantilever, a simply supported beam, a
  propped cantilever and one with a hinge, of Euler-Bernoulli beams with
  their consistent loads, give V and M of the statics at every node to
  rounding (the expected values of case 026; the convention of D2: V =
  dM/ds, sagging positive along +x); the hinge carries no moment; a free
  rotation at a support carries none, a held one its reaction;
* **the plastic collapse** (D6): a cantilever of a plastic section
  converges below the load that makes its first point fully plastic,
  M_p / (L - x_g), and does not above it; the point that yields says so;
* **the weight** (D8): the reactions of a beam with a weight are its
  weight, sum gamma A L;
* **Rust is the reference** (D11): the beams are the reference's in both.

Mutations (v0.0.45, by hand on engine/reference/beam.py and solver.py):
listed in spec/completed/013-revestimientos/tasks.md, T1 to T4.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import _lined
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import beam as bm
from ogr_fem2d.engine.reference import solver

VARIANTS = (solver.REFERENCE, RUST)
CASE = (Path(__file__).resolve().parents[1] / "validacion" / "casos" / "026-vigas-clasicas"
        / "esperado.json")
SUPPORTS = {1: {0.0: (True, True, False), 10.0: (False, True, False)},
            2: {0.0: (True, True, True)},
            3: {0.0: (True, True, True), 10.0: (False, True, False)},
            4: {0.0: (True, True, True), 10.0: (False, True, False)}}


def _close(a, b, scale, rel=1e-9):
    assert abs(a - b) <= rel * scale, (a, b, scale)


def _rigid(xy, c=0.3, tx=0.1, ty=-0.2):
    du = []
    for x, y in xy:
        du += [tx - c * y, ty + c * x, c]
    return du


class TestElements:
    def test_a_rigid_motion_strains_nothing(self):
        straight = [(1.0, 1.0), (2.3, -0.4)]
        curved = [(2.0, 0.0), (math.sqrt(2.0), math.sqrt(2.0)), (0.0, 2.0)]
        cases = [(straight, bm.EULER_BERNOULLI), (straight, bm.TIMOSHENKO),
                 ([straight[0], (1.75, 0.3), straight[1]], bm.TIMOSHENKO),
                 (curved, bm.TIMOSHENKO)]
        for xy, form in cases:
            for p in bm.points(xy, form):
                for value in bm.strains(p, _rigid(xy)):
                    assert abs(value) < 1e-14, (form, len(xy), value)

    def test_the_euler_bernoulli_stiffness_is_that_of_the_book(self):
        sec = bm.Section((bm.Component(1000.0, 0.0, thickness=0.3),))
        e, i, a, ln = 1000.0, 0.3 ** 3 / 12.0, 0.3, 2.0
        k = bm.stiffness(bm.points([(0.0, 0.0), (ln, 0.0)], bm.EULER_BERNOULLI),
                         [bm.elastic_tangent(sec)] * 2)
        ei = e * i
        expected = {(0, 0): e * a / ln, (0, 3): -e * a / ln, (1, 1): 12 * ei / ln ** 3,
                    (1, 2): 6 * ei / ln ** 2, (2, 2): 4 * ei / ln, (2, 5): 2 * ei / ln,
                    (1, 4): -12 * ei / ln ** 3, (5, 5): 4 * ei / ln}
        for (r, c), v in expected.items():
            _close(k[r][c], v, abs(v), 1e-12)
            _close(k[c][r], v, abs(v), 1e-12)

    def test_the_timoshenko_cantilever_is_its_theory(self):
        def tip(form, ne, kga_factor=1.0):
            comp = bm.Component(1000.0, 0.0, thickness=0.1)
            sec = bm.Section((comp,), form)
            eng = _lined.straight_beam(ne, form, {0.0: (True, True, True)}, length=4.0, w=0.0,
                                       section=sec)
            st = eng.stages[0]
            from dataclasses import replace
            eng = replace(eng, stages=(replace(st, nodal_loads=(em.NodalLoad(
                len(eng.nodes) - 1, 0.0, -1.0),)),))
            return analysis.run(eng)[0].displacement[-1]
        ei, kga = 1000.0 * 0.1 ** 3 / 12.0, 5.0 / 6.0 * 500.0 * 0.1
        _close(tip(bm.TIMOSHENKO, 4), -(4.0 ** 3 / (3 * ei) + 4.0 / kga), 256.0, 1e-10)
        _close(tip(bm.EULER_BERNOULLI, 4), -4.0 ** 3 / (3 * ei), 256.0, 1e-10)


class TestSection:
    def test_elastic(self):
        c = bm.Component(1000.0, 0.25, thickness=0.2)
        r = bm.update(bm.Section((c,)), (0.0,) * 3, 1e-3, 2e-3, 0.0)
        ep = 1000.0 / (1 - 0.25 ** 2)
        _close(r.n, ep * 0.2 * 1e-3, 1.0, 1e-14)
        _close(r.m, ep * 0.2 ** 3 / 12 * 2e-3, 1.0, 1e-14)
        assert not r.yielded

    def test_layers(self):
        for n in (4, 10, 100):
            c = bm.Component(1000.0, 0.0, thickness=0.2, tension=1e9, compression=1e9)
            d = bm.elastic_tangent(bm.Section((c,), layers=n))
            _close(d[0][0], 1000.0 * 0.2, 200.0, 1e-13)
            _close(d[1][1], 1000.0 * 0.2 ** 3 / 12 * (1 - 1 / n ** 2), 1.0, 1e-13)
            assert abs(d[0][1]) < 1e-12

    def test_fully_plastic(self):
        c = bm.Component(1000.0, 0.0, thickness=0.2, tension=3.0, compression=5.0)
        s = bm.Section((c,), layers=10)
        zero = (0.0,) * bm.state_size(s)
        stretched = bm.update(s, zero, 1.0, 0.0, 0.0)
        _close(stretched.n, 3.0 * 0.2, 1.0, 1e-14)
        squeezed = bm.update(s, zero, -1.0, 0.0, 0.0)
        _close(squeezed.n, -5.0 * 0.2, 1.0, 1e-14)
        bent = bm.update(bm.Section((replace_strength(c, 4.0),), layers=10), zero, 0.0, 10.0, 0.0)
        # positive chi: compression on +n (y > 0), tension on -n: M = sigma t^2 / 4
        _close(bent.m, 4.0 * 0.2 ** 2 / 4, 1.0, 1e-14)
        assert bent.yielded and stretched.tangent[0][0] == 0.0

    def test_composite_shares_by_ea_and_ei(self):
        steel = bm.Component(200000.0, 0.0, area=0.004, inertia=2e-5)
        concrete = bm.Component(30000.0, 0.0, thickness=0.2)
        r = bm.update(bm.Section((steel, concrete)), (0.0,) * 5, 1e-4, 1e-3, 0.0)
        ea = (200000.0 * 0.004, 30000.0 * 0.2)
        ei = (200000.0 * 2e-5, 30000.0 * 0.2 ** 3 / 12)
        for k in (0, 1):
            _close(r.parts[k][0] / r.n, ea[k] / sum(ea), 1.0, 1e-12)
            _close(r.parts[k][1] / r.m, ei[k] / sum(ei), 1.0, 1e-12)


def replace_strength(c, s):
    from dataclasses import replace
    return replace(c, tension=s, compression=s)


def _values(eng, out):
    """node -> [(N, V, M, which end)] of the beams that meet there."""
    at: dict[int, list] = {}
    for b, f in zip(eng.beams, out.beam_forces):
        n1, v1, m1, n2, v2, m2 = f.ends
        at.setdefault(b.nodes[0], []).append((n1, v1, m1, "first"))
        at.setdefault(b.nodes[-1], []).append((n2, v2, m2, "last"))
    return at


class TestStatics:
    def test_the_straight_beams_of_case_026(self):
        case = json.loads(CASE.read_text(encoding="utf-8"))
        for variant in VARIANTS:
            for k, supports in SUPPORTS.items():
                eng = _lined.straight_beam(10, bm.EULER_BERNOULLI, supports,
                                           hinge=8.0 if k == 4 else None)
                at = _values(eng, analysis.run(eng, variant)[0])
                rows = case["vigas"][k - 1]["muestras"]
                scale = max(max(abs(r["V"]), abs(r["M"])) for r in rows)
                for r in rows:
                    node = round(r["x"])
                    for n, v, mo, _end in at[node]:
                        _close(v, r["V"], scale)
                        _close(mo, r["M"], scale)
                        assert abs(n) < 1e-9 * scale

    def test_the_hinge_and_the_rotations(self):
        eng = _lined.straight_beam(10, bm.EULER_BERNOULLI, SUPPORTS[4], hinge=8.0)
        out = analysis.run(eng)[0]
        at = _values(eng, out)
        assert len({b.rotations[-1] for b in eng.beams if b.nodes[-1] == 8}
                   | {b.rotations[0] for b in eng.beams if b.nodes[0] == 8}) == 2
        for _n, _v, mo, _end in at[8]:
            assert abs(mo) < 1e-9 * 400.0
        # the held rotation at the fixed end carries its moment, 400 kN m
        (rot, moment), = out.rotation_reactions.items()
        _close(abs(moment), 400.0, 400.0)
        # free: no reaction at the roller's rotation
        assert all(abs(m) < 1e-9 for r, m in out.rotation_reactions.items() if r != rot)

    def test_the_weight(self):
        comp = bm.Component(200000.0, 0.0, thickness=0.1, unit_weight=25.0)
        sec = bm.Section((comp,))
        eng = _lined.straight_beam(10, bm.EULER_BERNOULLI, SUPPORTS[1], w=0.0, section=sec)
        out = analysis.run(eng)[0]
        total = sum(r[1] for r in out.reactions.values())
        _close(total, 25.0 * 0.1 * 10.0, 25.0, 1e-10)
        at = _values(eng, out)
        _close(at[5][0][2], 25.0 * 0.1 * 10.0 ** 2 / 8, 31.25, 1e-9)


class TestPlasticCollapse:
    def _run(self, factor):
        t, s0, length, ne = 0.2, 10.0, 2.0, 8
        sec = bm.Section((bm.Component(1000.0, 0.0, thickness=t, tension=s0, compression=s0),))
        mp = s0 * t * t / 4
        xg = length / ne * 0.5 * (1 - 1 / math.sqrt(3))
        load = factor * mp / (length - xg)
        nodes = tuple((length * k / ne, 0.0) for k in range(ne + 1))
        beams = tuple(em.Beam((k, k + 1), (k, k + 1), 0) for k in range(ne))
        st = em.Stage(active=(), restraints=(em.Restraint(0, True, True),),
                      rotation_restraints=(0,), nodal_loads=(em.NodalLoad(ne, 0.0, -load),),
                      steps=20, tolerance=1e-8, max_iterations=50, max_cuts=6)
        m = em.EngineModel(em.PLANE_STRAIN, nodes, (), (), (), (st,), None, (sec,), beams)
        return analysis.run(m, RUST)[0]

    def test_below_and_above(self):
        out = self._run(0.995)
        mp = 10.0 * 0.2 ** 2 / 4
        assert out.beam_forces[0].points[0][4]           # the first point yields
        # a rectangle starts yielding at 2/3 of M_p (its outer layers)
        for f in out.beam_forces:
            for _s, _n, moment, _q, yielded in f.points:
                if abs(moment) > 0.68 * mp:
                    assert yielded, moment
                elif abs(moment) < 0.66 * mp:
                    assert not yielded, moment
        try:
            self._run(1.01)
        except solver.STAGE_FAILURES as err:
            assert 0.97 < err.reached <= 1.0 / 1.01 + 1e-9, err.reached
        else:
            raise AssertionError("a load above the collapse converged")


class TestVariants:
    def test_rust_is_the_reference(self):
        for k in (3, 4):
            for form in bm.FORMULATIONS:
                eng = _lined.straight_beam(10, form, SUPPORTS[k], hinge=8.0 if k == 4 else None)
                a, b = (analysis.run(eng, v)[0] for v in VARIANTS)
                for x, y in zip(a.displacement + list(a.rotations),
                                b.displacement + list(b.rotations)):
                    assert abs(x - y) <= 1e-9 * max(1.0, abs(x)), (k, form, x, y)
