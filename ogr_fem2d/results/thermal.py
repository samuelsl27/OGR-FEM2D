# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The heat of the results (spec 029, D19-D21; RF-10): what is kept of the
heat of a stage, its quantities, and the questions asked of it.

* ``as_stored``: the heat of a stage (``model/thermal.StageThermal``) as the
  results file keeps it (``store.THERMAL_FIELDS``): the temperature of every
  node of the mesh (NaN out of the domain), the gradient, the flux and the
  conductivity tensor (kxx, kyy, kxy) of every element at its centre (NaN
  where inactive), the instants and the temperature of every history point
  at each (NaN where the domain is not), and the notes;
* ``ThermalView(results, k)``: the heat of stage ``k`` and its quantities
  (``CATALOGUE``): **the temperature** (at the nodes, continuous: drawn and
  asked with the shape functions of its element, exact), **the heat flux**
  q = -k grad T along x, along y and its modulus, and **the gradient** of the
  temperature (its modulus). A flux or a gradient is drawn constant in each
  element (its centre) and asked exactly at the point (the gradient of the
  element there, with the tensor of its centre);
* ``section``: **the heat across a polyline** (D19), positive to the LEFT of
  the way it is drawn: every piece of it inside an element (its straight
  sides between corners), with five Gauss points along it (the flux is not
  constant in a six- or eight-node element); a piece along a side shared by
  two elements takes their mean. Per metre out of the plane; in
  axisymmetry, 2 pi r ds: the whole ring (spec 017, D2);
* ``balance``: the heat that entered in the stage (D19) by the imposed
  temperatures, the convection, the fluxes and the sources, and the heat
  stored (J per metre, or W in a steady state);
* ``history``: the instants and the temperature of every history point;
* **the thermal strain** (spec 030, D14): alpha dT since the reference (the
  end of the first stage), linear, of every integration point when the
  temperatures strain the model (``strain``), its mean in every element;
  nought where nothing expands;
* **the water that freezes** (spec 033, D15): the unfrozen water theta_u, the
  ice theta_i (as water) and the frozen fraction 1 - f of every element at its
  centre, when a material has water (``water``); NaN where none has.
  The front is the isotherm of the liquidus: the frozen fraction and the
  temperature show it.

Units: SI (spec 029, D12): C, W/m2, C/m, W per metre.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math

import numpy as np
import shapely

from ..engine.reference import loads
from ..engine.reference.dynamics import SHAPES
from . import quantities as qt

THERMAL = "thermal"
TEMPERATURE, HEAT_FLUX, GRADIENT = "temperature", "heat_flux", "temperature_gradient"
THERMAL_STRAIN = "thermal_strain"
WATER_STATE = "water_state"
#: the columns of ``water`` (spec 033): f, theta_u, theta_i
_WATER = {"unfrozen_water": 1, "ice_content": 2}
_ZT = "Zienkiewicz and Taylor (2000), Eq. (7.18)"

#: the quantities of the heat (D21)
CATALOGUE: tuple[qt.Quantity, ...] = (
    qt.Quantity("temperature", THERMAL, TEMPERATURE, "Temperature", "Temperature",
                "T at the nodes, continuous (the shape functions of the element)",
                "spec 029: the heat of this program's engine"),
    qt.Quantity("heat_flux_x", THERMAL, HEAT_FLUX, "Horizontal heat flux", "Radial heat flux",
                "q_x of q = -k grad T", _ZT),
    qt.Quantity("heat_flux_y", THERMAL, HEAT_FLUX, "Vertical heat flux", "Axial heat flux",
                "q_y of q = -k grad T", _ZT),
    qt.Quantity("heat_flux", THERMAL, HEAT_FLUX, "Heat flux", "Heat flux",
                "|q|, q = -k grad T", _ZT),
    qt.Quantity("temperature_gradient", THERMAL, GRADIENT, "Temperature gradient",
                "Temperature gradient", "|grad T|", "spec 029"),
    qt.Quantity("thermal_strain", THERMAL_STRAIN, THERMAL_STRAIN, "Thermal strain",
                "Thermal strain",
                "alpha dT since the end of the first stage, linear, the mean of the element "
                "(tension positive: a heating lengthens)",
                "Zienkiewicz and Taylor (2000), Eq. (4.26); spec 030"),
    qt.Quantity("unfrozen_water", WATER_STATE, WATER_STATE, "Unfrozen water content",
                "Unfrozen water content",
                "theta_u = theta f, the volumetric content of liquid water, at the centre of "
                "the element", "McKenzie, Voss and Siegel (2007), Eqs. (6)-(9); spec 033"),
    qt.Quantity("ice_content", WATER_STATE, WATER_STATE, "Ice content", "Ice content",
                "theta_i = theta (1 - f), the ice measured as the water it comes from, at the "
                "centre of the element", "spec 033, D6"),
    qt.Quantity("frozen_fraction", WATER_STATE, WATER_STATE, "Frozen fraction",
                "Frozen fraction",
                "1 - f, the fraction of the water that is ice, at the centre of the element",
                "spec 033, D6"),
)
BY_ID = {q.id: q for q in CATALOGUE}
UNITS = {TEMPERATURE: "°C", HEAT_FLUX: "W/m²", GRADIENT: "°C/m", THERMAL_STRAIN: "—",
         WATER_STATE: "—"}
