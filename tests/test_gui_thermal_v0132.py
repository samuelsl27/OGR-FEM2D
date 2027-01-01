# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.132 (spec 029, part C, T8 and T9; D22; the guide, §2, §4, §6, §8, §10,
§11) — the heat in the window: the Thermal menu and its dialogs, the marks
on the canvas, and the heat in the interpretation.

Invariants protected:

* **the menu**: Thermal between Dynamic and Statistics (D22), each entry
  reaching its operation (rule 3; inventory), disabled without a model with
  why, in Spanish too (rule 2);
* **the settings dialog shows the model and gives ONE ``thermal_settings``
  of what changed**: nothing touched, nothing; the transient's boxes
  enabled only with a transient; a refusal said in the dialog, which stays
  open;
* **the properties**: ONE ``thermal_property_set`` with the table read;
  "no thermal property" clears it;
* **a condition** placed on a segment or at a vertex, refused where its kind
  does not go; changed in a stage from it on and deleted by the conditions
  dialog;
* **a heat transfer section** drawn and deleted;
* **the canvas**: the conditions acting in the stage and the sections;
* **the interpretation**: the thermal quantities in the list only with a
  thermal analysis, drawn with their unit and where they come from; the
  Heat menu disabled with why without it, and its text with the balance.

Mutations (v0.0.132, by hand, each makes a test fail): (1) the settings
dialog gives every value and not only what changed; (2) the condition
dialog without its function; (3) the conditions dialog writes the value in
every stage with "this stage only"; (4) the sections drawn as discharge
sections.
"""
from __future__ import annotations

import os
import tempfile
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

import test_thermal_model_v0131 as tm  # noqa: E402
from _settings import recent_kept  # noqa: E402
from ogr_ui import i18n as ui_i18n  # noqa: E402

from ogr_fem2d.gui import inventory, menus  # noqa: E402
from ogr_fem2d.gui.canvas import controller as tc  # noqa: E402
from ogr_fem2d.gui.dialogs import thermal as dt  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import edit, ogr_file  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.results import calculate as calc  # noqa: E402

APP = QApplication.instance() or QApplication([])
ENTRIES = ("thermal_settings", "thermal_property", "temperature_grids", "thermal_condition",
           "thermal_conditions", "delete_thermal_condition", "climates", "thermal_functions",
           "thermal_points", "heat_section_add", "heat_sections", "thermal_run")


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
        self.w.close()
        self.dir.cleanup()
        self._recent.__exit__(*exc)

    @property
    def model(self) -> md.Model:
        return self.w.session.model

    def steps(self) -> list:
        return self.w.session.history()[0]


class TestTheMenu:
    def test_the_entries_and_their_operations(self):
        order = list(menus.ORDER)
        assert order.index("Thermal") == order.index("Dynamic") + 1
        assert order.index("Statistics") == order.index("Thermal") + 1
        assert tuple(k for k in menus.MENUS["Thermal"] if k != "-") == ENTRIES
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
                    assert "Térmico" in texts
                    assert w2.actions_by_key["thermal_settings"].text() == "Ajustes térmicos..."
                finally:
                    w2.close()
            finally:
                ui_i18n.set_language("en")
        finally:
            w.close()

    def test_enabled_with_what_they_need(self):
        with _Open(tm.plate()) as o:
            for key in ENTRIES:
                assert o.w.actions_by_key[key].isEnabled() == (key != "heat_sections"), key
            o.w.session.call("thermal_settings", enabled=False)
            o.w.refresh()
            act = o.w.actions_by_key["thermal_run"]
            assert not act.isEnabled() and "Thermal Settings" in act.statusTip()


class TestTheSettings:
    def test_nothing_touched_nothing_done(self):
        with _Open(tm.plate()) as o:
            dlg = o.w.thermal_settings_dialog()
            assert dlg.changes() == {}
            assert not dlg.theta.isEnabled() and not dlg.t0.isEnabled()

    def test_one_operation_of_what_changed(self):
        with _Open(tm.plate()) as o:
            before = len(o.steps())
            dlg = o.w.thermal_settings_dialog()
            dlg.transient.setChecked(True)
            assert dlg.theta.isEnabled() and dlg.t0.isEnabled()
            dlg.t0.setText("15")
            dlg.steps.setText("25")
            assert dlg.changes() == {"transient": True, "initial_temperature": 15.0,
                                     "steps": 25}
            dlg._accept()
            assert len(o.steps()) == before + 1
            s = o.model.thermal
            assert (s.transient, s.initial_temperature, s.steps) == (True, 15.0, 25)

    def test_a_refusal_said_and_the_dialog_open(self):
        with _Open(tm.plate()) as o:
            dlg = o.w.thermal_settings_dialog()
            dlg.transient.setChecked(True)
            dlg.theta.setText("0.2")
            dlg._accept()
            assert "theta" in dlg.error.text() and dlg.result() == 0


class TestTheProperties:
    def test_the_table_and_clear(self):
        with _Open(tm.plate()) as o:
            dlg = o.w.thermal_property_dialog("m")
            assert dlg.conductivity.text() == "10"
            dlg.table.setPlainText("0, 9\n100; 11")
            dlg.capacity.setText("2e6")
            dlg._accept()
            p = o.model.materials[0].thermal
            assert p.table == ((0.0, 9.0), (100.0, 11.0)) and p.capacity == 2e6
            dlg = o.w.thermal_property_dialog("m")
            dlg.clear.setChecked(True)
            dlg._accept()
            assert o.model.materials[0].thermal is None


class TestTheConditions:
    def test_placed_refused_changed_and_deleted(self):
        with _Open(tm.plate()) as o:
            m = edit.set_time_function(o.model, "f", kind=md.FUNCTION_TABLE,
                                       points=((0, 1), (1, 2)))
            o.w.session.call("time_function_set", function="f", kind="table",
                             points=[[0, 1], [1, 2]])
            dlg = o.w.thermal_condition_dialog()
            dlg.kind.setCurrentIndex(dlg.kind.findData(md.THERMAL_CONVECTION))
            assert dlg.h.isEnabled()
            dlg.value.setText("-5")
            dlg.h.setText("20")
            dlg.function.setCurrentIndex(dlg.function.findData("f"))
            params = dlg.params()
            assert params == {"kind": md.THERMAL_CONVECTION, "value": -5.0, "h": 20.0,
                              "function": "f"}
            n = len(o.model.thermal_conditions)
            action = {"op": "thermal_condition_set", **params}
            o.w.place(action, (0.0, 0.0), None, None, None)               # at a vertex: no
            assert len(o.model.thermal_conditions) == n
            o.w.place(action, None, "e", (0.0, 0.0), (1.0, 0.0))
            c = o.model.thermal_conditions[n]
            assert (c.kind, c.values, c.h, c.function) == (md.THERMAL_CONVECTION, (-5.0,), 20.0,
                                                           "f")
            dlg = o.w.thermal_conditions_dialog()
            dlg.table.item(n, 2).setText("-7")
            dlg.only.setChecked(True)
            dlg._accept()
            assert o.model.thermal_conditions[n].values == (-7.0,)
            dlg = o.w.thermal_conditions_dialog()
            dlg.table.setCurrentCell(n, 0)
            dlg._delete()
            dlg._accept()                       # v0.0.208: deleted on OK (spec 040, I-86)
            assert len(o.model.thermal_conditions) == n
            del m

    def test_in_a_stage_only(self):
        m = tm.plate()
        m = replace(m, stages=(md.Stage("1", "1"), md.Stage("2", "2"), md.Stage("3", "3")),
                    assignments=tuple(replace(a, excavated=(False,) * 3) for a in m.assignments),
                    thermal_conditions=tuple(replace(c, active=(True,) * 3,
                                                     values=(c.values[0],) * 3)
                                             for c in m.thermal_conditions))
        with _Open(m) as o:
            dlg = dt.ThermalConditionsDialog(o.model, 1, lambda op, kw: o.w._applying(op)(kw))
            dlg.table.item(0, 2).setText("600")
            dlg.only.setChecked(True)
            dlg._accept()
            assert o.model.thermal_conditions[0].values == (500.0, 600.0, 500.0)
            dlg = dt.ThermalConditionsDialog(o.model, 1, lambda op, kw: o.w._applying(op)(kw))
            dlg.table.item(0, 2).setText("700")
            dlg._accept()
            assert o.model.thermal_conditions[0].values == (500.0, 700.0, 700.0)


class TestTheSections:
    def test_drawn_and_deleted(self):
        with _Open(tm.plate()) as o:
            ctl = o.w.tools
            ctl.start(tc.DRAW, "heat_section")
            for p in ((0.5, 0.0), (0.5, 1.0)):
                ctl.point(p)
            ctl.finish()
            assert len(o.model.heat_sections) == 1 and not o.model.discharge_sections
            assert o.w.actions_by_key["heat_sections"].isEnabled()
            dlg = o.w.heat_sections_dialog()
            dlg.table.setCurrentCell(0, 0)
            dlg._delete()
            assert o.model.heat_sections == ()


class TestTheCanvas:
    def test_the_conditions_and_the_sections(self):
        m = edit.add_heat_section(tm.plate(), [(0.5, 0.0), (0.5, 1.0)], "s")
        with _Open(m) as o:
            view = o.w.view
            data = [i.data(0) for i in view.scene().items() if i.data(0) is not None]
            assert sum(1 for d in data if d[0] == "thermal_condition") == 6
            assert ("heat_section", 0) in data


class TestTheInterpretation:
    def test_the_quantities_and_the_heat_menu(self):
        with _Open(tm.plate(6, 8), calculated=True) as o:
            iw = o.w.interpret_window
            assert iw.open() is None
            box = iw.quantity_box
            for qid in ("temperature", "heat_flux_x", "heat_flux", "temperature_gradient"):
                assert box.findData(qid) >= 0, qid
            iw.set_quantity("temperature")
            lines = iw.legend_lines()
            assert iw.unit_text() == "°C"
            assert any("shape functions" in x for x in lines)
            assert iw.actions_by_key["heat_results"].isEnabled()
            text = dt.heat_text({"stages": [o.w.session.call("thermal_results",
                                                             allow_invalid=True)]})
            assert "temperature from 100 to 500 °C" in text and "adiabatic" in text

    def test_without_a_thermal_analysis(self):
        with _Open(edit.set_thermal(tm.plate(), enabled=False), calculated=True) as o:
            iw = o.w.interpret_window
            assert iw.open() is None
            assert iw.quantity_box.findData("temperature") < 0
            act = iw.actions_by_key["heat_results"]
            assert not act.isEnabled() and "thermal analysis" in act.statusTip()
