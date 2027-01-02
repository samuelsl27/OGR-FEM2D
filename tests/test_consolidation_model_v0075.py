# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.75 (spec 019, part B: T5 to T8) — the coupling to the pore water in the
model, the file, the translation, the results, the operations and the
report.

Invariants protected:

* **the model's rules** (D5-D7): drainage drained or undrained; Kw needs n,
  n alone does nothing (rule 7); n in (0, 1], Kw > 0; theta in [1/2, 1];
  consolidation true or false;
* **the file, version 14** (D15): what is written is read back; a file of
  version 13 is read drained, with no consolidation and theta 1;
* **the fingerprint**: without a coupling theta, n and Kw are out of it (a
  model without it keeps its fingerprint); with one, they move it;
* **the translation** (D4-D8, D10, D14): a consolidation lasts from the time
  of the stage before to its own; an instant drains nothing; the drained
  nodes are those of the conditions of a head of the flow; the steps of a
  consolidation are the solver's even when every material is elastic; the
  conductivity tensor of K1, K2/K1 and its angle; 1/M = n/Kw; the refusals
  (a consolidation without its time or not after the stage before, an
  instant with another time, a transient flow with a consolidation, the SSR
  of a coupled stage); a model without a coupling reaches the engine as
  before;
* **the results** (D11): the excess per node and per point in the file, the
  pore pressure the total one, the quantity ``excess_pore_pressure``; none
  of it without a coupling;
* **the operations** (D15): drainage_set, stage_consolidation and theta in
  analysis_configure, each one step to undo;
* **the report**: a section of the consolidation, with the results; none
  without a coupling.
