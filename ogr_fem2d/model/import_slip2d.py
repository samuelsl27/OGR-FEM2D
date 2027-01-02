# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
Opening a ``.ogr`` of OGR Slip2D: its model converted to a FEM model, with a
report of what came, what did not and what was put by default (spec 004,
RF-14, D1, D16; ADR-0004; how the reference program opens a limit
equilibrium file, M02 §5.2 of the interface analysis).

The file is read by the core this program pins (``Project.load``): a file
that core cannot open gives the core's error. Then:

* **the geometry**: the regions the core resolves from the external and the
  material boundaries (``Project.resolve_regions``, the planar subdivision of
  Slip2D itself), turned into boundaries that meet only at shared vertices
  (D15): the sides used by one region make the external boundary, the sides
  shared by two make material boundaries, open chains or closed rings. The
  regions of the FEM model are then those of Slip2D, the same areas;
* **the materials**: id, name, colour and unit weight. **No E nor nu** (D16):
  they are not invented, and the model is not translated to the engine until
  they are given. Since spec 008 (RF-15, D15) their strength comes where it
  has a law here: Slip2D's Mohr-Coulomb (cohesion, friction angle) as
  mohr_coulomb, its generalized Hoek-Brown (sigma_ci, m_b, s, a) and its
  classic one (sigma_ci, m, s; a = 1/2) as hoek_brown, with dilatancy 0 and
  no tension cut-off, said as defaults; any other criterion comes elastic,
  said material by material;
* **the assignments**: a point inside every region, with the material
  Slip2D gives it (by a click of its own, inherited, or the first material
  by Slip2D's default: the report says which regions had no click of their
  own);
* **the loads**: distributed loads and line loads on the external boundary,
  a vertex inserted at every end that was not one. A distributed load runs
  forward along the external boundary; its NORMAL is turned into this
  program's (into the ground, D6), its sign changed where Slip2D's pointed
  out of the ground, and the report says so. A line load NORMAL or at an
  angle to the boundary is turned into an angle from the horizontal, from
  the segment it lies on; at a corner it cannot be, and does not come;
* **the conditions**, those of a model born here (``sides_base``, spec 042,
  D2): the sides of the external boundary (segments on its smallest and
  largest x) fixed in x, its base (on its smallest y) in x and y, and the
  rest, the surface, free, with a condition that says so. Until the v0.0.218
  the sides were fixed in y too, as the reference program does: a side that
  holds the ground up gives it a strength it has not (pending 042-06;
  Griffiths and Lane 1999, pp. 391 and 400, rollers);
* one stage, the field stress constant and zero (the gravitational one of a
  slope is the real-surface one of spec 009), the mesh settings by default.

* **the water** (spec 010, T9; D3, D10, D11): the water tables and
  piezometric lines; gamma_w, the default Hu and the automatic Hu; the grid
  of pressures, with the kind its groundwater method says and its
  interpolator; and the water of every material, its method, Hu, ru, the
  constant u, the grid switch and its saturated weight. **The surface a
  material takes is written explicitly**: where it names none, the one the
  core resolves (the first of its kind, ``resolve_water_surface``), said in
  the report (D11: here there is no "first of its kind"). A polyline with x
  going back is turned round when it is falling all along, and does not come
  otherwise.

* **spec 020** (D20): the seismic coefficients, when enabled, in the one
  stage: kh with the sign of Slip2D's direction of failure (right to left:
  -x; left to right: +x) and kv with its sign changed (Slip2D's is positive
  down); the tension cracks as boundaries ``tension_crack``, their ends put
  on the external loop, with the water of the project's crack (its modes, up
  to a water table or a piezometric line too: spec 041, D3; not a height over
  its line), and the pieces of the regions they cut assigned
  the material of the region; the power curve with c = 0 and no waviness as
  the law here; the undrained strengths (constant, from the top of the
  layer, from a datum) as Mohr-Coulomb with phi = 0 and their cohesion
  varying with depth.

What does not come is listed: the finite-element water (the seepage mesh,
its results, its method), the drawdown line and the rapid drawdown, the
excess pore pressure, the transient water, the suction of a grid (D10), the
unsaturated strength (phi_b), the other boundaries of limit equilibrium,
supports, the excess pore pressure of the seismic load and the records,
searches and methods, statistics.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from pathlib import Path

from ogr_core.geometry.boundary_type import BoundaryType
from ogr_core.loads.loads import LoadDistribution, LoadOrientation
from ogr_core.project.project import Project

from . import model as md
from . import terrain
from .import_messages import part, say

