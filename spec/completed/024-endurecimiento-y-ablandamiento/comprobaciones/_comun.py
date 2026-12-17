# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
What the checks of spec 024 share: the case 066 and the reference of
tests/_strain_hardening_024.py.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT))

import _strain_hardening_024 as sh                       # noqa: E402

CASE = json.loads((ROOT / "validacion" / "casos" / "066-triaxiales-endurecimiento-ablandamiento"
                   / "esperado.json").read_text("utf-8"))
ROWS = 30


def soil(v) -> "sh.Soil":
    m = v["material"]
    if m["ley"] == "tabla":
        return sh.Soil(m["E"], m["nu"], psi=m["psi"], table=tuple(tuple(r) for r in m["tabla"]))
    return sh.Soil(m["E"], m["nu"], m["phi"], m["psi"], m["c"], m["eps_f"], m["eps_c"])


def targets(v) -> list[float]:
    return [v["eps_max"] * i / ROWS for i in range(1, ROWS + 1)]


def reference(v):
    """Rows (q, eps_a, eps_v or p', kappa) of the closed form."""
    s, eps = soil(v), targets(v)
    if v["ensayo"] == "volumen_constante":
        return sh.undrained(s, v["p0"], eps)
    return sh.drained(s, v["p0"], eps, plane=v["ensayo"] == "biaxial")


def scheme(v, n: int):
    """Rows of the backward Euler of the law in the reduced form."""
    s, eps = soil(v), targets(v)
    if v["ensayo"] == "volumen_constante":
        return sh.be_undrained(s, v["p0"], eps, n)
    return sh.be_drained(s, v["p0"], eps, n, plane=v["ensayo"] == "biaxial")


def errors(got, ref) -> tuple[float, float]:
    """The largest error of q and of the third column (eps_v or p') in the
    rows, relative to the largest absolute value of each in the test."""
    big_q = max(abs(r[0]) for r in ref)
    big_t = max(abs(r[2]) for r in ref)
    return (max(abs(g[0] - r[0]) for g, r in zip(got, ref)) / big_q,
            max(abs(g[2] - r[2]) for g, r in zip(got, ref)) / big_t)
