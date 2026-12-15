# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.2 (spec 002, T2) — the discrete input of the engine and its validation
(RF-1, RF-2; docs/motor/entrada.md).

Invariants protected:

* **a valid input passes untouched**: the unit square split into two
  triangles, with three and six nodes, in plane strain and in axisymmetry,
  has no problem, and validate() hands the same object back;
* **every rule catches what it is for, and says where**: for each rule of
  model.RULES there is an input that breaks it and nothing else of
  consequence, and the problem reported names that rule and the stage,
  element, node or material at fault. The table of cases covers RULES
  exactly, so a rule added without its case, or a case for a rule that no
  longer exists, fails here;
* **the edges of the rules**: a zero-area element is degenerate as well as
  a reversed one; x < 0 is wrong only in axisymmetry; psi > phi is refused;
  a restraint on a node of an excavated region is accepted (it holds
  nothing) while a load there is refused (it would be lost). Every rule
  switched off, and each of these edges moved, makes a test here fail
  (checked by mutation, spec 002, tasks.md, T2);
* **all problems at once**: an input with several faults reports them all
  in one InputError, so the caller (spec 004) does not fix them one by one;
* **the axis** (spec 002, D1 bis): in axisymmetry a radial force or a
  non-zero radial displacement on a node of the axis is refused (u_r = 0
  there by symmetry), and the same input in plane strain is accepted;
* **D6**: Mohr-Coulomb is accepted only with six-node triangles (in plane
  strain and, since spec 008, D12, in axisymmetry).
* **the beams** (spec 013, T2): the rules of the sections, the beams, their
  rotations, their stages and their loads are in the table too.
* **the bolts** (spec 014, T2): their sections, the bolts, axisymmetry, their
  stages (one flag each; an installed bolt with no active element to be tied
  in, D8) and their loads (only on a point of its own, D9).
