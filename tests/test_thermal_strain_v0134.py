# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.134 (spec 030, part A, T1 to T3) — the thermal strain in the stress
analysis of the engine (``engine/reference/thermal_strain.py``,
``solve_stage``, ``beam.update``, the stages). Against:

* **the condition of D3, law by law** (rule 8): two starts and two strain
  increments with the same trial stress sigma + D d_eps give the same
  stress, the same state and the same mode, elastic and plastic, in plane
  strain and in axisymmetry, in every law admitted; Duncan-Chang does not
  (why it is refused);
* **closed forms** (spec 030, plan): the clamped block, sigma =
  -E alpha dT / (1 - 2 nu) (Jaeger, Cook and Zimmerman 2007, Eq. 7.128); the
  free column, (1 + nu) alpha dT in plane strain with sigma_zz = -E alpha dT
  (Zienkiewicz and Taylor 2000, Eq. 4.28; Timoshenko and Goodier, §135
  (b)), alpha dT with no stress in axisymmetry (ZT Eq. 5.8); in T3, T6, Q4
  and Q8; the apex of Mohr-Coulomb (c cot phi) and of Hoek-Brown
  (s sigma_ci / m_b) of a clamped block that cools, in the reference and
  in Rust; the clamped beam, N = -E' A (1 + nu) alpha dT, and the free one;
* **identities**: the stages take the totals less those of the stage
  before, and an element that enters is born with no thermal strain; cut
  and automatic increments end where one does; without a thermal strain,
  the same bits; a dynamic stage with one is refused.

