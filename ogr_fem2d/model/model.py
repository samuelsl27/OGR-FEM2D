# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The FEM model and its validation (spec 004, RF-1, RF-3, RF-5, RF-6; the
file, section by section, in docs/modelo/formato.md).

A model is a VALUE: frozen dataclasses, so every edit gives a new model and
undoing is going back to the one before (``history``). It holds:

* the kind of analysis (plane strain or axisymmetry), the unit system the
  user sees (D5: the values are always in m, kN, kPa and kN/m3; the system
  only changes what is shown) and a summary;
* the boundaries (RF-1): one external (closed), material (open or closed),
  excavation (closed) and stage boundaries (open or closed: the ones that
  split a region to excavate it in parts). Every segment may carry an arc
  (its centre: the minor arc, as in the mesher, spec 003, D3 and D4) and a
  forced number of divisions (RF-2, D2). Boundaries meet only at vertices
  they share (D15); ``regions`` resolves the regions from them;
* the materials (RF-6): E and nu (None until given: a model opened from
  OGR Slip2D has none, and is not translated to the engine until they are,
  D16), the unit weight, the mode of initial loading (D11), and since spec
  008 (D15) the law, elastic or plastic (LAWS), with its parameters in kPa
  and degrees (LAW_PARAMETERS);
* the stages (RF-3, D10): an ordered list, each with a stable id and a name;
* the assignments (D15, D10): a point of each region, its material, and
  whether it is excavated in each stage. The material of the first stage is
  that of the initial state too, the state the field stress is the stress
  of. Since spec 012 a region may change material from a stage on (D3), may
  come back after being excavated (D2: unstressed), and releases its
  excavation force by the fractions of each stage (D1);
* the field stress (RF-7, D14): constant, or gravitational with a surface
  and horizontal strata, compression positive (D6);
* the conditions (RF-9, D7, D16) and the loads (RF-10) on the geometry: on a
  span of a boundary (from one of its vertices to another, forward in its
  order of vertices; or all of it) or on a vertex, with their state in every
  stage: whether a restraint acts, the factor of an imposed displacement or
  of a load (D10: total = factor x value; a factor 0 makes a load nought,
  None makes an imposed displacement not act). The default condition of the
  external boundary is written explicitly (rule 12);
* the settings of the mesh (those of the mesher, spec 003) and the mesh
  itself (D3), with the fingerprint of the mesher input it came from;
* since spec 009 (D15): the strength reduction (SSR), its settings
  (``SsrSettings``: whether it is done, on which stage, how the factor is
  searched), whether each material is reduced (``Material.ssr``, D11) and
  the areas of search or exclusion (``SsrArea``, D12: closed polygons that
  do not enter the mesh); and how many processors the trials may use
  (``SolverSettings.cpu_percent``, D18: it changes no number);
* since spec 013 (D14): the liners. Their properties (``LinerProperty``, a
  table like the materials': the formulation of their beams, the components
  of their section and the layers of the plastic ones) and the liners
  (``Liner``: a property on a span, the stages it is installed in, its
  hinges at vertices of the span and whether each end has its rotation
  held);
* since spec 014 (D14): the bolts. Their properties (``BoltProperty``, a
  table: the kind, end anchored, fully bonded, with an interface or a
  tieback; E, the diameter or the area, the capacity and the residual, the
  spacing out of the plane, the interface's stiffness and strength, the
  plate, the bonded length of a tieback, the pretension and its mode) and
  the bolts (``Bolt``: a property from a head to a tail, free in the plane,
  the stages it is installed in, the pull-out force on its head and its
  factors, its name and the pattern it came from);
* since spec 015 (D9, D10): the joints. Their properties
  (``JointProperty``, a table: the criterion, elastic, Mohr-Coulomb or
  Barton-Bandis; kn and ks; c, phi, psi, the tension cut-off and the
  residual; JRC, JCS, phi_r and phi_max; whether the strength reduction
  reduces it), the joints (``Joint``: a boundary of kind ``joint``, an open
  polyline cut with the others as they are, its property, its two ends,
  the stages it is installed in and those it slips in, the network it came
  from) and the networks of parallel joints (``JointNetwork``, D10);
* since spec 010 (D3, D5, D6): the water. The water surfaces
  (``WaterSurface``: water tables and piezometric lines, polylines out of
  the mesh), the water of every material (its method of the core,
  ``ogr_core.materials.PorePressureType``: none, water table, piezometric
  line, Ru or constant; its surface in each stage; Hu or the automatic Hu;
  ru; the constant u; whether the grid governs it; the saturated unit weight
  and whether it is used; K and Kz of the gravitational field with the real
  surface), the water settings of the model (``WaterSettings``: gamma_w, the
  default Hu, the automatic Hu for every material, and the grid of pressures,
  ``WaterGrid``).

problems() checks everything the model can say about itself and returns
every problem found, each with its rule and its site; validate() raises
ModelError with all of them. A model can be valid as a document and still
not be ready for the engine (a material without E): that the translation
says (``translate``).

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field

from ogr_core.loads.loads import LoadOrientation
from ogr_core.units.unit_system import SYSTEMS

from ..engine.initial_stress import Stratum
from ..engine import model as _engine
from ..engine.model import Problem
from ..engine.reference import solver as _solver
from ..engine.reference.quadrature import AXISYMMETRIC, PLANE_STRAIN
from ..engine import strength_reduction as _ssr
from ..mesh import geometry as g
from ..mesh.mesher import Boundary as MeshBoundary

ANALYSES = (PLANE_STRAIN, AXISYMMETRIC)

EXTERNAL = "external"
MATERIAL = "material"
EXCAVATION = "excavation"
STAGE = "stage"
#: a joint (spec 015, D9): an open polyline that parts the mesh, not a
#: side of any region
JOINT = "joint"
#: a tension crack (spec 020, D2): an open polyline with x strictly monotonic
#: that parts the regions like a material boundary; the zone of cracks is
#: what lies above it
TENSION_CRACK = "tension_crack"
BOUNDARY_KINDS = (EXTERNAL, MATERIAL, EXCAVATION, STAGE, JOINT, TENSION_CRACK)
#: the kinds that must be closed (M05 of the interface analysis)
CLOSED_KINDS = (EXTERNAL, EXCAVATION)

#: Initial loading of a material (D11; D03, P05 and M10 of the interface
#: analysis): the field stress only, the field stress and the self weight,
#: the self weight only, or nothing.
FIELD_STRESS = "field_stress"
FIELD_AND_BODY = "field_stress_and_body_force"
BODY_FORCE = "body_force"
NO_LOADING = "none"
INITIAL_LOADINGS = (FIELD_STRESS, FIELD_AND_BODY, BODY_FORCE, NO_LOADING)

#: Conditions (RF-9): restrained in x, in y or both, freed, or an imposed
#: displacement.
X, Y, XY, FREE, DISPLACEMENT = "x", "y", "xy", "free", "displacement"
RESTRAINTS = (X, Y, XY, FREE)
#: spec 016 (D1, D2): a span of the external boundary that goes on to
#: infinity (infinite elements), in every stage
INFINITE = "infinite"
#: spec 042 (D14): a spring to the ground at a vertex, installed and taken out by stages
SPRING = "spring"
CONDITION_KINDS = RESTRAINTS + (DISPLACEMENT, INFINITE, SPRING)
#: what the external boundary is where nothing else is said
#: spec 042 (D2): its laterals fixed in x, its base in x and y and the rest,
#: the surface of the ground, free (``terrain.sides``)
SIDES_BASE = "sides_base"
DEFAULT_RESTRAINTS = RESTRAINTS + (SIDES_BASE, INFINITE)

#: The orientations of a load, the core's (ogr_core.loads.LoadOrientation).
NORMAL = LoadOrientation.NORMAL_TO_BOUNDARY.value
VERTICAL = LoadOrientation.VERTICAL.value
HORIZONTAL = LoadOrientation.HORIZONTAL.value
ANGLE_FROM_HORIZONTAL = LoadOrientation.ANGLE_FROM_HORIZONTAL.value
ANGLE_TO_BOUNDARY = LoadOrientation.ANGLE_TO_BOUNDARY.value
ORIENTATIONS = tuple(o.value for o in LoadOrientation)
#: a point has no boundary of its own to be normal to
POINT_ORIENTATIONS = (VERTICAL, HORIZONTAL, ANGLE_FROM_HORIZONTAL)

DEFAULT_UNITS = "metric_kpa"
#: the units of time and of permeability shown (spec 037, D19), each its
#: number of seconds and of metres per second: what is kept is in s and m/s
TIME_UNITS = {"s": 1.0, "min": 60.0, "h": 3600.0, "d": 86400.0}
PERMEABILITY_UNITS = {"m/s": 1.0, "cm/s": 0.01, "m/d": 1.0 / 86400.0,
                      # a foot is 0.3048 m (spec 040, D4)
                      "ft/s": 0.3048, "ft/d": 0.3048 / 86400.0}

#: The laws of a material (spec 008, D15) and the parameters of each, in
#: kPa and degrees (the engine's in radians, converted in translate).
ELASTIC_LAW, MOHR_COULOMB, DRUCKER_PRAGER, HOEK_BROWN = (
    "elastic", "mohr_coulomb", "drucker_prager", "hoek_brown")
#: the power curve (spec 020, D8-D11): tau = a (sigma_n + d)^b, the
#: dilatancy ratio r = psi / phi of the tangent
POWER_CURVE = "power_curve"
#: the anisotropic elasticity (spec 022, D2-D8): orthotropic or transversely
#: isotropic in the axes of the material, the angle of axis 1 from x
#: (degrees, anticlockwise); elastic, with no E and nu of its own
ANISOTROPIC = "anisotropic"
#: the hyperbolic law of Duncan and Chang (1970) (spec 022, part F, D22-D29):
#: K, Kur, n, Rf, E_f (kPa), pa (kPa, 1 atm until given), c and phi of
#: Mohr-Coulomb's fields, and Poisson's ratio constant (nu, the material's) or
#: the bulk modulus of Duncan et al. (1980) (Kb, m)
DUNCAN_CHANG = "duncan_chang"
#: modified Cam-Clay (spec 023, D2-D7): M, lambda, kappa, N the specific
#: volume of the virgin line at p' = p_ref (kPa, 1 until given), the shear
#: modulus G constant or Poisson's ratio constant (the material's nu), and the
#: initial surface by OCR (= p_c / p') or by the preconsolidation pressure
CAM_CLAY = "cam_clay"
#: the hardening-softening Mohr-Coulomb of Vermeer and de Borst (1984) (spec
#: 024, D1-D4): E and nu; the limit dilatancy psi; the source's law (the limit
#: friction phi, the intact cohesion c, eps_f and, for the softening, eps_c) or
#: a table of rows (kappa, phi in degrees, c in kPa); Rowe's dilatancy with or
#: without contraction
STRAIN_HARDENING = "strain_hardening"
#: Hardening Soil (spec 026, D20): E_50^ref, E_oed^ref and E_ur^ref (kPa), m,
#: p_ref (kPa, 100 until given), R_f (0.9 until given), K_0^nc (1 - sin phi
#: until given), the tension cut-off (kPa, 0), the OCR (1), s_min (kPa,
#: p_ref / 100 until given) and the internal parameters calibrated from E_50,
#: E_oed and K_0^nc or given (E_i^ref, alpha, K_s/K_c); c, phi and psi of
#: Mohr-Coulomb's fields, nu the material's (nu_ur)
HARDENING_SOIL = "hardening_soil"
LAWS = (ELASTIC_LAW, MOHR_COULOMB, DRUCKER_PRAGER, HOEK_BROWN, POWER_CURVE, ANISOTROPIC,
        DUNCAN_CHANG, CAM_CLAY, STRAIN_HARDENING, HARDENING_SOIL)
#: the two forms of Poisson's ratio of Duncan-Chang (D24) and pa by default (D28)
DC_CONSTANT, DC_BULK = "constant", "bulk"
DC_FORMS = (DC_CONSTANT, DC_BULK)
DC_PA = 101.325
#: what a Duncan-Chang material needs, besides its form's
DC_REQUIRED = ("dc_k", "dc_kur", "dc_n", "dc_rf", "dc_ef", "cohesion", "phi")
#: the two forms of the shear of Cam-Clay (D2), its two initial surfaces (D7)
#: and p_ref by default (D3)
#: and, since spec 042 (D29), proportional to the size of the yield surface
CC_G, CC_NU, CC_RATIO = "g", "nu", "ratio"
CC_SHEAR_FORMS = (CC_G, CC_NU, CC_RATIO)
#: the value of a material each form reads
CC_SHEAR_VALUE = {CC_G: "cc_g", CC_NU: "nu", CC_RATIO: "cc_g_ratio"}
CC_OCR, CC_PC = "ocr", "pc"
CC_INITIALS = (CC_OCR, CC_PC)
CC_PREF = 1.0
#: what a Cam-Clay material needs, besides its forms'
CC_REQUIRED = ("cc_m", "cc_lambda", "cc_kappa", "cc_n")
#: the two hardening laws of the hardening-softening law (D3) and its two
#: dilatancies (D4)
SH_SOURCE, SH_TABLE = "source", "table"
SH_HARDENINGS = (SH_SOURCE, SH_TABLE)
SH_ROWE, SH_NO_CONTRACTION = "rowe", "no_contraction"
SH_DILATANCIES = (SH_ROWE, SH_NO_CONTRACTION)
#: what each hardening law needs, besides E, nu and psi
SH_REQUIRED = {SH_SOURCE: ("sh_phi", "sh_c", "sh_ef"), SH_TABLE: ("sh_table",)}
#: the most rows of a table (the engine's, D3)
SH_MAX_ROWS = 50
#: the internal parameters of Hardening Soil, calibrated or given (D7), and
#: the values until given (D20)
HS_CALIBRATED, HS_GIVEN = "calibrated", "given"
HS_INTERNALS = (HS_CALIBRATED, HS_GIVEN)
HS_PREF, HS_RF = 100.0, 0.9
#: what a Hardening Soil material needs, and what each way of the internal
#: parameters needs besides (the rest does nothing with it, rule 7)
HS_REQUIRED = ("nu", "cohesion", "phi", "hs_eur", "hs_m")
HS_BY_INTERNALS = {HS_CALIBRATED: ("hs_e50", "hs_eoed"), HS_GIVEN: ("hs_ei", "hs_alpha", "hs_kskc")}
#: the laws that never yield (spec 022): the isotropic and the anisotropic
ELASTIC_LAWS = (ELASTIC_LAW, ANISOTROPIC)
#: the two anisotropic materials (D4) and the constants each one asks
TRANSVERSE, ORTHOTROPIC = "transverse", "orthotropic"
ANISO_KINDS = (TRANSVERSE, ORTHOTROPIC)
ANISO_CONSTANTS = {TRANSVERSE: ("e1", "e2", "nu12", "nu13", "g12"),
                   ORTHOTROPIC: ("e1", "e2", "e3", "nu12", "nu13", "nu23", "g12")}
LAW_PARAMETERS = {
    ELASTIC_LAW: (),
    MOHR_COULOMB: ("cohesion", "phi", "psi", "tension", "residual_cohesion", "residual_phi",
                   "residual_tension"),
    DRUCKER_PRAGER: ("cohesion", "phi", "psi", "fit"),
    HOEK_BROWN: ("sigma_ci", "mb", "s", "a", "gsi", "mi", "disturbance", "mg", "residual_mb",
                 "residual_s", "residual_a", "residual_gsi", "tension"),
    POWER_CURVE: ("pc_a", "pc_b", "pc_d", "pc_dilation"),
    ANISOTROPIC: ("aniso_kind", "e1", "e2", "e3", "nu12", "nu13", "nu23", "g12", "aniso_angle"),
    DUNCAN_CHANG: ("cohesion", "phi", "dc_k", "dc_kur", "dc_n", "dc_rf", "dc_ef", "dc_pa",
                   "dc_poisson", "dc_kb", "dc_m", "dc_dphi"),
    CAM_CLAY: ("cc_m", "cc_lambda", "cc_kappa", "cc_n", "cc_pref", "cc_shear", "cc_g", "cc_g_ratio",
               "cc_initial", "cc_ocr", "cc_pc"),
    STRAIN_HARDENING: ("sh_hardening", "sh_phi", "sh_psi", "sh_c", "sh_ef", "sh_ec", "sh_table",
                       "sh_dilatancy"),
    HARDENING_SOIL: ("cohesion", "phi", "psi", "hs_e50", "hs_eoed", "hs_eur", "hs_m", "hs_pref",
                     "hs_rf", "hs_k0", "hs_tension", "hs_ocr", "hs_smin", "hs_internal", "hs_ei",
                     "hs_alpha", "hs_kskc"),
}
#: the parameters of a law that have a value until given (said with the
#: result, rule 12)
DEFAULTED_PARAMETERS = ("psi", "mg", "fit", "pc_dilation", "aniso_kind", "aniso_angle", "dc_pa",
                        "dc_poisson", "dc_dphi", "cc_pref", "cc_shear", "cc_initial", "sh_hardening",
                        "sh_dilatancy", "hs_pref", "hs_rf", "hs_tension", "hs_ocr", "hs_internal")

#: The variations with depth (spec 020, D13): which parameters, and from
#: which reference the depth is measured: a datum (signed) or the top of the
#: region of the point in its vertical; since spec 042 (D32), the distance to
#: the ground surface, or no line at all: a table of values by elevation
VARIATION_PARAMETERS = ("E", "cohesion")
DATUM, LAYER_TOP = "datum", "layer_top"
SLOPE_DISTANCE, TABLE = "slope_distance", "table"
VARIATION_REFERENCES = (DATUM, LAYER_TOP, SLOPE_DISTANCE, TABLE)
#: the laws whose cohesion may vary
COHESION_LAWS = (MOHR_COULOMB, DRUCKER_PRAGER)

#: The water of a tension crack (spec 020, D3): the core's modes
#: (``ogr_core.geometry.tension_crack.WaterLevelMode``) but those of a water
#: surface (D21)
CRACK_DRY, CRACK_FILLED, CRACK_PERCENT = "dry", "filled", "percent_filled"
CRACK_ELEVATION, CRACK_DEPTH = "filled_below_elevation", "filled_to_depth"
#: up to a water table or a piezometric line (spec 041, D3), which the crack
#: names, and the kind of surface each asks
CRACK_WATER_TABLE, CRACK_PIEZOMETRIC = "use_water_table", "use_piezometric"
CRACK_WATERS = (CRACK_DRY, CRACK_FILLED, CRACK_PERCENT, CRACK_ELEVATION, CRACK_DEPTH,
                CRACK_WATER_TABLE, CRACK_PIEZOMETRIC)
#: The matches of Drucker-Prager to Mohr-Coulomb (engine, drucker_prager.FITS).
DP_FITS = ("plane_strain", "outer", "inner")

#: The kinds of a water surface (the core's ``BoundaryType``: only these two
#: are assigned to materials).
WATER_TABLE, PIEZOMETRIC = "water_table", "piezometric"
WATER_SURFACE_KINDS = (WATER_TABLE, PIEZOMETRIC)
#: The methods of the pore pressure of a material, with the values of the
#: core's ``PorePressureType`` (spec 010, D3); since spec 017 (D6) the
#: finite-element flow, ``fem`` (the core's ``FEM_SEEPAGE``).
PORE_NONE, PORE_RU, PORE_CONSTANT, PORE_FEM = "none", "ru", "constant", "fem"
PORE_METHODS = (PORE_NONE, WATER_TABLE, PIEZOMETRIC, PORE_RU, PORE_CONSTANT, PORE_FEM)
#: The conditions of the flow (spec 017, D5), the core's ``BCType`` but the
#: two of a flux, which say where they go: a total head (m), a pressure head
#: (m), zero pressure, a flow at a vertex (m3/s per metre; of the whole ring
#: in axisymmetry), an infiltration normal to a span (m/s, positive into the
#: ground) and the unknown one (a seepage face: P = 0 or Q = 0)
TOTAL_HEAD, PRESSURE_HEAD, ZERO_PRESSURE = "total_head", "pressure_head", "zero_pressure"
NODAL_FLOW, INFILTRATION, UNKNOWN = "nodal_flow", "infiltration", "unknown"
FLOW_KINDS = (TOTAL_HEAD, PRESSURE_HEAD, ZERO_PRESSURE, NODAL_FLOW, INFILTRATION, UNKNOWN)
#: the kinds with a value in every stage; the heads; those of a flux, which
#: carry the box of the seepage face (D3)
FLOW_VALUED = (TOTAL_HEAD, PRESSURE_HEAD, NODAL_FLOW, INFILTRATION)
FLOW_HEADS = (TOTAL_HEAD, PRESSURE_HEAD, ZERO_PRESSURE)
FLOW_FLUXES = (NODAL_FLOW, INFILTRATION)
#: The field a transient flow starts from (spec 018, D5): the steady flow of
#: the conditions of the first stage, or a pressure head uniform in the flow
#: (spec 041, D18: "water_table", the head of a water table of the model)
FLOW_INITIALS = ("steady", "pressure_head", "water_table")
#: where the mv of a material comes from (spec 041, D5): given, or the
#: confined modulus of its elasticity
MV_GIVEN, MV_ELASTICITY = "given", "elasticity"
MV_SOURCES = (MV_GIVEN, MV_ELASTICITY)
#: The methods of chi of the effective stress of Bishop (1959) over the free
#: surface (spec 018, D8, D9): none (the suction is cut, spec 017, D6),
#: Bishop (1959) chi = Sr, Bolzon et al. (1996) chi = Se, Gudehus (1995)
#: chi = Sr (2 - Sr) and Khalili et al. (2004) chi = (s/se)^-0.55
CHI_METHODS = ("none", "bishop", "bolzon", "gudehus", "khalili")
#: the retention of van Genuchten (1980) of a material that is not of the
#: function k(psi) of van Genuchten (spec 018, D3): its own alpha and n
RETENTION_OWN = ("wc_alpha", "wc_n")
#: The drainage of a material in a stage of no time (spec 019, D6): drained
#: (its excess does not build up) or undrained (coupled to its pore water)
DRAINED, UNDRAINED = "drained", "undrained"
DRAINAGES = (DRAINED, UNDRAINED)
#: The permeability functions k(psi) of the core that the flow offers (spec
#: 017, D4: constant by default; not the core's Simple, which has no published
#: source), with the parameters each reads: Brooks and Corey (1964) lambda and
#: psi_b (kPa); Fredlund and Xing (1994) a (kPa), b and c; Gardner (1958) a
#: (1/m^n) and n; van Genuchten (1980) alpha (1/m), n and m (None: 1 - 1/n);
#: a table of the user, (suction in kPa, k in m/s), whose first point is Ks
K_PSI_MODELS = ("constant", "brooks_corey", "fredlund_xing", "gardner", "van_genuchten",
                "user")
K_PSI_PARAMETERS = {"constant": (), "brooks_corey": ("bc_lambda", "bc_psi_b"),
                    "fredlund_xing": ("fx_a", "fx_b", "fx_c"), "gardner": ("gardner_a", "gardner_n"),
                    "van_genuchten": ("vg_alpha", "vg_n", "vg_m"), "user": ()}
#: what the values of a grid are (the core's ``GridValueType``) and how it is
#: interpolated (``water_pressure_grid.INTERPOLATIONS``; D9)
GRID_KINDS = ("total_head", "pressure_head", "pore_pressure")
GRID_INTERPOLATIONS = ("tps", "idw")

Point = tuple[float, float]


# ---------------------------------------------------------------- geometry
@dataclass(frozen=True)
class SegmentAttr:
    """What the mesher needs of segment ``index`` of a boundary (the side
    from vertex ``index`` to the next): an arc, by its centre, and a forced
    number of divisions (RF-2); with them, their growth (spec 042, D11): how
    many times each is longer than the one before, from vertex ``index`` to
    the next (1: equal)."""
    index: int
    arc: Point | None = None
    divisions: int | None = None
    growth: float = 1.0


@dataclass(frozen=True)
class Boundary:
    """A boundary: its kind, its vertices in order, whether it closes, and
    the attributes of the segments that have any."""
    id: str
    kind: str
    vertices: tuple[Point, ...]
    closed: bool
    segments: tuple[SegmentAttr, ...] = ()
    name: str = ""

    @property
    def n_segments(self) -> int:
        n = len(self.vertices)
        return n if self.closed else max(0, n - 1)

    def segment(self, k: int) -> tuple[Point, Point]:
        n = len(self.vertices)
        return self.vertices[k], self.vertices[(k + 1) % n]

    def attr(self, k: int) -> SegmentAttr | None:
        for s in self.segments:
            if s.index == k:
                return s
        return None