EXTERNAL_ID = "external"

#: How near a point of the core's subdivision, or the end of a load, has to be to a
#: vertex to be it, relative to the size of the model.
SNAP = 1e-7


@dataclass
class Report:
    """What opening the file did."""
    brought: list[str] = field(default_factory=list)
    not_brought: list[str] = field(default_factory=list)
    defaults: list[str] = field(default_factory=list)
    changed: list[str] = field(default_factory=list)


def _orientation(ld) -> dict:
    """A line load's orientation, as a line of the report says it."""
    return part(f"fem.import.orientation.{ld.orientation.value}")


def _key(p) -> tuple[float, float]:
    return (float(p[0]), float(p[1]))


class _Snap:
    """The vertices the user drew: a point of the core's subdivision
    within ``tol`` of one of them is taken as it (shapely gives them back
    moved in the last digits, ~1e-9 of the model's size)."""

    def __init__(self, vertices, tol):
        self.vertices = sorted(set(vertices))
        self.tol = tol

    def __call__(self, p):
        p = _key(p)
        best = min(self.vertices, key=lambda v: math.dist(v, p), default=None)
        if best is not None and math.dist(best, p) <= self.tol:
            return best
        return p


def _ring(poly, snap=_key) -> list[tuple[float, float]]:
    pts = [snap((v.x, v.y)) for v in poly.vertices]
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts.pop()
    return pts


def _area(ring) -> float:
    return 0.5 * sum(ring[k][0] * ring[(k + 1) % len(ring)][1]
                     - ring[(k + 1) % len(ring)][0] * ring[k][1] for k in range(len(ring)))


def _inside_point(region) -> tuple[float, float]:
    from shapely.geometry import Polygon
    shell = _ring(region.polygon)
    holes = [_ring(h) for h in getattr(region, "holes", None) or ()]
    p = Polygon(shell, holes).representative_point()
    return (float(p.x), float(p.y))


def _geometry(regions, snap):
    """The external loop and the material chains of a partition into
    regions (their rings share vertices exactly)."""
    count: dict[tuple, int] = {}
    directed = []
    for r in regions:
        rings = [_ring(r.polygon, snap)] + [_ring(h, snap) for h in getattr(r, "holes", None) or ()]
        for k, ring in enumerate(rings):
            if (k == 0) != (_area(ring) > 0.0):
                ring = ring[::-1]                 # outline anticlockwise, holes clockwise
            for i in range(len(ring)):
                a, b = ring[i], ring[(i + 1) % len(ring)]
                key = (min(a, b), max(a, b))
                count[key] = count.get(key, 0) + 1
                directed.append((a, b))
    outer_next = {}
    for a, b in directed:
        if count[(min(a, b), max(a, b))] == 1:
            outer_next[a] = b
    start = min(outer_next)
    loop, p = [start], outer_next[start]
    while p != start:
        loop.append(p)
        p = outer_next[p]
    if _area(loop) < 0.0:
        loop = [loop[0]] + loop[:0:-1]
    on_loop = set(loop)
    adjacent: dict[tuple, list] = {}
    inner = sorted(k for k, c in count.items() if c == 2)
    for a, b in inner:
        adjacent.setdefault(a, []).append(b)
        adjacent.setdefault(b, []).append(a)
    for v in adjacent:
        adjacent[v].sort()
    used: set = set()
    chains = []
    ends = sorted(v for v in adjacent if len(adjacent[v]) != 2 or v in on_loop)
    for e in ends:
        for nb in adjacent[e]:
            if (min(e, nb), max(e, nb)) in used:
                continue
            chain, prev, cur = [e], e, nb
            used.add((min(e, nb), max(e, nb)))
            while True:
                chain.append(cur)
                if cur in ends:
                    break
                nxt = next(x for x in adjacent[cur] if x != prev)
                used.add((min(cur, nxt), max(cur, nxt)))
                prev, cur = cur, nxt
            chains.append((chain, False))
    for a, b in inner:
        if (a, b) in used:
            continue
        ring, cur = [a], b
        used.add((a, b))
        while cur != a:
            ring.append(cur)
            nxt = next(x for x in adjacent[cur] if (min(cur, x), max(cur, x)) not in used)
            used.add((min(cur, nxt), max(cur, nxt)))
            cur = nxt
        chains.append((ring, True))
    return loop, chains


def _on_segment(p, a, b, tol) -> bool:
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    length = math.hypot(bx - ax, by - ay)
    if length == 0.0:
        return False
    cross = (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax)
    t = ((p[0] - ax) * (bx - ax) + (p[1] - ay) * (by - ay)) / (length * length)
    return abs(cross) / length <= tol and 0.0 < t < 1.0


