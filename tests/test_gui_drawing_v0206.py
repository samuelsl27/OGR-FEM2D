# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
Drawing and picking (spec 040, part E: D23 to D27).

Each class pins one of these:

* **the keyboard** (D23): while a tool waits for a point, what is typed on
  the canvas goes to the X, Y field; Enter there, empty, finishes the
  boundary; «a» asks for an arc; Esc cancels;
* **what a click would pick** (D24) is drawn and said; a typed point picks
  the segment it is on; the wheel zooms by its notches, and a turn to the
  side zooms nothing;
* **the whole boundary** (D25): the segment that closes the turn makes the
  stretch the whole boundary, for a restraint and for a liner; the action
  Whole Boundary does it with one click; the end says how many were added;
* **by points** (D26): the boundaries selected moved, copied, turned and
  scaled, against the coordinates worked by hand, one step of undo for all;
* **the table and its CSV** (D27): out and back the same, another unit
  refused, Undo Import, and a vertex of ten digits that nobody touches does
  not move.

Author: Samuel Sáez López
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PySide6.QtCore import QPoint, QPointF, Qt  # noqa: E402
from PySide6.QtGui import QWheelEvent  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

import test_gui_interfaces_v0061 as ti  # noqa: E402
from ogr_fem2d.gui.canvas import controller as tc  # noqa: E402
from ogr_fem2d.gui.canvas import tools as ct  # noqa: E402
from ogr_fem2d.gui.dialogs.coordinates import TableError, read_csv, write_csv  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402

APP = QApplication.instance() or QApplication([])
LEFT = Qt.MouseButton.LeftButton


class _Window:
    """A window with a square of 10 m and, inside it, one of 2 m."""

    def __enter__(self):
        self.w = ti._window()
        self.w.do("project_close", discard_changes=True)
        self.w.do("project_new")
        for kind, pts in (("external", [(0, 0), (10, 0), (10, 10), (0, 10)]),
                          ("excavation", [(4, 4), (6, 4), (6, 6), (4, 6)])):
            got = self.w.do("boundary_add", type=kind, points_xy=[list(map(float, p))
                                                                  for p in pts], closed=True)
            assert got is not None
        self.w.view.zoom_all()
        m = self.w.session.model
        self.ext, self.hole = (next(b.id for b in m.boundaries if b.kind == k)
                               for k in ("external", "excavation"))
        return self

    def __exit__(self, *exc):
        ti._close(self.w)

    @property
    def m(self):
        return self.w.session.model

    def steps(self):
        return self.w.session.history()[0]

    def typed(self, text, enter=True):
        """``text`` typed in the X, Y field, and Enter."""
        field = self.w.statusBar().coord_input
        QTest.keyClicks(field, text)
        if enter:
            QTest.keyClick(field, Qt.Key.Key_Return)

    def said(self):
        return self.w.statusBar().currentMessage()


def _vertices(o, bid):
    return [tuple(round(c, 9) for c in v) for v in o.m.boundary(bid).vertices]


class TestTheKeyboard:
    def test_typed_on_the_canvas_goes_to_the_field(self):
        with _Window() as o:
            o.w.tools.start(tc.DRAW, "material")
            QTest.keyClicks(o.w.view, "1")
            assert o.w.statusBar().coord_input.text() == "1"
            o.w.statusBar().coord_input.clear()
            o.w.tools.cancel()
            QTest.keyClicks(o.w.view, "1")                  # no tool: nowhere
            assert o.w.statusBar().coord_input.text() == ""

    def test_drawn_without_the_mouse(self):
        with _Window() as o:
            o.w.tools.start(tc.DRAW, "material")
            n = len(o.m.boundaries)
            for text in ("0, 2", "@10, 0"):
                o.typed(text)
            o.typed("")                                     # Enter with nothing: finished
            assert o.w.tools.mode == tc.NONE
            assert len(o.m.boundaries) == n + 1
            assert _vertices(o, o.m.boundaries[-1].id) == [(0.0, 2.0), (10.0, 2.0)]

    def test_an_arc_asked_in_the_field_and_backspace_and_esc(self):
        with _Window() as o:
            o.w.tools.start(tc.DRAW, "material")
            o.typed("0, 2")
            o.typed("a")
            assert o.w.tools.drawing.arc_mode
            field = o.w.statusBar().coord_input
            QTest.keyClick(field, Qt.Key.Key_Backspace)     # the arc taken back
            assert not o.w.tools.drawing.arc_mode and len(o.w.tools.drawing.vertices) == 1
            QTest.keyClick(field, Qt.Key.Key_Escape)
            assert o.w.tools.mode == tc.NONE