@dataclass(frozen=True)
class Span:
    """A stretch of a boundary: from vertex ``start`` to vertex ``end``,
    forward in the boundary's order of vertices (round the end of a closed
    one if need be); both None is the whole boundary."""
    boundary: str
    start: Point | None = None
    end: Point | None = None


# ---------------------------------------------------------- tension cracks
@dataclass(frozen=True)
class TensionCrack:
    """The water of a tension crack (spec 020, D3), keyed by its boundary (of
    kind TENSION_CRACK; one without an entry is dry): the mode (CRACK_WATERS),
    the percentage of the crack filled, the elevation below which it is filled
    and the depth from the top to which it is; and, filled up to a water table
    or a piezometric line, the id of that surface (spec 041, D3)."""
    boundary: str
    water: str = CRACK_DRY
    percent: float = 100.0
    elevation: float | None = None
    depth: float | None = None
    surface: str | None = None


# --------------------------------------------------------------- materials
@dataclass(frozen=True)
class Variation:
    """How a parameter of a material grows with depth (spec 020, D13): the
    material's own value holds at the reference; below it, ``rate`` per metre
    of depth, with the core's cut-off (a maximum if the rate is positive, a
    minimum if negative; None: none). ``datum`` is the elevation of the
    reference with ``reference`` = DATUM (None with the others). With
    SLOPE_DISTANCE (spec 042, D32) the depth is the shortest distance from
    the point to the ground surface of the model as it is drawn. With TABLE
    there is no line: ``table`` holds rows (elevation, value), growing,
    linear between them and constant outside; the material's own value is
    then not used."""
    parameter: str
    reference: str = DATUM
    datum: float | None = None
    rate: float = 0.0
    cutoff: float | None = None
    table: tuple[tuple[float, float], ...] | None = None


@dataclass(frozen=True)
class JointFamily:
    """A family of planes of weakness of a jointed rock (spec 025, D6, D7,
    D20) or of the post-process of ubiquitous joints (D21): the inclination
    of the trace of its planes from +x, anticlockwise, in degrees (the
    convention of spec 022; any finite value, the same plane every 180), and
    the id of the joint property whose strength its planes have (its kn and
    ks do not act, D4)."""
    inclination: float
    property: str


#: the laws a jointed rock may have as its matrix (spec 025, D11, D20), and
#: the most families of a material or of the post-process (D3)
JOINTED_LAWS = (ELASTIC_LAW, MOHR_COULOMB, HOEK_BROWN)
MAX_FAMILIES = 3


@dataclass(frozen=True)
class Material:
    """A material: elastic and isotropic (D9) or, since spec 008 (D15), one
    of the plastic laws (LAWS). E and nu are None until given (D16); the
    unit weight acts only with a mode of initial loading that has the self
    weight (D11).

    The parameters of the plastic laws, in kPa and degrees, None where not
    given (LAW_PARAMETERS says which belong to which law): Mohr-Coulomb c,
    phi, psi, the tension cut-off sigma_t (None: no limit, spec 008, D4) and
    the residual values (D5); Drucker-Prager c, phi, psi and the match (D7);
    the generalized Hoek-Brown sigma_ci, m_b, s, a or GSI, m_i and D (D8),
    the dilatancy parameter m_g, and the residual m_b, s, a or GSI. psi and
    m_g are 0 until given, a value that is said with the result (rule 12).

    ``ssr`` (spec 009, D11): whether the strength reduction reduces it,
    marked by default; an elastic material is never reduced, marked or
    not."""
    id: str
    name: str = ""
    E: float | None = None
    nu: float | None = None
    unit_weight: float = 0.0
    initial_loading: str = FIELD_STRESS
    color: str = "#d4a373"
    law: str = ELASTIC_LAW
    cohesion: float | None = None
    phi: float | None = None
    psi: float = 0.0
    tension: float | None = None
    residual_cohesion: float | None = None
    residual_phi: float | None = None
    residual_tension: float | None = None
    fit: str = "plane_strain"
    sigma_ci: float | None = None
    mb: float | None = None
    s: float | None = None
    a: float | None = None
    gsi: float | None = None
    mi: float | None = None
    disturbance: float | None = None
    mg: float = 0.0
    residual_mb: float | None = None
    residual_s: float | None = None
    residual_a: float | None = None
    residual_gsi: float | None = None
    ssr: bool = True
    #: the water (spec 010, D3): the method; the surface of each stage, for
    #: the two methods of a surface (None in a stage: no water in it; () for
    #: the other methods); Hu (None: the model's default) or the automatic
    #: one; ru; the constant u (kPa); whether the grid governs the material
    pore_pressure: str = PORE_NONE
    water_surfaces: tuple[str | None, ...] = ()
    hu: float | None = None
    auto_hu: bool = False
    ru: float = 0.0
    constant_u: float = 0.0
    use_grid: bool = True
    #: the unit weight below a water table, used only if asked (D5)
    sat_unit_weight: float | None = None
    use_sat_unit_weight: bool = False
    #: K and Kz of the gravitational field with the real surface (D6)
    k: float | None = None
    kz: float | None = None
    #: the hydraulic property of the flow (spec 017, D8; None: none given)
    hydraulic: Hydraulic | None = None
    #: the thermal property (spec 029, D9, D10; None: none given)
    thermal: "ThermalProperty | None" = None
    #: the effective stress over the free surface (spec 018, D8, D9): the
    #: method of chi (CHI_METHODS; "none": the suction is cut, spec 017, D6),
    #: only with the method ``fem``; se (kPa) of Khalili, no default
    chi: str = "none"
    chi_se: float | None = None
    #: the coupling to its pore water (spec 019, D6, D7): whether it is
    #: undrained in a stage of no time (DRAINAGES); the porosity n and the
    #: bulk modulus of the water Kw (kPa), 1/M = n/Kw; no Kw, incompressible
    #: water (the default, said with the result). The permeability of a
    #: consolidation is that of its hydraulic property (spec 017)
    drainage: str = DRAINED
    porosity: float | None = None
    fluid_bulk: float | None = None
    #: the power curve (spec 020, D8, D9): a, b and d of tau = a (sigma_n +
    #: d)^b (kPa^(1 - b), -, kPa), None where not given; the dilatancy ratio
    #: r, 0 until given (said with the result)
    pc_a: float | None = None
    pc_b: float | None = None
    pc_d: float | None = None
    pc_dilation: float = 0.0
    #: the anisotropic elasticity (spec 022, D2-D5): which one (ANISO_KINDS),
    #: its constants in kPa (ANISO_CONSTANTS says which; nu_ij = -eps_j/eps_i
    #: under sigma_i, D3), None where not given, and the angle of axis 1 from
    #: x, degrees anticlockwise, 0 until given (said with the result)
    aniso_kind: str = TRANSVERSE
    e1: float | None = None
    e2: float | None = None
    e3: float | None = None
    nu12: float | None = None
    nu13: float | None = None
    nu23: float | None = None
    g12: float | None = None
    aniso_angle: float = 0.0
    #: Duncan-Chang (spec 022, part F): the modulus numbers K and Kur, the
    #: exponent n, the failure ratio Rf, the modulus past failure E_f (kPa),
    #: None where not given; pa (kPa), 1 atm until given (said with the
    #: result, D28); the form of Poisson's ratio (DC_FORMS: nu constant, the
    #: material's nu, or the bulk modulus number Kb and exponent m)
    dc_k: float | None = None
    dc_kur: float | None = None
    dc_n: float | None = None
    dc_rf: float | None = None
    dc_ef: float | None = None
    dc_pa: float = DC_PA
    dc_poisson: str = DC_CONSTANT
    dc_kb: float | None = None
    dc_m: float | None = None
    #: the reduction of phi, degrees, for a 10-fold increase in sigma_3
    #: (Duncan et al. 1980, Eq. 12; spec 042, D30): ``phi`` is then the one
    #: at sigma_3 = pa; 0, phi constant
    dc_dphi: float = 0.0
    #: modified Cam-Clay (spec 023): M, lambda, kappa, N, None where not given;
    #: p_ref (kPa), 1 until given (said with the result, D3); the form of the
    #: shear (CC_SHEAR_FORMS: G constant, ``cc_g`` in kPa, nu constant, the
    #: material's nu, or G = ``cc_g_ratio`` p_c, spec 042, D29); the initial surface (CC_INITIALS: OCR, ``cc_ocr``, or the
    #: preconsolidation pressure, ``cc_pc`` in kPa)
    cc_m: float | None = None
    cc_lambda: float | None = None
    cc_kappa: float | None = None
    cc_n: float | None = None
    cc_pref: float = CC_PREF
    cc_shear: str = CC_G
    cc_g: float | None = None
    cc_g_ratio: float | None = None
    cc_initial: str = CC_OCR
    cc_ocr: float | None = None
    cc_pc: float | None = None
    #: the hardening-softening law (spec 024): the hardening law (SH_HARDENINGS:
    #: the source's, with ``sh_phi`` the limit friction in degrees, ``sh_c`` the
    #: intact cohesion in kPa, ``sh_ef`` and ``sh_ec``, None: no softening; or a
    #: table, ``sh_table``, rows of (kappa, phi in degrees, c in kPa)); ``sh_psi``
    #: the limit dilatancy in degrees; the dilatancy (SH_DILATANCIES)
    sh_hardening: str = SH_SOURCE
    sh_phi: float | None = None
    sh_psi: float | None = None
    sh_c: float | None = None
    sh_ef: float | None = None
    sh_ec: float | None = None
    sh_table: tuple[tuple[float, float, float], ...] | None = None
    sh_dilatancy: str = SH_ROWE
    #: Hardening Soil (spec 026, D20): the stiffnesses in kPa, None where not
    #: given; p_ref, R_f, the cut-off and the OCR with a value until given
    #: (said with the result); K_0^nc and s_min None: 1 - sin phi and p_ref /
    #: 100 (said with the result); the internal parameters (HS_INTERNALS)
    hs_e50: float | None = None
    hs_eoed: float | None = None
    hs_eur: float | None = None
    hs_m: float | None = None
    hs_pref: float = HS_PREF
    hs_rf: float = HS_RF
    hs_k0: float | None = None
    hs_tension: float = 0.0
    hs_ocr: float = 1.0
    hs_smin: float | None = None
    hs_internal: str = HS_CALIBRATED
    hs_ei: float | None = None
    hs_alpha: float | None = None
    hs_kskc: float | None = None
    #: the parameters that grow with depth (spec 020, D13), one per parameter
    variations: tuple[Variation, ...] = ()
    #: the families of planes of weakness (spec 025, D20): with any, the
    #: material is a jointed rock whose matrix is its law (JOINTED_LAWS)
    families: tuple[JointFamily, ...] = ()

    @property
    def jointed(self) -> bool:
        """Whether it is a jointed rock (spec 025): it has families."""
        return bool(self.families)

    def variation(self, parameter: str) -> Variation | None:
        for v in self.variations:
            if v.parameter == parameter:
                return v
        return None

    @property
    def plastic(self) -> bool:
        """Whether it yields: a plastic law, or the planes of a jointed rock
        (spec 025)."""
        return self.law not in ELASTIC_LAWS or bool(self.families)

    @property
    def complete(self) -> bool:
        """Whether it has the stiffness the calculation needs: E and nu, or
        the constants of its anisotropic material (spec 022)."""
        if self.law == ANISOTROPIC:
            return all(getattr(self, name) is not None
                       for name in ANISO_CONSTANTS.get(self.aniso_kind, ()))
        if self.law == DUNCAN_CHANG:
            form = ("dc_kb", "dc_m") if self.dc_poisson == DC_BULK else ("nu",)
            return all(getattr(self, name) is not None for name in DC_REQUIRED + form)
        if self.law == CAM_CLAY:
            form = (CC_SHEAR_VALUE.get(self.cc_shear, "cc_g"),)
            start = ("cc_pc",) if self.cc_initial == CC_PC else ("cc_ocr",)
            return all(getattr(self, name) is not None for name in CC_REQUIRED + form + start)
        if self.law == STRAIN_HARDENING:
            needs = ("E", "nu", "sh_psi") + SH_REQUIRED.get(self.sh_hardening, ())
            return all(getattr(self, name) is not None for name in needs)
        if self.law == HARDENING_SOIL:
            needs = HS_REQUIRED + HS_BY_INTERNALS.get(self.hs_internal, ())
            return all(getattr(self, name) is not None for name in needs)
        return self.E is not None and self.nu is not None


@dataclass(frozen=True)
class Stage:
    """A stage: a stable id and a name (D10); since spec 018 (D2) its time,
    in seconds from the start of a transient flow (the end of the stage;
    None: none given), which only a transient flow reads. Since spec 019
    (D5) whether it is a consolidation: it lasts from the time of the stage
    before (0 for the first) to its own, its loads linear in time along it;
    a stage that is not is an instant."""
    id: str
    name: str = ""
    time: float | None = None
    consolidation: bool = False
    #: the pseudo-static coefficients of the stage (spec 020, D5, D6), totals:
    #: kh positive to the right (+x), kv positive up (+y); the body force of a
    #: point of the ground is gamma (kh, kv - 1)
    kh: float = 0.0
    kv: float = 0.0
    #: whether it is a dynamic stage (spec 028, D18): it lasts from the time of
    #: the dynamic stage before (0 for the first) to its own, with inertia
    dynamic: bool = False
    #: the excess pore pressure added at the start of a consolidation stage to
    #: that it comes with (spec 041, D6): uniform, kPa, in the elements that
    #: couple their water
    initial_excess: float = 0.0


@dataclass(frozen=True)
class Assignment:
    """A region, by a point inside it: its material, and whether it is
    excavated in each stage, in the order of the model's stages.

    Since spec 012 (D3, D1), two tables of their own, empty when they say
    nothing: ``materials``, the material of each stage when it changes
    (``materials[0]`` is ``material``, the material of the initial state
    too); and ``released``, the fraction of the region's excavation force
    released by the end of each stage, a total from 0 to 1 (1 everywhere
    when empty: all of it, when it is excavated).

    Since spec 038 (D29), what was said of ONE stage alone keeps what the
    region would have there without it: ``materials_under`` and
    ``excavated_under``, a value per stage, None where nothing was said of
    it alone, empty when there is none. They decide nothing of the
    calculation: they are what a stage added after that one takes, so that
    it does not copy what was of one stage only."""
    point: Point
    material: str
    excavated: tuple[bool, ...]
    materials: tuple[str, ...] = ()
    released: tuple[float, ...] = ()
    materials_under: tuple[str | None, ...] = ()
    excavated_under: tuple[bool | None, ...] = ()

    def material_in(self, k: int) -> str:
        """The material of the region in stage ``k``."""
        return self.materials[k] if self.materials else self.material

    def released_in(self, k: int) -> float:
        """The fraction of its excavation force released by the end of stage
        ``k`` (spec 012, D1)."""
        return self.released[k] if self.released else 1.0


# ------------------------------------------------------------ field stress
@dataclass(frozen=True)
class ConstantField:
    """The constant field (RF-7): the major and minor principal stresses in
    the plane, the out-of-plane one, and the angle of sigma_1 from x,
    anticlockwise, in degrees. COMPRESSION POSITIVE (D6)."""
    sigma_1: float = 0.0
    sigma_3: float = 0.0
    sigma_z: float = 0.0
    angle: float = 0.0


@dataclass(frozen=True)
class GravityField:
    """The gravitational field with a horizontal surface and horizontal
    strata (RF-7, D14): each stratum down to its ``bottom``, with its unit
    weight, K in the plane and Kz out of it (spec 002, D3)."""
    surface: float
    strata: tuple[Stratum, ...]


@dataclass(frozen=True)
class SurfaceGravityField:
    """The gravitational field with the real ground surface (spec 010, D6;
    the ``TI-GRAV`` of the cases), in plane strain. The vertical stress of a
    point is the weight of the soil column over it up to the ground, each
    band with the unit weight of its material (saturated below the water
    table of the first stage if the material asks for it), and of the
    ponded water; the horizontal ones are K and Kz of each material times
    the vertical EFFECTIVE stress (Davis and Selvadurai 2002, Eq. 2.29), u
    the pore pressure of the first stage. Under a slope it is not in
    equilibrium: the first stage with field and weight solves what is left
    (spec 004, D14). It has no values of its own."""


# -------------------------------------------------------------------- water


@dataclass(frozen=True)
class WaterSurface:
    """A water table or a piezometric line (spec 010, D3): an open
    polyline with x strictly monotonic (one level per x), out of the mesh
    like the areas of the strength reduction. Only a water table ponds over
    the ground and decides where the saturated unit weight applies (the
    core's rules, D4, D5)."""
    id: str
    kind: str = WATER_TABLE
    vertices: tuple[Point, ...] = ()
    name: str = ""


@dataclass(frozen=True)
class WaterGrid:
    """The grid of pressures of the model (spec 010, D9): points (x, y,
    value), what the values are, and the interpolator of the core. It
    governs every material that does not switch it off, but those of Ru and
    of a constant u (the core's ``grid_governs``)."""
    kind: str = "total_head"
    interpolation: str = "tps"
    points: tuple[tuple[float, float, float], ...] = ()


@dataclass(frozen=True)
class WaterSettings:
    """The water of the model (spec 010, D3, D8): the unit weight of the
    water, the Hu of a material that gives none, the automatic Hu for every
    material, and the grid (None: none). The defaults are the core's, shown
    with the result (rule 12)."""
    gamma_w: float = 9.81
    default_hu: float = 1.0
    auto_hu: bool = False
    grid: WaterGrid | None = None


@dataclass(frozen=True)
class Hydraulic:
    """The hydraulic property of a material for the flow (spec 017, D4, D8):
    the saturated permeability Ks (m/s; None until given: no default, it
    moves the flow), the ratio K2/K1 and the angle of K1 from x (degrees,
    anticlockwise), the function k(psi) (K_PSI_MODELS) with its parameters
    (None where not given; those of another function must be None, rule 7)
    and its floor kr_min, the core's. With the table of the user, Ks is its
    first point (the core's rule) and ``ks`` stays None."""
    ks: float | None = None
    k2_k1: float = 1.0
    angle: float = 0.0
    model: str = "constant"
    kr_min: float = 1.0e-6
    bc_lambda: float | None = None
    bc_psi_b: float | None = None
    fx_a: float | None = None
    fx_b: float | None = None
    fx_c: float | None = None
    gardner_a: float | None = None
    gardner_n: float | None = None
    vg_alpha: float | None = None
    vg_n: float | None = None
    vg_m: float | None = None
    user_curve: tuple[tuple[float, float], ...] = ()
    #: the retention of van Genuchten (1980) (spec 018, D3; no defaults):
    #: theta_s and theta_r, and alpha (1/m) and n of its own when the
    #: function k(psi) is not van Genuchten's (with it, vg_alpha, vg_n and
    #: vg_m are the retention's too, Mualem's m = 1 - 1/n unless vg_m)
    wc_sat: float | None = None
    wc_res: float | None = None
    wc_alpha: float | None = None
    wc_n: float | None = None
    #: the coefficient of volume compressibility mv (1/kPa; spec 018, D4):
    #: the specific storage is gamma_w mv
    mv: float | None = None
    #: where mv comes from (MV_SOURCES; spec 041, D5): ``mv``, or the elasticity
    #: of the material: 1/Eoed, and with its porosity and Kw, n/Kw added
    mv_source: str = MV_GIVEN

    def has_retention(self) -> bool:
        """Whether the retention is given whole (spec 018, D3)."""
        if self.wc_sat is None or self.wc_res is None:
            return False
        if self.model == "van_genuchten":
            return self.vg_alpha is not None and self.vg_n is not None
        return self.wc_alpha is not None and self.wc_n is not None

    def part_of_retention(self) -> bool:
        """Whether the retention is begun and not whole (spec 041, D17).
        theta_s alone is none: it is the water of the saturated pores."""
        own = () if self.model == "van_genuchten" else RETENTION_OWN
        return (not self.has_retention()
                and any(getattr(self, k) is not None for k in ("wc_res",) + own))

    def missing_retention(self) -> list[str]:
        """The parameters of the retention not given (spec 018, D3)."""
        own = ("vg_alpha", "vg_n") if self.model == "van_genuchten" else RETENTION_OWN
        return [k for k in ("wc_sat", "wc_res") + own if getattr(self, k) is None]


@dataclass(frozen=True)
class FlowCondition:
    """A condition of the flow on a span or at a vertex (spec 017, D5):
    ``kind`` (FLOW_KINDS), ``active`` in each stage, and for the kinds with a
    value (FLOW_VALUED) its value in each stage (totals, rule 10); the box of
    the seepage face (D3) on a flux: the head of its nodes may not rise above
    their elevation. An infiltration goes on a span, a nodal flow at a
    vertex."""
    kind: str
    span: Span | None = None
    vertex: Point | None = None
    active: tuple[bool, ...] = ()
    values: tuple[float, ...] = ()
    seepage_face: bool = False
    name: str = ""


@dataclass(frozen=True)
class FlowSettings:
    """How the flow is solved (spec 017, D9): the core's defaults, shown
    with the result (rule 12). The tolerance on the change of the heads (m),
    the passes of the Picard loop, its relaxation and how many times a node
    of a seepage face may switch (None: the core's, max(25, ceil(10/w)))."""
    tolerance: float = 1.0e-4
    max_iterations: int = 200
    relaxation: float = 0.5
    max_switches: int | None = None
    #: the transient flow (spec 018, D2, D5): whether the flow is transient
    #: (each stage evolves over its time from the one before), the field it
    #: starts from (FLOW_INITIALS) and its pressure head (m), the time steps
    #: of a stage (0: the core's automatic number) and the Picard passes of
    #: a step (the core's 30)
    transient: bool = False
    initial: str = "steady"
    initial_pressure_head: float | None = None
    time_steps: int = 0
    step_iterations: int = 30
    #: the id of the water table whose head the transient starts from, with the
    #: initial field "water_table" (spec 041, D18)
    initial_surface: str | None = None


@dataclass(frozen=True)
class DischargeSection:
    """A discharge section (spec 017, D10, D11): a polyline of the user, out
    of the mesh, across which the flow is integrated."""
    vertices: tuple[Point, ...]
    name: str = ""


# -------------------------------------------------- annotations (spec 037, D17)
#: a text at a point, an arrow and a line between two, a dimension (the
#: distance between two points, said) and the table of the properties of the
#: materials at a point
ANNOTATION_TEXT, ANNOTATION_ARROW, ANNOTATION_LINE = "text", "arrow", "line"
ANNOTATION_DIMENSION, ANNOTATION_MATERIALS = "dimension", "material_table"
ANNOTATION_KINDS = (ANNOTATION_TEXT, ANNOTATION_ARROW, ANNOTATION_LINE, ANNOTATION_DIMENSION,
                    ANNOTATION_MATERIALS)
#: how many points each kind has
ANNOTATION_POINTS = {ANNOTATION_TEXT: 1, ANNOTATION_ARROW: 2, ANNOTATION_LINE: 2,
                     ANNOTATION_DIMENSION: 2, ANNOTATION_MATERIALS: 1}
#: the colour of an annotation nobody coloured (``ogr_core.annotations``)
ANNOTATION_COLOUR = "#202020"


@dataclass(frozen=True)
class Annotation:
    """A drawing on the model that takes no part in the analysis (spec 037,
    D17): saved with the model and out of its fingerprint, so drawing one
    never makes a result old. The table of the materials is written from
    the materials when it is drawn, so it follows them."""
    kind: str
    points: tuple[Point, ...]
    text: str = ""
    colour: str = ANNOTATION_COLOUR
    #: the size of its text, in points
    size: float = 10.0


# -------------------------------------------------- conditions and loads
@dataclass(frozen=True)
class Condition:
    """A condition on a span or on a vertex (RF-9, D7).

    * a restraint (x, y, xy) or a release (free), with ``active``: whether
      it acts in each stage;
    * an imposed displacement, ``ux`` and/or ``uy`` (None: that component is
      not imposed), with ``factors``: the total in each stage is factor x
      value (D10), and a factor None means it does not act in that stage;
    * a spring to the ground at a vertex (spec 042, D14), ``kx`` and ``ky``
      (kN/m per metre out of the plane; in axisymmetry, of the whole ring),
      with ``active``: installed or not. Its force is -k times the
      displacement since the stage it is installed in.
    """
    kind: str
    span: Span | None = None
    vertex: Point | None = None
    active: tuple[bool, ...] = ()
    ux: float | None = None
    uy: float | None = None
    factors: tuple[float | None, ...] = ()
    name: str = ""
    kx: float = 0.0
    ky: float = 0.0


@dataclass(frozen=True)
class DistributedLoad:
    """A load per unit length along a span (RF-10), linear from
    ``start_value`` at its start to ``end_value`` at its end, along its
    length. NORMAL: positive pushes into the ground, the active side of the
    span (D6); the other orientations are the core's directions
    (ogr_core.loads.DistributedLoad.direction_vector), positive along them.
    The total in each stage is factor x value (D10)."""
    span: Span
    start_value: float
    end_value: float
    orientation: str = NORMAL
    angle: float = 0.0
    factors: tuple[float, ...] = ()
    name: str = ""


