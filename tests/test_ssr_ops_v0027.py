# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.27 (spec 009, T10; RF-12, D15, D18) — the operations of the strength
reduction: ``ssr_configure``, ``ssr_area_set``, ``ssr_area_delete``,
``material_set`` with ``ssr`` and ``analysis_configure`` with
``cpu_percent``; from Python, the command line and the MCP server.

Invariants protected:

* **each argument reaches the model as one undo step**, and undoing gives
  the model before; without arguments nothing changes and no step is left;
* **refused by name**: an argument that does not exist, a value of another
  type, a mode or a kind that does not exist, the stage and last_stage at
  once; and what the model refuses (a tolerance the engine does not take, a
  stage that does not exist, areas of two kinds, a polygon that crosses
  itself, an area that does not exist), with its rule, the model untouched;
* **last_stage** sets the stage back to the last (None);
* the areas get ids of their own, and a new one is of search by default;
* the command line answers what Python answers, and refuses the same; the
  operations are in the registry, whose every one is a tool of the MCP
  server (tests/test_mcp_server_v0013.py).

Mutations (v0.0.27, by hand on api/ops/analysis.py): the mode not checked;
last_stage ignored; the area of an edit not given back. Each one makes a
test fail.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import _models
from ogr_core.api import InvalidArgument, NotFound

from ogr_fem2d import api
from ogr_fem2d.api.workspace import Held
from ogr_fem2d.model import model as md
from ogr_fem2d.model import ogr_file

ROOT = Path(__file__).resolve().parents[1]
SQUARE = [[-2.0, -2.0], [2.0, -2.0], [2.0, 2.0], [-2.0, 2.0]]


def _with(m=None):
    ws = api.workspace()
    return ws, ws.add(Held(m or _models.meshed(_models.with_stages(_models.tunnel(), 2)))).id


def _refused(fn, kind, *words):
    try:
        fn()
    except kind as err:
        text = str(err)
        for w in words:
            assert w in text, (w, text)
        return err
    raise AssertionError(f"accepted; expected {kind.__name__}")


def _model(ws, pid) -> md.Model:
    return ws.get(pid).project.model


class TestSsrConfigure:
    def test_each_argument_one_step(self):
        ws, pid = _with()
        before = _model(ws, pid)
        got = api.call(ws, "ssr_configure", project_id=pid, active=True, stage="1",
                       mode="sweep", initial=0.5, step=0.25, final=3.0, tolerance=0.005,
                       f_min=0.1, f_max=10.0, max_trials=12)
        s = _model(ws, pid).ssr
        assert s == md.SsrSettings(True, "1", "sweep", 0.5, 0.25, 0.005, 3.0, 0.1, 10.0, 12)
        assert got["settings"] == ogr_file.ssr_dict(s) and got["deciding"]
        assert api.call(ws, "project_history", project_id=pid)["undo"] == ["Strength reduction"]
        api.call(ws, "project_history", project_id=pid, action="undo")
        assert _model(ws, pid) is before

    def test_without_arguments_nothing(self):
        ws, pid = _with()
        got = api.call(ws, "ssr_configure", project_id=pid)
        assert got["settings"] == ogr_file.ssr_dict(md.SsrSettings()) and got["deciding"] == []
        assert api.call(ws, "project_history", project_id=pid)["undo"] == []

    def test_last_stage(self):
        ws, pid = _with()
        api.call(ws, "ssr_configure", project_id=pid, stage="1")
        assert _model(ws, pid).ssr.stage == "1"
        api.call(ws, "ssr_configure", project_id=pid, last_stage=True)
        assert _model(ws, pid).ssr.stage is None

    def test_refused_by_name(self):
        ws, pid = _with()
        before = _model(ws, pid)

        def call(**kw):
            return lambda: api.call(ws, "ssr_configure", project_id=pid, **kw)

        _refused(call(tolerancia=0.01), NotFound, "'tolerancia'", "tolerance")
        _refused(call(active="yes"), InvalidArgument, "active")
        _refused(call(max_trials=2.5), InvalidArgument, "max_trials")
        _refused(call(mode="bisect"), NotFound, "bisect", "search", "sweep")
        _refused(call(stage="1", last_stage=True), InvalidArgument, "last_stage")
        for kw, where in ((dict(tolerance=0.0), "ssr"), (dict(f_min=5.0, f_max=1.0), "ssr"),
                          (dict(stage="9"), "ssr, stage")):
            err = _refused(call(**kw), InvalidArgument)
            assert (err.details["problems"][0]["rule"], err.details["problems"][0]["where"]) \
                == ("ssr", where), kw
        assert _model(ws, pid) is before
        assert api.call(ws, "project_history", project_id=pid)["undo"] == []


