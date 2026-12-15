# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The models of cases 078 to 080 (spec 030, T10) through the program: built
as an engineer would (boundaries, materials with their thermal property and
expansion, a liner, the restraints and the thermal conditions of every
stage), meshed by the mapped mesh with the divisions of each case (rule 9),
calculated into their results file with Rust, and read back. Not a test
file: the runner only collects test_*.py.

The closed form of 080 is in ``tests/_thermal_030.py``; the data, in each
case's esperado.json (``modelo``), read here and not copied.

* **078** (VER-THM-15): the column 0.1 x 1 m, its base held vertically and
  its left corner both ways; its weight in stage 1; 125, 250 and 500 C on
  its top and its base in stages 1 to 3; A with nu = 0, B with nu = 0.3.
* **079** (VER-THM-16): a steel liner of 10 m on the left side of a soft
  column of 1 x 10 m that expands as much (nu = 0 in both); 20 and 60 C.
* **080**: the ring r = 0.3 to 1 m, 0.05 m high, in axisymmetry with its
  top and its base held vertically (w = 0, the long cylinder in plane
  strain of Timoshenko and Goodier); 0 C in stage 1, 100 C inside and 0
  outside in stage 2.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

import numpy as np

import _thermal_030 as ref
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import edit, ogr_file, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.results import calculate as calc

CASES = Path(__file__).resolve().parents[1] / "validacion" / "casos"
IDS = {"078": "078-columna-que-se-dilata", "079": "079-viga-que-se-dilata",
       "080": "080-cilindro-hueco-termico"}
NODES = {"T6": 6, "Q4": 4, "T3": 3, "Q8": 8}


def case(k: str) -> dict:
    return json.loads((CASES / IDS[k] / "esperado.json").read_text(encoding="utf-8"))


def _rectangle(x0: float, w: float, h: float, nx: int, ny: int) -> md.Boundary:
    pts = ((x0, 0.0), (x0 + w, 0.0), (x0 + w, h), (x0, h))
    return md.Boundary("e", md.EXTERNAL, pts, True,
                       tuple(md.SegmentAttr(k, None, d) for k, d in
                             ((0, nx), (1, ny), (2, nx), (3, ny))), name="Exterior")


def _spans(x0: float, w: float, h: float) -> dict:
    return {"base": md.Span("e", (x0, 0.0), (x0 + w, 0.0)),
            "right": md.Span("e", (x0 + w, 0.0), (x0 + w, h)),
            "top": md.Span("e", (x0 + w, h), (x0, h)),
            "left": md.Span("e", (x0, h), (x0, 0.0))}


def _temperatures(m: md.Model, span: md.Span, values) -> md.Model:
    m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, values[0], span=span)
    return edit.set_thermal_condition(m, len(m.thermal_conditions) - 1, values=tuple(values))


# ------------------------------------------------------------------------ the models
def model_078(variant: str) -> md.Model:
    c = case("078")
    mo, nu = c["modelo"], c["esperado"][variant]["nu"]
    w, h, mesh = mo["ancho"], mo["alto"], mo["malla"]
    prop = md.ThermalProperty(conductivity=mo["k"], expansion=mo["alpha"])
    temps = mo["temperaturas"]
    m = md.Model(
        summary=md.Summary(f"078 {variant}: la columna que se dilata", "", "2026-12-15",
                           "validacion/casos"),
        boundaries=(_rectangle(0.0, w, h, mesh["nx"], mesh["ny"]),),
        materials=(md.Material("m", "Terreno", mo["E"], nu, unit_weight=mo["gamma"],
                               initial_loading=md.BODY_FORCE, thermal=prop),),
        stages=tuple(md.Stage(str(k + 1), f"{t:g} °C") for k, t in enumerate(temps)),
        assignments=(md.Assignment((0.5 * w, 0.5 * h), "m", (False,) * len(temps)),),
        mesh_settings=g.MeshSettings(kind=g.MAPPED, nodes_per_element=NODES[mesh["elemento"]]),
        thermal=md.ThermalSettings(enabled=True), default_restraint=md.FREE)
    s = _spans(0.0, w, h)
    m = edit.add_condition(m, md.Y, span=s["base"])
    m = edit.add_condition(m, md.XY, vertex=(0.0, 0.0))
    for k in ("top", "base"):
        m = _temperatures(m, s[k], temps)
    return m


