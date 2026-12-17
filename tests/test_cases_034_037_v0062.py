# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.62 (spec 016, T17, T18; D16) — the cases of the infinite boundary, the
structural interface and the pile, with the meshes of their studies
(validacion/casos/034 to 036; tests/_cases_016.py builds them).

* **034, STR-01 with the boundary at 3a and infinite** (Kirsch, Jaeger, Cook
  and Zimmerman 2007, §8.4-8.5): u_r at the nodes of the wall and
  sigma_theta at the points of the elements of the wall, against Kirsch at
  the same places, relative to the largest of the wall; hydrostatic within
  0.5 % and with K = 0.5 within 4 % (the tolerances of T0b); with the
  boundary fixed instead, far off (the contrast);
* **035, STR-07 with the boundary at 5a and infinite** (Schwartz and
  Einstein 1980, Eqs. 2.4a and 2.3a): N at every node of the liner within
  2.25 %, bonded and with full slip (a structural interface with ks = 0);
* **036, STR-31** (Coulomb on the shaft with sigma_n = K gamma z, and the
  tip given): the head load brackets its ultimate by load, the stage at
  (1 - tol) Q converges and the one at (1 + tol) Q does not, shaft only (3 %)
  and shaft and tip (2 %);
* **037, SLP-24, a comparison on circles A and B** (the owner's decision of
  2026-12-08): the OGR Slip2D project stored with the case is the model of
  tests/_cases_016.embankment (the same boundary, lines, materials and
  geosynthetic), circles A and B of the source cut the geosynthetic, and the
  face of the upper fill is steeper than its phi' (tan phi'/tan beta < 1:
  the finding that leaves the strength reduction unmeasured);
* **the identity of STR-21** (D16): the bolted tunnel of case 029 with its
  boundary at 6 m and infinite gives the force at the heads of the bolts and
  u_r(a) of the boundary at 50 m fixed within 1 % (measured: 0.1-0.3 %), both
  kinds of bolt; fixed at 6 m, u_r(a) is 10 % off.

The numbers of each case, its study and its findings, in its
esperado.json and in CHANGELOG_v0.0.62.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import importlib.util
import json
import math
from pathlib import Path

import _cases_016 as c16
import _lined
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.model import bolts as mb
from ogr_fem2d.model import translate

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "validacion" / "casos"
_SC = ROOT / "spec" / "completed" / "003-malla" / "comprobaciones" / "soluciones_cerradas.py"
_spec = importlib.util.spec_from_file_location("soluciones_cerradas_003", _SC)
sc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sc)


def _case(name: str) -> dict:
    return json.loads((CASES / name / "esperado.json").read_text(encoding="utf-8"))


def _kirsch_errors(field, infinite=True, nodes=64, h=0.2):
    """(u_r, sigma_theta) worst errors on the wall, relative to the largest
    of each there; the field in kPa, Kirsch's functions in MPa."""
    m = translate.mesh(c16.kirsch(field, nodes, h, infinite))
    eng = translate.to_engine(m)
    out = analysis.run(eng)[-1]
    s1, s2 = field[0] / 1000.0, field[1] / 1000.0
    wall = {q for q, (x, y) in enumerate(eng.nodes) if abs(math.hypot(x, y) - 1.0) < 1e-9}
    pairs = []
    for q in wall:
        x, y = eng.nodes[q]
        ux, uy = sc.engine_displacement(x, y, s1, s2)
        pairs.append((-(out.displacement[2 * q] * x + out.displacement[2 * q + 1] * y),
                      -(ux * x + uy * y)))
    ur = max(abs(f - e) for f, e in pairs) / max(abs(e) for _f, e in pairs)
    model = solver.Model(list(eng.nodes), list(eng.elements),
                         [eng.materials[0].law] * len(eng.elements), frozenset())
    errors = []
    for p, s in zip(solver.integration_points(model), out.stresses):
        if s is None or not (set(eng.elements[p.element]) & wall):
            continue
        x, y = p.xy
        th = math.atan2(y, x)
        c, sn = math.cos(th), math.sin(th)
        st = (-s[0] * sn * sn - s[1] * c * c + 2 * s[3] * sn * c) / 1000.0
        errors.append(abs(st - sc.kirsch_stress(math.hypot(x, y), th, s1, s2)[1]))
    top = max(abs(sc.kirsch_stress(1.0, math.radians(d), s1, s2)[1]) for d in range(91))
    return ur, max(errors) / top


class TestCase034:
    @registro.caso("034-kirsch-contorno-infinito")
    def test_kirsch_with_the_boundary_near_and_infinite(self):
        case = _case("034-kirsch-contorno-infinito")
        tol = case["tolerancias"]
        for v in case["variantes"]:
            mesh = v["malla"]
            ur, st = _kirsch_errors((1000.0 * v["sigma_1"], 1000.0 * v["sigma_2"]),
                                    nodes=mesh["nudos_hueco"], h=mesh["ventana_h"])
            limit = tol[v["nombre"]]["valor"]
            assert ur <= limit and st <= limit, (v["nombre"], ur, st)

    def test_fixed_there_it_is_far_off(self):
        ur, _st = _kirsch_errors((30000.0, 30000.0), infinite=False)
        assert ur > 0.1, ur


def _worst_n(case: dict, variant: str, eng) -> float:
    ref = {r["theta"]: r["valor"] for r in case["comparaciones"][0]["valores"][variant]}
    out = analysis.run(eng)[-1]
    worst = 0.0
    for theta, n, _m in _lined.liner_values(eng, out):
        t = ref.get(round(theta))
        if t is not None and abs(theta - round(theta)) < 1e-6:
            worst = max(worst, abs(-n / t - 1.0))
    return worst


