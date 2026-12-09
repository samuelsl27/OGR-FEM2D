# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The finding of _node_props measured: the same case with the storage of a
node the area-weighted mean of its elements (an experiment: the core's
method replaced in this process only; saturated, so only Ss is read)."""
import sys, time, dataclasses; sys.path.insert(0, "tests")
import _cases_018 as c
from ogr_core.fem import seepage

orig = seepage.TransientSeepageSolver._node_props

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
    return [dataclasses.replace(first[i], specific_storage=acc[i] / wsum[i]) if first[i] else None
            for i in range(mesh.node_count)]

for label, patch in (("core", None), ("averaged", averaged)):
    if patch: seepage.TransientSeepageSolver._node_props = patch
    for case in (2, 3):
        for size in (0.05, 0.025):
            r = c.measure_044(c.column_044(case, size, 50), case)
            e = r["errors"]
            print(f"{label:8s} case {case} h={size}: " + " ".join(f"{t:g}:{v*100:.2f}" for t, v in e.items() if t >= 0.025), flush=True)
seepage.TransientSeepageSolver._node_props = orig