"""
from __future__ import annotations

import math
from dataclasses import replace

from ogr_fem2d.engine import model as m
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb

ROCK = m.Material(Elastic(20000.0, 0.2), unit_weight=0.027)
MC = m.Material(MohrCoulomb(20000.0, 0.2, 1.0, math.radians(30.0), 0.0))

# Unit square, corners 0..3 anticlockwise, diagonal 0-2; mid-side nodes 4..8.
CORNERS = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
MIDS = ((0.5, 0.0), (1.0, 0.5), (0.5, 0.5), (0.5, 1.0), (0.0, 0.5))
T3 = ((0, 1, 2), (0, 2, 3))
T6 = ((0, 1, 2, 4, 5, 6), (0, 2, 3, 6, 7, 8))   # side k: corner k -> k+1, mid k+3


def square(nodes_per_element: int = 3, analysis: str = m.PLANE_STRAIN,
           **stage) -> m.EngineModel:
    """The base model: bottom held in y, left side in x, one stage with a
    load on the top corner and everything active."""
    six = nodes_per_element == 6
    base = dict(active=(True, True),
                restraints=(m.Restraint(0, True, True), m.Restraint(1, False, True),
                            m.Restraint(3, True, False)),
                nodal_loads=(m.NodalLoad(2, 0.0, -1.0),))
    base.update(stage)
    return m.EngineModel(
        analysis=analysis,
        nodes=CORNERS + MIDS if six else CORNERS,
        elements=T6 if six else T3,
        materials=(ROCK,),
        element_material=(0, 0),
        stages=(m.Stage(**base),))


def with_stage(model: m.EngineModel, **changes) -> m.EngineModel:
    return replace(model, stages=(replace(model.stages[0], **changes),))


AXI = m.AXISYMMETRIC

#: rule -> (input that breaks it, text the place must contain)
CASES = {
    "analysis": (replace(square(), analysis="plane_stress"), "model"),
    "nodes": (replace(square(), nodes=((0.0, 0.0), (math.nan, 0.0)) + CORNERS[2:]), "node 1"),
    "node_left_of_axis": (replace(square(analysis=AXI),
                                  nodes=CORNERS[:3] + ((-0.5, 1.0),)), "node 3"),
    "unused_node": (replace(square(), nodes=CORNERS + ((2.0, 2.0),)), "node 4"),
    "element_kind": (replace(square(), elements=((0, 1, 2), (0, 2, 3, 1))), "model"),
    "element_node": (replace(square(), elements=((0, 1, 2), (0, 2, 9))), "element 1"),
    "repeated_node": (replace(square(), elements=((0, 1, 1), (0, 2, 3))), "element 0"),
    "degenerate_element": (replace(square(), elements=((0, 2, 1), (0, 2, 3))), "element 0"),
    "element_material": (replace(square(), element_material=(0, 5)), "element 1"),
    "material": (replace(square(), materials=(m.Material(Elastic(-1.0, 0.2)),)), "material 0"),
    "plasticity_not_validated": (replace(square(3), materials=(MC,)), "material 0"),
    "initial_stresses": (replace(square(), initial_stresses=((0.0,) * 4,)), "model"),
    "no_stage": (replace(square(), stages=()), "model"),
    "active": (with_stage(square(), active=(True,)), "stage 0"),
    "no_active_element": (with_stage(square(), active=(False, False)), "stage 0"),
    "node": (with_stage(square(), restraints=(m.Restraint(99, True, True),)), "node 99"),
    # node 3 belongs only to element 1
    "inactive_node": (with_stage(square(), active=(True, False),
                                 nodal_loads=(m.NodalLoad(3, 1.0, 0.0),)), "node 3"),
    "restrained_and_imposed": (with_stage(square(), imposed=(
        m.ImposedDisplacement(0, 0, 0.01),)), "node 0"),
    "imposed_twice": (with_stage(square(), imposed=(
        m.ImposedDisplacement(2, 0, 0.01), m.ImposedDisplacement(2, 0, 0.02))), "node 2"),
    "component": (with_stage(square(), imposed=(m.ImposedDisplacement(2, 2, 0.01),)), "node 2"),
    "load_on_axis": (with_stage(square(analysis=AXI),
                                nodal_loads=(m.NodalLoad(3, 1.0, 0.0),)), "node 3"),
    "imposed_on_axis": (with_stage(square(analysis=AXI), restraints=(), imposed=(
        m.ImposedDisplacement(3, 0, 0.01),)), "node 3"),
    "element": (with_stage(square(), point_loads=(m.PointLoad(7, 0.5, 0.2, 0.0, -1.0),)),
                "element 7"),
    "inactive_element": (with_stage(square(), active=(True, False), nodal_loads=(),
                                    edge_loads=(m.EdgeLoad(1, 1, (0.0, -1.0), (0.0, -1.0)),)),
                         "element 1"),
    "side": (with_stage(square(), edge_loads=(m.EdgeLoad(0, 3, (0.0, -1.0), (0.0, -1.0)),)),
             "element 0"),
    "finite": (with_stage(square(), nodal_loads=(m.NodalLoad(2, math.inf, 0.0),)), "node 2"),
    "stage_settings": (with_stage(square(), steps=0), "stage 0"),
    # the water of a stage (spec 010, T1): one value per integration point
    "pore_pressures": (with_stage(square(), pore_pressures=(0.0,)), "stage 0"),
    "unit_weights": (with_stage(square(), unit_weights=(1.0, -1.0)), "stage 0"),
    # the construction of a stage (spec 012, T1): a material per element, and
    # the fraction of the excavation force held, only by an element out
    "stage_material": (with_stage(square(), element_material=(0, 3)), "element 1"),
    "held": (with_stage(square(), held=(0.5, 0.0)), "element 0"),
    # spec 020 (T1, T2): the pseudo-static coefficients, two finite numbers;
    # the values per point, one per point and a valid law at each
    "seismic": (with_stage(square(), seismic=(math.nan, 0.0)), "stage 0"),
    # spec 030 (D8): one thermal strain per integration point
    "thermal_strain": (with_stage(square(), thermal_strains=(0.0,)), "stage 0"),
    # spec 031: a cut element that does not exist
    "xfem": (replace(square(), cut_elements=(m.CutElement(99, ()),)), "cut elements"),
    "point_values": (replace(square(), materials=(m.Material(
        Elastic(1e4, 0.2), point_values=(("young", (1e4, -1.0)),)),)), "integration point 1"),
}

# the liners (spec 013, T2): a beam on the bottom side of the square
from ogr_fem2d.engine.reference import beam as _bm      # noqa: E402

GOOD = _bm.Section((_bm.Component(30000.0, 0.2, thickness=0.2),))


def beamed(analysis: str = m.PLANE_STRAIN, beam=None, section=GOOD, **stage):
    model = replace(square(analysis=analysis), sections=(section,),
                    beams=(beam or m.Beam((0, 1), (0, 1), 0),))
    return with_stage(model, **stage) if stage else model


CASES.update({
    "section": (beamed(section=_bm.Section((_bm.Component(-1.0, 0.2, thickness=0.2),))),
                "section 0"),
    "beam": (beamed(beam=m.Beam((0, 1), (0, 1), 5)), "beam 0"),
    "rotation": (beamed(beam=m.Beam((0, 1), (0,), 0)), "beam 0"),
    "beam_axisymmetric": (beamed(m.AXISYMMETRIC), "model"),
    "beams_active": (beamed(beams_active=(True, False)), "stage 0"),
    "rotation_restraint": (beamed(rotation_restraints=(7,)), "rotation 7"),
    "beam_load": (beamed(beam_loads=(m.BeamLoad(3, (0.0, -1.0), (0.0, -1.0)),)), "beam 3"),
})

# the bolts (spec 014, T2): an end-anchored bolt across the square, its head
# in element 0 and its tail in element 1, and one with an interface from a
# point of its own
from ogr_fem2d.engine.reference import bolt as _bt      # noqa: E402

ANCHORED = m.Bolt(((0.8, 0.3), (0.2, 0.7)), (None, None), ((0,), (1,)), ((),), (True,), 0)
BONDED = m.Bolt(((0.8, 0.3), (0.5, 0.5), (0.2, 0.7)), (0, 1, 2), ((), (), ()), ((0,), (1,)),
                (False, False), 0)


def bolted(analysis: str = m.PLANE_STRAIN, bolt=ANCHORED, section=_bt.BoltSection(100.0, None,
                                                                                  None, 50.0),
           **stage):
    model = replace(square(analysis=analysis), bolt_sections=(section,), bolts=(bolt,))
    return with_stage(model, **stage) if stage else model


CASES.update({
    "bolt_section": (bolted(section=_bt.BoltSection(100.0, 1.0, 2.0)), "bolt section 0"),
    "bolt": (bolted(bolt=replace(ANCHORED, hosts=((1,), (1,)))), "bolt 0"),
    "bolt_axisymmetric": (bolted(m.AXISYMMETRIC), "model"),
    "bolts_active": (bolted(bolts_active=(True, True)), "stage 0"),
    "bolt_host": (bolted(active=(True, False), nodal_loads=(m.NodalLoad(1, 0.0, -1.0),)),
                  "bolt 0"),
    "bolt_load": (bolted(bolt_loads=(m.BoltLoad(0, 0, -1.0),)), "bolt 0"),
})


class TestBoltRules:
    """The edges of the bolts' rules (spec 014, T2)."""

    def test_the_two_bolts_pass(self):
        assert m.problems(bolted()) == []
        assert m.problems(bolted(bolt=BONDED, bolt_loads=(m.BoltLoad(0, 0, -1.0),))) == []

    def test_points_off_the_line_or_out_of_order_or_a_dof_twice(self):
        off = replace(BONDED, points=((0.8, 0.3), (0.5, 0.52), (0.2, 0.7)))
        back = replace(BONDED, points=((0.8, 0.3), (0.85, 0.2667), (0.2, 0.7)))
        twice = replace(BONDED, dofs=(0, 1, 1))
        missing = replace(BONDED, dofs=(0, 1, 3))
        for bolt in (off, back, twice, missing):
            assert any(p.rule == "bolt" for p in m.problems(bolted(bolt=bolt))), bolt

    def test_an_interface_needs_its_stiffness_and_its_element(self):
        assert any(p.rule == "bolt" for p in m.problems(
            bolted(bolt=BONDED, section=_bt.BoltSection(100.0))))
        assert any(p.rule == "bolt" for p in m.problems(
            bolted(bolt=replace(BONDED, bonds=((1,), (1,))))))

    def test_a_pretension_above_the_capacity_and_a_residual_alone(self):
        for s in (_bt.BoltSection(100.0, 1.0, 0.5, pretension=1.5),
                  _bt.BoltSection(100.0, None, 0.5)):
            assert _bt.section_problems(s), s
        assert _bt.section_problems(_bt.BoltSection(100.0, 1.0, 0.5, pretension=1.0)) == []

    def test_a_tied_point_takes_an_active_candidate(self):
        # the tail on the diagonal: in elements 0 and 1, so element 1 out is no problem
        on_diagonal = replace(ANCHORED, points=((0.8, 0.3), (0.5, 0.5)), hosts=((0,), (1, 0)))
        model = bolted(bolt=on_diagonal, active=(True, False), nodal_loads=(m.NodalLoad(1, 0.0, -1.0),))
        assert m.problems(model) == []