def model_079() -> md.Model:
    c = case("079")
    mo = c["modelo"]
    w, h, mesh, col, beam = mo["ancho"], mo["alto"], mo["malla"], mo["columna"], mo["viga"]
    prop = md.ThermalProperty(conductivity=col["k"], expansion=col["alpha"])
    temps = mo["temperaturas"]
    m = md.Model(
        summary=md.Summary("079: la viga que se dilata", "", "2026-12-15", "validacion/casos"),
        boundaries=(_rectangle(0.0, w, h, mesh["nx"], mesh["ny"]),),
        materials=(md.Material("m", "Suelo blando", col["E"], col["nu"],
                               unit_weight=col["gamma"], initial_loading=md.BODY_FORCE,
                               thermal=prop),),
        stages=tuple(md.Stage(str(k + 1), f"{t:g} °C") for k, t in enumerate(temps)),
        assignments=(md.Assignment((0.5 * w, 0.5 * h), "m", (False,) * len(temps)),),
        mesh_settings=g.MeshSettings(kind=g.MAPPED, nodes_per_element=NODES[mesh["elemento"]]),
        thermal=md.ThermalSettings(enabled=True), default_restraint=md.FREE)
    s = _spans(0.0, w, h)
    m = edit.add_condition(m, md.Y, span=s["base"])
    m = edit.add_condition(m, md.XY, vertex=(0.0, 0.0))
    for k in ("top", "base"):
        m = _temperatures(m, s[k], temps)
    m = edit.add_liner_property(m, "acero", name="Acero", components=(md.LinerComponent(
        beam["E"], beam["nu"], beam["espesor"], unit_weight=beam["gamma"]),))
    m = edit.set_liner_property(m, "acero", expansion=beam["alpha"])
    return edit.add_liner(m, "acero", md.Span("e", (0.0, 0.0), (0.0, h)), name="Viga")


def model_080() -> md.Model:
    c = case("080")
    mo = c["modelo"]
    a, b, h, mesh = mo["a"], mo["b"], mo["alto"], mo["malla"]
    prop = md.ThermalProperty(conductivity=mo["k"], expansion=mo["alpha"])
    m = md.Model(
        summary=md.Summary("080: el cilindro hueco con flujo de calor estacionario", "",
                           "2026-12-15", "validacion/casos"),
        analysis=md.AXISYMMETRIC,
        boundaries=(_rectangle(a, b - a, h, mesh["nx"], mesh["ny"]),),
        materials=(md.Material("m", "Cilindro", mo["E"], mo["nu"], thermal=prop),),
        stages=(md.Stage("1", "0 °C"), md.Stage("2", "Flujo estacionario")),
        assignments=(md.Assignment((0.5 * (a + b), 0.5 * h), "m", (False, False)),),
        mesh_settings=g.MeshSettings(kind=g.MAPPED, nodes_per_element=NODES[mesh["elemento"]]),
        thermal=md.ThermalSettings(enabled=True), default_restraint=md.FREE)
    s = _spans(a, b - a, h)
    m = edit.add_condition(m, md.Y, span=s["base"])
    m = edit.add_condition(m, md.Y, span=s["top"])
    m = _temperatures(m, s["left"], (0.0, mo["Ti"]))
    return _temperatures(m, s["right"], (0.0, 0.0))


FILES = {("078", "modelo_a.ogrfem2d"): lambda: model_078("A"),
         ("078", "modelo_b.ogrfem2d"): lambda: model_078("B"),
         ("079", "modelo.ogrfem2d"): model_079, ("080", "modelo.ogrfem2d"): model_080}


def file_path(k: str, name: str) -> Path:
    return CASES / IDS[k] / name


def write_files() -> None:
    """Each model meshed into its case's folder, to open it in the program
    (run by hand: ``python tests/_case_078_080.py``)."""
    for (k, name), build in FILES.items():
        ogr_file.write(translate.mesh(build()), file_path(k, name))


