# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Why Newton stops with psi = 0 on the dense meshes (spec 007, RF-8), and what
the published remedies do on these two problems. Not a test, and it changes
no code of the program: it drives the engine's own update from outside, and
the remedies are prototypes that live only here.

    .venv/Scripts/python spec/completed/007-convergencia-y-colapso/comprobaciones/diagnostico_no_asociado.py <part> [...]

The problems (tests/_hole.py; Mohr-Coulomb E = 10 GPa, nu = 0.2, c = 3.45 MPa,
phi = 30, p0 = 30 MPa): ``ring`` (21 m, 16 x 48), ``002`` (100 m, 16 x 64),
and their coarse ones ``ringc`` (8 x 24) and ``002c`` (8 x 32).

Parts:

* ``ellipticity``: the acoustic tensor Q(n) = N^T D_ep N of the engine's
  consistent tangent at a plastic point, over the directions n of the plane
  (Sabet & de Borst 2019, Eq. 10: det Q = 0 is the loss of ellipticity; their
  Eq. 11, after Mandel: h_crit / mu = (sin phi - sin psi)^2 / (8 (1 - nu)),
  and perfect plasticity has h = 0 < h_crit when psi < phi). And the viscous
  term of ``viscous`` from which det Q > 0 again.
* ``spectrum <problem> <psi> <levels...>``: the eigenvalues of Ke^-1 K_T at
  converged states of a 20-step run. An eigenvalue mu multiplies its mode by
  (1 - mu) in an iteration with the elastic stiffness.
* ``barrier <problem>``: 20 equal steps, plain Newton, halving a failed
  increment down to 1e-7 of the stage: where it stops; the failed increment
  (plastic points and sign of det K_T at each iterate: a negative one is a
  negative principal minor of the matrix of the rate problem, which is then
  not a P-matrix; Samelson, Thrall & Wesler 1958 - NOT read, cited from the
  complementarity literature); and from that state, increments of several
  sizes with plain Newton, with a backtracking on the norm of the residual,
  and with the elastic-stiffness iteration. With ``previous``, the same run
  starting each increment with the tangent of the end of the previous one
  (Hageman, Sabet & de Borst 2021, section 3.3).
* ``apparent <problem> <steps...>``: each increment solved as an ASSOCIATED
  one with friction psi and an apparent cohesion frozen at the stress of the
  increment's start (Krabbenhoft, Karim, Lyamin & Sloan 2012; the plane-strain
  Mohr-Coulomb form, 2 c~ cos(psi) = 2 c cos(phi) - (sin(phi) - sin(psi))
  (s1 + s3)_0, read in a secondary text by the same first author, 2016; the
  paper itself not obtained). And ``picard``: the same, repeated with c~ from
  the end of the previous pass until it does not change.
* ``viscous <problem> <steps> <eta/G>``: a linear viscous term in the return,
  0 = f - (eta / dt) dgamma (Hageman et al. 2021, Eq. 17b; Duretz, de Borst &
  Le Pourhiet 2019, Eq. 15), then increments at constant load until the
  overstress is gone. With eta / dt >= 0.156 G every increment is elliptic.
  The term on each of the two mechanisms of an edge is an extension made
  here, not taken from a source (those papers use Drucker-Prager). Letting
  it relax to the inviscid solution is the idea of the viscoplastic
  algorithm (Zienkiewicz & Cormeau 1974 - NOT read). Python reference, with
  its return replaced by the one below.
* ``steps <eta/G> [<psi>]``: case 002 on 8 x 32 (psi = 0 if not given), the
  measure of the protocol of T7 between step counts, with that path; with
  eta = 0, plain Newton without cuts.
