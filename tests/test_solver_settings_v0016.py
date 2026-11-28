# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.16 (spec 007, T7 and T8) — the solver settings of a stage: the
identities that hold whatever they are, and (T7) that each of them moves
the number (rule 7).

Invariants protected:

* **an elastic stage converges in one iteration**, with any tolerance, in
  every increment: the first Newton correction with the elastic stiffness is
  the solution, and what is left is rounding (identity of the linear
  problem; de Souza Neto et al. 2008, §4.3.2: Newton on a linear residual);
* **an elastic result does not depend on the steps**: the rigid strip of
  case 008 on elastic ground with 1, 5 and 20 equal steps, a list of factors
  and the automatic size ends at the same place to 1e-12 relative;
* **a stage that unloads into the elastic range converges in one iteration**
  per increment and leaves no point plastic: the flexible strip at 0.8
  (2 + pi) c and then at 0.4 (the elastic change of shear under a strip
  load, at most dq / pi, is a third of the 2 c that Tresca allows back);
* **global equilibrium in every stage, past yield too**: the reactions and
  the external loads add up to the residual left on the free dofs, below
  the tolerance (the internal forces of any stress field are
  self-equilibrated), for the flexible strip at 0.8 and at 0.4.
"""
from __future__ import annotations

import numpy as np

import _footing as ft
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.elastic import Elastic

COARSE = (30.0, 30.0, 0.5, 1.5 ** 0.5)          # the first mesh of the study of case 008
ELASTIC = Elastic(ft.E, ft.NU)


def _mesh():
    return ft.mesh_for(*COARSE)


class TestElastic:
    def test_one_iteration_with_any_tolerance(self):
        mesh = _mesh()
        for tolerance in (1e-3, 1e-8, 1e-14):
            settings = dict(ft.STUDY, steps=3, tolerance=tolerance)
            out = analysis.run(ft.rigid(mesh, [0.01, 0.03], settings, ELASTIC), RUST)
            for o in out:
                assert len(o.increments) == 3
                assert all(i.iterations == 1 and i.status != solver.CUT for i in o.increments)
                assert all(i.searches == 0 for i in o.increments)

    def test_the_steps_change_nothing(self):
        mesh = _mesh()
        base = dict(ft.STUDY, line_search=None)
        ways = [dict(base, steps=1), dict(base, steps=5), dict(base, steps=20),
                dict(base, factors=(0.1, 0.6, 1.0)),
                dict(base, automatic=solver.Automatic(3, 0.1, 0.5))]
        ends = []
        for settings in ways:
            o = analysis.run(ft.rigid(mesh, [0.02], settings, ELASTIC), RUST)[0]
            ends.append((np.array(o.displacement), ft.pressure(mesh, o), len(o.increments)))
        # the ways are not the same: (9.40) from 0.1 with one iteration, x sqrt(3)
        assert [n for *_, n in ends] == [1, 5, 20, 3, 4]
        u0, p0, _ = ends[0]
        for u, p, _ in ends[1:]:
            assert np.abs(u - u0).max() <= 1e-12 * np.abs(u0).max()
            assert abs(p - p0) <= 1e-12 * abs(p0)


def _loaded_then_unloaded():
    mesh = _mesh()
    settings = dict(ft.STUDY, steps=4)
    model = ft.flexible(mesh, [0.8 * ft.P_LIM, 0.4 * ft.P_LIM], settings)
    out, err = ft.stages(model, RUST)
    assert err is None, err
    return mesh, model, out


class TestUnloading:
    def test_one_iteration_and_elastic(self):
        _, _, (loaded, unloaded) = _loaded_then_unloaded()
        assert any(loaded.plastic)                                  # past first yield
        assert not any(unloaded.plastic)
        assert len(unloaded.increments) == 4
        assert all(i.iterations == 1 and i.status != solver.CUT for i in unloaded.increments)
        assert max(i.iterations for i in loaded.increments) > 1     # loading was not


class TestEquilibrium:
    def test_reactions_and_loads_add_up_in_every_stage(self):
        mesh, model, out = _loaded_then_unloaded()
        for k, o in enumerate(out):
            f = analysis.stage_load(model, k)
            fx, fy = float(np.sum(f[0::2])), float(np.sum(f[1::2]))
            rx = sum(r[0] for r in o.reactions.values())
            ry = sum(r[1] for r in o.reactions.values())
            scale = abs(fy)                                         # q b
            assert scale > 0.0
            # the residual on the free dofs is below tolerance * |load|;
            # summed over them, at most sqrt(n) times that
            bound = np.sqrt(2 * len(mesh.nodes)) * model.stages[k].tolerance * scale
            assert abs(fx + rx) <= bound and abs(fy + ry) <= bound, (k, fx + rx, fy + ry)
            # and the reactions carry the load: not a trivial zero
            assert abs(ry) > 0.99 * scale
