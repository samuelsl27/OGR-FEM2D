# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.191 (D4 of spec 031, corrected) — an XFEM joint near a corner of the
mesh is the same joint.

A joint that passes at a hair's breadth from a corner cuts a sliver off its
support. The sources join it to the rest (area <= 1e-4 of the support's),
and the joined sliver is a strut across the joint: case 082 (a column on one
inclined plane of weakness) went on holding above its strength when the
mesher left four of them, which happened on macOS and not on the others.
Here the mesh is the structured one, so the distance from the joint to the
corners is chosen and the same on every system.

Invariants protected:

* **the strength of the column** is Jaeger's (Jaeger, Cook and Zimmerman
  2007, Eq. 3.28; case 082) at any distance from the joint to the corners:
  it holds 0.995 of it and not 1.005. With the rule of the sources it holds
  the second: ``near`` and ``tau`` move the number (rule 7);
* **the critical factor** of that column with its strength reduced is the
  F of that solution with c / F and tan(phi) / F;
* **the patch** at any distance: the uniform stress and the tractions of the
  joint, also in the sliver, to 1e-3 (the joint moves up to 3e-4 of an
  element), where the rule of the sources gives ten times the pressure in
  the sliver, and a million times at 1e-7;
* **two defects found on the way**: a joint along the sides of the mesh
  crossed by another in the middle of one, and a joint that crosses a side
  at a very small angle, are exact;
* a joint taken through a corner keeps its length and its direction.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import replace

import _xfem
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import joint as jt
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb
from ogr_fem2d.mesh import xfem as xf

P = 100.0
#: the rule of the sources (Daux et al. 2000, Eqs. 18-19), as it was
OLD = {"tau": 1e-4, "near": 0.0}


# --------------------------------------------------------------- the column
C, PHI, BETA = 1.0, math.radians(30.0), math.radians(45.0)
WIDTH, HEIGHT, NX, NY = 5.0, 10.0, 5, 10


def _strength(factor: float = 1.0) -> float:
    """sigma_1 at which the plane slips, with no confinement: tau = c +
    sigma_n tan(phi) on it, sigma_n = sigma_1 cos^2(beta) and tau = sigma_1
    sin(beta) cos(beta), beta its inclination."""
    return (C / factor) / (math.cos(BETA) * (math.sin(BETA)
                                             - math.cos(BETA) * math.tan(PHI) / factor))


def _column(distance: float, loads, **rule):
    """The column of case 082 on a mesh of squares of side 1 m cut in two,
    the joint at 45 degrees ``distance`` below the corner (2, 5), and so at
    that distance from the whole row of corners of its diagonal."""
    y0 = 5.0 - distance * math.sqrt(2.0)
    line = [(-0.2, y0 - 2.2), (WIDTH + 0.2, y0 + WIDTH - 1.8)]
    s = _xfem.square([line], 6, NX, NY, WIDTH, HEIGHT, **rule)
    law = jt.JointLaw(1e6, 1e6, jt.MOHR_COULOMB, C, PHI)
    m = _xfem.patch(s, p=1.0, law=law)
    base = m.stages[0]
    rock = em.Material(MohrCoulomb(170270.0, 0.216216, 2.0, math.radians(40.0), 0.0))
    return s, replace(m, materials=(rock,), stages=tuple(
        replace(base, steps=10, tolerance=1e-7, max_iterations=50,
                edge_loads=tuple(replace(q, start=(-load, 0.0), end=(-load, 0.0))
                                 for q in base.edge_loads)) for load in loads))


def _held(m) -> int:
    """How many stages of the column find their equilibrium."""
    n = 0
    try:
        for _ in analysis.stages(m, RUST):
            n += 1
    except solver.INCREMENT_FAILURES:
        pass
    return n


class TestTheColumn:
    LOADS = tuple(f * _strength() for f in (0.9, 0.995, 1.005))

    def test_it_fails_at_the_strength_of_the_plane_at_any_distance(self):
        for distance, through in ((0.1, 0), (1e-3, 0), (1e-4, 6), (1e-6, 6)):
            s, m = _column(distance, self.LOADS)
            assert (s.en.merged, s.en.through) == (0, through), (distance, s.en.merged, s.en.through)
            assert _held(m) == 2, distance

    def test_with_the_slivers_joined_it_goes_on_holding(self):
        """The defect: why the rule of the sources is not the program's."""
        s, m = _column(1e-3, self.LOADS, **OLD)
        assert s.en.merged > 0
        assert _held(m) == 3

    def test_its_critical_factor_is_the_one_of_the_solution(self):
        load = 0.8 * _strength()
        exact = (C + load * math.cos(BETA) ** 2 * math.tan(PHI)) / (load * math.sin(BETA)
                                                                    * math.cos(BETA))
        assert abs(_strength(exact) - load) < 1e-9 * load
        settings = sr.Settings(initial=1.0, step=0.1, tolerance=0.005)
        for distance in (1e-3, 1e-4):
            _s, m = _column(distance, (load,))
            low, high = sr.run(m, settings=settings, variant=RUST).result.interval
            assert low - 0.005 < exact < high + 0.005, (distance, low, high, exact)
        _s, m = _column(1e-3, (load,), **OLD)
        assert sr.run(m, settings=settings, variant=RUST).result.interval[0] > exact + 0.02


