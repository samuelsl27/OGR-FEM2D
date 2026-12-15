# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.87 (spec 021, part E) — the cases 057 and 058, with the meshes their
studies fixed (regla 9), against the values and the tolerances written
before measuring (T0b):

* **057** (VER-STR-01): Kirsch's hole through the program, the mapped mesh
  of Q8 in blocks (tests/_cases_021.py): sigma_theta at the Gauss points
  of the elements on the hole and u_r at its nodes within 0.5 %; the
  case's model file is the model the builder makes, and meshing it gives
  the mesh of the case;
* **058** (VER-STR-02): Salençon's hole with Q4 and Q8, psi = 0 and 30
  degrees: u_r(a) at the worst node within 2 % and the farthest plastic
  point within one element of R0, with the Rust variant (the reference
  gives the same: spec 021, part A);
* **the topology of an element** (engine/topology.py): its ring, corners
  and mid-side nodes in order, for the four kinds (a mutation of the ring
  in part D survived the window's test, which draws Q4).
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import json
import math
from pathlib import Path

import _cases_021 as c
import _hole
from ogr_fem2d.engine import topology as tp
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.model import ogr_file, translate

CASES = Path(__file__).resolve().parents[1] / "validacion" / "casos"


def _case(name):
    return json.loads((CASES / name / "esperado.json").read_text(encoding="utf-8"))


class TestCase057:

    @registro.caso("057-kirsch-malla-mapeada-q8")
    def test_kirsch_through_the_program(self):
        case = _case("057-kirsch-malla-mapeada-q8")
        mesh = case["modelo"]["malla"]
        tol = case["tolerancia_relativa"]
        model, engine, out = c.solve_057(mesh["n"], mesh["m"], 8)
        assert all(len(e) == 8 for e in engine.elements) and len(engine.elements) == 900
        s, u = c.errors_057(model, engine, out)
        assert abs(s) <= tol and u <= tol, (s, u)

    def test_the_model_file_is_the_case(self):
        case = _case("057-kirsch-malla-mapeada-q8")
        mesh = case["modelo"]["malla"]
        read = ogr_file.read(CASES / "057-kirsch-malla-mapeada-q8" / "modelo.ogrfem2d")
        built = c.kirsch_blocks(mesh["n"], mesh["m"])
        assert read.boundaries == built.boundaries and read.assignments == built.assignments
        assert read.mesh_settings == built.mesh_settings and read.field == built.field
        again = translate.mesh(read)
        assert again.mesh.nodes == read.mesh.nodes and again.mesh.elements == read.mesh.elements


class TestCase058:

    @registro.caso("058-salencon-cuadrilateros")
    def test_the_four_variants(self):
        case = _case("058-salencon-cuadrilateros")
        tol = case["tolerancia_relativa"]
        stage = case["modelo"]["fase"]
        for v in case["variantes"]:
            msh = v["malla"]
            law = mc.MohrCoulomb(10000.0, 0.2, 3.45, math.radians(30.0), math.radians(v["psi"]))
            mesh, result = _hole.excavate(100.0, msh["n_radial"], msh["n_theta"], msh["crecimiento"],
                                          law, stage["escalones"], stage["tolerancia"],
                                          stage["iteraciones_max"], stage["particiones_max"], RUST,
                                          nodes_per_element=8 if v["elemento"] == "Q8" else 4)
            for comparison in v["comparaciones"]:
                if comparison["magnitud"] == "R0":
                    farthest = max(math.hypot(*p.xy) for p, plastic in
                                   zip(result.points, result.plastic) if plastic)
                    size = next(r2 - r1 for r1, r2 in zip(mesh.radii, mesh.radii[1:])
                                if r1 <= comparison["valor"] <= r2)
                    assert abs(farthest - comparison["valor"]) <= size, (v["nombre"], farthest)
                    continue
                worst = max((_hole.radial_inward(mesh, result, k) / comparison["valor"] - 1.0
                             for k in mesh.hole), key=abs)
                registro.mide(worst)
                assert abs(worst) <= tol, (v["nombre"], worst)


class TestTheTopology:

    def test_rings_and_sides(self):
        assert tp.ring((0, 1, 2)) == [0, 1, 2]
        assert tp.ring((0, 1, 2, 3, 4, 5)) == [0, 3, 1, 4, 2, 5]
        assert tp.ring((0, 1, 2, 3)) == [0, 1, 2, 3]
        assert tp.ring((0, 1, 2, 3, 4, 5, 6, 7)) == [0, 4, 1, 5, 2, 6, 3, 7]
        assert tp.sides((0, 1, 2, 3, 4, 5, 6, 7))[3] == (3, 0, 7)
        assert tp.centroid([(0, 0), (2, 0), (2, 2), (0, 2)], (0, 1, 2, 3)) == (1.0, 1.0)
