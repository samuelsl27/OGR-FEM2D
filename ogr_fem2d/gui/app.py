# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
Starting the interface (spec 006, T20): the application, the theme and the
language kept on this machine, the guards of the suite, and the window.

    python -m ogr_fem2d            # the window
    python -m ogr_fem2d modelo.ogrfem2d

Author: Samuel Sáez López
"""
from __future__ import annotations

import sys


def application():
    """The QApplication, made once, with the language and the theme saved
    (light and the system's language the first time)."""
    from PySide6.QtWidgets import QApplication
    from ogr_ui import button_floor, qt_catalog, wheel_guard
    from ogr_ui.i18n import available_languages, set_language
    from ogr_ui.themes import apply_theme

    from .main_window import PREFERENCES
    app = QApplication.instance() or QApplication(sys.argv[:1])
    lang = PREFERENCES.saved_language()
    if lang in available_languages():
        set_language(lang)
        qt_catalog.install_qt_translator(app, lang)   # Qt's own Yes, No, Save
    apply_theme(app, PREFERENCES.saved_theme() or "light")
    app.setWindowIcon(app_icon())                    # spec 032, D20: the program's icon
    wheel_guard.install(app)
    # a long preparation is cancelled at the checkpoints of its loops (spec 040, D20)
    from ogr_core import progress
    from ogr_ui import background
    background.install_progress(progress.watching, progress.phase)
    button_floor.install(app)
    return app


def icon_folder():
    """The folder of the program's icon (spec 032, D20): in the package, or
    inside the frozen program."""
    from pathlib import Path
    return Path(__file__).resolve().parent / "resources" / "app"


def app_icon():
    """The icon of OGR FEM2D, at every size it is drawn at."""
    from PySide6.QtGui import QIcon
    icon = QIcon()
    for png in sorted(icon_folder().glob("ogr-fem2d-*.png")):
        icon.addFile(str(png))
    return icon


def warm_up() -> None:
    """Import, off the window's thread, what the first contour needs
    (v0.0.15, T32: matplotlib's contouring took 1 s to import, and the
    first drawing of a field waited for it). Only modules without Qt: no
    backend is chosen here."""
    import threading

    def load():
        import matplotlib.figure  # noqa: F401
        import matplotlib.tri  # noqa: F401
    threading.Thread(target=load, daemon=True, name="warm-up").start()


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    app = application()
    from .main_window import MainWindow
    window = MainWindow()
    if argv:
        window.open_path(argv[0])
    window.show()
    warm_up()
    return app.exec()
