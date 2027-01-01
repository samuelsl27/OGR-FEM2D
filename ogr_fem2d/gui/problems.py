# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
A problem of the model, said in the reader's language (spec 006, decided on
2026-11-25; rule 2).

A problem (``model.problems``) is a rule, where, and an English message;
the rule is the stable key the interface translates by (``api/messages``).
Here each rule of the model and of its regions has its sentence, which says
what is wrong and how to go on, and ``where`` is said with the words of the
program's objects in the reader's language (a boundary, a material, a
stage...), its ids and coordinates as they are. A rule without its sentence
keeps the English message (a test holds every rule of the model to one).

Author: Samuel Sáez López
"""
from __future__ import annotations

import re

from ogr_ui.i18n import tr

#: rule -> what it means for the user, and how to go on
RULE_TEXT = {
    "analysis": "The kind of analysis is not one the program knows.",
    "units": "The unit system is not one the program knows.",
    "boundary": "A boundary is not well formed: draw it again.",
    "boundary_id": "Two boundaries share an id, or one has none.",
    "segment_attr": "An arc or the divisions of a segment are not well given.",
    "external": "A model has exactly one external boundary: Boundaries > Add External.",
    "left_of_axis": "In axisymmetry the model lies on x ≥ 0: move the vertex, or choose plane "
                    "strain.",
    "material": "A material is not well given: Properties > Define Materials.",
    "material_id": "Two materials share an id, or one has none.",
    "stage": "A stage is not well given: Analysis > Project Settings.",
    "assignment": "An assignment is not well given: Properties > Assign Properties.",
    "released": "The fraction of an excavation released is not well given: Loading > "
                "Excavation Relaxation.",
    "field": "The field stress is not well given: Loading > Field Stress.",
    "default_restraint": "The default restraint of the external is not one the program knows.",
    "condition": "A condition is not well given: Displacements.",
    "load": "A load is not well given: Loading.",
    "mesh": "The mesh is not well formed: Mesh > Discretize and Mesh.",
    "solver": "A calculation setting is not well given: Analysis > Calculation Settings.",
    "ssr": "The strength reduction is not well given: Analysis > Strength Reduction.",
    "ssr_area": "An area of the strength reduction is not well given: a closed polygon that "
                "does not cross itself, and areas of one kind only.",
    "ssr_material": "The strength reduction has nothing it can reduce: mark a plastic material "
                    "that is not Hoek-Brown (Properties > Define Materials) or a joint property "
                    "that is not elastic (Properties > Joint Properties), and leave Hoek-Brown "
                    "unmarked.",
    "water_surface": "A water table or piezometric line is not well given: two vertices or more, "
                     "with x growing (or falling) from one to the next: Groundwater.",
    "water": "The water of a material or of the model is not well given: Groundwater.",
    "grid": "The grid of pressures is not well given: Groundwater.",
    "liner_property": "A liner property is not well given: its components need E, ν and a thickness "
                      "(or an area and an inertia), and the J of a geosynthetic counts only with "
                      "Geosynthetic chosen in Beam: Support > Liner Properties.",
    "liner": "A liner is not well given: Support > Liners.",
    "bolt_property": "A bolt property is not well given: Support > Bolt Properties.",
    "bolt": "A bolt is not well given: Support > Edit Bolt.",
    "joint_property": "A joint property is not well given: Properties > Joint Properties.",
    "joint": "A joint is not well given: Properties > Joints.",
    "joint_network": "A joint network is not well given: Boundaries > Joint Networks.",
    "interface": "A structural interface is not well given: Properties > Structural Interfaces.",
    "pile": "A pile is not well given: Properties > Piles.",
    "infinite": "The infinite boundary is not well given: Boundaries > Infinite Boundary.",
    "hydraulic": "The hydraulic property of a material is not well given: Groundwater > "
                 "Hydraulic Property (Flow).",
    "flow_condition": "A flow condition is not well given: Groundwater > Flow Conditions.",
    "flow": "The settings of the flow are not well given: Groundwater > Flow Settings.",
    "discharge_section": "A discharge section is not well given: Groundwater > Discharge "
                         "Sections.",
    # spec 037 (D17)
    "annotation": "An annotation is not well given: Tools > Delete Annotation, and draw it "
                  "again.",
    "consolidation": "The coupling to the pore water is not well given: Groundwater > Drainage "
                     "and Pore Water, Analysis > Stages, or Analysis > Settings.",
    "crack": "A tension crack or its water is not well given: Boundaries > Add Tension Crack "
             "or Tension Crack Water.",
    "variation": "A variation with depth is not well given: Properties > Define Materials > "
                 "Variation with Depth.",
    # a warning (md.WARNINGS): said, and the calculation goes on (spec 039, D14)
    "young_steep": "Its E changes more than ten times within one element, and the mesh may not "
                   "resolve it: the settlement may depend on the mesh and the stresses may "
                   "oscillate. Give the surface an E of its own (Properties > Define Materials > "
                   "Variation with Depth) or refine the mesh there (Mesh > Mesh Setup).",
    "seismic": "A seismic coefficient is not a number: Loading > Seismic Loading.",
    "quadrilaterals": "With quadrilaterals the model cannot have joints, interfaces, piles, an "
                      "infinite boundary, bolts, liners, flow or consolidation: Mesh > Mesh "
                      "Setup, triangles.",
    "anisotropic": "An anisotropic material cannot vary with depth, be undrained, consolidate "
                   "or touch an infinite boundary: Properties > Define Materials, an isotropic "
                   "law.",
    "duncan_chang": "A Duncan-Chang material cannot vary with depth, be undrained, consolidate, "
                    "touch an infinite boundary or take part in a strength reduction: "
                    "Properties > Define Materials, another law, or Analysis > Strength Reduction.",
    "cam_clay": "A Cam-Clay material cannot vary with depth, be undrained, consolidate, touch an "
                "infinite boundary or take part in a strength reduction: Properties > Define "
                "Materials, another law, or Analysis > Strength Reduction.",
    "strain_hardening": "A hardening-softening material cannot vary with depth, be undrained, "
                        "consolidate or take part in a strength reduction: Properties > Define "
                        "Materials, another law, or Analysis > Strength Reduction.",
    "hardening_soil": "A Hardening Soil material cannot vary with depth, be undrained, "
                      "consolidate or be reduced in a strength reduction: Properties > Define "
                      "Materials (take it out of the reduction), another law, or Analysis > "
                      "Strength Reduction.",
    "dynamic": "The dynamic stages go last, each with the time of its end, and need the step of "
               "time (Dynamic > Dynamic Settings); a dynamic load follows a function of time that "
               "exists, and the boundaries that absorb go on the outside of the ground. They do not "
               "go with consolidation, undrained materials, a transient flow or an infinite "
               "boundary.",
    "thermal": "The thermal analysis needs, in every material of the domain, its conductivity "
               "(and in a transient its heat capacity), the initial temperature of a transient "
               "that starts from it, and the time of every stage of a transient; a thermal "
               "condition goes on a stretch or at a vertex of the model, with a value in every "
               "stage: Thermal > Thermal Settings, Thermal > Thermal Properties, Thermal > "
               "Thermal Conditions.",
    "statistics": "The probabilistic analysis needs random variables of parameters the model "
                  "uses, each with the scatter its method reads (a standard deviation, or the "
                  "relative limits), and correlations within one object: Statistics > Random "
                  "Variables, or Statistics > Probabilistic Settings.",
    "jointed_rock": "A jointed rock needs one to three families with a joint property that "
                    "exists and has a strength, an elastic, Mohr-Coulomb or Hoek-Brown matrix, "
                    "plane strain, and cannot vary with depth, be undrained or consolidate: "
                    "Properties > Define Materials, Properties > Joint Properties, or another law.",
    "ubiquitous": "The ubiquitous joints need up to three families with a joint property that "
                  "exists and has a strength: Joints > Ubiquitous Joints in the interpretation.",
    "mesh_stale": "The mesh is of another geometry or other settings: Mesh > Discretize and "
                  "Mesh.",
    "material_incomplete": "A material has no E or no ν, which the calculation needs: "
                           "Properties > Define Materials.",
    "arc": "An arc is not well given: its centre must make an arc of its segment.",
    "segment_conflict": "Two boundaries share a segment with different attributes.",
    "crossing": "Two boundaries cross where neither has a vertex.",
    "dangling": "A boundary ends inside the model without meeting another.",
    "outside_external": "A boundary goes outside the external.",
    "region_unassigned": "A region has no material yet: Properties > Assign Properties.",
    "region_twice": "A region has two assignments: keep one.",
    "assignment_outside": "An assignment point is in no region.",
}

# the rules of the mesher that a user meets: the settings of Mesh Setup and the
# regions of a mapped mesh (spec 040, D9; until v0.0.203 they were said in English)
RULE_TEXT.update({
    "mesh_kind": "The kind of mesh is not one the program knows: Mesh > Mesh Setup.",
    "element_kind": "The element does not go with this mesh: quadrilaterals are only of a mapped "
                    "mesh: Mesh > Mesh Setup.",
    "quality_bound": "The quality bound B is not one the mesher takes (√2 or more, and only in a "
                     "graded or uniform mesh): Mesh > Mesh Setup.",
    "uniform_size": "The size of the elements is missing or is not well given: «Element size» or "
                    "«Number of elements» in Mesh > Mesh Setup.",
    "max_size": "The largest size is not a length above 0, or is not of this kind of mesh: Mesh > "
                "Mesh Setup.",
    "graded_nodes": "The number of nodes of the boundaries is missing or is not enough: «Nodes on "
                    "the external» (or «Nodes on the excavations») in Mesh > Mesh Setup.",
    "window": "A refinement window is not well given: Mesh > Mesh Setup.",
    "mapped_region": "A mapped mesh needs regions of four sides and no hole: divide this one into "
                     "blocks with material boundaries, or choose a graded mesh in Mesh > Mesh "
                     "Setup.",
    "mapped_divisions": "The opposite sides of a block of a mapped mesh take the same divisions, "
                        "and two sides here have others: Mesh > Segment Divisions.",
})

#: where a message says more than its rule: its datum and the dialog where it is given,
#: with its numbers (spec 040, D9): rule -> (what the message says, the sentence)
SAID = {
    "field": (
        (re.compile(r"y = (\S+) is above the surface (\S+)$"),
         "A point of the model, at y = %s m, is above the surface of the field stress, %s m: give "
         "the surface of the ground in Loading > Field Stress."),
        (re.compile(r"needs its K and Kz"),
         "The field stress with the real ground surface needs the K and the Kz of the material: "
         "Properties > Define Materials."),
        (re.compile(r"weighs saturated is not taken"),
         "With the real ground surface, a material whose water comes from the finite-element flow "
         "cannot weigh saturated: Properties > Define Materials.")),
    "liner_property": (
        (re.compile(r"no axial stiffness J yet"),
         "A geosynthetic needs its stiffness J: Support > Liner Properties."),
        (re.compile(r"component (\d+) has no E or nu yet"),
         "Its component %s has no E or no ν. Give them or, when it is a geosynthetic, choose "
         "Geosynthetic in Beam: Support > Liner Properties.")),
    "assignment_outside": (
        (re.compile(r"lies in no region with an assignment$"),
         "This region has no material yet: assign one to it first, in Properties > Assign "
         "Properties."),),
    "mesh": (
        (re.compile(r"^the model has no mesh$"),
         "The model has no mesh yet: Mesh > Discretize and Mesh."),),
}

#: the words a problem names the model's objects with, as the reader says them
_WHERE = (
    (re.compile(r"^the region with outline through (.*)$"), "the region with outline through %s"),
    (re.compile(r"^segment (\S+) of boundary (.*)$"), "segment %s of boundary %s"),
    (re.compile(r"^boundary (.*)$"), "boundary %s"),
    (re.compile(r"^material (.*), point (\(.*\))$"), "material %s, at %s"),
    (re.compile(r"^material (.*)$"), "material %s"),
    (re.compile(r"^stage (.*)$"), "stage %s"),
    (re.compile(r"^assignment at (.*)$"), "assignment at %s"),
    (re.compile(r"^condition (.*)$"), "condition %s"),
    (re.compile(r"^load (.*)$"), "load %s"),
    (re.compile(r"^stratum (.*)$"), "stratum %s"),
    (re.compile(r"^point (.*)$"), "point %s"),
    (re.compile(r"^solver, (.*)$"), "the calculation settings, %s"),
    (re.compile(r"^ssr, (.*)$"), "the strength reduction, %s"),
    (re.compile(r"^ssr area (.*)$"), "the strength reduction area %s"),
    (re.compile(r"^water surface (.*)$"), "the water surface %s"),
    (re.compile(r"^water, (.*)$"), "the water settings, %s"),
    (re.compile(r"^flow condition (.*)$"), "flow condition %s"),
    (re.compile(r"^flow, (.*)$"), "the flow settings, %s"),
    (re.compile(r"^discharge section (.*)$"), "discharge section %s"),
)
_PLAIN = {"model": "the model", "settings": "the mesh settings",
          "field stress": "the field stress", "mesh": "the mesh",
          "solver": "the calculation settings", "ssr": "the strength reduction",
          "ssr areas": "the strength reduction areas", "water": "the water settings",
          "water surface": "a water surface", "water grid": "the grid of pressures",
          "flow": "the flow settings"}


def where_text(where: str) -> str:
    where = where.split(" [mesher: ")[0]
    for pattern, template in _WHERE:
        found = pattern.match(where)
        if found:
            return tr(template) % found.groups()
    return tr(_PLAIN[where]) if where in _PLAIN else where


def what_text(problem: dict) -> str:
    """What is wrong and where it is put right, in the reader's language:
    the sentence of its message when there is one (``SAID``), or its rule's."""
    rule, message = problem.get("rule", ""), str(problem.get("message", ""))
    for pattern, template in SAID.get(rule, ()):
        found = pattern.search(message)
        if found:
            return tr(template) % found.groups() if found.groups() else tr(template)
    return tr(RULE_TEXT[rule]) if rule in RULE_TEXT else message


