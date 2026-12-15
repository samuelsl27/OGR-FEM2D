# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.111 (spec 026, part B) — the Hardening Soil material in the model, the
file, the translation, what goes with the result, the operation and the
results.

Invariants protected:

* **the file** (version 22): the law and its parameters are written and read
  back, bit for bit, calibrated and given; in a file of version 21 it is
  refused (it did not exist);
* **the rules** (D7, D15, D20): what the other way of the internal
  parameters takes does nothing (rule 7); the engine's ranges with its
  words; p_ref, R_f, the cut-off, the OCR or the way of the internals on
  another law do nothing; the rule ``hardening_soil`` for a variation, an
  undrained material, a consolidation and the reduction of a marked
  material (not of an unmarked one);
* **the translation**: the engine's law in radians with the internals given,
  or calibrated (they give back E_50, E_oed and K_0^nc); a parameter missing
  is ``material_incomplete``; it calculates, and E_50, E_oed and the
  internals given move the displacement (rule 7, through the program);
* **what goes with the result** (rule 12, RF-2, RF-4): the source and the
  case, the internals (calibrated, with their data, or given), K_0^nc, p_ref,
  R_f, s_min, the initial state, the cut-off, the step; the law in the
  report and, after calculating, the points by region;
* **the operation** ``material_set``: the law, the way given that clears the
  data of the calibration, and back; an unknown way is refused;
* **the results** (D19): gamma_p, p_p and phi_m at the points (phi_m from
  the stress), NaN at the points of another law, offered only with a law of
  it; the strength factor is that of its Mohr-Coulomb failure;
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
from ogr_fem2d.engine import hardening_soil_calibration as hc
from ogr_fem2d.engine.reference.hardening_soil import HardeningSoil
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb
from ogr_fem2d.model import laboratory as ml
from ogr_fem2d.model import ogr_file, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.results import quantities as qt
from ogr_fem2d.results import strength

R = math.radians
GIVEN = dict(law=md.HARDENING_SOIL, nu=0.25, cohesion=50.0, phi=35.0, psi=5.0, hs_eur=60000.0,
             hs_m=0.5, hs_internal=md.HS_GIVEN, hs_ei=40000.0, hs_alpha=1.5, hs_kskc=2.0)
CALIBRATED = dict(law=md.HARDENING_SOIL, nu=0.25, cohesion=10.0, phi=35.0, psi=5.0,
                  hs_eur=60000.0, hs_m=0.5, hs_e50=20000.0, hs_eoed=20000.0)


def _with(**values) -> md.Model:
    m = _models.tunnel()
    return replace(m, materials=(replace(m.materials[0], E=None, **values),))


def _gentle(**values) -> md.Model:
    """The tunnel at 300 kPa in a Hardening Soil."""
    return replace(_with(**dict(GIVEN, **values)),
                   field=md.ConstantField(300.0, 300.0, 300.0, 0.0))


def _rules(m) -> dict:
    out: dict = {}
    for p in md.problems(m):
        out.setdefault(p.rule, []).append(p.message)
    return out



def _fresh(test):
    """The calibration keeps what it found in memory (per material and data):
    a test that calibrates takes it away after it (rule 5)."""
    import functools

    @functools.wraps(test)
    def run(*args, **kwargs):
        try:
            return test(*args, **kwargs)
        finally:
            hc._calibrate.cache_clear()
    return run

class TestTheFile:
    @_fresh
    def test_both_ways_back(self):
        for values in (GIVEN, CALIBRATED, dict(GIVEN, hs_pref=50.0, hs_rf=0.8, hs_tension=2.0,
                                              hs_ocr=1.5, hs_smin=3.0)):
            m = _with(**values)
            assert md.problems(m) == [], md.problems(m)
            text = ogr_file.dumps(m)
            d = json.loads(text)
            assert d["format_version"] == 28 and d["materials"][0]["law"] == md.HARDENING_SOIL
            assert set(d["materials"][0]["parameters"]) == set(md.LAW_PARAMETERS[md.HARDENING_SOIL])
            back = ogr_file.loads(text)
            assert back == m and ogr_file.dumps(back) == text

    def test_not_in_a_file_of_version_21(self):
        d = json.loads(ogr_file.dumps(_with(**GIVEN)))
        d["format_version"] = 21
        d.pop("statistics")                             # spec 027
        _format.without_25(d)                           # spec 028
        try:
            ogr_file.loads(json.dumps(d))
        except ogr_file.FileFormatError as err:
            assert "hardening_soil" in str(err)
        else:
            raise AssertionError("the law was read in a file of version 21")
        d = json.loads(ogr_file.dumps(_models.tunnel()))
        d["format_version"] = 21
        d.pop("statistics")                             # spec 027
        _format.without_25(d)                           # spec 028
        assert ogr_file.loads(json.dumps(d)) == _models.tunnel()      # read the same


