# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
From the model to the input of the mesher and of the engine (spec 004,
RF-11, RF-12, D3).

* ``to_mesh_input(m)``: the geometry of ``regions`` as a ``MeshInput`` of
  spec 003. Its "material" of every region is THE INDEX OF THE REGION: the
  mesh is of the geometry, not of the materials (D3), and the material of
  every element in every stage is put by ``to_engine``. The order is the
  canonical one of ``regions``; the segment attributes (arc, divisions,
  excavation) follow the order of the segments. The same model gives the
  same input, bit for bit.
* ``mesh(m)``: the model with its mesh (``mesher.mesh`` of that input) and
  the fingerprint of the input it came from (``source``).
* ``to_engine(m)``: the ``EngineModel``: the stored mesh, one engine
  material per material of the model (in its order), the material of every
  element from its region's assignment, the stages (``conditions``,
  ``loads``), the initial stresses and self weights (``field``). The solver
  settings of every stage are those of the model (``Model.solver``, spec
  007, D9), but for the steps of a model whose materials are all elastic:
  one, whatever the model says (spec 007, T7, decision of the owner of
  2026-11-29). In elasticity the steps do not move the number
  (tests/test_solver_settings_v0016.py: 1, 5 and 20 steps end at the same
  place to 1e-12), and the 20 of the default would cost 20 updates of every
  point for nothing. It refuses:

  - a model without a mesh, or with the mesh of another model (its
    ``source`` is not the fingerprint of the mesher input of the model
    now; RF-11). Changing a material, a stage, a condition or a load does
    not make the mesh another model's;
  - a material without E or nu (D16).
* ``ssr_input(m)`` (spec 009, T9): what the strength reduction of the
  model gives the engine's ``strength_reduction.run``: its stage, its
  settings, which material is reduced (D11) and which element is elastic
  in the trials (``area_mask``, D12), and how many processes (D18). It
  refuses what the SSR cannot reduce (``model.ssr_material_problems``).

Errors name the objects of the model (RF-12): the problems of the mesher
(points, segments, regions by their indices) and of the engine (elements,
nodes, materials and stages by theirs) are written again with the boundary,
the vertex, the region, the material or the stage they come from, the
original kept after it.

Author: Samuel Sáez López
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, replace

import math

from ogr_core.materials import calculate_hoek_brown

from ..engine import model as em
from ..engine import topology as tp
from ..engine.reference.drucker_prager import DruckerPrager
from ..engine.reference.anisotropic import ELASTIC_LAWS
from ..engine.reference.elastic import Elastic
from ..engine.reference.hoek_brown import HoekBrown
from ..engine.reference.hoek_brown_tension import HoekBrownTension
from ..engine.reference.mohr_coulomb import MohrCoulomb
from ..engine.reference.power_curve import PowerCurve
from ..engine.reference import jointed_rock as _jointed
from ..mesh import geometry as g
from ..mesh import mesher
from . import bolts, conditions, field, fingerprint, infinite, interfaces, joints, liners, loads
from . import cracks, variations
from . import dynamic as dynamics
from . import flow as fl
from . import water
from . import model as md
from . import regions
from . import terrain


@dataclass(frozen=True)
class Context:
    """The model with its geometry and its mesh, and the maps between them
    that conditions and loads need."""
    model: md.Model
    geometry: regions.Geometry
    mesh: md.StoredMesh
    #: (boundary id, segment index) -> index of the segment in the geometry
    segment_of: dict
    #: index of the segment in the geometry -> its mesh boundary
    mesh_boundary: tuple
    #: the XFEM joints laid on the mesh (spec 031; model/xfem.XfemMesh), or
    #: None; ``mesh`` has then their copies and its elements renumbered
    xfem: object = None

    def segments_of_span(self, span: md.Span) -> list[int]:
        b = self.model.boundary(span.boundary)
        return [self.segment_of[(b.id, k)] for k in md.span_indices(b, span)]

    def node_of(self, vertex) -> int:
        """The node of a vertex: the point i of the mesher input is node i."""
        return self.geometry.points.index((float(vertex[0]), float(vertex[1])))

    def nodes_of(self, vertex) -> list[int]:
        """The node of a vertex and its copies (spec 015: a node a joint
        splits; a condition there holds every copy)."""
        n = self.node_of(vertex)
        out = [n, *self.mesh.copies.get(n, ())]
        if self.xfem is not None:
            # the copies of an XFEM joint whose piece borders a side of the
            # mesh's boundary through the node (spec 031, D25)
            en = self.xfem.enrichment
            outer = conditions.outer_sides(self)
            out += [c for c, sides in en.borders if c != n and en.origin[c] == n
                    and sides & outer]
        return out

    def active_elements(self, k: int) -> tuple[bool, ...]:
        excavated = [self.model.assignments[r.assignment].excavated[k]
                     for r in self.geometry.regions]
        return tuple(not excavated[r] for r in self.mesh.element_region)

    def element_materials(self, k: int, index: dict) -> tuple[int, ...]:
        """The engine's material of every element in stage ``k`` (spec 012,
        D3), by the model's order of materials."""
        region = [index[self.model.assignments[r.assignment].material_in(k)]
                  for r in self.geometry.regions]
        return tuple(region[r] for r in self.mesh.element_region)

    def held(self, k: int) -> tuple[float, ...] | None:
        """The fraction of the excavation force held by every element at the
        end of stage ``k`` (spec 012, D1): 1 - the region's fraction
        released where it is excavated; None when nothing is held."""
        region = []
        for r in self.geometry.regions:
            a = self.model.assignments[r.assignment]
            region.append(1.0 - a.released_in(k) if a.excavated[k] else 0.0)
        if not any(region):
            return None
        return tuple(region[r] for r in self.mesh.element_region)

    def regions_of(self, elements) -> list:
        """The points of the assignments of the regions that hold
        ``elements`` (spec 012, D7), in the order of the assignments."""
        found = {self.geometry.regions[self.mesh.element_region[e]].assignment
                 for e in elements}
        return [self.model.assignments[a].point for a in sorted(found)]


# ------------------------------------------------------------- the mesher
def to_mesh_input(m: md.Model) -> g.MeshInput:
    geo = regions.build(m)
    rs = tuple(g.Region(r.outline, r.holes, material=k) for k, r in enumerate(geo.regions))
    specs = tuple(g.SegmentSpec(s.a, s.b, arc=g.Arc(s.arc) if s.arc is not None else None,
                                divisions=s.divisions, excavation=s.excavation,
                                growth=s.growth)
                  for s in geo.segments
                  if s.arc is not None or s.divisions is not None or s.excavation)
    return g.MeshInput(m.analysis, geo.points, rs, specs, m.mesh_settings,
                       joints.mesh_joints(m, geo))


def source_of(m: md.Model) -> str:
    """The fingerprint of the mesher input of ``m`` (D3)."""
    return fingerprint.mesh_source(to_mesh_input(m))


def _json_normal(value):
    """A value as it comes back from the file (lists, not tuples)."""
    return json.loads(json.dumps(value))


def mesh(m: md.Model) -> md.Model:
    """``m`` with the mesh of its geometry and mesh settings."""
    mi = to_mesh_input(m)
    geo = regions.build(m)
    try:
        out = mesher.mesh(mi)
    except g.MeshInputError as err:
        raise md.ModelError([_name_mesh_problem(p, geo) for p in err.problems]) from None
    stored = md.StoredMesh(tuple(out.nodes), tuple(tuple(e) for e in out.elements),
                           tuple(out.element_region), tuple(out.boundaries),
                           _json_normal(dict(out.notes)), tuple(out.warnings),
                           fingerprint.mesh_source(mi), tuple(out.joints), dict(out.copies),
                           dict(out.liners))
    return replace(m, mesh=stored)


def context(m: md.Model) -> Context:
    md.validate(m)
    if m.mesh is None:
        raise md.ModelError([em.Problem("mesh", "model", "the model has no mesh")])
    if m.mesh.source != source_of(m):
        raise md.ModelError([em.Problem(
            "mesh_stale", "mesh",
            "the mesh is of another model: the geometry or the mesh settings changed after "
            "meshing (RF-11); mesh again")])
    geo = regions.build(m)
    segment_of = {origin: k for k, s in enumerate(geo.segments) for origin in s.origin}
    bnd = tuple(m.mesh.boundary(s.a, s.b) for s in geo.segments)
    from . import xfem as _xfem
    laid = _xfem.laid(m, m.mesh)
    if laid is None:
        return Context(m, geo, m.mesh, segment_of, bnd)
    # the XFEM joints (spec 031): the mesh with their copies
    mesh = replace(m.mesh, nodes=laid.engine.nodes, elements=laid.engine.elements)
    return Context(m, geo, mesh, segment_of, bnd, laid)


# -------------------------------------------------------------- the engine
#: The parameters each plastic law needs before it reaches the engine (spec
#: 008, D15); Hoek-Brown needs m_b, s and a or GSI, m_i and D.
REQUIRED = {md.MOHR_COULOMB: ("cohesion", "phi"), md.DRUCKER_PRAGER: ("cohesion", "phi"),
            md.HOEK_BROWN: ("sigma_ci",), md.POWER_CURVE: ("pc_a", "pc_b", "pc_d")}


def _hoek_brown_values(mat: md.Material, gsi, mb, s, a, where: str) -> tuple:
    """(m_b, s, a): given, or from GSI with the material's m_i and D by the
    core (Hoek, Carranza-Torres and Corkum 2002, Eqs. 3-5; spec 008, D8). A
    value the core would clamp is refused, not used (RF-7)."""
    if gsi is None:
        if None in (mb, s, a):
            raise md.ModelError([em.Problem("material_incomplete", where,
                                            "Hoek-Brown needs m_b, s and a, or GSI, m_i and D")])
        return mb, s, a
    if mat.mi is None or mat.disturbance is None:
        raise md.ModelError([em.Problem("material_incomplete", where,
                                        "Hoek-Brown by GSI needs m_i and D too")])
    out = calculate_hoek_brown(gsi, mat.mi, mat.disturbance)
    if out.notes or not (0.0 <= gsi <= 100.0 and 0.0 <= mat.disturbance <= 1.0):
        raise md.ModelError([em.Problem("material", where,
                                        f"GSI = {gsi!r}, D = {mat.disturbance!r}: out of the "
                                        "range of Hoek et al. (2002); nothing is clamped")])
    return out.mb, out.s, out.a


# ------------------------------------------------- the strength reduction
@dataclass(frozen=True)
class SsrInput:
    """What ``strength_reduction.run`` needs of a model with SSR (spec
    009): the index of its stage, the settings of its search, one mark per
    material of the engine (the model's, in its order: reduced or not,
    D11) and one per element (elastic in the trials, D12), and the
    processes its trials run in (D18)."""
    stage: int
    settings: object
    reduce: tuple[bool, ...]
    elastic: tuple[bool, ...]
    workers: int


def area_mask(mesh: md.StoredMesh, areas) -> tuple[bool, ...]:
    """Which elements the areas leave elastic in the trials (spec 009,
    D12): with areas of search, those wholly outside every one; with areas
    of exclusion, those wholly inside one. An element is its triangle, its
    curved sides by its six nodes in T6 (the polygon through corners and
    mid-side nodes); wholly outside, when it does not meet the interior of
    the area; wholly inside, when the area covers it. An element cut by an
    area stays plastic either way. No areas, none."""
    if not areas:
        return (False,) * len(mesh.elements)
    from shapely.geometry import Polygon
    from shapely.prepared import prep
    polygons = [Polygon(a.vertices) for a in areas]
    prepared = [prep(p) for p in polygons]
    search = areas[0].kind == md.SSR_SEARCH
    out = []
    for element in mesh.elements:
        ring = tp.ring(element)
        shape = Polygon([mesh.nodes[n] for n in ring])
        if search:
            out.append(all(p.relate(shape)[0] == "F" for p in polygons))
        else:
            out.append(any(p.covers(shape) for p in prepared))
    return tuple(out)


