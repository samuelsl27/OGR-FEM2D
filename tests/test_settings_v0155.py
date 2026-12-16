# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.155 (spec 037, part F; D19): the table of the stages, the units of time
and of permeability shown, and Duplicate Material.

* **The units** are shown and read, never kept (004, D5): what is kept is in
  s and m/s whatever is shown, and the model's fingerprint does not move; a
  time typed as 2 h is 7200 s, a Ks typed as 1e-4 cm/s is 1e-6 m/s
  (identities of the definitions of the units); a cell not touched is not
  written again (its float read back through the unit could differ).
* **The file** 30 keeps them; one of 29 is read with s and m/s.
* **Duplicate Material** copies every property but the id and the name.
* **The table of the stages** inserts before and after, deletes, renames and
  sets times and flags by their operations, one step each.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import os
import sys
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from _models import strip, with_stages  # noqa: E402
from _settings import recent_kept  # noqa: E402
from ogr_fem2d import api  # noqa: E402
from ogr_fem2d.gui import units  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import edit as ed  # noqa: E402
from ogr_fem2d.model import fingerprint as fp  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import ogr_file  # noqa: E402

APP = QApplication.instance() or QApplication([])


class _Window:
    def __enter__(self):
        self._recent = recent_kept()
        self._recent.__enter__()
        self.w = MainWindow()
        self.w.act_new()
        return self.w

    def __exit__(self, *exc):
        self.w.confirm_discard = lambda: True
        self.w.close()
        self._recent.__exit__(*exc)


class TestTheUnits:
    def test_shown_and_read_never_kept(self):
        m = ed.set_units_shown(strip(), "h", "cm/s")
        assert fp.model_fingerprint(m) == fp.model_fingerprint(strip())
        assert units.time_from_user(m, 2.0) == 7200.0
        assert units.time_to_user(m, 5400.0) == 1.5
        assert abs(1e-4 / units.permeability_factor(m) - 1e-6) < 1e-21
        assert units.permeability_factor(ed.set_units_shown(strip(), permeability_unit="m/d")) \
            == 86400.0
        for t, unit in (("min", 60.0), ("d", 86400.0), ("s", 1.0)):
            assert units.time_from_user(ed.set_units_shown(strip(), t), 1.0) == unit
        try:
            ed.set_units_shown(strip(), "week")
        except md.ModelError as err:
            assert any(p.rule == "units" for p in err.problems)
        else:
            raise AssertionError("a unit of time unknown was accepted")

    def test_the_file(self):
        m = ed.set_units_shown(strip(), "d", "m/d")
        d = ogr_file.to_dict(m)
        assert d["format_version"] == 32 and (d["time_unit"], d["permeability_unit"]) == ("d",
                                                                                         "m/d")
        assert ogr_file.from_dict(d) == m
        d["format_version"] = 29
        d.pop("time_unit"), d.pop("permeability_unit")
        import _format
        _format.without_31(d)                                       # and 31 (spec 033)
        back = ogr_file.from_dict(d)
        assert (back.time_unit, back.permeability_unit) == ("s", "m/s")

    def test_through_the_settings(self):
        ws = api.workspace()
        pid = api.call(ws, "project_new")["project_id"]
        got = api.call(ws, "project_settings", project_id=pid, time_unit="h",
                       permeability_unit="cm/s")
        assert (got["time_unit"], got["permeability_unit"]) == ("h", "cm/s")
        try:
            api.call(ws, "project_settings", project_id=pid, time_unit="year")
        except Exception as err:            # noqa: BLE001 - the operation's refusal
            assert "time" in str(err)
        else:
            raise AssertionError("a unit of time unknown was accepted")

    def test_the_dialogs_read_in_the_unit_shown(self):
        from ogr_fem2d.gui.dialogs.flow import HydraulicPropertyDialog, StageTimesDialog
        m = with_stages(strip(), 2)
        m = replace(m, stages=(replace(m.stages[0], time=3600.0), replace(m.stages[1],
                                                                          time=7200.0)))
        m = ed.set_material_hydraulic(m, "soil", ks=1e-6)
        m = ed.set_units_shown(m, "h", "cm/s")
        calls = []
        d = StageTimesDialog(m, lambda c: calls.append(c))
        assert [d.table.item(k, 1).text() for k in range(2)] == ["1", "2"]
        assert d.changes() == []                                # nothing touched
        d.table.item(1, 1).setText("3")
        assert d.changes() == [{"stage": "2", "time": 10800.0}]
        h = HydraulicPropertyDialog(m, lambda c: None, material="soil")
        assert h.ks.text() == "0.0001"                          # cm/s, not 9.999…e-05
        assert h.changes()["ks"] == 1e-6                        # kept as it was
        h.ks.setText("2e-4")
        assert abs(h.changes()["ks"] - 2e-6) < 1e-21

    def test_the_permeability_of_the_results(self):
        sys.path.insert(0, str(Path(__file__).parent))
        from ogr_fem2d.gui.interpret import window as iw
        assert set(iw.PERMEABILITIES) == {"permeability_x", "permeability_y"}

        class _W:
            session = type("S", (), {"model": ed.set_units_shown(strip(),
                                                                 permeability_unit="cm/s")})()
            quantity = "permeability_x"

            def drawn_statistic(self):
                return "base"
        w = _W()
        assert iw.InterpretWindow.factor(w, "permeability_x") == 100.0
        assert iw.InterpretWindow.unit_text(w, "permeability_x") == "cm/s"
        assert iw.InterpretWindow.factor(w, "discharge_x") == 1.0     # a velocity: m/s


