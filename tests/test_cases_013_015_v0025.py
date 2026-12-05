# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.25 (spec 008, T21; spec 004, D4) — cases 013, 014 and 015: the footings
of cases 008, 009 and 010 with the general mesh of spec 003 and through the
model. What does not need the case's mesh: what their esperado.json says,
and that the model built from it is that case (tests/_cases_model.py,
model_footing). Nothing is solved here.

Invariants protected:

* **each case is its sibling's problem**: the source, the expected value,
  the tolerance, the analysis, the domain, the material and the settlement
  factors are those of case 008, 009 or 010; the two comparisons (the load
  of the last stage and the plateau) are those of its rigid variant; the
  settlement scale is the elastic settlement of the sibling, to three
  figures (a scale, not a comparison);
* **the model is the case**: its analysis, its external boundary with a
  vertex at the edge of the footing, its material in kPa and degrees with
  its law, one stage per settlement, its settings of the solution, and its
  mesh settings (three nested windows of bounds h, 2 h and 4 h, 8 h beyond,
  the footing in pieces of h);
* **it reaches the engine as the rigid smooth footing**: every node of the
  footing's segment has the settlement of the stage imposed in y, in
  totals, and is free in x (smooth), but the corner on the axis of symmetry
  in plane strain; the side x = W is held in x and the bottom in x and y;
  the law is Mohr-Coulomb with the case's values in the engine's units; the
  settings are those of the case; the reactions of the footing's nodes over
  its area are a pressure in MPa, positive downward;
* **a case without its mesh is not built**: asked for the case's mesh while
  it is not fixed, the builder refuses.

