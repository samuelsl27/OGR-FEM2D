# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Spec 029, T0b: the closed forms of cases 076 and 077 checked apart, and the
error that the mesh and the steps of each case put, with a finite element
of one dimension that does NOT use the program (linear elements, the theta
method of Zienkiewicz and Taylor 2000, Eq. 18.13, the capacity consistent
or lumped). The cases mesh a strip one quadrilateral wide (Q4) with the
sides adiabatic: the bilinear element is a tensor product, so on a field
that does not depend on the width it is this element of one dimension.

    .venv/Scripts/python spec/completed/029-termico-conduccion/comprobaciones/conduccion_1d.py

writes conduccion_1d.txt next to it.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from scipy.sparse import diags
from scipy.sparse.linalg import splu
from scipy.special import erfc

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "tests"))
import _thermal_029 as ref  # noqa: E402

OUT: list[str] = []


def say(*a) -> None:
    line = " ".join(str(x) for x in a)
    print(line)
    OUT.append(line)


# ------------------------------------------------------------------ the element
def matrices(x, k: float, rc: float, lumped: bool):
    """K and C of linear elements on the nodes x."""
    h = np.diff(x)
    n = len(x)
    kd, ko = np.zeros(n), -k / h
    kd[:-1] += k / h
    kd[1:] += k / h
    if lumped:
        cd = np.zeros(n)
        cd[:-1] += rc * h / 2
        cd[1:] += rc * h / 2
        co = np.zeros(n - 1)
    else:
        cd = np.zeros(n)
        cd[:-1] += rc * h / 3
        cd[1:] += rc * h / 3
        co = rc * h / 6
    big_k = diags([ko, kd, ko], [-1, 0, 1], format="csc")
    big_c = diags([co, cd, co], [-1, 0, 1], format="csc")
    return big_k, big_c


def steps(total: float, n: int, growth: float):
    """n steps adding up to ``total``, each ``growth`` times the one before."""
    if growth == 1.0:
        return np.full(n, total / n)
    first = total * (growth - 1.0) / (growth ** n - 1.0)
    return first * growth ** np.arange(n)


def transient(x, k, rc, t_end, n, growth, theta, lumped, t0, *, flux0=0.0, robin=None,
              fixed_end=None):
    """The temperatures at the end of every step. At x[0]: a flux entering
    ``flux0`` or a convection ``robin`` = (h, Tm); at x[-1], a fixed value
    or adiabatic."""
    big_k, big_c = matrices(x, k, rc, lumped)
    big_k = big_k.tolil()
    f = np.zeros(len(x))
    f[0] += flux0
    if robin is not None:
        h, tm = robin
        big_k[0, 0] += h
        f[0] += h * tm
    big_k = big_k.tocsc()
    free = np.ones(len(x), dtype=bool)
    if fixed_end is not None:
        free[-1] = False
    temp = np.full(len(x), float(t0))
    if fixed_end is not None:
        temp[-1] = fixed_end
    times, values, t = [0.0], [temp.copy()], 0.0
    for dt in steps(t_end, n, growth):
        a = (big_c / dt + theta * big_k).tocsc()
        rhs = (big_c / dt - (1.0 - theta) * big_k) @ temp + f
        sub = a[free][:, free]
        rhs = rhs[free] - a[free][:, ~free] @ temp[~free]
        temp[free] = splu(sub.tocsc()).solve(rhs)
        t += dt
        times.append(t)
        values.append(temp.copy())
    return np.array(times), np.array(values)


# ------------------------------------------------------------- the closed forms
def check_closed_forms() -> None:
    say("== The closed forms, checked apart")
    # the flux: T = (1/k) int_x^inf F, F = q erfc(xi / sqrt(4 alpha t))
    for x in (0.0, 0.5, 1.0, 2.0):
        integral = quad(lambda s: erfc(s / 2.0), x, np.inf)[0]
        say(f"  flux, x = {x}: ierfc form {float(ref.half_space_flux(x, 1.0)):.12f}, "
            f"quadrature {integral:.12f}")
    t1 = float(ref.half_space_flux(0.0, 1.0))
    say(f"  T(0, 1) = {t1:.10f}, 2/sqrt(pi) = {2 / math.sqrt(math.pi):.10f}")
    # the convection: T(0) = Ti + (Tm - Ti) H int_0^inf exp(-H xi) erfc(xi / 2 sqrt(alpha t))
    k, rc, h = 0.52, 3.772e6, 40.0
    alpha, big_h = k / rc, h / k
    for t in (60.0, 3600.0, 86400.0):
        a = 2.0 * math.sqrt(alpha * t)
        integral = quad(lambda s: big_h * math.exp(-big_h * s) * erfc(s / a), 0, np.inf,
                        epsabs=1e-14, epsrel=1e-13, limit=400)[0]
        closed = float(ref.convective_surface(t, 0.0, 1.0, h, k, alpha))
        prof = float(ref.convective_profile(0.0, t, 0.0, 1.0, h, k, alpha))
        say(f"  convection, t = {t:g} s: closed {closed:.12f}, quadrature {integral:.12f}, "
            f"profile at 0 {prof:.12f}")
    say(f"  THM-04 at one day: {float(ref.convective_surface(86400.0, 20, -15, h, k, alpha)):.4f}"
        " C (the sheet: -12.7)")


