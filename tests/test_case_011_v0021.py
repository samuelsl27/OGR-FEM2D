# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.21 (spec 008, T9; D5 bis, D13) — case 011, the circular hole in an
elastic-brittle-plastic Mohr-Coulomb medium (ficha VER-STR-30), against the
closed form of Park and Kim (2006) on the finite ring, with the model its
esperado.json fixes: the strip in axisymmetry that imposes the axial
symmetry the closed form supposes (tests/_brittle_hole.py). Since v0.0.24
on the mesh of 128 elements the owner fixed, as that of case 012.

Invariants protected:

* **the closed form is the one transcribed** (comprobaciones/hueco_fragil.
  py): in the infinite medium the integration of Park and Kim's Eq. (23)
  gives their closed form, Eq. (39); the plastic radius of the finite ring
  tends to that of the infinite medium, Eqs. (15)-(16), as b grows; the
  stresses are continuous in sigma_r at c and jump in sigma_theta from the
  residual surface to the peak one; and the numbers of esperado.json are
  those it gives;
* **the model is the case**: axisymmetry, the strip of the case's mesh, v
  held at every node and u at r = b, the stage settings of the case;
* **the case passes**: sigma_r and sigma_theta at every integration point
  farther from c than the radial length of its element within the 2 % of
  the case, relative to q; the marks bracket c within one element;
* **the mesh study, as the case tells it** (amended in v0.0.24): on the
  family of 8 to 256 elements the marks bracket c in every mesh and the
  error of the stresses goes down to 64 elements, the first inside the
  tolerance being that of 32; from 64 on it stays where the front leaves
  it. The mesh of the case is that of 128, which the owner fixed: the front
  of the model is an edge of the mesh's cells, so the error depends on
  where the edges fall, and with the edges moved (other gradings with the
  same number of elements) the mesh of 128 stays inside the tolerance and
  those of 32 and of 64 do not (tests/test_case_012_v0022.py, the same for
  case 012; comprobaciones/barrido_hueco_franja.py);
* **u(a) is informative, for the reason the case gives**: the closed-form
  displacement supposes sigma_z strictly between the in-plane pair in the
  plastic zone, and here most marked points are on the edge sigma_z =
  sigma_theta (those with r below the radius where the plane-strain
  sigma_z of the closed form reaches sigma_theta).
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import math

import _brittle_hole as bh
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference.quadrature import AXISYMMETRIC

closed = bh.closed


def _tolerance(case, magnitude) -> float:
    return next(c["tolerancia_relativa"] for c in case.case["comparaciones"]
                if c["magnitud"] == magnitude)


class TestTheClosedForm:
    def test_the_displacement_is_park_and_kim_s_eq_39(self):
        hole = bh.Case("011").hole
        inf = closed.infinite(hole)
        assert math.isclose(inf["u_a"], closed.u_closed_form_mc(hole, hole.a), rel_tol=1e-10)
        # Eq. (25) at the elastic-plastic radius, and Eq. (39) there
        assert math.isclose(inf["u_c"], closed.u_closed_form_mc(hole, inf["c"]), rel_tol=1e-10)

    def test_the_finite_ring_tends_to_the_infinite_medium(self):
        hole = bh.Case("011").hole
        c_inf = closed.radius_infinite(hole)
        gaps = [abs(closed.finite(hole, b)["c"] / c_inf - 1.0) for b in (40.0, 400.0, 4000.0)]
        assert gaps[0] > gaps[1] > gaps[2] and gaps[2] < 1e-5, gaps

    def test_the_jump_at_the_plastic_radius(self):
        case = bh.Case("011")
        hole, ref = case.hole, case.reference
        c = ref["c"]
        inner, outer = ref["stress"](c * (1 - 1e-12)), ref["stress"](c * (1 + 1e-12))
        assert math.isclose(inner[0], outer[0], rel_tol=1e-9)            # sigma_r continuous
        residual = closed.Hole(E=hole.E, nu=hole.nu, p0=hole.p0, a=hole.a, psi=hole.psi,
                               c=hole.c_r, phi=hole.phi_r)
        assert math.isclose(inner[1], closed.peak_theta(residual, inner[0]), rel_tol=1e-9)
        assert math.isclose(outer[1], closed.peak_theta(hole, outer[0]), rel_tol=1e-9)
        assert outer[1] - inner[1] > 0.8 * case.data["q"]               # the drop is large

    def test_the_numbers_of_the_case(self):
        case = bh.Case("011")
        ref, expected = case.reference, case.case["valor_esperado"]
        c = ref["c"]
        assert math.isclose(ref["c"], expected["c"], rel_tol=1e-12)
        assert math.isclose(ref["u_a"], expected["u_a"], rel_tol=1e-9)
        assert math.isclose(ref["s_rc"], expected["sigma_r_c"], rel_tol=1e-12)
        # the two sides of the jump: the case wrote them a hair away from c
        # (they agree to six figures, 174.234 and 87.632 MPa in caso.md)
        assert math.isclose(ref["stress"](c * (1 + 1e-13))[1], expected["sigma_theta_c_elastico"],
                            rel_tol=1e-6)
        assert math.isclose(ref["stress"](c * (1 - 1e-13))[1], expected["sigma_theta_c_plastico"],
                            rel_tol=1e-6)


