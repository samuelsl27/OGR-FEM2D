# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Case 069 measured by the program (validacion/casos/069-kirsch-tension-de-campo-incierta;
spec 027, D22): the model of case 005 with T08's field and its two random
variables, calculated by ``results.calculate`` with the point estimates (A)
and with the Latin hypercube (B), and compared at every integration point on
the wall with Kirsch (``tests/_kirsch_069.py``); and the mean of A against
the calculation with the means (C). Not a test file: the runner only
collects test_*.py.

``measure()`` gives, per variant (and D, the point estimates with rho = -0.5
between the two, spec 027, D36), the worst relative error of the mean and
of the standard deviation (A, B) and of the identity (C), with the number of
points on the wall and the samples the program used.
"""
from __future__ import annotations

import json
import math
import os
import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np

import _kirsch_069 as k
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.model import model as md
from ogr_fem2d.model import ogr_file
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import statistics as rs
from ogr_fem2d.results.queries import View

ROOT = Path(__file__).resolve().parents[1] / "validacion" / "casos"
CASE = ROOT / "069-kirsch-tension-de-campo-incierta"
EXPECTED = json.loads((CASE / "esperado.json").read_text(encoding="utf-8"))


def variables() -> tuple[md.RandomVariable, ...]:
    return tuple(md.RandomVariable(v["objeto"], "", v["parametro"], v["distribucion"],
                                   v["std_dev"], v["rel_min"], v["rel_max"])
                 for v in EXPECTED["variables"])


def model(method: str = md.POINT_ESTIMATE, rho: float | None = None) -> md.Model:
    """The model of the case: its own file (the 005's with the field and the
    variables), with ``method``; with ``rho``, sigma_3 correlated with
    sigma_1 (variant D, spec 027, D36)."""
    m = ogr_file.read(CASE / "modelo.ogrfem2d")
    if rho is not None:
        v1, v3 = m.statistics.variables
        m = replace(m, statistics=replace(m.statistics, variables=(
            v1, replace(v3, correlated_with="sigma_1", correlation=rho))))
    b = next(v for v in EXPECTED["variantes"] if v.get("metodo") == md.LATIN_HYPERCUBE)
    # four processes at most, whatever the machine: the samples of case 005 take some
    # memory each, and the suite runs other files beside it (the share changes no number)
    share = max(1, int(400 / (os.cpu_count() or 4)))
    return replace(m, statistics=replace(m.statistics, method=method,
                                         samples=b["muestras"], seed=b["semilla"]),
                   solver=replace(m.solver, cpu_percent=min(share, 100)))


def built_from_005() -> md.Model:
    """The model of the case built from case 005's (what its file holds)."""
    m = ogr_file.read(ROOT / "005-kirsch-malla-general" / "modelo.ogrfem2d")
    f = EXPECTED["campo"]
    return replace(m, field=md.ConstantField(f["sigma_1"], f["sigma_3"], f["sigma_z"],
                                             f["angle"]),
                   statistics=md.Statistics(True, md.POINT_ESTIMATE, variables=variables()))


def _wall(r):
    """The integration points on the wall, r = a = 1 m (the rule of the T6
    puts one at the middle of each side, on the circle: case 005)."""
    p = r.mesh().points
    return np.flatnonzero(np.abs(np.hypot(p[:, 0], p[:, 1]) - 1.0) < 1e-9)


def _hoop_base(r, points):
    view = View(r, 0)
    s = view.tensor("stress")
    p = r.mesh().points[points]
    t = np.arctan2(p[:, 1], p[:, 0])
    n = np.stack([np.sin(t) ** 2, np.cos(t) ** 2, np.zeros_like(t),
                  -2.0 * np.sin(t) * np.cos(t)], axis=1)
    return np.einsum("pi,pi->p", n, s[points])


def measure(variant=RUST) -> dict:
    out = {}
    with tempfile.TemporaryDirectory() as d:
        d_rho = next(v for v in EXPECTED["variantes"] if v["nombre"].startswith("D"))[
            "correlacion"]
        for key, method, rho in (("A", md.POINT_ESTIMATE, None),
                                 ("B", md.LATIN_HYPERCUBE, None),
                                 ("D", md.POINT_ESTIMATE, d_rho)):
            m = model(method, rho)
            path = Path(d) / f"{key}.ogrfem2d"
            ogr_file.write(m, path)
            done = calc.calculate(m, path, variant)
            assert done.status == "complete" and done.statistics_status == "complete", done
            r = calc.open_results(path, m).results
            wall = _wall(r)
            mu, sd = rs.hoop(r, 0)
            theta = np.arctan2(r.mesh().points[wall, 1], r.mesh().points[wall, 0])
            samples = r.statistics().rows["values"]
            if key == "D":
                want = [k.moments_correlated(t, rho) for t in theta]
            elif method == md.POINT_ESTIMATE:
                want = [k.moments(t) for t in theta]
            else:
                want = [k.sample_moments(t, [tuple(row) for row in samples]) for t in theta]
            e_mean = max(abs(mu[w] / x[0] - 1.0) for w, x in zip(wall, want))
            e_std = max(abs(sd[w] / x[1] - 1.0) for w, x in zip(wall, want))
            out[key] = {"points": int(len(wall)), "samples": int(len(samples)),
                        "worst_mean": float(e_mean), "worst_std": float(e_std),
                        "values": samples.tolist()}
            if key == "A":
                base = _hoop_base(r, wall)
                out["C"] = {"worst": float(max(abs(mu[w] / b - 1.0)
                                               for w, b in zip(wall, base)))}
    return out


if __name__ == "__main__":                                  # pragma: no cover
    import pprint
    got = measure()
    for v in got.values():
        v.pop("values", None)
    pprint.pprint(got)
    print(math.sqrt(229e6), math.sqrt(61e6))
