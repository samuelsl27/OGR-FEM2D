# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The study of the program's default solver settings (spec 007, T7; D1, D3),
by the protocol of validacion/casos/008-prandtl-zapata-tresca/esperado.json
("estudios" / "valores_por_defecto"), written before the first measure.

    .venv/Scripts/python spec/completed/007-convergencia-y-colapso/comprobaciones/estudio_defectos.py <part> <W> <D> <h0> <k>

<part>: "tolerance", "steps" <tolerance>, "cuts" <tolerance> <steps-candidate>;
or "run" <tolerance> <steps-candidate or "-"> <cuts or "-"> [<max iterations>],
one run whose raw numbers go to stdout as one JSON line (to run the sweeps
in parallel), and "compare" <files of JSON lines>, the criteria of the
protocol on them. The max iterations, if given, replace the 25 of the
studies (the amendment of 2026-11-29: 50).
The mesh of case 008, (W, D, h0, g = 1.5^(1/2^k)), is the one its T6 study
chose. Case 002 with its own meshes and steps (psi = 0 on 8 x 32, psi = 30 on
16 x 64). The other settings, those of the studies of case 008 (with the
line search of its amendment).

What each run measures:

* case 008 (a): P_lim = P(32 delta_e) over (2 + pi) c, or the stage where it
  failed;
* case 008 (b): which stages of 0.4, 0.8, 0.9, 0.95 and 1.05 (2 + pi) c
  converge, and the load factor the failed one reached;
* case 002: u_r at every node of the hole, inward, for each dilatancy;
* the iterations, cuts and searches of all of it.
"""
from __future__ import annotations

import json
import math
import sys
import time
from dataclasses import replace
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(_ROOT), str(_ROOT / "tests")]

import _footing as ft  # noqa: E402
import _hole  # noqa: E402
from ogr_fem2d.engine import analysis  # noqa: E402
from ogr_fem2d.engine.compiled import RUST  # noqa: E402
from ogr_fem2d.engine.reference import mohr_coulomb as mc  # noqa: E402
from ogr_fem2d.engine.reference import solver  # noqa: E402

CASES = _ROOT / "validacion" / "casos"
E008 = json.loads((CASES / "008-prandtl-zapata-tresca" / "esperado.json").read_text(encoding="utf-8"))
E002 = json.loads((CASES / "002-salencon-hueco-mohr-coulomb" / "esperado.json").read_text(encoding="utf-8"))
F = E008["variantes"][0]["asientos"]["f"]
Q = E008["variantes"][1]["fases"]["q_sobre_P"]
BASE = dict(ft.STUDY)             # the settings of the studies (esperado.json)

#: the candidates of the steps (esperado.json): equal, and Crisfield's (9.40)
STEPS = {"iguales 5": dict(steps=5), "iguales 10": dict(steps=10), "iguales 20": dict(steps=20),
         "auto (3, 0.1, 0.5)": dict(automatic=solver.Automatic(3, 0.1, 0.5)),
         "auto (3, 0.05, 0.25)": dict(automatic=solver.Automatic(3, 0.05, 0.25)),
         "iguales 40": dict(steps=40)}


def _count(outcomes):
    incs = [i for o in outcomes for i in o.increments]
    return (sum(i.iterations for i in incs), sum(o.cuts for o in outcomes),
            sum(i.searches for i in incs), max((i.iterations for i in incs), default=0))


def footing_a(mesh, de, settings):
    out, err = ft.stages(ft.rigid(mesh, [f * de for f in F], settings), RUST)
    p = ft.pressure(mesh, out[-1]) / ft.P_LIM if len(out) == len(F) else None
    return p, len(out), err, _count(out)


def footing_b(mesh, settings):
    out, err = ft.stages(ft.flexible(mesh, [q * ft.P_LIM for q in Q], settings), RUST)
    return len(out), (None if err is None else err.reached), type(err).__name__ if err else "", _count(out)


def case_002(settings):
    """u_r(a) at each hole node, for psi = 0 and 30, with the case's steps
    unless ``settings`` says otherwise (its tolerance and the rest)."""
    model = E002["modelo"]
    out = {}
    counts = [0, 0, 0, 0]
    for variant in E002["variantes"]:
        spec = variant["malla"]
        material = mc.MohrCoulomb(model["material"]["E"], model["material"]["nu"],
                                  model["material"]["c"], math.radians(model["material"]["phi"]),
                                  math.radians(variant["psi"]))
        mesh, m = _hole.model(model["geometria"]["b"], spec["n_radial"], spec["n_theta"],
                              spec["crecimiento"], material)
        s = dict(settings)
        kw = {k: s.pop(k) for k in ("factors", "automatic", "line_search") if k in s}
        steps = s.pop("steps", model["fase"]["escalones"])
        try:
            r = solver.solve_stage(m, [_hole.FIELD] * (3 * len(mesh.elements)),
                                   [0.0] * (2 * len(mesh.nodes)), steps, s["tolerance"],
                                   s["max_iterations"], s["max_cuts"], RUST, **kw)
        except solver.INCREMENT_FAILURES as err:
            out[variant["psi"]] = f"FAILED {type(err).__name__} at {err.reached}"
            continue
        out[variant["psi"]] = [_hole.radial_inward(mesh, r, n) for n in mesh.hole]
        incs = r.increments
        counts[0] += sum(i.iterations for i in incs)
        counts[1] += r.cuts
        counts[2] += sum(i.searches for i in incs)
        counts[3] = max(counts[3], max(i.iterations for i in incs))
    return out, tuple(counts)


def gap(u, ref):
    """the largest |u - ref| over the hole, relative to ref's largest."""
    if isinstance(u, str) or isinstance(ref, str):
        return float("nan")
    return max(abs(a - b) for a, b in zip(u, ref)) / max(abs(b) for b in ref)


