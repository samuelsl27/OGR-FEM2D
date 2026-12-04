# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.20 (spec 008, T19; RF-6, RF-16, D10, D11) — the strength factor, and
the mode and the state of every point in the results file.

Invariants protected:

* **the strength factor** (D10, a definition of the program): 1 on the
  yield surface of every law (after a return, Mohr-Coulomb in its five
  regions, Drucker-Prager, Hoek-Brown), above 1 inside; the Mohr-Coulomb one
  of Eq. (6.119) with the Lode angle of Eq. (6.97) equals the ratio found
  by scaling the deviator until the principal form of p. 297 is met (two
  forms of the same surface: the Lode angle's sign convention checked); no
  number, with its reason, where elastic, hydrostatic or beyond the
  tension limit; a marked point is judged against its residual law;
* **in the user's convention**: ``quantities.of`` takes compression
  positive and gives the same factor;
* **the results file** keeps the mode and the state of every point, and
  the outcome read back is the engine's, all of it (StageOutcome compares
  them again); a file without them (before v0.0.20) is read, with no mode;
* ``results_yielded`` gives the points that yielded and their modes, and
  counts them; on a file of before it says why it cannot;
* the factor is a quantity of the drawing and of the queries, with the
  laws the calculation wrote.

Mutations (T19): the Lode angle with the other sign; the residual law not
taken for a marked point; the mode not written; the outcome's modes not
read; the material table not written.
"""
from __future__ import annotations

import math
import random
import tempfile
from dataclasses import replace
from pathlib import Path

import h5py
import numpy as np

import _models
from ogr_fem2d import api
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import drucker_prager as dp
from ogr_fem2d.engine.reference import hoek_brown as hb
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.model import model as md
from ogr_fem2d.model import ogr_file, translate
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import drawing, queries, store, strength
from ogr_fem2d.results import quantities as qt

MC = mc.MohrCoulomb(1000.0, 0.25, 1.0, math.radians(30.0), math.radians(10.0))
DP = dp.DruckerPrager(1000.0, 0.25, 1.0, math.radians(30.0), math.radians(10.0))
HB = hb.HoekBrown(5000.0, 0.25, 50.0, 2.0, 0.004, 0.55, 1.0)


def _returned(law, seed, n=2000):
    rng = random.Random(seed)
    for _ in range(n):
        s0 = tuple(rng.uniform(-3.0, 0.2) for _ in range(3)) + (rng.uniform(-1.0, 1.0),)
        eps = tuple(rng.uniform(-4e-3, 4e-3) for _ in range(3))
        try:
            u = law.integrate(s0, (), eps)
        except mc.ReturnMappingError:
            continue
        yield s0, u


class TestTheFactor:
    def test_one_on_every_surface(self):
        for law in (MC, DP, HB):
            regions = set()
            for _s0, u in _returned(law, 1):
                if u.region in ("elastic", "apex"):
                    continue
                f, why = strength.factor(law, u.stress)
                assert why is None and abs(f - 1.0) < 1e-6, (type(law).__name__, u.region, f)
                regions.add(u.region)
            assert len(regions) >= (3 if law is not DP else 1), regions

    def test_above_one_inside(self):
        for law in (MC, DP, HB):
            f, why = strength.factor(law, (-2.0, -2.5, -2.2, 0.1))
            assert why is None and f > 1.0

    def test_the_two_forms_of_mohr_coulomb(self):
        rng = random.Random(2)
        for _ in range(500):
            s = (rng.uniform(-5, 0), rng.uniform(-5, 0), rng.uniform(-5, 0), rng.uniform(-2, 2))
            f, why = strength.factor(MC, s)
            if why is not None:
                continue
            p = sum(s[:3]) / 3.0
            hi, lo, _ = mc.principal_in_plane(s[0], s[1], s[3])
            pr = sorted((hi, lo, s[2]), reverse=True)

            def phi(k):
                a, c = p + k * (pr[0] - p), p + k * (pr[2] - p)
                return mc.yield_function(MC, a, c)
            low, high = 0.0, 1.0
            while phi(high) < 0.0:
                low, high = high, 2.0 * high
            for _ in range(100):
                mid = 0.5 * (low + high)
                low, high = (mid, high) if phi(mid) < 0.0 else (low, mid)
            assert math.isclose(f, 0.5 * (low + high), rel_tol=1e-7), (s, f, low)

    def test_no_number_and_why(self):
        assert strength.factor(Elastic(1.0, 0.2), (-1, -2, -1, 0))[1] == strength.ELASTIC
        assert strength.factor(MC, (-1.0, -1.0, -1.0, 0.0))[1] == strength.HYDROSTATIC
        assert strength.factor(MC, (6.0, 0.0, 0.0, 0.0))[1] == strength.TENSION   # p > c cot phi
        cut = replace(MC, tension=0.1)
        assert strength.factor(cut, (0.5, -0.2, -0.3, 0.0))[1] == strength.TENSION
        assert strength.factor(HB, (1.0, 0.5, 0.0, 0.0))[1] == strength.TENSION

    def test_a_marked_point_is_judged_residual(self):
        brittle = replace(MC, residual_cohesion=0.2, residual_phi=math.radians(25.0))
        s = (-1.0, -2.0, -1.5, 0.2)
        peak, _ = strength.factor(brittle, s, (0.0,))
        residual, _ = strength.factor(brittle, s, (1.0,))
        assert peak == strength.factor(brittle.peak(), s)[0]
        assert residual == strength.factor(brittle.residual(), s)[0] < peak

    def test_in_the_user_s_convention(self):
        s = np.array([[1.0, 2.0, 1.5, -0.2]])            # compression positive
        got = qt.of("strength_factor", s, [(MC, ())])
        assert got[0] == strength.factor(MC, (-1.0, -2.0, -1.5, 0.2))[0]


def _plastic_model():
    m = _models.meshed(_models.tunnel())
    rock = replace(m.materials[0], law=md.MOHR_COULOMB, cohesion=3000.0, phi=30.0, psi=30.0,
                   residual_cohesion=1000.0, residual_phi=30.0)
    return replace(m, materials=(rock,), solver=replace(m.solver, steps=10))


class TestTheResultsFile:
    def test_mode_and_state_kept(self):
        m = _plastic_model()
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "m.ogrfem2d"
            ogr_file.write(m, path)
            done = calc.calculate(m, path, RUST)
            r = store.read(calc.results_path(path))
            engine = analysis.run(translate.to_engine(m), RUST)[0]
            assert r.outcome(0) == engine                      # modes and states included
            assert any(engine.modes) and any(s and s[0] for s in engine.states)
            assert r.laws() == [translate.engine_law(m.materials[0])]
            view = queries.View(r, 0)
            values = queries.all_points(view, "strength_factor").values()
            assert any(v is not None and abs(v - 1.0) < 1e-6 for v in values)
            f = drawing.field(view, "strength_factor", 1)
            assert np.isfinite(f.values).any()
            # a file of before: no mode, no state, no material table
            with h5py.File(calc.results_path(path), "a") as h:
                for g in h["stages"].values():
                    del g["mode"], g["state"]
                del h["materials"]
            old = store.read(calc.results_path(path))
            assert old.modes(0) is None and old.outcome(0).modes == () and old.laws() is None
            assert done is not None

    def test_results_yielded(self):
        m = _plastic_model()
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "m.ogrfem2d"
            ogr_file.write(m, path)
            calc.calculate(m, path, RUST)
            ws = api.workspace()
            pid = api.call(ws, "project_open", path=str(path))["project_id"]
            got = api.call(ws, "results_yielded", project_id=pid)
            assert len(got["points"]) == len(got["modes"]) > 0
            assert got["counts"]["shear"] == sum(1 for x in got["modes"] if x & 1)
            assert got["counts"]["residual"] > 0
