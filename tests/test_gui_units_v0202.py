# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.202 (spec 040, part A: T3–T9; D3, D4, D5) — every magnitude of the
dialogs, of the canvas and of the results in the units of the model.

The factors are not those of the program: a foot is 0.3048 m and a pound of
force 4.4482216152605 N, exactly (NIST SP 811, B.8), and the rest is made of
them here.

Invariants protected:

* **Variation with Depth** in a model in feet reads ft, psf/ft and psf: the
  profile b of SLP-46 (cu = 300 + 5 z psf), typed in feet, gives the c and the
  rate of ``modelo_b`` of case 054, set up in SI;
* **feet → SI → feet**, dialog by dialog: what is typed in feet is kept in SI
  and shown again as typed; what is not touched is kept as it was, to the last
  bit;
* **the numbers**: a box shows three figures of its value (an E of 1e-5 is
  not «0.000») and keeps what was typed;
* **axisymmetry**: a flow is said of the whole ring;
* **the time** in the unit of the project in the tabs of Interpret and in the
  functions of the heat, in seconds in those of a dynamic model.
"""
from __future__ import annotations

import os
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from ogr_core.units import Quantity as Q  # noqa: E402

import _flow  # noqa: E402
from ogr_fem2d.gui import units  # noqa: E402
from ogr_fem2d.gui.dialogs import complements, dynamic, fields, flow, interfaces  # noqa: E402
from ogr_fem2d.gui.dialogs import liners, water_settings  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import ogr_file  # noqa: E402

APP = QApplication.instance() or QApplication([])

FT = 0.3048                                  # m
LBF = 4.4482216152605e-3                     # kN
PSF = LBF / FT ** 2                          # kPa
CASE = Path(__file__).resolve().parents[1] / "validacion" / "casos" / "054-terraplen-su-variable"


def near(a, b, rel=1e-9) -> bool:
    return abs(a - b) <= rel * max(abs(a), abs(b))


def feet(m: md.Model, **changes) -> md.Model:
    return replace(m, units="imperial_psf", **changes)


class TestTheVariationWithDepth:
    def test_slp_46_typed_in_feet(self):
        given = ogr_file.read(CASE / "modelo_b.ogrfem2d")
        clay = given.material("clay")
        bare = feet(given, materials=tuple(replace(x, variations=()) for x in given.materials))
        d = complements.VariationsDialog(bare, "clay", lambda kw: None)
        heads = [d.table.horizontalHeaderItem(c).text() for c in range(5)]
        assert heads[2:] == ["Datum (ft)", "Rate with the depth (psf/ft)", "Cut-off (psf)"]
        d.references[1].setCurrentIndex(d.references[1].findData(md.LAYER_TOP))
        d.table.item(1, 3).setText("5")
        (row,) = d.variations()
        assert near(row["rate"], clay.variations[0].rate)
        assert near(row["rate"], 5 * PSF / FT)
        # and the cu of the top of the foundation: 300 psf = 14.4 kPa (I-73)
        box = fields.Number(bare, None, Q.PRESSURE)
        box.box.setValue(300.0)
        assert near(box.value(), clay.cohesion, 1e-6)

    def test_all_its_numbers_and_back(self):
        m = feet(_flow.rectangle())
        got = []
        d = complements.VariationsDialog(m, "soil", lambda kw: got.append(kw))
        for col, text in ((2, "10"), (3, "4"), (4, "900")):
            d.table.item(0, col).setText(text)
        d._accept()
        (v,) = got[0]["variations"]
        assert near(v["datum"], 10 * FT) and near(v["rate"], 4 * PSF / FT)
        assert near(v["cutoff"], 900 * PSF)
        mat = replace(m.materials[0], variations=(md.Variation(**v),))
        m = replace(m, materials=(mat,))
        d = complements.VariationsDialog(m, "soil", lambda kw: got.append(kw))
        assert [d.table.item(0, c).text() for c in (2, 3, 4)] == ["10", "4", "900"]
        assert tuple(md.Variation(**r) for r in d.variations()) == mat.variations   # to the bit

    def test_the_water_of_a_crack(self):
        ext = _flow.rectangle()
        line = md.Boundary("crack", md.TENSION_CRACK, ((1.0, 3.0), (4.0, 3.0)), False)
        m = feet(ext, boundaries=ext.boundaries + (line,),
                 tension_cracks=(md.TensionCrack("crack", md.CRACK_DEPTH, depth=1.1),))
        d = complements.CrackWaterDialog(m, lambda kw: None)
        assert d.changes() == []                       # 1.1 m kept, not through the feet
        assert d.table.horizontalHeaderItem(3).text() == "Elevation (ft)"
        d.modes[0].setCurrentIndex(d.modes[0].findData(md.CRACK_ELEVATION))
        d.table.item(0, 3).setText("12")
        (call,) = d.changes()
        assert near(call["elevation"], 12 * FT)


class TestTheFlow:
    def test_the_hydraulic_property(self):
        m = feet(_flow.rectangle(), permeability_unit="ft/d")
        d = flow.HydraulicPropertyDialog(m, lambda kw: None, material="soil")
        kept = d.changes()
        assert kept["ks"] == m.materials[0].hydraulic.ks
        d.ks.setText("2")
        for key, text in (("wc_sat", "0.4"), ("wc_res", "0.05"), ("wc_alpha", "0.5"),
                          ("wc_n", "2"), ("mv", "1e-6")):
            d.retention[key].setText(text)
        d.function.setCurrentIndex(d.function.findData("fredlund_xing"))
        d.params["fx_a"].setText("200")
        got = d.changes()
        assert near(got["ks"], 2 * FT / 86400) and near(got["fx_a"], 200 * PSF)
        assert near(got["wc_alpha"], 0.5 / FT) and near(got["mv"], 1e-6 / PSF)
        assert got["wc_sat"] == 0.4 and got["wc_n"] == 2.0
        d.function.setCurrentIndex(d.function.findData("van_genuchten"))
        d.params["vg_alpha"].setText("0.25")
        d.params["vg_n"].setText("3")
        assert near(d.changes()["vg_alpha"], 0.25 / FT)
        d.function.setCurrentIndex(d.function.findData("user"))
        d.curve.setPlainText("0, 2\n100, 0.5")
        (s0, k0), (s1, k1) = d.changes()["user_curve"]
        assert s0 == 0.0 and near(s1, 100 * PSF) and near(k1, 0.5 * FT / 86400)

    def test_the_a_of_gardner_goes_with_its_n(self):
        m0 = _flow.rectangle(hydraulic=md.Hydraulic(ks=1e-5, model="gardner", gardner_a=2.0,
                                                    gardner_n=3.0))
        d = flow.HydraulicPropertyDialog(feet(m0), lambda kw: None, material="soil")
        assert near(float(d.params["gardner_a"].text()), 2.0 * FT ** 3)
        assert d.changes()["gardner_a"] == 2.0
        shown = float(d.params["gardner_a"].text())
        d.params["gardner_n"].setText("2")             # the a on screen is now 1/ft²
        assert near(d.changes()["gardner_a"], shown / FT ** 2)

    def test_the_conditions(self):
        m = feet(_flow.rectangle(), permeability_unit="ft/s")
        d = flow.FlowConditionDialog(m)
        for kind, text, want in ((md.TOTAL_HEAD, "20", 20 * FT), (md.PRESSURE_HEAD, "3", 3 * FT),
                                 (md.NODAL_FLOW, "0.01", 0.01 * FT ** 2),
                                 (md.INFILTRATION, "1e-6", 1e-6 * FT)):
            d.kind.setCurrentIndex(d.kind.findData(kind))
            d.value.setText(text)
            assert near(d.params()["value"], want), kind
        d = flow.FlowConditionsDialog(m, 0, lambda op, kw: None)
        assert d.changes() == [] and near(float(d.table.item(0, 2).text()), 8.0 / FT)
        d.table.item(0, 2).setText("30")
        (call,) = d.changes()
        assert near(call["value"], 30 * FT)

    def test_the_settings(self):
        d = flow.FlowSettingsDialog(feet(_flow.rectangle()), lambda kw: None)
        assert d.changes() == {}
        d.tolerance.setText("0.001")
        d.transient.setChecked(True)
        d.initial.setCurrentIndex(d.initial.findData("pressure_head"))
        d.p0.setText("-10")
        got = d.changes()
        assert near(got["tolerance"], 0.001 * FT)
        assert near(got["initial_pressure_head"], -10 * FT)

    def test_a_flow_of_the_whole_ring(self):
        """In axisymmetry the flow kept is the ring's (REP-29)."""
        m = _flow.rectangle()
        assert units.measure(m, "flow") == (1.0, "m³/s per m")
        ring = replace(m, analysis=md.AXISYMMETRIC)
        assert units.measure(ring, "flow") == (1.0, "m³/s (whole ring)")
        got = {"stages": [{"stage": "1", "converged": True, "iterations": 1, "head": [5.0, 8.0],
                           "balance": {"inflow": 2.0, "outflow": 2.0, "imbalance": 0.0},
                           "seepage_face": [], "sections": [{"name": "A", "flux": 2.0}]}]}
        assert "section A: 2 m³/s (whole ring)" in flow.flow_run_text(got, ring)
        text = flow.flow_run_text(got, feet(ring))
        assert f"{2.0 / FT ** 3:.6g} ft³/s (whole ring)" in text
        assert f"from {5 / FT:.6g} to {8 / FT:.6g} ft" in text

    def test_the_pressure_grid(self):
        grid = md.WaterGrid("pore_pressure", "idw", ((0.1, 0.2, 30.0), (5.0, 0.2, 10.0),
                                                     (5.0, 3.0, 0.0)))
        m = feet(_flow.rectangle())
        m = replace(m, water=replace(m.water, grid=grid))
        d = water_settings.WaterGridDialog(m, lambda op, kw: None)
        assert d.changes() == {}
        assert near(float(d.table.item(0, 2).text()), 30.0 / PSF)
        d.paste.setPlainText("0, 0, 100\n10, 0, 200\n10, 10, 0")
        d._read_paste()
        pts = d.changes()["points_xyv"]
        assert all(near(a, b) for p, q in zip(pts, ((0, 0, 100 * PSF), (10 * FT, 0, 200 * PSF),
                                                    (10 * FT, 10 * FT, 0))) for a, b in zip(p, q))
        d.kind.setCurrentIndex(d.kind.findData("total_head"))      # the same texts are now ft
        assert near(d.points()[0][2], 100 * FT)


