# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The diagnosis of spec 007, T7 (rule 6): why u_r(a) of case 002 with psi = 0
depends on the number of load steps at the level of 1 %, why Crisfield's
automatic increment size (1991, Eq. 9.40) does not finish in case 008, and
what stops the three runs of RF-8. It changes no code of the program; it
watches the engine from outside, as diagnostico_robustez.py (T2).

    .venv/Scripts/python spec/completed/007-convergencia-y-colapso/comprobaciones/diagnostico_escalones.py <part>

<part>:

* ``steps``: case 002 on its 8 x 32 mesh, the excavation in n equal steps
  for several dilatancies: the error of u_r(a) at every node of the hole
  against the exact solution, its mean, the protocol's measure (the largest
  nodal difference over the hole) against 40 steps and against 320, the
  points that are plastic in one increment and elastic in the next, and the
  Python reference against Rust;
* ``last``: 19 equal steps to 0.95 and the last 5 % of the load in 1, 2, ...
  32 equal parts: the integration error of an associated material falls by
  halves; with psi = 0 it does not;
* ``unique``: ONE increment (the last of the n-step run), same converged
  start, same load, solved by full Newton from different starting iterates
  (zero, the end fields of the runs with other step counts, the solution
  with noise). The incremental constitutive function is path-independent
  within the increment (de Souza Neto et al. 2008, Eq. 4.60), so R(du) = 0
  is one algebraic system: two converged du would be two solutions of it;
* ``sensitive``: n equal steps against the same n steps with every load
  factor moved by a fraction of a step;
* ``tangent``: the tangent stiffness at the converged end of each increment
  (8 x 32): its smallest singular value, its eigenvalue of smallest real
  part and the smallest eigenvalue of its symmetric part, over the smallest
  of the elastic stiffness; and, on 16 x 64 with psi = 0, the iterations of
  the increment that fails at the barrier of T2 and the tangent of the
  converged states on the way to it;
* ``barrier``: case 002 on 16 x 64, by tolerance and by dilatancy: where it
  stops;
* ``automatic``: variant (a) of case 008 on the coarse mesh of its study
  with 20 equal steps and with Eq. (9.40), without and with a smallest
  increment: the increments and iterations of each stage;
* ``footing <W> <D> <h0> <k> <tolerance> <steps> <cuts> <max_iterations>``:
  variant (a) with any settings, every increment logged (the runs of RF-8);
* ``all``: the first seven.

The tolerance is 1e-10 unless said, the line search is that of the studies
(esperado.json of case 008) and the variant is Rust.
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import scipy.linalg as la
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import LinearOperator, eigsh, splu

_ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(_ROOT), str(_ROOT / "tests")]

import _footing as ft  # noqa: E402
import _hole  # noqa: E402
from ogr_fem2d.engine import analysis, interface  # noqa: E402
from ogr_fem2d.engine.compiled import RUST  # noqa: E402
from ogr_fem2d.engine.reference import mohr_coulomb as mc  # noqa: E402
from ogr_fem2d.engine.reference import solver  # noqa: E402

closed = _hole.closed
LS = ft.STUDY["line_search"]
E002 = json.loads((_ROOT / "validacion" / "casos" / "002-salencon-hueco-mohr-coulomb"
                   / "esperado.json").read_text(encoding="utf-8"))
E008 = json.loads((_ROOT / "validacion" / "casos" / "008-prandtl-zapata-tresca"
                   / "esperado.json").read_text(encoding="utf-8"))
B = E002["modelo"]["geometria"]["b"]
COARSE = (8, 32, 1.69 ** 0.25)            # n_theta, n_radial, growth: the mesh of psi = 0
FINE = (16, 64, 1.69 ** 0.125)            # the next of its family: the barrier of T2
F = E008["variantes"][0]["asientos"]["f"]
FAILURES = (*solver.INCREMENT_FAILURES, RuntimeError)


def exact(psi: float) -> float:
    """u_r(a) of the model, inward (spec 001, D8), psi in degrees."""
    return closed.salencon_edge_infinite(math.radians(psi))["u_a"]


def pct(u, ref: float) -> str:
    return " ".join("%+.2f" % (100.0 * (x / ref - 1.0)) for x in u)


