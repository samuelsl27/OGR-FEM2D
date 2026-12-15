# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.22 (spec 008, T15; D5 bis, D12, D13) — case 012, the circular hole in an
elastic-brittle-plastic Hoek-Brown medium (ficha VER-STR-03), against the
closed form of Hoek and Brown (1980) on the finite ring, with the model its
esperado.json fixes: the strip in axisymmetry of case 011 (tests/_brittle_
hole.py), on the mesh the owner fixed after its study (128 elements); and
Hoek-Brown in axisymmetry, opened to a model by this case (D12).

Invariants protected:

* **the closed form is the one transcribed** (comprobaciones/hueco_fragil.
  py; Hoek and Brown 1980, Eqs. 92-106, in the notation of Park and Kim
  2006, Eqs. 3-4 and 8-12): the radial stress of the broken zone satisfies
  the equilibrium on the residual criterion (an integration apart); the
  radius of the infinite medium is where it reaches the pressure at which
  the elastic stresses meet the peak criterion; the finite ring tends to the
  infinite medium; sigma_r is continuous at c and sigma_theta jumps from the
  residual surface to the peak one; the control values of the ficha (c =
  2.17 m, sigma_r(c) = 7.73 MPa, sigma_theta from 52.3 to 27.4 MPa at c and
  0.316 MPa at the wall, in the infinite medium) and the numbers of
  esperado.json are those it gives;
* **the model is the case**: axisymmetry, the strip of the case's mesh, v
  held at every node and u at r = b, the stage settings of the case;
* **the case passes**: sigma_r and sigma_theta at every integration point
  farther from c than the radial length of its element within the 2 % of
  the case, relative to q; the marks bracket c within one element, and
  marks that ended two cells farther or three nearer would not; the same
  marks and the same error with 3, 20 and 40 steps (its study of the
  steps);
* **the mesh study, as the case tells it**: on the family of 8 to 256
  elements the marks bracket c in every mesh; 8 and 16 are outside the
  tolerance, 32 inside, 64 outside (the finding: the error does not go down
  from 32 to 64), 128 and 256 inside; the mesh of the case is the first
  from which it and every finer one are inside;
* **why**: the front of the model is an edge of the mesh's cells (the marks
  end where a cell ends, in every mesh), so it is where the edges fall and
  not at c, and the stresses outside follow it. With the edges moved (other
  gradings with the same number of elements) the mesh of the case stays
  inside the tolerance, and that of 64 elements does not: 128 is not inside
  by where its edges happen to fall;
* **Hoek-Brown in axisymmetry is open to a model** (D12 as amended with this
  case): the engine's input accepts it with six-node triangles and refuses
  it with three-node ones; Drucker-Prager in axisymmetry is still refused,
  by the input and, behind it, by the law and by its point in Rust;
  the case given as an engine model is solved to the result of the strip;
  a spherical cavity (r and z both in play) gives the same in the reference
  and in Rust; and a model of the user in axisymmetry with a Hoek-Brown
  material reaches the engine and is solved, where with Drucker-Prager it
  is refused by name.

Mutations (v0.0.22): the refusal of Hoek-Brown in axisymmetry put back in
engine/model.py; Hoek-Brown accepted with three-node triangles; Drucker-
Prager accepted in axisymmetry; the mesh of the case set to that of 64
elements, and to that of 32; the band left out of the comparison of the
stresses, of two cells; the marks not compared with c. And those of the
point function of Rust, divided in this version (rust/src/lib.rs): the mark
not read; written always; the residual law without its bit, or with the
peak cohesion; the Hoek-Brown residual with the peak values; Drucker-Prager
in axisymmetry taken as Mohr-Coulomb; Hoek-Brown in axisymmetry taken as
Mohr-Coulomb; the apex of Hoek-Brown not a tension mode; Drucker-Prager in
plane strain taken as Hoek-Brown.
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import math
from dataclasses import replace

import numpy as np
from scipy.integrate import solve_ivp

import _brittle_hole as bh
import _cases_model as cm
import _sphere
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import initial_stress as ini
from ogr_fem2d.engine import interface
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import drucker_prager as dp
from ogr_fem2d.engine.reference import hoek_brown as hb
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.quadrature import AXISYMMETRIC
from ogr_fem2d.model import model as md
from ogr_fem2d.model import ogr_file, translate
from test_numpy_variant_v001 import _geometry

closed = bh.closed

#: the family of the study (esperado.json, "estudios"): n_radial and growth
FAMILY = tuple((8 * 2 ** k, 1.69 ** (1.0 / 2 ** k)) for k in range(6))


def _tolerance(case, magnitude) -> float:
    return next(c["tolerancia_relativa"] for c in case.case["comparaciones"]
                if c["magnitud"] == magnitude)


