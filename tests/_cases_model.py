# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The models of the validation cases that have a ``modelo.ogrfem2d`` (spec 004,
D4), and the comparisons of cases 006 and 007 (not a test file: the runner
only collects test_*.py; the study of spec 004 uses it too).

* **005**, Kirsch with the general mesh (validacion/casos/005-...): the
  square of half-side 100 m with the hole of radius 1 m in four arcs, the
  hole excavated in the stage; the mesh of its esperado.json;
* **006**, the strip load (validacion/casos/006-...): the half of the
  half-space of 200 x 200 m, a vertex at (1, 0), the load on (1, 0) -> (0, 0);
  a window [0, w] x [-w, 0] of size h, the strip segment divided into pieces
  of h, a bound of 50 h on every side;
* **007**, the spherical cavity (validacion/casos/007-...): the quarter of
  the corona 1 <= R <= 21 m in the meridian plane, the cavity a region
  excavated in the stage; a window [0, w] x [0, w] of size h, the nodes of
  the excavation's boundary spread with pieces of about h, a bound of 50 h.

Every value is in kPa (D5): the cases are written in MPa, and their values
are integers, so the factor 1000 is exact. The comparisons convert the
engine's stresses back to MPa, the unit of the closed forms of specs 001 and
002, and to compression positive (D6), here and nowhere else.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import json
import math
from dataclasses import replace
from pathlib import Path

import _kirsch_mesh as km
import _sphere
import _strip
from ogr_fem2d.engine import initial_stress as ini
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import model as md
from ogr_fem2d.model import translate

CASES = Path(__file__).resolve().parents[1] / "validacion" / "casos"
KPA = 1000.0                      # kPa per MPa
B = md.Boundary


def case(name: str) -> dict:
    return json.loads((CASES / name / "esperado.json").read_text(encoding="utf-8"))


def path(name: str) -> Path:
    return CASES / name / "modelo.ogrfem2d"


# -------------------------------------------------------------------- 005
def model_005() -> md.Model:
    c = case("005-kirsch-malla-general")["modelo"]
    half, a, mesh = c["geometria"]["semilado_exterior"], c["geometria"]["a"], c["malla"]
    w, h = mesh["ventana"]["semilado"], mesh["ventana"]["h"]
    p0 = KPA * c["tension_inicial"]["p0"]
    return md.Model(
        summary=md.Summary("Caso 005: Kirsch con malla general", "", "2026-11-23",
                           "validacion/casos/005-kirsch-malla-general"),
        units="metric_mpa",
        boundaries=(B("ext", md.EXTERNAL, ((-half, -half), (half, -half), (half, half), (-half, half)),
                      True, name="Exterior"),
                    B("hole", md.EXCAVATION, ((a, 0.0), (0.0, a), (-a, 0.0), (0.0, -a)), True,
                      tuple(md.SegmentAttr(k, (0.0, 0.0)) for k in range(4)), name="Hueco")),
        materials=(md.Material("rock", "Roca", KPA * c["material"]["E"], c["material"]["nu"]),),
        stages=(md.Stage("1", "Excavación"),),
        assignments=(md.Assignment((0.5 * half, 0.0), "rock", (False,)),
                     md.Assignment((0.0, 0.0), "rock", (True,))),
        field=md.ConstantField(p0, p0, p0, 0.0),
        mesh_settings=g.MeshSettings(boundary_nodes=mesh["nudos_hueco"], max_size=mesh["cota_maxima"],
                                     quality_bound=mesh["B"],
                                     windows=(g.Window(((-w, -w), (w, -w), (w, w), (-w, w)), h),)))


def errors_005(m: md.Model, engine, outcome) -> dict:
    """The worst errors of the case, with the engine's stresses in MPa."""
    from dataclasses import replace
    mpa = replace(outcome, stresses=[None if s is None else tuple(v / KPA for v in s)
                                     for s in outcome.stresses])
    return km.worst_errors(_AsMesh(m), engine, mpa, km.P0, km.P0)


