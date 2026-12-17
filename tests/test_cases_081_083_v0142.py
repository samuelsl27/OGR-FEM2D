# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.142 (spec 031, T9; D21) — the cases of the XFEM joints, the joints of
the cases 030 to 032 cutting the elements (validacion/casos/081-…, 082-…,
083-…), with the meshes of their studies.

Invariants protected:

* **case 081, VER-STR-28** (a validation, Kirsch): the joint of case 030
  cutting the six-node triangles of a quarter annulus with no line of nodes
  at 32 degrees; sigma_n and tau at every point within 10 a, within the
  tolerances of case 030, the joint of the card and the nearly rigid one,
  with the mesh of its study (100 x 352: the middle points of the stretches
  converge slower than their ends, esperado.json);
* **case 082, VER-STR-06 and VER-STR-27** (a validation, Jaeger, Cook and
  Zimmerman 2007, Eq. 3.28): the column of case 031 meshed without the
  joint, which cuts the elements: STR-06 converges at (1 - tol) sigma_1 and
  fails before (1 + tol) sigma_1; the plateau of STR-27 within 0.5 %;
* **case 083, VER-JNT-23** (an identity of the law): the uniform direct
  shear of case 032 with the joint across the middle of a row of elements,
  every point against the law in closed form within 1e-5.
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import json
import math
import sys
from pathlib import Path

import test_cases_030_033_v0057 as c015
from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.engine.mesh_radial import quarter_annulus
from ogr_fem2d.engine.mesh_structured import rectangle
from ogr_fem2d.engine.reference import joint as jt
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.engine.reference.solver import INCREMENT_FAILURES
from ogr_fem2d.mesh import xfem as xf
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import translate
from ogr_fem2d.model import xfem as mx

CASES = Path(__file__).resolve().parents[1] / "validacion" / "casos"
_CHECKS = Path(__file__).resolve().parents[1] / "spec" / "completed" / "015-juntas" / "comprobaciones"
if str(_CHECKS) not in sys.path:
    sys.path.insert(0, str(_CHECKS))
import kirsch_junta  # noqa: E402


def _case(name):
    return json.loads((CASES / name / "esperado.json").read_text(encoding="utf-8"))


def _held(raw, en, groups) -> list[em.Restraint]:
    """Restraints on the sides of the mesh with both corners in a group, on
    the nodes and the copies that border them (spec 031, D25)."""
    held: dict[int, list[bool]] = {}
    for nodes, x, y in groups:
        nodes = set(nodes)
        for el in raw.elements:
            k_sides = 3
            for k in range(k_sides):
                p, q = el[k], el[(k + 1) % 3]
                if p in nodes and q in nodes:
                    mids = (el[3 + k],) if len(el) == 6 else ()
                    for n in (p, q) + mids:
                        for c in en.bordering(n, (p, q)):
                            h = held.setdefault(c, [False, False])
                            h[0] |= x
                            h[1] |= y
    return [em.Restraint(k, *f) for k, f in sorted(held.items())]


# ------------------------------------------------------------------- 081
def _tunnel(case, kn):
    c, mesh = case["modelo"], case["modelo"]["malla"]
    a, b = c["geometria"]["a"], c["geometria"]["b"]
    beta = math.radians(c["geometria"]["beta_grados"])
    raw = quarter_annulus(a, b, mesh["n_radial"], mesh["n_theta"], mesh["crecimiento"], 6)
    line = [(a * math.cos(beta), a * math.sin(beta)), (b * math.cos(beta), b * math.sin(beta))]
    en = xf.enrich(raw.nodes, raw.elements, [line])
    ex = mx.to_engine(en, 6, [0], [0])
    held = _held(raw, en, [(raw.x_axis, False, True), (raw.y_axis, True, False),
                           (raw.outer, True, True)])
    n = len(ex.elements)
    rock, field = c["roca"], c["campo"]
    sx, sy = -field["sigma_h"], -field["sigma_v"]
    stage = em.Stage((True,) * n, tuple(held), steps=1, tolerance=1e-9, max_iterations=5)
    m = em.EngineModel(em.PLANE_STRAIN, ex.nodes, ex.elements,
                       (em.Material(Elastic(rock["E"], rock["nu"])),), (0,) * n, (stage,),
                       joint_laws=(jt.JointLaw(kn, kn),), cut_elements=ex.cut_elements,
                       xfem_segments=ex.segments, xfem_separated=ex.separated,
                       n_xfem_joints=ex.n_joints)
    field_stress = ((sx, sy, rock["nu"] * (sx + sy), 0.0),) * m.n_points
    return em.EngineModel(**{**{f: getattr(m, f) for f in m.__dataclass_fields__},
                             "initial_stresses": field_stress}), a


class TestCase081:
    @registro.caso("081-junta-tunel-kirsch-xfem")
    def test_the_tractions_of_the_joint_against_kirsch(self):
        case = _case("081-junta-tunel-kirsch-xfem")
        tmax = case["comparaciones"][0]["max_abs_tau"]
        for v in case["variantes"]:
            tol = case["tolerancias"][v["nombre"]]
            m, a = _tunnel(case, v["kn"])
            out = analysis.run(m, RUST)[0]
            registro.mide(out)
            seen = 0
            for sg, vs in zip(m.xfem_segments, out.joint_values[len(m.joints):]):
                (x0, y0), (x1, y1) = sg.start, sg.end
                for (x, y), got in zip(((x0, y0), (x1, y1), ((x0 + x1) / 2, (y0 + y1) / 2)), vs):
                    r = math.hypot(x, y)
                    if r > 10.0 * a * (1.0 + 1e-12):
                        continue
                    sn, tau = kirsch_junta.joint(r)
                    assert abs(got[0] / sn - 1.0) <= tol["sigma_n"]["valor"], (v, r, got)
                    wall = r < 1.001 * a
                    limit = (tol["tau"].get("en_la_pared", tol["tau"]["valor"]) if wall
                             else tol["tau"]["valor"])
                    assert abs(got[1] - tau) <= limit * tmax, (v["nombre"], r, got, tau)
                    seen += 1
            assert seen >= 100, seen


