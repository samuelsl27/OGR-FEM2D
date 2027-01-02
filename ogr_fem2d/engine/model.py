# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The discrete input of the engine and its validation (spec 002, RF-1 and
RF-2; rule 11 of AGENTS.md). The schema, field by field, is documented in
docs/motor/entrada.md.

The engine receives nodes, triangles of one kind (3 or 6 nodes), a material
per element, the kind of analysis, the initial stress of every integration
point and a sequence of stages. It knows nothing of boundaries, menus or
user units: the numbers come in one coherent set of units chosen by the
caller (spec 004 converts).

Conventions (spec 001, D1 and D2):

* tension positive; a stress is (sigma_xx, sigma_yy, sigma_zz, tau_xy). In
  axisymmetry x is the radius r, y is the axis z, and sigma_zz is the hoop
  stress sigma_theta (spec 002, plan, "Convenio");
* gravity acts along -y, with the unit weight of each material;
* loads and imposed displacements of each stage are TOTALS: the state the
  stage ends at, not what it adds;
* in axisymmetry every force is that of the whole ring, 2 pi r times the
  force per unit length of circumference (spec 002, D2; Zienkiewicz and
  Taylor 2000, §5.2.6, p. 118).

validate() checks everything that can be checked before computing and
raises InputError with every problem found, each naming its stage, element
or node and the rule it breaks (``Problem.rule``, one of RULES). What can
only be found while computing (a singular stiffness, a point load outside
its element once the element map is inverted) is the solver's to report.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .reference import beam as _beam
from .reference import bolt as _bolt
from .reference import infinite as _infinite
from .reference import joint as _joint
from .reference import link as _link
from .reference import loads as _loads
from .reference import solver as _solver
from .reference.beam import Component, Section
from .reference.bolt import BoltSection
from .reference.drucker_prager import FITS, DruckerPrager
from .reference.elastic import Elastic
from .reference.hoek_brown import HoekBrown
from .reference.joint import JointLaw
from .reference.link import LinkLaw
from .reference.mohr_coulomb import MohrCoulomb
from .reference.power_curve import PowerCurve, power_curve_problems
from .reference.anisotropic import Anisotropic, anisotropic_problems
from .reference.duncan_chang import DuncanChang, duncan_chang_problems
from .reference.cam_clay import ModifiedCamClay, cam_clay_problems
from .reference.strain_hardening import StrainHardening, strain_hardening_problems
from .reference.jointed_rock import JointedRock, jointed_rock_problems
from .reference.hardening_soil import HardeningSoil, hardening_soil_problems
from .reference.solver import Automatic, LineSearch, Regularized, factor_problems
from .reference.quadrature import AXISYMMETRIC, PLANE_STRAIN, rule_for
from .dynamic import Dynamic, dynamic_problems

ANALYSES = (PLANE_STRAIN, AXISYMMETRIC)

#: Integration points per element (spec 002, D1): the length of its rule in
#: reference/quadrature.py (Zienkiewicz and Taylor 2000, table 9.2, p. 222).
#: T3, the centroid; T6 in plane strain, the three mid-side points
#: (validated in spec 001); T6 in axisymmetry, the seven interior points, so
#: that none lies on the axis. Q4 and Q8 (spec 021, D3), the four points of
#: the 2 x 2 Gauss rule in both analyses (Table 9.1).
POINTS_PER_ELEMENT = {(n, a): len(rule_for(n, a)) for n in (3, 4, 6, 8) for a in ANALYSES}
#: and of the eight-node quadrilaterals with the complete rule (spec 038, D15)
FULL_POINTS = {(8, a): len(rule_for(8, a, True)) for a in ANALYSES}

#: The kinds of element (spec 021, D4): one per model.
ELEMENT_KINDS = (3, 6, 4, 8)
QUADRILATERALS = (4, 8)

#: What each plastic law is validated with (rule 8; spec 002, D6; spec 008,
#: D12; spec 020, D18; spec 021, D6): (nodes per element, analysis), each
#: pair opened by the case that validates it, and the words that say it.
VALIDATED = {
    # Q8 and Q4 in plane strain since spec 021 (case 058, Salençon's hole;
    # Q8 also case 059, Prandtl's strip), Q8 in axisymmetry (case 060, Cox)
    "MohrCoulomb": ({(6, PLANE_STRAIN), (6, AXISYMMETRIC), (8, PLANE_STRAIN), (4, PLANE_STRAIN),
                     (8, AXISYMMETRIC)},
                    "Mohr-Coulomb is validated only with six-node triangles, in plane "
                    "strain and in axisymmetry (spec 002, D6; spec 008, D12), with four-node "
                    "quadrilaterals in plane strain and with eight-node ones in both (spec 021, "
                    "D6)"),
    "DruckerPrager": ({(6, PLANE_STRAIN)},
                      "DruckerPrager is validated only with six-node triangles in plane strain "
                      "(spec 008, D12)"),
    "HoekBrown": ({(6, PLANE_STRAIN), (6, AXISYMMETRIC)},
                  "HoekBrown is validated only with six-node triangles, in plane strain and "
                  "in axisymmetry (spec 008, D12)"),
    "PowerCurve": ({(6, PLANE_STRAIN)},
                   "the power curve is validated only with six-node triangles in plane strain "
                   "(spec 020, D18)"),
    # the triaxial tests of case 065 (Q8 in axisymmetry) and the identity of
    # the bench's point and specimen with T6 and Q8 in both analyses (spec
    # 023, D16)
    "ModifiedCamClay": ({(6, PLANE_STRAIN), (6, AXISYMMETRIC), (8, PLANE_STRAIN),
                         (8, AXISYMMETRIC)},
                        "modified Cam-Clay is validated only with six-node triangles and "
                        "eight-node quadrilaterals, in plane strain and in axisymmetry "
                        "(spec 023, D16)"),
    # the tests of case 066 at the point and the identity of the bench's point
    # and specimen with T6 and Q8 in both analyses (spec 024, D12)
    "StrainHardening": ({(6, PLANE_STRAIN), (6, AXISYMMETRIC), (8, PLANE_STRAIN),
                         (8, AXISYMMETRIC)},
                        "the hardening-softening law is validated only with six-node triangles "
                        "and eight-node quadrilaterals, in plane strain and in axisymmetry "
                        "(spec 024, D12)"),
    # the tests of case 068 at the point and the identity of the bench's point
    # and specimen with T6 and Q8 in both analyses (spec 026, D14)
    "HardeningSoil": ({(6, PLANE_STRAIN), (6, AXISYMMETRIC), (8, PLANE_STRAIN),
                       (8, AXISYMMETRIC)},
                      "Hardening Soil is validated only with six-node triangles and eight-node "
                      "quadrilaterals, in plane strain and in axisymmetry (spec 026, D14)"),
    # the biaxial tests of case 067 at the point and the identity of the bench's
    # point and specimen with T6 and Q8 (spec 025, D16); and its matrix's own
    "JointedRock": ({(6, PLANE_STRAIN), (8, PLANE_STRAIN)},
                    "the jointed rock is validated only with six-node triangles and eight-node "
                    "quadrilaterals in plane strain (spec 025, D16)"),
}

#: A corner triangle whose area is below this fraction of the square of its
#: longest side is taken as degenerate (a sliver this thin is a meshing
#: error, not a shape; an equilateral triangle has 0.43).
SLIVER = 1e-10

Stress = tuple[float, float, float, float]


@dataclass(frozen=True)
class Material:
    """A material: its constitutive law and its unit weight (force per unit
    volume, along -y; 0 for no self weight).

    Its pore water (spec 019, docs/motor/consolidacion.md): ``permeability``,
    the hydraulic conductivity tensor (k_xx, k_yy, k_xy), length/time (None:
    not porous: never coupled in a consolidation stage); ``storage``, 1/M,
    the compressibility of its pore water per unit volume of ground (n/Kw;
    0, incompressible water); ``undrained``, whether its excess builds up in
    a stage of no time (D6)."""
    law: (Elastic | MohrCoulomb | DruckerPrager | HoekBrown | PowerCurve | Anisotropic | DuncanChang
          | ModifiedCamClay | StrainHardening | JointedRock | HardeningSoil)
    unit_weight: float = 0.0
    permeability: tuple[float, float, float] | None = None
    storage: float = 0.0
    undrained: bool = False
    #: the parameters of its law that vary from point to point (spec 020,
    #: D12): (name, values), one value per integration point of the MODEL
    #: (in the order of ``EngineModel.initial_stresses``), None at a point
    #: where the material's own holds; only the points of the elements of
    #: this material are read (``law_at``)
    point_values: tuple[tuple[str, tuple[float | None, ...]], ...] = ()
    #: the unit weight whose mass the material has in a dynamic stage (spec
    #: 028, D6) when its self weight does not act or is not that one; None:
    #: the weight of the stage
    inertia: float | None = None


#: The parameters that may vary from point to point (spec 020, D12), by law:
#: E in any; c where there is one; the tension cut-off of Mohr-Coulomb and d
#: of the power curve, for the zone of tension cracks (D2)
POINT_PARAMETERS = {
    Elastic: ("young",),
    MohrCoulomb: ("young", "cohesion", "tension", "residual_tension"),
    DruckerPrager: ("young", "cohesion"),
    HoekBrown: ("young",),
    PowerCurve: ("young", "d"),
}


def law_at(material: Material, g: int):
    """The law of integration point ``g`` (of the model) of an element of
    ``material``: its own law with the values of the point (spec 020, D12)."""
    if not material.point_values:
        return material.law
    changes = {name: values[g] for name, values in material.point_values
               if values[g] is not None}
    return material.law.replace(**changes) if changes else material.law


def varies(m: "EngineModel") -> bool:
    """Whether some material of ``m`` has values per point."""
    return any(mat.point_values for mat in m.materials)


@dataclass(frozen=True)
class Restraint:
    """Zero displacement of a node in x, in y or in both."""
    node: int
    x: bool
    y: bool


@dataclass(frozen=True)
class ImposedDisplacement:
    """The TOTAL displacement of one degree of freedom at the end of the
    stage: component 0 is x (r), 1 is y (z)."""
    node: int
    component: int
    value: float


@dataclass(frozen=True)
class NodalLoad:
    """A TOTAL force on a node."""
    node: int
    fx: float
    fy: float


@dataclass(frozen=True)
class PointLoad:
    """A TOTAL force at a point (x, y) of an element; the engine turns it
    into the consistent nodal forces N_i(x, y) (fx, fy) (spec 002, plan,
    "Formulación")."""
    element: int
    x: float
    y: float
    fx: float
    fy: float


@dataclass(frozen=True)
class EdgeLoad:
    """A TOTAL traction along one side of an element, linear from its first
    corner to its second: side k goes from corner k to corner (k + 1) % 3
    (with T6, through the mid-side node k + 3); in a quadrilateral (spec
    021) from corner k to (k + 1) % 4, through the mid-side node k + 4 of
    the Q8. ``start`` and ``end`` are
    the traction (force per unit length; in axisymmetry per unit length of
    the meridian, the ring added by the engine) at the two corners, in the
    global frame (x, y) or, with ``normal=True``, as (normal, tangential):
    normal positive outward from the element, which is a pull (tension
    positive), tangential positive from the first corner to the second.
    Uniform: start == end; triangular: one of them zero.

    ``water`` (spec 041, D2), if given, adds the hydrostatic pressure of a
    free surface, gamma_w max(0, level(x) - y) at every point of the side:
    (gamma_w, ((x, level), ...)), x rising, the level linear between the
    points and that of its end beyond them. The engine integrates it
    exactly, also where the surface crosses the side."""
    element: int
    side: int
    start: tuple[float, float]
    end: tuple[float, float]
    normal: bool = False
    water: tuple[float, tuple[tuple[float, float], ...]] | None = None


@dataclass(frozen=True)
class Beam:
    """A beam (spec 013, D3): its nodes, two, or three for a Timoshenko
    beam on a side of a six-node triangle (first, middle, last); the index
    of the rotation of every node (the rotations of the model are 0, 1, ...,
    shared by the beams that give the same index: a rigid joint); and its
    section, an index into ``EngineModel.sections``."""
    nodes: tuple[int, ...]
    rotations: tuple[int, ...]
    section: int


