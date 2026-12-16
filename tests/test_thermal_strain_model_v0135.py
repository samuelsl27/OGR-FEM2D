# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.135 (spec 030, part B, T5 to T8) — the thermal strain in the model, the
file, the results and the operations. Against:

* **closed forms**: the free column in plane strain, (1 + nu) alpha dT
  (Zienkiewicz and Taylor 2000, Eq. 4.28), through the whole program; the
  ring in plane strain with the steady heat of spec 029 against Timoshenko
  and Goodier, §135, Eq. (247), its error falling with the mesh;
* **the translation** (D6-D8): the totals of every point since the end of
  the first stage, alpha (T - T_1); an element that enters is born without
  them; a material that changes its alpha takes the new one for the change
  of its stage;
* **rule 7**: the expansion moves the number in the ground, in a liner and
  in the strength reduction; nought, the same bits and the same
  fingerprint as before;
* **the refusals** (D4, D9, D11): a law whose stiffness depends on the
  stress, a dynamic stage, a geosynthetic with an expansion; the file 27
  and its reading of the 26; the operations; the results (the strain of the
  points, the quantity of the elements, the report).

Mutations (v0.0.135, by script, each makes a test fail): (1) the totals
without the stage before (alpha T_k); (2) an element that enters with the
total of its stage; (3) the alpha of the material of the stage before;
(4) the strain not written in the results; (5) the expansion in the
fingerprint when nought.
"""
from __future__ import annotations

import json
import math
import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np

from ogr_fem2d import api
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import edit, fingerprint, ogr_file, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.model import thermal as mt
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import store
from ogr_fem2d.results import thermal as rt

ALPHA = 1.0e-5


def rectangle(w, h, nx, ny, bid="e", x0=0.0):
    return md.Boundary(bid, md.EXTERNAL, ((x0, 0.0), (x0 + w, 0.0), (x0 + w, h), (x0, h)), True,
                       tuple(md.SegmentAttr(k, None, d) for k, d in
                             ((0, nx), (1, ny), (2, nx), (3, ny))))


def sides(w, h, bid="e", x0=0.0):
    return {"base": md.Span(bid, (x0, 0.0), (x0 + w, 0.0)),
            "right": md.Span(bid, (x0 + w, 0.0), (x0 + w, h)),
            "top": md.Span(bid, (x0 + w, h), (x0, h)), "left": md.Span(bid, (x0, h), (x0, 0.0))}


def column(nu=0.3, alpha=ALPHA, temps=(125.0, 250.0, 500.0), npe=8, w=0.1, h=1.0, nx=2, ny=10,
           **material):
    """The column of THM-15: base held vertically, its left corner both ways,
    the rest free; the temperature of each stage on its top and its base."""
    prop = md.ThermalProperty(conductivity=1.0, expansion=alpha)
    n = len(temps)
    m = md.Model(boundaries=(rectangle(w, h, nx, ny),),
                 materials=(md.Material("m", "Terreno", 1e5, nu, thermal=prop, **material),),
                 stages=tuple(md.Stage(str(k + 1), str(k + 1)) for k in range(n)),
                 assignments=(md.Assignment((0.5 * w, 0.5 * h), "m", (False,) * n),),
                 mesh_settings=g.MeshSettings(kind=g.MAPPED, nodes_per_element=npe),
                 thermal=md.ThermalSettings(enabled=True), default_restraint=md.FREE)
    s = sides(w, h)
    m = edit.add_condition(m, md.Y, span=s["base"])
    m = edit.add_condition(m, md.XY, vertex=(0.0, 0.0))
    for k in ("top", "base"):
        m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, temps[0], span=s[k])
    for i in range(2):
        m = edit.set_thermal_condition(m, i, values=tuple(temps))
    return translate.mesh(m)


def run(m):
    d = tempfile.mkdtemp()
    out = calc.calculate(m, Path(d) / "m.ogrfem2d")
    assert out.status == store.COMPLETE, out.reason
    return store.read(out.path), out


def refuses(fn, *words):
    try:
        fn()
    except md.ModelError as exc:
        text = str(exc)
        assert all(w in text for w in words), text
        return
    raise AssertionError("not refused")


class _Opened:
    def __init__(self, r):
        self.r = r

    def read_anyway(self):
        return self.r


def r_model(out):
    return column()


def top_node(nodes):
    return max(range(len(nodes)), key=lambda n: (nodes[n][1], nodes[n][0]))


class TestTheColumn:
    def test_the_free_column_stretches_one_plus_nu_alpha_dt(self):
        for nu in (0.0, 0.3):
            r, _out = run(column(nu))
            nodes = r.mesh().nodes
            base = np.asarray(r.field(0, "displacement"))
            for k, dt in ((1, 125.0), (2, 375.0)):
                u = np.asarray(r.field(k, "displacement")) - base
                stretch = (1.0 + nu) * ALPHA * dt
                for n, (x, y) in enumerate(nodes):
                    assert abs(u[n, 1] - stretch * y) <= 1e-10 * stretch, (nu, k, n)
                    assert abs(u[n, 0] - stretch * x) <= 1e-10 * stretch, (nu, k, n)
                strain = r.thermal(k)["strain"]
                assert np.allclose(strain, ALPHA * dt, rtol=1e-12)

    def test_without_an_expansion_nothing_changes(self):
        """Nought: the same bits and the same fingerprint as a model whose
        thermal property has no expansion at all (that of spec 029)."""
        a = column(alpha=0.0)
        assert not mt.expands(a)
        prop = replace(a.materials[0].thermal)
        b = replace(a, materials=(replace(a.materials[0], thermal=prop),))
        assert fingerprint.model_fingerprint(a) == fingerprint.model_fingerprint(b)
        ra, _ = run(a)
        assert "strain" not in ra.thermal(1)
        for k in range(3):
            assert not np.any(np.asarray(ra.field(k, "displacement"))[:, 1])

    def test_the_expansion_moves_the_number(self):
        u = []
        for alpha in (ALPHA, 2.0 * ALPHA):
            r, _ = run(column(alpha=alpha))
            u.append(np.asarray(r.field(1, "displacement"))[top_node(r.mesh().nodes), 1])
        assert abs(u[1] - 2.0 * u[0]) <= 1e-10 * u[1] and u[0] > 0.0


class TestTheTranslation:
    def _two(self, alpha_b=ALPHA, change=None):
        """Two blocks side by side (a material boundary between them): b
        excavated in stage 1 and built in stage 2; temperatures 10, 30, 70
        everywhere."""
        prop = md.ThermalProperty(conductivity=1.0, expansion=ALPHA)
        mats = [md.Material("a", "", 1e5, 0.0, thermal=prop),
                md.Material("b", "", 1e5, 0.0, thermal=replace(prop, expansion=alpha_b))]
        assign = [md.Assignment((0.5, 0.5), "a", (False,) * 3),
                  md.Assignment((1.5, 0.5), "b", (True, False, False))]
        if change is not None:
            # block a changes its material in stage 3 (spec 012, D3)
            mats.append(md.Material("c", "", 1e5, 0.0, thermal=replace(prop, expansion=change)))
            assign[0] = md.Assignment((0.5, 0.5), "a", (False,) * 3, materials=("a", "a", "c"))
        inner = md.Boundary("f", md.MATERIAL, ((1.0, 0.0), (1.0, 1.0)), False,
                            (md.SegmentAttr(0, None, 2),))
        outer = md.Boundary("e", md.EXTERNAL, ((0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (2.0, 1.0),
                                               (1.0, 1.0), (0.0, 1.0)), True,
                            tuple(md.SegmentAttr(k, None, 2) for k in range(6)))
        m = md.Model(boundaries=(outer, inner),
                     materials=tuple(mats), stages=tuple(md.Stage(s, s) for s in "123"),
                     assignments=tuple(assign),
                     mesh_settings=g.MeshSettings(kind=g.MAPPED, nodes_per_element=6),
                     thermal=md.ThermalSettings(enabled=True), default_restraint=md.FREE)
        s = sides(2.0, 1.0)
        m = edit.add_condition(m, md.Y, span=s["base"])
        m = edit.add_condition(m, md.XY, vertex=(0.0, 0.0))
        m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, 10.0, span=s["base"])
        m = edit.set_thermal_condition(m, 0, values=(10.0, 30.0, 70.0))
        return translate.mesh(m)

    def test_totals_and_the_element_that_enters(self):
        m = self._two()
        ctx = translate.context(m)
        engine = translate.to_engine(m)
        out = mt.with_strains(m, engine, list(mt.stages(m, ctx)), ctx)
        ppe = len(out.stages[0].thermal_strains) // len(engine.elements)
        in_a = np.array([max(x for x, _y in (engine.nodes[n] for n in el)) <= 1.0
                         for el in engine.elements])
        for k, (a_total, b_total) in enumerate(((0.0, 0.0), (20.0, 0.0), (60.0, 40.0))):
            eps = np.asarray(out.stages[k].thermal_strains).reshape(-1, ppe)
            assert np.allclose(eps[in_a], ALPHA * a_total, rtol=1e-12, atol=1e-18), k
            assert np.allclose(eps[~in_a], ALPHA * b_total, rtol=1e-12, atol=1e-18), k

    def test_the_alpha_of_each_block_and_of_each_stage(self):
        """b with 3 alpha; a changes to a material of 5 alpha in stage 3: its
        total there is alpha 20 + 5 alpha 40 (D7: the alpha of the stage)."""
        m = self._two(alpha_b=3.0 * ALPHA, change=5.0 * ALPHA)
        engine = translate.to_engine(m)
        out = mt.with_strains(m, engine, list(mt.stages(m)))
        ppe = len(out.stages[0].thermal_strains) // len(engine.elements)
        in_a = np.array([max(x for x, _y in (engine.nodes[n] for n in el)) <= 1.0
                         for el in engine.elements])
        eps = np.asarray(out.stages[2].thermal_strains).reshape(-1, ppe)
        assert np.allclose(eps[~in_a], 3.0 * ALPHA * 40.0, rtol=1e-12)
        assert np.allclose(eps[in_a], ALPHA * 20.0 + 5.0 * ALPHA * 40.0, rtol=1e-12)


class TestTheRefusals:
    def test_a_law_whose_stiffness_depends_on_the_stress(self):
        """The engine's law of the column turned into Duncan-Chang: refused by
        the material's name (D4)."""
        from ogr_fem2d.engine.reference import duncan_chang as dc
        m = column(temps=(10.0, 20.0))
        engine = translate.to_engine(m)
        law = dc.DuncanChang(300.0, 600.0, 0.5, 0.9, 0.0, math.radians(30.0), 100.0, 0.0, 0.3)
        engine = replace(engine, materials=tuple(replace(x, law=law) for x in engine.materials))
        refuses(lambda: mt.with_strains(m, engine, list(mt.stages(m))), "Duncan-Chang", "D4",
                "'m'")

    def test_a_dynamic_stage(self):
        m = column(temps=(10.0, 20.0), unit_weight=20.0)
        st = list(m.stages)
        st[1] = replace(st[1], time=1.0, dynamic=True)
        m = replace(m, stages=tuple(st), dynamics=replace(m.dynamics, time_step=0.1))
        refuses(lambda: run(m), "D11")

    def test_a_geosynthetic_does_not_expand(self):
        m = column()
        m = edit.add_liner_property(m, "g", formulation=md.GEOSYNTHETIC, tensile_stiffness=100.0)
        bad = replace(m, liner_properties=tuple(replace(x, expansion=ALPHA)
                                                for x in m.liner_properties))
        found = [p for p in md.problems(bad) if p.rule == "liner_property"]
        assert any("does not expand" in p.message for p in found), found
        assert not [p for p in md.problems(m) if p.rule == "liner_property"]

    def test_the_rules(self):
        m = column()
        bad = replace(m, materials=(replace(m.materials[0], thermal=replace(
            m.materials[0].thermal, expansion=math.nan)),))
        assert any("thermal expansion" in p.message for p in md.problems(bad))


