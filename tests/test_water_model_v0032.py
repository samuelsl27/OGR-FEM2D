# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.32 (spec 010, T5 and T8; D3, D5, D10, D11) — the water in the model,
in its file, in its fingerprint, in its edits and in its operations.

Invariants protected:

* **a model without water is the model of before**: no surfaces, the water
  settings of the core (gamma_w 9.81, Hu 1, no automatic Hu, no grid), every
  material without a method;
* **every rule of the water catches what it is for** (``water_surface``,
  ``water``, ``grid``; the census of the model's rules is in
  test_model_input_v009): a surface with one vertex or with x going back; a
  method that is none of the core's; a value given to a method that does
  not read it (rule 7); a method of a surface without one surface per
  stage, with a surface of another kind or with none in any stage (D11: no
  "first of its kind" here); Hu out of [0, 1]; a negative ru, constant u
  (D10: no suction), saturated weight, K or Kz; a saturated weight used and
  not given; gamma_w <= 0; a grid of another kind, of another interpolation
  (D9: no Chugh) or without points;
* **the file keeps all of it, and reads what came before**: version 5
  written and read back gives the same model and the same bytes; a file of
  version 4 is read without water and written back as version 5; a version
  4 with a key of the 5 is refused by name;
* **the fingerprint moves with what moves u, and only with it**: gamma_w,
  the default Hu, a vertex of a surface, its kind, a material's method, its
  surface in a stage, Hu, ru, the grid, the saturated weight, K and Kz move
  it; the name of a surface and its id (renamed everywhere) do not;
* **the edits**: a new surface, a surface changed, refused while a material
  uses it; the water of a material, whose method puts back to their
  defaults the values it does not read; the surface of one stage; a stage
  inserted copies the water of the one before, and a stage deleted takes
  its own away; the water settings; the grid, set, changed and deleted;
* **the operations** reach each of them, one undo step each, and refuse
  what is not the core's by name.
