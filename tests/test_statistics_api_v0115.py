# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.115 (spec 027, T5-T7; D16, D17, D19, D20) — the probabilistic analysis
in the file, the fingerprint, the operations, the reading and the report.

Invariants protected:

* **the file 23**: the analysis written and read back the same, bytes and
  value; a file of version 22 read with none, and written as 23; a value
  of the wrong type refused by name;
* **the fingerprint** (D17): a model with the analysis off keeps the one it
  had; on, it moves, and the seed moves it; renaming the material of a
  variable everywhere does not;
* **the operations**: ``statistics_configure`` one step of undo, with how
  many calculations and the warning above 200 (D14); activating it without
  variables refused by its rule; ``random_variable_set`` adds and changes,
  with the mean of the model, and refuses a parameter the model does not
  use (even with the analysis off); ``random_variable_delete`` takes its
  correlation with it; ``random_variable_list`` offers what D3 says;
* **the calculation by ``analysis_run``**: the job ends with the analysis
  complete and the samples heard; ``statistics_get`` says the method, the
  samples, the variables with their means and, with SSR, the two
  probabilities of failure each with its method (and the threshold moves
  them: rule 7); ``results_field`` with a statistic draws what the file
  holds (the mean at the nodes of every element), the cv and the yield;
  ``statistics_query`` at a point and at the points;
* **the report** has its section and its deciding values (rule 12): the
  method, the samples and seed said as the program's defaults or the
  user's, every variable with its mean;
* **a point of the point estimates the model does not take** is refused
  by ``analysis_run`` before the job starts.