class TestTheRules:
    def test_what_does_nothing(self):
        def said(values, words):
            return any(words in w for w in _rules(_with(**values)).get("material", []))
        assert said(dict(GIVEN, hs_e50=20000.0), "do nothing with the internal parameters")
        assert said(dict(GIVEN, hs_k0=0.5), "do nothing with the internal parameters")
        assert said(dict(CALIBRATED, hs_alpha=1.0), "do nothing with the internal parameters")
        for value in (dict(hs_pref=50.0), dict(hs_rf=0.8), dict(hs_tension=1.0), dict(hs_ocr=2.0),
                      dict(hs_internal=md.HS_GIVEN)):
            m = _models.tunnel()
            m = replace(m, materials=(replace(m.materials[0], **value),))
            assert any("not Hardening Soil" in w for w in _rules(m)["material"]), value
        assert not _rules(_with(**GIVEN)).get("material")

    def test_the_ranges_with_the_engine_s_words(self):
        for change, words in ((dict(hs_m=1.5), "0 <= m <= 1"), (dict(hs_rf=1.0), "R_f < 1"),
                              (dict(hs_kskc=1.0), "K_s/K_c > 1"), (dict(hs_ocr=0.5), "OCR >= 1"),
                              (dict(phi=0.0, psi=0.0), "0 < phi"), (dict(psi=40.0), "psi <= phi"),
                              (dict(hs_internal="x"), "not one of")):
            assert any(words in w for w in _rules(_with(**dict(GIVEN, **change)))["material"]), \
                change
        for change, words in ((dict(hs_e50=0.0), "E_50^ref > 0"), (dict(hs_eoed=-1.0), "E_oed"),
                              (dict(hs_k0=1.2), "0 < K_0^nc < 1")):
            assert any(words in w for w in _rules(_with(**dict(CALIBRATED, **change)))["material"]), \
                change
        assert md.problems(_with(**dict(GIVEN, hs_ei=None))) == []      # incomplete: a document

    def test_what_a_hardening_soil_material_cannot_have(self):
        m = _with(**GIVEN)
        varied = replace(m, materials=(replace(m.materials[0], variations=(
            md.Variation("cohesion", md.DATUM, 0.0, 10.0),)),))
        assert "hardening_soil" in _rules(varied)
        undrained = replace(m, materials=(replace(m.materials[0], drainage=md.UNDRAINED),))
        assert "hardening_soil" in _rules(undrained)
        consol = replace(m, stages=(replace(m.stages[0], consolidation=True, time=1.0),))
        assert "hardening_soil" in _rules(consol)
        assert "hardening_soil" in _rules(replace(m, ssr=replace(m.ssr, active=True)))
        unmarked = replace(m, materials=(replace(m.materials[0], ssr=False),),
                           ssr=replace(m.ssr, active=True))
        assert "hardening_soil" not in _rules(unmarked)
        assert "hardening_soil" not in _rules(m)
        assert "hardening_soil" not in _rules(replace(m, default_restraint=md.INFINITE))


