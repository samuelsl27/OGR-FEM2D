# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.37 (spec 011, G2; D14, D18, D23) — the regularized path of a stage in
solve_stage.

What it is (solver.py, the module's notes): a stage that does not converge
once its cuts are used up, with a material of Mohr-Coulomb or
Drucker-Prager with psi < phi, is solved again from its start with the
viscous term (eta_bar = kappa 4 h_c, Vermeer and de Borst 1984, Eq. 8.7),
relaxed with the load held, and closed with the inviscid laws.

Invariants protected:

* **nothing changes where the path is not taken** (RF-12): a stage that
  converges, given the path, is the same bit for bit as without it; and
  without ``regularized`` solve_stage is what it was (the rest of the suite);
* **a stage that stopped converges by it**: the ring of 21 m on 16 x 48
  with psi = 0 (spec 007, RF-8): the normal path stops before 1 and the
  result says where; the state is in equilibrium with the inviscid laws
  (the closing residual within the tolerance, recomputed here) and
  admissible (an inviscid update with no strain does not move it), and the
  relaxation is listed with its increments;
* **the projection and the closing are those of the inviscid laws**;
* **when it fails, the normal error as it was**, saying why the path
  failed; forced, its own error;
* **forced** on a stage with no material that takes it, refused by name;
  forced where it can, it goes there at once and says no normal path;
* **not with a brittle law** in the model (D15): the normal error;
* **progress and cancel** (spec 007, D10) hold during the relaxation;
* **eta_bar of each law**, kappa 4 h_c, and 0 for psi = phi, Hoek-Brown,
  elastic and the brittle drop.
* **the reference takes the path too** (spec 015, T19: the table of the
  viscous materials took the name of the pattern of the tangent, and the
  reference, which factorises with that pattern, stopped with a ValueError):
  the fine ring by the path with the reference is Rust's to rounding.

Mutations (G2), 5 of 6 caught: the closing without the residual; the
relaxation without its limit; the projection with the viscous laws; the
result not projected; the line search kept in the relaxation. The path for
psi = phi too survives, and it is equivalent: with psi = phi the formula of
eta_bar is 0 already (the condition is kept for whoever reads it).
"""
from __future__ import annotations

import math

import numpy as np

import _hole
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import drucker_prager as dp
from ogr_fem2d.engine.reference import hoek_brown as hb
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.elastic import Elastic

closed = _hole.closed
RING = (21.0, 48, 16, 1.2 ** 0.25)
COARSE = (21.0, 24, 8, 1.2 ** 0.5)
DEFAULT = em.Stage(active=())
PATH = solver.Regularized(1.25, 1000)


def _law(psi, **kw):
    return mc.MohrCoulomb(closed.E, closed.NU, closed.COH, closed.PHI, psi, **kw)


def _ring(problem, law):
    return _hole.model(*problem, law)


def _excavate(mesh, model, regularized=None, variant=RUST, **kw):
    return solver.solve_stage(model, [_hole.FIELD] * (3 * len(mesh.elements)),
                              [0.0] * (2 * len(mesh.nodes)), DEFAULT.steps, DEFAULT.tolerance,
                              DEFAULT.max_iterations, DEFAULT.max_cuts, variant,
                              line_search=DEFAULT.line_search, regularized=regularized, **kw)


_FINE = {}


def _fine():
    """The ring of 16 x 48 with psi = 0 by the path (once for the tests)."""
    if not _FINE:
        mesh, model = _ring(RING, _law(0.0))
        _FINE["it"] = (mesh, model, _excavate(mesh, model, PATH))
    return _FINE["it"]


class TestNothingChanges:
    def test_a_stage_that_converges(self):
        mesh, model = _ring(COARSE, _law(0.0))
        a, b = _excavate(mesh, model), _excavate(mesh, model, PATH)
        assert b.regularized is None
        assert a.displacement == b.displacement and a.stresses == b.stresses
        assert a.increments == b.increments and a.history == b.history

    def test_no_material_that_takes_it(self):
        # associated flow on the fine ring: converges, the path is not there
        mesh, model = _ring(RING, _law(closed.PHI))
        assert _excavate(mesh, model, PATH).regularized is None


class TestTheFineRing:
    def test_the_normal_path_stops_and_this_one_converges(self):
        mesh, model, r = _fine()
        run = r.regularized
        assert run is not None and run.kappa == 1.25
        assert 0.9 < run.normal_reached < 1.0                # where it stops (RF-8)
        assert run.normal_increments[-1].status == solver.FAILED
        eta_c = closed.E * math.sin(closed.PHI) ** 2 / (4.0 * (1.0 - closed.NU ** 2))
        assert len(run.viscosities) == 1 and abs(run.viscosities[0] / (1.25 * eta_c) - 1) < 1e-14
        assert run.relaxations > 0 and run.load_iterations > 0
        relaxed = [inc for inc in r.increments if inc.status == solver.RELAXED]
        assert len(relaxed) == run.relaxations
        assert all(inc.start == inc.end == 1.0 for inc in relaxed)
        assert r.steps == DEFAULT.steps                       # the relaxation is not a step

    def test_in_equilibrium_with_the_inviscid_laws(self):
        mesh, model, r = _fine()
        assert r.regularized.overstress < 1e-6          # said, not a criterion (G3)
        assert r.regularized.closing_residual <= DEFAULT.tolerance
        # recomputed here, with the stage's laws (inviscid)
        points = solver.integration_points(model)
        prepared = RUST.prepare(solver.geometry(model, points))
        start = np.array([_hole.FIELD] * len(points))
        load = -np.asarray(prepared.internal_forces(start))
        f = np.asarray(prepared.internal_forces(np.array(r.stresses)))
        free = [i for i in range(2 * len(mesh.nodes)) if i not in model.restrained]
        residual = np.linalg.norm((np.asarray(prepared.internal_forces(start)) + load - f)[free])
        assert residual / np.linalg.norm(load[free]) <= DEFAULT.tolerance

    def test_admissible(self):
        mesh, model, r = _fine()
        points = solver.integration_points(model)
        prepared = RUST.prepare(solver.geometry(model, points))
        s = np.array(r.stresses)
        again = np.asarray(prepared.integrate(s, np.zeros((len(points), 3))).stresses)
        assert np.abs(again - s).max() <= 1e-9 * np.abs(s).max()


    def test_the_reference_takes_it_too(self):
        mesh, model, r = _fine()
        ref = _excavate(mesh, model, PATH, variant=solver.REFERENCE)
        assert ref.regularized is not None
        assert ref.regularized.relaxations == r.regularized.relaxations
        a, b = np.array(ref.displacement), np.array(r.displacement)
        assert np.abs(a - b).max() <= 1e-12 * np.abs(b).max()


class TestWhenItFails:
    def test_the_normal_error_with_why(self):
        mesh, model = _ring(RING, _law(0.0))
        try:
            _excavate(mesh, model, solver.Regularized(1.25, 1))
        except solver.INCREMENT_FAILURES as err:
            assert 0.9 < err.reached < 1.0
            assert "not relaxed in 1" in err.regularized
        else:
            raise AssertionError("relaxed in one increment")

    def test_forced_its_own_error(self):
        mesh, model = _ring(COARSE, _law(0.0))
        try:
            _excavate(mesh, model, solver.Regularized(1.25, 1, force=True))
        except solver.RegularizedPathError as err:
            assert "not relaxed" in str(err)
        else:
            raise AssertionError("relaxed in one increment")

    def test_forced_where_it_cannot_be(self):
        mesh, model = _ring(COARSE, _law(closed.PHI))
        try:
            _excavate(mesh, model, solver.Regularized(1.25, 100, force=True))
        except ValueError as err:
            assert "do not take it" in str(err)
        else:
            raise AssertionError("forced on associated flow")

    def test_forced_where_it_can(self):
        mesh, model = _ring(COARSE, _law(0.0))
        r = _excavate(mesh, model, solver.Regularized(1.25, 1000, force=True))
        assert r.regularized.normal_reached is None and not r.regularized.normal_increments
        assert r.regularized.closing_residual <= DEFAULT.tolerance

    def test_not_with_a_brittle_law(self):
        brittle = _law(0.0, residual_cohesion=closed.COH, residual_phi=closed.PHI)
        mesh, model = _ring(COARSE, brittle)
        try:
            _excavate(mesh, model, solver.Regularized(1.25, 10, force=True))
        except ValueError as err:
            assert "do not take it" in str(err)
        else:
            raise AssertionError("forced with the brittle drop")


class TestProgressAndCancel:
    def test_during_the_relaxation(self):
        mesh, model = _ring(COARSE, _law(0.0))
        heard = []
        r = _excavate(mesh, model, solver.Regularized(1.25, 1000, force=True),
                      progress=heard.append)
        relaxing = [it for it in heard if it.start == it.end == 1.0]
        assert relaxing and len({it.increment for it in relaxing}) == r.regularized.relaxations
        asked = []

        def stop():
            asked.append(1)
            return len(asked) > len(heard) - len(relaxing) + 2
        try:
            _excavate(mesh, model, solver.Regularized(1.25, 1000, force=True),
                      should_stop=stop)
        except solver.Cancelled:
            pass
        else:
            raise AssertionError("not cancelled in the relaxation")


class TestTheViscosityOfEachLaw:
    def test_kappa_four_h_c(self):
        path = solver.Regularized(2.0, 10)
        for psi in (0.0, math.radians(10.0)):
            expected = 2.0 * closed.E * (math.sin(closed.PHI) - math.sin(psi)) ** 2 / (
                4.0 * (1.0 - closed.NU ** 2))
            assert path.viscosity(_law(psi)) == expected
            d = dp.DruckerPrager(closed.E, closed.NU, closed.COH, closed.PHI, psi)
            assert path.viscosity(d) == expected
        for law in (_law(closed.PHI), Elastic(closed.E, closed.NU),
                    hb.HoekBrown(closed.E, closed.NU, 50.0, 2.0, 0.004, 0.5, 0.0),
                    _law(0.0, residual_cohesion=1.0, residual_phi=closed.PHI)):
            assert path.viscosity(law) == 0.0

    def test_the_settings_are_checked(self):
        assert not solver.Regularized(1.25, 10).problems()
        assert len(solver.Regularized(0.0, 0).problems()) == 2


class TestTheDefaults:
    """G3: the values of the study (CHANGELOG_v0.0.37.md, «G3»), on by
    default in the engine's stage (D14), and every setting moves the number
    (rule 7)."""

    def test_the_values_of_the_study(self):
        assert em.Stage(active=()).regularized == solver.Regularized(1.25, 1000)
        assert solver.Regularized() == solver.Regularized(1.25, 1000, force=False)

    def test_the_path_moves_the_number(self):
        # off: the fine ring stops; on (the default): it converges
        mesh, model = _ring(RING, _law(0.0))
        try:
            _excavate(mesh, model, None)
        except solver.INCREMENT_FAILURES:
            pass
        else:
            raise AssertionError("the fine ring converged without the path")
        assert _excavate(mesh, model, em.Stage(active=()).regularized).regularized is not None

    def test_kappa_moves_the_number(self):
        mesh, model, at_125 = _fine()
        at_2 = _excavate(mesh, model, solver.Regularized(2.0, 1000))
        gap = max(abs(a - b) for a, b in zip(at_125.displacement, at_2.displacement))
        assert gap > 1e-6 * max(abs(x) for x in at_125.displacement)
        assert at_2.regularized.relaxations > at_125.regularized.relaxations

    def test_the_relaxations_allowed_move_the_number(self):
        # fewer than the fine ring needs (39 with kappa = 1.25): it does not converge
        mesh, model, r = _fine()
        try:
            _excavate(mesh, model, solver.Regularized(1.25, r.regularized.relaxations - 1))
        except solver.INCREMENT_FAILURES as err:
            assert "not relaxed" in err.regularized
        else:
            raise AssertionError("converged with fewer relaxations than it needs")
        assert _excavate(mesh, model, solver.Regularized(
            1.25, r.regularized.relaxations)).regularized.relaxations == r.regularized.relaxations


def _acoustic_min(d) -> float:
    out = []
    for t in np.linspace(0.0, math.pi, 721):
        nx, ny = math.cos(t), math.sin(t)
        n = np.array([[nx, 0.0], [0.0, ny], [ny, nx]])
        out.append(float(np.linalg.det(n.T @ np.array(d) @ n)))
    return min(out)


class TestDruckerPragerWithTheDefault:
    """D17: for Drucker-Prager eta_bar is the formula of Mohr-Coulomb with
    the c, phi, psi the cone is matched to, an approximation that the study
    checks with the acoustic tensor (Sabet and de Borst 2019, Eq. 10: det Q
    = 0 is the loss of ellipticity): at points on the cone at seven Lode
    angles, with the three matches, phi = 30 and psi = 0, the inviscid
    tangent has a direction with det Q < 0 and the viscous one of the
    default (kappa = 1.25) none. Measured (changelog v0.0.37, G4): the
    kappa each needs is 0.14 to 0.42."""

    def test_elliptic_with_the_default(self):
        g = closed.E / (2.0 * (1.0 + closed.NU))
        scale = g * (closed.E * closed.NU / ((1 + closed.NU) * (1 - 2 * closed.NU)) + 2 * g)
        for fit in dp.FITS:
            inviscid = dp.DruckerPrager(closed.E, closed.NU, closed.COH, closed.PHI, 0.0, fit)
            eta = solver.Regularized().viscosity(inviscid)
            viscous = dp.DruckerPrager(closed.E, closed.NU, closed.COH, closed.PHI, 0.0, fit,
                                       viscosity=eta)
            lowest_inviscid = 0.0
            for lode in np.linspace(0.0, math.pi, 7):
                dirs = np.array([math.cos(lode), math.cos(lode - 2 * math.pi / 3),
                                 math.cos(lode + 2 * math.pi / 3)])
                dev = dirs - dirs.mean()
                p = -10.0
                r = (inviscid.xi * closed.COH - inviscid.eta * p) / math.sqrt(0.5 * (dev ** 2).sum())
                s = dev * r + p
                start, inc = (s[0], s[1], s[2], 0.0), (1e-7 * dirs[0], 1e-7 * dirs[1], 0.0)
                _s, region, d0 = dp.update(inviscid, start, inc)
                _s, region_v, dv = dp.update(viscous, start, inc)
                assert region == region_v == "cone"
                lowest_inviscid = min(lowest_inviscid, _acoustic_min(d0) / scale)
                assert _acoustic_min(dv) / scale >= -1e-12, (fit, lode)
            assert lowest_inviscid < -1e-4, fit
