# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
A view as a figure (spec 037, D2; spec 006, D7, approved and not built until
v0.0.150): **File > Export Image…** writes the whole scene of a canvas to a
PNG of the width asked, on white (a transparent figure pasted into a report
shows whatever is behind it); **Edit > Copy Image** puts what the canvas
shows on the clipboard. The interpretation's figure carries its legend at
its right: a contour without its scale says nothing.

As OGR Slip2D's ``_export_image`` and ``act_copy_image``, written here for
this program's scenes; proposed to OGR-GUI as a common piece (D18).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication

#: the width asked by default, and its bounds
WIDTH, MIN_WIDTH, MAX_WIDTH = 1920, 200, 12000


def scene_image(scene, width: int, legend=None) -> Optional[QImage]:
    """The whole of ``scene`` drawn ``width`` pixels wide on white, with
    ``legend`` (a widget) drawn at its right at the image's height; None
    when the scene has nothing in it."""
    rect = scene.itemsBoundingRect()
    if rect.isEmpty():
        return None
    width = max(MIN_WIDTH, min(MAX_WIDTH, int(width)))
    height = max(1, int(round(width * rect.height() / max(rect.width(), 1e-9))))
    extra = None
    if legend is not None:
        shot = legend.grab()
        if not shot.isNull() and shot.height() > 0:
            extra = shot.scaledToHeight(min(height, max(shot.height(), 1)),
                                        Qt.TransformationMode.SmoothTransformation)
    total = width + (extra.width() if extra is not None else 0)
    image = QImage(total, height, QImage.Format.Format_ARGB32)
    image.fill(QColor("white"))
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    scene.render(painter, QRectF(0, 0, width, height), rect)
    if extra is not None:
        painter.drawPixmap(width, 0, extra)
    painter.end()
    return image


def export(scene, path: str, width: int = WIDTH, legend=None) -> tuple[bool, str]:
    """Write the figure to ``path`` (``.png`` added when missing): whether
    it was written, and what to say."""
    from ogr_ui.i18n import tr
    if not str(path).lower().endswith(".png"):
        path = str(path) + ".png"
    image = scene_image(scene, width, legend)
    if image is None:
        return False, tr("There is nothing to export.")
    if not image.save(str(path)):
        return False, tr("Could not write the image %s.") % Path(path).name
    return True, tr("Image exported: %d × %d px to %s") % (image.width(), image.height(), path)


def copy(widget) -> str:
    """What ``widget`` shows, on the clipboard; what to say."""
    from ogr_ui.i18n import tr
    QApplication.clipboard().setPixmap(widget.grab())
    return tr("The image of the view is on the clipboard.")


def ask(parent) -> tuple[Optional[str], Optional[int]]:
    """The path and the width of the image, asked (None, None if cancelled)."""
    from PySide6.QtWidgets import QFileDialog, QInputDialog
    from ogr_ui.i18n import tr
    path, _f = QFileDialog.getSaveFileName(parent, tr("Export Image"), "",
                                           tr("PNG image (*.png)"))
    if not path:
        return None, None
    width, ok = QInputDialog.getInt(parent, tr("Export Image"), tr("Width in pixels:"),
                                    WIDTH, MIN_WIDTH, MAX_WIDTH)
    return (path, width) if ok else (None, None)
