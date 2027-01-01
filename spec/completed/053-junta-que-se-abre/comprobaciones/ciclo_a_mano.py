# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
Spec 053, T2: el ciclo de abrir y cerrar una junta, a mano, sin usar el programa.

Dos bloques elásticos de 1 x 1 m, uno sobre otro, con la junta entre ellos. El de abajo, con u = 0 en todos sus nudos y
v = 0 en la base; el de arriba, con u = ux en todos sus nudos y v = uz en la cara de arriba. El campo es uniforme: la
junta y los dos bloques son tres muelles en serie, y el deslizamiento es ux.

La normal, con psi = 0, sale solo de la posición de las caras (Cerfontaine y otros 2015, ecs. 2, 5 y 6; con sigma_t, la
junta que no se ha abierto tira hasta sigma_t):

    juntas las caras:    sigma = k uz,   k = 1 / (1/kn + 2/M),   M = E (1 - nu) / ((1 + nu)(1 - 2 nu))
    abierta:             sigma = 0 y los bloques sin tensión: el hueco es uz

El corte, con las caras juntas, sube con ks hasta su resistencia; abierta es 0, y al cerrarse empieza en 0:

    Mohr-Coulomb:        c - sigma tan(phi)  (tracción positiva); si la alcanza y hay residual, la residual desde ahí
    Barton y Choubey:    |sigma| tan(phi_r + JRC log10(JCS / |sigma|)), hasta 70 grados
"""
from __future__ import annotations

import math

KN = KS = 1.0e7                    # kPa/m
E, NU = 5.0e7, 0.01                # kPa
M = E * (1.0 - NU) / ((1.0 + NU) * (1.0 - 2.0 * NU))
K = 1.0 / (1.0 / KN + 2.0 / M)

#: ux y uz de la cara de arriba, en mm, y qué pasa
PASOS = [(0.0, -0.3, "se comprime"), (0.1, -0.3, "corte"), (0.25, -0.3, "más corte"),
         (0.25, 0.1, "se abre"), (0.5, 0.1, "se mueve abierta"), (0.5, -0.1, "se cierra"),
         (0.5, -0.3, "se comprime"), (0.55, -0.3, "corte"), (0.7, -0.3, "más corte"),
         (0.7, -0.6, "se comprime"), (0.7, 0.0005, "tira hacia arriba"), (0.7, -0.3, "se comprime")]

VARIANTES = {
    "mc": dict(c=10.0, phi=30.0, st=0.0),
    "mc_traccion": dict(c=10.0, phi=30.0, st=5.0),
    "mc_residual": dict(c=10.0, phi=30.0, st=0.0, c_r=5.0, phi_r=20.0, st_r=0.0),
    "barton_bandis": dict(jrc=10.0, jcs=1.0e5, phi_r=30.0),
}


def resistencia(v: dict, sigma: float, marcada: bool) -> float:
    if "jrc" in v:
        p = -sigma
        if p <= 0.0:
            return 0.0
        g = v["phi_r"] + (v["jrc"] * math.log10(v["jcs"] / p) if p < v["jcs"] else 0.0)
        return p * math.tan(math.radians(min(g, 70.0)))
    c, phi = (v["c_r"], v["phi_r"]) if marcada else (v["c"], v["phi"])
    return c - sigma * math.tan(math.radians(phi))


def ciclo(v: dict) -> list[dict]:
    """sigma y tau (kPa), el salto normal y el hueco (m) y el modo tras cada paso."""
    out, ux0, tau, abierta, marcada = [], 0.0, 0.0, False, False
    for ux, uz, _que in PASOS:
        ux, uz = ux * 1e-3, uz * 1e-3
        st = 0.0 if "jrc" in v else (v["st_r"] if marcada else v["st"])
        sigma = K * uz
        # abierta sigue abierta mientras quede hueco; cerrada se abre al pasar de sigma_t
        abierta = uz > 0.0 if abierta else sigma > st
        if abierta:
            sigma, tau, modo = 0.0, 0.0, "abierta"
            marcada = marcada or "c_r" in v
        else:
            tau, modo = tau + KS * (ux - ux0), "elastica"
            if abs(tau) > resistencia(v, sigma, marcada):
                marcada = marcada or "c_r" in v
                tau, modo = math.copysign(resistencia(v, sigma, marcada), tau), "desliza"
        ux0 = ux
        out.append(dict(sigma=sigma, tau=tau, salto=uz if abierta else sigma / KN,
                        hueco=uz if abierta else 0.0, modo=modo))
    return out


if __name__ == "__main__":
    print(f"k de la junta con los dos bloques: {K:.6g} kPa/m")
    for nombre, v in VARIANTES.items():
        print(f"\n{nombre}: {v}\n     ux       uz     sigma         tau      hueco (mm)")
        for (ux, uz, que), r in zip(PASOS, ciclo(v)):
            print(f"  {ux:5.2f}  {uz:7.4f}  {r['sigma']:10.4f}  {r['tau']:10.4f}  {r['hueco'] * 1e3:8.4f}  "
                  f"{r['modo']:9s} {que}")
