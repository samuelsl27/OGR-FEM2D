# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.30 (spec 009, T20; D16) — cases 016 and 017, the pressure of Prandtl
by strength reduction, with the mesh their study fixed and in the bench
(validacion/banco.py, ``run_ssr_case``), through one file per variant. The
cases are measured in the bench; here, what is cheap: that the case says the
mesh its study chose, that each file is the model of its variant with that
mesh, and that the bench's verdict follows the numbers.

Invariants protected:

* **the mesh is the one the study chose** (the criterion of the case,
  written before measuring): in the study's own table (spec 009,
  comprobaciones/estudios_2026-12-05/0NN_estudio.json), the case's mesh is
  the coarsest of family A whose final interval, both ends, is within the
  tolerance in both variants with the reason found; the error of the lower
  end does not grow when refining; family B with the same h is within half
  the tolerance of A; and 016's identity F q holds there;
* **the file of each variant is its model**: the builder of
  tests/_cases_model.py with the case's mesh (family A, h = 0.5), meshed; its
  mesh is that of its settings; read and written again it is the same
  bytes; built again it is the same model, bit for bit (the notes of the
  mesh, to rounding);
* **the bench measures them** with their runner, and **its verdict follows
  the numbers** (rule 7): an interval within the tolerance meets, one end
  outside does not (the worst end is the value), an interval with an end
  missing does not, another reason than found does not; the identity F q
  meets within its tolerance and not beyond, nor with a factor missing;
* **the bench runs the case's search**: on a coarse mesh, its checks are
  those of the strength reduction of the program's own translation of each
  variant's model (``translate.ssr_input``), and 016 adds its identity.

