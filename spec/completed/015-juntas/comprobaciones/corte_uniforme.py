# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
A direct shear test with uniform stresses on a joint (case 032, VER-JNT-23;
spec 015, D16, RF-7): the law of one point of the joint followed along the
path the test imposes, in closed form.

The test: the normal stress p (compression) held by a pressure that follows
the joint, the shear slip imposed. The law (spec 015, D6): Lourenço (1996),
§4.2, with no softening: elastic sigma_n = kn d_n, tau = ks d_s; Coulomb
|tau| <= c + p tan phi (p = -sigma_n) with the plastic potential
|tau| + sigma tan psi, so while it slips at constant p the plastic slip
opens the joint by d_s^p tan psi (Eq. 4.15 with the normal stress held:
the block above moves away freely); the residual (spec 015, D7) is reached
at the peak and taken at once. Barton and Choubey (1977), Eq. (2), with phi_r:
tau = p tan(phi_r + JRC log10(JCS / p)), capped at 70 degrees.

Totals of the four stages of the card of VER-JNT-23: (1) p = 3 MPa; (2) slip
to 1 mm; (3) p = 9 MPa; (4) slip to 2 mm. Units MPa and m.

Run: python corte_uniforme.py  (prints the values of case 032)

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

KN = KS = 10_000.0            # MPa/m (10 GPa/m)
STAGES = ((3.0, 0.0), (3.0, 0.001), (9.0, 0.001), (9.0, 0.002))    # (p, d_s) totals


def path(strength, psi_deg=0.0, residual=None, kn=KN, ks=KS, stages=STAGES):
    """The end of each stage: (sigma_n, tau, d_n, d_s, d_s plastic). ``strength(p)``
    the peak, ``residual(p)`` the residual one (None: none). Slip only grows
    (the test never reverses)."""
    t = math.tan(math.radians(psi_deg))
    plastic, marked = 0.0, False
    out = []
    for p, ds in stages:
        limit = (residual if marked else strength)(p)
        tau = ks * (ds - plastic)
        if tau > limit:
            if not marked and residual is not None:
                marked = True
                limit = residual(p)
            plastic = ds - limit / ks
            tau = limit
        dn = -p / kn + plastic * t
        out.append((-p, tau, dn, ds, plastic))
    return out


def mohr_coulomb(c, phi_deg):
    return lambda p: c + p * math.tan(math.radians(phi_deg))


def barton_bandis(jrc, jcs, phi_r_deg, cap_deg=70.0):
    def f(p):
        if p >= jcs:
            return p * math.tan(math.radians(phi_r_deg))
        return p * math.tan(math.radians(min(phi_r_deg + jrc * math.log10(jcs / p), cap_deg)))
    return f


SERIES = {
    "mc_psi0": (mohr_coulomb(0.010, 30.0), 0.0, None),
    "mc_psi10": (mohr_coulomb(0.010, 30.0), 10.0, None),
    "mc_psi20": (mohr_coulomb(0.010, 30.0), 20.0, None),
    "mc_psi30": (mohr_coulomb(0.010, 30.0), 30.0, None),
    "mc_residual": (mohr_coulomb(0.010, 30.0), 0.0, mohr_coulomb(0.0, 20.0)),
    "barton_bandis": (barton_bandis(10.0, 100.0, 30.0), 0.0, None),
}

if __name__ == "__main__":
    for name, (s, psi, res) in SERIES.items():
        print(name)
        for k, (sn, tau, dn, ds, dp) in enumerate(path(s, psi, res), 1):
            print(f"  stage {k}: sigma_n {sn:9.4f}  tau {tau:9.6f}  d_n {dn * 1e3:+.6f} mm"
                  f"  d_s {ds * 1e3:.4f} mm  plastic {dp * 1e3:.6f} mm")
    s = mohr_coulomb(0.010, 30.0)
    print(f"slip starts at {s(3.0) / KS * 1e3:.4f} mm with tau {s(3.0):.4f} MPa; "
          f"again at {(0.001 + (s(9.0) - s(3.0)) / KS) * 1e3:.4f} mm")