def _measured(case, n_radial, growth, steps=None):
    radii, mesh, result = bh.solve(case, n_radial, growth, RUST, steps)
    return radii, result, bh.compare(case, radii, mesh, result)


class TestTheClosedForm:
    def test_equilibrium_the_criterion_and_the_radius(self):
        hole = bh.Case("012").hole

        def slope(r, y):
            # d sigma_r / dr = (sigma_theta - sigma_r) / r on the residual criterion
            return [math.sqrt(hole.m_r * hole.sigma_c * y[0] + hole.s_r * hole.sigma_c ** 2) / r]

        sol = solve_ivp(slope, (hole.a, 3.0), [0.0], rtol=1e-12, atol=1e-14, dense_output=True)
        for r in (1.2, 1.7, 2.1, 3.0):
            s_r, s_t = closed.plastic_stress(hole, r)
            assert math.isclose(s_r, sol.sol(r)[0], rel_tol=1e-9)
            assert math.isclose(s_t, s_r + slope(r, [s_r])[0] * r, rel_tol=1e-12)
        # the elastic stresses of the infinite medium, sigma_theta = 2 p_o - sigma_r, on
        # the peak criterion; and the radius where the broken zone reaches that pressure
        p_cr = closed.p1y(hole)
        assert math.isclose(closed.peak_theta(hole, p_cr), 2.0 * hole.p0 - p_cr, rel_tol=1e-12)
        c_inf = closed.radius_infinite(hole)
        assert math.isclose(closed.plastic_stress(hole, c_inf)[0], p_cr, rel_tol=1e-12)
        gaps = [abs(closed.finite(hole, b)["c"] / c_inf - 1.0) for b in (20.0, 200.0, 2000.0)]
        assert gaps[0] > gaps[1] > gaps[2] and gaps[2] < 1e-5, gaps

    def test_the_control_values_of_the_ficha(self):
        hole = bh.Case("012").hole
        c_inf, p_cr = closed.radius_infinite(hole), closed.p1y(hole)
        assert round(c_inf, 2) == 2.17 and round(p_cr, 2) == 7.73
        assert round(closed.peak_theta(hole, p_cr), 1) == 52.3
        assert round(closed.plastic_stress(hole, c_inf)[1], 1) == 27.4
        assert round(closed.plastic_stress(hole, hole.a)[1], 3) == 0.316

    def test_the_jump_and_the_numbers_of_the_case(self):
        case = bh.Case("012")
        hole, ref, expected = case.hole, case.reference, case.case["valor_esperado"]
        c = ref["c"]
        inner, outer = ref["stress"](c * (1 - 1e-12)), ref["stress"](c * (1 + 1e-12))
        assert math.isclose(inner[0], outer[0], rel_tol=1e-9)             # sigma_r continuous
        residual = replace(hole, m=hole.m_r, s=hole.s_r)
        assert math.isclose(inner[1], closed.peak_theta(residual, inner[0]), rel_tol=1e-9)
        assert math.isclose(outer[1], closed.peak_theta(hole, outer[0]), rel_tol=1e-9)
        assert outer[1] - inner[1] > 0.8 * case.data["q"]                # the drop is large
        assert math.isclose(c, expected["c"], rel_tol=1e-12)
        assert math.isclose(ref["s_rc"], expected["sigma_r_c"], rel_tol=1e-12)
        assert math.isclose(outer[1], expected["sigma_theta_c_elastico"], rel_tol=1e-6)
        assert math.isclose(inner[1], expected["sigma_theta_c_plastico"], rel_tol=1e-6)
        assert math.isclose(closed.radius_infinite(hole), expected["c_infinito"], rel_tol=1e-12)


