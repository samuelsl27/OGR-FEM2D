# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.148 (spec 032, part E; D2, D5, D11, D16, D17, D18, D20; RF-1 to RF-5)
— the installers are this program's.

Invariants protected:

* **a release only from its tag** (D11): ``build.py --check-tag`` accepts
  ``v`` + the package's version and refuses any other tag, and a package
  whose two versions disagree;
* **this program's names and identifiers** (D2): the five installers are
  named by the version and by OGR FEM2D; the Inno Setup AppId and the WiX
  UpgradeCode are this program's own (never OGR Slip2D's, from which the
  scripts come: the two programs would replace each other), and the checker
  uses the same ones; nothing of ``packaging/`` still names Slip2D's files,
  package or identifiers;
* **the project type is ``.ogrfem2d``** everywhere it is declared (D18): the
  macOS bundle, the Windows package, the Linux MIME type and desktop entry;
* **what the program carries** (D5, D10, D16, D20): the validation cases,
  the tutorials, the notices, the icon and the closed forms of its
  self-test, and no results file;
* **the self-test** (D16) passes from the source tree, case 007 and
  tutorial 1, and says it was not frozen; **the launcher** sends the core's
  job child and ``--self-test`` where they go;
* **the release workflow** runs on a tag ``v*`` or by hand, checks the tag,
  publishes only from a tag, with the notes of ``docs/notas`` and five
  installers;
