# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.27 (spec 009, T14; D16) — the models of cases 016 to 021, built from
their esperado.json by tests/_cases_model.py (``model_ssr_footing``,
``model_slope``), checked without solving anything. The cases are measured
in part D; here, that each builder gives the problem its caso.md and its
esperado.json state.

Invariants protected:

* **cases 016 and 017 are their siblings' problem with a pressure**: the
  geometry, the material and the settings of the solution of cases 013 and
  014; the pressures of the variants are those of their closed forms
  (Prandtl's (2 + pi) c, and c N_c(phi) with N_c of Davis and Selvadurai,
  written here), and the expected F of each variant is the root of (c / F)
  N_c(phi_F) = q, found here by bisection (016: q_c / q exactly);
* **the model is the case**: the external boundary with its vertex at the
  edge of the load; the material in kPa and degrees, marked for the SSR;
  the pressure normal, into the ground, on the load's segment, in the one
  stage; the sides held in x and the bottom fixed; the settings of the
  solution and of the SSR (the search's tolerance 0.002) those of the case;
  the windows of family A (growth 2) and B (1.5);
* **the slopes**: their contour, their material with its weight loaded
  from zero in the stage (body force, no initial stress, D13), their
  vertical sides held in x, their base fixed, the rest free; a uniform
  mesh;
* **they reach the engine as the case**: the pressure's nodal forces add
  up to q b downward; the weight's, to gamma times the area; the nodes of
  the vertical sides held in x only, of the base in x and y, the rest free;
* a case whose mesh is not fixed yet is not built with it.

Mutations (v0.0.27, by hand on the builders): the pressure in MPa; the
pressure along the other side (the load's orientation); the sides of a
slope free; the weight not loaded (field stress); the search's tolerance
the program's; family B with the growth of A. Each one makes a test fail.
"""
from __future__ import annotations

import math

import numpy as np

import _cases_model as cm
from ogr_fem2d.engine import analysis
from ogr_fem2d.model import model as md
from ogr_fem2d.model import translate

SIBLINGS = {cm.SSR_FOOTINGS[0]: cm.FOOTINGS[0], cm.SSR_FOOTINGS[1]: cm.FOOTINGS[1]}
COARSE = 1.5


def _n_c(phi_deg: float) -> float:
    """Prandtl's N_c (Davis and Selvadurai 2002, Eqs. 5.32-5.35); (2 + pi)
    with phi = 0."""
    if phi_deg == 0.0:
        return 2.0 + math.pi
    p = math.radians(phi_deg)
    n = (1.0 + math.sin(p)) / (1.0 - math.sin(p))
    return (n * math.exp(math.pi * math.tan(p)) - 1.0) / math.tan(p)


def _factor(c: float, phi_deg: float, q: float) -> float:
    """The F with (c / F) N_c(arctan(tan(phi) / F)) = q, by bisection."""
    def excess(f):
        return c / f * _n_c(math.degrees(math.atan(math.tan(math.radians(phi_deg)) / f))) - q
    lo, hi = 0.1, 10.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if excess(mid) > 0.0 else (lo, mid)
    return 0.5 * (lo + hi)


class TestTheFootingsWithPressure:
    def test_what_the_esperado_says(self):
        for name, sibling in SIBLINGS.items():
            c, s = cm.case(name)["modelo"], cm.case(sibling)["modelo"]
            assert c["caso_hermano"] == sibling and c["analisis"] == s["analisis"]
            assert (c["geometria"]["b"], c["geometria"]["W"], c["geometria"]["D"]) == (
                s["geometria"]["b"], s["geometria"]["W"], s["geometria"]["D"])
            for key in ("E", "nu", "c", "phi", "psi"):
                assert c["material"][key] == s["material"][key], (name, key)
            for key in ("tolerancia", "iteraciones_max", "escalones", "particiones_max",
                        "busqueda_lineal"):
                assert c["fase"][key] == s["fase"][key], (name, key)
            mat = c["material"]
            q_lim = mat["c"] * _n_c(mat["phi"])
            for v in cm.case(name)["variantes"]:
                ratio = v.get("q_sobre_q_c", v.get("q_sobre_q_lim"))
                assert math.isclose(v["q"], ratio * q_lim, rel_tol=1e-12), (name, v["id"])
                assert math.isclose(v["F"], _factor(mat["c"], mat["phi"], v["q"]),
                                    rel_tol=1e-9), (name, v["id"])

    def test_the_model(self):
        for name in cm.SSR_FOOTINGS:
            c = cm.case(name)
            for v in c["variantes"]:
                m = cm.model_ssr_footing(name, v["id"], COARSE)
                g, mat = c["modelo"]["geometria"], c["modelo"]["material"]
                b, w, d = g["b"], g["W"], g["D"]
                assert md.problems(m) == []
                assert m.boundaries[0].vertices == ((0.0, -d), (w, -d), (w, 0.0), (b, 0.0),
                                                    (0.0, 0.0))
                x = m.materials[0]
                assert (x.law, x.E, x.cohesion, x.phi, x.psi, x.ssr, x.unit_weight) == (
                    md.MOHR_COULOMB, 1000.0 * mat["E"], 1000.0 * mat["c"], mat["phi"],
                    mat["psi"], True, 0.0)
                (load,) = m.loads
                assert (load.start_value, load.end_value, load.orientation, load.factors) == (
                    1000.0 * v["q"], 1000.0 * v["q"], md.NORMAL, (1.0,))
                assert len(m.stages) == 1 and m.ssr.active and m.ssr.stage is None
                assert m.ssr.tolerance == 0.002 and m.ssr.initial == 1.0
                assert m.solver.tolerance == c["modelo"]["fase"]["tolerancia"]
                assert m.solver.steps == c["modelo"]["fase"]["escalones"]

    def test_the_families(self):
        a = cm.ssr_footing_mesh_settings(3.0, 0.5, "A")
        b = cm.ssr_footing_mesh_settings(3.0, 0.5, "B")
        assert [w.size for w in a.windows] + [a.max_size] == [0.5, 1.0, 2.0, 4.0]
        assert [w.size for w in b.windows] + [b.max_size] == [0.5, 0.75, 1.125, 1.6875]
        assert [w.polygon for w in a.windows] == [w.polygon for w in b.windows]

    def test_in_the_engine(self):
        for name in cm.SSR_FOOTINGS:
            v = cm.case(name)["variantes"][0]
            m = translate.mesh(cm.model_ssr_footing(name, "a", COARSE))
            e = translate.to_engine(m)
            f = analysis.stage_load(e, 0).reshape(-1, 2)
            b = cm.case(name)["modelo"]["geometria"]["b"]
            assert math.isclose(f[:, 1].sum(), -1000.0 * v["q"] * b, rel_tol=1e-12)
            assert abs(f[:, 0]).max() < 1e-9 * abs(f[:, 1]).max()
            loaded = {n for n in range(len(e.nodes)) if f[n, 1] != 0.0}
            assert all(e.nodes[n][1] == 0.0 and e.nodes[n][0] <= b for n in loaded)
            _held(e, m)

    def test_not_built_without_its_mesh(self):
        # the case as it was written, before its study (v0.0.27): h at null
        real = cm.case

        def unfixed(name):
            c = real(name)
            c["modelo"]["malla"]["h"] = None
            return c
        cm.case = unfixed
        try:
            cm.model_ssr_footing(cm.SSR_FOOTINGS[0], "a")
        except ValueError as err:
            assert "not fixed" in str(err)
        else:
            raise AssertionError("built with no mesh")
        finally:
            cm.case = real


def _held(e, m):
    """Every node: held in x on a vertical side, in x and y on the base,
    free on the rest (the engine's restraints of the stage)."""
    pts = m.boundaries[0].vertices
    base = min(y for _x, y in pts)
    sides = [(p[0], min(p[1], q[1]), max(p[1], q[1])) for p, q in zip(pts, pts[1:] + pts[:1])
             if p[0] == q[0]]
    held = {r.node: (r.x, r.y) for r in e.stages[0].restraints}
    for n, (x, y) in enumerate(e.nodes):
        on_side = any(x == sx and lo <= y <= hi for sx, lo, hi in sides)
        want = (True, True) if y == base else (True, False) if on_side else None
        assert held.get(n) == want, (n, x, y, held.get(n), want)


class TestTheSlopes:
    def test_the_model(self):
        for name in cm.SLOPES:
            c = cm.case(name)["modelo"]
            m = cm.model_slope(name, 2.0)
            assert md.problems(m) == []
            assert m.boundaries[0].vertices == tuple(tuple(p) for p in c["geometria"]["contorno"])
            x, mat = m.materials[0], c["material"]
            assert (x.law, x.E, x.nu, x.cohesion, x.phi, x.psi, x.unit_weight, x.ssr) == (
                md.MOHR_COULOMB, mat["E"], mat["nu"], mat["c"], mat["phi"], mat["psi"],
                mat["gamma"], True)
            assert x.initial_loading == md.BODY_FORCE and isinstance(m.field, md.ConstantField)
            assert m.field == md.ConstantField() and m.loads == ()
            assert m.mesh_settings.kind == "uniform" and m.mesh_settings.size == 2.0
            assert m.ssr.active and m.ssr.tolerance == 0.002 and len(m.stages) == 1
            assert m.solver == md.SolverSettings(
                tolerance=c["fase"]["tolerancia"], max_iterations=c["fase"]["iteraciones_max"],
                max_cuts=c["fase"]["particiones_max"], steps=c["fase"]["escalones"],
                line_search=c["fase"]["busqueda_lineal"])

    def test_in_the_engine(self):
        for name in cm.SLOPES:
            c = cm.case(name)["modelo"]
            m = translate.mesh(cm.model_slope(name, 4.0))
            e = translate.to_engine(m)
            assert e.initial_stresses is None
            f = analysis.stage_load(e, 0).reshape(-1, 2)
            pts = np.array(c["geometria"]["contorno"])
            area = 0.5 * abs(np.dot(pts[:, 0], np.roll(pts[:, 1], -1))
                             - np.dot(pts[:, 1], np.roll(pts[:, 0], -1)))
            assert math.isclose(f[:, 1].sum(), -c["material"]["gamma"] * area, rel_tol=1e-10)
            _held(e, m)


class TestNotBuiltWithoutItsMesh:
    def test_slopes(self):
        # the case as it was written, before its study (v0.0.27): h at null
        real = cm.case

        def unfixed(name):
            c = real(name)
            c["modelo"]["malla"]["h"] = None
            return c
        cm.case = unfixed
        try:
            cm.model_slope(cm.SLOPES[0])
        except ValueError as err:
            assert "not fixed" in str(err)
        else:
            raise AssertionError("built with no mesh")
        finally:
            cm.case = real
