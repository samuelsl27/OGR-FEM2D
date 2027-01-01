# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
Spec 053, T2: cuánto se aparta de la cuenta a mano un bloque rígido apoyado en pares sueltos, sin usar el programa.

La malla de los casos pone 20 elementos de tres nudos en los 4 m de la base: 41 pares, a s = 0.1 m, con los pesos de
Simpson (Newton-Cotes, como la junta del motor). Aquí el bloque es rígido y cada par es un muelle que se rompe al pasar
de sigma_t. Lo que sale es el error de poner la abertura en pares: la tolerancia del caso tiene que caber por encima.

Las tolerancias, de la separación entre pares y sin mirar ninguna medida:

    longitud comprimida L:      s
    compresión del borde p:     2 N s / L^2, lo que cambia p = 2N/L + sigma_t cuando L cambia s
    factor de seguridad F:      c s / H + 0.01, lo que cambia F = (c L + N tan phi)/H más la tolerancia de su búsqueda;
                                0.01 si la base no se levanta
    al soltar:                  1 % de N/B. Un bloque rígido vuelve a N/B exacto. El del modelo es elástico, y el corte
                                que queda preso entre los pares que se abrieron y los que no (del orden de H/L, con
                                resultante nula) lo deforma: kn B/E por H/L = 0.8 kPa
"""
from __future__ import annotations

import numpy as np

from bloque_a_mano import B, N, TAN, factor, h, length, toe

NX, S = 20, 0.1
X = np.linspace(-B / 2.0, B / 2.0, 2 * NX + 1)
W = np.zeros(2 * NX + 1)
for _e in range(NX):
    W[2 * _e:2 * _e + 3] += B / NX / 6.0 * np.array([1.0, 4.0, 1.0])


def pairs(H: float, sigma_t: float, steps: int = 40, kn: float = 1.0e6):
    """Los pares que siguen unidos y su compresión, con el empuje en pasos y rompiendo solo el más cargado."""
    alive, p = np.ones(len(X), bool), None
    for s in range(1, steps + 1):
        m = H * s / steps * h
        while True:
            k = kn * W[alive]
            x = X[alive]
            a = np.array([[k.sum(), (k * x).sum()], [(k * x).sum(), (k * x * x).sum()]])
            w, t = np.linalg.solve(a, [N, m])
            p = np.where(alive, kn * (w + t * X), np.inf)
            worst = int(p.argmin())
            if -p[worst] <= sigma_t:
                break
            alive[worst] = False
    return alive, np.where(alive, p, 0.0)


def contact(alive) -> float:
    """La longitud comprimida: del borde al punto medio entre el último par unido y el primero abierto."""
    return B if alive.all() else B / 2.0 - X[alive].min() + S / 2.0


def pairs_factor(H: float, sigma_t: float, c: float) -> float:
    f = 1.0
    for _ in range(200):
        new = (c * W[pairs(H, sigma_t / max(f, 1.0))[0]].sum() + N * TAN) / H
        if abs(new - f) < 1e-12:
            break
        f = 0.5 * (f + new)
    return f


def tolerances(H: float, sigma_t: float, c: float) -> tuple[float, float, float]:
    L = length(H, sigma_t)
    if L == B:
        return S, 0.01 * toe(H, sigma_t), 0.01
    return S, 2.0 * N * S / L**2, c * S / H + 0.01


if __name__ == "__main__":
    print("H, sigma_t    L a mano / pares (tolerancia)        borde a mano / pares (tolerancia)")
    for H, st in ((240.0, 0.0), (240.0, 20.0), (240.0, 50.0)):
        alive, p = pairs(H, st)
        tl, tp, _ = tolerances(H, st, 50.0)
        print(f"{H:.0f}, {st:4.0f}     {length(H, st):.4f} / {contact(alive):.4f} m ({tl:.3f})        "
              f"{toe(H, st):.2f} / {p.max():.2f} kPa ({tp:.2f})")
    print("H     F a mano / pares (tolerancia); con c en toda la base; c = 50 kPa, sigma_t = 0")
    for H in (120.0, 180.0, 240.0, 280.0):
        print(f"{H:.0f}   {factor(H, 0.0, 50.0):.4f} / {pairs_factor(H, 0.0, 50.0):.4f} "
              f"({tolerances(H, 0.0, 50.0)[2]:.4f});  {(50.0 * B + N * TAN) / H:.4f}")
