# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The ``.ogrfem2d`` file (spec 004, RF-13; ADR-0004; section by section in
docs/modelo/formato.md).

JSON in UTF-8 with these sections, in this order: ``format`` ("ogr-fem2d"),
``format_version``, ``written_by``, ``summary``, ``units``, ``analysis``,
``boundaries``, ``materials``, ``stages``, ``assignments``,
``field_stress``, ``default_restraint``, ``conditions``, ``loads``,
``solver``, ``ssr``, ``ssr_areas``, ``water_surfaces``, ``water``, ``mesh_settings``,
``mesh``. Everything that depends on the stage is written
as an object keyed by the stage ids, so a file says which stage each value
belongs to. Every key is always written (null when it has nothing).

Reading is strict: a key the file should have and does not, a key it should
not have (a later version, or a mistake), a value of another type, or a
later ``format_version`` is an error that names it (FileFormatError, every
problem at once). Nothing is ever dropped in silence; then the model is
validated by its own rules AS A DOCUMENT (``model.validate_document``,
ModelError): a model being drawn (no external yet, boundaries that still
cross, a region without its material) is written and read back, and
``model.problems`` says what is unfinished; calculating it is refused
(spec 004, modified by spec 006, T11: until then a file had to hold a
model ready to calculate, and the engineer could not save the work of an
afternoon until the model was finished).

