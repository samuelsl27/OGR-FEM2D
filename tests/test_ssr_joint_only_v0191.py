# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.191 (anomaly 031-18) — the strength reduction of a model whose only
strength to reduce is the one of its joints.

It was refused twice. The engine's ``strength_reduction.reducible`` counted
the elements and the conforming joints, not the stretches of the XFEM ones;
and the model's ``ssr_material_problems`` asked for a plastic material marked
whatever the joints were, conforming ones too.

The column of case 082 on its plane of weakness, at an inclination beta and
under sigma_1 with no confinement (Jaeger, Cook and Zimmerman 2007, Eq.
3.28), gives the factor. The stress is uniform, so on the plane sigma_n =
sigma_1 cos^2(beta) and tau = sigma_1 sin(beta) cos(beta); it slips when tau
= c / F + sigma_n tan(phi) / F, that is

    F = (c + sigma_n tan(phi)) / tau,

and the rock, that is not reduced, does not count while it holds sigma_1: its
uniaxial strength is 2 c_r tan(45 + phi_r / 2) at any F.

Invariants protected:

* **the engine**: that F with the rock not marked and with an elastic rock;
  with a rock that holds only 1.04 sigma_1, that F when it is not marked and
  the rock's own when it is (rule 7: the mark moves the number);
* **what is counted**: the stretches of the joints whose law is reduced, and
  not the others;
* **the program**: that F from ``calculate``, with an XFEM joint and with a
  conforming one, with an elastic rock and with a plastic one not marked, and
  the number of reduced elements in the results and in the report;
* **it goes on refusing** when nothing can be reduced: a joint not marked or
  elastic, and a joint property that nothing of the model has or that only a
  rock not marked has.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
import tempfile
from dataclasses import replace
from pathlib import Path

import _xfem
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine import strength_reduction as sr
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.reference import joint as jt
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import model as md
from ogr_fem2d.model import ogr_file, translate
from ogr_fem2d.report import info
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import store
from test_interfaces_model_v0060 import _geo, _pile
from test_xfem_model_v0140 import _column as _drawn
from test_xfem_slivers_v0190 import BETA, C, PHI, _column, _strength

SETTINGS = sr.Settings(initial=1.0, step=0.1, tolerance=0.005)


def _factor(load: float, c: float, phi: float, beta: float) -> float:
    """The F of the plane (the module's notes)."""
    normal, shear = load * math.cos(beta) ** 2, load * math.sin(beta) * math.cos(beta)
    return (c + normal * math.tan(phi)) / shear


def _uniaxial(c: float, phi: float, factor: float = 1.0) -> float:
    """The uniaxial strength of a Mohr-Coulomb rock with c / F, tan(phi) / F."""
    return 2.0 * c / factor * math.tan(math.radians(45.0)
                                       + 0.5 * math.atan(math.tan(phi) / factor))


def _own_factor(load: float, c: float, phi: float) -> float:
    """The F at which that rock fails under ``load``, by bisection."""
    low, high = 0.5, 5.0
    for _ in range(60):
        mid = 0.5 * (low + high)
        low, high = (mid, high) if _uniaxial(c, phi, mid) > load else (low, mid)
    return low


def _brackets(interval, exact: float, tolerance: float) -> bool:
    low, high = interval
    return low - tolerance < exact < high + tolerance