def ssr_stage(m: md.Model) -> int:
    """The index of the stage of the SSR: its id, or the last (D4)."""
    return len(m.stages) - 1 if m.ssr.stage is None else m.stage_index(m.ssr.stage)


def ssr_input(m: md.Model) -> SsrInput:
    """The strength reduction of ``m`` for the engine (the module's
    notes). ModelError when the model is not valid, has no mesh of its own,
    or its SSR cannot reduce what it marks; ValueError when it has no SSR
    to do."""
    from ogr_core.processes import workers_for_share
    if not m.ssr.active:
        raise ValueError("the model has no strength reduction to do (ssr.active is false)")
    ctx = context(m)
    found = md.ssr_material_problems(m)
    k = ssr_stage(m)
    if consolidates(m) and 0 <= k < len(m.stages):
        undrained = {a.material_in(k) for a in m.assignments if not a.excavated[k]
                     and (x := m.material(a.material_in(k))) is not None
                     and x.drainage == md.UNDRAINED}
        if m.stages[k].consolidation or undrained:
            found = list(found) + [em.Problem(
                "consolidation", "ssr",
                f"the strength reduction of stage {k} ({m.stages[k].name or m.stages[k].id}), "
                "coupled to its pore water (a consolidation or an undrained material): the "
                "undrained reduction is out of spec 019 (D14); reduce a later stage that is not")]
    if found:
        raise md.ModelError(found)
    return SsrInput(ssr_stage(m), m.ssr.engine(), tuple(bool(x.ssr) for x in m.materials),
                    area_mask(ctx.mesh, m.ssr_areas), workers_for_share(m.solver.cpu_percent))


def engine_law(mat: md.Material, model: md.Model | None = None):
    """The engine's law of a model material (spec 008, D15): degrees to
    radians and GSI to m_b, s, a here, in one place. ModelError when a
    parameter the law needs is missing. A jointed rock (spec 025, D20) is
    its law as the matrix with its families, whose joint properties are
    ``model``'s."""
    where = f"material {mat.id!r}" + (f" ({mat.name})" if mat.name else "")
    if mat.families:
        return jointed_law(mat, model, engine_law(replace(mat, families=())))
    if mat.law == md.HARDENING_SOIL:
        # its own stiffnesses and Mohr-Coulomb's strength, the internal
        # parameters calibrated or given (spec 026, D7, D20): radians
        needs = md.HS_REQUIRED + md.HS_BY_INTERNALS.get(mat.hs_internal, ())
        missing = [name for name in needs if getattr(mat, name) is None]
        if missing:
            raise md.ModelError([em.Problem("material_incomplete", where,
                                            f"the Hardening Soil law needs {missing}")])
        from ..engine.hardening_soil_calibration import CalibrationError
        try:
            return md.hardening_soil_law(mat)
        except CalibrationError as err:
            raise md.ModelError([em.Problem(
                "material", where, f"the internal parameters of Hardening Soil cannot be "
                                   f"calibrated: {err} (spec 026, D7)")]) from None
    if mat.law == md.STRAIN_HARDENING:
        # E, nu, psi and its hardening law's values (spec 024, D3): radians
        needs = ("E", "nu", "sh_psi") + md.SH_REQUIRED.get(mat.sh_hardening, ())
        missing = [name for name in needs if getattr(mat, name) is None]
        if missing:
            raise md.ModelError([em.Problem("material_incomplete", where,
                                            f"the hardening-softening law needs {missing}")])
        return md.strain_hardening_law(mat)
    if mat.law == md.ANISOTROPIC:
        # its constants, not E and nu (spec 022, D4): the angle in radians
        missing = [name for name in md.ANISO_CONSTANTS.get(mat.aniso_kind, ())
                   if getattr(mat, name) is None]
        if missing:
            raise md.ModelError([em.Problem("material_incomplete", where,
                                            f"the anisotropic law needs {missing}")])
        return md.anisotropic_law(mat)
    if mat.law == md.DUNCAN_CHANG:
        # its own parameters, not E (spec 022, D29): phi in radians
        form = ("dc_kb", "dc_m") if mat.dc_poisson == md.DC_BULK else ("nu",)
        missing = [name for name in md.DC_REQUIRED + form if getattr(mat, name) is None]
        if missing:
            raise md.ModelError([em.Problem("material_incomplete", where,
                                            f"the Duncan-Chang law needs {missing}")])
        return md.duncan_chang_law(mat)
    if mat.law == md.CAM_CLAY:
        # its own parameters, not E (spec 023): the model's kPa (D3)
        form = (md.CC_SHEAR_VALUE.get(mat.cc_shear, "cc_g"),)
        start = ("cc_pc",) if mat.cc_initial == md.CC_PC else ("cc_ocr",)
        missing = [name for name in md.CC_REQUIRED + form + start if getattr(mat, name) is None]
        if missing:
            raise md.ModelError([em.Problem("material_incomplete", where,
                                            f"the Cam-Clay law needs {missing}")])
        return md.cam_clay_law(mat)
    if mat.E is None or mat.nu is None:
        raise md.ModelError([em.Problem(
            "material_incomplete", where,
            "has no E or no nu: the engine needs both (D16: they are not invented)")])
    if mat.law == md.ELASTIC_LAW:
        return Elastic(mat.E, mat.nu)
    missing = [name for name in REQUIRED[mat.law] if getattr(mat, name) is None]
    if missing:
        raise md.ModelError([em.Problem("material_incomplete", where,
                                        f"the {mat.law} law needs {missing}")])
    rad = math.radians
    if mat.law == md.MOHR_COULOMB:
        return MohrCoulomb(mat.E, mat.nu, mat.cohesion, rad(mat.phi), rad(mat.psi), mat.tension,
                           mat.residual_cohesion,
                           None if mat.residual_phi is None else rad(mat.residual_phi),
                           mat.residual_tension)
    if mat.law == md.DRUCKER_PRAGER:
        return DruckerPrager(mat.E, mat.nu, mat.cohesion, rad(mat.phi), rad(mat.psi), mat.fit)
    if mat.law == md.POWER_CURVE:
        return PowerCurve(mat.E, mat.nu, mat.pc_a, mat.pc_b, mat.pc_d, mat.pc_dilation)
    mb, s, a = _hoek_brown_values(mat, mat.gsi, mat.mb, mat.s, mat.a, where)
    residual = (None, None, None)
    if mat.residual_gsi is not None or mat.residual_mb is not None:
        residual = _hoek_brown_values(mat, mat.residual_gsi, mat.residual_mb, mat.residual_s,
                                      mat.residual_a, where)
    if mat.tension is not None:                                # spec 042, D31
        return HoekBrownTension(mat.E, mat.nu, mat.sigma_ci, mb, s, a, mat.mg, *residual,
                                mat.tension)
    return HoekBrown(mat.E, mat.nu, mat.sigma_ci, mb, s, a, mat.mg, *residual)


def families(fams, model: md.Model | None, where: str) -> tuple:
    """The engine's families of planes (spec 025, D6, D7): the inclination
    in radians and the law of the joint property (model.joint_law)."""
    out = []
    for f in fams:
        p = None if model is None else model.joint_property(f.property)
        if p is None:
            raise md.ModelError([em.Problem("jointed_rock", where,
                                            f"the joint property {f.property!r} of a family "
                                            "does not exist")])
        out.append(_jointed.Family(math.radians(f.inclination), md.joint_law(p)))
    return tuple(out)


def jointed_law(mat: md.Material, model: md.Model | None, matrix):
    """The jointed rock of a material with families (spec 025, D20)."""
    where = f"material {mat.id!r}" + (f" ({mat.name})" if mat.name else "")
    return _jointed.JointedRock.of(matrix, families(mat.families, model, where))


def _materials(m: md.Model) -> tuple[em.Material, ...]:
    problems: list[em.Problem] = []
    out = []
    coupling = consolidates(m)
    moving = dynamics.has_dynamics(m)
    for mat in m.materials:
        try:
            weight = field.unit_weight(mat)
            out.append(em.Material(engine_law(mat, m), weight,
                                   # the mass of a ground whose weight does not act (spec 028, D6)
                                   inertia=(float(mat.unit_weight or 0.0)
                                            if moving and not weight else None),
                                   **(pore_water(mat) if coupling else {})))
        except md.ModelError as err:
            problems.extend(err.problems)
    if problems:
        raise md.ModelError(problems)
    return tuple(out)


# ------------------------------------------------- the pore water (spec 019)
def consolidates(m: md.Model) -> bool:
    """Whether the model couples its pore water somewhere (spec 019): a
    consolidation stage or an undrained material. Without either, the
    engine gets none of it and solves as before, bit for bit."""
    return (any(s.consolidation for s in m.stages)
            or any(x.drainage == md.UNDRAINED for x in m.materials))


def permeability(h: md.Hydraulic | None) -> tuple[float, float, float] | None:
    """The conductivity tensor (k_xx, k_yy, k_xy), m/s, of a hydraulic
    property (spec 019, D10): K1 = Ks along the angle of K1 from x
    (anticlockwise), K2 = K2/K1 Ks across it; Ks the first point of the
    table of the user when it is the function. None with no Ks."""
    if h is None:
        return None
    ks = h.ks if h.ks is not None else (h.user_curve[0][1] if h.user_curve else None)
    if ks is None:
        return None
    k1, k2 = ks, ks * h.k2_k1
    c, s = math.cos(math.radians(h.angle)), math.sin(math.radians(h.angle))
    return (k1 * c * c + k2 * s * s, k1 * s * s + k2 * c * c, (k1 - k2) * s * c)


def pore_water(mat: md.Material) -> dict:
    """The engine's pore water of a material (spec 019, D6, D7, D10): its
    conductivity, 1/M = n/Kw (0 with incompressible water) and whether it is
    undrained."""
    storage = (mat.porosity / mat.fluid_bulk
               if mat.fluid_bulk is not None and mat.porosity is not None else 0.0)
    return dict(permeability=permeability(mat.hydraulic), storage=storage,
                undrained=mat.drainage == md.UNDRAINED)


def stage_durations(m: md.Model) -> tuple[float, ...]:
    """How long each stage lasts (spec 019, D5): a consolidation, from the
    time of the stage before (0 for the first) to its own; any other, 0 (an
    instant, its time none or that of the stage before). ModelError with
    every problem: a consolidation without its time or not after the one
    before; an instant with another time; a transient flow with a
    consolidation (the coupled flow is the consolidation)."""
    if not any(s.consolidation for s in m.stages):
        return (0.0,) * len(m.stages)
    problems = []
    if m.flow.transient:
        problems.append(em.Problem("consolidation", "flow",
                                   "a transient flow (spec 018) and a consolidation in one model: "
                                   "the coupled flow is the consolidation (spec 019, D5)"))
    out, before = [], 0.0
    for k, s in enumerate(m.stages):
        where = f"stage {k} ({s.name or s.id})"
        if s.consolidation:
            if s.time is None or not s.time > before:
                problems.append(em.Problem(
                    "consolidation", where,
                    f"a consolidation needs its time after that of the stage before ({before:g} "
                    f"s); it has {s.time!r} (spec 019, D5)"))
                out.append(0.0)
                continue
            out.append(float(s.time - before))
            before = float(s.time)
        else:
            if s.time is not None and s.time != before:
                problems.append(em.Problem(
                    "consolidation", where,
                    f"a stage that is not a consolidation is an instant: its time is that of the "
                    f"stage before ({before:g} s), not {s.time!r} (spec 019, D5)"))
            out.append(0.0)
    if problems:
        raise md.ModelError(problems)
    return tuple(out)


