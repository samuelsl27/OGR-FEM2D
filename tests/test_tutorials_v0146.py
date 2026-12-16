# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.146 (spec 032, part C; D10; RF-8) — the tutorials are alive.

Invariants protected:

* **built by their steps**: each tutorial's model, built again by the
  operations its steps name, is the file in ``tutoriales/`` (all of it but
  the version that wrote it, ``written_by``):
  a change of the program that changes what a step makes shows here, and
  the model is written again with ``tutoriales/construir.py``;
* **they calculate what their closed form says**: Kirsch on the tunnel's
  wall, the factor of Bishop and Morgenstern for the slope, Thiem around the
  well, each within the tolerance of its ``tutorial.json`` (written in the
  spec's plan before the program was measured); a wrong expected value
  fails the comparison (its teeth);
* **the page says what the steps do**: every step names a menu and an entry
  of that window that exist, every operation it calls exists, and the page
  has every text in both languages;
* **the model opens as a copy** from the help, and the tutorial's own file
  is not touched.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QUrl  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from _settings import recent_kept  # noqa: E402
from ogr_fem2d import tutorials  # noqa: E402
from ogr_fem2d.api.registry import OPERATIONS  # noqa: E402
from ogr_fem2d.gui import help as hp  # noqa: E402

APP = QApplication.instance() or QApplication([])
ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "tutoriales"


class TestBuiltByTheirSteps:
    def test_each_model_is_its_steps(self):
        assert tutorials.folder() == FOLDER
        for t in tutorials.TUTORIALS:
            with tempfile.TemporaryDirectory() as d:
                built = tutorials.build(t.key, Path(d))
                found = tutorials.differences(built, tutorials.model_path(t.key))
                assert not found, (t.key, found[:5])

    def test_the_comparison_has_teeth(self):
        """Only the version that wrote a file is left out: anything of the
        model, changed, is another model."""
        import json
        key = "01-tunel-circular"
        with tempfile.TemporaryDirectory() as d:
            data = json.loads(tutorials.model_path(key).read_text(encoding="utf-8"))
            other = Path(d) / "a.ogrfem2d"
            data["written_by"] = "OGR FEM2D 9.9.9"
            other.write_text(json.dumps(data), encoding="utf-8")
            assert tutorials.same_model(other, tutorials.model_path(key))
            data["summary"]["title"] = "Another"
            other.write_text(json.dumps(data), encoding="utf-8")
            assert not tutorials.same_model(other, tutorials.model_path(key))

    def test_the_notes_of_the_mesh_to_the_rounding_the_rest_exact(self):
        """The last digit of a quality angle of the notes (math.acos of another
        system) is the same model; that of a node is not, and it is said where
        (found in the CI of v0.0.155 on Linux and macOS)."""
        import json
        key = "01-tunel-circular"
        with tempfile.TemporaryDirectory() as d:
            data = json.loads(tutorials.model_path(key).read_text(encoding="utf-8"))
            other = Path(d) / "a.ogrfem2d"
            worst = data["mesh"]["notes"]["quality"]["min_angle"]["worst"]
            data["mesh"]["notes"]["quality"]["min_angle"]["worst"] = worst * (1 + 4e-16)
            other.write_text(json.dumps(data), encoding="utf-8")
            assert data["mesh"]["notes"]["quality"]["min_angle"]["worst"] != worst
            assert tutorials.same_model(other, tutorials.model_path(key))
            data["mesh"]["notes"]["quality"]["min_angle"]["worst"] = worst + 1e-6
            other.write_text(json.dumps(data), encoding="utf-8")
            assert tutorials.differences(other, tutorials.model_path(key)) == [
                f"/mesh/notes/quality/min_angle/worst: {worst + 1e-6!r} against {worst!r}"]
            data["mesh"]["notes"]["quality"]["min_angle"]["worst"] = worst
            x = data["mesh"]["nodes"][7][0]
            data["mesh"]["nodes"][7][0] = x * (1 + 4e-16) if x else 1e-300
            other.write_text(json.dumps(data), encoding="utf-8")
            assert tutorials.differences(other, tutorials.model_path(key))[0].startswith(
                "/mesh/nodes[7][0]: ")


class TestTheyCalculate:
    def _measured(self, key, where=FOLDER):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "tutorial.ogrfem2d"
            shutil.copyfile(tutorials.model_path(key), path)
            return tutorials.measure(key, path, where)

    def test_the_tunnel_against_kirsch(self):
        got = self._measured("01-tunel-circular")
        assert set(got) == {"hastial", "clave"}
        assert all(r["cumple"] for r in got.values()), got

    def test_the_slope_against_bishop_and_morgenstern(self):
        got = self._measured("02-talud-ssr")
        assert got["factor"]["cumple"] and got["factor"]["valor"] >= 1.38, got

    def test_the_well_against_thiem(self):
        got = self._measured("03-pozo-confinado")
        assert set(got) == {"pared", "a_1_m", "a_10_m"}
        assert all(r["cumple"] for r in got.values()), got

    def test_a_wrong_closed_form_fails(self):
        with tempfile.TemporaryDirectory() as d:
            where = Path(d)
            key = "01-tunel-circular"
            shutil.copytree(FOLDER / key, where / key)
            spec = json.loads((where / key / "tutorial.json").read_text(encoding="utf-8"))
            spec["comparaciones"]["hastial"]["valor"] = 30000.0      # 3σv, forgetting σh
            (where / key / "tutorial.json").write_text(json.dumps(spec), encoding="utf-8")
            got = self._measured(key, where)
            assert not got["hastial"]["cumple"] and got["clave"]["cumple"]


class TestThePage:
    def test_every_step_names_what_exists(self):
        windows = {w: dict(hp.menu_entries(w)) for w in ("main", "interpret")}
        for t in tutorials.TUTORIALS:
            for s in t.steps + t.after:
                assert s.entry in windows[s.window][s.menu], (t.key, s.menu, s.entry)
                for name, _args in s.ops:
                    assert name in OPERATIONS, name
            assert t.steps[-1].ops[0][0] == "project_save"

    def test_every_text_in_both_languages(self):
        from ogr_fem2d.gui.i18n import spanish
        es = spanish()
        for t in tutorials.TUTORIALS:
            for text in (t.title, t.intro, t.closing, *(s.note for s in t.steps + t.after)):
                assert text in es, text
        for text in ("Tutorials", "The steps", "What it should give", "Interpretation"):
            assert text in es

    def test_the_pages_in_the_tree_and_in_spanish(self):
        from ogr_ui import i18n as ui_i18n
        from ogr_fem2d.gui import i18n as fem_i18n
        keys = [k for k, _t, _b in hp.PAGES]
        assert "tutorials" in keys
        assert all(f"tutorial-{t.key}" in keys for t in tutorials.TUTORIALS)
        html = hp.page("tutorial-02-talud-ssr")
        assert "Analysis &gt; Strength Reduction..." in html and "tutorial:02-talud-ssr" in html
        fem_i18n.install()
        try:
            ui_i18n.set_language("es")
            html = hp.page("tutorial-01-tunel-circular")
            assert "Un túnel circular en roca elástica" in html and "Los pasos" in html
            assert "Contornos &gt; Añadir excavación circular" in html, html[:2000]
        finally:
            ui_i18n.set_language("en")


class TestACopy:
    def test_opens_and_the_tutorial_is_not_touched(self):
        from ogr_fem2d.gui.main_window import MainWindow
        key = "01-tunel-circular"
        before = hashlib.sha256(tutorials.model_path(key).read_bytes()).hexdigest()
        with recent_kept(), tempfile.TemporaryDirectory() as d:
            w = MainWindow()
            try:
                w.act_help()
                h = w.help_window
                h.ask_folder = lambda: d
                assert h.follow(QUrl(f"tutorial:{key}")) is None
                copy = Path(d) / "tutorial-01.ogrfem2d"
                assert copy.exists() and Path(w.session.path).resolve() == copy.resolve()
                assert w.session.model.mesh is not None
                said = h.follow(QUrl(f"tutorial:{key}"))
                assert said and copy.name in said
            finally:
                w.confirm_discard = lambda: True
                w.close()
        assert hashlib.sha256(tutorials.model_path(key).read_bytes()).hexdigest() == before
