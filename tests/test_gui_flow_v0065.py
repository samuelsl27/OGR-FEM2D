# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.65 (spec 017, part C: T10 to T12; D3, D5, D8 to D10, D13) — the flow in
the window: the Groundwater menu, its dialogs, the conditions and the
discharge sections on the canvas, Compute Flow Only and the interpretation
of the flow.

Invariants protected:

* **the Groundwater menu** has the entries of the flow, each mapped to its
  operation (D13), in Spanish too (rules 2 and 3); those that need a
  condition or a mesh are disabled until there is one, and say how;
* **Hydraulic Property (Flow)** shows the property of the material chosen,
  only the parameters of its function, and gives ONE
  ``hydraulic_property_set``; a box that does not hold a number is said;
* **Add Flow Condition** places a condition of its kind and value on the
  segment or the vertex clicked, by ``flow_condition_set``, with the box of
  the seepage face (unmarked by default); a flow at a node goes on a vertex,
  an infiltration on a segment (said); a segment that continues the stretch
  just placed widens it; **Delete Flow Condition** takes the one clicked;
* **Flow Conditions** changes the value and whether one acts from the stage
  shown on, by ``flow_condition_stage``; **Flow Settings**, by
  ``flow_settings``, the core's switches back with ``core_switches``;
* **a discharge section drawn** reaches the model by its operation, and is
  drawn; **Discharge Sections** deletes one;
* **Compute Flow Only** says what ``flow_run`` gave;
* **the canvas** draws the conditions acting in the stage, with their kind
  and value, and the sections;
* **the interpretation** offers the quantities of the flow for a model that
  has it, draws one, says its value under the cursor, and draws the flow
  lines, the free surface and the seepage face.
