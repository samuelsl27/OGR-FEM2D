# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.63 (spec 017, part A: T1, T2; D3-D5, D8, D9, D11) — the flow in the
model, the file and the operations.

Invariants protected:

* **the file (version 12)** keeps the hydraulic property of every material
  (each function k(psi) with its parameters, the table of the user), the
  conditions of the flow with their stages and values, the settings and the
  discharge sections; a file of version 11 reads without flow;
* **the fingerprint**: a model whose materials do not take the flow keeps
  its fingerprint with or without conditions and properties (they change no
  number); with a material of the flow, a value of a condition, Ks and a
  setting move it, a name and a discharge section do not;
* **the rules**: Ks with no default; the parameters of another function and
  the box of the seepage face on a head refused (rule 7); an infiltration at
  a vertex and a nodal flow on a span refused; a value per stage;
* **the edits**: a change of function clears what the new one does not
  read; a stage inserted or deleted carries the tables of the conditions;
  a boundary with a flow condition is not deleted without its dependents; a
  moved vertex takes its conditions with it;
* **the operations**, one undo step each.

Teeth (mutations, each caught): the hydraulic property left out of the file;
the values of a condition written without their stages; the fingerprint
with the flow of a model that does not use it; the parameters of the old
function kept on a change; the flow conditions left out of the stage tables.
"""
from __future__ import annotations

import json
from dataclasses import replace

import _flow
import _format
from ogr_fem2d import api
from ogr_fem2d.api.workspace import Held
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import fingerprint, ogr_file, stages
from ogr_fem2d.model import model as md
from ogr_fem2d.results import calculate as calc

HYD = md.Hydraulic(ks=2e-6, k2_k1=0.5, angle=30.0, model="gardner", gardner_a=2.0,
                   gardner_n=3.0, kr_min=1e-7)
USER = md.Hydraulic(model="user", user_curve=((0.0, 1e-5), (10.0, 1e-6), (100.0, 1e-8)))


def _full():
    """The dam with two stages, every kind of condition and a section."""
    m = _flow.dam(hydraulic=HYD)
    m = replace(m, stages=(md.Stage("1"), md.Stage("2")), assignments=(
        replace(m.assignments[0], excavated=(False, False)),),
        flow_conditions=tuple(replace(c, active=c.active * 2, values=c.values * 2)
                              for c in m.flow_conditions))
    m = ed.add_flow_condition(m, md.NODAL_FLOW, vertex=(20.0, 12.0), value=-1e-6,
                              seepage_face=True, name="Bombeo")
    m = ed.add_flow_condition(m, md.INFILTRATION, md.Span("ext", (20.0, 12.0), (0.0, 12.0)),
                              value=1e-8)
    m = stages.set_flow_condition_stage(m, 0, "2", value=11.0)
    m = stages.set_flow_condition_stage(m, 3, "2", active=False)
    m = ed.set_flow(m, tolerance=1e-5, max_switches=40)
    return ed.add_discharge_section(m, [(10.0, 0.0), (10.0, 12.0)], "S1")


class TestTheFile:
    def test_everything_back(self):
        for m in (_full(), replace(_full(), materials=(replace(_full().materials[0],
                                                                  hydraulic=USER),))):
            back = ogr_file.from_dict(json.loads(ogr_file.dumps(m)))
            assert back == m
        d = ogr_file.to_dict(_full())
        assert d["flow_conditions"][0]["values"] == {"1": 10.0, "2": 11.0}
        assert d["flow_conditions"][2]["values"] is None
        assert d["materials"][0]["hydraulic"]["gardner_a"] == 2.0
        assert ogr_file.FORMAT_VERSION >= 12

    def test_a_file_of_version_11_reads_without_flow(self):
        m = _full()
        old = _format.as_version_11(json.loads(ogr_file.dumps(m)))
        old["materials"][0]["water"]["pore_pressure"] = "none"
        back = ogr_file.from_dict(old)
        assert back.flow_conditions == () and back.discharge_sections == ()
        assert back.flow == md.FlowSettings() and back.materials[0].hydraulic is None


class TestTheFingerprint:
    def test_without_the_flow_it_does_not_count(self):
        m = _flow.rectangle()
        dry = replace(m, materials=(replace(m.materials[0], pore_pressure=md.PORE_NONE),))
        bare = replace(dry, flow_conditions=(), materials=(replace(dry.materials[0],
                                                                    hydraulic=None),))
        assert fingerprint.model_fingerprint(dry) == fingerprint.model_fingerprint(bare)

    def test_with_the_flow_what_moves_it(self):
        m = _full()
        base = fingerprint.model_fingerprint(m)
        assert fingerprint.model_fingerprint(stages.set_flow_condition_stage(
            m, 0, "2", value=12.0)) != base
        assert fingerprint.model_fingerprint(ed.set_material_hydraulic(m, "soil",
                                                                       ks=3e-6)) != base
        assert fingerprint.model_fingerprint(ed.set_flow(m, relaxation=0.4)) != base
        assert fingerprint.model_fingerprint(ed.set_flow_condition(m, 0, name="x")) == base
        assert fingerprint.model_fingerprint(ed.delete_discharge_section(m, 0)) == base


class TestTheRules:
    def _rules(self, m):
        return [(p.rule, p.message) for p in md.problems(m)]

    def _hyd(self, h):
        m = _flow.rectangle()
        return md.hydraulic_problems(h), self._rules(replace(m, materials=(
            replace(m.materials[0], hydraulic=h),)))

    def test_the_hydraulic_property(self):
        assert md.hydraulic_problems(HYD) == [] and md.hydraulic_problems(USER) == []
        for h, word in ((md.Hydraulic(), "Ks"), (replace(HYD, vg_alpha=1.0), "vg_alpha"),
                        (replace(USER, ks=1e-5), "ks does nothing"),
                        (md.Hydraulic(ks=1e-5, model="van_genuchten", vg_alpha=1.0, vg_n=0.9),
                         "vg_n"),
                        (replace(HYD, gardner_n=None), "gardner_n"),
                        (replace(HYD, k2_k1=0.0), "K2/K1"), (replace(HYD, kr_min=0.0), "kr_min"),
                        (replace(HYD, model="simple"), "simple"),
                        (md.Hydraulic(model="user", user_curve=((5.0, 1e-5), (1.0, 1e-6))),
                         "grow")):
            found, rules = self._hyd(h)
            assert any(word in x for x in found), (h, found)
            assert any(r == "hydraulic" for r, _ in rules)
        # without it, a model not finished: the flow refuses it, not the edit (spec 040, D19)
        m = replace(_flow.rectangle(), materials=(
            replace(_flow.rectangle().materials[0], hydraulic=None),))
        assert not [p for p in md.problems(m) if p.rule == "hydraulic"]
        assert [p.rule for p in calc.start_problems(_flow.meshed(m))] == ["hydraulic"]

    def test_the_conditions(self):
        m = _flow.rectangle()
        span, vertex = md.Span("ext", (0.0, 4.0), (0.0, 0.0)), (5.0, 4.0)
        for c, word in ((md.FlowCondition("well", span, None, (True,)), "kind"),
                        (md.FlowCondition(md.INFILTRATION, None, vertex, (True,), (1.0,)),
                         "on a span"),
                        (md.FlowCondition(md.NODAL_FLOW, span, None, (True,), (1.0,)),
                         "at a vertex"),
                        (md.FlowCondition(md.TOTAL_HEAD, span, None, (True,), ()), "one value"),
                        (md.FlowCondition(md.UNKNOWN, span, None, (True,), (1.0,)), "no value"),
                        (md.FlowCondition(md.TOTAL_HEAD, span, None, (True,), (1.0,), True),
                         "seepage face"),
                        (md.FlowCondition(md.TOTAL_HEAD, span, None, (True, True), (1.0, 1.0)),
                         "per stage"),
                        (md.FlowCondition(md.ZERO_PRESSURE, None, (3.0, 3.0), (True,)),
                         "not a vertex")):
            found = [msg for r, msg in self._rules(_flow.with_condition(m, c))
                     if r == "flow_condition"]
            assert any(word in x for x in found), (c, found)

    def test_the_settings_and_the_sections(self):
        m = _flow.rectangle()
        for f in (md.FlowSettings(tolerance=0.0), md.FlowSettings(max_iterations=0),
                  md.FlowSettings(relaxation=0.01), md.FlowSettings(max_switches=0)):
            assert [r for r, _ in self._rules(replace(m, flow=f))] == ["flow"], f
        for d in (md.DischargeSection(((0.0, 0.0),)),
                  md.DischargeSection(((0.0, 0.0), (0.0, 0.0)))):
            assert [r for r, _ in self._rules(replace(m, discharge_sections=(d,)))] == \
                ["discharge_section"]


class TestTheEdits:
    def test_a_change_of_function_clears_the_old(self):
        m = ed.set_material_hydraulic(_full(), "soil", model="van_genuchten", vg_alpha=1.0,
                                      vg_n=2.0)
        h = m.materials[0].hydraulic
        assert (h.gardner_a, h.gardner_n, h.vg_alpha, h.ks) == (None, None, 1.0, 2e-6)
        m = ed.set_material_hydraulic(m, "soil", model="user",
                                      user_curve=[(0.0, 1e-5), (10.0, 1e-7)])
        assert m.materials[0].hydraulic.ks is None and m.materials[0].hydraulic.vg_n is None
        m = ed.set_material_hydraulic(m, "soil", clear=True)
        assert m.materials[0].hydraulic is None

    def test_the_stages_carry_the_conditions(self):
        m = _full()
        more = stages.insert_stage(m, 2, "3")
        assert more.flow_conditions[0].values == (10.0, 11.0, 11.0)
        assert more.flow_conditions[3].active == (True, False, False)
        less = stages.delete_stage(m, "1")
        assert less.flow_conditions[0].values == (11.0,) and less.flow_conditions[2].values == ()

    def test_boundaries_and_vertices(self):
        m = _flow.rectangle()
        try:
            ed.delete_boundary(m, "ext")
        except md.ModelError as err:
            assert "flow condition 0" in str(err)
        else:
            raise AssertionError("deleted with its flow conditions")
        m = ed.add_flow_condition(m, md.NODAL_FLOW, vertex=(5.0, 4.0), value=1e-6)
        moved = ed.move_vertex(m, (5.0, 4.0), (6.0, 4.0))
        assert moved.flow_conditions[-1].vertex == (6.0, 4.0)


class TestTheOperations:
    def test_each_one_step(self):
        ws = api.workspace()
        pid = ws.add(Held(_flow.rectangle())).id
        calls = (
            ("hydraulic_property_set", dict(material="soil", model="gardner", gardner_a=1.0,
                                            gardner_n=2.0)),
            ("flow_condition_set", dict(kind="unknown", boundary="ext", start=[10, 4],
                                        end=[0, 4])),
            ("flow_condition_set", dict(kind="nodal_flow", vertex=[5, 0], value=-1e-6,
                                        seepage_face=True)),
            ("flow_condition_stage", dict(condition=0, stage="1", value=9.0)),
            ("flow_settings", dict(relaxation=0.4, max_switches=30)),
            ("discharge_section_set", dict(vertices=[[5, 0], [5, 4]], name="S")),
            ("discharge_section_delete", dict(section=0)),
            ("flow_condition_delete", dict(condition=3)),
        )
        for name, args in calls:
            api.call(ws, name, project_id=pid, **args)
        m = ws.get(pid).project.model
        assert m.materials[0].hydraulic.model == "gardner" and m.flow.relaxation == 0.4
        assert m.flow_conditions[0].values == (9.0,) and len(m.flow_conditions) == 3
        assert m.flow_conditions[2].kind == md.UNKNOWN and m.discharge_sections == ()
        history = api.call(ws, "project_history", project_id=pid)
        assert len(history["undo"]) == len(calls), history

    def test_refused_by_name(self):
        ws = api.workspace()
        pid = ws.add(Held(_flow.rectangle())).id
        from ogr_core.api import InvalidArgument, NotFound
        for name, args, word in (
                ("flow_condition_set", dict(kind="well", vertex=[5, 0]), "well"),
                ("flow_condition_set", dict(kind="total_head", vertex=[5, 0]), "value"),
                ("flow_condition_set", dict(kind="unknown", vertex=[5, 0], value=1.0), "value"),
                ("hydraulic_property_set", dict(material="soil", model="simple"), "simple"),
                ("hydraulic_property_set", dict(material="soil", clear=True, ks=1.0), "alone"),
                ("flow_settings", dict(max_switches=3, core_switches=True), "core_switches")):
            try:
                api.call(ws, name, project_id=pid, **args)
            except (InvalidArgument, NotFound) as err:
                assert word in str(err), (name, err)
            else:
                raise AssertionError(name)
