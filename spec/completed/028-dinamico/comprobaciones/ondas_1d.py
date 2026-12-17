# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Spec 028, T0b: un prototipo de una dimensión, sin el programa, para comprobar las
soluciones cerradas de los casos y estimar, ANTES de medir el programa, el error de
la discretización con el que se escriben sus tolerancias.

* la barra (casos 070, 071 y 073): elementos lineales o cuadráticos, masa
  consistente, Newmark (Zienkiewicz y Taylor 2000, ecs. 18.62-18.69);
* la cavidad esférica (caso 074): la ecuación radial con simetría esférica
  (Jaeger, Cook y Zimmerman 2007, ecs. 11.130-11.132), elementos cuadráticos en r,
  con el amortiguador rho c_L en el contorno lejano;
* el oscilador (caso 072): su solución cerrada contra la integración numérica de
  SciPy (RK de orden 8) de su ecuación.

    .venv/Scripts/python spec/completed/028-dinamico/comprobaciones/ondas_1d.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import splu

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tests"))
import _dynamics_028 as ref  # noqa: E402  (las referencias cerradas, sin el programa)

G3 = ((-math.sqrt(0.6), 5 / 9), (0.0, 8 / 9), (math.sqrt(0.6), 5 / 9))


def shapes(order, xi):
    if order == 1:
        return np.array([(1 - xi) / 2, (1 + xi) / 2]), np.array([-0.5, 0.5])
    return (np.array([xi * (xi - 1) / 2, 1 - xi * xi, xi * (xi + 1) / 2]),
            np.array([xi - 0.5, -2 * xi, xi + 0.5]))


def line(x0, x1, n, order):
    nodes = np.linspace(x0, x1, n * order + 1)
    return nodes, [tuple(range(e * order, e * order + order + 1)) for e in range(n)]


def matrices(nodes, elements, order, rho, stiff, spherical=None):
    """M y K; ``spherical`` = (lambda, G): la ecuación radial, el volumen r^2 dr."""
    n = len(nodes)
    m, k = lil_matrix((n, n)), lil_matrix((n, n))
    for e in elements:
        x = nodes[list(e)]
        for xi, w in G3:
            f, df = shapes(order, xi)
            j = df @ x
            r = f @ x
            b = df / j
            jac = w * j * (r * r if spherical else 1.0)
            me = rho * np.outer(f, f) * jac
            if spherical:
                lam, g = spherical
                d = np.array([[lam + 2 * g, 2 * lam], [2 * lam, 4 * (lam + g)]])
                bb = np.vstack([b, f / r])
                ke = bb.T @ d @ bb * jac
            else:
                ke = stiff * np.outer(b, b) * jac
            for a, i in enumerate(e):
                for c, l in enumerate(e):
                    m[i, l] += me[a, c]
                    k[i, l] += ke[a, c]
    return m.tocsr(), k.tocsr()


def newmark(m, c, k, f, u0, v0, dt, steps, fixed=(), beta=0.25, gamma=0.5, given=None):
    """La historia (pasos + 1, n). ``given(t)``: los desplazamientos de ``fixed``."""
    n = m.shape[0]
    free = np.setdiff1d(np.arange(n), fixed)
    a_eff = (k + m / (beta * dt * dt) + c * (gamma / (beta * dt))).tocsr()
    lu = splu(a_eff[free][:, free].tocsc())
    u, v = u0.copy(), v0.copy()
    a = np.zeros(n)
    r = f(0.0) - k @ u - c @ v
    a[free] = splu(m[free][:, free].tocsc()).solve(r[free])
    out = [u.copy()]
    for s in range(1, steps + 1):
        t = s * dt
        du = np.zeros(n)
        a_p = -v / (beta * dt) - (1 / (2 * beta) - 1) * a
        v_p = (1 - gamma / beta) * v + dt * (1 - gamma / (2 * beta)) * a
        if given is not None:
            du[list(fixed)] = given(t) - u[list(fixed)]
            # el movimiento impuesto, por diferencias (D9 de la spec)
            vn = du[list(fixed)] / dt
            an = (vn - v[list(fixed)]) / dt
        r = f(t) - k @ (u + du) - m @ a_p - c @ v_p
        if given is not None:
            fx = list(fixed)
            r -= m[:, fx] @ (an - a_p[fx]) + c[:, fx] @ (vn - v_p[fx])
        du[free] = lu.solve(r[free])
        a = a_p + du / (beta * dt * dt)
        v = v_p + gamma * du / (beta * dt)
        if given is not None:
            v[fx], a[fx] = vn, an
        u = u + du
        out.append(u.copy())
    return np.array(out)


def report(name, t, got, exact, size):
    e = got - exact
    print(f"  {name}: max {abs(e).max() / size:.3%}, rms {math.sqrt((e ** 2).mean()) / size:.3%}")


