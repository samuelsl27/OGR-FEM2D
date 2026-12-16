# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.153 (spec 037, part D): the display options (D15), navigating and
measuring (D16).

Every option moves something drawn or said (rule 7): each layer off takes
its items away; the numbers of the mesh are as many as its nodes and its
elements; the arrows of the loads are as long as the scale says, from their
tip; the grey scale turns the fills and the lines grey; the decimals are
those of the coordinates said. A measure is the Euclidean distance and the
angle of atan2 (identity). The options are kept in the preferences and
restored after each test (rule 5).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
import os
from contextlib import contextmanager
from dataclasses import replace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPointF, Qt  # noqa: E402
from PySide6.QtGui import QColor  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from _models import meshed, strip  # noqa: E402
from _settings import recent_kept  # noqa: E402
from ogr_fem2d.gui import display as dsp  # noqa: E402
from ogr_fem2d.gui import navigation  # noqa: E402
from ogr_fem2d.gui.canvas.view import ModelView  # noqa: E402
from ogr_fem2d.gui.main_window import PREFERENCES, MainWindow  # noqa: E402

APP = QApplication.instance() or QApplication([])


@contextmanager
def _kept_options():
    s = PREFERENCES.settings()
    before = s.value(dsp.KEY)
    try:
        yield
    finally:
        s = PREFERENCES.settings()
        if before is None:
            s.remove(dsp.KEY)
        else:
            s.setValue(dsp.KEY, before)
        s.sync()


def _view(m, options=dsp.DisplayOptions()):
    v = ModelView()
    v.resize(800, 600)
    v.display = options
    v.set_model(m)
    return v


class TestTheOptionsKept:
    def test_round_trip_and_what_is_not_trusted(self):
        o = dsp.DisplayOptions(loads=False, arrow_scale=2.5, decimals=5, grayscale=True)
        assert dsp.from_text(dsp.to_text(o)) == o
        bad = '{"loads": 1, "decimals": 99, "arrow_scale": -3, "spam": true, "water": false}'
        assert dsp.from_text(bad) == dsp.DisplayOptions(water=False)
        assert dsp.from_text("not json") == dsp.DisplayOptions()
        assert dsp.from_text(None) == dsp.DisplayOptions()

    def test_kept_in_the_preferences(self):
        with _kept_options():
            o = dsp.DisplayOptions(node_numbers=True, decimals=1)
            dsp.save(PREFERENCES, o)
            assert dsp.load(PREFERENCES) == o


