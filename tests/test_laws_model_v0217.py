# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.217 (spec 042, part E; D29-D32; RF-9 to RF-11) — the same laws in the
model, its file, its fingerprint, the operations and the window; and the
variations of c and E with the distance to the ground and by a table.

Invariants protected:

* a table of two rows is the line that joins them: the same value at every
  integration point as a variation from a datum with that rate; and the core's
  interpolation by elevation gives the same number at any elevation;
* on level ground the distance to the surface is the depth below it (the
  identity the core states between its two laws); under a slope, the depth by
  the cosine of its angle;
* the values reach the engine: with no table the material's own, with it, not;
* the format 37 keeps each new value, a file of the version 36 opens without
  them, and the fingerprint of a model without them does not change;
* each new value moves the result (rule 7) or is refused where it does
  nothing;
* the operations and the window write what the model reads.

Author: Samuel Sáez López
"""
from __future__ import annotations

import json
import math
import os
from dataclasses import replace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np

import _format
import test_ssr_complements_model_v0079 as tm
from ogr_core.interpolation import ScatteredField
from ogr_fem2d.engine.initial_stress import integration_point_coordinates
from ogr_fem2d.engine.reference import duncan_chang as dc
from ogr_fem2d.engine.reference.hoek_brown_tension import HoekBrownTension
from ogr_fem2d.model import fingerprint, ogr_file, statistics, translate, variations
from ogr_fem2d.model import model as md

ROCK = dict(law=md.HOEK_BROWN, sigma_ci=5000.0, mb=2.0, s=0.004, a=0.5, cohesion=None, phi=None, psi=0.0)
HYPER = dict(law=md.DUNCAN_CHANG, psi=0.0, E=None, nu=0.3, cohesion=0.0, phi=45.0, dc_k=500.0, dc_kur=800.0,
             dc_n=0.5, dc_rf=0.8, dc_ef=100.0)
CLAY = dict(law=md.CAM_CLAY, E=None, nu=None, cohesion=None, phi=None, psi=0.0, cc_m=1.2, cc_lambda=0.066,
            cc_kappa=0.0077, cc_n=1.788, cc_shear=md.CC_RATIO, cc_g_ratio=100.0, cc_ocr=1.0)


def _with(m, **changes):
    first = m.materials[0]
    return replace(m, materials=(replace(first, **changes),) + m.materials[1:])


def _rules(m):
    return [str(p) for p in md.problems(m)]


def _values(m, parameter="cohesion"):
    """The value of the first material at the points, and where they are."""
    t = translate.to_engine(m)
    xy = integration_point_coordinates(t)
    (row,) = [v for name, v in t.materials[0].point_values
              if name == variations.ENGINE_NAME[parameter]]
    return [(p, v) for p, v in zip(xy, row) if v is not None]


class TestTheVariations:
    def test_a_table_of_two_rows_is_the_line(self):
        m = tm._slope()
        ys = [v[1] for v in m.boundaries[0].vertices]
        low, high = min(ys), max(ys)
        line = _with(m, cohesion=10.0, variations=(
            md.Variation("cohesion", md.DATUM, high, 2.0),))
        table = _with(m, cohesion=999.0, variations=(md.Variation(
            "cohesion", md.TABLE, table=((low, 10.0 + 2.0 * (high - low)), (high, 10.0))),))
        a, b = _values(line), _values(table)
        assert len(a) == len(b) > 20
        assert max(abs(x[1] - y[1]) for x, y in zip(a, b)) < 1e-10

    def test_the_table_is_the_interpolation_of_the_core(self):
        rows = ((-5.0, 40.0), (-1.0, 12.0), (3.0, 30.0))
        v = md.Variation("cohesion", md.TABLE, table=rows)
        core = ScatteredField([(0.0, y, c) for y, c in rows], "linear_by_elevation")
        at = [(1.0, y) for y in np.linspace(-9.0, 7.0, 33)]
        got = variations.read_at(v, 5.0, at, None, None)
        assert np.allclose(got, [core._by_elevation(y) for _x, y in at], atol=1e-12)
        assert got[0] == 40.0 and got[-1] == 30.0

    def test_the_distance_on_level_ground_is_the_depth(self):
        m = tm._slope()
        box = replace(m.boundaries[0], vertices=((0.0, 0.0), (40.0, 0.0), (40.0, 10.0),
                                                 (0.0, 10.0)), segments=())
        ground = variations.ground_of(replace(m, boundaries=(box,)))
        v = md.Variation("cohesion", md.SLOPE_DISTANCE, None, 3.0, 25.0)
        at = [(20.0, y) for y in (9.5, 7.0, 4.0, 1.0)]
        got = variations.read_at(v, 5.0, at, None, ground)
        assert np.allclose(got, [min(5.0 + 3.0 * (10.0 - y), 25.0) for _x, y in at])

    def test_the_distance_under_a_slope_is_the_perpendicular(self):
        m = tm._slope()
        # a face at 45 degrees from (10, 10) to (20, 0), its foot and its crest far away
        b = replace(m.boundaries[0], vertices=((-50.0, -50.0), (70.0, -50.0), (70.0, 0.0),
                                               (20.0, 0.0), (10.0, 10.0), (-50.0, 10.0)),
                    segments=())
        ground = variations.ground_of(replace(m, boundaries=(b,)))
        v = md.Variation("cohesion", md.SLOPE_DISTANCE, None, 1.0)
        (got,) = variations.read_at(v, 0.0, [(15.0, 3.0)], None, ground)
        assert math.isclose(got, 2.0 * math.cos(math.radians(45.0)), rel_tol=1e-12)

    def test_the_distance_reaches_the_engine(self):
        m = _with(tm._slope(), cohesion=10.0,
                  variations=(md.Variation("cohesion", md.SLOPE_DISTANCE, None, 2.0),))
        ground = variations.ground_of(m)
        from ogr_core.geometry.ground import distance_to_profile
        rows = _values(m)
        assert len(rows) > 20
        for (x, y), v in rows:
            assert math.isclose(v, 10.0 + 2.0 * distance_to_profile(ground, x, y), rel_tol=1e-12)

    def test_the_arc_of_the_ground(self):
        m = tm._slope()
        # the top of a box as a half circle of radius 10 about (10, 0)
        b = replace(m.boundaries[0], vertices=((0.0, -20.0), (20.0, -20.0), (20.0, 0.0),
                                               (0.0, 0.0)),
                    segments=(md.SegmentAttr(2, (10.0, 0.0)),))
        ground = variations.ground_of(replace(m, boundaries=(b,)))
        v = md.Variation("cohesion", md.SLOPE_DISTANCE, None, 1.0)
        (got,) = variations.read_at(v, 0.0, [(10.0, 0.0)], None, ground)
        # 32 chords: short of the radius by 1 - cos(pi / 64)
        assert abs(got - 10.0 * math.cos(math.pi / 64)) < 1e-9 or abs(got - 10.0) < 0.02, got

    def test_what_does_nothing_is_refused(self):
        m = tm._slope()
        for v in (md.Variation("cohesion", md.TABLE, table=((0.0, 1.0),)),
                  md.Variation("cohesion", md.TABLE, table=((1.0, 1.0), (0.0, 2.0))),
                  md.Variation("cohesion", md.TABLE, table=((0.0, 1.0), (1.0, 1.0))),
                  md.Variation("cohesion", md.TABLE, 3.0, table=((0.0, 1.0), (1.0, 2.0))),
                  md.Variation("cohesion", md.TABLE),
                  md.Variation("cohesion", md.DATUM, 3.0, 1.0, table=((0.0, 1.0), (1.0, 2.0))),
                  md.Variation("cohesion", md.SLOPE_DISTANCE, 3.0, 1.0)):
            assert any("variation" in p for p in _rules(_with(m, variations=(v,)))), v

    def test_the_own_value_is_not_offered_as_random_with_a_table(self):
        m = tm._slope()
        before = {o.parameter for o in statistics.offered(m)}
        t = _with(m, variations=(md.Variation("cohesion", md.TABLE,
                                              table=((0.0, 1.0), (1.0, 2.0))),))
        mine = {o.parameter for o in statistics.offered(t) if o.target_id == m.materials[0].id}
        assert "cohesion" in before and "cohesion" not in mine


class TestTheModel:
    def test_the_laws_reach_the_engine(self):
        m = tm._slope()
        law = translate.engine_law(_with(m, tension=5.0, **ROCK).materials[0])
        assert isinstance(law, HoekBrownTension) and law.tension == 5.0
        law = md.duncan_chang_law(_with(m, dc_dphi=8.0, **HYPER).materials[0])
        assert math.isclose(math.degrees(dc.friction(law, 1013.25)[0]), 37.0, rel_tol=1e-12)
        law = md.cam_clay_law(_with(m, **CLAY).materials[0])
        assert law.of_size and law.shear == 100.0 and not law.constant_nu

    def test_what_does_nothing_is_refused(self):
        m = tm._slope()
        assert not [p for p in _rules(_with(m, **CLAY)) if "material" in p]
        for bad in (dict(CLAY, cc_g=100.0), dict(CLAY, nu=0.3),
                    dict(CLAY, cc_shear=md.CC_G, cc_g=100.0), dict(CLAY, cc_g_ratio=-1.0),
                    dict(HYPER, dc_dphi=5.0, cohesion=3.0), dict(dc_dphi=5.0)):
            assert any("material" in p for p in _rules(_with(m, **bad))), bad

    def test_a_cut_off_above_the_apex_is_refused_by_the_calculation(self):
        m = _with(tm._slope(), tension=11.0, **ROCK)            # apex: 0.004 5000 / 2 = 10
        try:
            translate.to_engine(m)
        except md.ModelError as err:
            assert "cut-off" in str(err)
        else:
            raise AssertionError("not refused")

    def test_the_values_that_decide_are_said(self):
        m = tm._slope()

        def said(**kw):
            return " ".join(str(x) for r in translate.law_values(_with(m, **kw).materials[0])
                            for x in r)
        assert "= 10" in said(tension=5.0, **ROCK) and "criterion's own" in said(**ROCK)
        assert "[45.0, 8.0]" in said(dc_dphi=8.0, **HYPER)
        assert "G / p_c" in said(**CLAY)
        assert "not used" in said(variations=(md.Variation(
            "cohesion", md.TABLE, table=((0.0, 1.0), (1.0, 2.0))),))


class TestTheFile:
    def _models(self):
        m = tm._slope()
        return (_with(m, tension=5.0, **ROCK), _with(m, dc_dphi=8.0, **HYPER), _with(m, **CLAY),
                _with(m, variations=(md.Variation("cohesion", md.TABLE,
                                                  table=((0.0, 1.0), (9.0, 2.0))),)),
                _with(m, variations=(md.Variation("cohesion", md.SLOPE_DISTANCE, None, 2.0),)))

    def test_it_keeps_them(self):
        for m in self._models():
            assert ogr_file.loads(ogr_file.dumps(m)).materials == m.materials

    def test_each_changes_the_fingerprint(self):
        m = tm._slope()
        for one, other in ((dict(ROCK), dict(ROCK, tension=5.0)),
                           (dict(HYPER), dict(HYPER, dc_dphi=8.0)),
                           (dict(CLAY), dict(CLAY, cc_g_ratio=90.0))):
            a, b = (fingerprint.model_fingerprint(_with(m, **kw)) for kw in (one, other))
            assert a != b, other

    def test_a_file_of_the_36(self):
        m = tm._slope()
        for base in (dict(ROCK), dict(HYPER),
                     dict(CLAY, cc_shear=md.CC_G, cc_g=100.0, cc_g_ratio=None),
                     dict(variations=(md.Variation("cohesion", md.DATUM, 3.0, 2.0),))):
            now = _with(m, **base)
            d = _format.without_37(json.loads(ogr_file.dumps(now)))
            d["format_version"] = 36
            old = ogr_file.loads(json.dumps(d))
            assert old.materials == now.materials
            assert fingerprint.model_fingerprint(old) == fingerprint.model_fingerprint(now)