class TestTheFile:
    def test_27_and_the_26(self):
        m = column()
        m = edit.add_liner_property(m, "l", components=(md.LinerComponent(2e8, 0.0, 0.1),))
        m = edit.set_liner_property(m, "l", expansion=2.0 * ALPHA)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.ogrfem2d"
            ogr_file.write(m, p)
            data = json.loads(p.read_text(encoding="utf-8"))
            assert data["format_version"] == 33
            back = ogr_file.read(p)
            assert back.materials[0].thermal.expansion == ALPHA
            assert back.liner_properties[0].expansion == 2.0 * ALPHA
            # the 26: no expansion anywhere, read as nought
            data["format_version"] = 26
            data.pop("annotations")                       # spec 037, version 29
            data.pop("time_unit"), data.pop("permeability_unit")      # and 30
            import _format
            _format.without_31(data)                                  # and 31 (spec 033)
            for x in data["materials"]:
                x["thermal"].pop("expansion")
            for x in data["liner_properties"]:
                x.pop("expansion")
            p.write_text(json.dumps(data), encoding="utf-8")
            old = ogr_file.read(p)
            assert old.materials[0].thermal.expansion == 0.0
            assert old.liner_properties[0].expansion == 0.0

    def test_the_fingerprint_of_before(self):
        """The models of spec 029 (cases 075 B and 077) and a thermal model with a
        liner keep the fingerprints they had in v0.0.133 (measured then with
        its code): the expansion is out when it is nought."""
        cases = Path(__file__).resolve().parents[1] / "validacion" / "casos"
        for name, digest in (
                ("075-placa-cuadrada-estacionaria/modelo_b.ogrfem2d",
                 "0f6e376ba13eeafe6cad86f46021ecdf274262614f120a49701c8344ef8d40b5"),
                ("077-superficie-convectiva/modelo.ogrfem2d",
                 "b2a0f6408c73f1feb392af225649b23d390baa580a0b32bdaedfec90acd89364")):
            assert fingerprint.model_fingerprint(ogr_file.read(cases / name)) == digest, name
        b = md.Boundary("e", md.EXTERNAL, ((0.0, 0.0), (1.0, 0.0), (1.0, 2.0), (0.0, 2.0)), True,
                        tuple(md.SegmentAttr(k, None, d) for k, d in
                              ((0, 2), (1, 4), (2, 2), (3, 4))))
        m = md.Model(boundaries=(b,), materials=(md.Material(
            "m", "", 1e5, 0.3, thermal=md.ThermalProperty(conductivity=1.0)),),
            stages=(md.Stage("1", "1"), md.Stage("2", "2")),
            assignments=(md.Assignment((0.5, 1.0), "m", (False, False)),),
            mesh_settings=g.MeshSettings(kind=g.MAPPED, nodes_per_element=6),
            thermal=md.ThermalSettings(enabled=True))
        m = edit.add_liner_property(m, "l", components=(md.LinerComponent(2e8, 0.0, 0.1),))
        m = edit.add_liner(m, "l", md.Span("e", (0.0, 2.0), (0.0, 0.0)))
        assert fingerprint.model_fingerprint(translate.mesh(m)) == \
            "ea0c6474ff15b0caa68508ddad95291296151b041410018354c92067201ff732"

    def test_the_fingerprint(self):
        a = column(alpha=0.0)
        b = column(alpha=ALPHA)
        assert fingerprint.model_fingerprint(a) != fingerprint.model_fingerprint(b)
        off = lambda m: replace(m, thermal=replace(m.thermal, enabled=False))
        assert fingerprint.model_fingerprint(off(a)) == fingerprint.model_fingerprint(off(b))