def main():
    print("070, la columna que cae por su peso (top):")
    d = ref.COLUMN
    for order, n, dt in ((1, 10, 1e-3), (2, 10, 1e-3), (2, 10, 5e-4), (2, 20, 5e-4)):
        nodes, els = line(0, d["L"], n, order)
        m, k = matrices(nodes, els, order, d["rho"], d["E"])
        g = np.asarray(m @ np.ones(len(nodes))) * -d["g"]
        steps = round(1.0 / dt)
        h = newmark(m, 0 * m, k, lambda t: g, 0 * nodes, 0 * nodes, dt, steps, (0,))[:, -1]
        t = np.arange(steps + 1) * dt
        exact = np.array([ref.column_top(x) for x in t])
        report(f"orden {order}, n={n}, dt={dt}", t, h, exact, abs(exact).max())
        print("      periodo", ref.period_of_minima(t, h), "de", 4 * d["L"] / d["c"],
              " minimo", h.min(), "de", exact.min())
    print("071, la barra con velocidad inicial (a 0.5 m del apoyo):")
    d = ref.BAR
    for order, n, dt, b, gm in ((1, 21, 1e-3, .25, .5), (2, 21, 1e-3, .25, .5),
                                (2, 42, 5e-4, .25, .5), (2, 84, 2.5e-4, .25, .5),
                                (2, 42, 5e-4, .3025, .6)):
        nodes, els = line(0, d["L"], n, order)
        m, k = matrices(nodes, els, order, d["rho"], d["E"])
        v0 = np.ones(len(nodes)) * d["v0"]
        v0[0] = 0
        steps = round(1.0 / dt)
        p = int(np.argmin(abs(nodes - d["x"])))
        h = newmark(m, 0 * m, k, lambda t: 0 * nodes, 0 * nodes, v0, dt, steps, (0,), b, gm)[:, p]
        t = np.arange(steps + 1) * dt
        exact = np.array([ref.bar(d["x"], x) for x in t])
        report(f"orden {order}, n={n}, dt={dt}, beta={b}", t, h, exact, d["v0"] * d["x"] / d["c"])
        print("      meseta", ref.plateau(t, h), "periodo", ref.bar_period(t, h), "de",
              4 * d["L"] / d["c"])
    print("073, la onda S (el punto medio):")
    d = ref.SHEAR
    for order, n, dt, b, gm in ((1, 40, 2e-3, .25, .5), (2, 20, 2e-3, .25, .5),
                                (2, 40, 1e-3, .25, .5), (2, 40, 1e-3, .3025, .6),
                                (2, 80, 5e-4, .25, .5)):
        nodes, els = line(0, d["L"], n, order)
        m, k = matrices(nodes, els, order, d["rho"], d["G"])
        mid = int(np.argmin(abs(nodes - d["L"] / 2)))
        steps = round(1.1 / dt)
        t = np.arange(steps + 1) * dt
        for kind in ("fixed", "absorbing"):
            c = (0 * m).tolil()
            fixed = [0]
            if kind == "fixed":
                fixed.append(len(nodes) - 1)
            else:
                c[-1, -1] = d["rho"] * d["c"]
            h = newmark(m, c.tocsr(), k, lambda t: 0 * nodes, 0 * nodes, 0 * nodes, dt, steps,
                        tuple(fixed), b, gm,
                        given=lambda t: np.array([d["U"]] + [0.0] * (len(fixed) - 1)))[:, mid]
            print(f"  orden {order}, n={n}, dt={dt}, beta={b}, {kind}:", ref.shear_levels(t, h, kind))
    print("074, la cavidad esférica:")
    d = ref.BLAST
    for rout, n, dt in ((100.0, 45, 1e-4), (100.0, 90, 5e-5), (100.0, 180, 2.5e-5),
                        (400.0, 390, 5e-5)):
        nodes, els = line(d["r0"], rout, n, 2)
        m, k = matrices(nodes, els, 2, d["rho"], 0.0, (d["lam"], d["G"]))
        c = (0 * m).tolil()
        c[-1, -1] = d["rho"] * d["cL"] * rout ** 2
        f = np.zeros(len(nodes))
        f[0] = d["p0"] * d["r0"] ** 2
        steps = round(d["end"] / dt)
        h = newmark(m, c.tocsr(), k, lambda t: f, 0 * nodes, 0 * nodes, dt, steps)
        t = np.arange(steps + 1) * dt
        for r in d["points"]:
            got = np.array([np.interp(r, nodes, row) for row in h])
            exact = np.array([ref.blast(r, x) for x in t])
            report(f"R={rout:g}, n={n}, dt={dt}, r={r}", t, got, exact, abs(exact).max())
    print("072, el oscilador: la forma cerrada contra RK8")
    for xi in (0.0, ref.OSC["xi"]):
        o = ref.OSC
        t = np.linspace(0, 0.25, 251)
        s = solve_ivp(lambda t, y: [y[1], (o["P"] * math.sin(o["w"] * t) - o["K"] * y[0]
                                           - 2 * xi * math.sqrt(o["K"] * o["M"]) * y[1]) / o["M"]],
                      (0, 0.25), [0, 0], method="DOP853", rtol=1e-12, atol=1e-15, t_eval=t)
        exact = np.array([ref.oscillator(x, xi) for x in t])
        print(f"  xi={xi}: max {abs(s.y[0] - exact).max():.2e} de {abs(exact).max():.4f}")


if __name__ == "__main__":
    main()
