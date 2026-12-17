# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.74 (spec 019, part A: T1 to T4) — the coupling of the pore water in the
engine: Biot's consolidation on the six-node triangle with a linear,
continuous pressure, and its limit with no time, the undrained response
(docs/motor/consolidacion.md).

Invariants protected:

* **the element matrices** (Zienkiewicz and Taylor 2000, Eqs. 19.76 and
  19.80): Q^T u of a linear displacement field is eps_v int N_p dV (plane
  strain and axisymmetry); H has no flux for a uniform pressure and is
  A grad(L)^T k grad(L) on a straight triangle; S = (1/M) A/12 (1 + I);
* **the oedometric instant** (spec 019, D6, D7; the identity of the
  equations in comprobaciones/terzaghi.py): a column under q with the
  material undrained gives p = q at every corner and no settlement with
  incompressible water, and p = q / (1 + n Eoed / Kw) with 1/M = n/Kw, in
  plane strain and in axisymmetry, exact;
* **Terzaghi**: the consolidation of the column tends to the series as the
  mesh and the step are refined;
* **the limits**: a consolidation long enough ends at the drained answer;
  a consolidation with k = 0 is the undrained instant; the excess of a
  stage that is not coupled stays where it was (frozen) and moves nothing;
* **Rust = reference** on a coupled stage;
* **rule 7**: theta, the storage, the permeability, the duration, the
  drained nodes and the undrained flag move the number; the tangent of the
  scheme is exact (an elastic step converges in one iteration);
* **the refusals**: three-node triangles, theta out of [1/2, 1], a
  negative duration, a consolidation with nothing porous;
* **nothing else changes**: a porous material in stages with no coupling
  gives the bits of a model without it.
