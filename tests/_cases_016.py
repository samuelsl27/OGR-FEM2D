# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The models of the cases of spec 016 (not a test file: the runner only
collects test_*.py).

* ``kirsch``: case 034, the hole of a = 1 m in a square of half-side 3 m,
  the external boundary infinite (or fixed), the pole at the centre, the
  field (sigma_x, sigma_y) compression positive in kPa; the graded mesh with
  ``nodes`` on the hole and a window of size ``h`` round it;
* ``tunnel``: case 035, the quarter annulus of case 025 with b = 12.5 m and
  the outer arc infinite, the liner bonded or on an interface with a smooth
  joint (tests/_interface.py);
* ``pile``: case 036, the pile of STR-31 in a block of 20 x 15 m, the stages
  of its head load as factors of its ultimate load;
* ``bolted``: the identity of VER-STR-21 (case 029), its tunnel with the
  outer arc at ``b`` fixed or infinite (tests/_bolted.py);
* ``embankment``: case 037, the embankment of SLP-24 (case 1) with its
  geosynthetic between two joints and its strength reduction.

Units: kPa, kN, m (034, 036, 037); MPa, m (035 and STR-21, as cases 025 and 029).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import replace

import _interface
import _lined
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.initial_stress import Stratum
from ogr_fem2d.engine.mesh_radial import quarter_annulus
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import model as md
from ogr_fem2d.model import stages as mst

B = md.Boundary


# ------------------------------------------------------------- case 034
def kirsch(field, nodes=64, h=0.2, infinite=True) -> md.Model:
    sx, sy = field
    hole = B("hole", md.EXCAVATION, ((1.0, 0.0), (0.0, 1.0), (-1.0, 0.0), (0.0, -1.0)), True,
             tuple(md.SegmentAttr(k, (0.0, 0.0)) for k in range(4)), name="Hueco")
    ext = B("ext", md.EXTERNAL, ((-3.0, -3.0), (3.0, -3.0), (3.0, 3.0), (-3.0, 3.0)), True,
            name="Exterior")
    return md.Model(
        boundaries=(ext, hole),
        materials=(md.Material("rock", "Roca", 1.0e7, 0.2),),
        stages=(md.Stage("1", "Inicial"), md.Stage("2", "Excavado")),
        assignments=(md.Assignment((2.0, 0.0), "rock", (False, False)),
                     md.Assignment((0.0, 0.0), "rock", (False, True))),
        field=md.ConstantField(sx, sy, 0.2 * (sx + sy), 0.0),
        default_restraint=md.INFINITE if infinite else md.XY, infinite_pole=(0.0, 0.0),
        mesh_settings=g.MeshSettings(boundary_nodes=nodes, nodes_per_element=6, windows=(
            g.Window(((-2.0, -2.0), (2.0, -2.0), (2.0, 2.0), (-2.0, 2.0)), h),)))


# ------------------------------------------------------------- case 035
def tunnel(variant: str, n_theta=16, n_radial=16, growth=1.07, b=12.5):
    """(engine model) bonded ("sin_deslizamiento") or on a smooth interface
    ("deslizamiento_total"), the outer arc infinite."""
    orig = _lined.tunnel

    def fixed_mesh(**kw):
        kw.update(b=b, n_radial=n_radial, n_theta=n_theta, growth=growth)
        return orig(**kw)
    _interface._lined.tunnel = fixed_mesh
    try:
        if variant == "sin_deslizamiento":
            _mesh, eng = _interface.bonded(n_theta, b)
        else:
            _mesh, eng = _interface.interface(1e8, 0.0, n_theta, b)
    finally:
        _interface._lined.tunnel = orig
    mesh = quarter_annulus(2.5, b, n_radial, n_theta, growth)
    out = mesh.outer
    sides = [(out[2 * j], out[2 * j + 2], out[2 * j + 1]) for j in range(n_theta)]
    owner = lambda s: next(e for e, el in enumerate(eng.elements) if set(s) <= set(el))
    outer = set(out)
    rollers = [em.Restraint(q, abs(eng.nodes[q][0]) < 1e-12, abs(eng.nodes[q][1]) < 1e-12)
               for q in (out[0], out[-1])]
    stages = tuple(replace(s, restraints=tuple(sorted(
        [r for r in s.restraints if r.node not in outer] + rollers, key=lambda r: r.node)))
        for s in eng.stages)
    return replace(eng, stages=stages, infinites=tuple(em.Infinite(s, owner(s)) for s in sides),
                   infinite_pole=(0.0, 0.0))


