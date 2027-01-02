# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The lines of the report of a model and of its results (``report/info.py``)
and of what decides the result (``translate.deciding_values``), each with a
stable code (spec 006, T33; rule 2).

The pattern of ``import_messages.py`` (decided on 2026-11-25 for the
report of a conversion): a line IS its English sentence
(``ogr_core.messages.coded``), so the text and the HTML of the report, the
command line, an agent and the ``.h5`` (which keeps what decides the
result as text) read exactly what they read before; it also carries its
code and values, so that the window says it in the reader's language.
What the user wrote (a title, a name, an id) and the numbers are values,
never translated.

Author: Samuel Sáez López
"""
from __future__ import annotations

from ogr_core.messages import MessageSpec, as_nested, coded

from ..engine.reference.thermal_warnings import WARNINGS


def _spec(code: str, english: str, **kw) -> MessageSpec:
    return MessageSpec(code, english, **kw)


_WORDS = {
    # yes and no, the state of a boundary, where an extreme is
    "yes": "yes", "no": "no", "closed": "closed", "open": "open",
    "points": "points", "nodes": "nodes",
    "solved": "solved", "not_solved": "not solved (it changes nothing)",
    # the kinds of analysis and of boundary, the restraints, the mesh kinds
    "plane_strain": "plane_strain", "axisymmetric": "axisymmetric",
    "external": "external", "excavation": "excavation", "material": "material",
    "stage": "stage", "graded": "graded", "uniform": "uniform", "joint": "joint",
    "mapped": "mapped",
    "sides_base": "sides fixed in x, base fixed in x and y, the rest free",
    "sides_base_uniform": "fixed in x and y all round: the field stress is constant, with no "
                          "surface of the ground",
    # the matches of Drucker-Prager (plane_strain is above)
    "outer": "outer", "inner": "inner",
    # the states of the results
    "valid": "valid", "stale": "stale", "incomplete": "incomplete",
    "cancelled": "cancelled", "missing": "missing", "damaged": "damaged",
    "not_opened": "not opened", "none": "none",
    # the kinds of the areas of the strength reduction (spec 009, D12)
    "search": "search", "exclusion": "exclusion",
}

_ENTRIES = [_spec(f"fem.report.word.{k}", v) for k, v in _WORDS.items()] + [
    # the sections
    _spec("fem.report.title.summary", "Project summary"),
    _spec("fem.report.title.analysis", "Analysis"),
    _spec("fem.report.title.field", "Field stress"),
    _spec("fem.report.title.boundaries", "Boundaries"),
    _spec("fem.report.title.materials", "Materials and assignments"),
    _spec("fem.report.title.conditions", "Conditions and loads"),
    _spec("fem.report.title.mesh", "Mesh"),
    _spec("fem.report.title.deciding", "What decides the result (rule 12)"),
    _spec("fem.report.title.results", "Results"),
    # the summary and the analysis
    _spec("fem.report.title_", "Title"),
    _spec("fem.report.author", "Author"),
    _spec("fem.report.date", "Date"),
    _spec("fem.report.notes", "Notes"),
    _spec("fem.report.analysis", "Analysis"),
    _spec("fem.report.units_shown", "Units shown"),
    _spec("fem.report.units_kept", "Units kept"),
    _spec("fem.report.units_kept.value",
          "m, kN, kPa, kN/m3 (the values do not change with the units shown)"),
    _spec("fem.report.stages", "Stages"),
    _spec("fem.report.stage_n", "Stage {n}"),
    # the field stress
    _spec("fem.report.field", "Field stress"),
    _spec("fem.report.field.constant", "constant (compression positive)"),
    _spec("fem.report.field.gravity", "gravitational, horizontal strata (compression positive)"),
    _spec("fem.report.field.surface",
          "gravitational, the real ground surface: the column of each point, K and Kz of each "
          "material on the effective stress (spec 010, D6)"),
    _spec("fem.report.field.k", "K {k}, Kz {kz}"),
    _spec("fem.report.angle_sigma1", "Angle of sigma_1 from x"),
    _spec("fem.report.degrees", "{value} deg"),
    _spec("fem.report.surface", "Surface"),
    _spec("fem.report.stratum", "Stratum {n}"),
    _spec("fem.report.stratum.value", "down to {bottom}, unit weight {gamma}, K {k}, Kz {kz}"),
    # the boundaries
    _spec("fem.report.boundary",
          "{kind}, {closed}, {vertices} vertices, {arcs} arcs"),
    _spec("fem.report.boundary.divided",
          "{kind}, {closed}, {vertices} vertices, {arcs} arcs, divisions {divisions}"),
    _spec("fem.report.boundary.vertices", "{boundary}: vertices"),
    # the materials and the assignments
    _spec("fem.report.materials", "Materials"),
    _spec("fem.report.material.value",
          "E {E}, nu {nu}, unit weight {gamma}, initial loading {loading}"),
    # the law of a plastic material and its parameters (spec 008, RF-16)
    _spec("fem.report.material.law", "{material}: law"),
    _spec("fem.report.material.residual", "{material}: residual values"),
    _spec("fem.report.material.family", "{material}: family {k} of planes of weakness"),
    _spec("fem.report.law.mohr_coulomb",
          "Mohr-Coulomb: c {c}, phi {phi} deg, psi {psi} deg, tension cut-off {tension}"),
    _spec("fem.report.law.mohr_coulomb.residual", "c {c}, phi {phi} deg, tension cut-off {tension}"),
    _spec("fem.report.family",
          "planes at {inclination} deg from x (anticlockwise), joint property {property}"),
    _spec("fem.report.law.anisotropic.transverse",
          "anisotropic elastic, transversely isotropic (plane of isotropy 1-3): E1 {e1}, E2 {e2}, "
          "nu12 {nu12}, nu13 {nu13}, G12 {g12}, angle of axis 1 from x {angle} deg"),
    _spec("fem.report.law.anisotropic.orthotropic",
          "anisotropic elastic, orthotropic: E1 {e1}, E2 {e2}, E3 {e3}, nu12 {nu12}, nu13 {nu13}, "
          "nu23 {nu23}, G12 {g12}, angle of axis 1 from x {angle} deg"),
    _spec("fem.report.law.duncan_chang",
          "Duncan-Chang: K {k}, Kur {kur}, n {n}, Rf {rf}, c {c}, phi {phi} deg, pa {pa}, "
          "modulus past failure {ef}, {poisson}"),
    _spec("fem.report.law.duncan_chang.constant", "nu {nu} constant"),
    _spec("fem.report.law.duncan_chang.bulk", "bulk modulus Kb {kb}, m {m}"),
    _spec("fem.report.law.cam_clay",
          "modified Cam-Clay: M {m}, lambda {lam}, kappa {kappa}, N {n} at p' = {pref}, {shear}, "
          "{initial}"),
    _spec("fem.report.law.cam_clay.g", "G {g} constant"),
    _spec("fem.report.law.cam_clay.ratio", "G = {ratio} p_c"),
    _spec("fem.report.law.cam_clay.nu", "nu {nu} constant"),
    _spec("fem.report.law.cam_clay.ocr", "initial OCR = p_c/p' {ocr}"),
    _spec("fem.report.law.cam_clay.pc", "initial preconsolidation pressure {pc}"),
    _spec("fem.report.law.hardening_soil",
          "Hardening Soil (Schanz 1998; Benz 2007; case 068): E_ur^ref {eur}, nu_ur {nu}, m {m} "
          "at p_ref {pref}, c {c}, phi {phi} deg, psi {psi} deg, R_f {rf}, tension cut-off "
          "{tension}, OCR {ocr}, s_min {smin}, {internal}"),
    _spec("fem.report.law.hardening_soil.calibrated",
          "internal parameters calibrated from E_50^ref {e50}, E_oed^ref {eoed} and K_0^nc {k0}"),
    _spec("fem.report.law.hardening_soil.given",
          "internal parameters given: E_i^ref {ei}, alpha {alpha}, K_s/K_c {kskc}"),
    _spec("fem.report.law.strain_hardening.source",
          "hardening-softening (Vermeer and de Borst 1984): E {e}, nu {nu}, limit phi {phi}"
          " deg, limit psi {psi} deg, intact c {c}, eps_f {ef}, {softening}, {dilatancy}"),
    _spec("fem.report.law.strain_hardening.table",
          "hardening-softening (Vermeer and de Borst 1984): E {e}, nu {nu}, table of "
          "(kappa, phi, c) {table}, limit psi {psi} deg, {dilatancy}"),
    _spec("fem.report.law.strain_hardening.ec",
          "c softening with eps_c {ec}"),
    _spec("fem.report.law.strain_hardening.no_ec",
          "c constant"),
    _spec("fem.report.law.strain_hardening.rowe",
          "Rowe's dilatancy, phi_cv {cv} deg"),
    _spec("fem.report.law.strain_hardening.no_contraction",
          "Rowe's dilatancy with no contraction, phi_cv {cv} deg"),
    _spec("fem.report.law.power_curve",
          "power curve: tau = a (sigma_n + d)^b with a {a}, b {b}, d {d}, dilatancy ratio {r}"),
    _spec("fem.report.law.drucker_prager",
          "Drucker-Prager: c {c}, phi {phi} deg, psi {psi} deg, match {fit}"),
    _spec("fem.report.law.hoek_brown",
          "Hoek-Brown: sigma_ci {sigma_ci}, m_b {mb}, s {s}, a {a} and m_g {mg}, "
          "tension cut-off {tension}"),
    _spec("fem.report.law.hoek_brown.gsi",
          "Hoek-Brown: sigma_ci {sigma_ci}, GSI {gsi}, m_i {mi}, D {d} and m_g {mg}, "
          "tension cut-off {tension}"),
    _spec("fem.report.law.hoek_brown.residual", "m_b {mb}, s {s} and a {a}"),
    _spec("fem.report.law.hoek_brown.residual_gsi", "a GSI of {gsi}"),
    _spec("fem.report.region_at", "Region at {point}"),
    _spec("fem.report.region_materials", "Region at {point}: material by stage"),
    _spec("fem.report.region_released", "Region at {point}: excavation force released"),
    _spec("fem.report.by_stages", "{stages}"),
    _spec("fem.report.region.value", "{material}; excavated: {stages}"),
    _spec("fem.report.by_stage", "{stage}: {value}"),
    # the conditions and the loads
    _spec("fem.report.default_external", "Default of the external boundary"),
    _spec("fem.report.condition", "Condition {n}"),
    _spec("fem.report.condition_named", "Condition {n} ({name})"),
    _spec("fem.report.load", "Load {n}"),
    _spec("fem.report.load_named", "Load {n} ({name})"),
    _spec("fem.report.at_vertex", "vertex {point}"),
    _spec("fem.report.all_of", "all of {boundary}"),
    _spec("fem.report.from_to", "{boundary} from {start} to {end}"),
    _spec("fem.report.imposed", "{where}: imposed ux {ux}, uy {uy}; factors: {factors}"),
    _spec("fem.report.restraint", "{where}: {kind}; active: {active}"),
    _spec("fem.report.spring", "{where}: spring, kx {kx}, ky {ky} (per metre); installed: {active}"),
    _spec("fem.report.distributed",
          "{where}: distributed {orientation}, from {start} to {end}; factors: {factors}"),
    _spec("fem.report.distributed_angle",
          "{where}: distributed {orientation}, from {start} to {end}, angle {angle} deg; "
          "factors: {factors}"),
    _spec("fem.report.point_load",
          "{where}: point {orientation}, {force} (per metre out of plane); factors: {factors}"),
    _spec("fem.report.point_load_angle",
          "{where}: point {orientation}, {force} (per metre out of plane), angle {angle} deg; "
          "factors: {factors}"),
    # the mesh
    _spec("fem.report.mesh", "Mesh"),
    _spec("fem.report.mesh.none", "none: Mesh > Mesh"),
    _spec("fem.report.state", "State"),
    _spec("fem.report.mesh.stale",
          "of another geometry or other settings: mesh again before calculating"),
    _spec("fem.report.kind", "Kind"),
    _spec("fem.report.nodes_per_element", "Nodes per element"),
    # the quadrilaterals and the mapped mesh (spec 021, D15)
    _spec("fem.report.integration", "Integration"),
    _spec("fem.report.integration.q4", "Gauss 2 x 2"),
    _spec("fem.report.integration.q8", "Gauss 2 x 2, reduced"),
    _spec("fem.report.integration.q8.full", "Gauss 3 x 3, complete"),
    _spec("fem.report.mapped_divisions", "Divisions of each segment (mapped mesh)"),
    _spec("fem.report.mapped_size", "Size (mapped mesh)"),
    _spec("fem.report.nodes", "Nodes"),
    _spec("fem.report.elements", "Elements"),
    _spec("fem.report.bound_b", "Bound B"),
    _spec("fem.report.bound_b.value", "{b}, guarantees angles above {angle} deg"),
    _spec("fem.report.smallest_angle", "Smallest angle"),
    _spec("fem.report.largest_angle", "Largest angle"),
    _spec("fem.report.boundary_nodes",
          "Nodes on the excavations (or on the external, without any)"),
    _spec("fem.report.added_on", "Added on {segment}"),
    _spec("fem.report.arcs", "Arcs"),
    _spec("fem.report.axis_nodes", "Nodes on the axis"),
    _spec("fem.report.axis_nodes.value",
          "{n}: u_r = 0 there, set by the engine (spec 002, D1 bis)"),
    _spec("fem.report.warning", "Warning"),
    # what decides the result
    _spec("fem.report.deciding.value", "{value} ({why})"),
    # the results
    _spec("fem.report.state.value", "{state}"),
    _spec("fem.report.state.said", "{state}: {message}"),
    _spec("fem.report.written_by", "Written by"),
    _spec("fem.report.engine", "Engine"),
    _spec("fem.report.kept_as", "Kept as"),
    _spec("fem.report.stage", "Stage {stage}"),
    _spec("fem.report.stage_named", "Stage {stage} ({name})"),
    _spec("fem.report.stage.value", "{solved}; greatest displacement {u} at node {node}"),
    _spec("fem.report.extreme", "{stage}: {quantity} at the {at}"),
    _spec("fem.report.extreme.value", "max {max} at {max_at}, min {min} at {min_at}"),
    _spec("fem.report.reactions", "{stage}: reactions"),
    _spec("fem.report.reactions.value", "({rx}, {ry}) per metre out of plane"),
    _spec("fem.report.reactions_on", "{stage}: reactions on {boundary}"),
    # the yield state of the points and their strength factor (spec 008, RF-16, D10, D11)
    _spec("fem.report.yielded", "{stage}: yielded points"),
    _spec("fem.report.yielded.value",
          "{yielded} of {total} ({shear} by shear, {tension} by tension); at their residual "
          "strength, yielding or not: {residual}"),
    _spec("fem.report.hardening_soil", "{stage}: Hardening Soil, material {material}"),
    _spec("fem.report.hardening_soil.value",
          "of {total} points in the last step, {cone} hardening on the cone, {failure} on the "
          "failure, {cap} on the cap and {tension} on the tension cut-off (spec 026, D12)"),
    _spec("fem.report.cam_clay", "{stage}: Cam-Clay, material {material}"),
    _spec("fem.report.cam_clay.value",
          "{dry} of {total} points yielding on the dry side in the last step (it softens: the "
          "result depends on the mesh); {enlarged} whose initial surface was enlarged to their "
          "stress (spec 023, D7, D12)"),
    _spec("fem.report.strain_hardening",
          "{stage}: hardening-softening, material {material}"),
    _spec("fem.report.strain_hardening.value",
          "{softening} of {total} points softening in the last step (the result depends on "
          "the mesh); {enlarged} whose hardening started above 0 to take their initial "
          "stress (spec 024, D8, D9)"),
    _spec("fem.report.jointed", "{stage}: jointed rock, material {material}, family {k}"),
    _spec("fem.report.jointed.value",
          "{slipping} of {total} points slipping and {open} open in the last step (spec 025, "
          "D19)"),
    _spec("fem.report.strength", "{stage}: strength factor at the points"),
    _spec("fem.report.strength.value",
          "least {least} at {at}; with no number (in tension or hydrostatic): {none}"),
    _spec("fem.report.message.no_results", "no results: calculate the model"),
    _spec("fem.report.message.changed", "the model changed after the calculation"),
    # what decides the result (translate.deciding_values): what, and why
    # how a stage was solved (spec 007, D2, D11, D12)
    _spec("fem.report.solution", "{stage}: solution"),
    _spec("fem.report.solution.value",
          "increments: {increments}; cut: {cuts}; most iterations in one increment: "
          "{iterations}; tolerance: {tolerance}"),
    _spec("fem.report.solution.floor",
          "increments: {increments}; cut: {cuts}; most iterations in one increment: "
          "{iterations}; tolerance: {tolerance}; converged at the rounding floor and not "
          "within the tolerance: {floor}"),
    _spec("fem.report.solution.old",
          "steps: {steps}; cuts: {cuts}; tolerance: {tolerance} (the version that wrote these "
          "results did not keep the increments)"),
    _spec("fem.report.brittle_repeats",
          "{stage}: increments repeated by the brittle drop"),
    _spec("fem.report.apex_no_dilatancy", "{stage}: apex without dilatancy"),
    _spec("fem.report.apex_no_dilatancy.value",
          "{points} points in tension at the Mohr-Coulomb apex with psi = 0: they expand although "
          "their dilatancy is zero"),
    _spec("fem.report.regularized", "{stage}: regularized path"),
    _spec("fem.report.regularized.value",
          "by the regularized path (spec 011): the normal path stopped at {normal} of the stage; kappa {kappa}, viscous term {viscosities}; {load} iterations of the viscous loading and {relaxations} relaxations with the load held; overstress before the projection {overstress}, residual of the closing {closing}"),
    _spec("fem.report.regularized.forced",
          "by the regularized path, forced (spec 011): kappa {kappa}, viscous term {viscosities}; {load} iterations of the viscous loading and {relaxations} relaxations with the load held; overstress before the projection {overstress}, residual of the closing {closing}"),
    _spec("fem.report.failed_regularized", "{stage}: the regularized path"),
    # the strength reduction (spec 009, T13)
    _spec("fem.report.title.ssr", "Strength reduction (SSR)"),
    _spec("fem.report.ssr.not_calculated", "not calculated: calculate the model"),
    _spec("fem.report.ssr.stage", "Stage of the SSR"),
    _spec("fem.report.ssr.factor", "Critical factor"),
    _spec("fem.report.ssr.factor.value", "F = {factor}, in [{lower}, {upper}]"),
    _spec("fem.report.ssr.no_factor", "none: no trial converged"),
    _spec("fem.report.ssr.reason", "Why the search stopped"),
    _spec("fem.report.ssr.found",
          "found: the largest factor that converges, the interval within the tolerance"),
    _spec("fem.report.ssr.upper_bound",
          "every trial converged up to the largest factor: F is a lower bound"),
    _spec("fem.report.ssr.none_converged",
          "no trial converged down to the smallest factor: there is no factor"),
    _spec("fem.report.ssr.trials_exhausted",
          "the trials allowed were used up: F is the interval reached"),
    _spec("fem.report.ssr.cancelled", "stopped before the end: there is no factor"),
    _spec("fem.report.ssr.trials", "Trials"),
    _spec("fem.report.ssr.trials.value",
          "{trials} in the table; {computed} computed in {batches} batches, in {workers} "
          "processes"),
    _spec("fem.report.ssr.elements", "Elements"),
    _spec("fem.report.ssr.elements.value",
          "with their strength reduced, those of the joints included: {reduced}; elastic in "
          "the trials (areas): {elastic}"),
    _spec("fem.report.ssr.trial", "Trial {trial}: F = {factor}"),
    _spec("fem.report.ssr.trial.converged",
          "converged; greatest displacement during the trial {u}; iterations {iterations}"),
    _spec("fem.report.ssr.trial.unsolved",
          "converged without solving anything (the stage changes nothing)"),
    _spec("fem.report.ssr.trial.failed",
          "not converged: load factor reached {reached}; smallest increment tried "
          "{smallest}; iterations {iterations}"),
    _spec("fem.report.ssr.trial.cause", "{said}; why: {cause}"),
    _spec("fem.report.ssr.trial.place", "{said}; at ({x}, {y})"),
    _spec("fem.report.ssr.cause.iterations", "the iterations allowed were used up"),
    _spec("fem.report.ssr.cause.point", "a point could not be updated"),
    _spec("fem.report.ssr.cause.tangent", "the tangent stiffness was singular"),
    _spec("fem.report.ssr.cause.line_search", "the line search failed"),
    _spec("fem.report.ssr.cause.regularized", "the regularized path did not converge"),
    _spec("fem.report.ssr.by_the_cap", "The factor and the iterations allowed"),
    _spec("fem.report.ssr.by_the_cap.value",
          "the trial that closes the interval, F = {factor}, used up the {cap} iterations "
          "allowed per increment: the factor may be limited by them and not by the failure"),
    _spec("fem.report.ssr.local", "A failure at one element"),
    _spec("fem.report.ssr.local.value",
          "every trial that does not converge stops at the same element, {element}, at "
          "({x}, {y}): the factor may be that of a local failure and not of a mechanism"),
    _spec("fem.report.ssr.material_changes", "The materials change in this stage"),
    _spec("fem.report.ssr.material_changes.value",
          "{elements} elements have another material than in the stage before, where the "
          "trials start: the factor measures that change too"),
    _spec("fem.report.ssr.fixed_surface", "The surface of the ground is fixed"),
    _spec("fem.report.ssr.fixed_surface.value",
          "from {start} to {end}, held in {held}: the ground cannot move there, and the factor "
          "is that of a ground so held, not of a free surface"),
    _spec("fem.report.ssr.trial.by_the_path", "{said}; by the regularized path"),
    _spec("fem.report.ssr.trial.nor_the_path",
          "{said}; nor by the regularized path"),
    _spec("fem.report.ssr.regularized", "Trials by the regularized path"),
    _spec("fem.report.ssr.regularized.value",
          "{n} of {trials} (spec 011: a trial that does not converge with psi < phi is tried "
          "again by it)"),
    _spec("fem.report.failed", "{stage}: not converged"),
    _spec("fem.report.failed.value",
          "load factor reached: {reached}; smallest increment tried: {smallest}; increments "
          "converged: {increments}; cut: {cuts}"),
    _spec("fem.deciding.units", "units"),
    _spec("fem.deciding.units.value", "m, kN, kPa, kN/m3"),
    _spec("fem.deciding.units.why",
          "the model stores and the engine receives kPa (D5); {units} is only what is shown"),
    _spec("fem.deciding.analysis", "analysis"),
    _spec("fem.deciding.analysis.why", "plane strain or axisymmetry"),
    _spec("fem.deciding.default_restraint", "default_restraint"),
    _spec("fem.deciding.default_restraint.why",
          "the external boundary where no condition says otherwise (D16)"),
    _spec("fem.deciding.spring", "the springs"),
    _spec("fem.deciding.spring.value", "with no force when they are installed"),
    _spec("fem.deciding.spring.why",
          "their force is that of the displacement since then, and it is let go when they are "
          "taken out (spec 042, D14)"),
    _spec("fem.deciding.not_imposed", "{condition}: the component not imposed"),
    _spec("fem.deciding.not_imposed.value", "u{component} stays fixed"),
    _spec("fem.deciding.not_imposed.why",
          "the default of the external boundary holds it: what is not imposed is not freed "
          "(spec 042, D4)"),
    _spec("fem.deciding.initial_loading", "material {material}: initial_loading"),
    _spec("fem.deciding.initial_loading.why", "what its elements start with (D11)"),
    _spec("fem.deciding.law", "material {material}: law"),
    _spec("fem.deciding.law.why", "after {source}"),
    _spec("fem.deciding.tension", "material {material}: tension cut-off"),
    _spec("fem.deciding.tension.none",
          "none: the Mohr-Coulomb of de Souza Neto et al. (2008) and of OGR Slip2D (spec 008, D4)"),
    _spec("fem.deciding.tension.why", "Clausen (2007), Eq. (5.25), sigma_1 <= sigma_t (spec 008, D3)"),
    _spec("fem.deciding.tension.none_hb",
          "none: the criterion's own, more than an intact rock has if mi is below 25 (Hoek and "
          "Martin 2014, p. 291)"),
    _spec("fem.deciding.tension.why_hb",
          "sigma_1 <= sigma_t over Hoek-Brown, with associated flow (Hoek and Martin 2014, p. 291; "
          "spec 042, D31)"),
    _spec("fem.deciding.tension.apex_hb",
          "sigma_1 <= sigma_t over Hoek-Brown, whose own limit is s sigma_ci / m_b = {apex} (Hoek "
          "and Martin 2014, p. 291; spec 042, D31)"),
    _spec("fem.deciding.residual", "material {material}: residual values"),
    _spec("fem.deciding.residual.why",
          "the brittle drop when a point reaches its peak surface, by shear or by tension: "
          "with it the result depends on the mesh (spec 008, D5 and D5 bis)"),
    _spec("fem.deciding.dilatancy", "material {material}: dilatancy"),
    _spec("fem.deciding.dilatancy.why",
          "below the associated flow: the result can depend on the steps and on the mesh, and a stage may not converge; one that does not is solved again by the regularized path (spec 007, RF-8; spec 008, RF-13; spec 011)"),
    _spec("fem.deciding.dilatancy.why_hb",
          "below the associated flow: the result can depend on the steps and on the mesh, and a stage may not converge; Hoek-Brown has no regularized path (spec 008, RF-13; spec 011, D15)"),
    _spec("fem.deciding.dilatancy.associated", "associated flow"),
    _spec("fem.deciding.fit", "material {material}: Drucker-Prager match"),
    _spec("fem.deciding.fit.why",
          "de Souza Neto et al. (2008), Eqs. (6.122)-(6.124): eta = {eta}, xi = {xi}, "
          "eta_bar = {eta_bar} (spec 008, D7)"),
    _spec("fem.deciding.hoek_brown", "material {material}: Hoek-Brown m_b, s, a"),
    _spec("fem.deciding.hoek_brown.gsi",
          "from GSI, m_i and D by Hoek, Carranza-Torres and Corkum (2002), Eqs. (3)-(5)"),
    _spec("fem.deciding.hoek_brown.given", "given"),
    _spec("fem.deciding.mesh_kind", "mesh: kind"),
    _spec("fem.deciding.mesh_nodes_per_element", "mesh: nodes_per_element"),
    _spec("fem.deciding.mesh_integration", "mesh: integration of the 8-noded quadrilaterals"),
    _spec("fem.deciding.mesh_integration.why",
          "the rule of their stiffness and of their law: the reduced one has a mode "
          "without energy when an element is alone (spec 021, D3; spec 038, D15)"),
    _spec("fem.deciding.mesh_quality_bound", "mesh: quality_bound"),
    _spec("fem.deciding.mesh_boundary_nodes", "mesh: boundary_nodes"),
    _spec("fem.deciding.mesh_max_size", "mesh: max_size"),
    _spec("fem.deciding.mesh_size", "mesh: size"),
    _spec("fem.deciding.mesh_elements", "mesh: elements"),
    _spec("fem.deciding.mesh_windows", "mesh: windows"),
    _spec("fem.deciding.spec003", "spec 003"),
    _spec("fem.deciding.quality_bound.why",
          "B; with sqrt 2 no angle below 20.7 degrees (Shewchuk 2002a)"),
    _spec("fem.deciding.boundary_nodes.why", "graded mesh (spec 003, D5)"),
    _spec("fem.deciding.graded", "graded mesh"),
    _spec("fem.deciding.uniform", "uniform mesh"),
    _spec("fem.deciding.windows.why", "size bounds (spec 003, D9)"),
    _spec("fem.deciding.solver_steps", "solver: steps"),
    _spec("fem.deciding.solver_steps.elastic",
          "one: the model is elastic, and in elasticity the steps do not move the number "
          "(spec 007, T7)"),
    _spec("fem.deciding.solver_tolerance", "solver: tolerance"),
    _spec("fem.deciding.solver_max_iterations", "solver: max_iterations"),
    _spec("fem.deciding.solver_max_cuts", "solver: max_cuts"),
    _spec("fem.deciding.solver_default", "the program's default (spec 007, T7 study)"),
    _spec("fem.deciding.solver_user", "set by the user"),
    _spec("fem.deciding.solver_mode", "solver: steps mode"),
    _spec("fem.deciding.solver_line_search", "solver: line search"),
    _spec("fem.deciding.solver_line_search.why",
          "Crisfield (1991), 9.2, with the values of his examples: tolerance {tolerance}, "
          "amplification {amplification}, step length from {smallest} to {largest}, {searches} "
          "searches"),
    _spec("fem.deciding.solver_regularized", "solver: regularized path (psi < phi)"),
    _spec("fem.deciding.solver_regularized.why",
          "a stage with a material of psi < phi that does not converge is solved again with a viscous term in the return of that material (Hageman et al. 2021; Duretz et al. 2019), relaxed with the load held (Griffiths and Lane 1999) and closed with the laws without it (spec 011)"),
    _spec("fem.deciding.solver_regularized_kappa", "solver: regularized path, kappa"),
    _spec("fem.deciding.solver_regularized_kappa.why",
          "the program's default, from the study of spec 011 (G3): eta_bar = kappa 4 h_c, Vermeer and de Borst (1984), Eq. 8.7"),
    _spec("fem.deciding.solver_regularized_relaxations",
          "solver: regularized path, relaxations allowed"),
    _spec("fem.deciding.solver_regularized_relaxations.why",
          "the program's default: the iteration ceiling of Griffiths and Lane (1999), p. 391 (spec 011, G3)"),
    _spec("fem.deciding.point_loads", "point loads"),
    _spec("fem.deciding.point_loads.value", "the force of the whole ring"),
    _spec("fem.deciding.point_loads.why",
          "the engine's convention in axisymmetry (spec 002, D2)"),
    # the water (spec 010, T6)
    _spec("fem.deciding.water_default", "the default of the core"),
    _spec("fem.deciding.gamma_w", "water: unit weight of the water"),
    _spec("fem.deciding.default_hu", "water: Hu of a material that gives none"),
    _spec("fem.deciding.auto_hu", "water: automatic Hu for every material"),
    _spec("fem.deciding.auto_hu.why",
          "cos^2 of the slope of the surface: seepage parallel to it (Duncan, Wright and "
          "Brandon 2014, Eq. 7.15)"),
    _spec("fem.deciding.suction", "water: suction"),
    _spec("fem.deciding.suction.value", "cut to 0"),
    _spec("fem.deciding.suction.why",
          "u >= 0 without the unsaturated effective stress (spec 010, D10)"),
    _spec("fem.deciding.grid", "water: grid of pressures ({kind}, {points} points)"),
    _spec("fem.deciding.grid.why",
          "the interpolator of the core: tps reproduces a plane, idw is the inverse distance "
          "(spec 010, D9)"),
    _spec("fem.deciding.pore_method", "material {material}: pore pressure"),
    _spec("fem.deciding.pore_method.why",
          "the method of the core, with the meaning of OGR Slip2D (spec 010, D3)"),
    _spec("fem.deciding.water_surfaces", "material {material}: water surface by stage"),
    _spec("fem.deciding.water_surfaces.why",
          "named by the model, none by default (spec 010, D11)"),
    _spec("fem.deciding.hu", "material {material}: Hu"),
    _spec("fem.deciding.hu.auto", "automatic"),
    _spec("fem.deciding.hu.why", "u = gamma_w Hu h, h the vertical distance to the surface"),
    _spec("fem.deciding.saturated", "material {material}: saturated unit weight"),
    _spec("fem.deciding.saturated.why",
          "below the water table of the stage, only if the material asks (spec 010, D5)"),
    # the flow (spec 017, T4; rule 12)
    _spec("fem.deciding.flow_tolerance", "flow: tolerance on the change of the heads (m)"),
    _spec("fem.deciding.flow_iterations", "flow: passes of the Picard loop"),
    _spec("fem.deciding.flow_relaxation", "flow: relaxation of the Picard loop"),
    _spec("fem.deciding.flow_switches", "flow: switches of a node of a seepage face"),
    _spec("fem.deciding.flow_switches.core", "the core's, max(25, ceil(10/w))"),
    _spec("fem.deciding.flow_impermeable", "flow: a boundary without a flow condition"),
    _spec("fem.deciding.flow_impermeable.value", "impermeable"),
    _spec("fem.deciding.flow_impermeable.why", "no flow across it (spec 017, D5)"),
    _spec("fem.deciding.flow_ring", "flow: flows and discharges in axisymmetry"),
    _spec("fem.deciding.flow_ring.value", "of the whole ring"),
    _spec("fem.deciding.flow_ring.why",
          "the convention of the point loads (spec 002, D2); the core's are per radian, times "
          "2 pi (spec 017, D2)"),
    _spec("fem.deciding.flow_face", "flow condition {condition}: seepage face on its flux"),
    _spec("fem.deciding.flow_face.why",
          "marked, the head of its nodes may not rise above their elevation, and the flux is "
          "lost where it would; unmarked by default (spec 017, D3)"),
    _spec("fem.deciding.hydraulic", "material {material}: Ks (m/s), K2/K1, angle of K1"),
    _spec("fem.deciding.hydraulic.why", "given by the user, no default (spec 017, D8)"),
    _spec("fem.deciding.k_psi", "material {material}: permeability function k(psi)"),
    _spec("fem.deciding.k_psi.constant",
          "the core's default: above the free surface the soil conducts with Ks "
          "(spec 017, D4)"),
    _spec("fem.deciding.k_psi.why", "the core's function, with the floor kr_min = {kr_min}"),
    # the transient flow and the suction (spec 018, D2-D9; rule 12)
    _spec("fem.deciding.flow_transient", "flow: transient"),
    _spec("fem.deciding.flow_transient.why",
          "each stage evolves over its time from the head at the end of the stage before, "
          "backward Euler (the core's; spec 018, D2)"),
    _spec("fem.deciding.flow_steady.why", "each stage, the steady flow of its conditions "
                                          "(spec 017, D7)"),
    _spec("fem.deciding.flow_initial", "flow: the field the transient starts from"),
    _spec("fem.deciding.flow_initial.steady", "the steady flow of the conditions of the first "
                                              "stage"),
    _spec("fem.deciding.flow_initial.head", "a pressure head of {head} m in the whole flow"),
    _spec("fem.deciding.flow_initial.water_table", "the head of the water table {surface}, "
                                                   "hydrostatic under and over it"),
    _spec("fem.deciding.flow_initial.why", "the core's by default (spec 018, D5)"),
    _spec("fem.deciding.flow_steps", "flow: time steps of a stage"),
    _spec("fem.deciding.flow_steps.auto", "the core's automatic number (4 to 200)"),
    _spec("fem.deciding.flow_step_iterations", "flow: Picard passes of a time step"),
    _spec("fem.deciding.stage_times", "flow: the time of each stage (s)"),
    _spec("fem.deciding.stage_times.why", "the end of the stage from the start of the "
                                          "transient (spec 018, D2)"),
    _spec("fem.deciding.retention",
          "material {material}: retention of van Genuchten, theta_s, theta_r, alpha (1/m), n"),
    _spec("fem.deciding.retention.why", "given by the user, no default; m = 1 - 1/n unless "
                                        "given (van Genuchten 1980; spec 018, D3)"),
    _spec("fem.deciding.retention.none", "not given"),
    _spec("fem.deciding.retention.none.why",
          "the material stays saturated and stores by its mv alone; a stage that leaves suction "
          "in it is refused (spec 041, D17)"),
    _spec("fem.deciding.mv", "material {material}: mv (1/kPa)"),
    _spec("fem.deciding.mv.why", "given by the user, no default; Ss = gamma_w mv "
                                 "(spec 018, D4)"),
    _spec("fem.deciding.mv.elasticity",
          "from its elasticity, 1/E_oed + n/K_w, E_oed = E (1 - nu)/((1 + nu)(1 - 2 nu)); "
          "Ss = gamma_w mv (spec 041, D5)"),
    _spec("fem.deciding.chi", "material {material}: chi of the effective stress"),
    _spec("fem.deciding.chi.none", "none: the suction of the flow is cut, u = max(p, 0) "
                                   "(spec 017, D6)"),
    _spec("fem.deciding.chi.why", "Bishop's sigma' = sigma - chi u: the analysis takes chi p "
                                  "where p < 0 (spec 018, D8, D9)"),
    # spec 020 (rule 12): the seismic, the cracks, the variations, the power curve
    _spec("fem.deciding.seismic", "seismic: kh, kv of each stage"),
    _spec("fem.deciding.seismic.why",
          "x to the right and y up; gamma (kh, kv - 1) on the weight of the ground, not on the "
          "loads, the ponded water or the supports (spec 020, D5, D6)"),
    _spec("fem.deciding.crack", "tension crack {crack}: its water"),
    _spec("fem.deciding.crack.why",
          "above it, no tension (sigma_t = 0 of Mohr-Coulomb, d = 0 of the power curve) and the "
          "water of the crack as a pore pressure, the larger with any other (spec 020, D2, D3); "
          "dry by default"),
    _spec("fem.deciding.variation", "material {material}: {parameter} with depth"),
    _spec("fem.deciding.variation.why",
          "reference, datum, rate per metre, cut-off: the material's value at the reference, "
          "evaluated at every integration point (spec 020, D12, D13)"),
    _spec("fem.deciding.variation.slope",
          "reference, datum, rate per metre, cut-off: the material's value at the ground surface as "
          "it is drawn, and the depth, the shortest distance to it; an excavation does not move it "
          "(spec 042, D32)"),
    _spec("fem.deciding.variation.table",
          "rows of elevation and value, linear between them and constant outside; the material's own "
          "value is not used (spec 042, D32)"),
    _spec("fem.deciding.least_young",
          "material {material}: the least E at an integration point, and its x, y"),
    _spec("fem.deciding.least_young.why",
          "E varies with depth; no element is softer than this in the calculation (spec 039, D14)"),
    _spec("fem.deciding.least_young.steep",
          "WARNING: within one element E goes from {low} to {high} (the least at ({x}, {y})), more "
          "than ten times: the mesh may not resolve it, the settlement may depend on the mesh and "
          "the stresses may oscillate (spec 039, D14)"),
    _spec("fem.deciding.power_curve", "material {material}: the power curve a, b, d"),
    _spec("fem.deciding.power_curve.why",
          "tau = a (sigma_n + d)^b as Mohr's envelope; integrated by the reference in Python, "
          "also when the engine is Rust (spec 020, D8, D10)"),
    _spec("fem.deciding.pc_dilation", "material {material}: dilatancy ratio of the power curve"),
    # the anisotropic elasticity (spec 022; rule 12)
    _spec("fem.deciding.anisotropic",
          "material {material}: the anisotropic constants E1, E2, E3, nu12, nu13, nu23, G12"),
    _spec("fem.deciding.anisotropic.why",
          "nu_ij = -eps_j/eps_i under sigma_i (Jaeger, Cook and Zimmerman 2007, 5.10); axis 3 out "
          "of the plane, eps_z = 0 in plane strain; integrated by the reference in Python, also "
          "when the engine is Rust (spec 022, D3, D6, D9)"),
    _spec("fem.deciding.aniso_angle", "material {material}: angle of axis 1 from x"),
    # Duncan-Chang (spec 022, part F; rule 12)
    _spec("fem.deciding.duncan_chang", "material {material}: Duncan-Chang K, Kur, n, Rf, E_f"),
    _spec("fem.deciding.duncan_chang.why",
          "Et = (1 - Rf S)^2 K pa (sigma_3/pa)^n in primary loading, Eur = Kur pa (sigma_3/pa)^n "
          "below the largest deviator so far (the initial stress counts); E_f past the strength "
          "and with sigma_3 <= 0 (Duncan and Chang 1970; spec 022, D23, D26, D27); integrated by "
          "the reference in Python, also when the engine is Rust"),
    _spec("fem.deciding.dc_dphi",
          "material {material}: phi_0 and its drop for ten times the confining pressure"),
    _spec("fem.deciding.dc_dphi.why",
          "phi = phi_0 - drop log10(sigma_3/pa), for the range of pressures of the tests; out of "
          "it, only as far as the strength does not fall as sigma_3 grows (Duncan et al. 1980, "
          "Eq. 12; spec 042, D30)"),
    _spec("fem.deciding.dc_pa", "material {material}: reference pressure pa"),
    _spec("fem.deciding.dc_pa.why",
          "the atmospheric pressure in the units of the stresses; 1 atm = 101.325 kPa by default "
          "(Duncan et al. 1980, p. 8; spec 022, D28)"),
    _spec("fem.deciding.dc_poisson", "material {material}: Poisson's ratio of Duncan-Chang"),
    _spec("fem.deciding.dc_poisson.constant", "constant (Duncan and Chang 1970, p. 1642)"),
    _spec("fem.deciding.dc_poisson.bulk",
          "the bulk modulus B = Kb pa (sigma_3/pa)^m within E/3 and 17 E (Duncan et al. 1980, "
          "Eq. 10 and p. 18)"),
    # modified Cam-Clay (spec 023; rule 12)
    _spec("fem.deciding.cam_clay", "material {material}: Cam-Clay M, lambda, kappa, N"),
    _spec("fem.deciding.cam_clay.why",
          "f = q^2/M^2 + p'(p' - p_c), associated; v + lambda ln p' = N on the virgin line, K = v "
          "p'/kappa; the implicit return with the elastic law and the hardening integrated "
          "exactly in each step, v constant within it (Potts and Zdravkovic 1999; spec 023, D2, "
          "D9); integrated by the reference in Python, also when the engine is Rust"),
    _spec("fem.deciding.cc_pref", "material {material}: pressure of N"),
    _spec("fem.deciding.cc_pref.why",
          "N is the specific volume of the virgin line at p' = p_ref; 1 kPa by default, the "
          "unit pressure of the source (spec 023, D3)"),
    _spec("fem.deciding.cc_shear", "material {material}: the shear of Cam-Clay"),
    _spec("fem.deciding.cc_shear.g", "G constant"),
    _spec("fem.deciding.cc_shear.ratio",
          "G / p_c, G proportional to the size of the yield surface at every moment (Potts and "
          "Zdravkovic 1999, Eq. VII.18 and Table 9.3; spec 042, D29)"),
    _spec("fem.deciding.cc_shear.nu",
          "Poisson's ratio constant, G = 3(1 - 2nu)/(2(1 + nu)) K (Potts and Zdravkovic 1999, "
          "Eq. 7.51)"),
    _spec("fem.deciding.cc_initial", "material {material}: the initial surface of Cam-Clay"),
    _spec("fem.deciding.cc_initial.ocr",
          "OCR = p_c/p' at each point, from its stress at the start; enlarged to the stress, and "
          "said, where the stress lies outside (spec 023, D7)"),
    _spec("fem.deciding.cc_initial.pc",
          "the preconsolidation pressure p_c; enlarged to the stress, and said, where the stress "
          "lies outside (spec 023, D7)"),
    # the hardening-softening law (spec 024; rule 12)
    _spec("fem.deciding.sh_source",
          "material {material}: the source's hardening law, limit phi, intact c, eps_f, "
          "eps_c"),
    _spec("fem.deciding.sh_source.why",
          "sin phi* = 2 sqrt(kappa eps_f)/(kappa + eps_f) sin phi up to eps_f and c* = c "
          "exp(-(kappa/eps_c)^2), kappa the effective plastic strain (Vermeer and de Borst "
          "1984, Eqs. 6.3, 6.8, 7.2; spec 024, D2, D3)"),
    _spec("fem.deciding.sh_source.no_softening",
          "sin phi* = 2 sqrt(kappa eps_f)/(kappa + eps_f) sin phi up to eps_f, kappa the "
          "effective plastic strain; with no eps_c the cohesion is constant (Vermeer and de"
          " Borst 1984, Eqs. 6.3, 6.8; spec 024, D3)"),
    _spec("fem.deciding.sh_table",
          "material {material}: the table of (kappa, phi, c)"),
    _spec("fem.deciding.sh_table.why",
          "phi and c linear in kappa between rows and those of the last row beyond it; c is"
          " Mohr-Coulomb's, c* = c cos phi (spec 024, D3)"),
    _spec("fem.deciding.sh_dilatancy",
          "material {material}: limit psi and phi_cv"),
    _spec("fem.deciding.sh_dilatancy.why",
          "Rowe's mobilised dilatancy, sin psi* = (sin phi* - sin phi_cv)/(1 - sin phi* sin"
          " phi_cv), with phi_cv from the limit values: it contracts while phi* < phi_cv "
          "(Vermeer and de Borst 1984, Eqs. 7.9-7.10; spec 024, D4)"),
    _spec("fem.deciding.sh_dilatancy.no_contraction",
          "Rowe's mobilised dilatancy with no contraction: psi* = 0 while phi* < phi_cv "
          "(Vermeer and de Borst 1984, p. 43; spec 024, D4)"),
    _spec("fem.deciding.sh_scheme",
          "material {material}: the step of the hardening-softening law"),
    _spec("fem.deciding.sh_scheme.value",
          "implicit, the flow and the hardening at the end of the step"),
    _spec("fem.deciding.sh_scheme.why",
          "Mohr-Coulomb's return of spec 008 with the mobilised values and the hardening "
          "parameter solved at the end of the step, of first order: the result depends on "
          "the size of the steps (spec 024, D7); integrated by the reference in Python, "
          "also when the engine is Rust"),
    # Hardening Soil (spec 026; rule 12, RF-4)
    _spec("fem.deciding.hs_internal",
          "material {material}: the internal parameters of Hardening Soil, E_i^ref, alpha, K_s/K_c"),
    _spec("fem.deciding.hs_internal.calibrated",
          "calibrated so that the law gives E_50^ref = {e50} (the secant at q_f/2 of a drained "
          "triaxial at sigma_3 = p_ref), E_oed^ref = {eoed} and K_0^nc = {k0} (the tangent of the "
          "oedometer from the K_0^nc state with sigma_1 = p_ref), as Benz (2007, p. 81) describes; "
          "the procedure is ours (spec 026, D7)"),
    _spec("fem.deciding.hs_internal.given", "given by the user (spec 026, D7)"),
    _spec("fem.deciding.hs_k0", "material {material}: K_0^nc of the calibration"),
    _spec("fem.deciding.hs_k0.default", "1 - sin phi by default (Schanz 1998, Eq. 4.69)"),
    _spec("fem.deciding.hs_k0.given", "given by the user (spec 026, D20)"),
    _spec("fem.deciding.hs_pref", "material {material}: reference pressure p_ref"),
    _spec("fem.deciding.hs_pref.why",
          "the stiffnesses are at sigma_3 + c cot phi = p_ref + c cot phi; 100 kPa by default "
          "(Schanz 1998, Eq. 4.33)"),
    _spec("fem.deciding.hs_rf", "material {material}: failure ratio R_f = q_f/q_a"),
    _spec("fem.deciding.hs_rf.why", "0.9 by default (Schanz 1998, p. 83: often R_f = 0.9)"),
    _spec("fem.deciding.hs_smin", "material {material}: least sigma_3 + c cot phi of the stiffness"),
    _spec("fem.deciding.hs_smin.why",
          "below it, the stiffness does not fall further; p_ref/100 by default, with no source "
          "(spec 026, D9)"),
    _spec("fem.deciding.hs_initial", "material {material}: the initial state of Hardening Soil, OCR"),
    _spec("fem.deciding.hs_initial.why",
          "at each point from its stress at the start: gamma_p of the cone through it and p_p = "
          "OCR times the cap through it; outside the failure or the cut-off, an error (our "
          "definition, spec 026, D8)"),
    _spec("fem.deciding.hs_tension", "material {material}: tension cut-off of Hardening Soil"),
    _spec("fem.deciding.hs_tension.why",
          "sigma_i <= sigma_t, not above c cot phi (Benz 2007, Eq. 7.87); 0 by default"),
    _spec("fem.deciding.hs_scheme", "material {material}: the step of Hardening Soil"),
    _spec("fem.deciding.hs_scheme.value",
          "implicit, the flow and the hardening at the end, the elasticity of the start"),
    _spec("fem.deciding.hs_scheme.why",
          "backward Euler in principal stresses with the cone, the failure, the cap and the "
          "cut-off and their corners (Benz 2007, 7.4; Schanz 1998, 4.2.7), of first order: the "
          "result depends on the size of the steps (spec 026, D5); integrated by the reference "
          "in Python, also when the engine is Rust"),
    _spec("fem.deciding.dc_scheme", "material {material}: modulus within a step"),
    _spec("fem.deciding.dc_scheme.value", "the average stresses of the step, extrapolated"),
    _spec("fem.deciding.dc_scheme.why",
          "linear within each step, with the modulus of the average sigma_1 and sigma_3 of the "
          "step estimated by extrapolating the change of stress of the point's previous step "
          "(Duncan and Chang 1970, pp. 1642 and 1646): no iterations, every step in equilibrium; "
          "the result depends on the number of steps of each stage (spec 022, D33)"),
    _spec("fem.deciding.aniso_angle.why",
          "degrees, anticlockwise; 0 by default: axis 1 along x (spec 022, D5)"),
    _spec("fem.deciding.pc_dilation.why",
          "psi = r phi of the tangent; 0 by default (no dilatancy), 1 associated (spec 020, D9)"),
    # the coupling to the pore water (spec 019; rule 12)
    # the dynamic stages (spec 028)
    _spec('fem.deciding.dynamic_default', 'the default of the program'),
    _spec('fem.deciding.dynamic_steps', 'dynamic stages: the steps of each and how long one is (s)'),
    _spec('fem.deciding.dynamic_steps.why', 'the fewest, all alike, none longer than the step of the settings; one that does not converge is halved (spec 028, D7)'),
    _spec('fem.deciding.dynamic_scheme', 'dynamic stages: gamma and beta of Newmark'),
    _spec('fem.deciding.dynamic_scheme.why', '1/2 and 1/4 (the mean acceleration) take nothing from any frequency; gamma over 1/2 damps the high ones; stable with 2 beta >= gamma >= 1/2 (Zienkiewicz and Taylor 2000, Eq. 18.52; spec 028, D3)'),
    _spec('fem.deciding.dynamic_rayleigh', 'dynamic stages: alpha (1/s) and beta (s) of Rayleigh'),
    _spec('fem.deciding.dynamic_rayleigh.why', 'C = alpha M + beta K, K the elastic stiffness of the ground and the liners at the start of the stage (spec 028, D8)'),
    _spec('fem.deciding.dynamic_rayleigh.two', 'of a damping ratio of {ratio} at {f1} Hz and at {f2} Hz; below it between them and above it outside; K the elastic stiffness of the ground and the liners at the start of the stage (spec 028, D8)'),
    _spec('fem.deciding.dynamic_mass', 'dynamic stages: the mass'),
    _spec('fem.deciding.dynamic_mass.consistent', 'consistent'),
    _spec('fem.deciding.dynamic_mass.lumped', 'lumped'),
    _spec('fem.deciding.dynamic_mass.why', 'of the unit weight of each stage, whether or not the weight acts; the bolts and the joints have none (spec 028, D6)'),
    _spec('fem.deciding.dynamic_gravity', 'dynamic stages: the gravity that turns weight into mass (m/s2)'),
    _spec('fem.deciding.dynamic_gravity.why', 'the mass of a unit weight is that weight over it (spec 028, D6)'),
    _spec('fem.deciding.dynamic_start', 'dynamic stages: the velocity everything starts with (m/s)'),
    _spec('fem.deciding.dynamic_start.why', 'what the first one changes acts at once, and a support it lets go leaves its reaction as a force (spec 028, D11)'),
    _spec('fem.deciding.dynamic_after', 'dynamic stages: a table of time after its last point'),
    _spec('fem.deciding.dynamic_after.value', 'a force and a displacement keep their last value; a velocity and an acceleration are nought'),
    _spec('fem.deciding.dynamic_after.why', 'spec 028, D9'),
    _spec('fem.deciding.dynamic_wave', '{load}: the wave that comes in'),
    _spec('fem.deciding.dynamic_wave.outcrop', 'the motion of an outcrop of the medium'),
    _spec('fem.deciding.dynamic_wave.incident', 'the wave that goes up, half of that of an outcrop'),
    _spec('fem.deciding.dynamic_wave.why', 'the free surface of an outcrop doubles the wave (Jaeger, Cook and Zimmerman 2007, p. 326; spec 028, D14)'),
    _spec('fem.deciding.dynamic_free_field', 'dynamic stages: the column of the free field'),
    _spec('fem.deciding.dynamic_free_field.value', 'elastic'),
    _spec('fem.deciding.dynamic_free_field.why', 'it stays elastic beside a plastic ground (spec 028, D15)'),
    _spec('fem.deciding.dynamic_waves', 'dynamic stages: the highest harmonic frequency (Hz), the elements in its shortest shear wave and the steps in its period'),
    _spec('fem.deciding.dynamic_waves.why', 'by the largest side of the elements of each material; no limit is set (spec 028, D24)'),
    # the heat (spec 029)
    _spec('fem.deciding.thermal_default', 'the default of the program'),
    _spec('fem.deciding.thermal_mode', 'heat: steady or transient'),
    _spec('fem.deciding.thermal_mode.steady', 'steady, each stage its own'),
    _spec('fem.deciding.thermal_mode.transient', 'transient, each stage from the one before over its time'),
    _spec('fem.deciding.thermal_mode.why', 'the heat does not move the stresses in this version (spec 029, D17)'),
    _spec('fem.deciding.thermal_adiabatic', 'heat: the boundary without a thermal condition'),
    _spec('fem.deciding.thermal_adiabatic.value', 'adiabatic'),
    _spec('fem.deciding.thermal_adiabatic.why', 'no heat crosses it (spec 029, RF-4)'),
    _spec('fem.deciding.thermal_picard', 'heat: the tolerance (C) and the passes of the iteration of a conductivity in a table'),
    _spec('fem.deciding.thermal_picard.why', 'Picard, K with the temperatures of the pass before (spec 029, D15)'),
    _spec('fem.deciding.thermal_theta', 'heat: theta of the scheme in time'),
    _spec('fem.deciding.thermal_theta.why', '1, implicit, of order one; 1/2 of order two, but it rings after a sudden change; stable from 1/2 to 1 (Zienkiewicz and Taylor 2000, Eq. 18.13 and p. 501; spec 029, D11)'),
    _spec('fem.deciding.thermal_capacity', 'heat: the capacity'),
    _spec('fem.deciding.thermal_capacity.why', 'the consistent one may overshoot below a step of rho c e^2 / (6 k theta), and it is said; the lumped one does not (spec 029, D11)'),
    _spec('fem.deciding.thermal_steps', 'heat: the steps of a stage and how each grows over the one before'),
    _spec('fem.deciding.thermal_steps.why', 'they fix the error in time as the mesh fixes it in space (rule 9; spec 029, D11)'),
    _spec('fem.deciding.thermal_initial', 'heat: the temperature it starts from (C)'),
    _spec('fem.deciding.thermal_initial.why', 'uniform, or that of each material that gives its own, or the steady state of the first stage (spec 029, D6)'),
    _spec('fem.deciding.thermal_tensor', 'heat: the conductivity of material {material} (k2/k1 and the angle, or its table)'),
    _spec('fem.deciding.thermal_tensor.why', 'k1 along the angle from x, k2 across it; a table gives k1 at the temperature of every point (spec 029, D10)'),
    # the thermal strain (spec 030, D10, D14)
    _spec('fem.deciding.thermal_mode.why_coupled', 'the heat does not depend on the stresses, and its temperatures strain the stress analysis of every stage after the first through the expansion of the materials and the liners (spec 030, D10)'),
    _spec('fem.deciding.thermal_expansion', 'heat: the thermal expansion of material {material} (1/C)'),
    _spec('fem.deciding.thermal_liner_expansion', 'heat: the thermal expansion of liner property {property} (1/C)'),
    _spec('fem.deciding.thermal_expansion.why', 'measured from the temperature at the end of the first stage, and an element or a beam that enters is born without it; in plane strain with its component out of the plane (a free column stretches (1 + nu) alpha dT), a beam (1 + nu) alpha dT in each component; joints, bolts, geosynthetics, infinite elements and links do not expand (spec 030, D5, D7, D9)'),
    # the water that freezes (spec 033, D13, D15)
    _spec('fem.deciding.thermal_freezing_method', 'heat: the phase change'),
    _spec('fem.deciding.thermal_freezing_method.value', 'in enthalpy, by NCZ'),
    _spec('fem.deciding.thermal_freezing_method.why', 'h = C_T (T - T_ref) + rho_w L theta f, T_ref = 0 C, by implicit Euler with the capacity lumped and NCZ (Tubini, Gruber and Rigon 2021): the energy is conserved whatever the step, and a transient needs theta = 1 and the lumped capacity (spec 033, D3-D5, D14)'),
    _spec('fem.deciding.thermal_constants', 'heat: the constants of the water and of the ice (rho_w kg/m3, L J/kg, c_w and c_i J/kg/C, k_w and k_i W/m/C)'),
    _spec('fem.deciding.thermal_constants.why', 'rho_w, L, c_w and c_i: Tubini et al. (2021), Table E1; k_w and k_i: Côté and Konrad (2004), Eq. 4 (spec 033, D13)'),
    _spec('fem.deciding.thermal_freezing', 'heat: the water that freezes in material {material}'),
    _spec('fem.deciding.thermal_freezing.why', 'the curve of its unfrozen fraction and its parameters, the latent heat, the capacity and the law of its conductivity; frozen is f < 1 (spec 033, D6-D10)'),
    _spec('fem.deciding.thermal_advection', 'heat: the heat the water carries (rho_w kg/m3, c_w J/kg/C)'),
    _spec('fem.deciding.thermal_advection.why', 'C dT/dt + rho_w c_w q . grad T = div(k grad T) + Q (McKenzie, Voss and Siegel 2007, Eq. 14 without dispersion), q the Darcy velocity of the flow of the stage (of a transient flow, the one at its end), Galerkin without stabilization: where the cell Peclet number rho_w c_w |q| h / (2 k) passes 1 the temperatures may oscillate, and it is said (spec 034, D3-D9)'),
    _spec('fem.report.thermal_advection', '{stage}: the heat the water carries'),
    _spec('fem.report.thermal_advection.value', '{advection} entered with the water (J per metre, or W in a steady state); the largest cell Peclet number {peclet}'),
    _spec('fem.deciding.thermal_static', 'heat: the static temperature'),
    _spec('fem.deciding.thermal_static.why', 'no heat is solved: every stage takes the temperature given by its materials (their grid, their own, the model\'s; spec 035, D10)'),
    _spec('fem.deciding.thermal_grid', 'heat: the temperature of material {material} (grid, method, points)'),
    _spec('fem.deciding.thermal_grid.why', 'read by the core\'s ScatteredField; outside a TIN, or where a spline cannot be solved, its secondary method answers (spec 035, D7, D8)'),
    _spec('fem.deciding.thermal_joint', 'heat: the joint property {property} (insulation, conductance W/m2/C)'),
    _spec('fem.deciding.thermal_joint.why', 'the copies of the nodes of its joints stay apart in the heat; with a conductance they exchange q = h_j (T- - T+) (Zienkiewicz and Taylor 2000, Eq. 7.7b; spec 035, D3-D6)'),
    _spec('fem.deciding.thermal_n_factor', 'heat: the n-factors of thermal condition {condition} (freezing, thawing)'),
    _spec('fem.deciding.thermal_n_factor.why', 'TM 5-852-6, Section 2-4: the ground takes n_t T_a above 0 C and n_f T_a below; a ratio of seasonal indices, kept season by season, not day by day (spec 035, D9)'),
    _spec('fem.deciding.thermal_thermosyphon', 'heat: the thermosyphon {condition} (h W/m2/C, maximum C, difference C, function of h)'),
    _spec('fem.deciding.thermal_thermosyphon.why', 'it works in a step when, at its start, the air is at its maximum or colder and the ground is warmer than the air by its difference or more (spec 035, D13)'),
    _spec('fem.deciding.thermal_climate', 'heat: the climate {climate} (its values with a default)'),
    _spec('fem.deciding.thermal_climate.why', 'Saito and Šimůnek (2009): bare soil d = 0 and zH = zm = 0.001 m (Oke 1978), the stability by the Richardson number; the FAO-56 as = 0.25 and bs = 0.50; no evaporation (spec 035, D17-D19)'),
    _spec('fem.report.thermal_surface', '{stage}: the surface energy balance'),
    _spec('fem.report.thermal_surface.value', '{surface} entered by the surface balance (J per metre, or W in a steady state)'),
    _spec('fem.report.thermal_device', '{stage}: thermosyphon {condition}'),
    _spec('fem.report.thermal_device.value', 'worked in {working} of {steps} steps; {heat} entered by it (J per metre; negative: taken out)'),
    _spec('fem.report.thermal_latent', '{stage}: the latent heat'),
    _spec('fem.report.thermal_latent.value', '{latent} of the heat stored is latent (J per metre; negative where the water froze)'),
    # the reading of a record (spec 028, D17)
    _spec('fem.record.uneven', 'the interval of the record is not constant: from {least} to {most} s; it is taken as it is, straight between its points'),
    _spec('fem.record.shifted', 'the record starts at {start} s: its times are moved to start at 0'),
    _spec('fem.record.start', 'the record starts at {value} and not at 0: it acts at once'),
    _spec('fem.record.drift', 'the acceleration leaves a velocity of {value} m/s at its end (its largest is {peak} m/s): the base goes on moving at its last velocity'),
    _spec('fem.deciding.consolidation_theta', 'consolidation: theta of the scheme in time'),
    _spec('fem.deciding.consolidation_theta.why', '1, backward Euler, by default; 1/2 to 1 is stable (Zienkiewicz and Taylor 2000, Eq. 19.89; spec 019, D4)'),
    _spec('fem.deciding.consolidation_durations', 'consolidation: how long each stage lasts (s)'),
    _spec('fem.deciding.consolidation_durations.why', 'a consolidation from the time of the stage before to its own; any other stage, an instant; the loads linear in time along a stage (spec 019, D5)'),
    _spec('fem.deciding.consolidation_steps', 'consolidation: steps of time of a stage'),
    _spec('fem.deciding.consolidation_steps.why', 'the steps of the solver settings, even with every material elastic (spec 019, D4)'),
    _spec('fem.deciding.consolidation_drained', 'consolidation: where the excess drains'),
    _spec('fem.deciding.consolidation_drained.value', 'the conditions of the flow of a head or of a seepage face; the rest of the boundary, impermeable'),
    _spec('fem.deciding.consolidation_drained.why', 'spec 019, D8: a node that starts draining loses its excess in the first step'),
    _spec('fem.deciding.initial_excess', 'consolidation: the excess added at the start of each stage (kPa)'),
    _spec('fem.deciding.initial_excess.why', 'given by the user; it goes on every coupled element, over the excess of the stage before, and what it leaves out of balance goes in with the loads (spec 041, D6)'),
    _spec('fem.deciding.consolidation_solver', 'consolidation: the solution of a coupled stage'),
    _spec('fem.deciding.consolidation_solver.value', 'no line search and no regularized path'),
    _spec('fem.deciding.consolidation_solver.why', 'the rows of the water are linear and the whole correction meets them (spec 019, D12)'),
    _spec('fem.deciding.drainage', 'material {material}: drainage in an instant'),
    _spec('fem.deciding.drainage.why', 'drained by default; undrained, its excess builds up with no time (spec 019, D6)'),
    _spec('fem.deciding.fluid', 'material {material}: the water of the coupling, n and Kw (kPa)'),
    _spec('fem.deciding.fluid.incompressible', 'incompressible water (the default)'),
    _spec('fem.deciding.fluid.why', '1/M = n/Kw, the grains incompressible (alpha = 1; spec 019, D7)'),
    _spec('fem.deciding.consolidation_k', 'material {material}: permeability of the consolidation, Ks (m/s), K2/K1, angle'),
    _spec('fem.deciding.consolidation_k.none', 'none: not porous, not coupled in a consolidation'),
    _spec('fem.deciding.consolidation_k.why', 'that of its hydraulic property, saturated (spec 019, D10)'),
    # the construction by stages (spec 012, D1-D3; rule 12)
    _spec("fem.deciding.entering", "regions that enter a stage"),
    _spec("fem.deciding.entering.value",
          "unstressed; the displacement of their new nodes, after their placement"),
    _spec("fem.deciding.entering.why",
          "a stress in a new element would be a load with no cause (Zienkiewicz and Taylor "
          "2000, Eq. 2.13b; spec 012, D2)"),
    _spec("fem.deciding.stage_materials", "region at {point}: material by stage"),
    _spec("fem.deciding.stage_materials.why",
          "on a change, the stresses stay, the state variables go back to nought and the "
          "points are returned to the new surface (spec 012, D3)"),
    # the liners (spec 013)
    _spec("fem.deciding.liner_formulation", "liner property {property}: the beam"),
    _spec("fem.deciding.liner_formulation.why",
          "Euler-Bernoulli by default; the program of reference takes Timoshenko by default "
          "(spec 013, D1)"),
    _spec("fem.deciding.liner_layers", "liner property {property}: layers of its plastic "
                                       "components"),
    _spec("fem.deciding.liner_layers.why",
          "the elastic EI of n layers is 1 - 1/n^2 of that of the section (spec 013, D6)"),
    _spec("fem.deciding.liner_modulus", "liner property {property}: modulus of its components"),
    _spec("fem.deciding.liner_modulus.value", "E / (1 - nu^2), per metre"),
    _spec("fem.deciding.liner_modulus.why", "the support in plane strain (Schwartz and Einstein "
                                            "1980; spec 013, D5)"),
    _spec("fem.report.title.liners", "Liners"),
    _spec("fem.report.liner_property", "Liner property {property}"),
    _spec("fem.report.liner_property.value", "{formulation}, {layers} layers: {components}"),
    _spec("fem.report.liner_component", "E {E}, nu {nu}, {size}, strengths {strengths}, "
                                        "unit weight {gamma}"),
    _spec("fem.report.liner", "Liner {liner}"),
    _spec("fem.report.liner.value", "{property} on {boundary}, installed in {stages}; hinges "
                                    "{hinges}; ends held {ends}"),
    _spec("fem.report.support_forces", "{stage}: {owner}"),
    _spec("fem.report.link_forces.value", "N from {N_min} to {N_max} (tension positive, per metre); {slack} slack and {at_limit} at their limit, of {links}"),
    _spec("fem.report.interface", "{interface}"),
    _spec("fem.report.interface.value", "liner {liner}; joint plus {plus}, minus {minus}; installed from {stage}"),
    _spec("fem.report.pile", "{pile}"),
    _spec("fem.report.pile.value", "section {section}, shaft {shaft}; S {spacing}, D {diameter}, perimeter {perimeter}; tip {tip}; installed from {stage}"),
    _spec("fem.report.liner_forces", "{stage}: liner {liner}"),
    _spec("fem.report.liner_forces.value",
          "max |N| {N}, max |V| {V}, max |M| {M}; {yielded} of {beams} beams yielded "
          "(N compression positive)"),
    # the bolts (spec 014)
    _spec("fem.deciding.bolt_spacing", "bolt property {property}: spacing out of the plane (m)"),
    _spec("fem.deciding.bolt_spacing.why",
          "the engine works per metre: the stiffness, the forces and the interface are divided "
          "by it, and the results multiplied (spec 014, D6)"),
    _spec("fem.deciding.bolt_compression", "bolt property {property}: in compression"),
    _spec("fem.deciding.bolt_compression.value", "elastic, with no limit"),
    _spec("fem.deciding.bolt_compression.why", "the capacity is in tension only (spec 014, D4)"),
    _spec("fem.deciding.bolt_pretension", "bolt property {property}: the pretension"),
    _spec("fem.deciding.bolt_pretension.constant",
          "a constant force in its stage of installation"),
    _spec("fem.deciding.bolt_pretension.stiff", "with stiffness from its installation"),
    _spec("fem.deciding.bolt_pretension.why",
          "the constant force is the default of the program of reference (spec 014, D5)"),
    _spec("fem.deciding.bolt_plate", "bolt property {property}: plate on the head"),
    _spec("fem.deciding.bolt_plate.why",
          "with a plate the head moves with the rock; without one it may slip (spec 014, D2)"),
    # the joints (spec 015)
    _spec("fem.deciding.joint_integration", "joints: integration"),
    _spec("fem.deciding.joint_integration.value", "Newton-Cotes, at the nodes"),
    _spec("fem.deciding.joint_integration.why",
          "every pair of nodes is a point of the law, with no oscillation of the traction along "
          "a stiff joint (Schellekens and de Borst 1993; spec 015, D2)"),
    _spec("fem.deciding.joint_tension", "joints: open in tension"),
    _spec("fem.deciding.joint_tension.value",
          "no traction, no shear and no stiffness; it remembers its gap, and when its faces touch "
          "again it has its whole strength, cohesion included"),
    _spec("fem.deciding.joint_tension.why",
          "it opens at the tension cut-off of Lourenço (1996); open, the contact with a gap of "
          "Cerfontaine et al. (2015), Eqs. 2, 5 and 6; with no factor of stiffness (spec 053)"),
    _spec("fem.deciding.joint_entry", "joints: the state they enter with"),
    _spec("fem.deciding.joint_entry.value", "in equilibrium with the ground (no initial jump)"),
    _spec("fem.deciding.joint_entry.why",
          "the traction is the mean of sigma . n of the elements of its two faces (spec 015, D5)"),
    _spec("fem.deciding.joint_water", "joints: the water inside them"),
    _spec("fem.deciding.joint_water.value",
          "the pressure of the ground on their two sides (their mean where it differs); their "
          "tractions are effective"),
    _spec("fem.deciding.joint_water.why",
          "one pressure, continuous across the joint, int B^T (t - p n) (de Borst 2017, Sec. 3.1, "
          "Eq. 48; spec 036, D2)"),
    _spec("fem.deciding.joint_coupled", "joints beside ground coupled to its water"),
    _spec("fem.deciding.joint_coupled.value",
          "impermeable; they hold the mean excess of their two sides and their tractions are "
          "effective"),
    _spec("fem.deciding.joint_coupled.why",
          "t = t_d - p n (de Borst 2017, Eq. 31 and p. 13; spec 042, D26, and v0.0.218)"),
    _spec("fem.deciding.joint_stiffness", "joint property {property}: kn and ks (kPa/m)"),
    _spec("fem.deciding.joint_stiffness.why",
          "the defaults are those of the program of reference (spec 015, D9)"),
    _spec("fem.deciding.joint_closure", "joint property {property}: largest closure (m)"),
    _spec("fem.deciding.joint_closure.why",
          "kn is the stiffness with no stress and grows as the joint closes (Bandis et al. 1983)"),
    _spec("fem.deciding.joint_max_angle", "joint property {property}: phi_max (deg)"),
    _spec("fem.deciding.joint_max_angle.why",
          "arctan(tau / sigma_n) at most, as suggested by Barton and Choubey (1977) "
          "(spec 015, D6)"),
    _spec("fem.deciding.joint_ssr", "joint property {property}: reduced by the SSR"),
    _spec("fem.deciding.joint_ssr.why",
          "marked by default, as the materials; the program of reference does not reduce the "
          "joints by default (spec 015, D11)"),
    _spec("fem.deciding.joint_ends", "{joint}: ends (first, last)"),
    _spec("fem.deciding.joint_ends.why",
          "closed: its two faces are one node there; open: they part (spec 015, D3)"),
    _spec("fem.deciding.joint_ends.held",
          "a closed end on the external boundary holds the two faces together there, and carries "
          "load past the joint (spec 042, D5)"),
    # the jointed rock (spec 025)
    _spec("fem.deciding.jointed", "material {material}: families of planes of weakness "
                                  "(inclination in deg, joint property, criterion)"),
    _spec("fem.deciding.jointed.why",
          "a jointed rock: its law is the matrix, and every family slips or opens by the "
          "strength of its joint property (Jaeger, Cook and Zimmerman 2007, §4.9; spec 025, "
          "D6, D7)"),
    _spec("fem.deciding.jointed_stiffness", "material {material}: the stiffness of the planes"),
    _spec("fem.deciding.jointed_stiffness.value", "none: kn and ks of the property do not act"),
    _spec("fem.deciding.jointed_stiffness.why",
          "the planes have strength only, as the model of the catalogue (spec 025, D4)"),
    _spec("fem.deciding.jointed_scheme", "material {material}: the step of the jointed rock"),
    _spec("fem.deciding.jointed_scheme.value",
          "implicit, every mechanism at once, the first valid active set"),
    _spec("fem.deciding.jointed_scheme.why",
          "backward Euler with Koiter's rule and the search of the active set of de Souza Neto "
          "et al. (2008, Box 16.3), the matrix's own return inside; with a non-associated flow "
          "the set may not be unique and its order is a decision (spec 025, D5); integrated by "
          "the reference in Python, also when the engine is Rust"),
    _spec("fem.deciding.infinite", "infinite boundary: its sides and its pole"),
    _spec("fem.deciding.infinite.why",
          "mapped elements with a 1/r decay (Zienkiewicz and Taylor 2000, §9.13), elastic; they hold what a fixed boundary would (spec 016, D1-D3)"),
    _spec("fem.deciding.interface_entry", "structural interfaces: the state their joints enter with"),
    _spec("fem.deciding.interface_entry.why",
          "with the traction of the ground; none where the liner faces an excavation (spec 016, D9)"),
    _spec("fem.deciding.pile", "{pile}: spacing S (m), perimeter (m), shaft factor perimeter / (2 S)"),
    _spec("fem.deciding.pile.why",
          "the engine works per metre out of the plane: the section, the tip and the head force are divided by S, the shaft scaled (spec 016, D7)"),
    _spec("fem.deciding.geosynthetic", "liner property {property}: geosynthetic J (kN/m), strength (kN/m)"),
    _spec("fem.deciding.geosynthetic.why",
          "no bending, tension only; J has no default: it moves the result (spec 016, D5; P22)"),
    _spec("fem.report.title.joints", "Joints"),
    _spec("fem.report.joint_property", "Joint property {property}"),
    _spec("fem.report.joint_property.value",
          "{criterion}: kn {kn}, ks {ks} kPa/m; {strength}; reduced by the SSR {ssr}"),
    _spec("fem.report.joint", "{joint}"),
    _spec("fem.report.joint.value",
          "{property}, {vertices} vertices, ends {ends}; installed in {stages}, slipping in "
          "{slips}"),
    _spec("fem.report.joint_xfem", "{joint}, XFEM"),
    _spec("fem.report.joint_xfem.value",
          "represented {represented} of {drawn} m; {cut} elements cut, {copies} nodes with copies; "
          "taken through {through} corners of the mesh nearer than {near} of an element; "
          "slivers joined {merged} (tau {tau}); Newton-Cotes at the ends of each stretch"),
    _spec("fem.report.joint_values", "{stage}: {joint}"),
    _spec("fem.report.joint_values.value",
          "max sigma_n {sigma_n} (compression positive), max |tau| {tau}; {slipping} pairs "
          "slipping and {open} open of {points}"),
    _spec('fem.report.title.consolidation', 'Consolidation'),
    _spec('fem.report.title.thermal', 'Heat'),
    _spec('fem.report.thermal_mode', 'The thermal analysis'),
    _spec('fem.report.thermal_stage', '{stage}: the heat'),
    _spec('fem.report.thermal_stage.value', 'temperature from {low} to {high} C, converged {converged}, {steps} steps; stored {stored}, entered by the temperatures {fixed}, by convection {convection}, by fluxes {flux}, by sources {source} (J per metre, or W in a steady state)'),
    _spec('fem.report.thermal_warning', '{stage}: a warning of the heat'),
    _spec('fem.report.thermal_expansion', 'The thermal expansion of {owner}'),
    _spec('fem.report.thermal_expansion.value', '{alpha} 1/C, from the temperature at the end of the first stage (spec 030)'),
    _spec('fem.report.thermal_strain', '{stage}: the thermal strain'),
    _spec('fem.report.thermal_strain.value', 'from {low} to {high} since the end of the first stage'),
    _spec('fem.report.consolidation_stage', '{stage}: consolidation and time (s)'),
    _spec('fem.report.consolidation_stage.value', '{consolidation}; time {time}'),
    _spec('fem.report.consolidation_result', '{stage}: the coupling'),
    _spec('fem.report.consolidation_result.value', 'lasted {duration} s, theta {theta}, {coupled} elements coupled, largest excess {excess}'),
    _spec('fem.report.consolidation_degree', '{stage}: degree of consolidation U, by the dissipation of the excess'),
    _spec('fem.report.consolidation_degree.value', '{degree}, from the start of stage {since}'),
    _spec('fem.report.consolidation_degree.none', 'none: stage {since} starts without excess'),
    _spec("fem.report.title.flow", "Flow"),
    _spec("fem.report.flow_condition", "Flow condition {condition}"),
    _spec("fem.report.flow_condition.value",
          "{kind} on {where}; values {values}; stages {stages}; seepage face {face}"),
    _spec("fem.report.flow_stage", "{stage}: flow"),
    _spec("fem.report.flow_stage.value",
          "converged {converged} in {iterations} passes (solved in stage {solved_in}); in "
          "{inflow}, out {outflow}, imbalance {imbalance} m3/s per metre; {face} nodes of the "
          "seepage face held at P = 0; {cut} points with suction cut; conditions ignored: "
          "{ignored}; total heads over the ground where no water table ponds: {ponding}"),
    _spec("fem.report.flow_warning", "{stage}: the flow says"),
    _spec("fem.report.flow_transient", "{stage}: the transient"),
    _spec("fem.report.flow_transient.value",
          "time {time} s ({span} s in the stage), {steps} time steps of {dt} s; water stored "
          "{stored} m3 per metre, {change} in the stage"),
    _spec("fem.report.flow_suction", "{stage}: points whose suction a chi takes"),
    _spec("fem.report.flow_section", "{stage}: flux across the section {section} "
                                     "(m3/s per metre, positive to its left)"),
    _spec("fem.report.title.bolts", "Bolts"),
    _spec("fem.report.bolt_property", "Bolt property {property}"),
    _spec("fem.report.bolt_property.value",
          "{kind}: E {E}, area {area}, capacity {capacity}, residual {residual}, spacing "
          "{spacing}, interface {interface}, pretension {pretension}"),
    _spec("fem.report.bolt", "Bolt {bolt}"),
    _spec("fem.report.bolt.value", "{property} from {head} to {tail}, installed in {stages}"),
    _spec("fem.report.bolt_forces", "{stage}: bolt {bolt}"),
    _spec("fem.report.bolt_forces.value",
          "max N {N} (tension positive); {limit} of {bars} bars at their limit; {slipping} of "
          "{points} points of its interface slipping"),
    _spec("fem.deciding.released", "region at {point}: excavation force released by stage"),
    _spec("fem.deciding.released.why",
          "the rest is held on its boundary: the wall pressure brought down from the initial "
          "one (Alcoverro 2009; spec 012, D1)"),
    # the strength reduction (spec 009, T9)
    _spec("fem.deciding.ssr_stage", "SSR: stage"),
    _spec("fem.deciding.ssr_stage.last", "the last, {stage}"),
    _spec("fem.deciding.ssr_stage.why",
          "every trial solves it again from the end of the stage before (spec 009, D4)"),
    _spec("fem.deciding.ssr_mode", "SSR: search mode"),
    _spec("fem.deciding.ssr_initial", "SSR: first factor"),
    _spec("fem.deciding.ssr_step", "SSR: step"),
    _spec("fem.deciding.ssr_tolerance", "SSR: tolerance of the factor"),
    _spec("fem.deciding.ssr_final", "SSR: last factor of the sweep"),
    _spec("fem.deciding.ssr_f_min", "SSR: smallest factor"),
    _spec("fem.deciding.ssr_f_max", "SSR: largest factor"),
    _spec("fem.deciding.ssr_max_trials", "SSR: most trials"),
    _spec("fem.deciding.ssr_default", "the program's default (spec 009, D1 and D2)"),
    # the probabilistic analysis in the report (spec 027, D19)
    _spec("fem.report.title.statistics", "Probabilistic analysis"),
    _spec("fem.report.statistics.not_calculated", "not calculated"),
    _spec("fem.report.statistics.method", "Method"),
    _spec("fem.report.statistics.samples", "Samples"),
    _spec("fem.report.statistics.samples.value",
          "{computed} of {planned} computed: {complete} complete, {incomplete} with a stage "
          "that did not converge, {invalid} that the program does not take; in {workers} "
          "processes"),
    _spec("fem.report.statistics.cancelled", "stopped before its end"),
    _spec("fem.report.statistics.failed", "Sample {sample}"),
    _spec("fem.report.statistics.factor", "Factor of the strength reduction"),
    _spec("fem.report.statistics.no_factor", "no factor to combine"),
    _spec("fem.report.statistics.factor.value", "mean {mean}, standard deviation {std} ({n} "
                                                "samples with a factor)"),
    _spec("fem.report.statistics.pf_normal", "Probability of failure (F < 1), normal"),
    _spec("fem.report.statistics.pf_fraction", "Probability of failure (F < 1), fraction"),
    _spec("fem.report.statistics.pf.value", "{pf} %, by the {method}"),
    _spec("fem.report.statistics.pf_normal.method",
          "normal distribution of the mean and the standard deviation of the factors"),
    _spec("fem.report.statistics.pf_fraction.method",
          "fraction of the samples below the threshold"),
    # the probabilistic analysis (spec 027, D8, D10, D13, D14)
    _spec("fem.deciding.statistics_method", "Probabilistic: method"),
    _spec("fem.deciding.statistics_method.why",
          "point estimates: Rosenblueth's two points, 2^n calculations (Rosenblueth 1975); Monte Carlo and "
          "the Latin hypercube: the core's sampling (spec 027, D1, D2)"),
    _spec("fem.deciding.statistics_samples", "Probabilistic: samples"),
    _spec("fem.deciding.statistics_seed", "Probabilistic: seed of the generator"),
    _spec("fem.deciding.statistics_points", "Probabilistic: points of the sensitivity"),
    _spec("fem.deciding.statistics_default", "the program's default (spec 027, D11, D13, D14)"),
    _spec("fem.deciding.statistics_deviation", "Probabilistic: standard deviation of an output"),
    _spec("fem.deciding.statistics_deviation.population",
          "of the population, with weights 1/2^n (Rosenblueth 1975, Eq. 1)"),
    _spec("fem.deciding.statistics_deviation.sample", "of the sample, with n - 1"),
    _spec("fem.deciding.statistics_deviation.why", "the definition of spec 027, D8"),
    _spec("fem.deciding.statistics_variable", "Probabilistic: {variable}"),
    _spec("fem.deciding.statistics_variable.value",
          "mean {mean} (the model's), {distribution}, sigma {std}, from -{low} to +{high}"),
    _spec("fem.deciding.statistics_variable.point",
          "mean {mean} (the model's), sigma {std}: mean - sigma and mean + sigma"),
    _spec("fem.deciding.statistics_variable.swept",
          "from {low} to {high} (the mean {mean}, the model's), the others at their means"),
    _spec("fem.deciding.statistics_variable.why",
          "the point estimates read the mean and sigma only; Monte Carlo and the Latin "
          "hypercube truncate by the relative limits (spec 027, D4, D9)"),
    _spec("fem.deciding.statistics_correlation", "Probabilistic: correlation of {variable}"),
    _spec("fem.deciding.statistics_correlation.value", "{rho} with {other}, by ranks"),
    _spec("fem.deciding.statistics_correlation.weights",
          "{rho} with {other}, by Rosenblueth's weights (1975, Fig. 1)"),
    _spec("fem.deciding.statistics_correlation.why",
          "the core's reordering by ranks keeps each marginal (spec 027, D9)"),
    _spec("fem.deciding.ssr_criterion", "SSR: failure of a trial"),
    _spec("fem.deciding.ssr_criterion.value",
          "the stage does not converge with the calculation settings"),
    _spec("fem.deciding.ssr_criterion.why",
          "the criterion of spec 007 (de Souza Neto et al. 2008, 7.5.3; Griffiths and Lane "
          "1999, p. 391): spec 009, D3"),
    _spec("fem.deciding.ssr_rules", "SSR: what is reduced"),
    _spec("fem.deciding.ssr_rules.value",
          "c / F, tan(phi) / F, tan(psi) / F; sigma_t / max(F, 1); the residual values by the "
          "same F; Drucker-Prager matched again"),
    _spec("fem.deciding.ssr_rules.why",
          "Griffiths and Lane (1999), Eqs. 4-5; Sysala et al. (2021), Eq. 2.1; the tension cut-off "
          "and the residual values, no source (spec 009, D5, D6, D8, D10)"),
    _spec("fem.deciding.ssr_material", "material {material}: reduced in the SSR"),
    _spec("fem.deciding.ssr_material.why", "its mark (spec 009, D11)"),
    _spec("fem.deciding.ssr_material.elastic",
          "elastic: it has no strength to reduce (spec 009, D11)"),
    _spec("fem.deciding.ssr_dilatancy", "material {material}: SSR with psi < phi"),
    _spec("fem.deciding.ssr_dilatancy.why",
          "the factor may not be unique and depends on the mesh; a trial that does not converge is tried again by the regularized path, which does not converge above the associated factor (spec 009, D7; spec 011)"),
    _spec("fem.deciding.ssr_residual", "material {material}: SSR with residual values"),
    _spec("fem.deciding.ssr_residual.why",
          "reduced by the same F, with no source read; the factor depends on the mesh and on "
          "the path (spec 009, D10)"),
    _spec("fem.deciding.ssr_areas", "SSR: elements elastic in the trials ({areas} areas of {kind})"),
    _spec("fem.deciding.ssr_areas.why",
          "with areas of search, the elements wholly outside every one; with areas of "
          "exclusion, those wholly inside one: the factor is that of the zone, with the rest "
          "elastic (spec 009, D12)"),
]

# the warnings of the heat, whose sentences are the engine's (spec 040, D11)
REPORT_MESSAGES = {**{s.code: s for s in _ENTRIES}, **WARNINGS}


def thermal_warnings(notes: dict) -> list:
    """The warnings of the heat of a stage, from the notes of its results:
    each with its code, or the sentence alone when the file is from before
    v0.0.203 (or the code is not known)."""
    said = list(notes.get("warnings") or [])
    codes = list(notes.get("warning_codes") or [])
    return [say(codes[k][0], **codes[k][1])
            if k < len(codes) and codes[k][0] in REPORT_MESSAGES else w
            for k, w in enumerate(said)]


def say(code: str, **args):
    """The line ``code`` of :data:`REPORT_MESSAGES` with ``args``."""
    return coded(REPORT_MESSAGES, code, **args)


def part(code: str, **args) -> dict:
    """The line ``code`` as the value of another line's field."""
    return as_nested(say(code, **args))


def word(key: str):
    """A word of the report (yes, closed, solved...), or the key itself
    when it is not one (an id the user gave)."""
    code = f"fem.report.word.{key}"
    return part(code) if code in REPORT_MESSAGES else key