@dataclass(frozen=True)
class PointLoad:
    """A force at a vertex (RF-10), along one of POINT_ORIENTATIONS. In
    axisymmetry, the force of the whole ring (the engine's convention, spec
    002, D2)."""
    vertex: Point
    magnitude: float
    orientation: str = VERTICAL
    angle: float = 0.0
    factors: tuple[float, ...] = ()
    name: str = ""


# ---------------------------------------------------------------- liners
#: the beams of a liner (spec 013, D1), the engine's names
EULER_BERNOULLI, TIMOSHENKO = "euler_bernoulli", "timoshenko"
#: spec 016 (D5): a geosynthetic, a bar between every two nodes, with no
#: bending, in tension only
GEOSYNTHETIC = "geosynthetic"
FORMULATIONS = (EULER_BERNOULLI, TIMOSHENKO, GEOSYNTHETIC)
BEAM_FORMULATIONS = (EULER_BERNOULLI, TIMOSHENKO)


@dataclass(frozen=True)
class LinerComponent:
    """One component of the section of a liner (spec 013, D5, D6), per
    metre: E and nu (kPa; None until given, as a material's); a thickness
    (m), or an area (m2/m) and an inertia (m4/m); the strengths in tension
    and in compression (kPa, both or none: elastic); the unit weight
    (kN/m3, D8)."""
    E: float | None = None
    nu: float | None = None
    thickness: float | None = None
    area: float | None = None
    inertia: float | None = None
    tension: float | None = None
    compression: float | None = None
    unit_weight: float = 0.0


@dataclass(frozen=True)
class LinerProperty:
    """The property of a liner (spec 013, D14): the formulation of its beams
    (Euler-Bernoulli by default, D1), the components of its section, and the
    layers of its plastic components (D6: 100 by default, the program of
    reference's; they change the result and go with it)."""
    id: str
    name: str = ""
    color: str = "#1f4e79"
    formulation: str = EULER_BERNOULLI
    components: tuple[LinerComponent, ...] = (LinerComponent(thickness=0.1),)
    layers: int = 100
    #: a geosynthetic (spec 016, D5): its axial stiffness J (kN/m per metre
    #: of width; None until given: no default, it moves the result), its
    #: strength in tension (kN/m; None: elastic) and its residual (None: the
    #: strength itself, perfectly plastic)
    tensile_stiffness: float | None = None
    tensile_strength: float | None = None
    tensile_residual: float | None = None
    #: the linear thermal expansion of its beams (1/C; spec 030, D9, D12): 0,
    #: none; with the thermal analysis, every component stretches
    #: (1 + nu) alpha dT (a geosynthetic does not expand)
    expansion: float = 0.0


@dataclass(frozen=True)
class Liner:
    """A liner (spec 013, D3, D7, D9): ``property`` on a span (its beams run
    along it, from its start to its end: the direction of D2), installed in
    the stages ``installed`` says (from its installation to its removal, one
    run); hinges at vertices inside the span; and whether the rotation of
    its start and of its end is held."""
    property: str
    span: Span
    installed: tuple[bool, ...] = ()
    hinges: tuple[Point, ...] = ()
    fixed_start: bool = False
    fixed_end: bool = False
    name: str = ""


@dataclass(frozen=True)
class Interface:
    """A structural interface (spec 016, D4, D9): a liner (``liner``, a
    liner property, a geosynthetic too) on ``boundary``, a boundary of kind
    joint (open, or closed: the wall of a tunnel), with the joint property
    of its plus face (on the left of the line, from its first vertex to its
    last) and of its minus face ("" for none: the liner rides on that face);
    whether the ends of its joints are open; installed from one stage to the
    last (it is not taken out, D9)."""
    boundary: str
    liner: str
    joint_plus: str = ""
    joint_minus: str = ""
    open_start: bool = False
    open_end: bool = False
    installed: tuple[bool, ...] = ()
    name: str = ""


@dataclass(frozen=True)
class Pile:
    """A pile (spec 016, D7): a structural interface with a joint on both
    faces, on ``boundary`` (a boundary of kind joint, open, its head at its
    first vertex); its section (a liner property of beams, PER PILE), the
    joint property of its shaft, its spacing out of the plane S (m), its
    diameter D (m) and its perimeter (None: pi D); its tip: the stiffness
    kb (kPa/m), the area (None: pi D^2 / 4) and the resistance Qb (kN per
    pile; None: no tip); its head open (on a free boundary) or closed; the
    force at its head per pile in every stage (fx, fy, kN, totals, rule 10);
    installed from one stage to the last."""
    boundary: str
    section: str
    shaft: str
    spacing: float = 1.0
    diameter: float = 1.0
    perimeter: float | None = None
    tip_stiffness: float = 0.0
    tip_area: float | None = None
    tip_resistance: float | None = None
    open_head: bool = True
    head_loads: tuple[tuple[float, float], ...] = ()
    installed: tuple[bool, ...] = ()
    name: str = ""

    @property
    def shaft_perimeter(self) -> float:
        return self.perimeter if self.perimeter is not None else math.pi * self.diameter

    @property
    def base_area(self) -> float:
        return self.tip_area if self.tip_area is not None else math.pi * self.diameter ** 2 / 4.0


# ----------------------------------------------------------------- bolts
#: the kinds of a bolt (spec 014, D1), those of model/bolts.py
END_ANCHORED, FULLY_BONDED, INTERFACE, TIEBACK = (
    "end_anchored", "fully_bonded", "interface", "tieback")
BOLT_KINDS = (END_ANCHORED, FULLY_BONDED, INTERFACE, TIEBACK)
#: the kinds with an interface, and those that take a pretension (D5)
BONDED_KINDS = (INTERFACE, TIEBACK)
TENSIONED_KINDS = (END_ANCHORED, TIEBACK)


@dataclass(frozen=True)
class BoltProperty:
    """The property of a bolt (spec 014, D1, D3-D6, D14), per bolt: its kind;
    E (kPa) and its diameter (m) or its area (m2, one of the two); its
    capacity in tension and its residual (kN, both or neither: elastic);
    its spacing out of the plane (m); the stiffness of its interface (kN per
    m of bolt and per m of slip) and its strength (kN/m; None: elastic), for
    the kinds with one; whether the head of one with an interface has a
    plate; the bonded length of a tieback (m; None: ``bonded_percent`` of
    its length); its pretension (kN) and whether it is a constant force in
    its stage of installation. The defaults are those of the program of
    reference (D05 of the interface analysis): they change the result and go
    with it (rule 12)."""
    id: str
    name: str = ""
    color: str = "#8c4a12"
    kind: str = FULLY_BONDED
    E: float | None = 2.0e8
    diameter: float | None = 0.019
    area: float | None = None
    capacity: float | None = 100.0
    residual: float | None = 0.0
    spacing: float = 1.0
    bond_stiffness: float | None = None
    bond_strength: float | None = None
    plate: bool = True
    bonded_length: float | None = None
    bonded_percent: float = 20.0
    pretension: float = 0.0
    constant_force: bool = True

    @property
    def section_area(self) -> float | None:
        if self.area is not None:
            return self.area
        if self.diameter is None:
            return None
        return math.pi * self.diameter ** 2 / 4.0


@dataclass(frozen=True)
class Bolt:
    """A bolt (spec 014, D2, D8, D9, D14): ``property`` from ``head`` to
    ``tail`` (a segment in the plane; the mesh does not follow it),
    installed in the stages ``installed`` says (one run, from its
    installation to its removal); ``pull``, a pull-out force on its head
    (kN, positive out of the ground; only a bolt with an interface and no
    plate), total factor x value in each stage; ``pattern``, the id of the
    row it was placed with (D7; empty: placed alone)."""
    property: str
    head: Point
    tail: Point
    installed: tuple[bool, ...] = ()
    pull: float = 0.0
    pull_factors: tuple[float, ...] = ()
    name: str = ""
    pattern: str = ""


# ---------------------------------------------------------------- joints
#: the criteria of a joint (spec 015, D1, D6), those of the engine
JOINT_ELASTIC, JOINT_MOHR_COULOMB, JOINT_BARTON_BANDIS = (
    "elastic", "mohr_coulomb", "barton_bandis")
JOINT_CRITERIA = (JOINT_ELASTIC, JOINT_MOHR_COULOMB, JOINT_BARTON_BANDIS)
#: how a joint lets the heat cross (spec 035, D3): as no joint (its copies one node
#: of the heat), not at all, or through a conductance (W/m2/C)
JOINT_INSULATIONS = ("none", "perfect", "conductance")


@dataclass(frozen=True)
class JointProperty:
    """The property of a joint (spec 015, D6, D9, D11), in kPa, kPa/m and
    degrees: its criterion; kn and ks; for Mohr-Coulomb c, phi, psi and the
    tension cut-off, and, if it has a residual, the residual c, phi and
    tension cut-off; for Barton-Bandis JRC, JCS, phi_r, phi_max (70 degrees,
    Barton and Choubey 1977) and psi, and whether it has a residual (JRC =
    0); whether the strength reduction reduces it. The defaults are those
    of the program of reference (D07 of the interface analysis: Kn 100 000
    and Ks 10 000 MPa/m, phi 35, JRC 9, JCS 90 MPa, phi_r 28): they change
    the result and go with it (rule 12)."""
    id: str
    name: str = ""
    color: str = "#7a3db8"
    criterion: str = JOINT_ELASTIC
    kn: float = 1.0e8
    ks: float = 1.0e7
    cohesion: float = 0.0
    phi: float = 35.0
    psi: float = 0.0
    tension: float = 0.0
    residual: bool = False
    residual_cohesion: float = 0.0
    residual_phi: float = 35.0
    residual_tension: float = 0.0
    jrc: float = 9.0
    jcs: float = 90000.0
    phi_r: float = 28.0
    max_angle: float = 70.0
    ssr: bool = True
    #: the largest closure of Bandis, m (spec 042, D16): kn is then the
    #: stiffness with no stress, and it grows as the joint closes; None: constant
    max_closure: float | None = None
    #: the heat (spec 035, D3): JOINT_INSULATIONS, and the conductance of the joint
    #: (W/m2/C; no default) when it is "conductance"
    insulation: str = "none"
    conductance: float | None = None


@dataclass(frozen=True)
class Joint:
    """A joint (spec 015, D3, D7, D9): ``boundary``, the id of a boundary of
    kind ``joint`` (its vertices, from its first to its last: the plus face
    is on its left); its property; whether its first and its last ends are
    open (closed by default); the stages it is installed in (from one on to
    the last: a joint is not taken out) and those its strength acts in
    ("slips from", from one on, inside the installed ones); the network it
    came from (empty: drawn alone)."""
    boundary: str
    property: str
    open_start: bool = False
    open_end: bool = False
    installed: tuple[bool, ...] = ()
    slips: tuple[bool, ...] = ()
    network: str = ""
    #: spec 031 (D16): the mesh does not follow it; it cuts the elements
    #: (XFEM). Its ends are then what the geometry gives (D3)
    xfem: bool = False


@dataclass(frozen=True)
class JointNetwork:
    """A family of parallel joints (spec 015, D10) inside the closed boundary
    ``region``: at ``angle`` degrees from the horizontal, ``spacing`` apart
    (normal to them), one through ``origin``; of infinite length (cut by
    the boundary) or of ``length`` with ``bridge`` between two of one line
    and the lines shifted by ``shift`` (a fraction of length + bridge) one
    from the next; their property, ends and stages as a joint's."""
    id: str
    region: str
    angle: float
    spacing: float
    property: str
    origin: Point = (0.0, 0.0)
    length: float | None = None
    bridge: float = 0.0
    shift: float = 0.0
    #: None: open where they reach the external boundary (spec 042, D5)
    open_ends: bool | None = False
    installed: tuple[bool, ...] = ()
    slips: tuple[bool, ...] = ()
    #: spec 031 (D16): its joints are XFEM ones
    xfem: bool = False


# ------------------------------------------------------------------ mesh
@dataclass(frozen=True)
class StoredMesh:
    """The mesh kept with the model (D3): what ``mesher.mesh`` gave, the
    region (not the material) of every element, and the fingerprint of the
    mesher input it was made from (``source``)."""
    nodes: tuple[Point, ...]
    elements: tuple[tuple[int, ...], ...]
    element_region: tuple[int, ...]
    boundaries: tuple[MeshBoundary, ...]
    notes: Mapping = field(default_factory=dict)
    warnings: tuple[str, ...] = ()
    source: str = ""
    #: the joints (spec 015, D3): the joint elements of the mesher
    #: (``mesh.joints.JointElement``) and every node split with its copies
    joints: tuple = ()
    copies: Mapping = field(default_factory=dict)
    #: the liners of the lines of the interfaces and the piles (spec 016):
    #: by the index of the line in the mesher input, its nodes in order
    liners: Mapping = field(default_factory=dict)

    def boundary(self, a: int, b: int) -> MeshBoundary | None:
        """The boundary of the mesher's segment a-b, whichever way named."""
        for name in (f"segment {a}-{b}", f"segment {b}-{a}"):
            for bd in self.boundaries:
                if bd.name == name:
                    return bd
        return None


@dataclass(frozen=True)
class Summary:
    title: str = ""
    author: str = ""
    date: str = ""
    notes: str = ""


# ----------------------------------------------------------------- solver
_DEFAULT = _engine.Stage(active=())


@dataclass(frozen=True)
class SolverSettings:
    """How each stage is solved (spec 007, D9): the same for every stage of
    the model. Its defaults are the engine's (``engine.model.Stage``), fixed
    by the study of spec 007 (T7) and written in the file (rule 12).

    The steps of a stage, one of three (D3): ``steps`` equal ones; the load
    factors ``factors`` (de Souza Neto et al. 2008, §5.4.1); or ``automatic``,
    (desired iterations, first, largest, smallest increment), the automatic
    size of Crisfield (1991), Eq. (9.40). ``line_search``: Crisfield's line
    search (§9.2) with the values of his examples (spec 007, T9)."""
    tolerance: float = _DEFAULT.tolerance
    max_iterations: int = _DEFAULT.max_iterations
    max_cuts: int = _DEFAULT.max_cuts
    steps: int = _DEFAULT.steps
    factors: tuple[float, ...] | None = _DEFAULT.factors
    automatic: tuple[float, float, float, float] | None = (
        None if _DEFAULT.automatic is None else
        (_DEFAULT.automatic.desired_iterations, _DEFAULT.automatic.first,
         _DEFAULT.automatic.largest, _DEFAULT.automatic.smallest))
    line_search: bool = _DEFAULT.line_search is not None
    #: the share of the logical processors the trials of the strength
    #: reduction may use, 1 to 100 (spec 009, D18): it decides how many run
    #: at once, never a number, and is out of the fingerprint
    cpu_percent: int = 50
    #: the regularized path of spec 011 (D14, D17, D18; engine
    #: solver.Regularized): on, kappa and the relaxations allowed, the
    #: defaults of its study (G3)
    regularized: bool = _DEFAULT.regularized is not None
    regularized_kappa: float = _DEFAULT.regularized.kappa
    regularized_relaxations: int = _DEFAULT.regularized.max_relaxations
    #: theta of the scheme in time of a consolidation (spec 019, D4), 1/2 to
    #: 1: the engine's default (Euler implicit), said with the result
    theta: float = _DEFAULT.theta

    @property
    def mode(self) -> str:
        """``equal``, ``factors`` or ``automatic``."""
        return "factors" if self.factors is not None else (
            "automatic" if self.automatic is not None else "equal")

    def engine(self) -> dict:
        """The fields of the engine's Stage."""
        return dict(tolerance=self.tolerance, max_iterations=self.max_iterations,
                    max_cuts=self.max_cuts, steps=self.steps,
                    factors=None if self.factors is None else tuple(self.factors),
                    automatic=None if self.automatic is None else _solver.Automatic(*self.automatic),
                    line_search=_solver.LineSearch() if self.line_search else None,
                    regularized=(_solver.Regularized(self.regularized_kappa,
                                                     self.regularized_relaxations)
                                 if self.regularized else None),
                    theta=self.theta)


# ------------------------------------------------- strength reduction
_SSR = _ssr.Settings()
SSR_SEARCH, SSR_EXCLUSION = "search", "exclusion"
SSR_AREA_KINDS = (SSR_SEARCH, SSR_EXCLUSION)


@dataclass(frozen=True)
class SsrSettings:
    """The strength reduction of the model (spec 009, D15): whether it is
    done, on which stage (its id; None, the last, D4), and how the factor
    is searched (D1, D2; their meaning in engine/strength_reduction.py).
    The defaults are the engine's, written in the file (rule 12)."""
    active: bool = False
    stage: str | None = None
    mode: str = _SSR.mode
    initial: float = _SSR.initial
    step: float = _SSR.step
    tolerance: float = _SSR.tolerance
    final: float = _SSR.final
    f_min: float = _SSR.f_min
    f_max: float = _SSR.f_max
    max_trials: int = _SSR.max_trials

    def engine(self) -> _ssr.Settings:
        """The settings of the engine's search."""
        return _ssr.Settings(self.mode, self.initial, self.step, self.tolerance, self.final,
                             self.f_min, self.f_max, self.max_trials)


@dataclass(frozen=True)
class SsrArea:
    """An area of the strength reduction (spec 009, D12): a closed polygon,
    apart from the boundaries and out of the mesh, of search (the elements
    wholly outside every one are elastic in the trials) or of exclusion
    (those wholly inside one are)."""
    id: str
    kind: str = SSR_SEARCH
    vertices: tuple[Point, ...] = ()


# ------------------------------------------------------------------ model
@dataclass(frozen=True)
class Ubiquitous:
    """The post-process of ubiquitous joints (spec 025, D8, D21): up to
    three families of planes (JointFamily), and whether the factor is the
    least of the joints and of the rock (the strength factor of spec 008)
    or of the joints only. It is computed from the results and changes no
    number: out of the fingerprint."""
    families: tuple[JointFamily, ...] = ()
    rock: bool = False


#: the probabilistic analysis (spec 027, D1): its methods, the objects a
#: random variable is of (D3) and its defaults (D11, D13, D14), said with the
#: result (rule 12)
POINT_ESTIMATE, MONTE_CARLO = "point_estimate", "monte_carlo"
LATIN_HYPERCUBE, SENSITIVITY = "latin_hypercube", "sensitivity"
STATISTIC_METHODS = (POINT_ESTIMATE, MONTE_CARLO, LATIN_HYPERCUBE, SENSITIVITY)
VARIABLE_MATERIAL, VARIABLE_JOINT, VARIABLE_FIELD = "material", "joint", "field"
VARIABLE_TARGETS = (VARIABLE_MATERIAL, VARIABLE_JOINT, VARIABLE_FIELD)
DEFAULT_SAMPLES, DEFAULT_SEED, DEFAULT_POINTS = 100, 1, 11


@dataclass(frozen=True)
class RandomVariable:
    """A random variable of the probabilistic analysis (spec 027, D3, D4,
    D9): the object (a material, a joint property or the field stress) and
    its id (a material's or a joint property's; for the field, "" for the
    constant one or the number of a stratum of the gravitational one, from
    1), the parameter, and its scatter: the distribution of the core
    (``ogr_core.statistics.DistributionType``), the standard deviation and
    the minimum and the maximum relative to the mean (distances below and
    above it). Its mean is the model's value (D4). ``correlated_with``, a
    parameter of the same object, and the coefficient (-1 to 1), of Monte
    Carlo and the Latin hypercube (D9)."""
    target: str
    target_id: str
    parameter: str
    distribution: str = "normal"
    std_dev: float = 0.0
    rel_min: float = 0.0
    rel_max: float = 0.0
    correlated_with: str | None = None
    correlation: float = 0.0

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.target, self.target_id, self.parameter)


@dataclass(frozen=True)
class Statistics:
    """The probabilistic analysis (spec 027): whether it is done when
    computing, its method (STATISTIC_METHODS), the samples of Monte Carlo
    and of the Latin hypercube, the seed of their generator, the points of
    the sensitivity per variable, and the random variables (``statistics``,
    the module that reads them)."""
    active: bool = False
    method: str = LATIN_HYPERCUBE
    samples: int = DEFAULT_SAMPLES
    seed: int = DEFAULT_SEED
    points: int = DEFAULT_POINTS
    variables: tuple[RandomVariable, ...] = ()
    #: keep every sample's results file, in ``<root>.samples`` (spec 027, D33);
    #: it changes no number (out of the fingerprint)
    keep_samples: bool = False


# ------------------------------------------------- the dynamics (spec 028)
#: the forms of a function of time (D9), the engine's names
FUNCTION_TABLE, FUNCTION_HARMONIC = "table", "harmonic"
TIME_FUNCTIONS = (FUNCTION_TABLE, FUNCTION_HARMONIC)
#: what a dynamic load is: a force at a vertex, a traction along a span; a motion
#: imposed; a wave that comes in through an absorbing boundary, by its velocity or by its
#: acceleration (D10, D14)
DYN_FORCE, DYN_TRACTION = "force", "traction"
DYN_DISPLACEMENT, DYN_VELOCITY, DYN_ACCELERATION = "displacement", "velocity", "acceleration"
DYN_WAVE_VELOCITY, DYN_WAVE_ACCELERATION = "wave_velocity", "wave_acceleration"
DYNAMIC_MOTIONS = (DYN_DISPLACEMENT, DYN_VELOCITY, DYN_ACCELERATION)
DYNAMIC_WAVES = (DYN_WAVE_VELOCITY, DYN_WAVE_ACCELERATION)
DYNAMIC_LOADS = (DYN_FORCE, DYN_TRACTION) + DYNAMIC_MOTIONS + DYNAMIC_WAVES
#: the dynamic boundaries (D12, D15, D16) and the springs, dampers and masses of a vertex
#: (D13)
DYN_ABSORBING, DYN_FREE_FIELD, DYN_TIED, DYN_NODE = "absorbing", "free_field", "tied", "node"
DYNAMIC_BOUNDARIES = (DYN_ABSORBING, DYN_FREE_FIELD, DYN_TIED, DYN_NODE)
#: how the damping of Rayleigh is given (D8)
DAMPING_COEFFICIENTS, DAMPING_FREQUENCIES = "coefficients", "frequencies"
DAMPINGS = (DAMPING_COEFFICIENTS, DAMPING_FREQUENCIES)


@dataclass(frozen=True)
class TimeFunction:
    """A function of time of the model (spec 028, D9): a ``table`` of (t,
    value), straight between its points, from t = 0; or ``harmonic``:
    amplitude sin(2 pi frequency (t - delay) + phase), phase in degrees,
    during ``cycles`` cycles (0: without end). Its values are in the unit of
    what it drives (kN, kPa, m, m/s, m/s2) or plain numbers: the load
    multiplies them by its components."""
    id: str
    name: str = ""
    kind: str = FUNCTION_TABLE
    points: tuple[tuple[float, float], ...] = ((0.0, 1.0),)
    amplitude: float = 1.0
    frequency: float = 1.0
    phase: float = 0.0
    delay: float = 0.0
    cycles: float = 0.0

    def engine(self):
        from ..engine.reference.dynamics import TimeFunction as Function
        return Function(self.kind, self.points, self.amplitude, self.frequency, self.phase,
                        self.delay, self.cycles)


@dataclass(frozen=True)
class DynamicLoad:
    """A load of the dynamic stages (spec 028; DYNAMIC_LOADS): what it is,
    its function (the id of a TimeFunction), where (a span or a vertex), its
    components in x and in y (of a motion, None: that one is not imposed)
    and, of a traction, normal to the span (positive into the ground);
    whether a wave is given by its ``outcrop`` or is the one that goes up
    (D14); and whether it acts in each stage (a static one ignores it)."""
    kind: str
    function: str
    span: Span | None = None
    vertex: Point | None = None
    x: float | None = None
    y: float | None = None
    normal: float = 0.0
    outcrop: bool = True
    active: tuple[bool, ...] = ()
    name: str = ""


@dataclass(frozen=True)
class DynamicBoundary:
    """A boundary of the dynamic stages (spec 028; DYNAMIC_BOUNDARIES): on
    a span, ``absorbing`` (with a medium behind it of its own: the
    velocities of its P and S waves, m/s, and its unit weight, kN/m3; None,
    the ground beside it), ``free_field`` or ``tied``; or, at a vertex,
    ``node``: springs (kN/m per metre), dampers (kN s/m per metre) and a
    mass (t per metre)."""
    kind: str
    span: Span | None = None
    vertex: Point | None = None
    medium_cl: float | None = None
    medium_ct: float | None = None
    medium_weight: float | None = None
    kx: float = 0.0
    ky: float = 0.0
    cx: float = 0.0
    cy: float = 0.0
    mass: float = 0.0
    active: tuple[bool, ...] = ()
    name: str = ""


