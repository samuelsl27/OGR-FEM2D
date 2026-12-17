# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The models of the cases of spec 020 (052 to 056) and their measures (not a
test file: the runner only collects test_*.py).

* **052** (VER-STR-25, Gibson): the layer of 7 x 4 m, x = 0 an axis of
  symmetry, the strip of 10 kPa on 0 <= x <= 1, E = E0 + 299 (-y) from the
  datum y = 0 (the surface), nu = 0.495, elastic; the settlement of the
  surface nodes compared with the series of
  spec/completed/020-complementos-ssr/comprobaciones/gibson.py;
* **053** to **056**: the slopes of the strength reduction, built as
  ``_cases_model.slope`` builds those of spec 009 (the contour, the material,
  the weight from nought in the one stage, the sides held in x, the base
  fixed, a uniform mesh of bound h), with what each adds: the seismic of the
  stage (053), ru (053 b), the two materials and the cohesion varying from
  the top of the clay (054), the power curve (055), the tension crack full
  of water (056).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import json
import math
from dataclasses import replace
from pathlib import Path

import _cases_model as cm
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import model as md
from ogr_fem2d.model import translate

CASES = Path(__file__).resolve().parents[1] / "validacion" / "casos"
GIBSON, SEISMIC, SU, POWER, CRACK = ("052-carga-en-faja-gibson", "053-talud-sismico-loukidis",
                                     "054-terraplen-su-variable",
                                     "055-talud-curva-potencial-baker",
                                     "056-talud-grieta-acads-1b")
SSR_CASES = (SEISMIC, SU, POWER, CRACK)


