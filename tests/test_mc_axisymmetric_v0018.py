# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.18 (spec 008, T4; RF-10, D12; rule 8) — Mohr-Coulomb in axisymmetry,
at a Gauss point and in a model.

The source: de Souza Neto et al. (2008), subroutine SUMC (p. 311, lines
57-65): in axisymmetry the hoop trial strain enters the trial pressure and
the hoop stress is the third principal one; the return is that of plane
strain. The tangent is 4 x 4 (the hoop strain is a variable).

Invariants protected:

* **on the surface**: after any increment that yields, the principal
  stresses (the in-plane pair and the hoop one) satisfy the main plane of
  dSN (p. 297), Phi = s1 - s3 + (s1 + s3) sin(phi) - 2 c cos(phi) = 0, and,
  on an edge, the second plane too;
* **the triaxial paths** (regions of the return reached by symmetry): with
  eps_r = eps_theta (a triaxial test about z), compression along z
  (sigma_r = sigma_theta the larger) returns to an edge and keeps
  sigma_r = sigma_theta; extension along z returns to the other edge; the
  four regions and the apex are reached by random states;
* **plane strain is axisymmetry with no hoop strain**: with d_eps_theta = 0
  the stress is that of the plane strain update and the 3 x 3 tangent is
  the 4 x 4 without the hoop row and column (to rounding);
* **the tangent** is the numerical derivative of the update, 4 x 4, in the
  plane and on the edges; at the apex, where the derivative is nought, it is
  the stiffness of spec 038 (test_mohr_coulomb_tangent_v001);
* **Rust gives what the reference gives** (1e-12 at a point; 1e-10 in the
  spherical cavity of case 003 made of Mohr-Coulomb and excavated), and the
  engine accepts Mohr-Coulomb with T6 in axisymmetry (T3 still refused).

