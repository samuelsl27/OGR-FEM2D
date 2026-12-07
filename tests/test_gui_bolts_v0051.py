# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.51 (spec 014, part C: T11 to T13) — the bolts in the window: their
properties, putting them on the model one by one and in rows, changing
them, how they are drawn, and their forces in the interpretation (table and
chart; D13).

Invariants protected:

* **the actions are in their menus** (rule 3): Support > Bolt
  Properties..., Add Bolt, Add Bolt Pattern..., Bolts..., Ungroup Bolt
  Pattern, Delete Bolt, enabled (the place that said they would come in
  spec 014 is gone); Bolts > Bolt Forces... in the interpretation;
* **the properties dialog** (T11): Add makes a property; the kind enables
  the fields it takes (the interface, the bonded length, the pretension) and
  disables the others; Apply writes them (shown in the model's units, kept
  in SI) by ``bolt_property_set``; a text that is not a number is said;
* **putting bolts on the model** (T12): two clicks put a bolt, installed in
  the stage shown, and the next starts at once; a typed tail relative to the
  head too; a row round the whole hole by its settings and two clicks on the
  same vertex (no bolt twice), into the rock; a click on a bolt deletes it,
  or ungroups its row;
* **the bolts dialog** (T12): its stages and its pull-out force changed
  without deleting it, by ``bolt_edit``;
* **the canvas** (T12): each bolt drawn from its head to its tail in its
  property's colour, faint in a stage it is not installed in, with its head
  marked;
* **the forces in the interpretation** (T13): the table of the stage shown,
  a row per bar from the head; the chart of N against the distance, each bar
  from its start to its end, with the capacity and the residual; nothing in
  a stage without bolts, said; stale results said.
