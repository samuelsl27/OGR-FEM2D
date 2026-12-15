# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.128 (spec 028, T15; D26) — cases 070 to 074, the dynamic analysis of
the whole program against the closed forms (validacion/casos/070 to 074,
caso.md; the closed forms in tests/_dynamics_028.py; the models in
tests/_case_070_074.py). Each model is built as an engineer would, meshed by
the mapped mesh with the divisions of its case (rule 9), calculated into its
results file and its histories read as the window reads them. The
tolerances are the cases', written before measuring (T0b) from a prototype
of one dimension that does not use the program.

* **070**, the column that falls under its weight: the period (between the
  minima) and the lowest point of its top, and its whole history;
* **071**, the bar with an initial velocity: the plateau and the period at
  0.5 m from the support, and the root mean square of the error;
* **072**, the element on springs: the history of its centre in the three
  variants (no damping, dampers at the vertices, Rayleigh with the mass);
* **073**, the shear wave in a column: the arrival at mid height and the
  levels between the fronts, with the top fixed (A) and absorbing (B);
* **074**, the blast in a spherical cavity: the root mean square and the
  largest error of the three histories.

Measured on 2026-12-15 (v0.0.128, the compiled engine): 070, the period at
0.022 %, the lowest at 0.015 %, the history at 0.12 % of the lowest; 071,
the plateau at 0.001 %, the period at 0.12 %, the r.m.s. at 3.1 % (the
largest, 22 %, at the fronts: noted, not compared); 072, 3.9e-5, 3.5e-5 and
3.5e-5; 073, the arrival at 0.14 %, the levels within 0.08 % of U in A and
0.03 % in B; 074, the r.m.s. at 0.24, 0.29 and 0.83 % and the largest at
1.2, 1.5 and 3.8 %. About 2 min, 074 most of it.

Mutations (v0.0.128, by a script): the mass of the ground from its weight
with g = 1; the absorbing boundary without its shear dashpot; the initial
velocity left out. Each one makes the test fail.
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import math
from dataclasses import replace

import _case_070_074 as c
import _dynamics_028 as ref
from ogr_fem2d.model import ogr_file, translate


def _close(got: float, want: float, tol: float) -> bool:
    return abs(got - want) <= tol * abs(want)


class TestTheModelFiles:
    def test_each_file_is_its_model(self):
        for (k, name), build in c.FILES.items():
            opened = ogr_file.read(c.file_path(k, name))
            built = translate.mesh(build())
            assert replace(opened, mesh=replace(opened.mesh, notes={})) == replace(
                built, mesh=replace(built.mesh, notes={})), (k, name)

    def test_the_mesh_of_each_case(self):
        """Rule 9: the element and the divisions of each esperado.json."""
        sizes = {"070": 2 * 1 * 10, "071": 2 * 42 * 2, "072": 1, "073": 2 * 4 * 40,
                 "074": 2 * 90 * 24}
        npe = {"070": 6, "071": 6, "072": 4, "073": 6, "074": 6}
        for (k, name), build in c.FILES.items():
            m = translate.mesh(build())
            assert len(m.mesh.elements) == sizes[k], (k, name, len(m.mesh.elements))
            assert all(len(e) == npe[k] for e in m.mesh.elements), (k, name)


class TestCase070:
    @registro.caso("070-columna-que-cae-por-su-peso")
    def test_the_column_that_falls(self):
        case = c.case("070")
        e, tol = case["esperado"], case["tolerancias"]
        assert _close(e["periodo"], 4 * ref.COLUMN["L"] / ref.COLUMN["c"], 1e-12)
        got = c.measure_070()
        registro.mide(got)
        assert _close(got["periodo"], e["periodo"], tol["periodo"]), got
        assert _close(got["minimo"], e["minimo"], tol["minimo"]), got
        assert got["historia"] <= tol["historia"], got


class TestCase071:
    @registro.caso("071-barra-con-velocidad-inicial")
    def test_the_bar_with_an_initial_velocity(self):
        case = c.case("071")
        e, tol = case["esperado"], case["tolerancias"]
        got = c.measure_071()
        registro.mide(got)
        assert _close(got["meseta"], e["meseta"], tol["meseta"]), got
        assert _close(got["periodo"], e["periodo"], tol["periodo"]), got
        assert got["media_cuadratica"] <= tol["media_cuadratica"], got


class TestCase072:
    @registro.caso("072-elemento-sobre-muelles")
    def test_the_three_variants(self):
        case = c.case("072")
        e, tol = case["esperado"], case["tolerancias"]["historia"]
        largest = {"A": e["mayor_sin"], "B": e["mayor_con"], "C": e["mayor_con"]}
        for variant in "ABC":
            got = c.measure_072(variant)
            registro.mide(got)
            assert got["historia"] <= tol, (variant, got)
            assert _close(got["mayor"], largest[variant], tol), (variant, got)


class TestCase073:
    @registro.caso("073-onda-de-corte-en-una-columna")
    def test_the_wave_with_the_top_fixed_and_absorbing(self):
        case = c.case("073")
        e, tol = case["esperado"], case["tolerancias"]
        u = case["modelo"]["U"]
        for variant in "AB":
            got = c.measure_073(variant)
            registro.mide(got)
            assert _close(got["llegada"], e["llegada"], tol["llegada"]), (variant, got)
            for level, want in zip(got["niveles"], e["niveles_" + variant]):
                assert abs(level - want / u) <= tol["niveles"], (variant, got)


class TestCase074:
    @registro.caso("074-voladura-en-cavidad-esferica")
    def test_the_blast_in_a_spherical_cavity(self):
        case = c.case("074")
        tol = case["tolerancias"]
        for r, peak in zip(case["modelo"]["puntos"], case["esperado"]["picos"]):
            exact = max(abs(ref.blast(r, t)) for t in (k * 1e-5 for k in range(4001)))
            assert _close(exact, peak, 1e-3), (r, exact, peak)
        got = c.measure_074()
        registro.mide(got)
        assert max(got["media_cuadratica"]) <= tol["media_cuadratica"], got
        assert max(got["maximo"]) <= tol["maximo"], got
        assert not any(math.isnan(x) for x in got["picos"])