class TestTheStructures:
    def _model(self):
        m = _flow.rectangle()
        liner = md.LinerProperty("beam", "Beam", components=(
            md.LinerComponent(E=3e7, nu=0.2, area=0.31, inertia=0.0021),))
        joint = md.JointProperty("j", "J", kn=1e5, ks=1e4)
        pile = md.Pile("p", "beam", "j", spacing=2.1, diameter=0.7, tip_resistance=450.0,
                       head_loads=((0.0, -333.0),), installed=(True,))
        line = md.Boundary("p", md.JOINT, ((5.0, 4.0), (5.0, 1.0)), False)
        return feet(m, liner_properties=(liner,), joint_properties=(joint,), piles=(pile,),
                    boundaries=m.boundaries + (line,))

    def test_a_pile(self):
        m = self._model()
        d = interfaces.PileDialog(m, 0)
        assert near(d.values()["spacing"], 1.0)        # 1 m by default, whatever the system
        for key, text in (("spacing", "6"), ("diameter", "2"), ("perimeter", "7"),
                          ("tip_stiffness", "1000"), ("tip_area", "3"),
                          ("tip_resistance", "5000")):
            d.fields[key].setText(text)
        got = d.values()
        for key, want in (("spacing", 6 * FT), ("diameter", 2 * FT), ("perimeter", 7 * FT),
                          ("tip_stiffness", 1000 * PSF / FT), ("tip_area", 3 * FT ** 2),
                          ("tip_resistance", 5000 * LBF)):
            assert near(got[key], want), key
        d = interfaces.PilesDialog(m, lambda op, **kw: (None, None))
        assert d.changes() == []
        assert d.table.horizontalHeaderItem(3).text() == "S (ft)"
        d.heads.item(1, 0).setText("-1000")
        ((_k, args),) = d.changes()
        assert near(args["head_loads"]["1"][1], -1000 * LBF)

    def test_the_components_of_a_liner(self):
        m = self._model()
        calls = []
        d = liners.LinerPropertiesDialog(lambda: m, lambda op, **kw: (calls.append(kw), None))
        (row,) = d.components()
        assert {k: row[k] for k in ("E", "nu", "area", "inertia")} == {
            "E": 3e7, "nu": 0.2, "area": 0.31, "inertia": 0.0021}
        col = {d.table.horizontalHeaderItem(c).text(): c for c in range(d.table.columnCount())}
        assert near(float(d.table.item(0, col["Area (ft²/ft)"]).text()), 0.31 / FT)
        assert near(float(d.table.item(0, col["Inertia (ft⁴/ft)"]).text()), 0.0021 / FT ** 3)
        d.formulation.setCurrentIndex(d.formulation.findData(md.GEOSYNTHETIC))  # J is its
        d.tensile_stiffness.setText("20000")
        d.apply()
        assert near(calls[-1]["tensile_stiffness"], 20000 * LBF / FT)

    def test_a_comma_is_not_a_decimal_mark(self):
        d = interfaces.PileDialog(self._model(), 0)
        d.fields["spacing"].setText("2,5")
        try:
            d.values()
        except ValueError as err:
            assert err.args[0] == "spacing"
        else:
            raise AssertionError("2,5 was read as a number")


