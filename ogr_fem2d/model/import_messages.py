# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The lines of the report of a conversion (``import_slip2d``, ``import_dxf``),
each with a stable code (spec 006, decided on 2026-11-25; rule 2).

The pattern of ``api/messages.py``: a line IS its English sentence
(``ogr_core.messages.coded``), so the operations, the command line and an
agent read it as before, and it also carries its code and values, so that
the window says it in the reader's language. The operations' catalogue
(``api.messages.FEM_MESSAGES``) includes this one.

Author: Samuel Sáez López
"""
from __future__ import annotations

from ogr_core.messages import MessageSpec, as_nested, coded


def _spec(code: str, english: str, **kw) -> MessageSpec:
    return MessageSpec(code, english, **kw)


_ENTRIES = [
    # OGR Slip2D
    _spec("fem.import.load_off_external",
          "distributed load {name}: its ends are not on the external boundary"),
    _spec("fem.import.vertex_for_load",
          "a vertex inserted in the external boundary at {point}, an end of the distributed "
          "load {name}"),
    _spec("fem.import.point_off_external",
          "line load {name}: its point is not on the external boundary"),
    _spec("fem.import.vertex_for_point",
          "a vertex inserted in the external boundary at {point}, the point of the line load "
          "{name}"),
    _spec("fem.import.region_no_material", "a region with no material in Slip2D"),
    _spec("fem.import.region_inherited",
          "the region with material {material} at {point} had no assignment of its own in "
          "Slip2D (inherited, or Slip2D's first material)"),
    _spec("fem.import.normal_flipped",
          "distributed load {name}: Slip2D's normal pointed out of the ground; brought with the "
          "sign changed (D6)"),
    _spec("fem.import.angle_reversed",
          "distributed load {name}: runs the other way round the external boundary; its angle "
          "to the boundary + 180 degrees"),
    _spec("fem.import.point_at_corner",
          "line load {name}: {orientation} at a corner of the boundary, where the boundary has "
          "no one direction"),
    _spec("fem.import.point_turned",
          "line load {name}: {orientation} turned into an angle of {angle} degrees from the "
          "horizontal"),
    _spec("fem.import.default_conditions",
          "conditions: the sides and the bottom of the external boundary fixed in x and y, the "
          "surface free (as the reference program)"),
    _spec("fem.import.default_materials",
          "materials: E and nu not given; the model is not translated to the engine until they "
          "are (D16)"),
    _spec("fem.import.default_field",
          "field stress: none (constant, zero); the gravitational field under the real ground "
          "surface is Loading > Field Stress (spec 010)"),
    _spec("fem.import.default_stage_mesh",
          "one stage; the mesh settings by default (graded, six-node triangles, B = sqrt 2), "
          "boundary_nodes to be given"),
    _spec("fem.import.brought_boundaries",
          "{count} boundaries (1 external, {materials} material)"),
    _spec("fem.import.brought_materials", "{count} materials (name, colour, unit weight)",
          one="1 material (name, colour, unit weight)", count="count"),
    _spec("fem.import.brought_regions", "{count} regions with their material",
          one="1 region with its material", count="count"),
    _spec("fem.import.brought_loads", "{count} loads", one="1 load", count="count"),
    # the water (spec 010, T9)
    _spec("fem.import.water_surfaces", "{count} water tables and piezometric lines",
          one="1 water table or piezometric line", count="count"),
    _spec("fem.import.water_reversed",
          "the water surface {surface}: its vertices turned round (x growing)"),
    _spec("fem.import.water_surface_bad",
          "the water surface {surface}: its x goes back, more than one level over an x"),
    _spec("fem.import.grid", "the grid of pressures ({kind}, {count} points)"),
    _spec("fem.import.grid_unused",
          "the grid of pressures, which its groundwater method ({method}) does not read"),
    _spec("fem.import.suction",
          "the suction of the grid: here u >= 0 (spec 010, D10)"),
    _spec("fem.import.fea_conditions",
          "the conditions of its finite-element groundwater: they go by the nodes of its own "
          "mesh (spec 017, D14); give them again on the boundaries (Groundwater > Flow "
          "Conditions)"),
    _spec("fem.import.hydraulic",
          "the hydraulic properties of the materials: Ks, K2/K1, the angle of K1 and the "
          "function k(psi) (spec 017, D14), and the retention and mv = Ss / gamma_w its file "
          "has (spec 018, D16)"),
    _spec("fem.import.fem_no_hydraulic",
          "material {material}: its finite-element pore pressure, without a hydraulic "
          "property: it comes without water"),
    _spec("fem.import.k_psi_simple",
          "material {material}: its function k(psi) Simple has no published source: it comes "
          "constant (spec 017, D4)"),
    _spec("fem.import.excess", "the excess pore pressure (B-bar)"),
    _spec("fem.import.drawdown", "the rapid drawdown"),
    _spec("fem.import.transient",
          "the transient groundwater: its stages and their conditions go by the nodes of its "
          "own mesh; give the times of the stages and the conditions again (spec 018, D16)"),
    _spec("fem.import.pore_fem",
          "material {material}: its pore pressure method is not one this program knows: it "
          "comes without water"),
    _spec("fem.import.no_surface",
          "material {material}: no water surface of its kind: it comes without water"),
    _spec("fem.import.surface_resolved",
          "material {material}: it named no water surface; it takes {surface}, the first of its "
          "kind, as the core resolves it, now written (spec 010, D11)"),
    _spec("fem.import.phi_b", "material {material}: the unsaturated strength (phi_b)"),
    _spec("fem.import.undrained", "material {material}: the undrained behaviour"),
    _spec("fem.import.water_of_materials",
          "the water of the materials: method, Hu, ru, constant u, grid switch, saturated "
          "weight; gamma_w and Hu of the model"),
    _spec("fem.import.strength_brought",
          "material {material}: its {criterion} strength, as the {law} law (spec 008, RF-15)"),
    _spec("fem.import.discrete_by_elevation",
          "material {material}: the points of its discrete function, as a table of c by elevation: "
          "those at the same elevation, by their mean, as its own interpolation does (spec 042, D32)"),
    _spec("fem.import.strength_not_brought",
          "material {material}: its strength ({criterion}) has no law here: it comes elastic"),
    _spec("fem.import.strength_defaults",
          "material {material}: dilatancy 0 and no tension cut-off (spec 008, D4), as Slip2D"),
    _spec("fem.import.boundaries_of_type", "{count} boundaries of type {kind}",
          one="1 boundary of type {kind}", count="count"),
    _spec("fem.import.supports", "{count} supports", one="1 support", count="count"),
    _spec("fem.import.water", "the seepage mesh and its results"),
    _spec("fem.import.analysis_settings",
          "the analysis settings: methods, searches, statistics"),
    # spec 020 (D20)
    _spec("fem.import.seismic",
          "the seismic coefficients, in the stage: kh {kh} (x to the right), kv {kv} (up) "
          "(spec 020, D5)"),
    _spec("fem.import.seismic_excess",
          "the excess pore pressure of the seismic load (limit equilibrium)"),
    _spec("fem.import.seismic_records", "{count} seismic records", one="1 seismic record",
          count="count"),
    _spec("fem.import.crack", "the tension crack {name}, its water {water} (spec 020, D2, D3)"),
    _spec("fem.import.crack_water_surface",
          "the water of the tension crack by {mode}: it comes dry (spec 020, D21)"),
    _spec("fem.import.crack_not_monotonic",
          "the tension crack {name}: its x goes back, and a crack here has one bottom in "
          "every vertical (spec 020, D2)"),
    # DXF
    _spec("fem.import.dxf_layer",
          "layer {layer} ({count} entities): not one of the four kinds of boundary",
          one="layer {layer} (1 entity): not one of the four kinds of boundary", count="count"),
    _spec("fem.import.dxf_spline",
          "layer {layer}: {count} SPLINE came as straight pieces (the core's reader flattens "
          "them; the mid-side nodes will be on the chords)"),
    _spec("fem.import.dxf_skipped", "{count} {key}: {reason}; not read"),
    _spec("fem.import.dxf_reason.plane",
          "not in the plane of the drawing (its extrusion leans away from Z)"),
    _spec("fem.import.dxf_reason.unreadable", "could not be read (a malformed entity)"),
    _spec("fem.import.dxf_reason.degenerate", "fewer than two distinct points"),
    _spec("fem.import.dxf_reason.type", "the core's reader does not read this type"),
    _spec("fem.import.dxf_brought",
          "{count} boundaries: {kinds}; {arcs} pieces of arc",
          one="1 boundary: {kinds}; {arcs} pieces of arc", count="count"),
    _spec("fem.import.dxf_count.external", "{count} external"),
    _spec("fem.import.dxf_count.material", "{count} material"),
    _spec("fem.import.dxf_count.excavation", "{count} excavation",
          one="1 excavation", count="count"),
    _spec("fem.import.dxf_count.stage", "{count} stage"),
    # the orientations of a line load of Slip2D, as its values name them
    _spec("fem.import.orientation.normal_to_boundary", "normal to the boundary"),
    _spec("fem.import.orientation.vertical", "vertical"),
    _spec("fem.import.orientation.horizontal", "horizontal"),
    _spec("fem.import.orientation.angle_from_horizontal", "at an angle from the horizontal"),
    _spec("fem.import.orientation.angle_to_boundary", "at an angle to the boundary"),
    _spec("fem.import.dxf_defaults",
          "materials, assignments, stages, conditions and loads: none, the user's to give"),
]

IMPORT_MESSAGES = {e.code: e for e in _ENTRIES}


def say(code: str, **args):
    """The line ``code`` of :data:`IMPORT_MESSAGES` with ``args``."""
    return coded(IMPORT_MESSAGES, code, **args)


def part(code: str, **args) -> dict:
    """The line ``code`` as the value of another line's field."""
    return as_nested(say(code, **args))
