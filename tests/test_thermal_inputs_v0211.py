# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.211 (spec 041, part C: D9, D10) — a temperature that varies along a
span, and the water that freezes with the content of the flow and the curve
of the retention. Against:

* **a linear field**: T = a + b x + c y given on the four sides of a
  rectangle, each with its two values, is that field at every node, with
  three- and six-node triangles and a span of several segments;
* **Dall'Amico et al. (2011)**, Eqs. (17), (19), (21) and (23), typed apart,
  point by point; T* = 0 C with no suction; the slope, by differences; the
  candidates of the largest apparent capacity, against a fine grid;
* **identities**: a content per element, all of them that of the water, is
  the same result to the bit; the energy balance with one content per
  element; saturated, the content of the flow is theta_s to the bit; the
  water of the elements is that of the triangles of the flow;
* **the rules** and **rule 7**: each option moves the number, and the ones
  that would do nothing are refused.
"""
from __future__ import annotations

import json
import os
import tempfile
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np  # noqa: E402

import _format  # noqa: E402
import test_thermal_model_v0131 as tm  # noqa: E402
from ogr_fem2d import api  # noqa: E402
from ogr_fem2d.engine.compiled import RUST  # noqa: E402
from ogr_fem2d.engine.reference import freezing as fz  # noqa: E402
from ogr_fem2d.engine.reference import thermal as th  # noqa: E402
from ogr_fem2d.mesh import geometry as g  # noqa: E402
from ogr_fem2d.model import edit, fingerprint, ogr_file, stages, translate  # noqa: E402
from ogr_fem2d.model import flow as fl  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import thermal as mt  # noqa: E402
from ogr_fem2d.results import calculate as calc  # noqa: E402

HYD = md.Hydraulic(ks=1e-6, model="van_genuchten", vg_alpha=2.0, vg_n=1.8, wc_sat=0.4,
                   wc_res=0.05)
RET = fz.Retention(0.4, 0.05, 2.0, 1.8, 1.0 - 1.0 / 1.8)
WET = md.FreezingWater(porosity=0.4, content=None, curve="retention",
                       content_source=md.CONTENT_FLOW)


def refused(call, *words):
    try:
        call()
    except md.ModelError as e:
        text = str(e)
        assert all(w in text for w in words), text
        return text
    raise AssertionError("not refused")


def soil(head=0.5, water=WET, npe=3, ny=30, hydraulic=HYD, days=(5.0,), top=-8.0, pore=md.PORE_FEM,
         **settings):
    """A column 0.1 x 1.5 m whose water is hydrostatic at ``head``, from 3 C, its
    top at ``top`` and its base at 3 C."""
    n = len(days)
    s = dict(enabled=True, transient=True, initial_temperature=3.0, lumped=True, steps=10,
             tolerance=1e-7)
    s.update(settings)
    m = md.Model(
        boundaries=(md.Boundary("e", md.EXTERNAL, ((0.0, 0.0), (0.1, 0.0), (0.1, 1.5), (0.0, 1.5)),
                                True, tuple(md.SegmentAttr(k, None, d) for k, d in
                                            ((0, 1), (1, ny), (2, 1), (3, ny)))),),
        materials=(md.Material("m", "Terreno", 1e4, 0.3, pore_pressure=pore, hydraulic=hydraulic,
                               thermal=md.ThermalProperty(conductivity=2.0, capacity=2e6,
                                                          freezing=water)),),
        stages=tuple(md.Stage(str(k + 1), str(k + 1), time=d * 86400.0)
                     for k, d in enumerate(days)),
        assignments=(md.Assignment((0.05, 0.75), "m", (False,) * n),),
        mesh_settings=g.MeshSettings(kind=g.MAPPED, nodes_per_element=npe),
        thermal=md.ThermalSettings(**s))
    base, up = md.Span("e", (0.0, 0.0), (0.1, 0.0)), md.Span("e", (0.1, 1.5), (0.0, 1.5))
    m = edit.add_flow_condition(m, md.TOTAL_HEAD, span=base, value=head)
    m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, top, span=up)
    m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, 3.0, span=base)
    return translate.mesh(m)


def flows(m):
    ctx = translate.context(m)
    return fl.stage_flows(ctx, lambda k: ctx.element_materials(
        k, {x.id: i for i, x in enumerate(m.materials)}))


def heat(m):
    return list(mt.stages(m, flows=flows(m)))


# ------------------------------------------------------------------ D9
class TestALinearTemperature:
    A, B, C = 4.0, 3.0, -7.0

    def _model(self, npe=3, split=False, ends=True, **settings):
        w, h = 2.0, 1.0
        corners = [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)]
        ring = list(corners)
        if split:                                          # the base in three segments
            ring[1:1] = [(0.5, 0.0), (1.4, 0.0)]
        m = md.Model(
            boundaries=(md.Boundary("e", md.EXTERNAL, tuple(ring), True),),
            materials=(md.Material("m", "Terreno", 1e4, 0.3, thermal=md.ThermalProperty(
                conductivity=2.0, capacity=2e6)),),
            stages=(md.Stage("1", "1"),), assignments=(md.Assignment((1.0, 0.5), "m", (False,)),),
            mesh_settings=g.MeshSettings(kind="uniform", size=0.25, nodes_per_element=npe),
            thermal=md.ThermalSettings(enabled=True, **settings))
        for p, q in zip(corners, corners[1:] + corners[:1]):
            m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, self.at(p),
                                           span=md.Span("e", p, q))
            if ends:
                m = edit.set_thermal_condition(m, len(m.thermal_conditions) - 1,
                                               end_values=(self.at(q),))
        return translate.mesh(m) if ends else m

    def at(self, p):
        return self.A + self.B * p[0] + self.C * p[1]

    def test_it_is_that_field_at_every_node(self):
        for npe in (3, 6):
            for split in (False, True):
                m = self._model(npe, split)
                got = list(mt.stages(m))[0].temperature
                want = np.array([self.at(p) for p in m.mesh.nodes])
                assert np.abs(got - want).max() < 1e-10, (npe, split)

    def test_the_function_of_time_multiplies_both(self):
        m = self._model()
        m = edit.set_time_function(m, "f", points=((0.0, 2.0), (10.0, 2.0)))
        for k in range(4):
            m = edit.set_thermal_condition(m, k, function="f")
        got = list(mt.stages(m))[0].temperature
        assert np.abs(got - [2.0 * self.at(p) for p in m.mesh.nodes]).max() < 1e-10

    def test_two_that_disagree_and_what_does_nothing(self):
        m = self._model()
        off = edit.set_thermal_condition(m, 0, end_values=(99.0,))
        refused(lambda: mt.check(off), "ask the temperatures")
        # a vertex settles it
        mt.check(edit.add_thermal_condition(off, md.THERMAL_TEMPERATURE, 1.0, vertex=(2.0, 0.0)))
        refused(lambda: edit.set_thermal_condition(m, 0, kind=md.THERMAL_FLUX), "at its end")
        v = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, 1.0, vertex=(2.0, 0.0))
        refused(lambda: edit.set_thermal_condition(v, 4, end_values=(2.0,)), "at its end")
        refused(lambda: edit.set_thermal_condition(m, 0, end_values=(1.0, 2.0)), "per stage")
        refused(lambda: edit.set_thermal_condition(m, 0, span=md.Span("e")), "has no end")

    def test_the_stages_the_file_and_the_fingerprint(self):
        m = self._model()
        two = stages.insert_stage(m, 1, "2")
        assert two.thermal_conditions[0].end_values == (self.at((2.0, 0.0)),) * 2
        assert ogr_file.loads(ogr_file.dumps(two)) == two
        plain = replace(m, thermal_conditions=tuple(replace(c, end_values=())
                                                    for c in m.thermal_conditions))
        assert fingerprint.model_fingerprint(plain) != fingerprint.model_fingerprint(m)
        d = _format.without_36(json.loads(ogr_file.dumps(plain)))
        d["format_version"] = 35
        assert ogr_file.from_dict(d).thermal_conditions == plain.thermal_conditions


# ------------------------------------------------------------------ D10, the engine
class TestTheCurveOfTheRetention:
    G, L, TM = 9.81, 333700.0, 273.15

    def _theta(self, psi):
        """Dall'Amico et al. (2011), Eq. (23), psi <= 0 in metres."""
        return 0.05 + 0.35 * (1.0 + (-2.0 * psi) ** 1.8) ** -(1.0 - 1.0 / 1.8)

    def test_point_by_point(self):
        for psi0 in (0.0, -0.3, -2.0, -40.0):
            content = self._theta(psi0)
            w = fz.Water(0.4, content, 0.0, fz.Curve(fz.RETENTION, retention=RET))
            assert not w.problems()
            star = self.TM + self.G * self.TM * psi0 / self.L             # Eq. (17), kelvin
            assert abs(float(w.kink()) - (star - self.TM)) < 1e-9
            for t in (-0.0001, -0.001, -0.02, -0.5, -3.0, -25.0):
                kelvin = t + self.TM
                psi = psi0 + (self.L / (self.G * star) * (kelvin - star) if kelvin < star else 0.0)
                want = self._theta(psi) / content                         # Eqs. (21), (23)
                assert abs(float(w.fraction(t)) - want) < 1e-9, (psi0, t)
            assert float(w.fraction(0.0)) == 1.0 and float(w.fraction(5.0)) == 1.0

    def test_the_slope_and_the_largest_capacity(self):
        for content in (0.4, 0.36, 0.2, 0.08):
            w = fz.Water(0.4, content, 0.0, fz.Curve(fz.RETENTION, retention=RET))
            star = float(w.kink())
            t = star - np.geomspace(1e-3, 10.0, 200)
            h = 1e-7 * np.maximum(1.0, np.abs(t))
            fd = (w.fraction(t + h) - w.fraction(t - h)) / (2 * h)
            assert np.allclose(fd, w.slope(t), rtol=1e-4, atol=1e-7), content
            fine = star - np.concatenate([[1e-12], np.geomspace(1e-7, 30.0, 20001)])
            c = fz.Constants()
            best = w.apparent(w.candidates(), 2e6, c).max()
            assert best >= (1.0 - 1e-6) * w.apparent(fine, 2e6, c).max(), content

    def test_what_is_refused(self):
        curve = fz.Curve(fz.RETENTION, retention=RET)
        assert any("no suction holds it" in p for p in fz.Water(0.5, 0.45, 0.0, curve).problems())
        assert any("no suction holds it" in p for p in fz.Water(0.5, 0.05, 0.0, curve).problems())
        assert fz.Curve(fz.RETENTION).problems()
        assert fz.Curve(fz.RETENTION, liquidus=-1.0, retention=RET).problems()
        assert replace(RET, n=1.0).problems() and replace(RET, theta_r=0.5).problems()