Mutations (v0.0.134, by script, each makes a test fail): (1) the shift with
its sign changed; (2) the shift without its zz component; (3) the iteration
0 of an increment not seeing the beams' thermal load; (4) the share of the
increment taken as lambda_n+1 and not d_lambda; (5) the beam's 1 + nu left
out; (6) the totals of the stage before taken at a point whose element was
not active; (7) the beams' share not given to their updates.
"""
from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np

from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import interface
from ogr_fem2d.engine import mesh_structured as ms
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import anisotropic as an
from ogr_fem2d.engine.reference import beam as bm
from ogr_fem2d.engine.reference import drucker_prager as dp
from ogr_fem2d.engine.reference import duncan_chang as dc
from ogr_fem2d.engine.reference import hoek_brown as hb
from ogr_fem2d.engine.reference import joint as jt
from ogr_fem2d.engine.reference import jointed_rock as jr
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference import power_curve as pcv
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference import strain_hardening as sh
from ogr_fem2d.engine.reference import thermal_strain as tsx
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.engine.reference.laws import state_width

E, NU, ALPHA = 1.0e5, 0.3, 1.0e-5
R = math.radians


# ------------------------------------------------------------------ helpers
def compact(mesh):
    """The mesh with only the nodes its elements use (the Q8 of
    ``rectangle`` leaves the centre of every cell), and its sides."""
    used = sorted({n for e in mesh.elements for n in e})
    new = {n: k for k, n in enumerate(used)}
    nodes = [mesh.nodes[n] for n in used]
    elements = [tuple(new[n] for n in e) for e in mesh.elements]
    boundary = {k: [new[n] for n in v if n in new] for k, v in mesh.boundary.items()}
    return nodes, elements, boundary


def block(npe, analysis_kind=em.PLANE_STRAIN, x0=0.0, nx=2, ny=2, w=1.0, h=1.0):
    return compact(ms.rectangle([x0 + w * i / nx for i in range(nx + 1)],
                                [h * j / ny for j in range(ny + 1)], npe))


def engine(nodes, elements, law, stages, analysis_kind=em.PLANE_STRAIN, weight=0.0):
    return em.EngineModel(analysis_kind, tuple(nodes), tuple(elements),
                          (em.Material(law, weight),), (0,) * len(elements), tuple(stages))


def per_element(npe, kind=em.PLANE_STRAIN):
    return em.POINTS_PER_ELEMENT[(npe, kind)]


def stage(elements, restraints, strain=None, n_points=0, **kw):
    totals = None if strain is None else tuple([float(strain)] * n_points)
    return em.Stage(active=(True,) * len(elements), restraints=tuple(restraints),
                    thermal_strains=totals, tolerance=1e-10, **kw)


def clamped(nodes, boundary):
    on = sorted({n for side in boundary.values() for n in side})
    return [em.Restraint(n, True, True) for n in on]


def free_column(nodes, boundary, hold_x=True):
    """The base held vertically, its left corner horizontally too (not in
    axisymmetry: a ring has no rigid motion along r)."""
    out = [em.Restraint(n, False, True) for n in boundary["bottom"]]
    if not hold_x:
        return out
    left = min(boundary["bottom"], key=lambda n: nodes[n][0])
    return out + [em.Restraint(left, True, True)]


def close(a, b, scale, rel=1e-9):
    assert abs(a - b) <= rel * scale, (a, b, scale)


# --------------------------------------------------- T1: the same predictor
def laws_admitted():
    family = jr.Family(R(30.0), jt.JointLaw(1e8, 1e7, jt.MOHR_COULOMB, 5.0, R(25.0), 0.0, 0.0))
    return {
        "elastic": Elastic(E, NU),
        "anisotropic": an.Anisotropic(3e4, 1e4, 2.5e4, 0.15, 0.3, 0.12, 6e3, R(20.0)),
        "mohr_coulomb": mc.MohrCoulomb(E, NU, 10.0, R(30.0), R(10.0)),
        "mohr_coulomb_tension": mc.MohrCoulomb(E, NU, 10.0, R(30.0), R(10.0), tension=2.0),
        "drucker_prager": dp.DruckerPrager(E, NU, 10.0, 0.5, 0.2),
        "hoek_brown": hb.HoekBrown(E, NU, 1000.0, 2.0, 0.01, 0.5, 1.0),
        "power_curve": pcv.PowerCurve(E, NU, 5.0, 0.8, 0.0, 0.5),
        "strain_hardening": sh.StrainHardening(E, NU, R(30.0), R(5.0), 10.0, 0.01, 0.02),
        "jointed_rock": jr.JointedRock.of(mc.MohrCoulomb(E, NU, 50.0, R(35.0), R(5.0)), [family]),
    }


def pad(strain):
    """A strain of three components (xx, yy, gamma) in the order of the stress."""
    return np.array([strain[0], strain[1], 0.0, strain[2]]) if len(strain) == 3 else np.array(strain)


def unpad(vec, n):
    return tuple(vec[[0, 1, 3]]) if n == 3 else tuple(vec)


def same_predictor(law, axisymmetric: bool, seed: int) -> float:
    """The largest difference, over a sweep of starts and increments, between
    the two pairs with the same trial stress, over the size of the stress."""
    rng = np.random.default_rng(seed)
    d = tsx.elastic_matrix(law)
    width = state_width([law])
    worst = 0.0
    n = 4 if axisymmetric else 3
    for scale in (1e-5, 1e-3, 1e-2):          # elastic, plastic, far plastic
        for _ in range(6):
            sa = rng.normal(0.0, 5.0, 4) - 50.0
            ea = rng.normal(0.0, scale, n)
            eb = rng.normal(0.0, scale, n)
            sb = sa + d @ (pad(ea) - pad(eb))
            # the hardening-softening law with its state started (its mark;
            # spec 024, D8): an unmarked one starts from the start stress
            state = ((0.01, 1.0, 0.0, 0.0) if isinstance(law, sh.StrainHardening)
                     else (0.0,) * width)
            a = law.integrate(tuple(sa), state, tuple(ea))
            b = law.integrate(tuple(sb), state, tuple(eb))
            size = max(1.0, float(np.max(np.abs(a.stress))))
            worst = max(worst, float(np.max(np.abs(np.subtract(a.stress, b.stress)))) / size,
                        float(np.max(np.abs(np.subtract(a.state, b.state)))) if width else 0.0)
            assert a.mode == b.mode
    return worst


class TestTheSamePredictor:
    def test_every_law_admitted(self):
        for name, law in laws_admitted().items():
            assert tsx.refusal(law) is None, name
            for axi in (False, True):
                if axi and isinstance(law, (dp.DruckerPrager, jr.JointedRock)):
                    continue          # plane strain only (008, D12; 025, D14)
                worst = same_predictor(law, axi, 7)
                assert worst < 1e-10, (name, axi, worst)

    def test_duncan_chang_does_not_and_is_refused(self):
        law = dc.DuncanChang(300.0, 600.0, 0.5, 0.9, 0.0, R(30.0), 100.0, 0.0, 0.3)
        assert "Duncan-Chang" in tsx.refusal(law)
        d = tsx.isotropic_matrix(1.0e4, 0.3)
        sa = np.array([-100.0, -150.0, -120.0, 5.0])
        ea, eb = (-1e-3, 2e-4, 1e-4), (0.0, 0.0, 0.0)
        sb = sa + d @ (pad(ea) - pad(eb))
        a = law.integrate(tuple(sa), (0.0,) * state_width([law]), ea)
        b = law.integrate(tuple(sb), (0.0,) * state_width([law]), eb)
        assert np.max(np.abs(np.subtract(a.stress, b.stress))) > 1e-3
        try:
            tsx.stress_shift([law], [1e-4])
        except ValueError as err:
            assert "D4" in str(err)
        else:
            raise AssertionError("a refused law took a thermal strain")

    def test_an_unstarted_hardening_softening_law_is_refused(self):
        nodes, elements, boundary = block(6)
        law = sh.StrainHardening(E, NU, R(30.0), R(5.0), 10.0, 0.01, 0.02)
        model = solver.Model(nodes, elements, [law] * len(elements),
                             frozenset(2 * n + c for n in boundary["bottom"] for c in (0, 1)))
        npts = len(elements) * per_element(6)
        try:
            solver.solve_stage(model, [(-50.0, -50.0, -50.0, 0.0)] * npts,
                               [0.0] * (2 * len(nodes)), 1, 1e-8, 10,
                               thermal_strain=[1e-4] * npts)
        except ValueError as err:
            assert "not started" in str(err) and "D4" in str(err)
        else:
            raise AssertionError("an unstarted law took a thermal strain")

    def test_the_shift_is_the_clamped_stress(self):
        s = tsx.stress_shift([Elastic(E, NU), Elastic(E, NU)], [ALPHA * 10.0, 0.0])
        expected = E * ALPHA * 10.0 / (1.0 - 2.0 * NU)
        assert np.allclose(s[0], [expected, expected, expected, 0.0], rtol=1e-14)
        assert not s[1].any()


# ------------------------------------------- T2 and T3: through the stages
class TestTheClampedBlockAndTheFreeColumn:
    DT = 40.0

    def _run(self, npe, kind, how, law=None, variant=solver.REFERENCE, **kw):
        nodes, elements, boundary = block(npe, kind, x0=1.0 if kind == em.AXISYMMETRIC else 0.0)
        npts = len(elements) * per_element(npe, kind)
        held = (clamped(nodes, boundary) if how == "clamped"
                else free_column(nodes, boundary, kind == em.PLANE_STRAIN))
        stages = [stage(elements, held, 0.0, npts),
                  stage(elements, held, ALPHA * self.DT, npts, **kw)]
        out = analysis.run(engine(nodes, elements, law or Elastic(E, NU), stages, kind), variant)
        return nodes, out

    def test_the_clamped_block(self):
        expected = -E * ALPHA * self.DT / (1.0 - 2.0 * NU)
        for kind in (em.PLANE_STRAIN, em.AXISYMMETRIC):
            for npe in (3, 6, 4, 8):
                _nodes, out = self._run(npe, kind, "clamped")
                for s in out[1].stresses:
                    for k in range(3):
                        close(s[k], expected, abs(expected), 1e-10)
                    close(s[3], 0.0, abs(expected), 1e-10)

    def test_the_free_column(self):
        for kind in (em.PLANE_STRAIN, em.AXISYMMETRIC):
            stretch = (1.0 + NU) * ALPHA * self.DT if kind == em.PLANE_STRAIN else ALPHA * self.DT
            szz = -E * ALPHA * self.DT if kind == em.PLANE_STRAIN else 0.0
            for npe in (3, 6, 4, 8):
                nodes, out = self._run(npe, kind, "free")
                u = out[1].displacement
                x0 = min(x for x, _y in nodes)
                for n, (x, y) in enumerate(nodes):
                    close(u[2 * n], stretch * (x - (0.0 if kind == em.AXISYMMETRIC else x0)),
                          stretch, 1e-10)
                    close(u[2 * n + 1], stretch * y, stretch, 1e-10)
                for s in out[1].stresses:
                    for k, v in enumerate((0.0, 0.0, szz, 0.0)):
                        close(s[k], v, E * ALPHA * self.DT, 1e-10)
                # elastic: one correction, the iteration 0 already sees the load
                assert max(it for _step, it, _r in out[1].history) == 1, out[1].history

    def test_cut_and_automatic_increments_end_alike(self):
        _n, one = self._run(8, em.PLANE_STRAIN, "free", steps=1)
        _n, four = self._run(8, em.PLANE_STRAIN, "free", steps=4)
        _n, auto = self._run(8, em.PLANE_STRAIN, "free",
                             automatic=solver.Automatic(4.0, 0.3, 0.5))
        for other in (four, auto):
            assert np.allclose(other[1].displacement, one[1].displacement, rtol=0.0,
                               atol=1e-12 * max(map(abs, one[1].displacement)))

    def test_rust_takes_it_as_the_reference(self):
        law = mc.MohrCoulomb(E, NU, 100.0, R(30.0), R(30.0))
        a = self._run(8, em.PLANE_STRAIN, "free", law)[1]
        b = self._run(8, em.PLANE_STRAIN, "free", law, RUST)[1]
        assert np.allclose(a[1].displacement, b[1].displacement, rtol=1e-12, atol=1e-16)


class TestTheApexes:
    """A clamped block that cools: a hydrostatic trial in tension, returned to
    the apex of the law (the plan: c cot phi for Mohr-Coulomb, s sigma_ci /
    m_b for Hoek-Brown). In both variants, at their points (the shifted start
    and no strain: what solve_stage gives them in a clamped block); and a
    whole stage with no dof free, in both (the reference could not solve one
    until v0.0.138: an anomaly of before, reported in T2 and corrected with
    the owner's OK)."""
    COOL = -ALPHA * 200.0

    def _points(self, law, kind=em.PLANE_STRAIN):
        nodes, elements, _b = block(6, kind, x0=1.0 if kind == em.AXISYMMETRIC else 0.0,
                                    nx=1, ny=1)
        model = solver.Model(nodes, elements, [law] * len(elements), frozenset(), kind)
        points = solver.integration_points(model)
        g = solver.geometry(model, points)
        shift = tsx.stress_shift([law] * len(points), [self.COOL] * len(points))
        start = -shift                      # from nought, the whole stage at once
        zero = np.zeros((len(points), 4 if kind == em.AXISYMMETRIC else 3))
        width = state_width([law])
        states = np.zeros((len(points), width)) if width else None
        out = {}
        for variant in (solver.REFERENCE, RUST):
            prepared = variant.prepare(g)
            res = (prepared.integrate(start, zero, states) if width
                   else prepared.integrate(start, zero))
            out[variant.name] = np.asarray(res.stresses)
        return out

    def test_mohr_coulomb(self):
        c, phi = 10.0, R(30.0)
        apex = c / math.tan(phi)
        for kind in (em.PLANE_STRAIN, em.AXISYMMETRIC):
            for name, s in self._points(mc.MohrCoulomb(E, NU, c, phi, phi), kind).items():
                assert np.allclose(s[:, :3], apex, rtol=1e-10, atol=0.0), (name, kind, s[0])
                assert np.allclose(s[:, 3], 0.0, atol=1e-10 * apex), name

    def test_hoek_brown(self):
        sci, mb, s_ = 1000.0, 2.0, 0.01
        apex = s_ * sci / mb
        for kind in (em.PLANE_STRAIN, em.AXISYMMETRIC):
            for name, s in self._points(hb.HoekBrown(E, NU, sci, mb, s_, 0.5, 1.0), kind).items():
                assert np.allclose(s[:, :3], apex, rtol=1e-10, atol=0.0), (name, kind, s[0])

    def test_a_whole_stage_with_no_free_dof(self):
        nodes, elements, boundary = block(4, nx=1, ny=1)
        npts = len(elements) * per_element(4)
        held = clamped(nodes, boundary)
        assert len(held) == len(nodes)                    # nothing free
        c, phi = 10.0, R(30.0)
        stages = [stage(elements, held, 0.0, npts), stage(elements, held, self.COOL, npts, steps=5)]
        for variant in (solver.REFERENCE, RUST):
            out = analysis.run(engine(nodes, elements, mc.MohrCoulomb(E, NU, c, phi, phi),
                                      stages), variant)[1]
            for s in out.stresses:
                for k in range(3):
                    close(s[k], c / math.tan(phi), 17.0, 1e-10)
            assert all(out.plastic), variant.name

    def test_plastic_flow_in_both_variants(self):
        """A column held on its sides and its base, free on top, heated past
        the strength of its Mohr-Coulomb: it flows up; Rust and the reference
        alike."""
        nodes, elements, boundary = block(8, nx=2, ny=4, h=2.0)
        npts = len(elements) * per_element(8)
        held = ([em.Restraint(n, False, True) for n in boundary["bottom"]]
                + [em.Restraint(n, True, False) for n in boundary["left"] + boundary["right"]])
        law = mc.MohrCoulomb(E, NU, 5.0, R(30.0), R(10.0))
        stages = [stage(elements, held, 0.0, npts), stage(elements, held, ALPHA * 100.0, npts,
                                                          steps=10)]
        a, b = (analysis.run(engine(nodes, elements, law, stages), v)[1]
                for v in (solver.REFERENCE, RUST))
        assert any(a.plastic)
        top = max(range(len(nodes)), key=lambda n: nodes[n][1])
        assert a.displacement[2 * top + 1] > 2.0 * (1.0 + NU) * ALPHA * 100.0   # flows up
        assert np.allclose(a.displacement, b.displacement, rtol=1e-9,
                           atol=1e-12 * max(map(abs, a.displacement)))

    def test_nothing_happens_without_it(self):
        """None and all nought: the same bits."""
        nodes, elements, boundary = block(6)
        held = free_column(nodes, boundary)
        loads = (em.NodalLoad(max(range(len(nodes)), key=lambda n: nodes[n][1]), 0.0, -5.0),)
        law = mc.MohrCoulomb(E, NU, 50.0, R(30.0), R(10.0))
        npts = len(elements) * per_element(6)
        runs = []
        for strain in (None, 0.0):
            stages = [stage(elements, held, strain, npts, nodal_loads=loads, steps=5)]
            runs.append(analysis.run(engine(nodes, elements, law, stages))[0])
        assert runs[0].displacement == runs[1].displacement
        assert runs[0].stresses == runs[1].stresses


class TestTheStages:
    def test_totals_and_the_element_that_enters(self):
        """Two columns apart, the right one entering in stage 2: with totals
        that rise in stages 2 and 3, the left one stretches with the totals
        since stage 1, the right one only with stage 3's increment (its total
        of stage 2 is nought: it is born then, D7)."""
        a_nodes, a_el, _b = compact(ms.rectangle([0.0, 1.0], [0.0, 1.0], 4))
        b_nodes, b_el, _b = compact(ms.rectangle([2.0, 3.0], [0.0, 1.0], 4))
        k = len(a_nodes)
        nodes = a_nodes + b_nodes
        elements = a_el + [tuple(n + k for n in e) for e in b_el]
        left, right = range(len(a_el)), range(len(a_el), len(elements))
        ppe = per_element(4)
        npts = len(elements) * ppe
        held = [em.Restraint(n, x in (0.0, 2.0), True)
                for n, (x, y) in enumerate(nodes) if y == 0.0]
        e2, e3 = 1e-3, 3e-3

        def totals(v_left, v_right):
            out = [0.0] * npts
            for e in left:
                out[e * ppe:(e + 1) * ppe] = [v_left] * ppe
            for e in right:
                out[e * ppe:(e + 1) * ppe] = [v_right] * ppe
            return tuple(out)
        act1 = tuple(e in left for e in range(len(elements)))
        act2 = (True,) * len(elements)
        held1 = tuple(r for r in held if r.node < k)
        # the right column, not active in stage 1, with a total there that must
        # not count (only the points active in both stages take the difference)
        stages = [em.Stage(active=act1, restraints=held1, thermal_strains=totals(0.0, 5e-3),
                           tolerance=1e-10),
                  em.Stage(active=act2, restraints=tuple(held), thermal_strains=totals(e2, 0.0),
                           tolerance=1e-10),
                  em.Stage(active=act2, restraints=tuple(held),
                           thermal_strains=totals(e3, e3 - e2), tolerance=1e-10)]
        m = em.EngineModel(em.PLANE_STRAIN, tuple(nodes), tuple(elements),
                           (em.Material(Elastic(E, 0.0)),), (0,) * len(elements), tuple(stages))
        out = analysis.run(m)
        top_left = next(n for n, xy in enumerate(nodes) if xy == (0.0, 1.0))
        top_right = next(n for n, xy in enumerate(nodes) if xy == (2.0, 1.0))
        close(out[1].displacement[2 * top_left + 1], e2, e3, 1e-10)
        close(out[2].displacement[2 * top_left + 1], e3, e3, 1e-10)
        close(out[1].displacement[2 * top_right + 1], 0.0, e3, 1e-10)
        close(out[2].displacement[2 * top_right + 1], e3 - e2, e3, 1e-10)

    def test_a_dynamic_stage_refuses_it(self):
        model = solver.Model([(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)], [(0, 1, 2)],
                             [Elastic(E, NU)], frozenset({0, 1, 3}))
        dyn = SimpleNamespace(motions=(), ties=(), tie=lambda n: np.arange(n))
        try:
            solver.solve_stage(model, [(0.0,) * 4], [0.0] * 6, 1, 1e-8, 10, dynamics=dyn,
                               thermal_strain=[1e-4])
        except ValueError as err:
            assert "D11" in str(err)
        else:
            raise AssertionError("a dynamic stage took a thermal strain")

    def test_the_engine_checks_its_input(self):
        nodes, elements, boundary = block(3)
        bad = em.Stage(active=(True,) * len(elements), restraints=tuple(clamped(nodes, boundary)),
                       thermal_strains=(0.0,))
        found = em.problems(engine(nodes, elements, Elastic(E, NU), [bad]))
        assert any(p.rule == "thermal_strain" for p in found)


class TestTheBeams:
    """Beams alone (case 026's way), Euler-Bernoulli: clamped at both ends, N
    = -E' A (1 + nu) alpha dT and no displacement; free at one end, the
    stretch (1 + nu) alpha dT L along it, and no force."""

    def _run(self, held_end: bool, nu: float):
        comp = bm.Component(2.0e8, nu, thickness=0.1)
        sec = bm.Section((comp,))
        ne, length, eps = 4, 10.0, 5e-5 * 40.0
        nodes = tuple((0.0, length * k / ne) for k in range(ne + 1))
        beams = tuple(em.Beam((k, k + 1), (k, k + 1), 0) for k in range(ne))
        restraints = [em.Restraint(0, True, True)]
        rot = [0]
        if held_end:
            restraints.append(em.Restraint(ne, True, True))
            rot.append(ne)
        npt = len(bm.point_functions(2, bm.EULER_BERNOULLI))
        stages = [em.Stage(active=(), restraints=tuple(restraints), rotation_restraints=tuple(rot),
                           beam_thermal_strains=tuple((0.0,) * npt for _ in beams),
                           tolerance=1e-10),
                  em.Stage(active=(), restraints=tuple(restraints), rotation_restraints=tuple(rot),
                           beam_thermal_strains=tuple((eps,) * npt for _ in beams),
                           tolerance=1e-10)]
        m = em.EngineModel(em.PLANE_STRAIN, nodes, (), (), (), tuple(stages), None, (sec,), beams)
        return analysis.run(m)[1], comp, eps, length, ne

    def test_clamped(self):
        for nu in (0.0, 0.25):
            out, comp, eps, _l, _ne = self._run(True, nu)
            n_expected = -comp.modulus * comp.a * (1.0 + nu) * eps
            for f in out.beam_forces:
                for _s, n, moment, _q, _y in f.points:
                    close(n, n_expected, abs(n_expected), 1e-10)
                    close(moment, 0.0, abs(n_expected), 1e-10)
            assert max(map(abs, out.displacement)) < 1e-12

    def test_free(self):
        for nu in (0.0, 0.25):
            out, comp, eps, length, ne = self._run(False, nu)
            close(out.displacement[2 * ne + 1], (1.0 + nu) * eps * length,
                  eps * length, 1e-10)
            close(out.displacement[2 * ne], 0.0, eps * length, 1e-10)
            for f in out.beam_forces:
                for _s, n, _m, _q, _y in f.points:
                    close(n, 0.0, comp.modulus * comp.a * eps, 1e-10)
            # elastic: one correction, the iteration 0 already sees the load
            assert max(it for _step, it, _r in out.history) == 1, out.history
