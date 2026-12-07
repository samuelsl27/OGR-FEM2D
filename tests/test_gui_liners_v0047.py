# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.47 (spec 013, part C: T11 to T13) — the liners in the window: their
properties, putting them on the model and changing them, how they are
drawn, and their forces in the interpretation (table and diagrams; D13).

Invariants protected:

* **the actions are in their menus** (rule 3): Support > Liner
  Properties..., Add Liner, Liners..., Delete Liner (the bolts came after,
  spec 014); Liners > Liner Forces... in the interpretation;
* **the properties dialog** (T11): Add makes a property; Apply writes its
  name, beam, layers and components (shown in the model's units, kept in
  SI) by ``liner_property_set``; a text that is not a number, and a property
  in use that cannot go, are said in the dialog;
* **putting a liner on the model** (T12): a click on a segment puts it,
  installed in the stage shown; a click on the next segment grows the same
  liner (one liner, one step each); a click on a vertex is said; Delete
  Liner takes it away;
* **the liners dialog** (T12): its stages and its held ends changed without
  deleting it, by ``liner_edit``;
* **the canvas** (T12): each liner drawn along its stretch in its
  property's colour, faint in a stage it is not installed in, with its
  direction;
* **the forces in the interpretation** (T13): the table of the stage shown,
  a row per beam along the liner; the diagram of N, V or M against the
  distance along it, each beam from its start to its end (N compression
  positive, as the operation gives it); nothing in a stage without liners,
  said.