class TestTheResults:
    def test_the_quantity_the_query_and_the_report(self):
        r, out = run(column())
        view = rt.ThermalView(r, 2)
        per = view.per_element("thermal_strain")
        assert np.allclose(per, ALPHA * 375.0, rtol=1e-12)
        assert abs(view.at("thermal_strain", 0.05, 0.5) - ALPHA * 375.0) <= 1e-15
        deciding = [d for d in r.deciding if "expansion" in str(d[0])]
        assert deciding and deciding[0][1] == ALPHA
        assert rt.UNITS[rt.THERMAL_STRAIN] == "—"
        from ogr_fem2d.report import info
        section = info._thermal(r_model(out), _Opened(r))
        text = " ".join(str(v) for row in section.rows for v in row)
        assert "1e-05" in text and "0.00375" in text, text

    def test_the_operations(self):
        m = column(alpha=0.0)
        with tempfile.TemporaryDirectory() as d:
            ogr_file.write(m, Path(d) / "o.ogrfem2d")
            ws = api.workspace(workdir=d)
            pid = api.call(ws, "project_open", path="o.ogrfem2d")["project_id"]
            got = api.call(ws, "thermal_property_set", project_id=pid, material="m",
                           expansion=ALPHA)
            assert got["thermal"]["expansion"] == ALPHA
            got = api.call(ws, "liner_property_set", project_id=pid, expansion=ALPHA,
                           components=[{"E": 2e8, "nu": 0.0, "thickness": 0.1}])
            assert got["property"]


