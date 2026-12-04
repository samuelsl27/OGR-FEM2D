# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""El detalle del diagnóstico de los huecos frágiles (spec 008, T9 y T15):

    python estudios_2026-12-04/diag_hueco_detalle.py premarcado <011|012> <patron> <n_radial> <n_theta> <crecimiento>
    python estudios_2026-12-04/diag_hueco_detalle.py puntos     <011|012> <patron> <n_radial> <n_theta> <crecimiento> [escalones]

(desde comprobaciones/). ``premarcado``: el anillo con todos los puntos de r <
c ya marcados (residuales) desde el principio: un problema perfectamente
plástico, sin ablandamiento. Si su final es admisible para la ley frágil (los
marcados, en la superficie residual; los no marcados, dentro de la de pico),
es TAMBIÉN un equilibrio del problema frágil en esa malla: el que la solución
cerrada describe. ``puntos``: en el final de la excavación paso a paso, las
tensiones medias por corona de celdas frente a la solución, y los puntos sin
marcar dentro de la zona rota: su sigma_theta frente a la residual y la de
pico para su sigma_r.
"""
import math
import sys

sys.path.insert(0, '.')
sys.path.insert(0, 'estudios_2026-12-04')
import diag_hueco_simetria as ds                                    # noqa: E402
import estudio_hueco_fragil as e                                    # noqa: E402
import hueco_fragil as hf                                           # noqa: E402
from ogr_fem2d.engine.compiled import RUST                          # noqa: E402
from ogr_fem2d.engine.reference import solver                       # noqa: E402


def polar(p, s):
    r, t = math.hypot(*p.xy), math.atan2(p.xy[1], p.xy[0])
    cs, sn = math.cos(t), math.sin(t)
    return (r, -(s[0] * cs * cs + s[1] * sn * sn + 2 * s[3] * sn * cs),
            -(s[0] * sn * sn + s[1] * cs * cs - 2 * s[3] * sn * cs))


def hole_of(case, residual=False):
    d = case.data
    if case.number == "011":
        key = "residual" if residual else "pico"
        return hf.Hole(E=d["E"], nu=d["nu"], p0=d["q"], a=d["a"], psi=0.0,
                       c=d[key]["c"], phi=math.radians(d[key]["phi"]))
    key = "residual" if residual else "pico"
    return hf.Hole(E=d["E"], nu=d["nu"], p0=d["q"], a=d["a"], psi=0.0, sigma_c=d["sigma_ci"],
                   m=d[key]["mb"], s=d[key]["s"])


def premarked(number, pattern, n_radial, n_theta, growth):
    case = ds.case_of(number)
    d, f = case.data, case.case["modelo"]["fase"]
    mesh = ds.ring_mesh(d["a"], d["b"], n_radial, n_theta, growth, pattern)
    restrained = {2 * n + 1 for n in mesh.x_axis} | {2 * n for n in mesh.y_axis}
    for n in mesh.outer:
        restrained |= {2 * n, 2 * n + 1}
    model = solver.Model(mesh.nodes, mesh.elements, [case.law] * len(mesh.elements), frozenset(restrained))
    points = solver.integration_points(model)
    c, q = case.reference["c"], d["q"]
    states = [[1.0 if math.hypot(*p.xy) < c else 0.0] for p in points]
    result = solver.solve_stage(model, [(-q, -q, -q, 0.0)] * len(points), [0.0] * (2 * len(mesh.nodes)),
                                f["escalones"], f["tolerancia"], f["iteraciones_max"], f["particiones_max"],
                                RUST, line_search=ds.LS, initial_states=states)
    out = e.compare(mesh, points, result, case)
    peak, resid = hole_of(case), hole_of(case, True)
    changed = sum(1 for a, b in zip(states, result.states) if a[0] != b[0])
    worst_un, worst_mk = -1e30, 0.0
    for p, s, a in zip(points, result.stresses, result.states):
        r, s_r, s_t = polar(p, s)
        if a[0]:
            worst_mk = max(worst_mk, abs(s_t - hf.peak_theta(resid, s_r)) / q)
        else:
            worst_un = max(worst_un, (s_t - hf.peak_theta(peak, s_r)) / q)
    us = [-(result.displacement[2 * n] * mesh.nodes[n][0] + result.displacement[2 * n + 1] * mesh.nodes[n][1])
          / d["a"] for n in mesh.hole]
    print(f"premarcado {number} {pattern} {n_radial} x {n_theta}: tensiones {100 * out['stress_error']:.3f} % de q; "
          f"marcas que cambian en la fase: {changed}; no marcados, sigma_theta - pico = {100 * worst_un:.3f} % de q "
          f"en el peor (negativo: dentro del pico); marcados, |sigma_theta - residual| <= {100 * worst_mk:.3f} % de q; "
          f"u(a) de {min(us):.5f} a {max(us):.5f}; {result.cuts} particiones", flush=True)


def detail(number, pattern, n_radial, n_theta, growth, steps=None):
    case = ds.case_of(number)
    q = case.data["q"]
    mesh, points, result, out = ds.ring(number, pattern, n_radial, n_theta, growth, steps)
    peak, resid = hole_of(case), hole_of(case, True)
    c, h = out["c"], out["h"]
    radii = sorted({round(math.hypot(*mesh.nodes[n]), 12) for n in mesh.x_axis})[::2]
    print("corona r0-r1 | puntos, marcados | media sigma_r, sigma_theta | solucion en el centro de masas | error % de q")
    for r0, r1 in zip(radii, radii[1:]):
        if r0 > 1.6 * c:
            break
        w = sr = st = rr = 0.0
        n = mk = 0
        for p, s, a in zip(points, result.stresses, result.states):
            r, s_r, s_t = polar(p, s)
            if r0 <= r < r1:
                w += p.weight
                sr += p.weight * s_r
                st += p.weight * s_t
                rr += p.weight * r
                n += 1
                mk += bool(a[0])
        e_r = sum(p.weight * case.reference["stress"](math.hypot(*p.xy))[0] for p in points
                  if r0 <= math.hypot(*p.xy) < r1) / w
        e_t = sum(p.weight * case.reference["stress"](math.hypot(*p.xy))[1] for p in points
                  if r0 <= math.hypot(*p.xy) < r1) / w
        print(f"  {r0:.3f}-{r1:.3f} | {n:4d}, {mk:4d} | {sr / w:8.3f} {st / w:8.3f} | {e_r:8.3f} {e_t:8.3f} | "
              f"{100 * (sr / w - e_r) / q:7.3f} {100 * (st / w - e_t) / q:7.3f}")
    print("sin marcar con r < c - h: r, sigma_r, sigma_theta | residual y pico para su sigma_r")
    shown = 0
    for p, s, a in zip(points, result.stresses, result.states):
        r, s_r, s_t = polar(p, s)
        if not a[0] and r < c - h and shown < 12:
            shown += 1
            print(f"  r = {r:.4f}: {s_r:8.3f} {s_t:8.3f} | {hf.peak_theta(resid, s_r):8.3f} "
                  f"{hf.peak_theta(peak, s_r):8.3f}")


if __name__ == "__main__":
    args = sys.argv[2:]
    if sys.argv[1] == "premarcado":
        premarked(args[0], args[1], int(args[2]), int(args[3]), float(args[4]))
    else:
        detail(args[0], args[1], int(args[2]), int(args[3]), float(args[4]),
               int(args[5]) if len(args) > 5 else None)
