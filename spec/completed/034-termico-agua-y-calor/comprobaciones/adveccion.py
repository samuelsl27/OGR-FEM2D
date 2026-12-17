# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The heat carried by the water of cases 088 and 089, outside the program
(spec 034, T1).

1. **The steady conduction and advection of a column** (Bredehoeft and
   Papadopulos 1965, as Kurylyk, McKenzie, MacQuarrie and Voss 2014 deduce it
   again in their Eqs. 21-28): with s the distance along the flow from the
   boundary where the water enters (temperature T_in) to the one it leaves by
   (T_out, at s = L), q the Darcy velocity (m/s) and rho_w c_w the heat of the
   water per volume,

       k T'' - rho_w c_w q T' = 0,   T = T_in + (T_out - T_in) (e^{N s/L} - 1) / (e^N - 1),

   N = rho_w c_w q L / k (their Eq. 23 times L: beta = v_t / alpha = rho_w c_w q
   / k). Checked by finite differences, and against the card's reading (T at
   mid-height 0.89 C with the flow down, 0.11 C with it up).
2. **The cell Peclet number** (deduced here; spec 034, D9): the Galerkin
   equations of linear elements of length h for k T'' - rho_w c_w q T' = 0 at
   an inner node i are (Zienkiewicz and Taylor 2000, Eq. 3.38a, in one
   dimension)

       (-1 - P) T_{i-1} + 2 T_i + (-1 + P) T_{i+1} = 0,   P = rho_w c_w q h / (2 k),

   whose solutions are T_i = A + B r^i with r = (1 + P) / (1 - P): r < 0 when
   P > 1, and the nodal temperatures oscillate (a new extreme at every node)
   whatever the data. Checked by solving the column with P = 0.5, 0.99, 1.01 and
   3.
3. **The Lunardini solution** (Kurylyk et al. 2014, Eq. 33, deduced there from
   the steady state of the thawed zone, their Eqs. 21-32; they show its error
   is of the order of the Stefan number):

       X + (alpha / v_t) [exp(-v_t X / alpha) - 1] = v_t S_T t,
       v_t = q rho_w c_w / C,  alpha = k / C,  S_T = C (T_s - T_f) / (S_wf rho_w theta L)

   (the card of VER-THM-08 writes exp(+v_t X / alpha): an erratum; with + the
   small-velocity limit is not Stefan's X = sqrt(2 S_T alpha t), their Eq. 35).
   Deduced again here (the ODE dX/dt = v_t S_T / (1 - exp(-beta X)), their Eq.
   31, integrated numerically).
4. **The prototype of one dimension**: linear elements, the lumped enthalpy and
   NCZ of spec 033 (``../../033-termico-cambio-de-fase/comprobaciones/
   cambio_de_fase.py``, imported) with the advection matrix of linear elements,
   rho_w c_w q / 2 [[-1, 1], [-1, 1]] per element (the rows of N_i, the columns
   of dN_j/ds). It gives the tolerances of 088 and 089, written before the
   program is measured.

Run: python adveccion.py  (NumPy and SciPy); writes adveccion.txt.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from scipy.sparse import csr_matrix, diags

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location(
    "cambio_de_fase", HERE.parents[1] / "033-termico-cambio-de-fase" / "comprobaciones"
    / "cambio_de_fase.py")
cdf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cdf)

OUT = []


def say(*a):
    OUT.append(" ".join(str(x) for x in a))
    print(OUT[-1], flush=True)


# ------------------------------------------------------------------ 1. steady
def steady_exact(s, length, t_in, t_out, number):
    """T at the distance s along the flow (Bredehoeft and Papadopulos)."""
    if abs(number) < 1e-12:
        return t_in + (t_out - t_in) * s / length
    return t_in + (t_out - t_in) * np.expm1(number * s / length) / math.expm1(number)


