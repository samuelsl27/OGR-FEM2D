# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.43 (spec 012, T15; D1, D11) — case 024: Salençon's hole with the
excavation force held in two stages (validacion/casos/024-salencon-relajacion).

The model is that of case 002 with psi = 0 (tests/_hole.py: the quarter
annulus a <= r <= b, rollers on the axes, the outer boundary fixed, the
hydrostatic field of 30 MPa at every point) and, for the hole, a fan of
six-node triangles from the centre to the nodes of the wall, out from the
first stage. Its excavation force is that of the field on the wall: with a
uniform stress, f_int of the fan at the wall nodes is the integral of
sigma_0 n along the arc, exact with the rule of three points (the integrand
is of the second degree). In stage 1 a fraction 0.2 of it is held (the wall
pressure 0.2 p0 = 6 MPa); in stage 2, none.

Invariants protected:

* **stage 1 is Salençon at p_i = 6 MPa**: u_r(a) within 2 % at every node of
  the wall, and the farthest plastic point within one element of R0, the
  tolerances of case 002, with its mesh;
* **stage 2 is case 002**: the same tolerances on its values;
* **with the field split instead** (the other option of D1), the plastic
  radius of stage 1 would be 1.58 m: the farthest plastic point of stage 1
  is more than one element below it (the case has teeth against it);
* **Rust is the reference**, and the case runs with Rust (as case 002 runs
  with the reference in test_validation_cases_v001).
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import json
import math
from pathlib import Path

import _hole
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.mesh_radial import quarter_annulus
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb

CASE = (Path(__file__).resolve().parents[1] / "validacion" / "casos"
        / "024-salencon-relajacion" / "esperado.json")


def _case():
    return json.loads(CASE.read_text(encoding="utf-8"))


def model(case):
    """The engine model of the case: the annulus of case 002 and the fan
    of the hole, two stages with the fraction held of each."""
    variant = case["variantes"][0]
    mesh_spec, data = variant["malla"], case["modelo"]
    a, b = data["geometria"]["a"], data["geometria"]["b"]
    mesh = quarter_annulus(a, b, mesh_spec["n_radial"], mesh_spec["n_theta"],
                           mesh_spec["crecimiento"])
    nodes = list(mesh.nodes)
    centre = len(nodes)
    nodes.append((0.0, 0.0))
    radial = []                                    # the mid-points of the fan's sides
    for k in range(0, len(mesh.hole), 2):
        x, y = nodes[mesh.hole[k]]
        radial.append(len(nodes))
        nodes.append((0.5 * x, 0.5 * y))
    fan = []
    for j in range(mesh_spec["n_theta"]):
        p, mid, q = mesh.hole[2 * j], mesh.hole[2 * j + 1], mesh.hole[2 * j + 2]
        fan.append((centre, p, q, radial[j], mid, radial[j + 1]))
    elements = list(mesh.elements) + fan
    n_ring, n = len(mesh.elements), len(mesh.elements) + len(fan)
    held = set()
    for k in mesh.x_axis:
        held.add((k, False, True))
    for k in mesh.y_axis:
        held.add((k, True, False))
    restraints = {k: [False, False] for k, _x, _y in held}
    for k, x, y in held:
        restraints[k][0] |= x
        restraints[k][1] |= y
    for k in mesh.outer:
        restraints[k] = [True, True]
    rs = tuple(em.Restraint(k, *f) for k, f in sorted(restraints.items()))
    m = data["material"]
    law = MohrCoulomb(m["E"], m["nu"], m["c"], math.radians(m["phi"]),
                      math.radians(variant["psi"]))
    stage = data["fase"]
    settings = dict(steps=stage["escalones"], tolerance=stage["tolerancia"],
                    max_iterations=stage["iteraciones_max"], max_cuts=stage["particiones_max"],
                    line_search=None, regularized=None)
    active = (True,) * n_ring + (False,) * len(fan)
    stages = tuple(em.Stage(active=active, restraints=rs,
                            held=None if not f["held"] else
                            (0.0,) * n_ring + (f["held"],) * len(fan), **settings)
                   for f in variant["fases"])
    p0 = data["tension_inicial"]["p0"]
    eng = em.EngineModel(em.PLANE_STRAIN, tuple(nodes), tuple(elements),
                         (em.Material(law),), (0,) * n, stages,
                         ((-p0, -p0, -p0, 0.0),) * (3 * n))
    return mesh, eng


def _points(eng):
    return solver.integration_points(solver.Model(
        list(eng.nodes), list(eng.elements), [eng.materials[0].law] * len(eng.elements),
        frozenset()))


def _element_size_at(mesh, r):
    return next(r2 - r1 for r1, r2 in zip(mesh.radii, mesh.radii[1:]) if r1 <= r <= r2)


def check(variant=RUST):
    case = _case()
    mesh, eng = model(case)
    points = _points(eng)
    out = analysis.run(eng, variant)
    measured = []
    for f, outcome in zip(case["variantes"][0]["fases"], out):
        assert outcome.solved
        row = {}
        for comparison in f["comparaciones"]:
            if comparison["magnitud"] == "R0":
                farthest = max(math.hypot(*p.xy) for p, plastic in zip(points, outcome.plastic)
                               if plastic)
                size = _element_size_at(mesh, comparison["valor"])
                assert abs(farthest - comparison["valor"]) <= size, (f["pi"], farthest, size)
                row["R0"] = farthest
                split = comparison.get("informativo", {}).get(
                    "R0_si_se_repartiera_la_tension_de_campo")
                if split is not None:
                    assert split - farthest > _element_size_at(mesh, split), (farthest, split)
                continue
            errors = [_hole.radial_inward(mesh, outcome, k) / comparison["valor"] - 1.0
                      for k in mesh.hole]
            worst = max(errors, key=abs)
            assert abs(worst) <= case["tolerancia_relativa"], (f["pi"], worst)
            row["u_r_error"] = worst
        measured.append(row)
    return measured, out


class TestCase024:
    @registro.caso("024-salencon-relajacion")
    def test_both_stages_within_their_tolerances(self):
        measured, out = check(RUST)
        assert len(measured) == 2

    def test_rust_is_the_reference(self):
        _mesh, eng = model(_case())
        a = analysis.run(eng, RUST)
        b = analysis.run(eng, solver.REFERENCE)
        for x, y in zip(a, b):
            scale = max(abs(v) for v in x.displacement)
            assert max(abs(p - q) for p, q in zip(x.displacement, y.displacement)) < 1e-9 * scale
            assert x.plastic == y.plastic

    def test_releasing_all_at_once_is_case_002(self):
        """The fan out with nothing held is the hole of case 002, bit for
        bit: the same system, the same numbering, no load."""
        from dataclasses import replace
        case = _case()
        mesh, eng = model(case)
        once = replace(eng, stages=(replace(eng.stages[0], held=None),))
        got = analysis.run(once, RUST)[0]
        s = case["modelo"]["fase"]
        m = case["modelo"]["material"]
        law = MohrCoulomb(m["E"], m["nu"], m["c"], math.radians(m["phi"]), 0.0)
        spec = case["variantes"][0]["malla"]
        _m, ref = _hole.excavate(case["modelo"]["geometria"]["b"], spec["n_radial"],
                                 spec["n_theta"], spec["crecimiento"], law, s["escalones"],
                                 s["tolerancia"], s["iteraciones_max"], s["particiones_max"], RUST)
        n = len(mesh.nodes)
        assert got.displacement[:2 * n] == list(ref.displacement)
        assert got.stresses[:len(ref.stresses)] == [tuple(x) for x in ref.stresses]
