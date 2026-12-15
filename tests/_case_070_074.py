# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The models of cases 070 to 074 (spec 028, T15) through the program: built
as an engineer would (boundaries, materials, conditions, the dynamic
settings, functions, loads, boundaries and history points), meshed by the
mapped mesh with the divisions of each case (rule 9), calculated into their
results file, and their histories read back as the window reads them. Not
a test file: the runner only collects test_*.py.

The closed forms and what is read from a history are in
``tests/_dynamics_028.py``; the data, in each case's esperado.json
(``modelo``), read here and not copied.

* **070**: the column 1 x 10 m, its base fixed (the default restraint), the
  laterals with x held, the top free; its weight acts at once in its one
  dynamic stage. The history of the top (its middle, (0.5, 10)).
* **071**: the bar 10.5 x 0.5 m, the right end fixed, the long sides with y
  held, the left end free, no weight; every point with v0 = 1 m/s at t = 0
  (towards the fixed end: the bar is pressed, and u along x is ``bar`` at
  0.5 m from the support). The history at (10, 0.25).
* **072**: one element 0.5 x 0.5 m on vertical springs at its two lower
  vertices, x held on its sides, no weight; a vertical force 10 sin(2 pi 10
  t) at each lower vertex. A, without damping; B, a damper of half of C at
  each; C, Rayleigh with the mass alone, alpha = C / M. The history at the
  centre.
* **073**: the column 2 x 20 m, y held all around, its base moved 0.01 m in
  x at once (a displacement imposed by a table that is 1 from t = 0); A, the
  top fixed; B, the top absorbing. The history at mid height (1, 10).
* **074**: the quarter of the annulus 10 to 100 m about the origin,
  axisymmetric about x = 0 (x held there) with y held on y = 0: a spherical
  cavity; the pressure p0 into the rock at once on the cavity, the outer
  arc absorbing, no weight. The histories at r = 20.51, 34.24 and 48.67 m
  on y = 0.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import json
import math
import tempfile
from pathlib import Path

import numpy as np

import _dynamics_028 as ref
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import edit, ogr_file, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import dynamic as rd

CASES = Path(__file__).resolve().parents[1] / "validacion" / "casos"
IDS = {"070": "070-columna-que-cae-por-su-peso", "071": "071-barra-con-velocidad-inicial",
       "072": "072-elemento-sobre-muelles", "073": "073-onda-de-corte-en-una-columna",
       "074": "074-voladura-en-cavidad-esferica"}
NODES = {"T6": 6, "Q4": 4, "T3": 3, "Q8": 8}


def case(k: str) -> dict:
    return json.loads((CASES / IDS[k] / "esperado.json").read_text(encoding="utf-8"))


def _rectangle(w: float, h: float, nx: int, ny: int) -> md.Boundary:
    return md.Boundary("e", md.EXTERNAL, ((0.0, 0.0), (w, 0.0), (w, h), (0.0, h)), True,
                       tuple(md.SegmentAttr(k, None, d) for k, d in
                             ((0, nx), (1, ny), (2, nx), (3, ny))), name="Exterior")


def _sides(w: float, h: float) -> dict:
    return {"base": md.Span("e", (0.0, 0.0), (w, 0.0)), "right": md.Span("e", (w, 0.0), (w, h)),
            "top": md.Span("e", (w, h), (0.0, h)), "left": md.Span("e", (0.0, h), (0.0, 0.0))}


def _model(boundaries, c: dict, loading: str, analysis: str = md.PLANE_STRAIN,
           seed=(0.5, 0.5), name: str = "") -> md.Model:
    mesh = c["malla"]
    return md.Model(
        analysis=analysis,
        summary=md.Summary(name, "", "2026-12-15", "validacion/casos"),
        boundaries=tuple(boundaries),
        materials=(md.Material("m", "Terreno", c["E"], c["nu"], unit_weight=c["gamma"],
                               initial_loading=loading),),
        stages=(md.Stage("1", "Dinámica", dynamic=True, time=c["fin"]),),
        assignments=(md.Assignment(seed, "m", (False,)),),
        mesh_settings=g.MeshSettings(kind=g.MAPPED, nodes_per_element=NODES[mesh["elemento"]]),
        dynamics=md.Dynamics(time_step=c["dt"], gamma=c["gamma_newmark"],
                             beta=c["beta_newmark"], gravity=c["g"]))


def _conditions(m: md.Model, held: dict) -> md.Model:
    for kind, span in held:
        m = edit.add_condition(m, kind, span=span)
    return m


