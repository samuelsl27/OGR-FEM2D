# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.103 (spec 024, part B) — the hardening-softening material in the model,
the file, the translation, what goes with the result, the operation, the
results and the bench.

Invariants protected:

* **the file** (version 20): the law and its parameters are written and read
  back, bit for bit, with the source's law and with a table; in a file of
  version 19 it is refused (it did not exist); a table that is not a list
  of rows is refused;
* **the rules** (D3, D13, D14): what the other hardening law takes does
  nothing (rule 7); the engine's ranges with its words (the table's too);
  the hardening law or the dilatancy on another law do nothing; the rule
  ``strain_hardening`` for a variation, an undrained material, a
  consolidation and the strength reduction;
* **the translation**: the engine's law in radians, each form; a parameter
  missing is ``material_incomplete``; it calculates, and the hardening moves
  the displacement (rule 7, through the program);
* **what goes with the result** (rule 12): the hardening law or the table,
  phi_cv of the dilatancy, the step; the law in the report, and after
  calculating, by material, the points softening and the hardening started
  above 0;
* **the operation** ``material_set``: the law with a table, the table that
  clears the source's values and back; an unknown form is refused; back to
  another law, the forms go back to their defaults;
* **the results** (D17): the quantities of the state at the points are the
  stored state (kappa, phi*, c* / cos phi*, Rowe's psi*), NaN at the points
  of another law, offered only with a law of it; the strength factor with
  the ultimate surface;
* **the bench** with a material of the project: the point and the specimen
  give the same curve.
"""
from __future__ import annotations

import json
import math
import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np

import _format
import _models
from ogr_fem2d import api
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.reference.strain_hardening import StrainHardening, dilatancy
from ogr_fem2d.model import laboratory as ml
from ogr_fem2d.model import ogr_file, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.results import quantities as qt
from ogr_fem2d.results import strength

R = math.radians
SH = dict(law=md.STRAIN_HARDENING, E=1e5, nu=0.3, sh_phi=30.0, sh_psi=5.0, sh_c=50.0,
          sh_ef=0.005, sh_ec=0.05)
TABLE = ((0.0, 10.0, 40.0), (0.004, 30.0, 40.0), (0.02, 33.0, 0.0))
SH_TABLE = dict(law=md.STRAIN_HARDENING, E=1e5, nu=0.3, sh_hardening=md.SH_TABLE, sh_psi=3.0,
                sh_table=TABLE, sh_dilatancy=md.SH_NO_CONTRACTION)


def _with(**values) -> md.Model:
    m = _models.tunnel()
    return replace(m, materials=(replace(m.materials[0], **values),))


def _gentle(**values) -> md.Model:
    """The tunnel at 300 kPa in a hardening-softening soil."""
    return replace(_with(**dict(SH, **values)), field=md.ConstantField(300.0, 300.0, 300.0, 0.0))


def _rules(m) -> dict:
    out: dict = {}
    for p in md.problems(m):
        out.setdefault(p.rule, []).append(p.message)
    return out


class TestTheFile:
    def test_both_forms_back(self):
        for values in (SH, SH_TABLE):
            m = _with(**values)
            assert md.problems(m) == [], md.problems(m)
            text = ogr_file.dumps(m)
            d = json.loads(text)
            assert d["format_version"] == 22 and d["materials"][0]["law"] == md.STRAIN_HARDENING
            assert set(d["materials"][0]["parameters"]) == \
                set(md.LAW_PARAMETERS[md.STRAIN_HARDENING])
            back = ogr_file.loads(text)
            assert back == m and ogr_file.dumps(back) == text

    def test_not_in_a_file_of_version_19_and_a_bad_table(self):
        d = json.loads(ogr_file.dumps(_with(**SH)))
        d["format_version"] = 19
        _format.without_21(d)                         # spec 025
        try:
            ogr_file.loads(json.dumps(d))
        except ogr_file.FileFormatError as err:
            assert "strain_hardening" in str(err)
        else:
            raise AssertionError("the law was read in a file of version 19")
        d = json.loads(ogr_file.dumps(_with(**SH_TABLE)))
        d["materials"][0]["parameters"]["sh_table"] = [[0.0, 10.0], [0.1, 20.0, 1.0]]
        try:
            ogr_file.loads(json.dumps(d))
        except ogr_file.FileFormatError as err:
            assert "rows [kappa, phi, c]" in str(err)
        else:
            raise AssertionError("a bad table was read")


class TestTheRules:
    def test_what_does_nothing(self):
        def said(values, words):
            return any(words in w for w in _rules(_with(**values)).get("material", []))
        assert said(dict(SH_TABLE, sh_phi=30.0), "do nothing with the hardening by a table")
        assert said(dict(SH_TABLE, sh_ec=0.01), "do nothing with the hardening by a table")
        assert said(dict(SH, sh_table=TABLE), "a table does nothing")
        assert said(dict(sh_hardening=md.SH_TABLE), "does nothing")
        assert said(dict(sh_dilatancy=md.SH_NO_CONTRACTION), "does nothing")
        assert not _rules(_with(**SH)).get("material")

    def test_the_ranges_with_the_engine_s_words(self):
        assert any("psi <= the limit phi" in w
                   for w in _rules(_with(**dict(SH, sh_psi=31.0)))["material"])
        assert any("eps_f >= 0" in w for w in _rules(_with(**dict(SH, sh_ef=-1.0)))["material"])
        assert any("grow strictly" in w for w in _rules(_with(**dict(
            SH_TABLE, sh_table=((0.0, 10.0, 0.0), (0.0, 20.0, 0.0)))))["material"])
        assert any("starts at kappa = 0" in w for w in _rules(_with(**dict(
            SH_TABLE, sh_table=((0.01, 10.0, 0.0),))))["material"])
        assert any("rows of three finite numbers" in w for w in _rules(_with(**dict(
            SH_TABLE, sh_table=((0.0, 10.0),))))["material"])
        assert any("hardening law" in w
                   for w in _rules(_with(**dict(SH, sh_hardening="x")))["material"])
        assert any("dilatancy" in w
                   for w in _rules(_with(**dict(SH, sh_dilatancy="x")))["material"])
        assert md.problems(_with(**dict(SH, sh_phi=None))) == []      # incomplete: a document

    def test_what_a_hardening_material_cannot_have(self):
        m = _with(**SH)
        varied = replace(m, materials=(replace(m.materials[0], variations=(
            md.Variation("E", md.DATUM, 0.0, 10.0),)),))
        assert "strain_hardening" in _rules(varied)
        undrained = replace(m, materials=(replace(m.materials[0], drainage=md.UNDRAINED),))
        assert "strain_hardening" in _rules(undrained)
        consol = replace(m, stages=(replace(m.stages[0], consolidation=True, time=1.0),))
        assert "strain_hardening" in _rules(consol)
        assert "strain_hardening" in _rules(replace(m, ssr=replace(m.ssr, active=True)))
        assert "strain_hardening" not in _rules(m)
        assert "strain_hardening" not in _rules(replace(m, default_restraint=md.INFINITE))


class TestTheTranslation:
    def test_the_engine_s_law(self):
        law = translate.engine_law(_with(**SH).materials[0])
        assert law == StrainHardening(1e5, 0.3, R(30.0), R(5.0), 50.0, 0.005, 0.05)
        law = translate.engine_law(_with(**SH_TABLE).materials[0])
        assert law == StrainHardening.tabulated(1e5, 0.3, R(3.0),
                                                [(k, R(f), c) for k, f, c in TABLE], True)
        assert law.phi == R(33.0) and law.cohesion == 0.0
        try:
            translate.engine_law(_with(**dict(SH, sh_ef=None)).materials[0])
        except md.ModelError as err:
            assert err.problems[0].rule == "material_incomplete" and "sh_ef" in str(err)
        else:
            raise AssertionError("an incomplete material reached the engine")

    def test_it_calculates_and_the_hardening_moves_the_number(self):
        def run(**values):
            m = _models.meshed(_gentle(**values))
            em = translate.to_engine(m)
            em = replace(em, stages=tuple(replace(s, steps=4) for s in em.stages))
            return analysis.run(em)[-1]
        a, b = run(), run(sh_ef=0.02)
        assert max(abs(x - y) for x, y in zip(a.displacement, b.displacement)) \
            > 1e-3 * max(map(abs, a.displacement))

    def test_what_goes_with_the_result(self):
        values = translate.law_values(_with(**SH).materials[0])
        assert "Vermeer and de Borst (1984)" in values[0][2]
        source = next(v for v in values if "the source's hardening law" in v[0])
        assert source[1] == [30.0, 50.0, 0.005, 0.05] and "exp" in source[2]
        dil = next(v for v in values if "limit psi and phi_cv" in v[0])
        sf, sp = math.sin(R(30.0)), math.sin(R(5.0))
        assert dil[1][0] == 5.0 and abs(dil[1][1] - math.degrees(math.asin(
            (sf - sp) / (1 - sf * sp)))) < 1e-3 and "Rowe" in dil[2]
        step = next(v for v in values if "the step of" in v[0])
        assert "first order" in step[2]
        values = translate.law_values(_with(**SH_TABLE).materials[0])
        table = next(v for v in values if "the table of" in v[0])
        assert table[1] == [list(r) for r in TABLE]
        assert "no contraction" in next(v for v in values if "limit psi" in v[0])[2]

    def test_the_report(self):
        from ogr_fem2d.report import info
        text = info.to_text(info.report(_with(**SH)))
        assert "hardening-softening (Vermeer and de Borst 1984)" in text, text
        assert "intact c 50 kPa" in text and "c softening with eps_c 0.05" in text, text
        text = info.to_text(info.report(_with(**SH_TABLE)))
        assert "table of (kappa, phi, c) (0, 10, 40 kPa)" in text, text
        assert "with no contraction" in text


class TestTheOperation:
    def test_material_set(self):
        ws = api.workspace()
        pid = api.call(ws, "project_new", name="Arena")["project_id"]
        mid = api.call(ws, "material_set", project_id=pid, name="Arena", E=1e5, nu=0.3)["material"]
        api.call(ws, "material_set", project_id=pid, material=mid, law=md.STRAIN_HARDENING,
                 sh_phi=30.0, sh_psi=5.0, sh_c=0.0, sh_ef=0.005)
        mat = ws.get(pid).project.model.materials[0]
        assert mat.law == md.STRAIN_HARDENING and mat.E == 1e5 and mat.complete
        assert not [p for p in md.problems(ws.get(pid).project.model) if p.rule == "material"]
        api.call(ws, "material_set", project_id=pid, material=mid, sh_hardening=md.SH_TABLE,
                 sh_table=[[0.0, 10.0, 0.0], [0.01, 30.0, 0.0]])
        mat = ws.get(pid).project.model.materials[0]
        assert mat.sh_table == ((0.0, 10.0, 0.0), (0.01, 30.0, 0.0)) and mat.sh_phi is None
        assert mat.sh_c is None and mat.sh_ef is None and mat.complete
        api.call(ws, "material_set", project_id=pid, material=mid, sh_hardening=md.SH_SOURCE,
                 sh_phi=30.0, sh_c=0.0, sh_ef=0.005)
        mat = ws.get(pid).project.model.materials[0]
        assert mat.sh_table is None and mat.complete
        for bad, word in ((dict(sh_hardening="power"), "power"),
                          (dict(sh_dilatancy="fixed"), "fixed"),
                          (dict(sh_table=[[0.0, 1.0]]), "sh_table")):
            try:
                api.call(ws, "material_set", project_id=pid, material=mid, **bad)
            except Exception as err:
                assert word in str(err)
            else:
                raise AssertionError(f"{bad} was taken")
        api.call(ws, "material_set", project_id=pid, material=mid, sh_dilatancy=md.SH_NO_CONTRACTION)
        api.call(ws, "material_set", project_id=pid, material=mid, law=md.ELASTIC_LAW)
        mat = ws.get(pid).project.model.materials[0]
        assert mat.sh_phi is None and mat.sh_table is None and mat.sh_hardening == md.SH_SOURCE
        assert mat.sh_dilatancy == md.SH_ROWE


class TestTheResults:
    def test_the_strength_factor_with_the_ultimate_surface(self):
        s = (-100.0, -250.0, -120.0, 0.0)
        soft = StrainHardening(1e5, 0.3, R(30.0), R(5.0), 50.0, 0.005, 0.01)
        hard = soft.replace(eps_c=0.0)
        from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb
        f_soft, why = strength.factor(soft, s, (0.01, 1.0, 0.3, 40.0))
        assert why is None
        assert abs(f_soft - strength.factor(MohrCoulomb(1e5, 0.3, 0.0, R(30.0), 0.0), s)[0]) < 1e-12
        f_hard = strength.factor(hard, s, ())[0]
        assert abs(f_hard - strength.factor(MohrCoulomb(1e5, 0.3, 50.0 / math.cos(R(30.0)),
                                                        R(30.0), 0.0), s)[0]) < 1e-12
        table = StrainHardening.tabulated(1e5, 0.3, R(3.0), [(0.0, R(10.0), 40.0),
                                                             (0.02, R(33.0), 20.0)])
        assert abs(strength.factor(table, s)[0] - strength.factor(
            MohrCoulomb(1e5, 0.3, 20.0, R(33.0), 0.0), s)[0]) < 1e-12

    def test_the_quantities_of_the_state(self):
        from ogr_fem2d.results import calculate as calc
        from ogr_fem2d.results import queries, store
        with tempfile.TemporaryDirectory() as tmp:
            m = _gentle()
            m = replace(m, materials=m.materials + (md.Material("other", "Otro", 1e5, 0.3),),
                        assignments=(replace(m.assignments[0], material="rock"),
                                     m.assignments[1]))
            m = _models.meshed(m)
            path = Path(tmp) / "m.ogrfem2d"
            ogr_file.write(m, path)
            calc.calculate(m, path)
            r = store.read(calc.results_path(path))
            view = queries.View(r, 0)
            states = r.states(0)
            active = view.active[view.mesh.point_element]
            mine = active & (np.nan_to_num(states[:, 1]) > 0.0)
            assert mine.any()
            kappa = view.point_values("sh_kappa")
            assert np.allclose(kappa[mine], states[mine, 0])
            assert np.allclose(view.point_values("sh_phi")[mine], np.degrees(states[mine, 2]))
            assert np.allclose(view.point_values("sh_c")[mine],
                               states[mine, 3] / np.cos(states[mine, 2]))
            law = translate.engine_law(m.materials[0])
            psi = [math.degrees(math.asin(dilatancy(law, math.sin(x), 0.0)[0]))
                   for x in states[mine, 2]]
            assert np.allclose(view.point_values("sh_psi")[mine], psi)
            assert np.all(np.isnan(kappa[~(np.nan_to_num(states[:, 1]) > 0.0)]))
            assert np.nanmax(states[active, 0]) > 0.0              # it yielded somewhere
            assert queries.q_strain_hardening(view)
            ids = [e.quantity for e in queries.summary(view).extremes]
            assert "sh_kappa" in ids and "sh_psi" in ids
            from ogr_fem2d.report import info
            text = info.to_text(info.report(m, calc.open_results(path, m)))
            assert "hardening-softening, material rock" in text and "points softening" in text, \
                text

    def test_offered_only_with_a_law_of_it(self):
        from ogr_fem2d.engine.reference.elastic import Elastic
        assert not qt.strain_hardening([Elastic(1.0, 0.2)])
        assert qt.strain_hardening([Elastic(1.0, 0.2),
                                    StrainHardening(1e5, 0.3, R(30.0), R(5.0), 0.0, 0.005)])
        t = np.array([[0.01, 30.0, 5.0, -2.0], [np.nan] * 4])
        assert np.allclose(qt.of("sh_kappa", t)[:1], [0.01])
        assert np.allclose(qt.of("sh_psi", t)[:1], [-2.0]) and math.isnan(qt.of("sh_c", t)[1])


class TestTheBench:
    def test_a_material_of_the_project(self):
        for values in (SH, SH_TABLE):
            m = _with(**values)
            t = ml.LabTest(material=m.materials[0].id, analysis="axisymmetric", sigma0=200.0,
                           legs=(ml.preset("triaxial_compression", "axisymmetric", 200.0, 0.05,
                                           8),),
                           level="both", element="Q8")
            got = ml.run(m, t)
            assert got.good and got.identity < 1e-8, got.identity
            rows = got.point
            assert max(r["q"] for r in rows) > rows[1]["q"] > 0.0