@dataclass(frozen=True)
class BeamLoad:
    """A TOTAL load per unit length along a beam (spec 013, D10), in the
    global frame, linear from ``start`` at its first node to ``end`` at its
    last (the engine turns it into consistent nodal forces, with moments in
    an Euler-Bernoulli beam)."""
    beam: int
    start: tuple[float, float]
    end: tuple[float, float]


@dataclass(frozen=True)
class Bolt:
    """A bolt (spec 014, D2): straight, from its head (its first point) to
    its tail (its last), a chain of bars between its points. For every
    point, the index of its own dof (its displacement along the bolt; the
    dofs of the bolts are 0, 1, ..., of the whole model) or None when it is
    TIED to the rock, and then ``hosts``: the elements it may be tied in, the
    first active one in each stage (a point on a side or a node is in more
    than one); for every bar, the elements of its interface (empty: none),
    and whether it takes the pretension (D5); its section, an index into
    ``EngineModel.bolt_sections``."""
    points: tuple[tuple[float, float], ...]
    dofs: tuple[int | None, ...]
    hosts: tuple[tuple[int, ...], ...]
    bonds: tuple[tuple[int, ...], ...]
    tensioned: tuple[bool, ...]
    section: int

    @property
    def direction(self) -> tuple[float, float]:
        """e, the unit vector from the head to the tail."""
        (x0, y0), (x1, y1) = self.points[0], self.points[-1]
        length = math.hypot(x1 - x0, y1 - y0)
        return (x1 - x0) / length, (y1 - y0) / length


@dataclass(frozen=True)
class BoltLoad:
    """A TOTAL force along a bolt's direction e (from its head to its tail;
    a pull-out is negative) on one of its points with a dof of its own
    (spec 014, D9)."""
    bolt: int
    point: int
    force: float


@dataclass(frozen=True)
class Joint:
    """A joint element (spec 015, D2, D3): the nodes of its minus face and of
    its plus face, coincident and in the same order (its two corners, then,
    with six-node triangles, the middle one; a node may be in both, a closed
    tip); the element on each face (minus, plus), which have those nodes;
    its law, an index into ``EngineModel.joint_laws``; and the first stage
    in which its strength acts (before it, elastic: "slips from", D7). The
    plus face is on the left of its first corner to its second.

    Spec 016 (D4, D7, D9): ``liner`` says which face ("minus" or "plus") is
    that of a LINER, if one is: its nodes are those of beams, and its
    element is the triangle on that side, or None when the liner has nodes
    of its own (between two joints). The joint is then in a stage when it
    is installed and the element of its OTHER face is active, and it enters
    (``analysis.joint_initial_states``) with the traction of the other
    element when the liner's has none (the liner between two joints, which
    balance on it); with the mean of the two when the liner's is active (the
    liner on the ground); and with none when the liner's is not active (the
    liner facing an excavation: the contact starts unloaded). ``scale``
    multiplies its forces and its stiffness (the shaft of a pile, perimeter
    / (2 S)); 1, those of spec 015."""
    minus: tuple[int, ...]
    plus: tuple[int, ...]
    elements: tuple[int | None, int | None]
    law: int
    slip_from: int = 0
    scale: float = 1.0
    liner: str = ""


@dataclass(frozen=True)
class Infinite:
    """An infinite element (spec 016, D1, D2): the nodes of a side of the
    outer boundary (its corners, then, with six-node triangles, the middle
    one), the domain on the LEFT of the first to the second; and the
    triangle the side is of, whose material gives its E and nu in every
    stage. The pole is the model's (``EngineModel.infinite_pole``)."""
    nodes: tuple[int, ...]
    element: int


@dataclass(frozen=True)
class Link:
    """An axial link (spec 016, D6): between nodes ``a`` and ``b`` along the
    unit ``direction`` (from a to b), of ``length`` (that of a to b; 1 when
    they are at one place, its strain then an opening); its law, an index
    into ``EngineModel.link_laws``."""
    a: int
    b: int
    direction: tuple[float, float]
    length: float
    law: int


@dataclass(frozen=True)
class CutPoint:
    """A point of an element that XFEM joints cut (spec 031, D2, D5): the k
    nodes of its part (copies or not, in the element's order), its local
    coordinates (L1, L2, L3) in the element and its weight in the element's
    rule (the weights of an element add up to 1, as those of its rule)."""
    nodes: tuple[int, ...]
    local: tuple[float, float, float]
    weight: float


@dataclass(frozen=True)
class CutElement:
    """An element that XFEM joints cut (spec 031, D2, D12): its points, part
    after part. Its own row of ``EngineModel.elements`` gives its geometry
    (the copies are at the place of their nodes)."""
    element: int
    points: tuple[CutPoint, ...]
    #: its parts, (nodes, triangles in (xi, eta)): where a load on it goes
    parts: tuple = ()


@dataclass(frozen=True)
class XfemSegment:
    """A stretch of an XFEM joint (spec 031, D6, D7, D11): the element and
    the k nodes of the part on its right (minus) and of the part on its left
    (plus); its ends, from the joint's first vertex towards its last; the
    local coordinates (L1, L2, L3) of its points in the element of each
    side (its two ends, then its middle with six-node triangles); its law,
    an index into ``EngineModel.joint_laws``; the first stage its strength
    acts in (spec 015, D7); and its XFEM joint, an index into
    ``Stage.xfem_active``."""
    joint: int
    minus_element: int
    minus: tuple[int, ...]
    plus_element: int
    plus: tuple[int, ...]
    start: tuple[float, float]
    end: tuple[float, float]
    minus_local: tuple[tuple[float, float, float], ...]
    plus_local: tuple[tuple[float, float, float], ...]
    law: int
    slip_from: int = 0


@dataclass(frozen=True)
class Stage:
    """One stage: which elements exist, how the boundary is held, what acts
    on the model at its end (totals), and the settings of its solution,
    which change the result and go with it (rule 12).

    The defaults of the settings are those of the study of spec 007 (T7),
    by the protocol of case 008 (validacion/casos/008-prandtl-zapata-tresca/
    esperado.json, "valores_por_defecto"; docs/motor/convergencia.md): the
    tolerance, the largest that meets its criterion (1e-5) over 100; 20
    equal steps, the only candidate that takes the strip to collapse (its
    criterion on case 002 with psi = 0 is met by none: a finding); 50
    iterations, an amendment of the owner (the criterion gave 25, reached
    in the case itself); 4 cuts, the least of the sweep; and the line
    search the studies run with, without which the strip does not pass its
    first stage. In an elastic stage none of them moves the number.

    The water of the stage (spec 010, D1 and D5), both None when there is
    none:

    * ``pore_pressures``: the pore pressure p of every integration point of
      the model (as ``EngineModel.initial_stresses``, element by element),
      positive in compression. The laws work in effective stresses; the
      total is sigma = sigma' - p m, m = (1, 1, 1, 0) (Zienkiewicz and
      Taylor 2000, Eq. 4.44). The values of the points of inactive elements
      are not used. The initial stresses are effective too: the engine adds
      nothing to them (docs/motor/agua.md);
    * ``unit_weights``: the unit weight of every integration point, in
      place of the materials' in this stage (the saturated one below a
      water table, D5)."""
    active: tuple[bool, ...]
    restraints: tuple[Restraint, ...] = ()
    imposed: tuple[ImposedDisplacement, ...] = ()
    nodal_loads: tuple[NodalLoad, ...] = ()
    point_loads: tuple[PointLoad, ...] = ()
    edge_loads: tuple[EdgeLoad, ...] = ()
    steps: int = 20
    tolerance: float = 1e-7
    max_iterations: int = 50
    max_cuts: int = 4
    #: instead of ``steps`` equal increments, the load factors given, or the
    #: automatic size (spec 007, D3; solver.solve_stage)
    factors: tuple[float, ...] | None = None
    automatic: Automatic | None = None
    #: Crisfield's line search (spec 007, T9) with the values of the book's
    #: examples, or none
    line_search: LineSearch | None = LineSearch()
    #: the regularized path of spec 011 (D14, D18; solver.solve_stage), on
    #: by default with the values of its study (G3), or none
    regularized: Regularized | None = Regularized()
    #: the water of the stage (spec 010): one value per integration point
    pore_pressures: tuple[float, ...] | None = None
    unit_weights: tuple[float, ...] | None = None
    #: the construction of the stage (spec 012, D1, D3; docs/motor/fases.md):
    #: the material of every element in this stage (indices into
    #: ``EngineModel.materials``; None: ``EngineModel.element_material``),
    #: and the fraction of the excavation force of every element still HELD
    #: at the end of the stage, a total from 0 to 1 (None: 0 everywhere, the
    #: force all released when the element is taken out)
    element_material: tuple[int, ...] | None = None
    held: tuple[float, ...] | None = None
    #: the beams of the stage (spec 013, D9): whether each is installed
    #: (None: all of them); the rotations held at nought; the loads on the
    #: beams, totals (their self weight is the engine's, D8)
    beams_active: tuple[bool, ...] | None = None
    rotation_restraints: tuple[int, ...] = ()
    beam_loads: tuple[BeamLoad, ...] = ()
    #: the bolts of the stage (spec 014, D8, D9): whether each is installed
    #: (None: all of them), and the loads on their points, totals
    bolts_active: tuple[bool, ...] | None = None
    bolt_loads: tuple[BoltLoad, ...] = ()
    #: the joints of the stage (spec 015, D7): whether each joint element is
    #: installed (None: all of them); one installed is in the stage when the
    #: elements of its two faces are active
    joints_active: tuple[bool, ...] | None = None
    #: the links of the stage (spec 016, D6, D9): whether each is installed
    #: (None: all of them)
    links_active: tuple[bool, ...] | None = None
    #: the pore water of the stage (spec 019, D4-D8): how long it lasts (0:
    #: an instant; more: a consolidation, its loads linear in time along it),
    #: the nodes where the excess is held at nought (drained), and theta of
    #: the scheme in time (1/2 to 1)
    duration: float = 0.0
    drained: tuple[int, ...] = ()
    theta: float = 1.0
    #: the excess (pressure) added to that of every coupled element when a
    #: stage that lasts starts (spec 041, D6): part of the state it starts
    #: from, as the stresses. What it leaves out of balance with the loads of
    #: the stage goes in along the stage, as they do
    initial_excess: float = 0.0
    #: the pseudo-static coefficients of the stage (spec 020, D5-D7), totals
    #: like the loads: (kh, kv), x to the right and y up; the body force of
    #: a point of the ground is gamma (kh, kv - 1) with the unit weight the
    #: stage gives it, and nothing else carries it
    seismic: tuple[float, float] = (0.0, 0.0)
    #: what makes the stage a dynamic one (spec 028; dynamic.Dynamic), its
    #: ``steps`` the steps of time, and the pairs of nodes of two laterals
    #: that move as one in it (D16)
    dynamic: Dynamic | None = None
    tied: tuple[tuple[int, int], ...] = ()
    #: the thermal strain of the stage (spec 030, D3, D8), TOTALS: the free
    #: thermal strain eps of every integration point (eps m, m = (1, 1, 1,
    #: 0); tension positive: a heating is positive) since its element was
    #: born, element by element in the order of the element's rule (None:
    #: nought everywhere); the engine takes the difference with the stage
    #: before at the points active in both. ``beam_thermal_strains``, the
    #: same per beam and point of the beam (solver: one list per beam)
    thermal_strains: tuple[float, ...] | None = None
    beam_thermal_strains: tuple[tuple[float, ...], ...] | None = None
    #: the XFEM joints of the stage (spec 031, D9): whether each is installed
    #: (None: all of them); before it is, the copies it separates are one
    xfem_active: tuple[bool, ...] | None = None


class _CutTable(tuple):
    """The cut elements of a model with the tables of its points (spec 031,
    D12): a tuple, equal to the plain one."""

    def __new__(cls, m: "EngineModel"):
        out = super().__new__(cls, m.cut_elements)
        cut = {c.element: c for c in out if isinstance(c, CutElement)}
        per = m.points_per_element
        ranges, at = [], 0
        for e in range(len(m.elements)):
            n = len(cut[e].points) if e in cut else per
            ranges.append((at, at + n))
            at += n
        out.tables = (tuple(ranges), cut, [r[0] for r in ranges])
        return out


