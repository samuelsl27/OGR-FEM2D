# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.94 (spec 022, part F2) — the Duncan-Chang material in the model, the
file, the translation, what goes with the result, the operation, the
results and the bench.

Invariants protected:

* **the file** (version 18): the law and its parameters are written and read
  back, bit for bit, with both forms of Poisson's ratio; in a file of
  version 17 it is refused (it did not exist);
* **the rules** (D29): E does nothing with the law, nor nu with the bulk
  modulus, nor Kb and m with nu constant (rule 7); the engine's ranges with
  its words; pa or the form on another law do nothing; the rule
  ``duncan_chang`` for a variation, an undrained material, a consolidation,
  an infinite boundary and the strength reduction;
* **the translation**: the engine's law with phi in radians, each form;
  a parameter missing is ``material_incomplete``; it calculates, and pa
  moves the displacement (rule 7, through the program);
* **what goes with the result** (rule 12): pa with its default said, the
  form of nu and the scheme of the step; the law in the report;
* **the operation** ``material_set``: the law clears E, the bulk form clears
  nu, an unknown form is refused; back to another law, pa and the form go
  back to their defaults;
* **the results**: the strength factor of Duncan-Chang is Mohr-Coulomb's with
  its c and phi, and its first state variable (q_max) is not a mark of
  failure (only a brittle law marks);
* **the bench** with a Duncan-Chang material of the project: the point and the
  specimen give the same curve.
