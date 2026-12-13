# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.20 (spec 008, T17 and T18; RF-13, RF-14, RF-15, D4, D6, D7, D8, D15) —
the material with its law in the model, the file, the translation, what
goes with the result, the operation and the import from OGR Slip2D.

Invariants protected:

* **the file** (version 3): every law and its parameters are written and
  read back, bit for bit; a file of version 1 or 2 is read as elastic and
  written as version 3; a law the format does not know, or a parameter of
  another law, is refused by name;
* **the fingerprint** changes with every parameter of the law (the
  results of before are stale);
* **the translation**: degrees become radians and the engine receives the
  law with its values; Hoek-Brown by GSI, m_i and D goes through the core
  (Hoek et al. 2002), and a GSI or a D the core would clamp is refused
  (RF-7); a parameter the law needs and is missing is ``material_incomplete``;
* **what goes with the result** (rule 12): the law and its source; the
  tension cut-off, «none» when there is none (D4); the dilatancy, with the
  warning of RF-13 below the associated flow; the match of Drucker-Prager
  with its eta, xi, eta_bar; the m_b, s, a of Hoek-Brown and where from;
  with a plastic material the steps of the settings reach the engine;
* **the operation** ``material_set`` takes every parameter, refuses an
  unknown law or match by name, ``clear`` sets an optional value back to
  none, and changing the law takes away the parameters of the old one;
* **the import** from Slip2D: Mohr-Coulomb as mohr_coulomb, the generalized
  Hoek-Brown and the classic one (a = 1/2) as hoek_brown, any other
  criterion elastic and said.

