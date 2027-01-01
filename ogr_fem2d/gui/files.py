# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The windows that ask for a file (spec 040, D39; I-10): all of them open in
the folder last used with this model, or in the model's; without a model
saved, in the last one used, or in the user's documents. Until v0.0.207
they opened where the program was started. No other module asks for a file.

The folder is kept by the window of the model, for as long as it is open:
it is not written anywhere.

Author: Samuel Sáez López
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import QStandardPaths
from PySide6.QtWidgets import QFileDialog


def _main(parent):
    from .help.context import main_of
    return main_of(parent)


def _model_path(main) -> Optional[Path]:
    path = None if main is None else main.session.path
    return None if path is None else Path(path)


def folder(parent) -> str:
    """Where a window of ``parent``'s opens."""
    main = _main(parent)
    model, used, last = _model_path(main), getattr(main, "folders_used", {}), None
    last = used.get(str(model)) or (None if model is None else str(model.parent)) \
        or used.get("")
    if last and Path(last).is_dir():
        return last
    return QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)


def used(parent, path: str) -> None:
    """``path`` was chosen: the next window opens in its folder."""
    main = _main(parent)
    if main is None or not path:
        return
    p = Path(path)
    where = str(p if p.is_dir() else p.parent)
    main.folders_used[str(_model_path(main))] = main.folders_used[""] = where


def ask_open(parent, title: str, filters: str) -> Optional[str]:
    """A file that exists, or None if cancelled."""
    path, _f = QFileDialog.getOpenFileName(parent, title, folder(parent), filters)
    used(parent, path)
    return path or None


def ask_save(parent, title: str, filters: str) -> Optional[str]:
    """Where to write a file, or None if cancelled."""
    path, _f = QFileDialog.getSaveFileName(parent, title, folder(parent), filters)
    used(parent, path)
    return path or None


def ask_folder(parent, title: str) -> Optional[str]:
    """A folder, or None if cancelled."""
    path = QFileDialog.getExistingDirectory(parent, title, folder(parent))
    used(parent, path)
    return path or None
