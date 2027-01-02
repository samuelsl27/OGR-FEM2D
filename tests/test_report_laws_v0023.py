# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.23 (spec 008, RF-16; D10, D11, D15) — the laws, the points that
yielded and the strength factor in the report of a model and of its results.

RF-16 asks for the yield state of the points and the strength factor in the
queries, in the interpretation and in the report; the report had neither,
nor the parameters of a plastic material (found on closing the spec).

Invariants protected:

* **the law of a plastic material is in the report with its parameters**,
  in the units shown (c and the tension cut-off as pressures, the angles in
  degrees), «none» for a cut-off that is not there; its residual values in
  a row of their own, only when it has them; Hoek-Brown as it was given
  (m_b, s, a or GSI, m_i, D); an elastic material has no such row, and the
  section of an elastic model is what it was;
* **the points that yielded**: by stage, how many of those of the active
  elements, by shear and by tension, and how many are at their residual
  strength, yielding or not; the numbers are those of the results file
  (its ``plastic`` flags and its marks, written apart from the modes) and
  of the operation ``results_yielded``;
* **the least strength factor**: 1 when some point yields in a perfectly
  plastic material (a point that yields is on its surface, where F = 1 by
  definition, D10) and above 1 when none does, and it is the least of the
  quantity ``strength_factor`` at the points; the points with no number are
  counted;
* **no point is beyond its own strength**: at the integration points the
  factor is judged with the mark of the point (D10: «the state of the
  point»), so every stress the engine kept gives F >= 1, and F = 1 where
  the point yields by shear, also in a brittle model; the query of every
  point says the same. With the mark of the element, which is what the
  values at the nodes and at any place of an element are judged by (there
  is no point to ask there), an intact point of an element that has broken
  ones comes out below 1: what the points gave before this version;
* **an elastic model's results say nothing of it**, and results that kept
  no mode (before v0.0.20) neither;
* **of the results, not of the model**: with stale results (the material
  made elastic after calculating) the rows of the results are still there;
* **the text and the HTML say the same, and every line has its Spanish.**

* **a list among what decides the result is written**, number by number:
  the report of a model with residual values or with Hoek-Brown raised a
  TypeError since v0.0.20, and so did the interpretation, which says what
  decides the result beside the field.