def drained_nodes(ctx, k: int) -> tuple[int, ...]:
    """The nodes where the excess is held at nought in stage ``k`` (spec 019,
    D8): those of the conditions of the flow active in it of a head (total,
    pressure or zero pressure) or of a seepage face. Only a stage that lasts
    takes them (``to_engine_with_flow``): an instant drains nothing."""
    m = ctx.model
    out: set[int] = set()
    for c in m.flow_conditions:
        if not c.active[k] or c.kind not in md.FLOW_HEADS + (md.UNKNOWN,):
            continue
        if c.span is not None:
            out.update(n for s in ctx.segments_of_span(c.span)
                       for n in conditions.segment_nodes(ctx, s))
        else:
            out.update(ctx.nodes_of(c.vertex))
    return tuple(sorted(out))


#: The steps of every stage of a model whose materials are all elastic
#: (spec 007, T7): one. A model with any plastic material takes the steps
#: of its settings.
ELASTIC_STEPS = 1


def all_elastic(laws) -> bool:
    return all(isinstance(law, ELASTIC_LAWS) for law in laws)


def stage_settings(solver: md.SolverSettings, laws) -> dict:
    """The settings of the solution of every stage (the fields of the
    engine's ``Stage``) of a model with these settings and these
    constitutive laws: those of the model, with one step when every law is
    elastic."""
    out = solver.engine()
    if all_elastic(laws):
        out.update(steps=ELASTIC_STEPS, factors=None, automatic=None)
    return out


def to_engine(m: md.Model) -> em.EngineModel:
    return to_engine_with_flow(m)[0]


def to_engine_with_flow(m: md.Model) -> tuple[em.EngineModel, dict]:
    """The engine's model of ``m`` and the flow of every stage that has one
    (spec 017, ``model/flow.py``: stage index -> ``StageFlow``; empty when no
    material takes its pore pressure from the flow)."""
    ctx = context(m)
    materials = _materials(m)
    settings = stage_settings(m.solver, [mat.law for mat in materials])
    # the pore water (spec 019): how long each stage lasts, where it drains;
    # the steps of a consolidation are its steps of time, even when elastic (D4)
    coupling = consolidates(m)
    durations = stage_durations(m)
    timed = m.solver.engine()
    index = {mat.id: k for k, mat in enumerate(m.materials)}
    element_material = ctx.element_materials(0, index)
    # the liners (spec 013): their sections and beams, and their stages
    lined = liners.engine_liners(ctx)
    # the bolts (spec 014): their sections per metre, the bolts on the mesh, their stages
    bolted = bolts.engine_bolts(ctx)
    # the joints (spec 015): their laws, the joint elements of the mesh, their stages;
    # with those of the interfaces and the piles (spec 016)
    jointed = joints.engine_joints(ctx)
    # the links of the geosynthetics and the tips of the piles, the heads (spec 016)
    linked = interfaces.engine_links(ctx)
    # the infinite boundary (spec 016)
    far, pole = infinite.engine_infinites(ctx)
    stages = []
    for k in range(len(m.stages)):
        active = ctx.active_elements(k)
        restraints, imposed = conditions.stage_conditions(ctx, k, active)
        edge, nodal = loads.stage_loads(ctx, k, active)
        # the construction of the stage (spec 012, D1, D3): its materials where
        # they are not those of the first stage, and the force still held
        own = ctx.element_materials(k, index)
        held = ctx.held(k)
        stages.append(em.Stage(active=active, restraints=restraints, imposed=imposed,
                               nodal_loads=nodal, edge_loads=edge,
                               seismic=(m.stages[k].kh, m.stages[k].kv),
                               element_material=None if own == element_material else own,
                               held=held, beams_active=lined.beams_active[k],
                               rotation_restraints=lined.rotation_restraints[k],
                               bolts_active=bolted.bolts_active[k] if m.bolts else None,
                               bolt_loads=bolted.bolt_loads[k],
                               joints_active=jointed.joints_active[k],
                               links_active=linked.links_active[k],
                               xfem_active=(None if ctx.xfem is None else
                                            tuple(m.joints[j].installed[k]
                                                  for j in ctx.xfem.joints)),
                               **(timed if durations[k] > 0.0 else settings)))
        if coupling:
            # an instant drains nothing: no water flows in no time (D8)
            stages[-1] = replace(stages[-1], duration=durations[k],
                                 drained=drained_nodes(ctx, k) if durations[k] > 0.0 else (),
                                 initial_excess=float(m.stages[k].initial_excess))
        moving = dynamics.stage_dynamic(ctx, k, active, lined)
        if moving is not None:
            # a dynamic stage (spec 028): its steps are those of time
            stages[-1] = replace(stages[-1], **{**timed, "steps": moving[2], "factors": None,
                                                "automatic": None, "regularized": None},
                                 dynamic=moving[0], tied=moving[1])
        if linked.head_loads and linked.head_loads[k]:
            stages[-1] = replace(stages[-1],
                                 nodal_loads=stages[-1].nodal_loads + linked.head_loads[k])
    base = em.EngineModel(m.analysis, ctx.mesh.nodes, ctx.mesh.elements, materials,
                          element_material, tuple(stages), sections=lined.sections,
                          beams=lined.beams, bolt_sections=bolted.sections, bolts=bolted.bolts,
                          joint_laws=jointed.laws, joints=jointed.joints, infinites=far,
                          infinite_pole=pole, link_laws=linked.laws, links=linked.links,
                          water_unit_weight=m.water.gamma_w,
                          full_integration=ctx.mesh.notes.get("integration") == g.FULL,
                          **({} if ctx.xfem is None else dict(
                              cut_elements=ctx.xfem.engine.cut_elements,
                              xfem_segments=ctx.xfem.engine.segments,
                              xfem_separated=ctx.xfem.engine.separated,
                              n_xfem_joints=ctx.xfem.engine.n_joints)))
    # what varies from point to point (spec 020, D12): the variations with
    # depth and the zone of the tension cracks
    in_zone = cracks.zone(m, base.nodes, base.elements) if any(
        b.kind == md.TENSION_CRACK for b in m.boundaries) else None
    xy_points = None
    if any(x.variations for x in m.materials) or (in_zone is not None
                                                 and any(z is not None for z in in_zone)):
        from ..engine.initial_stress import integration_point_coordinates
        xy_points = integration_point_coordinates(base)
        used: dict[int, set] = {}
        for k in range(len(m.stages)):
            for e, mk in enumerate(ctx.element_materials(k, index)):
                used.setdefault(mk, set()).add(e)
        values = variations.point_values(m, ctx, base, xy_points, used)
        if in_zone is not None:
            values = cracks.zone_values(m, base, in_zone, used, values)
        base = replace(base, materials=tuple(
            replace(mat, point_values=tuple((name, tuple(v)) for name, v in values[k]))
            if k in values else mat for k, mat in enumerate(base.materials)))
    first = None
    flows = {}
    if fl.uses_flow(m):
        # the flow of every stage that needs one (spec 017, T3, D7)
        flows = fl.stage_flows(ctx, lambda k: ctx.element_materials(k, index))
    if water.has_water(m):
        # the water of every stage (spec 010, T6): pressures and weights per
        # point, the ponded water as edge loads; and the flow's (spec 017, D6)
        from ..engine.initial_stress import integration_point_coordinates
        xy = integration_point_coordinates(base)
        # the element of every point (spec 036, D11: a cut element has its parts')
        per = base.point_elements()
        wet = []
        for k, s in enumerate(base.stages):
            fp = (flows[k].point_pressures(xy, per, m.water.gamma_w) if k in flows else None)
            w = water.stage_water(m, base, k, s.active, xy, fp)
            if in_zone is not None:
                # the water of the tension cracks (spec 020, D3)
                w = replace(w, pressures=cracks.stage_pressures(m, base, k, s.active, xy,
                                                                w.pressures, in_zone))
            if k in flows:
                flows[k].notes["suction_cut"] = w.suction_cut
                flows[k].notes["suction_taken"] = w.suction_taken
                flows[k].notes["ponding"] = _unponded_heads(ctx, flows[k], k)
            wet.append(replace(s, pore_pressures=w.pressures, unit_weights=w.unit_weights,
                               edge_loads=s.edge_loads + w.edge_loads))
        base = replace(base, stages=tuple(wet))
        first = base.stages[0].pore_pressures
    stresses = field.initial_stresses(m, base, first)
    engine = replace(base, initial_stresses=stresses)
    try:
        return em.validate(engine), flows
    except em.InputError as err:
        raise md.ModelError([_name_engine_problem(p, ctx, lined.beam_liner)
                             for p in err.problems]) from None


def _unponded_heads(ctx, sf, k: int) -> list[int]:
    """The conditions of total head that put the water over the GROUND (a
    span of the external boundary whose outward normal points up), above
    its nodes, where no water table of the stage ponds at that level (spec
    017, D12): the water over the ground does not load it then, and the
    result says so. A head on a side of the model is a pressure in the
    ground, not water over it."""
    from ogr_core.hydraulic import water_rules as wr
    m = ctx.model
    ext = next(b for b in m.boundaries if b.kind == md.EXTERNAL)
    vs = ext.vertices
    area = 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(vs, vs[1:] + vs[:1]))
    surfaces = water.stage_surfaces(m, k)
    scale = max(1.0, max(abs(c) for p in ctx.mesh.nodes for c in p))
    out = []
    for i, c in enumerate(m.flow_conditions):
        if c.kind != md.TOTAL_HEAD or c.span is None or c.span.boundary != ext.id                 or not c.active[k]:
            continue
        h = c.values[k]
        nodes = []
        for j in md.span_indices(ext, c.span):
            (ax, ay), (bx, by) = ext.segment(j)
            up = (ax - bx) if area > 0.0 else (bx - ax)        # the y of the outward normal
            if up > 1e-9 * scale:
                nodes += conditions.segment_nodes(ctx, ctx.segment_of[(ext.id, j)])
        for n in nodes:
            x, y = ctx.mesh.nodes[n]
            if h <= y + 1e-9 * scale:
                continue
            level = wr.ponded_water_level(surfaces, x) if surfaces else None
            if level is None or abs(level - h) > 1e-6 * scale:
                out.append(i)
                break
    return out


# -------------------------------------------------- errors with model names
def _name_point(n: int, geo: regions.Geometry) -> str:
    p = geo.points[n]
    holders = [b for s in geo.segments if n in (s.a, s.b) for b, _k in s.origin]
    seen = list(dict.fromkeys(holders))
    return f"vertex {p}" + (f" of boundary {', '.join(repr(b) for b in seen)}" if seen else "")


def _name_mesh_problem(p: em.Problem, geo: regions.Geometry) -> em.Problem:
    where = p.where

    def segment(match):
        i, j = int(match.group(1)), int(match.group(2))
        try:
            return regions._seg_name(geo.segments[geo.segment_index(i, j)])
        except KeyError:
            return match.group(0)

    def point(match):
        return _name_point(int(match.group(1)), geo)

    def region(match):
        r = int(match.group(1))
        return f"the region of the assignment {r} " if r < len(geo.regions) else match.group(0)

    named = re.sub(r"segments? (\d+)-(\d+)", segment, where)
    named = re.sub(r"and (\d+)-(\d+)", lambda mt: "and " + segment(mt), named)
    named = re.sub(r"point (\d+)", point, named)
    named = re.sub(r"region (\d+)", region, named)
    return em.Problem(p.rule, f"{named} [mesher: {where}]", p.message)


