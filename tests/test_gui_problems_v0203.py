# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.203 (spec 040, part B: T12–T17; D7–D11) — what the program says when
something is missing.

Invariants protected:

* **refreshing never raises** (I-12, I-41): the ring of STR-02 with one of
  its two radii drawn and a mesh already made; the status bar says what is
  missing, the boundary is marked on the canvas, and the API answers too;
* **Check Model** lists what the START of a calculation refuses, and its
  warnings, with the detail; it selects the object; off the window's thread
  it gives the same;
* **a refused calculation or meshing opens the list**: a mapped mesh with a
  region of 24 corners (I-14), a field whose surface is below a point of the
  model (I-32), a region without material (I-41);
* **each sentence names its datum and the dialog where it is given** (I-42,
  I-63, I-66, I-70), from the real refusal and not from a made-up message;
* **the log of the strength reduction** says where and why a trial stopped,
  and what the trials are when the stage did not converge (I-68, I-71);
* **the warnings of the heat** are the sentences they were, with their code:
  in Spanish to whoever reads in Spanish; a file from before shows its text.
"""
from __future__ import annotations

import math
import os
from dataclasses import replace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from ogr_ui import i18n as ui_i18n  # noqa: E402

import _flow  # noqa: E402
import test_gui_flow_v0065 as tg  # noqa: E402
from ogr_fem2d.api.ops import project as ops  # noqa: E402
from ogr_fem2d.gui import i18n as fem_i18n  # noqa: E402
from ogr_fem2d.gui import problems as pb  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import translate  # noqa: E402
from ogr_fem2d.results import calculate as calc  # noqa: E402

APP = QApplication.instance() or QApplication([])


def ring(n: int = 12, a: float = 1.0, b: float = 5.0) -> md.Model:
    """The quarter of a thick ring of STR-02, one region."""
    arc = [0.5 * math.pi * k / n for k in range(n + 1)]
    pts = [(b * math.cos(t), b * math.sin(t)) for t in arc]
    pts += [(a * math.cos(t), a * math.sin(t)) for t in reversed(arc)]
    base = _flow.rectangle()
    return replace(base, boundaries=(md.Boundary("ext", md.EXTERNAL, tuple(pts), True),),
                   conditions=(), flow_conditions=(),
                   assignments=(replace(base.assignments[0], point=(2.0, 2.0)),))


def radius(bid: str, t: float, a: float = 1.0, b: float = 5.0, end: float = 1.0) -> md.Boundary:
    c, s = math.cos(t), math.sin(t)
    out = a + end * (b - a)
    return md.Boundary(bid, md.MATERIAL, ((a * c, a * s), (out * c, out * s)), False)


def refused(f) -> list:
    try:
        f()
    except md.ModelError as err:
        return [{"rule": p.rule, "where": p.where, "message": p.message} for p in err.problems]
    raise AssertionError("it was not refused")


class TestAnUnfinishedDrawing:
    def test_the_first_radius_of_a_ring(self):
        meshed = translate.mesh(ring())
        t = 0.5 * math.pi * 4 / 12
        half = replace(meshed, boundaries=meshed.boundaries + (radius("r1", t, end=0.5),))
        assert ops.mesh_state(half) == "stale"
        with tg._Open(half) as o:                              # a refresh, and it raised
            assert [p["rule"] for p in o.w.unfinished] == ["dangling"]
            text = o.w.mesh_label.text()
            assert text.startswith("The drawing is not finished: segment 0 of boundary 'r1'"), text
            assert o.w.view.loose == ("r1",)
            assert o.w.view.boundary_items["r1"].pen().style() == Qt.PenStyle.DashLine
            assert o.w.view.boundary_items["ext"].pen().style() != Qt.PenStyle.DashLine
            assert not o.w.actions_by_key["compute"].isEnabled()
            # finished: what is left is the material of the new region
            o.w.session.call("boundary_edit", boundary="r1", op="delete")
            o.w.session.call("boundary_add", type=md.MATERIAL,
                             points_xy=[list(p) for p in radius("r1", t).vertices], closed=False)
            assert [p["rule"] for p in o.w.unfinished] == ["region_unassigned"]
            assert o.w.view.loose == ()
            assert o.w.session.call("project_summary")["mesh"]["state"] == "stale"

    def test_a_finished_one_says_nothing(self):
        with tg._Open(translate.mesh(ring())) as o:
            assert o.w.unfinished == [] and o.w.mesh_label.text().startswith("Mesh: ")


class TestCheckModel:
    def _stale_material(self):
        m = translate.mesh(_flow.rectangle(npe=6))
        return replace(m, materials=tuple(replace(x, E=None) for x in m.materials))

    def test_it_lists_what_the_start_refuses(self):
        m = self._stale_material()
        with tg._Open(m) as o:
            found, warned = o.w.check_model()
            assert found == [{"rule": p.rule, "where": p.where, "message": p.message}
                             for p in calc.start_problems(m)] and found
            d = o.w.problems_dialog
            assert d.isVisible() and d.tree.topLevelItemCount() == len(found) + len(warned)
            item = d.tree.topLevelItem(0)
            assert item.text(0) == "material 'soil' (Suelo)"
            assert "Properties > Define Materials" in item.text(1)
            assert item.text(2) == found[0]["message"]
            assert not d.show_button.isEnabled()               # a material is at no one place
            o.w.session.call("project_settings", title="x")
            assert "Check Again" in d.head.text()

    def test_a_model_that_can_be_calculated(self):
        with tg._Open(translate.mesh(_flow.rectangle(npe=6))) as o:
            assert o.w.check_model() == ([], [])
            assert o.w.problems_dialog.head.text() == \
                "The model can be calculated: no problems."

    def test_off_the_windows_thread_it_is_the_same(self):
        with tg._Open(self._stale_material()) as o:
            here = o.w.check_model()
            held = o.w.session.handle.project
            held._start = held._warned = None
            o.w._tasks_threaded = True
            try:
                assert o.w.check_model() == here
            finally:
                o.w._tasks_threaded = None

    def test_two_clicks_select_the_object(self):
        t = 0.5 * math.pi * 4 / 12
        m = ring()
        m = replace(m, boundaries=m.boundaries + (radius("r1", t, end=0.5),))
        with tg._Open(m) as o:
            o.w.check_model()
            assert o.w.problems_dialog.show_row(0) == ("boundary", "r1")
            assert o.w.selection == ["r1"]

    def test_the_place_of_a_problem(self):
        m = _flow.rectangle()
        assert pb.target(m, "segment 2 of boundary 'ext' = segment 0 of boundary 'x'") == (
            "boundary", "ext")
        assert pb.target(m, "the region with outline through (1.5, -2e-3)") == (
            "point", (1.5, -0.002))
        m = replace(m, conditions=(md.Condition(md.X, md.Span("ext", (0.0, 0.0), (5.0, 0.0)),
                                                active=(True,)),))
        assert pb.target(m, "condition 0 (base)") == ("boundary", "ext")
        assert pb.target(m, "flow condition 0") == ("boundary", "ext")
        assert pb.target(m, "condition 99") is None and pb.target(m, "solver") is None


class TestWhatIsRefusedOpensTheList:
    def _list(self, o) -> tuple:
        d = o.w.problems_dialog
        return d.problems, d.head.text(), d.isVisible()

    def test_a_mapped_mesh_with_many_corners(self):
        m = ring()
        m = replace(m, mesh_settings=replace(m.mesh_settings, kind="mapped", boundary_nodes=None,
                                             size=0.5))
        with tg._Open(m) as o:
            o.w.act_mesh()
            found, head, seen = self._list(o)
            assert seen and head.startswith("Not meshed.")
            assert [p["rule"] for p in found] == ["mapped_region"]
            assert "26 corners" in found[0]["message"]
            said = o.w.statusBar().currentMessage()
            assert said.startswith("Not meshed: ") and "four sides" in said, said

    def test_a_region_without_material(self):
        with tg._Open(replace(ring(), assignments=())) as o:
            o.w.act_mesh()
            found, _head, seen = self._list(o)
            assert seen and [p["rule"] for p in found] == ["region_unassigned"]

    def test_the_nodes_of_the_external(self):
        m = ring()
        m = replace(m, mesh_settings=replace(m.mesh_settings, boundary_nodes=None))
        with tg._Open(m) as o:
            o.w.act_discretize()
            said = o.w.statusBar().currentMessage()
            assert "«Nodes on the external»" in said and "boundary_nodes" not in said, said

    def test_a_field_below_the_ground(self):
        m = translate.mesh(_flow.rectangle(npe=6))             # its ground is at y = 4
        m = replace(m, field=md.GravityField(3.5, (md.Stratum(-1.0, 20.0, 0.5, 0.5),)),
                    materials=tuple(replace(x, initial_loading=md.FIELD_STRESS) for x in m.materials))
        with tg._Open(m) as o:
            text = o.w.compute()
            found, head, seen = self._list(o)
            assert seen and head.startswith("Not calculated.")
            assert "is above the surface 3.5" in found[0]["message"]
            assert "is above the surface of the field stress, 3.5 m" in text, text


class TestTheSentences:
    """Each from the refusal that gives it: a message that changes is seen."""

    def _said(self, found: list) -> str:
        return " | ".join(pb.what_text(p) for p in found)

    def test_k_and_kz(self):
        m = translate.mesh(_flow.rectangle(npe=6))
        m = replace(m, field=md.SurfaceGravityField(), materials=tuple(
            replace(x, initial_loading=md.FIELD_STRESS, k=None, kz=None) for x in m.materials))
        said = self._said([p.__dict__ if hasattr(p, "__dict__") else
                           {"rule": p.rule, "where": p.where, "message": p.message}
                           for p in calc.start_problems(m)])
        assert "needs the K and the Kz of the material: Properties > Define Materials" in said

    def test_excavating_a_region_without_material(self):
        from ogr_fem2d.model import stages
        m = replace(_flow.rectangle(), assignments=())
        said = self._said(refused(lambda: stages.set_excavated(m, (1.0, 1.0), "1", True)))
        assert said.startswith("This region has no material yet: assign one to it first")

    def test_a_geosynthetic(self):
        from ogr_fem2d.model import interfaces
        p = md.LinerProperty("g", "Geo", formulation=md.GEOSYNTHETIC)
        said = self._said(refused(lambda: interfaces.geosynthetic_law(p)))
        assert said == "A geosynthetic needs its stiffness J: Support > Liner Properties."
        assert "Geosynthetic chosen in Beam" in pb.RULE_TEXT["liner_property"]

    def test_all_of_them_in_spanish(self):
        table = fem_i18n.spanish()
        for k, v in pb.SAID.items():
            for _pattern, text in v:
                assert table[text] != text, k
        assert all(t in table for t in pb.RULE_TEXT.values())


class TestTheLogOfTheStrengthReduction:
    def _window(self, prog: dict) -> list:
        with tg._Open(_flow.rectangle()) as o:
            win = o.w.compute_window
            win._stages["j"] = [("1", "Base")]
            win._trials("j", prog)
            return win._log["j"]

    def test_where_a_trial_stopped(self):
        prog = {"event": calc.SSR_TRIAL, "stage": "1", "total": 1, "ssr_stage_solved": True,
                "ssr": [[1.0, True], [1.5, False], [1.25, False]],
                "ssr_stops": [None, {"cause": "iterations", "place": [3.0, 4.0], "material": "Clay",
                                     "reached": 0.4}, None]}
        log = self._window(prog)
        assert log[-3:] == ["    trial 1: F = 1 converges",
                            "    trial 2: F = 1.5 does not converge: the iterations ran out at "
                            "(3, 4) m, Clay", "    trial 3: F = 1.25 does not converge"], log
        assert not any("whole strength" in line for line in log)

    def test_the_trials_of_a_stage_that_did_not_converge(self):
        prog = {"event": calc.SSR_STARTED, "stage": "1", "total": 1, "ssr_stage_solved": False,
                "ssr": []}
        assert any("whole strength (F = 1)" in line for line in self._window(prog))

    def test_every_cause_has_its_words(self):
        from ogr_fem2d.engine import strength_reduction as sr
        from ogr_fem2d.gui.compute_window import ComputeWindow
        assert set(ComputeWindow.STOPS) == set(sr.CAUSES)
        assert all(t in fem_i18n.spanish() for t in ComputeWindow.STOPS.values())

    def test_a_run_says_them(self):
        import test_gui_ssr_progress_v0028 as ssr
        heard = []
        import tempfile
        from pathlib import Path
        m = ssr.meshed(ssr.ssr_case._strip()) if hasattr(ssr, "meshed") else None
        with tempfile.TemporaryDirectory() as folder:
            calc.calculate(m, Path(folder) / "m.ogrfem2d", progress=lambda p: heard.append(p))
        begun = [p for p in heard if p.event == calc.SSR_STARTED]
        assert [p.solved for p in begun] == [True]
        bad = [p for p in heard if p.event == calc.SSR_TRIAL and not p.converged]
        assert bad and all(p.cause for p in bad)
        assert all(p.cause == "" for p in heard if p.event == calc.SSR_TRIAL and p.converged)


class TestTheWarningsOfTheHeat:
    def test_the_sentences_are_those_of_before(self):
        """Two of them, as the engine wrote them until v0.0.202."""
        from ogr_fem2d.engine.reference.thermal_warnings import warning
        t1, n, c, tol = 3600.123456, 50, 0.0123456, 1e-3
        assert warning("picard_k", time=t1, passes=n, change=c, tolerance=tol) == (
            f"k(T): Picard did not converge at t = {t1:.6g} s in {n} passes "
            f"(last change {c:.3g} C, tolerance {tol:g} C): the stage stops "
            "there and its temperatures are not valid")
        assert warning("too_cold", coldest=-41.23456789, lowest=-40.0) == (
            f"the temperature fell to {-41.23456789:.6g} C, below {-40.0:.6g} C, where the "
            "apparent capacity by components may be negative (spec 033, plan): the enthalpy "
            "is not monotonic there")

    def test_in_spanish_from_the_notes(self):
        import json
        from ogr_fem2d.engine.reference import thermal as th
        from ogr_fem2d.engine.reference.thermal_warnings import warning
        from ogr_fem2d.model import report_messages, thermal
        r = th.ThermalResult([0.0], steady=True, times=[0.0])
        r.warnings.append(warning("too_cold", coldest=-41.5, lowest=-40.0))
        notes = json.loads(json.dumps(thermal._said(md.ThermalSettings(), r)))
        (w,) = report_messages.thermal_warnings(notes)
        assert str(w) == notes["warnings"][0] and w.code == "fem.thermal.warning.too_cold"
        old = {"warnings": notes["warnings"]}                  # a file of before
        assert report_messages.thermal_warnings(old) == notes["warnings"]
        fem_i18n.install()
        try:
            ui_i18n.set_language("es")
            assert fem_i18n.say(w).startswith("la temperatura ha bajado a -41.5 C, por debajo")
            assert fem_i18n.say(report_messages.thermal_warnings(old)[0]) == notes["warnings"][0]
        finally:
            ui_i18n.set_language("en")
