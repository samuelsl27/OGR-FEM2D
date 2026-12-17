# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.174 — the F1 of the dialogs (spec 032, D8) is one filter for the whole
application, not one per window of the model.

Found in the CI of OGR Core and in this program's (2026-12-16, Linux and
Windows): from v0.0.145 every window of the model installed a filter of its
own in the application, so every event of every object went through a call
to Python per window; the windows the tests close stay alive until the end
of the run, and with hundreds of them the first reading of the calculation's
window (test_gui_solver_v0017) took 0.3 to 0.6 s against its 0.25. Measured
here: 0.63 s with 300 windows and their filters, 5 ms with the same windows
and no filters.

Invariants protected:

* **one filter, however many windows**: every window of the model has the
  same one, a child of the application and of no window (before, each
  window had its own, and an event went through all of them);
* **F1 in a dialog goes to the window of the dialog**: with two windows, the
  help is opened by the window the dialog belongs to, not by the window made
  last (which answered before, its filter being the first asked).
"""
from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import shiboken6  # noqa: E402
from PySide6.QtCore import QEvent, Qt  # noqa: E402
from PySide6.QtGui import QKeyEvent  # noqa: E402
from PySide6.QtWidgets import QApplication, QDialog  # noqa: E402

from _settings import recent_kept  # noqa: E402
from ogr_fem2d.gui.help import context  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402

APP = QApplication.instance() or QApplication([])


class _Windows:
    """``n`` windows of the model, closed and deleted after."""

    def __init__(self, n: int):
        self.n = n

    def __enter__(self):
        self._recent = recent_kept()
        self._recent.__enter__()
        self.w = [MainWindow() for _ in range(self.n)]
        return self.w

    def __exit__(self, *exc):
        for w in self.w:
            w.confirm_discard = lambda: True
            w.close()
            shiboken6.delete(w)
        self._recent.__exit__(*exc)


class TestOneFilter:
    def test_every_window_has_the_same_one(self):
        with _Windows(3) as (a, b, c):
            assert a._f1 is b._f1 is c._f1 is context._FILTER
            assert context.install() is a._f1

    def test_it_is_the_application_s_and_no_window_s(self):
        with _Windows(3) as windows:
            # before: one per window, a child of it (and all of them installed)
            assert APP.findChildren(context.F1Filter) == [context._FILTER]
            assert all(w.findChildren(context.F1Filter) == [] for w in windows)
            assert context._FILTER.parent() is APP


class TestTheWindowOfTheDialog:
    def test_f1_in_a_dialog_is_opened_by_its_own_window(self):
        with _Windows(2) as (a, b):          # b made last: its filter was the first asked
            dlg = QDialog(a)
            dlg.show()
            QApplication.setActiveWindow(dlg)
            APP.processEvents()
            QApplication.sendEvent(dlg, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_F1,
                                                  Qt.KeyboardModifier.NoModifier))
            shown = dlg._ogr_help
            assert shown.main is a and shown.parent() is dlg and shown.key == "start"
            assert context.main_of(dlg) is a and context.main_of(b) is b
            dlg.close()
