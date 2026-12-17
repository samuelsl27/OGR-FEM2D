# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.81 (spec 020, part D: T11 to T13; D18) — the cases of spec 020 with
their meshes fixed by their studies
(spec/completed/020-complementos-ssr/comprobaciones/estudios_052_056.txt) and
their tolerances written before measuring (T0b).

* **052** (VER-STR-25, Gibson): measured here, the settlement of the surface
  at x = 0 to 0.8 m within 1 % of the series of the layer (gibson.py);
* **053** to **056** (the strength reduction): measured in the bench
  (validacion/banco.py, their runner run_ssr_case), each variant from its
  file; here, that every file is the model its builder makes with the mesh
  of the case, that the bench runs them, and that the case says what was
  measured within its tolerance (the bench measures it again); 054 and 056
  say what they found instead (their «hallazgo», for the owner); a variant
  the owner accepted past the tolerance (054 a, 2026-12-12) passes up to its
  accepted error.
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

from dataclasses import replace

import _cases_020 as c20
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.model import ogr_file, translate


class TestCase052:
    @registro.caso("052-carga-en-faja-gibson")
    def test_gibson(self):
        case = c20.case(c20.GIBSON)
        mesh = case["modelo"]["malla"]
        m = c20.gibson_052(mesh["h_carga"], mesh["h_lejos"])
        o = analysis.run(translate.to_engine(m), RUST)[0]
        comp = case["comparaciones"][0]
        got = c20.settlement_052(m, o, comp["x"])
        registro.mide(got)
        for x, v, want in zip(comp["x"], got, comp["valores"]):
            assert abs(1e3 * v / want - 1.0) <= comp["tolerancia_relativa"], (x, 1e3 * v, want)


def _variants(name):
    return [v["id"] for v in c20.case(name).get("variantes") or []] or [None]


class TestTheBenchCases:
    def test_each_file_is_its_model(self):
        for name in c20.SSR_CASES:
            for variant in _variants(name):
                opened = ogr_file.read(c20.ssr_path(name, variant))
                built = c20.ssr_model(name, variant)
                assert replace(opened, mesh=replace(opened.mesh, notes={})) == replace(
                    built, mesh=replace(built.mesh, notes={})), (name, variant)

    def test_the_bench_runs_them(self):
        import test_bench_v0020
        banco = test_bench_v0020.banco
        cases = banco.bench_cases()
        for name in c20.SSR_CASES:
            assert name in cases and banco.RUNNERS[name] is banco.run_ssr_case, name

    def test_what_was_measured_is_within_the_tolerance(self):
        for name in c20.SSR_CASES:
            case = c20.case(name)
            if case.get("hallazgo"):
                # 054 and 056: what was found, said for the owner (rule 6), not judged here
                assert case["hallazgo"].strip(), name
                assert case.get("medido") or all("medido" in v for v in case["variantes"]), name
                continue
            tol = next(c for c in case["comparaciones"] if c["magnitud"] == "F")[
                "tolerancia_relativa"]
            for v in case.get("variantes") or [None]:
                want = case["valor_esperado"]["valor"] if v is None else v["F"]
                lo, hi = (case["medido"] if v is None else v["medido"])["intervalo"]
                bound = tol
                if v is not None and v.get("aceptado"):
                    # 054 a: accepted by the owner past the tolerance, up to its error
                    assert v["aceptado"]["por_que"].strip() and v["aceptado"]["fecha"], (name, v)
                    bound = v["aceptado"]["error_maximo"]
                assert abs(lo / want - 1.0) <= bound and abs(hi / want - 1.0) <= bound, (name, v)