def _constant(m: md.Model) -> md.Model:
    """``f``: 1 from t = 0, for ever."""
    return edit.set_time_function(m, "f", kind=md.FUNCTION_TABLE, points=((0.0, 1.0), (1.0, 1.0)))


# ------------------------------------------------------------------------ the models
def model_070() -> md.Model:
    c = case("070")["modelo"]
    w, h = c["w"], c["L"]
    s = _sides(w, h)
    m = _model((_rectangle(w, h, c["malla"]["nx"], c["malla"]["ny"]),), c, md.BODY_FORCE,
               name="Caso 070")
    m = _conditions(m, ((md.X, s["right"]), (md.X, s["left"]), (md.FREE, s["top"])))
    return edit.add_history_points(m, [(0.5 * w, h)], "cabeza")


def model_071() -> md.Model:
    c = case("071")["modelo"]
    w, h = c["L"], c["h"]
    s = _sides(w, h)
    m = _model((_rectangle(w, h, c["malla"]["nx"], c["malla"]["ny"]),), c, md.NO_LOADING,
               seed=(0.5 * w, 0.5 * h), name="Caso 071")
    m = _conditions(m, ((md.Y, s["base"]), (md.Y, s["top"]), (md.XY, s["right"]),
                        (md.FREE, s["left"])))
    m = edit.set_dynamics(m, vx0=c["v0"])
    return edit.add_history_points(m, [(w - c["x"], 0.5 * h)], "x = 0.5 m")


def model_072(variant: str) -> md.Model:
    c = case("072")["modelo"]
    a = c["lado"]
    s = _sides(a, a)
    m = _model((_rectangle(a, a, 1, 1),), c, md.NO_LOADING, seed=(0.5 * a, 0.5 * a),
               name=f"Caso 072 {variant}")
    m = _conditions(m, ((md.X, s["left"]), (md.X, s["right"]), (md.FREE, s["base"]),
                        (md.FREE, s["top"])))
    m = edit.set_time_function(m, "f", kind=md.FUNCTION_HARMONIC, frequency=c["f"])
    e = case("072")["esperado"]
    damping = 2.0 * c["xi"] * math.sqrt(e["M"] * e["K"])
    for v in ((0.0, 0.0), (a, 0.0)):
        m = edit.add_dynamic_load(m, md.DYN_FORCE, "f", vertex=v, y=c["P_vertice"])
        m = edit.add_dynamic_boundary(m, md.DYN_NODE, vertex=v, ky=c["k_vertice"],
                                      cy=0.5 * damping if variant == "B" else 0.0)
    if variant == "C":
        m = edit.set_dynamics(m, alpha=damping / e["M"])
    return edit.add_history_points(m, [(0.5 * a, 0.5 * a)], "centro")


def model_073(variant: str) -> md.Model:
    c = case("073")["modelo"]
    w, h = c["w"], c["L"]
    s = _sides(w, h)
    m = _model((_rectangle(w, h, c["malla"]["nx"], c["malla"]["ny"]),), c, md.NO_LOADING,
               seed=(0.5 * w, 0.5 * h), name=f"Caso 073 {variant}")
    m = _conditions(m, ((md.XY, s["base"]), (md.Y, s["right"]), (md.Y, s["left"]),
                        (md.XY if variant == "A" else md.Y, s["top"])))
    m = _constant(m)
    m = edit.add_dynamic_load(m, md.DYN_DISPLACEMENT, "f", span=s["base"], x=c["U"])
    if variant == "B":
        m = edit.add_dynamic_boundary(m, md.DYN_ABSORBING, span=s["top"])
    return edit.add_history_points(m, [(0.5 * w, 0.5 * h)], "media altura")


def model_074() -> md.Model:
    c = case("074")["modelo"]
    a, r = c["a"], c["R"]
    mesh = c["malla"]
    ext = md.Boundary("e", md.EXTERNAL, ((a, 0.0), (r, 0.0), (0.0, r), (0.0, a)), True,
                      (md.SegmentAttr(0, None, mesh["radial"]),
                       md.SegmentAttr(1, (0.0, 0.0), mesh["angular"]),
                       md.SegmentAttr(2, None, mesh["radial"]),
                       md.SegmentAttr(3, (0.0, 0.0), mesh["angular"])), name="Exterior")
    seed = (0.5 * (a + r) / math.sqrt(2.0),) * 2
    m = _model((ext,), c, md.NO_LOADING, md.AXISYMMETRIC, seed, name="Caso 074")
    cavity = md.Span("e", (0.0, a), (a, 0.0))
    m = _conditions(m, ((md.Y, md.Span("e", (a, 0.0), (r, 0.0))),
                        (md.X, md.Span("e", (0.0, r), (0.0, a))), (md.FREE, cavity)))
    m = _constant(m)
    m = edit.add_dynamic_load(m, md.DYN_TRACTION, "f", span=cavity, normal=c["p0"])
    m = edit.add_dynamic_boundary(m, md.DYN_ABSORBING, span=md.Span("e", (r, 0.0), (0.0, r)))
    return edit.add_history_points(m, [(x, 0.0) for x in c["puntos"]], "r")