A_RING, B_RING, E_RING, NU_RING = 0.3, 1.0, 1.0e6, 0.3


def ring(nr, nt, npe=8):
    """A quarter of the hollow cylinder in plane strain (symmetry planes
    held), its inner face at 100 C in stage 2, its outer at 0."""
    import _thermal_030  # noqa: F401  (the reference, below)
    a, b = A_RING, B_RING
    bd = md.Boundary("e", md.EXTERNAL, ((a, 0.0), (b, 0.0), (0.0, b), (0.0, a)), True,
                     (md.SegmentAttr(0, None, nr), md.SegmentAttr(1, (0.0, 0.0), nt),
                      md.SegmentAttr(2, None, nr), md.SegmentAttr(3, (0.0, 0.0), nt)))
    prop = md.ThermalProperty(conductivity=1.0, expansion=ALPHA)
    m = md.Model(boundaries=(bd,), materials=(md.Material("m", "", E_RING, NU_RING, thermal=prop),),
                 stages=(md.Stage("1", "1"), md.Stage("2", "2")),
                 assignments=(md.Assignment((0.45, 0.45), "m", (False, False)),),
                 mesh_settings=g.MeshSettings(kind=g.MAPPED, nodes_per_element=npe),
                 thermal=md.ThermalSettings(enabled=True), default_restraint=md.FREE)
    m = edit.add_condition(m, md.Y, span=md.Span("e", (a, 0.0), (b, 0.0)))
    m = edit.add_condition(m, md.X, span=md.Span("e", (0.0, b), (0.0, a)))
    m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, 0.0,
                                   span=md.Span("e", (0.0, a), (a, 0.0)))
    m = edit.set_thermal_condition(m, 0, values=(0.0, 100.0))
    m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, 0.0,
                                   span=md.Span("e", (b, 0.0), (0.0, b)))
    return translate.mesh(m)


