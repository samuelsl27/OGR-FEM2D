# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.27 (spec 009, T7; D11, D12, D15, D18) — the strength reduction in the
model and in its file: ``Material.ssr``, ``SsrSettings``, ``SsrArea`` and
``SolverSettings.cpu_percent``; the ``.ogrfem2d`` of version 4; the
fingerprint.

Invariants protected:

* **the defaults are the engine's** (``strength_reduction.Settings``): the
  SSR inactive, on the last stage; every material marked (D11); 50 % of the
  processors (D18);
* **a file of version 3 is read with those defaults** and written back as
  version 4; a file of version 3 with a key of the 4 is refused by name;
* **version 4 keeps everything**: every field changed, and the areas of the
  two kinds, saved and opened, is the same model, and writing it again the
  same bytes;
* **the fingerprint changes with each field** of the SSR, with the mark of
  a material and with each area (its kind, a vertex, one more), **and not
  with the processors** (D18: they change no number); nor with the id of an
  area, nor with an area written from another corner or the other way
  round; the stage of the SSR is named by its place;
* a value of another type is refused naming where it is.

The models of the cases 005 to 015 read and written again are the same but
for what version 4 adds (tests/test_validation_cases_v009.py and
tests/test_cases_013_015_v0025.py, with tests/_format.py).