class TestAContentPerElement:
    def _system(self, curve, content=None, theta=0.3, law=None):
        m = soil(pore=md.PORE_NONE, water=None, ny=25)
        ctx = translate.context(m)
        canon = mt.heat_nodes(ctx, 0)
        s, *_ = mt._system(ctx, 0, ctx.active_elements(0), canon, True)
        e = len(s.elements)
        water = fz.Water(0.4, theta, 1600.0, curve, law=law)
        return replace(s, water_of=np.zeros(e, dtype=int), waters=(water,), content=content)

    CURVES = (fz.Curve(fz.LINEAR, 0.0, -1.0, residual=0.1),
              fz.Curve(fz.EXPONENTIAL, 0.0, width=0.5), fz.Curve(fz.ANDERSON_TICE, surface=20.0),
              fz.Curve(fz.RETENTION, retention=RET))

    def _run(self, s):
        return th.transient(s, np.full(len(s.nodes), 3.0), 0.0, 5 * 86400.0, 8, 1.0, 1.0, True,
                            tolerance=1e-8)

    def test_the_same_for_all_is_the_same_to_the_bit(self):
        law = fz.Law(fz.JOHANSEN, 3.0)
        for curve in self.CURVES:
            a = self._run(self._system(curve, law=law))
            e = len(self._system(curve).elements)
            b = self._run(self._system(curve, np.full(e, 0.3), theta=0.35, law=law))
            assert np.array_equal(a.temperature, b.temperature, equal_nan=True), curve.kind

    def test_the_energy_and_the_water(self):
        for curve in self.CURVES:
            s = self._system(curve)
            y = np.array([np.mean(s.nodes[list(el), 1]) for el in s.elements])
            own = 0.12 + 0.27 * (1.0 - y / 1.5)
            s = replace(s, content=own)
            r = self._run(s)
            b = r.balance
            entered = b["fixed"] + b["convection"] + b["flux"] + b["source"]
            assert r.converged and b["latent"] < 0.0, curve.kind
            assert abs(b["stored"] - entered) < 1e-6 * abs(b["stored"]), curve.kind
            _f, unfrozen, ice = th.water_fields(s, r.temperature)
            assert np.abs(unfrozen + ice - own).max() < 1e-12 and ice.max() > 0.05, curve.kind
            # rule 7: the mean content for all is another temperature
            other = self._run(replace(s, content=np.full(len(own), own.mean())))
            assert np.nanmax(np.abs(other.temperature - r.temperature)) > 1e-3, curve.kind

    def test_bad_contents_are_said(self):
        s = self._system(self.CURVES[0])
        e = len(s.elements)
        assert any("above the porosity" in p for p in replace(
            s, content=np.full(e, 0.5)).problems())
        assert replace(s, content=np.full(e - 1, 0.2)).problems()


