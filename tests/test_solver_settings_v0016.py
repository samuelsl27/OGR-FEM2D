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
  self-equilibrated), for the flexible strip at 0.8 and at 0.4;
* **the defaults of a stage are those the study chose** (T7): the values
  written as "elegido" in the protocol of case 008 (esperado.json,
  "valores_por_defecto"), and a stage given no setting is solved with them;
* **every setting moves the number** (rule 7; RF-11), in the rigid strip of
  case 008 on the coarse mesh of its study, taken to 2 delta_e (yielding,
  below collapse): a loose tolerance stops every increment at its first
  correction and gives a pressure more than 1 % of (2 + pi) c higher; the
  number of equal steps, a list of load factors and the automatic size each
  end at another pressure; with too few iterations the stage does not
  converge, and how far it gets and the smallest increment it tries follow
  the cuts allowed; without the line search it does not converge (T5b).

* **an elastic model is translated with one step** (spec 007, T7, decision
  of the owner): every stage of ``translate.to_engine`` of a meshed model,
  and the value said with the result; a model with a plastic law takes the
  engine's default.

Mutations (spec 007, tasks.md, T7): the five defaults of ``Stage`` changed,
and ``analysis`` passing a fixed value instead of the stage's steps,
tolerance, iterations, cuts and line search.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

import _footing as ft
import _models
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as m
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb
from ogr_fem2d.model import translate

COARSE = (30.0, 30.0, 0.5, 1.5 ** 0.5)          # the first mesh of the study of case 008
ELASTIC = Elastic(ft.E, ft.NU)
CHOSEN = json.loads((Path(__file__).resolve().parents[1] / "validacion" / "casos"
                     / "008-prandtl-zapata-tresca" / "esperado.json"
                     ).read_text(encoding="utf-8"))["estudios"]["valores_por_defecto"]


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


class TestTheDefaults:
    def test_they_are_those_the_study_chose(self):
        stage = m.Stage(active=())
        assert stage.tolerance == CHOSEN["tolerancia"]["elegido"]
        assert stage.steps == CHOSEN["escalones"]["elegido"]["iguales"]
        assert stage.factors is None and stage.automatic is None
        assert stage.max_iterations == CHOSEN["iteraciones_max"]["elegido"]
        assert stage.max_cuts == CHOSEN["particiones_max"]["elegido"]
        ls = CHOSEN["busqueda_lineal"]["elegido"]
        assert stage.line_search == solver.LineSearch(ls["beta_ls"], ls["amp"], ls["eta_max"],
                                                      ls["eta_min"], ls["busquedas"])
        # the tolerance, the largest of the sweep that met the criterion over 100 (D1)
        assert stage.tolerance in CHOSEN["tolerancia"]["barrido"]
        assert stage.max_cuts in CHOSEN["particiones_max"]["barrido"]
        assert m.problems(ft.rigid(_mesh(), [0.01], {})) == []

    def test_a_stage_given_no_setting_is_solved_with_them(self):
        mesh = _mesh()
        o = analysis.run(ft.rigid(mesh, [0.01], {}, ELASTIC), RUST)[0]
        chosen = m.Stage(active=())
        assert (o.steps, o.tolerance) == (chosen.steps, chosen.tolerance)
        assert [round(i.end * chosen.steps) for i in o.increments] == list(range(1, chosen.steps + 1))


def _strip(**settings):
    """The rigid strip of case 008 on the coarse mesh, one stage to 2 delta_e,
    with the defaults and ``settings`` over them: (pressure over (2 + pi) c,
    the stage) or (None, the failure)."""
    mesh = _mesh()
    de = ft.elastic_settlement(mesh, RUST)
    out, err = ft.stages(ft.rigid(mesh, [2.0 * de], settings), RUST)
    if err is not None:
        return None, err
    return ft.pressure(mesh, out[0]) / ft.P_LIM, out[0]


class TestEverySettingMovesTheNumber:
    def test_the_tolerance(self):
        p, stage = _strip()
        assert 0.85 < p < 0.95 and any(stage.plastic)         # yielding, below collapse
        assert max(i.iterations for i in stage.increments) > 3
        loose, stopped = _strip(tolerance=1e-2)
        assert all(i.iterations == 1 for i in stopped.increments)
        assert loose - p > 0.01                               # not converged, and it shows
        finer, _ = _strip(tolerance=1e-4)
        assert abs(finer - p) > 1e-5

    def test_the_steps(self):
        p, stage = _strip()
        assert len(stage.increments) == 20 and stage.cuts == 0
        for steps in (5, 40):
            other, _ = _strip(steps=steps)
            assert abs(other - p) > 1e-5, steps

    def test_the_load_factors(self):
        p, _ = _strip()
        other, stage = _strip(factors=(0.5, 1.0))
        assert abs(other - p) > 1e-5
        ends = [i.end for i in stage.increments if i.status != solver.CUT]
        assert 0.5 in ends and ends[-1] == 1.0 and len(ends) < 20

    def test_the_automatic_size(self):
        p, _ = _strip()
        other, stage = _strip(automatic=solver.Automatic(3, 0.1, 0.5, 0.05))
        assert abs(other - p) > 1e-7
        sizes = [round(i.end - i.start, 9) for i in stage.increments if i.status != solver.CUT]
        # not equal steps, and the minimum holds (the last one ends at 1, whatever is left)
        assert len(set(sizes)) > 1 and min(sizes[:-1]) >= 0.05 - 1e-9

    def test_the_iterations(self):
        assert _strip()[0] is not None
        p, err = _strip(max_iterations=3, max_cuts=0)
        assert p is None and isinstance(err, solver.NotConvergedError)
        assert err.history[-1][1] == 3 and err.reached == 0.0

    def test_the_cuts(self):
        got = [_strip(max_iterations=3, max_cuts=cuts)[1] for cuts in (0, 4, 16)]
        assert all(isinstance(err, solver.INCREMENT_FAILURES) for err in got)
        none, four, sixteen = got
        assert none.reached == 0.0 < four.reached < sixteen.reached < 1.0
        assert none.smallest == 1.0 / 20 and four.smallest < none.smallest

    def test_the_line_search(self):
        p, stage = _strip()
        assert p is not None and sum(i.searches for i in stage.increments) > 0
        without, err = _strip(line_search=None)
        assert without is None and isinstance(err, solver.INCREMENT_FAILURES)
        assert err.reached < 1.0


class TestTheElasticModel:
    def test_it_is_translated_with_one_step(self):
        m = translate.mesh(_models.with_stages(_models.tunnel(), 3))
        engine = translate.to_engine(m)
        assert all(isinstance(mat.law, Elastic) for mat in engine.materials)
        assert [st.steps for st in engine.stages] == [1, 1, 1]
        said = {what: value for what, value, _why in translate.deciding_values(m)}
        assert said["solver: steps"] == 1
        # the rest are the engine's
        default = translate.em.Stage(active=())
        assert all((st.tolerance, st.max_iterations, st.max_cuts, st.line_search)
                   == (default.tolerance, default.max_iterations, default.max_cuts,
                       default.line_search) for st in engine.stages)

    def test_a_plastic_law_takes_the_engine_s_default(self):
        plastic = MohrCoulomb(ft.E, ft.NU, ft.C, 0.0, 0.0)
        default = translate.md.SolverSettings()
        assert (translate.stage_settings(default, [ELASTIC, plastic])["steps"]
                == m.Stage(active=()).steps == 20)
        assert translate.stage_settings(default, [ELASTIC, ELASTIC])["steps"] == 1
