# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.150 (spec 037, part A; D1–D5, D7) — the fault of the snap toggles and
what spec 006 approved and was not built.

Invariants protected:

* **the four toggles govern the canvas** (D1; rule 7): SNAP takes a point
  near a vertex to it, and off leaves it where it is; ORTHO squares a point
  to the last vertex; OSNAP turns the extension lines on; GRID is the grid
  drawn, the same state as View > Grid (F7), whichever is used; F8 and F3
  press ORTHO and OSNAP. Until v0.0.150 they were shown and did nothing;
* **the view as a figure** (D2): the whole scene as a PNG of the width
  asked, on white, with the interpretation's legend at its right; an empty
  scene is said and nothing written; the canvas on the clipboard;
* **the context menus** (D3): a vertex before a segment before a region;
  each entry is an action of the menus and is done on the object picked
  (a restraint, a deletion, a vertex inserted where clicked); while a
  boundary is drawn, its steps; on nothing, the view's;
* **one query at a time** (D4): the query drawn near a click is found,
  its menu shows it, copies it and deletes it alone;
* **the toolbar** (D5): every action on it has its icon and is in a menu;
  View > Toolbar hides it; **the rulers** (D7): ticks at the grid's step,
  in the units shown, shown with View > Ruler.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QImage  # noqa: E402
from PySide6.QtWidgets import (QApplication, QGraphicsScene, QLabel)  # noqa: E402

from _settings import recent_kept  # noqa: E402
from ogr_fem2d.gui import figures, menus  # noqa: E402
from ogr_fem2d.gui.canvas import controller as tc  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402

APP = QApplication.instance() or QApplication([])


class _Window:
    def __enter__(self):
        self._recent = recent_kept()
        self._recent.__enter__()
        self.w = MainWindow()
        self.w.resize(900, 700)
        self.w.show()
        self.w.act_new()
        return self.w

    def __exit__(self, *exc):
        self.w.confirm_discard = lambda: True
        self.w.close()
        self._recent.__exit__(*exc)


def _square(w, side=10.0):
    w.tools.start(tc.DRAW, md.EXTERNAL)
    for p in ((0, 0), (side, 0), (side, side), (0, side)):
        w.tools.clicked(*p, tc.Qt.MouseButton.LeftButton)
    w.canvas_menu(0.3, 0.3).actions()[0].trigger()      # Finish
    w.view.zoom_all()
    APP.processEvents()


class TestTheSnapToggles:
    def test_snap_takes_a_point_to_the_vertex_and_off_leaves_it(self):
        with _Window() as w:
            _square(w)
            bar = w.statusBar()
            w.tools.start(tc.DRAW, md.MATERIAL)
            near = 3.0 / w.view.pixels_per_unit()
            bar.snap.setChecked(True)
            assert w.tools.snapped(10.0 + near, 10.0 - near) == (10.0, 10.0)
            bar.snap.setChecked(False)
            assert not w.tools.snap.settings.snap
            assert w.tools.snapped(10.0 + near, 10.0 - near) == (10.0 + near, 10.0 - near)

    def test_ortho_squares_the_point_to_the_last_vertex(self):
        with _Window() as w:
            bar = w.statusBar()
            bar.snap.setChecked(False)
            w.tools.start(tc.DRAW, md.EXTERNAL)
            w.tools.clicked(0.0, 0.0, tc.Qt.MouseButton.LeftButton)
            assert w.tools.snapped(10.0, 0.37) == (10.0, 0.37)
            bar.ortho.setChecked(True)
            assert w.tools.snap.settings.ortho
            assert w.tools.snapped(10.0, 0.37) == (10.0, 0.0)
            bar.ortho.setChecked(False)
            assert w.tools.snapped(10.0, 0.37) == (10.0, 0.37)

    def test_osnap_and_the_keys(self):
        with _Window() as w:
            bar = w.statusBar()
            assert not w.tools.snap.settings.osnap and not bar.osnap.isChecked()
            f8, f3, _general = w._snap_keys
            f3.activated.emit()
            assert bar.osnap.isChecked() and w.tools.snap.settings.osnap
            f8.activated.emit()
            assert bar.ortho.isChecked() and w.tools.snap.settings.ortho
            f8.activated.emit()
            assert not w.tools.snap.settings.ortho
            assert f8.key().toString() == "F8" and f3.key().toString() == "F3"

    def test_grid_is_one_state(self):
        with _Window() as w:
            bar, act = w.statusBar(), w.actions_by_key["show_grid"]
            assert bar.grid.isChecked() and act.isChecked() and w.view.show_grid
            bar.grid.setChecked(False)
            assert not act.isChecked() and not w.view.show_grid
            act.trigger()
            assert bar.grid.isChecked() and w.view.show_grid


