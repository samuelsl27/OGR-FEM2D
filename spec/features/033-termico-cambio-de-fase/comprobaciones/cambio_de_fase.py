# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The phase change of cases 084 and 085, outside the program (spec 033, T1).

1. **Neumann** (one front, a sharp change at T_m), freezing and thawing,
   deduced again (Tubini, Gruber and Rigon 2021, ap. E, has two errata: B with
   erf in (E5) and erfc in (E8); alpha_w where lambda_w goes in (E7)). Medium 1
   next to the surface (temperature T_s from t = 0), medium 2 beyond (initially
   T_0), the front X = 2 lam sqrt(a1 t):

       T1 = T_s + (T_m - T_s) erf(z / 2 sqrt(a1 t)) / erf(lam)
       T2 = T_0 + (T_m - T_0) erfc(z / 2 sqrt(a2 t)) / erfc(lam sqrt(a1 / a2))

   and the Stefan condition at X, the latent heat L_v (J/m3) that the front
   takes or gives per unit of its advance:

       s (k1 T1'(X) - k2 T2'(X)) = L_v dX/dt,   s = sign(T_m - T_s)

   (freezing, s = +1: the heat the front gives goes to the cold surface;
   thawing, s = -1: the heat that arrives melts the ice). Checked by finite
   differences: the heat equation in each zone, T = T_m at X, and the Stefan
   condition.
2. **Lunardini** (three zones; the unfrozen water linear between the liquidus
   T_f and the solidus T_m), as McKenzie et al. (2007) and Tubini et al. (ap.
   F) give it, deduced again from its conditions: the continuity of T and of
   the flux at X1 (solidus) and X (liquidus), with no latent jump (the latent
   heat is in the apparent capacity of the middle zone, (F4)). F3 has psi where
   gamma goes, and the first member of F8 is badly typeset: the equations are
   solved here from the conditions and psi, gamma compared with Table F1.
3. **The prototype of one dimension**: linear elements, the capacity lumped
   (half of each element to each node: the diagonal scaling of a two-node
   element), the enthalpy h(T) = C_T(T)(T - T_ref) + rho_w L theta f(T) of
   each node (spec 033, D3, D5), implicit Euler, solved by NCZ (Tubini et al.
   2021, Eqs. 17-26) with Picard on the conductivity (ap. C). A column of Q4
   with adiabatic sides is this element: its error is the program's. It gives
   the tolerances of 084 and 085, written before the program is measured.

Run: python cambio_de_fase.py  (NumPy and SciPy); writes cambio_de_fase.txt.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.sparse import diags
from scipy.sparse.linalg import spsolve
from scipy.special import erf, erfc

OUT = []
UNCONVERGED = 0  # steps whose outer iteration did not reach the tolerance


def say(*a):
    OUT.append(" ".join(str(x) for x in a))
    print(OUT[-1], flush=True)


# ------------------------------------------------------------------- Neumann
def neumann(k1, c1, k2, c2, lv, ts, tm, t0):
    """(lam, T(z, t), X(t)) of the one-front problem (see 1.)."""
    a1, a2 = k1 / c1, k2 / c2
    s = 1.0 if tm > ts else -1.0

    def stefan(lam):
        g1 = k1 * (tm - ts) * math.exp(-lam * lam) / (math.erf(lam) * math.sqrt(math.pi * a1))
        r = lam * math.sqrt(a1 / a2)
        g2 = -k2 * (tm - t0) * math.exp(-r * r) / (math.erfc(r) * math.sqrt(math.pi * a2))
        return s * (g1 - g2) - lv * lam * math.sqrt(a1)

    lam = brentq(stefan, 1e-9, 4.0, xtol=1e-15)

    def temperature(z, t):
        z = np.asarray(z, dtype=float)
        x = 2.0 * lam * math.sqrt(a1 * t)
        one = ts + (tm - ts) * erf(z / (2.0 * np.sqrt(a1 * t))) / math.erf(lam)
        two = t0 + (tm - t0) * erfc(z / (2.0 * np.sqrt(a2 * t))) / math.erfc(lam * math.sqrt(a1 / a2))
        return np.where(z <= x, one, two)

    return lam, temperature, (lambda t: 2.0 * lam * math.sqrt(a1 * t))


