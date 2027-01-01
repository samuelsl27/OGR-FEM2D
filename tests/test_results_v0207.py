# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.207 (spec 040, part F; D32-D38) — what the results give besides.

* **the stress on a line** (D32): sigma_n and tau against JCZ (2.26) and
  (2.27), and their identities: sigma_n(a) + sigma_n(a + 90) = sxx + syy and
  tau(a + 90) = -tau(a); at a vertex of the polyline, a row of each stretch;
  along a radius of a hole in a biaxial field, Kirsch's sigma_theta and
  tau_r_theta (JCZ 8.114, 8.115), within 1 % of p0, the tolerance of the
  queries of case 005;
* **the volume loss** (D33): with an imposed displacement field the integrals
  are their closed values; the area lost less the settlement is the integral
  of the divergence of u over the ground (the divergence theorem), to
  rounding; and, in a ground nearly incompressible (nu = 0.495), V_s and the
  area lost within 3 % (written before measuring: the volume change left is
  (1 - 2 nu) = 1 % of the scale of the strains, times three for the Poisson
  ratio's other factors);
* **the repeats** of the brittle drop (D34) go to the file and come back;
* **the history** (D35) of the head of case 045 (Ferris) at x = 50 ft, equal
  to «at» in every stage and within the 1 % of the case, with its times;
* **the water inside a joint** (D37): with still water, gamma_w (h_w - y) at
  each point, in a joint and in an XFEM joint; nothing without water;
* **the XFEM joint drawn open** (D38): the parts of each cut element fill it,
  and on the deformed shape the two faces of the joint are apart f times its
  normal jump d_n, at the ends of every stretch.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
import sys
import tempfile
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np

import _cases_018 as c18
import _cases_model as cm
import _flow
import _models
import _results
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import model as md
from ogr_fem2d.model import translate
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import drawing, queries, volume
from ogr_fem2d.results import joints as rj
from ogr_fem2d.results import quantities as qt

_CHECKS = (Path(__file__).resolve().parents[1] / "spec" / "completed" / "003-malla"
           / "comprobaciones")
GW = 9.81


def _kirsch():
    """The closed solution of spec 003, read from its own file (there are
    others of the same name)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("_kirsch_003", _CHECKS / "soluciones_cerradas.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


class TestTheStressOnALine:
    def test_against_the_formulas_and_their_identities(self):
        s = np.array([100.0, 40.0, 55.0, 25.0])
        for deg in range(-170, 181, 10):
            a = math.radians(deg)
            # JCZ (2.26), (2.27), of the plane whose normal is at theta from x
            th = a + 0.5 * math.pi
            sn = 70.0 + 30.0 * math.cos(2 * th) + 25.0 * math.sin(2 * th)
            tau = -30.0 * math.sin(2 * th) + 25.0 * math.cos(2 * th)
            # its tau is along (-sin th, cos th) = -(cos a, sin a): the line backwards
            assert abs(qt.on_line("line_sigma_n", s, a) - sn) < 1e-12 * 100
            assert abs(qt.on_line("line_tau", s, a) + tau) < 1e-12 * 100
            b = a + 0.5 * math.pi
            assert abs(qt.on_line("line_sigma_n", s, a) + qt.on_line("line_sigma_n", s, b)
                       - 140.0) < 1e-11
            assert abs(qt.on_line("line_tau", s, a) + qt.on_line("line_tau", s, b)) < 1e-11

    def test_a_vertex_has_a_row_of_each_stretch(self):
        with tempfile.TemporaryDirectory() as d:
            r = _results.calculated(_results.loaded_layers(), Path(d))
            v = queries.View(r, 0)
            q = queries.line(v, "line_sigma_n", [(5.0, -2.0), (10.0, -2.0), (10.0, -8.0)], 12)
            at = [row for row in q.rows if (row.x, row.y) == (10.0, -2.0)]
            yy, = [got[0] for got in v.at("sigma_yy", 10.0, -2.0)]
            xx, = [got[0] for got in v.at("sigma_xx", 10.0, -2.0)]
            assert [round(row.value, 9) for row in at] == [round(yy, 9), round(xx, 9)]
            # only along a line: the quantity needs its direction
            assert "line_sigma_n" not in {x.id for x in qt.CATALOGUE}

    def test_along_a_radius_of_a_hole(self):
        kirsch = _kirsch().kirsch_stress
        m = cm.model_005()
        p1, p2 = 30.0 * cm.KPA, 15.0 * cm.KPA
        m = translate.mesh(replace(m, field=replace(m.field, sigma_1=p1, sigma_3=p2, angle=0.0)))
        with tempfile.TemporaryDirectory() as d:
            v = queries.View(_results.calculated(m, Path(d)), 0)
            for deg in (0.0, 30.0, 75.0):
                a = math.radians(deg)
                ray = [(1.02 * math.cos(a), 1.02 * math.sin(a)),
                       (4.0 * math.cos(a), 4.0 * math.sin(a))]
                for name, k in (("line_sigma_n", 1), ("line_tau", 2)):
                    for row in queries.line(v, name, ray, 31).rows:
                        want = kirsch(math.hypot(row.x, row.y), a, p1, p2, 1.0)[k]
                        assert row.value is not None
                        assert abs(row.value - want) <= 0.01 * p1, (deg, name, row, want)


def _free_ground(nu: float, h: float = 1.0):
    """A hole of radius 1 at 6 m under a horizontal free surface, the ground
    26 x 16 m with rollers on its base and sides: everything that moves
    along a normal is the surface and the hole. Gravitational field, K = 1."""
    B = md.Boundary
    return translate.mesh(md.Model(
        boundaries=(B("ext", md.EXTERNAL, ((-13.0, -16.0), (13.0, -16.0), (13.0, 0.0),
                                           (-13.0, 0.0)), True),
                    B("hole", md.EXCAVATION, ((1.0, -6.0), (0.0, -5.0), (-1.0, -6.0), (0.0, -7.0)),
                      True, tuple(md.SegmentAttr(k, (0.0, -6.0)) for k in range(4)))),
        materials=(md.Material("soil", "Arcilla", 1.0e4, nu, 18.0, md.FIELD_AND_BODY),),
        assignments=(md.Assignment((8.0, -8.0), "soil", (False,)),
                     md.Assignment((0.0, -6.0), "soil", (True,))),
        field=md.GravityField(0.0, (_models.Stratum(-17.0, 18.0, 1.0, 1.0),)),
        conditions=(md.Condition(md.FREE, md.Span("ext", (13.0, 0.0), (-13.0, 0.0)),
                                 active=(True,)),
                    md.Condition(md.X, md.Span("ext", (13.0, -16.0), (13.0, 0.0)), active=(True,)),
                    md.Condition(md.X, md.Span("ext", (-13.0, 0.0), (-13.0, -16.0)),
                                 active=(True,)),
                    md.Condition(md.Y, md.Span("ext", (-13.0, -16.0), (13.0, -16.0)),
                                 active=(True,))),
        mesh_settings=_models.g.MeshSettings(max_size=h, boundary_nodes=80, nodes_per_element=6)))


class _Imposed:
    """A view whose displacement is a given field at the nodes."""

    def __init__(self, m, field):
        ctx = translate.context(m)
        self.mesh = SimpleNamespace(nodes=np.asarray(ctx.mesh.nodes, dtype=float),
                                    elements=np.asarray(ctx.mesh.elements))
        engine = translate.to_engine(m)
        self.active = np.asarray(engine.stages[0].active, dtype=bool)
        self.u = np.array([field(x, y) for x, y in self.mesh.nodes])
        self.info = {"id": "1"}

    def displacement(self):
        return self.u


def _divergence(view) -> float:
    """int div u over the active elements, with the rule of Gauss of the
    triangle of six nodes (exact: u quadratic, the sides curved or not, the
    Jacobian cancels in div u dA = (dN_x . u) |J|, a polynomial)."""
    shape = solver.SHAPES[view.mesh.elements.shape[1]]
    rule = [((2 / 3, 1 / 6, 1 / 6), 1 / 3), ((1 / 6, 2 / 3, 1 / 6), 1 / 3),
            ((1 / 6, 1 / 6, 2 / 3), 1 / 3)]
    u = np.nan_to_num(view.displacement())
    total = 0.0
    h = 1e-6
    for e in np.flatnonzero(view.active):
        el = view.mesh.elements[e]
        x, d = np.asarray(view.mesh.nodes)[el], u[el]
        for (a, b, c), w in rule:
            # the derivatives by xi and eta of quadratics, by central differences: exact
            dxi = (np.asarray(shape.shape_functions(a - h, b + h, c))
                   - np.asarray(shape.shape_functions(a + h, b - h, c))) / (2 * h)
            det = (np.asarray(shape.shape_functions(a - h, b, c + h))
                   - np.asarray(shape.shape_functions(a + h, b, c - h))) / (2 * h)
            xs, xt, us, ut = dxi @ x, det @ x, dxi @ d, det @ d
            # div u |J| = u_x,xi y,eta - u_x,eta y,xi + x,xi u_y,eta - x,eta u_y,xi
            total += 0.5 * w * (us[0] * xt[1] - ut[0] * xs[1] + xs[0] * ut[1] - xt[0] * us[1])
    return total


class TestTheVolumeLoss:
    def test_the_integrals_of_a_field_given(self):
        m = _free_ground(0.3)
        hole_area = None
        for field, lost, vs in (
                # the hole shrinks by 1 mm per m in y: a (area) = -int u_y over its walls
                (lambda x, y: (0.0, -0.001 * (y + 6.0)), lambda a: 0.001 * a,
                 26.0 * 0.001 * 6.0),
                (lambda x, y: (-0.002 * x, 0.0), lambda a: 0.002 * a, 0.0),
                # a parabola of the surface: int 0.01 (1 - (x/13)^2) dx = 0.01 x 4/3 x 13
                (lambda x, y: (0.0, -0.01 * (1 - (x / 13.0) ** 2)), lambda a: 0.0,
                 0.01 * 4.0 / 3.0 * 13.0)):
            v = volume.volume_loss(_Imposed(m, field), m, "hole")
            hole_area = v.area if hole_area is None else hole_area
            assert abs(v.settlement - vs) < 1e-12, v
            # the area lost is of the hole as meshed (parabolic sides), A_0 of its arcs
            assert abs(v.lost - lost(math.pi)) < 1e-5 * max(1e-3, lost(math.pi)) + 1e-9, v
        assert abs(hole_area - math.pi) < 1e-12

    def test_of_a_calculation_the_divergence_theorem(self):
        for nu in (0.3, 0.495):
            m = _free_ground(nu)
            with tempfile.TemporaryDirectory() as d:
                view = queries.View(_results.calculated(m, Path(d)), 0)
                v = volume.volume_loss(view, m, "hole")
                assert v.lost > 0.0 and v.settlement > 0.0, v
                assert abs(v.lost - v.settlement - _divergence(view)) < 1e-9 * v.lost, v
                assert v.ratio == v.settlement / v.area
                assert v.trough >= v.settlement
                if nu == 0.495:
                    assert abs(v.settlement / v.lost - 1.0) < 0.03, v

    def test_what_it_refuses(self):
        m = _free_ground(0.3)
        view = _Imposed(m, lambda x, y: (0.0, 0.0))
        for name in ("ext", "nope"):
            try:
                volume.volume_loss(view, m, name)
            except ValueError:
                continue
            raise AssertionError(name)
        view.active[:] = True                                       # still full
        try:
            volume.volume_loss(view, m, "hole")
        except ValueError as err:
            assert "not excavated" in str(err)
        else:
            raise AssertionError("a full hole has lost no volume")


class TestTheRepeats:
    def test_kept_in_the_file(self):
        import _results as rs
        with tempfile.TemporaryDirectory() as d:
            m = rs.loaded_layers()
            path = Path(d) / "modelo.ogrfem2d"
            from ogr_fem2d.model import ogr_file
            from ogr_fem2d.results import store
            ogr_file.write(m, path)
            kept = store.Writer._write_stage

            def seven(self, g, stage_id, name, outcome, strain):
                outcome.repeats = 7
                return kept(self, g, stage_id, name, outcome, strain)
            store.Writer._write_stage = seven
            try:
                calc.calculate(m, path)
            finally:
                store.Writer._write_stage = kept
            r = calc.open_results(path, m).results
            assert r.brittle_repeats(0) == 7 and r.solution(0)["brittle_repeats"] == 7
            assert r.outcome(0).repeats == 7

    def test_a_ductile_law_has_none(self):
        with tempfile.TemporaryDirectory() as d:
            r = _results.calculated(_results.loaded_layers(), Path(d))
            assert r.brittle_repeats(0) == 0


class TestTheHistory:
    def test_the_head_of_the_aquifer(self):
        x, y = 50.0 * c18.FT, -0.5 * c18.acuifero.THICKNESS
        m = c18.aquifer_045(1, 2.0 * c18.FT, 20, 3, window=(10.0 * c18.FT, 0.5 * c18.FT))
        with tempfile.TemporaryDirectory() as d:
            r = _results.calculated(m, Path(d))
            h = queries.history(r, "total_head", x, y)
            assert len(h.stages) == len(m.stages)
            from ogr_fem2d.results import flow as rflow
            for k, (st, th) in enumerate(zip(h.stages[1:], c18.acuifero.TIMES_H), start=1):
                row, = st.rows
                assert row.value == rflow.FlowView(r, k).at("total_head", x, y)
                assert abs(row.value - c18.acuifero.head(x, th * c18.HOUR, 1)) \
                    < 0.01 * c18.acuifero.DH, (th, row.value)
                assert abs(st.time - th * c18.HOUR) < 1e-6 * st.time
            out = queries.history(r, "total_head", 1e4, 0.0).stages[1].rows[0]
            assert out.value is None and out.reason

    def test_without_flow_it_is_said(self):
        with tempfile.TemporaryDirectory() as d:
            r = _results.calculated(_results.loaded_layers(), Path(d))
            for q, why in (("total_head", "no_flow"), ("temperature", "no_heat")):
                row, = queries.history(r, q, 5.0, -2.0).stages[0].rows
                assert row.value is None and row.reason == why


def _watered(xfem: bool, water: bool = True) -> md.Model:
    m = _flow.rectangle(npe=6)
    if water:
        m = ed.set_water_surface(m, "w1", md.WATER_TABLE, [(-1.0, 4.0), (11.0, 4.0)])
        m = ed.set_hydraulic(m, m.materials[0].id, "w1", pore_pressure=md.WATER_TABLE)
    else:
        m = ed.set_hydraulic(m, m.materials[0].id, None, pore_pressure=md.PORE_NONE)
    m = ed.add_joint_property(m, "jp", kn=1e5, ks=1e5)
    line = [(-1.0, 0.7), (11.0, 3.3)] if xfem else [(0.0, 1.0), (10.0, 3.0)]
    m = ed.add_joint(m, "jp", line, True, True, **({"xfem": True} if xfem else {}))
    return translate.mesh(m)


class TestTheWaterInsideAJoint:
    def test_still_water(self):
        for xfem in (False, True):
            with tempfile.TemporaryDirectory() as d:
                r = _results.calculated(_watered(xfem), Path(d))
                points = [p for t in rj.tables(r, 0) for p in t.points]
                assert len(points) > 10
                for p in points:
                    assert abs(p.pressure - GW * (4.0 - p.y)) < 1e-6 * GW, (xfem, p)

    def test_without_water(self):
        with tempfile.TemporaryDirectory() as d:
            r = _results.calculated(_watered(False, water=False), Path(d))
            assert all(not p.pressure for t in rj.tables(r, 0) for p in t.points)


class TestAnXfemJointOpen:
    def test_the_parts_and_the_jump(self):
        m = _watered(True)
        with tempfile.TemporaryDirectory() as d:
            r = _results.calculated(m, Path(d))
            view = queries.View(r, 0)
            cuts = translate.context(m).xfem.engine.cut_elements
            segments = translate.context(m).xfem.engine.segments
            assert cuts
            # the parts of each cut element fill it
            nodes = np.asarray(view.mesh.nodes)
            areas: dict = {}
            for e, _own, big in drawing.cut_parts(view, cuts):
                xy = big @ nodes[view.mesh.elements[e][:3]]
                a, b = xy[:, 1] - xy[:, 0], xy[:, 2] - xy[:, 0]
                areas[e] = areas.get(e, 0.0) + 0.5 * np.abs(a[:, 0] * b[:, 1]
                                                            - a[:, 1] * b[:, 0]).sum()
            for e, got in areas.items():
                p = nodes[view.mesh.elements[e][:3]]
                a, b = p[1] - p[0], p[2] - p[0]
                assert abs(got - 0.5 * abs(a[0] * b[1] - a[1] * b[0])) < 1e-9, e
            # the faces of the joint, f times its jump apart
            f = 50.0
            shape = solver.SHAPES[6]
            moved = drawing.deformed_nodes(view, f)
            values = r.outcome(0).joint_values
            largest = 0.0
            for s, sg in enumerate(segments):
                dx, dy = sg.end[0] - sg.start[0], sg.end[1] - sg.start[1]
                n = np.array([-dy, dx]) / math.hypot(dx, dy)
                for k, v in enumerate(values[s]):
                    face = [np.asarray(shape.shape_functions(*loc[k])) @ moved[list(own)]
                            for own, loc in ((sg.minus, sg.minus_local), (sg.plus, sg.plus_local))]
                    gap = float((face[1] - face[0]) @ n)
                    largest = max(largest, abs(gap))
                    assert abs(gap - f * v[2]) < 1e-9 * f, (s, k, gap, v)
            assert largest > 0.0
            # and the field is drawn on those same parts, each vertex on its side
            drawn = drawing.field(view, "u_y", 1, False, f, cuts)
            plain = drawing.field(view, "u_y", 1, False, f)
            assert set(drawn.element) == set(plain.element)
            assert np.isclose(np.nanmax(drawn.values), np.nanmax(plain.values), rtol=0.05)


if __name__ == "__main__":
    from _runner import main
    main(__file__)
