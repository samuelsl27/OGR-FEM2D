# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.184 (spec 038, part A) — points at the Mohr-Coulomb apex in a stage:
soils with no cohesion, and with no dilatancy.

At a point, the return, its stiffness and the identity of the three variants
are in test_mohr_coulomb_v001, test_mohr_coulomb_tangent_v001,
test_numpy_variant_v001 and test_rust_variant_v001. Here, in a model:

* **the stiffness of the apex changes the way, not the end** (D3, rule 7):
  the ring of case 002 almost without dilatancy stops at a singular tangent
  with no stiffness there (alpha without bound, as before the v0.0.184) and
  not with it; and the embankment of case 054 with c = 0 converges to the
  same displacements with alpha = 1500 and with none, in other iterations;
* **a point left at the apex carries c cot(phi) and nothing else**: the fill
  with c = 0 and psi = 0 has points there, and their stress is nought;
* **the count** (RF-4, rule 12): how many points ended at the apex with
  psi = 0 goes from the engine to the results file, to the operation of the
  API and to the report, in both languages; with psi > 0 it is none, though
  there are points at the apex;
* **case STR-06 by displacement** (D7): the column crossed by a joint, its
  top pushed down to twice the estimated failure: where the joint governs,
  the mean pressure on top stays at Jaeger's strength to 1e-6 at every dip,
  and does not fall nor rise past it.

