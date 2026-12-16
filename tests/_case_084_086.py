# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The models of cases 084 to 086 (spec 033, T13) through the program: built as
an engineer would (boundaries, materials with their thermal property and their
water that freezes, the thermal conditions of every stage, the constants),
meshed by the mapped mesh with the divisions of each case (rule 9),
calculated into their results file with Rust, and read back. Not a test
file: the runner only collects test_*.py.

The closed forms are in ``tests/_freezing_033.py``; the data, in each case's
esperado.json (``modelo``), read here and not copied.

* **084** (VER-THM-05): the column of water 0.1 x 10 m, -2 C, +2 C at its
  top; three transient stages to 10, 50 and 100 days.
* **085**: Lunardini's bar 0.1 x 2 m of Tubini's Table F1, -6 C at x = 0
  (the top), one stage of 24 h; the solidus -0.1, -1 and -4 C.
* **086** (VER-THM-11): two columns of eleven layers, S_r = 0 to 1, steady at
  20 C and at -5 C; Côté and Konrad's law (the whole of their 2005 form since
  the ampliación of spec 033, D25).
* **087** (VER-THM-12, Johansen's part; spec 033, ampliación, D28): four columns
  of eleven layers, steady at 20 C; Johansen's law with k_s from the quartz.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

import numpy as np

import _freezing_033 as ref
from ogr_fem2d.engine.compiled import RUST
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import edit, ogr_file, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.results import calculate as calc

CASES = Path(__file__).resolve().parents[1] / "validacion" / "casos"
IDS = {"084": "084-deshielo-neumann", "085": "085-tres-zonas-lunardini",
       "086": "086-conductividad-cote-konrad", "087": "087-conductividad-johansen"}
DAY = 86400.0


def case(k: str) -> dict:
    return json.loads((CASES / IDS[k] / "esperado.json").read_text(encoding="utf-8"))


def _column(w: float, levels, materials, assignments, stages, name: str,
            **settings) -> md.Model:
    """A column of width w cut at ``levels`` (from the base up, the first 0 and
    the last its top), one division between two levels; a MATERIAL boundary at
    every inner level; the mapped mesh of Q4."""
    right = [(w, y) for y in levels]
    left = [(0.0, y) for y in reversed(levels)]
    vertices = [(0.0, 0.0)] + right + left[:-1]
    n = len(levels) - 1
    segments = tuple(md.SegmentAttr(k, None, 1) for k in range(2 * n + 2))
    ext = md.Boundary("e", md.EXTERNAL, tuple(vertices), True, segments, name="Columna")
    cuts = [md.Boundary(f"c{i}", md.MATERIAL, ((0.0, y), (w, y)), False,
                        (md.SegmentAttr(0, None, 1),)) for i, y in enumerate(levels[1:-1])]
    return md.Model(
        summary=md.Summary(name, "", "2026-12-16", "validacion/casos"),
        boundaries=(ext, *cuts), materials=tuple(materials),
        stages=tuple(stages),
        assignments=tuple(md.Assignment(p, mid, (False,) * len(stages))
                          for p, mid in assignments),
        mesh_settings=g.MeshSettings(kind=g.MAPPED, nodes_per_element=4),
        thermal=md.ThermalSettings(enabled=True, **settings))


def _bar(w: float, h: float, ny: int, prop: md.ThermalProperty, stages, name: str,
         **settings) -> md.Model:
    ext = md.Boundary("e", md.EXTERNAL, ((0.0, 0.0), (w, 0.0), (w, h), (0.0, h)), True,
                      tuple(md.SegmentAttr(k, None, d) for k, d in
                            ((0, 1), (1, ny), (2, 1), (3, ny))), name="Columna")
    return md.Model(
        summary=md.Summary(name, "", "2026-12-16", "validacion/casos"),
        boundaries=(ext,), materials=(md.Material("m", "Agua o terreno", 1.0e4, 0.3,
                                                  thermal=prop),),
        stages=tuple(stages),
        assignments=(md.Assignment((0.5 * w, 0.5 * h), "m", (False,) * len(stages)),),
        mesh_settings=g.MeshSettings(kind=g.MAPPED, nodes_per_element=4),
        thermal=md.ThermalSettings(enabled=True, **settings))


def _temperature(m: md.Model, span: md.Span, values, name: str) -> md.Model:
    m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, values[0], span=span, name=name)
    return edit.set_thermal_condition(m, len(m.thermal_conditions) - 1, values=tuple(values))