Mutations (v0.0.30, by hand on validacion/banco.py): only the lower end
checked; the reason not checked; the identity with the upper ends; the
identity without its tolerance. Each one makes a test fail.
"""
from __future__ import annotations

import json
import math
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import _cases_model as cm
import _format
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.model import ogr_file, translate

STUDIES = (Path(__file__).resolve().parents[1] / "spec" / "completed"
           / "009-reduccion-de-resistencia" / "comprobaciones" / "estudios_2026-12-05")
COARSE = 1.5


def _bench():
    """validacion/banco.py, loaded as tests/test_bench_v0020.py loads it."""
    import test_bench_v0020
    return test_bench_v0020.banco


def _study(name):
    return json.loads((STUDIES / f"{name[:3]}_estudio.json").read_text(encoding="utf-8"))


def _within(row, tol):
    return all(e is not None and abs(e) <= tol for e in row["errors"]) and row["reason"] == "found"


class TestTheMeshIsTheStudys:
    def test_the_case_says_it(self):
        for name in cm.SSR_FOOTINGS:
            c = cm.case(name)
            mesh = c["modelo"]["malla"]
            assert c["se_corre_en"] == "banco" and c["por_que_en_el_banco"].strip(), name
            assert (mesh["familia"], mesh["h"]) == ("A", 0.5) and mesh["estudio"].strip(), name
            assert [v["archivo"] for v in c["variantes"]] == [
                "modelo_a.ogrfem2d", "modelo_b.ogrfem2d"], name

    def test_the_coarsest_of_a_that_meets(self):
        for name in cm.SSR_FOOTINGS:
            c, rows = cm.case(name), _study(name)
            tol = c["tolerancia_relativa"]
            ids = [v["id"] for v in c["variantes"]]
            a_hs = sorted({r["h"] for r in rows if r["family"] == "A"}, reverse=True)
            meets = [h for h in a_hs
                     if all(_within(r, tol) for r in rows if r["family"] == "A" and r["h"] == h)
                     and {r["variant"] for r in rows if r["family"] == "A" and r["h"] == h}
                     == set(ids)]
            assert meets and meets[0] == c["modelo"]["malla"]["h"], (name, meets)
            for v in ids:
                lower = [abs(r["errors"][0]) for h in a_hs for r in rows
                         if (r["family"], r["h"], r["variant"]) == ("A", h, v)]
                assert all(b <= a for a, b in zip(lower, lower[1:])), (name, v, lower)
                for r in rows:
                    if r["family"] == "B" and r["variant"] == v:
                        twin = next(x for x in rows if (x["family"], x["h"], x["variant"]) == (
                            "A", r["h"], v))
                        assert abs(r["factor"] / twin["factor"] - 1.0) <= 0.5 * tol, (name, r)

    def test_the_identity_on_the_case_s_mesh(self):
        name = cm.SSR_FOOTINGS[0]
        c, rows = cm.case(name), _study(name)
        q = {v["id"]: v["q"] for v in c["variantes"]}
        products = [r["factor"] * q[r["variant"]] for r in rows
                    if (r["family"], r["h"]) == ("A", c["modelo"]["malla"]["h"])]
        tol = next(x for x in c["comparaciones"] if x["magnitud"] == "F q")["tolerancia_relativa"]
        assert len(products) == 2 and max(products) / min(products) - 1.0 <= tol


class TestTheFiles:
    def test_each_variant_is_its_model(self):
        from test_validation_cases_v009 import _close
        for name in cm.SSR_FOOTINGS:
            for v in ("a", "b"):
                opened = ogr_file.read(cm.ssr_path(name, v))
                assert opened.mesh is not None and translate.source_of(opened) == (
                    opened.mesh.source), (name, v)
                assert opened.mesh_settings == cm.ssr_footing_mesh_settings(3.0, 0.5, "A", 4)
                built = cm.ssr_model(name, v)
                assert replace(opened, mesh=replace(opened.mesh, notes={})) == replace(
                    built, mesh=replace(built.mesh, notes={})), (name, v)
                _close(opened.mesh.notes, built.mesh.notes, f"{name} {v}")
                assert opened.loads[0].start_value == 1000.0 * next(
                    x["q"] for x in cm.case(name)["variantes"] if x["id"] == v)

    def test_read_and_written_again_the_same_bytes(self):
        def body(text):
            return [line for line in text.splitlines() if not line.startswith('  "written_by": ')]

        for name in cm.SSR_FOOTINGS:
            for v in ("a", "b"):
                path = cm.ssr_path(name, v)
                written = path.read_bytes().decode("utf-8")
                # written by the v0.0.30 in version 4; version 5 (spec 010, D3) adds the water
                again = body(ogr_file.dumps(ogr_file.read(path)))
                assert _format.lines_as_version_4(again) == body(written), (name, v)


def _result(lo, hi, reason="found"):
    return SimpleNamespace(interval=(lo, hi), reason=reason, factor=lo)


class TestTheVerdictFollowsTheNumbers:
    banco = property(lambda self: _bench())
    case = property(lambda self: cm.case(cm.SSR_FOOTINGS[0]))
    a = property(lambda self: self.case["variantes"][0])        # F = 1, tolerance 2 %

    def _met(self, result):
        return [c.met for c in self.banco.ssr_checks(self.case, self.a, result)]

    def test_they_are_bench_cases_with_their_runner(self):
        cases = self.banco.bench_cases()
        for name in cm.SSR_FOOTINGS:
            assert name in cases and self.banco.RUNNERS[name] is self.banco.run_ssr_case, name

    def test_the_interval(self):
        assert self._met(_result(1.005, 1.007)) == [True, True]
        assert self._met(_result(0.985, 1.015)) == [True, True]
        assert self._met(_result(1.005, 1.025)) == [False, True]          # the upper end out
        assert self._met(_result(0.975, 1.005)) == [False, True]          # the lower end out
        check = self.banco.ssr_checks(self.case, self.a, _result(1.01, 1.03))[0]
        assert math.isclose(check.value, 0.03) and check.limit == 0.02
        assert self._met(_result(1.005, None, "upper_bound")) == [False, False]
        assert self._met(_result(None, 1.005, "none_converged"))[0] is False

    def test_the_reason(self):
        assert self._met(_result(1.005, 1.007, "trials_exhausted")) == [True, False]

    def test_the_identity(self):
        ids = self.banco.identity_checks
        q = {v["id"]: v["q"] for v in self.case["variantes"]}
        exact = {"a": 1.0, "b": q["a"] / q["b"]}
        assert [c.met for c in ids(self.case, exact)] == [True]
        assert [c.met for c in ids(self.case, dict(exact, b=exact["b"] * 1.004))] == [True]
        assert [c.met for c in ids(self.case, dict(exact, b=exact["b"] * 1.006))] == [False]
        assert [c.met for c in ids(self.case, dict(exact, b=None))] == [False]
        assert ids(cm.case(cm.SSR_FOOTINGS[1]), exact) == []          # 017 asks for none


class TestTheBenchRunsTheCase:
    def test_on_a_coarse_mesh(self):
        banco = _bench()
        for name in cm.SSR_FOOTINGS:
            case = cm.case(name)
            models, want, factors = {}, [], {}
            for v in case["variantes"]:
                m = cm.model_ssr_footing(name, v["id"], COARSE)
                m = translate.mesh(replace(m, ssr=replace(m.ssr, tolerance=0.05),
                                           solver=replace(m.solver, cpu_percent=1, steps=5)))
                models[v["id"]] = m
                ins = translate.ssr_input(m)
                red = sr.run(translate.to_engine(m), ins.stage, ins.settings, ins.reduce,
                             ins.elastic, RUST)
                want += [c.text for c in banco.ssr_checks(case, v, red.result)]
                factors[v["id"]] = red.result.factor
            checks = banco.run_ssr_case(case, models, lambda *_a: None)
            names = [c.name for c in checks]
            assert names == ["a: F", "a: razon", "b: F", "b: razon"] + (
                ["F q"] if name == cm.SSR_FOOTINGS[0] else []), (name, names)
            assert [c.text for c in checks[:4]] == want, name
            assert [c.text for c in checks[4:]] == [
                c.text for c in banco.identity_checks(case, factors)], name
