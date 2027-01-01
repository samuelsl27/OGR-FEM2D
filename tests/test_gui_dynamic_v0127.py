# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.127 (spec 028, part D, T13 and T14; D3, D6-D24; the guide, §2, §4, §6,
§8, §10, §11) — the dynamic analysis in the window: the Dynamic menu and its
dialogs, the marks on the canvas, and the Dynamic menu of the
interpretation (the histories, the spectrum, how the stages were solved and
the table of the histories).

Invariants protected:

* **the menu**: Dynamic between Groundwater and Statistics (D23) with its
  seven entries, each reaching its operation (rule 3; inventory), disabled
  without a model with why, in Spanish too (rule 2);
* **the settings dialog shows the model and gives ONE ``dynamic_settings``
  of what changed**: nothing touched, nothing and no step (a value with more
  decimals than the box shows is not a change); the coefficients of
  Rayleigh, or the two frequencies and the ratio, each enabled only where it
  is read, with why; the coefficients that the frequencies give, the
  engine's; the steps of each dynamic stage written as they will be (D7);
  the defaults written by a button but the step of time (rule 12); a
  refusal said in the dialog, which stays open;
* **the stages dialog**: a stage made dynamic with the time of its end, and
  back, each an operation; a refusal said;
* **the functions**: new, changed (a table or a harmonic one), read from a
  record (what is irregular in it said), deleted, and plotted;
* **the loads and the boundaries**: added on a stretch of a boundary or at a
  vertex, with what their kind reads; the row chosen deleted;
* **the history points**: one, a line of them, and one deleted;
* **the natural frequencies**: the operation's, as a table;
* **the canvas**: the boundaries and the loads of a dynamic stage drawn
  only in it, the history points in every stage;
* **the interpretation**: its Dynamic menu disabled with why without a
  dynamic stage; with one, the velocity and the largest acceleration
  drawn with their legend, the history plotted is the operation's, the
  spectrum too, the stages solved say their steps and their error (rule
  12), and the table of the histories is written.

Mutations (v0.0.127, by a script, each makes a test fail): (1) the settings
dialog gives every value and not only what changed; (2) the coefficients
enabled with the frequencies; (3) the stages dialog applies its changes in
the order of the rows; (4) a load at a vertex given on the stretch; (5) the
boundaries of a dynamic stage drawn in a static one; (6) the history of the
first point whatever the one chosen.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

import test_dynamic_model_v0126 as tm  # noqa: E402
import test_dynamic_results_v0126 as tr_  # noqa: E402
from _settings import recent_kept  # noqa: E402
from ogr_ui import i18n as ui_i18n  # noqa: E402

from ogr_fem2d.engine.reference.dynamics import rayleigh  # noqa: E402
from ogr_fem2d.gui import inventory, menus  # noqa: E402
from ogr_fem2d.gui.canvas import marks  # noqa: E402
from ogr_fem2d.gui.dialogs import dynamic as dd  # noqa: E402
from ogr_fem2d.gui.interpret import dynamic as idyn  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import edit, ogr_file, stages, translate  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.results import calculate as calc  # noqa: E402

APP = QApplication.instance() or QApplication([])
ENTRIES = ("dynamic_settings", "dynamic_stages", "time_functions", "dynamic_loads",
           "dynamic_boundaries", "history_points", "natural_frequencies")


class _Open:
    def __init__(self, m: md.Model, calculated: bool = False):
        self.m, self.calculated = m, calculated

    def __enter__(self):
        self._recent = recent_kept()
        self._recent.__enter__()
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "modelo.ogrfem2d"
        ogr_file.write(self.m, self.path)
        if self.calculated:
            calc.calculate(self.m, self.path)
        self.w = MainWindow()
        self.w.open_path(str(self.path))
        return self

    def __exit__(self, *exc):
        self.w.confirm_discard = lambda: True
        for x in getattr(self.w.interpret_window, "query_windows", []):
            x.close()
        self.w.close()
        self.dir.cleanup()
        self._recent.__exit__(*exc)

    @property
    def model(self) -> md.Model:
        return self.w.session.model

    def steps(self) -> list:
        return self.w.session.history()[0]


