# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.49 (spec 014, part A: T3, T4; D4, D5, D8, D10, D11) — the bolts
through the stages: their rupture, their pretension, their installation and
removal, the strength reduction with them, and rule 7. Every identity but
the rupture is linear, so it holds to rounding.

Invariants protected:

* **the brittle rupture** (D4): a bonded bolt in a block whose homogeneous
  strain grows past its capacity ends at its residual, marked, in every bar;
  with the residual equal to the capacity (or none) at the capacity,
  marked; in the stage before, elastic and unmarked;
* **the constant force of the installation** (D5): in its stage of
  installation an end-anchored bolt with a pretension T0 is that force: its
  bar ends at T0 exactly, and the rock moves as under two point forces T0
  along the bolt at its head and its tail with no bolt; in the next stage
  its bar has stiffness (its force changes with a load);
* **the pretension with stiffness** (D5): the bar enters at T0 and ends at
  T0 + EA/L e . (u_tail - u_head), below T0;
* **installed and taken out** (D8): a bolt installed with its pretension and
  taken out in the next stage leaves the rock as if it had never been there;
  a bolt out of a stage has no forces; its own dofs start at nought when it
  enters again;
* **a bolt on an excavated element** is refused before solving (D8), and
  a pull on a tied point is refused (D9);
* **a stage solved again from its start** (``stage_from``, the trials of
  the strength reduction) gives what ``stages`` gave, and the strength
  reduction runs with a bolt in the model (it is not reduced, D10);
* **rule 7**: the capacity, the residual, k, q_max, the pretension and its
  mode each move the number;
* **Rust is the reference** with rupture and pretension (D11).

