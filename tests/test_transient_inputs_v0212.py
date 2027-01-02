# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.212 (spec 041, part E: D17, D18) — what a transient flow asks for and
where it starts from.

Invariants protected:

* **a material without its retention** (D17): while it stays saturated the
  flow is that of the same material with one (the case 043: Terzaghi), and
  the water stored is the elastic one; a stage that leaves suction in it is
  refused, naming the material, the stage and what is missing; its mv is
  still asked, and a chi still asks the retention;
* **the head of a water table as the initial field** (D18): hydrostatic, it
  stays still against its own boundary conditions; over the top it is the
  uniform excess of the case 099; inclined, h = its height at every node; one
  that does not cover the flow is refused, and so is one that is not there,
  a piezometric line and one with another initial field;
* **rule 12**: what decides the result says both;
* **the file, the fingerprint, the operation and the dialog**.
"""
from __future__ import annotations

import os
from dataclasses import replace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np  # noqa: E402

import _cases_018 as c18  # noqa: E402
import _flow  # noqa: E402
from ogr_fem2d.model import edit as ed  # noqa: E402
from ogr_fem2d.model import fingerprint, ogr_file, translate  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402

NONE = dict(wc_sat=None, wc_res=None, wc_alpha=None, wc_n=None)


def _refused(rule, call):
    try:
        call()
    except md.ModelError as err:
        assert any(p.rule == rule for p in err.problems), err.problems
        return str(err)
    raise AssertionError("not refused")


def _dry(m):
    """``m`` without the retention of its material."""
    x = m.materials[0]
    return md.validate(replace(m, materials=(replace(x, hydraulic=replace(
        x.hydraulic, **NONE)),)))


def _from(m, vertices, kind=md.WATER_TABLE, **changes):
    """``m`` transient, starting from a water surface."""
    m = ed.set_water_surface(m, "w0", kind, vertices)
    return ed.set_flow(m, transient=True, initial="water_table", initial_surface="w0",
                       initial_pressure_head=None, relaxation=1.0, tolerance=1e-9, **changes)


class TestWithoutARetention:
    def test_saturated_it_is_the_same_flow(self):
        m = c18.column_043(1, size=0.05, steps=10)
        a, b = _flow.solve(m), _flow.solve(_dry(m))
        for k in a:
            x, y = np.array(a[k].result.total_head), np.array(b[k].result.total_head)
            assert np.abs(x - y).max() < 1e-9 * c18.U0_043, k
            # what leaves is the elastic water, Ss times the head: the same
            assert abs(a[k].notes["storage_change"] - b[k].notes["storage_change"]) < 1e-9
        assert c18.measure_043(_dry(c18.column_043(1, size=0.05, steps=50)), 1)["worst"] < 0.01

    def test_suction_is_refused(self):
        # the column of 043 with the heads of its faces under its middle
        m = _dry(c18.column_043(1, size=0.1, steps=5))
        low = tuple(replace(c, values=(0.2,) * len(c.values)) for c in m.flow_conditions)
        m = replace(m, flow_conditions=low)
        said = _refused("hydraulic", lambda: _flow.solve(m))
        for word in ("'soil'", "suction", "at the end of stage", "wc_sat"):
            assert word in said, said
        at_start = ed.set_flow(m, initial_pressure_head=-1.0)
        assert "at the start" in _refused("hydraulic", lambda: _flow.solve(at_start))

    def test_what_is_still_asked(self):
        m = _dry(c18.column_043(1, size=0.25, steps=2))
        x = m.materials[0]
        no_mv = replace(m, materials=(replace(x, hydraulic=replace(x.hydraulic, mv=None)),))
        assert "mv" in _refused("hydraulic", lambda: _flow.solve(no_mv))
        chi = replace(m, materials=(replace(x, chi="bishop"),))
        assert "chi" in _refused("hydraulic", lambda: _flow.solve(chi))

    def test_given_in_part_it_is_refused(self):
        """It would do nothing, unsaid (rule 7); theta_s alone is the water
        of the saturated pores."""
        m = c18.column_043(1, size=0.25, steps=2)
        x = m.materials[0]

        def part(**changes):
            return replace(m, materials=(replace(x, hydraulic=replace(x.hydraulic, **changes)),))
        for name in ("wc_res", "wc_alpha", "wc_n"):
            said = _refused("hydraulic", lambda: _flow.solve(part(**{name: None})))
            assert f"{name} not given" in said, said
        _flow.solve(part(wc_res=None, wc_alpha=None, wc_n=None))

    def test_it_is_said(self):
        m = _dry(c18.column_043(1, size=0.25, steps=2))
        rows = {name: value for name, value, _why in translate.flow_values(m)}
        assert any("retention" in k and v == "not given" for k, v in rows.items()), rows


class TestFromAWaterTable:
    def test_hydrostatic_it_stays_still(self):
        m = replace(_flow.rectangle(h_left=3.0, h_right=3.0, npe=3, hydraulic=md.Hydraulic(
            ks=1e-5, mv=1e-3, **c18.RETENTION)), stages=(md.Stage("1", "1 h", 3600.0),))
        m = translate.mesh(m)
        flat = _from(m, [(-1.0, 3.0), (11.0, 3.0)])
        head = np.array(_flow.solve(flat)[0].result.total_head)
        assert np.abs(head - 3.0).max() < 1e-9                  # suction over it, too
        other = np.array(_flow.solve(_from(m, [(-1.0, 4.0), (11.0, 4.0)]))[0].result.total_head)
        assert np.abs(other - 3.0).max() > 0.01                  # rule 7

    def test_inclined_it_is_its_height_at_every_node(self):
        from ogr_fem2d.model import flow as fl
        m = translate.mesh(replace(_flow.rectangle(npe=3), stages=(md.Stage("1", "1 h", 3600.0),)))
        m = ed.set_material_hydraulic(m, "soil", mv=1e-3, **c18.RETENTION)
        m = _from(m, [(-1.0, 1.0), (5.0, 4.0), (11.0, 2.0)])
        ctx = translate.context(m)
        fm = fl.flow_mesh(ctx.mesh, (True,) * len(ctx.mesh.elements), ("soil",) * len(
            ctx.mesh.elements), None)
        for node, h in zip(fm.core.nodes, fl._initial_head(m, m.stages[0], fm)):
            want = 1.0 + 0.5 * (node.x + 1.0) if node.x <= 5.0 else 4.0 - (node.x - 5.0) / 3.0
            assert abs(h - want) < 1e-12

    def test_what_is_refused(self):
        m = c18.column_043(1, size=0.25, steps=2)
        short = _from(m, [(0.1, 2.0), (1.0, 2.0)])
        said = _refused("flow", lambda: _flow.solve(short))
        assert "w0" in said and "cover" in said
        _refused("flow", lambda: _from(m, [(-1.0, 2.0), (1.0, 2.0)], md.PIEZOMETRIC))
        _refused("flow", lambda: ed.set_flow(m, initial="water_table",
                                             initial_pressure_head=None))
        good = _from(m, [(-1.0, 2.0), (1.0, 2.0)])
        _refused("flow", lambda: ed.set_flow(good, initial="steady"))
        assert "starts from it" in _refused("in_use", lambda: ed.delete_water_surface(good, "w0"))

    def test_the_file_the_fingerprint_and_what_is_said(self):
        m = _from(c18.column_043(1, size=0.25, steps=2), [(-1.0, 2.0), (1.0, 2.0)])
        assert ogr_file.loads(ogr_file.dumps(m)) == m
        higher = ed.set_water_surface(m, "w0", vertices=[(-1.0, 3.0), (1.0, 3.0)])
        assert fingerprint.model_fingerprint(higher) != fingerprint.model_fingerprint(m)
        rows = {name: str(value) for name, value, _why in translate.flow_values(m)}
        assert any("w0" in v for k, v in rows.items() if "starts from" in k), rows


class TestTheWindowAndTheOperation:
    def test_the_dialog(self):
        from ogr_fem2d.gui.dialogs.flow import FlowSettingsDialog
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        assert app is not None
        m = c18.column_043(1, size=0.25, steps=2)
        d = FlowSettingsDialog(m, lambda kw: None)
        d.initial.setCurrentIndex(d.initial.findData("water_table"))
        assert not d.surface.isEnabled() and "Water Table" in d.surface.toolTip()
        m = ed.set_water_surface(m, "w0", md.WATER_TABLE, [(-1.0, 2.0), (1.0, 2.0)])
        d = FlowSettingsDialog(m, lambda kw: None)
        assert not d.surface.isEnabled()
        d.initial.setCurrentIndex(d.initial.findData("water_table"))
        assert d.surface.isEnabled() and not d.p0.isEnabled()
        assert d.changes() == {"initial": "water_table", "initial_surface": "w0"}

    def test_the_operation(self):
        import tempfile
        from pathlib import Path
        from ogr_fem2d import api
        ws = api.workspace()
        m = ed.set_water_surface(c18.column_043(1, size=0.25, steps=2), "w0", md.WATER_TABLE,
                                 [(-1.0, 2.0), (1.0, 2.0)])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "m.ogrfem2d"
            ogr_file.write(m, path)
            pid = api.call(ws, "project_open", path=str(path))["project_id"]
            got = api.call(ws, "flow_settings", project_id=pid, initial="water_table",
                           initial_surface="w0")["settings"]
            assert (got["initial"], got["initial_surface"], got["initial_pressure_head"]) == (
                "water_table", "w0", None)
            got = api.call(ws, "flow_settings", project_id=pid, initial="steady")["settings"]
            assert got["initial_surface"] is None
