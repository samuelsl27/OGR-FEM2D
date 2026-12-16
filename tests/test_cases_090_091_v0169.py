# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.169 (spec 035, T13) — cases 090 and 091 through the program, against
their references with the tolerances written before (their esperado.json):

* **090**: the column of two layers with a joint that insulates, against the
  resistances in series (Fourier and the contact law of Zienkiewicz and
  Taylor 2000, Eq. 7.7b): with a conductance, perfect and without it, steady;
  with the conductance, the transient at 30 days against the converged
  reference of one dimension;
* **091**: the steady column under the surface energy balance of Saito and
  Šimůnek (2009) with the solar radiation of the FAO-56, against the root of
  its equation (Richardson and neutral);
* **the files** of the cases are their models.
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from validacion import registro  # spec 032, D9: what each case measures

import _case_090_091 as cs
from ogr_fem2d.model import ogr_file


class TestCase090:
    @registro.caso("090-columna-con-junta-que-aisla")
    def test_the_column(self):
        e = cs.case("090")
        tol, want = e["tolerancias"], e["esperado"]
        for variant in ("conductancia", "perfecto", "sin_junta"):
            got = cs.measure_090(variant)
            registro.mide(variant=variant, error=got["error"], flux=got["error_flujo"],
                          lower=got["cara_inferior"], upper=got["cara_superior"])
            assert got["convergio"]
            assert got["error"] <= tol["estacionario"], (variant, got["error"])
            assert got["error_flujo"] <= tol["flujo"], (variant, got["error_flujo"])
            assert got["balance_relativo"] <= tol["balance_relativo"], variant
            w = want[variant]
            if variant == "sin_junta":
                assert abs(got["cara_inferior"] - w["cara"]) <= tol["estacionario"]
            else:
                assert abs(got["cara_inferior"] - w["cara_inferior"]) <= tol["estacionario"]
                assert abs(got["cara_superior"] - w["cara_superior"]) <= tol["estacionario"]
            assert abs(got["q"] - w["q"]) <= 1e-9

    @registro.caso("090-columna-con-junta-que-aisla")
    def test_the_transient(self):
        e = cs.case("090")
        got = cs.measure_090("transitorio")
        want = e["esperado"]["transitorio_30_dias"]["T"]
        err = np.abs(np.asarray(got["transitorio"]) - want)
        registro.mide(transient=got["transitorio"], error=float(err.max()),
                      balance=got["balance_relativo"])
        assert got["convergio"]
        assert err.max() <= e["tolerancias"]["transitorio"], (got["transitorio"], err)
        assert got["balance_relativo"] <= e["tolerancias"]["balance_relativo"]


class TestCase091:
    @registro.caso("091-columna-con-balance-superficial")
    def test_the_column(self):
        e = cs.case("091")
        tol, want = e["tolerancias"], e["esperado"]
        for stab in ("richardson", "neutral"):
            got = cs.measure_091(stab)
            registro.mide(stability=stab, ts=[float(v) for v in got["Ts"]], g=got["G"],
                          passes=got["pasadas"])
            assert got["convergio"], stab
            assert np.max(np.abs(got["Ts"] - want[stab]["Ts"])) <= tol["superficie"], (stab, got)
            assert abs(got["G"] - want[stab]["G"]) <= tol["flujo"], (stab, got["G"])
            assert got["balance"] <= tol["balance"], (stab, got["balance"])
            assert got["notas"]["climates"]["verano"]["stability"] == stab


class TestTheFiles:
    def test_the_files_are_the_models(self):
        for (k, name), build in cs.FILES.items():
            path = cs.file_path(k, name)
            assert path.exists(), path
            opened, built = ogr_file.read(path), build()
            # the notes of the mesh are rounded on the way (the tutorials, v0.0.161)
            assert replace(opened, mesh=replace(opened.mesh, notes={})) == replace(
                built, mesh=replace(built.mesh, notes={})), (k, name)
