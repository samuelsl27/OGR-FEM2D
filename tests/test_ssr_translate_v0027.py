# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.27 (spec 009, T9; RF-6, RF-8, RF-9, D11, D12, D18, rule 12) — the
translation of the strength reduction: ``translate.area_mask``,
``ssr_input`` and ``ssr_values`` in ``deciding_values``.

Invariants protected:

* **the areas** (D12), on a mesh written by hand (two T6, the first with a
  curved side, its mid-side node 0.3 below its chord): with an area of
  search, an element wholly outside every area is elastic, one the area
  cuts stays plastic, one that only touches the area by a side is outside;
  **the curved side counts**: an area between the chord and the mid-side
  node cuts the element (by its corners alone it would not); with an area
  of exclusion, the other way round (an element wholly inside one is
  elastic; one whose curved side leaves the area is not wholly inside); no
  areas, none;
* **what the engine is given**: the stage (by its id, or the last), the
  settings of the search, one mark per material (D11), the mask of the
  areas on the model's own mesh, and the processes of the share of the
  model (the core's rule, D18); a model without SSR, or with what the SSR
  cannot reduce, is refused;
* **what decides the factor goes with the result** (rule 12): with the SSR
  done, its stage, each setting of the search (the program's default or
  the user's), the criterion, the rules, each material reduced or not, the
  warnings of psi < phi (D7) and of residual values (D10), the elements the
  areas leave elastic; without the SSR, none of it.

Mutations (v0.0.27, by hand on translate.py): the element by its corners
alone; the exclusion as the search; the marks of the materials not read;
the warning of psi < phi without the mark. Each one makes a test fail.
"""
from __future__ import annotations

from dataclasses import replace

import _models
from ogr_core.processes import workers_for_share
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.model import model as md
from ogr_fem2d.model import translate


#: two T6 by hand: the first with its side 0-1 curved (mid-side node below the chord)
MESH = md.StoredMesh(
    nodes=((0.0, 0.0), (2.0, 0.0), (0.0, 2.0), (1.0, -0.3), (1.0, 1.0), (0.0, 1.0),
           (10.0, 10.0), (12.0, 10.0), (10.0, 12.0), (11.0, 10.0), (11.0, 11.0), (10.0, 11.0)),
    elements=((0, 1, 2, 3, 4, 5), (6, 7, 8, 9, 10, 11)),
    element_region=(0, 0), boundaries=())


def _box(x0, y0, x1, y1):
    return ((x0, y0), (x1, y0), (x1, y1), (x0, y1))


def _areas(kind, *polygons):
    return tuple(md.SsrArea(str(k), kind, p) for k, p in enumerate(polygons))


S, X = md.SSR_SEARCH, md.SSR_EXCLUSION
MC = dict(law=md.MOHR_COULOMB, cohesion=20.0, phi=30.0, psi=10.0)


class TestTheAreas:
    def test_of_search(self):
        mask = translate.area_mask
        assert mask(MESH, ()) == (False, False)
        assert mask(MESH, _areas(S, _box(-1, -1, 3, 3))) == (False, True)
        assert mask(MESH, _areas(S, _box(0.5, 0.5, 3, 3))) == (False, True)      # cut
        assert mask(MESH, _areas(S, _box(1, 1, 3, 3))) == (True, True)            # a point
        assert mask(MESH, _areas(S, _box(-1, -1, 3, 3), _box(9, 9, 13, 13))) == (False, False)
        assert mask(MESH, _areas(S, _box(2, -0.5, 4, 2))) == (True, True)        # a corner

    def test_the_curved_side_counts(self):
        lens = ((0.5, -0.5), (1.5, -0.5), (1.0, -0.1))     # below the chord, above the node
        assert translate.area_mask(MESH, _areas(S, lens)) == (False, True)

    def test_of_exclusion(self):
        mask = translate.area_mask
        assert mask(MESH, _areas(X, _box(-1, -1, 3, 3))) == (True, False)
        assert mask(MESH, _areas(X, _box(-1, 0, 3, 3))) == (False, False)        # the bulge out
        assert mask(MESH, _areas(X, _box(0.5, 0.5, 3, 3))) == (False, False)      # cut
        assert mask(MESH, _areas(X, _box(-1, -1, 3, 3), _box(9, 9, 13, 13))) == (True, True)


def _model(**ssr):
    m = translate.mesh(_models.with_stages(_models.tunnel(), 2))
    m = replace(m, materials=(replace(m.materials[0], **MC),))
    return replace(m, ssr=md.SsrSettings(active=True, **ssr))


class TestWhatTheEngineIsGiven:
    def test_the_input(self):
        m = _model()
        got = translate.ssr_input(m)
        assert got.stage == 1 and got.settings == sr.Settings() and got.reduce == (True,)
        assert got.elastic == (False,) * len(m.mesh.elements)
        assert got.workers == workers_for_share(50)
        first = _model(stage=m.stages[0].id, tolerance=0.002)
        got = translate.ssr_input(replace(first, solver=replace(first.solver, cpu_percent=1)))
        assert got.stage == 0 and got.settings.tolerance == 0.002 and got.workers == 1

    def test_the_areas_on_the_mesh(self):
        m = replace(_model(), ssr_areas=_areas(S, _box(-3, -3, 3, 3)))
        got = translate.ssr_input(m).elastic
        assert got == translate.area_mask(m.mesh, m.ssr_areas)
        assert 0 < sum(got) < len(got)

    def test_the_marks(self):
        m = _model()
        second = replace(m.materials[0], id="soil", ssr=False)
        m = replace(m, materials=m.materials + (second,),
                    assignments=(m.assignments[0], replace(m.assignments[1], material="soil")))
        assert translate.ssr_input(m).reduce == (True, False)

    def test_refused(self):
        try:
            translate.ssr_input(replace(_model(), ssr=md.SsrSettings()))
        except ValueError as err:
            assert "no strength reduction" in str(err)
        else:
            raise AssertionError("a model without SSR accepted")
        hb = replace(_model(), materials=(replace(_model().materials[0], law=md.HOEK_BROWN,
                                                  cohesion=None, phi=None, psi=0.0,
                                                  sigma_ci=5e4, mb=2.0, s=0.004, a=0.55),))
        try:
            translate.ssr_input(hb)
        except md.ModelError as err:
            assert [p.rule for p in err.problems] == ["ssr_material"]
        else:
            raise AssertionError("Hoek-Brown accepted")


def _deciding(m):
    return {str(what): (value, str(why)) for what, value, why in translate.deciding_values(m)}


class TestWhatDecides:
    def test_with_the_ssr(self):
        m = replace(_model(tolerance=0.002), ssr_areas=_areas(S, _box(-3, -3, 3, 3)))
        got = _deciding(m)
        assert got["SSR: stage"][0] == "the last, '2'"
        assert got["SSR: search mode"][0] == "search"
        assert got["SSR: tolerance of the factor"] == (0.002, "set by the user")
        assert got["SSR: first factor"] == (1.0, "the program's default (spec 009, D1 and D2)")
        for line in ("SSR: step", "SSR: smallest factor", "SSR: largest factor",
                     "SSR: most trials", "SSR: failure of a trial", "SSR: what is reduced"):
            assert line in got, line
        assert "SSR: last factor of the sweep" not in got
        assert got["material 'rock': reduced in the SSR"][0] == "yes"
        assert got["material 'rock': SSR with psi < phi"][0] == 10.0
        assert got["SSR: elements elastic in the trials (1 areas of search)"][0] == sum(
            translate.area_mask(m.mesh, m.ssr_areas))

    def test_the_sweep_and_the_warnings(self):
        m = _model(mode=sr.SWEEP, final=3.0)
        m = replace(m, materials=(replace(m.materials[0], psi=30.0, residual_cohesion=5.0,
                                          residual_phi=25.0),))
        got = _deciding(m)
        assert got["SSR: last factor of the sweep"] == (3.0, "set by the user")
        assert "SSR: tolerance of the factor" not in got
        assert "material 'rock': SSR with psi < phi" not in got           # associated
        assert got["material 'rock': SSR with residual values"][0] == [5.0, 25.0, None]
        unmarked = replace(m, materials=(replace(m.materials[0], ssr=False),
                                         md.Material("x", E=1.0, nu=0.2, **MC)),
                           assignments=(m.assignments[0], replace(m.assignments[1], material="x")))
        got = _deciding(unmarked)
        assert got["material 'rock': reduced in the SSR"][0] == "no"
        assert "material 'rock': SSR with residual values" not in got

    def test_without_the_ssr_none(self):
        got = _deciding(replace(_model(), ssr=md.SsrSettings()))
        assert not any(k.startswith("SSR") or "in the SSR" in k for k in got)