class _AsMesh:
    """The stored mesh where tests/_kirsch_mesh.py expects the mesher's."""

    def __init__(self, m):
        self.nodes = m.mesh.nodes
        self._b = {b.name: b for b in m.mesh.boundaries}

    def boundary(self, name):
        return self._b[name]


# -------------------------------------------------------------------- 006
def model_006(h: float, window: float = 6.0, max_factor: float = 50.0) -> md.Model:
    c = case("006-carga-en-faja-malla-general")["modelo"]
    w, d, b = c["geometria"]["W"], c["geometria"]["D"], c["geometria"]["b"]
    q = KPA * c["carga"]["q"]
    ext = B("ext", md.EXTERNAL, ((0.0, -d), (w, -d), (w, 0.0), (b, 0.0), (0.0, 0.0)), True,
            (md.SegmentAttr(3, divisions=math.ceil(b / h)),), name="Exterior")
    return md.Model(
        summary=md.Summary("Caso 006: carga en faja con malla general", "", "2026-11-23",
                           "validacion/casos/006-carga-en-faja-malla-general"),
        units="metric_mpa",
        boundaries=(ext,),
        materials=(md.Material("soil", "Semiespacio", KPA * c["material"]["E"], c["material"]["nu"]),),
        stages=(md.Stage("1", "Carga"),),
        assignments=(md.Assignment((0.5 * w, -0.5 * d), "soil", (False,)),),
        conditions=(md.Condition(md.FREE, md.Span("ext", (w, 0.0), (0.0, 0.0)), active=(True,),
                                 name="Superficie"),
                    md.Condition(md.X, md.Span("ext", (w, -d), (w, 0.0)), active=(True,),
                                 name="Lateral"),
                    md.Condition(md.X, md.Span("ext", (0.0, 0.0), (0.0, -d)), active=(True,),
                                 name="Simetría")),
        loads=(md.DistributedLoad(md.Span("ext", (b, 0.0), (0.0, 0.0)), q, q, factors=(1.0,),
                                  name="Faja"),),
        mesh_settings=g.MeshSettings(boundary_nodes=4, max_size=max_factor * h,
                                     windows=(g.Window(((0.0, 0.0), (0.0, -window), (window, -window),
                                                        (window, 0.0)), h),)))


def errors_006(engine, outcome, x_max=0.25, z_min=0.25, z_max=5.0) -> tuple[float, float, int]:
    """The worst |sigma_1 - Michell| and |sigma_3 - Michell| over q, at the
    integration points with x <= x_max and z_min <= z <= z_max."""
    points = ini.integration_point_coordinates(engine)
    e1 = e3 = 0.0
    count = 0
    for (x, y), s in zip(points, outcome.stresses):
        if s is None or x > x_max or not z_min <= -y <= z_max:
            continue
        s1, s3 = _strip.principal_compressive(tuple(v / KPA for v in s))
        m1, m3, _ = _strip.closed.strip_principal(x, -y)
        e1, e3 = max(e1, abs(s1 - m1) / _strip.Q), max(e3, abs(s3 - m3) / _strip.Q)
        count += 1
    return e1, e3, count


# -------------------------------------------------------------------- 007
def model_007(h: float, window: float = 3.0, max_factor: float = 50.0) -> md.Model:
    c = case("007-cavidad-esferica-malla-general")["modelo"]
    a, b = c["geometria"]["a"], c["geometria"]["b"]
    p0 = KPA * c["tension_inicial"]["p0"]
    ext = B("ext", md.EXTERNAL, ((0.0, 0.0), (a, 0.0), (b, 0.0), (0.0, b), (0.0, a)), True,
            (md.SegmentAttr(2, (0.0, 0.0)),), name="Exterior")
    cavity = B("cavity", md.EXCAVATION, ((0.0, 0.0), (a, 0.0), (0.0, a)), True,
               (md.SegmentAttr(1, (0.0, 0.0)),), name="Cavidad")
    nodes = math.ceil((2.0 * a + 0.5 * math.pi * a) / h)
    return md.Model(
        analysis=md.AXISYMMETRIC,
        summary=md.Summary("Caso 007: cavidad esférica con malla general", "", "2026-11-23",
                           "validacion/casos/007-cavidad-esferica-malla-general"),
        units="metric_mpa",
        boundaries=(ext, cavity),
        materials=(md.Material("rock", "Roca", KPA * c["material"]["E"], c["material"]["nu"]),),
        stages=(md.Stage("1", "Excavación"),),
        assignments=(md.Assignment((0.3 * b, 0.3 * b), "rock", (False,)),
                     md.Assignment((0.3 * a, 0.3 * a), "rock", (True,))),
        field=md.ConstantField(p0, p0, p0, 0.0),
        conditions=(md.Condition(md.Y, md.Span("ext", (0.0, 0.0), (b, 0.0)), active=(True,),
                                 name="Simetría"),
                    md.Condition(md.FREE, md.Span("ext", (0.0, b), (0.0, 0.0)), active=(True,),
                                 name="Eje")),
        mesh_settings=g.MeshSettings(boundary_nodes=nodes, max_size=max_factor * h,
                                     windows=(g.Window(((0.0, 0.0), (window, 0.0), (window, window),
                                                        (0.0, window)), h),)))


