# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.25 (spec 008, T21; spec 004, D4) — cases 013, 014 and 015: the footings
of cases 008, 009 and 010 with the general mesh of spec 003 and through the
model. The cases are measured in the bench (validacion/banco.py), through
their modelo.ogrfem2d; here, what is cheap: what their esperado.json says,
that the model built from it is that case (tests/_cases_model.py,
model_footing), that the file of each case is that model, and what a coarse
mesh can tell.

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
  it is not fixed, the builder refuses;
* **the file of each case is its model** (as tests/test_validation_cases_
  v009.py for cases 005 to 007): its mesh is that of its mesh settings,
  which are those of the h its study fixed; read and written again it is
  the same bytes; built again and meshed it is the same model, bit for bit
  (the notes of the mesh, to rounding);
* **the bench measures them**: they say they run in the bench, with their
  reason, and the bench runs them through their model; on a coarse mesh
  (bound 1.5 m, four steps, to 4 delta) the load is above the collapse load
  and outside the tolerance of the case, and the bench says so; a curve
  that stops short meets nothing;
* **Rust gives what the reference gives** on that coarse mesh, in the first
  stages, with part of the points yielded.

Mutations (v0.0.25, the builder of tests/_cases_model.py): the footing
rough (u imposed too); the surface not released; the settlement upward; the
second window with h; the pressure of the circular footing over a; the
pressure with the other sign; the cohesion in MPa; the axis restrained in
the model; the settings of the program in place of the case's; one stage
fewer. And with the meshes: the runner of a case, that of the cases without
a model; the mesh of a case, another of its family; a value of its file
changed; a curve that stopped short given as whole.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

import _cases_model as cm
import _format
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.model import model as md
from ogr_fem2d.model import ogr_file, translate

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


# ------------------------------------------------ with the mesh of each case
def _bench():
    """validacion/banco.py, loaded as tests/test_bench_v0020.py loads it."""
    import test_bench_v0020
    return test_bench_v0020.banco


def _opened(name):
    return ogr_file.read(cm.path(name))


def _coarse(name, steps=4):
    """The case's model on a coarse mesh, with fewer steps per stage: what
    a test can solve."""
    m = cm.model_footing(name, COARSE)
    return translate.mesh(replace(m, solver=replace(m.solver, steps=steps)))


class TestTheFiles:
    def test_each_case_has_its_mesh_and_its_model(self):
        for name in cm.FOOTINGS:
            mesh = cm.case(name)["modelo"]["malla"]
            assert mesh["h"] in (0.5, 0.25, 0.125) and mesh["estudio"], name
            m = _opened(name)
            assert m.mesh is not None and translate.source_of(m) == m.mesh.source, name
            assert m.mesh_settings == cm.footing_mesh_settings(3.0, mesh["h"]), name

    def test_read_and_written_again_the_same_bytes(self):
        def body(text):
            return [line for line in text.splitlines() if not line.startswith('  "written_by": ')]

        for name in cm.FOOTINGS:
            written = cm.path(name).read_bytes().decode("utf-8")
            # written by the v0.0.25 in version 3; version 4 (spec 009, D15) adds the SSR,
            # 5 (spec 010, D3) the water, and 6 (spec 011, H1) the regularized path
            again = body(ogr_file.dumps(_opened(name)))
            assert '  "format_version": 25,' in again, name     # 24 since spec 027 (ampliación)
            assert _format.lines_as_version_3(again) == body(written), name
            assert '  "format_version": 3,' in written.splitlines(), name

    def test_built_again_the_same_model(self):
        # the model and its mesh, bit for bit; the notes of the mesh, to rounding (their
        # angles come from the system's math.acos: tests/test_validation_cases_v009.py)
        from test_validation_cases_v009 import _close
        for name in cm.FOOTINGS:
            opened, built = _opened(name), translate.mesh(cm.model_footing(name))
            assert replace(opened, mesh=replace(opened.mesh, notes={})) == replace(
                built, mesh=replace(built.mesh, notes={})), name
            _close(opened.mesh.notes, built.mesh.notes, name)


class TestTheBenchMeasuresThem:
    def test_they_are_bench_cases_with_their_runner(self):
        banco = _bench()
        cases = banco.bench_cases()
        for name in cm.FOOTINGS:
            assert name in cases and cases[name]["por_que_en_el_banco"].strip(), name
            assert banco.RUNNERS[name] is banco.run_model_footing, name

    def test_on_a_coarse_mesh_they_do_not_meet_and_the_bench_says_so(self):
        # the first eight settlements (to 4 delta) on a mesh of bound 1.5 m: above the collapse
        # load (the displacement method bounds it from above, de Souza Neto et al. 2008,
        # §7.5.4) and outside the tolerance of the case
        banco = _bench()
        for name in cm.FOOTINGS:
            case = cm.case(name)
            checks = banco.run_model_footing(case, _coarse(name), 8, lambda *_a: None)
            load = checks[0]
            assert load.limit == case["tolerancia_relativa"] < load.value < 0.25, (name, load)
            assert not load.met, name

    def test_a_curve_that_stops_short_meets_nothing(self):
        banco = _bench()
        name = cm.FOOTINGS[0]
        m = _coarse(name)
        # two iterations cannot solve a plastic increment: the first plastic stage fails
        m = replace(m, solver=replace(m.solver, max_iterations=2, max_cuts=0))
        checks = banco.run_model_footing(cm.case(name), m, 8, lambda *_a: None)
        assert [c.met for c in checks] == [False] and "no converge" in checks[0].text


class TestTheTwoVariants:
    def test_rust_gives_what_the_reference_gives(self):
        for name, stages in zip(cm.FOOTINGS, (4, 4, 2)):
            m = _coarse(name)
            engine = translate.to_engine(m)
            engine = replace(engine, stages=engine.stages[:stages])
            ref, rust = analysis.run(engine), analysis.run(engine, RUST)
            nodes = cm.footing_nodes(m)
            for a, b in zip(ref, rust):
                assert np.allclose(b.displacement, a.displacement, rtol=1e-9, atol=1e-13), name
                assert math.isclose(cm.footing_pressure(m, b, nodes),
                                    cm.footing_pressure(m, a, nodes), rel_tol=1e-9), name
            assert any(rust[-1].plastic) and not all(rust[-1].plastic), name
