# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The surface energy balance of spec 035, outside the program (T1).

1. **The radiation of the FAO-56** (Allen, Pereira, Raes and Smith 1998, ch.
   3, Eqs. 21-25, 34, 35), typed again from the page:

       Ra = 24 (60) / pi Gsc dr [ws sin(phi) sin(delta) + cos(phi) cos(delta) sin(ws)]
       dr = 1 + 0.033 cos(2 pi J / 365),  delta = 0.409 sin(2 pi J / 365 - 1.39)
       ws = arccos(-tan(phi) tan(delta)),  N = 24 ws / pi,  Rs = (as + bs n / N) Ra

   Gsc = 0.0820 MJ/m2/min, as = 0.25, bs = 0.50. Against its Examples 8 (Ra =
   32.2 MJ/m2/day at 20 S on 3 September), 9 (N = 11.7 h) and 10 (Rio de
   Janeiro in May: Ra = 25.1, N = 10.9 h, Rs = 14.5 MJ/m2/day).
2. **The balance of Saito and Šimůnek (2009)**, Eq. (1) with G the heat into
   the ground (spec 035, D15):

       G = (1 - a) S + es ea sigma Ta^4 - es sigma Ts^4 - Ca (Ts - Ta) / ra - rho_w Lw(Ts) E

   ra = raa psi (Eqs. 30, 39-41), raa = ln((zr - d + zH)/zH) ln((zr - d + zm)/zm)
   / (u k^2), Ri = g (zr - d)(Ta - Ts) / (Ta u^2), psi = 1 / (1 - 10 Ri) with Ri <
   0, 1 + 10 Ri with Ri > 0; Lw = 2.501e6 - 2369.2 T (Saito et al. 2006); the
   temperatures in kelvin where the source asks (sigma T^4, Ri). **A column in a
   steady state** (k, length L, its base at Tb): the heat that enters at the top
   goes down through it, G(Ts) = k (Ts - Tb) / L, an equation of the fourth
   degree in Ts with psi and Lw of Ts, solved here by bisection to the
   rounding. Linear elements give a straight profile exactly, so the program's
   top node must satisfy the same equation: the case 091.
3. **The Picard of the program** (spec 035, D20) on the same column, the
   radiation as a convection h = es sigma Tbar_K^3 of the pass before: how
   fast it converges, which gives the tolerance of the case.

Run: python balance_superficial.py  (NumPy and SciPy); writes balance_superficial.txt.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from pathlib import Path

from scipy.optimize import brentq

OUT = Path(__file__).with_suffix(".txt")
lines: list[str] = []
KELVIN = 273.15
SIGMA = 5.67e-8                 # W/m2/K4 (Saito and Simunek 2009, Eq. 14)
VON_KARMAN = 0.41
G = 9.81


def say(text: str = "") -> None:
    lines.append(text)
    print(text)


# ----------------------------------------------------------------------------- 1
def extraterrestrial(phi_deg: float, day: float) -> tuple[float, float, float, float]:
    """(Ra MJ/m2/day, dr, delta, ws)."""
    phi = math.pi / 180.0 * phi_deg
    dr = 1.0 + 0.033 * math.cos(2.0 * math.pi * day / 365.0)
    delta = 0.409 * math.sin(2.0 * math.pi * day / 365.0 - 1.39)
    ws = math.acos(max(-1.0, min(1.0, -math.tan(phi) * math.tan(delta))))
    ra = 24.0 * 60.0 / math.pi * 0.0820 * dr * (
        ws * math.sin(phi) * math.sin(delta) + math.cos(phi) * math.cos(delta) * math.sin(ws))
    return ra, dr, delta, ws


say("Spec 035, the surface energy balance outside the program")
say()
say("1. The radiation of the FAO-56 (Allen et al. 1998, Eqs. 21-25, 34, 35)")
ra, dr, delta, ws = extraterrestrial(-20.0, 246)
say(f"   Example 8 (20 S, J = 246): dr = {dr:.4f} (0.985), delta = {delta:.4f} rad (0.120), "
    f"ws = {ws:.4f} rad (1.527), Ra = {ra:.3f} MJ/m2/day (the FAO: 32.2)")
say(f"   Example 9: N = 24 ws / pi = {24.0 * ws / math.pi:.3f} h (the FAO: 11.7)")
ra, _dr, _de, ws = extraterrestrial(-(22.0 + 54.0 / 60.0), 135)
n_big = 24.0 * ws / math.pi
rs = (0.25 + 0.50 * (220.0 / 31.0) / n_big) * ra
say(f"   Example 10 (22 54' S, J = 135, n = 220/31 h): Ra = {ra:.3f} (25.1), N = {n_big:.3f} h "
    f"(10.9), Rs = {rs:.3f} MJ/m2/day (14.5); in W/m2, Rs = {rs * 1e6 / 86400.0:.4f}")