class TestValidInput:
    def test_valid_inputs_pass_untouched(self):
        for kind in (3, 6):
            for analysis in m.ANALYSES:
                model = square(kind, analysis)
                assert m.problems(model) == [], (kind, analysis, m.problems(model))
                assert m.validate(model) is model
        # with every kind of load, restraint and setting the schema has
        loaded = with_stage(square(6, m.AXISYMMETRIC),
                            imposed=(m.ImposedDisplacement(2, 1, -0.001),),
                            point_loads=(m.PointLoad(0, 0.6, 0.2, 0.5, -1.0),),
                            edge_loads=(m.EdgeLoad(1, 1, (-1.0, 0.0), (0.0, 0.0), normal=True),),
                            steps=4, tolerance=1e-10, max_iterations=10, max_cuts=2)
        assert m.problems(replace(loaded, initial_stresses=((-1.0, -1.0, -1.0, 0.0),) * 14)) == []
        assert m.problems(replace(square(6), materials=(MC,))) == []

    def test_points_per_element_follow_d1(self):
        # Zienkiewicz and Taylor (2000), table 9.2: 1, 3 and 7 points
        assert square(3).n_points == 2
        assert square(6).n_points == 6
        assert square(6, m.AXISYMMETRIC).n_points == 14
        assert square(3, m.AXISYMMETRIC).n_points == 2

