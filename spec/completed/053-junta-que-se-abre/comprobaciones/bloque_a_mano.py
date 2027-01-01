# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
Spec 053, T1.b: las cuentas a mano de los casos nuevos, sin usar el programa.

El bloque: rígido, de base B y alto h, con la resultante vertical N centrada y un empuje H en la cara de arriba, sobre
una junta de rigidez normal kn. En la base, M = H h y e = M / N. La presión es lineal: p en el borde comprimido.

1. Sin tracción (sigma_t = 0), levantado (e > B/6): triángulo de longitud L = 3 (B/2 - e), p = 2N/L.
2. Con tracción frágil: la parte sin abrir acaba en la punta de la grieta, a tracción sigma_t; más allá, nada.
       fuerza:   N = (p - sigma_t) L / 2
       momento:  la resultante está a B/2 - e del borde comprimido; la de un trapecio de p a -sigma_t,
                 a (L/3) (p - 2 sigma_t) / (p - sigma_t)
   Con p = 2N/L + sigma_t, la segunda queda
       L - sigma_t L^2 / (2N) = 3 (B/2 - e),   y se toma la raíz menor.
   No se abre mientras la tracción del borde, 6M/B^2 - N/B, no pasa de sigma_t.
3. El factor de seguridad, F H = c L + N tan(phi) (EM 1110-2-2100, ec. 5-3), con sigma_t / max(F, 1) en L.
4. El salto: una masa p/g por unidad de área apoyada en un muelle kn sale a v0 hacia arriba. Se separa cuando el muelle
   ha perdido su acortamiento x0 = p/kn, con v^2 = v0^2 - (w x0)^2, w^2 = kn g / p; después, tiro vertical. Al volver
   comprime el muelle durante (pi + 2 asen(w x0/v0))/w y sale otra vez con la misma v: nada disipa.
5. El empuje que hace deslizar el bloque (F = 1): c L(H) + N tan(phi) = H.

La fórmula de 2 se comprueba con otro camino: el bloque sobre muchos muelles iguales que se rompen al pasar de sigma_t,
con la carga en pasos y rompiendo solo el más cargado cada vez.
"""
from __future__ import annotations

import math

import numpy as np

B, h, N = 4.0, 2.0, 400.0
TAN = math.tan(math.radians(30.0))


def length(H: float, sigma_t: float, n: float = N) -> float:
    e = H * h / n
    if 6.0 * H * h / B**2 - n / B <= sigma_t:
        return B
    a = 3.0 * (B / 2.0 - e)
    if sigma_t == 0.0:
        return a
    return (1.0 - math.sqrt(1.0 - 2.0 * a * sigma_t / n)) * n / sigma_t


def toe(H: float, sigma_t: float, n: float = N) -> float:
    L = length(H, sigma_t, n)
    return n / B + 6.0 * H * h / B**2 if L == B else 2.0 * n / L + sigma_t


def factor(H: float, sigma_t: float, c: float) -> float:
    f = 1.0
    for _ in range(500):
        f = (c * length(H, sigma_t / max(f, 1.0)) + N * TAN) / H
    return f


def sliding(sigma_t: float, c: float) -> float:
    a, b = 0.0, N * B / (2.0 * h)
    for _ in range(200):
        m = 0.5 * (a + b)
        a, b = (m, b) if c * length(m, sigma_t) + N * TAN > m else (a, m)
    return a


def springs(H: float, sigma_t: float, cells: int = 4000, steps: int = 50, kn: float = 1.0e6) -> float:
    """La longitud sin romper del bloque sobre ``cells`` muelles."""
    x = (np.arange(cells) + 0.5) * B / cells - B / 2.0
    a, alive = kn * B / cells, np.ones(cells, bool)
    for s in range(1, steps + 1):
        m = H * s / steps * h
        while True:
            q = x[alive]
            k = a * np.array([[len(q), q.sum()], [q.sum(), (q * q).sum()]])
            w, t = np.linalg.solve(k, [N, m])
            stress = -kn * (w + t * x)                  # tracción positiva
            stress[~alive] = -np.inf
            worst = int(stress.argmax())
            if stress[worst] <= sigma_t:
                break
            alive[worst] = False
    return alive.sum() * B / cells


if __name__ == "__main__":
    print("longitud sin abrir: fórmula / muelles que se rompen")
    for sigma_t in (0.0, 20.0, 50.0):
        for H in (180.0, 240.0, 300.0, 390.0):
            print(f"  sigma_t={sigma_t:4.0f} H={H:.0f}: {length(H, sigma_t):.4f} / {springs(H, sigma_t):.4f} m; "
                  f"borde comprimido {toe(H, sigma_t):.1f} kPa")
    print("factor de seguridad, c = 50 kPa")
    for H in (120.0, 180.0, 240.0, 280.0):
        print(f"  H={H:.0f}: " + ", ".join(f"sigma_t={s:.0f}: {factor(H, s, 50.0):.3f}" for s in (0.0, 20.0, 50.0)))
    print("empuje que hace deslizar, c = 50 kPa: "
          + ", ".join(f"sigma_t={s:.0f}: {sliding(s, 50.0):.2f} kN/m" for s in (0.0, 50.0)))
    print("con una presión de agua de 30 kPa en toda la junta (N' = 280 kN/m)")
    for H in (120.0, 200.0):
        print(f"  H={H:.0f}: L {length(H, 0.0, 280.0):.3f} m, borde {toe(H, 0.0, 280.0):.1f} kPa")
    kn, p, g, v0 = 1.0e6, 100.0, 9.81, 0.5
    w, x0 = math.sqrt(kn * g / p), p / kn
    v = math.sqrt(v0**2 - (w * x0) ** 2)
    phase = math.asin(w * x0 / v0)
    t = phase / w
    out = t + 2 * v / g + (math.pi + 2 * phase) / w      # el segundo despegue
    print(f"el salto: sube {v * v / (2 * g) * 1e3:.4f} mm sobre el contacto y vuelve a tocar en t = "
          f"{(t + 2 * v / g) * 1e3:.3f} ms; se hunde {(x0 + v0 / w) * 1e3:.4f} mm; a los 130 ms, ya rebotado, "
          f"v = {v - g * (0.130 - out):.4f} m/s")