def gap(u, ref) -> float:
    """The measure of the protocol (estudio_defectos.gap), in per cent."""
    return 100.0 * float(np.abs(u - ref).max() / np.abs(ref).max())


class Hole:
    """The excavation of case 002 on one mesh, seen through the variant's
    one call per iteration."""

    def __init__(self, psi: float, mesh=COARSE, variant=RUST):
        n_theta, n_radial, growth = mesh
        material = mc.MohrCoulomb(closed.E, closed.NU, closed.COH, closed.PHI,
                                  math.radians(psi))
        self.psi, self.variant = psi, variant
        self.mesh, self.model = _hole.model(B, n_radial, n_theta, growth, material)
        self.points = solver.integration_points(self.model)
        g = solver.geometry(self.model, self.points)
        self.prepared = variant.prepare(g)
        self.rows, self.cols = interface.stiffness_pattern(g)
        self.n = 2 * len(self.mesh.nodes)
        self.free = np.array([i for i in range(self.n) if i not in self.model.restrained])
        self.field = [_hole.FIELD] * len(self.points)
        self.start0 = np.array(self.field, dtype=np.float64)
        self.f_start = np.asarray(self.prepared.internal_forces(self.start0))
        self.load = -self.f_start                       # the hole is left free
        self.scale = float(np.linalg.norm(self.load[self.free]))
        self.hole = np.array(self.mesh.hole)
        xy = np.array(self.mesh.nodes)[self.hole]
        self.cos, self.sin = (xy / np.hypot(xy[:, 0], xy[:, 1])[:, None]).T
        self.radius = np.hypot(*np.array([p.xy for p in self.points]).T)

    def u_r(self, u) -> np.ndarray:
        """u_r at the nodes of the hole, inward, from theta = 0 to 90."""
        u = np.asarray(u)
        return -(u[2 * self.hole] * self.cos + u[2 * self.hole + 1] * self.sin)

    def tangent(self, stiffness):
        k = coo_matrix((np.asarray(stiffness).ravel(), (self.rows, self.cols)),
                       shape=(self.n, self.n)).tocsr()
        return k[self.free][:, self.free]

    def elastic_tangent(self):
        return self.tangent(self.prepared.update(self.start0, np.zeros(self.n)).stiffness)

    # ------------------------------------------------------- the real solver
    def solve(self, steps=1, factors=None, tolerance=1e-10, cuts=8, line_search=LS,
              total=1.0, start=None, keep_stiffness=False) -> dict:
        """solve_stage to the fraction ``total`` of the unloading, from the
        field stress or from the stresses ``start`` of a converged state at
        the fraction it says; with the state at the end of every converged
        increment (read from the last update before each ``progress``)."""
        state = {}
        inner, me = self.prepared, self

        class Watched:
            def internal_forces(self, s):
                return inner.internal_forces(s)

            def integrate(self, a, b):
                return inner.integrate(a, b)

            def update(self, s, du):
                result = inner.update(s, du)
                state["last"] = (np.array(du), np.asarray(result.plastic, dtype=bool).copy(),
                                 np.array(result.stiffness) if keep_stiffness else None)
                return result

        class Variant:
            name = me.variant.name

            def prepare(self, _g):
                return Watched()

        seen = {}

        def progress(it):
            if it.iteration > 0:
                seen[it.increment] = state["last"]

        t = time.perf_counter()
        try:
            r = solver.solve_stage(self.model, self.field if start is None else start,
                                   list((1.0 - total) * self.f_start), steps, tolerance, 25, cuts,
                                   Variant(), progress=progress, factors=factors,
                                   line_search=line_search)
        except solver.INCREMENT_FAILURES as err:
            return {"failed": f"{type(err).__name__} at {err.reached:.6g}"}
        path, u, before, unloaded = [], np.zeros(self.n), None, 0
        for number, inc in enumerate(r.increments, start=1):
            if inc.status == solver.CUT:
                continue
            du, plastic, stiffness = seen[number]
            u = u + du
            if before is not None:
                unloaded += int((before & ~plastic).sum())
            before = plastic
            path.append({"factor": inc.end, "u_r": self.u_r(u), "plastic": plastic,
                         "iterations": inc.iterations, "stiffness": stiffness})
        return {"u": np.array(r.displacement), "u_r": self.u_r(r.displacement), "path": path,
                "stresses": np.array(r.stresses), "plastic": np.array(r.plastic),
                "cuts": r.cuts, "iterations": sum(i.iterations for i in r.increments),
                "searches": sum(i.searches for i in r.increments), "unloaded": unloaded,
                "seconds": time.perf_counter() - t}

    # ------------------------------------------------------------ own Newton
    def newton(self, start, factor, du0=None, tolerance=1e-10, max_iterations=60, trace=None):
        """Full Newton on one increment from ``start`` to the load factor
        ``factor``, from the iterate ``du0`` (zero if not given), with no
        line search. Returns (du, the last update, iterations)."""
        target = self.f_start + factor * self.load
        du = np.zeros(self.n) if du0 is None else du0.copy()
        result = self.prepared.update(start, du)
        for iteration in range(max_iterations + 1):
            r = target - np.asarray(result.internal_forces)
            relative = float(np.linalg.norm(r[self.free])) / self.scale
            lu = splu(self.tangent(result.stiffness).tocsc())
            if trace is not None:
                trace(iteration, relative, result, lu, du)
            if relative <= tolerance:
                return du, result, iteration
            if iteration == max_iterations:
                raise solver.NotConvergedError(0, [(0, iteration, relative)])
            step = np.zeros(self.n)
            step[self.free] = lu.solve(r[self.free])
            du = du + step
            result = self.prepared.update(start, du)
        raise AssertionError("unreachable")