def run_all(mesh, de, settings):
    t = time.perf_counter()
    a = footing_a(mesh, de, settings)
    b = footing_b(mesh, settings)
    c = case_002(settings)
    return a, b, c, time.perf_counter() - t


def report(label, a, b, c, seconds):
    p, done_a, err_a, ca = a
    n_b, reached, err_b, cb = b
    u, c2 = c
    print(f"{label}: (a) {'P_lim/P = %.5f' % p if p else 'FAILED at stage %d (%s)' % (done_a, type(err_a).__name__)}"
          f" | (b) {n_b} of 5 stages, the failed one reached {reached} {err_b}"
          f" | 002: {', '.join(f'psi {k}: ' + ('ok' if not isinstance(v, str) else v) for k, v in u.items())}"
          f" | iterations {ca[0] + cb[0] + c2[0]}, cuts {ca[1] + cb[1] + c2[1]},"
          f" searches {ca[2] + cb[2] + c2[2]}, most in an increment {max(ca[3], cb[3], c2[3])}"
          f" ({seconds:.0f} s)", flush=True)


def _raw(label, a, b, c, seconds):
    p, done_a, err_a, ca = a
    n_b, reached, err_b, cb = b
    u, c2 = c
    return {"label": label, "P": p, "a_done": done_a, "a_error": type(err_a).__name__ if err_a else "",
            "b_done": n_b, "b_reached": reached, "b_error": err_b, "u": {str(k): v for k, v in u.items()},
            "iterations": ca[0] + cb[0] + c2[0], "cuts": ca[1] + cb[1] + c2[1],
            "searches": ca[2] + cb[2] + c2[2], "most": max(ca[3], cb[3], c2[3]),
            "iterations_by_part": [ca[0], cb[0], c2[0]], "seconds": seconds}


