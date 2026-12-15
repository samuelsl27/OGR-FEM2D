# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.126 (spec 028, part C, T11 and T12) — the results of the dynamic stages,
their histories and their spectrum, and the operations.

Invariants protected:

* **the results file**: ``/stages/NNNN/dynamic`` read back as the engine gave
  it; a static stage has none; a file damaged there is refused;
* **the quantities**: the velocity, the acceleration and the largest values
  of the stage at the nodes, drawn, queried and in the summary of a dynamic
  stage, and not in those of a static one; the last step of a history is the
  field of the end of its stage there;
* **the histories**: the stages one after another with the shared instant
  once; the user's signs (compression and shortening positive); the table
  reads back;
* **the response spectrum** against a numerical integration of the oscillator
  (SciPy, order 8) and, for a step of acceleration with no damping, 2 a / w^2;
  a very stiff oscillator follows its base (the largest acceleration of the
  record), a very soft one stays;
* **the operations**: the whole work by them (settings, stages, functions, a
  record from a file, loads, boundaries, points, the calculation, the
  histories, the spectrum, the tables), each edit one step of undo, what they
  refuse and how; the report says what decides (rule 12).

Mutations (v0.0.126, by a script, each makes a test fail): (1) the shared
instant of two stages twice; (2) the sign of the stresses of a history; (3)
the term 2 z s / w^3 of the spectrum left out; (4) the largest values of the
last step only; (5) the histories of the first point for every one.
"""
from __future__ import annotations

import csv
import io
import json
import math
import tempfile
from dataclasses import replace
from pathlib import Path

import h5py
import numpy as np
from scipy.integrate import solve_ivp

import test_dynamic_model_v0126 as tm
from ogr_core.api import InvalidArgument, NotConfigured
from ogr_core.api import OgrApiError as ApiError

from ogr_fem2d import api
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.model import edit, ogr_file, stages, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import drawing, queries, store, table
from ogr_fem2d.results import dynamic as rd
from ogr_fem2d.results import quantities as qt


def shaken() -> md.Model:
    """A static stage with the weight, and two dynamic ones: the base
    shaken."""
    m = tm.column(stages_=("peso", "a", "b"), time_step=2e-3)
    m = stages.set_stage_dynamic(m, "b", True, 0.3)
    m = stages.set_stage_dynamic(m, "a", True, 0.1)
    for k, span in ((0, tm.RIGHT), (1, tm.LEFT)):
        # the laterals, held in x in the static stage, free in the dynamic ones (with no
        # condition, the default would hold them)
        m = edit.set_condition(m, k, active=(True, False, False))
        m = edit.add_condition(m, md.FREE, span=span)
        m = edit.set_condition(m, len(m.conditions) - 1, active=(False, True, True))
    m = edit.set_time_function(m, "f", kind="harmonic", frequency=5.0, amplitude=1.0)
    m = edit.add_dynamic_load(m, md.DYN_ACCELERATION, "f", span=tm.BASE, x=1.0)
    return translate.mesh(edit.add_history_points(m, [(1.0, 10.0), (1.0, 2.5)], "eje"))


class _Done:
    """A model calculated, its folder, and its results."""

    def __init__(self, m):
        self.m, self.dir = m, tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "modelo.ogrfem2d"
        ogr_file.write(m, self.path)
        self.done = calc.calculate(m, self.path, RUST)
        self.r = calc.open_results(self.path, m).results

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.dir.cleanup()


class TestTheFileOfResults:
    def test_as_the_engine_gave_it(self):
        m = shaken()
        out = analysis.run(translate.to_engine(m), RUST)
        with _Done(m) as c:
            assert c.done.status == "complete"
            assert c.r.dynamic_info(0) is None and c.r.histories(0) is None
            assert c.r.dynamic(0, "velocity") is None
            for k in (1, 2):
                d, info = out[k].dynamic, c.r.dynamic_info(k)
                assert np.array_equal(c.r.dynamic(k, "velocity").ravel(), d.velocity)
                assert np.array_equal(c.r.dynamic(k, "largest_acceleration").ravel(),
                                      d.largest_acceleration)
                t, records = c.r.histories(k)
                assert np.array_equal(t, d.times) and np.array_equal(records, d.records)
                assert info["points"] == [(1.0, 10.0, "eje 1"), (1.0, 2.5, "eje 2")]
                assert info["error"] == d.error > 0.0 and info["notes"]["mass"] > 0.0
            assert (c.r.dynamic_info(1)["steps"], c.r.dynamic_info(2)["steps"]) == (50, 100)

    def test_a_file_damaged_there(self):
        with _Done(shaken()) as c:
            h5 = calc.results_path(c.path)
            with h5py.File(h5, "a") as f:
                del f["stages/0001/dynamic/velocity"]
            try:
                store.read(h5)
            except store.ResultsError as err:
                assert "dynamic" in str(err)
            else:
                raise AssertionError("read")


class TestTheQuantities:
    def test_at_the_nodes(self):
        with _Done(shaken()) as c:
            still, view = queries.View(c.r, 0), queries.View(c.r, 2)
            top = c.m.mesh.nodes.index((1.0, 10.0))
            h = rd.history(c.r, 0, "vx")
            got = view.at("v_x", 1.0, 10.0)
            assert abs(got[0][0] - h.values[-1]) < 1e-12 and len(got) == 1
            rows = queries.all_nodes(view, "a_x").rows
            assert rows[top].value == c.r.dynamic(2, "acceleration")[top, 0]
            big = queries.all_nodes(view, "max_v_x").rows[top].value
            last = rd.history(c.r, 0, "vx", [2])
            assert abs(big - abs(last.largest[0])) < 1e-12
            assert np.isnan(still.nodal(qt.VELOCITY)).all()
            f = drawing.field(view, "v")
            assert np.nanmax(f.values) >= abs(h.values[-1]) * (1 - 1e-9)
            assert qt.get("a").unit == qt.RATE
            text = table.to_csv(queries.all_nodes(view, "a_y"))
            assert "unit: m/s2" in text

    def test_in_the_summary_only_where_there_are(self):
        with _Done(shaken()) as c:
            ids = [{e.quantity for e in queries.summary(queries.View(c.r, k)).extremes}
                   for k in (0, 2)]
            assert "v_x" not in ids[0] and {"v_x", "a", "max_u_y"} <= ids[1]


class TestTheHistories:
    def test_one_after_another_with_the_users_signs(self):
        with _Done(shaken()) as c:
            h = rd.history(c.r, 1, "syy")
            assert len(h.times) == 151 and np.all(np.diff(h.times) > 0.0)
            assert (h.x, h.y, h.name, h.unit) == (1.0, 2.5, "eje 2", "kPa")
            # the weight of 7.5 m of ground, a compression: positive
            assert abs(h.values[0] - 150.0) < 0.5
            assert rd.history(c.r, 1, "eyy").values[0] > 0.0
            only = rd.history(c.r, 1, "syy", [2])
            assert len(only.times) == 101 and only.times[0] == 0.1
            assert np.array_equal(only.values[1:], h.values[51:])
            base = [rd.history(c.r, p, "ux").values for p in (0, 1)]
            assert abs(base[0] - base[1]).max() > 1e-4

    def test_the_table(self):
        with _Done(shaken()) as c:
            text = rd.to_csv(c.r, ["ax", "ux"], [1])
            rows = list(csv.reader(x for x in io.StringIO(text) if not x.startswith("#")))
            assert rows[0] == ["time", "p1_ax", "p1_ux"] and len(rows) == 152
            h = rd.history(c.r, 1, "ax")
            assert [float(r[1]) for r in rows[1:]] == h.values.tolist()
            assert "eje 2" in text and c.r.header.model_fingerprint in text

    def test_what_they_refuse(self):
        with _Done(shaken()) as c:
            for call in (lambda: rd.history(c.r, 5, "ux"), lambda: rd.history(c.r, 0, "other"),
                         lambda: rd.history(c.r, 0, "ux", [0])):
                try:
                    call()
                except ValueError:
                    continue
                raise AssertionError("accepted")


class TestTheSpectrum:
    def test_against_an_integration(self):
        rng = np.random.default_rng(3)
        t = np.arange(41) * 0.05
        a = np.concatenate([[0.0], rng.normal(size=39), [0.0]])
        periods, z = np.array([0.2, 0.7, 2.5]), 0.05
        got = rd.response_spectrum(t, a, periods, z)
        for k, p in enumerate(periods):
            w = 2 * math.pi / p
            x, y, sd, sa = 0.0, [0.0, 0.0], 0.0, 0.0
            for i in range(40):
                s = solve_ivp(lambda q, y: [y[1], -(a[i] + (a[i + 1] - a[i]) * q / 0.05)
                                            - 2 * z * w * y[1] - w * w * y[0]],
                              (0, 0.05), y, method="DOP853", rtol=1e-12, atol=1e-14)
                y = s.y[:, -1]
                sd, sa = max(sd, abs(y[0])), max(sa, abs(2 * z * w * y[1] + w * w * y[0]))
            assert abs(got["displacement"][k] / sd - 1) < 1e-9, p
            assert abs(got["acceleration"][k] / sa - 1) < 1e-9, p
            assert abs(got["pseudo_acceleration"][k] / (w * w * sd) - 1) < 1e-9 and x == 0.0

    def test_its_limits(self):
        # a constant acceleration, at once and with no damping: twice the static one
        t = np.linspace(0.0, 4.0, 4001)
        got = rd.response_spectrum(t, np.full(4001, 3.0), [1.0], 0.0)
        assert abs(got["acceleration"][0] / 6.0 - 1.0) < 1e-9
        a = np.sin(2 * np.pi * t)
        stiff, soft = rd.response_spectrum(t, a, [0.01, 400.0], 0.05)["acceleration"]
        assert abs(stiff - 1.0) < 0.01 and soft < 0.02
        assert np.allclose(rd.spectrum_periods(2.0, 4), [0.5, 1.0, 1.5, 2.0])
        for bad in (dict(periods=[0.0]), dict(periods=[1.0], ratio=1.0)):
            try:
                rd.response_spectrum(t, a, **bad)
            except ValueError:
                continue
            raise AssertionError(bad)


def refuses(fn, kind, word):
    try:
        fn()
    except kind as err:
        assert word in str(err) + json.dumps(getattr(err, "details", {}), default=str), str(err)
        return
    raise AssertionError(f"accepted: {word}")


class TestTheOperations:
    def test_the_whole_work(self):
        m = replace(tm.column(stages_=("peso", "sismo")), dynamics=md.Dynamics(),
                    stages=(md.Stage("peso", "peso"), md.Stage("sismo", "sismo")))
        with tempfile.TemporaryDirectory() as d:
            ogr_file.write(m, Path(d) / "m.ogrfem2d")
            t = np.arange(0.0, 0.5001, 0.01)
            Path(d, "r.txt").write_text("\n".join(f"{x:.2f} {math.sin(40 * x):.6f}" for x in t))
            ws = api.workspace(workdir=d)
            pid = api.call(ws, "project_open", path="m.ogrfem2d")["project_id"]

            def c(name, /, **kw):
                return api.call(ws, name, project_id=pid, **kw)
            try:
                got = c("dynamic_settings", time_step=0.005, damping="frequencies", f1=1.0, f2=9.0,
                        ratio=0.03)
                assert got["rayleigh"]["alpha"] > 0.0 and got["stages"] == []
                got = c("stage_dynamic", stage="sismo", time=0.5)
                assert got["stages"] == [{"stage": "sismo", "start": 0.0, "end": 0.5, "steps": 100,
                                          "step": 0.005}]
                rec = c("time_function_import", path="r.txt", unit="m/s2")
                assert rec["samples"] == 51 and rec["function"] == "f1"
                assert any("velocity" in n for n in rec["notes"])
                c("dynamic_boundary_set", kind="absorbing", boundary="e", start=[0, 0], end=[2, 0])
                for s, e in (([2, 0], [2, 10]), ([0, 10], [0, 0])):
                    c("dynamic_boundary_set", kind="free_field", boundary="e", start=s, end=e)
                got = c("dynamic_load_set", kind="wave_acceleration", function="f1", boundary="e",
                        start=[0, 0], end=[2, 0], x=1.0)
                assert got["load"] == 0 and got["problems"] == []
                c("history_point_add", start=[1, 0], end=[1, 10], n=3, name="eje")
                c("mesh_generate")
                modes = c("natural_frequencies", stage="peso", n=3)["modes"]
                assert len(modes) == 3 and modes[0]["period"] > modes[1]["period"]
                assert abs(sum(x["mass_y"] for x in modes)) < 1.0 and modes[0]["damping"] > 0.0
                c("project_save")
                job = c("analysis_run", wait=300)
                assert job["state"] == "done", job
                h = c("history_get", index=2, channel="ax", every=10)
                assert h["steps"] == 100 and len(h["values"]) == 11 and h["name"] == "eje 3"
                s = c("response_spectrum", index=2, n=20, longest=1.0, path="espectro.csv")
                assert len(s["periods"]) == 20 and Path(s["path"]).exists()
                refuses(lambda: c("history_get", index=9, channel="ax"), InvalidArgument, "9")
                refuses(lambda: c("response_spectrum", index=0, channel="ux"), ApiError, "channel")
                out = c("history_table", path="h.csv", channels=["ux"])
                assert Path(out["path"]).read_text(encoding="utf-8").count("\n") > 100
                # the report says what decides it (rule 12)
                text = json.dumps(c("results_report", format="text"), ensure_ascii=False, default=str)
                for word in ("gamma and beta of Newmark", "outcrop", "elastic", "0.03"):
                    assert word in text, word
                c("time_function_set", function="f1", name="otro")
                c("dynamic_load_set", load=0, kind="wave_acceleration", function="f1", boundary="e",
                  start=[0, 0], end=[2, 0], x=2.0, active_stages=["sismo"])
                got = c("dynamic_get")
                assert got["loads"][0]["active"] == {"peso": False, "sismo": True}
                assert got["functions"][0]["name"] == "otro"
                refuses(lambda: c("time_function_delete", function="f1"), ApiError, "follow")
                for name, kw in (("dynamic_load_delete", dict(load=0)),
                                 ("time_function_delete", dict(function="f1")),
                                 ("dynamic_boundary_delete", dict(dynamic_boundary=2)),
                                 ("history_point_delete", dict(index=0))):
                    c(name, **kw)
                undo = c("project_history")["undo"]
                assert undo[-1] == "Delete history point" or undo[0] == "Delete history point"
                got = c("dynamic_get")
                assert (len(got["loads"]), len(got["boundaries"]), len(got["points"])) == (0, 2, 2)
            finally:
                ws.shutdown()

    def test_what_they_refuse(self):
        ws = api.workspace()
        from ogr_fem2d.api.workspace import Held
        pid = ws.add(Held(tm.column())).id

        def c(name, /, **kw):
            return api.call(ws, name, project_id=pid, **kw)
        refuses(lambda: c("dynamic_settings", damping="x"), ApiError, "damping")
        refuses(lambda: c("dynamic_load_set", kind="x", function="f", boundary="e"), ApiError,
                "dynamic load kind")
        refuses(lambda: c("dynamic_boundary_set", kind="x", boundary="e"), ApiError,
                "dynamic boundary kind")
        refuses(lambda: c("history_point_add", at=[0, 0], n=3), InvalidArgument, "one point")
        refuses(lambda: c("time_function_set", kind="x"), ApiError, "time function kind")
        refuses(lambda: c("natural_frequencies", n=0), InvalidArgument, "at least one")
        refuses(lambda: c("dynamic_load_set", kind="velocity", function="f", boundary="e", x=1.0),
                ApiError, "does not exist")
        ws.shutdown()

    def test_the_results_with_none(self):
        m = translate.mesh(replace(tm.column(), stages=(md.Stage("1"),), dynamics=md.Dynamics()))
        with _Done(m) as c:
            ws = api.workspace(workdir=c.dir.name)
            pid = api.call(ws, "project_open", path="modelo.ogrfem2d")["project_id"]
            refuses(lambda: api.call(ws, "history_get", project_id=pid, index=0, channel="ux"),
                    NotConfigured, "no dynamic stage")
            ws.shutdown()
