# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.213 (spec 042, part A) — a model that does not deceive: what it is born
with and what its results say.

Invariants protected:

* **the sides of the external boundary** (D2, ``terrain.sides``): a lateral
  is vertical at the least or greatest x, the base horizontal at the least
  y, and the rest is the surface, in either sense, with a slope, with a
  rounding of the coordinates and with an arc;
* **a new model has the boundary of Griffiths and Lane (1999), p. 391**:
  case 018, whose conditions are written one by one and whose factor is
  validated, without any condition and with the default ``sides_base`` gives
  the engine the SAME restraints; with ``xy``, others (rule 7);
* **the factor of a fixed surface says so** (D3): with ``xy`` the factor of
  a slope is much greater, and the results carry the stretches held;
  with ``sides_base`` they carry none;
* **what is not imposed is not freed, and it is said** (D4);
* **a joint across the model carries the load of a shear test** (D5): with
  its ends as they are born, sigma_n at its points is the load applied
  (equilibrium); with the ends closed, the load goes past it by the corners;
  a closed end on the external boundary is said with the result;
* **a whole model free to move is not "a piece"** (D6): the reason names no
  region; a loose piece still does;
* **mass without weight** (D8): with a dynamic stage the dialog lets the
  unit weight in; it changes the mass and not the settlement;
* **the field with the real surface in axisymmetry** (REP-30): with a
  horizontal surface it is the field of strata, point by point; and, as
  that one, it needs K = Kz.