Mutations (T17, T18): the law not written; a version 2 file read with no
law; degrees left as degrees; the clamp of the core accepted; the warning
of psi < phi dropped; the law change keeping the old parameters; the
classic Hoek-Brown imported with its a.
"""
from __future__ import annotations

import json
import math
import tempfile
from dataclasses import replace
from pathlib import Path

from ogr_core.api import InvalidArgument, NotFound
from ogr_core.materials import Material as CoreMaterial
from ogr_core.materials.builtin_models import (GeneralizedHoekBrown, HoekBrown as ClassicHB,
                                               MohrCoulomb as CoreMC, PowerCurve)

import _format
import _models
from ogr_fem2d import api
from ogr_fem2d.engine.reference.drucker_prager import DruckerPrager
from ogr_fem2d.engine.reference.hoek_brown import HoekBrown
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb
from ogr_fem2d.model import edit, fingerprint, ogr_file, translate
from ogr_fem2d.model import model as md

LAWS = {
    "mc": dict(law=md.MOHR_COULOMB, cohesion=50.0, phi=30.0, psi=5.0, tension=10.0,
               residual_cohesion=10.0, residual_phi=28.0, residual_tension=0.0),
    "dp": dict(law=md.DRUCKER_PRAGER, cohesion=50.0, phi=30.0, psi=10.0, fit="outer"),
    "hb": dict(law=md.HOEK_BROWN, sigma_ci=50000.0, mb=2.0, s=0.004, a=0.55, mg=1.0,
               residual_mb=1.0, residual_s=0.001, residual_a=0.6),
    "gsi": dict(law=md.HOEK_BROWN, sigma_ci=50000.0, gsi=70.0, mi=15.0, disturbance=0.0, mg=1.0),
}


def _with(**values) -> md.Model:
    m = _models.tunnel()
    return replace(m, materials=(replace(m.materials[0], **values),))


class TestTheFile:
    def test_every_law_back(self):
        for name, values in LAWS.items():
            m = _with(**values)
            text = ogr_file.dumps(m)
            d = json.loads(text)
            assert d["format_version"] == 19 and d["materials"][0]["law"] == values["law"], name
            assert set(d["materials"][0]["parameters"]) == set(md.LAW_PARAMETERS[values["law"]])
            back = ogr_file.loads(text)
            assert back == m and ogr_file.dumps(back) == text, name

    def test_a_version_2_is_elastic(self):
        d = _format.as_version_3(json.loads(ogr_file.dumps(_models.tunnel())))
        for x in d["materials"]:
            del x["law"], x["parameters"]
        d["format_version"] = 2
        old = ogr_file.loads(json.dumps(d))
        assert old.materials[0].law == md.ELASTIC_LAW
        assert json.loads(ogr_file.dumps(old))["format_version"] == 19

    def test_unknown_law_and_foreign_parameter(self):
        d = json.loads(ogr_file.dumps(_with(**LAWS["mc"])))
        bad = json.loads(json.dumps(d))
        bad["materials"][0]["law"] = "hardening_soil"      # cam_clay is a law since spec 023
        try:
            ogr_file.loads(json.dumps(bad))
        except ogr_file.FileFormatError as err:
            assert "hardening_soil" in str(err)
        else:
            raise AssertionError("an unknown law was read")
        bad = json.loads(json.dumps(d))
        bad["materials"][0]["parameters"]["sigma_ci"] = 1.0
        try:
            ogr_file.loads(json.dumps(bad))
        except ogr_file.FileFormatError as err:
            assert "sigma_ci" in str(err)
        else:
            raise AssertionError("a parameter of another law was read")

    def test_the_fingerprint_moves(self):
        for name, values in LAWS.items():
            m = _with(**values)
            base = fingerprint.model_fingerprint(m)
            for key, v in values.items():
                if key == "law":
                    continue
                other = v + 1.0 if isinstance(v, float) else "plane_strain"
                assert fingerprint.model_fingerprint(_with(**dict(values, **{key: other}))) != base, \
                    (name, key)


class TestTheTranslation:
    def test_the_engine_s_laws(self):
        mat = _with(**LAWS["mc"]).materials[0]
        law = translate.engine_law(mat)
        assert isinstance(law, MohrCoulomb) and law.phi == math.radians(30.0)
        assert law.psi == math.radians(5.0) and law.tension == 10.0
        assert law.residual_phi == math.radians(28.0) and law.residual_cohesion == 10.0
        law = translate.engine_law(_with(**LAWS["dp"]).materials[0])
        assert isinstance(law, DruckerPrager) and law.fit == "outer"
        law = translate.engine_law(_with(**LAWS["hb"]).materials[0])
        assert isinstance(law, HoekBrown) and (law.mb, law.s, law.a, law.mg) == (2.0, 0.004, 0.55, 1.0)

    def test_gsi_by_the_core_and_no_clamp(self):
        from ogr_core.materials import calculate_hoek_brown
        law = translate.engine_law(_with(**LAWS["gsi"]).materials[0])
        r = calculate_hoek_brown(70.0, 15.0, 0.0)
        assert (law.mb, law.s, law.a) == (r.mb, r.s, r.a)
        for bad in (dict(gsi=120.0), dict(disturbance=1.5)):
            try:
                translate.engine_law(_with(**dict(LAWS["gsi"], **bad)).materials[0])
            except md.ModelError as err:
                assert any(p.rule == "material" for p in err.problems)
            else:
                raise AssertionError(f"{bad} was clamped")

    def test_missing_is_incomplete(self):
        for values in (dict(law=md.MOHR_COULOMB, cohesion=10.0),
                       dict(law=md.HOEK_BROWN, sigma_ci=1000.0, mb=1.0),
                       dict(law=md.HOEK_BROWN, sigma_ci=1000.0, gsi=50.0, mi=10.0)):
            try:
                translate.engine_law(_with(**values).materials[0])
            except md.ModelError as err:
                assert {p.rule for p in err.problems} == {"material_incomplete"}, values
            else:
                raise AssertionError(f"{values} was translated")

    def test_a_foreign_parameter_is_a_problem(self):
        m = _with(law=md.MOHR_COULOMB, cohesion=10.0, phi=20.0, sigma_ci=5.0)
        assert any(p.rule == "material" and "sigma_ci" in p.message for p in md.problems(m))


class TestWithTheResult:
    def _values(self, **values):
        return {what: (value, why) for what, value, why in
                translate.law_values(_with(**values).materials[0])}

    def test_mohr_coulomb(self):
        got = self._values(law=md.MOHR_COULOMB, cohesion=10.0, phi=30.0)
        assert got["material 'rock': law"][0] == md.MOHR_COULOMB
        assert got["material 'rock': tension cut-off"][0].startswith("none")
        assert got["material 'rock': dilatancy"][0] == 0.0
        assert "below the associated flow" in got["material 'rock': dilatancy"][1]      # RF-13
        assigned = self._values(law=md.MOHR_COULOMB, cohesion=10.0, phi=30.0, psi=30.0)
        assert assigned["material 'rock': dilatancy"][1] == "associated flow"

    def test_drucker_prager_and_hoek_brown(self):
        got = self._values(**LAWS["dp"])
        law = DruckerPrager(1.0, 0.0, 1.0, math.radians(30.0), math.radians(10.0), "outer")
        assert f"eta = {law.eta:.6g}" in got["material 'rock': Drucker-Prager match"][1]
        got = self._values(**LAWS["gsi"])
        assert "GSI" in got["material 'rock': Hoek-Brown m_b, s, a"][1]

    def test_the_steps_reach_the_engine(self):
        elastic = [v for w, v, _ in translate.deciding_values(_models.tunnel())
                   if w == "solver: steps"]
        plastic = [v for w, v, _ in translate.deciding_values(_with(**LAWS["mc"]))
                   if w == "solver: steps"]
        assert elastic == [translate.ELASTIC_STEPS] and plastic == [md.SolverSettings().steps]


class TestTheOperation:
    def _ws(self):
        ws = api.workspace()
        pid = api.call(ws, "project_new", name="Leyes")["project_id"]
        mid = api.call(ws, "material_set", project_id=pid, name="Roca", E=1e7, nu=0.2)["material"]
        return ws, pid, mid

    def _mat(self, ws, pid):
        return ws.get(pid).project.model.materials[0]

    def test_every_parameter_and_clear(self):
        ws, pid, mid = self._ws()
        api.call(ws, "material_set", project_id=pid, material=mid, **LAWS["mc"])
        mat = self._mat(ws, pid)
        assert (mat.law, mat.cohesion, mat.tension, mat.residual_phi) == (
            md.MOHR_COULOMB, 50.0, 10.0, 28.0)
        api.call(ws, "material_set", project_id=pid, material=mid, clear=["tension"])
        assert self._mat(ws, pid).tension is None

    def test_unknown_names_are_refused(self):
        ws, pid, mid = self._ws()
        for bad, word in ((dict(law="hardening_soil"), "hardening_soil"), (dict(fit="cone"), "cone"),
                          (dict(clear=["E"]), "E")):
            try:
                api.call(ws, "material_set", project_id=pid, material=mid, **bad)
            except (InvalidArgument, NotFound) as err:
                assert word in str(err)
            else:
                raise AssertionError(f"{bad} was accepted")

    def test_a_new_law_takes_the_old_parameters_away(self):
        ws, pid, mid = self._ws()
        api.call(ws, "material_set", project_id=pid, material=mid, **LAWS["mc"])
        api.call(ws, "material_set", project_id=pid, material=mid, **LAWS["hb"])
        mat = self._mat(ws, pid)
        assert mat.law == md.HOEK_BROWN and mat.cohesion is None and mat.tension is None
        assert mat.sigma_ci == 50000.0 and mat.residual_mb == 1.0


class TestTheImport:
    def test_the_strength_of_slip2d(self):
        from ogr_core.geometry import Boundary, BoundaryType, Polyline
        from ogr_core.geometry import Vertex as V
        from ogr_core.project.project import Project
        from ogr_fem2d.model import import_slip2d
        p = Project("talud")
        p.add_boundary(Boundary(polyline=Polyline([V(0, 0), V(40, 0), V(40, 20), V(0, 20)],
                                                  closed=True), btype=BoundaryType.EXTERNAL))
        p.add_boundary(Boundary(polyline=Polyline([V(0, 10), V(40, 10)]),
                                btype=BoundaryType.MATERIAL))
        mats = [CoreMaterial(name="a", strength=CoreMC(cohesion=10, friction_angle=25)),
                CoreMaterial(name="b", strength=GeneralizedHoekBrown(sigci=5e4, mb=2.0, s=0.004,
                                                                     a=0.55)),
                CoreMaterial(name="c", strength=ClassicHB(sigci=1.5e4, m=0.357, s=0.0017)),
                CoreMaterial(name="d", strength=PowerCurve())]
        p.materials = mats
        p.assign_material_at(5, 5, mats[0].id)
        p.assign_material_at(5, 15, mats[1].id)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "t.ogr"
            p.save(path)
            model, report = import_slip2d.open_slip2d(path)
        got = {m.name: m for m in model.materials}
        assert (got["a"].law, got["a"].cohesion, got["a"].phi) == (md.MOHR_COULOMB, 10.0, 25.0)
        assert (got["b"].law, got["b"].mb, got["b"].a) == (md.HOEK_BROWN, 2.0, 0.55)
        assert (got["c"].law, got["c"].mb, got["c"].s, got["c"].a) == (md.HOEK_BROWN, 0.357,
                                                                        0.0017, 0.5)
        assert got["d"].law == md.ELASTIC_LAW
        assert any("power_curve" in x and "elastic" in x for x in report.not_brought)