class TestTheRing:
    """The ring in plane strain, its heat from spec 029, against Timoshenko
    and Goodier (247) and (f): the error of every stress at the integration
    points falls with the mesh (measured: 5.3e-3, 9.9e-4 and 1.5e-4 of
    max |sigma_theta| for sigma_theta with 4 x 10, 8 x 20 and 16 x 40 Q8,
    what the element of one dimension of case 080 predicts)."""

    def _errors(self, nr, nt):
        import _thermal_030 as ref
        r, _ = run(ring(nr, nt))
        pts = r.mesh().points
        rr, th = np.hypot(pts[:, 0], pts[:, 1]), np.arctan2(pts[:, 1], pts[:, 0])
        s = np.asarray(r.field(1, "stress"))
        c, sn = np.cos(th), np.sin(th)
        s_r = s[:, 0] * c * c + s[:, 1] * sn * sn + 2.0 * s[:, 3] * sn * c
        s_t = s[:, 0] * sn * sn + s[:, 1] * c * c - 2.0 * s[:, 3] * sn * c
        _t, _u, e_r, e_t, e_z = ref.hollow_cylinder(rr, A_RING, B_RING, 100.0, E_RING, NU_RING,
                                                    ALPHA)
        scale = abs(float(ref.hollow_cylinder(A_RING, A_RING, B_RING, 100.0, E_RING, NU_RING,
                                              ALPHA)[3]))
        return [float(np.max(np.abs(x - y))) / scale
                for x, y in ((s_r, e_r), (s_t, e_t), (s[:, 2], e_z))]

    def test_against_timoshenko_and_goodier(self):
        coarse, fine = self._errors(4, 10), self._errors(8, 20)
        for c, f in zip(coarse, fine):
            assert f < c / 4.0, (coarse, fine)
        assert max(fine) < 2e-3, fine