Mutations: alpha multiplied by 1e12; the count without its psi = 0 (or with
the points of the plane); the count left out of the file.
"""
from __future__ import annotations

import json
import math
import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np

import _cases_020 as c20
import _hole
import _results
import test_cases_030_033_v0057 as joints
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.model import model as md
from ogr_fem2d.model import translate
from ogr_fem2d.results import calculate as calc
from poc.vectorized import NUMPY

NONE = math.inf                       # alpha without bound: no stiffness


class _Alpha:
    """The reference and the NumPy variant with another alpha."""

    def __init__(self, alpha):
        self.alpha = alpha

    def __enter__(self):
        self.before, mc.APEX_ALPHA = mc.APEX_ALPHA, self.alpha

    def __exit__(self, *_):
        mc.APEX_ALPHA = self.before


def _embankment(psi, times_h=8.0, cohesion=0.0):
    """Case 054 d with its fill of ``cohesion`` and ``psi``, on a coarse mesh
    (times_h times that of the case)."""
    h = c20.case(c20.SU)["modelo"]["malla"]["h"]
    m = c20.su_054("d", times_h * h)
    return replace(m, materials=tuple(replace(x, cohesion=cohesion, psi=psi) if x.id == "fill"
                                      else x for x in m.materials))


def _meshed(m):
    return translate.mesh(m) if m.mesh is None else m


class TestTheStiffnessOfTheApex:
    def test_without_it_the_ring_meets_a_singular_tangent(self):
        closed = _hole.closed
        law = mc.MohrCoulomb(closed.E, closed.NU, closed.COH, closed.PHI, math.radians(1.0))

        def stop():
            try:
                _hole.excavate(100.0, 64, 16, 1.69 ** (1 / 8), law, 5, 1e-10, 25,
                               variant=NUMPY)
            except solver.INCREMENT_FAILURES as err:
                return type(err)
            return None
        with _Alpha(NONE):
            assert stop() is solver.SingularTangentError
        assert stop() is not solver.SingularTangentError

    def test_it_changes_the_iterations_and_not_the_solution(self):
        engine = translate.to_engine(_meshed(_embankment(35.0)))
        with _Alpha(NONE):
            without = analysis.run(engine, NUMPY)[-1]
        with_it = analysis.run(engine, NUMPY)[-1]
        rust = analysis.run(engine, RUST)[-1]
        assert len(without.history) != len(with_it.history), len(with_it.history)
        assert len(rust.history) == len(with_it.history)
        u = np.array(with_it.displacement)
        for other in (without, rust):
            assert np.abs(np.array(other.displacement) - u).max() <= 1e-6 * np.abs(u).max()


class TestTheCount:
    def _outcome(self, psi):
        return analysis.run(translate.to_engine(_meshed(_embankment(psi))), RUST)[-1]

    def test_only_the_points_at_the_apex_with_no_dilatancy(self):
        out = self._outcome(0.0)
        n = out.apex_without_dilatancy
        yielded = sum(out.plastic)
        assert 0 < n < yielded, (n, yielded)
        # with c = 0 those points carry nothing
        nought = [s for s, mode in zip(out.stresses, out.modes)
                  if mode and s is not None and max(abs(x) for x in s) <= 1e-12 * 1e5]
        assert len(nought) == n, (len(nought), n)
        assert self._outcome(35.0).apex_without_dilatancy == 0

    def test_a_marked_point_is_its_residual_law(self):
        law = mc.MohrCoulomb(1e4, 0.3, 5.0, math.radians(30.0), 0.0, None, 0.0,
                             math.radians(25.0))
        peak = 5.0 / math.tan(math.radians(30.0))
        at_peak, nought = (peak, peak, peak, 0.0), (0.0, 0.0, 0.0, 0.0)

        def count(stress, mark, mode=1):
            return mc.apex_without_dilatancy([law], [stress], [(mark,)], [mode])
        assert count(at_peak, 0.0) == 1 and count(nought, 1.0) == 1
        assert count(at_peak, 1.0) == 0 and count(nought, 0.0) == 0
        assert count(nought, 1.0, mode=0) == 0                   # it did not yield

    def test_it_goes_to_the_file_the_api_and_the_report(self):
        from ogr_fem2d import api
        from ogr_fem2d.gui.i18n import es_dialogs, es_report
        from ogr_fem2d.report import info
        m = _embankment(0.0)
        m = _meshed(replace(m, ssr=replace(m.ssr, active=False)))
        with tempfile.TemporaryDirectory() as d:
            r = _results.calculated(m, d)
            n = r.apex_without_dilatancy(0)
            assert n > 0 and r.solution(0)["apex_without_dilatancy"] == n
            assert r.outcome(0).apex_without_dilatancy == n
            ws = api.workspace(workdir=d)
            pid = api.call(ws, "project_open", path="modelo.ogrfem2d")["project_id"]
            stages = api.call(ws, "results_open", project_id=pid)["stages"]
            assert stages[0]["apex_without_dilatancy"] == n
            text = info.to_text(info.report(m, calc.open_results(Path(d) / "modelo.ogrfem2d", m)))
            assert "apex without dilatancy" in text and f"{n} points in tension" in text, text
        said = str(info.apex_no_dilatancy(n))
        assert said.startswith(f"{n} points") and "psi = 0" in said, said
        assert any("vértice de Mohr-Coulomb con psi = 0" in v
                   for v in es_report.ES.values())
        assert es_dialogs.ES["Apex without dilatancy"] == "Vértice sin dilatancia"


class TestStr06ByDisplacement:
    def test_the_plateau_is_the_strength_of_jaeger(self):
        case = joints._case("031-columna-con-junta-plano-de-debilidad")
        case = json.loads(json.dumps(case))
        case["modelo"]["malla"]["h"] = 1.0
        d, geo = case["modelo"]["str06"], case["modelo"]["geometria"]
        w, high = geo["ancho"], geo["alto"]
        # the joint governs with a dip of 60, 50, 45 and 40 degrees
        seen = []
        for v in case["variantes"]:
            if not v["nombre"].startswith("str06") or v["buzamiento"] not in (60, 50, 45, 40):
                continue
            m, s1, _unit = joints._column_031(case, v)
            fail = s1 * high / (joints.KPA * d["roca"]["E"]) + s1 / (joints.KPA * d["junta"]["kn"])
            top = m.loads[0].span
            m = replace(m, loads=(), mesh=None, conditions=m.conditions + (md.Condition(
                md.DISPLACEMENT, top, uy=-fail, factors=(0.5, 1.0, 1.5, 2.0)),))
            m = translate.mesh(m)
            on_top = [n for n, (_x, y) in enumerate(m.mesh.nodes) if abs(y - high) < 1e-9]
            mean = [-sum(out.reactions.get(n, (0.0, 0.0))[1] for n in on_top) / w / s1
                    for out in analysis.run(translate.to_engine(m), RUST)]
            assert mean[0] < 0.6, (v, mean)                      # still elastic
            assert all(abs(x - 1.0) <= 1e-6 for x in mean[1:]), (v, mean)
            seen.append(v["buzamiento"])
        assert sorted(seen) == [40, 45, 50, 60], seen
