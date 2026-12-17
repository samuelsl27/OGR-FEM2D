# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Spec 036, T1 (caso 093): la onda plana de corte a través de una junta horizontal, en
forma cerrada, y un prototipo de una dimensión, sin el programa, con la malla y el paso
del caso, para escribir su tolerancia ANTES de medir el programa.

**La onda plana** (Jaeger, Cook y Zimmerman 2007, ecs. 11.9, 11.22 y 11.25): en un medio
de densidad rho y módulo G, c_T = sqrt(G / rho) y, en una onda que viaja, |tau| = Z |v|,
Z = rho c_T.

**Deducción** (sin fuente en la carpeta: Schoenberg 1980 no está). La columna con la base
rígida que se mueve, la junta a la altura h_j y la cabeza absorbente. Llega a la junta la
incidente v_i (sube); vuelve la reflejada v_r (baja) y pasa la transmitida v_t (sube).
La tracción de la junta es la de cada lado: Z (v_i - v_r) = Z v_t = tau, y la cara de
abajo se mueve con v_i + v_r = 2 v_i - v_t; el salto crece con (2 v_i - v_t) - v_t.

* **Junta elástica**, tau = k_s [[u]]: Z dv_t/dt = k_s (2 v_i - 2 v_t), es decir,
  tau_c dv_t/dt + v_t = v_i con tau_c = Z / (2 k_s). Con la rampa v_i = v0 min(t/t_r, 1)
  (t desde que llega):
      v_t = (v0/t_r) [t - tau_c (1 - exp(-t/tau_c))]                      (t <= t_r)
      v_t = v0 [1 - (tau_c/t_r) exp(-t/tau_c) (exp(t_r/tau_c) - 1)]          (t > t_r)
  (en armónico, |T| = 1/sqrt(1 + (omega Z / 2 k_s)^2)).
* **Junta que desliza** con phi = 0 y cohesión c, rígida hasta entonces (k_s -> oo):
  pegada mientras Z v_i <= c, y entonces tau = c: v_t = min(v_i, c / Z).

La cabeza absorbente (el amortiguador Z, exacto en incidencia normal) deja salir v_t sin
reflejo: v_cabeza(t) = v_t(t - H/c_T) con t desde que la base empieza a moverse. Vale hasta
que el reflejo de la junta, tras rebotar en la base rígida, vuelve a la junta (3 h_j / c_T)
y sube a la cabeza: t < (3 h_j + H - h_j) / c_T.

**El prototipo**: elementos cuadráticos de 0.5 m (los de la columna del caso, 4 x 80
cuadrados partidos en T6, vistos en una dimensión), masa consistente, Newmark beta = 1/4,
gamma = 1/2 (Zienkiewicz y Taylor 2000, ecs. 18.62-18.69), la base con la velocidad
integrada por el trapecio, la junta como un resorte entre dos nudos (con su retorno de
Coulomb en la que desliza) y la cabeza con su amortiguador; Newton en cada paso.

    .venv/Scripts/python spec/completed/036-xfem-agua-y-dinamico/comprobaciones/onda_por_junta.py

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
import os

if __name__ == "__main__":
    # un hilo, solo al correrlo como guion: con sistemas pequeños, los hilos de BLAS se
    # estorban con otra carga en el equipo (medido); importado (los tests), no toca nada
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402

#: el caso 093 (el material del 073)
E, NU, GAMMA, G_ACC = 20000.0, 0.25, 20.0, 9.81
H, H_J, V0, T_R = 40.0, 20.25, 0.1, 0.05
DT, SIZE = 1e-3, 0.5
RHO = GAMMA / G_ACC
SHEAR = E / (2.0 * (1.0 + NU))
C_T = math.sqrt(SHEAR / RHO)
Z = RHO * C_T
#: las variantes: (nombre, ley, k, c)
TAU_C = 0.05
K_ELASTIC = Z / (2.0 * TAU_C)
K_RIGID = 1e6
VARIANTS = (("a_elastica", "elastic", K_ELASTIC, None),
            ("b_desliza", "coulomb", K_RIGID, 5.0),
            ("c_pegada", "coulomb", K_RIGID, 50.0))
#: la ventana de la cabeza: sin el frente (0.1 s) y antes del reflejo
WINDOW = (H / C_T + 0.1, H / C_T + 0.5)


def incident(t: float) -> float:
    """La velocidad de la base: la rampa."""
    return V0 * min(max(t, 0.0) / T_R, 1.0)


def transmitted(t: float, law: str, k: float, c: float | None) -> float:
    """v_t a t desde que la rampa llega a la junta (forma cerrada)."""
    if t <= 0.0:
        return 0.0
    if law == "coulomb":
        return min(incident(t), c / Z)
    tc = Z / (2.0 * k)
    if t <= T_R:
        return (V0 / T_R) * (t - tc * (1.0 - math.exp(-t / tc)))
    return V0 * (1.0 - (tc / T_R) * math.exp(-t / tc) * (math.exp(T_R / tc) - 1.0))


def head(t: float, law: str, k: float, c: float | None) -> float:
    """La velocidad de la cabeza en forma cerrada (t desde que se mueve la base)."""
    return transmitted(t - H / C_T, law, k, c)


# ------------------------------------------------------------------ prototipo
G3 = ((-math.sqrt(0.6), 5 / 9), (0.0, 8 / 9), (math.sqrt(0.6), 5 / 9))


def _quadratic(xi):
    return (np.array([xi * (xi - 1) / 2, 1 - xi * xi, xi * (xi + 1) / 2]),
            np.array([xi - 0.5, -2 * xi, xi + 0.5]))