def smallest_singular(lu, n: int) -> float:
    """The smallest singular value of the matrix factorised in ``lu``."""
    inverse = LinearOperator((n, n), matvec=lambda x: lu.solve(lu.solve(x, trans="T")),
                             dtype=float)
    return 1.0 / math.sqrt(eigsh(inverse, k=1, which="LM", return_eigenvectors=False,
                                 tol=1e-6)[0])


# ---------------------------------------------------------------- the parts
def part_steps():
    print("== steps: case 002, 8 x 32; errors of u_r(a) against the exact solution, %")
    for psi, counts in ((0.0, (5, 10, 15, 20, 25, 30, 40, 50, 60, 80, 100, 160, 320, 640, 1280, 2560)),
                        (2.0, (5, 10, 20, 40, 80, 160, 320)),
                        (5.0, (5, 10, 20, 40, 80, 160, 320)),
                        (30.0, (5, 10, 20, 40, 80, 160, 320))):
        h, runs = Hole(psi), {}
        for n in counts:
            runs[n] = h.solve(steps=n)
        print(f"psi = {psi:g}: steps | mean | worst node | spread | measure vs 40 steps, vs 320 "
              "| plastic at the end | plastic -> elastic | iterations, cuts, searches")
        for n, o in runs.items():
            if "failed" in o:
                print(f"  {n:5d} | {o['failed']}")
                continue
            e = 100.0 * (o["u_r"] / exact(psi) - 1.0)
            k = int(np.abs(e).argmax())
            print(f"  {n:5d} | {e.mean():+.3f} | {e[k]:+.3f} (node {k}) | {e.max() - e.min():.3f} | "
                  f"{gap(o['u_r'], runs[40]['u_r']):.3f}, {gap(o['u_r'], runs[320]['u_r']):.3f} | "
                  f"{int(o['plastic'].sum())} | {o['unloaded']} | {o['iterations']}, {o['cuts']}, "
                  f"{o['searches']}")
        print("  by node, theta = 0 ... 90:")
        for n in (5, 20, 40, 320):
            print(f"  {n:5d}: {pct(runs[n]['u_r'], exact(psi))}")
        if psi == 0.0:
            a, b = runs[20], runs[320]
            diff = np.flatnonzero(a["plastic"] != b["plastic"])
            print("  20 steps against 320, points plastic in one and elastic in the other, r = "
                  + ", ".join("%.3f" % h.radius[k] for k in diff)
                  + f" (R0 = {E002['variantes'][0]['comparaciones'][1]['valor']:.3f})")
            ref = Hole(psi, variant=solver.REFERENCE)
            for n in (5, 10, 20):
                o = ref.solve(steps=n)
                print(f"  the Python reference against Rust, {n} steps: largest difference of u "
                      f"{np.abs(o['u'] - runs[n]['u']).max():.1e} m, of the stresses "
                      f"{np.abs(o['stresses'] - runs[n]['stresses']).max():.1e} MPa")