class TestRuleSeven:
    def test_a_liner_expands(self):
        """The column with a stiff liner on its left side (nu = 0 in both): with
        the liner's alpha that of the ground, its top rises alpha dT h; with
        none, the liner holds the column down."""
        def top(alpha_liner):
            m = column(nu=0.0, temps=(20.0, 60.0), w=1.0, h=10.0, nx=2, ny=20, npe=6)
            m = edit.add_liner_property(m, "l", components=(
                md.LinerComponent(2e8, 0.0, 0.1),))
            m = edit.set_liner_property(m, "l", expansion=alpha_liner)
            m = edit.add_liner(m, "l", md.Span("e", (0.0, 10.0), (0.0, 0.0)))
            r, _ = run(m)
            nodes = r.mesh().nodes
            n = max((k for k, p in enumerate(nodes) if p[0] == 0.0), key=lambda k: nodes[k][1])
            return (np.asarray(r.field(1, "displacement"))[n, 1]
                    - np.asarray(r.field(0, "displacement"))[n, 1])
        free = ALPHA * 40.0 * 10.0
        assert abs(top(ALPHA) - free) <= 1e-9 * free
        assert top(0.0) < 0.5 * free

    def test_the_strength_reduction_moves(self):
        """A vertical cut of Mohr-Coulomb under its weight (held on its left
        side and its base), heated in the stage of the SSR: its trials take
        the thermal strain (D13; in plane strain sigma_zz = -E alpha dT, D5),
        so the displacement of a converged trial moves; the factor does not
        (found: a collapse load does not depend on an imposed strain or on
        self-balanced stresses in perfect plasticity, the theorems of limit
        analysis)."""
        def ssr(alpha):
            m = column(alpha=alpha, temps=(0.0, 50.0), npe=6, w=2.0, h=2.0, nx=4, ny=4,
                       nu=0.3, law=md.MOHR_COULOMB, cohesion=10.0, phi=30.0, psi=10.0,
                       unit_weight=20.0, initial_loading=md.BODY_FORCE)
            s = sides(2.0, 2.0)
            m = edit.add_condition(m, md.X, span=s["left"])
            m = replace(m, ssr=md.SsrSettings(active=True, stage="2", tolerance=0.02))
            r, out = run(m)
            info = r.ssr()
            j = next(t.index for t in info.trials if t.fields and abs(t.factor - 1.0) < 1e-12)
            u = np.asarray(r.trial(j).field(0, "displacement"))
            return out.ssr_factor, float(np.abs(u).max())
        (f_hot, u_hot), (f_cold, u_cold) = ssr(ALPHA), ssr(0.0)
        assert f_hot is not None and abs(f_hot - f_cold) <= 0.05 * f_cold, (f_hot, f_cold)
        assert u_hot > 2.0 * u_cold, (u_hot, u_cold)