def _name_engine_problem(p: em.Problem, ctx: Context, beam_liner=()) -> em.Problem:
    m, geo = ctx.model, ctx.geometry
    where = p.where

    def stage(match):
        k = int(match.group(1))
        s = m.stages[k] if k < len(m.stages) else None
        return f"stage {s.id!r}" + (f" ({s.name})" if s and s.name else "") if s else match.group(0)

    def element(match):
        e = int(match.group(1))
        if e >= len(ctx.mesh.element_region):
            return match.group(0)
        a = m.assignments[geo.regions[ctx.mesh.element_region[e]].assignment]
        return f"element {e} (region of the assignment at {a.point})"

    def node(match):
        n = int(match.group(1))
        if n < len(geo.points):
            return f"node {n} ({_name_point(n, geo)})"
        return f"node {n} at {ctx.mesh.nodes[n]}" if n < len(ctx.mesh.nodes) else match.group(0)

    def material(match):
        k = int(match.group(1))
        return f"material {m.materials[k].id!r}" if k < len(m.materials) else match.group(0)

    def beam(match):
        j = int(match.group(1))
        if j >= len(beam_liner):
            return match.group(0)
        return f"beam {j} ({liners.owner_name(m, beam_liner[j])})"

    def bolt(match):
        j = int(match.group(1))
        return bolts.bolt_name(m, j) if j < len(m.bolts) else match.group(0)

    named = re.sub(r"stage (\d+)", stage, where)
    named = re.sub(r"beam (\d+)", beam, named)
    named = re.sub(r"(?<!section )bolt (\d+)", bolt, named)
    named = re.sub(r"element (\d+)", element, named)
    named = re.sub(r"node (\d+)", node, named)
    named = re.sub(r"material (\d+)", material, named)
    return em.Problem(p.rule, f"{named} [engine: {where}]", p.message)


def mesh_problem_named(p: em.Problem, m: md.Model) -> em.Problem:
    """A problem of the mesher with the names of the model (RF-12)."""
    return _name_mesh_problem(p, regions.build(m))


# ----------------------------------------- what decides the result (rule 12)
def deciding_values(m: md.Model) -> list[tuple[str, object, str]]:
    """Every value that decides the result of the model and was not drawn
    (rule 12): the defaults written in the model, the settings of the mesh,
    and the solver settings the translation gives the engine (spec 007,
    D9), as (what, value, why). The results of spec 005 carry it. ``what`` and
    ``why`` are coded (``report_messages``, spec 006 T33): they are the same
    English text, and the window says them in the reader's language."""
    from .report_messages import say, word
    st = m.mesh_settings
    out = [
        (say("fem.deciding.units"), say("fem.deciding.units.value"),
         say("fem.deciding.units.why", units=repr(m.units))),
        (say("fem.deciding.analysis"), m.analysis, say("fem.deciding.analysis.why")),
        (say("fem.deciding.default_restraint"), word(terrain.default_word(m)),
         say("fem.deciding.default_restraint.why")),
    ]
    for k, c in enumerate(m.conditions):
        held = terrain.held_by_default(m, c)
        if held:
            out.append((say("fem.deciding.not_imposed", condition=conditions._name(m, k)),
                        say("fem.deciding.not_imposed.value", component=held),
                        say("fem.deciding.not_imposed.why")))
    if any(c.kind == md.SPRING for c in m.conditions):
        out.append((say("fem.deciding.spring"), say("fem.deciding.spring.value"),
                    say("fem.deciding.spring.why")))
    young = {p.material: p for p in variations.modulus_profiles(m)}
    for mat in m.materials:
        out.append((say("fem.deciding.initial_loading", material=repr(mat.id)),
                    mat.initial_loading, say("fem.deciding.initial_loading.why")))
        out += law_values(mat)
        if mat.id in young:
            out.append(young_value(young[mat.id]))
    spec003, graded, uniform = (say("fem.deciding.spec003"), say("fem.deciding.graded"),
                                say("fem.deciding.uniform"))
    out += [
        (say("fem.deciding.mesh_kind"), st.kind, spec003),
        (say("fem.deciding.mesh_nodes_per_element"), st.nodes_per_element, spec003),
        *(((say("fem.deciding.mesh_integration"),
            say(f"fem.report.integration.q8{'.full' if st.integration == g.FULL else ''}"),
            say("fem.deciding.mesh_integration.why")),) if st.nodes_per_element == 8 else ()),
        (say("fem.deciding.mesh_quality_bound"), st.quality_bound,
         say("fem.deciding.quality_bound.why")),
        (say("fem.deciding.mesh_boundary_nodes"), st.boundary_nodes,
         say("fem.deciding.boundary_nodes.why")),
        (say("fem.deciding.mesh_max_size"), st.max_size, graded),
        (say("fem.deciding.mesh_size"), st.size, uniform),
        (say("fem.deciding.mesh_elements"), st.elements, uniform),
        (say("fem.deciding.mesh_windows"), len(st.windows), say("fem.deciding.windows.why")),
    ]
    # with a plastic material the steps of the settings reach the engine
    out += solver_values(m.solver, elastic=not any(mat.plastic for mat in m.materials))
    if m.analysis == md.AXISYMMETRIC and any(isinstance(ld, md.PointLoad) for ld in m.loads):
        out.append((say("fem.deciding.point_loads"), say("fem.deciding.point_loads.value"),
                    say("fem.deciding.point_loads.why")))
    out += construction_values(m)
    out += ssr_values(m)
    out += statistics_values(m)
    out += water_values(m)
    out += flow_values(m)
    out += consolidation_values(m)
    out += dynamic_values(m)
    out += thermal_values(m)
    out += complement_values(m)
    out += liner_values(m)
    out += bolt_values(m)
    out += joint_values(m)
    out += jointed_values(m)
    out += interface_values(m)
    return out


def statistics_values(m: md.Model) -> list[tuple[str, object, str]]:
    """What decides the probabilistic analysis (rule 12; spec 027, D4, D8,
    D9, D11, D13, D14), when it is done: its method, its samples, seed or
    points (the program's default or the user's), how the standard
    deviation of an output is taken, and every variable with its mean (the
    model's value), its scatter and its correlation."""
    from . import statistics as stx
    from .report_messages import say
    s = m.statistics
    if not s.active:
        return []
    default = md.Statistics()

    def why(name):
        return say("fem.deciding.statistics_default" if getattr(s, name) == getattr(default, name)
                   else "fem.deciding.solver_user")

    out = [(say("fem.deciding.statistics_method"), s.method,
            say("fem.deciding.statistics_method.why"))]
    if s.method in (md.MONTE_CARLO, md.LATIN_HYPERCUBE):
        out += [(say("fem.deciding.statistics_samples"), s.samples, why("samples")),
                (say("fem.deciding.statistics_seed"), s.seed, why("seed")),
                (say("fem.deciding.statistics_deviation"),
                 say("fem.deciding.statistics_deviation.sample"),
                 say("fem.deciding.statistics_deviation.why"))]
    elif s.method == md.POINT_ESTIMATE:
        out.append((say("fem.deciding.statistics_deviation"),
                    say("fem.deciding.statistics_deviation.population"),
                    say("fem.deciding.statistics_deviation.why")))
    else:
        out.append((say("fem.deciding.statistics_points"), s.points, why("points")))
    for v in s.variables:
        mean = stx.value_of(m, v.key)
        name = stx.variable_name(v).replace("random variable ", "")
        if mean is None:
            continue
        lo, hi = stx.low_high(v, mean)
        if s.method == md.POINT_ESTIMATE:
            value = say("fem.deciding.statistics_variable.point", mean=f"{mean:g}",
                        std=f"{v.std_dev:g}")
        elif s.method == md.SENSITIVITY:
            value = say("fem.deciding.statistics_variable.swept", mean=f"{mean:g}",
                        low=f"{lo:g}", high=f"{hi:g}")
        else:
            value = say("fem.deciding.statistics_variable.value", mean=f"{mean:g}",
                        distribution=v.distribution, std=f"{v.std_dev:g}",
                        low=f"{abs(v.rel_min):g}", high=f"{abs(v.rel_max):g}")
        out.append((say("fem.deciding.statistics_variable", variable=name), value,
                    say("fem.deciding.statistics_variable.why")))
        if v.correlated_with is not None and s.method != md.SENSITIVITY:
            out.append((say("fem.deciding.statistics_correlation", variable=name),
                        say("fem.deciding.statistics_correlation.weights"
                            if s.method == md.POINT_ESTIMATE
                            else "fem.deciding.statistics_correlation.value",
                            rho=f"{v.correlation:g}", other=v.correlated_with),
                        say("fem.deciding.statistics_correlation.why")))
    return out


def jointed_values(m: md.Model) -> list[tuple[str, object, str]]:
    """What decides a jointed rock (rule 12; spec 025, D4, D5, D7): its
    families, that the planes have no stiffness of their own, the scheme;
    and of every joint property of a family that no joint has, its phi_max
    (Barton-Bandis) and whether the strength reduction reduces it."""
    from .report_messages import say
    out = []
    for mat in m.materials:
        if not mat.families:
            continue
        name = repr(mat.id)
        rows = []
        for f in mat.families:
            p = m.joint_property(f.property)
            rows.append([f.inclination, f.property, None if p is None else p.criterion])
        out += [(say("fem.deciding.jointed", material=name), rows, say("fem.deciding.jointed.why")),
                (say("fem.deciding.jointed_stiffness", material=name),
                 say("fem.deciding.jointed_stiffness.value"),
                 say("fem.deciding.jointed_stiffness.why")),
                (say("fem.deciding.jointed_scheme", material=name),
                 say("fem.deciding.jointed_scheme.value"), say("fem.deciding.jointed_scheme.why"))]
    listed = {j.property for j in m.joints}
    used = [p for p in m.joint_properties if p.id not in listed and any(
        f.property == p.id for mat in m.materials for f in mat.families)]
    for p in used:
        if p.criterion == md.JOINT_BARTON_BANDIS:
            out.append((say("fem.deciding.joint_max_angle", property=repr(p.id)), p.max_angle,
                        say("fem.deciding.joint_max_angle.why")))
        if m.ssr.active and p.criterion != md.JOINT_ELASTIC:
            out.append((say("fem.deciding.joint_ssr", property=repr(p.id)), p.ssr,
                        say("fem.deciding.joint_ssr.why")))
    return out


