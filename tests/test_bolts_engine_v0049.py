# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.49 (spec 014, part A: T1, T3; D2, D3, D11, D15) — the bolt in the
engine: its bar, its tie to the rock and its interface, against exact
solutions.

Invariants protected:

* **a tied point moves as a point force is shared** (D2; Zienkiewicz and
  Taylor 2000, Eq. 2.10): the row of a point of a T3 and of a T6 is e
  times the shape functions at it (``loads.point_forces``);
* **the stiffness is symmetric and a rigid motion strains nothing**: with
  the rock and the bolt's own dofs moved as one rigid body (translation and
  rotation), the bars and the interfaces give no force;
* **the bar with an interface on a rigid medium is its closed solution**
  (D3; comprobaciones/barra_interfaz.py): the bolt of VER-STR-12 pulled
  with 53, 84 and 87 kN (elastic, a slipping length of 3.5 cm, of 26 cm),
  its head and N in every bar within 1e-4, the slipping points those of
  the closed solution; the error goes down as the bars get shorter;
* **the interface couples both ways** (the manual writes its matrix without
  the cross terms, T02 §1.8): with the rock elastic and held at the top,
  the reactions add up to the pull;
* **a bonded bolt in a homogeneous strain** (D2): fully bonded or end
  anchored, from one side of a block to the other across its elements,
  with T3 and T6, N = EA e^T eps e in every bar to rounding, and the field
  of the rock is the homogeneous one, untouched;
* **Rust is the reference** in all of them (D11).

Mutations (v0.0.49, by hand): listed in
spec/completed/014-bulones/tasks.md, T1 and T3.
"""
from __future__ import annotations

import math

import _bolted
import numpy as np
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import bolt as bt
from ogr_fem2d.engine.reference import loads, solver
from ogr_fem2d.engine.reference.bolt import BoltSection
from ogr_fem2d.model import bolts as mb

CLOSED = _bolted.barra_interfaz


def _identity(m: em.EngineModel) -> dict:
    """local dof = model dof: 2 per node, then the bolts' own."""
    base = 2 * len(m.nodes) + m.n_rotations
    out = {d: d for d in range(2 * len(m.nodes))}
    out.update({base + d: base + d for d in range(m.n_bolt_dofs)})
    return out


def _system(m: em.EngineModel, j: int = 0):
    """The bars of bolt ``j`` with every element active, on the model's
    dofs; and the number of dofs."""
    hosts = em.bolt_hosts(m, m.stages[0], j)
    base = 2 * len(m.nodes) + m.n_rotations
    bars = analysis._system_bars(m, j, hosts, _identity(m), base, [False] * (len(m.bolts[j].points) - 1))
    return bars, base + m.n_bolt_dofs


class TestTheTie:
    def test_a_tied_point_moves_as_a_point_force_is_shared(self):
        for npe in (3, 6):
            mesh, m = _bolted.homogeneous(mb.FULLY_BONDED, BoltSection(50.0), npe)
            b = m.bolts[0]
            e = b.direction
            shape = solver.SHAPES[npe]
            for k, hosts in enumerate(b.hosts):
                h = hosts[0]
                row = dict(analysis._tied_row(m, h, b.points[k], e, _identity(m)))
                xy = [m.nodes[n] for n in m.elements[h]]
                shared = loads.point_forces(shape, xy, *b.points[k], e[0], e[1])
                for n, (fx, fy) in zip(m.elements[h], shared):
                    assert abs(row[2 * n] - fx) < 1e-14 and abs(row[2 * n + 1] - fy) < 1e-14

    def test_symmetric_and_a_rigid_motion_strains_nothing(self):
        for kind in mb.KINDS:
            mesh, m = _bolted.pull_out((0.05,), nodes_per_element=6, nx=4, ny=6)
            bolt, _n = mb.engine_bolt(mesh.nodes, mesh.elements, (-0.13, 0.55), (0.11, 0.05), kind,
                                      0, 0, bonded=0.4)
            m = em.EngineModel(m.analysis, m.nodes, m.elements, m.materials, m.element_material,
                               (em.Stage((True,) * len(m.elements)),), bolt_sections=m.bolt_sections,
                               bolts=(bolt,))
            bars, n = _system(m)
            group = bt.Bolts(tuple(bars), n)
            rows, cols = group.pattern()
            k = np.zeros((n, n))
            np.add.at(k, (rows, cols), group.elastic_values())
            assert np.allclose(k, k.T, atol=1e-12 * abs(k).max()), kind
            e = bolt.direction
            base = 2 * len(m.nodes)
            for a, b_, c in ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)):
                u = np.zeros(n)
                for node, (x, y) in enumerate(m.nodes):
                    u[2 * node], u[2 * node + 1] = a - c * y, b_ + c * x
                for p, d in zip(bolt.points, bolt.dofs):
                    if d is not None:
                        u[base + d] = (a - c * p[1]) * e[0] + (b_ + c * p[0]) * e[1]
                f = group.update(group.zero_states(), list(u)).forces
                assert max(abs(v) for v in f) < 1e-12 * abs(k).max(), (kind, a, b_, c)