Mutations (T4): the hoop strain left out of the trial; the hoop row of the
tangent dropped; the cross terms c(h, z) dropped; the rotation applied to
the hoop direction; Rust's axisymmetric tangent without the hoop column.
"""
from __future__ import annotations

import math
import random
from dataclasses import replace

import numpy as np

import _sphere
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import interface
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference import solver

LAW = mc.MohrCoulomb(1000.0, 0.25, 1.0, math.radians(30.0), math.radians(10.0))


def _principal(stress):
    """The in-plane pair and the hoop stress, sorted descending."""
    hi, lo, _ = mc.principal_in_plane(stress[0], stress[1], stress[3])
    return sorted((hi, lo, stress[2]), reverse=True)


def _phi(law, a, b):
    return a - b + (a + b) * math.sin(law.phi) - 2.0 * law.cohesion * math.cos(law.phi)


def _random_cases(seed, n):
    rng = random.Random(seed)
    for _ in range(n):
        s0 = tuple(rng.uniform(-3.0, 0.5) for _ in range(3)) + (rng.uniform(-1.0, 1.0),)
        eps = tuple(rng.uniform(-4e-3, 4e-3) for _ in range(4))
        yield s0, eps


class TestAtAPoint:
    def test_on_the_surface(self):
        regions = set()
        for s0, eps in _random_cases(1, 600):
            try:
                u = mc.update(LAW, s0, eps)
            except mc.ReturnMappingError:
                continue
            regions.add(u.region)
            s1, s2, s3 = _principal(u.stress)
            scale = max(1.0, abs(s1), abs(s3))
            if u.region == "elastic":
                assert _phi(LAW, s1, s3) <= 1e-10 * scale
                continue
            assert abs(_phi(LAW, s1, s3)) < 1e-10 * scale, u.region
            if u.region == "right edge":
                assert abs(_phi(LAW, s1, s2)) < 1e-10 * scale
            if u.region == "left edge":
                assert abs(_phi(LAW, s2, s3)) < 1e-10 * scale
        assert regions == {"elastic", "plane", "right edge", "left edge", "apex"}

    def test_the_triaxial_paths(self):
        p = (-2.0, -2.0, -2.0, 0.0)
        compression = mc.update(LAW, p, (2e-3, -6e-3, 2e-3, 0.0))
        assert compression.region != "elastic"
        assert math.isclose(compression.stress[0], compression.stress[2], rel_tol=1e-12)
        extension = mc.update(LAW, p, (-2e-3, 6e-3, -2e-3, 0.0))
        assert extension.region not in ("elastic", compression.region)
        assert math.isclose(extension.stress[0], extension.stress[2], rel_tol=1e-12)
        # compression along z: z is the least (most compressed), r = theta the two larger
        assert compression.stress[1] < compression.stress[0]
        assert extension.stress[1] > extension.stress[0]

    def test_plane_strain_is_no_hoop_strain(self):
        for s0, eps in _random_cases(2, 300):
            plane_eps = (eps[0], eps[1], eps[3])
            try:
                plane = mc.update(LAW, s0, plane_eps, tangent=True)
                axi = mc.update(LAW, s0, (eps[0], eps[1], 0.0, eps[3]), tangent=True)
            except mc.ReturnMappingError:
                continue
            assert plane.region == axi.region
            assert np.allclose(plane.stress, axi.stress, rtol=1e-12, atol=1e-12)
            keep = [0, 1, 3]
            reduced = np.array(axi.tangent)[np.ix_(keep, keep)]
            assert np.allclose(plane.tangent, reduced, rtol=1e-10, atol=1e-7 * LAW.young)

    def test_the_tangent_is_the_derivative(self):
        seen = set()
        for s0, eps in _random_cases(3, 400):
            try:
                u = mc.update(LAW, s0, eps, tangent=True)
            except mc.ReturnMappingError:
                continue
            if u.region in seen:
                continue
            numeric = np.zeros((4, 4))
            h = 1e-8
            try:
                for j in range(4):
                    up = list(eps); up[j] += h
                    dn = list(eps); dn[j] -= h
                    a, b = mc.update(LAW, s0, tuple(up)), mc.update(LAW, s0, tuple(dn))
                    if a.region != u.region or b.region != u.region:
                        raise mc.ReturnMappingError("at a border")
                    numeric[:, j] = (np.array(a.stress) - np.array(b.stress)) / (2 * h)
            except mc.ReturnMappingError:
                continue
            if u.region == "apex":
                assert np.abs(numeric).max() <= 1e-5 * LAW.young
                seen.add(u.region)
                continue
            assert np.allclose(u.tangent, numeric, rtol=1e-5, atol=1e-5 * LAW.young), u.region
            seen.add(u.region)
        assert seen == {"elastic", "plane", "right edge", "left edge", "apex"}

    def test_rust_at_a_point(self):
        cases = [(s0, eps) for s0, eps in _random_cases(4, 2000)]
        ok, ref = [], []
        for s0, eps in cases:
            try:
                ref.append(LAW.integrate(s0, (), eps))
                ok.append((s0, eps))
            except mc.ReturnMappingError:
                pass
        n = len(ok)
        g = interface.Geometry(0, np.zeros((n, 6), np.int64), np.zeros((n, 6)), np.zeros((n, 6)),
                               np.zeros(n), np.arange(n), np.zeros(n, np.int64), np.zeros((n, 2)),
                               np.tile(interface.material_row(LAW), (n, 1)))
        got = RUST.prepare(g).integrate(np.array([s for s, _ in ok]), np.array([e for _, e in ok]))
        assert np.allclose(got.stresses, [r.stress for r in ref], rtol=1e-12, atol=1e-12)
        assert np.allclose(got.tangents, [r.tangent for r in ref], rtol=1e-10, atol=1e-9 * LAW.young)
        assert list(got.modes) == [r.mode for r in ref]
        assert {r.region for r in ref} == {"elastic", "plane", "right edge", "left edge", "apex"}


class TestInAModel:
    def test_the_spherical_cavity_in_both_variants(self):
        mesh, base = _sphere.model(10.0, 6, 4, 1.3, steps=10, max_iterations=25)
        law = mc.MohrCoulomb(_sphere.E, _sphere.NU, _sphere.P0 / 4.0, math.radians(30.0),
                             math.radians(30.0))
        model = replace(base, materials=(em.Material(law),))
        assert em.problems(model) == []
        ref = analysis.run(model)[0]
        rust = analysis.run(model, RUST)[0]
        assert any(ref.plastic) and not all(ref.plastic)
        assert np.allclose(rust.displacement, ref.displacement, rtol=1e-10, atol=1e-14)
        assert np.allclose(rust.stresses, ref.stresses, rtol=1e-10, atol=1e-10 * _sphere.P0)
        assert rust.modes == ref.modes

    def test_t3_is_still_refused(self):
        _mesh, base = _sphere.model(10.0, 2, 2, 1.3, nodes_per_element=3)
        law = mc.MohrCoulomb(_sphere.E, _sphere.NU, 1.0, 0.5, 0.5)
        found = {p.rule for p in em.problems(replace(base, materials=(em.Material(law),)))}
        assert "plasticity_not_validated" in found
