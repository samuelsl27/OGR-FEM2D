# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.107 (spec 025, part B) — the jointed rock and the ubiquitous joints in
the model, the file, the translation, what goes with the result, the
operations, the results and the bench.

Invariants protected:

* **the file** (version 21): the families of a material and the
  post-process are written and read back, bit for bit; a file of version 20
  is read with none, and one of version 20 with them is refused;
* **the fingerprint** (D21): the post-process is out (the results stay
  valid when it changes), the families are in, their joint property by its
  place;
* **the rules** (D3, D7, D14, D15, D20): the property exists and has a
  strength, at most three families, a finite inclination, a law that can be
  a matrix, no axisymmetry, no variation, not undrained, no consolidation;
  the same for the post-process; a property used by a family cannot be
  deleted;
* **the translation**: the engine's law is the matrix with its families
  (radians, the property's law); it calculates, and the families move the
  displacement (rule 7, through the program);
* **what goes with the result** (rule 12): the families, that kn and ks do
  not act, the scheme; in the report the families and, after calculating,
  the points where each family slips or opens;
* **the operations** ``material_set`` (families) and ``ubiquitous_set``;
* **the results**: the families travel in the file of results; the six
  quantities of the state are the stored state, NaN elsewhere, offered only
  with a jointed rock; the strength factor is the least of the matrix and
  the families; the post-process is the factor by hand on a uniform stress,
  «tension» beyond the cut-off, the least with the rock when asked;
* **the bench** with a material of the project and the free shear: the
  point and the specimen give the same curve.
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
from ogr_fem2d.engine.reference import joint as jt
from ogr_fem2d.engine.reference import jointed_rock as jr
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb
from ogr_fem2d.model import fingerprint, ogr_file, translate
from ogr_fem2d.model import laboratory as ml
from ogr_fem2d.model import model as md
from ogr_fem2d.results import quantities as qt
from ogr_fem2d.results import strength, ubiquitous

R = math.radians
ROCK = dict(law=md.MOHR_COULOMB, E=1e6, nu=0.25, cohesion=300.0, phi=35.0, psi=5.0)
PLANES = md.JointProperty("weak", "Débil", criterion=md.JOINT_MOHR_COULOMB, cohesion=200.0,
                          phi=35.0, psi=2.0, tension=0.0)
BARTON = md.JointProperty("bb", "Barton", criterion=md.JOINT_BARTON_BANDIS, jrc=8.0,
                          jcs=20000.0, phi_r=25.0)


def _with(families=(md.JointFamily(30.0, "weak"),), **values) -> md.Model:
    m = _models.tunnel()
    m = replace(m, joint_properties=(PLANES, BARTON, md.JointProperty("el", "Elástica")),
                field=md.ConstantField(800.0, 800.0, 800.0, 0.0))
    return replace(m, materials=(replace(m.materials[0], families=tuple(families),
                                         **dict(ROCK, **values)),))


def _rules(m) -> dict:
    out: dict = {}
    for p in md.problems(m):
        out.setdefault(p.rule, []).append(p.message)
    return out


class TestTheFile:
    def test_back_bit_for_bit(self):
        m = replace(_with((md.JointFamily(30.0, "weak"), md.JointFamily(-60.5, "bb"))),
                    ubiquitous=md.Ubiquitous((md.JointFamily(45.0, "bb"),), True))
        assert md.problems(m) == [], md.problems(m)
        text = ogr_file.dumps(m)
        d = json.loads(text)
        assert d["format_version"] == 26
        assert d["materials"][0]["families"] == [{"inclination": 30.0, "property": "weak"},
                                                 {"inclination": -60.5, "property": "bb"}]
        assert d["ubiquitous"] == {"families": [{"inclination": 45.0, "property": "bb"}],
                                   "rock": True}
        back = ogr_file.loads(text)
        assert back == m and ogr_file.dumps(back) == text

    def test_version_20(self):
        d = json.loads(ogr_file.dumps(_with(())))
        d["format_version"] = 20
        d.pop("statistics")                             # spec 027
        _format.without_25(d)                           # spec 028
        del d["ubiquitous"]
        for x in d["materials"]:
            del x["families"]
        back = ogr_file.loads(json.dumps(d))
        assert back.materials[0].families == () and back.ubiquitous == md.Ubiquitous()
        d = json.loads(ogr_file.dumps(_with()))
        d["format_version"] = 20
        d.pop("statistics")                             # spec 027
        _format.without_25(d)                           # spec 028
        del d["ubiquitous"]
        try:
            ogr_file.loads(json.dumps(d))
        except ogr_file.FileFormatError as err:
            assert "families" in str(err)
        else:
            raise AssertionError("the families were read in a file of version 20")


class TestTheFingerprint:
    def test_the_post_process_is_out_and_the_families_in(self):
        m = _with(())
        base = fingerprint.model_fingerprint(m)
        post = replace(m, ubiquitous=md.Ubiquitous((md.JointFamily(10.0, "weak"),), True))
        assert fingerprint.model_fingerprint(post) == base
        jointed = _with()
        assert fingerprint.model_fingerprint(jointed) != base
        assert fingerprint.model_fingerprint(_with((md.JointFamily(31.0, "weak"),))) \
            != fingerprint.model_fingerprint(jointed)
        # the property named by its place: another id, the same model
        renamed = replace(jointed, joint_properties=(replace(PLANES, id="w2"),)
                          + jointed.joint_properties[1:],
                          materials=(replace(jointed.materials[0],
                                             families=(md.JointFamily(30.0, "w2"),)),))
        assert fingerprint.model_fingerprint(renamed) == fingerprint.model_fingerprint(jointed)


class TestTheRules:
    def test_the_families(self):
        assert not _rules(_with()).get("jointed_rock")
        for fams, words in (((md.JointFamily(30.0, "none"),), "does not exist"),
                            ((md.JointFamily(30.0, "el"),), "is elastic"),
                            ((md.JointFamily(30.0, "weak"),) * 4, "at most 3"),
                            ((md.JointFamily(float("nan"), "weak"),), "not a finite number")):
            assert any(words in w for w in _rules(_with(fams)).get("jointed_rock", [])), words

    def test_what_a_jointed_rock_cannot_have(self):
        m = _with()
        assert any("cannot be the matrix" in w for w in _rules(_with(
            law=md.DRUCKER_PRAGER, tension=None, residual_cohesion=None, residual_phi=None,
            residual_tension=None)).get("jointed_rock", []))
        varied = replace(m, materials=(replace(m.materials[0], variations=(
            md.Variation("E", md.DATUM, 0.0, 10.0),)),))
        assert "jointed_rock" in _rules(varied)
        undrained = replace(m, materials=(replace(m.materials[0], drainage=md.UNDRAINED),))
        assert "jointed_rock" in _rules(undrained)
        consol = replace(m, stages=(replace(m.stages[0], consolidation=True, time=1.0),))
        assert "jointed_rock" in _rules(consol)
        assert "jointed_rock" in _rules(replace(m, analysis=md.AXISYMMETRIC))
        assert "jointed_rock" not in _rules(_with(()))
        # the post-process: the same families' rules
        bad = replace(_with(()), ubiquitous=md.Ubiquitous((md.JointFamily(1.0, "el"),)))
        assert any("is elastic" in w for w in _rules(bad).get("ubiquitous", []))
        assert any("true or false" in w for w in _rules(
            replace(_with(()), ubiquitous=md.Ubiquitous((), 1))).get("ubiquitous", []))

    def test_a_property_of_a_family_is_not_deleted(self):
        from ogr_fem2d.model import edit
        for m in (_with(), replace(_with(()), ubiquitous=md.Ubiquitous(
                (md.JointFamily(1.0, "weak"),)))):
            try:
                edit.delete_joint_property(m, "weak")
            except md.ModelError as err:
                assert "have it" in str(err)
            else:
                raise AssertionError("a property in use was deleted")
        assert edit.delete_joint_property(_with(()), "weak").joint_property("weak") is None


class TestTheTranslation:
    def test_the_engine_s_law(self):
        m = _with((md.JointFamily(30.0, "weak"), md.JointFamily(-20.0, "bb")))
        law = translate.engine_law(m.materials[0], m)
        assert isinstance(law, jr.JointedRock) and law.count == 2
        assert law.matrix == translate.engine_law(replace(m.materials[0], families=()))
        assert law.families[0] == jr.Family(R(30.0), md.joint_law(PLANES))
        assert law.families[1].angle == R(-20.0) and law.families[1].law == md.joint_law(BARTON)
        try:
            translate.engine_law(m.materials[0])               # no model, no properties
        except md.ModelError as err:
            assert err.problems[0].rule == "jointed_rock"
        else:
            raise AssertionError("the families were found without the model")
        assert md.Material("x", families=(md.JointFamily(0.0, "weak"),)).plastic

    def test_it_calculates_and_the_families_move_the_number(self):
        def run(m):
            em = translate.to_engine(_models.meshed(m))
            em = replace(em, stages=tuple(replace(s, steps=3) for s in em.stages))
            return analysis.run(em)[-1]
        a, b = run(_with(())), run(_with())
        assert max(abs(x - y) for x, y in zip(a.displacement, b.displacement)) \
            > 1e-3 * max(map(abs, a.displacement))

    def test_what_goes_with_the_result(self):
        m = replace(_with((md.JointFamily(30.0, "weak"), md.JointFamily(-20.0, "bb"))),
                    ssr=replace(_with().ssr, active=True))
        values = translate.jointed_values(m)
        fam = next(v for v in values if "families of planes" in v[0])
        assert fam[1] == [[30.0, "weak", md.JOINT_MOHR_COULOMB], [-20.0, "bb", md.JOINT_BARTON_BANDIS]]
        assert any("kn and ks of the property do not act" in str(v[1]) for v in values)
        assert any("Box 16.3" in v[2] for v in values)
        assert any("phi_max" in v[0] and v[1] == 70.0 for v in values)
        assert sum("reduced by the SSR" in v[0] for v in values) == 2
        assert any(v in translate.deciding_values(m) for v in values)
        from ogr_fem2d.report import info
        text = info.to_text(info.report(m))
        assert "family 2 of planes of weakness" in text and "joint property bb" in text, text


class TestTheOperations:
    def test_material_set_and_ubiquitous_set(self):
        ws = api.workspace()
        pid = api.call(ws, "project_new", name="Roca")["project_id"]
        api.call(ws, "joint_property_set", project_id=pid, criterion="mohr_coulomb",
                 values={"cohesion": 20.0, "phi": 28.0})
        prop = ws.get(pid).project.model.joint_properties[0].id
        mid = api.call(ws, "material_set", project_id=pid, name="Roca", E=1e6, nu=0.25,
                       law=md.MOHR_COULOMB, cohesion=300.0, phi=35.0)["material"]
        api.call(ws, "material_set", project_id=pid, material=mid,
                 families=[{"inclination": 30.0, "property": prop}])
        mat = ws.get(pid).project.model.materials[0]
        assert mat.families == (md.JointFamily(30.0, prop),) and mat.jointed
        for bad, word in (([{"inclination": 30.0}], "families"),
                          ([{"inclination": 30.0, "property": "nope"}], "does not exist")):
            try:
                api.call(ws, "material_set", project_id=pid, material=mid, families=bad)
            except Exception as err:
                assert word in str(err), err
            else:
                raise AssertionError(f"{bad} was taken")
        api.call(ws, "material_set", project_id=pid, material=mid, families=[])
        assert ws.get(pid).project.model.materials[0].families == ()
        got = api.call(ws, "ubiquitous_set", project_id=pid, rock=True,
                       families=[{"inclination": 60.0, "property": prop}])
        assert got["families"] == 1 and got["rock"] is True
        u = ws.get(pid).project.model.ubiquitous
        assert u == md.Ubiquitous((md.JointFamily(60.0, prop),), True)


class TestTheResults:
    def test_the_strength_factor_and_the_post_process_by_hand(self):
        s = (-100.0, -400.0, -150.0, 60.0)               # tension positive, the engine's
        plane = md.joint_law(PLANES)
        fam = jr.Family(R(30.0), plane)
        c, sn_ = math.cos(R(30.0)), math.sin(R(30.0))
        n, t = (-sn_, c), (c, sn_)
        sn = s[0] * n[0] ** 2 + s[1] * n[1] ** 2 + 2.0 * s[3] * n[0] * n[1]
        tau = s[0] * t[0] * n[0] + s[1] * t[1] * n[1] + s[3] * (t[0] * n[1] + t[1] * n[0])
        by_hand = (PLANES.cohesion - sn * math.tan(R(PLANES.phi))) / abs(tau)
        got, why = ubiquitous.plane_factor(fam, s)
        assert why is None and abs(got - by_hand) < 1e-12 * by_hand
        matrix = MohrCoulomb(1e6, 0.25, 300.0, R(35.0), R(5.0))
        law = jr.JointedRock.of(matrix, [fam])
        assert abs(strength.factor(law, s, ())[0] - min(strength.factor(matrix, s)[0], by_hand)) \
            < 1e-12 * by_hand
        assert math.isnan(ubiquitous.plane_factor(fam, (50.0, 50.0, 0.0, 0.0))[0])
        assert strength.factor(law, (50.0, 50.0, 30.0, 0.0), ())[1] == strength.TENSION
        assert ubiquitous.plane_factor(jr.Family(0.0, plane), (-10.0, -10.0, -10.0, 0.0))[0] \
            == math.inf
        d = ubiquitous.Definition((fam,), False)
        assert ubiquitous.factor(d, s)[0] == got
        both = ubiquitous.Definition((fam,), True)
        assert ubiquitous.factor(both, s, matrix, ())[0] == min(got, strength.factor(matrix, s)[0])
        # an elastic rock has no strength: the joints
        from ogr_fem2d.engine.reference.elastic import Elastic
        assert ubiquitous.factor(both, s, Elastic(1.0, 0.2), ())[0] == got
        # the residual of a marked family in the strength factor of the rock
        res = jt.JointLaw(1e8, 1e7, jt.MOHR_COULOMB, 20.0, R(28.0), 0.0, 0.0, 5.0, R(20.0), 0.0)
        marked = jr.JointedRock.of(Elastic(1e6, 0.25), [jr.Family(R(30.0), res)])
        st = [0.0] * marked.n_state
        st[jr.FIRST] = 1.0
        want = (5.0 - sn * math.tan(R(20.0))) / abs(tau)
        assert abs(strength.factor(marked, s, tuple(st))[0] - want) < 1e-12 * want

    def test_the_file_the_quantities_and_the_post_process(self):
        from ogr_fem2d.results import calculate as calc
        from ogr_fem2d.results import queries, store
        with tempfile.TemporaryDirectory() as tmp:
            m = _with((md.JointFamily(30.0, "weak"), md.JointFamily(-45.0, "weak")))
            m = replace(m, materials=m.materials + (md.Material("other", "Otra", 1e6, 0.25),),
                        assignments=(replace(m.assignments[0], material="rock"),
                                     m.assignments[1]))
            m = _models.meshed(m)
            path = Path(tmp) / "m.ogrfem2d"
            ogr_file.write(m, path)
            calc.calculate(m, path)
            r = store.read(calc.results_path(path))
            laws = r.laws()
            assert laws[0] == translate.engine_law(m.materials[0], m)
            view = queries.View(r, 0)
            states = r.states(0)
            active = view.active[view.mesh.point_element]
            assert queries.q_jointed_rock(view)
            for f in range(2):
                at = jr.FIRST + jr.FAMILY_STATE * f
                slip = view.point_values(f"jr_slip_{f + 1}")
                assert np.allclose(slip[active], states[active, at + 1])
                assert np.allclose(view.point_values(f"jr_opening_{f + 1}")[active],
                                   states[active, at + 2])
            assert np.all(np.isnan(view.point_values("jr_slip_3")))
            assert np.nanmax(np.abs(states[active, jr.FIRST + 1])) > 0.0    # a family slipped
            ids = [e.quantity for e in queries.summary(view).extremes]
            assert "jr_slip_1" in ids and "ubiquitous_factor" not in ids
            # the post-process: the model's; the results stay valid
            api_ws = api.workspace()
            pid = api.call(api_ws, "project_open", path=str(path))["project_id"]
            api.call(api_ws, "ubiquitous_set", project_id=pid,
                     families=[{"inclination": 30.0, "property": "weak"}])
            api.call(api_ws, "project_save", project_id=pid)
            assert api.call(api_ws, "results_open", project_id=pid)["state"] == "valid"
            got = api.call(api_ws, "results_query", project_id=pid, quantity="ubiquitous_factor",
                           kind="points")
            values = np.array([np.nan if v is None else v for v in
                               (row["value"] for row in got["rows"])], dtype=float)
            stress = r.field(0, "stress")
            want = [ubiquitous.plane_factor(jr.Family(R(30.0), md.joint_law(PLANES)), s)[0]
                    for s in stress]
            mine = active & np.isfinite(want)
            assert mine.any()
            assert np.allclose(values[mine], np.array(want)[mine])
            from ogr_fem2d.report import info
            text = info.to_text(info.report(m, calc.open_results(path, m)))
            assert "jointed rock, material rock, family 2" in text and "points slipping" in text


class TestTheBench:
    def test_a_material_of_the_project_with_the_free_shear(self):
        m = _with((md.JointFamily(55.0, "weak"),))
        t = ml.LabTest(material="rock", analysis="plane_strain", sigma0=100.0,
                       legs=(ml.preset("triaxial_compression", "plane_strain", 100.0, 0.004, 6),),
                       level="both", element="T6", shear="free")
        got = ml.run(m, t)
        assert got.good and got.identity < 1e-8, got.identity
        assert abs(got.point[-1]["gamma"]) > 1e-5
        try:
            ml.run(m, replace(t, level="point", shear="held"))
        except Exception as err:
            assert "not homogeneous" in str(err)
        else:
            raise AssertionError("a coupled law ran with the shear held")
