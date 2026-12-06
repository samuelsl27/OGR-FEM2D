# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.32 (spec 010, T9; D3, D10, D11) — opening a ``.ogr`` of OGR Slip2D
brings its water, with the meaning it has there (P07).

The project is the slope of Arai and Tagyo (1985), example 3 (SLP-12, case
005 of OGR Slip2D, case 023 here), built with the core this program pins:
its water table and its material with the pore pressure of a water table
that names no surface. A second material and a grid try the rest.

Invariants protected:

* **the water comes**: the water surfaces (a polyline drawn from right to
  left turned round, and said); gamma_w, the default Hu and the automatic
  Hu; the grid with the kind of its groundwater method and its
  interpolator; the water of every material (method, Hu, ru, the grid
  switch, the saturated weight);
* **D11**: a material that named no surface takes the one the core
  resolves, written, and the report says so;
* **the same u as OGR Slip2D**: at every integration point of the FEM model
  opened (meshed, with E and nu given) the pore pressure is the core's
  ``pore_pressure_at`` on the Slip2D project at that point, bit for bit
  (the rule is the same function, D2);
* **what does not come is said**: the suction of a grid (D10), a finite-
  element pore pressure, the drawdown, the excess pore pressure.
"""
from __future__ import annotations

import tempfile
from pathlib import Path

from ogr_core.geometry.boundary import Boundary
from ogr_core.geometry.boundary_type import BoundaryType
from ogr_core.geometry.primitives import Polyline, Vertex
from ogr_core.hydraulic.pore_pressure import pore_pressure_at
from ogr_core.hydraulic.water_pressure_grid import WaterPressureGrid
from ogr_core.materials import Material, PorePressureType
from ogr_core.materials.builtin_models import MohrCoulomb
from ogr_core.project.project import Project

from ogr_fem2d.engine.initial_stress import integration_point_coordinates
from ogr_fem2d.model import edit, import_slip2d, translate
from ogr_fem2d.model import model as md

V = Vertex
TABLE = [(0, 15), (18, 15), (30, 23), (48, 29), (66, 32)]


def _arai_tagyo(table=TABLE):
    p = Project("arai-tagyo-3")
    p.add_boundary(Boundary(polyline=Polyline([V(0, 0), V(66, 0), V(66, 35), V(48, 35),
                                               V(18, 15), V(0, 15)], closed=True),
                            btype=BoundaryType.EXTERNAL))
    p.add_boundary(Boundary(polyline=Polyline([V(x, y) for x, y in table]),
                            btype=BoundaryType.WATER_TABLE))
    soil = Material(name="soil", strength=MohrCoulomb(cohesion=41.65, friction_angle=15.0),
                    unit_weight=18.82, pore_pressure=PorePressureType.WATER_TABLE)
    p.materials = [soil]
    p.assign_material_at(40, 10, soil.id)
    return p


def _open(project):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "talud.ogr"
        project.save(path)
        return import_slip2d.open_slip2d(path)


class TestTheWaterComes:
    def test_arai_and_tagyo(self):
        m, report = _open(_arai_tagyo())
        assert [(s.id, s.kind, s.vertices) for s in m.water_surfaces] == [
            ("w1", md.WATER_TABLE, tuple((float(x), float(y)) for x, y in TABLE))]
        soil = m.materials[0]
        assert (soil.pore_pressure, soil.water_surfaces, soil.hu, soil.auto_hu) == (
            md.WATER_TABLE, ("w1",), None, False)
        assert (m.water.gamma_w, m.water.default_hu, m.water.auto_hu, m.water.grid) == (
            9.81, 1.0, False, None)
        assert any("1 water table" in x for x in report.brought)
        # D11: the material named no surface; the core's is written, and said
        assert any("takes w1, the first of its kind" in x for x in report.changed)
        assert md.problems(m) == []

    def test_turned_round(self):
        m, report = _open(_arai_tagyo(list(reversed(TABLE))))
        assert m.water_surfaces[0].vertices[0] == (0.0, 15.0)
        assert any("turned round" in x for x in report.changed)

    def test_the_rest_and_what_does_not_come(self):
        p = _arai_tagyo()
        p.add_boundary(Boundary(polyline=Polyline([V(0, 20), V(66, 20)]),
                                btype=BoundaryType.PIEZOMETRIC))
        p.settings.groundwater.pore_fluid_unit_weight = 10.0
        p.settings.groundwater.default_hu = 0.9
        p.settings.groundwater.method = "grid_pressure_head"
        p.settings.groundwater.rapid_drawdown = True
        p.water_pressure_grid = WaterPressureGrid([(0.0, 0.0, 5.0), (66.0, 0.0, 6.0),
                                                   (30.0, 30.0, 1.0)], interpolation="idw",
                                                  allow_suction=True)
        soil = p.materials[0]
        soil.pore_pressure = PorePressureType.RU_COEFFICIENT
        soil.ru = 0.3
        soil.use_grid = False
        soil.sat_unit_weight = 20.0
        soil.use_sat_unit_weight = True
        m, report = _open(p)
        soil = m.materials[0]
        assert (soil.pore_pressure, soil.ru, soil.use_grid, soil.sat_unit_weight,
                soil.use_sat_unit_weight) == (md.PORE_RU, 0.3, False, 20.0, True)
        assert [s.kind for s in m.water_surfaces] == [md.WATER_TABLE, md.PIEZOMETRIC]
        assert (m.water.gamma_w, m.water.default_hu) == (10.0, 0.9)
        assert m.water.grid == md.WaterGrid("pressure_head", "idw", (
            (0.0, 0.0, 5.0), (66.0, 0.0, 6.0), (30.0, 30.0, 1.0)))
        assert any("suction of the grid" in x for x in report.not_brought)
        assert any("rapid drawdown" in x for x in report.not_brought)
        assert md.problems(m) == []

    def test_a_finite_element_pore_pressure(self):
        p = _arai_tagyo()
        p.materials[0].pore_pressure = PorePressureType.FEM_SEEPAGE
        m, report = _open(p)
        assert m.materials[0].pore_pressure == md.PORE_NONE
        assert any("finite-element pore pressure" in x for x in report.not_brought)


class TestTheSameUAsSlip2D:
    def test_at_every_integration_point(self):
        project = _arai_tagyo()
        m, _report = _open(project)
        m = edit.set_material(m, m.materials[0].id, E=1.0e5, nu=0.3)
        m = edit.set_mesh_settings(m, kind="uniform", size=4.0)
        e = translate.to_engine(translate.mesh(m))
        soil = project.materials[0]
        ours = e.stages[0].pore_pressures
        theirs = [pore_pressure_at(project, V(x, y), soil)
                  for x, y in integration_point_coordinates(e)]
        assert list(ours) == theirs
        assert sum(u > 0.0 for u in ours) > len(ours) // 4
