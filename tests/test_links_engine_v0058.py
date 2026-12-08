# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The axial links in the engine (spec 016, T2-T4; D6; docs/motor/interfaz.md).

* The law in a uniform test: elastic N = k (eps - eps_p) (Crisfield 1991,
  §2.1); on the slack side nought, with no plastic strain, and back to
  resisting where it was (a geosynthetic that was pushed, a pile tip that
  lifted); on the other, the limit and its return (de Souza Neto et al.
  2008, Box 7.1), with the brittle drop to the residual once marked.
* The tangent of the group against finite differences.
* In a model: a link along a block pulled by its top: its force is the
  difference of the reactions, k u / L in tension, nought when pushed with
  slack in compression; a brittle one ends at its residual, marked.
* The rules.

Teeth (mutations, each caught): the slack side taken as plastic (eps_p
grown); the side of the limit swapped; the reached flag without the
residual's test; the tangent of the force on b with the sign of a; the
links out of ``same_data``.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from dataclasses import replace

import _blocks
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.reference import link as lk
from ogr_fem2d.engine.reference.elastic import Elastic

ZERO = (0.0,) * lk.STATE


def _run(law, d_eps_steps, state=ZERO):
    out = []
    for d in d_eps_steps:
        n, kt, state, reached = lk.update_point(law, state, d)
        out.append((n, kt, state, reached))
    return out


class TestTheLaw:
    def test_elastic(self):
        n, kt, st, reached = lk.update_point(lk.LinkLaw(100.0), ZERO, -0.01)
        assert (n, kt, reached) == (-1.0, 100.0, False) and st[4] == lk.ELASTIC_MODE

    def test_slack_in_compression_and_back(self):
        law = lk.LinkLaw(100.0, lk.COMPRESSION)
        steps = _run(law, (-0.02, 0.01, 0.02))
        assert steps[0][:2] == (0.0, 0.0) and steps[0][2][2] == 0.0
        assert steps[0][2][4] == lk.SLACK
        assert steps[1][0] == 0.0                       # still short of its length
        n, kt = steps[2][:2]
        assert abs(n - 1.0) < 1e-12 and kt == 100.0     # taut again where it was

    def test_the_limit_and_the_residual(self):
        law = lk.LinkLaw(100.0, lk.COMPRESSION, limit=2.0, residual=0.5)
        n, kt, st, reached = lk.update_point(law, ZERO, 0.05)
        assert n == 2.0 and kt == 0.0 and reached and st[4] == lk.AT_LIMIT
        assert abs(st[2] - (0.05 - 0.02)) < 1e-15
        marked = lk.Links.marked([ZERO], [0])[0]
        n, _kt, st, reached = lk.update_point(law, marked, 0.05)
        assert n == 0.5 and not reached
        perfect = lk.LinkLaw(100.0, lk.COMPRESSION, limit=2.0)
        assert lk.update_point(perfect, ZERO, 0.05)[3] is False

    def test_slack_in_tension_holds_in_compression(self):
        law = lk.LinkLaw(10.0, lk.TENSION, limit=0.3)
        assert lk.update_point(law, ZERO, 0.1)[0] == 0.0
        assert lk.update_point(law, ZERO, -0.01)[0] == -0.1
        assert lk.update_point(law, ZERO, -1.0)[0] == -0.3

    def test_the_problems(self):
        assert lk.law_problems(lk.LinkLaw(0.0))
        assert lk.law_problems(lk.LinkLaw(1.0, limit=1.0))           # a limit needs a slack side
        assert lk.law_problems(lk.LinkLaw(1.0, lk.COMPRESSION, residual=0.1))
        assert lk.law_problems(lk.LinkLaw(1.0, lk.COMPRESSION, limit=1.0, residual=2.0))
        assert not lk.law_problems(lk.LinkLaw(1.0, lk.COMPRESSION, limit=1.0, residual=0.2))


