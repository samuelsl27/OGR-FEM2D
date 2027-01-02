# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The interpretation of the dynamic stages (spec 028, T14; D20-D22; the guide,
§4, §6, §11): what the window shows of them outside the field drawn,
through the operations.

* ``history_series`` and ``HistoryDialog``: the history of a channel at a
  history point along the dynamic stages (``history_get``), in OGR GUI's XY
  chart; and the response spectrum of its acceleration
  (``response_spectrum``), the largest total acceleration, the
  pseudo-acceleration and the largest relative displacement against the
  period;
* ``solved_html``: how each dynamic stage was solved (``results_open``'s
  ``dynamic``): its time, its steps, the error of the steps, the mass and
  the notes (rule 12);
* ``export_histories``: the CSV table of ``history_table``.

Every function takes the interpretation's window (``InterpretWindow``) and
gives what it shows, or the refusal's text.

Author: Samuel Sáez López
"""
from __future__ import annotations

from html import escape
from typing import Optional

from PySide6.QtCore import QSize
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel,
                               QPushButton, QVBoxLayout)

from ogr_core.api import OgrApiError
from ogr_ui.i18n import tr

from ...results import dynamic as rd
from .. import units
from ..dialogs.fields import DecimalBox
from ..dialogs.frame import fit


#: the magnitude (``units.measure``) of the unit of a channel
MEASURES = {"m": "length", "m/s": "speed", "m/s2": "acceleration", "kPa": "pressure", "-": "",
            "kN/m": "force_rate", "kN m/m": "moment_rate"}


def channel_title(m, channel: str) -> str:
    """The name of a channel with its unit in the system of the model."""
    label, unit, _s = rd.CHANNELS[channel]
    return units.titled(m, label, MEASURES[unit])


def channel_factor(m, channel: str) -> float:
    return units.measure(m, MEASURES[rd.CHANNELS[channel][1]])[0]


def _at(m, x: float, y: float) -> str:
    return "(%s, %s)" % tuple(units.number(c) for c in units.to_user(m, (x, y)))


def history_series(win, index: int, channel: str):
    """[(label, times, values)] of the history of ``channel`` at the history
    point ``index``, in its own unit; or the refusal's text."""
    try:
        got = win.session.call("history_get", index=index, channel=channel, allow_invalid=True)
    except OgrApiError as err:
        return win._said(err)
    label = got["name"] or tr("Point %d") % (index + 1)
    m = win.session.model
    f = channel_factor(m, channel)
    shown = [(t, v * f) for t, v in zip(got["times"], got["values"]) if v is not None]
    return [(f"{label} {_at(m, got['x'], got['y'])}", [t for t, _v in shown],
             [v for _t, v in shown])]


def spectrum_series(win, index: int, channel: str, ratio: float, longest: float = 4.0):
    """[(label, periods, values)] of the response spectrum of the
    acceleration ``channel`` at the history point ``index``: the largest
    total acceleration and the pseudo-acceleration; or the refusal's
    text."""
    try:
        got = win.session.call("response_spectrum", index=index, channel=channel, ratio=ratio,
                               longest=longest, allow_invalid=True)
    except OgrApiError as err:
        return win._said(err)
    f = units.measure(win.session.model, "acceleration")[0]
    return [(tr("Largest total acceleration"), got["periods"],
             [v * f for v in got["acceleration"]]),
            (tr("Pseudo-acceleration"), got["periods"],
             [v * f for v in got["pseudo_acceleration"]])]


def export_histories(win, path: str) -> Optional[str]:
    """The histories as a CSV table; the refusal's text, or None."""
    try:
        win.session.call("history_table", path=path, overwrite=True, allow_invalid=True)
    except OgrApiError as err:
        return win._said(err)
    win.statusBar().showMessage(tr("Histories written to %s") % path, 15000)
    return None


