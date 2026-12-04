# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
El estudio de malla del caso 011 (el hueco en Mohr-Coulomb frágil; spec
008, T9), con el protocolo de su esperado.json, escrito antes de medir.

    python estudio_hueco_fragil.py <n_radial> <n_theta> <crecimiento> [--escalones N] [--referencia]

Excava el hueco con la variante de Rust (o la referencia) e imprime las tres
comparaciones del caso: el mayor error de las tensiones lejos del salto, el
radio plástico por las marcas frente a c y la longitud del elemento, u(a) en
los nudos del hueco; y si σz es intermedia en los puntos marcados. No es un
test: tests/test_case011_v0018.py usa ``solve`` y ``compare``.
"""
import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

import hueco_fragil as hf                                 # noqa: E402
from ogr_fem2d.engine.compiled import RUST                # noqa: E402
from ogr_fem2d.engine.mesh_radial import quarter_annulus  # noqa: E402
from ogr_fem2d.engine.reference import mohr_coulomb as mc  # noqa: E402
from ogr_fem2d.engine.reference import solver             # noqa: E402

CASE = json.loads((ROOT / "validacion" / "casos" / "011-hueco-mohr-coulomb-fragil" / "esperado.json")
                  .read_text("utf-8"))
D = CASE["datos"]
DEG = math.radians
LAW = mc.MohrCoulomb(D["E"], D["nu"], D["pico"]["c"], DEG(D["pico"]["phi"]), DEG(D["psi"]),
                     residual_cohesion=D["residual"]["c"], residual_phi=DEG(D["residual"]["phi"]))
HOLE = hf.Hole(E=D["E"], nu=D["nu"], p0=D["q"], a=D["a"], psi=DEG(D["psi"]),
               c=D["pico"]["c"], phi=DEG(D["pico"]["phi"]),
               c_r=D["residual"]["c"], phi_r=DEG(D["residual"]["phi"]))
REFERENCE = hf.finite(HOLE, D["b"])


def solve(n_radial, n_theta, growth, steps=None, variant=RUST):
    """The excavation: (mesh, points, result)."""
    f = CASE["modelo"]["fase"]
    mesh = quarter_annulus(D["a"], D["b"], n_radial, n_theta, growth)
    restrained = set()
    for n in mesh.x_axis:
        restrained.add(2 * n + 1)
    for n in mesh.y_axis:
        restrained.add(2 * n)
    for n in mesh.outer:
        restrained |= {2 * n, 2 * n + 1}
    model = solver.Model(mesh.nodes, mesh.elements, [LAW] * len(mesh.elements), frozenset(restrained))
    points = solver.integration_points(model)
    q = D["q"]
    result = solver.solve_stage(model, [(-q, -q, -q, 0.0)] * len(points), [0.0] * (2 * len(mesh.nodes)),
                                steps or f["escalones"], f["tolerancia"], f["iteraciones_max"],
                                f["particiones_max"], variant,
                                line_search=solver.LineSearch(0.8, 5.0, 25.0, 0.01, 6))
    return mesh, points, result


def radial_length(mesh, r):
    """The radial length of the element ring that contains radius r."""
    radii = sorted({round(math.hypot(*mesh.nodes[n]), 12) for n in mesh.x_axis})
    for r0, r1 in zip(radii[::2], radii[2::2]):              # corner nodes of T6
        if r0 <= r <= r1:
            return r1 - r0
    return radii[2] - radii[0]


def compare(mesh, points, result):
    """The three comparisons of the case and the check of sigma_z."""
    q, c = D["q"], REFERENCE["c"]
    h = radial_length(mesh, c)
    worst = 0.0
    for p, s in zip(points, result.stresses):
        r = math.hypot(*p.xy)
        if abs(r - c) <= radial_length(mesh, r):
            continue
        t = math.atan2(p.xy[1], p.xy[0])
        cs, sn = math.cos(t), math.sin(t)
        s_r = -(s[0] * cs * cs + s[1] * sn * sn + 2 * s[3] * sn * cs)     # compression +
        s_t = -(s[0] * sn * sn + s[1] * cs * cs - 2 * s[3] * sn * cs)
        e_r, e_t = REFERENCE["stress"](r)
        worst = max(worst, abs(s_r - e_r) / q, abs(s_t - e_t) / q)
    marked = [math.hypot(*p.xy) for p, a in zip(points, result.states) if a and a[0]]
    unmarked = [math.hypot(*p.xy) for p, a in zip(points, result.states) if not (a and a[0])]
    far, near = max(marked), min(unmarked)
    intermediate = True
    for p, s, a in zip(points, result.stresses, result.states):
        if a and a[0]:
            hi, lo, _ = mc.principal_in_plane(s[0], s[1], s[3])
            intermediate &= lo - 1e-9 * q <= s[2] <= hi + 1e-9 * q
    hole = [n for n in range(len(mesh.nodes))
            if abs(math.hypot(*mesh.nodes[n]) - D["a"]) < 1e-9]
    u_err = max(abs(-(result.displacement[2 * n] * mesh.nodes[n][0] + result.displacement[2 * n + 1]
                      * mesh.nodes[n][1]) / D["a"] - REFERENCE["u_a"]) / REFERENCE["u_a"] for n in hole)
    return {"stress_error": worst, "marked_far": far, "unmarked_near": near, "c": c, "h": h,
            "c_ok": far - h <= c <= near + h, "u_a_error": u_err, "sigma_z_intermediate": intermediate}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("n_radial", type=int)
    ap.add_argument("n_theta", type=int)
    ap.add_argument("growth", type=float)
    ap.add_argument("--escalones", type=int, default=None)
    ap.add_argument("--referencia", action="store_true")
    a = ap.parse_args()
    mesh, points, result = solve(a.n_radial, a.n_theta, a.growth, a.escalones,
                                 solver.REFERENCE if a.referencia else RUST)
    out = compare(mesh, points, result)
    print(f"{a.n_radial} x {a.n_theta}, g = {a.growth:.6f}, {a.escalones or 'escalones del caso'}: "
          f"tensiones {100 * out['stress_error']:.3f} % de q; c entre {out['marked_far']:.4f} y "
          f"{out['unmarked_near']:.4f} frente a {out['c']:.4f} (h = {out['h']:.4f}, "
          f"{'cumple' if out['c_ok'] else 'NO cumple'}); u(a) {100 * out['u_a_error']:.3f} %; "
          f"sigma_z intermedia en los marcados: {out['sigma_z_intermediate']}; "
          f"{result.cuts} particiones")