def errors_007(m: md.Model, engine, outcome) -> tuple[float, float, int, int]:
    """The worst relative errors of sigma_t (meridian and hoop) at the
    integration points of the active elements with a side on the cavity, and
    of u_R at the nodes on R = a, against the infinite medium (the case's
    reference)."""
    ctx = translate.context(m)
    seg = ctx.segment_of[("cavity", 1)]
    bd = ctx.mesh_boundary[seg]
    active = engine.stages[0].active
    elements = sorted({e for sides in bd.sides for e, _k in sides if active[e]})
    points = ini.integration_point_coordinates(engine)
    per = len(points) // len(engine.elements)
    closed = _sphere.closed
    sigma_t = 0.0
    count = 0
    for e in elements:
        for k in range(e * per, (e + 1) * per):
            stress = tuple(v / KPA for v in outcome.stresses[k])
            big_r, _sr, merid, hoop, _t = _sphere.spherical_compressive(points[k], stress)
            want = closed.sphere_infinite(big_r)[1]
            sigma_t = max(sigma_t, abs(merid / want - 1.0), abs(hoop / want - 1.0))
            count += 1
    nodes = list(bd.nodes) + list(bd.mids)
    u_want = closed.sphere_infinite(closed.A)[2]
    u = 0.0
    for n in nodes:
        x, y = engine.nodes[n]
        r = math.hypot(x, y)
        inward = -(outcome.displacement[2 * n] * x + outcome.displacement[2 * n + 1] * y) / r
        u = max(u, abs(inward / u_want - 1.0))
    return sigma_t, u, count, len(nodes)


# ------------------------------------------------- 013, 014, 015: the footing
FOOTINGS = ("013-prandtl-zapata-tresca-malla-general", "014-prandtl-zapata-c-phi-malla-general",
            "015-zapata-circular-malla-general")
_FOOTING_TITLES = {
    FOOTINGS[0]: "Caso 013: zapata en faja de Tresca con malla general",
    FOOTINGS[1]: "Caso 014: zapata en faja con cohesión y rozamiento, con malla general",
    FOOTINGS[2]: "Caso 015: zapata circular con malla general",
}
#: the segment of the external boundary under the footing: (b, 0) -> (0, 0)
FOOTING_SEGMENT = 3


def footing_mesh_settings(b: float, h: float, boundary_nodes: int = 4) -> g.MeshSettings:
    """The mesh of the footing cases (their esperado.json, "malla"): three
    nested windows from the axis and the surface, of bounds h, 2 h and 4 h,
    and 8 h beyond."""
    def box(x, y):
        return ((0.0, 0.0), (0.0, -y), (x, -y), (x, 0.0))

    return g.MeshSettings(boundary_nodes=boundary_nodes, max_size=8.0 * h,
                          windows=(g.Window(box(1.5 * b, 0.5 * b), h),
                                   g.Window(box(3.0 * b, 1.5 * b), 2.0 * h),
                                   g.Window(box(6.0 * b, 3.0 * b), 4.0 * h)))