def matrices(z, k, rcq):
    """Conduction and advection of linear elements on the nodes ``z`` (the
    coordinate grows along +s; ``rcq`` = rho_w c_w q along +s), and the lumped
    volume of each node."""
    e = np.diff(z)
    n = len(z)
    g = k / e
    main = np.zeros(n)
    main[:-1] += g
    main[1:] += g
    kc = diags([main, -g, -g], [0, 1, -1], format="lil")
    # advection: element rows (N_i) times columns (dN_j/ds): rcq / 2 [[-1, 1], [-1, 1]]
    ka = np.zeros((n, n))
    for i in range(n - 1):
        ka[i, i] += -rcq / 2
        ka[i, i + 1] += rcq / 2
        ka[i + 1, i] += -rcq / 2
        ka[i + 1, i + 1] += rcq / 2
    m = np.zeros(n)
    m[:-1] += 0.5 * e
    m[1:] += 0.5 * e
    return kc.tocsr(), ka, m


def solve_steady(z, k, rcq, t0, t1):
    kc, ka, _m = matrices(z, k, rcq)
    a = kc.toarray() + ka
    n = len(z)
    t = np.zeros(n)
    t[0], t[-1] = t0, t1
    free = np.arange(1, n - 1)
    rhs = -(a[np.ix_(free, [0, n - 1])] @ np.array([t0, t1]))
    t[free] = np.linalg.solve(a[np.ix_(free, free)], rhs)
    return t


def part_1_and_2():
    say("1. The steady conduction and advection of a column (Bredehoeft and Papadopulos 1965;")
    say("   Kurylyk et al. 2014, Eqs. 21-28)")
    rho_w, c_w = 1000.0, 4186.0                         # the card of VER-THM-07
    k, length = 0.01, 0.3
    q = 1.0e-6 * 0.01 / 0.3                             # Ks (h_top - h_base) / L
    number = rho_w * c_w * q * length / k
    say(f"   q = Ks dh / L = {q:.6e} m/s; N = rho_w c_w q L / k = {number:.6f} (the card: 4.186)")
    # y up from the base, T(0) = 0, T(L) = 1; with the flow down the water enters at the top
    y = np.linspace(0.0, length, 2001)
    up = steady_exact(y, length, 0.0, 1.0, number)            # flow up: enters at the base
    down = steady_exact(length - y, length, 1.0, 0.0, number)  # flow down: s = L - y
    say(f"   T(L/2) with the flow up {float(steady_exact(length / 2, length, 0, 1, number)):.6f} C "
        f"(the card: about 0.11); with the flow down "
        f"{float(steady_exact(length / 2, length, 1, 0, number)):.6f} C (the card: about 0.89)")
    for name, t, sign in (("up", up, 1.0), ("down", down, -1.0)):
        h = y[1] - y[0]
        d1 = (t[2:] - t[:-2]) / (2 * h)
        d2 = (t[2:] - 2 * t[1:-1] + t[:-2]) / h ** 2
        res = k * d2 - rho_w * c_w * sign * q * d1
        say(f"   flow {name}: the residual of k T'' - rho_w c_w q_y T' by differences, max "
            f"{np.max(np.abs(res)) / (k * np.max(np.abs(d2))):.2e} (relative); T(0) = {t[0]:.3g}, "
            f"T(L) = {t[-1]:.6g}")
    say("   The Galerkin column of linear elements (the steady solve), |T - exact| at its nodes:")
    for n_el in (15, 30, 60, 120):
        z = np.linspace(0.0, length, n_el + 1)               # z along the flow
        rows = []
        for name, t0, t1 in (("up", 0.0, 1.0), ("down", 1.0, 0.0)):
            t = solve_steady(z, k, rho_w * c_w * q, t0, t1)
            ex = steady_exact(z, length, t0, t1, number)
            rows.append(f"{name} {np.max(np.abs(t - ex)):.2e}")
        p = rho_w * c_w * q * (length / n_el) / (2 * k)
        say(f"     {n_el:4d} elements (cell Peclet {p:.4f}): " + ", ".join(rows) + " C")
    say("")
    say("2. The cell Peclet number: the Galerkin nodes oscillate iff P > 1 (deduced)")
    for p in (0.5, 0.99, 1.01, 3.0):
        n_el = 10
        z = np.linspace(0.0, 1.0, n_el + 1)
        h = z[1]
        rcq = 2 * k * p / h
        t = solve_steady(z, k, rcq, 0.0, 1.0)
        steps = np.diff(t)
        sign_changes = int(np.sum(np.diff(np.sign(steps)) != 0))
        r = (1 + p) / (1 - p)
        say(f"   P = {p:4.2f}: r = (1 + P) / (1 - P) = {r:+.4f}; the nodal steps change sign "
            f"{sign_changes} times; min T = {t.min():+.4f}, max T = {t.max():+.4f} (the data: 0, 1)")
    say("")
    return number