# --------------------------------------------------------------- the engine
class TestTheEngine:
    LOAD = 0.8 * _strength()
    EXACT = _factor(LOAD, C, PHI, BETA)

    def _run(self, m, marked: bool):
        red = sr.run(m, settings=SETTINGS, reduce=(marked,), variant=RUST)
        assert red.result.reason == sr.FOUND
        return red

    def test_the_factor_of_the_plane_with_the_rock_not_marked(self):
        assert abs(_strength(self.EXACT) - self.LOAD) < 1e-9 * self.LOAD
        _s, m = _column(0.1, (self.LOAD,))
        rock = m.materials[0].law
        assert _uniaxial(rock.cohesion, rock.phi) > 2.0 * self.LOAD
        red = self._run(m, False)
        assert _brackets(red.result.interval, self.EXACT, 0.005), (red.result.interval, self.EXACT)
        assert red.reduced_elements == len(m.xfem_segments) > 0

    def test_the_factor_of_the_plane_in_an_elastic_rock(self):
        """Marked, as every material by default: it has no strength."""
        _s, m = _column(0.1, (self.LOAD,))
        m = replace(m, materials=(em.Material(Elastic(170270.0, 0.216216)),))
        red = self._run(m, True)
        assert _brackets(red.result.interval, self.EXACT, 0.005), (red.result.interval, self.EXACT)
        assert red.reduced_elements == len(m.xfem_segments)

    def test_the_mark_of_a_rock_that_barely_holds_moves_the_factor(self):
        _s, m = _column(0.1, (self.LOAD,))
        phi = math.radians(40.0)
        c = 1.04 * self.LOAD / _uniaxial(1.0, phi)
        m = replace(m, materials=(em.Material(MohrCoulomb(170270.0, 0.216216, c, phi, 0.0)),))
        own = _own_factor(self.LOAD, c, phi)
        assert 1.0 < own < self.EXACT - 0.05
        # two trials on each side of each F: a search takes minutes here, on
        # the regularized path of the trials that make the whole column yield
        m = replace(m, stages=(replace(m.stages[0], regularized=None),))
        for marked, exact in ((False, self.EXACT), (True, own)):
            got = [sr.trial(m, 0, None, k * exact, (marked,), None, RUST).row.converged
                   for k in (0.995, 1.005)]
            assert got == [True, False], (marked, exact, got)


class TestWhatIsCounted:
    def _two(self, *laws):
        """Two joints that do not meet, each with its law, in a rock with a
        strength."""
        s = _xfem.square([[(-0.1, 0.27), (1.1, 0.27)], [(-0.1, 0.71), (1.1, 0.75)]], 3,
                         laws=[0, 1])
        m = _xfem.patch(s)
        rock = em.Material(MohrCoulomb(1000.0, 0.25, 500.0, math.radians(30.0), 0.0))
        return replace(m, materials=(rock,), joint_laws=laws)

    def test_the_stretches_of_the_joints_reduced(self):
        law = jt.JointLaw(500.0, 300.0, jt.MOHR_COULOMB, 50.0, math.radians(30.0))
        kept, elastic = replace(law, ssr=False), jt.JointLaw(500.0, 300.0)
        m = self._two(law, kept)
        n = [sum(sg.law == k for sg in m.xfem_segments) for k in (0, 1)]
        assert min(n) > 0
        assert sr.reducible(m, (False,)) == n[0]
        assert sr.reducible(self._two(elastic, law), (False,)) == n[1]
        assert sr.reducible(self._two(law, law), (False,)) == n[0] + n[1]
        assert sr.reducible(m, (True,)) == len(m.elements) + n[0]

    def test_nothing_to_reduce(self):
        law = jt.JointLaw(500.0, 300.0, jt.MOHR_COULOMB, 50.0, math.radians(30.0), ssr=False)
        elastic = jt.JointLaw(500.0, 300.0)
        for laws in ((law, law), (elastic, elastic), (law, elastic)):
            m = self._two(*laws)
            for run in (sr.reducible, sr.run):
                try:
                    run(m, reduce=(False,))
                except sr.NothingToReduce:
                    pass
                else:
                    raise AssertionError("nothing to reduce, and it was not refused")


# -------------------------------------------------------------- the program
LOAD, PLANE = 100.0, math.radians(45.0)
#: the cohesion with which the load is 0.8 of the strength of the plane
COHESION = LOAD / (0.8 * _strength()) * C