@dataclass(frozen=True)
class HistoryPoint:
    """A point whose history every dynamic stage keeps, step by step
    (spec 028, D22)."""
    point: Point
    name: str = ""


@dataclass(frozen=True)
class Dynamics:
    """The dynamic analysis (spec 028): the step of time (s; None: not
    given, and a dynamic stage needs it), Newmark's beta and gamma, the
    damping of Rayleigh (``alpha`` 1/s and ``beta_k`` s, or the ratio at two
    frequencies in Hz), the kind of mass, the gravity that turns weight
    into mass, the velocity everything starts with (m/s); and its functions,
    loads, boundaries and history points (``model/dynamic.py``)."""
    time_step: float | None = None
    beta: float = 0.25
    gamma: float = 0.5
    damping: str = DAMPING_COEFFICIENTS
    alpha: float = 0.0
    beta_k: float = 0.0
    f1: float = 1.0
    f2: float = 10.0
    ratio: float = 0.05
    lumped: bool = False
    gravity: float = 9.81
    vx0: float = 0.0
    vy0: float = 0.0
    functions: tuple[TimeFunction, ...] = ()
    loads: tuple[DynamicLoad, ...] = ()
    boundaries: tuple[DynamicBoundary, ...] = ()
    points: tuple[HistoryPoint, ...] = ()


# ------------------------------------------------- the heat (spec 029)
#: the thermal conditions (D13, D14): a temperature (C) on a span or at a
#: vertex, a flux entering along a span (W/m2), a flux entering at a vertex
#: (W/m; the whole ring in axisymmetry, W), a convection along a span (its
#: value, the temperature of the medium, C; ``h`` its coefficient, W/m2/C)
THERMAL_TEMPERATURE, THERMAL_FLUX = "temperature", "flux"
THERMAL_NODAL_FLUX, THERMAL_CONVECTION = "nodal_flux", "convection"
#: spec 035 (D13, D15): a thermosyphon along a span (its value, the temperature of
#: the air, C) and the surface energy balance of a climate along a span
THERMAL_THERMOSYPHON, THERMAL_SURFACE = "thermosyphon", "surface_balance"
THERMAL_KINDS = (THERMAL_TEMPERATURE, THERMAL_FLUX, THERMAL_NODAL_FLUX, THERMAL_CONVECTION,
                 THERMAL_THERMOSYPHON, THERMAL_SURFACE)
#: the methods of a temperature grid (spec 035, D7): those of the core's
#: ``ogr_core.interpolation.ScatteredField``
TEMPERATURE_GRID_METHODS = ("inverse_distance", "tin", "thin_plate_spline",
                            "linear_by_elevation")
#: the stability of the air over a surface balance and where its solar radiation
#: comes from (spec 035, D17, D18)
CLIMATE_STABILITIES = ("richardson", "neutral")
CLIMATE_SOLAR = ("measured", "calculated")
#: where the first stage of a transient starts (D6): a uniform temperature
#: (with that of each material that gives its own), or the steady state of
#: the conditions of the first stage
THERMAL_UNIFORM, THERMAL_STEADY = "uniform", "steady"
THERMAL_INITIALS = (THERMAL_UNIFORM, THERMAL_STEADY)


#: the curves of the unfrozen fraction, the capacities and the laws of the conductivity of
#: the water that freezes (spec 033, D6, D7, D9; the values of engine/reference/freezing.py)
#: (spec 041, D10: "retention", that of the hydraulic property of the material)
FREEZING_CURVES = ("linear", "exponential", "table", "anderson_tice", "retention")
#: where the water content comes from (spec 041, D10): given, or the flow of the stage
CONTENT_GIVEN, CONTENT_FLOW = "given", "flow"
CONTENT_SOURCES = (CONTENT_GIVEN, CONTENT_FLOW)
FREEZING_CAPACITIES = ("constant", "components")
FREEZING_LAWS = ("", "johansen", "cote_konrad")
FREEZING_TEXTURES = ("coarse", "fine")
FREEZING_DRY = ("natural", "crushed")


@dataclass(frozen=True)
class FreezingWater:
    """The water of a material that freezes (spec 033, D6-D10): its porosity
    n, its volumetric water content theta (water and ice, as water; <= n) and
    its dry density (kg/m3); the curve of its unfrozen fraction (FREEZING_CURVES:
    the liquidus T_f, 0 C by default, with the solidus T_s, or the width w, or
    the ``table`` of (T, f), or Anderson and Tice's with the specific
    ``surface``, m2/g; the residual fraction, 0 by default); the latent
    heat (on by default); the capacity (FREEZING_CAPACITIES: the material's
    constant rho c, or by components with the heat of its solids c_s, J/kg/C);
    and the law of its conductivity (FREEZING_LAWS: "" keeps the constant or the
    table of the property; Johansen's or Côté and Konrad's with the conductivity
    of the particles, W/m/C, or their ``quartz`` content, and their
    parameters). Every value goes with the result (rule 12)."""
    porosity: float | None = None
    content: float | None = None
    dry_density: float | None = None
    curve: str = "linear"
    liquidus: float = 0.0
    solidus: float | None = None
    width: float | None = None
    residual: float = 0.0
    table: tuple[tuple[float, float], ...] = ()
    latent: bool = True
    capacity: str = "constant"
    solid_heat: float | None = None
    law: str = ""
    solid_conductivity: float | None = None
    texture: str = "coarse"
    dry: str = "natural"
    kappa_unfrozen: float | None = None
    kappa_frozen: float | None = None
    chi: float | None = None
    eta: float | None = None
    #: spec 033, ampliación (D26, D27): the quartz content that gives the conductivity
    #: of the particles, and the specific surface of Anderson and Tice's curve
    quartz: float | None = None
    surface: float | None = None
    #: spec 041 (D10): with "flow", ``content`` is None and each element has that of
    #: the flow of the stage
    content_source: str = CONTENT_GIVEN


@dataclass(frozen=True)
class ThermalProperty:
    """The thermal property of a material (spec 029, D9, D10, D12): the
    conductivity k1 (W/m/C; None until given, no default), the ratio k2/k1
    and the angle of k1 from x (degrees, anticlockwise), or a ``table`` of
    (T, k1) that gives k1 at each temperature; the volumetric heat capacity
    rho c (J/m3/C; None until given, a transient needs it); the source of
    heat (W/m3); and its own initial temperature (C; None: the model's). The
    linear thermal expansion alpha (1/C; spec 030, D5, D12): 0, none; with it
    the temperature of every stage after the first strains the material in the
    stress analysis. ``freezing``: the water of the material that freezes (spec
    033; None: none)."""
    conductivity: float | None = None
    ratio: float = 1.0
    angle: float = 0.0
    table: tuple[tuple[float, float], ...] = ()
    capacity: float | None = None
    source: float = 0.0
    initial: float | None = None
    expansion: float = 0.0
    freezing: FreezingWater | None = None
    #: spec 035 (D7, D8): the id of a temperature grid that gives the material its
    #: temperature (the initial field, or the static one), in place of ``initial``
    grid: str | None = None


@dataclass(frozen=True)
class TemperatureGrid:
    """A grid of temperatures (spec 035, D7): points (x, y, T in C) and the
    method of the core's ``ScatteredField`` that reads it anywhere
    (TEMPERATURE_GRID_METHODS; no default: it is given)."""
    id: str
    name: str = ""
    points: tuple[tuple[float, float, float], ...] = ()
    method: str = ""


@dataclass(frozen=True)
class Climate:
    """The climate of a surface energy balance (spec 035, D15-D19), in SI: the
    air (C), the wind (m/s at the reference height), the albedo, each a value
    times the id of a function of time (None: constant); the emissivities of
    the soil and of the air, the heat capacity of the air Ca (J/m3/C) and the
    reference height (m), with no default; the displacement and the roughness
    lengths for heat and for momentum (m; 0, 0.001 and 0.001 by default, bare
    soil: Saito and Šimůnek 2009 with Oke 1978); the stability
    (CLIMATE_STABILITIES, Richardson by default); the solar radiation
    (CLIMATE_SOLAR): measured (W/m2, times its function) or calculated by the
    FAO-56 from the latitude (degrees, north positive), the day of the year at
    t = 0 and the fraction of sunshine n/N (times its function) with as = 0.25
    and bs = 0.50 by default; the evaporation (m/s of water, times its
    function; 0 by default). Every value goes with the result (rule 12)."""
    id: str
    name: str = ""
    air: float | None = None
    air_function: str | None = None
    wind: float | None = None
    wind_function: str | None = None
    albedo: float | None = None
    albedo_function: str | None = None
    emissivity_soil: float | None = None
    emissivity_air: float | None = None
    air_capacity: float | None = None
    reference_height: float | None = None
    displacement: float = 0.0
    roughness_heat: float = 0.001
    roughness_momentum: float = 0.001
    stability: str = "richardson"
    solar_method: str = "measured"
    solar: float | None = None
    solar_function: str | None = None
    latitude: float | None = None
    day: float | None = None
    sunshine: float | None = None
    sunshine_function: str | None = None
    a_s: float = 0.25
    b_s: float = 0.50
    evaporation: float = 0.0
    evaporation_function: str | None = None


@dataclass(frozen=True)
class ThermalCondition:
    """A thermal condition on a span or at a vertex (spec 029, D13, D14;
    THERMAL_KINDS): ``active`` in each stage and its value in each stage;
    of a convection, its coefficient ``h``; and the id of a function of time
    of the model (``Model.dynamics.functions``) that multiplies the value
    (D8; None: constant)."""
    kind: str
    span: Span | None = None
    vertex: Point | None = None
    active: tuple[bool, ...] = ()
    values: tuple[float, ...] = ()
    h: float = 0.0
    function: str | None = None
    name: str = ""
    #: spec 035: the n-factors of a temperature (D9; 1: none), the function of time
    #: of h of a convection or a thermosyphon (D12), the rule of a thermosyphon
    #: (D13: the maximum temperature of the air, C, and the difference of the ground
    #: over the air, C; no default) and the climate of a surface balance (D15)
    n_freezing: float = 1.0
    n_thawing: float = 1.0
    h_function: str | None = None
    maximum: float | None = None
    difference: float | None = None
    climate: str | None = None
    #: the value of each stage at the end of the span of a temperature (spec 041, D9):
    #: between ``values`` at its start and these it is linear in the length; empty:
    #: the same value along the span
    end_values: tuple[float, ...] = ()


@dataclass(frozen=True)
class HeatSection:
    """A section of heat transfer (spec 029, D19): a polyline of the user,
    across which the flux of heat is integrated."""
    vertices: tuple[Point, ...]
    name: str = ""


@dataclass(frozen=True)
class ThermalSettings:
    """The thermal analysis (spec 029): whether there is one; steady (each
    stage its own) or transient (each stage from the one before, over its
    time, ``Stage.time``); where it starts (THERMAL_INITIALS) and the
    uniform temperature (C; None until given, a transient that starts from
    it needs it: no hidden default, D6); theta, the lumped capacity, the
    steps of a stage and how each grows over the one before (D11); the
    tolerance (C) and the passes of Picard with a table k(T) (D15). Every
    value goes with the result (rule 12)."""
    enabled: bool = False
    transient: bool = False
    initial: str = THERMAL_UNIFORM
    initial_temperature: float | None = None
    theta: float = 1.0
    lumped: bool = False
    steps: int = 10
    growth: float = 1.0
    tolerance: float = 1.0e-4
    max_iterations: int = 50
    #: the constants of the water and of the ice (spec 033, D13): rho_w (kg/m3), the
    #: latent heat (J/kg), c_w and c_i (J/kg/C): Tubini et al. (2021), Table E1; k_w
    #: and k_i (W/m/C): Côté and Konrad (2004), Eq. (4)
    water_density: float = 1000.0
    latent_heat: float = 333700.0
    water_heat: float = 4187.0
    ice_heat: float = 2108.0
    water_conductivity: float = 0.6
    ice_conductivity: float = 2.24
    #: the heat the water carries (spec 034, D7): the Darcy velocity of the flow of every
    #: stage in the equation of the heat; it needs the flow of every stage of the heat
    advection: bool = False
    #: the static temperature (spec 035, D10): no heat is solved; every stage takes the
    #: temperature given by its materials (their grid, their own, the model's)
    static: bool = False


@dataclass(frozen=True)
class Model:
    """Everything the engineer defines (see the module's notes)."""
    analysis: str = PLANE_STRAIN
    units: str = DEFAULT_UNITS
    #: the units of time and of permeability shown (spec 037, D19): like
    #: ``units``, what is shown and how what is typed is read, never the values
    time_unit: str = "s"
    permeability_unit: str = "m/s"
    summary: Summary = Summary()
    boundaries: tuple[Boundary, ...] = ()
    materials: tuple[Material, ...] = ()
    stages: tuple[Stage, ...] = (Stage("1", "Stage 1"),)
    assignments: tuple[Assignment, ...] = ()
    field: ConstantField | GravityField | SurfaceGravityField = ConstantField()
    #: the condition of the external boundary where nothing else is said
    #: (D16): fixed in x and y, written explicitly (rule 12)
    #: XY here; a model the program makes is born with SIDES_BASE (spec 042, D2)
    default_restraint: str = XY
    conditions: tuple[Condition, ...] = ()
    loads: tuple[DistributedLoad | PointLoad, ...] = ()
    mesh_settings: g.MeshSettings = g.MeshSettings()
    mesh: StoredMesh | None = None
    #: how every stage is solved (spec 007, D9)
    solver: SolverSettings = SolverSettings()
    #: the strength reduction and its areas (spec 009, D15)
    ssr: SsrSettings = SsrSettings()
    ssr_areas: tuple[SsrArea, ...] = ()
    #: the water (spec 010, D3)
    water_surfaces: tuple[WaterSurface, ...] = ()
    water: WaterSettings = WaterSettings()
    #: the liners (spec 013, D14)
    liner_properties: tuple[LinerProperty, ...] = ()
    liners: tuple[Liner, ...] = ()
    #: the bolts (spec 014, D14)
    bolt_properties: tuple[BoltProperty, ...] = ()
    bolts: tuple[Bolt, ...] = ()
    #: the joints (spec 015, D9, D10)
    joint_properties: tuple[JointProperty, ...] = ()
    joints: tuple[Joint, ...] = ()
    joint_networks: tuple[JointNetwork, ...] = ()
    #: the structural interfaces and the piles (spec 016, D4, D7, D13)
    interfaces: tuple[Interface, ...] = ()
    piles: tuple[Pile, ...] = ()
    #: the pole of the infinite elements of the external boundary (spec 016,
    #: D2): None, the centroid of the external boundary
    infinite_pole: Point | None = None
    #: the flow (spec 017, D5, D9, D11): its conditions, its settings and the
    #: discharge sections
    flow_conditions: tuple[FlowCondition, ...] = ()
    flow: FlowSettings = FlowSettings()
    discharge_sections: tuple[DischargeSection, ...] = ()
    #: the water of the tension cracks (spec 020, D3)
    tension_cracks: tuple[TensionCrack, ...] = ()
    #: the post-process of ubiquitous joints (spec 025, D21)
    ubiquitous: Ubiquitous = Ubiquitous()
    #: the probabilistic analysis (spec 027)
    statistics: Statistics = Statistics()
    #: the dynamic analysis (spec 028)
    dynamics: Dynamics = Dynamics()
    #: the thermal analysis (spec 029): its settings, its conditions and the
    #: sections of heat transfer
    thermal: ThermalSettings = ThermalSettings()
    thermal_conditions: tuple[ThermalCondition, ...] = ()
    heat_sections: tuple[HeatSection, ...] = ()
    #: spec 035: the grids of temperature (D7) and the climates (D15)
    temperature_grids: tuple[TemperatureGrid, ...] = ()
    climates: tuple[Climate, ...] = ()
    #: the annotations (spec 037, D17): no part of the analysis
    annotations: tuple[Annotation, ...] = ()

    def joint_property(self, property_id: str) -> JointProperty | None:
        for x in self.joint_properties:
            if x.id == property_id:
                return x
        return None

    def bolt_property(self, property_id: str) -> BoltProperty | None:
        for x in self.bolt_properties:
            if x.id == property_id:
                return x
        return None

    def liner_property(self, property_id: str) -> LinerProperty | None:
        for x in self.liner_properties:
            if x.id == property_id:
                return x
        return None

    def boundary(self, boundary_id: str) -> Boundary | None:
        for b in self.boundaries:
            if b.id == boundary_id:
                return b
        return None

    def material(self, material_id: str) -> Material | None:
        for m in self.materials:
            if m.id == material_id:
                return m
        return None

    def water_surface(self, surface_id: str) -> WaterSurface | None:
        for s in self.water_surfaces:
            if s.id == surface_id:
                return s
        return None

    def stage_index(self, stage_id: str) -> int:
        for k, s in enumerate(self.stages):
            if s.id == stage_id:
                return k
        raise KeyError(stage_id)


def used_materials(model: Model) -> set[str]:
    """The ids of the materials some region has in some stage (spec 012,
    D3)."""
    return {mid for a in model.assignments for mid in (a.materials or (a.material,))}


def every_stage(model: Model, value=True) -> tuple:
    """``value`` once per stage of ``model``: the state of a condition or a
    load that acts the same in all of them."""
    return (value,) * len(model.stages)


# ---------------------------------------------------------------- problems
#: The rules problems() enforces; regions.RULES adds the geometric ones.
RULES = (
    "analysis", "units", "boundary", "boundary_id", "segment_attr", "external",
    "left_of_axis", "material", "material_id", "stage", "assignment",
    "released", "field", "default_restraint", "condition", "load", "mesh", "solver",
    "ssr", "ssr_area", "water_surface", "water", "grid", "liner_property", "liner",
    "bolt_property", "bolt", "joint_property", "joint", "joint_network",
    "interface", "pile", "infinite", "hydraulic", "flow_condition", "flow",
    "discharge_section", "consolidation", "crack", "variation", "seismic",
    "quadrilaterals", "anisotropic", "duncan_chang", "cam_clay", "strain_hardening",
    "jointed_rock", "ubiquitous", "hardening_soil", "statistics", "dynamic", "thermal",
    "annotation",
)
#: What is said and does not stop a calculation (spec 039, D14):
#: ``results.calculate.start_warnings``.
WARNINGS = ("young_steep",)


class ModelError(ValueError):
    """The model breaks its own rules: every problem found."""

    def __init__(self, problems: list[Problem]):
        self.problems = problems
        super().__init__("the model is not valid:\n"
                         + "\n".join(f"  {p}" for p in problems))


def _finite(*values) -> bool:
    return all(isinstance(v, (int, float)) and not isinstance(v, bool)
               and math.isfinite(v) for v in values)


def _point(p) -> bool:
    return isinstance(p, tuple) and len(p) == 2 and _finite(*p)


def _int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def boundary_name(b: Boundary) -> str:
    """How a problem names a boundary: its id, and its name if it has one."""
    return f"boundary {b.id!r}" + (f" ({b.name})" if b.name else "")


def span_indices(b: Boundary, span: Span) -> list[int] | None:
    """The segments of ``b`` a span covers, in order (None if its vertices
    are not vertices of b, or do not make a stretch of it)."""
    n = len(b.vertices)
    if span.start is None and span.end is None:
        return list(range(b.n_segments))
    if span.start is None or span.end is None:
        return None
    try:
        i, j = b.vertices.index(span.start), b.vertices.index(span.end)
    except ValueError:
        return None
    if i == j:
        return None
    if b.closed:
        return [(i + k) % n for k in range((j - i) % n)]
    if j < i:
        return None
    return list(range(i, j))


def _boundary_problems(m: Model, add) -> None:
    seen: set[str] = set()
    externals = []
    for b in m.boundaries:
        where = boundary_name(b)
        if not isinstance(b.id, str) or not b.id:
            add("boundary_id", where, "a boundary needs an id (a non-empty string)")
        elif b.id in seen:
            add("boundary_id", where, "the id is repeated")
        seen.add(b.id)
        if b.kind not in BOUNDARY_KINDS:
            add("boundary", where, f"kind {b.kind!r} is not one of {BOUNDARY_KINDS}")
        if b.kind == EXTERNAL:
            externals.append(b)
        if not all(_point(v) for v in b.vertices):
            add("boundary", where, "a vertex is not two finite numbers")
            continue
        if b.kind in CLOSED_KINDS and not b.closed:
            add("boundary", where, f"a boundary of kind {b.kind!r} must be closed")
        if b.kind == JOINT and b.closed and not any(i.boundary == b.id for i in m.interfaces):
            add("boundary", where, "a joint is an open polyline (spec 015, D9); only the line of "
                                   "a structural interface closes (spec 016)")
        if len(b.vertices) < (3 if b.closed else 2):
            add("boundary", where, "too few vertices: three for a closed boundary, two "
                                   "for an open one")
            continue
        if len(set(b.vertices)) != len(b.vertices):
            add("boundary", where, "a vertex is repeated (a boundary is closed with "
                                   "closed=True, not by repeating its first vertex)")
        indices = set()
        for s in b.segments:
            w = f"{where}, segment {s.index}"
            if not (_int(s.index) and 0 <= s.index < b.n_segments):
                add("segment_attr", w, f"there is no segment {s.index!r}")
                continue
            if s.index in indices:
                add("segment_attr", w, "has its attributes given twice")
            indices.add(s.index)
            if s.arc is not None and not _point(s.arc):
                add("segment_attr", w, f"the arc's centre {s.arc!r} is not two finite numbers")
            if s.divisions is not None and not (_int(s.divisions) and s.divisions >= 1):
                add("segment_attr", w, f"divisions {s.divisions!r} is not an integer >= 1")
            if not (_finite(s.growth) and s.growth > 0.0):
                add("segment_attr", w, f"the growth {s.growth!r} is not a number > 0")
            elif s.growth != 1.0 and (s.divisions is None or s.divisions == 1):
                add("segment_attr", w, "has a growth without two forced divisions or more: it "
                                       "would do nothing (rule 7)")
            if s.arc is None and s.divisions is None:
                add("segment_attr", w, "has no attribute: an entry that does nothing (rule 7)")
        if m.analysis == AXISYMMETRIC:
            for v in b.vertices:
                if v[0] < 0.0:
                    add("left_of_axis", where,
                        f"vertex {v} has x = r < 0: in axisymmetry the model lies on x >= 0")
                    break
    if len(externals) != 1:
        add("external", "model",
            f"{len(externals)} external boundaries: a model has exactly one")
    _crack_problems(m, add)


def _crack_problems(m: Model, add) -> None:
    """The tension cracks (spec 020, D2, D3): open lines with x strictly
    monotonic; their water, of a crack that exists, once, with its values."""
    lines = {b.id for b in m.boundaries if b.kind == TENSION_CRACK}
    kinds = {x.id: x.kind for x in m.water_surfaces}
    for b in m.boundaries:
        if b.kind != TENSION_CRACK or not all(_point(v) for v in b.vertices):
            continue
        where = boundary_name(b)
        if b.closed:
            add("crack", where, "a tension crack is an open polyline (spec 020, D2)")
        xs = [v[0] for v in b.vertices]
        if not (all(a < c for a, c in zip(xs, xs[1:])) or all(a > c for a, c in zip(xs, xs[1:]))):
            add("crack", where, "the x of a tension crack has to be strictly monotonic: one "
                                "bottom of the crack in every vertical (spec 020, D2)")
    seen = set()
    for c in m.tension_cracks:
        where = f"water of the tension crack {c.boundary!r}"
        if c.boundary not in lines:
            add("crack", where, "there is no tension crack with that id")
        if c.boundary in seen:
            add("crack", where, "given twice")
        seen.add(c.boundary)
        if c.water not in CRACK_WATERS:
            add("crack", where, f"the water {c.water!r} is not one of {CRACK_WATERS}")
            continue
        if not (_finite(c.percent) and 0.0 <= c.percent <= 100.0):
            add("crack", where, f"the percentage {c.percent!r} is not from 0 to 100")
        if c.water == CRACK_ELEVATION and not (c.elevation is not None and _finite(c.elevation)):
            add("crack", where, "filled below an elevation needs the elevation")
        if c.water == CRACK_DEPTH and not (c.depth is not None and _finite(c.depth)
                                           and c.depth >= 0.0):
            add("crack", where, "filled to a depth needs a depth >= 0")
        if c.water != CRACK_ELEVATION and c.elevation is not None:
            add("crack", where, "an elevation that does nothing (rule 7)")
        if c.water != CRACK_DEPTH and c.depth is not None:
            add("crack", where, "a depth that does nothing (rule 7)")
        if c.water != CRACK_PERCENT and c.percent != 100.0:
            add("crack", where, "a percentage that does nothing (rule 7)")
        wanted = CRACK_SURFACE_KINDS.get(c.water)
        if wanted is None:
            if c.surface is not None:
                add("crack", where, "a water surface that does nothing (rule 7)")
        elif c.surface is None or kinds.get(c.surface) != wanted:
            add("crack", where, f"filled up to a water surface of kind {wanted!r} needs one, not "
                                f"{c.surface!r} (spec 041, D3)")


