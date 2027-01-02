# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.215 (spec 042, part C) — the joints and the structures against something
external.

Invariants protected:

* **the closure of Bandis is that of its source** (D16; Jaeger, Cook and
  Zimmerman 2007, Eqs. 12.18-12.20, after Bandis, Lumsden and Barton 1983):
  sigma' = kn d / (1 - d / dm), its inverse and its stiffness, at a point and
  in steps; half the largest closure under sigma' = kn dm;
* the return of a joint that closes so ends on its strength, its tangent is
  the derivative of the return, and with a very large closure it is the
  linear law;
* **a static spring by statics** (D14): on a statically determinate block the
  forces and the displacements of every stage are exact: installed it has no
  force, its force is that of the displacement since then, and taken out
  another takes it; in axisymmetry it is that of the whole ring; in a dynamic
  stage it is the node spring of spec 028; what would do nothing is refused;
* **two blocks close a joint as Bandis's**: p dm / (p + kn dm) (Eq. 12.19);
* **the direct shear of the bench is case 032** (D18): its six laws in closed
  form, by the operation, at the point and between two blocks; at constant
  volume the closed form of the dilatancy; the two levels agree to 1e-8 with
  Bandis and with a residual too.
"""
from __future__ import annotations

import json
import math
import os
import random
import tempfile
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from ogr_fem2d import api  # noqa: E402
from ogr_fem2d.engine import analysis  # noqa: E402
from ogr_fem2d.engine.reference import joint as jt  # noqa: E402
from ogr_fem2d.model import edit as ed  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import ogr_file, stages, translate  # noqa: E402

APP = QApplication.instance() or QApplication([])

D = math.radians
KN, KS, DM = 1.0e4, 5.0e3, 1.0e-3


def _laws(dm=DM):
    return (jt.JointLaw(KN, KS, max_closure=dm),
            jt.JointLaw(KN, KS, jt.MOHR_COULOMB, 0.5, D(30.0), D(8.0), 0.2, max_closure=dm),
            jt.JointLaw(KN, KS, jt.MOHR_COULOMB, 0.5, D(30.0), 0.0, 0.0, max_closure=dm),
            jt.JointLaw(KN, KS, jt.BARTON_BANDIS, jrc=10.0, jcs=100.0, phi_r=D(30.0), psi=D(5.0),
                        max_closure=dm))


def _trials(n=1500, seed=5):
    rnd = random.Random(seed)
    for _ in range(n):
        yield ((rnd.uniform(-20.0, 0.1), rnd.uniform(-8.0, 8.0), 0, 0, 0, 0, 0, 0),
               rnd.uniform(-4e-4, 6e-4), rnd.uniform(-2e-3, 2e-3))


class TestTheClosureOfBandis:
    def test_it_is_that_of_its_source(self):
        law = _laws()[0]
        state = (0.0,) * jt.STATE
        for k in range(1, 19):
            closure = 0.05 * k * DM
            r, one, _ = jt.update_point(law, (0.0,) * jt.STATE, -closure, 0.0, False)
            expected = KN * closure / (1.0 - closure / DM)                     # 12.18
            assert abs(-r.sigma - expected) < 1e-12 * expected
            assert abs(closure - expected * DM / (expected + KN * DM)) < 1e-15   # 12.19
            assert abs(r.tangent[0][0] - KN / (1.0 - closure / DM) ** 2) < 1e-9 * KN * 400
            # in steps, the same
            _r, state, _ = jt.update_point(law, state, -0.05 * DM, 0.0, False)
            assert abs(state[0] - one[0]) < 1e-11 * expected
        half, _n, _ = jt.update_point(law, (0.0,) * jt.STATE, -0.5 * DM, 0.0, False)
        assert abs(half.sigma + KN * DM) < 1e-12 * KN * DM

    def test_the_return_ends_on_the_strength(self):
        for law in _laws()[1:]:
            seen = set()
            for st, dn, ds in _trials():
                r, _new, _ = jt.update_point(law, st, dn, ds, False)
                seen.add(r.mode)
                if r.mode == jt.OPEN:
                    assert r.sigma == r.tau == 0.0
                    continue
                s = (law.cohesion - r.sigma * math.tan(law.phi)
                     if law.criterion == jt.MOHR_COULOMB
                     else jt.barton_strength(-r.sigma, law, False)[0])
                start = jt.closing_jump(law, st[0])
                if r.mode == jt.SLIPPING:
                    assert abs(abs(r.tau) - s) < 1e-9 * max(1.0, s)
                    # the elastic part of the jump is what the slip leaves
                    e = jt.closing_jump(law, r.sigma)
                    assert abs(start + dn - r.slip * math.tan(law.psi) - e) < 1e-12
                else:
                    assert abs(r.tau) <= s + 1e-9
            assert seen == {jt.ELASTIC_MODE, jt.SLIPPING, jt.OPEN}

    def test_the_tangent_is_the_derivative_of_the_return(self):
        h = 1e-10
        for law in _laws():
            for st, dn, ds in _trials(500, seed=9):
                r, _n, _ = jt.update_point(law, st, dn, ds, False)
                for col, (a, b) in enumerate(((h, 0.0), (0.0, h))):
                    p, _n, _ = jt.update_point(law, st, dn + a, ds + b, False)
                    m, _n, _ = jt.update_point(law, st, dn - a, ds - b, False)
                    if p.mode != r.mode or m.mode != r.mode or abs(r.sigma) < 1e-4:
                        continue
                    size = max(abs(v) for row in r.tangent for v in row) + KN
                    assert abs((p.sigma - m.sigma) / (2 * h) - r.tangent[0][col]) < 2e-4 * size
                    assert abs((p.tau - m.tau) / (2 * h) - r.tangent[1][col]) < 2e-4 * size

    def test_a_very_large_closure_is_the_linear_law(self):
        for a, b in zip(_laws(1.0e9), _laws(None)):
            for st, dn, ds in _trials(300, seed=2):
                p, n, _ = jt.update_point(a, st, dn, ds, False)
                q, m, _ = jt.update_point(b, st, dn, ds, False)
                assert p.mode == q.mode
                assert abs(p.sigma - q.sigma) < 1e-8 and abs(p.tau - q.tau) < 1e-8
                assert abs(n[7] - m[7]) < 1e-12


# ------------------------------------------------------------- the springs (D14)
W, H = 2.0, 1.0
LEFT, RIGHT = (0.0, 0.0), (W, 0.0)


def _block(n_stages, factors, analysis=md.PLANE_STRAIN):
    """A block with no weight pressed on its top by 30 kPa at its left end
    and 60 at its right one, times ``factors``; held in x at one corner."""
    ext = md.Boundary("e", md.EXTERNAL, (LEFT, RIGHT, (W, H), (0.0, H)), True)
    names = [str(k + 1) for k in range(n_stages)]
    m = md.Model(analysis=analysis, boundaries=(ext,), default_restraint=md.FREE,
                 materials=(md.Material("m1", "", E=5.0e4, nu=0.3,
                                        initial_loading=md.NO_LOADING),),
                 stages=tuple(md.Stage(s, s) for s in names),
                 assignments=(md.Assignment((0.5 * W, 0.5 * H), "m1", (False,) * n_stages),))
    m = ed.set_mesh_settings(m, kind="uniform", size=0.5)
    ends = (60.0, 30.0) if analysis == md.PLANE_STRAIN else (40.0, 40.0)
    m = ed.add_distributed_load(m, md.Span("e", (W, H), (0.0, H)), *ends)
    for s, f in zip(names, factors):
        m = stages.set_load_factor(m, 0, s, f, True)
    return ed.add_condition(m, md.X, vertex=LEFT) if analysis == md.PLANE_STRAIN else m


def _solved(m):
    m = translate.mesh(m)
    e = translate.to_engine(m)
    return e, analysis.run(e)


def _at(e, outcome, p):                                     # its uy
    return outcome.displacement[2 * e.nodes.index(p) + 1]


#: the reactions of a linear load of 30 at x = 0 and 60 at x = W, by statics
R_LEFT, R_RIGHT = W * (30.0 / 3 + 60.0 / 6), W * (30.0 / 6 + 60.0 / 3)


class TestTheSprings:
    def test_by_statics_through_their_stages(self):
        """Two springs of k1 hold the block; in the second stage the load is
        doubled with two of k2 beside them; in the third those of k1 are
        taken out. A statically determinate block: every number is exact."""
        k1, k2 = 1000.0, 3000.0
        m = _block(3, (1.0, 2.0, 2.0))
        for k, on in ((k1, (True, True, False)), (k2, (False, True, True))):
            for v in (LEFT, RIGHT):
                m = ed.add_condition(m, md.SPRING, vertex=v, ky=k)
                i = len(m.conditions) - 1
                for s, a in zip("123", on):
                    m = stages.set_condition_active(m, i, s, a, True)
        e, out = _solved(m)
        for v, r, a, b in ((LEFT, R_LEFT, 0, 2), (RIGHT, R_RIGHT, 1, 3)):
            u1 = -r / k1
            u2 = u1 - r / (k1 + k2)               # the new spring, from where it is installed
            f1, f2 = k1 * u2, k2 * (u2 - u1)
            u3 = u2 + f1 / k2                     # what the first one held, on the second
            for o, u in zip(out, (u1, u2, u3)):
                assert abs(_at(e, o, v) - u) < 1e-9 * abs(u), (v, _at(e, o, v), u)
            assert abs(out[0].link_values[a][0] + r) < 1e-8 * r and out[0].link_values[b] is None
            assert abs(out[1].link_values[a][0] - f1) < 1e-8 * r
            assert abs(out[1].link_values[b][0] - f2) < 1e-8 * r
            assert abs(out[2].link_values[b][0] + 2 * r) < 1e-8 * r
            assert out[2].link_values[a] is None

    def test_the_whole_ring_in_axisymmetry(self):
        m = _block(1, (1.0,), md.AXISYMMETRIC)
        k = 2.0e4
        m = ed.add_condition(m, md.SPRING, vertex=RIGHT, ky=k)
        e, out = _solved(m)
        total = 40.0 * math.pi * W * W
        assert abs(out[0].link_values[0][0] + total) < 1e-8 * total
        assert abs(_at(e, out[0], RIGHT) + total / k) < 1e-9 * total / k

    def test_in_a_dynamic_stage_it_is_the_spring_of_the_dynamics(self):
        """A static spring of a dynamic stage is its node spring (spec 028)."""
        m = ed.set_dynamics(_block(1, (1.0,)), time_step=1e-3)
        m = replace(m, materials=(replace(m.materials[0], unit_weight=20.0),))
        m = stages.set_stage_dynamic(m, "1", True, 0.03)
        m = ed.add_history_points(m, [(1.0, 0.5)], "p")
        a = b = m
        for v in (LEFT, RIGHT):
            a = ed.add_condition(a, md.SPRING, vertex=v, kx=500.0 if v == RIGHT else 0.0, ky=4e3)
            b = ed.add_dynamic_boundary(b, md.DYN_NODE, vertex=v, ky=4e3,
                                        kx=500.0 if v == RIGHT else 0.0)
        (_e, x), (_f, y) = _solved(a), _solved(b)
        p, q = x[0].dynamic.records, y[0].dynamic.records
        assert abs(q).max() > 0.0 and abs(p - q).max() < 1e-8 * abs(q).max()

    def test_what_would_do_nothing_is_refused(self):
        m = _block(1, (1.0,))
        for kw, word in (({"vertex": LEFT}, "one of them above 0"),
                         ({"vertex": LEFT, "ky": -1.0}, "one of them above 0"),
                         ({"span": md.Span("e"), "ky": 1.0}, "at a vertex")):
            try:
                ed.add_condition(m, md.SPRING, **kw)
            except md.ModelError as err:
                assert word in str(err)
            else:
                raise AssertionError(kw)
        held = ed.add_condition(m, md.SPRING, vertex=LEFT, kx=10.0)        # x is held there
        try:
            translate.to_engine(translate.mesh(held))
        except md.ModelError as err:
            assert "its kx would do nothing" in str(err)
        else:
            raise AssertionError("accepted")

    def test_by_the_operations_the_window_and_the_file(self):
        ws = api.workspace()
        pid = api.call(ws, "project_new", name="a")["project_id"]
        ws.get(pid).project.model = _block(2, (1.0, 1.0))
        k = api.call(ws, "condition_set", project_id=pid, kind="spring", vertex=list(RIGHT),
                     ky=70.0)["condition"]
        api.call(ws, "condition_stage", project_id=pid, condition=k, stage="2", active=False)
        m = ws.get(pid).project.model
        assert (m.conditions[k].ky, m.conditions[k].active) == (70.0, (True, False))
        assert ogr_file.from_dict(ogr_file.to_dict(m)).conditions == m.conditions
        from ogr_fem2d.gui.canvas import marks
        from ogr_fem2d.gui.dialogs.loads import SpringDialog
        assert [x.direction for x in marks.condition_marks(m, 0) if x.kind == md.SPRING] \
            == [(0.0, 70.0)]
        assert not [x for x in marks.condition_marks(m, 1) if x.kind == md.SPRING]
        dlg = SpringDialog(m)
        assert not dlg.ok.isEnabled() and dlg.ok.toolTip()
        dlg.kx.setValue(25.0)
        assert dlg.ok.isEnabled() and dlg.params() == {"kind": "spring", "kx": 25.0, "ky": 0.0}
        dlg.deleteLater()


# ------------------------------------------- Bandis in a model (D16), the bench (D18)
CASE = Path(__file__).resolve().parents[1] / "validacion" / "casos"


def _shear(ws, pid, name, legs, sigma0, **kw):
    return api.call(ws, "joint_shear_run", project_id=pid, property=name, sigma0=sigma0,
                    legs=legs, **kw)


class TestBandisInAModel:
    def test_the_property_through_the_operation_the_window_and_the_file(self):
        from ogr_fem2d.gui.dialogs.joints import JointPropertiesDialog
        ws = api.workspace()
        pid = api.call(ws, "project_new", name="a")["project_id"]
        name = api.call(ws, "joint_property_set", project_id=pid,
                        values={"kn": 1.0e5, "ks": 1.0e5, "max_closure": 1e-3})["property"]
        m = ws.get(pid).project.model
        assert m.joint_properties[0].max_closure == 1e-3
        assert ogr_file.from_dict(ogr_file.to_dict(m)).joint_properties == m.joint_properties
        dlg = JointPropertiesDialog(lambda: m, lambda *a, **k: (None, "no"))
        assert dlg.values()["max_closure"] == 1e-3
        dlg.max_closure.setText("")
        assert dlg.values()["max_closure"] is None
        dlg.deleteLater()
        # and it moves the number (rule 7): the closure under p (Eq. 12.19)
        p, k, dm = 400.0, 1.0e5, 1e-3
        row = _shear(ws, pid, name, [{"normal_value": p, "shear": 0.0, "steps": 1}], p)
        for level in ("point", "element"):
            assert abs(row[level][0]["d_n"] + p * dm / (p + k * dm)) < 1e-10 * dm
        try:
            api.call(ws, "joint_property_set", project_id=pid, property=name,
                     values={"max_closure": 0.0})
        except Exception as err:                                       # the refusal of the operation
            assert "largest closure" in str(err)
        else:
            raise AssertionError("a closure of nought was taken")


class TestTheDirectShear:
    def _property(self, ws, pid, c, v):
        """The joint property of a variant of case 032, in kPa."""
        j = {"kn": 1e3 * c["junta"]["kn"], "ks": 1e3 * c["junta"]["ks"], "psi": v["psi"]}
        if v["ley"] == "mohr_coulomb":
            j.update(cohesion=1e3 * v["c"], phi=v["phi"])
            r = v.get("residual")
            if r:
                j.update(residual=True, residual_cohesion=1e3 * r["c"], residual_phi=r["phi"],
                         residual_tension=1e3 * r["tension"])
        else:
            j.update(jrc=v["jrc"], jcs=1e3 * v["jcs"], phi_r=v["phi_r"], max_angle=v["tope"])
        return api.call(ws, "joint_property_set", project_id=pid, criterion=v["ley"],
                        values=j)["property"]

    def test_it_is_case_032(self):
        case = json.loads((CASE / "032-corte-directo-junta-uniforme" / "esperado.json")
                          .read_text(encoding="utf-8"))
        c, phases = case["modelo"], case["modelo"]["fases"]
        ws = api.workspace()
        pid = api.call(ws, "project_new", name="a")["project_id"]
        for v in case["variantes"]:
            name = self._property(ws, pid, c, v)
            got = _shear(ws, pid, name, [{"normal_value": 1e3 * f["p"], "shear": f["u"],
                                          "steps": 1} for f in phases[1:]], 1e3 * phases[0]["p"])
            assert got["good"] and got["identity"] < 1e-10
            for level in ("point", "element"):
                for row, want in zip(got[level], case["comparaciones"][0]["series"][v["nombre"]],
                                     strict=True):
                    p = -1e3 * want["sigma_n"]
                    jump = max(abs(want["d_n"]), abs(want["d_s"]))
                    assert abs(row["sigma_n"] - p) < 1e-9 * p
                    assert abs(row["tau"] - 1e3 * want["tau"]) < 1e-9 * p, (v["nombre"], level)
                    for a, b in (("d_n", "d_n"), ("d_s", "d_s"), ("plastic_slip", "d_s_plastico")):
                        assert abs(row[a] - want[b]) < 1e-9 * jump, (v["nombre"], level, a)

    def test_at_constant_volume(self):
        """Slipping with d_n held, kn tan psi dl is what the dilatancy
        presses: |tau| = c + sigma' tan phi with sigma' = p + kn tan psi dl
        and tau = ks (d_s - dl)."""
        kn, ks, c, phi, psi, p, ds = 2.0e5, 1.0e5, 20.0, 30.0, 10.0, 300.0, 4e-3
        ws = api.workspace()
        pid = api.call(ws, "project_new", name="a")["project_id"]
        name = api.call(ws, "joint_property_set", project_id=pid, criterion="mohr_coulomb",
                        values=dict(kn=kn, ks=ks, cohesion=c, phi=phi, psi=psi))["property"]
        got = _shear(ws, pid, name, [{"normal": "opening", "normal_value": -p / kn, "shear": ds,
                                      "steps": 8}], p)
        tphi, tpsi = math.tan(D(phi)), math.tan(D(psi))
        dl = (ks * ds - c - p * tphi) / (ks + kn * tphi * tpsi)
        for level in ("point", "element"):
            last = got[level][-1]
            assert abs(last["tau"] - ks * (ds - dl)) < 1e-9 * p
            assert abs(last["sigma_n"] - p - kn * tpsi * dl) < 1e-9 * p
            assert last["state"] == "slipping"
        assert got["good"]

    def test_bandis_the_residual_and_an_open_joint(self):
        ws = api.workspace()
        pid = api.call(ws, "project_new", name="a")["project_id"]
        name = api.call(ws, "joint_property_set", project_id=pid, criterion="barton_bandis",
                        values=dict(kn=1e6, ks=1e6, psi=5.0, residual=True,
                                    max_closure=1e-3))["property"]
        legs = [{"normal_value": 500.0, "shear": 5e-3, "steps": 9},
                {"normal": "opening", "normal_value": 1e-2, "shear": 5e-3, "steps": 4}]
        for element in ("T3", "T6"):
            got = _shear(ws, pid, name, legs, 500.0, element=element)
            assert got["good"], got["identity"]
            assert got["point"][-1]["state"] == "open" and got["point"][9]["residual"]
        try:
            _shear(ws, pid, name, legs + [{"normal_value": 1.0, "shear": 0.0}], 500.0)
        except Exception as err:
            assert "close it first" in str(err)
        else:
            raise AssertionError("an open joint took a stress")

    def test_the_window_and_the_table(self):
        from ogr_fem2d.gui.dialogs.joint_shear import JointShearDialog
        ws = api.workspace()
        pid = api.call(ws, "project_new", name="a")["project_id"]

        def do(op, **kw):
            try:
                return api.call(ws, op, project_id=pid, **kw), None
            except Exception as err:
                return None, str(err)
        empty = JointShearDialog(ws.get(pid).project.model, do)
        assert not empty.calculate_button.isEnabled() and empty.calculate_button.toolTip()
        api.call(ws, "joint_property_set", project_id=pid, criterion="mohr_coulomb",
                 values=dict(kn=1e5, ks=1e5, phi=30.0))
        dlg = JointShearDialog(ws.get(pid).project.model, do)
        assert not dlg.export_button.isEnabled()
        assert dlg.calculate() and dlg.result["good"], dlg.status.text()
        xs, ys = dlg.series("tau")[0][1:]
        assert abs(ys[-1] - 100.0 * math.tan(D(30.0))) < 1e-9 * 100.0 and abs(xs[-1] - 0.01) < 1e-15
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / "corte.csv")
            assert dlg.export(path), dlg.status.text()
            lines = Path(path).read_text(encoding="utf-8").splitlines()
        assert lines[4].startswith("level,leg,step,sigma_n,tau") and len(lines) == 5 + 2 * 21
        dlg.add()
        assert dlg.legs()[1] == dlg.legs()[0] and not dlg.export_button.isEnabled()
        for d in (empty, dlg):
            d.deleteLater()
