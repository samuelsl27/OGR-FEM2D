# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
An E that is almost nothing somewhere (spec 039, D14; 020-15): the least E
a calculation uses goes with its result, and an E that changes more than ten
times within one element is said before calculating and does not stop it.

* **the numbers are those of the law written by hand** (E0 + a z, z below the
  datum or below the top of the layer in the vertical of the point) at the
  engine's integration points and at the corners of the elements, with T3,
  T6, Q4 and Q8, with a cut-off, a negative rate and a layer with a step;
* **only what is calculated counts**: an element excavated in every stage, or
  with the material in no stage, does not;
* **the validation and the start say the same**, the validation stays ready
  and the calculation is done; its results file and the report carry the row;
* nothing without a mesh of the model, nor for an E that is not positive,
  which is an error said apart.

The threshold, 0.1, is measured (``comprobaciones/umbral_e0.txt`` of the
spec), and one test keeps the runs it comes from on its two sides.

Mutations: the corners by the integration points; the layer's top read at
the corner itself; the excavated elements counted; the threshold halved; the
warning left out of the start. Each one makes a test fail.

Author: Samuel Sáez López
"""
from __future__ import annotations

import os
import re
import tempfile
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import _cases_020 as c20
import _models

from ogr_fem2d import api
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import model as md
from ogr_fem2d.model import ogr_file, translate, variations
from ogr_fem2d.results import calculate as calc

ROOT = Path(__file__).resolve().parents[1]
RATE = 299.0


def _gibson(e0: float, npe: int = 6, h: float = 0.25, **variation) -> md.Model:
    m = c20.gibson_052(0.25, 1.0)
    mat = m.materials[0]
    mat = replace(mat, E=e0, variations=(replace(mat.variations[0], **variation),))
    if npe != 6:
        m = translate.mesh(replace(m, mesh=None, mesh_settings=g.MeshSettings(
            kind=g.MAPPED, nodes_per_element=npe, size=h)))
    return replace(m, materials=(mat,))


def _corners(m: md.Model, elements=None):
    """The corners of every element, as the mesh has them."""
    for e, q in enumerate(m.mesh.elements):
        if elements is None or e in elements:
            yield [m.mesh.nodes[i] for i in q[:3 if len(q) in (3, 6) else 4]]


def _ratio(m: md.Model, young, elements=None) -> float:
    return min(min(e) / max(e) for e in ([young(x, y) for x, y in q]
                                         for q in _corners(m, elements)))


def _near(a: float, b: float, tol: float = 1e-9) -> bool:
    return abs(a - b) <= tol * max(abs(a), abs(b))


class TestTheProfile:
    def test_by_hand_with_every_element(self):
        for npe in (3, 4, 6, 8):
            for e0 in (1e-4, 29.9):
                m = _gibson(e0, npe)
                (p,) = variations.modulus_profiles(m)
                assert p.material == "soil"
                assert _near(p.ratio, _ratio(m, lambda _x, y: e0 - RATE * y)), (npe, e0)
                # the least at an integration point is the one the engine is given
                used = translate.to_engine(m).materials[0].point_values[0][1]
                assert p.least == min(used) and _near(p.least, e0 - RATE * p.at[1])
                assert p.low == e0 and p.corner[1] == 0.0
                assert p.steep == (e0 < 1.0), (npe, e0, p.ratio)

    def test_the_points_of_the_engine_where_they_are_others(self):
        """In axisymmetry the rule has more points, and an element an XFEM
        joint cuts has those of its parts: the least E is the engine's."""
        from test_xfem_model_v0140 import _column
        variation = (md.Variation("E", md.DATUM, 10.0, 400.0),)
        cut = translate.mesh(_column(True))
        for m in (cut, replace(_gibson(29.9), analysis=md.AXISYMMETRIC)):
            if m is cut:
                m = replace(m, materials=(replace(m.materials[0], E=50.0, variations=variation),))
            else:
                m = translate.mesh(replace(m, mesh=None))
            engine = translate.to_engine(m)
            assert bool(engine.cut_elements) == bool(m.joints)
            (p,) = variations.modulus_profiles(m)
            assert p.least == min(v for v in engine.materials[0].point_values[0][1])

    def test_a_cut_off_and_a_negative_rate(self):
        # E grows up to 100 and stays: a maximum with a positive rate
        m = _gibson(5.0, cutoff=100.0)
        (p,) = variations.modulus_profiles(m)
        assert _near(p.ratio, _ratio(m, lambda _x, y: min(5.0 - RATE * y, 100.0)))
        # E falls with depth down to 20, a minimum: the least is at the bottom
        m = _gibson(1000.0, rate=-RATE, cutoff=20.0)
        (p,) = variations.modulus_profiles(m)
        assert _near(p.ratio, _ratio(m, lambda _x, y: max(1000.0 + RATE * y, 20.0)))
        assert p.least == 20.0 and p.at[1] < -3.0

    def test_the_top_of_a_layer_with_a_step(self):
        """A bench: the ground 5 m higher for x > 10. At x = 10 a corner is of
        the side its element is on."""
        ext = md.Boundary("ext", md.EXTERNAL, ((0.0, -10.0), (20.0, -10.0), (20.0, 5.0),
                                               (10.0, 5.0), (10.0, 0.0), (0.0, 0.0)), True)
        soil = md.Material("soil", "Suelo", 40.0, 0.3, variations=(
            md.Variation("E", md.LAYER_TOP, None, 100.0),))
        m = translate.mesh(md.Model(
            boundaries=(ext,), materials=(soil,),
            assignments=(md.Assignment((5.0, -5.0), "soil", (False,)),),
            mesh_settings=g.MeshSettings(boundary_nodes=60)))
        (p,) = variations.modulus_profiles(m)
        worst = 1.0
        at_the_step = 0
        for q in _corners(m):
            middle = sum(x for x, _y in q) / len(q)
            young = []
            for x, y in q:
                on = abs(x - 10.0) < 1e-9
                at_the_step += on
                top = 5.0 if (middle if on else x) > 10.0 else 0.0
                young.append(40.0 + 100.0 * (top - y))
            worst = min(worst, min(young) / max(young))
        assert at_the_step > 5
        assert _near(p.ratio, worst, 1e-4), (p, worst)

    def test_only_what_is_calculated(self):
        soft = (md.Variation("E", md.DATUM, 0.0, 5000.0),)
        m = _models.meshed(_models.layers())
        m = replace(m, materials=(replace(m.materials[0], E=0.01, variations=soft),
                                  m.materials[1]))
        assert [p.material for p in variations.modulus_profiles(m)] == ["top"]
        top, bottom = m.assignments
        gone = replace(m, assignments=(replace(top, excavated=(True,)), bottom))
        assert variations.modulus_profiles(gone) == ()
        # excavated only in the second stage: it was calculated in the first
        two = _models.with_stages(m, 2)
        top, bottom = two.assignments
        two = replace(two, assignments=(replace(top, excavated=(False, True)), bottom))
        assert [p.steep for p in variations.modulus_profiles(two)] == [True]
        # there from the second stage on, where the region is excavated: never
        never = replace(two, assignments=(replace(
            top, material="bottom", materials=("bottom", "top"), excavated=(False, True)), bottom))
        assert variations.modulus_profiles(never) == ()

    def test_an_e_that_is_not_positive_only_at_a_corner(self):
        """No integration point sees it, so it is no error: it is said."""
        m = _gibson(10.0, 3, datum=-0.04)
        assert calc.start_problems(m) == []
        (p,) = variations.modulus_profiles(m)
        assert p.low < 0.0 < p.least and p.ratio < 0.0 and p.steep

    def test_nothing_to_say(self):
        assert variations.modulus_profiles(_models.meshed(_models.strip())) == ()
        m = _gibson(1e-4)
        assert variations.modulus_profiles(replace(m, mesh=None)) == ()
        stale = replace(m, mesh_settings=replace(m.mesh_settings, max_size=0.7))
        assert variations.modulus_profiles(stale) == () and calc.start_warnings(stale) == []
        # an E that is not positive is an error, said by the start (020, D13)
        bad = _gibson(10.0, datum=-1.0)
        assert variations.modulus_profiles(bad) == ()
        assert calc.start_problems(bad) and calc.start_warnings(bad) == []


