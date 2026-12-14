# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.99 (spec 023, part B) — the Cam-Clay material in the model, the file,
the translation, what goes with the result, the operation, the results and
the bench.

Invariants protected:

* **the file** (version 19): the law and its parameters are written and read
  back, bit for bit, with both forms of the shear and both initial surfaces;
  in a file of version 18 it is refused (it did not exist);
* **the rules** (D2, D7, D14): E does nothing with the law, nor nu with G
  constant, nor G with nu constant, nor the OCR with p_c or p_c with the OCR
  (rule 7); the engine's ranges with its words; p_ref, the form or the
  initial surface on another law do nothing; the rule ``cam_clay`` for a
  variation, an undrained material, a consolidation, an infinite boundary
  and the strength reduction;
* **the translation**: the engine's law in kPa, each form; a parameter
  missing is ``material_incomplete``; it calculates, and p_ref moves the
  displacement (rule 7, through the program);
* **what goes with the result** (rule 12): N with p_ref and its default, the
  shear, the initial surface; the law in the report, and after calculating,
  by material, the points on the dry side and the surfaces enlarged;
* **the operation** ``material_set``: the law clears E; G constant clears
  nu; an unknown form is refused; back to another law, p_ref, the form and
  the initial surface go back to their defaults;
* **the results** (D17): the quantities of the state at the points are the
  stored state (p_c, v, eps_v^p, OCR = p_c / p', 2 p' / p_c), NaN at the
  points of another law, offered only with a Cam-Clay law; the strength
  factor M p' / q;
* **the bench** with a Cam-Clay material of the project: the point and the
  specimen give the same curve.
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
from ogr_fem2d.engine.reference.cam_clay import ModifiedCamClay
from ogr_fem2d.model import laboratory as ml
from ogr_fem2d.model import ogr_file, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.results import quantities as qt
from ogr_fem2d.results import strength

CC = dict(law=md.CAM_CLAY, E=None, nu=None, cc_m=1.2, cc_lambda=0.066, cc_kappa=0.0077,
          cc_n=1.788, cc_g=20000.0, cc_ocr=1.5)
CC_NU = dict(CC, cc_g=None, nu=0.3, cc_shear=md.CC_NU, cc_initial=md.CC_PC, cc_ocr=None,
             cc_pc=500.0, cc_pref=100.0)


def _with(**values) -> md.Model:
    m = _models.tunnel()
    return replace(m, materials=(replace(m.materials[0], **values),))


def _gentle(**values) -> md.Model:
    """The tunnel at 300 kPa in a Cam-Clay soil."""
    return replace(_with(**dict(CC, **values)), field=md.ConstantField(300.0, 300.0, 300.0, 0.0))


def _rules(m) -> dict:
    out: dict = {}
    for p in md.problems(m):
        out.setdefault(p.rule, []).append(p.message)
    return out


class TestTheFile:
    def test_both_forms_back(self):
        for values in (CC, CC_NU):
            m = _with(**values)
            assert md.problems(m) == [], md.problems(m)
            text = ogr_file.dumps(m)
            d = json.loads(text)
            assert d["format_version"] == 22 and d["materials"][0]["law"] == md.CAM_CLAY
            assert set(d["materials"][0]["parameters"]) == set(md.LAW_PARAMETERS[md.CAM_CLAY])
            back = ogr_file.loads(text)
            assert back == m and ogr_file.dumps(back) == text

    def test_not_in_a_file_of_version_18(self):
        d = json.loads(ogr_file.dumps(_with(**CC)))
        d["format_version"] = 18
        _format.without_21(d)                         # spec 025
        try:
            ogr_file.loads(json.dumps(d))
        except ogr_file.FileFormatError as err:
            assert "cam_clay" in str(err)
        else:
            raise AssertionError("the law was read in a file of version 18")


