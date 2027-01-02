# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.209 (spec 041, D2) — the ponded water on a side that its level cuts.

Invariants protected (all against hydrostatics, in closed form):

* **a straight side cut by the level**: the thrust is 1/2 gamma_w d^2 per
  unit of height, and its moment that of d/3 over the level's foot, with
  two and with three nodes; the nodes' old pressures (0 at the dry end)
  give another number (rule 7);
* **a curved side**: the horizontal thrust depends on the heights alone,
  and the vertical one is the weight of the water over the curve;
* **a level that bends over a side**: the area under the two planes;
* **in axisymmetry**: 2 pi int p r dr over the wet part;
* **a side without water, or all of it under one plane**, keeps the bits it
  had; **a side all dry** adds nothing;
* **a cut element** (XFEM): its parts share the same thrust;
* **through the model**: on a slope that the level cuts, the forces of the
  ponded water add to 1/2 gamma_w d^2 and to the weight of the water over
  the slope whatever the mesh, and the sides all under it go as before.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

import _xfem
import test_ssr_complements_model_v0079 as tm
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.reference import loads
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import model as md
from ogr_fem2d.model import translate

GW = 9.81
DRY = ((0.0, 0.0), (0.0, 0.0), True)


def _flat(level):
    return (GW, ((-100.0, level), (100.0, level)))


def _sum(forces, xy=None):
    fx, fy = sum(f[0] for f in forces), sum(f[1] for f in forces)
    if xy is None:
        return fx, fy
    return fx, fy, sum(x * f[1] - y * f[0] for (x, y), f in zip(xy, forces))


class TestAStraightSide:
    def test_a_vertical_side_cut_by_the_level(self):
        d = 1.3
        for xy in ([(0.0, 0.0), (0.0, 4.0)], [(0.0, 0.0), (0.0, 2.0), (0.0, 4.0)]):
            fx, fy, mz = _sum(loads.edge_forces(xy, *DRY, water=_flat(d)), xy)
            # the side goes up: its outward normal is +x, the water pushes to -x
            assert abs(fx + 0.5 * GW * d * d) < 1e-12 and abs(fy) < 1e-12
            assert abs(mz - 0.5 * GW * d * d * d / 3.0) < 1e-12
            # the pressures of its ends, 0 at the dry one (before the v0.0.209)
            old = _sum(loads.edge_forces(xy, (-GW * d, 0.0), (0.0, 0.0), True))[0]
            assert abs(old + 0.5 * GW * d * 4.0) < 1e-12 and abs(old - fx) > 1.0

    def test_an_inclined_side(self):
        xy = [(0.0, 0.0), (3.0, 1.0), (6.0, 2.0)]
        d = 0.7
        fx, fy, mz = _sum(loads.edge_forces(xy, *DRY, water=_flat(d)), xy)
        assert abs(fx + 0.5 * GW * d * d) < 1e-12               # the normal (dy, -dx)
        assert abs(fy - 0.5 * GW * d * d * 3.0) < 1e-12         # its run, 3 per unit of rise
        x, y = 3.0 * d / 3.0, d / 3.0                           # the point, at a third
        assert abs(mz - (x * fy - y * fx)) < 1e-12

    def test_all_under_one_plane_and_all_dry(self):
        xy = [(0.0, 0.0), (1.0, 0.4), (2.0, 0.8)]
        wet = loads.edge_forces(xy, *DRY, water=_flat(3.0))
        ends = loads.edge_forces(xy, (-GW * 3.0, 0.0), (-GW * 2.2, 0.0), True)
        assert np.allclose(wet, ends, rtol=0, atol=1e-12)
        assert not np.any(loads.edge_forces(xy, *DRY, water=_flat(-1.0)))
        plain = loads.edge_forces(xy, (-5.0, 1.0), (-2.0, 0.5), True)
        assert np.allclose(loads.edge_forces(xy, (-5.0, 1.0), (-2.0, 0.5), True,
                                             water=_flat(-1.0)), plain, rtol=0, atol=0)

    def test_it_adds_to_a_traction(self):
        xy = [(0.0, 0.0), (0.0, 2.0), (0.0, 4.0)]
        a = np.array(loads.edge_forces(xy, (-7.0, 2.0), (-3.0, 1.0), True))
        b = np.array(loads.edge_forces(xy, *DRY, water=_flat(1.3)))
        both = loads.edge_forces(xy, (-7.0, 2.0), (-3.0, 1.0), True, water=_flat(1.3))
        assert np.allclose(both, a + b, rtol=0, atol=1e-12)