@dataclass(frozen=True)
class EngineModel:
    """Everything the engine receives."""
    analysis: str
    nodes: tuple[tuple[float, float], ...]
    elements: tuple[tuple[int, ...], ...]
    materials: tuple[Material, ...]
    element_material: tuple[int, ...]
    stages: tuple[Stage, ...]
    #: one per integration point, element by element in the order of the
    #: element's rule; None is zero everywhere
    initial_stresses: tuple[Stress, ...] | None = None
    #: the liners (spec 013): the sections of the beams and the beams; a
    #: model may have beams and no triangles (case 026)
    sections: tuple[Section, ...] = ()
    beams: tuple[Beam, ...] = ()
    #: the bolts (spec 014): their sections, per metre out of the plane
    #: (D6), and the bolts
    bolt_sections: tuple[BoltSection, ...] = ()
    bolts: tuple[Bolt, ...] = ()
    #: the joints (spec 015): their laws and the joint elements
    joint_laws: tuple[JointLaw, ...] = ()
    joints: tuple[Joint, ...] = ()
    #: the outer boundary (spec 016, D1, D2): its infinite elements and
    #: their pole
    infinites: tuple[Infinite, ...] = ()
    infinite_pole: tuple[float, float] | None = None
    #: the axial links (spec 016, D6): their laws and the links
    link_laws: tuple[LinkLaw, ...] = ()
    links: tuple[Link, ...] = ()
    #: the unit weight of the water (spec 019, D10): the conductivity of a
    #: material over it is the mobility of the excess
    water_unit_weight: float = 9.81
    #: the XFEM joints (spec 031): the elements they cut, their stretches,
    #: and (a, b, joint), two copies of one node the joint separates (one
    #: node while it is not installed, D9); ``n_xfem_joints`` of them
    cut_elements: tuple[CutElement, ...] = ()
    xfem_segments: tuple[XfemSegment, ...] = ()
    xfem_separated: tuple[tuple[int, int, int], ...] = ()
    n_xfem_joints: int = 0
    #: the eight-node quadrilaterals with the 3 x 3 Gauss rule instead of the
    #: reduced 2 x 2 (spec 038, D15): their stiffness and their law
    full_integration: bool = False

    def __post_init__(self):
        # the tables of the points of the cut elements (spec 031, D12) travel
        # with them: per element, (first, last + 1) of its points; the cut
        # elements by element; the first point of each
        if self.cut_elements:
            object.__setattr__(self, "cut_elements", _CutTable(self))

    def _tables(self):
        return self.cut_elements.tables

    @property
    def nodes_per_element(self) -> int:
        return len(self.elements[0]) if self.elements else 0

    @property
    def rule(self):
        """The rule of the elements (reference/quadrature.py)."""
        return rule_for(self.nodes_per_element, self.analysis, self.full_integration)

    @property
    def points_per_element(self) -> int:
        """The integration points of an element no joint cuts; 0 with no
        rule for the elements (``validate`` says why)."""
        table = FULL_POINTS if self.full_integration else POINTS_PER_ELEMENT
        return table.get((self.nodes_per_element, self.analysis), 0)

    @property
    def n_rotations(self) -> int:
        """How many rotations the beams have (their indices are 0 to this
        less one)."""
        return 1 + max((r for b in self.beams for r in b.rotations), default=-1)

    @property
    def n_bolt_dofs(self) -> int:
        """How many dofs of their own the bolts have (0 to this less one)."""
        return 1 + max((d for b in self.bolts for d in b.dofs if d is not None), default=-1)

    @property
    def n_points(self) -> int:
        if self.cut_elements:
            ranges = self._tables()[0]
            return ranges[-1][1] if ranges else 0
        return self.points_per_element * len(self.elements)

    def points_of(self, e: int) -> range:
        """The indices of the points of element ``e`` (spec 031, D12): a
        cut element has those of its parts."""
        if not self.cut_elements:
            per = self.points_per_element
            return range(e * per, (e + 1) * per)
        return range(*self._tables()[0][e])

    def cut(self, e: int) -> CutElement | None:
        """The cut element ``e`` is, or None."""
        return self._tables()[1].get(e) if self.cut_elements else None

    def element_nodes(self, e: int) -> tuple[int, ...]:
        """The nodes element ``e`` works with: its own, or, cut, those of
        its parts (each once, in the order they come)."""
        c = self.cut(e)
        if c is None:
            return self.elements[e]
        return tuple(dict.fromkeys(n for q in c.points for n in q.nodes))

    def point_elements(self) -> tuple[int, ...]:
        """The element of every point, in order (spec 036, D11): ``g // per``
        with no cut element; with them, by the table of the points."""
        if not self.cut_elements:
            per = self.points_per_element
            return tuple(g // per for g in range(per * len(self.elements)))
        return tuple(e for e, (a, b) in enumerate(self._tables()[0]) for _g in range(a, b))

    def point_element(self, g: int) -> int:
        """The element of point ``g``."""
        if not self.cut_elements:
            per = self.points_per_element
            return g // per
        import bisect
        return bisect.bisect_right(self._tables()[2], g) - 1


# ---------------------------------------------------------------- problems
#: The rules validate() enforces, by name; docs/motor/entrada.md says why.
RULES = (
    "analysis", "nodes", "node_left_of_axis", "unused_node",
    "element_kind", "element_node", "repeated_node", "degenerate_element",
    "element_material", "material", "plasticity_not_validated",
    "initial_stresses", "no_stage", "active", "no_active_element",
    "node", "inactive_node", "restrained_and_imposed", "imposed_twice",
    "component", "load_on_axis", "imposed_on_axis", "element",
    "inactive_element", "side", "finite", "stage_settings",
    "pore_pressures", "unit_weights", "stage_material", "held",
    "section", "beam", "rotation", "beam_axisymmetric", "beams_active",
    "rotation_restraint", "beam_load",
    "bolt_section", "bolt", "bolt_axisymmetric", "bolts_active", "bolt_host", "bolt_load",
    "joint_law", "joint", "joint_axisymmetric", "joints_active",
    "joint_face", "infinite", "infinite_axisymmetric", "infinite_inactive",
    "link_law", "link", "links_active", "link_node",
    "coupling", "coupling_element", "joint_coupled",
    "seismic", "point_values", "anisotropic", "duncan_chang", "cam_clay",
    "strain_hardening", "jointed_rock", "hardening_soil", "dynamic",
    "thermal_strain", "xfem",
)


@dataclass(frozen=True)
class Problem:
    rule: str           # one of RULES
    where: str          # "stage 2, node 14", "element 3", "model"
    message: str

    def __str__(self) -> str:
        return f"{self.where}: {self.message} [{self.rule}]"


class InputError(ValueError):
    """The input breaks the schema: every problem found, none computed."""

    def __init__(self, problems: list[Problem]):
        self.problems = problems
        super().__init__("the engine input is not valid:\n"
                         + "\n".join(f"  {p}" for p in problems))


def _finite(*values: float) -> bool:
    return all(isinstance(v, (int, float)) and math.isfinite(v) for v in values)


def _signed_area(a, b, c) -> float:
    return 0.5 * ((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]))


def _quadrilateral_problems(m: EngineModel, e: int, element, add) -> None:
    """A quadrilateral (spec 021, D7): its four corners anticlockwise and
    convex, each triangle of three consecutive corners with an area above
    SLIVER times the square of the longest side. It is det J > 0 at the
    corners of the bilinear map (at corner k, dx/dxi and dx/deta are half
    the sides that leave it, so det J is half the signed area of that
    triangle), which is where its minimum is (det J is linear in xi and in
    eta); the eight-node element is checked by its mesh (mesh/checks.py)."""
    corners = [m.nodes[n] for n in element[:4]]
    if not all(len(c) == 2 and _finite(*c) for c in corners):
        return
    longest = max(math.dist(corners[i], corners[(i + 1) % 4]) for i in range(4))
    for k in range(4):
        area = _signed_area(corners[k - 1], corners[k], corners[(k + 1) % 4])
        if area <= SLIVER * longest ** 2:
            add("degenerate_element", f"element {e}",
                f"corner {k}: area {area:.3e}: zero, or the corners are not anticlockwise, "
                "or the quadrilateral is not convex (det J <= 0 at the corner; Zienkiewicz "
                "and Taylor 2000, §9.2)")
            return


def _support_stage_problems(m: EngineModel, s: Stage, alive: set[int], add) -> None:
    """Spec 016 in a stage: a joint element in it with the face of a liner
    has that face's nodes in active beams (D9); the triangle of every
    infinite element is active (D2); the links, one flag each, and an
    installed one with its two nodes in the stage (D6)."""
    if m.joints and len(s.active) == len(m.elements):
        beam_on = beams_active(s, len(m.beams))
        link_on = links_active(s, len(m.links)) if (s.links_active is None
                                                    or len(s.links_active) == len(m.links)) else ()
        live_beam = {n for j, b in enumerate(m.beams) if beam_on[j] for n in b.nodes}
        live_beam |= {n for k, lk in enumerate(m.links) if link_on and link_on[k]
                      for n in (lk.a, lk.b)}
        on = joints_on(m, s) if all(
            len(jt.elements) == 2 and all(e is None or (isinstance(e, int) and 0 <= e < len(m.elements))
                                          for e in jt.elements) for jt in m.joints) else ()
        for j, jt in enumerate(m.joints):
            if not on or not on[j] or not jt.liner:
                continue
            for name, face in (("minus", jt.minus), ("plus", jt.plus)):
                if name == jt.liner and not set(face) <= live_beam:
                    add("joint_face", f"joint element {j}",
                        "its face of a liner has no installed beam or link in this stage: "
                        "install the liner with the joint (spec 016, D9)")
    for k, f in enumerate(m.infinites):
        if isinstance(f.element, int) and 0 <= f.element < len(s.active) and not s.active[f.element]:
            add("infinite_inactive", f"infinite element {k}",
                f"its triangle {f.element} is not active: the outer boundary stays (spec 016, D2)")
    nl = len(m.links)
    if s.links_active is not None and len(s.links_active) != nl:
        add("links_active", "links", f"{len(s.links_active)} flags for {nl} links")
        return
    on = links_active(s, nl)
    # a node of a link is in the stage with an element, a beam, or as the
    # face of a joint in it (the liner of a geosynthetic between two joints)
    faces: set[int] = set()
    if m.joints and len(s.active) == len(m.elements):
        try:
            for j, o in enumerate(joints_on(m, s)):
                if o:
                    faces.update(m.joints[j].minus)
                    faces.update(m.joints[j].plus)
        except (IndexError, TypeError):
            pass
    for k, lk in enumerate(m.links):
        if on[k] and isinstance(lk.a, int) and isinstance(lk.b, int) \
                and not all(n in alive or n in faces for n in (lk.a, lk.b)):
            add("link_node", f"link {k}", "a node of the link is not in this stage")


