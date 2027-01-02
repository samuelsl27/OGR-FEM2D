# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The fingerprints of a model (spec 004, RF-16, D12; ADR-0003).

A fingerprint is the SHA-256 (FIPS 180-4, ``hashlib``) of a canonical JSON:
keys sorted, fixed separators, ASCII, no NaN or infinity, floats as Python
writes them (the shortest text that reads back to the same number).

* ``model_fingerprint``: what changes the result and nothing else. The
  file's content (``ogr_file.to_dict``) without the summary, the unit system
  shown (D5: the values do not depend on it), the names and colours, the
  notes and warnings of the mesh (they say how the mesh was made; the mesh
  itself, its nodes, elements and regions, is in; the fingerprint of the
  mesher input it was made from is not, as that input is the model's own
  and the mesh is in), and the ids: a boundary,
  a material and a stage are named by their place (their order is part of
  the model), so renaming an id everywhere does not move it. A refinement
  window is taken in one form (``mesh.geometry.canonical_polygon``): the
  same rectangle written from another corner, or the other way round, is
  the same model (spec 006, T29); so is an area of the strength reduction
  (spec 009, D15), named by its place. The share of processors of the
  trials (``solver.cpu_percent``, spec 009, D18) is out: it changes how
  many trials run at once, never a number. The water (spec 010, D3) is
  in, its surfaces named by their place and without their names, the
  surface of each material in each stage by the place of the surface. The
  construction of spec 012 (D10), the material and the fraction released of
  each region in each stage, is in when the model has it, and out when not
  (a model without it keeps its fingerprint). The liners of spec 013
  (D14) are in when the model has any, their properties without their names
  and colours, named by their place, and the liners without their names;
  out when it has none (a model without them keeps its fingerprint). The
  bolts of spec 014 (D14) the same way: their properties without names and
  colours, named by their place, the bolts without their names and their
  patterns (a row ungrouped is the same model). The flow of spec 017
  (D11) is in when a material takes its pore pressure from it (the
  hydraulic properties, the conditions without their names, by the place of
  their spans and stages, and the settings); out when none does, as it
  changes no number then (a model without it keeps its fingerprint). The
  discharge sections are always out: they are read from the results, they
  change none; so is the post-process of ubiquitous joints (spec 025, D21).
  The families of a jointed rock (spec 025) are in when a material has
  some, their joint property named by its place. The probabilistic analysis
  of spec 027 (D17) is in when it is active (its variables naming their
  material or joint property by its place), out when not. The thermal
  analysis of spec 029 (D24) is in when it is enabled: its settings, the
  thermal property of the materials, its conditions (without their names,
  by the place of their spans and stages, each with the content of its
  function of time) and, in a transient, the times of the stages; the heat
  sections are always out (read from the results). The annotations of spec
  037 (D17) are always out: they take no part in the analysis. The thermal expansion of
  spec 030 (D15), of a material or a liner property, is in when the thermal
  analysis is enabled and it is not nought. The water that freezes of spec 033
  (D17) is in when a material has it, and with it the constants of the water
  and of the ice; out otherwise. The advection of spec 034 (D12) is in when it
  is on, and with it rho_w and c_w; out otherwise. Of spec 018 (D15): the times of the stages and the settings
  of the transient are in with a transient flow, mv with it, the retention
  with it or with a chi, and chi and se when given; out otherwise (a model
  without them keeps its fingerprint). Of spec 019 (D15): the consolidation of
  the stages, theta, the drainage, n and Kw of the materials are in when the
  model couples its pore water (a consolidation or an undrained material),
  with the times of the stages, the conditions of the flow (they drain) and
  the hydraulic properties (their permeability); out otherwise. Of spec 041
  (D13), each in only where it is used (a model without them keeps its
  fingerprint): the surface of a crack and the one a transient starts from, by
  their place; the source of mv with a transient, and with it the porosity and
  Kw of the material; the initial excess of the stages, with the coupling; the
  values of a temperature at the end of its span; the source of the water
  content that freezes, and with it or with the curve of the retention, the
  retention of the material and gamma_w. The results of spec 005 will carry
  it (ADR-0003).