# the joints (spec 015, T2): the square split along its diagonal 0-2, the
# copies 4 and 5 of nodes 0 and 2 on the plus face (element 1, on the left
# of 0 -> 2)
from ogr_fem2d.engine.reference import joint as _jt      # noqa: E402

JOINT = m.Joint((0, 2), (4, 5), (0, 1), 0)


def jointed(analysis: str = m.PLANE_STRAIN, joint=JOINT, law=_jt.JointLaw(1e4, 1e4), **stage):
    base = square(analysis=analysis)
    model = replace(base, nodes=CORNERS + ((0.0, 0.0), (1.0, 1.0)), elements=((0, 1, 2), (4, 5, 3)),
                    joint_laws=(law,), joints=(joint,))
    return with_stage(model, **stage) if stage else model


CASES.update({
    "joint_law": (jointed(law=_jt.JointLaw(-1.0, 1.0)), "joint law 0"),
    "joint": (jointed(joint=m.Joint((0, 2), (4, 5), (1, 0), 0)), "joint element 0"),
    "joint_axisymmetric": (jointed(m.AXISYMMETRIC), "model"),
    "joints_active": (jointed(joints_active=(True, True)), "stage 0"),
    "joint_water": (jointed(pore_pressures=(0.0, 0.0)), "stage 0"),
})

# the coupling to the pore water (spec 019, T3)
UNDRAINED = m.Material(Elastic(20000.0, 0.2), permeability=(1e-6, 1e-6, 0.0), undrained=True)
CASES.update({
    "coupling": (with_stage(replace(square(6), materials=(UNDRAINED,)), theta=0.3), "stage 0"),
    "coupling_element": (replace(square(3), materials=(UNDRAINED,)), "stage 0"),
    "joint_coupled": (replace(jointed(law=_jt.JointLaw(1e4, 1e4, _jt.MOHR_COULOMB, 1.0,
                                                       math.radians(30.0))),
                              materials=(UNDRAINED,)), "joint 0"),
})

# the anisotropic elasticity (spec 022, D8): no infinite element on it, no
# coupling to its pore water
from ogr_fem2d.engine.reference.anisotropic import Anisotropic      # noqa: E402

ANISO_WET = m.Material(Anisotropic.transverse(2e4, 1e4, 0.2, 0.25, 4e3),
                       permeability=(1e-6, 1e-6, 0.0), undrained=True)
CASES.update({
    "anisotropic": (replace(square(6), materials=(ANISO_WET,)), "elements"),
})