def check_neumann(name, k1, c1, k2, c2, lv, ts, tm, t0, t):
    lam, temp, front = neumann(k1, c1, k2, c2, lv, ts, tm, t0)
    x = front(t)
    h = 1e-4 * max(x, 1e-3)
    dt = 1e-5 * t
    # the heat equation inside each zone
    res = []
    for z, k, c in ((0.5 * x, k1, c1), (1.5 * x, k2, c2)):
        tz = (temp(z + h, t) - 2 * temp(z, t) + temp(z - h, t)) / h ** 2
        tt = (temp(z, t + dt) - temp(z, t - dt)) / (2 * dt)
        res.append(abs(c * tt - k * tz) / max(abs(c * tt), 1e-30))
    # T = T_m at X and the Stefan condition
    g1 = (temp(x - h, t) - temp(x - 2 * h, t)) / h
    g2 = (temp(x + 2 * h, t) - temp(x + h, t)) / h
    s = 1.0 if tm > ts else -1.0
    dxdt = (front(t + dt) - front(t - dt)) / (2 * dt)
    stefan = abs(s * (k1 * g1 - k2 * g2) - lv * dxdt) / (lv * dxdt)
    say(f"   {name}: lambda = {lam:.12f}; X({t:.6g} s) = {x:.9f} m")
    say(f"     heat equation (relative residual, zones 1 and 2) = {res[0]:.2e}, {res[1]:.2e}")
    say(f"     T(X) - T_m = {float(temp(x, t)) - tm:.2e} C; Stefan (relative, first-order "
        f"differences) = {stefan:.2e}")
    return lam, temp, front


# ------------------------------------------------------------------- Lunardini
def lunardini(l1, c1, l2, c2, l3, c3, gd, lf, dxi, ts, tm, tf, t0):
    """(psi, gamma, T(x, t), X1(t), X(t)) of the three-zone problem."""
    a1, a3 = l1 / c1, l3 / c3
    a4 = l2 / (c2 + gd * lf * dxi / (tf - tm))                      # (F4)

    # T1 = ts + (tm - ts) erf(x / 2 sqrt(a1 t)) / erf(psi)
    # T2 = tf + (tm - tf) (erfc(x / 2 sqrt(a4 t)) - erfc(gam)) / (erfc(r1) - erfc(gam))
    #      (the erf form of F2 written with erfc: erf(u) - erf(g) = erfc(g) - erfc(u),
    #      exact and without the loss of erf(5.6) - erf(5.4) to the rounding)
    # T3 = t0 + (tf - t0) erfc(x / 2 sqrt(a3 t)) / erfc(r3)
    # r1 = psi sqrt(a1 / a4) and r3 = gam sqrt(a4 / a3), the arguments at X1 and X.
    # The fluxes k T' (times sqrt(pi t)), with erfc(r) = erfcx(r) exp(-r^2):
    from scipy.special import erfcx

    def q1(psi):
        return l1 * (tm - ts) * math.exp(-psi ** 2) / (math.erf(psi) * math.sqrt(a1))

    def q2(psi, gam, at_x1):
        r1 = psi * math.sqrt(a1 / a4)
        # exp(-u^2) / (erfc(r1) - erfc(gam)) at u = r1 (X1) or u = gam (X)
        if at_x1:
            den = erfcx(r1) - erfcx(gam) * np.exp(r1 * r1 - gam * gam)
        else:
            with np.errstate(over="ignore"):
                den = erfcx(r1) * np.exp(gam * gam - r1 * r1) - erfcx(gam)
        return -l2 * (tm - tf) / (den * math.sqrt(a4))     # d erfc(u)/du = -2 exp(-u^2)/sqrt(pi)

    def q3(gam):
        r3 = gam * math.sqrt(a4 / a3)
        return -l3 * (tf - t0) / (erfcx(r3) * math.sqrt(a3))

    def gamma_of(psi):
        r1 = psi * math.sqrt(a1 / a4)
        g = lambda gam: q2(psi, gam, False) - q3(gam)
        lo, hi = r1 * (1 + 1e-12) + 1e-12, r1 + 20.0
        return brentq(g, lo, hi, xtol=1e-15)

    psi = brentq(lambda p: q1(p) - q2(p, gamma_of(p), True), 1e-6, 3.0, xtol=1e-15)
    gam = gamma_of(psi)

    def temperature(x, t):
        x = np.asarray(x, dtype=float)
        x1, xx = 2 * psi * math.sqrt(a1 * t), 2 * gam * math.sqrt(a4 * t)
        r1, r3 = psi * math.sqrt(a1 / a4), gam * math.sqrt(a4 / a3)
        one = ts + (tm - ts) * erf(x / (2 * np.sqrt(a1 * t))) / math.erf(psi)
        two = tf + (tm - tf) * (erfc(x / (2 * np.sqrt(a4 * t))) - math.erfc(gam)) / (
            math.erfc(r1) - math.erfc(gam))
        three = t0 + (tf - t0) * erfc(x / (2 * np.sqrt(a3 * t))) / math.erfc(r3)
        return np.where(x <= x1, one, np.where(x <= xx, two, three))

    return (psi, gam, temperature, (lambda t: 2 * psi * math.sqrt(a1 * t)),
            (lambda t: 2 * gam * math.sqrt(a4 * t)), a4)


