# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.9 (spec 004, T12) — opening a ``.ogr`` of OGR Slip2D (RF-14, D1, D16;
ADR-0004).

The Slip2D model is made in the test with the API of the core this program
pins (``ogr_core.project``), saved to a ``.ogr`` and opened: no file of
Slip2D's repository is read.

Invariants protected:

* **the regions are Slip2D's**: the same number, and the same areas as the
  core's planar subdivision (``Project.resolve_regions``), to the core's
  rounding (it gives its vertices back moved ~1e-9 of the model's size; the
  drawn vertices are taken as they are);
* **the boundaries meet only at shared vertices** (D15): the model is valid
  and meshes;
* **the materials come without E nor nu** (D16): the model is not translated
  to the engine until they are given, and then it is;
* **the loads come on the external boundary**, a vertex inserted at each end
  that was not one; a distributed load's normal pushes into the ground, its
  sign changed where Slip2D's pointed out, and the report says so; a line
  load at a corner with no one direction does not come, and the report says
  why;
* **the conditions are those of a new model** (v0.0.219, pending 042-06): the
  sides fixed in x only, so the ground settles along them, the base in x and
  y, the surface free;
* **the report is complete**: what came, what did not (the analysis
  settings), what was put by default, what changed.
"""
from __future__ import annotations

import json
import tempfile
from dataclasses import replace
from pathlib import Path

from ogr_core.annotations.annotation import Annotation, AnnotationKind
from ogr_core.geometry.boundary import Boundary
from ogr_core.geometry.boundary_type import BoundaryType
from ogr_core.geometry.primitives import Polyline, Vertex
from ogr_core.loads.loads import DistributedLoad, LineLoad, LoadOrientation
from ogr_core.materials import Material
from ogr_core.materials.builtin_models import MohrCoulomb
from ogr_core.project.project import Project

from ogr_fem2d.engine import analysis
from ogr_fem2d.model import import_slip2d, regions, translate
from ogr_fem2d.model import model as md

V = Vertex


def _project():
    p = Project("talud")
    for b in (Boundary(polyline=Polyline([V(0, 0), V(40, 0), V(40, 10), V(25, 10), V(15, 20), V(0, 20)],
                                         closed=True), btype=BoundaryType.EXTERNAL),
              Boundary(polyline=Polyline([V(0, 10), V(25, 10)], closed=False), btype=BoundaryType.MATERIAL),
              Boundary(polyline=Polyline([V(0, 15), V(40, 5)], closed=False), btype=BoundaryType.WATER_TABLE)):
        p.add_boundary(b)
    clay = Material(name="arcilla", strength=MohrCoulomb(cohesion=10, friction_angle=25), unit_weight=19)
    rock = Material(name="roca", strength=MohrCoulomb(cohesion=50, friction_angle=40), unit_weight=24)
    p.materials = [clay, rock]
    p.assign_material_at(5, 15, clay.id)
    p.assign_material_at(20, 5, rock.id)
    p.distributed_loads.append(DistributedLoad(start=V(2, 20), end=V(8, 20), magnitude_1=50, name="Q"))
    p.distributed_loads.append(DistributedLoad(start=V(32, 10), end=V(28, 10), magnitude_1=20, name="R"))
    p.line_loads.append(LineLoad(point=V(30, 10), magnitude=100, name="P"))
    p.line_loads.append(LineLoad(point=V(25, 10), magnitude=10, name="K",
                                 orientation=LoadOrientation.NORMAL_TO_BOUNDARY))
    return p


def _open(project=None):
    project = project or _project()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "talud.ogr"
        project.save(path)
        model, report = import_slip2d.open_slip2d(path)
    return project, model, report


PROJECT, MODEL, REPORT = _open()


class TestTheGeometry:
    def test_the_regions_and_their_areas_are_slip2d_s(self):
        geo = regions.build(MODEL)
        ours = sorted(regions.region_area(geo, r) for r in range(len(geo.regions)))
        theirs = sorted(r.area for r in PROJECT.resolve_regions())
        assert len(ours) == len(theirs) == 2
        assert all(abs(a - b) <= 1e-7 * b for a, b in zip(ours, theirs)), (ours, theirs)
        assert ours == [200.0, 400.0]                         # the drawn vertices, exactly

    def test_valid_and_it_meshes(self):
        assert md.problems(MODEL) == []
        m = replace(MODEL, mesh_settings=replace(MODEL.mesh_settings, boundary_nodes=60))
        assert translate.mesh(m).mesh.elements


class TestAnExternalThatFoldsBack:
    """v0.0.181 (ogr-core v0.2.36, D526 of OGR Slip2D): a file saved with an
    external boundary that crosses or touches itself and has no single ground
    to give is refused with this program's message. With the core v0.2.26
    the region builder failed inside (``'MultiPolygon' object has no attribute
    'exterior'``)."""

    def test_refused_with_its_message(self):
        for ring in ([(0, 0), (10, 0), (10, 10), (4, -2), (0, 10)],            # crosses
                     [(0, 0), (20, 0), (20, 10), (10, 0), (0, 10)]):           # a vertex on a side
            p = Project("talud")
            p.boundaries.append(Boundary(polyline=Polyline([V(*xy) for xy in ring], closed=True),
                                         btype=BoundaryType.EXTERNAL))
            try:
                _open(p)
            except md.ModelError as err:
                assert "the Slip2D model has no external boundary or no regions" in str(err), (ring, err)
            else:
                raise AssertionError(f"imported: {ring}")


class TestAFileWithAWaterLevelMark:
    """v0.0.189 (ogr-core v0.2.38): a file with the mark of the water level
    (an annotation, which the calculation does not read) opens, and gives the
    model it would give without it. The core v0.2.36 refused the whole file."""

    def test_it_opens_with_the_same_model(self):
        project = _project()
        project.annotations.add(Annotation(kind=AnnotationKind.TEXT, points=[(5, 15)], text="water"))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "talud.ogr"
            project.save(path)
            data = json.loads(path.read_text(encoding="utf-8"))
            (mark,) = _dicts_with(data, "kind", "text")
            mark["kind"] = "water_level"
            path.write_text(json.dumps(data), encoding="utf-8")
            model, _report = import_slip2d.open_slip2d(path)
        drawn = lambda m: ([(b.kind, b.vertices) for b in m.boundaries], [x.name for x in m.materials],
                           [a.point for a in m.assignments])
        assert drawn(model) == drawn(MODEL)


def _dicts_with(data, key, value) -> list:
    """Every dictionary inside ``data`` whose ``key`` is ``value``."""
    found = [data] if isinstance(data, dict) and data.get(key) == value else []
    inside = data.values() if isinstance(data, dict) else data if isinstance(data, list) else ()
    return found + [d for x in inside for d in _dicts_with(x, key, value)]


class TestTheMaterials:
    def test_no_e_nor_nu_until_given(self):
        assert [(x.name, x.E, x.nu, x.unit_weight) for x in MODEL.materials] == [
            ("arcilla", None, None, 19.0), ("roca", None, None, 24.0)]
        m = translate.mesh(replace(MODEL, mesh_settings=replace(MODEL.mesh_settings, boundary_nodes=60)))
        try:
            translate.to_engine(m)
        except md.ModelError as err:
            assert {p.rule for p in err.problems} == {"material_incomplete"} and len(err.problems) == 2
        else:
            raise AssertionError("a material without E was translated")
        given = replace(m, materials=tuple(replace(x, E=1e5, nu=0.3) for x in m.materials))
        assert translate.to_engine(given).materials[0].law.young == 1e5

    def test_every_region_has_its_material(self):
        by_id = {x.id: x.name for x in PROJECT.materials}
        got = sorted((a.point[1] > 10.0, by_id[a.material]) for a in MODEL.assignments)
        assert got == [(False, "roca"), (True, "arcilla")]


class TestTheLoads:
    def test_on_the_external_boundary_with_their_vertices(self):
        ext = MODEL.boundaries[0].vertices
        for p in ((2.0, 20.0), (8.0, 20.0), (28.0, 10.0), (32.0, 10.0), (30.0, 10.0)):
            assert p in ext, p
        names = {ld.name: ld for ld in MODEL.loads}
        assert set(names) == {"Q", "R", "P"}
        assert names["Q"].start_value == 50.0 and names["Q"].orientation == md.NORMAL
        assert names["P"].vertex == (30.0, 10.0) and names["P"].orientation == md.VERTICAL

    def test_the_normal_pushes_into_the_ground(self):
        """Q is drawn left to right, Slip2D's normal into the ground: it
        pushes down here as there. R is drawn right to left, Slip2D's normal
        out of the ground: it keeps pulling up, as there, with its sign
        changed in this program's normal (into the ground), and the report
        says so."""
        m = translate.mesh(replace(MODEL, materials=tuple(replace(x, E=1e5, nu=0.3) for x in MODEL.materials),
                                   mesh_settings=replace(MODEL.mesh_settings, boundary_nodes=60)))
        from ogr_fem2d.engine import analysis
        for name, magnitude in (("Q", 50.0 * 6.0), ("R", -20.0 * 4.0)):
            only = replace(m, loads=tuple(ld for ld in m.loads if ld.name == name))
            f = analysis.stage_load(translate.to_engine(only), 0)
            assert abs(sum(f[1::2]) + magnitude) < 1e-9, name
        assert any("R" in c and "sign changed" in c for c in REPORT.changed)

    def test_a_line_load_at_a_corner_does_not_come(self):
        assert any("line load K" in x and "corner" in x for x in REPORT.not_brought)


class TestTheConditions:
    def test_sides_and_bottom_fixed_the_surface_free(self):
        (surface,) = MODEL.conditions
        assert surface.kind == md.FREE and surface.span == md.Span("external", (40, 10), (0, 20))
        assert MODEL.default_restraint == md.SIDES_BASE

    def test_the_ground_settles_along_its_sides(self):
        # fixed in y too, as it was until the v0.0.218, a side would hold it up
        m = replace(MODEL, loads=(), materials=tuple(
            replace(x, E=1e4, nu=0.3, law=md.ELASTIC_LAW, cohesion=None, phi=None,
                    initial_loading=md.BODY_FORCE)
            for x in MODEL.materials), mesh_settings=replace(MODEL.mesh_settings, boundary_nodes=60))
        e = translate.to_engine(translate.mesh(m))
        u = analysis.run(e)[0].displacement
        xs, ys = [p[0] for p in e.nodes], [p[1] for p in e.nodes]
        for n, (x, y) in enumerate(e.nodes):
            if y == min(ys):
                assert u[2 * n] == u[2 * n + 1] == 0.0
            elif x in (min(xs), max(xs)):
                assert u[2 * n] == 0.0 and u[2 * n + 1] < 0.0, (x, y)


class TestTheReport:
    def test_what_came_what_did_not_what_was_put(self):
        # since spec 010 (T9) the water table comes (test_water_import_v0032)
        assert any("1 water table or piezometric line" in x for x in REPORT.brought)
        assert not any("WATER_TABLE" in x for x in REPORT.not_brought)
        # since spec 008 (RF-15) the Mohr-Coulomb strength comes, and is said
        assert sum("strength" in x for x in REPORT.brought) == 2
        assert [(m.law, m.cohesion, m.phi, m.psi, m.tension) for m in MODEL.materials] == [
            ("mohr_coulomb", 10.0, 25.0, 0.0, None), ("mohr_coulomb", 50.0, 40.0, 0.0, None)]
        assert sum("dilatancy 0" in x for x in REPORT.defaults) == 2
        assert any("analysis settings" in x for x in REPORT.not_brought)
        assert any("E and nu not given" in x for x in REPORT.defaults)
        assert any("fixed in x, its base in x and y" in x for x in REPORT.defaults)
        assert sum("vertex inserted" in x for x in REPORT.changed) == 5
        assert any("2 regions" in x for x in REPORT.brought)
