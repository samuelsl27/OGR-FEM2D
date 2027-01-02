# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The messages of the operations of OGR FEM2D, each with a stable code (spec
006, RF-7; rule 2).

The pattern of the core's ``ogr_core.api.messages``: a sentence an
operation writes is an entry here, rendered with ``ogr_core.messages.coded``.
It IS the English sentence, and it also carries its code and values, so the
interface says it in the reader's language (``ogr_core.messages.render``
with this catalogue and the core's ``API_MESSAGES``).

The problems of a model (``model.problems``: a rule, where, and an English
message) travel inside ``fem.model.invalid`` as a list in the error's
details, each with its rule: the rule is the stable key the interface
translates by (spec 006, part C).

Author: Samuel Sáez López
"""
from __future__ import annotations

from ogr_core.messages import MessageSpec, as_nested, coded

from ..model.import_messages import IMPORT_MESSAGES
from ..model.report_messages import REPORT_MESSAGES


def _spec(code: str, english: str, group_by=(), **kw) -> MessageSpec:
    return MessageSpec(code, english, group_by=tuple(group_by), **kw)


_ENTRIES = [
    _spec("fem.model.invalid", "The model refuses it ({count} problems): {first}",
          one="The model refuses it: {first}", count="count"),
    _spec("fem.model.invalid.hint",
          "Every problem, with its rule and where, is in the details."),
    _spec("fem.file.invalid", "The file cannot be read ({count} problems): {first}",
          one="The file cannot be read: {first}", count="count"),
    _spec("fem.file.kind",
          "{name}: OGR FEM2D opens .ogrfem2d, .ogr (OGR Slip2D) and .dxf files."),
    _spec("fem.save.kind", "{name}: a model is saved as .ogrfem2d."),
    _spec("fem.save.no_path", "Model {model} has no file yet."),
    _spec("fem.save.no_path.hint", "Give the path to save it to."),
    _spec("fem.close.unsaved", "Model {model} has unsaved changes."),
    _spec("fem.close.unsaved.hint",
          "Save it (project_save), or close it with discard_changes=true."),
    _spec("fem.history.action", "history action"),
    _spec("fem.history.steps", "steps must be between 1 and 200."),
    _spec("fem.argument.text", "{where} must be text."),
    _spec("fem.argument.of", "argument of {op}"),
    _spec("fem.span.both", "A stretch of a boundary needs both its start and its end, or neither "
                           "(all of it)."),
    _spec("fem.where.one", "Give a stretch of a boundary (boundary, start, end) or a vertex, "
                           "one of the two."),
    _spec("fem.arcs.shape", "arcs[{index}] must be {{\"segment\": k, \"centre\": [x, y]}}."),
    _spec("fem.variations.shape",
          "variations is a list of {{\"parameter\", \"reference\", \"datum\", \"rate\", "
          "\"cutoff\", \"table\"}}, the table a list of rows [elevation, value]."),
    _spec("fem.families.shape",
          "{what} is a list of {{\"inclination\", \"property\"}}: degrees from x to the trace "
          "of the planes, anticlockwise, and the id of a joint property."),
    _spec("fem.sh_table.shape",
          "sh_table is a list of rows [kappa, phi, c] of numbers (phi in degrees, c in kPa)."),
    _spec("fem.circle.one", "Give the radius or a point the circle goes through, one of the two."),
    _spec("fem.boundary.together", "Give the id of a boundary; a list of them only for {ops}."),
    _spec("fem.vertices.few", "Give the vertices of the boundary: a list of two points or more."),
    _spec("fem.stage.index", "There is no place {index} for a stage: there are {count} stages, "
                             "from 0 to {count}."),
    _spec("fem.stage.edit", "{where} must be {{\"insert\": index}} or {{\"delete\": index}}."),
    _spec("fem.stage.values", "{where} must be an object with some of name, time, consolidation, "
                              "dynamic, initial_excess."),
    _spec("fem.stage.rows", "stages_values has {given} entries, and the table has {count} stages: "
                            "give one for each."),
    _spec("fem.strata.shape", "strata[{index}] must be {{\"bottom\", \"unit_weight\", \"k\", \"kz\"}}."),
    _spec("fem.load.point_vertex", "A point load is at a vertex: give vertex, not boundary."),
    _spec("fem.load.distributed_span", "A distributed load is on a stretch of a boundary: give "
                                       "boundary (and start, end), not vertex."),
    _spec("fem.mesh.clear_and_set", "{name} is both given and cleared."),
    _spec("fem.mesh.not_a_mesh_job", "Job {job} is not one of meshing."),
    _spec("fem.mesh.job_not_done", "Job {job} has not made its mesh: it is {state}."),
    _spec("fem.mesh.model_changed", "Model {model} changed while it was being meshed."),
    _spec("fem.mesh.model_changed.hint", "Mesh it again (mesh_generate)."),
    _spec("fem.windows.shape", "windows[{index}] must be {{\"polygon\": [[x, y], ...], \"size\": h}}."),
    _spec("fem.solver.automatic", "automatic must be {{\"desired_iterations\", \"first\", "
                                  "\"largest\", \"smallest\"}}."),
    _spec("fem.ssr.stage_twice", "Give the stage or last_stage, not both."),
    _spec("fem.dynamic.record",
          "{name} cannot be read as a record: {what}."),
    _spec("fem.dynamic.history_where",
          "Give one point (at), or a line of them (start, end and n)."),
    _spec("fem.dynamic.modes",
          "Ask for at least one frequency."),
    _spec("fem.dynamic.no_results",
          "The results have no dynamic stage."),
    _spec("fem.dynamic.no_results.hint",
          "Make a stage dynamic (stage_dynamic), add history points and calculate."),
    _spec("fem.dynamic.not_on_liner",
          "N, V and M are kept at the history points on a liner, and this one is on none that is "
          "installed in a dynamic stage."),
    _spec("fem.dynamic.not_on_liner.hint",
          "Add a history point on the liner and calculate again."),
    _spec("fem.statistics.correlated_twice", "Give correlated_with or uncorrelated, not both."),
    _spec("fem.statistics.none", "The results have no statistics to give: {what}."),
    _spec("fem.statistics.at_needs_xy", "A statistic at a point needs its x and y."),
    _spec("fem.results.sample_or_trial", "Give a sample or a trial, not both."),
    _spec("fem.statistics.line_needs_points", "A curve of error along a line needs its points_xy."),
    _spec("fem.results.no_samples_kept",
          "These results keep no sample: Statistics > Probabilistic Settings, «Keep every "
          "sample», then Compute."),
    _spec("fem.statistics.none.hint",
          "Statistics > Probabilistic Settings: activate the analysis, give its random "
          "variables (Statistics > Random Variables) and compute."),
    _spec("fem.water.hu_twice", "Give hu or clear it, not both."),
    _spec("fem.flow.clear_alone", "Clear the hydraulic property alone, without values."),
    _spec("fem.flow.value", "A condition {kind} needs its value."),
    _spec("fem.flow.no_value", "A condition {kind} has no value."),
    _spec("fem.flow.switches_twice", "Give max_switches or core_switches, not both."),
    _spec("fem.flow.section_vertices", "A new discharge section needs its vertices."),
    _spec("fem.annotation.needs", "A new annotation needs its kind and its points."),
    _spec("fem.flow.no_flow", "Stage {stage} has no flow: no material takes its pore pressure "
                              "from it."),
    _spec("fem.flow.lines", "Give points_xy or count, one of the two."),
    _spec("fem.flow.at_only", "A quantity of the flow is asked at a point (kind at, with x and "
                              "y): flow_section and flow_lines ask the rest."),
    _spec("fem.flow.refused", "The flow cannot be solved: {what}"),
    _spec("fem.water.grid_points", "The points of the grid are [[x, y, value], ...]."),
    _spec("fem.water.surfaces",
          "Give surface (one for every stage) or surfaces (a list, one per stage), not both."),
    _spec("fem.water.materials", "materials is a list of the ids of the materials that take "
                                 "the water surface."),
    _spec("fem.run.no_file", "Model {model} has no file: the results are written beside it."),
    _spec("fem.run.no_file.hint", "Save it first (project_save)."),
    _spec("fem.run.unsaved", "Model {model} has changes that are not in its file."),
    _spec("fem.run.unsaved.hint", "Save it first (project_save): the results carry the file's "
                                  "fingerprint, and would be stale at once."),
    _spec("fem.results.not_valid", "The results are {status} ({message})."),
    _spec("fem.results.at_needs_xy", "A value at a point needs x and y."),
    _spec("fem.results.stage_or_trial", "Give the stage or the trial, not both."),
    _spec("fem.results.no_ssr", "These results have no strength reduction: activate it "
                                "(ssr_configure) and calculate again."),
    _spec("fem.results.trial_failed", "Trial {trial} (F = {factor}) did not converge: it has "
                                      "no fields, only its row (results_open)."),
    _spec("fem.results.not_valid.hint", "Calculate the model again (analysis_run), or read them as "
                                        "they are with allow_invalid=true: every answer then says "
                                        "their state."),
    _spec("fem.field.refused", "The field cannot be drawn so: {what}"),
    _spec("fem.yielded.none",
          "These results have no mode of failure (they are of before v0.0.20): calculate again"),
    _spec("fem.argument.hinges", "hinges: a list of points [x, y]"),
    _spec("fem.argument.components",
          "components: a list of objects, each with E, nu, thickness or area and inertia, "
          "and optionally tension, compression and unit_weight"),
    _spec("fem.query.refused", "The query cannot be made so: {what}"),
    _spec("fem.bridge.busy",
          "A calculation is running in the window ({job}): {op} would change the model it "
          "calculates."),
    _spec("fem.bridge.busy.hint",
          "Wait for it to end (job_get, job_id={job}), or stop it (job_cancel)."),
    _spec("fem.report.sections_no_path", "The sections of the report are not written to a file: "
          "ask for text or html."),
    # -- the names of the undo steps (the Edit menu, project_history) -------
    _spec("fem.step.project_settings", "Project settings"),
    _spec("fem.step.boundary_add", "Add boundary"),
    _spec("fem.step.boundary_edit", "Edit boundary ({op})"),
    _spec("fem.step.material_set", "Material"),
    _spec("fem.step.material_delete", "Delete material"),
    _spec("fem.step.material_duplicate", "Duplicate material"),
    _spec("fem.step.ubiquitous_set", "Ubiquitous joints"),
    _spec("fem.step.material_assign", "Assign material"),
    _spec("fem.step.region_excavate", "Excavate"),
    _spec("fem.step.region_release", "Excavation relaxation"),
    _spec("fem.step.stage_add", "Add stage"),
    _spec("fem.step.stage_delete", "Delete stage"),
    _spec("fem.step.stage_rename", "Rename stage"),
    _spec("fem.step.stage_table", "Table of stages"),
    _spec("fem.step.stage_time", "Time of a stage"),
    _spec("fem.step.stage_consolidation", "Consolidation of a stage"),
    _spec("fem.step.stage_seismic", "Seismic coefficients of a stage"),
    _spec("fem.step.tension_crack_set", "Water of a tension crack"),
    _spec("fem.step.drainage_set", "Drainage of a material"),
    _spec("fem.step.field_set", "Field stress"),
    _spec("fem.step.condition_set", "Condition"),
    _spec("fem.step.condition_delete", "Delete condition"),
    _spec("fem.step.condition_stage", "Condition in a stage"),
    _spec("fem.step.condition_default", "Default condition of the external boundary"),
    _spec("fem.step.load_set", "Load"),
    _spec("fem.step.load_delete", "Delete load"),
    _spec("fem.step.load_stage", "Load in a stage"),
    _spec("fem.step.mesh_settings", "Mesh settings"),
    _spec("fem.step.mesh_generate", "Mesh"),
    _spec("fem.step.mesh_reset", "Remove mesh"),
    _spec("fem.step.analysis_configure", "Calculation settings"),
    _spec("fem.step.ssr_configure", "Strength reduction"),
    _spec("fem.step.ssr_area_set", "Strength reduction area"),
    _spec("fem.step.ssr_area_delete", "Delete strength reduction area"),
    _spec("fem.step.statistics_configure", "Probabilistic analysis"),
    _spec("fem.step.dynamic_settings", "Dynamic settings"),
    _spec("fem.step.stage_dynamic", "Dynamic stage"),
    _spec("fem.step.time_function_set", "Time function"),
    _spec("fem.step.time_function_import", "Import record"),
    _spec("fem.step.time_function_delete", "Delete time function"),
    _spec("fem.step.dynamic_load_set", "Dynamic load"),
    _spec("fem.step.dynamic_load_delete", "Delete dynamic load"),
    _spec("fem.step.dynamic_boundary_set", "Dynamic boundary"),
    _spec("fem.step.dynamic_boundary_delete", "Delete dynamic boundary"),
    _spec("fem.step.history_point_add", "History points"),
    _spec("fem.step.history_point_delete", "Delete history point"),
    _spec("fem.step.thermal_settings", "Thermal settings"),
    _spec("fem.step.thermal_property_set", "Thermal property"),
    _spec("fem.step.thermal_condition_set", "Thermal condition"),
    _spec("fem.step.thermal_condition_delete", "Delete thermal condition"),
    _spec("fem.step.heat_section_set", "Heat transfer section"),
    _spec("fem.step.heat_section_delete", "Delete heat transfer section"),
    _spec("fem.step.temperature_grid_set", "Temperature grid"),
    _spec("fem.step.temperature_grid_delete", "Delete temperature grid"),
    _spec("fem.step.climate_set", "Climate"),
    _spec("fem.step.climate_delete", "Delete climate"),
    _spec("fem.thermal.grid_points", "points_xyt is a list of [x, y, T]."),
    _spec("fem.thermal.no_heat", "Stage {stage} has no heat: the thermal analysis is not "
                                 "enabled, or the stage was not solved."),
    _spec("fem.thermal.refused", "The heat cannot be solved: {what}"),
    _spec("fem.thermal.disabled", "The thermal analysis is not enabled (thermal_settings, "
                                  "enabled=true)."),
    _spec("fem.thermal.values", "values is {{stage id: value}}."),
    _spec("fem.thermal.freezing", "freezing is an object of the water that freezes (an empty one removes it)."),
    _spec("fem.thermal.at_only", "A quantity of the heat is asked at a point (kind at, with x "
                                 "and y) or along a polyline (kind line, with points_xy)."),
    _spec("fem.step.random_variable_set", "Random variable"),
    _spec("fem.step.random_variable_delete", "Delete random variable"),
    _spec("fem.step.water_surface_set", "Water surface"),
    _spec("fem.step.water_surface_delete", "Delete water surface"),
    _spec("fem.step.hydraulic_set", "Water of a material"),
    _spec("fem.step.hydraulic_stage", "Water of a material in a stage"),
    _spec("fem.step.water_settings", "Water settings"),
    _spec("fem.step.water_grid_set", "Grid of pressures"),
    _spec("fem.step.water_grid_delete", "Delete grid of pressures"),
    _spec("fem.step.hydraulic_property", "Hydraulic property of a material"),
    _spec("fem.step.flow_condition_set", "Flow condition"),
    _spec("fem.step.flow_condition_delete", "Delete flow condition"),
    _spec("fem.step.flow_condition_stage", "Flow condition in a stage"),
    _spec("fem.step.flow_settings", "Flow settings"),
    _spec("fem.step.discharge_section_set", "Discharge section"),
    _spec("fem.step.discharge_section_delete", "Delete discharge section"),
    _spec("fem.step.annotation_set", "Annotation"),
    _spec("fem.step.annotation_delete", "Delete annotation"),
    _spec("fem.step.liner_property_set", "Liner property"),
    _spec("fem.step.liner_property_delete", "Delete liner property"),
    _spec("fem.step.liner_add", "Add liner"),
    _spec("fem.step.liner_edit", "Liner"),
    _spec("fem.step.liner_delete", "Delete liner"),
    _spec("fem.step.bolt_property_set", "Bolt property"),
    _spec("fem.step.bolt_property_delete", "Delete bolt property"),
    _spec("fem.step.bolt_add", "Add bolt"),
    _spec("fem.step.bolt_pattern_add", "Add bolt pattern"),
    _spec("fem.step.bolt_edit", "Bolt"),
    _spec("fem.step.bolt_delete", "Delete bolt"),
    _spec("fem.step.bolt_ungroup", "Ungroup bolts"),
    _spec("fem.step.joint_property_set", "Joint property"),
    _spec("fem.step.joint_property_delete", "Delete joint property"),
    _spec("fem.step.joint_add", "Add joint"),
    _spec("fem.step.joint_edit", "Joint"),
    _spec("fem.step.joint_delete", "Delete joint"),
    _spec("fem.step.joint_network_add", "Add joint network"),
    _spec("fem.step.joint_network_edit", "Joint network"),
    _spec("fem.step.joint_network_delete", "Delete joint network"),
    _spec("fem.step.joint_ungroup", "Ungroup joints"),
    _spec("fem.step.interface_add", "Add structural interface"),
    _spec("fem.step.interface_edit", "Structural interface"),
    _spec("fem.step.interface_delete", "Delete structural interface"),
    _spec("fem.step.pile_add", "Add pile"),
    _spec("fem.step.pile_edit", "Pile"),
    _spec("fem.step.pile_delete", "Delete pile"),
    _spec("fem.step.infinite_pole_set", "Pole of the infinite boundary"),
]

#: Every message of the operations of this program, by code.
#: with the lines of the report of a conversion (model/import_messages.py)
FEM_MESSAGES: dict = {**{s.code: s for s in _ENTRIES}, **IMPORT_MESSAGES, **REPORT_MESSAGES}


def say(code: str, **args):
    """The message ``code`` of :data:`FEM_MESSAGES` with ``args``."""
    return coded(FEM_MESSAGES, code, **args)


def part(code: str, **args) -> dict:
    """The message ``code`` as the value of another message's field."""
    return as_nested(say(code, **args))
