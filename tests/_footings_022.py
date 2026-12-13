# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The footings of Duncan and Chang (1970) for cases 063 and 064 (spec 022,
part F), built for the engine (not a test file: the runner only collects
test_*.py). The values are those of each case's esperado.json, in kPa, m
and kN/m3.

**Case 063** (VER-STR-15; the source's Fig. 19), axisymmetry: the circular
footing of radius a and thickness t on the surface y = 0 of a clay layer
0 <= r <= R, -H <= y <= 0; the clay Duncan-Chang, the footing elastic and
weightless; the radial boundary on rollers, the base fixed; the initial
stress the gravity of a horizontal surface with K = Kz = K0; one stage per
increment of the pressure on the top of the footing.

**Case 064** (VER-STR-14; Figs. 17 and 18), plane strain: half of the
strip of half-width b at depth d, at the bottom of a shaft of width b with
a smooth rigid wall ("a frictionless vertical surface", rollers at x = b
above the footing; no elements inside the shaft); the sand Duncan-Chang
under 0 <= x <= W, -D <= y <= 0 (the footing base at y = 0) and beside the
shaft, b <= x <= W, 0 <= y <= d; the footing of thickness t elastic and
weightless on 0 <= x <= b; x = 0 below the footing and x = W on rollers,
the base fixed. The initial stress: a first stage with the sand elastic
(E = K pa, nu) and its weight, the footing unloaded; then Duncan-Chang from
those stresses, one stage per increment of the pressure on the footing.

The mesh: mesh_structured.rectangle on graded lines (six-node triangles,
alternate diagonals), the elements outside the body taken away and the
nodes renumbered; ``r`` refines it (the family of the study).

Signs: the engine is tension-positive with y up; the settlement and the
pressure are positive downward, here.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from ogr_fem2d.engine import analysis
from ogr_fem2d.engine import initial_stress as ist
from ogr_fem2d.engine import model as m
from ogr_fem2d.engine.mesh_structured import graded, rectangle
from ogr_fem2d.engine.reference.duncan_chang import DuncanChang
from ogr_fem2d.engine.reference.elastic import Elastic

CASES = Path(__file__).resolve().parent.parent / "validacion" / "casos"


def case(name: str) -> dict:
    return json.loads((CASES / name / "esperado.json").read_text(encoding="utf-8"))


def _lines(start: float, end: float, n: int, growth: float = 1.0) -> list[float]:
    return graded(start, end, max(1, n), growth)


def _dc(p: dict) -> DuncanChang:
    return DuncanChang(p["K"], p["Kur"], p["n"], p["Rf"], p["c"], math.radians(p["phi"]),
                       p["pa"], p["E_f"], p["nu"])


class Body:
    """A mesh trimmed to a body, with what the stages need."""

    def __init__(self, xs, ys, keep, footing):
        grid = rectangle(xs, ys, 6, "alternate")
        cx = [sum(grid.nodes[n][0] for n in e[:3]) / 3.0 for e in grid.elements]
        cy = [sum(grid.nodes[n][1] for n in e[:3]) / 3.0 for e in grid.elements]
        kept = [k for k in range(len(grid.elements)) if keep(cx[k], cy[k])]
        used = sorted({n for k in kept for n in grid.elements[k]})
        new = {old: i for i, old in enumerate(used)}
        self.nodes = tuple(grid.nodes[n] for n in used)
        self.elements = tuple(tuple(new[n] for n in grid.elements[k]) for k in kept)
        self.footing = tuple(footing(cx[k], cy[k]) for k in kept)

    def at(self, test) -> list[int]:
        return [i for i, p in enumerate(self.nodes) if test(*p)]

    def node(self, x: float, y: float) -> int:
        return min(range(len(self.nodes)),
                   key=lambda i: (self.nodes[i][0] - x) ** 2 + (self.nodes[i][1] - y) ** 2)

    def top_sides(self, y: float, x_max: float) -> list[tuple[int, int]]:
        """(element, side) of the element sides on y between x = 0 and x_max."""
        out = []
        for e, el in enumerate(self.elements):
            for k in range(3):
                p, q = self.nodes[el[k]], self.nodes[el[(k + 1) % 3]]
                if abs(p[1] - y) < 1e-12 and abs(q[1] - y) < 1e-12 \
                        and max(p[0], q[0]) <= x_max * (1 + 1e-12):
                    out.append((e, k))
        return out


def _restraints(body: Body, rules) -> tuple[m.Restraint, ...]:
    held: dict[int, list[bool]] = {}
    for test, x, y in rules:
        for n in body.at(test):
            f = held.setdefault(n, [False, False])
            f[0], f[1] = f[0] or x, f[1] or y
    return tuple(m.Restraint(n, x, y) for n, (x, y) in sorted(held.items()))


def _pressures(c: dict) -> list[float]:
    load = c["modelo"]["carga"]
    n = round(load["hasta"] / load["incremento"])
    return [load["incremento"] * (k + 1) for k in range(n)]


# ------------------------------------------------------------------ 063
def body_063(c: dict, r: int = 1) -> Body:
    g = c["modelo"]["geometria"]
    a, t, big_r, h = g["a"], g["canto_zapata"], g["R"], g["H"]
    xs = _lines(0.0, a, 4 * r) + _lines(a, big_r, 6 * r, 1.25 ** (1.0 / r))[1:]
    ys = sorted(set([-y for y in _lines(0.0, h, 8 * r, 1.25 ** (1.0 / r))] + _lines(0.0, t, r)))
    return Body(xs, ys, lambda x, y: y < 0.0 or x < a, lambda x, y: y > 0.0)


def model_063(c: dict, r: int = 1, steps: int = 1) -> tuple[m.EngineModel, Body]:
    md_ = c["modelo"]
    clay, footing = md_["arcilla"], md_["zapata"]
    g = md_["geometria"]
    body = body_063(c, r)
    mats = (m.Material(_dc(clay), clay["gamma"]),
            m.Material(Elastic(footing["E"], footing["nu"]), 0.0))
    restraints = _restraints(body, (
        (lambda x, y: x == 0.0, True, False),
        (lambda x, y: abs(x - g["R"]) < 1e-9, True, False),
        (lambda x, y: abs(y + g["H"]) < 1e-9, True, True)))
    top = body.top_sides(g["canto_zapata"], g["a"])
    active = (True,) * len(body.elements)
    stages = tuple(m.Stage(active=active, restraints=restraints, steps=steps, max_cuts=8,
                           line_search=None, regularized=None,
                           edge_loads=tuple(m.EdgeLoad(e, k, (-q, 0.0), (-q, 0.0), normal=True)
                                            for e, k in top))
                   for q in _pressures(c))
    model = m.EngineModel(m.AXISYMMETRIC, body.nodes, body.elements, mats,
                          tuple(1 if f else 0 for f in body.footing), stages)
    k0 = md_["tension_inicial"]["K0"]
    strata = [ist.Stratum(-g["H"] - 1.0, clay["gamma"], k0, k0)]
    coords = ist.integration_point_coordinates(model)
    per = len(coords) // len(body.elements)
    sigma = tuple((0.0, 0.0, 0.0, 0.0) if body.footing[i // per]
                  else ist.gravitational(y, 0.0, strata, m.AXISYMMETRIC)
                  for i, (_x, y) in enumerate(coords))
    return m.EngineModel(**{**model.__dict__, "initial_stresses": sigma}), body


def settlements_063(c: dict, r: int = 1, steps: int = 1, variant=None) -> list[float]:
    """The settlement of the centre of the footing base after each increment
    (positive downward); as far as the stages converged."""
    model, body = model_063(c, r, steps)
    centre = body.node(0.0, 0.0)
    out = []
    try:
        for outcome in analysis.stages(model, *(() if variant is None else (variant,))):
            out.append(-outcome.displacement[2 * centre + 1])
    except Exception as err:                       # noqa: BLE001 - said by the caller
        out.append(err)
    return out


# ------------------------------------------------------------------ 064
def body_064(c: dict, r: int = 1) -> Body:
    g = c["modelo"]["geometria"]
    b, d, w, under, t = (g["b_medio"], g["profundidad"], g["ancho"], g["bajo_zapata"],
                         g["canto_zapata"])
    xs = _lines(0.0, b, 3 * r) + _lines(b, w, 8 * r, 1.25 ** (1.0 / r))[1:]
    below = [-y for y in _lines(0.0, under, 8 * r, 1.25 ** (1.0 / r))]
    above = _lines(0.0, t, r) + _lines(t, d, 6 * r, 1.25 ** (1.0 / r))[1:]
    ys = sorted(set(below + above))
    return Body(xs, ys, lambda x, y: y < 0.0 or x > b or y < t, lambda x, y: 0.0 < y < t and x < b)


def model_064(c: dict, r: int = 1, steps: int = 1) -> tuple[m.EngineModel, Body]:
    md_ = c["modelo"]
    sand, footing = md_["arena"], md_["zapata"]
    g = md_["geometria"]
    b, d, w = g["b_medio"], g["profundidad"], g["ancho"]
    body = body_064(c, r)
    dc = _dc(sand)
    mats = (m.Material(Elastic(dc.k * dc.pa, dc.poisson), sand["gamma"]),
            m.Material(dc, sand["gamma"]),
            m.Material(Elastic(footing["E"], footing["nu"]), 0.0))
    restraints = _restraints(body, (
        (lambda x, y: x == 0.0 and y <= 0.0, True, False),
        (lambda x, y: abs(x - b) < 1e-12 and y >= g["canto_zapata"] - 1e-12, True, False),
        (lambda x, y: abs(x - w) < 1e-9, True, False),
        (lambda x, y: abs(y + g["bajo_zapata"]) < 1e-9, True, True)))
    top = body.top_sides(g["canto_zapata"], b)
    active = (True,) * len(body.elements)
    on = tuple(2 if f else 1 for f in body.footing)
    gravity = m.Stage(active=active, restraints=restraints, steps=1,
                      element_material=tuple(2 if f else 0 for f in body.footing))
    stages = (gravity,) + tuple(
        m.Stage(active=active, restraints=restraints, steps=steps, max_cuts=8, element_material=on,
                line_search=None, regularized=None,
                edge_loads=tuple(m.EdgeLoad(e, k, (-q, 0.0), (-q, 0.0), normal=True)
                                 for e, k in top))
        for q in _pressures(c))
    model = m.EngineModel(m.PLANE_STRAIN, body.nodes, body.elements, mats,
                          tuple(2 if f else 0 for f in body.footing), stages)
    return model, body


def settlements_064(c: dict, r: int = 1, steps: int = 1, variant=None) -> list[float]:
    """The settlement of the centre of the footing base after each increment,
    from the end of the stage of gravity (positive downward)."""
    model, body = model_064(c, r, steps)
    centre = body.node(0.0, 0.0)
    out, start = [], None
    try:
        for k, outcome in enumerate(analysis.stages(model, *(() if variant is None else (variant,)))):
            v = outcome.displacement[2 * centre + 1]
            if k == 0:
                start = v
            else:
                out.append(start - v)
    except Exception as err:                       # noqa: BLE001 - said by the caller
        out.append(err)
    return out