class TestTheInterface:
    def test_the_bar_on_a_rigid_medium_is_its_closed_solution(self):
        d = _bolted.STR12
        mesh, m = _bolted.pull_out(d["pulls"])
        for variant in (solver.REFERENCE, RUST):
            for f, out in zip(d["pulls"], analysis.run(m, variant)):
                ls, head, n_of, _q, _w = CLOSED.solution(f, d["EA"], d["k"], d["q_max"], d["L"])
                forces = out.bolt_forces[0]
                assert abs(-forces.points[0][1] / head - 1.0) < 1e-4, (f, forces.points[0])
                for s0, s1, n, *_ in forces.bars:
                    # N is constant in a bar: the closed N at its middle, to the bars' error
                    assert abs(n - n_of(0.5 * (s0 + s1))) < 1e-4 * f, (f, s0, n)
                bar = max(b[1] - b[0] for b in forces.bars)
                for s, _tau, _delta, slipping in forces.interface:
                    if s < ls - bar:
                        assert slipping, (f, s, ls)
                    elif s > ls + bar:
                        assert not slipping, (f, s, ls)
                assert any(p[3] for p in forces.interface) == (ls > 0.0)
                # D3: tau along the bolt from its head; a pull-out drags the rock outwards
                assert forces.interface[0][1] < 0.0 and forces.bars[0][2] > 0.0

    def test_it_converges_with_the_bars(self):
        d = _bolted.STR12
        f = d["pulls"][1]
        _ls, head, _n, _q, _w = CLOSED.solution(f, d["EA"], d["k"], d["q_max"], d["L"])
        errors = []
        for ny in (3, 6, 12):
            _mesh, m = _bolted.pull_out((f,), nx=2, ny=ny)
            errors.append(abs(-analysis.run(m)[0].bolt_forces[0].points[0][1] / head - 1.0))
        assert errors[0] > errors[1] > errors[2], errors

    def test_the_interface_couples_both_ways(self):
        mesh, m = _bolted.pull_out((0.053,), rigid=False)
        out = analysis.run(m)[0]
        total = sum(r[1] for r in out.reactions.values())
        # the rock takes the pull, upwards: its supports hold it down
        assert abs(total + 0.053) < 1e-9, total
        assert max(abs(u) for u in out.displacement) > 0.0


class TestHomogeneous:
    def test_a_bonded_bolt_takes_the_strain_and_leaves_the_field(self):
        strain = (1e-3, -4e-4, 6e-4)
        for npe in (3, 6):
            bare = None
            for kind in (mb.FULLY_BONDED, mb.END_ANCHORED):
                mesh, m = _bolted.homogeneous(kind, BoltSection(50.0), npe, strain=strain)
                e = m.bolts[0].direction
                ess = strain[0] * e[0] ** 2 + strain[1] * e[1] ** 2 + strain[2] * e[0] * e[1]
                if bare is None:
                    bare = analysis.run(em.EngineModel(m.analysis, m.nodes, m.elements, m.materials,
                                                       m.element_material, m.stages))[0]
                for variant in (solver.REFERENCE, RUST):
                    out = analysis.run(m, variant)[0]
                    bars = out.bolt_forces[0].bars
                    assert len(bars) == (1 if kind == mb.END_ANCHORED else 8), (kind, len(bars))
                    for bar in bars:
                        assert abs(bar[2] / (50.0 * ess) - 1.0) < 1e-12, (npe, kind, bar)
                    for s, s0 in zip(out.stresses, bare.stresses):
                        assert max(abs(a - b) for a, b in zip(s, s0)) < 1e-12, (npe, kind)