def _static() -> md.Model:
    """The column with its weight in one static stage and a second one, not
    yet dynamic."""
    m = tm.column(stages_=("peso", "a"), time_step=2e-3)
    return translate.mesh(stages.set_stage_dynamic(m, "a", False, None))


class TestTheMenu:
    def test_the_entries_and_their_operations(self):
        order = list(menus.ORDER)
        assert order.index("Dynamic") == order.index("Groundwater") + 1
        # Thermal between them since spec 029 (D22)
        assert order.index("Statistics") == order.index("Dynamic") + 2
        assert tuple(k for k in menus.MENUS["Dynamic"] if k != "-") == ENTRIES
        from ogr_fem2d import api
        for key in ENTRIES:
            assert inventory.MAPPED[key] in set(api.OPERATIONS), key

    def test_disabled_without_a_model_and_in_spanish(self):
        w = MainWindow()
        try:
            for key in ENTRIES:
                act = w.actions_by_key[key]
                assert not act.isEnabled() and act.statusTip(), key
            ui_i18n.set_language("es")
            try:
                w2 = MainWindow()
                try:
                    texts = [a.text() for a in w2.menuBar().actions()]
                    assert "Dinámico" in texts
                    assert w2.actions_by_key["dynamic_settings"].text() == "Ajustes dinámicos..."
                finally:
                    w2.close()
            finally:
                ui_i18n.set_language("en")
        finally:
            w.close()

    def test_enabled_with_a_model_and_each_opens_its_dialog(self):
        with _Open(_static()) as o:
            for key in ENTRIES:
                assert o.w.actions_by_key[key].isEnabled(), key
                dialog = o.w.dynamic_dialog(key)
                assert dialog.windowTitle(), key
                dialog.close()


class TestTheSettings:
    def test_nothing_touched_nothing_done(self):
        m = edit.set_dynamics(_static(), alpha=0.123456789)        # more than the box shows
        with _Open(m) as o:
            before = len(o.steps())
            dlg = o.w.dynamic_dialog("dynamic_settings")
            assert dlg.changes() == {}
            dlg._accept()
            assert len(o.steps()) == before

    def test_one_operation_of_what_changed(self):
        with _Open(_static()) as o:
            before = len(o.steps())
            dlg = o.w.dynamic_dialog("dynamic_settings")
            assert dlg.step.value() == 2e-3
            dlg.step.setValue(1e-3)
            dlg.gamma.setValue(0.6)
            dlg.beta.setValue(0.3025)
            assert dlg.changes() == {"time_step": 1e-3, "gamma": 0.6, "beta": 0.3025}
            dlg._accept()
            assert len(o.steps()) == before + 1
            d = o.model.dynamics
            assert (d.time_step, d.gamma, d.beta) == (1e-3, 0.6, 0.3025)

    def test_the_damping_where_it_is_read(self):
        with _Open(_static()) as o:
            dlg = o.w.dynamic_dialog("dynamic_settings")
            assert dlg.alpha.isEnabled() and not dlg.f1.isEnabled()
            assert dlg.f1.toolTip()
            dlg.by_frequencies.setChecked(True)
            assert not dlg.alpha.isEnabled() and not dlg.beta_k.isEnabled()
            assert dlg.alpha.toolTip() and dlg.f1.isEnabled() and dlg.ratio.isEnabled()
            dlg.f1.setValue(2.0)
            dlg.f2.setValue(8.0)
            dlg.ratio.setValue(4.0)
            a, b = rayleigh(2.0, 8.0, 0.04)
            from ogr_fem2d.gui import units
            assert units.number(a) in dlg.rayleigh_note.text()
            assert units.number(b) in dlg.rayleigh_note.text()
            dlg._accept()
            d = o.model.dynamics
            assert (d.damping, d.f1, d.f2) == (md.DAMPING_FREQUENCIES, 2.0, 8.0)
            assert abs(d.ratio - 0.04) < 1e-12

    def test_the_stages_written_as_they_will_be(self):
        m = stages.set_stage_dynamic(_static(), "a", True, 0.1)
        with _Open(m) as o:
            dlg = o.w.dynamic_dialog("dynamic_settings")
            assert "50 steps" in dlg.stages_note.text()
            dlg.step.setValue(3e-3)                  # 0.1 / 3e-3 = 33.3: 34 alike
            assert "34 steps" in dlg.stages_note.text()

    def test_the_defaults_but_the_step(self):
        m = edit.set_dynamics(_static(), gamma=0.6, beta=0.3025, lumped=True, gravity=10.0)
        with _Open(m) as o:
            dlg = o.w.dynamic_dialog("dynamic_settings")
            dlg.restore()
            d = md.Dynamics()
            assert (dlg.gamma.value(), dlg.beta.value(), dlg.lumped.isChecked(),
                    dlg.gravity.value()) == (d.gamma, d.beta, d.lumped, d.gravity)
            assert dlg.step.value() == 2e-3
            assert "time_step" not in dlg.changes()

    def test_a_refusal_said_and_the_dialog_open(self):
        with _Open(_static()) as o:
            before = len(o.steps())
            dlg = o.w.dynamic_dialog("dynamic_settings")
            dlg.gamma.setValue(0.4)                  # below 1/2: unstable
            dlg._accept()
            assert dlg.error.text() and dlg.result() == 0
            assert len(o.steps()) == before