# ------------------------------------------------------------------ D10, the model
class TestTheWaterOfTheFlow:
    def test_saturated_it_is_the_content_given(self):
        for npe in (3, 6):
            a = heat(soil(head=2.0, npe=npe))[0]
            b = heat(soil(head=2.0, npe=npe, water=replace(
                WET, content=0.4, content_source=md.CONTENT_GIVEN)))[0]
            assert np.array_equal(a.temperature, b.temperature)
            assert np.array_equal(a.water, b.water)

    def test_the_water_of_the_elements_is_that_of_the_flow(self):
        from ogr_fem2d.results import flow as rflow
        for npe in (3, 6):
            m = soil(head=0.5, npe=npe)
            f = flows(m)[0]
            n = len(m.mesh.elements)
            got = mt._contents(m, 0, list(range(n)), [0] * n, f)
            data = rflow.as_stored(f, len(m.mesh.nodes), m)
            xy = np.asarray(m.mesh.nodes)[data["triangles"]]
            a, b = xy[:, 1] - xy[:, 0], xy[:, 2] - xy[:, 0]
            area = 0.5 * np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0])
            own = np.bincount(data["parent"], area * data["water_content"]) \
                / np.bincount(data["parent"], area)
            assert np.abs(got - own).max() < 1e-12
            # the hydrostatic retention in closed form at the centre of a triangle
            y = xy[:, :, 1].mean(axis=1)
            want = 0.05 + 0.35 * (1 + (2.0 * np.maximum(y - 0.5, 0.0)) ** 1.8) ** -(1 - 1 / 1.8)
            assert np.abs(data["water_content"] - want).max() < 1e-8

    def test_it_moves_with_the_flow_and_with_the_curve(self):
        base = heat(soil(head=0.5))[0].temperature
        for other in (soil(head=0.2), soil(head=0.5, hydraulic=replace(HYD, vg_alpha=4.0)),
                      soil(head=0.5, water=replace(WET, curve="linear", solidus=-1.0)),
                      soil(head=0.5, water=replace(WET, content=0.3,
                                                   content_source=md.CONTENT_GIVEN)),
                      soil(head=0.5, water_density=900.0)):
            assert np.abs(heat(other)[0].temperature - base).max() > 1e-4

    def test_gravity_is_that_of_the_water(self):
        m = soil()
        r = mt.engine_retention(HYD, m.water.gamma_w, m.thermal)
        assert abs(r.gravity - m.water.gamma_w) < 1e-12 and r.latent_heat == 333700.0
        # with the function k(psi) of another, the alpha and the n of the retention
        h = replace(HYD, model="gardner", vg_alpha=None, vg_n=None, gardner_a=1.0, gardner_n=3.0,
                    wc_alpha=3.0, wc_n=2.0)
        r = mt.engine_retention(h, 9.81, m.thermal)
        assert (r.alpha, r.n, r.m) == (3.0, 2.0, 0.5)

    def test_the_rules(self):
        m = soil()
        refused(lambda: edit.set_material_thermal(m, "m", freezing={
            "content_source": "flow", "content": 0.3}), "would do nothing")
        refused(lambda: edit.set_material_hydraulic(m, "m", vg_n=None), "retention")
        refused(lambda: edit.set_material_thermal(m, "m", freezing={"porosity": 0.3}),
                "above the porosity")
        given = edit.set_material_thermal(m, "m", freezing={"content": 0.3})
        assert given.materials[0].thermal.freezing.content_source == md.CONTENT_GIVEN
        back = edit.set_material_thermal(given, "m", freezing={"content_source": "flow"})
        assert back.materials[0].thermal.freezing.content is None
        dry = replace(m, flow_conditions=(), materials=(replace(
            m.materials[0], pore_pressure=md.PORE_NONE),))
        refused(lambda: mt.check(dry), "the stage has none")
        refused(lambda: list(mt.stages(m)), "was not solved")

    def test_a_transient_flow_through_the_calculation(self):
        """Two stages with another water each: the balance of each one closes, and
        the water of the results is that of the flow of its stage."""
        m = soil(days=(2.0, 4.0), ny=20, steps=6)
        m = edit.set_flow_condition(m, 0, values=(1.0, 0.4))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "m.ogrfem2d"
            ogr_file.write(m, path)
            assert calc.calculate(m, path, RUST).status == "complete"
            r = calc.open_results(path, m).results
            for k in (0, 1):
                data, flow = r.thermal(k), r.flow(k)
                from ogr_fem2d.results import thermal as rt
                tv = rt.ThermalView(r, k)
                b = tv.balance()
                entered = b["fixed"] + b["convection"] + b["flux"] + b["source"]
                assert abs(b["stored"] - entered) < 1e-6 * max(abs(b["stored"]), 1.0), (k, b)
                # a triangle of three nodes is one of the flow: unfrozen and ice
                whole = tv.per_element("unfrozen_water") + tv.per_element("ice_content")
                assert np.abs(whole[flow["parent"]] - flow["water_content"]).max() < 1e-12, k
                water = data["notes"]["freezing"]["materials"]["m"]
                assert "that of the flow of each stage" in water["content"]
                assert water["curve"] == "retention" and water["alpha"] == 2.0
            assert np.abs(r.flow(0)["water_content"] - r.flow(1)["water_content"]).max() > 0.01