def part_last():
    print("== last: 19 equal steps to 0.95, then the last 5 % of the load in equal parts (no cuts)")
    for psi in (0.0, 1.0, 2.0, 5.0, 30.0):
        h, first = Hole(psi), None
        print(f"psi = {psi:g}: parts | mean error, % | measure against 1 part, % | plastic -> elastic")
        for parts in (1, 2, 4, 8, 16, 32):
            factors = ([i / 20 for i in range(1, 20)]
                       + [0.95 + 0.05 * j / parts for j in range(1, parts + 1)])
            o = h.solve(factors=factors, cuts=0)
            if "failed" in o:
                print(f"  {parts:5d} | {o['failed']}")
                continue
            first = o["u_r"] if first is None else first
            print(f"  {parts:5d} | {100 * (o['u_r'].mean() / exact(psi) - 1):+.3f} | "
                  f"{gap(o['u_r'], first):.3f} | {o['unloaded']}")


def part_unique():
    print("== unique: the last increment of the n-step run of case 002 (psi = 0, 8 x 32), "
          "from different starting iterates")
    h = Hole(0.0)
    ends = {n: h.solve(steps=n)["u"] for n in (5, 10, 20, 40, 80, 160, 320)}
    rng = np.random.default_rng(20261129)
    for n in (10, 20, 40):
        lam = (n - 1) / n
        a = h.solve(steps=n - 1, total=lam)                  # the same increments as the n-step run
        start = a["stresses"]
        b = h.solve(steps=1, start=[tuple(s) for s in start], tolerance=1e-10 * n)
        solutions, size = [b["u"]], float(np.abs(b["u"]).max())
        tried = failed = 0
        starts = [np.zeros(h.n)] + [u - a["u"] for u in ends.values()]
        for _ in range(40):                                  # the solution with 1 % of noise
            noise = rng.uniform(-1.0, 1.0, h.n) * 0.01 * size
            noise[list(h.model.restrained)] = 0.0
            starts.append(b["u"] + noise)
        for du0 in starts:
            tried += 1
            try:
                du, _result, _its = h.newton(start, 1.0, du0)
            except FAILURES:
                failed += 1
                continue
            if not any(np.abs(du - s).max() <= 1e-8 * size for s in solutions):
                solutions.append(du)
        print(f"  n = {n}: from the state at {lam:.4f}, {tried} starting iterates, {failed} without "
              f"convergence, the others to {len(solutions)} distinct solution(s)")


def part_sensitive():
    print("== sensitive: 20 equal steps against 20 steps with every load factor moved at random "
          "by up to a fraction of a step; the measure, %, in five trials")
    rng = np.random.default_rng(7)
    for psi in (0.0, 2.0, 5.0, 30.0):
        h = Hole(psi)
        base = [i / 20 for i in range(1, 21)]
        ref = h.solve(factors=base)
        line = f"psi = {psi:g} (cuts {ref['cuts']}):"
        for fraction in (1e-4, 1e-2, 1e-1):
            out = []
            for _ in range(5):
                moved = [x + fraction / 20 * rng.uniform(-1, 1) for x in base[:-1]] + [1.0]
                o = h.solve(factors=moved)
                out.append("failed" if "failed" in o else
                           "%.4f%s" % (gap(o["u_r"], ref["u_r"]), "" if o["cuts"] == ref["cuts"]
                                       else " (%d cuts)" % o["cuts"]))
            line += f"  {fraction:g}: " + ", ".join(out)
        print(line)