class TestEveryOptionMovesSomething:
    def test_the_loads_conditions_and_field(self):
        m = strip()
        on = _view(m)
        assert on.load_items and on.condition_items and on.field_item is not None
        off = _view(m, dsp.DisplayOptions(loads=False, conditions=False, field=False))
        assert not off.load_items and not off.condition_items and off.field_item is None

    def test_the_layers_drawn_by_their_own_methods(self):
        called = []
        for name in ("_draw_liners", "_draw_bolts", "_draw_joints", "_draw_water"):
            setattr(ModelView, "_spy_" + name, getattr(ModelView, name))
        try:
            for name in ("_draw_liners", "_draw_bolts", "_draw_joints", "_draw_water"):
                setattr(ModelView, name, lambda self, n=name: called.append(n))
            _view(strip())
            assert sorted(called) == ["_draw_bolts", "_draw_joints", "_draw_liners", "_draw_water"]
            called.clear()
            _view(strip(), dsp.DisplayOptions(supports=False, joints=False, water=False))
            assert called == []
        finally:
            for name in ("_draw_liners", "_draw_bolts", "_draw_joints", "_draw_water"):
                setattr(ModelView, name, getattr(ModelView, "_spy_" + name))
                delattr(ModelView, "_spy_" + name)

    def test_the_numbers_of_the_mesh(self):
        m = meshed(strip())
        assert not _view(m).number_items
        v = _view(m, dsp.DisplayOptions(node_numbers=True))
        assert len(v.number_items[0].labels) == len(m.mesh.nodes)
        v = _view(m, dsp.DisplayOptions(node_numbers=True, element_numbers=True))
        labels = v.number_items[0].labels
        assert len(labels) == len(m.mesh.nodes) + len(m.mesh.elements)
        assert labels[-1][1] == str(len(m.mesh.elements))
        v.show()
        v.viewport().grab()                                  # painted without failing

    def test_the_arrows_of_the_loads(self):
        def lengths(view):
            out = []
            for item in view.load_items:
                p = item.path()
                a, b = p.elementAt(0), p.elementAt(1)
                out.append((math.hypot(b.x - a.x, b.y - a.y), (b.x, b.y)))
            return out
        one = lengths(_view(strip()))
        two = lengths(_view(strip(), dsp.DisplayOptions(arrow_scale=2.0)))
        assert abs(two[0][0] - 2.0 * one[0][0]) < 1e-9 and two[0][1] == one[0][1]  # the tip stays

    def test_the_grey_scale(self):
        assert dsp.grey(QColor(255, 0, 0)).getRgb()[:3] == (76, 76, 76)
        v = _view(strip(), dsp.DisplayOptions(grayscale=True))
        for item in list(v.region_items) + list(v.boundary_items.values()):
            c = item.brush().color() if item.brush().style() != Qt.BrushStyle.NoBrush \
                else item.pen().color()
            assert c.red() == c.green() == c.blue()
        plain, grey = _view(strip()), _view(strip(), dsp.DisplayOptions(grayscale=True))
        c = plain.boundary_items["ext"].pen().color()
        assert grey.boundary_items["ext"].pen().color() == dsp.grey(c)

    def test_the_decimals_of_the_coordinates(self):
        with _kept_options(), recent_kept():
            w = MainWindow()
            try:
                w._show_cursor(1.23456, -2.0)
                assert w.statusBar().coord_label.text() == "X: +1.235   Y: -2.000"
                w.view.display = replace(w.view.display, decimals=1)
                w._show_cursor(1.23456, -2.0)
                assert w.statusBar().coord_label.text() == "X: +1.2   Y: -2.0"
            finally:
                w.confirm_discard = lambda: True
                w.close()

    def test_applied_to_every_window_and_kept(self):
        with _kept_options(), recent_kept():
            a, b = MainWindow(), MainWindow()
            try:
                a.show()
                b.show()
                navigation.apply(dsp.DisplayOptions(loads=False))
                assert not a.view.display.loads and not b.view.display.loads
                assert dsp.load(PREFERENCES).loads is False
                c = MainWindow()
                assert c.view.display.loads is False                 # a new window reads them
                c.close()
            finally:
                for w in (a, b):
                    w.confirm_discard = lambda: True
                    w.close()


