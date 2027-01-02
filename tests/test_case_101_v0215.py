# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.215 (spec 042, D19; pending 020-10) — case 101, a nailed wall: the
strength reduction beside the limit equilibrium of OGR Slip2D.

Invariants protected:

* **the project of OGR Slip2D is the model of the case**: its cut, its clay,
  its crack, its loads and its five nails (data of the source, Pockoski and
  Duncan 2000), and its nails reach the engine with their capacity and bond
  per metre out of the plane;
* **the factor falls among those of the eight programs of the source**, 0.91
  to 1.10 (a comparison, with no tolerance), and **with no nails the wall
  does not stand** (below 1): the nails are what holds it;
* rule 7: the bond moves the factor.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import _cases_042 as c042
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.model import model as md
from ogr_fem2d.model import translate
from validacion import registro

CASE = c042.case("101")
LOW, HIGH = CASE["comparaciones"][0]["programas_de_la_fuente"]
H = CASE["modelo"]["malla"]["h"]


def _engine(**kw):
    m = translate.mesh(c042.nailed_101(h=H, **kw))
    return m, translate.to_engine(m)


def _stands(e, factor: float) -> bool:
    """Whether the wall converges with its strength divided by ``factor``."""
    return sr.trial(e, 0, None, factor, variant=RUST).row.converged


class TestCase101:
    def test_the_project_is_the_model(self):
        m = c042.nailed_101()
        ext = next(b for b in m.boundaries if b.kind == md.EXTERNAL)
        assert max(y for _x, y in ext.vertices) == 7.62
        clay = next(x for x in m.materials if x.law == "mohr_coulomb")
        assert math.isclose(clay.cohesion, 800.0 * 0.04788026, rel_tol=1e-4) and clay.phi == 0.0
        assert math.isclose(clay.unit_weight, 120.0 * 0.157087464, rel_tol=1e-4)
        assert any(b.kind == md.TENSION_CRACK for b in m.boundaries)
        assert sorted(round(x.start_value, 2) for x in m.loads) == [11.97, 23.94]
        assert len(m.bolts) == 5
        for b in m.bolts:
            (x0, y0), (x1, y1) = b.head, b.tail
            assert x0 == 0.0 and math.isclose(math.degrees(math.atan2(y0 - y1, x1 - x0)), 15.0,
                                              abs_tol=0.01)
        (p,) = m.bolt_properties
        assert math.isclose(p.capacity, 25.918 * 4.4482216, rel_tol=1e-3)

    @registro.caso("101-muro-claveteado-ssr")
    def test_the_factor_is_among_those_of_the_source(self):
        _m, e = _engine()
        low, high = _stands(e, LOW), _stands(e, HIGH)
        registro.mide({"aguanta_con_F_0.91": low, "aguanta_con_F_1.10": high})
        assert low and not high

    def test_with_no_nails_it_does_not_stand(self):
        _m, e = _engine(nails=False)
        assert not _stands(e, LOW)

    def test_the_bond_moves_the_factor(self):
        # 1.016 with the bond of the file and 1.094 with that of the text
        between = 1.06
        assert not _stands(_engine()[1], between)
        text = CASE["modelo"]["clavos"]["adherencia_del_texto"]
        assert _stands(_engine(bond=text)[1], between)
