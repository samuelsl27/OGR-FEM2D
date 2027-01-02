# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The water of a model for the engine (spec 010, T6; D2, D4, D5, D7 to D11):
the pore pressure of every integration point, the unit weight of every point
and the ponded water on the ground, stage by stage. The engine receives
pressures per point, never water surfaces (rule 11; docs/motor/agua.md).

**The rules are the core's** (``ogr_core.hydraulic.water_rules``, v0.2.23,
asked for by this spec, D2), with the same meaning as in OGR Slip2D (P07):
the pressure of a material at a point (``pore_pressure_for``, None where its
surface does not cover x), Hu and the automatic Hu, the grid and its
clipping by the water table, the level of the water table and of the ponded
water, the unit weight of a band. Nothing of them is copied here. What is
this program's is how the data are FOUND:

* **the water surface of a material in a stage** is the one the model names
  for it (``Material.water_surfaces``); there is no "first of its kind"
  (D11). A point of a material whose surface does not cover its x refuses
  the calculation, with its reason (the core answers None there);
* **the water tables of a stage** are those its materials use in it. They
  are the ones that decide where the saturated unit weight applies
  (criterion 2 of the core), where the ponded water stands (criterion 3) and
  where the grid is clipped. A water table no material uses in the stage
  does nothing in it (a decision of this task: the core's model has one
  state, and here each stage has its own water);
