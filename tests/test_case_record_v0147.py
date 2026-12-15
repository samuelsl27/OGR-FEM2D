# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.147 (spec 032, part D; D9, D22; RF-10 to RF-12) — what each validation
case measures in a version, and its page.

Invariants protected:

* **every case is measured somewhere**: each folder of
  ``validacion/casos`` (but the template) has a test decorated with
  ``@registro.caso`` that names it, or runs in the bench, or is declared
  pending by the suite (a finding without a fixed mesh); and every case a
  decorator names exists. Taking a decorator away fails the census;
* **without the variable the record does nothing** (rule 5): the decorator
  gives the function back as it is and ``mide`` is silent; **with it**, a
  test that passes writes «cumple» with what it measured, one that fails
  writes «no cumple» with its message and raises as before, and a test that
  measures in a loop keeps the first measures and says it left the rest;
* **the record changes no number** (D22): the same calculation inside a
  decorated test, with and without the record, gives the same bits;
* **the pages**: one per case and an index, with the source, the kind of
  reference (a comparison said as such), the tolerance and the verdict of
  the record; a case that fails is red and says so, one without a note says
  «no medido en esta versión», a pending one says so; **no page names a
  product** (a sheet that does is held back and the index says why); no
  page loads anything from outside.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

import numpy as np

from validacion import paginas, registro

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "validacion" / "casos"


def _decorated(tests=ROOT / "tests") -> dict:
    """case -> the test files that decorate a test with it."""
    out: dict = {}
    for f in sorted(Path(tests).glob("test_*.py")):
        for m in re.finditer(r"@registro\.caso\(([^)]*)\)", f.read_text(encoding="utf-8")):
            for name in re.findall(r'"([^"]+)"', m.group(1)):
                out.setdefault(name, set()).add(f.name)
    return out


def _all_cases() -> list:
    return sorted(d.name for d in CASES.iterdir() if d.is_dir() and not d.name.startswith("000"))


def census(decorated: dict) -> list:
    """The cases measured nowhere."""
    covered = set(decorated) | paginas.bench() | set(paginas.pending())
    return [c for c in _all_cases() if c not in covered]


class _Record:
    """OGR_FEM2D_REGISTRO set to a temporary folder, and put back."""

    def __enter__(self):
        self.dir = tempfile.TemporaryDirectory()
        self.before = os.environ.get(registro.ENV)
        os.environ[registro.ENV] = self.dir.name
        return Path(self.dir.name)

    def __exit__(self, *exc):
        if self.before is None:
            os.environ.pop(registro.ENV, None)
        else:
            os.environ[registro.ENV] = self.before
        self.dir.cleanup()


class TestEveryCaseIsMeasured:
    def test_the_census(self):
        found = _decorated()
        assert census(found) == []
        assert set(found) <= set(_all_cases()), set(found) - set(_all_cases())
        assert len(found) >= 55

    def test_a_decorator_taken_away_is_caught(self):
        found = _decorated()
        found.pop("083-corte-directo-junta-uniforme-xfem")
        assert census(found) == ["083-corte-directo-junta-uniforme-xfem"]

    def test_a_name_that_is_not_a_case_is_refused(self):
        try:
            registro.caso("not-a-case")
        except ValueError as err:
            assert "not-a-case" in str(err)
        else:
            raise AssertionError("accepted")


class TestWithoutTheVariable:
    def test_nothing_is_wrapped_and_nothing_written(self):
        assert registro.carpeta() is None or os.environ.get(registro.ENV)

        def f():
            registro.mide(x=1.0)
            return 7
        if registro.carpeta() is None:
            assert registro.caso("001-kirsch-hueco-elastico")(f) is f
            assert f() == 7 and registro._en_curso == []


class TestWithTheVariable:
    def test_a_pass_and_a_failure(self):
        with _Record() as where:
            @registro.caso("001-kirsch-hueco-elastico")
            def passes():
                registro.mide({"sigma_theta": np.float64(0.0042), "u": np.array([1.0, 2.0])})
                return "done"

            @registro.caso("002-salencon-hueco-mohr-coulomb")
            def fails():
                registro.mide(error=0.3)
                assert 0.3 <= 0.01, "too far"

            assert passes() == "done"
            try:
                fails()
            except AssertionError:
                pass
            else:
                raise AssertionError("the failure was swallowed")
            notes = registro.leer(where)
            ok = notes["001-kirsch-hueco-elastico"][0]
            bad = notes["002-salencon-hueco-mohr-coulomb"][0]
            assert ok["veredicto"] == "cumple" and ok["medido"] == [
                {"sigma_theta": 0.0042, "u": [1.0, 2.0]}]
            assert bad["veredicto"] == "no cumple" and "too far" in bad["mensaje"]
            assert bad["medido"] == [{"error": 0.3}]
            import ogr_fem2d
            assert ok["version"] == ogr_fem2d.__version__
            assert registro._en_curso == []

    def test_a_loop_keeps_the_first_measures(self):
        with _Record() as where:
            @registro.caso("003-cavidad-esferica-elastica")
            def loops():
                for k in range(500):
                    registro.mide(k=k)
            loops()
            note = registro.leer(where)["003-cavidad-esferica-elastica"][0]
            assert len(note["medido"]) == registro.MAS_MEDIDAS + 1
            assert "no guardadas" in note["medido"][-1]

    def test_a_test_that_runs_the_bench_writes_nothing(self):
        """test_bench_v0020 runs banco.main with runners of its own: with the
        record on, they wrote 19 false verdicts (the run of v0.0.149). Only the
        bench as a program records."""
        import importlib.util
        import sys
        spec = importlib.util.spec_from_file_location("_banco_record", ROOT / "validacion" / "banco.py")
        banco = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = banco
        try:
            spec.loader.exec_module(banco)
            name = "009-prandtl-zapata-c-phi"
            fake = banco.Check("x", 0.0, 1.0, False, "")
            real = dict(banco.RUNNERS)
            banco.RUNNERS[name] = lambda case, say=None: [fake]
            try:
                with _Record() as where:
                    assert banco.main(["--uno", name]) == 1
                    assert list(where.glob("*.json")) == []
                    assert banco.main(["--uno", name], record=True) == 1
                    note = registro.leer(where)[name][0]
                    assert note["veredicto"] == "no cumple" and note["test"] == "validacion/banco.py"
            finally:
                banco.RUNNERS.clear()
                banco.RUNNERS.update(real)
        finally:
            sys.modules.pop(spec.name, None)

    def test_the_record_changes_no_bit(self):
        import _results
        from ogr_fem2d.engine import analysis
        from ogr_fem2d.engine.compiled import RUST
        from ogr_fem2d.model import translate

        def solve():
            return analysis.run(translate.to_engine(_results.excavated_tunnel(2)), RUST)
        plain = solve()
        with _Record():
            out = []
            registro.caso("024-salencon-relajacion")(lambda: out.append(solve()))()
        assert out[0] == plain


