# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
Spec 041, T20 (D19): EJ-THM-01 con los 47 tubos como huecos.

**Es una comparación, no una validación**: no hay solución exacta, y Yan et
al. (2019) no está en la bibliografía.

Lee el montaje de la reproducción (``EJ-THM-01_congelacion.ogrfem2d``, que no
se toca), donde los tubos son un anillo con convección repartida, y lo cambia
por 47 huecos octogonales de perímetro 0.339 m con h = 50 W/m2/C en su
contorno. Lo demás queda igual. Mide el espesor con T <= -2 C a los 30, 80 y 130
días en la clave (x = 0.05, que pasa por un tubo) y en el lateral (y = 1, a mitad
entre dos tubos separados 1.19 m), como la reproducción; y además entre los dos
tubos de la clave (x = 0.35) y en el tubo del lateral (y = 0.4).

    .venv/Scripts/python spec/completed/041-agua-consolidacion-y-termico/comprobaciones/tubos.py anillo
    .venv/Scripts/python spec/completed/041-agua-consolidacion-y-termico/comprobaciones/tubos.py tubos <pasos> <nudos del contorno> \
        <lado máximo> <nudos por elemento> [h]

Autor: Samuel Sáez López
"""
import math
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "ogr_fem2d").is_dir())
sys.path.insert(0, str(ROOT))
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import ogr_file, translate  # noqa: E402
from ogr_fem2d.model import thermal as mt  # noqa: E402
from ogr_fem2d.results import thermal as rt  # noqa: E402

SOURCE = (ROOT.parent / "Referencias/Ejemplos/2026_12_17_Reproduccion_RS2"
          / "EJ-THM-01-artificial-ground-freezing-tunnel/fem2d/EJ-THM-01_congelacion.ogrfem2d")
PERIMETER, H = 0.339, 50.0


def tubes(m, steps, nodes, size, npe, h=H):
    r = PERIMETER / (16.0 * math.sin(math.pi / 8.0))
    holes, conditions = [], list(m.thermal_conditions[:2])
    n = len(m.stages)
    for i, (x, y) in enumerate(m.boundary("mat1").vertices):
        ring = tuple((x + r * math.cos(a), y + r * math.sin(a))
                     for a in (math.pi * k / 4.0 for k in range(8)))
        holes.append(md.Boundary(f"t{i}", md.EXCAVATION, ring, True))
        for a, b in ((0, 4), (4, 0)):                       # I-85: un contorno cerrado, en dos
            conditions.append(md.ThermalCondition(
                md.THERMAL_CONVECTION, md.Span(f"t{i}", ring[a], ring[b]), None, (True,) * n,
                (1.0,) * n, h, "f1"))
    soil = [md.Assignment((0.0, 0.5), "m1", (False,) * n)]
    gone = [md.Assignment(tuple(v), "m1", (True,) * n) for v in m.boundary("mat1").vertices]
    return translate.mesh(replace(
        m, boundaries=(replace(m.boundary("ext1"), segments=()), *holes),
        assignments=tuple(soil + gone), mesh=None,
        thermal_conditions=tuple(conditions), thermal=replace(m.thermal, steps=steps),
        mesh_settings=replace(m.mesh_settings, boundary_nodes=nodes, max_size=size,
                              nodes_per_element=npe)))


def thickness(view, points, at):
    """El tramo con T <= -2 C (un hueco cuenta como helado), cortes lineales."""
    t = [view.at("temperature", *p) for p in points]
    t = np.array([-99.0 if v is None or math.isnan(v) else v for v in t])
    cold = np.flatnonzero(t <= -2.0)
    if not len(cold):
        return 0.0
    i, j = cold[0], cold[-1]

    def cut(a, b):
        return at[a] if t[a] == t[b] else at[a] + (at[b] - at[a]) * (-2.0 - t[a]) / (t[b] - t[a])
    low = cut(i - 1, i) if i else at[i]
    high = cut(j, j + 1) if j + 1 < len(at) else at[j]
    return high - low


def main():
    began = time.time()
    m = ogr_file.read(SOURCE)
    if sys.argv[1] == "tubos":
        h = float(sys.argv[6]) if len(sys.argv) > 6 else H
        m = tubes(m, int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]), h)
    print(" ".join(sys.argv[1:]), "| nudos", len(m.mesh.nodes), flush=True)
    up, side = np.arange(2.0, 12.0, 0.01), np.arange(1.0, 12.5, 0.01)
    for k, st in enumerate(mt.stages(m)):
        view = rt.ThermalView(None, k, rt.as_stored(st), m.mesh.nodes, m.mesh.elements)
        print(f"  día {m.stages[k].time / 86400.0:.0f}: clave "
              f"{thickness(view, [(0.05, y) for y in up], up):.2f} m, lateral "
              f"{thickness(view, [(x, 1.0) for x in side], side):.2f} m; entre tubos de la clave "
              f"{thickness(view, [(0.35, y) for y in up], up):.2f} m, tubo del lateral "
              f"{thickness(view, [(x, 0.4) for x in side], side):.2f} m; converge "
              f"{st.converged} ({time.time() - began:.0f} s)", flush=True)


if __name__ == "__main__":
    main()
