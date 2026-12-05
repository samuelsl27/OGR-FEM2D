# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The measurement of the solver of spec 011 (its part of the solver, D4 and
D5; tasks A1 to B3): a trial of the strength reduction timed with the method
of spec 001 (``poc/benchmark.py``): one thread for NumPy's libraries, the
load of the other programs before and after, each variant timed one after
the other in the same process and the whole round again as the control,
with the CPU share of each block.

The trials (D5): the model of case 017 (variant a) with h = 0.25 (2940 T6),
plastic, at F = 1.1; and the model of case 018 with h = 1 (4633 T6), its
weight from zero, at F = 1.2. Each one is solved from its initial state with
the Rust engine, as the program solves a trial.

The variants are what spec 011 compares, by name (``VARIANTS``): ``today``
is the code as it is; the steps A and B add theirs as they come, each
switched in for its own calls only. A measurement says the machine's state,
the times and whether it is valid (the other programs under 10 % and the
CPU share of every block between 0.9 and 1.1); it is written in
``poc/resultados/solver_<date>.txt``.

    python poc/medida_solver.py [--repeats 3] [--force]

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
    from poc.benchmark import one_thread
    one_thread(os.environ)

import argparse  # noqa: E402
import contextlib  # noqa: E402
import datetime  # noqa: E402
import statistics  # noqa: E402

#: the trials of D5: (label, the model's builder, its factor)
TRIALS = (("017 a, h = 0.25", "footing", 1.1), ("018, h = 1", "slope", 1.2))
MAX_LOAD = 10.0


def _model(kind):
    import _cases_model as cm
    from ogr_fem2d.model import translate
    m = (cm.model_ssr_footing(cm.SSR_FOOTINGS[1], "a", 0.25) if kind == "footing"
         else cm.model_slope(cm.SLOPES[0], 1.0))
    return translate.to_engine(translate.mesh(m))


#: the elastic stiffnesses kept from one call to the next, as the trials of a search keep them
_KEPT: dict = {}


@contextlib.contextmanager
def today():
    """The code as it is, the trials sharing what they keep (spec 011, A3)."""
    from ogr_fem2d.engine.reference import solver
    with solver.elastic_kept(_KEPT):
        yield


@contextlib.contextmanager
def no_elastic_kept():
    """The code before task A3: the elastic stiffness made at every solve
    (no scope of ``elastic_kept``)."""
    yield


@contextlib.contextmanager
def superlu():
    """The Rust variant with SuperLU (the code before task B2): its own linear
    solver switched off."""
    from ogr_fem2d.engine.compiled import RUST
    RUST.linear_solver = None
    try:
        yield
    finally:
        del RUST.linear_solver


@contextlib.contextmanager
def threads(n):
    """faer with ``n`` threads (D8)."""
    from ogr_fem2d import _engine
    _engine.set_threads(n)
    try:
        yield
    finally:
        _engine.set_threads(1)


#: variant name -> a context that switches it in (the steps of spec 011 add theirs)
VARIANTS = {"today": today, "before_A3": no_elastic_kept, "superlu": superlu,
            "faer_2": lambda: threads(2), "faer_8": lambda: threads(8)}


def measure(repeats: int, names) -> dict:
    from poc.benchmark import machine_state, rounds
    from ogr_fem2d.engine import strength_reduction as sr
    from ogr_fem2d.engine.compiled import RUST
    out = {"before": machine_state(), "trials": {}}
    for label, kind, factor in TRIALS:
        engine = _model(kind)
        calls = {}
        for name in names:
            def call(name=name):
                with VARIANTS[name]():
                    run = sr.trial(engine, 0, None, factor, variant=RUST)
                assert run.row.converged, (label, name)
                return run
            calls[name] = call
        rows = calls[names[0]]().row
        timed = rounds(calls, {n: repeats for n in names}, 1.0)
        out["trials"][label] = {"elements": len(engine.elements), "iterations": rows.iterations,
                                "timings": timed}
    out["after"] = machine_state()
    return out


def report(got: dict) -> list[str]:
    lines = [f"OGR FEM2D, the solver of spec 011, {datetime.datetime.now():%Y-%m-%d %H:%M}"]
    valid = True
    for key in ("before", "after"):
        load = got[key]["other_load_percent"]
        lines.append(f"{key}: the other programs {load:.1f} % of {got[key]['logical_cores']} "
                     f"cores, {got[key]['free_memory_gb']:.1f} GB free")
        valid &= load is not None and load < MAX_LOAD
    for label, t in got["trials"].items():
        lines.append(f"\n{label}: {t['elements']} elements, {t['iterations']} iterations")
        base = statistics.fmean((t["timings"]["today"][0].seconds,
                                 t["timings"]["today"][1].seconds)) \
            if "today" in t["timings"] else None
        for name, (a, b) in t["timings"].items():
            mean = 0.5 * (a.seconds + b.seconds)
            ratio = "" if base is None else f"  today / this = {base / mean:.3f}"
            lines.append(f"  {name:12} {a.seconds:8.3f} s, control {b.seconds:8.3f} s "
                         f"(CPU share {a.cpu_share:.2f}, {b.cpu_share:.2f}){ratio}")
            valid &= all(0.9 <= s <= 1.1 for s in (a.cpu_share, b.cpu_share))
    lines.append("\nVALID" if valid else "\nNOT VALID: the machine was loaded or a block lost "
                                          "its core")
    return lines


def main(argv=None) -> int:
    from poc.benchmark import machine_state
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--variants", nargs="*", default=list(VARIANTS))
    ap.add_argument("--force", action="store_true", help="measure with the machine loaded")
    args = ap.parse_args(argv)
    state = machine_state()
    if not args.force and (state["other_load_percent"] or 0.0) >= MAX_LOAD:
        print(f"The other programs take {state['other_load_percent']:.1f} % of the machine: "
              "close them, or --force.")
        return 2
    lines = report(measure(args.repeats, args.variants))
    text = "\n".join(lines)
    print(text)
    out = ROOT / "poc" / "resultados" / f"solver_{datetime.datetime.now():%Y-%m-%d_%H%M%S}.txt"
    out.write_text(text + "\n", encoding="utf-8")
    print(f"\nwritten in {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
