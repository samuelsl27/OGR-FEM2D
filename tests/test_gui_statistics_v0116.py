# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.116 (spec 027, T8; D1, D3, D4, D10, D11, D14, D19; the guide, §2, §4,
§8, §10, §11) — the probabilistic analysis in the window: the Statistics
menu, its two dialogs, the statistic in the interpretation, the summary,
the sensitivity plot and the samples in the calculation's window.

Invariants protected:

* **the menu**: Statistics has its two entries (no «comes in phase 6»
  left), enabled with a model, in Spanish too, each reaching its operation
  (rules 2 and 3; inventory);
* **the settings dialog shows the model and gives ONE
  ``statistics_configure`` of what changed**: nothing touched, nothing and
  no step; the samples and the seed only with Monte Carlo and the Latin
  hypercube, the points only with the sensitivity, disabled with why; the
  calculations counted as the method changes, and the warning above 200
  (D14); the defaults written by a button (rule 12); the check box disabled
  with why while the model has no variable;
* **the variables dialog**: a row per variable with the model's mean (not
  editable), the scatter in the model's units; Add puts a parameter offered
  with a tenth of its mean and three deviations (said), Apply gives the row
  changed to ``random_variable_set`` (and it moves the model: rule 7),
  Delete takes it away; a refusal said in the dialog;
* **the interpretation**: without a probabilistic analysis, the statistic
  disabled with why; with one, the mean drawn is the file's, the legend
  says which statistic, the method and the samples, the value under the
  cursor is the statistic's; the probability of yielding, dimensionless;
  the summary says the two probabilities of failure each with its method
  and the threshold moves them (rule 7); the sensitivity plot has a curve
  per variable;
* **the calculation's window** logs the samples heard and says the
  analysis in its summary.
