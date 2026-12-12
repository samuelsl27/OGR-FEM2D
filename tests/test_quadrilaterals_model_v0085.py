# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.85 (spec 021, part C) — the quadrilaterals and the mapped mesh through
the program: the model, the file, the calculation, the results, the
operations and the report.

* **through the program**: the loaded layers of tests/_results.py (a
  uniform load on two strata with the gravitational field) meshed with the
  mapped mesh of four- and eight-node quadrilaterals: sigma_yy is linear in
  y and sigma_xx linear in each stratum, fields both elements hold, and the
  recovered values (the SPR of spec 005 with the element's own polynomial,
  D11) and the picture give them exactly at every vertex, each material on
  its side of the contact; the picture covers the model once;
* **the recovery** on a distorted mesh: a field of the element's own
  polynomial (x y for Q4; x^2 y and x y^2 for Q8, Zienkiewicz and Taylor
  2000, Eq. 14.28) sampled at the integration points comes back exactly at
  every node; and the triangles' recovery is the same as before, bit for bit
  (its own test, v0.0.14);
* **a point** found in a quadrilateral and the value there;
* **the file**: version 16, a mapped mesh of eight-node elements written
  and read back the same; a file of version 15 read the same;
* **what is refused** with quadrilaterals (rule ``quadrilaterals``, D12):
  joints, an infinite boundary, liners, bolts, the flow, consolidation;
  each named; and nothing of it with triangles;
* **the operations and the report**: ``mesh_settings`` with the mapped mesh
  and Q8, ``mesh_generate`` saying the rule; the report with the rule and
  the divisions of the mapped mesh.