def model_footing(name: str, h: float | None = None) -> md.Model:
    """The rigid smooth footing of case 013 (Tresca), 014 (cohesion and
    friction) or 015 (circular, in axisymmetry) as a model, not meshed: the
    half of the medium with a vertex at the edge of the footing; the surface
    free, the sides restrained in x (the axis, in axisymmetry, free: the
    engine holds it), the bottom the default of the external boundary; the
    settlement an imposed displacement on the footing's segment, in y only
    (smooth), one stage per settlement in totals; the settings of the
    solution, those of the case. ``h``: the size of its mesh; None is the
    case's."""
    c = case(name)["modelo"]
    geo, mat, foot, stage = c["geometria"], c["material"], c["zapata"], c["fase"]
    axisymmetric = c["analisis"] == "axisimetria"
    b, w, d = geo["a" if axisymmetric else "b"], geo["W"], geo["D"]
    h = c["malla"]["h"] if h is None else h
    if h is None:
        raise ValueError(f"{name}: its mesh is not fixed yet")
    factors = tuple(foot["f"])
    every = (True,) * len(factors)
    ext = B("ext", md.EXTERNAL, ((0.0, -d), (w, -d), (w, 0.0), (b, 0.0), (0.0, 0.0)), True,
            (md.SegmentAttr(FOOTING_SEGMENT, divisions=math.ceil(b / h)),), name="Exterior")
    side = (md.Condition(md.FREE, md.Span("ext", (0.0, 0.0), (0.0, -d)), active=every, name="Eje")
            if axisymmetric else
            md.Condition(md.X, md.Span("ext", (0.0, 0.0), (0.0, -d)), active=every, name="Simetría"))
    return md.Model(
        analysis=md.AXISYMMETRIC if axisymmetric else md.PLANE_STRAIN,
        summary=md.Summary(_FOOTING_TITLES[name], "", "2026-12-05", f"validacion/casos/{name}"),
        units="metric_mpa",
        boundaries=(ext,),
        materials=(md.Material("soil", "Terreno", KPA * mat["E"], mat["nu"], law=md.MOHR_COULOMB,
                               cohesion=KPA * mat["c"], phi=mat["phi"], psi=mat["psi"]),),
        stages=tuple(md.Stage(str(k + 1), f"{f:g} delta") for k, f in enumerate(factors)),
        assignments=(md.Assignment((0.5 * w, -0.5 * d), "soil", (False,) * len(factors)),),
        conditions=(md.Condition(md.FREE, md.Span("ext", (w, 0.0), (0.0, 0.0)), active=every,
                                 name="Superficie"),
                    md.Condition(md.X, md.Span("ext", (w, -d), (w, 0.0)), active=every,
                                 name="Lateral"),
                    side,
                    md.Condition(md.DISPLACEMENT, md.Span("ext", (b, 0.0), (0.0, 0.0)),
                                 uy=-foot["delta"], factors=factors, name="Zapata")),
        solver=md.SolverSettings(tolerance=stage["tolerancia"],
                                 max_iterations=stage["iteraciones_max"],
                                 max_cuts=stage["particiones_max"], steps=stage["escalones"],
                                 line_search=stage["busqueda_lineal"]),
        mesh_settings=footing_mesh_settings(b, h, c["malla"]["nudos_contorno"]))


def footing_nodes(m: md.Model) -> list[int]:
    """The nodes of the mesh on the footing's segment, corners and
    mid-sides."""
    ctx = translate.context(m)
    bd = ctx.mesh_boundary[ctx.segment_of[("ext", FOOTING_SEGMENT)]]
    return list(bd.nodes) + list(bd.mids)


def footing_pressure(m: md.Model, outcome, nodes=None) -> float:
    """The mean pressure under the footing at the end of a stage, in MPa and
    positive downward: minus the vertical reactions of the nodes of its
    segment, over b (a strip, per metre out of the plane) or over pi a^2 (a
    circle: in axisymmetry the reactions are those of the whole ring)."""
    b = m.boundaries[0].vertices[FOOTING_SEGMENT][0]
    area = math.pi * b ** 2 if m.analysis == md.AXISYMMETRIC else b
    nodes = footing_nodes(m) if nodes is None else nodes
    return -sum(outcome.reactions[n][1] for n in nodes) / area / KPA