Mutations (v0.0.49, by hand on engine/analysis.py, solver.py and bolt.py):
listed in spec/completed/014-bulones/tasks.md, T3 and T4.
"""
from __future__ import annotations

from dataclasses import replace

import _bolted
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.mesh_structured import rectangle
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.bolt import BoltSection
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb
from ogr_fem2d.model import bolts as mb

HEAD, TAIL = (0.1, 0.2), (0.9, 0.8)


def _rupture(residual, variant=solver.REFERENCE):
    """A bonded bolt in a block stretched along it to 5e-4 (elastic) and
    then to 2e-3 in four steps (capacity 0.05 at EA = 50: eps = 1e-3)."""
    mesh, m = _bolted.homogeneous(mb.FULLY_BONDED, BoltSection(50.0, 0.05, residual), 6,
                                  head=(0.0, 0.3), tail=(1.0, 0.3))
    n = len(mesh.elements)
    stages = tuple(em.Stage((True,) * n, imposed=_bolted.homogeneous_imposed(mesh, eps, 0.0, 0.0),
                            steps=steps) for eps, steps in ((5e-4, 1), (2e-3, 4)))
    return analysis.run(replace(m, stages=stages), variant)


def _block(section, stages_bolt=(True, True), load=-0.01, kind=mb.END_ANCHORED):
    """A soft block held at its bottom, a bolt from HEAD to TAIL; stage 1
    with the bolt as ``stages_bolt[0]`` says, stage 2 with a load on the top
    and the bolt as ``stages_bolt[1]``."""
    mesh = rectangle([0.0, 0.5, 1.0], [0.0, 0.5, 1.0], 6, "alternate")
    n = len(mesh.elements)
    held = tuple(em.Restraint(k, True, True) for k in mesh.boundary["bottom"])
    top = mesh.boundary["top"][2]
    stages = (em.Stage((True,) * n, held, bolts_active=(stages_bolt[0],)),
              em.Stage((True,) * n, held, nodal_loads=(em.NodalLoad(top, 0.0, load),),
                       bolts_active=(stages_bolt[1],)))
    bolt, _n = mb.engine_bolt(mesh.nodes, mesh.elements, HEAD, TAIL, kind, 0, 0, bonded=0.5)
    return mesh, em.EngineModel("plane_strain", tuple(mesh.nodes), tuple(mesh.elements),
                                (em.Material(Elastic(1.0, 0.3)),), (0,) * n, stages,
                                bolt_sections=(section,), bolts=(bolt,))


def _along(m, out, j=0):
    """e . (u_tail - u_head) of bolt j from its forces."""
    points = out.bolt_forces[j].points
    return points[-1][1] - points[0][1]


class TestRupture:
    def test_brittle_to_the_residual(self):
        for variant in (solver.REFERENCE, RUST):
            first, second = _rupture(0.01, variant)
            for bar in first.bolt_forces[0].bars:
                assert abs(bar[2] - 0.025) < 1e-12 and not bar[3] and not bar[4]
            for bar in second.bolt_forces[0].bars:
                assert abs(bar[2] - 0.01) < 1e-12 and bar[3] and bar[4], bar

    def test_perfectly_plastic_without_a_drop(self):
        for residual in (0.05, None):
            _first, second = _rupture(residual)
            for bar in second.bolt_forces[0].bars:
                assert abs(bar[2] - 0.05) < 1e-12 and bar[3] and bar[4], (residual, bar)


class TestPretension:
    def test_a_constant_force_in_its_installation(self):
        section = BoltSection(50.0, pretension=0.02, constant_force=True)
        mesh, m = _block(section)
        first, second = analysis.run(m)
        bar = first.bolt_forces[0].bars[0]
        assert bar[2] == 0.02 and bar[5], bar
        # the same rock with two point forces T0 along the bolt and no bolt
        b = m.bolts[0]
        e = b.direction
        n = len(m.elements)
        h, t = b.hosts[0][0], b.hosts[-1][0]
        forces = (em.PointLoad(h, *b.points[0], 0.02 * e[0], 0.02 * e[1]),
                  em.PointLoad(t, *b.points[-1], -0.02 * e[0], -0.02 * e[1]))
        bare = em.EngineModel(m.analysis, m.nodes, m.elements, m.materials, m.element_material,
                              (replace(m.stages[0], bolts_active=None, point_loads=forces),))
        alone = analysis.run(bare)[0]
        assert max(abs(a - c) for a, c in zip(first.displacement, alone.displacement)) < 1e-15
        later = second.bolt_forces[0].bars[0]
        assert not later[5] and abs(later[2] - 0.02) > 1e-6, later

    def test_with_stiffness_from_its_installation(self):
        section = BoltSection(50.0, pretension=0.02, constant_force=False)
        mesh, m = _block(section)
        first = analysis.run(m)[0]
        bar = first.bolt_forces[0].bars[0]
        length = ((TAIL[0] - HEAD[0]) ** 2 + (TAIL[1] - HEAD[1]) ** 2) ** 0.5
        assert not bar[5] and 0.0 < bar[2] < 0.02
        assert abs(bar[2] - (0.02 + 50.0 / length * _along(m, first))) < 1e-15

    def test_rust_is_the_reference(self):
        for constant in (True, False):
            _mesh, m = _block(BoltSection(50.0, pretension=0.02, constant_force=constant))
            for a, b in zip(analysis.run(m), analysis.run(m, RUST)):
                assert max(abs(x - y) for x, y in zip(a.displacement, b.displacement)) < 1e-12
                assert abs(a.bolt_forces[0].bars[0][2] - b.bolt_forces[0].bars[0][2]) < 1e-12


class TestStages:
    def test_installed_and_taken_out(self):
        for kind in (mb.END_ANCHORED, mb.TIEBACK):
            section = BoltSection(50.0, pretension=0.02, constant_force=False,
                                  bond_stiffness=5.0 if kind == mb.TIEBACK else 0.0)
            _mesh, m = _block(section, (True, False), kind=kind)
            out = analysis.run(m)
            bare = em.EngineModel(m.analysis, m.nodes, m.elements, m.materials, m.element_material,
                                  (replace(m.stages[1], bolts_active=None),))
            alone = analysis.run(bare)[0]
            assert out[1].bolt_forces[0] is None and out[1].bolts_active == (False,)
            assert max(abs(a - c) for a, c in zip(out[1].displacement, alone.displacement)) < 1e-14

    def test_its_dofs_start_at_nought_when_it_enters(self):
        section = BoltSection(50.0, bond_stiffness=5.0)
        mesh, m = _block(section, (False, True), kind=mb.INTERFACE)
        first, second = analysis.run(m)
        assert first.bolt_forces[0] is None
        assert all(u == 0.0 for u in first.bolt_displacements)
        # it entered with stage 2: its own dofs moved only by what stage 2 did
        assert any(u != 0.0 for u in second.bolt_displacements)

    def test_its_dofs_start_again_when_it_comes_back(self):
        # in, out and in again, against only in the third stage: the rock is the same at
        # the start of the third (taking it out undid it), so its own dofs must be too
        section = BoltSection(50.0, bond_stiffness=5.0)
        mesh, m = _block(section, kind=mb.INTERFACE)
        third = replace(m.stages[1], nodal_loads=(em.NodalLoad(mesh.boundary["top"][1], 0.0, -0.02),))
        loaded = replace(m.stages[1], bolts_active=(True,))
        back = replace(m, stages=(loaded, replace(loaded, bolts_active=(False,)),
                                  replace(third, bolts_active=(True,))))
        late = replace(back, stages=(replace(loaded, bolts_active=(False,)),) + back.stages[1:])
        assert any(abs(x) > 1e-6 for x in analysis.run(back)[0].bolt_displacements)
        a, b = analysis.run(back)[2], analysis.run(late)[2]
        assert max(abs(x - y) for x, y in zip(a.bolt_displacements, b.bolt_displacements)) < 1e-14
        assert any(abs(x) > 1e-6 for x in a.bolt_displacements)

    def test_bolts_join_two_blocks(self):
        # two blocks apart, the left one held, the right one held only by three bolts:
        # one piece, which solves (a bolt joins the nodes of the elements it is tied to)
        left = rectangle([0.0, 0.5, 1.0], [0.0, 0.5, 1.0], 6, "alternate")
        right_nodes = [(x + 1.2, y) for x, y in left.nodes]
        nodes = list(left.nodes) + right_nodes
        shift = len(left.nodes)
        elements = list(left.elements) + [tuple(n + shift for n in e) for e in left.elements]
        n = len(elements)
        held = tuple(em.Restraint(k, True, True) for k in left.boundary["left"])
        bolts = []
        for head, tail in (((0.7, 0.2), (1.5, 0.1)), ((0.7, 0.8), (1.5, 0.9)), ((0.9, 0.3), (1.8, 0.7))):
            b, _n = mb.engine_bolt(nodes, elements, head, tail, mb.END_ANCHORED, 0, 0)
            bolts.append(b)
        load = em.NodalLoad(shift + left.boundary["right"][2], 0.01, -0.01)
        m = em.EngineModel("plane_strain", tuple(nodes), tuple(elements),
                           (em.Material(Elastic(100.0, 0.3)),), (0,) * n,
                           (em.Stage((True,) * n, held, nodal_loads=(load,)),),
                           bolt_sections=(BoltSection(50.0),), bolts=tuple(bolts))
        out = analysis.run(m)[0]
        assert out.solved and all(f is not None for f in out.bolt_forces)

    def test_a_bolt_on_an_excavated_element_and_a_pull_on_a_tied_point(self):
        mesh, m = _block(BoltSection(50.0))
        h = m.bolts[0].hosts[0][0]
        active = tuple(e != h for e in range(len(m.elements)))
        out = replace(m, stages=(replace(m.stages[0], active=active),))
        pulled = replace(m, stages=(replace(m.stages[0], bolt_loads=(em.BoltLoad(0, 0, -1.0),)),))
        for model, rule in ((out, "bolt_host"), (pulled, "bolt_load")):
            try:
                analysis.run(model)
            except em.InputError as err:
                assert any(p.rule == rule and "bolt 0" in p.where for p in err.problems), err
            else:
                raise AssertionError(rule)

    def test_stage_from_is_stages(self):
        _mesh, m = _bolted.pull_out((0.05, 0.085), rigid=False, nx=4, ny=12)
        first, second = analysis.run(m)
        again = analysis.stage_from(m, 1, first)
        assert again.bolt_displacements == second.bolt_displacements
        assert again.bolt_forces == second.bolt_forces

    def test_the_strength_reduction_with_a_bolt(self):
        mesh = rectangle([0.0, 0.5, 1.0], [0.0, 0.5, 1.0], 6, "alternate")
        n = len(mesh.elements)
        held = tuple(em.Restraint(k, True, True) for k in mesh.boundary["bottom"])
        law = MohrCoulomb(100.0, 0.3, 0.05, 0.5, 0.0)
        bolt, _n = mb.engine_bolt(mesh.nodes, mesh.elements, HEAD, TAIL, mb.FULLY_BONDED, 0, 0)
        weight = em.Stage((True,) * n, held, steps=4)
        m = em.EngineModel("plane_strain", tuple(mesh.nodes), tuple(mesh.elements),
                           (em.Material(law, 0.02),), (0,) * n, (weight,),
                           bolt_sections=(BoltSection(5.0),), bolts=(bolt,))
        model = sr.trial_model(m, 1.5)
        assert model.bolts == m.bolts and model.bolt_sections == m.bolt_sections
        out = analysis.stage_from(model, 0, None)
        assert out.bolt_forces[0] is not None


class TestRule7:
    def test_each_setting_moves_the_number(self):
        def head(section, f=0.084):
            _mesh, m = _bolted.pull_out((f,), section=section, nx=2, ny=12)
            return analysis.run(m)[0].bolt_forces[0].points[0][1]
        base = head(_bolted.section12())
        for change in (dict(bond_stiffness=20.0), dict(bond_strength=0.2),
                       dict(stiffness=5.0)):
            assert abs(head(_bolted.section12(**change)) - base) > 1e-6, change
        broken = _rupture(0.01)[1].bolt_forces[0].bars[0][2]
        for residual in (0.02, 0.05):
            assert abs(_rupture(residual)[1].bolt_forces[0].bars[0][2] - broken) > 1e-6
        values = set()
        for t0, constant in ((0.0, True), (0.02, True), (0.03, True), (0.02, False)):
            _mesh, m = _block(BoltSection(50.0, 1.0, 0.0, pretension=t0, constant_force=constant))
            values.add(round(analysis.run(m)[1].bolt_forces[0].bars[0][2], 12))
        assert len(values) == 4, values
