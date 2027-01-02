# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
Spec 041, T1 (D2): the ponded water of the cases 022, 023 and 047 before and
after its exact integration: how many sides the level cuts, and the resultant
of the ponded water on the whole boundary, which the hydrostatics gives
exactly: horizontal, gamma_w (L - y_low)^2 / 2; vertical, gamma_w times the
area of water over the ground.

``before(side)`` is the rule of the v0.0.208 (the pressure linear between the
two ends of the side, 0 at the dry one; a side whose middle is dry, nothing).

Run from the root of the repository: ``.venv/Scripts/python
spec/.../comprobaciones/embalse.py [022a] [022b] [023] [047]``.

Author: Samuel Sáez López
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").exists())
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

import _cases_018 as c18                                        # noqa: E402
import _cases_model as cm                                       # noqa: E402

from ogr_fem2d.engine import topology as tp                     # noqa: E402
from ogr_fem2d.engine.reference import loads as el              # noqa: E402
from ogr_fem2d.model import translate                           # noqa: E402


def before(side, gamma_w, surface):
    """The forces of the v0.0.208 on a side (corner, middle, corner)."""
    a, b = side[0], side[-1]
    mid = side[1] if len(side) == 3 else tuple(0.5 * (p + q) for p, q in zip(a, b))
    if el.water_level(surface, mid[0]) <= mid[1]:
        return [(0.0, 0.0)] * len(side)
    pa, pb = (gamma_w * max(0.0, el.water_level(surface, q[0]) - q[1]) for q in (a, b))
    return el.edge_forces(side, (-pa, 0.0), (-pb, 0.0), True)


def measure(name: str, m) -> None:
    e = translate.to_engine(m)
    for k, s in enumerate(e.stages):
        ponded = [q for q in s.edge_loads if q.normal and (q.water or q.start[0] or q.end[0])]
        now, old, cut = [0.0, 0.0], [0.0, 0.0], 0
        for q in ponded:
            ia, ib, im = tp.sides(e.elements[q.element])[q.side]
            side = [e.nodes[n] for n in (ia, im, ib) if n is not None]
            cut += q.water is not None
            f = el.edge_forces(side, q.start, q.end, True, False, q.water)
            g = before(side, *q.water) if q.water else f
            for i in (0, 1):
                now[i] += sum(v[i] for v in f)
                old[i] += sum(v[i] for v in g)
        print(f"{name}, stage {k}: {len(ponded)} sides, {cut} cut or bent; resultant now "
              f"({now[0]:.6f}, {now[1]:.6f}), before ({old[0]:.6f}, {old[1]:.6f})")


if __name__ == "__main__":
    which = sys.argv[1:] or ["022a", "022b", "023", "047"]
    if "022a" in which:
        measure("022 a", cm.ssr_model("022-talud-sumergido-ssr", "a"))
    if "022b" in which:
        measure("022 b", cm.ssr_model("022-talud-sumergido-ssr", "b"))
    if "023" in which:
        measure("023", cm.ssr_model("023-arai-tagyo-ej3-ssr"))
    if "047" in which:
        # its reservoir is a normal load of the model, not a ponded water table
        from ogr_fem2d.model import model as md
        m = c18.dam_047("steady", 4.0, side="up")
        print("047: water surfaces", m.water_surfaces, "loads", [x.name for x in m.loads],
              "ponded", any(x.pore_pressure == md.WATER_TABLE for x in m.materials))
