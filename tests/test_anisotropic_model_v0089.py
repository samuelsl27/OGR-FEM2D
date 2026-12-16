# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.89 (spec 022, part B) — the anisotropic material in the model, the
file, the translation, what goes with the result, the operation and the
quantities in the axes of the material.

Invariants protected:

* **the file** (version 17): the law and its parameters are written and read
  back, bit for bit, for both kinds; the law in a file of version 16 is
  refused (it did not exist);
* **the rules** (D4, D7, D8): E and nu do nothing with the law (rule 7); a
  transversely isotropic material with E3 or nu23 neither; inadmissible
  constants refused with the engine's words; an anisotropic kind or angle
  on another law does nothing; the rule ``anisotropic`` for a variation, an
  undrained material, a consolidation and an infinite boundary;
* **the translation**: the engine's law in radians, the transversely
  isotropic one with E3 = E1 and nu23 = nu12 E2 / E1; a constant missing is
  ``material_incomplete``; a model all of anisotropic and isotropic elastic
  materials has one step per stage; it calculates, and the angle moves the
  displacement (rule 7, through the program);
* **what goes with the result** (rule 12): the constants and the angle,
  with the default 0 said; the law and its source in the report;
* **the operation** ``material_set``: the law clears E and nu, takes the
  constants, refuses an unknown kind; back to another law, the kind and
  the angle go back to their defaults;
* **the quantities in the axes of the material** (D10): with an isotropic
  law they are the global ones; with an angle, the turned ones (written
  apart here, Jaeger, Cook and Zimmerman 2007, Eq. 2.30); they need the
  laws.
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
from ogr_fem2d.engine.reference.anisotropic import Anisotropic
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.model import ogr_file, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.results import quantities as qt

TI = dict(law=md.ANISOTROPIC, E=None, nu=None, aniso_kind=md.TRANSVERSE, e1=4.0e7, e2=2.0e7,
          nu12=0.2, nu13=0.25, g12=4.0e6)
ORTHO = dict(law=md.ANISOTROPIC, E=None, nu=None, aniso_kind=md.ORTHOTROPIC, e1=3.0e7, e2=1.0e7,
             e3=2.5e7, nu12=0.15, nu13=0.3, nu23=0.12, g12=6.0e6, aniso_angle=30.0)


def _with(**values) -> md.Model:
    m = _models.tunnel()
    return replace(m, materials=(replace(m.materials[0], **values),))


def _rules(m) -> dict:
    out: dict = {}
    for p in md.problems(m):
        out.setdefault(p.rule, []).append(p.message)
    return out


class TestTheFile:
    def test_both_kinds_back(self):
        for values in (TI, ORTHO):
            m = _with(**values)
            assert md.problems(m) == [], md.problems(m)
            text = ogr_file.dumps(m)
            d = json.loads(text)
            assert d["format_version"] == 31 and d["materials"][0]["law"] == md.ANISOTROPIC
            assert set(d["materials"][0]["parameters"]) == set(md.LAW_PARAMETERS[md.ANISOTROPIC])
            back = ogr_file.loads(text)
            assert back == m and ogr_file.dumps(back) == text

    def test_not_in_a_file_of_version_16(self):
        d = json.loads(ogr_file.dumps(_with(**TI)))
        d["format_version"] = 16
        _format.without_21(d)                         # spec 025
        try:
            ogr_file.loads(json.dumps(d))
        except ogr_file.FileFormatError as err:
            assert "anisotropic" in str(err)
        else:
            raise AssertionError("the law was read in a file of version 16")


class TestTheRules:
    def test_e_and_nu_do_nothing(self):
        assert any("E and nu do nothing" in w
                   for w in _rules(_with(**dict(TI, E=1e7, nu=0.2)))["material"])

    def test_the_constants_of_each_kind(self):
        got = _rules(_with(**dict(TI, e3=1e7)))["material"]
        assert any("transversely isotropic" in w and "e3" in w for w in got)
        assert md.problems(_with(**dict(TI, e2=None))) == []          # incomplete: a document
        bad = _with(**dict(ORTHO, nu12=0.9, nu13=0.9, nu23=0.9, e1=1e7, e2=1e7, e3=1e7))
        assert any("5.19" in w for w in _rules(bad)["material"])
        assert any("anisotropic kind" in w for w in _rules(_with(**dict(TI, aniso_kind="x")))
                   ["material"])

    def test_a_kind_or_angle_on_another_law(self):
        assert any("does nothing" in w for w in _rules(_with(aniso_angle=10.0))["material"])

    def test_what_an_anisotropic_material_cannot_have(self):
        m = _with(**TI)
        varied = replace(m, materials=(replace(m.materials[0], variations=(
            md.Variation("E", md.DATUM, 0.0, 10.0),)),))
        assert "anisotropic" in _rules(varied)
        undrained = replace(m, materials=(replace(m.materials[0], drainage=md.UNDRAINED),))
        assert "anisotropic" in _rules(undrained)
        consol = replace(m, stages=(replace(m.stages[0], consolidation=True, time=1.0),))
        assert "anisotropic" in _rules(consol)
        far = replace(m, default_restraint=md.INFINITE)
        assert "anisotropic" in _rules(far)
        assert "anisotropic" not in _rules(m)


