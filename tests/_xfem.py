# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Models with XFEM joints for the engine (spec 031), not a test file: the
runner only collects test_*.py.

``square``: a structured mesh of the rectangle [0, width] x [0, height]
(``engine.mesh_structured.rectangle``), the XFEM joints laid on it
(``mesh.xfem.enrich``) and turned into the engine's input
(``model.xfem.to_engine``). ``patch``: that mesh with v = 0 on its base
(on the copies whose piece borders it, spec 031, D9) and u = 0 at its first
node, a pressure p on its top and elastic joints: under a uniform stress
the exact solution is in the space (spec 031, plan, "Lo que se deduce").

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from dataclasses import dataclass

from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.mesh_structured import rectangle
from ogr_fem2d.engine.reference import joint as jt
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.mesh import xfem as xf
from ogr_fem2d.model import xfem as mx


@dataclass(frozen=True)
class Square:
    nodes: tuple            # of the mesh
    elements: tuple         # of the mesh
    en: xf.Enrichment
    ex: mx.EngineXfem
    npe: int


def square(lines, npe: int = 3, nx: int = 5, ny: int = 5, width: float = 1.0,
           height: float = 1.0, tau: float = xf.TAU, laws=None, slips=None) -> Square:
    xs = [width * i / nx for i in range(nx + 1)]
    ys = [height * j / ny for j in range(ny + 1)]
    raw = rectangle(xs, ys, npe, "alternate")
    en = xf.enrich(raw.nodes, raw.elements, lines, tau)
    n = len(lines)
    ex = mx.to_engine(en, npe, laws or [0] * n, slips or [0] * n)
    return Square(tuple(raw.nodes), tuple(raw.elements), en, ex, npe)


def sides_on(s: Square, test):
    """(element, side, corner a, corner b, middle node or None) of every side
    of the mesh whose two corners pass ``test``."""
    out = []
    for e, el in enumerate(s.elements):
        for k in range(3):
            a, b = el[k], el[(k + 1) % 3]
            if test(s.nodes[a]) and test(s.nodes[b]):
                out.append((e, k, a, b, el[3 + k] if s.npe == 6 else None))
    return out


def held_on(s: Square, test, x: bool, y: bool, first_x: int | None = None) -> list[em.Restraint]:
    """Restraints on the sides that pass ``test``, on the nodes and the copies
    that border them (spec 031, D9); ``first_x``, a node also held in x."""
    held: dict[int, list[bool]] = {}
    for _e, _k, a, b, mid in sides_on(s, test):
        for n in (a, b) + ((mid,) if mid is not None else ()):
            for c in s.en.bordering(n, (a, b)):
                h = held.setdefault(c, [False, False])
                h[0] |= x
                h[1] |= y
    if first_x is not None:
        held.setdefault(first_x, [False, False])[0] = True
    return [em.Restraint(n, *f) for n, f in sorted(held.items())]


def patch(s: Square, p: float = 100.0, kn: float = 500.0, ks: float = 300.0, xfem_active=None,
          law=None, steps: int = 1, young: float = 1000.0, nu: float = 0.25,
          unit_weight: float = 0.0, stages=None) -> em.EngineModel:
    """The patch: base on rollers, the first node held in x, the pressure p on
    the top, elastic joints (kn, ks) or ``law``."""
    n_el = len(s.ex.elements)
    restraints = held_on(s, lambda q: abs(q[1]) < 1e-12, False, True,
                         first_x=min(n for n, q in enumerate(s.nodes) if abs(q[1]) < 1e-12
                                     and abs(q[0]) < 1e-12))
    top = max(q[1] for q in s.nodes)
    edges = tuple(em.EdgeLoad(e, k, (-p, 0.0), (-p, 0.0), True)
                  for e, k, *_r in sides_on(s, lambda q: abs(q[1] - top) < 1e-12))
    stage = em.Stage((True,) * n_el, tuple(restraints), edge_loads=edges, steps=steps,
                     tolerance=1e-11, max_iterations=20, xfem_active=xfem_active)
    return em.EngineModel(
        em.PLANE_STRAIN, s.ex.nodes, s.ex.elements,
        (em.Material(Elastic(young, nu), unit_weight=unit_weight),), (0,) * n_el,
        stages or (stage,), joint_laws=(law or jt.JointLaw(kn, ks),),
        cut_elements=s.ex.cut_elements, xfem_segments=s.ex.segments,
        xfem_separated=s.ex.separated, n_xfem_joints=s.ex.n_joints)