* **the soil column over a point** (Ru's sigma_v, D7) and **the ground over
  an abscissa** are found on the MESH of the stage, through its active
  elements: the vertical over the point crosses each element (its outline
  through its corner and mid-side nodes) along a stretch, which weighs with
  the unit weight of its material, saturated below the water table if the
  material asks for it, split at the water table. The ground is the top of
  the highest active element over x. It is the geometry the engine computes
  with; with horizontal strata the column is exact. The integration points
  of the six-node triangle lie on its sides, and a vertical side would be
  crossed along its length by both of its elements: the vertical is taken a
  hair (1e-9 of the size of the model) to each side of the point, and the
  two columns averaged, or the one inside the model for a point on its
  lateral boundary (found in T6: counted twice, 4 % too much);
* **the ponded water** (D4) is a normal pressure gamma_w (level - y) on the
  sides of the active mesh that face the water: a side of one active
  element whose outward neighbourhood (a point just outside its middle)
  stands above the ground over its x, where some of it is below the level
  of the ponded water. A side of a lateral boundary of the model is not loaded (no
  ground stands outside the model), nor the roof of a tunnel (the ground is
  above it). A straight side all under one plane of water has the pressure
  linear between its two ends; a curved one, one the level crosses or one
  over which the water table bends carries the water itself
  (``engine.EdgeLoad.water``), which the engine integrates exactly on its
  wet part (spec 041, D2; before it, the pressure of its ends, 0 at the dry
  one);
* **the unit weight of each point** (D5) is given to the engine only when a
  material uses its saturated weight: below the stage's water table the
  saturated one, above it the natural one; a point ON the water table (a
  mid-side point of a side that lies on it) takes the side of its element; a material without its weight in
  the initial loading (D11 of spec 004) weighs nothing, as without water;
* **suction** (D10): u >= 0 always. The core cuts it; the points of a grid
  where it would have been negative are counted and said with the result;
* **the flow** (spec 017, D6): a material of the method ``fem`` takes at
  each point the pressure of the flow of the stage (``model/flow.py``, given
  here as ``flow_pressures``), without suction: max(p, 0), the points cut
  counted with those of the grid. It weighs saturated, if it asks for it,
  where p > 0 (below the free surface of the flow);
* **the suction in the effective stress** (spec 018, D8, D9): a material of
  the method ``fem`` with a chi takes chi p where p < 0 (Bishop 1959;
  ``model/suction.py``, the one place of the conversion), the points
  counted (``suction_taken``); without a chi, max(p, 0) as above.

Author: Samuel Sáez López
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import shapely
from ogr_core.geometry import BoundaryType, Polyline, Vertex
from ogr_core.hydraulic import GridValueType, WaterPressureGrid
from ogr_core.hydraulic import water_rules as wr
from ogr_core.materials import PorePressureType
from ogr_core.progress import checkpoint

from ..engine import model as em
from ..engine import topology as tp
from ..engine.initial_stress import integration_point_coordinates
from ..engine.model import Problem
from ..engine.reference import loads as el
from . import field
from . import model as md
from . import suction

#: a model method -> the core's
METHOD = {md.PORE_NONE: PorePressureType.NONE, md.WATER_TABLE: PorePressureType.WATER_TABLE,
          md.PIEZOMETRIC: PorePressureType.PIEZO_LINE, md.PORE_RU: PorePressureType.RU_COEFFICIENT,
          md.PORE_CONSTANT: PorePressureType.CONSTANT, md.PORE_FEM: PorePressureType.FEM_SEEPAGE}
SURFACE_KIND = {md.WATER_TABLE: BoundaryType.WATER_TABLE, md.PIEZOMETRIC: BoundaryType.PIEZOMETRIC}
#: how far to each side of a point its vertical is taken (``_Mesh``), of the
#: size of the model
HAIR = 1e-9
#: the verticals cut with the mesh at once: between two lots a window may cancel
#: (spec 040, D20)
RAYS = 500
GRID_KIND = {"total_head": GridValueType.TOTAL_HEAD, "pressure_head": GridValueType.PRESSURE_HEAD,
             "pore_pressure": GridValueType.PORE_PRESSURE}


@dataclass(frozen=True)
class StageWater:
    """The water of one stage for the engine: a pressure per integration
    point (None: no water in the stage), a unit weight per point (None: the
    materials'), the ponded water as edge loads, and the points of a grid
    whose suction was cut (D10)."""
    pressures: tuple[float, ...] | None
    unit_weights: tuple[float, ...] | None
    edge_loads: tuple[em.EdgeLoad, ...]
    suction_cut: int
    suction_taken: int = 0


def has_water(m: md.Model) -> bool:
    """Whether the model has any water to compute: a material with a method,
    a grid, or water in a tension crack (spec 020, D3)."""
    from . import cracks
    return (m.water.grid is not None or any(x.pore_pressure != md.PORE_NONE for x in m.materials)
            or cracks.has_water(m))


def polyline(s: md.WaterSurface) -> Polyline:
    return Polyline([Vertex(float(x), float(y)) for x, y in s.vertices])


def _grid(m: md.Model, allow_suction: bool = False) -> WaterPressureGrid | None:
    g = m.water.grid
    if g is None:
        return None
    return WaterPressureGrid(list(g.points), interpolation=g.interpolation,
                             allow_suction=allow_suction)


def stage_surfaces(m: md.Model, k: int) -> list[tuple[BoundaryType, Polyline]]:
    """The water surfaces the materials use in stage ``k``, as the core
    takes them."""
    ids = {sid for x in m.materials if x.water_surfaces for sid in [x.water_surfaces[k]]
           if sid is not None}
    return [(SURFACE_KIND[s.kind], polyline(s)) for s in m.water_surfaces if s.id in ids]


# ------------------------------------------------------------- the mesh
class _Mesh:
    """The active elements of a stage as polygons, for the verticals."""

    def __init__(self, base: em.EngineModel, active):
        self.index = [e for e, on in enumerate(active) if on]
        polys = []
        for e in self.index:
            order = tp.ring(base.elements[e])
            polys.append(shapely.Polygon([base.nodes[n] for n in order]))
        self.polys = np.array(polys, dtype=object)
        self.tree = shapely.STRtree(self.polys)
        ys = [p[1] for p in base.nodes]
        self.bottom, self.top = min(ys) - 1.0, max(ys) + 1.0
        xs = [p[0] for p in base.nodes]
        self.scale = max(max(xs) - min(xs), max(ys) - min(ys), 1.0)

    def stretches(self, xs, y0s, y1s):
        """For each vertical from (x, y0) to (x, y1): the (ray, element,
        y_low, y_high) of every stretch of it inside an active element."""
        rays = shapely.linestrings([[[x, a], [x, b]] for x, a, b in zip(xs, y0s, y1s)])
        found = []
        for k in range(0, len(rays), RAYS):              # where it may be cancelled
            checkpoint()
            ray, poly = self.tree.query(rays[k:k + RAYS], predicate="intersects")
            found.append(self._cut(rays, ray + k, poly))
        return tuple(np.concatenate(part) for part in zip(*found)) if found else (
            np.zeros(0, int), np.zeros(0, int), np.zeros(0), np.zeros(0))

    def _cut(self, rays, ray, poly):
        if len(ray) == 0:
            return ray, ray, np.zeros(0), np.zeros(0)
        cut = shapely.intersection(rays[ray], self.polys[poly])
        bounds = shapely.bounds(cut)
        keep = ~np.isnan(bounds[:, 1])
        return ray[keep], poly[keep], bounds[keep, 1], bounds[keep, 3]

    def ground(self, xs) -> np.ndarray:
        """The top of the highest active element over each x (NaN: none),
        a hair to each side of x (the higher of the two)."""
        n = len(xs)
        d = HAIR * self.scale
        both = list(np.asarray(xs) - d) + list(np.asarray(xs) + d)
        ray, _poly, _lo, hi = self.stretches(both, [self.bottom] * 2 * n, [self.top] * 2 * n)
        out = np.full(2 * n, np.nan)
        np.fmax.at(out, ray, hi)
        return np.fmax(out[:n], out[n:])


# ------------------------------------------------------------- the stage
def stage_water(m: md.Model, base: em.EngineModel, k: int, active,
                xy=None, flow_pressures=None) -> StageWater:
    """The water of stage ``k`` of ``m``, whose engine model (without water)
    is ``base`` with the elements ``active``; ``flow_pressures``, the pressure
    of the flow of the stage at every point (spec 017; None: no flow in it).
    ModelError when a point's surface does not cover it (D11)."""
    xy = integration_point_coordinates(base) if xy is None else xy
    # the element of every point (spec 036, D11: a cut element has those of its parts)
    elem = base.point_elements()
    mats = [m.materials[i] for i in base.element_material]
    surfaces = stage_surfaces(m, k)
    gamma_w = m.water.gamma_w
    grid = _grid(m)
    grid_type = None if grid is None else GRID_KIND[m.water.grid.kind]
    raw_grid = None if grid is None else _grid(m, allow_suction=True)
    mesh = _Mesh(base, active)
    by_id = {s.id: polyline(s) for s in m.water_surfaces}

    # the column of every point of a material of Ru (D7), on the mesh
    sigma_v, ground = {}, {}
    ru_points = [g for g in range(base.n_points)
                 if active[elem[g]] and mats[elem[g]].pore_pressure == md.PORE_RU]
    if ru_points:
        xs = [xy[g][0] for g in ru_points]
        ys = [xy[g][1] for g in ru_points]
        column = _columns(m, base, mesh, surfaces, xs, ys)
        top = mesh.ground(xs)
        for g, s, t in zip(ru_points, column, top):
            sigma_v[g], ground[g] = s, (None if np.isnan(t) else float(t))

    pressures, cut, taken = [], 0, 0
    # the retention of the materials with a chi (spec 018, D8)
    from .flow import core_properties
    retention = {x.id: core_properties(x.hydraulic) for x in m.materials
                 if x.chi != "none" and x.pore_pressure == md.PORE_FEM and x.hydraulic is not None}
    for g, (x, y) in enumerate(xy):
        e = elem[g]
        mat = mats[e]
        if not active[e]:
            pressures.append(0.0)
            continue
        if mat.pore_pressure == md.PORE_FEM:
            p = float(flow_pressures[g])
            if p < 0.0:
                if mat.chi == "none":
                    cut += 1
                else:
                    taken += 1
            pressures.append(suction.engine_pressure(mat, retention.get(mat.id), p, gamma_w))
            continue
        method = METHOD[mat.pore_pressure]
        sid = mat.water_surfaces[k] if mat.water_surfaces else None
        wt = wr.water_table_level(surfaces, x)
        kw = dict(gamma_w=gamma_w, grid=grid, grid_value_type=grid_type,
                  use_grid=mat.use_grid, water_table_y=wt,
                  surface=None if sid is None else by_id[sid], own_hu=mat.hu,
                  auto_hu=mat.auto_hu, project_auto_hu=m.water.auto_hu,
                  default_hu=m.water.default_hu, ru=mat.ru, constant_u=mat.constant_u)
        if g in sigma_v:
            level = wr.ponded_water_level(surfaces, x)
            kw.update(sigma_v=sigma_v[g],
                      ponded_depth=0.0 if ground[g] is None else wr.ponded_depth(level, ground[g]))
        u = wr.pore_pressure_for(method, x, y, **kw)
        if u is None:
            raise md.ModelError([Problem(
                "water", f"material {mat.id!r}",
                f"its water surface {sid!r} does not cover x = {x:.6g} in stage "
                f"{m.stages[k].id!r}: no pore pressure there, and the calculation is refused "
                "(spec 010, D11)")])
        if wr.grid_governs(grid_type, grid, mat.use_grid, method):
            raw = raw_grid.pore_pressure_at(x, y, gamma_w, grid_type)
            # a suction of rounding (the spline on a plane) is not one
            if raw is not None and raw < -HAIR * gamma_w * mesh.scale and (wt is None or y <= wt):
                cut += 1
        pressures.append(float(u))

    weights = None
    if any(x.use_sat_unit_weight for x in m.materials):
        weights = []
        for g, (x, y) in enumerate(xy):
            mat = mats[elem[g]]
            if field.unit_weight(mat) == 0.0:
                weights.append(0.0)
                continue
            if mat.pore_pressure == md.PORE_FEM:
                below = flow_pressures is not None and flow_pressures[g] is not None                     and flow_pressures[g] > 0.0
                weights.append(float(wr.unit_weight_for(
                    mat.unit_weight, mat.sat_unit_weight if mat.sat_unit_weight is not None
                    else mat.unit_weight, mat.use_sat_unit_weight, below)))
                continue
            wt = wr.water_table_level(surfaces, x)
            # a point on the water table (a mid-side point of a side on it) is
            # of the side its element is on (found in T7: the field moved)
            centroid = tp.centroid(base.nodes, base.elements[elem[g]])[1]
            below = wt is not None and (wt > y or (wt == y and centroid < wt))
            weights.append(float(wr.unit_weight_for(
                mat.unit_weight, mat.sat_unit_weight if mat.sat_unit_weight is not None
                else mat.unit_weight, mat.use_sat_unit_weight, below)))
        weights = tuple(weights)
    edges = _ponded(m, base, mesh, surfaces, active) if surfaces else ()
    return StageWater(tuple(pressures), weights, edges, cut, taken)


def surface_field(m: md.Model, base: em.EngineModel, pressures=None) -> tuple:
    """The gravitational field with the real surface (spec 010, D6;
    ``model.SurfaceGravityField``) at every integration point of ``base``,
    in EFFECTIVE stresses and the engine's sign: sigma'_v = the column of
    soil over the point (every element present: the initial state is before
    any excavation) and the ponded water over its ground, minus u of the
    first stage; sigma'_h = K sigma'_v, sigma'_z = Kz sigma'_v with K and Kz
    of the point's material. ModelError when a material that starts with the
    field gives no K or Kz."""
    from . import field as _field
    xy = integration_point_coordinates(base)
    elem = base.point_elements()
    mats = [m.materials[i] for i in base.element_material]
    missing = sorted({x.id for x in mats if x.initial_loading in _field.WITH_FIELD
                      and (x.k is None or x.kz is None)})
    saturated_flow = sorted({x.id for x in mats if x.pore_pressure == md.PORE_FEM
                             and x.use_sat_unit_weight})
    if saturated_flow:
        raise md.ModelError([Problem("field", f"material {mid!r}",
                                     "the gravitational field with the real surface does not "
                                     "split the column at the free surface of the flow: a "
                                     "material of the flow that weighs saturated is not "
                                     "taken (spec 017)") for mid in saturated_flow])
    if missing:
        raise md.ModelError([Problem("field", f"material {mid!r}",
                                     "the gravitational field with the real surface needs its K "
                                     "and Kz (spec 010, D6)") for mid in missing])
    if m.analysis == md.AXISYMMETRIC:
        # as the field of strata asks (spec 002, D3; spec 042, REP-30)
        uneven = sorted({x.id for x in mats if x.initial_loading in _field.WITH_FIELD
                         and x.k != x.kz})
        if uneven:
            raise md.ModelError([Problem("field", f"material {mid!r}",
                                         "in axisymmetry K = Kz is needed: with sigma_r != "
                                         "sigma_theta the field is not in radial equilibrium "
                                         "(Timoshenko and Goodier 1951, Eq. 177)")
                                 for mid in uneven])
    mesh = _Mesh(base, (True,) * len(base.elements))
    surfaces = stage_surfaces(m, 0)
    xs, ys = [p[0] for p in xy], [p[1] for p in xy]
    column = _columns(m, base, mesh, surfaces, xs, ys)
    ground = mesh.ground(xs)
    out = []
    for g, (x, sv) in enumerate(zip(xs, column)):
        if not np.isnan(ground[g]):
            sv += m.water.gamma_w * wr.ponded_depth(wr.ponded_water_level(surfaces, x),
                                                    float(ground[g]))
        if pressures is not None:
            sv -= pressures[g]
        mat = mats[elem[g]]
        k, kz = (mat.k or 0.0), (mat.kz or 0.0)
        out.append((-k * sv, -sv, -kz * sv, 0.0))
    return tuple(out)


def _columns(m, base, mesh: _Mesh, surfaces, xs, ys) -> list[float]:
    """sigma_v of the soil over each point (x, y): every stretch of the
    vertical inside an active element, split at the water table, with the
    unit weight of its material (``water_rules.unit_weight_for``)."""
    n = len(xs)
    d = HAIR * mesh.scale
    both = list(np.asarray(xs) - d) + list(np.asarray(xs) + d)
    ray, poly, lo, hi = mesh.stretches(both, list(ys) * 2, [mesh.top] * 2 * n)
    out = [0.0] * (2 * n)
    found = [False] * (2 * n)
    for r, p, a, b in zip(ray, poly, lo, hi):
        found[r] = True
        mat = m.materials[base.element_material[mesh.index[p]]]
        sat = mat.sat_unit_weight if mat.sat_unit_weight is not None else mat.unit_weight
        wt = wr.water_table_level(surfaces, xs[r % n])
        cut = a if wt is None else min(max(wt, a), b)
        below, above = cut - a, b - cut
        out[r] += (wr.unit_weight_for(mat.unit_weight, sat, mat.use_sat_unit_weight, True) * below
                   + wr.unit_weight_for(mat.unit_weight, sat, mat.use_sat_unit_weight, False)
                   * above)
    # the mean of the two sides, or the one inside where the other is out of
    # the model (a point on its lateral boundary)
    return [0.5 * (out[i] + out[n + i]) if found[i] and found[n + i]
            else (out[i] if found[i] else out[n + i]) for i in range(n)]


def _surface_over(surfaces, xa: float, xb: float):
    """The free surface of the ponded water over [xa, xb], as the engine takes
    it (``EdgeLoad.water``): (x, level) at its ends, at every vertex of the
    water tables between them and where two of them cross (the highest one
    rules); None where no water table covers any of them. An end that none
    covers has the level of the nearest point that one does."""
    xs = {xa, xb} | {float(v.x) for _kind, p in surfaces for v in p.vertices if xa < v.x < xb}
    xs = sorted(xs)
    crossings = []
    for x0, x1 in zip(xs, xs[1:]):
        # the two sides of every piece are linear in each water table
        rows = [(wr.ponded_water_level([s], x0), wr.ponded_water_level([s], x1))
                for s in surfaces]
        rows = [r for r in rows if None not in r]
        for i, (a0, a1) in enumerate(rows):
            for b0, b1 in rows[:i]:
                if (a0 - b0) * (a1 - b1) < 0.0:
                    crossings.append(x0 + (x1 - x0) * (a0 - b0) / ((a0 - b0) - (a1 - b1)))
    out = [(x, wr.ponded_water_level(surfaces, x)) for x in sorted({*xs, *crossings})]
    out = tuple((float(x), float(level)) for x, level in out if level is not None)
    return out or None


def _depth_at(side, surface, s: float) -> float:
    shape, _d = el.side_functions(len(side), s)
    x, y = (sum(n * p[c] for n, p in zip(shape, side)) for c in (0, 1))
    return el.water_level(surface, x) - y


def _straight(side, scale: float) -> bool:
    """Whether the mid-side node of a side is at the middle of its chord."""
    if len(side) == 2:
        return True
    (ax, ay), (mx, my), (bx, by) = side
    return max(abs(mx - 0.5 * (ax + bx)), abs(my - 0.5 * (ay + by))) <= HAIR * scale


def _ponded(m: md.Model, base: em.EngineModel, mesh: _Mesh, surfaces, active
            ) -> tuple[em.EdgeLoad, ...]:
    """The ponded water on the sides of the active mesh that face it (the
    module's notes), as normal edge loads that push (the engine's normal
    traction is outward, a pull: spec 004, D6)."""
    count: dict = {}
    for e, on in enumerate(active):
        if not on:
            continue
        for k, (a, b, _mid) in enumerate(tp.sides(base.elements[e])):
            count.setdefault(frozenset((a, b)), []).append((e, k))
    sides = [found[0] for found in count.values() if len(found) == 1]
    if not sides:
        return ()
    eps = 1e-6 * mesh.scale
    probes, ends = [], []
    for e, k in sides:
        ia, ib, im = tp.sides(base.elements[e])[k]
        a, b = base.nodes[ia], base.nodes[ib]
        mid = base.nodes[im] if im is not None else (0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]))
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = (dy, -dx)                                  # outward of an anticlockwise element
        size = (n[0] ** 2 + n[1] ** 2) ** 0.5
        probes.append((mid[0] + eps * n[0] / size, mid[1] + eps * n[1] / size))
        ends.append((a, b))
    ground = mesh.ground([p[0] for p in probes])
    gamma_w = m.water.gamma_w
    out = []
    for (e, k), (px, py), g, (a, b) in zip(sides, probes, ground, ends):
        if np.isnan(g) or py < g - eps:
            continue
        surface = _surface_over(surfaces, min(a[0], b[0]), max(a[0], b[0]))
        if surface is None:
            continue
        side = [base.nodes[n] for n in tp.sides(base.elements[e])[k] if n is not None]
        side = [side[0]] + side[2:] + [side[1]]        # corner, mid-side node, corner
        at = el.stretches(el.water_breaks(side, surface))
        if not any(_depth_at(side, surface, 0.5 * (s0 + s1)) > HAIR * mesh.scale
                   for s0, s1 in at):
            continue
        if len(at) == 1 and _straight(side, mesh.scale):
            # all of it under one plane of water: linear between its ends, exact
            pa, pb = (gamma_w * wr.ponded_depth(el.water_level(surface, q[0]), q[1])
                      for q in (a, b))
            out.append(em.EdgeLoad(e, k, (-pa, 0.0), (-pb, 0.0), normal=True))
        else:
            out.append(em.EdgeLoad(e, k, (0.0, 0.0), (0.0, 0.0), normal=True,
                                   water=(gamma_w, surface)))
    return tuple(out)