Mutations (v0.0.23): the law row dropped; the cohesion not converted to the
units shown; the residual row always; the tension counted as shear; the
residual count that of every yielded point; the least factor the greatest;
the points with no number not counted; the excavated points counted, among
those with no number and in the total; the rows given for an elastic model;
the rows decided by the model and not by the results;
the points judged with the mark of their element; a list not written.
"""
from __future__ import annotations

import html
import os
import re
import tempfile
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from ogr_ui import i18n as ui_i18n  # noqa: E402

import _results  # noqa: E402
from _settings import recent_kept  # noqa: E402
from ogr_fem2d import api  # noqa: E402
from ogr_fem2d.engine.compiled import RUST  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import edit, ogr_file  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.report import info  # noqa: E402
from ogr_fem2d.results import calculate as calc  # noqa: E402
from ogr_fem2d.results import queries  # noqa: E402
from ogr_fem2d.results import quantities as qt  # noqa: E402

APP = QApplication.instance() or QApplication([])

MOHR = dict(law=md.MOHR_COULOMB, cohesion=5000.0, phi=30.0, psi=30.0)
BRITTLE = dict(MOHR, tension=1000.0, residual_cohesion=1000.0, residual_phi=30.0,
               residual_tension=0.0)
STRONG = dict(MOHR, cohesion=50000.0)
BY_GSI = dict(law=md.HOEK_BROWN, sigma_ci=60000.0, gsi=60.0, mi=12.0, disturbance=0.0, mg=0.5,
              residual_gsi=30.0)
GIVEN = dict(law=md.HOEK_BROWN, sigma_ci=60000.0, mb=2.0, s=0.004, a=0.5, mg=1.0,
             residual_mb=1.0, residual_s=0.001, residual_a=0.5)
DRUCKER = dict(law=md.DRUCKER_PRAGER, cohesion=5000.0, phi=30.0, psi=10.0, fit="outer")


def _tunnel(**law) -> md.Model:
    m = _results.excavated_tunnel(1)
    return replace(m, materials=(replace(m.materials[0], **law),))


def _rows(sections, key) -> dict:
    return dict(next(s for s in sections if s.key == key).rows)


@lru_cache(maxsize=None)
def _results_file(law: tuple) -> bytes:
    """The results file of the tunnel with a law, calculated once (with the
    Rust variant) and kept as its bytes: nothing is left on the disk."""
    m = _tunnel(**dict(law))
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "modelo.ogrfem2d"
        ogr_file.write(m, path)
        calc.calculate(m, path, RUST)
        return calc.results_path(path).read_bytes()


class _Calculated:
    """The tunnel with a law, calculated: its results and its report."""

    def __init__(self, change=None, **law):
        self.m = _tunnel(**law)
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "modelo.ogrfem2d"
        ogr_file.write(self.m, self.path)
        calc.results_path(self.path).write_bytes(_results_file(tuple(sorted(law.items()))))
        self.shown = self.m if change is None else change(self.m)
        self.opened = calc.open_results(self.path, self.shown)
        self.sections = info.report(self.shown, self.opened)
        self.rows = _rows(self.sections, "results")

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.dir.cleanup()

    def row(self, what):
        """The row of the results of stage 1 that ends with ``what``."""
        return next(v for k, v in self.rows.items() if k.endswith(": " + what))

    def numbers(self, what):
        return [float(x) for x in re.findall(r"[-+]?\d+\.?\d*(?:e[-+]?\d+)?", self.row(what))]


class TestTheLawOfAMaterial:
    def test_mohr_coulomb_in_the_units_shown(self):
        rows = _rows(info.report(_tunnel(**MOHR)), "materials")
        assert rows["rock: law"] == ("Mohr-Coulomb: c 5000 kPa, phi 30 deg, psi 30 deg, "
                                     "tension cut-off none")
        assert "rock: residual values" not in rows
        mpa = _rows(info.report(edit.set_units(_tunnel(**BRITTLE), "metric_mpa")), "materials")
        assert mpa["rock: law"] == ("Mohr-Coulomb: c 5 MPa, phi 30 deg, psi 30 deg, "
                                    "tension cut-off 1 MPa")
        assert mpa["rock: residual values"] == "c 1 MPa, phi 30 deg, tension cut-off 0 MPa"

    def test_drucker_prager_and_hoek_brown_as_they_were_given(self):
        rows = _rows(info.report(_tunnel(**DRUCKER)), "materials")
        assert rows["rock: law"] == "Drucker-Prager: c 5000 kPa, phi 30 deg, psi 10 deg, match outer"
        rows = _rows(info.report(_tunnel(**GIVEN)), "materials")
        assert rows["rock: law"] == ("Hoek-Brown: sigma_ci 60000 kPa, m_b 2, s 0.004, a 0.5 "
                                     "and m_g 1, tension cut-off none")
        assert rows["rock: residual values"] == "m_b 1, s 0.001 and a 0.5"
        rows = _rows(info.report(_tunnel(**BY_GSI)), "materials")
        assert rows["rock: law"] == ("Hoek-Brown: sigma_ci 60000 kPa, GSI 60, m_i 12, D 0 "
                                     "and m_g 0.5, tension cut-off none")
        assert rows["rock: residual values"] == "a GSI of 30"

    def test_an_elastic_material_has_no_such_row(self):
        elastic = _rows(info.report(_tunnel()), "materials")
        assert not any("law" in label or "residual" in label for label in elastic)
        plastic = _rows(info.report(_tunnel(**MOHR)), "materials")
        assert {k: v for k, v in plastic.items() if k != "rock: law"} == elastic


class TestThePointsThatYielded:
    def test_the_counts_are_those_of_the_results(self):
        with _Calculated(**BRITTLE) as c:
            yielded, total, shear, tension, residual = c.numbers("yielded points")
            r = c.opened.results
            flags = r.field(0, "plastic").astype(bool)
            view = queries.View(r, 0)
            active = view.active[view.mesh.point_element]
            assert yielded == np.count_nonzero(flags) > 0
            assert total == np.count_nonzero(active) < len(flags)      # not the excavated ones
            modes = r.modes(0)
            assert shear == np.count_nonzero(modes & 1) > 0
            assert tension == np.count_nonzero(modes & 2)
            # at their residual strength: the marked points, which the file keeps apart
            marked = np.nan_to_num(r.states(0)[:, 0]) != 0.0
            assert residual == np.count_nonzero(marked) > 0
            # a brittle point that yields is a marked one (D5 bis)
            assert not (flags & ~marked).any() and shear + tension >= yielded
            ws = api.workspace()
            try:
                pid = api.call(ws, "project_open", path=str(c.path))["project_id"]
                got = api.call(ws, "results_yielded", project_id=pid)
            finally:
                ws.shutdown()
            assert got["counts"] == {"shear": shear, "tension": tension, "residual": residual}

    def test_nothing_at_residual_without_residual_values(self):
        with _Calculated(**MOHR) as c:
            yielded, _total, shear, tension, residual = c.numbers("yielded points")
            assert yielded == shear > 0 and tension == 0 and residual == 0


class TestTheLeastStrengthFactor:
    def test_one_where_a_point_yields_and_above_where_none_does(self):
        with _Calculated(**MOHR) as c:
            least, x, y, none = c.numbers("strength factor at the points")
            assert abs(least - 1.0) < 1e-5 and none == 0
            view = queries.View(c.opened.results, 0)
            factor = view.point_values("strength_factor")
            active = view.active[view.mesh.point_element]
            k = int(np.nanargmin(np.where(active, factor, np.nan)))
            assert abs(least - factor[k]) < 1e-5 * least
            assert np.allclose((x, y), view.mesh.points[k], rtol=1e-5, atol=1e-5)
            # the points of the excavated region have no law to be judged by
            assert not active.all()
        with _Calculated(**STRONG) as c:
            assert c.numbers("yielded points")[0] == 0
            assert c.numbers("strength factor at the points")[0] > 1.5

    def test_the_points_with_no_number_are_counted(self):
        with _Calculated(**BRITTLE) as c:
            none = c.numbers("strength factor at the points")[3]
            view = queries.View(c.opened.results, 0)
            factor = view.point_values("strength_factor")
            active = view.active[view.mesh.point_element]
            assert none == np.count_nonzero(active & np.isnan(factor)) > 0


class TestNoPointIsBeyondItsOwnStrength:
    def test_with_the_mark_of_the_point(self):
        for name, law in (("Mohr-Coulomb", BRITTLE), ("Hoek-Brown", GIVEN)):
            with _Calculated(**law) as c:
                view = queries.View(c.opened.results, 0)
                factor = view.point_values("strength_factor")
                active = view.active[view.mesh.point_element]
                with_number = active & ~np.isnan(factor)
                # every stress the engine kept is inside the surface of its point, or on it
                assert factor[with_number].min() > 1.0 - 1e-6, name
                shear = with_number & (c.opened.results.modes(0) & 1 != 0)
                assert shear.any() and np.allclose(factor[shear], 1.0, rtol=0.0, atol=1e-6), name
                assert abs(c.numbers("strength factor at the points")[0] - 1.0) < 1e-5, name
                # and the query of every point gives the same
                rows = queries.all_points(view, "strength_factor").values()
                assert all(v is None for v, a in zip(rows, active) if not a)
                got = np.array([np.nan if v is None else v for v in rows])
                assert np.array_equal(got[active], factor[active], equal_nan=True), name

    def test_the_mark_of_the_element_is_for_where_there_is_no_point(self):
        # an intact point of an element that has broken ones, judged with the mark of its
        # element, is against the residual strength: below 1. It is what the points gave
        # before v0.0.23, and what the values at the nodes of that element are still judged by
        with _Calculated(**BRITTLE) as c:
            view = queries.View(c.opened.results, 0)
            active = view.active[view.mesh.point_element]
            by_element = view.value("strength_factor", view.tensor(qt.STRESS),
                                    view.mesh.point_element)
            assert np.nanmin(np.where(active, by_element, np.nan)) < 0.95
            states = c.opened.results.states(0)[:, 0]
            lower = active & (by_element < view.point_values("strength_factor") - 1e-9)
            assert lower.any() and not np.nan_to_num(states[lower]).any()     # all unmarked


class TestWhenThereIsNothingToSay:
    def test_an_elastic_model(self):
        with _Calculated() as c:
            assert not any("yielded" in label or "strength" in label for label in c.rows)

    def test_of_the_results_not_of_the_model(self):
        # the material made elastic after calculating: the results are stale, and theirs
        def elastic(m):
            return replace(m, materials=(replace(m.materials[0], law=md.ELASTIC_LAW, cohesion=None,
                                                 phi=None, psi=0.0),))

        with _Calculated(change=elastic, **MOHR) as c:
            assert c.opened.status == calc.STALE
            assert c.row("yielded points")
            assert "rock: law" not in _rows(c.sections, "materials")


class TestTheInterpretationOpens:
    def test_with_residual_values_and_with_hoek_brown(self):
        # what decides the result is said beside the field (RF-20): with a list among its
        # values the window could not be opened
        wanted = ((BRITTLE, "material 'rock': residual values", "1000, 30, 0 ("),
                  (BY_GSI, "material 'rock': Hoek-Brown m_b, s, a", "2.87581, 0.0117436, 0.502841 ("))
        for law, what, start in wanted:
            with _Calculated(**law) as c, recent_kept():
                w = MainWindow()
                try:
                    w.open_path(str(c.path))
                    w.interpret()
                    parts = dict(w.interpret_window.decided_parts())
                finally:
                    w.confirm_discard = lambda: True
                    w.close()
            assert dict(parts["What decides the result"])[what].startswith(start), what


class TestTextHtmlAndSpanish:
    def test_they_say_the_same(self):
        with _Calculated(**BRITTLE) as c:
            text, page = info.to_text(c.sections), info.to_html(c.sections)
            for s in c.sections:
                for label, value in s.rows:
                    assert label in text and value in text, label
                    assert f"<th>{html.escape(label)}</th><td>{html.escape(value)}</td>" in page

    def test_in_spanish(self):
        with _Calculated(**BRITTLE) as c, recent_kept():
            w = MainWindow()
            try:
                w.open_path(str(c.path))
                ui_i18n.set_language("es")
                w.act_report()
                text = w.info_window.text("text")
            finally:
                ui_i18n.set_language("en")
                w.confirm_discard = lambda: True
                w.close()
        for spanish in ("rock: ley", "rock: valores residuales", "límite de tracción 1000 kPa",
                        "puntos plastificados", "por corte", "en su resistencia residual, plastifiquen",
                        "factor de resistencia en los puntos", "el menor, 1 en",
                        "sin número (en tracción o hidrostáticos)"):
            assert spanish in text, spanish
        for english in ("yielded points", "strength factor", "tension cut-off", "by shear",
                        "residual values", "least "):
            assert english not in text, english