class TestTheFigure:
    def test_export_on_white_at_the_width_asked(self):
        with _Window() as w, tempfile.TemporaryDirectory() as d:
            said = w.export_image(str(Path(d) / "vacío"), 800)
            assert "nothing to export" in said and not list(Path(d).iterdir())
            _square(w)
            said = w.export_image(str(Path(d) / "modelo ñ"), 800)
            image = QImage(str(Path(d) / "modelo ñ.png"))
            assert not image.isNull() and image.width() == 800 and "800" in said
            assert image.pixelColor(0, 0).name() == "#ffffff"

    def test_the_legend_goes_at_the_right(self):
        scene = QGraphicsScene()
        scene.addRect(0, 0, 100, 50)
        legend = QLabel("legend")
        legend.resize(80, 200)
        image = figures.scene_image(scene, 400, legend)
        rect = scene.itemsBoundingRect()                  # the pen's half width around it
        assert image.height() == round(400 * rect.height() / rect.width())
        assert image.width() == 400 + 80                  # the legend at the right
        assert figures.scene_image(QGraphicsScene(), 400) is None

    def test_copy_and_the_menus(self):
        with _Window() as w:
            _square(w)
            QApplication.clipboard().clear()
            assert "clipboard" in w.act_copy_image()
            assert not QApplication.clipboard().pixmap().isNull()
            assert "export_image" in menus.MENUS["File"] and "copy_image" in menus.MENUS["Edit"]
            from ogr_fem2d.gui.interpret.window import INTERPRET_MENUS
            results = dict(INTERPRET_MENUS)["Results"]
            assert "export_image" in results and "copy_image" in results


def _texts(menu):
    return [a.text() for a in menu.actions() if not a.isSeparator()]


class TestTheContextMenus:
    def test_a_vertex_before_a_segment(self):
        with _Window() as w:
            _square(w)
            texts = _texts(w.canvas_menu(10.0, 0.0))
            assert texts[:2] == ["Move Vertex", "Delete Vertex"] and "Restrain X" in texts
            seg = _texts(w.canvas_menu(5.0, 0.0))
            assert "Insert Vertex" in seg and "Delete Boundary" in seg
            assert "Move Vertex" not in seg

    def test_a_restraint_on_the_segment_picked(self):
        with _Window() as w:
            _square(w)
            menu = w.canvas_menu(5.0, 0.0)
            next(a for a in menu.actions() if a.text() == "Restrain X, Y").trigger()
            c = w.session.model.conditions
            assert len(c) == 1 and c[0].kind == md.XY
            assert {c[0].span.start, c[0].span.end} == {(0.0, 0.0), (10.0, 0.0)}

    def test_a_vertex_inserted_where_clicked_and_a_boundary_deleted(self):
        with _Window() as w:
            _square(w)
            menu = w.canvas_menu(4.0, 0.0)
            next(a for a in menu.actions() if a.text() == "Insert Vertex").trigger()
            assert (4.0, 0.0) in w.session.model.boundaries[0].vertices
            menu = w.canvas_menu(10.0, 5.0)
            next(a for a in menu.actions() if a.text() == "Delete Boundary").trigger()
            assert w.session.model.boundaries == ()

    def test_an_action_with_a_dialog_is_done_on_the_object(self):
        with _Window() as w:
            _square(w)
            w._on_object(lambda: w.tools.start_place({"op": "condition_set", "kind": md.Y}),
                         vertex=(10.0, 10.0))
            assert w.tools.mode == tc.NONE
            assert [c.kind for c in w.session.model.conditions] == [md.Y]

    def test_while_drawing_and_on_nothing(self):
        with _Window() as w:
            w.tools.start(tc.DRAW, md.EXTERNAL)
            for p in ((0, 0), (5, 0), (5, 5)):
                w.tools.clicked(*p, tc.Qt.MouseButton.LeftButton)
            texts = _texts(w.canvas_menu(1.0, 1.0))
            assert texts == ["Finish Boundary", "Undo the Last Vertex", "Arc", "Cancel"]
            w.canvas_menu(1.0, 1.0).actions()[1].trigger()
            assert len(w.tools.drawing.vertices) == 2
            w.canvas_menu(1.0, 1.0).actions()[-1].trigger()
            assert w.tools.mode == tc.NONE and w.session.model.boundaries == ()
            assert _texts(w.canvas_menu(50.0, 50.0)) == ["Zoom All", "Grid", "Mesh"]


