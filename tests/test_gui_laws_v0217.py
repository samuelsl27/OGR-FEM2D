# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.217 (spec 042, part E; D29-D32) — the operations and the windows of what
the laws gained.

Invariants protected:

* **material_set**: each form of the shear of Cam-Clay clears the value of the
  others; another law takes the drop of phi and the cut-off away; the
  variations take a table, and refuse one badly written;
* **Define Materials** writes each new value, leaves a field the form does not
  read off and out of what it sends (rule 7), and says what the criterion of
  Hoek-Brown allows in tension and what an intact rock has;
* **Variation with Depth** writes the distance to the ground and the table,
  reads them back as they were, and what the reference does not read cannot be
  written.

Author: Samuel Sáez López
"""
from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402

from ogr_core.api.errors import OgrApiError  # noqa: E402
from ogr_fem2d.gui.dialogs.complements import VariationsDialog  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from test_gui_cam_clay_v0100 import _close, _window  # noqa: E402


class TestTheOperation:
    def test_the_forms_of_the_shear(self):
        w, mat = _window()
        try:
            w.do("material_set", material=mat, law=md.CAM_CLAY, cc_m=1.2, cc_lambda=0.066,
                 cc_kappa=0.0077, cc_n=1.788, cc_g=2e4, cc_ocr=1.5)
            w.do("material_set", material=mat, cc_shear=md.CC_RATIO, cc_g_ratio=100.0)
            x = w.session.model.material(mat)
            assert (x.cc_shear, x.cc_g_ratio, x.cc_g, x.nu) == (md.CC_RATIO, 100.0, None, None)
            w.do("material_set", material=mat, cc_shear=md.CC_NU, nu=0.25)
            x = w.session.model.material(mat)
            assert (x.cc_g_ratio, x.cc_g, x.nu) == (None, None, 0.25)
        finally:
            _close(w)

    def test_another_law_takes_them_away(self):
        w, mat = _window()
        try:
            w.do("material_set", material=mat, law=md.MOHR_COULOMB, cohesion=20.0, phi=30.0,
                 tension=5.0)
            w.do("material_set", material=mat, law=md.HOEK_BROWN, sigma_ci=5000.0, mb=2.0,
                 s=0.004, a=0.5)
            assert w.session.model.material(mat).tension is None
            w.do("material_set", material=mat, tension=4.0)
            assert w.session.model.material(mat).tension == 4.0
            w.do("material_set", material=mat, law=md.DUNCAN_CHANG, cohesion=0.0, phi=45.0,
                 dc_k=500.0, dc_kur=800.0, dc_n=0.5, dc_rf=0.8, dc_ef=100.0, dc_dphi=8.0)
            assert w.session.model.material(mat).dc_dphi == 8.0
            w.do("material_set", material=mat, law=md.ELASTIC_LAW, E=1e5)
            assert w.session.model.material(mat).dc_dphi == 0.0
        finally:
            _close(w)

    def test_a_table(self):
        w, mat = _window()
        try:
            w.do("material_set", material=mat, variations=[
                {"parameter": "E", "reference": "table", "table": [[0, 2e4], [6, 1e4]]}])
            (v,) = w.session.model.material(mat).variations
            assert v == md.Variation("E", md.TABLE, table=((0.0, 2e4), (6.0, 1e4)))
            for bad in ([[0, 1, 2]], "x", [[0, "a"]]):
                try:
                    w.session.call("material_set", material=mat, variations=[
                        {"parameter": "E", "reference": "table", "table": bad}])
                except OgrApiError as err:
                    assert "table" in str(err)
                else:
                    raise AssertionError(bad)
        finally:
            _close(w)


class TestDefineMaterials:
    def test_the_ratio_of_cam_clay(self):
        w, mat = _window()
        try:
            d = w.materials_dialog(mat)
            d.law.setCurrentIndex(d.law.findData(md.CAM_CLAY))
            cc = d.f[md.CAM_CLAY]
            assert not cc["cc_g_ratio"].box.isEnabled()
            d.cc_shear.setCurrentIndex(d.cc_shear.findData(md.CC_RATIO))
            assert cc["cc_g_ratio"].box.isEnabled() and not cc["cc_g"].box.isEnabled()
            assert not d.nu.box.isEnabled()
            for name, value in (("cc_m", 1.2), ("cc_lambda", 0.066), ("cc_kappa", 0.0077),
                                ("cc_n", 1.788), ("cc_g_ratio", 100.0), ("cc_ocr", 1.5)):
                cc[name].box.setValue(value)
            assert d.apply_shown(), d.error.text()
            x = w.session.model.material(mat)
            assert (x.cc_shear, x.cc_g_ratio, x.nu) == (md.CC_RATIO, 100.0, None)
        finally:
            _close(w)

    def test_the_drop_of_duncan_chang(self):
        w, mat = _window()
        try:
            d = w.materials_dialog(mat)
            d.law.setCurrentIndex(d.law.findData(md.DUNCAN_CHANG))
            dc = d.f[md.DUNCAN_CHANG]
            for name, value in (("cohesion", 0.0), ("phi", 45.0), ("dc_k", 500.0),
                                ("dc_kur", 800.0), ("dc_n", 0.5), ("dc_rf", 0.8),
                                ("dc_ef", 100.0), ("dc_dphi", 8.0)):
                dc[name].box.setValue(value)
            assert d.apply_shown(), d.error.text()
            assert w.session.model.material(mat).dc_dphi == 8.0
        finally:
            _close(w)

    def test_the_cut_off_of_hoek_brown(self):
        w, mat = _window()
        try:
            d = w.materials_dialog(mat)
            d.law.setCurrentIndex(d.law.findData(md.HOEK_BROWN))
            hb = d.f[md.HOEK_BROWN]
            for name, value in (("sigma_ci", 5000.0), ("mb", 2.0), ("s", 0.004), ("a", 0.5)):
                hb[name].box.setValue(value)
            assert "10 kPa" in d.from_gsi.text()                # s sigma_ci / m_b
            hb["mi"].box.setValue(15.0)
            assert "261.5 kPa" in d.from_gsi.text()             # 5000 / (8.62 + 0.7 15)
            hb["mi"].box.setValue(hb["mi"].box.minimum())
            hb["tension"].box.setValue(5.0)
            assert d.apply_shown(), d.error.text()
            assert w.session.model.material(mat).tension == 5.0
            hb["tension"].box.setValue(hb["tension"].box.minimum())
            assert d.apply_shown(), d.error.text()
            assert w.session.model.material(mat).tension is None
        finally:
            _close(w)


class TestVariationWithDepth:
    def _dialog(self, w, mat):
        def apply(kwargs):
            w.do("material_set", **kwargs)
        return VariationsDialog(w.session.model, mat, apply, w)

    def test_the_distance_and_the_table(self):
        w, mat = _window()
        try:
            w.do("material_set", material=mat, law=md.MOHR_COULOMB, cohesion=20.0, phi=0.0)
            d = self._dialog(w, mat)
            assert d.by_elevation["E"]["box"].isHidden()
            d.references[0].setCurrentIndex(d.references[0].findData(md.TABLE))
            held = d.by_elevation["E"]
            assert not held["box"].isHidden()
            for col in (2, 3, 4):
                assert not d.table.item(0, col).flags() & Qt.ItemFlag.ItemIsEditable
            for k, row in enumerate((("0", "20000"), ("3", "15000"), ("6", "10000"))):
                held["add"].click()
                for c, text in enumerate(row):
                    held["table"].item(k, c).setText(text)
            d.references[1].setCurrentIndex(d.references[1].findData(md.SLOPE_DISTANCE))
            assert not d.table.item(1, 2).flags() & Qt.ItemFlag.ItemIsEditable
            d.table.item(1, 3).setText("2")
            d._accept()
            wanted = (md.Variation("E", md.TABLE, table=((0.0, 2e4), (3.0, 1.5e4), (6.0, 1e4))),
                      md.Variation("cohesion", md.SLOPE_DISTANCE, None, 2.0))
            assert w.session.model.material(mat).variations == wanted
            d = self._dialog(w, mat)
            assert d.by_elevation["E"]["table"].rowCount() == 3
            # the row in the middle out: the last one goes up as it was
            d.by_elevation["E"]["table"].selectRow(1)
            d.by_elevation["E"]["remove"].click()
            d._accept()
            assert w.session.model.material(mat).variations[0].table == ((0.0, 2e4), (6.0, 1e4))
        finally:
            _close(w)