class TestTheStages:
    """The table of the stages (spec 040, D18), from Dynamic > Dynamic Stages."""

    def _tick(self, d, row, on):
        d.table.item(row, d.DYNAMIC).setCheckState(
            Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)

    def test_dynamic_and_back(self):
        with _Open(_static()) as o:
            d = o.w.dynamic_dialog("dynamic_stages")
            self._tick(d, 1, True)
            d.table.item(1, d.TIME).setText("0.2")
            before = len(o.steps())
            d._accept()
            s = o.model.stages[1]
            assert d.result() == 1 and s.dynamic and s.time == 0.2, d.error.text()
            assert len(o.steps()) == before + 1
            d = o.w.dynamic_dialog("dynamic_stages")
            assert d.changes() == {}
            d._accept()
            assert len(o.steps()) == before + 1              # nothing more
            d = o.w.dynamic_dialog("dynamic_stages")
            self._tick(d, 1, False)
            assert d.table.item(1, d.TIME).text() == ""      # a static stage has no time
            self._tick(d, 1, True)
            assert d.table.item(1, d.TIME).text() == "0.2"
            self._tick(d, 1, False)
            d._accept()
            assert not o.model.stages[1].dynamic and o.model.stages[1].time is None

    def test_together_never_refused_by_their_order(self):
        """Both static and then both dynamic, and back; the times longer and shorter:
        one by one, a static stage after a dynamic one, or two times that do not
        increase, would be refused; the table is given whole."""
        with _Open(_static()) as o:
            for times in ((0.1, 0.2), (0.3, 0.4), (0.01, 0.02)):
                d = o.w.dynamic_dialog("dynamic_stages")
                for k, t in enumerate(times):
                    self._tick(d, k, True)
                    d.table.item(k, d.TIME).setText(str(t))
                d._accept()
                assert d.result() == 1, d.error.text()
                assert [(s.dynamic, s.time) for s in o.model.stages] == [(True, t) for t in times]
            d = o.w.dynamic_dialog("dynamic_stages")
            for k in range(2):
                self._tick(d, k, False)
            d._accept()
            assert not any(s.dynamic for s in o.model.stages)

    def test_a_refusal_said(self):
        m = stages.set_stage_dynamic(_static(), "a", True, 0.2)
        with _Open(m) as o:
            d = o.w.dynamic_dialog("dynamic_stages")
            was = o.model.stages
            d.table.item(1, d.TIME).setText("0")             # a stage of no time
            d._accept()
            assert d.result() == 0 and d.error.text()
            assert o.model.stages == was and d.table.item(1, d.TIME).text() == "0"