"""
from __future__ import annotations

import math
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu

_ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(_ROOT), str(_ROOT / "tests")]

import _hole  # noqa: E402
from ogr_fem2d.engine import interface  # noqa: E402
from ogr_fem2d.engine.compiled import RUST  # noqa: E402
from ogr_fem2d.engine.reference import mohr_coulomb as mc  # noqa: E402
from ogr_fem2d.engine.reference import solver  # noqa: E402

closed = _hole.closed
PROBLEMS = {"ring": (21.0, 48, 16, 1.2 ** 0.25), "002": (100.0, 64, 16, 1.69 ** (1 / 8)),
            "ringc": (21.0, 24, 8, 1.2 ** 0.5), "002c": (100.0, 32, 8, 1.69 ** 0.25)}
G = closed.E / (2 * (1 + closed.NU))
LAME = closed.E * closed.NU / ((1 + closed.NU) * (1 - 2 * closed.NU))


# ----------------------------------------------------------------- the problem
class Hole:
    """The excavation of tests/_hole.py, with the pieces of solve_stage laid open."""

    def __init__(self, name: str, psi_deg: float = 0.0, variant=RUST):
        self.name, self.b = name, PROBLEMS[name][0]
        self.material = mc.MohrCoulomb(closed.E, closed.NU, closed.COH, closed.PHI, math.radians(psi_deg))
        self.mesh, self.model = _hole.model(*PROBLEMS[name], self.material)
        self.points = solver.integration_points(self.model)
        self.g = solver.geometry(self.model, self.points)
        self.prepared = variant.prepare(self.g)
        self.rows, self.cols = interface.stiffness_pattern(self.g)
        self.n = 2 * len(self.mesh.nodes)
        self.free = np.array(sorted(set(range(self.n)) - set(self.model.restrained)), dtype=np.int64)
        self.start0 = np.array([_hole.FIELD] * len(self.points), dtype=np.float64)
        self.f0 = np.asarray(self.prepared.internal_forces(self.start0))
        self.load = -self.f0                                   # the hole is left free
        self.scale = float(np.linalg.norm(self.load[self.free]))
        self.Ke = solver.stiffness(self.model).tocsr()[self.free][:, self.free].tocsc()
        self.lu_e = splu(self.Ke)
        self.wall = [n for n, (x, y) in enumerate(self.mesh.nodes) if abs(math.hypot(x, y) - _hole.A) < 1e-9]
        psi = self.material.psi
        self.exact = (closed.salencon_edge_finite(self.b, psi) if self.b < 50.0
                      else closed.salencon_edge_infinite(psi))["u_a"]

    def K(self, res):
        return coo_matrix((res.stiffness.ravel(), (self.rows, self.cols)),
                          shape=(self.n, self.n)).tocsr()[self.free][:, self.free].tocsc()

    def residual(self, lam, f_int):
        r = self.f0 + lam * self.load - np.asarray(f_int)
        return r, float(np.linalg.norm(r[self.free])) / self.scale

    def errors(self, u) -> str:
        w = np.array([-(u[2 * n] * x + u[2 * n + 1] * y) / math.hypot(x, y)
                      for n in self.wall for x, y in [self.mesh.nodes[n]]])
        return (f"u_r(a): mean error {100 * (w.mean() / self.exact - 1):+.3f} %, worst node "
                f"{100 * np.abs(w / self.exact - 1).max():.3f} %")

    def wall_u(self, u):
        return np.array([-(u[2 * n] * x + u[2 * n + 1] * y) / math.hypot(x, y)
                         for n in self.wall for x, y in [self.mesh.nodes[n]]])


def _parity(perm) -> int:
    seen, sign = np.zeros(len(perm), dtype=bool), 1
    for i in range(len(perm)):
        j, length = i, 0
        while not seen[j]:
            seen[j] = True
            j = perm[j]
            length += 1
        if length and length % 2 == 0:
            sign = -sign
    return sign


def det_sign(lu) -> int:
    """The sign of det from SuperLU's factors: U's diagonal and the two permutations."""
    return int(np.prod(np.sign(lu.U.diagonal())) * _parity(lu.perm_r) * _parity(lu.perm_c))


class Fail(Exception):
    def __init__(self, why, log):
        super().__init__(why)
        self.why, self.log = why, log


def newton(h: Hole, start, lam0, lam1, tol=1e-9, max_it=25, backtrack=False, first=None):
    """One increment from the converged ``start``: full Newton as solve_stage does it (the first
    correction with the elastic stiffness, or with ``first``). With ``backtrack``, the step length
    is halved while the norm of the residual does not go down (Armijo, 1e-4). Returns (du, result,
    log, last factorisation); log has one dict per iteration."""
    du, res, lu = np.zeros(h.n), None, (h.lu_e if first is None else first)
    f_int = np.asarray(h.prepared.internal_forces(start))
    plastic = np.zeros(len(h.points), dtype=bool)
    log = []
    for it in range(max_it + 1):
        r, rel = h.residual(lam1, f_int)
        log.append({"it": it, "rel": rel, "plastic": int(plastic.sum())})
        if it > 0 and rel <= tol:
            return du, res, log, lu
        if it == max_it:
            raise Fail("not converged", log)
        step = np.zeros(h.n)
        step[h.free] = lu.solve(r[h.free])
        eta = 1.0
        while True:
            try:
                new = h.prepared.update(start, du + eta * step)
            except solver.StateUpdateError:
                if backtrack and eta > 1e-4:
                    eta *= 0.5
                    continue
                raise Fail("a point asks for the apex", log) from None
            if not backtrack or h.residual(lam1, new.internal_forces)[1] <= (1.0 - 1e-4 * eta) * rel:
                break
            if eta < 1e-4:
                raise Fail("backtracking stalled", log)
            eta *= 0.5
        du, res = du + eta * step, new
        f_int = np.asarray(res.internal_forces)
        plastic = np.asarray(res.plastic, dtype=bool)
        if plastic.any():
            try:
                lu = splu(h.K(res))
            except RuntimeError:
                raise Fail("singular tangent", log) from None
            log[-1]["det"] = det_sign(lu)
        else:
            lu = h.lu_e
    raise AssertionError


def march(h: Hole, steps, smallest, previous=False, max_cuts=10 ** 9, tol=1e-9, max_it=25):
    """``steps`` equal increments, a failed one halved down to ``smallest``. Returns (lam, u, sig,
    plastic, iterations, cuts, the last result, the failure or None)."""
    lam, u, sig, lu, res = 0.0, np.zeros(h.n), h.start0, None, None
    plastic = np.zeros(len(h.points), dtype=bool)
    pending = [i / steps for i in range(1, steps + 1)]
    its = cuts = 0
    while pending:
        try:
            du, res_new, log, lu = newton(h, sig, lam, pending[0], tol, max_it,
                                          first=lu if previous else None)
        except Fail as err:
            if pending[0] - lam < smallest or cuts >= max_cuts:
                return lam, u, sig, plastic, its, cuts, res, (lam, pending[0], err)
            pending.insert(0, 0.5 * (lam + pending[0]))
            cuts += 1
            continue
        res = res_new
        its += log[-1]["it"]
        lam, u, sig = pending.pop(0), u + du, np.asarray(res.stresses)
        plastic = np.asarray(res.plastic, dtype=bool)
    return lam, u, sig, plastic, its, cuts, res, None


# ----------------------------------------------------------------- ellipticity
def _acoustic_min(d) -> tuple[float, list[float]]:
    thetas = np.linspace(0.0, math.pi, 3601)
    dets = []
    for t in thetas:
        nx, ny = math.cos(t), math.sin(t)
        n = np.array([[nx, 0.0], [0.0, ny], [ny, nx]])
        dets.append(np.linalg.det(n.T @ d @ n))
    dets = np.array(dets) / (G * (LAME + 2 * G))
    negative = np.degrees(thetas[(dets < -1e-12) & (thetas < math.pi / 2)])
    return float(dets.min()), ([float(negative.min()), float(negative.max())] if len(negative) else [])


def part_ellipticity():
    print("== ellipticity: min over the directions of det Q / (G (lambda + 2G)) at a plastic point "
          "(sigma_3 along x), and where it is negative (degrees from x)")
    s1 = -2.0
    s3 = (s1 * (1 + math.sin(closed.PHI)) - 2 * closed.COH * math.cos(closed.PHI)) / (1 - math.sin(closed.PHI))
    stress, eps = (s3, s1, 0.5 * (s1 + s3), 0.0), (-1e-9, 1e-9, 2e-10)
    for psi_deg in (30, 20, 10, 5, 0):
        m = mc.MohrCoulomb(closed.E, closed.NU, closed.COH, closed.PHI, math.radians(psi_deg))
        d = np.array(mc.update(m, stress, eps, tangent=True).tangent)
        low, fan = _acoustic_min(d)
        h_crit = (math.sin(closed.PHI) - math.sin(m.psi)) ** 2 / (8 * (1 - closed.NU))
        sym = np.linalg.eigvalsh(0.5 * (d + d.T)).min() / G
        where = f"negative from {fan[0]:.1f} to {fan[1]:.1f}" if fan else "never negative"
        print(f"  psi = {psi_deg:2d}: min {low:+.5f}, {where} (45 + psi/2 = {45 + psi_deg / 2:g}, 45 + phi/2 = 60); "
              f"h_crit / mu of Eq. 11 = {h_crit:.5f}; smallest eigenvalue of sym(D_ep) / G = {sym:+.4f}")
    print("  with the viscous term ETA = eta / dt in the return, psi = 0: ETA / G -> min det Q")
    m = mc.MohrCoulomb(closed.E, closed.NU, closed.COH, closed.PHI, 0.0)
    out = []
    for eta in (0.0, 0.05, 0.1, 0.15, 0.156, 0.16, 0.2, 0.5):
        with Viscous(eta * G):
            d = np.array(mc.update(m, stress, eps, tangent=True).tangent)
        out.append(f"{eta:g}: {_acoustic_min(d)[0]:+.4f}")
    print("    " + "   ".join(out))


# -------------------------------------------------------------------- spectrum
def part_spectrum(name, psi_deg, levels):
    h = Hole(name, psi_deg)
    print(f"== spectrum: {name}, psi = {psi_deg:g}, {len(h.free)} free dofs, 20 equal steps (plain Newton)", flush=True)

    def spectrum(res, lam):
        t0 = time.perf_counter()
        kt = h.K(res).toarray()
        mu = np.linalg.eigvals(np.linalg.solve(h.Ke.toarray(), kt))
        sym = np.linalg.eigvalsh(0.5 * (kt + kt.T))
        order = np.argsort(mu.real)
        print(f"  lam = {lam:.7f}: plastic {int(np.asarray(res.plastic).sum())}; eigenvalues of Ke^-1 K_T with "
              f"Re < 0: {int((mu.real < 0).sum())}, complex: {int((np.abs(mu.imag) > 1e-8).sum())}; the two with "
              f"the smallest real part {mu[order[0]]:.4f}, {mu[order[1]]:.4f}; max |1 - mu| = "
              f"{np.abs(1 - mu).max():.4f}; negative eigenvalues of sym(K_T): {int((sym < 0).sum())} "
              f"({time.perf_counter() - t0:.0f} s)", flush=True)

    lam, sig, res = 0.0, h.start0, None
    pending = [i / 20 for i in range(1, 21)]
    while pending:
        try:
            _du, res, _log, _lu = newton(h, sig, lam, pending[0])
        except Fail as err:
            if pending[0] - lam < 1e-6:
                print(f"  stops at {lam:.7f} ({err.why})")
                spectrum(last, lam)
                return
            pending.insert(0, 0.5 * (lam + pending[0]))
            continue
        lam, sig, last = pending.pop(0), np.asarray(res.stresses), res
        if any(abs(lam - x) < 1e-12 for x in levels):
            spectrum(res, lam)
    spectrum(res, lam)


# --------------------------------------------------------------------- barrier
def elastic_iteration(h: Hole, start, lam1, tol=1e-9, max_it=5000):
    """du <- du + Ke^-1 r: the initial-stiffness method, no acceleration."""
    du = np.zeros(h.n)
    f_int = np.asarray(h.prepared.internal_forces(start))
    history = []
    for it in range(max_it + 1):
        r, rel = h.residual(lam1, f_int)
        history.append(rel)
        if it > 0 and rel <= tol:
            return True, history
        step = np.zeros(h.n)
        step[h.free] = h.lu_e.solve(r[h.free])
        du += step
        try:
            f_int = np.asarray(h.prepared.update(start, du).internal_forces)
        except solver.StateUpdateError:
            return False, history
    return False, history


def part_barrier(name, previous=False):
    h = Hole(name)
    t0 = time.perf_counter()
    lam, u, sig, plastic, its, cuts, _res, fail = march(h, 20, 1e-7, previous)
    how = "the previous tangent first" if previous else "the elastic stiffness first"
    if fail is None:
        print(f"== barrier: {name}, 20 steps, {how}: converges, {its} iterations, {cuts} cuts; {h.errors(u)}")
        return
    print(f"== barrier: {name}, psi = 0, 20 equal steps, plain Newton, {how}: stops at {lam:.7f} after {cuts} "
          f"halvings; {int(plastic.sum())} plastic points ({time.perf_counter() - t0:.0f} s)", flush=True)
    if previous:
        return
    log = fail[2].log
    counts = [e["plastic"] for e in log[1:]]
    dets = [e["det"] for e in log if "det" in e]
    print(f"  the failed increment, {fail[1] - fail[0]:.1e} of the stage ({fail[2].why}): the plastic points go "
          f"{counts[:8]} ... between {min(counts)} and {max(counts)}; residual from {log[0]['rel']:.1e} to "
          f"{log[-1]['rel']:.1e}; det K_T < 0 at {dets.count(-1)} of {len(dets)} iterates", flush=True)
    for label, kwargs in (("plain Newton", {}), ("backtracking on ||r||", {"backtrack": True})):
        out = []
        for d in (1e-7, 1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 1.0 - lam):
            try:
                _du, res, lg, _lu = newton(h, sig, lam, lam + d, max_it=60, **kwargs)
                gone = int((plastic & ~np.asarray(res.plastic, dtype=bool)).sum())
                out.append(f"{d:.0e}: converges in {lg[-1]['it']} ({gone} points unload)")
            except Fail as err:
                out.append(f"{d:.0e}: {err.why}")
        print(f"  from that state, {label}, increments of: " + "; ".join(out), flush=True)
    out = []
    for d in (1e-5, 1e-3, 1.0 - lam):
        ok, history = elastic_iteration(h, sig, lam + d)
        out.append(f"{d:.0e}: " + (f"converges in {len(history) - 1}" if ok else
                                   f"no, residual {history[0]:.1e} -> {history[-1]:.1e} after {len(history) - 1}"))
    print("  from that state, the elastic-stiffness iteration: " + "; ".join(out), flush=True)


# ----------------------------------------------------------- apparent cohesion
def _s13(sig):
    sxx, syy, szz, txy = np.asarray(sig).T
    c, r = 0.5 * (sxx + syy), np.hypot(0.5 * (sxx - syy), txy)
    p = np.column_stack([c + r, c - r, szz])
    return p.max(axis=1), p.min(axis=1)


def overstress(sig):
    """The true yield function of the case at every point, MPa."""
    s1, s3 = _s13(sig)
    return (s1 - s3) + (s1 + s3) * math.sin(closed.PHI) - 2 * closed.COH * math.cos(closed.PHI)


def _associated(h: Hole, sig):
    """The engine prepared with, at each point, friction psi and the apparent cohesion from ``sig``."""
    m = h.material
    s1, s3 = _s13(sig)
    apparent = ((2 * m.cohesion * math.cos(m.phi) - (math.sin(m.phi) - math.sin(m.psi)) * (s1 + s3))
                / (2 * math.cos(m.psi)))
    rows = h.g.materials.copy()
    rows[:, 3], rows[:, 4], rows[:, 5] = np.maximum(apparent, 0.0), m.psi, m.psi
    return RUST.prepare(replace(h.g, materials=rows))


def part_apparent(name, counts, picard=False):
    print(f"== apparent cohesion{' (repeated: picard)' if picard else ''}: {name}, psi = 0", flush=True)
    for steps in counts:
        h = Hole(name)
        true = h.prepared
        lam, u, sig, its, passes = 0.0, np.zeros(h.n), h.start0, 0, 0
        try:
            for i in range(1, steps + 1):
                at, changes = sig, []
                while True:
                    h.prepared = _associated(h, at)
                    du, res, log, _lu = newton(h, sig, lam, i / steps, max_it=40)
                    its += log[-1]["it"]
                    passes += 1
                    new = np.asarray(res.stresses)
                    changes.append(float(np.abs(new - at).max()))
                    at = new
                    if not picard or changes[-1] < 1e-9 * closed.P0:
                        break
                    if len(changes) == 400:
                        rate = (changes[-1] / changes[-21]) ** 0.05
                        raise Fail(f"the passes do not settle: change {changes[-1]:.1e} MPa after 400, "
                                   f"factor per pass {rate:.3f}", log)
                h.prepared = true
                if picard:                      # the true increment at that du
                    res = h.prepared.update(sig, du)
                lam, u, sig = i / steps, u + du, np.asarray(res.stresses)
        except Fail as err:
            print(f"  {steps} steps: stops in the increment to {i / steps:.4f} ({err.why})", flush=True)
            continue
        print(f"  {steps} steps: converges, {its} iterations, {passes} passes; {h.errors(u)}; true yield function "
              f"at the end up to {overstress(sig).max():+.3f} MPa", flush=True)


# --------------------------------------------------------------------- viscous
class Viscous:
    """While open, the return of the Python reference has the viscous term ``eta_bar`` = eta / dt
    (stress units) on the diagonal of its linear equations: main plane, dgamma = Phi_trial / (a +
    eta_bar); edges, each mechanism its own. Closed, the reference is the engine's again."""

    def __init__(self, eta_bar: float):
        self.eta = eta_bar

    def __enter__(self):
        self.saved = (mc.return_principal, mc.principal_derivatives)
        eta = self.eta

        def rows_of(m, d1, db, right, sf):
            def f(d, i, j):
                return (d[i] - d[j]) + (d[i] + d[j]) * sf
            second = (0, 1) if right else (1, 2)
            return ((f(d1, 0, 2) + eta, f(db, 0, 2)), (f(d1, *second), f(db, *second) + eta))

        def return_principal(m, trial):
            s1, s2, s3 = trial
            scale = max(abs(m.cohesion), *(abs(x) for x in trial), 1.0)
            phi_trial = mc.yield_function(m, s1, s3)
            if phi_trial <= mc.TOLERANCE * scale:
                return trial, "elastic", (0.0, 0.0)
            sf, flows = math.sin(m.phi), mc._flows(m)
            d1 = mc._stress_change(m, flows["N1"])
            dg = phi_trial / ((d1[0] - d1[2]) + (d1[0] + d1[2]) * sf + eta)
            plane = tuple(t - dg * d for t, d in zip(trial, d1))
            if mc._in_order(plane, scale):
                return plane, "plane", (dg, 0.0)
            sp = math.sin(m.psi)
            right = (1.0 - sp) * s1 - 2.0 * s2 + (1.0 + sp) * s3 >= 0.0
            db = mc._stress_change(m, flows["N6" if right else "N2"])
            two_c_cos = 2.0 * m.cohesion * math.cos(m.phi)
            phi_b = ((s1 - s2 + (s1 + s2) * sf) if right else (s2 - s3 + (s2 + s3) * sf)) - two_c_cos
            ra, rb = rows_of(m, d1, db, right, sf)
            det = ra[0] * rb[1] - ra[1] * rb[0]
            dga = (phi_trial * rb[1] - ra[1] * phi_b) / det
            dgb = (ra[0] * phi_b - rb[0] * phi_trial) / det
            edge = tuple(t - dga * x - dgb * y for t, x, y in zip(trial, d1, db))
            if mc._in_order(edge, scale):
                return edge, ("right edge" if right else "left edge"), (dga, dgb)
            raise mc.ReturnMappingError("return to the apex with psi = 0")

        def principal_derivatives(m, region):
            identity = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]
            if region == "elastic":
                return identity
            sf, flows = math.sin(m.phi), mc._flows(m)
            d1 = mc._stress_change(m, flows["N1"])
            ga = (1.0 + sf, 0.0, -(1.0 - sf))
            if region == "plane":
                a = sum(x * y for x, y in zip(ga, d1)) + eta
                return [[identity[i][j] - d1[i] * ga[j] / a for j in range(3)] for i in range(3)]
            right = region == "right edge"
            db = mc._stress_change(m, flows["N6" if right else "N2"])
            gb = (1.0 + sf, -(1.0 - sf), 0.0) if right else (0.0, 1.0 + sf, -(1.0 - sf))
            ra, rb = rows_of(m, d1, db, right, sf)
            det = ra[0] * rb[1] - ra[1] * rb[0]
            inv = ((rb[1] / det, -ra[1] / det), (-rb[0] / det, ra[0] / det))
            dga = [inv[0][0] * ga[j] + inv[0][1] * gb[j] for j in range(3)]
            dgb = [inv[1][0] * ga[j] + inv[1][1] * gb[j] for j in range(3)]
            return [[identity[i][j] - d1[i] * dga[j] - db[i] * dgb[j] for j in range(3)] for i in range(3)]

        mc.return_principal, mc.principal_derivatives = return_principal, principal_derivatives
        return self

    def __exit__(self, *exc):
        mc.return_principal, mc.principal_derivatives = self.saved


