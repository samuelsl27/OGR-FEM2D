# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.48 (spec 013, T15; D15) — case 025, the lined circular tunnel of
VER-STR-07 against Schwartz and Einstein (1980), Eq. (2.4a), with the mesh
of its study (32 x 16, growth 1.3^(1/2); validacion/casos/025-…).

Invariants protected:

* **the thrust** of the source at every node of the liner, within the 1 %
  written before measuring (the study: +1.07 %, +0.47 %, -0.42 %, -0.41 %
  on the nested family; the first that meets is the case's);
* **the face in tension at the crown** is the outer one (D2): the outer
  fibre, N/A + M t/(2I), is less compressed than the inner one. It is the
  physics of the ovalising ring (K = 2: shortened across, its curvature
  grows at the crown), not the sign of the formula, which the source does
  not tie to a face;
* **Rust is the reference** on the case's mesh.

**Not here**: the moment. It converges to -12.6 % of the source's max|M|
(the program of reference gave -12.7 %), far from the 2 % written before
measuring: a finding said to the owner (spec 013, rule 6), and the case
stays in PENDING until she decides (tests/test_validation_cases_v001.py).
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import json
import math
import sys
from pathlib import Path

import _lined
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import beam as bm
from ogr_fem2d.engine.reference import solver

CASE = (Path(__file__).resolve().parents[1] / "validacion" / "casos"
        / "025-tunel-revestido-einstein-schwartz" / "esperado.json")
_CHECKS = (Path(__file__).resolve().parents[1] / "spec" / "completed" / "013-revestimientos"
           / "comprobaciones")
if str(_CHECKS) not in sys.path:
    sys.path.insert(0, str(_CHECKS))
import einstein_schwartz as es  # noqa: E402


def _case():
    return json.loads(CASE.read_text(encoding="utf-8"))


def _model(case):
    d = case["modelo"]
    mesh = d["malla"]
    liner = d["revestimiento"]
    section = _lined.liner_section(liner["E"], liner["nu"], liner["espesor"],
                                   bm.EULER_BERNOULLI)
    f = d["tension_inicial"]
    st = d["fase"]
    return _lined.tunnel(a=d["geometria"]["a"], b=d["geometria"]["b"], n_radial=mesh["n_radial"],
                         n_theta=mesh["n_theta"], growth=mesh["crecimiento"],
                         ground=(d["terreno"]["E"], d["terreno"]["nu"]),
                         field=(f["sigma_xx"], f["sigma_yy"], f["sigma_zz"]), section=section,
                         tolerance=st["tolerancia"], max_iterations=st["iteraciones_max"])


def _thrust(case, theta):
    v = case["valores_intermedios"]
    return es.thrust_moment(math.radians(theta), 15.0, 2.0, 2.5, v["a0*"], v["a2*"], v["b2*"])[0]


class TestCase025:
    @registro.caso("025-tunel-revestido-einstein-schwartz")
    def test_the_thrust_and_the_face(self):
        case = _case()
        _mesh, eng = _model(case)
        out = analysis.run(eng, RUST)[0]
        registro.mide(out)
        tol = case["tolerancias"]["N"]["valor"]
        values = _lined.liner_values(eng, out)
        assert len(values) == 2 * case["modelo"]["malla"]["n_theta"] + 1
        for theta, n, _m in values:
            assert abs(-n / _thrust(case, theta) - 1) <= tol, (theta, n)
        theta, n, m = values[-1]
        assert abs(theta - 90.0) < 1e-9
        t = case["modelo"]["revestimiento"]["espesor"]
        outer, inner = n / t + m * 6 / t ** 2, n / t - m * 6 / t ** 2
        assert outer > inner and m > 0                  # M > 0 pulls the right face, the outer

    def test_rust_is_the_reference(self):
        case = _case()
        _mesh, eng = _model(case)
        a, b = (analysis.run(eng, v)[0] for v in (solver.REFERENCE, RUST))
        fa = [x for f in a.beam_forces for x in f.ends]
        fb = [x for f in b.beam_forces for x in f.ends]
        scale = max(abs(x) for x in fa)
        assert max(abs(x - y) for x, y in zip(fa, fb)) <= 1e-8 * scale
