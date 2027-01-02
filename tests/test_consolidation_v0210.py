# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.210 (spec 041, part B: D5 to D8) — the consolidation: the mv that comes
from the elasticity, the initial excess, the degree of consolidation and the
water stored by a change of the pressure of the stage.

Invariants protected:

* **099, CON-07**: the consolidation solved with the flow alone is Terzaghi's,
  with both waters (its tolerance, written before measuring);
* **mv of the elasticity** (D5): 1/Eoed + n/Kw in closed form; the flow is,
  bit for bit, that of the same mv given; it moves with E, nu, n and Kw; a
  law without a constant stiffness, an E with depth and no E are refused, and
  with an mv given too;
* **the initial excess** (D6): with q on the top, the consolidation of after
  an undrained instant, to rounding; refused in an instant;
* **U** (D7): that of Terzaghi in a column; counted from the first of the
  consolidations in a row; none for an instant and without excess;
* **S dp_s/dt** (D8): in a sealed column the whole pressure does not change
  when that of the stage rises; drained, the closed form; with
  incompressible water, the bits of without it;
* **the file, the operations, the report, the table of the stages and the
  interpretation** carry them, in Spanish too.
"""
from __future__ import annotations

import json
import os
import tempfile
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np  # noqa: E402

import _cases_018 as c18  # noqa: E402
import _cases_041 as c41  # noqa: E402
import _consolidation as cs  # noqa: E402
import terzaghi as tz  # noqa: E402 (the path, _cases_041's)
from ogr_fem2d.engine import analysis  # noqa: E402
from ogr_fem2d.engine.compiled import RUST  # noqa: E402
from ogr_fem2d.model import edit as ed  # noqa: E402
from ogr_fem2d.model import fingerprint, ogr_file, stages, translate  # noqa: E402
from ogr_fem2d.model import flow as fl  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.results import calculate as calc  # noqa: E402
from ogr_fem2d.results import store  # noqa: E402
from validacion import registro  # noqa: E402

CASE = Path(__file__).resolve().parents[1] / "validacion/casos/099-consolidacion-desacoplada"


def _refused(rule, call):
    try:
        call()
    except md.ModelError as err:
        assert any(p.rule == rule for p in err.problems), err.problems
        return str(err)
    raise AssertionError("not refused")


class TestCase099:
    @registro.caso("099-consolidacion-desacoplada")
    def test_within_its_tolerance(self):
        case = json.loads((CASE / "esperado.json").read_text(encoding="utf-8"))
        mesh = case["modelo"]["malla"]
        assert tuple(case["modelo"]["tiempos_Tv"]) == c41.TV_099
        for water in c41.WATER_099:
            got = c41.measure_099(c41.column_099(water, mesh["h"], mesh["pasos_por_fase"], (
                mesh["ventana_profundidad"], mesh["ventana_h"])))
            registro.mide(agua=water, p=max(got["p"].values()), U=max(got["U"].values()))
            assert max(got["p"].values()) < case["tolerancia_relativa"], (water, got)
            assert max(got["U"].values()) < case["tolerancia_U"], (water, got)


class TestTheStorageOfTheElasticity:
    def _soil(self, **changes):
        return replace(md.Material("s", "s", 2.0e4, 0.25, hydraulic=md.Hydraulic(
            ks=1e-6, mv_source=md.MV_ELASTICITY)), **changes)

    def test_the_closed_form(self):
        # nu = 1/4: Eoed = E (3/4)/((5/4)(1/2)) = 1.2 E
        assert abs(fl.storage_mv(self._soil()) - 1.0 / 2.4e4) < 1e-18
        wet = self._soil(porosity=0.4, fluid_bulk=2.0e6)
        assert abs(fl.storage_mv(wet) - (1.0 / 2.4e4 + 2.0e-7)) < 1e-18
        core = fl.core_properties(wet.hydraulic, 9.81, fl.storage_mv(wet))
        assert abs(core.specific_storage - 9.81 * (1.0 / 2.4e4 + 2.0e-7)) < 1e-15
        # the one given goes as before
        assert fl.storage_mv(self._soil(hydraulic=md.Hydraulic(ks=1e-6, mv=3e-4))) == 3e-4

    def test_the_flow_is_that_of_the_same_mv_given(self):
        m = c18.column_043(1, size=0.1, steps=5)
        soil = m.materials[0]
        given = replace(soil, hydraulic=replace(soil.hydraulic, mv=fl.storage_mv(
            self._soil(E=soil.E, nu=soil.nu))))
        taken = replace(soil, hydraulic=replace(soil.hydraulic, mv=None,
                                                mv_source=md.MV_ELASTICITY))

        def heads(x):
            m2 = md.validate(replace(m, materials=(x,)))
            flows = fl.stage_flows(translate.context(m2), lambda k: translate.context(
                m2).element_materials(k, {"soil": 0}))
            return [list(f.result.total_head) for f in flows.values()]
        a = heads(given)
        assert a == heads(taken)
        for other in (dict(E=2e3), dict(nu=0.1), dict(porosity=0.5, fluid_bulk=1e3)):
            assert a != heads(replace(taken, **other)), other            # rule 7

    def test_what_is_refused(self):
        assert fl.no_elastic_mv(self._soil()) is None
        for law in (md.CAM_CLAY, md.HARDENING_SOIL, md.DUNCAN_CHANG, md.ANISOTROPIC,
                    md.STRAIN_HARDENING):
            assert law in fl.no_elastic_mv(self._soil(law=law)), law
        assert "depth" in fl.no_elastic_mv(self._soil(variations=(
            md.Variation("E", md.DATUM, 0.0, 100.0),)))
        assert fl.no_elastic_mv(self._soil(variations=(
            md.Variation("cohesion", md.DATUM, 0.0, 1.0),))) is None
        assert "E and nu" in fl.no_elastic_mv(self._soil(E=None))
        m = c18.column_043(1, size=0.25, steps=2)
        m = ed.set_material_hydraulic(m, "soil", mv_source=md.MV_ELASTICITY)
        assert m.materials[0].hydraulic.mv is None                       # it leaves no room
        both = replace(m.materials[0].hydraulic, mv=1e-3)
        assert any(p.rule == "hydraulic" for p in md.problems(replace(m, materials=(
            replace(m.materials[0], hydraulic=both),))))
        m = replace(m, materials=(replace(m.materials[0], variations=(
            md.Variation("E", md.DATUM, 1.0, 100.0),)),))
        assert "depth" in _refused("hydraulic", lambda: translate.to_engine_with_flow(m))
        back = ed.set_material_hydraulic(m, "soil", mv=1e-3)
        assert back.materials[0].hydraulic.mv_source == md.MV_GIVEN


class TestTheInitialExcess:
    def test_it_is_the_state_after_the_instant(self):
        h2 = cs.column(mesh=False).boundaries[0].vertices[2][1] ** 2 / tz.cv(k=cs.K)
        m = cs.column(times=(0.1 * h2, h2), size=1.0, steps=8)
        a = translate.to_engine(m)
        given = stages.set_stage_consolidation(stages.delete_stage(m, "1"), "2", True, cs.Q)
        b = translate.to_engine(given)
        assert [s.initial_excess for s in b.stages] == [cs.Q, 0.0]
        after, direct = analysis.run(a, RUST)[1:], analysis.run(b, RUST)
        for x, y in zip(after, direct):
            assert np.allclose(x.excess_nodes, y.excess_nodes, rtol=0, atol=1e-10)
            assert np.allclose(x.displacement, y.displacement, rtol=0, atol=1e-12)
        without = analysis.run(translate.to_engine(
            stages.set_stage_consolidation(given, "2", True, 0.0)), RUST)
        assert np.abs(np.array(without[0].excess_nodes)
                      - np.array(direct[0].excess_nodes)).max() > 0.1       # rule 7

    def test_only_in_a_consolidation(self):
        m = cs.column()
        _refused("consolidation", lambda: stages.set_stage_consolidation(m, "1", False, 2.0))
        m = stages.set_stage_consolidation(m, "2", True, 2.0)
        assert stages.set_stage_consolidation(m, "2", True).stages[1].initial_excess == 2.0
        assert stages.set_stage_consolidation(m, "2", False).stages[1].initial_excess == 0.0
        assert ogr_file.loads(ogr_file.dumps(m)) == m
        assert fingerprint.model_fingerprint(m) != fingerprint.model_fingerprint(cs.column())


class TestTheDegree:
    def _results(self, m, tmp):
        path = Path(tmp) / "m.ogrfem2d"
        ogr_file.write(m, path)
        calc.calculate(m, path)
        return store.read(calc.results_path(path))

    def test_that_of_terzaghi(self):
        scale = 100.0 / tz.cv(k=cs.K)
        tv = (0.1, 0.5)
        m = cs.column(times=tuple(t * scale for t in tv), size=0.5, steps=40)
        with tempfile.TemporaryDirectory() as tmp:
            r = self._results(m, tmp)
            first = r.consolidation(0)
            assert first["degree"] is None and first["since"] is None        # an instant
            for k, t in enumerate(tv, 1):
                c = r.consolidation(k)
                assert c["since"] == 1
                assert abs(c["degree"] - tz.degree(t)) < 0.01, (t, c, tz.degree(t))

    def test_what_breaks_the_series_and_no_excess(self):
        # an instant between two consolidations: the second counts from itself;
        # the last load leaves with no instant: it starts without excess
        m = cs.column(times=(300.0, 400.0, 3000.0), steps=6)
        m = replace(m, stages=(m.stages[0], m.stages[1],
                               replace(m.stages[2], consolidation=False, time=None),
                               m.stages[3]))
        with tempfile.TemporaryDirectory() as tmp:
            r = self._results(m, tmp)
            assert [r.consolidation(k)["since"] for k in range(4)] == [None, 1, None, 3]
        alone = stages.delete_stage(cs.column(times=(300.0,), steps=6), "1")
        with tempfile.TemporaryDirectory() as tmp:
            c = self._results(alone, tmp).consolidation(0)
            assert c["degree"] is None and c["since"] == 0

    def test_the_operation_the_report_and_the_window(self):
        from ogr_fem2d import api
        from ogr_fem2d.gui.dialogs.consolidation import ConsolidationDialog, degree_text
        from ogr_fem2d.report import info
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        assert app is not None
        m = cs.column(times=(300.0,), steps=6)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "m.ogrfem2d"
            self._results(m, tmp)
            ws = api.workspace()
            pid = api.call(ws, "project_open", path=str(path))["project_id"]
            got = api.call(ws, "consolidation_results", project_id=pid)
            assert [s["stage"] for s in got["stages"]] == ["1", "2"]
            last = got["stages"][1]
            assert last["since"] == "2" and 0.0 < last["degree"] < 1.0
            assert abs(last["duration"] - 300.0) < 1e-9 and last["coupled"] == len(m.mesh.elements)
            text = api.call(ws, "results_report", project_id=pid)
            assert "degree of consolidation" in json.dumps(text).lower()
            d = ConsolidationDialog(got, m)
            assert d.table.rowCount() == 2
            assert d.table.item(1, 4).text() == degree_text(last) == f"{last['degree']:.4f}"
            assert "instant" in d.table.item(0, 4).text()
            d.deleteLater()
        assert info is not None


class TestTheWaterStoredByTheStage:
    N_KW, RISE = 2.0e-3, 5.0

    def _column(self, **kw):
        m = translate.to_engine(cs.column(times=(50.0,), size=1.0, steps=40, **kw))
        quiet = replace(m.stages[0], edge_loads=(), pore_pressures=(0.0,) * m.n_points)
        return m, quiet, (self.RISE,) * m.n_points

    def test_sealed_the_whole_pressure_stays(self):
        m, quiet, up = self._column(porosity=0.4, fluid_bulk=0.4 / self.N_KW)
        out = analysis.run(replace(m, stages=(quiet, replace(quiet, pore_pressures=up))), RUST)
        assert np.abs(np.array(out[1].excess_points) + self.RISE).max() < 1e-9

    def test_drained_the_closed_form(self):
        m, quiet, up = self._column(porosity=0.4, fluid_bulk=0.4 / self.N_KW)
        last = replace(m.stages[1], edge_loads=(), pore_pressures=up)
        got = analysis.run(replace(m, stages=(quiet, last)), RUST)[1].excess_nodes
        cv = tz.cv(k=cs.K, n=0.4, kw=0.4 / self.N_KW)
        s, w = np.polynomial.legendre.leggauss(40)
        for z in (2.0, 5.0, 10.0):
            # p = -(D/T) int_0^T series(z, s) ds: the rise comes in linearly
            want = -self.RISE * sum(0.5 * wi * tz.excess(z, cv * 25.0 * (si + 1.0) / 100.0)
                                    for si, wi in zip(s, w))
            n = next(k for k, (x, y) in enumerate(m.nodes)
                     if abs(x) < 1e-9 and abs(y - (10.0 - z)) < 1e-9)
            assert abs(got[n] - want) < 0.01 * self.RISE, (z, got[n], want)

    def test_incompressible_water_stores_none(self):
        m, quiet, up = self._column()
        last = replace(m.stages[1], edge_loads=(), pore_pressures=up)
        from ogr_fem2d.engine import analysis as an
        kept = an._stored_by_stage
        try:
            a = analysis.run(replace(m, stages=(quiet, last)), RUST)[1]
            an._stored_by_stage = lambda *args: ()
            b = analysis.run(replace(m, stages=(quiet, last)), RUST)[1]
        finally:
            an._stored_by_stage = kept
        assert list(a.excess_nodes) == list(b.excess_nodes)
        assert list(a.displacement) == list(b.displacement)


class TestTheWindows:
    def test_the_table_of_the_stages(self):
        from test_gui_flow_v0065 import _Open
        from PySide6.QtCore import Qt
        with _Open(cs.column()) as o:
            d = o.w.stages_table_dialog(0)
            assert not d.table.item(0, d.EXCESS).flags() & Qt.ItemFlag.ItemIsEditable
            assert d.table.item(1, d.EXCESS).flags() & Qt.ItemFlag.ItemIsEditable
            assert d.changes() == {}
            d.table.item(1, d.EXCESS).setText("7.5")
            assert d.changes()["stages_values"][1]["initial_excess"] == 7.5
            d.table.item(1, d.CONSOLIDATION).setCheckState(Qt.CheckState.Unchecked)
            assert not d.table.item(1, d.EXCESS).flags() & Qt.ItemFlag.ItemIsEditable
            assert d.changes()["stages_values"][1]["initial_excess"] == 0.0
            d.deleteLater()

    def test_the_hydraulic_property(self):
        from ogr_fem2d.gui.dialogs.flow import HydraulicPropertyDialog
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        assert app is not None
        m = c18.column_043(1, size=0.25, steps=2)
        sent = []
        d = HydraulicPropertyDialog(m, lambda kw: sent.append(kw))
        assert d.retention["mv"].isEnabled() and "mv_source" not in d.changes()
        d.mv_source.setCurrentIndex(d.mv_source.findData(md.MV_ELASTICITY))
        assert not d.retention["mv"].isEnabled()
        got = d.changes()
        assert got["mv_source"] == md.MV_ELASTICITY and "mv" not in got
        soil = m.materials[0]
        want = (1 + soil.nu) * (1 - 2 * soil.nu) / (soil.E * (1 - soil.nu))
        assert abs(float(d.retention["mv"].placeholderText()) - want) < 1e-10
        d.deleteLater()

    def test_the_operations(self):
        from ogr_fem2d import api
        ws = api.workspace()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "m.ogrfem2d"
            ogr_file.write(cs.column(), path)
            pid = api.call(ws, "project_open", path=str(path))["project_id"]
            got = api.call(ws, "stage_consolidation", project_id=pid, stage="2",
                           consolidation=True, initial_excess=3.0)
            assert got["initial_excess"] == 3.0
            got = api.call(ws, "hydraulic_property_set", project_id=pid, material="soil",
                           mv_source="elasticity")
            assert got["hydraulic"]["mv_source"] == "elasticity"
