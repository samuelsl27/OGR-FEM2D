# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The field quantities (spec 005, RF-5 to RF-7; D1, D2, D3, D16): the
catalogue, and each quantity computed from the user's tensors.

Every quantity here is in the USER'S convention (D1): stresses compression
positive, strains shortening positive, displacements along +x and +y. The
engine's numbers become the user's in ``model/conventions.py`` and nowhere
else; this module only receives what that module gives.

The tensors, as NumPy arrays whose last axis is:

* a stress: (xx, yy, zz, xy), as the engine's (docs/motor/entrada.md); in
  axisymmetry (r, z, theta, rz);
* a strain: (xx, yy, zz, xy) with the ENGINEERING shear strain gamma_xy
  (``strain4`` makes it from the engine's three components in plane strain,
  where eps_z = 0, and four in axisymmetry);
* a displacement: (u_x, u_y).

Sources (spec 005, plan, "Formulación"; read on the page):

* Jaeger, J. C., Cook, N. G. W. and Zimmerman, R. W. (2007). *Fundamentals
  of Rock Mechanics*, 4th ed. Blackwell (JCZ):

  - principal stresses in the plane, Eqs. (2.37)-(2.38), p. 21, and the
    angle of sigma_1, Eq. (2.33) with the branches (2.41)-(2.44), p. 21,
    0 <= theta_1 < 180 degrees from x, anticlockwise. Written for tau, they
    hold for any symmetric tensor, so in the user's components too;
  - the mean normal stress, Eq. (2.153), p. 40;
  - J2, Eq. (2.163), p. 41. Its neighbour (2.162) is printed with tau_xx^2
    where the deviator s_xx^2 belongs (a hydrostatic state would give a J2
    that is not zero), and (2.149) with (sigma_3 - sigma_3)^2 where
    (sigma_3 - sigma_1)^2 belongs: errata of the book, seen on the page
    (changelog v0.0.11, T1). Neither is used;
  - the differential stress, sigma_1 - sigma_3 of the triaxial test, ch. 6,
    p. 151; here between the greatest and the least of the three;
  - strains in two dimensions, Eqs. (2.181)-(2.186), pp. 45-46, and the
    engineering shear strain gamma = 2 eps, p. 46; the principal strains,
    Eq. (2.195), p. 47, printed without the square root of the bracket that
    its stress twin (2.37) has: an erratum, the root is the right form (the
    strain is a tensor, Eq. 2.193, and "all theorems pertaining to principal
    stresses carry over directly to strains", p. 47);
  - the volumetric strain, the first invariant, Eq. (2.231), p. 53.

* de Souza Neto, E. A., Perić, D. and Owen, D. R. J. (2008). *Computational
  Methods for Plasticity*. Wiley: the von Mises effective stress
  q = sqrt(3 J2), Eq. (6.111), p. 163.

**The water** (spec 010, D12). The stresses of the kind STRESS are TOTAL;
those of EFFECTIVE are the effective ones the laws see (sigma' = sigma +
p m, compression positive), and PORE is the pore pressure, read as the
tensor (p, p, p, 0) so that everything that reads a stress reads it. The
total and the effective differ only by p on the normal components, so the
angle, q and the differential stress are the same and have no effective
twin. Without water the two kinds are one. The strength factor is of the
effective stress: it is what the laws see.

The out-of-plane direction is principal: in a plane problem tau_xz = tau_yz
= 0, so z is an eigenvector of the stress (JCZ §2.5), and the three
principal stresses are sigma_1, sigma_3 and sigma_z, ordered (D2).

Author: Samuel Sáez López
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

STRESS, STRAIN, DISPLACEMENT = "stress", "strain", "displacement"
EFFECTIVE, PORE = "effective_stress", "pore_pressure"
#: the excess pore pressure of a model coupled to its water (spec 019, D11)
EXCESS = "excess_pore_pressure"
#: the state of a point of modified Cam-Clay (spec 023, D17): its "tensor"
#: is (p_c, v, eps_v^p, p') of each point, NaN at the points of another law
#: (``queries.View`` makes it from the stored states)
CAM_CLAY = "cam_clay"
#: the state of a point of the hardening-softening law (spec 024, D17): its
#: "tensor" is (kappa, phi*, c, psi*) of each point, the angles in degrees and
#: c Mohr-Coulomb's (c* / cos phi*), NaN at the points of another law
STRAIN_HARDENING = "strain_hardening"
#: the state of a point of a jointed rock (spec 025, D19): its "tensor" is
#: (gamma^p, eps_n^p) of each of its three families, NaN where it has none
JOINTED_ROCK = "jointed_rock"
#: the state of a point of Hardening Soil (spec 026, D19): its "tensor" is
#: (gamma_p, p_p, phi_m) of each point, phi_m in degrees from its stress, NaN
#: at the points of another law
HARDENING_SOIL = "hardening_soil"
#: the dynamic stages (spec 028, D20): the velocity and the acceleration of every node
#: at the end of the stage, and the largest |u|, |v| and |a| of each component in it: at the
#: nodes, as the displacement
VELOCITY, ACCELERATION = "velocity", "acceleration"
LARGEST_U, LARGEST_V, LARGEST_A = ("largest_displacement", "largest_velocity",
                                   "largest_acceleration")
DYNAMIC = (VELOCITY, ACCELERATION, LARGEST_U, LARGEST_V, LARGEST_A)
#: the kinds whose values are at the nodes, two per node
NODAL = (DISPLACEMENT,) + DYNAMIC
#: the units of a velocity and of an acceleration, which the core has not
SPEED, RATE = "speed", "acceleration"
#: the core's quantities (ogr_core.units.Quantity) of each unit
PRESSURE, LENGTH, DIMENSIONLESS, ANGLE = "pressure", "length", "dimensionless", "angle"

CONVENTION = {STRESS: "compression positive", STRAIN: "shortening positive",
              DISPLACEMENT: "along +x and +y", EFFECTIVE: "compression positive",
              PORE: "compression positive", EXCESS: "compression positive",
              CAM_CLAY: "compression positive",
              STRAIN_HARDENING: "degrees; kappa the effective plastic strain",
              HARDENING_SOIL: "p_p compression positive; phi_m in degrees",

              JOINTED_ROCK: "plastic strains of the planes: the slip along the trace of the "
                            "family (its sign, anticlockwise from it), the opening positive",
              # the flow (spec 017, results/flow.py): heads and pressures as the
              # core gives them, velocities along +x and +y
              VELOCITY: "along +x and +y, m/s", ACCELERATION: "along +x and +y, m/s2",
              LARGEST_U: "without sign", LARGEST_V: "without sign, m/s",
              LARGEST_A: "without sign, m/s2",
              "flow": "heads in m; pressure compression positive; velocities along +x and +y",
              # the heat (spec 029, results/thermal.py)
              "thermal": "temperature in C; the heat flux q = -k grad T along +x and +y, W/m2; "
                         "the gradient in C/m",
              # the thermal strain (spec 030, D14)
              "thermal_strain": "positive when it lengthens (a heating, alpha > 0)",
              # the water that freezes (spec 033, D15)
              "water_state": "contents of water and of ice by volume, the ice as the water it comes from; the fraction from 0 to 1"}


@dataclass(frozen=True)
class Quantity:
    """An entry of the catalogue (D16)."""
    id: str
    kind: str                 # STRESS, STRAIN or DISPLACEMENT
    unit: str                 # the core's quantity of its unit
    label: str                # in plane strain
    label_axi: str            # in axisymmetry (RF-6)
    definition: str
    source: str

    @property
    def key(self) -> str:
        """The translatable key of its label (rule 2; the 006 translates)."""
        return f"results.quantity.{self.id}"

    @property
    def convention(self) -> str:
        if self.kind in (STRAIN_HARDENING, JOINTED_ROCK, HARDENING_SOIL):
            return CONVENTION[self.kind]
        return CONVENTION[self.kind] if self.unit != ANGLE else "from +x, anticlockwise, degrees"

    def name(self, analysis: str) -> str:
        return self.label_axi if analysis == "axisymmetric" else self.label


_JCZ = "Jaeger, Cook and Zimmerman (2007)"
_ZT_18 = "Zienkiewicz and Taylor (2000), Eq. (18.67)"
CATALOGUE: tuple[Quantity, ...] = (
    Quantity("sigma_xx", STRESS, PRESSURE, "Sigma xx", "Sigma r (radial)",
             "the normal stress along x", "-"),
    Quantity("sigma_yy", STRESS, PRESSURE, "Sigma yy", "Sigma z (axial)",
             "the normal stress along y", "-"),
    Quantity("sigma_z", STRESS, PRESSURE, "Sigma z (out of plane)", "Sigma theta (circumferential)",
             "the normal stress out of the plane; in axisymmetry, the hoop stress", "-"),
    Quantity("tau_xy", STRESS, PRESSURE, "Tau xy", "Tau rz", "the shear stress in the plane", "-"),
    Quantity("sigma_1", STRESS, PRESSURE, "Sigma 1 (in plane)", "Sigma 1 (in the meridian plane)",
             "the major principal stress in the plane: (sxx + syy)/2 + [txy^2 + (sxx - syy)^2/4]^(1/2)",
             f"{_JCZ}, Eq. (2.37)"),
    Quantity("sigma_3", STRESS, PRESSURE, "Sigma 3 (in plane)", "Sigma 3 (in the meridian plane)",
             "the minor principal stress in the plane: (sxx + syy)/2 - [txy^2 + (sxx - syy)^2/4]^(1/2)",
             f"{_JCZ}, Eq. (2.38)"),
    Quantity("theta_1", STRESS, ANGLE, "Angle of sigma 1", "Angle of sigma 1",
             "the angle of sigma_1 from +x, anticlockwise, 0 <= theta < 180: tan 2 theta = "
             "2 txy / (sxx - syy) on the branch of Eqs. (2.41)-(2.44)",
             f"{_JCZ}, Eqs. (2.33), (2.41)-(2.44)"),
    Quantity("sigma_I", STRESS, PRESSURE, "Sigma I (greatest)", "Sigma I (greatest)",
             "the greatest of sigma_1, sigma_3 and sigma_z (z is a principal direction)",
             f"{_JCZ}, §2.5"),
    Quantity("sigma_II", STRESS, PRESSURE, "Sigma II (intermediate)", "Sigma II (intermediate)",
             "the intermediate of sigma_1, sigma_3 and sigma_z", f"{_JCZ}, §2.5"),
    Quantity("sigma_III", STRESS, PRESSURE, "Sigma III (least)", "Sigma III (least)",
             "the least of sigma_1, sigma_3 and sigma_z", f"{_JCZ}, §2.5"),
    Quantity("p", STRESS, PRESSURE, "Mean stress", "Mean stress",
             "p = (sxx + syy + szz) / 3", f"{_JCZ}, Eq. (2.153)"),
    Quantity("q", STRESS, PRESSURE, "Von Mises stress", "Von Mises stress",
             "q = sqrt(3 J2), J2 = [(sxx - syy)^2 + (syy - szz)^2 + (szz - sxx)^2]/6 + txy^2",
             "de Souza Neto, Perić and Owen (2008), Eq. (6.111); " f"{_JCZ}, Eq. (2.163)"),
    Quantity("sigma_diff", STRESS, PRESSURE, "Differential stress", "Differential stress",
             "sigma_I - sigma_III", f"{_JCZ}, ch. 6, p. 151"),
    Quantity("strength_factor", EFFECTIVE, DIMENSIONLESS, "Strength factor", "Strength factor",
             "sqrt(J2) the yield surface of the point's law admits at the same p and Lode "
             "angle, over the point's sqrt(J2): 1 on the surface; none where elastic, "
             "hydrostatic or beyond the tension limit",
             "this program's definition (spec 008, D10), from de Souza Neto, Perić and Owen "
             "(2008), Eqs. (6.119), (6.121), and Clausen (2007), Eq. (6.7)"),
    # the post-process of ubiquitous joints (spec 025, D8, D21), only when defined
    Quantity("ubiquitous_factor", EFFECTIVE, DIMENSIONLESS, "Ubiquitous joints (factor)",
             "Ubiquitous joints (factor)",
             "the least over the families of the post-process of the shear strength of their "
             "joint property at sigma_n over |tau| (with the rock: also the strength factor); "
             "none where a plane is beyond its tension cut-off or no plane carries shear",
             "Jaeger, Cook and Zimmerman (2007), Eqs. (3.21)-(3.22); spec 025, D8"),
    # the water (spec 010, D12): the effective twins and the pore pressure
    Quantity("sigma_xx_eff", EFFECTIVE, PRESSURE, "Effective sigma xx", "Effective sigma r",
             "the effective normal stress along x: sigma_xx - u (compression positive)",
             "Terzaghi, through Davis and Selvadurai (2002), Eq. (1.25)"),
    Quantity("sigma_yy_eff", EFFECTIVE, PRESSURE, "Effective sigma yy", "Effective sigma z",
             "the effective normal stress along y: sigma_yy - u",
             "Terzaghi, through Davis and Selvadurai (2002), Eq. (1.25)"),
    Quantity("sigma_z_eff", EFFECTIVE, PRESSURE, "Effective sigma z (out of plane)",
             "Effective sigma theta", "the effective normal stress out of the plane: sigma_z - u",
             "Terzaghi, through Davis and Selvadurai (2002), Eq. (1.25)"),
    Quantity("sigma_1_eff", EFFECTIVE, PRESSURE, "Effective sigma 1", "Effective sigma 1",
             "sigma_1 - u", f"{_JCZ}, Eq. (2.37), of the effective stress"),
    Quantity("sigma_3_eff", EFFECTIVE, PRESSURE, "Effective sigma 3", "Effective sigma 3",
             "sigma_3 - u", f"{_JCZ}, Eq. (2.38), of the effective stress"),
    Quantity("p_eff", EFFECTIVE, PRESSURE, "Effective mean stress", "Effective mean stress",
             "p - u", f"{_JCZ}, Eq. (2.153), of the effective stress"),
    Quantity("pore_pressure", PORE, PRESSURE, "Pore pressure", "Pore pressure",
             "u, the pressure of the water in the pores, compression positive",
             "spec 010: the core's rules (ogr_core.hydraulic.water_rules)"),
    Quantity("excess_pore_pressure", EXCESS, PRESSURE, "Excess pore pressure",
             "Excess pore pressure",
             "the pore pressure over that of the stage's water, generated by the deformation "
             "and dissipated by the flow, compression positive",
             "Zienkiewicz and Taylor (2000), §19.3 (spec 019, D2)"),
    Quantity("u_x", DISPLACEMENT, LENGTH, "Horizontal displacement", "Radial displacement",
             "the displacement along +x", "-"),
    Quantity("u_y", DISPLACEMENT, LENGTH, "Vertical displacement", "Axial displacement",
             "the displacement along +y", "-"),
    Quantity("u", DISPLACEMENT, LENGTH, "Total displacement", "Total displacement",
             "sqrt(u_x^2 + u_y^2)", "-"),
    # the dynamic stages (spec 028, D20), only in one
    Quantity("v_x", VELOCITY, SPEED, "Horizontal velocity", "Radial velocity",
             "the velocity along +x at the end of the stage", _ZT_18),
    Quantity("v_y", VELOCITY, SPEED, "Vertical velocity", "Axial velocity",
             "the velocity along +y at the end of the stage", _ZT_18),
    Quantity("v", VELOCITY, SPEED, "Total velocity", "Total velocity", "sqrt(v_x^2 + v_y^2)",
             _ZT_18),
    Quantity("a_x", ACCELERATION, RATE, "Horizontal acceleration", "Radial acceleration",
             "the acceleration along +x at the end of the stage", _ZT_18),
    Quantity("a_y", ACCELERATION, RATE, "Vertical acceleration", "Axial acceleration",
             "the acceleration along +y at the end of the stage", _ZT_18),
    Quantity("a", ACCELERATION, RATE, "Total acceleration", "Total acceleration",
             "sqrt(a_x^2 + a_y^2)", _ZT_18),
    Quantity("max_u_x", LARGEST_U, LENGTH, "Largest horizontal displacement",
             "Largest radial displacement", "the largest |u_x| of the stage, step by step", "-"),
    Quantity("max_u_y", LARGEST_U, LENGTH, "Largest vertical displacement",
             "Largest axial displacement", "the largest |u_y| of the stage, step by step", "-"),
    Quantity("max_v_x", LARGEST_V, SPEED, "Largest horizontal velocity",
             "Largest radial velocity", "the largest |v_x| of the stage, step by step", "-"),
    Quantity("max_v_y", LARGEST_V, SPEED, "Largest vertical velocity", "Largest axial velocity",
             "the largest |v_y| of the stage, step by step", "-"),
    Quantity("max_a_x", LARGEST_A, RATE, "Largest horizontal acceleration",
             "Largest radial acceleration", "the largest |a_x| of the stage, step by step", "-"),
    Quantity("max_a_y", LARGEST_A, RATE, "Largest vertical acceleration",
             "Largest axial acceleration", "the largest |a_y| of the stage, step by step", "-"),
    Quantity("eps_xx", STRAIN, DIMENSIONLESS, "Strain xx", "Strain r (radial)",
             "the normal strain along x", f"{_JCZ}, Eq. (2.181)"),
    Quantity("eps_yy", STRAIN, DIMENSIONLESS, "Strain yy", "Strain z (axial)",
             "the normal strain along y", f"{_JCZ}, Eq. (2.182)"),
    Quantity("eps_z", STRAIN, DIMENSIONLESS, "Strain z (out of plane)",
             "Strain theta (circumferential)",
             "the normal strain out of the plane: 0 in plane strain, u_r / r in axisymmetry",
             "Zienkiewicz and Taylor (2000), Eqs. (5.5)-(5.6)"),
    Quantity("gamma_xy", STRAIN, DIMENSIONLESS, "Shear strain xy (engineering)",
             "Shear strain rz (engineering)", "gamma_xy = 2 eps_xy",
             f"{_JCZ}, Eq. (2.185) and p. 46"),
    Quantity("eps_v", STRAIN, DIMENSIONLESS, "Volumetric strain", "Volumetric strain",
             "eps_xx + eps_yy + eps_z", f"{_JCZ}, Eq. (2.231)"),
    # the axes of the material (spec 022, D10): needs the law of each point, whose
    # angle turns the tensor; an isotropic law has the global axes
    Quantity("sigma_11", STRESS, PRESSURE, "Sigma 11 (material axes)", "Sigma 11 (material axes)",
             "the normal stress along axis 1 of the material, at its angle from x",
             f"{_JCZ}, Eq. (2.30) (spec 022, D10)"),
    Quantity("sigma_22", STRESS, PRESSURE, "Sigma 22 (material axes)", "Sigma 22 (material axes)",
             "the normal stress along axis 2 of the material", f"{_JCZ}, Eq. (2.30) (spec 022, D10)"),
    Quantity("tau_12", STRESS, PRESSURE, "Tau 12 (material axes)", "Tau 12 (material axes)",
             "the shear stress in the axes of the material", f"{_JCZ}, Eq. (2.30) (spec 022, D10)"),
    Quantity("eps_11", STRAIN, DIMENSIONLESS, "Strain 11 (material axes)",
             "Strain 11 (material axes)", "the normal strain along axis 1 of the material",
             f"{_JCZ}, Eq. (2.30) (spec 022, D10)"),
    Quantity("eps_22", STRAIN, DIMENSIONLESS, "Strain 22 (material axes)",
             "Strain 22 (material axes)", "the normal strain along axis 2 of the material",
             f"{_JCZ}, Eq. (2.30) (spec 022, D10)"),
    Quantity("gamma_12", STRAIN, DIMENSIONLESS, "Shear strain 12 (material axes, engineering)",
             "Shear strain 12 (material axes, engineering)",
             "gamma_12 = 2 eps_12 in the axes of the material", f"{_JCZ}, Eq. (2.30) (spec 022, D10)"),
    Quantity("gamma_max", STRAIN, DIMENSIONLESS, "Maximum shear strain (engineering, in plane)",
             "Maximum shear strain (engineering, in the meridian plane)",
             "eps_1 - eps_3 = [gamma_xy^2 + (eps_xx - eps_yy)^2]^(1/2), twice the tensorial one",
             f"{_JCZ}, Eq. (2.195) and p. 46"),
    # the state of modified Cam-Clay (spec 023, D17), only with a law of it
    Quantity("cc_pc", CAM_CLAY, PRESSURE, "Preconsolidation pressure (Cam-Clay)",
             "Preconsolidation pressure (Cam-Clay)",
             "p_c, the size of the yield surface of the point",
             "Potts and Zdravkovic (1999), Eqs. (7.37)-(7.38)"),
    Quantity("cc_v", CAM_CLAY, DIMENSIONLESS, "Specific volume (Cam-Clay)",
             "Specific volume (Cam-Clay)", "v = 1 + e of the point",
             "Potts and Zdravkovic (1999), Eq. (7.35)"),
    Quantity("cc_ocr", CAM_CLAY, DIMENSIONLESS, "Overconsolidation ratio (Cam-Clay)",
             "Overconsolidation ratio (Cam-Clay)", "OCR = p_c / p', with the effective mean stress",
             "Potts and Zdravkovic (1999), Table IX.4"),
    Quantity("cc_side", CAM_CLAY, DIMENSIONLESS, "Wet or dry side, 2p'/p_c (Cam-Clay)",
             "Wet or dry side, 2p'/p_c (Cam-Clay)",
             "2 p' / p_c: above 1 the wet side, below 1 the dry side, 1 the critical state of its "
             "surface", "Potts and Zdravkovic (1999), §7.9.1, Fig. 7.18"),
    Quantity("cc_epv", CAM_CLAY, DIMENSIONLESS, "Plastic volumetric strain (Cam-Clay)",
             "Plastic volumetric strain (Cam-Clay)",
             "eps_v^p, shortening positive", "Potts and Zdravkovic (1999), Eq. (7.38)"),
    # the state of the hardening-softening law (spec 024, D17), only with a law of it
    Quantity("sh_kappa", STRAIN_HARDENING, DIMENSIONLESS,
             "Hardening parameter kappa (hardening-softening)",
             "Hardening parameter kappa (hardening-softening)",
             "kappa, the effective plastic strain: the integral of sqrt(2/3 deps^p . deps^p)",
             "Vermeer and de Borst (1984), Eqs. (6.3)-(6.4)"),
    Quantity("sh_phi", STRAIN_HARDENING, ANGLE, "Mobilised friction (hardening-softening)",
             "Mobilised friction (hardening-softening)", "phi*, degrees",
             "Vermeer and de Borst (1984), Eqs. (6.8), (7.1)"),
    Quantity("sh_c", STRAIN_HARDENING, PRESSURE, "Mobilised cohesion (hardening-softening)",
             "Mobilised cohesion (hardening-softening)",
             "Mohr-Coulomb's cohesion of the surface of the point, c* / cos phi*",
             "Vermeer and de Borst (1984), Eqs. (7.1)-(7.2)"),
    Quantity("sh_psi", STRAIN_HARDENING, ANGLE, "Mobilised dilatancy (hardening-softening)",
             "Mobilised dilatancy (hardening-softening)",
             "psi*, degrees, Rowe's: negative while phi* < phi_cv (it contracts)",
             "Vermeer and de Borst (1984), Eqs. (7.9)-(7.10)"),
    # the state of Hardening Soil (spec 026, D19), only with a law of it
    Quantity("hs_gamma", HARDENING_SOIL, DIMENSIONLESS, "Plastic shear strain gamma_p (Hardening Soil)",
             "Plastic shear strain gamma_p (Hardening Soil)",
             "gamma_p, the hardening parameter of the cone: eps_1^p - eps_2^p - eps_3^p",
             "Schanz (1998), Eq. (4.36); Benz (2007), Eqs. (7.13), (7.22)"),
    Quantity("hs_pp", HARDENING_SOIL, PRESSURE, "Preconsolidation pressure p_p (Hardening Soil)",
             "Preconsolidation pressure p_p (Hardening Soil)",
             "p_p, the size of the cap of the point", "Benz (2007), Eqs. (7.20)-(7.23)"),
    Quantity("hs_phim", HARDENING_SOIL, ANGLE, "Mobilised friction phi_m (Hardening Soil)",
             "Mobilised friction phi_m (Hardening Soil)",
             "phi_m = arcsin((sigma_1 - sigma_3) / (sigma_1 + sigma_3 + 2 c cot phi)) of the "
             "effective stress, degrees", "Benz (2007), Eq. (7.18)"),
) + tuple(
    # the state of a jointed rock (spec 025, D19), only with a material of it
    Quantity(f"jr_{what}_{k}", JOINTED_ROCK, DIMENSIONLESS, f"{label} of family {k} (jointed rock)",
             f"{label} of family {k} (jointed rock)", definition,
             "de Souza Neto et al. (2008), Eq. (16.9); spec 025, D12")
    for k in (1, 2, 3)
    for what, label, definition in (
        ("slip", "Plastic slip",
         "gamma^p of the planes of the family, the plastic shear strain along their trace "
         "(engineering), signed"),
        ("opening", "Plastic opening",
         "eps_n^p of the planes of the family, the plastic normal strain, opening positive"))
)

BY_ID = {q.id: q for q in CATALOGUE}

#: the stress on a line (spec 040, D32): of a query along a line only, for they
#: need its direction. With the line at the angle a from +x and its normal n =
#: (-sin a, cos a), the components y'y' and x'y' of the stress in the axes of the
#: line; T = sigma n (Cauchy), sigma_n = n . T, tau = t . T
LINE = (
    Quantity("line_sigma_n", STRESS, PRESSURE, "Normal stress on the line",
             "Normal stress on the line",
             "the total normal stress on the plane of the line: sxx sin^2 a + syy cos^2 a - "
             "2 txy sin a cos a, a the angle of the line", f"{_JCZ}, Eq. (2.26)"),
    Quantity("line_tau", STRESS, PRESSURE, "Shear stress on the line", "Shear stress on the line",
             "the shear stress on the plane of the line, along it from its first point to its "
             "last: (syy - sxx) sin a cos a + txy (cos^2 a - sin^2 a)", f"{_JCZ}, Eq. (2.27)"),
)
LINE_BY_ID = {q.id: q for q in LINE}


def on_line(quantity_id: str, s, angle: float) -> np.ndarray:
    """The normal (``line_sigma_n``) or the shear stress (``line_tau``) of the
    user's stresses ``s`` (compression positive) on a line at ``angle``
    (radians from +x)."""
    s = np.asarray(s, dtype=float)
    xx, yy, xy = s[..., 0], s[..., 1], s[..., 3]
    sn, cs = np.sin(angle), np.cos(angle)
    if quantity_id == "line_sigma_n":
        return xx * sn * sn + yy * cs * cs - 2.0 * xy * sn * cs
    return (yy - xx) * sn * cs + xy * (cs * cs - sn * sn)


def get(quantity_id: str) -> Quantity:
    """A quantity of the catalogue, or of the flow (spec 017,
    ``results/flow.py``: drawn on its own triangles)."""
    try:
        return BY_ID[quantity_id]
    except KeyError:
        from . import flow, thermal
        if quantity_id in LINE_BY_ID:
            return LINE_BY_ID[quantity_id]
        if quantity_id in flow.BY_ID:
            return flow.BY_ID[quantity_id]
        if quantity_id in thermal.BY_ID:            # spec 029
            return thermal.BY_ID[quantity_id]
        raise KeyError(f"no quantity {quantity_id!r}; the catalogue has "
                       f"{', '.join(BY_ID)}") from None


# ------------------------------------------------------------- the tensors
def strain4(engine_shaped, analysis: str) -> np.ndarray:
    """(xx, yy, zz, xy) of a strain given as the engine's B u gives it:
    (xx, yy, gamma_xy) in plane strain (eps_z = 0), (r, z, theta, gamma_rz)
    in axisymmetry. The values are taken as they are: the sign is the
    caller's."""
    e = np.asarray(engine_shaped, dtype=float)
    if analysis == "axisymmetric":
        return e
    out = np.zeros(e.shape[:-1] + (4,))
    out[..., 0], out[..., 1], out[..., 3] = e[..., 0], e[..., 1], e[..., 2]
    return out


def principal_in_plane(s) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """sigma_1 >= sigma_3 in the plane and the angle of sigma_1 (degrees,
    0 <= theta < 180), JCZ Eqs. (2.33), (2.37)-(2.38), (2.41)-(2.44)."""
    s = np.asarray(s, dtype=float)
    xx, yy, xy = s[..., 0], s[..., 1], s[..., 3]
    centre = 0.5 * (xx + yy)
    radius = np.sqrt(xy * xy + 0.25 * (xx - yy) ** 2)
    # 2 theta = atan2(2 txy, sxx - syy) is the branch of (2.41)-(2.44): with
    # cos 2 theta = (sxx - syy) / 2R and sin 2 theta = txy / R, Eq. (2.40)
    # gives d2 sigma / d theta2 = -4 R < 0, a maximum of sigma
    theta = 0.5 * np.degrees(np.arctan2(2.0 * xy, xx - yy))
    theta = np.where(theta < 0.0, theta + 180.0, theta)
    return centre + radius, centre - radius, theta


def principal_3d(s) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """sigma_I >= sigma_II >= sigma_III: sigma_1, sigma_3 and sigma_z
    ordered."""
    s = np.asarray(s, dtype=float)
    s1, s3, _ = principal_in_plane(s)
    ordered = np.sort(np.stack([s1, s3, s[..., 2]], axis=-1), axis=-1)
    return ordered[..., 2], ordered[..., 1], ordered[..., 0]


def j2(s) -> np.ndarray:
    """J2, JCZ Eq. (2.163), with tau_yz = tau_xz = 0."""
    s = np.asarray(s, dtype=float)
    xx, yy, zz, xy = s[..., 0], s[..., 1], s[..., 2], s[..., 3]
    return ((xx - yy) ** 2 + (yy - zz) ** 2 + (zz - xx) ** 2) / 6.0 + xy * xy


def stress_quantity(quantity_id: str, s) -> np.ndarray:
    """A stress quantity of the user's stresses ``s`` (compression
    positive), last axis (xx, yy, zz, xy)."""
    s = np.asarray(s, dtype=float)
    q = quantity_id
    simple = {"sigma_xx": 0, "sigma_yy": 1, "sigma_z": 2, "tau_xy": 3}
    if q in simple:
        return s[..., simple[q]].copy()
    if q in ("sigma_1", "sigma_3", "theta_1"):
        return principal_in_plane(s)[("sigma_1", "sigma_3", "theta_1").index(q)]
    if q in ("sigma_I", "sigma_II", "sigma_III"):
        return principal_3d(s)[("sigma_I", "sigma_II", "sigma_III").index(q)]
    if q == "p":
        return (s[..., 0] + s[..., 1] + s[..., 2]) / 3.0
    if q == "q":
        return np.sqrt(3.0 * j2(s))
    if q == "sigma_diff":
        big, _, small = principal_3d(s)
        return big - small
    raise KeyError(f"{q!r} is not a stress quantity")


def strain_quantity(quantity_id: str, e) -> np.ndarray:
    """A strain quantity of the user's strains ``e`` (shortening positive),
    last axis (xx, yy, zz, gamma_xy) (``strain4``)."""
    e = np.asarray(e, dtype=float)
    q = quantity_id
    simple = {"eps_xx": 0, "eps_yy": 1, "eps_z": 2, "gamma_xy": 3}
    if q in simple:
        return e[..., simple[q]].copy()
    if q == "eps_v":
        return e[..., 0] + e[..., 1] + e[..., 2]
    if q == "gamma_max":
        # eps_1 - eps_3 = 2 [eps_xy^2 + (eps_xx - eps_yy)^2 / 4]^(1/2), Eq. (2.195)
        # with eps_xy = gamma_xy / 2
        return np.sqrt(e[..., 3] ** 2 + (e[..., 0] - e[..., 1]) ** 2)
    raise KeyError(f"{q!r} is not a strain quantity")


def displacement_quantity(quantity_id: str, u) -> np.ndarray:
    """A displacement quantity of ``u`` (last axis (u_x, u_y)), or one of the
    other pairs of the nodes (NODAL; spec 028): a velocity, an acceleration
    or a largest value."""
    u = np.asarray(u, dtype=float)
    if quantity_id.endswith("_x"):
        return u[..., 0].copy()
    if quantity_id.endswith("_y"):
        return u[..., 1].copy()
    if quantity_id in ("u", "v", "a"):
        return np.hypot(u[..., 0], u[..., 1])
    raise KeyError(f"{quantity_id!r} is not a displacement quantity")


#: The quantities in the axes of the material (spec 022, D10): offered only
#: when some law has them other than the global ones (``anisotropic``)
MATERIAL_AXES = ("sigma_11", "sigma_22", "tau_12", "eps_11", "eps_22", "gamma_12")
#: The quantities that need the law of every point besides its tensor
#: (spec 008, D10): ``of`` takes them with ``laws``.
NEEDS_LAW = ("strength_factor", "ubiquitous_factor") + MATERIAL_AXES


#: the quantities of the state of Cam-Clay, offered only with a law of it
CAM_CLAY_QUANTITIES = ("cc_pc", "cc_v", "cc_ocr", "cc_side", "cc_epv")


def cam_clay(laws) -> bool:
    """Whether some engine law of ``laws`` is modified Cam-Clay (spec 023)."""
    from ..engine.reference.cam_clay import ModifiedCamClay
    return any(isinstance(law, ModifiedCamClay) for law in laws or ())


def cam_clay_quantity(quantity_id: str, tensor) -> np.ndarray:
    """A quantity of CAM_CLAY_QUANTITIES from its tensor (p_c, v, eps_v^p,
    p')."""
    t = np.asarray(tensor, dtype=float)
    pc, v, epv, p = t[..., 0], t[..., 1], t[..., 2], t[..., 3]
    with np.errstate(divide="ignore", invalid="ignore"):
        if quantity_id == "cc_pc":
            return pc.copy()
        if quantity_id == "cc_v":
            return v.copy()
        if quantity_id == "cc_epv":
            return epv.copy()
        if quantity_id == "cc_ocr":
            return np.where(p > 0.0, pc / p, np.nan)
        if quantity_id == "cc_side":
            return np.where(pc > 0.0, 2.0 * p / pc, np.nan)
    raise KeyError(f"{quantity_id!r} is not a quantity of Cam-Clay")


#: the quantities of the state of the hardening-softening law, offered only
#: with a law of it
STRAIN_HARDENING_QUANTITIES = ("sh_kappa", "sh_phi", "sh_c", "sh_psi")


def strain_hardening(laws) -> bool:
    """Whether some engine law of ``laws`` is the hardening-softening one
    (spec 024)."""
    from ..engine.reference.strain_hardening import StrainHardening
    return any(isinstance(law, StrainHardening) for law in laws or ())


def strain_hardening_quantity(quantity_id: str, tensor) -> np.ndarray:
    """A quantity of STRAIN_HARDENING_QUANTITIES from its tensor (kappa, phi*,
    c, psi*)."""
    t = np.asarray(tensor, dtype=float)
    return t[..., STRAIN_HARDENING_QUANTITIES.index(quantity_id)].copy()


#: the quantities of the state of Hardening Soil, offered only with a law of it
HARDENING_SOIL_QUANTITIES = ("hs_gamma", "hs_pp", "hs_phim")


def hardening_soil(laws) -> bool:
    """Whether some engine law of ``laws`` is Hardening Soil (spec 026)."""
    from ..engine.reference.hardening_soil import HardeningSoil
    return any(isinstance(law, HardeningSoil) for law in laws or ())


def hardening_soil_quantity(quantity_id: str, tensor) -> np.ndarray:
    """A quantity of HARDENING_SOIL_QUANTITIES from its tensor (gamma_p,
    p_p, phi_m)."""
    t = np.asarray(tensor, dtype=float)
    return t[..., HARDENING_SOIL_QUANTITIES.index(quantity_id)].copy()


#: the quantities of the state of a jointed rock, offered only with one; the
#: post-process, only when the model defines it
JOINTED_ROCK_QUANTITIES = tuple(f"jr_{what}_{k}" for k in (1, 2, 3)
                                for what in ("slip", "opening"))
UBIQUITOUS = "ubiquitous_factor"


def jointed_rock(laws) -> bool:
    """Whether some engine law of ``laws`` is a jointed rock (spec 025)."""
    from ..engine.reference.jointed_rock import JointedRock
    return any(isinstance(law, JointedRock) for law in laws or ())


def jointed_rock_quantity(quantity_id: str, tensor) -> np.ndarray:
    """A quantity of JOINTED_ROCK_QUANTITIES from its tensor (gamma^p,
    eps_n^p of the three families)."""
    t = np.asarray(tensor, dtype=float)
    return t[..., JOINTED_ROCK_QUANTITIES.index(quantity_id)].copy()


def anisotropic(laws) -> bool:
    """Whether some engine law of ``laws`` has axes of its own (spec 022)."""
    from ..engine.reference.anisotropic import Anisotropic
    return any(isinstance(law, Anisotropic) for law in laws or ())


def material_axes(quantity_id: str, tensor, angles) -> np.ndarray:
    """A quantity of MATERIAL_AXES: the tensor (stress or strain, the
    user's convention: the turn is linear) turned by the angle of each one,
    in the single place of the turn (engine/reference/anisotropic.py)."""
    from ..engine.reference import anisotropic as an
    t = np.asarray(tensor, dtype=float)
    a = np.broadcast_to(np.asarray(angles, dtype=float), t.shape[:-1])
    k = {"sigma_11": 0, "sigma_22": 1, "tau_12": 3, "eps_11": 0, "eps_22": 1, "gamma_12": 3}
    turn = an.to_material if quantity_id in ("sigma_11", "sigma_22", "tau_12") \
        else an.strain_to_material
    return turn(t, a)[..., k[quantity_id]]


def of(quantity_id: str, tensor, laws=None, ubiquitous=None) -> np.ndarray:
    """The quantity of the tensor of its kind (stress, strain or
    displacement), in the user's convention. A quantity of NEEDS_LAW takes
    ``laws``, one (law, state) of the engine per tensor of ``tensor``
    (its leading axes flattened); the post-process of ubiquitous joints,
    also its ``ubiquitous`` (results/ubiquitous.Definition; none: no
    value)."""
    if quantity_id == UBIQUITOUS:
        from ..model import conventions
        from . import ubiquitous as ub
        t = np.asarray(tensor, dtype=float)
        flat = conventions.engine_stress(t.reshape(-1, t.shape[-1]))
        if ubiquitous is None or not ubiquitous.defined:
            return np.full(t.shape[:-1], np.nan)
        if ubiquitous.rock and (laws is None or len(laws) != len(flat)):
            raise ValueError(f"{quantity_id!r} needs the law of each of its {len(flat)} points")
        return ub.factors(ubiquitous, flat, laws if ubiquitous.rock else None).reshape(
            t.shape[:-1])
    if quantity_id in MATERIAL_AXES:
        t = np.asarray(tensor, dtype=float)
        n = int(np.prod(t.shape[:-1]))
        if laws is None or len(laws) != n:
            raise ValueError(f"{quantity_id!r} needs the law of each of its {n} points")
        angles = np.array([getattr(law, "angle", 0.0) for law, _state in laws])
        return material_axes(quantity_id, t.reshape(-1, t.shape[-1]), angles).reshape(
            t.shape[:-1])
    if quantity_id in NEEDS_LAW:
        from ..model import conventions
        from . import strength
        t = np.asarray(tensor, dtype=float)
        flat = conventions.engine_stress(t.reshape(-1, t.shape[-1]))
        if laws is None or len(laws) != len(flat):
            raise ValueError(f"{quantity_id!r} needs the law of each of its {len(flat)} points")
        values = np.array([strength.factor(law, tuple(s), state)[0]
                           for (law, state), s in zip(laws, flat)])
        return values.reshape(t.shape[:-1])
    kind = get(quantity_id).kind
    if kind == STRESS:
        return stress_quantity(quantity_id, tensor)
    if kind == EFFECTIVE:
        return stress_quantity(quantity_id.removesuffix("_eff"), tensor)
    if kind in (PORE, EXCESS):
        return np.asarray(tensor, dtype=float)[..., 0].copy()
    if kind == CAM_CLAY:
        return cam_clay_quantity(quantity_id, tensor)
    if kind == STRAIN_HARDENING:
        return strain_hardening_quantity(quantity_id, tensor)
    if kind == HARDENING_SOIL:
        return hardening_soil_quantity(quantity_id, tensor)
    if kind == JOINTED_ROCK:
        return jointed_rock_quantity(quantity_id, tensor)
    if kind == STRAIN:
        return strain_quantity(quantity_id, tensor)
    return displacement_quantity(quantity_id, tensor)
