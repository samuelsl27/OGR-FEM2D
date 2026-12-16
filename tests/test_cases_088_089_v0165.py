# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.165 (spec 034, T12) — cases 088 and 089 through the program, against
their references with the tolerances written before (their esperado.json):

* **088** (VER-THM-07): the column of Bredehoeft and Papadopulos (Kurylyk et
  al. 2014, Eqs. 21-28) with the flow down, up and across, steady and (down
  and up) at 150 days;
* **089** (VER-THM-08, Kurylyk et al.'s benchmark 3): the front of the thaw
  with advection at 5, 10, 15 and 20 days against Lunardini (their Eq. 33)
  and against the prototype of one dimension;
* **the files** of the cases are their models.
"""
from __future__ import annotations

from dataclasses import replace

from validacion import registro  # spec 032, D9: what each case measures

import _case_088_089 as cs
from ogr_fem2d.model import ogr_file


class TestCase088:
    @registro.caso("088-columna-advectiva-bredehoeft")
    def test_the_column(self):
        e = cs.case("088")
        tol, want = e["tolerancias"], e["esperado"]
        for direction in ("abajo", "arriba", "horizontal"):
            got = cs.measure_088(direction)
            registro.mide(direction=direction, steady=got)
            assert abs(got["numero"] - want["peclet"]) < 1e-9 and got["convergio"]
            limit = tol["horizontal"] if direction == "horizontal" else tol["estacionario"]
            assert got["error"] <= limit, (direction, got)
            assert got["balance"] <= tol["balance_relativo"], (direction, got)
            if direction != "horizontal":
                assert abs(got["t_mitad"] - want["t_mitad"][direction]) <= tol["estacionario"]
                # the water up takes the heat away (it enters cold), down it brings it
                assert (got["advection"] > 0.0) == (direction == "abajo")
            assert got["peclet"] < 1.0
        for direction in ("abajo", "arriba"):
            got = cs.measure_088(direction, transient=True)
            registro.mide(direction=direction, transient=got)
            assert got["error"] <= tol["transitorio"], (direction, got)
            assert got["balance"] <= tol["balance_relativo"], (direction, got)


class TestCase089:
    @registro.caso("089-deshielo-con-adveccion-lunardini")
    def test_the_thaw(self):
        e = cs.case("089")
        tol, want = e["tolerancias"], e["esperado"]
        got = cs.measure_089()
        registro.mide(got)
        for d, stage in got["fases"].items():
            assert abs(stage["lunardini"] - want["lunardini"][d]) < 1e-6
            assert stage["convergio"], (d, stage)
            x = stage["lunardini"]
            assert abs(stage["latente"] - x) <= tol["latente_relativa"] * x, (d, stage)
            assert abs(stage["latente"] - want["prototipo_latente"][d]) <= tol["prototipo"]
            assert abs(stage["t0"] - x) <= tol["frente_t0"], (d, stage)
            assert abs(stage["t0"] - want["prototipo_t0"][d]) <= tol["prototipo"], (d, stage)
            assert stage["balance"] <= tol["balance_relativo"], (d, stage)


class TestTheFiles:
    def test_the_files_are_the_models(self):
        for (k, name), build in cs.FILES.items():
            path = cs.file_path(k, name)
            assert path.exists(), path
            opened, built = ogr_file.read(path), build()
            assert replace(opened, mesh=replace(opened.mesh, notes={})) == replace(
                built, mesh=replace(built.mesh, notes={})), (k, name)