def _insert(loop: list, p, tol) -> tuple[list, int | None, tuple]:
    """The loop with ``p`` as a vertex (a vertex within ``tol`` is taken
    as p), the index of the segment it was inserted into (None if it was a
    vertex already), and the vertex; ValueError if p is not on the loop."""
    p = _key(p)
    near = min(loop, key=lambda v: math.dist(v, p))
    if math.dist(near, p) <= tol:
        return loop, None, near
    for i in range(len(loop)):
        a, b = loop[i], loop[(i + 1) % len(loop)]
        if _on_segment(p, a, b, tol):
            return loop[:i + 1] + [p] + loop[i + 1:], i, p
    raise ValueError(p)


def _length(loop, i, j) -> float:
    n, s, k = len(loop), 0.0, i
    while k != j:
        s += math.dist(loop[k], loop[(k + 1) % n])
        k = (k + 1) % n
    return s


def _scale(loop) -> float:
    xs, ys = [p[0] for p in loop], [p[1] for p in loop]
    return math.hypot(max(xs) - min(xs), max(ys) - min(ys)) or 1.0


def _material(mat, report) -> md.Material:
    """A Slip2D material as this program's (spec 008, RF-15): its strength
    where a law here has it, said in the report; elastic otherwise."""
    base = md.Material(mat.id, mat.name, None, None, float(mat.unit_weight), md.FIELD_STRESS,
                       mat.color)
    strength = getattr(mat, "strength", None)
    if strength is None:
        return base
    params = strength.to_dict().get("params", {})
    kind = strength.MODEL_ID
    name = repr(mat.id)
    if kind == "mohr_coulomb":
        out = replace(base, law=md.MOHR_COULOMB, cohesion=float(params["cohesion"]),
                      phi=float(params["friction_angle"]))
    elif kind == "power_curve" and float(params.get("c", 0.0)) == 0.0 \
            and float(params.get("waviness", 0.0)) == 0.0:        # spec 020, D11, D20
        out = replace(base, law=md.POWER_CURVE, pc_a=float(params["a"]), pc_b=float(params["b"]),
                      pc_d=float(params["d"]))
    elif kind == "undrained":                                  # spec 020, D20
        out = replace(base, law=md.MOHR_COULOMB, cohesion=float(params["cohesion"]), phi=0.0)
    elif kind in ("undrained_depth_layer", "undrained_depth_datum"):
        datum = kind == "undrained_depth_datum"
        cutoff = (float(params["cutoff"]) if getattr(strength, "cutoff_enabled", False)
                  else None)
        variation = md.Variation("cohesion", md.DATUM if datum else md.LAYER_TOP,
                                 float(params["datum"]) if datum else None,
                                 float(params["cohesion_change"]), cutoff)
        out = replace(base, law=md.MOHR_COULOMB, phi=0.0,
                      cohesion=float(params["cohesion_datum" if datum else "cohesion_top"]),
                      variations=(variation,) if variation.rate != 0.0 else ())
    elif kind == "undrained_slope_distance":                   # spec 042, D32
        cutoff = (float(params["cutoff"]) if getattr(strength, "cutoff_enabled", False)
                  else None)
        variation = md.Variation("cohesion", md.SLOPE_DISTANCE, None,
                                 float(params["cohesion_change"]), cutoff)
        out = replace(base, law=md.MOHR_COULOMB, phi=0.0, cohesion=float(params["cohesion_top"]),
                      variations=(variation,) if variation.rate != 0.0 else ())
    elif kind == "discrete_function" and strength.function_type == "undrained" \
            and strength.method == "linear_by_elevation":      # spec 042, D32
        by: dict[float, list[float]] = {}
        for _x, y, c in (row[:3] for row in strength.points):
            by.setdefault(float(y), []).append(float(c))
        table = tuple((y, sum(by[y]) / len(by[y])) for y in sorted(by))
        varies = any(c != table[0][1] for _y, c in table)
        out = replace(base, law=md.MOHR_COULOMB, phi=0.0, cohesion=table[-1][1],
                      variations=(md.Variation("cohesion", md.TABLE, table=table),)
                      if varies else ())
        report.changed.append(say("fem.import.discrete_by_elevation", material=name))
    elif kind == "hoek_brown":                                 # generalized
        out = replace(base, law=md.HOEK_BROWN, sigma_ci=float(params["sigci"]),
                      mb=float(params["mb"]), s=float(params["s"]), a=float(params["a"]))
    elif kind == "hoek_brown_classic":
        out = replace(base, law=md.HOEK_BROWN, sigma_ci=float(params["sigci"]),
                      mb=float(params["m"]), s=float(params["s"]), a=0.5)
    else:
        report.not_brought.append(say("fem.import.strength_not_brought", material=name,
                                      criterion=kind))
        return base
    report.brought.append(say("fem.import.strength_brought", material=name, criterion=kind,
                              law=out.law))
    report.defaults.append(say("fem.import.strength_defaults", material=name))
    return out