def viscous_path(name, steps, eta_g, psi_deg=0.0, relax_max=600, f_tol=1e-6, tol=1e-9, report=True):
    """Load in ``steps`` increments with the viscous term, then increments at constant load until
    the largest overstress is below ``f_tol`` p0. Returns (the hole, u, iterations, relaxation
    steps) or None."""
    t0 = time.perf_counter()
    h = Hole(name, psi_deg, solver.REFERENCE)
    lam, u, sig, its, k = 0.0, np.zeros(h.n), h.start0, 0, 0
    label = f"  {name}, psi = {psi_deg:g}, {steps} load steps, eta / dt = {eta_g:g} G"
    with Viscous(eta_g * G):
        try:
            for i in range(1, steps + 1):
                du, res, log, _lu = newton(h, sig, lam, i / steps, tol, 40)
                its += log[-1]["it"]
                lam, u, sig = i / steps, u + du, np.asarray(res.stresses)
            loaded = f"loaded: {its} iterations, overstress {overstress(sig).max():.2f} MPa, {h.errors(u)}"
            while eta_g > 0.0 and overstress(sig).max() >= f_tol * closed.P0:
                if k == relax_max:
                    raise Fail(f"not relaxed in {k} steps", [])
                du, res, log, _lu = newton(h, sig, lam, lam, tol, 40)
                its += log[-1]["it"]
                k += 1
                u, sig = u + du, np.asarray(res.stresses)
        except Fail as err:
            print(f"{label}: FAILS at {lam:.4f}, relaxation step {k} ({err.why})", flush=True)
            return None
    # outside the block the reference is the engine's: the inviscid residual of that state
    inviscid = h.residual(lam, h.prepared.update(sig, np.zeros(h.n)).internal_forces)[1]
    if report:
        print(f"{label}: {loaded}", flush=True)
        print(f"      relaxed in {k} steps, {its} iterations in all; overstress {overstress(sig).max():.1e} MPa; "
              f"residual of the inviscid model {inviscid:.1e}; {h.errors(u)} ({time.perf_counter() - t0:.0f} s)",
              flush=True)
    return h, u, its, k


