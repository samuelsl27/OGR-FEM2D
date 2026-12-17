# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Caso 011: de dónde sale lo que u(a) se aparta de Park y Kim (2006) cuando
la simetría axial se impone (spec 008, T9, el hallazgo). Desde comprobaciones/.

Park y Kim suponen sigma_z intermedia en toda la zona plástica (su ec. 22:
flujo solo en el plano). Con los datos del caso no lo es: con sigma_z
elástica, (1 - 2 nu) q + nu (sigma_r + sigma_theta) supera a sigma_theta
para sigma_r < 20.97 MPa, casi toda la zona rota. Allí la tensión está en la
arista sigma_z = sigma_theta (la del caso 002, spec 001, D8) y fluye también
fuera del plano. Esto es NUESTRO, no de una fuente, y solo un diagnóstico:
con los dos mecanismos de la arista, eps_r^p = -beta (eps_theta^p +
eps_z^p), eps_z = 0 y eps_theta = u / r, la ecuación de Park y Kim (23) pasa
a du/dr + beta u / r = eps_r^e + beta (eps_theta^e + eps_z^e), con la ley de
Hooke completa y sigma_z = sigma_theta. No es un valor esperado.
"""
import math
import sys

from scipy.integrate import solve_ivp
from scipy.optimize import brentq

sys.path.insert(0, '.')
import estudio_hueco_fragil as e                          # noqa: E402
import hueco_fragil as hf                                 # noqa: E402

case = e.Case("011")
d = case.data
h = hf.Hole(E=d["E"], nu=d["nu"], p0=d["q"], a=d["a"], psi=math.radians(d["psi"]),
            c=d["pico"]["c"], phi=math.radians(d["pico"]["phi"]),
            c_r=d["residual"]["c"], phi_r=math.radians(d["residual"]["phi"]))
ref = hf.finite(h, d["b"])
beta, young, nu, p0 = hf._beta(h), h.E, h.nu, h.p0


def elastic_z(r):
    s_r, s_t = hf.plastic_stress(h, r)
    return p0 + nu * (s_r - p0 + s_t - p0)


def rhs(r, u):
    s_r, s_t = hf.plastic_stress(h, r)
    if elastic_z(r) <= s_t:                               # Park and Kim, case 3
        e_r, e_t = hf._elastic_strains(h, s_r, s_t)
        return [e_r + beta * e_t - beta * u[0] / r]
    dr, dt = s_r - p0, s_t - p0                           # the edge: sigma_z = sigma_theta
    e_r = (dr - nu * 2.0 * dt) / young
    e_t = e_z = (dt - nu * (dr + dt)) / young
    return [e_r + beta * (e_t + e_z) - beta * u[0] / r]


sol = solve_ivp(rhs, (ref["c"], h.a), [ref["u_c"]], rtol=1e-11, atol=1e-15, max_step=0.002)
r_edge = brentq(lambda r: elastic_z(r) - hf.plastic_stress(h, r)[1], h.a * 1.0001, ref["c"] * 0.99999)
print(f"c = {ref['c']:.5f} m; arista sigma_z = sigma_theta para r < {r_edge:.4f} m "
      f"(sigma_r < {hf.plastic_stress(h, r_edge)[0]:.3f} MPa)")
print(f"u(a): Park y Kim (sigma_z intermedia) {ref['u_a']:.6f} m; con la zona de arista "
      f"{sol.y[0][-1]:.6f} m ({100 * (sol.y[0][-1] / ref['u_a'] - 1):+.2f} %)")
