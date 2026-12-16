# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.167 (spec 035, part B, T6 to T10) — the special thermal boundaries in the
model, the file, the results and the operations. Against:

* **the joint** (D3-D6): the column of case 090 with a conductance, perfect
  and none, at the resistances in series (``_boundaries_035``); without a
  joint that insulates, the nodes of the heat are ``canonical_nodes`` (the
  same as before spec 035); the rules (rule 7) and the transient whose joint
  is installed later;
* **the grid and the static temperature** (D7, D8, D10): the start of a
  transient read from a grid by elevation and from a plane by the thin
  plate spline, exactly; the static stages with their materials; the rules;
* **the conditions** (D9, D12, D13, D15): the n-factors, the thermosyphon
  and the surface balance through the model, with what goes with the result;
  the steady column of case 091 at the root of its equation; the rules;
* **the file 34** (D24): the round trip, a file of version 33, and the
  fingerprint (in only what is used);
* **the operations**.

Mutations (v0.0.167, by hand, each makes a test fail): (1) ``heat_nodes``
joining the faces of the joints that insulate too; (2) the conductance of
every contact 1; (3) the grid read at the centre of the element for all its
nodes; (4) the n-factors left out of ``stage_conditions``; (5) ``static`` left
out of the file.
"""
from __future__ import annotations

import json
from dataclasses import replace

import numpy as np

import _boundaries_035 as ref
import _boundaries_models as bm
import _format
from ogr_core.api import OgrApiError as ApiError
from ogr_fem2d import api
from ogr_fem2d.model import edit, fingerprint, ogr_file, translate
from ogr_fem2d.model import flow as fl
from ogr_fem2d.model import model as md
from ogr_fem2d.model import thermal as mt


def heat(m):
    return list(mt.stages(m))


def refuses(fn, *words):
    try:
        fn()
    except (md.ModelError, ApiError) as exc:
        text = str(exc)
        assert all(w in text for w in words), text
        return
    raise AssertionError("not refused")


def problems(m):
    return " | ".join(f"{w}: {y}" for w, y in mt.problems(m))


# ------------------------------------------------------------------ the joint
class TestTheJoint:
    def test_the_three_insulations_at_the_series(self):
        for ins, h in (("conductance", 1.0), ("conductance", 4.0), ("perfect", 0.0),
                       ("none", None)):
            m = bm.column090(ins, h if h else 1.0)
            (st,) = heat(m)
            y = np.array(m.mesh.nodes)[:, 1]
            if ins == "none":
                want, q = ref.series(y, 0.0, 10.0, 2.0, 2.0, 1.0, 0.5, 1e300)
            else:
                want, q = ref.series(y, 0.0, 10.0, 2.0, 2.0, 1.0, 0.5, h)
                upper = [c for cs in m.mesh.copies.values() for c in cs]
                want[upper] = 10.0 - q * 1.0 / 0.5
            assert np.max(np.abs(st.temperature - want)) < 1e-9, (ins, h)
            if ins != "none":
                assert st.notes["insulation"]["properties"]["jp"]["insulation"] == ins
            else:
                assert "insulation" not in st.notes

    def test_without_insulation_the_nodes_of_before(self):
        m = bm.column090("none")
        ctx = translate.context(m)
        assert np.array_equal(mt.heat_nodes(ctx, 0), fl.canonical_nodes(m.mesh))
        m = bm.column090("perfect")
        ctx = translate.context(m)
        nodes = mt.heat_nodes(ctx, 0)
        assert not np.array_equal(nodes, fl.canonical_nodes(m.mesh))
        for original, copies in m.mesh.copies.items():
            assert nodes[original] == original and all(nodes[c] == c for c in copies)

    def test_the_rules(self):
        m = bm.column090("conductance", 1.0)
        p = m.joint_properties[0]
        assert "no default" in " ".join(md.joint_property_problems(replace(p, conductance=None)))
        assert "rule 7" in " ".join(md.joint_property_problems(
            replace(p, insulation="perfect")))
        assert "insulation" in " ".join(md.joint_property_problems(
            replace(p, insulation="thick")))
        assert md.joint_property_problems(p) == []

    def test_a_joint_installed_in_a_transient_later_is_refused(self):
        m = bm.column090("perfect", transient=True, steps=3)
        m = replace(m, stages=(md.Stage("1", "1", time=86400.0), md.Stage("2", "2", time=2 * 86400.0)),
                    assignments=tuple(replace(a, excavated=(False, False)) for a in m.assignments),
                    joints=(replace(m.joints[0], installed=(False, True), slips=(False, True)),),
                    thermal_conditions=tuple(replace(c, active=(True, True), values=c.values * 2)
                                             for c in m.thermal_conditions))
        refuses(lambda: mt.check(m), "installed in a transient")

    def test_the_conductance_moves_the_number(self):
        a = heat(bm.column090("conductance", 1.0))[0].temperature
        b = heat(bm.column090("conductance", 2.0))[0].temperature
        assert np.nanmax(np.abs(a - b)) > 0.1

    def test_a_transient_keeps_its_balance(self):
        (st,) = heat(bm.column090("conductance", 1.0, transient=True, steps=10))
        b = st.notes["balance"]
        entered = sum(v for k, v in b.items() if k != "stored")
        assert abs(b["stored"] - entered) < 1e-6 * abs(b["stored"])


# ------------------------------------------------------------------ the grid and the static
def _grid_column(method, points, transient=True):
    m = bm.column091()
    m = edit.set_temperature_grid(m, "g", points, method)
    m = edit.set_material_thermal(m, "suelo", grid="g", capacity=2.0e6)
    m = edit.set_thermal(m, transient=True, lumped=True, steps=2)
    from ogr_fem2d.model import stages as st
    return st.set_stage_time(m, "1", 3600.0)


class TestTheGrid:
    def test_the_start_by_elevation_is_exact(self):
        m = _grid_column("linear_by_elevation", [(0.0, 0.0, 2.0), (0.0, 5.0, 4.0),
                                                 (0.0, 10.0, -1.0)])
        ctx = translate.context(m)
        system, on, mats, _i = mt._system(ctx, 0, ctx.active_elements(0),
                                          mt.heat_nodes(ctx, 0), True)
        said: dict = {}
        t0 = mt._initial(m, system, on, mats, said)
        y = np.array(m.mesh.nodes)[:, 1]
        want = np.interp(y, [0.0, 5.0, 10.0], [2.0, 4.0, -1.0])
        assert np.max(np.abs(t0 - want)) < 1e-12
        assert said["materials"]["suelo"] == {"grid": "g", "method": "linear_by_elevation"}

    def test_a_plane_by_the_thin_plate_spline(self):
        pts = [(x, y, 1.0 + 0.5 * x - 0.3 * y) for x, y in
               ((0, 0), (1, 0), (0, 10), (1, 10), (0.5, 4))]
        m = _grid_column("thin_plate_spline", pts)
        ctx = translate.context(m)
        system, on, mats, _i = mt._system(ctx, 0, ctx.active_elements(0),
                                          mt.heat_nodes(ctx, 0), True)
        xy = np.array(m.mesh.nodes)
        t0 = mt._initial(m, system, on, mats)
        assert np.max(np.abs(t0 - (1.0 + 0.5 * xy[:, 0] - 0.3 * xy[:, 1]))) < 1e-9

    def test_the_rules(self):
        m = bm.column091()
        bad = edit.set_temperature_grid(m, "g", [(0, 0, 1)], "linear_by_elevation")
        assert "method" in problems(replace(bad, temperature_grids=(
            replace(bad.temperature_grids[0], method=""),)))
        refuses(lambda: edit.set_material_thermal(m, "suelo", grid="nada"), "'nada'")
        refuses(lambda: edit.set_material_thermal(bad, "suelo", grid="g", initial=1.0),
                "rule 7")
        refuses(lambda: edit.delete_temperature_grid(
            edit.set_material_thermal(bad, "suelo", grid="g"), "g"), "'suelo'")


class TestTheStatic:
    def _two(self):
        m = bm.column091()
        m = replace(m, thermal_conditions=())
        m = edit.set_thermal(m, static=True)
        m = edit.set_material_thermal(m, "suelo", initial=7.0)
        return m

    def test_every_stage_takes_its_temperature(self):
        (st,) = heat(self._two())
        assert st.notes["mode"] == "static" and st.converged
        assert np.allclose(st.temperature, 7.0)
        assert st.notes["given"]["materials"]["suelo"] == {"own": 7.0}
        assert np.allclose(st.gradient[np.isfinite(st.gradient[:, 0])], 0.0)

    def test_the_rules(self):
        m = self._two()
        assert "not transient" in problems(replace(m, thermal=replace(m.thermal, transient=True)))
        cond = edit.add_thermal_condition(replace(m, thermal=replace(m.thermal, static=False)),
                                          md.THERMAL_TEMPERATURE, 1.0,
                                          span=md.Span("e", (0.0, 0.0), (1.0, 0.0)))
        assert "rule 7" in problems(replace(cond, thermal=replace(cond.thermal, static=True)))
        refuses(lambda: heat(edit.set_material_thermal(m, "suelo", initial=None)),
                "no default")


# ------------------------------------------------------------------ the conditions
class TestTheConditions:
    def test_the_surface_balance_at_the_root(self):
        for stab in ("richardson", "neutral"):
            m = bm.column091(stab)
            (st,) = heat(m)
            top = np.array(m.mesh.nodes)[:, 1] == 10.0
            want = {"richardson": 15.2370498749, "neutral": 17.9233977351}[stab]
            assert np.max(np.abs(st.temperature[top] - want)) < 1e-6, st.temperature[top]
            sb = st.notes["surface_balance"]
            assert sb["climates"]["verano"]["stability"] == stab and sb["kelvin"] == 273.15
            assert "warning" in sb["climates"]["verano"]                   # 65 N > 55
            assert abs(st.notes["balance"]["surface"] + st.notes["balance"]["fixed"]) < 1e-8

    def test_the_n_factors_through_the_model(self):
        m = bm.column091()
        m = replace(m, thermal_conditions=m.thermal_conditions[1:])
        top = md.Span("e", (1.0, 10.0), (0.0, 10.0))
        m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, -10.0, span=top,
                                       n_freezing=0.5, n_thawing=2.0)
        (st,) = heat(m)
        at_top = np.array(m.mesh.nodes)[:, 1] == 10.0
        assert np.allclose(st.temperature[at_top], -5.0)
        assert st.notes["n_factors"]["conditions"] == ["thermal condition 1"]
        m2 = edit.set_thermal_condition(m, 1, values=(10.0,))
        assert np.allclose(heat(m2)[0].temperature[at_top], 20.0)

    def test_the_thermosyphon_through_the_model(self):
        m = bm.column090("none", transient=True, steps=10)
        top = md.Span("e", (1.0, 3.0), (0.0, 3.0))
        m = replace(m, thermal_conditions=m.thermal_conditions[1:])
        m = edit.add_thermal_condition(m, md.THERMAL_THERMOSYPHON, -15.0, span=top, h=5.0,
                                       maximum=-0.5, difference=20.0)
        (st,) = heat(m)
        (d,) = st.notes["thermosyphons"]["devices"]
        # the ground at 0 C is warmer than the air at -15 C by 15 C, less than 20
        assert d["working_steps"] == 0 and d["steps"] == 10 and d["heat"] == 0.0
        m = edit.set_thermal_condition(m, 1, difference=1.0)
        (st,) = heat(m)
        (d,) = st.notes["thermosyphons"]["devices"]
        assert d["working_steps"] == 10 and d["heat"] < 0.0
        m = edit.set_thermal_condition(m, 1, maximum=-20.0)       # the air too warm
        assert heat(m)[0].notes["thermosyphons"]["devices"][0]["working_steps"] == 0
        refuses(lambda: mt.check(edit.set_thermal(m, transient=False)), "transient only")

    def test_the_rules(self):
        m = bm.column091()
        top = md.Span("e", (1.0, 10.0), (0.0, 10.0))
        flux = edit.add_thermal_condition(m, md.THERMAL_FLUX, 1.0, span=top)
        k = len(flux.thermal_conditions) - 1
        for change, word in ((dict(n_freezing=0.5), "only a temperature has n-factors"),
                             (dict(maximum=1.0), "only a thermosyphon"),
                             (dict(climate="verano"), "only a surface balance"),
                             (dict(h_function="f"), "only a convection or a thermosyphon")):
            bad = replace(flux, thermal_conditions=flux.thermal_conditions[:k] + (
                replace(flux.thermal_conditions[k], **change),))
            assert word in problems(bad), (change, problems(bad))
        refuses(lambda: edit.add_thermal_condition(m, md.THERMAL_THERMOSYPHON, -5.0, span=top,
                                                   h=1.0), "no default")
        refuses(lambda: edit.set_thermal_condition(m, 0, values=(3.0,)), "values are 0")
        refuses(lambda: edit.set_climate(m, "nuevo", air=1.0), "no default")
        refuses(lambda: edit.set_climate(m, "verano", emissivity_air=1.5), "[0, 1]")
        refuses(lambda: edit.delete_climate(m, "verano"), "surface balance")


# ------------------------------------------------------------------ the file
def _everything():
    m = bm.column090("conductance", 2.0, transient=True, steps=3)
    m = edit.set_temperature_grid(m, "g", [(0, 0, 1.0), (0, 3, 4.0)], "linear_by_elevation")
    m = edit.set_material_thermal(m, "bajo", grid="g")
    m = edit.set_time_function(m, "f", kind=md.FUNCTION_TABLE, points=((0, 1), (1e7, 2)))
    m = edit.set_climate(m, "c", **bm.CLIMATE)
    left = md.Span("e", (0.0, 3.0), (0.0, 2.0))
    m = edit.add_thermal_condition(m, md.THERMAL_THERMOSYPHON, -5.0, span=left, h=1.0,
                                   h_function="f", maximum=-1.0, difference=0.5)
    m = edit.set_thermal_condition(m, 0, n_freezing=0.8, n_thawing=1.2)
    return m


class TestTheFile:
    def test_back_to_the_same_model_and_bytes(self):
        m = _everything()
        text = ogr_file.dumps(m)
        back = ogr_file.from_dict(json.loads(text))
        assert back == m and ogr_file.dumps(back) == text
        d = json.loads(text)
        assert d["format_version"] == 34 == ogr_file.FORMAT_VERSION
        assert d["thermal"]["grids"][0]["method"] == "linear_by_elevation"
        assert d["joint_properties"][0]["insulation"] == "conductance"

    def test_a_file_of_version_33(self):
        e = _everything()
        e = replace(e, thermal_conditions=e.thermal_conditions[:-1])     # no thermosyphon in 33
        d = _format.without_34(json.loads(ogr_file.dumps(e)))
        d["format_version"] = 33
        back = ogr_file.from_dict(d)
        assert back.temperature_grids == () and back.climates == ()
        assert back.joint_properties[0].insulation == "none"
        assert back.thermal_conditions[0].n_freezing == 1.0 and back.thermal.static is False

    def test_the_fingerprint(self):
        m = bm.column090("none")
        plain = fingerprint.model_fingerprint(m)
        assert fingerprint.model_fingerprint(edit.set_temperature_grid(
            m, "g", [(0, 0, 1.0)], "tin")) == plain                 # not used: out
        assert fingerprint.model_fingerprint(edit.set_joint_property(
            m, "jp", insulation="perfect")) != plain
        e = _everything()
        assert fingerprint.model_fingerprint(e) == fingerprint.model_fingerprint(
            edit.set_climate(e, "c", albedo=0.3))              # no balance uses c: out
        assert fingerprint.model_fingerprint(e) != fingerprint.model_fingerprint(
            edit.set_temperature_grid(e, "g", method="inverse_distance"))
        assert fingerprint.model_fingerprint(e) != fingerprint.model_fingerprint(
            edit.set_thermal_condition(e, 0, n_thawing=1.3))


# ------------------------------------------------------------------ the operations
class TestTheOperations:
    def test_grids_climates_conditions_and_joints(self):
        ws = api.workspace()
        from ogr_fem2d.api.workspace import Held
        pid = ws.add(Held(bm.column090("none"))).id
        c = lambda op, **kw: api.call(ws, op, project_id=pid, **kw)
        got = c("temperature_grid_set", grid="g", points_xyt=[[0, 0, 1], [0, 3, 2]],
                method="linear_by_elevation")
        assert got["points"] == 2
        c("thermal_property_set", material="bajo", grid="g")
        c("climate_set", climate="c", values=dict(bm.CLIMATE))
        got = c("thermal_condition_set", kind="surface_balance", boundary="e", start=[0, 3],
                end=[1, 3], climate="c")
        assert got["values"]["climate"] == "c"
        c("thermal_condition_set", kind="temperature", condition=0, boundary="e", start=[1, 3],
          end=[0, 3], n_freezing=0.7)
        c("joint_property_set", property="jp", values={"insulation": "conductance",
                                                       "conductance": 3.0})
        c("thermal_settings", static=False)
        m = ws.get(pid).project.model
        assert m.joint_properties[0].conductance == 3.0
        assert m.thermal_conditions[0].n_freezing == 0.7
        assert m.material("bajo").thermal.grid == "g"
        c("thermal_property_set", material="bajo", grid="")
        c("temperature_grid_delete", grid="g")
        try:
            c("climate_delete", climate="c")
        except ApiError as exc:
            assert "surface balance" in str(exc)
        else:
            raise AssertionError("not refused")