class TestPicking:
    def test_what_a_click_would_pick_is_shown_and_said(self):
        with _Window() as o:
            o.w.tools.start_place({"op": "condition_set", "kind": md.X})
            prompt = o.said()
            o.w.tools.moved(5.0, 0.0)
            assert o.w.view.hover_item is not None
            assert "(0, 0)" in o.said() and "(10, 0)" in o.said()
            o.w.tools.moved(10.0, 0.0)
            assert "Vertex (10, 0)" in o.said()
            o.w.tools.moved(5.0, 2.0)
            assert o.w.view.hover_item is None and o.said() == prompt
            o.w.tools.cancel()

    def test_a_typed_point_picks_its_segment(self):
        with _Window() as o:
            o.w.tools.start_place({"op": "condition_set", "kind": md.Y})
            o.typed("5, 0")
            assert [(c.span.start, c.span.end) for c in o.m.conditions] == [
                ((0.0, 0.0), (10.0, 0.0))]
            o.typed("5, 2")
            assert len(o.m.conditions) == 1 and "on no boundary" in o.said()

    def test_the_wheel_by_its_notches(self):
        with _Window() as o:
            def turned(dx, dy):
                before = o.w.view.pixels_per_unit()
                p = QPointF(50.0, 50.0)
                o.w.view.wheelEvent(QWheelEvent(
                    p, p, QPoint(0, 0), QPoint(dx, dy), Qt.MouseButton.NoButton,
                    Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False))
                return o.w.view.pixels_per_unit() / before
            one = turned(0, 120)
            assert one > 1.0
            assert abs(turned(0, 60) - one ** 0.5) < 1e-9
            assert abs(turned(0, -120) - 1.0 / one) < 1e-9
            assert turned(120, 0) == 1.0


class TestTheWholeBoundary:
    def _sides(self, o, bid):
        b = o.m.boundary(bid)
        for k in range(4):
            a, c = b.segment(k)
            yield 0.5 * (a[0] + c[0]), 0.5 * (a[1] + c[1])

    def test_a_restraint_all_around(self):
        with _Window() as o:
            o.w.tools.start_place({"op": "condition_set", "kind": md.XY})
            for x, y in self._sides(o, o.ext):
                o.w.tools.clicked(x, y, LEFT)
            assert [c.span for c in o.m.conditions] == [md.Span(o.ext)]
            o.w.tools.key(Qt.Key.Key_Escape)
            assert o.said() == "Finished: 1 added."

    def test_a_liner_all_around_and_a_click(self):
        with _Window() as o:
            got = o.w.do("liner_property_set", name="Lining",
                         components=[{"E": 3e7, "nu": 0.2, "thickness": 0.3}])
            assert got is not None
            prop = o.m.liner_properties[0].id
            o.w.tools.start_place({"op": "liner_add", "property": prop})
            for x, y in self._sides(o, o.hole):
                o.w.tools.clicked(x, y, LEFT)
            assert [ln.span for ln in o.m.liners] == [md.Span(o.hole)]
            o.w.do("liner_delete", liner=0)
            o.w.tools.start_place({"op": "liner_add", "property": prop})
            o.w.refresh_tools()
            assert o.w._actions["whole_boundary"].isEnabled()
            o.w._actions["whole_boundary"].trigger()
            o.w.tools.clicked(5.0, 4.0, LEFT)
            assert [ln.span for ln in o.m.liners] == [md.Span(o.hole)]
            menu = o.w.canvas_menu(5.0, 4.0)
            assert "Whole Boundary" in [a.text() for a in menu.actions()]
            o.w.tools.cancel()
            assert not o.w._actions["whole_boundary"].isEnabled()


class TestUndo:
    def test_an_excavation_undone_is_drawn_again(self):
        """I-26, not reproduced: the canvas follows the undo."""
        with _Window() as o:
            o.w.do("material_set", name="Soil", E=1e4, nu=0.3)
            mid = o.m.materials[0].id
            for x in (1.0, 5.0):
                assert o.w.do("material_assign", material=mid, x=x, y=x) is not None
            path = lambda: [i.brush().color().name() for i in o.w.view.region_items]  # noqa: E731
            before = path()
            assert o.w.do("region_excavate", x=5.0, y=5.0, stage=o.m.stages[0].id) is not None
            assert path() != before
            o.w.act_undo()
            assert path() == before


