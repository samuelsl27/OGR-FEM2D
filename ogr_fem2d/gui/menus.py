# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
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

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

ORDER = ("File", "Edit", "View", "Analysis", "Boundaries", "Mesh", "Loading", "Displacements",
         "Support", "Groundwater", "Dynamic", "Thermal", "Statistics", "Properties", "Tools",
         "Window", "Help")

#: menu -> (the key of its disabled entry, its text, why: when it comes); none since spec
#: 027 filled Statistics
FUTURE: dict = {}

#: entries of this phase's menus whose content comes later: disabled, saying when
SOON = {"soon_tools": ("Drawing tools and annotations",
                       "Annotations and measuring tools come in a later spec.")}

#: menu -> the task of spec 006 that gives it its entries
PENDING: dict = {}

#: where File > Open Recent goes (a submenu filled when it opens)
RECENT = "@recent"

MENUS = {
    "File": ("new", "open", RECENT, "-", "save", "save_as", "-", "import_slip2d",
             "import_dxf", "-", "export_image", "-", "prefs", "-", "exit"),
    "Edit": ("undo", "redo", "-", "copy_image"),
    "Mesh": ("mesh_setup", "-", "segment_divisions", "-", "mesh_discretize", "mesh_generate",
             "-", "mesh_reset"),
    "Loading": ("field_stress", "-", "add_distributed", "add_point", "delete_load", "-",
                "stage_factors", "relaxation", "-", "seismic"),
    "Displacements": ("restrain_x", "restrain_y", "restrain_xy", "release", "-", "impose",
                      "-", "default_restraint", "delete_condition"),
    "Properties": ("define_materials", "assign", "-", "joint_properties", "joints", "-",
                   "structural_interfaces", "piles"),
    "Support": ("liner_properties", "add_liner", "liners", "liner_hinge", "delete_liner", "-",
                "bolt_properties", "add_bolt", "add_bolt_pattern", "bolts", "ungroup_bolts",
                "delete_bolt"),
    "Analysis": ("project_settings", "solver_settings", "-", "ssr_settings", "ssr_area_search",
                 "ssr_area_exclusion", "ssr_area_move", "ssr_area_delete", "-", "stage_insert",
                 "stage_rename", "stage_delete", "stage_summary", "-",
                 "compute", "interpret", "report", "-", "laboratory_test"),
    "View": ("zoom_all", "zoom_in", "zoom_out", "-", "show_grid", "show_mesh", "show_ruler",
             "-", "show_toolbar"),
    "Boundaries": ("add_excavation", "add_external", "add_material", "add_stage", "add_circle",
                   "-", "draw_arc", "coords_table", "finish_boundary", "-", "move_vertex",
                   "insert_vertex", "delete_vertex", "delete_boundary", "-", "add_joint",
                   "joint_networks", "delete_joint", "-", "add_interface", "add_pile", "-",
                   "infinite_boundary", "-", "add_tension_crack", "tension_crack_water"),
    "Window": ("window_main", "window_compute", "interpret"),
    "Tools": ("agent_bridge", "-", "soon_tools"),
    # the dynamic analysis (spec 028, T13, D23); its histories are in Interpret > Dynamic
    "Dynamic": ("dynamic_settings", "dynamic_stages", "-", "time_functions", "dynamic_loads",
                "dynamic_boundaries", "-", "history_points", "-", "natural_frequencies"),
    # the heat (spec 029, T8, D22); its results are in Interpret > Heat
    "Thermal": ("thermal_settings", "thermal_property", "-", "thermal_condition",
                "thermal_conditions", "delete_thermal_condition", "-", "thermal_functions",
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
