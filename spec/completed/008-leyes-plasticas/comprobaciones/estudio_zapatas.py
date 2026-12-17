# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Los estudios de dominio y de malla de los casos 009 y 010 (spec 008, T8),
con el protocolo de su esperado.json, escrito antes de medir (T7).

    python estudio_zapatas.py <caso: 009 | 010> <W> <D> <h0> <g> [--psi GRADOS] [--ley mc|dp] [--ajuste ...]

Resuelve la zapata rígida y lisa con los asientos del caso (f · δ_e) y los
ajustes de los estudios (esperado.json, «fases_de_los_estudios»), con la
variante de Rust, e imprime por fase el asiento, la presión media, su
cociente con la P_lim esperada y lo que tardó; al final el error de P_lim, la
meseta y, si una fase no converge, hasta dónde llegó. No es un test.
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import _footing as ft                                     # noqa: E402
from ogr_fem2d.engine import analysis                     # noqa: E402
from ogr_fem2d.engine import model as em                  # noqa: E402
from ogr_fem2d.engine.compiled import RUST                # noqa: E402
from ogr_fem2d.engine.reference import mohr_coulomb as mc  # noqa: E402
from ogr_fem2d.engine.reference import solver             # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("caso", choices=["009", "010"])
parser.add_argument("W", type=float)
parser.add_argument("D", type=float)
parser.add_argument("h0", type=float)
parser.add_argument("g", type=float)
parser.add_argument("--psi", type=float, default=None, help="dilatancia en grados (por defecto, asociado)")
parser.add_argument("--ley", default="mc", choices=["mc", "dp"])
parser.add_argument("--ajuste", default="plane_strain")
args = parser.parse_args()

folder = {"009": "009-prandtl-zapata-c-phi", "010": "010-zapata-circular-cox"}[args.caso]
case = json.loads((ROOT / "validacion" / "casos" / folder / "esperado.json").read_text("utf-8"))
kind = em.AXISYMMETRIC if args.caso == "010" else em.PLANE_STRAIN
m = case["modelo"]["material"]
phi = math.radians(20.0)
psi = phi if args.psi is None else math.radians(args.psi)
if args.ley == "mc":
    law = mc.MohrCoulomb(m["E"], m["nu"], m["c"], phi, psi)
else:
    from ogr_fem2d.engine.reference.drucker_prager import DruckerPrager  # parte B
    law = DruckerPrager(m["E"], m["nu"], m["c"], phi, psi, args.ajuste)
p_lim = case["valor_esperado"]["valor"]
s = case["modelo"]["fases_de_los_estudios"]
settings = dict(tolerance=s["tolerancia"], max_iterations=s["iteraciones_max"], steps=s["escalones"],
                max_cuts=s["particiones_max"],
                line_search=solver.LineSearch(0.8, 5.0, 25.0, 0.01, 6))
factors = case["variantes"][0]["asientos"]["f"]

mesh = ft.mesh_for(args.W, args.D, args.h0, args.g)
delta_e = ft.elastic_settlement(mesh, RUST, p_lim, m["E"], m["nu"], kind)
model = ft.rigid(mesh, [f * delta_e for f in factors], settings, law, kind)
print(f"caso {args.caso}, {args.ley} {args.ajuste if args.ley == 'dp' else ''} psi = {math.degrees(psi):.1f}, "
      f"W = D = {args.W:g}/{args.D:g}, h0 = {args.h0:g}, g = {args.g:.6f}: {len(mesh.elements)} T6, "
      f"delta_e = {delta_e:.6e} m", flush=True)
pressures = []
t0 = time.perf_counter()
try:
    for f, outcome in zip(factors, analysis.stages(model, RUST)):
        p = ft.pressure(mesh, outcome, kind)
        pressures.append(p)
        print(f"  {f:6.2f} delta_e  P = {p:.6f} MPa  P/P_lim = {p / p_lim:.6f}  "
              f"({time.perf_counter() - t0:.0f} s, {outcome.cuts} particiones)", flush=True)
except solver.INCREMENT_FAILURES as err:
    print(f"  NO CONVERGE en la fase {len(pressures)} ({factors[len(pressures)]} delta_e): llega a "
          f"{err.reached:.4f} de la fase; {type(err).__name__}", flush=True)
if len(pressures) == len(factors):
    error = pressures[-1] / p_lim - 1.0
    plateau = abs(pressures[-1] - pressures[-2]) / pressures[-1]
    print(f"P_lim: error {100 * error:+.3f} %, meseta {100 * plateau:.3f} %")
