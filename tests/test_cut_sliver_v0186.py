# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
A cut next to a vertex, and the seed of a sliver (spec 038, D23; REP-03):

* a boundary drawn across another meets it at the vertex there is, whichever
  boundary the vertex belongs to, and on a horizontal or vertical segment at
  that segment's own height or abscissa;
* two heights of a region a rounding apart are one height: its seed is not
  looked for between them.

The geometry is the one that failed: the wall x = 21.5 across the level
y = -5.6, which left a vertex at y = -5.6000000000000005 and a mesh refused
with "the seed of region 2 ... lies on a segment or on a vertex".

Mutations: the height of the segment not taken; the vertices of the other
boundaries not looked at; the thin bands in their old order. Each one makes a
test fail.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math

from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.mesh import pslg
from ogr_fem2d.model import cuts
from ogr_fem2d.model import model as md

NEXT = math.nextafter(-5.6, -10.0)            # -5.6000000000000005


def _ground(*others) -> md.Model:
    ext = md.Boundary("ext", md.EXTERNAL, ((0.0, -20.0), (43.0, -20.0), (43.0, 0.0), (0.0, 0.0)),
                      True, name="Exterior")
    return md.Model(boundaries=(ext,) + others)


class TestTheCut:
    def test_on_the_level_s_own_height(self):
        """A sloped wall across a level whose height is not a round binary
        number: every vertex put in is at that height exactly."""
        for x0, x1 in ((21.5, 21.5), (21.4, 21.7), (20.1, 23.3), (7.3, 9.1)):
            level = md.Boundary("level", md.STAGE, ((0.0, -5.6), (43.0, -5.6)), False)
            wall = md.Boundary("wall", md.STAGE, ((x0, 0.0), (x1, -13.7)), False)
            m = cuts.cut(_ground(level, wall), "wall").model
            new = [p for b in m.boundaries for p in b.vertices if abs(p[1] + 5.6) < 1e-6]
            assert len(new) >= 4 and {p[1] for p in new} == {-5.6}, (x0, x1, new)

    def test_the_vertex_of_another_boundary(self):
        """Three lines through one point: the one that has the vertex a
        rounding away gives it to the others."""
        third = md.Boundary("third", md.STAGE, ((21.5, NEXT), (30.0, -10.0)), False)
        level = md.Boundary("level", md.STAGE, ((0.0, -5.6), (43.0, -5.6)), False)
        wall = md.Boundary("wall", md.STAGE, ((21.5, 0.0), (21.5, -13.7)), False)
        m = cuts.cut(_ground(level, third, wall), "wall").model
        found = {p for b in m.boundaries for p in b.vertices
                 if abs(p[0] - 21.5) < 1e-6 and abs(p[1] + 5.6) < 1e-6}
        assert len(found) == 1, found


class TestTheSeed:
    RING = ((0.0, NEXT), (21.5, NEXT), (21.5, -5.6), (43.0, -5.6), (43.0, 0.0), (0.0, 0.0))

    def test_not_between_two_roundings(self):
        pts = list(self.RING)
        x, y = pslg.interior_point([tuple(range(len(pts)))], pts)
        assert y == 0.5 * (0.0 - 5.6), (x, y)

    def test_the_seed_of_a_clean_region_is_the_same(self):
        pts = [(0.0, -5.6), (43.0, -5.6), (43.0, -2.0), (43.0, 0.0), (0.0, 0.0)]
        x, y = pslg.interior_point([tuple(range(5))], pts)
        assert (x, y) == (21.5, 0.5 * (-5.6 - 2.0))
        assert g.ARC_TOL < 1e-3