def part_tangent():
    print("== tangent: K_T at the converged end of each increment, 8 x 32, 20 steps; over the "
          "smallest eigenvalue of the elastic stiffness")
    for psi in (0.0, 5.0, 30.0):
        h = Hole(psi)
        elastic = la.eigvalsh(h.elastic_tangent().toarray())[0]
        o = h.solve(steps=20, keep_stiffness=True)
        print(f"psi = {psi:g}: factor | plastic points | smallest singular value | smallest real "
              "part of an eigenvalue | smallest eigenvalue of the symmetric part (how many < 0)")
        for p in o["path"]:
            if not p["plastic"].any():
                continue
            k = h.tangent(p["stiffness"]).toarray()
            sym = la.eigvalsh(0.5 * (k + k.T))
            print(f"  {p['factor']:.2f} | {int(p['plastic'].sum()):4d} | "
                  f"{la.svdvals(k)[-1] / elastic:.3f} | {la.eigvals(k).real.min() / elastic:+.3f} | "
                  f"{sym[0] / elastic:+.2f} ({int((sym < 0).sum())})")
    print("16 x 64, psi = 0: 68 steps of 0.0125 to 0.85 (own Newton), then the increment to 0.8625")
    h = Hole(0.0, FINE)
    start = h.start0
    for i in range(1, 69):
        _du, result, _its = h.newton(start, 0.0125 * i)
        start = np.asarray(result.stresses)
    lu = splu(h.elastic_tangent().tocsc())
    elastic = smallest_singular(lu, len(h.free))
    seen = {}

    def trace(iteration, relative, result, lu, du):
        plastic = np.asarray(result.plastic)
        changed = int((plastic != seen["plastic"]).sum()) if seen else 0
        seen["plastic"] = plastic.copy()
        print(f"  iteration {iteration}: residual {relative:.2e}, plastic {int(plastic.sum())} "
              f"(changed {changed}), smallest singular value / elastic "
              f"{smallest_singular(lu, len(h.free)) / elastic:.4f}, largest |du| "
              f"{np.abs(du).max():.2e} m")

    try:
        h.newton(start, 0.8625, trace=trace)
        print("  converged")
    except FAILURES as err:
        print(f"  {type(err).__name__}: {str(err)[:90]}")
    # on from 0.85, halving the increment by hand when Newton fails: the
    # tangent of every converged state on the way
    lam, size, values, halved = 0.85, 0.0125, [], 0
    while lam < 1.0 - 1e-12 and size >= 2e-5:
        try:
            _du, result, _its = h.newton(start, min(1.0, lam + size), max_iterations=40)
        except FAILURES:
            size, halved = 0.5 * size, halved + 1
            continue
        lam, start = min(1.0, lam + size), np.asarray(result.stresses)
        lu = splu(h.tangent(result.stiffness).tocsc())
        values.append((smallest_singular(lu, len(h.free)) / elastic, lam))
    ordered = sorted(values)
    print(f"  on from 0.85 halving by hand: {len(values)} converged states, {halved} halvings, "
          f"stopped at {lam:.6f} with the increment at {size:.1e}; smallest singular value / "
          f"elastic: the lowest {ordered[0][0]:.4f} (at {ordered[0][1]:.6f}), the next "
          f"{ordered[1][0]:.4f}, the highest {ordered[-1][0]:.4f}")


def part_barrier():
    print("== barrier: case 002 on 16 x 64, the excavation with the line search and 8 cuts: the "
          "load factor reached, or the largest error of u_r(a) at a node, %")
    for psi, tolerances, counts in ((0.0, (1e-10, 1e-7, 1e-5), (5, 20, 40, 80)),
                                    (1.0, (1e-10,), (5, 20, 40)), (2.0, (1e-10,), (5, 20, 40)),
                                    (5.0, (1e-10,), (5, 20, 40))):
        h = Hole(psi, FINE)
        for tolerance in tolerances:
            out = []
            for n in counts:
                o = h.solve(steps=n, tolerance=tolerance)
                out.append(f"{n} steps: " + (o["failed"] if "failed" in o else "converges, %.3f"
                                             % (100 * np.abs(o["u_r"] / exact(psi) - 1).max())))
            print(f"  psi = {psi:g}, tolerance {tolerance:g}: " + "; ".join(out))