"""
from __future__ import annotations

import os
import tempfile
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from ogr_ui import i18n as ui_i18n  # noqa: E402

import _flow  # noqa: E402
from _settings import recent_kept  # noqa: E402
from ogr_fem2d.gui import inventory, menus  # noqa: E402
from ogr_fem2d.gui.dialogs import flow as fd  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import ogr_file, translate  # noqa: E402
from ogr_fem2d.results import calculate as calc  # noqa: E402

APP = QApplication.instance() or QApplication([])
KEYS = ("hydraulic_property", "flow_condition", "flow_conditions", "delete_flow_condition",
        "flow_settings", "stage_times", "discharge_add", "discharge_sections", "flow_run")


class _Open:
    def __init__(self, m=None, calculated=False):
        self.m = m or translate.mesh(_flow.rectangle(npe=6))
        self.calculated = calculated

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
        if self.w.interpret_window is not None:
            self.w.interpret_window.close()
        self.w.confirm_discard = lambda: True
        self.w.close()
        self.dir.cleanup()
        self._recent.__exit__(*exc)

    @property
    def model(self) -> md.Model:
        return self.w.session.model

    def status(self) -> str:
        return self.w.statusBar().currentMessage()


class TestTheMenu:
    def test_its_entries_and_their_operations(self):
        # the drainage of spec 019 (D16) follows the flow's
        got = [k for k in menus.MENUS["Groundwater"] if k not in ("-", "drainage")]
        assert got[-len(KEYS):] == list(KEYS)
        assert {inventory.MAPPED[k] for k in KEYS} == {
            "hydraulic_property_set", "flow_condition_set", "flow_condition_stage",
            "flow_condition_delete", "flow_settings", "stage_time", "discharge_section_set",
            "discharge_section_delete", "flow_run"}                    # stage_time: spec 018
        bare = replace(_flow.rectangle(npe=6), flow_conditions=())
        with _Open(bare) as o:
            acts = o.w.actions_by_key
            for key in ("flow_conditions", "delete_flow_condition"):
                assert not acts[key].isEnabled() and "no flow conditions" in acts[key].statusTip()
            assert not acts["flow_run"].isEnabled() and "mesh" in acts["flow_run"].statusTip()

    def test_in_spanish(self):
        try:
            ui_i18n.set_language("es")
            w = MainWindow()
            w.act_new()
            assert w.actions_by_key["flow_condition"].text() == "Añadir condición del flujo..."
            assert all(w.actions_by_key[k] in w._menus["Groundwater"].actions() for k in KEYS)
            assert len({w.actions_by_key[k].text() for k in KEYS}) == len(KEYS)
        finally:
            ui_i18n.set_language("en")
            w.confirm_discard = lambda: True
            w.close()


class TestTheDialogs:
    def test_the_hydraulic_property(self):
        with _Open() as o:
            d = o.w.hydraulic_property_dialog("soil")
            assert d.ks.text() == "1e-05" and d.function.currentData() == "constant"
            d.function.setCurrentIndex(d.function.findData("gardner"))
            assert not d.form.isRowVisible(d.params["vg_alpha"])
            assert d.form.isRowVisible(d.params["gardner_a"])
            d.params["gardner_a"].setText("2.0")
            d.params["gardner_n"].setText("3")
            d.ks.setText("abc")
            d._accept()
            assert "number" in d.error.text()
            d.ks.setText("2e-6")
            d._accept()
            h = o.model.material("soil").hydraulic
            assert (h.ks, h.model, h.gardner_a, h.gardner_n) == (2e-6, "gardner", 2.0, 3.0)
            assert o.w.session.history()[0] == ["Hydraulic property of a material"]

    def test_the_settings(self):
        with _Open() as o:
            d = o.w.flow_settings_dialog()
            d.tolerance.setText("1e-6")
            d.core_switches.setChecked(False)
            d.switches.box.setValue(40)
            d._accept()
            assert (o.model.flow.tolerance, o.model.flow.max_switches) == (1e-6, 40)
            d = o.w.flow_settings_dialog()
            d.core_switches.setChecked(True)
            d._accept()
            assert o.model.flow.max_switches is None

    def test_place_change_and_delete_a_condition(self):
        bare = replace(_flow.rectangle(npe=6), flow_conditions=())
        with _Open(translate.mesh(bare)) as o:
            o.w.tools.start_place({"op": "flow_condition_set", "kind": md.TOTAL_HEAD,
                                   "value": 7.0, "seepage_face": False})
            o.w.tools.clicked(0.0, 1.0, Qt.MouseButton.LeftButton)
            (c,) = o.model.flow_conditions
            assert (c.kind, c.values, c.span.boundary) == (md.TOTAL_HEAD, (7.0,), "ext")
            o.w.tools.start_place({"op": "flow_condition_set", "kind": md.NODAL_FLOW,
                                   "value": 1e-6, "seepage_face": True})
            o.w.tools.clicked(5.0, 4.0, Qt.MouseButton.LeftButton)
            assert o.model.flow_conditions[1].vertex == (5.0, 4.0)
            assert o.model.flow_conditions[1].seepage_face
            o.w.tools.clicked(2.0, 4.0, Qt.MouseButton.LeftButton)
            assert "vertex" in o.status() and len(o.model.flow_conditions) == 2
            d = o.w.flow_conditions_dialog()
            d.table.item(0, 2).setText("6.5")
            d._accept()
            assert o.model.flow_conditions[0].values == (6.5,)
            o.w.tools.start_place({"op": "flow_condition_delete"})
            o.w.tools.clicked(5.0, 4.0, Qt.MouseButton.LeftButton)
            assert len(o.model.flow_conditions) == 1
            items = [it for it, _label in o.w.view.flow_items]
            assert items[0].data(0) == ("flow_condition", 0, md.TOTAL_HEAD)

    def test_the_condition_dialog(self):
        with _Open() as o:
            d = o.w.flow_condition_dialog()
            d.kind.setCurrentIndex(d.kind.findData(md.UNKNOWN))
            assert not d.value.isEnabled() and not d.face.isEnabled()
            d.kind.setCurrentIndex(d.kind.findData(md.INFILTRATION))
            assert d.face.isEnabled() and not d.face.isChecked()
            d.value.setText("2e-7")
            assert d.params() == {"kind": md.INFILTRATION, "seepage_face": False, "value": 2e-7}

    def test_a_section_drawn_and_deleted(self):
        with _Open() as o:
            o.w.actions_by_key["discharge_add"].trigger()
            for p in ((5.0, 4.0), (5.0, 0.0)):
                o.w.tools.typed_point(*p)
            o.w.tools.key(Qt.Key.Key_Return)
            (s,) = o.model.discharge_sections
            assert s.vertices == ((5.0, 4.0), (5.0, 0.0))
            assert any(it.data(0) == ("discharge_section", 0) for it, _l in o.w.view.flow_items)
            d = o.w.discharge_sections_dialog()
            d.table.selectRow(0)
            d._delete()
            assert o.model.discharge_sections == ()

    def test_compute_flow_only(self):
        with _Open() as o:
            got = o.w.do("flow_run")
            text = fd.flow_run_text(got)
            assert "converged in 1 passes" in text and "imbalance" in text


class TestTheInterpretation:
    def test_the_quantities_the_value_and_the_lines(self):
        m = translate.mesh(_flow.rectangle(npe=6))
        with _Open(m, calculated=True) as o:
            o.w.act_interpret()
            win = o.w.interpret_window
            ids = [win.quantity_box.itemData(k) for k in range(win.quantity_box.count())]
            assert "total_head" in ids and "discharge" in ids
            win.set_quantity("total_head")
            assert win.redraw() is None
            assert win.field["range"] == [5.0, 8.0]
            assert "Total head = 7.25" in win.value_at(2.5, 1.0)
            assert win.act_show_flow(True) is None
            assert len(win.view.flow_lines) > 3
            win.set_quantity("discharge_x")
            assert win.redraw() is None and win.field["unit"] == "flux"

    def test_without_flow_no_quantity_of_the_flow(self):
        m = translate.mesh(_flow.rectangle(npe=6))
        dry = replace(m, materials=(replace(m.materials[0], pore_pressure=md.PORE_NONE),))
        with _Open(dry, calculated=True) as o:
            o.w.act_interpret()
            win = o.w.interpret_window
            ids = [win.quantity_box.itemData(k) for k in range(win.quantity_box.count())]
            assert "total_head" not in ids
