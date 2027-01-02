# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.215 (spec 042, T20 and T21; D20, D21) — the supports in a dynamic
stage: bolts, and the histories of N, V and M of a liner.

Invariants protected:

* **a slow load on a column with bolts is the static one**: the same
  displacements, forces of the bars and slip, for three kinds, two of
  them with their bond or their steel on its limit; a fast one is not;
* **the history of a point on a liner ends where the results of the stage
  do**: N, V and M of its beam there, the mean of two at a node; it starts
  where the stage before ended; of a slow load, every step is the static one
  of its share of the load;
* a point between two nodes is between the values at them; a point on no
  liner keeps what it kept, and asking it for N is refused with what to do;
* the table of the histories has the columns of a liner only for the points
  on one.
"""
from __future__ import annotations

import csv
import io
import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np

import test_dynamic_model_v0126 as tm
from ogr_fem2d import api
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import dynamic as dn
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.model import edit, ogr_file, stages, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import dynamic as rd
from ogr_fem2d.results import liners as rl

SLOW = 1.0e6                       # s: 5e5 periods of the column (2 s, a cantilever)


def column(duration: float, steps: int, load: float = 20.0, names=("1",)) -> md.Model:
    """The column of spec 028, its laterals free, pushed along x on its
    left by a traction that grows to ``load`` (kPa) in ``duration``; every
    stage is dynamic and as long."""
    m = tm.column(weight=False, time_step=duration / steps, stages_=names)
    for k, span in ((0, tm.RIGHT), (1, tm.LEFT)):
        m = edit.set_condition(m, k, active=(False,) * len(names))
        m = edit.add_condition(m, md.FREE, span=span)
    for k, s in reversed(list(enumerate(names))):
        m = stages.set_stage_dynamic(m, s, True, duration * (k + 1))
    m = edit.set_time_function(m, "f", kind="table", points=((0.0, 0.0), (duration, 1.0)))
    return edit.add_dynamic_load(m, md.DYN_TRACTION, "f", span=tm.LEFT, x=load)


def still(eng: em.EngineModel) -> em.EngineModel:
    """The same model with its loads static."""
    s = eng.stages[0]
    return replace(eng, stages=(replace(s, dynamic=None, edge_loads=tuple(
        em.EdgeLoad(x.element, x.side, x.start, x.end) for x in s.dynamic.side_forces)),))


def run(m):
    return analysis.run(m, RUST)


KINDS = {
    "end_anchored": dict(kind=md.END_ANCHORED, diameter=0.03, capacity=None, residual=None),
    "fully_bonded": dict(kind=md.FULLY_BONDED, diameter=0.02, capacity=2.0, residual=1.0),
    "interface": dict(kind=md.INTERFACE, diameter=0.03, capacity=None, residual=None,
                      bond_stiffness=2.0e4, bond_strength=2.0, plate=False),
}


class TestTheBolts:
    def _model(self, kind, duration, steps):
        m = edit.add_bolt_property(column(duration, steps), "b", spacing=1.0, **KINDS[kind])
        for y in (2.3, 5.1):
            m = edit.add_bolt(m, "b", (0.0, y), (2.0, y - 1.1))
        return translate.to_engine(translate.mesh(m))

    def test_a_slow_load_is_the_static_one(self):
        limits = set()
        for kind in KINDS:
            slow = self._model(kind, SLOW, 20)
            a, b = run(slow)[-1], run(still(slow))[-1]
            u, v = np.asarray(a.displacement), np.asarray(b.displacement)
            assert abs(u - v).max() < 1e-5 * abs(v).max(), kind
            size = max(abs(x[2]) for f in b.bolt_forces for x in f.bars)
            assert size > 0.5, kind                              # kN/m: they work
            for f, g in zip(a.bolt_forces, b.bolt_forces):
                for p, q in zip(f.bars, g.bars):
                    assert abs(p[2] - q[2]) < 2e-5 * size, kind
                    assert p[3:] == q[3:], kind
                    limits.update([kind] if q[3] or q[4] else [])
                for p, q in zip(f.interface, g.interface):
                    assert p[3] == q[3], kind
                    limits.update([kind] if q[3] else [])
            fast = run(self._model(kind, 0.02, 20))[-1]
            assert abs(np.asarray(fast.displacement) - v).max() > 0.05 * abs(v).max()
        assert limits == {"fully_bonded", "interface"}, limits


AT = ((2.0, 4.0), (2.0, 4.25), (2.0, 5.0), (1.0, 5.0))


def lined(duration, steps, formulation=md.EULER_BERNOULLI, names=("1",)) -> md.Model:
    m = edit.add_liner_property(column(duration, steps, names=names), "L", formulation=formulation,
                                components=(md.LinerComponent(E=2.5e7, nu=0.2, thickness=0.3),))
    m = edit.add_liner(m, "L", tm.RIGHT)
    return translate.mesh(edit.add_history_points(m, AT, "muro"))


def ends(eng, out, x, y):
    """(N, V, M) of the liner at a node: the mean of its beams there."""
    got = []
    for b, f in zip(eng.beams, out.beam_forces):
        for k, n in ((0, b.nodes[0]), (3, b.nodes[-1])):
            if abs(eng.nodes[n][0] - x) + abs(eng.nodes[n][1] - y) < 1e-9:
                got.append(f.ends[k:k + 3])
    return np.mean(got, axis=0)


class TestTheHistoriesOfALiner:
    def test_every_step_of_a_slow_load_is_its_static_share(self):
        for formulation in (md.EULER_BERNOULLI, md.TIMOSHENKO):
            eng = translate.to_engine(lined(SLOW, 8, formulation))
            out, static = run(eng)[-1], run(still(eng))[-1]
            rows = out.dynamic.records[:, :, dn.LINER_FIRST:]
            for k, at in enumerate(AT[:3:2]):
                want, got = ends(eng, static, *at), rows[2 * k]
                assert abs(want[2]) > 1.0                        # kN m/m
                size = np.abs(want).max()
                for i, t in enumerate(out.dynamic.times):
                    assert np.abs(got[i] - t / SLOW * want).max() < 1e-4 * size, (formulation, at)
                # and its last step is the end of the stage, exactly
                assert np.abs(got[-1] - ends(eng, out, *at)).max() < 1e-9 * size
            assert np.isnan(rows[3]).all()
            assert np.isfinite(out.dynamic.records[3, :, :dn.LINER_FIRST]).all()
            # between two nodes, between their values
            a, b = ends(eng, out, 2.0, 4.0)[2], ends(eng, out, 2.0, 5.0)[2]
            assert min(a, b) < rows[1, -1, 2] < max(a, b)

    def test_from_one_stage_to_the_next(self):
        first, second = run(translate.to_engine(lined(0.2, 20, names=("1", "2"))))
        a = first.dynamic.records[:3, -1, dn.LINER_FIRST:]
        b = second.dynamic.records[:3, 0, dn.LINER_FIRST:]
        assert np.abs(a - b).max() < 1e-9 * np.abs(a).max() and np.abs(a).max() > 0.1

    def test_in_the_results_the_operation_the_window_and_the_table(self):
        m = lined(0.2, 20)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "m.ogrfem2d"
            ogr_file.write(m, path)
            calc.calculate(m, path, RUST)
            r = calc.open_results(path, m).results
            assert [rd.on_liner(r, k) for k in range(4)] == [True, True, True, False]
            row = next(x for x in rl.rows(r, 0) if abs(x.end[1] - 4.0) < 1e-9)
            after = next(x for x in rl.rows(r, 0) if abs(x.start[1] - 4.0) < 1e-9)
            for c, p, q in (("n", row.n_end, after.n_start), ("v", row.v_end, after.v_start),
                            ("m", row.m_end, after.m_start)):
                h = rd.history(r, 0, c)
                assert abs(h.values[-1] - 0.5 * (p + q)) < 1e-9 * max(1.0, abs(p)), c
            heads = next(csv.reader(x for x in io.StringIO(rd.to_csv(r)) if x[0] != "#"))
            assert "p0_m" in heads and "p2_n" in heads and "p3_m" not in heads and "p3_ux" in heads
            ws = api.workspace()
            pid = api.call(ws, "project_open", path=str(path))["project_id"]
            got = api.call(ws, "history_get", project_id=pid, index=0, channel="m")
            assert got["unit"] == "kN m/m" and abs(got["largest"]) > 0.1
            try:
                api.call(ws, "history_get", project_id=pid, index=3, channel="m")
            except Exception as err:
                assert "on a liner" in str(err)
            else:
                raise AssertionError("a point in the ground gave a moment")
            api.call(ws, "project_close", project_id=pid)

    def test_without_a_liner_nothing_changes(self):
        m = edit.add_history_points(column(0.2, 4), AT, "p")
        out = run(translate.to_engine(translate.mesh(m)))[-1]
        assert out.dynamic.records.shape[2] == dn.LINER_FIRST