#: the core's pore-pressure models that come, by their value (the model's
#: methods have the same values, ``model.PORE_METHODS``)
_METHODS = {"none": md.PORE_NONE, "water_table": md.WATER_TABLE, "piezometric": md.PIEZOMETRIC,
            "ru": md.PORE_RU, "constant": md.PORE_CONSTANT, "fem": md.PORE_FEM}
#: the core's functions k(psi) -> the model's (spec 017, D4, D14; the Simple
#: one has no published source and comes as the constant one, said)
_K_PSI = {"constant": "constant", "brooks_corey": "brooks_corey",
          "fredlund_xing": "fredlund_xing", "gardner": "gardner",
          "van_genuchten": "van_genuchten", "user_defined": "user", "simple": "constant"}


def hydraulic_of(h, name: str, report, gamma_w: float | None = None) -> md.Hydraulic:
    """The hydraulic property of a material of OGR Slip2D (the core's
    ``HydraulicProperties``) as this program's (spec 017, D14), with its
    retention and, with ``gamma_w``, mv = Ss / gamma_w (spec 018, D16): the
    values of its file, theta_s, theta_r, and the alpha and n of the
    retention (``retention_alpha`` and ``vg_n``, the van Genuchten
    function's when it is that one)."""
    model = _K_PSI.get(h.model.value, "constant")
    if h.model.value == "simple":
        report.changed.append(say("fem.import.k_psi_simple", material=name))
    values = dict(k2_k1=float(h.k2_k1), angle=float(h.k1_angle_deg), model=model,
                  kr_min=float(h.kr_min))
    for key in md.K_PSI_PARAMETERS[model]:
        if key == "vg_m":
            values[key] = float(h.vg_m) if h.vg_custom_m else None
        else:
            values[key] = float(getattr(h, key))
    if model == "user":
        values["user_curve"] = tuple((float(a), float(b)) for a, b in h.user_curve)
    else:
        values["ks"] = float(h.ks)
    values.update(wc_sat=float(h.wc_sat), wc_res=float(h.wc_res))
    if model != "van_genuchten":
        values.update(wc_alpha=float(h.retention_alpha()), wc_n=float(h.vg_n))
    if gamma_w:
        values["mv"] = float(h.specific_storage) / float(gamma_w)
    return md.Hydraulic(**values)
_GRID_METHODS = {"grid_total_head": "total_head", "grid_pressure_head": "pressure_head",
                 "grid_pore_pressure": "pore_pressure"}