def _model(xfem: bool = True, rock: dict | None = None, **joint) -> md.Model:
    """The column drawn, 100 kPa on it, on a joint at 45 degrees; its rock
    elastic, or with ``rock``."""
    m = _drawn(xfem, dip=45.0)
    m = ed.set_joint_property(m, m.joint_properties[0].id, **dict(dict(
        criterion=md.JOINT_MOHR_COULOMB, cohesion=COHESION, phi=30.0), **joint))
    if rock is not None:
        m = replace(m, materials=(replace(m.materials[0], **rock),))
    return replace(m, ssr=md.SsrSettings(active=True, step=0.1, tolerance=0.01),
                   solver=replace(m.solver, cpu_percent=1))


#: a rock with a strength, ten times the load, that is not marked
UNMARKED = dict(law=md.MOHR_COULOMB, cohesion=250.0, phi=36.87, psi=0.0, ssr=False)


class TestTheProgram:
    EXACT = _factor(LOAD, COHESION, math.radians(30.0), PLANE)

    def test_calculate_gives_the_factor_of_the_plane(self):
        for xfem, rock in ((True, None), (True, UNMARKED), (False, None)):
            m = translate.mesh(_model(xfem, rock))
            assert md.problems(m) + md.ssr_material_problems(m) == []
            engine = translate.to_engine(m)
            with tempfile.TemporaryDirectory() as d:
                path = Path(d) / "modelo.ogrfem2d"
                ogr_file.write(m, path)
                done = calc.calculate(m, path, RUST)
                assert done.ssr_status == store.COMPLETE
                opened = calc.open_results(path, m)
                s = opened.results.ssr()
                text = info.to_text(info.report(m, opened))
            assert s.reason == sr.FOUND and s.factor == done.ssr_factor
            assert _brackets(s.interval, self.EXACT, 0.01), (xfem, rock, s.interval, self.EXACT)
            stretches = engine.xfem_segments if xfem else engine.joints
            assert s.reduced_elements == len(stretches) > 0
            assert f"those of the joints included: {len(stretches)};" in text

    def test_nothing_to_reduce_is_refused_before_writing(self):
        for joint in (dict(ssr=False), dict(criterion=md.JOINT_ELASTIC)):
            m = translate.mesh(_model(True, UNMARKED, **joint))
            assert [p.rule for p in md.ssr_material_problems(m)] == ["ssr_material"]
            with tempfile.TemporaryDirectory() as d:
                path = Path(d) / "modelo.ogrfem2d"
                ogr_file.write(m, path)
                try:
                    calc.calculate(m, path, RUST)
                except md.ModelError as err:
                    assert [p.rule for p in err.problems] == ["ssr_material"]
                else:
                    raise AssertionError("calculated with nothing to reduce")
                assert not calc.results_path(path).exists()


class TestTheRuleOfTheModel:
    def _found(self, m) -> list[str]:
        return [p.rule for p in md.ssr_material_problems(m)]

    def test_a_joint_property_that_nothing_reduces_does_not_count(self):
        m = _model(True)
        assert self._found(m) == []
        # nothing of the model has it
        assert self._found(replace(m, joints=())) == ["ssr_material"]
        # only the planes of a rock not marked have it: they go with its mark
        planes = (md.JointFamily(30.0, m.joint_properties[0].id),)
        rock = replace(m.materials[0], families=planes, ssr=False)
        assert self._found(replace(m, joints=(), materials=(rock,))) == ["ssr_material"]
        assert self._found(replace(m, joints=(), materials=(replace(rock, ssr=True),))) == []

    def test_the_joints_of_an_interface_and_of_a_pile_count(self):
        for make, what in ((_geo, "interfaces"), (_pile, "piles")):
            m = replace(make(), ssr=md.SsrSettings(active=True))
            m = replace(m, materials=tuple(replace(x, ssr=False) for x in m.materials))
            assert not m.joints and getattr(m, what) and self._found(m) == []
            assert self._found(replace(m, **{what: ()})) == ["ssr_material"]
            off = ed.set_joint_property(m, m.joint_properties[0].id, ssr=False)
            assert self._found(off) == ["ssr_material"]
