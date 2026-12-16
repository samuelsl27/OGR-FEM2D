# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.173 (spec 036, the anomaly 036-12, corrected with the owner's OK of
2026-12-16) — an XFEM joint does not cut the heat.

Invariants protected:

* **the copies of an XFEM joint are one node of the heat** (spec 035: an XFEM
  joint does not split the nodes of the heat; before v0.0.173 they were left
  apart and the joint insulated perfectly): ``heat_nodes`` gives every copy
  its node of the mesh;
* **the steady column of case 090 with an XFEM joint is the column without
  a joint**: the two layers in series (``_boundaries_035.series`` with no
  resistance at the joint) at every node, to 1e-9, with the joint along the
  contact of the layers (by the sides) and with one that cuts the elements
  of the upper layer (the general mesher: the field, linear in each layer,
  is in the space of any mesh that follows the contact). Without the
  correction (measured by hand) both fail: the joint insulates, 6.67 degrees
  off at its faces.
"""
from __future__ import annotations

import numpy as np

import _boundaries_035 as ref
import _boundaries_models as bm
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import edit, translate
from ogr_fem2d.model import model as md
from ogr_fem2d.model import thermal as mt


def _xfem_column(y=None):
    """The column of case 090 with no insulation and its joint XFEM, along
    the contact of the layers (by the sides); with ``y``, the same column
    meshed by the general mesher (T3, 0.1 m), the joint across the upper
    layer at y, cutting the elements (its ends, vertices of the boundary)."""
    if y is None:
        m = edit.set_joint(bm.column090("none"), 0, xfem=True)
        return translate.mesh(m)
    ext = md.Boundary("e", md.EXTERNAL, ((0.0, 0.0), (1.0, 0.0), (1.0, 2.0), (1.0, y),
                                         (1.0, 3.0), (0.0, 3.0), (0.0, y), (0.0, 2.0)), True)
    layers = md.Boundary("i", md.MATERIAL, ((0.0, 2.0), (1.0, 2.0)), False)
    low = md.Material("bajo", "Capa inferior", 1e4, 0.3,
                      thermal=md.ThermalProperty(conductivity=2.0, capacity=2.0e6))
    up = md.Material("alto", "Capa superior", 1e4, 0.3,
                     thermal=md.ThermalProperty(conductivity=0.5, capacity=2.0e6))
    m = md.Model(
        boundaries=(ext, layers), materials=(low, up), stages=(md.Stage("1", "Columna"),),
        assignments=(md.Assignment((0.5, 1.0), "bajo", (False,)),
                     md.Assignment((0.5, 2.5), "alto", (False,))),
        default_restraint=md.XY,
        mesh_settings=g.MeshSettings(kind="uniform", size=0.1, nodes_per_element=3),
        joint_properties=(md.JointProperty("jp", "Junta"),),
        thermal=md.ThermalSettings(enabled=True))
    m = edit.add_joint(m, "jp", [(0.0, y), (1.0, y)], True, True, xfem=True)
    m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, 10.0,
                                   span=md.Span("e", (1.0, 3.0), (0.0, 3.0)))
    m = edit.add_thermal_condition(m, md.THERMAL_TEMPERATURE, 0.0,
                                   span=md.Span("e", (0.0, 0.0), (1.0, 0.0)))
    return translate.mesh(m)


class TestTheHeatAcrossAnXfemJoint:
    def test_the_copies_are_one_node_of_the_heat(self):
        m = _xfem_column(2.55)
        ctx = translate.context(m)
        origin = ctx.xfem.enrichment.origin
        assert ctx.xfem.enrichment.cut and any(o != n for n, o in enumerate(origin))
        nodes = mt.heat_nodes(ctx, 0)
        for n, o in enumerate(origin):
            assert nodes[n] == nodes[o], n

    def test_the_steady_column_is_the_one_without_a_joint(self):
        for y in (None, 2.55):
            m = _xfem_column(y)
            (st,) = list(mt.stages(m))
            ctx = translate.context(m)
            heights = np.array(ctx.mesh.nodes)[:, 1]
            want, _q = ref.series(heights, 0.0, 10.0, 2.0, 2.0, 1.0, 0.5, 1e300)
            got = np.asarray(st.temperature)
            assert len(got) == len(heights), (len(got), len(heights))
            assert np.max(np.abs(got - want)) < 1e-9, (y, np.max(np.abs(got - want)))