"""
from __future__ import annotations

import os
import tempfile
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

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
    return next(b.id for b in m.boundaries if b.kind == md.EXCAVATION)


class TestTheMenus:
    def test_the_actions_are_in_their_menus(self):
        assert menus.MENUS["Support"][:5] == ("liner_properties", "add_liner", "liners",
                                              "liner_hinge", "delete_liner")
        # the place that said bolts come in spec 014 is gone with them (v0.0.51)
        assert "Support" not in menus.FUTURE and "soon_bolts" not in menus.SOON
        w = _window()
        try:
            for key in ("liner_properties", "add_liner", "liners", "liner_hinge", "delete_liner"):
                assert w.actions_by_key[key].isEnabled(), key
        finally:
            _close(w)


class TestTheProperties:
    def test_add_apply_and_what_is_said(self):
        w = _window()
        try:
            w.do("project_settings", units="metric_mpa")       # shown in MPa, kept in kPa
            dlg = w.liner_properties_dialog()
            dlg.add()
            assert [p.id for p in w.session.model.liner_properties] == ["l1"]
            dlg.name.setText("Gunita")
            dlg.formulation.setCurrentIndex(dlg.formulation.findData(md.TIMOSHENKO))
            dlg.layers.setValue(40)
            dlg.table.setRowCount(1)
            from PySide6.QtWidgets import QTableWidgetItem
            for col, text in enumerate(("30000", "0.2", "0.25", "", "", "3", "30", "0.024")):
                dlg.table.setItem(0, col, QTableWidgetItem(text))
            assert dlg.apply()
            p = w.session.model.liner_properties[0]
            assert (p.name, p.formulation, p.layers) == ("Gunita", md.TIMOSHENKO, 40)
            assert p.components == (md.LinerComponent(3.0e7, 0.2, 0.25, None, None, 3000.0,
                                                      30000.0, 24.0),)
            dlg.table.setItem(0, 2, QTableWidgetItem("x"))
            assert not dlg.apply() and "x" in dlg.message.text()
            # a plastic component without a thickness: refused by the model
            dlg.table.setItem(0, 2, QTableWidgetItem(""))
            dlg.table.setItem(0, 3, QTableWidgetItem("0.25"))
            dlg.table.setItem(0, 4, QTableWidgetItem("0.001"))
            assert not dlg.apply() and dlg.message.text()
            assert w.session.model.liner_properties[0].components[0].thickness == 0.25
        finally:
            _close(w)


def _with_property(w):
    w.do("liner_property_set", name="Hormigón",
         components=[{"E": 3.0e7, "nu": 0.2, "thickness": 0.3}])


class TestPuttingLiners:
    def test_click_grow_and_delete(self):
        w = _window()
        try:
            _with_property(w)
            m = w.session.model
            hole = _hole(m)
            b = m.boundary(hole)
            w.stage_tabs.setCurrentIndex(1)
            w.act_add_liner()
            action = w.tools.action
            assert action == {"op": "liner_add", "property": "l1", "install": "2"}
            w.place(action, boundary=hole, start=b.vertices[0], end=b.vertices[1])
            assert len(w.session.model.liners) == 1
            ln = w.session.model.liners[0]
            assert ln.installed == (False, True) and ln.span.start == b.vertices[0]
            w.place(action, boundary=hole, start=b.vertices[1], end=b.vertices[2])
            ln = w.session.model.liners[0]
            assert len(w.session.model.liners) == 1
            assert (ln.span.start, ln.span.end) == (b.vertices[0], b.vertices[2])
            w.place(action, vertex=b.vertices[0])
            assert "segment" in w.statusBar().currentMessage()
            # a hinge at the vertex inside, and taken away again (D7)
            hinge = {"op": "liner_hinge"}
            w.place(hinge, vertex=b.vertices[1])
            assert w.session.model.liners[0].hinges == (b.vertices[1],)
            w.place(hinge, vertex=b.vertices[0])                   # its end: not inside
            assert w.session.model.liners[0].hinges == (b.vertices[1],)
            assert "inside a liner" in w.statusBar().currentMessage()
            w.place(hinge, vertex=b.vertices[1])
            assert w.session.model.liners[0].hinges == ()
            w.place({"op": "liner_delete"}, boundary=hole, start=b.vertices[1],
                    end=b.vertices[2])
            assert w.session.model.liners == ()
        finally:
            _close(w)

    def test_the_liners_dialog(self):
        w = _window()
        try:
            _with_property(w)
            w.do("liner_add", property="l1", boundary=_hole(w.session.model))
            dlg = w.liners_dialog()
            _prop, first, last, start, end = dlg.widgets[0]
            first.setCurrentIndex(first.findData("2"))
            start.setChecked(True)
            assert dlg.apply()
            ln = w.session.model.liners[0]
            assert ln.installed == (False, True) and ln.fixed_start
            dlg = w.liners_dialog()
            _prop, first, last, start, end = dlg.widgets[0]
            first.setCurrentIndex(first.findData("1"))
            last.setCurrentIndex(last.findData("2"))
            assert dlg.apply()
            assert w.session.model.liners[0].installed == (True, False)
        finally:
            _close(w)


class TestTheCanvas:
    def test_drawn_faint_where_not_installed(self):
        w = _window()
        try:
            _with_property(w)
            w.do("liner_add", property="l1", boundary=_hole(w.session.model), install="2")
            w.stage_tabs.setCurrentIndex(0)
            lines = [i for i in w.view.liner_items if i.data(0)[0] == "liner"]
            assert len(lines) == 1 and lines[0].data(0) == ("liner", 0, False)
            assert lines[0].pen().color().alphaF() < 0.5
            assert any(i.data(0)[0] == "liner_direction" for i in w.view.liner_items)
            w.stage_tabs.setCurrentIndex(1)
            lines = [i for i in w.view.liner_items if i.data(0)[0] == "liner"]
            assert lines[0].data(0) == ("liner", 0, True)
            assert lines[0].pen().color().alphaF() == 1.0
        finally:
            _close(w)


def _lined_model():
    m = _models.tunnel(stages=2)
    m = replace(m, assignments=(m.assignments[0],
                                replace(m.assignments[1], excavated=(False, True))),
                mesh_settings=replace(m.mesh_settings, nodes_per_element=6))
    m = ed.add_liner_property(m, None, name="Hormigón",
                              components=(md.LinerComponent(3.0e7, 0.2, 0.3),))
    m = ed.add_liner(m, "l1", md.Span("hole"), name="Anillo")
    return translate.mesh(stages.set_liner_stages(m, 0, "2"))


class TestTheForces:
    def test_table_and_diagram(self):
        with recent_kept(), tempfile.TemporaryDirectory() as d:
            m = _lined_model()
            path = Path(d) / "lined.ogrfem2d"
            ogr_file.write(m, path)
            calc.calculate(m, path)
            w = MainWindow()
            try:
                w.open_path(str(path))
                assert w.interpret() is None
                win = w.interpret_window
                assert "liner_forces" in win.actions_by_key
                win.stage_tabs.setCurrentIndex(0)
                assert win.liner_forces_dialog() is None
                assert win.statusBar().currentMessage()
                win.stage_tabs.setCurrentIndex(1)
                dlg = win.liner_forces_dialog()
                rows = dlg.rows()
                assert dlg.table.rowCount() == len(rows) == 72
                assert all(r["N_start"] > 0 for r in rows)              # compression
                xs, ys = dlg.series("N")
                assert len(xs) == len(ys) == 2 * len(rows)
                assert xs[0] == 0.0 and abs(xs[-1] - 6.2832) < 0.01
                assert ys[0] == rows[0]["N_start"] and ys[1] == rows[0]["N_end"]
                _xs, ms = dlg.series("M")
                assert ms[0] == rows[0]["M_start"] and ms[1] == rows[0]["M_end"] != ms[0]
                assert dlg.chart() is not None
                from PySide6.QtWidgets import QLabel
                said = [lb.text() for lb in dlg.findChildren(QLabel)]
                assert not any("State of the results" in s for s in said)
                # stale results are said, not taken for valid (the guide's list)
                w.do("liner_property_set", property="l1", layers=50)
                win.open()
                win.stage_tabs.setCurrentIndex(1)
                stale = win.liner_forces_dialog()
                said = [lb.text() for lb in stale.findChildren(QLabel)]
                assert any("State of the results: stale" in s for s in said), said
            finally:
                w.confirm_discard = lambda: True
                w.close()
