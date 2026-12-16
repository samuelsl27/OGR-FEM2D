# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.163 (spec 034, part B, T5 to T9) — the heat the water carries in the
model, the file, the results and the operations. Against:

* **the model** (D7): the advection without the flow of a stage, refused
  naming the stage; the setting a boolean;
* **the translation** (D5): the column of VER-THM-07 through the model is
  the steady column of Bredehoeft and Papadopulos (Kurylyk et al. 2014, Eqs.
  21-28; ``tests/_advection_034.py``), with the flow down and up; with the
  flow across, the conduction; the velocity of every point, that of the
  core's flow;
* **the file** (D12): version 33 back to the same model and bytes; a file of
  version 32, without the advection;
* **the fingerprint**: a model without the advection keeps it; with it, the
  advection and c_w move it;
* **the results** (D10, D11): the balance with the advection through the
  calculation, the notes, what decides the number (``deciding``) and the
  report;
* **the operations** (D14): ``thermal_settings`` with ``advection``;
* **rule 7**: the advection moves the number through the model.

Mutations (v0.0.163, by hand, each makes a test fail): (1) the velocity left
out of the system (``replace`` without it); (2) ``advection`` left out of the
file; (3) the advection left out of the fingerprint (caught by the model with
water that freezes, where the constants are in either way).
"""
from __future__ import annotations

import json
import tempfile
from dataclasses import replace
from pathlib import Path

import h5py
import numpy as np

import _advection_034 as ref
import _advection_models as am
import _format
from ogr_core.api import OgrApiError as ApiError
from ogr_fem2d import api
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.model import edit, fingerprint, ogr_file, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.model import thermal as mt
from ogr_fem2d.report import info
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import thermal as rt

Q = 1.0e-6 * 0.01 / 0.3
NUMBER = 1000.0 * 4186.0 * Q * 0.3 / 0.01


def heat(m):
    _engine, flows = translate.to_engine_with_flow(m)
    return list(mt.stages(m, flows=flows))


def refuses(fn, *words):
    try:
        fn()
    except (md.ModelError, ApiError) as exc:
        text = str(exc)
        assert all(w in text for w in words), text
        return
    raise AssertionError("not refused")


class TestTheModel:
    def test_without_the_flow_it_is_refused(self):
        m = am.thm07("down")
        dry = replace(m, materials=(replace(m.materials[0], pore_pressure=md.PORE_NONE),))
        refuses(lambda: mt.check(dry), "stage '1'", "has none", "spec 034, D7")
        refuses(lambda: list(mt.stages(dry)), "has none")

    def test_the_setting_is_a_boolean(self):
        m = am.thm07("down", mesh=False)
        bad = replace(m, thermal=replace(m.thermal, advection=1))
        assert any("advection is true or false" in why for _w, why in mt.problems(bad))


class TestTheTranslation:
    def test_the_column_of_bredehoeft_and_papadopulos(self):
        for direction in ("down", "up"):
            m = am.thm07(direction)
            (st,) = heat(m)
            y = np.array(m.mesh.nodes)[:, 1]
            want = (ref.column_steady(0.3 - y, 0.3, 1.0, 0.0, NUMBER) if direction == "down"
                    else ref.column_steady(y, 0.3, 0.0, 1.0, NUMBER))
            # the mapped T3, 2 x 30: 1.7e-3 C (h^2: 4.5e-4 with 4 x 60)
            assert np.nanmax(np.abs(st.temperature - want)) < 2.0e-3, direction
            assert st.notes["advection"]["velocity"] == mt.VELOCITY_STEADY
            assert st.notes["advection"]["rho_w_c_w"] == 1000.0 * 4186.0

    def test_across_the_gradient_the_conduction(self):
        m = am.thm07("across")
        (st,) = heat(m)
        y = np.array(m.mesh.nodes)[:, 1]
        assert np.nanmax(np.abs(st.temperature - y / 0.3)) < 1e-10

    def test_the_velocity_of_every_point_is_the_flow_s(self):
        m = am.thm07("down", nx=1, ny=3)
        _engine, flows = translate.to_engine_with_flow(m)
        ctx = translate.context(m)
        canon = np.arange(len(m.mesh.nodes))
        active = ctx.active_elements(0)
        system, on, _mats, _ign = mt._system(ctx, 0, active, canon, False)
        v = mt._velocities(m, 0, system, on, flows[0])
        for e, rows in zip(on, v):
            t = flows[0].mesh.first[e]
            assert np.allclose(rows, flows[0].result.velocity[t], rtol=0, atol=1e-30)
            assert abs(rows[0][1] + Q) < 1e-12 * Q

    def test_the_advection_moves_the_number(self):
        (a,) = heat(am.thm07("down"))
        (b,) = heat(am.thm07("down", advection=False))
        assert np.nanmax(np.abs(a.temperature - b.temperature)) > 0.3
        assert "advection" not in b.notes and "advection" not in b.notes["balance"]


class TestTheFile:
    def test_back_to_the_same_model_and_bytes(self):
        m = am.thm07("down")
        text = ogr_file.dumps(m)
        back = ogr_file.from_dict(json.loads(text))
        assert back == m and ogr_file.dumps(back) == text
        d = json.loads(text)
        assert d["format_version"] == 34 == ogr_file.FORMAT_VERSION
        assert d["thermal"]["advection"] is True

    def test_a_file_of_version_32(self):
        d = _format.without_33(json.loads(ogr_file.dumps(am.thm07("down"))))
        d["format_version"] = 32
        assert ogr_file.from_dict(d).thermal.advection is False


class TestTheFingerprint:
    def test_without_the_advection_it_does_not_move(self):
        m = am.thm07("down", advection=False)
        assert fingerprint.model_fingerprint(m) == fingerprint.model_fingerprint(
            edit.set_thermal(m, water_heat=4187.0))

    def test_with_it_it_does(self):
        m = am.thm07("down")
        assert fingerprint.model_fingerprint(m) != fingerprint.model_fingerprint(
            edit.set_thermal(m, advection=False))
        assert fingerprint.model_fingerprint(m) != fingerprint.model_fingerprint(
            edit.set_thermal(m, water_heat=4187.0))
        # with water that freezes the constants are in either way: the advection alone
        w = am.thm08(ny=10)
        assert fingerprint.model_fingerprint(w) != fingerprint.model_fingerprint(
            edit.set_thermal(w, advection=False))


class TestTheResults:
    def test_through_the_calculation(self):
        m = am.thm07("up")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "m.ogrfem2d"
            ogr_file.write(m, path)
            assert calc.calculate(m, path, RUST).status == "complete"
            r = calc.open_results(path, m).results
            tv = rt.ThermalView(r, 0)
            b = tv.balance()
            entered = b["fixed"] + b["convection"] + b["flux"] + b["source"] + b["advection"]
            assert abs(entered) < 1e-10 * abs(b["advection"]) and b["advection"] < 0.0
            notes = r.thermal(0)["notes"]
            assert notes["advection"]["peclet"]["over_one"] == 0
            assert abs(notes["advection"]["peclet"]["largest"] - 0.0698) < 2e-3
            with h5py.File(calc.results_path(path), "r") as h:
                deciding = [row[0].decode() for row in h["deciding"][()]]
            assert any("heat: the heat the water carries" in w for w in deciding)
            text = info.to_text(info.report(m, calc.open_results(path, m)))
            assert "(Columna): the heat the water carries" in text and "entered with the water" in text


class TestTheOperations:
    def test_the_setting(self):
        m = am.thm07("down", advection=False)
        with tempfile.TemporaryDirectory() as d:
            ogr_file.write(m, Path(d) / "m.ogrfem2d")
            ws = api.workspace(workdir=d)
            pid = api.call(ws, "project_open", path="m.ogrfem2d")["project_id"]
            got = api.call(ws, "thermal_settings", project_id=pid, advection=True)
            assert got["settings"]["advection"] is True
