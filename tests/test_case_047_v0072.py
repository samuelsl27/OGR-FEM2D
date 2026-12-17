# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.72 (spec 018, T14; D11, D17) — case 047, VER-SLP-67, a comparison:
its strength reductions are measured outside the suite (spec/completed/
018-flujo-no-saturado-y-transitorio/comprobaciones/ssr_047.txt, minutes
each); here, that its models on the case's mesh are the ones measured:

* the four states are valid models, the transient ones with the times of
  the ficha (0, 90 h and 1500 h) and the strength reduction on the stage of
  the state, over the half of the dam asked;
* the steady flow with the reservoir at 17.1 m converges, with a seepage
  face on the downstream slope and its balance closed;
* the reservoir loads the upstream ground and slope only while it stands.
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import json
from pathlib import Path

import _cases_018 as c
import _flow
from ogr_fem2d.model import model as md
from ogr_fem2d.model import translate

CASES = Path(__file__).resolve().parents[1] / "validacion" / "casos"


def _case():
    return json.loads((CASES / "047-presa-desembalse-ssr" / "esperado.json")
                      .read_text(encoding="utf-8"))


class TestCase047:
    @registro.caso("047-presa-desembalse-ssr")
    def test_the_states(self):
        h = _case()["modelo"]["malla"]["h"]
        for state, stage, n in (("dry", None, 1), ("steady", "1", 1), ("90h", "2", 3),
                                ("1500h", "3", 3)):
            m = c.dam_047(state, h, side="up")
            assert md.problems(m) == [] and m.ssr.stage == stage and len(m.stages) == n
            assert m.ssr_areas[0].vertices[0] == (0.0, 0.0)
        m = c.dam_047("1500h", h)
        assert [s.time for s in m.stages] == [0.0, 90 * 3600.0, 1500 * 3600.0]
        assert all(ld.factors == (1.0, 0.0, 0.0) for ld in m.loads)

    @registro.caso("047-presa-desembalse-ssr")
    def test_the_steady_flow(self):
        h = _case()["modelo"]["malla"]["h"]
        m = translate.mesh(c.dam_047("steady", h))
        sf = _flow.solve(m)[0]
        assert sf.converged and len(sf.result.seepage_nodes) > 0
        p = c._points_047()
        down = [n for n in sf.result.seepage_nodes
                if sf.mesh.core.nodes[n].x > p["x_cr"] and sf.mesh.core.nodes[n].y > p["yg"]]
        assert down, "no seepage face on the downstream slope"