"""
from __future__ import annotations

import os
import tempfile
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

import _models  # noqa: E402
import numpy as np  # noqa: E402
from _settings import recent_kept  # noqa: E402
from ogr_ui import i18n as ui_i18n  # noqa: E402

from ogr_fem2d.gui import inventory, menus  # noqa: E402
from ogr_fem2d.gui.compute_window import ComputeWindow  # noqa: E402
from ogr_fem2d.gui.dialogs import statistics as dstats  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import ogr_file, translate  # noqa: E402
from ogr_fem2d.results import calculate as calc  # noqa: E402
from ogr_fem2d.results import statistics as rs  # noqa: E402

APP = QApplication.instance() or QApplication([])
RV = md.RandomVariable
S1 = RV("field", "", "sigma_1", std_dev=5000.0, rel_min=10000.0, rel_max=10000.0)
S3 = RV("field", "", "sigma_3", std_dev=2000.0, rel_min=4000.0, rel_max=4000.0)


def _tunnel(**s) -> md.Model:
    m = translate.mesh(replace(_models.tunnel(),
                               field=md.ConstantField(30000.0, 15000.0, 10000.0, 0.0)))
    return replace(m, statistics=md.Statistics(**s)) if s else m


def _strip(**s) -> md.Model:
    m = _models.strip()
    m = replace(m, mesh_settings=replace(m.mesh_settings, boundary_nodes=20))
    m = replace(m, materials=(replace(m.materials[0], law=md.MOHR_COULOMB, cohesion=21.6,
                                      phi=0.0),),
                ssr=md.SsrSettings(active=True, tolerance=0.05),
                solver=replace(m.solver, cpu_percent=1))
    return replace(translate.mesh(m), statistics=md.Statistics(**s))


class _Open:
    def __init__(self, m: md.Model, calculated: bool = False):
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
        for x in getattr(self.w.interpret_window, "query_windows", []):
            x.close()
        self.w.close()
        self.dir.cleanup()
        self._recent.__exit__(*exc)

    @property
    def model(self) -> md.Model:
        return self.w.session.model

    def steps(self) -> list:
        return self.w.session.history()[0]


class TestTheMenu:
    def test_the_entries_and_their_operations(self):
        assert "Statistics" not in menus.FUTURE
        assert menus.MENUS["Statistics"] == ("statistics_settings", "random_variables")
        assert inventory.MAPPED["statistics_settings"] == "statistics_configure"
        assert inventory.MAPPED["random_variables"] == "random_variable_set"
        with _Open(_tunnel()) as o:
            acts = o.w.actions_by_key
            for key in menus.MENUS["Statistics"]:
                assert acts[key].isEnabled(), key
            assert acts["statistics_settings"].text() == "Probabilistic Settings..."
        ui_i18n.set_language("es")
        try:
            from ogr_ui.i18n import tr
            assert tr("Probabilistic Settings...") == "Ajustes del análisis probabilístico..."
            assert tr("Random Variables...") == "Variables aleatorias..."
        finally:
            ui_i18n.set_language("en")


class TestTheSettings:
    def test_it_shows_the_model_and_gives_what_changed(self):
        with _Open(_tunnel(active=True, method=md.MONTE_CARLO, samples=30, seed=4,
                           variables=(S1, S3))) as o:
            dlg = o.w.statistics_settings_dialog()
            assert dlg.windowTitle() == "Probabilistic Settings"
            assert dlg.active.isChecked() and dlg.method() == md.MONTE_CARLO
            assert dlg.samples.value() == 30 and dlg.seed.value() == 4
            assert dlg.changes() == {}
            dlg._accept()
            assert dlg.result() == 1 and o.steps() == []
            dlg = o.w.statistics_settings_dialog()
            dlg.method_buttons[md.POINT_ESTIMATE].setChecked(True)
            assert "4" in dlg.count.text() and not dlg.samples.isEnabled()
            assert "Monte Carlo" in dlg.samples.toolTip()
            assert dlg.changes() == {"method": md.POINT_ESTIMATE}
            dlg._accept()
            assert o.model.statistics.method == md.POINT_ESTIMATE and len(o.steps()) == 1

    def test_it_opens_active_without_an_error(self):
        """An exception in a slot does not reach the caller: Qt gives it to ``sys.excepthook``
        and goes on. Opening the dialog with the analysis active raised one (v0.0.116 to
        v0.0.194): «active» was checked before any method."""
        import sys
        for method, *_ in dstats.METHODS:
            with _Open(_tunnel(active=True, method=method, variables=(S1,))) as o:
                seen, was = [], sys.excepthook
                sys.excepthook = lambda kind, e, tb: seen.append(repr(e))
                try:
                    dlg = o.w.statistics_settings_dialog()
                    dlg.defaults_button.click()
                finally:
                    sys.excepthook = was
                assert seen == [], (method, seen)
                assert dlg.active.isChecked() and dlg.method() == md.Statistics().method

    def test_the_count_the_warning_and_the_defaults(self):
        with _Open(_tunnel(variables=(S1,))) as o:
            dlg = o.w.statistics_settings_dialog()
            dlg.samples.setValue(201)
            assert "201" in dlg.count.text() and "200" in dlg.warning.text()
            dlg.samples.setValue(200)
            assert dlg.warning.text() == ""
            dlg.method_buttons[md.SENSITIVITY].setChecked(True)
            assert dlg.points.isEnabled() and not dlg.seed.isEnabled()
            dlg.points.setValue(7)
            assert "7" in dlg.count.text()
            dlg.defaults_button.click()
            d = md.Statistics()
            assert (dlg.method(), dlg.samples.value(), dlg.seed.value(),
                    dlg.points.value()) == (d.method, d.samples, d.seed, d.points)

    def test_without_variables_the_box_says_why(self):
        with _Open(_tunnel()) as o:
            dlg = o.w.statistics_settings_dialog()
            assert not dlg.active.isEnabled() and "Random Variables" in dlg.active.toolTip()

    def test_a_refusal_said_in_the_dialog(self):
        with _Open(_tunnel(variables=(replace(S3, correlated_with="sigma_1", correlation=0.5),
                                      S1))) as o:
            dlg = o.w.statistics_settings_dialog()
            dlg.active.setChecked(True)
            dlg.method_buttons[md.SENSITIVITY].setChecked(True)
            dlg._accept()
            assert dlg.result() != 1 and "one variable at a time" in dlg.error.text()
            assert o.steps() == []


class TestTheVariables:
    def test_rows_add_apply_delete(self):
        with _Open(_tunnel(variables=(S1,))) as o:
            dlg = o.w.random_variables_dialog()
            assert dlg.windowTitle() == "Random Variables" and dlg.table.rowCount() == 1
            assert dlg.table.item(0, 0).text() == "Field stress: σ1 (major, in plane)"
            assert dlg.table.item(0, 1).text().startswith("3e+04")
            names = [dlg.offered.itemText(k) for k in range(dlg.offered.count())]
            assert "Material Roca: Young's modulus E" in names
            dlg.offered.setCurrentIndex(names.index("Material Roca: Young's modulus E"))
            assert dlg._add() is None and dlg.table.rowCount() == 2
            e = next(v for v in o.model.statistics.variables if v.parameter == "E")
            assert (e.std_dev, e.rel_min, e.rel_max) == (1.0e6, 3.0e6, 3.0e6)
            row = next(r for r, x in enumerate(dlg.rows) if x["variable"]["parameter"] == "E")
            dlg.rows[row]["std_dev"].setValue(dlg.rows[row]["std_dev"].value() * 2)
            assert set(dlg.row_changes(row)) == {"std_dev"}
            assert dlg.apply() is None
            e = next(v for v in o.model.statistics.variables if v.parameter == "E")
            assert e.std_dev == 2.0e6                              # rule 7: the model moved
            dlg.table.selectRow(0)
            assert dlg._delete() is None and dlg.table.rowCount() == 1
            assert len(o.steps()) == 3

    def test_a_refusal_said(self):
        with _Open(_tunnel(method=md.POINT_ESTIMATE, variables=(S1,))) as o:
            dlg = o.w.random_variables_dialog()
            dlg.rows[0]["std_dev"].setValue(0.0)
            err = dlg.apply()
            assert err and "standard deviation" in dlg.error.text()
            assert o.model.statistics.variables[0].std_dev == 5000.0


class TestTheInterpretation:
    def test_without_it_disabled(self):
        with _Open(_tunnel(), calculated=True) as o:
            win = o.w.interpret_window
            assert win.open() is None
            assert not win.statistic_box.isEnabled() and "Compute" in win.statistic_box.toolTip()
            assert not win.actions_by_key["statistics_summary"].isEnabled()

    def test_the_mean_drawn_and_said(self):
        m = _tunnel(active=True, method=md.POINT_ESTIMATE, variables=(S1, S3))
        with _Open(m, calculated=True) as o:
            win = o.w.interpret_window
            assert win.open() is None and win.statistic_box.isEnabled()
            win.set_statistic("mean")
            assert win.statistic == "mean" and win.field["statistic"] == "mean"
            r = calc.open_results(o.path, m).results
            want = rs.field(r, 0, win.quantity, "mean")
            assert np.array_equal(win.field["values"], want.values, equal_nan=True)
            assert "Mean of the probabilistic analysis: point estimates, 4 samples" in \
                win.legend_lines()[0]
            assert "Mean =" in win.value_at(0.0, 1.5)
            win.set_statistic("yield")
            assert win.unit_text() == "dimensionless" and win.factor() == 1.0
            assert win.legend_lines()[1].startswith("Probability of yielding")
            assert win.actions_by_key["statistic_yield"].isChecked()
            html = win.statistics_summary_html()
            assert "point estimates" in html and "4 of 4 computed" in html
            assert not win.actions_by_key["sensitivity_plot"].isEnabled()

    def test_the_failure_and_the_sensitivity(self):
        c = RV("material", "soil", "cohesion", std_dev=3.0, rel_min=6.0, rel_max=6.0)
        m = _strip(active=True, method=md.LATIN_HYPERCUBE, samples=4, variables=(c,))
        with _Open(m, calculated=True) as o:
            win = o.w.interpret_window
            assert win.open() is None
            html = win.statistics_summary_html(1.0)
            assert "Probability of failure (normal)" in html and rs.PF_NORMAL in html
            assert "Probability of failure (fraction)" in html and rs.PF_FRACTION in html
            assert win.statistics_summary_html(1.0) != win.statistics_summary_html(1.4)
        m = _strip(active=True, method=md.SENSITIVITY, points=3, variables=(c,))
        with _Open(m, calculated=True) as o:
            win = o.w.interpret_window
            assert win.open() is None
            assert not win.statistic_box.isEnabled()
            assert win.actions_by_key["sensitivity_plot"].isEnabled()
            series = win.sensitivity_series()
            assert len(series) == 1 and np.allclose(series[0][1], [15.6, 21.6, 27.6])
            assert all(f > 0.5 for f in series[0][2])
            chart = win.act_sensitivity_plot()
            assert chart is not None
            chart.close()


class TestTheCalculationWindow:
    def test_the_samples_logged(self):
        with _Open(_tunnel()) as o:
            cw = ComputeWindow(o.w.session)
            job = "j1"
            cw._log[job], cw._stages[job] = [], ["Stage 1"]
            cw._samples(job, {"event": calc.STATISTICS_STARTED, "samples_total": 4,
                              "seconds": 2.0, "samples": []})
            cw._samples(job, {"event": calc.SAMPLE, "samples": [[1, "complete"],
                                                                [2, "invalid"]]})
            text = "\n".join(cw._log[job])
            assert "4 calculations after the base" in text and "about 8 s" in text
            assert "sample 1: complete" in text
            assert "sample 2: a value the program does not take" in text
            said = cw._statistics_summary({"statistics_status": "complete"})
            assert "Probabilistic analysis: done" in said
            cw.close()
