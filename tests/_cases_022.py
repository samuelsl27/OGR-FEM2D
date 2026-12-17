# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The case of spec 022 (not a test file: the runner only collects test_*.py).

**Case 061** (validacion/casos/061-hueco-transversalmente-isotropo-q8):
the hole of VER-STR-08 through the program, in the model of case 057
(tests/_cases_021.py, kirsch_blocks: the square of 100 m with the hole of
1 m in blocks, the mapped mesh of Q8, the outer square fixed, one stage
with the hole excavated) with the card's material in the notation of spec
022, D3 (kPa in the model): transversely isotropic, E1 = E3 = 40 000 MPa
along the strata, E2 = 20 000 MPa across, nu12 = 0.2, nu13 = 0.25, G12 =
4000 MPa, at the angle alpha of the strata; the hydrostatic 10 MPa of
compression.

The comparisons (its esperado.json), against the solution the card
transcribes, checked as an identity in
spec/completed/022-elasticidad-anisotropa-y-no-lineal/comprobaciones/lekhnitskii.py
(compression positive, displacements along +x and +y):

* sigma_theta at the Gauss points of the elements with a side on the hole,
  each against the solution at its radius and angle, relative to the
  largest |sigma_theta| of the solution at those points;
* u_x and u_y at every node of the hole, the largest |u - u_ref| relative
  to the largest |u_ref| of the wall.
"""
from __future__ import annotations

import importlib.util
import math
import sys
from dataclasses import replace
from pathlib import Path

import _cases_021 as c21
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.reference import solver, triangle
from ogr_fem2d.engine.reference.quadrature import GAUSS_2X2
from ogr_fem2d.model import model as md
from ogr_fem2d.model import translate

_PATH = (Path(__file__).resolve().parents[1] / "spec" / "completed"
         / "022-elasticidad-anisotropa-y-no-lineal" / "comprobaciones" / "lekhnitskii.py")
_NAME = "lekhnitskii_022"
if _NAME in sys.modules:
    lek = sys.modules[_NAME]
else:
    _spec = importlib.util.spec_from_file_location(_NAME, _PATH)
    lek = importlib.util.module_from_spec(_spec)
    sys.modules[_NAME] = lek
    _spec.loader.exec_module(lek)

A = c21.A
P0 = 10000.0                                             # kPa, compression
#: the card in kPa (D3): E1, E2, nu12, nu13, G12
E1, E2, NU12, NU13, G12 = 4.0e7, 2.0e7, 0.2, 0.25, 4.0e6
CONSTANTS = (E1, E2, E1, NU12, NU13, NU12 * E2 / E1, G12)


def model_061(n: int, m: int, alpha: float = 0.0) -> md.Model:
    """The model of case 061 with n and m divisions and the strata at
    ``alpha`` degrees."""
    base = c21.kirsch_blocks(n, m, 8)
    rock = replace(base.materials[0], E=None, nu=None, law=md.ANISOTROPIC,
                   aniso_kind=md.TRANSVERSE, e1=E1, e2=E2, nu12=NU12, nu13=NU13, g12=G12,
                   aniso_angle=alpha)
    return replace(base, materials=(rock,), field=md.ConstantField(P0, P0, P0, 0.0))


def solve_061(n: int, m: int, alpha: float = 0.0):
    model = translate.mesh(model_061(n, m, alpha))
    engine = translate.to_engine(model)
    out = analysis.run(engine)[-1]
    return model, engine, out


def errors_061(engine, out, alpha: float = 0.0) -> tuple[float, float]:
    """(sigma_theta, u): the worst errors of the comparisons (see the module)."""
    a = math.radians(alpha)
    nodes = engine.nodes
    on_hole = sorted(k for k, (x, y) in enumerate(nodes) if abs(math.hypot(x, y) - A) < 1e-9)
    shape = solver.SHAPES[engine.nodes_per_element]
    per = len(GAUSS_2X2)
    got_s, want_s = [], []
    for e, element in enumerate(engine.elements):
        if out.stresses[e * per] is None or sum(1 for k in element if k in on_hole) < 2:
            continue
        xy = triangle.point_coordinates(shape, [nodes[k] for k in element], GAUSS_2X2)
        for g_, (x, y) in enumerate(xy):
            s = out.stresses[e * per + g_]
            r = math.hypot(x, y)
            cs, sn = x / r, y / r
            # compression positive, the hoop component (JCZ, Eq. 2.30)
            got_s.append(-(s[0] * sn * sn + s[1] * cs * cs - 2.0 * s[3] * sn * cs))
            (sx, sy, txy), _u = lek.solution(CONSTANTS, a, A, P0, [x], [y])
            want_s.append(float(sx[0] * sn * sn + sy[0] * cs * cs - 2.0 * txy[0] * sn * cs))
    scale_s = max(abs(v) for v in want_s)
    worst_s = max(abs(g - w) for g, w in zip(got_s, want_s)) / scale_s
    xs = [nodes[k][0] for k in on_hole]
    ys = [nodes[k][1] for k in on_hole]
    _s, (ux, uy) = lek.solution(CONSTANTS, a, A, P0, xs, ys)
    scale_u = max(max(abs(float(v)) for v in ux), max(abs(float(v)) for v in uy))
    worst_u = max(max(abs(out.displacement[2 * k] - float(ux[i])),
                      abs(out.displacement[2 * k + 1] - float(uy[i])))
                  for i, k in enumerate(on_hole)) / scale_u
    return worst_s, worst_u