def _model_problems(m: EngineModel) -> list[Problem]:
    out: list[Problem] = []
    add = lambda rule, where, message: out.append(Problem(rule, where, message))

    if m.analysis not in ANALYSES:
        add("analysis", "model", f"analysis {m.analysis!r} is not one of {ANALYSES}")
    if len(m.nodes) < 3:
        add("nodes", "model", "fewer than three nodes")
    for n, xy in enumerate(m.nodes):
        if len(xy) != 2 or not _finite(*xy):
            add("nodes", f"node {n}", f"coordinates {xy!r} are not two finite numbers")
        elif m.analysis == AXISYMMETRIC and xy[0] < 0.0:
            add("node_left_of_axis", f"node {n}",
                f"x = r = {xy[0]!r} < 0: in axisymmetry the axis is x = 0 and "
                "the model lies on x >= 0")

    kinds = {len(e) for e in m.elements}
    if not m.elements and not m.beams:
        add("element_kind", "model", "no elements")
    elif not kinds <= set(ELEMENT_KINDS) or len(kinds) > 1:
        add("element_kind", "model",
            f"elements with {sorted(kinds)} nodes: all must be triangles of 3 or "
            "all of 6 nodes, or quadrilaterals of 4 or all of 8 (one kind per model)")
    elif m.full_integration and kinds != {8}:
        add("element_kind", "model",
            "the complete integration (3 x 3) is of the eight-node quadrilaterals (spec 038, D15)")
    used = set()
    n_nodes = len(m.nodes)
    for e, element in enumerate(m.elements):
        bad = [n for n in element if not (isinstance(n, int) and 0 <= n < n_nodes)]
        if bad:
            add("element_node", f"element {e}", f"nodes {bad} do not exist")
            continue
        used.update(element)
        if len(set(element)) != len(element):
            add("repeated_node", f"element {e}", f"repeats a node: {element}")
            continue
        if len(element) in QUADRILATERALS:
            _quadrilateral_problems(m, e, element, add)
            continue
        corners = [m.nodes[n] for n in element[:3]]
        if not all(len(c) == 2 and _finite(*c) for c in corners):
            continue
        area = _signed_area(*corners)
        longest = max(math.dist(corners[i], corners[(i + 1) % 3]) for i in range(3))
        if area <= SLIVER * longest ** 2:
            add("degenerate_element", f"element {e}",
                f"corner area {area:.3e}: zero, or the corners are not "
                "anticlockwise (Zienkiewicz and Taylor 2000, §4.2.1)")
    for b in m.beams:
        used.update(n for n in b.nodes if isinstance(n, int))
    for c in m.cut_elements:
        if isinstance(c, CutElement):
            used.update(n for q in c.points for n in q.nodes if isinstance(n, int))
    for lk in m.links:
        # a node of links only: the liner of a geosynthetic between two joints (spec 016)
        used.update(n for n in (lk.a, lk.b) if isinstance(n, int))
    if not m.elements and m.bolts:
        add("bolt", "model", "bolts need elements to be tied to")
    for n in range(n_nodes):
        if n not in used and (m.elements or m.beams):
            add("unused_node", f"node {n}", "belongs to no element: it would have no stiffness")
    out.extend(_beam_problems(m))
    out.extend(_bolt_problems(m))
    out.extend(_joint_problems(m))
    out.extend(_xfem_problems(m))
    out.extend(_infinite_problems(m))
    out.extend(_link_problems(m))

    if len(m.element_material) != len(m.elements):
        add("element_material", "model",
            f"{len(m.element_material)} material indices for {len(m.elements)} elements")
    for e, k in enumerate(m.element_material):
        if not (isinstance(k, int) and 0 <= k < len(m.materials)):
            add("element_material", f"element {e}", f"material {k!r} does not exist")
    used_points: dict[int, set[int]] = {}
    if any(mat.point_values for mat in m.materials):
        per = m.points_per_element
        tables = [m.element_material] + [st.element_material for st in m.stages
                                         if st.element_material is not None]
        for table in tables:
            for e, k in enumerate(table):
                if isinstance(k, int) and 0 <= k < len(m.materials) and m.materials[k].point_values:
                    used_points.setdefault(k, set()).update(range(e * per, (e + 1) * per))
    for k, mat in enumerate(m.materials):
        where = f"material {k}"
        _law_problems(m, mat.law, mat.unit_weight, where, add)
        if mat.point_values and isinstance(mat.law, DuncanChang):
            add("duncan_chang", where, "Duncan-Chang with parameters varying from point to "
                                       "point: no source for it (spec 022, D29)")
        elif mat.point_values and isinstance(mat.law, JointedRock):
            add("jointed_rock", where, "the jointed rock with parameters varying from point to "
                                       "point: not validated (spec 025, D15)")
        elif mat.point_values and isinstance(mat.law, HardeningSoil):
            add("hardening_soil", where, "Hardening Soil with parameters varying from point to "
                                         "point: not validated (spec 026, D15)")
        elif mat.point_values and isinstance(mat.law, StrainHardening):
            add("strain_hardening", where, "the hardening-softening law with parameters "
                                           "varying from point to point: not validated (spec "
                                           "024, D14)")
        elif mat.point_values and isinstance(mat.law, ModifiedCamClay):
            add("cam_clay", where, "modified Cam-Clay with parameters varying from point to "
                                   "point: its parameters are not E or c (spec 023, D14)")
        elif mat.point_values:
            _point_value_problems(m, k, mat, sorted(used_points.get(k, ())), where, add)
        _water_problems(mat, where, add)

    if m.initial_stresses is not None:
        if len(m.initial_stresses) != m.n_points:
            add("initial_stresses", "model",
                f"{len(m.initial_stresses)} initial stresses for {m.n_points} "
                "integration points")
        for i, s in enumerate(m.initial_stresses):
            if len(s) != 4 or not _finite(*s):
                add("initial_stresses", f"integration point {i}",
                    f"{s!r} is not four finite numbers")
    return out


def _law_problems(m: EngineModel, law, unit_weight: float, where: str, add) -> None:
    """The rules of a law of a material (spec 002, 008; spec 020, D8)."""
    if isinstance(law, JointedRock):
        # the jointed rock (spec 025, D11-D16): its families, and its matrix by
        # the rules of the matrix's own law
        for why in jointed_rock_problems(law):
            add("material", where, why)
        if isinstance(law.matrix, (Elastic, MohrCoulomb, HoekBrown)):
            _law_problems(m, law.matrix, unit_weight, where + ", its matrix", add)
        if m.analysis != PLANE_STRAIN:
            add("jointed_rock", where, "the jointed rock in axisymmetry: a family of inclined "
                                       "planes is not axisymmetric (spec 025, D14)")
        else:
            _validated(m, "JointedRock", where, add)
        return
    if isinstance(law, HardeningSoil):
        # Hardening Soil (spec 026, D3-D9): its own rules
        for why in hardening_soil_problems(law):
            add("material", where, why)
        if not (_finite(unit_weight) and unit_weight >= 0.0):
            add("material", where, "needs unit weight >= 0")
        _validated(m, "HardeningSoil", where, add)
        return
    if isinstance(law, StrainHardening):
        # the hardening-softening Mohr-Coulomb (spec 024, D2-D4): its own rules
        for why in strain_hardening_problems(law):
            add("material", where, why)
        if not (_finite(unit_weight) and unit_weight >= 0.0):
            add("material", where, "needs unit weight >= 0")
        _validated(m, "StrainHardening", where, add)
        return
    if isinstance(law, ModifiedCamClay):
        # the critical state law (spec 023, D2, D3, D7): its own parameters
        for why in cam_clay_problems(law):
            add("material", where, why)
        if not (_finite(unit_weight) and unit_weight >= 0.0):
            add("material", where, "needs unit weight >= 0")
        _validated(m, "ModifiedCamClay", where, add)
        return
    if isinstance(law, DuncanChang):
        # the hyperbolic law (spec 022, D29): its own parameters, no E and nu
        for why in duncan_chang_problems(law):
            add("material", where, why)
        if not (_finite(unit_weight) and unit_weight >= 0.0):
            add("material", where, "needs unit weight >= 0")
        return
    if isinstance(law, Anisotropic):
        # the anisotropic elasticity (spec 022, D7): its own constants, no E and nu
        for why in anisotropic_problems(law):
            add("material", where, why)
        if not (_finite(unit_weight) and unit_weight >= 0.0):
            add("material", where, "needs unit weight >= 0")
        return
    if not isinstance(law, (Elastic, MohrCoulomb, DruckerPrager, HoekBrown, PowerCurve)):
        add("material", where, f"unknown law {type(law).__name__}")
        return
    if not (_finite(law.young, law.poisson, unit_weight) and law.young > 0.0
            and -1.0 < law.poisson < 0.5 and unit_weight >= 0.0):
        add("material", where, "needs E > 0, -1 < nu < 0.5 and unit weight >= 0")
    if isinstance(law, MohrCoulomb):
        if not (_finite(law.cohesion, law.phi, law.psi) and law.cohesion >= 0.0
                and 0.0 <= law.psi <= law.phi < 0.5 * math.pi):
            add("material", where,
                "Mohr-Coulomb needs c >= 0 and 0 <= psi <= phi < 90 degrees")
        elif law.tension is not None and not (
                _finite(law.tension) and law.tension >= 0.0
                and (law.phi == 0.0 or law.tension < law.cohesion / math.tan(law.phi))):
            add("material", where,
                "the tension cut-off needs 0 <= sigma_t < c cot(phi): above it the "
                "Mohr-Coulomb apex already limits the tension (spec 008, D3)")
        else:
            for why in residual_problems(law):
                add("material", where, why)
        _validated(m, "MohrCoulomb", where, add)
    if isinstance(law, (DruckerPrager, HoekBrown)):
        for why in (drucker_prager_problems(law) if isinstance(law, DruckerPrager)
                    else hoek_brown_problems(law)):
            add("material", where, why)
    if isinstance(law, DruckerPrager):
        _validated(m, "DruckerPrager", where, add)
    if isinstance(law, PowerCurve):
        for why in power_curve_problems(law):
            add("material", where, why)
        _validated(m, "PowerCurve", where, add)
    if isinstance(law, HoekBrown):
        # axisymmetry since case 012, the brittle hole with the axial
        # symmetry imposed (spec 008, D12 as amended on 2026-12-04)
        _validated(m, "HoekBrown", where, add)


def _validated(m: EngineModel, law: str, where: str, add) -> None:
    """``plasticity_not_validated`` unless the element and the analysis of
    the model are among those a case validated the law with (VALIDATED)."""
    pairs, words = VALIDATED[law]
    if (m.nodes_per_element, m.analysis) not in pairs:
        add("plasticity_not_validated", where, words)


def _point_value_problems(m: EngineModel, k: int, mat: Material, points, where: str,
                          add) -> None:
    """The values per point of a material (spec 020, D12, D13): parameters
    of its law, one value per integration point, finite or None; and the law
    of every point of its elements valid (the first few wrong said)."""
    allowed = POINT_PARAMETERS.get(type(mat.law), ())
    for name, values in mat.point_values:
        if name not in allowed:
            add("point_values", where, f"{name!r} does not vary in {type(mat.law).__name__} "
                                       f"(only {allowed})")
            return
        if len(values) != m.n_points:
            add("point_values", where, f"{len(values)} values of {name!r} for {m.n_points} "
                                       "integration points")
            return
        if not all(v is None or _finite(v) for v in values):
            add("point_values", where, f"the values of {name!r} are finite numbers or None")
            return
    wrong = 0
    for g in points:
        found: list[str] = []
        _law_problems(m, law_at(mat, g), mat.unit_weight, f"{where}, integration point {g}",
                      lambda rule, w, message: found.append((rule, w, message)))
        for rule, w, message in found:
            if rule == "plasticity_not_validated":
                continue                    # said once for the material
            wrong += 1
            if wrong <= 5:
                add("point_values", w, message)
    if wrong > 5:
        add("point_values", where, f"and {wrong - 5} more points")


def _water_problems(mat: Material, where: str, add) -> None:
    """The pore water of a material (spec 019): the conductivity a tensor
    of three finite numbers, positive semi-definite; the storage finite and
    not negative."""
    k = mat.permeability
    if k is not None:
        if not (len(k) == 3 and _finite(*k) and k[0] >= 0.0 and k[1] >= 0.0
                and k[0] * k[1] - k[2] * k[2] >= -1e-12 * max(k[0] * k[1], 1e-300)):
            add("coupling", where, "the permeability needs (k_xx, k_yy, k_xy) finite with "
                                   "k_xx, k_yy >= 0 and k_xx k_yy >= k_xy^2")
    if not (_finite(mat.storage) and mat.storage >= 0.0):
        add("coupling", where, "the storage 1/M needs to be finite and >= 0")
    if not isinstance(mat.undrained, bool):
        add("coupling", where, "undrained is True or False")


def coupled_elements(m: EngineModel, i: int) -> tuple[bool, ...]:
    """Whether each element is coupled to its pore water in stage ``i``
    (spec 019, D6): an active element of an undrained material always; in a
    consolidation (a stage that lasts), an active element of a porous one
    (with a permeability) too."""
    s = m.stages[i]
    materials = material_of(m, i)
    out = []
    for e in range(len(m.elements)):
        mat = m.materials[materials[e]] if 0 <= materials[e] < len(m.materials) else None
        out.append(bool(s.active[e]) and mat is not None
                   and (mat.undrained or (s.duration > 0.0 and mat.permeability is not None)))
    return tuple(out)


