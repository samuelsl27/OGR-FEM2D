# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Variant (b) of case 008, the flexible strip under a uniform pressure, with
the engine's default settings (spec 007, T8; RF-2, D2). Not a test: what it
prints goes to the changelog.

    .venv/Scripts/python spec/completed/007-convergencia-y-colapso/comprobaciones/estudio_flexible.py <k> [<cuts> ...]

<k>: the mesh of the nested family of case 008 (W = D = 30 m, h0 = 0.5 / 2^(k-1)
m, g = 1.5^(1/2^k)); k = 2 is the mesh of the case. For it:

* the stages of the protocol, q / ((2 + pi) c) = 0.4, 0.8, 0.9, 0.95 and
  1.05, in totals, with the defaults of ``engine.model.Stage``: which
  converge, and the load factor the failed one reached (D2), as q;
* the same last stage with more cuts (``<cuts>``, 16 if not given): how
  the factor reached moves with the smallest increment allowed;
* the load-settlement curve near collapse: stages of q / ((2 + pi) c) =
  0.95, 0.97, 0.99, 1.00, 1.002, 1.003, 1.0035, ... up to the first one that
  does not converge, with the settlement at the axis and at the edge of the
  strip and the increase of settlement per increase of load against the
  elastic one: a plateau is a settlement that grows without bound;
* the rigid strip (variant a) on the same mesh, to 4 delta_e, for its
  pressure at that settlement.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(_ROOT), str(_ROOT / "tests")]

import _footing as ft  # noqa: E402
from ogr_fem2d.engine import model as m  # noqa: E402
from ogr_fem2d.engine.compiled import RUST  # noqa: E402
from ogr_fem2d.engine.reference import solver  # noqa: E402
from ogr_fem2d.engine.reference.elastic import Elastic  # noqa: E402

PROTOCOL = (0.4, 0.8, 0.9, 0.95, 1.05)
CURVE = (0.95, 0.97, 0.99, 1.0, 1.002, 1.003, 1.0035, 1.004, 1.0045, 1.005, 1.006, 1.008,
         1.01, 1.0125, 1.015, 1.02, 1.03, 1.05)
DEFAULT = m.Stage(active=())


def _settings(**over):
    s = dict(tolerance=DEFAULT.tolerance, max_iterations=DEFAULT.max_iterations,
             steps=DEFAULT.steps, max_cuts=DEFAULT.max_cuts, line_search=DEFAULT.line_search)
    s.update(over)
    return s


def _edge(mesh):
    return next(n for n in mesh.boundary["top"] if abs(mesh.nodes[n][0] - ft.B) < 1e-9)


def stages(mesh, levels, **over):
    out, err = ft.stages(ft.flexible(mesh, [q * ft.P_LIM for q in levels], _settings(**over)), RUST)
    return out, err


def main(k: int, cuts: list[int]):
    t0 = time.perf_counter()
    h0 = 0.5 / 2 ** (k - 1)
    mesh = ft.mesh_for(30.0, 30.0, h0, 1.5 ** (1.0 / 2 ** k))
    edge = _edge(mesh)
    print(f"variant (b), W = D = 30 m, h0 = {h0:g} m, g = 1.5^(1/{2 ** k}): {len(mesh.elements)} T6; "
          f"defaults: {DEFAULT.steps} steps, tolerance {DEFAULT.tolerance:g}, "
          f"{DEFAULT.max_iterations} iterations, {DEFAULT.max_cuts} cuts, line search", flush=True)

    out, err = stages(mesh, PROTOCOL)
    for q, o in zip(PROTOCOL, out):
        print(f"  q = {q:g}: converges; settlement at the axis {ft.settlement(mesh, o):.5f} m, "
              f"iterations {sum(i.iterations for i in o.increments)}, cuts {o.cuts}", flush=True)
    if err is None:
        print("  ANOMALY: the stage of 1.05 converged")
        return
    q_from = PROTOCOL[len(out) - 1] if out else 0.0
    q_to = PROTOCOL[len(out)]
    print(f"  q = {q_to:g}: does not converge ({type(err).__name__}); reached {err.reached:.6f} of the "
          f"stage: q = {q_from + err.reached * (q_to - q_from):.5f} (2 + pi) c; smallest increment "
          f"{err.smallest:.2e} of the stage ({time.perf_counter() - t0:.0f} s)", flush=True)
    for n in cuts:
        _, e = stages(mesh, PROTOCOL, max_cuts=n)
        print(f"  with {n} cuts: reached {e.reached:.6f}: q = {q_from + e.reached * (q_to - q_from):.5f}; "
              f"smallest {e.smallest:.2e} ({time.perf_counter() - t0:.0f} s)", flush=True)

    # the curve, and its slope against the elastic one
    elastic, _ = ft.stages(ft.flexible(mesh, [ft.P_LIM], _settings(steps=1), Elastic(ft.E, ft.NU)), RUST)
    s_el = ft.settlement(mesh, elastic[0])          # per (2 + pi) c, linear
    out, err = stages(mesh, CURVE)
    print(f"  the curve (elastic settlement at the axis under (2 + pi) c: {s_el:.5f} m):", flush=True)
    before = (0.0, 0.0)
    for q, o in zip(CURVE, out):
        s = ft.settlement(mesh, o)
        slope = (s - before[1]) / (q - before[0]) / s_el
        print(f"    q = {q:<7g} settlement at the axis {s:.5f} m ({s / s_el:7.2f} elastic), at the edge "
              f"{-o.displacement[2 * edge + 1]:.5f} m; d settlement / d q = {slope:8.1f} times the "
              f"elastic; plastic points {sum(o.plastic)}", flush=True)
        before = (q, s)
    if err is not None:
        q_from = CURVE[len(out) - 1]
        q_to = CURVE[len(out)]
        print(f"    q = {q_to:g}: does not converge ({type(err).__name__}), reached "
              f"q = {q_from + err.reached * (q_to - q_from):.5f}", flush=True)

    de = ft.elastic_settlement(mesh, RUST)
    rigid, e = ft.stages(ft.rigid(mesh, [f * de for f in (1.0, 2.0, 3.0, 4.0)], _settings()), RUST)
    if e is None:
        print(f"  the rigid strip on this mesh, defaults: P(4 delta_e) = "
              f"{ft.pressure(mesh, rigid[-1]) / ft.P_LIM:.5f} (2 + pi) c", flush=True)
    else:
        print(f"  the rigid strip on this mesh: {type(e).__name__} after {len(rigid)} stages", flush=True)
    print(f"  total {time.perf_counter() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]), [int(x) for x in sys.argv[2:]] or [16])