def check_plate_series() -> None:
    say("== The plate of THM-01: the series and the centre")
    for terms in (1, 3, 5, 401):
        say(f"  {terms:3d} terms: T(0.5, 0.5) = "
            f"{float(ref.plate_series(0.5, 0.5, 500.0, 100.0, terms=terms)):.6f}")
    say(f"  by superposition: {ref.plate_centre(500.0, 100.0)}")
    # the series is harmonic and takes its values on the sides
    xs = np.linspace(0.02, 0.98, 25)
    say(f"  bottom (y = 0): max |T - 100| = "
        f"{np.max(np.abs(ref.plate_series(xs, 0.0, 500, 100) - 100)):.2e}; "
        f"left (x = 0): {np.max(np.abs(ref.plate_series(0.0, xs, 500, 100) - 100)):.2e}")


# ------------------------------------------------------------------ the cases
def case_076() -> None:
    say("== 076 (THM-03): a bar of 20 m, flux 1 W/m2 at x = 0, k = rho c = 1, t = 1")
    x = np.linspace(0.0, 20.0, 401)          # Q4 of 0.05 m
    probe = np.linspace(0.0, 2.5, 51)
    exact = ref.half_space_flux(probe, 1.0)
    for theta, n, lumped in ((1.0, 100, False), (1.0, 200, False), (1.0, 100, True),
                             (0.5, 50, False), (0.5, 100, False)):
        _t, v = transient(x, 1.0, 1.0, 1.0, n, 1.0, theta, lumped, 0.0, flux0=1.0)
        got = np.interp(probe, x, v[-1])
        err = np.max(np.abs(got - exact))
        say(f"  theta {theta}, {n} steps, {'lumped' if lumped else 'consistent'}: "
            f"max |T - T*| on 0-2.5 m = {err:.5f} ({err / exact[0] * 100:.3f} % of T(0) "
            f"= {exact[0]:.4f}); at x = 0: {got[0]:.5f}")
    # the bound of the consistent capacity: rho c e^2 / (6 k theta)
    say(f"  bound of the consistent capacity, e = 0.05: {0.05 ** 2 / 6:.6f} s "
        f"(theta 1); the step 0.01 s is above it")


def graded_077():
    """The nodes of case 077, from the surface (z = 0) down to 10 m: the
    regions of its model, each with equal divisions."""
    pieces = ((0.02, 20), (0.08, 16), (0.4, 20), (1.5, 15), (8.0, 16))
    z = [0.0]
    for length, n in pieces:
        z.extend(z[-1] + length * np.arange(1, n + 1) / n)
    return np.array(z), pieces


def case_077() -> None:
    say("== 077 (THM-04): a column of 10 m, convection h = 40 to -15 C at the top, 20 C "
        "at the base, k = 0.52, rho c = 3.772e6, one day")
    z, pieces = graded_077()
    say(f"  the mesh: {pieces} (length m, divisions), {len(z) - 1} Q4")
    k, rc, h = 0.52, 3.772e6, 40.0
    alpha = k / rc
    for n, growth, lumped, theta in ((200, 1.03, False, 1.0), (200, 1.03, True, 1.0),
                                     (400, 1.015, False, 1.0), (100, 1.06, False, 1.0),
                                     (200, 1.0, False, 1.0), (200, 1.03, False, 0.5)):
        t, v = transient(z, k, rc, 86400.0, n, growth, theta, lumped, 20.0,
                         robin=(h, -15.0), fixed_end=20.0)
        exact = ref.convective_surface(t[1:], 20.0, -15.0, h, k, alpha)
        err = np.abs(v[1:, 0] - exact)
        late = t[1:] >= 600.0
        say(f"  {n} steps x {growth}, theta {theta}, "
            f"{'lumped' if lumped else 'consistent'}: first step {t[1]:.2f} s; "
            f"max |error| {err.max():.4f} C (at {t[1 + err.argmax()]:.0f} s), "
            f"after 600 s {err[late].max():.4f} C; at one day {v[-1, 0]:.4f} vs "
            f"{exact[-1]:.4f}")
    say(f"  bound of the consistent capacity, e = 0.001 m: {rc * 0.001 ** 2 / (6 * k):.3f} s")


if __name__ == "__main__":
    check_closed_forms()
    check_plate_series()
    case_076()
    case_077()
    (HERE / "conduccion_1d.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8")
