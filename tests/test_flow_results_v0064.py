# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.64 (spec 017, part B: T6 to T9; D10, D12 to D14) — the flow in the
results, its questions, its operations, the report and the opening of a
``.ogr`` of OGR Slip2D.

Invariants protected (each against its closed form, written here):

* **the file**: a stage with flow keeps it (the head at every node, the
  triangles of the flow, the velocity...) and reads it back as it was; a
  stage without flow has none;
* **the flux across a section** of the 1-D confined flow is k (H1 - H2)/L
  times the depth, exact, positive to the left of the way the polyline is
  drawn, also along the sides shared by two triangles (their mean) and on
  a polyline of two pieces;
* **the balance**: what enters by the heads leaves by the heads, the
  imbalance at rounding; with an infiltration q over L, what is applied is
  q L and the heads take it out;
* **the flow lines** of a uniform field are straight (the core's tracer
  traces them as they are since OGR Core 0.2.25, which made it independent
  of their scale: see results/flow.py);
* **the free surface** of a level of water at y = 2 is the line y = 2;
* **the field** of a quantity of the nodes is continuous (each node, one
  value), of the triangles constant in each; a stage without flow says so;
* **the operations** (flow_results, flow_section, flow_lines, flow_run,
  results_field of a quantity of the flow) and the report;
* **D12**: a total head over the ground where no water table ponds is said,
  not on a side of the model, and not with the water table at its level;
* **D14**: the hydraulic property and the method come from OGR Slip2D; the
  Simple function comes constant, said; its conditions do not come, said.