class TestTheModelIsTheCase:
    def test_the_strip_of_the_case(self):
        case = bh.Case("012")
        d, m = case.data, case.case["modelo"]
        assert m["analisis"] == "axisimetria"
        n_radial, growth = case.mesh()
        assert (n_radial, growth) == FAMILY[4] == (128, 1.69 ** 0.0625)
        assert isinstance(case.law, hb.HoekBrown) and case.law.brittle
        radii, mesh, model = bh.model(case.law, d["a"], d["b"], n_radial, growth)
        assert model.analysis == AXISYMMETRIC
        assert radii[0] == d["a"] and radii[-1] == d["b"] and len(radii) == n_radial + 1
        assert len(mesh.elements) == 2 * n_radial and all(len(e) == 6 for e in mesh.elements)
        assert all(2 * n + 1 in model.restrained for n in range(len(mesh.nodes)))
        outer = {n for n, (x, _y) in enumerate(mesh.nodes) if x == d["b"]}
        assert {dof // 2 for dof in model.restrained if dof % 2 == 0} == outer
        s, f = case.settings(), m["fase"]
        assert (s["steps"], s["tolerance"], s["max_iterations"], s["max_cuts"]) == (
            f["escalones"], f["tolerancia"], f["iteraciones_max"], f["particiones_max"])


class TestTheCase:
    @registro.caso("012-hueco-hoek-brown-fragil")
    def test_the_stresses_and_the_plastic_radius(self):
        case = bh.Case("012")
        _radii, result, out = _measured(case, *case.mesh())
        assert out["stress_error"] <= _tolerance(case, "tensiones"), out["stress_error"]
        assert out["c_ok"], (out["marked_far"], out["unmarked_near"], out["c"], out["h"])
        assert result.cuts == 0 and result.repeats > 0

    def test_the_comparison_of_c_has_teeth(self):
        # the same result with the marks ending two cells beyond the cell of c, or three
        # before it, does not bracket c
        case = bh.Case("012")
        radii, mesh, result = bh.solve(case, *case.mesh(), RUST)
        outer = next(k for k, r in enumerate(radii) if r > case.reference["c"])
        for edge in (radii[outer + 2], radii[outer - 3]):
            states = [(1.0,) if p.xy[0] < edge else (0.0,) for p in result.points]
            moved = replace(result, states=states)
            assert not bh.compare(case, radii, mesh, moved)["c_ok"], edge

    def test_the_steps_do_not_move_it(self):
        # the study of the steps of the case: the same marks, the same stresses
        case = bh.Case("012")
        runs = [_measured(case, *case.mesh(), steps=steps) for steps in (3, 20, 40)]
        marks = [[s[0] for s in result.states] for _radii, result, _out in runs]
        assert marks[0] == marks[1] == marks[2]
        errors = [out["stress_error"] for _radii, _result, out in runs]
        assert max(errors) - min(errors) < 1e-5, errors


class TestTheMeshStudy:
    def test_the_family_as_the_case_tells_it(self):
        case = bh.Case("012")
        tolerance = _tolerance(case, "tensiones")
        errors = []
        for n_radial, growth in FAMILY:
            radii, result, out = _measured(case, n_radial, growth)
            assert out["c_ok"], n_radial
            # the front is an edge of the mesh's cells: the marks end where a cell ends
            assert any(out["marked_far"] < edge < out["unmarked_near"] for edge in radii), n_radial
            errors.append(out["stress_error"])
        inside = [e <= tolerance for e in errors]
        assert inside == [False, False, True, False, True, True], errors
        # the finding: the error does not go down with every refinement
        assert errors[0] > errors[1] > errors[2] and errors[3] > errors[2], errors
        # the mesh of the case: the first from which it and every finer one are inside
        first = next(k for k in range(len(FAMILY)) if all(inside[k:]))
        assert FAMILY[first] == case.mesh()

    def test_128_is_not_inside_by_where_its_edges_fall(self):
        # other gradings with the same number of elements move the edges of the cells,
        # and with them the front: s is the exponent of the growth, 1 that of the family
        case = bh.Case("012")
        tolerance = _tolerance(case, "tensiones")

        def error(n_radial, s):
            k = math.log2(n_radial / 8)
            out = _measured(case, n_radial, 1.69 ** (s / 2 ** k))[2]
            assert out["c_ok"], (n_radial, s)
            return out["stress_error"]

        # the gradings of the sweep (comprobaciones/barrido_hueco_franja.py, --ns 40): the
        # four with the largest error with 128 elements, and one of those outside with 64
        # (c a quarter into its cell, which breaks: away from where it would not)
        sweep = np.linspace(0.80, 1.25, 40)
        fine = [error(128, float(s)) for s in sweep[[18, 28, 33, 35]]]
        assert max(fine) <= tolerance, fine
        assert max(fine) > 3.0 * error(128, 1.0)        # the edges do move the error
        assert error(64, float(sweep[17])) > tolerance


def _engine_strip(case, law=None, nodes_per_element=6) -> tuple:
    """The strip of the case as the engine's own input (engine/model.py)."""
    d = case.data
    radii, mesh = bh.strip(d["a"], d["b"], *case.mesh())
    elements = tuple(tuple(e[:nodes_per_element]) for e in mesh.elements)
    used = sorted({n for e in elements for n in e})
    number = {n: k for k, n in enumerate(used)}
    nodes = tuple(mesh.nodes[n] for n in used)
    outer = {n for n in mesh.boundary["right"]}
    restraints = tuple(em.Restraint(number[n], n in outer, True) for n in used)
    stage = em.Stage(active=(True,) * len(elements), restraints=restraints, **case.settings())
    base = em.EngineModel(em.AXISYMMETRIC, nodes,
                          tuple(tuple(number[n] for n in e) for e in elements),
                          (em.Material(law or case.law),), (0,) * len(elements), (stage,))
    q = d["q"]
    return radii, mesh, replace(base, initial_stresses=ini.constant_field(base, q, q, q, 0.0))


class TestHoekBrownInAxisymmetryIsOpen:
    def test_the_engine_input(self):
        case = bh.Case("012")
        assert em.problems(_engine_strip(case)[2]) == []
        found = {p.rule for p in em.problems(_engine_strip(case, nodes_per_element=3)[2])}
        assert found == {"plasticity_not_validated"}
        d = case.data
        drucker = dp.DruckerPrager(d["E"], d["nu"], 10.0, 0.5, 0.5)
        found = {p.rule for p in em.problems(_engine_strip(case, law=drucker)[2])}
        assert found == {"plasticity_not_validated"}

    def test_the_case_as_an_engine_model(self):
        case = bh.Case("012")
        _radii, _mesh, model = _engine_strip(case)
        out = analysis.run(model, RUST)[0]
        _radii, direct, compared = _measured(case, *case.mesh())
        assert [s[0] for s in out.states] == [s[0] for s in direct.states]
        assert list(out.modes) == direct.modes
        assert np.allclose(out.stresses, direct.stresses, rtol=0.0, atol=1e-9 * case.data["q"])
        assert compared["stress_error"] <= _tolerance(case, "tensiones")

    def test_a_spherical_cavity_in_both_variants(self):
        # r and z both in play, with and without the drop to residual
        _mesh, base = _sphere.model(10.0, 6, 4, 1.3, steps=10, max_iterations=25)
        peak = hb.HoekBrown(_sphere.E, _sphere.NU, 2.0 * _sphere.P0, 2.0, 0.004, 0.55, 2.0)
        for law in (peak, replace(peak, mg=1.0, residual_mb=1.0, residual_s=0.001, residual_a=0.6)):
            model = replace(base, materials=(em.Material(law),))
            assert em.problems(model) == []
            ref = analysis.run(model)[0]
            rust = analysis.run(model, RUST)[0]
            assert any(ref.plastic) and not all(ref.plastic)
            assert rust.modes == ref.modes and rust.states == ref.states
            assert law.brittle == any(bool(s) and s[0] != 0.0 for s in ref.states)
            assert np.allclose(rust.displacement, ref.displacement, rtol=1e-9, atol=1e-13)
            assert np.allclose(rust.stresses, ref.stresses, rtol=1e-9, atol=1e-9 * _sphere.P0)

    def test_drucker_prager_with_four_strains_fails_at_the_point(self):
        # the second line of the refusal: the law in the reference and its point in Rust
        law = dp.DruckerPrager(1000.0, 0.25, 1.0, 0.5, 0.5)
        stress, strain = (-2.0, -3.0, -2.5, 0.2), (1e-3, -2e-3, 5e-4, 5e-4)
        try:
            law.integrate(stress, (), strain)
        except ValueError as err:
            assert "axisymmetry" in str(err)
        else:
            raise AssertionError("the reference integrated Drucker-Prager with four strains")
        prepared = RUST.prepare(_geometry(np.array([interface.material_row(law)])))
        assert prepared.integrate(np.array([stress]), np.array([strain[:3]])).stresses.shape == (1, 4)
        try:
            prepared.integrate(np.array([stress]), np.array([strain]))
        except solver.StateUpdateError:
            pass
        else:
            raise AssertionError("Rust integrated Drucker-Prager with four strains")

    def test_a_model_of_the_user(self):
        # case 007's model (a spherical cavity in axisymmetry, kPa) with a plastic material
        m = ogr_file.read(cm.path("007-cavidad-esferica-malla-general"))
        assert m.analysis == md.AXISYMMETRIC
        rock = replace(m.materials[0], law=md.HOEK_BROWN, sigma_ci=60000.0, mb=2.0, s=0.004,
                       a=0.5, mg=2.0)
        out = analysis.run(translate.to_engine(replace(m, materials=(rock,))), RUST)[0]
        assert out.solved and any(out.plastic) and not all(out.plastic)
        soil = replace(m.materials[0], law=md.DRUCKER_PRAGER, cohesion=5000.0, phi=30.0, psi=30.0)
        try:
            translate.to_engine(replace(m, materials=(soil,)))
        except md.ModelError as err:
            assert "DruckerPrager is validated only" in str(err)
        else:
            raise AssertionError("Drucker-Prager in axisymmetry reached the engine")