# ------------------------------------------------------------------ the model files
#: the file of each model in its case's folder -> how it is built
FILES = {("070", "modelo.ogrfem2d"): model_070, ("071", "modelo.ogrfem2d"): model_071,
         ("072", "modelo_a.ogrfem2d"): lambda: model_072("A"),
         ("072", "modelo_b.ogrfem2d"): lambda: model_072("B"),
         ("072", "modelo_c.ogrfem2d"): lambda: model_072("C"),
         ("073", "modelo_a.ogrfem2d"): lambda: model_073("A"),
         ("073", "modelo_b.ogrfem2d"): lambda: model_073("B"),
         ("074", "modelo.ogrfem2d"): model_074}


def file_path(k: str, name: str) -> Path:
    return CASES / IDS[k] / name


def write_files() -> None:
    """Each model meshed into its case's folder, to open it in the
    program (run by hand: ``python tests/_case_070_074.py``)."""
    for (k, name), build in FILES.items():
        ogr_file.write(translate.mesh(build()), file_path(k, name))


# --------------------------------------------------------------------- calculating
def histories(m: md.Model, channel: str) -> tuple[np.ndarray, list[np.ndarray], md.Model]:
    """The model meshed, calculated into its file (the compiled engine) and
    the histories of ``channel`` at every point, as the window reads them."""
    m = translate.mesh(m)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "modelo.ogrfem2d"
        ogr_file.write(m, path)
        done = calc.calculate(m, path, RUST)
        if done.status != "complete":
            raise RuntimeError(f"{m.summary.title}: {done.status}")
        r = calc.open_results(path, m).results
        out = [rd.history(r, k, channel) for k in range(len(m.dynamics.points))]
        return out[0].times, [h.values for h in out], m


def measure_070() -> dict:
    t, (u,), _m = histories(model_070(), "uy")
    exact = np.array([ref.column_top(x) for x in t])
    e = case("070")["esperado"]
    return {"periodo": ref.period_of_minima(t, u), "minimo": float(u.min()),
            "historia": float(np.abs(u - exact).max() / abs(e["minimo"]))}


def measure_071() -> dict:
    t, (u,), _m = histories(model_071(), "ux")
    exact = np.array([ref.bar(ref.BAR["x"], x) for x in t])
    plateau = ref.plateau(t, u)
    return {"meseta": plateau, "periodo": ref.bar_period(t, u),
            "media_cuadratica": float(np.sqrt(np.mean((u - exact) ** 2)) / ref.BAR["x"]
                                      * ref.BAR["c"] / ref.BAR["v0"]),
            "maximo": float(np.abs(u - exact).max() / (ref.BAR["v0"] * ref.BAR["x"]
                                                       / ref.BAR["c"]))}


def measure_072(variant: str) -> dict:
    t, (u,), _m = histories(model_072(variant), "uy")
    xi = 0.0 if variant == "A" else case("072")["modelo"]["xi"]
    exact = np.array([ref.oscillator(x, xi) for x in t])
    return {"mayor": float(np.abs(u).max()),
            "historia": float(np.abs(u - exact).max() / np.abs(exact).max())}


def measure_073(variant: str) -> dict:
    t, (u,), _m = histories(model_073(variant), "ux")
    kind = "fixed" if variant == "A" else "absorbing"
    got = ref.shear_levels(t, u, kind)
    a = ref.SHEAR["L"] / 2 / ref.SHEAR["c"]
    return {"llegada": got["arrival"] * a, "niveles": [got["first"], got["second"],
                                                       got.get("third")]}


def measure_074() -> dict:
    t, us, m = histories(model_074(), "ux")
    out = {"media_cuadratica": [], "maximo": [], "picos": []}
    for r, u in zip(case("074")["modelo"]["puntos"], us):
        exact = np.array([ref.blast(r, x) for x in t])
        peak = np.abs(exact).max()
        out["picos"].append(float(np.abs(u).max()))
        out["media_cuadratica"].append(float(np.sqrt(np.mean((u - exact) ** 2)) / peak))
        out["maximo"].append(float(np.abs(u - exact).max() / peak))
    return out


if __name__ == "__main__":
    write_files()
