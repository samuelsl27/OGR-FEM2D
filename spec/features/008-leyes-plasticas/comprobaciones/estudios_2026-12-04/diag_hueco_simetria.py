# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Por qué los huecos frágiles 011 y 012 no dan la solución (spec 008, T9 y
T15, el hallazgo): la misma ley y el mismo solver con la simetría axial
impuesta, con una malla que la conserva y con la malla de los estudios.

    python estudios_2026-12-04/diag_hueco_simetria.py franja  <n_radial> <crecimiento> [escalones]
    python estudios_2026-12-04/diag_hueco_simetria.py anillo  <011|012> <patron> <n_radial> <n_theta> <crecimiento> [escalones]

(desde comprobaciones/). ``franja``: el caso 011 en AXISIMETRÍA, la franja
a <= r <= b de una fila de elementos con v = 0 en todos los nudos: el hueco
es el eje, eps_z = 0 es la deformación plana, y la simetría axial la impone
la cinemática. ``anillo``: el cuarto de anillo en deformación plana con el
patrón de diagonales ``quiral`` (el de mesh_radial: todas las diagonales
hacia el mismo lado), ``alterno`` (la diagonal cambia de una celda a la
siguiente en theta: la malla es simétrica respecto de cada línea radial de
la rejilla) o ``cruz`` (cuatro triángulos por celda, con las dos diagonales).

