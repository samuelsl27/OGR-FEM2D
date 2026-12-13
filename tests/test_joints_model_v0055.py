# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.55 (spec 015, part C: T10 to T14; D3, D7-D11) — the joints in the
model, the file, the translation, the networks, the operations, the results
and the report. The model is the two layers of tests/_models.py (a 20 x 10
block, a contact at y = -4, a gravitational field), with joints.

Invariants protected:

* **the rules** (D9): a joint on a boundary that is not of kind joint, two
  joints on one boundary, a boundary of kind joint with none, a joint
  property with bad numbers, stages that take a joint out or slip before it
  is installed, a network on an open boundary or with no spacing, each
  refused with its site; joints in axisymmetry refused (D14);
* **the cuts** (D3): a joint drawn across the contact puts a vertex in both,
  and one drawn beyond the external is trimmed there;
* **the regions do not see the joints**: the same regions with a joint;
* **the file**: version 10 keeps the joints, the networks and the joint
  elements and copies of the mesh; a file of version 9 is read without
  them; **the fingerprint** of a model without joints is the one it had
  before them, and moves with a joint, its property or its stages;
* **the translation**: the joint elements of the mesh go to the engine with
  the law of their property and their stages, and a condition at a vertex
  that a joint splits holds every copy; what decides the result says the
  integration, the tension, the entry, the stiffnesses, phi_max, the mark
  of the SSR and the ends (rule 12); **rule 7**: the ends, the stage of
  installation and the stage it slips from move the number;
* **the networks** (D10): every joint on its line, the lines a spacing
  apart, inside the boundary, with the lengths and the bridges asked; the
  same data, the same network; **a block with a family of parallel joints
  in compression has the modulus of Jaeger, Cook and Zimmerman (2007), Eq.
  (12.86)**, 1/E = 1/E_r + 1/(S kn) (in plane strain, with E_r and nu);
* **the operations**, each one undo step, and their answers;
* **the results**: the values kept in the ``.h5`` are the engine's, and
  ``joint_values`` gives sigma_n compression positive (``conventions``, the
  one place); the report has its section of joints.
