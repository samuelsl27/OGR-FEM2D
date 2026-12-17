# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Spec 036, T1 (caso 094): la columna de Terzaghi del caso 048 drenada arriba y abajo y
partida por una junta horizontal IMPERMEABLE en y = Y_J (la junta XFEM en una fase
acoplada: la presión del exceso a cada lado, de Borst 2017, §3.2; spec 036, D4).

Cada capa es una columna de Terzaghi drenada por su cara exterior e impermeable en la
junta: la serie de la 019 (``terzaghi.excess`` y ``terzaghi.degree``) con su espesor L_i
y su Tv_i = c_v t / L_i^2. La carga instantánea q pasa por la junta en el instante, con
el agua incompresible: p = q en las dos capas, y la junta, que en una fase acoplada no
lleva el exceso (de Borst 2017, ec. 70), se cierra q / k_n de golpe y no se mueve más
(la carga total que pasa es q siempre). El asiento de la cabeza:

    s(t) = q / k_n + sum_i (q L_i / E_oed) U_i(Tv_i).

Las fases del caso: Tv de la capa de arriba (L = H - Y_J) = 0.05, 0.2 y 0.5.

    .venv/Scripts/python spec/completed/036-xfem-agua-y-dinamico/comprobaciones/terzaghi_dos_capas.py

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "spec" / "completed" / "019-no-drenado-y-consolidacion"
                       / "comprobaciones"))
import terzaghi as tz  # noqa: E402

#: la columna del 048 y la junta
H, Y_J, KN = tz.H, 3.1, 1000.0
LOWER, UPPER = Y_J, H - Y_J
#: Tv de la capa de arriba en cada fase de consolidación
TV_UPPER = (0.05, 0.2, 0.5)


def cv() -> float:
    return tz.cv()


def times() -> tuple[float, ...]:
    """Los tiempos de las fases (s)."""
    return tuple(tv * UPPER ** 2 / cv() for tv in TV_UPPER)


def excess(y: float, t: float) -> float:
    """p/q en la altura y (desde la base) a t."""
    if y > Y_J:
        return tz.excess(H - y, cv() * t / UPPER ** 2, UPPER)
    return tz.excess(y, cv() * t / LOWER ** 2, LOWER)


def settlement(t: float) -> float:
    """El asiento de la cabeza (m) a t > 0."""
    eoed = tz.oedometric(tz.E, tz.NU)
    out = tz.Q / KN
    for length in (LOWER, UPPER):
        out += tz.Q * length / eoed * tz.degree(cv() * t / length ** 2)
    return out


def final() -> float:
    """El asiento final de las capas, sin la junta: q H / E_oed."""
    return tz.Q * H / tz.oedometric(tz.E, tz.NU)


def main() -> None:
    print(f"c_v = {cv():.6f} m2/s; capas L = {LOWER} m (abajo) y {UPPER} m (arriba)")
    print(f"cierre de la junta q/kn = {tz.Q / KN:.6e} m; s_inf de las capas = {final():.6f} m")
    for tv, t in zip(TV_UPPER, times()):
        print(f"Tv arriba = {tv}: t = {t:.6f} s; Tv abajo = {cv() * t / LOWER ** 2:.6f}; "
              f"s = {settlement(t):.6f} m; U arriba = {tz.degree(tv):.6f}; "
              f"p/q en y = 0.5 Y_J = {excess(0.5 * Y_J, t):.6f}, "
              f"en y = Y_J + 0.5 L = {excess(Y_J + 0.5 * UPPER, t):.6f}")


if __name__ == "__main__":
    main()