# ------------------------------------------------------------------- the prototype
class Material:
    """The enthalpy of the spec (D5-D7) for one material: a linear curve
    (f = 1 above tf, r below ts), the capacity constant ``cap`` or by
    components (rho_d c_s + rho_w theta (c_w f + c_i (1 - f))), the latent heat
    on or off, and k(T) by a callable."""

    def __init__(self, theta, tf, ts, r=0.0, cap=None, rhod=0.0, cs=0.0, latent=True,
                 k=None, rho_w=1000.0, lf=333700.0, cw=4187.0, ci=2108.0, tref=0.0):
        self.theta, self.tf, self.ts, self.r = theta, tf, ts, r
        self.cap, self.rhod, self.cs, self.latent = cap, rhod, cs, latent
        self.k, self.rho_w, self.lf, self.cw, self.ci, self.tref = k, rho_w, lf, cw, ci, tref

    def f(self, t):
        t = np.asarray(t, dtype=float)
        return np.clip(self.r + (1 - self.r) * (t - self.ts) / (self.tf - self.ts), self.r, 1.0)

    def df(self, t):
        t = np.asarray(t, dtype=float)
        return np.where((t > self.ts) & (t < self.tf), (1 - self.r) / (self.tf - self.ts), 0.0)

    def ct(self, t):
        if self.cap is not None:
            return np.full_like(np.asarray(t, dtype=float), self.cap)
        f = self.f(t)
        return self.rhod * self.cs + self.rho_w * self.theta * (self.cw * f + self.ci * (1 - f))

    def dct(self, t):
        if self.cap is not None:
            return np.zeros_like(np.asarray(t, dtype=float))
        return self.rho_w * self.theta * (self.cw - self.ci) * self.df(t)

    def h(self, t):
        t = np.asarray(t, dtype=float)
        out = self.ct(t) * (t - self.tref)
        if self.latent:
            out = out + self.rho_w * self.lf * self.theta * self.f(t)
        return out

    def ca(self, t):
        t = np.asarray(t, dtype=float)
        out = self.ct(t) + self.dct(t) * (t - self.tref)
        if self.latent:
            out = out + self.rho_w * self.lf * self.theta * self.df(t)
        return out

    def star(self):
        """T* and C_a(T*-): the maximum of C_a (its left limit at the liquidus)."""
        grid = np.linspace(self.ts, self.tf, 2001)[1:-1]
        grid = np.concatenate([grid, [self.tf - 1e-12 * max(1.0, abs(self.tf))]])
        i = int(np.argmax(self.ca(grid)))
        return float(grid[i]) if i < len(grid) - 1 else self.tf, float(self.ca(grid[i]))


def ncz_step(mat, m, k_of, t_old, dt, fixed, tol=1e-6, passes=100):
    """One implicit Euler step of H(T) + dt K(T) T = H(T_old) (no sources, the
    sides adiabatic but the fixed nodes), by NCZ with Picard on k. ``m`` the
    lumped volume of each node, ``k_of(T)`` the matrix K of the temperatures.
    Returns (T, outer passes, inner passes)."""
    n = len(t_old)
    tstar, castar = mat.star()
    free = np.ones(n, bool)
    idx = np.array(sorted(fixed))
    free[idx] = False
    t = t_old.copy()
    t[idx] = [fixed[i] for i in idx]

    def h1(x):
        return np.where(x <= tstar, m * mat.h(x), m * (mat.h(tstar) + castar * (x - tstar)))

    def p(x):
        return np.where(x <= tstar, m * mat.ca(x), m * castar)

    def h2(x):
        return h1(x) - m * mat.h(x)

    def q(x):
        return p(x) - m * mat.ca(x)

    b = m * mat.h(t_old)
    total_outer = total_inner = 0
    global UNCONVERGED
    for _picard in range(passes):
        kmat = k_of(t)
        a = dt * kmat
        # the fixed nodes: move their columns to the right-hand side
        rhs_fixed = -(a[:, idx] @ t[idx])
        af = a[free][:, free]
        adiag = a.diagonal()
        tk = np.minimum(t, tstar)
        tk[idx] = t[idx]
        for _outer in range(passes):
            total_outer += 1
            qd = q(tk)
            dtilde = b + h2(tk) - qd * tk                          # Eq. (22)
            d = dtilde + rhs_fixed
            tl = tk.copy()
            for _inner in range(passes):
                total_inner += 1
                pd = p(tl)
                # Eq. (25) with the sign of (21): (P - Q + A) T = f (Tubini's (22),
                # (24)-(26) write A + Q, whose fixed point is not the solution)
                lhs = (af + diags((pd - qd)[free])).tocsc()
                rhs = (d - h1(tl) + pd * tl)[free]
                new = tl.copy()
                new[free] = spsolve(lhs, rhs)
                r_in = (h1(new) - qd * new + a @ new - dtilde)[free]   # Eq. (26)
                tl = new
                if np.max(np.abs(r_in) / (pd - qd + adiag)[free]) < tol:
                    break
            r_out = (m * mat.h(tl) + a @ tl - b)[free]
            change = np.max(np.abs(tl - tk))
            tk = tl
            if np.max(np.abs(r_out) / (p(tk) - q(tk) + adiag)[free]) < tol:
                break
        else:
            UNCONVERGED += 1
        change = np.max(np.abs(tk - t))
        t = tk
        if change < tol:
            break
    return t, total_outer, total_inner


