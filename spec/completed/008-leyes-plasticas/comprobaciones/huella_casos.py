# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Huella numérica de los casos del motor, para comprobar «bit a bit» que un
cambio del motor no mueve ningún número (spec 008, T1 y siguientes).

    python huella_casos.py <árbol del repositorio> <salida.npz>

Se corre con el `.venv` del proyecto sobre el árbol de antes (un worktree de
`main`) y sobre el de ahora, y se comparan las dos salidas con
`np.array_equal` (compara_huellas.py). Casos: el anillo de Mohr-Coulomb
grueso con particiones (002, la T3 de la 007), el 002 en la malla de su caso,
la zapata rígida del 008 en su malla gruesa con Rust y con la referencia, y
un modelo elástico de varias fases (test_analysis_v002). No es un test.
"""
import sys
from pathlib import Path

import numpy as np

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
sys.path.insert(0, str(tree / "tests"))

import random                                            # noqa: E402

import _footing as ft                                    # noqa: E402
import _hole                                             # noqa: E402
import test_analysis_v002 as v002                        # noqa: E402
from ogr_fem2d.engine import analysis                    # noqa: E402
from ogr_fem2d.engine import model as em                 # noqa: E402
from ogr_fem2d.engine.compiled import RUST               # noqa: E402
from ogr_fem2d.engine.reference import mohr_coulomb as mc  # noqa: E402
from ogr_fem2d.engine.reference import solver            # noqa: E402

closed = _hole.closed
out = {}


def keep(name, result):
    out[name + "/u"] = np.array(result.displacement)
    out[name + "/s"] = np.array([s if s is not None else (np.nan,) * 4 for s in result.stresses])
    out[name + "/p"] = np.array(result.plastic)
    out[name + "/h"] = np.array([r for *_k, r in result.history])


for psi in (0.0, closed.PHI):
    law = mc.MohrCoulomb(closed.E, closed.NU, closed.COH, closed.PHI, psi)
    for args, steps, its, cuts in (((21.0, 4, 2, 1.5), 1, 4, 6), ((21.0, 16, 8, 1.2), 10, 25, 4)):
        for variant in (solver.REFERENCE, RUST):
            _mesh, r = _hole.excavate(*args, law, steps, 1e-10, its, cuts, variant)
            keep(f"anillo/{psi:.3f}/{args[1]}x{args[2]}/{variant.name}", r)

mesh = ft.mesh_for(30.0, 30.0, 0.5, 1.5 ** 0.5)
for variant in (solver.REFERENCE, RUST):
    model = ft.rigid(mesh, [0.002, 0.004], dict(ft.STUDY, steps=10))
    for k, o in enumerate(analysis.run(model, variant)):
        keep(f"zapata/{k}/{variant.name}", o)

b = v002._blocks.block(True)
loads = v002.random_loads(b, random.Random(4))
twice = tuple(em.NodalLoad(f.node, 2 * f.fx, 2 * f.fy) for f in loads)
_, model = v002.block_model(True, [v002.stage(b, restraints=v002.rollers(b), nodal_loads=f)
                                   for f in (loads, twice, loads)])
for k, o in enumerate(analysis.run(model)):
    keep(f"elastico/{k}", o)

np.savez(sys.argv[2], **out)
print(len(out), "arrays")
