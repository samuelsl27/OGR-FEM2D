# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.121 (spec 027, ampliación, T15-T16; D29-D33) — reading the extension:
mu + k sigma and the range at three sigmas, the curve of error, the
statistics of the supports, a sample kept read as results, and the CSV
tables.

Invariants protected:

* **mu + k sigma** (D30): k = 0 is the mean, bit for bit; k = 1 minus
  k = -1 is twice the deviation; k outside -3 ... 3 refused by name; the range
  ``three_sigma`` holds every k of -3 ... 3 (rule 7: k and the range move the
  drawing);
* **the curve of error** (D31): along a line, the mean and the deviation at
  each point are those of the statistic at that point;
* **the supports** (D29): ``statistics_supports`` gives the rows the file
  holds;
* **a sample kept** (D33): ``results_field`` with ``sample`` draws that
  sample's file, which is not the base; without samples kept, refused by
  name; a sample and a trial at once, refused;
* **the tables** (D32): the samples and a curve of error as CSV, their
  numbers read back the same; the header says the method, the seed and the
  variables with their means;
* ``statistics_configure`` says what keeping the samples would take.

Mutations (v0.0.121, by a script): mu + k sigma with k left out; the
curve of error with the deviation at the first point everywhere. Each one
makes a test fail.
"""
from __future__ import annotations

import csv
import io
import math
import tempfile
from dataclasses import replace
from pathlib import Path

import _models
import numpy as np
from ogr_core.api import InvalidArgument

from ogr_fem2d import api
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import ogr_file, stages, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import statistics as rs

RV = md.RandomVariable
S1 = RV("field", "", "sigma_1", std_dev=5000.0, rel_min=10000.0, rel_max=10000.0)
S3 = RV("field", "", "sigma_3", std_dev=2000.0, rel_min=4000.0, rel_max=4000.0)


def _supported(**stats) -> md.Model:
    m = _models.tunnel(stages=3)
    m = replace(m, assignments=(m.assignments[0],
                                replace(m.assignments[1], excavated=(False, True, True))),
                mesh_settings=replace(m.mesh_settings, nodes_per_element=6),
                field=md.ConstantField(30000.0, 15000.0, 10000.0, 0.0))
    m = ed.add_liner_property(m, None, name="Hormigón", formulation=md.EULER_BERNOULLI,
                              components=(md.LinerComponent(3.0e7, 0.2, 0.3),))
    m = ed.add_liner(m, "l1", md.Span("hole"), name="Anillo")
    m = stages.set_liner_stages(m, 0, "2")
    m = ed.add_bolt_property(m, None, name="Acero", kind=md.FULLY_BONDED, capacity=None,
                             residual=None)
    m = ed.add_bolt_pattern(m, "b1", md.Span("hole"), 2.0 * math.pi / 8, 1.0, install="2")
    m = translate.mesh(m)
    return replace(m, statistics=md.Statistics(True, **stats),
                   solver=replace(m.solver, cpu_percent=1))


class _Case:
    def __init__(self, m):
        self.m, self.dir = m, tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "modelo.ogrfem2d"
        ogr_file.write(m, self.path)
        calc.calculate(m, self.path)
        self.ws = api.workspace(workdir=self.dir.name)
        self.pid = api.call(self.ws, "project_open", path="modelo.ogrfem2d")["project_id"]
        self.r = calc.open_results(self.path, m).results

    def call(self, name, /, **kw):
        return api.call(self.ws, name, project_id=self.pid, **kw)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.ws.shutdown()
        self.dir.cleanup()


def _refused(fn, *words):
    try:
        fn()
    except Exception as err:                 # noqa: BLE001 - the refusal named
        for w in words:
            assert w in str(err), (w, str(err))
        return err
    raise AssertionError("accepted")


def _shared():
    """The calculation of the reading tests: point estimates of sigma_1 and
    sigma_3 on the lined and bolted tunnel, the samples kept (a folder of
    its own each time: rule 5)."""
    return _Case(_supported(method=md.POINT_ESTIMATE, variables=(S1, S3), keep_samples=True))


class TestTheCondition:
    def test_k(self):
        with _shared() as c:
            mean = rs.corner_values(c.r, 1, "sigma_1", rs.MEAN)
            std = rs.corner_values(c.r, 1, "sigma_1", rs.STD)
            assert np.array_equal(rs.corner_values(c.r, 1, "sigma_1", rs.CONDITION, 0.0), mean,
                                  equal_nan=True)
            up = rs.corner_values(c.r, 1, "sigma_1", rs.CONDITION, 1.0)
            down = rs.corner_values(c.r, 1, "sigma_1", rs.CONDITION, -1.0)
            live = np.isfinite(mean)
            assert np.allclose((up - down)[live], 2.0 * std[live], rtol=1e-12, atol=1e-9)
            _refused(lambda: rs.corner_values(c.r, 1, "sigma_1", rs.CONDITION, 3.5), "k = 3.5")
            got = c.call("results_field", quantity="sigma_1", statistic="condition", k=2.0,
                         stage="2", as_arrays=True, range_mode="three_sigma")
            base = c.call("results_field", quantity="sigma_1", statistic="mean", stage="2",
                          as_arrays=True)
            assert got["k"] == 2.0 and not np.array_equal(got["values"], base["values"])
            lo, hi = got["range"]
            for k in (-3.0, 0.0, 3.0):
                f = rs.field(c.r, 1, "sigma_1", rs.CONDITION, k=k).values
                f = f[np.isfinite(f)]
                assert lo - 1e-6 <= f.min() and f.max() <= hi + 1e-6
            assert got["range"] != base["range"]                     # rule 7


class TestTheCurveOfError:
    def test_along_a_line(self):
        with _shared() as c:
            got = c.call("statistics_query", quantity="sigma_1", kind="line",
                         points_xy=[[1.2, 0.0], [5.0, 0.0]], n=5, stage="2")
            assert len(got["rows"]) == 5 and got["what"] == "line"
            for row in got["rows"]:
                mu = rs.at(c.r, 1, "sigma_1", rs.MEAN, row["x"], row["y"])
                sd = rs.at(c.r, 1, "sigma_1", rs.STD, row["x"], row["y"])
                assert row["mean"] == mu[0][0] and row["std"] == sd[0][0]
            assert len({round(r["std"], 6) for r in got["rows"]}) > 1
            ring = c.call("statistics_query", quantity="u", kind="boundary", boundary="hole",
                          stage="2")
            assert ring["rows"] and all(r["mean"] is not None for r in ring["rows"])


class TestTheSupports:
    def test_what_the_file_holds(self):
        with _shared() as c:
            got = c.call("statistics_supports", stage="2")
            assert len(got["bolts"]) == 8 and got["liners"] and got["bars"]
            mean = c.r.statistic(1, "liners/mean")
            assert got["liners"][0]["n_start_mean"] == float(mean[0, 0])
            first = c.call("statistics_supports", stage="1")      # none installed yet
            assert first["liners"] == first["bars"] == first["bolts"] == []


class TestTheSampleKept:
    def test_drawn_as_results(self):
        with _shared() as c:
            one = c.call("results_field", quantity="sigma_1", sample=1, stage="2", as_arrays=True)
            base = c.call("results_field", quantity="sigma_1", stage="2", as_arrays=True)
            assert one["sample"] == 1 and not np.array_equal(one["values"], base["values"])
            _refused(lambda: c.call("results_field", quantity="sigma_1", sample=9), "sample")
            _refused(lambda: c.call("results_field", quantity="sigma_1", sample=1, trial=0),
                     "not both")

    def test_without_them_refused(self):
        with _Case(_supported(method=md.LATIN_HYPERCUBE, samples=2, variables=(S1,))) as c:
            _refused(lambda: c.call("results_field", quantity="sigma_1", sample=1),
                     "keep no sample")


class TestTheTables:
    def test_samples_and_curve(self):
        with _shared() as c:
            got = c.call("statistics_table", path="muestras.csv", what="samples")
            text = Path(got["path"]).read_text(encoding="utf-8")
            head = [x for x in text.splitlines() if x.startswith("#")]
            assert any("point_estimate" in x for x in head)
            assert any("sigma_1, mean 30000.0" in x for x in head)
            rows = list(csv.reader(io.StringIO("\n".join(x for x in text.splitlines()
                                                        if not x.startswith("#")))))
            assert rows[0][:3] == ["sample", "field::sigma_1", "field::sigma_3"]
            sd = c.r.statistics()
            for i, row in enumerate(rows[1:]):
                assert [float(row[1]), float(row[2])] == sd.rows["values"][i].tolist()
            got = c.call("statistics_table", path="curva.csv", what="line", quantity="sigma_1",
                         points_xy=[[1.2, 0.0], [5.0, 0.0]], n=4, stage="2")
            text = Path(got["path"]).read_text(encoding="utf-8")
            body = [x for x in text.splitlines() if not x.startswith("#")]
            assert body[0].split(",")[:6] == ["point", "x", "y", "distance", "mean", "std"]
            assert len(body) == 5
            _refused(lambda: c.call("statistics_table", path="muestras.csv", what="samples"),
                     "muestras")

    def test_the_size_said(self):
        with _shared() as c:
            got = c.call("statistics_configure")
            assert got["results_bytes"] == c.path.with_suffix(".h5").stat().st_size
            assert got["kept_bytes"] == got["results_bytes"] * 4
