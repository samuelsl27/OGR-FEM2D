# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.28 (spec 009, T18; RF-11, D14) — a trial of the strength reduction in
the interpretation's window: its selector, its fields, the displacement
vectors and the areas with the result.

The model: the strip of tests/test_ssr_calculate_v0027.py (Tresca, a coarse
mesh), calculated with its SSR; and the same without SSR.

Invariants protected:

* **the selector**: the stages and every trial that converged (those that
  did not have no fields), the critical marked; by default the critical
  trial with the maximum shear strain; the stage tabs disabled while a
  trial is shown;
* **each trial converged is drawn with its fields**: the field drawn is the
  operation's for that trial (``results_field`` with ``trial``), not the
  stage's; the value under the cursor too; the legend says the trial, its
  factor and its stage, and that a displacement is from the start of the
  stage;
* **the vectors come from its displacements** (u_x, u_y at the nodes, the
  trial's), the largest drawn as a twentieth of the model, its scale said
  in the legend;
* **the areas are drawn with the result**;
* **a result without SSR is seen as before**: the stages, the selector
  disabled saying why.
"""
from __future__ import annotations

import math
import os
import tempfile
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from _settings import recent_kept  # noqa: E402
import test_ssr_calculate_v0027 as ssr_case  # noqa: E402
from ogr_fem2d.engine.compiled import RUST  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import ogr_file  # noqa: E402
from ogr_fem2d.results import calculate as calc  # noqa: E402
from ogr_fem2d.results import store  # noqa: E402

APP = QApplication.instance() or QApplication([])
AREA = ((0.0, -6.0), (8.0, -6.0), (8.0, 0.0), (0.0, 0.0))


class _Open:
    def __init__(self, m):
        self.m = m

    def __enter__(self):
        self._recent = recent_kept()
        self._recent.__enter__()
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "modelo.ogrfem2d"
        ogr_file.write(self.m, self.path)
        calc.calculate(self.m, self.path, RUST)
        self.w = MainWindow()
        self.w.open_path(str(self.path))
        assert self.w.interpret() is None
        return self

    def __exit__(self, *exc):
        self.w.confirm_discard = lambda: True
        self.w.close()
        self.dir.cleanup()
        self._recent.__exit__(*exc)

    @property
    def win(self):
        return self.w.interpret_window

    def ssr(self):
        return store.read(calc.results_path(self.path)).ssr()


def _with_area():
    return replace(ssr_case._strip(), ssr_areas=(md.SsrArea("a1", md.SSR_SEARCH, AREA),))


class TestTheSelector:
    def test_the_critical_by_default(self):
        with _Open(_with_area()) as o:
            s, win = o.ssr(), o.win
            box = win.trial_box
            kept = [t.index for t in s.trials if t.fields]
            assert [box.itemData(k) for k in range(box.count())] == [None] + kept
            critical = next(t.index for t in s.trials if t.fields and t.factor == s.factor)
            assert win.trial == critical and box.currentData() == critical
            assert "(critical)" in box.currentText() and win.quantity == "gamma_max"
            assert not win.stage_tabs.isEnabled()
            assert win.field["trial"] == critical
            win.set_trial(None)
            assert win.stage_tabs.isEnabled() and win.field["trial"] is None

    def test_each_trial_with_its_fields(self):
        with _Open(_with_area()) as o:
            s, win = o.ssr(), o.win
            for t in (t for t in s.trials if t.fields):
                win.set_trial(t.index)
                got = o.w.session.call("results_field", quantity="gamma_max", trial=t.index,
                                       allow_invalid=True, as_arrays=True)
                assert np.array_equal(win.field["values"], got["values"])
                lines = win.legend_lines()
                assert f"Trial {t.index} of the strength reduction: F = {t.factor:.6g}, " \
                       f"stage 1" in lines
                said = win.value_at(0.5, -0.5)
                want = o.w.session.call("results_query", quantity="gamma_max", kind="at",
                                        x=0.5, y=-0.5, trial=t.index)["rows"][0]["value"]
                assert f"{want:.4g}"[:4] in said.replace(" ", ""), (said, want)
            win.set_quantity("u")
            assert "Displacement from the start of the stage" in win.legend_lines()


class TestTheVectors:
    def test_from_its_displacements(self):
        with _Open(_with_area()) as o:
            win = o.win
            assert win.act_show_vectors(True) is None
            ux = o.w.session.call("results_query", quantity="u_x", kind="nodes",
                                  trial=win.trial)["rows"]
            uy = o.w.session.call("results_query", quantity="u_y", kind="nodes",
                                  trial=win.trial)["rows"]
            largest = max(math.hypot(a["value"], b["value"]) for a, b in zip(ux, uy))
            nodes = np.asarray(o.m.mesh.nodes)
            span = float(np.ptp(nodes, axis=0).max())
            drawn = max(math.hypot(*d) for _p, d in win.view.vectors)
            assert math.isclose(drawn, 0.05 * span, rel_tol=1e-9)
            (p, d), (a, b) = win.view.vectors[0], (ux[0], uy[0])
            assert p == (a["x"], a["y"]) and math.isclose(d[0], a["value"] * win.vector_scale)
            assert any(line.startswith("Vectors: the largest") for line in win.legend_lines())
            assert win.view.vector_item is not None
            win.act_show_vectors(False)
            assert win.view.vectors == [] and win.view.vector_item is None

    def test_the_areas_with_the_result(self):
        with _Open(_with_area()) as o:
            assert "a1" in o.win.view.ssr_area_items


class TestWithoutSsr:
    def test_as_before(self):
        with _Open(replace(ssr_case._strip(), ssr=md.SsrSettings())) as o:
            win = o.win
            assert win.ssr is None and win.trial is None and not win.trial_box.isEnabled()
            assert "no strength reduction" in win.trial_box.toolTip()
            assert win.stage_tabs.isEnabled() and win.quantity == "sigma_1"
            assert win.field["trial"] is None and win.field["stage"] == o.m.stages[0].id


class TestTheCurve:
    """v0.0.28 (spec 009, T19; RF-11): the curve of the strength reduction,
    Results > Strength Reduction Curve: every trial of the table, the
    converged as a line of F against the largest displacement during the
    trial, each that did not as a horizontal line at its factor, the
    critical marked; not modal; disabled, saying why, without SSR; the help
    has its page, in Spanish too."""

    def test_every_trial_of_the_table(self):
        with _Open(_with_area()) as o:
            s, win = o.ssr(), o.win
            act = win.actions_by_key["ssr_curve"]
            assert act.isEnabled() and act in win.menuBar().actions()[0].menu().actions()
            series = win.ssr_curve_series()
            ok = sorted((t for t in s.trials if t.converged), key=lambda t: t.factor)
            label, xs, ys = series[0]
            assert label == "Converged" and ys == [t.factor for t in ok]
            assert xs == [t.displacement for t in ok]            # metres: the strip is in kPa
            bad = sorted((t for t in s.trials if not t.converged), key=lambda t: t.factor)
            assert [x[2] for x in series[1:1 + len(bad)]] == [[t.factor] * 2 for t in bad]
            assert series[-1][0] == f"Critical: F = {s.factor:.6g}" and series[-1][2] == [s.factor]
            assert 1 + len(bad) + 1 == len(series) == len(s.trials) + 1 - (len(ok) - 1)
            chart = win.act_ssr_curve()
            assert chart is not None and not chart.isModal() and not chart.isHidden()
            chart.close()

    def test_without_ssr(self):
        with _Open(replace(ssr_case._strip(), ssr=md.SsrSettings())) as o:
            act = o.win.actions_by_key["ssr_curve"]
            assert not act.isEnabled() and "no strength reduction" in act.statusTip()
            assert o.win.act_ssr_curve() is None

    def test_the_help(self):
        from ogr_ui import i18n as ui_i18n
        from ogr_fem2d.gui import help as gh
        assert "ssr" in [k for k, _t, _b in gh.PAGES]
        assert "Analysis &gt; Strength Reduction" in gh.page("ssr") or \
            "Analysis > Strength Reduction" in gh.page("ssr")
        try:
            ui_i18n.set_language("es")
            assert "Análisis > Reducción de resistencia" in gh.page("ssr")
        finally:
            ui_i18n.set_language("en")