class TestTheRules:
    def test_what_does_nothing(self):
        def said(values, words):
            return any(words in w for w in _rules(_with(**values)).get("material", []))
        assert said(dict(CC, E=1e5), "E does nothing")
        assert said(dict(CC, nu=0.3), "nu does nothing")
        assert said(dict(CC_NU, cc_g=1e4), "G does nothing")
        assert said(dict(CC, cc_pc=300.0), "preconsolidation pressure does nothing")
        assert said(dict(CC_NU, cc_ocr=2.0), "OCR does nothing")
        assert said(dict(cc_pref=100.0), "does nothing")
        assert said(dict(cc_shear=md.CC_NU), "does nothing")
        assert said(dict(cc_initial=md.CC_PC), "does nothing")

    def test_the_ranges_with_the_engine_s_words(self):
        assert any("kappa < lambda" in w
                   for w in _rules(_with(**dict(CC, cc_kappa=0.1)))["material"])
        assert any("OCR >= 1" in w for w in _rules(_with(**dict(CC, cc_ocr=0.8)))["material"])
        assert any("form of the shear" in w
                   for w in _rules(_with(**dict(CC, cc_shear="x")))["material"])
        assert any("initial surface" in w
                   for w in _rules(_with(**dict(CC, cc_initial="x")))["material"])
        assert md.problems(_with(**dict(CC, cc_m=None))) == []        # incomplete: a document

    def test_what_a_cam_clay_material_cannot_have(self):
        m = _with(**CC)
        varied = replace(m, materials=(replace(m.materials[0], variations=(
            md.Variation("E", md.DATUM, 0.0, 10.0),)),))
        assert "cam_clay" in _rules(varied)
        undrained = replace(m, materials=(replace(m.materials[0], drainage=md.UNDRAINED),))
        assert "cam_clay" in _rules(undrained)
        consol = replace(m, stages=(replace(m.stages[0], consolidation=True, time=1.0),))
        assert "cam_clay" in _rules(consol)
        assert "cam_clay" in _rules(replace(m, default_restraint=md.INFINITE))
        assert "cam_clay" in _rules(replace(m, ssr=replace(m.ssr, active=True)))
        assert "cam_clay" not in _rules(m)


class TestTheTranslation:
    def test_the_engine_s_law(self):
        law = translate.engine_law(_with(**CC).materials[0])
        assert law == ModifiedCamClay(1.2, 0.066, 0.0077, 1.788, 1.0, 20000.0, False, 1.5, 0.0)
        law = translate.engine_law(_with(**CC_NU).materials[0])
        assert law == ModifiedCamClay(1.2, 0.066, 0.0077, 1.788, 100.0, 0.3, True, 0.0, 500.0)
        try:
            translate.engine_law(_with(**dict(CC, cc_ocr=None)).materials[0])
        except md.ModelError as err:
            assert err.problems[0].rule == "material_incomplete" and "cc_ocr" in str(err)
        else:
            raise AssertionError("an incomplete Cam-Clay material reached the engine")

    def test_it_calculates_and_p_ref_moves_the_number(self):
        def run(**values):
            m = _models.meshed(_gentle(**values))
            em = translate.to_engine(m)
            em = replace(em, stages=tuple(replace(s, steps=4) for s in em.stages))
            return analysis.run(em)[-1]
        a, b = run(), run(cc_pref=10.0)
        assert max(abs(x - y) for x, y in zip(a.displacement, b.displacement)) \
            > 1e-3 * max(map(abs, a.displacement))

    def test_what_goes_with_the_result(self):
        values = translate.law_values(_with(**CC).materials[0])
        assert "Potts and Zdravkovic (1999)" in values[0][2]
        pref = next(v for v in values if "pressure of N" in v[0])
        assert pref[1] == 1.0 and "1 kPa by default" in pref[2]
        shear = next(v for v in values if "shear of Cam-Clay" in v[0])
        assert shear[1] == 20000.0 and shear[2] == "G constant"
        start = next(v for v in values if "initial surface" in v[0])
        assert start[1] == 1.5 and "OCR = p_c/p'" in start[2]
        values = translate.law_values(_with(**CC_NU).materials[0])
        assert next(v for v in values if "shear of Cam-Clay" in v[0])[1] == 0.3
        assert next(v for v in values if "initial surface" in v[0])[1] == 500.0

    def test_the_report(self):
        from ogr_fem2d.report import info
        text = info.to_text(info.report(_with(**CC)))
        assert "modified Cam-Clay: M 1.2" in text and "G 20000 kPa constant" in text, text
        assert "initial OCR = p_c/p' 1.5" in text
        text = info.to_text(info.report(_with(**CC_NU)))
        assert "nu 0.3 constant" in text and "N 1.788 at p' = 100 kPa" in text, text


