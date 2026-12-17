# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The self-test of the program (spec 006, T36; spec 032, D16; RF-2): what the
frozen or installed program runs with ``--self-test REPORT``, without a
screen (``QT_QPA_PLATFORM=offscreen``), and the source tree too.

* **Case 007** (the spherical cavity, VER-STR-09) through the window, as a
  person would: a copy of its model opened; its mesh made again with Mesh >
  Discretize and Mesh, which must be the case's bit for bit; calculated
  with Analysis > Compute; queried in the interpretation as its
  ``comparaciones_consulta`` says, every row within the tolerance fixed
  before measuring, against Lamé's hollow sphere with u_R(b) = 0 (Lamé 1852,
  in Timoshenko and Goodier 1951, §121, Eqs. 197-198; the closed form of
  spec 002, ``soluciones_cerradas.sphere_fixed_outer``).
* **Tutorial 1** (spec 032, D10): its model, built by the program, is the
  one it carries, and its calculation is within the tolerance of its
  ``tutorial.json`` against Kirsch.

What it did goes to REPORT line by line (a frozen program has no console on
Windows); the first line says whether it is frozen, the last SELF-TEST
PASSES or SELF-TEST FAILS, and the exit code is 0 only when it passes.

Moved here from ``poc/freeze/gui.py`` (v0.0.148) so that the frozen program,
the installers and the source tree run the same one.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
CASE = "007-cavidad-esferica-malla-general"
TUTORIAL = "01-tunel-circular"
KPA = 1000.0                                   # kPa per MPa: the closed form is in MPa


def _bundle() -> Path:
    return Path(getattr(sys, "_MEIPASS", _ROOT))


