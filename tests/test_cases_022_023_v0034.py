# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.34 (spec 010, T14 and T15; D15, D16) — the slopes with water, 022 (the
submerged slope of Duncan, Wright and Brandon, two heights of water) and
023 (Arai and Tagyo's ex. 3), by strength reduction, with the mesh their
study gave and in the bench (validacion/banco.py, ``run_ssr_case``),
through their files. The cases are measured in the bench; here, what is
cheap.

Invariants protected:

* **the mesh is the finest of family A** (the owner's decision for the
  slopes of spec 009): in the study's own table (spec 010,
  comprobaciones/estudios_2026-12-06/0NN_estudio.json) it is the smallest h
  of A, its interval is within the tolerance with the reason found, F does
  not grow when refining in either family, and the mesh of B nearest in
  size is within half the tolerance;
* **022: the two heights of water give the same interval at every mesh**
  (identity 3 of D16: the water over the crest does not change the
  effective stresses); its domain stays that of the ficha, because the
  foundation of 30 ft changes F by less than 0.5 % (022_dominio_30ft.json);
* **the file of each case is its model**: the builder with the case's
  mesh, meshed; read and written again the same bytes; built again the
  same model (the notes of the mesh, to rounding); with its water: one
  water table taken by the material in its stage, gamma_w the case's;
* **the bench measures them** with their runner, on a coarse mesh the
  checks of the program's own search, and in 022 the identity of the
  variants (which fails if their intervals differ); and **says, without
  judging**, the factor of OGR Slip2D on the same model (022: one per
  variant) and in 023 the quotient with its dry twin, 021.