class TestTheAreas:
    def test_set_change_delete(self):
        ws, pid = _with()
        got = api.call(ws, "ssr_area_set", project_id=pid, vertices=SQUARE)
        assert got["area"] == "a1"
        area = _model(ws, pid).ssr_areas[0]
        assert area == md.SsrArea("a1", md.SSR_SEARCH, tuple(map(tuple, SQUARE)))
        assert api.call(ws, "ssr_area_set", project_id=pid, vertices=SQUARE)["area"] == "a2"
        api.call(ws, "ssr_area_delete", project_id=pid, area="a2")
        got = api.call(ws, "ssr_area_set", project_id=pid, area="a1", kind="exclusion")
        assert got["area"] == "a1" and _model(ws, pid).ssr_areas[0].kind == md.SSR_EXCLUSION
        assert api.call(ws, "project_history", project_id=pid)["undo"] == [
            "Strength reduction area", "Strength reduction area",
            "Delete strength reduction area", "Strength reduction area"]
        api.call(ws, "ssr_area_set", project_id=pid, area="b", vertices=SQUARE, kind="exclusion")
        assert [a.id for a in _model(ws, pid).ssr_areas] == ["a1", "b"]

    def test_refused(self):
        ws, pid = _with()
        api.call(ws, "ssr_area_set", project_id=pid, vertices=SQUARE)
        before = _model(ws, pid)

        def call(op="ssr_area_set", **kw):
            return lambda: api.call(ws, op, project_id=pid, **kw)

        _refused(call(kind="inside", vertices=SQUARE), NotFound, "inside", "search")
        _refused(call(vertices="square"), InvalidArgument, "vertices")
        _refused(call(), InvalidArgument, "vertices")
        for kw, rule in ((dict(vertices=SQUARE, kind="exclusion"), "ssr_area"),
                         (dict(vertices=[SQUARE[0], SQUARE[2], SQUARE[1], SQUARE[3]]),
                          "ssr_area")):
            err = _refused(call(**kw), InvalidArgument)
            assert err.details["problems"][0]["rule"] == rule, kw
        err = _refused(call("ssr_area_delete", area="zz"), InvalidArgument, "zz")
        assert _model(ws, pid) is before


class TestTheMaterialAndTheProcessors:
    def test_the_mark(self):
        ws, pid = _with()
        api.call(ws, "material_set", project_id=pid, material="rock", ssr=False)
        assert _model(ws, pid).materials[0].ssr is False
        _refused(lambda: api.call(ws, "material_set", project_id=pid, material="rock", ssr="no"),
                 InvalidArgument, "ssr")

    def test_the_processors(self):
        ws, pid = _with()
        got = api.call(ws, "analysis_configure", project_id=pid, cpu_percent=25)
        assert _model(ws, pid).solver.cpu_percent == 25 and got["settings"]["cpu_percent"] == 25
        err = _refused(lambda: api.call(ws, "analysis_configure", project_id=pid,
                                        cpu_percent=0), InvalidArgument)
        assert err.details["problems"][0]["where"] == "solver, cpu_percent"


def _cli(*args, cwd):
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run([sys.executable, "-m", "ogr_fem2d.cli", "--workdir", str(cwd), *args],
                          capture_output=True, text=True, encoding="utf-8", cwd=cwd, env=env,
                          timeout=300)


class TestEverywhere:
    def test_the_command_line(self):
        m = _models.meshed(_models.tunnel())
        with tempfile.TemporaryDirectory() as d:
            ogr_file.write(m, Path(d) / "modelo.ogrfem2d")
            out = _cli("call", "ssr_configure", "--open", "modelo.ogrfem2d",
                       "--arg", "tolerance=0.005", "--json", json.dumps({"mode": "sweep"}), cwd=d)
            assert out.returncode == 0, out.stderr
            ws, pid = _with(m)
            ours = api.call(ws, "ssr_configure", project_id=pid, tolerance=0.005, mode="sweep")
            assert json.loads(out.stdout)["settings"] == ours["settings"]
            out = _cli("call", "ssr_configure", "--open", "modelo.ogrfem2d",
                       "--arg", "tolerance=0", cwd=d)
            assert out.returncode == 2 and out.stdout == ""
            assert "ssr" in json.loads(out.stderr)["error"]["message"]

    def test_the_registry(self):
        # the MCP server has one tool per operation (tests/test_mcp_server_v0013.py)
        assert {"ssr_configure", "ssr_area_set", "ssr_area_delete"} <= set(api.OPERATIONS)
