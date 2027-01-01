# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The interpretation of the extension of the probabilistic analysis (spec 027,
T17; D29-D33, D35; the guide, §4, §6, §11): what the window shows of it
outside the field drawn, through the operations.

* ``error_curve``: the curve of error of the quantity along a line (the
  mean and the mean +- sigma at every point, ``statistics_query`` of kind
  ``line``), in OGR GUI's XY chart, three series;
* ``supports_html`` and ``supports_series``: the statistics of the liners
  and of the bolts of the stage (``statistics_supports``), as a table and as
  curves of error (the mean of N +- sigma along the beams of each liner; the
  N of the largest magnitude of each bolt);
* ``export_samples`` and ``export_curve``: the CSV tables of
  ``statistics_table``.

Every function takes the interpretation's window (``InterpretWindow``) and
gives what it shows, or the refusal's text.

Author: Samuel Sáez López
"""
from __future__ import annotations

from html import escape
from typing import Optional

from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QLabel, QPushButton, QTextBrowser,
                               QVBoxLayout)

from ogr_core.api import OgrApiError
from ogr_ui.i18n import tr

from ...results import quantities as qt
from .. import i18n as fem_i18n
from .. import units


def _said(win, err) -> str:
    return win._said(err)


def error_curve_series(win, points, n: int = 20):
    """[(label, distances, values)] of the curve of error along ``points``,
    in the units shown; or the refusal's text."""
    try:
        got = win.session.call("statistics_query", quantity=win.quantity, kind="line",
                               points_xy=[list(map(float, p)) for p in points], n=n,
                               stage=win.stage_id, allow_invalid=True)
    except OgrApiError as err:
        return _said(win, err)
    m = win.session.model
    f, fl = win.factor(win.quantity), units.length_factor(m)
    rows = [r for r in got["rows"] if r["mean"] is not None]
    d = [r["distance"] * fl for r in rows]
    return [(tr("Mean"), d, [r["mean"] * f for r in rows]),
            (tr("Mean + σ"), d, [(r["mean"] + r["std"]) * f for r in rows]),
            (tr("Mean − σ"), d, [(r["mean"] - r["std"]) * f for r in rows])]


def error_curve(win, points, n: int = 20):
    """The curve of error in its own window (D31), or the refusal's text."""
    series = error_curve_series(win, points, n)
    if isinstance(series, str):
        return series
    from ..charts import show_chart as show_xy_chart
    m = win.session.model
    return show_xy_chart(win, tr("Curve of Error"), series,
                         tr("Distance along the line (%s)") % units.length_label(m),
                         f"{tr(qt.get(win.quantity).name(m.analysis))} "
                         f"[{win.unit_text(win.quantity)}]")


def supports(win) -> Optional[dict]:
    try:
        return win.session.call("statistics_supports", stage=win.stage_id, allow_invalid=True)
    except OgrApiError as err:
        _said(win, err)
        return None


def supports_html(win, kind: str) -> Optional[str]:
    """The statistics of the liners (``kind`` "liners"), of the bolts
    ("bolts") or of the joints ("joints"; spec 040, D36) of the stage shown,
    as an HTML table; None without them."""
    got = supports(win)
    if got is None:
        return None
    m = win.session.model
    (force, fu), (moment, mu), (bolt, bu) = (units.measure(m, key) for key in (
        "force_rate", "moment_rate", "force"))

    def n(value, factor: float = 1.0) -> str:
        return units.number(value * factor)

    if kind == "liners":
        head = (tr("Liner"), tr("Beam"), tr("N start (mean ± σ)"), tr("M start (mean ± σ)"),
                tr("N end (mean ± σ)"), tr("M end (mean ± σ)"), tr("Probability of yielding"))
        rows = [(str(r["liner"]), str(r["beam"] + 1),
                 f"{n(r['n_start_mean'], force)} ± {n(r['n_start_std'], force)}",
                 f"{n(r['m_start_mean'], moment)} ± {n(r['m_start_std'], moment)}",
                 f"{n(r['n_end_mean'], force)} ± {n(r['n_end_std'], force)}",
                 f"{n(r['m_end_mean'], moment)} ± {n(r['m_end_std'], moment)}", n(r["yield"]))
                for r in got["liners"]]
    elif kind == "joints":
        (stress, su), (length, lu) = (units.measure(m, key) for key in ("pressure", "length"))

        def pair(r, key, f):
            return f"{n(r[key + '_mean'], f)} ± {n(r[key + '_std'], f)}"
        head = (tr("Joint"), tr("Distance (%s)") % lu, tr("sigma_n (mean ± σ)"),
                tr("tau (mean ± σ)"), tr("d_n (mean ± σ)"), tr("d_s (mean ± σ)"),
                tr("Probability of slipping"), tr("Probability of being open"))
        rows = [(str(r["joint"] + 1), n(r["s"], length), pair(r, "sigma_n", stress),
                 pair(r, "tau", stress), pair(r, "d_n", length), pair(r, "d_s", length),
                 n(r["slipping"]), n(r["open"])) for r in got["joints"]]
    else:
        head = (tr("Bolt"), tr("Largest N (mean ± σ)"), tr("Length at the limit, % (mean ± σ)"))
        rows = [(str(r["bolt"] + 1), f"{n(r['max_mean'], bolt)} ± {n(r['max_std'], bolt)}",
                 f"{n(r['limit_mean'])} ± {n(r['limit_std'])}") for r in got["bolts"]]
    if not rows:
        return f"<p>{escape(tr('Nothing of it is installed in this stage.'))}</p>"
    note = (tr("N in %s and M in %s, per length out of the plane, N compression positive.")
            % (fu, mu) if kind == "liners"
            else tr("Stresses in %s (sigma_n compression positive), jumps in %s (d_n opening "
                    "positive).") % (su, lu) if kind == "joints"
            else tr("N in %s, per bolt, tension positive.") % bu)
    body = "".join("<tr>" + "".join(f"<td>{escape(c)}</td>" for c in r) + "</tr>" for r in rows)
    return (f"<p>{escape(note)}</p><table><tr>"
            + "".join(f"<th>{escape(h)}</th>" for h in head) + f"</tr>{body}</table>")