# ------------------------------------------------------------------ 3. Lunardini
def lunardini_front(t, alpha, vt, st):
    """X(t) of Kurylyk et al. (2014), Eq. 33 (the root of the implicit equation)."""
    if t <= 0.0:
        return 0.0
    beta = vt / alpha

    def g(x):
        return x + (math.expm1(-beta * x)) / beta - vt * st * t

    return brentq(g, 1e-12, 10.0, xtol=1e-14)


def part_3():
    say("3. The Lunardini solution (Kurylyk et al. 2014, Eq. 33), VER-THM-08 (their run 10)")
    k, cap = 1.839, 3.201e6
    rho_w, c_w, lf, theta = 1000.0, 4182.0, 334000.0, 0.5
    q = 3.17e-6                                          # Ks times the gradient (11 - 1) / 10
    alpha, vt = k / cap, q * rho_w * c_w / cap
    st = cap * 1.0 / (rho_w * theta * lf)
    say(f"   alpha = {alpha:.6e} m2/s (Kurylyk Table A1: 5.743e-07), v_t = {vt:.6e} m/s, "
        f"S_T = {st:.6f} (theirs: 0.019); q = {q} m/s = {q * 365.25 * 86400:.3f} m/yr")
    beta = vt / alpha
    sol = solve_ivp(lambda _t, x: [vt * st / (-math.expm1(-beta * x[0]))], (1.0, 20 * 86400.0),
                    [math.sqrt(2 * st * alpha * 1.0)], rtol=1e-12, atol=1e-15,
                    dense_output=True)
    for d in (5, 10, 15, 20):
        x = lunardini_front(d * 86400.0, alpha, vt, st)
        say(f"   X({d:2d} d) = {x:.6f} m (Eq. 33); the ODE (Eq. 31) integrated: "
            f"{float(sol.sol(d * 86400.0)[0]):.6f}; Stefan (q = 0): "
            f"{math.sqrt(2 * st * alpha * d * 86400.0):.6f}")
    plus = brentq(lambda x: x + (math.expm1(beta * x)) / beta - vt * st * 20 * 86400.0, 1e-9, 1.0)
    say(f"   with exp(+v_t X / alpha), the card's: X(20 d) = {plus:.6f} m (the card reads about "
        "0.25 m: the erratum is the card's)")
    say("")
    return alpha, vt, st, k, cap, rho_w, c_w, lf, theta, q


