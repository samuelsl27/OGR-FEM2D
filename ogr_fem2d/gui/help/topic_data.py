# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The pages of the calculations (spec 032, D8; RF-7): what each one does, the
scientific sources of its formulas (author and year, as their specs give
them), the values by default that change its result (rule 12), and the
validation cases that check it, as links. The texts are in English through
``tr()``; their Spanish is in ``i18n/es_help_topics.py``. The sources are
names and years, not translated.

A test holds every case of ``validacion/casos`` to some topic, and every
case named here to a folder.

Author: Samuel Sáez López
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Topic:
    key: str
    title: str
    what: tuple
    sources: tuple
    defaults: tuple
    cases: tuple        # the number of each case: "001"


TOPICS = (
    Topic('elastic', 'Elastic materials, elements and mesh',
          (
           'Linear elastic materials, isotropic or anisotropic (transversely isotropic or orthotropic, at an angle of their own), with E growing with depth if wanted: below a datum, below the top of its layer, with the distance to the ground surface or by a table of elevations. The elements are triangles of three or six nodes and quadrilaterals of four or eight, in plane strain or axisymmetry.',
           'Stresses and strains are recovered at the nodes material by material (superconvergent patch recovery); displacements are the finite-element field.',),
          (
           'Zienkiewicz y Taylor (2000)',
           'Jaeger, Cook y Zimmerman (2007), §5.10',
           'Gibson (1967)',),
          (
           'The element: triangles of six nodes, on a graded mesh with a quality bound of √2.',
           'Where no condition says otherwise, the external boundary of a new model has its sides fixed in x, its base in x and y, and its surface free; with a constant field, which has no surface of the ground, it is fixed all round (External Default). It is drawn. A model saved before v0.0.213 keeps its own.',
           'Plane strain, unless Project Settings says axisymmetry.',
           'With E growing from almost nothing at the surface, the settlement depends on the mesh and the stresses may oscillate: where E changes more than ten times within one element, the program warns, and does not stop. The smallest E that is used goes with the result. Give the surface an E of its own, or refine the mesh there.',),
          ('001', '003', '004', '005', '006', '007', '052', '057', '061')),
    Topic('plastic', 'Plastic laws: Mohr-Coulomb, Drucker-Prager and Hoek-Brown',
          (
           'Mohr-Coulomb with a tension cut-off and a brittle drop to residual values, Drucker-Prager matched to Mohr-Coulomb, and the generalized Hoek-Brown (by mb, s and a, or by GSI, mi and D), with a tension cut-off of its own if one is given. For an intact rock, Hoek and Martin (2014) fit it as σci/(8.62 + 0.7 mi); above mi = 25 it hardly matters. Each point returns to its surface implicitly, with its consistent tangent; the corners of the surfaces are treated as such.',
           'Below the associated flow a stage that does not converge is solved again by a regularized path, with a viscous term relaxed with the load held; the result says which stages took it.',),
          (
           'de Souza Neto, Perić y Owen (2008)',
           'Hoek, Carranza-Torres y Corkum (2002)',
           'Clausen (2007)',
           'Hoek y Martin (2014)',
           'Park y Kim (2006)',
           'Hoek y Brown (1980)',
           'Zienkiewicz y Cormeau (1974)',),
          (
           'The dilatancy ψ = 0; below the associated flow the result can depend on the steps and the mesh, and says so.',
           'No tension cut-off unless one is given: Hoek-Brown then allows s σci/mb, more than an intact rock has if mi is below 25; Drucker-Prager matched to Mohr-Coulomb in plane strain.',
           'The solution of a stage: tolerance 10⁻⁷, 50 iterations, 20 equal steps, 4 cuts, the line search and the regularized path on (Calculation Settings).',),
          ('002', '008', '009', '010', '011', '012', '013', '014', '015', '058', '059', '060')),
    Topic('stages', 'Stages, excavation and loads',
          (
           'A model is solved stage by stage. In each stage a region can be excavated or filled, a support installed, a load applied or a displacement imposed; loads and imposed displacements are given in totals, and the program works out what changes from one stage to the next. The force of an excavation can be released by fractions (Excavation Relaxation).',),
          (
           'Salençon (1969)',
           'Schwartz y Einstein (1980)',),
          (
           'Each material starts with the field stress (its initial loading); an excavation releases all its force in its stage unless the relaxation says otherwise.',),
          ('024', '025', '035')),
    Topic('ssr', 'The strength reduction (SSR)',
          (
           'The factor of safety by strength reduction: the largest factor F with which the strengths c / F, tan φ / F and tan ψ / F still carry the stage. Each trial solves the stage again from the end of the stage before; a trial that does not converge is a failure. The search areas limit the elements that are reduced.',
           'With the strength reduction come the seismic coefficients, the tension cracks with their water, the variation of the undrained strength with depth and the power curve of strength.',),
          (
           'Griffiths y Lane (1999)',
           'Dawson, Roth y Drescher (1999)',
           'Baker (2003)',
           'Loukidis, Bandini y Salgado (2003)',),
          (
           'The search: up from 1 by steps of 0.5, then halving down to a tolerance of 0.01; the stage, the last one.',
           'Every plastic material and every joint property is reduced unless its box says otherwise; an elastic material never is, and Hoek-Brown cannot be.',
           'The trials use the calculation settings of the model; they change the factor.',),
          ('016', '017', '018', '019', '020', '021', '022', '023', '037', '041', '047', '053', '054', '055', '056')),
    Topic('water', 'Water: pore pressures and seepage',
          (
           'The pore pressure of each material comes from a water table or piezometric line, Ru, a constant, a grid, or the finite-element flow. The flow is steady or transient, saturated or unsaturated, in plane or in axisymmetry, with heads, pressures, fluxes, infiltration and seepage faces as conditions; the discharge is measured across sections.',
           'Above the water the suction enters the effective stress through χ (Bishop), when the material says so.',),
          (
           'Gardner (1958)',
           'Brooks y Corey (1964)',
           'van Genuchten (1980)',
           'Fredlund y Xing (1994)',
           'Bishop (1959)',
           'Harr (1990)',
           'Davis y DeWiest (1966)',),
          (
           'The unit weight of the water, 9.81 kN/m³; Hu = 1 for a material that gives none.',
           'The flow: tolerance 10⁻⁴, 200 iterations, relaxation 0.5, steady; a seepage face only where it is ticked.',
           'The unsaturated law has no default: each material says its own.',),
          ('022', '038', '039', '040', '041', '042', '043', '044', '045', '046', '047')),
    Topic('consolidation', 'Undrained behaviour and consolidation',
          (
           'A stage that is an instant builds up an excess pore pressure in the undrained materials with their volumetric strain; a consolidation stage couples the deformation of every material with a hydraulic property to the flow of its water through time.',),
          (
           'Lewis y Schrefler (1998)',
           'Zienkiewicz y Taylor (2000)',
           'Skempton (1954)',
           'Terzaghi (1923)',
           'Mandel (1953)',),
          (
           'The water is incompressible (1/M = 0) unless its bulk modulus is given; the times are those of Analysis > Stages.',),
          ('048', '049', '050', '051', '099')),
    Topic('supports', 'Supports: liners, bolts, interfaces, piles and infinite boundaries',
          (
           'Liners are beams on the boundaries, elastic or plastic, with hinges; geosynthetics carry only tension. Bolts are end-anchored, fully bonded, with a shear interface, or tiebacks, and their bars cross the elements. A structural interface is a liner with its contact with the ground; a pile has its shaft and its tip. Infinite boundaries take the far field without a far model.',),
          (
           'Crisfield (1991)',
           'Schwartz y Einstein (1980)',
           'Carranza-Torres (2004)',
           'Farmer (1975)',
           'Zienkiewicz, Emson y Bettess (1983)',),
          (
           'A support is installed in the stage shown when it is drawn; a geosynthetic has no stiffness in compression.',),
          ('025', '026', '027', '028', '029', '034', '035', '036', '037', '100', '101')),
    Topic('joints', 'Joints, conforming or XFEM',
          (
           'A joint is an element of zero thickness between two faces: elastic, Mohr-Coulomb with tension and residual values, or Barton-Bandis. It follows the mesh (conforming) or cuts the elements (XFEM: a copy of each node whose support it splits, and the cut elements integrated by parts). Networks of parallel joints are generated over a region.',
           'With water in the stage a joint carries the pressure of the ground on its two sides (their mean where it differs) and works in effective stresses; beside ground coupled to its water it is impermeable and holds the mean excess of its two sides. XFEM joints work with the water, the flow, the consolidation, the dynamic analysis, the thermal strains and the infinite elements they do not reach: the cut elements keep the pressure, the weight and the mass of their parts.',),
          (
           'Goodman, Taylor y Brekke (1968)',
           'Schellekens y de Borst (1993)',
           'Lourenço (1996)',
           'Barton y Choubey (1977)',
           'Cerfontaine, Dieudonné, Radu, Collin y Charlier (2015)',
           'Belytschko, Moës, Usui y Parimi (2001)',
           'Daux, Moës, Dolbow, Sukumar y Belytschko (2000)',
           'Moës, Dolbow y Belytschko (1999)',
           'Wells (2001)',
           'de Borst (2017)',),
          (
           'A new joint property: kn = 10⁸ kPa/m, ks = 10⁷ kPa/m, φ = 35°, ψ = 0, no cohesion and no tension; Barton-Bandis with JRC 9, JCS 90 MPa and φr 28°.',
           'An open joint holds nothing, neither compression nor tension nor shear, and remembers its gap; when its faces touch again it has its whole strength back, cohesion included.',
           'A joint is conforming unless it says XFEM; an XFEM joint ends at the last side it crosses, goes through a corner of the mesh nearer than 3·10⁻⁴ of an element, and says its represented length.',
           'The pressure inside a joint is that of the ground, always: there is no dry joint; its σn is effective.',),
          ('030', '031', '032', '033', '081', '082', '083', '092', '093', '094', '095', '096',
           '097', '098', '102')),
    Topic('advanced', 'Advanced laws and the laboratory bench',
          (
           'Duncan-Chang (hyperbolic), modified Cam-Clay, the hardening-softening Mohr-Coulomb, the jointed rock (a matrix with up to three families of smeared planes), Hardening Soil and the anisotropic elasticity. In Duncan-Chang, φ may fall with the confining pressure; in Cam-Clay, G is constant, follows from ν, or grows with the yield surface. Analysis > Laboratory Test runs a test of homogeneous state on a point or a specimen, to see a law before using it.',),
          (
           'Duncan y Chang (1970)',
           'Duncan et al. (1980)',
           'Potts y Zdravković (1999)',
           'Vermeer y de Borst (1984)',
           'Jaeger, Cook y Zimmerman (2007), §4.9',
           'Schanz (1998)',
           'Benz (2007)',
           'de Souza Neto, Perić y Owen (2008)',),
          (
           'Duncan-Chang: the atmospheric pressure pa = 101.325 kPa. Cam-Clay: N at p′ = p_ref = 1 kPa. Hardening Soil: p_ref = 100 kPa. Each is written with its material.',
           'Where a law softens, the result depends on the mesh; Yielded Points marks those points.',),
          ('061', '062', '063', '064', '065', '066', '067', '068', '103')),
    Topic('statistics', 'The probabilistic analysis',
          (
           'Random variables of materials, joints and the field stress, with their distributions and correlations, solved by point estimates, Monte Carlo, the Latin hypercube or a sensitivity sweep. Each sample is a copy of the model; the results are the mean, the standard deviation and the probability of yielding at every point, and, with the SSR, the factor of each sample and the probability of failure.',),
          (
           'Rosenblueth (1975)',
           'Law y Kelton (1991)',),
          (
           'The Latin hypercube with 100 samples and seed 1: the same seed gives the same samples, whatever the number of processes.',),
          ('069',)),
    Topic('dynamic', 'The dynamic analysis',
          (
           "Stages solved through time by Newmark's method, with Rayleigh damping, consistent or lumped mass, dynamic loads scaled by functions of time, and absorbent, flexible-base, free-field or tied boundaries. The histories at the history points, their spectrum and the natural frequencies are results.",),
          (
           'Newmark (1959)',
           'Zienkiewicz y Taylor (2000)',
           'Jaeger, Cook y Zimmerman (2007), cap. 11',
           'Lysmer y Kuhlemeyer (1969)',),
          (
           "Newmark's β = 0.25 and γ = 0.5 (the average acceleration, unconditionally stable); no damping; consistent mass; g = 9.81 m/s².",),
          ('070', '071', '072', '073', '074')),
    Topic('thermal', 'Heat: conduction and thermal strain',
          (
           'The temperature by conduction, steady or transient (the θ method), with an isotropic, anisotropic or tabulated conductivity, sources, temperatures, fluxes and convection by stage. Its change enters the stresses as a thermal strain, of the solids and of the beams.',),
          (
           'Zienkiewicz y Taylor (2000)',
           'Jaeger, Cook y Zimmerman (2007), §7.8',
           'Timoshenko y Goodier (1951), §135',),
          (
           'θ = 1 (backward Euler) with a consistent capacity; the reference temperature of the thermal strain is that of the first stage.',),
          ('075', '076', '077', '078', '079', '080')),
    Topic('freezing', 'Heat: the water that freezes',
          (
           'The water that freezes: its unfrozen fraction (linear, exponential or a table), its latent heat in the enthalpy, solved by NCZ so that the energy is conserved whatever the step, the heat capacity by components, and the conductivity of Johansen or of Côté and Konrad, frozen and unfrozen.',),
          (
           'Tubini, Gruber y Rigon (2021)',
           'McKenzie, Voss y Siegel (2007)',
           'U.S. Army TM 5-852-6 (1988)',
           'Côté y Konrad (2004)',
           'Dai et al. (2019)',),
          (
           'The liquidus at 0 °C and no residual fraction; the latent heat on; the constants of the water and of the ice of Tubini et al. (2021) and Côté and Konrad (2004); a transient with water needs θ = 1 and the lumped capacity.',),
          ('084', '085', '086', '087')),
    Topic('advection', 'Heat: the water that carries it',
          (
           'The heat the water carries: the Darcy velocity of the flow of every stage in the equation of the heat (forced convection), steady or transient, with water that freezes or without it; the heat it brings in the balance, and the cell Péclet number said where it passes 1.',),
          (
           'Kurylyk, McKenzie, MacQuarrie y Voss (2014)',
           'McKenzie, Voss y Siegel (2007)',
           'Zienkiewicz y Taylor (2000)',),
          (
           'Off; ρ_w and c_w of the constants of the water; Galerkin without stabilization; with a transient flow, the velocity at the end of the stage.',),
          ('088', '089')),
    Topic('special_boundaries', 'Heat: the special boundaries',
          (
           'A joint that insulates (perfect or through a conductance), a temperature given by a grid (the start of a transient, or the static temperature without heat transfer), the n-factors of a temperature, a convection whose h changes with the time, a thermosyphon that works by its rule, and the surface energy balance of a climate (the radiation, the sensible heat with the stability of the air and the evaporation).',),
          (
           'Saito y Šimůnek (2009)',
           'Saito, Šimůnek y Mohanty (2006)',
           'Allen et al. (1998), FAO-56',
           'TM 5-852-6 (1988)',
           'Zienkiewicz y Taylor (2000)',),
          (
           'A joint does not insulate; the n-factors 1; bare soil (d = 0, z_H = z_m = 0.001 m), the Richardson number, the FAO-56 a_s = 0.25 and b_s = 0.50 and no evaporation; no default for the conductance, the rule of a thermosyphon, the emissivities, C_a, z_ref nor the method of a grid.',),
          ('090', '091')),
)