class TestByPoints:
    def test_moved_and_copied(self):
        with _Window() as o:
            o.w.select([o.hole])
            before = o.steps()
            o.w.tools.start_transform(ct.TRANSLATE)
            o.typed("4, 4")
            o.typed("@1, 2")
            assert _vertices(o, o.hole) == [(5, 6), (7, 6), (7, 8), (5, 8)]
            assert o.steps() != before
            o.w.act_undo()
            assert _vertices(o, o.hole) == [(4, 4), (6, 4), (6, 6), (4, 6)]
            o.w.select([o.hole])
            o.w.tools.start_transform(ct.COPY)
            o.typed("4, 4")
            o.typed("1, 1")
            assert len(o.m.boundaries) == 3 and len(o.w.selection) == 1
            assert _vertices(o, o.w.selection[0]) == [(1, 1), (3, 1), (3, 3), (1, 3)]

    def test_turned_by_an_angle_and_by_a_point(self):
        quarter = [(6, 4), (6, 6), (4, 6), (4, 4)]
        with _Window() as o:
            for second in ("90", "5, 8"):
                o.w.select([o.hole])
                o.w.tools.start_transform(ct.ROTATE)
                o.typed("5, 5")
                o.typed(second)
                assert _vertices(o, o.hole) == quarter, second
                o.w.act_undo()

    def test_scaled_by_a_factor(self):
        with _Window() as o:
            o.w.select([o.hole])
            o.w.tools.start_transform(ct.SCALE)
            o.typed("4, 4")
            o.typed("0")
            assert o.w.tools.mode == tc.TRANSFORM and "above 0" in o.said()
            o.typed("1.5")
            assert _vertices(o, o.hole) == [(4, 4), (7, 4), (7, 7), (4, 7)]

    def test_several_are_one_step_or_none(self):
        with _Window() as o:
            o.w.select([o.ext, o.hole])
            o.w.tools.start_transform(ct.TRANSLATE)
            o.typed("0, 0")
            o.typed("1, 0")
            assert _vertices(o, o.ext)[0] == (1, 0) and _vertices(o, o.hole)[0] == (5, 4)
            o.w.act_undo()                                  # one
            assert _vertices(o, o.ext)[0] == (0, 0) and _vertices(o, o.hole)[0] == (4, 4)
            kept = o.m
            got, refusal = o.w.said("boundary_edit", boundary=[o.hole, "nobody"],
                                    op="translate", dx=1.0)
            assert got is None and refusal and o.m == kept
            got, refusal = o.w.said("boundary_edit", boundary=[o.hole, o.ext], op="rename",
                                    name="x")
            assert got is None and "translate" in refusal


class TestTheTable:
    def test_out_and_back(self):
        with tempfile.TemporaryDirectory() as d, _Window() as o:
            path = str(Path(d) / "contorno.csv")
            o.w.select([o.hole])
            o.w.ask_csv_path = lambda save: path
            dlg = o.w.coordinates_edit_dialog()
            dlg.export_button.click()
            assert Path(path).read_text(encoding="utf-8").splitlines() == [
                "x (m),y (m)", "4,4", "6,4", "6,6", "4,6"]
            Path(path).write_text("x (m);y (m)\n1;1\n2;1\n\n2;2.5\n", encoding="utf-8")
            dlg.import_button.click()
            assert dlg.rows() == [("1", "1"), ("2", "1"), ("2", "2.5")]
            dlg.undo_button.click()
            assert dlg.rows() == [("4", "4"), ("6", "4"), ("6", "6"), ("4", "6")]
            assert not dlg.undo_button.isEnabled()
            dlg.close()

    def test_what_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "a.csv"
            for text, word in (("x (ft),y (ft)\n1,2\n", "in ft"), ("1,2\n1,5;2\n", "Line 2"),
                               ("1,2\n3,b\n", "Line 2"), ("x,y\n", "no points")):
                path.write_text(text, encoding="utf-8")
                try:
                    read_csv(path, "m")
                except TableError as err:
                    assert word in str(err), (text, err)
                else:
                    raise AssertionError(text)
            write_csv(path, [("0.1", "2")], "ft")
            assert read_csv(path, "ft") == [("0.1", "2")]

    def test_a_vertex_untouched_does_not_move(self):
        with _Window() as o:
            o.w.do("boundary_edit", boundary=o.hole, op="move_vertex", point_xy=[6.0, 6.0],
                   to_xy=[6.123456789012345, 6.0])
            o.w.select([o.hole])
            dlg = o.w.coordinates_edit_dialog()
            dlg.table.item(0, 0).setText("4.5")
            dlg._accept()
            assert dlg.result_points[0] == (4.5, 4.0)
            assert dlg.result_points[2] == (6.123456789012345, 6.0)
