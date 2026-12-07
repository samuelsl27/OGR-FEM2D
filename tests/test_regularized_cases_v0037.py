# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.37 (spec 011, G4; RF-11, D20) — the regularized path does not hide a
collapse, and it does not break anything with water.

RF-11, with its source: the collapse load of a structure of an associated
material bounds that of the same structure of a non-associated one with
the same yield criterion (Radenkovic's upper bound theorem; Yu, H.-S. (2006).
*Plasticity and Geotechnics*, Springer, §4.5.5 (a), pp. 59-60: "the true
collapse load for a non-associated material must be statically admissible
for an associated material"). So a stage with psi = 0 above the associated
collapse load cannot converge, by any path; the converged state of a mesh is
statically admissible on that mesh, and the same argument bounds the trials
of the strength reduction by the associated factor of the same mesh (own
reasoning, from Yu's).

Invariants protected:

* **C4'** (spec 011, G3, in place of C4): the flexible strip of variant (b)
  of case 008 on its mesh, the material of case 009 with psi = 0, at 1.10
  N_c c (N_c of case 009, Davis and Selvadurai 2002, Eq. 5.33): it does not
  converge, the normal path stops below and the regularized one relaxes no
  further, with the overstress the same at its last increments (a collapse,
  not a slow relaxation). Here with 100 relaxations: the study measured the
  overstress constant from the first ones;
* **the model of case 017** (variant a, its mesh) with psi = 0: a trial of
  the strength reduction at 1.24, above the associated factor of the mesh
  (1.2266 converges, 1.2285 does not), does not converge, with the overstress
  constant; one at 1.20 converges;
* **with water**: the model of case 023 (Arai and Tagyo, example 3, its
  water table) with psi = 0, a trial at F = 1.0: the normal path stops, the
  regularized one converges, and its state is in equilibrium in TOTAL
  stresses (f_int(sigma') - f_ext - f_int(p m) = 0 on the free dofs,
  computed here with the analysis' own forces, analysis.stage_load) and
  admissible in effective ones (the inviscid laws leave it where it is).

Mutations (G4), with tests/test_nonassociated_v0016.py, 4 of 4 caught: the
path not taken by the engine's stage; its result not projected; the
closing without its residual; the outcome of the analysis without the run.
"""
from __future__ import annotations

import dataclasses
import math
import re
from pathlib import Path

import numpy as np

import _footing as ft
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.model import ogr_file, translate

DEFAULT = em.Stage(active=())
SHORT = solver.Regularized(1.25, 100)
N_C, C_009 = 14.834711777931204, 0.49           # case 009, Davis and Selvadurai Eq. 5.33
CASES = Path(__file__).resolve().parents[1] / "validacion" / "casos"


def _overstresses(why: str) -> list[float]:
    """The overstress of the last relaxations, from the error's words."""
    tail = why.split("relative overstress", 1)[1]
    return [float(x) for x in re.findall(r"[0-9.]+e[-+][0-9]+", tail)]


def _psi_zero(engine, path):
    materials = tuple(dataclasses.replace(x, law=dataclasses.replace(x.law, psi=0.0))
                      if isinstance(x.law, mc.MohrCoulomb) else x for x in engine.materials)
    stages = tuple(dataclasses.replace(s, regularized=path) for s in engine.stages)
    return dataclasses.replace(engine, materials=materials, stages=stages)


def _model(folder: str, file: str, path):
    m = ogr_file.read(next(CASES.glob(f"{folder}*")) / file)
    return _psi_zero(translate.to_engine(m), path), translate.ssr_input(m)


def _trial(engine, ins, factor):
    model = sr.trial_model(engine, factor, ins.reduce, ins.elastic)
    return model, analysis.stage_from(model, ins.stage, None, RUST, project_start=True)


class TestAboveTheCollapse:
    def test_c4_prime(self):
        law = mc.MohrCoulomb(10000.0, 0.48, C_009, math.radians(20.0), 0.0)
        mesh = ft.mesh_for(30.0, 30.0, 0.25, 1.5 ** 0.25)
        settings = dict(tolerance=DEFAULT.tolerance, max_iterations=DEFAULT.max_iterations,
                        steps=DEFAULT.steps, max_cuts=DEFAULT.max_cuts,
                        line_search=DEFAULT.line_search, regularized=SHORT)
        out, err = ft.stages(ft.flexible(mesh, [1.10 * N_C * C_009], settings, material=law), RUST)
        assert err is not None and not out                     # it does not converge
        assert err.reached < 1.0
        assert "not relaxed in 100" in err.regularized
        last = _overstresses(err.regularized)
        assert len(last) == 3 and max(last) - min(last) <= 1e-3 * max(last)   # standing still

    def test_the_strength_reduction_of_case_017(self):
        engine, ins = _model("017", "modelo_a.ogrfem2d", SHORT)
        _model_, below = _trial(engine, ins, 1.20)
        assert below.solved
        try:
            _trial(engine, ins, 1.24)
        except solver.STAGE_FAILURES as err:
            assert "not relaxed in 100" in err.regularized
            last = _overstresses(err.regularized)
            assert max(last) - min(last) <= 1e-3 * max(last)
        else:
            raise AssertionError("converged above the associated factor of the mesh")


class TestWithWater:
    def test_case_023_with_psi_zero(self):
        engine, ins = _model("023", "modelo.ogrfem2d", DEFAULT.regularized)
        assert engine.stages[ins.stage].pore_pressures is not None
        model, out = _trial(engine, ins, 1.0)
        run = out.regularized
        assert run is not None and run.normal_reached < 1.0
        assert run.closing_residual <= DEFAULT.tolerance
        assert out.pore_pressures == engine.stages[ins.stage].pore_pressures
        # equilibrium in totals: f_int(sigma') = f_ext + f_int(p m) on the free dofs
        solver_model = solver.Model(list(model.nodes), list(model.elements),
                                    [model.materials[k].law for k in model.element_material],
                                    frozenset(), model.analysis)
        points = solver.integration_points(solver_model)
        n = 2 * len(model.nodes)
        f_int = np.asarray(solver.internal_forces(points, [tuple(s) for s in out.stresses], n))
        f_ext = analysis.stage_load(model, ins.stage)        # with the pore force (spec 010)
        held = set()
        for r in model.stages[ins.stage].restraints:
            if r.x:
                held.add(2 * r.node)
            if r.y:
                held.add(2 * r.node + 1)
        free = [i for i in range(n) if i not in held]
        residual = np.linalg.norm((f_int - f_ext)[free])
        assert residual <= 1e-6 * np.linalg.norm(f_ext[free]), residual
        # admissible in effective stresses
        prepared = RUST.prepare(solver.geometry(solver_model, points))
        s = np.array(out.stresses)
        again = np.asarray(prepared.integrate(s, np.zeros((len(points), 3))).stresses)
        assert np.abs(again - s).max() <= 1e-9 * np.abs(s).max()
