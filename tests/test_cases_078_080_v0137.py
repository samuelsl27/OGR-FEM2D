# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.137 (spec 030, part D, T10) — cases 078 to 080 through the program,
against their esperado.json, written before the program was measured (T0b):

* **078** (VER-THM-15): the free column in plane strain stretches
  (1 + nu) alpha dT (Zienkiewicz and Taylor 2000, Eq. 4.28): with nu = 0 the
  sheet's 0.00125 and 0.00375 m, with nu = 0.3 0.001625 and 0.004875 m; at
  every node, to the rounding;
* **079** (VER-THM-16): the liner and the soft column that expands as much,
  alpha dT y along the liner, 0.02 m at its top, with no force in the liner;
* **080**: the hollow cylinder with a steady heat flow against Timoshenko
  and Goodier, §135 and Eq. (247): u at the nodes and sigma_r, sigma_theta,
  sigma_z at the points, within the tolerances of the element of one
  dimension (comprobaciones/cilindro_hueco.txt), which the program matches.

And the models of the cases' folders are those built here.
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

from dataclasses import replace

import _case_078_080 as cs
from ogr_fem2d.model import ogr_file, translate


class TestCase078:
    @registro.caso("078-columna-que-se-dilata")
    def test_the_column(self):
        e = cs.case("078")
        tol = e["tolerancia_relativa"]
        for variant in ("A", "B"):
            got = cs.measure_078(variant)
            registro.mide(got)
            want = e["esperado"][variant]
            for k in (2, 3):
                assert got[f"fase{k}"]["error"] <= tol, (variant, got)
                assert abs(got[f"fase{k}"]["cabeza"] - want[f"duy_cabeza_fase{k}"]) \
                    <= tol * want[f"duy_cabeza_fase{k}"], (variant, got)


class TestCase079:
    @registro.caso("079-viga-que-se-dilata")
    def test_the_beam(self):
        e = cs.case("079")
        tol = e["tolerancia_relativa"]
        got = cs.measure_079()
        registro.mide(got)
        assert got["error"] <= tol and got["esfuerzos"] <= tol, got
        assert abs(got["cabeza"] - e["esperado"]["duy_cabeza_fase2"]) <= tol * 0.02, got


class TestCase080:
    @registro.caso("080-cilindro-hueco-termico")
    def test_the_hollow_cylinder(self):
        e = cs.case("080")
        tol, want = e["tolerancias"], e["esperado"]
        got = cs.measure_080()
        registro.mide(got)
        assert got["u"] <= tol["u"], got
        for key in ("sigma_r", "sigma_theta", "sigma_z"):
            assert got[key] <= tol["tensiones"], (key, got)
        # the program is the element of one dimension: the prototype's errors
        for key in ("u", "sigma_r", "sigma_theta", "sigma_z"):
            assert abs(got[key] - want["prototipo_16"][key]) <= 0.01 * want["prototipo_16"][key], \
                (key, got)
        assert got["w"] <= 1e-12
        for key in ("u_a", "u_b"):
            assert abs(got[key] - want[key]) <= tol["u"] * want["max_u"], (key, got)


class TestTheFiles:
    def test_the_files_are_the_models(self):
        for (k, name), build in cs.FILES.items():
            path = cs.file_path(k, name)
            assert path.exists(), path
            opened, built = ogr_file.read(path), translate.mesh(build())
            assert replace(opened, mesh=replace(opened.mesh, notes={})) == replace(
                built, mesh=replace(built.mesh, notes={})), (k, name)