class TestOneQuery:
    def test_found_shown_copied_and_deleted_alone(self):
        with _Window() as w:
            win = w.interpret_window
            win.view.pixels_per_unit = lambda: 100.0      # 8 pixels = 0.08 m
            win.view.queries = [[(0.0, 0.0), (10.0, 0.0)], [(0.0, 5.0), (10.0, 5.0)]]

            class _Fake:
                closed = False
                drawn = win.view.queries[1]

                def close(self):
                    self.closed = True

                def copy_values(self):
                    return "x\n"
            fake = _Fake()
            win.query_windows.append(fake)
            assert win.query_at(5.0, 5.0) == 1 and win.query_at(5.0, 2.5) is None
            menu = win.query_menu(5.0, 5.0)
            assert _texts(menu) == ["Show the Query", "Copy the Query's Values",
                                    "Delete This Query"]
            menu.actions()[-1].trigger()
            assert win.view.queries == [[(0.0, 0.0), (10.0, 0.0)]] and fake.closed
            assert fake not in win.query_windows
            win.pick("delete")
            win._clicked(3.0, 0.0, tc.Qt.MouseButton.LeftButton)
            assert win.view.queries == [] and win.picking is None


class TestToolbarAndRuler:
    def test_the_toolbar(self):
        with _Window() as w:
            acts = [a for a in w.toolbar.actions() if not a.isSeparator()]
            assert len(acts) >= 30
            in_menus = {k for keys in menus.MENUS.values() for k in keys}
            by_action = {id(a): k for k, a in w.actions_by_key.items()}
            for a in acts:
                assert a.property("ogr_icon_key") and by_action[id(a)] in in_menus
            w.actions_by_key["show_toolbar"].trigger()
            assert w.toolbar.isHidden()

    def test_the_rulers(self):
        with _Window() as w:
            _square(w, 40.0)
            assert not w.view.show_ruler
            w.actions_by_key["show_ruler"].trigger()
            assert w.view.show_ruler
            xs, ys = w.view.ruler_ticks()
            assert len(xs) >= 2 and len(ys) >= 2
            step = w.view.grid_step()
            assert abs((xs[1][1] - xs[0][1]) - step) < 1e-9 * max(step, 1.0)
            w.view.viewport().repaint()


class TestSeveralWindows:
    """v0.0.151 (spec 037, part B; D8): File > New Window opens another
    window with a model of its own, and Window > Open Windows lists them."""

    def test_two_windows_two_models(self):
        from ogr_fem2d.gui import main_window as mw
        with _Window() as w:
            other = w.act_new_window()
            try:
                assert other is not w and other.session is not w.session
                assert other in mw.MainWindow.open_windows() and w in mw.MainWindow.open_windows()
                other.act_new()
                _square(other)
                assert w.session.model.boundaries == () and other.session.model.boundaries
                w.fill_windows()
                names = [a.text() for a in w.windows_menu.actions()]
                assert len(names) >= 2
                assert [a.isChecked() for a in w.windows_menu.actions()].count(True) == 1
            finally:
                other.confirm_discard = lambda: True
                other.close()
                APP.processEvents()
            assert other not in mw._OPEN

    def test_in_the_menus(self):
        assert menus.MENUS["File"][:3] == ("new", "new_window", "open")
        assert menus.WINDOWS in menus.MENUS["Window"]


#: OGR Slip2D's keys of the actions both programs have (its main_window.py,
#: v0.1.570, read on 2026-12-15), by this program's action keys
SLIP2D_KEYS = {
    "new": "Ctrl+N", "open": "Ctrl+O", "save": "Ctrl+S", "save_as": "Ctrl+Shift+S",
    "exit": "Ctrl+Q", "undo": "Ctrl+Z", "redo": "Ctrl+Y", "zoom_all": "F2", "zoom_in": "F5",
    "zoom_out": "F4", "show_grid": "F7", "help": "F1", "project_settings": "Ctrl+J",
    "compute": "Ctrl+T", "report": "Ctrl+I", "add_external": "Ctrl+1", "add_material": "Ctrl+2",
    "water_table_add": "Ctrl+3", "piezo_add": "Ctrl+5", "add_tension_crack": "Ctrl+6",
}