def _coupling_stage_problems(m: EngineModel, i: int, s: Stage, add) -> None:
    """The pore water of a stage (spec 019): a duration finite and >= 0,
    theta in [1/2, 1], drained nodes that exist; the coupled elements, six-
    node triangles; a consolidation with some porous element; no joint of a
    plastic law next to a coupled element (D13: its strength would act on the
    total stress); the unit weight of the water > 0."""
    if not (_finite(s.duration) and s.duration >= 0.0):
        add("coupling", "duration", f"duration {s.duration!r} is not a number >= 0")
        return
    if not (_finite(s.theta) and 0.5 <= s.theta <= 1.0):
        add("coupling", "theta", f"theta {s.theta!r} is not in [1/2, 1] (Zienkiewicz and "
                                 "Taylor 2000, Eq. 19.89)")
    if not _finite(s.initial_excess):
        add("coupling", "initial excess", f"{s.initial_excess!r} is not a finite number")
        return
    if s.initial_excess and not s.duration > 0.0:
        add("coupling", "initial excess", "only a stage that lasts (a consolidation) starts from "
                                          "an excess given (spec 041, D6)")
    for n in s.drained:
        if not (isinstance(n, int) and 0 <= n < len(m.nodes)):
            add("coupling", f"drained node {n!r}", "the node does not exist")
    if len(s.active) != len(m.elements) or (s.element_material is not None
                                           and len(s.element_material) != len(m.elements)):
        return
    coupled = coupled_elements(m, i)
    if s.duration > 0.0 and not any(coupled):
        add("coupling", "elements", "a consolidation (a stage that lasts) with no active "
                                    "element of a porous or undrained material")
    if not any(coupled):
        return
    mats = material_of(m, i)
    if any(c and isinstance(m.materials[mats[e]].law, Anisotropic)
           for e, c in enumerate(coupled)):
        add("anisotropic", "elements", "an element of an anisotropic material coupled to its "
                                       "pore water: the coupling has no source here with an "
                                       "anisotropic stiffness (spec 022, D8)")
    if any(c and isinstance(m.materials[mats[e]].law, DuncanChang)
           for e, c in enumerate(coupled)):
        add("duncan_chang", "elements", "an element of a Duncan-Chang material coupled to its "
                                        "pore water: the source does the undrained case in total "
                                        "stress, with the parameters of an unconsolidated-"
                                        "undrained test (spec 022, D29)")
    if any(c and isinstance(m.materials[mats[e]].law, JointedRock)
           for e, c in enumerate(coupled)):
        add("jointed_rock", "elements", "an element of a jointed rock coupled to its pore "
                                        "water: the law is validated drained only (spec 025, "
                                        "D15)")
    if any(c and isinstance(m.materials[mats[e]].law, HardeningSoil)
           for e, c in enumerate(coupled)):
        add("hardening_soil", "elements", "an element of a Hardening Soil material coupled to its "
                                          "pore water: the law is validated drained only (spec "
                                          "026, D15)")
    if any(c and isinstance(m.materials[mats[e]].law, StrainHardening)
           for e, c in enumerate(coupled)):
        add("strain_hardening", "elements", "an element of a hardening-softening material "
                                            "coupled to its pore water: the law is validated "
                                            "drained only (spec 024, D14)")
    if any(c and isinstance(m.materials[mats[e]].law, ModifiedCamClay)
           for e, c in enumerate(coupled)):
        add("cam_clay", "elements", "an element of a modified Cam-Clay material coupled to its "
                                    "pore water: the law is validated drained only (spec 023, "
                                    "D14)")
    if any(c and any(n == "young" for n, _ in m.materials[mats[e]].point_values)
           for e, c in enumerate(coupled)):
        add("point_values", "elements", "an element coupled to its pore water with E varying "
                                        "from point to point: the coupling reads E by element "
                                        "(spec 020, D14)")
    if m.nodes_per_element != 6:
        add("coupling_element", "elements", "the coupling needs six-node triangles: the "
                                            "three-node one with a linear pressure fails the "
                                            "patch test (Zienkiewicz and Taylor 2000, §12.3; "
                                            "spec 019, D3)")
    if not (_finite(m.water_unit_weight) and m.water_unit_weight > 0.0):
        add("coupling", "model", "the unit weight of the water needs to be > 0")
    inst = joints_active(s, len(m.joints))
    for j, jt in enumerate(m.joints):
        if not inst[j] or not (0 <= jt.law < len(m.joint_laws)):
            continue
        if m.joint_laws[jt.law].criterion == _joint.ELASTIC:
            continue
        if any(e is not None and isinstance(e, int) and 0 <= e < len(coupled) and coupled[e]
               for e in jt.elements):
            add("joint_coupled", f"joint {j}",
                "a joint of a plastic law next to an element coupled to its pore water: its "
                "strength would act on the total stress (spec 019, D13)")
    # the stretches of the XFEM joints too (spec 036, D4)
    inst = xfem_active(s, m.n_xfem_joints)
    for k, sg in enumerate(m.xfem_segments):
        if not (isinstance(sg.joint, int) and 0 <= sg.joint < len(inst) and inst[sg.joint]
                and 0 <= sg.law < len(m.joint_laws)):
            continue
        if m.joint_laws[sg.law].criterion == _joint.ELASTIC:
            continue
        if any(isinstance(e, int) and 0 <= e < len(coupled) and coupled[e]
               for e in (sg.minus_element, sg.plus_element)):
            add("joint_coupled", f"XFEM stretch {k}",
                "an XFEM joint of a plastic law next to an element coupled to its pore water: "
                "its strength would act on the total stress (spec 019, D13; spec 036, D4)")


def _beam_problems(m: EngineModel) -> list[Problem]:
    """The sections and the beams (spec 013): valid sections; a beam with
    existing, distinct nodes, as many as its formulation takes (two, or
    three for Timoshenko), not of nought length and with its middle node
    inside; a rotation index per node; the rotations 0, 1, ... all used;
    no beams in axisymmetry (D12)."""
    out: list[Problem] = []
    add = lambda rule, where, message: out.append(Problem(rule, where, message))
    for k, s in enumerate(m.sections):
        if not isinstance(s, Section):
            add("section", f"section {k}", f"not a section: {type(s).__name__}")
            continue
        for why in _beam.section_problems(s):
            add("section", f"section {k}", why)
    if m.beams and m.analysis == AXISYMMETRIC:
        add("beam_axisymmetric", "model",
            "beams in axisymmetry are a shell of revolution, with a hoop force: out of spec 013 "
            "(D12)")
    seen = set()
    for j, b in enumerate(m.beams):
        where = f"beam {j}"
        if not (isinstance(b.section, int) and 0 <= b.section < len(m.sections)):
            add("beam", where, f"section {b.section!r} does not exist")
            continue
        section = m.sections[b.section]
        if not all(isinstance(n, int) and 0 <= n < len(m.nodes) for n in b.nodes):
            add("beam", where, f"nodes {b.nodes!r} do not all exist")
            continue
        if len(set(b.nodes)) != len(b.nodes):
            add("beam", where, f"repeats a node: {b.nodes}")
            continue
        if not _beam.nodes_for(section.formulation, len(b.nodes)):
            add("beam", where, f"{len(b.nodes)} nodes: a {section.formulation} beam has "
                               + ("two" if section.formulation == _beam.EULER_BERNOULLI
                                  else "two or three (spec 013, D1)"))
            continue
        if len(b.rotations) != len(b.nodes) or not all(
                isinstance(r, int) and not isinstance(r, bool) and r >= 0 for r in b.rotations):
            add("rotation", where, "one rotation index from 0 per node")
            continue
        seen.update(b.rotations)
        xy = [m.nodes[n] for n in b.nodes]
        if not all(len(c) == 2 and _finite(*c) for c in xy):
            continue
        ends = math.dist(xy[0], xy[-1])
        if ends <= SLIVER ** 0.5 * max(1.0, max(abs(v) for c in xy for v in c)):
            add("beam", where, "its ends are at the same place: a beam of no length")
        elif len(xy) == 3:
            # the middle node in the middle half of the chord (Zienkiewicz and
            # Taylor 2000, §9.2: no change of sign of the jacobian)
            ex, ey = (xy[2][0] - xy[0][0]) / ends, (xy[2][1] - xy[0][1]) / ends
            along = ((xy[1][0] - xy[0][0]) * ex + (xy[1][1] - xy[0][1]) * ey) / ends
            if not 0.25 < along < 0.75:
                add("beam", where, "the middle node is not in the middle half of the beam")
    n_rot = m.n_rotations
    missing = sorted(set(range(n_rot)) - seen)
    if missing and not any(p.rule == "rotation" for p in out):
        add("rotation", "model", f"rotations {missing[:8]} belong to no beam: the rotations are "
                                 "0, 1, ... every one of some beam")
    return out


def _bolt_problems(m: EngineModel) -> list[Problem]:
    """The bolt sections and the bolts (spec 014, D2, D12): valid sections;
    a bolt of two points or more, finite, on the straight line from its
    head to its tail and in order along it; a dof index or None per point,
    the tied ones with candidate elements that exist and contain them; per
    bar its interface elements (that exist and contain its mid point, with a
    section that has an interface stiffness) and whether it is tensioned;
    the dofs 0, 1, ... all used, each by one point; no bolts in
    axisymmetry."""
    out: list[Problem] = []
    add = lambda rule, where, message: out.append(Problem(rule, where, message))
    for k, s in enumerate(m.bolt_sections):
        if not isinstance(s, BoltSection):
            add("bolt_section", f"bolt section {k}", f"not a bolt section: {type(s).__name__}")
            continue
        for why in _bolt.section_problems(s):
            add("bolt_section", f"bolt section {k}", why)
    if m.bolts and m.analysis == AXISYMMETRIC:
        add("bolt_axisymmetric", "model",
            "a bolt in axisymmetry would be a ring: out of spec 014 (D12)")
    if m.bolts and m.nodes_per_element in QUADRILATERALS:
        add("bolt", "model", "bolts with quadrilaterals are out of spec 021 (D12)")
        return out
    n_elements = len(m.elements)
    shape = _solver.SHAPES.get(m.nodes_per_element)
    seen: dict[int, int] = {}
    for j, b in enumerate(m.bolts):
        where = f"bolt {j}"
        if not (isinstance(b.section, int) and 0 <= b.section < len(m.bolt_sections)):
            add("bolt", where, f"section {b.section!r} does not exist")
            continue
        n = len(b.points)
        if n < 2 or not all(len(p) == 2 and _finite(*p) for p in b.points):
            add("bolt", where, "needs two points or more, each two finite numbers")
            continue
        if not (len(b.dofs) == n and len(b.hosts) == n and len(b.bonds) == n - 1
                and len(b.tensioned) == n - 1):
            add("bolt", where, "one dof and one list of hosts per point, one list of interface "
                               "elements and one flag of tension per bar")
            continue
        (x0, y0), (x1, y1) = b.points[0], b.points[-1]
        length = math.hypot(x1 - x0, y1 - y0)
        if length <= SLIVER ** 0.5 * max(1.0, abs(x0), abs(y0), abs(x1), abs(y1)):
            add("bolt", where, "its head and its tail are at the same place: a bolt of no length")
            continue
        ex, ey = (x1 - x0) / length, (y1 - y0) / length
        along = [(p[0] - x0) * ex + (p[1] - y0) * ey for p in b.points]
        off = max(abs(-(p[0] - x0) * ey + (p[1] - y0) * ex) for p in b.points)
        if off > 1e-9 * length or any(s1 <= s0 for s0, s1 in zip(along, along[1:])):
            add("bolt", where, "its points are not on the line from its head to its tail, "
                               "in order and apart")
            continue
        section = m.bolt_sections[b.section]
        for k, (d, hosts) in enumerate(zip(b.dofs, b.hosts)):
            if d is not None:
                if not (isinstance(d, int) and not isinstance(d, bool) and d >= 0):
                    add("bolt", where, f"point {k}: its dof is a whole number from 0 or None")
                elif d in seen:
                    add("bolt", where, f"point {k}: dof {d} is already of a point of bolt "
                                       f"{seen[d]}")
                else:
                    seen[d] = j
                continue
            if not hosts:
                add("bolt", where, f"point {k} is tied and has no element to be tied in")
            for e in hosts:
                if not (isinstance(e, int) and 0 <= e < n_elements):
                    add("bolt", where, f"point {k}: element {e!r} does not exist")
                elif shape is not None and not _inside(m, shape, e, b.points[k]):
                    add("bolt", where, f"point {k} is not in element {e}")
        for k, (bond, tensioned) in enumerate(zip(b.bonds, b.tensioned)):
            if not isinstance(tensioned, bool):
                add("bolt", where, f"bar {k}: whether it is tensioned is true or false")
            if bond and not section.bond_stiffness > 0.0:
                add("bolt", where, f"bar {k} has an interface and its section no stiffness of it")
            middle = tuple(0.5 * (a + c) for a, c in zip(b.points[k], b.points[k + 1]))
            for e in bond:
                if not (isinstance(e, int) and 0 <= e < n_elements):
                    add("bolt", where, f"bar {k}: element {e!r} does not exist")
                elif shape is not None and not _inside(m, shape, e, middle):
                    add("bolt", where, f"bar {k}: its middle is not in element {e}")
    missing = sorted(set(range(m.n_bolt_dofs)) - set(seen))
    if missing and not any(p.rule == "bolt" for p in out):
        add("bolt", "model", f"bolt dofs {missing[:8]} belong to no point: they are 0, 1, ... "
                             "every one of some point")
    return out


