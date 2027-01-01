# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The water of a material from Define Materials, and a calculation prepared,
followed, named and cancelled (spec 040, part D: D19 to D22).

Each class pins one of these:

* **the water of a material** (D19): Define Materials says its pore pressure,
  its hydraulic property and its chi, and opens each of the two dialogs on
  it; the finite-element flow is taken without the hydraulic property, and
  Check Model and the calculation refuse it by the name of the material;
* **the preparation does not freeze the window** (D20): it runs off its
  thread and a Cancel there starts nothing; the verticals of a water surface
  are cut by lots with the same numbers as all at once, bit by bit;
* **where a calculation is** (D21): automatic steps without a planned number,
  a step past the planned number without it, the time of a stage that runs
  in time in the project's unit (worked by hand: a stage from 86400 s to
  259200 s, half of it done, is the day 2), the bar moving within a stage,
  and the queue with the name each model had when it was started;
* **cancelled in the middle of a plastic stage** (D22): it stops, the file
  says it was cancelled, and the window goes on.

Author: Samuel Sáez López
"""
from __future__ import annotations

import os
import sys
import time
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

import _flow  # noqa: E402
import _results  # noqa: E402
import test_gui_compute_v0015 as tc  # noqa: E402
from ogr_fem2d.gui.compute_window import PARTS, stage_clock  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import translate, water  # noqa: E402
from ogr_fem2d.results import calculate as calc  # noqa: E402
from ogr_fem2d.results import store  # noqa: E402

APP = QApplication.instance() or QApplication([])


def _plastic() -> md.Model:
    """Layers that yield under their load, with 400 steps of load."""
    m = _results.loaded_layers()
    mats = tuple(replace(x, law=md.MOHR_COULOMB, cohesion=5.0, phi=20.0) for x in m.materials)
    return replace(m, materials=mats, solver=replace(m.solver, steps=400, automatic=None,
                                                       tolerance=1e-8))


class TestTheWaterOfAMaterial:
    def test_it_is_said_and_each_dialog_opens_on_it(self):
        with tc._Open(_flow.rectangle(npe=6)) as o:
            asked = []
            o.w._open_water = lambda which, mid: asked.append((which, mid))
            d = o.w.materials_dialog()
            assert d.water_said.text().splitlines()[0] == "Pore pressure: Finite-element flow"
            assert "Hydraulic property: " in d.water_said.text()
            assert "Suction in the effective stress: None" in d.water_said.text()
            d.pore_button.click()
            d.flow_button.click()
            mid = o.w.session.model.materials[0].id
            assert asked == [("hydraulic", mid), ("hydraulic_property", mid)]
            d.close()

    def test_what_was_typed_is_settled_before(self):
        with tc._Open(_flow.rectangle(npe=6)) as o:
            asked = []
            o.w._open_water = lambda which, mid: asked.append(which)
            d = o.w.materials_dialog()
            d.name.setText("another")
            d.ask = lambda *_: "cancel"
            d.flow_button.click()
            assert asked == []
            d.ask = lambda *_: "apply"
            d.flow_button.click()
            assert asked == ["hydraulic_property"]
            assert o.w.session.model.materials[0].name == "another"
            d.close()

    def test_the_flow_before_its_property(self):
        m = _flow.meshed(_flow.rectangle(npe=6))
        bare = replace(m, materials=(replace(m.materials[0], name="Clay", hydraulic=None,
                                             pore_pressure=md.PORE_NONE),))
        with tc._Open(bare) as o:
            mid = bare.materials[0].id
            _got, refusal = o.w.said("hydraulic_set", material=mid, method="fem")
            assert refusal is None, refusal
            d = o.w.materials_dialog()
            assert "Hydraulic property: not given; the flow needs it" in d.water_said.text()
            d.close()
            problems, _warnings = o.w._checked()
            assert [p["rule"] for p in problems] == ["hydraulic"], problems
            assert "Clay" in problems[0]["where"]
            shown = []
            o.w.confirm_save_to_compute = lambda: True
            o.w.show_problems = lambda *a, **kw: shown.append(a)
            assert o.w.compute() is not None or shown
            assert o.w.compute_window.followed is None


class TestThePreparation:
    def test_a_cancel_there_starts_nothing(self):
        with tc._Open(_results.excavated_tunnel(3)) as o:
            asked = []
            o.w.off_thread = lambda fn, title: asked.append(title)      # cancelled: None
            assert o.w.compute() is None
            assert asked == ["Preparing the calculation: translating the model..."]
            assert o.w.compute_window.followed is None and o.w.compute_window.isHidden()

    def test_the_verticals_by_lots_are_the_same(self):
        m = _flow.meshed(_flow.dam())
        ctx, base = translate.context(m), translate.to_engine(m)
        kept = water.RAYS
        rng = np.random.default_rng(7)
        mesh = water._Mesh(base, ctx.active_elements(0))
        xs = rng.uniform(0.0, 20.0, 137)
        try:
            out = {}
            for lot in (1000, 1, 10):
                water.RAYS = lot
                out[lot] = mesh.stretches(xs, np.zeros(137), np.full(137, 12.0))
        finally:
            water.RAYS = kept
        for lot in (1, 10):
            for a, b in zip(out[1000], out[lot]):
                assert a.dtype == b.dtype and np.array_equal(a, b)
        assert len(out[1000][0]) > 137


class TestWhereItIs:
    def _win(self, o, clock=()):
        win = o.w.compute_window
        win._stages["j"] = [(s.id, s.name) for s in o.m.stages]
        win._clock["j"] = (clock, 1.0 / 86400.0, "d")
        win.followed = "j"
        return win

    def _prog(self, **more):
        return {"event": calc.ITERATION, "done": 0, "total": 3, "increment": 21,
                "increments": 20, "load_from": 0.25, "load_to": 0.5, "iteration": 2,
                "max_iterations": 50, "residual": 1e-3, "cuts": 1, "seen": 1, "recent": [],
                **more}

    def test_no_step_past_the_planned(self):
        with tc._Open(_results.excavated_tunnel(3)) as o:
            win = self._win(o)
            assert win.iteration_text("j", self._prog()).startswith("Step 21, load 0.25 to 0.5 ")
            assert win.iteration_text("j", self._prog(increments=0)).startswith(
                "Step 21 (automatic steps), load")
            assert win.iteration_text("j", self._prog(increment=20)).startswith("Step 20 of 20, ")

    def test_the_time_of_a_stage_in_the_projects_unit(self):
        with tc._Open(_results.excavated_tunnel(3)) as o:
            win = self._win(o, (None, (86400.0, 259200.0), None))
            said = win.iteration_text("j", self._prog(done=1))
            assert said.startswith("Step 21, time 1.5 to 2 of 3 d; "), said
            assert "load" in win.iteration_text("j", self._prog(done=0))

    def test_the_bar_moves_within_a_stage(self):
        with tc._Open(_results.excavated_tunnel(3)) as o:
            win = self._win(o)
            win._heard("j", self._prog(done=1))
            win._show_followed()
            assert win.bar.value() == PARTS + PARTS // 2 and win.bar.maximum() == 3 * PARTS

    def test_the_clock_of_the_stages(self):
        m = _results.excavated_tunnel(3)
        s = m.stages
        m = replace(m, stages=(s[0], replace(s[1], consolidation=True, time=100.0),
                               replace(s[2], time=100.0)))
        assert stage_clock(m) == (None, (0.0, 100.0), None)

    def test_the_queue_keeps_the_name(self):
        with tc._Open(_results.excavated_tunnel(3)) as o:
            o.w.compute()
            win = o.w.compute_window
            win.wait()
            first = win.followed
            other = o.path.with_name("otro.ogrfem2d")
            o.w.session.call("project_save", path=str(other), overwrite=True)
            o.w.compute()
            win.wait()
            names = [win._name(j, o.w.session.project_id) for j in (first, win.followed)]
            title = o.w.session.model.summary.title
            assert names == ([title, title] if title else ["modelo", "otro"]), names


class TestCancelledInAPlasticStage:
    def test_it_stops_and_the_window_goes_on(self):
        with tc._Open(_plastic()) as o:
            assert o.w.compute() is None
            win = o.w.compute_window
            job = o.job()
            end = time.perf_counter() + 60.0
            prog = {}
            while time.perf_counter() < end:             # until it iterates in the stage
                prog = job.status().get("progress") or {}
                if prog.get("event") == calc.ITERATION and prog.get("increment", 0) > 2:
                    break
                assert job.status()["state"] in ("queued", "starting", "running"), job.status()
                APP.processEvents()
                time.sleep(0.01)
            assert prog.get("increment", 0) > 2 and prog["done"] == 0
            win.cancel()
            win.wait()
            assert job.status()["state"] == "cancelled" and job.proc.poll() is not None
            assert win.summary_text().startswith("Cancelled"), win.summary_text()
            h = calc.open_results(o.path).read_anyway().header
            assert h.status == store.CANCELLED
            # and it calculates again: the window goes on
            _got, refusal = o.w.said("analysis_configure", steps=1)
            assert refusal is None, refusal
            assert o.w.actions_by_key["compute"].isEnabled()
