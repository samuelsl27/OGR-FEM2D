# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.28 (spec 009, T16; RF-9, D12) — the areas of the strength reduction on
the canvas: drawn, a vertex moved, deleted, from the Analysis menu.

Invariants protected:

* **an area drawn reaches the model by its operation** (``ssr_area_set``),
  one step to undo, of the kind of the action; of straight sides only (an
  arc is refused, saying so), closed by its first vertex or by Enter;
* **a vertex moved, and an area deleted** by a click on it or inside it,
  each by its operation and undone;
* **one kind per model**: with areas of one kind, the action of the other is
  disabled and says why; with none, moving and deleting are disabled and
  say how to add one;
* **the kind is seen**: each area drawn on the canvas with the pen and the
  hatch of its kind, and its tooltip says what it does;
* the actions in the Analysis menu, in Spanish too, mapped to their
  operations (rules 2 and 3; D13).
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from ogr_ui import i18n as ui_i18n  # noqa: E402

import _models  # noqa: E402
from _settings import recent_kept  # noqa: E402
from ogr_fem2d.gui import inventory, menus  # noqa: E402
from ogr_fem2d.gui.canvas import controller as tc  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import ogr_file  # noqa: E402

APP = QApplication.instance() or QApplication([])
SQUARE = ((2.0, 2.0), (6.0, 2.0), (6.0, 6.0), (2.0, 6.0))
KEYS = ("ssr_area_search", "ssr_area_exclusion", "ssr_area_move", "ssr_area_delete")


class _Open:
    def __enter__(self):
        self._recent = recent_kept()
        self._recent.__enter__()
        self.dir = tempfile.TemporaryDirectory()
        path = Path(self.dir.name) / "modelo.ogrfem2d"
        ogr_file.write(_models.tunnel(), path)
        self.w = MainWindow()
        self.w.open_path(str(path))
        return self

    def __exit__(self, *exc):
        self.w.confirm_discard = lambda: True
        self.w.close()
        self.dir.cleanup()
        self._recent.__exit__(*exc)

    @property
    def areas(self):
        return self.w.session.model.ssr_areas

    def draw(self, key, points, close_by_enter=True):
        self.w.actions_by_key[key].trigger()
        for p in points:
            self.w.tools.typed_point(*p)
        if close_by_enter:
            self.w.tools.key(Qt.Key.Key_Return)

    def status(self) -> str:
        return self.w.statusBar().currentMessage()


class TestDrawing:
    def test_an_area_of_each_kind(self):
        with _Open() as o:
            o.draw("ssr_area_search", SQUARE)
            (a,) = o.areas
            assert (a.kind, a.vertices) == (md.SSR_SEARCH, SQUARE)
            assert o.w.session.history()[0] == ["Strength reduction area"]
            o.w.act_undo()
            assert o.areas == ()
            o.draw("ssr_area_exclusion", SQUARE + (SQUARE[0],), close_by_enter=False)
            (a,) = o.areas
            assert a.kind == md.SSR_EXCLUSION and a.vertices == SQUARE

    def test_no_arcs_and_three_vertices(self):
        with _Open() as o:
            o.w.actions_by_key["ssr_area_search"].trigger()
            o.w.tools.typed_point(2.0, 2.0)
            o.w.tools.start_arc()
            assert "no arcs" in o.status()
            o.w.tools.typed_point(6.0, 2.0)
            o.w.tools.key(Qt.Key.Key_Return)
            assert "three vertices" in o.status() and o.areas == ()


class TestEditing:
    def test_a_vertex_moved_and_an_area_deleted(self):
        with _Open() as o:
            o.draw("ssr_area_search", SQUARE)
            o.w.actions_by_key["ssr_area_move"].trigger()
            assert o.w.tools.mode == tc.MOVE_AREA_VERTEX
            o.w.tools.clicked(6.0, 6.0, Qt.MouseButton.LeftButton)
            o.w.tools.typed_point(7.0, 7.0)
            assert o.areas[0].vertices[2] == (7.0, 7.0)
            o.w.actions_by_key["ssr_area_delete"].trigger()
            o.w.tools.clicked(-8.0, -8.0, Qt.MouseButton.LeftButton)
            assert "No area" in o.status() and len(o.areas) == 1
            o.w.tools.clicked(3.0, 3.0, Qt.MouseButton.LeftButton)       # inside it
            assert o.areas == ()
            assert o.w.session.history()[0][-2:] == ["Strength reduction area",
                                                     "Delete strength reduction area"]
            o.w.act_undo()
            assert len(o.areas) == 1


class TestTheActions:
    def test_one_kind_per_model(self):
        with _Open() as o:
            acts = o.w.actions_by_key
            assert acts["ssr_area_search"].isEnabled() and acts["ssr_area_exclusion"].isEnabled()
            for key in ("ssr_area_move", "ssr_area_delete"):
                assert not acts[key].isEnabled() and "no areas" in acts[key].statusTip()
            o.draw("ssr_area_search", SQUARE)
            assert not acts["ssr_area_exclusion"].isEnabled()
            assert "one kind" in acts["ssr_area_exclusion"].statusTip()
            assert acts["ssr_area_search"].isEnabled() and acts["ssr_area_delete"].isEnabled()

    def test_the_kind_is_seen(self):
        with _Open() as o:
            o.draw("ssr_area_search", SQUARE)
            item = o.w.view.ssr_area_items["a1"]
            assert item.data(0) == ("ssr_area", "a1", md.SSR_SEARCH)
            assert item.brush().style() == Qt.BrushStyle.BDiagPattern
            assert "Area of search" in item.toolTip()
            search_colour = item.pen().color().name()
            o.w.act_undo()
            o.draw("ssr_area_exclusion", SQUARE)
            item = o.w.view.ssr_area_items["a1"]
            assert item.brush().style() == Qt.BrushStyle.DiagCrossPattern
            assert item.pen().color().name() != search_colour

    def test_in_the_menu_in_spanish(self):
        entries = menus.MENUS["Analysis"]
        assert all(k in entries for k in KEYS)
        assert [inventory.MAPPED[k] for k in KEYS] == ["ssr_area_set"] * 3 + ["ssr_area_delete"]
        try:
            ui_i18n.set_language("es")
            w = MainWindow()
            w.act_new()
            assert [w.actions_by_key[k].text() for k in KEYS] == [
                "Añadir área de búsqueda", "Añadir área de exclusión",
                "Mover vértice de un área", "Borrar área"]
            assert all(w.actions_by_key[k] in w._menus["Analysis"].actions() for k in KEYS)
        finally:
            ui_i18n.set_language("en")
            w.confirm_discard = lambda: True
            w.close()