def _material_problems(m: Model, add) -> None:
    seen: set[str] = set()
    for mat in m.materials:
        where = f"material {mat.id!r}" + (f" ({mat.name})" if mat.name else "")
        if not isinstance(mat.id, str) or not mat.id:
            add("material_id", where, "a material needs an id (a non-empty string)")
        elif mat.id in seen:
            add("material_id", where, "the id is repeated")
        seen.add(mat.id)
        if mat.E is not None and not (_finite(mat.E) and mat.E > 0.0):
            add("material", where, f"E = {mat.E!r} is not > 0")
        if mat.nu is not None and not (_finite(mat.nu) and -1.0 < mat.nu < 0.5):
            add("material", where, f"nu = {mat.nu!r} is not in (-1, 0.5)")
        if not (_finite(mat.unit_weight) and mat.unit_weight >= 0.0):
            add("material", where, f"unit weight {mat.unit_weight!r} is not >= 0")
        if mat.initial_loading not in INITIAL_LOADINGS:
            add("material", where, f"initial loading {mat.initial_loading!r} is not one "
                                   f"of {INITIAL_LOADINGS}")
        if mat.law not in LAWS:
            add("material", where, f"law {mat.law!r} is not one of {LAWS}")
            continue
        foreign = [name for law, names in LAW_PARAMETERS.items() if law != mat.law
                   for name in names if name not in LAW_PARAMETERS[mat.law]
                   and name not in DEFAULTED_PARAMETERS
                   and getattr(mat, name) is not None]
        if foreign:
            add("material", where, f"parameters {sorted(set(foreign))} do not belong to "
                                   f"the law {mat.law!r}")
        for name in LAW_PARAMETERS[mat.law]:
            value = getattr(mat, name)
            if name == "fit":
                if value not in DP_FITS:
                    add("material", where, f"match {value!r} is not one of {DP_FITS}")
            elif name == "aniso_kind":
                if value not in ANISO_KINDS:
                    add("material", where, f"anisotropic kind {value!r} is not one of "
                                           f"{ANISO_KINDS}")
            elif name == "dc_poisson":
                if value not in DC_FORMS:
                    add("material", where, f"the form of Poisson's ratio {value!r} is not one "
                                           f"of {DC_FORMS}")
            elif name == "cc_shear":
                if value not in CC_SHEAR_FORMS:
                    add("material", where, f"the form of the shear {value!r} is not one of "
                                           f"{CC_SHEAR_FORMS}")
            elif name == "cc_initial":
                if value not in CC_INITIALS:
                    add("material", where, f"the initial surface {value!r} is not one of "
                                           f"{CC_INITIALS}")
            elif name == "sh_hardening":
                if value not in SH_HARDENINGS:
                    add("material", where, f"the hardening law {value!r} is not one of "
                                           f"{SH_HARDENINGS}")
            elif name == "sh_dilatancy":
                if value not in SH_DILATANCIES:
                    add("material", where, f"the dilatancy {value!r} is not one of "
                                           f"{SH_DILATANCIES}")
            elif name == "hs_internal":
                if value not in HS_INTERNALS:
                    add("material", where, f"the internal parameters {value!r} are not one of "
                                           f"{HS_INTERNALS}")
            elif name == "sh_table":
                if value is not None and not _table_shape(value):
                    add("material", where, "the table is a list of 1 to "
                                           f"{SH_MAX_ROWS} rows of three finite numbers "
                                           "(kappa, phi in degrees, c)")
            elif value is not None and not _finite(value):
                add("material", where, f"{name} = {value!r} is not a finite number")
        if mat.law == POWER_CURVE:
            _power_curve_problems(mat, where, add)
        if mat.law == ANISOTROPIC:
            _anisotropic_problems(mat, where, add)
        elif mat.aniso_kind != TRANSVERSE or mat.aniso_angle != 0.0:
            add("material", where, "an anisotropic kind or angle that does nothing: the law "
                                   "is not anisotropic (rule 7)")
        if mat.law == DUNCAN_CHANG:
            _duncan_chang_problems(mat, where, add)
        elif mat.dc_pa != DC_PA or mat.dc_poisson != DC_CONSTANT or mat.dc_dphi != 0.0:
            add("material", where, "a reference pressure, a form of Poisson's ratio or a drop of "
                                   "the friction angle that does nothing: the law is not "
                                   "Duncan-Chang (rule 7)")
        if mat.law == CAM_CLAY:
            _cam_clay_problems(mat, where, add)
        elif mat.cc_pref != CC_PREF or mat.cc_shear != CC_G or mat.cc_initial != CC_OCR:
            add("material", where, "a reference pressure, a form of the shear or an initial "
                                   "surface that does nothing: the law is not Cam-Clay (rule 7)")
        if mat.law == STRAIN_HARDENING:
            _strain_hardening_problems(mat, where, add)
        elif mat.sh_hardening != SH_SOURCE or mat.sh_dilatancy != SH_ROWE:
            add("material", where, "a hardening law or a dilatancy that does nothing: the law "
                                   "is not the hardening-softening one (rule 7)")
        if mat.law == HARDENING_SOIL:
            _hardening_soil_problems(mat, where, add)
        elif (mat.hs_pref != HS_PREF or mat.hs_rf != HS_RF or mat.hs_tension != 0.0
              or mat.hs_ocr != 1.0 or mat.hs_internal != HS_CALIBRATED):
            add("material", where, "a reference pressure, R_f, a tension cut-off, an OCR or "
                                   "internal parameters that do nothing: the law is not "
                                   "Hardening Soil (rule 7)")
        _variation_problems(mat, where, add)


def _power_curve_problems(mat: Material, where: str, add) -> None:
    """The power curve's ranges (spec 020, D8, D9, D19), where given."""
    if mat.pc_a is not None and _finite(mat.pc_a) and not mat.pc_a > 0.0:
        add("material", where, "the power curve needs a > 0")
    if mat.pc_b is not None and _finite(mat.pc_b) and not 0.5 < mat.pc_b <= 1.0:
        add("material", where, "the power curve needs 1/2 < b <= 1 (spec 020, D19)")
    if mat.pc_d is not None and _finite(mat.pc_d) and not mat.pc_d >= 0.0:
        add("material", where, "the power curve needs d >= 0")
    if not (_finite(mat.pc_dilation) and 0.0 <= mat.pc_dilation <= 1.0):
        add("material", where, "the dilatancy ratio r of the power curve is from 0 to 1")


def _anisotropic_problems(mat: Material, where: str, add) -> None:
    """The anisotropic material (spec 022): no E and nu (they do nothing,
    rule 7); only the constants of its kind (E3 and nu23 of the transversely
    isotropic one follow from the others, D4); admissible when all are given
    (D7, the engine's words)."""
    if mat.E is not None or mat.nu is not None:
        add("material", where, "E and nu do nothing with the anisotropic law, whose stiffness "
                               "is its constants (rule 7)")
    if mat.aniso_kind not in ANISO_KINDS:
        return
    if not _finite(mat.aniso_angle):
        add("material", where, f"the angle {mat.aniso_angle!r} is not a finite number")
        return
    if mat.aniso_kind == TRANSVERSE:
        extra = [name for name in ("e3", "nu23") if getattr(mat, name) is not None]
        if extra:
            add("material", where, f"{extra} do nothing in a transversely isotropic material: "
                                   "E3 = E1 and nu23 = nu12 E2 / E1 (spec 022, D4; rule 7)")
    names = ANISO_CONSTANTS[mat.aniso_kind]
    values = [getattr(mat, name) for name in names]
    if any(v is None for v in values) or not _finite(*values):
        return
    from ..engine.reference.anisotropic import anisotropic_problems
    for why in anisotropic_problems(anisotropic_law(mat)):
        add("material", where, why)


def _duncan_chang_problems(mat: Material, where: str, add) -> None:
    """The Duncan-Chang material (spec 022, D29): E does nothing, nor nu with
    the bulk form, nor Kb and m with nu constant (rule 7); the engine's
    ranges when it is complete."""
    if mat.E is not None:
        add("material", where, "E does nothing with Duncan-Chang, whose modulus is K pa "
                               "(sigma_3/pa)^n (rule 7)")
    if mat.dc_poisson == DC_BULK and mat.nu is not None:
        add("material", where, "nu does nothing with the bulk modulus of Duncan-Chang (rule 7)")
    if mat.dc_poisson == DC_CONSTANT and (mat.dc_kb is not None or mat.dc_m is not None):
        add("material", where, "Kb and m do nothing with nu constant (rule 7)")
    if not _finite(mat.dc_pa):
        add("material", where, f"pa = {mat.dc_pa!r} is not a finite number")
        return
    if not _finite(mat.dc_dphi):
        return                                     # said with the law's numbers
    if mat.dc_poisson not in DC_FORMS or not mat.complete:
        return
    values = [getattr(mat, name) for name in DC_REQUIRED]
    if not _finite(*values) or (mat.nu is not None and not _finite(mat.nu)):
        return
    from ..engine.reference.duncan_chang import duncan_chang_problems
    for why in duncan_chang_problems(duncan_chang_law(mat)):
        add("material", where, why)


def _cam_clay_problems(mat: Material, where: str, add) -> None:
    """The Cam-Clay material (spec 023): E does nothing, nor nu with G
    constant, nor G with nu constant, nor the OCR with p_c or p_c with the
    OCR (rule 7); the engine's ranges when it is complete."""
    if mat.E is not None:
        add("material", where, "E does nothing with Cam-Clay, whose bulk modulus is v p' / "
                               "kappa (rule 7)")
    if mat.cc_shear == CC_G and mat.nu is not None:
        add("material", where, "nu does nothing with the shear modulus of Cam-Clay constant "
                               "(rule 7)")
    if mat.cc_shear == CC_RATIO and mat.nu is not None:
        add("material", where, "nu does nothing with the shear modulus of Cam-Clay proportional "
                               "to p_c (rule 7)")
    if mat.cc_shear == CC_NU and mat.cc_g is not None:
        add("material", where, "G does nothing with Poisson's ratio of Cam-Clay constant (rule 7)")
    if mat.cc_shear == CC_RATIO and mat.cc_g is not None:
        add("material", where, "G does nothing with the shear modulus of Cam-Clay proportional to "
                               "p_c (rule 7)")
    if mat.cc_shear in (CC_G, CC_NU) and mat.cc_g_ratio is not None:
        add("material", where, "the ratio G / p_c of Cam-Clay does nothing with G or nu constant "
                               "(rule 7)")
    if mat.cc_initial == CC_OCR and mat.cc_pc is not None:
        add("material", where, "a preconsolidation pressure does nothing with the initial "
                               "surface by OCR (rule 7)")
    if mat.cc_initial == CC_PC and mat.cc_ocr is not None:
        add("material", where, "an OCR does nothing with the initial surface by the "
                               "preconsolidation pressure (rule 7)")
    if not _finite(mat.cc_pref):
        add("material", where, f"p_ref = {mat.cc_pref!r} is not a finite number")
        return
    if mat.cc_shear not in CC_SHEAR_FORMS or mat.cc_initial not in CC_INITIALS \
            or not mat.complete:
        return
    values = [getattr(mat, name) for name in CC_REQUIRED]
    if not _finite(*values):
        return
    from ..engine.reference.cam_clay import cam_clay_problems
    for why in cam_clay_problems(cam_clay_law(mat)):
        add("material", where, why)


def _table_shape(table) -> bool:
    """A table of the hardening-softening law: 1 to SH_MAX_ROWS rows of
    three finite numbers."""
    try:
        rows = list(table)
        return (1 <= len(rows) <= SH_MAX_ROWS
                and all(len(r) == 3 and _finite(*r) for r in rows))
    except TypeError:
        return False


def _strain_hardening_problems(mat: Material, where: str, add) -> None:
    """The hardening-softening material (spec 024): what its hardening law
    leaves out does nothing (rule 7); the engine's ranges when it is
    complete."""
    if mat.sh_hardening == SH_TABLE:
        idle = [name for name in ("sh_phi", "sh_c", "sh_ef", "sh_ec")
                if getattr(mat, name) is not None]
        if idle:
            add("material", where, f"{idle} do nothing with the hardening by a table (rule 7)")
    elif mat.sh_hardening == SH_SOURCE and mat.sh_table is not None:
        add("material", where, "a table does nothing with the source's hardening law (rule 7)")
    if mat.sh_hardening not in SH_HARDENINGS or mat.sh_dilatancy not in SH_DILATANCIES \
            or not mat.complete:
        return
    if mat.sh_hardening == SH_TABLE and not _table_shape(mat.sh_table):
        return
    names = ("E", "nu", "sh_psi") + (("sh_phi", "sh_c", "sh_ef") if mat.sh_hardening == SH_SOURCE
                                     else ())
    if not _finite(*(getattr(mat, n) for n in names)) or (
            mat.sh_ec is not None and not _finite(mat.sh_ec)):
        return
    from ..engine.reference.strain_hardening import strain_hardening_problems
    for why in strain_hardening_problems(strain_hardening_law(mat)):
        add("material", where, why)


def strain_hardening_law(mat: Material):
    """The engine's law of a complete hardening-softening material (spec
    024): the angles in radians, kPa as the model."""
    from ..engine.reference.strain_hardening import StrainHardening
    nc = mat.sh_dilatancy == SH_NO_CONTRACTION
    if mat.sh_hardening == SH_TABLE:
        return StrainHardening.tabulated(mat.E, mat.nu, math.radians(mat.sh_psi),
                                         [(k, math.radians(f), c) for k, f, c in mat.sh_table],
                                         nc)
    return StrainHardening(mat.E, mat.nu, math.radians(mat.sh_phi), math.radians(mat.sh_psi),
                           mat.sh_c, mat.sh_ef, mat.sh_ec or 0.0, no_contraction=nc)


def _hardening_soil_problems(mat: Material, where: str, add) -> None:
    """The Hardening Soil material (spec 026, D7, D20): what its way of the
    internal parameters leaves out does nothing (rule 7); the data of the
    calibration; the engine's ranges when it is complete."""
    other = HS_BY_INTERNALS[HS_GIVEN if mat.hs_internal == HS_CALIBRATED else HS_CALIBRATED] \
        if mat.hs_internal in HS_INTERNALS else ()
    idle = [name for name in other + (("hs_k0",) if mat.hs_internal == HS_GIVEN else ())
            if getattr(mat, name) is not None]
    if idle:
        add("material", where, f"{idle} do nothing with the internal parameters "
                               f"{mat.hs_internal!r} (rule 7)")
    if mat.hs_internal not in HS_INTERNALS or not mat.complete:
        return
    names = HS_REQUIRED + HS_BY_INTERNALS[mat.hs_internal] + ("psi", "hs_pref", "hs_rf",
                                                               "hs_tension", "hs_ocr")
    if not _finite(*(getattr(mat, n) for n in names)) or any(
            v is not None and not _finite(v) for v in (mat.hs_k0, mat.hs_smin)):
        return
    if mat.hs_internal == HS_CALIBRATED:
        if not mat.hs_e50 > 0.0:
            add("material", where, "Hardening Soil needs E_50^ref > 0")
        if not mat.hs_eoed > 0.0:
            add("material", where, "Hardening Soil needs E_oed^ref > 0")
        if mat.hs_k0 is not None and not 0.0 < mat.hs_k0 < 1.0:
            add("material", where, "Hardening Soil needs 0 < K_0^nc < 1")
    from ..engine.reference.hardening_soil import hardening_soil_problems
    for why in hardening_soil_problems(hardening_soil_law(mat, calibrate=False)):
        add("material", where, why)


def hs_k0(mat: Material) -> float:
    """K_0^nc of a Hardening Soil material: given, or 1 - sin phi (Schanz
    1998, Eq. 4.69; spec 026, D20)."""
    return mat.hs_k0 if mat.hs_k0 is not None else 1.0 - math.sin(math.radians(mat.phi))


def hs_smin(mat: Material) -> float:
    """s_min of a Hardening Soil material: given, or p_ref / 100 (D9)."""
    return mat.hs_smin if mat.hs_smin is not None else mat.hs_pref / 100.0


def hardening_soil_law(mat: Material, calibrate: bool = True):
    """The engine's law of a complete Hardening Soil material (spec 026):
    the angles in radians, kPa as the model, and the internal parameters
    given or calibrated (engine/hardening_soil_calibration.py, cached per
    material and data); with ``calibrate`` False, the cone alone's E_i = 2
    E_50 / (2 - R_f), alpha 1 and K_s/K_c 2 in their place (to check the
    other parameters without calibrating)."""
    from ..engine.reference.hardening_soil import HardeningSoil
    rad = math.radians
    given = mat.hs_internal == HS_GIVEN
    law = HardeningSoil(mat.hs_eur, mat.nu, mat.hs_m, mat.hs_pref, mat.cohesion, rad(mat.phi),
                        rad(mat.psi), mat.hs_rf, mat.hs_tension,
                        mat.hs_ei if given else 2.0 * mat.hs_e50 / (2.0 - mat.hs_rf),
                        mat.hs_alpha if given else 1.0, mat.hs_kskc if given else 2.0,
                        mat.hs_ocr, hs_smin(mat))
    if given or not calibrate:
        return law
    from ..engine import hardening_soil_calibration as hc
    return hc.calibrate(law, hc.Targets(mat.hs_e50, mat.hs_eoed, hs_k0(mat)))


def cam_clay_law(mat: Material):
    """The engine's law of a complete Cam-Clay material (spec 023): kPa, as
    the model (D3)."""
    from ..engine.reference.cam_clay import ModifiedCamClay
    by_ocr = mat.cc_initial == CC_OCR
    return ModifiedCamClay(mat.cc_m, mat.cc_lambda, mat.cc_kappa, mat.cc_n, mat.cc_pref,
                           getattr(mat, CC_SHEAR_VALUE[mat.cc_shear]), mat.cc_shear == CC_NU,
                           mat.cc_ocr if by_ocr else 0.0, 0.0 if by_ocr else mat.cc_pc,
                           mat.cc_shear == CC_RATIO)


def duncan_chang_law(mat: Material):
    """The engine's law of a complete Duncan-Chang material (spec 022): phi in
    radians, the form of Poisson's ratio."""
    from ..engine.reference.duncan_chang import DuncanChang
    bulk = mat.dc_poisson == DC_BULK
    return DuncanChang(mat.dc_k, mat.dc_kur, mat.dc_n, mat.dc_rf, mat.cohesion,
                       math.radians(mat.phi), mat.dc_pa, mat.dc_ef,
                       0.3 if bulk else mat.nu, mat.dc_kb if bulk else 0.0,
                       mat.dc_m if bulk else 0.0, bulk, math.radians(mat.dc_dphi))


def anisotropic_law(mat: Material):
    """The engine's law of a complete anisotropic material (spec 022): the
    angle in radians, E3 and nu23 of the transversely isotropic one (D4)."""
    from ..engine.reference.anisotropic import Anisotropic
    angle = math.radians(mat.aniso_angle)
    if mat.aniso_kind == TRANSVERSE:
        return Anisotropic.transverse(mat.e1, mat.e2, mat.nu12, mat.nu13, mat.g12, angle)
    return Anisotropic(mat.e1, mat.e2, mat.e3, mat.nu12, mat.nu13, mat.nu23, mat.g12, angle)


def _variation_problems(mat: Material, where: str, add) -> None:
    """The variations with depth of a material (spec 020, D13)."""
    seen = set()
    for v in mat.variations:
        w = f"{where}, variation of {v.parameter!r}"
        if v.parameter not in VARIATION_PARAMETERS:
            add("variation", w, f"the parameter is not one of {VARIATION_PARAMETERS}")
            continue
        if v.parameter in seen:
            add("variation", w, "the parameter varies twice")
        seen.add(v.parameter)
        if v.parameter == "cohesion" and mat.law not in COHESION_LAWS:
            add("variation", w, f"the cohesion varies only in {COHESION_LAWS}")
        if v.reference not in VARIATION_REFERENCES:
            add("variation", w, f"the reference {v.reference!r} is not one of "
                                f"{VARIATION_REFERENCES}")
        elif v.reference == DATUM and not (v.datum is not None and _finite(v.datum)):
            add("variation", w, "a variation from a datum needs its elevation")
        elif v.reference == LAYER_TOP and v.datum is not None:
            add("variation", w, "a variation from the top of the layer has no datum (rule 7)")
        elif v.reference == SLOPE_DISTANCE and v.datum is not None:
            add("variation", w, "a variation with the distance to the ground surface has no datum "
                                "(rule 7)")
        if v.reference == TABLE:
            _variation_table_problems(v, w, add)
            continue
        if v.table is not None:
            add("variation", w, "a table does nothing with a reference that is not the table "
                                "(rule 7)")
        if not _finite(v.rate):
            add("variation", w, f"the rate {v.rate!r} is not a finite number")
        elif v.rate == 0.0:
            add("variation", w, "a rate of nought varies nothing (rule 7)")
        if v.cutoff is not None and not _finite(v.cutoff):
            add("variation", w, f"the cut-off {v.cutoff!r} is not a finite number")


def _variation_table_problems(v: Variation, where: str, add) -> None:
    """The table of values by elevation of a variation (spec 042, D32): two
    rows or more, the elevations growing; and nothing of the line (rule 7)."""
    if v.datum is not None or v.rate != 0.0 or v.cutoff is not None:
        add("variation", where, "a datum, a rate or a cut-off does nothing with a table (rule 7)")
    rows = v.table
    if not (isinstance(rows, tuple) and len(rows) >= 2
            and all(isinstance(r, tuple) and len(r) == 2 and _finite(*r) for r in rows)):
        add("variation", where, "a table needs two rows or more of two finite numbers, the "
                                "elevation and the value")
        return
    if any(b[0] <= a[0] for a, b in zip(rows, rows[1:])):
        add("variation", where, "the elevations of a table grow from row to row")
    if all(r[1] == rows[0][1] for r in rows):
        add("variation", where, "a table with one value varies nothing (rule 7)")


def _stage_problems(m: Model, add) -> None:
    for k, s in enumerate(m.stages):
        if isinstance(s, Stage) and not _finite(s.kh, s.kv):
            add("seismic", f"stage {k} ({s.id!r})", f"(kh, kv) = ({s.kh!r}, {s.kv!r}) are not "
                                                    "two finite numbers")
        if (isinstance(s, Stage) and s.time is not None
                and not (_finite(s.time) and s.time >= 0.0)):
            add("stage", f"stage {k} ({s.id!r})", f"time {s.time!r} is not a number >= 0 (s)")
    if not m.stages:
        add("stage", "model", "no stages: a model has at least one")
    seen: set[str] = set()
    for k, s in enumerate(m.stages):
        if not isinstance(s.id, str) or not s.id:
            add("stage", f"stage {k}", "a stage needs an id (a non-empty string)")
        elif s.id in seen:
            add("stage", f"stage {k} ({s.id!r})", "the id is repeated")
        seen.add(s.id)


def _per_stage(values, n, kind) -> bool:
    return isinstance(values, tuple) and len(values) == n and all(kind(v) for v in values)


def _assignment_problems(m: Model, add) -> None:
    n = len(m.stages)
    ids = {mat.id for mat in m.materials}
    for a in m.assignments:
        where = f"assignment at {a.point}"
        if not _point(a.point):
            add("assignment", where, "the point is not two finite numbers")
        if a.material not in ids:
            add("assignment", where, f"material {a.material!r} does not exist")
        if not _per_stage(a.excavated, n, lambda v: isinstance(v, bool)):
            add("assignment", where, f"needs one excavated flag per stage ({n})")
            continue
        if a.materials:
            if not _per_stage(a.materials, n, lambda v: isinstance(v, str)):
                add("assignment", where, f"needs one material per stage ({n}), or none")
            else:
                for k, mid in enumerate(a.materials):
                    if mid not in ids:
                        add("assignment", f"{where}, stage {m.stages[k].id!r}",
                            f"material {mid!r} does not exist")
                if a.materials[0] != a.material:
                    add("assignment", where, f"the material of the first stage "
                                             f"{a.materials[0]!r} is not the region's "
                                             f"{a.material!r}")
        for name, kind in (("materials_under", str), ("excavated_under", bool)):
            table = getattr(a, name)
            if table and not _per_stage(table, n, lambda v: v is None or isinstance(v, kind)):
                add("assignment", where, f"needs one value of {name} per stage ({n}), or none")
            elif kind is str:
                for mid in table:
                    if mid is not None and mid not in ids:
                        add("assignment", where, f"material {mid!r} does not exist")
        _released_problems(m, a, where, add)


