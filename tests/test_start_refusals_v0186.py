# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
What the start of a calculation refuses, and who says it (spec 038, D22 and
D24; REP-02 and REP-04):

* a job that is refused ends "failed" with its reason, whatever its problems
  are made of: they travel as plain data;
* the validation of the model says what the start would refuse: a saturated
  weight with the pressures of the finite-element flow, a material of the
  real surface without K, a brittle material whose residual state has no
  strength at all, two temperatures at a node;
* the start asks the same before it opens a job.

Mutations: the problems written as they come; the validation without the
start; the start without the heat. Each one makes a test fail.

Author: Samuel Sáez López
"""
from __future__ import annotations

import json
import tempfile
from dataclasses import replace
from pathlib import Path

import _flow
import _models
from ogr_core.api import OgrApiError

from ogr_fem2d import api
from ogr_fem2d.api import worker
from ogr_fem2d.api.workspace import Held
from ogr_fem2d.model import edit
from ogr_fem2d.model import model as md
from ogr_fem2d.model import ogr_file
from ogr_fem2d.model import thermal
from ogr_fem2d.model import translate
from ogr_fem2d.results import calculate as calc


def _validated(m) -> dict:
    ws = api.workspace()
    return api.call(ws, "project_validate", project_id=ws.add(Held(m)).id)


def _saturated_flow():
    """The weight of the flow's material, saturated under its table, with
    the gravitational field of the real surface."""
    m = _flow.rectangle(loading=md.FIELD_AND_BODY)
    m = edit.set_field(m, md.SurfaceGravityField())
    m = edit.set_material(m, "soil", k=0.5, kz=0.5, sat_unit_weight=22.0,
                          use_sat_unit_weight=True)
    return translate.mesh(m)


def _no_k():
    m = edit.set_field(_models.layers(), md.SurfaceGravityField())
    return translate.mesh(edit.set_material(m, "bottom", k=0.5, kz=0.5))


class TestAJobIsRefusedWithItsReason:
    def _told(self, err):
        def run(_ctx):
            raise err
        try:
            worker.plain_problems(run)(None)
        except Exception as got:                       # noqa: BLE001 - looked at
            return got
        raise AssertionError("it did not raise")

    def test_the_problems_are_plain_data(self):
        for err in (md.ModelError([md.Problem("field", "material 'x'", "no K")]),
                    translate.em.InputError([translate.em.Problem("field", "material 'x'",
                                                                  "no K")])):
            got = self._told(err)
            assert got is err and "no K" in str(got)
            # what the core's job writes
            assert json.loads(json.dumps(list(got.problems))) == [
                {"rule": "field", "where": "material 'x'", "message": "no K"}]

    def test_others_are_left_alone(self):
        err = ValueError("plain")
        assert self._told(err) is err and not hasattr(err, "problems")

    def test_both_jobs_carry_it(self):
        for run in (worker.run_calculation, worker.run_mesh):
            assert run.__wrapped__.__name__ == run.__name__


class TestTheValidationSaysIt:
    def test_a_saturated_weight_with_the_flow(self):
        m = _saturated_flow()
        assert md.problems(m) == []
        out = _validated(m)
        assert not out["ready"] and [p["rule"] for p in out["problems"]] == ["field"]
        assert "does not split the column" in out["problems"][0]["message"]

    def test_the_real_surface_without_k(self):
        out = _validated(_no_k())
        assert not out["ready"]
        assert [p["where"] for p in out["problems"]] == ["material 'top'"]
        good = edit.set_material(_no_k(), "top", k=0.5, kz=0.5)
        assert _validated(good)["ready"]

    def test_a_residual_state_with_no_strength(self):
        """sigma_t,r = 0 with c_r = 0: refused as before (not a point of the
        apex, a law the engine does not take), and now said when validating."""
        m = _models.meshed(_models.tunnel())
        m = replace(m, materials=(replace(m.materials[0], law=md.MOHR_COULOMB, cohesion=1.0e3,
                                          phi=35.0, psi=0.0, tension=100.0,
                                          residual_cohesion=0.0, residual_phi=30.0,
                                          residual_tension=0.0),))
        assert md.problems(m) == []
        out = _validated(m)
        assert not out["ready"] and out["problems"], out

    def test_two_temperatures(self):
        """What the heat refuses is asked by the start, not only by the run."""
        m = _models.meshed(_models.strip())
        asked = []
        before = thermal.check
        thermal.check = lambda model: asked.append(model) or (_ for _ in ()).throw(
            md.ModelError([md.Problem("thermal", "stage '1'", "two temperatures")]))
        try:
            found = calc.start_problems(m)
        finally:
            thermal.check = before
        assert [p.message for p in found] == ["two temperatures"] and asked == [m]


class TestTheStart:
    def test_it_is_refused_before_a_job(self):
        ws = api.workspace()
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "modelo.ogrfem2d"
            ogr_file.write(_no_k(), path)
            pid = api.call(ws, "project_open", path=str(path))["project_id"]
            try:
                api.call(ws, "analysis_run", project_id=pid)
            except OgrApiError as err:
                assert "needs its K" in str(err)
            else:
                raise AssertionError("it started")
            assert not api.call(ws, "job_list")["jobs"]

    def test_it_is_worked_out_once(self):
        import importlib
        workspace = importlib.import_module("ogr_fem2d.api.workspace")
        held = Held(_no_k())
        calls = []
        before = calc.prepare
        calc.prepare = lambda m: calls.append(m) or before(m)
        try:
            a, b = workspace.start_problems(held), workspace.start_problems(held)
        finally:
            calc.prepare = before
        assert a == b and a and len(calls) == 1
