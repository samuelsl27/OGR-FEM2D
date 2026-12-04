# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Caso 011 como franja en axisimetría (32 elementos): a qué distancia de la
arista sigma_z = sigma_theta queda cada punto marcado (spec 008, T9, el
hallazgo). Desde comprobaciones/. La cuenta «arista» de diag_hueco_simetria
exige 1e-9 q, que solo cumplen los puntos cuyo último retorno fue a la
arista; los demás la siguen por el plano principal, a menos de 1e-6 q."""
import collections
import sys

sys.path.insert(0, '.')
sys.path.insert(0, 'estudios_2026-12-04')
import diag_hueco_simetria as ds                                    # noqa: E402
import estudio_hueco_fragil as e                                    # noqa: E402
from ogr_fem2d.engine.compiled import RUST                          # noqa: E402
from ogr_fem2d.engine.mesh_radial import graded_radii               # noqa: E402
from ogr_fem2d.engine.reference import solver                       # noqa: E402
from ogr_fem2d.engine.reference.quadrature import AXISYMMETRIC      # noqa: E402

N, G = 32, 1.140175
case = e.Case("011")
d, f = case.data, case.case["modelo"]["fase"]
radii = graded_radii(d["a"], d["b"], N, G)
height = radii[1] - radii[0]
nodes, index, elements, triangle = ds._grid(radii, 1, lambda r, k: (r, height * k / 4.0))
for i in range(N):
    A, B, C, D = (4 * i, 0), (4 * i + 4, 0), (4 * i + 4, 4), (4 * i, 4)
    triangle(A, B, C)
    triangle(A, C, D)
restrained = {2 * n + 1 for n in range(len(nodes))} | {2 * n for p, n in index.items() if p[0] == 4 * N}
model = solver.Model(nodes, elements, [case.law] * len(elements), frozenset(restrained), analysis=AXISYMMETRIC)
points = solver.integration_points(model)
q = d["q"]
result = solver.solve_stage(model, [(-q, -q, -q, 0.0)] * len(points), [0.0] * (2 * len(nodes)),
                            f["escalones"], f["tolerancia"], f["iteraciones_max"], f["particiones_max"],
                            RUST, line_search=ds.LS)
bins, shell = collections.Counter(), []
for p, s, a in zip(points, result.stresses, result.states):
    if not a[0]:
        continue
    gap = (s[1] - s[2]) / q                      # (sigma_theta - sigma_z) / q, compression positive
    for limit in (1e-9, 1e-6, 1e-3):
        if abs(gap) <= limit:
            bins[f"a menos de {limit:g} q"] += 1
            break
    else:
        bins["sigma_z menor (plano principal)" if gap > 0 else "sigma_z mayor"] += 1
        shell.append(p.xy[0])
print(f"franja axisimetrica 011, {N} elementos: de {sum(bins.values())} puntos marcados, sigma_z frente a "
      f"sigma_theta: {dict(bins)}; los de sigma_z menor, entre r = {min(shell):.3f} y {max(shell):.3f} m "
      f"(la solucion pone la arista en r < 3.700 m)")
