# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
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
  region's polygon that holds the point, its upper end);
* ``slope_distance`` (spec 042, D32): the shortest distance from the point to
  the ground surface, the core's (``ground_surface``,
  ``distance_to_profile``): under a slope, the perpendicular. The ground is
  the one drawn, the top of the external boundary: an excavation does not
  move it, as it does not move the top of a layer.

With ``table`` (spec 042, D32) there is no line: the value is linear between
the rows (elevation, value) and that of the end row outside them, the rule of
the core's ``linear_by_elevation``; the material's own value is not used.

A value of E <= 0 or of c < 0 at a point is an error with the point, not a
cut (the draft of the spec: "error, no un recorte").

An E that is positive but almost nothing somewhere is no error, and a mesh
may not resolve it: ``modulus_profiles`` gives the least E a calculation
uses and how much E changes within one element (spec 039, D14).

Author: Samuel Sáez López
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import shapely
from ogr_core.materials.builtin_models import UndrainedDepthFromDatum

from ..engine.model import Problem
from . import model as md

#: the engine's name of each parameter that varies
ENGINE_NAME = {"E": "young", "cohesion": "cohesion"}

#: below this ratio between the least and the largest E of the law at the
#: corners of ONE element, the mesh may not resolve the profile (spec 039,
#: D14). Measured, not published: the layer of case 052 in 171 runs
#: (``comprobaciones/umbral_e0.txt`` of the spec), where every run with more
#: than 5 % of error added has a ratio of at most 0.091 and none from 0.1 on
#: adds more than 4.8 %. The corners and not the integration points: a T3 has
#: one point, and those of the Q4 and the Q8 never see the surface.
STEEP = 0.1
#: how far towards the centre of its element a corner is read: at the corner
#: itself, the top of a layer could be that of the vertical beside it
_INWARDS = 1e-6


def law_of(v: md.Variation, value: float) -> UndrainedDepthFromDatum:
    """The core's linear law of a variation whose value at its reference is
    ``value`` (only its ``cohesion_at`` is used: the name is the core's)."""
    return UndrainedDepthFromDatum(
        cohesion_datum=float(value), cohesion_change=float(v.rate),
        datum=0.0, cutoff=0.0 if v.cutoff is None else float(v.cutoff),
        cutoff_enabled=v.cutoff is not None)


def ground_of(m: md.Model):
    """The ground surface of the model as it is drawn, for the distance to it:
    the core's top of the external boundary, its arcs in 32 chords."""
    from ogr_core.geometry.ground import ground_surface
    from ogr_core.geometry.primitives import Vertex
    from ..results.queries import boundary_points
    b = next(x for x in m.boundaries if x.kind == md.EXTERNAL)
    points = (boundary_points(b, 32)[0] if any(s.arc is not None for s in b.segments)
              else b.vertices)
    return ground_surface([Vertex(float(x), float(y)) for x, y in points])


def read_at(v: md.Variation, own, xy, tops, ground) -> np.ndarray:
    """The value of the parameter of ``v`` at every point of ``xy``: ``own``
    the material's, ``tops`` the y_top of each point (layer_top only),
    ``ground`` what ``ground_of`` gives (slope_distance only)."""
    ys = np.array([p[1] for p in xy], dtype=float)
    if v.reference == md.TABLE:
        return np.interp(ys, [r[0] for r in v.table], [r[1] for r in v.table])
    law = law_of(v, own)
    if v.reference == md.DATUM:
        z = v.datum - ys
    elif v.reference == md.SLOPE_DISTANCE:
        from ogr_core.geometry.ground import distance_to_profile
        z = [distance_to_profile(ground, float(x), float(y)) for x, y in xy]
    else:
        z = np.asarray(tops, dtype=float) - ys
    return np.array([law.cohesion_at(float(d)) for d in z], dtype=float)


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
    ground = None
    for k, mat in enumerate(m.materials):
        if not mat.variations or k not in used:
            continue
        points = sorted(g for e in used[k] for g in base.points_of(e))
        if any(v.reference == md.LAYER_TOP for v in mat.variations) and tops is None:
            every = sorted(g for es in used.values() for e in es
                           for g in base.points_of(e))
            tops = layer_tops(ctx.geometry, ctx.mesh.element_region, elem, xy, every)
        if any(v.reference == md.SLOPE_DISTANCE for v in mat.variations) and ground is None:
            ground = ground_of(m)
        rows = []
        for v in mat.variations:
            own = mat.E if v.parameter == "E" else mat.cohesion
            values = [None] * base.n_points
            read = read_at(v, own, [xy[g] for g in points],
                           [tops[g] for g in points] if v.reference == md.LAYER_TOP else None,
                           ground)
            for g, value in zip(points, read):
                y, value = xy[g][1], float(value)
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


