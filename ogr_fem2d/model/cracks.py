# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The zone of tension cracks and the water in it (spec 020, D2-D4).

A boundary of kind ``tension_crack`` is an open polyline with x strictly
monotonic that parts the regions like a material boundary (the mesh follows
it). **The zone** is the elements whose centroid lies above one of them,
within its stretch of x. In the zone:

* the tension cut-off of Mohr-Coulomb is 0 (and its residual one), point by
  point, where the point's cohesion is > 0 (with c = 0 the apex already gives
  no tension, and spec 008's rule sigma_t < c cot(phi) refuses a cut-off at
  it); d of the power curve is 0; any other law is refused (it has no such
  cut-off);
* the water of its crack (``model.TensionCrack``; dry when none is given):
  the level y_w(x) in the vertical of x between the bottom of the crack (the
  polyline) and its top (the ground of the stage), by the core's
  ``TensionCrackProperties.water_level_at``; or up to a water table or a
  piezometric line of the model that the crack names (spec 041, D3), held
  between the bottom and the top too, and refused where that surface does not
  cover the zone (spec 010, D11: the core would take the crack for dry); the
  pressure gamma_w (y_w - y)
  below it; where the point has a pressure already, the larger of the two.
  With sigma'_1 <= 0 in the zone (tension positive), the total stress normal
  to any plane is <= -p: the water pushes the faces of the cracks that open
  with p, Hoek's (2023) V = 1/2 gamma_w z_w^2 summed along the vertical (D3).

Author: Samuel Sáez López
"""
from __future__ import annotations

from dataclasses import dataclass

from ..engine import topology as tp

import numpy as np
from ogr_core.geometry.primitives import Polyline, Vertex
from ogr_core.geometry.tension_crack import TensionCrackProperties, WaterLevelMode

from ..engine.model import Problem
from . import model as md


def y_on(vertices, x: float) -> float | None:
    """The polyline's y at x (linear between vertices, x strictly monotonic),
    None outside its stretch of x."""
    pts = sorted(vertices)
    if not pts or x < pts[0][0] or x > pts[-1][0]:
        return None
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return pts[-1][1]


def cracks(m: md.Model) -> list[tuple[md.Boundary, md.TensionCrack]]:
    """Every crack line with its water (a dry one where none is given)."""
    given = {c.boundary: c for c in m.tension_cracks}
    return [(b, given.get(b.id, md.TensionCrack(b.id)))
            for b in m.boundaries if b.kind == md.TENSION_CRACK]


def zone(m: md.Model, nodes, elements) -> tuple[int | None, ...]:
    """For every element, the index (in ``cracks``) of the crack whose zone
    holds it, by its centroid, or None."""
    lines = cracks(m)
    out = []
    for el in elements:
        cx, cy = tp.centroid(nodes, el)
        found = None
        for i, (b, _c) in enumerate(lines):
            y = y_on(b.vertices, cx)
            if y is not None and cy > y:
                found = i
                break
        out.append(found)
    return tuple(out)


def properties(c: md.TensionCrack) -> TensionCrackProperties:
    """The core's description of the water of a crack."""
    return TensionCrackProperties(mode=WaterLevelMode(c.water), percent_filled=c.percent,
                                  elevation=0.0 if c.elevation is None else c.elevation,
                                  depth=0.0 if c.depth is None else c.depth,
                                  piezo_id=c.surface if c.water == md.CRACK_PIEZOMETRIC else None)


@dataclass(frozen=True)
class _Surface:
    """A water surface as ``water_level_at`` takes it: with a ``polyline``."""
    polyline: Polyline


def surfaces_of(m: md.Model, c: md.TensionCrack) -> dict:
    """The surface a crack names, as the arguments of the core's
    ``water_level_at`` (spec 041, D3); empty for the other modes."""
    if c.surface is None:
        return {}
    found = _Surface(Polyline([Vertex(*v) for v in m.water_surface(c.surface).vertices]))
    if c.water == md.CRACK_WATER_TABLE:
        return {"water_table": found}
    return {"piezos": {c.surface: found}}