def _released_problems(m: Model, a: Assignment, where: str, add) -> None:
    """The fractions released of a region (spec 012, D1): one per stage,
    from 0 to 1; below 1 only in a stage where the region is excavated (rule
    7: elsewhere it does nothing); not going down while it stays excavated
    (the wall pressure only goes down); and 1 in the stage before it comes
    back (the force held would vanish unsaid)."""
    n = len(m.stages)
    if not a.released:
        return
    if not _per_stage(a.released, n, lambda v: _finite(v) and 0.0 <= v <= 1.0):
        add("released", where, f"needs one fraction released per stage ({n}), each from 0 to 1")
        return
    for k, value in enumerate(a.released):
        stage = f"stage {m.stages[k].id!r}"
        if value < 1.0 and not a.excavated[k]:
            add("released", f"{where}, {stage}", "a fraction released below 1 where the region "
                                                 "is not excavated does nothing (rule 7)")
        elif value < 1.0 and k + 1 < n and not a.excavated[k + 1]:
            add("released", f"{where}, {stage}", f"comes back in stage {m.stages[k + 1].id!r} "
                                                 "with part of its excavation force held: "
                                                 "release it all first")
        if k > 0 and a.excavated[k - 1] and a.excavated[k] and value < a.released[k - 1]:
            add("released", f"{where}, {stage}", f"the fraction released goes down from "
                                                 f"{a.released[k - 1]:g} to {value:g}: the "
                                                 "force is only released (spec 012, D1)")


def _field_problems(m: Model, add) -> None:
    f = m.field
    if isinstance(f, ConstantField):
        if not _finite(f.sigma_1, f.sigma_3, f.sigma_z, f.angle):
            add("field", "field stress", "the constant field needs four finite numbers")
        elif f.sigma_1 < f.sigma_3:
            add("field", "field stress",
                f"sigma_1 = {f.sigma_1} < sigma_3 = {f.sigma_3}: sigma_1 is the major one")
    elif isinstance(f, GravityField):
        if not _finite(f.surface):
            add("field", "field stress", "the surface is not a finite number")
            return
        if not f.strata:
            add("field", "field stress", "a gravitational field needs at least one stratum")
        top = f.surface
        for i, s in enumerate(f.strata):
            if not _finite(s.bottom, s.unit_weight, s.k, s.kz):
                add("field", f"stratum {i}", "needs four finite numbers")
                return
            if not s.bottom < top:
                add("field", f"stratum {i}", f"its bottom {s.bottom} is not below its top {top}")
            if min(s.unit_weight, s.k, s.kz) < 0.0:
                add("field", f"stratum {i}", "unit weight, K and Kz must be >= 0")
            top = s.bottom
    elif not isinstance(f, SurfaceGravityField):    # in axisymmetry too, with
        # K = Kz (spec 042, REP-30; water.surface_field)
        add("field", "field stress", f"{type(f).__name__} is not a field stress")


def _where_span(m: Model, span, add, rule, where) -> None:
    if not isinstance(span, Span):
        add(rule, where, "needs a span")
        return
    b = m.boundary(span.boundary)
    if b is None:
        add(rule, where, f"boundary {span.boundary!r} does not exist")
    elif span_indices(b, span) is None:
        add(rule, where, f"{span.start} to {span.end} is not a stretch of "
                         f"{boundary_name(b)}: both must be its vertices, the start "
                         "before the end in an open one")


def _vertices(m: Model) -> set:
    return {v for b in m.boundaries for v in b.vertices}


def _condition_problems(m: Model, add) -> None:
    n = len(m.stages)
    vertices = _vertices(m)
    if m.default_restraint not in DEFAULT_RESTRAINTS:
        add("default_restraint", "model",
            f"the default restraint {m.default_restraint!r} is not one of {DEFAULT_RESTRAINTS}")
    for k, c in enumerate(m.conditions):
        where = f"condition {k}" + (f" ({c.name})" if c.name else "")
        if c.kind not in CONDITION_KINDS:
            add("condition", where, f"kind {c.kind!r} is not one of {CONDITION_KINDS}")
            continue
        if (c.span is None) == (c.vertex is None):
            add("condition", where, "needs a span or a vertex, one of the two")
        elif c.span is not None:
            _where_span(m, c.span, add, "condition", where)
        elif c.vertex not in vertices:
            add("condition", where, f"{c.vertex} is not a vertex of any boundary")
        if c.kind == SPRING:
            if c.vertex is None:
                add("condition", where, "a spring goes at a vertex")
            if not (_finite(c.kx, c.ky) and min(c.kx, c.ky) >= 0.0 and max(c.kx, c.ky) > 0.0):
                add("condition", where, "a spring needs kx and ky from 0, one of them above 0 "
                                        "(kN/m per metre): with none it would do nothing")
        elif c.kx or c.ky:
            add("condition", where, "only a spring has kx and ky (rule 7)")
        if c.kind == INFINITE:
            b = m.boundary(c.span.boundary) if isinstance(c.span, Span) else None
            if c.span is None or b is None or b.kind != EXTERNAL:
                add("condition", where, "an infinite boundary is a span of the external "
                                        "boundary (spec 016, D2)")
            if c.factors or c.ux is not None or c.uy is not None:
                add("condition", where, "an infinite boundary has active flags, not "
                                        "displacements or factors (rule 7)")
            if not _per_stage(c.active, n, lambda v: v is True):
                add("condition", where, f"an infinite boundary is so in every stage ({n} flags, "
                                        "all on; spec 016, D2)")
            continue
        if c.kind == DISPLACEMENT:
            if c.active:
                add("condition", where, "an imposed displacement has factors, not active "
                                        "flags (rule 7)")
            if c.ux is None and c.uy is None:
                add("condition", where, "imposes neither ux nor uy")
            if not all(v is None or _finite(v) for v in (c.ux, c.uy)):
                add("condition", where, "ux and uy must be finite numbers or None")
            if not _per_stage(c.factors, n, lambda v: v is None or _finite(v)):
                add("condition", where, f"needs one factor (a number or None) per stage ({n})")
        else:
            if c.factors or c.ux is not None or c.uy is not None:
                add("condition", where, "a restraint has active flags, not displacements "
                                        "or factors (rule 7)")
            if not _per_stage(c.active, n, lambda v: isinstance(v, bool)):
                add("condition", where, f"needs one active flag per stage ({n})")


def _load_problems(m: Model, add) -> None:
    n = len(m.stages)
    vertices = _vertices(m)
    for k, ld in enumerate(m.loads):
        where = f"load {k}" + (f" ({ld.name})" if getattr(ld, "name", "") else "")
        if isinstance(ld, DistributedLoad):
            _where_span(m, ld.span, add, "load", where)
            if ld.orientation not in ORIENTATIONS:
                add("load", where, f"orientation {ld.orientation!r} is not one of {ORIENTATIONS}")
            if not _finite(ld.start_value, ld.end_value, ld.angle):
                add("load", where, "the values and the angle must be finite")
            if ld.orientation not in (ANGLE_FROM_HORIZONTAL, ANGLE_TO_BOUNDARY) and ld.angle != 0.0:
                add("load", where, f"an angle with orientation {ld.orientation!r} does nothing "
                                   "(rule 7)")
        elif isinstance(ld, PointLoad):
            if ld.vertex not in vertices:
                add("load", where, f"{ld.vertex} is not a vertex of any boundary")
            if ld.orientation not in POINT_ORIENTATIONS:
                add("load", where, f"orientation {ld.orientation!r}: a point load is one of "
                                   f"{POINT_ORIENTATIONS} (a point has no boundary to be "
                                   "normal to)")
            if not _finite(ld.magnitude, ld.angle):
                add("load", where, "the magnitude and the angle must be finite")
            if ld.orientation != ANGLE_FROM_HORIZONTAL and ld.angle != 0.0:
                add("load", where, f"an angle with orientation {ld.orientation!r} does nothing "
                                   "(rule 7)")
        else:
            add("load", where, f"{type(ld).__name__} is not a load")
            continue
        if not _per_stage(ld.factors, n, _finite):
            add("load", where, f"needs one factor per stage ({n})")


def _mesh_problems(m: Model, add) -> None:
    mesh = m.mesh
    if mesh is None:
        return
    nn = len(mesh.nodes)
    if not all(_point(p) for p in mesh.nodes):
        add("mesh", "mesh", "a node is not two finite numbers")
    kinds = {len(e) for e in mesh.elements}
    if not mesh.elements or kinds - {3, 6, 4, 8} or len(kinds) != 1:
        add("mesh", "mesh", "the elements are not all of 3, all of 6, all of 4 or all of 8 "
                            "nodes")
    if any(not (_int(i) and 0 <= i < nn) for e in mesh.elements for i in e):
        add("mesh", "mesh", "an element has a node that does not exist")
    if len(mesh.element_region) != len(mesh.elements):
        add("mesh", "mesh", "one region per element is needed")
    if not isinstance(mesh.source, str) or not mesh.source:
        add("mesh", "mesh", "the fingerprint of its mesher input is missing")


def _solver_problems(m: Model, add) -> None:
    """The settings of the solution, judged by the engine's own rules."""
    s = m.solver
    if not isinstance(s, SolverSettings):
        add("solver", "solver", f"{s!r} is not the settings of the solution")
        return
    ints = (s.max_iterations, s.max_cuts, s.steps)
    if not (all(isinstance(v, int) and not isinstance(v, bool) for v in ints)
            and s.steps >= 1 and s.max_iterations >= 1 and s.max_cuts >= 0
            and isinstance(s.tolerance, (int, float)) and math.isfinite(s.tolerance)
            and s.tolerance > 0.0):
        add("solver", "solver", "needs steps >= 1, max_iterations >= 1, max_cuts >= 0 "
                                "and tolerance > 0")
    if s.factors is not None and s.automatic is not None:
        add("solver", "solver, steps", "the load factors or the automatic size, not both")
    elif s.factors is not None:
        if not isinstance(s.factors, (tuple, list)):
            add("solver", "solver, factors", f"{s.factors!r} is not a list of load factors")
        else:
            for why in _solver.factor_problems(s.factors):
                add("solver", "solver, factors", why)
    elif s.automatic is not None:
        if (not isinstance(s.automatic, (tuple, list)) or len(s.automatic) != 4
                or not all(isinstance(v, (int, float)) and not isinstance(v, bool)
                           for v in s.automatic)):
            add("solver", "solver, automatic", "needs four numbers: desired iterations, "
                                               "first, largest and smallest increment")
        else:
            for why in _solver.Automatic(*s.automatic).problems():
                add("solver", "solver, automatic", why)
    if not isinstance(s.line_search, bool):
        add("solver", "solver, line_search", f"{s.line_search!r} is not true or false")
    if not (isinstance(s.cpu_percent, int) and not isinstance(s.cpu_percent, bool)
            and 1 <= s.cpu_percent <= 100):
        add("solver", "solver, cpu_percent",
            f"{s.cpu_percent!r} is not a whole percentage from 1 to 100 (spec 009, D18)")
    if not isinstance(s.regularized, bool):
        add("solver", "solver, regularized", f"{s.regularized!r} is not true or false")
    k, n = s.regularized_kappa, s.regularized_relaxations
    if not (isinstance(k, (int, float)) and not isinstance(k, bool) and math.isfinite(k)
            and k > 0.0):
        add("solver", "solver, regularized_kappa", f"{k!r} is not a number > 0 (spec 011, D17)")
    if not (isinstance(n, int) and not isinstance(n, bool) and n >= 1):
        add("solver", "solver, regularized_relaxations",
            f"{n!r} is not a whole number >= 1 (spec 011, D18)")


def _ssr_problems(m: Model, add) -> None:
    """The strength reduction (spec 009): its settings by the engine's
    rules and their stage (``ssr``); its areas, simple polygons of one
    kind (``ssr_area``, D12)."""
    s = m.ssr
    if not isinstance(s, SsrSettings):
        add("ssr", "ssr", f"{s!r} is not the settings of the strength reduction")
        return
    if not isinstance(s.active, bool):
        add("ssr", "ssr, active", f"{s.active!r} is not true or false")
    if s.stage is not None and s.stage not in [st.id for st in m.stages]:
        add("ssr", "ssr, stage", f"the stage {s.stage!r} does not exist")
    if not (isinstance(s.max_trials, int) and not isinstance(s.max_trials, bool)):
        add("ssr", "ssr, max_trials", f"{s.max_trials!r} is not a whole number")
    else:
        for why in s.engine().problems():
            add("ssr", "ssr", why)
    kinds, ids = set(), set()
    for k, a in enumerate(m.ssr_areas):
        where = f"ssr area {a.id!r}"
        if not isinstance(a.id, str) or not a.id or a.id in ids:
            add("ssr_area", where, "an area needs an id of its own (a non-empty string)")
        ids.add(a.id)
        if a.kind not in SSR_AREA_KINDS:
            add("ssr_area", where, f"kind {a.kind!r} is not one of {SSR_AREA_KINDS}")
        else:
            kinds.add(a.kind)
        why = g.polygon_problem(a.vertices)
        if why:
            add("ssr_area", where, why)
    if len(kinds) > 1:
        add("ssr_area", "ssr areas", "areas of search and of exclusion are not mixed in a "
                                     "model (spec 009, D12)")


#: the water fields of a material and the methods they belong to: a value
#: given to a method that does not read it is an entry that does nothing
#: (rule 7)
#: the kind of the surface of a crack filled up to one (spec 041, D3)
CRACK_SURFACE_KINDS = {CRACK_WATER_TABLE: "water_table", CRACK_PIEZOMETRIC: "piezometric"}
_SURFACE_METHODS = (WATER_TABLE, PIEZOMETRIC)
_WATER_DEFAULTS = (("water_surfaces", (), _SURFACE_METHODS), ("hu", None, _SURFACE_METHODS),
                   ("auto_hu", False, _SURFACE_METHODS), ("ru", 0.0, (PORE_RU,)),
                   ("constant_u", 0.0, (PORE_CONSTANT,)),
                   # the suction of the flow (spec 018, D8): only the method fem has it
                   ("chi", "none", (PORE_FEM,)), ("chi_se", None, (PORE_FEM,)))


def _consolidation_problems(m: Model, add) -> None:
    """The coupling to the pore water (spec 019): the drainage of every
    material, its porosity and Kw (Kw needs n; n alone does nothing, rule 7),
    whether each stage is a consolidation, and theta."""
    for mat in m.materials:
        where = f"material {mat.id!r}" + (f" ({mat.name})" if mat.name else "")
        if mat.drainage not in DRAINAGES:
            add("consolidation", where, f"drainage {mat.drainage!r} is not one of {DRAINAGES}")
        if mat.porosity is not None and not (_finite(mat.porosity) and 0.0 < mat.porosity <= 1.0):
            add("consolidation", where, f"porosity {mat.porosity!r} is not in (0, 1]")
        if mat.fluid_bulk is not None and not (_finite(mat.fluid_bulk) and mat.fluid_bulk > 0.0):
            add("consolidation", where, f"Kw = {mat.fluid_bulk!r} is not > 0")
        if mat.fluid_bulk is not None and mat.porosity is None:
            add("consolidation", where, "Kw needs the porosity n: 1/M = n/Kw (spec 019, D7)")
        if mat.porosity is not None and mat.fluid_bulk is None:
            add("consolidation", where, "the porosity does nothing without Kw (rule 7): the "
                                        "water is incompressible")
    for k, s in enumerate(m.stages):
        if isinstance(s, Stage) and not isinstance(s.consolidation, bool):
            add("consolidation", f"stage {k} ({s.id!r})", "consolidation is true or false")
        if isinstance(s, Stage):
            where = f"stage {k} ({s.id!r})"
            if not _finite(s.initial_excess):
                add("consolidation", where, f"the initial excess {s.initial_excess!r} is not a "
                                            "finite number (kPa)")
            elif s.initial_excess != 0.0 and s.consolidation is not True:
                add("consolidation", where, "an initial excess of pore pressure does nothing in a "
                                            "stage that is not a consolidation (rule 7; spec 041, "
                                            "D6)")
    th = m.solver.theta if isinstance(m.solver, SolverSettings) else None
    if th is not None and not (_finite(th) and 0.5 <= th <= 1.0):
        add("consolidation", "solver, theta", f"theta {th!r} is not in [1/2, 1] (Zienkiewicz "
                                              "and Taylor 2000, Eq. 19.89)")


def _monotonic(xs) -> bool:
    steps = [b - a for a, b in zip(xs, xs[1:])]
    return all(s > 0.0 for s in steps) or all(s < 0.0 for s in steps)


def _water_problems(m: Model, add) -> None:
    """The water (spec 010): the surfaces (``water_surface``), the water of
    every material and of the model (``water``), the grid (``grid``)."""
    kinds: dict[str, str] = {}
    for s in m.water_surfaces:
        where = f"water surface {s.id!r}" + (f" ({s.name})" if s.name else "")
        if not isinstance(s.id, str) or not s.id or s.id in kinds:
            add("water_surface", where, "a water surface needs an id of its own (a non-empty "
                                        "string)")
        if s.kind not in WATER_SURFACE_KINDS:
            add("water_surface", where, f"kind {s.kind!r} is not one of {WATER_SURFACE_KINDS}")
        kinds[s.id] = s.kind
        if not (isinstance(s.vertices, tuple) and len(s.vertices) >= 2
                and all(_point(v) for v in s.vertices)):
            add("water_surface", where, "needs two vertices or more, each two finite numbers")
        elif not _monotonic([v[0] for v in s.vertices]):
            add("water_surface", where, "its x must grow (or fall) strictly from vertex to "
                                        "vertex: one level over each x")
    w = m.water
    if not isinstance(w, WaterSettings):
        add("water", "water", f"{w!r} is not the water settings")
        return
    if not (_finite(w.gamma_w) and w.gamma_w > 0.0):
        add("water", "water, gamma_w", f"{w.gamma_w!r} is not > 0")
    if not (_finite(w.default_hu) and 0.0 <= w.default_hu <= 1.0):
        add("water", "water, default_hu", f"{w.default_hu!r} is not in [0, 1]")
    if not isinstance(w.auto_hu, bool):
        add("water", "water, auto_hu", f"{w.auto_hu!r} is not true or false")
    n = len(m.stages)
    for mat in m.materials:
        where = f"material {mat.id!r}" + (f" ({mat.name})" if mat.name else "")
        method = mat.pore_pressure
        if method not in PORE_METHODS:
            add("water", where, f"pore pressure method {method!r} is not one of {PORE_METHODS}")
            continue
        for name, default, methods in _WATER_DEFAULTS:
            if method not in methods and getattr(mat, name) != default:
                add("water", where, f"{name} does nothing with the method {method!r} (rule 7)")
        if mat.chi not in CHI_METHODS:
            add("water", where, f"the method of chi {mat.chi!r} is not one of {CHI_METHODS}")
        elif mat.chi == "khalili":
            if not (_finite(mat.chi_se) and mat.chi_se > 0.0):
                add("water", where, f"se = {mat.chi_se!r} is not > 0 (Khalili's chi needs it, "
                                    "no default: spec 018, D9)")
        elif mat.chi_se is not None and method == PORE_FEM:
            add("water", where, f"se does nothing with the chi {mat.chi!r} (rule 7)")
        if method in _SURFACE_METHODS:
            if not _per_stage(mat.water_surfaces, n, lambda v: v is None or isinstance(v, str)):
                add("water", where, f"needs one water surface (an id or None) per stage ({n})")
            else:
                for sid in mat.water_surfaces:
                    if sid is not None and kinds.get(sid) != method:
                        add("water", where, f"{sid!r} is not a water surface of kind {method!r}")
                if all(sid is None for sid in mat.water_surfaces):
                    add("water", where, "has no water surface in any stage: the method does "
                                        "nothing (rule 7; spec 010, D11)")
            if mat.hu is not None and not (_finite(mat.hu) and 0.0 <= mat.hu <= 1.0):
                add("water", where, f"Hu = {mat.hu!r} is not in [0, 1]")
        if not isinstance(mat.auto_hu, bool) or not isinstance(mat.use_grid, bool) \
                or not isinstance(mat.use_sat_unit_weight, bool):
            add("water", where, "auto_hu, use_grid and use_sat_unit_weight are true or false")
        if not (_finite(mat.ru) and mat.ru >= 0.0):
            add("water", where, f"ru = {mat.ru!r} is not >= 0")
        if not (_finite(mat.constant_u) and mat.constant_u >= 0.0):
            add("water", where, f"the constant u {mat.constant_u!r} is not >= 0 (spec 010, D10: "
                                "no suction)")
        if mat.sat_unit_weight is not None and not (_finite(mat.sat_unit_weight)
                                                    and mat.sat_unit_weight >= 0.0):
            add("water", where, f"the saturated unit weight {mat.sat_unit_weight!r} is not >= 0")
        if mat.use_sat_unit_weight is True and mat.sat_unit_weight is None:
            add("water", where, "uses a saturated unit weight it does not give")
        for name in ("k", "kz"):
            value = getattr(mat, name)
            if value is not None and not (_finite(value) and value >= 0.0):
                add("water", where, f"{name} = {value!r} is not >= 0")
    g = w.grid
    if g is None:
        return
    if not isinstance(g, WaterGrid):
        add("grid", "water grid", f"{g!r} is not a grid of pressures")
        return
    if g.kind not in GRID_KINDS:
        add("grid", "water grid", f"kind {g.kind!r} is not one of {GRID_KINDS}")
    if g.interpolation not in GRID_INTERPOLATIONS:
        add("grid", "water grid", f"interpolation {g.interpolation!r} is not one of "
                                  f"{GRID_INTERPOLATIONS} (spec 010, D9)")
    if not g.points or not all(isinstance(p, tuple) and len(p) == 3 and _finite(*p)
                               for p in g.points):
        add("grid", "water grid", "needs one point or more, each three finite numbers "
                                  "(x, y, value)")


def hydraulic_problems(h: Hydraulic) -> list[str]:
    """What is wrong with a hydraulic property (spec 017, D4, D8), in
    words; empty when it is usable."""
    out = []
    if not isinstance(h, Hydraulic):
        return [f"{h!r} is not a hydraulic property"]
    if h.model not in K_PSI_MODELS:
        return [f"the function k(psi) {h.model!r} is not one of {K_PSI_MODELS}"]
    if h.model == "user":
        pts = h.user_curve
        if not (isinstance(pts, tuple) and len(pts) >= 2
                and all(isinstance(p, tuple) and len(p) == 2 and _finite(*p) for p in pts)):
            out.append("the table of the user needs two points or more, each (suction in kPa, "
                       "k in m/s)")
        elif not (all(b[0] > a[0] for a, b in zip(pts, pts[1:])) and pts[0][0] >= 0.0
                  and all(p[1] > 0.0 for p in pts)):
            out.append("the suctions of the table must grow from >= 0, and every k be > 0")
        if h.ks is not None:
            out.append("with the table of the user Ks is its first point: ks does nothing "
                       "(rule 7)")
    else:
        if h.user_curve:
            out.append("a table of the user does nothing with the function "
                       f"{h.model!r} (rule 7)")
        if not (h.ks is not None and _finite(h.ks) and h.ks > 0.0):
            out.append(f"Ks = {h.ks!r} is not > 0 (no default: it moves the flow)")
    if not (_finite(h.k2_k1) and h.k2_k1 > 0.0):
        out.append(f"K2/K1 = {h.k2_k1!r} is not > 0")
    if not _finite(h.angle):
        out.append(f"the angle of K1 {h.angle!r} is not a finite number")
    if not (_finite(h.kr_min) and 0.0 < h.kr_min <= 1.0):
        out.append(f"kr_min = {h.kr_min!r} is not in (0, 1]")
    own = K_PSI_PARAMETERS[h.model]
    for model, names in K_PSI_PARAMETERS.items():
        for name in names:
            value = getattr(h, name)
            if name not in own:
                if value is not None:
                    out.append(f"{name} does nothing with the function {h.model!r} (rule 7)")
            elif name == "vg_m":
                if value is not None and not (_finite(value) and 0.0 < value < 1.0):
                    out.append(f"vg_m = {value!r} is not in (0, 1)")
            elif value is None or not _finite(value) or value <= 0.0:
                out.append(f"{name} = {value!r} is not > 0 (the function {h.model!r} needs it)")
    if h.model == "van_genuchten" and h.vg_n is not None and _finite(h.vg_n) and h.vg_n <= 1.0:
        out.append(f"vg_n = {h.vg_n!r} is not > 1")
    # the retention and the storage (spec 018, D3, D4)
    for name in ("wc_sat", "wc_res", "wc_alpha", "wc_n", "mv"):
        value = getattr(h, name)
        if value is not None and not _finite(value):
            out.append(f"{name} = {value!r} is not a finite number")
    if h.model == "van_genuchten":
        for name in RETENTION_OWN:
            if getattr(h, name) is not None:
                out.append(f"{name} does nothing with the function 'van_genuchten', whose "
                           "alpha and n are those of the retention (spec 018, D3; rule 7)")
    if _finite(h.wc_sat) and not 0.0 < h.wc_sat <= 1.0:
        out.append(f"theta_s = {h.wc_sat!r} is not in (0, 1]")
    if _finite(h.wc_res) and not (h.wc_res >= 0.0 and (not _finite(h.wc_sat)
                                                       or h.wc_res < h.wc_sat)):
        out.append(f"theta_r = {h.wc_res!r} is not in [0, theta_s)")
    if _finite(h.wc_alpha) and h.wc_alpha <= 0.0:
        out.append(f"wc_alpha = {h.wc_alpha!r} is not > 0")
    if _finite(h.wc_n) and h.wc_n <= 1.0:
        out.append(f"wc_n = {h.wc_n!r} is not > 1")
    if _finite(h.mv) and h.mv < 0.0:
        out.append(f"mv = {h.mv!r} is not >= 0")
    if h.mv_source not in MV_SOURCES:
        out.append(f"the source of mv {h.mv_source!r} is not one of {MV_SOURCES}")
    elif h.mv_source == MV_ELASTICITY and h.mv is not None:
        out.append("mv does nothing when it comes from the elasticity of the material (rule 7; "
                   "spec 041, D5)")
    return out