@dataclass(frozen=True)
class ModulusProfile:
    """The E of a material that varies with depth, on the mesh (spec 039,
    D14): the least at an integration point of the elements where it works,
    and where; and the element whose corners differ most."""
    material: str
    least: float
    at: tuple[float, float]
    #: the least E over the largest at the corners of one element, the worst
    ratio: float
    #: those two, and the corner of the least
    low: float
    high: float
    corner: tuple[float, float]

    @property
    def steep(self) -> bool:
        return self.ratio < STEEP


def modulus_profiles(m: md.Model) -> tuple[ModulusProfile, ...]:
    """The profile of every material whose E varies with depth, over the
    elements it has in a stage where they are not excavated. Nothing without
    a mesh of this model, nor for a material whose E is not positive at a
    point: that is an error (``point_values``), said apart."""
    varying = {k: v for k, mat in enumerate(m.materials) for v in mat.variations
               if v.parameter == "E" and mat.E is not None}
    if not varying:
        return ()
    from ..engine import model as em
    from ..engine.initial_stress import integration_point_coordinates
    from ..engine.reference.elastic import Elastic
    from ..mesh import geometry as g
    from . import translate
    try:
        ctx = translate.context(m)
    except md.ModelError:
        return ()                               # said by the validation
    index = {mat.id: k for k, mat in enumerate(m.materials)}
    used: dict[int, set[int]] = {k: set() for k in varying}
    for k in range(len(m.stages)):
        for e, (on, mk) in enumerate(zip(ctx.active_elements(k), ctx.element_materials(k, index))):
            if on and mk in used:
                used[mk].add(e)
    # the mesh alone: where its points are does not depend on the materials
    n = len(ctx.mesh.elements)
    base = em.EngineModel(m.analysis, ctx.mesh.nodes, ctx.mesh.elements,
                          (em.Material(Elastic(1.0, 0.0)),), (0,) * n, (),
                          full_integration=ctx.mesh.notes.get("integration") == g.FULL,
                          **({} if ctx.xfem is None else
                             {"cut_elements": ctx.xfem.engine.cut_elements}))
    at = integration_point_coordinates(base)
    of = base.point_elements()

    def values(v, own, xy, elements):
        """E at every point of ``xy``, each in its element."""
        tops = None
        if v.reference == md.LAYER_TOP:
            by = layer_tops(ctx.geometry, ctx.mesh.element_region, elements, xy, range(len(xy)))
            tops = [by[i] for i in range(len(xy))]
        return read_at(v, own, xy, tops,
                       ground_of(m) if v.reference == md.SLOPE_DISTANCE else None)

    out = []
    for k, v in varying.items():
        mat = m.materials[k]
        chosen = [i for i, e in enumerate(of) if e in used[k]]
        if not chosen:
            continue                            # excavated in every stage, or not assigned
        points = [at[i] for i in chosen]
        young = values(v, mat.E, points, [of[i] for i in chosen])
        i = int(np.argmin(young))
        if not young[i] > 0.0:
            continue
        corners, elements = [], []
        for e in sorted(used[k]):
            q = ctx.mesh.elements[e]
            xy = np.array([ctx.mesh.nodes[j] for j in q[:3 if len(q) in (3, 6) else 4]])
            if v.reference == md.LAYER_TOP:
                xy = xy + _INWARDS * (xy.mean(axis=0) - xy)
            corners.append(xy)
            elements += [e] * len(xy)
        # one kind of element in a mesh (spec 021, D2): the same corners in all
        table = values(v, mat.E, np.concatenate(corners), elements).reshape(len(corners), -1)
        low, high = table.min(axis=1), table.max(axis=1)
        w = int(np.argmin(low / high))
        x, y = ctx.mesh.nodes[ctx.mesh.elements[sorted(used[k])[w]][int(np.argmin(table[w]))]]
        out.append(ModulusProfile(mat.id, float(young[i]), (float(points[i][0]),
                                                            float(points[i][1])),
                                  float(low[w] / high[w]), float(low[w]), float(high[w]),
                                  (float(x), float(y))))
    return tuple(out)
