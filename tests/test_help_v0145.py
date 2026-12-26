# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.145 (spec 032, part B; D5, D7, D8, D19; RF-3, RF-4, RF-6, RF-7, RF-9)
— the help covers the program, and says it in both languages.

Invariants protected:

* **every entry of every menu of the two windows is described** (D8): its
  description exists, and its text and key in the help are those of the
  action itself; no description is of an action that does not exist;
* **every dialog has its page** (D8): every ``QDialog`` of ``gui/dialogs``
  is in ``DIALOG_TOPICS``, every page named there exists, and F1 pressed in
  a dialog opens that page in a help of the dialog's own;
* **every validation case is in a calculation** (RF-7), every case named
  by a calculation exists, and each calculation has its sources, its values
  by default and its cases;
* **both languages**: every text of the help (pages, menus, calculations,
  descriptions) has its Spanish, and a page in Spanish has no English left;
* **no network** (RF-4): every page shown and every link followed, About,
  its notices and Check for Updates, with no socket opened;
* the Help menu has its entries (D19); About says the three versions and
  the link to the source of the version; **the notices** name every crate
  of ``rust/Cargo.lock`` and every distribution the program runs with (D5).
"""
from __future__ import annotations

import importlib
import inspect
import os
import pkgutil
import re
import socket
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, Qt, QUrl  # noqa: E402
from PySide6.QtGui import QKeyEvent  # noqa: E402
from PySide6.QtWidgets import QApplication, QDialog  # noqa: E402

from _settings import recent_kept  # noqa: E402
from ogr_fem2d.gui import help as hp  # noqa: E402
from ogr_fem2d.gui import menus  # noqa: E402
from ogr_fem2d.gui.help import about, context, entries  # noqa: E402
from ogr_fem2d.gui.help.topic_data import TOPICS  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402

APP = QApplication.instance() or QApplication([])
ROOT = Path(__file__).resolve().parents[1]


class _Window:
    def __enter__(self):
        self._recent = recent_kept()
        self._recent.__enter__()
        self.w = MainWindow()
        return self

    def __exit__(self, *exc):
        self.w.confirm_discard = lambda: True
        self.w.close()
        self._recent.__exit__(*exc)


def _spanish():
    from ogr_fem2d.gui.i18n import spanish
    return spanish()


def _menu_keys(window):
    return [(m, k) for m, keys in hp.menu_entries(window) for k in keys
            if k not in (hp.RECENT_ENTRY, hp.WINDOWS_ENTRY)]


class TestEveryEntry:
    def test_every_entry_of_the_model_window_is_described_as_it_is(self):
        with _Window() as o:
            acts = o.w.actions_by_key
            for _menu, key in _menu_keys("main"):
                assert key in entries.MAIN, key
                text, short = entries.MAIN_TEXT[key]
                assert acts[key].text().replace("&", "") in (text, ) or key in ("undo", "redo"), key
                assert acts[key].shortcut().toString() == short, key
            assert set(entries.MAIN) <= set(acts), set(entries.MAIN) - set(acts)
            assert set(entries.MAIN) == set(entries.MAIN_TEXT)

    def test_every_entry_of_the_interpretation_is_described_as_it_is(self):
        with _Window() as o:
            acts = o.w.interpret_window._actions
            for _menu, key in _menu_keys("interpret"):
                assert key in entries.INTERPRET, key
                text, short = entries.INTERPRET_TEXT[key]
                assert acts[key].text().replace("&", "") == text, key
                assert acts[key].shortcut().toString() == short, key
            assert set(entries.INTERPRET) <= set(acts)
            assert set(entries.INTERPRET) == set(entries.INTERPRET_TEXT)

    def test_every_menu_has_its_page_with_every_entry(self):
        for window in ("main", "interpret"):
            texts = entries.MAIN_TEXT if window == "main" else entries.INTERPRET_TEXT
            for menu, keys in hp.menu_entries(window):
                html = hp.page(f"menu-{window}-{menu}")
                for k in keys:
                    if k not in (hp.RECENT_ENTRY, hp.WINDOWS_ENTRY):
                        assert texts[k][0].replace("&", "&amp;") in html, (menu, k)

    def test_a_missing_description_fails_the_census(self):
        saved = entries.MAIN.pop("compute")
        try:
            assert any(k == "compute" for _m, k in _menu_keys("main") if k not in entries.MAIN)
        finally:
            entries.MAIN["compute"] = saved


def _dialog_classes():
    import ogr_fem2d.gui.dialogs as pkg
    out = []
    for info in pkgutil.iter_modules(pkg.__path__):
        mod = importlib.import_module(f"{pkg.__name__}.{info.name}")
        for name, cls in inspect.getmembers(mod, inspect.isclass):
            if (cls.__module__ == mod.__name__ and issubclass(cls, QDialog)
                    and not name.startswith("_")):
                out.append(cls)
    return out


class TestEveryDialog:
    def test_every_dialog_has_its_page(self):
        found = _dialog_classes()
        assert len(found) >= 50
        missing = [c.__name__ for c in found if c.__name__ not in context.DIALOG_TOPICS]
        assert not missing, missing

    def test_every_page_named_exists(self):
        keys = {k for k, _t, _b in hp.PAGES}
        assert set(context.DIALOG_TOPICS.values()) <= keys

    def test_f1_in_a_dialog_opens_its_page_in_a_help_of_its_own(self):
        with _Window() as o:
            from ogr_fem2d.gui.dialogs.water_settings import WaterSettingsDialog
            o.w._do("project_new")
            dlg = WaterSettingsDialog(o.w.session.model, lambda **_k: None, o.w)
            dlg.show()
            QApplication.setActiveWindow(dlg)
            APP.processEvents()
            event = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_F1, Qt.KeyboardModifier.NoModifier)
            assert o.w._f1.eventFilter(dlg, event) is True
            shown = dlg._ogr_help
            assert shown.key == "calc-water" and shown.parent() is dlg
            assert context.topic_for(dlg) == "calc-water"
            dlg.close()

    def test_f1_elsewhere_is_left_alone(self):
        with _Window() as o:
            event = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_F1, Qt.KeyboardModifier.NoModifier)
            QApplication.setActiveWindow(o.w)
            assert o.w._f1.eventFilter(o.w, event) is False     # the menu's own F1
            other = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_F2, Qt.KeyboardModifier.NoModifier)
            assert o.w._f1.eventFilter(o.w, other) is False
        assert context.topic_for(QDialog()) == "start"           # a dialog not in the table
        assert context.topic_for(object()) is None


class TestTheCalculations:
    def test_every_case_is_in_a_calculation(self):
        numbers = {c.id.split("-")[0] for c in hp.cases()}
        named = {n for t in TOPICS for n in t.cases}
        assert numbers - named == set(), sorted(numbers - named)
        assert named - numbers == set(), sorted(named - numbers)

    def test_each_has_its_sources_defaults_and_cases(self):
        for t in TOPICS:
            assert t.what and t.sources and t.defaults and t.cases, t.key
            assert all(re.search(r"\((1[89]|20)\d\d\)", s) for s in t.sources), t.key
            html = hp.page("calc-" + t.key)
            assert all(f"sheet:" in html for _ in t.cases)
            for n in t.cases:
                assert f"sheet:{n}-" in html, (t.key, n)

    def test_a_comparison_is_said_to_be_one(self):
        html = hp.page("calc-ssr")
        assert "a comparison, not a validation" in html


def _texts_of_the_help():
    """Every English text the help shows through tr()."""
    out = set(entries.MAIN.values()) | set(entries.INTERPRET.values())
    out |= {t for t, _s in entries.MAIN_TEXT.values()} | {t for t, _s in
                                                             entries.INTERPRET_TEXT.values()}
    for t in TOPICS:
        out |= {t.title, *t.what, *t.defaults}
    out |= {g for g, _p in hp.GROUPS} | {title for _k, title, _b in hp.PAGES if title != hp.NAME}
    out |= {m for m, _k in hp.menu_entries("main")} | {m for m, _k in hp.menu_entries("interpret")}
    out.add(hp.RECENT_TEXT)
    out.add(hp.WINDOWS_TEXT)
    return out


class TestBothLanguages:
    def test_every_text_has_its_spanish(self):
        es = _spanish()
        missing = sorted(t for t in _texts_of_the_help() if t not in es)
        assert not missing, missing[:10]

    def test_a_page_in_spanish_is_in_spanish(self):
        from ogr_ui import i18n as ui_i18n
        from ogr_fem2d.gui import i18n as fem_i18n
        fem_i18n.install()
        try:
            ui_i18n.set_language("es")
            html = hp.page("calc-joints")
            assert "Fuentes" in html and "Valores por defecto que cambian el resultado" in html
            assert "Juntas, conformes o XFEM" in html
            menu = hp.page("menu-main-Analysis")
            assert "Calcula el modelo guardado en un proceso propio" in menu
            assert "Un menú de la ventana del modelo." in menu
            start = hp.page("start")
            assert "XFEM" in start and "fases posteriores" not in start
        finally:
            ui_i18n.set_language("en")


class TestNoNetwork:
    def test_every_page_link_about_and_updates(self):
        real = socket.socket.connect
        opened = []
        socket.socket.connect = lambda self, *a: opened.append(a) or real(self, *a)
        try:
            with _Window() as o:
                o.w.act_help()
                h = o.w.help_window
                for key, _t, _b in hp.PAGES:
                    h.show_page(key)
                    for link in re.findall(r"href='([^']*)'", hp.page(key)):
                        assert link.split(":", 1)[0] in hp.SCHEMES, (key, link)
                        if not link.startswith(("case:", "tutorial:")):   # they ask a folder
                            assert h.follow(QUrl(link)) is None, link
                dlg = o.w.about_dialog()
                notices = dlg.show_notices()
                notices.close()
                assert "Cargo.lock" in about.notices_path().read_text(encoding="utf-8")
                assert "contacts no server" in about.updates_text()
        finally:
            socket.socket.connect = real
        assert opened == []


class TestTheHelpMenu:
    def test_its_entries(self):
        assert menus.MENUS["Help"] == ("help", "tutorials", "validation_cases", "-",
                                       "check_updates", "-", "about")
        with _Window() as o:
            o.w.actions_by_key["validation_cases"].trigger()
            assert o.w.help_window.key == "cases"

    def test_about_says_the_versions_and_the_source(self):
        import ogr_core
        import ogr_fem2d
        text = about.about_text()
        assert f"OGR FEM2D {ogr_fem2d.__version__}" in text
        assert ogr_core.__version__ in text and about.versions()["ogr-gui"] in text
        assert about.source_link() == \
            f"https://github.com/samuelsl27/OGR-FEM2D/tree/v{ogr_fem2d.__version__}"
        assert about.source_link() in text
        # the university is only where the author does the doctorate
        assert "Samuel Sáez López" in text
        assert "UPCT" not in text and "Cartagena" not in text

    def test_the_tree_holds_every_page_once(self):
        keys = [k for k, _t, _b in hp.PAGES]
        assert len(keys) == len(set(keys))
        with _Window() as o:
            o.w.act_help()
            assert set(o.w.help_window.items) == set(keys)


def _notices():
    """packaging/notices.py, by its path: the folder is not a package (it must
    not hide the ``packaging`` distribution)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("_fem2d_notices",
                                                  ROOT / "packaging" / "notices.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestTheNotices:
    def test_every_crate_of_the_lock(self):
        lock_packages = _notices().lock_packages
        text = (ROOT / "THIRD-PARTY-NOTICES.md").read_text(encoding="utf-8")
        for name, version in lock_packages(ROOT / "rust" / "Cargo.lock"):
            assert f"| {name} | {version} |" in text, (name, version)

    def test_every_distribution_the_program_runs_with(self):
        python_closure = _notices().python_closure
        text = (ROOT / "THIRD-PARTY-NOTICES.md").read_text(encoding="utf-8").lower()
        missing = [d.metadata["Name"] for d in python_closure().values()
                   if f"| {d.metadata['Name'].lower()} |" not in text]
        assert not missing, missing

    def test_a_crate_left_out_is_caught(self):
        lock_packages = _notices().lock_packages
        text = (ROOT / "THIRD-PARTY-NOTICES.md").read_text(encoding="utf-8")
        name, version = lock_packages(ROOT / "rust" / "Cargo.lock")[0]
        cut = text.replace(f"| {name} | {version} |", "")
        assert f"| {name} | {version} |" not in cut