def _inside(m: EngineModel, shape, e: int, xy) -> bool:
    """Whether the point ``xy`` is in element ``e`` (its map inverted)."""
    try:
        _loads.local_coordinates(shape, [m.nodes[n] for n in m.elements[e]], *xy)
    except (ValueError, ZeroDivisionError, ArithmeticError, IndexError, TypeError):
        return False
    return True


def _joint_problems(m: EngineModel) -> list[Problem]:
    """The joint laws and the joint elements (spec 015, D2, D3, D14): valid
    laws; a joint element with as many nodes on each face as its triangles
    have on a side (two, or three), existing, the two faces coincident and
    in the same order, its corners apart and the middle node at the middle;
    its two elements existing and having those nodes; an existing law; a
    stage of "slips from" from 0; no joints in axisymmetry."""
    out: list[Problem] = []
    add = lambda rule, where, message: out.append(Problem(rule, where, message))
    for k, law in enumerate(m.joint_laws):
        if not isinstance(law, JointLaw):
            add("joint_law", f"joint law {k}", f"not a joint law: {type(law).__name__}")
            continue
        for why in _joint.law_problems(law):
            add("joint_law", f"joint law {k}", why)
    if m.joints and m.analysis == AXISYMMETRIC:
        add("joint_axisymmetric", "model",
            "joints in axisymmetry are out of spec 015 (D14)")
    if m.joints and m.nodes_per_element in QUADRILATERALS:
        add("joint", "model", "joints with quadrilaterals are out of spec 021 (D12)")
        return out
    per_side = {3: 2, 6: 3}.get(m.nodes_per_element)
    n_nodes, n_elements = len(m.nodes), len(m.elements)
    for j, jt in enumerate(m.joints):
        where = f"joint element {j}"
        if not (isinstance(jt.law, int) and 0 <= jt.law < len(m.joint_laws)):
            add("joint", where, f"law {jt.law!r} does not exist")
        if not (isinstance(jt.slip_from, int) and not isinstance(jt.slip_from, bool)
                and jt.slip_from >= 0):
            add("joint", where, "the stage it slips from is a whole number from 0")
        if per_side is None or len(jt.minus) != per_side or len(jt.plus) != per_side:
            add("joint", where, f"needs {per_side} nodes on each face, those of a side of its "
                                "triangles")
            continue
        if not all(isinstance(n, int) and 0 <= n < n_nodes for n in (*jt.minus, *jt.plus)):
            add("joint", where, "a node that does not exist")
            continue
        if any(math.dist(m.nodes[a], m.nodes[b]) > 1e-9 * max(1.0, *map(abs, m.nodes[a]))
               for a, b in zip(jt.minus, jt.plus)):
            add("joint", where, "its two faces are not at the same place, node by node")
            continue
        a, b = m.nodes[jt.minus[0]], m.nodes[jt.minus[1]]
        length = math.dist(a, b)
        if length <= SLIVER ** 0.5 * max(1.0, *map(abs, (*a, *b))):
            add("joint", where, "its corners are at the same place: no length")
            continue
        if per_side == 3:
            # a curved side (spec 016) has its middle node off the middle of
            # its corners, inside the central half of the chord (Zienkiewicz
            # and Taylor 2000, §9.2, Fig. 9.6), and not far from it
            mid = m.nodes[jt.minus[2]]
            t = ((mid[0] - a[0]) * (b[0] - a[0]) + (mid[1] - a[1]) * (b[1] - a[1])) / length ** 2
            off = abs((mid[0] - a[0]) * (b[1] - a[1]) - (mid[1] - a[1]) * (b[0] - a[0])) / length
            if not (0.25 < t < 0.75 and off < 0.5 * length):
                add("joint", where, "its middle node is not between its corners (in the central "
                                    "half of the side)")
        if not (isinstance(jt.scale, (int, float)) and not isinstance(jt.scale, bool)
                and _finite(jt.scale) and jt.scale > 0.0):
            add("joint", where, "its scale is a number above 0")
        if jt.liner not in ("", "minus", "plus"):
            add("joint", where, 'the face of its liner is "minus", "plus" or none')
            continue
        faces = (("minus", jt.minus), ("plus", jt.plus))
        if not (len(jt.elements) == 2
                and all((e is None and name == jt.liner)
                        or (isinstance(e, int) and 0 <= e < n_elements)
                        for (name, _f), e in zip(faces, jt.elements))):
            add("joint", where, "needs the element of each face, existing (None only for the "
                                "face of its liner, spec 016)")
            continue
        beam_nodes = ({n for b in m.beams for n in b.nodes} | {n for lk in m.links
                                                               for n in (lk.a, lk.b)}
                      if jt.liner else set())
        for (name, face), e in zip(faces, jt.elements):
            if name == jt.liner and not set(face) <= beam_nodes:
                add("joint", where, "the face of its liner has nodes of no beam or link")
            if e is not None and not set(face) <= set(m.elements[e]):
                add("joint", where, f"element {e} does not have the nodes of its face")
    return out


def _infinite_problems(m: EngineModel) -> list[Problem]:
    """The infinite elements (spec 016, D1, D2): plane strain; a pole when
    there are any; per side, as many nodes as its triangles have on a side,
    existing; its triangle existing and having them; the pole on its inner
    side (the domain's, the left)."""
    out: list[Problem] = []
    add = lambda rule, where, message: out.append(Problem(rule, where, message))
    if not m.infinites:
        return out
    if m.analysis == AXISYMMETRIC:
        add("infinite_axisymmetric", "model",
            "infinite elements in axisymmetry are out of spec 016")
    if m.nodes_per_element in QUADRILATERALS:
        add("infinite", "model", "infinite elements with quadrilaterals are out of spec 021 (D12)")
        return out
    pole = m.infinite_pole
    if pole is None or len(pole) != 2 or not _finite(*pole):
        add("infinite", "model", "infinite elements need their pole, two finite numbers")
        pole = None
    per_side = {3: 2, 6: 3}.get(m.nodes_per_element)
    n_nodes, n_elements = len(m.nodes), len(m.elements)
    for k, f in enumerate(m.infinites):
        where = f"infinite element {k}"
        if per_side is None or len(f.nodes) != per_side:
            add("infinite", where, f"needs {per_side} nodes, those of a side of its triangles")
            continue
        if not all(isinstance(n, int) and 0 <= n < n_nodes for n in f.nodes):
            add("infinite", where, "a node that does not exist")
            continue
        if not (isinstance(f.element, int) and 0 <= f.element < n_elements):
            add("infinite", where, f"element {f.element!r} does not exist")
            continue
        if not set(f.nodes) <= set(m.elements[f.element]):
            add("infinite", where, f"element {f.element} does not have its nodes")
            continue
        if _anisotropic_somewhere(m, f.element):
            add("anisotropic", where, "an infinite element on an element of an anisotropic "
                                      "material: it takes the E and nu of an isotropic one "
                                      "(spec 016; spec 022, D8)")
        if _anisotropic_somewhere(m, f.element, DuncanChang):
            add("duncan_chang", where, "an infinite element on an element of a Duncan-Chang "
                                       "material: it takes a constant E and nu (spec 016; "
                                       "spec 022, D29)")
        if _anisotropic_somewhere(m, f.element, ModifiedCamClay):
            add("cam_clay", where, "an infinite element on an element of a modified Cam-Clay "
                                   "material: it takes a constant E and nu (spec 016; spec 023, "
                                   "D14)")
        if pole is not None:
            for why in _infinite.side_problems(tuple(m.nodes[n] for n in f.nodes), pole):
                add("infinite", where, why)
    return out


def _anisotropic_somewhere(m: EngineModel, e: int, kind=Anisotropic) -> bool:
    """Whether element ``e`` is of an anisotropic material (of a law of
    ``kind``) in some stage."""
    tables = [m.element_material] + [s.element_material for s in m.stages
                                     if s.element_material is not None]
    for table in tables:
        k = table[e] if e < len(table) else None
        if isinstance(k, int) and 0 <= k < len(m.materials) \
                and isinstance(m.materials[k].law, kind):
            return True
    return False


def _link_problems(m: EngineModel) -> list[Problem]:
    """The links (spec 016, D6): valid laws; per link, its nodes existing,
    its direction a unit vector, its length above nought and, when its
    nodes are apart, the distance between them along its direction."""
    out: list[Problem] = []
    add = lambda rule, where, message: out.append(Problem(rule, where, message))
    for k, law in enumerate(m.link_laws):
        if not isinstance(law, LinkLaw):
            add("link_law", f"link law {k}", f"not a link law: {type(law).__name__}")
            continue
        for why in _link.law_problems(law):
            add("link_law", f"link law {k}", why)
    n_nodes = len(m.nodes)
    for k, lk in enumerate(m.links):
        where = f"link {k}"
        if not (isinstance(lk.law, int) and 0 <= lk.law < len(m.link_laws)):
            add("link", where, f"law {lk.law!r} does not exist")
        if not all(isinstance(n, int) and 0 <= n < n_nodes for n in (lk.a, lk.b)):
            add("link", where, "a node that does not exist")
            continue
        e = lk.direction
        if not (len(e) == 2 and _finite(*e) and abs(math.hypot(*e) - 1.0) < 1e-9):
            add("link", where, "its direction is not a unit vector")
            continue
        if not (_finite(lk.length) and lk.length > 0.0):
            add("link", where, "its length is a number above 0")
            continue
        (xa, ya), (xb, yb) = m.nodes[lk.a], m.nodes[lk.b]
        d = math.hypot(xb - xa, yb - ya)
        if d > 1e-12 * max(1.0, abs(xa), abs(ya)):
            if abs(d - lk.length) > 1e-9 * d or abs((xb - xa) * e[1] - (yb - ya) * e[0]) > 1e-9 * d \
                    or (xb - xa) * e[0] + (yb - ya) * e[1] <= 0.0:
                add("link", where, "its direction and its length are not those of a to b")
    return out


