# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The flow of the results (spec 017, D10; RF-7 to RF-9): what is kept of the
flow of a stage, its quantities, and the questions asked of it.

* ``as_stored``: the flow of a stage (``model/flow.StageFlow``) as the
  results file keeps it (``store.FLOW_FIELDS``), by the nodes of the
  model's mesh;
* ``FlowView(results, k)``: the flow of stage ``k`` of a results file, and
  its quantities (``CATALOGUE``): **at the nodes** the total head h, the
  pressure head h - y and the pressure of the flow gamma_w (h - y) (with its
  suction: what the analysis takes is max(p, 0), the pore pressure of spec
  010); **per triangle of the flow** (constant in it: the head is linear)
  the Darcy velocity -K grad h along x, along y and its modulus, the
  gradient |grad h|, and the permeability along x and y with kr;
* ``section``: **the flux across a polyline**, cut by the triangles of the
  flow, sum of (v . n) l over its pieces (in axisymmetry (v . n) 2 pi r l,
  r at the middle of the piece, exact as r is linear along it: the whole
  ring, spec 017, D2), with n the normal to the LEFT of
  the way the polyline is drawn (the tangent turned +90 degrees): exact
  with a velocity constant per triangle. A piece along a side shared by two
  triangles takes the mean of the two (the normal flux of the finite
  element solution is not continuous across a side; their mean is the
  usual estimate). Per metre out of the plane;
* ``balance``: what enters and what leaves the model: the flux at the nodes
  of given head and at those of the seepage face held at P = 0 (the core's
  reactions: positive is water entering) and the flux applied (flows at
  nodes and infiltrations), the sum of all of them (the imbalance, zero to
  the rounding of the solve, also with a free surface: the face is where
  the water leaves). The flux into the model by its heads is the
  conservative measure of the discharge: a section that crosses the
  triangles cut by the free surface, where kr falls by orders within one
  triangle, is not (found in spec 017, T13);
* ``lines``: **the flow lines** from given points, traced exactly on the
  triangles (``ogr_core.fem.streamlines``): each is straight in a triangle;
* **the water of a transient** (spec 018, D13, D14): per triangle of the
  flow, the volumetric water content theta and the degree of saturation Sr
  = theta / theta_s, with the retention of its material (van Genuchten
  1980, the core's) at the pressure head of its centre (the mean of its
  three nodes: it is linear in the triangle); NaN where the material gives
  no retention. The time of the stage, its steps and the water stored are
  in the notes;
* ``free_surface``: the line p = 0, by linear interpolation of the pressure
  head along the sides of every triangle it crosses (it is linear there);
* ``field``: the triangles of a quantity ready to be drawn
  (``drawing.Field``): those of the flow, continuous for a quantity of the
  nodes and constant per triangle for one of the triangles.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import shapely
from ogr_core.fem import Element, Mesh, Node
from ogr_core.fem.streamlines import trace_streamline

from ..model import flow as fl
from . import quantities as qt

FLOW = "flow"
NODES, TRIANGLES = "nodes", "triangles"

#: the quantities of the flow (spec 017, D10), with where they live
CATALOGUE: tuple[qt.Quantity, ...] = (
    qt.Quantity("total_head", FLOW, qt.LENGTH, "Total head", "Total head",
                "h = y + p / gamma_w, at the nodes", "spec 017: the core's flow"),
    qt.Quantity("pressure_head", FLOW, qt.LENGTH, "Pressure head", "Pressure head",
                "h - y, at the nodes (negative above the free surface)",
                "spec 017: the core's flow"),
    qt.Quantity("flow_pressure", FLOW, qt.PRESSURE, "Pressure of the flow",
                "Pressure of the flow",
                "gamma_w (h - y), with its suction; the analysis takes max(p, 0)",
                "spec 017, D6"),
    qt.Quantity("discharge_x", FLOW, "flux", "Horizontal discharge velocity",
                "Radial discharge velocity", "v_x of v = -K grad h, per triangle",
                "Darcy; spec 017: the core's flow"),
    qt.Quantity("discharge_y", FLOW, "flux", "Vertical discharge velocity",
                "Axial discharge velocity", "v_y of v = -K grad h, per triangle",
                "Darcy; spec 017: the core's flow"),
    qt.Quantity("discharge", FLOW, "flux", "Total discharge velocity",
                "Total discharge velocity", "|v|, per triangle",
                "Darcy; spec 017: the core's flow"),
    qt.Quantity("gradient", FLOW, qt.DIMENSIONLESS, "Hydraulic gradient", "Hydraulic gradient",
                "|grad h|, per triangle", "spec 017: the core's flow"),
    qt.Quantity("permeability_x", FLOW, "flux", "Horizontal permeability",
                "Radial permeability", "K_xx kr(psi), per triangle", "spec 017, D4"),
    qt.Quantity("permeability_y", FLOW, "flux", "Vertical permeability", "Axial permeability",
                "K_yy kr(psi), per triangle", "spec 017, D4"),
    qt.Quantity("water_content", FLOW, qt.DIMENSIONLESS, "Water content", "Water content",
                "theta of the retention at the pressure head of the centre, per triangle",
                "van Genuchten (1980); spec 018, D14"),
    qt.Quantity("saturation", FLOW, qt.DIMENSIONLESS, "Degree of saturation",
                "Degree of saturation", "Sr = theta / theta_s, per triangle",
                "van Genuchten (1980); spec 018, D14"),
)
BY_ID = {q.id: q for q in CATALOGUE}
WHERE = {"total_head": NODES, "pressure_head": NODES, "flow_pressure": NODES}


