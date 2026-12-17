# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.30 (spec 009, T21 and T22; D16) — the slopes 018 to 021 by strength
reduction, with the mesh their study gave and in the bench
(validacion/banco.py, ``run_ssr_case``), through their modelo.ogrfem2d. The
cases are measured in the bench; here, what is cheap.

Invariants protected:

* **the mesh is the finest of family A** (the owner's decision of
  2026-12-06, in place of the coarsest that meets: there F still fell when
  refining, and in 018 and 021 the coarse mesh brought F towards the
  reference of limit equilibrium): in the study's own table (spec 009,
  comprobaciones/estudios_2026-12-05/0NN_estudio.json) it is the smallest h
  of A, its interval is within the tolerance with the reason found, F does
  not grow when refining in either family, and the mesh of B nearest in
  size is within half the tolerance;
* **018 keeps the domain of its figure**: with a crest and a toe of 4 H, F
  changes by less than the 0.5 % its «estudios.dominio» allows
  (018_dominio_4H.json);
* **the file of each case is its model**: the builder with the case's mesh,
  meshed; read and written again the same bytes; built again the same model
  (the notes of the mesh, to rounding);
* **the bench measures them** with their runner, on a coarse mesh the
  checks of the program's own search; and **says, without judging**, the
  factor of OGR Slip2D on the same geometry in 020 and 021 (their
  «F_slip2d», with the version that gave it), and nothing in 018 and 019.

Mutation (v0.0.30, by hand on validacion/banco.py): the comparison of
Slip2D said from the upper end. It makes a test fail.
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
from ogr_fem2d.model import ogr_file, translate

STUDIES = (Path(__file__).resolve().parents[1] / "spec" / "completed"
           / "009-reduccion-de-resistencia" / "comprobaciones" / "estudios_2026-12-05")
SLIP2D = cm.SLOPES[2:]


def _bench():
    import test_bench_v0020
    return test_bench_v0020.banco


def _rows(name, suffix="estudio"):
    return json.loads((STUDIES / f"{name[:3]}_{suffix}.json").read_text(encoding="utf-8"))


class TestTheMeshIsTheFinestOfA:
    def test_the_case_says_it(self):
        for name in cm.SLOPES:
            c = cm.case(name)
            mesh = c["modelo"]["malla"]
            a_hs = [r["h"] for r in _rows(name) if r["family"] == "A"]
            assert c["se_corre_en"] == "banco" and c["por_que_en_el_banco"].strip(), name
            assert (mesh["familia"], mesh["h"]) == ("A", min(a_hs)) and mesh["estudio"], name
            assert c["modelo"]["archivo"] == "modelo.ogrfem2d", name

    def test_the_study(self):
        for name in cm.SLOPES:
            c, rows = cm.case(name), _rows(name)
            tol, h = c["tolerancia_relativa"], c["modelo"]["malla"]["h"]
            (case_row,) = [r for r in rows if (r["family"], r["h"]) == ("A", h)]
            assert all(abs(e) <= tol for e in case_row["errors"]), name
            assert case_row["reason"] == "found", name
            for fam in ("A", "B"):
                f = [r["factor"] for r in sorted(rows, key=lambda r: -r["h"])
                     if r["family"] == fam]
                assert all(b <= a for a, b in zip(f, f[1:])), (name, fam, f)
            b = min((r for r in rows if r["family"] == "B"),
                    key=lambda r: abs(math.log(r["h"] / h)))
            assert abs(b["factor"] / case_row["factor"] - 1.0) <= 0.5 * tol, (name, b)

    def test_018_keeps_its_domain(self):
        name = cm.SLOPES[0]
        (wide,) = _rows(name, "dominio_4H")
        (here,) = [r for r in _rows(name) if (r["family"], r["h"]) == (
            "A", cm.case(name)["modelo"]["malla"]["h"])]
        assert wide["wide"] and wide["h"] == here["h"] and wide["reason"] == "found"
        assert abs(wide["factor"] / here["factor"] - 1.0) <= 0.005
        assert cm.case(name)["modelo"]["geometria"]["contorno"][1] == [60.0, 0.0]


class TestTheFiles:
    def test_each_case_is_its_model(self):
        from test_validation_cases_v009 import _close
        for name in cm.SLOPES:
            opened = ogr_file.read(cm.ssr_path(name))
            assert translate.source_of(opened) == opened.mesh.source, name
            assert opened.mesh_settings.size == cm.case(name)["modelo"]["malla"]["h"], name
            built = cm.ssr_model(name)
            assert replace(opened, mesh=replace(opened.mesh, notes={})) == replace(
                built, mesh=replace(built.mesh, notes={})), name
            _close(opened.mesh.notes, built.mesh.notes, name)

    def test_read_and_written_again_the_same_bytes(self):
        def body(text):
            return [line for line in text.splitlines() if not line.startswith('  "written_by": ')]

        for name in cm.SLOPES:
            path = cm.ssr_path(name)
            written = path.read_bytes().decode("utf-8")
            # written by the v0.0.30 in version 4; version 5 (spec 010, D3) adds the water
            again = body(ogr_file.dumps(ogr_file.read(path)))
            assert _format.lines_as_version_4(again) == body(written), name


class TestTheBench:
    def test_they_are_bench_cases_with_their_runner(self):
        banco = _bench()
        cases = banco.bench_cases()
        for name in cm.SLOPES:
            assert name in cases and banco.RUNNERS[name] is banco.run_ssr_case, name

    def test_slip2d_is_said_and_not_judged(self):
        banco = _bench()

        class Result:
            factor, interval, reason = 1.0, (1.0, 1.002), "found"
        for name in cm.SLOPES:
            case = cm.case(name)
            lines = banco.noted(case, Result)
            if name not in SLIP2D:
                assert lines == [], name
                continue
            (c,) = [x for x in case["comparaciones"] if x["magnitud"] == "F_slip2d"]
            assert set(c["valores"]) == {"bishop_simplified", "spencer"} and c["version"], name
            assert len(lines) == 2, name
            for line, value in zip(lines, c["valores"].values()):
                assert f"{100 * (1.0 / value - 1.0):+.2f} %" in line, (name, line)
            assert [x.name for x in banco.ssr_checks(case, None, Result)] == ["F", "razon"]

    def test_on_a_coarse_mesh(self):
        banco = _bench()
        for name in cm.SLOPES:
            case = cm.case(name)
            m = cm.model_slope(name, 4.0)
            m = translate.mesh(replace(m, ssr=replace(m.ssr, tolerance=0.05),
                                       solver=replace(m.solver, cpu_percent=1, steps=5)))
            ins = translate.ssr_input(m)
            red = sr.run(translate.to_engine(m), ins.stage, ins.settings, ins.reduce,
                         ins.elastic, RUST)
            said = []
            checks = banco.run_ssr_case(case, {None: m}, said.append)
            assert [c.name for c in checks] == ["F", "razon"], name
            assert [c.text for c in checks] == [
                c.text for c in banco.ssr_checks(case, None, red.result)], name
            assert [x for x in said if "sin criterio" in x] == banco.noted(case, red.result)
