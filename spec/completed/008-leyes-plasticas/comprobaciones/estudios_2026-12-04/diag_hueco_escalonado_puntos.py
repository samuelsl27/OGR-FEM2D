# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""El prototipo de las marcas congeladas con la marca en el PUNTO de
integración, como la llevaría el motor (spec 008, T9 y T15, el hallazgo):

    python estudios_2026-12-04/diag_hueco_escalonado_puntos.py anillo <011|012> <patron> <n_radial> <n_theta> <crecimiento> [escalones]
    python estudios_2026-12-04/diag_hueco_escalonado_puntos.py franja <n_radial> <crecimiento> [escalones]

(desde comprobaciones/). Solo en este proceso, y con la variante de
referencia (Python), ``integrate`` de la ley frágil se sustituye por una que
NO marca ni deja caer: el punto sin marcar es la ley de pico, perfectamente
plástica; el marcado, la residual. Fuera de las iteraciones: se excava con
las marcas fijas, se marcan los puntos sin marcar que han acabado en
fluencia (han llegado al pico) y se vuelve a excavar; hasta que ninguno
fluye. No es el motor: es la prueba de que ese orden da la solución.
"""
import math
import sys
import time
from types import SimpleNamespace

sys.path.insert(0, '.')
sys.path.insert(0, 'estudios_2026-12-04')
import diag_hueco_simetria as ds                                    # noqa: E402
import estudio_hueco_fragil as e                                    # noqa: E402
from ogr_fem2d.engine.mesh_radial import graded_radii               # noqa: E402
from ogr_fem2d.engine.reference import hoek_brown as hb             # noqa: E402
from ogr_fem2d.engine.reference import mohr_coulomb as mc           # noqa: E402
from ogr_fem2d.engine.reference import solver                       # noqa: E402
from ogr_fem2d.engine.reference.laws import RESIDUAL, LawUpdate     # noqa: E402
from ogr_fem2d.engine.reference.quadrature import AXISYMMETRIC      # noqa: E402


def _frozen_mc(self, stress, state, strain_increment):
    failed = bool(state) and bool(state[0])
    r = mc.update(self.residual() if failed else self.peak(), stress, strain_increment, tangent=True)
    return LawUpdate(r.stress, (1.0 if failed else 0.0,), mc.MODES[r.region] | (RESIDUAL if failed else 0),
                     r.tangent, r.region)


def _frozen_hb(self, stress, state, strain_increment):
    failed = bool(state) and bool(state[0])
    s, region, d = hb.update(self.residual() if failed else self.peak(), stress, strain_increment)
    return LawUpdate(s, (1.0 if failed else 0.0,), hb.MODES[region] | (RESIDUAL if failed else 0), d, region)


mc.MohrCoulomb.integrate = _frozen_mc
hb.HoekBrown.integrate = _frozen_hb


def excavate(model, case, steps):
    f, q = case.case["modelo"]["fase"], case.data["q"]
    points = solver.integration_points(model)
    marks = [0.0] * len(points)
    cuts = 0
    for passes in range(1, 400):
        result = solver.solve_stage(model, [(-q, -q, -q, 0.0)] * len(points), [0.0] * (2 * len(model.nodes)),
                                    steps, f["tolerancia"], f["iteraciones_max"], f["particiones_max"],
                                    solver.REFERENCE, line_search=ds.LS, initial_states=[[m] for m in marks])
        cuts += result.cuts
        new = [i for i, pl in enumerate(result.plastic) if pl and not marks[i]]
        if not new:
            return points, result, marks, passes, cuts
        for i in new:
            marks[i] = 1.0
    raise RuntimeError("the marks do not settle")


def ring(number, pattern, n_radial, n_theta, growth, steps=2):
    case = ds.case_of(number)
    d = case.data
    mesh = ds.ring_mesh(d["a"], d["b"], n_radial, n_theta, growth, pattern)
    restrained = {2 * n + 1 for n in mesh.x_axis} | {2 * n for n in mesh.y_axis}
    for n in mesh.outer:
        restrained |= {2 * n, 2 * n + 1}
    model = solver.Model(mesh.nodes, mesh.elements, [case.law] * len(mesh.elements), frozenset(restrained))
    t0 = time.time()
    points, result, marks, passes, cuts = excavate(model, case, steps)
    out = e.compare(mesh, points, SimpleNamespace(stresses=result.stresses, displacement=result.displacement,
                                                  states=[(m,) for m in marks]), case)
    us = [-(result.displacement[2 * n] * mesh.nodes[n][0] + result.displacement[2 * n + 1] * mesh.nodes[n][1])
          / d["a"] for n in mesh.hole]
    inside = [i for i, p in enumerate(points) if math.hypot(*p.xy) < out["c"] - out["h"]]
    print(f"marcas congeladas (punto) {number} {pattern} {n_radial} x {n_theta}, g = {growth:.6f}, {steps} "
          f"escalones, {passes} pasadas ({time.time() - t0:.0f} s): tensiones {100 * out['stress_error']:.3f} % "
          f"de q; marcas entre {out['marked_far']:.4f} y {out['unmarked_near']:.4f}, c = {out['c']:.4f}, "
          f"h = {out['h']:.4f} ({'cumple' if out['c_ok'] else 'NO cumple'}); sin marcar dentro de c - h: "
          f"{sum(1 for i in inside if not marks[i])} de {len(inside)}; u(a) de {min(us):.5f} a {max(us):.5f}; "
          f"{cuts} particiones", flush=True)


def strip(n_radial, growth, steps=2):
    case = e.Case("011")
    d = case.data
    radii = graded_radii(d["a"], d["b"], n_radial, growth)
    height = radii[1] - radii[0]
    nodes, index, elements, triangle = ds._grid(radii, 1, lambda r, k: (r, height * k / 4.0))
    for i in range(n_radial):
        A, B, C, D = (4 * i, 0), (4 * i + 4, 0), (4 * i + 4, 4), (4 * i, 4)
        triangle(A, B, C)
        triangle(A, C, D)
    restrained = {2 * n + 1 for n in range(len(nodes))} | {2 * n for p, n in index.items() if p[0] == 4 * n_radial}
    model = solver.Model(nodes, elements, [case.law] * len(elements), frozenset(restrained), analysis=AXISYMMETRIC)
    t0 = time.time()
    points, result, marks, passes, cuts = excavate(model, case, steps)
    ref, q = case.reference, d["q"]
    c = ref["c"]
    h = next(r1 - r0 for r0, r1 in zip(radii, radii[1:]) if r0 <= c <= r1)
    worst = 0.0
    for p, s in zip(points, result.stresses):
        r = p.xy[0]
        cell = next(r1 - r0 for r0, r1 in zip(radii, radii[1:]) if r0 <= r <= r1)
        if abs(r - c) > cell:
            e_r, e_t = ref["stress"](r)
            worst = max(worst, abs(-s[0] - e_r) / q, abs(-s[2] - e_t) / q)
    far = max(p.xy[0] for p, m in zip(points, marks) if m)
    near = min(p.xy[0] for p, m in zip(points, marks) if not m)
    us = [-result.displacement[2 * n] for p, n in index.items() if p[0] == 0]
    print(f"marcas congeladas (punto), franja axisimetrica 011, {n_radial} elementos, g = {growth:.6f}, {steps} "
          f"escalones, {passes} pasadas ({time.time() - t0:.0f} s): tensiones {100 * worst:.3f} % de q; marcas "
          f"entre {far:.4f} y {near:.4f}, c = {c:.4f}, h = {h:.4f} "
          f"({'cumple' if far - h <= c <= near + h else 'NO cumple'}); u(a) de {min(us):.6f} a {max(us):.6f}; "
          f"{cuts} particiones", flush=True)


if __name__ == "__main__":
    a = sys.argv[2:]
    if sys.argv[1] == "franja":
        strip(int(a[0]), float(a[1]), int(a[2]) if len(a) > 2 else 2)
    else:
        ring(a[0], a[1], int(a[2]), int(a[3]), float(a[4]), int(a[5]) if len(a) > 5 else 2)
