# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The study of case 068 (spec 026, T9): every variant at every level, its
worst error against the closed form of the source (or, in E, the
difference of the specimen and the point), written to estudio_068.txt.

    .venv/Scripts/python spec/completed/026-hardening-soil-y-suelos-blandos/comprobaciones/estudio_068.py

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

import _case_068 as case  # noqa: E402
from ogr_fem2d.engine import laboratory as lab  # noqa: E402


def main() -> None:
    lines = [f"Case 068 (tolerance {case.TOLERANCE:g} at the point, {case.SPECIMEN:g} in the "
             "specimen)", ""]
    for v in case.CASE["variantes"]:
        key = v["nombre"].split(",")[0]
        point = case.run(v, "punto")
        for level in v["niveles"]:
            t0 = time.time()
            steps = point if level == "punto" else case.run(v, level)
            if key == "E":
                got = 0.0 if level == "punto" else lab.compare(point, steps)
                what = "identity with the point"
            else:
                got = case.error(v, steps)
                what = "worst error"
            lines.append(f"{v['nombre']:70s} {level:12s} {what}: {got:.3e}  "
                         f"({time.time() - t0:.1f} s)")
    text = "\n".join(lines) + "\n"
    (HERE / "estudio_068.txt").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