class TestTheModelIsTheCase:
    def test_the_strip_of_the_case(self):
        case = bh.Case("011")
        d, m = case.data, case.case["modelo"]
        assert m["analisis"] == "axisimetria"
        n_radial, growth = case.mesh()
        assert (n_radial, growth) == (128, 1.69 ** 0.0625)
        radii, mesh, model = bh.model(case.law, d["a"], d["b"], n_radial, growth)
        assert model.analysis == AXISYMMETRIC
        assert radii[0] == d["a"] and radii[-1] == d["b"] and len(radii) == n_radial + 1
        assert len(mesh.elements) == 2 * n_radial and all(len(e) == 6 for e in mesh.elements)
        # eps_z = 0: every node held along the axis; the outer boundary fixed
        assert all(2 * n + 1 in model.restrained for n in range(len(mesh.nodes)))
        outer = {n for n, (x, _y) in enumerate(mesh.nodes) if x == d["b"]}
        assert {dof // 2 for dof in model.restrained if dof % 2 == 0} == outer
        s = case.settings()
        f = m["fase"]
        assert (s["steps"], s["tolerance"], s["max_iterations"], s["max_cuts"]) == (
            f["escalones"], f["tolerancia"], f["iteraciones_max"], f["particiones_max"])


class TestTheCase:
    @registro.caso("011-hueco-mohr-coulomb-fragil")
    def test_the_stresses_and_the_plastic_radius(self):
        case = bh.Case("011")
        radii, mesh, result = bh.solve(case, *case.mesh(), RUST)
        out = bh.compare(case, radii, mesh, result)
        registro.mide(out)
        assert out["stress_error"] <= _tolerance(case, "tensiones"), out["stress_error"]
        assert out["c_ok"], (out["marked_far"], out["unmarked_near"], out["c"], out["h"])
        assert result.cuts == 0 and result.repeats > 0

    def test_the_mesh_study(self):
        case = bh.Case("011")
        tolerance = _tolerance(case, "tensiones")
        errors = []
        for k, n_radial in enumerate((8, 16, 32, 64, 128, 256)):
            radii, mesh, result = bh.solve(case, n_radial, 1.69 ** (1.0 / 2 ** k), RUST)
            out = bh.compare(case, radii, mesh, result)
            assert out["c_ok"], n_radial
            # the front is an edge of the mesh's cells
            assert any(out["marked_far"] < edge < out["unmarked_near"] for edge in radii), n_radial
            errors.append(out["stress_error"])
        assert errors[0] > errors[1] > errors[2] > errors[3], errors
        assert [e <= tolerance for e in errors] == [False, False, True, True, True, True], errors
        # from 64 elements on, the error is that of the front, on the same edge in the three
        assert max(errors[3:]) - min(errors[3:]) < 0.1 * tolerance, errors

    def test_128_is_not_inside_by_where_its_edges_fall(self):
        # other gradings with the same number of elements move the edges of the cells, and
        # with them the front: s is the exponent of the growth, 1 that of the family. The
        # gradings are those of the sweep (comprobaciones/barrido_hueco_franja.py, --ns 40):
        # the four with the largest error with 128 elements at 20 steps, and one of those
        # outside with 32 and with 64 (c well into its cell, which breaks)
        case = bh.Case("011")
        tolerance = _tolerance(case, "tensiones")
        sweep = [0.80 + 0.45 * k / 39 for k in range(40)]

        def error(n_radial, s):
            k = math.log2(n_radial / 8)
            radii, mesh, result = bh.solve(case, n_radial, 1.69 ** (s / 2 ** k), RUST)
            out = bh.compare(case, radii, mesh, result)
            assert out["c_ok"], (n_radial, s)
            return out["stress_error"]

        fine = [error(128, sweep[k]) for k in (1, 15, 23, 33)]
        assert max(fine) <= tolerance, fine
        assert max(fine) > 2.0 * error(128, 1.0)        # the edges do move the error
        assert error(64, sweep[39]) > tolerance and error(32, sweep[1]) > 2.0 * tolerance

    def test_u_a_is_informative_for_the_reason_the_case_gives(self):
        case = bh.Case("011")
        assert case.case["u_a"]["estado"] == "informativa"
        radii, mesh, result = bh.solve(case, *case.mesh(), RUST)
        out = bh.compare(case, radii, mesh, result)
        # the condition of the comparison does not hold: most marked points
        # are not strictly inside the in-plane pair
        assert 0 < out["sigma_z_intermediate"] < 0.25 * out["marked"], out
        # where the closed form puts the edge: its plane-strain sigma_z,
        # (1 - 2 nu) q + nu (sigma_r + sigma_theta), reaches sigma_theta
        d, q = case.data, case.data["q"]

        def gap(r):
            s_r, s_t = closed.plastic_stress(case.hole, r)
            return (1 - 2 * d["nu"]) * q + d["nu"] * (s_r + s_t) - s_t

        c = case.reference["c"]
        assert gap(d["a"]) > 0.0 > gap(c * 0.9999)             # an edge zone, from the wall
        for p, s, state in zip(result.points, result.stresses, result.states):
            r, s_r, s_t, s_z = bh.polar(p, s)
            if state[0] and gap(r) > 0.02 * q and r < c - bh.cell(radii, c):
                assert abs(s_z - s_t) < 1e-3 * q, (r, s_z, s_t)   # on the edge
