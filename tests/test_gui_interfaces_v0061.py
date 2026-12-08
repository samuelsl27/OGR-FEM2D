# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.61 (spec 016, part D: T14 to T16) — the structural interfaces, the
piles, the geosynthetics and the infinite boundary in the window, and the
tables, charts and diagram of the supports in the interpretation (D12).

Invariants protected:

* **the actions are in their menus** (rule 3): Properties > Structural
  Interfaces... and Piles...; Boundaries > Add Structural Interface, Add
  Pile and Infinite Boundary...; in the interpretation, the tables of the
  liners, bolts, joints and links and View > Support Diagram;
* **the liner properties**: a geosynthetic with its J and its strength,
  written by ``liner_property_set``;
* **drawing** an interface or a pile: the polyline drawn and what is asked
  of it are ``interface_add`` or ``pile_add``; the dialogs of the
  interfaces and the piles write what changed; the infinite boundary dialog
  writes the default and the pole;
* **the interpretation**: the table of a kind gives the rows with no value
  with their reason; the chart gives one series per support, against the
  distance, x, y or another quantity; the evolution, a value per stage; the
  export is the operation's CSV; the diagram is drawn and taken away.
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
from ogr_fem2d.gui.dialogs import interfaces as di  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import edit as ed  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import ogr_file  # noqa: E402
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
    rock = w.do("material_set", name="Roca", E=1.0e7, nu=0.2)["material"]
    w.do("material_assign", material=rock, x=1.0, y=1.0)
    w.do("stage_add")
    w.do("joint_property_set", name="Contacto", criterion="mohr_coulomb",
         values={"cohesion": 0.0, "phi": 30.0})
    w.do("liner_property_set", name="Geo", formulation="geosynthetic", tensile_stiffness=2000.0,
         tensile_strength=200.0)
    w.do("liner_property_set", name="Pilote", components=[{"E": 3e7, "nu": 0.2, "area": 0.785,
                                                          "inertia": 0.049}])
    w.view.zoom_all()
    return w


def _close(w):
    w.confirm_discard = lambda: True
    w.close()


class TestTheMenus:
    def test_the_actions_are_in_their_menus(self):
        assert {"structural_interfaces", "piles"} <= set(menus.MENUS["Properties"])
        assert {"add_interface", "add_pile", "infinite_boundary"} <= set(menus.MENUS["Boundaries"])
        w = _window()
        try:
            for key in ("structural_interfaces", "piles", "add_interface", "add_pile",
                        "infinite_boundary"):
                assert w.actions_by_key[key].isEnabled(), key
        finally:
            _close(w)


class TestTheGeosynthetic:
    def test_written_from_the_dialog(self):
        w = _window()
        try:
            dlg = w.liner_properties_dialog()
            dlg.list.setCurrentRow(0)
            assert dlg.formulation.currentData() == md.GEOSYNTHETIC
            assert dlg.tensile_stiffness.text() == "2000"
            dlg.tensile_stiffness.setText("3000")
            dlg.tensile_residual.setText("50")
            assert dlg.apply()
            p = w.session.model.liner_properties[0]
            assert p.tensile_stiffness == 3000.0 and p.tensile_residual == 50.0
            dlg.tensile_strength.setText("abc")
            assert not dlg.apply() and dlg.message.text()
        finally:
            _close(w)


def _draw(w, start, points, answer):
    """Draw a polyline with the tool started by ``start``, answering its
    dialog with ``answer`` (the dialog's values)."""
    original = di.InterfaceDialog.exec, di.PileDialog.exec, di.InterfaceDialog.values, \
        di.PileDialog.values
    di.InterfaceDialog.exec = di.PileDialog.exec = lambda self: True
    di.InterfaceDialog.values = di.PileDialog.values = lambda self: answer(self)
    try:
        start()
        for p in points:
            w.tools.typed_point(*p)
        w.tools.finish()
    finally:
        (di.InterfaceDialog.exec, di.PileDialog.exec, di.InterfaceDialog.values,
         di.PileDialog.values) = original


