# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.18 (spec 008, T2; RF-12, D14) — a stage that changes nothing is not
solved, also after a plastic stage.

The finding of spec 007 (T13): a plastic stage ends converged within its
tolerance (1e-7) and leaves an out-of-balance of that order, a hundred
thousand times the rounding floor (solver.NO_LOAD) by which the solver
decided that a stage "has no load"; a stage repeated after it was solved
again, every increment "converged at the rounding floor". Now the analysis
compares the data of the stage with those of the one before.

Invariants protected:

* **a repeated stage after a plastic one is not solved** (the flexible
  footing of case 008, coarse mesh, at 0.9 (2 + pi) c twice): ``solved`` is
  False and the state is that of the stage before, bit for bit;
* **the settings do not count**: the same stage with another tolerance and
  other steps is not solved either;
* **a stage that changes a load is solved** (0.9 then 0.95);
* **the data compared are all of them**: each of the active elements, the
  restraints, the imposed displacements and the three kinds of load, changed
  alone, makes ``same_data`` false;
* an elastic model with a repeated stage gives what it gave (it was already
  not solved, by the rounding floor).

Mutations (T2): the comparison skipped; the restraints, the imposed
displacements or the edge loads left out of it; the settings counted.
"""
from __future__ import annotations

from dataclasses import replace

import _footing as ft
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference.elastic import Elastic

MESH = ft.mesh_for(30.0, 30.0, 0.5, 1.5 ** 0.5)            # the coarse mesh of case 008


def _flexible(fractions, material=ft.TRESCA, **settings):
    model = ft.flexible(MESH, [f * ft.P_LIM for f in fractions],
                        dict(tolerance=1e-7, max_iterations=50, steps=20, max_cuts=4,
                             **settings), material)
    return model


class TestARepeatedStage:
    def test_after_a_plastic_stage_it_is_not_solved(self):
        first, second = analysis.run(_flexible([0.9, 0.9]), RUST)
        assert first.solved and any(first.plastic)
        assert not second.solved and second.increments == ()
        assert second.displacement == first.displacement
        assert second.stresses == first.stresses and second.states == first.states

    def test_the_settings_do_not_count(self):
        model = _flexible([0.9, 0.9])
        other = replace(model.stages[1], tolerance=1e-9, steps=5)
        model = replace(model, stages=(model.stages[0], other))
        _first, second = analysis.run(model, RUST)
        assert not second.solved

    def test_a_stage_that_changes_a_load_is_solved(self):
        first, second = analysis.run(_flexible([0.9, 0.95]), RUST)
        assert second.solved and second.displacement != first.displacement

    def test_elastic_as_before(self):
        first, second = analysis.run(_flexible([0.5, 0.5], Elastic(ft.E, ft.NU)), RUST)
        assert first.solved and not second.solved
        assert second.displacement == first.displacement


class TestTheDataCompared:
    def test_each_of_them_counts(self):
        stage = _flexible([0.9]).stages[0]
        assert analysis.same_data(stage, replace(stage, tolerance=1.0, steps=3,
                                                 max_cuts=0, line_search=None))
        active = list(stage.active)
        active[0] = False
        changed = {
            "active": replace(stage, active=tuple(active)),
            "restraints": replace(stage, restraints=stage.restraints[1:]),
            "imposed": replace(stage, imposed=(em.ImposedDisplacement(0, 1, 0.0),)),
            "nodal_loads": replace(stage, nodal_loads=(em.NodalLoad(0, 0.0, -1.0),)),
            "point_loads": replace(stage, point_loads=(em.PointLoad(0, 0.0, 0.0, 0.0, -1.0),)),
            "edge_loads": replace(stage, edge_loads=stage.edge_loads[1:]),
        }
        for name, other in changed.items():
            assert not analysis.same_data(stage, other), name