# ------------------------------------------------------------- STR-21
def bolted(kind, b=6.0, n_radial=8, n_theta=36, growth=1.12, infinite=True):
    """(mesh, engine model): the tunnel of case 029 from r = 1 to ``b``; with
    ``infinite`` its outer arc infinite (rollers kept at its two ends), the
    pole at the centre. With growth 1.12, 8 rings reach 6 m with the radii
    of the first 8 of case 029 (24 rings to 50 m)."""
    import _bolted
    mesh, eng = _bolted.tunnel(kind, n_radial, n_theta, growth, b)
    if not infinite:
        return mesh, eng
    out = mesh.outer
    sides = [(out[2 * j], out[2 * j + 2], out[2 * j + 1]) for j in range(n_theta)]
    owner = lambda s: next(e for e, el in enumerate(eng.elements) if set(s) <= set(el))
    outer = set(out)
    rollers = [em.Restraint(q, abs(eng.nodes[q][0]) < 1e-12, abs(eng.nodes[q][1]) < 1e-12)
               for q in (out[0], out[-1])]
    stages = tuple(replace(s, restraints=tuple(sorted(
        [r for r in s.restraints if r.node not in outer] + rollers, key=lambda r: r.node)))
        for s in eng.stages)
    return mesh, replace(eng, stages=stages, infinites=tuple(em.Infinite(s, owner(s)) for s in sides),
                         infinite_pole=(0.0, 0.0))


# ------------------------------------------------------------- case 036
QS, QB = 271.4342981, 222.0      # kN per pile (spec/completed/016-.../fuste_coulomb.py)


def pile(factors, tip: bool, h=0.5, W=10.0, H=15.0) -> md.Model:
    ext = B("ext", md.EXTERNAL, ((-W, -H), (W, -H), (W, 0.0), (0.0, 0.0), (-W, 0.0)), True)
    m = md.Model(
        boundaries=(ext,),
        materials=(md.Material("soil", "Suelo", 2.8125e6, 0.40625, 20.0, md.FIELD_AND_BODY),),
        assignments=(md.Assignment((5.0, -5.0), "soil", (False,)),),
        field=md.GravityField(0.0, (Stratum(-H - 1.0, 20.0, 1.0, 1.0),)),
        conditions=(md.Condition(md.FREE, md.Span("ext", (W, 0.0), (-W, 0.0)), active=(True,)),
                    md.Condition(md.X, md.Span("ext", (W, -H), (W, 0.0)), active=(True,)),
                    md.Condition(md.X, md.Span("ext", (-W, 0.0), (-W, -H)), active=(True,))),
        mesh_settings=g.MeshSettings(boundary_nodes=60, nodes_per_element=6, windows=(
            g.Window(((-1.5, -8.5), (1.5, -8.5), (1.5, 0.0), (-1.5, 0.0)), h),)))
    for k in range(1, len(factors) + 1):
        m = mst.insert_stage(m, len(m.stages), str(k + 1), f"Q {k}")
    m = ed.add_joint_property(m, None, criterion="mohr_coulomb", kn=2.8125e7, ks=2.8125e6,
                              cohesion=0.0, phi=10.0)
    m = ed.add_liner_property(m, "pile", components=(md.LinerComponent(
        E=8e7, nu=0.3, area=math.pi / 4, inertia=math.pi / 64),))
    tipargs = dict(tip_stiffness=2.8125e7, tip_resistance=QB) if tip else {}
    m = ed.add_pile(m, "pile", "j1", [(0.0, 0.0), (0.0, -7.0)], spacing=15.0, diameter=1.0,
                    **tipargs)
    q = QS + (QB if tip else 0.0)
    heads = ((0.0, 0.0),) + tuple((0.0, -f * q) for f in factors)
    return replace(m, piles=(replace(m.piles[0], head_loads=heads),))


