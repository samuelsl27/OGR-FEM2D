# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.159 (spec 033, part D, T13) — cases 084 to 086 through the program,
against their esperado.json, written before the program was measured (T1b):

* **084** (VER-THM-05): the thawing of a column of water against Neumann
  (Tubini et al. 2021, ap. E, errata corrected), the temperatures of the top
  3 m and the front at 10, 50 and 100 days, within the tolerances of the
  prototype of one dimension (comprobaciones/cambio_de_fase.txt), which the
  program matches;
* **085**: Lunardini's three zones (Tubini et al. 2021, ap. F, deduced again),
  the solidus -0.1, -1 and -4 C, with steps of an hour;
* **086** (VER-THM-11): Côté and Konrad's conductivity of the sand and the
  clay of the sheet against S_r, unfrozen and frozen, to the rounding.

And the models of the cases' folders are those built here.
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

from dataclasses import replace

import _case_084_086 as cs
from ogr_fem2d.model import ogr_file, translate



class TestCase084:
    @registro.caso("084-deshielo-neumann")
    def test_the_thawing(self):
        e = cs.case("084")
        tol, want = e["tolerancias"], e["esperado"]
        got = cs.measure_084()
        registro.mide(got)
        assert abs(got["lambda"] - want["lambda"]) < 1e-10
        for d, stage in got["fases"].items():
            assert stage["convergio"] and stage["latente"] > 0.0, (d, stage)
            assert stage["error_t"] <= tol["temperatura"], (d, stage)
            assert stage["error_frente"] <= tol["frente"], (d, stage)
            assert abs(stage["t_3m"] - want["t_3m"][d]) <= tol["temperatura"], (d, stage)
        # the program is the prototype of one dimension
        assert abs(got["error_t"] - want["prototipo_400_10"]["temperatura"]) <= tol["prototipo"]


class TestCase085:
    @registro.caso("085-tres-zonas-lunardini")
    def test_the_three_zones(self):
        e = cs.case("085")
        for solidus in e["modelo"]["solidus"]:
            key = f"{solidus:.1f}"
            tol, want = e["tolerancias"][key], e["esperado"][key]
            got = cs.measure_085(solidus)
            registro.mide(solidus=solidus, **got)
            assert got["convergio"], (solidus, got)
            assert abs(got["psi"] - want["psi"]) < 5e-5 and abs(got["gamma"] - want["gamma"]) \
                < 5e-5, (solidus, got)
            assert got["error_t"] <= tol["temperatura"], (solidus, got)
            assert got["error_frente"] <= tol["frente"], (solidus, got)
            rel = e["tolerancias"]["prototipo_relativa"]
            assert abs(got["error_t"] - want["prototipo"]["temperatura"]) \
                <= rel * want["prototipo"]["temperatura"] + 1e-4, (solidus, got)


class TestCase086:
    @registro.caso("086-conductividad-cote-konrad")
    def test_the_conductivity(self):
        e = cs.case("086")
        tol = e["tolerancia_relativa"]
        for soil in ("arena_fairbanks", "arcilla_healy"):
            got = cs.measure_086(soil)
            registro.mide(soil=soil, **got)
            for state in ("sin_helar", "helado"):
                for a, b in zip(got[state], e["esperado"][soil][state]):
                    assert abs(a - b) <= tol * abs(b), (soil, state, a, b)


class TestTheFiles:
    def test_the_files_are_the_models(self):
        for (k, name), build in cs.FILES.items():
            path = cs.file_path(k, name)
            assert path.exists(), path
            opened, built = ogr_file.read(path), translate.mesh(build())
            assert replace(opened, mesh=replace(opened.mesh, notes={})) == replace(
                built, mesh=replace(built.mesh, notes={})), (k, name)
