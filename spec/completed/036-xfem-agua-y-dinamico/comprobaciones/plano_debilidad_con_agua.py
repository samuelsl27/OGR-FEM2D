# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Spec 036, T1 (caso 092): la resistencia de la columna del caso 031 (VER-STR-27) con una
presión de poro constante p en la roca y en la junta.

El plano de debilidad de Jaeger (1960), Jaeger, Cook y Zimmerman (2007), §3.5, ec.
(3.28), compresión positiva, con la tensión EFECTIVA (Terzaghi; la junta trabaja en
efectivas con la presión del terreno, de Borst 2017, §3.1, ec. 48): sigma' = sigma - p.
La diferencia sigma_1 - sigma_3 es la misma en totales y en efectivas:

    sigma_1 - sigma_3 = 2 (S0 + mu (sigma_3 - p)) / ((1 - mu cot beta) sin 2 beta),

beta el buzamiento (la normal del plano con sigma_1 vertical), mu = tan phi_j, S0 = c_j.
Con p = 0 son los sigma_1 del caso 031 (``plano_debilidad.joint_strength``), que se
comprueban aquí.

La reacción que se mide arriba es la TOTAL (el desplazamiento se impone en la cabeza):
sigma_1 total. La presión p = sigma_3 / 2.

    .venv/Scripts/python spec/completed/036-xfem-agua-y-dinamico/comprobaciones/plano_debilidad_con_agua.py

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "spec" / "completed" / "015-juntas" / "comprobaciones"))
import plano_debilidad  # noqa: E402

#: las variantes de STR-27 del caso 031 (MPa, grados) y su presión: la mitad de sigma_3
VARIANTS = (("str27_35_45", 35.0, 11.135, 45.0), ("str27_35_60", 35.0, 11.135, 60.0),
            ("str27_70_45", 70.0, 0.2749, 45.0), ("str27_70_60", 70.0, 0.2749, 60.0))
PHI = 30.0


def strength(s3: float, c: float, phi: float, dip: float, p: float) -> float:
    """sigma_1 total en la meseta, con la presión p (MPa)."""
    mu = math.tan(math.radians(phi))
    b = math.radians(dip)
    f = 1.0 - mu / math.tan(b)
    if f <= 0.0:
        raise ValueError("el plano no desliza")
    return s3 + 2.0 * (c + mu * (s3 - p)) / (f * math.sin(2.0 * b))


def main() -> None:
    case031 = json.loads((ROOT / "validacion" / "casos" /
                          "031-columna-con-junta-plano-de-debilidad" / "esperado.json")
                         .read_text(encoding="utf-8"))
    given = {v["nombre"]: v["sigma_1"] for v in case031["variantes"]}
    for name, s3, c, dip in VARIANTS:
        dry = strength(s3, c, PHI, dip, 0.0)
        assert abs(dry - plano_debilidad.joint_strength(s3, c, PHI, dip)) < 1e-12
        assert abs(dry - given[name]) < 1e-9, (name, dry, given[name])
        p = 0.5 * s3
        print(f"{name}: sigma_3 = {s3} MPa, p = {p} MPa: sigma_1 = {strength(s3, c, PHI, dip, p)!r}"
              f" MPa (sin agua, {dry!r})")


if __name__ == "__main__":
    main()