class TestTheTranslation:
    @_fresh
    def test_the_engine_s_law(self):
        law = translate.engine_law(_with(**GIVEN).materials[0])
        assert law == HardeningSoil(60000.0, 0.25, 0.5, 100.0, 50.0, R(35.0), R(5.0), 0.9, 0.0,
                                    40000.0, 1.5, 2.0, 1.0, 1.0)
        law = translate.engine_law(_with(**CALIBRATED).materials[0])
        k0 = 1.0 - math.sin(R(35.0))
        got = hc.measured(law, k0)
        assert abs(got[0] / 20000.0 - 1.0) < 1e-6 and abs(got[1] / 20000.0 - 1.0) < 1e-6
        assert abs(got[2] - k0) < 1e-6
        try:
            translate.engine_law(_with(**dict(GIVEN, hs_alpha=None)).materials[0])
        except md.ModelError as err:
            assert err.problems[0].rule == "material_incomplete" and "hs_alpha" in str(err)
        else:
            raise AssertionError("an incomplete material reached the engine")

    def test_it_calculates_and_the_parameters_move_the_number(self):
        def run(**values):
            m = _models.meshed(_gentle(**values))
            em = translate.to_engine(m)
            em = replace(em, stages=tuple(replace(s, steps=4) for s in em.stages))
            return analysis.run(em)[-1]
        a = run()
        for change in (dict(hs_ei=30000.0), dict(hs_alpha=1.0), dict(hs_m=0.7)):
            b = run(**change)
            assert max(abs(x - y) for x, y in zip(a.displacement, b.displacement)) \
                > 1e-3 * max(map(abs, a.displacement)), change

    @_fresh
    def test_what_goes_with_the_result(self):
        values = translate.law_values(_with(**GIVEN).materials[0])
        assert "Schanz (1998)" in values[0][2] and "068" in values[0][2]
        internal = next(v for v in values if "internal parameters" in v[0])
        assert internal[1] == [40000.0, 1.5, 2.0] and "given" in internal[2]
        for words, value in (("p_ref", 100.0), ("R_f", 0.9), ("least sigma_3", 1.0),
                             ("initial state", 1.0), ("tension cut-off", 0.0)):
            got = next(v for v in values if words in v[0])
            assert got[1] == value, (words, got)
        assert "first order" in next(v for v in values if "the step of" in v[0])[2]
        values = translate.law_values(_with(**CALIBRATED).materials[0])
        internal = next(v for v in values if "internal parameters" in v[0])
        assert "calibrated" in internal[2] and "Benz (2007" in internal[2]
        law = translate.engine_law(_with(**CALIBRATED).materials[0])
        assert internal[1] == [round(law.e_i_ref, 6), round(law.alpha, 6), round(law.ks_kc, 6)]
        k0 = next(v for v in values if "K_0^nc" in v[0])
        assert abs(k0[1] - (1.0 - math.sin(R(35.0)))) < 1e-15 and "4.69" in k0[2]

    @_fresh
    def test_the_report(self):
        from ogr_fem2d.report import info
        text = info.to_text(info.report(_with(**GIVEN)))
        assert "Hardening Soil (Schanz 1998; Benz 2007; case 068)" in text, text
        assert "internal parameters given: E_i^ref 40000 kPa, alpha 1.5" in text, text
        text = info.to_text(info.report(_with(**CALIBRATED)))
        assert "internal parameters calibrated from E_50^ref 20000 kPa" in text, text


class TestTheOperation:
    @_fresh
    def test_material_set(self):
        ws = api.workspace()
        pid = api.call(ws, "project_new", name="Arena")["project_id"]
        mid = api.call(ws, "material_set", project_id=pid, name="Arena", E=1e5, nu=0.3)["material"]
        api.call(ws, "material_set", project_id=pid, material=mid, law=md.HARDENING_SOIL,
                 cohesion=0.0, phi=35.0, psi=0.0, hs_e50=20000.0, hs_eoed=20000.0,
                 hs_eur=60000.0, hs_m=0.5)
        mat = ws.get(pid).project.model.materials[0]
        assert mat.law == md.HARDENING_SOIL and mat.E is None and mat.complete
        assert not [p for p in md.problems(ws.get(pid).project.model) if p.rule == "material"]
        api.call(ws, "material_set", project_id=pid, material=mid, hs_internal=md.HS_GIVEN,
                 hs_ei=40000.0, hs_alpha=1.5, hs_kskc=2.0)
        mat = ws.get(pid).project.model.materials[0]
        assert mat.hs_e50 is None and mat.hs_eoed is None and mat.hs_ei == 40000.0 and mat.complete
        api.call(ws, "material_set", project_id=pid, material=mid, hs_internal=md.HS_CALIBRATED,
                 hs_e50=20000.0, hs_eoed=20000.0)
        mat = ws.get(pid).project.model.materials[0]
        assert mat.hs_ei is None and mat.hs_alpha is None and mat.complete
        try:
            api.call(ws, "material_set", project_id=pid, material=mid, hs_internal="guessed")
        except Exception as err:
            assert "guessed" in str(err)
        else:
            raise AssertionError("an unknown way was taken")
        api.call(ws, "material_set", project_id=pid, material=mid, hs_pref=50.0)
        api.call(ws, "material_set", project_id=pid, material=mid, law=md.ELASTIC_LAW, E=1e5)
        mat = ws.get(pid).project.model.materials[0]
        assert mat.hs_e50 is None and mat.hs_pref == md.HS_PREF and mat.hs_eur is None
        assert not [p for p in md.problems(ws.get(pid).project.model) if p.rule == "material"]


