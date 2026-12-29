# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
Why a trial of the strength reduction does not converge, and where (spec
038, D21, D25, D28, D31; REP-01, REP-05, REP-08, REP-31):

* a trial whose first increment fails reached nought of the load, and is a
  row like any other;
* one that used up the iterations allowed says so and says where the largest
  unbalanced force was; with more iterations the same factor converges, below
  the limit load of Prandtl (F = 1 / 0.9 in the footing);
* the factor closed by such a trial is said beside the factor, and a cap that
  does not decide it says nothing;
* one that stopped at a point says its element; every trial stopping at the
  same one, two at least, is said too;
* a stage that changes the law of an element says how many;
* the file, the API, the report and the compute window carry it.

Griffiths and Lane (1999), p. 390, take as failure that the solution does not
converge within the iterations the user allows, with the nodal displacements
growing at once: the cap decides, so it is shown. No source read gives a
criterion to tell a local failure from a mechanism, so the program says the
place and leaves the judgement.

Mutations: the cause always the iterations; the place without its node; the
local mark with one trial; the warnings out of the report; the change counted
with the same law. Each one makes a test fail.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
import tempfile
from dataclasses import replace

import _footing as ft
import _models
import test_ssr_calculate_v0027 as ssr_case
import test_ssr_run_v0026 as run_case

from ogr_fem2d.api.ops import results as results_ops
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference.drucker_prager import DruckerPrager
from ogr_fem2d.gui.compute_window import ComputeWindow
from ogr_fem2d.model import stages, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.report import info
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import store


def _footing(**settings):
    return ft.flexible(run_case.MESH, [0.5 * ft.P_LIM, 0.9 * ft.P_LIM],
                       dict(run_case.DEFAULTS, **settings))


class TestATrialThatFails:
    @classmethod
    def _before(cls):
        if not hasattr(cls, "_kept"):
            cls._kept = analysis.stage_from(_footing(), 0, None, RUST)
        return cls._kept

    def test_in_its_first_increment(self):
        row = sr.trial(_footing(max_cuts=0, steps=1), 1, self._before(), 2.5, variant=RUST).row
        assert not row.converged and row.reached == 0.0
        assert row.cause in sr.CAUSES and row.failure

    def test_by_the_iterations_allowed(self):
        few = sr.trial(_footing(max_iterations=6, max_cuts=1), 1, self._before(), 1.1,
                       variant=RUST).row
        assert not few.converged and few.cause == sr.ITERATIONS
        # it is not the failure of the ground: 1.1 < 1 / 0.9
        many = sr.trial(_footing(max_iterations=50, max_cuts=1), 1, self._before(), 1.1,
                        variant=RUST).row
        assert many.converged and many.cause == "" and many.place is None
        x, y = few.place                              # a node, near the footing
        assert (x, y) in run_case.MESH.nodes and few.element is None
        assert abs(x) < 3.0 * ft.B and -3.0 * ft.B < y <= 0.0

    def test_at_a_point(self):
        """The footing pulled up on a Drucker-Prager ground without
        dilatancy, whose apex is refused."""
        law = DruckerPrager(ft.E, ft.NU, ft.C, math.radians(25.0), 0.0)
        m = run_case._model([-0.6], law, steps=1, max_cuts=0)
        row = sr.trial(m, 0, None, 2.5, variant=RUST).row
        assert not row.converged and row.cause == sr.POINT
        assert f"element {row.element}," in row.failure
        corners = [m.nodes[n] for n in m.elements[row.element][:3]]
        assert min(p[0] for p in corners) < row.place[0] < max(p[0] for p in corners)
        assert min(p[1] for p in corners) < row.place[1] < max(p[1] for p in corners)

    def test_every_failure_of_a_stage_has_its_cause(self):
        from ogr_fem2d.engine.reference import solver
        assert set(sr._CAUSE_OF) == set(solver.STAGE_FAILURES)
        assert set(sr._CAUSE_OF.values()) == set(sr.CAUSES)


def _trial(k, factor, cause="", element=None):
    return store.SsrTrial(index=k, factor=factor, converged=not cause, solved=not cause,
                          reached=0.5, smallest=None, displacement=None, iterations=1,
                          increments=1, seconds=0.0, failure=cause, fields=False, cause=cause,
                          place=(1.0, 2.0) if cause else None, element=element)


