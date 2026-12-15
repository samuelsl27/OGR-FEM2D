# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The models of cases 075 to 077 (spec 029, T10) through the program: built
as an engineer would (boundaries, materials, the thermal settings and
conditions, history points), meshed by the mapped mesh with the divisions of
each case (rule 9), calculated into their results file, and read back as the
window reads them (``results/thermal.ThermalView``). Not a test file: the
runner only collects test_*.py.

The closed forms are in ``tests/_thermal_029.py``; the data, in each case's
esperado.json (``modelo``), read here and not copied.

* **075**: the plate 1 x 1 m, its top at 500 C (with its two corners, by two
  conditions at its vertices) and the other sides at 100 C; A, the mapped
  mesh of 2 x 2 cells cut into eight triangles; B, 20 x 20 with six nodes.
* **076**: the bar 20 x 1 m at 0 C, a flux of 1 W/m2 into its left end, the
  rest adiabatic; one stage of 1 s in 100 steps; the profile along y = 0.5.
* **077**: the column 0.1 x 10 m at 20 C, its base at 20 C, a convection to
  -15 C through h = 40 at its top; five regions stacked, finer upwards; one
  day in 200 steps growing 3 %; the history of the middle of its top.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

import numpy as np

import _thermal_029 as ref
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import edit, ogr_file, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import thermal as rt

CASES = Path(__file__).resolve().parents[1] / "validacion" / "casos"
IDS = {"075": "075-placa-cuadrada-estacionaria", "076": "076-barra-con-flujo-en-el-extremo",
       "077": "077-superficie-convectiva"}
NODES = {"T6": 6, "Q4": 4, "T3": 3, "Q8": 8}


def case(k: str) -> dict:
    return json.loads((CASES / IDS[k] / "esperado.json").read_text(encoding="utf-8"))


def _rectangle(w: float, h: float, nx: int, ny: int) -> md.Boundary:
    return md.Boundary("e", md.EXTERNAL, ((0.0, 0.0), (w, 0.0), (w, h), (0.0, h)), True,
                       tuple(md.SegmentAttr(k, None, d) for k, d in
                             ((0, nx), (1, ny), (2, nx), (3, ny))), name="Exterior")


def _model(boundaries, assignments, npe: int, prop: md.ThermalProperty, stage_time=None,
           name: str = "", **settings) -> md.Model:
    n = len(assignments)
    return md.Model(
        summary=md.Summary(name, "", "2026-12-15", "validacion/casos"),
        boundaries=tuple(boundaries),
        materials=(md.Material("m", "Terreno", 1.0e4, 0.3, thermal=prop),),
        stages=(md.Stage("1", "Calor", time=stage_time),),
        assignments=tuple(md.Assignment(p, "m", (False,)) for p in assignments)[:n],
        mesh_settings=g.MeshSettings(kind=g.MAPPED, nodes_per_element=npe),
        thermal=md.ThermalSettings(enabled=True, **settings))


# ------------------------------------------------------------------------ the models
def model_075(variant: str) -> md.Model:
    c = case("075")["modelo"]
    mesh = c["malla"][variant]
    a = c["lado"]
    m = _model((_rectangle(a, a, mesh["divisiones"], mesh["divisiones"]),), [(0.5 * a, 0.5 * a)],
               NODES[mesh["elemento"]], md.ThermalProperty(conductivity=c["k"]),
               name=f"Caso 075 {variant}")
    top = md.Span("e", (a, a), (0.0, a))
    m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, c["T_superior"], span=top,
                                   name="superior")
    for start, end in (((0.0, a), (0.0, 0.0)), ((0.0, 0.0), (a, 0.0)), ((a, 0.0), (a, a))):
        m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, c["T_lateral"],
                                       span=md.Span("e", start, end))
    for v in ((0.0, a), (a, a)):
        m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, c["T_superior"], vertex=v,
                                       name="esquina")
    return m


def model_076() -> md.Model:
    c = case("076")["modelo"]
    mesh = c["malla"]
    m = _model((_rectangle(c["L"], c["ancho"], mesh["nx"], mesh["ny"]),),
               [(0.5, 0.5 * c["ancho"])], NODES[mesh["elemento"]],
               md.ThermalProperty(conductivity=c["k"], capacity=c["rho_c"]), c["fin"],
               "Caso 076", transient=True, initial_temperature=c["T0"], steps=c["pasos"],
               growth=c["crecimiento"], theta=c["theta"],
               lumped=c["capacidad"] != "consistente")
    return edit.add_thermal_condition(m, md.THERMAL_FLUX, c["q"],
                                      span=md.Span("e", (0.0, c["ancho"]), (0.0, 0.0)),
                                      name="flujo")