"""
from __future__ import annotations

import json
from dataclasses import replace

import _format
import _models
from ogr_core.api import InvalidArgument, NotFound

from ogr_fem2d import api
from ogr_fem2d.api.workspace import Held
from ogr_fem2d.model import edit, fingerprint, ogr_file, stages
from ogr_fem2d.model import model as md

WT = md.WaterSurface("w1", md.WATER_TABLE, ((0.0, -2.0), (10.0, -3.0), (20.0, -2.5)), "Freático")
PZ = md.WaterSurface("w2", md.PIEZOMETRIC, ((0.0, 1.0), (20.0, 1.0)), "Artesiano")


def _base() -> md.Model:
    return _models.with_stages(_models.layers(), 2)


def _wet() -> md.Model:
    """The two layers with a water table over the top one and a piezometric
    line over the bottom one, a grid, and every water value given."""
    m = replace(_base(), water_surfaces=(WT, PZ),
                water=md.WaterSettings(9.80, 0.9, False, md.WaterGrid(
                    "pressure_head", "idw", ((0.0, -5.0, 3.0), (20.0, -5.0, 4.0),
                                             (10.0, -9.0, 7.5)))))
    top, bottom = m.materials
    top = replace(top, pore_pressure=md.WATER_TABLE, water_surfaces=("w1", "w1"), hu=0.8,
                  sat_unit_weight=20.0, use_sat_unit_weight=True, k=0.6, kz=0.65)
    bottom = replace(bottom, pore_pressure=md.PIEZOMETRIC, water_surfaces=("w2", None),
                     auto_hu=True, use_grid=False)
    return md.validate(replace(m, materials=(top, bottom)))


def _rules(m):
    return [p.rule for p in md.problems(m)]


def _material(m, index, **change):
    mats = list(m.materials)
    mats[index] = replace(mats[index], **change)
    return replace(m, materials=tuple(mats))


class TestWithoutWater:
    def test_the_defaults(self):
        m = _base()
        assert m.water_surfaces == () and m.water == md.WaterSettings()
        assert (m.water.gamma_w, m.water.default_hu, m.water.auto_hu, m.water.grid) == (
            9.81, 1.0, False, None)
        assert all(x.pore_pressure == md.PORE_NONE and x.water_surfaces == ()
                   and not x.use_sat_unit_weight for x in m.materials)
        assert md.problems(m) == [] and md.problems(_wet()) == []


class TestTheRules:
    def _caught(self, m, rule, where):
        found = [p for p in md.problems(m) if p.rule == rule]
        assert found and any(where in p.where for p in found), [str(p) for p in md.problems(m)]

    def test_the_surfaces(self):
        w = _wet()
        for bad in (replace(WT, vertices=((0.0, 0.0),)),
                    replace(WT, vertices=((0.0, 0.0), (5.0, 1.0), (4.0, 2.0))),
                    replace(WT, kind="drawdown")):
            self._caught(replace(w, water_surfaces=(bad, PZ)), "water_surface", "water surface 'w1'")
        self._caught(replace(w, water_surfaces=(WT, replace(PZ, id="w1"))), "water_surface",
                     "water surface 'w1'")
        # falling x is one level over each x too
        ok = replace(WT, vertices=tuple(reversed(WT.vertices)))
        assert md.problems(replace(w, water_surfaces=(ok, PZ))) == []

    def test_the_water_of_a_material(self):
        w = _wet()
        where = "material 'top'"
        for change in (dict(pore_pressure="fem"),
                       dict(ru=0.3),                                 # rule 7: water table
                       dict(water_surfaces=("w1",)),                 # one per stage
                       dict(water_surfaces=("w2", "w2")),            # a piezometric line
                       dict(water_surfaces=("w9", "w1")),
                       dict(water_surfaces=(None, None)),            # D11
                       dict(hu=1.5), dict(hu=-0.1),
                       dict(sat_unit_weight=-1.0),
                       dict(sat_unit_weight=None),                   # used and not given
                       dict(k=-0.1), dict(kz=float("nan"))):
            self._caught(_material(w, 0, **change), "water", where)
        for change in (dict(pore_pressure=md.PORE_RU, water_surfaces=(), hu=None, ru=-0.1),
                       dict(pore_pressure=md.PORE_CONSTANT, water_surfaces=(), hu=None,
                            constant_u=-5.0),
                       dict(pore_pressure=md.PORE_NONE, water_surfaces=(), hu=None,
                            auto_hu=True)):
            self._caught(_material(w, 0, **change), "water", where)
        for change in (dict(pore_pressure=md.PORE_RU, water_surfaces=(), hu=None, ru=0.5),
                       dict(pore_pressure=md.PORE_CONSTANT, water_surfaces=(), hu=None,
                            constant_u=12.0)):
            assert md.problems(_material(w, 0, **change)) == []

    def test_the_settings_and_the_grid(self):
        w = _wet()
        self._caught(replace(w, water=replace(w.water, gamma_w=0.0)), "water", "water, gamma_w")
        self._caught(replace(w, water=replace(w.water, default_hu=1.1)), "water",
                     "water, default_hu")
        for grid in (replace(w.water.grid, kind="head"), replace(w.water.grid, interpolation="chugh"),
                     replace(w.water.grid, points=()),
                     replace(w.water.grid, points=((0.0, 1.0),))):
            self._caught(replace(w, water=replace(w.water, grid=grid)), "grid", "water grid")


class TestTheFile:
    def test_version_5_keeps_everything(self):
        m = _wet()
        text = ogr_file.dumps(m)
        d = json.loads(text)
        assert d["format_version"] == 18 == ogr_file.FORMAT_VERSION     # 18 since spec 022, part F
        assert [s["id"] for s in d["water_surfaces"]] == ["w1", "w2"]
        assert d["materials"][1]["water"]["water_surfaces"] == {"1": "w2", "2": None}
        assert d["materials"][0]["water"]["water_surfaces"] == {"1": "w1", "2": "w1"}
        assert d["water"]["grid"]["points"][2] == [10.0, -9.0, 7.5]
        back = ogr_file.loads(text)
        assert back == m and ogr_file.dumps(back) == text

    def test_a_version_4_is_read_without_water(self):
        m = _base()
        old = ogr_file.loads(json.dumps(_format.as_version_4(json.loads(ogr_file.dumps(m)))))
        assert old == m
        assert json.loads(ogr_file.dumps(old))["format_version"] == 18

    def test_a_version_4_with_a_key_of_the_5(self):
        d = _format.as_version_4(json.loads(ogr_file.dumps(_base())))
        for change, where in ((lambda d: d.update(water={}), "file"),
                              (lambda d: d["materials"][0].update(water={}), "materials, 0")):
            bad = json.loads(json.dumps(d))
            change(bad)
            try:
                ogr_file.loads(json.dumps(bad))
            except ogr_file.FileFormatError as err:
                assert where in str(err), err
            else:
                raise AssertionError(where)


class TestTheFingerprint:
    def test_what_moves_u_moves_it(self):
        w = _wet()
        f = fingerprint.model_fingerprint(w)
        changes = [
            replace(w, water=replace(w.water, gamma_w=10.0)),
            replace(w, water=replace(w.water, default_hu=1.0)),
            replace(w, water=replace(w.water, auto_hu=True)),
            replace(w, water_surfaces=(replace(WT, vertices=((0.0, -2.0), (20.0, -2.5))), PZ)),
            replace(w, water=replace(w.water, grid=replace(w.water.grid, interpolation="tps"))),
            replace(w, water=replace(w.water, grid=None)),
            _material(w, 1, water_surfaces=("w2", "w2")),
            _material(w, 0, hu=0.7), _material(w, 0, sat_unit_weight=21.0),
            _material(w, 0, use_sat_unit_weight=False), _material(w, 0, k=0.5),
            _material(w, 0, kz=0.5), _material(w, 1, use_grid=True),
            _material(w, 1, auto_hu=False),
        ]
        for k, other in enumerate(changes):
            assert md.problems(other) == [], (k, md.problems(other))
            assert fingerprint.model_fingerprint(other) != f, k

    def test_names_and_ids_do_not(self):
        w = _wet()
        f = fingerprint.model_fingerprint(w)
        assert fingerprint.model_fingerprint(replace(w, water_surfaces=(
            replace(WT, name="Otro"), PZ))) == f
        renamed = replace(w, water_surfaces=(replace(WT, id="a"), replace(PZ, id="b")))
        renamed = _material(_material(renamed, 0, water_surfaces=("a", "a")), 1,
                            water_surfaces=("b", None))
        assert md.problems(renamed) == []
        assert fingerprint.model_fingerprint(renamed) == f


class TestTheEdits:
    def test_surfaces(self):
        m = edit.set_water_surface(_base(), None, vertices=[(0, -2), (20, -3)])
        s = m.water_surfaces[-1]
        assert (s.id, s.kind, s.vertices) == ("w1", md.WATER_TABLE, ((0.0, -2.0), (20.0, -3.0)))
        m = edit.set_water_surface(m, "w1", kind=md.PIEZOMETRIC, name="P")
        assert m.water_surfaces[0].kind == md.PIEZOMETRIC and m.water_surfaces[0].name == "P"
        _refused(lambda: edit.set_water_surface(m, "w1", vertices=[(0, 0), (0, 1)]), "water_surface")
        assert edit.delete_water_surface(m, "w1").water_surfaces == ()
        w = _wet()
        _refused(lambda: edit.delete_water_surface(w, "w1"), "in_use")
        _refused(lambda: edit.delete_water_surface(w, "w9"), "water_surface_unknown")

    def test_the_water_of_a_material(self):
        m = edit.set_water_surface(_base(), "w1", vertices=[(0, -2), (20, -3)])
        _refused(lambda: edit.set_hydraulic(m, "top", pore_pressure=md.WATER_TABLE), "water")
        m = edit.set_hydraulic(m, "top", "w1", pore_pressure=md.WATER_TABLE, hu=0.5)
        top = m.material("top")
        assert top.water_surfaces == ("w1", "w1") and top.hu == 0.5
        # another method puts back what it does not read
        m = edit.set_hydraulic(m, "top", pore_pressure=md.PORE_RU, ru=0.4)
        top = m.material("top")
        assert (top.water_surfaces, top.hu, top.ru) == ((), None, 0.4)
        _refused(lambda: edit.set_hydraulic(m, "top", colour="x"), "argument")
        _refused(lambda: edit.set_hydraulic(m, "top", ru=-1.0), "water")

    def test_the_surface_of_a_stage(self):
        w = _wet()
        m = stages.set_water_surface(w, "bottom", "2", "w2")
        assert m.material("bottom").water_surfaces == ("w2", "w2")
        m = stages.set_water_surface(m, "bottom", "1", None, this_stage_only=True)
        assert m.material("bottom").water_surfaces == (None, "w2")
        _refused(lambda: stages.set_water_surface(w, "bottom", "1", "w1"), "water")
        _refused(lambda: stages.set_water_surface(_base(), "top", "1", None), "water")

    def test_stages_inserted_and_deleted(self):
        w = _wet()
        m = stages.insert_stage(w, 2, "3")
        assert m.material("bottom").water_surfaces == ("w2", None, None)
        m = stages.insert_stage(w, 0, "0")
        assert m.material("bottom").water_surfaces == ("w2", "w2", None)
        assert stages.delete_stage(w, "2").material("bottom").water_surfaces == ("w2",)
        # without its only surface the method would do nothing (D11): refused
        _refused(lambda: stages.delete_stage(w, "1"), "water")

    def test_the_settings_and_the_grid(self):
        m = edit.set_water(_base(), gamma_w=10.0, auto_hu=True)
        assert (m.water.gamma_w, m.water.auto_hu) == (10.0, True)
        _refused(lambda: edit.set_water(m, gamma_w=-1.0), "water")
        _refused(lambda: edit.set_water(m, grid=None), "argument")
        _refused(lambda: edit.set_water_grid(m, kind="total_head"), "grid")
        m = edit.set_water_grid(m, [(0, 0, 1), (1, 0, 2)])
        assert m.water.grid == md.WaterGrid("total_head", "tps", ((0.0, 0.0, 1.0), (1.0, 0.0, 2.0)))
        m = edit.set_water_grid(m, kind="pore_pressure", interpolation="idw")
        assert (m.water.grid.kind, m.water.grid.interpolation) == ("pore_pressure", "idw")
        _refused(lambda: edit.set_water_grid(m, interpolation="chugh"), "grid")
        assert edit.set_water_grid(m, delete=True).water.grid is None


def _refused(fn, rule):
    try:
        fn()
    except md.ModelError as err:
        assert any(p.rule == rule for p in err.problems), [str(p) for p in err.problems]
    else:
        raise AssertionError(f"accepted: expected {rule}")


class TestTheOperations:
    def _ws(self):
        ws = api.workspace()
        return ws, ws.add(Held(_base())).id

    def test_every_one_and_one_step_each(self):
        ws, pid = self._ws()
        out = api.call(ws, "water_surface_set", project_id=pid, vertices=[[0, -2], [20, -3]],
                       name="F")
        assert out["surface"] == "w1"
        api.call(ws, "water_surface_set", project_id=pid, kind="piezometric",
                 vertices=[[0, 1], [20, 1]])
        api.call(ws, "hydraulic_set", project_id=pid, material="top", method="water_table",
                 surface="w1", hu=0.5)
        api.call(ws, "hydraulic_set", project_id=pid, material="top", clear=["hu"])
        api.call(ws, "hydraulic_set", project_id=pid, material="bottom", method="piezometric",
                 surface="w2", auto_hu=True)
        api.call(ws, "hydraulic_stage", project_id=pid, material="bottom", stage="2")
        settings = api.call(ws, "water_settings", project_id=pid, gamma_w=10.0)["settings"]
        assert settings["gamma_w"] == 10.0 and settings["grid"] is None
        api.call(ws, "water_grid_set", project_id=pid, points_xyv=[[0, 0, 1], [1, 0, 2]],
                 kind="pressure_head")
        api.call(ws, "material_set", project_id=pid, material="top", sat_unit_weight=20.0,
                 use_sat_unit_weight=True, k=0.5, kz=0.5)
        m = ws.get(pid).project.model
        top, bottom = m.material("top"), m.material("bottom")
        assert (top.pore_pressure, top.water_surfaces, top.hu) == ("water_table", ("w1", "w1"), None)
        assert bottom.water_surfaces == ("w2", None) and bottom.auto_hu
        assert (top.sat_unit_weight, top.use_sat_unit_weight, top.k, top.kz) == (20.0, True, 0.5, 0.5)
        assert m.water.gamma_w == 10.0 and m.water.grid.kind == "pressure_head"
        api.call(ws, "water_grid_delete", project_id=pid)
        assert ws.get(pid).project.model.water.grid is None
        history = api.call(ws, "project_history", project_id=pid)
        assert len(history["undo"]) == 10, history

    def test_refused_by_name(self):
        ws, pid = self._ws()
        for name, args, word in (
                ("water_surface_set", dict(kind="drawdown", vertices=[[0, 0], [1, 0]]), "drawdown"),
                ("hydraulic_set", dict(material="top", method="seepage"), "seepage"),
                ("hydraulic_set", dict(material="top", hu=0.5, clear=["hu"]), "hu"),
                ("hydraulic_set", dict(material="top", clear=["ru"]), "ru"),
                ("water_grid_set", dict(points_xyv=[[0, 0, 1]], kind="head"), "head"),
                ("water_grid_set", dict(points_xyv=[[0, 0, 1]], interpolation="chugh"), "chugh"),
                ("water_grid_set", dict(points_xyv=[[0, 0]]), "x, y, value")):
            try:
                api.call(ws, name, project_id=pid, **args)
            except (InvalidArgument, NotFound) as err:
                assert word in str(err), (name, err)
            else:
                raise AssertionError(name)
