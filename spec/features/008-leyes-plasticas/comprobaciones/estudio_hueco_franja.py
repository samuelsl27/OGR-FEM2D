# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
El estudio de malla de los casos 011 y 012 con la simetría axial impuesta
(spec 008, T9 y T15, D5 bis): la franja en axisimetría de tests/_brittle_
hole.py, con el protocolo de su esperado.json.

    python estudio_hueco_franja.py <caso: 011 | 012> <n_radial> <crecimiento> [--escalones N] [--referencia]

Excava el hueco con la variante de Rust (o la referencia) e imprime las
comparaciones del caso: el mayor error de las tensiones lejos del salto, el
radio plástico por las marcas frente a c y la longitud del elemento, u(a) y
cuántos puntos marcados tienen σz estrictamente intermedia (lo que supone
el desplazamiento de la solución cerrada). No es un test: el del caso usa
las mismas funciones.
"""
import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import _brittle_hole as bh                                # noqa: E402
from ogr_fem2d.engine.compiled import RUST                # noqa: E402
from ogr_fem2d.engine.reference import solver             # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("caso", choices=sorted(bh.FOLDERS))
    ap.add_argument("n_radial", type=int)
    ap.add_argument("growth", type=float)
    ap.add_argument("--escalones", type=int, default=None)
    ap.add_argument("--referencia", action="store_true")
    a = ap.parse_args()
    case = bh.Case(a.caso)
    t0 = time.perf_counter()
    radii, mesh, result = bh.solve(case, a.n_radial, a.growth,
                                   solver.REFERENCE if a.referencia else RUST, a.escalones)
    out = bh.compare(case, radii, mesh, result)
    print(f"caso {a.caso}, franja de {a.n_radial} elementos, g = {a.growth:.6f}, {result.steps} escalones, "
          f"{result.repeats} repeticiones por la caida: tensiones {100 * out['stress_error']:.3f} % de q; "
          f"marcas entre {out['marked_far']:.4f} y {out['unmarked_near']:.4f}, c = {out['c']:.4f}, "
          f"h = {out['h']:.4f} ({'cumple' if out['c_ok'] else 'NO cumple'}); u(a) de {min(out['u_a']):.6f} "
          f"a {max(out['u_a']):.6f} (solucion {case.reference['u_a']:.6f}, {100 * out['u_a_error']:.2f} %); "
          f"sigma_z estrictamente intermedia en {out['sigma_z_intermediate']} de {out['marked']} marcados; "
          f"{result.cuts} particiones; {time.perf_counter() - t0:.1f} s", flush=True)