def interface_values(m: md.Model) -> list[tuple[str, object, str]]:
    """What decides the interfaces, the piles, the geosynthetics and the
    infinite boundary (rule 12; spec 016, D1-D9): the pole and how many
    segments go on to infinity; the entry of the joints of an interface, and
    what one of them, or of a shaft, does open (spec 053, D9; said once, with
    the joints when there are any);
    every pile's S, perimeter and shaft factor; every geosynthetic's J and
    strength."""
    from .report_messages import say
    out: list = []
    if m.default_restraint == md.INFINITE or any(c.kind == md.INFINITE for c in m.conditions):
        from .infinite import pole_of
        sides = ("default" if m.default_restraint == md.INFINITE else "")
        spans = sum(1 for c in m.conditions if c.kind == md.INFINITE)
        out.append((say("fem.deciding.infinite"),
                    {"pole": list(pole_of(m)), "conditions": spans, "default": bool(sides)},
                    say("fem.deciding.infinite.why")))
    if m.interfaces and any(x.joint_plus or x.joint_minus for x in m.interfaces):
        out.append((say("fem.deciding.interface_entry"), "ground / none",
                    say("fem.deciding.interface_entry.why")))
    if not m.joints and (m.piles or any(x.joint_plus or x.joint_minus for x in m.interfaces)):
        out.append((say("fem.deciding.joint_tension"), say("fem.deciding.joint_tension.value"),
                    say("fem.deciding.joint_tension.why")))
    from .liners import owner_name
    for k, x in enumerate(m.piles):
        out.append((say("fem.deciding.pile", pile=owner_name(m, len(m.liners) + len(m.interfaces)
                                                          + k)),
                    (x.spacing, x.shaft_perimeter, x.shaft_perimeter / (2.0 * x.spacing)),
                    say("fem.deciding.pile.why")))
    used = {ln.property for ln in m.liners} | {x.liner for x in m.interfaces}
    for p in m.liner_properties:
        if p.formulation == md.GEOSYNTHETIC and p.id in used:
            out.append((say("fem.deciding.geosynthetic", property=repr(p.id)),
                        (p.tensile_stiffness, p.tensile_strength),
                        say("fem.deciding.geosynthetic.why")))
    return out


def joint_values(m: md.Model) -> list[tuple[str, object, str]]:
    """What decides the joints (rule 12; spec 015, D2, D4, D5, D6, D9, D11):
    the integration, the joint in tension, the state it enters with; the
    stiffnesses of every property a joint has, its phi_max (Barton-Bandis)
    and whether the strength reduction reduces it; the ends of every
    joint."""
    from .report_messages import say
    if not m.joints:
        return []
    out = [(say("fem.deciding.joint_integration"), say("fem.deciding.joint_integration.value"),
            say("fem.deciding.joint_integration.why")),
           (say("fem.deciding.joint_tension"), say("fem.deciding.joint_tension.value"),
            say("fem.deciding.joint_tension.why")),
           (say("fem.deciding.joint_entry"), say("fem.deciding.joint_entry.value"),
            say("fem.deciding.joint_entry.why"))]
    # the water inside the joints (spec 036, D2, D4, D12)
    if water.has_water(m) or fl.uses_flow(m):
        out.append((say("fem.deciding.joint_water"), say("fem.deciding.joint_water.value"),
                    say("fem.deciding.joint_water.why")))
    if consolidates(m):
        out.append((say("fem.deciding.joint_coupled"), say("fem.deciding.joint_coupled.value"),
                    say("fem.deciding.joint_coupled.why")))
    used = [p for p in m.joint_properties if any(j.property == p.id for j in m.joints)]
    for p in used:
        out.append((say("fem.deciding.joint_stiffness", property=repr(p.id)), (p.kn, p.ks),
                    say("fem.deciding.joint_stiffness.why")))
        if p.max_closure is not None:
            out.append((say("fem.deciding.joint_closure", property=repr(p.id)), p.max_closure,
                        say("fem.deciding.joint_closure.why")))
        if p.criterion == md.JOINT_BARTON_BANDIS:
            out.append((say("fem.deciding.joint_max_angle", property=repr(p.id)), p.max_angle,
                        say("fem.deciding.joint_max_angle.why")))
        if m.ssr.active and p.criterion != md.JOINT_ELASTIC:
            out.append((say("fem.deciding.joint_ssr", property=repr(p.id)), p.ssr,
                        say("fem.deciding.joint_ssr.why")))
    for k, j in enumerate(m.joints):
        ends = ", ".join("open" if o else "closed" for o in (j.open_start, j.open_end))
        b = m.boundary(j.boundary)
        held = not j.xfem and b is not None and any(
            not o and terrain.reaches_free_boundary(m, p)
            for o, p in ((j.open_start, b.vertices[0]), (j.open_end, b.vertices[-1])))
        out.append((say("fem.deciding.joint_ends", joint=joints.joint_name(m, k)), ends,
                    say("fem.deciding.joint_ends.held" if held else
                        "fem.deciding.joint_ends.why")))
    return out


def bolt_values(m: md.Model) -> list[tuple[str, object, str]]:
    """What decides the bolts (rule 12; spec 014, D3-D6): the spacing out of
    the plane of every property a bolt has (the engine works per metre),
    that a bolt is elastic in compression, the mode of a pretension, and
    whether the head of one with an interface has a plate."""
    from .report_messages import say
    out = []
    used = [p for p in m.bolt_properties if any(b.property == p.id for b in m.bolts)]
    for p in used:
        out.append((say("fem.deciding.bolt_spacing", property=repr(p.id)), p.spacing,
                    say("fem.deciding.bolt_spacing.why")))
        if p.capacity is not None:
            out.append((say("fem.deciding.bolt_compression", property=repr(p.id)),
                        say("fem.deciding.bolt_compression.value"),
                        say("fem.deciding.bolt_compression.why")))
        if p.pretension > 0.0:
            out.append((say("fem.deciding.bolt_pretension", property=repr(p.id)),
                        say("fem.deciding.bolt_pretension.constant" if p.constant_force
                            else "fem.deciding.bolt_pretension.stiff"),
                        say("fem.deciding.bolt_pretension.why")))
        if p.kind == md.INTERFACE:
            out.append((say("fem.deciding.bolt_plate", property=repr(p.id)), p.plate,
                        say("fem.deciding.bolt_plate.why")))
    return out


def liner_values(m: md.Model) -> list[tuple[str, object, str]]:
    """What decides the liners (rule 12; spec 013, D1, D5, D6): the beam of
    every property a liner has, its modulus in plane strain, and the layers
    of those with plastic components."""
    from .report_messages import say
    out = []
    used = [p for p in m.liner_properties if any(ln.property == p.id for ln in m.liners)]
    for p in used:
        out.append((say("fem.deciding.liner_formulation", property=repr(p.id)), p.formulation,
                    say("fem.deciding.liner_formulation.why")))
        out.append((say("fem.deciding.liner_modulus", property=repr(p.id)),
                    say("fem.deciding.liner_modulus.value"),
                    say("fem.deciding.liner_modulus.why")))
        if any(c.tension is not None for c in p.components):
            out.append((say("fem.deciding.liner_layers", property=repr(p.id)), p.layers,
                        say("fem.deciding.liner_layers.why")))
    return out


def construction_values(m: md.Model) -> list[tuple[str, object, str]]:
    """What decides the construction by stages (rule 12; spec 012, D1-D3),
    when the model has it: how a region that enters starts, the material of
    each region that changes it, and the fractions of the excavation force
    released."""
    from .report_messages import say
    ids = [s.id for s in m.stages]
    out = []
    if any(a.excavated[k - 1] and not a.excavated[k] for a in m.assignments
           for k in range(1, len(ids))):
        out.append((say("fem.deciding.entering"), say("fem.deciding.entering.value"),
                    say("fem.deciding.entering.why")))
    def by_stage(pairs):
        # "stage: value", as text: the report writes a value as a number or a
        # text (a dict would not be either)
        return ", ".join(f"{s}: {v:g}" if isinstance(v, float) else f"{s}: {v}"
                         for s, v in pairs)
    for a in m.assignments:
        if a.materials:
            out.append((say("fem.deciding.stage_materials", point=str(a.point)),
                        by_stage(zip(ids, a.materials)), say("fem.deciding.stage_materials.why")))
        if a.released:
            out.append((say("fem.deciding.released", point=str(a.point)),
                        by_stage((s, v) for s, v, dug in zip(ids, a.released, a.excavated)
                                 if dug),
                        say("fem.deciding.released.why")))
    return out


def water_values(m: md.Model) -> list[tuple[str, object, str]]:
    """What decides the pore pressures (rule 12; spec 010, D3, D5, D8 to
    D10), when the model has water: gamma_w, the default and the automatic
    Hu, the grid and its interpolator, and the water of every material that
    a region uses: its method, its surface in each stage, Hu, and whether it
    weighs saturated below the water table."""
    from .report_messages import say
    if not water.has_water(m):
        return []
    w, default = m.water, md.WaterSettings()

    def why(name):
        return say("fem.deciding.water_default" if getattr(w, name) == getattr(default, name)
                   else "fem.deciding.solver_user")

    out = [(say("fem.deciding.gamma_w"), w.gamma_w, why("gamma_w")),
           (say("fem.deciding.default_hu"), w.default_hu, why("default_hu")),
           (say("fem.deciding.auto_hu"), say("fem.report.word.yes" if w.auto_hu
                                             else "fem.report.word.no"),
            say("fem.deciding.auto_hu.why")),
           (say("fem.deciding.suction"), say("fem.deciding.suction.value"),
            say("fem.deciding.suction.why"))]
    if w.grid is not None:
        out.append((say("fem.deciding.grid", kind=w.grid.kind, points=len(w.grid.points)),
                    w.grid.interpolation, say("fem.deciding.grid.why")))
    used = md.used_materials(m)
    stages = [s.id for s in m.stages]
    for x in m.materials:
        if x.id not in used:
            continue
        name = repr(x.id)
        out.append((say("fem.deciding.pore_method", material=name), x.pore_pressure,
                    say("fem.deciding.pore_method.why")))
        if x.water_surfaces:
            out.append((say("fem.deciding.water_surfaces", material=name),
                        dict(zip(stages, x.water_surfaces)),
                        say("fem.deciding.water_surfaces.why")))
            out.append((say("fem.deciding.hu", material=name),
                        say("fem.deciding.hu.auto") if (x.auto_hu or w.auto_hu)
                        else (w.default_hu if x.hu is None else x.hu),
                        say("fem.deciding.hu.why")))
        out.append((say("fem.deciding.saturated", material=name),
                    x.sat_unit_weight if x.use_sat_unit_weight else say("fem.report.word.no"),
                    say("fem.deciding.saturated.why")))
    return out