"""
from __future__ import annotations

import json
import tempfile
from dataclasses import replace

import numpy as np

import _format
import _models
import _results
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import model as md
from ogr_fem2d.model import ogr_file, translate
from ogr_fem2d.results import drawing, quantities as qt, recovery
from ogr_fem2d.results.queries import View

Q, G1, G2, C = 100.0, 18.0, 24.0, -4.0
_DIRS = []


def mapped_layers(npe: int) -> md.Model:
    m = _models.layers()
    load = md.DistributedLoad(md.Span("ext", (20.0, 0.0), (0.0, 0.0)), 100.0, 100.0,
                              factors=(1.0,), name="Sobrecarga")
    return _models.meshed(replace(m, loads=(load,), mesh_settings=g.MeshSettings(
        kind=g.MAPPED, nodes_per_element=npe, size=1.0)))


def _view(m, stage=0):
    _DIRS.append(tempfile.TemporaryDirectory())
    return View(_results.calculated(m, _DIRS[-1].name), stage)


VIEWS = {n: _view(mapped_layers(n)) for n in (4, 8)}


def _sigma_yy(y):
    return np.where(y >= C, Q + G1 * (-y), Q + G1 * (-C) + G2 * (C - y))


def _sigma_xx(y, top):
    depth_field = np.where(top, G1 * (-y), G1 * (-C) + G2 * (C - y))
    k, nu = np.where(top, 0.6, 0.5), np.where(top, 0.3, 0.25)
    return k * depth_field + nu / (1.0 - nu) * Q


class TestThroughTheProgram:

    def test_the_mesh(self):
        for n, view in VIEWS.items():
            mesh = view.mesh
            assert mesh.elements.shape[1] == n and len(mesh.elements) == 20 * 10
            assert view.results is not None

    def test_the_picture_covers_the_model_once(self):
        for view in VIEWS.values():
            f = drawing.field(view, "sigma_1", level=2)
            a, b, c = (f.xy[f.triangles[:, k]] for k in range(3))
            area = 0.5 * ((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1])
                          - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]))
            assert (area > 0).all() and abs(area.sum() - 200.0) <= 1e-9

    def test_fields_the_elements_hold(self):
        for view in VIEWS.values():
            f = drawing.field(view, "sigma_yy", level=2)
            assert np.allclose(f.values, _sigma_yy(f.xy[:, 1]), rtol=0, atol=1e-7)
            s = drawing.field(view, "sigma_xx", level=2)
            per = len(drawing.square_subdivision(2)[0])
            top = np.repeat(s.material[::32] == 0, per)
            assert np.allclose(s.values, _sigma_xx(s.xy[:, 1], top), rtol=0, atol=1e-7)

    def test_a_point(self):
        # one point in each quarter of its element: some local coordinate
        # negative in every orientation of the element
        for view in VIEWS.values():
            for x, y in ((7.3, -2.2), (7.7, -2.2), (7.3, -2.7), (7.7, -2.7)):
                got = view.at("sigma_yy", x, y)
                assert isinstance(got, list) and len(got) == 1, (x, y, got)
                assert abs(float(got[0][0]) - (Q - G1 * y)) < 1e-7, got


def _distorted(n):
    from ogr_fem2d.mesh import mesher
    pts = ((0.0, 0.0), (4.0, 0.5), (4.5, 3.0), (-0.5, 2.5))
    m = g.MeshInput("plane_strain", pts, (g.Region((0, 1, 2, 3)),), (),
                    g.MeshSettings(kind=g.MAPPED, nodes_per_element=n, size=0.7))
    return mesher.mesh(m)


class TestTheRecovery:

    def test_the_polynomial_of_the_element(self):
        from ogr_fem2d.engine.reference import solver
        from ogr_fem2d.engine.reference import triangle
        from ogr_fem2d.engine.reference.quadrature import GAUSS_2X2
        for n, field in ((4, lambda x, y: 2.0 + x - 3.0 * y + 0.5 * x * y),
                         (8, lambda x, y: 1.0 + x * x * y - 2.0 * x * y * y + 0.3 * x * x)):
            mesh = _distorted(n)
            shape = solver.SHAPES[n]
            xy = []
            for e in mesh.elements:
                xy += triangle.point_coordinates(shape, [mesh.nodes[k] for k in e], GAUSS_2X2)
            xy = np.array(xy)
            values = np.stack([field(*p) for p in xy])[:, None] * np.ones((1, 4))
            rec = recovery.recover(mesh.nodes, mesh.elements, [0] * len(mesh.elements),
                                   [True] * len(mesh.elements), xy,
                                   np.repeat(np.arange(len(mesh.elements)), 4), values)
            want = np.array([[field(*mesh.nodes[k]) for k in e] for e in mesh.elements])
            assert np.allclose(rec.values[:, :, 0], want, rtol=0, atol=1e-9), n
            assert (rec.source == recovery.SPR).all()


class TestTheFile:

    def test_version_16_and_back(self):
        m = mapped_layers(8)
        d = json.loads(ogr_file.dumps(m))
        assert d["format_version"] == 16 == ogr_file.FORMAT_VERSION
        assert d["mesh_settings"]["kind"] == "mapped" and d["mesh_settings"]["nodes_per_element"] == 8
        back = ogr_file.loads(ogr_file.dumps(m))
        assert back.mesh_settings == m.mesh_settings
        assert back.mesh.elements == m.mesh.elements and back.mesh.nodes == m.mesh.nodes

    def test_a_file_of_version_15(self):
        m = _models.meshed(_models.layers())
        old = _format.as_version_15(json.loads(ogr_file.dumps(m)))
        back = ogr_file.loads(json.dumps(old))
        assert ogr_file.dumps(back) == ogr_file.dumps(m)


def _refused_with_quads(m: md.Model) -> list[str]:
    return [p.message for p in md.problems(m) if p.rule == "quadrilaterals"]


class TestWhatIsRefused:

    def test_each_named(self):
        base = _models.layers()
        quads = replace(base, mesh_settings=g.MeshSettings(kind=g.MAPPED, nodes_per_element=8,
                                                           size=1.0))
        assert _refused_with_quads(quads) == []
        cases = {
            "an infinite boundary": replace(quads, default_restraint=md.INFINITE),
            "the flow": replace(quads, materials=tuple(
                replace(x, pore_pressure=md.PORE_FEM) for x in quads.materials)),
            "consolidation": replace(quads, materials=tuple(
                replace(x, drainage=md.UNDRAINED) for x in quads.materials)),
        }
        for words, m in cases.items():
            found = _refused_with_quads(m)
            assert found and words in found[0], (words, found)
            tri = replace(m, mesh_settings=g.MeshSettings(kind=g.MAPPED, nodes_per_element=6,
                                                          size=1.0))
            assert _refused_with_quads(tri) == []

    def test_a_joint(self):
        m = _models.layers()
        prop = md.JointProperty("j", "Junta", kn=1e6, ks=1e5)
        joined = replace(m, joint_properties=(prop,),
                         joints=(md.Joint("contact", "j"),),
                         mesh_settings=g.MeshSettings(kind=g.MAPPED, nodes_per_element=4,
                                                      size=1.0))
        found = _refused_with_quads(joined)
        assert found and "joints" in found[0]


class TestOperationsAndReport:

    def test_the_report_says_the_rule_and_the_divisions(self):
        from ogr_fem2d.report import info
        m = mapped_layers(8)
        text = "\n".join(f"{a} {b}" for s in info.report(m) for a, b in s.rows)
        assert "Gauss 2 x 2, reduced" in text and "mapped" in text
        assert "Divisions of each segment (mapped mesh)" in text

    def test_mesh_settings_and_generate(self):
        from ogr_fem2d import api
        from ogr_fem2d.api.workspace import Held
        ws = api.workspace()
        try:
            pid = ws.add(Held(_models.layers())).id
            got = api.call(ws, "mesh_settings", project_id=pid, kind="mapped",
                           nodes_per_element=8, size=1.0, clear=["boundary_nodes"])
            assert got["settings"]["kind"] == "mapped"
            assert got["settings"]["nodes_per_element"] == 8
            made = api.call(ws, "mesh_generate", project_id=pid)
            assert made["integration"] == "gauss 2x2 (reduced)" and made["kind"] == "mapped"
            assert made["elements"] == 200
        finally:
            ws.shutdown()
