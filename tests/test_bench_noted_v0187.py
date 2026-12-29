# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.187 (038-10) — the bench writes what every case compares without a
criterion.

Found when the bench was run for the v0.0.186: case 056 keeps the factors
of OGR Slip2D by model (the crack full of water, dry, and no crack) and the
bench took each set for a number. The factor had been calculated by then,
some forty minutes of it, and the case was counted as failed.

Invariants protected:

* **no card of a strength reduction stops ``noted``**, whatever variant it is asked
  for: found with the card, without calculating;
* **056 is compared with the full crack**, which is the model it solves
  (its expected factor, 1.584, is that of the full crack), and with no
  other;
* the difference said is that of the factor from each value, by hand.

Mutations: the model of the card not read; another model of the card taken.

Author: Samuel Sáez López
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
# validacion/ is not a package: loaded by its path, as test_bench_v0020 does
_spec = importlib.util.spec_from_file_location("validacion_banco_v0187",
                                               ROOT / "validacion" / "banco.py")
banco = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = banco
_spec.loader.exec_module(banco)

SAID = "sin criterio: F frente a F_slip2d"


def _reductions():
    """The cases ``noted`` is called for: those of the strength reduction."""
    return {n: c for n, c in banco.bench_cases().items() if banco.RUNNERS[n] is banco.run_ssr_case}


def _variants(case):
    return [v["id"] for v in case.get("variantes") or []] or [None]


class TestWhatIsNoted:
    def test_no_card_of_the_bench_stops_it(self):
        with_slip2d = set()
        for name, case in _reductions().items():
            for v in _variants(case):
                lines = banco.noted(case, SimpleNamespace(factor=1.0), v)
                assert all(isinstance(line, str) for line in lines), (name, v)
                if any(SAID in line for line in lines):
                    with_slip2d.add(name[:3])
        assert with_slip2d == {"020", "021", "022", "023", "054", "056"}, with_slip2d

    def test_056_is_compared_with_the_full_crack(self):
        (case,) = [c for n, c in banco.bench_cases().items() if n.startswith("056")]
        (c,) = [x for x in case["comparaciones"] if x["magnitud"] == "F_slip2d"]
        lines = banco.noted(case, SimpleNamespace(factor=1.5625))
        full = c["valores"]["llena"]
        assert len(lines) == len(full) == 2, lines
        for line, (method, value) in zip(lines, full.items()):
            assert f"{method} = {value:g} " in line, line
            assert f"{100 * (1.5625 / value - 1.0):+.2f} %" in line, line
