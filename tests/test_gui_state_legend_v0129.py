# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.129 — the legend of the interpretation says where every quantity of
the catalogue comes from, the states of the laws of specs 023 to 026
included (found in spec 028, T14: it had no source for them, and drawing
one failed with a KeyError).

Invariants protected:

* **the census**: ``SOURCE_TEXT`` and ``CONVENTION_TEXT`` have every kind
  and every convention of the catalogue, each with its Spanish;
* **each state drawn**: the tunnel of the tests of each law (Cam-Clay, the
  hardening-softening law, Hardening Soil, a jointed rock), calculated; in
  the interpretation, every quantity of its state offered is drawn and its
  legend says it is recovered at the nodes, as the stresses are
  (``queries.View.recovered``).

Mutation (v0.0.129): ``cam_clay`` taken out of ``SOURCE_TEXT``: both tests
fail.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

import test_cam_clay_model_v0099 as cc  # noqa: E402
import test_hardening_soil_model_v0111 as hs  # noqa: E402
import test_jointed_rock_model_v0107 as jr  # noqa: E402
import test_strain_hardening_model_v0103 as sh  # noqa: E402
from _settings import recent_kept  # noqa: E402
from ogr_ui import i18n as ui_i18n  # noqa: E402
from ogr_ui.testing import texts  # noqa: E402

from ogr_fem2d.engine.compiled import RUST  # noqa: E402
from ogr_fem2d.gui import i18n as fem_i18n  # noqa: E402
from ogr_fem2d.gui.interpret import window as iw  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import ogr_file, translate  # noqa: E402
from ogr_fem2d.results import calculate as calc  # noqa: E402
from ogr_fem2d.results import flow as rflow  # noqa: E402
from ogr_fem2d.results import quantities as qt  # noqa: E402

APP = QApplication.instance() or QApplication([])
SPR = "Recovered at the nodes (SPR, material by material)"


class TestTheCensus:
    def test_every_kind_and_convention_said_in_both_languages(self):
        assert {q.kind for q in qt.CATALOGUE} <= set(iw.SOURCE_TEXT)
        every = qt.CATALOGUE + rflow.CATALOGUE
        assert {q.convention for q in every} <= set(iw.CONVENTION_TEXT)
        table = {**ui_i18n.package_translations("es"), **fem_i18n.spanish()}
        said = list(iw.SOURCE_TEXT.values()) + list(iw.CONVENTION_TEXT.values())
        assert texts.missing_translations(said, table) == []


class TestEachStateDrawn:
    def test_the_four_laws(self):
        models = {qt.CAM_CLAY: cc._gentle(), qt.STRAIN_HARDENING: sh._gentle(),
                  qt.HARDENING_SOIL: hs._gentle(), qt.JOINTED_ROCK: jr._with()}
        for kind, m in models.items():
            m = translate.mesh(m)
            with recent_kept(), tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "modelo.ogrfem2d"
                ogr_file.write(m, path)
                assert calc.calculate(m, path, RUST).status == "complete", kind
                w = MainWindow()
                try:
                    w.open_path(str(path))
                    win = w.interpret_window
                    assert win.open() is None
                    box = win.quantity_box
                    ids = [box.itemData(k) for k in range(box.count()) if box.itemData(k)]
                    states = [x for x in ids if qt.get(x).kind == kind]
                    assert states, kind
                    for x in states:
                        win.set_quantity(x)
                        assert win.quantity == x
                        assert SPR in win.legend_lines(), (kind, x)
                finally:
                    w.confirm_discard = lambda: True
                    w.close()