# ------------------------------------------------------------------------ the models
def model_084() -> md.Model:
    c = case("084")["modelo"]
    w, h = c["ancho"], c["alto"]
    water = md.FreezingWater(porosity=c["porosidad"], content=c["contenido"],
                             dry_density=c["densidad_seca"], solidus=c["solidus"],
                             liquidus=c["liquidus"], capacity="components",
                             solid_heat=c["calor_solidos"])
    stages = [md.Stage(str(k + 1), f"{d} días", time=d * DAY) for k, d in enumerate(c["dias"])]
    m = _bar(w, h, c["malla"]["ny"], md.ThermalProperty(conductivity=c["k"], freezing=water),
             stages, "Caso 084", transient=True, initial_temperature=c["inicial"], lumped=True,
             steps=c["pasos"], tolerance=c["tolerancia_calor"])
    n = len(stages)
    m = _temperature(m, md.Span("e", (w, h), (0.0, h)), [c["cabeza"]] * n, "cabeza")
    return _temperature(m, md.Span("e", (0.0, 0.0), (w, 0.0)), [c["base"]] * n, "base")


def model_085(solidus: float) -> md.Model:
    c = case("085")["modelo"]
    w, h = c["ancho"], c["largo"]
    k1, k2, k3 = c["k"]
    d = 1e-9
    table = ((solidus, k1), (solidus + d, k2), (-d, k2), (0.0, k3))
    water = md.FreezingWater(porosity=c["porosidad"],
                             content=c["densidad_seca"] * c["xi0"] / 1000.0,
                             dry_density=c["densidad_seca"], solidus=solidus,
                             residual=c["xif"] / c["xi0"])
    prop = md.ThermalProperty(table=table, capacity=c["capacidad"], freezing=water)
    m = _bar(w, h, c["malla"]["ny"], prop, [md.Stage("1", "24 h", time=c["horas"] * 3600.0)],
             f"Caso 085, sólidus {solidus:g} °C", transient=True, initial_temperature=c["inicial"],
             lumped=True, steps=c["pasos"], tolerance=c["tolerancia_calor"],
             latent_heat=c["calor_latente"])
    m = _temperature(m, md.Span("e", (w, h), (0.0, h)), [c["frio"]], "frío")
    return _temperature(m, md.Span("e", (0.0, 0.0), (w, 0.0)), [c["inicial"]], "lejos")


def model_086(soil: str) -> md.Model:
    c = case("086")
    mo, s = c["modelo"], c["modelo"]["suelos"][soil]
    sats = c["esperado"]["saturaciones"]
    w, layer = mo["ancho"], mo["capa"]
    levels = [round(layer * i, 12) for i in range(len(sats) + 1)]
    curve = s["curva"]
    if curve["tipo"] == "linear":
        shape = dict(curve="linear", solidus=curve["solidus"], residual=curve["residual"])
    else:
        shape = dict(curve="table", table=tuple(tuple(r) for r in curve["tabla"]))
    materials, assignments = [], []
    for i, sr in enumerate(sats):
        water = md.FreezingWater(porosity=s["n"], content=round(s["n"] * sr, 12), law="cote_konrad",
                                 solid_conductivity=s["ks"], kappa_unfrozen=s["kappa"][0],
                                 kappa_frozen=s["kappa"][1], chi=mo["chi"], eta=mo["eta"],
                                 **shape)
        mid = f"s{i:02d}"
        materials.append(md.Material(mid, f"S_r = {sr:g}", 1.0e4, 0.3,
                                     thermal=md.ThermalProperty(freezing=water)))
        assignments.append(((0.5 * w, layer * (i + 0.5)), mid))
    temps = mo["temperaturas"]
    m = _column(w, levels, materials, assignments,
                [md.Stage("1", "Sin helar"), md.Stage("2", "Helado")], f"Caso 086, {soil}")
    top = levels[-1]
    m = _temperature(m, md.Span("e", (w, top), (0.0, top)), temps, "cabeza")
    return _temperature(m, md.Span("e", (0.0, 0.0), (w, 0.0)), temps, "base")


