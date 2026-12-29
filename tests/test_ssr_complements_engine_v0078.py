# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.78 (spec 020, part A: T1 to T4) — the pseudo-static body force, the
values per integration point and the power curve in the engine
(docs/motor/entrada.md, docs/motor/leyes.md, docs/motor/reduccion.md).

Invariants protected:

* **the seismic body force** (D5-D7): gamma (kh, kv - 1) per point; the
  total of the stage load is (kh W, (kv - 1) W) with W the weight of the
  active ground; an elastic block with kh and kv is the block with the
  gravity turned and scaled (the rotated mesh, the same answer rotated
  back); the force of an excavation carries it; kh and kv move the number;
  with none, the bits of before;
* **the values per point** (D12-D14): values equal to the material's give
  the same bits; an oedometric column with E linear in depth settles the
  integral of q / M(z), with M the oedometric modulus of each point; Rust =
  reference; the strength reduction reduces each point by its law's rule;
  an elastic copy of the reduction keeps the E of each point; E varying in
  a coupled element is refused;
* **the power curve at a Gauss point** (rule 8; D8-D11): with b = 1 it is
  Mohr-Coulomb with phi = arctan a, c = a d, psi = r phi (stresses and
  consistent tangents on random paths through every region; at the apex, the
  stresses alone since spec 038); with b < 1 the
  circle of every plastic point is tangent to the envelope, the distance
  measured apart (comprobaciones/curva_potencial.py); the tangent against
  differences; the apex with r > 0 and its refusal with r = 0; tau / F is
  a / F; b, d and r out of their range are refused; a return whose residual
  is at its rounding is taken (v0.0.81);
* **the power curve in a model**: the Rust variant hands it to the
  reference (the same bits); a, b, d and r move the number (rule 7).