def _xfem_problems(m: EngineModel) -> list[Problem]:
    """The XFEM joints (spec 031, D1, D2, D11): plane strain and triangles;
    every cut element existing, once, with points of as many nodes as its
    element, existing, whose weights add up to 1; every stretch with its two
    elements, their nodes, its points, an existing law and joint, a stage of
    "slips from" from 0; the copies it separates, existing."""
    out: list[Problem] = []
    add = lambda rule, where, message: out.append(Problem(rule, where, message))
    if not (m.cut_elements or m.xfem_segments or m.xfem_separated):
        return out
    if m.analysis == AXISYMMETRIC:
        add("xfem", "model", "XFEM joints in axisymmetry are out of spec 031 (D1)")
    k = m.nodes_per_element
    if k not in (3, 6):
        add("xfem", "model", "XFEM joints need triangles of three or six nodes (spec 031, D1)")
        return out
    n_nodes, n_elements = len(m.nodes), len(m.elements)
    seen = set()
    for c in m.cut_elements:
        if not (isinstance(c, CutElement) and isinstance(c.element, int)
                and 0 <= c.element < n_elements) or c.element in seen:
            add("xfem", "cut elements", f"{c!r}: an element that does not exist, or twice")
            continue
        seen.add(c.element)
        where = f"cut element {c.element}"
        if not c.points or any(len(q.nodes) != k or len(q.local) != 3 for q in c.points):
            add("xfem", where, f"needs points of {k} nodes and three local coordinates")
            continue
        if not all(isinstance(n, int) and 0 <= n < n_nodes for q in c.points for n in q.nodes):
            add("xfem", where, "a node that does not exist")
        if abs(sum(q.weight for q in c.points) - 1.0) > 1e-9 or any(
                not (_finite(q.weight) and q.weight > 0.0) for q in c.points):
            add("xfem", where, "the weights of its points are above 0 and add up to 1")
    for s, sg in enumerate(m.xfem_segments):
        where = f"XFEM stretch {s}"
        if not (isinstance(sg.law, int) and 0 <= sg.law < len(m.joint_laws)):
            add("xfem", where, f"law {sg.law!r} does not exist")
        if not (isinstance(sg.joint, int) and 0 <= sg.joint < m.n_xfem_joints):
            add("xfem", where, f"XFEM joint {sg.joint!r} does not exist")
        if not (isinstance(sg.slip_from, int) and not isinstance(sg.slip_from, bool)
                and sg.slip_from >= 0):
            add("xfem", where, "the stage it slips from is a whole number from 0")
        n_points = 3 if k == 6 else 2
        if not all(isinstance(e, int) and 0 <= e < n_elements
                   for e in (sg.minus_element, sg.plus_element)):
            add("xfem", where, "an element that does not exist")
            continue
        if (len(sg.minus) != k or len(sg.plus) != k or len(sg.minus_local) != n_points
                or len(sg.plus_local) != n_points):
            add("xfem", where, f"needs {k} nodes on each side and {n_points} points")
            continue
        if not all(isinstance(n, int) and 0 <= n < n_nodes for n in (*sg.minus, *sg.plus)):
            add("xfem", where, "a node that does not exist")
        if math.dist(sg.start, sg.end) <= 0.0:
            add("xfem", where, "no length")
    if m.infinites:
        add("xfem", "model", "XFEM joints with infinite elements: out of spec 031 (D1)")
    if m.bolts:
        add("xfem", "model", "XFEM joints with bolts: out of spec 031 (D1)")
    copied = {n for a, b, _j in m.xfem_separated for n in (a, b)}
    if copied & ({n for b in m.beams for n in b.nodes} | {n for lk in m.links
                                                          for n in (lk.a, lk.b)}):
        add("xfem", "model", "a liner or a link on a node an XFEM joint separates: out of "
                             "spec 031 (D1)")
    for a, b, j in m.xfem_separated:
        if not (all(isinstance(n, int) and 0 <= n < n_nodes for n in (a, b))
                and isinstance(j, int) and 0 <= j < m.n_xfem_joints):
            add("xfem", "separated copies", f"({a}, {b}, {j}): a node or a joint that does "
                                            "not exist")
    return out


def xfem_active(s: Stage, n: int) -> tuple[bool, ...]:
    """Whether each of the ``n`` XFEM joints is installed in stage ``s``."""
    return (True,) * n if s.xfem_active is None else tuple(bool(a) for a in s.xfem_active)


def segments_on(m: EngineModel, s: Stage) -> tuple[bool, ...]:
    """Whether each XFEM stretch is in stage ``s``: its joint installed and
    the elements of its two sides active (spec 031, D9)."""
    inst = xfem_active(s, m.n_xfem_joints)
    return tuple(inst[sg.joint] and s.active[sg.minus_element] and s.active[sg.plus_element]
                 for sg in m.xfem_segments)


def _xfem_stage_problems(m: EngineModel, i: int, s: Stage, add) -> None:
    """The XFEM joints of a stage (spec 031, D1, D9): one flag per joint; no
    thermal strain with them (spec 036, D7: the water, the coupling and the
    dynamics are fine since spec 036)."""
    if not (m.cut_elements or m.xfem_segments or m.n_xfem_joints):
        return
    if s.xfem_active is not None and len(s.xfem_active) != m.n_xfem_joints:
        add("xfem", "XFEM joints", f"{len(s.xfem_active)} flags for {m.n_xfem_joints} XFEM joints")
    if s.thermal_strains is not None and any(s.thermal_strains):
        add("xfem", "XFEM joints", "XFEM joints with a thermal strain: out of spec 036 (D7)")
    d = getattr(s, "dynamic", None)
    if d is not None and m.cut_elements:
        sides = [(a.element, "a boundary that absorbs") for a in d.absorbing]
        sides += [(e, "a free field") for f in d.free_fields for e, _side in f.sides]
        sides += [(w.element, "a dynamic input") for w in d.inputs]
        sides += [(f.element, "a dynamic force on a side") for f in d.side_forces]
        for e, what in sides:
            if isinstance(e, int) and m.cut(e) is not None:
                add("xfem", f"element {e}", f"{what} on a side of an element an XFEM joint cuts: "
                                            "out of spec 036 (D6)")


def links_active(s: Stage, n: int) -> tuple[bool, ...]:
    """Whether each of the ``n`` links is installed in stage ``s``."""
    return (True,) * n if s.links_active is None else tuple(bool(a) for a in s.links_active)


def joints_active(s: Stage, n: int) -> tuple[bool, ...]:
    """Whether each of the ``n`` joint elements is installed in stage ``s``."""
    return (True,) * n if s.joints_active is None else tuple(bool(a) for a in s.joints_active)


def joints_on(m: EngineModel, s: Stage) -> tuple[bool, ...]:
    """Whether each joint element is in stage ``s``: installed, with the
    elements of its two faces active (spec 015, D7)."""
    inst = joints_active(s, len(m.joints))
    return tuple(inst[j] and all(s.active[e] for name, e in zip(("minus", "plus"), jt.elements)
                                 if name != jt.liner)
                 for j, jt in enumerate(m.joints))


def _joint_stage_problems(m: EngineModel, i: int, s: Stage, add) -> None:
    """The joints of a stage (D7): one flag per joint element. A stage with
    water is fine since spec 036 (D2): the pressure inside a joint is that
    of the ground (``analysis.joint_water_force``)."""
    nj = len(m.joints)
    if s.joints_active is not None and len(s.joints_active) != nj:
        add("joints_active", "joints", f"{len(s.joints_active)} flags for {nj} joint elements")


def bolts_active(s: Stage, n: int) -> tuple[bool, ...]:
    """Whether each of the ``n`` bolts is installed in stage ``s``."""
    return (True,) * n if s.bolts_active is None else tuple(bool(a) for a in s.bolts_active)


def bolt_hosts(m: EngineModel, s: Stage, j: int) -> tuple[list, list] | None:
    """(the element of every point of bolt ``j`` in stage ``s``, None for
    its own dofs; the element of the interface of every bar, None for none):
    the first active candidate. None if a tied point or an interface has no
    active candidate (D8)."""
    b = m.bolts[j]
    points, bars = [], []
    for d, hosts in zip(b.dofs, b.hosts):
        if d is not None:
            points.append(None)
            continue
        live = [e for e in hosts if s.active[e]]
        if not live:
            return None
        points.append(live[0])
    for bond in b.bonds:
        if not bond:
            bars.append(None)
            continue
        live = [e for e in bond if s.active[e]]
        if not live:
            return None
        bars.append(live[0])
    return points, bars


def _bolt_stage_problems(m: EngineModel, i: int, s: Stage, add) -> None:
    """The bolts of a stage (D8, D9): one flag per bolt; every installed
    bolt tied to active elements; its loads on its own dofs."""
    nb = len(m.bolts)
    if s.bolts_active is not None and len(s.bolts_active) != nb:
        add("bolts_active", "bolts", f"{len(s.bolts_active)} flags for {nb} bolts")
        return
    on = bolts_active(s, nb)
    if len(s.active) == len(m.elements):
        for j in range(nb):
            if on[j] and bolt_hosts(m, s, j) is None:
                add("bolt_host", f"bolt {j}",
                    "a tied point or an interface of the bolt is in no active element: take the "
                    "bolt out before (spec 014, D8)")
    for q in s.bolt_loads:
        if not (isinstance(q.bolt, int) and 0 <= q.bolt < nb):
            add("bolt_load", f"load on bolt {q.bolt!r}", "the bolt does not exist")
            continue
        if not on[q.bolt]:
            add("bolt_load", f"load on bolt {q.bolt}", "the bolt is not installed in this stage")
        b = m.bolts[q.bolt]
        if not (isinstance(q.point, int) and 0 <= q.point < len(b.dofs)) \
                or b.dofs[q.point] is None:
            add("bolt_load", f"load on bolt {q.bolt}",
                f"point {q.point!r} is not a point of the bolt with a dof of its own (a force on a "
                "tied point is a point load on the rock)")
        if not _finite(q.force):
            add("finite", f"load on bolt {q.bolt}", "force not finite")


def _beam_stage_problems(m: EngineModel, i: int, s: Stage, add) -> set[int]:
    """The beams of a stage; the nodes of its active beams."""
    alive: set[int] = set()
    nb = len(m.beams)
    if s.beams_active is not None and len(s.beams_active) != nb:
        add("beams_active", "beams", f"{len(s.beams_active)} flags for {nb} beams")
        return alive
    active = [True] * nb if s.beams_active is None else [bool(a) for a in s.beams_active]
    for j, b in enumerate(m.beams):
        if active[j]:
            alive.update(n for n in b.nodes if isinstance(n, int))
    n_rot = m.n_rotations
    for r in s.rotation_restraints:
        if not (isinstance(r, int) and 0 <= r < n_rot):
            add("rotation_restraint", f"rotation {r!r}", "the rotation does not exist")
    for q in s.beam_loads:
        if not (isinstance(q.beam, int) and 0 <= q.beam < nb):
            add("beam_load", f"load on beam {q.beam!r}", "the beam does not exist")
            continue
        if not active[q.beam]:
            add("beam_load", f"load on beam {q.beam}", "the beam is not installed in this stage")
        if not (len(q.start) == 2 and len(q.end) == 2 and _finite(*q.start, *q.end)):
            add("finite", f"load on beam {q.beam}", "load not two finite numbers")
    return alive


def beams_active(s: Stage, n: int) -> tuple[bool, ...]:
    """Whether each of the ``n`` beams is installed in stage ``s``."""
    return (True,) * n if s.beams_active is None else tuple(bool(a) for a in s.beams_active)