class TestTheFunctions:
    def test_new_changed_and_deleted(self):
        with _Open(_static()) as o:
            dlg = o.w.dynamic_dialog("time_functions")
            assert dlg.list.count() == 0
            # v0.0.208 (spec 040, I-87): a new one is empty, and is the model's on Apply
            assert dlg.new() is None and dlg.list.count() == 0
            assert dlg.points.toPlainText() == ""
            dlg.name.setText("seno")
            dlg.kind.setCurrentIndex(dlg.kind.findData(md.FUNCTION_HARMONIC))
            assert dlg.points.isEnabled() is False and dlg.frequency.isEnabled()
            dlg.frequency.setValue(4.0)
            dlg.amplitude.setValue(0.5)
            dlg.cycles.setValue(2.0)
            assert dlg.apply() is None
            f = o.model.dynamics.functions[0]
            assert (f.name, f.kind, f.frequency, f.amplitude, f.cycles) == (
                "seno", md.FUNCTION_HARMONIC, 4.0, 0.5, 2.0)
            chart = dlg.plot()
            assert chart is not None
            chart.close()
            dlg.kind.setCurrentIndex(dlg.kind.findData(md.FUNCTION_TABLE))
            dlg.points.setPlainText("0 0\n0.1, 1\n0.2 0")
            assert dlg.apply() is None
            assert o.model.dynamics.functions[0].points == ((0.0, 0.0), (0.1, 1.0), (0.2, 0.0))
            dlg.points.setPlainText("0 0\n0.1 x")
            assert dlg.apply() and dlg.notes.text()
            assert dlg.delete() is None and not o.model.dynamics.functions

    def test_a_record(self):
        with _Open(_static()) as o:
            path = Path(o.dir.name) / "registro.txt"
            path.write_text("0.0 0.0\n0.01 0.1\n0.02 -0.2\n0.03 0.0\n", encoding="utf-8")
            dlg = o.w.dynamic_dialog("time_functions")
            assert dlg.import_record(str(path), "acceleration", "g") is None
            f = o.model.dynamics.functions[0]
            assert len(f.points) == 4 and abs(f.points[2][1] + 0.2 * 9.80665) < 1e-9
            assert dlg.list.currentRow() == 0
            assert dlg.import_record(str(Path(o.dir.name) / "no.txt")) and dlg.notes.text()


def _with_function(m: md.Model) -> md.Model:
    return edit.set_time_function(m, "f1", kind=md.FUNCTION_HARMONIC, frequency=5.0)