class TestTheOperationsAndTheWindows:
    def test_the_operations(self):
        from ogr_core.api import OgrApiError
        m = soil(days=(1.0, 2.0), ny=6)
        with tempfile.TemporaryDirectory() as d:
            ogr_file.write(m, Path(d) / "m.ogrfem2d")
            ws = api.workspace(workdir=d)
            pid = api.call(ws, "project_open", path="m.ogrfem2d")["project_id"]

            def c(name, /, **kw):
                return api.call(ws, name, project_id=pid, **kw)
            try:
                where = dict(boundary="e", start=[0.1, 1.5], end=[0.0, 1.5], condition=0,
                             kind="temperature")
                got = c("thermal_condition_set", end_value=-2.0, **where)["values"]
                assert got["end_values"] == {"1": -2.0, "2": -2.0}
                got = c("thermal_condition_set", end_values={"2": -4.0}, **where)["values"]
                assert got["end_values"] == {"1": -2.0, "2": -4.0}
                got = c("thermal_condition_set", end_values={}, **where)["values"]
                assert got["end_values"] is None and got["values"] == {"1": -8.0, "2": -8.0}
                got = c("thermal_condition_set", end_values={"2": -4.0}, **where)["values"]
                assert got["end_values"] == {"1": -8.0, "2": -4.0}
                got = c("thermal_property_set", material="m", freezing={"content": 0.3})
                assert got["thermal"]["freezing"]["content_source"] == "given"
                got = c("thermal_property_set", material="m", freezing={"content_source": "flow"})
                assert got["thermal"]["freezing"]["content"] is None
                try:
                    c("thermal_property_set", material="m", freezing={"content_source": "sky"})
                    raise AssertionError("not refused")
                except OgrApiError as err:
                    assert "sky" in str(err)
            finally:
                ws.shutdown()

    def test_the_condition_dialogs(self):
        from ogr_fem2d.gui.dialogs import thermal as dt
        m = tm.plate()
        m = replace(m, stages=(md.Stage("1", "1"), md.Stage("2", "2")),
                    assignments=tuple(replace(a, excavated=(False,) * 2) for a in m.assignments),
                    thermal_conditions=tuple(replace(c, active=(True,) * 2, values=c.values * 2)
                                             for c in m.thermal_conditions))
        with tm_open(m) as o:
            add = dt.ThermalConditionDialog(o.model)
            add.value.setText("5")
            assert add.end_value.isEnabled() and "end_value" not in add.params()
            add.end_value.setText("9")
            assert add.params()["end_value"] == 9.0
            add.kind.setCurrentIndex(add.kind.findData(md.THERMAL_FLUX))
            assert not add.end_value.isEnabled() and "end_value" not in add.params()

            def dialog(stage):
                return dt.ThermalConditionsDialog(o.model, stage,
                                                  lambda op, kw: o.w._applying(op)(kw))
            dlg = dialog(1)
            assert dlg.changes() == [] and dlg.table.item(0, dlg.END).text() == ""
            dlg.table.item(0, dlg.END).setText("300")
            dlg._accept()
            assert o.model.thermal_conditions[0].end_values == (500.0, 300.0)
            dlg = dialog(1)
            assert dlg.changes() == [] and float(dlg.table.item(0, dlg.END).text()) == 300.0
            dlg.table.item(0, dlg.END).setText("")
            dlg._accept()
            assert o.model.thermal_conditions[0].end_values == ()
            # at a vertex it has no end
            from PySide6.QtCore import Qt
            last = dialog(0).table.item(len(m.thermal_conditions) - 1, dlg.END)
            assert last is None or not last.flags() & Qt.ItemFlag.ItemIsEditable

    def test_the_property_dialog_in_spanish(self):
        from ogr_fem2d.gui import i18n as fem_i18n
        from ogr_fem2d.gui.dialogs import thermal as dt
        from ogr_ui import i18n
        fem_i18n.install()
        before = i18n.current_language()
        m = soil(ny=6)
        with tm_open(m) as o:
            i18n.set_language("es")
            try:
                d = dt.ThermalPropertyDialog(o.model, lambda kw: None)
                source, curve = d.combos["content_source"], d.combos["curve"]
                assert source.currentData() == "flow" and not d.boxes["content"].isEnabled()
                assert source.currentText() == "El del flujo de la fase"
                assert curve.currentText().startswith("De la retención")
                assert not d.boxes["liquidus"].isEnabled()
                got = d.changes()["freezing"]
                assert got["content"] is None and got["content_source"] == "flow"
                assert (got["curve"], got["liquidus"], got["residual"]) == ("retention", 0.0, 0.0)
                source.setCurrentIndex(source.findData("given"))
                assert d.boxes["content"].isEnabled()
            finally:
                i18n.set_language(before)


def tm_open(m):
    from test_gui_thermal_v0132 import _Open
    return _Open(m)