class TestDrawing:
    def test_an_interface_and_a_pile(self):
        w = _window()
        try:
            def interface(dlg):
                return {"liner": "l1", "joint_plus": "j1", "joint_minus": "j1",
                        "closed": False, "open_start": True, "open_end": True,
                        "install": w.session.model.stages[1].id}
            _draw(w, w.act_add_interface, [(0.0, 4.0), (10.0, 4.0)], interface)
            m = w.session.model
            assert len(m.interfaces) == 1 and m.interfaces[0].installed == (False, True)
            assert m.interfaces[0].joint_plus == m.interfaces[0].joint_minus == "j1"
            _draw(w, w.act_add_pile, [(5.0, 10.0), (5.0, 6.0)],
                  lambda dlg: {"section": "l2", "shaft": "j1", "spacing": 2.0, "diameter": 0.6,
                               "tip_stiffness": 1e6, "tip_resistance": 100.0,
                               "open_head": True, "install": w.session.model.stages[0].id})
            m = w.session.model
            assert len(m.piles) == 1 and m.piles[0].spacing == 2.0
            # the dialogs of what is drawn
            dlg = di.InterfaceDialog(m, 1)
            assert dlg.values()["install"] == m.stages[1].id
            pile = di.PileDialog(m, 0)
            pile.fields["spacing"].setText("")
            try:
                pile.values()
            except ValueError as err:
                assert err.args[0] == "spacing"
            else:
                raise AssertionError("a pile without its spacing was taken")
        finally:
            _close(w)

    def test_the_lists_and_the_infinite_boundary(self):
        w = _window()
        try:
            w.do("interface_add", liner="l1", vertices=[[0.0, 4.0], [10.0, 4.0]],
                 joint_plus="j1", open_start=True, open_end=True)
            w.do("pile_add", section="l2", shaft="j1", vertices=[[5.0, 10.0], [5.0, 6.0]])
            ifs = w.interfaces_dialog()
            ifs.rows[0][2].setCurrentIndex(ifs.rows[0][2].findData("j1"))
            assert ifs.apply()
            assert w.session.model.interfaces[0].joint_minus == "j1"
            piles = w.piles_dialog()
            piles.table.item(0, 7).setText("-40")
            assert piles.apply()
            assert w.session.model.piles[0].head_loads[w.stage] == (0.0, -40.0)
            inf = w.infinite_dialog()
            inf.infinite.setChecked(True)
            inf.x.setText("5")
            inf.y.setText("5")
            assert inf.apply()
            m = w.session.model
            assert m.default_restraint == md.INFINITE and m.infinite_pole == (5.0, 5.0)
            inf = w.infinite_dialog()
            inf.x.setText("5")
            inf.y.setText("")
            assert not inf.apply() and inf.message.text()
        finally:
            _close(w)


def _geo_model():
    m = _models.with_stages(_models.layers(), 2)
    m = ed.add_joint_property(m, None, criterion="mohr_coulomb", cohesion=0.0, phi=30.0)
    m = ed.add_liner_property(m, "geo", formulation=md.GEOSYNTHETIC, tensile_stiffness=2000.0,
                              tensile_strength=200.0)
    m = ed.add_interface(m, "geo", [(0.0, -2.0), (20.0, -2.0)], "j1", "j1", open_start=True,
                         open_end=True, install="2")
    return replace(m, loads=(md.DistributedLoad(md.Span("ext", (20.0, 0.0), (0.0, 0.0)), 50.0,
                                                50.0, factors=(0.0, 1.0)),))


class TestTheInterpretation:
    def test_tables_charts_evolution_export_and_the_diagram(self):
        with recent_kept(), tempfile.TemporaryDirectory() as d:
            m = _geo_model()
            from ogr_fem2d.model import translate
            m = translate.mesh(m)
            path = Path(d) / "geo.ogrfem2d"
            ogr_file.write(m, path)
            calc.calculate(m, path)
            w = MainWindow()
            try:
                w.open_path(str(path))
                assert w.interpret() is None
                win = w.interpret_window
                for key in ("liner_table", "bolt_table", "joint_table", "link_table",
                            "support_diagram"):
                    assert key in win.actions_by_key, key
                win.stage_tabs.setCurrentIndex(0)
                dlg = win.supports_dialog("links")
                assert dlg is not None
                assert all(r["reason"] == "not installed" for r in dlg.got["rows"])
                assert dlg.series() == []                   # no number in their place
                win.stage_tabs.setCurrentIndex(1)
                dlg = win.supports_dialog("joints")
                assert len(dlg.series()) == 2               # the two sides of the interface
                dlg.axis.setCurrentIndex(dlg.axis.findData("x"))
                (_name, xs, _ys), _other = dlg.series()
                assert min(xs) >= 0.0 and max(xs) <= 20.0
                assert dlg.chart() is not None
                links = win.supports_dialog("links")
                links.owner.setCurrentIndex(1)
                links.at.setValue(10.0)
                assert links.evolution() is not None
                out = Path(d) / "links.csv"
                assert links.export(str(out))
                text = out.read_text(encoding="utf-8")
                assert text.startswith("# OGR FEM2D") and "N" in text.splitlines()[7]
                assert win.act_support_diagram(True) is None and win.view.support_lines
                assert win.act_support_diagram(False) is None and not win.view.support_lines
            finally:
                w.confirm_discard = lambda: True
                w.close()
