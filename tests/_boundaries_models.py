# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The models of spec 035 through the program's model (not a test file: the
runner only collects test_*.py):

* ``jointed(insulation, conductance)``: the 2 x 1 m block of spec 029's test
  of the joint, a vertical joint at x = 1 m, 0 C on the left and 10 C on the
  right, k = 2 W/m/C on the left and 0.5 on the right (case 090 is this
  turned up: ``column090``);
* ``column090(...)``: the column of case 090, 1 x 3 m, two layers (L1 = 2 m,
  k1 = 2; L2 = 1 m, k2 = 0.5 W/m/C), a horizontal joint at y = 2 m, 0 C at
  the base and 10 C at the top, three-node triangles of the mapped mesh, 1 x
  30; steady or a transient of 30 days from 0 C (rho c = 2e6 J/m3/C);
* ``column091(stability)``: the column of case 091, 1 x 10 m, k = 1.5 W/m/C,
  2 C at the base and the surface balance of the climate of the
  comprobaciones at the top (S by the FAO-56 at 65 N on day 180 with n/N =
  0.6), three-node triangles 1 x 10, steady.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import edit, translate
from ogr_fem2d.model import model as md

DAY = 86400.0
CLIMATE = dict(air=10.0, wind=2.0, albedo=0.2, emissivity_soil=0.95, emissivity_air=0.75,
               air_capacity=1200.0, reference_height=2.0, evaporation=1.0e-8,
               solar_method="calculated", latitude=65.0, day=180.0, sunshine=0.6)


def column090(insulation="conductance", conductance=1.0, transient=False, ny=(20, 10),
              steps=30, installed=None):
    ext = md.Boundary("e", md.EXTERNAL, ((0.0, 0.0), (1.0, 0.0), (1.0, 2.0), (1.0, 3.0),
                                         (0.0, 3.0), (0.0, 2.0)), True,
                      tuple(md.SegmentAttr(k, None, d) for k, d in
                            ((0, 1), (1, ny[0]), (2, ny[1]), (3, 1), (4, ny[1]), (5, ny[0]))))
    joint = md.Boundary("j", md.JOINT, ((0.0, 2.0), (1.0, 2.0)), False,
                        (md.SegmentAttr(0, None, 1),))
    layers = md.Boundary("i", md.MATERIAL, ((0.0, 2.0), (1.0, 2.0)), False,
                         (md.SegmentAttr(0, None, 1),))
    low = md.Material("bajo", "Capa inferior", 1e4, 0.3,
                      thermal=md.ThermalProperty(conductivity=2.0, capacity=2.0e6))
    up = md.Material("alto", "Capa superior", 1e4, 0.3,
                     thermal=md.ThermalProperty(conductivity=0.5, capacity=2.0e6))
    settings = dict(enabled=True, transient=transient)
    if transient:
        settings.update(initial_temperature=0.0, lumped=True, steps=steps)
    stages = (md.Stage("1", "Columna", time=30 * DAY if transient else None),)
    prop = md.JointProperty("jp", "Junta", insulation=insulation,
                            conductance=conductance if insulation == "conductance" else None)
    m = md.Model(
        boundaries=(ext, layers, joint), materials=(low, up), stages=stages,
        assignments=(md.Assignment((0.5, 1.0), "bajo", (False,)),
                     md.Assignment((0.5, 2.5), "alto", (False,))),
        default_restraint=md.XY,
        mesh_settings=g.MeshSettings(kind=g.MAPPED, nodes_per_element=3),
        joint_properties=(prop,),
        joints=(md.Joint("j", "jp", True, True, installed=installed or (True,), slips=(True,)),),
        thermal=md.ThermalSettings(**settings))
    m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, 10.0,
                                   span=md.Span("e", (1.0, 3.0), (0.0, 3.0)))
    m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, 0.0,
                                   span=md.Span("e", (0.0, 0.0), (1.0, 0.0)))
    return translate.mesh(m)


def column091(stability="richardson", tolerance=1e-9, passes=200, n=10, **climate):
    ext = md.Boundary("e", md.EXTERNAL, ((0.0, 0.0), (1.0, 0.0), (1.0, 10.0), (0.0, 10.0)),
                      True, tuple(md.SegmentAttr(k, None, d) for k, d in
                                  ((0, 1), (1, n), (2, 1), (3, n))))
    mat = md.Material("suelo", "Suelo", 1e4, 0.3, thermal=md.ThermalProperty(conductivity=1.5))
    m = md.Model(
        boundaries=(ext,), materials=(mat,), stages=(md.Stage("1", "Columna"),),
        assignments=(md.Assignment((0.5, 5.0), "suelo", (False,)),),
        default_restraint=md.XY,
        mesh_settings=g.MeshSettings(kind=g.MAPPED, nodes_per_element=3),
        thermal=md.ThermalSettings(enabled=True, tolerance=tolerance, max_iterations=passes))
    m = edit.set_climate(m, "verano", stability=stability, **dict(CLIMATE, **climate))
    m = edit.add_thermal_condition(m, md.THERMAL_SURFACE, 0.0,
                                   span=md.Span("e", (1.0, 10.0), (0.0, 10.0)), climate="verano")
    m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, 2.0,
                                   span=md.Span("e", (0.0, 0.0), (1.0, 0.0)))
    return translate.mesh(m)
