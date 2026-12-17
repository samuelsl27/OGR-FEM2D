# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Un prototipo, fuera del motor, de la caída frágil con las marcas
CONGELADAS dentro de las iteraciones (spec 008, T9 y T15, el hallazgo):

    python estudios_2026-12-04/diag_hueco_escalonado.py <011|012> <patron> <n_radial> <n_theta> <crecimiento> [escalones]

(desde comprobaciones/). Con las leyes que el motor ya tiene: cada elemento
es de pico o residual, perfectamente plástico, sin caída. Se excava con las
marcas fijas; los elementos de pico con algún punto en fluencia al final se
pasan a residual, y se vuelve a excavar desde el principio; hasta que
ningún elemento de pico fluye. Dentro de cada cálculo no hay ablandamiento:
el problema es el perfectamente plástico, de tensiones únicas. La marca es
aquí del ELEMENTO (el motor tiene un material por elemento); en el motor
sería del punto de integración.
"""
import math
import sys
import time
from types import SimpleNamespace

sys.path.insert(0, '.')
sys.path.insert(0, 'estudios_2026-12-04')
import diag_hueco_simetria as ds                                    # noqa: E402
import estudio_hueco_fragil as e                                    # noqa: E402
from ogr_fem2d.engine.compiled import RUST                          # noqa: E402
from ogr_fem2d.engine.reference import solver                       # noqa: E402


def staggered(number, pattern, n_radial, n_theta, growth, steps=None, quiet=False):
    case = ds.case_of(number)
    d, f = case.data, case.case["modelo"]["fase"]
    peak, residual = case.law.peak(), case.law.residual()
    mesh = ds.ring_mesh(d["a"], d["b"], n_radial, n_theta, growth, pattern)
    restrained = {2 * n + 1 for n in mesh.x_axis} | {2 * n for n in mesh.y_axis}
    for n in mesh.outer:
        restrained |= {2 * n, 2 * n + 1}
    broken = [False] * len(mesh.elements)
    q, t0, cuts = d["q"], time.time(), 0
    for passes in range(1, 400):
        model = solver.Model(mesh.nodes, mesh.elements, [residual if b else peak for b in broken],
                             frozenset(restrained))
        points = solver.integration_points(model)
        result = solver.solve_stage(model, [(-q, -q, -q, 0.0)] * len(points), [0.0] * (2 * len(mesh.nodes)),
                                    steps or f["escalones"], f["tolerancia"], f["iteraciones_max"],
                                    f["particiones_max"], RUST, line_search=ds.LS)
        cuts += result.cuts
        new = {p.element for p, pl in zip(points, result.plastic) if pl and not broken[p.element]}
        if not new:
            break
        for el in new:
            broken[el] = True
    marks = SimpleNamespace(stresses=result.stresses, displacement=result.displacement,
                            states=[(1.0 if broken[p.element] else 0.0,) for p in points])
    out = e.compare(mesh, points, marks, case)
    us = [-(result.displacement[2 * n] * mesh.nodes[n][0] + result.displacement[2 * n + 1] * mesh.nodes[n][1])
          / d["a"] for n in mesh.hole]
    inside = [p for p in points if math.hypot(*p.xy) < out["c"] - out["h"]]
    unmarked_inside = sum(1 for p in inside if not broken[p.element])
    if not quiet:
        print(f"escalonado {number} {pattern} {n_radial} x {n_theta}, g = {growth:.6f}, "
              f"{steps or f['escalones']} escalones, {passes} pasadas ({time.time() - t0:.0f} s): "
              f"tensiones {100 * out['stress_error']:.3f} % de q; marcas entre {out['marked_far']:.4f} y "
              f"{out['unmarked_near']:.4f}, c = {out['c']:.4f}, h = {out['h']:.4f} "
              f"({'cumple' if out['c_ok'] else 'NO cumple'}); sin marcar dentro de c - h: {unmarked_inside} "
              f"de {len(inside)}; u(a) de {min(us):.5f} a {max(us):.5f}; {cuts} particiones", flush=True)
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    staggered(a[0], a[1], int(a[2]), int(a[3]), float(a[4]), int(a[5]) if len(a) > 5 else None)