* ``document_fingerprint``: everything in the file but ``written_by``, which
  is who wrote it, not what it holds.
* ``digest``: the fingerprint of any value made of dataclasses, tuples,
  lists, dictionaries and numbers (the mesher input of a stored mesh, D3).

Author: Samuel Sáez López
"""
from __future__ import annotations

import dataclasses
import hashlib
import json

from . import model as md

_ATOMS = (int, float, str, bool, type(None))


def _plain(value):
    # the numbers and the plain lists first: a mesh is hundreds of thousands
    # of them, and asking each whether it is a dataclass took half of the
    # 0.5 s of the fingerprint of case 005 (v0.0.15, T36); the same result
    t = type(value)
    if t in _ATOMS:
        return value
    if t is list or t is tuple:
        return [v if type(v) in _ATOMS else _plain(v) for v in value]
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {f.name: _plain(getattr(value, f.name)) for f in dataclasses.fields(value)}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _plain(v) for k, v in value.items()}
    return value


def canonical(value) -> str:
    return json.dumps(_plain(value), sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False)


def digest(value) -> str:
    return hashlib.sha256(canonical(value).encode("ascii")).hexdigest()


def mesh_source(mesh_input) -> str:
    """The fingerprint of a mesher input (spec 004, D3). Without joints it
    is the one of before the joints (spec 015): the mesher input has no
    ``joints`` then, so a mesh stored before them is not taken for another
    model's; a joint without ``sides`` (spec 016) is the one of before the
    interfaces."""
    plain = _plain(mesh_input)
    if plain["settings"].get("integration") == "reduced":
        plain["settings"].pop("integration")         # as before spec 038 (D15)
    for s in plain["segments"]:
        if s.get("growth") == 1.0:
            s.pop("growth")                          # as before spec 042 (D11)
    if not plain.get("joints"):
        plain.pop("joints", None)
    else:
        # the line of a joint, as before the interfaces (spec 016): no sides
        for j in plain["joints"]:
            if isinstance(j, dict) and not j.get("sides"):
                j.pop("sides", None)
    text = json.dumps(plain, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False)
    return hashlib.sha256(text.encode("ascii")).hexdigest()


#: what the model's fingerprint leaves out, by section
_NAMES = {"boundaries": ("name",), "materials": ("name", "color"), "stages": (),
          "conditions": ("name",), "loads": ("name",), "water_surfaces": ("name",)}


def _by_place(d: dict) -> dict:
    """The content of a file with its ids replaced by places."""
    stages = [s["id"] for s in d["stages"]]
    boundary = {b["id"]: k for k, b in enumerate(d["boundaries"])}
    material = {x["id"]: k for k, x in enumerate(d["materials"])}
    surface = {s["id"]: k for k, s in enumerate(d["water_surfaces"])}
    # the properties by place, before their ids go (spec 016: the interfaces
    # and the piles name them)
    liner_prop = {x["id"]: k for k, x in enumerate(d.get("liner_properties", ()))}
    joint_prop = {x["id"]: k for k, x in enumerate(d.get("joint_properties", ()))}

    def per_stage(value):
        return None if value is None else [value[s] for s in stages]

    def span(s):
        return None if s is None else {**s, "boundary": boundary.get(s["boundary"], s["boundary"])}

    d["stages"] = len(stages)
    for b in d["boundaries"]:
        b.pop("id")
    for x in d["materials"]:
        x.pop("id")
        surfaces = per_stage(x["water"]["water_surfaces"])
        x["water"]["water_surfaces"] = (None if surfaces is None
                                        else [surface.get(s, s) for s in surfaces])
    for s in d["water_surfaces"]:
        s.pop("id")
    for a in d["assignments"]:
        a["material"] = material.get(a["material"], a["material"])
        a["excavated"] = per_stage(a["excavated"])
        # the tables of spec 012 (D10): out when they say nothing, so a model
        # without them keeps the fingerprint it had
        for key in ("materials", "released"):
            if a.get(key) is None:
                a.pop(key, None)
        # what a stage added later will take: nothing of this calculation
        # (spec 038, D29)
        a.pop("materials_under", None)
        a.pop("excavated_under", None)
        if "materials" in a:
            a["materials"] = [material.get(x, x) for x in per_stage(a["materials"])]
        if "released" in a:
            a["released"] = per_stage(a["released"])
    for c in d["conditions"]:
        if c["kind"] != "spring":                              # spec 042, D14
            c.pop("kx", None)
            c.pop("ky", None)
        c["span"] = span(c["span"])
        c["active"], c["factors"] = per_stage(c["active"]), per_stage(c["factors"])
    for ld in d["loads"]:
        if "span" in ld:
            ld["span"] = span(ld["span"])
        ld["factors"] = per_stage(ld["factors"])
    place = {s: k for k, s in enumerate(stages)}
    d["ssr"]["stage"] = place.get(d["ssr"]["stage"], d["ssr"]["stage"])
    for a in d["ssr_areas"]:
        a.pop("id")
    if "liners" in d:
        prop = {x["id"]: k for k, x in enumerate(d["liner_properties"])}
        for x in d["liner_properties"]:
            for key in ("id", "name", "color"):
                x.pop(key)
        for ln in d["liners"]:
            ln.pop("name")
            ln["property"] = prop.get(ln["property"], ln["property"])
            ln["span"] = span(ln["span"])
            ln["installed"] = per_stage(ln["installed"])
    if "bolts" in d:
        prop = {x["id"]: k for k, x in enumerate(d["bolt_properties"])}
        for x in d["bolt_properties"]:
            for key in ("id", "name", "color"):
                x.pop(key)
        for b in d["bolts"]:
            b.pop("name")
            b.pop("pattern")
            b["property"] = prop.get(b["property"], b["property"])
            b["installed"] = per_stage(b["installed"])
            b["pull_factors"] = per_stage(b["pull_factors"])
    if "joints" in d:
        prop = {x["id"]: k for k, x in enumerate(d["joint_properties"])}
        network = {x["id"]: k for k, x in enumerate(d["joint_networks"])}
        for x in d["joint_properties"]:
            for key in ("id", "name", "color"):
                x.pop(key)
        for j in d["joints"]:
            j["boundary"] = boundary.get(j["boundary"], j["boundary"])
            j["property"] = prop.get(j["property"], j["property"])
            j["network"] = network.get(j["network"], j["network"])
            j["installed"], j["slips"] = per_stage(j["installed"]), per_stage(j["slips"])
        for x in d["joint_networks"]:
            x.pop("id")
            x["region"] = boundary.get(x["region"], x["region"])
            x["property"] = prop.get(x["property"], x["property"])
            x["installed"], x["slips"] = per_stage(x["installed"]), per_stage(x["slips"])
    for x in d.get("interfaces", ()):
        x.pop("name")
        x["boundary"] = boundary.get(x["boundary"], x["boundary"])
        x["liner"] = liner_prop.get(x["liner"], x["liner"])
        for key in ("joint_plus", "joint_minus"):
            x[key] = joint_prop.get(x[key], x[key]) if x[key] else x[key]
        x["installed"] = per_stage(x["installed"])
    if "dynamics" in d:
        # spec 028: its spans and stages by place, its functions too
        x = d["dynamics"]
        function = {f.pop("id"): k for k, f in enumerate(x["functions"])}
        for f in x["functions"]:
            f.pop("name")
        for c in x["loads"] + x["boundaries"]:
            c.pop("name")
            c["span"], c["active"] = span(c["span"]), per_stage(c["active"])
        for c in x["loads"]:
            c["function"] = function.get(c["function"], c["function"])
        for p in x["points"]:
            p.pop("name")
    for c in d.get("thermal", {}).get("conditions", ()):          # spec 029
        c.pop("name")
        c["span"] = span(c["span"])
        c["active"], c["values"] = per_stage(c["active"]), per_stage(c["values"])
        if "end_values" in c:
            c["end_values"] = per_stage(c["end_values"])
    for c in d.get("flow_conditions", ()):
        c.pop("name")
        c["span"] = span(c["span"])
        c["active"], c["values"] = per_stage(c["active"]), per_stage(c["values"])
    for x in d.get("piles", ()):
        x.pop("name")
        x["boundary"] = boundary.get(x["boundary"], x["boundary"])
        x["section"] = liner_prop.get(x["section"], x["section"])
        x["shaft"] = joint_prop.get(x["shaft"], x["shaft"])
        x["installed"], x["head_loads"] = per_stage(x["installed"]), per_stage(x["head_loads"])
    for c in d.get("tension_cracks", ()):
        c["boundary"] = boundary.get(c["boundary"], c["boundary"])        # spec 020
        if "surface" in c:
            c["surface"] = surface.get(c["surface"], c["surface"])        # spec 041, D3
    if "initial_surface" in d.get("flow", {}):                            # spec 041, D18
        s = d["flow"]["initial_surface"]
        d["flow"]["initial_surface"] = surface.get(s, s)
    for x in d["materials"]:                                            # spec 025
        for f in x.get("families", ()):
            f["property"] = joint_prop.get(f["property"], f["property"])
    return d


def model_fingerprint(m) -> str:
    from . import ogr_file
    d = ogr_file.to_dict(m)
    for key in ("format", "format_version", "written_by", "summary", "units"):
        d.pop(key)
    d.pop("time_unit", None), d.pop("permeability_unit", None)        # spec 037, D19: shown
    for section, keys in _NAMES.items():
        for item in d[section]:
            for key in keys:
                item.pop(key)
    if d["mesh"] is not None:
        d["mesh"].pop("notes")
        d["mesh"].pop("warnings")
        d["mesh"].pop("source")
    if d["mesh_settings"].get("integration") == "reduced":
        d["mesh_settings"].pop("integration")        # as before spec 038 (D15)
    for b in d["boundaries"]:
        for s in b["segments"]:
            if s.get("growth") == 1.0:
                s.pop("growth")                      # as before spec 042 (D11)
    from ..mesh.geometry import canonical_polygon
    for w in d["mesh_settings"]["windows"]:
        w["polygon"] = [list(p) for p in canonical_polygon(w["polygon"])]
    for a in d["ssr_areas"]:
        a["vertices"] = [list(p) for p in canonical_polygon(a["vertices"])]
    d["solver"].pop("cpu_percent")
    if not d.get("liner_properties") and not d.get("liners"):
        d.pop("liner_properties", None)
        d.pop("liners", None)
    if not d.get("bolt_properties") and not d.get("bolts"):
        d.pop("bolt_properties", None)
        d.pop("bolts", None)
    # the joints (spec 015): out when there are none, so a model without them
    # keeps the fingerprint it had; the mesh's too
    if not d.get("joint_properties") and not d.get("joints") and not d.get("joint_networks"):
        for key in ("joint_properties", "joints", "joint_networks"):
            d.pop(key, None)
    if d["mesh"] is not None and not d["mesh"].get("joints"):
        d["mesh"].pop("joints", None)
        d["mesh"].pop("copies", None)
    # spec 016: out when there are none (interfaces, piles, the pole, the
    # geosynthetic numbers, the liners of the mesh and the faces of a joint
    # element), so a model without them keeps the fingerprint it had
    for key in ("interfaces", "piles"):
        if not d.get(key):
            d.pop(key, None)
    if d.get("infinite_pole") is None:
        d.pop("infinite_pole", None)
    for x in d.get("liner_properties", ()):
        for key in ("tensile_stiffness", "tensile_strength", "tensile_residual"):
            if x.get(key) is None:
                x.pop(key, None)
    if d["mesh"] is not None:
        if not d["mesh"].get("liners"):
            d["mesh"].pop("liners", None)
        for j in d["mesh"].get("joints", ()):
            for key in ("liner", "side"):
                if not j.get(key):
                    j.pop(key, None)
    # spec 019 (D15): the coupling to the pore water, in only when the model
    # has it, so a model without it keeps its fingerprint
    coupling = (any(s.get("consolidation") for s in d["stages"])
                or any(x["water"].get("drainage") == "undrained" for x in d["materials"]))
    consolidation = [s.pop("consolidation", False) for s in d["stages"]]
    theta = d["solver"].pop("theta", None)
    for x in d["materials"]:
        water = x["water"]
        kept = {key: water.pop(key, None) for key in ogr_file.UNDRAINED_KEYS}
        if coupling:
            water.update({k: v for k, v in kept.items() if v is not None})
    excess = [s.pop("initial_excess", 0.0) for s in d["stages"]]       # spec 041, D6
    if coupling and any(excess):
        d["stage_excess"] = excess
    if coupling:
        d["stage_consolidation"] = consolidation
        d["solver"]["theta"] = theta
        d["stage_times"] = [s.get("time") for s in d["stages"]]
    # spec 017: the flow, in only when a material takes its pressure from it
    # (or, spec 019, when the model couples its pore water: its conditions
    # drain and its hydraulic properties give the permeability)
    d.pop("discharge_sections", None)
    # spec 037 (D17): the annotations take no part in the analysis
    d.pop("annotations", None)
    # spec 025 (D21): the post-process of ubiquitous joints is always out (it
    # is read from the results); the families of a material, in only when it
    # has some, by the place of their joint property
    d.pop("ubiquitous", None)
    for x in d["materials"]:
        if not x.get("families"):
            x.pop("families", None)
    if not coupling and not any(x["water"]["pore_pressure"] == "fem" for x in d["materials"]):
        for key in ("flow_conditions", "flow"):
            d.pop(key, None)
        for x in d["materials"]:
            x.pop("hydraulic", None)
    else:
        for x in d["materials"]:
            if x.get("hydraulic") is None:
                x.pop("hydraulic", None)
    # spec 018 (D15): the transient, the retention, mv and chi, in only where
    # they change a number, so a model without them keeps its fingerprint:
    # the times of the stages and the settings of the transient with a
    # transient flow; mv with it; the retention with it or with a chi
    # spec 029 (D24): the thermal analysis, in only when it is enabled (its settings, the
    # thermal property of the materials, the conditions with the content of their function
    # of time, and the times of the stages in a transient), so a model without it keeps its
    # fingerprint; the heat sections are read from the results and change no number
    heat = d.pop("thermal", None)
    if heat is not None and heat["enabled"]:
        heat.pop("sections", None)
        functions = {f.id: f for f in m.dynamics.functions}
        for c in heat["conditions"]:
            f = functions.get(c["function"])
            c["function"] = None if f is None else {
                "kind": f.kind, "points": [list(q) for q in f.points],
                **{k: getattr(f, k) for k in ogr_file.FUNCTION_NUMBERS}}
        if heat["transient"]:
            heat["stage_times"] = [s.get("time") for s in d["stages"]]
        for c in heat["conditions"]:
            if c.get("end_values") is None:
                c.pop("end_values", None)                            # spec 041, D9
        d["thermal"] = heat
    else:
        for x in d["materials"]:
            x.pop("thermal", None)
    for x in d["materials"]:
        if "thermal" in x and x["thermal"] is None:
            x.pop("thermal")
    # spec 030 (D15): the thermal expansion, in only when the thermal analysis is
    # enabled and it is not nought, so a model without it keeps its fingerprint
    enabled = heat is not None and heat["enabled"]
    for x in d["materials"]:
        if x.get("thermal") is not None and not x["thermal"].get("expansion"):
            x["thermal"].pop("expansion", None)
    for x in d.get("liner_properties", ()):
        if not (enabled and x.get("expansion")):
            x.pop("expansion", None)
    # spec 033 (D17): the water that freezes, in only when a material has it, and the
    # constants of the water and of the ice with it, so a model without it keeps its
    # fingerprint
    freezes = False
    for x in d["materials"]:
        if x.get("thermal") is not None:
            if x["thermal"].get("freezing") is None:
                x["thermal"].pop("freezing", None)
            else:
                freezes = True
    # spec 041 (D10): what the water that freezes reads of the hydraulic property
    for x, mat in zip(d["materials"], m.materials):
        w = (x.get("thermal") or {}).get("freezing")
        if w is None:
            continue
        flowing = w["content_source"] != md.CONTENT_GIVEN
        if not flowing:
            w.pop("content_source")
        if flowing or w["curve"] == "retention":
            h = mat.hydraulic
            w["retention"] = None if h is None else [
                h.model, h.wc_sat, h.wc_res, h.wc_alpha, h.wc_n, h.vg_alpha, h.vg_n, h.vg_m]
            w["gamma_w"] = m.water.gamma_w
    # spec 034 (D12): the advection, in only when it is on, and with it rho_w and c_w
    carries = "thermal" in d and bool(d["thermal"].pop("advection", False))
    if carries:
        d["thermal"]["advection"] = True
    if "thermal" in d and not freezes:
        for k in ogr_file.THERMAL_CONSTANTS:
            if not (carries and k in ("water_density", "water_heat")):
                d["thermal"].pop(k, None)
    # spec 035 (D24): the special boundaries, in only where they are used, so a model
    # without them keeps its fingerprint: the static temperature when on; the new
    # keys of a condition when not their defaults (a function of h by its content);
    # the grids and the climates when there are some (by their content, their
    # functions too); the grid of a material when it has one; the insulation of a
    # joint property when the heat is on and it insulates
    _special_fingerprint(m, d, enabled)
    # spec 028 (D25): the dynamic analysis, in only when some stage is dynamic, with the
    # times of the stages, so a model without it keeps its fingerprint
    moving = [s.pop("dynamic", False) for s in d["stages"]]
    if any(moving):
        d["stage_dynamic"] = [s.get("time") if on else None
                              for s, on in zip(d["stages"], moving)]
    else:
        d.pop("dynamics", None)
    transient = "flow" in d and d["flow"].get("transient") is True
    times = [s.pop("time", None) for s in d["stages"]]
    if transient:
        d["stage_times"] = times
    elif "flow" in d:
        for key in ogr_file.TRANSIENT_KEYS:
            d["flow"].pop(key, None)
    if "flow" in d and d["flow"].get("initial_surface") is None:
        d["flow"].pop("initial_surface", None)                       # spec 041, D18
    for k, x in enumerate(d["materials"]):
        water = x["water"]
        chi = water.pop("chi", "none")
        if chi != "none":
            water["chi"] = chi
        se = water.pop("chi_se", None)
        if se is not None:
            water["chi_se"] = se
        h = x.get("hydraulic")
        if h is not None:
            # spec 041 (D5): mv from the elasticity, and what it reads
            if h.pop("mv_source", md.MV_GIVEN) != md.MV_GIVEN and transient:
                h["mv_source"] = md.MV_ELASTICITY
                mat = m.materials[k]
                water["mv_water"] = [mat.porosity, mat.fluid_bulk]
            for key in ogr_file.RETENTION_KEYS:
                value = h.pop(key, None)
                wanted = transient if key == "mv" else (transient or chi != "none")
                if wanted and value is not None:
                    h[key] = value
    # spec 020 (D16): the seismic of the stages, the variations of the
    # materials and the water of the cracks, in only where the model has them,
    # so a model without them keeps its fingerprint
    kh_kv = [(s.pop("kh", 0.0), s.pop("kv", 0.0)) for s in d["stages"]]
    if any(k != (0.0, 0.0) for k in kh_kv):
        d["stage_seismic"] = [list(k) for k in kh_kv]
    for x in d["materials"]:
        for v in x.get("variations") or ():
            if v.get("table") is None:
                v.pop("table", None)                                 # spec 042, D32
        if not x.get("variations"):
            x.pop("variations", None)
        # spec 042 (D29-D31): what its laws gained, in only when it acts
        for key in ogr_file.LAW_KEYS_37.get(x["law"], ()):
            value = x["parameters"].get(key)
            if value is None or (key == "dc_dphi" and value == 0.0):
                x["parameters"].pop(key, None)
    for c in d.get("tension_cracks", ()):
        if c.get("surface") is None:
            c.pop("surface", None)                                   # spec 041, D3
    if not d.get("tension_cracks"):
        d.pop("tension_cracks", None)
    # spec 027 (D17): the probabilistic analysis, in only when it is active,
    # so a model without it keeps its fingerprint; its variables name their
    # material or joint property by its place
    stats = d.pop("statistics", None)
    if stats is not None and stats["active"]:
        stats.pop("keep_samples", None)            # changes no number (D33)
        places = {"material": [x.id for x in m.materials],
                  "joint": [x.id for x in m.joint_properties]}
        for v in stats["variables"]:
            ids = places.get(v["target"])
            if ids is not None and v["target_id"] in ids:
                v["target_id"] = ids.index(v["target_id"])
        d["statistics"] = stats
    return digest(_by_place(d))


def document_fingerprint(m) -> str:
    from . import ogr_file
    d = ogr_file.to_dict(m)
    d.pop("written_by")
    return digest(d)


def _special_fingerprint(m: md.Model, d: dict, enabled: bool) -> None:
    """Spec 035 (D24) in the fingerprint: only what is used."""
    from . import ogr_file
    functions = {f.id: f for f in m.dynamics.functions}

    def content(fid):
        f = functions.get(fid)
        return None if f is None else {"kind": f.kind, "points": [list(q) for q in f.points],
                                       **{k: getattr(f, k) for k in ogr_file.FUNCTION_NUMBERS}}

    for x in d.get("joint_properties", ()):
        if x.get("max_closure") is None:
            x.pop("max_closure", None)                     # spec 042, D16
        if not enabled or x.get("insulation", "none") == "none":
            x.pop("insulation", None)
            x.pop("conductance", None)
    for x in d["materials"]:
        if x.get("thermal") is not None and x["thermal"].get("grid") is None:
            x["thermal"].pop("grid", None)
    heat = d.get("thermal")
    if heat is None:
        return
    if not heat.get("static"):
        heat.pop("static", None)
    defaults = {"n_freezing": 1.0, "n_thawing": 1.0, "h_function": None, "maximum": None,
                "difference": None, "climate": None}
    climates = {c["id"]: c for c in heat.get("climates", ())}
    for c in heat["conditions"]:
        for key, value in defaults.items():
            if c.get(key, value) == value:
                c.pop(key, None)
        if "h_function" in c:
            c["h_function"] = content(c["h_function"])
        if "climate" in c:
            x = dict(climates.get(c["climate"], {}))
            x.pop("id", None)
            x.pop("name", None)
            for key in list(x):
                if key.endswith("_function"):
                    x[key] = content(x[key])
            c["climate"] = x
    heat.pop("climates", None)
    grids = heat.pop("grids", [])
    used = {x["thermal"].get("grid") for x in d["materials"] if x.get("thermal") is not None}
    grids = [g for g in grids if g["id"] in used]
    if grids:
        index = {g["id"]: k for k, g in enumerate(grids)}
        for x in d["materials"]:
            if x.get("thermal") is not None and "grid" in x["thermal"]:
                x["thermal"]["grid"] = index.get(x["thermal"]["grid"], x["thermal"]["grid"])
        heat["grids"] = [{"method": g["method"], "points": g["points"]} for g in grids]