# --------------------------------------------- 016 to 021: the strength reduction
SSR_FOOTINGS = ("016-prandtl-presion-tresca-ssr", "017-prandtl-presion-c-phi-ssr")
SLOPES = ("018-talud-arcilla-griffiths-lane-ssr", "019-talud-c-phi-griffiths-lane-ssr",
          "020-acads-1a-ssr", "021-arai-tagyo-ej1-ssr")
#: the slopes with water (spec 010, D15): 022 in two variants (its "variantes"), 023 one
WET_SLOPES = ("022-talud-sumergido-ssr", "023-arai-tagyo-ej3-ssr")
_SSR_TITLES = {
    SSR_FOOTINGS[0]: "Caso 016: presión de Prandtl en Tresca, por reducción de resistencia",
    SSR_FOOTINGS[1]: "Caso 017: presión de Prandtl con c y phi, por reducción de resistencia",
    SLOPES[0]: "Caso 018: talud de arcilla de Griffiths y Lane (ej. 3), por reducción de resistencia",
    SLOPES[1]: "Caso 019: talud c-phi de Griffiths y Lane (ej. 1), por reducción de resistencia",
    SLOPES[2]: "Caso 020: ACADS 1(a), por reducción de resistencia",
    SLOPES[3]: "Caso 021: Arai y Tagyo (1985), ej. 1, por reducción de resistencia",
    WET_SLOPES[0]: "Caso 022: talud sumergido de Duncan, Wright y Brandon, por reducción de "
                   "resistencia",
    WET_SLOPES[1]: "Caso 023: Arai y Tagyo (1985), ej. 3, con nivel freático, por reducción de "
                   "resistencia",
}
#: the growth of the bounds beyond the first window, by family (the esperado.json, "familias")
FAMILY_GROWTH = {"A": 2.0, "B": 1.5}


def _ssr_settings(c: dict) -> md.SsrSettings:
    s = c["ssr"]
    return md.SsrSettings(active=True, stage=None, mode={"busqueda": "search",
                                                         "barrido": "sweep"}[s["modo"]],
                          initial=s["inicial"], step=s["paso"], tolerance=s["tolerancia"],
                          f_min=s["f_min"], f_max=s["f_max"], max_trials=s["pruebas_max"])


def _solver(stage: dict) -> md.SolverSettings:
    return md.SolverSettings(tolerance=stage["tolerancia"], max_iterations=stage["iteraciones_max"],
                             max_cuts=stage["particiones_max"], steps=stage["escalones"],
                             line_search=stage["busqueda_lineal"])


def ssr_footing_mesh_settings(b: float, h: float, family: str = "A",
                              boundary_nodes: int = 4) -> g.MeshSettings:
    """The mesh of cases 016 and 017: the three nested windows of the
    footing cases with bounds h, k h and k^2 h, k^3 h beyond; k = 2 in
    family A (that of cases 013 and 014), 1.5 in family B."""
    k = FAMILY_GROWTH[family]
    if family == "A":
        return footing_mesh_settings(b, h, boundary_nodes)

    def box(x, y):
        return ((0.0, 0.0), (0.0, -y), (x, -y), (x, 0.0))

    return g.MeshSettings(boundary_nodes=boundary_nodes, max_size=k ** 3 * h,
                          windows=(g.Window(box(1.5 * b, 0.5 * b), h),
                                   g.Window(box(3.0 * b, 1.5 * b), k * h),
                                   g.Window(box(6.0 * b, 3.0 * b), k ** 2 * h)))


