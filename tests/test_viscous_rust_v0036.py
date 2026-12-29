# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.36 (spec 011, F1; D16, D24; ADR-0001) — the viscous term of the returns
in Rust gives what the reference gives.

The reference (tests/test_viscous_return_v0035.py) is the oracle: its laws
are held there to their sources at a Gauss point. Here the Rust variant is
held to the reference.

Invariants protected:

* **point by point** (`integrate`): over seeded clouds of Mohr-Coulomb (with
  and without the cut-off, in plane strain and in axisymmetry) and of
  Drucker-Prager, with psi = 0 and 10 degrees and eta_bar = 0.05, 0.2 and
  2 G: the same stresses and tangents to 1e-10 of the scale, the same mode,
  and the same points refused (the viscous apex, the trials that would ask
  for more surfaces);
* **the relaxation in Rust** ends where the reference's does;
* **a stage**: the ring of 21 m on its coarse mesh (8 x 24), psi = 0, with
  the viscous term in its table, solved with each variant: the same
  displacements to 1e-10 of the largest and the same iterations;
* **what Rust refuses** with the term: Hoek-Brown, the brittle drop, a
  negative term, by name, as the reference;
* **the refusal names its cause**: a point of a viscous row refused says
  the viscous term, not the apex with psi = 0.