def _water(project, materials, report):
    """The water of a Slip2D project (spec 010, T9): the water surfaces, the
    materials with their water, the water settings and the id here of each
    water surface of the project; what does not come, said."""
    from ogr_core.hydraulic.water_surfaces import resolve_water_surface
    gw = project.settings.groundwater
    surfaces, ids = [], {}
    for b in project.boundaries:
        if b.btype not in (BoundaryType.WATER_TABLE, BoundaryType.PIEZOMETRIC):
            continue
        kind = md.WATER_TABLE if b.btype == BoundaryType.WATER_TABLE else md.PIEZOMETRIC
        vs = tuple((float(v.x), float(v.y)) for v in b.polyline.vertices)
        if len(vs) >= 2 and vs[0][0] > vs[-1][0]:
            vs = tuple(reversed(vs))
            report.changed.append(say("fem.import.water_reversed", surface=b.id))
        s = md.WaterSurface(f"w{len(surfaces) + 1}", kind, vs, b.name or "")
        if md.problems(md.Model(water_surfaces=(s,))) and any(
                p.rule == "water_surface" for p in md.problems(md.Model(water_surfaces=(s,)))):
            report.not_brought.append(say("fem.import.water_surface_bad", surface=b.id))
            continue
        ids[b.id] = s.id
        surfaces.append(s)
    if surfaces:
        report.brought.append(say("fem.import.water_surfaces", count=len(surfaces)))
    grid = None
    if project.water_pressure_grid is not None:
        kind = _GRID_METHODS.get(gw.method)
        g = project.water_pressure_grid
        if kind is None:
            report.not_brought.append(say("fem.import.grid_unused", method=gw.method))
        else:
            grid = md.WaterGrid(kind, g.interpolation, tuple(
                (float(x), float(y), float(v)) for x, y, v in g.points))
            report.brought.append(say("fem.import.grid", kind=kind, count=len(g.points)))
            if g.allow_suction:
                report.not_brought.append(say("fem.import.suction"))
    if gw.method in ("fea_steady", "fea_transient"):
        report.not_brought.append(say("fem.import.fea_conditions"))
    for flag, code in ((gw.excess_pore_pressure, "fem.import.excess"),
                       (gw.rapid_drawdown, "fem.import.drawdown"),
                       (gw.transient, "fem.import.transient")):
        if flag:
            report.not_brought.append(say(code))
    water = md.WaterSettings(float(gw.pore_fluid_unit_weight), float(gw.default_hu),
                             bool(gw.auto_hu), grid)
    out = []
    by_id = {mat.id: mat for mat in project.materials}
    # the flow (spec 017, D14): when some material takes its pressure from it,
    # every material brings its hydraulic property (the flow crosses them all)
    flow = any(_METHODS.get(by_id[x.id].pore_pressure.value) == md.PORE_FEM for x in materials)
    for x in materials:
        mat = by_id[x.id]
        name = repr(x.id)
        method = _METHODS.get(mat.pore_pressure.value)
        if flow and getattr(mat, "hydraulic", None) is not None:
            x = replace(x, hydraulic=hydraulic_of(mat.hydraulic, name, report,
                                                  float(gw.pore_fluid_unit_weight)))
        if method == md.PORE_FEM and x.hydraulic is None:
            report.not_brought.append(say("fem.import.fem_no_hydraulic", material=name))
            method = md.PORE_NONE
        values = dict(use_grid=bool(mat.use_grid), use_sat_unit_weight=bool(mat.use_sat_unit_weight),
                      sat_unit_weight=float(mat.sat_unit_weight) if mat.use_sat_unit_weight
                      else None)
        if method is None:
            report.not_brought.append(say("fem.import.pore_fem", material=name))
            method = md.PORE_NONE
        if method in (md.WATER_TABLE, md.PIEZOMETRIC):
            btype = (BoundaryType.WATER_TABLE if method == md.WATER_TABLE
                     else BoundaryType.PIEZOMETRIC)
            b = resolve_water_surface(project, mat.water_surface_id, btype)
            if b is None or b.id not in ids:
                report.not_brought.append(say("fem.import.no_surface", material=name))
                method = md.PORE_NONE
            else:
                if mat.water_surface_id != b.id:
                    report.changed.append(say("fem.import.surface_resolved", material=name,
                                              surface=ids[b.id]))
                values.update(water_surfaces=(ids[b.id],),
                              hu=None if mat.hu is None else float(mat.hu),
                              auto_hu=bool(mat.auto_hu))
        elif method == md.PORE_RU:
            values["ru"] = float(mat.ru)
        elif method == md.PORE_CONSTANT:
            values["constant_u"] = max(0.0, float(mat.constant_u))
        if getattr(mat, "phi_b", None):
            report.not_brought.append(say("fem.import.phi_b", material=name))
        if getattr(mat, "undrained_behaviour", False):
            report.not_brought.append(say("fem.import.undrained", material=name))
        out.append(replace(x, pore_pressure=method, **values))
    if any(x.pore_pressure != md.PORE_NONE for x in out) or grid is not None:
        report.brought.append(say("fem.import.water_of_materials"))
    if flow:
        report.brought.append(say("fem.import.hydraulic"))
    return tuple(surfaces), tuple(out), water, ids


