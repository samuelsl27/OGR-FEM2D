# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.140 (spec 031, part B: T5 to T7) — the XFEM joints through the model.

Invariants protected:

* **the model** (D16, D17): a joint or a network marked XFEM is not the
  mesher's (no joint elements, no split nodes) and cuts the elements; one
  that meets a joint the mesh follows is refused, and so are XFEM joints
  with quadrilaterals;
* **the translation** (D9, D11, D25): the copies, the cut elements, the
  stretches and their stages reach the engine; the conditions of a side
  hold the copies whose piece borders it;
* **rule 7**: the choice moves the discretization and, when the solution is
  not in the space of the elements, the number (the same column with the
  joint conforming and XFEM, under an uneven pressure); under a uniform one
  both give the exact solution;
* **the file** (D18): version 28 keeps ``xfem``; a file of 27 reads false;
* **the results** (D13): the stretches are joints of the ``.h5``, along
  their joint, with their represented length; the recovery takes the points
  of the cut elements.
"""
from __future__ import annotations

import math
from dataclasses import replace

from ogr_fem2d.engine import analysis
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import model as md
from ogr_fem2d.model import ogr_file, translate

W, H = 5.0, 10.0


def _column(xfem: bool = True, npe: int = 6, dip: float = 40.0, h: float = 1.0,
            end: float = 100.0):
    """A column 5 x 10 m, rollers at the base and its corner held, a
    pressure on top (100 on the right, ``end`` on the left), a joint through
    its centre at ``dip`` degrees."""
    ext = "ext"
    top = md.Span(ext, (W, H), (0.0, H))
    conds = (md.Condition(md.FREE, md.Span(ext, (W, 0.0), (W, H)), active=(True,)),
             md.Condition(md.FREE, md.Span(ext, (0.0, H), (0.0, 0.0)), active=(True,)),
             md.Condition(md.FREE, top, active=(True,)),
             md.Condition(md.Y, md.Span(ext, (0.0, 0.0), (W, 0.0)), active=(True,)),
             md.Condition(md.XY, vertex=(0.0, 0.0), active=(True,)))
    m = md.Model(
        boundaries=(md.Boundary(ext, md.EXTERNAL, ((0.0, 0.0), (W, 0.0), (W, H), (0.0, H)),
                                True),),
        materials=(md.Material("r", "Roca", 1e6, 0.25, 0.0, md.NO_LOADING),),
        assignments=(md.Assignment((0.5 * W, 0.25 * H), "r", (False,)),),
        conditions=conds, loads=(md.DistributedLoad(top, 100.0, end, factors=(1.0,)),),
        mesh_settings=g.MeshSettings(kind="uniform", size=h, nodes_per_element=npe))
    m = ed.add_joint_property(m, None, criterion="elastic", kn=1e6, ks=1e5)
    t = math.tan(math.radians(dip))
    m = ed.add_joint(m, "j1", [(0.0, 0.5 * H - 0.5 * W * t), (W, 0.5 * H + 0.5 * W * t)],
                     True, True, xfem=xfem)
    return m


def _settlement(m) -> float:
    """The largest settlement of the model (negative, down)."""
    return min(analysis.run(translate.to_engine(translate.mesh(m)))[-1].displacement[1::2])


class TestTheModel:
    def test_an_xfem_joint_is_not_the_meshers(self):
        m = translate.mesh(_column(True))
        assert not m.mesh.joints and not m.mesh.copies
        ctx = translate.context(m)
        assert ctx.xfem is not None and ctx.xfem.engine.cut_elements
        e = translate.to_engine(m)
        assert e.cut_elements and e.xfem_segments and e.n_xfem_joints == 1
        assert len(e.nodes) > len(m.mesh.nodes)
        c = translate.mesh(_column(False))
        assert c.mesh.joints and c.mesh.copies

    def test_an_xfem_joint_meeting_a_conforming_one_is_refused(self):
        m = _column(True)
        try:
            ed.add_joint(m, "j1", [(1.0, 0.5), (1.0, 9.5)])
        except md.ModelError as err:
            assert any("D16" in p.message for p in err.problems)
        else:
            raise AssertionError("an XFEM joint crossing a conforming one was taken")

    def test_xfem_with_quadrilaterals_is_refused(self):
        m = _column(True)
        bad = replace(m, mesh_settings=replace(m.mesh_settings, kind="mapped",
                                               nodes_per_element=8))
        assert any(p.rule == "joint" and "triangles" in p.message for p in md.problems(bad))

    def test_a_network_carries_its_choice_to_its_joints(self):
        m = _column(False)
        m = ed.delete_joint(m, 0)
        m = ed.add_joint_network(m, "ext", 30.0, 2.0, "j1", xfem=True)
        assert m.joint_networks[0].xfem and all(j.xfem for j in m.joints)
        m = ed.set_joint_network(m, m.joint_networks[0].id, spacing=3.0)
        assert all(j.xfem for j in m.joints) and len(m.joints) >= 2


class TestTheTranslation:
    def test_the_base_holds_the_copies_that_border_it_only(self):
        m = translate.mesh(_column(True, npe=3))
        ctx = translate.context(m)
        e = translate.to_engine(m)
        held = {r.node for r in e.stages[0].restraints if r.y}
        base = {n for n, (x, y) in enumerate(e.nodes) if abs(y) < 1e-9}
        # every node on the base is held, and no copy of a piece off it
        en = ctx.xfem.enrichment
        assert base <= held
        assert not any(en.origin[n] != n and abs(e.nodes[n][1]) > 1e-9 for n in held)

    def test_the_stages_install_the_xfem_joint(self):
        from ogr_fem2d.model import stages as st
        m = _column(True)
        m = st.insert_stage(m, 0, "0", "Antes")
        m = ed.set_joint(m, 0, **dict(zip(("installed", "slips"),
                                          ed.joint_stages(m, m.stages[1].id))))
        e = translate.to_engine(translate.mesh(m))
        assert e.stages[0].xfem_active == (False,) and e.stages[1].xfem_active == (True,)

    def test_under_a_uniform_pressure_both_give_the_exact_settlement(self):
        # sigma_1 = p everywhere: the rock shortens p H (1 - nu^2) / E, and the
        # upper block goes down sigma_n cos(a) / kn + tau sin(a) / ks on the
        # joint. Both spaces hold it, so here the choice moves nothing
        p, a = 100.0, math.radians(40.0)
        exact = -(p * H * (1.0 - 0.25 ** 2) / 1e6 + p * math.cos(a) ** 2 * math.cos(a) / 1e6
                  + p * math.sin(a) * math.cos(a) * math.sin(a) / 1e5)
        for xfem in (True, False):
            top = _settlement(_column(xfem))
            assert abs(top - exact) < 1e-9 * abs(exact), (xfem, top, exact)

    def test_rule_7_the_choice_moves_the_number(self):
        # an uneven pressure bends the column and neither space holds the
        # solution: each has its own error of the mesh (measured: 7.9e-5 of
        # the settlement between them with h = 1, 5e-7 with h = 0.25)
        top_a, top_b = (_settlement(_column(xfem, end=0.0)) for xfem in (True, False))
        assert 1e-6 < abs(top_a - top_b) / abs(top_b) < 1e-3, (top_a, top_b)


class TestTheFile:
    def test_version_28_keeps_the_choice(self):
        m = _column(True)
        m = ed.add_joint_network(m, "ext", 75.0, 3.0, "j1", xfem=True)
        back = ogr_file.from_dict(ogr_file.to_dict(m))
        assert [j.xfem for j in back.joints] == [j.xfem for j in m.joints]
        assert back.joint_networks[0].xfem
        assert ogr_file.to_dict(m)["format_version"] == 37

    def test_a_file_of_27_reads_false(self):
        d = ogr_file.to_dict(_column(True))
        d["format_version"] = 27
        d.pop("annotations")                                # spec 037, version 29
        d.pop("time_unit"), d.pop("permeability_unit")              # and 30
        import _format
        _format.without_31(d)                                       # and 31 (spec 033)
        for j in d["joints"]:
            del j["xfem"]
        back = ogr_file.from_dict(d)
        assert not any(j.xfem for j in back.joints)


class TestTheResults:
    def test_the_stretches_are_joints_of_the_results(self):
        import tempfile
        from pathlib import Path
        from ogr_fem2d.results import calculate, joints as rj
        m = translate.mesh(_column(True))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "col.ogrfem2d"
            calculate.calculate(m, path)
            r = calculate.open_results(path, m).results
            tables = rj.tables(r, 0)
            assert len(tables) == 1 and tables[0].joint == 0
            pts = tables[0].points
            # along the joint, its whole represented length
            length = math.hypot(W, W * math.tan(math.radians(40.0)))
            assert abs(pts[-1].s - pts[0].s - length) < 1e-6 * length
            # compression on the joint under the pressure on top
            assert all(p.sigma_n > 0.0 for p in pts)


class TestTheReport:
    def test_it_says_what_is_represented_and_tau(self):
        from ogr_fem2d.report import info
        m = translate.mesh(_column(True))
        text = info.to_text(info.report(m))
        assert "XFEM" in text and "tau" in text, text[:200]
