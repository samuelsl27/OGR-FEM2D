# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The parameters that vary with depth (spec 020, D12, D13): E and c of a
material, evaluated at every integration point and given to the engine as
values per point (``engine.model.Material.point_values``).

A variation of a material (``model.Variation``) says, for one parameter, how
it grows below a reference: the material's own value holds at the reference
and the value at a depth z is the core's linear law with its cut-off,
``ogr_core.materials.builtin_models.UndrainedDepthFromDatum.cohesion_at``
(value + rate z; the cut-off, when given, a maximum if the rate is positive
and a minimum if it is negative: the core's rule, so a profile reads the
same in both programs). The depth z:

* ``datum``: z = y_datum - y, signed (above the datum the value falls);
* ``layer_top``: z = y_top - y, y_top the top of the region of the point in
  its vertical (the stretch of the vertical through the point inside the
  region's polygon that holds the point, its upper end).

A value of E <= 0 or of c < 0 at a point is an error with the point, not a
cut (the draft of the spec: "error, no un recorte").

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import numpy as np
import shapely
from ogr_core.materials.builtin_models import UndrainedDepthFromDatum

from ..engine.model import Problem
from . import model as md

#: the engine's name of each parameter that varies
ENGINE_NAME = {"E": "young", "cohesion": "cohesion"}


def law_of(v: md.Variation, value: float) -> UndrainedDepthFromDatum:
    """The core's linear law of a variation whose value at its reference is
    ``value`` (only its ``cohesion_at`` is used: the name is the core's)."""
    return UndrainedDepthFromDatum(
        cohesion_datum=float(value), cohesion_change=float(v.rate),
        datum=0.0, cutoff=0.0 if v.cutoff is None else float(v.cutoff),
        cutoff_enabled=v.cutoff is not None)


def layer_tops(geo, element_region, per, xy, points) -> dict[int, float]:
    """y_top of every point in ``points`` (indices of the model's points):
    the upper end of the stretch of its vertical inside its region. ``per``,
    the points of an element, or the element of every point (spec 036)."""
    polys = []
    for r in geo.regions:
        shell = [geo.points[i] for i in r.outline]
        holes = [[geo.points[i] for i in h] for h in r.holes]
        polys.append(shapely.Polygon(shell, holes))
    out = {}
    by_region: dict[int, list[int]] = {}
    for g in points:
        e = g // per if isinstance(per, int) else per[g]
        by_region.setdefault(element_region[e], []).append(g)
    for r, gs in by_region.items():
        poly = polys[r]
        lo, hi = poly.bounds[1] - 1.0, poly.bounds[3] + 1.0
        rays = shapely.linestrings([[[xy[g][0], lo], [xy[g][0], hi]] for g in gs])
        cuts = shapely.intersection(rays, poly)
        for g, cut in zip(gs, cuts):
            y = xy[g][1]
            parts = getattr(cut, "geoms", [cut])
            top = None
            for part in parts:
                if part.is_empty:
                    continue
                ys = [c[1] for c in part.coords]
                if min(ys) - 1e-9 <= y <= max(ys) + 1e-9:
                    top = max(ys)
            out[g] = y if top is None else top
    return out


def point_values(m: md.Model, ctx, base, xy, used) -> dict[int, list]:
    """For every material with variations, {material index: [(engine name,
    values per point)]}: the value at every point of the elements of that
    material in any stage (``used``: material index -> set of elements);
    None elsewhere. ModelError with the point where E <= 0 or c < 0."""
    elem = base.point_elements()
    out: dict[int, list] = {}
    problems = []
    tops = None
    for k, mat in enumerate(m.materials):
        if not mat.variations or k not in used:
            continue
        points = sorted(g for e in used[k] for g in base.points_of(e))
        if any(v.reference == md.LAYER_TOP for v in mat.variations) and tops is None:
            every = sorted(g for es in used.values() for e in es
                           for g in base.points_of(e))
            tops = layer_tops(ctx.geometry, ctx.mesh.element_region, elem, xy, every)
        rows = []
        for v in mat.variations:
            own = mat.E if v.parameter == "E" else mat.cohesion
            law = law_of(v, own)
            values = [None] * base.n_points
            for g in points:
                y = xy[g][1]
                z = (v.datum - y) if v.reference == md.DATUM else (tops[g] - y)
                value = float(law.cohesion_at(z))
                if (v.parameter == "E" and not value > 0.0) or (v.parameter == "cohesion"
                                                                and value < 0.0):
                    problems.append(Problem(
                        "material", f"material {mat.id!r}, point ({xy[g][0]:.6g}, {y:.6g})",
                        f"its {v.parameter} with depth is {value:.6g} there: "
                        + ("E has to be > 0" if v.parameter == "E" else "c cannot be negative")
                        + " (spec 020, D13: an error, not a cut)"))
                    if len(problems) >= 5:
                        raise md.ModelError(problems)
                values[g] = value
            rows.append((ENGINE_NAME[v.parameter], values))
        out[k] = rows
    if problems:
        raise md.ModelError(problems)
    return out


def depth_values(m: md.Model, ctx, base, xy, used) -> dict[int, np.ndarray]:
    """The value of every varying parameter at every point, for the report
    and the tests: {material index: {parameter: array, NaN where none}}."""
    out = {}
    for k, rows in point_values(m, ctx, base, xy, used).items():
        out[k] = {name: np.array([np.nan if v is None else v for v in values])
                  for name, values in rows}
    return out