"""
from __future__ import annotations

import json
import math
from dataclasses import replace

import numpy as np

import _format
import _models
from ogr_fem2d import api
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.reference.duncan_chang import DuncanChang
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb
from ogr_fem2d.model import laboratory as ml
from ogr_fem2d.model import ogr_file, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.results import strength

DC = dict(law=md.DUNCAN_CHANG, E=None, nu=0.3, cohesion=50.0, phi=30.0, dc_k=800.0,
          dc_kur=1600.0, dc_n=0.5, dc_rf=0.85, dc_ef=10.0)
DC_BULK = dict(DC, nu=None, dc_poisson=md.DC_BULK, dc_kb=500.0, dc_m=0.25, dc_pa=100.0)


def _with(**values) -> md.Model:
    m = _models.tunnel()
    return replace(m, materials=(replace(m.materials[0], **values),))


def _gentle(**values) -> md.Model:
    """The tunnel at 300 kPa with a stiff, strong Duncan-Chang material: a
    model the program calculates in seconds (at 30 MPa the wall fails and
    goes with E_f)."""
    m = _with(**dict(DC, cohesion=1000.0, dc_ef=1000.0, **values))
    return replace(m, field=md.ConstantField(300.0, 300.0, 300.0, 0.0))


def _rules(m) -> dict:
    out: dict = {}
    for p in md.problems(m):
        out.setdefault(p.rule, []).append(p.message)
    return out


class TestTheFile:
    def test_both_forms_back(self):
        for values in (DC, DC_BULK):
            m = _with(**values)
            assert md.problems(m) == [], md.problems(m)
            text = ogr_file.dumps(m)
            d = json.loads(text)
            assert d["format_version"] == 31 and d["materials"][0]["law"] == md.DUNCAN_CHANG
            assert set(d["materials"][0]["parameters"]) == set(md.LAW_PARAMETERS[md.DUNCAN_CHANG])
            back = ogr_file.loads(text)
            assert back == m and ogr_file.dumps(back) == text

    def test_not_in_a_file_of_version_17(self):
        d = json.loads(ogr_file.dumps(_with(**DC)))
        d["format_version"] = 17
        _format.without_21(d)                         # spec 025
        try:
            ogr_file.loads(json.dumps(d))
        except ogr_file.FileFormatError as err:
            assert "duncan_chang" in str(err)
        else:
            raise AssertionError("the law was read in a file of version 17")


class TestTheRules:
    def test_what_does_nothing(self):
        assert any("E does nothing" in w for w in _rules(_with(**dict(DC, E=1e5)))["material"])
        assert any("nu does nothing" in w
                   for w in _rules(_with(**dict(DC_BULK, nu=0.3)))["material"])
        assert any("Kb and m do nothing" in w
                   for w in _rules(_with(**dict(DC, dc_kb=100.0)))["material"])
        assert any("does nothing" in w for w in _rules(_with(dc_pa=50.0))["material"])
        assert any("does nothing" in w for w in _rules(_with(dc_poisson=md.DC_BULK))["material"])

    def test_the_ranges_with_the_engine_s_words(self):
        assert any("0 < Rf < 1" in w for w in _rules(_with(**dict(DC, dc_rf=1.2)))["material"])
        assert any("c > 0 or phi > 0" in w
                   for w in _rules(_with(**dict(DC, cohesion=0.0, phi=0.0)))["material"])
        assert any("form of Poisson" in w
                   for w in _rules(_with(**dict(DC, dc_poisson="x")))["material"])
        assert md.problems(_with(**dict(DC, dc_k=None))) == []           # incomplete: a document

    def test_what_a_duncan_chang_material_cannot_have(self):
        m = _with(**DC)
        varied = replace(m, materials=(replace(m.materials[0], variations=(
            md.Variation("E", md.DATUM, 0.0, 10.0),)),))
        assert "duncan_chang" in _rules(varied)
        undrained = replace(m, materials=(replace(m.materials[0], drainage=md.UNDRAINED),))
        assert "duncan_chang" in _rules(undrained)
        consol = replace(m, stages=(replace(m.stages[0], consolidation=True, time=1.0),))
        assert "duncan_chang" in _rules(consol)
        assert "duncan_chang" in _rules(replace(m, default_restraint=md.INFINITE))
        assert "duncan_chang" in _rules(replace(m, ssr=replace(m.ssr, active=True)))
        assert "duncan_chang" not in _rules(m)


class TestTheTranslation:
    def test_the_engine_s_law(self):
        law = translate.engine_law(_with(**DC).materials[0])
        assert law == DuncanChang(800.0, 1600.0, 0.5, 0.85, 50.0, math.radians(30.0), 101.325,
                                  10.0, 0.3)
        law = translate.engine_law(_with(**DC_BULK).materials[0])
        assert law.bulk and (law.kb, law.m, law.pa) == (500.0, 0.25, 100.0)
        try:
            translate.engine_law(_with(**dict(DC, dc_ef=None)).materials[0])
        except md.ModelError as err:
            assert err.problems[0].rule == "material_incomplete" and "dc_ef" in str(err)
        else:
            raise AssertionError("an incomplete Duncan-Chang material reached the engine")

    def test_it_calculates_and_pa_moves_the_number(self):
        def run(**values):
            m = _models.meshed(_gentle(**values))
            em = translate.to_engine(m)
            em = replace(em, stages=tuple(replace(s, steps=4) for s in em.stages))
            return analysis.run(em)[-1]
        a, b = run(), run(dc_pa=80.0)
        assert max(abs(x - y) for x, y in zip(a.displacement, b.displacement)) \
            > 1e-3 * max(map(abs, a.displacement))

    def test_what_goes_with_the_result(self):
        values = translate.law_values(_with(**DC).materials[0])
        names = [v[0] for v in values]
        assert "Duncan and Chang (1970)" in values[0][2]
        pa = next(v for v in values if "reference pressure" in v[0])
        assert pa[1] == 101.325 and "101.325 kPa by default" in pa[2]
        assert any("modulus within a step" in n for n in names)
        nu = next(v for v in values if "Poisson" in v[0])
        assert nu[1] == 0.3 and "constant" in nu[2]
        nu = next(v for v in translate.law_values(_with(**DC_BULK).materials[0])
                  if "Poisson" in v[0])
        assert nu[1] == [500.0, 0.25] and "bulk modulus" in nu[2]

    def test_the_report(self):
        from ogr_fem2d.report import info
        text = info.to_text(info.report(_with(**DC)))
        assert "Duncan-Chang: K 800" in text and "nu 0.3 constant" in text, text
        assert "bulk modulus Kb 500" in info.to_text(info.report(_with(**DC_BULK)))


class TestTheOperation:
    def test_material_set(self):
        ws = api.workspace()
        pid = api.call(ws, "project_new", name="Duncan-Chang")["project_id"]
        mid = api.call(ws, "material_set", project_id=pid, name="Arena", E=1e5, nu=0.3)["material"]
        api.call(ws, "material_set", project_id=pid, material=mid, law=md.DUNCAN_CHANG,
                 cohesion=0.0, phi=35.0, dc_k=300.0, dc_kur=600.0, dc_n=0.55, dc_rf=0.83,
                 dc_ef=0.5)
        mat = ws.get(pid).project.model.materials[0]
        assert mat.law == md.DUNCAN_CHANG and mat.E is None and mat.nu == 0.3 and mat.complete
        api.call(ws, "material_set", project_id=pid, material=mid, dc_poisson=md.DC_BULK,
                 dc_kb=200.0, dc_m=0.2)
        mat = ws.get(pid).project.model.materials[0]
        assert mat.nu is None and mat.complete
        assert not [p for p in md.problems(ws.get(pid).project.model) if p.rule == "material"]
        try:
            api.call(ws, "material_set", project_id=pid, material=mid, dc_poisson="tangent")
        except Exception as err:
            assert "tangent" in str(err)
        else:
            raise AssertionError("an unknown form was taken")
        api.call(ws, "material_set", project_id=pid, material=mid, law=md.ELASTIC_LAW, E=1e5,
                 nu=0.3)
        mat = ws.get(pid).project.model.materials[0]
        assert mat.dc_k is None and mat.dc_pa == md.DC_PA and mat.dc_poisson == md.DC_CONSTANT


class TestTheResults:
    def test_the_strength_factor_is_mohr_coulomb_s(self):
        law = DuncanChang(800.0, 1600.0, 0.5, 0.85, 50.0, math.radians(30.0), 101.325, 10.0, 0.3)
        mc = MohrCoulomb(1e5, 0.3, 50.0, math.radians(30.0), 0.0)
        for s in ((-100.0, -300.0, -150.0, 20.0), (-50.0, -80.0, -60.0, -10.0)):
            a, b = strength.factor(law, s, (400.0,)), strength.factor(mc, s)
            assert a == b and a[1] is None, (a, b)

    def test_q_max_is_not_a_mark(self):
        # a model with Duncan-Chang calculated by the program: its states
        # (q_max > 0) are not read as the brittle mark of spec 008
        import tempfile
        from pathlib import Path
        from ogr_fem2d.results import calculate as calc
        from ogr_fem2d.results import queries, store
        with tempfile.TemporaryDirectory() as tmp:
            m = _models.meshed(_gentle())
            path = Path(tmp) / "m.ogrfem2d"
            ogr_file.write(m, path)
            calc.calculate(m, path)
            r = store.read(calc.results_path(path))
            states = r.states(0)
            assert states is not None and np.nanmax(states[:, 0]) > 0.0
            view = queries.View(r, 0)
            assert all(state == () for _law, state in view.laws_of_points())
            assert all(state == () for _law, state in view.laws_of(range(len(m.mesh.elements))))


class TestTheBench:
    def test_a_duncan_chang_material_of_the_project(self):
        m = _with(**DC)
        t = ml.LabTest(material=m.materials[0].id, analysis="axisymmetric", sigma0=200.0,
                       legs=(ml.preset("triaxial_compression", "axisymmetric", 200.0, 0.01, 8),),
                       level="both", element="Q8")
        got = ml.run(m, t)
        assert got.good and got.identity < 1e-8, got.identity
        rows = got.point
        assert rows[-1]["q"] > rows[1]["q"] > 0.0