class TestTheResults:
    def test_the_strength_factor_is_the_failure_s(self):
        s = (-100.0, -250.0, -120.0, 0.0)
        law = HardeningSoil(60000.0, 0.25, 0.5, 100.0, 10.0, R(35.0), R(5.0), 0.9, 30.0,
                            40000.0, 1.5, 2.0)
        cc = 10.0 / math.tan(R(35.0))
        want = strength.factor(MohrCoulomb(1.0, 0.2, 10.0, R(35.0), 0.0, cc), s)
        assert strength.factor(law, s, (1.0, 0.0, 100.0)) == want and want[1] is None
        assert strength.factor(law, (20.0, -50.0, 0.0, 0.0))[1] == strength.TENSION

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
            mine = active & (np.nan_to_num(states[:, 0]) > 0.0)
            assert mine.any() and not mine.all()
            assert np.allclose(view.point_values("hs_gamma")[mine], states[mine, 1])
            assert np.allclose(view.point_values("hs_pp")[mine], states[mine, 2])
            stress = np.asarray(r.field(0, "stress"))
            k = np.flatnonzero(mine)[0]
            s = stress[k]
            c, rad = 0.5 * (s[0] + s[1]), math.hypot(0.5 * (s[0] - s[1]), s[3])
            three = (c + rad, c - rad, s[2])
            cc = 50.0 / math.tan(R(35.0))
            want = math.degrees(math.asin((max(three) - min(three))
                                          / (2 * cc - max(three) - min(three))))
            assert abs(view.point_values("hs_phim")[k] - want) < 1e-9
            assert np.all(np.isnan(view.point_values("hs_gamma")[~mine]))
            assert np.nanmax(states[active, 1]) > 0.0              # it hardened somewhere
            assert queries.q_hardening_soil(view)
            ids = [e.quantity for e in queries.summary(view).extremes]
            assert "hs_gamma" in ids and "hs_phim" in ids
            from ogr_fem2d.report import info
            text = info.to_text(info.report(m, calc.open_results(path, m)))
            assert "Hardening Soil, material rock" in text and "hardening on the cone" in text, \
                text

    def test_offered_only_with_a_law_of_it(self):
        from ogr_fem2d.engine.reference.elastic import Elastic
        assert not qt.hardening_soil([Elastic(1.0, 0.2)])
        assert qt.hardening_soil([Elastic(1.0, 0.2), translate.engine_law(_with(**GIVEN).materials[0])])
        t = np.array([[0.01, 300.0, 25.0], [np.nan] * 3])
        assert np.allclose(qt.of("hs_gamma", t)[:1], [0.01])
        assert np.allclose(qt.of("hs_phim", t)[:1], [25.0]) and math.isnan(qt.of("hs_pp", t)[1])


class TestTheBench:
    def test_a_material_of_the_project(self):
        m = _with(**GIVEN)
        t = ml.LabTest(material=m.materials[0].id, analysis="axisymmetric", sigma0=200.0,
                       legs=(ml.preset("triaxial_compression", "axisymmetric", 200.0, 0.05, 8),),
                       level="both", element="Q8")
        got = ml.run(m, t)
        assert got.good and got.identity < 1e-8, got.identity
        rows = got.point
        assert max(r["q"] for r in rows) > rows[1]["q"] > 0.0
