# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.69 (spec 018, part A: T1, T2; D2-D5, D9, D15) — the model of the
transient flow and of the suction: its rules, the file (version 13, which
reads 12), the fingerprint and the pure edits.

Invariants protected:

* **the rules**: a stage time that is not a number >= 0; the settings of
  the transient (the initial field and its pressure head, which does
  nothing with the steady one; the steps, the passes); the retention
  (theta_s in (0, 1], theta_r in [0, theta_s), alpha > 0, n > 1, mv >= 0;
  the alpha and n of its own do nothing with the van Genuchten function);
* **the file**: everything back, bit for bit; a file of version 12 is read
  steady, without times, retention, mv or chi, and written back as 13;
* **the fingerprint**: a model without the transient and without chi keeps
  the one it had (the times of a steady model, the retention without a chi
  or a transient, mv without a transient change no number); the transient,
  the times, mv and the retention with it, chi and se move it;
* **the edits**: the time of a stage; a change to the van Genuchten
  function takes the alpha and n of its own back to none; a change of the
  method of the water takes chi back to "none".

Teeth (mutations, each caught): the time not written; mv in the
fingerprint without a transient; chi kept on a change of method.
"""
from __future__ import annotations

import json
from dataclasses import replace

import _format
import _transient as tr
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import fingerprint, ogr_file, stages
from ogr_fem2d.model import model as md


def _rules(m):
    return [(p.rule, p.message) for p in md.problems(m)]


def _full():
    m = tr.aquifer(flow=md.FlowSettings(transient=True, initial="pressure_head",
                                        initial_pressure_head=3.5, time_steps=7,
                                        step_iterations=12))
    mat = replace(m.materials[0], chi="khalili", chi_se=4.0)
    return replace(m, materials=(mat,))


class TestTheRules:
    def test_a_valid_model(self):
        assert _rules(_full()) == []

    def test_the_times_and_the_settings(self):
        m = _full()
        bad = replace(m, stages=(replace(m.stages[0], time=-1.0),) + m.stages[1:])
        assert any(r == "stage" and "time -1.0" in t for r, t in _rules(bad))
        f = m.flow
        for changed, words in ((replace(f, initial="frozen"), "is not one of"),
                               (replace(f, initial_pressure_head=None), "needs it"),
                               (replace(f, initial="steady"), "does nothing"),
                               (replace(f, time_steps=-1), "integer >= 0"),
                               (replace(f, step_iterations=0), "integer >= 1")):
            assert any(r == "flow" and words in t for r, t in _rules(replace(m, flow=changed))), \
                words

    def test_the_retention(self):
        h = tr.hydraulic()
        assert md.hydraulic_problems(h) == []
        for changes, words in ((dict(wc_sat=1.2), "theta_s"), (dict(wc_res=0.5), "theta_r"),
                               (dict(wc_alpha=0.0), "wc_alpha"), (dict(wc_n=1.0), "wc_n"),
                               (dict(mv=-1.0), "mv")):
            assert any(words in x for x in md.hydraulic_problems(replace(h, **changes))), words
        assert h.has_retention() and not replace(h, wc_n=None).has_retention()
        assert replace(h, wc_n=None, wc_sat=None).missing_retention() == ["wc_sat", "wc_n"]


class TestTheFile:
    def test_everything_back(self):
        m = _full()
        text = ogr_file.dumps(m)
        back = ogr_file.loads(text)
        assert back == m and ogr_file.dumps(back) == text
        d = json.loads(text)
        assert d["format_version"] == 16 and d["stages"][1]["time"] == 100.0
        assert d["flow"]["initial_pressure_head"] == 3.5
        assert d["materials"][0]["water"]["chi"] == "khalili"
        assert d["materials"][0]["hydraulic"]["mv"] == tr.MV

    def test_a_file_of_version_12(self):
        old = _format.as_version_12(json.loads(ogr_file.dumps(_full())))
        back = ogr_file.from_dict(old)
        assert all(s.time is None for s in back.stages)
        assert back.flow == md.FlowSettings()
        h = back.materials[0].hydraulic
        assert h.mv is None and h.wc_sat is None and back.materials[0].chi == "none"
        assert ogr_file.to_dict(back)["format_version"] == 16


class TestTheFingerprint:
    def test_without_them_it_does_not_move(self):
        m = tr.aquifer(flow=md.FlowSettings())
        bare = replace(m, stages=tuple(replace(s, time=None) for s in m.stages),
                       materials=(replace(m.materials[0], hydraulic=md.Hydraulic(ks=tr.KS)),))
        assert fingerprint.model_fingerprint(m) == fingerprint.model_fingerprint(bare)
        saved = ogr_file.to_dict
        try:
            ogr_file.to_dict = lambda x: _format.as_version_12(saved(x))
            before = fingerprint.model_fingerprint(bare)
        finally:
            ogr_file.to_dict = saved
        assert fingerprint.model_fingerprint(bare) == before

    def test_with_them_what_moves_it(self):
        m = _full()
        base = fingerprint.model_fingerprint(m)
        mat = m.materials[0]
        for other in (stages.set_stage_time(m, "2", 120.0),
                      replace(m, flow=replace(m.flow, time_steps=8)),
                      replace(m, materials=(replace(mat, hydraulic=replace(mat.hydraulic,
                                                                           mv=2e-3)),)),
                      replace(m, materials=(replace(mat, hydraulic=replace(mat.hydraulic,
                                                                           wc_n=2.5)),)),
                      replace(m, materials=(replace(mat, chi_se=5.0),)),
                      replace(m, materials=(replace(mat, chi="bishop", chi_se=None),))):
            assert fingerprint.model_fingerprint(other) != base
        steady = replace(m, flow=md.FlowSettings(), materials=(replace(mat, chi="bishop",
                                                                       chi_se=None),))
        s0 = fingerprint.model_fingerprint(steady)
        assert fingerprint.model_fingerprint(stages.set_stage_time(steady, "2", 1.0)) == s0
        mv = replace(steady, materials=(replace(steady.materials[0], hydraulic=replace(
            mat.hydraulic, mv=9e-3)),))
        assert fingerprint.model_fingerprint(mv) == s0
        wc = replace(steady, materials=(replace(steady.materials[0], hydraulic=replace(
            mat.hydraulic, wc_n=2.5)),))
        assert fingerprint.model_fingerprint(wc) != s0                # with a chi it counts


class TestTheEdits:
    def test_the_time_of_a_stage(self):
        m = stages.set_stage_time(_full(), "3", 2000.0)
        assert m.stages[2].time == 2000.0
        try:
            stages.set_stage_time(m, "3", -5.0)
        except md.ModelError:
            pass
        else:
            raise AssertionError("a negative time was taken")

    def test_to_van_genuchten(self):
        m = _full()
        m = ed.set_material_hydraulic(m, "soil", model="van_genuchten", vg_alpha=1.0, vg_n=2.0)
        h = m.materials[0].hydraulic
        assert h.wc_alpha is None and h.wc_n is None and h.has_retention()

    def test_the_method_takes_chi_back(self):
        m = _full()
        m = ed.set_hydraulic(m, "soil", pore_pressure=md.PORE_CONSTANT)
        assert m.materials[0].chi == "none" and m.materials[0].chi_se is None
        m = ed.set_hydraulic(_full(), "soil", chi="gudehus", chi_se=None)
        assert m.materials[0].chi == "gudehus"