def part_steps(eta_g, psi_deg=0.0):
    print(f"== steps: case 002, psi = {psi_deg:g}, 8 x 32, eta / dt = {eta_g:g} G then relaxed; the measure of T7",
          flush=True)
    walls = {}
    for steps in (5, 10, 20, 40, 80):
        out = viscous_path("002c", steps, eta_g, psi_deg, f_tol=1e-7, tol=1e-10, report=False)
        if out is None:
            continue
        h, u, its, k = out
        walls[steps] = h.wall_u(u)
        print(f"  {steps} steps: {its} iterations, {k} relaxation steps; {h.errors(u)}", flush=True)
    for ref in (40, 80):
        if ref in walls:
            print(f"  the measure against {ref} steps, %: " + ", ".join(
                f"{s}: {100 * np.abs(walls[s] / walls[ref] - 1).max():.3f}" for s in sorted(walls) if s != ref))


def main(argv):
    part = argv[0] if argv else "all"
    if part == "ellipticity":
        part_ellipticity()
    elif part == "spectrum":
        part_spectrum(argv[1], float(argv[2]), [float(x) for x in argv[3:]])
    elif part == "barrier":
        part_barrier(argv[1], "previous" in argv[2:])
    elif part in ("apparent", "picard"):
        part_apparent(argv[1], [int(x) for x in argv[2:]], part == "picard")
    elif part == "viscous":
        print("== viscous path, then relaxation at constant load (Python reference)")
        viscous_path(argv[1], int(argv[2]), float(argv[3]), float(argv[4]) if len(argv) > 4 else 0.0)
    elif part == "steps":
        part_steps(float(argv[1]), float(argv[2]) if len(argv) > 2 else 0.0)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