# ------------------------------------------------------------------- 082
def _column_082(case, v):
    mm, s1, unit = c015._column_031(case, v)
    return translate.mesh(ed.set_joint(mm, 0, xfem=True)), s1, unit


class TestCase082:
    @registro.caso("082-columna-con-junta-xfem")
    def test_str06_by_load_as_the_card(self):
        case = _case("082-columna-con-junta-xfem")
        for v in case["variantes"]:
            if not v["nombre"].startswith("str06"):
                continue
            mm, _s1, _unit = _column_082(case, v)
            assert translate.context(mm).xfem.enrichment.cut
            solved = []
            try:
                for out in analysis.stages(translate.to_engine(mm), RUST):
                    solved.append(out)
            except INCREMENT_FAILURES as err:
                failed = err
            else:
                failed = None
            assert len(solved) == 3 and failed is not None, (v["nombre"], len(solved))

    @registro.caso("082-columna-con-junta-xfem")
    def test_str27_the_plateau_of_the_reaction(self):
        case = _case("082-columna-con-junta-xfem")
        w = case["modelo"]["geometria"]["ancho"]
        h = case["modelo"]["geometria"]["alto"]
        for v in case["variantes"]:
            if not v["nombre"].startswith("str27"):
                continue
            mm, s1, _unit = _column_082(case, v)
            m = translate.to_engine(mm)
            top = [n for n, (_x, y) in enumerate(m.nodes) if abs(y - h) < 1e-9]
            for out in analysis.run(m, RUST)[-2:]:
                got = -sum(out.reactions.get(n, (0.0, 0.0))[1] for n in top) / w
                registro.mide(got)
                assert abs(got / s1 - 1.0) <= v["tolerancia"], (v["nombre"], got, s1)


# ------------------------------------------------------------------- 083
class TestCase083:
    @registro.caso("083-corte-directo-junta-uniforme-xfem")
    def test_every_point_follows_the_law(self):
        case = _case("083-corte-directo-junta-uniforme-xfem")
        c, tol = case["modelo"], case["tolerancia_relativa"]
        width, height = c["geometria"]["bloque"]
        series = case["comparaciones"][0]["series"]
        rock = em.Material(Elastic(c["bloques"]["E"], c["bloques"]["nu"]))
        for npe in (3, 6):
            # five rows over the two blocks: the joint at y = height is in
            # the middle of the third
            xs = [width * i / 2 for i in range(3)]
            ys = [2.0 * height * j / 5 for j in range(6)]
            raw = rectangle(xs, ys, npe, "alternate")
            en = xf.enrich(raw.nodes, raw.elements, [[(-0.1, height), (width + 0.1, height)]])
            assert en.cut and not en.merged
            ex = mx.to_engine(en, npe, [0], [0])
            # a node and its copies by side; the copies of the stretches by their
            # face (the plus one, on the left of the joint, is above): the mid-side
            # nodes of the cut row are on the joint itself
            below = {n for n, (_x, y) in enumerate(ex.nodes)
                     if (y < height) == (en.origin[n] == n)}
            for sg in en.segments:
                below |= set(sg.minus)
                below -= set(sg.plus) - set(sg.minus)
            above = set(range(len(ex.nodes))) - below
            base = {n for n in below if abs(ex.nodes[n][1]) < 1e-12}
            top = [(e, k) for e, el in enumerate(raw.elements) for k in range(3)
                   if abs(raw.nodes[el[k]][1] - 2 * height) < 1e-12
                   and abs(raw.nodes[el[(k + 1) % 3]][1] - 2 * height) < 1e-12]
            n_el = len(ex.elements)
            stages = []
            for f in c["fases"]:
                held = tuple(em.Restraint(n, True, n in base) for n in sorted(below))
                slid = tuple(em.ImposedDisplacement(n, 0, f["u"]) for n in sorted(above))
                load = tuple(em.EdgeLoad(e, k, (-f["p"], 0.0), (-f["p"], 0.0), True)
                             for e, k in top)
                stages.append(em.Stage((True,) * n_el, held, slid, edge_loads=load))
            for v in case["variantes"]:
                m = em.EngineModel(em.PLANE_STRAIN, ex.nodes, ex.elements, (rock,), (0,) * n_el,
                                   tuple(stages), joint_laws=(c015._law_032(c, v),),
                                   cut_elements=ex.cut_elements, xfem_segments=ex.segments,
                                   xfem_separated=ex.separated, n_xfem_joints=ex.n_joints)
                for out, want in zip(analysis.run(m, RUST), series[v["nombre"]], strict=True):
                    p = -want["sigma_n"]
                    jump = max(abs(want["d_n"]), abs(want["d_s"]))
                    keys = ("sigma_n", "tau", "d_n", "d_s", "d_s_plastico")
                    scale = (p, p, jump, jump, jump)
                    for values in out.joint_values:
                        for got in values:
                            for k, key in enumerate(keys):
                                err = abs(got[k] - want[key]) / scale[k]
                                registro.mide(err)
                                assert err <= tol, (npe, v["nombre"], want["fase"], key,
                                                    got[k], want[key])