"""
from __future__ import annotations

import math
import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np

import _consolidation as cs
from ogr_fem2d import api
from ogr_fem2d.model import fingerprint, ogr_file, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.report import info
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import quantities as qt
from ogr_fem2d.results import queries, store


def _rules(m) -> set[str]:
    return {p.rule for p in md.problems(m)}


def _soil(m, **changes):
    return replace(m, materials=(replace(m.materials[0], **changes),))


def _refused(m, words: str):
    try:
        translate.to_engine(m)
    except md.ModelError as err:
        assert any(words in p.message for p in err.problems), err
    else:
        raise AssertionError(f"not refused: {words}")


class TestTheModel:
    def test_the_rules(self):
        m = cs.column(mesh=False)
        assert "consolidation" not in _rules(m)
        for changes in (dict(drainage="sometimes"), dict(fluid_bulk=2e6),
                        dict(porosity=0.4), dict(porosity=1.5, fluid_bulk=2e6),
                        dict(porosity=0.4, fluid_bulk=-1.0)):
            assert "consolidation" in _rules(_soil(m, **changes)), changes
        assert "consolidation" not in _rules(_soil(m, porosity=0.4, fluid_bulk=2.2e6))
        assert "consolidation" in _rules(replace(m, solver=replace(m.solver, theta=0.4)))
        assert "consolidation" in _rules(replace(m, stages=(replace(m.stages[0],
                                                                    consolidation=1),)
                                                 + m.stages[1:]))

    def test_the_file_version_14(self):
        m = _soil(cs.column(theta=0.75), porosity=0.4, fluid_bulk=2.2e6)
        d = ogr_file.to_dict(m)
        assert d["format_version"] == 36
        back = ogr_file.from_dict(d)
        assert back.materials[0].drainage == md.UNDRAINED
        assert (back.materials[0].porosity, back.materials[0].fluid_bulk) == (0.4, 2.2e6)
        assert [s.consolidation for s in back.stages] == [False, True, True]
        assert back.solver.theta == 0.75
        assert ogr_file.to_dict(back) == d

    def test_a_file_of_version_13(self):
        import _format
        d = _format.as_version_14(ogr_file.to_dict(cs.column(drainage=md.DRAINED, mesh=False)))
        d["format_version"] = 13
        for s in d["stages"]:
            s.pop("consolidation")
        d["solver"].pop("theta")
        for x in d["materials"]:
            for key in ogr_file.UNDRAINED_KEYS:
                x["water"].pop(key)
        m = ogr_file.from_dict(d)
        assert m.materials[0].drainage == md.DRAINED and m.materials[0].porosity is None
        assert not any(s.consolidation for s in m.stages) and m.solver.theta == 1.0

    def test_the_fingerprint(self):
        plain = cs.column(drainage=md.DRAINED, mesh=False)
        plain = replace(plain, stages=tuple(replace(s, consolidation=False) for s in plain.stages))
        assert not translate.consolidates(plain)
        f0 = fingerprint.model_fingerprint(plain)
        assert fingerprint.model_fingerprint(replace(plain, solver=replace(plain.solver,
                                                                           theta=0.6))) == f0
        assert fingerprint.model_fingerprint(_soil(plain, porosity=0.4, fluid_bulk=2e6)) == f0
        coupled = cs.column(mesh=False)
        f1 = fingerprint.model_fingerprint(coupled)
        assert f1 != f0
        assert fingerprint.model_fingerprint(replace(coupled, solver=replace(coupled.solver,
                                                                             theta=0.6))) != f1
        assert fingerprint.model_fingerprint(_soil(coupled, porosity=0.4,
                                                   fluid_bulk=2e6)) != f1


class TestTheTranslation:
    def test_durations_drained_nodes_and_steps(self):
        m = cs.column(times=(10.0, 100.0), steps=4)
        e = translate.to_engine(m)
        assert [s.duration for s in e.stages] == [0.0, 10.0, 90.0]
        assert e.stages[0].drained == () and e.stages[0].steps == 1
        H = max(y for _x, y in m.mesh.nodes)
        top = {n for n, (_x, y) in enumerate(m.mesh.nodes) if y == H}
        assert set(e.stages[1].drained) == top == set(e.stages[2].drained)
        assert [s.steps for s in e.stages[1:]] == [4, 4]             # elastic, still 4
        assert e.materials[0].permeability == (cs.K, cs.K, 0.0)
        assert e.materials[0].undrained and e.materials[0].storage == 0.0
        assert e.water_unit_weight == m.water.gamma_w

    def test_the_conductivity_tensor_and_the_storage(self):
        h = md.Hydraulic(ks=2e-6, k2_k1=0.25, angle=30.0)
        kxx, kyy, kxy = translate.permeability(h)
        c, s = math.cos(math.radians(30.0)), math.sin(math.radians(30.0))
        k1, k2 = 2e-6, 0.5e-6
        # the tensor R diag(k1, k2) R^T: K1 along the angle, K2 across it
        assert math.isclose(kxx, k1 * c * c + k2 * s * s, rel_tol=1e-14)
        assert math.isclose(kyy, k1 * s * s + k2 * c * c, rel_tol=1e-14)
        assert math.isclose(kxy, (k1 - k2) * s * c, rel_tol=1e-14)
        assert math.isclose(kxx * c * c + kyy * s * s + 2 * kxy * s * c, k1, rel_tol=1e-13)
        mat = replace(cs.column(mesh=False).materials[0], porosity=0.4, fluid_bulk=2e6)
        assert translate.pore_water(mat)["storage"] == 0.4 / 2e6

    def test_the_refusals(self):
        m = cs.column()
        no_time = replace(m, stages=m.stages[:1] + (replace(m.stages[1], time=None),)
                          + m.stages[2:])
        _refused(no_time, "needs its time")
        backwards = replace(m, stages=m.stages[:2] + (replace(m.stages[2], time=5.0),))
        _refused(backwards, "needs its time")
        other = replace(m, stages=(replace(m.stages[0], time=3.0),) + m.stages[1:])
        _refused(other, "is an instant")
        transient = replace(m, flow=replace(m.flow, transient=True))
        _refused(transient, "transient flow")
        ssr = replace(m, ssr=md.SsrSettings(active=True, stage="2"))
        try:
            translate.ssr_input(ssr)
        except md.ModelError as err:
            assert any(p.rule == "consolidation" for p in err.problems)
        else:
            raise AssertionError("the SSR of a coupled stage was not refused")

    def test_without_a_coupling_nothing_reaches_the_engine(self):
        m = cs.column(drainage=md.DRAINED)
        m = replace(m, stages=tuple(replace(s, consolidation=False, time=None) for s in m.stages))
        e = translate.to_engine(m)
        assert all(x.permeability is None and not x.undrained for x in e.materials)
        assert all(s.duration == 0.0 and s.drained == () for s in e.stages)


def _calculated(m, tmp):
    path = Path(tmp) / "m.ogrfem2d"
    ogr_file.write(m, path)
    calc.calculate(m, path)
    return path, store.read(calc.results_path(path))


class TestTheResults:
    def test_the_excess_in_the_file_and_the_queries(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = cs.column(times=(20.0,))
            _path, r = _calculated(m, tmp)
            nodes0, points0 = r.excess(0)
            assert np.allclose(nodes0, cs.Q, atol=1e-10)            # the instant: q
            assert r.consolidation(0)["duration"] == 0.0
            got = r.consolidation(1)                    # and its degree (spec 041, D7)
            assert {k: got[k] for k in ("duration", "theta", "coupled")} == {
                "duration": 20.0, "theta": 1.0, "coupled": len(m.mesh.elements)}
            nodes1, points1 = r.excess(1)
            assert 0.0 < np.nanmax(points1) < cs.Q
            # no water of the stage: the pore pressure is the excess
            assert np.allclose(r.pore_pressure(1), points1, equal_nan=True)
            v = queries.View(r, 1)
            assert np.allclose(v.point_values("excess_pore_pressure"), points1)
            ids = {e.quantity for e in queries.summary(v).extremes}
            assert "excess_pore_pressure" in ids and "pore_pressure" in ids

    def test_none_of_it_without_a_coupling(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = cs.column(drainage=md.DRAINED)
            m = replace(m, stages=tuple(replace(s, consolidation=False, time=None)
                                        for s in m.stages))
            _path, r = _calculated(m, tmp)
            assert r.excess(0) is None and r.consolidation(0) is None
            ids = {e.quantity for e in queries.summary(queries.View(r, 0)).extremes}
            assert "excess_pore_pressure" not in ids
            assert qt.get("excess_pore_pressure").kind == qt.EXCESS


class TestTheOperations:
    def test_each_one_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = cs.column(drainage=md.DRAINED)
            m = replace(m, stages=tuple(replace(s, consolidation=False, time=None)
                                        for s in m.stages))
            path = Path(tmp) / "m.ogrfem2d"
            ogr_file.write(m, path)
            ws = api.workspace()
            pid = api.call(ws, "project_open", path=str(path))["project_id"]

            def model():
                with ws.reading(pid, "test") as held:
                    return held.model
            got = api.call(ws, "drainage_set", project_id=pid, material="soil",
                           drainage="undrained", porosity=0.45, fluid_bulk=2.2e6)
            assert got["drainage"] == "undrained" and model().materials[0].fluid_bulk == 2.2e6
            api.call(ws, "drainage_set", project_id=pid, material="soil",
                     clear=["porosity", "fluid_bulk"])
            assert model().materials[0].porosity is None
            got = api.call(ws, "stage_consolidation", project_id=pid, stage="2",
                           consolidation=True, time=30.0)
            assert got["time"] == 30.0 and model().stages[1].consolidation
            got = api.call(ws, "analysis_configure", project_id=pid, theta=0.5)
            assert got["settings"]["theta"] == 0.5 and model().solver.theta == 0.5
            api.call(ws, "project_history", project_id=pid, action="undo")
            assert model().solver.theta == 1.0
            from ogr_core.api import InvalidArgument, NotFound
            try:
                api.call(ws, "drainage_set", project_id=pid, material="soil", drainage="half")
            except (NotFound, InvalidArgument) as err:
                assert "half" in str(err)
            else:
                raise AssertionError("an unknown drainage was taken")


class TestTheReport:
    def test_the_section(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = cs.column(times=(20.0,))
            path, _r = _calculated(m, tmp)
            opened = calc.open_results(path, m)
            sections = {s.key: s for s in info.report(m, opened)}
            rows = sections["consolidation"].rows
            # two stages, two results and the degree of the second (spec 041, D7)
            assert len(rows) == 2 + 2 + 1
            plain = replace(m, materials=(replace(m.materials[0], drainage=md.DRAINED),),
                            stages=tuple(replace(s, consolidation=False, time=None)
                                         for s in m.stages))
            assert "consolidation" not in {s.key for s in info.report(plain)}