#: the five points of Gauss along a piece of a section, on [0, 1]
_G5 = tuple((0.5 * (1.0 + x), 0.5 * w) for x, w in (
    (-0.906179845938664, 0.236926885056189), (-0.538469310105683, 0.478628670499366),
    (0.0, 0.568888888888889), (0.538469310105683, 0.478628670499366),
    (0.906179845938664, 0.236926885056189)))


def get(quantity_id: str) -> qt.Quantity:
    return BY_ID[quantity_id]


def as_stored(st, n_nodes: int | None = None, strain=None) -> dict:
    """The heat of a stage (``model/thermal.StageThermal``) as the results
    file keeps it, on ``n_nodes`` nodes (those of the engine: the own nodes
    of the liners after those of the mesh, NaN); ``strain``, the thermal
    strain of every integration point (spec 030, D14), or None."""
    n_el = len(st.gradient)
    tensor = np.full((n_el, 3), np.nan) if st.tensors is None else st.tensors
    temperature = np.asarray(st.temperature, dtype=float)
    if n_nodes is not None and n_nodes > len(temperature):
        temperature = np.concatenate([temperature, np.full(n_nodes - len(temperature), np.nan)])
    return {"temperature": temperature,
            "gradient": np.asarray(st.gradient, dtype=float).reshape(-1, 2),
            "flux": np.asarray(st.flux, dtype=float).reshape(-1, 2),
            "conductivity": np.asarray(tensor, dtype=float).reshape(-1, 3),
            "times": np.asarray(st.times, dtype=float),
            "history": np.asarray(st.history, dtype=float).reshape(len(st.times), -1),
            "strain": None if strain is None else np.asarray(strain, dtype=float),
            "water": (None if getattr(st, "water", None) is None
                      else np.asarray(st.water, dtype=float).T.copy()),
            "notes": dict(st.notes)}


