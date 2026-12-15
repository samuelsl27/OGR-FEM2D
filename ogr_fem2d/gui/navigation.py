# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Navigating, measuring and the display options (spec 037, D15 and D16), the
same in the model's window and in the interpretation: the actions are made
here for both, over their canvas (``ModelView``, whose modes they are).

* **Zoom Window**: a window dragged is fitted; a click zooms in about it.
* **Pan**: the left button moves the view until Esc or a right click (the
  middle button always does).
* **Zoom to Limits**: four numbers, in the units shown.
* **Previous Stage, Next Stage** (Page Up, Page Down): the stage shown.
* **Measure**: two clicks; the distance, its components and the angle from
  the x axis, on the status bar, in the units shown, with the decimals of
  the display options.
* **Display Options**: ``gui.display``, kept on this machine and applied at
  once to every window open.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QApplication
from ogr_ui.i18n import tr

from . import display as dsp
from . import menus, units

#: the actions made here, their texts, and the menus they go in
ACTIONS = (("zoom_window", "Zoom Window"), ("pan", "Pan"), ("limits", "Zoom to Limits..."),
           ("previous_stage", "Previous Stage"), ("next_stage", "Next Stage"),
           ("measure", "Measure"), ("display_options", "Display Options..."))


def preferences():
    from .main_window import PREFERENCES
    return PREFERENCES


def build(window) -> None:
    """Make the actions of ``window`` (one with ``view``, ``stage_tabs`` and
    ``_actions``), with the keys of ``menus.SHORTCUTS``."""
    view = window.view
    slots = {"zoom_window": lambda: view.set_nav_mode(view.ZOOM_WINDOW),
             "pan": lambda on: view.set_nav_mode(view.PAN if on else None),
             "limits": lambda: act_limits(window),
             "previous_stage": lambda: step_stage(window, -1),
             "next_stage": lambda: step_stage(window, 1),
             "measure": lambda on: view.set_nav_mode(view.MEASURE if on else None),
             "display_options": lambda: act_display_options(window)}
    for key, text in ACTIONS:
        act = QAction(tr(text), window)
        if key in ("pan", "measure"):
            act.setCheckable(True)
            act.toggled.connect(slots[key])
        else:
            act.triggered.connect(slots[key])
        act.setShortcuts([QKeySequence(k) for k in menus.SHORTCUTS.get(key, ())])
        window._actions[key] = act

    def changed(mode):
        for key, own in (("pan", view.PAN), ("measure", view.MEASURE)):
            act = window._actions[key]
            act.blockSignals(True)
            act.setChecked(mode == own)
            act.blockSignals(False)
    view.nav_changed.connect(changed)
    view.measured.connect(lambda *p: window.statusBar().showMessage(
        measure_text(window.view.model, *p, view.display.decimals), 30000))
    view.display = dsp.load(preferences())


def step_stage(window, by: int) -> None:
    tabs = window.stage_tabs
    if tabs.count():
        tabs.setCurrentIndex(min(max(tabs.currentIndex() + by, 0), tabs.count() - 1))


def measure_text(m, x0: float, y0: float, x1: float, y1: float, decimals: int = 3) -> str:
    """What a measure from (x0, y0) to (x1, y1) says: the Euclidean
    distance, dx, dy and the angle from the x axis (counter-clockwise)."""
    (a, b), (c, d) = units.to_user(m, (x0, y0)), units.to_user(m, (x1, y1))
    dx, dy = c - a, d - b
    f = lambda v: f"{v:.{decimals}f}"
    return tr("Distance %s %s; dx %s, dy %s; angle %s° from the x axis") % (
        f(math.hypot(dx, dy)), units.length_label(m), f(dx), f(dy),
        f(math.degrees(math.atan2(dy, dx))))


def visible_box(view) -> tuple:
    r = view.mapToScene(view.viewport().rect()).boundingRect()
    return r.left(), r.top(), r.right(), r.bottom()


def limits_dialog(window):
    from .dialogs.display_options import LimitsDialog
    m = window.view.model
    x0, y0, x1, y1 = visible_box(window.view)
    (a, b), (c, d) = units.to_user(m, (x0, y0)), units.to_user(m, (x1, y1))
    return LimitsDialog((a, b, c, d), units.length_label(m), window)


def act_limits(window) -> None:
    dlg = window.limits_dialog() if hasattr(window, "limits_dialog") else limits_dialog(window)
    if dlg.exec():
        v, m = dlg.values, window.view.model
        x0, y0 = units.from_user(m, (v["x0"], v["y0"]))
        x1, y1 = units.from_user(m, (v["x1"], v["y1"]))
        window.view.show_extent(x0, y0, x1, y1)


def display_dialog(window):
    from .dialogs.display_options import DisplayOptionsDialog
    return DisplayOptionsDialog(window.view.display, window)


def act_display_options(window) -> None:
    dlg = window.display_dialog() if hasattr(window, "display_dialog") else display_dialog(window)
    if dlg.exec():
        apply(dlg.options())


def apply(options: dsp.DisplayOptions) -> None:
    """Keep ``options`` and draw every window open with them."""
    from .canvas.view import ModelView
    dsp.save(preferences(), options)
    for w in QApplication.topLevelWidgets():
        view = getattr(w, "view", None)
        if isinstance(view, ModelView):
            view.set_display(options)
