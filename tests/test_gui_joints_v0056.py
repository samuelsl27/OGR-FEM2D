# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.56 (spec 015, part D: T15 to T17) — the joints in the window: their
properties, drawing them, changing them, the networks, how they are drawn,
and their values in the interpretation (table, chart and marks; D8).

Invariants protected:

* **the actions are in their menus** (rule 3): Joints > Joint
  Properties..., Add Joint, Joints..., Joint Networks..., Delete Joint,
  enabled with a model; Joints > Joint Values... and Joints Slipping or
  Open in the interpretation;
* **the properties dialog** (T15): Add makes a property; the criterion
  enables the fields it takes and disables the others, saying why; the
  residual of Mohr-Coulomb only with its box; Apply writes them (shown in
  the model's units, kept in SI) by ``joint_property_set``; a text that is
  not a number is said;
* **drawing a joint** (T16): the polyline drawn with the drawing tool is a
  joint of the property chosen, installed in the stage shown, cut with the
  boundaries it crosses (``joint_add``), not a boundary of another kind;
* **the joints dialog** (T16): its ends and its stages changed by
  ``joint_edit``; **the networks dialog**: a network added, edited (its
  joints made again), ungrouped;
* **the canvas** (T16): each joint over its boundary in its property's
  colour, faint in a stage it is not installed in;
* **the interpretation** (T17): the table of the stage shown, a row per
  pair along the joint, sigma_n compression positive; the chart against
  the distance; the pairs that slip or are open marked; nothing in a stage
  without joints in it, said.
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
from ogr_fem2d.model import ogr_file, translate  # noqa: E402
from ogr_fem2d.results import calculate as calc  # noqa: E402

APP = QApplication.instance() or QApplication([])
_KEEP = []
KEYS = ("joint_properties", "add_joint", "joints", "joint_networks", "delete_joint")


def _window():
    w = MainWindow()
    w.resize(900, 700)
    w.show()
    _KEEP.append(w)
    w.act_new()
    w.do("boundary_add", type=md.EXTERNAL, closed=True,
         points_xy=[[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0]])
    rock = w.do("material_set", name="Roca", E=1.0e7, nu=0.2)["material"]
    w.do("material_assign", material=rock, x=1.0, y=1.0)
    w.do("stage_add")
    w.view.zoom_all()
    return w


def _close(w):
    w.confirm_discard = lambda: True
    w.close()


def _with_property(w, **values):
    w.do("joint_property_set", name="Falla", criterion="mohr_coulomb", values=values)


class TestTheMenus:
    def test_the_actions_are_in_their_menus(self):
        props, bounds = menus.MENUS["Properties"], menus.MENUS["Boundaries"]
        k = props.index("joint_properties")
        assert props[k:k + 2] == ("joint_properties", "joints")
        k = bounds.index("add_joint")
        assert bounds[k:k + 3] == ("add_joint", "joint_networks", "delete_joint")
        w = _window()
        try:
            for key in KEYS:
                assert w.actions_by_key[key].isEnabled(), key
        finally:
            _close(w)


class TestTheProperties:
    def test_add_the_criteria_apply_and_what_is_said(self):
        w = _window()
        try:
            w.do("project_settings", units="metric_mpa")       # shown in MPa, kept in kPa
            dlg = w.joint_properties_dialog()
            dlg.add()
            assert [p.id for p in w.session.model.joint_properties] == ["j1"]
            assert dlg.fields["kn"].text() == "100000"          # MPa/m
            assert not dlg.fields["cohesion"].isEnabled() and dlg.fields["cohesion"].toolTip()
            dlg.criterion.setCurrentIndex(dlg.criterion.findData(md.JOINT_MOHR_COULOMB))
            assert dlg.fields["cohesion"].isEnabled() and not dlg.fields["jrc"].isEnabled()
            assert not dlg.fields["residual_cohesion"].isEnabled()
            dlg.residual.setChecked(True)
            assert dlg.fields["residual_cohesion"].isEnabled()
            dlg.fields["cohesion"].setText("0.02")
            dlg.fields["phi"].setText("30")
            dlg.fields["residual_phi"].setText("25")
            assert dlg.apply()
            p = w.session.model.joint_properties[0]
            assert p.criterion == md.JOINT_MOHR_COULOMB and p.cohesion == 20.0 and p.residual
            assert p.kn == 1.0e8
            dlg.criterion.setCurrentIndex(dlg.criterion.findData(md.JOINT_BARTON_BANDIS))
            assert dlg.fields["jrc"].isEnabled() and not dlg.fields["residual_cohesion"].isEnabled()
            dlg.fields["kn"].setText("x")
            assert not dlg.apply() and dlg.message.text()
        finally:
            _close(w)


class TestDrawing:
    def test_a_polyline_drawn_is_a_joint(self):
        w = _window()
        try:
            _with_property(w)
            w.stage_tabs.setCurrentIndex(1)
            w.act_add_joint()
            t = w.tools
            t.typed_point(0.0, 3.0)
            t.typed_point(10.0, 5.0)
            t.finish()
            m = w.session.model
            assert len(m.joints) == 1 and m.joints[0].property == "j1"
            assert m.joints[0].installed == (False, True)
            assert m.boundary(m.joints[0].boundary).kind == md.JOINT
            ext = next(b for b in m.boundaries if b.kind == md.EXTERNAL)
            assert (0.0, 3.0) in ext.vertices and (10.0, 5.0) in ext.vertices
        finally:
            _close(w)

    def test_the_joints_and_the_networks_dialogs(self):
        w = _window()
        try:
            _with_property(w)
            w.do("joint_add", property="j1", vertices=[[0.0, 3.0], [10.0, 5.0]])
            dlg = w.joints_dialog()
            prop, first, last, install, slip, _xfem = dlg.rows[0]
            first.setChecked(True)
            slip.setCurrentIndex(1)
            assert dlg.apply()
            j = w.session.model.joints[0]
            assert j.open_start and j.slips == (False, True) and j.installed == (True, True)
            nets = w.joint_networks_dialog()
            nets.region.setCurrentIndex(0)                       # the external, the one closed
            nets.angle.setText("60")
            nets.spacing.setText("3")
            nets.x.setText("5")
            nets.y.setText("5")
            assert nets.apply()
            m = w.session.model
            assert len(m.joint_networks) == 1 and sum(1 for j in m.joints if j.network) >= 2
            again = w.joint_networks_dialog()
            again.network.setCurrentIndex(1)
            assert again.spacing.text() == "3"
            again.spacing.setText("4")
            assert again.apply()
            assert w.session.model.joint_networks[0].spacing == 4.0
            again.ungroup()
            assert w.session.model.joint_networks == ()
        finally:
            _close(w)


class TestTheCanvas:
    def test_drawn_faint_where_not_installed(self):
        w = _window()
        try:
            _with_property(w)
            w.do("joint_add", property="j1", vertices=[[0.0, 3.0], [10.0, 5.0]], install="2")
            w.stage_tabs.setCurrentIndex(0)
            items = w.view.joint_items
            assert len(items) == 1 and items[0].data(0) == ("joint", 0, False)
            assert items[0].pen().color().alphaF() < 0.5
            w.stage_tabs.setCurrentIndex(1)
            items = w.view.joint_items
            assert items[0].data(0) == ("joint", 0, True)
            assert items[0].pen().color().alphaF() == 1.0
        finally:
            _close(w)


def _jointed_model():
    m = _models.with_stages(_models.layers(), 2)
    m = ed.add_joint_property(m, None, name="Falla", criterion="mohr_coulomb", cohesion=0.0,
                              phi=10.0)
    m = ed.add_joint(m, "j1", [(0.0, -7.0), (20.0, -6.0)], True, True, install="2")
    m = replace(m, loads=(md.DistributedLoad(md.Span("ext", (20.0, 0.0), (0.0, 0.0)), 80.0, 80.0,
                                             factors=(0.0, 1.0)),))
    return translate.mesh(m)


class TestTheValues:
    def test_table_chart_and_marks(self):
        with recent_kept(), tempfile.TemporaryDirectory() as d:
            m = _jointed_model()
            path = Path(d) / "jointed.ogrfem2d"
            ogr_file.write(m, path)
            calc.calculate(m, path)
            w = MainWindow()
            try:
                w.open_path(str(path))
                assert w.interpret() is None
                win = w.interpret_window
                assert "joint_values" in win.actions_by_key
                win.stage_tabs.setCurrentIndex(0)
                assert win.joint_values_dialog() is None
                assert win.statusBar().currentMessage()
                win.stage_tabs.setCurrentIndex(1)
                dlg = win.joint_values_dialog()
                points = dlg.current()["points"]
                assert dlg.table.rowCount() == len(points) > 2
                assert points[0]["s"] == 0.0 and all(p["sigma_n"] > 0.0 for p in points)
                (name, xs, ys), = dlg.series("sigma_n")
                assert len(xs) == len(points) and ys[0] == points[0]["sigma_n"]
                assert dlg.chart() is not None
                assert win.act_show_joint_states(True) is None
                states = {s for _xy, s in win.view.joint_marks}
                assert states <= {"slipping", "open"}
                assert win.act_show_joint_states(False) is None and win.view.joint_marks == []
            finally:
                w.confirm_discard = lambda: True
                w.close()