"""
from __future__ import annotations

import math
import tempfile
from dataclasses import replace
from pathlib import Path

import _format
import _models
from ogr_fem2d import api
from ogr_fem2d.api.workspace import Held
from ogr_fem2d.engine import analysis
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import fingerprint, networks, ogr_file, regions, stages, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.report import info
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import joints as rj


def _jointed(**values):
    """The two layers with one joint across the lower one, from the left
    side to the right one, and its property."""
    m = _models.layers()
    m = ed.add_joint_property(m, None, criterion="mohr_coulomb", cohesion=10.0, phi=30.0,
                              **values)
    return ed.add_joint(m, "j1", [(0.0, -7.0), (20.0, -6.0)], True, True)


def _rules(m):
    return {(p.rule, p.where) for p in md.problems(m)}


class TestTheModel:
    def test_a_good_model_and_its_cuts(self):
        m = _jointed()
        assert md.problems(m) == []
        b = m.boundary("jnt1")
        assert b.kind == md.JOINT and b.vertices == ((0.0, -7.0), (20.0, -6.0))
        ext = m.boundary("ext")
        assert (0.0, -7.0) in ext.vertices and (20.0, -6.0) in ext.vertices
        # across the contact: a vertex in both
        m2 = ed.add_joint(_jointed(), "j1", [(5.0, -8.0), (6.0, -1.0)])
        p = (5.0 + (6.0 - 5.0) * 4.0 / 7.0, -4.0)
        assert any(math.dist(v, p) < 1e-9 for v in m2.boundary("contact").vertices)
        assert any(math.dist(v, p) < 1e-9 for v in m2.boundary("jnt2").vertices)
        # beyond the external: trimmed there
        m3 = ed.add_joint(_models.layers() if False else _jointed(), "j1",
                          [(10.0, -2.0), (25.0, -2.0)])
        assert m3.boundary("jnt2").vertices[-1] == (20.0, -2.0)

    def test_the_regions_do_not_see_the_joints(self):
        jointed = _jointed()
        bare = replace(jointed, joints=(), boundaries=tuple(b for b in jointed.boundaries
                                                            if b.kind != md.JOINT))
        a, m = regions.build(bare), regions.build(jointed)
        assert a.regions == m.regions and a.segments == m.segments
        assert len(m.joints) == 1 and len(m.joints[0]) == 2

    def test_each_rule_is_caught(self):
        m = _jointed()
        cases = [
            (replace(m, joints=(replace(m.joints[0], boundary="contact"),)), ("joint", "joint 0")),
            (replace(m, joints=m.joints * 2), ("joint", "joint 1")),
            (replace(m, joints=()), ("joint", "boundary 'jnt1'")),
            (replace(m, joint_properties=(replace(m.joint_properties[0], phi=95.0),)),
             ("joint_property", "joint property 'j1'")),
            (replace(m, joints=(replace(m.joints[0], property="x"),)), ("joint", "joint 0")),
            (replace(m, analysis=md.AXISYMMETRIC), ("joint", "model")),
        ]
        two = _models.with_stages(m, 2)
        cases += [
            (replace(two, joints=(replace(two.joints[0], installed=(True, False)),)),
             ("joint", "joint 0")),
            (replace(two, joints=(replace(two.joints[0], installed=(False, True),
                                          slips=(True, True)),)), ("joint", "joint 0")),
        ]
        for model, (rule, where) in cases:
            assert any(r == rule and where in w for r, w in _rules(model)), (rule, where,
                                                                            _rules(model))
        net = ed.add_joint_network(_jointed(), "ext", 30.0, 3.0, "j1", origin=(10.0, -5.0))
        x = net.joint_networks[0]
        for bad in (replace(x, region="contact"), replace(x, spacing=0.0),
                    replace(x, shift=1.0)):
            assert any(r == "joint_network" for r, _w in _rules(replace(net, joint_networks=(bad,))))

    def test_the_stages_follow_the_stage_edits(self):
        m = _models.with_stages(_jointed(), 3)
        m = ed.set_joint(m, 0, installed=(False, True, True), slips=(False, False, True))
        m = stages.insert_stage(m, 1, "x")
        assert m.joints[0].installed == (False, False, True, True)
        m = stages.delete_stage(m, "x")
        assert m.joints[0].slips == (False, False, True)
        # a property in use cannot go; deleting the joint takes its boundary
        try:
            ed.delete_joint_property(m, "j1")
        except md.ModelError:
            pass
        else:
            raise AssertionError("a joint property in use was deleted")
        gone = ed.delete_joint(m, 0)
        assert gone.joints == () and gone.boundary("jnt1") is None


class TestTheFile:
    def test_version_10_keeps_it_and_9_is_read(self):
        m = translate.mesh(ed.add_joint_network(_jointed(residual=True, residual_phi=25.0),
                                                "ext", 60.0, 4.0, "j1",
                                                length=3.0, bridge=1.0))
        d = ogr_file.to_dict(m)
        assert d["format_version"] == 18                    # 18 since spec 022, part F
        back = ogr_file.from_dict(d)
        assert back == m and back.mesh.joints == m.mesh.joints and back.mesh.copies == m.mesh.copies
        old = _format.as_version_9(ogr_file.to_dict(translate.mesh(_models.layers())))
        read = ogr_file.from_dict(old)
        assert read.joints == () and read.mesh.joints == () and read.mesh.copies == {}
        assert ogr_file.to_dict(read)["format_version"] == 18

    def test_the_fingerprint(self):
        # the fingerprints of before the joints (v0.0.54)
        assert fingerprint.model_fingerprint(_models.layers()) == \
            "d4a4f24e1a76039428e815951cc252578ccb6ec603d636adc55d3babdc854d00"
        assert fingerprint.model_fingerprint(translate.mesh(_models.layers())) == \
            "911a06cbcc3d32eb5467aee866ff8c2d39e7259c92e7fbba77d0f57a08046c40"
        m = _jointed()
        base = fingerprint.model_fingerprint(m)
        renamed = ed.rename_boundary(replace(m, joint_properties=(
            replace(m.joint_properties[0], name="x", color="#000000"),)), "jnt1", "Falla")
        assert fingerprint.model_fingerprint(renamed) == base
        for changed in (ed.set_joint(m, 0, open_start=False),
                        ed.set_joint_property(m, "j1", phi=31.0),
                        ed.set_joint(m, 0, slips=(False,))):
            assert fingerprint.model_fingerprint(changed) != base


def _engine(m):
    return translate.to_engine(translate.mesh(m))


class TestTheTranslation:
    def test_the_joint_elements_and_their_stages(self):
        m = _models.with_stages(_jointed(), 3)
        m = ed.set_joint(m, 0, installed=(False, True, True), slips=(False, False, True))
        mm = translate.mesh(m)
        e = translate.to_engine(mm)
        assert len(e.joints) == len(mm.mesh.joints) > 0
        assert [s.joints_active for s in e.stages] == [
            (False,) * len(e.joints), (True,) * len(e.joints), (True,) * len(e.joints)]
        assert {j.slip_from for j in e.joints} == {2}
        law = e.joint_laws[0]
        assert law.cohesion == 10.0 and abs(law.phi - math.radians(30.0)) < 1e-15
        for jo, je in zip(e.joints, mm.mesh.joints):
            assert (jo.minus, jo.plus, jo.elements) == (je.minus, je.plus, je.elements)

    def test_a_condition_at_a_split_vertex_holds_every_copy(self):
        m = translate.mesh(_jointed())
        e = translate.to_engine(m)
        held = {r.node for r in e.stages[0].restraints if r.x}
        split = [n for n, (x, y) in enumerate(m.mesh.nodes) if (x, y) == (0.0, -7.0)]
        assert len(split) == 2 and set(split) <= held
        # at a vertex: the left side free, a restraint in y at the split vertex
        conds = tuple(c for c in m.conditions if c.name != "Izquierda") + (
            md.Condition(md.FREE, md.Span("ext", (0.0, 0.0), (0.0, -10.0)), active=(True,)),
            md.Condition(md.Y, vertex=(0.0, -7.0), active=(True,)))
        e = translate.to_engine(replace(m, conditions=conds))
        held = {r.node for r in e.stages[0].restraints if r.y and not r.x}
        assert set(split) <= held

    def test_what_decides_and_rule_7(self):
        m = _jointed()
        said = [str(w) for w, _v, _y in translate.deciding_values(m)]
        for text in ("joints: integration", "joints: open in tension",
                     "joints: the state they enter with", "kn and ks", "ends (first, last)"):
            assert any(text in w for w in said), text
        m = replace(m, field=md.ConstantField(100.0, 100.0, 100.0, 0.0))
        m = replace(m, loads=(md.DistributedLoad(md.Span("ext", (20.0, 0.0), (0.0, 0.0)),
                                                 50.0, 50.0, factors=(1.0,)),))
        base = analysis.run(_engine(m))[-1].displacement
        closed = analysis.run(_engine(ed.set_joint(m, 0, open_start=False,
                                                   open_end=False)))[-1].displacement
        assert len(closed) != len(base) or closed != base
        two = _models.with_stages(m, 2)
        a = analysis.run(_engine(two))[-1].displacement
        later = analysis.run(_engine(ed.set_joint(two, 0, installed=(False, True),
                                                  slips=(False, True))))[-1].displacement
        assert a != later


class TestTheNetworks:
    def test_the_joints_are_on_their_lines(self):
        m = _models.layers()
        m = ed.add_joint_property(m)
        x = md.JointNetwork("n", "ext", 30.0, 2.5, "j1", (10.0, -5.0), 3.0, 1.5, 0.25)
        segs = networks.segments(m, x)
        assert segs and segs == networks.segments(m, x)
        d = (math.cos(math.radians(30.0)), math.sin(math.radians(30.0)))
        n = (-d[1], d[0])
        offsets = set()
        for p, q in segs:
            along = (q[0] - p[0]) * d[0] + (q[1] - p[1]) * d[1]
            assert along > 0.0 and abs((q[0] - p[0]) * n[0] + (q[1] - p[1]) * n[1]) < 1e-9
            assert along <= 3.0 + 1e-9
            for v in (p, q):
                assert -1e-9 <= v[0] <= 20.0 + 1e-9 and -10.0 - 1e-9 <= v[1] <= 1e-9
            c = (p[0] - 10.0) * n[0] + (p[1] + 5.0) * n[1]
            offsets.add(round(c / 2.5, 9))
        assert all(abs(o - round(o)) < 1e-9 for o in offsets)
        whole = [s for s in segs if abs(math.dist(*s) - 3.0) < 1e-9]
        assert len(whole) > 3
        # the whole ones start at k x shift x (length + bridge) along line k
        period = 3.0 + 1.5
        for p, _q in whole:
            k = round(((p[0] - 10.0) * n[0] + (p[1] + 5.0) * n[1]) / 2.5)
            along = (p[0] - 10.0) * d[0] + (p[1] + 5.0) * d[1]
            phase = (along - k * 0.25 * period) % period
            assert min(phase, period - phase) < 1e-9, (k, along)

    def test_a_family_of_joints_softens_the_block_as_jcz_12_86(self):
        # a 4 x 4 block, horizontal joints every 1 m (four layers), pressed on
        # top, its sides free: the vertical strain of the whole is sigma (1 -
        # nu^2) / E_r + sigma / (S kn) (JCZ 2007, Eq. 12.86, in plane strain)
        E, nu, kn, S, p = 1.0e6, 0.25, 2.0e6, 1.0, 100.0
        m = md.Model(
            boundaries=(md.Boundary("ext", md.EXTERNAL, ((0.0, 0.0), (4.0, 0.0), (4.0, 4.0),
                                                         (0.0, 4.0)), True),),
            materials=(md.Material("r", "Roca", E, nu, 0.0, md.NO_LOADING),),
            assignments=(md.Assignment((2.0, 2.0), "r", (False,)),),
            conditions=(md.Condition(md.FREE, md.Span("ext", (4.0, 0.0), (4.0, 4.0)),
                                     active=(True,)),
                        md.Condition(md.FREE, md.Span("ext", (0.0, 4.0), (0.0, 0.0)),
                                     active=(True,)),
                        md.Condition(md.FREE, md.Span("ext", (4.0, 4.0), (0.0, 4.0)),
                                     active=(True,)),
                        md.Condition(md.Y, md.Span("ext", (0.0, 0.0), (4.0, 0.0)),
                                     active=(True,)),
                        md.Condition(md.XY, vertex=(0.0, 0.0), active=(True,))),
            loads=(md.DistributedLoad(md.Span("ext", (4.0, 4.0), (0.0, 4.0)), p, p,
                                      factors=(1.0,)),),
            mesh_settings=g.MeshSettings(kind="uniform", size=0.5, nodes_per_element=6))
        m = ed.add_joint_property(m, None, kn=kn, ks=kn)
        m = ed.add_joint_network(m, "ext", 0.0, S, "j1", origin=(0.0, 0.5), open_ends=True)
        assert len(m.joints) == 4
        out = analysis.run(_engine(m))[-1]
        mm = translate.mesh(m)
        top = [n for n, (x, y) in enumerate(mm.mesh.nodes) if y == 4.0]
        settle = -sum(out.displacement[2 * n + 1] for n in top) / len(top)
        want = 4.0 * (p * (1.0 - nu * nu) / E + p / (S * kn))
        assert abs(settle - want) < 1e-9 * want, (settle, want)


class TestTheOperations:
    def test_each_one_step(self):
        ws = api.workspace()
        m = _models.with_stages(_models.layers(), 2)
        pid = ws.add(Held(m)).id

        def c(op, **kw):
            return api.call(ws, op, project_id=pid, **kw)
        assert c("joint_property_set", name="Falla", criterion="barton_bandis",
                 values={"jrc": 12.0, "jcs": 50000.0, "residual": True})["property"] == "j1"
        assert c("joint_add", property="j1", vertices=[[0.0, -7.0], [20.0, -6.0]],
                 open_start=True, open_end=True, install="2")["joint"] == 0
        held = ws.get(pid).project.model
        assert held.joints[0].installed == (False, True)
        assert held.joint_properties[0].jrc == 12.0 and held.joint_properties[0].residual
        c("joint_edit", joint=0, install="1", slip="2", open_end=False)
        j = ws.get(pid).project.model.joints[0]
        assert j.installed == (True, True) and j.slips == (False, True) and not j.open_end
        net = c("joint_network_add", property="j1", region="ext", angle=45.0, spacing=4.0,
                origin=[10.0, -5.0], length=3.0, bridge=1.0)
        assert net["network"] == "net1" and net["joints"]
        c("joint_network_edit", network="net1", values={"spacing": 5.0})
        c("joint_ungroup", network="net1")
        assert ws.get(pid).project.model.joint_networks == ()
        for _k in range(len(ws.get(pid).project.model.joints)):
            c("joint_delete", joint=0)
        c("joint_property_delete", property="j1")
        held = ws.get(pid).project.model
        assert held.joints == () and held.joint_properties == ()
        assert all(b.kind != md.JOINT for b in held.boundaries)


class TestTheResults:
    def test_kept_and_read_compression_positive(self):
        m = _jointed()
        m = replace(m, loads=(md.DistributedLoad(md.Span("ext", (20.0, 0.0), (0.0, 0.0)),
                                                 50.0, 50.0, factors=(1.0,)),))
        m = translate.mesh(m)
        out = analysis.run(translate.to_engine(m))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "jointed.ogrfem2d"
            ogr_file.write(m, path)
            calc.calculate(m, path)
            opened = calc.open_results(path, m)
            r = opened.read_anyway()
            kept = r.outcome(0)
            assert kept.joint_values == out[0].joint_values
            found = rj.tables(r, 0)
            assert len(found) == 1 and found[0].joint == 0
            pts = found[0].points
            assert all(b.s > a.s for a, b in zip(pts, pts[1:]))
            assert abs(pts[-1].s - math.dist((0.0, -7.0), (20.0, -6.0))) < 1e-9
            first = out[0].joint_values[0][0]
            assert pts[0].sigma_n == -first[0] > 0.0                 # compression positive
            text = info.to_text(info.report(m, opened))
            assert "Joints" in text and "joint 0" in text and "max sigma_n" in text
            ws = api.workspace(workdir=d)
            try:
                pid = api.call(ws, "project_open", path="jointed.ogrfem2d")["project_id"]
                got = api.call(ws, "joint_values", project_id=pid, joint=0)
                assert len(got["joints"]) == 1
                assert got["joints"][0]["points"][0]["sigma_n"] == pts[0].sigma_n
            finally:
                ws.shutdown()