class TestDuplicateMaterial:
    def test_every_property_but_its_id_and_name(self):
        m = strip()
        m = ed.set_material(m, "soil", law="mohr_coulomb", cohesion=20.0, phi=30.0)
        d, new = ed.duplicate_material(m, "soil")
        a, b = d.material("soil"), d.material(new)
        assert b.name == "Suelo (copy)" and new != "soil"
        assert replace(b, id="soil", name="Suelo") == a
        assert d.assignments == m.assignments                  # no region takes it
        ws = api.workspace()
        pid = api.call(ws, "project_new")["project_id"]
        api.call(ws, "material_set", project_id=pid, name="R", E=1e5, nu=0.3)
        got = api.call(ws, "material_duplicate", project_id=pid, material="m1", name="R2")
        assert ws.get(pid).project.model.material(got["material"]).name == "R2"

    def test_in_the_dialog(self):
        with _Window() as w:
            w._do("material_set", name="Arena", E=2e4, nu=0.3)
            dlg = w.materials_dialog()
            dlg.duplicate()
            names = [x.name for x in w.session.model.materials]
            assert names == ["Arena", "Arena (copy)"]
            dlg.reject()


class TestTheTableOfTheStages:
    def test_insert_delete_rename_and_times(self):
        with _Window() as w:
            w._do("project_settings", time_unit="min")
            dlg = w.stages_table_dialog()
            assert dlg.table.rowCount() == 1
            dlg.table.setCurrentCell(0, 0)
            assert dlg.insert(1) is None and dlg.insert(0) is None
            assert dlg.table.rowCount() == 3 == len(w.session.model.stages)
            ids = [s.id for s in w.session.model.stages]
            dlg.table.item(2, dlg.NAME).setText("Excavación")
            dlg.table.item(1, dlg.TIME).setText("10")
            dlg.table.item(2, dlg.TIME).setText("30")
            dlg.table.item(2, dlg.CONSOLIDATION).setCheckState(Qt.CheckState.Checked)
            calls = dlg.changes()
            assert ("stage_rename", {"stage": ids[2], "name": "Excavación"}) in calls
            assert ("stage_time", {"stage": ids[1], "time": 600.0}) in calls
            dlg._accept()
            m = w.session.model
            assert m.stages[2].name == "Excavación" and m.stages[2].consolidation
            assert (m.stages[1].time, m.stages[2].time) == (600.0, 1800.0)
            dlg = w.stages_table_dialog()
            dlg.table.setCurrentCell(0, 0)
            assert dlg.delete() is None and len(w.session.model.stages) == 2
            from ogr_fem2d.gui import menus
            assert "stages_table" in menus.MENUS["Analysis"]
