# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The models of cases 088 and 089 (spec 034, D15) through the program's model
(not a test file: the runner only collects test_*.py), as their ``caso.md``
gives them:

* ``thm07(direction)``: the column of VER-THM-07, 0.02 x 0.3 m, the mapped
  mesh of three-node triangles, 2 x ``ny``; Ks = 1e-6 m/s, k = 0.01 W/m/C,
  rho c = 2.5e6 J/m3/C, c_w = 4186 J/kg/C; 0 C at the base and 1 C at the
  top; the heads 0.31 at the top and 0.30 at the base ("down"), the other
  way ("up"), or 0.300 + 2/3e-3 on the left and 0.300 on the right with the
  top and the base impermeable ("across", q = 3.33e-8 m/s); steady, or
  transient from 0 C to 150 days;
* ``thm08()``: the column of VER-THM-08 (Kurylyk et al. 2014, their run 10),
  0.01 x 2 m, three-node triangles 1 x ``ny``; Ks = 3.17e-6 m/s, the heads 3
  at the top and 1 at the base (q = Ks, down); k = 1.839 W/m/C and rho c =
  3.201e6 J/m3/C, n = theta = 0.5, the linear curve 0 to -0.0005 C, L =
  334 000 J/kg, c_w = 4182 J/kg/C; -0.001 C at the start and at the base, 1
  C at the top; stages at 5, 10, 15 and 20 days.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import edit, translate
from ogr_fem2d.model import model as md

DAY = 86400.0


def _column(width, height, nx, ny, material, stages, settings):
    ext = md.Boundary("e", md.EXTERNAL, ((0.0, 0.0), (width, 0.0), (width, height),
                                         (0.0, height)), True,
                      tuple(md.SegmentAttr(k, None, d) for k, d in
                            ((0, nx), (1, ny), (2, nx), (3, ny))))
    return md.Model(
        boundaries=(ext,), materials=(material,),
        stages=stages,
        assignments=(md.Assignment((0.5 * width, 0.5 * height), material.id,
                                   (False,) * len(stages)),),
        default_restraint=md.XY,
        mesh_settings=g.MeshSettings(kind=g.MAPPED, nodes_per_element=3),
        thermal=md.ThermalSettings(**settings))


def _sides(width, height):
    top = md.Span("e", (width, height), (0.0, height))
    base = md.Span("e", (0.0, 0.0), (width, 0.0))
    left = md.Span("e", (0.0, height), (0.0, 0.0))
    right = md.Span("e", (width, 0.0), (width, height))
    return top, base, left, right


def thm07(direction="down", transient=False, ny=30, nx=2, advection=True, steps=150,
          mesh=True):
    width, height = 0.02, 0.3
    mat = md.Material("arena", "Arena saturada", 1.0e4, 0.3, 0.0, md.BODY_FORCE,
                      pore_pressure=md.PORE_FEM, hydraulic=md.Hydraulic(ks=1.0e-6),
                      thermal=md.ThermalProperty(conductivity=0.01, capacity=2.5e6))
    settings = dict(enabled=True, transient=transient, water_heat=4186.0, advection=advection)
    if transient:
        settings.update(initial_temperature=0.0, lumped=True, steps=steps)
    stages = (md.Stage("1", "Columna", time=150 * DAY if transient else None),)
    m = _column(width, height, nx, ny, mat, stages, settings)
    top, base, left, right = _sides(width, height)
    heads = {"down": ((top, 0.31), (base, 0.30)), "up": ((top, 0.30), (base, 0.31)),
             "across": ((left, 0.300 + 2.0e-3 / 3.0), (right, 0.300))}[direction]
    for span, h in heads:
        m = edit.add_flow_condition(m, md.TOTAL_HEAD, span=span, value=h)
    m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, 1.0, span=top)
    m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, 0.0, span=base)
    return translate.mesh(m) if mesh else m


def thm08(ny=400, steps=20, mesh=True, days=(5, 10, 15, 20)):
    width, height = 0.01, 2.0
    water = md.FreezingWater(porosity=0.5, content=0.5, dry_density=None, curve="linear",
                             liquidus=0.0, solidus=-0.0005, residual=0.0, latent=True,
                             capacity="constant")
    mat = md.Material("arena", "Arena saturada", 1.0e4, 0.3, 0.0, md.BODY_FORCE,
                      pore_pressure=md.PORE_FEM, hydraulic=md.Hydraulic(ks=3.17e-6),
                      thermal=md.ThermalProperty(conductivity=1.839, capacity=3.201e6,
                                                 freezing=water))
    settings = dict(enabled=True, transient=True, initial_temperature=-0.001, lumped=True,
                    steps=steps, tolerance=1e-6, latent_heat=334000.0, water_heat=4182.0,
                    advection=True)
    stages = tuple(md.Stage(str(k + 1), f"{d} días", time=d * DAY) for k, d in enumerate(days))
    m = _column(width, height, 1, ny, mat, stages, settings)
    top, base, _left, _right = _sides(width, height)
    m = edit.add_flow_condition(m, md.TOTAL_HEAD, span=top, value=3.0)
    m = edit.add_flow_condition(m, md.TOTAL_HEAD, span=base, value=1.0)
    m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, 1.0, span=top)
    m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, -0.001, span=base)
    return translate.mesh(m) if mesh else m
