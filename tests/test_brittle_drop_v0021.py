# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.21 (spec 008, D5 bis; T9) — the brittle drop to residual as the SOLVER
does it: the marks frozen inside the iterations of an increment, the
unmarked points that end it yielding marked all together, and the same
increment solved again (ogr_fem2d/engine/reference/solver.py, "The brittle
drop"). The law's part (it reads the mark, never writes it) is in
tests/test_mc_residual_v0018.py and tests/test_hoek_brown_v0019.py; the
validation against the closed form, in the case 011
(tests/test_case_011_v0021.py).

Invariants protected:

* **a homogeneous test** (an identity: the solver must give what the law
  gives at one point). A patch whose boundary follows a uniform strain,
  from a hydrostatic stress: below the peak nothing is marked and no
  increment is repeated; past it, EVERY point is marked in the same
  increment, which is repeated once; every stress ends on the residual
  surface, the same at every point, and it is the residual law integrated
  from the stress that increment started with (the drop); the stress at the
  end does not depend on the number of steps (the returns of Mohr-Coulomb
  are exact on a straight strain path with fixed principal axes); the
  reference and Rust agree;
* **the increment that is kept is admissible**, in the hole with axial
  symmetry imposed and in a quarter ring: every unmarked point of the
  brittle law is elastic (inside its peak surface), every marked one
  carries RESIDUAL, a plastic point is a marked one;
* **with axial symmetry imposed the marks do not depend on the steps**: the
  strip of tests/_brittle_hole.py ends with the same marks with 3, 20 and 80
  steps, and they bracket the plastic radius of the closed form (Park and
  Kim 2006) within one element. (Before D5 bis the front ended up to 5 %
  beyond it, by the mesh and the steps: changelog v0.0.18, T9. It is so on
  this mesh and on those of cases 011 and 012, not on every mesh: on very
  fine ones the front moves by one cell with the steps, changelog
  v0.0.22.);
* **a law that is not brittle is never repeated**: the perfectly plastic
  Mohr-Coulomb and the brittle one with residual equal to peak give the
  same stresses, and the first has no repeats;
* **the marks only grow**, and a stage that starts with marks keeps them;
* **Rust is the reference**: marks, modes, repeats and stresses;
* **the result says it** (rule 12, and rule 2): a material with residual
  values is reported with the result as a brittle drop with which the
  result depends on the mesh, for Mohr-Coulomb and for Hoek-Brown, and the
  sentence has its Spanish; a material without them says nothing of it.

Mutations (v0.0.21): the increment not repeated (the marks set and kept
with the peak stresses); no mark set; one point marked per repeat instead
of all; the law writing the mark inside the iterations (D5 as it was);
``brittle`` false for the law; Rust dropping inside the law.
"""
from __future__ import annotations

import math

import numpy as np

import _brittle_hole as bh
import _hole
import _models
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.mesh_structured import rectangle
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.laws import RESIDUAL, SHEAR
from ogr_fem2d.gui.i18n.es_report import ES
from ogr_fem2d.model import model as md
from ogr_fem2d.model import translate

E, NU = 1000.0, 0.25
BRITTLE = mc.MohrCoulomb(E, NU, 1.0, math.radians(30.0), math.radians(10.0),
                         residual_cohesion=0.2, residual_phi=math.radians(25.0))
START = (-2.0, -2.0, -2.0, 0.0)             # hydrostatic, inside both surfaces
STRAIN = (2e-4, -2e-4)                      # (eps_x, eps_y) per unit of k; no shear


def _on(law, stress) -> float:
    """Phi of the main plane at the principal stresses of ``stress``."""
    hi, lo, _ = mc.principal_in_plane(stress[0], stress[1], stress[3])
    s = sorted((hi, lo, stress[2]), reverse=True)
    return mc.yield_function(law, s[0], s[2])


def _first_yield() -> float:
    """k at which the peak surface is reached on the path k * STRAIN from
    START: Phi is linear in k while elastic."""
    def phi(k):
        u = mc.update(BRITTLE.peak(), START, (k * STRAIN[0], k * STRAIN[1], 0.0))
        assert u.region == "elastic"
        return _on(BRITTLE.peak(), u.stress)
    return -phi(0.0) / (phi(1.0) - phi(0.0))


class _Patch:
    """A square of 2 x 2 cells of six-node triangles whose boundary nodes
    follow u = eps_x x, v = eps_y y; its interior nodes are free."""

    def __init__(self, law=BRITTLE):
        self.mesh = rectangle([0.0, 0.5, 1.0], [0.0, 0.5, 1.0], 6, "alternate")
        self.edge = sorted({n for side in self.mesh.boundary.values() for n in side})
        self.model = solver.Model(self.mesh.nodes, self.mesh.elements,
                                  [law] * len(self.mesh.elements), frozenset())
        self.n = len(solver.integration_points(self.model))

    def run(self, k, steps, variant, start=START, states=None):
        imposed = {}
        for n in self.edge:
            x, y = self.mesh.nodes[n]
            imposed[2 * n], imposed[2 * n + 1] = k * STRAIN[0] * x, k * STRAIN[1] * y
        return solver.solve_stage(self.model, [start] * self.n, [0.0] * (2 * len(self.mesh.nodes)),
                                  steps, 1e-10, 25, 0, variant, imposed=imposed,
                                  initial_states=states)


def _dropped(k, steps):
    """The law at ONE point on the path of the patch: unmarked until the
    increment in which it yields, which is integrated again marked."""
    stress, state = START, (0.0,)
    eps = (k * STRAIN[0] / steps, k * STRAIN[1] / steps, 0.0)
    for _ in range(steps):
        u = BRITTLE.integrate(stress, state, eps)
        if u.mode and not state[0]:
            state = (1.0,)
            u = BRITTLE.integrate(stress, state, eps)
        stress = u.stress
    return stress, state


class TestAHomogeneousTest:
    def test_below_the_peak_nothing_is_marked_or_repeated(self):
        k_yield = _first_yield()
        assert 8.0 < k_yield < 16.0, k_yield
        for variant in (solver.REFERENCE, RUST):
            r = _Patch().run(8.0, 2, variant)
            assert r.repeats == 0 and set(r.modes) == {0}
            assert all(s == (0.0,) for s in r.states)
            assert all(_on(BRITTLE.peak(), s) < 0.0 for s in r.stresses)

    def test_past_the_peak_every_point_drops_in_the_same_increment(self):
        for variant in (solver.REFERENCE, RUST):
            for steps in (4, 8):
                r = _Patch().run(16.0, steps, variant)
                assert r.repeats == 1, (variant.name, steps, r.repeats)
                assert all(s == (1.0,) for s in r.states)
                assert set(r.modes) == {SHEAR | RESIDUAL}
                expected, state = _dropped(16.0, steps)
                assert state == (1.0,)
                for s in r.stresses:
                    assert abs(_on(BRITTLE.residual(), s)) < 1e-9
                    assert np.allclose(s, expected, rtol=0.0, atol=1e-7), (variant.name, steps, s)

    def test_the_end_does_not_depend_on_the_steps(self):
        a, b = _Patch().run(16.0, 4, RUST), _Patch().run(16.0, 8, RUST)
        assert np.allclose(a.stresses, b.stresses, rtol=0.0, atol=1e-7)
        # and it is far from the peak surface: the drop is not a detail
        assert _on(BRITTLE.peak(), a.stresses[0]) < -1.0

    def test_a_law_that_is_not_brittle_is_never_repeated(self):
        perfect = mc.MohrCoulomb(E, NU, 1.0, math.radians(30.0), math.radians(10.0))
        same = mc.MohrCoulomb(E, NU, 1.0, math.radians(30.0), math.radians(10.0),
                              residual_cohesion=1.0, residual_phi=math.radians(30.0))
        assert not perfect.brittle and same.brittle and BRITTLE.brittle
        a, b = _Patch(perfect).run(16.0, 4, RUST), _Patch(same).run(16.0, 4, RUST)
        assert a.repeats == 0 and b.repeats == 1
        assert np.allclose(a.stresses, b.stresses, rtol=0.0, atol=1e-9)
        assert all(abs(_on(perfect, s)) < 1e-9 for s in a.stresses)

    def test_the_marks_a_stage_starts_with_are_kept(self):
        patch = _Patch()
        marks = [[1.0] if i % 2 else [0.0] for i in range(patch.n)]
        r = patch.run(1.0, 2, RUST, states=marks)          # a small, elastic stage
        assert r.repeats == 0
        assert [s[0] for s in r.states] == [m[0] for m in marks]


class TestTheIncrementKeptIsAdmissible:
    def _check(self, result):
        marked = [bool(s[0]) for s in result.states]
        assert any(marked) and not all(marked)
        assert marked == [bool(m & RESIDUAL) for m in result.modes]
        # an unmarked point of the brittle law is inside its peak surface
        assert all(m == 0 for m, mk in zip(result.modes, marked) if not mk)
        assert all(mk for mk, p in zip(marked, result.plastic) if p)
        assert result.repeats > 0

    def test_in_the_hole_with_axial_symmetry_imposed(self):
        case = bh.Case("011")
        for variant in (solver.REFERENCE, RUST):
            _radii, _mesh, result = bh.solve(case, 8, 1.69, variant)
            self._check(result)

    def test_in_a_quarter_ring_and_rust_is_the_reference(self):
        closed = _hole.closed
        law = mc.MohrCoulomb(closed.E, closed.NU, closed.COH, closed.PHI, closed.PHI,
                             residual_cohesion=0.5 * closed.COH, residual_phi=closed.PHI)
        mesh, m = _hole.model(21.0, 4, 2, 1.5, law)
        n = 3 * len(mesh.elements)
        out = [solver.solve_stage(m, [_hole.FIELD] * n, [0.0] * (2 * len(mesh.nodes)), 10, 1e-10,
                                  25, 4, variant) for variant in (solver.REFERENCE, RUST)]
        for result in out:
            self._check(result)
        ref, rust = out
        assert rust.states == ref.states and rust.modes == ref.modes
        assert rust.repeats == ref.repeats
        assert np.allclose(rust.stresses, ref.stresses, rtol=1e-10, atol=1e-10 * closed.P0)


class TestWithAxialSymmetryTheMarksDoNotDependOnTheSteps:
    def test_the_same_marks_with_3_20_and_80_steps(self):
        case = bh.Case("011")
        c = case.reference["c"]
        marks = []
        for steps in (3, 20, 80):
            radii, mesh, result = bh.solve(case, 16, 1.3, RUST, steps)
            out = bh.compare(case, radii, mesh, result)
            # the marks bracket the plastic radius of the closed form within
            # one element (the comparison of the case)
            assert out["c_ok"], (steps, out["marked_far"], out["unmarked_near"], c)
            marks.append(result.states)
        assert marks[0] == marks[1] == marks[2]

    def test_rust_is_the_reference_on_the_strip(self):
        case = bh.Case("011")
        ref = bh.solve(case, 8, 1.69, solver.REFERENCE, 5)[2]
        rust = bh.solve(case, 8, 1.69, RUST, 5)[2]
        assert rust.states == ref.states and rust.modes == ref.modes
        assert rust.repeats == ref.repeats and ref.repeats > 0
        assert np.allclose(rust.stresses, ref.stresses, rtol=1e-10, atol=1e-10 * case.data["q"])
        assert np.allclose(rust.displacement, ref.displacement, rtol=1e-9, atol=1e-13)


class TestTheResultSaysIt:
    def _whys(self, **values):
        from dataclasses import replace
        m = _models.tunnel()
        material = replace(m.materials[0], **values)
        return {what: why for what, _value, why in translate.law_values(material)}

    def test_a_brittle_material_says_the_result_depends_on_the_mesh(self):
        brittle = [
            dict(law=md.MOHR_COULOMB, cohesion=50.0, phi=30.0, psi=5.0,
                 residual_cohesion=10.0, residual_phi=28.0),
            dict(law=md.HOEK_BROWN, sigma_ci=50000.0, mb=2.0, s=0.004, a=0.55, mg=1.0,
                 residual_mb=1.0, residual_s=0.001, residual_a=0.6),
        ]
        for values in brittle:
            why = self._whys(**values)["material 'rock': residual values"]
            assert "the result depends on the mesh" in why, why
            assert "depende de la malla" in ES[why]

    def test_a_material_without_residual_values_says_nothing_of_it(self):
        perfect = self._whys(law=md.MOHR_COULOMB, cohesion=50.0, phi=30.0, psi=5.0)
        assert "material 'rock': residual values" not in perfect
        assert not any("depends on the mesh" in why and "brittle" in why for why in perfect.values())