def _flow_problems(m: Model, add) -> None:
    """The flow (spec 017): the hydraulic property of every material
    (``hydraulic``), the conditions (``flow_condition``), the settings
    (``flow``) and the discharge sections (``discharge_section``)."""
    n = len(m.stages)
    for mat in m.materials:
        where = f"material {mat.id!r}" + (f" ({mat.name})" if mat.name else "")
        if mat.hydraulic is not None:
            for message in hydraulic_problems(mat.hydraulic):
                add("hydraulic", where, message)
        # the flow without its hydraulic property is a model not finished, as one
        # without E: the flow refuses it, not the edit (spec 040, D19)
    vertices = _vertices(m)
    for k, c in enumerate(m.flow_conditions):
        where = f"flow condition {k}" + (f" ({c.name})" if c.name else "")
        if c.kind not in FLOW_KINDS:
            add("flow_condition", where, f"kind {c.kind!r} is not one of {FLOW_KINDS}")
            continue
        if (c.span is None) == (c.vertex is None):
            add("flow_condition", where, "needs a span or a vertex, one of the two")
        elif c.span is not None:
            _where_span(m, c.span, add, "flow_condition", where)
        elif c.vertex not in vertices:
            add("flow_condition", where, f"{c.vertex} is not a vertex of any boundary")
        if c.kind == INFILTRATION and c.span is None:
            add("flow_condition", where, "an infiltration goes on a span (spec 017, D5)")
        if c.kind == NODAL_FLOW and c.vertex is None:
            add("flow_condition", where, "a nodal flow goes at a vertex (spec 017, D5)")
        if not _per_stage(c.active, n, lambda v: isinstance(v, bool)):
            add("flow_condition", where, f"needs one active flag per stage ({n})")
        if c.kind in FLOW_VALUED:
            if not _per_stage(c.values, n, lambda v: _finite(v)):
                add("flow_condition", where, f"needs one value (a finite number) per stage ({n})")
        elif c.values:
            add("flow_condition", where, f"a condition {c.kind!r} has no value (rule 7)")
        if not isinstance(c.seepage_face, bool):
            add("flow_condition", where, "seepage_face is true or false")
        elif c.seepage_face and c.kind not in FLOW_FLUXES:
            add("flow_condition", where, "the box of the seepage face goes on a flux only "
                                         "(spec 017, D3; rule 7)")
    f = m.flow
    if not isinstance(f, FlowSettings):
        add("flow", "flow", f"{f!r} is not the settings of the flow")
    else:
        if not (_finite(f.tolerance) and f.tolerance > 0.0):
            add("flow", "flow, tolerance", f"{f.tolerance!r} is not > 0")
        if not (_int(f.max_iterations) and f.max_iterations >= 1):
            add("flow", "flow, max_iterations", f"{f.max_iterations!r} is not an integer >= 1")
        if not (_finite(f.relaxation) and 0.05 <= f.relaxation <= 1.0):
            add("flow", "flow, relaxation", f"{f.relaxation!r} is not in [0.05, 1] (the core's "
                                            "range)")
        if f.max_switches is not None and not (_int(f.max_switches) and f.max_switches >= 1):
            add("flow", "flow, max_switches", f"{f.max_switches!r} is not an integer >= 1 or "
                                              "None")
        # the transient flow (spec 018, D2, D5)
        if not isinstance(f.transient, bool):
            add("flow", "flow, transient", f"{f.transient!r} is not true or false")
        if f.initial not in FLOW_INITIALS:
            add("flow", "flow, initial", f"{f.initial!r} is not one of {FLOW_INITIALS}")
        elif f.initial == "pressure_head":
            if not _finite(f.initial_pressure_head):
                add("flow", "flow, initial_pressure_head",
                    f"{f.initial_pressure_head!r} is not a finite number (the initial field "
                    "'pressure_head' needs it)")
        elif f.initial_pressure_head is not None:
            add("flow", "flow, initial_pressure_head",
                f"does nothing with the initial field {f.initial!r} (rule 7)")
        if f.initial == "water_table":
            if not any(x.id == f.initial_surface and x.kind == "water_table"
                       for x in m.water_surfaces):
                add("flow", "flow, initial_surface",
                    f"{f.initial_surface!r} is not a water table of the model (the initial field "
                    "'water_table' needs one; spec 041, D18)")
        elif f.initial_surface is not None:
            add("flow", "flow, initial_surface",
                f"does nothing with the initial field {f.initial!r} (rule 7)")
        if not (_int(f.time_steps) and f.time_steps >= 0):
            add("flow", "flow, time_steps", f"{f.time_steps!r} is not an integer >= 0 (0: the "
                                            "core's automatic number)")
        if not (_int(f.step_iterations) and f.step_iterations >= 1):
            add("flow", "flow, step_iterations", f"{f.step_iterations!r} is not an integer >= 1")
    for k, d in enumerate(m.discharge_sections):
        where = f"discharge section {k}" + (f" ({d.name})" if d.name else "")
        if not (isinstance(d.vertices, tuple) and len(d.vertices) >= 2
                and all(_point(v) for v in d.vertices)):
            add("discharge_section", where, "needs two vertices or more, each two finite "
                                            "numbers")
        elif any(a == b for a, b in zip(d.vertices, d.vertices[1:])):
            add("discharge_section", where, "two consecutive vertices are the same point")


def reduced_joint_properties(m: Model) -> list[JointProperty]:
    """The joint properties whose strength the strength reduction reduces
    (spec 015, D11): marked, not elastic, and of a joint (conforming or
    XFEM), of an interface or of a pile. One that only the planes of a
    jointed rock have goes with the mark of its material (spec 025)."""
    used = {j.property for j in m.joints} | {x.shaft for x in m.piles}
    for x in m.interfaces:
        used |= {x.joint_plus, x.joint_minus}
    return [p for p in m.joint_properties
            if p.id in used and p.ssr and p.criterion != JOINT_ELASTIC]


def ssr_material_problems(m: Model) -> list[Problem]:
    """What the strength reduction cannot reduce, when it is done (spec
    009, RF-7; rule ``ssr_material``): a Hoek-Brown material marked (D9),
    or neither a plastic material that a region uses nor the property of a
    joint with a strength marked (``reduced_joint_properties``). Like a material
    without E (``translate``, ``material_incomplete``), it is not a problem
    of the model as a document (it is drawn, meshed and saved with it), but
    the calculation refuses it."""
    out: list[Problem] = []
    if m.ssr.active is not True:
        return out
    used = used_materials(m)
    marked = [x for x in m.materials if x.id in used and x.ssr and x.plastic]
    for x in marked:
        if x.law == HOEK_BROWN:
            out.append(Problem("ssr_material",
                               f"material {x.id!r}" + (f" ({x.name})" if x.name else ""),
                               "Hoek-Brown is not reduced (spec 009, D9): leave it unmarked"))
    if not marked and not reduced_joint_properties(m):
        out.append(Problem("ssr_material", "ssr", "no plastic material and no joint with a "
                                                  "strength in the model is marked: there is "
                                                  "nothing to reduce"))
    return out


def liner_section_problems(p: LinerProperty) -> list[str]:
    """What is wrong with the numbers of a liner's property (the engine's
    rules, beam.section_problems, on what is given; E and nu missing are the
    translation's to say, as a material's, spec 004, D16)."""
    from ..engine.reference import beam as _bm
    out = []
    if p.formulation not in FORMULATIONS:
        out.append(f"the formulation {p.formulation!r} is not one of {FORMULATIONS}")
    if p.formulation == GEOSYNTHETIC:
        return out + geosynthetic_problems(p)
    comps = []
    for c in p.components:
        if not all(v is None or _finite(v) for v in (c.E, c.nu, c.thickness, c.area, c.inertia,
                                                    c.tension, c.compression, c.unit_weight)):
            return out + ["its numbers are finite numbers or none"]
        comps.append(_bm.Component(c.E if c.E is not None else 1.0,
                                   c.nu if c.nu is not None else 0.0, c.thickness, c.area,
                                   c.inertia, c.tension, c.compression, c.unit_weight))
    section = _bm.Section(tuple(comps), p.formulation if p.formulation in FORMULATIONS
                          else _bm.EULER_BERNOULLI, p.layers)
    out.extend(why for why in _bm.section_problems(section) if "formulation" not in why)
    return out


def geosynthetic_problems(p: LinerProperty) -> list[str]:
    """A geosynthetic's numbers (spec 016, D5): J above 0 when given (None:
    still to give, as E of a material; the translation says it), its
    strength above 0 or none, its residual from 0 to its strength."""
    out = []
    j, t, r = p.tensile_stiffness, p.tensile_strength, p.tensile_residual
    if not all(v is None or _finite(v) for v in (j, t, r)):
        return ["its numbers are finite numbers or none"]
    if j is not None and not j > 0.0:
        out.append("its axial stiffness J is above 0")
    if t is not None and not t > 0.0:
        out.append("its strength in tension is above 0 (none: elastic)")
    if r is not None and (t is None or not 0.0 <= r <= t):
        out.append("its residual is from 0 to its strength, and needs one")
    return out


def _liner_problems(m: Model, add) -> None:
    """The liners (spec 013, D14): their properties, with unique ids and
    valid numbers; each liner on a span, with a property that exists,
    installed in one run of stages from its installation (and to its
    removal), hinges at vertices inside its span; none in axisymmetry
    (D12)."""
    seen = set()
    for x in m.liner_properties:
        where = f"liner property {x.id!r}" + (f" ({x.name})" if x.name else "")
        if not isinstance(x.id, str) or not x.id or x.id in seen:
            add("liner_property", where, "needs an id of its own")
        seen.add(x.id)
        for why in liner_section_problems(x):
            add("liner_property", where, why)
        # spec 030 (D9): the expansion of its beams, finite; a geosynthetic has none
        if not _finite(x.expansion):
            add("liner_property", where, f"its thermal expansion {x.expansion!r} is not a "
                                         "finite number (1/C)")
        elif x.expansion and x.tensile_stiffness is not None:
            add("liner_property", where, "a geosynthetic does not expand (spec 030, D9): its "
                                         "thermal expansion is 0")
    n = len(m.stages)
    if m.liners and m.analysis == AXISYMMETRIC:
        add("liner", "model", "liners in axisymmetry are out of spec 013 (D12)")
    for k, ln in enumerate(m.liners):
        where = f"liner {k}" + (f" ({ln.name})" if ln.name else "")
        if m.liner_property(ln.property) is None:
            add("liner", where, f"property {ln.property!r} does not exist")
        _where_span(m, ln.span, add, "liner", where)
        if not _per_stage(ln.installed, n, lambda v: isinstance(v, bool)):
            add("liner", where, f"needs one flag per stage ({n}): whether it is installed")
        else:
            runs = sum(1 for i, v in enumerate(ln.installed)
                       if v and (i == 0 or not ln.installed[i - 1]))
            if runs != 1:
                add("liner", where, "is installed in one run of stages: from its installation "
                                    "to its removal (spec 013, D9)")
        b = m.boundary(ln.span.boundary) if isinstance(ln.span, Span) else None
        indices = span_indices(b, ln.span) if b is not None else None
        if indices is not None:
            inside = {b.vertices[(i + 1) % len(b.vertices)] for i in indices[:-1]}
            for h in ln.hinges:
                if h not in inside:
                    add("liner", where, f"the hinge {h} is not a vertex inside its span")


def bolt_property_problems(p: BoltProperty) -> list[str]:
    """What is wrong with the numbers of a bolt property (spec 014): its
    kind; E > 0; a diameter or an area above 0 (one of the two); the
    capacity and the residual, both or neither, 0 <= residual <= capacity;
    the spacing above 0; an interface stiffness above 0 exactly for the
    kinds with one, its strength above 0 or none; the bonded length of a
    tieback inside it (checked per bolt) or its percent in (0, 100); the
    pretension, from 0, only for the kinds that take it and not above the
    capacity."""
    out = []
    if p.kind not in BOLT_KINDS:
        return [f"the kind {p.kind!r} is not one of {BOLT_KINDS}"]
    numbers = (p.E, p.diameter, p.area, p.capacity, p.residual, p.spacing, p.bond_stiffness,
               p.bond_strength, p.bonded_length, p.bonded_percent, p.pretension)
    if not all(v is None or _finite(v) for v in numbers):
        return ["its numbers are finite numbers or none"]
    if not (p.E is not None and p.E > 0.0):
        out.append("E is a number above 0")
    if (p.diameter is None) == (p.area is None):
        out.append("a diameter or an area (one of the two)")
    elif (p.diameter or p.area) <= 0.0:
        out.append("the diameter or the area is a number above 0")
    if (p.capacity is None) != (p.residual is None):
        out.append("the capacity and the residual go together (none: elastic)")
    elif p.capacity is not None and not (p.capacity > 0.0 and 0.0 <= p.residual <= p.capacity):
        out.append("the capacity is above 0 and the residual from 0 to it")
    if not p.spacing > 0.0:
        out.append("the spacing out of the plane is a number above 0")
    if p.kind in BONDED_KINDS:
        if not (p.bond_stiffness is not None and p.bond_stiffness > 0.0):
            out.append("a bolt with an interface needs its stiffness, above 0")
        if p.bond_strength is not None and not p.bond_strength > 0.0:
            out.append("the strength of the interface is above 0 or none")
    elif p.bond_stiffness is not None or p.bond_strength is not None:
        out.append(f"a {p.kind} bolt has no interface: no stiffness or strength of it")
    if p.kind == TIEBACK:
        if p.bonded_length is not None and not p.bonded_length > 0.0:
            out.append("the bonded length is above 0")
        if not 0.0 < p.bonded_percent < 100.0:
            out.append("the bonded percent is above 0 and below 100")
    if not p.pretension >= 0.0:
        out.append("the pretension is a number from 0")
    elif p.pretension > 0.0:
        if p.kind not in TENSIONED_KINDS:
            out.append(f"a {p.kind} bolt takes no pretension (spec 014, D5)")
        elif p.capacity is not None and p.pretension > p.capacity:
            out.append("the pretension is above the capacity")
    if not (isinstance(p.plate, bool) and isinstance(p.constant_force, bool)):
        out.append("the plate and the mode of the pretension are true or false")
    return out


def bonded_fraction(p: BoltProperty, length: float) -> float:
    """The fraction of a tieback's ``length`` bonded, from its tail."""
    if p.bonded_length is not None:
        return p.bonded_length / length
    return p.bonded_percent / 100.0


def _bolt_problems(m: Model, add) -> None:
    """The bolts (spec 014, D14): their properties, with unique ids and
    valid numbers; each bolt with a property that exists, a head and a
    tail apart, installed in one run of stages; a pull-out force only on a
    bolt with an interface and no plate, with a factor per stage; the
    bonded length of a tieback inside it; none in axisymmetry (D12)."""
    seen = set()
    for x in m.bolt_properties:
        where = f"bolt property {x.id!r}" + (f" ({x.name})" if x.name else "")
        if not isinstance(x.id, str) or not x.id or x.id in seen:
            add("bolt_property", where, "needs an id of its own")
        seen.add(x.id)
        for why in bolt_property_problems(x):
            add("bolt_property", where, why)
    n = len(m.stages)
    if m.bolts and m.analysis == AXISYMMETRIC:
        add("bolt", "model", "bolts in axisymmetry are out of spec 014 (D12)")
    for k, b in enumerate(m.bolts):
        where = f"bolt {k}" + (f" ({b.name})" if b.name else "")
        p = m.bolt_property(b.property)
        if p is None:
            add("bolt", where, f"property {b.property!r} does not exist")
        if not (_point(b.head) and _point(b.tail)):
            add("bolt", where, "its head and its tail are two numbers each")
            continue
        length = math.dist(b.head, b.tail)
        if length <= 1e-9 * max(1.0, *map(abs, b.head + b.tail)):
            add("bolt", where, "its head and its tail are at the same place")
        if not _per_stage(b.installed, n, lambda v: isinstance(v, bool)):
            add("bolt", where, f"needs one flag per stage ({n}): whether it is installed")
        elif sum(1 for i, v in enumerate(b.installed) if v and (i == 0 or not b.installed[i - 1])) != 1:
            add("bolt", where, "is installed in one run of stages: from its installation to "
                               "its removal (spec 014, D8)")
        if not _finite(b.pull):
            add("bolt", where, "the pull-out force is a number")
        elif b.pull != 0.0:
            if p is not None and not (p.kind == INTERFACE and not p.plate):
                add("bolt", where, "a pull-out force needs a bolt with an interface and no "
                                   "plate (spec 014, D9)")
            if not _per_stage(b.pull_factors, n, _finite):
                add("bolt", where, f"needs one factor of its pull-out force per stage ({n})")
        if p is not None and p.kind == TIEBACK and p.bonded_length is not None \
                and length > 0.0 and not p.bonded_length < length:
            add("bolt", where, "the bonded length of its tieback is not below its length")


def joint_law(p: JointProperty):
    """The engine's law of a joint property (spec 015): radians, the same
    kPa and kPa/m."""
    from ..engine.reference import joint as _jt
    r, closure = math.radians, p.max_closure
    if p.criterion == JOINT_MOHR_COULOMB:
        rest = ((p.residual_cohesion, r(p.residual_phi), p.residual_tension) if p.residual
                else (None, None, None))
        return _jt.JointLaw(p.kn, p.ks, _jt.MOHR_COULOMB, p.cohesion, r(p.phi), r(p.psi),
                            p.tension, *rest, ssr=p.ssr, max_closure=closure)
    if p.criterion == JOINT_BARTON_BANDIS:
        return _jt.JointLaw(p.kn, p.ks, _jt.BARTON_BANDIS, psi=r(p.psi), jrc=p.jrc, jcs=p.jcs,
                            phi_r=r(p.phi_r), max_angle=r(p.max_angle), residual=p.residual,
                            ssr=p.ssr, max_closure=closure)
    return _jt.JointLaw(p.kn, p.ks, ssr=p.ssr, max_closure=closure)


def joint_property_problems(p: JointProperty) -> list[str]:
    """What is wrong with the numbers of a joint property (spec 015): those
    of its law in the engine, in the user's words."""
    from ..engine.reference import joint as _jt
    if p.criterion not in JOINT_CRITERIA:
        return [f"the criterion {p.criterion!r} is not one of {JOINT_CRITERIA}"]
    numbers = (p.kn, p.ks, p.cohesion, p.phi, p.psi, p.tension, p.residual_cohesion,
               p.residual_phi, p.residual_tension, p.jrc, p.jcs, p.phi_r, p.max_angle)
    if not _finite(*numbers) or not (p.max_closure is None or _finite(p.max_closure)):
        return ["its values are numbers"]
    out = []
    if p.max_closure is not None and p.kn == 0.0:
        out.append("a largest closure with no normal stiffness would do nothing (rule 7)")
    for flag in (p.residual, p.ssr):
        if not isinstance(flag, bool):
            out.append("its marks are true or false")
    # spec 035 (D3): the heat
    insulation = getattr(p, "insulation", "none")
    conductance = getattr(p, "conductance", None)
    if insulation not in JOINT_INSULATIONS:
        out.append(f"its insulation {insulation!r} is not one of {JOINT_INSULATIONS}")
    elif insulation == "conductance":
        if conductance is None or not (_finite(conductance) and conductance >= 0.0):
            out.append("a joint that lets the heat cross through a conductance needs it, >= 0 "
                       "(W/m2/C; no default)")
    elif conductance is not None:
        out.append("its conductance would do nothing: only a joint whose insulation is "
                   "'conductance' takes it (rule 7)")
    return out + _jt.law_problems(joint_law(p))


def _xfem_joint_problems(m: Model, add, kinds) -> None:
    """The XFEM joints (spec 031, D1, D16): the flag true or false; with
    triangles; with no bolts; not crossing nor touching a joint that the mesh
    follows, an interface or a pile (their crossing has no source)."""
    xfem = [k for k, j in enumerate(m.joints) if getattr(j, "xfem", False) is True]
    for k, j in enumerate(m.joints):
        if not isinstance(getattr(j, "xfem", False), bool):
            add("joint", f"joint {k}", "whether it is XFEM is true or false")
    for x in m.joint_networks:
        if not isinstance(getattr(x, "xfem", False), bool):
            add("joint_network", f"joint network {x.id!r}", "whether it is XFEM is true or false")
    if not xfem:
        return
    if m.mesh_settings.nodes_per_element in (4, 8):
        add("joint", "model", "XFEM joints need triangles of three or six nodes (spec 031, D1)")
    if m.bolts:
        add("joint", "model", "XFEM joints with bolts are out of spec 031 (D1)")
    if m.statistics.active:
        add("joint", "model", "XFEM joints with the probabilistic analysis are out of spec 031 "
                              "(D1): its points vary from element to element")
    from shapely.geometry import LineString
    others = []
    for k, j in enumerate(m.joints):
        b = kinds.get(j.boundary)
        if k not in xfem and b is not None and len(b.vertices) >= 2:
            others.append((f"joint {k}", LineString(b.vertices)))
    for kind, items in (("interface", m.interfaces), ("pile", m.piles)):
        for k, x in enumerate(items):
            b = kinds.get(x.boundary)
            if b is not None and len(b.vertices) >= 2:
                others.append((f"{kind} {k}", LineString(b.vertices)))
    for k in xfem:
        b = kinds.get(m.joints[k].boundary)
        if b is None or len(b.vertices) < 2:
            continue
        line = LineString(b.vertices)
        for name, other in others:
            if line.intersects(other):
                add("joint", f"joint {k}", f"an XFEM joint meets {name}, which the mesh follows: "
                                           "out of spec 031 (D16)")