def model_077() -> md.Model:
    c = case("077")["modelo"]
    w, top = c["ancho"], c["alto"]
    pieces = c["malla"]["tramos_desde_arriba"]
    levels = [top]
    for length, _n in pieces:
        levels.append(levels[-1] - length)
    levels[-1] = 0.0                                        # the base, exactly
    up = list(reversed(levels))                              # 0 ... 10
    divisions = list(reversed([n for _l, n in pieces]))      # from the base up
    right = [(w, y) for y in up]
    left = [(0.0, y) for y in reversed(up)]
    vertices = [(0.0, 0.0)] + right + left[:-1]
    segments, k = [md.SegmentAttr(0, None, 1)], 1
    for d in divisions:                                      # up the right side
        segments.append(md.SegmentAttr(k, None, d))
        k += 1
    segments.append(md.SegmentAttr(k, None, 1))              # the top
    k += 1
    for d in reversed(divisions):                            # down the left side
        segments.append(md.SegmentAttr(k, None, d))
        k += 1
    ext = md.Boundary("e", md.EXTERNAL, tuple(vertices), True, tuple(segments), name="Columna")
    cuts = [md.Boundary(f"c{i}", md.MATERIAL, ((0.0, y), (w, y)), False,
                        (md.SegmentAttr(0, None, 1),)) for i, y in enumerate(up[1:-1])]
    seeds = [(0.5 * w, 0.5 * (a + b)) for a, b in zip(up, up[1:])]
    alpha_kw = dict(transient=True, initial_temperature=c["T0"], steps=c["pasos"],
                    growth=c["crecimiento"], theta=c["theta"],
                    lumped=c["capacidad"] != "consistente")
    m = _model([ext] + cuts, seeds, NODES[c["malla"]["elemento"]],
               md.ThermalProperty(conductivity=c["k"], capacity=c["rho_c"]), c["fin"],
               "Caso 077", **alpha_kw)
    m = edit.add_thermal_condition(m, md.THERMAL_CONVECTION, c["T_medio"],
                                   span=md.Span("e", (w, top), (0.0, top)), h=c["h"],
                                   name="superficie")
    m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, c["T_base"],
                                   span=md.Span("e", (0.0, 0.0), (w, 0.0)), name="base")
    return edit.add_history_points(m, [(0.5 * w, top)], "superficie")


# ------------------------------------------------------------------ the model files
FILES = {("075", "modelo_a.ogrfem2d"): lambda: model_075("A"),
         ("075", "modelo_b.ogrfem2d"): lambda: model_075("B"),
         ("076", "modelo.ogrfem2d"): model_076, ("077", "modelo.ogrfem2d"): model_077}


def file_path(k: str, name: str) -> Path:
    return CASES / IDS[k] / name


def write_files() -> None:
    """Each model meshed into its case's folder, to open it in the program
    (run by hand: ``python tests/_case_075_077.py``)."""
    for (k, name), build in FILES.items():
        ogr_file.write(translate.mesh(build()), file_path(k, name))


# --------------------------------------------------------------------- calculating
def heat(m: md.Model):
    """The model meshed, calculated into its file and its heat read back."""
    m = translate.mesh(m)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "modelo.ogrfem2d"
        ogr_file.write(m, path)
        done = calc.calculate(m, path, RUST)
        if done.status != "complete":
            raise RuntimeError(f"{m.summary.title}: {done.status} {done.reason}")
        r = calc.open_results(path, m).results
        tv = rt.ThermalView(r, 0)
        # the view reads the file: kept open only here
        return tv, m, {"temperature": tv.temperature.copy(), "times": tv.history()[0],
                       "history": tv.history()[1], "notes": tv.data["notes"]}


def measure_075(variant: str) -> dict:
    tv, m, _d = heat(model_075(variant))
    e = case("075")["esperado"]
    got = [tv.at("temperature", *p) for p in e["puntos"]]
    return {"centro": got[0], "puntos": got,
            "error": [abs(a - b) for a, b in zip(got, e["serie"])],
            "elementos": len(m.mesh.elements), "nudos": len(m.mesh.nodes)}


def measure_076() -> dict:
    tv, m, d = heat(model_076())
    xs = np.round(np.arange(0.0, 2.5001, 0.05), 10)
    got = np.array([tv.at("temperature", x, 0.5) for x in xs])
    exact = ref.half_space_flux(xs, 1.0)
    return {"T0": float(got[0]), "error": float(np.max(np.abs(got - exact)) / exact[0]),
            "balance": d["notes"]["balance"], "elementos": len(m.mesh.elements)}


def measure_077() -> dict:
    tv, m, d = heat(model_077())
    c = case("077")["modelo"]
    t, h = d["times"], d["history"][:, 0]
    exact = ref.convective_surface(t, c["T0"], c["T_medio"], c["h"], c["k"], c["k"] / c["rho_c"])
    late = t >= 600.0
    return {"un_dia": float(h[-1]), "error_dia": float(abs(h[-1] - exact[-1])),
            "error_desde_600": float(np.max(np.abs(h[late] - exact[late]))),
            "error_arranque": float(np.max(np.abs(h[1:] - exact[1:]))),
            "primer_paso": float(t[1]), "pasos": len(t) - 1, "elementos": len(m.mesh.elements),
            "avisos": d["notes"].get("warnings", [])}


if __name__ == "__main__":
    write_files()
