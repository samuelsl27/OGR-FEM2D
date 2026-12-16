# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.157 (spec 033, part B, T5 to T9) — the water that freezes in the model,
the file, the results and the operations. Against:

* **the model** (D14): its rules, each with the field it names; the
  transient with water and theta != 1 or the consistent capacity, refused
  naming the material; the law with a conductivity, and the capacity by
  components with a rho c, refused (rule 7);
* **the file** (D17): version 31 back to the same model and bytes; a file of
  version 30, with no water and the constants of D13;
* **the fingerprint**: a model without water keeps it, whatever its constants;
  with water, the constants move it;
* **the translation and the engine**: the column through the model is the
  column of the engine (the same temperatures);
* **the results**: the ``water`` of the ``.h5``, the quantities of the
  catalogue, the latent heat of the balance, the notes and the report;
* **the operations**: the water given by ``thermal_property_set`` and the
  constants by ``thermal_settings``;
* **rule 7**: every field of the water moves the number through the model.

Mutations (v0.0.157, by hand, each makes a test fail): (1) the water left out
of the translation; (2) the constants of the settings not passed to the
engine; (3) ``freezing`` left out of the file; (4) the constants left out of
the fingerprint with water.
"""
from __future__ import annotations

import json
import tempfile
from dataclasses import replace
from pathlib import Path

import h5py
import numpy as np

import _format
from ogr_core.api import OgrApiError as ApiError
from ogr_fem2d import api
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import freezing as fz
from ogr_fem2d.engine.reference import thermal as th
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import edit, fingerprint, ogr_file, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.model import thermal as mt
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import store
from ogr_fem2d.results import thermal as rt

WATER = md.FreezingWater(porosity=0.4, content=0.3, dry_density=1600.0, solidus=-1.0,
                         residual=0.1, capacity="components", solid_heat=750.0, law="johansen",
                         solid_conductivity=3.0)


def column(water=WATER, prop=None, ny=40, mesh=True, **settings):
    """A column 0.1 x 1.5 m of Q4, -8 C at the top and 3 C at the base, from 3 C,
    five days (one stage)."""
    prop = md.ThermalProperty(freezing=water) if prop is None else prop
    s = dict(enabled=True, transient=True, initial_temperature=3.0, lumped=True, steps=10,
             tolerance=1e-7)
    s.update(settings)
    m = md.Model(
        boundaries=(md.Boundary("e", md.EXTERNAL, ((0.0, 0.0), (0.1, 0.0), (0.1, 1.5),
                                                    (0.0, 1.5)), True,
                                tuple(md.SegmentAttr(k, None, d) for k, d in
                                      ((0, 1), (1, ny), (2, 1), (3, ny)))),),
        materials=(md.Material("m", "Terreno", 1e4, 0.3, thermal=prop),),
        stages=(md.Stage("1", "1", time=5 * 86400.0),),
        assignments=(md.Assignment((0.05, 0.75), "m", (False,)),),
        mesh_settings=g.MeshSettings(kind=g.MAPPED, nodes_per_element=4),
        thermal=md.ThermalSettings(**s))
    m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, -8.0,
                                   span=md.Span("e", (0.1, 1.5), (0.0, 1.5)))
    m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, 3.0,
                                   span=md.Span("e", (0.0, 0.0), (0.1, 0.0)))
    return translate.mesh(m) if mesh else m


def problems(m):
    return [f"{w}: {y}" for w, y in mt.problems(m)]


def refuses(fn, *words):
    try:
        fn()
    except (md.ModelError, ApiError) as exc:
        text = str(exc)
        assert all(w in text for w in words), text
        return
    raise AssertionError("not refused")


class TestTheModel:
    def test_the_rules_of_the_water(self):
        bad = {
            "porosity and its water content": replace(WATER, porosity=None),
            "is above the porosity": replace(WATER, content=0.5),
            "solidus": replace(WATER, solidus=0.5),
            "the heat of the solids c_s": replace(WATER, solid_heat=None),
            "is not one of": replace(WATER, curve="cubic"),
            "the width is the exponential": replace(WATER, width=1.0),
            "kappa, chi and eta": replace(WATER, chi=0.75),
            "particles": replace(WATER, solid_conductivity=None),
        }
        for words, w in bad.items():
            m = column(w, mesh=False)
            assert any(words in p for p in problems(m)), (words, problems(m))
        assert not problems(column())

    def test_rule_seven_with_the_property(self):
        m = column(prop=md.ThermalProperty(conductivity=2.0, freezing=WATER), mesh=False)
        assert any("would do nothing" in p for p in problems(m))
        m = column(prop=md.ThermalProperty(capacity=2e6, freezing=WATER), mesh=False)
        assert any("by components gives the heat capacity" in p for p in problems(m))

    def test_a_transient_with_water_needs_theta_one_and_lumped(self):
        for kw in (dict(theta=0.5), dict(lumped=False)):
            refuses(lambda kw=kw: mt.check(column(**kw)), "'m'", "theta = 1")

    def test_without_water_the_material_still_needs_its_conductivity(self):
        m = column(prop=md.ThermalProperty(capacity=2e6))
        refuses(lambda: mt.check(m), "no conductivity")


class TestTheFile:
    def test_back_to_the_same_model_and_bytes(self):
        m = column(replace(WATER, curve="table", solidus=None,
                           table=((-2.0, 0.1), (-0.5, 0.6), (0.0, 1.0))))
        m = edit.set_thermal(m, latent_heat=334000.0, ice_conductivity=2.2)
        text = ogr_file.dumps(m)
        back = ogr_file.from_dict(json.loads(text))
        assert back == m and ogr_file.dumps(back) == text
        d = json.loads(text)
        assert d["format_version"] == 34 == ogr_file.FORMAT_VERSION
        assert d["materials"][0]["thermal"]["freezing"]["table"][1] == [-0.5, 0.6]
        assert d["thermal"]["latent_heat"] == 334000.0

    def test_a_file_of_version_30(self):
        d = _format.without_31(json.loads(ogr_file.dumps(column())))
        d["format_version"] = 30
        back = ogr_file.from_dict(d)
        assert back.materials[0].thermal.freezing is None
        assert back.thermal.latent_heat == md.ThermalSettings().latent_heat == 333700.0


class TestTheFingerprint:
    def test_without_water_the_constants_do_not_move_it(self):
        m = column(prop=md.ThermalProperty(conductivity=2.0, capacity=2e6))
        other = edit.set_thermal(m, latent_heat=1.0, water_conductivity=9.0)
        assert fingerprint.model_fingerprint(m) == fingerprint.model_fingerprint(other)

    def test_with_water_they_do(self):
        m = column()
        assert fingerprint.model_fingerprint(m) != fingerprint.model_fingerprint(
            edit.set_thermal(m, latent_heat=334000.0))
        assert fingerprint.model_fingerprint(m) != fingerprint.model_fingerprint(
            edit.set_material_thermal(m, "m", freezing={"residual": 0.2}))


class TestTheTranslation:
    def test_the_column_through_the_model_is_that_of_the_engine(self):
        m = column()
        (st,) = list(mt.stages(m))
        assert st.converged and st.notes["enthalpy"] and "freezing" in st.notes
        # the same column straight to the engine
        nodes = np.asarray(m.mesh.nodes, dtype=float)
        e = len(m.mesh.elements)
        top = [i for i, p in enumerate(nodes) if abs(p[1] - 1.5) < 1e-12]
        base = [i for i, p in enumerate(nodes) if abs(p[1]) < 1e-12]
        s = th.ThermalSystem(nodes, tuple(tuple(x) for x in m.mesh.elements), np.ones(e),
                             np.ones(e), np.zeros(e), np.zeros(e), np.zeros(e),
                             water_of=np.zeros(e, dtype=int), waters=(mt.engine_water(WATER),),
                             fixed=tuple(th.Fixed(i, -8.0) for i in top)
                             + tuple(th.Fixed(i, 3.0) for i in base))
        r = th.transient(s, np.full(len(nodes), 3.0), 0.0, 5 * 86400.0, 10, 1.0, 1.0, True,
                         tolerance=1e-7)
        assert np.max(np.abs(r.temperature - st.temperature)) < 1e-9
        # the water of every element: frozen at the top, not at the base
        assert st.water.shape == (3, e)
        y = nodes[np.asarray(m.mesh.elements)].mean(axis=1)[:, 1]
        assert np.all(st.water[0, y > 1.45] < 1.0) and np.all(st.water[0, y < 0.05] == 1.0)

    def test_the_constants_reach_the_engine(self):
        a = list(mt.stages(column()))[0].temperature
        b = list(mt.stages(edit.set_thermal(column(), latent_heat=2 * 333700.0)))[0].temperature
        assert np.max(np.abs(a - b)) > 0.01


class TestTheResults:
    def test_the_column_through_the_calculation(self):
        m = column()
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "m.ogrfem2d"
            ogr_file.write(m, path)
            assert calc.calculate(m, path, RUST).status == "complete"
            r = calc.open_results(path, m).results
            store.read(calc.results_path(path))          # its shapes checked, or it raises
            data = r.thermal(0)
            assert data["water"].shape == (len(m.mesh.elements), 3)
            tv = rt.ThermalView(r, 0)
            frozen = tv.per_element("frozen_fraction")
            assert np.nanmax(frozen) > 0.5 and np.nanmin(frozen) == 0.0
            assert abs(tv.at("unfrozen_water", 0.05, 0.01) - 0.3) < 1e-12
            assert tv.at("ice_content", 0.05, 1.49) > 0.1
            b = tv.balance()
            entered = b["fixed"] + b["convection"] + b["flux"] + b["source"]
            assert b["latent"] < 0.0 and abs(b["stored"] - entered) < 1e-6 * abs(b["stored"])
            notes = data["notes"]
            assert notes["freezing"]["materials"]["m"]["law"] == "johansen"
            assert notes["freezing"]["constants"]["latent_heat"] == 333700.0
            with h5py.File(calc.results_path(path), "r") as h:
                deciding = [row[0].decode() for row in h["deciding"][()]]
            assert any("heat: the phase change" in w for w in deciding)
            assert any("heat: the water that freezes in material 'm'" in w for w in deciding)


class TestTheOperations:
    def test_the_water_and_the_constants(self):
        m = column(prop=md.ThermalProperty(conductivity=2.0, capacity=2e6))
        with tempfile.TemporaryDirectory() as d:
            ogr_file.write(m, Path(d) / "m.ogrfem2d")
            ws = api.workspace(workdir=d)
            pid = api.call(ws, "project_open", path="m.ogrfem2d")["project_id"]

            def c(name, /, **kw):
                return api.call(ws, name, project_id=pid, **kw)
            try:
                got = c("thermal_property_set", material="m",
                        freezing={"porosity": 0.4, "content": 0.3, "solidus": -1.0})
                assert got["thermal"]["freezing"]["solidus"] == -1.0
                got = c("thermal_property_set", material="m", freezing={"residual": 0.2})
                assert got["thermal"]["freezing"]["porosity"] == 0.4
                assert got["thermal"]["freezing"]["residual"] == 0.2
                got = c("thermal_settings", latent_heat=334000.0)
                assert got["settings"]["enabled"] is True
                assert got["settings"]["latent_heat"] == 334000.0
                refuses(lambda: c("thermal_property_set", material="m",
                                  freezing={"colour": 1}), "colour")
                got = c("thermal_property_set", material="m", freezing={})
                assert got["thermal"]["freezing"] is None
            finally:
                ws.shutdown()


class TestRuleSeven:
    def test_every_field_of_the_water_moves_the_number(self):
        t0 = list(mt.stages(column()))[0].temperature
        variants = {
            "porosity": dict(porosity=0.45), "content": dict(content=0.25),
            "dry_density": dict(dry_density=1500.0), "liquidus": dict(liquidus=-0.3),
            "solidus": dict(solidus=-2.0), "residual": dict(residual=0.3),
            "latent": dict(latent=False), "solid_heat": dict(solid_heat=1000.0),
            "solid_conductivity": dict(solid_conductivity=4.0), "texture": dict(texture="fine"),
            "dry": dict(dry="crushed"),
        }
        for name, kw in variants.items():
            t1 = list(mt.stages(column(replace(WATER, **kw))))[0].temperature
            assert np.max(np.abs(t1 - t0)) > 1e-3, name
        cote = replace(WATER, law="cote_konrad", kappa_unfrozen=4.6, kappa_frozen=1.7, chi=0.75,
                       eta=1.2)
        base = list(mt.stages(column(cote)))[0].temperature
        for name, kw in (("kappa_unfrozen", dict(kappa_unfrozen=3.0)),
                         ("kappa_frozen", dict(kappa_frozen=1.0)), ("chi", dict(chi=0.5)),
                         ("eta", dict(eta=1.5))):
            t1 = list(mt.stages(column(replace(cote, **kw))))[0].temperature
            assert np.max(np.abs(t1 - base)) > 1e-4, name
        width = replace(WATER, curve="exponential", solidus=None, width=1.0)
        a = list(mt.stages(column(width)))[0].temperature
        b = list(mt.stages(column(replace(width, width=2.0))))[0].temperature
        assert np.max(np.abs(a - b)) > 1e-3
