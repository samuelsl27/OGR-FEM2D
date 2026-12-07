# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Non-associated flow and the loss of ellipticity: why RF-8 of spec 007 is a
finding and not a defect (spec 007, T9; changelog v0.0.16, "RF-8 — Por qué
no converge con psi = 0").

With psi < phi and no hardening, the rate equations of a plastic point stop
being elliptic: there are directions n in the plane with det Q(n) <= 0, Q(n)
= N^T D_ep N the acoustic tensor (Sabet, S. A. and de Borst, R. (2019). *Int.
J. Numer. Anal. Methods Geomech.* 43, 2170-2183, Eq. 10), and a shear band,
a stationary discontinuity, can form along them. The boundary value problem
is then ill-posed, and the finite element solution depends on the mesh and
may not converge; with psi = phi it does not happen.

What the consistent tangent of the engine is checked against (Vermeer, P. A.
and de Borst, R. (1984). "Non-associated plasticity for soils, concrete and
rock", *HERON* 29(3), section 8.2, pp. 50-51; theta is the angle of the band
with the minor compressive stress, that is, of its normal with the major
compressive one):

* Eq. (8.9), h = 0: the two possible bands are at theta = 45 + psi/2 and at
  theta = 45 + phi/2. det Q is zero at both, negative between them and
  positive outside; with psi = phi the two are one and det Q is never
  negative.
* Eq. (8.7), the critical hardening modulus (Mandel 1964; the same as
  de Borst, R. (1988). *Int. J. Numer. Anal. Methods Geomech.* 12, 99-116,
  Eq. 6, h / mu = (sin phi - sin psi)^2 / (8 (1 - nu))):
      h_c = E (sin phi - sin psi)^2 / (16 (1 - nu^2)).
  A band is possible for h <= h_c and not for h > h_c.
* p. 50, at h = h_c the only band is at cos(2 theta) = -(sin phi + sin psi) / 2
  (Eq. 8.8 is its approximation, 45 + (phi + psi) / 4).

The engine has no hardening. Its tangent is D - (D N)(n D) / a, a rank-one
change of the elastic D with a = n : D : N (mohr_coulomb.py, Eq. 8.72 of its
source); with a hardening modulus the denominator is a + h', and so the
tangent of the family is D - (D - D_ep) a / (a + h'). The h of Vermeer and de
Borst is that of their Eq. (8.1), eps_dot = (D^-1 + (1/h) dg/dsigma
df/dsigma^T) sigma_dot, with f and g written on the radius of Mohr's circle
(their Eq. 6.11), half of the Phi and of the potential of mohr_coulomb.py:
the two gradients are half of n and N, and h' = 4 h.

And the finding itself (RF-8): with the default settings of the engine, the
21 m ring on 16 x 48 and case 002 on 16 x 64, both with psi = 0, stop before
the end of the excavation, where psi = phi converges. If a later remedy makes
them converge, this is the test to change, on purpose.

**Changed on purpose in v0.0.37 (spec 011, G4; RF-10, D20, D23).** The
finding stays, now said as what it is, the NORMAL path: solve_stage without
``regularized`` still stops on both. And the remedy: with the regularized
path of the engine's stage (on by default since G3: the viscous term and
the relaxation with the load held, solver.py), both converge within the 2 %
of their case, measured as the case measures it, the largest error of u_r
on the nodes of the hole wall: case 002 against its solution with the edge
zone (spec 001, D8), the ring against that of the finite ring. Mutations
(G4): see tests/test_regularized_cases_v0037.py.
"""
from __future__ import annotations

import math

import numpy as np

import _hole
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.elastic import plane_strain_matrix

closed = _hole.closed

#: (E, nu, c, phi in degrees): the material of the cases, and another one
MATERIALS = ((closed.E, closed.NU, closed.COH, math.degrees(closed.PHI)), (500.0, 0.35, 0.0, 40.0))
DILATANCIES = (20.0, 10.0, 0.0)          # below both friction angles


def _acoustic_det(d: np.ndarray, theta_deg: float) -> float:
    """det of Q(n) = N^T D N for the unit n at ``theta_deg`` from x."""
    t = math.radians(theta_deg)
    nx, ny = math.cos(t), math.sin(t)
    n = np.array([[nx, 0.0], [0.0, ny], [ny, nx]])
    return float(np.linalg.det(n.T @ d @ n))


class _Point:
    """A point on the main plane of the surface, the most compressive stress
    along x, loading: the elastic D, the engine's tangent D_ep and the
    family with a hardening modulus h (in the sense of Vermeer and de Borst)."""

    def __init__(self, young, poisson, cohesion, phi_deg, psi_deg):
        phi = math.radians(phi_deg)
        self.material = mc.MohrCoulomb(young, poisson, cohesion, phi, math.radians(psi_deg))
        s1 = -2.0
        s3 = (s1 * (1.0 + math.sin(phi)) - 2.0 * cohesion * math.cos(phi)) / (1.0 - math.sin(phi))
        update = mc.update(self.material, (s3, s1, 0.5 * (s1 + s3), 0.0), (-1e-9, 1e-9, 2e-10),
                           tangent=True)
        assert update.region == "plane"
        self.elastic = np.array(plane_strain_matrix(young, poisson))
        self.tangent = np.array(update.tangent)
        g = self.material.shear_modulus
        lame = young * poisson / ((1.0 + poisson) * (1.0 - 2.0 * poisson))
        #: det Q of the elastic solid, the same in every direction: the scale
        self.scale = g * (lame + 2.0 * g)
        d1 = mc._stress_change(self.material, mc._flows(self.material)["N1"])
        self.a = (d1[0] - d1[2]) + (d1[0] + d1[2]) * math.sin(phi)      # n : D : N
        self.h_c = (young * (math.sin(phi) - math.sin(self.material.psi)) ** 2
                    / (16.0 * (1.0 - poisson ** 2)))

    def det(self, theta_deg: float, h: float = 0.0) -> float:
        """det Q / elastic at ``theta_deg`` with the hardening modulus ``h``."""
        d = self.elastic - (self.elastic - self.tangent) * self.a / (self.a + 4.0 * h)
        return _acoustic_det(d, theta_deg) / self.scale

    def lowest(self, h: float = 0.0) -> tuple[float, float]:
        """(the smallest det Q / elastic over the half plane, its angle)."""
        angles = np.linspace(0.0, 90.0, 9001)
        values = [self.det(float(t), h) for t in angles]
        k = int(np.argmin(values))
        return values[k], float(angles[k])


class TestEllipticity:
    """The engine's tangent against Vermeer and de Borst (1984), section 8.2."""

    def test_associated_flow_is_never_hyperbolic(self):
        for young, poisson, cohesion, phi in MATERIALS:
            point = _Point(young, poisson, cohesion, phi, phi)
            low, where = point.lowest()
            assert -1e-10 < low < 1e-7, (phi, low)          # zero, never below
            assert abs(where - (45.0 + phi / 2.0)) < 0.05, (phi, where)     # Coulomb's

    def test_the_two_bands_without_hardening(self):
        # Eq. (8.9): det Q = 0 at 45 + psi/2 and at 45 + phi/2, negative
        # between them, positive outside
        for young, poisson, cohesion, phi in MATERIALS:
            for psi in DILATANCIES:
                point = _Point(young, poisson, cohesion, phi, psi)
                first, second = 45.0 + psi / 2.0, 45.0 + phi / 2.0
                assert abs(point.det(first)) < 1e-6, (phi, psi, point.det(first))
                assert abs(point.det(second)) < 1e-6, (phi, psi, point.det(second))
                for inside in np.linspace(first + 0.5, second - 0.5, 7):
                    assert point.det(float(inside)) < -1e-5, (phi, psi, inside)
                for outside in (0.0, 20.0, first - 0.5, second + 0.5, 75.0, 90.0):
                    assert point.det(outside) > 1e-5, (phi, psi, outside)

    def test_the_critical_hardening_modulus(self):
        # Eq. (8.7): just below h_c there is a direction with det Q < 0, just
        # above it there is none; and without hardening the engine is below
        # it whenever psi < phi
        for young, poisson, cohesion, phi in MATERIALS:
            for psi in DILATANCIES:
                point = _Point(young, poisson, cohesion, phi, psi)
                assert point.h_c > 0.0
                assert point.lowest(0.999 * point.h_c)[0] < 0.0, (phi, psi)
                assert point.lowest(1.001 * point.h_c)[0] > 0.0, (phi, psi)
                assert point.lowest(0.0)[0] < -1e-4, (phi, psi)

    def test_the_band_at_the_critical_modulus(self):
        # p. 50: at h = h_c the band is at cos(2 theta) = -(sin phi + sin psi) / 2
        for young, poisson, cohesion, phi in MATERIALS:
            for psi in DILATANCIES:
                point = _Point(young, poisson, cohesion, phi, psi)
                expected = math.degrees(0.5 * math.acos(
                    -0.5 * (math.sin(math.radians(phi)) + math.sin(math.radians(psi)))))
                where = point.lowest(point.h_c)[1]
                assert abs(where - expected) < 0.05, (phi, psi, where, expected)

    def test_the_case_material(self):
        # the number of the changelog: phi = 30, psi = 0, nu = 0.2 give
        # h_c / mu = 0.25 / 6.4
        point = _Point(closed.E, closed.NU, closed.COH, 30.0, 0.0)
        assert abs(point.h_c / point.material.shear_modulus - 0.25 / 6.4) < 1e-12


RING = (21.0, 48, 16, 1.2 ** 0.25)
CASE_002 = (100.0, 64, 16, 1.69 ** (1 / 8))
DEFAULT = em.Stage(active=())


def _excavate(problem, psi):
    """The excavation with the default settings of the engine, Rust."""
    material = mc.MohrCoulomb(closed.E, closed.NU, closed.COH, closed.PHI, psi)
    mesh, model = _hole.model(*problem, material)
    return solver.solve_stage(model, [_hole.FIELD] * (3 * len(mesh.elements)),
                              [0.0] * (2 * len(mesh.nodes)), DEFAULT.steps, DEFAULT.tolerance,
                              DEFAULT.max_iterations, DEFAULT.max_cuts, RUST,
                              line_search=DEFAULT.line_search)


def _where_it_stops(problem):
    try:
        _excavate(problem, 0.0)
    except solver.INCREMENT_FAILURES as err:
        return err.reached
    raise AssertionError("it converges with psi = 0 and the defaults: RF-8 changed")


class TestTheFindingOfRF8:
    """With the engine's defaults and WITHOUT the regularized path, psi = 0
    stops on the dense meshes and psi = phi does not (spec 007, RF-8,
    accepted as a finding; the normal path since spec 011)."""

    def test_the_ring_stops_with_no_dilatancy(self):
        assert 0.90 < _where_it_stops(RING) < 1.0

    def test_case_002_stops_with_no_dilatancy(self):
        assert 0.80 < _where_it_stops(CASE_002) < 1.0

    def test_the_ring_converges_with_associated_flow(self):
        assert _excavate(RING, closed.PHI).cuts == 0


def _worst_wall_error(problem, mesh, u):
    wall = [n for n, (x, y) in enumerate(mesh.nodes) if abs(math.hypot(x, y) - _hole.A) < 1e-9]
    w = np.array([-(u[2 * n] * x + u[2 * n + 1] * y) / math.hypot(x, y)
                  for n in wall for x, y in [mesh.nodes[n]]])
    exact = (closed.salencon_edge_finite(problem[0], 0.0) if problem[0] < 50.0
             else closed.salencon_edge_infinite(0.0))["u_a"]
    return float(np.abs(w / exact - 1.0).max())


class TestRF8WithTheRegularizedPath:
    """Spec 011, RF-10: both meshes of the finding converge by the
    regularized path of the engine's stage, within the 2 % of their case."""

    def _by_the_path(self, problem):
        material = mc.MohrCoulomb(closed.E, closed.NU, closed.COH, closed.PHI, 0.0)
        mesh, model = _hole.model(*problem, material)
        r = solver.solve_stage(model, [_hole.FIELD] * (3 * len(mesh.elements)),
                               [0.0] * (2 * len(mesh.nodes)), DEFAULT.steps, DEFAULT.tolerance,
                               DEFAULT.max_iterations, DEFAULT.max_cuts, RUST,
                               line_search=DEFAULT.line_search, regularized=DEFAULT.regularized)
        assert r.regularized is not None and r.regularized.normal_reached < 1.0
        assert r.regularized.closing_residual <= DEFAULT.tolerance
        return _worst_wall_error(problem, mesh, r.displacement)

    def test_the_ring(self):
        assert self._by_the_path(RING) < 0.02

    def test_case_002(self):
        assert self._by_the_path(CASE_002) < 0.02