ra_polar, *_x, ws_polar = extraterrestrial(70.0, 355)
say(f"   The polar night (70 N, J = 355): ws = {ws_polar:.4f}, Ra = {ra_polar:.4f} (nought)")


# ----------------------------------------------------------------------------- 2
def resistance(u, zr, d, zh, zm):
    return math.log((zr - d + zh) / zh) * math.log((zr - d + zm) / zm) / (u * VON_KARMAN ** 2)


def balance(ts, c):
    """G (W/m2) into the ground at the surface temperature ts (C)."""
    ta, tsk, tak = c["air"], ts + KELVIN, c["air"] + KELVIN
    out = (1.0 - c["albedo"]) * c["solar"] + c["es"] * c["ea"] * SIGMA * tak ** 4 \
        - c["es"] * SIGMA * tsk ** 4
    if c["wind"] > 0.0:
        raa = resistance(c["wind"], c["zr"], c["d"], c["zh"], c["zm"])
        psi = 1.0
        if c["stability"] == "richardson":
            ri = G * (c["zr"] - c["d"]) * (ta - ts) / (tak * c["wind"] ** 2)
            psi = 1.0 / (1.0 - 10.0 * ri) if ri < 0.0 else 1.0 + 10.0 * ri
        out -= c["ca"] * (ts - ta) / (raa * psi)
    out -= 1000.0 * (2.501e6 - 2369.2 * ts) * c["evaporation"]
    return out


CASE = dict(air=10.0, wind=2.0, solar=(0.25 + 0.50 * 0.6) * extraterrestrial(65.0, 180)[0]
            * 1e6 / 86400.0, albedo=0.2, es=0.95, ea=0.75, ca=1200.0, zr=2.0, d=0.0,
            zh=0.001, zm=0.001, stability="richardson", evaporation=1.0e-8)
K, L, TB = 1.5, 10.0, 2.0
say()
say("2. The balance of Saito and Simunek (2009) on a steady column")
say(f"   The data of the case 091: {CASE}")
say(f"   (S from the FAO-56 at 65 N on day 180 with n/N = 0.6: {CASE['solar']:.6f} W/m2)")
say(f"   the column: k = {K} W/m/C, L = {L} m, its base at {TB} C")
for stab in ("neutral", "richardson"):
    c = dict(CASE, stability=stab)
    ts = brentq(lambda x: balance(x, c) - K * (x - TB) / L, -60.0, 60.0, xtol=1e-14)
    say(f"   {stab:>10}: Ts = {ts:.10f} C, G = {K * (ts - TB) / L:.10f} W/m2 "
        f"(the balance minus the conduction: {balance(ts, c) - K * (ts - TB) / L:.1e})")


# ----------------------------------------------------------------------------- 3
def picard(c, tol, passes=50):
    """The program's iteration (D20) on one node: the radiation as a
    convection h_r = es sigma Tbar_K^3, the sensible heat with ra of Tbar, the
    latent with Lw(Tbar); the conduction k / L to the base."""
    ts, history = c["air"], []
    for i in range(passes):
        tk = ts + KELVIN
        hr = c["es"] * SIGMA * tk ** 3
        hc, raa = 0.0, None
        if c["wind"] > 0.0:
            raa = resistance(c["wind"], c["zr"], c["d"], c["zh"], c["zm"])
            psi = 1.0
            if c["stability"] == "richardson":
                ri = G * (c["zr"] - c["d"]) * (c["air"] - ts) / ((c["air"] + KELVIN)
                                                                  * c["wind"] ** 2)
                psi = 1.0 / (1.0 - 10.0 * ri) if ri < 0.0 else 1.0 + 10.0 * ri
            hc = c["ca"] / (raa * psi)
        fixed = ((1.0 - c["albedo"]) * c["solar"] + c["es"] * c["ea"] * SIGMA
                 * (c["air"] + KELVIN) ** 4 - hr * KELVIN + hc * c["air"]
                 - 1000.0 * (2.501e6 - 2369.2 * ts) * c["evaporation"])
        new = (fixed + K / L * TB) / (hr + hc + K / L)
        history.append(abs(new - ts))
        ts = new
        if history[-1] < tol:
            return ts, i + 1
    return ts, passes


say()
say("3. The Picard of the program on the same column (D20)")
for stab in ("neutral", "richardson"):
    c = dict(CASE, stability=stab)
    exact = brentq(lambda x: balance(x, c) - K * (x - TB) / L, -60.0, 60.0, xtol=1e-14)
    for tol in (1e-4, 1e-8):
        ts, n = picard(c, tol)
        say(f"   {stab:>10}, tolerance {tol:g} C: {n} passes, |Ts - exact| = {abs(ts - exact):.2e} C")

OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