def model_ssr_footing(name: str, variant: str, h: float | None = None,
                      family: str | None = None) -> md.Model:
    """Case 016 or 017, variant ``variant`` ("a" or "b"), as a model, not
    meshed: the geometry, the material and the boundary of its sibling (013
    or 014), a uniform pressure q (normal, into the ground: on the flat
    surface, vertical and downward) on the footing's segment in one stage,
    the settings of the solution of the case, and its strength reduction on
    that stage. ``h`` and ``family``: the size of its mesh and its family;
    None is the case's (the family, A when the case has none)."""
    case_ = case(name)
    c = case_["modelo"]
    geo, mat = c["geometria"], c["material"]
    b, w, d = geo["b"], geo["W"], geo["D"]
    h = c["malla"]["h"] if h is None else h
    if h is None:
        raise ValueError(f"{name}: its mesh is not fixed yet")
    family = (c["malla"]["familia"] or "A") if family is None else family
    q = KPA * next(v["q"] for v in case_["variantes"] if v["id"] == variant)
    ext = B("ext", md.EXTERNAL, ((0.0, -d), (w, -d), (w, 0.0), (b, 0.0), (0.0, 0.0)), True,
            (md.SegmentAttr(FOOTING_SEGMENT, divisions=math.ceil(b / h)),), name="Exterior")
    every = (True,)
    return md.Model(
        summary=md.Summary(f"{_SSR_TITLES[name]}, variante {variant}", "", "2026-12-05",
                           f"validacion/casos/{name}"),
        units="metric_mpa",
        boundaries=(ext,),
        materials=(md.Material("soil", "Terreno", KPA * mat["E"], mat["nu"], law=md.MOHR_COULOMB,
                               cohesion=KPA * mat["c"], phi=mat["phi"], psi=mat["psi"],
                               ssr=mat["ssr"]),),
        stages=(md.Stage("1", "Presión"),),
        assignments=(md.Assignment((0.5 * w, -0.5 * d), "soil", (False,)),),
        conditions=(md.Condition(md.FREE, md.Span("ext", (w, 0.0), (0.0, 0.0)), active=every,
                                 name="Superficie"),
                    md.Condition(md.X, md.Span("ext", (w, -d), (w, 0.0)), active=every,
                                 name="Lateral"),
                    md.Condition(md.X, md.Span("ext", (0.0, 0.0), (0.0, -d)), active=every,
                                 name="Simetría")),
        loads=(md.DistributedLoad(md.Span("ext", (b, 0.0), (0.0, 0.0)), q, q, md.NORMAL,
                                  factors=(1.0,), name="Presión"),),
        solver=_solver(c["fase"]),
        ssr=_ssr_settings(c),
        mesh_settings=ssr_footing_mesh_settings(b, h, family, c["malla"]["nudos_contorno"]))


def model_wet_slope(name: str, variant: str | None = None, h: float | None = None,
                    deeper: float = 0.0) -> md.Model:
    """Case 022 (variant "a" or "b") or 023 as a model, not meshed: the
    slope of ``model_slope`` with its water (spec 010): one water table, all
    the width of the model (022: horizontal at the level of the variant;
    023: the polyline of the case), taken by the one material with Hu = 1 in
    the stage; gamma_w the case's (rule 12: 022 takes the book's, not the
    program's). The ponded water and the pore pressure come with the stage
    from the preprocess. ``deeper``: metres added under the foundation (the
    study of the domain of 022), the base lowered by that much."""
    case_ = case(name)
    c = case_["modelo"]
    water = c["agua"]
    m = model_slope(name, h)
    if deeper:
        pts = m.boundaries[0].vertices
        base = min(y for _x, y in pts)
        low = tuple((x, y - deeper if y == base else y) for x, y in pts)
        m = replace(m, boundaries=(replace(m.boundaries[0], vertices=low),),
                    conditions=tuple(replace(k, span=replace(k.span, start=_lowered(
                        k.span.start, base, deeper), end=_lowered(k.span.end, base, deeper)))
                                     for k in m.conditions),
                    assignments=tuple(replace(a, point=(a.point[0], a.point[1] - deeper))
                                      for a in m.assignments))
    xs = [x for x, _y in m.boundaries[0].vertices]
    if variant is not None:
        level = next(v["nivel"] for v in case_["variantes"] if v["id"] == variant)
        table = ((min(xs), level), (max(xs), level))
    else:
        table = tuple((float(x), float(y)) for x, y in water["nivel"])
    m = replace(m, summary=replace(m.summary, title=m.summary.title + (
        f", variante {variant}" if variant else ""), date="2026-12-06"),
                water_surfaces=(md.WaterSurface("w1", md.WATER_TABLE, table, "Nivel freático"),),
                water=md.WaterSettings(gamma_w=water["gamma_w"]))
    mat = m.materials[0]
    m = replace(m, materials=(replace(mat, pore_pressure=md.WATER_TABLE,
                                      water_surfaces=("w1",) * len(m.stages), hu=water["hu"],
                                      use_sat_unit_weight=c["material"]["usa_gamma_sat"]),))
    said = md.problems(m)
    if said:
        raise md.ModelError(said)
    return m