class TestTheKeys:
    """v0.0.151 (spec 037, part B; D6, decided by the owner): Slip2D's keys
    where the action is the same; F9 and F10 stay; no key twice."""

    def test_the_window_is_the_table(self):
        with _Window() as w:
            for key, act in w.actions_by_key.items():
                got = tuple(s.toString() for s in act.shortcuts())
                assert got == menus.SHORTCUTS.get(key, ()), (key, got)

    def test_slip2d_s_where_the_action_is_the_same(self):
        for key, slip in SLIP2D_KEYS.items():
            assert slip in menus.SHORTCUTS[key], (key, slip)
        assert menus.SHORTCUTS["compute"][0] == "F9" and menus.SHORTCUTS["interpret"] == ("F10",)
        # Ctrl+A no longer assigns (spec 006): it selects everything, as everywhere
        assert [k for k, keys in menus.SHORTCUTS.items() if "Ctrl+A" in keys] == ["select_all"]

    def test_no_key_twice(self):
        with _Window() as w:
            keys = [s.toString() for a in w.actions_by_key.values() for s in a.shortcuts()]
            keys += [sc.key().toString() for sc in w._snap_keys]
            assert len(keys) == len(set(keys)), sorted(k for k in keys if keys.count(k) > 1)

    def test_the_general_snap_key(self):
        with _Window() as w:
            sc = next(s for s in w._snap_keys if s.key().toString() == menus.SNAP_KEY)
            on = w.tools.snap.settings.snap
            sc.activated.emit()
            assert w.tools.snap.settings.snap is (not on)


# ------------------------------------------------------------------ part C (v0.0.152)
class TestTheEditsOfTheModel:
    """v0.0.152 (spec 037, part C; D10): rotate, scale, copy and the vertices
    written again, as the exact transformation of the vertices (identity)."""

    def _m(self):
        from ogr_fem2d.model import edit as ed
        m = ed.add_boundary(md.Model(), md.EXTERNAL, [(0, 0), (10, 0), (10, 10), (0, 10)])
        return ed, m

    def test_rotate_a_right_angle_exactly(self):
        ed, m = self._m()
        r = ed.rotate_boundary(m, "ext1", (0.0, 0.0), 90.0).boundaries[0]
        assert r.vertices == ((0.0, 0.0), (0.0, 10.0), (-10.0, 10.0), (-10.0, 0.0))
        import math
        r = ed.rotate_boundary(m, "ext1", (5.0, 5.0), 30.0).boundaries[0]
        for (x, y), (x0, y0) in zip(r.vertices, m.boundaries[0].vertices):
            assert abs(math.hypot(x - 5, y - 5) - math.hypot(x0 - 5, y0 - 5)) < 1e-12

    def test_scale_and_the_arcs(self):
        ed, m = self._m()
        s = ed.scale_boundary(m, "ext1", (0.0, 0.0), 2.0, 0.5).boundaries[0]
        assert s.vertices == ((0.0, 0.0), (20.0, 0.0), (20.0, 5.0), (0.0, 5.0))
        arc = ed.set_arc(m, "ext1", 0, (5.0, 2.0))
        try:
            ed.scale_boundary(arc, "ext1", (0.0, 0.0), 2.0, 0.5)
        except md.ModelError as err:
            assert "uniform" in str(err)
        else:
            raise AssertionError("a non-uniform scale of an arc was accepted")
        u = ed.scale_boundary(arc, "ext1", (0.0, 0.0), 2.0).boundaries[0]
        assert u.attr(0).arc == (10.0, 4.0)

    def test_copy_and_the_vertices_written_again(self):
        ed, m = self._m()
        c, new = ed.copy_boundary(m, "ext1", 20.0, 0.0)
        assert new == "ext2" and c.boundary(new).vertices[0] == (20.0, 0.0)
        v = ed.set_vertices(m, "ext1", [(0, 0), (12, 0), (12, 10), (0, 10)]).boundaries[0]
        assert v.vertices[1] == (12.0, 0.0)
        five = ed.set_vertices(m, "ext1", [(0, 0), (5, -1), (10, 0), (10, 10), (0, 10)])
        assert len(five.boundaries[0].vertices) == 5