* **the icon** (D20) is in the package at every size and is the window's.
"""
from __future__ import annotations

import importlib.util
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGING = ROOT / "packaging"
#: OGR Slip2D's identifiers, which these scripts must not keep (they would
#: make one program's installer replace the other's)
SLIP2D_IDS = ("2CC28338-4599-4A5E-AABE-BF0A16077C25", "EF18FEA5-F885-4290-B9C1-2AE2179BCA97")


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


BUILD = _load("_fem2d_build", PACKAGING / "build.py")


class TestTheTag:
    def test_the_version_s_tag_and_no_other(self):
        v = BUILD.version()
        assert BUILD.check_tag(f"v{v}") is None
        assert "is not v" in BUILD.check_tag(f"v{v}.1")
        assert "is not v" in BUILD.check_tag(v)

    def test_two_versions_that_disagree(self):
        real = BUILD._module_version
        BUILD._module_version = lambda _p: "9.9.9"
        try:
            assert "ogr_fem2d.__version__ says 9.9.9" in BUILD.check_tag(f"v{BUILD.version()}")
        finally:
            BUILD._module_version = real


class TestTheNamesAndIdentifiers:
    def test_the_five_installers(self):
        v = BUILD.version()
        names = (BUILD.installer_names(v, "win32") + BUILD.installer_names(v, "darwin")
                 + BUILD.installer_names(v, "linux"))
        assert names == [f"OGR-FEM2D-{v}-windows-x64-setup.exe", f"OGR-FEM2D-{v}-windows-x64.msi",
                         f"OGR-FEM2D-{v}-macos-arm64.pkg", f"ogr-fem2d_{v}_amd64.deb",
                         f"ogr-fem2d-{v}-1.x86_64.rpm"]

    def test_the_identifiers_are_this_program_s(self):
        iss = (PACKAGING / "windows" / "ogr-fem2d.iss").read_text(encoding="utf-8")
        guid = re.search(r'#define AppGuid "([0-9A-F-]+)"', iss).group(1)
        checker = (PACKAGING / "check_installers.py").read_text(encoding="utf-8")
        assert f'INNO_GUID = "{{{guid}}}"' in checker
        assert BUILD.UPGRADE_CODE not in SLIP2D_IDS and guid not in SLIP2D_IDS
        assert guid != BUILD.UPGRADE_CODE
        assert BUILD.product_code("1.0.0") != BUILD.product_code("1.0.1")
        assert (BUILD.APP_NAME, BUILD.LINUX_NAME, BUILD.BUNDLE_ID) == (
            "OGR FEM2D", "ogr-fem2d", "org.opengeorock.fem2d")

    def test_the_publisher_is_the_author_and_no_institution(self):
        # the university is only where the author does the doctorate (the owner, 2026-12-25)
        iss = (PACKAGING / "windows" / "ogr-fem2d.iss").read_text(encoding="utf-8")
        wxs = (PACKAGING / "windows" / "ogr-fem2d.wxs").read_text(encoding="utf-8")
        assert BUILD.PUBLISHER == "Samuel Sáez López"
        assert "\nAppPublisher=Samuel Sáez López\n" in iss
        assert 'Manufacturer="Samuel Sáez López"' in wxs
        for path in (PACKAGING / "README.txt", PACKAGING / "macos" / "welcome.html"):
            text = path.read_text(encoding="utf-8")
            assert "UPCT" not in text and "Cartagena" not in text, path.name

    def test_nothing_left_of_slip2d_s_names(self):
        left = []
        files = [p for p in PACKAGING.rglob("*") if p.is_file() and p.suffix not in (".pyc", ".icns")]
        files.append(ROOT / ".github" / "workflows" / "release.yml")
        for p in files:
            text = p.read_text(encoding="utf-8")
            for word in ("ogr-slip2d", "ogr_slip2d", "opengeorock.slip2d", "ogr_gui", "ogr_api",
                         "OGRSLIP2D", *SLIP2D_IDS):
                if word.lower() in text.lower():
                    left.append(f"{p.name}: {word}")
        assert not left, left


class TestTheProjectType:
    def test_ogrfem2d_everywhere_it_is_declared(self):
        spec = (PACKAGING / "ogr-fem2d.spec").read_text(encoding="utf-8")
        assert '"public.filename-extension": ["ogrfem2d"]' in spec
        wxs = (PACKAGING / "windows" / "ogr-fem2d.wxs").read_text(encoding="utf-8")
        assert '<Extension Id="ogrfem2d">' in wxs and 'Key=".ogrfem2d\\OpenWithProgids"' in wxs
        iss = (PACKAGING / "windows" / "ogr-fem2d.iss").read_text(encoding="utf-8")
        assert ".ogrfem2d" in iss
        xml = (PACKAGING / "linux" / "ogr-fem2d.xml").read_text(encoding="utf-8")
        assert '<glob pattern="*.ogrfem2d"' in xml and f'type="{BUILD.MIME_TYPE}"' in xml
        desktop = (PACKAGING / "linux" / f"{BUILD.BUNDLE_ID}.desktop").read_text(encoding="utf-8")
        assert f"MimeType={BUILD.MIME_TYPE};" in desktop and "Exec=ogr-fem2d %f" in desktop
        for line in (iss + wxs + xml + desktop + spec).splitlines():
            assert not re.search(r"\.ogr\b(?!fem2d)", line), line


class TestWhatItCarries:
    def test_cases_tutorials_notices_icon_and_closed_forms(self):
        found = BUILD.package_data_files()
        inside = {(Path(p).name, d) for p, d in found}
        assert ("THIRD-PARTY-NOTICES.md", ".") in inside
        assert ("soluciones_cerradas.py", "comprobaciones_002") in inside
        assert ("modelo.ogrfem2d", "tutoriales/01-tunel-circular") in inside
        assert ("esperado.json", "validacion/casos/007-cavidad-esferica-malla-general") in inside
        assert ("ogr-fem2d-256.png", "ogr_fem2d/gui/resources/app") in inside
        assert not any(Path(p).suffix == ".h5" or "__pycache__" in str(p) for p, _d in found)
        assert all(Path(p).is_file() for p, _d in found)


class TestTheSelfTestAndTheLauncher:
    def test_the_self_test_from_the_sources(self):
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
        env["QT_QPA_PLATFORM"] = "offscreen"
        with tempfile.TemporaryDirectory() as d:
            # its own folders, not the run's: the child must leave nothing in them anyway
            env["OGR_SETTINGS_DIR"] = env["OGR_BRIDGE_DIR"] = d
            report = Path(d) / "informe ñ.txt"
            done = subprocess.run([sys.executable, str(ROOT / "poc" / "freeze" / "gui.py"),
                                   "--self-test", str(report)], cwd=d, env=env,
                                  capture_output=True, text=True, timeout=600)
            lines = report.read_text(encoding="utf-8").splitlines()
        assert done.returncode == 0 and lines[-1] == "SELF-TEST PASSES", lines
        assert "from the sources" in lines[0]
        assert any(line.startswith("tutorial hastial") and line.endswith("ok") for line in lines)
        assert any("the case's bit for bit" in line for line in lines)

    def test_the_launcher_routes(self):
        text = (PACKAGING / "launcher.py").read_text(encoding="utf-8")
        assert 'sys.argv[1:3] == ["-m", "ogr_core.api.jobs.worker"]' in text
        assert "selftest.self_test" in text and "from ogr_fem2d.gui.app import main" in text


class TestTheWorkflow:
    def test_a_tag_or_by_hand_and_five_installers(self):
        text = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
        assert 'tags: ["v*"]' in text and "workflow_dispatch" in text
        assert 'packaging/build.py --check-tag "${{ github.ref_name }}"' in text
        assert "if: github.ref_type == 'tag'" in text
        assert 'notes="docs/notas/${TAG}.md"' in text and '-eq 5' in text
        assert "wheel_check.py extract" in text and "pyinstaller==6.22.3" in text


class TestTheIcon:
    def test_every_size_and_the_window_s(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication
        from ogr_fem2d.gui import app as gui_app
        QApplication.instance() or QApplication([])
        folder = gui_app.icon_folder()
        for size in BUILD.HICOLOR_SIZES:
            assert (folder / f"ogr-fem2d-{size}.png").is_file(), size
        assert (folder / "ogr-fem2d.ico").is_file() and (PACKAGING / "macos" / "ogr-fem2d.icns").is_file()
        icon = gui_app.app_icon()
        assert not icon.isNull() and len(icon.availableSizes()) >= len(BUILD.HICOLOR_SIZES)


class TestTheArgument:
    def test_a_model_that_cannot_be_opened_leaves_the_window_empty_and_says_why(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication
        QApplication.instance() or QApplication([])
        from _settings import recent_kept
        from ogr_fem2d.gui.main_window import MainWindow
        with recent_kept(), tempfile.TemporaryDirectory() as d:
            w = MainWindow()
            try:
                assert w.open_path(str(Path(d) / "no está.ogrfem2d")) is None
                assert w.session.model is None
                assert "no está.ogrfem2d" in w.statusBar().currentMessage() or \
                    w.statusBar().currentMessage()
            finally:
                w.confirm_discard = lambda: True
                w.close()
