# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.88 (spec 022, part A) — the anisotropic elasticity in the engine
(engine/reference/anisotropic.py), against its source (Jaeger, Cook and
Zimmerman 2007, §5.10) and its identities:

* **the source's Hooke law**: the inverse of the law's 4 x 4 D (axisymmetry,
  alpha = 0) is the compliance of Eqs. (5.185)-(5.188), written apart here
  in the source's own form (eps_x = tau_x/E_x - nu_yx tau_y/E_y - nu_zx
  tau_z/E_z ...) with nu_yx = nu_xy E_y / E_x (the reciprocity); a uniaxial
  stress along 1 gives eps_2/eps_1 = -nu12 and eps_3/eps_1 = -nu13, along 2
  gives eps_1/eps_2 = -nu21 (D3, the meaning of nu12);
* **the isotropic limit**: with E1 = E2 = E3, nu12 = nu13 = nu23 and G12 =
  E/(2(1 + nu)), D is elastic.py's (Eqs. 4.16 and 5.12) at any angle, and in
  plane strain sigma_z = nu (sigma_x + sigma_y) (Eq. 4.15);
* **the turn**: alpha and alpha + pi give the same D; the strain energy is
  the same in the global and the material axes; the law at alpha under a
  strain gives, in its own axes, what the law at 0 gives under that strain
  turned (``to_material``, ``strain_to_material``: the turn in one place);
* **plane strain** (D6): eps_z of the stress it gives, by the 4 x 4
  compliance, is nought; the tangent is the derivative of the update;
* **admissibility** (D7): each condition refused with its words, the card's
  material and the isotropic one accepted;
* **in a model**: the patch (a linear field imposed on a distorted patch of
  Q8 and of T6, plane strain and axisymmetry) gives D eps at every point; the
  Rust variant hands the stage to the reference (the same bits); a model of
  isotropic laws keeps its key of the elastic stiffness (E, nu);
* **rule 7**: each of the seven constants and the angle moves D in both
  analyses; the transversely isotropic one fills E3 and nu23 (D4);
* **the rules of the input**: an infinite element on an anisotropic element
  and an anisotropic element coupled to its pore water refused (D8).