def problem_text(problem: dict) -> str:
    """``where: what``, in the reader's language."""
    return f"{where_text(problem.get('where', ''))}: {what_text(problem)}"


def first_text(problems: list) -> str:
    """The first of ``problems`` and how many more there are, for the
    status bar; the rest is in Analysis > Check Model (spec 040, D7)."""
    text = problem_text(problems[0])
    if len(problems) > 1:
        text += " " + tr("(and %d more: Analysis > Check Model)") % (len(problems) - 1)
    return text


_BOUNDARY = re.compile(r"boundary '([^']*)'")
_POINT = re.compile(r"\((-?[\d.e+-]+), (-?[\d.e+-]+)\)")
_ITEM = re.compile(r"^(condition|load|liner|flow condition|thermal condition|discharge section) "
                   r"(\d+)")


def target(m, where: str):
    """What of the model ``where`` names, to show it: ``("boundary", id)``
    or ``("point", (x, y))``; None for what is not at one place."""
    found = _BOUNDARY.search(where)
    if found and m.boundary(found.group(1)) is not None:
        return "boundary", found.group(1)
    found = _ITEM.match(where)
    if found:
        lists = {"condition": m.conditions, "load": m.loads, "liner": m.liners,
                 "flow condition": m.flow_conditions, "thermal condition": m.thermal_conditions,
                 "discharge section": ()}[found.group(1)]
        k = int(found.group(2))
        x = lists[k] if k < len(lists) else None
        span = getattr(x, "span", None) or getattr(x, "target", None)
        bid = getattr(span, "boundary", None)
        if bid is not None and m.boundary(bid) is not None:
            return "boundary", bid
        at = getattr(x, "vertex", None) or getattr(x, "point", None)
        return None if at is None else ("point", (float(at[0]), float(at[1])))
    found = _POINT.search(where)
    return None if found is None else ("point", (float(found.group(1)), float(found.group(2))))