#: the 3-point Gauss rule on [0, 1]: the program's 3 x 3 rule of the heat (spec 029)
GAUSS3 = ((0.5 - math.sqrt(0.15), 5.0 / 18.0), (0.5, 8.0 / 18.0), (0.5 + math.sqrt(0.15), 5.0 / 18.0))


def column(nodes_z, kfun):
    """The conduction matrix of linear elements on ``nodes_z``, k at each of
    the 3 Gauss points of an element from the temperature there (the program:
    a table or a law is read at the temperature of every integration point)."""
    e = np.diff(nodes_z)
    n = len(nodes_z)

    def k_of(t):
        kk = sum(w * kfun((1 - s) * t[:-1] + s * t[1:]) for s, w in GAUSS3)
        g = kk / e
        main = np.zeros(n)
        main[:-1] += g
        main[1:] += g
        return diags([main, -g, -g], [0, 1, -1], format="csr")

    m = np.zeros(n)
    m[:-1] += 0.5 * e
    m[1:] += 0.5 * e
    return m, k_of


def main() -> None:
    global UNCONVERGED
    say("Spec 033, the phase change outside the program (cases 084 and 085)")
    say("")
    say("1. Neumann, deduced again and checked by finite differences")
    rho_w, lf, cw, ci = 1000.0, 333700.0, 4187.0, 2108.0
    # Tubini's freezing of pure water (Table E1), with the capacities of the spec (mass form)
    check_neumann("freezing, Tubini E1 (pure water, +5 -> -5 C)", 2.09, rho_w * ci, 0.6,
                  rho_w * cw, rho_w * lf, -5.0, 0.0, 5.0, 86400.0)
    # case 084, VER-THM-05: thawing of the column of water (theta 0.999), k 1.5 W/m/C both
    theta = 0.999
    lam82, temp82, front82 = check_neumann(
        "thawing, case 084 (VER-THM-05: -2 C, +2 at the top)", 1.5, rho_w * theta * cw, 1.5,
        rho_w * theta * ci, rho_w * lf * theta, 2.0, 0.0, -2.0, 100 * 86400.0)
    say("     front depth X at 10, 50, 100 days = " + ", ".join(
        f"{front82(d * 86400.0):.6f}" for d in (10, 50, 100)) + " m (the card reads about "
        "0.15, 0.30, 0.45 from the figure)")
    say("     T at 3 m depth (cota 7 m) at 10, 50, 100 days = " + ", ".join(
        f"{float(temp82(3.0, d * 86400.0)):.4f}" for d in (10, 50, 100)) + " C (the card "
        "reads about -2, -1.5, -1.1)")
    say("")
    say("2. Lunardini (Table F1 of Tubini et al.), deduced again")
    rows = []
    for tm, (g_pub, p_pub) in ((-0.1, (5.616, 0.158)), (-1.0, (2.060, 0.137)),
                               (-4.0, (1.397, 0.061))):
        psi, gam, temp, x1, xx, a4 = lunardini(3.462696, 690030.0, 2.939946, 690030.0,
                                                2.417196, 690030.0, 1680.0, 334560.0,
                                                0.2 - 0.0782, -6.0, tm, 0.0, 4.0)
        rows.append((tm, psi, gam, temp, x1, xx))
        say(f"   solidus {tm:5.1f} C: psi = {psi:.4f} (Table F1 {p_pub}), gamma = {gam:.4f} "
            f"(Table F1 {g_pub}); X1(24 h) = {x1(86400.0):.5f} m, X(24 h) = {xx(86400.0):.5f} m")
    # finite-difference check of the continuity at both fronts for the -1 C case
    tm, psi, gam, temp, x1, xx = rows[1]
    t = 86400.0
    for name, x, ka, kb in (("X1", x1(t), 3.462696, 2.939946), ("X", xx(t), 2.939946, 2.417196)):
        h = 1e-6
        ga = (temp(x - h, t) - temp(x - 2 * h, t)) / h
        gb = (temp(x + 2 * h, t) - temp(x + h, t)) / h
        say(f"     continuity of the flux at {name}: {abs(ka * ga - kb * gb) / abs(ka * ga):.2e} "
            f"(relative, first-order differences); T({name}) = {float(temp(x, t)):.6f} C")
    say("")
    say("3. The prototype of one dimension (linear elements, lumped enthalpy, NCZ)")
    # --- 084: the 10 m column, 200 elements of 0.05 m, stages 10, 50, 100 days
    say("   Case 084: 10 m, the top at +2 C and the base at -2 C, from -2 C; k = 1.5 W/m/C")
    mat = Material(theta=0.999, tf=0.0, ts=-0.001, rhod=0.0, cs=0.0, latent=True)
    for n_el, steps in ((100, 10), (200, 10), (400, 10), (400, 40), (800, 10)):
        z = np.linspace(0.0, 10.0, n_el + 1)                      # depth from the top
        m, k_of = column(z, lambda tt: np.full_like(tt, 1.5))
        temp = np.full(n_el + 1, -2.0)
        fixed = {0: 2.0, n_el: -2.0}
        t_now, worst, worst_front, passes = 0.0, 0.0, 0.0, 0
        UNCONVERGED = 0
        for end in (10, 50, 100):
            sizes = np.full(steps, (end * 86400.0 - t_now) / steps)
            for dt in sizes:
                temp, o, i_ = ncz_step(mat, m, k_of, temp, dt, fixed)
                passes += o
                t_now += dt
            exact = temp82(z, t_now)
            top = z <= 3.0
            worst = max(worst, float(np.max(np.abs(temp[top] - exact[top]))))
            j = int(np.argmax(temp < 0.0))                         # first frozen node
            zf = z[j - 1] + (z[j] - z[j - 1]) * temp[j - 1] / (temp[j - 1] - temp[j])
            worst_front = max(worst_front, abs(zf - front82(t_now)))
        say(f"     {n_el} elements, {steps} steps per stage: |T - Neumann| max in the top "
            f"3 m = {worst:.4f} C; |front - X| max = {worst_front * 1000:.2f} mm "
            f"({passes} outer passes, {UNCONVERGED} steps not converged)")
    say("")
    # --- 085: Lunardini, a 1 m bar? the front at 24 h is under 0.1 m: 2 m, 400 elements
    say("   Case 085: Lunardini, from +4 C, -6 C at x = 0, 2 m, the time 24 h")
    for tm, psi, gam, temp_exact, x1, xx in rows:
        kfun = lambda tt, tm=tm: np.where(tt <= tm, 3.462696,
                                          np.where(tt < 0.0, 2.939946, 2.417196))
        theta = 1680.0 * 0.2 / 1000.0
        mat = Material(theta=theta, tf=0.0, ts=tm, r=0.0782 / 0.2, cap=690030.0, latent=True,
                       lf=334560.0)
        for n_el, steps in ((200, 24), (400, 24), (400, 96), (800, 24)):
            z = np.linspace(0.0, 2.0, n_el + 1)
            m, k_of = column(z, kfun)
            temp = np.full(n_el + 1, 4.0)
            fixed = {0: -6.0, n_el: 4.0}
            passes = 0
            UNCONVERGED = 0
            for dt in np.full(steps, 86400.0 / steps):
                temp, o, _i = ncz_step(mat, m, k_of, temp, dt, fixed)
                passes += o
            exact = temp_exact(z, 86400.0)
            near = z <= 0.5
            worst = float(np.max(np.abs(temp[near] - exact[near])))
            j = int(np.argmax(temp > 0.0))
            zf = z[j - 1] + (z[j] - z[j - 1]) * (0.0 - temp[j - 1]) / (temp[j] - temp[j - 1])
            say(f"     solidus {tm:5.1f}: {n_el} elements, {steps} steps: |T - Lunardini| "
                f"max in 0.5 m = {worst:.4f} C; |X(0 C) - X| = "
                f"{abs(zf - xx(86400.0)) * 1000:.3f} mm ({passes} outer passes, {UNCONVERGED} "
                "steps not converged)")
    Path(__file__).with_suffix(".txt").write_text("\n".join(OUT) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
