# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The menus, in the order of the work (spec 006, RF-13; D4).

``MENUS`` is the menu bar: each menu's English title (shown through
``tr()``) and its entries, action keys of the window's registry, ``"-"``
for a separator. The order is the reference program's and the engineer's:
File, Edit, View, Analysis, Boundaries, Mesh, Loading, Displacements,
Support, Groundwater, Dynamic, Thermal, Statistics, Properties, Tools, Window, Help.
The Groundwater menu has its entries since spec 010 (T11); Dynamic, since
spec 028 (T13, D23).

``FUTURE`` are the menus whose content comes in a later phase (D4): they are
there, in their place, with ONE entry that is disabled and says when it
comes, so the order is the one an engineer knows and nothing is promised
that is not there.

``SOON`` are entries of this phase's menus whose content comes later (Tools
has the agent bridge, T34, and its drawing tools still to come), disabled
and saying when.

``PENDING`` are the menus of this phase still without their entries, each
with the task that fills it: the list only gets shorter (a test holds it).

Author: Samuel Sáez López
"""
from __future__ import annotations

ORDER = ("File", "Edit", "View", "Analysis", "Boundaries", "Mesh", "Loading", "Displacements",
         "Support", "Groundwater", "Dynamic", "Thermal", "Statistics", "Properties", "Tools",
         "Window", "Help")

#: menu -> (the key of its disabled entry, its text, why: when it comes); none since spec
#: 027 filled Statistics
FUTURE: dict = {}

#: entries of this phase's menus whose content comes later: disabled, saying when; none
#: since spec 037 (D16, D17) gave Tools its measure and its annotations
SOON: dict = {}

#: menu -> the task of spec 006 that gives it its entries
PENDING: dict = {}

#: where File > Open Recent goes (a submenu filled when it opens)
RECENT = "@recent"
#: where Window > Open Windows goes (a submenu filled when it opens; spec 037, D8)
WINDOWS = "@windows"

MENUS = {
    "File": ("new", "new_window", "open", RECENT, "-", "save", "save_as", "-", "import_slip2d",
             "import_dxf", "-", "export_image", "-", "prefs", "-", "exit"),
    "Edit": ("undo", "redo", "-", "select_all", "selection_filter", "delete_selected", "-",
             "copy_image"),
    "Mesh": ("mesh_setup", "-", "segment_divisions", "-", "mesh_discretize", "mesh_generate",
             "-", "mesh_reset"),
    "Loading": ("field_stress", "-", "add_distributed", "add_point", "delete_load", "-",
                "stage_factors", "relaxation", "-", "seismic"),
    "Displacements": ("restrain_x", "restrain_y", "restrain_xy", "release", "-", "impose",
                      "add_spring", "-", "default_restraint", "delete_condition"),
    "Properties": ("define_materials", "assign", "-", "joint_properties", "joints", "-",
                   "structural_interfaces", "piles"),
    "Support": ("liner_properties", "add_liner", "liners", "liner_hinge", "delete_liner", "-",
                "bolt_properties", "add_bolt", "add_bolt_pattern", "bolts", "ungroup_bolts",
                "delete_bolt"),
    "Analysis": ("project_settings", "solver_settings", "-", "ssr_settings", "ssr_area_search",
                 "ssr_area_exclusion", "ssr_area_move", "ssr_area_delete", "-", "stages_table",
                 "stage_insert",
                 "stage_rename", "stage_delete", "stage_summary", "-",
                 "check_model", "compute", "interpret", "report", "-", "laboratory_test",
                 "joint_shear_test"),
    "View": ("zoom_all", "zoom_in", "zoom_out", "zoom_window", "pan", "limits", "-",
             "previous_stage", "next_stage", "-", "show_grid", "show_mesh", "show_ruler", "-",
             "display_options", "show_toolbar"),
    "Boundaries": ("add_excavation", "add_external", "external_around", "add_material", "add_stage", "add_circle",
                   "-", "draw_arc", "coords_table", "finish_boundary",
                   "whole_boundary", "-", "move_vertex",
                   "insert_vertex", "delete_vertex", "delete_boundary", "-", "move_boundary",
                   "copy_boundary", "rotate_boundary", "scale_boundary", "-",
                   "move_by_points", "copy_by_points", "rotate_by_points", "scale_by_points",
                   "-", "convert_boundary", "edit_coordinates", "-", "add_joint",
                   "joint_networks", "delete_joint", "-", "add_interface", "add_pile", "-",
                   "infinite_boundary", "-", "add_tension_crack", "tension_crack_water"),
    "Window": ("window_main", "window_compute", "interpret", "-", WINDOWS),
    "Tools": ("measure", "-", "add_text", "add_arrow", "add_line", "add_dimension",
              "add_material_table", "edit_annotation", "delete_annotation", "-",
              "agent_bridge"),
    # the dynamic analysis (spec 028, T13, D23); its histories are in Interpret > Dynamic
    "Dynamic": ("dynamic_settings", "dynamic_stages", "-", "time_functions", "dynamic_loads",
                "dynamic_boundaries", "-", "history_points", "-", "natural_frequencies"),
    # the heat (spec 029, T8, D22); its results are in Interpret > Heat
    "Thermal": ("thermal_settings", "thermal_property", "temperature_grids", "-",
                "thermal_condition", "thermal_conditions", "delete_thermal_condition", "climates",
                "-", "thermal_functions",
                "thermal_points", "-", "heat_section_add", "heat_sections", "-", "thermal_run"),
    # the probabilistic analysis (spec 027, T8); its results are in Interpret > Statistics
    "Statistics": ("statistics_settings", "random_variables"),
    "Groundwater": ("water_table_add", "piezo_add", "water_move_vertex", "water_delete", "-",
                    "hydraulic", "water_settings", "water_grid", "-",
                    "hydraulic_property", "flow_condition", "flow_conditions",
                    "delete_flow_condition", "flow_settings", "stage_times", "-",
                    "discharge_add",
                    "discharge_sections", "-", "flow_run", "-", "drainage"),
    "Help": ("help", "tutorials", "validation_cases", "-", "check_updates", "-", "about"),
    **{menu: (key,) for menu, (key, _t, _w) in FUTURE.items()},
}


#: The keys of the window of the model (spec 037, D6, decided by the owner on
#: 2026-12-15: «Sí, así»): OGR Slip2D's wherever the action is the same (spec
#: 006 and the interface guide, §1), but F9 (Compute) and F10 (Interpret),
#: which the help and the tutorials teach and which stay; Slip2D's keys of
#: those two are added (Ctrl+T, Ctrl+I). The actions this program has and
#: Slip2D has not take keys Slip2D does not use. The first key of each is the
#: one the menu shows. A test holds the window to this table.
SHORTCUTS = {
    # the same as Slip2D
    "new": ("Ctrl+N",), "open": ("Ctrl+O",), "save": ("Ctrl+S",),
    "save_as": ("Ctrl+Shift+S",), "exit": ("Ctrl+Q",), "undo": ("Ctrl+Z",),
    "redo": ("Ctrl+Y",), "zoom_all": ("F2",), "zoom_in": ("F5",), "zoom_out": ("F4",),
    "show_grid": ("F7",), "help": ("F1",), "project_settings": ("Ctrl+J",),
    "add_external": ("Ctrl+1",), "add_material": ("Ctrl+2",), "water_table_add": ("Ctrl+3",),
    "piezo_add": ("Ctrl+5",), "add_tension_crack": ("Ctrl+6",),
    # the two that stay, with Slip2D's as a second key
    "compute": ("F9", "Ctrl+T"), "interpret": ("F10",), "report": ("F11", "Ctrl+I"),
    # this program's own, on keys Slip2D does not use
    "add_excavation": ("Ctrl+E",), "add_stage": ("Ctrl+Shift+E",),
    "add_joint": ("Ctrl+Shift+J",), "assign": ("Ctrl+Shift+A",),
    "mesh_setup": ("Ctrl+U",), "mesh_generate": ("Ctrl+M",), "add_liner": ("Ctrl+L",),
    "add_bolt": ("Ctrl+B",), "new_window": ("Ctrl+Shift+N",),
    # the selection (spec 037, D9): Slip2D's filter key, and the usual Select All
    "selection_filter": ("Ctrl+F",), "select_all": ("Ctrl+A",),
    # the stages, as the pages of a document (spec 037, D16)
    "previous_stage": ("PgUp",), "next_stage": ("PgDown",),
    # while drawing
    "draw_arc": ("A",), "coords_table": ("T",),
}
#: the key of the general snap (SNAP of the status bar): Slip2D's F9 is Compute here
SNAP_KEY = "Ctrl+F9"
