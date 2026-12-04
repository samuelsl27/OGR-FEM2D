# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Dónde cae el frente de rotura de los casos 011 y 012 según dónde caigan los
bordes de las celdas de la malla (spec 008, T15; changelog v0.0.22).

    python barrido_hueco_franja.py <caso: 011 | 012> [--n N ...] [--s S ...] [--ns K]
                                   [--escalones E ...] [--mg MG] [--traza]

La franja de tests/_brittle_hole.py con n elementos y crecimiento
1.69^(s / (n / 8)): s = 1 es la familia del estudio del caso; otro s, la
misma cantidad de elementos con los bordes en otro sitio. Para cada malla y
cada número de escalones imprime dónde cae c dentro de su celda (0 en el
borde interior, 1 en el exterior), el error de las tensiones (la comparación
del caso), el frente (el último punto marcado) en longitudes de celda desde
c, y si las marcas encierran c. Al final de cada n, el peor error, en
cuántas mallas las marcas no encierran c y en cuántas el frente depende de
los escalones.

Con --traza (una sola malla y un solo número de escalones), cada repetición
del incremento por la caída: cuántos puntos marca y entre qué radios.
--mg cambia el parámetro del potencial del caso 012 (no es el caso).

No es un test: los del caso usan las mismas funciones.
"""
import argparse
import dataclasses
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import _brittle_hole as bh                                # noqa: E402
from ogr_fem2d.engine.compiled import RUST                # noqa: E402


class _Traced:
    """La variante de Rust, apuntando qué marcas trae cada llamada."""

    name = "traced"

    def __init__(self):
        self.log, self.now = [], None

    def prepare(self, geometry):
        outer, inner, r = self, RUST.prepare(geometry), geometry.xy[:, 0]
        last = [None]

        class Prepared:
            def internal_forces(self, stresses):
                return inner.internal_forces(stresses)

            def integrate(self, *args):
                return inner.integrate(*args)

            def update(self, start, du, states=None):
                marks = states[:, 0] > 0
                new = marks if last[0] is None else marks & ~last[0]
                if new.any():
                    outer.log.append((outer.now, int(new.sum()), float(r[new].min()),
                                      float(r[new].max())))
                last[0] = marks.copy()
                return inner.update(start, du, states)

        return Prepared()


def growth(n: int, s: float) -> float:
    return 1.69 ** (s / (n / 8))


def measure(case, n, s, steps, variant=RUST, progress=None):
    d = case.data
    radii, mesh, model = bh.model(case.law, d["a"], d["b"], n, growth(n, s))
    settings = case.settings()
    settings["steps"] = steps
    if progress is not None:
        settings["progress"] = progress
    result = bh.excavate(model, d["q"], settings, variant)
    return radii, result, bh.compare(case, radii, mesh, result)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("caso", choices=sorted(bh.FOLDERS))
    ap.add_argument("--n", type=int, nargs="+", default=[32, 64, 128, 256])
    ap.add_argument("--s", type=float, nargs="+", default=None)
    ap.add_argument("--ns", type=int, default=16)
    ap.add_argument("--escalones", type=int, nargs="+", default=[20])
    ap.add_argument("--mg", type=float, default=None)
    ap.add_argument("--traza", action="store_true")
    a = ap.parse_args()
    case = bh.Case(a.caso)
    if a.mg is not None:
        case.law = dataclasses.replace(case.law, mg=a.mg)
    c = case.reference["c"]
    values = a.s if a.s is not None else [float(x) for x in np.linspace(0.80, 1.25, a.ns)]
    if a.traza:
        n, s, steps = a.n[0], values[0], a.escalones[0]
        traced = _Traced()

        def progress(it):
            traced.now = (it.increment, it.end)

        radii, result, out = measure(case, n, s, steps, traced, progress)
        near = [r for r in radii if c - 3 * out["h"] <= r <= c + 4 * out["h"]]
        print(f"caso {a.caso}, {n} elementos, s = {s:g}, {steps} escalones; c = {c:.4f}; bordes: "
              + " ".join(f"{r:.4f}" for r in near))
        for (number, end), count, low, high in traced.log:
            if high > c - 3 * out["h"]:
                print(f"  incremento {number} (hasta {end:.3f}): marca {count} puntos, de r = "
                      f"{low:.4f} a {high:.4f}")
        print(f"  al final: marcas hasta {out['marked_far']:.4f}, tensiones "
              f"{100 * out['stress_error']:.3f} % de q")
        sys.exit(0)
    for n in a.n:
        worst, outside, dependent = 0.0, 0, 0
        for s in values:
            cells, fronts = [], set()
            for steps in a.escalones:
                radii, result, out = measure(case, n, s, steps)
                inner = max(r for r in radii if r <= c)
                outer = min(r for r in radii if r > c)
                where = (c - inner) / (outer - inner)
                fronts.add(round(out["marked_far"], 9))
                worst = max(worst, out["stress_error"])
                outside += not out["c_ok"]
                cells.append(f"{steps} esc.: {100 * out['stress_error']:6.3f} %, frente "
                             f"{(out['marked_far'] - c) / out['h']:+.2f} h"
                             + ("" if out["c_ok"] else " (NO encierra c)"))
            dependent += len(fronts) > 1
            print(f"n = {n}, s = {s:.4f}, c a {where:.2f} de su celda | " + " | ".join(cells)
                  + ("  <- depende de los escalones" if len(fronts) > 1 else ""), flush=True)
        print(f"n = {n}: peor error {100 * worst:.3f} % de q; las marcas no encierran c en "
              f"{outside} corridas; el frente depende de los escalones en {dependent} de "
              f"{len(values)} mallas", flush=True)