def get(quantity_id: str) -> qt.Quantity:
    try:
        return BY_ID[quantity_id]
    except KeyError:
        raise KeyError(f"no quantity of the flow {quantity_id!r}; they are "
                       f"{', '.join(BY_ID)}") from None


# ------------------------------------------------------------- storing
def as_stored(sf: fl.StageFlow, n_nodes: int, m) -> dict:
    """The flow of a stage as ``store.Writer.add_flow`` takes it."""
    core, res, fm = sf.mesh.core, sf.result, sf.mesh
    mesh_of = fm.mesh_node
    tris = np.array([[mesh_of[n] for n in e.nodes] for e in core.elements], dtype=np.int64) \
        .reshape(-1, 3)
    kr = np.ones(len(core.elements)) if res.kr is None else np.asarray(res.kr, dtype=float)
    props = {x.id: fl.core_properties(x.hydraulic) for x in m.materials
             if x.hydraulic is not None}
    perm = np.array([props[e.material_id].conductivity_tensor()[:2] for e in core.elements],
                    dtype=float).reshape(-1, 2) * kr[:, None]
    # the nodes of given head and those of the seepage face held at P = 0:
    # the water leaves by both (their reactions)
    fixed = sorted(set(sf.conditions.heads) | set(res.seepage_nodes))
    # the fluxes of the whole ring in axisymmetry (spec 017, D2): the core's
    # are per radian, times 2 pi; 1 in plane strain
    ring = fl.ring(m)
    axi = m.analysis == "axisymmetric"
    applied: dict[int, float] = dict(sf.conditions.flows)
    for a, b, q in sf.conditions.sides:
        na, nb = core.nodes[a], core.nodes[b]
        length = float(np.hypot(nb.x - na.x, nb.y - na.y))
        if axi:                         # the integral of N_i q r ds, the core's
            ea, eb = q * length * (2 * na.x + nb.x) / 6, q * length * (na.x + 2 * nb.x) / 6
        else:
            ea = eb = 0.5 * q * length
        applied[a] = applied.get(a, 0.0) + ea
        applied[b] = applied.get(b, 0.0) + eb
    nodes = sorted(applied)
    # the water of every triangle (spec 018, D14): the retention of its
    # material at the pressure head of its centre; NaN without one
    centre = np.array([np.mean([res.total_head[n] - core.nodes[n].y for n in e.nodes])
                       for e in core.elements]).reshape(-1)
    by_id = {x.id: x for x in m.materials}
    theta = np.full(len(core.elements), np.nan)
    sat = np.full(len(core.elements), np.nan)
    for t, e in enumerate(core.elements):
        h = by_id[e.material_id].hydraulic
        if h is not None and h.has_retention():
            theta[t] = props[e.material_id].water_content(max(-centre[t], 0.0))
            sat[t] = theta[t] / h.wc_sat
    notes = {k: (list(v) if isinstance(v, tuple) else v) for k, v in sf.notes.items()}
    for key in ("error", "warning", "mesh_warning"):
        if key in res.notes:
            notes[key] = str(res.notes[key])
    if "rescue" in res.notes:
        notes["rescue"] = str(res.notes["rescue"])
    notes["gamma_w"] = float(m.water.gamma_w)
    notes["axisymmetric"] = axi
    return {"head": sf.head_at_nodes(n_nodes), "triangles": tris,
            "parent": np.asarray(fm.parent, dtype=np.int64),
            "velocity": np.asarray(res.velocity, dtype=float).reshape(-1, 2),
            "gradient": np.asarray(res.gradient, dtype=float), "kr": kr, "permeability": perm,
            "seepage_nodes": np.asarray([mesh_of[n] for n in res.seepage_nodes], dtype=np.int64),
            "fixed_nodes": np.asarray([mesh_of[n] for n in fixed], dtype=np.int64),
            "fixed_flux": ring * np.asarray([res.reactions[n] for n in fixed], dtype=float),
            "applied_nodes": np.asarray([mesh_of[n] for n in nodes], dtype=np.int64),
            "applied_flux": ring * np.asarray([applied[n] for n in nodes], dtype=float),
            "water_content": theta, "saturation": sat,
            "converged": bool(res.converged), "iterations": int(res.iterations),
            "solved_in": int(sf.solved_in), "notes": notes}


