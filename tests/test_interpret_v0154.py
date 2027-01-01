# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.154 (spec 037, part E): the deformed shape (D12), the window of the
charts (D13) and the reference stage (D14).

Validated against identities (rule 1), not against what the code prints:

* **D12**: every node of the deformed mesh is at x + f u (its displacement
  read through the queries); the automatic factor draws the largest
  displacement as 5 % of the size of the mesh; the corner of every element
  on the deformed contours is that node at x + f u; at a conforming joint
  the two copies of a node, each with its own displacement, are drawn
  apart by f times their jump.
* **D14**: the difference is linear in the components, Δu_y = u_y(2) -
  u_y(1) at the same point, and the magnitude is that of the difference,
  |Δu| = hypot(Δu_x, Δu_y) (not |u(2)| - |u(1)|); a factor of safety has
  none and is refused by name.
* **D13**: the data of a chart are its series, every number back to the
  same float; the image is written as PNG and as SVG.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
import os
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from _models import meshed, strip, with_stages  # noqa: E402
from ogr_core.api import OgrApiError  # noqa: E402
from ogr_fem2d import api  # noqa: E402
from ogr_fem2d.model import ogr_file  # noqa: E402
from ogr_fem2d.results import calculate as calc  # noqa: E402
from ogr_fem2d.results import drawing, queries  # noqa: E402

APP = QApplication.instance() or QApplication([])


def _two_stages():
    """The strip with its load at half in stage 1 and whole in stage 2."""
    m = with_stages(strip(), 2)
    m = replace(m, loads=(replace(m.loads[0], factors=(0.5, 1.0)),))
    return meshed(m)