class TestTheThreshold:
    def test_the_runs_it_comes_from(self):
        """The runs of the spec: with the ratio at 0.1 or more, never 5 % of
        error added to that of the same mesh with E0 = 100 kPa; every run
        with more is below, and there are some."""
        text = next((ROOT / "spec").glob("*/039-*/comprobaciones/umbral_e0.txt")).read_text(
            encoding="utf-8")
        runs = {}
        for line in text.splitlines():
            found = re.match(r"(\w+ n\d h=\S+ nu=\S+) E0=(\S+)\s.* c=(\S+) .*error=\s*(\S+)%", line)
            if found:
                runs.setdefault(found[1], {})[float(found[2])] = (float(found[3]), float(found[4]))
        added = [(c, abs(error - of[100.0][1])) for of in runs.values()
                 for e0, (c, error) in of.items() if e0 != 100.0]
        assert len(added) > 140
        assert max(a for c, a in added if c >= variations.STEEP) < 5.0
        assert max(c for c, a in added if a > 5.0) < variations.STEEP
        assert sum(a > 5.0 for _c, a in added) > 10


class _Saved:
    def __init__(self, m):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "modelo.ogrfem2d"
        ogr_file.write(m, self.path)
        self.ws = api.workspace()
        self.pid = api.call(self.ws, "project_open", path=str(self.path))["project_id"]

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.ws.shutdown()
        self.dir.cleanup()


