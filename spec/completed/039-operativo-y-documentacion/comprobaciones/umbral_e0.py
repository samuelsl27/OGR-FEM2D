# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
Spec 039, T1: from which E at the ground surface the mesh of a soil whose E
grows with depth no longer resolves it (the threshold of the warning of D14).

The layer of case 052 (Gibson; VER-STR-25), whose surface settlement has an
answer apart from this program, the series of
``spec/completed/020-complementos-ssr/comprobaciones/gibson.py``, for any E0
and nu. For every E0, element and size:

* ``q``: the smallest, over the elements, of (least E) / (largest E) at the
  integration points of ONE element;
* ``c``: the same ratio with the E of the law at the CORNERS of the element,
  which does not depend on where its rule has the points;
* ``r``: the first idea of the spec, the smallest of (least E) / (alpha h);
* the error of the settlement at the five points of the case (x = 0 to 0.8 m)
  against the series;
* the zigzag of the surface: how far a node is from the middle of its two
  neighbours, over the settlement of the axis.

    .venv/Scripts/python umbral_e0.py {graded,mapped} {3,4,6,8} h nu

One line per E0; ``umbral_e0.txt`` holds every run.

Author: Samuel Sáez López
"""
from __future__ import annotations

import importlib.util
import math
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve()
while not (ROOT / "pyproject.toml").exists():
    ROOT = ROOT.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

import numpy as np  # noqa: E402

import _cases_020 as c20  # noqa: E402
from ogr_fem2d.engine import analysis  # noqa: E402
from ogr_fem2d.engine.compiled import RUST  # noqa: E402
from ogr_fem2d.mesh import geometry as g  # noqa: E402
from ogr_fem2d.model import translate  # noqa: E402

E0S = (1e-4, 0.01, 0.1, 0.3, 1.0, 3.0, 10.0, 29.9, 100.0)
XS = (0.0, 0.2, 0.4, 0.6, 0.8)
ALPHA = 299.0


def _gibson():
    path = ROOT / "spec/completed/020-complementos-ssr/comprobaciones/gibson.py"
    spec = importlib.util.spec_from_file_location("gibson_020", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def model(kind: str, npe: int, h: float, nu: float):
    m = c20.gibson_052(h, 5 * h)
    m = replace(m, materials=(replace(m.materials[0], nu=nu),))
    if kind == "graded" and npe == 6:
        return m
    settings = (replace(m.mesh_settings, nodes_per_element=npe) if kind == "graded" else
                g.MeshSettings(kind=g.MAPPED, nodes_per_element=npe, size=h))
    return translate.mesh(replace(m, mesh=None, mesh_settings=settings))


def _size(engine, q) -> float:
    corners = q[:3] if len(q) in (3, 6) else q[:4]
    x, y = np.array([engine.nodes[i] for i in corners]).T
    return math.sqrt(abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2)


def main(kind: str, npe: int, h: float, nu: float) -> None:
    gibson = _gibson()
    base = model(kind, npe, h, nu)
    for e0 in E0S:
        series = np.array(gibson.layer_settlement(e0, XS, 400, 300, zmin=1e-9, nu=nu))
        m = replace(base, materials=(replace(base.materials[0], E=e0),))
        engine = translate.to_engine(m)
        young = np.array(engine.materials[0].point_values[0][1], dtype=float)
        of = np.array(engine.point_elements())
        low, high = np.full(len(engine.elements), np.inf), np.zeros(len(engine.elements))
        np.minimum.at(low, of, young)
        np.maximum.at(high, of, young)
        corner = np.array([[e0 - ALPHA * engine.nodes[i][1] for i in q[:3 if npe in (3, 6) else 4]]
                           for q in engine.elements])
        size = np.array([_size(engine, q) for q in engine.elements])
        outcome = next(analysis.stages(engine, RUST, None, None))
        w = np.array(c20.settlement_052(m, outcome, XS))
        surface = sorted((p[0], k) for k, p in enumerate(m.mesh.nodes)
                         if p[1] == 0.0 and p[0] <= 0.8 + 1e-9)
        s = np.array([-outcome.displacement[2 * k + 1] for _x, k in surface])
        zigzag = np.max(np.abs(s[1:-1] - 0.5 * (s[:-2] + s[2:]))) / series[0]
        print(f"{kind} n{npe} h={h:g} nu={nu:g} E0={e0:<7g} Emin={young.min():<9.4g} "
              f"q={np.min(low / high):.2e} c={np.min(corner.min(1) / corner.max(1)):.2e} r={np.min(low / (ALPHA * size)):.2e} "
              f"error={np.max(np.abs(w / series - 1)):8.3%} zigzag={zigzag:8.3%}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]))