class TestTheGroup:
    def test_the_tangent_is_the_derivative(self):
        e = (0.6, 0.8)
        link = lk.SystemLink((0, 1), (2, 3), e, 2.0, lk.LinkLaw(50.0, lk.COMPRESSION))
        group = lk.Links((link,), 4)
        du = [0.001, -0.002, 0.004, 0.003]
        up = group.update([ZERO], du)
        h = 1e-7
        for j in range(4):
            dj = list(du)
            dj[j] += h
            fj = group.update([ZERO], dj).forces
            for i in range(4):
                fd = (fj[i] - up.forces[i]) / h
                assert abs(fd - up.values[4 * i + j]) <= 1e-5 * 50.0, (i, j)
        assert abs(sum(up.forces[0::2])) < 1e-15 and abs(sum(up.forces[1::2])) < 1e-15


def _bar(uy, law, with_link=True):
    """A block 1 x 2 of two triangles, its bottom fixed, its top moved up by
    ``uy``; a link from the bottom-left node to the top-left one."""
    b = _blocks.block(False, 1, 1, 1.0, 2.0)
    bottom, top = b.bottom(), [b.at(0, 1), b.at(1, 1)]
    st = em.Stage(active=(True, True),
                  restraints=tuple(em.Restraint(q, True, True) for q in bottom),
                  imposed=tuple(em.ImposedDisplacement(q, 1, uy) for q in top),
                  steps=1, tolerance=1e-12, max_iterations=10, max_cuts=0, line_search=None,
                  regularized=None)
    links = (em.Link(b.at(0, 0), b.at(0, 1), (0.0, 1.0), 2.0, 0),) if with_link else ()
    eng = em.EngineModel(em.PLANE_STRAIN, tuple(b.nodes), tuple(b.elements),
                         (em.Material(Elastic(100.0, 0.25)),), (0, 0), (st,),
                         link_laws=(law,) if with_link else (), links=links)
    return b, eng


def _top_reaction(b, out):
    return sum(out.reactions[q][1] for q in (b.at(0, 1), b.at(1, 1)))


class TestInAModel:
    def test_its_force_is_the_difference_of_the_reactions(self):
        law = lk.LinkLaw(40.0, lk.COMPRESSION)
        for uy, n in ((0.01, 40.0 * 0.01 / 2.0), (-0.01, 0.0)):
            b, eng = _bar(uy, law)
            with_link = analysis.run(eng)[0]
            without = analysis.run(_bar(uy, law, False)[1])[0]
            assert abs((_top_reaction(b, with_link) - _top_reaction(b, without)) - n) < 1e-10
            assert abs(with_link.link_values[0][0] - n) < 1e-12
            assert with_link.links_active == (True,)

    def test_a_brittle_one_ends_at_its_residual(self):
        law = lk.LinkLaw(4000.0, lk.COMPRESSION, limit=1.0, residual=0.25)
        b, eng = _bar(0.01, law)
        out = analysis.run(eng)[0]
        n, eps, eps_p, mode, marked = out.link_values[0]
        assert n == 0.25 and marked and mode == lk.AT_LIMIT


class TestRules:
    def test_the_problems(self):
        b, eng = _bar(0.01, lk.LinkLaw(40.0))
        assert not em.problems(eng)
        rules = lambda m: {p.rule for p in em.problems(m)}
        assert "link_law" in rules(replace(eng, link_laws=(lk.LinkLaw(-1.0),)))
        wrong = replace(eng.links[0], length=1.0)
        assert "link" in rules(replace(eng, links=(wrong,)))
        st = eng.stages[0]
        assert "links_active" in rules(replace(eng, stages=(replace(st, links_active=(True, True)),)))

    def test_same_data_sees_the_links(self):
        st = em.Stage(active=(True,))
        assert analysis.same_data(st, replace(st, links_active=None))
        assert not analysis.same_data(st, replace(st, links_active=(False,)))
