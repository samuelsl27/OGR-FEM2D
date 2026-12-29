# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The bench: the validation cases that do not run in the test suite.

    .venv/Scripts/python validacion/banco.py              # every bench case
    .venv/Scripts/python validacion/banco.py 009          # those whose name contains it
    .venv/Scripts/python validacion/banco.py --lista      # name them, run nothing
    .venv/Scripts/python validacion/banco.py --jobs 8     # every case, eight at once

With ``--jobs N`` (2026-12-05, the owner's plan for the cores) each case runs
in a process of its own, N at a time: the cases are independent, and each is
the same calculation it is alone (the engine runs in one thread), so only the
clock changes. What each case prints comes out whole when it ends, in the
order they end; the exit code is that of the whole bench.

A case says where it runs in its esperado.json: with ``"se_corre_en":
"banco"`` it is measured here, with the domain, the mesh and the settings
its studies fixed, and not in the suite, because of what it takes (minutes
to an hour; the reason is in ``"por_que_en_el_banco"``). The suite keeps
what is cheap of the same case: what its esperado.json says and that the two
variants of the engine agree on a coarse mesh (tests/test_cases_009_010_
v0018.py). The bench is run from time to time, when the engine has changed
enough, and always before a specification that touches the laws or the
solver is closed; what it prints goes to the changelog of that version.

It decides nothing the case does not say: the expected value, the
tolerances and the comparisons are read from esperado.json; a case that
fails here is a finding, and the case is not touched (validacion/README.md).
It exits with 1 if a case fails or does not converge.

Author: Samuel Sáez López
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "validacion" / "casos"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from validacion import registro                                     # noqa: E402
import _cases_model as cm                                           # noqa: E402
import _footing as ft                                               # noqa: E402
from ogr_fem2d.engine import analysis                               # noqa: E402
from ogr_fem2d.engine import model as em                            # noqa: E402
from ogr_fem2d.engine.compiled import RUST                          # noqa: E402
from ogr_fem2d.engine.reference import solver                       # noqa: E402
from ogr_fem2d.engine.reference.drucker_prager import DruckerPrager  # noqa: E402
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb     # noqa: E402
from ogr_fem2d.model import ogr_file, translate                     # noqa: E402

#: The word of esperado.json for a case measured here.
BENCH = "banco"
ANALYSES = {"deformacion_plana": em.PLANE_STRAIN, "axisimetria": em.AXISYMMETRIC}
#: The matches of Drucker-Prager by their name in the cases.
FITS = {"deformacion_plana": "plane_strain", "exterior": "outer", "interior": "inner"}


@dataclass(frozen=True)
class Check:
    """One comparison of a case: what was measured, its limit and whether
    it is met."""
    name: str
    value: float
    limit: float
    met: bool
    text: str


def bench_cases() -> dict[str, dict]:
    """The cases that say they are measured here, by folder name."""
    out = {}
    for path in sorted(CASES.glob("*/esperado.json")):
        case = json.loads(path.read_text(encoding="utf-8"))
        if case.get("se_corre_en") == BENCH:
            out[path.parent.name] = case
    return out


def study_settings(case: dict) -> dict:
    """The stage settings of the case's studies (``fases_de_los_estudios``)."""
    s = case["modelo"]["fases_de_los_estudios"]
    ls = s["busqueda_lineal"]
    return dict(tolerance=s["tolerancia"], max_iterations=s["iteraciones_max"], steps=s["escalones"],
                max_cuts=s["particiones_max"],
                line_search=solver.LineSearch(ls["beta_ls"], ls["amp"], ls["eta_max"], ls["eta_min"],
                                              ls["busquedas"]))


def case_mesh(case: dict) -> tuple[float, float, float, float]:
    """(W, D, h0, growth) of the case: what its studies fixed."""
    g, m = case["modelo"]["geometria"], case["modelo"]["malla"]
    values = (g["W"], g["D"], m["h0"], m["crecimiento"])
    if any(v is None for v in values):
        raise ValueError(f"{case['id']}: its domain or its mesh is not fixed yet")
    return values


def footing_law(case: dict, variant: dict, fit: str | None = None):
    """The law of a variant of a footing case: its ``ley`` on the case's
    material; ``fit`` replaces the match of a Drucker-Prager variant."""
    m, law = case["modelo"]["material"], variant["ley"]
    phi, psi = math.radians(law["phi"]), math.radians(law["psi"])
    if law["ley"] == "mohr_coulomb":
        return MohrCoulomb(m["E"], m["nu"], m["c"], phi, psi)
    if law["ley"] == "drucker_prager":
        return DruckerPrager(m["E"], m["nu"], m["c"], phi, psi, fit or FITS[law["ajuste"]])
    raise ValueError(f"{case['id']}: no law {law['ley']!r} in the bench")


def footing_curve(case: dict, law, mesh=None, factors=None, say=None):
    """The rigid smooth footing of ``case`` with ``law``: the mean pressure
    after each settlement f delta_e, and the failure that stopped it (None
    if every stage converged). ``mesh`` (W, D, h0, growth) and ``factors``
    default to the case's; a test gives cheaper ones."""
    kind = ANALYSES[case["modelo"]["analisis"]]
    material = case["modelo"]["material"]
    p_lim = case["valor_esperado"]["valor"]
    factors = list(case["variantes"][0]["asientos"]["f"] if factors is None else factors)
    # the element of the case: six-node triangles, or the Q8 of spec 021
    npe = {"Q8": 8}.get(case["modelo"].get("malla", {}).get("elemento"), 6)
    grid = ft.mesh_for(*(case_mesh(case) if mesh is None else mesh), npe)
    delta_e = ft.elastic_settlement(grid, RUST, p_lim, material["E"], material["nu"], kind)
    model = ft.rigid(grid, [f * delta_e for f in factors], study_settings(case), law, kind)
    pressures, failure, t0 = [], None, time.perf_counter()
    try:
        for f, outcome in zip(factors, analysis.stages(model, RUST)):
            pressures.append(ft.pressure(grid, outcome, kind))
            if say is not None:
                say(f"    {f:6.2f} delta_e  P/P_lim = {pressures[-1] / p_lim:.6f}  "
                    f"({time.perf_counter() - t0:.0f} s, {outcome.cuts} particiones)")
    except solver.INCREMENT_FAILURES as err:
        failure = (f"no converge en {factors[len(pressures)]:g} delta_e: llega a {err.reached:.4f} "
                   f"de la fase ({type(err).__name__})")
    return pressures, failure


def _tolerance(variant: dict, magnitude: str) -> float:
    return next(c["tolerancia_relativa"] for c in variant["comparaciones"] if c["magnitud"] == magnitude)


def plateau_checks(case: dict, variant: dict, pressures: list[float], failure: str | None) -> list[Check]:
    """P_lim and the plateau of a variant, as its ``comparaciones`` say: the
    last pressure against the expected value, and the last two against each
    other. A curve that stopped short meets neither."""
    p_lim, name = case["valor_esperado"]["valor"], variant["nombre"]
    tol, flat = _tolerance(variant, "P_lim"), _tolerance(variant, "meseta")
    if failure is not None or len(pressures) < 2:
        return [Check(f"{name}: P_lim", math.nan, tol, False, failure or "sin curva")]
    error = pressures[-1] / p_lim - 1.0
    plateau = abs(pressures[-1] - pressures[-2]) / pressures[-1]
    return [Check(f"{name}: P_lim", error, tol, abs(error) <= tol,
                  f"error {100 * error:+.3f} % (tolerancia {100 * tol:g} %)"),
            Check(f"{name}: meseta", plateau, flat, plateau <= flat,
                  f"{100 * plateau:.3f} % (hasta {100 * flat:g} %)")]


def fit_checks(pressures_by_fit: dict[str, tuple[list[float], str | None]]) -> list[Check]:
    """The three matches of Drucker-Prager on the same mesh (case 009,
    «ajustes»): the outer and the inner cone give loads different from that
    of the plane-strain match, and above it."""
    base, failure = pressures_by_fit["plane_strain"]
    out = []
    for fit in ("outer", "inner"):
        curve, stopped = pressures_by_fit[fit]
        if failure is not None or not base or not curve:
            out.append(Check(f"drucker_prager: {fit}", math.nan, 0.0, False, failure or stopped or "sin curva"))
            continue
        # a cone that stops short is compared where it stopped: its load is
        # already above the plane-strain one there, or it is not
        ratio = curve[-1] / base[len(curve) - 1]
        out.append(Check(f"drucker_prager: {fit}", ratio, 1.0, ratio > 1.0,
                         f"{ratio:.3f} veces la del ajuste de deformacion plana"
                         + (f" ({stopped})" if stopped else "")))
    return out


def run_footing(case: dict, mesh=None, factors=None, say=print) -> list[Check]:
    """A footing case (009, 010): every variant with its comparisons."""
    checks = []
    for variant in case["variantes"]:
        say(f"  variante {variant['nombre']}")
        curve = footing_curve(case, footing_law(case, variant), mesh, factors, say)
        checks += plateau_checks(case, variant, *curve)
        if variant["ley"]["ley"] == "drucker_prager":
            by_fit = {"plane_strain": curve}
            for fit in ("outer", "inner"):
                say(f"  variante {variant['nombre']}, ajuste {fit}")
                by_fit[fit] = footing_curve(case, footing_law(case, variant, fit), mesh, factors, say)
            checks += fit_checks(by_fit)
    return checks


def model_curve(case: dict, model=None, stages=None, say=None):
    """A footing measured through its model (cases 013 to 015): the
    ``modelo.ogrfem2d`` of the case, with its mesh, translated to the
    engine's input and solved stage by stage; the mean pressure under the
    footing after each settlement f delta, and the failure that stopped it
    (None if every stage converged). ``model`` and ``stages`` are for a
    test: another model of the same case, and only its first stages."""
    m = ogr_file.read(CASES / case["id"] / case["modelo"]["archivo"]) if model is None else model
    engine = translate.to_engine(m)
    if stages is not None:
        engine = replace(engine, stages=engine.stages[:stages])
    p_lim, factors = case["valor_esperado"]["valor"], case["modelo"]["zapata"]["f"]
    nodes = cm.footing_nodes(m)
    pressures, failure, t0 = [], None, time.perf_counter()
    try:
        for f, outcome in zip(factors, analysis.stages(engine, RUST)):
            pressures.append(cm.footing_pressure(m, outcome, nodes))
            if say is not None:
                say(f"    {f:6.2f} delta  P/P_lim = {pressures[-1] / p_lim:.6f}  "
                    f"({time.perf_counter() - t0:.0f} s, {outcome.cuts} particiones)")
    except solver.INCREMENT_FAILURES as err:
        failure = (f"no converge en {factors[len(pressures)]:g} delta: llega a {err.reached:.4f} "
                   f"de la fase ({type(err).__name__})")
    return pressures, failure


def run_model_footing(case: dict, model=None, stages=None, say=print) -> list[Check]:
    """A footing case through its model (013, 014, 015): its two
    comparisons, the load of the last stage and the plateau."""
    say("  por el modelo")
    curve = model_curve(case, model, stages, say)
    return plateau_checks(case, {"nombre": "modelo", "comparaciones": case["comparaciones"]}, *curve)


# ------------------------------------------------ the strength reduction (016 to 023)

def ssr_reduction(m, say=None):
    """The strength reduction of a case's model (spec 009): translated to
    the engine's input as the program does it (``translate.ssr_input``: its
    stage, its settings, its materials and areas, its processes, from the
    model's share of the processor) and run with the Rust engine; ``say``
    hears every trial as it ends."""
    from ogr_fem2d.engine import strength_reduction as sr
    engine, ins = translate.to_engine(m), translate.ssr_input(m)

    def heard(run):
        row = run.row
        say(f"    F = {row.factor:.6g}: {'converge' if row.converged else 'no converge'} "
            f"({row.iterations} it, {run.seconds:.0f} s)"
            + ("" if row.converged else f" {row.failure.split(':')[0]}"))
    return sr.run(engine, ins.stage, ins.settings, ins.reduce, ins.elastic, RUST,
                  workers=ins.workers, progress=heard if say is not None else None)


def _comparison(case: dict, magnitude: str) -> dict | None:
    return next((c for c in case["comparaciones"] if c["magnitud"] == magnitude), None)


def ssr_checks(case: dict, variant: dict | None, result) -> list[Check]:
    """The comparisons of a case of the strength reduction for one variant
    (None: the case has none) on the search's ``result``: the final
    interval, both ends, within the tolerance of the expected F (D16), and
    the reason the search stopped. An interval with an end missing meets
    nothing."""
    name = "" if variant is None else f"{variant['id']}: "
    want = case["valor_esperado"]["valor"] if variant is None else variant["F"]
    tol = _comparison(case, "F")["tolerancia_relativa"]
    lo, hi = result.interval
    if lo is None or hi is None:
        checks = [Check(f"{name}F", math.nan, tol, False,
                        f"sin intervalo: [{lo}, {hi}] ({result.reason})")]
    else:
        errors = [x / want - 1.0 for x in (lo, hi)]
        worst = max(errors, key=abs)
        # a variant the owner accepted past the tolerance (its «aceptado»): it
        # passes up to its accepted error, not more; the tolerance stays
        accepted = (variant or {}).get("aceptado")
        bound = max(tol, accepted["error_maximo"]) if accepted else tol
        note = (f", aceptado por la propietaria hasta {100 * bound:g} % ({accepted['fecha']})"
                if accepted else "")
        checks = [Check(f"{name}F", worst, bound, all(abs(e) <= bound for e in errors),
                        f"[{lo:.6g}, {hi:.6g}] frente a {want:.6g}: errores "
                        + ", ".join(f"{100 * e:+.3f} %" for e in errors)
                        + f" (tolerancia {100 * tol:g} %{note})")]
    reason = _comparison(case, "razon")
    if reason is not None:
        checks.append(Check(f"{name}razon", math.nan, math.nan, result.reason == reason["valor"],
                            f"{result.reason} (se pide {reason['valor']})"))
    return checks


def identity_checks(case: dict, factors: dict[str, float]) -> list[Check]:
    """The identity F q of case 016 (its comparison «F q»): with phi = 0
    the critical factor of each variant times its pressure is the same."""
    identity = _comparison(case, "F q")
    if identity is None:
        return []
    products = {v["id"]: factors[v["id"]] * v["q"] for v in case["variantes"]
                if factors.get(v["id"]) is not None}
    tol = identity["tolerancia_relativa"]
    if len(products) < len(case["variantes"]):
        return [Check("F q", math.nan, tol, False, "falta el factor de una variante")]
    values = list(products.values())
    spread = max(values) / min(values) - 1.0
    return [Check("F q", spread, tol, spread <= tol,
                  ", ".join(f"{k}: {p:.6g}" for k, p in products.items())
                  + f": separacion {100 * spread:.3f} % (hasta {100 * tol:g} %)")]


def run_ssr_case(case: dict, models=None, say=print) -> list[Check]:
    """A case of the strength reduction (016 to 023) through its files (one
    per variant, or the case's): each search with its comparisons, and the
    identities between the variants when the case asks for them (016: F q;
    022: the same interval). ``models``
    (for a test): the model of each variant (key None: the case's) in place
    of its file."""
    variants = case.get("variantes") or [None]
    checks, factors, intervals = [], {}, {}
    for variant in variants:
        key = None if variant is None else variant["id"]
        if models is not None:
            m = models[key]
        else:
            m = ogr_file.read(CASES / case["id"] / (case["modelo"]["archivo"] if variant is None
                                                    else variant["archivo"]))
        if variant is not None:
            say(f"  variante {key}")
        red = ssr_reduction(m, say)
        res = red.result
        say(f"    {len(res.trials)} pruebas ({res.computed} calculadas en {res.batches} tandas, "
            f"{red.workers} procesos de {red.asked})")
        checks += ssr_checks(case, variant, res)
        factors[key] = res.factor
        intervals[key] = tuple(res.interval)
        for line in noted(case, res, key):
            say(line)
    checks += identity_checks(case, factors)
    checks += variant_identity_checks(case, intervals)
    checks += quotient_checks(case, factors)
    checks += monotony_checks(case, factors)
    return checks


def quotient_checks(case: dict, factors: dict) -> list[Check]:
    """The quotients of case 055 (spec 020, its comparison «cociente»): the
    factor of the power curve over that of Mohr-Coulomb of each example,
    against the source's, within its tolerance."""
    c = _comparison(case, "cociente")
    if c is None:
        return []
    out, tol = [], c["tolerancia_relativa"]
    by_example: dict = {}
    for v in case["variantes"]:
        by_example.setdefault(v["ejemplo"], {})[v["ley"]] = v
    for example, pair in sorted(by_example.items()):
        pc, mc = pair["power_curve"], pair["mohr_coulomb"]
        got_pc, got_mc = factors.get(pc["id"]), factors.get(mc["id"])
        want = pc["F"] / mc["F"]
        if got_pc is None or got_mc is None:
            out.append(Check(f"cociente ej. {example}", math.nan, tol, False, "falta un factor"))
            continue
        q = got_pc / got_mc
        e = q / want - 1.0
        out.append(Check(f"cociente ej. {example}", e, tol, abs(e) <= tol,
                         f"{q:.4f} frente a {want:.4f} ({100 * e:+.2f} %, tolerancia "
                         f"{100 * tol:g} %)"))
    return out


def monotony_checks(case: dict, factors: dict) -> list[Check]:
    """The identity of case 054 (spec 020, its comparison «monotonia»): the
    factor grows with the rate of the cohesion with depth."""
    if _comparison(case, "monotonia") is None:
        return []
    ordered = [factors.get(v["id"]) for v in sorted(case["variantes"], key=lambda v: v["cz"])]
    ok = None not in ordered and all(a < b for a, b in zip(ordered, ordered[1:]))
    return [Check("monotonia", math.nan, math.nan, ok,
                  ", ".join("-" if f is None else f"{f:.4g}" for f in ordered)
                  + (": crece con cz" if ok else ": no crece (regla 6)"))]


def variant_identity_checks(case: dict, intervals: dict) -> list[Check]:
    """The identity of the variants of case 022 (its comparison
    «identidad_variantes»; spec 010, D16, identity 3): the height of the
    water over the slope does not change the effective stresses, so every
    variant gives the same final interval of the search."""
    if _comparison(case, "identidad_variantes") is None:
        return []
    found = {k: v for k, v in intervals.items() if None not in v}
    same = len(found) == len(case["variantes"]) and len(set(found.values())) == 1
    return [Check("identidad_variantes", math.nan, math.nan, same,
                  "; ".join(f"{k}: [{v[0]}, {v[1]}]" for k, v in intervals.items())
                  + (": el mismo intervalo" if same else ": difieren (regla 6)"))]


def noted(case: dict, result, variant: str | None = None) -> list[str]:
    """What a case compares without a criterion, said and not judged: the
    factor of OGR Slip2D on the same model («F_slip2d»: 020 to 023; in
    022 one set of values per variant; in 056 one per model, of which the
    case solves «modelo_del_caso»), the difference of the critical
    factor from each; and in 023 its quotient with the factor of its dry
    twin, 021 («cociente_con_el_021»), beside that of the publication and
    that of OGR Slip2D."""
    out = []
    for c in case["comparaciones"]:
        values = c.get("valores")
        if result.factor is None or not values:
            continue
        if c["magnitud"] == "cociente_con_el_021":
            q = result.factor / values["F_021"]
            out.append(f"    sin criterio: F / F_021 = {q:.4f} (F_021 = {values['F_021']:g}, su "
                       f"malla); publicado {values['publicado']:.4f}, OGR Slip2D "
                       f"{values['slip2d']:.4f}")
            continue
        if c["magnitud"] != "F_slip2d":
            continue
        if variant is not None and isinstance(values.get(variant), dict):
            values = values[variant]
        elif "modelo_del_caso" in c:             # 056: the others are not the model solved
            values = values[c["modelo_del_caso"]]
        for method, value in values.items():
            out.append(f"    sin criterio: F frente a {c['magnitud']} {method} = {value:g} "
                       f"({c.get('version', '')}): {100 * (result.factor / value - 1.0):+.2f} %")
    return out


#: What measures each bench case. A case that says it runs here and has no
#: entry is an error (the suite checks it: tests/test_bench_v0020.py).
RUNNERS = {
    "009-prandtl-zapata-c-phi": run_footing,
    "010-zapata-circular-cox": run_footing,
    "013-prandtl-zapata-tresca-malla-general": run_model_footing,
    "014-prandtl-zapata-c-phi-malla-general": run_model_footing,
    "015-zapata-circular-malla-general": run_model_footing,
    "016-prandtl-presion-tresca-ssr": run_ssr_case,
    "017-prandtl-presion-c-phi-ssr": run_ssr_case,
    "018-talud-arcilla-griffiths-lane-ssr": run_ssr_case,
    "019-talud-c-phi-griffiths-lane-ssr": run_ssr_case,
    "020-acads-1a-ssr": run_ssr_case,
    "021-arai-tagyo-ej1-ssr": run_ssr_case,
    "022-talud-sumergido-ssr": run_ssr_case,
    "023-arai-tagyo-ej3-ssr": run_ssr_case,
    # spec 021 (T15): the footings with eight-node quadrilaterals
    "059-prandtl-zapata-tresca-q8": run_footing,
    "060-zapata-circular-cox-q8": run_footing,
    # spec 020 (T11 to T13)
    "053-talud-sismico-loukidis": run_ssr_case,
    "054-terraplen-su-variable": run_ssr_case,
    "055-talud-curva-potencial-baker": run_ssr_case,
    "056-talud-grieta-acads-1b": run_ssr_case,
}


def _command(name: str) -> list[str]:
    """How a case is run in a process of its own: this script, for that case
    alone (``--uno``, the exact name)."""
    return [sys.executable, str(Path(__file__).resolve()), "--uno", name]


def run_in_processes(names: list[str], jobs: int, command=_command, say=print) -> list[str]:
    """Run each case of ``names`` in a process of its own, ``jobs`` at a
    time (``command(name)`` is its command line); say what each printed, whole,
    when it ends. The names of those that ended with a code other than 0.

    Each process writes to a file and not to a pipe: a case prints for an
    hour, and a pipe nobody reads while it runs would fill and stop it."""
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    pending, running, failed = list(names), {}, []
    with tempfile.TemporaryDirectory(prefix="ogr_banco_") as folder:
        while pending or running:
            while pending and len(running) < jobs:
                name = pending.pop(0)
                log = Path(folder) / f"{len(running)}_{time.perf_counter_ns()}.txt"
                out = open(log, "w", encoding="utf-8")
                running[name] = (subprocess.Popen(command(name), stdout=out,
                                                  stderr=subprocess.STDOUT, env=env), out, log)
            for name, (proc, out, log) in list(running.items()):
                if proc.poll() is None:
                    continue
                out.close()
                say(log.read_text(encoding="utf-8", errors="replace").rstrip())
                if proc.returncode != 0:
                    failed.append(name)
                del running[name]
            if running:
                time.sleep(0.2)
    return failed


def main(argv=None, record: bool = False) -> int:
    """The bench. ``record``: write what each case measured in the version's
    record (``validacion/registro.py``, when ``OGR_FEM2D_REGISTRO`` is set); only
    the program does, never a test that calls this with runners of its own
    (spec 032, found in the run of v0.0.149: the fakes of test_bench_v0020
    wrote 19 false verdicts)."""
    parser = argparse.ArgumentParser(description="The validation cases that do not run in the suite.")
    parser.add_argument("filtro", nargs="*", help="run the cases whose name contains any of these")
    parser.add_argument("--lista", action="store_true", help="name the bench cases and run nothing")
    parser.add_argument("--jobs", type=int, default=1,
                        help="run the cases in this many processes at once (1: one after another, here)")
    parser.add_argument("--uno", help=argparse.SUPPRESS)        # one case by its exact name
    args = parser.parse_args(argv)
    if args.jobs < 1:
        print(f"--jobs toma un numero de procesos, 1 o mas; no {args.jobs}")
        return 2
    cases = {name: case for name, case in bench_cases().items()
             if (name == args.uno if args.uno is not None else
                 not args.filtro or any(f in name for f in args.filtro))}
    if args.lista:
        for name, case in cases.items():
            print(f"{name}: {case.get('por_que_en_el_banco', '')}")
        return 0
    if not cases:
        print("ningun caso del banco con ese filtro")
        return 1
    if args.jobs > 1 and len(cases) > 1:
        t0 = time.perf_counter()
        failed = run_in_processes(list(cases), args.jobs)
        print(f"banco: {len(cases) - len(failed)} de {len(cases)} casos cumplen"
              + (f"; NO CUMPLEN: {', '.join(failed)}" if failed else "")
              + f" ({args.jobs} procesos, {time.perf_counter() - t0:.0f} s)")
        return 1 if failed else 0
    failed = []
    for name, case in cases.items():
        print(f"{name}", flush=True)
        t0 = time.perf_counter()
        checks = RUNNERS[name](case, say=lambda text: print(text, flush=True))
        for check in checks:
            print(f"  {'CUMPLE' if check.met else 'NO CUMPLE'}  {check.name}: {check.text}")
        print(f"  {time.perf_counter() - t0:.0f} s", flush=True)
        if not all(check.met for check in checks):
            failed.append(name)
        # spec 032 (D9): what the case measured, in the version's record
        if record:
            registro.anota(name, "validacion/banco.py",
                           registro.CUMPLE if all(c.met for c in checks) else registro.NO_CUMPLE,
                           "", [{"comprobacion": c.name, "valor": c.value, "limite": c.limit,
                                 "cumple": c.met, "texto": c.text} for c in checks])
    print(f"banco: {len(cases) - len(failed)} de {len(cases)} casos cumplen"
          + (f"; NO CUMPLEN: {', '.join(failed)}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(record=True))