def open_slip2d(path) -> tuple[md.Model, Report]:
    """The FEM model of a ``.ogr`` of OGR Slip2D, and what was done."""
    project = Project.load(Path(path))
    report = Report()
    regions = project.resolve_regions()
    if not regions:
        raise md.ModelError([md.Problem("external", "file",
                                        "the Slip2D model has no external boundary or no "
                                        "regions")])
    drawn = [(v.x, v.y) for b in project.boundaries
             if b.btype in (BoundaryType.EXTERNAL, BoundaryType.MATERIAL)
             for v in b.polyline.vertices]
    xs, ys = [p[0] for p in drawn], [p[1] for p in drawn]
    tol = SNAP * (math.hypot(max(xs) - min(xs), max(ys) - min(ys)) or 1.0)
    loop, chains = _geometry(regions, _Snap(drawn, tol))

    # the loads, inserting their ends in the external loop
    loads_in = []
    for ld in project.distributed_loads:
        try:
            loop, ins0, s = _insert(loop, (ld.start.x, ld.start.y), tol)
            loop, ins1, e = _insert(loop, (ld.end.x, ld.end.y), tol)
        except ValueError:
            report.not_brought.append(say("fem.import.load_off_external", name=ld.name or ld.id))
            continue
        for ins, q in ((ins0, s), (ins1, e)):
            if ins is not None:
                report.changed.append(say("fem.import.vertex_for_load", point=str(q),
                                          name=ld.name or ld.id))
        loads_in.append((ld, s, e))
    points_in = []
    for ld in project.line_loads:
        try:
            loop, seg, q = _insert(loop, (ld.point.x, ld.point.y), tol)
        except ValueError:
            report.not_brought.append(say("fem.import.point_off_external", name=ld.name or ld.id))
            continue
        if seg is not None:
            report.changed.append(say("fem.import.vertex_for_point", point=str(q),
                                      name=ld.name or ld.id))
        points_in.append((ld, seg, q))
    n = len(loop)

    materials = tuple(_material(mat, report) for mat in project.materials)
    surfaces, materials, water, surface_ids = _water(project, materials, report)
    clicks = [(a["x"], a["y"]) for a in project.region_assignments]
    assignments = []
    for r in regions:
        if r.material_id is None:
            report.not_brought.append(say("fem.import.region_no_material"))
            continue
        assignments.append(md.Assignment(_inside_point(r), r.material_id, (False,)))
        if not any(r.contains(x, y) for x, y in clicks):
            report.defaults.append(say("fem.import.region_inherited",
                                       material=repr(r.material_id),
                                       point=str(assignments[-1].point)))

    boundaries = [md.Boundary(EXTERNAL_ID, md.EXTERNAL, tuple(loop), True, name="External")]
    for k, (chain, closed) in enumerate(chains):
        boundaries.append(md.Boundary(f"material {k + 1}", md.MATERIAL, tuple(chain), closed,
                                      name=f"Material boundary {k + 1}"))

    # the distributed loads, forward along the loop
    loads = []
    for ld, s, e in loads_in:
        i, j = loop.index(s), loop.index(e)
        v0 = ld.magnitude_1
        v1 = ld.magnitude_1 if (ld.distribution == LoadDistribution.CONSTANT
                                or ld.magnitude_2 is None) else ld.magnitude_2
        angle = ld.angle_deg
        if _length(loop, i, j) > _length(loop, j, i):
            i, j, v0, v1 = j, i, v1, v0
            swapped = True
        else:
            swapped = False
        orientation = ld.orientation.value
        name = ld.name or ld.id
        if ld.orientation == LoadOrientation.NORMAL_TO_BOUNDARY:
            a, b = loop[i], loop[(i + 1) % n]
            tx, ty = b[0] - a[0], b[1] - a[1]
            into = (-ty, tx)                       # left of a forward side of an anticlockwise loop
            dx, dy = ld.direction_vector()
            if dx * into[0] + dy * into[1] < 0.0:
                v0, v1 = -v0, -v1
                report.changed.append(say("fem.import.normal_flipped", name=name))
            angle = 0.0
        elif ld.orientation == LoadOrientation.ANGLE_TO_BOUNDARY and swapped:
            angle = angle + 180.0
            report.changed.append(say("fem.import.angle_reversed", name=name))
        elif ld.orientation in (LoadOrientation.VERTICAL, LoadOrientation.HORIZONTAL):
            angle = 0.0
        loads.append(md.DistributedLoad(md.Span(EXTERNAL_ID, loop[i], loop[j]), v0, v1,
                                        orientation, angle, (1.0,), name))
    for ld, seg, p in points_in:
        name = ld.name or ld.id
        if ld.orientation in (LoadOrientation.VERTICAL, LoadOrientation.HORIZONTAL):
            loads.append(md.PointLoad(p, ld.magnitude, ld.orientation.value, 0.0, (1.0,), name))
        elif ld.orientation == LoadOrientation.ANGLE_FROM_HORIZONTAL:
            loads.append(md.PointLoad(p, ld.magnitude, md.ANGLE_FROM_HORIZONTAL, ld.angle_deg,
                                      (1.0,), name))
        elif seg is None:
            report.not_brought.append(say("fem.import.point_at_corner", name=name,
                                          orientation=_orientation(ld)))
        else:
            k = loop.index(p)
            a, b = loop[k - 1], loop[(k + 1) % n]
            if a[0] > b[0]:
                a, b = b, a                        # the ground's left-to-right tangent
            length = math.dist(a, b)
            tx, ty = (b[0] - a[0]) / length, (b[1] - a[1]) / length
            nx, ny = ty, -tx                       # into the ground, Slip2D's convention
            if ld.orientation == LoadOrientation.NORMAL_TO_BOUNDARY:
                dx, dy = nx, ny
            else:
                r = math.radians(ld.angle_deg)
                dx, dy = tx * math.cos(r) - ty * math.sin(r), tx * math.sin(r) + ty * math.cos(r)
            angle = math.degrees(math.atan2(dy, dx))
            loads.append(md.PointLoad(p, ld.magnitude, md.ANGLE_FROM_HORIZONTAL, angle, (1.0,), name))
            report.changed.append(say("fem.import.point_turned", name=name,
                                      orientation=_orientation(ld), angle=f"{angle:.6g}"))

    # the surface free, said; the sides in x and the base in x and y are the
    # default of the model below (pending 042-06, v0.0.219)
    surface = [s == terrain.SURFACE for s in terrain.sides(loop)]
    conditions = []
    if not all(surface):
        start = surface.index(False)
        runs, run = [], None
        for i in range(1, n + 1):
            k = (start + i) % n
            if surface[k]:
                run = [k] if run is None else run + [k]
            elif run:
                runs.append(run)
                run = None
        if run:
            runs.append(run)
        for run in runs:
            conditions.append(md.Condition(md.FREE, md.Span(EXTERNAL_ID, loop[run[0]],
                                                            loop[(run[-1] + 1) % n]),
                                           active=(True,), name="Surface"))
    report.defaults += [say("fem.import.default_conditions"), say("fem.import.default_materials"),
                        say("fem.import.default_field"), say("fem.import.default_stage_mesh")]
    report.brought += [say("fem.import.brought_boundaries", count=len(boundaries),
                           materials=len(chains)),
                       say("fem.import.brought_materials", count=len(materials)),
                       say("fem.import.brought_regions", count=len(assignments)),
                       say("fem.import.brought_loads", count=len(loads))]
    other = {}
    for b in project.boundaries:
        if b.btype not in (BoundaryType.EXTERNAL, BoundaryType.MATERIAL, BoundaryType.WATER_TABLE,
                           BoundaryType.PIEZOMETRIC, BoundaryType.TENSION_CRACK):
            other[b.btype.name] = other.get(b.btype.name, 0) + 1
    for name, count in sorted(other.items()):
        report.not_brought.append(say("fem.import.boundaries_of_type", count=count, kind=name))
    if project.supports:
        report.not_brought.append(say("fem.import.supports", count=len(project.supports)))
    if project.fem_mesh is not None or getattr(project, "seepage_result", None) is not None:
        report.not_brought.append(say("fem.import.water"))
    report.not_brought.append(say("fem.import.analysis_settings"))

    stage = md.Stage("1", "Stage 1")
    seismic = getattr(project, "seismic", None)
    if seismic is not None and seismic.enabled and (seismic.kh or seismic.kv):
        # spec 020, D5, D20: Slip2D's kh is a magnitude in the direction of
        # failure and its kv is positive down; here, the axes
        right_to_left = project.settings.units.failure_direction.value == "R2L"
        kh = -float(seismic.kh) if right_to_left else float(seismic.kh)
        stage = replace(stage, kh=kh, kv=-float(seismic.kv))
        report.brought.append(say("fem.import.seismic", kh=f"{kh:.6g}", kv=f"{-seismic.kv:.6g}"))
        if seismic.creates_excess_pore_pressure:
            report.not_brought.append(say("fem.import.seismic_excess"))
    if getattr(project, "seismic_records", None):
        report.not_brought.append(say("fem.import.seismic_records",
                                      count=len(project.seismic_records)))
    model = md.Model(
        summary=md.Summary(title=project.name, notes=f"Opened from the OGR Slip2D model {Path(path).name}"),
        boundaries=tuple(boundaries), materials=materials, water_surfaces=surfaces,
        water=water,
        stages=(stage,), assignments=tuple(assignments),
        conditions=tuple(conditions), loads=tuple(loads), default_restraint=md.SIDES_BASE)
    model = _cracks(project, model, regions, report, tol, surface_ids)
    return md.validate(model), report