class ThermalView:
    """The heat of stage ``k`` of a results file (the module's notes); or,
    with ``data``, of a heat solved and not written (``as_stored``), with
    the nodes and the elements of the mesh."""

    def __init__(self, results, k: int, data: dict | None = None, nodes=None, elements=None,
                 element_material=None, axisymmetric: bool | None = None):
        if data is None:
            data = results.thermal(k)
            if data is None:
                raise ValueError(f"stage {k} has no thermal analysis")
            mesh = results.mesh()
            nodes, elements, element_material = mesh.nodes, mesh.elements, mesh.element_material
        if axisymmetric is None:
            axisymmetric = bool(data["notes"].get("axisymmetric", False))
        self.results, self.stage, self.data = results, k, data
        self.nodes = np.asarray(nodes, dtype=float)
        self.elements = np.asarray(elements, dtype=np.int64)
        self.element_material = (np.zeros(len(self.elements), dtype=np.int64)
                                 if element_material is None else np.asarray(element_material))
        self.axisymmetric = bool(axisymmetric)
        self.temperature = np.asarray(data["temperature"], dtype=float)
        self.active = ~np.isnan(np.asarray(data["gradient"], dtype=float)[:, 0])
        self.shape = SHAPES[self.elements.shape[1]]
        self.corners = loads.CORNERS[self.elements.shape[1]]

    # the quantities
    def per_element(self, quantity: str) -> np.ndarray:
        g, q = np.asarray(self.data["gradient"]), np.asarray(self.data["flux"])
        if quantity == "heat_flux_x":
            return q[:, 0].copy()
        if quantity == "heat_flux_y":
            return q[:, 1].copy()
        if quantity == "heat_flux":
            return np.hypot(q[:, 0], q[:, 1])
        if quantity == "temperature_gradient":
            return np.hypot(g[:, 0], g[:, 1])
        if quantity == "thermal_strain":
            # spec 030 (D14): the mean of the points of every element; nought
            # where nothing expands, NaN out of the domain
            out = np.where(self.active, 0.0, np.nan)
            strain = self.data.get("strain")
            if strain is not None and len(self.elements):
                per = np.asarray(strain, dtype=float).reshape(len(self.elements), -1)
                out = np.where(self.active, per.mean(axis=1), np.nan)
            return out
        if quantity in ("unfrozen_water", "ice_content", "frozen_fraction"):
            # spec 033 (D15): NaN where no material has water
            water = self.data.get("water")
            if water is None:
                return np.full(len(self.elements), np.nan)
            water = np.asarray(water, dtype=float)
            if quantity == "frozen_fraction":
                return 1.0 - water[:, 0]
            return water[:, _WATER[quantity]].copy()
        raise KeyError(f"{quantity!r} is not a quantity of the elements")

    def field(self, quantity: str, absolute: bool = False, level: int = 2):
        """The triangles of ``quantity`` to draw (``drawing.Field``): the
        elements of the domain subdivided as the other quantities are."""
        from .drawing import Field, square_subdivision, subdivision
        get(quantity)
        elements = np.flatnonzero(self.active)
        conn = self.elements[elements]
        quad = conn.shape[1] in (4, 8)
        local, tris = square_subdivision(level) if quad else subdivision(level)
        n = np.array([self.shape.shape_functions(*p) for p in local])          # (S, nn)
        xy = np.einsum("sn,enk->esk", n, self.nodes[conn])
        if quantity == "temperature":
            values = np.einsum("sn,en->es", n, self.temperature[conn]).reshape(-1)
        else:
            values = np.repeat(self.per_element(quantity)[elements], len(local))
        if absolute:
            values = np.abs(values)
        s = len(local)
        triangles = (tris[None, :, :] + s * np.arange(len(elements))[:, None, None]).reshape(-1, 3)
        per = len(tris)
        return Field(quantity, self.stage, level, absolute, xy.reshape(-1, 2), triangles,
                     np.asarray(values, dtype=float), np.repeat(elements, per),
                     np.repeat(self.element_material[elements], per))

    def _locate(self, x: float, y: float):
        """(element, its local coordinates) of the point in the domain, or
        (None, None)."""
        box = self.nodes[self.elements]
        tol = 1e-9 * max(1.0, float(np.abs(self.nodes).max()))
        near = ((box[..., 0].min(axis=1) <= x + tol) & (box[..., 0].max(axis=1) >= x - tol)
                & (box[..., 1].min(axis=1) <= y + tol) & (box[..., 1].max(axis=1) >= y - tol)
                & self.active)
        for e in np.flatnonzero(near):
            try:
                local = loads.local_coordinates(self.shape, [tuple(p) for p in
                                                             self.nodes[self.elements[e]]], x, y)
            except ValueError:
                continue
            return int(e), local
        return None, None

    def _gradient(self, e: int, local) -> np.ndarray:
        el = self.elements[e]
        dn = np.asarray(self.shape.shape_derivatives_local(*local))
        jac = dn.T @ self.nodes[el]
        return np.linalg.solve(jac, dn.T) @ self.temperature[el]

    def _flux(self, e: int, local) -> np.ndarray:
        kxx, kyy, kxy = np.asarray(self.data["conductivity"])[e]
        g = self._gradient(e, local)
        return -np.array([kxx * g[0] + kxy * g[1], kxy * g[0] + kyy * g[1]])

    def at(self, quantity: str, x: float, y: float) -> float | None:
        """The value at (x, y), or None out of the domain."""
        get(quantity)
        e, local = self._locate(x, y)
        if e is None:
            return None
        if quantity == "temperature":
            return float(np.dot(self.shape.shape_functions(*local),
                                self.temperature[self.elements[e]]))
        if quantity == "temperature_gradient":
            return float(np.hypot(*self._gradient(e, local)))
        if quantity in ("thermal_strain", "unfrozen_water", "ice_content", "frozen_fraction"):
            v = float(self.per_element(quantity)[e])
            return None if math.isnan(v) else v
        q = self._flux(e, local)
        return float({"heat_flux_x": q[0], "heat_flux_y": q[1],
                      "heat_flux": math.hypot(*q)}[quantity])

    # the questions
    def section(self, vertices) -> float:
        """The heat across the polyline ``vertices``, W per metre (the whole
        ring in axisymmetry), positive to its left."""
        polys = shapely.polygons(self.nodes[self.elements[:, :self.corners]])
        live = np.flatnonzero(self.active)
        tree = shapely.STRtree(polys[live])
        total = 0.0
        for a, b in zip(vertices, vertices[1:]):
            a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
            d = b - a
            length = float(np.hypot(*d))
            if length == 0.0:
                continue
            normal = np.array([-d[1], d[0]]) / length
            seg = shapely.LineString([a, b])
            pieces: dict = {}
            for i in tree.query(seg, predicate="intersects"):
                e = int(live[i])
                cut = shapely.intersection(seg, polys[e])
                if cut.length <= 1e-12 * length:
                    continue
                for part in getattr(cut, "geoms", [cut]):
                    if part.length <= 1e-12 * length:
                        continue
                    p0, p1 = np.asarray(part.coords[0]), np.asarray(part.coords[-1])
                    heat = 0.0
                    for s, w in _G5:
                        p = p0 + s * (p1 - p0)
                        try:
                            local = loads.local_coordinates(
                                self.shape, [tuple(q) for q in self.nodes[self.elements[e]]],
                                *p)
                        except ValueError:          # a curved side: the nearest inside
                            continue
                        r = 2.0 * math.pi * p[0] if self.axisymmetric else 1.0
                        heat += w * float(self._flux(e, local) @ normal) * r
                    key = tuple(np.round(np.asarray(part.bounds), 12))
                    pieces.setdefault(key, []).append(heat * part.length)
            total += sum(float(np.mean(v)) for v in pieces.values())
        return total

    def balance(self) -> dict:
        return dict(self.data["notes"].get("balance", {}))

    def history(self) -> tuple[np.ndarray, np.ndarray]:
        return (np.asarray(self.data["times"], dtype=float),
                np.asarray(self.data["history"], dtype=float))