def model_087(soil: str) -> md.Model:
    c = case("087")
    mo, s = c["modelo"], c["modelo"]["suelos"][soil]
    sats = c["esperado"]["saturaciones"]
    w, layer = mo["ancho"], mo["capa"]
    levels = [round(layer * i, 12) for i in range(len(sats) + 1)]
    materials, assignments = [], []
    for i, sr in enumerate(sats):
        water = md.FreezingWater(porosity=s["n"], content=round(s["n"] * sr, 12),
                                 dry_density=s["rho_d"], law="johansen", quartz=s["q"],
                                 texture=s["texture"], dry="natural", solidus=-1.0)
        mid = f"s{i:02d}"
        materials.append(md.Material(mid, f"S_r = {sr:g}", 1.0e4, 0.3,
                                     thermal=md.ThermalProperty(freezing=water)))
        assignments.append(((0.5 * w, layer * (i + 0.5)), mid))
    m = _column(w, levels, materials, assignments, [md.Stage("1", "Sin helar")],
                f"Caso 087, {soil}")
    top = levels[-1]
    t = [mo["temperatura"]]
    m = _temperature(m, md.Span("e", (w, top), (0.0, top)), t, "cabeza")
    return _temperature(m, md.Span("e", (0.0, 0.0), (w, 0.0)), t, "base")


FILES = {("084", "modelo.ogrfem2d"): model_084,
         ("085", "modelo_01.ogrfem2d"): lambda: model_085(-0.1),
         ("085", "modelo_1.ogrfem2d"): lambda: model_085(-1.0),
         ("085", "modelo_4.ogrfem2d"): lambda: model_085(-4.0),
         ("086", "modelo_arena.ogrfem2d"): lambda: model_086("arena_fairbanks"),
         ("086", "modelo_arcilla.ogrfem2d"): lambda: model_086("arcilla_healy"),
         **{("087", f"modelo_{soil}.ogrfem2d"): (lambda soil=soil: model_087(soil))
            for soil in ("arena_1", "arena_2", "franco_limoso", "franco_arcillo_limoso")}}


def file_path(k: str, name: str) -> Path:
    return CASES / IDS[k] / name


def write_files() -> None:
    """Each model meshed into its case's folder (run by hand: ``python
    tests/_case_084_086.py``)."""
    for (k, name), build in FILES.items():
        ogr_file.write(translate.mesh(build()), file_path(k, name))


# --------------------------------------------------------------------- calculating
def results(m: md.Model):
    m = translate.mesh(m)
    path = Path(tempfile.mkdtemp()) / "modelo.ogrfem2d"
    ogr_file.write(m, path)
    done = calc.calculate(m, path, RUST)
    if done.status != "complete":
        raise RuntimeError(f"{m.summary.title}: {done.status} {done.reason}")
    return calc.open_results(path, m).results, m


def _front(depth, temperature, at: float = 0.0) -> float:
    """The first crossing of ``at`` going down from the top (the nodes of one
    side of the column)."""
    order = np.argsort(depth)
    z, t = depth[order], temperature[order]
    side = (t - at) * np.sign(t[0] - at)
    j = int(np.argmax(side < 0.0))
    return float(z[j - 1] + (z[j] - z[j - 1]) * (t[j - 1] - at) / (t[j - 1] - t[j]))