class TestACurvedSide:
    XY = [(0.0, 0.0), (1.4, 0.5), (2.0, 2.0)]                  # x = 3.6 s - 1.6 s^2, y = 2 s^2

    def test_the_thrust_and_the_weight_of_the_water(self):
        level = 1.1
        fx, fy = _sum(loads.edge_forces(self.XY, *DRY, water=_flat(level)))
        assert abs(fx + 0.5 * GW * level ** 2) < 1e-12
        s = math.sqrt(level / 2.0)                              # y = 2 s^2
        area = level * (3.6 * s - 1.6 * s * s) - (2.4 * s ** 3 - 1.6 * s ** 4)
        assert abs(fy - GW * area) < 1e-12

    def test_a_level_that_cuts_it_twice(self):
        xy = [(0.0, 0.0), (1.0, 1.0), (2.0, 0.0)]               # an arch: y = x (2 - x)
        level = 0.5
        fx, fy = _sum(loads.edge_forces(xy, *DRY, water=_flat(level)))
        a = 1.0 - math.sqrt(0.5)                                # wet on [0, a] and [2 - a, 2]
        area = 2.0 * (level * a - a * a + a ** 3 / 3.0)
        assert abs(fx) < 1e-12 and abs(fy - GW * area) < 1e-12


class TestALevelThatBends:
    def test_two_planes_over_a_side(self):
        xy = [(0.0, 0.0), (2.0, 0.0), (4.0, 0.0)]
        water = (GW, ((0.0, 3.0), (1.0, 2.0), (4.0, -1.0)))     # dry from x = 3
        fx, fy = _sum(loads.edge_forces(xy, *DRY, water=water))
        assert abs(fx) < 1e-12 and abs(fy - GW * 4.5) < 1e-12
        water = (GW, ((0.0, 3.0), (1.0, 1.0), (4.0, 1.0)))
        assert abs(_sum(loads.edge_forces(xy, *DRY, water=water))[1] - GW * 5.0) < 1e-12


class TestInAxisymmetry:
    def test_a_cone(self):
        # y = r on [1, 3], the level at 2: 2 pi int_1^2 (2 - r) r dr, the whole ring
        xy = [(1.0, 1.0), (2.0, 2.0), (3.0, 3.0)]
        fr, fz = _sum(loads.edge_forces(xy, *DRY, axisymmetric=True, water=_flat(2.0)))
        want = 2.0 * math.pi * GW * 2.0 / 3.0
        # the side goes up and out: its outward normal is (1, -1)
        assert abs(fz - want) < 1e-10 and abs(fr + want) < 1e-10


class TestACutElement:
    def test_its_parts_share_the_thrust(self):
        for npe in (3, 6):
            s = _xfem.square([[(-0.1, 0.43), (1.1, 0.61)]], npe)
            m = _xfem.patch(s)
            level = 0.77
            edges = tuple(em.EdgeLoad(e, k, (0.0, 0.0), (0.0, 0.0), True, _flat(level))
                          for e, k, *_r in _xfem.sides_on(s, lambda q: abs(q[0] - 1.0) < 1e-12))
            m = replace(m, stages=(replace(m.stages[0], edge_loads=edges),))
            assert m.cut_elements
            f = np.asarray(analysis.stage_load(m, 0))
            assert abs(f[0::2].sum() + 0.5 * GW * level ** 2) < 1e-12, npe
            assert abs(f[1::2].sum()) < 1e-12


class TestThroughTheModel:
    """The slope of the case 056: its face from (30, 25) to (50, 35), its toe
    at y = 25; the level at 28.7 cuts the face at x = 37.4."""

    def _wet(self, h, level=28.7):
        m = replace(tm._slope(h=h), mesh=None)
        m = ed.set_water_surface(m, "w1", md.WATER_TABLE, [(10.0, level), (80.0, level)])
        m = ed.set_hydraulic(m, "soil", "w1", pore_pressure=md.WATER_TABLE)
        return translate.to_engine(translate.mesh(m))

    def test_the_resultants_do_not_depend_on_the_mesh(self):
        for h in (5.0, 2.5):
            e = self._wet(h)
            f = np.zeros(2)
            cut = 0
            for q in e.stages[0].edge_loads:
                xy = [e.nodes[e.elements[q.element][a]]
                      for a in loads.side_nodes(len(e.elements[q.element]), q.side)]
                f += np.sum(loads.edge_forces(xy, q.start, q.end, q.normal, False, q.water), 0)
                cut += q.water is not None
            gw, d = 9.81, 3.7
            assert cut == 1, (h, cut)
            assert abs(f[0] - 0.5 * gw * d * d) < 1e-9, h           # pushes the face to +x
            assert abs(f[1] + gw * (10.0 * d + 0.5 * d * 7.4)) < 1e-9, h

    def test_a_level_over_everything_goes_as_before(self):
        e = self._wet(5.0, 36.0)
        assert all(q.water is None for q in e.stages[0].edge_loads)
