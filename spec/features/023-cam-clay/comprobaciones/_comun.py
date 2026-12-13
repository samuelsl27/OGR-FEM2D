# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
What the checks of spec 023 share: the case 065 and the reference of
tests/_cam_clay_023.py.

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

import _cam_clay_023 as cc                               # noqa: E402

CASE = json.loads((ROOT / "validacion" / "casos" / "065-triaxiales-cam-clay-modificado"
                   / "esperado.json").read_text("utf-8"))


def soil(v, lam=None, kappa=None) -> "cc.Soil":
    m = CASE["material_comun"]
    return cc.Soil(m["M"], m["lambda"] if lam is None else lam,
                   m["kappa"] if kappa is None else kappa, m["N"], v.get("G"), v.get("nu"),
                   m["p_ref"])