def _reduction(*trials, **kw):
    return store.Ssr(0, "1", {}, store.COMPLETE, 1.0, (1.0, 1.1), "found", len(trials), 1, 1, 1,
                     0, tuple(trials), **kw)


class TestTheLocalMark:
    def test_two_at_the_same_element(self):
        ok, a, b = _trial(0, 1.0), _trial(1, 1.2, "point", 7), _trial(2, 1.1, "point", 7)
        assert _reduction(ok, a, b).local.element == 7
        assert _reduction(ok, a).local is None                    # one says nothing
        assert _reduction(ok, a, _trial(2, 1.1, "point", 8)).local is None
        assert _reduction(ok, a, b, _trial(3, 1.05, "iterations")).local is None
        assert _reduction(ok, a, b).warnings == ("local",)

    def test_the_closing_trial_is_the_smallest_that_failed(self):
        ok = _trial(0, 1.0)
        far, near = _trial(1, 1.5, "iterations"), _trial(2, 1.1, "line_search")
        assert not _reduction(ok, far, near).by_the_cap
        assert _reduction(ok, _trial(1, 1.5, "line_search"),
                          _trial(2, 1.1, "iterations")).by_the_cap
        # a file of before does not know why
        old = replace(_trial(1, 1.5, "iterations"), cause="", place=None)
        assert _reduction(ok, old).warnings == ()


class TestTheChangeOfMaterials:
    def test_the_elements_whose_law_changes(self):
        m = _models.with_stages(_models.layers(), 2)
        region = m.assignments[0].point
        changed = stages.assign_material(m, region, "bottom", "2")
        same = replace(changed, materials=(replace(m.materials[1], id="top"), m.materials[1]))
        for model, some in ((m, False), (changed, True), (same, False)):
            e = translate.to_engine(translate.mesh(model))
            n = sr.material_changes(e, 1)
            assert (n > 0) is some and sr.material_changes(e, 0) == 0
        assert n == 0
        e = translate.to_engine(translate.mesh(changed))
        assert sr.material_changes(e, 1) == sum(1 for k in e.element_material if k == 0)


def _said_by(data) -> tuple:
    return tuple(k for k in ("by_the_cap", "local", "material_changes") if data[k])


class TestItIsSaid:
    """The strip with 6 and with 50 iterations allowed: its factor is 1.297
    and 1.3125, and only the first is closed by the cap."""
    @staticmethod
    def _run(cap):
        m = ssr_case._strip(tolerance=0.02)
        m = replace(m, solver=replace(m.solver, max_iterations=cap, max_cuts=1))
        with tempfile.TemporaryDirectory() as d:
            path, done = ssr_case._calculated(m, d)
            r = store.read(calc.results_path(path))
            s = r.ssr()
            section = next(x for x in info.report(m, calc.open_results(path, m))
                           if x.key == "ssr")
            return done, s, section, results_ops._ssr_dict(r)

    def test_with_the_cap_that_closes_it(self):
        done, s, section, data = self._run(6)
        assert s.by_the_cap and s.max_iterations == 6 and s.warnings == ("by_the_cap",)
        assert tuple(done.ssr_warnings) == s.warnings == _said_by(data)
        labels = [str(r[0]) for r in section.rows]
        assert any("iterations allowed" in x or "by_the_cap" in x for x in labels), labels
        closing = next(t for t in data["trials"] if t["factor"] == s.closing.factor)
        assert closing["cause"] == "iterations" and len(closing["place"]) == 2
        said = ComputeWindow._ssr_summary(dict(ssr_status=store.COMPLETE, ssr_factor=s.factor,
                                               ssr_reason="found", ssr_warnings=done.ssr_warnings))
        assert "iterations" in said and "Warning" in said

    def test_with_the_cap_that_does_not(self):
        done, s, section, data = self._run(50)
        assert s.warnings == () == tuple(done.ssr_warnings) == _said_by(data)
        assert not any("iterations allowed" in str(r[0]) for r in section.rows)
        said = ComputeWindow._ssr_summary(dict(ssr_status=store.COMPLETE, ssr_factor=s.factor,
                                               ssr_reason="found", ssr_warnings=()))
        assert "Warning" not in said