"""
from __future__ import annotations

import math
import os
import tempfile
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QLabel  # noqa: E402

import _models  # noqa: E402
from _settings import recent_kept  # noqa: E402
from ogr_fem2d.gui import menus  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import edit as ed  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import ogr_file, stages, translate  # noqa: E402
from ogr_fem2d.results import calculate as calc  # noqa: E402

APP = QApplication.instance() or QApplication([])
_KEEP = []
KEYS = ("bolt_properties", "add_bolt", "add_bolt_pattern", "bolts", "ungroup_bolts",
        "delete_bolt")


def _window():
    w = MainWindow()
    w.resize(900, 700)
    w.show()
    _KEEP.append(w)
    w.act_new()
    w.do("boundary_add", type=md.EXTERNAL, closed=True,
         points_xy=[[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0]])
    w.do("boundary_add", type=md.EXCAVATION, closed=True,
         points_xy=[[4.0, 4.0], [6.0, 4.0], [6.0, 6.0], [4.0, 6.0]])
    rock = w.do("material_set", name="Roca", E=1.0e7, nu=0.2)["material"]
    w.do("material_assign", material=rock, x=1.0, y=1.0)
    w.do("material_assign", material=rock, x=5.0, y=5.0)
    w.do("stage_add")
    w.do("region_excavate", x=5.0, y=5.0, stage="2")
    w.view.zoom_all()
    return w


def _close(w):
    w.confirm_discard = lambda: True
    w.close()


def _hole(m):
    return next(b for b in m.boundaries if b.kind == md.EXCAVATION)


def _with_property(w, **values):
    w.do("bolt_property_set", name="Acero", kind="fully_bonded", values=values)


class TestTheMenus:
    def test_the_actions_are_in_their_menus(self):
        assert menus.MENUS["Support"][-len(KEYS):] == KEYS
        assert "soon_bolts" not in menus.SOON
        w = _window()
        try:
            for key in KEYS:
                assert w.actions_by_key[key].isEnabled(), key
            assert "soon_bolts" not in w.actions_by_key
        finally:
            _close(w)


class TestTheProperties:
    def test_add_the_kinds_apply_and_what_is_said(self):
        w = _window()
        try:
            w.do("project_settings", units="metric_mpa")       # shown in MPa, kept in kPa
            dlg = w.bolt_properties_dialog()
            dlg.add()
            assert [p.id for p in w.session.model.bolt_properties] == ["b1"]
            assert dlg.fields["E"].text() == "200000"           # MPa
            assert dlg.fields["diameter"].text() == "19"        # mm
            dlg.kind.setCurrentIndex(dlg.kind.findData(md.INTERFACE))
            assert dlg.fields["bond_stiffness"].isEnabled() and dlg.plate.isEnabled()
            assert not dlg.fields["bonded_percent"].isEnabled()
            assert not dlg.fields["pretension"].isEnabled()
            assert dlg.fields["pretension"].toolTip()
            dlg.name.setText("Swellex")
            dlg.fields["diameter"].setText("")
            dlg.fields["area"].setText("181")                   # mm2
            dlg.fields["bond_stiffness"].setText("11.2")        # MPa = MN/m/m
            dlg.fields["bond_strength"].setText("0.175")        # MN/m
            dlg.plate.setChecked(False)
            assert dlg.apply(), dlg.message.text()
            p = w.session.model.bolt_properties[0]
            assert (p.name, p.kind, p.plate, p.diameter) == ("Swellex", md.INTERFACE, False, None)
            assert abs(p.area - 181e-6) < 1e-15 and abs(p.bond_stiffness - 11200.0) < 1e-9
            assert abs(p.bond_strength - 175.0) < 1e-9 and p.pretension == 0.0
            dlg.kind.setCurrentIndex(dlg.kind.findData(md.TIEBACK))
            assert dlg.fields["bonded_percent"].isEnabled() and dlg.fields["pretension"].isEnabled()
            dlg.fields["pretension"].setText("x")
            assert not dlg.apply() and "x" in dlg.message.text()
            # a pretension above the capacity: refused by the model, said
            dlg.fields["pretension"].setText("1")               # MN, above 100 kN
            assert not dlg.apply() and dlg.message.text()
            assert w.session.model.bolt_properties[0].kind == md.INTERFACE
            # back to a kind without an interface: its numbers go with it
            dlg.kind.setCurrentIndex(dlg.kind.findData(md.FULLY_BONDED))
            assert dlg.apply(), dlg.message.text()
            p = w.session.model.bolt_properties[0]
            assert p.kind == md.FULLY_BONDED and p.bond_stiffness is None is p.bond_strength
        finally:
            _close(w)


class TestPuttingBolts:
    def test_two_clicks_the_next_at_once_and_typed(self):
        w = _window()
        try:
            _with_property(w)
            w.stage_tabs.setCurrentIndex(1)
            w.act_add_bolt()
            t = w.tools
            assert t.action == {"op": "bolt_add", "property": "b1", "install": "2"}
            t.bolt_point((6.0, 5.0))
            t.bolt_point((8.0, 5.0))
            b = w.session.model.bolts[0]
            assert (b.head, b.tail, b.installed) == ((6.0, 5.0), (8.0, 5.0), (False, True))
            assert t.mode == "bolt" and t.bolt_head is None
            t.bolt_point((5.0, 6.0))
            t.typed_point(5.0, 8.0)                                 # the tail, typed
            assert len(w.session.model.bolts) == 2
            assert w.session.model.bolts[1].tail == (5.0, 8.0)
            t.cancel()
            # a click on a bolt deletes it
            w.bolt_picked({"op": "bolt_delete"}, 0)
            assert [b.head for b in w.session.model.bolts] == [(5.0, 6.0)]
        finally:
            _close(w)

    def test_a_row_round_the_hole(self):
        w = _window()
        try:
            _with_property(w)
            w.stage_tabs.setCurrentIndex(1)
            dlg = w.bolt_pattern_dialog()
            dlg.length.setText("1")
            dlg.spacing.setText("0.5")
            action = dlg.action()
            assert action["op"] == "bolt_pattern" and action["install"] == "2"
            w.start_bolt_pattern(action)
            hole = _hole(w.session.model)
            w.place(w.tools.action, vertex=hole.vertices[0])
            w.place(w.tools.action, vertex=hole.vertices[0])
            bolts = w.session.model.bolts
            assert len(bolts) == 16                                  # 8 m of hole, every 0.5
            assert len({b.head for b in bolts}) == 16
            for b in bolts:                                          # into the rock
                cx, cy = b.tail[0] - 5.0, b.tail[1] - 5.0
                assert max(abs(cx), abs(cy)) > 1.0 + 1e-9, b
            assert {b.pattern for b in bolts} == {"p1"} and bolts[0].installed == (False, True)
            w.bolt_picked({"op": "bolt_ungroup"}, 3)
            assert {b.pattern for b in w.session.model.bolts} == {""}
            # a vertex, then a vertex of another boundary: said
            w.start_bolt_pattern(dlg.action())
            w.place(w.tools.action, vertex=hole.vertices[0])
            w.place(w.tools.action, vertex=(0.0, 0.0))
            assert "boundary" in w.statusBar().currentMessage()
        finally:
            _close(w)

    def test_the_bolts_dialog(self):
        w = _window()
        try:
            _with_property(w)
            w.do("bolt_property_set", property="b1", kind="interface",
                 values={"bond_stiffness": 1.0e4, "plate": False})
            w.do("bolt_add", property="b1", head=[6.0, 5.0], tail=[8.0, 5.0])
            dlg = w.bolts_dialog()
            _prop, first, last = dlg.widgets[0]
            first.setCurrentIndex(first.findData("2"))
            from PySide6.QtWidgets import QTableWidgetItem
            dlg.table.setItem(0, 4, QTableWidgetItem("50"))
            assert dlg.apply(), dlg.message.text()
            b = w.session.model.bolts[0]
            assert b.installed == (False, True) and b.pull == 50.0
            dlg = w.bolts_dialog()
            _prop, first, last = dlg.widgets[0]
            first.setCurrentIndex(first.findData("1"))
            last.setCurrentIndex(last.findData("2"))
            assert dlg.apply()
            assert w.session.model.bolts[0].installed == (True, False)
        finally:
            _close(w)


class TestTheCanvas:
    def test_drawn_faint_where_not_installed(self):
        w = _window()
        try:
            _with_property(w)
            w.do("bolt_add", property="b1", head=[6.0, 5.0], tail=[8.0, 5.0], install="2")
            w.stage_tabs.setCurrentIndex(0)
            lines = [i for i in w.view.bolt_items if i.data(0)[0] == "bolt"]
            assert len(lines) == 1 and lines[0].data(0) == ("bolt", 0, False)
            assert lines[0].pen().color().alphaF() < 0.5
            assert any(i.data(0)[0] == "bolt_head" for i in w.view.bolt_items)
            w.stage_tabs.setCurrentIndex(1)
            lines = [i for i in w.view.bolt_items if i.data(0)[0] == "bolt"]
            assert lines[0].data(0) == ("bolt", 0, True)
            assert lines[0].pen().color().alphaF() == 1.0
        finally:
            _close(w)


def _bolted_model():
    m = _models.tunnel(stages=2)
    m = replace(m, assignments=(m.assignments[0],
                                replace(m.assignments[1], excavated=(False, True))),
                mesh_settings=replace(m.mesh_settings, nodes_per_element=6))
    m = ed.add_bolt_property(m, None, name="Acero", capacity=50.0, residual=5.0)
    m = ed.add_bolt_pattern(m, "b1", md.Span("hole"), 2.0 * math.pi / 8, 1.0, install="2")
    return translate.mesh(m)


class TestTheForces:
    def test_table_and_chart(self):
        with recent_kept(), tempfile.TemporaryDirectory() as d:
            m = _bolted_model()
            path = Path(d) / "bolted.ogrfem2d"
            ogr_file.write(m, path)
            calc.calculate(m, path)
            w = MainWindow()
            try:
                w.open_path(str(path))
                assert w.interpret() is None
                win = w.interpret_window
                assert "bolt_forces" in win.actions_by_key
                win.stage_tabs.setCurrentIndex(0)
                assert win.bolt_forces_dialog() is None
                assert win.statusBar().currentMessage()
                win.stage_tabs.setCurrentIndex(1)
                dlg = win.bolt_forces_dialog()
                bars = dlg.current()["bars"]
                assert dlg.table.rowCount() == len(bars) > 1
                assert bars[0]["s_start"] == 0.0 and abs(bars[-1]["s_end"] - 1.0) < 1e-12
                series = dlg.series("N")
                (name, xs, ys), capacity, residual = series
                assert len(xs) == len(ys) == 2 * len(bars)
                assert ys[0] == ys[1] == bars[0]["N"]
                assert capacity[2] == [50.0, 50.0] and residual[2] == [5.0, 5.0]
                dlg.capacities.setChecked(False)
                assert len(dlg.series("N")) == 1
                assert dlg.chart() is not None
                said = [lb.text() for lb in dlg.findChildren(QLabel)]
                assert not any("State of the results" in s for s in said)
                w.do("bolt_property_set", property="b1", values={"spacing": 2.0})
                win.open()
                win.stage_tabs.setCurrentIndex(1)
                stale = win.bolt_forces_dialog()
                said = [lb.text() for lb in stale.findChildren(QLabel)]
                assert any("State of the results: stale" in s for s in said), said
            finally:
                w.confirm_discard = lambda: True
                w.close()