def flow_values(m: md.Model) -> list[tuple[str, object, str]]:
    """What decides the flow (rule 12; spec 017, D3, D4, D5, D8, D9), when
    a material takes its pore pressure from it: the settings of the solver,
    that a boundary without a condition is impermeable, the box of the
    seepage face of every flux, and the hydraulic property and the function
    k(psi) of every material a region uses."""
    from .report_messages import say
    if not fl.uses_flow(m):
        return []
    f, default = m.flow, md.FlowSettings()

    def why(name):
        return say("fem.deciding.water_default" if getattr(f, name) == getattr(default, name)
                   else "fem.deciding.solver_user")

    out = [(say("fem.deciding.flow_tolerance"), f.tolerance, why("tolerance")),
           (say("fem.deciding.flow_iterations"), f.max_iterations, why("max_iterations")),
           (say("fem.deciding.flow_relaxation"), f.relaxation, why("relaxation")),
           (say("fem.deciding.flow_switches"),
            say("fem.deciding.flow_switches.core") if f.max_switches is None else f.max_switches,
            why("max_switches")),
           (say("fem.deciding.flow_impermeable"), say("fem.deciding.flow_impermeable.value"),
            say("fem.deciding.flow_impermeable.why"))]
    if m.analysis == md.AXISYMMETRIC:
        out.append((say("fem.deciding.flow_ring"), say("fem.deciding.flow_ring.value"),
                    say("fem.deciding.flow_ring.why")))
    for k, c in enumerate(m.flow_conditions):
        if c.kind in md.FLOW_FLUXES:
            out.append((say("fem.deciding.flow_face", condition=str(k)),
                        say("fem.report.word.yes" if c.seepage_face else "fem.report.word.no"),
                        say("fem.deciding.flow_face.why")))
    # the transient (spec 018, D2, D5)
    out.append((say("fem.deciding.flow_transient"),
                say("fem.report.word.yes" if f.transient else "fem.report.word.no"),
                say("fem.deciding.flow_transient.why" if f.transient
                    else "fem.deciding.flow_steady.why")))
    if f.transient:
        out += [(say("fem.deciding.flow_initial"),
                 say("fem.deciding.flow_initial.steady") if f.initial == "steady"
                 else say("fem.deciding.flow_initial.water_table", surface=f.initial_surface)
                 if f.initial == "water_table"
                 else say("fem.deciding.flow_initial.head", head=f.initial_pressure_head),
                 say("fem.deciding.flow_initial.why") if f.initial == "steady"
                 else say("fem.deciding.solver_user")),
                (say("fem.deciding.flow_steps"),
                 say("fem.deciding.flow_steps.auto") if f.time_steps == 0 else f.time_steps,
                 why("time_steps")),
                (say("fem.deciding.flow_step_iterations"), f.step_iterations,
                 why("step_iterations")),
                (say("fem.deciding.stage_times"), [s.time for s in m.stages],
                 say("fem.deciding.stage_times.why"))]
    used = md.used_materials(m)
    for x in m.materials:
        if x.id not in used or x.hydraulic is None:
            continue
        h, name = x.hydraulic, repr(x.id)
        out.append((say("fem.deciding.hydraulic", material=name),
                    [h.ks, h.k2_k1, h.angle], say("fem.deciding.hydraulic.why")))
        out.append((say("fem.deciding.k_psi", material=name), h.model,
                    say("fem.deciding.k_psi.constant") if h.model == "constant"
                    else say("fem.deciding.k_psi.why", kr_min=h.kr_min)))
        if f.transient or x.chi != "none":
            vg = h.model == "van_genuchten"
            if h.has_retention():
                out.append((say("fem.deciding.retention", material=name),
                            [h.wc_sat, h.wc_res, h.vg_alpha if vg else h.wc_alpha,
                             h.vg_n if vg else h.wc_n], say("fem.deciding.retention.why")))
            else:                                              # spec 041, D17
                out.append((say("fem.deciding.retention", material=name),
                            say("fem.deciding.retention.none"),
                            say("fem.deciding.retention.none.why")))
        if f.transient:
            out.append((say("fem.deciding.mv", material=name), fl.storage_mv(x),
                        say("fem.deciding.mv.elasticity")
                        if h.mv_source == md.MV_ELASTICITY else say("fem.deciding.mv.why")))
        if x.pore_pressure == md.PORE_FEM:
            out.append((say("fem.deciding.chi", material=name),
                        say("fem.deciding.chi.none") if x.chi == "none"
                        else ([x.chi, x.chi_se] if x.chi == "khalili" else x.chi),
                        say("fem.deciding.chi.why")))
    return out


def consolidation_values(m: md.Model) -> list[tuple[str, object, str]]:
    """What decides the coupling to the pore water (rule 12; spec 019, D4-D12),
    when the model has it: theta, the durations and the steps of time, where
    the excess drains, the solution of a coupled stage, and the drainage, the
    water and the permeability of every material a region uses."""
    from .report_messages import say
    if not consolidates(m):
        return []
    default = md.SolverSettings()
    out = [(say("fem.deciding.consolidation_theta"), m.solver.theta,
            say("fem.deciding.water_default" if m.solver.theta == default.theta
                else "fem.deciding.solver_user") + "; "
            + say("fem.deciding.consolidation_theta.why")),
           (say("fem.deciding.consolidation_durations"),
            [0.0 if not s.consolidation else s.time for s in m.stages],
            say("fem.deciding.consolidation_durations.why")),
           (say("fem.deciding.consolidation_steps"),
            m.solver.steps if m.solver.mode == "equal" else m.solver.mode,
            say("fem.deciding.consolidation_steps.why")),
           (say("fem.deciding.consolidation_drained"),
            say("fem.deciding.consolidation_drained.value"),
            say("fem.deciding.consolidation_drained.why")),
           *([(say("fem.deciding.initial_excess"), [s.initial_excess for s in m.stages],
               say("fem.deciding.initial_excess.why"))]
             if any(s.initial_excess for s in m.stages) else []),
           (say("fem.deciding.consolidation_solver"),
            say("fem.deciding.consolidation_solver.value"),
            say("fem.deciding.consolidation_solver.why"))]
    used = md.used_materials(m)
    for x in m.materials:
        if x.id not in used:
            continue
        name = repr(x.id)
        out.append((say("fem.deciding.drainage", material=name), x.drainage,
                    say("fem.deciding.drainage.why")))
        out.append((say("fem.deciding.fluid", material=name),
                    say("fem.deciding.fluid.incompressible") if x.fluid_bulk is None
                    else [x.porosity, x.fluid_bulk], say("fem.deciding.fluid.why")))
        h = x.hydraulic
        out.append((say("fem.deciding.consolidation_k", material=name),
                    say("fem.deciding.consolidation_k.none") if permeability(h) is None
                    else [h.ks if h.ks is not None else h.user_curve[0][1], h.k2_k1, h.angle],
                    say("fem.deciding.consolidation_k.why")))
    return out


def dynamic_values(m: md.Model) -> list[tuple[str, object, str]]:
    """What decides the dynamic stages (rule 12; spec 028), when the model
    has any: the steps of each, the scheme, the damping, the mass, what a
    function does after its end, and how each wave is given."""
    from .report_messages import say
    if not dynamics.has_dynamics(m):
        return []
    d, default = m.dynamics, md.Dynamics()
    times = [t for t in dynamics.stage_times(m) if t is not None]

    def why(same, code):
        return say("fem.deciding.dynamic_default" if same else "fem.deciding.solver_user") + "; " + \
            say(code)
    alpha, beta = dynamics.rayleigh(d)
    out = [(say("fem.deciding.dynamic_steps"),
            [[dynamics.steps_of(t, d.time_step), t / dynamics.steps_of(t, d.time_step)]
             for _s, t in times], say("fem.deciding.dynamic_steps.why")),
           (say("fem.deciding.dynamic_scheme"), [d.gamma, d.beta],
            why((d.gamma, d.beta) == (default.gamma, default.beta),
                "fem.deciding.dynamic_scheme.why")),
           (say("fem.deciding.dynamic_rayleigh"), [alpha, beta],
            say("fem.deciding.dynamic_rayleigh.two", f1=f"{d.f1:g}", f2=f"{d.f2:g}",
                ratio=f"{d.ratio:g}") if d.damping == md.DAMPING_FREQUENCIES
            else why((alpha, beta) == (0.0, 0.0), "fem.deciding.dynamic_rayleigh.why")),
           (say("fem.deciding.dynamic_mass"),
            say("fem.deciding.dynamic_mass.lumped" if d.lumped
                else "fem.deciding.dynamic_mass.consistent"),
            why(not d.lumped, "fem.deciding.dynamic_mass.why")),
           (say("fem.deciding.dynamic_gravity"), d.gravity,
            why(d.gravity == default.gravity, "fem.deciding.dynamic_gravity.why")),
           (say("fem.deciding.dynamic_start"), [d.vx0, d.vy0],
            say("fem.deciding.dynamic_start.why")),
           (say("fem.deciding.dynamic_after"), say("fem.deciding.dynamic_after.value"),
            say("fem.deciding.dynamic_after.why"))]
    for k, x in enumerate(d.loads):
        if x.kind in md.DYNAMIC_WAVES and any(x.active):
            out.append((say("fem.deciding.dynamic_wave", load=repr(dynamics.load_name(m, k))),
                        say("fem.deciding.dynamic_wave.outcrop" if x.outcrop
                            else "fem.deciding.dynamic_wave.incident"),
                        say("fem.deciding.dynamic_wave.why")))
    if any(b.kind == md.DYN_FREE_FIELD and any(b.active) for b in d.boundaries):
        out.append((say("fem.deciding.dynamic_free_field"),
                    say("fem.deciding.dynamic_free_field.value"),
                    say("fem.deciding.dynamic_free_field.why")))
    check = dynamics.wave_check(m)
    if check is not None and check["fewest"] is not None:
        out.append((say("fem.deciding.dynamic_waves"),
                    [check["frequency"], check["fewest"], check["steps"]],
                    say("fem.deciding.dynamic_waves.why")))
    return out


def _special_values(m: md.Model, why, say) -> list[tuple[str, object, str]]:
    """What decides the special boundaries of spec 035 (rule 12)."""
    out = []
    if m.thermal.static:
        out.append((say("fem.deciding.thermal_static"), "static",
                    say("fem.deciding.thermal_static.why")))
    grids = {g.id: g for g in m.temperature_grids}
    for mat in m.materials:
        p = mat.thermal
        if p is not None and p.grid in grids:
            out.append((say("fem.deciding.thermal_grid", material=repr(mat.id)),
                        [p.grid, grids[p.grid].method, len(grids[p.grid].points)],
                        say("fem.deciding.thermal_grid.why")))
    used = {j.property for j in m.joints if not j.xfem}
    for x in m.joint_properties:
        if x.id in used and x.insulation != "none":
            out.append((say("fem.deciding.thermal_joint", property=repr(x.id)),
                        [x.insulation] + ([x.conductance] if x.insulation == "conductance"
                                          else []),
                        say("fem.deciding.thermal_joint.why")))
    for k, c in enumerate(m.thermal_conditions):
        name = repr(c.name) if c.name else str(k)
        if c.kind == md.THERMAL_TEMPERATURE and (c.n_freezing, c.n_thawing) != (1.0, 1.0):
            out.append((say("fem.deciding.thermal_n_factor", condition=name),
                        [c.n_freezing, c.n_thawing], say("fem.deciding.thermal_n_factor.why")))
        if c.kind == md.THERMAL_THERMOSYPHON:
            out.append((say("fem.deciding.thermal_thermosyphon", condition=name),
                        [c.h, c.maximum, c.difference] + ([c.h_function] if c.h_function else []),
                        say("fem.deciding.thermal_thermosyphon.why")))
    climates = {c.climate for c in m.thermal_conditions if c.kind == md.THERMAL_SURFACE}
    default = md.Climate("")
    for c in m.climates:
        if c.id in climates:
            fixed = [f"{k}={getattr(c, k)}" for k in (
                "displacement", "roughness_heat", "roughness_momentum", "stability", "a_s", "b_s",
                "evaporation")]
            same = all(getattr(c, k) == getattr(default, k) for k in (
                "displacement", "roughness_heat", "roughness_momentum", "stability", "a_s", "b_s",
                "evaporation"))
            out.append((say("fem.deciding.thermal_climate", climate=repr(c.id)), fixed,
                        why(same, "fem.deciding.thermal_climate.why")))
    return out