class TestTheLoadsAndTheBoundaries:
    def test_a_load_on_a_stretch_and_at_a_vertex(self):
        m = _with_function(stages.set_stage_dynamic(_static(), "a", True, 0.1))
        with _Open(m) as o:
            dlg = o.w.dynamic_dialog("dynamic_loads")
            dlg.kind.setCurrentIndex(dlg.kind.findData(md.DYN_ACCELERATION))
            dlg.start.setCurrentIndex(0)
            dlg.end.setCurrentIndex(1)
            dlg.use_x.setChecked(True)
            dlg.x.setValue(1.0)
            assert not dlg.normal.isEnabled()
            assert dlg.add() is None
            x = o.model.dynamics.loads[0]
            assert (x.kind, x.function, x.x, x.y, x.vertex) == (md.DYN_ACCELERATION, "f1", 1.0,
                                                                 None, None)
            assert x.span.start == (0.0, 0.0) and x.span.end == (2.0, 0.0)
            assert dlg.table.rowCount() == 1
            dlg.kind.setCurrentIndex(dlg.kind.findData(md.DYN_FORCE))
            assert dlg.at_vertex.isChecked()
            dlg.start.setCurrentIndex(2)
            dlg.use_y.setChecked(True)
            dlg.y.setValue(-3.0)
            assert dlg.add() is None
            x = o.model.dynamics.loads[1]
            assert x.vertex == (2.0, 10.0) and x.span is None and x.y == -3.0
            dlg.table.selectRow(0)
            assert dlg.delete() is None
            assert [x.kind for x in o.model.dynamics.loads] == [md.DYN_FORCE]

    def test_a_refusal_said(self):
        with _Open(stages.set_stage_dynamic(_static(), "a", True, 0.1)) as o:
            dlg = o.w.dynamic_dialog("dynamic_loads")              # no function yet
            dlg.kind.setCurrentIndex(dlg.kind.findData(md.DYN_ACCELERATION))
            dlg.use_x.setChecked(True)
            assert dlg.add() and dlg.error.text()
            assert not o.model.dynamics.loads

    def test_the_boundaries(self):
        with _Open(stages.set_stage_dynamic(_static(), "a", True, 0.1)) as o:
            dlg = o.w.dynamic_dialog("dynamic_boundaries")
            dlg.kind.setCurrentIndex(dlg.kind.findData(md.DYN_ABSORBING))
            assert not dlg.cl.isEnabled() and not dlg.kx.isEnabled()
            dlg.own_medium.setChecked(True)
            assert dlg.cl.isEnabled()
            dlg.cl.setValue(600.0)
            dlg.ct.setValue(300.0)
            dlg.weight.setValue(19.0)
            dlg.start.setCurrentIndex(0)
            dlg.end.setCurrentIndex(1)
            assert dlg.add() is None
            b = o.model.dynamics.boundaries[0]
            assert (b.kind, b.medium_cl, b.medium_ct, b.medium_weight) == (
                md.DYN_ABSORBING, 600.0, 300.0, 19.0)
            dlg.kind.setCurrentIndex(dlg.kind.findData(md.DYN_NODE))
            assert dlg.at_vertex.isChecked() and dlg.kx.isEnabled()
            dlg.start.setCurrentIndex(3)
            dlg.kx.setValue(1000.0)
            dlg.mass.setValue(2.0)
            assert dlg.add() is None
            b = o.model.dynamics.boundaries[1]
            assert (b.kind, b.vertex, b.kx, b.mass) == (md.DYN_NODE, (0.0, 10.0), 1000.0, 2.0)
            dlg.table.selectRow(1)
            assert dlg.delete() is None and len(o.model.dynamics.boundaries) == 1


class TestTheHistoryPoints:
    def test_one_a_line_and_one_deleted(self):
        with _Open(_static()) as o:
            dlg = o.w.dynamic_dialog("history_points")
            dlg.x0.setValue(1.0)
            dlg.y0.setValue(10.0)
            dlg.name.setText("cima")
            assert dlg.add() is None
            dlg.y0.setValue(0.0)
            dlg.x1.setValue(1.0)
            dlg.y1.setValue(8.0)
            dlg.n.setValue(3)
            dlg.name.setText("eje")
            assert dlg.add() is None
            pts = o.model.dynamics.points
            assert [p.point for p in pts] == [(1.0, 10.0), (1.0, 0.0), (1.0, 4.0), (1.0, 8.0)]
            assert dlg.table.rowCount() == 4
            dlg.table.selectRow(0)
            assert dlg.delete() is None and len(o.model.dynamics.points) == 3


class TestTheNaturalFrequencies:
    def test_the_operations_as_a_table(self):
        with _Open(stages.set_stage_dynamic(_static(), "a", True, 0.1)) as o:
            dlg = o.w.dynamic_dialog("natural_frequencies")
            dlg.n.setValue(3)
            assert dlg.calculate() is None
            got = o.w.session.call("natural_frequencies", stage="a", n=3)
            from ogr_fem2d.gui import units
            assert dlg.table.rowCount() == 3
            for r, x in enumerate(got["modes"]):
                assert dlg.table.item(r, 0).text() == units.number(x["frequency"])