def solved_html(info: dict, m=None) -> str:
    """How each dynamic stage of ``results_open``'s answer was solved."""
    rows = []
    for s in info.get("stages", ()):
        d = s.get("dynamic")
        if not d:
            continue
        notes = d.get("notes") or {}
        mass, unit = units.measure(m, "mass")
        said = [tr("Mass: %s %s") % (units.number(notes.get("mass", 0.0) * mass), unit)]
        if notes.get("columns"):
            said.append(tr("%d columns of free field") % notes["columns"]
                        + (" " + tr("(elastic, while the ground yields)")
                           if notes.get("elastic_columns") else ""))
        if notes.get("released"):
            said.append(tr("%d supports let go: their reactions stay as forces")
                        % notes["released"])
        rows.append("<tr>" + "".join(f"<td>{escape(str(x))}</td>" for x in (
            s["name"] or s["id"], units.number(d["start"]), units.number(d["time"]), d["steps"],
            units.number(d["smallest_step"]), units.number(d["largest_step"]),
            units.number(d["error"]))) + f"<td>{escape('; '.join(said))}</td></tr>")
    if not rows:
        return "<p>" + escape(tr("These results have no dynamic stage.")) + "</p>"
    head = "".join(f"<th>{escape(tr(x))}</th>" for x in (
        "Stage", "From (s)", "To (s)", "Steps", "Smallest step (s)", "Largest step (s)",
        "Error of the steps", "Notes"))
    return (f"<table border='1' cellspacing='0' cellpadding='3'><tr>{head}</tr>{''.join(rows)}"
            "</table><p>" + escape(tr(
                "The error of the steps is the largest of (β − 1/6) Δt² |Δa| over the largest "
                "displacement: it shrinks with the step (Zienkiewicz and Taylor 2000).")) + "</p>")


class HistoryDialog(QDialog):
    """Choose a history point and a channel; plot its history or the
    response spectrum of its acceleration."""

    def __init__(self, win, parent=None):
        super().__init__(parent or win)
        self.setWindowTitle(tr("Histories and Spectrum"))
        self.win = win
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.point = QComboBox()
        for k, p in enumerate(win.session.model.dynamics.points):
            name = f" {p.name}" if p.name else ""
            self.point.addItem(f"{k + 1}{name} {_at(win.session.model, *p.point)}", k)
        self.channel = QComboBox()
        for key in rd.CHANNELS:
            self.channel.addItem(channel_title(win.session.model, key), key)
        self.channel.setCurrentIndex(self.channel.findData("ax"))
        self.ratio = DecimalBox()
        self.ratio.setDecimals(2)
        self.ratio.setRange(0.0, 99.0)
        self.ratio.setValue(5.0)
        self.ratio.setSuffix(" %")
        self.longest = DecimalBox()
        self.longest.setDecimals(3)
        self.longest.setRange(0.01, 100.0)
        self.longest.setValue(4.0)
        self.longest.setSuffix(" s")
        form.addRow(tr("History point"), self.point)
        form.addRow(tr("Channel"), self.channel)
        form.addRow(tr("Damping ratio of the spectrum"), self.ratio)
        form.addRow(tr("Longest period of the spectrum"), self.longest)
        lay.addLayout(form)
        for text, slot in ((tr("Plot the History"), self.plot_history),
                           (tr("Plot the Response Spectrum"), self.plot_spectrum)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            lay.addWidget(b)
        self.error = QLabel()
        self.error.setWordWrap(True)
        lay.addWidget(self.error)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(self.reject)
        lay.addWidget(close)
        self.channel.currentIndexChanged.connect(self._show)
        self._show()
        fit(self, QSize(460, 300))

    def _show(self) -> None:
        on = self.channel.currentData() in ("ax", "ay")
        for w in (self.ratio, self.longest):
            w.setEnabled(on)
            w.setToolTip("" if on else tr("The spectrum is of an acceleration."))

    def plot_history(self):
        series = history_series(self.win, self.point.currentData() or 0,
                                self.channel.currentData())
        if isinstance(series, str):
            self.error.setText(series)
            return series
        self.error.setText("")
        from ..charts import show_chart as show_xy_chart
        chart = show_xy_chart(self.win, tr("History"), series, tr("Time (s)"),
                              channel_title(self.win.session.model, self.channel.currentData()),
                              marker="")
        self.win.query_windows.append(chart)
        return chart

    def plot_spectrum(self):
        if self.channel.currentData() not in ("ax", "ay"):
            text = tr("The spectrum is of an acceleration.")
            self.error.setText(text)
            return text
        series = spectrum_series(self.win, self.point.currentData() or 0,
                                 self.channel.currentData(), self.ratio.value() / 100.0,
                                 self.longest.value())
        if isinstance(series, str):
            self.error.setText(series)
            return series
        self.error.setText("")
        from ..charts import show_chart as show_xy_chart
        chart = show_xy_chart(self.win, tr("Response Spectrum (damping %s %%)")
                              % units.number(self.ratio.value()), series, tr("Period (s)"),
                              units.titled(self.win.session.model, "Acceleration",
                                           "acceleration"), marker="")
        self.win.query_windows.append(chart)
        return chart