class TestItIsSaid:
    def test_the_validation_and_the_start(self):
        with _Saved(_gibson(1e-4)) as s:
            valid = api.call(s.ws, "project_validate", project_id=s.pid)
            assert valid["ready"] and valid["problems"] == []
            (w,) = valid["warnings"]
            assert w["rule"] == "young_steep" and re.fullmatch(
                r"material 'soil', point \(\S+, 0\)", w["where"]), w
            assert "from 0.0001 to" in w["message"]
            run = api.call(s.ws, "analysis_run", project_id=s.pid, wait=120)
            assert run["warnings"] == valid["warnings"]
            # it does not stop it, and the results say it (rule 12)
            assert run["state"] == "done" and run["summary"]["status"] == "complete"
            kept = calc.open_results(s.path).read_anyway().deciding
            (row,) = [r for r in kept if "the least E" in str(r[0])]
            assert row[1][0] == 1e-4 and str(row[2]).startswith("WARNING")

    def test_nothing_with_an_e_of_its_own(self):
        with _Saved(_gibson(29.9 * 4)) as s:
            assert api.call(s.ws, "project_validate", project_id=s.pid)["warnings"] == []
        rows = [(str(w), v, str(y)) for w, v, y in translate.deciding_values(_gibson(119.6))]
        (row,) = [r for r in rows if "the least E" in r[0]]
        assert row[1][0] == 119.6 and not row[2].startswith("WARNING")

    def test_the_report(self):
        from ogr_fem2d.report import info
        _mesh, deciding = info.decided(_gibson(1e-4))
        assert any("the least E" in str(k) and "WARNING" in str(v) for k, v in deciding.rows)


class TestTheWindow:
    def test_every_warning_has_its_sentence_in_spanish(self):
        from ogr_fem2d.gui import i18n, problems
        table = i18n.spanish()
        for rule in md.WARNINGS:
            assert problems.RULE_TEXT[rule] in table, rule

    def test_the_log_says_it_when_it_starts(self):
        from PySide6.QtWidgets import QApplication
        from _settings import recent_kept
        from ogr_fem2d.gui.main_window import MainWindow
        from ogr_ui import i18n as ui_i18n
        _app = QApplication.instance() or QApplication([])
        for lang, starts in (("en", r"Warning: material 'soil', at \(\S+, 0\): Its E changes"),
                             ("es", r"Aviso: el material 'soil', en \(\S+, 0\): Su E cambia")):
            with recent_kept(), tempfile.TemporaryDirectory() as d:
                path = Path(d) / "modelo.ogrfem2d"
                ogr_file.write(_gibson(1e-4), path)
                ui_i18n.set_language(lang)
                try:
                    w = MainWindow()
                    w.open_path(str(path))
                    assert w.compute() is None
                    w.compute_window.wait()
                    lines = w.compute_window.log_text().splitlines()
                    assert re.match(starts, lines[1]), lines[:3]
                    w.confirm_discard = lambda: True
                    w.close()
                finally:
                    ui_i18n.set_language("en")