# ------------------------------------------------------------------ 4. prototype
def part_4(number, lun):
    say("4. The prototype of one dimension (linear elements, lumped enthalpy, NCZ, advection)")
    # --- 088, transient: 150 days from 0 C, the top at 1 C, the base at 0 C
    rho_w, c_w, k, cap, length = 1000.0, 4186.0, 0.01, 2.5e6, 0.3
    q = 1.0e-6 * 0.01 / 0.3
    say("   Case 088 (VER-THM-07), transient to 150 days, theta = 1, the capacity lumped:")
    for n_el, steps in ((30, 150), (30, 600), (60, 150)):
        for name, t0, t1 in (("up", 0.0, 1.0), ("down", 1.0, 0.0)):
            z = np.linspace(0.0, length, n_el + 1)           # along the flow
            kc, ka, m = matrices(z, k, rho_w * c_w * q)
            a = kc.toarray() + ka
            big_c = np.diag(cap * m)
            t = np.zeros(n_el + 1)
            t[0], t[-1] = t0, t1
            dt = 150 * 86400.0 / steps
            free = np.arange(1, n_el)
            lhs = big_c / dt + a
            for _ in range(steps):
                rhs = big_c @ t / dt
                rhs = rhs - lhs[:, [0, n_el]] @ np.array([t0, t1])
                t[free] = np.linalg.solve(lhs[np.ix_(free, free)], rhs[free])
            ex = steady_exact(z, length, t0, t1, number)
            st_ = solve_steady(z, k, rho_w * c_w * q, t0, t1)
            say(f"     {n_el} elements, {steps} steps, flow {name}: |T(150 d) - exact steady| max "
                f"{np.max(np.abs(t - ex)):.4f} C; |T(150 d) - discrete steady| "
                f"{np.max(np.abs(t - st_)):.4f} C")
    # --- 089: the thaw with advection
    alpha, vt, st, k, cap, rho_w, c_w, lf, theta, q = lun
    say("   Case 089 (VER-THM-08): 2 m, -0.001 C, the top at 1 C, q down; the front where T "
        "first < 0 C")
    mat = cdf.Material(theta=theta, tf=0.0, ts=-0.0005, r=0.0, cap=cap, latent=True, lf=lf,
                       cw=c_w, rho_w=rho_w)
    for n_el, steps in ((200, 80), (400, 20), (400, 80), (400, 320), (800, 80), (1600, 320)):
        z = np.linspace(0.0, 2.0, n_el + 1)                  # depth: along the flow
        kc, ka, m = matrices(z, k, rho_w * c_w * q)
        kmat = (kc + csr_matrix(ka)).tocsr()
        temp = np.full(n_el + 1, -0.001)
        fixed = {0: 1.0, n_el: -0.001}
        t_now, worst, worst_l, passes = 0.0, 0.0, 0.0, 0
        cdf.UNCONVERGED = 0
        fronts, latent = [], []
        f0 = mat.f(temp)
        for end in (5, 10, 15, 20):
            sizes = np.full(steps // 4, (end * 86400.0 - t_now) / (steps // 4))
            for dt in sizes:
                temp, o, _i = cdf.ncz_step(mat, m, lambda _t: kmat, temp, dt, fixed, tol=1e-6)
                passes += o
                t_now += dt
            j = int(np.argmax(temp < 0.0))
            zf = z[j - 1] + (z[j] - z[j - 1]) * temp[j - 1] / (temp[j - 1] - temp[j])
            x = lunardini_front(t_now, alpha, vt, st)
            fronts.append(zf)
            worst = max(worst, abs(zf - x) / x)
            # the front of the latent heat: the thawed water per unit area over theta
            # (the lumped volumes: what the balance's latent part gives, spec 033, D16)
            xl = float(np.sum(m * (mat.f(temp) - f0)))
            latent.append(xl)
            worst_l = max(worst_l, abs(xl - x) / x)
        say(f"     {n_el} elements, {steps} steps in 20 d: the front (T = 0) at 5, 10, 15, 20 d = "
            + ", ".join(f"{f:.5f}" for f in fronts) + f" m, |X - Lunardini| / X max "
            f"{worst * 100:.3f} %; the front of the latent heat = "
            + ", ".join(f"{f:.5f}" for f in latent) + f" m, max {worst_l * 100:.3f} % "
            f"({passes} outer passes, {cdf.UNCONVERGED} not converged)")


def main():
    say("Spec 034, the heat carried by the water outside the program (cases 088 and 089)")
    say("")
    number = part_1_and_2()
    lun = part_3()
    part_4(number, lun)
    Path(__file__).with_suffix(".txt").write_text("\n".join(OUT) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
