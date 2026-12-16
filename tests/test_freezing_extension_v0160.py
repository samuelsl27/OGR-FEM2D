# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.160 (spec 033, ampliación, D25-D29) — what Côté and Konrad (2005) brings,
in the engine, the model, the file and the window. Against:

* **the source at a point** (rule 8), typed from the page in
  ``tests/_freezing_033.py``: Côté and Konrad's frozen soil with the porosity
  n_f and the saturation S_rf of the 9 % expansion (Eqs. 17-22); Johansen's
  k_s of the quartz (Eq. 27); Anderson and Tice's unfrozen water (Eqs. 23-24)
  and its derivative;
* **identities**: without ice Côté and Konrad's is that of v0.0.159; Johansen's
  frozen soil keeps its n; the transient with Anderson and Tice conserves the
  energy; the file of version 31 is read without the new keys;
* **rule 7**: the quartz, the specific surface and the 9 % move the number; a
  value that would do nothing is refused.

Mutations (v0.0.160, by hand, each makes a test fail): (1) n_f with 1.09 for
0.09; (2) S_rf with theta for theta_u in its numerator; (3) the quartz
threshold at 0.5; (4) Anderson and Tice's exponent without S_s^-0.264; (5) the
slope of Anderson and Tice with the sign changed.
"""
from __future__ import annotations

import json
import math
import os
from dataclasses import replace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np  # noqa: E402

import _format  # noqa: E402
import _freezing_033 as ref  # noqa: E402
import test_freezing_model_v0157 as fm  # noqa: E402
import test_freezing_v0156 as fe  # noqa: E402
from ogr_fem2d.engine.reference import freezing as fz  # noqa: E402
from ogr_fem2d.engine.reference import thermal as th  # noqa: E402
from ogr_fem2d.model import ogr_file  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import thermal as mt  # noqa: E402

C = fz.Constants()
CK = dict(kappa_unfrozen=1.9, kappa_frozen=0.85, chi=0.75, eta=1.2)


class TestCoteKonradFrozen:
    def test_against_the_page(self):
        law = fz.Law(fz.COTE_KONRAD, 2.8, **CK)
        curve = fz.Curve(fz.TABLE, table=((-3.0, 0.15 / 0.42), (0.0, 1.0)))
        for s in (0.0, 0.1, 0.4, 0.7, 1.0):
            w = fz.Water(0.42, 0.42 * s, 1500.0, curve, law=law)
            for t in (20.0, -1.0, -5.0):
                f = float(w.fraction(t))
                exp = ref.cote_konrad_2005(2.8, 0.42, 0.42 * s, 0.42 * s * f, f < 1.0, 1.9, 0.85,
                                           0.75, 1.2)
                assert math.isclose(float(w.conductivity(t, C)), exp, rel_tol=1e-12), (s, t)

    def test_the_nine_per_cent_moves_the_number(self):
        """Saturated and all frozen: n_f = 1.09 n / (1 + 0.09 n), S_rf = 1."""
        law = fz.Law(fz.COTE_KONRAD, 2.8, **CK)
        w = fz.Water(0.42, 0.42, 1500.0, fz.Curve(fz.LINEAR, 0.0, -1.0), law=law)
        n_f = 1.09 * 0.42 / (1 + 0.09 * 0.42)
        assert math.isclose(float(w.conductivity(-5.0, C)), 2.8 ** (1 - n_f) * 2.24 ** n_f,
                            rel_tol=1e-12)
        assert abs(float(w.conductivity(-5.0, C)) - 2.8 ** 0.58 * 2.24 ** 0.42) > 1e-3

    def test_johansen_keeps_its_porosity(self):
        law = fz.Law(fz.JOHANSEN, 2.8)
        w = fz.Water(0.42, 0.42, 1500.0, fz.Curve(fz.LINEAR, 0.0, -1.0), law=law)
        assert math.isclose(float(w.conductivity(-5.0, C)), 2.8 ** 0.58 * 2.24 ** 0.42,
                            rel_tol=1e-12)


class TestTheQuartz:
    def test_johansens_particles(self):
        for q in (0.0, 0.1, 0.2, 0.21, 0.5, 0.74, 1.0):
            law = fz.Law(fz.JOHANSEN, quartz=q)
            assert math.isclose(law.particles, ref.quartz_particles(q), rel_tol=1e-15), q
        assert fz.Law(fz.JOHANSEN, quartz=1.0).particles == 7.7

    def test_one_of_the_two(self):
        assert fz.Law(fz.JOHANSEN, 3.0, quartz=0.5).problems()
        assert fz.Law(fz.JOHANSEN).problems()
        assert fz.Law(fz.JOHANSEN, quartz=1.5).problems()
        assert not fz.Law(fz.JOHANSEN, quartz=0.5).problems()


class TestAndersonTice:
    W = fz.Water(0.4, 0.3, 1600.0, fz.Curve(fz.ANDERSON_TICE, surface=50.0))

    def test_against_the_page(self):
        for t in (-0.5, -1.0, -3.0, -10.0):
            theta_u = ref.anderson_tice(t, 50.0, 1600.0)
            assert math.isclose(float(self.W.fraction(t)), min(1.0, theta_u / 0.3),
                                rel_tol=1e-12), t
        assert float(self.W.fraction(1.0)) == 1.0

    def test_it_falls_as_it_cools_and_its_slope(self):
        t = -np.geomspace(0.01, 20.0, 400)
        f = self.W.fraction(t)
        assert np.all(np.diff(f) <= 1e-15)                      # colder (t falls), less water
        h = 1e-7
        fd = (self.W.fraction(t + h) - self.W.fraction(t - h)) / (2 * h)
        away = np.abs(t - self.W.kink()) > 1e-4
        assert np.max(np.abs(fd - self.W.slope(t))[away]) < 1e-5

    def test_the_kink_is_where_it_starts_to_freeze(self):
        k = self.W.kink()
        assert k < 0.0 and float(self.W.fraction(k * 0.999)) == 1.0
        assert float(self.W.fraction(k * 1.001)) < 1.0
        assert np.any(np.isclose(self.W.candidates(), k))

    def test_its_rules(self):
        assert fz.Curve(fz.ANDERSON_TICE, liquidus=-0.1, surface=50.0).problems()
        assert fz.Curve(fz.ANDERSON_TICE).problems()
        assert any("dry density" in p for p in replace(self.W, dry_density=0.0).problems())

    def test_a_transient_conserves_the_energy(self):
        m, s = fe.column(60, 1.5, top=-8.0, bottom=3.0, capacity=2.0e6, water=self.W)
        r = th.transient(s, np.full(len(m.nodes), 3.0), 0.0, 5 * 86400.0, 10, 1.0, 1.0, True,
                         tolerance=1e-7)
        b = r.balance
        entered = b["fixed"] + b["convection"] + b["flux"] + b["source"]
        assert r.converged and b["latent"] < 0.0
        assert abs(b["stored"] - entered) < 1e-6 * abs(b["stored"])


class TestTheModel:
    WATER = replace(fm.WATER, curve="anderson_tice", solidus=None, residual=0.0, surface=40.0,
                    solid_conductivity=None, quartz=0.6)

    def test_rule_seven(self):
        bad = {"specific surface": replace(fm.WATER, surface=40.0),
               "quartz go with a law": replace(fm.WATER, law="", solid_conductivity=None,
                                               quartz=0.5, texture="coarse")}
        for words, w in bad.items():
            assert any(words in p for p in fm.problems(fm.column(w, mesh=False))), words
        assert not fm.problems(fm.column(self.WATER, mesh=False))

    def test_the_file_32_and_the_31(self):
        m = fm.column(self.WATER)
        text = ogr_file.dumps(m)
        back = ogr_file.from_dict(json.loads(text))
        assert back == m and ogr_file.dumps(back) == text
        d = json.loads(text)
        assert d["format_version"] == 34 == ogr_file.FORMAT_VERSION
        assert d["materials"][0]["thermal"]["freezing"]["quartz"] == 0.6
        old = _format.without_32(json.loads(ogr_file.dumps(fm.column())))
        old["format_version"] = 31
        assert ogr_file.from_dict(old).materials[0].thermal.freezing.quartz is None

    def test_the_quartz_and_the_surface_move_the_number(self):
        t0 = list(mt.stages(fm.column(self.WATER)))[0].temperature
        for kw in (dict(quartz=0.2), dict(surface=80.0)):
            t1 = list(mt.stages(fm.column(replace(self.WATER, **kw))))[0].temperature
            assert np.max(np.abs(t1 - t0)) > 1e-3, kw


class TestTheDialog:
    def test_anderson_tice_and_the_quartz(self):
        from PySide6.QtWidgets import QApplication
        import test_gui_thermal_v0132 as gt
        QApplication.instance() or QApplication([])
        with gt._Open(fm.column()) as o:
            dlg = o.w.thermal_property_dialog("m")
            dlg.combos["curve"].setCurrentIndex(dlg.combos["curve"].findData("anderson_tice"))
            assert dlg.boxes["surface"].isEnabled() and not dlg.boxes["liquidus"].isEnabled()
            dlg.boxes["surface"].setText("40")
            dlg.boxes["solid_conductivity"].setText("")
            dlg.boxes["quartz"].setText("0.6")
            dlg._accept()
            assert dlg.error.text() == "", dlg.error.text()
            w = o.model.materials[0].thermal.freezing
            assert (w.curve, w.surface, w.quartz, w.solid_conductivity, w.solidus) == (
                "anderson_tice", 40.0, 0.6, None, None)
