# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The tutorials (spec 032, D10; RF-8): three models of our own, each built
step by step **by the operations of the menus it names**, so that its page
and its model cannot drift apart.

A tutorial is a list of ``Step``: the menu and the entry a person uses (the
help writes them through ``tr()``), one sentence of what to do (English,
with its Spanish in ``gui/i18n/es_help_tutorials.py``) and the operations
that entry calls, with their arguments. ``build`` runs the steps up to
File > Save; ``measure`` calculates and compares with the closed form that
``tutoriales/NN-…/tutorial.json`` gives, with its tolerance (written in the
spec's plan before the program was measured: a tutorial's mesh is coarse,
so its tolerance is its own, not a case's; rule 9).

    python tutoriales/construir.py          # writes the three models

No Qt here: the command line, the tests and the frozen program's
self-test use it as the help does.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class Step:
    window: str          # "main" or "interpret"
    menu: str            # the menu's English title
    entry: str           # the action key in that menu
    note: str            # what to do, in English (through tr() in the help)
    ops: tuple = ()      # ((operation, {arguments}), ...): what the entry does


@dataclass(frozen=True)
class Tutorial:
    key: str             # the folder: "01-tunel-circular"
    title: str
    intro: str
    steps: tuple
    after: tuple = field(default_factory=tuple)    # steps after File > Save
    closing: str = ""


_Q_WELL = -0.125 / (2.0 * math.pi * 0.15 * 5.0)     # m/s: Q / (2 pi rw b), leaving

TUTORIALS = (
    Tutorial(
        "01-tunel-circular", "A circular tunnel in elastic rock",
        "A circular tunnel of 2 m radius excavated in an elastic rock under a field stress of 10 MPa "
        "vertical and 5 MPa horizontal. Kirsch's solution gives the hoop stress on its wall.",
        (Step("main", "File", "new", "A new model: plane strain, stresses in kPa.",
              (("project_new", {"name": "Tutorial 1"}),)),
         Step("main", "Boundaries", "add_external",
              "The square from (-40, -40) to (40, 40) m: twenty diameters, so that the boundary "
              "hardly touches the stresses near the tunnel.",
              (("boundary_add", {"type": "external", "closed": True,
                                 "points_xy": [[-40, -40], [40, -40], [40, 40], [-40, 40]]}),)),
         Step("main", "Boundaries", "add_circle", "The tunnel: centre (0, 0), radius 2 m.",
              (("boundary_circle", {"type": "excavation", "centre": [0, 0], "radius": 2.0}),)),
         Step("main", "Properties", "define_materials",
              "The rock: elastic, E = 5 GPa (5 000 000 kPa), ν = 0.25, no weight, starting from "
              "the field stress.",
              (("material_set", {"name": "Rock", "E": 5.0e6, "nu": 0.25, "unit_weight": 0.0,
                                 "initial_loading": "field_stress"}),)),
         Step("main", "Properties", "assign",
              "The rock in the two regions, outside the tunnel and inside it: a region has its "
              "material before it is excavated.",
              (("material_assign", {"material": "m1", "x": 20.0, "y": 20.0}),
               ("material_assign", {"material": "m1", "x": 0.0, "y": 0.0}))),
         Step("main", "Properties", "assign", "The inside of the tunnel, excavated in stage 1.",
              (("region_excavate", {"x": 0.0, "y": 0.0, "stage": "1"}),)),
         Step("main", "Loading", "field_stress",
              "Constant: σ1 = 10 MPa at 90° (vertical), σ3 = 5 MPa, σz = 3.75 MPa.",
              (("field_set", {"kind": "constant", "sigma_1": 10000.0, "sigma_3": 5000.0,
                              "sigma_z": 3750.0, "angle": 90.0}),)),
         Step("main", "Mesh", "mesh_setup",
              "A graded mesh of triangles of six nodes, with 64 nodes on the tunnel.",
              (("mesh_settings", {"kind": "graded", "nodes_per_element": 6,
                                  "boundary_nodes": 64}),)),
         Step("main", "Mesh", "mesh_generate", "Mesh it.",
              (("mesh_generate", {"wait": 300}),)),
         Step("main", "File", "save", "Save it (the calculation needs the model saved).",
              (("project_save", {"path": "tutorial.ogrfem2d"}),))),
        (Step("main", "Analysis", "compute", "Calculate it.", (("analysis_run", {"wait": 900}),)),
         Step("interpret", "Query", "query_boundary",
              "In the interpretation, a query on the tunnel's boundary: σyy at (2, 0) (the "
              "sidewall) and σxx at (0, 2) (the crown) are the hoop stress σθ there.")),
        "Kirsch: σθ = 3σv − σh = 25 MPa in the sidewalls and 3σh − σv = 5 MPa in the crown. The "
        "program comes within a few per cent: the mesh is coarse and the box is finite."),
    Tutorial(
        "02-talud-ssr", "The factor of safety of a slope",
        "A slope of 10 m at 2:1 in a soil with c′ = 10 kPa and φ′ = 20°, the first example of "
        "Griffiths and Lane (1999). The strength reduction finds its factor of safety, which the "
        "charts of Bishop and Morgenstern (1960) give as 1.380.",
        (Step("main", "File", "new", "A new model: plane strain, kPa.",
              (("project_new", {"name": "Tutorial 2"}),)),
         Step("main", "Boundaries", "add_external",
              "The slope: (0, 0), (32, 0), (12, 10), (0, 10) m: the toe at x = 32, the crest at "
              "x = 12, 12 m of crown.",
              (("boundary_add", {"type": "external", "closed": True,
                                 "points_xy": [[0, 0], [32, 0], [12, 10], [0, 10]]}),)),
         Step("main", "Properties", "define_materials",
              "The soil: Mohr-Coulomb, c = 10 kPa, φ = 20°, ψ = 20° (associated), γ = 20 kN/m³, "
              "E = 100 MPa, ν = 0.3, loaded by its own weight from nothing.",
              (("material_set", {"name": "Soil", "E": 1.0e5, "nu": 0.3, "unit_weight": 20.0,
                                 "initial_loading": "body_force", "law": "mohr_coulomb",
                                 "cohesion": 10.0, "phi": 20.0, "psi": 20.0}),)),
         Step("main", "Properties", "assign", "The soil in the region.",
              (("material_assign", {"material": "m1", "x": 5.0, "y": 5.0}),)),
         Step("main", "Displacements", "restrain_x",
              "The left side, restrained in x only (rollers); the base stays fixed.",
              (("condition_set", {"kind": "x", "boundary": "ext1", "start": [0, 10],
                                  "end": [0, 0]}),)),
         Step("main", "Displacements", "release", "The slope and the crown, free.",
              (("condition_set", {"kind": "free", "boundary": "ext1", "start": [32, 0],
                                  "end": [12, 10]}),
               ("condition_set", {"kind": "free", "boundary": "ext1", "start": [12, 10],
                                  "end": [0, 10]}))),
         Step("main", "Analysis", "ssr_settings",
              "The strength reduction on, in the last stage, with its search by default.",
              (("ssr_configure", {"active": True, "last_stage": True}),)),
         Step("main", "Mesh", "mesh_setup",
              "A uniform mesh of triangles of six nodes, 1 m in size.",
              (("mesh_settings", {"kind": "uniform", "nodes_per_element": 6, "size": 1.0}),)),
         Step("main", "Mesh", "mesh_generate", "Mesh it.",
              (("mesh_generate", {"wait": 300}),)),
         Step("main", "File", "save", "Save it.",
              (("project_save", {"path": "tutorial.ogrfem2d"}),))),
        (Step("main", "Analysis", "compute",
              "Calculate it: the stage first, then the trials of the strength reduction.",
              (("analysis_run", {"wait": 1800}),)),
         Step("interpret", "Results", "ssr_curve",
              "The factor against the largest displacement of each trial; the critical trial "
              "shows its mechanism with View > Displacement Vectors.")),
        "The program gives a factor a little above 1.380: a coarse mesh of displacements is "
        "stiffer than the slope (the validation case 019, with 0.5 m, comes within 1 %)."),
    Tutorial(
        "03-pozo-confinado", "Seepage to a well in a confined aquifer",
        "A well of 0.15 m radius pumps 0.125 m³/s from a confined aquifer 5 m thick, with "
        "k = 0.002 m/s and a head of 16 m at 40 m. Thiem's solution (1906) gives the head around it.",
        (Step("main", "File", "new", "A new model.",
              (("project_new", {"name": "Tutorial 3"}),)),
         Step("main", "Analysis", "project_settings",
              "Axisymmetry: x is the radius and the axis of the well is x = 0.",
              (("project_settings", {"analysis": "axisymmetric"}),)),
         Step("main", "Boundaries", "add_external",
              "The aquifer: from the wall of the well, r = 0.15 m, to r = 40 m, 5 m thick.",
              (("boundary_add", {"type": "external", "closed": True,
                                 "points_xy": [[0.15, 0], [40, 0], [40, 5], [0.15, 5]]}),)),
         Step("main", "Properties", "define_materials",
              "The aquifer: elastic, E = 10 MPa, ν = 0.3, γ = 20 kN/m³ (the flow does not use "
              "them, the stresses do).",
              (("material_set", {"name": "Aquifer", "E": 1.0e4, "nu": 0.3, "unit_weight": 20.0,
                                 "initial_loading": "body_force"}),)),
         Step("main", "Properties", "assign", "The aquifer in the region.",
              (("material_assign", {"material": "m1", "x": 20.0, "y": 2.5}),)),
         Step("main", "Groundwater", "hydraulic_property",
              "Its permeability, k = 0.002 m/s, isotropic.",
              (("hydraulic_property_set", {"material": "m1", "ks": 0.002}),)),
         Step("main", "Groundwater", "hydraulic",
              "Its pore pressure comes from the finite-element flow.",
              (("hydraulic_set", {"material": "m1", "method": "fem"}),)),
         Step("main", "Groundwater", "flow_condition",
              "On the wall of the well, an infiltration of −Q / (2π rw b) = −0.026526 m/s (the "
              "water leaves; no seepage face); on r = 40 m, a total head of 16 m. The roof and "
              "the floor, without condition, are impermeable.",
              (("flow_condition_set", {"kind": "infiltration", "boundary": "ext1",
                                       "start": [0.15, 5], "end": [0.15, 0],
                                       "value": _Q_WELL}),
               ("flow_condition_set", {"kind": "total_head", "boundary": "ext1",
                                       "start": [40, 0], "end": [40, 5], "value": 16.0}))),
         Step("main", "Mesh", "mesh_setup",
              "A graded mesh of triangles of six nodes, at most 2 m, with a window of 0.1 m from "
              "the well to r = 2 m, where the head bends most.",
              (("mesh_settings", {"kind": "graded", "nodes_per_element": 6, "max_size": 2.0,
                                  "boundary_nodes": 50,
                                  "windows": [{"polygon": [[0.15, 0], [2, 0], [2, 5],
                                                           [0.15, 5]], "size": 0.1}]}),)),
         Step("main", "Mesh", "mesh_generate", "Mesh it.",
              (("mesh_generate", {"wait": 300}),)),
         Step("main", "File", "save", "Save it.",
              (("project_save", {"path": "tutorial.ogrfem2d"}),))),
        (Step("main", "Analysis", "compute", "Calculate it: the flow, then the stresses.",
              (("analysis_run", {"wait": 900}),)),
         Step("interpret", "Query", "query_line",
              "In the interpretation, a line at mid-height: the head is the pore pressure over γw "
              "plus the height, h = u / γw + y.")),
        "Thiem: h(r) = H − Q / (2π k b) ln(re / r): 4.887 m on the wall, 8.661 m at 1 m and "
        "13.242 m at 10 m."),
)

BY_KEY = {t.key: t for t in TUTORIALS}


def folder() -> Optional[Path]:
    """The folder of the tutorials: inside the frozen program, or in the
    source tree; None when neither has it."""
    places = [Path(getattr(sys, "_MEIPASS", "")) / "tutoriales"] \
        if getattr(sys, "frozen", False) else []
    places.append(Path(__file__).resolve().parents[1] / "tutoriales")
    return next((p for p in places if p.is_dir()), None)


def expected(key: str, where: Optional[Path] = None) -> dict:
    """The tutorial's ``tutorial.json``: its closed form and its tolerance."""
    where = folder() if where is None else where
    return json.loads((where / key / "tutorial.json").read_text(encoding="utf-8"))


def model_path(key: str, where: Optional[Path] = None) -> Path:
    where = folder() if where is None else where
    return where / key / "modelo.ogrfem2d"


def run_steps(call, steps) -> None:
    for step in steps:
        for name, args in step.ops:
            call(name, **args)


#: the relative tolerance of the numbers of the notes of a mesh (``differences``)
NOTES_TOLERANCE = 1e-12


def differences(a: Path, b: Path) -> list[str]:
    """Where two model files say different models: the paths of their JSON
    that differ. Everything is compared exactly (the nodes and the elements
    of the mesh bit for bit, spec 003, D11) but two things: the version of
    the program that wrote each (``written_by``), which every version changes
    without changing the model (found freezing v0.0.148); and **the numbers of
    the notes of the mesh**, to 1e-12 relative: the record of how it was made,
    out of the model's fingerprint, whose quality angles come from math.acos,
    and the library of another system may round their last digit another way
    (found in the CI of v0.0.9 for the cases, and in that of v0.0.155 for the
    tutorial of the tunnel on Linux and macOS: test_validation_cases_v009
    compares them so since then)."""
    def content(path):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        data.pop("written_by", None)
        return data

    out: list[str] = []

    def walk(x, y, where: str, loose: bool) -> None:
        if isinstance(x, dict) and isinstance(y, dict):
            if x.keys() != y.keys():
                out.append(f"{where}: keys {sorted(set(x) ^ set(y))}")
                return
            for k in x:
                walk(x[k], y[k], f"{where}/{k}", loose or where + "/" + k == "/mesh/notes")
        elif isinstance(x, list) and isinstance(y, list):
            if len(x) != len(y):
                out.append(f"{where}: {len(x)} items against {len(y)}")
                return
            for i, (u, v) in enumerate(zip(x, y)):
                walk(u, v, f"{where}[{i}]", loose)
        elif (loose and isinstance(x, float) and isinstance(y, float)
              and abs(x - y) <= NOTES_TOLERANCE * max(1.0, abs(x))):
            return
        elif x != y or type(x) is not type(y):
            out.append(f"{where}: {x!r} against {y!r}")

    walk(content(a), content(b), "", False)
    return out


def same_model(a: Path, b: Path) -> bool:
    """Two model files say the same model (``differences``: none)."""
    return not differences(a, b)


def build(key: str, workdir: Path) -> Path:
    """Build a tutorial's model by its steps in ``workdir``: the saved file."""
    from . import api
    ws = api.workspace(workdir=str(workdir))
    try:
        run_steps(lambda n, **k: api.call(ws, n, **k), BY_KEY[key].steps)
    finally:
        ws.shutdown()
    return Path(workdir) / "tutorial.ogrfem2d"


def _read(call, quantity, x, y) -> float:
    return call("results_query", quantity=quantity, kind="at", x=x, y=y)["rows"][0]["value"]


def measure(key: str, path: Path, where: Optional[Path] = None) -> dict:
    """Open the model at ``path``, calculate it by the steps after Save, and
    compare with the closed form of its ``tutorial.json``: per value, what
    the program gives, what the closed form gives, the error and whether it
    is within the tolerance."""
    from . import api
    want = expected(key, where)
    ws = api.workspace(workdir=str(Path(path).parent))
    try:
        call = (lambda n, **k: api.call(ws, n, **k))
        call("project_open", path=Path(path).name)
        run_steps(call, BY_KEY[key].after)
        got = {}
        for name, spec in want["comparaciones"].items():
            how = spec.get("como", "magnitud")
            if how == "ssr":
                value = call("results_open")["ssr"]["factor"]
            elif how == "altura":
                gamma_w = 9.81
                value = _read(call, "pore_pressure", *spec["punto"]) / gamma_w + spec["punto"][1]
            else:
                value = _read(call, spec["magnitud"], *spec["punto"])
            ref = spec["valor"]
            scale = spec.get("escala", ref)
            error = (value - ref) / scale
            got[name] = {"valor": value, "esperado": ref, "error": error,
                         "cumple": abs(error) <= want["tolerancia_relativa"]}
        return got
    finally:
        ws.shutdown()