class _Calculated:
    def __init__(self, m):
        self.m = m

    def __enter__(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "m.ogrfem2d"
        ogr_file.write(self.m, self.path)
        calc.calculate(self.m, self.path)
        self.ws = api.workspace()
        self.pid = api.call(self.ws, "project_open", path=str(self.path))["project_id"]
        return self

    def call(self, op, **kw):
        return api.call(self.ws, op, project_id=self.pid, **kw)

    def __exit__(self, *exc):
        self.ws.close(self.pid)
        self.dir.cleanup()


class TestTheDeformedShape:
    def test_every_node_at_x_plus_f_u(self):
        with _Calculated(_two_stages()) as c:
            got = c.call("results_deformed", stage="2", scale=100.0, as_arrays=True)
            ux = c.call("results_query", quantity="u_x", kind="nodes", stage="2")["rows"]
            uy = c.call("results_query", quantity="u_y", kind="nodes", stage="2")["rows"]
            nodes = np.asarray(c.m.mesh.nodes)
            u = np.array([[a["value"], b["value"]] for a, b in zip(ux, uy)])
            assert len(u) == len(nodes) == len(got["nodes"])
            assert np.allclose(got["nodes"], nodes + 100.0 * u, rtol=0, atol=1e-12)
            assert got["scale"] == 100.0

    def test_the_automatic_factor(self):
        with _Calculated(_two_stages()) as c:
            got = c.call("results_deformed", stage="2", as_arrays=True)
            moved = np.hypot(*(np.asarray(got["nodes"]) - np.asarray(c.m.mesh.nodes)).T)
            span = float(np.ptp(np.asarray(c.m.mesh.nodes), axis=0).max())
            assert abs(moved.max() - 0.05 * span) < 1e-9 * span
            assert got["scale"] == got["automatic"] > 0.0

    def test_the_contours_on_it(self):
        with _Calculated(_two_stages()) as c:
            r = calc.open_results(c.path, c.m).results
            view = queries.View(r, 1)
            f = drawing.field(view, "u", 1, deform=50.0)
            plain = drawing.field(view, "u", 1)
            s = len(f.xy) // int(view.active.sum())
            nodes = np.asarray(c.m.mesh.nodes) + 50.0 * view.displacement()
            conn = view.mesh.elements[np.flatnonzero(view.active)]
            # the first vertex of the subdivision of each element is its first corner
            assert np.allclose(f.xy[::s], nodes[conn[:, 0]], rtol=0, atol=1e-12)
            assert np.array_equal(f.values, plain.values)          # the values do not move
            got = c.call("results_field", quantity="u", stage="2", deformed=True, as_arrays=True)
            assert got["scale"] > 0.0 and got["largest_displacement"] > 0.0
            with_none = c.call("results_field", quantity="u", stage="2", as_arrays=True)
            assert with_none["scale"] is None

    def test_a_conforming_joint_opens(self):
        sys.path.insert(0, str(Path(__file__).parent))
        import test_xfem_model_v0140 as xm
        from ogr_fem2d.model import translate
        m = translate.mesh(xm._column(False))
        with _Calculated(m) as c:
            r = calc.open_results(c.path, m).results
            view = queries.View(r, 0)
            u = view.displacement()
            copies = [(a, b) for a, bs in m.mesh.copies.items() for b in bs]
            assert copies
            a, b = max(copies, key=lambda p: float(np.hypot(*(u[p[0]] - u[p[1]]))))
            jump = float(np.hypot(*(u[a] - u[b])))
            assert jump > 0.0
            moved = drawing.deformed_nodes(view, 1000.0)
            assert abs(float(np.hypot(*(moved[a] - moved[b]))) - 1000.0 * jump) < 1e-9

    def test_the_flow_is_not_deformed(self):
        with _Calculated(_two_stages()) as c:
            r = calc.open_results(c.path, c.m).results
            try:
                drawing.field(queries.View(r, 1), "total_head", deform=1.0)
            except ValueError as err:
                assert "deformed" in str(err)
            else:
                raise AssertionError("a field of the flow was deformed")


class TestTheReferenceStage:
    def test_linear_in_the_components_and_the_magnitude_of_the_difference(self):
        with _Calculated(_two_stages()) as c:
            at = {"kind": "at", "x": 0.5, "y": 0.0}
            v = {(q, s): c.call("results_query", quantity=q, stage=s, **at)["rows"][0]["value"]
                 for q in ("u_x", "u_y", "u") for s in ("1", "2")}
            d = {q: c.call("results_query", quantity=q, stage="2", reference="1",
                           **at)["rows"][0]["value"] for q in ("u_x", "u_y", "u")}
            assert abs(d["u_y"] - (v["u_y", "2"] - v["u_y", "1"])) < 1e-15
            assert abs(d["u_x"] - (v["u_x", "2"] - v["u_x", "1"])) < 1e-15
            assert abs(d["u"] - math.hypot(d["u_x"], d["u_y"])) < 1e-15
            # elastic and linear: the second half of the load moves the strip as the first
            assert abs(d["u_y"] - v["u_y", "1"]) < 1e-9 * abs(v["u_y", "1"])

    def test_the_field_and_its_range(self):
        with _Calculated(_two_stages()) as c:
            f2 = c.call("results_field", quantity="sigma_yy", stage="2", as_arrays=True)
            f1 = c.call("results_field", quantity="sigma_yy", stage="1", as_arrays=True)
            d = c.call("results_field", quantity="sigma_yy", stage="2", reference="1",
                       as_arrays=True)
            assert d["reference"] == "1"
            assert np.allclose(d["values"], f2["values"] - f1["values"], rtol=0, atol=1e-9)
            assert d["range"] == [float(np.nanmin(d["values"])), float(np.nanmax(d["values"]))]
            try:
                c.call("results_field", quantity="sigma_yy", stage="2", reference="1",
                       range_mode="auto_all")
            except OgrApiError as err:
                assert "range" in str(err)
            else:
                raise AssertionError("the range of every stage was taken for a difference")

    def test_a_factor_of_safety_has_no_difference(self):
        from dataclasses import replace as rp
        m = _two_stages()
        m = rp(m, materials=(rp(m.materials[0], law="mohr_coulomb", cohesion=50.0, phi=30.0),))
        with _Calculated(m) as c:
            try:
                c.call("results_query", quantity="strength_factor", kind="at", x=0.5, y=-1.0,
                       stage="2", reference="1")
            except OgrApiError as err:
                assert "strength" in str(err)
            else:
                raise AssertionError("a factor of safety had a difference")


class TestTheCharts:
    def test_its_data_its_image_and_its_grid(self):
        from ogr_fem2d.gui import charts
        from PySide6.QtWidgets import QWidget
        owner = QWidget()
        series = [("a", [0.0, 0.1, 1.0 / 3.0], [1.0, -2.5, 3e-7]), ("b", [0.0], [2.0])]
        win = charts.show_chart(owner, "T", series, "x (m)", "y (kPa)")
        assert isinstance(win, charts.ChartWindow) and win.toolbar is not None
        lines = win.data_text().splitlines()
        assert lines[0] == "Series,x (m),y (kPa)" and len(lines) == 5
        back = [(r.split(",")[0], float(r.split(",")[1]), float(r.split(",")[2]))
                for r in lines[1:]]
        assert back == [(s, x, y) for s, xs, ys in series for x, y in zip(xs, ys)]
        with tempfile.TemporaryDirectory() as d:
            for suffix, head in ((".png", b"\x89PNG"), (".svg", b"<?xml")):
                path = win.save(str(Path(d) / ("c" + suffix)))
                assert Path(path).read_bytes()[:len(head)] == head
            csv_path = win.export_data(str(Path(d) / "c.csv"))
            assert Path(csv_path).read_text(encoding="utf-8") == win.data_text()
            try:
                win.save(str(Path(d) / "c.bmp"))
            except ValueError:
                pass
            else:
                raise AssertionError("an image of another format was written")
        assert all(line.get_visible() for line in win.axes.get_xgridlines())
        win.set_grid(False)
        assert not any(line.get_visible() for line in win.axes.get_xgridlines())
        win.set_grid(True)
        assert all(line.get_visible() for line in win.axes.get_xgridlines())
        assert win.copy_data() == QApplication.clipboard().text()
        win.close()
        owner.deleteLater()


class TestTheWindow:
    def test_the_deformed_shape_and_the_reference_in_the_interpretation(self):
        sys.path.insert(0, str(Path(__file__).parent))
        import test_gui_interpret_v0015 as gi
        with gi._Open(_two_stages()) as o:
            o.w.interpret()
            win = o.w.interpret_window
            win.set_stage(1)
            acts = win._actions
            acts["deformed_mesh"].trigger()
            assert win.view.deformed_item is not None and win.deform_used > 0.0
            assert any("Deformed shape" in line for line in win.legend_lines())
            acts["deformed_contours"].trigger()
            assert win.field["scale"] == win.deform_used
            win.deform_scale = 10.0
            win.redraw()
            # the last line may say what else is drawn (v0.0.207; spec 040, D29)
            assert win.field["scale"] == 10.0
            assert any("typed" in line for line in win.legend_lines())
            assert win.set_reference("1") is None
            assert win.field["reference"] == "1"
            assert any("Difference with the stage" in line for line in win.legend_lines())
            qw = win.query_line([(0.0, 0.0), (5.0, 0.0)], 5)
            assert any("Difference with the stage" in line for line in qw.header_lines())
            series = qw.stage_series()
            assert [s[0] for s in series] == ["Stage 2"]       # stage 1 less itself: out
            win.set_reference(None)
            assert win.field["reference"] is None
            qw = win.query_line([(0.0, 0.0), (5.0, 0.0)], 5)
            assert len(qw.stage_series()) == 2
            chart = qw.chart_stages()
            assert len(chart.series) == 2
