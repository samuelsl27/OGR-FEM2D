# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.185 (spec 038, part C; D15, D17, RF-8) — the eight-node quadrilateral
with the complete rule, 3 x 3.

Invariants protected:

* **the modes without energy** (Zienkiewicz and Taylor 2000, vol. 1, Fig.
  10.5): the stiffness of a Q8 alone has three null eigenvalues with 3 x 3,
  those of the rigid body, and four with 2 x 2;
* **the patch test** (test B) with the complete rule, in plane strain and in
  axisymmetry: the linear field, exact, at the nine points of every element;
* **it moves the number** (rule 7): a row of Q8 bent by a load has another
  displacement with each rule; the elastic stiffness kept for one is not
  given to the other;
* **the law at the nine points**: a Mohr-Coulomb stage has nine points per
  element and the same numbers in the reference and in Rust;
* **where it is given**: a setting of the mesh, for eight-node elements
  only (elsewhere it would do nothing, and it is refused); written in the
  file (version 35) and read back; a file of version 34 has the reduced one
  and keeps its fingerprints; the complete one changes them;
* **where it is said** (rule 12): the notes of the mesh, the API, the
  window, the report, and the dialog, which enables it with Q8 only.

Mutations: the 3 x 3 rule with a weight changed; ``full_integration`` out of
the key of the stiffness kept; the translation without it; the dialog that
does not give it.
"""
from __future__ import annotations

import json
import math
from dataclasses import replace

import numpy as np

import _format
from ogr_fem2d import api
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as m
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.mesh_structured import rectangle
from ogr_fem2d.engine.reference import element_q8 as q8
from ogr_fem2d.engine.reference import quadrature as q
from ogr_fem2d.engine.reference import solver, triangle
from ogr_fem2d.engine.reference.elastic import Elastic, plane_strain_matrix
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import edit, fingerprint, ogr_file, translate
from ogr_fem2d.model import model as md
from test_quadrilaterals_model_v0085 import mapped_layers
from test_quadrilaterals_v0083 import (E, NU, _elastic_stress, _imposed, axisymmetric_field,
                                       linear_field, patch, with_mids)


def _full(npe: int = 8) -> md.Model:
    """The layers with Q8 and the complete rule, meshed."""
    model = mapped_layers(npe)
    return translate.mesh(edit.set_mesh_settings(model, integration=g.FULL))


class TestTheElement:
    def test_the_modes_without_energy(self):
        d = plane_strain_matrix(E, NU)
        for corners in ([(0, 0), (2, 0), (2, 2), (0, 2)], [(0, 0), (2, 0.1), (2.3, 1.9), (0.2, 1.7)]):
            for rule, null in ((q.GAUSS_2X2, 4), (q.GAUSS_3X3, 3)):
                k = np.array(triangle.stiffness(q8, with_mids(corners), d, rule))
                values = np.linalg.eigvalsh(k)
                assert int((np.abs(values) < 1e-10 * values.max()).sum()) == null, (rule.name, null)
        assert q.rule_for(8, q.PLANE_STRAIN, True) is q.GAUSS_3X3
        assert q.rule_for(8, q.PLANE_STRAIN) is q.GAUSS_2X2

    def test_the_patch(self):
        lam, mu = E * NU / ((1 + NU) * (1 - 2 * NU)), E / (2 * (1 + NU))
        trace = 0.002 - 0.001 + 0.002
        ring = (lam * trace + 2 * mu * 0.002, lam * trace - 2 * mu * 0.001,
                lam * trace + 2 * mu * 0.002, 0.0)
        xx, yy, xy = _elastic_stress((0.002, 0.003, -0.0015 + 0.001))
        for kind, field, shift, want in (
                (m.PLANE_STRAIN, linear_field, 0.0, (xx, yy, NU * (xx + yy), xy)),
                (m.AXISYMMETRIC, axisymmetric_field, 1.0, ring)):
            nodes, elements = patch(8, shift=(shift, 0.0))
            stage = m.Stage(active=(True,) * 4, imposed=_imposed(nodes, field), steps=1,
                            tolerance=1e-12)
            model = m.EngineModel(kind, tuple(nodes), tuple(elements),
                                  (m.Material(Elastic(E, NU), 0.0),), (0,) * 4, (stage,),
                                  full_integration=True)
            for variant in (solver.REFERENCE, RUST):
                out = analysis.run(model, variant)[-1]
                assert len(out.stresses) == 36 == model.n_points
                assert np.abs(np.array(out.stresses) - want).max() < 1e-10, (kind, variant.name)
                for k, xy_ in enumerate(nodes):
                    assert np.abs(np.array(out.displacement[2 * k:2 * k + 2])
                                  - field(*xy_)).max() < 1e-13

    def test_only_the_eight_nodes_have_it(self):
        for n in (3, 4, 6):
            try:
                q.rule_for(n, q.PLANE_STRAIN, True)
            except ValueError:
                pass
            else:
                raise AssertionError(n)
        nodes, elements = patch(4)
        model = m.EngineModel(m.PLANE_STRAIN, tuple(nodes), tuple(elements),
                              (m.Material(Elastic(E, NU), 0.0),), (0,) * 4,
                              (m.Stage(active=(True,) * 4),), full_integration=True)
        assert any(p.rule == "element_kind" and "3 x 3" in p.message for p in m.problems(model))


def _row(law, full, pull=-1.0, **stage):
    """A cantilever of one row of four Q8, loaded at its end."""
    mesh = rectangle([0.0, 1.0, 2.0, 3.0, 4.0], [0.0, 1.0], 8)
    held = tuple(m.Restraint(k, True, True) for k in mesh.boundary["left"])
    loads = tuple(m.EdgeLoad(e, side, (0.0, pull), (0.0, pull))
                  for e, side in mesh.boundary_sides["right"])
    return m.EngineModel(m.PLANE_STRAIN, tuple(mesh.nodes), tuple(mesh.elements),
                         (m.Material(law, 0.0),), (0,) * len(mesh.elements),
                         (m.Stage(active=(True,) * len(mesh.elements), restraints=held,
                                  edge_loads=loads, **{"steps": 1, "tolerance": 1e-9, **stage}),),
                         full_integration=full)


class TestItMovesTheNumber:
    def test_the_same_row_with_each_rule(self):
        with solver.elastic_kept():
            out = {full: analysis.run(_row(Elastic(E, NU), full), RUST)[-1]
                   for full in (False, True)}
        # the stiffness kept for one is not given to the other: with its own, one solve
        assert [sum(i.iterations for i in o.increments) for o in out.values()] == [1, 1]
        tip = {full: min(o.displacement[1::2]) for full, o in out.items()}
        # the complete rule adds stiffness: the bilinear form it integrates is larger
        assert abs(tip[True]) < abs(tip[False]) * (1.0 - 1e-4), tip

    def test_nine_points_of_the_law_the_same_in_rust(self):
        law = MohrCoulomb(E, NU, 20.0, math.radians(20.0), math.radians(5.0))
        model = _row(law, True, pull=-3.0, steps=4)
        ref, rust = (analysis.run(model, v)[-1] for v in (solver.REFERENCE, RUST))
        assert len(ref.stresses) == 36 and any(ref.plastic)
        a, b = np.array(ref.displacement), np.array(rust.displacement)
        assert np.abs(a - b).max() < 1e-9 * np.abs(a).max()
        assert np.abs(np.array(ref.stresses) - np.array(rust.stresses)).max() < 1e-7


class TestTheModel:
    def test_the_setting_reaches_the_engine_and_the_mesh_says_it(self):
        reduced, full = mapped_layers(8), _full()
        assert "integration" not in reduced.mesh.notes and full.mesh.notes["integration"] == "full"
        a, b = translate.to_engine(reduced), translate.to_engine(full)
        assert not a.full_integration and b.full_integration
        assert b.n_points == 9 * len(b.elements) and a.n_points == 4 * len(a.elements)
        assert reduced.mesh.nodes == full.mesh.nodes

    def test_with_other_elements_it_is_refused(self):
        for npe in (3, 4, 6):
            model = replace(mapped_layers(8), mesh_settings=g.MeshSettings(
                kind=g.MAPPED, nodes_per_element=npe, size=1.0))
            for value in (g.FULL, "3x3"):
                try:
                    edit.set_mesh_settings(model, integration=value)
                except md.ModelError as err:
                    assert err.problems[0].rule == "element_kind", err
                else:
                    raise AssertionError((npe, value))

    def test_the_file_and_the_fingerprints(self):
        reduced, full = mapped_layers(8), _full()
        back = ogr_file.loads(ogr_file.dumps(full))
        assert back.mesh_settings == full.mesh_settings and back.mesh.notes["integration"] == "full"
        d = json.loads(ogr_file.dumps(reduced))
        assert d["mesh_settings"]["integration"] == "reduced"
        old = _format.without_35(d)
        old["format_version"] = 34
        old = ogr_file.loads(json.dumps(old))
        assert old.mesh_settings.integration == g.REDUCED
        for mark in (fingerprint.model_fingerprint, translate.source_of):
            assert mark(old) == mark(reduced) != mark(full), mark
        # what the fingerprint of the mesher input was before there was a setting
        plain = fingerprint._plain(translate.to_mesh_input(reduced))
        plain["settings"].pop("integration")
        plain.pop("joints")
        assert fingerprint.mesh_source(translate.to_mesh_input(reduced)) == fingerprint.digest(plain)

    def test_the_api_and_the_report(self):
        import tempfile
        from pathlib import Path
        from ogr_fem2d.report import info
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "m.ogrfem2d"
            ogr_file.write(mapped_layers(8), path)
            ws = api.workspace(workdir=tmp)
            pid = api.call(ws, "project_open", path=str(path))["project_id"]
            got = api.call(ws, "mesh_settings", project_id=pid, integration="full")
            assert got["settings"]["integration"] == "full" and got["mesh"] == "stale", got
            assert api.call(ws, "mesh_generate", project_id=pid)["integration"] \
                == "gauss 3x3 (full)"
        for model, words in ((mapped_layers(8), "Gauss 2 x 2, reduced"),
                             (_full(), "Gauss 3 x 3, complete")):
            text = info.to_text(info.decided(model))
            assert text.count(words) == 2, (words, text)       # the mesh, and what decides


class TestTheDialog:
    def test_it_is_given_with_q8_only(self):
        from PySide6.QtWidgets import QApplication
        from ogr_fem2d.gui.dialogs.mesh_setup import MeshSetupDialog
        _app = QApplication.instance() or QApplication([])
        given = []
        dlg = MeshSetupDialog(mapped_layers(8), lambda kw: given.append(kw), lambda: None,
                              lambda: None)
        assert dlg.integration.isEnabled() and dlg.changes() == {}
        dlg.integration.setCurrentIndex(dlg.integration.findData(g.FULL))
        assert dlg.changes() == {"integration": "full"}
        dlg.element.setCurrentIndex(dlg.element.findData(6))
        assert not dlg.integration.isEnabled()
        assert dlg.changes() == {"nodes_per_element": 6}
        dlg.deleteLater()
        again = MeshSetupDialog(_full(), lambda kw: None, lambda: None, lambda: None)
        assert again.integration.currentData() == g.FULL
        again.element.setCurrentIndex(again.element.findData(4))
        assert again.changes() == {"nodes_per_element": 4, "integration": "reduced"}
        again.deleteLater()