# ------------------------------------------------------------- case 037
EXT_037 = ((-50, -24), (40, -24), (40, -18), (40, -7), (40, -3), (40, -1), (40, 0), (0, 0), (-1.23, 1), (-8.61, 7), (-31.915, 7), (-35.605, 4), (-50, 4), (-50, 1), (-50, 0), (-50, -1), (-50, -3), (-50, -7), (-50, -18))
LINES_037 = (((-50, 1), (-1.23, 1)), ((-50, 0), (0, 0)), ((-50, -1), (40, -1)),
             ((-50, -3), (40, -3)), ((-50, -7), (40, -7)), ((-50, -18), (40, -18)))
#: (id, c kPa, phi deg, gamma kN/m3, a point inside)
MATS_037 = (("upper", 0.0, 35.0, 21.9, (-20, 4)), ("lower", 0.0, 33.0, 17.2, (-20, 0.5)),
            ("clay1", 43.0, 0.0, 18.0, (10, -0.5)), ("clay2", 31.0, 0.0, 16.6, (10, -2)),
            ("clay3", 30.0, 0.0, 13.5, (10, -5)), ("clay4", 32.0, 0.0, 17.0, (10, -12)),
            ("clay5", 32.0, 0.0, 17.5, (10, -21)))


def embankment(h=1.0, geosynthetic=True, J=20000.0) -> md.Model:
    pts = lambda line: tuple((float(x), float(y)) for x, y in line)
    bs = (B("ext", md.EXTERNAL, pts(EXT_037), True),) + tuple(
        B(f"m{k}", md.MATERIAL, pts(line), False) for k, line in enumerate(LINES_037))
    mats = tuple(md.Material(i, i, 10000.0, 0.3, unit_weight=gam, initial_loading=md.BODY_FORCE,
                             law=md.MOHR_COULOMB, cohesion=c, phi=phi, psi=phi, ssr=True)
                 for i, c, phi, gam, _p in MATS_037)
    conds = (md.Condition(md.X, md.Span("ext", (40.0, -24.0), (40.0, 0.0)), active=(True,)),
             md.Condition(md.X, md.Span("ext", (-50.0, 4.0), (-50.0, -24.0)), active=(True,)),
             md.Condition(md.FREE, md.Span("ext", (40.0, 0.0), (-50.0, 4.0)), active=(True,)))
    m = md.Model(boundaries=bs, materials=mats, stages=(md.Stage("1", "Peso propio"),),
                 assignments=tuple(md.Assignment(tuple(map(float, p)), i, (False,))
                                   for i, _c, _f, _g, p in MATS_037),
                 conditions=conds,
                 mesh_settings=g.MeshSettings(kind="uniform", size=h, nodes_per_element=6),
                 ssr=md.SsrSettings(active=True, tolerance=0.01))
    if not geosynthetic:
        return m
    m = ed.add_joint_property(m, None, criterion="mohr_coulomb", kn=1e5, ks=1e4, cohesion=0.0,
                              phi=30.96)
    m = ed.add_liner_property(m, "geo", formulation=md.GEOSYNTHETIC, tensile_stiffness=J,
                              tensile_strength=200.0)
    return ed.add_interface(m, "geo", [(-50.0, 0.9), (-1.107, 0.9)], "j1", "j1",
                            open_start=True, open_end=True)