"""
from __future__ import annotations

import math
import os
import tempfile
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

import _cases_model  # noqa: E402
import _models  # noqa: E402
from ogr_fem2d import api  # noqa: E402
from ogr_fem2d.engine.initial_stress import Stratum  # noqa: E402
from ogr_fem2d.mesh import geometry as g  # noqa: E402
from ogr_fem2d.model import edit as ed  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import ogr_file, terrain, translate  # noqa: E402
from ogr_fem2d.results import calculate as rc  # noqa: E402
from ogr_fem2d.results import store  # noqa: E402

APP = QApplication.instance() or QApplication([])
L, S, B = terrain.LATERAL, terrain.SURFACE, terrain.BASE
SLOPE = ((0.0, 0.0), (30.0, 0.0), (30.0, 5.0), (20.0, 5.0), (10.0, 10.0), (0.0, 10.0))


class TestTheSides:
    def test_a_slope_either_way(self):
        assert terrain.sides(SLOPE) == [B, L, S, S, S, L]
        back = tuple(reversed(SLOPE))
        # the side k of the reversed polygon goes from back[k] to back[k + 1]
        assert terrain.sides(back) == [S, S, S, L, B, L]

    def test_a_rounding_and_a_real_step(self):
        v = list(SLOPE)
        v[1] = (30.0 + 1e-12, 1e-13)
        assert terrain.sides(v) == [B, L, S, S, S, L]
        v[1] = (30.0, 0.1)                                  # a base that is not horizontal
        assert terrain.sides(v)[0] == S

    def test_an_arc_is_surface(self):
        b = md.Boundary("e", md.EXTERNAL, SLOPE, True, (md.SegmentAttr(1, (25.0, 2.5)),))
        assert terrain.external_sides(b) == [B, S, S, S, S, L]

    def test_no_side_at_all(self):
        n = 7
        v = [(math.cos(2 * math.pi * k / n + 0.1), math.sin(2 * math.pi * k / n + 0.1))
             for k in range(n)]
        assert terrain.sides(v) == [S] * n


def _case_018():
    m = ogr_file.read(_cases_model.path("018-talud-arcilla-griffiths-lane-ssr"))
    return translate.mesh(replace(m, mesh=None, mesh_settings=replace(m.mesh_settings, size=4.0)))


class TestTheNewDefault:
    def test_it_is_the_boundary_of_case_018(self):
        case = _case_018()
        bare = replace(case, conditions=())
        held = lambda m: translate.to_engine(m).stages[0].restraints
        assert held(replace(bare, default_restraint=md.SIDES_BASE)) == held(case)
        assert held(replace(bare, default_restraint=md.XY)) != held(case)

    def test_new_models_are_born_with_it_and_files_keep_theirs(self):
        ws = api.workspace()
        pid = api.call(ws, "project_new", name="a")["project_id"]
        assert ws.get(pid).project.model.default_restraint == md.SIDES_BASE
        assert md.Model().default_restraint == md.XY
        m = replace(_models.strip(), default_restraint=md.SIDES_BASE)
        assert ogr_file.from_dict(ogr_file.to_dict(m)).default_restraint == md.SIDES_BASE

    def test_the_canvas_draws_each_side(self):
        from ogr_fem2d.gui.canvas import marks
        m = replace(_case_018(), conditions=(), default_restraint=md.SIDES_BASE)
        drawn = [x.kind for x in marks.condition_marks(m) if x.default]
        assert drawn == [md.XY, md.X, md.FREE, md.FREE, md.FREE, md.X]


def _ssr(m):
    with tempfile.TemporaryDirectory() as d:
        done = rc.calculate(m, Path(d) / "m.ogrfem2d")
        return done, store.read(done.path).ssr()


class TestAConstantField:
    def test_there_is_no_surface_of_the_ground(self):
        # a box at depth: a free top would let the field go (Kirsch in the
        # first tutorial, -1.6 MPa instead of 25); fixed all round, as before
        m = replace(_models.tunnel(), default_restraint=md.SIDES_BASE, conditions=())
        deep = replace(m, field=md.ConstantField(10.0, 5.0, 4.0, 90.0))
        b = m.boundary("ext")
        assert terrain.default_kinds(deep, b) == [md.XY] * b.n_segments
        assert terrain.default_word(deep) == "sides_base_uniform"
        for other in (replace(deep, field=md.ConstantField()),               # nothing presses
                      replace(deep, materials=tuple(replace(x, initial_loading=md.BODY_FORCE)
                                                    for x in m.materials))):
            assert md.FREE in terrain.default_kinds(other, b)
            assert terrain.default_word(other) == md.SIDES_BASE


class TestTheFactorOfAFixedSurface:
    def test_it_is_said_and_it_moves_the_factor(self):
        m = replace(_case_018(), conditions=(),
                    solver=replace(_case_018().solver, steps=5, tolerance=1e-4, cpu_percent=25),
                    ssr=md.SsrSettings(active=True, tolerance=0.1, f_max=3.0))
        free, s_free = _ssr(replace(m, default_restraint=md.SIDES_BASE))
        fixed, s_fixed = _ssr(replace(m, default_restraint=md.XY))
        assert s_free.fixed_surface == () and "fixed_surface" not in free.ssr_warnings
        assert "fixed_surface" in fixed.ssr_warnings
        assert [x[2] for x in s_fixed.fixed_surface] == ["xy"] * 3
        assert s_fixed.fixed_surface[1][:2] == ((40.0, 10.0), (20.0, 20.0))
        assert 1.2 < free.ssr_factor < 1.9                  # a coarse mesh of 1.47
        assert fixed.ssr_factor > 1.5 * free.ssr_factor


class TestWhatIsNotImposed:
    def test_it_is_said(self):
        m = _models.strip()
        m = replace(m, conditions=(), default_restraint=md.XY)
        down = md.Condition(md.DISPLACEMENT, md.Span("ext", (20.0, 0.0), (0.0, 0.0)), uy=-0.01,
                            factors=(1.0,))
        m = replace(m, conditions=(down,))
        assert terrain.held_by_default(m, down) == "x"
        said = [v for what, v, _w in translate.deciding_values(m) if "not imposed" in str(what)]
        assert len(said) == 1 and "ux" in str(said[0])
        # with the surface free by the default there is nothing held
        assert terrain.held_by_default(replace(m, default_restraint=md.SIDES_BASE), down) == ""
        # nor where the user said it, nor with the two components imposed
        said_free = md.Condition(md.FREE, down.span, active=(True,))
        assert terrain.held_by_default(replace(m, conditions=(down, said_free)), down) == ""
        assert terrain.held_by_default(m, replace(down, ux=0.0)) == ""


P = 3000.0


def _blocks(**ends) -> md.Model:
    """Two blocks, 1 m wide and 1 m high each, with a horizontal joint from
    side to side and ``P`` on top."""
    ext = md.Boundary("ext", md.EXTERNAL, ((0.0, 0.0), (1.0, 0.0), (1.0, 2.0), (0.0, 2.0)), True)
    m = md.Model(boundaries=(ext,), materials=(md.Material("b", "Bloque", 1.0e9, 0.0),),
                 assignments=(md.Assignment((0.5, 0.5), "b", (False,)),),
                 default_restraint=md.SIDES_BASE,
                 joint_properties=(md.JointProperty("j", kn=1.0e7, ks=1.0e6),),
                 loads=(md.DistributedLoad(md.Span("ext", (1.0, 2.0), (0.0, 2.0)), P, P,
                                           factors=(1.0,)),),
                 mesh_settings=g.MeshSettings(kind=g.UNIFORM, size=0.25, nodes_per_element=6))
    m = replace(m, conditions=(md.Condition(md.FREE, md.Span("ext", (1.0, 0.0), (1.0, 2.0)),
                                            active=(True,)),
                               md.Condition(md.FREE, md.Span("ext", (0.0, 2.0), (0.0, 0.0)),
                                            active=(True,))))
    return ed.add_joint(m, "j", [(0.0, 1.0), (1.0, 1.0)], **ends)


class TestTheEndsOfAJoint:
    def test_it_is_born_open_at_the_external_boundary(self):
        m = _blocks()
        assert (m.joints[0].open_start, m.joints[0].open_end) == (True, True)
        inside = ed.add_joint(_blocks(), "j", [(0.0, 0.5), (0.5, 0.5)])
        assert (inside.joints[-1].open_start, inside.joints[-1].open_end) == (True, False)
        # drawn beyond the model: trimmed on it, and open there
        over = ed.add_joint(_blocks(), "j", [(-1.0, 0.5), (0.5, 0.5)])
        assert over.joints[-1].open_start and not over.joints[-1].open_end
        # an XFEM joint: its ends are the geometry's
        x = ed.add_joint(_blocks(), "j", [(0.0, 0.52), (1.0, 0.52)], xfem=True)
        assert not x.joints[-1].open_start

    def test_a_network_too(self):
        m = replace(_blocks(), joints=(), boundaries=_blocks().boundaries[:1],
                    assignments=_blocks().assignments[:1])
        net = ed.add_joint_network(m, "ext", 0.0, 0.5, "j", origin=(0.0, 0.25), length=0.6,
                                   bridge=0.9)
        ends = {(j.open_start, j.open_end) for j in net.joints}
        assert net.joint_networks[0].open_ends is None
        assert ends and ends != {(False, False)} and (True, True) not in ends
        assert ogr_file.from_dict(ogr_file.to_dict(net)) == net

    def test_the_load_goes_through_the_joint(self):
        said = lambda m: [str(w) for what, _v, w in translate.deciding_values(m)
                          if "ends (first, last)" in str(what)][0]
        born, shut = _blocks(), _blocks(open_start=False, open_end=False)
        assert "carries load past" in said(shut) and "carries load past" not in said(born)
        open_, closed = _normal(born), _normal(shut)
        assert max(abs(s - P) for s in open_) < 1e-6 * P
        assert min(closed) < 0.5 * P


def _normal(m) -> list[float]:
    """sigma_n (compression positive) at the points of the joint."""
    from ogr_fem2d.engine import analysis
    from ogr_fem2d.engine.reference import solver
    out = next(analysis.stages(translate.to_engine(translate.mesh(m)), solver.REFERENCE))
    assert out.solved
    return [-v[0] for pairs in out.joint_values for v in pairs]


class TestTheModelFreeToMove:
    def test_the_whole_is_not_a_piece(self):
        m = _models.meshed(replace(_models.strip(), default_restraint=md.FREE, conditions=()))
        with tempfile.TemporaryDirectory() as d:
            done = rc.calculate(m, Path(d) / "m.ogrfem2d")
        assert done.status == store.INCOMPLETE and "leave the model free" in done.reason
        assert "the piece is the region" not in done.reason


class TestMassWithoutWeight:
    def test_the_dialog_and_what_it_moves(self):
        from ogr_fem2d.gui.dialogs.materials import MaterialsDialog
        m = replace(_models.strip(), materials=(md.Material("soil", "Suelo", 2.0e4, 0.2),))
        dyn = replace(m, stages=(replace(m.stages[0], dynamic=True, time=1.0),))
        boxes = [MaterialsDialog(lambda x=x: x, lambda *a, **k: (None, None)
                                 ).unit_weight.box.isEnabled() for x in (m, dyn)]
        assert boxes == [False, True]
        heavy = replace(m, materials=(replace(m.materials[0], unit_weight=20.0),))
        a, b = (translate._materials(replace(dyn, materials=x.materials))[0]
                for x in (m, heavy))
        assert a.unit_weight == b.unit_weight == 0.0          # no weight in the statics
        assert (a.inertia or 0.0) != b.inertia == 20.0        # and the mass of 20 kN/m3


class TestTheRealSurfaceInAxisymmetry:
    def test_a_horizontal_surface_is_the_field_of_strata(self):
        from ogr_fem2d.model import field
        m = replace(_models.layers(), analysis=md.AXISYMMETRIC)
        mats = (replace(m.materials[0], k=0.6, kz=0.6), replace(m.materials[1], k=0.5, kz=0.5))
        m = _models.meshed(replace(m, materials=mats, field=md.GravityField(
            0.0, (Stratum(-4.0, 18.0, 0.6, 0.6), Stratum(-11.0, 24.0, 0.5, 0.5)))))
        real = replace(m, field=md.SurfaceGravityField())
        assert not [p for p in md.problems(real) if p.rule == "field"]
        a, b = (translate.to_engine(x).initial_stresses for x in (m, real))
        assert len(a) == len(b) > 100
        worst = max(abs(p - q) for s, t in zip(a, b) for p, q in zip(s, t))
        assert worst < 1e-9 * max(abs(p) for s in a for p in s)
        # with K != Kz it is not in radial equilibrium: refused, as the strata's
        uneven = replace(real, materials=(replace(mats[0], kz=0.7), mats[1]))
        assert any("K = Kz" in p.message for p in rc.start_problems(uneven))