def case(name: str) -> dict:
    return json.loads((CASES / name / "esperado.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ 052
def gibson_052(h_top: float, h_far: float, top_band: float = 1.0) -> md.Model:
    """The layer of case 052, meshed: graded, h_top in the window 0 <= x <= 2
    m, -top_band <= y <= 0, h_far elsewhere; the strip side in pieces of
    h_top."""
    c = case(GIBSON)["modelo"]
    width, depth, b = c["geometria"]["ancho"], c["geometria"]["fondo"], 1.0
    mat = c["material"]
    pts = ((0.0, -depth), (width, -depth), (width, 0.0), (b, 0.0), (0.0, 0.0))
    ext = md.Boundary("ext", md.EXTERNAL, pts, True,
                      (md.SegmentAttr(3, divisions=math.ceil(b / h_top - 1e-9)),),
                      name="Exterior")
    conditions = (md.Condition(md.X, md.Span("ext", (0.0, 0.0), (0.0, -depth)), active=(True,),
                               name="Simetría"),
                  md.Condition(md.X, md.Span("ext", (width, -depth), (width, 0.0)),
                               active=(True,), name="Lateral"),
                  md.Condition(md.FREE, md.Span("ext", (width, 0.0), (0.0, 0.0)), active=(True,),
                               name="Superficie"))
    load = md.DistributedLoad(md.Span("ext", (b, 0.0), (0.0, 0.0)), c["carga"]["q"],
                              c["carga"]["q"], md.VERTICAL, 0.0, (1.0,), "Faja")
    soil = md.Material("soil", "Suelo de Gibson", mat["E0"], mat["nu"],
                       variations=(md.Variation("E", md.DATUM, 0.0, mat["alpha"]),))
    window = g.Window(((0.0, 0.0), (0.0, -top_band), (2.0 * b, -top_band), (2.0 * b, 0.0)), h_top)
    settings = g.MeshSettings(boundary_nodes=5, max_size=h_far, windows=(window,))
    m = md.Model(summary=md.Summary("Caso 052: carga en faja sobre un suelo de Gibson", "",
                                    "2026-12-11", f"validacion/casos/{GIBSON}"),
                 boundaries=(ext,), materials=(soil,), stages=(md.Stage("1", "Carga"),),
                 assignments=(md.Assignment((width / 2, -depth / 2), "soil", (False,)),),
                 conditions=conditions, loads=(load,), mesh_settings=settings)
    return translate.mesh(m)


def settlement_052(m: md.Model, outcome, xs) -> list[float]:
    """The settlement (m, positive down) of the surface at ``xs``: linear
    between the nodes of y = 0 on either side."""
    nodes = sorted((p[0], k) for k, p in enumerate(m.mesh.nodes) if p[1] == 0.0)
    u = outcome.displacement
    out = []
    for x in xs:
        for (x0, a), (x1, b) in zip(nodes, nodes[1:]):
            if x0 <= x <= x1:
                t = 0.0 if x1 == x0 else (x - x0) / (x1 - x0)
                out.append(-((1 - t) * u[2 * a + 1] + t * u[2 * b + 1]))
                break
    return out


# ---------------------------------------------------------- 053 to 056
def _slope(name: str, h: float, contour=None, material=None) -> md.Model:
    c = case(name)["modelo"]
    mat = material or c["material"]
    return cm.slope(contour or c["geometria"]["contorno"], mat, h, c["fase"], c["ssr"],
                    f"Caso {name[:3]}", f"validacion/casos/{name}")


def seismic_053(variant: str, h: float) -> md.Model:
    c = case(SEISMIC)
    v = next(x for x in c["variantes"] if x["id"] == variant)
    m = _slope(SEISMIC, h)
    m = replace(m, stages=(replace(m.stages[0], kh=v["kh"], kv=v["kv"]),))
    if v["ru"]:
        m = replace(m, materials=(replace(m.materials[0], pore_pressure=md.PORE_RU,
                                          ru=v["ru"]),))
    return m


#: feet and pounds to metres and kN (exact: 1 ft = 0.3048 m, 1 lbf = 4.4482216152605 N),
#: as case 022
FT, PSF = 0.3048, 0.047880258980335835
PCF = PSF / FT                      # psf/ft and pcf to kPa/m and kN/m3


def su_054(variant: str, h: float) -> md.Model:
    """The embankment on the clay of case 054, in SI (the case is in feet and
    pounds; converted exactly, as case 022): the contour with a vertex at
    (140, 20) ft, the top of the clay a material boundary (40, 20)-(140, 20),
    the cohesion of the clay from the top of its layer; ``h`` in metres."""
    c = case(SU)
    v = next(x for x in c["variantes"] if x["id"] == variant)
    mats = c["modelo"]["materiales"]
    ft = lambda p: [FT * p[0], FT * p[1]]                       # noqa: E731
    contour = [ft(p) for p in ([0, 0], [140, 0], [140, 20], [140, 40], [90, 40], [40, 20],
                                [0, 20])]
    clay = dict(c=PSF * mats["arcilla"]["c"], phi=mats["arcilla"]["phi"],
                psi=mats["arcilla"]["psi"], gamma=PCF * mats["arcilla"]["gamma"],
                E=PSF * mats["E"], nu=mats["nu"], ssr=True)
    m = _slope(SU, h, contour, clay)
    top = md.Boundary("top", md.MATERIAL, (tuple(ft((40, 20))), tuple(ft((140, 20)))), False,
                      name="Arcilla")
    # the fill's cohesion: 0.1 kPa, not the card's 0 (the engine has no stiffness at the apex
    # of the cone with c = 0 on a free surface, spec 016; the case's «por_que_c»)
    fill = replace(m.materials[0], id="fill", name="Terraplén",
                   cohesion=mats["terraplen"].get("c_kPa", PSF * mats["terraplen"]["c"]),
                   phi=mats["terraplen"]["phi"],
                   psi=mats["terraplen"]["psi"], unit_weight=PCF * mats["terraplen"]["gamma"])
    soil = replace(m.materials[0], id="clay", name="Arcilla",
                   variations=((md.Variation("cohesion", md.LAYER_TOP, None, PCF * v["cz"]),)
                               if v["cz"] else ()))
    return replace(m, boundaries=m.boundaries + (top,), materials=(soil, fill),
                   assignments=(md.Assignment(tuple(ft((70, 10))), "clay", (False,)),
                                md.Assignment(tuple(ft((100, 30))), "fill", (False,))))


def power_055(variant: str, h: float) -> md.Model:
    c = case(POWER)
    v = next(x for x in c["variantes"] if x["id"] == variant)
    base = dict(E=c["modelo"]["E"], nu=c["modelo"]["nu"], gamma=c["modelo"]["gamma"],
                ssr=True, c=v.get("c", 1.0), phi=v.get("phi", 30.0), psi=v.get("psi", 0.0))
    m = _slope(POWER, h, material=base)
    if v["ley"] == "power_curve":
        x = replace(m.materials[0], law=md.POWER_CURVE, cohesion=None, phi=None, psi=0.0,
                    pc_a=v["a"], pc_b=v["b"], pc_d=v["d"], pc_dilation=v["r"])
        m = replace(m, materials=(x,))
    return m


def crack_056(h: float, water: str | None = md.CRACK_FILLED) -> md.Model:
    """ACADS 1(b) with the band of cracks (``water`` None: no band)."""
    c = case(CRACK)["modelo"]
    m = _slope(CRACK, h)
    if water is None:
        return m
    contour = [[20, 20], [70, 20], [70, 31], [70, 35], [50, 35], [30, 25], [20, 25], [20, 21]]
    m = _slope(CRACK, h, contour)
    line = tuple((float(x), float(y)) for x, y in c["geometria"]["grieta"])
    crack = md.Boundary("crack", md.TENSION_CRACK, line, False, name="Grieta")
    band = md.Assignment((40.0, 29.0), "soil", (False,))
    return replace(m, boundaries=m.boundaries + (crack,), assignments=m.assignments + (band,),
                   tension_cracks=((md.TensionCrack("crack", water),)
                                   if water != md.CRACK_DRY else ()))


# ------------------------------------------------------- the files of the bench
def ssr_model(name: str, variant: str | None) -> md.Model:
    """The model of a variant (None: the case's) of 053 to 056 with the mesh
    its study fixed (``malla.h``), meshed: what its file holds."""
    c = case(name)
    h = c["modelo"]["malla"]["h"]
    if name == SEISMIC:
        m = seismic_053(variant, h)
    elif name == SU:
        m = su_054(variant, h)
    elif name == POWER:
        m = power_055(variant, h)
    else:
        m = crack_056(h)
    return translate.mesh(m)


def ssr_path(name: str, variant: str | None) -> Path:
    c = case(name)
    if variant is None:
        return CASES / name / c["modelo"]["archivo"]
    return CASES / name / next(v["archivo"] for v in c["variantes"] if v["id"] == variant)