def _closed_forms():
    import importlib.util
    where = (_bundle() / "comprobaciones_002" if getattr(sys, "frozen", False) else
             _ROOT / "spec" / "completed" / "002-motor-elastico" / "comprobaciones")
    spec = importlib.util.spec_from_file_location("soluciones_cerradas_002",
                                                  where / "soluciones_cerradas.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def self_test(report: Path) -> int:
    """The self-test, with preferences of its own: it never touches the
    person's (the recent models, the language), installed or not."""
    import os
    import tempfile
    before = os.environ.get("OGR_SETTINGS_DIR")
    with tempfile.TemporaryDirectory(prefix="ogr-fem2d-self-test-") as own:
        os.environ["OGR_SETTINGS_DIR"] = own
        try:
            return _self_test(report)
        finally:
            if before is None:
                os.environ.pop("OGR_SETTINGS_DIR", None)
            else:
                os.environ["OGR_SETTINGS_DIR"] = before


def _self_test(report: Path) -> int:
    import json
    import math
    import shutil
    import tempfile

    lines: list[str] = []

    def say(text: str) -> None:
        lines.append(text)
        report.write_text("\n".join(lines) + "\n", encoding="utf-8")

    ok = True
    try:
        import ogr_fem2d
        from ogr_fem2d.gui import help as hp
        from ogr_fem2d.gui.app import application
        from ogr_fem2d.gui.main_window import MainWindow
        from ogr_fem2d.model import ogr_file
        frozen = getattr(sys, "frozen", False)
        say(f"OGR FEM2D {ogr_fem2d.__version__}, {'frozen' if frozen else 'from the sources'}")
        closed = _closed_forms()
        folder = hp.cases_folder()
        case = next(c for c in hp.cases() if c.id == CASE)
        expected = json.loads((case.folder / "esperado.json").read_text(encoding="utf-8"))
        say(f"cases: {folder} ({len(hp.cases())})")
        app = application()
        w = MainWindow()
        w.confirm_save_to_compute = lambda: True
        with tempfile.TemporaryDirectory() as d:
            copy = Path(d) / "caso-007.ogrfem2d"
            shutil.copyfile(case.model, copy)
            w.open_path(str(copy))
            stored = ogr_file.read(case.model).mesh
            w.session.call("mesh_reset")
            assert w.session.model.mesh is None
            w.act_mesh()                                   # Mesh > Discretize and Mesh
            made = w.session.model.mesh
            same = made is not None and (made.nodes, made.elements) == (stored.nodes,
                                                                          stored.elements)
            say(f"mesh: {0 if made is None else len(made.elements)} elements, "
                f"{'the case' if same else 'NOT the case'}'s bit for bit")
            ok &= same
            w.act_save()
            assert w.compute() is None                     # Analysis > Compute
            w.compute_window.wait()
            state = w.session.ws.jobs.get(w.compute_window.followed).status()["state"]
            from ogr_fem2d.results import calculate as calc
            opened = calc.open_results(copy)
            variant = opened.results.header.engine_variant if opened.status == calc.VALID else "-"
            say(f"calculation: {state}, results {opened.status}, engine {variant}; "
                f"{w.compute_window.summary_text()}")
            ok &= state == "done" and opened.status == calc.VALID
            w.interpret()                                  # Analysis > Interpret
            win = w.interpret_window
            spec = expected["comparaciones_consulta"]
            win.set_stage(spec["fase"])
            b = expected["modelo"]["geometria"]["b"]
            u_a = closed.sphere_fixed_outer(closed.A, b)[2]
            for query in spec["consultas"]:
                for mq in query["magnitudes"]:
                    q = mq["magnitud"]
                    win.set_quantity(q)
                    qw = (win.query_line([query["desde"], query["hasta"]], query["n"])
                          if query["tipo"] == "linea" else
                          win.query_boundary(query["contorno"], query["n_por_segmento"],
                                             query["distancia"]))
                    worst, n = 0.0, 0
                    for r in qw.got["rows"]:
                        radius = math.hypot(r["x"], r["y"])
                        if query["tipo"] != "linea" and abs(radius - closed.A) > 1e-9:
                            continue                       # the straight stretches: excavated
                        s_r, s_t, u = closed.sphere_fixed_outer(radius, b)
                        if r["value"] is None:
                            worst = math.inf
                            continue
                        if q == "u":
                            e = abs(r["value"] - u) / u_a
                        else:
                            want = {"sigma_1": s_t, "sigma_z": s_t, "sigma_3": s_r}[q]
                            e = abs(r["value"] / KPA - want) / closed.P0
                        worst, n = max(worst, e), n + 1
                    passes = n > 0 and worst <= mq["tolerancia_absoluta"]
                    ok &= passes
                    say(f"{query['tipo']} {q}: {n} points, worst {worst:.5f} "
                        f"{mq['unidad_tolerancia']} (tolerance {mq['tolerancia_absoluta']}) "
                        f"{'ok' if passes else 'FAILS'}")
            w.confirm_discard = lambda: True
            w.close()
        app.processEvents()
        ok &= _tutorial(say)
    except BaseException as err:                       # noqa: BLE001 - said in the report
        import traceback
        say("".join(traceback.format_exception(err)).rstrip())
        ok = False
    say("SELF-TEST PASSES" if ok else "SELF-TEST FAILS")
    return 0 if ok else 1


def _tutorial(say) -> bool:
    """Tutorial 1, built and calculated (spec 032, D16)."""
    import shutil
    import tempfile

    from ogr_fem2d import tutorials
    with tempfile.TemporaryDirectory() as d:
        work = Path(d)
        (work / "built").mkdir()
        built = tutorials.build(TUTORIAL, work / "built")
        found = tutorials.differences(built, tutorials.model_path(TUTORIAL))
        same = not found
        say(f"tutorial {TUTORIAL}: built by its steps, {'the' if same else 'NOT the'} model it "
            "carries")
        for line in found[:5]:                       # where, to tell it from a log
            say(f"  differs at {line}")
        (work / "run").mkdir()
        copy = work / "run" / "tutorial.ogrfem2d"
        shutil.copyfile(tutorials.model_path(TUTORIAL), copy)
        got = tutorials.measure(TUTORIAL, copy)
    ok = same
    for name, r in got.items():
        ok &= r["cumple"]
        say(f"tutorial {name}: {r['valor']:.6g} against {r['esperado']:.6g}, error "
            f"{100 * r['error']:+.3f} % {'ok' if r['cumple'] else 'FAILS'}")
    return ok


def main(argv=None) -> int:
    """``--self-test REPORT``: run it and say it in REPORT."""
    argv = sys.argv[1:] if argv is None else argv
    return self_test(Path(argv[argv.index("--self-test") + 1]))