def compare(paths):
    runs = [json.loads(line) for p in paths for line in Path(p).read_text(encoding="utf-8").splitlines()
            if line.startswith("{")]
    by = {r["label"]: r for r in runs}
    for r in runs:
        print(f"{r['label']}: P {r['P']}, a {r['a_done']} {r['a_error']}, b {r['b_done']} of 5 "
              f"(reached {r['b_reached']} {r['b_error']}), 002 "
              f"{ {k: ('ok' if not isinstance(v, str) else v) for k, v in r['u'].items()} }, "
              f"iterations {r['iterations']} {r['iterations_by_part']}, cuts {r['cuts']}, "
              f"searches {r['searches']}, most {r['most']} ({r['seconds']:.0f} s)")
    for ref_label in ("tol 1e-10", "iguales 40"):
        ref = by.get(ref_label)
        if ref is None:
            continue
        print(f"against {ref_label}:")
        for r in runs:
            if r is ref or (ref_label == "tol 1e-10") != r["label"].startswith("tol"):
                continue
            pg = abs(r["P"] / ref["P"] - 1) if r["P"] and ref["P"] else float("nan")
            g0 = gap(r["u"].get("0.0"), ref["u"].get("0.0"))
            g30 = gap(r["u"].get("30.0"), ref["u"].get("30.0"))
            print(f"    {r['label']}: P_lim gap {pg:.2e}, 002 gaps psi 0 {g0:.2e}, psi 30 {g30:.2e}")


def main(part, w, d, h0, k, extra):
    if part == "compare":
        compare(extra)
        return
    mesh = ft.mesh_for(w, d, h0, 1.5 ** (1.0 / 2 ** k))
    de = ft.elastic_settlement(mesh, RUST)
    print(f"case 008 mesh: W = D = {w:g}, h0 = {h0:g}, k = {k}; {len(mesh.elements)} T6", flush=True)
    if part == "run":
        tol, name, cuts = float(extra[0]), extra[1], extra[2]
        settings = dict(BASE, tolerance=tol)
        if name != "-":
            settings.pop("steps")
            settings.update(STEPS[name])
        if cuts != "-":
            settings["max_cuts"] = int(cuts)
        label = (f"tol {tol:g}" if name == "-" and cuts == "-" else
                 name if cuts == "-" else f"{name}, {cuts} cuts")
        if len(extra) > 3:
            settings["max_iterations"] = int(extra[3])
            label += f", {extra[3]} its"
        print(json.dumps(_raw(label, *run_all(mesh, de, settings))), flush=True)
    elif part == "tolerance":
        ref = run_all(mesh, de, BASE)
        report("tol 1e-10 (reference)", *ref)
        p_ref, u_ref = ref[0][0], ref[2][0]
        for tol in (1e-3, 1e-4, 1e-5, 1e-6, 1e-7, 1e-8, 1e-9):
            res = run_all(mesh, de, dict(BASE, tolerance=tol))
            report(f"tol {tol:g}", *res)
            p = res[0][0]
            print(f"    (i) b: {res[1][0]} stages converged (4 wanted, then 1.05 failing)"
                  f" | (ii) P_lim gap {abs(p / p_ref - 1) if p else float('nan'):.2e},"
                  f" 002 gaps psi 0: {gap(res[2][0].get(0.0), u_ref.get(0.0)):.2e},"
                  f" psi 30: {gap(res[2][0].get(30.0), u_ref.get(30.0)):.2e}", flush=True)
    elif part == "steps":
        tol = float(extra[0])
        results = {}
        for name in ("iguales 40",) + tuple(n for n in STEPS if n != "iguales 40"):
            res = run_all(mesh, de, dict(BASE, tolerance=tol, **STEPS[name]))
            report(name, *res)
            results[name] = res
        ref = results["iguales 40"]
        for name, res in results.items():
            p = res[0][0]
            print(f"    {name}: P_lim gap {abs(p / ref[0][0] - 1) if p else float('nan'):.2e},"
                  f" 002 gaps psi 0: {gap(res[2][0].get(0.0), ref[2][0].get(0.0)):.2e},"
                  f" psi 30: {gap(res[2][0].get(30.0), ref[2][0].get(30.0)):.2e}", flush=True)
    elif part == "cuts":
        tol, name = float(extra[0]), extra[1]
        for cuts in (4, 8, 16):
            res = run_all(mesh, de, dict(BASE, tolerance=tol, max_cuts=cuts, **STEPS[name]))
            report(f"{name}, {cuts} cuts", *res)


if __name__ == "__main__":
    if sys.argv[1] == "compare":
        main("compare", 0, 0, 0, 0, sys.argv[2:])
    else:
        main(sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]),
             int(sys.argv[5]), sys.argv[6:])
