# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.9 (spec 004, T1) — the FEM model and its validation as a document
(RF-1, RF-3, RF-5, RF-6; docs/modelo/formato.md).

Invariants protected:

* **a valid model passes untouched**: the tunnel, the two strata and the
  strip of tests/_models.py have no problem, and validate() hands the same
  object back;
* **every rule catches what it is for, and says where**: for each rule of
  model.RULES there is a model that breaks it, and the problem names that
  rule and the boundary, material, stage, assignment, condition or load at
  fault. The table covers RULES exactly, so a rule added without its case,
  or a case for a rule that is gone, fails here;
* **no default in silence** (D5, D9, D15, D16): an unknown unit system is an
  error, not the core's silent kPa; a material may lack E and nu as a
  document (a model opened from Slip2D) but the model says it is not ready
  only when it goes to the engine (tests of T8);
* **a setting that does nothing is refused** (rule 7): a segment entry with
  no attribute, an angle with an orientation that has none, active flags on
  an imposed displacement or factors on a restraint;
* **all problems at once**.
"""
from __future__ import annotations

from dataclasses import replace

import _models
from ogr_fem2d.engine.initial_stress import Stratum
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import model as md

T = _models.tunnel()
L = _models.layers()
S = _models.strip()


def _with_boundary(m, k, **change):
    bs = list(m.boundaries)
    bs[k] = replace(bs[k], **change)
    return replace(m, boundaries=tuple(bs))


CASES = {
    "analysis": (replace(T, analysis="plane_stress"), "model"),
    "units": (replace(T, units="metric_mpa_storage"), "model"),
    "boundary": (_with_boundary(T, 1, closed=False), "boundary 'hole'"),
    "boundary_id": (_with_boundary(T, 1, id="ext"), "boundary 'ext'"),
    "segment_attr": (_with_boundary(T, 0, segments=(md.SegmentAttr(0),)), "segment 0"),
    "external": (_with_boundary(T, 1, kind=md.EXTERNAL), "model"),
    "left_of_axis": (replace(T, analysis=md.AXISYMMETRIC), "boundary 'ext'"),
    "material": (replace(T, materials=(md.Material("rock", "Roca", 1e7, 0.5),)), "material 'rock'"),
    "material_id": (replace(T, materials=T.materials + (md.Material("rock"),)), "material 'rock'"),
    "stage": (replace(T, stages=()), "model"),
    "assignment": (replace(T, assignments=(md.Assignment((5.0, 0.0), "granite", (False,)),
                                           T.assignments[1])), "assignment at (5.0, 0.0)"),
    # spec 012 (D1): a fraction released where the region is not excavated
    "released": (replace(_models.with_stages(T, 2),
                         assignments=(replace(T.assignments[0], excavated=(False, False)),
                                      md.Assignment((0.0, 0.0), "rock", (True, False),
                                                    released=(1.0, 0.5)))),
                 "assignment at (0.0, 0.0)"),
    "field": (replace(T, field=md.ConstantField(10.0, 20.0, 10.0, 0.0)), "field stress"),
    "default_restraint": (replace(T, default_restraint="fixed"), "model"),
    "condition": (replace(S, conditions=(md.Condition(md.X, md.Span("ext", (0.0, 0.0), (5.0, 0.0)),
                                                       active=(True,)),)), "condition 0"),
    "load": (replace(S, loads=(md.PointLoad((3.0, 0.0), 10.0, factors=(1.0,)),)), "load 0"),
    "mesh": (replace(T, mesh=md.StoredMesh(((0.0, 0.0),), ((0, 1, 2),), (0,), ())), "mesh"),
    "solver": (replace(T, solver=md.SolverSettings(steps=0)), "solver"),
    # spec 009, T8
    "ssr": (replace(T, ssr=md.SsrSettings(tolerance=0.0)), "ssr"),
    "ssr_area": (replace(T, ssr_areas=(md.SsrArea("a", md.SSR_SEARCH, ((0.0, 0.0), (1.0, 0.0))),)),
                 "ssr area 'a'"),
    # spec 010, T5
    "water_surface": (replace(T, water_surfaces=(md.WaterSurface("w", md.WATER_TABLE,
                                                                 ((0.0, 0.0), (0.0, 1.0))),)),
                      "water surface 'w'"),
    "water": (replace(T, water=md.WaterSettings(gamma_w=0.0)), "water, gamma_w"),
    "grid": (replace(T, water=md.WaterSettings(grid=md.WaterGrid())), "water grid"),
    # the liners (spec 013, T6)
    "liner_property": (replace(T, liner_properties=(md.LinerProperty(
        "l1", components=(md.LinerComponent(3.0e7, 0.2, -0.3),)),)), "liner property 'l1'"),
    "liner": (replace(T, liners=(md.Liner("nothing", md.Span("hole"), (True,)),)), "liner 0"),
    # the bolts (spec 014, T6)
    "bolt_property": (replace(T, bolt_properties=(md.BoltProperty("b1", spacing=0.0),)),
                      "bolt property 'b1'"),
    "bolt": (replace(T, bolts=(md.Bolt("nothing", (1.0, 0.0), (2.0, 0.0), (True,)),)), "bolt 0"),
    # the joints (spec 015, T10)
    "joint_property": (replace(T, joint_properties=(md.JointProperty("j1", kn=-1.0),)),
                       "joint property 'j1'"),
    "joint": (replace(T, joints=(md.Joint("hole", "nothing", installed=(True,), slips=(True,)),)),
              "joint 0"),
    "joint_network": (replace(T, joint_networks=(md.JointNetwork("n1", "nothing", 0.0, 1.0, "x",
                                                                 installed=(True,),
                                                                 slips=(True,)),)),
                      "joint network 'n1'"),
    # the interfaces, the piles and the infinite boundary (spec 016, T9)
    "interface": (replace(T, interfaces=(md.Interface("hole", "nothing", installed=(True,)),)),
                  "interface 0"),
    "pile": (replace(T, piles=(md.Pile("hole", "nothing", "nothing", head_loads=((0.0, 0.0),),
                                       installed=(True,)),)), "pile 0"),
    "infinite": (replace(T, infinite_pole=(1.0, float("nan"))), "model"),
    # spec 017 (D5, D8, D9, D11): a material of the flow without its Ks, an
    # infiltration at a vertex, a relaxation out of the core's range, a
    # section of one vertex
    "hydraulic": (replace(T, materials=(replace(T.materials[0], pore_pressure=md.PORE_FEM,
                                                hydraulic=md.Hydraulic()),)), "material 'rock'"),
    "flow_condition": (replace(T, flow_conditions=(md.FlowCondition(
        md.INFILTRATION, vertex=(10.0, 10.0), active=(True,), values=(1e-6,)),)),
        "flow condition 0"),
    "flow": (replace(T, flow=md.FlowSettings(relaxation=2.0)), "flow, relaxation"),
    "discharge_section": (replace(T, discharge_sections=(md.DischargeSection(((0.0, 0.0),)),)),
                          "discharge section 0"),
    # spec 037 (D17): a line of one point
    "annotation": (replace(T, annotations=(md.Annotation(md.ANNOTATION_LINE, ((0.0, 0.0),)),)),
                   "annotation 0"),
    # spec 019 (D7): Kw without the porosity
    "consolidation": (replace(T, materials=(replace(T.materials[0], fluid_bulk=2.2e6),)),
                      "material"),
    # spec 020 (D2, D5, D13): the water of a crack that does not exist, a seismic
    # coefficient not finite, a variation of a parameter that does not vary
    "crack": (replace(T, tension_cracks=(md.TensionCrack("nope", md.CRACK_FILLED),)),
              "tension crack 'nope'"),
    "seismic": (replace(T, stages=tuple(replace(s, kh=float("nan")) for s in T.stages)),
                "stage 0"),
    # spec 021 (D12): the tunnel is excavated in no stage of a consolidation,
    # but its rock is undrained and its mesh of quadrilaterals
    "quadrilaterals": (replace(T, mesh_settings=g.MeshSettings(kind="mapped", nodes_per_element=8,
                                                               size=1.0),
                               materials=(replace(T.materials[0], drainage=md.UNDRAINED),)),
                       "mesh settings"),
    "variation": (replace(T, materials=(replace(T.materials[0], variations=(
        md.Variation("phi", md.DATUM, 0.0, 1.0),)),)), "variation of 'phi'"),
    # spec 022 (D8): an anisotropic material that is undrained
    "anisotropic": (replace(T, materials=(replace(
        T.materials[0], E=None, nu=None, law=md.ANISOTROPIC, e1=4e7, e2=2e7, nu12=0.2, nu13=0.25,
        g12=4e6, drainage=md.UNDRAINED),)), "material"),
    # spec 022 (D29): a Duncan-Chang material that is undrained
    "duncan_chang": (replace(T, materials=(replace(
        T.materials[0], E=None, nu=0.3, law=md.DUNCAN_CHANG, cohesion=10.0, phi=30.0, dc_k=300.0,
        dc_kur=600.0, dc_n=0.5, dc_rf=0.85, dc_ef=1.0, drainage=md.UNDRAINED),)), "material"),
    # spec 023 (D14): a Cam-Clay material that is undrained
    "cam_clay": (replace(T, materials=(replace(
        T.materials[0], E=None, nu=None, law=md.CAM_CLAY, cc_m=1.2, cc_lambda=0.066,
        cc_kappa=0.0077, cc_n=1.788, cc_g=2e4, cc_ocr=1.0, drainage=md.UNDRAINED),)), "material"),
    # spec 024 (D14): a hardening-softening material that is undrained
    "strain_hardening": (replace(T, materials=(replace(
        T.materials[0], law=md.STRAIN_HARDENING, sh_phi=30.0, sh_psi=5.0, sh_c=0.0, sh_ef=0.01,
        drainage=md.UNDRAINED),)), "material"),
    # spec 026 (D15): an undrained Hardening Soil material
    "hardening_soil": (replace(T, materials=(replace(
        T.materials[0], law=md.HARDENING_SOIL, E=None, cohesion=0.0, phi=30.0, psi=0.0,
        hs_eur=60000.0, hs_m=0.5, hs_internal=md.HS_GIVEN, hs_ei=40000.0, hs_alpha=1.5,
        hs_kskc=2.0, drainage=md.UNDRAINED),)), "material"),
    # spec 025 (D20, D21): a family with a joint property that does not exist, of a
    # material and of the post-process of the ubiquitous joints
    "jointed_rock": (replace(T, materials=(replace(
        T.materials[0], families=(md.JointFamily(30.0, "none"),)),)), "material"),
    "ubiquitous": (replace(T, ubiquitous=md.Ubiquitous((md.JointFamily(30.0, "none"),))),
                   "ubiquitous joints"),
    # spec 027 (D15): the probabilistic analysis active without a random variable
    "statistics": (replace(T, statistics=md.Statistics(True)), "statistics"),
    # the dynamic analysis (spec 028): a dynamic stage without the step of time
    "dynamic": (replace(T, stages=(replace(T.stages[0], dynamic=True, time=1.0),)),
                "dynamic"),
    "thermal": (replace(T, thermal=md.ThermalSettings(theta=0.2)), "thermal"),
}


def _rules(m):
    return [p.rule for p in md.problems(m)]


class TestValidModels:
    def test_the_models_of_the_tests_are_valid(self):
        for m in (T, L, S):
            assert md.problems(m) == [], md.problems(m)
            assert md.validate(m) is m

    def test_a_model_by_default_is_one_stage_fixed_outside(self):
        m = md.Model()
        assert [s.id for s in m.stages] == ["1"] and m.default_restraint == md.XY
        assert m.units == "metric_kpa" and m.analysis == "plane_strain"


class TestEveryRule:
    def test_the_table_covers_the_rules(self):
        assert set(CASES) == set(md.RULES)

    def test_each_rule_catches_its_case_and_says_where(self):
        for rule, (m, where) in CASES.items():
            found = [p for p in md.problems(m) if p.rule == rule]
            assert found, (rule, md.problems(m))
            assert any(where in p.where for p in found), (rule, found)

    def test_all_problems_at_once(self):
        m = replace(T, analysis="x", units="y", default_restraint="z")
        assert {"analysis", "units", "default_restraint"} <= set(_rules(m))
        try:
            md.validate(m)
        except md.ModelError as err:
            assert len(err.problems) >= 3
        else:
            raise AssertionError("validate() let an invalid model through")


class TestNoSilentDefault:
    def test_an_unknown_unit_system_is_an_error(self):
        assert "units" in _rules(replace(T, units="metric_kpa_typo"))
        for sid in ("metric_kpa", "metric_mpa", "imperial_psf"):
            assert "units" not in _rules(replace(T, units=sid))

    def test_a_material_without_e_and_nu_is_a_valid_document(self):
        m = replace(T, materials=(md.Material("rock", "Roca"),))
        assert md.problems(m) == []


class TestNothingThatDoesNothing:
    def test_an_empty_segment_entry(self):
        assert "segment_attr" in _rules(_with_boundary(T, 0, segments=(md.SegmentAttr(1),)))

    def test_an_angle_without_an_orientation_that_uses_it(self):
        load = replace(S.loads[0], angle=30.0)
        assert "load" in _rules(replace(S, loads=(load,)))
        ok = replace(S.loads[0], orientation=md.ANGLE_FROM_HORIZONTAL, angle=30.0)
        assert "load" not in _rules(replace(S, loads=(ok,)))

    def test_flags_and_factors_where_they_belong(self):
        span = md.Span("ext", (0.0, 0.0), (0.0, -20.0))
        bad = (md.Condition(md.DISPLACEMENT, span, active=(True,), ux=0.1, factors=(1.0,)),
               md.Condition(md.X, span, active=(True,), factors=(1.0,)),
               md.Condition(md.DISPLACEMENT, span, factors=(1.0,)))
        for c in bad:
            assert "condition" in _rules(replace(S, conditions=(c,))), c
        good = md.Condition(md.DISPLACEMENT, span, ux=0.1, factors=(None,))
        assert "condition" not in _rules(replace(S, conditions=(good,)))

    def test_a_point_load_has_no_normal(self):
        load = md.PointLoad((1.0, 0.0), 10.0, md.NORMAL, factors=(1.0,))
        assert "load" in _rules(replace(S, loads=(load,)))


class TestSpans:
    def test_a_span_goes_forward_and_may_wrap_a_closed_boundary(self):
        b = S.boundaries[0]
        assert md.span_indices(b, md.Span("ext", (20.0, 0.0), (0.0, 0.0))) == [2, 3]
        assert md.span_indices(b, md.Span("ext", (0.0, 0.0), (20.0, -20.0))) == [4, 0]
        assert md.span_indices(b, md.Span("ext")) == [0, 1, 2, 3, 4]
        assert md.span_indices(b, md.Span("ext", (1.0, 0.0), (1.0, 0.0))) is None
        assert md.span_indices(b, md.Span("ext", (7.0, 0.0), (0.0, 0.0))) is None

    def test_an_open_boundary_runs_only_forward(self):
        b = L.boundaries[1]
        assert md.span_indices(b, md.Span("contact", (0.0, -4.0), (20.0, -4.0))) == [0]
        assert md.span_indices(b, md.Span("contact", (20.0, -4.0), (0.0, -4.0))) is None

    def test_the_strata_go_down(self):
        f = md.GravityField(0.0, (Stratum(-4.0, 18.0, 0.5, 0.5), Stratum(-2.0, 20.0, 0.5, 0.5)))
        assert "field" in _rules(replace(L, field=f))


class TestTheEdges:
    def test_a_segment_that_does_not_exist(self):
        m = _with_boundary(T, 0, segments=(md.SegmentAttr(4, divisions=3),))
        assert "segment_attr" in _rules(m)
        assert "segment_attr" not in _rules(_with_boundary(T, 0, segments=(md.SegmentAttr(3, divisions=3),)))

    def test_no_external_boundary(self):
        m = replace(T, boundaries=(T.boundaries[1],))
        assert "external" in _rules(m)

    def test_a_mesh_with_a_node_that_does_not_exist(self):
        good = md.StoredMesh(((0.0, 0.0), (1.0, 0.0), (0.0, 1.0)), ((0, 1, 2),), (0,), (), {}, (), "x")
        assert "mesh" not in _rules(replace(T, mesh=good))
        bad = replace(good, elements=((0, 1, 3),))
        assert "mesh" in _rules(replace(T, mesh=bad))