"""
from __future__ import annotations

import json
import math
from dataclasses import replace
from pathlib import Path

import _cases_model as cm
import _format
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.model import model as md
from ogr_fem2d.model import ogr_file, translate

STUDIES = (Path(__file__).resolve().parents[1] / "spec" / "completed"
           / "010-presiones-hidrostaticas" / "comprobaciones" / "estudios_2026-12-06")
SUBMERGED, ARAI_3 = cm.WET_SLOPES


def _bench():
    import test_bench_v0020
    return test_bench_v0020.banco


def _rows(name, suffix="estudio"):
    return json.loads((STUDIES / f"{name[:3]}_{suffix}.json").read_text(encoding="utf-8"))


def _variants(name):
    return [v["id"] for v in cm.case(name).get("variantes") or []] or [None]


class TestTheMeshIsTheFinestOfA:
    def test_the_case_says_it(self):
        for name in cm.WET_SLOPES:
            c = cm.case(name)
            mesh = c["modelo"]["malla"]
            a_hs = [r["h"] for r in _rows(name) if r["family"] == "A"]
            assert c["se_corre_en"] == "banco" and c["por_que_en_el_banco"].strip(), name
            assert (mesh["familia"], mesh["h"]) == ("A", min(a_hs)) and mesh["estudio"], name

    def test_the_study(self):
        for name in cm.WET_SLOPES:
            c, rows = cm.case(name), _rows(name)
            tol, h = c["tolerancia_relativa"], c["modelo"]["malla"]["h"]
            for v in _variants(name):
                mine = [r for r in rows if r["variant"] == v]
                (case_row,) = [r for r in mine if (r["family"], r["h"]) == ("A", h)]
                assert all(abs(e) <= tol for e in case_row["errors"]), (name, v)
                assert case_row["reason"] == "found", (name, v)
                for fam in ("A", "B"):
                    f = [r["factor"] for r in sorted(mine, key=lambda r: -r["h"])
                         if r["family"] == fam]
                    assert len(f) >= 2 and all(b <= a for a, b in zip(f, f[1:])), (name, fam, f)
                b = min((r for r in mine if r["family"] == "B"),
                        key=lambda r: abs(math.log(r["h"] / h)))
                assert abs(b["factor"] / case_row["factor"] - 1.0) <= 0.5 * tol, (name, b)

    def test_022_the_heights_of_water_give_one_interval(self):
        rows = _rows(SUBMERGED)
        by = {}
        for r in rows:
            by.setdefault((r["family"], r["h"]), {})[r["variant"]] = tuple(r["interval"])
        assert len(by) == 5
        for key, intervals in by.items():
            assert set(intervals) == {"a", "b"} and intervals["a"] == intervals["b"], key

    def test_022_keeps_its_domain_and_its_settings_do_not_move_it(self):
        (here,) = [r for r in _rows(SUBMERGED) if (r["family"], r["h"], r["variant"]) == (
            "A", cm.case(SUBMERGED)["modelo"]["malla"]["h"], "a")]
        (deep,) = _rows(SUBMERGED, "dominio_30ft")
        assert deep["deeper"] == 4.572 and deep["h"] == here["h"] and deep["reason"] == "found"
        assert deep["elements"] > here["elements"]
        assert abs(deep["factor"] / here["factor"] - 1.0) <= 0.005
        assert cm.case(SUBMERGED)["modelo"]["geometria"]["contorno"][0] == [0.0, 0.0]
        for suffix in ("sensibilidad_200it", "sensibilidad_8part"):
            (r,) = _rows(SUBMERGED, suffix)
            assert (r["iterations"], r["cuts"]) in ((200, 4), (50, 8)), suffix
            assert r["interval"] == here["interval"], suffix


class TestTheFiles:
    def test_each_case_is_its_model(self):
        from test_validation_cases_v009 import _close
        for name in cm.WET_SLOPES:
            for v in _variants(name):
                opened = ogr_file.read(cm.ssr_path(name, v))
                assert translate.source_of(opened) == opened.mesh.source, (name, v)
                assert opened.mesh_settings.size == cm.case(name)["modelo"]["malla"]["h"]
                built = cm.ssr_model(name, v)
                assert replace(opened, mesh=replace(opened.mesh, notes={})) == replace(
                    built, mesh=replace(built.mesh, notes={})), (name, v)
                _close(opened.mesh.notes, built.mesh.notes, name)

    def test_their_water(self):
        for name in cm.WET_SLOPES:
            water = cm.case(name)["modelo"]["agua"]
            for v in _variants(name):
                m = ogr_file.read(cm.ssr_path(name, v))
                (s,) = m.water_surfaces
                (mat,) = m.materials
                assert s.kind == md.WATER_TABLE and m.water.gamma_w == water["gamma_w"]
                assert (mat.pore_pressure, mat.water_surfaces, mat.hu) == (
                    md.WATER_TABLE, (s.id,), 1.0)
                assert not mat.use_sat_unit_weight and mat.initial_loading == md.BODY_FORCE
                if v is not None:
                    level = next(x["nivel"] for x in cm.case(name)["variantes"] if x["id"] == v)
                    assert {y for _x, y in s.vertices} == {level}, (name, v)
                else:
                    assert [list(p) for p in s.vertices] == water["nivel"]

    def test_read_and_written_again_the_same_bytes(self):
        def body(text):
            return [line for line in text.splitlines() if not line.startswith('  "written_by": ')]

        for name in cm.WET_SLOPES:
            for v in _variants(name):
                path = cm.ssr_path(name, v)
                # written by the v0.0.34 in version 5; version 6 (spec 011, H1) adds the
                # regularized path to the solver
                again = body(ogr_file.dumps(ogr_file.read(path)))
                assert _format.lines_as_version_5(again) == body(
                    path.read_bytes().decode("utf-8")), (name, v)


class _Result:
    factor, interval, reason = 1.0, (1.0, 1.002), "found"


class TestTheBench:
    def test_they_are_bench_cases_with_their_runner(self):
        banco = _bench()
        cases = banco.bench_cases()
        for name in cm.WET_SLOPES:
            assert name in cases and banco.RUNNERS[name] is banco.run_ssr_case, name

    def test_slip2d_and_the_quotient_are_said_and_not_judged(self):
        banco = _bench()
        case = cm.case(SUBMERGED)
        (c,) = [x for x in case["comparaciones"] if x["magnitud"] == "F_slip2d"]
        assert c["version"]
        for v in ("a", "b"):
            lines = banco.noted(case, _Result, v)
            assert len(lines) == 2, lines
            for line, value in zip(lines, c["valores"][v].values()):
                assert f"{100 * (1.0 / value - 1.0):+.2f} %" in line, (v, line)
        case = cm.case(ARAI_3)
        lines = banco.noted(case, _Result)
        (q,) = [x for x in case["comparaciones"] if x["magnitud"] == "cociente_con_el_021"]
        assert len(lines) == 3 and f"F / F_021 = {1.0 / q['valores']['F_021']:.4f}" in lines[2]

    def test_the_identity_of_the_variants(self):
        banco = _bench()
        case = cm.case(SUBMERGED)
        (same,) = banco.variant_identity_checks(case, {"a": (1.5, 1.6), "b": (1.5, 1.6)})
        assert same.met and "el mismo intervalo" in same.text
        (other,) = banco.variant_identity_checks(case, {"a": (1.5, 1.6), "b": (1.5, 1.7)})
        assert not other.met and "regla 6" in other.text
        (missing,) = banco.variant_identity_checks(case, {"a": (1.5, 1.6), "b": (None, 1.6)})
        assert not missing.met
        assert banco.variant_identity_checks(cm.case(ARAI_3), {None: (1.0, 1.1)}) == []

    def test_on_a_coarse_mesh(self):
        banco = _bench()
        for name, h in ((SUBMERGED, 1.8288), (ARAI_3, 4.0)):
            case = cm.case(name)
            models, results = {}, {}
            for v in _variants(name):
                m = cm.model_wet_slope(name, v, h)
                m = translate.mesh(replace(m, ssr=replace(m.ssr, tolerance=0.05),
                                           solver=replace(m.solver, cpu_percent=1, steps=5)))
                ins = translate.ssr_input(m)
                results[v] = sr.run(translate.to_engine(m), ins.stage, ins.settings,
                                    ins.reduce, ins.elastic, RUST).result
                models[v] = m
            said = []
            checks = banco.run_ssr_case(case, models, said.append)
            names = [c.name for c in checks]
            if name == SUBMERGED:
                assert names == ["a: F", "a: razon", "b: F", "b: razon", "identidad_variantes"]
                assert checks[-1].met                # the same interval, coarse too
                assert results["a"].interval == results["b"].interval
            else:
                assert names == ["F", "razon"]
            expected = []
            for v in _variants(name):
                variant = None if v is None else next(
                    x for x in case["variantes"] if x["id"] == v)
                expected += [c.text for c in banco.ssr_checks(case, variant, results[v])]
            assert [c.text for c in checks if c.name != "identidad_variantes"] == expected
            noted = [line for v in _variants(name) for line in banco.noted(case, results[v], v)]
            assert [x for x in said if "sin criterio" in x] == noted