def thermal_values(m: md.Model) -> list[tuple[str, object, str]]:
    """What decides the heat (rule 12; spec 029), when the thermal analysis
    is enabled: steady or transient, the scheme, the capacity, the steps,
    the initial field, Picard's tolerance and passes, the conductivity of
    every material and the boundary without a condition."""
    from .report_messages import say
    s = m.thermal
    if not s.enabled:
        return []
    default = md.ThermalSettings()

    def why(same, code):
        return say("fem.deciding.thermal_default" if same else "fem.deciding.solver_user") + \
            "; " + say(code)
    from . import thermal as _thermal
    coupled = _thermal.expands(m)
    out = [(say("fem.deciding.thermal_mode"),
            say("fem.deciding.thermal_mode.transient" if s.transient
                else "fem.deciding.thermal_mode.steady"),
            say("fem.deciding.thermal_mode.why_coupled" if coupled
                else "fem.deciding.thermal_mode.why")),
           (say("fem.deciding.thermal_adiabatic"), say("fem.deciding.thermal_adiabatic.value"),
            say("fem.deciding.thermal_adiabatic.why")),
           (say("fem.deciding.thermal_picard"), [s.tolerance, s.max_iterations],
            why((s.tolerance, s.max_iterations) == (default.tolerance, default.max_iterations),
                "fem.deciding.thermal_picard.why"))]
    if s.transient:
        out += [(say("fem.deciding.thermal_theta"), s.theta,
                 why(s.theta == default.theta, "fem.deciding.thermal_theta.why")),
                (say("fem.deciding.thermal_capacity"),
                 say("fem.deciding.dynamic_mass.lumped" if s.lumped
                     else "fem.deciding.dynamic_mass.consistent"),
                 why(not s.lumped, "fem.deciding.thermal_capacity.why")),
                (say("fem.deciding.thermal_steps"), [s.steps, s.growth],
                 why((s.steps, s.growth) == (default.steps, default.growth),
                     "fem.deciding.thermal_steps.why")),
                (say("fem.deciding.thermal_initial"),
                 s.initial_temperature if s.initial == md.THERMAL_UNIFORM else s.initial,
                 say("fem.deciding.thermal_initial.why"))]
    for mat in m.materials:
        p = mat.thermal
        if p is not None and (p.ratio, p.angle) == (1.0, 0.0) and not p.table:
            continue
        if p is not None:
            out.append((say("fem.deciding.thermal_tensor", material=repr(mat.id)),
                        [p.ratio, p.angle] if not p.table else [list(r) for r in p.table],
                        say("fem.deciding.thermal_tensor.why")))
    if _thermal.freezes(m):
        # spec 033 (D13, D15): the method, the constants and the water of every material
        out.append((say("fem.deciding.thermal_freezing_method"),
                    say("fem.deciding.thermal_freezing_method.value"),
                    say("fem.deciding.thermal_freezing_method.why")))
        out.append((say("fem.deciding.thermal_constants"),
                    [s.water_density, s.latent_heat, s.water_heat, s.ice_heat,
                     s.water_conductivity, s.ice_conductivity],
                    why(all(getattr(s, k) == getattr(default, k) for k in (
                        "water_density", "latent_heat", "water_heat", "ice_heat",
                        "water_conductivity", "ice_conductivity")),
                        "fem.deciding.thermal_constants.why")))
        notes = _thermal.freezing_notes(m)["materials"]
        for mid, w in notes.items():
            out.append((say("fem.deciding.thermal_freezing", material=repr(mid)),
                        [f"{k}={v}" for k, v in w.items() if v is not None and v != []],
                        say("fem.deciding.thermal_freezing.why")))
    if s.advection:
        # spec 034 (D4, D11): the advection and the constants it takes
        out.append((say("fem.deciding.thermal_advection"), [s.water_density, s.water_heat],
                    why((s.water_density, s.water_heat) == (default.water_density,
                                                            default.water_heat),
                        "fem.deciding.thermal_advection.why")))
    out += _special_values(m, why, say)
    if coupled:
        # spec 030 (D14): every expansion, nought included, and what it means
        for mat in m.materials:
            if mat.thermal is not None:
                out.append((say("fem.deciding.thermal_expansion", material=repr(mat.id)),
                            mat.thermal.expansion, say("fem.deciding.thermal_expansion.why")))
        for x in m.liner_properties:
            if x.tensile_stiffness is None:
                out.append((say("fem.deciding.thermal_liner_expansion", property=repr(x.id)),
                            x.expansion, say("fem.deciding.thermal_expansion.why")))
    return out


def ssr_values(m: md.Model) -> list[tuple[str, object, str]]:
    """What decides the factor of the strength reduction (rule 12; spec
    009, RF-3, RF-6, RF-8, RF-9), when it is done: its stage, the settings
    of the search (the program's default or the user's), the criterion of
    failure, the rules of the reduction, which material is reduced, how
    many elements the areas leave elastic, and the warnings of a reduced
    material with psi < phi (D7) or with residual values (D10)."""
    from .report_messages import say, word
    s = m.ssr
    if not s.active:
        return []
    default = md.SsrSettings()

    def why(name):
        return say("fem.deciding.ssr_default" if getattr(s, name) == getattr(default, name)
                   else "fem.deciding.solver_user")

    stage = (say("fem.deciding.ssr_stage.last", stage=repr(m.stages[-1].id)) if s.stage is None
             else s.stage)
    out = [(say("fem.deciding.ssr_stage"), stage, say("fem.deciding.ssr_stage.why")),
           (say("fem.deciding.ssr_mode"), s.mode, why("mode"))]
    names = (("initial", "tolerance", "step", "f_min", "f_max", "max_trials") if s.mode == "search"
             else ("initial", "step", "final", "max_trials"))
    out += [(say(f"fem.deciding.ssr_{n}"), getattr(s, n), why(n)) for n in names]
    out += [(say("fem.deciding.ssr_criterion"), say("fem.deciding.ssr_criterion.value"),
             say("fem.deciding.ssr_criterion.why")),
            (say("fem.deciding.ssr_rules"), say("fem.deciding.ssr_rules.value"),
             say("fem.deciding.ssr_rules.why"))]
    used = md.used_materials(m)
    for x in m.materials:
        if x.id not in used:
            continue
        name = repr(x.id)
        if not x.plastic:
            out.append((say("fem.deciding.ssr_material", material=name),
                        say("fem.report.word.no"), say("fem.deciding.ssr_material.elastic")))
            continue
        out.append((say("fem.deciding.ssr_material", material=name),
                    say("fem.report.word.yes" if x.ssr else "fem.report.word.no"),
                    say("fem.deciding.ssr_material.why")))
        if not x.ssr:
            continue
        psi, phi = (x.mg, None) if x.law == md.HOEK_BROWN else (x.psi, x.phi)
        if phi is not None and psi < phi:
            out.append((say("fem.deciding.ssr_dilatancy", material=name), psi,
                        say("fem.deciding.ssr_dilatancy.why")))
        if x.residual_cohesion is not None:
            out.append((say("fem.deciding.ssr_residual", material=name),
                        [x.residual_cohesion, x.residual_phi, x.residual_tension],
                        say("fem.deciding.ssr_residual.why")))
    if m.ssr_areas:
        count = (None if m.mesh is None else sum(area_mask(m.mesh, m.ssr_areas)))
        out.append((say("fem.deciding.ssr_areas", kind=word(m.ssr_areas[0].kind),
                        areas=len(m.ssr_areas)),
                    count, say("fem.deciding.ssr_areas.why")))
    return out


#: The source of each law, said with the result (spec 008, D15).
LAW_SOURCES = {
    md.ELASTIC_LAW: "Zienkiewicz and Taylor (2000), Eqs. (4.15)-(4.16), (5.12)",
    md.MOHR_COULOMB: "de Souza Neto, Peric and Owen (2008), 8.2",
    md.DRUCKER_PRAGER: "de Souza Neto, Peric and Owen (2008), 6.4.4 and 8.3",
    md.HOEK_BROWN: "Clausen (2007), chapter 6",
    md.POWER_CURVE: "Mohr (1900), by Jaeger, Cook and Zimmerman (2007), 4.6",
    md.ANISOTROPIC: "Jaeger, Cook and Zimmerman (2007), 5.10, Eqs. (5.185)-(5.188)",
    md.DUNCAN_CHANG: "Duncan and Chang (1970), Eqs. (5), (6), (12), (13), (15)",
    md.CAM_CLAY: "Potts and Zdravkovic (1999), Eqs. (7.35)-(7.40), (7.51), App. IX.2-IX.3",
    md.STRAIN_HARDENING: "Vermeer and de Borst (1984), Eqs. (6.3), (6.8), (7.1)-(7.4), "
                         "(7.9)-(7.10)",
    md.HARDENING_SOIL: "Schanz (1998), 4.2 and 4.5; Benz (2007), 7.2 and Box 7.1; its case of "
                       "validation, 068",
}


def _hardening_soil_values(mat: md.Material, name: str, say) -> list:
    """Hardening Soil (spec 026; rule 12, RF-4): the internal parameters
    calibrated (with the data they reproduce) or given, p_ref, R_f, K_0^nc,
    s_min, the OCR, the cut-off and the step."""
    out = []
    internal = None
    if mat.complete and mat.hs_internal in md.HS_INTERNALS:
        try:
            law = md.hardening_soil_law(mat)
            internal = [round(law.e_i_ref, 6), round(law.alpha, 6), round(law.ks_kc, 6)]
        except (ValueError, TypeError, ZeroDivisionError, ArithmeticError):
            internal = None
    if mat.hs_internal == md.HS_GIVEN:
        out.append((say("fem.deciding.hs_internal", material=name), internal,
                    say("fem.deciding.hs_internal.given")))
    else:
        out.append((say("fem.deciding.hs_internal", material=name), internal,
                    say("fem.deciding.hs_internal.calibrated", e50=mat.hs_e50, eoed=mat.hs_eoed,
                        k0=None if mat.phi is None else round(md.hs_k0(mat), 6))))
        out.append((say("fem.deciding.hs_k0", material=name),
                    None if mat.phi is None else md.hs_k0(mat),
                    say("fem.deciding.hs_k0.given") if mat.hs_k0 is not None
                    else say("fem.deciding.hs_k0.default")))
    out.append((say("fem.deciding.hs_pref", material=name), mat.hs_pref,
                say("fem.deciding.hs_pref.why")))
    out.append((say("fem.deciding.hs_rf", material=name), mat.hs_rf, say("fem.deciding.hs_rf.why")))
    out.append((say("fem.deciding.hs_smin", material=name), md.hs_smin(mat),
                say("fem.deciding.hs_smin.why")))
    out.append((say("fem.deciding.hs_initial", material=name), mat.hs_ocr,
                say("fem.deciding.hs_initial.why")))
    out.append((say("fem.deciding.hs_tension", material=name), mat.hs_tension,
                say("fem.deciding.hs_tension.why")))
    out.append((say("fem.deciding.hs_scheme", material=name), say("fem.deciding.hs_scheme.value"),
                say("fem.deciding.hs_scheme.why")))
    return out


def _strain_hardening_values(mat: md.Material, name: str, say) -> list:
    """The hardening-softening law (spec 024; rule 12): its hardening law,
    phi_cv of its dilatancy and the integration in Python."""
    out = []
    if mat.sh_hardening == md.SH_TABLE:
        out.append((say("fem.deciding.sh_table", material=name),
                    None if mat.sh_table is None else [list(r) for r in mat.sh_table],
                    say("fem.deciding.sh_table.why")))
    else:
        out.append((say("fem.deciding.sh_source", material=name),
                    [mat.sh_phi, mat.sh_c, mat.sh_ef, mat.sh_ec],
                    say("fem.deciding.sh_source.why") if mat.sh_ec is not None
                    else say("fem.deciding.sh_source.no_softening")))
    cv = None
    if mat.complete and mat.sh_hardening in md.SH_HARDENINGS:
        try:
            from ..engine.reference.strain_hardening import sin_cv
            cv = round(math.degrees(math.asin(sin_cv(md.strain_hardening_law(mat)))), 4)
        except (ValueError, TypeError, ZeroDivisionError):
            cv = None
    out.append((say("fem.deciding.sh_dilatancy", material=name), [mat.sh_psi, cv],
                say("fem.deciding.sh_dilatancy.no_contraction")
                if mat.sh_dilatancy == md.SH_NO_CONTRACTION else say("fem.deciding.sh_dilatancy.why")))
    out.append((say("fem.deciding.sh_scheme", material=name), say("fem.deciding.sh_scheme.value"),
                say("fem.deciding.sh_scheme.why")))
    return out