def footing(w, d, h0, k, settings, limit=1e9, detail=False):
    """Variant (a) of case 008: one line per stage (and per increment with
    ``detail``); stops after ``limit`` seconds."""
    t0 = time.perf_counter()
    mesh = ft.mesh_for(w, d, h0, 1.5 ** (1.0 / 2 ** k))
    de = ft.elastic_settlement(mesh, RUST)
    model = ft.rigid(mesh, [f * de for f in F], settings)
    now, counts, total = {}, {}, [0, 0]

    def flush():
        if now:
            counts[now["its"]] = counts.get(now["its"], 0) + 1
            if detail:
                print(f"      {now['start']:.6f} -> {now['end']:.6f}: {now['its']:2d} iterations, "
                      f"residual {now['residual']:.1e}")
            now.clear()

    def progress(_stage, it):
        if now and (now["n"], now["start"], now["end"]) != (it.increment, it.start, it.end):
            flush()
        now.update(n=it.increment, start=it.start, end=it.end, its=it.iteration,
                   residual=it.residual)

    done = 0
    try:
        for i, o in enumerate(analysis.stages(model, RUST, progress=progress,
                                              should_stop=lambda: time.perf_counter() - t0 > limit)):
            flush()
            done += 1
            incs = o.increments
            total[0] += sum(x.iterations for x in incs)
            total[1] += sum(1 for x in incs if x.status != solver.CUT)
            print(f"  f = {F[i]:5g}: P/((2 + pi) c) = {ft.pressure(mesh, o) / ft.P_LIM:.6f}; "
                  f"{sum(1 for x in incs if x.status != solver.CUT)} increments, {o.cuts} cuts, "
                  f"{sum(x.iterations for x in incs)} iterations (most {max(x.iterations for x in incs)}), "
                  f"smallest increment {min(x.end - x.start for x in incs):.1e}", flush=True)
    except solver.INCREMENT_FAILURES as err:
        flush()
        print(f"  FAILED at f = {F[done]:g}: {type(err).__name__}: {err} "
              f"(reached {err.reached:.4g} of the stage, smallest increment {err.smallest:.2e})")
        if isinstance(err, solver.NotConvergedError):
            print("      its residuals: " + " ".join("%.1e" % r for n, _it, r in err.history
                                                     if n == err.step))
    except solver.Cancelled:
        flush()
        print(f"  STOPPED after {limit:g} s in the stage of f = {F[done]:g}, "
              f"{sum(counts.values())} increments tried in all")
    print(f"  {done} of {len(F)} stages, {total[1]} increments, {total[0]} iterations, "
          f"{time.perf_counter() - t0:.0f} s; increments by their iterations: "
          + ", ".join(f"{k}: {v}" for k, v in sorted(counts.items())))


def part_automatic():
    print("== automatic: variant (a) of case 008, W = D = 30 m, h0 = 0.5 m, tolerance 1e-7, "
          "8 cuts, the line search")
    base = dict(tolerance=1e-7, max_iterations=25, max_cuts=8, line_search=LS)
    for label, how in (("20 equal steps", dict(steps=20)),
                       ("Eq. (9.40), (I_d, first, largest) = (3, 0.1, 0.5), no smallest",
                        dict(automatic=solver.Automatic(3, 0.1, 0.5))),
                       ("the same with I_d = 6", dict(automatic=solver.Automatic(6, 0.1, 0.5))),
                       ("(3, 0.1, 0.5) with the smallest increment 0.05",
                        dict(automatic=solver.Automatic(3, 0.1, 0.5, 0.05)))):
        print(label)
        footing(30.0, 30.0, 0.5, 1, dict(base, **how), limit=120.0)


PARTS = {"steps": part_steps, "last": part_last, "unique": part_unique,
         "sensitive": part_sensitive, "tangent": part_tangent, "barrier": part_barrier,
         "automatic": part_automatic}


def main(argv):
    if argv[0] == "footing":
        w, d, h0 = (float(x) for x in argv[1:4])
        settings = dict(tolerance=float(argv[5]), steps=int(argv[6]), max_cuts=int(argv[7]),
                        max_iterations=int(argv[8]), line_search=LS)
        print(f"== footing: W = D = {w:g} m, h0 = {h0:g} m, g = 1.5^(1/{2 ** int(argv[4])}), "
              f"tolerance {settings['tolerance']:g}, {settings['steps']} steps, "
              f"{settings['max_cuts']} cuts, {settings['max_iterations']} iterations")
        footing(w, d, h0, int(argv[4]), settings, detail=True)
        return
    for name in (PARTS if argv[0] == "all" else argv):
        PARTS[name]()


if __name__ == "__main__":
    main(sys.argv[1:])