def _joint_problems(m: Model, add) -> None:
    """The joints (spec 015, D9, D10): their properties, with unique ids and
    valid numbers; each joint on a boundary of kind joint (one joint per
    such boundary and one such boundary per joint), with a property that
    exists, its ends true or false, installed from one stage to the last
    and slipping from one stage on inside them; the networks, on a closed
    boundary, with a spacing and a length above 0, a bridge from 0 and a
    shift in [0, 1); none in axisymmetry (D14)."""
    seen = set()
    for x in m.joint_properties:
        where = f"joint property {x.id!r}" + (f" ({x.name})" if x.name else "")
        if not isinstance(x.id, str) or not x.id or x.id in seen:
            add("joint_property", where, "needs an id of its own")
        seen.add(x.id)
        for why in joint_property_problems(x):
            add("joint_property", where, why)
    n = len(m.stages)
    if m.joints and m.analysis == AXISYMMETRIC:
        add("joint", "model", "joints in axisymmetry are out of spec 015 (D14)")
    kinds = {b.id: b for b in m.boundaries}
    used = set()
    flags = lambda v: isinstance(v, bool)
    _xfem_joint_problems(m, add, kinds)
    for k, j in enumerate(m.joints):
        b = kinds.get(j.boundary)
        where = f"joint {k}" + (f" ({b.name})" if b is not None and b.name else "")
        if b is None or b.kind != JOINT:
            add("joint", where, f"boundary {j.boundary!r} is not a boundary of kind joint")
        elif j.boundary in used:
            add("joint", where, f"boundary {j.boundary!r} has two joints")
        used.add(j.boundary)
        if m.joint_property(j.property) is None:
            add("joint", where, f"property {j.property!r} does not exist")
        if not (isinstance(j.open_start, bool) and isinstance(j.open_end, bool)):
            add("joint", where, "whether each end is open is true or false")
        if not (_per_stage(j.installed, n, flags) and _per_stage(j.slips, n, flags)):
            add("joint", where, f"needs two flags per stage ({n}): installed, and slipping")
            continue
        if True in j.installed and not all(j.installed[j.installed.index(True):]):
            add("joint", where, "is installed from one stage to the last: a joint is not taken "
                                "out (spec 015, D7)")
        if any(s and not i for s, i in zip(j.slips, j.installed)) or (
                True in j.slips and not all(j.slips[j.slips.index(True):])):
            add("joint", where, "slips from one stage on, in the stages it is installed in")
        if j.network and not any(x.id == j.network for x in m.joint_networks):
            add("joint", where, f"network {j.network!r} does not exist")
    lines = {x.boundary for x in (*m.interfaces, *m.piles)}
    for b in m.boundaries:
        if b.kind == JOINT and b.id not in used and b.id not in lines:
            add("joint", boundary_name(b), "a boundary of kind joint with no joint, interface "
                                           "or pile on it")
    ids = set()
    for x in m.joint_networks:
        where = f"joint network {x.id!r}"
        if not isinstance(x.id, str) or not x.id or x.id in ids:
            add("joint_network", where, "needs an id of its own")
        ids.add(x.id)
        region = kinds.get(x.region)
        if region is None or not region.closed:
            add("joint_network", where, f"boundary {x.region!r} is not a closed boundary")
        if m.joint_property(x.property) is None:
            add("joint_network", where, f"property {x.property!r} does not exist")
        if not (_finite(x.angle, x.spacing, x.bridge, x.shift) and _point(x.origin)):
            add("joint_network", where, "its values are numbers")
            continue
        if not x.spacing > 0.0:
            add("joint_network", where, "the spacing is above 0")
        if x.length is not None and not (_finite(x.length) and x.length > 0.0):
            add("joint_network", where, "the length is above 0 (None: infinite)")
        if not x.bridge >= 0.0 or not 0.0 <= x.shift < 1.0:
            add("joint_network", where, "the bridge is from 0 and the shift from 0 to below 1")
        if not (_per_stage(x.installed, n, flags) and _per_stage(x.slips, n, flags)):
            add("joint_network", where, f"needs two flags per stage ({n})")


def _line_problems(m: Model, add) -> None:
    """The structural interfaces and the piles (spec 016, D4, D7, D9, D13):
    each on a boundary of kind joint of its own (no joint on it), with the
    properties that exist (a pile's section of beams), installed from one
    stage to the last; a pile open, with its numbers; the infinite boundary
    with its pole; none of it in axisymmetry."""
    n = len(m.stages)
    kinds = {b.id: b for b in m.boundaries}
    taken = {j.boundary for j in m.joints}
    flags = lambda v: isinstance(v, bool)
    lines = [("interface", k, x, x.boundary) for k, x in enumerate(m.interfaces)]
    lines += [("pile", k, x, x.boundary) for k, x in enumerate(m.piles)]
    if lines and m.analysis == AXISYMMETRIC:
        add("interface", "model", "interfaces and piles in axisymmetry are out of spec 016")
    for rule, k, x, bid in lines:
        b = kinds.get(bid)
        where = f"{rule} {k}" + (f" ({x.name})" if x.name else "")
        if b is None or b.kind != JOINT:
            add(rule, where, f"boundary {bid!r} is not a boundary of kind joint")
        elif bid in taken:
            add(rule, where, f"boundary {bid!r} has a joint or another interface or pile")
        taken.add(bid)
        if not _per_stage(x.installed, n, flags):
            add(rule, where, f"needs one flag per stage ({n}): whether it is installed")
        elif True not in x.installed or not all(x.installed[x.installed.index(True):]):
            add(rule, where, "is installed from one stage to the last: it is not taken out "
                             "(spec 016, D9)")
        if rule == "interface":
            if m.liner_property(x.liner) is None:
                add(rule, where, f"liner property {x.liner!r} does not exist")
            for side in (x.joint_plus, x.joint_minus):
                if side and m.joint_property(side) is None:
                    add(rule, where, f"joint property {side!r} does not exist")
            if not (isinstance(x.open_start, bool) and isinstance(x.open_end, bool)):
                add(rule, where, "whether each end is open is true or false")
            continue
        sec = m.liner_property(x.section)
        if sec is None or sec.formulation not in BEAM_FORMULATIONS:
            add(rule, where, f"section {x.section!r} is not a liner property of beams")
        elif any(c.tension is not None for c in sec.components):
            add(rule, where, "the section of a pile is elastic: it is given per pile and divided "
                             "by its spacing, and a plastic one is layered per metre (spec 016, D7)")
        if m.joint_property(x.shaft) is None:
            add(rule, where, f"joint property {x.shaft!r} does not exist")
        if b is not None and b.closed:
            add(rule, where, "the line of a pile is open: its head and its tip")
        if not (_finite(x.spacing, x.diameter, x.tip_stiffness) and x.spacing > 0.0
                and x.diameter > 0.0 and x.tip_stiffness >= 0.0):
            add(rule, where, "its spacing and its diameter are above 0 and its tip stiffness "
                             "from 0")
        for name, v in (("perimeter", x.perimeter), ("tip area", x.tip_area)):
            if v is not None and not (_finite(v) and v > 0.0):
                add(rule, where, f"its {name} is above 0 (none: that of its diameter)")
        if x.tip_resistance is not None and not (_finite(x.tip_resistance)
                                                 and x.tip_resistance > 0.0
                                                 and x.tip_stiffness > 0.0):
            add(rule, where, "a tip has its resistance above 0 and its stiffness above 0")
        if not isinstance(x.open_head, bool):
            add(rule, where, "whether its head is open is true or false")
        if not _per_stage(x.head_loads, n, lambda v: isinstance(v, tuple) and len(v) == 2
                          and _finite(*v)):
            add(rule, where, f"needs its head force (fx, fy) in every stage ({n})")
    infinite = (m.default_restraint == INFINITE
                or any(c.kind == INFINITE for c in m.conditions))
    if m.infinite_pole is not None and not _point(m.infinite_pole):
        add("infinite", "model", "the pole is two finite numbers")
    if infinite and m.analysis == AXISYMMETRIC:
        add("infinite", "model", "an infinite boundary in axisymmetry is out of spec 016")


def problems(m: Model) -> list[Problem]:
    """Every problem of the model as a document, in the order found (empty
    when valid). The regions are checked when the rest allows it."""
    out: list[Problem] = []
    add = lambda rule, where, message: out.append(Problem(rule, where, message))
    if m.analysis not in ANALYSES:
        add("analysis", "model", f"analysis {m.analysis!r} is not one of {ANALYSES}")
    if m.units not in SYSTEMS:
        add("units", "model", f"unit system {m.units!r} is not one of {tuple(SYSTEMS)} "
                              "(D5: an unknown one is an error, not replaced)")
    if m.time_unit not in TIME_UNITS:
        add("units", "model", f"unit of time {m.time_unit!r} is not one of {tuple(TIME_UNITS)}")
    if m.permeability_unit not in PERMEABILITY_UNITS:
        add("units", "model", f"unit of permeability {m.permeability_unit!r} is not one of "
                              f"{tuple(PERMEABILITY_UNITS)}")
    _boundary_problems(m, add)
    _material_problems(m, add)
    _stage_problems(m, add)
    _assignment_problems(m, add)
    _field_problems(m, add)
    _condition_problems(m, add)
    _load_problems(m, add)
    _mesh_problems(m, add)
    _solver_problems(m, add)
    if not out:
        from . import regions
        out.extend(regions.problems(m))
    _ssr_problems(m, add)
    _water_problems(m, add)
    _flow_problems(m, add)
    _consolidation_problems(m, add)
    _liner_problems(m, add)
    _bolt_problems(m, add)
    _joint_problems(m, add)
    _line_problems(m, add)
    _quadrilateral_problems(m, add)
    _anisotropic_model_problems(m, add)
    _duncan_chang_model_problems(m, add)
    _cam_clay_model_problems(m, add)
    _strain_hardening_model_problems(m, add)
    _hardening_soil_model_problems(m, add)
    _jointed_rock_model_problems(m, add)
    _ubiquitous_problems(m, add)
    _statistics_problems(m, add)
    _dynamic_problems(m, add)
    _thermal_problems(m, add)
    _annotation_problems(m, add)
    return out


def _annotation_problems(m: Model, add) -> None:
    """The annotations (spec 037, D17): a kind this version knows, its
    number of points, each two finite numbers, a text where it is one, a
    colour of the form #rrggbb and a size > 0."""
    for k, a in enumerate(m.annotations):
        where = f"annotation {k}"
        if a.kind not in ANNOTATION_KINDS:
            add("annotation", where, f"kind {a.kind!r} is not one of {ANNOTATION_KINDS}")
            continue
        n = ANNOTATION_POINTS[a.kind]
        if not (isinstance(a.points, tuple) and len(a.points) == n
                and all(_point(v) for v in a.points)):
            add("annotation", where, f"a {a.kind} has {n} point(s), each two finite numbers")
        elif n == 2 and a.points[0] == a.points[1]:
            add("annotation", where, "its two points are the same")
        if a.kind == ANNOTATION_TEXT and not (isinstance(a.text, str) and a.text.strip()):
            add("annotation", where, "a text annotation needs its text")
        if not (isinstance(a.colour, str) and len(a.colour) == 7 and a.colour[0] == "#"
                and all(c in "0123456789abcdefABCDEF" for c in a.colour[1:])):
            add("annotation", where, f"colour {a.colour!r} is not of the form #rrggbb")
        if not (_finite(a.size) and a.size > 0):
            add("annotation", where, f"size {a.size!r} is not a number > 0")


def _thermal_problems(m: Model, add) -> None:
    """The thermal analysis (spec 029): ``thermal.problems``."""
    from . import thermal as _th
    for where, why in _th.problems(m):
        add("thermal", where, why)


def _dynamic_problems(m: Model, add) -> None:
    """The dynamic analysis (spec 028): ``dynamic.problems``."""
    from . import dynamic as _dy
    for where, why in _dy.problems(m):
        add("dynamic", where, why)


def _family_problems(m: Model, families, where: str, add, rule: str) -> None:
    """The families of a jointed rock or of the post-process (spec 025, D3,
    D6, D7): a tuple of up to three, each a finite inclination and a joint
    property that exists and has a strength."""
    if not isinstance(families, tuple):
        add(rule, where, f"{families!r} is not a list of families")
        return
    if len(families) > MAX_FAMILIES:
        add(rule, where, f"{len(families)} families: at most {MAX_FAMILIES} (spec 025, D3)")
    for k, f in enumerate(families):
        w = f"{where}, family {k + 1}"
        if not isinstance(f, JointFamily):
            add(rule, w, f"{f!r} is not a family (an inclination and a joint property)")
            continue
        if not _finite(f.inclination):
            add(rule, w, f"the inclination {f.inclination!r} is not a finite number")
        p = m.joint_property(f.property) if isinstance(f.property, str) else None
        if p is None:
            add(rule, w, f"the joint property {f.property!r} does not exist")
        elif p.criterion == JOINT_ELASTIC:
            add(rule, w, f"the joint property {f.property!r} is elastic: its planes need a "
                         "strength (Mohr-Coulomb or Barton-Bandis; spec 025, D7)")


def _jointed_rock_model_problems(m: Model, add) -> None:
    """What a jointed rock cannot have (spec 025, D14, D15, D20): a law that
    is not a matrix, axisymmetry, a variation with depth, the undrained
    coupling, a model with consolidation; and its families."""
    jointed = [mat for mat in m.materials if isinstance(mat, Material) and mat.families]
    for mat in m.materials:
        if isinstance(mat, Material) and not isinstance(mat.families, tuple):
            add("jointed_rock", f"material {mat.id!r}", f"{mat.families!r} is not a list of "
                                                        "families")
    if not jointed:
        return
    for mat in jointed:
        where = f"material {mat.id!r}" + (f" ({mat.name})" if mat.name else "")
        _family_problems(m, mat.families, where, add, "jointed_rock")
        if mat.law not in JOINTED_LAWS:
            add("jointed_rock", where, f"the law {mat.law!r} cannot be the matrix of a jointed "
                                       f"rock: one of {JOINTED_LAWS} (spec 025, D11)")
        if mat.variations:
            add("jointed_rock", where, "a jointed rock does not vary with depth: not validated "
                                       "(spec 025, D15)")
        if mat.drainage == UNDRAINED:
            add("jointed_rock", where, "a jointed rock cannot be undrained: the law is validated "
                                       "drained only (spec 025, D15)")
    if m.analysis == AXISYMMETRIC:
        add("jointed_rock", "analysis", "a jointed rock in axisymmetry: a family of inclined "
                                        "planes is not axisymmetric (spec 025, D14)")
    if any(isinstance(s, Stage) and s.consolidation is True for s in m.stages):
        add("jointed_rock", "stages", "a consolidation with a jointed rock: the law is "
                                      "validated drained only (spec 025, D15)")


def _statistics_problems(m: Model, add) -> None:
    """The probabilistic analysis (spec 027, D15): ``statistics.problems``."""
    from . import statistics as _st
    for where, why in _st.problems(m):
        add("statistics", where, why)


def sample_problems(m: Model) -> list[Problem]:
    """What a sample of the probabilistic analysis may break (spec 027,
    D6, D15): the rules of its materials, of its joint properties and of
    its field stress, the objects a random variable changes; cheap, so that
    every point of the point estimates is checked before computing."""
    out: list[Problem] = []
    add = lambda rule, where, message: out.append(Problem(rule, where, message))
    _material_problems(m, add)
    _field_problems(m, add)
    for x in m.joint_properties:
        where = f"joint property {x.id!r}" + (f" ({x.name})" if x.name else "")
        for why in joint_property_problems(x):
            add("joint_property", where, why)
    return out


def _ubiquitous_problems(m: Model, add) -> None:
    """The post-process of ubiquitous joints (spec 025, D21): its families,
    and its choice true or false."""
    u = m.ubiquitous
    if not isinstance(u, Ubiquitous):
        add("ubiquitous", "ubiquitous joints", f"{u!r} is not the post-process of ubiquitous "
                                               "joints")
        return
    _family_problems(m, u.families, "ubiquitous joints", add, "ubiquitous")
    if not isinstance(u.rock, bool):
        add("ubiquitous", "ubiquitous joints", "joints and rock is true or false")


def _strain_hardening_model_problems(m: Model, add) -> None:
    """What a hardening-softening material cannot have (spec 024, D13, D14):
    a variation with depth, the undrained coupling, a model with
    consolidation, and the strength reduction."""
    sh = [mat for mat in m.materials if mat.law == STRAIN_HARDENING]
    if not sh:
        return
    for mat in sh:
        where = f"material {mat.id!r}" + (f" ({mat.name})" if mat.name else "")
        if mat.variations:
            add("strain_hardening", where, "a hardening-softening material does not vary with "
                                           "depth: not validated (spec 024, D14)")
        if mat.drainage == UNDRAINED:
            add("strain_hardening", where, "a hardening-softening material cannot be undrained: "
                                           "the law is validated drained only (spec 024, D14)")
    if any(isinstance(s, Stage) and s.consolidation is True for s in m.stages):
        add("strain_hardening", "stages", "a consolidation with a hardening-softening material: "
                                          "the law is validated drained only (spec 024, D14)")
    if isinstance(m.ssr, SsrSettings) and m.ssr.active is True:
        add("strain_hardening", "ssr", "the strength reduction with a hardening-softening "
                                       "material: no source says what to reduce (spec 024, "
                                       "D13)")


def _hardening_soil_model_problems(m: Model, add) -> None:
    """What a Hardening Soil material cannot have (spec 026, D15): a variation
    with depth, the undrained coupling, a model with consolidation, and the
    strength reduction of a material marked for it."""
    hs = [mat for mat in m.materials if mat.law == HARDENING_SOIL]
    if not hs:
        return
    for mat in hs:
        where = f"material {mat.id!r}" + (f" ({mat.name})" if mat.name else "")
        if mat.variations:
            add("hardening_soil", where, "a Hardening Soil material does not vary with depth: "
                                         "its stiffness already follows sigma_3 (spec 026, D15)")
        if mat.drainage == UNDRAINED:
            add("hardening_soil", where, "a Hardening Soil material cannot be undrained: the law "
                                         "is validated drained only (spec 026, D15)")
        if isinstance(m.ssr, SsrSettings) and m.ssr.active is True and mat.ssr:
            add("hardening_soil", where, "the strength reduction of a Hardening Soil material: no "
                                         "source says what to reduce; take it out of the "
                                         "reduction (spec 026, D15)")
    if any(isinstance(s, Stage) and s.consolidation is True for s in m.stages):
        add("hardening_soil", "stages", "a consolidation with a Hardening Soil material: the law "
                                        "is validated drained only (spec 026, D15)")


def _cam_clay_model_problems(m: Model, add) -> None:
    """What a Cam-Clay material cannot have (spec 023, D13, D14): a variation
    with depth, the undrained coupling, a model with consolidation or with an
    infinite boundary, and the strength reduction."""
    cc = [mat for mat in m.materials if mat.law == CAM_CLAY]
    if not cc:
        return
    for mat in cc:
        where = f"material {mat.id!r}" + (f" ({mat.name})" if mat.name else "")
        if mat.variations:
            add("cam_clay", where, "a Cam-Clay material does not vary with depth: its stiffness "
                                   "already follows p' (spec 023, D14)")
        if mat.drainage == UNDRAINED:
            add("cam_clay", where, "a Cam-Clay material cannot be undrained: the law is "
                                   "validated drained only (spec 023, D14)")
    if any(isinstance(s, Stage) and s.consolidation is True for s in m.stages):
        add("cam_clay", "stages", "a consolidation with a Cam-Clay material: the law is validated "
                                  "drained only (spec 023, D14)")
    if m.default_restraint == INFINITE or any(c.kind == INFINITE for c in m.conditions):
        add("cam_clay", "model", "an infinite boundary with a Cam-Clay material: the infinite "
                                 "elements take a constant E and nu (spec 016; spec 023, D14)")
    if isinstance(m.ssr, SsrSettings) and m.ssr.active is True:
        add("cam_clay", "ssr", "the strength reduction with a Cam-Clay material: it has no c or "
                               "phi, and reducing M has no source here (spec 023, D13)")


def _duncan_chang_model_problems(m: Model, add) -> None:
    """What a Duncan-Chang material cannot have (spec 022, D29): a variation
    with depth, the undrained coupling (the source's undrained case is in
    total stress, a material like any other), a model with consolidation or
    with an infinite boundary, and the strength reduction."""
    dc = [mat for mat in m.materials if mat.law == DUNCAN_CHANG]
    if not dc:
        return
    for mat in dc:
        where = f"material {mat.id!r}" + (f" ({mat.name})" if mat.name else "")
        if mat.variations:
            add("duncan_chang", where, "a Duncan-Chang material does not vary with depth: its "
                                       "modulus already follows sigma_3 (spec 022, D29)")
        if mat.drainage == UNDRAINED:
            add("duncan_chang", where, "a Duncan-Chang material cannot be undrained: the source "
                                       "does the undrained case in total stress, with the "
                                       "parameters of an unconsolidated-undrained test "
                                       "(spec 022, D29)")
    if any(isinstance(s, Stage) and s.consolidation is True for s in m.stages):
        add("duncan_chang", "stages", "a consolidation with a Duncan-Chang material: no source "
                                      "for the coupling with it (spec 022, D29)")
    if m.default_restraint == INFINITE or any(c.kind == INFINITE for c in m.conditions):
        add("duncan_chang", "model", "an infinite boundary with a Duncan-Chang material: the "
                                     "infinite elements take a constant E and nu (spec 016; "
                                     "spec 022, D29)")
    if isinstance(m.ssr, SsrSettings) and m.ssr.active is True:
        add("duncan_chang", "ssr", "the strength reduction with a Duncan-Chang material: neither "
                                   "the source nor spec 009 say how to reduce it (spec 022, D29)")


def _anisotropic_model_problems(m: Model, add) -> None:
    """What an anisotropic material cannot have (spec 022, D8): a variation
    with depth, the undrained coupling, a model with consolidation or with
    an infinite boundary (the engine refuses them on its elements; here they
    are said for the model, each named)."""
    aniso = [mat for mat in m.materials if mat.law == ANISOTROPIC]
    if not aniso:
        return
    for mat in aniso:
        where = f"material {mat.id!r}" + (f" ({mat.name})" if mat.name else "")
        if mat.variations:
            add("anisotropic", where, "an anisotropic material does not vary with depth: only "
                                      "an isotropic E does (spec 020, D13; spec 022, D8)")
        if mat.drainage == UNDRAINED:
            add("anisotropic", where, "an anisotropic material cannot be undrained: the coupling "
                                      "has no source here with an anisotropic stiffness "
                                      "(spec 022, D8)")
    if any(isinstance(s, Stage) and s.consolidation is True for s in m.stages):
        add("anisotropic", "stages", "a consolidation with an anisotropic material: the coupling "
                                     "has no source here with an anisotropic stiffness "
                                     "(spec 022, D8)")
    if m.default_restraint == INFINITE or any(c.kind == INFINITE for c in m.conditions):
        add("anisotropic", "model", "an infinite boundary with an anisotropic material: the "
                                    "infinite elements take an isotropic E and nu (spec 016; "
                                    "spec 022, D8)")


def _quadrilateral_problems(m: Model, add) -> None:
    """What a model meshed with quadrilaterals cannot have (spec 021, D12):
    joints, joint networks, structural interfaces and piles (the mesh splits
    nodes of triangles), an infinite boundary, bolts, liners, the flow and
    its pore pressures, and consolidation; each named."""
    quads = (m.mesh_settings.nodes_per_element in (4, 8)
             or (m.mesh is not None and m.mesh.elements and len(m.mesh.elements[0]) in (4, 8)))
    if not quads:
        return
    found = []
    for name, there in (
            ("joints", m.joints or m.joint_networks),
            ("structural interfaces", m.interfaces),
            ("piles", m.piles),
            ("an infinite boundary", m.default_restraint == INFINITE
             or any(c.kind == INFINITE for c in m.conditions)),
            ("bolts", m.bolts),
            ("liners", m.liners),
            ("the flow and its pore pressures", m.flow_conditions
             or any(mat.pore_pressure == PORE_FEM for mat in m.materials)),
            ("consolidation", any(isinstance(s, Stage) and s.consolidation is True
                                  for s in m.stages)
             or any(mat.drainage == UNDRAINED for mat in m.materials))):
        if there:
            found.append(name)
    if found:
        add("quadrilaterals", "mesh settings",
            f"the mesh is of quadrilaterals and the model has {', '.join(found)}: out of spec "
            "021 (D12); mesh it with triangles")


def validate(m: Model) -> Model:
    """The model itself when it is valid; ModelError with every problem
    otherwise."""
    found = problems(m)
    if found:
        raise ModelError(found)
    return m


#: The rules a model being drawn may still break (spec 004, modified by
#: spec 006, T11): no external boundary yet or two, and the geometric rules
#: of ``regions`` (boundaries that cross, a loose end, a region still
#: without its material…). Such a model is a document: it is saved and
#: opened, with these problems said; it is not calculated.
DRAWING_RULES = ("external", "arc", "segment_conflict", "crossing", "dangling",
                 "outside_external", "region_unassigned", "region_twice", "assignment_outside")


def validate_document(m: Model) -> Model:
    """The model itself when it is valid AS A DOCUMENT: every problem but
    those of ``DRAWING_RULES`` raises ModelError. What a file needs to be
    written and read back (types, ids, references, one value per stage);
    calculating asks the whole model valid (``validate``)."""
    found = [p for p in problems(m) if p.rule not in DRAWING_RULES]
    if found:
        raise ModelError(found)
    return m


def raise_problems(rule: str, where: str, messages) -> None:
    """ModelError with one problem of ``rule`` at ``where`` per message."""
    raise ModelError([Problem(rule, where, why) for why in messages])


def refuse_new_problems(before: Model, after: Model) -> Model:
    """``after`` when it has no problem that ``before`` did not have;
    ModelError with the new ones otherwise (spec 006, T5). An edit of a
    model being drawn (no external yet, a region without its material) is
    judged by what it breaks, not by what was not finished before it."""
    old = {(p.rule, p.where, p.message) for p in problems(before)}
    new = [p for p in problems(after) if (p.rule, p.where, p.message) not in old]
    if new:
        raise ModelError(new)
    return after