La variable de entorno DIAG_LEY cambia parámetros de la ley del caso para una
prueba (``mg=0.05`` o ``residual_cohesion=25``): las tensiones de la solución
no dependen del flujo.
"""
import dataclasses
import math
import os
import sys
from types import SimpleNamespace

sys.path.insert(0, '.')
import estudio_hueco_fragil as e                                    # noqa: E402
from ogr_fem2d.engine.compiled import RUST                          # noqa: E402
from ogr_fem2d.engine.mesh_radial import graded_radii               # noqa: E402
from ogr_fem2d.engine.reference import solver                       # noqa: E402
from ogr_fem2d.engine.reference.quadrature import AXISYMMETRIC      # noqa: E402

LS = solver.LineSearch(0.8, 5.0, 25.0, 0.01, 6)


def case_of(number):
    """The case, with the law changed by DIAG_LEY (a diagnostic, not the case)."""
    case = e.Case(number)
    changes = {k: float(v) for k, v in (kv.split("=") for kv in os.environ.get("DIAG_LEY", "").split(",") if kv)}
    if changes:
        case.law = dataclasses.replace(case.law, **changes)
        print("ley cambiada:", changes, flush=True)
    return case


def _grid(radii, n_other, place):
    """Nodes on demand on the quarter-spacing grid of the cells (4 per cell
    each way), placed by ``place(r, k)``; triangles of six nodes from three
    grid points."""
    n_radial = len(radii) - 1
    nodes, index, elements = [], {}, []

    def r_of(i):
        cell, rem = divmod(i, 4)
        if cell >= n_radial:
            return radii[-1]
        return radii[cell] + (radii[cell + 1] - radii[cell]) * rem / 4.0

    def node(p):
        if p not in index:
            index[p] = len(nodes)
            nodes.append(place(r_of(p[0]), p[1]))
        return index[p]

    def triangle(p1, p2, p3):
        mids = [((p[0] + q[0]) // 2, (p[1] + q[1]) // 2) for p, q in ((p1, p2), (p2, p3), (p3, p1))]
        elements.append(tuple(node(p) for p in (p1, p2, p3, *mids)))

    return nodes, index, elements, triangle


def ring_mesh(a, b, n_radial, n_theta, growth, pattern):
    radii = graded_radii(a, b, n_radial, growth)
    last_k = 4 * n_theta

    def place(r, k):
        if k == 0:
            return (r, 0.0)
        if k == last_k:
            return (0.0, r)
        t = 0.5 * math.pi * k / last_k
        return (r * math.cos(t), r * math.sin(t))

    nodes, index, elements, triangle = _grid(radii, n_theta, place)
    for i in range(n_radial):
        for k in range(n_theta):
            A, B, C, D = (4 * i, 4 * k), (4 * i + 4, 4 * k), (4 * i + 4, 4 * k + 4), (4 * i, 4 * k + 4)
            M = (4 * i + 2, 4 * k + 2)
            if pattern == "cruz":
                for t in ((A, B, M), (B, C, M), (C, D, M), (D, A, M)):
                    triangle(*t)
            elif pattern == "alterno" and k % 2:
                triangle(A, B, D)
                triangle(B, C, D)
            else:
                triangle(A, B, C)
                triangle(A, C, D)
    last_i = 4 * n_radial
    pick = lambda test: sorted((n for p, n in index.items() if test(p)),      # noqa: E731
                               key=lambda n: (math.hypot(*nodes[n]), math.atan2(nodes[n][1], nodes[n][0])))
    return SimpleNamespace(nodes=nodes, elements=elements,
                           hole=pick(lambda p: p[0] == 0), outer=pick(lambda p: p[0] == last_i),
                           x_axis=pick(lambda p: p[1] == 0), y_axis=pick(lambda p: p[1] == last_k))


def ring(number, pattern, n_radial, n_theta, growth, steps=None, quiet=False):
    case = case_of(number)
    d, f = case.data, case.case["modelo"]["fase"]
    mesh = ring_mesh(d["a"], d["b"], n_radial, n_theta, growth, pattern)
    restrained = {2 * n + 1 for n in mesh.x_axis} | {2 * n for n in mesh.y_axis}
    for n in mesh.outer:
        restrained |= {2 * n, 2 * n + 1}
    model = solver.Model(mesh.nodes, mesh.elements, [case.law] * len(mesh.elements), frozenset(restrained))
    points = solver.integration_points(model)
    q = d["q"]
    result = solver.solve_stage(model, [(-q, -q, -q, 0.0)] * len(points), [0.0] * (2 * len(mesh.nodes)),
                                steps or f["escalones"], f["tolerancia"], f["iteraciones_max"],
                                f["particiones_max"], RUST, line_search=LS)
    out = e.compare(mesh, points, result, case)
    us = [-(result.displacement[2 * n] * mesh.nodes[n][0] + result.displacement[2 * n + 1] * mesh.nodes[n][1])
          / d["a"] for n in mesh.hole]
    inside = [(p, a) for p, a in zip(points, result.states) if math.hypot(*p.xy) < out["c"] - out["h"]]
    unmarked_inside = sum(1 for _p, a in inside if not a[0])
    ref_u = case.reference["u_a"]
    if not quiet:
        print(f"anillo {number} {pattern} {n_radial} x {n_theta}, g = {growth:.6f}, "
              f"{steps or f['escalones']} escalones: tensiones {100 * out['stress_error']:.3f} % de q; "
              f"marcas entre {out['marked_far']:.4f} y {out['unmarked_near']:.4f}, c = {out['c']:.4f}, "
              f"h = {out['h']:.4f} ({'cumple' if out['c_ok'] else 'NO cumple'}); "
              f"sin marcar dentro de c - h: {unmarked_inside} de {len(inside)}; "
              f"u(a) de {min(us):.5f} a {max(us):.5f} (solucion {ref_u:.5f}; "
              f"dispersion {100 * (max(us) - min(us)) / ref_u:.3f} %); {result.cuts} particiones", flush=True)
    return mesh, points, result, out


def strip(n_radial, growth, steps=None, case=None, label="011"):
    """Case 011 as an axisymmetric strip: x the radius, y the axis."""
    case = case or e.Case("011")
    d, f = case.data, case.case["modelo"]["fase"]
    radii = graded_radii(d["a"], d["b"], n_radial, growth)
    height = radii[1] - radii[0]
    nodes, index, elements, triangle = _grid(radii, 1, lambda r, k: (r, height * k / 4.0))
    for i in range(n_radial):
        A, B, C, D = (4 * i, 0), (4 * i + 4, 0), (4 * i + 4, 4), (4 * i, 4)
        triangle(A, B, C)
        triangle(A, C, D)
    restrained = {2 * n + 1 for n in range(len(nodes))}                       # eps_z = 0
    restrained |= {2 * n for p, n in index.items() if p[0] == 4 * n_radial}   # u(b) = 0
    model = solver.Model(nodes, elements, [case.law] * len(elements), frozenset(restrained),
                         analysis=AXISYMMETRIC)
    points = solver.integration_points(model)
    q = d["q"]
    result = solver.solve_stage(model, [(-q, -q, -q, 0.0)] * len(points), [0.0] * (2 * len(nodes)),
                                steps or f["escalones"], f["tolerancia"], f["iteraciones_max"],
                                f["particiones_max"], RUST, line_search=LS)
    ref = case.reference
    c = ref["c"]
    h = next(r1 - r0 for r0, r1 in zip(radii, radii[1:]) if r0 <= c <= r1)
    worst = 0.0
    for p, s in zip(points, result.stresses):
        r = p.xy[0]
        cell = next(r1 - r0 for r0, r1 in zip(radii, radii[1:]) if r0 <= r <= r1)
        if abs(r - c) <= cell:
            continue
        e_r, e_t = ref["stress"](r)
        worst = max(worst, abs(-s[0] - e_r) / q, abs(-s[2] - e_t) / q)        # (r, z, theta, rz)
    marked = [p.xy[0] for p, a in zip(points, result.states) if a[0]]
    unmarked = [p.xy[0] for p, a in zip(points, result.states) if not a[0]]
    far, near = max(marked), min(unmarked)
    us = [-result.displacement[2 * n] for p, n in index.items() if p[0] == 0]
    # sigma_z against the in-plane pair in the marked points (compression positive)
    edge = sum(1 for s, a in zip(result.stresses, result.states)
               if a[0] and abs(s[1] - s[2]) <= 1e-9 * q)
    n_marked = sum(1 for a in result.states if a[0])
    print(f"franja axisimetrica {label}, {n_radial} elementos, g = {growth:.6f}, "
          f"{steps or f['escalones']} escalones: tensiones {100 * worst:.3f} % de q; "
          f"marcas entre {far:.4f} y {near:.4f}, c = {c:.4f}, h = {h:.4f} "
          f"({'cumple' if far - h <= c <= near + h else 'NO cumple'}); "
          f"u(a) de {min(us):.6f} a {max(us):.6f} (solucion {ref['u_a']:.6f}; error "
          f"{100 * max(abs(u - ref['u_a']) for u in us) / ref['u_a']:.3f} %); "
          f"sigma_z = sigma_theta (arista) en {edge} de {n_marked} marcados; {result.cuts} particiones",
          flush=True)
    return sum(us) / len(us)


if __name__ == "__main__":
    if sys.argv[1] == "franja":
        strip(int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else None)
    else:
        ring(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), float(sys.argv[6]),
             int(sys.argv[7]) if len(sys.argv) > 7 else None)