# --------------------------------------------------------------------- calculating
def results(m: md.Model):
    """The model meshed, calculated with Rust into its file, its results read."""
    m = translate.mesh(m)
    folder = tempfile.mkdtemp()
    path = Path(folder) / "modelo.ogrfem2d"
    ogr_file.write(m, path)
    done = calc.calculate(m, path, RUST)
    if done.status != "complete":
        raise RuntimeError(f"{m.summary.title}: {done.status} {done.reason}")
    return calc.open_results(path, m).results, m


def measure_078(variant: str) -> dict:
    r, m = results(model_078(variant))
    c = case("078")
    nu, alpha = c["esperado"][variant]["nu"], c["modelo"]["alpha"]
    t = c["modelo"]["temperaturas"]
    nodes = np.asarray(r.mesh().nodes)
    base = np.asarray(r.field(0, "displacement"))
    out = {"elementos": len(m.mesh.elements)}
    for k in (1, 2):
        u = np.asarray(r.field(k, "displacement")) - base
        stretch = (1.0 + nu) * alpha * (t[k] - t[0])
        top = stretch * nodes[:, 1].max()
        out[f"fase{k + 1}"] = {
            "cabeza": float(u[np.argmax(nodes[:, 1]), 1]),
            "error": float(max(np.max(np.abs(u[:, 1] - stretch * nodes[:, 1])),
                               np.max(np.abs(u[:, 0] - stretch * nodes[:, 0])))) / top}
    return out


def measure_079() -> dict:
    r, m = results(model_079())
    c = case("079")
    mo = c["modelo"]
    dt = mo["temperaturas"][1] - mo["temperaturas"][0]
    alpha = mo["viga"]["alpha"]
    nodes = np.asarray(r.mesh().nodes)
    du = np.asarray(r.field(1, "displacement")) - np.asarray(r.field(0, "displacement"))
    on = [n for n in range(len(nodes)) if nodes[n, 0] == 0.0]
    top = alpha * dt * mo["alto"]
    err = max(abs(du[n, 1] - alpha * dt * nodes[n, 1]) for n in on) / top
    force_scale = mo["viga"]["E"] * mo["viga"]["espesor"] * alpha * dt
    def nmq(k):
        return np.array([[n, mo_, q] for f in r.beam_stage(k)["beam_forces"]
                         for _s, n, mo_, q, _y in f.points])
    change = np.abs(nmq(1) - nmq(0))
    return {"cabeza": float(du[max(on, key=lambda n: nodes[n, 1]), 1]), "error": float(err),
            "esfuerzos": float(change.max()) / force_scale, "elementos": len(m.mesh.elements)}


def measure_080() -> dict:
    r, m = results(model_080())
    mo = case("080")["modelo"]
    a, b, ti = mo["a"], mo["b"], mo["Ti"]
    args = (a, b, ti, mo["E"], mo["nu"], mo["alpha"])
    nodes = np.asarray(r.mesh().nodes)
    u = np.asarray(r.field(1, "displacement"))
    _t, ue, *_ = ref.hollow_cylinder(nodes[:, 0], *args)
    pts = np.asarray(r.mesh().points)
    s = np.asarray(r.field(1, "stress"))            # (r, z, theta, rz), tension positive
    _t, _u, sr, st, sz = ref.hollow_cylinder(pts[:, 0], *args)
    rr = np.linspace(a, b, 2001)
    max_u = float(np.max(np.abs(ref.hollow_cylinder(rr, *args)[1])))
    max_t = float(np.max(np.abs(ref.hollow_cylinder(rr, *args)[3])))
    return {"u": float(np.max(np.abs(u[:, 0] - ue))) / max_u,
            "w": float(np.max(np.abs(u[:, 1]))) / max_u,
            "sigma_r": float(np.max(np.abs(s[:, 0] - sr))) / max_t,
            "sigma_theta": float(np.max(np.abs(s[:, 2] - st))) / max_t,
            "sigma_z": float(np.max(np.abs(s[:, 1] - sz))) / max_t,
            "u_a": float(u[np.argmin(nodes[:, 0]), 0]), "u_b": float(u[np.argmax(nodes[:, 0]), 0]),
            "elementos": len(m.mesh.elements)}


if __name__ == "__main__":
    write_files()
