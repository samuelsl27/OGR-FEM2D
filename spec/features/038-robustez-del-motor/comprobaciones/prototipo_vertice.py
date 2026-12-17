# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Spec 038, T1: the prototype of D2 and D3 without touching the engine.

The reference Mohr-Coulomb (engine/reference/mohr_coulomb.py) is wrapped in
memory, only inside this process:

* D2: the return to the apex with psi = 0 is accepted, as Clausen (2007,
  §5.1.3) and de Souza Neto et al. (2008, Eqs. 8.82-8.83 with c constant):
  sigma = c cot(phi) I;
* D3: at the apex the tangent of the iteration is D_Koiter / alpha
  (Clausen 2007, Eqs. 8.5 and 8.8), D_Koiter = D - a a^T / (a^T D^-1 a) with
  a = sigma_trial - sigma, in Cartesian components (xx, yy, zz, xy), and the
  rows and columns of the plane strain (or the four of axisymmetry) kept.
  alpha = inf is the engine of today (a zero tangent).

Each run is one stage (or one trial of the strength reduction) with the
reference variant in this process: converged or not, its iterations, and a
displacement to compare the solutions.

Use (from the root of the repository):
    .venv/Scripts/python spec/features/038-robustez-del-motor/comprobaciones/prototipo_vertice.py 054 d 1.0

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from ogr_fem2d.engine.reference import mohr_coulomb as mc  # noqa: E402

_ORIGINAL_RETURN = mc._return_mohr_coulomb
_ORIGINAL_UPDATE = mc.update
#: D3's alpha; math.inf leaves the zero tangent of today
ALPHA = {"value": math.inf}
#: how many points went to the apex with psi = 0 (D2's count)
COUNT = {"apex_psi0": 0, "apex": 0}


def _return_with_apex(m, trial):
    """D2: the original return, and the apex where it refuses psi = 0."""
    try:
        return _ORIGINAL_RETURN(m, trial)
    except mc.ReturnMappingError as err:
        if "psi = 0" not in str(err) or math.sin(m.phi) == 0.0 or m.viscosity:
            raise
    COUNT["apex_psi0"] += 1
    p_trial = sum(trial) / 3.0
    p = m.cohesion / math.tan(m.phi)                     # Eq. (8.81)
    return (p, p, p), "apex", ((p_trial - p) / m.bulk_modulus, 0.0)   # Eq. (8.82)


def _koiter(m, trial4, new4, axisymmetric):
    """D3: D_Koiter / alpha on (xx, yy, zz, xy) and the components kept."""
    e, nu, g = m.young, m.poisson, m.shear_modulus
    lam = e * nu / ((1.0 + nu) * (1.0 - 2.0 * nu))
    d = [[lam + (2.0 * g if i == j else 0.0) if i < 3 and j < 3 else 0.0 for j in range(4)]
         for i in range(4)]
    d[3][3] = g
    a = [t - s for t, s in zip(trial4, new4)]
    strain = [(a[0] - nu * (a[1] + a[2])) / e, (a[1] - nu * (a[0] + a[2])) / e,
              (a[2] - nu * (a[0] + a[1])) / e, a[3] / g]
    work = sum(x * y for x, y in zip(a, strain))
    scale = max(1.0, *(abs(x) for x in trial4))
    if not math.isfinite(ALPHA["value"]) or work <= 1e-12 * scale * scale / e:
        return None
    k = [[(d[i][j] - a[i] * a[j] / work) / ALPHA["value"] for j in range(4)] for i in range(4)]
    # (xx, yy, zz, xy) -> the engine's order: (xx, yy, xy) or (r, z, theta, rz)
    keep = (0, 1, 2, 3) if axisymmetric else (0, 1, 3)
    return [[k[i][j] for j in keep] for i in keep]


def _update_with_stiffness(m, stress, strain_increment, tangent=False):
    out = _ORIGINAL_UPDATE(m, stress, strain_increment, tangent)
    if out.region != "apex":
        return out
    COUNT["apex"] += 1
    if not tangent:
        return out
    axisymmetric = len(strain_increment) == 4
    inc = (mc.axisymmetric_stress_increment(m.young, m.poisson, strain_increment)
           if axisymmetric else mc.stress_increment(m.young, m.poisson, strain_increment))
    trial = [stress[0] + inc[0], stress[1] + inc[1], stress[2] + inc[2], stress[3] + inc[3]]
    k = _koiter(m, trial, list(out.stress), axisymmetric)
    return out if k is None else replace(out, tangent=k)


def patch(alpha: float) -> None:
    mc._return_mohr_coulomb = _return_with_apex
    mc.update = _update_with_stiffness
    ALPHA["value"] = alpha


def unpatch() -> None:
    mc._return_mohr_coulomb = _ORIGINAL_RETURN
    mc.update = _ORIGINAL_UPDATE


# ----------------------------------------------------------------- the runs
def case_054(variant: str, factor: float, cohesion: float = 0.0, h: float | None = None):
    """One trial of the strength reduction of case 054 with the fill's
    cohesion ``cohesion`` (kPa; the card's 0, the case's 0.1)."""
    import _cases_020 as c20
    from ogr_fem2d.engine import strength_reduction as sr
    from ogr_fem2d.engine.reference import solver
    from ogr_fem2d.model import translate
    c = c20.case(c20.SU)
    m = c20.su_054(variant, h or c["modelo"]["malla"]["h"])
    m = replace(m, materials=tuple(replace(x, cohesion=cohesion) if x.id == "fill" else x
                                   for x in m.materials))
    m = translate.mesh(m)
    engine, ins = translate.to_engine(m), translate.ssr_input(m)
    run = sr.trial(engine, ins.stage, None, factor, ins.reduce, ins.elastic, solver.REFERENCE)
    return run.row


def main(argv):
    which = argv[1]
    rows = []
    for alpha in (math.inf, 15000.0):
        for psi0 in (False, True):
            if not psi0 and math.isfinite(alpha):
                continue
            unpatch()
            if psi0:
                patch(alpha)
            COUNT.update(apex_psi0=0, apex=0)
            clock = time.perf_counter()
            if which == "054":
                row = case_054(argv[2], float(argv[3]), float(argv[4]) if len(argv) > 4 else 0.0,
                               float(argv[5]) if len(argv) > 5 else None)
            else:
                raise SystemExit(f"unknown run {which}")
            label = ("today" if not psi0 else f"D2, alpha = {alpha:g}")
            line = (f"{which} {argv[2:]} {label}: converged {row.converged}, "
                    f"reached {row.reached}, iterations {row.iterations}, "
                    f"displacement {row.displacement}, apex points {COUNT['apex']} "
                    f"(psi = 0: {COUNT['apex_psi0']}), {time.perf_counter() - clock:.0f} s"
                    + ("" if row.converged else f"; {row.failure[:160]}"))
            print(line, flush=True)
            rows.append(line)
    unpatch()
    return rows


if __name__ == "__main__":
    main(sys.argv)