class TestTheSelection:
    def test_a_click_a_window_and_the_filter(self):
        with _Window() as w:
            _square(w)
            w.tools.start(tc.DRAW, md.MATERIAL)
            for p in ((0, 5), (10, 5)):
                w.tools.clicked(*p, tc.Qt.MouseButton.LeftButton)
            w.canvas_menu(0.3, 0.3).actions()[0].trigger()
            ext, mat = (b.id for b in w.session.model.boundaries)
            w.tools.pressed(5.0, 0.0)
            w.tools.released(5.0, 0.0)
            assert w.selection == [ext] and w.view.selection_items
            w.select([mat], add=True)
            assert w.selection == [ext, mat]
            w.select([ext], add=True)                         # Shift on it: taken away
            assert w.selection == [mat]
            w.tools.pressed(20.0, 20.0)
            w.tools.released(20.0, 20.0)                      # a click on nothing
            assert w.selection == []
            w.tools.pressed(-1.0, 4.0)                        # a window round the material line
            w.tools.released(11.0, 6.0)
            assert w.selection == [mat]
            w.selection_kinds = {md.EXTERNAL}
            w.act_select_all()
            assert w.selection == [ext]

    def test_a_vertex_dragged_is_one_step(self):
        with _Window() as w:
            _square(w)
            w.statusBar().snap.setChecked(False)
            steps = len(w.session.history()[0])
            w.tools.pressed(10.0, 10.0)
            w.tools.dragging_to(12.0, 13.0)
            assert w.view.drag_item is not None
            w.tools.released(12.0, 13.0)
            assert (12.0, 13.0) in w.session.model.boundaries[0].vertices
            assert len(w.session.history()[0]) == steps + 1 and w.view.drag_item is None

    def test_the_actions_on_the_selection(self):
        with _Window() as w:
            _square(w, 40.0)
            w._do("boundary_add", type=md.EXCAVATION,
                  points_xy=[[5, 5], [8, 5], [8, 8], [5, 8]], closed=True)
            exc = w.session.model.boundaries[-1].id
            act = w.actions_by_key["move_boundary"]
            assert not act.isEnabled()
            w.select([exc])
            assert act.isEnabled()

            class _D:
                def __init__(self, **values):
                    self.values = values

                def exec(self):
                    return True
            w.offset_dialog = lambda copy: _D(dx=15.0, dy=0.0)
            w.act_move_boundary(True)                         # copy
            m = w.session.model
            copy = m.boundaries[-1]
            assert len(m.boundaries) == 3 and w.selection == [copy.id]
            assert copy.kind == md.EXCAVATION and copy.vertices[0] == (20.0, 5.0)
            w.rotate_dialog = lambda: _D(angle=90.0, px=21.5, py=6.5)
            w.act_rotate_boundary()
            assert set(w.session.model.boundary(copy.id).vertices) == {
                (23.0, 5.0), (23.0, 8.0), (20.0, 8.0), (20.0, 5.0)}
            w.delete_selected()
            assert len(w.session.model.boundaries) == 2 and w.selection == []
            assert w.tools.key(tc.Qt.Key.Key_Delete) is False   # nothing selected: not the tool's


class TestTheDialogs:
    def test_scale_edit_coordinates_and_filter(self):
        from ogr_fem2d.gui.dialogs import boundary_edit as be
        d = be.ScaleDialog((1.0, 2.0))
        d.edits["sx"].setText("3")
        d._accept()
        assert d.values["sx"] == d.values["sy"] == 3.0 and d.values["px"] == 1.0
        d = be.ScaleDialog((0.0, 0.0))
        d.edits["sx"].setText("3,5")                          # a comma is not a number (006, D12)
        d._accept()
        assert not d.values and "Not a number" in d.error.text()
        e = be.EditCoordinatesDialog([(0.0, 0.0), (1.0, 0.0)])
        assert e.paste("0\t0\n4;0\n4 3\n") == 3
        e._accept()
        assert e.result_points == [(0.0, 0.0), (4.0, 0.0), (4.0, 3.0)]
        f = be.SelectionFilterDialog({md.EXTERNAL})
        assert f.allowed() == {md.EXTERNAL}
        f.boxes[md.MATERIAL].setChecked(True)
        assert f.allowed() == {md.EXTERNAL, md.MATERIAL}