"""
from __future__ import annotations

import math
import random
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine import strength_reduction as ssr
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.mesh_structured import graded, rectangle
from ogr_fem2d.engine.reference import power_curve as pcv
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb, ReturnMappingError, principal_in_plane
from ogr_fem2d.engine.reference.reduction import reduced

CHECKS = (Path(__file__).resolve().parents[1] / "spec" / "completed"
          / "020-complementos-ssr" / "comprobaciones")
if str(CHECKS) not in sys.path:
    sys.path.insert(0, str(CHECKS))
import curva_potencial as cpt  # noqa: E402

E, NU, GAMMA = 1e4, 0.3, 20.0


def _block(nx=4, ny=4, width=2.0, height=1.0, material=None, stage=None, nodes=None):
    """A block of six-node triangles on a fixed base (x and y held), the
    rest free, with its weight from nought."""
    mesh = rectangle(graded(0.0, width, nx), graded(0.0, height, ny))
    held = tuple(em.Restraint(n, True, True) for n in mesh.boundary["bottom"])
    material = material or em.Material(Elastic(E, NU), GAMMA)
    s = em.Stage((True,) * len(mesh.elements), held, steps=1, **(stage or {}))
    m = em.EngineModel(em.PLANE_STRAIN, tuple(nodes or mesh.nodes), tuple(mesh.elements),
                       (material,), (0,) * len(mesh.elements), (s,))
    return mesh, m


# --------------------------------------------------------------- the seismic force
class TestTheSeismicForce:
    def test_the_total_of_the_stage_load_is_k_times_the_weight(self):
        mesh, m = _block(width=2.0, height=1.0)
        weight = GAMMA * 2.0 * 1.0
        for kh, kv in ((0.0, 0.0), (0.15, 0.0), (-0.3, 0.1), (0.2, -0.05)):
            mm = replace(m, stages=(replace(m.stages[0], seismic=(kh, kv)),))
            f = analysis.stage_load(mm, 0)
            assert math.isclose(f[0::2].sum(), kh * weight, rel_tol=1e-12, abs_tol=1e-11)
            assert math.isclose(f[1::2].sum(), (kv - 1.0) * weight, rel_tol=1e-12)

    def test_none_gives_the_bits_of_before(self):
        mesh, m = _block()
        a = analysis.stage_load(m, 0)
        b = analysis.stage_load(replace(m, stages=(replace(m.stages[0], seismic=(0.0, 0.0)),)), 0)
        assert a.tobytes() == b.tobytes()
        # and with weights per point (spec 010) the same
        per = m.n_points // len(m.elements)
        w = (GAMMA,) * m.n_points
        c = analysis.stage_load(replace(m, stages=(replace(m.stages[0], unit_weights=w),)), 0)
        assert np.allclose(a, c, rtol=0, atol=1e-12) and per == 3

    def test_with_weights_per_point_it_is_the_same_force(self):
        mesh, m = _block()
        s = replace(m.stages[0], seismic=(0.2, -0.1))
        a = analysis.stage_load(replace(m, stages=(s,)), 0)
        b = analysis.stage_load(replace(m, stages=(replace(s, unit_weights=(GAMMA,) * m.n_points),)), 0)
        assert np.allclose(a, b, rtol=0, atol=1e-12)

    def test_it_is_the_gravity_turned_and_scaled(self):
        """b = gamma (kh, kv - 1): the block rotated by theta = atan2(kh, 1 -
        kv) under the gravity gamma |(kh, kv - 1)| along -y, with its base
        fixed in x and y (which turns with it), gives the same displacements
        turned back."""
        kh, kv = 0.25, -0.1
        mesh, m = _block(nx=3, ny=3)
        seismic = replace(m, stages=(replace(m.stages[0], seismic=(kh, kv)),))
        u = np.array(analysis.run(seismic)[0].displacement).reshape(-1, 2)
        # x' = R x with R the turn by -alpha, tan alpha = kh / (1 - kv): the
        # gravity (0, -g) of the turned block is R^T (0, -g) = (kh, kv - 1) gamma here
        theta = -math.atan2(kh, 1.0 - kv)
        c, s = math.cos(theta), math.sin(theta)
        turned = tuple((c * x - s * y, s * x + c * y) for x, y in mesh.nodes)
        g = GAMMA * math.hypot(kh, 1.0 - kv)
        _, mt = _block(nx=3, ny=3, nodes=turned, material=em.Material(Elastic(E, NU), g))
        ut = np.array(analysis.run(mt)[0].displacement).reshape(-1, 2)
        back = np.column_stack([c * ut[:, 0] + s * ut[:, 1], -s * ut[:, 0] + c * ut[:, 1]])
        assert np.allclose(u, back, rtol=0, atol=1e-10 * np.abs(u).max())

    def test_kh_and_kv_move_the_number(self):
        mesh, m = _block()
        base = np.array(analysis.run(m)[0].displacement)
        for seismic in ((0.1, 0.0), (0.0, 0.1)):
            mm = replace(m, stages=(replace(m.stages[0], seismic=seismic),))
            moved = np.array(analysis.run(mm)[0].displacement)
            assert np.abs(moved - base).max() > 1e-3 * np.abs(base).max(), seismic

    def test_an_excavation_carries_it(self):
        mesh, m = _block()
        s = replace(m.stages[0], seismic=(0.3, 0.0))
        out = analysis.excavation_force(replace(m, stages=(s, s)), 1, 0, [(0.0,) * 4] * 3)
        plain = analysis.excavation_force(replace(m, stages=(m.stages[0],) * 2), 1, 0,
                                          [(0.0,) * 4] * 3)
        # with no stress, E = -(body force): its x components sum to -kh W_e
        area = 0.5 * 0.5 * 0.25
        assert math.isclose(plain[0::2].sum(), 0.0, abs_tol=1e-12)
        assert math.isclose(out[0::2].sum(), -0.3 * GAMMA * area, rel_tol=1e-12)

    def test_a_coefficient_not_finite_is_refused(self):
        mesh, m = _block()
        bad = replace(m, stages=(replace(m.stages[0], seismic=(math.inf, 0.0)),))
        try:
            em.validate(bad)
        except em.InputError as err:
            assert any(p.rule == "seismic" for p in err.problems)
        else:
            raise AssertionError("not refused")


# --------------------------------------------------------- the values per point
def _column(n=24, e0=2000.0, alpha=3000.0, height=4.0, values=True, law=None):
    """An oedometric column (rollers on the sides, fixed base) under q on the
    top, E = e0 + alpha (height - y) at every point when ``values``."""
    q = 10.0
    mesh = rectangle(graded(0.0, 0.5, 1), graded(0.0, height, n))
    held = {n_: em.Restraint(n_, True, False) for n_ in mesh.boundary["left"] + mesh.boundary["right"]}
    for n_ in mesh.boundary["bottom"]:
        held[n_] = em.Restraint(n_, True, True)
    loads = tuple(em.EdgeLoad(e, k, (0.0, -q), (0.0, -q)) for e, k in mesh.boundary_sides["top"])
    s = em.Stage((True,) * len(mesh.elements), tuple(held.values()), edge_loads=loads, steps=1)
    base = em.EngineModel(em.PLANE_STRAIN, tuple(mesh.nodes), tuple(mesh.elements),
                          (em.Material(law or Elastic(e0, NU), 0.0),), (0,) * len(mesh.elements), (s,))
    if values:
        from ogr_fem2d.engine.initial_stress import integration_point_coordinates
        xy = integration_point_coordinates(base)
        ys = tuple(e0 + alpha * (height - y) for _x, y in xy)
        base = replace(base, materials=(replace(base.materials[0], point_values=(("young", ys),)),))
    return mesh, base, q


class TestTheValuesPerPoint:
    def test_values_equal_to_the_material_give_the_same_bits(self):
        mesh, m, _q = _column(n=6, values=False)
        same = replace(m, materials=(replace(m.materials[0], point_values=(
            ("young", (m.materials[0].law.young,) * m.n_points),)),))
        for variant in (RUST, solver.REFERENCE):
            a = analysis.run(m, variant)[0]
            b = analysis.run(same, variant)[0]
            assert np.array(a.displacement).tobytes() == np.array(b.displacement).tobytes()
        none = replace(m, materials=(replace(m.materials[0], point_values=(
            ("young", (None,) * m.n_points),)),))
        c = analysis.run(none)[0]
        assert np.array(a.displacement).tobytes() == np.array(c.displacement).tobytes()

    def test_the_column_settles_the_integral_of_q_over_m(self):
        e0, alpha, h = 2000.0, 3000.0, 4.0
        k = (1 - NU) / ((1 + NU) * (1 - 2 * NU))          # M = k E
        exact = q_ = None
        errors = []
        for n in (32, 64):
            mesh, m, q_ = _column(n=n, e0=e0, alpha=alpha, height=h)
            exact = q_ / (k * alpha) * math.log((e0 + alpha * h) / e0)
            u = np.array(analysis.run(m)[0].displacement)
            top = [n_ for n_, (x, y) in enumerate(mesh.nodes) if y == h]
            settle = -u[[2 * n_ + 1 for n_ in top]]
            errors.append(np.abs(settle / exact - 1.0).max())
        # second order: halving the elements quarters the error (3.2e-4, 7.5e-5)
        assert errors[1] < 1e-4 and errors[0] / errors[1] > 3.5, errors
        # and with E constant the settlement is not that one (rule 7)
        _m2, flat, _ = _column(n=64, values=False, e0=e0)[0:3]
        u2 = np.array(analysis.run(flat)[0].displacement)
        assert abs(-u2[2 * top[0] + 1] - exact) > 0.1 * exact

    def test_rust_is_the_reference(self):
        mesh, m, _q = _column(n=8)
        a = np.array(analysis.run(m, solver.REFERENCE)[0].displacement)
        b = np.array(analysis.run(m, RUST)[0].displacement)
        assert np.allclose(a, b, rtol=1e-11, atol=1e-15)

    def test_the_reduction_reduces_each_point(self):
        mc = MohrCoulomb(E, NU, 10.0, math.radians(30.0), math.radians(30.0), tension=2.0)
        mesh, m, _q = _column(n=4, values=False, law=mc)
        cs = tuple(5.0 + g for g in range(m.n_points))
        ts = tuple(0.0 if g % 2 else None for g in range(m.n_points))
        m = replace(m, materials=(replace(m.materials[0], point_values=(
            ("cohesion", cs), ("tension", ts))),))
        probe = ssr.trial_model(m, 2.0)
        values = dict(probe.materials[0].point_values)
        assert np.allclose(values["cohesion"], np.array(cs) / 2.0, rtol=1e-15)
        # the tension of a point divided by max(F, 1); where None, the material's reduced
        assert all(t == (0.0 if g % 2 else None) for g, t in enumerate(values["tension"]))
        assert em.law_at(probe.materials[0], 0).tension == 1.0      # 2 / F, the material's
        assert em.law_at(probe.materials[0], 3).cohesion == cs[3] / 2.0
        # F = 1: the same values
        assert ssr.trial_model(m, 1.0).materials[0].point_values == m.materials[0].point_values

    def test_an_elastic_copy_keeps_the_e_of_each_point(self):
        mc = MohrCoulomb(E, NU, 10.0, math.radians(30.0), math.radians(30.0))
        mesh, m, _q = _column(n=4, law=mc)
        probe = ssr.trial_model(m, 2.0, elastic=(True,) * len(m.elements))
        copy = probe.materials[probe.element_material[0]]
        assert isinstance(copy.law, Elastic) and copy.point_values == (
            ("young", dict(m.materials[0].point_values)["young"]),)

    def test_e_varying_in_a_coupled_element_is_refused(self):
        mesh, m, _q = _column(n=4)
        coupled = replace(m, materials=(replace(m.materials[0], undrained=True),))
        try:
            em.validate(coupled)
        except em.InputError as err:
            assert any(p.rule == "point_values" for p in err.problems)
        else:
            raise AssertionError("not refused")

    def test_a_point_with_a_wrong_law_is_named(self):
        mesh, m, _q = _column(n=2)
        ys = list(dict(m.materials[0].point_values)["young"])
        ys[4] = -1.0
        bad = replace(m, materials=(replace(m.materials[0], point_values=(("young", tuple(ys)),)),))
        try:
            em.validate(bad)
        except em.InputError as err:
            assert any("integration point 4" in p.where for p in err.problems), err.problems
        else:
            raise AssertionError("not refused")


# --------------------------------------------------------- the power curve
def _paths(law, seed, n_paths=40, n_steps=12, size=50.0, strain=3e-4):
    rng = random.Random(seed)
    for _ in range(n_paths):
        s = (-rng.uniform(0, size),) * 2 + (-rng.uniform(0, size), rng.uniform(-5, 5))
        steps = []
        for _ in range(n_steps):
            steps.append(tuple(rng.uniform(-strain, strain) for _ in range(3)))
        yield s, steps


class TestThePowerCurveAtAPoint:
    def test_with_b_1_it_is_mohr_coulomb(self):
        for a, d, r in ((0.7, 5.0, 1.0), (0.5, 0.0, 1.0), (0.9, 2.0, 0.5), (1.2, 0.3, 0.3)):
            pc = pcv.PowerCurve(E * 10, NU, a, 1.0, d, r)
            phi = math.atan(a)
            mc = MohrCoulomb(E * 10, NU, a * d, phi, r * phi)
            regions = set()
            for start, steps in _paths(pc, 1):
                s = start
                for de in steps:
                    u1, u2 = pc.integrate(s, (), de), mc.integrate(s, (), de)
                    assert np.allclose(u1.stress, u2.stress, rtol=1e-12, atol=1e-12)
                    if u2.region == "apex":
                        # the consistent tangent of a fixed point is nought; Mohr-Coulomb
                        # iterates there with the stiffness of spec 038 (D3)
                        assert not np.any(u1.tangent) and np.any(u2.tangent)
                    else:
                        assert np.allclose(u1.tangent, u2.tangent, rtol=1e-11, atol=1e-6)
                    regions.add(u2.region)
                    s = u2.stress
            assert {"elastic", "plane", "left edge", "right edge", "apex"} <= regions, regions

    def test_with_b_below_1_the_circle_touches_the_envelope(self):
        for a, b, d, r in ((3.39344, 0.6, 0.152, 1.0), (1.10721, 0.86, 0.0, 1.0),
                           (2.0, 0.7, 0.5, 0.4)):
            pc = pcv.PowerCurve(E * 10, NU, a, b, d, r)
            regions = set()
            for start, steps in _paths(pc, 3, n_paths=30, size=80.0, strain=4e-4):
                s = start
                for de in steps:
                    u = pc.integrate(s, (), de)
                    regions.add(u.region)
                    if u.region in ("surface", "l1", "l2"):
                        hi, lo, _t = principal_in_plane(u.stress[0], u.stress[1], u.stress[3])
                        p = sorted([hi, lo, u.stress[2]], reverse=True)
                        centre, radius = -(p[0] + p[2]) / 2, (p[0] - p[2]) / 2
                        gap = radius - cpt.distance(a, b, d, centre)
                        assert abs(gap) <= 1e-8 * max(1.0, abs(centre)), (a, b, gap)
                    s = u.stress
            assert {"elastic", "surface", "l1", "l2", "apex"} <= regions, regions

    def test_the_tangent_is_the_derivative(self):
        pc = pcv.PowerCurve(1e5, NU, 2.0, 0.7, 0.5, 0.4)
        checked = 0
        for start, steps in _paths(pc, 7, n_paths=20, size=60.0):
            s = start
            for de in steps:
                u = pc.integrate(s, (), de)
                if u.region in ("surface", "l1", "l2"):
                    h = 1e-8
                    for k in range(3):
                        de2 = list(de)
                        de2[k] += h
                        col = (np.array(pc.integrate(s, (), tuple(de2)).stress) - u.stress) / h
                        assert np.allclose(col[[0, 1, 3]], np.array(u.tangent)[:, k],
                                           rtol=0, atol=1e-4 * 1e5), (u.region, k)
                    checked += 1
                s = u.stress
        assert checked > 50

    def test_the_apex_with_dilatancy_and_without(self):
        de = (1e-3, 1e-3, 0.0)                      # hydrostatic extension, well past the apex
        out = pcv.PowerCurve(1e4, NU, 2.0, 0.7, 0.5, 0.5).integrate((0.0,) * 4, (), de)
        assert out.region == "apex" and np.allclose(out.stress, (0.5, 0.5, 0.5, 0.0))
        try:
            pcv.PowerCurve(1e4, NU, 2.0, 0.7, 0.5, 0.0).integrate((0.0,) * 4, (), de)
        except ReturnMappingError:
            pass
        else:
            raise AssertionError("r = 0 went to the apex")

    def test_a_return_at_its_rounding_is_taken(self):
        """v0.0.81 (spec 020, T12): a trial a hair outside the surface near the
        apex, met at a residual of 1e-12 that no step lowers (the stresses carry
        lambda E of the elasticity): the return is the surface's, not refused
        (the trials of case 055 failed with it, and the SSR read a collapse)."""
        m = pcv.PowerCurve(1e5, 0.3, 3.770488888888889, 0.6, 0.152, 1.0)
        for trial in ((0.15302241724091037, -0.4282678085581846, -1.5805817791015255),
                      (0.17391946693291227, -0.480699591009576, -1.7762514369648321)):
            sig, region, _mult = pcv.return_principal(m, trial)
            assert region == "surface", region
            assert abs(pcv.yield_function(m, sig[0], sig[2])) <= 1e-10

    def test_the_reduction_is_a_over_f(self):
        pc = pcv.PowerCurve(1e4, NU, 2.0, 0.7, 0.5, 0.5)
        assert reduced(pc, 1.0) is pc
        r = reduced(pc, 1.6)
        assert (r.a, r.b, r.d, r.dilation) == (2.0 / 1.6, 0.7, 0.5, 0.5)
        # tau_F(sigma_n) = tau(sigma_n) / F at every sigma_n
        for sn in (0.0, 1.0, 30.0):
            assert math.isclose(r.a * (sn + r.d) ** r.b, pc.a * (sn + pc.d) ** pc.b / 1.6,
                                rel_tol=1e-14)

    def test_the_parameters_out_of_range_are_refused(self):
        for bad in (dict(b=0.5), dict(b=1.2), dict(a=0.0), dict(d=-1.0), dict(dilation=1.5)):
            law = pcv.PowerCurve(**{**dict(young=1e4, poisson=NU, a=1.0, b=0.7, d=0.0,
                                           dilation=0.0), **bad})
            assert pcv.power_curve_problems(law), bad

    def test_a_b_d_and_r_move_the_stress(self):
        base = dict(young=1e5, poisson=NU, a=2.0, b=0.7, d=0.5, dilation=0.5)
        start, de = (-20.0, -20.0, -20.0, 0.0), (2e-3, -3e-3, 0.0)
        ref = np.array(pcv.PowerCurve(**base).integrate(start, (), de).stress)
        for name, value in (("a", 2.4), ("b", 0.8), ("d", 1.5), ("dilation", 1.0)):
            got = np.array(pcv.PowerCurve(**{**base, name: value}).integrate(start, (), de).stress)
            assert np.abs(got - ref).max() > 1e-3, name


class TestThePowerCurveInAModel:
    def _strip(self, law):
        mesh, m = _block(nx=4, ny=3, width=2.0, height=1.0, material=em.Material(law, 0.0))
        top = [(e, k) for e, k in mesh.boundary_sides["top"]
               if max(mesh.nodes[n][0] for n in mesh.elements[e][:3]) <= 1.0]
        loads = tuple(em.EdgeLoad(e, k, (0.0, -60.0), (0.0, -60.0)) for e, k in top)
        sides = tuple(em.Restraint(n, True, False) for n in mesh.boundary["left"]
                      + mesh.boundary["right"] if mesh.nodes[n][1] > 0.0)
        stage = replace(m.stages[0], restraints=m.stages[0].restraints + sides,
                        edge_loads=loads, steps=5)
        return replace(m, stages=(stage,))

    def test_rust_hands_it_to_the_reference(self):
        m = self._strip(pcv.PowerCurve(1e4, NU, 2.0, 0.7, 0.5, 0.5))
        a = analysis.run(m, solver.REFERENCE)[0]
        b = analysis.run(m, RUST)[0]
        assert any(a.plastic)
        # the points are the reference's; the linear solver is still Rust's (faer)
        assert np.allclose(a.displacement, b.displacement, rtol=1e-10, atol=1e-14)
        assert a.plastic == b.plastic

    def test_its_parameters_move_the_number(self):
        base = dict(young=1e4, poisson=NU, a=2.0, b=0.7, d=0.5, dilation=0.5)
        ref = np.array(analysis.run(self._strip(pcv.PowerCurve(**base)))[0].displacement)
        for name, value in (("a", 2.5), ("b", 0.8), ("d", 1.0), ("dilation", 1.0)):
            got = np.array(analysis.run(self._strip(pcv.PowerCurve(**{**base, name: value})))[0]
                           .displacement)
            assert np.abs(got - ref).max() > 1e-4 * np.abs(ref).max(), name