Mutations (v0.0.27, by hand): ``cpu_percent`` left in the fingerprint; the
mark of a material not written; the kind of an area not read; a file of
version 3 read with its materials not marked.
"""
from __future__ import annotations

import json
from dataclasses import fields, replace

import _format
import _models
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.model import fingerprint, ogr_file, translate
from ogr_fem2d.model import model as md

SQUARE = ((-2.0, -2.0), (2.0, -2.0), (2.0, 2.0), (-2.0, 2.0))
#: one change of every field of the SSR, all valid
CHANGES = dict(active=True, stage="2", mode=sr.SWEEP, initial=0.8, step=0.25, tolerance=0.002,
               final=3.0, f_min=0.05, f_max=50.0, max_trials=30)


def _model() -> md.Model:
    return translate.mesh(_models.with_stages(_models.tunnel(), 2))


def _rich() -> md.Model:
    m = _model()
    return replace(m, ssr=md.SsrSettings(**CHANGES),
                   materials=tuple(replace(x, ssr=False) for x in m.materials),
                   solver=replace(m.solver, cpu_percent=25),
                   ssr_areas=(md.SsrArea("a", md.SSR_EXCLUSION, SQUARE),
                              md.SsrArea("b", md.SSR_EXCLUSION, ((3.0, 0.0), (4.0, 0.0),
                                                                 (3.0, 1.0)))))


def _refused(text, *words):
    try:
        ogr_file.loads(text)
    except ogr_file.FileFormatError as err:
        for w in words:
            assert w in str(err), (w, str(err))
        return
    raise AssertionError("accepted")


class TestTheDefaults:
    def test_are_the_engines(self):
        s, engine = md.SsrSettings(), sr.Settings()
        assert s.active is False and s.stage is None
        assert s.engine() == engine
        assert set(ogr_file.SSR_KEYS) == {f.name for f in fields(md.SsrSettings)}
        assert md.Material("x").ssr is True and md.SolverSettings().cpu_percent == 50
        assert md.Model().ssr == s and md.Model().ssr_areas == ()

    def test_the_engine_settings_carry_every_field(self):
        assert md.SsrSettings(**CHANGES).engine() == sr.Settings(
            CHANGES["mode"], CHANGES["initial"], CHANGES["step"], CHANGES["tolerance"],
            CHANGES["final"], CHANGES["f_min"], CHANGES["f_max"], CHANGES["max_trials"])


class TestTheFile:
    def test_version_4_keeps_everything(self):
        m = _rich()
        text = ogr_file.dumps(m)
        d = json.loads(text)
        assert d["format_version"] == 18 == ogr_file.FORMAT_VERSION     # 18 since spec 022, part F
        assert d["ssr"] == CHANGES and d["solver"]["cpu_percent"] == 25
        assert [x["ssr"] for x in d["materials"]] == [False]
        assert [(a["id"], a["kind"]) for a in d["ssr_areas"]] == [("a", "exclusion"),
                                                                  ("b", "exclusion")]
        back = ogr_file.loads(text)
        assert back == m and ogr_file.dumps(back) == text

    def test_a_version_3_is_read_with_the_defaults(self):
        m = _rich()
        d = _format.as_version_3(json.loads(ogr_file.dumps(m)))
        old = ogr_file.loads(json.dumps(d))
        assert old.ssr == md.SsrSettings() and old.ssr_areas == ()
        assert all(x.ssr for x in old.materials) and old.solver.cpu_percent == 50
        assert old == replace(m, ssr=md.SsrSettings(), ssr_areas=(),
                              materials=tuple(replace(x, ssr=True) for x in m.materials),
                              solver=replace(m.solver, cpu_percent=50))
        assert json.loads(ogr_file.dumps(old))["format_version"] == 18

    def test_a_version_3_with_a_key_of_the_4(self):
        d = _format.as_version_3(json.loads(ogr_file.dumps(_rich())))
        for change, where in ((lambda d: d.update(ssr={}), "ssr"),
                              (lambda d: d["materials"][0].update(ssr=True), "materials, 0"),
                              (lambda d: d["solver"].update(cpu_percent=50), "solver")):
            bad = json.loads(json.dumps(d))
            change(bad)
            _refused(json.dumps(bad), where)

    def test_refused_by_name(self):
        d = json.loads(ogr_file.dumps(_rich()))
        for change, where in (
                (lambda d: d["ssr"].update(active="yes"), "ssr, active"),
                (lambda d: d["ssr"].update(stage=2), "ssr, stage"),
                (lambda d: d["ssr"].update(tolerance="0.01"), "ssr, tolerance"),
                (lambda d: d["ssr"].update(max_trials=4.0), "ssr, max_trials"),
                (lambda d: d["ssr"].update(extra=1), "ssr"),
                (lambda d: d["ssr_areas"][0].update(kind=1), "ssr_areas, 0, kind"),
                (lambda d: d["ssr_areas"][0]["vertices"].append("x"), "ssr_areas, 0, vertex 4"),
                (lambda d: d["materials"][0].update(ssr=1), "materials, 0, ssr"),
                (lambda d: d["solver"].update(cpu_percent=50.0), "solver, cpu_percent")):
            bad = json.loads(json.dumps(d))
            change(bad)
            _refused(json.dumps(bad), where)


class TestTheFingerprint:
    def test_changes_with_each_field(self):
        base = _model()
        before = fingerprint.model_fingerprint(base)
        seen = {before}
        for name, value in CHANGES.items():
            fp = fingerprint.model_fingerprint(replace(base, ssr=md.SsrSettings(**{name: value})))
            assert fp not in seen, name
            seen.add(fp)
        unmarked = replace(base, materials=(replace(base.materials[0], ssr=False),))
        seen.add(fingerprint.model_fingerprint(unmarked))
        area = md.SsrArea("a", md.SSR_SEARCH, SQUARE)
        for areas in ((area,), (replace(area, kind=md.SSR_EXCLUSION),),
                      (replace(area, vertices=SQUARE[:3] + ((-2.0, 2.5),)),),
                      (area, replace(area, id="b", vertices=SQUARE[:3]))):
            fp = fingerprint.model_fingerprint(replace(base, ssr_areas=areas))
            assert fp not in seen, areas
            seen.add(fp)
        assert len(seen) == len(CHANGES) + 6

    def test_not_with_the_processors(self):
        base = _model()
        assert fingerprint.model_fingerprint(
            replace(base, solver=replace(base.solver, cpu_percent=1))) \
            == fingerprint.model_fingerprint(base)
        assert fingerprint.document_fingerprint(
            replace(base, solver=replace(base.solver, cpu_percent=1))) \
            != fingerprint.document_fingerprint(base)

    def test_an_area_is_its_polygon(self):
        base = _model()
        area = md.SsrArea("a", md.SSR_SEARCH, SQUARE)
        fp = fingerprint.model_fingerprint(replace(base, ssr_areas=(area,)))
        for same in (replace(area, id="other"), replace(area, vertices=SQUARE[2:] + SQUARE[:2]),
                     replace(area, vertices=tuple(reversed(SQUARE)))):
            assert fingerprint.model_fingerprint(replace(base, ssr_areas=(same,))) == fp

    def test_the_stage_by_its_place(self):
        base = _model()
        a = replace(base, ssr=md.SsrSettings(stage=base.stages[1].id))
        renamed = replace(a, stages=(base.stages[0], replace(base.stages[1], id="z")),
                          ssr=md.SsrSettings(stage="z"))
        assert fingerprint.model_fingerprint(renamed) == fingerprint.model_fingerprint(a)
