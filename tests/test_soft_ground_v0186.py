# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
A stiff beam on a ground of almost no stiffness (spec 038, D27; REP-07): an
elastic stage is solved in one step, whatever the tolerance.

The propped cantilever of length L with a uniform load q, whose deflection
at the middle is q L^4 / (192 E I) and whose fixed end carries q L^2 / 8
(theory of beams: the fixed beam's deflection curve with a pin at the other
end). The ground, E = 1e-5 against 2e5, adds nothing; the forces that cancel
at a node of the beam are 1e10 times the load, and their rounding stays above
the tolerance: it did not converge in 50 iterations.

Mutations: the rounding of K u not looked at (no convergence); its status
told as converged within the tolerance. Each one makes a test fail.

Author: Samuel Sáez López
"""
from __future__ import annotations

from dataclasses import replace

import _footing as ft
import test_ssr_run_v0026 as run_case

from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import model as md
from ogr_fem2d.model import translate

L, Q, E, T = 10.0, 10.0, 2.0e5, 0.5
INERTIA = T ** 3 / 12.0


def _beam() -> md.Model:
    top, base = 0.0, -0.05
    span = md.Span("ext", (L, top), (0.0, top))
    free = [md.Span("ext", (0.0, base), (L, base)), md.Span("ext", (L, base), (L, top)),
            span, md.Span("ext", (0.0, top), (0.0, base))]
    return translate.mesh(md.Model(
        boundaries=(md.Boundary("ext", md.EXTERNAL, ((0.0, base), (L, base), (L, top),
                                                     (0.0, top)), True, name="Exterior"),),
        materials=(md.Material("m", "Nada", 1.0e-5, 0.0),),
        assignments=(md.Assignment((0.5 * L, 0.5 * base), "m", (False,)),),
        conditions=tuple(md.Condition(md.FREE, s, None, (True,)) for s in free)
        + tuple(md.Condition(md.XY, None, p, (True,)) for p in ((L, top), (0.0, top))),
        loads=(md.DistributedLoad(span, Q, Q, "vertical", 0.0, (1.0,)),),
        liner_properties=(md.LinerProperty("l", "Viga", components=(
            md.LinerComponent(E=E, nu=0.0, thickness=T),)),),
        liners=(md.Liner("l", span, (True,), fixed_end=True),),
        mesh_settings=g.MeshSettings(boundary_nodes=200)))


class TestASoftGround:
    @classmethod
    def _engine(cls, tolerance):
        if not hasattr(cls, "_kept"):
            cls._kept = translate.to_engine(_beam())
        e = cls._kept
        return replace(e, stages=(replace(e.stages[0], tolerance=tolerance),))

    def test_one_step_and_the_deflection_of_the_beam(self):
        exact = Q * L ** 4 / (192.0 * E * INERTIA)
        for variant in (RUST, solver.REFERENCE):
            e = self._engine(1e-12)
            out = analysis.run(e, variant)[0]
            assert [(i.status, i.iterations) for i in out.increments] == [(solver.FLOOR, 1)]
            mid = min(range(len(e.nodes)), key=lambda n: abs(e.nodes[n][0] - 0.5 * L)
                      + abs(e.nodes[n][1]))
            assert abs(e.nodes[mid][0] - 0.5 * L) < 1e-9
            assert abs(abs(out.displacement[2 * mid + 1]) / exact - 1.0) < 1e-5

    def test_the_tolerance_changes_nothing(self):
        a, b = (analysis.run(self._engine(t), RUST)[0] for t in (1e-3, 1e-12))
        assert a.displacement == b.displacement and a.stresses == b.stresses


class TestWhereItDoesNotLook:
    def test_the_soft_ground_is_what_does_it(self):
        out = analysis.run(run_case._model([0.1]), RUST)[0]
        assert {i.status for i in out.increments} == {solver.CONVERGED}
        assert ft.P_LIM > 0.0