def _fake_record(where: Path) -> None:
    registro.anota("001-kirsch-hueco-elastico", "t.ok", registro.CUMPLE, "", [{"e": 0.001}],
                   donde=where)
    registro.anota("002-salencon-hueco-mohr-coulomb", "t.bad", registro.NO_CUMPLE,
                   "AssertionError: 0.3", [{"e": 0.3}], donde=where)
    registro.anota("037-terraplen-geosintetico-ssr", "t.ok", registro.CUMPLE, "", [],
                   donde=where)


class TestThePages:
    def test_each_case_and_its_verdict(self):
        with tempfile.TemporaryDirectory() as rec, tempfile.TemporaryDirectory() as out:
            _fake_record(Path(rec))
            states = paginas.generate(Path(rec), Path(out))
            assert set(states) == set(_all_cases())
            assert states["001-kirsch-hueco-elastico"] == paginas.CUMPLE
            assert states["002-salencon-hueco-mohr-coulomb"] == paginas.NO_CUMPLE
            assert states["003-cavidad-esferica-elastica"] == paginas.NO_MEDIDO
            assert states["063-zapata-circular-arcilla-duncan-chang"] == paginas.PENDIENTE
            red = (Path(out) / "002-salencon-hueco-mohr-coulomb.html").read_text(encoding="utf-8")
            assert "NO CUMPLE" in red and paginas.COLOR[paginas.NO_CUMPLE] in red
            assert "AssertionError: 0.3" in red
            green = (Path(out) / "001-kirsch-hueco-elastico.html").read_text(encoding="utf-8")
            e = json.loads((CASES / "001-kirsch-hueco-elastico" / "esperado.json")
                           .read_text(encoding="utf-8"))
            assert "Kirsch (1898)" in green and "0.5 % relativa" in green
            assert "Lo medido en esta versión" in green and "0.001" in green
            unmeasured = (Path(out) / "003-cavidad-esferica-elastica.html").read_text(
                encoding="utf-8")
            assert "No medido en esta versión" in unmeasured
            comparison = next(c for c in _all_cases() if json.loads(
                (CASES / c / "esperado.json").read_text(encoding="utf-8"))
                .get("tipo_referencia") == "comparacion" and (Path(out) / f"{c}.html").exists())
            assert "comparación, no validación" in (Path(out) / f"{comparison}.html").read_text(
                encoding="utf-8")
            assert e["ficha"] in green

    def test_no_page_names_a_product_nor_loads_anything(self):
        with tempfile.TemporaryDirectory() as rec, tempfile.TemporaryDirectory() as out:
            _fake_record(Path(rec))
            states = paginas.generate(Path(rec), Path(out))
            forbidden = paginas._forbidden()
            for page in Path(out).glob("*.html"):
                text = page.read_text(encoding="utf-8")
                assert not forbidden.search(text), page.name
                assert not re.search(r"<(script|link|img|iframe)\b|src\s*=", text), page.name
            # case 037 names one in its sheet: held back, and the index says so
            assert states["037-terraplen-geosintetico-ssr"] == paginas.RETENIDA
            assert not (Path(out) / "037-terraplen-geosintetico-ssr.html").exists()
            assert "nombra un producto" in (Path(out) / "index.html").read_text(encoding="utf-8")

    def test_the_markdown_of_a_sheet(self):
        got = paginas.markdown("# T\n\nUn **dato** y `x`.\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n"
                               "- uno\n- dos\n")
        assert "<h2>T</h2>" in got and "<b>dato</b>" in got and "<code>x</code>" in got
        assert "<table><tr><th>a</th><th>b</th></tr><tr><td>1</td><td>2</td></tr></table>" in got
        assert "<ul><li>uno</li><li>dos</li></ul>" in got