class TestTheDynamic:
    def test_the_loads_and_the_boundaries(self):
        m = feet(_flow.rectangle())
        m = replace(m, dynamics=replace(m.dynamics, functions=(md.TimeFunction("f"),)))
        calls = []
        said = lambda op, **kw: (calls.append((op, kw)), None)  # noqa: E731
        d = dynamic.DynamicLoadsDialog(lambda: m, said)
        for kind, want in ((md.DYN_FORCE, LBF / FT), (md.DYN_TRACTION, PSF),
                           (md.DYN_DISPLACEMENT, FT), (md.DYN_WAVE_ACCELERATION, FT)):
            d.kind.setCurrentIndex(d.kind.findData(kind))
            d.use_x.setChecked(True)
            d.x.setValue(7.0)
            d.add()
            assert near(calls[-1][1]["x"], 7 * want), kind
        d = dynamic.DynamicBoundariesDialog(lambda: m, said)
        d.kind.setCurrentIndex(d.kind.findData(md.DYN_NODE))
        d.kx.setValue(10.0)
        d.mass.setValue(10.0)
        d.add()
        kw = calls[-1][1]
        assert near(kw["kx"], 10 * LBF / FT ** 2) and kw["ky"] == 0.0
        # lbf s²/ft per ft: a force over an acceleration, per length
        assert near(kw["mass"], 10 * LBF / FT ** 2)

    def test_the_settings_untouched(self):
        m = feet(_flow.rectangle())
        d = dynamic.DynamicSettingsDialog(m, lambda kw: None)
        assert d.changes() == {} and near(d.gravity.value(), m.dynamics.gravity / FT, 1e-5)

    def test_the_time_of_a_function(self):
        m = replace(_flow.rectangle(), time_unit="d")
        f = md.TimeFunction("f", points=((0.0, 1.0), (86400.0, 3.0)))
        m = replace(m, dynamics=replace(m.dynamics, functions=(f,)))
        said = lambda op, **kw: ({"function": "f"}, None)  # noqa: E731
        d = dynamic.TimeFunctionsDialog(lambda: m, said)
        assert d.points.toPlainText() == "0 1\n1 3" and "t in d" in d.points_label.text()
        assert d.values()["points"] == [[0.0, 1.0], [86400.0, 3.0]]
        d.points.setPlainText("0 1\n2 3")
        assert d.values()["points"] == [[0.0, 1.0], [172800.0, 3.0]]
        shaken = replace(m, stages=(replace(m.stages[0], dynamic=True, time=1.0),))
        d = dynamic.TimeFunctionsDialog(lambda: shaken, said)
        assert d.points.toPlainText() == "0 1\n86400 3" and "t in s" in d.points_label.text()


