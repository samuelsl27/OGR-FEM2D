# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.207 (spec 040, part F; D29, D31-D38) — the results in the window.

* **the figures of the legend** (I-07): displacements of millimetres in
  metres are told apart mark by mark, none moved by more than a hundredth of
  the interval; from 1e5 and under 1e-3, in scientific notation;
* **the view** fits the model when the window changes its size, until the
  reader moves it; the point of a query is typed (I-08, I-09);
* **the list of quantities** keeps its groups in order, with their titles;
  the legend says what else is drawn;
* **the axes** of the charts of the supports have their units (I-38);
* the normal and the shear stress on a line, the volume loss, the history
  with the flow and the time, the water inside a joint, the statistics of the
  joints and their table, and the XFEM joints open on the deformed mesh: what
  the window shows is what the operation answers, in the units shown;
* **the report as PDF** (D31): A4, with the same text as the window.

Author: Samuel Sáez López
"""
from __future__ import annotations

import os
import sys
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PySide6.QtWidgets import QApplication  # noqa: E402

import _results  # noqa: E402
import test_gui_interpret_v0015 as gi  # noqa: E402
import test_results_v0207 as tr7  # noqa: E402
from ogr_fem2d.gui import units  # noqa: E402
from ogr_fem2d.gui.interpret import legend  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import translate  # noqa: E402
from ogr_ui.numbers import format_number  # noqa: E402

_Open = gi._Open


class TestTheLegend:
    def test_its_figures(self):
        # I-07: the displacements of case 005, in metres; and others
        for lo, hi, n in ((0.0, 0.0036, 10), (-0.159, 0.044, 12), (0.0, 7.3, 10), (24.0, 60.0, 9),
                          (0.0, 1e6, 7), (1e-9, 5e-7, 10), (100.0, 100.001, 10)):
            d, sci = legend.figures(lo, hi, n)
            marks = [lo + k * (hi - lo) / n for k in range(n + 1)]
            texts = [format_number(v, d, scientific=sci) for v in marks]
            assert len(set(texts)) == n + 1, (lo, hi, texts)
            assert all(abs(float(t) - v) <= (hi - lo) / n / 100.0 for t, v in zip(texts, marks))
            assert sci == (not 1e-3 <= max(abs(lo), abs(hi)) < 1e5)
            if d > (2 if sci else 0):                   # and no more than needed
                worse = [float(format_number(v, d - 1, scientific=sci)) for v in marks]
                assert any(abs(a - v) > (hi - lo) / n / 100.0 for a, v in zip(worse, marks))
        assert legend.without_minus_zero("-0.00") == "0.00"
        assert legend.without_minus_zero("-0.01") == "-0.01"

    def test_what_else_is_drawn(self):
        with _Open(_results.excavated_tunnel(2)) as o:
            win = o.win
            assert win.open() is None
            assert not any(x.startswith("Also drawn") for x in win.legend_lines())
            win.actions_by_key["show_mesh"].trigger()
            assert "Also drawn: Mesh" in win.legend_lines()
            assert "Also drawn: Mesh" in win.legend_text.text()
            # the titles of the groups, in their order, and not to be chosen
            box = win.quantity_box
            titles = [box.itemText(i) for i in range(box.count()) if box.itemData(i) is None
                      and box.itemText(i)]
            order = [t for t, _k in gi_groups()]
            assert titles == [t for t in order if t in titles] and len(titles) >= 3, titles


def gi_groups():
    from ogr_fem2d.gui.interpret.window import QUANTITY_GROUPS
    return QUANTITY_GROUPS


class TestTheView:
    def test_it_follows_the_window_until_it_is_moved(self):
        with _Open(_results.excavated_tunnel(1)) as o:
            win = o.win
            assert win.open() is None
            win.resize(700, 500)
            win.show()
            QApplication.processEvents()
            small = win.view.pixels_per_unit()
            win.resize(1400, 1000)
            QApplication.processEvents()
            big = win.view.pixels_per_unit()
            assert big > 1.5 * small, (small, big)
            win.view.translate_pixels(40, 0)
            win.resize(900, 600)
            QApplication.processEvents()
            assert abs(win.view.pixels_per_unit() - big) < 1e-9 * big

    def test_the_points_of_a_line_typed(self):
        with _Open(_results.excavated_tunnel(1)) as o:
            win = o.win
            assert win.open() is None
            win.ask_points = lambda: 11
            assert not win.point_entry.isEnabled()
            win.actions_by_key["query_line"].trigger()
            assert win.point_entry.isEnabled()
            for text in ("2, 0", "@6, 0"):
                win.point_entry.setText(text)
                win.point_entry.returnPressed.emit()
            qw = win.query_windows[-1]
            rows = qw.got["rows"]
            assert (rows[0]["x"], rows[-1]["x"]) == (2.0, 8.0) and len(rows) == 11
            assert not win.point_entry.isEnabled()

    def test_the_stress_on_a_line(self):
        with _Open(_results.excavated_tunnel(1)) as o:
            win = o.win
            assert win.open() is None
            win.ask_points = lambda: 5
            for key, q in (("query_normal", "line_sigma_n"), ("query_shear", "line_tau")):
                win.actions_by_key[key].trigger()
                for text in ("2, 0", "8, 0", ""):
                    win.point_entry.setText(text)
                    win.point_entry.returnPressed.emit()
                qw = win.query_windows[-1]
                assert qw.got["quantity"] == q
                want = win.session.call("results_query", quantity=q, kind="line",
                                        points_xy=[[2, 0], [8, 0]], n=5, stage=win.stage_id)
                assert qw.got["rows"] == want["rows"]
                # the quantity shown stays the one shown
                assert win.quantity != q and qw.series()[0][2]


class TestTheVolumeLoss:
    def test_what_the_dialog_says(self):
        m = tr7._free_ground(0.3)
        with _Open(m) as o:
            win = o.win
            assert win.open() is None
            dlg = win.volume_loss_dialog()
            got = win.session.call("volume_loss", boundary="hole")
            assert dlg.got == got and dlg.boundary.count() == 1
            assert dlg.values["ratio"].text() == f"{units.number(100 * got['ratio'], '.4g')} %"
            assert dlg.values["area"].text().endswith(" m²")
            (_n, xs, ys), = dlg.series()
            assert xs[0] == -13.0 and xs[-1] == 13.0 and min(ys) == -got["largest"]
            dlg.close()

    def test_without_an_excavation(self):
        with _Open(_results.loaded_layers()) as o:
            assert o.win.open() is None
            assert o.win.volume_loss_dialog() is None


class TestTheJoints:
    def test_the_water_and_the_deformed_mesh(self):
        m = tr7._watered(True)
        with _Open(m) as o:
            win = o.win
            assert win.open() is None
            dlg = win.joint_values_dialog()
            p = dlg.current()["points"][3]
            assert dlg.table.item(3, 8).text() == units.number(p["pressure"], ".6g")
            assert len(dlg.series("pressure")[0][1]) == len(dlg.current()["points"])
            dlg.close()
            table = win.supports_dialog("joints")
            assert "pressure" in table.got["columns"]
            # the axes with their units (I-38)
            table.quantity.setCurrentIndex(table.quantity.findData("pressure"))
            assert "kPa" in table.quantity.currentText()
            for k in range(table.axis.count()):
                assert table.axis.itemText(k).endswith(")"), table.axis.itemText(k)
            table.close()
            # the deformed mesh: the cut elements by their parts
            win.actions_by_key["deformed_mesh"].trigger()
            nodes, elements, parts = win.view.deformed_mesh
            cuts = translate.context(m).xfem.engine.cut_elements
            assert len(elements) == len(m.mesh.elements) - len(cuts)
            assert len(parts) == sum(len(c.parts) for c in cuts)
            assert win.view.deformed_item.edges > sum(len(p) for p in parts)
            assert not any("XFEM" in x for x in win.legend_lines())


class TestTheHistory:
    def test_the_flow_against_the_time(self):
        import _cases_018 as c18
        m = c18.aquifer_045(1, 5.0 * c18.FT, 5, 3)
        m = replace(m, time_unit="h")
        with _Open(m) as o:
            win = o.win
            assert win.open() is None
            win.set_quantity("total_head")
            qw = win.query_history(20.0 * c18.FT, -0.5 * c18.acuifero.THICKNESS)
            assert not isinstance(qw, str), qw
            (_n, xs, ys), = qw.series()
            assert [round(x, 9) for x in xs] == [0.0, *map(float, c18.acuifero.TIMES_H)]
            assert ys[-1] > ys[1]
            assert "Time (h)" in [t for _k, t in qw.columns()]

    def test_without_times_against_the_stage(self):
        with _Open(_results.excavated_tunnel(3)) as o:
            win = o.win
            assert win.open() is None
            qw = win.query_history(5.0, 0.0)
            assert qw.times() is None and qw.series()[0][1] == [1, 2, 3]


class TestTheStatisticsOfTheJoints:
    def test_their_table_and_its_file(self):
        m = tr7._watered(False)
        rv = md.RandomVariable("material", m.materials[0].id, "E", "normal", 0.05 * m.materials[0].E,
                               0.15 * m.materials[0].E, 0.15 * m.materials[0].E)
        m = replace(m, statistics=md.Statistics(
            True, method=md.POINT_ESTIMATE, variables=(rv,)))
        with _Open(m) as o:
            win = o.win
            assert win.open() is None
            got = win.session.call("statistics_supports", stage=win.stage_id)
            r = win.session.call("joint_values", stage=win.stage_id)
            points = [p for j in r["joints"] for p in j["points"]]
            assert len(got["joints"]) == len(points) > 10
            for row, p in zip(got["joints"], points):
                # two symmetric points: their mean is near the calculation with the means
                assert (row["s"], row["x"], row["y"]) == (p["s"], p["x"], p["y"])
                assert abs(row["sigma_n_mean"] - p["sigma_n"]) < 0.05 * max(
                    abs(q["sigma_n"]) for q in points)
                assert row["slipping"] == 0.0
            win.actions_by_key["joint_statistics"].trigger()
            box = win.query_windows[-1]
            assert box.windowTitle() == "Joint Statistics"
            assert "σ" in box.browser.toPlainText()
            target = Path(o.dir.name) / "juntas.csv"
            win.ask_csv_path = lambda: str(target)
            box.export_button.click()
            lines = [x for x in target.read_text(encoding="utf-8").splitlines()
                     if not x.startswith("#")]
            assert lines[0].split(",")[:4] == ["joint", "s", "x", "y"] or "joint" in lines[0]
            assert len(lines) == len(points) + 1


class TestTheReport:
    def test_as_pdf(self):
        from ogr_fem2d.gui.info_window import InfoWindow
        with _Open(_results.excavated_tunnel(1)) as o:
            w = InfoWindow(o.w.session)
            assert w.read() is None
            path = Path(o.dir.name) / "informe.pdf"
            w.ask_path = lambda kind: str(path)
            w.actions_by_key["save_pdf"].trigger()
            data = path.read_bytes()
            assert data.startswith(b"%PDF")
            # A4 in points, and more than one page of the report
            import re
            box = re.search(rb"/MediaBox \[([^\]]+)\]", data).group(1).split()
            assert [round(float(v)) for v in box] == [0, 0, 595, 842]
            pages = len(re.findall(rb"/Type /Page\b(?!s)", data))
            assert pages >= 2, pages
            w.close()


class TestSpanish:
    def test_the_menus(self):
        from ogr_fem2d.gui.i18n import es_dialogs
        for text in ("Normal Stress to a Line...", "Shear Stress along a Line...",
                     "Volume Loss...", "Joint Statistics...", "Save as PDF..."):
            assert any(text in v for v in vars(es_dialogs).values() if isinstance(v, dict)), text


if __name__ == "__main__":
    from _runner import main
    main(__file__)