"""
from __future__ import annotations

import math
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.mesh_structured import graded, rectangle
from ogr_fem2d.engine.reference import coupling as cp
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.elastic import Elastic

CHECKS = (Path(__file__).resolve().parents[1] / "spec" / "completed"
          / "019-no-drenado-y-consolidacion" / "comprobaciones")
if str(CHECKS) not in sys.path:
    sys.path.insert(0, str(CHECKS))
import terzaghi as tz  # noqa: E402

E, NU, K, H, Q = 200.0, 0.3, 0.01, 10.0, 1.0
EOED = E * (1 - NU) / ((1 + NU) * (1 - 2 * NU))


def _column(ny=10, growth=1.0, width=1.0, x0=0.0, kind=em.PLANE_STRAIN, material=None,
            stages=(("instant", {}),), height=H, steps=10, nx=1):
    """A column of six-node triangles, rollers on the sides, fixed base, the
    load q on the top, with ``stages``: ("instant", fields) a stage of no
    time, ("consolidate", (duration, fields)) one that lasts, drained at the
    top."""
    mesh = rectangle(graded(x0, x0 + width, nx), graded(0.0, height, ny, growth))
    held = {}
    for n in mesh.boundary["left"] + mesh.boundary["right"]:
        held[n] = em.Restraint(n, True, False)
    for n in mesh.boundary["bottom"]:
        held[n] = em.Restraint(n, True, True)
    loads = tuple(em.EdgeLoad(e, k, (0.0, -Q), (0.0, -Q)) for e, k in mesh.boundary_sides["top"])
    act = (True,) * len(mesh.elements)
    top = tuple(mesh.boundary["top"])
    out = []
    for kind_of, data in stages:
        if kind_of == "instant":
            out.append(em.Stage(act, tuple(held.values()), edge_loads=loads, steps=1, **data))
        else:
            duration, data = data
            out.append(em.Stage(act, tuple(held.values()), edge_loads=loads, steps=steps,
                                duration=duration, drained=top, **data))
    material = material or em.Material(Elastic(E, NU), 0.0, permeability=(K, K, 0.0),
                                       undrained=True)
    m = em.EngineModel(kind, tuple(mesh.nodes), tuple(mesh.elements), (material,),
                       (0,) * len(mesh.elements), tuple(out))
    return mesh, m


def _axis(mesh, x0=0.0):
    return sorted([n for n, (x, _y) in enumerate(mesh.nodes) if x == x0],
                  key=lambda n: mesh.nodes[n][1])


def _corners(m):
    return sorted({n for e in m.elements for n in e[:3]})


# ------------------------------------------------------------ the element
class TestTheElement:
    XY = [(0.3, 0.2), (2.1, 0.5), (0.9, 1.7)]

    def _six(self, xy):
        a, b, c = xy
        mid = lambda p, q: (0.5 * (p[0] + q[0]), 0.5 * (p[1] + q[1]))
        return [a, b, c, mid(a, b), mid(b, c), mid(c, a)]

    def _area(self, xy):
        (x1, y1), (x2, y2), (x3, y3) = xy
        return 0.5 * ((x2 - x1) * (y3 - y1) - (x3 - x1) * (y2 - y1))

    def test_q_gives_the_volumetric_strain_of_a_linear_field(self):
        six = self._six(self.XY)
        q, _h, _s = cp.element_matrices(six, (1.0, 1.0, 0.0), 0.0, False)
        u = np.array([c for (x, y) in six for c in (0.3 * x + 0.1 * y, -0.2 * y + 0.05 * x)])
        assert np.allclose(q.T @ u, 0.1 * self._area(self.XY) / 3.0, rtol=1e-13, atol=0)

    def test_q_in_axisymmetry_carries_the_hoop_strain(self):
        six = self._six(self.XY)
        q, _h, _s = cp.element_matrices(six, (1.0, 1.0, 0.0), 0.0, True)
        a, b = 0.3, -0.2
        u = np.array([c for (x, y) in six for c in (a * x, b * y)])
        # eps_v = eps_r + eps_z + eps_theta = a + b + a, times int N_p 2 pi r dA
        ring = []
        for k in range(3):
            # int L_k r dA = A (2 x_k + x_j + x_l)/12 over a straight triangle
            xs = [p[0] for p in self.XY]
            ring.append(2 * math.pi * self._area(self.XY) * (xs[k] + sum(xs)) / 12.0)
        assert np.allclose(q.T @ u, (2 * a + b) * np.array(ring), rtol=1e-12, atol=0)

    def test_h_is_the_flux_of_a_straight_triangle(self):
        six = self._six(self.XY)
        k = (2.0, 0.5, 0.3)
        _q, h, _s = cp.element_matrices(six, k, 0.0, False)
        (x1, y1), (x2, y2), (x3, y3) = self.XY
        area = self._area(self.XY)
        grad = np.array([[y2 - y3, y3 - y1, y1 - y2], [x3 - x2, x1 - x3, x2 - x1]]) / (2 * area)
        kk = np.array([[k[0], k[2]], [k[2], k[1]]])
        assert np.allclose(h, area * grad.T @ kk @ grad, rtol=1e-12, atol=1e-14)
        assert np.allclose(h @ np.ones(3), 0.0, atol=1e-13)

    def test_s_is_the_mass_of_the_corners(self):
        six = self._six(self.XY)
        _q, _h, s = cp.element_matrices(six, (0.0, 0.0, 0.0), 3e-4, False)
        expected = 3e-4 * self._area(self.XY) / 12.0 * (np.ones((3, 3)) + np.eye(3))
        assert np.allclose(s, expected, rtol=1e-13, atol=0)


# ------------------------------------------------- the oedometric column
class TestTheOedometricInstant:
    def test_incompressible_water_takes_the_whole_load(self):
        for kind, x0 in ((em.PLANE_STRAIN, 0.0), (em.AXISYMMETRIC, 1.0)):
            mesh, m = _column(ny=6, kind=kind, x0=x0)
            for variant in (solver.REFERENCE, RUST):
                o = analysis.run(m, variant)[0]
                p = np.array(o.excess_nodes)
                assert np.allclose(p[_corners(m)], Q, rtol=0, atol=1e-11), kind
                assert np.allclose(o.displacement, 0.0, atol=1e-13)
                # the total pressure of the points is the excess (no water of the stage)
                assert np.allclose(o.pore_pressures, Q, atol=1e-11)

    def test_with_the_water_compressible(self):
        n, kw = 0.4, 2.0e3                       # soft water: B well below 1
        material = em.Material(Elastic(E, NU), 0.0, permeability=(K, K, 0.0),
                               storage=n / kw, undrained=True)
        p0 = tz.instant(Q, E, NU, n, kw)
        assert p0 < 0.995
        for kind, x0 in ((em.PLANE_STRAIN, 0.0), (em.AXISYMMETRIC, 1.0)):
            mesh, m = _column(ny=6, kind=kind, x0=x0, material=material)
            o = analysis.run(m)[0]
            assert np.allclose(np.array(o.excess_nodes)[_corners(m)], p0, rtol=1e-11, atol=0)
            # the settlement: the effective stress q - p0 over Eoed
            top = max(y for _x, y in mesh.nodes)
            tops = [k for k, (_x, y) in enumerate(mesh.nodes) if y == top]
            settle = -np.array(o.displacement)[[2 * k + 1 for k in tops]]
            assert np.allclose(settle, (Q - p0) * H / EOED, rtol=1e-10)


class TestTerzaghi:
    TIMES = (0.01, 0.1, 0.5)

    def _errors(self, ny, growth, steps):
        tscale = H * H / tz.cv()
        stages = [("instant", {})]
        prev = 0.0
        for tv in self.TIMES:
            stages.append(("consolidate", ((tv - prev) * tscale, {})))
            prev = tv
        mesh, m = _column(ny=ny, growth=growth, stages=stages, steps=steps)
        out = analysis.run(m, RUST)
        axis = _axis(mesh)
        return [max(abs(o.excess_nodes[n] - tz.excess(H - mesh.nodes[n][1], tv)) for n in axis)
                for o, tv in zip(out[1:], self.TIMES)]

    def test_tends_to_the_series(self):
        coarse = self._errors(8, 1.0, 10)
        fine = self._errors(24, 0.95, 40)
        for c, f in zip(coarse, fine):
            assert f < 0.5 * c
        assert max(fine) < 0.01


class TestTheLimits:
    def test_a_long_consolidation_ends_drained(self):
        mesh, m = _column(ny=6, stages=(("instant", {}), ("consolidate", (5e4, {}))), steps=20)
        o = analysis.run(m)[-1]
        assert np.allclose(o.excess_nodes, 0.0, atol=1e-9)
        dry = replace(m, materials=(em.Material(Elastic(E, NU), 0.0),),
                      stages=(replace(m.stages[0], duration=0.0, drained=()),))
        drained = analysis.run(dry)[0]
        assert np.allclose(o.displacement, drained.displacement, rtol=1e-8, atol=1e-12)
        assert np.allclose(np.array(o.stresses), np.array(drained.stresses), atol=1e-9)

    def test_no_permeability_is_the_instant(self):
        material = em.Material(Elastic(E, NU), 0.0, permeability=(0.0, 0.0, 0.0),
                               undrained=False)
        _mesh, m = _column(ny=5, material=material,
                           stages=(("consolidate", (100.0, {})),), steps=1)
        m = replace(m, stages=(replace(m.stages[0], drained=()),))
        timed = analysis.run(m)[0]
        _mesh, m2 = _column(ny=5, stages=(("instant", {}),))
        instant = analysis.run(m2)[0]
        assert np.allclose(timed.excess_nodes, instant.excess_nodes, rtol=0, atol=1e-11)
        assert np.allclose(timed.displacement, instant.displacement, atol=1e-13)

    def test_the_excess_of_an_uncoupled_stage_stays(self):
        dry = em.Material(Elastic(E, NU), 0.0, permeability=(K, K, 0.0), undrained=False)
        _mesh, m = _column(ny=5, stages=(("instant", {}), ("instant", {})))
        # the second stage: the same load with the material drained (not coupled)
        m = replace(m, materials=(m.materials[0], dry),
                    stages=(m.stages[0], replace(m.stages[1],
                                                 element_material=(1,) * len(m.elements))))
        first, second = analysis.run(m)
        assert np.allclose(second.excess_nodes, first.excess_nodes, atol=0)
        assert np.allclose(second.displacement, first.displacement, atol=1e-12)
        assert not any(second.coupled)

    def test_what_enters_has_no_excess(self):
        # a column of two layers; the upper one excavated after the instant and
        # filled again with a drained material: it comes back unstressed and
        # with no excess (spec 019), so with no load nothing moves
        mesh, m = _column(ny=4, stages=(("instant", {}), ("instant", {}), ("instant", {})))
        upper = tuple(all(mesh.nodes[n][1] >= 0.5 * H for n in e[:3]) for e in m.elements)
        lower_nodes = {n for e, u in zip(m.elements, upper) if not u for n in e}
        second = replace(m.stages[1], active=tuple(not u for u in upper), edge_loads=(),
                         restraints=tuple(r for r in m.stages[1].restraints
                                          if r.node in lower_nodes))
        # the third: the same as the second but the upper layer back, drained
        third = replace(m.stages[2], element_material=tuple(1 if u else 0 for u in upper))
        m = replace(m, materials=m.materials + (em.Material(Elastic(E, NU), 0.0),),
                    stages=(m.stages[0], second, third))
        out = analysis.run(m)
        top = [n for n, (_x, y) in enumerate(mesh.nodes) if y == H]
        assert all(abs(out[0].excess_nodes[n] - Q) < 1e-10 for n in top)
        per = m.n_points // len(m.elements)
        assert all(out[2].excess_points[g] == 0.0 for e, u in enumerate(upper) if u
                   for g in range(e * per, (e + 1) * per))
        # the upper layer enters unstressed under the same load of the top: it
        # carries it, and the lower layer, coupled, takes the difference
        assert out[2].solved

    def test_a_node_drained_later_loses_its_excess(self):
        _mesh, m = _column(ny=5, stages=(("instant", {}), ("consolidate", (1.0, {}))), steps=4)
        first, second = analysis.run(m)
        top = m.stages[1].drained
        assert all(abs(first.excess_nodes[n] - Q) < 1e-11 for n in top if n in _corners(m))
        assert all(second.excess_nodes[n] == 0.0 for n in top)
        # at once, not along the stage: the first step already drains them
        _mesh, short = _column(ny=5, stages=(("instant", {}), ("consolidate", (1e-3, {}))),
                               steps=1)
        quick = analysis.run(short)[1]
        assert all(quick.excess_nodes[n] == 0.0 for n in top)


class TestRustIsTheReference:
    def test_a_coupled_plastic_column(self):
        from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb
        law = MohrCoulomb(E, 0.0, 0.3, math.radians(25.0), 0.0)
        material = em.Material(law, 0.0, permeability=(K, K, 0.0), undrained=True)
        _mesh, m = _column(ny=6, nx=2, width=2.0, material=material,
                           stages=(("instant", {}), ("consolidate", (2.0, {}))), steps=5)
        a = analysis.run(m)
        b = analysis.run(m, RUST)
        for x, y in zip(a, b):
            assert np.allclose(x.displacement, y.displacement, rtol=1e-9, atol=1e-13)
            assert np.allclose(x.excess_nodes, y.excess_nodes, rtol=1e-9, atol=1e-12)


# ------------------------------------------------------------- rule 7
class TestRuleSeven:
    def _run(self, material=None, duration=20.0, theta=1.0, drained=True, steps=4):
        _mesh, m = _column(ny=5, material=material,
                           stages=(("instant", {}), ("consolidate", (duration, {"theta": theta}))),
                           steps=steps)
        if not drained:
            m = replace(m, stages=(m.stages[0], replace(m.stages[1], drained=())))
        return analysis.run(m)[-1]

    def test_each_moves_the_number(self):
        base = self._run()
        others = {
            "theta": self._run(theta=0.5),
            "storage": self._run(material=em.Material(Elastic(E, NU), 0.0,
                                                      permeability=(K, K, 0.0), storage=1e-3,
                                                      undrained=True)),
            "permeability": self._run(material=em.Material(Elastic(E, NU), 0.0,
                                                           permeability=(K, 3 * K, 0.0),
                                                           undrained=True)),
            "duration": self._run(duration=40.0),
            "drained": self._run(drained=False),
        }
        for name, other in others.items():
            assert not np.allclose(other.excess_nodes, base.excess_nodes, atol=1e-6), name

    def test_the_tangent_is_exact(self):
        # an elastic coupled step is linear: with the consistent tangent of
        # the scheme every increment converges in one iteration, any theta
        for theta in (0.5, 0.75, 1.0):
            last = self._run(theta=theta)
            assert last.increments and all(inc.iterations == 1 for inc in last.increments), theta

    def test_the_undrained_flag(self):
        _mesh, wet = _column(ny=4)
        dry = replace(wet, materials=(replace(wet.materials[0], undrained=False),))
        a, b = analysis.run(wet)[0], analysis.run(dry)[0]
        assert max(abs(x) for x in a.displacement) < 1e-12 < max(abs(x) for x in b.displacement)


# ------------------------------------------------------------ refusals
class TestRefusals:
    def _problems(self, m):
        return {p.rule for p in em.problems(m)}

    def test_three_node_triangles(self):
        mesh = rectangle([0.0, 1.0], [0.0, 1.0, 2.0], nodes_per_element=3)
        held = tuple(em.Restraint(n, True, True) for n in mesh.boundary["bottom"])
        m = em.EngineModel(em.PLANE_STRAIN, tuple(mesh.nodes), tuple(mesh.elements),
                           (em.Material(Elastic(E, NU), 0.0, undrained=True),),
                           (0,) * len(mesh.elements),
                           (em.Stage((True,) * len(mesh.elements), held),))
        assert "coupling_element" in self._problems(m)

    def test_theta_duration_and_nothing_porous(self):
        _mesh, m = _column(ny=2, stages=(("consolidate", (1.0, {"theta": 0.4})),))
        assert "coupling" in self._problems(m)
        bad = replace(m, stages=(replace(m.stages[0], theta=1.0, duration=-1.0),))
        assert "coupling" in self._problems(bad)
        none = replace(m, materials=(em.Material(Elastic(E, NU), 0.0),),
                       stages=(replace(m.stages[0], theta=1.0),))
        assert "coupling" in self._problems(none)
        try:
            analysis.run(none)
        except em.InputError:
            pass
        else:
            raise AssertionError("a consolidation with nothing porous was solved")


# ------------------------------------------------- nothing else changes
class TestNothingElseChanges:
    def test_a_porous_material_with_no_coupling(self):
        _mesh, porous = _column(ny=4, material=em.Material(Elastic(E, NU), 0.0,
                                                           permeability=(K, K, 0.0)))
        dry = replace(porous, materials=(em.Material(Elastic(E, NU), 0.0),))
        for variant in (solver.REFERENCE, RUST):
            a, b = analysis.run(porous, variant)[0], analysis.run(dry, variant)[0]
            assert a.displacement == b.displacement
            assert a.stresses == b.stresses
            assert a.reactions == b.reactions
            assert b.excess_nodes is None and a.pore_pressures is None
            assert not any(a.excess_nodes)