def measure_084() -> dict:
    r, m = results(model_084())
    c = case("084")
    mo = c["modelo"]
    rho_w, lf, cw, ci = 1000.0, 333700.0, 4187.0, 2108.0
    th = mo["contenido"]
    lam, temp, front = ref.neumann(mo["k"], rho_w * th * cw, mo["k"], rho_w * th * ci,
                                   rho_w * lf * th, mo["cabeza"], 0.0, mo["base"])
    nodes = np.asarray(r.mesh().nodes)
    depth = mo["alto"] - nodes[:, 1]
    left = nodes[:, 0] == 0.0
    out = {"lambda": lam, "elementos": len(m.mesh.elements), "fases": {}}
    worst = 0.0
    for k, d in enumerate(mo["dias"]):
        data = r.thermal(k)
        t = np.asarray(data["temperature"])
        top = depth <= 3.0
        err = float(np.max(np.abs(t[top] - temp(depth[top], d * DAY))))
        x = _front(depth[left], t[left])
        i3 = int(np.argmin(np.abs(depth - 3.0) + 1e9 * ~left))
        worst = max(worst, err)
        out["fases"][str(d)] = {"error_t": err, "frente": x, "error_frente": abs(x - front(d * DAY)),
                                "t_3m": float(t[i3]), "convergio": bool(data["notes"]["converged"]),
                                "latente": float(data["notes"]["balance"]["latent"])}
    out["error_t"] = worst
    return out


def measure_085(solidus: float) -> dict:
    r, m = results(model_085(solidus))
    c = case("085")["modelo"]
    k1, k2, k3 = c["k"]
    cap, gd = c["capacidad"], c["densidad_seca"]
    psi, gam, temp, x1, xx = ref.lunardini(k1, cap, k2, cap, k3, cap, gd, c["calor_latente"],
                                           c["xi0"] - c["xif"], c["frio"], solidus, 0.0,
                                           c["inicial"])
    t_end = c["horas"] * 3600.0
    nodes = np.asarray(r.mesh().nodes)
    depth = c["largo"] - nodes[:, 1]
    left = nodes[:, 0] == 0.0
    data = r.thermal(0)
    t = np.asarray(data["temperature"])
    near = depth <= 0.5
    x = _front(depth[left], t[left])
    return {"psi": psi, "gamma": gam, "x1": x1(t_end), "x": xx(t_end),
            "error_t": float(np.max(np.abs(t[near] - temp(depth[near], t_end)))),
            "frente": x, "error_frente": abs(x - xx(t_end)),
            "convergio": bool(data["notes"]["converged"]), "elementos": len(m.mesh.elements)}


def measure_086(soil: str) -> dict:
    r, m = results(model_086(soil))
    c = case("086")
    sats = c["esperado"]["saturaciones"]
    nodes = np.asarray(r.mesh().nodes)
    elements = np.asarray(r.mesh().elements)
    centre = nodes[elements].mean(axis=1)[:, 1]
    layer = c["modelo"]["capa"]
    out = {}
    for k, state in enumerate(("sin_helar", "helado")):
        kxx = np.asarray(r.thermal(k)["conductivity"])[:, 0]
        got = [float(kxx[int(np.argmin(np.abs(centre - layer * (i + 0.5))))])
               for i in range(len(sats))]
        out[state] = got
    return out


def measure_087(soil: str) -> list[float]:
    r, m = results(model_087(soil))
    c = case("087")
    sats = c["esperado"]["saturaciones"]
    nodes = np.asarray(r.mesh().nodes)
    elements = np.asarray(r.mesh().elements)
    centre = nodes[elements].mean(axis=1)[:, 1]
    layer = c["modelo"]["capa"]
    kxx = np.asarray(r.thermal(0)["conductivity"])[:, 0]
    return [float(kxx[int(np.argmin(np.abs(centre - layer * (i + 0.5))))])
            for i in range(len(sats))]


if __name__ == "__main__":
    write_files()