Versions: 2 (spec 007, D9) adds ``solver``, the settings of the solution,
always written with their values; a file of version 1 has no such key and is
read with the defaults (those of the program that reads it, which the
results then carry), and written back as version 2. 3 (spec 008, D15) adds
to every material its ``law`` and its ``parameters`` (those of the law,
model.LAW_PARAMETERS, null where not given, all written); a material of a
file of version 1 or 2 is elastic, and is written back as version 3. 4
(spec 009, D15) adds the strength reduction: ``ssr`` (its settings, always
written with their values), ``ssr_areas`` (the areas of search or
exclusion), to every material whether it is reduced (``ssr``) and to the
solver the share of processors its trials may use (``cpu_percent``, D18); a
file of an earlier version is read with the SSR inactive, every material
marked and 50 %, and is written back as version 4. 5 (spec 010, D3) adds
the water: ``water_surfaces`` (the water tables and piezometric lines),
``water`` (gamma_w, the default Hu, the automatic Hu and the grid, always
written with their values) and to every material its ``water`` (the method,
the surface of each stage keyed by the stage ids, Hu, ru, the constant u,
the grid switch, the saturated unit weight, K and Kz); a file of an earlier
version is read without water, and is written back as version 5. 6 (spec
011, H1) adds to the solver the regularized path of a stage that does not
converge with psi < phi (``regularized``, ``regularized_kappa``,
``regularized_relaxations``); a file of an earlier version is read with the
program's defaults (the path on, those of its study), which the results
then carry, as version 2 did with the solver, and is written back as
version 6. 7 (spec 012, D10) adds to every assignment ``materials`` (the
material of each stage, keyed by the stage ids, or null when it is the same
in all) and ``released`` (the fraction of its excavation force released by
the end of each stage, or null when it is all released); a file of an
earlier version is read with null in both, and is written back as version 7.
8 (spec 013, D14) adds ``liner_properties`` (the table of the liners'
properties: id, name, colour, formulation, layers and the components of the
section, each with E, nu, thickness or area and inertia, the strengths and
the unit weight) and ``liners`` (property, span, the stages it is installed
in keyed by the stage ids, hinges and whether each end has its rotation
held); a file of an earlier version is read without liners, and is written
back as version 8. 9 (spec 014, D14) adds ``bolt_properties`` (the table of
the bolts' properties: id, name, colour, kind, E, diameter or area, capacity
and residual, spacing, the interface's stiffness and strength, plate,
bonded length or percent, pretension and its mode) and ``bolts`` (property,
name, head, tail, the stages it is installed in keyed by the stage ids, the
pull-out force and its factors, keyed too, or null when it has none, and
its pattern); a file of an earlier version is read without bolts, and is
written back as version 9. 12 (spec 017, D11) adds the flow: to every
material its ``hydraulic`` property (null, or Ks, K2/K1, the angle of K1,
the function k(psi) with its parameters, null where not given, kr_min and
the table of the user), ``flow_conditions`` (kind, name, span or vertex, the
stages it acts in and its value in each, keyed by the stage ids, null for a
kind without a value, and the box of the seepage face), ``flow`` (the
settings of the flow, always written with their values) and
``discharge_sections`` (name and vertices); a file of an earlier version is
read without flow, and is written back as version 12. 13 (spec 018, D15)
adds the transient flow: to every stage its ``time`` (s, null when not
given), to every hydraulic property its retention and storage (``wc_sat``,
``wc_res``, ``wc_alpha``, ``wc_n`` and ``mv``, null where not given), to the
water of every material its ``chi`` and ``chi_se``, and to ``flow``
``transient``, ``initial``, ``initial_pressure_head``, ``time_steps`` and
``step_iterations``; a file of an earlier version is read with none of them
(steady, no times, no retention, no chi), and is written back as version 13.
14 (spec 019, D15) adds the coupling to the pore water: to the water of
every material its ``drainage``, ``porosity`` and ``fluid_bulk``, to every
stage ``consolidation``, and to ``solver`` ``theta``; a file of an earlier
version is read with none of them (drained, no consolidation, theta 1), and
is written back as version 14. 15 (spec 020, D16) adds to every stage its
pseudo-static ``kh`` and ``kv``, to every material its ``variations`` (each
with ``parameter``, ``reference``, ``datum``, ``rate`` and ``cutoff``), the
law ``power_curve`` with its parameters ``pc_a``, ``pc_b``, ``pc_d`` and
``pc_dilation``, the boundary kind ``tension_crack`` and ``tension_cracks``
(the water of each: ``boundary``, ``water``, ``percent``, ``elevation`` and
``depth``); a file of an earlier version is read with none of them (no
seismic, nothing varying, no cracks), and is written back as version 15.
16 (spec 021, D14) adds no key: ``mesh_settings`` takes 4 and 8 nodes per
element and the kind ``mapped``, and a mesh may have elements of 4 or 8
nodes; a file of version 15 is read the same and written back as 16 (the
version says to a program before it to ask for a later one). 17 (spec 022)
adds no key either: the law ``anisotropic`` with its parameters
``aniso_kind``, ``e1``, ``e2``, ``e3``, ``nu12``, ``nu13``, ``nu23``, ``g12``
and ``aniso_angle``, only in a file of version 17; a file of version 16 is
read the same and written back as 17. 18 (spec 022, part F) adds no key: the
law ``duncan_chang`` with its parameters ``cohesion``, ``phi``, ``dc_k``,
``dc_kur``, ``dc_n``, ``dc_rf``, ``dc_ef``, ``dc_pa``, ``dc_poisson``,
``dc_kb`` and ``dc_m``, only in a file of version 18; a file of version 17
is read the same and written back as 18. 19 (spec 023) adds no key: the law
``cam_clay`` with its parameters ``cc_m``, ``cc_lambda``, ``cc_kappa``,
``cc_n``, ``cc_pref``, ``cc_shear``, ``cc_g``, ``cc_initial``, ``cc_ocr`` and
``cc_pc``, only in a file of version 19; a file of version 18 is read the
same and written back as 19. 20 (spec 024) adds no key: the law
``strain_hardening`` with its parameters ``sh_hardening``, ``sh_phi``,
``sh_psi``, ``sh_c``, ``sh_ef``, ``sh_ec``, ``sh_table`` (a list of rows
[kappa, phi, c], or null) and ``sh_dilatancy``, only in a file of version
20; a file of version 19 is read the same and written back as 20. 21 (spec
025, D24) adds to every material its ``families`` (a list of
{``inclination``, ``property``}: the planes of weakness of a jointed rock,
empty for any other) and to the file ``ubiquitous``, the post-process of
ubiquitous joints ({``families``, ``rock``}); a file of an earlier version
is read with none, and is written back as 21. 22 (spec 026) adds no key: the
law ``hardening_soil`` with its parameters ``cohesion``, ``phi``, ``psi``,
``hs_e50``, ``hs_eoed``, ``hs_eur``, ``hs_m``, ``hs_pref``, ``hs_rf``,
``hs_k0``, ``hs_tension``, ``hs_ocr``, ``hs_smin``, ``hs_internal``
(``calibrated`` or ``given``), ``hs_ei``, ``hs_alpha`` and ``hs_kskc``, only
in a file of version 22; a file of version 21 is read the same and written
back as 22. 23 (spec 027, D17) adds to the file ``statistics``, the
probabilistic analysis ({``active``, ``method``, ``samples``, ``seed``,
``points``, ``variables``}, each variable {``target``, ``target_id``,
``parameter``, ``distribution``, ``std_dev``, ``rel_min``, ``rel_max``,
``correlated_with``, ``correlation``}; its means are the model's values,
not written twice); a file of an earlier version is read with none, and is
written back as 23. 24 (spec 027, D34) adds ``keep_samples`` to
``statistics`` (whether every sample's results are kept); a file of version 23
is read with false, and written back as 24. 25 (spec 028, D25) adds to every
stage ``dynamic`` and to the file ``dynamics``: its settings
(``time_step``, ``beta``, ``gamma``, ``damping``, ``alpha``, ``beta_k``,
``f1``, ``f2``, ``ratio``, ``lumped``, ``gravity``, ``vx0``, ``vy0``), its
``functions``, ``loads``, ``boundaries`` (the last two on a span or at a
vertex, with the stages where they are ``active``) and history ``points``;
a file of an earlier version is read with none, and is written back as 25.
26 (spec 029, D24) adds to every material its ``thermal`` property (null, or
``conductivity``, ``ratio``, ``angle``, ``table`` (a list of rows [T, k1]),
``capacity``, ``source`` and ``initial``) and to the file ``thermal``: its
settings (``enabled``, ``transient``, ``initial``, ``initial_temperature``,
``theta``, ``lumped``, ``steps``, ``growth``, ``tolerance``,
``max_iterations``), its ``conditions`` (on a span or at a vertex, with the
stages where they are ``active``, their ``values`` per stage, ``h`` and the
``function`` of time) and its heat ``sections``; a file of an earlier version
is read with none, and is written back as 26. 27 (spec 030, D15) adds
``expansion`` (the linear thermal expansion, 1/C) to the ``thermal`` property
of a material and to every liner property; a file of an earlier version is
read with 0 (none), and is written back as 27. 28 (spec 031, D18) adds
``xfem`` to every joint and every joint network (whether the mesh does not
follow it); a file of an earlier version is read with false, and is written
back as 28. 29 (spec 037, D17) adds ``annotations`` (each its ``kind``, its
``points``, ``text``, ``colour`` and ``size``), which take no part in the
analysis; a file of an earlier version is read with none, and is written back
as 29. 30 (spec 037, D19) adds ``time_unit`` and ``permeability_unit``, the
units of time and of permeability shown (the values are kept in s and m/s);
a file of an earlier version is read with s and m/s, and is written back as
30. 31 (spec 033, D17) adds ``freezing`` to the ``thermal`` property of a
material (null, or the water that freezes: ``porosity``, ``content``,
``dry_density``, ``curve``, ``liquidus``, ``solidus``, ``width``,
``residual``, ``table``, ``latent``, ``capacity``, ``solid_heat``, ``law``,
``solid_conductivity``, ``texture``, ``dry``, ``kappa_unfrozen``,
``kappa_frozen``, ``chi`` and ``eta``) and to the thermal settings the
constants of the water and of the ice (``water_density``, ``latent_heat``,
``water_heat``, ``ice_heat``, ``water_conductivity``, ``ice_conductivity``);
a file of an earlier version is read with no water and the constants of D13,
and is written back as 31. 32 (spec 033, ampliación, D29) adds ``quartz`` and
``surface`` to ``freezing``; a file of 31 is read without them, and is written
back as 32. 33 (spec 034, D12) adds ``advection`` to the thermal settings (the
heat the water carries); a file of an earlier version is read with false, and
is written back as 33. 34 (spec 035, D24) adds ``static``, ``grids`` and
``climates`` to the thermal settings and what its conditions need. 35 (spec
038, D15) adds ``integration`` to the mesh settings (the rule of the
eight-node quadrilaterals) and to every assignment ``materials_under`` and
``excavated_under`` (D29: what the region would have in a stage without what
was said of that stage alone, keyed by the stage ids, null where nothing was;
or null); a file of an earlier version is read with the reduced rule and with
null, and is written back as 35. 36 (spec 041, D13) adds the ``surface`` of the
water of a tension crack (D3), ``mv_source`` to a hydraulic property (D5),
``initial_excess`` to a stage (D6), ``end_values`` to a thermal condition (D9:
by stage id, or null), ``content_source`` to the water that freezes (D10) and
``initial_surface`` to the flow (D18); a file of an earlier version is read
with none of them (mv and the water content, given), and is written back as 36.

Writing is deterministic and keeps the file readable and comparable with
git: objects one key per line, a list of numbers on one line, and a list of
such lists one per line (the vertices, and the nodes and elements of the
mesh, D3). Floats are written as Python writes them, the shortest text that
reads back to the same number, so writing what was read gives the same
bytes.

Author: Samuel Sáez López
"""
from __future__ import annotations

import json
from pathlib import Path

from .. import __version__
from ..engine.initial_stress import Stratum
from ..engine.model import Problem
from ..mesh import geometry as g
from ..mesh.joints import JointElement
from ..mesh.mesher import Boundary as MeshBoundary
from . import model as md

FORMAT = "ogr-fem2d"
FORMAT_VERSION = 37
SUFFIX = ".ogrfem2d"

RULES = ("format", "format_version", "key", "type")


class FileFormatError(ValueError):
    """The file is not a ``.ogrfem2d`` this version can read: every
    problem found."""

    def __init__(self, problems: list[Problem]):
        self.problems = problems
        super().__init__("the file cannot be read:\n" + "\n".join(f"  {p}" for p in problems))


# ------------------------------------------------------------------ write
def _stage_map(m: md.Model, values) -> dict | None:
    if values is None:
        return None
    return {s.id: v for s, v in zip(m.stages, values)}


def _pt(p):
    return None if p is None else [p[0], p[1]]


def _span(s: md.Span | None):
    if s is None:
        return None
    return {"boundary": s.boundary, "start": _pt(s.start), "end": _pt(s.end)}


def to_dict(m: md.Model) -> dict:
    """The content of the file, as JSON values."""
    f = m.field
    if isinstance(f, md.ConstantField):
        fd = {"kind": "constant", "sigma_1": f.sigma_1, "sigma_3": f.sigma_3,
              "sigma_z": f.sigma_z, "angle": f.angle}
    elif isinstance(f, md.SurfaceGravityField):
        fd = {"kind": "gravitational_surface"}
    else:
        fd = {"kind": "gravitational", "surface": f.surface,
              "strata": [{"bottom": s.bottom, "unit_weight": s.unit_weight, "k": s.k,
                          "kz": s.kz} for s in f.strata]}
    st = m.mesh_settings
    out = {
        "format": FORMAT,
        "format_version": FORMAT_VERSION,
        "written_by": f"OGR FEM2D {__version__}",
        "summary": {"title": m.summary.title, "author": m.summary.author,
                    "date": m.summary.date, "notes": m.summary.notes},
        "units": m.units,
        "time_unit": m.time_unit,
        "permeability_unit": m.permeability_unit,
        "analysis": m.analysis,
        "boundaries": [{"id": b.id, "kind": b.kind, "name": b.name, "closed": b.closed,
                        "vertices": [_pt(v) for v in b.vertices],
                        "segments": [{"index": s.index, "arc": _pt(s.arc),
                                      "divisions": s.divisions,
                                      "growth": s.growth} for s in b.segments]}
                       for b in m.boundaries],
        "materials": [{"id": x.id, "name": x.name, "color": x.color, "E": x.E, "nu": x.nu,
                       "unit_weight": x.unit_weight, "initial_loading": x.initial_loading,
                       "ssr": x.ssr, "law": x.law,
                       "parameters": {k: getattr(x, k) for k in md.LAW_PARAMETERS.get(x.law, ())},
                       "water": material_water_dict(m, x),
                       "hydraulic": hydraulic_dict(x.hydraulic),
                       "thermal": thermal_property_dict(x.thermal),
                       "variations": [variation_dict(v) for v in x.variations],
                       "families": _families_list(x.families)}
                      for x in m.materials],
        "stages": [{"id": s.id, "name": s.name, "time": s.time,
                    "consolidation": s.consolidation, "kh": s.kh, "kv": s.kv,
                    "dynamic": s.dynamic,
                    "initial_excess": s.initial_excess}
                   for s in m.stages],
        "assignments": [{"point": _pt(a.point), "material": a.material,
                         "excavated": _stage_map(m, a.excavated),
                         "materials": _stage_map(m, a.materials) if a.materials else None,
                         "released": _stage_map(m, a.released) if a.released else None,
                         "materials_under": _stage_map(m, a.materials_under or None),
                         "excavated_under": _stage_map(m, a.excavated_under or None)}
                        for a in m.assignments],
        "field_stress": fd,
        "default_restraint": m.default_restraint,
        "conditions": [{"kind": c.kind, "name": c.name, "span": _span(c.span),
                        "vertex": _pt(c.vertex),
                        "active": _stage_map(m, c.active) if c.kind != md.DISPLACEMENT else None,
                        "ux": c.ux, "uy": c.uy, "kx": c.kx, "ky": c.ky,
                        "factors": _stage_map(m, c.factors) if c.kind == md.DISPLACEMENT else None}
                       for c in m.conditions],
        "loads": [_load(m, ld) for ld in m.loads],
        "solver": solver_dict(m.solver),
        "ssr": ssr_dict(m.ssr),
        "ssr_areas": [{"id": a.id, "kind": a.kind, "vertices": [_pt(v) for v in a.vertices]}
                      for a in m.ssr_areas],
        "water_surfaces": [{"id": s.id, "kind": s.kind, "name": s.name,
                            "vertices": [_pt(v) for v in s.vertices]}
                           for s in m.water_surfaces],
        "water": water_dict(m.water),
        "liner_properties": [{"id": x.id, "name": x.name, "color": x.color,
                              "formulation": x.formulation, "layers": x.layers,
                              "components": [{k: getattr(c, k) for k in LINER_COMPONENT_KEYS}
                                             for c in x.components],
                              **{k: getattr(x, k) for k in GEOSYNTHETIC_KEYS},
                              "expansion": x.expansion}
                             for x in m.liner_properties],
        "liners": [{"property": ln.property, "name": ln.name, "span": _span(ln.span),
                    "installed": _stage_map(m, ln.installed),
                    "hinges": [_pt(h) for h in ln.hinges], "fixed_start": ln.fixed_start,
                    "fixed_end": ln.fixed_end} for ln in m.liners],
        "bolt_properties": [{"id": x.id, "name": x.name, "color": x.color, "kind": x.kind,
                             **{k: getattr(x, k) for k in BOLT_PROPERTY_KEYS}}
                            for x in m.bolt_properties],
        "bolts": [{"property": b.property, "name": b.name, "head": _pt(b.head),
                   "tail": _pt(b.tail), "installed": _stage_map(m, b.installed),
                   "pull": b.pull,
                   "pull_factors": _stage_map(m, b.pull_factors) if b.pull_factors else None,
                   "pattern": b.pattern} for b in m.bolts],
        "joint_properties": [{"id": x.id, "name": x.name, "color": x.color,
                              "criterion": x.criterion,
                              **{k: getattr(x, k) for k in JOINT_PROPERTY_KEYS},
                              "insulation": x.insulation, "conductance": x.conductance,
                              "max_closure": x.max_closure}
                             for x in m.joint_properties],
        "joints": [{"boundary": j.boundary, "property": j.property, "open_start": j.open_start,
                    "open_end": j.open_end, "installed": _stage_map(m, j.installed),
                    "slips": _stage_map(m, j.slips), "network": j.network, "xfem": j.xfem}
                   for j in m.joints],
        "joint_networks": [{"id": x.id, "region": x.region, "angle": x.angle,
                            "spacing": x.spacing, "property": x.property,
                            "origin": _pt(x.origin), "length": x.length, "bridge": x.bridge,
                            "shift": x.shift, "open_ends": x.open_ends,
                            "installed": _stage_map(m, x.installed),
                            "slips": _stage_map(m, x.slips), "xfem": x.xfem}
                           for x in m.joint_networks],
        "interfaces": [{"boundary": x.boundary, "liner": x.liner, "joint_plus": x.joint_plus,
                        "joint_minus": x.joint_minus, "open_start": x.open_start,
                        "open_end": x.open_end, "installed": _stage_map(m, x.installed),
                        "name": x.name} for x in m.interfaces],
        "piles": [{"boundary": x.boundary, "section": x.section, "shaft": x.shaft,
                   **{k: getattr(x, k) for k in PILE_KEYS},
                   "head_loads": _stage_map(m, [list(f) for f in x.head_loads]),
                   "installed": _stage_map(m, x.installed), "name": x.name} for x in m.piles],
        "infinite_pole": _pt(m.infinite_pole),
        "flow_conditions": [{"kind": c.kind, "name": c.name, "span": _span(c.span),
                             "vertex": _pt(c.vertex), "active": _stage_map(m, c.active),
                             "values": _stage_map(m, c.values) if c.values else None,
                             "seepage_face": c.seepage_face} for c in m.flow_conditions],
        "flow": {k: getattr(m.flow, k) for k in FLOW_KEYS},
        "discharge_sections": [{"name": d.name, "vertices": [_pt(v) for v in d.vertices]}
                               for d in m.discharge_sections],
        "tension_cracks": [{k: getattr(c, k) for k in CRACK_KEYS} for c in m.tension_cracks],
        "ubiquitous": {"families": _families_list(m.ubiquitous.families),
                       "rock": m.ubiquitous.rock},
        "statistics": statistics_dict(m.statistics),
        "dynamics": dynamics_dict(m),
        "thermal": thermal_dict(m),
        "annotations": [{k: (getattr(a, k) if k != "points" else [_pt(v) for v in a.points])
                         for k in ANNOTATION_KEYS} for a in m.annotations],
        "mesh_settings": {"kind": st.kind, "nodes_per_element": st.nodes_per_element,
                          "quality_bound": st.quality_bound, "boundary_nodes": st.boundary_nodes,
                          "max_size": st.max_size, "size": st.size, "elements": st.elements,
                          "windows": [{"polygon": [_pt(p) for p in w.polygon], "size": w.size}
                                      for w in st.windows],
                          "integration": st.integration},
        "mesh": None if m.mesh is None else {
            "source": m.mesh.source,
            "nodes": [_pt(p) for p in m.mesh.nodes],
            "elements": [list(e) for e in m.mesh.elements],
            "element_region": list(m.mesh.element_region),
            "boundaries": [{"name": b.name, "nodes": list(b.nodes),
                            "sides": [[list(s) for s in piece] for piece in b.sides],
                            "mids": list(b.mids)} for b in m.mesh.boundaries],
            "warnings": list(m.mesh.warnings),
            "notes": m.mesh.notes,
            "joints": [{"joint": j.joint, "piece": j.piece, "elements": list(j.elements),
                        "minus": list(j.minus), "plus": list(j.plus), "liner": j.liner,
                        "side": j.side} for j in m.mesh.joints],
            "copies": [[n, list(c)] for n, c in sorted(m.mesh.copies.items())],
            "liners": [[line, list(c)] for line, c in sorted(m.mesh.liners.items())],
        },
    }
    return out


#: a variation with depth (spec 020, D13) and the water of a tension crack
#: (D3), as the file names them
#: ``table`` since version 37 (spec 042, D32)
VARIATION_KEYS = ("parameter", "reference", "datum", "rate", "cutoff", "table")
#: the parameters of a law that came with version 37 (spec 042, D29-D31)
LAW_KEYS_37 = {md.CAM_CLAY: ("cc_g_ratio",), md.DUNCAN_CHANG: ("dc_dphi",),
               md.HOEK_BROWN: ("tension",)}
#: a family of planes (spec 025, D24)
FAMILY_KEYS = ("inclination", "property")


def _families_list(families) -> list:
    return [{k: getattr(f, k) for k in FAMILY_KEYS} for f in families]
CRACK_KEYS = ("boundary", "water", "percent", "elevation", "depth", "surface")

#: the numbers of a component of a liner's section (spec 013), as the file
#: names them
LINER_COMPONENT_KEYS = ("E", "nu", "thickness", "area", "inertia", "tension", "compression",
                        "unit_weight")

#: the numbers of a geosynthetic (spec 016, D5) of a liner property
GEOSYNTHETIC_KEYS = ("tensile_stiffness", "tensile_strength", "tensile_residual")
#: the numbers and switches of a pile (spec 016, D7), as the file names them
PILE_KEYS = ("spacing", "diameter", "perimeter", "tip_stiffness", "tip_area", "tip_resistance",
             "open_head")
_PILE_NULLABLE = ("perimeter", "tip_area", "tip_resistance")

#: the numbers and switches of a bolt property (spec 014), as the file names them
BOLT_PROPERTY_KEYS = ("E", "diameter", "area", "capacity", "residual", "spacing",
                      "bond_stiffness", "bond_strength", "plate", "bonded_length",
                      "bonded_percent", "pretension", "constant_force")
_BOLT_BOOLS = ("plate", "constant_force")
_BOLT_NOT_NULL = ("spacing", "bonded_percent", "pretension")

#: the numbers and switches of a joint property (spec 015), as the file names them
JOINT_PROPERTY_KEYS = ("kn", "ks", "cohesion", "phi", "psi", "tension", "residual",
                       "residual_cohesion", "residual_phi", "residual_tension", "jrc", "jcs",
                       "phi_r", "max_angle", "ssr")
_JOINT_BOOLS = ("residual", "ssr")

#: the four numbers of the automatic size, as the file names them
AUTOMATIC = ("desired_iterations", "first", "largest", "smallest")


def solver_dict(s: md.SolverSettings) -> dict:
    """The settings of the solution as the file writes them."""
    return {"cpu_percent": s.cpu_percent,
            "tolerance": s.tolerance, "max_iterations": s.max_iterations,
            "max_cuts": s.max_cuts, "steps": s.steps,
            "factors": None if s.factors is None else list(s.factors),
            "automatic": None if s.automatic is None else dict(zip(AUTOMATIC, s.automatic)),
            "line_search": s.line_search, "regularized": s.regularized,
            "regularized_kappa": s.regularized_kappa,
            "regularized_relaxations": s.regularized_relaxations, "theta": s.theta}


#: the settings of the strength reduction, as the file names them
SSR_KEYS = ("active", "stage", "mode", "initial", "step", "tolerance", "final", "f_min",
            "f_max", "max_trials")


def ssr_dict(s: md.SsrSettings) -> dict:
    """The settings of the strength reduction as the file writes them."""
    return {k: getattr(s, k) for k in SSR_KEYS}


#: the water of a material, as the file names it (spec 010, D3)
MATERIAL_WATER_KEYS = ("pore_pressure", "water_surfaces", "hu", "auto_hu", "ru", "constant_u",
                       "use_grid", "sat_unit_weight", "use_sat_unit_weight", "k", "kz")
#: the chi of the water of a material (file version 13; spec 018, D8, D9)
CHI_KEYS = ("chi", "chi_se")
#: the coupling of the water of a material (file version 14; spec 019, D6, D7)
UNDRAINED_KEYS = ("drainage", "porosity", "fluid_bulk")


def material_water_dict(m: md.Model, x: md.Material) -> dict:
    """The water of a material as the file writes it: its surfaces keyed by
    the stage ids (null for a method without a surface)."""
    out = {k: getattr(x, k) for k in MATERIAL_WATER_KEYS + CHI_KEYS + UNDRAINED_KEYS}
    out["water_surfaces"] = _stage_map(m, x.water_surfaces) if x.water_surfaces else None
    return out


#: the numbers of a hydraulic property (spec 017, D4, D8) and of the flow
#: settings (D9), as the file names them
HYDRAULIC_KEYS = ("ks", "k2_k1", "angle", "model", "kr_min", "bc_lambda", "bc_psi_b", "fx_a",
                  "fx_b", "fx_c", "gardner_a", "gardner_n", "vg_alpha", "vg_n", "vg_m",
                  "user_curve", "wc_sat", "wc_res", "wc_alpha", "wc_n", "mv", "mv_source")
_HYDRAULIC_NULLABLE = ("ks", "bc_lambda", "bc_psi_b", "fx_a", "fx_b", "fx_c", "gardner_a",
                       "gardner_n", "vg_alpha", "vg_n", "vg_m", "wc_sat", "wc_res", "wc_alpha",
                       "wc_n", "mv")
#: the retention and the storage (file version 13; spec 018, D3, D4)
RETENTION_KEYS = ("wc_sat", "wc_res", "wc_alpha", "wc_n", "mv")
FLOW_KEYS = ("tolerance", "max_iterations", "relaxation", "max_switches", "transient",
             "initial", "initial_pressure_head", "time_steps", "step_iterations",
             "initial_surface")
#: the transient of the flow settings (file version 13; spec 018, D2, D5)
TRANSIENT_KEYS = ("transient", "initial", "initial_pressure_head", "time_steps",
                  "step_iterations", "initial_surface")


def hydraulic_dict(h: md.Hydraulic | None) -> dict | None:
    """The hydraulic property of a material as the file writes it."""
    if h is None:
        return None
    out = {k: getattr(h, k) for k in HYDRAULIC_KEYS}
    out["user_curve"] = [list(p) for p in h.user_curve]
    return out


def water_dict(w: md.WaterSettings) -> dict:
    """The water settings of the model as the file writes them."""
    g = w.grid
    return {"gamma_w": w.gamma_w, "default_hu": w.default_hu, "auto_hu": w.auto_hu,
            "grid": None if g is None else {"kind": g.kind, "interpolation": g.interpolation,
                                            "points": [list(p) for p in g.points]}}


def _load(m: md.Model, ld) -> dict:
    if isinstance(ld, md.DistributedLoad):
        return {"type": "distributed", "name": ld.name, "span": _span(ld.span),
                "start_value": ld.start_value, "end_value": ld.end_value,
                "orientation": ld.orientation, "angle": ld.angle,
                "factors": _stage_map(m, ld.factors)}
    return {"type": "point", "name": ld.name, "vertex": _pt(ld.vertex),
            "magnitude": ld.magnitude, "orientation": ld.orientation, "angle": ld.angle,
            "factors": _stage_map(m, ld.factors)}


def _scalar(v) -> bool:
    return not isinstance(v, (list, dict))


def _flat(v) -> bool:
    """A list that goes on one line: of numbers, or of lists of numbers."""
    return isinstance(v, list) and all(_scalar(x) or (isinstance(x, list) and all(map(_scalar, x)))
                                       for x in v)


def _dump(value, indent: str) -> str:
    inner = indent + "  "
    if isinstance(value, dict):
        if not value:
            return "{}"
        items = [f"{inner}{json.dumps(k, ensure_ascii=False)}: {_dump(v, inner)}"
                 for k, v in value.items()]
        return "{\n" + ",\n".join(items) + "\n" + indent + "}"
    if isinstance(value, list):
        if not value:
            return "[]"
        if all(map(_scalar, value)):
            return "[" + ", ".join(_dump(v, inner) for v in value) + "]"
        if all(map(_flat, value)):
            return ("[\n" + ",\n".join(inner + _inline(v) for v in value) + "\n" + indent + "]")
        return "[\n" + ",\n".join(inner + _dump(v, inner) for v in value) + "\n" + indent + "]"
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


def _inline(value) -> str:
    if isinstance(value, list):
        return "[" + ", ".join(_inline(v) for v in value) + "]"
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


def dumps(m: md.Model) -> str:
    """The text of the file of a model valid as a document."""
    md.validate_document(m)
    return _dump(to_dict(m), "") + "\n"


def write(m: md.Model, path) -> Path:
    path = Path(path)
    path.write_bytes(dumps(m).encode("utf-8"))
    return path


# ------------------------------------------------------------------- read
class _Reader:
    def __init__(self):
        self.problems: list[Problem] = []

    def add(self, rule, where, message):
        self.problems.append(Problem(rule, where, message))

    def obj(self, data, where, keys) -> dict | None:
        """``data`` as an object with exactly ``keys``."""
        if not isinstance(data, dict):
            self.add("type", where, f"is {type(data).__name__}, not an object")
            return None
        missing = [k for k in keys if k not in data]
        extra = [k for k in data if k not in keys]
        if missing:
            self.add("key", where, f"lacks {missing}")
        if extra:
            self.add("key", where, f"has {extra}, which this version does not know: a later "
                                   "version of the format, or a mistake (nothing is dropped "
                                   "in silence)")
        return None if missing or extra else data

    def typed(self, value, where, kinds, nullable=False):
        if value is None and nullable:
            return True
        allowed = kinds if isinstance(kinds, tuple) else (kinds,)
        ok = (bool in allowed) if isinstance(value, bool) else isinstance(value, allowed)
        if not ok:
            self.add("type", where, f"{value!r} is not of the expected type")
        return ok

    def lst(self, value, where) -> list:
        if not isinstance(value, list):
            self.add("type", where, f"is {type(value).__name__}, not a list")
            return []
        return value

    def point(self, value, where, nullable=False):
        if value is None and nullable:
            return None
        if (isinstance(value, list) and len(value) == 2
                and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in value)):
            return (value[0], value[1])
        self.add("type", where, f"{value!r} is not a point [x, y]")
        return None

    def stage_map(self, value, where, stages, kind, nullable_values=False):
        if not isinstance(value, dict):
            self.add("type", where, "is not an object keyed by stage ids")
            return None
        if set(value) != set(stages):
            self.add("key", where, f"has the stages {sorted(value)}, the model has {stages}")
            return None
        out = []
        for sid in stages:
            v = value[sid]
            if v is None and nullable_values:
                out.append(None)
            elif self.typed(v, f"{where}, stage {sid!r}", kind):
                out.append(v)
            else:
                return None
        return tuple(out)


_TOP = ("format", "format_version", "written_by", "summary", "units", "time_unit",
        "permeability_unit", "analysis", "boundaries",
        "materials", "stages", "assignments", "field_stress", "default_restraint",
        "conditions", "loads", "solver", "ssr", "ssr_areas", "water_surfaces", "water",
        "liner_properties", "liners", "bolt_properties", "bolts", "joint_properties", "joints",
        "joint_networks", "interfaces", "piles", "infinite_pole", "flow_conditions", "flow",
        "discharge_sections", "tension_cracks", "ubiquitous", "statistics", "dynamics",
        "thermal", "annotations", "mesh_settings", "mesh")
#: the keys of version 29, which had no units of time and of permeability
_TOP_29 = tuple(k for k in _TOP if k not in ("time_unit", "permeability_unit"))
#: the keys of versions 26 to 28, which had no annotations
_TOP_28 = tuple(k for k in _TOP_29 if k != "annotations")
#: the keys of version 25, which had no thermal analysis
_TOP_25 = tuple(k for k in _TOP_28 if k != "thermal")
#: the keys of versions 23 and 24, which had no dynamic analysis
_TOP_24 = tuple(k for k in _TOP_25 if k != "dynamics")
#: the keys of versions 21 and 22, which had no probabilistic analysis
_TOP_22 = tuple(k for k in _TOP_24 if k != "statistics")
#: the keys of versions 15 to 20, which had no ubiquitous joints
_TOP_20 = tuple(k for k in _TOP_22 if k != "ubiquitous")
#: the keys of versions 12 to 14, which had no tension cracks
_TOP_14 = tuple(k for k in _TOP_20 if k != "tension_cracks")
#: the keys of version 11, which had no flow
_TOP_11 = tuple(k for k in _TOP_14 if k not in ("flow_conditions", "flow", "discharge_sections"))
#: the keys of version 10, which had no interfaces, piles or infinite boundary
_TOP_10 = tuple(k for k in _TOP_11 if k not in ("interfaces", "piles", "infinite_pole"))
#: the keys of version 9, which had no joints
_TOP_9 = tuple(k for k in _TOP_10 if k not in ("joint_properties", "joints", "joint_networks"))
#: the keys of version 8, which had no bolts
_TOP_8 = tuple(k for k in _TOP_9 if k not in ("bolt_properties", "bolts"))
#: the keys of versions 5 to 7, which had no liners
_TOP_7 = tuple(k for k in _TOP_8 if k not in ("liner_properties", "liners"))
#: the keys of version 4, which had no water
_TOP_4 = tuple(k for k in _TOP_7 if k not in ("water_surfaces", "water"))
#: the keys of versions 2 and 3, which had no strength reduction
_TOP_3 = tuple(k for k in _TOP_4 if k not in ("ssr", "ssr_areas"))
#: the keys of version 1, which had no ``solver`` either
_TOP_1 = tuple(k for k in _TOP_3 if k != "solver")
_NUM = (int, float)


def from_dict(data) -> md.Model:
    """The model of the content of a file (FileFormatError, or ModelError
    after the shape is right)."""
    r = _Reader()
    if not isinstance(data, dict):
        raise FileFormatError([Problem("type", "file", "is not a JSON object")])
    if data.get("format") != FORMAT:
        raise FileFormatError([Problem("format", "file",
                                       f"format {data.get('format')!r} is not {FORMAT!r}")])
    version = data.get("format_version")
    if not (isinstance(version, int) and not isinstance(version, bool)):
        raise FileFormatError([Problem("format_version", "file", f"{version!r} is not a version")])
    if version > FORMAT_VERSION:
        raise FileFormatError([Problem("format_version", "file",
                                       f"version {version} is later than this program's "
                                       f"({FORMAT_VERSION}): open it with a later OGR FEM2D")])
    if version < 1:
        raise FileFormatError([Problem("format_version", "file", f"version {version} does not exist")])
    r.version = version
    top = r.obj(data, "file", _TOP if version >= 30 else _TOP_29 if version >= 29
                else _TOP_28 if version >= 26
                else _TOP_25 if version >= 25
                else _TOP_24 if version >= 23
                else _TOP_22 if version >= 21
                else _TOP_20 if version >= 15
                else _TOP_14 if version >= 12
                else _TOP_11 if version >= 11
                else _TOP_10 if version >= 10
                else _TOP_9 if version >= 9
                else _TOP_8 if version >= 8
                else _TOP_7 if version >= 5
                else _TOP_4 if version >= 4
                else _TOP_3 if version >= 2 else _TOP_1)
    if top is None:
        raise FileFormatError(r.problems)
    model = _model(r, top)
    if r.problems:
        raise FileFormatError(r.problems)
    return md.validate_document(model)


def _model(r: _Reader, d: dict) -> md.Model | None:
    r.typed(d["written_by"], "written_by", str)
    s = r.obj(d["summary"], "summary", ("title", "author", "date", "notes"))
    summary = md.Summary()
    if s is not None and all(r.typed(s[k], f"summary, {k}", str) for k in s):
        summary = md.Summary(s["title"], s["author"], s["date"], s["notes"])
    r.typed(d["units"], "units", str)
    for key in ("time_unit", "permeability_unit"):                    # spec 037, D19
        if key in d:
            r.typed(d[key], key, str)
    r.typed(d["analysis"], "analysis", str)
    stages = []
    timed = getattr(r, "version", FORMAT_VERSION) >= 13          # spec 018
    coupled = getattr(r, "version", FORMAT_VERSION) >= 14        # spec 019
    seismic = getattr(r, "version", FORMAT_VERSION) >= 15        # spec 020
    moving = getattr(r, "version", FORMAT_VERSION) >= 25         # spec 028
    loaded = getattr(r, "version", FORMAT_VERSION) >= 36         # spec 041, D6
    for k, st in enumerate(r.lst(d["stages"], "stages")):
        o = r.obj(st, f"stages, {k}", ("id", "name") + (("time",) if timed else ())
                  + (("consolidation",) if coupled else ()) + (("kh", "kv") if seismic else ())
                  + (("dynamic",) if moving else ()) + (("initial_excess",) if loaded else ()))
        if o is not None and r.typed(o["id"], f"stages, {k}, id", str) \
                and r.typed(o["name"], f"stages, {k}, name", str) \
                and (not timed or r.typed(o["time"], f"stages, {k}, time", _NUM, nullable=True)) \
                and (not coupled or r.typed(o["consolidation"], f"stages, {k}, consolidation",
                                            bool)) \
                and (not seismic or (r.typed(o["kh"], f"stages, {k}, kh", _NUM)
                                     & r.typed(o["kv"], f"stages, {k}, kv", _NUM))) \
                and (not moving or r.typed(o["dynamic"], f"stages, {k}, dynamic", bool)) \
                and (not loaded or r.typed(o["initial_excess"], f"stages, {k}, initial_excess",
                                           _NUM)):
            stages.append(md.Stage(o["id"], o["name"], o.get("time"),
                                   o.get("consolidation", False), o.get("kh", 0.0),
                                   o.get("kv", 0.0), o.get("dynamic", False),
                                   o.get("initial_excess", 0.0)))
    ids = [s.id for s in stages]
    return md.Model(
        analysis=d["analysis"], units=d["units"], summary=summary,
        time_unit=d.get("time_unit", "s"), permeability_unit=d.get("permeability_unit", "m/s"),
        boundaries=tuple(_boundaries(r, d["boundaries"])),
        materials=tuple(_materials(r, d["materials"], ids)),
        stages=tuple(stages),
        assignments=tuple(_assignments(r, d["assignments"], ids)),
        field=_field(r, d["field_stress"]),
        default_restraint=d["default_restraint"] if r.typed(d["default_restraint"],
                                                            "default_restraint", str) else "",
        conditions=tuple(_conditions(r, d["conditions"], ids)),
        loads=tuple(_loads(r, d["loads"], ids)),
        mesh_settings=_mesh_settings(r, d["mesh_settings"]),
        mesh=_mesh(r, d["mesh"]),
        solver=_solver(r, d["solver"]) if "solver" in d else md.SolverSettings(),
        ssr=_ssr(r, d["ssr"]) if "ssr" in d else md.SsrSettings(),
        ssr_areas=tuple(_ssr_areas(r, d["ssr_areas"])) if "ssr_areas" in d else (),
        water_surfaces=(tuple(_water_surfaces(r, d["water_surfaces"]))
                        if "water_surfaces" in d else ()),
        water=_water(r, d["water"]) if "water" in d else md.WaterSettings(),
        liner_properties=(tuple(_liner_properties(r, d["liner_properties"]))
                          if "liner_properties" in d else ()),
        liners=tuple(_liners(r, d["liners"], ids)) if "liners" in d else (),
        bolt_properties=(tuple(_bolt_properties(r, d["bolt_properties"]))
                         if "bolt_properties" in d else ()),
        bolts=tuple(_bolts(r, d["bolts"], ids)) if "bolts" in d else (),
        joint_properties=(tuple(_joint_properties(r, d["joint_properties"]))
                          if "joint_properties" in d else ()),
        joints=tuple(_joints(r, d["joints"], ids)) if "joints" in d else (),
        joint_networks=(tuple(_joint_networks(r, d["joint_networks"], ids))
                        if "joint_networks" in d else ()),
        interfaces=tuple(_interfaces(r, d["interfaces"], ids)) if "interfaces" in d else (),
        piles=tuple(_piles(r, d["piles"], ids)) if "piles" in d else (),
        infinite_pole=(r.point(d["infinite_pole"], "infinite_pole")
                       if d.get("infinite_pole") is not None else None),
        flow_conditions=(tuple(_flow_conditions(r, d["flow_conditions"], ids))
                         if "flow_conditions" in d else ()),
        flow=_flow(r, d["flow"]) if "flow" in d else md.FlowSettings(),
        discharge_sections=(tuple(_discharge_sections(r, d["discharge_sections"]))
                            if "discharge_sections" in d else ()),
        tension_cracks=(tuple(_tension_cracks(r, d["tension_cracks"]))
                        if "tension_cracks" in d else ()),
        ubiquitous=_ubiquitous(r, d["ubiquitous"]) if "ubiquitous" in d else md.Ubiquitous(),
        statistics=(_statistics(r, d["statistics"]) if "statistics" in d
                    else md.Statistics()),
        dynamics=(_dynamics(r, d["dynamics"], ids) if "dynamics" in d else md.Dynamics()),
        annotations=(tuple(_annotations(r, d["annotations"])) if "annotations" in d else ()),
        **(_thermal(r, d["thermal"], ids) if "thermal" in d else {}))


#: the thermal analysis (spec 029, D24): its settings with their types, the keys of a
#: material's property, of a condition and of a section
THERMAL_SETTINGS = {"enabled": (bool, False), "transient": (bool, False),
                    "initial": (str, False), "initial_temperature": (_NUM, True),
                    "theta": (_NUM, False), "lumped": (bool, False), "steps": (int, False),
                    "growth": (_NUM, False), "tolerance": (_NUM, False),
                    "max_iterations": (int, False)}
THERMAL_PROPERTY = {"conductivity": True, "ratio": False, "angle": False, "capacity": True,
                    "source": False, "initial": True}
#: what version 33 adds to the thermal settings (spec 034, D12)
THERMAL_33 = {"advection": (bool, False)}
#: what version 34 adds (spec 035, D24): to the settings, to a condition, and the
#: keys of a temperature grid and of a climate (with their types, nullable)
THERMAL_34 = {"static": (bool, False)}
CONDITION_34 = {"n_freezing": (_NUM, False), "n_thawing": (_NUM, False),
                "h_function": (str, True), "maximum": (_NUM, True), "difference": (_NUM, True),
                "climate": (str, True)}
CLIMATE_KEYS = {"id": (str, False), "name": (str, False), "air": (_NUM, True),
                "air_function": (str, True), "wind": (_NUM, True), "wind_function": (str, True),
                "albedo": (_NUM, True), "albedo_function": (str, True),
                "emissivity_soil": (_NUM, True), "emissivity_air": (_NUM, True),
                "air_capacity": (_NUM, True), "reference_height": (_NUM, True),
                "displacement": (_NUM, False), "roughness_heat": (_NUM, False),
                "roughness_momentum": (_NUM, False), "stability": (str, False),
                "solar_method": (str, False), "solar": (_NUM, True),
                "solar_function": (str, True), "latitude": (_NUM, True), "day": (_NUM, True),
                "sunshine": (_NUM, True), "sunshine_function": (str, True), "a_s": (_NUM, False),
                "b_s": (_NUM, False), "evaporation": (_NUM, False),
                "evaporation_function": (str, True)}
#: the constants of the water and of the ice (spec 033, D13; file version 31)
THERMAL_CONSTANTS = ("water_density", "latent_heat", "water_heat", "ice_heat",
                     "water_conductivity", "ice_conductivity")
#: the water that freezes (spec 033, D17): its keys and types (nullable)
FREEZING = {"porosity": (_NUM, True), "content": (_NUM, True), "dry_density": (_NUM, True),
            "curve": (str, False), "liquidus": (_NUM, False), "solidus": (_NUM, True),
            "width": (_NUM, True), "residual": (_NUM, False), "latent": (bool, False),
            "capacity": (str, False), "solid_heat": (_NUM, True), "law": (str, False),
            "solid_conductivity": (_NUM, True), "texture": (str, False), "dry": (str, False),
            "kappa_unfrozen": (_NUM, True), "kappa_frozen": (_NUM, True), "chi": (_NUM, True),
            "eta": (_NUM, True)}
#: what version 32 adds to ``freezing`` (spec 033, ampliación, D29)
FREEZING_32 = {"quartz": (_NUM, True), "surface": (_NUM, True)}
#: what version 36 adds to it (spec 041, D10)
FREEZING_36 = {"content_source": (str, False)}


def freezing_dict(w) -> dict | None:
    if w is None:
        return None
    return {**{k: getattr(w, k) for k in FREEZING}, "table": [list(r) for r in w.table],
            **{k: getattr(w, k) for k in {**FREEZING_32, **FREEZING_36}}}
THERMAL_CONDITION_KEYS = ("kind", "name", "span", "vertex", "active", "values", "h", "function")


def thermal_property_dict(p) -> dict | None:
    if p is None:
        return None
    return {**{k: getattr(p, k) for k in THERMAL_PROPERTY}, "table": [list(r) for r in p.table],
            "expansion": p.expansion, "freezing": freezing_dict(p.freezing), "grid": p.grid}


def thermal_dict(m: md.Model) -> dict:
    s = m.thermal
    return {**{k: getattr(s, k) for k in THERMAL_SETTINGS},
            **{k: getattr(s, k) for k in THERMAL_CONSTANTS},
            **{k: getattr(s, k) for k in THERMAL_33},
            **{k: getattr(s, k) for k in THERMAL_34},
            "conditions": [{"kind": c.kind, "name": c.name, "span": _span(c.span),
                            "vertex": _pt(c.vertex), "active": _stage_map(m, c.active),
                            "values": _stage_map(m, c.values), "h": c.h,
                            "function": c.function,
                            **{k: getattr(c, k) for k in CONDITION_34},
                            "end_values": (_stage_map(m, c.end_values) if c.end_values
                                           else None)}
                           for c in m.thermal_conditions],
            "sections": [{"name": x.name, "vertices": [_pt(v) for v in x.vertices]}
                         for x in m.heat_sections],
            "grids": [{"id": g.id, "name": g.name, "method": g.method,
                       "points": [list(q) for q in g.points]} for g in m.temperature_grids],
            "climates": [{k: getattr(c, k) for k in CLIMATE_KEYS} for c in m.climates]}


def _thermal_property(r, value, w):
    """The thermal property of a material (file version 26), None, or False
    when it is not as written."""
    if value is None:
        return None
    w = f"{w}, thermal"
    expands = getattr(r, "version", FORMAT_VERSION) >= 27       # spec 030
    freezes = getattr(r, "version", FORMAT_VERSION) >= 31       # spec 033
    gridded = getattr(r, "version", FORMAT_VERSION) >= 34       # spec 035
    o = r.obj(value, w, tuple(THERMAL_PROPERTY) + ("table",) + (("expansion",) if expands else ())
              + (("freezing",) if freezes else ()) + (("grid",) if gridded else ()))
    if o is None or not all([r.typed(o[k], f"{w}, {k}", _NUM, nullable=null)
                             for k, null in THERMAL_PROPERTY.items()]):
        return False
    if expands and not r.typed(o["expansion"], f"{w}, expansion", _NUM):
        return False
    rows = []
    for i, row in enumerate(r.lst(o["table"], f"{w}, table")):
        point = r.point(row, f"{w}, table, {i}")
        if point is None:
            return False
        rows.append(point)
    freezing = None
    if freezes and o["freezing"] is not None:
        freezing = _freezing(r, o["freezing"], f"{w}, freezing")
        if freezing is False:
            return False
    if gridded and not r.typed(o["grid"], f"{w}, grid", str, nullable=True):
        return False
    return md.ThermalProperty(**{k: (None if o[k] is None else float(o[k]))
                                 for k in THERMAL_PROPERTY}, table=tuple(rows),
                              expansion=float(o["expansion"]) if expands else 0.0,
                              freezing=freezing, grid=o["grid"] if gridded else None)


def _freezing(r, value, w):
    """The water that freezes of a material (file version 31), or False."""
    version = getattr(r, "version", FORMAT_VERSION)
    keys = dict(FREEZING, **(FREEZING_32 if version >= 32 else {}),
                **(FREEZING_36 if version >= 36 else {}))
    o = r.obj(value, w, tuple(keys) + ("table",))
    if o is None or not all([r.typed(o[k], f"{w}, {k}", kind, nullable=null)
                             for k, (kind, null) in keys.items()]):
        return False
    rows = []
    for i, row in enumerate(r.lst(o["table"], f"{w}, table")):
        point = r.point(row, f"{w}, table, {i}")
        if point is None:
            return False
        rows.append(point)
    return md.FreezingWater(**{k: (float(o[k]) if kind is _NUM and o[k] is not None else o[k])
                               for k, (kind, _n) in keys.items()}, table=tuple(rows))


def _thermal(r, value, stages) -> dict:
    freezes = getattr(r, "version", FORMAT_VERSION) >= 31       # spec 033
    carries = getattr(r, "version", FORMAT_VERSION) >= 33       # spec 034
    special = getattr(r, "version", FORMAT_VERSION) >= 34       # spec 035
    sloped = getattr(r, "version", FORMAT_VERSION) >= 36        # spec 041, D9
    o = r.obj(value, "thermal", tuple(THERMAL_SETTINGS) + ("conditions", "sections")
              + (THERMAL_CONSTANTS if freezes else ()) + (tuple(THERMAL_33) if carries else ())
              + (tuple(THERMAL_34) + ("grids", "climates") if special else ()))
    if o is None:
        return {}
    ok = all([r.typed(o[k], f"thermal, {k}", kind, nullable=null)
              for k, (kind, null) in THERMAL_SETTINGS.items()])
    if freezes:
        ok = all([ok] + [r.typed(o[k], f"thermal, {k}", _NUM) for k in THERMAL_CONSTANTS])
    if carries:
        ok = all([ok] + [r.typed(o[k], f"thermal, {k}", kind)
                         for k, (kind, _n) in THERMAL_33.items()])
    if special:
        ok = all([ok] + [r.typed(o[k], f"thermal, {k}", kind)
                         for k, (kind, _n) in THERMAL_34.items()])
    conditions, sections = [], []
    for k, x in enumerate(r.lst(o["conditions"], "thermal, conditions")):
        w = f"thermal, conditions, {k}"
        c = r.obj(x, w, THERMAL_CONDITION_KEYS + (tuple(CONDITION_34) if special else ())
                  + (("end_values",) if sloped else ()))
        if c is None or not (r.typed(c["kind"], f"{w}, kind", str)
                             & r.typed(c["name"], f"{w}, name", str)
                             & r.typed(c["h"], f"{w}, h", _NUM)
                             & r.typed(c["function"], f"{w}, function", str, nullable=True)):
            continue
        extra = {}
        if special:
            if not all([r.typed(c[key], f"{w}, {key}", kind, nullable=null)
                        for key, (kind, null) in CONDITION_34.items()]):
                continue
            extra = {key: (float(c[key]) if kind is _NUM and c[key] is not None else c[key])
                     for key, (kind, _n) in CONDITION_34.items()}
        active = r.stage_map(c["active"], f"{w}, active", stages, bool)
        values = r.stage_map(c["values"], f"{w}, values", stages, _NUM)
        if active is None or values is None:
            continue
        if sloped and c["end_values"] is not None:
            ends = r.stage_map(c["end_values"], f"{w}, end_values", stages, _NUM)
            if ends is None:
                continue
            extra["end_values"] = tuple(float(v) for v in ends)
        conditions.append(md.ThermalCondition(
            c["kind"], _span_of(r, c["span"], f"{w}, span"),
            r.point(c["vertex"], f"{w}, vertex", nullable=True), active,
            tuple(float(v) for v in values), float(c["h"]), c["function"], c["name"], **extra))
    for k, x in enumerate(r.lst(o["sections"], "thermal, sections")):
        w = f"thermal, sections, {k}"
        s = r.obj(x, w, ("name", "vertices"))
        if s is None or not r.typed(s["name"], f"{w}, name", str):
            continue
        vertices = tuple(r.point(v, f"{w}, vertex {i}")
                         for i, v in enumerate(r.lst(s["vertices"], f"{w}, vertices")))
        if all(v is not None for v in vertices):
            sections.append(md.HeatSection(vertices, s["name"]))
    grids, climates = [], []
    if special:
        for k, x in enumerate(r.lst(o["grids"], "thermal, grids")):
            w = f"thermal, grids, {k}"
            g = r.obj(x, w, ("id", "name", "method", "points"))
            if g is None or not all([r.typed(g[key], f"{w}, {key}", str)
                                     for key in ("id", "name", "method")]):
                continue
            points = []
            for i, row in enumerate(r.lst(g["points"], f"{w}, points")):
                if not (isinstance(row, list) and len(row) == 3 and all(
                        r.typed(v, f"{w}, points, {i}", _NUM) for v in row)):
                    points = None
                    break
                points.append(tuple(float(v) for v in row))
            if points is not None:
                grids.append(md.TemperatureGrid(g["id"], g["name"], tuple(points), g["method"]))
        for k, x in enumerate(r.lst(o["climates"], "thermal, climates")):
            w = f"thermal, climates, {k}"
            c = r.obj(x, w, tuple(CLIMATE_KEYS))
            if c is None or not all([r.typed(c[key], f"{w}, {key}", kind, nullable=null)
                                     for key, (kind, null) in CLIMATE_KEYS.items()]):
                continue
            climates.append(md.Climate(**{
                key: (float(c[key]) if kind is _NUM and c[key] is not None else c[key])
                for key, (kind, _n) in CLIMATE_KEYS.items()}))
    settings = md.ThermalSettings()
    if ok:
        settings = md.ThermalSettings(**{
            k: (float(o[k]) if kind is _NUM and o[k] is not None else o[k])
            for k, (kind, _n) in THERMAL_SETTINGS.items()},
            **({k: float(o[k]) for k in THERMAL_CONSTANTS} if freezes else {}),
            **({k: o[k] for k in THERMAL_33} if carries else {}),
            **({k: o[k] for k in THERMAL_34} if special else {}))
    return {"thermal": settings, "thermal_conditions": tuple(conditions),
            "heat_sections": tuple(sections), "temperature_grids": tuple(grids),
            "climates": tuple(climates)}


#: the dynamic analysis (spec 028, D25): its settings, with their types, and the keys of a
#: function, a load, a boundary and a history point
DYNAMIC_SETTINGS = {"time_step": (_NUM, True), "beta": (_NUM, False), "gamma": (_NUM, False),
                    "damping": (str, False), "alpha": (_NUM, False), "beta_k": (_NUM, False),
                    "f1": (_NUM, False), "f2": (_NUM, False), "ratio": (_NUM, False),
                    "lumped": (bool, False), "gravity": (_NUM, False), "vx0": (_NUM, False),
                    "vy0": (_NUM, False)}
FUNCTION_NUMBERS = ("amplitude", "frequency", "phase", "delay", "cycles")
DYNAMIC_LOAD_KEYS = ("kind", "function", "span", "vertex", "x", "y", "normal", "outcrop", "active",
                     "name")
DYNAMIC_BOUNDARY_MEDIUM = ("medium_cl", "medium_ct", "medium_weight")
DYNAMIC_BOUNDARY_NUMBERS = ("kx", "ky", "cx", "cy", "mass")


def dynamics_dict(m: md.Model) -> dict:
    d = m.dynamics
    return {**{k: getattr(d, k) for k in DYNAMIC_SETTINGS},
            "functions": [{"id": f.id, "name": f.name, "kind": f.kind,
                           "points": [_pt(p) for p in f.points],
                           **{k: getattr(f, k) for k in FUNCTION_NUMBERS}} for f in d.functions],
            "loads": [{"kind": x.kind, "function": x.function, "span": _span(x.span),
                       "vertex": _pt(x.vertex), "x": x.x, "y": x.y, "normal": x.normal,
                       "outcrop": x.outcrop, "active": _stage_map(m, x.active), "name": x.name}
                      for x in d.loads],
            "boundaries": [{"kind": b.kind, "span": _span(b.span), "vertex": _pt(b.vertex),
                            **{k: getattr(b, k) for k in DYNAMIC_BOUNDARY_MEDIUM
                               + DYNAMIC_BOUNDARY_NUMBERS},
                            "active": _stage_map(m, b.active), "name": b.name}
                           for b in d.boundaries],
            "points": [{"point": _pt(p.point), "name": p.name} for p in d.points]}


def _dynamics(r, value, stages):
    o = r.obj(value, "dynamics", tuple(DYNAMIC_SETTINGS) + ("functions", "loads", "boundaries",
                                                            "points"))
    if o is None:
        return md.Dynamics()
    ok = all([r.typed(o[k], f"dynamics, {k}", kind, nullable=null)
              for k, (kind, null) in DYNAMIC_SETTINGS.items()])
    functions, loads, boundaries, points = [], [], [], []
    for k, x in enumerate(r.lst(o["functions"], "dynamics, functions")):
        w = f"dynamics, functions, {k}"
        f = r.obj(x, w, ("id", "name", "kind", "points") + FUNCTION_NUMBERS)
        if f is None or not all([r.typed(f[n], f"{w}, {n}", str) for n in ("id", "name", "kind")]
                                + [r.typed(f[n], f"{w}, {n}", _NUM) for n in FUNCTION_NUMBERS]):
            continue
        pts = [r.point(p, f"{w}, points, {i}")
               for i, p in enumerate(r.lst(f["points"], f"{w}, points"))]
        if any(p is None for p in pts):
            continue
        functions.append(md.TimeFunction(f["id"], f["name"], f["kind"], tuple(pts),
                                         *(float(f[n]) for n in FUNCTION_NUMBERS)))
    for k, x in enumerate(r.lst(o["loads"], "dynamics, loads")):
        w = f"dynamics, loads, {k}"
        c = r.obj(x, w, DYNAMIC_LOAD_KEYS)
        if c is None or not all([r.typed(c[n], f"{w}, {n}", str)
                                 for n in ("kind", "function", "name")]
                                + [r.typed(c[n], f"{w}, {n}", _NUM, nullable=True)
                                   for n in ("x", "y")]
                                + [r.typed(c["normal"], f"{w}, normal", _NUM),
                                   r.typed(c["outcrop"], f"{w}, outcrop", bool)]):
            continue
        active = r.stage_map(c["active"], f"{w}, active", stages, bool)
        if active is None:
            continue
        loads.append(md.DynamicLoad(
            c["kind"], c["function"], _span_of(r, c["span"], f"{w}, span"),
            r.point(c["vertex"], f"{w}, vertex", nullable=True),
            None if c["x"] is None else float(c["x"]), None if c["y"] is None else float(c["y"]),
            float(c["normal"]), c["outcrop"], active, c["name"]))
    for k, x in enumerate(r.lst(o["boundaries"], "dynamics, boundaries")):
        w = f"dynamics, boundaries, {k}"
        c = r.obj(x, w, ("kind", "span", "vertex") + DYNAMIC_BOUNDARY_MEDIUM
                  + DYNAMIC_BOUNDARY_NUMBERS + ("active", "name"))
        if c is None or not all([r.typed(c[n], f"{w}, {n}", str) for n in ("kind", "name")]
                                + [r.typed(c[n], f"{w}, {n}", _NUM, nullable=True)
                                   for n in DYNAMIC_BOUNDARY_MEDIUM]
                                + [r.typed(c[n], f"{w}, {n}", _NUM)
                                   for n in DYNAMIC_BOUNDARY_NUMBERS]):
            continue
        active = r.stage_map(c["active"], f"{w}, active", stages, bool)
        if active is None:
            continue
        boundaries.append(md.DynamicBoundary(
            c["kind"], _span_of(r, c["span"], f"{w}, span"),
            r.point(c["vertex"], f"{w}, vertex", nullable=True),
            *(None if c[n] is None else float(c[n]) for n in DYNAMIC_BOUNDARY_MEDIUM),
            *(float(c[n]) for n in DYNAMIC_BOUNDARY_NUMBERS), active, c["name"]))
    for k, x in enumerate(r.lst(o["points"], "dynamics, points")):
        w = f"dynamics, points, {k}"
        p = r.obj(x, w, ("point", "name"))
        if p is None or not r.typed(p["name"], f"{w}, name", str):
            continue
        at = r.point(p["point"], f"{w}, point")
        if at is not None:
            points.append(md.HistoryPoint(at, p["name"]))
    if not ok:
        return md.Dynamics()
    return md.Dynamics(**{k: (float(o[k]) if kind is _NUM and o[k] is not None else o[k])
                          for k, (kind, _n) in DYNAMIC_SETTINGS.items()},
                       functions=tuple(functions), loads=tuple(loads),
                       boundaries=tuple(boundaries), points=tuple(points))


#: the keys of the probabilistic analysis and of a random variable (spec 027)
STATISTICS_KEYS = ("active", "method", "samples", "seed", "points", "variables",
                  "keep_samples")
#: those of version 23, which did not keep the samples
STATISTICS_KEYS_23 = STATISTICS_KEYS[:-1]
VARIABLE_KEYS = ("target", "target_id", "parameter", "distribution", "std_dev", "rel_min",
                 "rel_max", "correlated_with", "correlation")


def statistics_dict(s: md.Statistics) -> dict:
    return {"active": s.active, "method": s.method, "samples": s.samples, "seed": s.seed,
            "points": s.points,
            "variables": [{k: getattr(v, k) for k in VARIABLE_KEYS} for v in s.variables],
            "keep_samples": s.keep_samples}


def _statistics(r, value):
    keeps = getattr(r, "version", FORMAT_VERSION) >= 24           # spec 027, D34
    o = r.obj(value, "statistics", STATISTICS_KEYS if keeps else STATISTICS_KEYS_23)
    if o is None:
        return md.Statistics()
    if keeps and not r.typed(o["keep_samples"], "statistics, keep_samples", bool):
        return md.Statistics()
    ok = (r.typed(o["active"], "statistics, active", bool)
          & r.typed(o["method"], "statistics, method", str)
          & r.typed(o["samples"], "statistics, samples", int)
          & r.typed(o["seed"], "statistics, seed", int)
          & r.typed(o["points"], "statistics, points", int))
    variables = []
    for k, x in enumerate(r.lst(o["variables"], "statistics, variables")):
        w = f"statistics, variables, {k}"
        v = r.obj(x, w, VARIABLE_KEYS)
        if v is None:
            continue
        if all((r.typed(v[n], f"{w}, {n}", str) for n in ("target", "target_id", "parameter",
                                                        "distribution"))) \
                and all([r.typed(v[n], f"{w}, {n}", _NUM) for n in ("std_dev", "rel_min",
                                                                     "rel_max", "correlation")]) \
                and r.typed(v["correlated_with"], f"{w}, correlated_with", str, nullable=True):
            variables.append(md.RandomVariable(
                v["target"], v["target_id"], v["parameter"], v["distribution"],
                float(v["std_dev"]), float(v["rel_min"]), float(v["rel_max"]),
                v["correlated_with"], float(v["correlation"])))
    if not ok:
        return md.Statistics()
    return md.Statistics(o["active"], o["method"], o["samples"], o["seed"], o["points"],
                         tuple(variables), o.get("keep_samples", False))


def _families(r, value, w):
    """A list of families of planes (spec 025, D24), or None when it is not."""
    out = []
    for k, x in enumerate(r.lst(value, f"{w}, families")):
        ww = f"{w}, families, {k}"
        o = r.obj(x, ww, FAMILY_KEYS)
        if o is None:
            return None
        if not (r.typed(o["inclination"], f"{ww}, inclination", _NUM)
                & r.typed(o["property"], f"{ww}, property", str)):
            return None
        out.append(md.JointFamily(float(o["inclination"]), o["property"]))
    return tuple(out)


def _ubiquitous(r, value):
    o = r.obj(value, "ubiquitous", ("families", "rock"))
    if o is None or not r.typed(o["rock"], "ubiquitous, rock", bool):
        return md.Ubiquitous()
    families = _families(r, o["families"], "ubiquitous")
    return md.Ubiquitous(() if families is None else families, o["rock"])


def _tension_cracks(r, value):
    out = []
    for k, x in enumerate(r.lst(value, "tension_cracks")):
        w = f"tension_cracks, {k}"
        named = getattr(r, "version", FORMAT_VERSION) >= 36      # spec 041, D3
        o = r.obj(x, w, CRACK_KEYS if named else CRACK_KEYS[:-1])
        if o is None:
            continue
        if (r.typed(o["boundary"], f"{w}, boundary", str) & r.typed(o["water"], f"{w}, water", str)
                & r.typed(o["percent"], f"{w}, percent", _NUM)
                & r.typed(o["elevation"], f"{w}, elevation", _NUM, nullable=True)
                & r.typed(o["depth"], f"{w}, depth", _NUM, nullable=True)
                & (not named or r.typed(o["surface"], f"{w}, surface", str, nullable=True))):
            out.append(md.TensionCrack(**o))
    return out


def variation_dict(v: md.Variation) -> dict:
    d = {k: getattr(v, k) for k in VARIATION_KEYS}
    d["table"] = None if v.table is None else [list(row) for row in v.table]
    return d


def _variations(r, value, w):
    out = []
    with_table = getattr(r, "version", FORMAT_VERSION) >= 37
    for k, x in enumerate(r.lst(value, f"{w}, variations")):
        ww = f"{w}, variations, {k}"
        o = r.obj(x, ww, VARIATION_KEYS if with_table else VARIATION_KEYS[:-1])
        if o is None:
            return None
        if not (r.typed(o["parameter"], f"{ww}, parameter", str)
                & r.typed(o["reference"], f"{ww}, reference", str)
                & r.typed(o["datum"], f"{ww}, datum", _NUM, nullable=True)
                & r.typed(o["rate"], f"{ww}, rate", _NUM)
                & r.typed(o["cutoff"], f"{ww}, cutoff", _NUM, nullable=True)):
            return None
        if with_table:
            table = _table(r, o["table"], f"{ww}, table", 2, "[elevation, value]")
            if table is False:
                return None
            o["table"] = table
        out.append(md.Variation(**o))
    return tuple(out)


def _flow_conditions(r, value, stages):
    out = []
    keys = ("kind", "name", "span", "vertex", "active", "values", "seepage_face")
    for k, c in enumerate(r.lst(value, "flow_conditions")):
        w = f"flow_conditions, {k}"
        o = r.obj(c, w, keys)
        if o is None or not (r.typed(o["kind"], f"{w}, kind", str)
                             & r.typed(o["name"], f"{w}, name", str)
                             & r.typed(o["seepage_face"], f"{w}, seepage_face", bool)):
            continue
        active = r.stage_map(o["active"], f"{w}, active", stages, bool)
        values = ()
        if o["values"] is not None:
            values = r.stage_map(o["values"], f"{w}, values", stages, _NUM)
        if active is None or values is None:
            continue
        out.append(md.FlowCondition(o["kind"], _span_of(r, o["span"], f"{w}, span"),
                                    r.point(o["vertex"], f"{w}, vertex", nullable=True),
                                    active, values, o["seepage_face"], o["name"]))
    return out


def _flow(r, value):
    timed = getattr(r, "version", FORMAT_VERSION) >= 13          # spec 018
    named = getattr(r, "version", FORMAT_VERSION) >= 36          # spec 041, D18
    keys = tuple(k for k in FLOW_KEYS if (timed or k not in TRANSIENT_KEYS)
                 and (named or k != "initial_surface"))
    o = r.obj(value, "flow", keys)
    if o is None:
        return md.FlowSettings()
    ok = (r.typed(o["tolerance"], "flow, tolerance", _NUM)
          & r.typed(o["max_iterations"], "flow, max_iterations", int)
          & r.typed(o["relaxation"], "flow, relaxation", _NUM)
          & r.typed(o["max_switches"], "flow, max_switches", int, nullable=True))
    if timed:
        ok &= (r.typed(o["transient"], "flow, transient", bool)
               & r.typed(o["initial"], "flow, initial", str)
               & r.typed(o["initial_pressure_head"], "flow, initial_pressure_head", _NUM,
                         nullable=True)
               & r.typed(o["time_steps"], "flow, time_steps", int)
               & r.typed(o["step_iterations"], "flow, step_iterations", int))
    if named:
        ok &= r.typed(o["initial_surface"], "flow, initial_surface", str, nullable=True)
    return md.FlowSettings(**o) if ok else md.FlowSettings()


ANNOTATION_KEYS = ("kind", "points", "text", "colour", "size")


def _annotations(r, value):
    """The annotations (spec 037, D17); what they say is checked by the
    model's rules (``annotation``)."""
    out = []
    for k, d in enumerate(r.lst(value, "annotations")):
        w = f"annotations, {k}"
        o = r.obj(d, w, ANNOTATION_KEYS)
        if o is None or not (r.typed(o["kind"], f"{w}, kind", str)
                             & r.typed(o["text"], f"{w}, text", str)
                             & r.typed(o["colour"], f"{w}, colour", str)
                             & r.typed(o["size"], f"{w}, size", _NUM)):
            continue
        points = tuple(r.point(v, f"{w}, point {i}")
                       for i, v in enumerate(r.lst(o["points"], f"{w}, points")))
        if all(v is not None for v in points):
            out.append(md.Annotation(o["kind"], points, o["text"], o["colour"],
                                     float(o["size"])))
    return out


def _discharge_sections(r, value):
    out = []
    for k, d in enumerate(r.lst(value, "discharge_sections")):
        w = f"discharge_sections, {k}"
        o = r.obj(d, w, ("name", "vertices"))
        if o is None or not r.typed(o["name"], f"{w}, name", str):
            continue
        vertices = tuple(r.point(v, f"{w}, vertex {i}")
                         for i, v in enumerate(r.lst(o["vertices"], f"{w}, vertices")))
        if all(v is not None for v in vertices):
            out.append(md.DischargeSection(vertices, o["name"]))
    return out


def _hydraulic(r, value, w):
    """The hydraulic property of a material (file version 12), or None;
    False when it does not read."""
    if value is None:
        return None
    timed = getattr(r, "version", FORMAT_VERSION) >= 13          # spec 018
    sourced = getattr(r, "version", FORMAT_VERSION) >= 36        # spec 041, D5
    keys = tuple(k for k in HYDRAULIC_KEYS if (timed or k not in RETENTION_KEYS)
                 and (sourced or k != "mv_source"))
    o = r.obj(value, f"{w}, hydraulic", keys)
    if o is None:
        return False
    w = f"{w}, hydraulic"
    ok = r.typed(o["model"], f"{w}, model", str)
    if sourced:
        ok &= r.typed(o["mv_source"], f"{w}, mv_source", str)
    for k in ("k2_k1", "angle", "kr_min"):
        ok &= r.typed(o[k], f"{w}, {k}", _NUM)
    for k in _HYDRAULIC_NULLABLE:
        if k in o:
            ok &= r.typed(o[k], f"{w}, {k}", _NUM, nullable=True)
    curve = []
    for i, p in enumerate(r.lst(o["user_curve"], f"{w}, user_curve")):
        if (isinstance(p, list) and len(p) == 2
                and all(isinstance(v, _NUM) and not isinstance(v, bool) for v in p)):
            curve.append((p[0], p[1]))
        else:
            r.add("type", f"{w}, user_curve, {i}", f"{p!r} is not [suction, k]")
            ok = False
    if not ok:
        return False
    return md.Hydraulic(**dict(o, user_curve=tuple(curve)))


def _interfaces(r, value, stages):
    out = []
    keys = ("boundary", "liner", "joint_plus", "joint_minus", "open_start", "open_end",
            "installed", "name")
    for k, x in enumerate(r.lst(value, "interfaces")):
        w = f"interfaces, {k}"
        o = r.obj(x, w, keys)
        if o is None:
            continue
        ok = all([r.typed(o[key], f"{w}, {key}", str)
                  for key in ("boundary", "liner", "joint_plus", "joint_minus", "name")]
                 + [r.typed(o[key], f"{w}, {key}", bool) for key in ("open_start", "open_end")])
        installed = r.stage_map(o["installed"], f"{w}, installed", stages, bool)
        if ok and installed is not None:
            out.append(md.Interface(o["boundary"], o["liner"], o["joint_plus"], o["joint_minus"],
                                    o["open_start"], o["open_end"], installed, o["name"]))
    return out


def _piles(r, value, stages):
    out = []
    keys = ("boundary", "section", "shaft") + PILE_KEYS + ("head_loads", "installed", "name")
    for k, x in enumerate(r.lst(value, "piles")):
        w = f"piles, {k}"
        o = r.obj(x, w, keys)
        if o is None:
            continue
        ok = all([r.typed(o[key], f"{w}, {key}", str)
                  for key in ("boundary", "section", "shaft", "name")]
                 + [r.typed(o["open_head"], f"{w}, open_head", bool)]
                 + [r.typed(o[key], f"{w}, {key}", _NUM, nullable=key in _PILE_NULLABLE)
                    for key in PILE_KEYS if key != "open_head"])
        installed = r.stage_map(o["installed"], f"{w}, installed", stages, bool)
        heads = r.stage_map(o["head_loads"], f"{w}, head_loads", stages, list)
        if heads is not None and not all(len(f) == 2 and all(isinstance(v, _NUM) and
                                                             not isinstance(v, bool) for v in f)
                                         for f in heads):
            r.add("type", f"{w}, head_loads", "a head force is [fx, fy], two numbers")
            heads = None
        if ok and installed is not None and heads is not None:
            out.append(md.Pile(o["boundary"], o["section"], o["shaft"],
                               **{key: o[key] for key in PILE_KEYS},
                               head_loads=tuple((float(f[0]), float(f[1])) for f in heads),
                               installed=installed, name=o["name"]))
    return out


def _joint_properties(r, value):
    heat = getattr(r, "version", FORMAT_VERSION) >= 34          # spec 035, D24
    closes = getattr(r, "version", FORMAT_VERSION) >= 37        # spec 042, D16
    out = []
    for k, x in enumerate(r.lst(value, "joint_properties")):
        w = f"joint_properties, {k}"
        o = r.obj(x, w, ("id", "name", "color", "criterion") + JOINT_PROPERTY_KEYS
                  + (("insulation", "conductance") if heat else ())
                  + (("max_closure",) if closes else ()))
        if o is None:
            continue
        ok = all([r.typed(o[key], f"{w}, {key}", str)
                  for key in ("id", "name", "color", "criterion")])
        for key in JOINT_PROPERTY_KEYS:
            ok &= r.typed(o[key], f"{w}, {key}", bool if key in _JOINT_BOOLS else _NUM)
        if heat:
            ok &= r.typed(o["insulation"], f"{w}, insulation", str)
            ok &= r.typed(o["conductance"], f"{w}, conductance", _NUM, nullable=True)
            if ok and o["conductance"] is not None:
                o["conductance"] = float(o["conductance"])
        if closes:
            ok &= r.typed(o["max_closure"], f"{w}, max_closure", _NUM, nullable=True)
        if ok:
            out.append(md.JointProperty(**o))
    return out


def _joints(r, value, stages):
    out = []
    keys = ("boundary", "property", "open_start", "open_end", "installed", "slips", "network")
    xfem = getattr(r, "version", FORMAT_VERSION) >= 28
    keys += ("xfem",) if xfem else ()
    for k, x in enumerate(r.lst(value, "joints")):
        w = f"joints, {k}"
        o = r.obj(x, w, keys)
        if o is None:
            continue
        o.setdefault("xfem", False)
        ok = all([r.typed(o[key], f"{w}, {key}", str) for key in ("boundary", "property", "network")]
                 + [r.typed(o[key], f"{w}, {key}", bool) for key in ("open_start", "open_end",
                                                                     "xfem")])
        installed = r.stage_map(o["installed"], f"{w}, installed", stages, bool)
        slips = r.stage_map(o["slips"], f"{w}, slips", stages, bool)
        if ok and installed is not None and slips is not None:
            out.append(md.Joint(o["boundary"], o["property"], o["open_start"], o["open_end"],
                                installed, slips, o["network"], o["xfem"]))
    return out


def _joint_networks(r, value, stages):
    out = []
    keys = ("id", "region", "angle", "spacing", "property", "origin", "length", "bridge", "shift",
            "open_ends", "installed", "slips")
    xfem = getattr(r, "version", FORMAT_VERSION) >= 28
    keys += ("xfem",) if xfem else ()
    for k, x in enumerate(r.lst(value, "joint_networks")):
        w = f"joint_networks, {k}"
        o = r.obj(x, w, keys)
        if o is None:
            continue
        o.setdefault("xfem", False)
        if not r.typed(o["xfem"], f"{w}, xfem", bool):
            continue
        ok = all([r.typed(o[key], f"{w}, {key}", str) for key in ("id", "region", "property")]
                 + [r.typed(o[key], f"{w}, {key}", _NUM) for key in ("angle", "spacing", "bridge",
                                                                     "shift")]
                 + [r.typed(o["length"], f"{w}, length", _NUM, nullable=True),
                    r.typed(o["open_ends"], f"{w}, open_ends", bool, nullable=True)])
        origin = r.point(o["origin"], f"{w}, origin")
        installed = r.stage_map(o["installed"], f"{w}, installed", stages, bool)
        slips = r.stage_map(o["slips"], f"{w}, slips", stages, bool)
        if ok and origin and installed is not None and slips is not None:
            out.append(md.JointNetwork(o["id"], o["region"], o["angle"], o["spacing"],
                                       o["property"], origin, o["length"], o["bridge"],
                                       o["shift"], o["open_ends"], installed, slips,
                                       o["xfem"]))
    return out


def _bolt_properties(r, value):
    out = []
    for k, x in enumerate(r.lst(value, "bolt_properties")):
        w = f"bolt_properties, {k}"
        o = r.obj(x, w, ("id", "name", "color", "kind") + BOLT_PROPERTY_KEYS)
        if o is None:
            continue
        ok = all([r.typed(o[key], f"{w}, {key}", str) for key in ("id", "name", "color", "kind")])
        for key in BOLT_PROPERTY_KEYS:
            if key in _BOLT_BOOLS:
                ok &= r.typed(o[key], f"{w}, {key}", bool)
            else:
                ok &= r.typed(o[key], f"{w}, {key}", _NUM, nullable=key not in _BOLT_NOT_NULL)
        if ok:
            out.append(md.BoltProperty(**o))
    return out


def _bolts(r, value, stages):
    out = []
    keys = ("property", "name", "head", "tail", "installed", "pull", "pull_factors", "pattern")
    for k, x in enumerate(r.lst(value, "bolts")):
        w = f"bolts, {k}"
        o = r.obj(x, w, keys)
        if o is None:
            continue
        ok = (r.typed(o["property"], f"{w}, property", str) & r.typed(o["name"], f"{w}, name", str)
              & r.typed(o["pull"], f"{w}, pull", _NUM) & r.typed(o["pattern"], f"{w}, pattern", str))
        installed = r.stage_map(o["installed"], f"{w}, installed", stages, bool)
        factors = (() if o["pull_factors"] is None
                   else r.stage_map(o["pull_factors"], f"{w}, pull_factors", stages, _NUM))
        head, tail = r.point(o["head"], f"{w}, head"), r.point(o["tail"], f"{w}, tail")
        if ok and installed is not None and factors is not None and head and tail:
            out.append(md.Bolt(o["property"], head, tail, installed, o["pull"], factors,
                               o["name"], o["pattern"]))
    return out


def _liner_properties(r, value):
    out = []
    for k, x in enumerate(r.lst(value, "liner_properties")):
        w = f"liner_properties, {k}"
        keys = ("id", "name", "color", "formulation", "layers", "components")
        if getattr(r, "version", FORMAT_VERSION) >= 11:
            keys += GEOSYNTHETIC_KEYS                  # spec 016
        if getattr(r, "version", FORMAT_VERSION) >= 27:
            keys += ("expansion",)                     # spec 030
        o = r.obj(x, w, keys)
        if o is None:
            continue
        ok = (r.typed(o["id"], f"{w}, id", str) & r.typed(o["name"], f"{w}, name", str)
              & r.typed(o["color"], f"{w}, color", str)
              & r.typed(o["formulation"], f"{w}, formulation", str)
              & r.typed(o["layers"], f"{w}, layers", int))
        comps = []
        for i, c in enumerate(r.lst(o["components"], f"{w}, components")):
            cw = f"{w}, component {i}"
            co = r.obj(c, cw, LINER_COMPONENT_KEYS)
            if co is None:
                ok = False
                continue
            for key in LINER_COMPONENT_KEYS:
                ok &= r.typed(co[key], f"{cw}, {key}", _NUM, nullable=key != "unit_weight")
            comps.append(md.LinerComponent(**co))
        geo = {key: o[key] for key in GEOSYNTHETIC_KEYS if key in o}
        for key, v in geo.items():
            ok &= r.typed(v, f"{w}, {key}", _NUM, nullable=True)
        if "expansion" in o:
            ok &= r.typed(o["expansion"], f"{w}, expansion", _NUM)
            geo["expansion"] = o["expansion"]
        if ok:
            out.append(md.LinerProperty(o["id"], o["name"], o["color"], o["formulation"],
                                        tuple(comps), o["layers"], **geo))
    return out


def _liners(r, value, stages):
    out = []
    keys = ("property", "name", "span", "installed", "hinges", "fixed_start", "fixed_end")
    for k, x in enumerate(r.lst(value, "liners")):
        w = f"liners, {k}"
        o = r.obj(x, w, keys)
        if o is None:
            continue
        ok = (r.typed(o["property"], f"{w}, property", str) & r.typed(o["name"], f"{w}, name", str)
              & r.typed(o["fixed_start"], f"{w}, fixed_start", bool)
              & r.typed(o["fixed_end"], f"{w}, fixed_end", bool))
        installed = r.stage_map(o["installed"], f"{w}, installed", stages, bool)
        hinges = tuple(r.point(h, f"{w}, hinge {i}")
                       for i, h in enumerate(r.lst(o["hinges"], f"{w}, hinges")))
        span = _span_of(r, o["span"], f"{w}, span")
        if ok and installed is not None and span is not None and all(h is not None for h in hinges):
            out.append(md.Liner(o["property"], span, installed, hinges, o["fixed_start"],
                                o["fixed_end"], o["name"]))
    return out


def _water_surfaces(r, value):
    out = []
    for k, s in enumerate(r.lst(value, "water_surfaces")):
        w = f"water_surfaces, {k}"
        o = r.obj(s, w, ("id", "kind", "name", "vertices"))
        if o is None:
            continue
        ok = (r.typed(o["id"], f"{w}, id", str) & r.typed(o["kind"], f"{w}, kind", str)
              & r.typed(o["name"], f"{w}, name", str))
        vertices = tuple(r.point(v, f"{w}, vertex {i}")
                         for i, v in enumerate(r.lst(o["vertices"], f"{w}, vertices")))
        if ok and all(v is not None for v in vertices):
            out.append(md.WaterSurface(o["id"], o["kind"], vertices, o["name"]))
    return out


def _water(r, value):
    o = r.obj(value, "water", ("gamma_w", "default_hu", "auto_hu", "grid"))
    if o is None:
        return md.WaterSettings()
    ok = (r.typed(o["gamma_w"], "water, gamma_w", _NUM)
          & r.typed(o["default_hu"], "water, default_hu", _NUM)
          & r.typed(o["auto_hu"], "water, auto_hu", bool))
    grid = None
    if o["grid"] is not None:
        g = r.obj(o["grid"], "water, grid", ("kind", "interpolation", "points"))
        if g is None:
            return md.WaterSettings()
        ok &= r.typed(g["kind"], "water, grid, kind", str)
        ok &= r.typed(g["interpolation"], "water, grid, interpolation", str)
        points = []
        for i, p in enumerate(r.lst(g["points"], "water, grid, points")):
            if (isinstance(p, list) and len(p) == 3
                    and all(isinstance(v, _NUM) and not isinstance(v, bool) for v in p)):
                points.append((p[0], p[1], p[2]))
            else:
                r.add("type", f"water, grid, point {i}", f"{p!r} is not [x, y, value]")
                ok = False
        grid = md.WaterGrid(g["kind"], g["interpolation"], tuple(points))
    if not ok:
        return md.WaterSettings()
    return md.WaterSettings(o["gamma_w"], o["default_hu"], o["auto_hu"], grid)


def _ssr(r, value):
    o = r.obj(value, "ssr", SSR_KEYS)
    if o is None:
        return md.SsrSettings()
    ok = (r.typed(o["active"], "ssr, active", bool)
          & r.typed(o["stage"], "ssr, stage", str, nullable=True)
          & r.typed(o["mode"], "ssr, mode", str)
          & r.typed(o["max_trials"], "ssr, max_trials", int))
    for k in ("initial", "step", "tolerance", "final", "f_min", "f_max"):
        ok &= r.typed(o[k], f"ssr, {k}", _NUM)
    return md.SsrSettings(**o) if ok else md.SsrSettings()


def _ssr_areas(r, value):
    out = []
    for k, a in enumerate(r.lst(value, "ssr_areas")):
        w = f"ssr_areas, {k}"
        o = r.obj(a, w, ("id", "kind", "vertices"))
        if o is None:
            continue
        ok = r.typed(o["id"], f"{w}, id", str) & r.typed(o["kind"], f"{w}, kind", str)
        vertices = tuple(r.point(v, f"{w}, vertex {i}")
                         for i, v in enumerate(r.lst(o["vertices"], f"{w}, vertices")))
        if ok and all(v is not None for v in vertices):
            out.append(md.SsrArea(o["id"], o["kind"], vertices))
    return out


def _solver(r, value):
    with_cpu = getattr(r, "version", FORMAT_VERSION) >= 4
    with_path = getattr(r, "version", FORMAT_VERSION) >= 6
    with_theta = getattr(r, "version", FORMAT_VERSION) >= 14     # spec 019
    o = r.obj(value, "solver", (("cpu_percent",) if with_cpu else ())
              + ("tolerance", "max_iterations", "max_cuts", "steps", "factors",
                 "automatic", "line_search")
              + (("regularized", "regularized_kappa", "regularized_relaxations")
                 if with_path else ())
              + (("theta",) if with_theta else ()))
    if o is None:
        return md.SolverSettings()
    cpu = 50
    if with_cpu and r.typed(o["cpu_percent"], "solver, cpu_percent", int):
        cpu = o["cpu_percent"]
    ok = (r.typed(o["tolerance"], "solver, tolerance", _NUM)
          & r.typed(o["max_iterations"], "solver, max_iterations", int)
          & r.typed(o["max_cuts"], "solver, max_cuts", int)
          & r.typed(o["steps"], "solver, steps", int)
          & r.typed(o["line_search"], "solver, line_search", bool))
    factors = None
    if o["factors"] is not None:
        values = r.lst(o["factors"], "solver, factors")
        if all(r.typed(v, f"solver, factors, {k}", _NUM) for k, v in enumerate(values)):
            factors = tuple(values)
        else:
            ok = False
    automatic = None
    if o["automatic"] is not None:
        a = r.obj(o["automatic"], "solver, automatic", AUTOMATIC)
        if a is not None and all(r.typed(a[k], f"solver, automatic, {k}", _NUM) for k in AUTOMATIC):
            automatic = tuple(a[k] for k in AUTOMATIC)
        else:
            ok = False
    path = {}
    if with_path:
        ok &= (r.typed(o["regularized"], "solver, regularized", bool)
               & r.typed(o["regularized_kappa"], "solver, regularized_kappa", _NUM)
               & r.typed(o["regularized_relaxations"], "solver, regularized_relaxations", int))
        path = dict(regularized=o["regularized"], regularized_kappa=o["regularized_kappa"],
                    regularized_relaxations=o["regularized_relaxations"])
    if with_theta:
        ok &= r.typed(o["theta"], "solver, theta", _NUM)
        path["theta"] = o["theta"]
    if not ok:
        return md.SolverSettings()
    return md.SolverSettings(o["tolerance"], o["max_iterations"], o["max_cuts"], o["steps"],
                             factors, automatic, o["line_search"], cpu, **path)


def _boundaries(r, value):
    out = []
    for k, b in enumerate(r.lst(value, "boundaries")):
        w = f"boundaries, {k}"
        o = r.obj(b, w, ("id", "kind", "name", "closed", "vertices", "segments"))
        if o is None:
            continue
        ok = (r.typed(o["id"], f"{w}, id", str) & r.typed(o["kind"], f"{w}, kind", str)
              & r.typed(o["name"], f"{w}, name", str) & r.typed(o["closed"], f"{w}, closed", bool))
        vertices = tuple(r.point(v, f"{w}, vertex {i}") for i, v in enumerate(r.lst(o["vertices"], w)))
        segs = []
        for i, s in enumerate(r.lst(o["segments"], f"{w}, segments")):
            grows = getattr(r, "version", FORMAT_VERSION) >= 37              # spec 042, D11
            so = r.obj(s, f"{w}, segments, {i}", ("index", "arc", "divisions")
                       + (("growth",) if grows else ()))
            if so is None or (grows and not r.typed(so["growth"], f"{w}, segments, {i}, growth",
                                                    (int, float))):
                continue
            if r.typed(so["index"], f"{w}, segments, {i}, index", int) and \
                    r.typed(so["divisions"], f"{w}, segments, {i}, divisions", int, nullable=True):
                segs.append(md.SegmentAttr(so["index"], r.point(so["arc"], f"{w}, segments, {i}, arc",
                                                                nullable=True), so["divisions"],
                                           float(so["growth"]) if grows else 1.0))
        if ok:
            out.append(md.Boundary(o["id"], o["kind"], vertices, o["closed"], tuple(segs), o["name"]))
    return out


def _material_water(r, value, w, stages) -> dict | None:
    """The water of a material (file version 5), as Material's fields."""
    timed = getattr(r, "version", FORMAT_VERSION) >= 13          # spec 018
    coupled = getattr(r, "version", FORMAT_VERSION) >= 14        # spec 019
    o = r.obj(value, f"{w}, water", MATERIAL_WATER_KEYS + (CHI_KEYS if timed else ())
              + (UNDRAINED_KEYS if coupled else ()))
    if o is None:
        return None
    w = f"{w}, water"
    if timed and not (r.typed(o["chi"], f"{w}, chi", str)
                      & r.typed(o["chi_se"], f"{w}, chi_se", _NUM, nullable=True)):
        return None
    if coupled and not (r.typed(o["drainage"], f"{w}, drainage", str)
                        & r.typed(o["porosity"], f"{w}, porosity", _NUM, nullable=True)
                        & r.typed(o["fluid_bulk"], f"{w}, fluid_bulk", _NUM, nullable=True)):
        return None
    ok = r.typed(o["pore_pressure"], f"{w}, pore_pressure", str)
    for k in ("auto_hu", "use_grid", "use_sat_unit_weight"):
        ok &= r.typed(o[k], f"{w}, {k}", bool)
    for k in ("ru", "constant_u"):
        ok &= r.typed(o[k], f"{w}, {k}", _NUM)
    for k in ("hu", "sat_unit_weight", "k", "kz"):
        ok &= r.typed(o[k], f"{w}, {k}", _NUM, nullable=True)
    surfaces = ()
    if o["water_surfaces"] is not None:
        surfaces = r.stage_map(o["water_surfaces"], f"{w}, water_surfaces", stages, str,
                               nullable_values=True)
        ok &= surfaces is not None
    if not ok:
        return None
    return dict(o, water_surfaces=surfaces)


def _materials(r, value, stages=()):
    out = []
    keys = ("id", "name", "color", "E", "nu", "unit_weight", "initial_loading")
    with_law = getattr(r, "version", FORMAT_VERSION) >= 3
    with_ssr = getattr(r, "version", FORMAT_VERSION) >= 4
    with_water = getattr(r, "version", FORMAT_VERSION) >= 5
    with_flow = getattr(r, "version", FORMAT_VERSION) >= 12
    with_variations = getattr(r, "version", FORMAT_VERSION) >= 15        # spec 020
    with_families = getattr(r, "version", FORMAT_VERSION) >= 21          # spec 025
    with_heat = getattr(r, "version", FORMAT_VERSION) >= 26              # spec 029
    for k, x in enumerate(r.lst(value, "materials")):
        w = f"materials, {k}"
        o = r.obj(x, w, keys + (("ssr",) if with_ssr else ())
                  + (("law", "parameters") if with_law else ())
                  + (("water",) if with_water else ())
                  + (("hydraulic",) if with_flow else ())
                  + (("variations",) if with_variations else ())
                  + (("families",) if with_families else ())
                  + (("thermal",) if with_heat else ()))
        if o is None:
            continue
        if (r.typed(o["id"], f"{w}, id", str) & r.typed(o["name"], f"{w}, name", str)
                & r.typed(o["color"], f"{w}, color", str)
                & r.typed(o["E"], f"{w}, E", _NUM, nullable=True)
                & r.typed(o["nu"], f"{w}, nu", _NUM, nullable=True)
                & r.typed(o["unit_weight"], f"{w}, unit_weight", _NUM)
                & r.typed(o["initial_loading"], f"{w}, initial_loading", str)):
            values = {}
            if with_water:
                water = _material_water(r, o["water"], w, stages)
                if water is None:
                    continue
                values.update(water)
            if with_variations:
                variations = _variations(r, o["variations"], w)
                if variations is None:
                    continue
                values["variations"] = variations
            if with_families:
                families = _families(r, o["families"], w)
                if families is None:
                    continue
                values["families"] = families
            if with_flow:
                hydraulic = _hydraulic(r, o["hydraulic"], w)
                if hydraulic is False:
                    continue
                values["hydraulic"] = hydraulic
            if with_heat:
                heat = _thermal_property(r, o["thermal"], w)
                if heat is False:
                    continue
                values["thermal"] = heat
            if with_ssr:
                if not r.typed(o["ssr"], f"{w}, ssr", bool):
                    continue
                values["ssr"] = o["ssr"]
            if with_law:
                if not r.typed(o["law"], f"{w}, law", str):
                    continue
                law = o["law"]
                version = getattr(r, "version", FORMAT_VERSION)
                if law not in md.LAW_PARAMETERS or (law == md.ANISOTROPIC and version < 17) or (
                        law == md.DUNCAN_CHANG and version < 18) or (
                        law == md.CAM_CLAY and version < 19) or (
                        law == md.STRAIN_HARDENING and version < 20) or (
                        law == md.HARDENING_SOIL and version < 22):
                    r.add("type", f"{w}, law", f"{law!r} is not one of {md.LAWS}")
                    continue
                params = r.obj(o["parameters"], f"{w}, parameters", tuple(
                    n for n in md.LAW_PARAMETERS[law]
                    if version >= 37 or n not in LAW_KEYS_37.get(law, ())))
                if params is None:
                    continue
                ok = True
                for name, v in params.items():
                    if name == "sh_table":
                        # rows [kappa, phi, c] (spec 024), or null
                        table = _table(r, v, f"{w}, parameters, {name}")
                        ok &= table is not False
                        params[name] = None if table is False else table
                        continue
                    ok &= r.typed(v, f"{w}, parameters, {name}",
                                  str if name in ("fit", "aniso_kind", "dc_poisson", "cc_shear",
                                                  "cc_initial", "sh_hardening", "sh_dilatancy",
                                                  "hs_internal")
                                  else _NUM,
                                  nullable=name not in md.DEFAULTED_PARAMETERS)
                if not ok:
                    continue
                values = dict(params, law=law, **values)
            out.append(md.Material(o["id"], o["name"], o["E"], o["nu"], o["unit_weight"],
                                   o["initial_loading"], o["color"], **values))
    return out


def _table(r, value, where, width: int = 3, names: str = "[kappa, phi, c]"):
    """A table: a list of rows of ``width`` numbers, or null; False when it is
    neither. By default that of the hardening-softening law."""
    if value is None:
        return None
    if isinstance(value, list) and all(
            isinstance(row, list) and len(row) == width
            and all(isinstance(x, _NUM) and not isinstance(x, bool) for x in row)
            for row in value):
        return tuple(tuple(float(x) for x in row) for row in value)
    r.add("type", where, f"{value!r} is not a list of rows {names}")
    return False


def _assignments(r, value, stages):
    out = []
    for k, a in enumerate(r.lst(value, "assignments")):
        w = f"assignments, {k}"
        keys = ("point", "material", "excavated") + (
            ("materials", "released") if r.version >= 7 else ()) + (
            ("materials_under", "excavated_under") if r.version >= 35 else ())
        o = r.obj(a, w, keys)
        if o is None:
            continue
        p = r.point(o["point"], f"{w}, point")
        exc = r.stage_map(o["excavated"], f"{w}, excavated", stages, bool)
        # the tables of spec 012 (D10), null when they say nothing
        tables = {}
        for key, kind in (("materials", str), ("released", _NUM)):
            value = o.get(key)
            if value is None:
                tables[key] = ()
                continue
            got = r.stage_map(value, f"{w}, {key}", stages, kind)
            if got is None:
                tables = None
                break
            tables[key] = tuple(float(v) for v in got) if key == "released" else got
        # what was said of one stage alone (spec 038, D29)
        for key, kind in (("materials_under", str), ("excavated_under", bool)):
            value = o.get(key)
            if value is not None and tables is not None:
                got = r.stage_map(value, f"{w}, {key}", stages, kind, nullable_values=True)
                if got is None:
                    tables = None
                else:
                    tables[key] = got
        if r.typed(o["material"], f"{w}, material", str) and p is not None and exc is not None                 and tables is not None:
            out.append(md.Assignment(p, o["material"], exc, **tables))
    return out


def _field(r, value):
    if not isinstance(value, dict) or "kind" not in value:
        r.add("type", "field_stress", "is not an object with a kind")
        return md.ConstantField()
    if value["kind"] == "constant":
        o = r.obj(value, "field_stress", ("kind", "sigma_1", "sigma_3", "sigma_z", "angle"))
        if o is not None and all(r.typed(o[k], f"field_stress, {k}", _NUM)
                                 for k in ("sigma_1", "sigma_3", "sigma_z", "angle")):
            return md.ConstantField(o["sigma_1"], o["sigma_3"], o["sigma_z"], o["angle"])
        return md.ConstantField()
    if value["kind"] == "gravitational":
        o = r.obj(value, "field_stress", ("kind", "surface", "strata"))
        if o is None or not r.typed(o["surface"], "field_stress, surface", _NUM):
            return md.ConstantField()
        strata = []
        for k, s in enumerate(r.lst(o["strata"], "field_stress, strata")):
            so = r.obj(s, f"field_stress, strata, {k}", ("bottom", "unit_weight", "k", "kz"))
            if so is not None and all(r.typed(so[x], f"field_stress, strata, {k}, {x}", _NUM)
                                      for x in so):
                strata.append(Stratum(so["bottom"], so["unit_weight"], so["k"], so["kz"]))
        return md.GravityField(o["surface"], tuple(strata))
    if value["kind"] == "gravitational_surface":
        if r.obj(value, "field_stress", ("kind",)) is not None:
            return md.SurfaceGravityField()
        return md.ConstantField()
    r.add("type", "field_stress", f"kind {value['kind']!r} is not constant, gravitational nor "
                                  "gravitational_surface")
    return md.ConstantField()


def _span_of(r, value, where):
    if value is None:
        return None
    o = r.obj(value, where, ("boundary", "start", "end"))
    if o is None or not r.typed(o["boundary"], f"{where}, boundary", str):
        return None
    return md.Span(o["boundary"], r.point(o["start"], f"{where}, start", nullable=True),
                   r.point(o["end"], f"{where}, end", nullable=True))


def _conditions(r, value, stages):
    out = []
    keys = ("kind", "name", "span", "vertex", "active", "ux", "uy", "factors")
    springs = getattr(r, "version", FORMAT_VERSION) >= 37        # spec 042, D14
    if springs:
        keys += ("kx", "ky")
    for k, c in enumerate(r.lst(value, "conditions")):
        w = f"conditions, {k}"
        o = r.obj(c, w, keys)
        if o is None or not (r.typed(o["kind"], f"{w}, kind", str) & r.typed(o["name"], f"{w}, name", str)):
            continue
        disp = o["kind"] == md.DISPLACEMENT
        active = factors = ()
        if disp:
            if o["active"] is not None:
                r.add("type", f"{w}, active", "an imposed displacement has factors, not active flags")
            factors = r.stage_map(o["factors"], f"{w}, factors", stages, _NUM, nullable_values=True)
        else:
            if o["factors"] is not None:
                r.add("type", f"{w}, factors", "a restraint has active flags, not factors")
            active = r.stage_map(o["active"], f"{w}, active", stages, bool)
        if not (r.typed(o["ux"], f"{w}, ux", _NUM, nullable=True)
                & r.typed(o["uy"], f"{w}, uy", _NUM, nullable=True)):
            continue
        if springs and not (r.typed(o["kx"], f"{w}, kx", _NUM) & r.typed(o["ky"], f"{w}, ky", _NUM)):
            continue
        if active is None or factors is None:
            continue
        out.append(md.Condition(o["kind"], _span_of(r, o["span"], f"{w}, span"),
                                r.point(o["vertex"], f"{w}, vertex", nullable=True),
                                active, o["ux"], o["uy"], factors, o["name"],
                                *((o["kx"], o["ky"]) if springs else ())))
    return out


def _loads(r, value, stages):
    out = []
    for k, x in enumerate(r.lst(value, "loads")):
        w = f"loads, {k}"
        kind = x.get("type") if isinstance(x, dict) else None
        if kind == "distributed":
            o = r.obj(x, w, ("type", "name", "span", "start_value", "end_value", "orientation",
                             "angle", "factors"))
            if o is None:
                continue
            factors = r.stage_map(o["factors"], f"{w}, factors", stages, _NUM)
            span = _span_of(r, o["span"], f"{w}, span")
            if (all(r.typed(o[y], f"{w}, {y}", _NUM) for y in ("start_value", "end_value", "angle"))
                    and r.typed(o["orientation"], f"{w}, orientation", str)
                    and r.typed(o["name"], f"{w}, name", str)
                    and factors is not None and span is not None):
                out.append(md.DistributedLoad(span, o["start_value"], o["end_value"],
                                              o["orientation"], o["angle"], factors, o["name"]))
        elif kind == "point":
            o = r.obj(x, w, ("type", "name", "vertex", "magnitude", "orientation", "angle",
                             "factors"))
            if o is None:
                continue
            factors = r.stage_map(o["factors"], f"{w}, factors", stages, _NUM)
            vertex = r.point(o["vertex"], f"{w}, vertex")
            if (all(r.typed(o[y], f"{w}, {y}", _NUM) for y in ("magnitude", "angle"))
                    and r.typed(o["orientation"], f"{w}, orientation", str)
                    and r.typed(o["name"], f"{w}, name", str)
                    and factors is not None and vertex is not None):
                out.append(md.PointLoad(vertex, o["magnitude"], o["orientation"], o["angle"],
                                        factors, o["name"]))
        else:
            r.add("type", w, f"type {kind!r} is not distributed nor point")
    return out


def _mesh_settings(r, value):
    keys = ("kind", "nodes_per_element", "quality_bound", "boundary_nodes", "max_size", "size",
            "elements", "windows")
    ruled = getattr(r, "version", FORMAT_VERSION) >= 35          # spec 038, D15
    if ruled:
        keys += ("integration",)
    o = r.obj(value, "mesh_settings", keys)
    if o is None:
        return g.MeshSettings()
    ok = (r.typed(o["kind"], "mesh_settings, kind", str)
          & r.typed(o["nodes_per_element"], "mesh_settings, nodes_per_element", int)
          & r.typed(o["quality_bound"], "mesh_settings, quality_bound", _NUM)
          & r.typed(o["boundary_nodes"], "mesh_settings, boundary_nodes", int, nullable=True)
          & r.typed(o["max_size"], "mesh_settings, max_size", _NUM, nullable=True)
          & r.typed(o["size"], "mesh_settings, size", _NUM, nullable=True)
          & r.typed(o["elements"], "mesh_settings, elements", int, nullable=True)
          & (not ruled or r.typed(o["integration"], "mesh_settings, integration", str)))
    windows = []
    for k, wv in enumerate(r.lst(o["windows"], "mesh_settings, windows")):
        wo = r.obj(wv, f"mesh_settings, windows, {k}", ("polygon", "size"))
        if wo is not None and r.typed(wo["size"], f"mesh_settings, windows, {k}, size", _NUM):
            windows.append(g.Window(tuple(r.point(p, f"mesh_settings, windows, {k}, point {i}")
                                          for i, p in enumerate(r.lst(wo["polygon"], "window"))),
                                    wo["size"]))
    if not ok:
        return g.MeshSettings()
    return g.MeshSettings(o["kind"], o["nodes_per_element"], o["quality_bound"],
                          o["boundary_nodes"], o["max_size"], o["size"], o["elements"],
                          tuple(windows), o["integration"] if ruled else g.REDUCED)


def _mesh(r, value):
    if value is None:
        return None
    keys = ("source", "nodes", "elements", "element_region", "boundaries", "warnings", "notes")
    if getattr(r, "version", FORMAT_VERSION) >= 10:
        keys += ("joints", "copies")              # spec 015
    if getattr(r, "version", FORMAT_VERSION) >= 11:
        keys += ("liners",)                       # spec 016
    o = r.obj(value, "mesh", keys)
    if o is None:
        return None
    nodes = tuple(r.point(p, f"mesh, node {i}") for i, p in enumerate(r.lst(o["nodes"], "mesh, nodes")))
    elements = tuple(tuple(e) for e in r.lst(o["elements"], "mesh, elements") if isinstance(e, list))
    boundaries = []
    for k, b in enumerate(r.lst(o["boundaries"], "mesh, boundaries")):
        bo = r.obj(b, f"mesh, boundaries, {k}", ("name", "nodes", "sides", "mids"))
        if bo is None:
            continue
        boundaries.append(MeshBoundary(bo["name"], tuple(bo["nodes"]),
                                       tuple(tuple(tuple(s) for s in piece) for piece in bo["sides"]),
                                       tuple(bo["mids"])))
    r.typed(o["source"], "mesh, source", str)
    if not isinstance(o["notes"], dict):
        r.add("type", "mesh, notes", "is not an object")
    joints, copies = [], {}
    if "joints" in o:
        jkeys = ("joint", "piece", "elements", "minus", "plus")
        if getattr(r, "version", FORMAT_VERSION) >= 11:
            jkeys += ("liner", "side")            # spec 016
        for k, j in enumerate(r.lst(o["joints"], "mesh, joints")):
            jo = r.obj(j, f"mesh, joints, {k}", jkeys)
            if jo is not None:
                joints.append(JointElement(jo["joint"], jo["piece"], tuple(jo["elements"]),
                                           tuple(jo["minus"]), tuple(jo["plus"]),
                                           jo.get("liner", ""), jo.get("side", "")))
        for k, pair in enumerate(r.lst(o["copies"], "mesh, copies")):
            if isinstance(pair, list) and len(pair) == 2 and isinstance(pair[1], list):
                copies[pair[0]] = tuple(pair[1])
            else:
                r.add("type", f"mesh, copies, {k}", "is not [node, [copies]]")
    liners = {}
    for k, pair in enumerate(r.lst(o["liners"], "mesh, liners") if "liners" in o else ()):
        if isinstance(pair, list) and len(pair) == 2 and isinstance(pair[1], list):
            liners[pair[0]] = tuple(pair[1])
        else:
            r.add("type", f"mesh, liners, {k}", "is not [line, [nodes]]")
    return md.StoredMesh(nodes, elements, tuple(r.lst(o["element_region"], "mesh, element_region")),
                         tuple(boundaries), o["notes"], tuple(r.lst(o["warnings"], "mesh, warnings")),
                         o["source"], tuple(joints), copies, liners)


def loads(text: str) -> md.Model:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as err:
        raise FileFormatError([Problem("format", "file", f"is not JSON: {err}")]) from None
    return from_dict(data)


def read(path) -> md.Model:
    return loads(Path(path).read_bytes().decode("utf-8"))
