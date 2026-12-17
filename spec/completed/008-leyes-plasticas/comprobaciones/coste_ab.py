# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Coste A/B de la llamada por iteración de Rust (spec 008, requisito no
funcional: una ley nueva no hace más lenta la integración de las demás).

    python coste_ab.py <árbol> [--estado]

Mide la mediana de 40 llamadas a `update` de la variante de Rust en dos
modelos: el anillo de Mohr-Coulomb del caso 002 en la malla de su caso
(ψ = φ, un incremento que plastifica) y la zapata del caso 008 en su malla
gruesa (Tresca, un asiento que plastifica). Con --estado pasa además un
estado de una columna (solo el árbol nuevo lo admite). Se corre alternando
el árbol de antes y el de ahora, varias veces, y se comparan las medianas.
No es un test.
"""
import statistics
import sys
import time
from pathlib import Path

import numpy as np

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
sys.path.insert(0, str(tree / "tests"))
import _footing as ft                                    # noqa: E402
import _hole                                             # noqa: E402
from ogr_fem2d.engine.compiled import RUST               # noqa: E402
from ogr_fem2d.engine.reference import mohr_coulomb as mc  # noqa: E402
from ogr_fem2d.engine.reference import solver            # noqa: E402

state = "--estado" in sys.argv
closed = _hole.closed


def measure(m, start, du):
    points = solver.integration_points(m)
    prepared = RUST.prepare(solver.geometry(m, points))
    start = np.array(start, dtype=float)
    states = np.zeros((len(points), 1)) if state else None
    times = []
    for _ in range(40):
        t0 = time.perf_counter()
        prepared.update(start, du, states) if state else prepared.update(start, du)
        times.append(time.perf_counter() - t0)
    return statistics.median(times) * 1e3


law = mc.MohrCoulomb(closed.E, closed.NU, closed.COH, closed.PHI, closed.PHI)
mesh, m = _hole.model(21.0, 16, 16, 1.2, law)
n = len(solver.integration_points(m))
du = np.random.default_rng(1).uniform(-1e-3, 1e-3, 2 * len(mesh.nodes))
ring = measure(m, [_hole.FIELD] * n, du)

fmesh = ft.mesh_for(30.0, 30.0, 0.5, 1.5 ** 0.5)
fm = solver.Model(fmesh.nodes, fmesh.elements, [ft.TRESCA] * len(fmesh.elements), frozenset())
nf = len(solver.integration_points(fm))
du = np.zeros(2 * len(fmesh.nodes))
for k in ft.footing_nodes(fmesh):
    du[2 * k + 1] = -0.01
footing = measure(fm, [(0.0,) * 4] * nf, du)
print(f"anillo {n} puntos: {ring:.3f} ms   zapata {nf} puntos: {footing:.3f} ms")