class TestTheNumbers:
    def test_three_figures_at_least(self):
        m = md.Model()
        n = fields.Number(m, 1e-5, Q.PRESSURE)
        assert float(n.box.cleanText()) == 1e-5 and n.value() == 1e-5
        n.set(5.0)
        assert n.box.cleanText() == "5.000"
        for v in (1e-5, 0.3, 0.000123456, 4567.891, 2.5e-9):
            n.set(v)
            assert abs(float(n.box.cleanText()) - v) <= 0.005 * v, v

    def test_typed_it_is_kept_and_seen(self):
        from PySide6.QtTest import QTest
        n = fields.Number(md.Model(), 1.0, Q.PRESSURE)
        n.box.selectAll()
        QTest.keyClicks(n.box, "1e-5")
        n.box.interpretText()
        assert n.value() == 1e-5 and float(n.box.cleanText()) == 1e-5

    def test_the_permeability_in_feet(self):
        m = replace(md.Model(), permeability_unit="ft/d")
        assert near(1.0 / units.permeability_factor(m), FT / 86400)
        m = replace(m, permeability_unit="ft/s")
        assert near(1.0 / units.permeability_factor(m), FT)


class TestTheResults:
    def test_their_units(self):
        """Each factor of the window of Interpret, made of the foot and the pound."""
        from ogr_fem2d.gui.interpret import dynamic as gd
        from ogr_fem2d.gui.interpret import supports
        m = feet(_flow.rectangle())
        assert near(gd.channel_factor(m, "vx"), 1 / FT) and near(gd.channel_factor(m, "ax"), 1 / FT)
        assert near(gd.channel_factor(m, "sxx"), 1 / PSF)
        assert gd.channel_title(m, "ay") == "Vertical acceleration (ft/s²)"
        assert near(units.measure(m, supports.column_measure("liners", "N_start"))[0], FT / LBF)
        assert near(units.measure(m, supports.column_measure("liners", "M_start"))[0], 1 / LBF)
        assert near(units.measure(m, supports.column_measure("bolts", "N"))[0], 1 / LBF)
        got = {"kind": "links", "stage": "1", "units": "N kN/m", "convention": "N tension positive",
               "columns": ("owner", "s_start", "s_end", "N"),
               "rows": [{"owner": 0, "s_start": 0.0, "s_end": 2.0, "N": 10.0}]}
        d = supports.SupportsDialog(got, m, lambda op, **kw: (None, None))
        heads = [d.table.horizontalHeaderItem(c).text() for c in range(4)]
        assert heads == ["owner", "s_start (ft)", "s_end (ft)", "N (lbs/ft)"]
        ((_name, xs, ys),) = d.series()
        assert near(xs[0], 1 / FT) and near(ys[0], 10 * FT / LBF)

    def test_the_velocities_and_the_time_of_a_stage(self):
        import test_gui_flow_v0065 as tg
        from ogr_fem2d.model import translate
        m = translate.mesh(feet(_flow.rectangle(npe=6), time_unit="d"))
        m = replace(m, flow=replace(m.flow, transient=False))
        with tg._Open(m, calculated=True) as o:
            o.w.act_interpret()
            win = o.w.interpret_window
            assert win.unit_text("discharge_x") == "ft/s" and near(win.factor("discharge_x"), 1 / FT)
            assert win.unit_text("v_x") == "ft/s"
            assert near(win.factor("a_x"), 1 / FT)
            # the tabs, in days: the window fills them from the model and its results
            m2, kept = o.w.session.model, win.session
            win.session = SimpleNamespace(model=replace(
                m2, flow=replace(m2.flow, transient=True),
                stages=(replace(m2.stages[0], time=129600.0),)))
            try:
                assert win.stage_label({"id": m2.stages[0].id, "name": "Rain"}) == \
                    "Rain (t = 1.5 d)"
            finally:
                win.session = kept


class TestTheCanvas:
    def test_the_conditions_of_the_flow_with_their_unit(self):
        from ogr_fem2d.gui.main_window import MainWindow
        w = MainWindow()
        try:
            w.view.set_model(feet(_flow.rectangle()), 0)
            texts = [label.text() for _item, label in w.view.flow_items]
            assert f"H={8 / FT:.4g} ft" in texts, texts
        finally:
            w.confirm_discard = lambda: True
            w.close()
