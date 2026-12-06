# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.32 (spec 010, T10; D12) — the water in the results: the pore pressure
of every point in ``modelo.h5``, the total and the effective stresses and the
pore pressure as quantities, and what decided them.

Invariants protected:

* **the file keeps the pressure**: a stage with water writes its pore
  pressure (NaN at the inactive points), and the stage read back is the
  engine's outcome, pressures included, ==; a stage without water writes
  none (``pore_pressure`` None), as a file of before;
* **total = effective + u, in one place** (``conventions.user_total_stress``):
  at every integration point the total sigma_yy, sigma_xx and sigma_z are
  the effective ones plus u, the shear the same; sigma_1 - sigma_3 and q
  are the same; the pore pressure quantity is u; without water the total and
  the effective are one;
* **the values recovered at the nodes**: those the calculation kept are of
  the effective stress; the total is recovered from the total, so at a
  node the total equals the effective plus the recovered u;
* **the summary** says the extremes of the pore pressure and of the
  effective stresses only when there is water;
* **rule 12**: the file's ``deciding`` carries the water.
"""
from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np

import _models
from ogr_fem2d.engine import analysis
from ogr_fem2d.model import edit, ogr_file, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import queries

GW = 9.81


def _wet():
    m = _models.layers(loading=md.BODY_FORCE)
    m = edit.set_water_surface(m, None, vertices=[(0, -2), (20, -2)])
    for x in ("top", "bottom"):
        m = edit.set_hydraulic(m, x, "w1", pore_pressure=md.WATER_TABLE)
    return translate.mesh(m)


WET, DRY = _wet(), translate.mesh(_models.layers(loading=md.BODY_FORCE))


def _calculated(m, d):
    path = Path(d) / "modelo.ogrfem2d"
    ogr_file.write(m, path)
    calc.calculate(m, path)
    return calc.open_results(path).results


class TestTheFile:
    def test_with_and_without_water(self):
        with tempfile.TemporaryDirectory() as d:
            r = _calculated(WET, d)
            engine = translate.to_engine(WET)
            out = analysis.run(engine)[0]
            assert r.outcome(0) == out
            p = r.pore_pressure(0)
            assert p is not None and list(p) == list(engine.stages[0].pore_pressures)
            deciding = [row[0] for row in r.deciding]
            assert any("unit weight of the water" in str(w) for w in deciding)
        with tempfile.TemporaryDirectory() as d:
            r = _calculated(DRY, d)
            assert r.pore_pressure(0) is None and r.outcome(0).pore_pressures is None


class TestTheQuantities:
    def test_total_effective_and_u(self):
        with tempfile.TemporaryDirectory() as d:
            r = _calculated(WET, d)
            view = queries.View(r, 0)
            p = r.pore_pressure(0)
            pts = {q: view.point_values(q) for q in (
                "sigma_xx", "sigma_yy", "sigma_z", "tau_xy", "sigma_xx_eff", "sigma_yy_eff",
                "sigma_z_eff", "tau_xy", "q", "sigma_diff", "pore_pressure", "p", "p_eff",
                "sigma_1", "sigma_1_eff", "sigma_3", "sigma_3_eff")}
            for name in ("sigma_xx", "sigma_yy", "sigma_z", "p", "sigma_1", "sigma_3"):
                assert np.allclose(pts[name], pts[f"{name}_eff"] + p, rtol=0, atol=1e-9), name
            assert np.array_equal(pts["pore_pressure"], p)
            assert np.allclose(p, [GW * max(0.0, -2 - y) for _, y in r.mesh().points])
            # the effective vertical stress at depth: the buoyant weight below the table
            assert pts["sigma_yy_eff"].max() < pts["sigma_yy"].max()
            # at the nodes: the total is the effective plus the recovered u
            tot, eff, u = (view.recovered(k).values for k in ("stress", "effective_stress",
                                                               "pore_pressure"))
            assert np.allclose(tot[..., :3], eff[..., :3] + u[..., :3], atol=1e-8)
            assert np.allclose(tot[..., 3], eff[..., 3], atol=1e-8)

    def test_without_water_they_are_one(self):
        with tempfile.TemporaryDirectory() as d:
            view = queries.View(_calculated(DRY, d), 0)
            assert np.array_equal(view.point_values("sigma_1"), view.point_values("sigma_1_eff"))
            assert not view.point_values("pore_pressure").any()


class TestTheSummary:
    def test_the_water_only_with_water(self):
        with tempfile.TemporaryDirectory() as d:
            wet = {e.quantity for e in queries.summary(queries.View(_calculated(WET, d), 0)).extremes}
        with tempfile.TemporaryDirectory() as d:
            dry = {e.quantity for e in queries.summary(queries.View(_calculated(DRY, d), 0)).extremes}
        assert {"pore_pressure", "sigma_1_eff"} <= wet
        assert not {"pore_pressure", "sigma_1_eff"} & dry
        assert dry < wet
