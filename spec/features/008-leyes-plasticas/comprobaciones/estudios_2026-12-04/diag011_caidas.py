# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Caso 011 con caídas a residual cada vez mayores (spec 008, T9, el hallazgo):
c_r = 30 (sin caída), 25, 15 y 5 MPa en la malla 16 x 8."""
import math, sys, dataclasses
sys.path.insert(0, '.')
import estudio_hueco_fragil as e, hueco_fragil as hf
from ogr_fem2d.engine.reference import mohr_coulomb as mc
def run(cr, steps, nr=16, nt=8, g=1.3):
    case = e.Case("011")
    d = case.data
    case.law = dataclasses.replace(case.law, residual_cohesion=cr)
    hole = hf.Hole(E=d["E"], nu=d["nu"], p0=d["q"], a=d["a"], psi=math.radians(d["psi"]), c=30.0, phi=math.radians(30), c_r=cr, phi_r=math.radians(30))
    case.reference = hf.finite(hole, d["b"])
    mesh, pts, res = e.solve(nr, nt, g, steps, case=case)
    out = e.compare(mesh, pts, res, case)
    hole_n = [n for n in range(len(mesh.nodes)) if abs(math.hypot(*mesh.nodes[n]) - 2.0) < 1e-9]
    us = [-(res.displacement[2*n]*mesh.nodes[n][0]+res.displacement[2*n+1]*mesh.nodes[n][1])/2.0 for n in hole_n]
    print(f"c_r {cr} steps {steps} {nr}x{nt}: stress {100*out['stress_error']:.2f}% c_ok {out['c_ok']} u_a err {100*out['u_a_error']:.2f}% u range {min(us):.4f}-{max(us):.4f} ref {case.reference['u_a']:.4f}", flush=True)
for cr, st in [(30.0, 20), (25.0, 20), (15.0, 20), (5.0, 80)]:
    try: run(cr, st)
    except Exception as ex: print(cr, st, "ERR", str(ex)[:100], flush=True)