def _lowered(p, base: float, deeper: float):
    return (p[0], p[1] - deeper) if p[1] == base else p


def ssr_path(name: str, variant: str | None = None) -> Path:
    """The file of a case of the strength reduction: that of its variant
    (016 and 017, one per pressure: its "archivo"), or the case's."""
    c = case(name)
    if variant is None:
        return CASES / name / c["modelo"]["archivo"]
    return CASES / name / next(v["archivo"] for v in c["variantes"] if v["id"] == variant)


def ssr_model(name: str, variant: str | None = None) -> md.Model:
    """The model of a case of the strength reduction with the mesh its
    study fixed, meshed: what its file holds."""
    m = (model_ssr_footing(name, variant) if name in SSR_FOOTINGS else
         model_wet_slope(name, variant) if name in WET_SLOPES else model_slope(name))
    return translate.mesh(m)


def model_slope(name: str, h: float | None = None) -> md.Model:
    """Case 018, 019, 020 or 021 as a model, not meshed (``slope``, with
    the case's contour, material, solution, search and title); a uniform
    mesh of bound ``h`` (None: the case's)."""
    c = case(name)["modelo"]
    h = c["malla"]["h"] if h is None else h
    if h is None:
        raise ValueError(f"{name}: its mesh is not fixed yet")
    return slope(c["geometria"]["contorno"], c["material"], h, c["fase"], c["ssr"],
                 _SSR_TITLES[name], f"validacion/casos/{name}")


def slope(contour, mat: dict, h: float, stage: dict, ssr: dict, title: str,
          where: str = "") -> md.Model:
    """A slope as the cases build it, not meshed: its contour, its material
    (a dict of the cases' «material»: E, nu, c, phi, psi, gamma, ssr) with
    its unit weight loaded from zero in the stage (body force, no initial
    stress: spec 009, D13), the vertical sides held in x, the base (the
    lowest side) fixed by the default of the external boundary, the rest
    free; the settings of the solution (the cases' «fase») and the strength
    reduction (their «ssr») on its one stage; a uniform mesh of bound h."""
    pts = tuple((float(x), float(y)) for x, y in contour)
    ext = B("ext", md.EXTERNAL, pts, True, name="Exterior")
    base = min(y for _x, y in pts)
    conditions = []
    for k, (p, q) in enumerate(zip(pts, pts[1:] + pts[:1])):
        span = md.Span("ext", p, q)
        if p[0] == q[0]:
            conditions.append(md.Condition(md.X, span, active=(True,), name=f"Lado {k}"))
        elif not (p[1] == q[1] == base):
            conditions.append(md.Condition(md.FREE, span, active=(True,), name=f"Superficie {k}"))
    xs = [x for x, _y in pts]
    inside = (0.5 * (min(xs) + max(xs)), base + 0.5)
    return md.Model(
        summary=md.Summary(title, "", "2026-12-05", where),
        units="metric_kpa",
        boundaries=(ext,),
        materials=(md.Material("soil", "Terreno", mat["E"], mat["nu"], unit_weight=mat["gamma"],
                               initial_loading=md.BODY_FORCE, law=md.MOHR_COULOMB,
                               cohesion=mat["c"], phi=mat["phi"], psi=mat["psi"],
                               ssr=mat["ssr"]),),
        stages=(md.Stage("1", "Peso propio"),),
        assignments=(md.Assignment(inside, "soil", (False,)),),
        conditions=tuple(conditions),
        solver=_solver(stage),
        ssr=_ssr_settings({"ssr": ssr}),
        mesh_settings=g.MeshSettings(kind=g.UNIFORM, size=h))