Mutations (v0.0.115, by hand): the fingerprint without the analysis when
on; the place of the material in the variable not taken. Each one makes a
test fail.
"""
from __future__ import annotations

import json
import math
import tempfile
from dataclasses import replace
from pathlib import Path

import _format
import _models
import numpy as np
from ogr_core.api import InvalidArgument, NotConfigured

from ogr_fem2d import api
from ogr_fem2d.api.workspace import Held
from ogr_fem2d.model import fingerprint, ogr_file, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.report import info
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import statistics as rs

RV = md.RandomVariable
S1 = RV("field", "", "sigma_1", std_dev=5000.0, rel_min=10000.0, rel_max=10000.0)
S3 = RV("field", "", "sigma_3", std_dev=2000.0, rel_min=4000.0, rel_max=4000.0)


def _tunnel() -> md.Model:
    return translate.mesh(replace(_models.tunnel(),
                                  field=md.ConstantField(30000.0, 15000.0, 10000.0, 0.0)))


def _with_stats(m=None, **s) -> md.Model:
    m = _tunnel() if m is None else m
    return replace(m, statistics=md.Statistics(True, **s))


def _strip(**s) -> md.Model:
    m = _models.strip()
    m = replace(m, mesh_settings=replace(m.mesh_settings, boundary_nodes=20))
    m = replace(m, materials=(replace(m.materials[0], law=md.MOHR_COULOMB, cohesion=21.6,
                                      phi=0.0),),
                ssr=md.SsrSettings(active=True, tolerance=0.05),
                solver=replace(m.solver, cpu_percent=1))
    return replace(translate.mesh(m), statistics=md.Statistics(True, **s))


def _refused(fn, kind, *words):
    try:
        fn()
    except kind as err:
        for w in words:
            assert w in str(err) or w in json.dumps(getattr(err, "details", {})), (w, str(err))
        return err
    raise AssertionError(f"accepted; expected {kind.__name__}")


class _Case:
    def __init__(self, m):
        self.m, self.dir = m, tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "modelo.ogrfem2d"
        ogr_file.write(m, self.path)
        self.ws = api.workspace(workdir=self.dir.name)
        self.pid = api.call(self.ws, "project_open", path="modelo.ogrfem2d")["project_id"]

    def call(self, name, /, **kw):
        return api.call(self.ws, name, project_id=self.pid, **kw)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.ws.shutdown()
        self.dir.cleanup()


class TestTheFile:
    def test_written_and_read_back(self):
        m = _with_stats(method=md.MONTE_CARLO, samples=7, seed=3, points=5, variables=(
            S1, replace(S3, distribution="lognormal", correlated_with="sigma_1",
                        correlation=-0.4)))
        text = ogr_file.dumps(m)
        d = json.loads(text)
        assert d["format_version"] == 30 == ogr_file.FORMAT_VERSION
        assert d["statistics"]["method"] == md.MONTE_CARLO
        assert d["statistics"]["variables"][1]["correlated_with"] == "sigma_1"
        back = ogr_file.loads(text)
        assert back == m and ogr_file.dumps(back) == text

    def test_a_version_22_without_it(self):
        d = json.loads(ogr_file.dumps(_models.tunnel()))
        _format.without_23(d)
        d["format_version"] = 22
        back = ogr_file.loads(json.dumps(d))
        assert back == _models.tunnel() and back.statistics == md.Statistics()
        assert json.loads(ogr_file.dumps(back))["format_version"] == 30
        d = _format.without_25(json.loads(ogr_file.dumps(_with_stats(variables=(S1,)))))
        d["format_version"] = 22
        _refused(lambda: ogr_file.loads(json.dumps(d)), ogr_file.FileFormatError, "statistics")

    def test_a_wrong_type_refused(self):
        d = json.loads(ogr_file.dumps(_with_stats(variables=(S1,))))
        d["statistics"]["samples"] = "many"
        _refused(lambda: ogr_file.loads(json.dumps(d)), ogr_file.FileFormatError, "samples")
        d = json.loads(ogr_file.dumps(_with_stats(variables=(S1,))))
        d["statistics"]["variables"][0]["std_dev"] = "big"
        _refused(lambda: ogr_file.loads(json.dumps(d)), ogr_file.FileFormatError, "std_dev")


class TestTheFingerprint:
    def test_off_keeps_it_on_moves_it(self):
        m = _models.tunnel()
        off = replace(m, statistics=md.Statistics(False, variables=(S1,)))
        assert fingerprint.model_fingerprint(off) == fingerprint.model_fingerprint(m)
        on = replace(m, statistics=md.Statistics(True, variables=(S1,)))
        assert fingerprint.model_fingerprint(on) != fingerprint.model_fingerprint(m)
        seed = replace(on, statistics=replace(on.statistics, seed=2))
        assert fingerprint.model_fingerprint(seed) != fingerprint.model_fingerprint(on)

    def test_a_material_by_its_place(self):
        m = _models.tunnel()
        v = RV("material", "rock", "E", std_dev=1e6, rel_min=2e6, rel_max=2e6)
        on = replace(m, statistics=md.Statistics(True, variables=(v,)))
        renamed = replace(on, materials=(replace(m.materials[0], id="roca"),),
                          assignments=tuple(replace(a, material="roca") for a in m.assignments),
                          statistics=md.Statistics(True, variables=(replace(v, target_id="roca"),)))
        assert fingerprint.model_fingerprint(renamed) == fingerprint.model_fingerprint(on)


class TestTheOperations:
    def _ws(self, m=None):
        ws = api.workspace()
        return ws, ws.add(Held(m or _tunnel())).id

    def test_configure_and_the_variables(self):
        ws, pid = self._ws()
        call = lambda name, **kw: api.call(ws, name, project_id=pid, **kw)
        err = _refused(lambda: call("statistics_configure", active=True), InvalidArgument)
        assert err.details["problems"][0]["rule"] == "statistics"
        got = call("random_variable_set", target="field", parameter="sigma_1", std_dev=5000.0,
                   rel_min=10000.0, rel_max=10000.0)
        assert got["variable"]["mean"] == 30000.0 and got["calculations"] == 100
        call("random_variable_set", target="field", parameter="sigma_3", std_dev=2000.0,
             rel_min=4000.0, rel_max=4000.0, correlated_with="sigma_1", correlation=-0.5)
        # the correlation with the sensitivity: refused by its rule (the point estimates
        # take it since v0.0.120, D27)
        _refused(lambda: call("statistics_configure", active=True, method="sensitivity"),
                 InvalidArgument, "one variable at a time")
        got = call("statistics_configure", active=True)
        assert got["calculations"] == 100 and not got["warning"]
        m = ws.get(pid).project.model
        assert m.statistics.active and len(m.statistics.variables) == 2
        got = call("random_variable_list")
        assert got["problems"] == [] and got["variables"][1]["mean"] == 15000.0
        assert {(o["target"], o["parameter"]) for o in got["offered"]} >= {
            ("material", "E"), ("field", "sigma_1"), ("field", "angle")}
        call("statistics_configure", active=False)
        call("random_variable_delete", target="field", parameter="sigma_1")
        m = ws.get(pid).project.model
        assert [v.parameter for v in m.statistics.variables] == ["sigma_3"]
        assert m.statistics.variables[0].correlated_with is None
        got = call("statistics_configure", active=True, method="latin_hypercube", samples=201)
        assert got["warning"] and got["warn_above"] == 200
        undo = api.call(ws, "project_history", project_id=pid)["undo"]
        assert undo[-1] == "Probabilistic analysis" and "Random variable" in undo
        assert "Delete random variable" in undo

    def test_refused_by_name(self):
        ws, pid = self._ws()
        call = lambda name, **kw: api.call(ws, name, project_id=pid, **kw)
        _refused(lambda: call("random_variable_set", target="material", target_id="rock",
                              parameter="cohesion", std_dev=1.0), InvalidArgument, "cohesion")
        _refused(lambda: call("random_variable_set", target="rock", parameter="E"),
                 Exception, "rock")
        _refused(lambda: call("statistics_configure", method="bootstrap"), Exception, "bootstrap")
        _refused(lambda: call("random_variable_delete", target="field", parameter="sigma_z"),
                 InvalidArgument, "does not exist")
        _refused(lambda: call("random_variable_set", target="field", parameter="sigma_1",
                              correlated_with="sigma_3", uncorrelated=True),
                 InvalidArgument, "not both")
        assert api.call(ws, "project_history", project_id=pid)["undo"] == []


class TestTheCalculation:
    def test_a_job_and_what_it_says(self):
        m = _strip(method=md.LATIN_HYPERCUBE, samples=4, seed=1, variables=(
            RV("material", "soil", "cohesion", std_dev=3.0, rel_min=6.0, rel_max=6.0),))
        with _Case(m) as c:
            got = c.call("analysis_run", wait=300)
            assert got["state"] == "done", got
            s = got["summary"]
            assert s["statistics_status"] == "complete" and s["ssr_status"] == "complete"
            out = c.call("statistics_get")
            assert out["method"] == md.LATIN_HYPERCUBE and out["computed"] == 4
            assert out["variables"][0]["mean"] == 21.6 and out["seed"] == 1
            ssr = out["ssr"]
            assert ssr["with_factor"] == 4 and ssr["pf_normal"]["method"] == rs.PF_NORMAL
            assert ssr["pf_fraction"]["method"] == rs.PF_FRACTION
            f = [x for x in ssr["factors"]]
            want = sum(x < 1.0 for x in f) / 4
            assert ssr["pf_fraction"]["value"] == want
            mean, std = float(np.mean(f)), float(np.std(f, ddof=1))
            assert math.isclose(ssr["mean"], mean) and math.isclose(ssr["std"], std)
            assert math.isclose(ssr["pf_normal"]["value"],
                                0.5 * math.erfc(-(1.0 - mean) / (std * math.sqrt(2))))
            high = c.call("statistics_get", threshold=1.4)["ssr"]           # rule 7
            assert high["pf_normal"]["value"] > ssr["pf_normal"]["value"]
            assert sum(len(h["values"]) for h in out["samples"]) == 4
            sections = info.report(c.ws.get(c.pid).project.model,
                                   calc.open_results(c.path, m))
            stats = [x for x in sections if x.key == "statistics"]
            assert stats and len(stats[0].rows) >= 4

    def test_the_fields_and_the_queries(self):
        m = _with_stats(method=md.POINT_ESTIMATE, variables=(S1, S3))
        with _Case(m) as c:
            assert c.call("analysis_run", wait=300)["state"] == "done"
            r = calc.open_results(c.path, m).results
            got = c.call("results_field", quantity="sigma_xx", statistic="mean", as_arrays=True)
            want = rs.field(r, 0, "sigma_xx", "mean")
            assert np.array_equal(got["values"], want.values, equal_nan=True)
            base = c.call("results_field", quantity="sigma_xx", as_arrays=True)
            live = np.isfinite(base["values"])
            assert np.max(np.abs(got["values"][live] - base["values"][live])) <= 1e-6 * np.max(
                np.abs(base["values"][live]))           # linear in the field: the base
            std = c.call("results_field", quantity="u", statistic="std", as_arrays=True)
            assert np.nanmax(std["values"]) > 0.0 and std["statistic"] == "std"
            cv = c.call("results_field", quantity="sigma_1", statistic="cv", as_arrays=True)
            assert cv["unit"] == "dimensionless" and np.nanmax(cv["values"]) < 1.0
            y = c.call("results_field", quantity="sigma_1", statistic="yield", as_arrays=True)
            assert np.nanmax(y["values"]) == 0.0                       # elastic
            at = c.call("statistics_query", quantity="sigma_1", statistic="mean", x=0.0, y=1.5)
            assert at["rows"][0]["value"] > 0.0 and at["rows"][0]["reason"] == ""
            pts = c.call("statistics_query", quantity="sigma_1", statistic="std", kind="points")
            assert len(pts["rows"]) == len(r.mesh().points)
            mu, sd = rs.hoop(r, 0)
            assert mu.shape == sd.shape == (len(r.mesh().points),)
            _refused(lambda: c.call("results_field", quantity="sigma_1", statistic="median"),
                     Exception, "median")
            deciding = translate.deciding_values(m)
            text = json.dumps([[str(a), str(b), str(w)] for a, b, w in deciding])
            assert "Probabilistic: method" in text and "point_estimate" in text
            assert "mean 30000 (the model's), sigma 5000" in text

    def test_a_point_refused_before_the_job(self):
        m = _with_stats(method=md.POINT_ESTIMATE, variables=(
            RV("material", "rock", "nu", std_dev=0.35),))
        with _Case(m) as c:
            err = _refused(lambda: c.call("analysis_run"), InvalidArgument, "point 2")
            assert err.details["problems"][0]["rule"] == "statistics"
            assert not c.path.with_suffix(".h5").exists()

    def test_without_it_said(self):
        with _Case(_tunnel()) as c:
            assert c.call("analysis_run", wait=300)["state"] == "done"
            _refused(lambda: c.call("statistics_get"), NotConfigured, "no probabilistic")
            _refused(lambda: c.call("results_field", quantity="sigma_1", statistic="mean"),
                     InvalidArgument, "no probabilistic")