def _refuse_uncovered(m: md.Model, k: int, rows) -> None:
    """ModelError when the surface of a crack does not reach a point of its
    zone (spec 041, D3): ``rows``, (crack, x) of every point with water."""
    out = {}
    for c, x in rows:
        if c.surface is None or c.boundary in out:
            continue
        if y_on(m.water_surface(c.surface).vertices, x) is None:
            out[c.boundary] = Problem(
                "crack", f"stage {m.stages[k].id!r}, water of the tension crack {c.boundary!r}",
                f"the water surface {c.surface!r} does not cover x = {x:.6g}, in the zone of the "
                "crack: draw it over the whole zone (spec 041, D3)")
    if out:
        raise md.ModelError(list(out.values()))


def has_water(m: md.Model) -> bool:
    return any(c.water != md.CRACK_DRY for _b, c in cracks(m))


def zone_values(m: md.Model, base, in_zone, used, values: dict) -> dict:
    """``values`` ({material index: [(engine name, values per point)]}, from
    the variations) with the zone's: for every material used by an element
    of the zone, tension and residual_tension 0 where its cohesion is > 0
    (Mohr-Coulomb), d 0 (the power curve). ModelError for another law."""
    if not any(z is not None for z in in_zone):
        return values
    problems = []
    out = {k: list(rows) for k, rows in values.items()}
    for k, elements in used.items():
        mat = m.materials[k]
        zoned = [e for e in elements if in_zone[e] is not None]
        if not zoned:
            continue
        if mat.law not in (md.MOHR_COULOMB, md.POWER_CURVE):
            problems.append(Problem(
                "crack", f"material {mat.id!r}",
                f"its law {mat.law!r} is in the zone of a tension crack, which takes the "
                "tension of Mohr-Coulomb or d of the power curve to nought (spec 020, D2): "
                "another law has no such cut-off"))
            continue
        rows = dict(out.get(k, []))
        cohesion = rows.get("cohesion")
        names = (("tension", "residual_tension") if mat.law == md.MOHR_COULOMB else ("d",))
        for name in names:
            if name == "residual_tension" and mat.residual_cohesion is None:
                continue
            column = list(rows.get(name, [None] * base.n_points))
            for e in zoned:
                for g in base.points_of(e):
                    if name == "d":
                        column[g] = 0.0
                        continue
                    c = cohesion[g] if cohesion is not None and cohesion[g] is not None \
                        else (mat.cohesion if name == "tension" else mat.residual_cohesion)
                    if c is not None and c > 0.0:
                        column[g] = 0.0
            rows[name] = column
        out[k] = list(rows.items())
    if problems:
        raise md.ModelError(problems)
    return out


def stage_pressures(m: md.Model, base, k: int, active, xy, pressures, in_zone):
    """The pressures of stage ``k`` with the water of the cracks: in the zone,
    the larger of the point's and gamma_w (y_w - y)."""
    lines = cracks(m)
    if not any(c.water != md.CRACK_DRY for _b, c in lines):
        return pressures
    from .water import _Mesh
    elem = base.point_elements()
    gamma_w = m.water.gamma_w
    points = [g for g in range(base.n_points) if active[elem[g]]
              and in_zone[elem[g]] is not None
              and lines[in_zone[elem[g]]][1].water != md.CRACK_DRY]
    if not points:
        return pressures
    _refuse_uncovered(m, k, [(lines[in_zone[elem[g]]][1], xy[g][0]) for g in points])
    named = {c.boundary: surfaces_of(m, c) for _b, c in lines}
    ground = _Mesh(base, active).ground([xy[g][0] for g in points])
    out = list(pressures) if pressures is not None else [0.0] * base.n_points
    for g, top in zip(points, ground):
        b, c = lines[in_zone[elem[g]]]
        x, y = xy[g]
        bottom = y_on(b.vertices, x)
        if bottom is None or np.isnan(top):
            continue
        level = properties(c).water_level_at(x, float(top), bottom, **named[c.boundary])
        p = gamma_w * (level - y)
        if p > out[g]:
            out[g] = p
    return tuple(out)
