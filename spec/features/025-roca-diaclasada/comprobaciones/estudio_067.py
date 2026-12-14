# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The measure of case 067 (spec 025, T9): every variant at the levels the case
gives it (the point of the bench and the specimen of T6, one cell, with the
free shear), its plateau against the closed form written before measuring
(tests/_jointed_rock_025.py, in esperado.json), and the worst relative error
against the tolerance of the case. With ``--q8``, the specimen also with Q8
(2 x 2 cells), where the matrix is validated with it.

Run: python estudio_067.py [--q8]  (writes estudio_067.txt beside it)

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT))

import _case_067 as case                                  # noqa: E402


def main(q8: bool) -> str:
    lines = [f"case 067: tolerance {case.TOLERANCE:g} (relative to the plateau)", ""]
    worst = {}
    t0 = time.time()
    for v in case.CASE["variantes"]:
        # Q8 only where the matrix is validated with it (Hoek-Brown, T6: spec 025, D16)
        levels = list(v["niveles"]) + (["probeta-Q8"] if q8 and "probeta" in v["niveles"]
                                       and v["matriz"]["ley"] != "hoek_brown" else [])
        row = []
        for level in levels:
            element = "Q8" if level == "probeta-Q8" else "T6"
            s1 = case.run(v, "probeta" if level.startswith("probeta") else level, element)
            e = case.error(v, s1)
            worst[level] = max(worst.get(level, 0.0), e)
            row.append(f"{level} {s1[-1]:.9g} ({e:.1e})")
        want = v.get("sigma1_residual", v["sigma1"])
        lines.append(f"{v['nombre']:40s} ref {want:.9g} ({v.get('rige_residual', v['rige'])}); "
                     + "; ".join(row))
    lines += ["", "worst: " + ", ".join(f"{k} {e:.2e}" for k, e in worst.items()),
              "verdict: " + ("PASS" if all(e <= case.TOLERANCE for e in worst.values())
                             else "FAIL"),
              f"({time.time() - t0:.0f} s)"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    text = main("--q8" in sys.argv)
    (HERE.with_name("estudio_067.txt")).write_text(text, encoding="utf-8")
    print(text)
