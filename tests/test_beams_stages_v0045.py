# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.45 (spec 013, part A: T3, T4; D3, D9, D11, D15) — the liner with the
ground and the stages: the lined tunnel of tests/_lined.py (case 025's
model on a coarse mesh). Every identity is linear (elastic), so it holds to
rounding.

Invariants protected:

* **the hydrostatic ring**: with K = 1 the thrust is uniform and that of
  Schwartz and Einstein (1980), Eq. (2.4a), T = P R (1 - a0*), within 1 %
  on a coarse mesh;
* **a liner with no stiffness is the hole without it** (the limit of
  Kirsch): the wall moves as with no liner;
* **P20** (D15): half of the hole's force held while it is opened, and
  the liner installed with the other half, gives the liner half the forces
  of installing it with the whole, to rounding; the liner of the first stage
  does not exist (no forces), its rotations start at nought when it enters;
* **installing and taking out** (D9): a liner installed with the excavation
  and taken out in the next stage leaves the ground as the excavation
  without it (its force comes back as load);
* **a stage solved again from its start** (``stage_from``, the strength
  reduction's trials) with beams gives what ``stages`` gave;
* **a loose liner** is refused before solving, with its beams (D9, RF-8;
  spec 012, D7);
* **rule 7**: the formulation, the layers, the strengths, the weight, the
  hinge and the end held each move the number;
* **Rust is the reference** with ground and beams.

Mutations (v0.0.45, by hand on engine/analysis.py and solver.py): listed
in spec/completed/013-revestimientos/tasks.md, T3 and T4.
"""
from __future__ import annotations

import math
import sys
from dataclasses import replace
from pathlib import Path

import _lined
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import beam as bm
from ogr_fem2d.engine.reference import solver

_CHECKS = (Path(__file__).resolve().parents[1] / "spec" / "completed" / "013-revestimientos"
           / "comprobaciones")
if str(_CHECKS) not in sys.path:
    sys.path.insert(0, str(_CHECKS))
import einstein_schwartz as es  # noqa: E402

COARSE = dict(n_radial=12, n_theta=6, growth=1.4)


def _forces(out):
    return [v for f in out.beam_forces if f is not None for v in f.ends]


def _close_all(a, b, rel=1e-9):
    scale = max(abs(v) for v in a + b)
    for x, y in zip(a, b):
        assert abs(x - y) <= rel * scale, (x, y, scale)


class TestTheRing:
    def test_hydrostatic_thrust(self):
        mesh, eng = _lined.tunnel(n_radial=24, n_theta=12, growth=1.2, field=(15.0, 15.0, 15.0))
        out = analysis.run(eng, RUST)[0]
        c, f = es.ratios(6000.0, 0.2, 20000.0, 0.2, 0.5, 0.5 ** 3 / 12, 2.5)
        a0 = es.no_slip(c, f, 0.2)[0]
        expected = 15.0 * 2.5 * (1 - a0)
        for _theta, n, _m in _lined.liner_values(eng, out):
            assert abs(-n / expected - 1) < 0.01, (n, expected)

    def test_no_stiffness_is_the_hole_without_it(self):
        weak = _lined.liner_section(e=1e-9)
        _mesh, lined = _lined.tunnel(section=weak, **COARSE)
        _mesh, bare = _lined.tunnel(stages=(dict(liner=False),), **COARSE)
        a, b = analysis.run(lined)[0], analysis.run(bare)[0]
        _close_all(a.displacement, b.displacement, 1e-8)


class TestStages:
    def test_p20_half_the_forces(self):
        _m, at_once = _lined.tunnel(**COARSE)
        _m, split = _lined.tunnel(stages=(dict(liner=False, held=0.5), dict(liner=True)),
                                  **COARSE)
        whole = analysis.run(at_once, RUST)[0]
        first, second = analysis.run(split, RUST)
        assert all(f is None for f in first.beam_forces)
        assert all(r == 0.0 for r in first.rotations)
        _close_all(_forces(second), [0.5 * v for v in _forces(whole)])

    def test_a_liner_through_two_stages(self):
        # installed while half the force is released and kept while the rest
        # is: by linearity, the liner installed with all of it at once
        _m, at_once = _lined.tunnel(**COARSE)
        _m, kept = _lined.tunnel(stages=(dict(liner=True, held=0.5), dict(liner=True)), **COARSE)
        out = analysis.run(kept)
        _close_all(_forces(out[1]), _forces(analysis.run(at_once)[0]))
        # elastic: one correction, from the residual that counts the liner's
        # forces at the start of the stage
        assert max(it for _n, it, _r in out[1].history) == 1, out[1].history

    def test_a_stage_with_the_liner_loaded_and_nothing_new(self):
        # solved again from its start (the strength reduction's way), the
        # stage has no load: the liner's forces balance what it carries
        _m, eng = _lined.tunnel(stages=(dict(liner=True, held=0.5), dict(liner=True, held=0.5)),
                                **COARSE)
        first = analysis.run(eng)[0]
        assert not analysis.stage_from(eng, 1, first).solved

    def test_a_liner_put_back_starts_again(self):
        # installed, taken out and put back with nothing else: it enters
        # again with no forces and its rotations from nought
        _m, back = _lined.tunnel(stages=(dict(liner=True), dict(liner=False),
                                         dict(liner=True, removed=False)), **COARSE)
        out = analysis.run(back)
        assert not out[2].solved or max(abs(v) for v in _forces(out[2])) < 1e-9
        assert all(r == 0.0 for r in out[2].rotations)

    def test_installed_and_taken_out(self):
        _m, both = _lined.tunnel(stages=(dict(liner=True), dict(liner=False)), **COARSE)
        _m, bare = _lined.tunnel(stages=(dict(liner=False),), **COARSE)
        out = analysis.run(both)
        assert all(f is None for f in out[1].beam_forces)
        _close_all(out[1].displacement, analysis.run(bare)[0].displacement, 1e-8)

    def test_stage_from_is_stages(self):
        _m, split = _lined.tunnel(stages=(dict(liner=False, held=0.5), dict(liner=True)),
                                  **COARSE)
        first, second = analysis.run(split)
        again = analysis.stage_from(split, 1, first)
        assert again.displacement == second.displacement
        assert _forces(again) == _forces(second)

    def test_a_loose_liner_is_refused(self):
        nodes = ((0.0, 0.0), (1.0, 0.0), (2.0, 0.0))
        beams = (em.Beam((0, 1), (0, 1), 0), em.Beam((1, 2), (1, 2), 0))
        stage = em.Stage(active=(), restraints=(em.Restraint(0, True, True),),
                         beam_loads=(em.BeamLoad(0, (0.0, -1.0), (0.0, -1.0)),))
        m = em.EngineModel(em.PLANE_STRAIN, nodes, (), (), (), (stage,), None,
                           (_lined.liner_section(),), beams)
        try:
            analysis.run(m)
        except analysis.InsufficientRestraintError as err:
            assert err.beams == (0, 1) and any("rotation" in s for s in err.motions)
        else:
            raise AssertionError("a liner free to turn was solved")


def _moved(eng):
    out = analysis.run(eng)[-1]
    return list(out.displacement) + _forces(out)


class TestRule7:
    def test_each_setting_moves_the_number(self):
        _m, base = _lined.tunnel(**COARSE)
        reference = _moved(base)
        changed = {
            "formulation": _lined.tunnel(section=_lined.liner_section(
                formulation=bm.TIMOSHENKO), **COARSE)[1],
            "weight": _lined.tunnel(section=_lined.liner_section(unit_weight=0.024),
                                    **COARSE)[1],
            "strengths": _lined.tunnel(section=_lined.liner_section(tension=5.0, compression=80.0),
                                       **COARSE)[1],
        }
        for name, eng in changed.items():
            other = _moved(eng)
            assert max(abs(x - y) for x, y in zip(reference, other)) > 1e-6, name
        # the layers of a plastic component, in elasticity: EI (1 - 1/n^2)
        def plastic(n):
            return _lined.tunnel(section=bm.Section((bm.Component(
                20000.0, 0.2, thickness=0.5, tension=1e6, compression=1e6),), layers=n),
                **COARSE)[1]
        assert max(abs(x - y) for x, y in zip(_moved(plastic(4)), _moved(plastic(100)))) > 1e-6
        # the end held, and the hinge: a beam fixed and pinned
        fixed = _lined.straight_beam(10, bm.EULER_BERNOULLI,
                                     {0.0: (True, True, True), 10.0: (False, True, False)})
        pinned = _lined.straight_beam(10, bm.EULER_BERNOULLI,
                                      {0.0: (True, True, False), 10.0: (False, True, False)})
        hinged = _lined.straight_beam(10, bm.EULER_BERNOULLI,
                                      {0.0: (True, True, True), 10.0: (False, True, False)},
                                      hinge=8.0)
        a, b, c = (_moved(e) for e in (fixed, pinned, hinged))
        assert max(abs(x - y) for x, y in zip(a, b)) > 1e-3
        assert max(abs(x - y) for x, y in zip(a, c)) > 1e-3


class TestVariants:
    def test_rust_is_the_reference_with_ground(self):
        _m, split = _lined.tunnel(stages=(dict(liner=False, held=0.5), dict(liner=True)),
                                  **COARSE)
        a, b = (analysis.run(split, v)[1] for v in (solver.REFERENCE, RUST))
        _close_all(a.displacement, b.displacement, 1e-9)
        _close_all(_forces(a), _forces(b), 1e-9)
