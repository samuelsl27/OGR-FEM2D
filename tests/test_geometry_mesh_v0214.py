# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.214 (spec 042, part B) — the geometry and the mesh.

Invariants protected:

* **a point on the chord of an arc is of the arc's side** (D10): inside the
  cap it bounds, whichever way the chord runs and the arc bulges, and out of
  the region on the other side; the first assignment of case 007, at
  (10.5, 10.5), on the chord of its outer arc, assigns its region;
* **the growth of forced divisions** (D11): their lengths add up to the
  segment and each is r times the one before, on a line and on an arc (in
  angle); said from the other end it is 1/r; the nodes move with r; in a
  mapped mesh of a rectangle the inner nodes keep the abscissae of the
  sides; a try of the mesher with twice the divisions keeps the nodes there
  were; what would do nothing, or turn a piece of an arc too much, refused;
* **the external boundary around what is drawn** (D12) is the rectangle of
  the drawing, its arcs included, plus the margins given; refused with an
  external or without a drawing;
* **a void narrower than the sagitta of its arc** (D13): the point that
  marks it is in no cap (without the caps it would be);
* **a material renamed in the table of an assignment** keeps the
  fingerprint of the model, and another material changes it (D13).
"""
from __future__ import annotations

import json
import math
import os
from dataclasses import replace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

import _cases_model  # noqa: E402
import _format  # noqa: E402
import _models  # noqa: E402
from ogr_fem2d.gui.dialogs.boundary_edit import DivisionsDialog, ExternalAroundDialog  # noqa: E402
from ogr_fem2d.mesh import discretize, mesher, pslg  # noqa: E402
from ogr_fem2d.mesh import geometry as g  # noqa: E402
from ogr_fem2d.model import edit as ed  # noqa: E402
from ogr_fem2d.model import fingerprint, ogr_file, regions, translate  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402

APP = QApplication.instance() or QApplication([])
SQUARE = ((0.0, 0.0), (4.0, 0.0), (4.0, 4.0), (0.0, 4.0))


def _cap(a, b, c):
    """The ring of an arc and its chord, with its arc."""
    pts = (a, b)
    return pts, {(0, 1): g._ArcGeo(a, b, c)}


class TestTheChord:
    def test_the_cap_holds_its_chord(self):
        # every direction of the chord and both sides of the arc: the winding
        # of the region between the chord's far side and the arc
        for (dx, dy) in ((1.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, -1.0), (-2.0, 1.0)):
            a, b = (0.0, 0.0), (4.0 * dx, 4.0 * dy)
            mid = (2.0 * dx, 2.0 * dy)
            for s in (1.0, -1.0):
                centre = (mid[0] - 1.5 * s * -dy, mid[1] - 1.5 * s * dx)
                geo = g._ArcGeo(a, b, centre)
                out = (mid[0] + 9.0 * s * -dy, mid[1] + 9.0 * s * dx)      # beyond the arc
                back = (mid[0] - 9.0 * s * -dy, mid[1] - 9.0 * s * dx)
                near = (mid[0] + 1e-6 * s * -dy, mid[1] + 1e-6 * s * dx)   # a hair inside the cap
                for apex, inside in ((back, True), (out, False)):
                    pts = (a, b, apex)
                    ring = (0, 1, 2) if g._orient(a, b, apex) > 0 else (0, 2, 1)
                    w = g._winding(mid, ring, pts, {(0, 1): geo})
                    assert w == (1 if inside else 0), (dx, dy, s, inside, w)
                    assert w == g._winding(near, ring, pts, {(0, 1): geo})
                # without the arc nothing changes: the half-open rule
                assert g._winding(back, (0, 1, 2), (a, b, back), {}) in (-1, 0, 1)

    def test_case_007_as_it_was_first_assigned(self):
        m = _cases_model.model_007(0.5)
        first = replace(m, assignments=(replace(m.assignments[0], point=(10.5, 10.5)),
                                        m.assignments[1]))
        assert m.boundary("ext").attr(2).arc == (0.0, 0.0)
        md.validate(first)
        assert regions.build(first).regions == regions.build(m).regions
        assert regions.region_of(first, (10.5, 10.5)) == 0
        assert translate.source_of(first) == translate.source_of(m)


def _lengths(pts):
    return [math.dist(p, q) for p, q in zip(pts, pts[1:])]


def _square(n=None, growth=1.0, segment=0, kind=g.GRADED, **settings):
    m = ed.add_boundary(md.Model(), md.EXTERNAL, SQUARE)
    if n is not None:
        m = ed.set_divisions(m, "ext1", segment, n, growth)
    return replace(m, materials=(md.Material("a", E=1.0, nu=0.2),),
                   assignments=(md.Assignment((2.0, 2.0), "a", (False,)),),
                   mesh_settings=g.MeshSettings(kind=kind, **settings))


class TestTheGrowth:
    def test_on_a_line_and_on_an_arc(self):
        for n, r in ((5, 1.3), (8, 0.7), (2, 3.0)):
            a, b = (1.0, 2.0), (7.0, -1.0)
            pts = [a, *discretize._line_points(a, b, n, r), b]
            d = _lengths(pts)
            assert abs(sum(d) - math.dist(a, b)) < 1e-12
            assert all(abs(q / p - r) < 1e-12 for p, q in zip(d, d[1:]))
            first = math.dist(a, b) * (r - 1.0) / (r ** n - 1.0)
            assert abs(d[0] - first) < 1e-12
            c, p, q = (0.0, 0.0), (2.0, 0.0), (0.0, 2.0)
            arc = [p, *discretize._arc_points(p, q, c, n, r), q]
            t = [math.atan2(y, x) for x, y in arc]
            turns = [v - u for u, v in zip(t, t[1:])]
            assert all(abs(math.hypot(*z) - 2.0) < 1e-12 for z in arc)
            assert abs(sum(turns) - 0.5 * math.pi) < 1e-12
            assert all(abs(v / u - r) < 1e-10 for u, v in zip(turns, turns[1:]))
        assert discretize._line_points((0.0, 0.0), (1.0, 0.0), 7, 1.0) \
            == discretize._line_points((0.0, 0.0), (1.0, 0.0), 7)

    def test_from_the_model_to_the_mesh(self):
        m = _square(6, 1.5, kind=g.UNIFORM, size=3.0)
        on = sorted(x for x, y in translate.mesh(m).mesh.nodes if y == 0.0)[::2]     # the corners
        d = [q - p for p, q in zip(on, on[1:])]
        assert len(d) == 6 and all(abs(q / p - 1.5) < 1e-9 for p, q in zip(d, d[1:])), d
        # the nodes move with it (rule 7), and the mesh is another
        same = _square(6, 1.0, kind=g.UNIFORM, size=3.0)
        assert translate.source_of(m) != translate.source_of(same)
        assert translate.mesh(same).mesh.nodes != translate.mesh(m).mesh.nodes

    def test_said_from_the_other_end(self):
        mi = translate.to_mesh_input(_square(6, 1.5, kind=g.UNIFORM, size=1.0))
        spec, = mi.segments
        other = replace(mi, segments=(replace(spec, a=spec.b, b=spec.a, growth=1.0 / 1.5),))
        p, q = (discretize.discretize(x).points for x in (mi, other))
        assert max(math.dist(u, v) for u, v in zip(p, q)) < 1e-12
        # the same side in two boundaries: 1/r the other way is the same, r is not
        m = _square(6, 1.5, kind=g.UNIFORM, size=1.0)
        both = ed.add_boundary(m, md.MATERIAL, ((4.0, 0.0), (0.0, 0.0)))
        md.validate(ed.set_divisions(both, "mat1", 0, 6, 1.0 / 1.5))
        bad = ed.set_divisions(both, "mat1", 0, 6, 1.5)
        assert any(p.rule == "segment_conflict" for p in md.problems(bad))

    def test_a_mapped_rectangle_keeps_the_abscissae(self):
        m = _square(5, 1.4, kind=g.MAPPED, nodes_per_element=4, size=1.0)
        m = ed.set_divisions(m, "ext1", 2, 5, 1.0 / 1.4)                 # the top, drawn back
        nodes = translate.mesh(m).mesh.nodes
        want = [4.0 * f for f in g.growth_fractions(5, 1.4)]
        for x, _y in nodes:
            assert min(abs(x - w) for w in want) < 1e-12
        assert len({round(y, 9) for _x, y in nodes}) == 5

    def test_twice_the_divisions_keep_the_nodes(self):
        mi = translate.to_mesh_input(_square(6, 1.5, kind=g.UNIFORM, size=1.0))
        k = next(i for i, s in enumerate(g.segments(mi)) if s.growth != 1.0)
        few = discretize.discretize(mi)
        more = discretize.discretize(mi, {k: 24})
        a = [few.points[n] for n in few.segments[k].nodes]
        b = [more.points[n] for n in more.segments[k].nodes]
        assert max(math.dist(p, q) for p, q in zip(a, b[::4])) < 1e-12

    def test_refused(self):
        for n, r in ((None, 1.5), (1, 1.5), (4, 0.0), (4, math.inf)):
            try:
                _square(n, r) if n is not None else ed.set_divisions(_square(), "ext1", 0, None, r)
            except md.ModelError as err:
                assert any(p.rule == "segment_attr" for p in err.problems)
            else:
                raise AssertionError((n, r))
        # 90 degrees in 12 pieces that grow: the longest turns more than 10
        m = _cases_model.model_007(0.5)
        for r, ok in ((1.02, True), (1.5, False)):
            mi = translate.to_mesh_input(ed.set_divisions(m, "ext", 2, 12, r))
            found = [p for p in g.problems(mi) if p.rule == "divisions"]
            assert (not found) == ok, (r, found)

    def test_the_file_and_the_fingerprint(self):
        m = _square(6, 1.5)
        assert ogr_file.loads(ogr_file.dumps(m)) == m
        plain = _square(6)
        d = _format.without_37(json.loads(ogr_file.dumps(plain)))
        d["format_version"] = 36
        assert ogr_file.loads(json.dumps(d)) == plain
        assert fingerprint.model_fingerprint(m) != fingerprint.model_fingerprint(plain)

    def test_the_dialog(self):
        d = DivisionsDialog()
        for n, r, ok in (("8", "1.2", True), ("0", "1", True), ("2.5", "1", False),
                         ("1", "1.2", False), ("8", "0", False)):
            d.edits["divisions"].setText(n)
            d.edits["growth"].setText(r)
            d.values = {}
            d._accept()
            assert bool(d.values) == ok, (n, r, d.error.text())


class TestTheExternalAround:
    def test_it_holds_the_drawing(self):
        # half a circle of radius 2 over a line: its top is the arc's, no vertex's
        m = ed.add_boundary(md.Model(), md.EXCAVATION, ((2.0, 0.0), (0.0, 2.0), (-2.0, 0.0)),
                            segments=(md.SegmentAttr(0, (0.0, 0.0)), md.SegmentAttr(1, (0.0, 0.0))))
        m = ed.add_boundary(m, md.MATERIAL, ((3.0, -1.0), (5.0, 1.0)))
        out = ed.add_external_around(m, 1.0, 2.0, 3.0, 4.0)
        b = out.boundary("ext1")
        assert b.kind == md.EXTERNAL and b.closed
        assert b.vertices == ((-3.0, -4.0), (7.0, -4.0), (7.0, 6.0), (-3.0, 6.0))
        # an arc that goes past its vertices
        k = math.sqrt(2.0)
        arc = ed.add_boundary(md.Model(), md.MATERIAL, ((k, k), (-k, k)),
                              segments=(md.SegmentAttr(0, (0.0, 0.0)),))
        top = ed.add_external_around(arc, 0.0, 0.0, 1.0, 1.0).boundary("ext1").vertices[2]
        assert abs(top[1] - 3.0) < 1e-12

    def test_refused(self):
        m = ed.add_boundary(md.Model(), md.MATERIAL, ((0.0, 0.0), (1.0, 1.0)))
        for bad in (lambda: ed.add_external_around(md.Model(), 1.0, 1.0, 1.0, 1.0),
                    lambda: ed.add_external_around(m, -1.0, 1.0, 1.0, 1.0),
                    lambda: ed.add_external_around(_square(), 1.0, 1.0, 1.0, 1.0)):
            try:
                bad()
            except md.ModelError as err:
                assert err.problems[0].rule == "external"
            else:
                raise AssertionError("accepted")

    def test_the_dialog_has_no_default(self):
        d = ExternalAroundDialog()
        assert [e.text() for e in d.edits.values()] == [""] * 4
        d._accept()
        assert not d.values and d.error.text()
        for e, v in zip(d.edits.values(), ("10", "20", "30", "0")):
            e.setText(v)
        d._accept()
        assert d.values == {"left": 10.0, "right": 20.0, "bottom": 30.0, "top": 0.0}


class TestTheMutations:
    def test_a_void_thinner_than_the_sagitta(self):
        # a band between two arcs about one centre, 0.002 thick: the sagitta
        # of a piece of 10 degrees of the inner one is 1 - cos 5 deg = 0.0038,
        # more than the band, and its arc bulges into it
        inner, outer = 1.0, 1.002
        t0, t1 = math.radians(65.0), math.radians(115.0)
        at = lambda r, t: (r * math.cos(t), r * math.sin(t))               # noqa: E731
        box = ((-3.0, -3.0), (3.0, -3.0), (3.0, 3.0), (-3.0, 3.0))
        pts = box + (at(inner, t0), at(inner, t1), at(outer, t1), at(outer, t0))
        m = g.MeshInput("plane_strain", pts, (g.Region((0, 1, 2, 3), ((4, 5, 6, 7),)),),
                        (g.SegmentSpec(4, 5, arc=g.Arc((0.0, 0.0))),
                         g.SegmentSpec(6, 7, arc=g.Arc((0.0, 0.0)))),
                        g.MeshSettings(boundary_nodes=40))
        g.validate(m)
        disc = discretize.discretize(m)
        (void,) = pslg.build(m, disc).voids
        caps = pslg._caps(m, disc, ((4, 5, 6, 7),))
        assert not any(pslg.in_cap(void, c) for c in caps)
        assert inner < math.hypot(*void) < outer
        ring = pslg._ring_chain(m, disc, (4, 5, 6, 7))
        without = pslg.interior_point([ring], disc.points)
        assert any(pslg.in_cap(without, c) for c in caps), without     # the caps are needed
        assert mesher.mesh(m).elements

    def test_a_material_renamed_in_a_table(self):
        m = _square()
        b, c = md.Material("b", E=2.0, nu=0.2), md.Material("c", E=3.0, nu=0.2)
        m = replace(m, stages=(md.Stage("1"), md.Stage("2")), materials=m.materials + (b, c),
                    assignments=(md.Assignment((2.0, 2.0), "a", (False, False),
                                               materials=("a", "b")),))
        first = fingerprint.model_fingerprint(m)
        renamed = replace(m, materials=(m.materials[0], replace(b, id="z"), c),
                          assignments=(replace(m.assignments[0], materials=("a", "z")),))
        assert fingerprint.model_fingerprint(renamed) == first
        other = replace(m, assignments=(replace(m.assignments[0], materials=("a", "c")),))
        assert fingerprint.model_fingerprint(other) != first
