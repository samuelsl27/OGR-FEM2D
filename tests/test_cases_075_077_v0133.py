# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.133 (spec 029, part D, T10) — cases 075 to 077 through the program,
against the tolerances written before measuring (their caso.md and
esperado.json; spec 029, D23):

* **075** (VER-THM-01): the plate; A, eight linear triangles, the centre
  200 C to the rounding (by superposition, and the star of five points);
  B, six-node triangles 20 x 20, the series at seven points within 0.5 C;
* **076** (VER-THM-03): the bar with a flux at its end, the profile at t = 1
  within 0.5 % of T(0, 1) (Jaeger, Cook and Zimmerman 2007, Eq. 7.144, for
  the flux);
* **077** (VER-THM-04): the convective surface, its history from 600 s
  within 0.25 C and at one day within 0.05 C.

And the model files of each case's folder are the models of
``tests/_case_075_077.py``, meshed (they open in the program).
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

from dataclasses import replace

import _case_075_077 as cs
from ogr_fem2d.model import ogr_file, translate


def _expected(k):
    return cs.case(k)


class TestCase075:
    @registro.caso("075-placa-cuadrada-estacionaria")
    def test_eight_triangles(self):
        got = cs.measure_075("A")
        registro.mide(got)
        e = _expected("075")
        assert (got["elementos"], got["nudos"]) == (8, 9)
        assert abs(got["centro"] - e["esperado"]["centro"]) <= e["tolerancias"]["A_centro"]

    @registro.caso("075-placa-cuadrada-estacionaria")
    def test_the_fine_mesh(self):
        got = cs.measure_075("B")
        registro.mide(got)
        e = _expected("075")
        assert got["elementos"] == 800
        assert max(got["error"]) <= e["tolerancias"]["B_puntos"], got["error"]


class TestCase076:
    @registro.caso("076-barra-con-flujo-en-el-extremo")
    def test_the_profile(self):
        got = cs.measure_076()
        registro.mide(got)
        e = _expected("076")
        assert got["elementos"] == 400
        assert got["error"] <= e["tolerancias"]["perfil"], got
        assert abs(got["balance"]["stored"] - 1.0) < 1e-9


class TestCase077:
    @registro.caso("077-superficie-convectiva")
    def test_the_history_of_the_surface(self):
        got = cs.measure_077()
        registro.mide(got)
        e = _expected("077")
        assert got["pasos"] == 200 and got["elementos"] == 87
        assert got["error_desde_600"] <= e["tolerancias"]["historia_desde_600_s"], got
        assert got["error_dia"] <= e["tolerancias"]["un_dia"], got


class TestTheFiles:
    def test_the_files_are_the_models(self):
        for (k, name), build in cs.FILES.items():
            path = cs.file_path(k, name)
            assert path.exists(), path
            opened, built = ogr_file.read(path), translate.mesh(build())
            assert replace(opened, mesh=replace(opened.mesh, notes={})) == replace(
                built, mesh=replace(built.mesh, notes={})), (k, name)
