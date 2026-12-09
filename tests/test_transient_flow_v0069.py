# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.69 (spec 018, part A: T4; D2, D4, D5, D13, D19, rule 7) — the
transient flow on the mesh (model/flow.py), each against its closed form
or an identity, written here:

* **a long stage reaches the steady flow** of its conditions (the 017's,
  linear between the two heads of a confined aquifer), to the tolerance;
* **mv = 0 is the steady flow at every stage** (no storage under the water
  table: Ss = gamma_w mv = 0), against the steady flow of each stage;
* **the stages follow each other**: three stages of 100 s are two of 200 s
  with the same time step;
* **the balance of a stage of one step**: with backward Euler and the
  lumped storage the water stored in the stage is its span times the net
  inflow at its end (the heads' reactions), exactly in a saturated aquifer;
* **the diffusion of a step of head** on the left side of an aquifer
  against h0 + dH erfc(x / sqrt(4 D t)), D = k / (gamma_w mv) (the 1-D
  solution of the semi-infinite aquifer; the aquifer of 40 m is long
  enough at the time of the test: erfc(40 / sqrt(4 D t)) < 1e-6), to 1 % of
  dH at the mesh of the test;
* **the first stage**: of time 0, the steady flow of its conditions (the
  core's), with its velocities; from a pressure head P0, every node at
  h = y + P0 before the first step;
* **what is refused, with its reason**: a stage without its time, times
  that do not grow, a stage of time 0 with the pressure head imposed, a
  domain that changes, a material without its retention or its mv;
* **the materials of a stage**: a stage whose material changes is solved
  with its own permeability;
* **rule 7**: the time of a stage, the transient, the initial field and its
  pressure head, the time steps, the passes of a step, mv, and each
  parameter of the retention (in an aquifer that is partly unsaturated)
  move the heads.

Teeth (mutations, each caught): Ss without gamma_w; the stage evolving from
the initial field instead of the head of the stage before; the span taken
as the absolute time; the steps not passed to the core; P0 added to the
total head instead of to the elevation.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

import _flow
import _transient as tr
from ogr_fem2d.model import model as md
from ogr_fem2d.model import stages

GW = 9.81


def _heads(m, k=-1):
    flows = _flow.solve(m)
    key = sorted(flows)[k]
    return np.asarray(flows[key].result.total_head), flows


def _refused(m, words):
    try:
        _flow.solve(m)
    except md.ModelError as err:
        assert words in str(err), str(err)
    else:
        raise AssertionError(f"not refused: {words}")


class TestIdentities:
    def test_a_long_stage_is_the_steady_flow(self):
        m = tr.aquifer(times=(0.0, 1.0e7))
        h, flows = _heads(m)
        xs = np.array([n.x for n in flows[1].mesh.core.nodes])
        assert np.max(np.abs(h - (5.0 - 0.3 * xs))) < 1e-8
        assert flows[1].converged and flows[1].notes["time_steps"] == 20

    def test_no_storage_is_steady_at_every_stage(self):
        m = tr.aquifer(times=(0.0, 50.0, 80.0), left=(2.0, 5.0, 3.0),
                       hyd=tr.hydraulic(mv=0.0))
        flows = _flow.solve(m)
        steady = _flow.solve(replace(m, flow=md.FlowSettings()))
        for k in (1, 2):
            a = np.asarray(flows[k].result.total_head)
            b = np.asarray(steady[k].result.total_head)
            assert np.max(np.abs(a - b)) < 1e-9, k

    def test_the_balance_of_one_step(self):
        m = tr.aquifer(times=(0.0, 200.0), flow=md.FlowSettings(transient=True, relaxation=1.0,
                                                                time_steps=1, tolerance=1e-10))
        flows = _flow.solve(m)
        sf = flows[1]
        inflow = sum(sf.result.reactions[n] for n in sf.conditions.heads)
        stored = sf.notes["storage_change"]
        assert stored > 0.0
        assert abs(stored - 200.0 * inflow) < 1e-9 * stored, (stored, 200.0 * inflow)

    def test_the_stages_follow_each_other(self):
        """Three stages of 100 s with 10 steps each are two of 200 s with 20:
        the same steps of 10 s (backward Euler, linear: to rounding)."""
        three = tr.aquifer(times=(0.0, 100.0, 200.0), left=(2.0, 5.0, 5.0),
                           flow=md.FlowSettings(transient=True, relaxation=1.0, time_steps=10))
        two = tr.aquifer(times=(0.0, 200.0), left=(2.0, 5.0),
                         flow=md.FlowSettings(transient=True, relaxation=1.0, time_steps=20))
        a, _f = _heads(three)
        b, _g = _heads(two)
        assert np.max(np.abs(a - b)) < 1e-10, np.max(np.abs(a - b))

    def test_the_diffusion_of_a_step(self):
        L, t = 40.0, 400.0
        D = tr.KS / (GW * tr.MV)
        m = tr.aquifer(times=(0.0, t), length=L, nodes=400,
                       flow=md.FlowSettings(transient=True, relaxation=1.0, time_steps=200))
        h, flows = _heads(m)
        xs = np.array([n.x for n in flows[1].mesh.core.nodes])
        want = 2.0 + 3.0 * np.array([math.erfc(x / math.sqrt(4.0 * D * t)) for x in xs])
        assert math.erfc(L / math.sqrt(4.0 * D * t)) < 1e-6
        assert np.max(np.abs(h - want)) < 0.01 * 3.0, np.max(np.abs(h - want))


class TestTheFirstStage:
    def test_of_time_zero_it_is_the_steady_flow(self):
        m = tr.aquifer(times=(0.0, 100.0), left=(4.0, 5.0))
        flows = _flow.solve(m)
        steady = _flow.solve(replace(m, flow=md.FlowSettings()))
        a, b = flows[0].result, steady[0].result
        assert np.max(np.abs(np.asarray(a.total_head) - np.asarray(b.total_head))) < 1e-9
        assert len(a.velocity) == len(flows[0].mesh.core.elements)
        assert flows[0].notes["time_steps"] == 0 and flows[0].notes["initial"] == "steady"

    def test_from_a_pressure_head(self):
        p0 = 7.0
        m = tr.aquifer(times=(1.0e-3, 1.0e10), left=(2.0, 2.0), right=(2.0, 2.0),
                       flow=md.FlowSettings(transient=True, relaxation=1.0, time_steps=1,
                                            initial="pressure_head", initial_pressure_head=p0))
        flows = _flow.solve(m)
        core = flows[0].mesh.core
        h = np.asarray(flows[0].result.total_head)
        mid = [i for i, n in enumerate(core.nodes) if 3.0 < n.x < 7.0]
        ys = np.array([core.nodes[i].y for i in mid])
        # a thousandth of a second: the middle has not moved from y + P0
        assert np.max(np.abs(h[mid] - (ys + p0))) < 1e-3
        # one step of 1e10 s: backward Euler leaves about L^2 / (D dt) of it, 1e-5
        assert np.max(np.abs(np.asarray(flows[1].result.total_head) - 2.0)) < 1e-4


class TestRefused:
    def test_the_times(self):
        m = tr.aquifer()
        _refused(stages.set_stage_time(m, "2", None), "has no time")
        _refused(replace(m, stages=(m.stages[0], replace(m.stages[1], time=5000.0),
                                    m.stages[2])), "must grow strictly")
        _refused(replace(m, flow=replace(m.flow, initial="pressure_head",
                                         initial_pressure_head=1.0)), "a stage of time 0")

    def test_the_domain(self):
        m = tr.aquifer(times=(0.0, 100.0))
        split = md.Boundary("cut", md.MATERIAL, ((5.0, -1.0), (5.0, 0.0)), False)
        m = replace(m, boundaries=m.boundaries + (split,),
                    assignments=(md.Assignment((2.5, -0.5), "soil", (False, False)),
                                 md.Assignment((7.5, -0.5), "soil", (False, True))))
        _refused(m, "changes the elements of the flow")

    def test_what_a_material_needs(self):
        _refused(tr.aquifer(hyd=tr.hydraulic(mv=None)), "needs its mv")
        _refused(tr.aquifer(hyd=tr.hydraulic(wc_alpha=None)), "wc_alpha not given")


class TestTheMaterials:
    def test_a_stage_with_another_material(self):
        m = tr.aquifer(times=(0.0, 300.0, 600.0))
        stiff = replace(m.materials[0], id="slow", hydraulic=tr.hydraulic(ks=1e-6))
        m = replace(m, materials=m.materials + (stiff,),
                    assignments=(md.Assignment((5.0, -0.5), "soil", (False,) * 3,
                                               materials=("soil", "soil", "slow")),))
        same = replace(m, assignments=(md.Assignment((5.0, -0.5), "soil", (False,) * 3),))
        a, _f = _heads(m)
        b, _g = _heads(same)
        assert np.max(np.abs(a - b)) > 0.05


class TestRule7:
    def test_what_moves_the_heads(self):
        m = tr.aquifer(times=(0.0, 100.0))
        base, _f = _heads(m)
        moved = {
            "time": replace(m, stages=(m.stages[0], replace(m.stages[1], time=150.0))),
            "transient": replace(m, flow=replace(m.flow, transient=False)),
            "initial": replace(m, stages=(replace(m.stages[0], time=10.0), m.stages[1]),
                               flow=replace(m.flow, initial="pressure_head",
                                            initial_pressure_head=3.0)),
            "time_steps": replace(m, flow=replace(m.flow, time_steps=3)),
            "mv": replace(m, materials=(replace(m.materials[0],
                                                hydraulic=tr.hydraulic(mv=2e-3)),)),
        }
        for name, other in moved.items():
            got, _g = _heads(other)
            assert np.max(np.abs(got - base)) > 1e-6, name
        p3 = moved["initial"]
        p4 = replace(p3, flow=replace(p3.flow, initial_pressure_head=4.0))
        assert np.max(np.abs(_heads(p3)[0] - _heads(p4)[0])) > 1e-6

    def test_the_retention_and_the_passes(self):
        # an aquifer that reaches over its water table: y from -1 to 1.5 with
        # heads near 0, so its top is unsaturated
        flowing = md.FlowSettings(transient=True, relaxation=0.5, time_steps=4)
        m = tr.aquifer(times=(0.0, 2000.0), left=(0.2, 1.2), right=(0.2, 0.2), depth=2.5,
                       top=1.5, flow=flowing)
        base, flows = _heads(m)
        assert min(n.y - h for n, h in zip(flows[1].mesh.core.nodes, base)) < -0.5
        for key, value in (("wc_sat", 0.45), ("wc_res", 0.1), ("wc_alpha", 2.0),
                           ("wc_n", 3.0)):
            other = replace(m, materials=(replace(m.materials[0], hydraulic=tr.hydraulic(
                **{key: value})),))
            assert np.max(np.abs(_heads(other)[0] - base)) > 1e-6, key
        few = replace(m, flow=replace(flowing, step_iterations=2))
        assert np.max(np.abs(_heads(few)[0] - base)) > 1e-6
