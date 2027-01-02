# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
Spec 041, T1 (D6, D7, D8): a column of one element of width, at the level of
the engine, against Terzaghi.

* **D6, the initial excess**: a first stage that lasts, with the load q and
  an excess p0 = q given at its start, must be the consolidation after an
  undrained instant with q: the load is in equilibrium with Q p0 from the
  start, so nothing goes in along the stage.
* **D8, S dp_s/dt**, with n/Kw = S > 0 (no load):
  - sealed, an instant that raises p_s by D leaves the whole pressure as it
    was, p = -D: S dp + d eps = 0 and Eoed eps = p_s + p give p_s + p = 0
    (without the term, p = -D / (1 + S Eoed));
  - drained at the top, p_s rising by D along a stage of duration T:
    dp/dt = cv d2p/dz2 - D/T, p(z, T) = -(D/T) int_0^T series(z, s) ds, cv =
    k / (gamma_w (1/Eoed + S)).

Author: Samuel Sáez López
"""
from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").exists())
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(
    ROOT / "spec/completed/019-no-drenado-y-consolidacion/comprobaciones")]

import _consolidation as cs                                      # noqa: E402
import terzaghi as tz                                            # noqa: E402

from ogr_fem2d.engine import analysis                            # noqa: E402
from ogr_fem2d.engine.compiled import RUST                      # noqa: E402
from ogr_fem2d.model import model as md                          # noqa: E402
from ogr_fem2d.model import translate                            # noqa: E402

H, Q = 10.0, 1.0


def axis(m, excess):
    """{depth: excess} at the corners on the left side."""
    return {round(H - y, 6): excess[n] for n, (x, y) in enumerate(m.nodes) if abs(x) < 1e-9}


def initial(steps: int = 40, size: float = 0.5):
    tv = (0.1, 1.0)
    h2 = H * H / tz.cv(k=cs.K, gamma_w=9.81)
    times = tuple(t * h2 for t in tv)
    a = translate.to_engine(cs.column(times=times, size=size, steps=steps))
    b = replace(a, stages=(replace(a.stages[1], initial_excess=Q), a.stages[2]))
    after_instant, given = analysis.run(a, RUST)[1:], analysis.run(b, RUST)
    for x, y, t in zip(after_instant, given, tv):
        px, py = np.array(x.excess_nodes), np.array(y.excess_nodes)
        ux, uy = np.array(x.displacement), np.array(y.displacement)
        u = 1.0 - y.excess_volume[1] / given[0].excess_volume[0]
        print(f"D6 Tv = {t}: max |p(given) - p(after the instant)| = {abs(px - py).max():.2e}, "
              f"displacement {abs(ux - uy).max():.2e}; U = {u:.5f} (Terzaghi {tz.degree(t):.5f})")


def stored():
    n_kw, rise = 2.0e-3, 5.0
    m = translate.to_engine(cs.column(times=(50.0,), size=0.5, steps=100, porosity=0.4,
                                      fluid_bulk=0.4 / n_kw))
    zero = (0.0,) * m.n_points
    up = (rise,) * m.n_points
    quiet = replace(m.stages[0], edge_loads=(), pore_pressures=zero)
    sealed = replace(m, stages=(quiet, replace(quiet, pore_pressures=up)))
    p = np.array(analysis.run(sealed, RUST)[1].excess_points)
    print(f"D8 sealed: p in [{p.min():.8f}, {p.max():.8f}], exact {-rise}; without the term "
          f"{-rise / (1 + n_kw * tz.oedometric(cs.E, cs.NU)):.5f}")
    last = replace(m.stages[1], edge_loads=(), pore_pressures=up)
    got = axis(m, analysis.run(replace(m, stages=(quiet, last)), RUST)[1].excess_nodes)
    cv = tz.cv(k=cs.K, gamma_w=9.81, n=0.4, kw=0.4 / n_kw)
    s, w = np.polynomial.legendre.leggauss(40)
    tau, w = 0.5 * 50.0 * (s + 1.0), 0.5 * w
    for z in (1.0, 2.0, 5.0, 10.0):
        exact = -rise * sum(wi * tz.excess(z, cv * t / H ** 2) for wi, t in zip(w, tau))
        print(f"D8 drained, z = {z}: {got[z]:.5f}, exact {exact:.5f}")


if __name__ == "__main__":
    (initial if "d6" in sys.argv else stored)()