def prototype(law: str, k: float, c: float | None, size: float = SIZE, dt: float = DT,
              t_end: float = WINDOW[1] + 0.01):
    """(tiempos, velocidad de la cabeza) del prototipo de una dimensión."""
    # la malla del caso tiene filas de 0.5 m y la junta corta una por la mitad: en una
    # dimensión, la junta está entre dos elementos, el de abajo y el de arriba de 0.25 m
    n_low = int(round(H_J / size))                      # elementos enteros de abajo
    xs_low = list(np.linspace(0.0, n_low * size, 2 * n_low + 1))
    rest = H_J - n_low * size
    if rest > 1e-9:
        xs_low += [n_low * size + rest / 2, H_J]
    n_up_whole = int(round((H - H_J - (size - rest)) / size))
    first = size - rest if rest > 1e-9 else 0.0
    xs_up = [H_J]
    if first > 1e-9:
        xs_up += [H_J + first / 2, H_J + first]
    top0 = xs_up[-1]
    xs_up += list(np.linspace(top0, H, 2 * n_up_whole + 1))[1:]
    nodes = np.array(xs_low + xs_up)
    n = len(nodes)
    low_last = len(xs_low) - 1                          # el nudo de abajo de la junta
    up_first = low_last + 1                             # el de arriba (la copia)
    elements = []
    for a in range(0, low_last, 2):
        elements.append((a, a + 1, a + 2))
    for a in range(up_first, n - 1, 2):
        elements.append((a, a + 1, a + 2))
    m, kk = np.zeros((n, n)), np.zeros((n, n))
    for el in elements:
        x = nodes[list(el)]
        for xi, w in G3:
            f, df = _quadratic(xi)
            j = df @ x
            b = df / j
            m[np.ix_(el, el)] += RHO * np.outer(f, f) * w * j
            kk[np.ix_(el, el)] += SHEAR * np.outer(b, b) * w * j
    damp = np.zeros((n, n))
    damp[n - 1, n - 1] = Z
    beta, gamma = 0.25, 0.5
    u, v, a = np.zeros(n), np.zeros(n), np.zeros(n)
    slip = 0.0
    free = np.arange(1, n)
    times, heads = [0.0], [0.0]
    t = 0.0
    lhs_base = m / (beta * dt * dt) + gamma * damp / (beta * dt) + kk
    while t < t_end - 1e-12:
        t1 = t + dt
        u1 = u.copy()
        # la base: la velocidad por el trapecio
        vb1 = incident(t1)
        u1[0] = u[0] + 0.5 * dt * (incident(t) + vb1)
        for _it in range(50):
            a1 = (u1 - u) / (beta * dt * dt) - v / (beta * dt) - (0.5 / beta - 1.0) * a
            v1 = v + dt * ((1.0 - gamma) * a + gamma * a1)
            r = -(m @ a1 + damp @ v1 + kk @ u1)
            jump = u1[up_first] - u1[low_last]
            trial = k * (jump - slip)
            if law == "coulomb" and abs(trial) > c:
                tau, kt = math.copysign(c, trial), 0.0
            else:
                tau, kt = trial, k
            r[low_last] += tau
            r[up_first] -= tau
            lhs = lhs_base.copy()
            lhs[low_last, low_last] += kt
            lhs[up_first, up_first] += kt
            lhs[low_last, up_first] -= kt
            lhs[up_first, low_last] -= kt
            du = np.linalg.solve(lhs[np.ix_(free, free)], r[free])
            u1[free] += du
            if np.max(np.abs(du)) <= 1e-12 * max(np.max(np.abs(u1)), 1e-12):
                break
        a1 = (u1 - u) / (beta * dt * dt) - v / (beta * dt) - (0.5 / beta - 1.0) * a
        v1 = v + dt * ((1.0 - gamma) * a + gamma * a1)
        jump = u1[up_first] - u1[low_last]
        trial = k * (jump - slip)
        if law == "coulomb" and abs(trial) > c:
            slip = jump - math.copysign(c, trial) / k
        u, v, a, t = u1, v1, a1, t1
        times.append(t)
        heads.append(v[n - 1])
    return np.array(times), np.array(heads)


def error(law: str, k: float, c: float | None, **kw) -> float:
    """El mayor |v_cabeza - forma cerrada| en la ventana, sobre v0."""
    ts, vs = prototype(law, k, c, **kw)
    sel = (ts >= WINDOW[0]) & (ts <= WINDOW[1])
    exact = np.array([head(t, law, k, c) for t in ts[sel]])
    return float(np.max(np.abs(vs[sel] - exact)) / V0)


def main() -> None:
    print(f"c_T = {C_T:.6f} m/s, Z = {Z:.6f} kPa s/m, k elástica = {K_ELASTIC:.6f} kPa/m")
    print(f"ventana de la cabeza: {WINDOW[0]:.6f} a {WINDOW[1]:.6f} s; el reflejo llega a "
          f"{(3 * H_J + H - H_J) / C_T:.6f} s")
    for name, law, k, c in VARIANTS:
        level = head(WINDOW[1], law, k, c)
        print(f"{name}: v_cabeza al final de la ventana = {level:.8f} m/s "
              f"({level / V0:.6f} v0)")
        for size, dt in ((SIZE, DT), (SIZE / 2, DT / 2)):
            print(f"   prototipo h = {size} m, dt = {dt} s: error {error(law, k, c, size=size, dt=dt):.3e} v0")


if __name__ == "__main__":
    main()