# ------------------------------------------------------------- reading
@dataclass(frozen=True)
class Balance:
    """What enters (> 0) and leaves (< 0) the model, m3/s per metre: by the
    nodes of given head and by the fluxes applied, and their sum."""
    head_in: float
    head_out: float
    applied_in: float
    applied_out: float

    @property
    def inflow(self) -> float:
        return self.head_in + self.applied_in

    @property
    def outflow(self) -> float:
        return self.head_out + self.applied_out

    @property
    def imbalance(self) -> float:
        return self.inflow + self.outflow


class FlowView:
    """The flow of stage ``k`` of a results file (the module's notes); or,
    with ``data``, of a flow solved and not written (``as_stored``), with
    the nodes and the material of every element of its mesh."""

    def __init__(self, results, k: int, data: dict | None = None, nodes=None,
                 element_material=None):
        if data is None:
            data = results.flow(k)
            if data is None:
                raise ValueError(f"stage {k} has no flow")
            nodes, element_material = results.mesh().nodes, results.mesh().element_material
        self.results, self.stage, self.data = results, k, data
        self.nodes = np.asarray(nodes, dtype=float)
        self.element_material = np.asarray(element_material)
        self.tris = data["triangles"]
        self.gamma_w = float(data["notes"].get("gamma_w", 9.81))
        #: axisymmetry (spec 017, D2): a section integrates (v . n) 2 pi r ds
        self.axisymmetric = bool(data["notes"].get("axisymmetric", False))
        self._core = None

    # the quantities
    def at_nodes(self, quantity: str) -> np.ndarray:
        h = self.data["head"]
        if quantity == "total_head":
            return h.copy()
        if quantity == "pressure_head":
            return h - self.nodes[:, 1]
        if quantity == "flow_pressure":
            return self.gamma_w * (h - self.nodes[:, 1])
        raise KeyError(f"{quantity!r} is not a quantity of the nodes")

    def per_triangle(self, quantity: str) -> np.ndarray:
        v = self.data["velocity"]
        if quantity == "discharge_x":
            return v[:, 0].copy()
        if quantity == "discharge_y":
            return v[:, 1].copy()
        if quantity == "discharge":
            return np.hypot(v[:, 0], v[:, 1])
        if quantity == "gradient":
            return self.data["gradient"].copy()
        if quantity == "permeability_x":
            return self.data["permeability"][:, 0].copy()
        if quantity == "permeability_y":
            return self.data["permeability"][:, 1].copy()
        if quantity in ("water_content", "saturation"):
            # a file of before spec 018 has neither: NaN, no retention
            got = self.data.get(quantity)
            return (np.full(len(self.tris), np.nan) if got is None
                    else np.asarray(got, dtype=float).copy())
        raise KeyError(f"{quantity!r} is not a quantity of the triangles")

    def field(self, quantity: str, absolute: bool = False):
        """The triangles of ``quantity`` to draw (``drawing.Field``)."""
        from .drawing import Field
        get(quantity)
        xy = self.nodes[self.tris].reshape(-1, 2)
        if WHERE.get(quantity) == NODES:
            values = self.at_nodes(quantity)[self.tris].reshape(-1)
        else:
            values = np.repeat(self.per_triangle(quantity), 3)
        if absolute:
            values = np.abs(values)
        parent = self.data["parent"]
        mats = self.element_material[parent]
        triangles = np.arange(len(xy), dtype=np.int64).reshape(-1, 3)
        return Field(quantity, self.stage, 0, absolute, xy, triangles,
                     np.asarray(values, dtype=float), parent, mats)

    def at(self, quantity: str, x: float, y: float) -> float | None:
        """The value at (x, y): linear in a triangle for a quantity of the
        nodes, its constant for one of the triangles; None outside."""
        t, lam = self._locate(x, y)
        if t is None:
            return None
        if WHERE.get(quantity) == NODES:
            values = self.at_nodes(quantity)[self.tris[t]]
            return float(np.dot(lam, values))
        return float(self.per_triangle(quantity)[t])

    def _locate(self, x, y):
        p = self.nodes[self.tris]                                      # (T, 3, 2)
        x1, y1 = p[:, 0, 0], p[:, 0, 1]
        x2, y2 = p[:, 1, 0], p[:, 1, 1]
        x3, y3 = p[:, 2, 0], p[:, 2, 1]
        det = (y2 - y3) * (x1 - x3) + (x3 - x2) * (y1 - y3)
        l1 = ((y2 - y3) * (x - x3) + (x3 - x2) * (y - y3)) / det
        l2 = ((y3 - y1) * (x - x3) + (x1 - x3) * (y - y3)) / det
        lam = np.stack([l1, l2, 1.0 - l1 - l2], axis=1)
        worst = lam.min(axis=1)
        t = int(np.argmax(worst))
        if worst[t] < -1e-9:
            return None, None
        return t, lam[t]

    # the questions
    def section(self, vertices) -> float:
        """The flux across the polyline ``vertices`` (the module's notes),
        m3/s per metre, positive to its left."""
        v = self.data["velocity"]
        polys = shapely.polygons(self.nodes[self.tris])
        tree = shapely.STRtree(polys)
        total = 0.0
        for a, b in zip(vertices, vertices[1:]):
            a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
            d = b - a
            length = float(np.hypot(*d))
            if length == 0.0:
                continue
            n = np.array([-d[1], d[0]]) / length
            seg = shapely.LineString([a, b])
            hits = tree.query(seg, predicate="intersects")
            pieces: dict = {}
            for t in hits:
                cut = shapely.intersection(seg, polys[t])
                ell = cut.length
                if ell <= 1e-12 * length:
                    continue
                key = tuple(np.round(np.asarray(cut.bounds), 12))
                pieces.setdefault(key, []).append((ell, float(v[t] @ n)))
            for key, found in pieces.items():
                ell = found[0][0]
                # in axisymmetry r is linear along the piece: its integral is ell r_mid
                r = 2.0 * np.pi * 0.5 * (key[0] + key[2]) if self.axisymmetric else 1.0
                total += ell * r * float(np.mean([q for _l, q in found]))
        return total

    def balance(self) -> Balance:
        f, a = self.data["fixed_flux"], self.data["applied_flux"]
        return Balance(float(f[f > 0].sum()), float(f[f < 0].sum()), float(a[a > 0].sum()),
                       float(a[a < 0].sum()))

    def seepage_nodes(self) -> list[tuple[float, float]]:
        return [tuple(self.nodes[n]) for n in self.data["seepage_nodes"]]

    def _core_mesh(self) -> Mesh:
        if self._core is None:
            used = np.unique(self.tris)
            index = {int(n): i for i, n in enumerate(used)}
            nodes = [Node(i, float(self.nodes[n][0]), float(self.nodes[n][1]))
                     for i, n in enumerate(used)]
            elements = [Element(t, tuple(index[int(n)] for n in tri), None)
                        for t, tri in enumerate(self.tris)]
            self._core = Mesh(nodes=nodes, elements=elements)
        return self._core

    def _directions(self) -> list[tuple[float, float]]:
        """The velocities over the largest of them: the same lines (a flow
        line is the same for the field times any constant). The core's tracer
        compares a parameter in time with a length (``_exit``, eps = 1e-12
        times the element size), so with the velocities of a real soil
        (1e-6 m/s) it took the edge it came in by for its exit and wandered
        off a uniform field by 1.4 m (found in spec 017, T7, and reported to
        OGR-Core); with velocities of order 1 it is exact."""
        v = np.asarray(self.data["velocity"], dtype=float)
        top = float(np.max(np.hypot(v[:, 0], v[:, 1]))) if len(v) else 0.0
        return [tuple(x) for x in (v / top if top > 0.0 else v)]

    def lines(self, starts) -> list[list[tuple[float, float]]]:
        """The flow line through each point of ``starts`` (both ways)."""
        mesh = self._core_mesh()
        velocity = self._directions()
        return [[tuple(p) for p in trace_streamline(mesh, velocity, (float(x), float(y)))]
                for x, y in starts]

    def many_lines(self, count: int = 10) -> list[list[tuple[float, float]]]:
        """``count`` flow lines at most, started across the mean flow
        (``ogr_core.fem.streamlines.streamlines``)."""
        from ogr_core.fem.streamlines import streamlines
        mesh = self._core_mesh()
        return [[tuple(p) for p in line]
                for line in streamlines(mesh, self._directions(), count)]

    def free_surface(self) -> list[tuple[tuple[float, float], tuple[float, float]]]:
        """The pieces of the line p = 0, one per triangle it crosses."""
        hp = self.at_nodes("pressure_head")
        out = []
        for tri in self.tris:
            vals = hp[tri]
            if np.any(np.isnan(vals)):
                continue
            cut = []
            for i in range(3):
                a, b = tri[i], tri[(i + 1) % 3]
                pa, pb = hp[a], hp[b]
                if (pa < 0.0) != (pb < 0.0) and pa != pb:
                    t = pa / (pa - pb)
                    cut.append(tuple(self.nodes[a] + t * (self.nodes[b] - self.nodes[a])))
            if len(cut) == 2:
                out.append((cut[0], cut[1]))
        return out