# ---------------------------------------------------------------- the patch
def _errors(lines, npe: int, **rule):
    """The largest error of the stresses and of the tractions, over P."""
    s = _xfem.square(lines, npe, **rule)
    m = _xfem.patch(s)
    out = analysis.run(m, RUST)[0]
    rock = max(max(abs(st[0]), abs(st[1] + P), abs(st[3])) for st in out.stresses) / P
    values = out.joint_values[len(m.joints):]
    joint = 0.0
    for sg, vs in zip(m.xfem_segments, values):
        (x0, y0), (x1, y1) = lines[sg.joint]
        L = math.hypot(x1 - x0, y1 - y0)
        c, d = (x1 - x0) / L, (y1 - y0) / L
        joint = max([joint] + [max(abs(v[0] + P * c * c), abs(v[1] + P * d * c)) / P for v in vs])
    return s.en, rock, joint


def _row(distance: float):
    """Below the row of corners y = 0.4 of the square, of elements of 0.2."""
    return [(-0.1, 0.4 - 0.2 * distance), (1.1, 0.4 - 0.2 * distance)]


def _oblique(distance: float):
    """Below the corner (0.4, 0.4)."""
    y = 0.4 - 0.2 * distance * math.hypot(1.0, 0.55)
    return [(-0.1, y - 0.275), (1.1, y + 0.385)]


class TestThePatch:
    def test_the_uniform_stress_at_any_distance(self):
        for npe in (3, 6):
            for make in (_row, _oblique):
                for k in (1.0, 2.0, 3.0, 3.4, 3.6, 4.0, 5.0, 6.0, 7.0, 8.0, 10.0):
                    en, rock, joint = _errors([make(10.0 ** -k)], npe)
                    assert en.merged == 0
                    assert max(rock, joint) < 1e-3, (npe, make.__name__, k, rock, joint)

    def test_with_the_slivers_joined_their_stress_is_not_it(self):
        for npe in (3, 6):
            assert _errors([_row(1e-3)], npe, **OLD)[1] > 10.0
            assert _errors([_row(1e-7)], npe, **OLD)[1] > 1e5

    def test_a_joint_along_the_sides_crossed_in_the_middle_of_one(self):
        """The stretch along a side was given whole to one of the two parts
        that the other joint makes there."""
        along = [(-0.1, 0.4), (1.1, 0.4)]
        for npe in (3, 6):
            for other in ([(-0.1, 0.13), (1.1, 0.87)], [(-0.1, 0.93), (1.1, 0.23)]):
                en, rock, joint = _errors([along, other], npe)
                assert all(abs(r - math.dist(*ln) / 1.2) < 1e-7
                           for r, ln in zip(en.represented, (along, other)))
                assert max(rock, joint) < 1e-7, (npe, other, rock, joint)

    def test_a_joint_that_crosses_a_side_at_a_very_small_angle(self):
        """Its two elements placed the crossing EPS beyond the side, each on
        its own: 1e-6 apart along it, and the parts across were joined."""
        slope = 1.5e-3
        line = [(-0.1, 0.4 - 0.6 * slope), (1.1, 0.4 + 0.6 * slope)]
        for npe in (3, 6):
            en, rock, joint = _errors([line], npe)
            assert en.through == 0
            # exact but for the rounding, larger in the thin parts of T6
            assert max(rock, joint) < (1e-7 if npe == 3 else 1e-4), (npe, rock, joint)


# ------------------------------------------------------------- the geometry
class TestThroughACorner:
    def test_it_keeps_its_length_and_its_direction(self):
        for npe in (3, 6):
            for make in (_row, _oblique):
                line = make(1e-4)
                en = _xfem.square([line], npe).en
                assert en.through >= 1 and en.near == xf.NEAR
                (x0, y0), (x1, y1) = line
                L = math.dist(*line)
                n = (-(y1 - y0) / L, (x1 - x0) / L)
                for sg in en.segments:
                    for x, y in (sg.start, sg.end):
                        assert abs((x - x0) * n[0] + (y - y0) * n[1]) < 1e-12
                assert abs(en.represented[0] - L / 1.2) < 1e-4 * L

    def test_a_joint_on_its_corners_is_not_moved(self):
        en = _xfem.square([[(-0.1, 0.4), (1.1, 0.4)]], 3).en
        assert en.through == 0 and not en.cut

    def test_a_vertex_of_the_joint_near_a_corner_gives_way_to_it(self):
        bend = [(-0.1, 0.35), (0.4 + 2e-5, 0.4 - 3e-5), (1.1, 0.71)]
        en = _xfem.square([bend], 3).en
        assert en.through == 1 and en.merged == 0
        # the corner has a piece on each side, and the stretches run from it
        # with no scrap between it and the vertex as drawn, nor any twice
        corner = next(i for i, q in enumerate(en.nodes) if math.dist(q, (0.4, 0.4)) < 1e-12)
        assert len(en.copies[corner]) == 1
        assert min(sg.length for sg in en.segments) > 1e-3
        (x0, _), (x1, _), (x2, _) = bend            # what is inside 0 <= x <= 1
        inside = (math.dist(*bend[:2]) * x1 / (x1 - x0)
                  + math.dist(*bend[1:]) * (1.0 - x1) / (x2 - x1))
        assert abs(en.represented[0] - inside) < 1e-4

    def test_two_joints_that_cross_near_a_corner_cross_at_it(self):
        a, b = _oblique(1e-4), [(-0.1, 0.65 + 1e-5), (1.1, 0.05 + 1e-5)]
        for npe in (3, 6):
            en, rock, joint = _errors([a, b], npe)
            assert en.through >= 1 and en.merged == 0
            assert max(rock, joint) < 1e-3, (npe, rock, joint)