Teeth (mutations, each caught): the normal of the section to the right; the
mean of a shared side dropped (counted twice); the lines without the
scaling; the ponding warning on the sides of the model; the Simple function
kept.
"""
from __future__ import annotations

import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np

import _flow
from ogr_fem2d import api
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import import_slip2d, ogr_file, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.report import info
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import drawing, store
from ogr_fem2d.results import flow as rflow

Q = _flow.KS * 3.0 / 10.0 * 4.0          # k (H1 - H2) / L times the depth


def _calculated(m, tmp):
    m = translate.mesh(m)
    path = Path(tmp) / "m.ogrfem2d"
    ogr_file.write(m, path)
    calc.calculate(m, path)
    return m, path, store.read(calc.results_path(path))


class TestTheFile:
    def test_written_and_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            m, _p, r = _calculated(_flow.rectangle(npe=6), tmp)
            d = r.flow(0)
            assert d is not None and d["converged"] and d["solved_in"] == 0
            xs = np.array([p[0] for p in m.mesh.nodes])
            assert np.max(abs(d["head"] - (8.0 - 0.3 * xs))) < 1e-11
            assert d["triangles"].shape == (4 * len(m.mesh.elements), 3)
            assert d["velocity"].shape == (len(d["triangles"]), 2)
            assert np.allclose(d["permeability"], _flow.KS)

    def test_a_stage_without_flow(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = _flow.rectangle()
            dry = replace(m, materials=(replace(m.materials[0], pore_pressure=md.PORE_NONE),))
            _m, _p, r = _calculated(dry, tmp)
            assert r.flow(0) is None
            try:
                rflow.FlowView(r, 0)
            except ValueError as err:
                assert "no flow" in str(err)
            else:
                raise AssertionError("a view of no flow")


class TestTheQuestions:
    def test_the_section(self):
        with tempfile.TemporaryDirectory() as tmp:
            _m, _p, r = _calculated(_flow.rectangle(npe=6), tmp)
            v = rflow.FlowView(r, 0)
            for line in ([(5.0, 4.0), (5.0, 0.0)], [(3.3, 4.0), (3.3, 0.0)],
                         [(2.0, 4.0), (6.0, 2.0), (4.0, 0.0)], [(5.0, 5.0), (5.0, -1.0)]):
                assert abs(v.section(line) - Q) < 1e-10 * Q, line
            assert abs(v.section([(5.0, 0.0), (5.0, 4.0)]) + Q) < 1e-10 * Q
            assert v.section([(1.0, 1.0), (9.0, 1.0)]) < 1e-12 * Q
            # along a side two triangles share: once, not twice
            sides = {}
            for tri in v.tris:
                for i in range(3):
                    key = tuple(sorted((int(tri[i]), int(tri[(i + 1) % 3]))))
                    sides[key] = sides.get(key, 0) + 1
            a, b = next(k for k, c in sides.items() if c == 2
                        and abs(v.nodes[k[0]][1] - v.nodes[k[1]][1]) > 0.1)
            pa, pb = v.nodes[a], v.nodes[b]
            d = pb - pa
            expected = _flow.KS * 0.3 * (-d[1])                  # v_x n_x l, n = (-dy, dx)/l
            assert abs(v.section([tuple(pa), tuple(pb)]) - expected) < 1e-10 * abs(expected)

    def test_the_balance(self):
        with tempfile.TemporaryDirectory() as tmp:
            _m, _p, r = _calculated(_flow.rectangle(), tmp)
            b = rflow.FlowView(r, 0).balance()
            assert abs(b.head_in - Q) < 1e-10 * Q and abs(b.imbalance) < 1e-12 * Q
            q = 2e-6
            m = _flow.with_condition(_flow.rectangle(), _flow.cond(
                md.INFILTRATION, md.Span("ext", (10.0, 4.0), (0.0, 4.0)), value=q))
        with tempfile.TemporaryDirectory() as tmp:
            _m, _p, r = _calculated(m, tmp)
            b = rflow.FlowView(r, 0).balance()
            assert abs(b.applied_in - q * 10.0) < 1e-12 and abs(b.imbalance) < 1e-10 * q * 10.0

    def test_lines_and_the_free_surface(self):
        with tempfile.TemporaryDirectory() as tmp:
            _m, _p, r = _calculated(_flow.rectangle(npe=6), tmp)
            v = rflow.FlowView(r, 0)
            for start in ((1.0, 2.0), (5.5, 0.7), (8.0, 3.1)):
                line = v.lines([start])[0]
                assert len(line) > 5 and max(abs(y - start[1]) for _x, y in line) < 1e-9
                assert min(x for x, _y in line) < 1e-9 and max(x for x, _y in line) > 10 - 1e-9
            assert len(v.many_lines(4)) == 4
        with tempfile.TemporaryDirectory() as tmp:
            _m, _p, r = _calculated(_flow.rectangle(h_left=2.0, h_right=2.0, npe=6), tmp)
            pieces = rflow.FlowView(r, 0).free_surface()
            assert pieces and max(abs(y - 2.0) for piece in pieces for _x, y in piece) < 1e-9

    def test_the_field(self):
        with tempfile.TemporaryDirectory() as tmp:
            m, _p, r = _calculated(_flow.rectangle(npe=6), tmp)
            v = rflow.FlowView(r, 0)
            f = v.field("total_head")
            xs = f.xy[:, 0]
            assert np.max(abs(f.values - (8.0 - 0.3 * xs))) < 1e-11
            g = v.field("discharge_x")
            assert np.allclose(g.values, _flow.KS * 0.3) and len(g.values) == 3 * len(v.tris)
            p = v.field("flow_pressure")
            assert np.max(abs(p.values - 9.81 * (8.0 - 0.3 * xs - p.xy[:, 1]))) < 1e-9
            assert abs(v.at("total_head", 2.5, 1.0) - 7.25) < 1e-11
            from ogr_fem2d.results.queries import View
            drawn = drawing.field(View(r, 0), "total_head")
            assert drawing.value_range(View(r, 0), "total_head", drawn=drawn) == (5.0, 8.0)


class TestTheOperations:
    def test_each(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = ed.add_discharge_section(_flow.rectangle(npe=6), [(5, 0), (5, 4)], "S1")
            _m, path, _r = _calculated(m, tmp)
            ws = api.workspace()
            pid = api.call(ws, "project_open", path=str(path))["project_id"]
            got = api.call(ws, "flow_results", project_id=pid)
            assert got["converged"] and got["head"] == [5.0, 8.0]
            assert abs(got["sections"][0]["flux"] + Q) < 1e-10 * Q
            assert abs(got["balance"]["imbalance"]) < 1e-12 * Q
            sec = api.call(ws, "flow_section", project_id=pid, vertices=[[5, 4], [5, 0]])
            assert abs(sec["flux"] - Q) < 1e-10 * Q
            lines = api.call(ws, "flow_lines", project_id=pid, points_xy=[[1, 2]])
            assert len(lines["lines"]) == 1
            field = api.call(ws, "results_field", project_id=pid, quantity="pressure_head")
            assert field["unit"] == "length" and field["range"][1] == 8.0
            run = api.call(ws, "flow_run", project_id=pid)
            assert run["stages"][0]["balance"]["inflow"] > 0.0
            from ogr_core.api import InvalidArgument
            try:
                api.call(ws, "flow_lines", project_id=pid)
            except InvalidArgument as err:
                assert "points_xy or count" in str(err)
            else:
                raise AssertionError("flow_lines without points or count")

    def test_the_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            m, path, _r = _calculated(ed.add_discharge_section(_flow.rectangle(),
                                                               [(5, 0), (5, 4)], "S1"), tmp)
            sections = {s.key: s for s in info.report(m, calc.open_results(path, m))}
            rows = [(str(a), str(b)) for a, b in sections["flow"].rows]
            assert any("converged yes" in b and "ignored: -" in b and "ponds: -" in b
                       for _a, b in rows)
            assert any("section S1" in a for a, _b in rows)


class TestPonding:
    def _ponding(self, m):
        return translate.to_engine_with_flow(translate.mesh(m))[1][0].notes["ponding"]

    def test_over_the_ground_and_not_on_the_sides(self):
        m = _flow.rectangle(h_left=6.0)
        top = _flow.cond(md.TOTAL_HEAD, md.Span("ext", (5.0, 4.0), (0.0, 4.0)), value=6.0)
        assert self._ponding(m) == []
        assert self._ponding(_flow.with_condition(m, top)) == [2]
        table = md.WaterSurface("w", md.WATER_TABLE, ((-1.0, 6.0), (11.0, 6.0)))
        dry = replace(m.materials[0], id="dry", pore_pressure=md.WATER_TABLE,
                      water_surfaces=("w",), hydraulic=md.Hydraulic(ks=1e-5))
        wet = replace(_flow.with_condition(m, top), water_surfaces=(table,),
                      materials=m.materials + (dry,),
                      boundaries=m.boundaries + (md.Boundary("cut", md.MATERIAL,
                                                             ((0.0, 2.0), (10.0, 2.0)), False),),
                      assignments=(md.Assignment((5.0, 3.0), "soil", (False,)),
                                   md.Assignment((5.0, 1.0), "dry", (False,))))
        wet = replace(wet, boundaries=(replace(wet.boundaries[0], vertices=(
            (0.0, 0.0), (5.0, 0.0), (10.0, 0.0), (10.0, 2.0), (10.0, 4.0), (5.0, 4.0),
            (0.0, 4.0), (0.0, 2.0))),) + wet.boundaries[1:])
        assert self._ponding(wet) == []


class TestFromSlip2D:
    def _project(self, model="gardner"):
        from ogr_core.geometry.boundary import Boundary
        from ogr_core.geometry.boundary_type import BoundaryType
        from ogr_core.geometry.primitives import Polyline, Vertex as V
        from ogr_core.hydraulic import HydraulicProperties, PermeabilityModel
        from ogr_core.materials import Material, PorePressureType
        from ogr_core.materials.builtin_models import MohrCoulomb
        from ogr_core.project.project import Project
        p = Project("dique")
        p.add_boundary(Boundary(polyline=Polyline([V(0, 0), V(20, 0), V(20, 12), V(0, 12)],
                                                  closed=True), btype=BoundaryType.EXTERNAL))
        soil = Material(name="soil", strength=MohrCoulomb(cohesion=10.0, friction_angle=30.0),
                        unit_weight=20.0, pore_pressure=PorePressureType.FEM_SEEPAGE)
        soil.hydraulic = HydraulicProperties(ks=2e-6, k2_k1=0.5, k1_angle_deg=10.0,
                                             model=PermeabilityModel(model), gardner_a=2.0,
                                             gardner_n=3.0)
        p.materials = [soil]
        p.assign_material_at(10, 6, soil.id)
        p.settings.groundwater.method = "fea_steady"
        return p

    def _open(self, project):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "dique.ogr"
            project.save(path)
            return import_slip2d.open_slip2d(path)

    def test_the_property_and_the_method(self):
        m, report = self._open(self._project())
        x = m.materials[0]
        assert x.pore_pressure == md.PORE_FEM
        # with the retention and mv of its file since spec 018 (D16)
        gw = 9.81
        assert x.hydraulic == md.Hydraulic(ks=2e-6, k2_k1=0.5, angle=10.0, model="gardner",
                                           gardner_a=2.0, gardner_n=3.0, kr_min=1e-6,
                                           wc_sat=0.4, wc_res=0.05, wc_alpha=0.036, wc_n=1.56,
                                           mv=1e-5 / gw)
        brought = [str(s) for s in report.brought]
        assert any("hydraulic properties" in s for s in brought)
        assert any("nodes of its own mesh" in str(s) for s in report.not_brought)

    def test_the_simple_function_comes_constant(self):
        m, report = self._open(self._project("simple"))
        assert m.materials[0].hydraulic.model == "constant"
        assert m.materials[0].hydraulic.gardner_a is None
        assert any("Simple" in str(s) for s in report.changed)


class TestTheRing:
    def test_a_flow_of_the_whole_ring(self):
        """In axisymmetry a flow at a vertex is of the whole ring (D2): the
        core gets it over 2 pi, and the balance gives back what was given.
        Without a core that solves in axisymmetry, nothing to measure."""
        from ogr_fem2d.model import flow
        if not flow.CORE_AXISYMMETRIC:
            return
        q = 3e-5
        m = replace(_flow.with_condition(_flow.rectangle(), _flow.cond(
            md.NODAL_FLOW, vertex=(5.0, 0.0), value=q)), analysis=md.AXISYMMETRIC)
        m = translate.mesh(m)
        sf = _flow.solve(m)[0]
        b = rflow.FlowView(None, 0, rflow.as_stored(sf, len(m.mesh.nodes), m), m.mesh.nodes,
                           [0] * len(m.mesh.elements)).balance()
        assert abs(b.applied_in - q) < 1e-15 and abs(b.imbalance) < 1e-12 * b.inflow
        assert sum(sf.conditions.flows.values()) == q / flow.RING