def _stage_problems(m: EngineModel, i: int, s: Stage) -> list[Problem]:
    out: list[Problem] = []
    add = lambda rule, where, message: out.append(Problem(rule, f"stage {i}, {where}", message))
    n_nodes, n_elements = len(m.nodes), len(m.elements)

    if not (isinstance(s.steps, int) and s.steps >= 1 and isinstance(s.max_iterations, int)
            and s.max_iterations >= 1 and isinstance(s.max_cuts, int) and s.max_cuts >= 0
            and _finite(s.tolerance) and s.tolerance > 0.0):
        add("stage_settings", "settings",
            "needs steps >= 1, max_iterations >= 1, max_cuts >= 0 and tolerance > 0")
    if s.factors is not None and s.automatic is not None:
        add("stage_settings", "steps", "the load factors or the automatic size, not both")
    elif s.factors is not None:
        for why in factor_problems(s.factors):
            add("stage_settings", "factors", why)
    elif s.automatic is not None:
        for why in s.automatic.problems():
            add("stage_settings", "automatic", why)
    if s.line_search is not None:
        for why in s.line_search.problems():
            add("stage_settings", "line_search", why)
    if s.regularized is not None:
        for why in s.regularized.problems():
            add("stage_settings", "regularized", why)
    if not (len(s.seismic) == 2 and _finite(*s.seismic)):
        add("seismic", "coefficients", f"(kh, kv) has to be two finite numbers, not {s.seismic!r}")
    if s.thermal_strains is not None:
        if len(s.thermal_strains) != m.n_points:
            add("thermal_strain", "integration points",
                f"{len(s.thermal_strains)} thermal strains for {m.n_points} integration points")
        elif not _finite(*s.thermal_strains):
            add("thermal_strain", "integration points", "not all finite")
    if s.beam_thermal_strains is not None:
        if len(s.beam_thermal_strains) != len(m.beams):
            add("thermal_strain", "beams",
                f"{len(s.beam_thermal_strains)} lists of thermal strains for {len(m.beams)} beams")
        elif not all(_finite(*row) for row in s.beam_thermal_strains):
            add("thermal_strain", "beams", "not all finite")
    for name in ("pore_pressures", "unit_weights"):
        values = getattr(s, name)
        if values is None:
            continue
        if len(values) != m.n_points:
            add(name, "integration points",
                f"{len(values)} values for {m.n_points} integration points")
        elif not _finite(*values) or (name == "unit_weights" and min(values) < 0.0):
            add(name, "integration points",
                "not all finite" + (" and >= 0" if name == "unit_weights" else ""))
    if len(s.active) != n_elements:
        add("active", "elements", f"{len(s.active)} active flags for {n_elements} elements")
        return out
    if s.element_material is not None:
        if len(s.element_material) != n_elements:
            add("stage_material", "elements",
                f"{len(s.element_material)} material indices for {n_elements} elements")
        else:
            for e, k in enumerate(s.element_material):
                if not (isinstance(k, int) and 0 <= k < len(m.materials)):
                    add("stage_material", f"element {e}", f"material {k!r} does not exist")
    out.extend(_held_problems(m, i, s))
    _coupling_stage_problems(m, i, s, add)
    dynamic_problems(m, i, s, add)
    alive = _beam_stage_problems(m, i, s, add)
    _bolt_stage_problems(m, i, s, add)
    _joint_stage_problems(m, i, s, add)
    _xfem_stage_problems(m, i, s, add)
    if not any(s.active) and not alive:
        add("no_active_element", "elements", "no element is active")
    for e, element in enumerate(m.elements):
        if s.active[e]:
            # a cut element's: those of its parts (spec 031)
            alive.update(element if not m.cut_elements else m.element_nodes(e))
    _support_stage_problems(m, s, alive, add)

    def node_ok(n: int, what: str, active: bool = True) -> bool:
        """The node exists and, if ``active``, has an active element: a
        load or an imposed displacement on a node out of the system would be
        lost. A restraint there is harmless (it holds nothing), so it only
        has to exist: the boundary of a region excavated later keeps its
        restraints."""
        if not (isinstance(n, int) and 0 <= n < n_nodes):
            add("node", f"{what} on node {n!r}", "the node does not exist")
            return False
        if active and n not in alive:
            add("inactive_node", f"{what} on node {n}",
                "the node has no active element in this stage")
            return False
        return True

    def on_axis(n: int) -> bool:
        return m.analysis == AXISYMMETRIC and m.nodes[n][0] == 0.0

    restrained = set()
    for r in s.restraints:
        if node_ok(r.node, "restraint", active=False):
            restrained.update(2 * r.node + c for c, held in ((0, r.x), (1, r.y)) if held)
    imposed = set()
    for d in s.imposed:
        if not node_ok(d.node, "imposed displacement"):
            continue
        if d.component not in (0, 1):
            add("component", f"imposed displacement on node {d.node}",
                f"component {d.component!r} is not 0 (x) or 1 (y)")
            continue
        if not _finite(d.value):
            add("finite", f"imposed displacement on node {d.node}", "value not finite")
        dof = 2 * d.node + d.component
        if dof in restrained:
            add("restrained_and_imposed", f"node {d.node}",
                f"component {d.component} is both restrained and imposed")
        if dof in imposed:
            add("imposed_twice", f"node {d.node}",
                f"component {d.component} is imposed twice")
        imposed.add(dof)
        if on_axis(d.node) and d.component == 0 and d.value != 0.0:
            add("imposed_on_axis", f"node {d.node}",
                "a radial displacement on the axis: u_r = 0 there by symmetry "
                "(spec 002, D1 bis)")
    for f in s.nodal_loads:
        if not node_ok(f.node, "nodal load"):
            continue
        if not _finite(f.fx, f.fy):
            add("finite", f"nodal load on node {f.node}", "force not finite")
        if on_axis(f.node) and f.fx != 0.0:
            add("load_on_axis", f"nodal load on node {f.node}",
                "a radial force on the axis would go into the reaction of u_r = 0 "
                "(spec 002, D1 bis)")

    def element_ok(e: int, what: str) -> bool:
        if not (isinstance(e, int) and 0 <= e < n_elements):
            add("element", f"{what} on element {e!r}", "the element does not exist")
            return False
        if not s.active[e]:
            add("inactive_element", f"{what} on element {e}",
                "the element is not active in this stage")
            return False
        return True

    for p in s.point_loads:
        if element_ok(p.element, "point load") and not _finite(p.x, p.y, p.fx, p.fy):
            add("finite", f"point load on element {p.element}", "position or force not finite")
    for q in s.edge_loads:
        if not element_ok(q.element, "edge load"):
            continue
        sides = (0, 1, 2, 3) if len(m.elements[q.element]) in QUADRILATERALS else (0, 1, 2)
        if q.side not in sides:
            add("side", f"edge load on element {q.element}",
                f"side {q.side!r} is not " + ", ".join(map(str, sides[:-1])) + f" or {sides[-1]}")
        if not (len(q.start) == 2 and len(q.end) == 2 and _finite(*q.start, *q.end)):
            add("finite", f"edge load on element {q.element}", "traction not two finite numbers")
        if q.water is not None:
            gamma_w, surface = q.water
            if not (_finite(gamma_w) and gamma_w >= 0.0 and surface
                    and all(len(p) == 2 and _finite(*p) for p in surface)
                    and all(a[0] < b[0] for a, b in zip(surface, surface[1:]))):
                add("water", f"edge load on element {q.element}",
                    "the water over a side is a unit weight, not negative, and a free surface of "
                    "one or more points (x, level) with x rising (spec 041, D2)")
    return out


def material_of(m: EngineModel, i: int) -> tuple[int, ...]:
    """The material of every element in stage ``i`` (spec 012, D3): the
    stage's, or the model's when the stage gives none."""
    own = m.stages[i].element_material
    return m.element_material if own is None else own


def held_of(s: Stage, e: int) -> float:
    """The fraction of the excavation force of element ``e`` held at the end
    of stage ``s`` (0 when the stage gives none)."""
    return 0.0 if s.held is None else s.held[e]


def _held_problems(m: EngineModel, i: int, s: Stage) -> list[Problem]:
    """The rules of ``held`` (spec 012, D1): one per element, finite, from 0
    to 1; only on an element out of the stage; not rising while the element
    stays out (the pressure of the wall goes down monotonically: Alcoverro
    2009, §1); and nought before the element comes back (the force held
    would vanish unsaid)."""
    out: list[Problem] = []
    where = f"stage {i}"
    n = len(m.elements)
    if s.held is not None:
        if len(s.held) != n:
            return [Problem("held", f"{where}, elements", f"{len(s.held)} fractions held for "
                                                          f"{n} elements")]
        if not _finite(*s.held) or min(s.held) < 0.0 or max(s.held) > 1.0:
            return [Problem("held", f"{where}, elements",
                            "the fractions held are finite numbers from 0 to 1")]
        for e, h in enumerate(s.held):
            if h > 0.0 and s.active[e]:
                out.append(Problem("held", f"{where}, element {e}",
                                   "an active element holds no excavation force"))
    if i == 0:
        return out
    before = m.stages[i - 1]
    if before.held is None or len(before.held) != n or len(before.active) != n:
        return out
    for e in range(n):
        was = before.held[e]
        if not isinstance(was, (int, float)) or was <= 0.0 or before.active[e]:
            continue
        if s.active[e]:
            out.append(Problem("held", f"{where}, element {e}",
                               f"comes back with {was:g} of its excavation force held in "
                               f"stage {i - 1}: release it first"))
        elif held_of(s, e) > was:
            out.append(Problem("held", f"{where}, element {e}",
                               f"the fraction held rises from {was:g} to {held_of(s, e):g}: "
                               "the force is only released (spec 012, D1)"))
    return out


def drucker_prager_problems(law: DruckerPrager) -> list[str]:
    """Why a Drucker-Prager is not valid (spec 008, RF-7, D7): c >= 0,
    0 <= psi <= phi < 90 degrees, a known match."""
    out = []
    if not (_finite(law.cohesion, law.phi, law.psi) and law.cohesion >= 0.0
            and 0.0 <= law.psi <= law.phi < 0.5 * math.pi):
        out.append("Drucker-Prager needs c >= 0 and 0 <= psi <= phi < 90 degrees")
    if law.fit not in FITS:
        out.append(f"the match {law.fit!r} is not one of {FITS}")
    return out


def hoek_brown_problems(law: HoekBrown) -> list[str]:
    """Why a generalized Hoek-Brown is not valid (spec 008, RF-7, D8):
    sigma_ci > 0, m_b > 0, 0 <= s <= 1, 0.5 <= a < 1 (Hoek, Carranza-Torres
    and Corkum 2002: a from 1/2 for GSI = 100 up), 0 <= m_g <= m_b; the
    residual values, all three or none, not above the peak, m_g <= m_b_r.
    Nothing is corrected."""
    out = []
    if not (_finite(law.sigma_ci, law.mb, law.s, law.a, law.mg) and law.sigma_ci > 0.0
            and law.mb > 0.0 and 0.0 <= law.s <= 1.0 and 0.5 <= law.a < 1.0):
        return ["Hoek-Brown needs sigma_ci > 0, m_b > 0, 0 <= s <= 1 and 0.5 <= a < 1"]
    if not 0.0 <= law.mg <= law.mb:
        out.append("the dilatancy parameter needs 0 <= m_g <= m_b (D8)")
    res = (law.residual_mb, law.residual_s, law.residual_a)
    if any(x is not None for x in res):
        if any(x is None for x in res):
            out.append("the residual values need m_b_r, s_r and a_r together")
        elif not (_finite(*res) and 0.0 < res[0] <= law.mb and 0.0 <= res[1] <= law.s
                  and 0.5 <= res[2] < 1.0):
            out.append("the residual values need 0 < m_b_r <= m_b, 0 <= s_r <= s and "
                       "0.5 <= a_r < 1 (not above the peak)")
        elif law.mg > res[0]:
            out.append("the dilatancy parameter is above the residual m_b (m_g <= m_b_r, D6)")
    return out


def residual_problems(law: MohrCoulomb) -> list[str]:
    """Why the residual values of a Mohr-Coulomb are not valid (spec 008,
    RF-7, D5, D6): both c_r and phi_r or neither; c_r >= 0 and
    psi <= phi_r; not above the peak (c_r <= c, phi_r <= phi, sigma_t_r <=
    sigma_t); a residual tension exactly when there is a cut-off, in its
    range (D3). Nothing is corrected."""
    c_r, phi_r, t_r = law.residual_cohesion, law.residual_phi, law.residual_tension
    if c_r is None and phi_r is None:
        return [] if t_r is None else ["a residual tension without residual c and phi"]
    if c_r is None or phi_r is None:
        return ["the residual values need both c_r and phi_r"]
    if not (_finite(c_r, phi_r) and c_r >= 0.0 and 0.0 <= phi_r < 0.5 * math.pi):
        return ["the residual values need c_r >= 0 and 0 <= phi_r < 90 degrees"]
    out = []
    if c_r > law.cohesion or phi_r > law.phi:
        out.append("the residual values are above the peak ones (c_r <= c, phi_r <= phi)")
    if law.psi > phi_r:
        out.append("the dilatancy is above the residual friction (psi <= phi_r, D6)")
    if (law.tension is None) != (t_r is None):
        out.append("a residual tension exactly when there is a tension cut-off")
    elif t_r is not None and not (_finite(t_r) and 0.0 <= t_r <= law.tension
                                  and (phi_r == 0.0 or t_r < c_r / math.tan(phi_r))):
        out.append("the residual tension needs 0 <= sigma_t_r <= sigma_t and "
                   "sigma_t_r < c_r cot(phi_r)")
    return out


def problems(m: EngineModel) -> list[Problem]:
    """Every problem of the input, in the order found (empty when valid)."""
    out = _model_problems(m)
    if not m.stages:
        out.append(Problem("no_stage", "model", "no stages"))
    for i, s in enumerate(m.stages):
        out.extend(_stage_problems(m, i, s))
    return out


def validate(m: EngineModel) -> EngineModel:
    """The model itself when it is valid; InputError with every problem
    otherwise (spec 002, RF-2)."""
    found = problems(m)
    if found:
        raise InputError(found)
    return m