Mutations (v0.0.25, the builder of tests/_cases_model.py): the footing
rough (u imposed too); the surface not released; the settlement upward; the
second window with h; the pressure of the circular footing over a; the
pressure with the other sign; the cohesion in MPa; the axis restrained in
the model; the settings of the program in place of the case's; one stage
fewer.
"""
from __future__ import annotations

import math

import _cases_model as cm
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.model import model as md
from ogr_fem2d.model import translate

SIBLINGS = {cm.FOOTINGS[0]: "008-prandtl-zapata-tresca", cm.FOOTINGS[1]: "009-prandtl-zapata-c-phi",
            cm.FOOTINGS[2]: "010-zapata-circular-cox"}
#: the elastic settlement of each sibling under its P_lim, with its mesh (m)
SIBLING_SETTLEMENT = {cm.FOOTINGS[0]: 0.019141245030708267, cm.FOOTINGS[1]: 0.004019460162371823,
                      cm.FOOTINGS[2]: 0.0030688223732969317}
COARSE = 1.5                                 # a mesh size for what needs no result


def _radius(c) -> float:
    g = c["modelo"]["geometria"]
    return g["a"] if "a" in g else g["b"]


class TestEachCaseIsItsSiblingsProblem:
    def test_what_the_esperado_says(self):
        for name, sibling in SIBLINGS.items():
            c, s = cm.case(name), cm.case(sibling)
            rigid = s["variantes"][0]
            assert c["modelo"]["caso_hermano"] == sibling
            assert c["tipo_referencia"] == s["tipo_referencia"] == "analitica"
            assert c["valor_esperado"]["valor"] == s["valor_esperado"]["valor"]
            assert c["tolerancia_relativa"] == s["tolerancia_relativa"]
            assert c["modelo"]["analisis"] == s["modelo"]["analisis"]
            for key in ("W", "D"):
                assert c["modelo"]["geometria"][key] == s["modelo"]["geometria"][key]
            assert _radius(c) == _radius(s) == 3.0
            law = dict(s["modelo"]["material"], **rigid.get("ley", {}))
            for key in ("E", "nu", "c", "phi", "psi"):
                assert c["modelo"]["material"][key] == law[key], (name, key)
            assert c["modelo"]["zapata"]["f"] == rigid["asientos"]["f"]
            assert [(x["magnitud"], x["tolerancia_relativa"]) for x in c["comparaciones"]] == [
                (x["magnitud"], x["tolerancia_relativa"]) for x in rigid["comparaciones"]]
            delta = c["modelo"]["zapata"]["delta"]
            assert delta == float(f"{SIBLING_SETTLEMENT[name]:.3g}")
            studies, here = s["modelo"]["fases_de_los_estudios"], c["modelo"]["fase"]
            assert (here["tolerancia"], here["iteraciones_max"], here["escalones"],
                    here["particiones_max"]) == (studies["tolerancia"], studies["iteraciones_max"],
                                                 studies["escalones"], studies["particiones_max"])
            ls = studies["busqueda_lineal"]
            assert here["busqueda_lineal"] is True and solver.LineSearch() == solver.LineSearch(
                ls["beta_ls"], ls["amp"], ls["eta_max"], ls["eta_min"], ls["busquedas"])


class TestTheModelIsTheCase:
    def test_what_the_model_keeps(self):
        for name in cm.FOOTINGS:
            c = cm.case(name)["modelo"]
            m = cm.model_footing(name, COARSE)
            b, w, d = _radius(cm.case(name)), c["geometria"]["W"], c["geometria"]["D"]
            assert md.problems(m) == []
            assert m.analysis == {"deformacion_plana": md.PLANE_STRAIN,
                                  "axisimetria": md.AXISYMMETRIC}[c["analisis"]]
            assert m.boundaries[0].vertices == ((0.0, -d), (w, -d), (w, 0.0), (b, 0.0), (0.0, 0.0))
            mat = m.materials[0]
            assert (mat.law, mat.E, mat.nu, mat.cohesion, mat.phi, mat.psi, mat.unit_weight) == (
                md.MOHR_COULOMB, 1000.0 * c["material"]["E"], c["material"]["nu"],
                1000.0 * c["material"]["c"], c["material"]["phi"], c["material"]["psi"], 0.0)
            assert mat.tension is None and mat.residual_cohesion is None
            assert len(m.stages) == len(c["zapata"]["f"])
            assert m.field == md.ConstantField()                       # no initial stress
            s = m.solver
            assert (s.tolerance, s.max_iterations, s.steps, s.max_cuts, s.line_search, s.mode) == (
                1e-10, 25, 20, 8, True, "equal")
            st = m.mesh_settings
            assert st.max_size == 8.0 * COARSE and st.boundary_nodes == 4
            assert [(win.polygon[2], win.size) for win in st.windows] == [
                ((1.5 * b, -0.5 * b), COARSE), ((3.0 * b, -1.5 * b), 2.0 * COARSE),
                ((6.0 * b, -3.0 * b), 4.0 * COARSE)]
            assert m.boundaries[0].segments == (md.SegmentAttr(cm.FOOTING_SEGMENT,
                                                               divisions=math.ceil(b / COARSE)),)

    def test_a_case_without_its_mesh_is_not_built(self):
        for name in cm.FOOTINGS:
            if cm.case(name)["modelo"]["malla"]["h"] is not None:
                continue
            try:
                cm.model_footing(name)
            except ValueError as err:
                assert "not fixed yet" in str(err)
            else:
                raise AssertionError(f"{name} was built without its mesh")


class TestItReachesTheEngineAsTheRigidSmoothFooting:
    def test_the_engine_input(self):
        for name in cm.FOOTINGS:
            c = cm.case(name)["modelo"]
            m = translate.mesh(cm.model_footing(name, COARSE))
            engine = translate.to_engine(m)
            b, w, d = _radius(cm.case(name)), c["geometria"]["W"], c["geometria"]["D"]
            footing = set(cm.footing_nodes(m))
            assert footing == {n for n, (x, y) in enumerate(engine.nodes) if y == 0.0 and x <= b}
            axisymmetric = engine.analysis == em.AXISYMMETRIC
            assert engine.materials[0].law == mc.MohrCoulomb(
                1000.0 * c["material"]["E"], c["material"]["nu"], 1000.0 * c["material"]["c"],
                math.radians(c["material"]["phi"]), math.radians(c["material"]["psi"]))
            assert len(engine.stages) == len(c["zapata"]["f"])
            for f, stage in zip(c["zapata"]["f"], engine.stages):
                assert all(stage.active)
                # the settlement of the stage, in totals, on every node of the footing, in y
                assert {(i.node, i.component) for i in stage.imposed} == {(n, 1) for n in footing}
                assert {i.value for i in stage.imposed} == {-f * c["zapata"]["delta"]}
                held = {r.node: (r.x, r.y) for r in stage.restraints}
                for n, (x, y) in enumerate(engine.nodes):
                    want_x = x == w or y == -d or (x == 0.0 and not axisymmetric)
                    want_y = y == -d
                    assert held.get(n, (False, False)) == (want_x, want_y), (name, n, (x, y))
                assert (stage.steps, stage.tolerance, stage.max_iterations, stage.max_cuts,
                        stage.line_search) == (20, 1e-10, 25, 8, solver.LineSearch())

    def test_the_pressure_is_the_reactions_over_the_area(self):
        class Outcome:
            pass

        for name in cm.FOOTINGS:
            m = translate.mesh(cm.model_footing(name, COARSE))
            nodes = cm.footing_nodes(m)
            out = Outcome()
            out.reactions = {n: (7.0, -500.0) for n in nodes}       # kN: the footing pushes down
            out.reactions[max(nodes) + 1000] = (0.0, -9e9)           # another node does not count
            area = math.pi * 9.0 if m.analysis == md.AXISYMMETRIC else 3.0
            want = 500.0 * len(nodes) / area / 1000.0                # MPa, positive downward
            assert math.isclose(cm.footing_pressure(m, out), want, rel_tol=1e-12)
            assert math.isclose(cm.footing_pressure(m, out, nodes), want, rel_tol=1e-12)