def supports_series(win, kind: str) -> list:
    """The curves of error of the supports: of each liner, N at the start of
    its beams (mean, mean + σ, mean − σ) against the beam; of the bolts, the
    largest N against the bolt; of each joint, sigma_n along it."""
    got = supports(win)
    if got is None:
        return []
    f = units.measure(win.session.model, "force" if kind == "bolts" else "force_rate")[0]
    if kind == "bolts":
        rows = got["bolts"]
        x = [r["bolt"] + 1 for r in rows]
        return [(tr("Mean"), x, [f * r["max_mean"] for r in rows]),
                (tr("Mean + σ"), x, [f * (r["max_mean"] + r["max_std"]) for r in rows]),
                (tr("Mean − σ"), x, [f * (r["max_mean"] - r["max_std"]) for r in rows])]
    out = []
    if kind == "joints":
        m = win.session.model
        f, fl = units.measure(m, "pressure")[0], units.length_factor(m)
        for joint in sorted({r["joint"] for r in got["joints"]}):
            rows = [r for r in got["joints"] if r["joint"] == joint]
            x = [r["s"] * fl for r in rows]
            name = tr("Joint %d") % (joint + 1)
            for text, k in (("mean", 0.0), ("mean + σ", 1.0), ("mean − σ", -1.0)):
                out.append((f"{name}: " + tr(text), x,
                            [f * (r["sigma_n_mean"] + k * r["sigma_n_std"]) for r in rows]))
        return out
    for liner in sorted({r["liner"] for r in got["liners"]}):
        rows = [r for r in got["liners"] if r["liner"] == liner]
        x = [r["beam"] + 1 for r in rows]
        name = tr("Liner %d") % liner
        out += [(f"{name}: " + tr("mean"), x, [f * r["n_start_mean"] for r in rows]),
                (f"{name}: " + tr("mean + σ"), x,
                 [f * (r["n_start_mean"] + r["n_start_std"]) for r in rows]),
                (f"{name}: " + tr("mean − σ"), x,
                 [f * (r["n_start_mean"] - r["n_start_std"]) for r in rows])]
    return out


def show_supports(win, kind: str):
    """The table and the chart of the supports in their windows; None
    without them."""
    html = supports_html(win, kind)
    if html is None:
        return None
    box = SupportStatistics(win, kind, html)
    box.show()
    win.query_windows.append(box)
    series = supports_series(win, kind)
    if series:
        from ..charts import show_chart as show_xy_chart
        show_xy_chart(win, box.windowTitle(), series,
                      tr("Beam") if kind == "liners" else tr("Bolt") if kind == "bolts" else
                      tr("Distance along the joint (%s)") % units.length_label(
                          win.session.model),
                      units.titled(win.session.model, *{
                          "liners": ("N", "force_rate"), "bolts": ("Largest N", "force"),
                          "joints": ("sigma_n", "pressure")}[kind]))
    return box


class SupportStatistics(QDialog):
    """The table of ``supports_html`` and its export (spec 040, D36)."""

    def __init__(self, win, kind: str, html: str):
        super().__init__(win)
        self.win, self.kind, self.stage = win, kind, win.stage_id
        self.setWindowTitle(tr({"liners": "Liner Statistics", "bolts": "Bolt Statistics",
                                "joints": "Joint Statistics"}[kind]))
        lay = QVBoxLayout(self)
        self.browser = QTextBrowser()
        self.browser.setHtml(html)
        lay.addWidget(self.browser, 1)
        self.message = QLabel("")
        self.message.setWordWrap(True)
        lay.addWidget(self.message)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self.export_button = QPushButton(tr("Export Table..."))
        buttons.addButton(self.export_button, QDialogButtonBox.ButtonRole.ActionRole)
        self.export_button.clicked.connect(lambda _c=False: self.act_export())
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.resize(720, 420)

    def act_export(self) -> None:
        path = self.win.ask_csv_path()
        if path:
            said = export(self.win, self.kind, path, stage=self.stage)
            self.message.setText(said or tr("Written: %s") % path)


def export(win, what: str, path: str, **args) -> Optional[str]:
    """``statistics_table`` to ``path``; the refusal's text, or None."""
    try:
        win.session.call("statistics_table", path=path, what=what, overwrite=True,
                         allow_invalid=True, **args)
    except OgrApiError as err:
        return fem_i18n.say(getattr(err, "message", str(err)))
    return None
