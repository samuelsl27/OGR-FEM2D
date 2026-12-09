# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.70 (spec 018, part B: T7 to T9; D13 to D16) — the transient and the
suction in the results, their operations, the report and the opening of a
``.ogr`` of OGR Slip2D.

Invariants protected (each against its closed form, written here):

* **the file**: each stage of a transient keeps its time, its steps, its dt
  and its water (in the notes of its flow); every triangle its water
  content and its degree of saturation, theta of van Genuchten (1980) at
  the pressure head of its centre written out here, and Sr = theta /
  theta_s; 1 where the triangle is saturated; NaN for a material without
  retention, and in a file of before spec 018 (no such fields);
* **the history** of a point gives the time of every stage;
* **the operations**: stage_time; flow_settings with the transient;
  hydraulic_property_set with the retention and mv; hydraulic_set with chi,
  each one step of undo; an unknown initial field or chi, refused by name;
* **the report** says the transient of every stage and the points whose
  suction a chi takes;
* **D16**: the retention and mv = Ss / gamma_w of a material of OGR Slip2D
  come; with the van Genuchten function, its alpha and n.

Teeth (mutations, each caught): Sr with theta_r; the centre of a triangle
at its first node; the time left out of the history.
"""
from __future__ import annotations

import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np

import _transient as tr
from ogr_fem2d import api
from ogr_fem2d.model import import_slip2d, ogr_file, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.report import info
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import flow as rflow
from ogr_fem2d.results import queries, store


def _calculated(m, tmp):
    m = translate.mesh(m)
    path = Path(tmp) / "m.ogrfem2d"
    ogr_file.write(m, path)
    calc.calculate(m, path)
    return m, path, store.read(calc.results_path(path))


def _theta(psi, ts=0.4, tr_=0.05, alpha=1.0, n=2.0):
    if psi <= 0.0:
        return ts
    return tr_ + (ts - tr_) * (1.0 + (alpha * psi) ** n) ** -(1.0 - 1.0 / n)


def _unsaturated():
    """An aquifer from y = -1 to 1.5 with heads near 0: its top is dry."""
    return tr.aquifer(times=(0.0, 500.0, 1500.0), left=(0.2, 1.0, 1.0), right=(0.2, 0.2, 0.2),
                      depth=2.5, top=1.5)


class TestTheFile:
    def test_the_stages_and_their_water(self):
        with tempfile.TemporaryDirectory() as tmp:
            m, _p, r = _calculated(_unsaturated(), tmp)
            for k, t in enumerate((0.0, 500.0, 1500.0)):
                notes = r.flow(k)["notes"]
                assert notes["time"] == t and notes["time_steps"] == (0 if k == 0 else 20)
                assert ("storage_change" in notes) and notes["stored_water"] > 0.0
            d = r.flow(2)
            nodes = np.asarray(r.mesh().nodes)
            tris = d["triangles"]
            p = d["head"][tris] - nodes[tris][:, :, 1]
            centre = p.mean(axis=1)
            want = np.array([_theta(-c) for c in centre])
            assert np.max(np.abs(d["water_content"] - want)) < 1e-14
            assert np.max(np.abs(d["saturation"] - want / 0.4)) < 1e-14
            assert np.any(d["saturation"] < 0.9) and np.any(d["saturation"] == 1.0)
            fv = rflow.FlowView(r, 2)
            assert np.array_equal(fv.per_triangle("saturation"), d["saturation"])

    def test_without_retention_and_before(self):
        m = tr.aquifer(flow=md.FlowSettings())
        m = replace(m, materials=(replace(m.materials[0], hydraulic=md.Hydraulic(ks=tr.KS)),))
        with tempfile.TemporaryDirectory() as tmp:
            _m, _p, r = _calculated(m, tmp)
            d = r.flow(0)
            assert np.all(np.isnan(d["water_content"])) and "time" not in d["notes"]
            data = {k: v for k, v in d.items() if k not in store.FLOW_OPTIONAL}
            fv = rflow.FlowView(None, 0, data, r.mesh().nodes, r.mesh().element_material)
            assert np.all(np.isnan(fv.per_triangle("water_content")))

    def test_the_history_has_the_times(self):
        with tempfile.TemporaryDirectory() as tmp:
            _m, _p, r = _calculated(tr.aquifer(), tmp)
            h = queries.history(r, "sigma_yy", 5.0, -0.5)
            assert [s.time for s in h.stages] == [0.0, 100.0, 1000.0]


class TestTheOperations:
    def test_each_one_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = translate.mesh(tr.aquifer(flow=md.FlowSettings()))
            path = Path(tmp) / "m.ogrfem2d"
            ogr_file.write(m, path)
            ws = api.workspace()
            pid = api.call(ws, "project_open", path=str(path))["project_id"]

            def model():
                with ws.reading(pid, "test") as held:
                    return held.model
            api.call(ws, "stage_time", project_id=pid, stage="2", time=150.0)
            assert model().stages[1].time == 150.0
            got = api.call(ws, "flow_settings", project_id=pid, transient=True,
                           initial="pressure_head", initial_pressure_head=2.0, time_steps=5,
                           step_iterations=9)
            assert got["settings"]["transient"] and got["settings"]["time_steps"] == 5
            api.call(ws, "flow_settings", project_id=pid, initial="steady")
            assert model().flow.initial_pressure_head is None
            api.call(ws, "hydraulic_property_set", project_id=pid, material="soil", mv=3e-3,
                     wc_n=2.5)
            h = model().materials[0].hydraulic
            assert h.mv == 3e-3 and h.wc_n == 2.5
            api.call(ws, "hydraulic_set", project_id=pid, material="soil", chi="khalili",
                     chi_se=6.0)
            assert (model().materials[0].chi, model().materials[0].chi_se) == ("khalili", 6.0)
            api.call(ws, "hydraulic_set", project_id=pid, material="soil", chi="bishop")
            assert model().materials[0].chi_se is None
            undo = api.call(ws, "project_history", project_id=pid)["undo"]
            assert undo[-1] == "Change water" or len(undo) >= 6
            api.call(ws, "project_history", project_id=pid, action="undo")
            assert model().materials[0].chi == "khalili"
            from ogr_core.api import NotFound, InvalidArgument
            for name, kw in (("flow_settings", dict(initial="frozen")),
                             ("hydraulic_set", dict(material="soil", chi="aitchison"))):
                try:
                    api.call(ws, name, project_id=pid, **kw)
                except (NotFound, InvalidArgument) as err:
                    assert "frozen" in str(err) or "aitchison" in str(err)
                else:
                    raise AssertionError(name)

    def test_the_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = _unsaturated()
            m = replace(m, materials=(replace(m.materials[0], chi="bishop"),))
            m, path, _r = _calculated(m, tmp)
            sections = {s.key: s for s in info.report(m, calc.open_results(path, m))}
            rows = [(str(a), str(b)) for a, b in sections["flow"].rows]
            assert any("the transient" in a and "time 1500 s" in b for a, b in rows), rows
            assert any("a chi takes" in a for a, _b in rows)
            deciding = [str(a) for a, *_ in translate.flow_values(m)]
            assert any("retention" in a for a in deciding) and any("mv" in a for a in deciding)


class TestFromSlip2D:
    def test_the_retention_and_mv(self):
        from ogr_core.hydraulic import HydraulicProperties, PermeabilityModel

        class Report:
            changed: list = []
        h = HydraulicProperties(ks=2e-6, model=PermeabilityModel.GARDNER, gardner_a=2.0,
                                gardner_n=3.0, wc_sat=0.35, wc_res=0.02, wc_alpha=0.8,
                                vg_n=1.9, specific_storage=2e-4)
        got = import_slip2d.hydraulic_of(h, "'s'", Report(), 10.0)
        assert (got.wc_sat, got.wc_res, got.wc_alpha, got.wc_n) == (0.35, 0.02, 0.8, 1.9)
        assert abs(got.mv - 2e-5) < 1e-18 and md.hydraulic_problems(got) == []
        vg = HydraulicProperties(ks=2e-6, model=PermeabilityModel.VAN_GENUCHTEN, vg_alpha=1.5,
                                 vg_n=2.2, wc_sat=0.35, wc_res=0.02, wc_alpha=0.8)
        got = import_slip2d.hydraulic_of(vg, "'s'", Report(), 10.0)
        assert got.vg_alpha == 1.5 and got.wc_alpha is None and got.wc_n is None
        assert got.has_retention()
