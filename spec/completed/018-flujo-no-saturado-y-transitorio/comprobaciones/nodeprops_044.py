# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The finding of _node_props in case 044 (pedido_ogr_core_018.md).

With OGR Core 0.2.24 (the measure of 2026-12-09, nodeprops_044.txt) the
core gave a node the storage of the first element that holds it; this
script measured it against the same case with that method replaced, in this
process only, by the area-weighted mean of its elements. OGR Core 0.2.26
mounts the storage element by element (``_node_storage``): ``_node_props``
is gone, the replacement is not needed, and the column "core" is what
"averaged" was. With a core without ``_node_props`` only that one runs.

Run from the root of the repository:
    .venv/Scripts/python spec/completed/018-flujo-no-saturado-y-transitorio/comprobaciones/nodeprops_044.py
"""
import dataclasses
import sys

sys.path[:0] = [".", "tests"]
import _cases_018 as c  # noqa: E402
import ogr_core  # noqa: E402
from ogr_core.fem import seepage  # noqa: E402

orig = getattr(seepage.TransientSeepageSolver, "_node_props", None)


def averaged(self):
    mesh = self.mesh
    acc = [0.0] * mesh.node_count
    wsum = [0.0] * mesh.node_count
    first = orig(self)
    for e in mesh.elements:
        p = self.props_for(e)
        a3 = e.area(mesh) / 3.0
        for nid in e.nodes:
            acc[nid] += a3 * p.specific_storage
            wsum[nid] += a3
    return [dataclasses.replace(first[i], specific_storage=acc[i] / wsum[i]) if first[i]
            else None for i in range(mesh.node_count)]


runs = [("core", None)] + ([("averaged", averaged)] if orig is not None else [])
print(f"ogr_core {ogr_core.__version__}")
for label, patch in runs:
    if patch:
        seepage.TransientSeepageSolver._node_props = patch
    for case in (2, 3):
        for size in (0.05, 0.025):
            r = c.measure_044(c.column_044(case, size, 50), case)
            print(f"{label:8s} case {case} h={size}: " + " ".join(
                f"{t:g}:{v * 100:.2f}" for t, v in r["errors"].items() if t >= 0.025), flush=True)
if orig is not None:
    seepage.TransientSeepageSolver._node_props = orig
