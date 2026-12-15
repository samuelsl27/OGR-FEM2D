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
            f8, f3 = w._snap_keys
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
