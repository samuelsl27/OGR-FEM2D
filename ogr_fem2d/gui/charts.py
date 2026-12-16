# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The window of every chart of this program (spec 037, D13): the queries, the
curve of the strength reduction, the forces of the supports, the joints,
the histories, the laboratory and the statistics.

Until v0.0.154 they went through ``ogr_ui.xy_chart``: a figure in a window
that does not block, with nothing to do with it but look. Here, over the same
figure and the same non-modal window (``keep_chart``, which ``ogr_ui`` keeps):

* **matplotlib's navigation bar** (``NavigationToolbar2QT``): zoom to a
  window, pan, back and forward, the limits and the labels of the axes
  (its figure options), and saving the image;
* **the grid** on or off;
* **Save Image**, as PNG or SVG (``save``), the format by the suffix;
* **Copy Data** and **Export Data**: the series as CSV, one row per point
  (series, x, y), with a point as the decimal mark (006, D12).

The figure is drawn as ``ogr_ui.xy_chart`` drew it (its labels, its markers,
its logarithmic scale and its numbers with a point), so that nothing that a
chart said before is lost. Written here for this program and proposed to
OGR-GUI (spec 037, D18), which is not touched from here.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Optional

from PySide6.QtWidgets import (QApplication, QCheckBox, QDialog, QFileDialog, QHBoxLayout,
                               QPushButton, QVBoxLayout)
from ogr_ui.i18n import tr
from ogr_ui.xy_chart import _numbers_with_a_point, keep_chart

#: what Save Image writes, by the suffix of the file
IMAGE_SUFFIXES = (".png", ".svg")


class ChartWindow(QDialog):
    """A chart of ``series`` — ``[(label, xs, ys)]`` — that does not block."""

    def __init__(self, parent, title: str, series, xlabel: str, ylabel: str,
                 marker: str = "o", yscale: str = "linear"):
        import matplotlib
        matplotlib.use("QtAgg", force=False)
        from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
        from matplotlib.figure import Figure
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(720, 520)
        self.series = [(str(label), [float(x) for x in xs], [float(y) for y in ys])
                       for label, xs, ys in series]
        self.xlabel, self.ylabel = xlabel, ylabel
        self.figure = Figure(figsize=(6.4, 4.2), tight_layout=True)
        self.axes = self.figure.add_subplot(111)
        ax = self.axes
        for label, xs, ys in self.series:
            ax.plot(xs, ys, marker=marker, label=label)
        if yscale != "linear":
            ax.set_yscale(yscale)
        _numbers_with_a_point(ax)
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        ax.grid(True, alpha=0.3)
        if len(self.series) > 1 or self.series and self.series[0][0]:
            ax.legend(fontsize=8)
        lay = QVBoxLayout(self)
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.toolbar = NavigationToolbar2QT(self.canvas, self)
        lay.addWidget(self.toolbar)
        lay.addWidget(self.canvas, 1)
        row = QHBoxLayout()
        self.grid = QCheckBox(tr("Grid"))
        self.grid.setChecked(True)
        self.grid.toggled.connect(self.set_grid)
        row.addWidget(self.grid)
        row.addStretch(1)
        for text, slot in ((tr("Save Image..."), self.act_save_image),
                           (tr("Copy Data"), self.copy_data),
                           (tr("Export Data..."), self.act_export_data)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        lay.addLayout(row)

    def set_grid(self, on: bool) -> None:
        # with line properties matplotlib turns the grid ON whatever it is
        # told: off is said bare (found by its test)
        if on:
            self.axes.grid(True, alpha=0.3)
        else:
            self.axes.grid(False)
        self.canvas.draw_idle()

    # ------------------------------------------------------------ the image
    def save(self, path: str) -> str:
        """Write the chart as PNG or SVG (by the suffix); the path."""
        suffix = Path(path).suffix.lower()
        if suffix not in IMAGE_SUFFIXES:
            raise ValueError(f"{suffix or path!r} is not one of {IMAGE_SUFFIXES}")
        self.figure.savefig(path, dpi=150 if suffix == ".png" else None)
        return path

    def act_save_image(self) -> Optional[str]:
        path, _f = QFileDialog.getSaveFileName(self, tr("Save Image"), "",
                                               "PNG (*.png);;SVG (*.svg)")
        return self.save(path) if path else None

    # ------------------------------------------------------------ the data
    def data_text(self) -> str:
        """The series as CSV: a header and one row per point."""
        out = io.StringIO()
        w = csv.writer(out, lineterminator="\n")
        w.writerow([tr("Series"), self.xlabel, self.ylabel])
        for label, xs, ys in self.series:
            for x, y in zip(xs, ys):
                w.writerow([label, repr(x), repr(y)])
        return out.getvalue()

    def copy_data(self) -> str:
        text = self.data_text()
        QApplication.clipboard().setText(text)
        return text

    def export_data(self, path: str) -> str:
        Path(path).write_text(self.data_text(), encoding="utf-8", newline="")
        return path

    def act_export_data(self) -> Optional[str]:
        path, _f = QFileDialog.getSaveFileName(self, tr("Export Data"), "", "CSV (*.csv)")
        return self.export_data(path) if path else None


def show_chart(parent, title, series, xlabel, ylabel, marker="o", yscale="linear"):
    """``series`` in a ``ChartWindow`` owned by ``parent`` and kept by it
    (``ogr_ui.xy_chart.keep_chart``); the window, or None without
    matplotlib. The arguments are those of ``ogr_ui.xy_chart.show_xy_chart``."""
    try:
        dlg = ChartWindow(parent, title, series, xlabel, ylabel, marker, yscale)
    except ImportError:
        return None
    return keep_chart(parent, dlg)