# Duncan-Chang (spec 022, D29): no coupling to its pore water either
from ogr_fem2d.engine.reference.duncan_chang import DuncanChang      # noqa: E402

DC_WET = m.Material(DuncanChang(300.0, 600.0, 0.5, 0.85, 10.0, math.radians(30.0), 101.325, 1.0),
                    permeability=(1e-6, 1e-6, 0.0), undrained=True)
CASES.update({
    "duncan_chang": (replace(square(6), materials=(DC_WET,)), "elements"),
})


class TestRules:
    def test_every_rule_is_caught_where_it_is_broken(self):
        for rule, (model, place) in CASES.items():
            found = m.problems(model)
            mine = [p for p in found if p.rule == rule]
            assert mine, f"{rule}: not reported; got {[str(p) for p in found]}"
            assert any(place in p.where for p in mine), (rule, [str(p) for p in mine])

    def test_the_cases_cover_the_rules_exactly(self):
        assert set(CASES) == set(m.RULES), set(CASES) ^ set(m.RULES)
        assert len(m.RULES) == len(set(m.RULES))

    def test_all_problems_come_at_once(self):
        model = with_stage(replace(square(), element_material=(0, 5)), steps=0,
                           nodal_loads=(m.NodalLoad(42, 0.0, -1.0),))
        try:
            m.validate(model)
        except m.InputError as err:
            rules = {p.rule for p in err.problems}
            assert {"element_material", "stage_settings", "node"} <= rules, rules
            for p in err.problems:
                assert str(p) in str(err)
        else:
            raise AssertionError("an invalid input was accepted")


class TestAxisAndPlasticity:
    def test_the_axis_rules_are_only_for_axisymmetry(self):
        # The same radial force and radial displacement on x = 0 are fine in
        # plane strain, where x = 0 is just a line of the model.
        for rule in ("load_on_axis", "imposed_on_axis"):
            model, _ = CASES[rule]
            assert m.problems(replace(model, analysis=m.PLANE_STRAIN)) == [], rule
        # and on the axis a vertical force or displacement is fine
        axi = with_stage(square(analysis=m.AXISYMMETRIC),
                         nodal_loads=(m.NodalLoad(3, 0.0, -1.0),),
                         imposed=(m.ImposedDisplacement(2, 1, -0.001),))
        assert m.problems(axi) == []

    def test_the_edges_of_three_rules(self):
        # zero area (collinear corners) is degenerate too, not only reversed
        flat = replace(square(), nodes=CORNERS[:2] + ((2.0, 0.0), (0.0, 1.0)))
        assert "degenerate_element" in {p.rule for p in m.problems(flat)}
        # x < 0 is only wrong in axisymmetry
        left = replace(square(), nodes=CORNERS[:3] + ((-0.5, 1.0),))
        assert m.problems(left) == []
        # the source's 0 <= psi <= phi (de Souza Neto et al. 2008, §8.2)
        law = MohrCoulomb(20000.0, 0.2, 1.0, math.radians(30.0), math.radians(35.0))
        bad = replace(square(6), materials=(m.Material(law),))
        assert {p.rule for p in m.problems(bad)} == {"material"}

    def test_a_restraint_on_an_excavated_node_is_harmless(self):
        # node 3 belongs only to element 1: excavated, its restraint holds
        # nothing and is accepted; a load there would be lost and is not
        model = with_stage(square(), active=(True, False))
        assert m.problems(model) == []
        assert {p.rule for p in m.problems(with_stage(
            model, nodal_loads=(m.NodalLoad(3, 0.0, -1.0),)))} == {"inactive_node"}

    def test_mohr_coulomb_only_where_validated(self):
        # T6 in plane strain and, since spec 008 (D12), in axisymmetry; T3 never
        for kind, analysis in ((3, m.PLANE_STRAIN), (3, m.AXISYMMETRIC)):
            found = {p.rule for p in m.problems(replace(square(kind, analysis), materials=(MC,)))}
            assert found == {"plasticity_not_validated"}, (kind, analysis, found)
        assert m.problems(replace(square(6, m.AXISYMMETRIC), materials=(MC,))) == []

# spec 016 (T3): the infinite elements, the face of a liner and the links,
# on the square (the infinite side along the bottom, 0 -> 1, the domain on
# its left)
from ogr_fem2d.engine.reference import beam as _bm      # noqa: E402
from ogr_fem2d.engine.reference import link as _lk      # noqa: E402