#: the core's modes of the water of a crack that come (spec 020, D3, D20)
_CRACK_WATER = {"dry": md.CRACK_DRY, "filled": md.CRACK_FILLED,
                "percent_filled": md.CRACK_PERCENT,
                "filled_below_elevation": md.CRACK_ELEVATION,
                "filled_to_depth": md.CRACK_DEPTH,
                "use_water_table": md.CRACK_WATER_TABLE,
                "use_piezometric": md.CRACK_PIEZOMETRIC}


def _crack_surface(project, props, mode, ids) -> str | None:
    """The water surface of the crack of a Slip2D project (spec 041, D3): its
    water table (the first, the one its engine takes), or the piezometric
    line it names; None when it did not come."""
    if mode == md.CRACK_WATER_TABLE:
        found = next((b for b in project.boundaries if b.btype == BoundaryType.WATER_TABLE), None)
        return None if found is None else ids.get(found.id)
    return ids.get(props.piezo_id)


def _cracks(project, model: md.Model, regions, report, tol, ids) -> md.Model:
    """The tension cracks of Slip2D (spec 020, D20): each a boundary of kind
    tension_crack (x strictly monotonic; one that is not does not come), its
    ends on the external loop put in it as vertices, the pieces of the
    regions it cuts assigned the material of their region; the water of the
    project's crack on every one."""
    from shapely.geometry import LineString, Polygon
    from shapely.ops import split
    lines = [b for b in project.boundaries if b.btype == BoundaryType.TENSION_CRACK]
    if not lines:
        return model
    props = project.tension_crack_properties
    mode = _CRACK_WATER.get(props.mode.value)
    surface = None
    if mode in md.CRACK_SURFACE_KINDS:
        surface = _crack_surface(project, props, mode, ids)
        mode = mode if surface is not None else None
    if mode is None:
        report.not_brought.append(say("fem.import.crack_water_surface", mode=props.mode.value))
        mode = md.CRACK_DRY
    external = model.boundary(EXTERNAL_ID)
    loop = list(external.vertices)
    boundaries = list(model.boundaries)
    assignments = list(model.assignments)
    cracks = []
    for k, b in enumerate(lines):
        pts = [(float(v.x), float(v.y)) for v in b.polyline.vertices]
        xs = [p[0] for p in pts]
        if not (all(a < c for a, c in zip(xs, xs[1:])) or all(a > c for a, c in zip(xs, xs[1:]))):
            report.not_brought.append(say("fem.import.crack_not_monotonic", name=b.id))
            continue
        for end in (pts[0], pts[-1]):
            try:
                loop, ins, q = _insert(loop, end, tol)
            except ValueError:
                continue                    # an end inside: the line parts nothing there
            if q != end:
                pts[pts.index(end)] = q
        bid = f"crack {k + 1}"
        boundaries.append(md.Boundary(bid, md.TENSION_CRACK, tuple(pts), False,
                                      name=f"Tension crack {k + 1}"))
        cracks.append(md.TensionCrack(
            bid, mode, float(props.percent_filled) if mode == md.CRACK_PERCENT else 100.0,
            float(props.elevation) if mode == md.CRACK_ELEVATION else None,
            float(props.depth) if mode == md.CRACK_DEPTH else None, surface))
        # the line a hair past its ends, so that it parts a region whose side
        # it ends on (shapely does not split by a line that only touches)
        (ax, ay), (bx, by) = pts[0], pts[1]
        (cx, cy), (dx, dy) = pts[-2], pts[-1]
        la, lb = math.hypot(ax - bx, ay - by) or 1.0, math.hypot(dx - cx, dy - cy) or 1.0
        e = 1e-6 * _scale(loop)
        line = LineString([(ax + e * (ax - bx) / la, ay + e * (ay - by) / la)] + pts[1:-1]
                          + [(dx + e * (dx - cx) / lb, dy + e * (dy - cy) / lb)])
        for r in regions:
            if r.material_id is None:
                continue
            poly = Polygon(_ring(r.polygon), [_ring(h) for h in getattr(r, "holes", None) or ()])
            if not poly.intersects(line):
                continue
            for piece in split(poly, line).geoms:
                if not any(piece.contains(_point(a.point)) for a in assignments):
                    q = piece.representative_point()
                    assignments.append(md.Assignment((float(q.x), float(q.y)), r.material_id,
                                                     (False,)))
        report.brought.append(say("fem.import.crack", name=bid, water=mode))
    boundaries[0] = replace(external, vertices=tuple(loop))
    return replace(model, boundaries=tuple(boundaries), assignments=tuple(assignments),
                   tension_cracks=tuple(cracks))


def _point(p):
    from shapely.geometry import Point
    return Point(p)