class TestTheOperation:
    def test_material_set(self):
        ws = api.workspace()
        pid = api.call(ws, "project_new", name="Cam-Clay")["project_id"]
        mid = api.call(ws, "material_set", project_id=pid, name="Arcilla", E=1e5, nu=0.3)["material"]
        api.call(ws, "material_set", project_id=pid, material=mid, law=md.CAM_CLAY, cc_m=1.2,
                 cc_lambda=0.066, cc_kappa=0.0077, cc_n=1.788, cc_g=2e4, cc_ocr=2.0)
        mat = ws.get(pid).project.model.materials[0]
        assert mat.law == md.CAM_CLAY and mat.E is None and mat.nu is None and mat.complete
        assert not [p for p in md.problems(ws.get(pid).project.model) if p.rule == "material"]
        api.call(ws, "material_set", project_id=pid, material=mid, cc_shear=md.CC_NU, nu=0.3,
                 clear=["cc_g"])
        mat = ws.get(pid).project.model.materials[0]
        assert mat.nu == 0.3 and mat.cc_g is None and mat.complete
        for bad in (dict(cc_shear="tangent"), dict(cc_initial="depth")):
            try:
                api.call(ws, "material_set", project_id=pid, material=mid, **bad)
            except Exception as err:
                assert list(bad.values())[0] in str(err)
            else:
                raise AssertionError(f"{bad} was taken")
        api.call(ws, "material_set", project_id=pid, material=mid, law=md.ELASTIC_LAW, E=1e5,
                 nu=0.3)
        mat = ws.get(pid).project.model.materials[0]
        assert mat.cc_m is None and mat.cc_pref == md.CC_PREF and mat.cc_shear == md.CC_G
        assert mat.cc_initial == md.CC_OCR


class TestTheResults:
    def test_the_strength_factor(self):
        law = ModifiedCamClay(1.2, 0.066, 0.0077, 1.788, 1.0, 2e4, False, 1.0, 0.0)
        s = (-100.0, -250.0, -120.0, 0.0)
        p, q = 470.0 / 3.0, math.sqrt(0.5 * ((150.0) ** 2 + 130.0 ** 2 + 20.0 ** 2))
        f, why = strength.factor(law, s, (300.0, 1.4, 0.0, 0.0))
        assert why is None and abs(f - 1.2 * p / q) < 1e-12
        assert math.isnan(strength.factor(law, (-100.0,) * 3 + (0.0,))[0])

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
            pc = view.point_values("cc_pc")
            assert np.allclose(pc[active], states[active, 0])
            assert np.allclose(view.point_values("cc_v")[active], states[active, 1])
            assert np.allclose(view.point_values("cc_epv")[active], states[active, 2])
            p = view.tensor(qt.EFFECTIVE)[:, :3].mean(axis=1)
            assert np.allclose(view.point_values("cc_ocr")[active], pc[active] / p[active])
            assert np.allclose(view.point_values("cc_side")[active], 2 * p[active] / pc[active])
            assert np.nanmax(states[active, 2]) > 0.0              # it yielded somewhere
            assert queries.q_cam_clay(view)
            ids = [e.quantity for e in queries.summary(view).extremes]
            assert "cc_pc" in ids and "cc_side" in ids
            from ogr_fem2d.report import info
            text = info.to_text(info.report(m, calc.open_results(path, m)))
            assert "Cam-Clay, material rock" in text and "whose initial surface was enlarged" \
                in text, text

    def test_offered_only_with_a_cam_clay_law(self):
        from ogr_fem2d.engine.reference.elastic import Elastic
        assert not qt.cam_clay([Elastic(1.0, 0.2)])
        assert qt.cam_clay([Elastic(1.0, 0.2),
                            ModifiedCamClay(1.2, 0.066, 0.0077, 1.788, 1.0, 2e4, False, 1.0, 0.0)])
        t = np.array([[200.0, 1.4, 0.01, 50.0], [np.nan] * 4])
        assert np.allclose(qt.of("cc_ocr", t)[:1], [4.0]) and math.isnan(qt.of("cc_ocr", t)[1])
        assert np.allclose(qt.of("cc_side", t)[:1], [0.5])


class TestTheBench:
    def test_a_cam_clay_material_of_the_project(self):
        m = _with(**CC)
        t = ml.LabTest(material=m.materials[0].id, analysis="axisymmetric", sigma0=200.0,
                       legs=(ml.preset("triaxial_compression", "axisymmetric", 200.0, 0.05, 8),),
                       level="both", element="Q8")
        got = ml.run(m, t)
        assert got.good and got.identity < 1e-8, got.identity
        rows = got.point
        assert rows[-1]["q"] > rows[1]["q"] > 0.0
