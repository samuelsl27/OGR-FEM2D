# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.76 (spec 019, part C: T9, T10; D16) — the coupling to the pore water in
the window.

Invariants protected:

* **the menu** (rule 3): Groundwater > Drainage and Pore Water does
  ``drainage_set``; in Spanish too;
* **Drainage and Pore Water**: shows the drainage, n and Kw of the material
  chosen; gives one ``drainage_set`` with what changed, a value taken back
  to none as ``clear``;
* **Stage Times**: its column Consolidation gives one
  ``stage_consolidation`` per stage whose flag changed, after the times;
* **Calculation Settings**: theta, shown and given by
  ``analysis_configure`` only when changed;
* **the interpretation**: the excess pore pressure is offered in a model
  coupled to its pore water, and not in one without the coupling.
"""
from __future__ import annotations

import os
from dataclasses import replace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from ogr_ui import i18n as ui_i18n  # noqa: E402

import _consolidation as cs  # noqa: E402
from ogr_fem2d.gui import inventory, menus  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from test_gui_flow_v0065 import _Open  # noqa: E402

APP = QApplication.instance() or QApplication([])


class TestTheMenu:
    def test_drainage(self):
        assert "drainage" in menus.MENUS["Groundwater"]
        assert inventory.MAPPED["drainage"] == "drainage_set"
        try:
            ui_i18n.set_language("es")
            w = MainWindow()
            w.act_new()
            assert w.actions_by_key["drainage"].text() == "Drenaje y agua de los poros..."
        finally:
            ui_i18n.set_language("en")
            w.confirm_discard = lambda: True
            w.close()


class TestTheDialogs:
    def test_drainage(self):
        m = replace(cs.column(), materials=(replace(cs.column().materials[0], porosity=0.4,
                                                     fluid_bulk=2e6),))
        with _Open(m) as o:
            d = o.w.drainage_dialog()
            assert d.drainage.currentData() == md.UNDRAINED
            assert d.changes() == {}
            d.drainage.setCurrentIndex(d.drainage.findData(md.DRAINED))
            d.fluid_bulk.box.setValue(d.fluid_bulk.box.minimum())
            d.porosity.box.setValue(d.porosity.box.minimum())
            assert d.changes() == {"material": "soil", "drainage": md.DRAINED,
                                   "clear": ["porosity", "fluid_bulk"]}
            d._accept()
            x = o.model.materials[0]
            assert (x.drainage, x.porosity, x.fluid_bulk) == (md.DRAINED, None, None)

    def test_stage_times_and_consolidation(self):
        m = cs.column()
        m = replace(m, stages=m.stages[:2])
        m = replace(m, assignments=(replace(m.assignments[0], excavated=(False, False)),),
                    conditions=tuple(replace(c, active=(True, True)) for c in m.conditions),
                    loads=tuple(replace(ld, factors=(1.0, 1.0)) for ld in m.loads),
                    flow_conditions=tuple(replace(c, active=(True, True))
                                          for c in m.flow_conditions))
        with _Open(m) as o:
            d = o.w.stage_times_dialog()
            assert d.table.item(1, 2).checkState() == Qt.CheckState.Checked
            d.table.item(1, 2).setCheckState(Qt.CheckState.Unchecked)
            d.table.item(1, 1).setText("")
            assert d.consolidation_changes() == [{"stage": "2", "consolidation": False}]
            d._accept()
            assert not o.model.stages[1].consolidation and o.model.stages[1].time is None
            d = o.w.stage_times_dialog()
            d.table.item(1, 1).setText("60")
            d.table.item(1, 2).setCheckState(Qt.CheckState.Checked)
            d._accept()
            assert o.model.stages[1].consolidation and o.model.stages[1].time == 60.0

    def test_theta_in_the_settings(self):
        with _Open(cs.column(theta=0.75)) as o:
            d = o.w.solver_settings_dialog()
            assert d.theta.value() == 0.75
            assert "theta" not in d.changes()
            d.theta.setValue(0.5)
            assert d.changes()["theta"] == 0.5
            d._accept()
            assert o.model.solver.theta == 0.5


class TestTheInterpretation:
    def test_the_excess_only_with_a_coupling(self):
        with _Open(cs.column(times=(20.0,)), calculated=True) as o:
            assert o.w.interpret() is None
            box = o.w.interpret_window.quantity_box
            ids = [box.itemData(k) for k in range(box.count())]
            assert "excess_pore_pressure" in ids and "pore_pressure" in ids
        plain = cs.column(drainage=md.DRAINED)
        plain = replace(plain, stages=tuple(replace(s, consolidation=False, time=None)
                                            for s in plain.stages))
        with _Open(plain, calculated=True) as o:
            assert o.w.interpret() is None
            box = o.w.interpret_window.quantity_box
            ids = [box.itemData(k) for k in range(box.count())]
            assert "excess_pore_pressure" not in ids
