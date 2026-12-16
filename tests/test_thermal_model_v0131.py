# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.131 (spec 029, part B, T4 to T7) — the thermal analysis of the model,
its file, its fingerprint, its translation stage by stage, its results and
its operations. Against:

* **closed forms** through the model (tests/_thermal_029.py): the plate of
  eight triangles (VER-THM-01, model 1), 200 C; the flux at the end of a
  bar (VER-THM-03), through the whole calculation and its results file;
* **identities**: the file read back to the same model and the same bytes,
  and a file of version 25 read with no heat; the fingerprint, the same
  without a thermal analysis (whatever is defined) and with the names and
  the sections changed, another with the heat enabled; the balance of the
  results equal to the heat across a section that closes the domain; the
  stages inserted and deleted with their conditions;
* **the rules**: what the model refuses (D6-D16, D18), each with where;
* **rule 7**: every setting of the model moves the number.

Mutations (v0.0.131, by hand, each makes a test fail): (1) the vertex not
ruling over the span at its node; (2) the copies of a joint not taken as
one node; (3) the initial temperature of a material ignored; (4) the
function of a condition not passed to the engine; (5) the thermal
conditions left out of the insertion of a stage; (6) the sections in the
fingerprint; (7) the normal of a section to its right.
"""
from __future__ import annotations

import json
import math
import tempfile
from dataclasses import replace
from pathlib import Path

import h5py
import numpy as np

import _format
import _thermal_029 as ref
from ogr_core.api import InvalidArgument
from ogr_core.api import OgrApiError as ApiError
from ogr_fem2d import api
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import edit, fingerprint, ogr_file, stages, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.model import thermal as mt
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import drawing, store
from ogr_fem2d.results import thermal as rt


def rectangle(w, h, nx, ny, bid="e"):
    return md.Boundary(bid, md.EXTERNAL, ((0.0, 0.0), (w, 0.0), (w, h), (0.0, h)), True,
                       tuple(md.SegmentAttr(k, None, d) for k, d in
                             ((0, nx), (1, ny), (2, nx), (3, ny))))


def sides(w, h, bid="e"):
    return {"base": md.Span(bid, (0.0, 0.0), (w, 0.0)), "right": md.Span(bid, (w, 0.0), (w, h)),
            "top": md.Span(bid, (w, h), (0.0, h)), "left": md.Span(bid, (0.0, h), (0.0, 0.0))}


def model(w=1.0, h=1.0, nx=2, ny=2, npe=3, prop=None, stages_=("1",), **settings):
    prop = md.ThermalProperty(conductivity=10.0) if prop is None else prop
    return md.Model(
        boundaries=(rectangle(w, h, nx, ny),),
        materials=(md.Material("m", "Terreno", 1e4, 0.3, thermal=prop),),
        stages=tuple(md.Stage(s, s) for s in stages_),
        assignments=(md.Assignment((0.5 * w, 0.5 * h), "m", (False,) * len(stages_)),),
        mesh_settings=g.MeshSettings(kind=g.MAPPED, nodes_per_element=npe),
        thermal=md.ThermalSettings(enabled=True, **settings))


def plate(npe=3, n=2):
    m = model(nx=n, ny=n, npe=npe)
    s = sides(1.0, 1.0)
    m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, 500.0, span=s["top"])
    for k in ("left", "base", "right"):
        m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, 100.0, span=s[k])
    for v in ((0.0, 1.0), (1.0, 1.0)):
        m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, 500.0, vertex=v)
    return translate.mesh(m)


def bar(steps=100):
    m = model(20.0, 1.0, 400, 1, 4, md.ThermalProperty(conductivity=1.0, capacity=1.0),
              transient=True, initial_temperature=0.0, steps=steps)
    m = replace(m, stages=(md.Stage("1", "1", time=1.0),))
    m = edit.add_thermal_condition(m, md.THERMAL_FLUX, 1.0, span=sides(20.0, 1.0)["left"])
    m = edit.add_history_points(m, [(0.0, 0.5), (1.0, 0.5)], "p")
    return translate.mesh(m)


def heat(m):
    return list(mt.stages(m))


def node_at(m, p):
    return [i for i, q in enumerate(m.mesh.nodes) if tuple(q) == p][0]


def refuses(fn, *words):
    try:
        fn()
    except (md.ModelError, ApiError) as exc:
        text = str(exc)
        assert all(w in text for w in words), text
        return
    raise AssertionError("not refused")


class TestTheModel:
    def test_the_rules(self):
        m = model()
        bad = [
            (dict(thermal=md.ThermalSettings(theta=0.4)), "theta"),
            (dict(thermal=md.ThermalSettings(steps=0)), "steps"),
            (dict(thermal=md.ThermalSettings(growth=0.9)), "growth"),
            (dict(thermal=md.ThermalSettings(initial="rejilla")), "initial field"),
            (dict(materials=(replace(m.materials[0], thermal=md.ThermalProperty(
                conductivity=-1.0)),)), "conductivity"),
            (dict(materials=(replace(m.materials[0], thermal=md.ThermalProperty(
                table=((5.0, 1.0), (1.0, 2.0)))),)), "increase"),
            (dict(thermal_conditions=(md.ThermalCondition(
                md.THERMAL_FLUX, vertex=(0.0, 0.0), active=(True,), values=(1.0,)),)), "span"),
            (dict(thermal_conditions=(md.ThermalCondition(
                md.THERMAL_TEMPERATURE, vertex=(0.0, 0.0), active=(True,), values=(1.0,),
                h=2.0),)), "only a convection"),
            (dict(thermal_conditions=(md.ThermalCondition(
                md.THERMAL_TEMPERATURE, vertex=(0.0, 0.0), active=(True,), values=(1.0,),
                function="nada"),)), "does not exist"),
            (dict(thermal_conditions=(md.ThermalCondition(
                md.THERMAL_TEMPERATURE, vertex=(0.0, 0.0), active=(True,), values=()),)),
             "one value"),
            (dict(heat_sections=(md.HeatSection(((0.0, 0.0),)),)), "two points"),
        ]
        assert md.problems(m) == []
        for changes, word in bad:
            found = [p for p in md.problems(replace(m, **changes)) if p.rule == "thermal"]
            assert found and any(word in p.message for p in found), (word, found)

    def test_the_edits(self):
        m = model(stages_=("a", "b"))
        s = sides(1.0, 1.0)
        m = edit.set_time_function(m, "f", kind=md.FUNCTION_TABLE, points=((0, 1), (1, 2)))
        m = edit.add_thermal_condition(m, md.THERMAL_CONVECTION, 5.0, span=s["top"], h=3.0,
                                       function="f")
        m = edit.set_thermal_condition(m, 0, values=(5.0, 7.0), active=(True, False))
        assert m.thermal_conditions[0].values == (5.0, 7.0)
        refuses(lambda: edit.delete_time_function(m, "f"), "thermal condition 0")
        m2 = stages.insert_stage(m, 1, "c")
        assert m2.thermal_conditions[0].values == (5.0, 5.0, 7.0)
        assert stages.delete_stage(m2, "c").thermal_conditions == m.thermal_conditions
        refuses(lambda: edit.delete_boundary(m, "e"), "thermal condition 0")
        assert edit.delete_boundary(m, "e", with_dependents=True).thermal_conditions == ()
        moved = edit.move_vertex(m, (1.0, 1.0), (1.5, 1.0))
        assert moved.thermal_conditions[0].span.start == (1.5, 1.0)
        m = edit.set_material_thermal(m, "m", table=((0.0, 1.0), (10.0, 2.0)), capacity=2e6)
        assert m.materials[0].thermal.table == ((0.0, 1.0), (10.0, 2.0))
        assert edit.set_material_thermal(m, "m", clear=True).materials[0].thermal is None
        m = edit.add_heat_section(m, [(0.5, 0.0), (0.5, 1.0)], "s")
        assert edit.delete_heat_section(m, 0).heat_sections == ()
        refuses(lambda: edit.set_thermal(m, theta=2.0), "theta")


class TestTheFile:
    def test_back_to_the_same_model_and_bytes(self):
        m = plate()
        m = edit.set_material_thermal(m, "m", table=((0.0, 9.0), (100.0, 11.0)), capacity=2e6,
                                      source=3.0, initial=12.0, ratio=0.5, angle=20.0)
        m = edit.set_thermal(m, transient=True, initial_temperature=4.0, theta=0.7, lumped=True,
                             steps=7, growth=1.2, tolerance=1e-6, max_iterations=9)
        m = edit.add_heat_section(m, [(0.5, 0.0), (0.5, 1.0)], "s")
        text = ogr_file.dumps(m)
        back = ogr_file.from_dict(json.loads(text))
        assert back == m and ogr_file.dumps(back) == text
        d = json.loads(text)
        assert d["format_version"] == 33 and d["thermal"]["steps"] == 7
        assert d["materials"][0]["thermal"]["table"] == [[0.0, 9.0], [100.0, 11.0]]

    def test_a_file_of_version_25(self):
        d = _format.without_26(json.loads(ogr_file.dumps(plate())))
        d["format_version"] = 25
        back = ogr_file.from_dict(d)
        assert back.thermal == md.ThermalSettings() and back.thermal_conditions == ()
        assert back.materials[0].thermal is None


class TestTheFingerprint:
    def test_out_without_a_thermal_analysis(self):
        m = plate()
        off = edit.set_thermal(m, enabled=False)
        bare = replace(off, thermal_conditions=(), materials=(
            replace(off.materials[0], thermal=None),), thermal=md.ThermalSettings())
        assert fingerprint.model_fingerprint(off) == fingerprint.model_fingerprint(bare)
        assert fingerprint.model_fingerprint(m) != fingerprint.model_fingerprint(off)

    def test_what_moves_it(self):
        m = plate()
        base = fingerprint.model_fingerprint(m)
        named = edit.set_thermal_condition(m, 0, name="arriba")
        cut = edit.add_heat_section(m, [(0.5, 0.0), (0.5, 1.0)], "s")
        assert fingerprint.model_fingerprint(named) == base
        assert fingerprint.model_fingerprint(cut) == base
        hotter = edit.set_thermal_condition(m, 0, values=(600.0,))
        assert fingerprint.model_fingerprint(hotter) != base
        m = edit.set_time_function(m, "f", kind=md.FUNCTION_TABLE, points=((0, 1), (1, 2)))
        f1 = edit.set_thermal_condition(m, 0, function="f")
        f2 = edit.set_time_function(f1, "f", points=((0, 1), (1, 3)))
        assert len({fingerprint.model_fingerprint(x) for x in (m, f1, f2)}) == 3


class TestTheTranslation:
    def test_the_plate_through_the_model(self):
        for npe in (3, 6):
            m = plate(npe)
            (st,) = heat(m)
            assert abs(st.temperature[node_at(m, (0.5, 0.5))] - 200.0) < 1e-9
            assert st.converged and st.notes["mode"] == "steady" and "adiabatic" in st.notes

    def test_the_vertex_rules_over_the_span(self):
        m = plate()
        (st,) = heat(m)
        assert st.temperature[node_at(m, (0.0, 1.0))] == 500.0
        clash = edit.delete_thermal_condition(m, 4)          # the vertex at (0, 1)
        refuses(lambda: heat(clash), "thermal condition 0 and thermal condition 1",
                "(0.0, 1.0)")

    def test_a_joint_does_not_insulate(self):
        """D4: the copies of a node that a joint splits are one node of the
        heat: a linear profile crosses the joint whole."""
        ext = md.Boundary("e", md.EXTERNAL, ((0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (2.0, 1.0),
                                             (1.0, 1.0), (0.0, 1.0)), True, ())
        m = model(2.0, 1.0, 4, 2, 6)
        m = replace(m, mesh_settings=g.MeshSettings(kind="uniform", nodes_per_element=6,
                                                    size=0.25),
                    boundaries=(ext, md.Boundary("j", md.JOINT, ((1.0, 0.0), (1.0, 1.0)), False,
                                                 ())),
                    joint_properties=(md.JointProperty("jp", "J"),),
                    joints=(md.Joint("j", "jp", installed=(True,), slips=(True,)),))
        m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, 0.0,
                                       span=md.Span("e", (0.0, 1.0), (0.0, 0.0)))
        m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, 10.0,
                                       span=md.Span("e", (2.0, 0.0), (2.0, 1.0)))
        m = translate.mesh(m)
        assert m.mesh.copies
        (st,) = heat(m)
        x = np.array(m.mesh.nodes)[:, 0]
        assert np.nanmax(np.abs(st.temperature - 5.0 * x)) < 1e-12

    def test_what_it_refuses(self):
        m = plate()
        refuses(lambda: heat(edit.set_material_thermal(m, "m", clear=True)), "'m'",
                "conductivity")
        t = edit.set_thermal(m, transient=True)
        refuses(lambda: mt.check(t), "time")
        t = stages.set_stage_time(t, "1", 10.0)
        refuses(lambda: mt.check(t), "heat capacity")
        t = edit.set_material_thermal(t, "m", capacity=1e6)
        refuses(lambda: mt.check(t), "initial temperature")
        assert mt.check(edit.set_material_thermal(t, "m", initial=5.0)) is None
        lone = replace(m, thermal_conditions=())
        refuses(lambda: mt.check(lone), "not unique")

    def test_the_initial_field_and_the_function(self):
        m = bar(steps=4)
        a = heat(m)[0]
        b = heat(edit.set_material_thermal(m, "m", initial=3.0))[0]
        assert np.nanmax(np.abs(b.temperature - a.temperature - 3.0)) < 1e-12
        m = edit.set_time_function(m, "f", kind=md.FUNCTION_TABLE, points=((0, 0), (1, 2)))
        c = heat(edit.set_thermal_condition(m, 0, function="f"))[0]
        # the flux grows from 0 to 2: with theta = 1 each step takes the flux at its end,
        # 0.25 (0.5 + 1 + 1.5 + 2) = 1.25, and all of it is stored
        assert abs(c.notes["balance"]["flux"] - 1.25) < 1e-12
        assert abs(c.notes["balance"]["stored"] - 1.25) < 1e-9
        assert abs(a.notes["balance"]["stored"] - 1.0) < 1e-9

    def test_a_steady_start(self):
        m = model(1.0, 0.5, 8, 1, 4, md.ThermalProperty(conductivity=1.0, capacity=1.0),
                  transient=True, initial=md.THERMAL_STEADY, steps=5)
        s = sides(1.0, 0.5)
        m = replace(m, stages=(md.Stage("1", "1", time=2.0),))
        m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, 0.0, span=s["left"])
        m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, 4.0, span=s["right"])
        (st,) = heat(translate.mesh(m))
        x = np.array(translate.mesh(m).mesh.nodes)[:, 0]
        assert np.nanmax(np.abs(st.temperature - 4.0 * x)) < 1e-12        # it stays there
        assert st.notes["initial"].startswith("the steady state")

    def test_the_domain_and_the_stages(self):
        m = bar(steps=4)
        m = replace(m, stages=(md.Stage("1", "1", time=1.0), md.Stage("2", "2", time=3.0)),
                    assignments=tuple(replace(a, excavated=(False, False))
                                      for a in m.assignments),
                    thermal_conditions=tuple(replace(c, active=(True, False),
                                                     values=(1.0, 1.0))
                                             for c in m.thermal_conditions))
        one, two = heat(m)
        assert two.notes["initial"] == "the end of the stage before"
        assert abs(two.notes["balance"]["stored"]) < 1e-12          # nothing enters after
        assert np.allclose(two.times[[0, -1]], [1.0, 3.0])
        assert one.history.shape == (5, 2) and two.history.shape == (5, 2)
        assert two.history[0, 0] == one.history[-1, 0]


class TestTheResults:
    def test_the_bar_through_the_calculation(self):
        m = bar()
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "m.ogrfem2d"
            ogr_file.write(m, path)
            assert calc.calculate(m, path, RUST).status == "complete"
            r = calc.open_results(path, m).results
            store.read(calc.results_path(path))          # its shapes checked, or it raises
            tv = rt.ThermalView(r, 0)
            for x in (0.0, 0.5, 1.0, 2.0):
                assert abs(tv.at("temperature", x, 0.5) - float(ref.half_space_flux(x, 1.0))) \
                    < 0.002 * 1.1284
            b = tv.balance()
            assert abs(b["flux"] - 1.0) < 1e-12 and abs(b["stored"] - 1.0) < 1e-9
            # what crosses x = 0.5 to the right is the heat stored beyond it (the left side of
            # a line drawn downwards)
            right = tv.section([(0.5, 1.0), (0.5, 0.0)])
            left = tv.section([(0.5, 0.0), (0.5, 1.0)])
            assert right > 0.0 and abs(left + right) < 1e-12
            times, values = tv.history()
            assert len(times) == 101 and values[-1, 0] == tv.at("temperature", 0.0, 0.5)
            f = drawing.field(r and _view(r, 0), "temperature")
            assert abs(np.nanmax(f.values) - values[-1, 0]) < 1e-12
            assert drawing.value_range(_view(r, 0), "heat_flux_x")[1] > 0.0
            with h5py.File(calc.results_path(path), "r") as h:
                deciding = [row[0].decode() for row in h["deciding"][()]]
            assert any("heat: theta" in w for w in deciding)

    def test_without_a_thermal_analysis_nothing_is_written(self):
        m = edit.set_thermal(plate(), enabled=False)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "m.ogrfem2d"
            ogr_file.write(m, path)
            calc.calculate(m, path, RUST)
            r = calc.open_results(path, m).results
            assert r.thermal(0) is None
            with h5py.File(calc.results_path(path), "r") as h:
                deciding = [row[0].decode() for row in h["deciding"][()]]
            assert not any(w.startswith("heat") for w in deciding)

    def test_a_section_that_closes_the_domain(self):
        """The heat across a section that closes the domain tends to what the
        imposed temperatures take out (a plate at 100 C all around with a
        source of 50 W/m3): the flux of the elements is not conservative,
        their reactions are (measured: 4.6 %, 1.4 %, 0.4 % with 4, 8 and 16
        divisions). Across its middle, nothing, by symmetry."""
        errors = []
        for n in (4, 8, 16):
            m = model(nx=n, ny=n, npe=6)
            for s in sides(1.0, 1.0).values():
                m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, 100.0, span=s)
            m = translate.mesh(edit.set_material_thermal(m, "m", source=50.0))
            (st,) = heat(m)
            tv = rt.ThermalView(None, 0, rt.as_stored(st), m.mesh.nodes, m.mesh.elements)
            e = 1e-9
            ring = [(e, e), (1 - e, e), (1 - e, 1 - e), (e, 1 - e), (e, e)]
            inwards = tv.section(ring)            # to the left of anticlockwise: inwards
            assert abs(st.notes["balance"]["fixed"] + 50.0) < 1e-9
            errors.append(abs(inwards + 50.0) / 50.0)
            assert abs(tv.section([(0.5, 0.0), (0.5, 1.0)])) < 1e-9
        assert errors[0] < 0.06 and errors[1] < errors[0] / 2 and errors[2] < errors[1] / 2


def _view(r, k):
    from ogr_fem2d.results.queries import View
    return View(r, k)


class TestTheOperations:
    def test_the_whole_work(self):
        m = model(20.0, 1.0, 100, 1, 4, prop=None)
        m = replace(m, thermal=md.ThermalSettings(), materials=(
            replace(m.materials[0], thermal=None),))
        with tempfile.TemporaryDirectory() as d:
            ogr_file.write(m, Path(d) / "m.ogrfem2d")
            ws = api.workspace(workdir=d)
            pid = api.call(ws, "project_open", path="m.ogrfem2d")["project_id"]

            def c(name, /, **kw):
                return api.call(ws, name, project_id=pid, **kw)
            try:
                got = c("thermal_settings", enabled=True, transient=True, initial_temperature=0.0,
                        steps=50)
                assert got["settings"]["steps"] == 50
                c("thermal_property_set", material="m", conductivity=1.0, capacity=1.0)
                c("stage_time", stage="1", time=1.0)
                got = c("thermal_condition_set", kind="flux", value=1.0, boundary="e",
                        start=[0, 1], end=[0, 0])
                assert got["condition"] == 0
                c("heat_section_set", vertices=[[0.5, 0], [0.5, 1]], name="s")
                c("history_point_add", at=[0, 0.5], name="p")
                c("mesh_generate")
                run = c("thermal_run")
                assert run["stages"][0]["sections"][0]["heat"] < 0.0
                c("project_save")
                job = c("analysis_run", wait=300)
                assert job["state"] == "done", job
                got = c("thermal_results")
                assert abs(got["balance"]["stored"] - 1.0) < 1e-9
                assert got["history"]["points"][0]["name"] == "p"
                line = c("results_query", quantity="temperature", kind="line",
                         points_xy=[[0, 0.5], [2, 0.5]], n=5)
                assert line["rows"][0]["value"] > line["rows"][-1]["value"] > 0.0
                at = c("results_query", quantity="heat_flux_x", kind="at", x=0.5, y=0.5)
                assert at["unit"] == "W/m²" and at["rows"][0]["value"] > 0.0
                assert c("thermal_section", vertices=[[0.5, 0], [0.5, 1]])["heat"] < 0.0
                text = json.dumps(c("results_report", format="text"), ensure_ascii=False,
                                  default=str)
                assert "heat: the steps of a stage" in text
                try:
                    c("results_query", quantity="temperature", kind="nodes")
                except InvalidArgument as err:
                    assert "polyline" in str(err)
                else:
                    raise AssertionError("not refused")
                for name, kw in (("thermal_condition_delete", dict(condition=0)),
                                 ("heat_section_delete", dict(section=0))):
                    c(name, **kw)
                assert "Delete heat transfer section" in c("project_history")["undo"]
            finally:
                ws.shutdown()


class TestEverySettingMovesTheNumber:
    """Rule 7 through the model: each setting changed alone moves the heat."""

    def test_rule_7(self):
        m = bar(steps=6)
        m = edit.set_material_thermal(m, "m", table=((0.0, 1.0), (2.0, 1.5)))
        plain = heat(m)[0].temperature

        def moves(other):
            assert np.nanmax(np.abs(heat(other)[0].temperature - plain)) > 1e-9

        for changes in (dict(theta=0.5), dict(lumped=True), dict(steps=9), dict(growth=1.3),
                        dict(tolerance=0.3), dict(max_iterations=1), dict(initial_temperature=1.0)):
            moves(edit.set_thermal(m, **changes))
        # k2/k1 alone does not move a field along k1 (the bar): with an angle it does
        for changes in (dict(ratio=0.5, angle=30.0), dict(capacity=2.0), dict(source=1.0), dict(initial=2.0),
                        dict(table=())):
            moves(edit.set_material_thermal(m, "m", conductivity=1.0, **changes))
        steady = edit.set_thermal(m, initial=md.THERMAL_STEADY)
        steady = edit.add_thermal_condition(steady, md.THERMAL_TEMPERATURE, 0.0,
                                            span=sides(20.0, 1.0)["right"])
        moves(steady)