class TestTheCanvas:
    def test_in_the_dynamic_stage_only_and_the_points_always(self):
        m = tr_.shaken()                 # a static stage and two dynamic, two points
        m = edit.add_dynamic_boundary(m, md.DYN_ABSORBING, span=tm.BASE,
                                      active=(False, True, True))
        static = marks.dynamic_marks(m, 0)
        assert [x.what for x in static] == ["point", "point"]
        dynamic = marks.dynamic_marks(m, 1)
        assert sorted(x.what for x in dynamic) == ["boundary", "load", "point", "point"]
        load = next(x for x in dynamic if x.what == "load")
        assert load.line == ((0.0, 0.0), (2.0, 0.0)) and "[f]" in load.text
        with _Open(m) as o:
            view = o.w.view
            view.stage = 1
            view._draw()
            kinds = sorted(i.data(0)[0] for i, _l in view.dynamic_items)
            assert kinds == ["dynamic_boundary", "dynamic_load", "dynamic_point",
                             "dynamic_point"]
            view.stage = 0
            view._draw()
            assert sorted(i.data(0)[0] for i, _l in view.dynamic_items) == ["dynamic_point"] * 2


class TestTheInterpretation:
    def test_without_a_dynamic_stage(self):
        with _Open(_static(), calculated=True) as o:
            iw = o.w.interpret_window
            assert iw.open() is None
            for key in ("dynamic_histories", "dynamic_solved", "export_histories"):
                act = iw.actions_by_key[key]
                assert not act.isEnabled() and act.statusTip(), key
            assert iw.act_dynamic_histories() is None

    def test_the_histories_the_spectrum_and_the_table(self):
        with _Open(tr_.shaken(), calculated=True) as o:
            iw = o.w.interpret_window
            assert iw.open() is None
            for key in ("dynamic_histories", "dynamic_solved", "export_histories"):
                assert iw.actions_by_key[key].isEnabled(), key
            # the velocity of the last stage drawn, with its legend
            box = iw.quantity_box
            assert box.findData("v_x") >= 0 and box.findData("max_a_x") >= 0
            iw.set_quantity("v_x")
            assert "Positive along +x and +y" in iw.legend_lines()
            iw.set_quantity("max_a_x")
            assert "The largest of the stage, without sign" in iw.legend_lines()
            got = o.w.session.call("history_get", index=1, channel="ax", allow_invalid=True)
            series = idyn.history_series(iw, 1, "ax")
            assert series[0][1] == got["times"] and series[0][2] == got["values"]
            assert "eje 2" in series[0][0]
            dlg = iw.act_dynamic_histories()
            dlg.point.setCurrentIndex(1)
            dlg.channel.setCurrentIndex(dlg.channel.findData("ax"))
            chart = dlg.plot_history()
            assert chart is not None
            spectrum = o.w.session.call("response_spectrum", index=1, channel="ax", ratio=0.05,
                                        allow_invalid=True)
            s = idyn.spectrum_series(iw, 1, "ax", 0.05)
            assert s[0][2] == spectrum["acceleration"] and s[1][2] == spectrum["pseudo_acceleration"]
            dlg.channel.setCurrentIndex(dlg.channel.findData("uy"))
            assert not dlg.ratio.isEnabled() and isinstance(dlg.plot_spectrum(), str)
            box = iw.act_dynamic_solved()
            text = box.toPlainText()
            assert "50" in text and "100" in text and "a" in text
            path = Path(o.dir.name) / "historias.csv"
            assert idyn.export_histories(iw, str(path)) is None
            assert path.read_text(encoding="utf-8").count("\n") > 150

    def test_the_solved_text(self):
        info = {"stages": [{"id": "1", "name": "", "dynamic": None},
                           {"id": "2", "name": "sismo", "dynamic": {
                               "start": 0.0, "time": 0.5, "steps": 250, "smallest_step": 2e-3,
                               "largest_step": 2e-3, "error": 1.5e-4,
                               "notes": {"mass": 40.0, "columns": 2, "elastic_columns": True,
                                         "released": 3}}}]}
        html = idyn.solved_html(info)
        assert "sismo" in html and "250" in html and "2 columns of free field" in html
        assert "3 supports let go" in html and "(elastic" in html
        assert "no dynamic stage" in idyn.solved_html({"stages": info["stages"][:1]})

