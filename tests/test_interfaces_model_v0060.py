# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.60 (spec 016, part C: T9 to T13; D2, D4-D8, D12, D13) — the
structural interfaces, the piles, the geosynthetics and the infinite
boundary in the model, the file, the translation, the operations and the
results.

Invariants protected:

* **the file (version 11)** keeps every one of them, and a model without
  them keeps its fingerprint (the older files are tested as before);
* **the rules**: an interface or a pile on a boundary of kind joint of its
  own; a pile with a section of beams, elastic; an infinite condition on the
  external boundary, in every stage; a closed line only for an interface; a
  geosynthetic without J refused when calculating (it has no default, P22);
* **the translation**: a geosynthetic between two joints is one link per
  side of the line and two joint elements per side; a pile, its beams, its
  two joints scaled by perimeter / (2 S), its tip and its head force / S;
  the infinite boundary, one element per side of the mesh on it, with its
  pole (the centroid by default) and what decides it with the result
  (rule 12);
* **the results**: the links per owner; the joint elements by OWNER (the
  sides of an interface apart); the table of a support gives the rows of
  what is not installed with their reason; the evolution follows a point
  stage by stage; the CSV is the table;
* **the operations**, one step each, with their undo.

Teeth (mutations, each caught): the pile's shaft without its scale; the
head force not divided by S; the default pole at the origin; the rows of
what is not installed left out; the owner of the joints the line.
"""
from __future__ import annotations

import math
import tempfile
from dataclasses import replace
from pathlib import Path

import _models
from ogr_fem2d import api
from ogr_fem2d.api.workspace import Held
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.reference import link as lk
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import fingerprint, ogr_file, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import links as rk
from ogr_fem2d.results import supports


def _geo(stages=1):
    """The two layers with a geosynthetic between two joints at y = -2."""
    m = _models.with_stages(_models.layers(), stages)
    m = ed.add_joint_property(m, None, criterion="mohr_coulomb", cohesion=0.0, phi=30.0)
    m = ed.add_liner_property(m, "geo", formulation=md.GEOSYNTHETIC, tensile_stiffness=2000.0,
                              tensile_strength=200.0)
    return ed.add_interface(m, "geo", [(0.0, -2.0), (20.0, -2.0)], "j1", "j1", open_start=True,
                            open_end=True, install=m.stages[-1].id)


def _pile():
    m = _models.layers()
    m = ed.add_joint_property(m, None, criterion="mohr_coulomb", cohesion=0.0, phi=20.0)
    m = ed.add_liner_property(m, "sec", components=(md.LinerComponent(E=3e7, nu=0.2, area=0.785,
                                                                      inertia=0.049),))
    m = ed.add_pile(m, "sec", "j1", [(10.0, 0.0), (10.0, -6.0)], spacing=3.0, diameter=1.0,
                    tip_stiffness=1e6, tip_resistance=300.0)
    return ed.set_pile(m, 0, head_loads=((0.0, -50.0),))


def _far():
    m = _models.tunnel(half=4.0, stages=2)
    m = replace(m, default_restraint=md.INFINITE,
                assignments=(m.assignments[0], replace(m.assignments[1], excavated=(False, True))))
    return m


class TestTheFile:
    def test_everything_back(self):
        m = translate.mesh(_pile())
        m = ed.set_infinite_pole(_geo(), (10.0, -5.0))
        for model in (translate.mesh(_pile()), translate.mesh(m)):
            back = ogr_file.from_dict(ogr_file.to_dict(model))
            assert back == model
        assert ogr_file.FORMAT_VERSION == 11

    def test_a_model_without_them_keeps_its_fingerprint(self):
        m = translate.mesh(_models.layers())
        d = ogr_file.to_dict(m)
        assert "interfaces" in d and d["interfaces"] == [] and d["infinite_pole"] is None
        bare = replace(m, interfaces=(), piles=(), infinite_pole=None)
        assert fingerprint.model_fingerprint(bare) == fingerprint.model_fingerprint(m)


class TestTheRules:
    def _rules(self, m):
        return {p.rule for p in md.problems(m)}

    def test_lines_and_sections(self):
        m = _pile()
        plastic = replace(m.liner_properties[0], components=(
            md.LinerComponent(E=3e7, nu=0.2, thickness=0.5, tension=1e3, compression=1e3),))
        assert "pile" in self._rules(replace(m, liner_properties=(plastic,)))
        assert "pile" in self._rules(replace(m, piles=(replace(m.piles[0], spacing=0.0),)))
        g = _geo()
        assert "interface" in self._rules(replace(g, interfaces=(replace(g.interfaces[0],
                                                                         liner="nope"),)))
        assert not self._rules(m) and not self._rules(g)

    def test_the_infinite_condition(self):
        m = _models.layers()
        bad = replace(m, conditions=m.conditions + (md.Condition(
            md.INFINITE, md.Span("contact", (0.0, -4.0), (20.0, -4.0)), active=(True,)),))
        assert "condition" in self._rules(bad)
        good = replace(m, conditions=m.conditions + (md.Condition(
            md.INFINITE, md.Span("ext", (0.0, -10.0), (20.0, -10.0)), active=(True,)),))
        assert "condition" not in self._rules(good)

    def test_a_geosynthetic_needs_j(self):
        m = translate.mesh(_geo())
        no_j = replace(m.liner_properties[0], tensile_stiffness=None)
        try:
            translate.to_engine(replace(m, liner_properties=(no_j,)))
        except md.ModelError as err:
            assert any(p.rule == "liner_property" for p in err.problems)
        else:
            raise AssertionError("a geosynthetic without J was calculated")


class TestTheTranslation:
    def test_a_geosynthetic_between_two_joints(self):
        m = translate.mesh(_geo())
        eng = translate.to_engine(m)
        line = m.mesh.liners[len(m.joints)]
        assert len(eng.links) == len(line) - 1 and not eng.beams
        assert all(eng.link_laws[k.law] == lk.LinkLaw(2000.0, lk.COMPRESSION, 200.0)
                   for k in eng.links)
        assert len(eng.joints) == 2 * (len(line) - 1) // 2
        assert {j.liner for j in eng.joints} == {"plus", "minus"}

    def test_a_pile(self):
        m = translate.mesh(_pile())
        eng = translate.to_engine(m)
        x = m.piles[0]
        assert all(abs(j.scale - math.pi / 6.0) < 1e-15 for j in eng.joints)
        tip = eng.links[-1]
        law = eng.link_laws[tip.law]
        assert law.slack == lk.TENSION and abs(law.limit - 100.0) < 1e-12
        assert abs(law.stiffness - 1e6 * x.base_area / 3.0) < 1e-6
        head = m.mesh.liners[len(m.joints) + len(m.interfaces)][0]
        loads = [q for q in eng.stages[0].nodal_loads if q.node == head]
        assert loads and abs(loads[0].fy + 50.0 / 3.0) < 1e-12
        assert abs(eng.sections[0].components[0].area - 0.785 / 3.0) < 1e-15

    def test_the_infinite_boundary(self):
        m = translate.mesh(_far())
        eng = translate.to_engine(m)
        assert eng.infinites and eng.infinite_pole == (0.0, 0.0)
        assert not eng.stages[0].restraints
        deciding = {what: value for what, value, _why in translate.deciding_values(m)}
        assert any("infinite" in what for what in deciding)
        moved = translate.to_engine(ed.set_infinite_pole(m, (0.5, 0.5)))
        assert moved.infinite_pole == (0.5, 0.5)
        from ogr_fem2d.model import infinite
        pole = infinite.pole_of(_models.layers())          # the centroid of 20 x 10
        assert abs(pole[0] - 10.0) < 1e-12 and abs(pole[1] + 5.0) < 1e-12


class TestTheResults:
    def test_links_owners_tables_and_the_evolution(self):
        m = translate.mesh(replace(_geo(2), loads=(md.DistributedLoad(
            md.Span("ext", (20.0, 0.0), (0.0, 0.0)), 50.0, 50.0, factors=(0.0, 1.0)),)))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "geo.ogrfem2d"
            ogr_file.write(m, path)
            calc.calculate(m, path)
            r = calc.open_results(path, m).read_anyway()
            rows = rk.rows(r, 1)
            assert rows and {row.owner for row in rows} == {len(m.liners)}
            owners = {int(row[0]) for row in r.joints()}
            assert owners == {0, 1}                      # the two sides of the interface
            first = supports.table(r, "links", 0)
            assert first and all(row["reason"] == supports.NOT_INSTALLED for row in first)
            joints0 = supports.table(r, "joints", 0)
            assert joints0 and all(row["reason"] == supports.NOT_INSTALLED for row in joints0)
            ev = supports.evolution(r, "links", len(m.liners), 10.0, "N")
            assert ev[0]["value"] is None and ev[1]["value"] is not None
            text = supports.to_csv(supports.table(r, "links", 1), "links", "2", "x")
            assert text.count("\n") == 8 + len(rows)


class TestTheOperations:
    def test_each_one_step(self):
        ws = api.workspace()
        m = _models.with_stages(_models.layers(), 2)
        pid = ws.add(Held(m)).id

        def c(op, **kw):
            return api.call(ws, op, project_id=pid, **kw)
        c("joint_property_set", name="Contacto", criterion="mohr_coulomb",
          values={"cohesion": 0.0, "phi": 30.0})
        geo = c("liner_property_set", formulation="geosynthetic", tensile_stiffness=2000.0,
                tensile_strength=200.0)["property"]
        sec = c("liner_property_set", components=[{"E": 3e7, "nu": 0.2, "area": 0.785,
                                                   "inertia": 0.049}])["property"]
        assert c("interface_add", liner=geo, vertices=[[0.0, -2.0], [20.0, -2.0]],
                 joint_plus="j1", joint_minus="j1", open_start=True, open_end=True,
                 install="2")["interface"] == 0
        c("interface_edit", interface=0, joint_minus="")
        assert ws.get(pid).project.model.interfaces[0].joint_minus == ""
        assert c("pile_add", section=sec, shaft="j1", vertices=[[10.0, 0.0], [10.0, -6.0]],
                 spacing=2.0, tip_stiffness=1e6, tip_resistance=200.0)["pile"] == 0
        c("pile_edit", pile=0, head_loads={"2": [0.0, -40.0]})
        assert ws.get(pid).project.model.piles[0].head_loads == ((0.0, 0.0), (0.0, -40.0))
        c("condition_default", kind="infinite")
        c("infinite_pole_set", pole=[10.0, -5.0])
        held = ws.get(pid).project.model
        assert held.default_restraint == md.INFINITE and held.infinite_pole == (10.0, -5.0)
        c("pile_delete", pile=0)
        c("interface_delete", interface=0)
        held = ws.get(pid).project.model
        assert held.piles == () and held.interfaces == ()
        assert all(b.kind != md.JOINT for b in held.boundaries)
