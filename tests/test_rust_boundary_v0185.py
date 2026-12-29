# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.185 (spec 038, part B; D9, D11) — nothing the compiled engine is given
ends the process, and the module loaded says which version it is.

Invariants protected:

* **a number that is not finite** (RF-5) is a point that cannot be updated:
  StateUpdateError with its element and its point and the same reason in the
  reference, in NumPy and in Rust, whether it comes in the stress, in the
  strain or in the displacements, in plane strain and in axisymmetry, with
  every law of the module; and so is a finite one whose trial stress
  overflows. Before, Rust panicked (``partial_cmp`` of a NaN);
* **in a stage** it is one more failure of an increment: cut, and then said;
* **a panic is a RuntimeError** (RF-6): a node outside the system, an index
  out of its array, gives RuntimeError with the words of the panic, which
  ``except Exception`` takes, and the next call works. Before, it was pyo3's
  PanicException, a BaseException, and the process of the runner ended;
* **the axisymmetric point** of the module: the elastic one adds to the stress
  there was, and a marked Hoek-Brown one says shear and residual;
* **two equal in-plane principal stresses** (A.30) in a point that yields;
* **the version** (RF-9): that of rust/Cargo.toml, which is the one the
  module loaded was built with and is not later than the program's.

Mutations: ``guarded`` calling its body alone; the check of the entry
removed; the version of Cargo.toml raised without building.
"""
from __future__ import annotations

import math
import re
from pathlib import Path

import numpy as np

import ogr_fem2d
import test_numpy_variant_v001 as clouds
from ogr_fem2d import _engine
from ogr_fem2d.engine import interface
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import drucker_prager as dp
from ogr_fem2d.engine.reference import hoek_brown as hb
from ogr_fem2d.engine.reference import laws
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.elastic import Elastic
from poc.vectorized import NUMPY

_ROOT = Path(__file__).resolve().parents[1]
LAWS = {"elastic": Elastic(1e4, 0.3),
        "mohr": mc.MohrCoulomb(1e4, 0.3, 5.0, math.radians(30.0), 0.0),
        "drucker": dp.DruckerPrager(1e4, 0.3, 5.0, math.radians(30.0), math.radians(10.0)),
        "hoek": hb.HoekBrown(1e4, 0.3, 30.0, 2.0, 0.01, 0.5, 1.0)}


def _table(law, n):
    return np.array([interface.material_row(law)] * n, dtype=np.float64)


def _refusal(prepared, start, strains):
    try:
        prepared.integrate(start, strains)
    except solver.StateUpdateError as err:
        return err.element, err.point, err.reason
    return None


class TestNotFinite:
    def test_the_same_point_and_words_in_every_variant(self):
        n = 6
        for name, law in LAWS.items():
            g = clouds._geometry(_table(law, n))
            variants = [solver.REFERENCE, RUST] + ([NUMPY] if name in ("elastic", "mohr") else [])
            for bad in (math.nan, math.inf, -math.inf, 1e305):
                for where in ("start", "strain"):
                    start = np.tile([-10.0, -12.0, -9.0, 1.0], (n, 1))
                    strains = np.zeros((n, 3))
                    if where == "start":
                        if bad == 1e305:
                            continue                       # finite, and its stress too
                        start[4, 1] = bad
                    else:
                        strains[4, 0] = bad
                    want = (int(g.element[4]), int(g.index[4]), interface.NOT_FINITE)
                    if bad == 1e305 and name == "drucker":
                        want = None         # its apex, c cot(phi), is finite whatever the trial
                    for v in variants:
                        got = _refusal(v.prepare(g), start, strains)
                        if bad == 1e305 and name == "hoek" and got is not None:
                            # its own refusal says it first: the same point, no panic
                            got = (*got[:2], interface.NOT_FINITE)
                        assert got == want, (name, bad, where, v.name, got)

    def test_in_axisymmetry(self):
        n = 3
        for name in ("elastic", "mohr", "hoek"):
            table = _table(LAWS[name], n)
            strains = np.zeros((n, 4))
            strains[1, 2] = math.nan
            out = _engine.integrate(table, np.full((n, 4), -5.0), strains, None)
            assert out[3] == (1, True), (name, out[3])

    def test_a_law_that_refuses_is_told_apart(self):
        law = dp.DruckerPrager(1e4, 0.3, 5.0, math.radians(30.0), 0.0)
        out = _engine.integrate(_table(law, 2), np.full((2, 4), 0.0),
                                np.array([[0.0, 0.0, 0.0], [0.05, 0.05, 0.0]]), None)
        assert out[3] == (1, False), out[3]

    def test_told_apart_by_each_component_of_the_trial(self):
        """The trial stress is start + D strain: with one component that
        overflows only when it is added, the point is not finite; with the
        same divided by 1e150, it is the law's refusal (its products would
        overflow, its sums do not)."""
        law = dp.DruckerPrager(1.0, 0.25, 5.0, math.radians(30.0), 0.0)
        for k, strain in enumerate(((5e307, 0.0, 0.0), (0.0, 5e307, 0.0), (7.5e307, 7.5e307, 0.0),
                                    (0.0, 0.0, 1.5e308))):
            for scale, not_finite in ((1.0, True), (1e-150, False)):
                e = np.array(strain) * scale
                t = 0.4 * (e[0] + e[1])                    # G = lambda = 0.4
                d = np.array([t + 0.8 * e[0], t + 0.8 * e[1], t, 0.4 * e[2]])
                start = -d
                start[k] = d[k]
                out = _engine.integrate(_table(law, 1), start[None], e[None], None)
                assert out[3] == (0, not_finite), (k, scale, out[3])

    def test_in_the_displacements_of_an_iteration(self):
        import _hole
        _mesh, model = _hole.model(21.0, 4, 2, 1.5, LAWS["mohr"])
        points = solver.integration_points(model)
        g = solver.geometry(model, points)
        node = int(g.nodes[7][0])
        du = np.zeros(model.n_dofs)
        du[2 * node] = math.nan
        first = next(k for k in range(len(points)) if node in g.nodes[k])
        start = np.tile([-10.0, -10.0, -10.0, 0.0], (len(points), 1))
        said = []
        for v in (solver.REFERENCE, NUMPY, RUST):
            try:
                v.prepare(g).update(start, du)
            except solver.StateUpdateError as err:
                said.append((err.element, err.point, err.reason))
        assert said == [(int(g.element[first]), int(g.index[first]), interface.NOT_FINITE)] * 3, said


class TestTheAxisymmetricPoint:
    """What the module does with a point of its own in axisymmetry, beside
    the return itself (test_hoek_brown_v0019, test_mc_axisymmetric_v0018)."""

    def test_the_elastic_one_adds_to_what_there_was(self):
        # E = 1, nu = 1/4: lambda = G = 0.4; each component by hand
        g, lam = 0.4, 0.4
        start = np.array([-10.0, -20.0, -30.0, 4.0])
        e = np.array([0.5, -0.25, 1.0, 0.75])              # r, z, hoop, shear
        t = lam * (e[0] + e[1] + e[2])
        d = np.array([t + 2 * g * e[0], t + 2 * g * e[1], t + 2 * g * e[2], g * e[3]])
        out = _engine.integrate(_table(Elastic(1.0, 0.25), 1), start[None], e[None], None)
        assert np.allclose(out[0][0], start + d, rtol=1e-14, atol=0.0), (out[0][0], start + d)

    def test_a_marked_hoek_brown_one_says_both_modes(self):
        law = hb.HoekBrown(1e4, 0.3, 30.0, 2.0, 0.01, 0.5, 0.0, 1.0, 0.0, 0.5)
        strain = np.array([[0.01, -0.02, 0.0, 0.0]])
        start = np.full((1, 4), -5.0)
        modes = [_engine.integrate(_table(law, 1), start, strain, np.array([[mark]]))[5][0]
                 for mark in (0.0, 1.0)]
        assert modes == [laws.SHEAR, laws.SHEAR | laws.RESIDUAL], modes


class TestEqualInPlane:
    """A point that yields with its two in-plane principal stresses equal:
    there the shear term of the tangent is the limit of (A.28), which is
    (A.30). By symmetry the return keeps them equal and turns nothing, so a
    shear strain gives no stress to first order: nought, whatever the
    direction out of the plane."""

    def test_the_shear_term(self):
        for law in (mc.MohrCoulomb(1e4, 0.3, 5.0, math.radians(30.0), math.radians(10.0)),
                    hb.HoekBrown(1e4, 0.3, 50.0, 2.0, 0.004, 0.55, 1.0)):
            for start in ([-10.0, -10.0, -80.0, 0.0], [-80.0, -80.0, -10.0, 0.0]):
                for width in (3, 4):
                    where = (type(law).__name__, start, width)
                    out = _engine.integrate(_table(law, 1), np.array([start]), np.zeros((1, width)), None)
                    d = out[2][0]
                    assert out[1][0], where
                    assert abs(d[width - 1][width - 1]) < 1e-9 * 1e4, (where, d)
                    small = np.zeros((1, width))
                    small[0, width - 1] = 1e-6
                    moved = _engine.integrate(_table(law, 1), np.array([start]), small, None)[0][0]
                    assert abs(moved[3]) < 1e-6 * 1e4 * 1e-6, (where, moved)


class TestAPanic:
    def test_is_a_runtime_error_and_the_module_goes_on(self):
        nodes = np.array([[0, 1, 9]], dtype=np.int64)            # node 9 of 3
        d = np.ones((1, 3))
        for _again in range(2):
            try:
                _engine.internal_forces(nodes, d, d, np.ones(1), np.ones((1, 4)), 6)
            except Exception as err:                             # not a BaseException alone
                assert type(err) is RuntimeError, type(err)
                assert "compiled engine failed" in str(err) and "out of bounds" in str(err), err
            else:
                raise AssertionError("a node outside the system gave forces")
        good = _engine.internal_forces(np.array([[0, 1, 2]], dtype=np.int64), d, d, np.ones(1),
                                       np.ones((1, 4)), 6)
        assert good.shape == (6,) and np.isfinite(good).all()

    def test_so_it_is_in_update_and_in_integrate(self):
        table = _table(LAWS["mohr"], 1)
        nodes, d = np.array([[0, 1, 9]], dtype=np.int64), np.ones((1, 3))
        for call in (lambda: _engine.update(nodes, d, d, np.ones(1), table, np.zeros((1, 4)),
                                            np.zeros(6)),
                     lambda: _engine.integrate(table, np.zeros((2, 4)), np.zeros((2, 3)))):
            try:
                call()
            except RuntimeError as err:
                assert "compiled engine failed" in str(err), err
            else:
                raise AssertionError("an index out of its array gave a result")


class TestTheVersion:
    def test_is_that_of_cargo_toml_and_not_later_than_the_program(self):
        text = (_ROOT / "rust" / "Cargo.toml").read_text(encoding="utf-8")
        written = re.search(r'^version = "([\d.]+)"', text, re.M).group(1)
        assert _engine.__version__ == written, (
            f"ogr_fem2d._engine is {_engine.__version__} and rust/Cargo.toml says {written}: "
            f"rebuild it (maturin develop --release --skip-install)")

        def number(v):
            return tuple(int(x) for x in v.split("."))
        assert number(written) <= number(ogr_fem2d.__version__), (written, ogr_fem2d.__version__)
        lock = (_ROOT / "rust" / "Cargo.lock").read_text(encoding="utf-8")
        assert f'name = "ogr-fem2d-engine"\nversion = "{written}"' in lock.replace("\r\n", "\n")
