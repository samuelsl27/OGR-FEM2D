# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The study of the defaults of the regularized path (spec 011, G3; D19), by
the protocol written before measuring in docs/changelog/CHANGELOG_v0.0.37.md
("G1"). Not a test: each run is one line of JSON, appended to
``estudio_regularizado.jsonl`` beside this file, and the changelog says
what they give.

    .venv/Scripts/python spec/completed/011-rendimiento-bucle-global/comprobaciones/estudio_regularizado.py <case> <kappa> <eps_r> <N_r> [steps]

<case>: C1 (the ring of 21 m, 16 x 48), C2 (case 002, 16 x 64), C3 (case
002, 8 x 32, the path forced; 20 and 40 steps, the measure of T7 of spec
007), C5 (the model of case 017, variant a, psi = 0, one trial at 1.05 times
the smallest factor that does not converge with associated flow), and
point (the deviation of E4 at a point for this kappa, no case). All with
psi = 0, the Rust engine and the engine's defaults; the path given as
solver.Regularized(kappa, eps_r, N_r) until G3 closed; since then
solver.Regularized(kappa, N_r): the relaxation tolerance eps_r changed
nothing and was taken out (G3), and the argument is kept, unused, so that
the lines of the .jsonl can be run again.

For C1 and C2 it counts too how many points change their region of the
return while the stage relaxes (D19, as corrected on 2026-12-07): a recorder
around the variant keeps the start and the displacement of the last
iteration of every increment, and the reference law gives the region of
every point from them.
"""
from __future__ import annotations

import dataclasses
import json
import math
import random
import sys
import time
from pathlib import Path

import numpy as np

_ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(_ROOT), str(_ROOT / "tests")]

import _hole  # noqa: E402
from ogr_fem2d.engine import interface  # noqa: E402
from ogr_fem2d.engine import model as em  # noqa: E402
from ogr_fem2d.engine.compiled import RUST  # noqa: E402
from ogr_fem2d.engine.reference import mohr_coulomb as mc  # noqa: E402
from ogr_fem2d.engine.reference import solver  # noqa: E402

closed = _hole.closed
OUT = Path(__file__).with_name("estudio_regularizado.jsonl")
PROBLEMS = {"C1": (21.0, 48, 16, 1.2 ** 0.25), "C2": (100.0, 64, 16, 1.69 ** (1 / 8)),
            "C3": (100.0, 32, 8, 1.69 ** 0.25)}
DEFAULT = em.Stage(active=())
F_017 = 1.219548071790836 * 1.00735       # the smallest that does not converge, associated
G = closed.E / (2.0 * (1.0 + closed.NU))


class Recorder:
    """The variant, keeping every call of ``update`` (start, du) when its
    table has the viscous term: the last call before the start changes is
    the converged iteration of an increment."""

    def __init__(self, variant):
        self.variant, self.calls, self.name = variant, [], variant.name
        if hasattr(variant, "linear_solver"):
            self.linear_solver = variant.linear_solver

    def prepare(self, g):
        inner, viscous = self.variant.prepare(g), interface.viscous_rows(g.materials)
        calls = self.calls

        class _P:
            def __getattr__(self, name):
                return getattr(inner, name)

            def update(self, start, du, states=None):
                if viscous:
                    calls.append((start, np.array(du)))
                return inner.update(start, du) if states is None else inner.update(start, du, states)
        return _P()


def _wall(mesh, model, u, exact):
    wall = [n for n, (x, y) in enumerate(mesh.nodes) if abs(math.hypot(x, y) - _hole.A) < 1e-9]
    w = np.array([-(u[2 * n] * x + u[2 * n + 1] * y) / math.hypot(x, y)
                  for n in wall for x, y in [mesh.nodes[n]]])
    return w, 100 * (w.mean() / exact - 1), 100 * float(np.abs(w / exact - 1).max())


def _regions(model, calls, relaxations, law):
    """How many points change region during the relaxation: the region of
    every point at the converged iteration of each relaxation increment."""
    points = solver.integration_points(model)
    groups, last = [], None
    for start, du in calls:
        if last is None or start is not last:
            groups.append([start, du])
            last = start
        else:
            groups[-1][1] = du
    regions = []
    for start, du in groups[-relaxations:] if relaxations else []:
        regions.append([mc.update(law, tuple(start[i]), p.strain(du)).region
                        for i, p in enumerate(points)])
    if not regions:
        return 0, 0
    changed = sum(1 for i in range(len(points)) if len({r[i] for r in regions} - {"elastic"}) > 1)
    return changed, len(points)


def hole(name, path, steps=DEFAULT.steps):
    law = mc.MohrCoulomb(closed.E, closed.NU, closed.COH, closed.PHI, 0.0)
    mesh, model = _hole.model(*PROBLEMS[name], law)
    exact = (closed.salencon_edge_finite(21.0, 0.0) if name == "C1"
             else closed.salencon_edge_infinite(0.0))["u_a"]
    rec = Recorder(RUST)
    t0 = time.perf_counter()
    try:
        r = solver.solve_stage(model, [_hole.FIELD] * (3 * len(mesh.elements)),
                               [0.0] * (2 * len(mesh.nodes)), steps, DEFAULT.tolerance,
                               DEFAULT.max_iterations, DEFAULT.max_cuts, rec,
                               line_search=DEFAULT.line_search, regularized=path)
    except solver.STAGE_FAILURES as err:
        return {"converged": False, "reached": err.reached,
                "why": getattr(err, "regularized", str(err))[:300],
                "seconds": time.perf_counter() - t0}
    seconds = time.perf_counter() - t0
    w, mean, worst = _wall(mesh, model, np.array(r.displacement), exact)
    run = r.regularized
    out = {"converged": True, "seconds": seconds, "mean_error_pct": mean, "worst_error_pct": worst,
           "iterations": sum(inc.iterations for inc in r.increments), "wall": w.tolist()}
    if run is not None:
        law_v = dataclasses.replace(law, viscosity=run.viscosities[0])
        changed, n = _regions(model, rec.calls, run.relaxations, law_v)
        out.update(path=True, load_iterations=run.load_iterations, relaxations=run.relaxations,
                   overstress=run.overstress, closing=run.closing_residual,
                   normal_reached=run.normal_reached, changed_region=changed, points=n)
    else:
        out["path"] = False
    return out


def c5(path):
    from ogr_fem2d.engine import strength_reduction as sr
    from ogr_fem2d.model import ogr_file, translate
    m = ogr_file.read(_ROOT / "validacion/casos/017-prandtl-presion-c-phi-ssr/modelo_a.ogrfem2d")
    engine, ins = translate.to_engine(m), translate.ssr_input(m)
    # the engine's materials wrap their law (engine.model.Material)
    materials = tuple(dataclasses.replace(x, law=dataclasses.replace(x.law, psi=0.0))
                      if isinstance(x.law, mc.MohrCoulomb) else x for x in engine.materials)
    assert all(x.law.psi == 0.0 for x in materials if isinstance(x.law, mc.MohrCoulomb))
    stages = tuple(dataclasses.replace(s, regularized=path) for s in engine.stages)
    engine = dataclasses.replace(engine, materials=materials, stages=stages)
    factor = 1.05 * F_017
    settings = sr.Settings(mode=sr.SWEEP, initial=factor, step=0.1, final=factor + 0.1, max_trials=1)
    t0 = time.perf_counter()
    red = sr.run(engine, ins.stage, settings, ins.reduce, ins.elastic, RUST)
    row = red.result.trials[0]
    payload = row.payload
    return {"factor": factor, "converged": bool(row.converged), "seconds": time.perf_counter() - t0,
            "failure": getattr(getattr(payload, "row", payload), "failure", None)}


def c4p(path):
    """C4' (proposed on 2026-12-07, pending the owner's OK: C4 cannot be,
    Tresca has eta_bar = 0): the flexible strip of variant (b) of case 008
    on its mesh (h0 = 0.25 m, g = 1.5^(1/4)), the material of case 009 with
    psi = 0, one stage at 1.10 N_c c (N_c of case 009, Davis and Selvadurai
    2002, Eq. 5.33): above the associated collapse load, which bounds the
    non-associated one (Radenkovic; Yu 2006, §4.5.5)."""
    import _footing as ft
    law = mc.MohrCoulomb(10000.0, 0.48, 0.49, math.radians(20.0), 0.0)
    mesh = ft.mesh_for(30.0, 30.0, 0.25, 1.5 ** 0.25)
    q = 1.10 * 14.834711777931204 * 0.49
    settings = dict(tolerance=DEFAULT.tolerance, max_iterations=DEFAULT.max_iterations,
                    steps=DEFAULT.steps, max_cuts=DEFAULT.max_cuts,
                    line_search=DEFAULT.line_search, regularized=path)
    t0 = time.perf_counter()
    out, err = ft.stages(ft.flexible(mesh, [q], settings, material=law), RUST)
    return {"q": q, "converged": err is None, "seconds": time.perf_counter() - t0,
            "reached": None if err is None else err.reached,
            "failure": None if err is None else str(err)[:200],
            "path": None if err is None else str(getattr(err, "regularized", "not tried"))[:300]}


def point(kappa):
    """The deviation of E4 at a point for this kappa: the cloud of E4, the
    gap between the end of the relaxation and the inviscid return, over the
    inviscid correction."""
    from ogr_fem2d.engine.reference.elastic import stress_increment
    rng = random.Random(61)
    eta = kappa * closed.E * math.sin(closed.PHI) ** 2 / (4.0 * (1.0 - closed.NU ** 2))
    gaps = []
    for tension in (None, 1.0):
        law = mc.MohrCoulomb(closed.E, closed.NU, closed.COH, closed.PHI, 0.0, tension=tension,
                             viscosity=eta)
        inviscid = dataclasses.replace(law, viscosity=0.0)
        for _ in range(500):
            start = tuple(rng.uniform(-30.0 if tension else -45.0, 3.0) for _ in range(3)) + (
                rng.uniform(-8, 8),)
            inc = tuple(rng.uniform(-3e-3, 3e-3) for _ in range(3))
            try:
                target = mc.update(inviscid, start, inc)
                u = mc.update(law, start, inc)
                for _ in range(600):
                    u = mc.update(law, u.stress, (0.0, 0.0, 0.0))
            except mc.ReturnMappingError:
                continue
            if target.region == "elastic":
                continue
            trial = [s + d for s, d in zip(start, stress_increment(closed.E, closed.NU, inc))]
            correction = max(abs(a - b) for a, b in zip(trial, target.stress))
            gaps.append(max(abs(a - b) for a, b in zip(u.stress, target.stress)) / correction)
    g = np.array(gaps)
    return {"eta_over_G": eta / G, "n": len(g), "median": float(np.median(g)),
            "p90": float(np.percentile(g, 90)), "max": float(g.max())}


def main(argv):
    case = argv[0]
    kappa = float(argv[1])
    if case == "point":
        out = point(kappa)
    else:
        eps, n_r = float(argv[2]), int(argv[3])
        if case == "C3":
            forced = solver.Regularized(kappa, n_r, force=True)
            runs = {s: hole("C3", forced, s) for s in (20, 40)}
            out = {k: {x: v for x, v in r.items() if x != "wall"} for k, r in runs.items()}
            if all(r["converged"] for r in runs.values()):
                w20, w40 = np.array(runs[20]["wall"]), np.array(runs[40]["wall"])
                out["measure_20_vs_40_pct"] = 100 * float(np.abs(w20 / w40 - 1).max())
        elif case == "C5":
            out = c5(solver.Regularized(kappa, n_r))
        elif case == "C4p":
            out = c4p(solver.Regularized(kappa, n_r))
        else:
            out = hole(case, solver.Regularized(kappa, n_r))
            out.pop("wall", None)
    record = {"case": case, "kappa": kappa, "args": argv[1:], **out}
    with OUT.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(record) + "\n")
    print(json.dumps(record))


if __name__ == "__main__":
    main(sys.argv[1:])