FAR = m.Infinite((0, 1), 0)
DIAGONAL = m.Link(0, 2, (2 ** -0.5, 2 ** -0.5), 2 ** 0.5, 0)


def far(analysis: str = m.PLANE_STRAIN, pole=(0.5, 0.5), **stage):
    model = replace(square(analysis=analysis), infinites=(FAR,), infinite_pole=pole)
    return with_stage(model, **stage) if stage else model


def linked(link=DIAGONAL, law=_lk.LinkLaw(10.0), **stage):
    model = replace(square(), link_laws=(law,), links=(link,))
    return with_stage(model, **stage) if stage else model


LINER_FACE = m.Joint((0, 2), (4, 5), (0, 1), 0, liner="plus")


def liner_faced(**stage):
    model = replace(jointed(joint=LINER_FACE),
                    sections=(_bm.Section((_bm.Component(1e6, 0.2, thickness=0.1),)),),
                    beams=(m.Beam((4, 5), (0, 1), 0),))
    return with_stage(model, **stage) if stage else model


CASES.update({
    "infinite": (far(pole=None), "model"),
    "infinite_axisymmetric": (far(m.AXISYMMETRIC), "model"),
    "infinite_inactive": (far(active=(False, True)), "infinite element 0"),
    "joint_face": (liner_faced(beams_active=(False,)), "joint element 0"),
    "link_law": (linked(law=_lk.LinkLaw(-1.0)), "link law 0"),
    "link": (linked(link=replace(DIAGONAL, length=1.0)), "link 0"),
    "links_active": (linked(links_active=(True, True)), "stage 0"),
    "link_node": (linked(link=m.Link(0, 3, (0.0, 1.0), 1.0, 0), active=(True, False)), "link 0"),
})


class TestSpec016Rules:
    def test_the_valid_ones_pass(self):
        assert m.problems(far()) == []
        assert m.problems(linked()) == []
        assert m.problems(liner_faced()) == []

# Cam-Clay (spec 023, D14): no coupling to its pore water either
from ogr_fem2d.engine.reference.cam_clay import ModifiedCamClay      # noqa: E402

CC_WET = m.Material(ModifiedCamClay(1.2, 0.066, 0.0077, 1.788, 1.0, 2e4, False, 1.0, 0.0),
                    permeability=(1e-6, 1e-6, 0.0), undrained=True)
CASES.update({
    "cam_clay": (replace(square(6), materials=(CC_WET,)), "elements"),
})

# the hardening-softening law (spec 024, D14): no coupling to its pore water either
from ogr_fem2d.engine.reference.strain_hardening import StrainHardening      # noqa: E402

SH_WET = m.Material(StrainHardening(5e4, 0.3, 0.6, 0.1, 0.0, 0.01),
                    permeability=(1e-6, 1e-6, 0.0), undrained=True)
CASES.update({
    "strain_hardening": (replace(square(6), materials=(SH_WET,)), "elements"),
})

# the jointed rock (spec 025, D15): no coupling to its pore water either
from ogr_fem2d.engine.reference import jointed_rock as _jr      # noqa: E402

JR_WET = m.Material(_jr.JointedRock.of(MohrCoulomb(5e4, 0.3, 10.0, 0.6, 0.1), [
    _jr.Family(0.5, _jt.JointLaw(1e8, 1e7, _jt.MOHR_COULOMB, 5.0, 0.5, 0.0, 0.0))]),
    permeability=(1e-6, 1e-6, 0.0), undrained=True)
CASES.update({
    "jointed_rock": (replace(square(6), materials=(JR_WET,)), "elements"),
})

# Hardening Soil (spec 026, D15): no coupling to its pore water either
from ogr_fem2d.engine.reference.hardening_soil import HardeningSoil as _HS      # noqa: E402

HS_WET = m.Material(_HS(6e4, 0.25, 0.5, 100.0, 0.0, 0.6, 0.0, 0.9, 0.0, 4e4, 1.5, 2.0),
                    permeability=(1e-6, 1e-6, 0.0), undrained=True)
CASES.update({
    "hardening_soil": (replace(square(6), materials=(HS_WET,)), "elements"),
    # spec 028: a dynamic stage that lasts nothing
    "dynamic": (with_stage(square(), dynamic=m.Dynamic(0.0)), "stage 0"),
})