def law_values(mat: md.Material) -> list[tuple[str, object, str]]:
    """The law of a material and the values of it that decide the result
    with no drawing of their own (rule 12; spec 008, D4-D8, RF-13)."""
    from .report_messages import say
    name = repr(mat.id)
    out = [(say("fem.deciding.law", material=name), mat.law,
            say("fem.deciding.law.why", source=LAW_SOURCES.get(mat.law, mat.law)))]
    if mat.law == md.MOHR_COULOMB:
        out.append((say("fem.deciding.tension", material=name),
                    say("fem.deciding.tension.none") if mat.tension is None else mat.tension,
                    say("fem.deciding.tension.why")))
        if mat.residual_cohesion is not None:
            out.append((say("fem.deciding.residual", material=name),
                        [mat.residual_cohesion, mat.residual_phi, mat.residual_tension],
                        say("fem.deciding.residual.why")))
    if mat.law == md.STRAIN_HARDENING:
        out += _strain_hardening_values(mat, name, say)
    if mat.law == md.HARDENING_SOIL:
        out += _hardening_soil_values(mat, name, say)
    if mat.law in (md.MOHR_COULOMB, md.DRUCKER_PRAGER) and mat.phi is not None:
        out.append((say("fem.deciding.dilatancy", material=name), mat.psi,
                    say("fem.deciding.dilatancy.why") if mat.psi < mat.phi
                    else say("fem.deciding.dilatancy.associated")))
    if mat.law == md.DRUCKER_PRAGER and mat.phi is not None:
        law = DruckerPrager(1.0, 0.0, 1.0, math.radians(mat.phi), math.radians(mat.psi), mat.fit)
        out.append((say("fem.deciding.fit", material=name), mat.fit,
                    say("fem.deciding.fit.why", eta=f"{law.eta:.6g}", xi=f"{law.xi:.6g}",
                        eta_bar=f"{law.eta_bar:.6g}")))
    if mat.law == md.HOEK_BROWN:
        try:
            values = list(_hoek_brown_values(mat, mat.gsi, mat.mb, mat.s, mat.a, name))
        except md.ModelError:
            values = None
        out.append((say("fem.deciding.hoek_brown", material=name), values,
                    say("fem.deciding.hoek_brown.gsi") if mat.gsi is not None
                    else say("fem.deciding.hoek_brown.given")))
        out.append((say("fem.deciding.tension", material=name),
                    say("fem.deciding.tension.none_hb") if mat.tension is None else mat.tension,
                    say("fem.deciding.tension.why_hb") if values is None or mat.sigma_ci is None
                    else say("fem.deciding.tension.apex_hb",
                             apex=f"{values[1] * mat.sigma_ci / values[0]:.4g}")))
        if values is not None:
            out.append((say("fem.deciding.dilatancy", material=name), mat.mg,
                        say("fem.deciding.dilatancy.why_hb") if mat.mg < values[0]
                        else say("fem.deciding.dilatancy.associated")))
        if mat.residual_mb is not None or mat.residual_gsi is not None:
            out.append((say("fem.deciding.residual", material=name),
                        [mat.residual_mb, mat.residual_s, mat.residual_a, mat.residual_gsi],
                        say("fem.deciding.residual.why")))
    if mat.law == md.POWER_CURVE:
        out.append((say("fem.deciding.power_curve", material=name),
                    [mat.pc_a, mat.pc_b, mat.pc_d], say("fem.deciding.power_curve.why")))
        out.append((say("fem.deciding.pc_dilation", material=name), mat.pc_dilation,
                    say("fem.deciding.pc_dilation.why")))
    if mat.law == md.ANISOTROPIC:
        out.append((say("fem.deciding.anisotropic", material=name),
                    [mat.e1, mat.e2, mat.e1 if mat.aniso_kind == md.TRANSVERSE else mat.e3,
                     mat.nu12, mat.nu13,
                     (None if mat.nu12 is None or mat.e1 is None or mat.e2 is None
                      else mat.nu12 * mat.e2 / mat.e1) if mat.aniso_kind == md.TRANSVERSE
                     else mat.nu23, mat.g12],
                    say("fem.deciding.anisotropic.why")))
        out.append((say("fem.deciding.aniso_angle", material=name), mat.aniso_angle,
                    say("fem.deciding.aniso_angle.why")))
    if mat.law == md.DUNCAN_CHANG:
        out.append((say("fem.deciding.duncan_chang", material=name),
                    [mat.dc_k, mat.dc_kur, mat.dc_n, mat.dc_rf, mat.dc_ef],
                    say("fem.deciding.duncan_chang.why")))
        if mat.dc_dphi:
            out.append((say("fem.deciding.dc_dphi", material=name), [mat.phi, mat.dc_dphi],
                        say("fem.deciding.dc_dphi.why")))
        out.append((say("fem.deciding.dc_pa", material=name), mat.dc_pa,
                    say("fem.deciding.dc_pa.why")))
        out.append((say("fem.deciding.dc_poisson", material=name),
                    [mat.dc_kb, mat.dc_m] if mat.dc_poisson == md.DC_BULK else mat.nu,
                    say("fem.deciding.dc_poisson.bulk") if mat.dc_poisson == md.DC_BULK
                    else say("fem.deciding.dc_poisson.constant")))
        out.append((say("fem.deciding.dc_scheme", material=name), say("fem.deciding.dc_scheme.value"),
                    say("fem.deciding.dc_scheme.why")))
    if mat.law == md.CAM_CLAY:
        out.append((say("fem.deciding.cam_clay", material=name),
                    [mat.cc_m, mat.cc_lambda, mat.cc_kappa, mat.cc_n],
                    say("fem.deciding.cam_clay.why")))
        out.append((say("fem.deciding.cc_pref", material=name), mat.cc_pref,
                    say("fem.deciding.cc_pref.why")))
        out.append((say("fem.deciding.cc_shear", material=name),
                    getattr(mat, md.CC_SHEAR_VALUE.get(mat.cc_shear, "cc_g")),
                    say("fem.deciding.cc_shear.nu") if mat.cc_shear == md.CC_NU
                    else say("fem.deciding.cc_shear.ratio") if mat.cc_shear == md.CC_RATIO
                    else say("fem.deciding.cc_shear.g")))
        out.append((say("fem.deciding.cc_initial", material=name),
                    mat.cc_pc if mat.cc_initial == md.CC_PC else mat.cc_ocr,
                    say("fem.deciding.cc_initial.pc") if mat.cc_initial == md.CC_PC
                    else say("fem.deciding.cc_initial.ocr")))
    for v in mat.variations:
        if v.reference == md.TABLE:
            out.append((say("fem.deciding.variation", material=name, parameter=v.parameter),
                        [list(r) for r in v.table or ()], say("fem.deciding.variation.table")))
            continue
        out.append((say("fem.deciding.variation", material=name, parameter=v.parameter),
                    [v.reference, v.datum, v.rate, v.cutoff],
                    say("fem.deciding.variation.slope") if v.reference == md.SLOPE_DISTANCE
                    else say("fem.deciding.variation.why")))
    return out


def young_value(p: variations.ModulusProfile) -> tuple[str, object, str]:
    """The least E a calculation uses of a material whose E varies with
    depth, with its x and y; and, where the mesh may not resolve it, that it
    may not (rule 12; spec 039, D14)."""
    from .report_messages import say
    why = (say("fem.deciding.least_young.steep", low=f"{p.low:.4g}", high=f"{p.high:.4g}",
               x=f"{p.corner[0]:.4g}", y=f"{p.corner[1]:.4g}") if p.steep
           else say("fem.deciding.least_young.why"))
    return (say("fem.deciding.least_young", material=repr(p.material)),
            [float(f"{v:.6g}") for v in (p.least, *p.at)], why)


def complement_values(m: md.Model) -> list[tuple[str, object, str]]:
    """What decides the seismic and the tension cracks (rule 12; spec 020,
    D5, D6, D2, D3), when the model has them."""
    from .report_messages import say
    out = []
    if any(s.kh or s.kv for s in m.stages):
        out.append((say("fem.deciding.seismic"), [[s.kh, s.kv] for s in m.stages],
                    say("fem.deciding.seismic.why")))
    for b, c in cracks.cracks(m):
        value = c.water
        if c.water == md.CRACK_PERCENT:
            value = [c.water, c.percent]
        elif c.water == md.CRACK_ELEVATION:
            value = [c.water, c.elevation]
        elif c.water == md.CRACK_DEPTH:
            value = [c.water, c.depth]
        elif c.surface is not None:                                  # spec 041, D3
            value = [c.water, c.surface]
        out.append((say("fem.deciding.crack", crack=repr(b.id)), value,
                    say("fem.deciding.crack.why")))
    return out


def solver_values(sv: md.SolverSettings, elastic: bool) -> list[tuple[str, object, str]]:
    """The settings of the solution every stage is solved with, as (what,
    value, why): what ``stage_settings`` gives the engine. ``elastic``:
    every material of the model is elastic, and the steps are one."""
    from .report_messages import say
    default = md.SolverSettings()

    def why(*names):
        same = all(getattr(sv, n) == getattr(default, n) for n in names)
        return say("fem.deciding.solver_default" if same else "fem.deciding.solver_user")

    if elastic:
        steps = [(say("fem.deciding.solver_steps"), ELASTIC_STEPS,
                  say("fem.deciding.solver_steps.elastic"))]
    else:
        value = {"equal": sv.steps, "factors": list(sv.factors or ()),
                 "automatic": list(sv.automatic or ())}[sv.mode]
        steps = [(say("fem.deciding.solver_mode"), sv.mode, why("factors", "automatic")),
                 (say("fem.deciding.solver_steps"), value, why("steps", "factors", "automatic"))]
    # the line search the engine is given: its values are not the model's to set, and they
    # change the result, so they go with it (rule 12; spec 007, T15)
    search = sv.engine()["line_search"]
    path = [(say("fem.deciding.solver_regularized"), sv.regularized,
             say("fem.deciding.solver_regularized.why") if sv.regularized
             else say("fem.deciding.solver_user"))]
    if sv.regularized:
        def source(name):
            return (say(f"fem.deciding.solver_{name}.why")
                    if getattr(sv, name) == getattr(default, name)
                    else say("fem.deciding.solver_user"))
        path += [(say("fem.deciding.solver_regularized_kappa"), sv.regularized_kappa,
                  source("regularized_kappa")),
                 (say("fem.deciding.solver_regularized_relaxations"), sv.regularized_relaxations,
                  source("regularized_relaxations"))]
    return steps + [
        (say("fem.deciding.solver_tolerance"), sv.tolerance, why("tolerance")),
        (say("fem.deciding.solver_max_iterations"), sv.max_iterations, why("max_iterations")),
        (say("fem.deciding.solver_max_cuts"), sv.max_cuts, why("max_cuts")),
        (say("fem.deciding.solver_line_search"), sv.line_search,
         say("fem.deciding.solver_user") if search is None else
         say("fem.deciding.solver_line_search.why", tolerance=search.tolerance,
             amplification=search.amplification, smallest=search.smallest,
             largest=search.largest, searches=search.searches)),
    ] + path