class TestCase035:
    @registro.caso("035-tunel-revestido-infinito-y-deslizamiento")
    def test_the_liner_with_the_boundary_infinite_bonded_and_slipping(self):
        case = _case("035-tunel-revestido-infinito-y-deslizamiento")
        tol = case["tolerancias"]["N"]["valor"]
        for v in case["variantes"]:
            mesh = v["malla"]
            eng = c16.tunnel(v["nombre"], mesh["n_theta"], mesh["n_radial"], mesh["crecimiento"])
            assert _worst_n(case, v["nombre"], eng) <= tol, v["nombre"]


def _bracket(case, variant):
    """The number of stages solved, the head load at the stages (0.5, 0.9,
    1 - tol, 1 + tol) of the ultimate."""
    tol = case["tolerancias"][variant["nombre"]]["valor"]
    m = translate.mesh(c16.pile((0.5, 0.9, 1.0 - tol, 1.0 + tol), variant["punta"],
                                variant["malla"]["ventana_h"]))
    solved = 0
    try:
        for _o in analysis.stages(translate.to_engine(m)):
            solved += 1
    except solver.INCREMENT_FAILURES:
        pass
    return solved


class TestCase036:
    @registro.caso("036-pilote-en-arena")
    def test_the_ultimate_load_of_the_pile(self):
        case = _case("036-pilote-en-arena")
        for v in case["variantes"]:
            assert _bracket(case, v) == 4, v["nombre"]       # the weight, 0.5, 0.9, 1 - tol


def _bolted(mesh, eng):
    """(mean force at the heads, mean u_r of the wall) of the tunnel of 029."""
    out = analysis.run(eng)[0]
    u = out.displacement
    ur = sum(-(u[2 * n] * mesh.nodes[n][0] + u[2 * n + 1] * mesh.nodes[n][1])
             for n in mesh.hole) / len(mesh.hole)
    heads = sum(f.bars[0][2] for f in out.bolt_forces) / len(out.bolt_forces)
    return heads, ur


class TestStr21:
    def test_the_bolted_tunnel_with_the_boundary_near_and_infinite(self):
        for kind in (mb.END_ANCHORED, mb.FULLY_BONDED):
            t50, u50 = _bolted(*c16.bolted(kind, 50.0, 24, infinite=False))
            t6, u6 = _bolted(*c16.bolted(kind))
            assert abs(t6 / t50 - 1.0) < 0.01 and abs(u6 / u50 - 1.0) < 0.01, (kind, t6, t50, u6, u50)
            _t, u6f = _bolted(*c16.bolted(kind, infinite=False))
            assert u6f / u50 - 1.0 < -0.08, (kind, u6f, u50)


class TestCase037:
    def _slip2d(self):
        path = CASES / "037-terraplen-geosintetico-ssr" / "slip2d_caso1.ogr"
        return json.loads(path.read_text(encoding="utf-8"))

    def test_the_slip2d_project_is_the_model_of_the_case(self):
        d = self._slip2d()
        ext = [b for b in d["boundaries"] if b["type"] == "EXTERNAL"]
        lines = [b["polyline"]["vertices"] for b in d["boundaries"] if b["type"] == "MATERIAL"]
        assert len(ext) == 1
        # FEM2D's boundary also has the points where the material lines meet it
        corners = [tuple(v) for v in ext[0]["polyline"]["vertices"]]
        assert set(corners) <= {tuple(map(float, v)) for v in c16.EXT_037}
        assert sorted(tuple(map(tuple, l)) for l in lines) == sorted(
            tuple(tuple(map(float, v)) for v in l) for l in c16.LINES_037)
        names = {m["id"]: m for m in d["materials"]}
        at = {(r["x"], r["y"]): names[r["material_id"]] for r in d["region_assignments"]}
        for _id, c, phi, gamma, point in c16.MATS_037:
            m = at[tuple(map(float, point))]
            assert m["strength"]["model_id"] == "mohr_coulomb"
            assert (m["strength"]["params"]["cohesion"], m["strength"]["params"]["friction_angle"],
                    m["unit_weight"]) == (c, phi, gamma), m["name"]
        (sup,), (kind,) = d["supports"], d["support_types"]
        assert sorted([sup["head"], sup["tail"]]) == [[-50.0, 0.9], [-1.107, 0.9]]
        assert sup["orientation"] == "parallel_to_support" and kind["type_id"] == "geosynthetic"
        assert (kind["tensile_capacity"], kind["friction_angle_interface"]) == (200.0, 30.96)
        m = c16.embankment(2.0)
        assert (m.liner_properties[0].tensile_strength, m.joint_properties[0].phi) == (200.0, 30.96)

    @registro.caso("037-terraplen-geosintetico-ssr")
    def test_circles_a_and_b_cut_the_geosynthetic_and_the_face_cannot_stand(self):
        case = _case("037-terraplen-geosintetico-ssr")
        for name in ("A", "B"):
            xc, yc, r = case["circulos"][name]
            x = xc - math.sqrt(r * r - (yc - 0.9) ** 2)      # where the circle crosses y = 0.9
            assert -50.0 < x < -1.107, (name, x)
        (x1, y1), (x2, y2) = (-8.61, 7.0), (-1.23, 1.0)
        assert ((x1, y1) in c16.EXT_037 and (x2, y2) in c16.EXT_037)
        beta = math.atan2(y1 - y2, x2 - x1)
        upper = next(m for m in c16.MATS_037 if m[0] == "upper")
        assert upper[1] == 0.0
        assert math.tan(math.radians(upper[2])) / math.tan(beta) < 0.87