class TestTheTranslation:
    def test_the_engine_s_law(self):
        law = translate.engine_law(_with(**TI).materials[0])
        assert law == Anisotropic.transverse(4.0e7, 2.0e7, 0.2, 0.25, 4.0e6, 0.0)
        assert law.e3 == law.e1 and abs(law.nu23 - 0.1) < 1e-15
        law = translate.engine_law(_with(**ORTHO).materials[0])
        assert law == Anisotropic(3.0e7, 1.0e7, 2.5e7, 0.15, 0.3, 0.12, 6.0e6, math.radians(30.0))
        try:
            translate.engine_law(_with(**dict(TI, g12=None)).materials[0])
        except md.ModelError as err:
            assert err.problems[0].rule == "material_incomplete" and "g12" in str(err)
        else:
            raise AssertionError("an incomplete anisotropic material reached the engine")

    def test_one_step_and_the_angle_moves_the_number(self):
        m = _models.meshed(_with(**ORTHO))
        em = translate.to_engine(m)
        assert all(s.steps == 1 for s in em.stages)
        u30 = analysis.run(em)[-1].displacement
        u0 = analysis.run(translate.to_engine(_models.meshed(_with(**dict(ORTHO, aniso_angle=0.0)))))[-1].displacement
        assert max(abs(a - b) for a, b in zip(u30, u0)) > 1e-3 * max(map(abs, u0))

    def test_what_goes_with_the_result(self):
        values = translate.law_values(_with(**TI).materials[0])
        names = [v[0] for v in values]
        assert any("anisotropic constants" in n for n in names)
        consts = next(v[1] for v in values if "anisotropic constants" in v[0])
        assert consts[2] == 4.0e7 and abs(consts[5] - 0.1) < 1e-15        # E3 = E1, nu23 derived
        angle = next(v for v in values if "angle of axis 1" in v[0])
        assert angle[1] == 0.0 and "0 by default" in angle[2]
        assert "Jaeger" in values[0][2]

    def test_the_report(self):
        from ogr_fem2d.report import info
        text = info.to_text(info.report(_with(**TI)))
        assert "transversely isotropic" in text and "nu13 0.25" in text, text
        text = info.to_text(info.report(_with(**ORTHO)))
        assert "orthotropic" in text and "angle of axis 1 from x 30" in text


class TestTheOperation:
    def test_material_set(self):
        ws = api.workspace()
        pid = api.call(ws, "project_new", name="Anisotropía")["project_id"]
        mid = api.call(ws, "material_set", project_id=pid, name="Pizarra", E=1e7, nu=0.2)["material"]
        api.call(ws, "material_set", project_id=pid, material=mid, law=md.ANISOTROPIC,
                 aniso_kind=md.TRANSVERSE, e1=4e7, e2=2e7, nu12=0.2, nu13=0.25, g12=4e6,
                 aniso_angle=15.0)
        mat = ws.get(pid).project.model.materials[0]
        assert mat.law == md.ANISOTROPIC and mat.E is None and mat.nu is None
        assert (mat.e1, mat.aniso_angle) == (4e7, 15.0) and mat.complete
        try:
            api.call(ws, "material_set", project_id=pid, material=mid, aniso_kind="cubic")
        except Exception as err:
            assert "cubic" in str(err)
        else:
            raise AssertionError("an unknown kind was taken")
        api.call(ws, "material_set", project_id=pid, material=mid, law=md.ELASTIC_LAW, E=1e7,
                 nu=0.2)
        mat = ws.get(pid).project.model.materials[0]
        assert mat.e1 is None and mat.aniso_angle == 0.0 and mat.aniso_kind == md.TRANSVERSE


class TestTheMaterialAxes:
    def test_isotropic_and_turned(self):
        rng = np.random.default_rng(22)
        s = rng.normal(size=(5, 4))
        e = rng.normal(size=(5, 4))
        iso = [(Elastic(1e4, 0.2), ())] * 5
        for name, k, tensor in (("sigma_11", 0, s), ("sigma_22", 1, s), ("tau_12", 3, s),
                                ("eps_11", 0, e), ("eps_22", 1, e), ("gamma_12", 3, e)):
            assert np.allclose(qt.of(name, tensor, iso), tensor[:, k], rtol=0, atol=1e-15)
        a = math.radians(30.0)
        law = Anisotropic(3e7, 1e7, 2.5e7, 0.15, 0.3, 0.12, 6e6, a)
        laws = [(law, ())] * 5
        c, sn = math.cos(a), math.sin(a)
        # Eq. (2.30) about z, written apart: the normal stress along (c, s)
        want11 = c * c * s[:, 0] + sn * sn * s[:, 1] + 2 * c * sn * s[:, 3]
        want12 = -c * sn * s[:, 0] + c * sn * s[:, 1] + (c * c - sn * sn) * s[:, 3]
        assert np.allclose(qt.of("sigma_11", s, laws), want11, rtol=1e-14, atol=1e-14)
        assert np.allclose(qt.of("tau_12", s, laws), want12, rtol=1e-14, atol=1e-14)
        # the engineering shear: gamma_12 = 2 eps_12 of the turned tensor
        g12 = -2 * c * sn * e[:, 0] + 2 * c * sn * e[:, 1] + (c * c - sn * sn) * e[:, 3]
        assert np.allclose(qt.of("gamma_12", e, laws), g12, rtol=1e-14, atol=1e-14)
        try:
            qt.of("sigma_11", s)
        except ValueError as err:
            assert "law" in str(err)
        else:
            raise AssertionError("a quantity of the material's axes without the laws")
        assert qt.anisotropic([law]) and not qt.anisotropic([Elastic(1.0, 0.2)])