class TestNavigatingAndMeasuring:
    def test_the_measure(self):
        text = navigation.measure_text(None, 0.0, 0.0, 3.0, 4.0, 2)
        assert text.startswith("Distance 5.00 m; dx 3.00, dy 4.00; angle 53.13")
        assert "-90.000" in navigation.measure_text(None, 1.0, 1.0, 1.0, -1.0)

    def test_measure_by_two_clicks(self):
        got = []
        v = _view(strip())
        v.measured.connect(lambda *p: got.append(p))
        v.set_nav_mode(v.MEASURE)
        v.nav_press(0.0, 0.0)
        v.nav_move(3.0, 4.0)
        assert v.drag_item is not None
        v.nav_press(3.0, 4.0)
        assert got == [(0.0, 0.0, 3.0, 4.0)] and v.drag_item is None
        assert v.nav_mode == v.MEASURE                     # the next measure, until Esc

    def test_zoom_window(self):
        v = _view(strip())
        v.show()
        v.set_nav_mode(v.ZOOM_WINDOW)
        v.nav_press(1.0, -5.0)
        v.nav_move(5.0, -1.0)
        assert v.band_item is not None
        v.nav_release(5.0, -1.0)
        assert v.nav_mode is None and v.band_item is None
        r = v.mapToScene(v.viewport().rect()).boundingRect()
        assert r.contains(QPointF(3.0, -3.0)) and r.width() < 8.0 and r.height() < 8.0

    def test_pan_limits_and_the_stages(self):
        from _models import with_stages
        with _kept_options(), recent_kept():
            w = MainWindow()
            try:
                w.resize(900, 700)
                w.show()
                import tempfile
                from pathlib import Path
                from ogr_fem2d.model import ogr_file
                folder = tempfile.TemporaryDirectory()
                path = Path(folder.name) / "m.ogrfem2d"
                ogr_file.write(with_stages(strip(), 3), path)
                w.open_path(str(path))
                assert w.stage_tabs.count() == 3
                acts = w.actions_by_key
                acts["pan"].setChecked(True)
                assert w.view.nav_mode == w.view.PAN
                w.view.set_nav_mode(None)
                assert not acts["pan"].isChecked()

                class _D:
                    values = {"x0": 0.0, "y0": -2.0, "x1": 2.0, "y1": 0.0}

                    def exec(self):
                        return True
                w.limits_dialog = lambda: _D()
                acts["limits"].trigger()
                r = w.view.mapToScene(w.view.viewport().rect()).boundingRect()
                assert r.contains(QPointF(1.0, -1.0)) and min(r.width(), r.height()) < 3.0
                w.stage_tabs.setCurrentIndex(0)
                acts["next_stage"].trigger()
                assert w.stage_tabs.currentIndex() == 1 and w.view.stage == 1
                acts["previous_stage"].trigger()
                acts["previous_stage"].trigger()                    # stays at the first
                assert w.stage_tabs.currentIndex() == 0
            finally:
                w.confirm_discard = lambda: True
                w.close()
                folder.cleanup()


# ------------------------------------------------------------------ the annotations (D17)
class TestTheAnnotationsOfTheModel:
    """They are saved with the model (version 29 of the file) and take no part
    in the analysis: the model's fingerprint does not move (identity)."""

    def test_saved_and_out_of_the_fingerprint(self):
        from ogr_fem2d.model import edit as ed
        from ogr_fem2d.model import fingerprint as fp
        from ogr_fem2d.model import model as md
        from ogr_fem2d.model import ogr_file
        m = strip()
        a = ed.add_annotation(m, md.ANNOTATION_DIMENSION, [(0.0, 0.0), (3.0, 4.0)])
        a = ed.add_annotation(a, md.ANNOTATION_TEXT, [(1.0, -1.0)], "Faja", "#aa0000", 12.0)
        assert fp.model_fingerprint(a) == fp.model_fingerprint(m)
        assert fp.document_fingerprint(a) != fp.document_fingerprint(m)
        d = ogr_file.to_dict(a)
        assert d["format_version"] == 33 and len(d["annotations"]) == 2   # 29 + spec 037, D19
        assert ogr_file.from_dict(d).annotations == a.annotations
        old = ogr_file.to_dict(m)
        old["format_version"] = 28
        old.pop("annotations"), old.pop("time_unit"), old.pop("permeability_unit")
        import _format
        _format.without_31(old)                             # and spec 033, version 31
        assert ogr_file.from_dict(old).annotations == ()
        b = ed.set_annotation(a, 1, text="Otra")
        assert b.annotations[1].text == "Otra" and b.annotations[1].colour == "#aa0000"
        assert ed.delete_annotation(b, 0).annotations == (b.annotations[1],)

    def test_what_is_refused(self):
        from ogr_fem2d.model import edit as ed
        from ogr_fem2d.model import model as md
        m = strip()
        for kind, points, text in (("blob", [(0, 0)], ""), (md.ANNOTATION_LINE, [(0, 0)], ""),
                                   (md.ANNOTATION_LINE, [(0, 0), (0, 0)], ""),
                                   (md.ANNOTATION_TEXT, [(0, 0)], "  ")):
            try:
                ed.add_annotation(m, kind, points, text)
            except md.ModelError as err:
                assert any(p.rule == "annotation" for p in err.problems)
            else:
                raise AssertionError(f"accepted: {kind} {points} {text!r}")

    def test_through_the_operations(self):
        from ogr_fem2d import api
        from ogr_fem2d.model import model as md
        ws = api.workspace()
        pid = api.call(ws, "project_new")["project_id"]
        got = api.call(ws, "annotation_set", project_id=pid, kind="arrow",
                       points=[[0, 0], [1, 1]])
        assert got["annotation"] == 0
        api.call(ws, "annotation_set", project_id=pid, annotation=0, colour="#00ff00")
        m = ws.get(pid).project.model
        assert m.annotations[0] == md.Annotation("arrow", ((0.0, 0.0), (1.0, 1.0)),
                                                 colour="#00ff00")
        api.call(ws, "annotation_delete", project_id=pid, annotation=0)
        assert ws.get(pid).project.model.annotations == ()


