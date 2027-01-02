# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.77 (spec 019, part D: T11 to T13; D17) — the cases of the coupling to
the pore water, with their meshes and steps fixed by their studies
(spec/completed/019-no-drenado-y-consolidacion/comprobaciones/
estudios_048_051.txt) and their tolerances written before measuring (T0b).

* **048** (VER-CON-01, Terzaghi): p/q along the axis within 1 % of q and U
  within 0.01 at Tv = 1e-4 ... 1; the undrained instant takes q, exact;
* **049** (VER-CON-02, Mandel): p/q at the centre at nine times and along
  the middle line at five, within 1 % of q; the instant, q/2;
* **050** (VER-CON-04, the thick cylinder): undrained, the curve of Hill
  within 2 % and the collapse 2 cu ln 2 bracketed by the last stage that
  converges (within 3 % below) and the first that does not; drained, the
  elastic stretch within 1 % and the collapse within 5 %; and the ramps of
  the ficha's rates as identities: the fast one gives the undrained curve
  and the slow one the drained, within 2 %;
* **051** (VER-CON-05, the undrained strip footing): the collapse
  (2 + pi) c' cos phi' bracketed within 5 % (the band of case 008 (b)).
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import json
import math
from dataclasses import replace
from pathlib import Path

import _cases_019 as cs
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.model import translate
import cilindro
import mandel
import terzaghi as tz

CASES = Path(__file__).resolve().parents[1] / "validacion" / "casos"


def _case(name: str) -> dict:
    return json.loads((CASES / name / "esperado.json").read_text(encoding="utf-8"))


def _mesh(case: dict) -> dict:
    return case["modelo"]["malla"]


class TestCase048:
    @registro.caso("048-consolidacion-terzaghi")
    def test_terzaghi(self):
        case = _case("048-consolidacion-terzaghi")
        mesh = _mesh(case)
        m = cs.column_048(mesh["arriba"], mesh["medio"], mesh["abajo"], mesh["pasos_por_fase"])
        r = cs.measure_048(m)
        assert r["instant"] < 1e-8
        for tv in tz.TIMES:
            assert r["p"][tv] <= case["tolerancia_relativa"], (tv, r["p"][tv])
            assert r["U"][tv] <= case["tolerancia_U"], (tv, r["U"][tv])


class TestCase049:
    @registro.caso("049-consolidacion-mandel")
    def test_mandel(self):
        case = _case("049-consolidacion-mandel")
        mesh = _mesh(case)
        m = cs.layer_049(mesh["h"], mesh["pasos_por_fase"], mesh["placa_espesor"],
                         mesh["placa_E"], mesh["junta_kn"])
        r = cs.measure_049(m)
        # the joint of the plate takes the effective q/2 and closes by it over its
        # kn, and that water is in the layer (v0.0.218): 3.7e-5 with the kn of the
        # case, a tenth with ten times it
        assert abs(r["instant"] - 0.5 * mandel.Q) < 1e-4
        stiff = cs.layer_049(mesh["h"], mesh["pasos_por_fase"], mesh["placa_espesor"],
                             mesh["placa_E"], 10.0 * mesh["junta_kn"])
        e = translate.to_engine(stiff)
        first = analysis.run(replace(e, stages=e.stages[:1]), RUST)[0]
        off = cs.excess_at(stiff, first, 0.0, 0.5) - 0.5 * mandel.Q
        assert 0.09 < off / (r["instant"] - 0.5 * mandel.Q) < 0.11
        tol = case["tolerancia_relativa"]
        assert max(r["centre"].values()) <= tol, r["centre"]
        assert max(r["line"].values()) <= tol, r["line"]
        # the effect of Mandel and Cryer: the centre above q/2 before it falls
        assert mandel.pressure(0.0, mandel.time_of(1e-2)) > 0.52


class TestCase050:
    def _mesh(self):
        return _mesh(_case("050-cilindro-grueso-consolidacion"))

    @registro.caso("050-cilindro-grueso-consolidacion")
    def test_undrained_against_hill(self):
        mesh = self._mesh()
        m = cs.cylinder_050(True, mesh["h"], steps=mesh["escalones"])
        r = cs.measure_050(m, True)
        for p, got, want in r["rows"]:
            assert abs(got / want - 1.0) <= 0.02, (p, got, want)
        last = r["rows"][-1][0]
        assert r["collapse"] * 0.97 <= last < r["collapse"] < r["failed"], (last, r["failed"])

    @registro.caso("050-cilindro-grueso-consolidacion")
    def test_drained(self):
        mesh = self._mesh()
        m = cs.cylinder_050(False, mesh["h"], steps=mesh["escalones"])
        r = cs.measure_050(m, False)
        first_yield = 2 * cilindro.C * math.sqrt(3.0) / 6.0      # 6 p = Y at r = a (nu' = 0)
        elastic = [(p, got, want) for p, got, want in r["rows"] if p < first_yield]
        assert elastic and all(abs(got / want - 1.0) <= 0.01 for _p, got, want in elastic)
        last = r["rows"][-1][0]
        assert 0.95 * r["collapse"] <= last < r["collapse"] < r["failed"] <= 1.05 * r["collapse"]

    def test_the_ramps_are_the_two_limits(self):
        mesh = self._mesh()
        scale = cilindro.A ** 2 / (0.01 * cilindro.E / 9.81)       # a^2 / cv (nu' = 0)
        for undrained, omega, values in ((True, 1e4, (0.2, 0.6, 0.9, 1.1, 1.16)),
                                         (False, 0.01, (0.2, 0.4, 0.6, 0.8, 0.95))):
            ramp = cs.cylinder_050(False, mesh["h"], values, mesh["escalones"],
                                   [v / omega * scale for v in values])
            still = cs.cylinder_050(undrained, mesh["h"], values, mesh["escalones"])
            a, b = cs.measure_050(ramp, undrained), cs.measure_050(still, undrained)
            assert a["failed"] is None and b["failed"] is None
            for (_p, x, _w), (_q, y, _v) in zip(a["rows"], b["rows"]):
                assert abs(x / y - 1.0) <= 0.02, (undrained, x, y)


class TestCase051:
    @registro.caso("051-zapata-no-drenada")
    def test_the_collapse(self):
        case = _case("051-zapata-no-drenada")
        mesh = _mesh(case)
        m = cs.footing_051(mesh["h_cerca"], mesh["h_bajo"], tuple(mesh["presiones"]),
                           mesh["escalones"])
        r = cs.measure_051(m)
        tol = case["tolerancia_relativa"]
        assert r["failed"] is not None
        assert (1 - tol) * r["collapse"] <= r["last"] < r["failed"] <= (1 + tol) * r["collapse"], r
