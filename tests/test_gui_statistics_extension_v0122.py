# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.122 (spec 027, ampliación, T17; D29-D33, D35; the guide, §4, §6, §11)
— the extension in the window.

Invariants protected:

* **the settings**: «Keep every sample», one argument of
  ``statistics_configure``; with results, what the samples would take;
* **mu + k sigma**: chosen, the field drawn is of k, the legend says k; the
  legend fixed to mu +- 3 sigma asks that range and says it;
* **a sample kept**: the selector lists them, drawing one asks its file and
  the legend says it; without them, disabled with why;
* **the curve of error** of the last line: three series (the mean and the
  mean +- sigma); without a line, said;
* **the supports**: the table of the liners and of the bolts and their
  charts;
* **the exports**: the samples and the curve, to the path chosen;
* every action in the menu Statistics of the interpretation, with its
  Spanish.
"""
from __future__ import annotations

import math
import os
import tempfile
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

import _models  # noqa: E402
from _settings import recent_kept  # noqa: E402
from ogr_ui import i18n as ui_i18n  # noqa: E402

from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import edit as ed  # noqa: E402
from ogr_fem2d.model import ogr_file, stages, translate  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.results import calculate as calc  # noqa: E402

APP = QApplication.instance() or QApplication([])
RV = md.RandomVariable
S1 = RV("field", "", "sigma_1", std_dev=5000.0, rel_min=10000.0, rel_max=10000.0)
S3 = RV("field", "", "sigma_3", std_dev=2000.0, rel_min=4000.0, rel_max=4000.0)


def _supported(**stats) -> md.Model:
    m = _models.tunnel(stages=3)
    m = replace(m, assignments=(m.assignments[0],
                                replace(m.assignments[1], excavated=(False, True, True))),
                mesh_settings=replace(m.mesh_settings, nodes_per_element=6),
                field=md.ConstantField(30000.0, 15000.0, 10000.0, 0.0))
    m = ed.add_liner_property(m, None, name="Hormigón", formulation=md.EULER_BERNOULLI,
                              components=(md.LinerComponent(3.0e7, 0.2, 0.3),))
    m = ed.add_liner(m, "l1", md.Span("hole"), name="Anillo")
    m = stages.set_liner_stages(m, 0, "2")
    m = ed.add_bolt_property(m, None, name="Acero", kind=md.FULLY_BONDED, capacity=None,
                             residual=None)
    m = ed.add_bolt_pattern(m, "b1", md.Span("hole"), 2.0 * math.pi / 8, 1.0, install="2")
    m = translate.mesh(m)
    return replace(m, statistics=md.Statistics(**stats),
                   solver=replace(m.solver, cpu_percent=1))


class _Open:
    def __init__(self, m: md.Model, calculated: bool = True):
        self.m, self.calculated = m, calculated

    def __enter__(self):
        self._recent = recent_kept()
        self._recent.__enter__()
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "modelo.ogrfem2d"
        ogr_file.write(self.m, self.path)
        if self.calculated:
            calc.calculate(self.m, self.path)
        self.w = MainWindow()
        self.w.open_path(str(self.path))
        return self

    def __exit__(self, *exc):
        self.w.confirm_discard = lambda: True
        win = getattr(self.w, "_interpret_window", None)
        for x in getattr(win, "query_windows", []):
            x.close()
        for x in getattr(win, "_chart_windows", []) or []:
            x.close()
        self.w.close()
        self.dir.cleanup()
        self._recent.__exit__(*exc)


class TestTheSettings:
    def test_keep_and_its_size(self):
        with _Open(_supported(variables=(S1,)), calculated=True) as o:
            dlg = o.w.statistics_settings_dialog()
            assert not dlg.keep.isChecked() and dlg.size.text() == ""
            dlg.keep.setChecked(True)
            assert "MB" in dlg.size.text() and "100" in dlg.size.text()
            assert dlg.changes() == {"keep_samples": True}
            dlg._accept()
            assert o.w.session.model.statistics.keep_samples is True


class TestTheInterpretation:
    def test_condition_sample_curve_supports_exports(self):
        m = _supported(active=True, method=md.POINT_ESTIMATE, variables=(S1, S3),
                       keep_samples=True)
        with _Open(m) as o:
            win = o.w.interpret_window
            assert win.open() is None
            win.stage_tabs.setCurrentIndex(1)
            # mu + k sigma, and the legend fixed to +- 3 sigma
            win.set_statistic("condition")
            assert win.k_box.isEnabled()
            win.set_k(2.0)
            assert win.field["statistic"] == "condition" and win.field["k"] == 2.0
            assert any("k = 2" in x for x in win.legend_lines())
            win.actions_by_key["three_sigma"].setChecked(True)
            win.act_three_sigma()
            assert win.field["range_mode"] == "three_sigma"
            assert "Legend fixed to μ ± 3σ" in win.legend_lines()
            # a sample kept
            assert win.sample_box.isEnabled() and win.sample_box.count() == 5
            win.set_sample(2)
            assert win.field["sample"] == 2 and win.field["statistic"] == "base"
            assert win.legend_lines()[0].startswith("Sample 2 of the probabilistic analysis")
            win.set_sample(None)
            # the curve of error of the last line
            win.set_statistic("mean")
            assert win.act_error_curve() is None                    # no line yet: said
            win.query_line([(1.2, 0.0), (5.0, 0.0)], 5)
            from ogr_fem2d.gui.interpret import statistics as gs
            series = gs.error_curve_series(win, win.last_line, 6)
            assert [s[0] for s in series] == ["Mean", "Mean + σ", "Mean − σ"]
            assert all(len(s[1]) == 6 for s in series)
            assert all(a >= b for a, b in zip(series[1][2], series[0][2]))
            chart = win.act_error_curve()
            assert chart is not None
            # the supports
            html = gs.supports_html(win, "liners")
            assert "N start (mean ± σ)" in html and "<td>" in html
            assert "Largest N" in gs.supports_html(win, "bolts")
            assert len(gs.supports_series(win, "bolts")) == 3
            assert win.act_support_statistics("liners") is not None
            # the exports
            target = Path(o.dir.name) / "muestras.csv"
            win.ask_csv_path = lambda: str(target)
            assert win.act_export("samples") is None and target.exists()
            target = Path(o.dir.name) / "curva.csv"
            win.ask_csv_path = lambda: str(target)
            assert win.act_export("line") is None and "mean" in target.read_text(encoding="utf-8")

    def test_without_samples_kept(self):
        m = _supported(active=True, method=md.LATIN_HYPERCUBE, samples=2, variables=(S1,))
        with _Open(m) as o:
            win = o.w.interpret_window
            assert win.open() is None
            assert not win.sample_box.isEnabled() and "Keep every sample" in \
                win.sample_box.toolTip()


class TestTheMenu:
    def test_in_the_menu_in_spanish(self):
        with _Open(_supported(), calculated=False) as o:
            win = o.w.interpret_window
            titles = {a.text() for a in win.menuBar().actions()}
            assert "Statistics" in titles
            keys = ("three_sigma", "error_curve", "liner_statistics", "bolt_statistics",
                    "export_samples", "export_curve", "statistic_condition")
            for k in keys:
                assert k in win.actions_by_key, k
        ui_i18n.set_language("es")
        try:
            from ogr_ui.i18n import tr
            assert tr("Curve of Error of the Last Line...") == "Curva de error de la última línea..."
            assert tr("Fix the Legend to μ ± 3σ") == "Fijar la leyenda a μ ± 3σ"
        finally:
            ui_i18n.set_language("en")