Mutations (F1): Rust's column of the term ignored; eta_bar on one mechanism
of the edge in Rust; the plane tangent without it in Rust; the other edge
not tried in Rust; Drucker-Prager's dgamma without it in Rust.
"""
from __future__ import annotations

import math
import random

import numpy as np

import _hole
from ogr_fem2d.engine import interface
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import drucker_prager as dp
from ogr_fem2d.engine.reference import hoek_brown as hb
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference import solver
from test_numpy_variant_v001 import _geometry

E, NU, C, PHI = 10000.0, 0.2, 3.45, math.radians(30.0)
G = E / (2.0 * (1.0 + NU))
ETAS = (0.05 * G, 0.2 * G, 2.0 * G)
PSIS = (0.0, math.radians(10.0))


def _laws():
    for psi in PSIS:
        for eta in ETAS:
            yield mc.MohrCoulomb(E, NU, C, PHI, psi, viscosity=eta)
            yield mc.MohrCoulomb(E, NU, C, PHI, psi, tension=1.0, viscosity=eta)
            yield dp.DruckerPrager(E, NU, C, PHI, psi, "plane_strain", viscosity=eta)


def _compare(law, starts, strains):
    """Rust against the reference over the points; (refused, compared)."""
    n = len(starts)
    g = _geometry(np.tile(interface.material_row(law), (n, 1)))
    ref = solver.REFERENCE.prepare(g)
    rust = RUST.prepare(g)
    refused = compared = 0
    for i in range(n):
        one = slice(i, i + 1)
        try:
            a = ref.integrate(starts[one], strains[one])
        except solver.StateUpdateError:
            a = None
        try:
            b = rust.integrate(starts[one], strains[one])
        except solver.StateUpdateError as err:
            assert "viscous" in err.reason, err.reason
            b = None
        assert (a is None) == (b is None), (law, starts[i], strains[i], a, b)
        if a is None:
            refused += 1
            continue
        scale = max(1.0, float(np.abs(a.stresses).max()))
        assert np.abs(a.stresses - b.stresses).max() < 1e-10 * scale, (law, i)
        assert np.abs(a.tangents - b.tangents).max() < 1e-10 * E, (law, i)
        assert np.array_equal(a.modes if a.modes is not None else a.plastic,
                              b.modes if a.modes is not None else b.plastic)
        compared += 1
    return refused, compared


class TestPointByPoint:
    def _cloud(self, rng, n, width, low):
        starts = np.array([[rng.uniform(low, 5.0) for _ in range(3)] + [rng.uniform(-8.0, 8.0)]
                           for _ in range(n)])
        strains = np.array([[rng.uniform(-3e-3, 3e-3) for _ in range(width)] for _ in range(n)])
        return starts, strains

    def test_plane_strain(self):
        rng = random.Random(71)
        refused = compared = 0
        for law in _laws():
            low = -30.0 if getattr(law, "tension", None) is not None else -45.0
            r, c = _compare(law, *self._cloud(rng, 300, 3, low))
            refused, compared = refused + r, compared + c
        assert compared > 4000 and refused > 0, (compared, refused)

    def test_axisymmetry(self):
        rng = random.Random(72)
        compared = 0
        for psi in PSIS:
            for eta in ETAS:
                law = mc.MohrCoulomb(E, NU, C, PHI, psi, viscosity=eta)
                compared += _compare(law, *self._cloud(rng, 300, 4, -45.0))[1]
                # with the cut-off too (v0.0.185): at the corner the tangent is that of the set used
                law = mc.MohrCoulomb(E, NU, C, PHI, psi, tension=1.0, viscosity=eta)
                compared += _compare(law, *self._cloud(rng, 300, 4, -30.0))[1]
        assert compared > 2000

    def test_the_relaxation(self):
        for law in _laws():
            if isinstance(law, dp.DruckerPrager):
                continue
            g = _geometry(np.tile(interface.material_row(law), (1, 1)))
            ref, rust = solver.REFERENCE.prepare(g), RUST.prepare(g)
            a = b = np.array([[-10.0, -20.0, -15.0, 0.0]])
            inc, held = np.array([[1e-3, -1e-3, 0.0]]), np.zeros((1, 3))
            a, b = ref.integrate(a, inc).stresses, rust.integrate(b, inc).stresses
            for _ in range(40):
                a, b = ref.integrate(a, held).stresses, rust.integrate(b, held).stresses
            assert np.abs(a - b).max() < 1e-10 * 30.0


RING = (21.0, 24, 8, 1.2 ** 0.5)


class TestAStage:
    def test_the_ring_with_the_term_in_both_variants(self):
        law = mc.MohrCoulomb(_hole.closed.E, _hole.closed.NU, _hole.closed.COH, _hole.closed.PHI,
                             0.0, viscosity=0.2 * _hole.closed.E / (2.0 * (1.0 + _hole.closed.NU)))
        mesh, model = _hole.model(*RING, law)
        out = []
        for variant in (solver.REFERENCE, RUST):
            out.append(solver.solve_stage(model, [_hole.FIELD] * (3 * len(mesh.elements)),
                                          [0.0] * (2 * len(mesh.nodes)), 5, 1e-9, 25, 0, variant))
        u_ref, u_rust = np.array(out[0].displacement), np.array(out[1].displacement)
        assert np.abs(u_ref - u_rust).max() < 1e-10 * np.abs(u_ref).max()
        assert [inc.iterations for inc in out[0].increments] == \
            [inc.iterations for inc in out[1].increments]
        assert any(out[0].plastic)


class TestWhatRustRefuses:
    def _refused(self, row, words):
        try:
            RUST.prepare(_geometry(np.array([row])))
        except ValueError as err:
            assert words in str(err), str(err)
        else:
            raise AssertionError(f"Rust took it: {words}")

    def test_hoek_brown(self):
        row = list(interface.material_row(hb.HoekBrown(E, NU, 50.0, 2.0, 0.004, 0.5, 0.0)))
        row[-1] = 10.0
        self._refused(row, "Hoek-Brown")

    def test_the_brittle_drop(self):
        row = list(interface.material_row(mc.MohrCoulomb(
            E, NU, C, PHI, 0.0, residual_cohesion=1.0, residual_phi=math.radians(25.0))))
        row[-1] = 10.0
        self._refused(row, "brittle")

    def test_a_negative_term(self):
        row = list(interface.material_row(mc.MohrCoulomb(E, NU, C, PHI, 0.0)))
        row[-1] = -1.0
        self._refused(row, "negative")