class TestTheAnnotationsDrawn:
    def _m(self):
        from ogr_fem2d.model import edit as ed
        from ogr_fem2d.model import model as md
        m = strip()
        m = ed.add_annotation(m, md.ANNOTATION_DIMENSION, [(0.0, 0.0), (3.0, 4.0)])
        m = ed.add_annotation(m, md.ANNOTATION_MATERIALS, [(25.0, -5.0)])
        return m

    def test_drawn_and_hidden(self):
        from ogr_fem2d.gui.canvas.annotations import material_table
        m = self._m()
        v = _view(m)
        texts = [i.text() for i in v.annotation_items if hasattr(i, "text")]
        assert "5 m" in texts                                # the dimension, in the units shown
        assert material_table(m) in texts and "Suelo: E = 2e+04 kPa" in material_table(m)
        assert not _view(m, dsp.DisplayOptions(annotations=False)).annotation_items

    def test_the_table_follows_the_materials(self):
        from ogr_fem2d.gui.canvas.annotations import material_table
        from ogr_fem2d.model import edit as ed
        m = self._m()
        n = ed.set_material(m, "soil", E=3.0e4)
        assert "3e+04" in material_table(n) and material_table(n) != material_table(m)

    def test_placed_by_clicks_and_deleted(self):
        from ogr_fem2d.model import model as md
        with _kept_options(), recent_kept():
            w = MainWindow()
            try:
                w.resize(900, 700)
                w.show()
                w.act_new()
                w.actions_by_key["add_line"].trigger()
                assert w.view.nav_mode == w.view.ANNOTATE
                w.view.nav_press(0.0, 0.0)
                w.view.nav_press(5.0, 0.0)
                assert w.session.model.annotations[0].kind == md.ANNOTATION_LINE
                assert w.view.nav_mode is None and w.view.annotation_items
                w.annotation_text = lambda current="": "Hola"
                w.actions_by_key["add_text"].trigger()
                w.view.nav_press(1.0, 1.0)
                assert w.session.model.annotations[1].text == "Hola"
                w.annotation_text = lambda current="": "Adiós"
                w.actions_by_key["edit_annotation"].trigger()
                w.view.nav_press(1.0, 1.0)
                assert w.session.model.annotations[1].text == "Adiós"
                assert [a.text() for a in w.canvas_menu(2.5, 0.0).actions()] == \
                    [w.actions_by_key["delete_annotation"].text()]
                w.actions_by_key["delete_annotation"].trigger()
                w.view.nav_press(2.5, 0.0)
                assert [a.kind for a in w.session.model.annotations] == [md.ANNOTATION_TEXT]
                w.actions_by_key["undo"].trigger()
                assert len(w.session.model.annotations) == 2
            finally:
                w.confirm_discard = lambda: True
                w.close()