"""
from __future__ import annotations

import math

import numpy as np

import _variants
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as m
from ogr_fem2d.engine.reference import anisotropic as an
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.anisotropic import Anisotropic
from ogr_fem2d.engine.reference.elastic import (Elastic, axisymmetric_matrix,
                                                plane_strain_matrix)

#: the card of VER-STR-08 in the notation of D3 (MPa)
CARD = Anisotropic.transverse(40000.0, 20000.0, 0.2, 0.25, 4000.0)
#: an orthotropic material with no symmetry between its axes
ORTHO = Anisotropic(30000.0, 10000.0, 25000.0, 0.15, 0.3, 0.12, 6000.0, 0.4)


def _rel(a, b) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(np.max(np.abs(a - b)) / np.max(np.abs(b)))


def source_compliance(ex, ey, ez, nu_xy, nu_xz, nu_yz, gxy) -> np.ndarray:
    """Eqs. (5.185)-(5.188), as printed, with the Poisson's ratios they use
    (nu_yx, nu_zx, nu_zy) from the reciprocity nu_ij / E_i = nu_ji / E_j:
    rows eps_x, eps_y, eps_z, gamma_xy (= 2 eps_xy = tau_xy / G_xy)."""
    nu_yx, nu_zx, nu_zy = nu_xy * ey / ex, nu_xz * ez / ex, nu_yz * ez / ey
    return np.array([[1 / ex, -nu_yx / ey, -nu_zx / ez, 0.0],
                     [-nu_yx / ey, 1 / ey, -nu_zy / ez, 0.0],
                     [-nu_zx / ez, -nu_zy / ez, 1 / ez, 0.0],
                     [0.0, 0.0, 0.0, 1 / gxy]])


class TestTheSource:

    def test_the_inverse_of_d_is_the_source_compliance(self):
        for law in (CARD, Anisotropic(*ORTHO.table_row()[:7], 0.0)):
            d = np.array(law.elastic_matrix(True))
            want = source_compliance(law.e1, law.e2, law.e3, law.nu12, law.nu13, law.nu23,
                                     law.g12)
            assert _rel(np.linalg.inv(d), want) < 1e-12
            assert _rel(np.array(an.inverse(law.compliance())), np.linalg.inv(law.compliance())) \
                < 1e-12

    def test_the_meaning_of_nu12(self):
        """A uniaxial stress along 1 (x at alpha = 0): -eps_2/eps_1 = nu12,
        -eps_3/eps_1 = nu13; along 2: -eps_1/eps_2 = nu21 = nu12 E2/E1."""
        s = np.array(CARD.compliance())
        e = s @ [1.0, 0.0, 0.0, 0.0]
        assert abs(-e[1] / e[0] - 0.2) < 1e-14 and abs(-e[2] / e[0] - 0.25) < 1e-14
        e = s @ [0.0, 1.0, 0.0, 0.0]
        assert abs(-e[0] / e[1] - 0.1) < 1e-14                  # nu21 = 0.2 * 20000 / 40000
        assert abs(CARD.nu21 - 0.1) < 1e-15
        # the same through the law: integrate the strain of a unit stress back
        out = CARD.integrate((0.0, 0.0, 0.0, 0.0), (), tuple(s @ [1.0, 0.0, 0.0, 0.0]))
        assert max(abs(a - b) for a, b in zip(out.stress, (1.0, 0.0, 0.0, 0.0))) < 1e-12

    def test_the_transversely_isotropic_one(self):
        assert CARD.e3 == CARD.e1 and abs(CARD.nu23 - 0.1) < 1e-15
        # isotropic in the plane 1-3: nu31 = nu13, and a stress along 3 makes
        # eps_2 / eps_3 = -nu32 = -nu12
        assert abs(CARD.nu31 - CARD.nu13) < 1e-15 and abs(CARD.nu32 - CARD.nu12) < 1e-15


class TestTheIsotropicLimit:

    def test_d_is_the_elastic_one_at_any_angle(self):
        e, nu = 1.0e4, 0.2
        for angle in (0.0, 0.3, -1.1, math.pi / 2):
            law = Anisotropic(e, e, e, nu, nu, nu, e / (2 * (1 + nu)), angle)
            assert _rel(law.elastic_matrix(False), plane_strain_matrix(e, nu)) < 1e-12
            assert _rel(law.elastic_matrix(True), axisymmetric_matrix(e, nu)) < 1e-12
            out = law.integrate((0.0, 0.0, 0.0, 0.0), (), (1e-3, -2e-4, 5e-4))
            assert abs(out.stress[2] - nu * (out.stress[0] + out.stress[1])) \
                < 1e-12 * abs(out.stress[0])


class TestTheTurn:

    def test_alpha_and_alpha_plus_pi(self):
        for axi in (False, True):
            a = Anisotropic(*ORTHO.table_row()[:7], 0.7)
            b = Anisotropic(*ORTHO.table_row()[:7], 0.7 + math.pi)
            assert _rel(a.elastic_matrix(axi), b.elastic_matrix(axi)) < 1e-12
            c = Anisotropic(*ORTHO.table_row()[:7], 0.8)
            assert _rel(a.elastic_matrix(axi), c.elastic_matrix(axi)) > 1e-3

    def test_the_energy_is_the_same_in_both_axes(self):
        rng = np.random.default_rng(22)
        s_m = np.array(ORTHO.material_compliance())
        s_g = np.array(ORTHO.compliance())
        assert _rel(s_g, s_g.T) < 1e-15
        for _ in range(5):
            sg = rng.normal(size=4)
            sm = np.array(an.to_material(tuple(sg), ORTHO.angle))
            assert abs(sg @ s_g @ sg - sm @ s_m @ sm) < 1e-12 * abs(sm @ s_m @ sm)

    def test_turned_material_and_strain(self):
        """The law at alpha under eps_g, seen in its axes, is the law at 0
        under eps_g seen in those axes (D10: the same turn)."""
        at0 = Anisotropic(*ORTHO.table_row()[:7], 0.0)
        eps = (1e-3, -4e-4, 2e-4, 7e-4)                     # axisymmetric (r, z, theta, rz)
        got = ORTHO.integrate((0.0,) * 4, (), eps).stress
        want = at0.integrate((0.0,) * 4, (), an.strain_to_material(eps, ORTHO.angle)).stress
        assert _rel(an.to_material(got, ORTHO.angle), want) < 1e-12
        # the arrays of the results turn alike
        arr = np.array([got, got])
        assert _rel(an.to_material(arr, ORTHO.angle)[1], an.to_material(got, ORTHO.angle)) < 1e-15


class TestPlaneStrain:

    def test_eps_z_is_nought_and_the_tangent_is_the_derivative(self):
        start = (1.0, -2.0, 0.5, 0.3)
        de = (2e-4, -1e-4, 3e-4)
        out = ORTHO.integrate(start, (), de)
        ds = np.subtract(out.stress, start)
        eps = np.array(ORTHO.compliance()) @ ds
        assert abs(eps[2]) < 1e-12 * max(abs(x) for x in de)
        assert _rel([eps[0], eps[1], eps[3]], de) < 1e-10
        h = 1e-7
        tangent = np.array(out.tangent)
        for j in range(3):
            step = list(de)
            step[j] += h
            num = (np.subtract(ORTHO.integrate(start, (), tuple(step)).stress, out.stress)) / h
            assert _rel([num[0], num[1], num[3]], tangent[:, j]) < 1e-6


class TestAdmissibility:

    def test_each_condition(self):
        ok = an.anisotropic_problems
        assert ok(CARD) == [] and ok(ORTHO) == []
        e, nu = 1e4, 0.2
        assert ok(Anisotropic(e, e, e, nu, nu, nu, e / 2.4)) == []
        assert any("E2 > 0" in w for w in ok(Anisotropic(e, -1.0, e, nu, nu, nu, 1e3)))
        assert any("G12 > 0" in w for w in ok(Anisotropic(e, e, e, nu, nu, nu, 0.0)))
        assert any("5.190" in w for w in ok(Anisotropic(1e4, 1e2, 1e4, 20.0, 0.2, 0.01, 1e3)))
        # each pair below 1 but the determinant not positive
        bad = Anisotropic(1e4, 1e4, 1e4, 0.52, 0.52, 0.52, 1e3)   # 1 - 3 nu^2 > 0 > 1 - 3 nu^2 - 2 nu^3
        assert all(a * b < 1 for a, b in ((bad.nu12, bad.nu21), (bad.nu13, bad.nu31)))
        assert any("5.191" in w for w in ok(bad))
        assert any("finite" in w for w in ok(Anisotropic(math.nan, e, e, nu, nu, nu, 1e3)))


def _patch(n: int, shift=(0.0, 0.0)):
    corners = [(0.0, 0.0), (1.1, 0.0), (2.0, 0.0), (0.0, 0.9), (0.8, 1.2), (2.0, 1.0),
               (0.0, 2.0), (1.0, 2.0), (2.0, 2.0)]
    cells = [(0, 1, 4, 3), (1, 2, 5, 4), (3, 4, 7, 6), (4, 5, 8, 7)]
    nodes = [(x + shift[0], y + shift[1]) for x, y in corners]
    mids: dict = {}

    def mid(a, b):
        key = (min(a, b), max(a, b))
        if key not in mids:
            mids[key] = len(nodes)
            nodes.append(tuple(0.5 * (nodes[a][i] + nodes[b][i]) for i in (0, 1)))
        return mids[key]

    elements = []
    for c in cells:
        if n == 8:
            elements.append(tuple(c) + tuple(mid(c[k], c[(k + 1) % 4]) for k in range(4)))
        else:                                   # two six-node triangles by the diagonal 0-2
            for t in ((c[0], c[1], c[2]), (c[0], c[2], c[3])):
                elements.append(t + tuple(mid(t[k], t[(k + 1) % 3]) for k in range(3)))
    return nodes, elements


def _boundary(nodes):
    xs, ys = [p[0] for p in nodes], [p[1] for p in nodes]
    return [k for k, (x, y) in enumerate(nodes)
            if min(abs(x - min(xs)), abs(x - max(xs)), abs(y - min(ys)), abs(y - max(ys))) < 1e-12]


def _patch_model(n, analysis_kind, law, field, shift=(0.0, 0.0)):
    nodes, elements = _patch(n, shift)
    imposed = []
    for k in _boundary(nodes):
        u, v = field(*nodes[k])
        imposed += [m.ImposedDisplacement(k, 0, u), m.ImposedDisplacement(k, 1, v)]
    stage = m.Stage(active=(True,) * len(elements), imposed=tuple(imposed), steps=1,
                    tolerance=1e-12)
    return m.EngineModel(analysis_kind, tuple(nodes), tuple(elements), (m.Material(law),),
                         (0,) * len(elements), (stage,))


class TestInAModel:

    def test_the_patch(self):
        """A linear field on a distorted patch: D eps at every point. In
        axisymmetry a uniform stress is in equilibrium only with sigma_r =
        sigma_theta and tau_rz = 0 (the terms (sigma_r - sigma_theta)/r and
        tau_rz/r of the equations of equilibrium): with u_r = a r and u_z = b z
        + d r, b and d are those that make them so for the law at its angle."""
        plane = lambda x, y: (1e-3 + 2e-3 * x - 1.5e-3 * y, -5e-4 + 1e-3 * x + 3e-3 * y)
        eps_plane = (2e-3, 3e-3, -1.5e-3 + 1e-3)
        d = np.array(ORTHO.elastic_matrix(True))
        a = 2e-3
        # sigma_r - sigma_theta = 0 and tau_rz = 0, linear in (b, d)
        rows = np.array([[d[0, 1] - d[2, 1], d[0, 3] - d[2, 3]], [d[3, 1], d[3, 3]]])
        rhs = -a * np.array([d[0, 0] + d[0, 2] - d[2, 0] - d[2, 2], d[3, 0] + d[3, 2]])
        b, dd = np.linalg.solve(rows, rhs)
        axi = lambda r, z: (a * r, b * z + dd * r)
        eps_axi = (a, b, a, dd)
        for n in (6, 8):
            out = analysis.run(_patch_model(n, m.PLANE_STRAIN, ORTHO, plane))[-1]
            want = ORTHO.integrate((0.0,) * 4, (), eps_plane).stress
            for s in out.stresses:
                assert _rel(s, want) < 1e-10, (n, s, want)
            # axisymmetry needs the axis free of the patch
            out = analysis.run(_patch_model(n, m.AXISYMMETRIC, ORTHO, axi, (1.0, 0.0)))[-1]
            want = ORTHO.integrate((0.0,) * 4, (), eps_axi).stress
            for s in out.stresses:
                assert _rel(s, want) < 1e-10, (n, s, want)

    def test_rust_hands_the_stage_to_the_reference(self):
        variants = _variants.available()
        assert "rust" in variants
        plane = lambda x, y: (1e-3 * x, -2e-3 * y + 5e-4 * x)
        model = _patch_model(6, m.PLANE_STRAIN, ORTHO, plane)
        ref = analysis.run(model, variants["reference"])[-1]
        rust = analysis.run(model, variants["rust"])[-1]
        # the points are the reference's; the linear solver is still Rust's (faer)
        assert np.allclose(ref.displacement, rust.displacement, rtol=1e-12, atol=1e-16)
        assert np.allclose(np.array(ref.stresses), np.array(rust.stresses), rtol=1e-10)
        # the prepared stage of a table with a row of kind 5 is the reference's
        from ogr_fem2d.engine import interface
        table = np.array([interface.material_row(ORTHO)])
        geometry = interface.Geometry(2, np.zeros((1, 3), np.int64), np.zeros((1, 3)),
                                      np.zeros((1, 3)), np.ones(1), np.zeros(1, np.int64),
                                      np.zeros(1, np.int64), np.zeros((1, 2)), table)
        prepared = variants["rust"].prepare(geometry)
        assert type(prepared) is type(solver.REFERENCE.prepare(geometry))
        assert int(table[0, 0]) == interface.ANISOTROPIC == 5
        assert solver._material_of(table[0]) == ORTHO

    def test_the_key_of_the_elastic_stiffness(self):
        assert an.elastic_key(Elastic(1e4, 0.2)) == (1e4, 0.2)
        assert an.elastic_key(CARD) != an.elastic_key(Anisotropic(*CARD.table_row()[:7], 0.1))


class TestRuleSeven:

    def test_each_constant_and_the_angle_move_d(self):
        base = Anisotropic(30000.0, 10000.0, 25000.0, 0.15, 0.3, 0.1, 6000.0, 0.4)
        names = ("e1", "e2", "e3", "nu12", "nu13", "nu23", "g12", "angle")
        for axi in (False, True):
            d0 = base.elastic_matrix(axi)
            for name in names:
                moved = base.replace(**{name: getattr(base, name) * 1.1})
                assert _rel(moved.elastic_matrix(axi), d0) > 1e-4, (axi, name)


class TestTheRules:

    def test_infinite_and_coupled(self):
        law = m.Material(ORTHO)
        nodes = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
        stage = m.Stage(active=(True, True), restraints=(m.Restraint(0, True, True),
                                                       m.Restraint(1, False, True),
                                                       m.Restraint(3, True, False)))
        base = m.EngineModel(m.PLANE_STRAIN, nodes, ((0, 1, 2), (0, 2, 3)), (law,), (0, 0),
                             (stage,))
        far = m.EngineModel(**{**base.__dict__, "infinites": (m.Infinite((0, 1), 0),),
                               "infinite_pole": (0.5, 0.5)})
        assert "anisotropic" in {p.rule for p in m.problems(far)}
        assert "anisotropic" not in {p.rule for p in m.problems(base)}
        assert m.problems(base) == []
        wet = m.Material(ORTHO, permeability=(1e-6, 1e-6, 0.0), undrained=True)
        coupled = m.EngineModel(**{**base.__dict__, "materials": (wet,)})
        assert "anisotropic" in {p.rule for p in m.problems(coupled)}
        assert any("5.19" in str(p) for p in m.problems(
            m.EngineModel(**{**base.__dict__,
                             "materials": (m.Material(ORTHO.replace(nu12=5.0)),)})))
